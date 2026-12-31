import numpy as np, cv2
def edge_line(g, p0, p1, hw=20, pol=0, trim=0.15, n=60, step=0.25, smooth=1.5):
    """refine a straight edge near segment p0-p1 in float image g. pol=+1: brighter on the left-normal side... uses gradient along normal n=(-t.y,t.x).
    pol>0 keeps rising edges (dark->bright along +normal), pol<0 falling, 0 any. returns (pt, dir, pts, resid)"""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    t = p1-p0; L = np.linalg.norm(t); t /= L; nn = np.array([-t[1], t[0]])
    offs = np.arange(-hw, hw+step, step)
    pts = []
    for s in np.linspace(trim, 1-trim, n):
        c = p0+s*L*t
        xs = (c[0]+offs*nn[0]).astype(np.float32); ys = (c[1]+offs*nn[1]).astype(np.float32)
        # average across a short tangent window (3 px)
        prof = np.zeros(len(offs))
        for dt in (-1.5, 0, 1.5):
            prof += cv2.remap(g, (xs+dt*t[0]).astype(np.float32).reshape(1, -1), (ys+dt*t[1]).astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR).ravel()
        if smooth: prof = cv2.GaussianBlur(prof.reshape(1, -1), (0, 0), smooth/step).ravel()
        d = np.gradient(prof)
        if pol > 0: k = np.argmax(d)
        elif pol < 0: k = np.argmin(d)
        else: k = np.argmax(np.abs(d))
        if 0 < k < len(d)-1:
            a, b, cc = d[k-1], d[k], d[k+1]; den = a-2*b+cc; dk = 0.5*(a-cc)/den if den != 0 else 0
        else: dk = 0
        pts.append(c+(offs[0]+(k+dk)*step)*nn)
    pts = np.array(pts)
    # robust fit: iterate dropping outliers
    keep = np.ones(len(pts), bool)
    for _ in range(4):
        q = pts[keep]; m = q.mean(0); u, s, vt = np.linalg.svd(q-m); dvec = vt[0]
        nrm = np.array([-dvec[1], dvec[0]]); e = (pts-m) @ nrm
        sd = max(np.median(np.abs(e[keep]))*1.5, 0.3)
        keep = np.abs(e) < 3*sd
    return m, dvec, pts, e
def isect(l1, l2):
    (p1, d1), (p2, d2) = l1, l2
    A = np.array([d1, -d2]).T; st = np.linalg.solve(A, p2-p1); return p1+st[0]*d1
def poly_refine(g, V, hw=12, pol=0, trim=0.2, n=30):
    """refine polygon with approx vertices V (in order); returns refined vertices + lines"""
    V = np.asarray(V, float); L = []
    for i in range(len(V)):
        m, d, _, _ = edge_line(g, V[i], V[(i+1) % len(V)], hw=hw, pol=pol, trim=trim, n=n); L.append((m, d))
    out = np.array([isect(L[i-1], L[i]) for i in range(len(L))])
    return out, L
