# Does the deployed FUS NORM equal "flat base + Painter heights" inside the height zones?  (n = 127.5 - 120 * central diff, DirectX)
import numpy as np, json
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 8192
fs = ['/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_joints_h16.png', '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_h16.png',
      '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_est_h16.png',
      '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_fasteners_h16.png', '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_joints_h16.png']
h = np.zeros((N, N), np.float32)
for f in fs: h += np.asarray(Image.open(f)).astype(np.float32) / 65535.0 - 0.5
gx = np.zeros_like(h); gy = np.zeros_like(h); gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / 2; gy[1:-1, :] = (h[2:, :] - h[:-2, :]) / 2
del h
vx = -120.0 * gx / 127.5; vy = -120.0 * gy / 127.5; del gx, gy
L = np.sqrt(vx * vx + vy * vy + 1.0)
pred = np.empty((N, N, 3), np.uint8)
pred[..., 0] = np.clip(np.round(127.5 + 127.5 * vx / L), 0, 255); pred[..., 1] = np.clip(np.round(127.5 + 127.5 * vy / L), 0, 255); pred[..., 2] = np.clip(np.round(127.5 + 127.5 / L), 0, 255)
act = (np.abs(vx) > 1e-4) | (np.abs(vy) > 1e-4); del vx, vy, L
A = np.asarray(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB'))
tid = np.fromfile('/tmp/claude-0/fusm_v157_tid.i32', np.int32).reshape(N, N); cov = tid >= 0
rep = {}
for flipg in (False, True):
    p = pred.copy()
    if flipg: p[..., 1] = 255 - p[..., 1]
    d = np.zeros((N, N), np.int16)
    for r in range(0, N, 1024): d[r:r + 1024] = np.abs(A[r:r + 1024].astype(np.int16) - p[r:r + 1024].astype(np.int16)).max(-1)
    m = act & cov
    rep['flipG' if flipg else 'asis'] = {'act_cov': int(m.sum()), 'le2': float((d[m] <= 2).mean()), 'le4': float((d[m] <= 4).mean()), 'p99': float(np.percentile(d[m], 99))}
print(json.dumps(rep, indent=1))
