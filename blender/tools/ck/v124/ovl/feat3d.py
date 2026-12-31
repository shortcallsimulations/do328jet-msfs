import json, numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.optimize import brentq
W, H = 2576, 1717; CX, CY = W / 2, H / 2
def load(fn):
    p = json.load(open(fn))['par']; return p[0], p[1], p[2], Rot.from_rotvec(p[3:6]).as_matrix(), np.array(p[6:9])
def und2orig(cam, u, v):
    f, k1, k2, R, C = cam; x = (u - CX) / f; y = (v - CY) / f; r2 = x * x + y * y; s = 1 + k1 * r2 + k2 * r2 * r2
    return x * s * f + CX, y * s * f + CY
def orig2ray(cam, px, py):
    f, k1, k2, R, C = cam; xd = (px - CX) / f; yd = (py - CY) / f
    x, y = xd, yd
    for _ in range(30):
        r2 = x * x + y * y; s = 1 + k1 * r2 + k2 * r2 * r2; x, y = xd / s, yd / s
    d = R.T @ np.array([x, y, 1.0]); return C, d / np.linalg.norm(d)
def hit_wl(C, d, wl):
    t = (wl - C[2]) / d[2]; return C + t * d
base = load('cam_wide_v123.json')
FEAT = [('RH glareshield face end', (2042, 865), 2.905, (-0.645, 3.387, 2.908)), ('RH coaming meets A-post', (2300, 857), 2.86, (-0.815, 3.46, 2.845)),
        ]
for tag in ('k0.054', 'k0', 'k-0.05', 'k-0.1'):
    cam = load('cam_wide_%s.json' % tag)
    out = []
    for nm, (u, v), wl, mdl in FEAT:
        px, py = und2orig(base, u, v); C, d = orig2ray(cam, px, py); X = hit_wl(C, d, wl)
        out.append('%s: photo BL %.3f STA %.3f (model BL %.3f)' % (nm, X[0], X[1], mdl[0]))
    print(tag, ' | '.join(out))
print('--- on the plane STA 3.48 (A-post foot region)')
def hit_sta(C, d, sta):
    t = (sta - C[1]) / d[1]; return C + t * d
for tag in ('k0.054', 'k0', 'k-0.1'):
    cam = load('cam_wide_%s.json' % tag); res = []
    for nm, (u, v) in (('photo junction RH', (2300, 857)), ('model junction RH', (2387, 870)), ('photo post edge y780', (2320, 780)), ('model post edge y780', (2428, 780))):
        if nm.startswith('model'):   # model pixels come from the render (pinhole of the base camera) - same 3D whatever the lens
            f, k1, k2, R, C = base; d = R.T @ np.array([(u - CX) / f, (v - CY) / f, 1.0]); d /= np.linalg.norm(d); X = hit_sta(C, d, 3.48)
        else:
            px, py = und2orig(base, u, v); C, d = orig2ray(cam, px, py); X = hit_sta(C, d, 3.48)
        res.append('%s BL %.3f WL %.3f' % (nm, X[0], X[2]))
    print(tag, ' | '.join(res))
