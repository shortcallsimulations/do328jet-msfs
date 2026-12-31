# v1.98: the pylon skin's ALBEDO still carries faint baked shading of the OLD oval panels (outline, vent lip, screw dimples) at the
# old positions - hidden by the old plates until now.  With the old panels gone and the new plates showing the skin's own paint, those
# would show.  Inside every old panel footprint (rho_old < 1.12; 3 per face) and every new plate (rho_new < 1.05), on the pylon side-face
# texels: per-channel grey closing then opening (7 x 7 texels = 15 mm) - removes thin dark / light baked lines and dots, keeps the
# livery's paint and its colour boundaries (MEMPHIS has graphics there); a texel changes only if the filter moves it by <= 45 (the base's
# bakes are <= 39), so livery graphics are never reshaped.  Gutters next to edited texels follow.  Other texels
# byte-identical.   python3 albd_skin_r8b.py <in ALBD.PNG> <out ALBD.PNG>
import sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(os.path.dirname(OUT), exist_ok=True)
g = {'__name__': 'x'}; sys.argv = ['x', '/tmp/claude-0/wu8_tmp']
exec(open('/tmp/claude-0/wu_maps_r7.py').read().split("if __name__ == '__main__':")[0], g)
S = g['Set']('NAC'); N = 4096
OLD = [(8.55, 3.61), (9.37, 3.55), (9.68, 3.52)]; A0, B0 = 0.12, 0.075
NEW = [('in', (8.647, 3.641)), ('in', (9.554, 3.597)), ('out', (8.647, 3.641))]; A1, B1, T = 0.1425, 0.076, math.radians(3)
im = Image.open(SRC); mode = im.mode; A = np.asarray(im.convert('RGB')).copy(); F = A.reshape(-1, 3); F0 = F.copy()
mask = np.zeros(N * N, bool); rep = {'mode': mode}
ca, sa = math.cos(T), math.sin(T)
for sfx, sg in (('_L', 1.0), ('_R', -1.0)):
    pi, PX, PN = S.tex('PYL_Pylon' + sfx, ['M_NacPaint', 'M_Blockout', 'M_Control']); xmid = sg * 3.556
    side = np.abs(PN[:, 0]) > 0.85
    m = np.zeros(len(pi), bool)
    for yc, zc in OLD: m |= side & (np.hypot((PX[:, 1] - yc) / A0, (PX[:, 2] - zc) / B0) < 1.12)
    for face, (yc, zc) in NEW:
        nout = (-1.0 if face == 'in' else 1.0) * sg; sk = side & ((PX[:, 0] - xmid) * nout > 0)
        dy, dz = PX[:, 1] - yc, PX[:, 2] - zc; m |= sk & (np.hypot((dy * ca - dz * sa) / A1, (dy * sa + dz * ca) / B1) < 1.05)
    mask[pi[m]] = True; rep['mask' + sfx] = int(m.sum())
M2 = mask.reshape(N, N); lab, nl = ndimage.label(ndimage.binary_dilation(M2, iterations=10))
for sl in ndimage.find_objects(lab):
    sub = A[sl].astype(np.int16); out = sub.copy()
    for c in range(3):
        ch = ndimage.grey_opening(ndimage.grey_closing(sub[..., c], size=(7, 7)), size=(7, 7)); out[..., c] = ch
    mm = M2[sl] & (np.abs(out - sub).max(-1) <= 45)        # faint bakes only: livery graphics (strong contrast) are never reshaped
    s2 = A[sl]; s2[mm] = out[mm].astype(np.uint8); A[sl] = s2
F = A.reshape(-1, 3)
cov = S.cov.reshape(N, N); De, (ey, ex) = ndimage.distance_transform_edt(~M2, return_indices=True); Dc = ndimage.distance_transform_edt(~cov)
G = (~cov) & (De <= 6) & (De <= Dc + 0.5); src = (ey * N + ex)[G]; dst = np.nonzero(G.ravel())[0]; F[dst] = F[src]
d = np.abs(F.astype(int) - F0.astype(int)).max(1)
rep.update({'masked': int(mask.sum()), 'changed': int((d > 0).sum()), 'changed_gt8': int((d > 8).sum()), 'max_change': int(d.max()), 'gutter': int(G.sum())})
out = Image.fromarray(A, 'RGB')
if mode != 'RGB': out = out.convert(mode)
out.save(OUT); print(json.dumps(rep)); json.dump(rep, open(OUT + '.report.json', 'w'), indent=1)
