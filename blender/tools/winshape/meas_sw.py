import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from scipy.optimize import least_squares
W, H = 1600, 1106
cam = sys.argv[1] if len(sys.argv) > 1 else 'cam_side_A.json'
p = np.array(json.load(open(cam))['p'])
rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]]); R, _ = cv2.Rodrigues(rv); C = -R.T @ tv
def proj(X):
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
im = cv2.imread('/root/.claude/uploads/9a9a11ca-cdee-517c-b2bc-673d66746a0b/09faeb0e-image.jpg')
gr = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.8)
def sample(pt):
    return cv2.getRectSubPix(gr, (1, 1), (float(pt[0]), float(pt[1])))[0, 0]
# dense outline (STA, WL) of the model side window
def dens(P, step=0.01):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
OL = dens(list(g.SW), 0.02)
X3 = np.array([(g.skin_x(s, w), s, w) for s, w in OL]); P2 = proj(X3)
cen = P2.mean(0)
res = []
for i in range(len(P2)):
    a = P2[i-1]; b = P2[(i+1) % len(P2)]; t = b-a; t /= np.linalg.norm(t); n = np.array([t[1], -t[0]])
    if np.dot(P2[i]-cen, n) < 0: n = -n            # outward
    ss = np.arange(-14, 14.01, 0.25); prof = np.array([sample(P2[i]+s*n) for s in ss])
    gd = np.gradient(prof)                          # dark inside -> bright outside: positive gradient
    j = int(np.argmax(gd)); res.append((OL[i][0], OL[i][1], float(ss[j]), float(gd[j]), *P2[i], *n))
json.dump(res, open('sw_prof.json', 'w'))
# back-project the detected 2D points onto the skin
def back(q, s0, w0):
    def fn(v):
        return proj([(g.skin_x(v[0], v[1]), v[0], v[1])])[0]-q
    return least_squares(fn, [s0, w0], x_scale=[0.01, 0.01]).x
out = []
for s, w, off, gmax, px, py, nx, ny in res:
    q = np.array([px+off*nx, py+off*ny]); sw = back(q, s, w); out.append((s, w, off, gmax, float(sw[0]), float(sw[1])))
json.dump(out, open('sw_meas.json', 'w'))
for r in out[::3]: print('model (%.3f, %.3f)  edge off %+5.2f px  grad %5.1f  -> photo (%.3f, %.3f)  d %+.0f mm' % (r[0], r[1], r[2], r[3], r[4], r[5], 1000*np.hypot(r[4]-r[0], r[5]-r[1])*np.sign(r[2])))
