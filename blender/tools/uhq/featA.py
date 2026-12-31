import cv2, numpy as np, json, sys
sys.path.insert(0, '/tmp/claude-0/uhq'); from edge import *; from camA import *
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg')
gy = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
vis = im.copy(); out = {}
def side(p0, p1, hw=8, pol=-1, n=50, trim=0.0):
    m, d, pts, e = edge_line(gy, p0, p1, hw=hw, pol=pol, trim=trim, n=n, smooth=1.0)
    k = np.abs(e) < 3*max(np.median(np.abs(e))*1.5, 0.3)
    for p in pts[k]: vis[int(round(p[1])), int(round(p[0]))] = (0, 255, 0)
    for p in pts[~k]: vis[int(round(p[1])), int(round(p[0]))] = (0, 0, 255)
    return (m, d), pts[k], float(np.sqrt(np.mean(e[k]**2)))
def rect_obj(name, c0, c1, r0, r1, sides='TRBL', inset=30):
    """bezel rect from rect-image cols/rows; sides subset; visible spans trimmed by inset (rect px)"""
    TL, TR, BR, BL = rect2A(c0, r0), rect2A(c1, r0), rect2A(c1, r1), rect2A(c0, r1)
    segs = {'T': (rect2A(c0+inset, r0), rect2A(c1-inset, r0)), 'R': (rect2A(c1, r0+inset), rect2A(c1, r1-inset)),
            'B': (rect2A(c1-inset, r1), rect2A(c0+inset, r1)), 'L': (rect2A(c0, r1-inset), rect2A(c0, r0+inset))}
    res = {}
    for s in sides:
        a, b = segs[s] if isinstance(sides, str) else segs[s]
        res[s] = side(a, b)
    out[name] = {s: res[s][1].tolist() for s in res}
    print(name, {s: (round(res[s][2], 2), len(res[s][1])) for s in res})
    return res
if __name__ == '__main__':
    R = {}
    R['EICAS'] = rect_obj('EICAS', 1490, 2008, 205, 890)
    R['MFD_L'] = rect_obj('MFD_L', 672, 1186, 203, 890)
    R['MFD_R'] = rect_obj('MFD_R', 2314, 2826, 203, 890)
    json.dump(out, open('/tmp/claude-0/uhq/featA_bez.json', 'w'))
    for k, r in R.items():
        T, Rr, B, L = r['T'][0], r['R'][0], r['B'][0], r['L'][0]
        C = [isect(L, T), isect(T, Rr), isect(Rr, B), isect(B, L)]
        print(k, np.round(C, 1).tolist())
        tiles = []
        for p in C:
            x, y = int(p[0]), int(p[1]); tiles.append(cv2.resize(vis[y-25:y+25, x-25:x+25], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))
        cv2.imwrite('/tmp/claude-0/uhq/mt_A_%s.png' % k, np.hstack(tiles))
