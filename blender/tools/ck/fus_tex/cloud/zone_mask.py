# r21: UV mask (8K) of the FUSELAGE-set texels touched by the r20 / r21 door moves - triangles of the LH field (STA 14.85-17.0, x > -0.05),
# the RH field (STA 13.40-14.80, x < 0.05) and every triangle of the two door groups; dilated 12 px (the padding goes with them).
import sys, numpy as np
from PIL import Image
from scipy import ndimage
NPZ, OUT = sys.argv[1], sys.argv[2]; N = 8192
d = np.load(NPZ); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); PART = d['PART']; names = [str(n) for n in d['names']]
C = P.mean(1)
grp = np.array([n.startswith(('DOOR_Baggage', 'DOOR_Service')) for n in names])[PART]
sel = grp | ((C[:, 1] > 14.85) & (C[:, 1] < 17.0) & (C[:, 0] > -0.05)) | ((C[:, 1] > 13.40) & (C[:, 1] < 14.80) & (C[:, 0] < 0.05))
idx = np.nonzero(sel)[0]; print('triangles', len(idx))
M = np.zeros((N, N), bool)
T = np.stack([UV[idx, :, 0] * N - 0.5, (1 - UV[idx, :, 1]) * N - 0.5], -1)
for k in range(len(idx)):
    A = T[k]; x0, x1 = int(np.floor(A[:, 0].min())), int(np.ceil(A[:, 0].max())); y0, y1 = int(np.floor(A[:, 1].min())), int(np.ceil(A[:, 1].max()))
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N - 1), min(y1, N - 1)
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    def e(a, b): return (A[b, 0] - A[a, 0]) * (gy - A[a, 1]) - (A[b, 1] - A[a, 1]) * (gx - A[a, 0])
    e0, e1, e2 = e(0, 1), e(1, 2), e(2, 0); tol = 1e-6
    ins = ((e0 >= -tol) & (e1 >= -tol) & (e2 >= -tol)) | ((e0 <= tol) & (e1 <= tol) & (e2 <= tol))
    M[gy[ins], gx[ins]] = True
M = ndimage.binary_dilation(M, iterations=12)
Image.fromarray((M * 255).astype(np.uint8)).save(OUT); print('mask texels', int(M.sum()))
