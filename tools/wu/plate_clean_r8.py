# maps r8 = maps_r7 + the v1.98 oval-plate texels cleaned: the rebuilt PYL_Details plates reuse the old plates' UV islands (scaled / moved
# geometry), whose baked normal + AO still carry the OLD 18 fastener dimples and the old vent lip (now 2-3 cm off the moved vent: a ghost
# "|" beside it).  On the three plate islands in use (inboard 8.55 -> FWD, inboard 9.68 -> AFT, outboard 8.55 -> FWD) the plate-top texels
# get a flat normal and a clean AO (the plate's own level) with soft AO dots at the 24 NEW fastener positions; plate rims, unused islands and
# everything else stay byte-identical; gutters next to edited texels follow them.  Our model / maps only.
#   python3 plate_clean_r8.py <maps_r7 dir> <out dir>
import sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
g = {'__name__': 'x'}; sys.argv = ['x', '/tmp/claude-0/wu8_tmp']
exec(open('/tmp/claude-0/wu_maps_r7.py').read().split("if __name__ == '__main__':")[0], g)
S = g['Set']('NAC'); N = 4096
A1, B1, TILT, NF, INSET = 0.285 / 2, 0.152 / 2, math.radians(3.0), 24, 0.012
A0, B0 = 0.12, 0.075
# ring positions (new local s, t), equal arc length - as oval_build_d.py
aa, bb = A1 - INSET, B1 - INSET; ts = np.linspace(0, 2 * np.pi, 2001); P = np.c_[aa * np.cos(ts), bb * np.sin(ts)]
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; RING = np.array([P[np.argmin(np.abs(L - L[-1] * (k + 0.5) / NF))] for k in range(NF)])
USE = [('in', (8.55, 3.61), (8.647, 3.641)), ('in', (9.68, 3.52), (9.554, 3.597)), ('out', (8.55, 3.61), (8.647, 3.641))]
NORM = np.asarray(Image.open(SRC + '/DO328_NAC_NORM.PNG').convert('RGB')).reshape(-1, 3).copy()
COMP = np.asarray(Image.open(SRC + '/DO328_NAC_COMP.PNG').convert('RGB')).reshape(-1, 3).copy()
N0, C0 = NORM.copy(), COMP.copy()
edited = np.zeros(N * N, bool); rep = {}
for sfx, sg in (('_L', 1.0), ('_R', -1.0)):
    ii, X, Nn = S.tex('PYL_Details' + sfx, ['M_NacPaint'])
    pi, PX, PN = S.tex('PYL_Pylon' + sfx, ['M_NacPaint', 'M_Blockout', 'M_Control'])
    xmid = sg * 3.556
    for face, (yc0, zc0), (yc1, zc1) in USE:
        nout = (-1.0 if face == 'in' else 1.0) * sg
        on = (X[:, 0] - xmid) * nout > 0
        sk = (PX[:, 0] - xmid) * nout > 0; sk &= np.abs(PN[:, 0]) > 0.85
        kd = cKDTree(PX[sk][:, 1:3]); _, j = kd.query(X[:, 1:3]); skin_x = PX[sk][j, 0]
        off = (X[:, 0] - skin_x) * nout                                   # + = proud of the skin
        u0, v0 = (X[:, 1] - yc0) / A0, (X[:, 2] - zc0) / B0; rho = np.hypot(u0, v0)
        top = on & (rho < 0.93) & (np.abs(Nn[:, 0]) > 0.95) & (off > -0.002) & (off < 0.0035)
        if top.sum() < 200: raise RuntimeError('plate %s %s %s: %d texels' % (sfx, face, yc0, top.sum()))
        k = ii[top]
        # new local coordinates of these texels (same normalisation as the builder)
        s_, t_ = u0[top] * A1, v0[top] * B1                                   # metres in the new plate frame (before tilt; the frame turns with it)
        d = np.min(np.hypot(s_[:, None] - RING[None, :, 0], t_[:, None] - RING[None, :, 1]), axis=1)
        # AO level of the plate = the pylon skin around the NEW plate position (median of the side-face texels in a ring 1.05-1.5 x the
        # plate outline), so the moved plate matches its surroundings (the old plate islands carry the old position's baked level)
        ca, sa = math.cos(TILT), math.sin(TILT); dy, dz = PX[:, 1] - yc1, PX[:, 2] - zc1
        ls, lt = dy * ca - dz * sa, dy * sa + dz * ca; rn = np.hypot(ls / A1, lt / B1)
        ring = sk & (rn > 1.05) & (rn < 1.5)
        base = float(np.median(C0[pi[ring], 0].astype(float)))
        gdot = np.exp(-0.5 * (d / 0.0035) ** 2)
        COMP[k, 0] = np.clip(np.round(base * (1 - 0.14 * gdot)), 0, 255).astype(np.uint8)
        NORM[k] = (128, 128, 255)
        edited[k] = True
        rep['%s %s %.2f' % (sfx, face, yc0)] = {'texels': int(top.sum()), 'ao_base': float(base), 'ring_texels': int(ring.sum()), 'old_plate_ao_p75': float(np.percentile(C0[k, 0], 75)), 'old_ao_min': int(C0[k, 0].min()),
                                                'old_norm_dev_max': float(np.abs(N0[k, :2].astype(float) - 128).max())}
# gutters: uncovered texels whose nearest covered texel is an edited one follow it (<= 6 px)
cov = S.cov.reshape(N, N); E = edited.reshape(N, N)
De, (ey, ex) = ndimage.distance_transform_edt(~E, return_indices=True); Dc = ndimage.distance_transform_edt(~cov)
G = (~cov) & (De <= 6) & (De <= Dc + 0.5)
src = (ey * N + ex)[G]; dst = np.nonzero(G.ravel())[0]
NORM[dst] = NORM[src]; COMP[dst, 0] = COMP[src, 0]
rep['gutter_texels'] = int(G.sum()); rep['edited_texels'] = int(edited.sum())
rep['changed_norm'] = int((NORM != N0).any(1).sum()); rep['changed_comp'] = int((COMP != C0).any(1).sum())
Image.fromarray(NORM.reshape(N, N, 3)).save(OUT + '/DO328_NAC_NORM.PNG'); Image.fromarray(COMP.reshape(N, N, 3)).save(OUT + '/DO328_NAC_COMP.PNG')
for f in ('DO328_WNG_NORM.PNG', 'DO328_WNG_COMP.PNG'):
    open(OUT + '/' + f, 'wb').write(open(SRC + '/' + f, 'rb').read())
json.dump(rep, open(OUT + '/plate_clean_report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
