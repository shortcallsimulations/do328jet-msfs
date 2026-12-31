# prototype D (C6): bulge / waist removed - the lower wall (WL <= 4.20, faded to 4.35) between STA 17.9 and 19.2 morphed smoothly
# (smoothstep in STA) from the section at 17.9 to the section at 19.2, at the same WL; then corner normals from a thin-plate fit of the
# new shape (as protoC, smoothing 1.0).  Output npz: L, V (original, for the check), P (new positions), NC (corner normals).
import json, sys, numpy as np, matplotlib
from collections import defaultdict
from scipy.interpolate import RBFInterpolator
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.tri as mtri
Y0, Y1, ZW, ZT = 17.9, 19.2, 4.20, 4.35
d = json.load(open('emp_dorsalfin_mesh.json'))
V = np.array(d['V']); F = d['F']; CN = np.array(d['CN']); L = np.array(d['L']); LS = d['LS']; nv = len(V)
vc = defaultdict(list)
for li, vi in enumerate(L): vc[vi].append(li)
VNo = np.zeros_like(V); spread = np.zeros(nv)
for vi, ls in vc.items():
    n = CN[ls]; m = n.mean(0); m /= np.linalg.norm(m) + 1e-12; VNo[vi] = m
    spread[vi] = np.degrees(np.arccos(np.clip((n @ m).min(), -1, 1)))
sharp = spread > 5
ramp = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1)
E = set()
for f in F:
    for k in range(len(f)): a, b = f[k], f[(k + 1) % len(f)]; E.add((min(a, b), max(a, b)))
E = np.array(list(E))
def section(y0, side):
    a = V[E[:, 0]]; b = V[E[:, 1]]; s = (a[:, 1] - y0) * (b[:, 1] - y0) < 0
    t = (y0 - a[s, 1]) / (b[s, 1] - a[s, 1]); p = a[s] + t[:, None] * (b[s] - a[s])
    p = p[side * p[:, 0] > 0.10]; o = np.argsort(p[:, 2]); return p[o, 2], side * p[o, 0]
P = V.copy(); W = np.zeros(nv)
from scipy.interpolate import PchipInterpolator
ZB, ZJ, YA, YB = 3.60, 4.25, 17.5, 19.2      # base level, shoulder joint (kept), morph from STA 17.5 to 19.2
def hw_at(y0, z0, side):
    zs, hs = section(y0 + 0.0013, side); return float(np.interp(z0, zs, hs))
def smax(a, b, e=0.004): return 0.5 * (a + b + np.sqrt((a - b) ** 2 + e * e))
for side in (1, -1):
    yg = np.arange(17.3, 19.26, 0.01)
    hj = np.array([hw_at(y, ZJ, side) for y in yg])                     # the shoulder joint line (unchanged)
    hj = np.convolve(np.pad(hj, 3, mode='edge'), np.ones(7) / 7, mode='valid')
    a0, a1 = hw_at(17.3, ZB, side), hw_at(YA, ZB, side); b1 = hw_at(YB, ZB, side)
    pc = PchipInterpolator([17.3, YA, YB, YB + 0.1], [a0, a1, b1, b1 + 0.002])
    hb = smax(pc(yg), hj)                                              # monotone base line, never narrower than the joint above it
    m = (side * V[:, 0] > 0.10) & (V[:, 1] > YA) & (V[:, 1] < YB + 0.02) & (V[:, 2] <= ZJ) & (np.abs(VNo[:, 0]) > 0.80) & ~sharp
    i = np.where(m)[0]; y, z = V[i, 1], V[i, 2]
    hbi = np.interp(y, yg, hb); hji = np.interp(y, yg, hj)
    bz = np.clip((ZJ - z) / (ZJ - ZB), 0, 1)                           # 1 at / below the base level, 0 at the joint
    tgt = hji + (hbi - hji) * bz
    w = ramp(y, 17.9, 18.0) * (1 - ramp(y, YB - 0.03, YB + 0.02))      # from 17.9 (forward of it the joint line is in the box top corner)
    P[i, 0] = side * (side * V[i, 0] + w * (tgt - side * V[i, 0])); W[i] = w
    dd = (side * P[i, 0] - side * V[i, 0]) * 1000
    print(f'side {side:+d}: moved {len(i)}, shift mm min {dd.min():.1f} max {dd.max():.1f}')
# thin-plate normals on the new shape (protoC with P)
Yf0, Yf1, YP = 17.6, 19.27, 19.13
NF = VNo.copy(); Wn = np.zeros(nv)
for side in (1, -1):
    s = side * P[:, 0] > 0.002
    fit = s & (P[:, 1] > Yf0 - 0.3) & (np.abs(VNo[:, 0]) > 0.45) & (P[:, 2] > 3.40)
    rbf = RBFInterpolator(np.c_[P[fit, 1], P[fit, 2]], side * P[fit, 0], kernel='thin_plate_spline', smoothing=1.0)
    act = s & (P[:, 1] > Yf0) & (np.abs(VNo[:, 0]) > 0.45)
    Q = np.c_[P[act, 1], P[act, 2]]; h = 2e-3
    fy = (rbf(Q + [h, 0]) - rbf(Q - [h, 0])) / (2 * h); fz = (rbf(Q + [0, h]) - rbf(Q - [0, h])) / (2 * h)
    n = np.c_[np.ones(len(Q)), -fy, -fz]; n /= np.linalg.norm(n, axis=1, keepdims=True); n[:, 0] *= side
    w = ramp(P[act, 1], Yf0, Yf0 + 0.3) * (1 - ramp(P[act, 1], YP, Yf1)) * ramp(np.abs(VNo[act, 0]), 0.5, 0.7); w[sharp[act]] = 0
    idx = np.where(act)[0]
    NF[idx] = (1 - w)[:, None] * VNo[idx] + w[:, None] * n; NF[idx] /= np.linalg.norm(NF[idx], axis=1, keepdims=True); Wn[idx] = w
    r = (side * rbf(Q) - P[idx, 0]) * 1000; print(f'side {side:+d}: fit residual mm (w>0.5) p50 {np.median(np.abs(r[w>0.5])):.2f} p95 {np.percentile(np.abs(r[w>0.5]),95):.2f}')
# vertices moved but outside the fit's weight: use area-weighted normals of the new shape there
VN = np.zeros_like(P)
for f in F:
    p = P[f]
    for k in range(1, len(f) - 1): VN[f] += np.cross(p[k] - p[0], p[k + 1] - p[0])
VN /= np.linalg.norm(VN, axis=1, keepdims=True) + 1e-12
NC = CN.copy()
for vi, ls in vc.items():
    if sharp[vi]: continue
    if Wn[vi] > 0: NC[ls] = NF[vi]
    elif W[vi] > 0: NC[ls] = VN[vi]
ang = np.degrees(np.arccos(np.clip(np.sum(NC * CN, 1), -1, 1)))
print(f'corners changed {np.sum(ang>0.05)}, max {ang.max():.1f} deg')
np.savez('dorsal_c6_shape.npz', L=L.astype(np.int32), V=V.astype(np.float32), P=P.astype(np.float32), NC=NC.astype(np.float32))
# plots: half-width along STA at a few WL, old vs new; shading old (C1 normals) vs new
fig, axs = plt.subplots(1, 2, figsize=(18, 6), dpi=90)
R0 = V[:, 0] > 0
for z0, c in zip([3.5, 3.7, 3.9, 4.1, 4.25], plt.cm.viridis(np.linspace(0, 1, 5))):
    m = R0 & (np.abs(V[:, 2] - z0) < 0.012) & (V[:, 1] > 17.0)
    o = np.argsort(V[m, 1])
    axs[0].plot(V[m, 1][o], V[m, 0][o] * 1000, '-', color=c, lw=0.8, alpha=0.5)
    axs[0].plot(P[m, 1][o], P[m, 0][o] * 1000, '-', color=c, lw=1.6, label=f'WL {z0}')
axs[0].invert_xaxis(); axs[0].legend(); axs[0].grid(alpha=.3); axs[0].set_title('half-width: thin = now, thick = C6'); axs[0].set_ylim(170, 255)
tris = []
for fi, f in enumerate(F):
    s0 = LS[fi]
    for k in range(1, len(f) - 1): tris.append((s0, s0 + k, s0 + k + 1))
tris = np.array(tris); PP = P[L]
fn = np.cross(PP[tris[:, 1]] - PP[tris[:, 0]], PP[tris[:, 2]] - PP[tris[:, 0]])
T = tris[(fn[:, 0] > 0) & (PP[tris].mean(1)[:, 0] > 0.003)]
tri = mtri.Triangulation(PP[:, 1], PP[:, 2], T); l = np.array((1, 2.5, -0.2)); l /= np.linalg.norm(l)
I = np.clip(NC @ l, 0, 1); v = I[T[PP[T].mean(1)[:, 1] > 16.8]]
axs[1].tripcolor(tri, I, shading='gouraud', cmap='gray', vmin=np.percentile(v, 2), vmax=np.percentile(v, 98))
axs[1].set_xlim(16.8, 19.3); axs[1].set_ylim(3.4, 5.5); axs[1].invert_xaxis(); axs[1].set_aspect('equal'); axs[1].set_title('C6 normals, low light from behind')
fig.savefig('protoD.png', bbox_inches='tight')
