# preview meshes: today's fair surface vs a candidate, rings Y 2.06..4.89, both sides, + glazing outlines on each
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
cand = sys.argv[1]; outj = sys.argv[2]
def dens(P, step):
    out = []
    for a, b in zip(P, P[1:]+P[:1]):
        n = max(1, int(np.hypot(b[0]-a[0], b[1]-a[1])/step))
        for t in np.arange(n)/n: out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out
def load(fn):
    d = json.load(open(fn)); return np.array(d['Y']), np.array(d['X']), np.array(d['Z'])
def skx(X, Z, ys, s, w):
    i = int(np.searchsorted(ys, s))-1; t = (s-ys[i])/(ys[i+1]-ys[i]); xx = X[i]*(1-t)+X[i+1]*t; zz = Z[i]*(1-t)+Z[i+1]*t
    best = None
    for k in range(len(xx)-1):
        if (zz[k]-w)*(zz[k+1]-w) <= 0 and zz[k] != zz[k+1]:
            v = xx[k]+(w-zz[k])/(zz[k+1]-zz[k])*(xx[k+1]-xx[k]); best = v if best is None or v > best else best
    return best
r = np.load('/tmp/claude-0/nd/fair_ref.npz'); ZC = r['ZC']; ysr = r['ys']
def polar_move(p, X0, Z0, X1, Z1, ys):
    # point p on surface 0 -> same ring STA and polar angle on surface 1
    x, y, z = p; i = int(np.searchsorted(ys, y))-1; t = (y-ys[i])/(ys[i+1]-ys[i])
    zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(abs(x), z-zc)
    def r_at(XX, ZZ):
        xx = XX[i]*(1-t)+XX[i+1]*t; zz = ZZ[i]*(1-t)+ZZ[i+1]*t; ths = np.arctan2(xx, zz-zc); rr = np.hypot(xx, zz-zc)
        return np.interp(th, ths, rr)
    k = r_at(X1, Z1)/r_at(X0, Z0)
    return (x*k, y, zc+(z-zc)*k)
def build(fn, ref=None):
    Y, X, Z = load(fn); sel = np.where((Y >= 2.06) & (Y <= 4.89))[0]; NK = X.shape[1]
    V = []; F = []
    for i in sel:
        for k in range(NK): V.append((float(X[i, k]), float(Y[i]), float(Z[i, k])))
        for k in range(1, NK-1): V.append((-float(X[i, k]), float(Y[i]), float(Z[i, k])))
    row = NK+NK-2
    def vid(j, k):     # k in -(NK-2)..NK-1 ; negative = LH mirror
        if k >= 0: return j*row+k
        return j*row+NK+(-k)-1
    ring = list(range(0, NK))+[-kk for kk in range(NK-2, 0, -1)]   # around: top..bottom (RH +X) then bottom..top (mirror)
    for j in range(len(sel)-1):
        for a in range(len(ring)):
            k0 = ring[a]; k1 = ring[(a+1) % len(ring)]
            F.append((vid(j, k0), vid(j, k1), vid(j+1, k1), vid(j+1, k0)))
    Yr, X0, Z0 = load('nose_ref_rings.json')
    sw = [(skx(X, Z, Y, s, w), s, w) for s, w in dens(list(g.SW), 0.004)]
    ws = [g.ws_pt(x, z) for x, z in dens(list(g.WS), 0.004)]
    if ref is not None: ws = [polar_move(p, X0, Z0, X, Z, Yr) for p in ws]
    L = [sw, ws, [(-a, b, c) for a, b, c in sw], [(-a, b, c) for a, b, c in ws]]
    return dict(V=V, F=F, lines=[[list(map(float, p)) for p in l] for l in L])
D = dict(now=build('nose_ref_rings.json'), new=build(cand, ref=True))
json.dump(D, open(outj, 'w'), separators=(',', ':'))
print(len(D['now']['V']), len(D['now']['F']), [len(l) for l in D['new']['lines']])
# outline shift check
a = np.array(D['now']['lines'][0]); b = np.array(D['new']['lines'][0]); print('SW outline max BL shift mm', round(float(np.abs(a[:, 0]-b[:, 0]).max()*1000), 1))
a = np.array(D['now']['lines'][1]); b = np.array(D['new']['lines'][1]); print('WS outline max shift mm', round(float(np.linalg.norm(a-b, axis=1).max()*1000), 1))
