# Fan-blade unwrap r1, step 3 (cloud): place the new fan islands into the ENGINE sheet without moving any other island.
#   python3 fan_pack.py in/fan_uv_dump.npz isl.npz plan.npz [f_hub] [f_hidden] [margin_px]
# Free space = sheet minus the 16 other ENGINE objects' islands (old fan islands removed; L and R fans now share one layout).
# Islands keep their unwrapped shape; one scale D (UV units per metre) x a factor per group (blade 1.0, hub f_hub, hidden f_hidden),
# min-area-rectangle pre-rotation + 4 right-angle turns; first fit (top-left) on a conservative 1024 grid (4 px cells) by FFT
# correlation, largest island first; binary search for the largest D that fits; final check at 4096.
import sys, os, json, subprocess, numpy as np
from scipy import ndimage, signal
from scipy.spatial import ConvexHull
DUMP, ISLF, OUT = sys.argv[1:4]
F_HUB = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5; F_HID = float(sys.argv[5]) if len(sys.argv) > 5 else 0.15
MG = int(sys.argv[6]) if len(sys.argv) > 6 else 4
N = 4096; C = 4; NC = N // C
Z = np.load(DUMP); S = json.load(open(DUMP + '.json')); names_o = S['names']; I = np.load(ISLF)
iL, iR = names_o.index('ENG_Fan_L'), names_o.index('ENG_Fan_R')
T = Z['tri_uv']; O = Z['tri_obj']; K = Z['tri_keep']
TMP = '/tmp/claude-0/fp_' + os.path.basename(OUT); os.makedirs(TMP, exist_ok=True)
def raster(tris_uv, n, tag):
    p = '%s/fp_%s.f32' % (TMP, tag); np.asarray(tris_uv, np.float32).reshape(-1, 6).tofile(p)
    subprocess.run(['./trimask', str(n), p, str(len(tris_uv)), p + '.tid'], check=True)
    return np.fromfile(p + '.tid', np.int32).reshape(n, n)
occ_other = raster(T[(O != iL) & (O != iR) & ~K], N, 'other') >= 0
disk = lambda r: (np.add.outer(np.arange(-r, r + 1) ** 2, np.arange(-r, r + 1) ** 2) <= r * r)
blocked = ndimage.binary_dilation(occ_other, structure=disk(MG))
blocked[:MG] = blocked[-MG:] = True; blocked[:, :MG] = blocked[:, -MG:] = True     # keep off the sheet edge
names = [str(n) for n in I['names']]; FK = [str(f) for f in I['F']]
FAC = {'blade': 1.0, 'hub': F_HUB, 'hidden': F_HID}
# island triangles (metric) from the loop UVs: rebuild triangles per polygon (fan) using the loops in each island
lt = Z['L_lt']; ls = Z['L_ls']
ISL = {}
for n in names:
    L = I['L_' + n]; U = I['U_' + n]; uvl = {int(l): U[k] for k, l in enumerate(L)}
    tris = []
    for p in I['P_' + n]:
        q = [uvl[int(l)] for l in range(ls[p], ls[p] + lt[p])]
        for k in range(1, len(q) - 1): tris.append((q[0], q[k], q[k + 1]))
    tris = np.array(tris)
    # min-area bounding rectangle (convex hull edges), landscape
    pts = tris.reshape(-1, 2); h = pts[ConvexHull(pts).vertices]; best = None
    for i in range(len(h)):
        e = h[(i + 1) % len(h)] - h[i]; a = np.arctan2(e[1], e[0]); c, s = np.cos(-a), np.sin(-a)
        q = h @ np.array([[c, s], [-s, c]]); w, hh = np.ptp(q[:, 0]), np.ptp(q[:, 1])
        if best is None or w * hh < best[0] - 1e-12: best = (w * hh, a if w >= hh else a + np.pi / 2)
    a = best[1]; c, s = np.cos(-a), np.sin(-a); R0 = np.array([[c, s], [-s, c]])
    tr = tris @ R0; mn = tr.reshape(-1, 2).min(0); tr = tr - mn
    ISL[n] = dict(tris=tr, R0=R0, mn=mn, f=FAC[FK[names.index(n)]], ext=tr.reshape(-1, 2).max(0))
order = sorted(names, key=lambda n: -(ISL[n]['ext'][0] * ISL[n]['ext'][1] * ISL[n]['f'] ** 2))
def rot90(tr, k, ext):
    """turn by k * 90 deg inside the box [0, ext]"""
    x, y = tr[..., 0], tr[..., 1]; w, h = ext
    if k == 0: return tr, ext
    if k == 1: return np.stack([h - y, x], -1), (h, w)
    if k == 2: return np.stack([w - x, h - y], -1), (w, h)
    return np.stack([y, w - x], -1), (h, w)
def island_mask(tr, ext, scale_px, tag):
    """tr metric -> pixel mask (rows top-down like the sheet), box aligned to C px cells; returns mask (h, w) bool"""
    w = int(np.ceil(ext[0] * scale_px)) + 2; h = int(np.ceil(ext[1] * scale_px)) + 2
    n = int(np.ceil(max(w, h) / C) * C)
    uv = (tr * scale_px + 1.0) / n                                     # trimask: row = (1 - v) n, so metric y up = rows up
    m = ndimage.binary_dilation(raster(uv, n, tag) >= 0, iterations=1)    # edges reach ~1 px past the covered centres
    rr = np.nonzero(m.any(1))[0]; cc = np.nonzero(m.any(0))[0]
    r0 = rr[0] // C * C; c0 = cc[0] // C * C; r1 = -(-(rr[-1] + 1) // C) * C; c1 = -(-(cc[-1] + 1) // C) * C
    return m[r0:r1, c0:c1], n, r0, c0
def pack(D, final=False):
    blk = blocked.copy(); blk_c = blk.reshape(NC, C, NC, C).any(axis=(1, 3)).astype(np.float32)
    place = {}
    for n in order:
        isl = ISL[n]; sp = D * isl['f'] * N; ok = None
        for k in range(4):
            tr, ext = rot90(isl['tris'], k, isl['ext'])
            m, nbox, r0, c0 = island_mask(tr, ext, sp, 'isl')
            if m.shape[0] > N or m.shape[1] > N: continue
            mc = m.reshape(m.shape[0] // C, C, m.shape[1] // C, C).any(axis=(1, 3)).astype(np.float32)
            # trim empty rows / cols of the cell mask (keeps the C alignment)
            if mc.shape[0] > NC or mc.shape[1] > NC: continue
            corr = signal.fftconvolve(blk_c, mc[::-1, ::-1], mode='valid')
            vy, vx = np.nonzero(corr < 0.5)
            if len(vy) == 0: continue
            j = np.lexsort((vx, vy))[0]                     # top-most, then left-most
            cand = (vy[j], vx[j], k, m, nbox, r0, c0)
            if ok is None or (cand[0], cand[1]) < (ok[0], ok[1]): ok = cand
        if ok is None: return None
        cy, cx, k, m, nbox, r0, c0 = ok; y0, x0 = cy * C, cx * C
        md = ndimage.binary_dilation(np.pad(m, MG), structure=disk(MG))
        Y0, X0 = y0 - MG, x0 - MG; ys, xs = max(Y0, 0), max(X0, 0)
        sub = md[ys - Y0:ys - Y0 + min(N - ys, md.shape[0] - (ys - Y0)), xs - X0:xs - X0 + min(N - xs, md.shape[1] - (xs - X0))]
        blk[ys:ys + sub.shape[0], xs:xs + sub.shape[1]] |= sub
        blk_c = blk.reshape(NC, C, NC, C).any(axis=(1, 3)).astype(np.float32)
        place[n] = dict(k=k, y0=int(y0), x0=int(x0), n=int(nbox), r0=int(r0), c0=int(c0), sp=sp)
    return place
lo, hi = 0.158, 1.6; best = None
P = pack(lo); assert P is not None, 'current density does not fit'
best = (lo, P)
for it in range(11):
    mid = 0.5 * (lo + hi); P = pack(mid)
    print('D %.4f -> %s' % (mid, 'fits' if P else 'no'), flush=True)
    if P: lo, best = mid, (mid, P)
    else: hi = mid
D, P = best
# final UVs per island loop: metric -> pre-rot -> -mn -> rot90 -> pixel -> sheet UV (v up)
res = {}
for n in names:
    isl = ISL[n]; p = P[n]; L = I['L_' + n]; U = I['U_' + n]
    q = U @ isl['R0'] - isl['mn']; q, ext = rot90(q, p['k'], isl['ext'])
    px = q * p['sp'] + 1.0                                     # pixel coords inside the island box (y measured downward = n - row)
    # island_mask put metric y up -> uv v = 1 - (row / n): row = n * (1 - (px_y / n)) = n - px_y ; sheet row = y0 + row
    row = p['y0'] - p['r0'] + (p['n'] - px[:, 1]); col = p['x0'] - p['c0'] + px[:, 0]
    res[n] = np.stack([col / N, 1.0 - row / N], 1)
# check at 4096: new triangles vs other islands, and vs each other
newt = []; tag = []
for n in names:
    L = I['L_' + n]; uvl = {int(l): res[n][k] for k, l in enumerate(L)}
    for pp in I['P_' + n]:
        q = [uvl[int(l)] for l in range(ls[pp], ls[pp] + lt[pp])]
        for k in range(1, len(q) - 1): newt.append((q[0], q[k], q[k + 1])); tag.append(names.index(n))
newt = np.array(newt); tag = np.array(tag)
tm = raster(newt, N, 'new'); newm = tm >= 0
lab = np.where(newm, tag[np.maximum(tm, 0)], -1)
gap_other = ndimage.distance_transform_edt(~occ_other)[newm].min()
# island-to-island gap
mind = 1e9
for i in range(len(names)):
    mi_ = lab == i
    if not mi_.any(): continue
    d = ndimage.distance_transform_edt(~mi_); oth = (lab >= 0) & (lab != i)
    if oth.any(): mind = min(mind, d[oth].min())
inside = (newt >= 0).all() and (newt <= 1).all()
RPT = dict(D=D, px_per_cm={'blade': round(D * N / 100, 2), 'hub': round(D * F_HUB * N / 100, 2), 'hidden': round(D * F_HID * N / 100, 2)},
           current_px_per_cm=round(0.158 * N / 100, 2), F_HUB=F_HUB, F_HID=F_HID, margin_px=MG,
           gap_to_other_px=round(float(gap_other), 2), gap_between_new_px=round(float(mind), 2), inside_0_1=bool(inside),
           new_uv_used=round(float(newm.mean()), 4), old_fan_uv_used=0.0974, sheet_used_after=round(float((newm | occ_other).mean()), 4),
           place={n: dict(k=P[n]['k'], y0=P[n]['y0'], x0=P[n]['x0']) for n in names})
print(json.dumps(RPT, indent=1))
np.savez(OUT, names=np.array(names), **{'UVS_' + n: res[n] for n in names}, **{'L_' + n: I['L_' + n] for n in names},
         copy_src=I['copy_src'], copy_dst=I['copy_dst'], lab=lab.astype(np.int8))
json.dump(RPT, open(OUT + '.json', 'w'), indent=1)
