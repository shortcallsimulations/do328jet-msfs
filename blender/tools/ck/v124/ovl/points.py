import json, numpy as np
exec(open('feat3d.py').read().split("base = load")[0])
base = load('cam_wide_v123.json')
def proj_und(cam, X):
    f, k1, k2, R, C = cam; Xc = R @ (np.array(X) - C); return np.array([f * Xc[0] / Xc[2] + CX, f * Xc[1] / Xc[2] + CY])
def ray_und(cam, u, v):
    f, k1, k2, R, C = cam; d = R.T @ np.array([(u - CX) / f, (v - CY) / f, 1.0]); return C, d / np.linalg.norm(d)
def on_wl(u, v, wl): C, d = ray_und(base, u, v); return C + (wl - C[2]) / d[2] * d
def on_sta(u, v, sta): C, d = ray_und(base, u, v); return C + (sta - C[1]) / d[1] * d
FL = proj_und(base, (0.645, 3.387, 2.908)); FR = proj_und(base, (-0.645, 3.387, 2.908))
P = {'R': {'F': ((2042, 865), tuple(FR)), 'J': ((2300, 857), (2387, 870)), 'P': ((2320, 780), (2428, 780))},
     'L': {'F': ((525, 840), tuple(FL)), 'J': ((265, 846), (172, 857)), 'P': ((247, 780), (137, 780))}}
out = {}
for s in 'LR':
    for k, (ph, md) in P[s].items():
        if k == 'F': a = on_wl(*ph, 2.905); b = on_wl(*md, 2.905)
        else: a = on_sta(*ph, 3.48); b = on_sta(*md, 3.48)
        d = (abs(b[0]) - abs(a[0])) * 100; dz = (b[2] - a[2]) * 100
        out[s + k] = dict(photo=list(map(float, ph)), model=list(map(float, md)), photo_bl=float(a[0]), model_bl=float(b[0]), d_out_cm=float(d), d_up_cm=float(dz),
                          dpx=float(np.hypot(md[0] - ph[0], md[1] - ph[1])))
        print('%s%s photo %s model (%.0f,%.0f) | %.0f px | photo BL %.3f model BL %.3f -> model %.1f cm further outboard, %.1f cm %s' %
              (s, k, ph, md[0], md[1], out[s + k]['dpx'], a[0], b[0], d, abs(dz), 'higher' if dz > 0 else 'lower'))
json.dump(out, open('points.json', 'w'), indent=1)
