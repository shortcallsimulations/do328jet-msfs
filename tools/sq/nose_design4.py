# v1.99SQ nose ridge fairing - DZ(x, y) design (cloud).  Per STA row of the outer-skin height field: a smooth even section
# P(x) = a + b x^2 + c x^4 (least squares over |x| < X1) replaces the ridge (slope blend: P inside XA, the original by X1, re-integrated
# inward from X1 so height and slope are kept there).  X1 = where the skin slope reaches ~1 (0.9 x), max 0.45 m, smoothed along STA.
# Faded along STA: 0 at / above 2.72 (crisp ridge under the windshield post), 1 from 2.42 over the radome joint to 1.90, 0 at 1.78.
import numpy as np, json, sys
from design2 import smoothstep, xs, ys, Z, dx, i0, crestR
YP0, YP1, YT1, YT0 = 2.72, 2.42, 1.90, 1.78
SY = float(sys.argv[1]) if len(sys.argv) > 1 else 0.03
XAF = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
def wy(y): return smoothstep((YP0 - y) / (YP0 - YP1)) * smoothstep((y - YT0) / (YT1 - YT0))
# X1 per row, smoothed
X1r = np.full(len(ys), 0.45)
for j in range(len(ys)):
    z = 0.5 * (Z[j] + Z[j][::-1]); s = np.gradient(z, dx); k = np.nonzero((xs > 0) & ~(np.abs(s) < 1.0))[0]
    if len(k): X1r[j] = min(0.45, 0.9 * xs[k[0]])
ky = np.arange(-40, 41) * dx; Gs = np.exp(-0.5 * (ky / 0.02) ** 2); Gs /= Gs.sum()
X1s = np.convolve(np.pad(X1r, 40, mode='edge'), Gs, 'same')[40:-40]; X1s = np.minimum(X1s, X1r)
DZ = np.zeros_like(Z); info = []
for j, y in enumerate(ys):
    w = wy(y)
    if w <= 0: continue
    z = 0.5 * (Z[j] + Z[j][::-1]); s = np.gradient(z, dx)
    X1 = X1s[j]; XA = XAF * X1; m = np.abs(xs) <= X1
    assert not np.isnan(z[m]).any(), y
    A = np.stack([np.ones(m.sum()), xs[m] ** 2, xs[m] ** 4], 1); cf = np.linalg.lstsq(A, z[m], rcond=None)[0]
    Pp = 2 * cf[1] * xs + 4 * cf[2] * xs ** 3
    W = 1 - smoothstep((np.abs(xs) - XA) / (X1 - XA)); sn = np.where(m, s + W * (Pp - s), s)
    n1 = int(np.floor(X1 / dx)); zn = z.copy()
    for side in (1, -1):
        for a in range(i0 + side * n1, i0, -side):
            b = a - side; zn[b] = zn[a] - side * 0.5 * (sn[a] + sn[b]) * dx
    d = np.where(np.abs(xs) <= n1 * dx, zn - z, 0.0); DZ[j] = w * d
    info.append(dict(y=float(y), w=float(w), X1=float(X1), c=float(d[i0]), mx=float(d.max()), R0=float(crestR(z)), R1=float(crestR(z + w * d)), Rp=float(-1 / (2 * cf[1]))))
ky = np.arange(-60, 61) * dx; Gy = np.exp(-0.5 * (ky / SY) ** 2); Gy /= Gy.sum()
W2 = np.array([wy(y) for y in ys])
DZs = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 60, mode='edge'), Gy, mode='same')[60:-60], 0, DZ)
DZs[W2 <= 0] = 0
np.savez('dz4.npz', xs=xs, ys=ys, DZ=DZs, Z=Z, X1s=X1s)
json.dump(info, open('dz4_rows.json', 'w'))
for r in info[::15]: print('y %.3f w %.2f X1 %.2f  centre %+.4f  raise %+.4f  crestR %.2f -> %.2f (P %.2f)' % (r['y'], r['w'], r['X1'], r['c'] * r['w'], r['mx'] * r['w'], r['R0'], r['R1'], r['Rp']))
zc0 = Z[:, i0]; zc1 = zc0 + DZs[:, i0]
def k2(z): return np.convolve(np.gradient(np.gradient(z, dx), dx), np.ones(25) / 25, 'same')
K0, K1 = k2(zc0), k2(zc1)
print('side profile (centreline):')
for y in np.arange(1.80, 2.76, 0.05):
    j = np.argmin(np.abs(ys - y)); print('  y %.2f  dz %+.4f  curv %+.2f -> %+.2f' % (y, DZs[j, i0], K0[j], K1[j]))
print('DZ range %+.4f %+.4f' % (DZs.min(), DZs.max()))
