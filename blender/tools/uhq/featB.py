import cv2, numpy as np, json, sys
sys.path.insert(0, '/tmp/claude-0/uhq'); from edge import *
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/cockpit main panel.jpg')
gy = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
o = {}; vis = im.copy(); allpts = []
def E(p0, p1, hw=7, pol=-1):
    m, d, pts, e = edge_line(gy, p0, p1, hw=hw, pol=pol, trim=0.0, n=50, smooth=1.0)
    allpts.extend(pts.tolist())
    return (m, d), float(np.sqrt(np.mean(e[np.abs(e) < 3]**2)))
def montage(C, name):
    tiles = []
    for p in C:
        x, y = int(p[0]), int(p[1]); t = vis[y-30:y+30, x-30:x+30].copy()
        tiles.append(cv2.resize(t, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))
    cv2.imwrite('mt_%s.png' % name, np.hstack(tiles))
G = {'MFD_L': (1374, 1751, 1199, 1696), 'EICAS': (1963, 2333, 1201, 1695), 'MFD_R': (2543, 2920, 1199, 1695)}
lines = {}
for k, (x0, x1, y0, y1) in G.items():
    T, rt = E((x0+35, y0), (x1-35, y0)); R, rr = E((x1, y0+35), (x1, y1-35)); B, rb = E((x1-35, y1), (x0+35, y1)); L, rl = E((x0, y1-35), (x0, y0+35))
    C = [isect(L, T), isect(T, R), isect(R, B), isect(B, L)]; lines[k] = (T, R, B, L, C)
    o[k] = {'tl': C[0].tolist(), 'tr': C[1].tolist(), 'br': C[2].tolist(), 'bl': C[3].tolist()}
    print(k, np.round(C, 1).tolist(), 'rms', round(rt, 2), round(rr, 2), round(rb, 2), round(rl, 2), 'w', round(C[1][0]-C[0][0], 1), round(C[2][0]-C[3][0], 1), 'h', round(C[3][1]-C[0][1], 1), round(C[2][1]-C[1][1], 1))
for p in allpts: vis[int(round(p[1])), int(round(p[0]))] = (0, 255, 0)
for k, (T, R, B, L, C) in lines.items():
    for c in C: cv2.circle(vis, tuple(np.round(c).astype(int)), 1, (0, 0, 255), -1)
    montage(C, 'B_'+k)
json.dump(o, open('featB_bez.json', 'w'))
