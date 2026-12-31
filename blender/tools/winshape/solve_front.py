import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from scipy.optimize import least_squares
W, H = 960, 1292
ring = np.array([(x, 2.05, z) for x, z in g.nose_ring(2.05)] + [(-x, 2.05, z) for x, z in g.nose_ring(2.05)[::-1]])
ring_obs = [(465, 504), (465, 1039), (138, 760), (789, 760)]
# full sections for silhouettes
SECS = []
for y in list(np.arange(2.1, 5.6, 0.04))+list(np.arange(5.6, 9.0, 0.1)):
    rr = g.nose_ring(min(y, 5.6)); SECS.append(np.array([(x, y, z) for x, z in rr]+[(-x, y, z) for x, z in rr]))
ALLS = np.concatenate(SECS)
silL = [(108, 500), (88, 560), (75, 620), (70, 680), (76, 740)]          # image left = aircraft RH (x<0)
silR = [(849, 460), (862, 500), (870, 540), (878, 600), (880, 650)]
def proj(X, p):
    rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def dpoly(q, P):
    a = P[:-1]; b = P[1:]; ab = b-a; t = np.clip(np.einsum('ij,ij->i', q-a, ab)/np.maximum(np.einsum('ij,ij->i', ab, ab), 1e-12), 0, 1)
    return float(np.min(np.linalg.norm(q-(a+t[:, None]*ab), axis=1)))
def sil(P, yq, side):
    m = np.abs(P[:, 1]-yq) < 1.5
    if not m.any(): return None
    return P[m, 0].min() if side < 0 else P[m, 0].max()
def resid(p, detail=False):
    r = []; d = {}
    R = proj(ring, p)
    for i, o in enumerate(ring_obs):
        e = dpoly(np.array(o, float), R); r.append(e/2.0); d['ring%d' % i] = e
    P = proj(ALLS, p)
    for side, obs in ((-1, silL), (1, silR)):
        for o in obs:
            s = sil(P, o[1], side); e = (s-o[0]) if s is not None else 50.0; r.append(e/4.0); d['sil%+d_%d' % (side, o[1])] = e
    return (np.array(r), d) if detail else np.array(r)
best = None
for dist in (3.0, 4.5, 6.5):
    f = 651*dist/1.104
    if True:
        for pitch in (-6, 0, 6):
            # camera at (0, 2.05-dist, z) looking +y (aft)
            Cz = 1.95+dist*np.tan(np.radians(-pitch))
            Rm = np.array([[-1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # world->cam: x_cam = -x (image right = aircraft LH... check), y_cam = -z, z_cam = y
            Rm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
            a = np.radians(pitch); Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
            Rc = Rx @ Rm; C = np.array([0, 2.05-dist, Cz]); t = -Rc @ C; rv, _ = cv2.Rodrigues(Rc)
            p0 = np.r_[rv.ravel(), t, f]
            try: sol = least_squares(resid, p0, x_scale=np.r_[0.01, 0.01, 0.01, 0.05, 0.05, 0.05, 50], max_nfev=120)
            except Exception: continue
            if best is None or sol.cost < best.cost: best = sol
p = best.x; r, d = resid(p, True); Rr, _ = cv2.Rodrigues(p[:3]); C = -Rr.T @ p[3:6]
print('f %.0f cam BL %.3f STA %.3f WL %.3f cost %.2f' % (p[6], *C, best.cost))
for k, v in d.items(): print('  %-10s %6.1f' % (k, v))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_front.json', 'w'))
