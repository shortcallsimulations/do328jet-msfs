# maps r8b = maps_r7 + the pylon skin texels UNDER the v1.98 oval plates (oval_build_e.py maps every plate / vent lip onto the skin UVs it
# covers, so the plates show the skin's paint in every livery): inside each new plate outline (rho < 1.03 of the tilted 0.285 x 0.152
# ellipse) the normal is flat and the AO is the skin's own level around the plate (median of a ring 1.05-1.5) with soft dots (0.14,
# sigma 3.5 mm) at the 24 new fastener positions - so r7 rivet rows / seams running under a plate do not show through it.  Inboard: FWD
# + AFT, outboard: FWD; both pylons.  Everything else = maps_r7 byte for byte (pixels).  Our maps only.
#   python3 plate_skin_r8b.py <maps_r7 dir> <out dir>
import sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
g = {'__name__': 'x'}; sys.argv = ['x', '/tmp/claude-0/wu8_tmp']
exec(open('/tmp/claude-0/wu_maps_r7.py').read().split("if __name__ == '__main__':")[0], g)
S = g['Set']('NAC'); N = 4096
A1, B1, TILT, NF, INSET = 0.285 / 2, 0.152 / 2, math.radians(3.0), 24, 0.012
aa, bb = A1 - INSET, B1 - INSET; ts = np.linspace(0, 2 * np.pi, 2001); P = np.c_[aa * np.cos(ts), bb * np.sin(ts)]
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; RING = np.array([P[np.argmin(np.abs(L - L[-1] * (k + 0.5) / NF))] for k in range(NF)])
PAN = [('in', (8.647, 3.641)), ('in', (9.554, 3.597)), ('out', (8.647, 3.641))]
NORM = np.asarray(Image.open(SRC + '/DO328_NAC_NORM.PNG').convert('RGB')).reshape(-1, 3).copy()
COMP = np.asarray(Image.open(SRC + '/DO328_NAC_COMP.PNG').convert('RGB')).reshape(-1, 3).copy()
N0, C0 = NORM.copy(), COMP.copy(); edited = np.zeros(N * N, bool); rep = {}
ca, sa = math.cos(TILT), math.sin(TILT)
for sfx, sg in (('_L', 1.0), ('_R', -1.0)):
    pi, PX, PN = S.tex('PYL_Pylon' + sfx, ['M_NacPaint', 'M_Blockout', 'M_Control']); xmid = sg * 3.556
    for face, (yc, zc) in PAN:
        nout = (-1.0 if face == 'in' else 1.0) * sg
        sk = ((PX[:, 0] - xmid) * nout > 0) & (np.abs(PN[:, 0]) > 0.85)
        dy, dz = PX[:, 1] - yc, PX[:, 2] - zc; ls, lt = dy * ca - dz * sa, dy * sa + dz * ca; rn = np.hypot(ls / A1, lt / B1)
        under = sk & (rn < 1.03); ring = sk & (rn > 1.05) & (rn < 1.5)
        base = float(np.median(C0[pi[ring], 0].astype(float)))
        d = np.min(np.hypot(ls[under][:, None] - RING[None, :, 0], lt[under][:, None] - RING[None, :, 1]), axis=1)
        k = pi[under]
        COMP[k, 0] = np.clip(np.round(base * (1 - 0.14 * np.exp(-0.5 * (d / 0.0035) ** 2))), 0, 255).astype(np.uint8)
        NORM[k] = (128, 128, 255); edited[k] = True
        rep['%s %s %.3f' % (sfx, face, yc)] = {'texels': int(under.sum()), 'ao_base': base, 'old_ao_min': int(C0[k, 0].min()),
                                                'old_norm_dev_max': float(np.abs(N0[k, :2].astype(float) - 128).max())}
cov = S.cov.reshape(N, N); E = edited.reshape(N, N)
De, (ey, ex) = ndimage.distance_transform_edt(~E, return_indices=True); Dc = ndimage.distance_transform_edt(~cov)
G = (~cov) & (De <= 6) & (De <= Dc + 0.5); src = (ey * N + ex)[G]; dst = np.nonzero(G.ravel())[0]
NORM[dst] = NORM[src]; COMP[dst, 0] = COMP[src, 0]
rep['gutter_texels'] = int(G.sum()); rep['changed_norm'] = int((NORM != N0).any(1).sum()); rep['changed_comp'] = int((COMP != C0).any(1).sum())
Image.fromarray(NORM.reshape(N, N, 3)).save(OUT + '/DO328_NAC_NORM.PNG'); Image.fromarray(COMP.reshape(N, N, 3)).save(OUT + '/DO328_NAC_COMP.PNG')
for f in ('DO328_WNG_NORM.PNG', 'DO328_WNG_COMP.PNG'): open(OUT + '/' + f, 'wb').write(open(SRC + '/' + f, 'rb').read())
json.dump(rep, open(OUT + '/plate_skin_report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
