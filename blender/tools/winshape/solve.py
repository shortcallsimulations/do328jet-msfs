import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from scipy.optimize import least_squares
W, H = 1600, 1106
sec = [[1.32,0.206],[1.36,0.3684],[1.4,0.475],[1.44,0.5595],[1.48,0.6292],[1.52,0.6901],[1.56,0.7441],[1.6,0.7924],[1.64,0.8356],[1.68,0.875],[1.72,0.911],[1.76,0.944],[1.8,0.9741],[1.84,1.0016],[1.88,1.0268],[1.92,1.05],[1.96,1.0711],[2,1.0905],[2.04,1.1081],[2.08,1.124],[2.12,1.138],[2.16,1.1506],[2.2,1.1617],[2.24,1.1714],[2.28,1.1797],[2.32,1.1863],[2.36,1.1916],[2.4,1.1956],[2.44,1.1984],[2.48,1.1998],[2.52,1.1996],[2.56,1.1982],[2.6,1.1955],[2.64,1.1915],[2.68,1.1862],[2.72,1.1793],[2.76,1.171],[2.8,1.1612],[2.84,1.1501],[2.88,1.1374],[2.92,1.1232],[2.96,1.1074],[3,1.0898],[3.04,1.0704],[3.08,1.0492],[3.12,1.0259],[3.16,1.0004],[3.2,0.9727],[3.24,0.9424],[3.28,0.9094],[3.32,0.8734],[3.36,0.8338],[3.4,0.7901],[3.44,0.742],[3.48,0.6878],[3.52,0.6265],[3.56,0.5558],[3.6,0.4716]]
SZ = np.array(sec)
def bx(z): return float(np.interp(z, SZ[:,0], SZ[:,1]))
sk = lambda y, z: g.skin_x(y, z)
P3 = {'W1': (1.1716, 6.608, 2.757), 'W2': (1.1717, 7.399, 2.757), 'W3': (1.1718, 8.188, 2.757), 'W4': (1.1718, 8.979, 2.757),
      'DOC': (sk(3.6279, 2.5512), 3.6279, 2.5512), 'EXT': (sk(4.0339, 1.8942), 4.0339, 1.8942),
      'WIL': (bx(2.5081), 4.709, 2.5081), 'ST3': (bx(2.2623), 6.102, 2.2623)}
P2 = {'W1': (1086.5, 490), 'W2': (1237, 492), 'W3': (1382, 494.5), 'W4': (1522, 497),
      'DOC': (480, 510), 'EXT': (545.5, 665.5), 'WIL': (701.5, 538.5), 'ST3': (990.5, 602.5)}
import os
SIG = {'ST3': 4.0, 'EXT': 2.5, 'WIL': 2.0}
if os.environ.get('MODE')=='A': SIG.update({'DOC':1e3,'EXT':1e3,'WIL':1e3,'ST3':1e3})
ring = np.array([(x, 2.05, z) for x, z in g.nose_ring(2.05)] + [(-x, 2.05, z) for x, z in g.nose_ring(2.05)[::-1]])
ring_obs = [(70, 547), (52, 578), (39, 640), (39, 690), (50, 733), (66, 749), (86, 725), (93, 665), (88, 590)]
zz = np.linspace(1.9, 3.3, 40)
dfwd = np.array([(bx(z), 5.10, z) for z in zz]); daft = np.array([(bx(z), 5.86, z) for z in zz])
door_obs = [('f', (775, 400)), ('f', (786.5, 540)), ('a', (940, 540)), ('t', (830, 343)), ('t', (870, 346))]
zt = 3.44; dtop = np.array([(bx(zt), y, zt) for y in np.linspace(5.16, 5.80, 20)])
def proj(X, p):
    rv, tv, f = p[:3], p[3:6], p[6]
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def dpoly(q, P):
    best = 1e9
    for a, b in zip(P[:-1], P[1:]):
        ab = b-a; t = np.clip(np.dot(q-a, ab)/max(np.dot(ab, ab), 1e-12), 0, 1); best = min(best, np.linalg.norm(q-(a+t*ab)))
    return best
keys = list(P3)
SECS = []
for y in np.arange(2.2, 5.6, 0.02):
    rr = g.nose_ring(y); SECS.append(np.array([(x, y, z) for x, z in rr if z > max(q[1] for q in rr)-0.45] + [(-x, y, z) for x, z in rr if z > max(q[1] for q in rr)-0.45]))
rr = g.nose_ring(5.6)
for y in np.arange(5.6, 9.6, 0.05):
    SECS.append(np.array([(x, y, z) for x, z in rr if z > max(q[1] for q in rr)-0.45] + [(-x, y, z) for x, z in rr if z > max(q[1] for q in rr)-0.45]))
ALLS = np.concatenate(SECS); NS = [len(s) for s in SECS]
top_obs = [(405, 315), (430, 307), (455, 301), (480, 295), (505, 291), (530, 288), (555, 287), (580, 288), (605, 287), (630, 287), (705, 286), (855, 292), (880, 293), (905, 295), (930, 295), (955, 295), (1130, 303)]
def top_env(p):
    P = proj(ALLS, p); i = 0; env = []
    for n in NS:
        q = P[i:i+n]; j = np.argmin(q[:, 1]); env.append(q[j]); i += n
    env = np.array(env); o = np.argsort(env[:, 0]); return env[o]
def resid(p, detail=False):
    r = []; d = {}
    pr = proj([P3[k] for k in keys], p)
    for k, q in zip(keys, pr):
        e = q-np.array(P2[k]); s = SIG.get(k, 1.5); r += list(e/s); d[k] = float(np.linalg.norm(e))
    R = proj(ring, p)
    for i, o in enumerate(ring_obs):
        e = dpoly(np.array(o, float), R); r.append(e/3.0); d['ring%d' % i] = e
    F = proj(dfwd, p); A = proj(daft, p)
    for i, (w, o) in enumerate(door_obs):
        e = dpoly(np.array(o, float), {'f': F, 'a': A, 't': proj(dtop, p)}[w]); r.append(e/2.0); d['door%d' % i] = e
    E = top_env(p)
    for i, o in enumerate(top_obs):
        e = float(np.interp(o[0], E[:, 0], E[:, 1]))-o[1]; r.append(e/2.5); d['top%d' % i] = e
    return (np.array(r), d) if detail else np.array(r)
X = np.array([P3[k] for k in keys]); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.geomspace(800, 30000, 200):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    try: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    except cv2.error: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_EPNP)
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    p = np.r_[rv.ravel(), tv.ravel(), f]
    c = float(np.sum(resid(p)**2))
    if best is None or c < best[0]: best = (c, p)
sol = least_squares(resid, best[1], x_scale=np.r_[0.01, 0.01, 0.01, 0.05, 0.05, 0.05, 100])
p = sol.x; r, d = resid(p, True)
R, _ = cv2.Rodrigues(p[:3]); C = (-R.T @ p[3:6])
print('f %.0f  cam BL %.2f STA %.2f WL %.2f  cost %.1f' % (p[6], *C, np.sum(r**2)))
for k, v in d.items(): print('  %-6s %5.1f px' % (k, v))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_side_%s.json' % os.environ.get('MODE','B'), 'w'))
pr = proj([P3[k] for k in keys], p)
for k, q in zip(keys, pr): print('%-4s obs %s proj (%.1f, %.1f)' % (k, P2[k], *q))
