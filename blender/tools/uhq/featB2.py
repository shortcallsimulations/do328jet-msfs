import cv2, numpy as np, json, sys
sys.path.insert(0, '/tmp/claude-0/uhq'); from edge import *
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/cockpit main panel.jpg')
gy = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
vis = im.copy(); out = {}
def E(p0, p1, hw=7, pol=-1, n=40):
    m, d, pts, e = edge_line(gy, p0, p1, hw=hw, pol=pol, trim=0.0, n=n, smooth=1.0)
    k = np.abs(e) < 3*max(np.median(np.abs(e))*1.5, 0.3)
    for p in pts[k]: cv2.circle(vis, tuple(np.round(p).astype(int)), 1, (0, 255, 0), -1)
    return (m, d), float(np.sqrt(np.mean(e[k]**2)))
def poly(name, V, hw=7, pol=-1, frac=0.2):
    V = np.array(V, float); L = []; rr = []
    for i in range(len(V)):
        a, b = V[i], V[(i+1) % len(V)]; t = b-a
        l, r = E(a+frac*t, b-frac*t, hw=hw, pol=pol); L.append(l); rr.append(round(r, 2))
    C = np.array([isect(L[i-1], L[i]) for i in range(len(L))])
    out[name] = C.tolist(); print(name, np.round(C, 1).tolist(), rr)
    return C
# FGP outer (clockwise TL TR BR BL), from the gridded crops
poly('FGP', [(1635, 811), (2656, 811), (2656, 997), (1635, 997)], hw=8)
# chronometer octagons (clockwise from top-left chamfer start): vertices from g_B_chrL / g_B_chrR (approx)
def octv(x0, x1, y0, y1, c):
    return [(x0+c, y0), (x1-c, y0), (x1, y0+c), (x1, y1-c), (x1-c, y1), (x0+c, y1), (x0, y1-c), (x0, y0+c)]
poly('CHR_L', octv(1291.7, 1431.7, 855, 1008.3, 27), hw=5)
poly('CHR_R', octv(2862, 2997, 855, 1008, 27), hw=5)
json.dump(out, open('/tmp/claude-0/uhq/featB2.json', 'w'))
for k, c in (('FGP', (2145, 905)), ('CHR_L', (1360, 930)), ('CHR_R', (2930, 930))):
    x, y = c; h = 110 if k != 'FGP' else 120
    t = vis[y-h:y+h, x-h-(420 if k == 'FGP' else 0):x+h+(420 if k == 'FGP' else 0)]
    cv2.imwrite('/tmp/claude-0/uhq/vB2_%s.png' % k, cv2.resize(t, None, fx=2 if k != 'FGP' else 1, fy=2 if k != 'FGP' else 1, interpolation=cv2.INTER_NEAREST))
