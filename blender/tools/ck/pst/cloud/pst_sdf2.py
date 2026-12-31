# Pillar r7b (2026-10-21): LH window sill (explicit sweep, aft of Y_SEAM) + A-post foot (SDF -> fine marching cubes, smoothed,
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
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/r7b'; os.makedirs(OUT, exist_ok=True)
PRM = dict(H=0.002, X0=0.66, X1=1.10, Y0=3.30, Y1=4.16, Z0=2.66, Z1=3.02,
           S_CUT=-0.25, COL_DIL=0.0000, R_AB=0.026, ZC_MAX=2.775, ZC_DROP=0.064, NOSE_H=0.022, NOSE_PROUD=0.009, NOSE_R=0.012,
           G_ABOVE=0.016, TUCK=0.006, Y_END=4.112, Y_END_R=0.010, BULGE=(0.30, 0.80), Y_FWD=3.40, COL_CAP_R=0.008, TUCK_D=0.030, Y_SEAM=3.620, HF=0.00125, SIG=0.8, TAUBIN=10)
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
    return M
GLT = tris_of('GLASS_Cockpit'); GLT = GLT[GLT.mean(1)[:, 0] > 0.45]
XG = raster_minx(GLT, ys, zs)                                  # (NY, NZ)
# side-window glass bottom z_b(y): lowest z with glass at x > 0.80 (side window), smoothed
def glass_bottom(y):
    k = (GLT.mean(1)[:, 0] > 0.80) & (np.abs(GLT.mean(1)[:, 1] - y) < 0.012)
    return GLT[k][:, :, 2].min() if k.any() else np.nan
YB = np.arange(3.50, 4.13, 0.01); ZB = np.array([glass_bottom(y) for y in YB])
ok = np.isfinite(ZB); ZB = np.interp(YB, YB[ok], ZB[ok]); ZB = ndimage.gaussian_filter1d(ZB, 1.5)
def zb(y): return np.interp(y, YB, ZB)
def zC(y): return np.minimum(PRM['ZC_MAX'], zb(np.maximum(y, 3.58)) - PRM['ZC_DROP'])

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
def sill_profile(y):
    zc = float(zC(y)); zn = zc + PRM['NOSE_H']; xw = float(FX(y, zc)); xn = xw - PRM['NOSE_PROUD']
    zg = float(zb(max(y, 3.53))) + PRM['G_ABOVE']
    jz = int(round((zg - zs[0]) / H)); iy = int(round((y - ys[0]) / H))
    xg = XG[min(max(iy, 0), NY - 1), min(max(jz, 0), NZ - 1)]
    if not np.isfinite(xg) or y < 3.535:                      # no side glass here: run the top up into the post foot
        xg2, zg2 = xn + 0.060, zc + 0.12
        if np.isfinite(xg) and y >= 3.50: w = (y - 3.50) / 0.035; xg, zg = xg2 * (1 - w) + (xg - 0.0005) * w, zg2 * (1 - w) + zg * w
        else: xg, zg = xg2, zg2
    else: xg -= 0.0005
    G = np.array([xg, zg]); T0 = np.array([xn + 0.014, zn + 0.006]); dlt = G - T0
    K = T0 + np.array([PRM['BULGE'][0] * dlt[0], PRM['BULGE'][1] * dlt[1]])
    top = bezier(G, K, T0)                                    # glass edge -> nose
    C1 = np.array([xn, zn + 0.006])
    xb = max(xg, float(LX(y, zc))) + 0.04
    poly = np.vstack([top, C1, [xn, zc], [xw + PRM['TUCK'], zc], [xw + PRM['TUCK'], zc - PRM['TUCK_D']], [xb, zc - PRM['TUCK_D']], [xb, zg + 0.03], [xg + 0.004, zg + 0.03]])
    ic = len(top)                                             # C1 index -> nose round
    poly = round_poly(poly, ic, PRM['NOSE_R'])
    return poly, dict(y=y, zc=zc, zn=zn, xw=xw, xn=xn, xg=float(xg), zg=float(zg))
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
# close behind the glass: points with w < 0.004 pushed to w = -0.05
HP2 = HP.copy(); HP2[HP2[:, 1] < 0.004, 1] = -0.05
def colA(S, Tt, Wt):
    d = poly_sdf2(HP2, Tt, Wt) - PRM['COL_DIL']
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
        a = colA(Aq[..., 0], Aq[..., 1], Aq[..., 2]); a = smax(a, float(zC(y)) - ZZ, PRM['COL_CAP_R'])
        u = smin(a, b, PRM['R_AB'])
        xg = XGg[iy][None, :].repeat(NX, 0); xb = np.where(np.isfinite(xg), xg, LX(y, ZZ) + 0.003); cab = XX - xb
        SD[:, iy, :] = np.maximum(u, cab); SRC[:, iy, :] = np.where(cab >= u, 2, np.where(a < b, 1, 0))
    return SD, SRC, XGg
def raster_minx_h(Tr, ys, zs, Hh):
    global H
    h0 = H; H = Hh
    try: return raster_minx(Tr, ys, zs)
    finally: H = h0
# ------------------------------------------------ 1. coarse field (2 mm) -> clean-up SDF + profile table
SD, SRC, _ = field(xs, ys, zs)
np.savez_compressed(os.path.join(OUT, 'sdf_L.npz'), S=SD[::2, ::2, ::2].astype(np.float32), x0=xs[0], y0=ys[0], z0=zs[0], h=2 * H)
PT = []
for y in np.arange(3.40, 4.16, 0.005):
    _, inf = sill_profile(y); PT.append([round(float(v), 5) for v in (y, inf['zc'], inf['zn'], inf['xw'], inf['xn'], inf['xg'], inf['zg'])])
json.dump({'cols': ['y', 'zc', 'zn', 'xw', 'xn', 'xg', 'zg'], 'rows': PT}, open(os.path.join(OUT, 'sill_profile_L.json'), 'w'))
del SD, SRC
# ------------------------------------------------ 2. explicit sweep aft of Y_SEAM (visible part of the profile, fixed sampling)
def vis_profile(y, n_top=44, n_under=3, n_wall=4):
    P, info = sill_profile(y)
    zc, xw, xn = info['zc'], info['xw'], info['xn']
    def idx_of(pt): return int(np.argmin(np.linalg.norm(P - np.array(pt), axis=1)))
    i_fc = idx_of([xn, zc]); i_tk = idx_of([xw + PRM['TUCK'], zc]); i_tb = idx_of([xw + PRM['TUCK'], zc - PRM['TUCK_D']])
    def rs(seg, n):
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))]; t = np.linspace(0, L[-1], n + 1)
        return np.stack([np.interp(t, L, seg[:, 0]), np.interp(t, L, seg[:, 1])], 1)
    a = rs(P[:i_fc + 1], n_top); b = rs(P[i_fc:i_tk + 1], n_under); c = rs(P[i_tk:i_tb + 1], n_wall)
    return np.vstack([a, b[1:], c[1:]]), info
YS = np.r_[np.arange(PRM['Y_SEAM'], PRM['Y_END'] - 0.0005, 0.004), PRM['Y_END']]
rings = []; SV = []; SF = []
for y in YS:
    pr, _ = vis_profile(y); o = len(SV); SV += [(p[0], y, p[1]) for p in pr]; rings.append(list(range(o, o + len(pr))))
for r0, r1 in zip(rings[:-1], rings[1:]):
    for k in range(len(r0) - 1): SF.append([r0[k], r0[k + 1], r1[k + 1], r1[k]])
# aft end cap: fan from the cap centre (flat end at Y_END)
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
TMIN, TMAX = float(HP[:, 0].min()), float(HP[:, 0].max())
footm = (Ac[:, 1] > TMIN - 0.03) & (Ac[:, 1] < TMAX + 0.03) & (Ac[:, 2] > -0.03)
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
seam_y = bnd & (V2[:, 1] > PRM['Y_SEAM'] - 0.0035)
seam_c = bnd & (np.abs(A2[:, 0] - PRM['S_CUT']) < 0.0035) & (A2[:, 1] > TMIN - 0.03) & (A2[:, 1] < TMAX + 0.03) & ~seam_y
# y seam -> nearest point on the sweep's first ring (x, z), y = Y_SEAM
segs = np.stack([SEAM_RING[:-1], SEAM_RING[1:]], 1)
V2[seam_y, 1] = PRM['Y_SEAM']; V2[np.where(seam_y)[0][:, None], [0, 2]] = snap_to_segments(V2[seam_y][:, [0, 2]], segs)
# column seam -> old cut ring (t, w), s = S_CUT
tw = snap_to_segments(A2[seam_c][:, 1:3], CUTSEG)
V2[seam_c] = np.array(PP0) + PRM['S_CUT'] * np.array(PD) + tw[:, :1] * np.array(PU) + tw[:, 1:2] * np.array(PW)
print('seam y', int(seam_y.sum()), 'seam column', int(seam_c.sum()), 'other boundary', int((bnd & ~seam_y & ~seam_c).sum()))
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
           'zb': {str(round(y, 2)): round(float(z), 4) for y, z in zip(YB[::5], ZB[::5])}}, open(os.path.join(OUT, 'sill_L.json'), 'w'), indent=1)
print('foot faces', len(F2), 'verts', len(V2), 'done')
