# Rivet re-draw step C: the r4 rivet layout as DISCRETE rivets (the r4 raster drew them as point-sampled Gaussians of the distance to the
# nearest rivet; here every rivet is enumerated exactly as skin/raster_r4.py's evaluate() places it), located on the 8K skin raster in
# (STA, polar angle / arc) space -> sub-pixel UV position + exact triangle Jacobian (world per pixel).
#   python3 riv_c_layout.py <raster prefix> <out npz>
import sys, math, json, numpy as np
from scipy.spatial import cKDTree
PRE, OUT = sys.argv[1], sys.argv[2]; N = 8192
src = open('/home/claude/do328/skin/raster_r4.py').read()
pre = src[:src.index('# ---- per-texel evaluation')]; helpers = src[src.index('# ---- per-texel evaluation'):src.index('def evaluate(')]
sys.argv = ['x', '/home/claude/do328/fus157/fus_tex_v157.npz', '/tmp']
G = {'__name__': 'r4tables'}; exec(pre + helpers, G)
F, FRS, ROWSETS, EST_TH, LAPS, POLY_R, WIN, DOORS = (G[k] for k in ('F', 'FRS', 'ROWSETS', 'EST_TH', 'LAPS', 'POLY_R', 'WIN', 'DOORS'))
P_FR, P_ROW, P_RING, RIV_LO, RIV_HI = (G[k] for k in ('P_FR', 'P_ROW', 'P_RING', 'RIV_LO', 'RIV_HI'))
in_window_zone, in_door_zone = G['in_window_zone'], G['in_door_zone']
# ---- skin-out texels in (s, a, R) as the raster saw them
CL = np.load(PRE + '_class.npy', mmap_mode='r').reshape(-1); POS = np.memmap(PRE + '_pos.f32', np.float32, 'r').reshape(-1, 3)
idx = np.nonzero(CL == 1)[0]; X = np.asarray(POS[idx], np.float64)
s = X[:, 1] * 1000.0; side = np.where(X[:, 0] >= 0, 1, -1); zc = np.interp(X[:, 1], F.Y, F.ZC); ax_ = np.abs(X[:, 0]); dz = X[:, 2] - zc
a = np.degrees(np.arctan2(ax_, dz)); R = np.hypot(ax_, dz) * 1000.0; arc = np.radians(a) * R
del X
print('skin texels', len(idx), flush=True)
KD = {}; IX = {}
for sd in (1, -1):
    m = side == sd; IX[sd] = np.nonzero(m)[0]; KD[sd] = cKDTree(np.stack([s[m], arc[m]], 1))
def locate(sd, S_, ARC):
    d, j = KD[sd].query(np.stack([S_, ARC], 1)); return d, IX[sd][j]
def arc_of(sd, S_, A_deg):
    """arc (mm) at polar angle A for STA S using the local skin radius of the nearest texel (3 iterations)"""
    ARC = np.radians(A_deg) * 1200.0
    for _ in range(3):
        d, j = locate(sd, S_, ARC); ARC = np.radians(A_deg) * R[j]
    return ARC
def R_at(sd, S_, A_deg):
    ARC = arc_of(sd, S_, A_deg); d, j = locate(sd, S_, ARC); return R[j]
def rel(sd, S_, A0, DARC):
    """the raster's relative metric: angle offset = DARC / R(texel) about the anchor angle A0 -> absolute arc"""
    S_ = np.asarray(S_, float); A = np.full(S_.shape, float(A0)) if np.ndim(A0) == 0 else np.asarray(A0, float).copy(); A0a = A.copy()
    for _ in range(3): A = A0a + np.degrees(np.asarray(DARC, float) / R_at(sd, S_, A))
    return arc_of(sd, S_, A)
riv = []                                                          # (side, s, arc, family)
def add(sd, S_, ARC, fam):
    S_ = np.atleast_1d(np.asarray(S_, float)); ARC = np.atleast_1d(np.asarray(ARC, float))
    for x, y in zip(S_, ARC): riv.append((sd, x, y, fam))
for sd in (1, -1):
    # 1 frame rows: s = frame, arc = k * P_FR from the crown
    for nf in FRS:
        if nf < RIV_LO or nf > RIV_HI: continue
        amax = arc_of(sd, np.array([nf]), np.array([180.0]))[0]
        k = np.arange(0, int(amax / P_FR) + 1); add(sd, np.full(len(k), nf), k * P_FR, 'frame')
    # 2 constant-angle row sets (s on the global P_ROW grid)
    for s0, s1, ths in ROWSETS:
        ss = P_ROW * np.arange(math.ceil(max(s0, RIV_LO) / P_ROW), math.floor(min(s1, RIV_HI) / P_ROW) + 1)
        for th in ths: add(sd, ss, arc_of(sd, ss, np.full(len(ss), th)), 'row')
    # 3 estimated lower rows (FR10 .. RIV_HI, below 125 deg)
    ss = P_ROW * np.arange(math.ceil(4480 / P_ROW), math.floor(RIV_HI / P_ROW) + 1)
    for th in EST_TH:
        if th > 125: add(sd, ss, arc_of(sd, ss, np.full(len(ss), th)), 'est')
    # 4 laps (+-12 mm) and nose rows: along-polyline pitch P_ROW from the polyline start, metric (s, arc)
    for pts, offs, fam in [(p, (-12.0, 12.0), 'lap') for p in LAPS] + [(p, (0.0,), 'nose') for p in POLY_R]:
        # the raster measures the along-length of EVERY segment with the texel's own radius R (poly_dist): rivet m sits where
        # sum_i hypot(dS_i, dTh_i * R_local) = m * P_ROW, R_local taken at the rivet (fixed point, 3 iterations)
        S0 = pts[:, 0]; T0 = pts[:, 1]; dS = np.diff(S0); dT = np.radians(np.diff(T0))
        def walk(Rl, L):
            seg = np.hypot(dS, dT * Rl); acc = np.concatenate([[0], np.cumsum(seg)])
            if L > acc[-1] + 1e-6: return None
            i = min(np.searchsorted(acc, L, 'right') - 1, len(seg) - 1); tt_ = (L - acc[i]) / max(seg[i], 1e-9)
            return S0[i] + tt_ * dS[i], T0[i] + tt_ * (T0[i + 1] - T0[i]), dS[i] / max(seg[i], 1e-9), dT[i] * Rl / max(seg[i], 1e-9)
        Rl0 = float(np.median(R_at(sd, S0, T0))); total = np.hypot(dS, dT * Rl0).sum()
        for m_ in range(0, int(total / P_ROW) + 2):
            Rl = Rl0; w_ = None
            for _ in range(3):
                w_ = walk(Rl, m_ * P_ROW)
                if w_ is None: break
                Rl = float(R_at(sd, np.array([w_[0]]), np.array([w_[1]]))[0])
            if w_ is None: continue
            ps, pt, ds_, da_ = w_
            for o in offs:
                add(sd, [ps - da_ * o], rel(sd, [ps - da_ * o], pt, [ds_ * o]), fam)
    # 5 window rings (22 mm outside the cut-out, P_RING along the ring parameter as the raster)
    for cy, ct, hs, hz in WIN[sd]:
        A = hs + 22.0; Bb = hz + 22.0; per = math.pi * (3 * (A + Bb) - math.sqrt((3 * A + Bb) * (A + 3 * Bb)))
        n_ = int(round(per / P_RING)); phis = 2 * math.pi * np.arange(n_) * P_RING / per
        add(sd, cy + A * np.cos(phis), rel(sd, cy + A * np.cos(phis), ct, Bb * np.sin(phis)), 'ring')
    # 6 door / hatch surrounds (30 mm outside the cut-out)
    for y0, y1, tt, tb in DOORS[sd]:
        ym = 0.5 * (y0 + y1); Rm = R_at(sd, np.array([ym]), np.array([0.5 * (tt + tb)]))[0]
        hb = np.radians(tb - tt) * Rm
        aa = P_ROW * np.arange(math.ceil(-30 / P_ROW), math.floor((hb + 30) / P_ROW) + 1)
        for sx in (y0 - 30, y1 + 30): add(sd, np.full(len(aa), sx), rel(sd, np.full(len(aa), sx), tt, aa), 'door')
        ssx = P_ROW * np.arange(math.ceil((y0 - 30) / P_ROW), math.floor((y1 + 30) / P_ROW) + 1)
        for av in (-30.0, hb + 30): add(sd, ssx, rel(sd, ssx, tt, np.full(len(ssx), av)), 'door')
rv = np.array([(r[0], r[1], r[2]) for r in riv]); fam = np.array([r[3] for r in riv])
print('enumerated', len(rv), {f: int((fam == f).sum()) for f in np.unique(fam)}, flush=True)
# ---- locate on the skin raster, drop the ones off the skin / in holes / in window-door zones (row families) as evaluate() does
keep = np.ones(len(rv), bool); tex = np.zeros(len(rv), np.int64); dist = np.zeros(len(rv))
for sd in (1, -1):
    m = rv[:, 0] == sd; d, j = locate(sd, rv[m, 1], rv[m, 2]); dist[m] = d; tex[m] = j
keep &= dist < 3.0                                                # on the skin (3 mm ~ 1 texel)
ss_, aa_, RR_ = s[tex], a[tex], R[tex]
for sd in (1, -1):
    m = rv[:, 0] == sd
    hole = in_door_zone(ss_[m], aa_[m], RR_[m], sd, 12.0); keep[np.nonzero(m)[0][hole]] = False
    rowfam = np.isin(fam[m], ['row', 'est', 'lap', 'nose'])
    wz = in_window_zone(ss_[m], aa_[m], RR_[m], sd, 35.0) | in_door_zone(ss_[m], aa_[m], RR_[m], sd, 40.0)
    keep[np.nonzero(m)[0][rowfam & wz]] = False
rng = (rv[:, 1] >= RIV_LO) & (rv[:, 1] <= RIV_HI); keep[np.isin(fam, ['frame', 'row', 'est', 'lap', 'nose']) & ~rng] = False
print('on skin + allowed', int(keep.sum()), flush=True)
rv, fam, tex = rv[keep], fam[keep], tex[keep]
# ---- merge near-duplicates (< 5 mm apart in (s, arc), same side)
order = np.lexsort((rv[:, 2], rv[:, 1], rv[:, 0])); rv, fam, tex = rv[order], fam[order], tex[order]
dup = np.zeros(len(rv), bool)
for sd in (1, -1):
    m = np.nonzero(rv[:, 0] == sd)[0]; T = cKDTree(rv[m, 1:3])
    for i, j in T.query_pairs(5.0):
        dup[m[max(i, j)]] = True
rv, fam, tex = rv[~dup], fam[~dup], tex[~dup]
print('after merge', len(rv), {f: int((fam == f).sum()) for f in np.unique(fam)}, flush=True)
# ---- sub-pixel UV: local linear map (px, py) -> (s, arc) from the texel and its neighbours, then exact triangle Jacobian
gt = idx[tex]; ty, tx = gt // N, gt % N
TID = np.memmap(PRE + '_tid.i32', np.int32, 'r').reshape(-1); TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
tri = np.asarray(TID[gt])
t = TT[tri]; uv = t[:, :, :2].astype(np.float64) * N - 0.5; Pw = t[:, :, 2:5].astype(np.float64)
A_ = np.concatenate([uv, np.ones((len(t), 3, 1))], 2); Mx = np.linalg.pinv(A_) @ Pw          # world = [x y 1] @ Mx
def sa(P_):                                                        # world -> (s, arc)
    zc_ = np.interp(P_[:, 1], F.Y, F.ZC); ax2 = np.abs(P_[:, 0]); dz2 = P_[:, 2] - zc_
    a2 = np.arctan2(ax2, dz2); return np.stack([P_[:, 1] * 1000.0, a2 * np.hypot(ax2, dz2) * 1000.0], 1)
px = np.stack([tx, ty], 1).astype(np.float64)
for _ in range(3):                                                 # Newton on (px, py) -> (s, arc) with numeric derivatives
    def w(p): return np.einsum('ni,nij->nj', np.concatenate([p, np.ones((len(p), 1))], 1), Mx)
    f0 = sa(w(px)); fx = sa(w(px + [0.5, 0])); fy = sa(w(px + [0, 0.5]))
    Jm = np.stack([(fx - f0) / 0.5, (fy - f0) / 0.5], 2)            # (n, 2 [s, arc], 2 [x, y])
    r = rv[:, 1:3] - f0; dp = np.linalg.solve(Jm + np.eye(2) * 1e-9, r[:, :, None])[:, :, 0]
    px = px + np.clip(dp, -1.5, 1.5)
res = np.hypot(*(sa(w(px)) - rv[:, 1:3]).T)
c = w(px)
np.savez(OUT, x=px[:, 0], y=px[:, 1], c=c, Jx=Mx[:, 0], Jy=Mx[:, 1], fam=fam, side=rv[:, 0], s=rv[:, 1], arc=rv[:, 2], tri=tri, res=res)
print('placed', len(px), 'residual mm p50/p99/max', np.percentile(res, [50, 99]).round(3), res.max().round(3))
