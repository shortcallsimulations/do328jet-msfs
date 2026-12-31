import numpy as np, cv2, json
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg'); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(int)
gb = cv2.GaussianBlur(g.astype(np.uint8), (3, 3), 0).astype(int)
# approximate screen centres (full-res px) and half sizes
C = {'PFD_L': (1950, 1810), 'MFD_L': (2345, 1790), 'EICAS': (2905, 1790), 'MFD_R': (3460, 1790), 'PFD_R': (3860, 1810)}
TH = 14
def run_edge(line, start, step):
    """walk from start (inside the screen) in direction step until a bezel pixel run (>= TH for 4 px) begins; return the
       sub-pixel crossing of TH between the last dark and the first bright pixel"""
    i = start
    n = len(line)
    while 0 < i < n-5:
        if all(line[i+step*k] >= TH for k in range(4)):
            a, b = line[i-step], line[i]
            frac = (TH-a)/max(1e-6, (b-a)); return (i-step)+step*frac
        i += step
    return None
res = {}
for k, (cx, cy) in C.items():
    # coarse: centre row / column, ignoring symbology by requiring a 4-px bright run of BEZEL level (>= TH) - text is also bright;
    # so instead walk from OUTSIDE (far bezel) inward: first pixel < TH (dark) followed by 6 dark pixels
    def walk_in(line, start, step):
        i = start
        while 0 < i < len(line)-7:
            if all(line[i+step*k] < TH for k in range(7)):
                a, b = line[i-step], line[i]
                frac = (a-TH)/max(1e-6, (a-b)); return (i-step)+step*frac
            i += step
        return None
    row = gb[cy]; col = gb[:, cx]
    xl = walk_in(row, cx-230, 1); xr = walk_in(row, cx+230, -1); yt = walk_in(col, cy-260, 1); yb = walk_in(col, cy+260, -1)
    res[k] = dict(coarse=(xl, xr, yt, yb))
    # fine: many rows / cols
    L, R, T, B = [], [], [], []
    for y in np.linspace(yt+0.18*(yb-yt), yb-0.18*(yb-yt), 25).astype(int):
        a = walk_in(gb[y], int(xl)-18, 1); b = walk_in(gb[y], int(xr)+18, -1)
        if a and abs(a-xl) < 15: L.append((a, y))
        if b and abs(b-xr) < 15: R.append((b, y))
    for x in np.linspace(xl+0.18*(xr-xl), xr-0.18*(xr-xl), 25).astype(int):
        a = walk_in(gb[:, x], int(yt)-18, 1); b = walk_in(gb[:, x], int(yb)+18, -1)
        if a and abs(a-yt) < 15: T.append((x, a))
        if b and abs(b-yb) < 15: B.append((x, b))
    res[k].update(L=L, R=R, T=T, B=B)
    print(k, 'coarse', [round(v, 1) if v else None for v in (xl, xr, yt, yb)], 'n', len(L), len(R), len(T), len(B))

def fitline(P, vertical):
    P = np.array(P, float)
    if vertical:   # x = a*y + b
        A = np.c_[P[:, 1], np.ones(len(P))]; sol, *_ = np.linalg.lstsq(A, P[:, 0], rcond=None)
        r = P[:, 0]-A @ sol
    else:          # y = a*x + b
        A = np.c_[P[:, 0], np.ones(len(P))]; sol, *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
        r = P[:, 1]-A @ sol
    keep = np.abs(r) < max(1.0, 2.5*np.std(r))
    P2 = P[keep]
    if vertical: A = np.c_[P2[:, 1], np.ones(len(P2))]; sol, *_ = np.linalg.lstsq(A, P2[:, 0], rcond=None); r = P2[:, 0]-A @ sol
    else: A = np.c_[P2[:, 0], np.ones(len(P2))]; sol, *_ = np.linalg.lstsq(A, P2[:, 1], rcond=None); r = P2[:, 1]-A @ sol
    return sol, float(np.sqrt(np.mean(r**2))), int(keep.sum())
def inter(h, v):
    (a1, b1), (a2, b2) = h, v           # y = a1 x + b1 ; x = a2 y + b2
    y = (a1*b2+b1)/(1-a1*a2); x = a2*y+b2; return [float(x), float(y)]
out = {}; vis = im.copy()
for k, d in res.items():
    o = {}
    lines = {}
    for side, vert in (('L', True), ('R', True), ('T', False), ('B', False)):
        if len(d[side]) >= 8:
            sol, rms, n = fitline(d[side], vert); lines[side] = sol; o['fit_'+side] = (round(rms, 2), n)
    for cn, (h, v) in (('tl', ('T', 'L')), ('tr', ('T', 'R')), ('bl', ('B', 'L')), ('br', ('B', 'R'))):
        if h in lines and v in lines: o[cn] = inter(lines[h], lines[v])
    o['lines'] = {kk: [float(x) for x in vv] for kk, vv in lines.items()}
    out[k] = o
    for cn in ('tl', 'tr', 'bl', 'br'):
        if cn in o: cv2.circle(vis, (int(o[cn][0]), int(o[cn][1])), 7, (0, 0, 255), 2)
    for side in ('L', 'R', 'T', 'B'):
        for (x, y) in d[side]: cv2.circle(vis, (int(x), int(y)), 2, (0, 255, 0), -1)
    print(k, {cn: [round(v, 1) for v in o[cn]] for cn in ('tl', 'tr', 'bl', 'br') if cn in o}, {kk: v for kk, v in o.items() if kk.startswith('fit')})
json.dump(out, open('/tmp/claude-0/uhq/screens.json', 'w'), indent=1)
cv2.imwrite('/tmp/claude-0/uhq/screens_vis.jpg', cv2.resize(vis[1500:2150, 1700:4150], (1225, 325)))

