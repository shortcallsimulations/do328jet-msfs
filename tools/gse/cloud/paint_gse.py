# GSE base maps (4096) for the GSE Painter project (2026-11-24; the author: "When you open painter you can also texture our new ground service
# equipment. The air hoses typically have a black stripe on them you can search for references").
# Same scheme as det/paint_det.py r2: each material keeps its Blender colour (or a designed PBR value where the Blender value is a
# placeholder), plus procedural wear from the Painter AO bake and each texel's 3D (world) position:
#   grime    : recesses from the baked AO (ground-plane occluders) x 3D noise, strength per material class
#   dust     : ground splash up the lower 0.5 m of every part + a light film on upward faces (shows most on the black / dark paint)
#   streaks  : rain / dirt streaks down vertical panels (noise stretched vertically)
#   chips    : convex sharp mesh edges (3D distance, 6 mm band x noise) -> paint chipped to dark steel, a little rust low down
#   galv     : galvanised frames - soft spangle (brightness / roughness noise), dull patches, white rust low down / in recesses
#   soot     : exhaust stacks (small vertical cylinders standing on the roofs) - sooted from the top
#   tubes    : from the dump's HX (turns around the tube, metres along it):
#      PCA (pre-conditioned air) duct (GSE_ACU_Hose, M_GSE_Hose): yellow fabric over a steel wire helix (groove shading, 35 mm pitch) with a
#        black rubber spiral WEAR STRIP (120 mm pitch, 28 mm wide); scuffed where it lies on the ground
#      air-start hose (GSE_ASU_Hose tube): hi-vis woven scuffer jacket (lime-yellow, weave pattern) with a black spiral wear strip (100 mm
#        pitch, 18 mm) - r1 model colour was dark grey (M_GSE_Dark), placeholder
#      GPU cable (M_GSE_Cable): black rubber, matte, scuffs along it, dust where it lies on the ground
#   placards : plain plate + thin dark border (no text, no logos)
#   underside: the collapsed underside texel -> dark
# No maker names / logos anywhere.
# Outputs (<out>/GSE_*.png, 4096): base_color_srgb, base_roughness, base_metallic, grime_mult_srgb (multiply), grime_rough_add, cov.npy
#   python3 paint_gse.py <dump.npz> <GSE_fbx.json> <ao.png> <underside u,v> <out_dir>
import sys, os, json, subprocess, numpy as np
def MEM(tag):
    rs = int(open('/proc/self/statm').read().split()[1]) * 4096 / 2**30; print('[mem] %-12s %.2f GB' % (tag, rs), flush=True)
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
NPZ, FJ, AOP, UND, OUTD = sys.argv[1:6]; S = 'GSE'; N = 4096; os.makedirs(OUTD, exist_ok=True)
d = np.load(NPZ); TEX = d['TEX']; P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); PART = d['PART']; MAT = d['MAT']; HX = d['HX'].astype(np.float64)
names = [str(x) for x in d['names']]; mats = [str(x) for x in d['mats']]
if not TEX.all(): raise RuntimeError('tex_keep faces in the GSE set')
FJD = json.load(open(FJ)); GROUND = {g['cart']: g['z'] + 0.001 for g in FJD['grounds']}
def grp(n): return 'GSE_GPU' if n.startswith('GSE_GPU') else ('GSE_ACU' if n.startswith('GSE_ACU') else 'GSE_ASU')
GZP = np.array([GROUND[grp(n)] for n in names])
def s2l(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
# Blender colours (linear) of the GSE materials (gse_build.py)
BL = {'M_GSE_Amber': (1, 0.55, 0.05), 'M_GSE_Black': (0.035, 0.035, 0.038), 'M_GSE_Cable': (0.02, 0.02, 0.02), 'M_GSE_Dark': (0.1, 0.1, 0.11),
      'M_GSE_Galv': (0.62, 0.63, 0.64), 'M_GSE_Hose': (0.9, 0.66, 0.08), 'M_GSE_Panel': (0.35, 0.37, 0.4), 'M_GSE_Placard': (0.92, 0.92, 0.88),
      'M_GSE_RedLens': (0.75, 0.05, 0.04), 'M_GSE_Rim': (0.75, 0.75, 0.76), 'M_GSE_Screen': (0.15, 0.25, 0.3), 'M_GSE_Tyre': (0.03, 0.03, 0.03),
      'M_GSE_White': (0.88, 0.88, 0.86), 'M_GSE_Yellow': (0.92, 0.7, 0.05)}
# (sRGB colour or None = Blender colour, roughness, metallic, class)
M = {'M_GSE_White': ((0.91, 0.91, 0.89), 0.42, 0.0, 'paint'),            # white enamel (Blender 0.88 linear = 0.95 sRGB: a touch hot)
     'M_GSE_Panel': (None, 0.48, 0.0, 'paint'),
     'M_GSE_Yellow': ((0.95, 0.76, 0.12), 0.42, 0.0, 'paint'),            # safety yellow
     'M_GSE_Black': (None, 0.50, 0.0, 'paint_dark'),
     'M_GSE_Dark': (None, 0.55, 0.0, 'paint_dark'),
     'M_GSE_Galv': ((0.76, 0.77, 0.78), 0.48, 0.85, 'galv'),            # hot-dip galvanised steel
     'M_GSE_Rim': ((0.78, 0.78, 0.79), 0.40, 0.55, 'rim'),               # silver-painted steel rims
     'M_GSE_Tyre': ((0.17, 0.17, 0.17), 0.88, 0.0, 'tyre'),
     'M_GSE_Hose': ((0.93, 0.76, 0.14), 0.80, 0.0, 'pca'),               # yellow PCA duct fabric
     'M_GSE_Cable': ((0.10, 0.10, 0.105), 0.62, 0.0, 'cable'),
     'M_GSE_Amber': (None, 0.12, 0.0, 'lens'), 'M_GSE_RedLens': (None, 0.12, 0.0, 'lens'), 'M_GSE_Screen': (None, 0.08, 0.0, 'lens'),
     'M_GSE_Placard': ((0.93, 0.93, 0.90), 0.40, 0.0, 'placard')}
GRIME_K = {'paint': 0.55, 'paint_dark': 0.35, 'galv': 0.6, 'rim': 0.6, 'tyre': 0.25, 'pca': 0.45, 'asu': 0.45, 'cable': 0.2, 'lens': 0.1, 'placard': 0.4}
DUST_K = {'paint': 0.55, 'paint_dark': 1.0, 'galv': 0.6, 'rim': 0.9, 'tyre': 0.6, 'pca': 0.7, 'asu': 0.7, 'cable': 1.0, 'lens': 0.25, 'placard': 0.3}
TAB = np.zeros((len(mats), 5)); CLS = []
for i, m in enumerate(mats):
    c, r, mt, k = M[m]
    if c is None: c = tuple(l2s(BL[m]))
    TAB[i] = (*c, r, mt); CLS.append(k)
CLS = np.array(CLS, dtype=object)
# ---- raster (C rasteriser: last triangle wins; texel centres) ----
fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); fl = np.linalg.norm(fn, axis=1); fnu = fn / np.maximum(fl, 1e-12)[:, None]
TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1.0 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = fnu[:, None, :]
pre = '/tmp/claude-0/gse_paint'; TT.tofile(pre + '_tris.f32'); NTRI = len(TT); del TT
subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(NTRI), pre], check=True)
tid = np.fromfile(pre + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]; t = tid[cov]
X = np.asarray(np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64)
NN = np.asarray(np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-9)[:, None]
m = MAT[t]; part = PART[t]; cls = CLS[m]; pn = np.array(names)[part]; mn = np.array(mats)[m]
h = X[:, 2] - GZP[part]                                                  # height above this cart's ground
rep = {'set': S, 'texels': int(len(cov)), 'sheet': N}
rng = np.random.default_rng(29); PERM = rng.integers(0, 2**31 - 1, 4096)
def hash3(ix, iy, iz):
    hh = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); return (PERM[np.abs(hh) % 4096] % 100000) / 50000.0 - 1.0
def _vnoise(Y, scale):
    Y = Y / scale; i = np.floor(Y).astype(np.int64); f = Y - i; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
CH = 1 << 20                                                             # chunked (7 GB box: 10 M texels at 4K)
def vnoise(Y, scale):
    out = np.empty(len(Y), np.float32)
    for a in range(0, len(Y), CH): out[a:a + CH] = _vnoise(Y[a:a + CH], scale)
    return out
def cell(Y, scale):                                                      # piecewise-constant cells (galvanised spangle)
    out = np.empty(len(Y), np.float32)
    for a in range(0, len(Y), CH):
        i = np.floor(Y[a:a + CH] / scale).astype(np.int64); out[a:a + CH] = hash3(i[:, 0], i[:, 1], i[:, 2])
    return out
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
MEM('raster')
n1 = vnoise(X, 0.08); n2 = vnoise(X + 7.1, 0.015); n3 = vnoise(X + 3.3, 0.35)
col = TAB[m, :3].copy(); rough = TAB[m, 3].copy(); metal = TAB[m, 4].copy()
ao = np.array(Image.open(AOP).convert('L')).reshape(-1)[cov] / 255.0
painted = np.isin(cls, ['paint', 'paint_dark'])
col[painted] *= (1 + 0.03 * n3[painted])[:, None]; rough += 0.03 * n1 + 0.02 * n2
MEM('noise')
# ---- tubes: per-texel (turns, metres) from the dump's HX by barycentric interpolation ----
tube = HX[t, 0, 0] >= 0
ti = t[tube]; A_ = P[ti, 0]; v0 = P[ti, 1] - A_; v1 = P[ti, 2] - A_; v2 = X[tube] - A_
d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
den = np.maximum(d00 * d11 - d01 * d01, 1e-18); wb = (d11 * d20 - d01 * d21) / den; wc = (d00 * d21 - d01 * d20) / den; wa = 1 - wb - wc
TURN = np.zeros(len(cov)); SL = np.zeros(len(cov))
TURN[tube] = wa * HX[ti, 0, 0] + wb * HX[ti, 1, 0] + wc * HX[ti, 2, 0]; SL[tube] = wa * HX[ti, 0, 1] + wb * HX[ti, 1, 1] + wc * HX[ti, 2, 1]
TURN = TURN % 1.0
def band(phase, w, soft=0.12):                                          # 1 inside a band of width w (fraction of the period) around phase 0
    q = np.abs(((phase + 0.5) % 1.0) - 0.5); return 1 - sstep((q - w / 2) / (soft * w + 1e-6) + 0.5)
pca = tube & (pn == 'GSE_ACU_Hose'); asu = tube & (pn == 'GSE_ASU_Hose'); cab = tube & (pn == 'GSE_GPU_Cable')
cls = cls.copy(); cls[asu] = 'asu'
# PCA duct: wire helix grooves + black spiral wear strip
wire = 0.5 + 0.5 * np.cos(2 * np.pi * (SL[pca] / 0.035 - TURN[pca]))
col[pca] *= (1 - 0.13 * wire ** 3)[:, None]; rough[pca] += 0.05 * wire
ws = band(SL[pca] / 0.12 - TURN[pca], 0.028 / 0.12)
STRIP = np.array([0.075, 0.075, 0.08]); col[pca] = col[pca] * (1 - ws[:, None]) + STRIP * ws[:, None]; rough[pca] = rough[pca] * (1 - ws) + 0.62 * ws
col[pca] *= (1 + 0.04 * n2[pca])[:, None]                               # fabric mottling
rep['pca_strip_frac'] = round(float(ws.mean()), 3) if pca.any() else 0
# air-start hose: hi-vis woven scuffer jacket + black spiral wear strip
if asu.any():
    HV = np.array([0.80, 0.86, 0.16])
    wv = (0.5 + 0.5 * np.cos(2 * np.pi * (SL[asu] / 0.012 + TURN[asu] * 26))) * (0.5 + 0.5 * np.cos(2 * np.pi * (SL[asu] / 0.012 - TURN[asu] * 26)))
    col[asu] = HV * (1 - 0.12 * wv)[:, None] * (1 + 0.04 * n2[asu])[:, None]; rough[asu] = 0.78 + 0.06 * wv; metal[asu] = 0
    ws2 = band(SL[asu] / 0.10 - TURN[asu], 0.018 / 0.10)
    col[asu] = col[asu] * (1 - ws2[:, None]) + STRIP * ws2[:, None]; rough[asu] = rough[asu] * (1 - ws2) + 0.62 * ws2
    rep['asu_strip_frac'] = round(float(ws2.mean()), 3)
# GPU cable: matte black rubber with scuffs along it
if cab.any():
    sc = sstep(0.55 + 1.2 * vnoise(np.stack([SL[cab] / 0.05, TURN[cab] * 3, np.zeros(cab.sum())], 1), 1.0)) * 0.25
    col[cab] = col[cab] * (1 - sc[:, None]) + np.array([0.30, 0.30, 0.30]) * sc[:, None]; rough[cab] += 0.12 * sc
# ground contact on tubes: underside near the ground -> scuffed + dirty
gc = tube & (h < 0.35) & (NN[:, 2] < 0.2)
gcw = sstep((0.35 - h[gc]) / 0.25) * sstep((0.2 - NN[gc, 2]) / 0.5) * (0.6 + 0.4 * sstep(0.5 + n2[gc]))
rep['tube_ground_texels'] = int(gc.sum())
MEM('tubes')
# ---- edges: convex sharp mesh edges (> 35 deg) and open edges -> 3D distance per texel (per part) ----
q = np.round(P / 1e-4).astype(np.int64); vk = {}; tv = np.empty((len(P), 3), np.int64)
for i in range(len(P)):
    for j in range(3):
        tv[i, j] = vk.setdefault((int(PART[i]), q[i, j, 0], q[i, j, 1], q[i, j, 2]), len(vk))
cen = P.mean(1); EM = {}
okf = fl > 1e-14
for i in range(len(P)):
    if not okf[i]: continue
    for a_, b_ in ((0, 1), (1, 2), (2, 0)):
        e = (min(tv[i, a_], tv[i, b_]), max(tv[i, a_], tv[i, b_])); EM.setdefault(e, []).append((i, a_, b_))
SEG = []; SPT = []
for e, L in EM.items():
    i, a_, b_ = L[0]
    if HX[i, 0, 0] >= 0: continue                                       # tube faces: no chips
    if len(L) == 1: sharp = True
    elif len(L) == 2:
        k_ = L[1][0]; cosang = float(np.dot(fnu[i], fnu[k_])); convex = np.dot(cen[k_] - cen[i], fnu[i]) < 1e-7
        sharp = convex and cosang < np.cos(np.radians(35))
    else: sharp = False
    if sharp: SEG.append((P[i, a_], P[i, b_])); SPT.append(int(PART[i]))
pts = []; ppart = []
for (p0, p1), pp in zip(SEG, SPT):
    n_ = max(2, int(np.linalg.norm(p1 - p0) / 0.002) + 1); tt_ = np.linspace(0, 1, n_)[:, None]
    pts.append(p0 + (p1 - p0) * tt_); ppart.append(np.full(n_, pp))
pts = np.concatenate(pts); ppart = np.concatenate(ppart); dedge = np.full(len(cov), 1.0)
for pp in np.unique(part):
    s_ = part == pp; e_ = ppart == pp
    if e_.any(): dedge[s_] = cKDTree(pts[e_]).query(X[s_], distance_upper_bound=0.03)[0]
MEM('edges_q')
dedge = np.where(np.isfinite(dedge), dedge, 1.0)
rep['sharp_edges'] = len(SEG)
# chips: band 6 mm x patchy noise, more low down (kicked / bumped) - paint only
lowk = 0.55 + 0.45 * sstep((0.8 - h) / 0.6)
ew = sstep((0.006 - dedge) / 0.004) * sstep((n2 + 0.15 * n1 - 0.05) / 0.25) * lowk
ew[~painted] = 0
STEEL = np.array([0.33, 0.32, 0.31]); RUST = np.array([0.45, 0.28, 0.17])
rust = sstep((0.45 - h) / 0.35) * sstep(0.5 + n1)
chipc = STEEL * (1 - 0.5 * rust[:, None]) + RUST * 0.5 * rust[:, None]
col = col * (1 - 0.75 * ew[:, None]) + chipc * 0.75 * ew[:, None]; metal = np.maximum(metal, 0.45 * ew * (1 - rust)); rough += 0.12 * ew
# worn paint halo around the chips (slightly lighter / duller on dark paint, greyer on white)
halo = sstep((0.012 - dedge) / 0.008) * 0.25 * sstep(0.5 + n2) * painted
rough += 0.06 * halo
rep['chip_mean_paint'] = round(float(ew[painted].mean()), 4) if painted.any() else 0
MEM('chips')
# ---- galvanised: spangle, dull patches, white rust ----
gv = cls == 'galv'
if gv.any():
    sp = 0.65 * vnoise(X[gv] + 11.0, 0.022) + 0.35 * vnoise(X[gv] + 5.0, 0.007)          # r3b: soft spangle (r3: blocky cells)
    col[gv] *= (1 + 0.04 * sp)[:, None]; rough[gv] += 0.06 * sp
    dull = sstep(0.4 + 1.2 * n3[gv]); col[gv] *= (1 - 0.12 * dull)[:, None]; rough[gv] += 0.12 * dull; metal[gv] -= 0.2 * dull
    wr = sstep((0.6 - h[gv]) / 0.5) * sstep((0.8 - ao[gv]) / 0.3 + 0.3) * sstep(0.2 + 1.5 * n2[gv]) * 0.6
    col[gv] = col[gv] * (1 - wr[:, None]) + np.array([0.82, 0.82, 0.80]) * wr[:, None]; metal[gv] *= (1 - wr); rough[gv] += 0.3 * wr
    rep['galv_white_rust'] = round(float(wr.mean()), 4)
# ---- rims: brake / road dust towards the hub and low down ----
rm = cls == 'rim'
col[rm] *= (1 - 0.25 * sstep((0.25 - h[rm]) / 0.2) * sstep(0.5 + n1[rm]))[:, None]
MEM('galv')
# ---- exhaust stacks: small vertical cylinder components standing above each cart's roof -> soot from the top ----
par = np.arange(len(vk))
def fnd(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for tri in tv:
    a = fnd(tri[0])
    for b in tri[1:]:
        b = fnd(b)
        if a != b: par[b] = a
comp = np.array([fnd(tri[0]) for tri in tv]); STACK = {}
for c in np.unique(comp):
    s_ = np.nonzero(comp == c)[0]; pp = int(PART[s_[0]])
    if HX[s_[0], 0, 0] >= 0 or not names[pp] in ('GSE_GPU', 'GSE_ACU', 'GSE_ASU'): continue
    V = P[s_].reshape(-1, 3); lo = V.min(0); hi = V.max(0); ext = hi - lo
    top = P[PART == pp][:, :, 2].max()
    mset = {mats[x] for x in MAT[s_]}
    if mset == {'M_GSE_Galv'} and max(ext[0], ext[1]) < 0.16 and abs(ext[0] - ext[1]) < 0.02 and ext[2] >= 0.15 and hi[2] > top - 0.06:
        STACK[int(c)] = (pp, float(lo[2]), float(hi[2]), V[:, :2].mean(0))
rep['stacks'] = [{'part': names[v[0]], 'z': [round(v[1], 3), round(v[2], 3)], 'xy': [round(float(x), 3) for x in v[3]]} for v in STACK.values()]
soot = np.zeros(len(cov))
cmp_t = comp[t]
for c, (pp, z0, z1, xy) in STACK.items():
    s_ = cmp_t == c; ft = np.clip((X[s_, 2] - z0) / max(z1 - z0, 1e-3), 0, 1)
    soot[s_] = np.maximum(soot[s_], (0.25 + 0.7 * sstep((ft - 0.35) / 0.6)) * (0.8 + 0.2 * sstep(0.5 + n2[s_])))
    r0 = np.linalg.norm(X[:, :2] - xy, axis=1); cap = (part == pp) & (r0 < 0.09) & (X[:, 2] > z1 - 0.01) & (X[:, 2] < z1 + 0.06)
    soot[cap] = np.maximum(soot[cap], 0.85)                                  # rain cap / spark arrestor on top
    # light soot film on the roof around the stack (within 0.35 m, below its top)
    r_ = np.linalg.norm(X[:, :2] - xy, axis=1); near = (part == pp) & (r_ < 0.35) & (X[:, 2] < z1) & (X[:, 2] > z0 - 0.15) & (NN[:, 2] > 0.6)
    soot[near] = np.maximum(soot[near], 0.35 * sstep((0.35 - r_[near]) / 0.3) * sstep(0.45 + n1[near]))
SOOT = np.array([0.06, 0.055, 0.05]); col = col * (1 - soot[:, None]) + SOOT * soot[:, None]; rough += 0.15 * soot; metal *= (1 - soot)
rep['soot_texels'] = int((soot > 0.05).sum())
MEM('stacks')
# ---- placards: thin dark border inside each placard island ----
COV = np.zeros(N * N, bool); COV[cov] = True; COV = COV.reshape(N, N)
plm = np.zeros(N * N, bool); plm[cov[mn == 'M_GSE_Placard']] = True; plm = plm.reshape(N, N)
if plm.any():
    dpl = ndimage.distance_transform_edt(plm).reshape(-1)[cov]; ip = mn == 'M_GSE_Placard'
    bd = ((dpl > 2.0) & (dpl <= 4.0) & ip).astype(float)
    col = col * (1 - 0.8 * bd[:, None]) + np.array([0.18, 0.18, 0.18]) * 0.8 * bd[:, None]
MEM('placards')
# ---- dust: ground splash + film on upward faces ----
kd = np.array([DUST_K[c] for c in cls])
dg = sstep((0.50 - h) / 0.45) * (0.55 + 0.45 * sstep(0.5 + 1.2 * n1)) * 0.42
dt = sstep((NN[:, 2] - 0.55) / 0.35) * sstep(0.35 + 1.0 * n3) * 0.22
dg[tube] *= 0.3                                                          # tubes: their own ground-contact dirt below
dust = np.clip((dg + dt) * kd, 0, 0.6)
DUST = np.array([0.56, 0.52, 0.45]); col = col * (1 - dust[:, None]) + DUST * dust[:, None]; rough += 0.18 * dust; metal *= (1 - 0.7 * dust)
if gc.any():
    col[gc] = col[gc] * (1 - 0.45 * gcw[:, None]) + DUST * 0.45 * gcw[:, None]; rough[gc] += 0.1 * gcw
rep['dust_mean'] = round(float(dust.mean()), 4)
# ---- streaks down vertical panels (multiply) ----
vert = sstep((0.35 - np.abs(NN[:, 2])) / 0.2) * painted
nst = vnoise(X * np.array([1.0, 1.0, 0.08]) + 2.3, 0.05)              # r3b: sparse 5 cm wide runs (r3: dense 2 cm lines)
streak = vert * sstep((nst - 0.2) / 0.35) * sstep((h - 0.15) / 0.3) * 0.35
# ---- grime from AO ----
g = sstep((0.92 - ao) / 0.35) * (0.6 + 0.4 * sstep(0.5 + n1))
k = np.array([GRIME_K[c] for c in cls]); g = np.clip(g * k + 0.30 * streak, 0, 1)
col = np.clip(col, 0, 1); rough = np.clip(rough, 0.05, 1); metal = np.clip(metal, 0, 1)
rep['grime_mean'] = round(float(g.mean()), 4)
for _v in ('X', 'NN', 'h', 'n1', 'n2', 'n3', 'ao', 'dedge', 'ew', 'halo', 'rust', 'chipc', 'lowk', 'kd', 'dg', 'dt', 'dust', 'vert', 'nst', 'streak',
           'soot', 'cmp_t', 'TURN', 'SL', 'k', 'pn', 'mn', 'part', 'm', 't', 'tid', 'pts', 'ppart'):
    globals().pop(_v, None)
col = col.astype(np.float32); rough = rough.astype(np.float32); metal = metal.astype(np.float32); g = g.astype(np.float32)
MEM('grime')
def img(vals, ch):
    A = np.zeros((N * N, ch) if ch > 1 else N * N, np.float32); A[cov] = vals; return A.reshape((N, N, ch) if ch > 1 else (N, N))
BC = img(col, 3); RO = img(rough, 1); ME = img(metal, 1); G = img(g, 1)
# underside texel (collapsed faces, zero area): an 8 x 8 px dark block at its UV
uu, vv = [float(x) for x in UND.split(',')]; cx = int(uu * N); cy = int((1 - vv) * N)
y0, y1, x0, x1 = max(cy - 4, 0), min(cy + 4, N), max(cx - 4, 0), min(cx + 4, N)
if COV[y0:y1, x0:x1].any(): raise RuntimeError('underside block overlaps an island')
BC[y0:y1, x0:x1] = 0.12; RO[y0:y1, x0:x1] = 0.8; ME[y0:y1, x0:x1] = 0; G[y0:y1, x0:x1] = 0; COV[y0:y1, x0:x1] = True
rep['underside_px'] = [cx, cy]
MEM('imgs')
dist, (iy, ix) = ndimage.distance_transform_edt(~COV, return_indices=True); far = dist > 12
def dil(A): B = A[iy, ix]; B[far] = 0; return B
BC = dil(BC); RO = dil(RO); ME = dil(ME); G = dil(G)
mult = 1 - G[..., None] * (np.array([70, 66, 60]) / 255.0)
Image.fromarray(np.round(BC * 255).astype(np.uint8)).save(OUTD + '/%s_base_color_srgb.png' % S)
Image.fromarray(np.round(RO * 255).astype(np.uint8)).save(OUTD + '/%s_base_roughness.png' % S)
Image.fromarray(np.round(ME * 255).astype(np.uint8)).save(OUTD + '/%s_base_metallic.png' % S)
Image.fromarray(np.round(np.clip(mult, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_mult_srgb.png' % S)
Image.fromarray(np.round(np.clip(G * 0.18, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_rough_add.png' % S)
np.save(OUTD + '/%s_cov.npy' % S, COV)
json.dump(rep, open(OUTD + '/%s_paint_info.json' % S, 'w'), indent=1); print(json.dumps(rep))
