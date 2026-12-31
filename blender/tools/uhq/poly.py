import cv2, numpy as np, json, sys
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg')
g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (5, 5), 0)
def fitpoly(x0, y0, x1, y1, n, thr, name, seed=None):
    c = g[y0:y1, x0:x1]
    m = (c < thr).astype(np.uint8)*255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if seed is not None:
        cs = [k for k in cs if cv2.pointPolygonTest(k, (seed[0]-x0, seed[1]-y0), False) >= 0]
    k = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(k)
    eps = 2.0
    while True:
        ap = cv2.approxPolyDP(hull, eps, True)
        if len(ap) <= n: break
        eps *= 1.15
    ap = ap[:, 0, :].astype(float)
    pts = k[:, 0, :].astype(float)
    # refine: assign contour points to nearest polygon edge (excluding near-vertex points), fit lines, intersect neighbours
    L = []
    for i in range(len(ap)):
        a, b = ap[i], ap[(i+1) % len(ap)]
        d = b-a; ln = np.linalg.norm(d); t = d/ln; nrm = np.array([-t[1], t[0]])
        s = (pts-a) @ t; e = (pts-a) @ nrm
        sel = pts[(s > 0.15*ln) & (s < 0.85*ln) & (np.abs(e) < 4)]
        if len(sel) < 5: sel = np.array([a, b])
        vx, vy, cx, cy = cv2.fitLine(sel.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).flatten()
        L.append((np.array([cx, cy]), np.array([vx, vy])))
    V = []
    for i in range(len(L)):
        (p1, d1), (p2, d2) = L[i-1], L[i]
        A = np.array([d1, -d2]).T; st = np.linalg.solve(A, p2-p1); V.append(p1+st[0]*d1)
    V = np.array(V)+[x0, y0]
    vis = cv2.cvtColor(c, cv2.COLOR_GRAY2BGR)
    cv2.polylines(vis, [np.round(V-[x0, y0]).astype(np.int32)], True, (0, 0, 255), 1)
    vis = cv2.resize(vis, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite('/tmp/claude-0/uhq/poly_%s.png' % name, vis)
    return V
out = {}
out['CHR_L'] = fitpoly(2040, 1255, 2230, 1430, 8, 105, 'CHR_L').tolist()
out['CHR_R'] = fitpoly(3570, 1255, 3770, 1430, 8, 105, 'CHR_R').tolist()
out['FGP'] = fitpoly(2370, 1195, 3440, 1450, 4, 90, 'FGP').tolist()
for k, v in out.items(): print(k, np.round(v, 1).tolist())
json.dump(out, open('/tmp/claude-0/uhq/gs_poly.json', 'w'))
