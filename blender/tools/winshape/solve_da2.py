import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
from scipy.optimize import least_squares
IMG = '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/25c6a668-image.jpg'
W, H = 1600, 1067
sk = lambda s, w: (g.skin_x(s, w), s, w)
P3 = {'WS_IB': g.ws_pt(0.06, 2.836), 'WS_IT': g.ws_pt(0.06, 3.2378), 'WS_OT': g.ws_pt(0.6216, 3.2641), 'WS_OB': g.ws_pt(0.8243, 2.8674),
      'SW_FB': sk(3.5277, 2.8745), 'SW_FT': sk(3.7791, 3.2687), 'SW_AT': sk(4.2844, 3.3033), 'SW_AB': sk(4.36, 2.7768), 'WIL': (1.204, 4.709, 2.508)}
P2 = {'WS_IB': (589, 322.5), 'WS_IT': (701, 222.5), 'WS_OT': (942, 211), 'WS_OB': (948, 305), 'SW_FB': (978, 306), 'SW_FT': (970, 209),
      'SW_AT': (1089, 212), 'SW_AB': (1186, 362), 'WIL': (1241, 452)}
SIG = {'WIL': 4.0}
keys = list(P3)
X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
def proj(Xp, p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]]); k1 = p[7] if len(p) > 7 else 0
    return cv2.projectPoints(np.asarray(Xp, float), p[:3], p[3:6], K, np.array([k1, 0, 0, 0.]))[0].reshape(-1, 2)
best = None
for f in np.geomspace(500, 8000, 80):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    try: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    except cv2.error: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_EPNP)
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    p = np.r_[rv.ravel(), tv.ravel(), f, 0.0]
    e = np.linalg.norm(proj(X, p)-x, axis=1); c = float((e**2).sum())
    if best is None or c < best[0]: best = (c, p)
p0 = best[1]
def res_pts(p): return ((proj(X, p)-x)/np.array([SIG.get(k, 1.5) for k in keys])[:, None]).ravel()
sol = least_squares(lambda p: np.r_[res_pts(p), p[7]/0.05], p0, x_scale=np.r_[[0.01]*3, [0.05]*3, 50, 0.02])
p = sol.x
# ---- refine on the glass outline edges (dark glass/seal -> bright frame)
im = cv2.imread(IMG); gr = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.8)
def sample(pt): return cv2.getRectSubPix(gr, (1, 1), (float(pt[0]), float(pt[1])))[0, 0]
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
OUT = {'WS': np.array([g.ws_pt(a, b) for a, b in dens(list(g.WS), 0.03)]), 'SW': np.array([sk(a, b) for a, b in dens(list(g.SW), 0.025)])}
for it in range(6):
    obs = []
    for nm, P3o in OUT.items():
        Q = proj(P3o, p); cen = Q.mean(0)
        for i in range(len(Q)):
            a = Q[i-1]; b = Q[(i+1) % len(Q)]; t = b-a; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]])
            if np.dot(Q[i]-cen, n) < 0: n = -n
            ss = np.arange(-10, 10.01, 0.25); prof = np.array([sample(Q[i]+s_*n) for s_ in ss]); gd = np.gradient(prof)
            j = int(np.argmax(gd))
            if gd[j] > 8 and 2 < j < len(ss)-3: obs.append((nm, i, Q[i]+ss[j]*n, n))
    def res_e(pp):
        r = []
        Qs = {nm: proj(P3o, pp) for nm, P3o in OUT.items()}
        for nm, i, q, n in obs: r.append(float(np.dot(Qs[nm][i]-q, n))/1.5)
        return np.array(r)
    sol = least_squares(lambda pp: np.r_[res_e(pp), res_pts(pp)*0.5, pp[7]/0.05], p, x_scale=np.r_[[0.01]*3, [0.05]*3, 50, 0.02], loss='soft_l1', f_scale=2.0)
    p = sol.x
re = res_e(p)*1.5; rp = proj(X, p)-x
R_, _ = cv2.Rodrigues(p[:3]); C = -R_.T @ p[3:6]
print('f %.0f k1 %.3f cam BL %.2f STA %.2f WL %.2f | edge pts %d rms %.2f px med %.2f' % (p[6], p[7], *C, len(obs), np.sqrt((re**2).mean()), np.median(np.abs(re))))
for k, e in zip(keys, rp): print('  %-6s %+5.1f %+5.1f' % (k, *e))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_da2.json', 'w'))
