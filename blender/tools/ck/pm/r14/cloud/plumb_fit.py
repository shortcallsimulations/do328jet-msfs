import numpy as np, json, sys
from scipy.optimize import least_squares
lines = {k: np.array(v, float) for k, v in json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'plumb_dcp_lines.json')).items()}
W, H = 2576, 1717; f0 = 1260.0
def ransac(P, tol=3.0, it=400):
    best = None; rng = np.random.default_rng(0)
    for _ in range(it):
        i, j = rng.choice(len(P), 2, replace=False); d = P[j]-P[i]
        if np.linalg.norm(d) < 40: continue
        n = np.array([-d[1], d[0]])/np.linalg.norm(d); r = np.abs((P-P[i])@n); m = r < tol
        if best is None or m.sum() > best.sum(): best = m
    return P[best]
clean = {k: ransac(v) for k, v in lines.items() if len(v) >= 6}
for k, v in clean.items(): print(k, len(v), 'of', len(lines[k]))
def und(P, k1, k2, cx, cy):
    xd = (P[:, 0]-W/2-cx)/f0; yd = (P[:, 1]-H/2-cy)/f0; xn, yn = xd.copy(), yd.copy()
    for _ in range(40):
        r2 = xn*xn+yn*yn; s = 1+k1*r2+k2*r2*r2; xn, yn = xd/s, yd/s
    return np.c_[xn, yn]
def resid(q, which=None):
    k1, k2, cx, cy = q; out = []
    for nm, P in clean.items():
        if which and nm not in which: continue
        Q = und(P, k1, k2, cx, cy); c = Q.mean(0); U, S, Vt = np.linalg.svd(Q-c); out.append((Q-c)@Vt[1]*f0)
    return np.concatenate(out)
for q in ([0, 0, 0, 0],):
    r = resid(q); print('k=0 rms %.2f' % np.sqrt((r**2).mean()), {nm: round(float(np.sqrt((resid(q, [nm])**2).mean())), 2) for nm in clean})
r1 = least_squares(lambda k: resid([k[0], 0, 0, 0]), [0.0]); print('k1', r1.x, 'rms %.2f' % np.sqrt((r1.fun**2).mean()), {nm: round(float(np.sqrt((resid([r1.x[0], 0, 0, 0], [nm])**2).mean())), 2) for nm in clean})
r2 = least_squares(lambda k: resid([k[0], k[1], 0, 0]), [0.0, 0.0]); print('k1k2', r2.x, 'rms %.2f' % np.sqrt((r2.fun**2).mean()))
