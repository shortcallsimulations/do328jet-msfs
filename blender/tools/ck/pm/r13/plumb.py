import json, numpy as np
from scipy.optimize import least_squares
E = json.load(open('photo_rail_edges.json')); PE = json.load(open('post_edges.json'))
f = 2361.98; cx, cy = 2910.0, 1912.5
lines = {}
lines['L_rail'] = [(int(x), v[0]) for x, v in E['L'].items() if v[0] and int(x) <= 1700]
lines['R_rail'] = [(int(x), v[0]) for x, v in E['R'].items() if v[0] and int(x) >= 4100]
for k in ('L_sw', 'R_sw', 'L_ws', 'R_ws'):
    pts = [(x, y) for x, y in PE[k] if x is not None]
    if k == 'R_sw': pts = [p for p in pts if p[1] != 600 and p[1] <= 1100]
    if k == 'L_ws': pts = [p for p in pts if p[1] <= 1250]
    lines[k] = pts
def und(P, k1, k2):
    xd = (P[:, 0]-cx)/f; yd = (P[:, 1]-cy)/f; xn, yn = xd.copy(), yd.copy()
    for _ in range(30):
        r2 = xn*xn+yn*yn; s = 1+k1*r2+k2*r2*r2; xn, yn = xd/s, yd/s
    return np.c_[xn, yn]
def resid(k, which=None):
    out = []
    for nm, pts in lines.items():
        if which and nm not in which: continue
        Q = und(np.array(pts, float), k[0], k[1] if len(k) > 1 else 0.0); c = Q.mean(0); U, S, Vt = np.linalg.svd(Q-c); out.append((Q-c)@Vt[1]*f)
    return np.concatenate(out)
for k in ([0, 0], [-0.0662, 0]):
    r = resid(k); print('k', k, 'rms %.2f' % np.sqrt((r**2).mean()), {nm: round(float(np.sqrt((resid(k, [nm])**2).mean())), 1) for nm in lines})
r1 = least_squares(lambda k: resid([k[0], 0]), [0.0]); print('k1 only', r1.x, 'rms %.2f' % np.sqrt((r1.fun**2).mean()), {nm: round(float(np.sqrt((resid([r1.x[0], 0], [nm])**2).mean())), 1) for nm in lines})
r2 = least_squares(lambda k: resid(k), [0.0, 0.0]); print('k1,k2', r2.x, 'rms %.2f' % np.sqrt((r2.fun**2).mean()), {nm: round(float(np.sqrt((resid(r2.x, [nm])**2).mean())), 1) for nm in lines})
