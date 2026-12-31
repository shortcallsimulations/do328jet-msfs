import numpy as np, sys
def smoothstep(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
H = np.load('hf.npz'); xs, ys, Z = H['xs'], H['ys'], H['Z'].copy(); dx = xs[1] - xs[0]; i0 = np.argmin(np.abs(xs))
for _j in range(1, len(ys) - 1):                      # radome / fuselage joint gap row(s): fill from the neighbours along STA
    _m = np.isnan(Z[_j]) & ~np.isnan(Z[_j - 1]) & ~np.isnan(Z[_j + 1]); Z[_j, _m] = 0.5 * (Z[_j - 1, _m] + Z[_j + 1, _m])
def upper_hull(x, z):
    # concave-down envelope (upper convex hull) of points (x, z), evaluated at x
    pts = []
    for p in zip(x, z):
        while len(pts) >= 2 and (pts[-1][0] - pts[-2][0]) * (p[1] - pts[-2][1]) - (pts[-1][1] - pts[-2][1]) * (p[0] - pts[-2][0]) >= 0: pts.pop()
        pts.append(p)
    P = np.array(pts); return np.interp(x, P[:, 0], P[:, 1])
def row(z, SIG, X1, XA, fill):
    z = 0.5 * (z + z[::-1]); n1 = int(round(X1 / dx)); sl = slice(i0 - n1, i0 + n1 + 1)
    zz = z.copy()
    if fill: zz[sl] = np.maximum(z[sl], upper_hull(xs[sl], z[sl]))      # fill concave flanks (raise only)
    s = np.gradient(zz, dx)
    k = np.arange(-int(4 * SIG / dx), int(4 * SIG / dx) + 1) * dx; G = np.exp(-0.5 * (k / SIG) ** 2); G /= G.sum()
    pad = len(k) // 2; st = np.convolve(np.concatenate([s[:1].repeat(pad), s, s[-1:].repeat(pad)]), G, mode='same')[pad:-pad]
    W = 1 - smoothstep((np.abs(xs) - XA) / (X1 - XA)); sn = s + W * (st - s)
    zn = z.copy()
    for side in (1, -1):
        for a in range(i0 + side * n1, i0, -side):
            b = a - side; zn[b] = zn[a] - side * 0.5 * (sn[a] + sn[b]) * dx
    d = zn - z; d[np.abs(xs) > X1] = 0; return z, zn, d
def crestR(z):
    m = np.abs(xs) <= 0.05; c = np.polyfit(xs[m], z[m], 2); return -1 / (2 * c[0])
def minflank(z):
    m = (xs > 0.0) & (xs < 0.35); k = np.gradient(np.gradient(z, dx), dx); kk = np.convolve(k, np.ones(11) / 11, 'same'); return kk[m].max()
if __name__ == '__main__':
    for SIG, X1, XA, fill in ((0.09, 0.40, 0.22, 0), (0.06, 0.40, 0.25, 1), (0.08, 0.45, 0.28, 1), (0.05, 0.45, 0.28, 1)):
        print('--- SIG %.2f X1 %.2f XA %.2f fill %d' % (SIG, X1, XA, fill))
        for y in (2.10, 2.25, 2.40, 2.50, 2.60, 2.70):
            j = np.argmin(np.abs(ys - y)); z, zn, d = row(Z[j].copy(), SIG, X1, XA, fill)
            print('y %.2f centre %+.4f raise max %+.4f @%.2f  crestR %.2f -> %.2f  max flank k %+.2f -> %+.2f' % (y, d[i0], d.max(), abs(xs[np.argmax(d)]), crestR(z), crestR(zn), minflank(z), minflank(zn)))
