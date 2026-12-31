import sys, json; sys.path.insert(0, '/home/claude/do328/ns')
from geo import *; from surf import *; from trace import *
def load_cam(name):
    c = json.load(open('/home/claude/do328/ns/cams/%s.json' % name)); return Cam(c['p'], c['W'], c['H'])
def compare(name, photo, side, rows, direction, search=(-5, 45), min_jump=12, ylim=None, umax=None, umin=None, X_=None, Z_=None, verbose=True):
    """per image row: model silhouette x (tangent points of the nose surface, STA <= 5.6) vs traced photo edge; returns records"""
    cam = load_cam(name); L = lum(photo)
    pts = silhouette(cam, side=side, X_=X_, Z_=Z_); uv = cam.proj(np.array([p[0] for p in pts]))
    rec = []
    for y in rows:
        cand = [(q, p) for q, p in zip(uv, pts) if abs(q[1]-y) < 3 and (umax is None or q[0] < umax) and (umin is None or q[0] > umin)]
        if not cand: continue
        # outermost tangent point in the search direction
        q, p = (min if direction < 0 else max)(cand, key=lambda t: t[0][0])
        tr = trace_rows(L, [y], [q[0]], direction, search, min_jump)[0]
        P, n, i, k = p
        # pixel size at P along the image direction of n: project P and P+1cm*n
        d = cam.proj(np.array([P, P+0.01*n])); px_per_cm = np.linalg.norm(d[1]-d[0])
        # image-space unit vector of n
        un = (d[1]-d[0])/max(px_per_cm, 1e-9)
        dx = (tr[1]-q[0]) if tr[1] == tr[1] else np.nan          # signed, along the row
        off_cm = (dx*un[0])/px_per_cm if dx == dx else np.nan     # component along n's image direction (row offset projected)
        # correct for the row-vs-normal angle: offset along n = dx * un_x / |un|^2 ... (un is unit) -> displacement along n needed
        rec.append(dict(y=y, u_model=float(q[0]), u_photo=tr[1], jump=tr[2], P=P.tolist(), n=n.tolist(), STA=float(P[1]), th=float(np.degrees(np.interp(k, range(len(TH)), TH))),
                        px_per_cm=float(px_per_cm), dn_cm=float(dx/(un[0]*px_per_cm)) if dx == dx and abs(un[0]) > 0.2 else np.nan))
        if verbose:
            r = rec[-1]; print('y %4d STA %.2f th %3.0f  model %.1f photo %s  dn %s cm  (%.2f px/cm, jump %.0f)' % (y, r['STA'], r['th'], r['u_model'], '%.1f' % r['u_photo'] if r['u_photo'] == r['u_photo'] else ' nan', '%+.1f' % r['dn_cm'] if r['dn_cm'] == r['dn_cm'] else ' nan', px_per_cm, r['jump']))
    return rec
