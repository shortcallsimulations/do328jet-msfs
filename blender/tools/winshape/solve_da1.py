import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
from scipy.optimize import least_squares
IMG = '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/e84167dc-image.jpg'; W, H = 1600, 1067
def skx(s, w):
    rr = g.nose_ring(min(s, 5.6)); best = None
    for (x0, z0), (x1, z1) in zip(rr[:-1], rr[1:]):
        if (z0-w)*(z1-w) <= 0 and z0 != z1:
            xx = x0+(w-z0)/(z1-z0)*(x1-x0); best = xx if best is None or xx > best else best
    return best
sk = lambda s, w: (skx(s, w), s, w)
c = (4.709, 2.508); hw, hh = 0.0625, 0.0525
P3 = {'WIL_TL': sk(c[0]-hw, c[1]+hh), 'WIL_TR': sk(c[0]+hw, c[1]+hh), 'WIL_BR': sk(c[0]+hw, c[1]-hh), 'WIL_BL': sk(c[0]-hw, c[1]-hh), 'WIL_C': sk(*c),
      'SW_AB': sk(4.36, 2.7768), 'AOA': sk(3.408, 2.498), 'PST': sk(3.357, 2.242)}
P2 = {'WIL_TL': (935, 548), 'WIL_TR': (1100, 548), 'WIL_BR': (1100, 702), 'WIL_BL': (935, 688), 'WIL_C': (1025, 620), 'SW_AB': (740, 304), 'AOA': (298, 562), 'PST': (288, 742)}
SIG = {'WIL_TL': 3, 'WIL_TR': 3, 'WIL_BR': 3, 'WIL_BL': 3, 'WIL_C': 2, 'SW_AB': 4, 'AOA': 6, 'PST': 6}
keys = list(P3); X = np.array([P3[k] for k in keys]); x = np.array([P2[k] for k in keys], float)
def proj(Xp, p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]]); return cv2.projectPoints(np.asarray(Xp, float), p[:3], p[3:6], K, np.array([p[7], 0, 0, 0.]))[0].reshape(-1, 2)
def res(p): return np.r_[((proj(X, p)-x)/np.array([SIG[k] for k in keys])[:, None]).ravel(), p[7]/0.1]
best = None
for f in np.geomspace(700, 3000, 40):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    try: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    except cv2.error: continue
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    pp = np.r_[rv.ravel(), tv.ravel(), f, 0.0]
    try: s_ = least_squares(res, pp, x_scale=np.r_[[0.01]*3, [0.05]*3, 50, 0.02])
    except Exception: continue
    if best is None or s_.cost < best.cost: best = s_
p = best.x; R_, _ = cv2.Rodrigues(p[:3]); C = (-R_.T @ p[3:6]).ravel()
e = proj(X, p)-x
print('f %.0f k1 %.3f cam BL %.2f STA %.2f WL %.2f' % (p[6], p[7], *C)); [print('  %-7s %+5.1f %+5.1f' % (k, *ee)) for k, ee in zip(keys, e)]
json.dump({'p': p.tolist()}, open('cam_da1.json', 'w'))
