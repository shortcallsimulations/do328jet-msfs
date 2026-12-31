import sys, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/do328')
import cockpit_geom as g
from scipy.optimize import least_squares
W, H = 1600, 1106
p = np.array(json.load(open('cam_side_A.json'))['p']); rv, tv, f = p[:3], p[3:6], p[6]; K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1.]])
def proj(X):
    pr, _ = cv2.projectPoints(np.asarray(X, float), rv, tv, K, None); return pr.reshape(-1, 2)
def sk(s, w):
    x = g.skin_x(s, w)
    if x < 0.3 and w < 2.3:     # lower half: use the full ring (keel side)
        rr = g.nose_ring(s); best = None
        for (x0, z0), (x1, z1) in zip(rr[:-1], rr[1:]):
            if (z0-w)*(z1-w) <= 0 and z0 != z1:
                xx = x0+(w-z0)/(z1-z0)*(x1-x0); best = xx if best is None or xx > best else best
        x = best if best is not None else x
    return x
def back(q, s0, w0):
    fn = lambda v: proj([(sk(v[0], v[1]), v[0], v[1])])[0]-q
    return least_squares(fn, [s0, w0], x_scale=[0.01, 0.01]).x
F = [('Document hatch', (480, 510), (3.6279, 2.5512)), ('Ext power door', (545.5, 665.5), (4.0339, 1.8942)),
     ('AOA probe hole', (420, 535), (3.446, 2.486)), ('Slot (stby pitot?)', (410.5, 593), (3.40, 2.18)),
     ('Slot (pitot?)', (357.5, 676), (3.19, 1.81)), ('Wing insp. light', (701.5, 538.5), (4.709, 2.5081))]
rows = []
for nm, q, (ms, mw) in F:
    s, w = back(np.array(q, float), ms, mw); mp = proj([(sk(ms, mw), ms, mw)])[0]
    rows.append((nm, s, w, ms, mw)); print('%-20s photo STA %.3f WL %.3f | model STA %.3f WL %.3f | d STA %+4.0f mm  WL %+4.0f mm | model px (%.0f,%.0f) photo px %s' % (nm, s, w, ms, mw, (s-ms)*1000, (w-mw)*1000, mp[0], mp[1], q))
json.dump(rows, open('feat.json', 'w'))
