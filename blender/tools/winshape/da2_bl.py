import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
from scipy.optimize import least_squares
IMG = '/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/25c6a668-image.jpg'
W, H = 1600, 1067
im = cv2.imread(IMG); gr = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.0)
def samp(x, y): return cv2.getRectSubPix(gr, (1, 1), (float(x), float(y)))[0, 0]
sk = lambda s, w: (g.skin_x(s, w), s, w)
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
def proj(Xp, p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]])
    return cv2.projectPoints(np.asarray(Xp, float), p[:3], p[3:6], K, np.array([p[7], 0, 0, 0.]))[0].reshape(-1, 2)
p = np.array(json.load(open('cam_da2.json'))['p'])
# 1) camera re-solve: windshield outline edges (flat bundle plane) + side-window corner arcs only (bundle corners)
WSo = np.array([g.ws_pt(a, b) for a, b in dens(list(g.WS), 0.02)])
SWl = dens(list(g.SW), 0.01); SWc = np.array(g.SW_C)
SWcorner = np.array([sk(a, b) for a, b in SWl if np.min(np.hypot(SWc[:, 0]-a, SWc[:, 1]-b)) < 0.06])
def detect(P3, p, rng=10):
    Q = proj(P3, p); cen = Q.mean(0) if len(P3) > 20 else None; obs = []
    for i in range(len(Q)):
        a = Q[max(i-1, 0)]; b = Q[min(i+1, len(Q)-1)]; t = b-a; t /= np.linalg.norm(t)+1e-9; n = np.array([t[1], -t[0]])
        c0 = Q.mean(0) if cen is None else cen
        if np.dot(Q[i]-c0, n) < 0: n = -n
        ss = np.arange(-rng, rng+0.01, 0.25); prof = np.array([samp(*(Q[i]+s_*n)) for s_ in ss]); gd = np.gradient(prof)
        j = int(np.argmax(gd))
        if gd[j] > 8 and 2 < j < len(ss)-3: obs.append((i, Q[i]+ss[j]*n, n))
    return obs
for it in range(5):
    oW = detect(WSo, p); oS = detect(SWcorner, p)
    def res(pp):
        QW = proj(WSo, pp); QS = proj(SWcorner, pp)
        return np.r_[[np.dot(QW[i]-q, n) for i, q, n in oW], [np.dot(QS[i]-q, n) for i, q, n in oS], pp[7]/0.05*2]
    p = least_squares(res, p, x_scale=np.r_[[0.01]*3, [0.05]*3, 50, 0.02], loss='soft_l1', f_scale=2.0).x
r = res(p)[:-1]; print('camera: WS %d + SW corner %d edge pts, rms %.2f px' % (len(oW), len(oS), np.sqrt((r**2).mean())))
json.dump({'p': p.tolist()}, open('cam_da2b.json', 'w'))
# 2) trace the side-window bottom / top / aft edges in the photo: search along the model outline normal (+-28 px), dark glass/seal -> bright frame
segs = {'bottom': (g.SW_C[0], g.SW_C[3]), 'top': (g.SW_C[1], g.SW_C[2]), 'aft': (g.SW_C[2], g.SW_C[3])}
R_, _ = cv2.Rodrigues(p[:3]); C = (-R_.T @ p[3:6]).ravel(); K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1.]])
def ray(q):
    u = cv2.undistortPoints(np.array([[q]], float), K, np.array([p[7], 0, 0, 0.])).ravel()
    d = R_.T @ np.array([u[0], u[1], 1.0]); return d/np.linalg.norm(d)
out = {}
for nm, (A, B) in segs.items():
    A = np.array(A); B = np.array(B); rows = []
    for t in np.linspace(0.08, 0.92, 22):
        s, w = A+(B-A)*t; X = np.array(sk(s, w)); q0 = proj([X], p)[0]
        X2 = np.array(sk(*(A+(B-A)*(t+0.01)))); q1 = proj([X2], p)[0]; tt = (q1-q0)/np.linalg.norm(q1-q0); n = np.array([tt[1], -tt[0]])
        # outward = away from window centre
        cen = proj([sk(3.95, 3.05)], p)[0]
        if np.dot(q0-cen, n) < 0: n = -n
        ss = np.arange(-28, 28.01, 0.25); prof = np.array([samp(*(q0+s_*n)) for s_ in ss]); gd = np.gradient(prof)
        j = int(np.argmax(gd)); q = q0+ss[j]*n
        # 3D: ray through q meets the side-view outline (STA, WL) line A-B: solve for the ray point whose (y, z) is on the line
        d = ray(q); e = B-A; nn = np.array([-e[1], e[0]])          # 2D normal of the line in (STA, WL)
        tr = np.dot(A-C[1:], nn)/np.dot(d[1:], nn); P3 = C+tr*d
        rows.append(dict(t=float(t), sta=float(P3[1]), wl=float(P3[2]), bl=float(P3[0]), bl_model=float(g.skin_x(P3[1], P3[2])), off_px=float(ss[j]), g=float(gd[j]), q=q.tolist()))
    out[nm] = rows
    print(nm)
    for rr in rows: print('  STA %.3f WL %.3f  BL photo %.3f model %.3f  d %+5.0f mm  (edge %+5.1f px, grad %4.0f)' % (rr['sta'], rr['wl'], rr['bl'], rr['bl_model'], (rr['bl']-rr['bl_model'])*1000, rr['off_px'], rr['g']))
json.dump(out, open('da2_bl.json', 'w'))
