# camera from the LH glazing (windshield outline edges + side-window corner arcs), then side-window edge BL by ray / side-view-line intersection
import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
from scipy.optimize import least_squares
IMG, PICKS, OUT = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
im = cv2.imread(IMG); H, W = im.shape[:2]
gr = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.0)
def samp(x, y): return cv2.getRectSubPix(gr, (1, 1), (float(x), float(y)))[0, 0]
sk = lambda s, w: (g.skin_x(s, w), s, w)
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
P3 = {'WS_IB': g.ws_pt(0.06, 2.836), 'WS_IT': g.ws_pt(0.06, 3.2378), 'WS_OT': g.ws_pt(0.6216, 3.2641), 'WS_OB': g.ws_pt(0.8243, 2.8674),
      'SW_FB': sk(3.5277, 2.8745), 'SW_FT': sk(3.7791, 3.2687), 'SW_AT': sk(4.2844, 3.3033), 'SW_AB': sk(4.36, 2.7768)}
keys = [k for k in P3 if k in PICKS]; X = np.array([P3[k] for k in keys]); x = np.array([PICKS[k] for k in keys], float)
def proj(Xp, p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]]); return cv2.projectPoints(np.asarray(Xp, float), p[:3], p[3:6], K, np.array([p[7], 0, 0, 0.]))[0].reshape(-1, 2)
best = None
for f in np.geomspace(400, 20000, 120):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    try: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    except cv2.error: ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_EPNP)
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    pp = np.r_[rv.ravel(), tv.ravel(), f, 0.0]; c = float(((proj(X, pp)-x)**2).sum())
    if best is None or c < best[0]: best = (c, pp)
p = best[1]
WSo = np.array([g.ws_pt(a, b) for a, b in dens(list(g.WS), 0.02)])
SWl = dens(list(g.SW), 0.01); SWc = np.array(g.SW_C)
SWcorner = np.array([sk(a, b) for a, b in SWl if np.min(np.hypot(SWc[:, 0]-a, SWc[:, 1]-b)) < 0.06])
cenW = None
def detect(P3o, p, rng=10, cen3=None):
    Q = proj(P3o, p); c0 = proj([cen3], p)[0]; obs = []
    for i in range(len(Q)):
        a = Q[max(i-1, 0)]; b = Q[min(i+1, len(Q)-1)]; t = b-a; t /= np.linalg.norm(t)+1e-9; n = np.array([t[1], -t[0]])
        if np.dot(Q[i]-c0, n) < 0: n = -n
        ss = np.arange(-rng, rng+0.01, 0.25); prof = np.array([samp(*(Q[i]+s_*n)) for s_ in ss]); gd = np.gradient(prof)
        j = int(np.argmax(gd))
        if gd[j] > 8 and 2 < j < len(ss)-3: obs.append((i, Q[i]+ss[j]*n, n))
    return obs
cW = g.ws_pt(0.44, 3.05); cS = sk(3.95, 3.05)
def resp(pp): return ((proj(X, pp)-x)/2.0).ravel()
for it in range(6):
    oW = detect(WSo, p, cen3=cW); oS = detect(SWcorner, p, cen3=cS)
    def res(pp):
        QW = proj(WSo, pp); QS = proj(SWcorner, pp)
        return np.r_[[np.dot(QW[i]-q, n) for i, q, n in oW], [np.dot(QS[i]-q, n) for i, q, n in oS], resp(pp)*(0.5 if it < 2 else 0.1), pp[7]/0.05*2]
    p = least_squares(res, p, x_scale=np.r_[[0.01]*3, [0.05]*3, max(p[6]*0.05, 10), 0.02], loss='soft_l1', f_scale=2.0).x
r = res(p)[:len(oW)+len(oS)]
R_, _ = cv2.Rodrigues(p[:3]); C = (-R_.T @ p[3:6]).ravel(); K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]])
print('camera f %.0f k1 %.3f C %s | WS %d + SW corner %d edge pts rms %.2f px | pick resid %s' % (p[6], p[7], C.round(2), len(oW), len(oS), np.sqrt((r**2).mean()), np.round(np.linalg.norm(proj(X, p)-x, axis=1), 1)))
def ray(q):
    u = cv2.undistortPoints(np.array([[q]], float), K, np.array([p[7], 0, 0, 0.])).ravel(); d = R_.T @ np.array([u[0], u[1], 1.0]); return d/np.linalg.norm(d)
segs = {'bottom': (g.SW_C[0], g.SW_C[3]), 'top': (g.SW_C[1], g.SW_C[2]), 'aft': (g.SW_C[2], g.SW_C[3])}
out = {'cam': p.tolist(), 'C': C.tolist()}
for nm, (A, B) in segs.items():
    A = np.array(A); B = np.array(B); rows = []
    for t in np.linspace(0.08, 0.92, 22):
        s, w = A+(B-A)*t; q0 = proj([sk(s, w)], p)[0]; q1 = proj([sk(*(A+(B-A)*(t+0.01)))], p)[0]
        tt = (q1-q0)/np.linalg.norm(q1-q0); n = np.array([tt[1], -tt[0]]); cen = proj([cS], p)[0]
        if np.dot(q0-cen, n) < 0: n = -n
        ss = np.arange(-28, 28.01, 0.25); prof = np.array([samp(*(q0+s_*n)) for s_ in ss]); gd = np.gradient(prof); j = int(np.argmax(gd)); q = q0+ss[j]*n
        d = ray(q); e = B-A; nn = np.array([-e[1], e[0]]); tr = np.dot(A-C[1:], nn)/np.dot(d[1:], nn); X3 = C+tr*d
        # BL sensitivity: mm of BL per px of edge offset (finite difference)
        d2 = ray(q+n); tr2 = np.dot(A-C[1:], nn)/np.dot(d2[1:], nn); X4 = C+tr2*d2
        rows.append(dict(t=float(t), sta=float(X3[1]), wl=float(X3[2]), bl=float(X3[0]), bl_model=float(g.skin_x(X3[1], X3[2])), off_px=float(ss[j]), g=float(gd[j]), mm_per_px=float(abs(X4[0]-X3[0])*1000)))
    out[nm] = rows
    print(nm, ' '.join('%.2f:%+.0f(%.0f/px,g%.0f)' % (r_['sta'], (r_['bl']-r_['bl_model'])*1000, r_['mm_per_px'], r_['g']) for r_ in rows[::2]))
json.dump(out, open(OUT, 'w'))
