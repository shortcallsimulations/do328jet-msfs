# Rivet re-draw step B: rivet centres from the r4 rivet layers (all texels), streak (UV-smeared) blobs, world centre + exact per-triangle
# Jacobian (world per UV pixel) for each centre.   python3 riv_b_peaks.py <raster prefix> <out npz>
import sys, numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, '/home/claude/do328/riv')
from riv_lib import centres
Image.MAX_IMAGE_PIXELS = None
PRE, OUT = sys.argv[1], sys.argv[2]; N = 8192
RM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_h16.png'))
EM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_est_h16.png'))
CL = np.load(PRE + '_class.npy', mmap_mode='r'); TID = np.memmap(PRE + '_tid.i32', np.int32, 'r').reshape(N, N)
TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
def streak_flags(R, lab, n):
    if n == 0: return np.zeros(1, bool)
    idx = np.arange(1, n + 1); one = np.ones(R.shape, np.float32)
    ys, xs = np.indices(R.shape, dtype=np.float32)
    area = ndimage.sum(one, lab, idx); my = ndimage.mean(ys, lab, idx); mx = ndimage.mean(xs, lab, idx)
    syy = ndimage.mean(ys * ys, lab, idx) - my * my + 1 / 12.; sxx = ndimage.mean(xs * xs, lab, idx) - mx * mx + 1 / 12.
    sxy = ndimage.mean(xs * ys, lab, idx) - mx * my                 # + pixel extent, so 1-2 px blobs are not 'elongated'
    tr = sxx + syy; det = sxx * syy - sxy * sxy; disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    l1 = tr / 2 + disc; l2 = np.maximum(tr / 2 - disc, 1e-3)
    bad = np.zeros(n + 1, bool); bad[1:] = (area > 14) | ((np.sqrt(l1 / l2) > 3.0) & (area >= 7)); return bad
OUTL = {k: [] for k in ('x', 'y', 'v', 'streak', 'tri')}
B = 1024; M = 32; nstreak_px = 0
SMASK = np.zeros((N, N), bool)
for y0 in range(0, N, B):
    a0, a1 = max(0, y0 - M), min(N, y0 + B + M)
    R = (RM[a0:a1].astype(np.float32) / 65535.0 - 0.5) + (EM[a0:a1].astype(np.float32) / 65535.0 - 0.5)
    R[CL[a0:a1] != 1] = 0
    lab, n = ndimage.label(R > 0.008); bad = streak_flags(R, lab, n); st = bad[lab]
    SMASK[y0:min(N, y0 + B)] = st[y0 - a0:y0 - a0 + min(B, N - y0)]
    C, v = centres(R)
    iy = np.round(C[:, 1]).astype(int); ix = np.round(C[:, 0]).astype(int)
    inb = (iy + a0 >= y0) & (iy + a0 < y0 + B)
    C, v, iy, ix = C[inb], v[inb], iy[inb], ix[inb]
    OUTL['x'].append(C[:, 0]); OUTL['y'].append(C[:, 1] + a0); OUTL['v'].append(v); OUTL['streak'].append(st[iy, ix])
    OUTL['tri'].append(np.asarray(TID[iy + a0, ix])); print(y0, len(C), int(st[iy, ix].sum()), flush=True)
O = {k: np.concatenate(v) for k, v in OUTL.items()}
# exact affine map of each centre's triangle: [px, py, 1] -> world
t = TT[O['tri']]; uv = t[:, :, :2].astype(np.float64) * N; Pw = t[:, :, 2:5].astype(np.float64)
A = np.concatenate([uv - 0.5, np.ones((len(t), 3, 1))], 2)      # pixel coords with centres at integer + 0.5 -> integer coords
Minv = np.linalg.pinv(A)                                          # (n, 3, 3): world = [x y 1] @ (Minv @ Pw)
Mx = Minv @ Pw                                                    # (n, 3, 3): rows = d/dx, d/dy, offset
c = O['x'][:, None] * Mx[:, 0] + O['y'][:, None] * Mx[:, 1] + Mx[:, 2]
O['c'] = c; O['Jx'] = Mx[:, 0]; O['Jy'] = Mx[:, 1]
np.savez(OUT, **O); np.save(OUT.replace('.npz', '_smask.npy'), SMASK)
print('centres', len(O['x']), 'in streaks', int(O['streak'].sum()), 'streak texels', int(SMASK.sum()))
