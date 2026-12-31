# DETAILS base maps (2K) for DETAILS_r2.spp (2026-11-13; the author: "Perfect!" on starting the DETAILS set, "Looks great" on the UVs).
# r2: edge chips from the real mesh edges (3D distance to convex sharp edges > 30 deg / open edges, 2.5 mm band) instead of the baked
#     curvature - on these low-poly parts the per-vertex curvature smeared across whole blade faces (blotchy panels on the ELT / VHF1);
#     pitot heat tint 0.55 -> 0.35; r2c: tint only on the heated head (front 40 %), no bronze on the tube / mast
# Same scheme as gbe/cloud/paint_gbe.py: each part keeps its Blender colour (or a designed PBR value where the Blender value is a
# placeholder, e.g. chrome reflectors / stainless with metallic 0), plus procedural wear from the Painter bakes and each texel's 3D position:
#   grime   : recesses from the baked AO (airframe occluder pass, lens covers removed) x 3D noise, strength per material class
#   edges   : convex sharp mesh edges (3D distance, r2) -> paint chips on antennas / wiper arms / probe masts (alu-grey, a little metal)
#   erosion : blade-antenna leading edges (normal facing forward = -Y) - paint dulled / thinned towards alu-grey
#   belly   : parts low on the belly (WL < 1.7) get a thin flow-streaked oil / exhaust film
#   pitot   : heated pitot heads (M_SteelBrushed on PROBE_Pitot_*, front 40 %) - blue-grey tip -> pale straw -> steel
# Outputs (<out>/DETAILS_*.png, 2048): base_color_srgb, base_roughness, base_metallic, grime_mult_srgb (multiply), grime_rough_add, cov.npy
#   python3 paint_det.py <dump.npz> <ao.png> <curv.png> <out_dir>
import sys, os, json, subprocess, numpy as np
from PIL import Image
from scipy import ndimage
NPZ, AOP, CVP, OUTD = sys.argv[1:5]; S = 'DETAILS'; N = 2048; os.makedirs(OUTD, exist_ok=True)
d = np.load(NPZ); TEX = d['TEX']; P = d['P'][TEX].astype(np.float64); UV = d['UV'][TEX].astype(np.float64); PART = d['PART'][TEX]; MAT = d['MAT'][TEX]
names = [str(x) for x in d['names']]; mats = [str(x) for x in d['mats']]
def s2l(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
BL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'det_matprops.json')))
# (sRGB colour or None = Blender colour, roughness, metallic, class)
M = {'M_AntWhite': ((0.91, 0.91, 0.90), 0.34, 0.0, 'paint'),          # = the fuselage paint white (FUSELAGE set sRGB 0.91)
     'M_AntBase': ((0.84, 0.85, 0.86), 0.42, 0.0, 'paint'),           # painted doubler / base plate, a shade greyer
     'M_Antenna': (None, 0.38, 0.0, 'paint'),                         # VOR/LOC blades: painted (Blender metallic 0.7 placeholder)
     'M_Alu': ((0.80, 0.81, 0.83), 0.38, 1.0, 'metal'), 'M_Stainless': ((0.76, 0.77, 0.78), 0.30, 1.0, 'metal'),
     'M_SteelBrushed': ((0.74, 0.74, 0.76), 0.30, 1.0, 'steel'), 'M_WiperMetal': (None, 0.28, 1.0, 'metal'),
     'M_PortRing': (None, 0.30, 0.9, 'metal'), 'M_ProbePlate': (None, 0.35, 0.8, 'metal'),
     'M_Chrome': ((0.93, 0.93, 0.94), 0.10, 1.0, 'chrome'), 'M_LampChrome': ((0.93, 0.93, 0.94), 0.12, 1.0, 'chrome'),
     'M_LightReflector': ((0.92, 0.92, 0.93), 0.14, 1.0, 'chrome'),
     'M_WiperBlack': ((0.17, 0.17, 0.17), 0.45, 0.0, 'paint_dark'), 'M_ProbeDark': (None, 0.42, 0.3, 'paint_dark'),
     'M_LightBase': (None, 0.45, 0.3, 'paint_dark'), 'M_LampBody': (None, 0.55, 0.0, 'dark'),
     'M_WiperRubber': ((0.16, 0.16, 0.16), 0.85, 0.0, 'rubber'), 'M_WiperStrip': (None, 0.40, 0.85, 'metal'),
     'M_WickBlack': ((0.17, 0.17, 0.17), 0.65, 0.0, 'rubber'), 'M_InletDark': (None, 0.90, 0.0, 'dark'),
     'M_LightWell': (None, 0.60, 0.0, 'well'), 'M_LightRed': (None, 0.14, 0.0, 'lens'), 'M_LightLens': (None, 0.06, 0.0, 'lens'),
     'M_LampFace': (None, 0.20, 0.0, 'lens'), 'M_Blockout': (None, 0.45, 0.0, 'paint'), 'M_RadarGrey': (None, 0.50, 0.3, 'radar'),
     'M_LightBezel': (None, 0.30, 0.8, 'metal')}
GRIME_K = {'paint': 0.55, 'paint_dark': 0.35, 'metal': 0.45, 'steel': 0.4, 'chrome': 0.25, 'dark': 0.3, 'rubber': 0.35, 'well': 0.9,
           'lens': 0.12, 'radar': 0.2, 'misc': 0.5}
TAB = np.zeros((len(mats), 5)); CLS = []
for i, m in enumerate(mats):
    c, r, mt, k = M.get(m, (None, BL.get(m, {}).get('rough', 0.45), BL.get(m, {}).get('met', 0.0), 'misc'))
    if c is None: c = tuple(l2s(BL[m]['dc'][:3])) if m in BL else (0.6, 0.6, 0.6)
    TAB[i] = (*c, r, mt); CLS.append(k)
CLS = np.array(CLS)
# ---- raster (C rasteriser: last triangle wins; texel centres) ----
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1.0 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
pre = '/tmp/claude-0/det_paint'; TT.tofile(pre + '_tris.f32')
subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(len(TT)), pre], check=True)
tid = np.fromfile(pre + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]; t = tid[cov]
X = np.asarray(np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64)
NN = np.asarray(np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-9)[:, None]
m = MAT[t]; part = PART[t]; cls = CLS[m]; pn = np.array(names)[part]; mn = np.array(mats)[m]
rng = np.random.default_rng(23); PERM = rng.integers(0, 2**31 - 1, 4096)
def hash3(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); return (PERM[np.abs(h) % 4096] % 100000) / 50000.0 - 1.0
def vnoise(Y, scale):
    Y = Y / scale; i = np.floor(Y).astype(np.int64); f = Y - i; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
n1 = vnoise(X, 0.06); n2 = vnoise(X + 7.1, 0.012); n3 = vnoise(X + 3.3, 0.25)
nstreak = vnoise(X * np.array([1.0, 0.12, 1.0]) + 1.7, 0.02)          # stretched along STA = flow streaks
col = TAB[m, :3].copy(); rough = TAB[m, 3].copy(); metal = TAB[m, 4].copy()
col *= (1 + 0.025 * n3)[:, None]; rough += 0.03 * n1 + 0.02 * n2
ao = np.array(Image.open(AOP).convert('L')).reshape(-1)[cov] / 255.0
cv = np.array(Image.open(CVP).convert('L')).reshape(-1)[cov] / 255.0
rep = {'set': S, 'texels': int(len(cov)), 'sheet': N}
# edges (r2): convex sharp edges of the real mesh (all triangles of the set, keep faces included for adjacency) -> 3D distance per texel
from scipy.spatial import cKDTree
PA = d['P'].astype(np.float64); PTA = d['PART']; TXA = d['TEX']
q = np.round(PA / 1e-4).astype(np.int64)                                    # weld at 0.1 mm
vk = {}; tv = np.empty((len(PA), 3), np.int64)
for i in range(len(PA)):
    for j in range(3):
        key = (int(PTA[i]), q[i, j, 0], q[i, j, 1], q[i, j, 2]); tv[i, j] = vk.setdefault(key, len(vk))
fn = np.cross(PA[:, 1] - PA[:, 0], PA[:, 2] - PA[:, 0]); fl = np.linalg.norm(fn, axis=1); ok_ = fl > 1e-14; fn[ok_] /= fl[ok_, None]
cen = PA.mean(1); EM = {}
for i in range(len(PA)):
    if not ok_[i]: continue
    for a_, b_ in ((0, 1), (1, 2), (2, 0)):
        e = (min(tv[i, a_], tv[i, b_]), max(tv[i, a_], tv[i, b_])); EM.setdefault(e, []).append((i, a_, b_))
SEG = []; SPT = []
for e, L in EM.items():
    if not any(TXA[i] for i, _, _ in L): continue
    i, a_, b_ = L[0]
    if len(L) == 1: sharp = True
    elif len(L) == 2:
        k_ = L[1][0]; cosang = float(np.dot(fn[i], fn[k_])); convex = np.dot(cen[k_] - cen[i], fn[i]) < 1e-7
        sharp = convex and cosang < np.cos(np.radians(30))
    else: sharp = False
    if sharp: SEG.append((PA[i, a_], PA[i, b_])); SPT.append(int(PTA[i]))
pts = []; ppart = []
for (p0, p1), pp in zip(SEG, SPT):
    n_ = max(2, int(np.linalg.norm(p1 - p0) / 0.0005) + 1); tt_ = np.linspace(0, 1, n_)[:, None]
    pts.append(p0 + (p1 - p0) * tt_); ppart.append(np.full(n_, pp))
pts = np.concatenate(pts); ppart = np.concatenate(ppart); dedge = np.full(len(cov), 1.0)
for pp in np.unique(part):
    s_ = part == pp; e_ = ppart == pp
    if e_.any(): dedge[s_] = cKDTree(pts[e_]).query(X[s_], distance_upper_bound=0.01)[0]
dedge = np.where(np.isfinite(dedge), dedge, 1.0)
ew = sstep((0.0025 - dedge) / 0.002) * sstep(0.35 + 1.0 * n2)
rep['sharp_edges'] = len(SEG); rep['edge_band_texels'] = int((dedge < 0.0025).sum())
CHIP = np.array([0.70, 0.71, 0.72])
mp = np.isin(cls, ['paint', 'paint_dark'])
col[mp] = col[mp] * (1 - 0.45 * ew[mp, None]) + CHIP * 0.45 * ew[mp, None]; metal[mp] = np.maximum(metal[mp], 0.55 * ew[mp]); rough[mp] -= 0.08 * ew[mp]
rep['chip_mean_paint'] = float(ew[mp].mean()) if mp.any() else 0
# blade-antenna leading-edge erosion (forward-facing = -Y)
blade = np.char.startswith(pn, 'ANT_') & (cls == 'paint')
er = sstep((-NN[:, 1] - 0.45) / 0.4) * (0.55 + 0.45 * sstep(0.5 + n2)) * blade
col = col * (1 - 0.30 * er[:, None]) + np.array([0.76, 0.77, 0.78]) * 0.30 * er[:, None]; rough += 0.10 * er
rep['erosion_mean_ant'] = float(er[blade].mean()) if blade.any() else 0
# heated pitot tubes: tint by distance from the tip (most forward point of the steel tube of each probe)
mh = np.char.startswith(pn, 'PROBE_Pitot') & (mn == 'M_SteelBrushed')
for pk in sorted(set(part[mh])):
    s = mh & (part == pk); y = X[s, 1]; y0 = y.min(); L = max(np.percentile(y, 99) - y0, 1e-3)
    tt = np.clip((y - y0) / L, 0, 1)                                    # 0 = tip, 1 = aft end of the tube
    # r2c: only the heated head (front 40 % of the probe): blue-grey at the tip -> pale straw -> steel; the mast stays clean
    ramp = np.array([[0.55, 0.56, 0.62], [0.72, 0.64, 0.50], [0.74, 0.74, 0.76]])
    q = np.clip(tt * 5.0 + 0.2 * n2[s], 0, len(ramp) - 1.001); i0 = np.floor(q).astype(int); fr = (q - i0)[:, None]
    tint = ramp[i0] * (1 - fr) + ramp[i0 + 1] * fr; a = 0.35 * (1 - sstep((tt - 0.25) / 0.2))[:, None]
    col[s] = col[s] * (1 - a) + tint * a; rough[s] += 0.06 * a[:, 0]
rep['pitot_texels'] = int(mh.sum())
# belly film (oil / exhaust), streaked along the flow
belly = sstep((1.7 - X[:, 2]) / 0.45) * (cls != 'lens') * (cls != 'radar')
bf = belly * sstep(0.45 + 0.8 * nstreak) * 0.6
# grime from AO (+ belly film)
g = sstep((0.95 - ao) / 0.32) * (0.65 + 0.35 * sstep(0.5 + n1))
k = np.array([GRIME_K.get(c, 0.5) for c in cls]); g = np.clip(g * k + 0.35 * bf, 0, 1)
col = np.clip(col, 0, 1); rough = np.clip(rough, 0.04, 1); metal = np.clip(metal, 0, 1)
rep['grime_mean'] = float(g.mean()); rep['belly_texels'] = int((belly > 0.1).sum())
def img(vals, ch):
    A = np.zeros((N * N, ch) if ch > 1 else N * N, np.float32); A[cov] = vals; return A.reshape((N, N, ch) if ch > 1 else (N, N))
COV = np.zeros(N * N, bool); COV[cov] = True; COV = COV.reshape(N, N)
dist, (iy, ix) = ndimage.distance_transform_edt(~COV, return_indices=True); far = dist > 12
def dil(A): B = A[iy, ix]; B[far] = 0; return B
BC = dil(img(col, 3)); RO = dil(img(rough, 1)); ME = dil(img(metal, 1)); G = dil(img(g, 1))
mult = 1 - G[..., None] * (np.array([70, 66, 60]) / 255.0)
Image.fromarray(np.round(BC * 255).astype(np.uint8)).save(OUTD + '/%s_base_color_srgb.png' % S)
Image.fromarray(np.round(RO * 255).astype(np.uint8)).save(OUTD + '/%s_base_roughness.png' % S)
Image.fromarray(np.round(ME * 255).astype(np.uint8)).save(OUTD + '/%s_base_metallic.png' % S)
Image.fromarray(np.round(np.clip(mult, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_mult_srgb.png' % S)
Image.fromarray(np.round(np.clip(G * 0.18, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_rough_add.png' % S)
np.save(OUTD + '/%s_cov.npy' % S, COV)
json.dump(rep, open(OUTD + '/%s_paint_info.json' % S, 'w'), indent=1); print(rep)
