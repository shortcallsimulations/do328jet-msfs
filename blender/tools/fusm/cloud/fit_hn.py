# fit Painter's height->normal on a crop of the deployed FUS NORM (Painter export) with heights only (flat base)
import numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
N = 8192
fs = ['/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_joints_h16.png', '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_h16.png',
      '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_est_h16.png',
      '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_fasteners_h16.png', '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_joints_h16.png']
h = np.zeros((N, N), np.float32)
for f in fs: h += np.asarray(Image.open(f)).astype(np.float32) / 65535.0 - 0.5
A = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB'))
# pick the crop with the most height activity
act = np.abs(h) > 0.01
s = act.reshape(8, 1024, 8, 1024).sum((1, 3)); i, j = np.unravel_index(np.argmax(s), s.shape); print('crop', i, j, s.max())
y0, x0 = i * 1024, j * 1024
H = h[y0 - 8:y0 + 1032, x0 - 8:x0 + 1032].astype(np.float64); T = A[y0:y0 + 1024, x0:x0 + 1024].astype(np.float64)
m = np.abs(H[8:-8, 8:-8]) > 1e-5
m = ndimage.binary_dilation(m, iterations=3)
tx = (T[..., 0] - 127.5) / 127.5; ty = (T[..., 1] - 127.5) / 127.5; tz = (T[..., 2] - 127.5) / 127.5
def enc(vx, vy):
    L = np.sqrt(vx * vx + vy * vy + 1); return np.stack([127.5 + 127.5 * vx / L, 127.5 + 127.5 * vy / L, 127.5 + 127.5 / L], -1)
def score(P): d = np.abs(np.round(P) - T).max(-1)[m]; return round(float((d <= 2).mean()), 3), round(float(np.percentile(d, 99)), 1)
res = []
for name, ker in (('central', None), ('sobel', 'sobel')):
    if ker is None:
        gx = (H[:, 2:] - H[:, :-2])[1:-1, :] / 2; gy = (H[2:, :] - H[:-2, :])[:, 1:-1] / 2
    else:
        gx = ndimage.sobel(H, 1)[1:-1, 1:-1] / 8; gy = ndimage.sobel(H, 0)[1:-1, 1:-1] / 8
    gx = gx[7:-7, 7:-7]; gy = gy[7:-7, 7:-7]
    for sy in (1, -1):
        for k in (60, 90, 120, 150, 180, 240):
            res.append((score(enc(-k * gx, -sy * k * gy)), name, sy, k))
# 4K working-res hypothesis: downsample heights 2x, gradient at 4K, upsample
H4 = H.reshape(H.shape[0] // 2, 2, H.shape[1] // 2, 2).mean((1, 3))
g4x = np.zeros_like(H4); g4y = np.zeros_like(H4); g4x[:, 1:-1] = (H4[:, 2:] - H4[:, :-2]) / 2; g4y[1:-1, :] = (H4[2:, :] - H4[:-2, :]) / 2
u = lambda a: ndimage.zoom(a, 2, order=1)[8:-8, 8:-8]
for sy in (1, -1):
    for k in (60, 90, 120, 150, 180, 240):
        res.append((score(enc(-k * u(g4x), -sy * k * u(g4y))), '4k_central', sy, k))
res.sort(key=lambda r: -r[0][0])
for r in res[:10]: print(r)
