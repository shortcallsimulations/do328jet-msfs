import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
W, H = 1600, 1106
p = np.array(json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'cam_side_A.json'))['p'])
rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]]); R, _ = cv2.Rodrigues(rv); C = (-R.T @ tv).ravel()
def proj(X):
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def ray_plane(q):
    d = R.T @ np.linalg.solve(K, np.array([q[0], q[1], 1.0])); n = np.array(g.WS_N); P0 = np.array(g.ws_pt(0.06, 2.836))
    t = np.dot(P0-C, n)/np.dot(d, n); return C+t*d
im = cv2.imread('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg')
gr = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.8)
def sample(pt): return cv2.getRectSubPix(gr, (1, 1), (float(pt[0]), float(pt[1])))[0, 0]
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
OL = dens(list(g.WS), 0.03); P2 = proj([g.ws_pt(x, z) for x, z in OL]); cen = P2.mean(0)
out = []
for i in range(len(P2)):
    a = P2[i-1]; b = P2[(i+1) % len(P2)]; t = b-a; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]])
    if np.dot(P2[i]-cen, n) < 0: n = -n
    ss = np.arange(-10, 10.01, 0.25); prof = np.array([sample(P2[i]+s*n) for s in ss]); gd = np.gradient(prof)
    j = int(np.argmax(gd)); q = P2[i]+ss[j]*n; X = ray_plane(q)
    out.append((OL[i][0], OL[i][1], float(ss[j]), float(gd[j]), float(X[0]), float(X[2]), *P2[i], *n))
json.dump(out, open('ws_meas.json', 'w'))
for r in out: print('model BL %.3f WL %.3f  off %+5.2f px  g %5.1f  -> photo BL %.3f WL %.3f' % r[:6])
