import json, numpy as np, cv2, sys
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
p = json.load(open('cam_da2b.json'))['p']; rv, tv, f = np.array(p[:3]), np.array(p[3:6]), p[6]
K = np.array([[f, 0, 800], [0, f, 533.5], [0, 0, 1.]]); R, _ = cv2.Rodrigues(rv); C = -R.T @ tv; Ki = np.linalg.inv(K)
def skin_pt(s, w): return np.array([g.skin_x(s, w), s, w])
def frame(s, w):
    e = 0.004; P0 = skin_pt(s, w); ts = skin_pt(s+e, w)-skin_pt(s-e, w); tw = skin_pt(s, w+e)-skin_pt(s, w-e)
    n = np.cross(ts, tw); n /= np.linalg.norm(n); u = ts/np.linalg.norm(ts); v = np.cross(n, u); return P0, u, v, n
def backproj(px, P0, n):
    d = (R.T @ (Ki @ np.c_[px, np.ones(len(px))].T)).T; t = ((P0-C) @ n)/(d @ n); return C+d*t[:, None]
def fit_circle(xy):
    A = np.c_[2*xy, np.ones(len(xy))]; b = (xy**2).sum(1); c, *_ = np.linalg.lstsq(A, b, rcond=None); r = np.sqrt(c[2]+c[0]**2+c[1]**2); return c, r
ph = cv2.imread('da2b_undist.jpg'); gray = cv2.cvtColor(ph, cv2.COLOR_BGR2GRAY).astype(float)
def sample(P):
    x, y = P[:, 0], P[:, 1]; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x-x0; fy = y-y0
    G = gray
    return (G[y0, x0]*(1-fx)*(1-fy)+G[y0, x0+1]*fx*(1-fy)+G[y0+1, x0]*(1-fx)*fy+G[y0+1, x0+1]*fx*fy)
def measure(x0, y0, s, w, H=45, excl=30, dark_mode='ring'):
    roi = gray[y0-H:y0+H, x0-H:x0+H]; m = (roi < 70).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    pts = (c.reshape(-1, 2)+[x0-H, y0-H]).astype(np.float32)
    (ex, ey), (MA, ma), ang = cv2.fitEllipse(pts)
    dark, light = np.percentile(roi, 3), np.percentile(roi, 60); thr = 0.5*(dark+light)
    o_pts, i_pts = [], []
    for a in np.radians(np.arange(0, 360, 3)):
        d = np.array([np.cos(a), np.sin(a)]); rr = np.arange(0, H-2, 0.2); P = np.array([ex, ey])+rr[:, None]*d
        dk = sample(P) < thr
        if not dk.any(): continue
        idx = np.where(dk)[0]; runs = np.split(idx, np.where(np.diff(idx) > 1)[0]+1); run = runs[-1]
        o_pts.append(P[run[-1]])
        ad = abs(((np.degrees(a)+90) % 180)-90)
        if ad > excl and len(run) > 2: i_pts.append(P[run[0]])
    P0, u, v, n = frame(s, w); res = {}
    for lab, pp in (('outer', np.array(o_pts)), ('inner', np.array(i_pts))):
        X = backproj(pp, P0, n); xy = np.c_[(X-P0) @ u, (X-P0) @ v]; cc, r = fit_circle(xy)
        resid = np.abs(np.hypot(*(xy-cc[:2]).T)-r); res[lab] = dict(D_mm=round(2*r*1000, 1), centre_uv_mm=(cc[:2]*1000).round(1).tolist(), rms_mm=round(float(np.sqrt((resid**2).mean()))*1000, 1), n=len(pp))
    return res
if __name__ == '__main__':
    print('stby', json.dumps(measure(1015, 528, 3.357, 2.242)))
    print('main', json.dumps(measure(930, 676, 3.154, 1.871)))
