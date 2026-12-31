# Pillar r7d (2026-10-21): r7c + sill runs to the side window's aft corner (STA 4.345, rounded end), glass edge / zg fitted straight
# through the window's forward-lower corner (no ramp), tuck follows the sloped panel face 12 mm behind it, column-extension faces above
# the cut removed.  r7b: LH window sill (explicit sweep, aft of Y_SEAM) + A-post foot (SDF -> fine marching cubes, smoothed,
# seams snapped to the sweep's first ring and to the old A-post's cut ring), cloud side.
# Photos (UHQ / blue / capt / lg / HQ / Sheepskin): the post stands on a deep sloped window sill (3 vent grilles), visible glass edge
# ~1.6 cm above the glass bottom, sill nose ~2.2 cm above the crease where the side panel starts (crease ~2.77 at the post, following
# the glass bottom aft), post foot = concave fillet into the sill.  Output: mesh (world, LH) + coarse SDF for the clean-up in Blender.
#   python3 pst_sdf.py <out_dir> [params.json]
import numpy as np, json, math, sys, os
from scipy import ndimage
from scipy.spatial import ConvexHull
from skimage.measure import marching_cubes
sys.path.insert(0, '/home/claude/do328/apost'); from aframe import to_a, from_a, D as PD, U as PU, WV as PW, P0 as PP0
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/r7d'; os.makedirs(OUT, exist_ok=True)
PRM = dict(H=0.002, X0=0.66, X1=1.20, Y0=3.30, Y1=4.40, Z0=2.62, Z1=3.02,
           S_CUT=-0.25, COL_DIL=0.0000, R_AB=0.026, ZC_MAX=2.775, ZC_DROP=0.064, NOSE_H=0.022, NOSE_PROUD=0.009, NOSE_R=0.012,
           G_ABOVE=0.016, TUCK=0.012, Y_END=4.345, Y_END_R=0.010, END_R=0.010, Y_FIT=(3.57, 3.75), FOOT_W=-0.07, CB_TOP=2.673, BULGE=(0.30, 0.80), Y_FWD=3.40, COL_CAP_R=0.008, TUCK_D=0.020, Y_SEAM=3.620, HF=0.00125, SIG=0.8, TAUBIN=10,
           FLARE=0.022)
if len(sys.argv) > 2: PRM.update(json.load(open(sys.argv[2])))
H = PRM['H']
Z = np.load('/home/claude/do328/pst/r6_dump.npz'); J = json.load(open('/home/claude/do328/pst/r6_dump.json'))
T = Z['tris'].astype(float); OID = Z['oid']; NAMES = np.array(J['objects'])
SW = '/home/claude/do328/photosolve/sw/'
GR = json.load(open(SW + 'swd_grid.json')); GX = np.array(GR['X']); GXF = np.array(GR['XF']); GY0, GZ0, GH = GR['Y0'], GR['Z0'], GR['H']
def bil(G, y, z):
    y = np.asarray(y, float); z = np.asarray(z, float)
    fy = np.clip((y - GY0) / GH, 0, G.shape[0] - 1.0001); fz = np.clip((z - GZ0) / GH, 0, G.shape[1] - 1.0001)
    i = np.floor(fy).astype(int); j = np.floor(fz).astype(int); ty = fy - i; tz = fz - j
    return G[i, j] * (1 - ty) * (1 - tz) + G[i + 1, j] * ty * (1 - tz) + G[i, j + 1] * (1 - ty) * tz + G[i + 1, j + 1] * ty * tz
def sstep(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def LX(y, z): return bil(GX, y, z)
def FX(y, z):
    s_ = sstep((np.asarray(y) - 3.30) / 0.17); r = LX(y, z) - 0.001
    return np.minimum(s_ * (bil(GXF, y, z) - 0.040) + (1 - s_) * r, r)
def tris_of(name, side=1):
    k = (NAMES[OID] == name) & (T.mean(1)[:, 0] * side > 0); return T[k]

# ------------------------------------------------ grids
xs = np.arange(PRM['X0'], PRM['X1'] + 1e-9, H); ys = np.arange(PRM['Y0'], PRM['Y1'] + 1e-9, H); zs = np.arange(PRM['Z0'], PRM['Z1'] + 1e-9, H)
NX, NY, NZ = len(xs), len(ys), len(zs)
# inner glass surface x(y, z) (min x of the LH glass on a (y,z) raster), NaN where no glass
def raster_minx(Tr, ys, zs):
    M = np.full((len(ys), len(zs)), np.nan)
    for t in Tr:
        y = (t[:, 1] - ys[0]) / H; z = (t[:, 2] - zs[0]) / H
        i0, i1 = int(max(0, np.floor(y.min()))), int(min(len(ys) - 1, np.ceil(y.max()))); j0, j1 = int(max(0, np.floor(z.min()))), int(min(len(zs) - 1, np.ceil(z.max())))
        if i0 > i1 or j0 > j1: continue
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
        (ay, az), (by, bz), (cy, cz) = np.c_[y, z]
        den = (bz - cz) * (ay - cy) + (cy - by) * (az - cz)
        if abs(den) < 1e-12: continue
        w0 = ((bz - cz) * (ii - cy) + (cy - by) * (jj - cz)) / den; w1 = ((cz - az) * (ii - cy) + (ay - cy) * (jj - cz)) / den; w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any(): continue
        x = w0 * t[0, 0] + w1 * t[1, 0] + w2 * t[2, 0]; sub = M[i0:i1 + 1, j0:j1 + 1]
        sub[m] = np.where(np.isnan(sub[m]), x[m], np.minimum(sub[m], x[m]))
    # r7d: close raster holes inside the glass (thin triangles at fine H left NaN cells -> the clip fell back to the lining there)
    for i in range(M.shape[0]):
        r = M[i]; ok = np.isfinite(r)
        if ok.sum() < 2: continue
        j = np.where(ok)[0]; gap = ~ok; gap[:j[0]] = False; gap[j[-1] + 1:] = False
        if gap.any(): r[gap] = np.interp(np.where(gap)[0], j, r[j])
    return M
Z7 = np.load('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.npz'); J7 = json.load(open('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.json'))
T7 = Z7['tris'].astype(float); N7 = np.array(J7['objects']); GLT = T7[N7[Z7['oid']] == 'GLASS_Cockpit']; GLT = GLT[GLT.mean(1)[:, 0] > 0.45]   # r7d: whole side window
XG = raster_minx(GLT, ys, zs)                                  # (NY, NZ)
# side-window glass bottom z_b(y): lowest z with glass at x > 0.80 (side window), smoothed
def glass_bottom(y):
    k = (GLT.mean(1)[:, 0] > 0.80) & (np.abs(GLT.mean(1)[:, 1] - y) < 0.012)
    return GLT[k][:, :, 2].min() if k.any() else np.nan
YB = np.arange(3.50, 4.36, 0.01); ZB = np.array([glass_bottom(y) for y in YB])
ok = np.isfinite(ZB); ZB = np.interp(YB, YB[ok], ZB[ok]); ZB = ndimage.gaussian_filter1d(ZB, 1.5)
def zb(y): return np.interp(y, YB, ZB)
def zC(y): return np.minimum(PRM['ZC_MAX'], zb(np.clip(y, 3.58, PRM['Y_END'])) - PRM['ZC_DROP'])
def tuck_d(y): return float(min(PRM['TUCK_D'], float(zC(y)) - (PRM['CB_TOP'] + 0.005)))      # stay above the CB panel bezel aft

# ------------------------------------------------ B: sill profile per y slice (polygon in x-z, LH x outboard +)
def bezier(a, k, b, n=14):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * a + 2 * (1 - t) * t * k + t ** 2 * b
def round_poly(P, idx, r, seg=7):
    """round the corner idx of polyline/polygon P (closed) with radius r"""
    p0, p1, p2 = P[idx - 1], P[idx], P[(idx + 1) % len(P)]
    a = (p0 - p1) / np.linalg.norm(p0 - p1); b = (p2 - p1) / np.linalg.norm(p2 - p1); ang = math.acos(np.clip(a @ b, -1, 1))
    d = r / math.tan(ang / 2); s = p1 + a * d; e = p1 + b * d; c = p1 + (a + b) / np.linalg.norm(a + b) * (r / math.sin(ang / 2))
    a0 = math.atan2(*(s - c)[::-1]); a1 = math.atan2(*(e - c)[::-1]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    arc = np.array([c + r * np.array([math.cos(a0 + da * i / seg), math.sin(a0 + da * i / seg)]) for i in range(seg + 1)])
    return np.vstack([P[:idx], arc, P[idx + 1:]])
def _xg_raw(y, zg):
    H2 = PRM['H']          # r7d fix: the coarse raster's own spacing (the global H is switched to HF for the fine foot field)
    jz = int(round((zg - zs[0]) / H2)); iy = int(round((y - ys[0]) / H2))
    return XG[min(max(iy, 0), NY - 1), min(max(jz, 0), NZ - 1)]
_yf = np.arange(PRM['Y_FIT'][0], PRM['Y_FIT'][1] + 1e-9, 0.01)
_zf = np.array([float(zb(y)) + PRM['G_ABOVE'] for y in _yf]); _xf = np.array([_xg_raw(y, z) for y, z in zip(_yf, _zf)])
_ok = np.isfinite(_xf); FIT_X = np.polyfit(_yf[_ok], _xf[_ok], 1); FIT_Z = np.polyfit(_yf, _zf, 1)
# r7d: the raw raster x jitters +-1-2 mm from row to row (wavy lip / vent rims) -> smoothed table (sigma 1 cm), blended into the fit forward
_YT = np.arange(PRM['Y_FIT'][0] - 0.03, PRM['Y_END'] + 0.0201, 0.002)
_XT = np.array([_xg_raw(y, float(zb(min(y, PRM['Y_END']))) + PRM['G_ABOVE']) for y in _YT])
_XT = np.where(np.isfinite(_XT), _XT, np.polyval(FIT_X, _YT)); _XT = ndimage.gaussian_filter1d(_XT, 5.0, mode='nearest')
def glass_edge(y):
    """(xg, zg) of the sill's top edge: glass bottom + G_ABOVE on the inner glass (smoothed); straight fit forward of Y_FIT[0]
    (window corner / post), blended over 3 cm"""
    xf = float(np.polyval(FIT_X, y)); zf = float(np.polyval(FIT_Z, y))
    if y < PRM['Y_FIT'][0]: return xf - 0.0005, zf
    zg = float(zb(min(y, PRM['Y_END']))) + PRM['G_ABOVE']; xg = float(np.interp(y, _YT, _XT))
    w = min(1.0, (y - PRM['Y_FIT'][0]) / 0.03); return (w * xg + (1 - w) * xf) - 0.0005, w * zg + (1 - w) * zf
def sill_profile(y):
    zc = float(zC(y)); zn = zc + PRM['NOSE_H']; xw = float(FX(y, zc)); xn = xw - PRM['NOSE_PROUD']; td = tuck_d(y)
    xg, zg = glass_edge(y)
    G = np.array([xg, zg]); T0 = np.array([xn + 0.014, zn + 0.006]); dlt = G - T0
    K = T0 + np.array([PRM['BULGE'][0] * dlt[0], PRM['BULGE'][1] * dlt[1]])
    top = bezier(G, K, T0)                                    # glass edge -> nose
    C1 = np.array([xn, zn + 0.006])
    xt0 = min(xw + PRM['TUCK'], float(LX(y, zc)) - 0.0005)                     # r7d: the tuck follows the (sloped) panel face, behind its
    xt1 = min(float(FX(y, zc - td)) + PRM['TUCK'], float(LX(y, zc - td)) - 0.0005)   # 6-8 mm top return, never through the lining
    xb = max(xg, float(LX(y, zc)), xt1) + 0.04
    # back of the profile: 3 cm above the glass edge where the side glass is there to clip it; flat at the glass edge forward of the
    # glass (window corner / post), so nothing stands above the sill there (r7c's 'block' aft of the post)
    hb = 0.03 if np.isfinite(_xg_raw(y, zg + 0.01)) else 0.0
    poly = np.vstack([top, C1, [xn, zc], [xt0, zc], [xt1, zc - td], [xb, zc - td], [xb, zg + hb], [xg + 0.004, zg + hb]])
    ic = len(top)                                             # C1 index -> nose round
    poly = round_poly(poly, ic, PRM['NOSE_R'])
    return poly, dict(y=y, zc=zc, zn=zn, xw=xw, xn=xn, xg=float(xg), zg=float(zg), xt0=xt0, xt1=xt1, td=td)
def poly_sdf2(P, qx, qz):
    """signed distance (negative inside) of points (qx, qz) to closed polygon P (M,2)"""
    A = P; B = np.roll(P, -1, 0); d = np.full(qx.shape, np.inf); inside = np.zeros(qx.shape, bool)
    for (ax, az), (bx, bz) in zip(A, B):
        ex, ez = bx - ax, bz - az; L2 = ex * ex + ez * ez
        t = np.clip(((qx - ax) * ex + (qz - az) * ez) / max(L2, 1e-18), 0, 1)
        dx = qx - ax - t * ex; dz = qz - az - t * ez; d = np.minimum(d, dx * dx + dz * dz)
        c = ((az > qz) != (bz > qz)) & (qx < (bx - ax) * (qz - az) / np.where(bz - az == 0, 1e-18, bz - az) + ax); inside ^= c
    return np.where(inside, -1, 1) * np.sqrt(d)

# ------------------------------------------------ A: column = extrusion of the APost section at S_CUT (convex hull in (t, w))
AP = tris_of('CKPT_APost_L').reshape(-1, 3); A_ = to_a(AP)
band = A_[np.abs(A_[:, 0] - PRM['S_CUT']) < 0.006]
hull = ConvexHull(band[:, 1:3]); HP = band[hull.vertices][:, 1:3]
cen = HP.mean(0); ang = np.arctan2(HP[:, 1] - cen[1], HP[:, 0] - cen[0]); HP = HP[np.argsort(ang)]
TMIN, TMAX = float(HP[:, 0].min()), float(HP[:, 0].max()); WMAX = float(HP[:, 1].max())
# close behind the glass: points with w < 0.004 pushed to w = -0.05
HP2 = HP.copy(); HP2[HP2[:, 1] < 0.004, 1] = -0.05
def colA(S, Tt, Wt, flare=True):
    # r7d: the foot flares out (FLARE at the sill) so the glareshield closeout's bottom, which sat on the old post foot, ends inside it
    d = poly_sdf2(HP2, Tt, Wt) - PRM['COL_DIL'] - (PRM['FLARE'] * sstep((PRM['S_CUT'] - 0.015 - S) / 0.07) if flare else 0.0)
    return np.maximum(d, S - (PRM['S_CUT'] + 0.030))

def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)


# ------------------------------------------------ helpers
def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k): return -smin(-a, -b, k)
def field(xs, ys, zs, with_src=False):
    """union SDF (sill + column, clipped to the cabin) on a grid"""
    NX, NY, NZ = len(xs), len(ys), len(zs); SD = np.zeros((NX, NY, NZ), np.float32); SRC = np.zeros((NX, NY, NZ), np.int8)
    XX, ZZ = np.meshgrid(xs, zs, indexing='ij'); Hh = xs[1] - xs[0]
    XGg = raster_minx(GLT, ys, zs) if not (len(ys) == len(globals()['ys']) and np.allclose(ys, globals()['ys'])) else XG
    for iy, y in enumerate(ys):
        P, info = sill_profile(y)
        b = poly_sdf2(P, XX, ZZ)
        b = smax(b, np.full_like(b, y - PRM['Y_END']), PRM['Y_END_R'])
        b = smax(b, np.full_like(b, PRM['Y_FWD'] - y), 0.010)
        Q = np.stack([XX, np.full_like(XX, y), ZZ], -1); Aq = to_a(Q.reshape(-1, 3)).reshape(XX.shape + (3,))
        a0 = colA(Aq[..., 0], Aq[..., 1], Aq[..., 2], False)
        wdir = np.maximum(sstep((TMIN + 0.045 - Aq[..., 1]) / 0.04), sstep((Aq[..., 2] - (WMAX - 0.035)) / 0.03))
        fl = PRM['FLARE'] * sstep((PRM['S_CUT'] - 0.015 - Aq[..., 0]) / 0.07) * wdir
        a = smax(a0 - fl, float(zC(y)) - ZZ, PRM['COL_CAP_R'])   # r7d: the foot flares on its forward (glareshield) and inboard sides, down to the crease
        u = smin(a, b, PRM['R_AB'])
        xg = XGg[iy][None, :].repeat(NX, 0); xb = np.where(np.isfinite(xg), xg, LX(y, ZZ) + 0.003)
        fin = np.where(np.isfinite(XGg[iy]))[0]
        if len(fin):                                   # r7d: under the glass bottom, the clip continues the glass line down (x out 0.9 / z) so the
            jb = fin[0]; zbot, xbot = zs[jb], XGg[iy][jb]   # lining's window-reveal slope no longer cuts a slot into the sill top
            ext = xbot + 0.9 * np.maximum(zbot - ZZ, 0.0); xb = np.where(ZZ < zbot, np.maximum(xb, ext), xb)
        cab = XX - xb
        SD[:, iy, :] = np.maximum(u, cab); SRC[:, iy, :] = np.where(cab >= u, 2, np.where(a < b, 1, 0))
    return SD, SRC, XGg
def pad(XX, y, ZZ):
    """r7d: foot pad under the glareshield closeout's aft end (the closeout's bottom used to sit on the old post foot): from the sill up
    to 4 mm into the closeout box, its inboard face 1 mm behind the closeout's inboard face, so that face runs on down to the sill"""
    P_ = PRM['PAD']; ax, ay = P_['a']; nx, ny = np.array(P_['n']) / np.hypot(*P_['n'])
    d_line = 0.001 - ((XX - ax) * nx + (y - ay) * ny)
    zbox = 2.84 - 0.10 * (y - 3.30); zc = float(zC(y)); r = P_['r']
    d = smax(d_line, ZZ - (zbox + 0.004), r); d = smax(d, (zc - 0.02) - ZZ, r); d = smax(d, XX - P_['x1'], r)
    d = smax(d, np.full_like(XX, P_['y0'] - y), r); d = smax(d, np.full_like(XX, y - P_['y1']), r)
    return d
def raster_minx_h(Tr, ys, zs, Hh):
    global H
    h0 = H; H = Hh
    try: return raster_minx(Tr, ys, zs)
    finally: H = h0
# ------------------------------------------------ 1. coarse field (2 mm) -> clean-up SDF + profile table
SD, SRC, _ = field(xs, ys, zs)
np.savez_compressed(os.path.join(OUT, 'sdf_L.npz'), S=SD[::2, ::2, ::2].astype(np.float32), x0=xs[0], y0=ys[0], z0=zs[0], h=2 * H)
PT = []
for y in np.arange(3.40, 4.4601, 0.005):
    _, inf = sill_profile(min(y, PRM['Y_END'])); PT.append([round(float(v), 5) for v in (y, inf['zc'], inf['zn'], inf['xw'], inf['xn'], inf['xg'], inf['zg'])])
json.dump({'cols': ['y', 'zc', 'zn', 'xw', 'xn', 'xg', 'zg'], 'rows': PT}, open(os.path.join(OUT, 'sill_profile_L.json'), 'w'))
del SD, SRC
# ------------------------------------------------ 2. explicit sweep aft of Y_SEAM (visible part of the profile, fixed sampling)
def vis_profile(y, n_top=44, n_under=3, n_wall=4):
    P, info = sill_profile(y)
    zc, xw, xn = info['zc'], info['xw'], info['xn']
    def idx_of(pt): return int(np.argmin(np.linalg.norm(P - np.array(pt), axis=1)))
    i_fc = idx_of([xn, zc]); i_tk = idx_of([info['xt0'], zc]); i_tb = idx_of([info['xt1'], zc - info['td']])
    def rs(seg, n):
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))]; t = np.linspace(0, L[-1], n + 1)
        return np.stack([np.interp(t, L, seg[:, 0]), np.interp(t, L, seg[:, 1])], 1)
    a = rs(P[:i_fc + 1], n_top); b = rs(P[i_fc:i_tk + 1], n_under); c = rs(P[i_tk:i_tb + 1], n_wall)
    return np.vstack([a, b[1:], c[1:]]), info
YE0 = PRM['Y_END'] - PRM['END_R']
YS = np.r_[np.arange(PRM['Y_SEAM'], YE0 - 0.0005, 0.004), YE0]
rings = []; SV = []; SF = []
def inward(pr, y):
    """unit 2D normals of the open profile pointing into the solid (towards the closed profile's centroid side)"""
    P, _ = sill_profile(y); cen = P.mean(0)
    t = np.gradient(pr, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1)
    sgn = np.sign(((cen - pr) * n).sum(1)); sgn[sgn == 0] = 1; return n * np.median(sgn)
for y in YS:
    pr, _ = vis_profile(y); o = len(SV); SV += [(p[0], y, p[1]) for p in pr]; rings.append(list(range(o, o + len(pr))))
# r7d: rounded end (quarter round, END_R): the last profile shrinks inward while it advances to Y_END
prE, _ = vis_profile(YE0); nE = inward(prE, YE0)
for th in np.linspace(0, math.pi / 2, 7)[1:]:
    d = PRM['END_R'] * (1 - math.cos(th)); yy = YE0 + PRM['END_R'] * math.sin(th); q = prE + nE * d
    o = len(SV); SV += [(p[0], yy, p[1]) for p in q]; rings.append(list(range(o, o + len(q))))
for r0, r1 in zip(rings[:-1], rings[1:]):
    for k in range(len(r0) - 1): SF.append([r0[k], r0[k + 1], r1[k + 1], r1[k]])
# end cap: fan from the cap centre
last = rings[-1]; cpt = np.mean([SV[i] for i in last], 0); ci = len(SV); SV.append(tuple(cpt))
for k in range(len(last) - 1): SF.append([last[k + 1], last[k], ci])
SV = np.array(SV)
# orient: outward = towards the cabin / up for the top band -> check one top quad
q = SF[len(SF) // 2]; nrm = np.cross(SV[q[1]] - SV[q[0]], SV[q[3]] - SV[q[0]])
if nrm[0] > 0: SF = [f[::-1] for f in SF]
np.savez_compressed(os.path.join(OUT, 'sweep_L.npz'), V=SV.astype(np.float32), F=np.array([f if len(f) == 4 else f + [f[-1]] for f in SF], np.int32),
                    nring=len(rings[0]), nrings=len(rings))
SEAM_RING = SV[rings[0]][:, [0, 2]]                                # (x, z) at Y_SEAM
print('sweep rings', len(rings), 'x', len(rings[0]), 'faces', len(SF))
# ------------------------------------------------ 3. old A-post cut ring at S_CUT (t, w) polyline from the dump
def section_segments(Tr, s0):
    A = to_a(Tr.reshape(-1, 3)).reshape(-1, 3, 3); d = A[..., 0] - s0; segs = []
    for t, dd in zip(A, d):
        if (dd > 0).all() or (dd < 0).all(): continue
        pts = []
        for i in range(3):
            a_, b_ = t[i], t[(i + 1) % 3]; da, db = dd[i], dd[(i + 1) % 3]
            if (da < 0) != (db < 0): pts.append(a_ + (b_ - a_) * (da / (da - db)))
        if len(pts) == 2: segs.append([pts[0][1:], pts[1][1:]])
    return np.array(segs)
CUTSEG = section_segments(tris_of('CKPT_APost_L'), PRM['S_CUT'])
def snap_to_segments(P2, segs):
    A = segs[:, 0]; B = segs[:, 1]; E = B - A; L2 = np.maximum((E * E).sum(1), 1e-18); out = P2.copy()
    for i, p in enumerate(P2):
        t = np.clip(((p - A) * E).sum(1) / L2, 0, 1); Q = A + E * t[:, None]; j = np.argmin(((Q - p) ** 2).sum(1)); out[i] = Q[j]
    return out
# ------------------------------------------------ 4. fine foot field + MC + snapping + Taubin
HF = PRM['HF']
fx = np.arange(0.70, 0.985, HF); fy = np.arange(3.385, PRM['Y_SEAM'] + 0.006, HF); fz = np.arange(2.70, 2.985, HF)
H0 = H; H = HF
SDf, SRCf, XGf = field(fx, fy, fz)
H = H0
SDs = ndimage.gaussian_filter(SDf, PRM['SIG'])
V, F, Nn, _ = marching_cubes(SDs, 0.0, spacing=(HF, HF, HF), gradient_direction='ascent')
V += np.array([fx[0], fy[0], fz[0]]); print('foot MC', len(V), len(F))
C = V[F].mean(1); Ac = to_a(C)
iy = np.clip(np.round((C[:, 1] - fy[0]) / HF).astype(int), 0, len(fy) - 1); iz = np.clip(np.round((C[:, 2] - fz[0]) / HF).astype(int), 0, len(fz) - 1)
xgc = XGf[iy, iz]; xbc = np.where(np.isfinite(xgc), xgc, LX(C[:, 1], C[:, 2]) + 0.003)
JB = np.array([np.where(np.isfinite(r))[0][0] if np.isfinite(r).any() else -1 for r in XGf])         # r7d: same clip as the field below the glass
jb = JB[iy]; hasg = jb >= 0; zbot = np.where(hasg, fz[np.maximum(jb, 0)], 0.0); xbot = np.where(hasg, XGf[iy, np.maximum(jb, 0)], 0.0)
ext = xbot + 0.9 * np.maximum(zbot - C[:, 2], 0.0); xbc = np.where(hasg & (C[:, 2] < zbot), np.maximum(xbc, ext), xbc)
TMIN, TMAX = float(HP[:, 0].min()), float(HP[:, 0].max())
footm = (Ac[:, 1] > TMIN - 0.03) & (Ac[:, 1] < TMAX + 0.03) & (Ac[:, 2] > PRM['FOOT_W'])   # r7d: incl. the column's outboard extension
keep = (C[:, 0] < xbc - 0.0004) & ~((Ac[:, 0] > PRM['S_CUT']) & footm) & (C[:, 1] <= PRM['Y_SEAM']) & (C[:, 2] > fz[0] + 0.003)
F2 = F[keep]; used = np.unique(F2); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used)); V2 = V[used].copy(); F2 = remap[F2]
# boundary vertices
from collections import defaultdict
ec = defaultdict(int)
for f in F2:
    for a_, b_ in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): ec[(min(a_, b_), max(a_, b_))] += 1
bnd = np.zeros(len(V2), bool)
for (a_, b_), c_ in ec.items():
    if c_ == 1: bnd[a_] = bnd[b_] = True
A2 = to_a(V2)
seam_y = bnd & (V2[:, 1] > PRM['Y_SEAM'] - 0.005)
seam_c = bnd & (np.abs(A2[:, 0] - PRM['S_CUT']) < 0.005) & (A2[:, 1] > TMIN - 0.03) & (A2[:, 1] < TMAX + 0.03) & ~seam_y
# y seam -> nearest point on the sweep's first ring (x, z), y = Y_SEAM
segs = np.stack([SEAM_RING[:-1], SEAM_RING[1:]], 1)
V2[seam_y, 1] = PRM['Y_SEAM']; V2[np.where(seam_y)[0][:, None], [0, 2]] = snap_to_segments(V2[seam_y][:, [0, 2]], segs)
# column seam -> old cut ring (t, w), s = S_CUT
tw = snap_to_segments(A2[seam_c][:, 1:3], CUTSEG)
V2[seam_c] = np.array(PP0) + PRM['S_CUT'] * np.array(PD) + tw[:, :1] * np.array(PU) + tw[:, 1:2] * np.array(PW)
print('seam y', int(seam_y.sum()), 'seam column', int(seam_c.sum()), 'other boundary', int((bnd & ~seam_y & ~seam_c).sum()))
# r7d: stitch - insert the foot's seam vertices into the sweep's first band (n-gons), so the two meshes weld without T-junction cracks
r0 = rings[0]; P0r = SV[r0][:, [0, 2]]; Aa = P0r[:-1]; Bb = P0r[1:]; Ee = Bb - Aa; L2e = np.maximum((Ee * Ee).sum(1), 1e-18)
ins = {k: [] for k in range(len(Aa))}
for qi in np.where(seam_y)[0]:
    q = V2[qi, [0, 2]]; t = np.clip(((q - Aa) * Ee).sum(1) / L2e, 0, 1); d = ((Aa + Ee * t[:, None] - q) ** 2).sum(1); k = int(np.argmin(d))
    if d[k] > 1e-10 or t[k] < 1e-4 or t[k] > 1 - 1e-4: continue
    ins[k].append((float(t[k]), V2[qi].copy()))
SVl = [tuple(v) for v in SV]; nst = 0
for k in range(len(Aa)):
    if not ins[k]: continue
    pts = sorted(ins[k], key=lambda e: e[0]); ids = []
    for _, v in pts: ids.append(len(SVl)); SVl.append((v[0], PRM['Y_SEAM'], v[2]))
    f = SF[k]; base = [r0[k], r0[k + 1], rings[1][k + 1], rings[1][k]]
    SF[k] = (base[:1] + ids + base[1:]) if list(f) == base else (base[:1] + ids + base[1:])[::-1]; nst += len(ids)
SV = np.array(SVl); ML = max(len(f) for f in SF)
np.savez_compressed(os.path.join(OUT, 'sweep_L.npz'), V=SV.astype(np.float32), F=np.array([list(f) + [-1] * (ML - len(f)) for f in SF], np.int32),
                    nring=len(rings[0]), nrings=len(rings))
print('stitched', nst, 'seam vertices into the sweep (max face', ML, ')')
# Taubin smoothing (boundary fixed)
nbr = [[] for _ in range(len(V2))]
for (a_, b_) in ec: nbr[a_].append(b_); nbr[b_].append(a_)
deg = np.array([len(n) for n in nbr]); rows = np.repeat(np.arange(len(V2)), deg); cols = np.concatenate([n for n in nbr if n] or [[0]])
from scipy.sparse import csr_matrix
Wm = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(V2), len(V2))); Dinv = 1.0 / np.maximum(deg, 1)
free = ~bnd
for _ in range(PRM['TAUBIN']):
    for lam in (0.50, -0.53):
        L = (Wm @ V2) * Dinv[:, None] - V2; V2[free] += lam * L[free]
# normals from the (smoothed) field gradient
gx, gy, gz = np.gradient(SDs, HF)
def samp(G, P):
    q = ((P - [fx[0], fy[0], fz[0]]) / HF).T; return ndimage.map_coordinates(G, q, order=1, mode='nearest')
N2 = np.stack([samp(gx, V2), samp(gy, V2), samp(gz, V2)], 1); N2 /= np.maximum(np.linalg.norm(N2, axis=1), 1e-12)[:, None]
fn = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]); flip = (fn * N2[F2].mean(1)).sum(1) < 0; F2[flip] = F2[flip][:, ::-1]
np.savez_compressed(os.path.join(OUT, 'foot_L.npz'), V=V2.astype(np.float32), F=F2.astype(np.int32), N=N2.astype(np.float32), seam=(seam_y | seam_c))
json.dump({'prm': PRM, 'col_hull_tw': HP.round(4).tolist(), 'col_t': [TMIN, TMAX], 'foot': {'verts': int(len(V2)), 'faces': int(len(F2))},
           'zb': {str(round(y, 2)): round(float(z), 4) for y, z in zip(YB[::5], ZB[::5])}, 'fit_x': FIT_X.tolist(), 'fit_z': FIT_Z.tolist()}, open(os.path.join(OUT, 'sill_L.json'), 'w'), indent=1)
print('foot faces', len(F2), 'verts', len(V2), 'done')
