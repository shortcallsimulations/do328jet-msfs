# GEAR_DOORS base maps (2K) for GEAR_DOORS_r1.spp (2026-11-13; Painter list item "gear-door inner faces").  From det/paint_det.py r2:
# each inside face keeps its Blender colour or the GEAR_BAYS design value of the same material (gbe/cloud/paint_gbe.py r2), so the door
# insides match the wells they close over:
#   grime   : recesses from the baked AO (airframe + gear occluders, frame 0 = gear down / doors open) x 3D noise, per material class
#   edges   : convex sharp mesh edges (3D distance) -> paint chips on the gear-paint / bay-white parts (alu-grey, a little metal)
#   dust    : road / brake dust as GEAR_BAYS (lower = dustier, 0.30 strength), streaked, never on chrome
# Outputs (<out>/GEAR_DOORS_*.png, 2048): base_color_srgb, base_roughness, base_metallic, grime_mult_srgb (multiply), grime_rough_add, cov.npy
# r2 (2026-11-13, the author: "Keep them orange ... make them orange but super dirty. The grime looks great"): M_Rubber (the stop pads on the
#   MLG upper doors) keeps its Blender orange instead of the bay-rubber black, with heavy dirt: dark grime / scuff blotches (fine 3D
#   noise, more on the faces away from the pad edges), overall darkening and full AO grime (class 'pad').  Everything else = r1.
#   python3 paint_gdr.py <dump.npz> <ao.png> <out_dir>
import sys, os, json, subprocess, numpy as np
from PIL import Image
from scipy import ndimage
NPZ, AOP, OUTD = sys.argv[1:4]; S = 'GEAR_DOORS'; N = 2048; os.makedirs(OUTD, exist_ok=True)
d = np.load(NPZ); TEX = d['TEX']; P = d['P'][TEX].astype(np.float64); UV = d['UV'][TEX].astype(np.float64); PART = d['PART'][TEX]; MAT = d['MAT'][TEX]
names = [str(x) for x in d['names']]; mats = [str(x) for x in d['mats']]
def s2l(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
BL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gdr_matprops.json')))
# (sRGB colour or None = Blender colour, roughness, metallic, class)
M = {'M_BayWhite': (None, 0.50, 0.0, 'primer'), 'M_GearPaint': (None, 0.42, 0.0, 'paint'),          # = paint_gbe.py r2 (GEAR_BAYS)
     'M_Alu': ((0.80, 0.81, 0.83), 0.38, 1.0, 'metal'), 'M_Chrome': ((0.93, 0.93, 0.94), 0.10, 1.0, 'chrome'),
     'M_Brush': ((0.16, 0.16, 0.16), 0.85, 0.0, 'rubber'),                                           # brush seal strips (gbe rubber value)
     'M_Rubber': (None, 0.80, 0.0, 'pad'), 'M_ConnRed': (None, 0.45, 0.0, 'paint')}   # r2: stop pads stay orange (Blender colour)
GRIME_K = {'paint': 0.55, 'primer': 0.85, 'metal': 0.45, 'chrome': 0.25, 'rubber': 0.3, 'pad': 0.55, 'misc': 0.5}
TAB = np.zeros((len(mats), 5)); CLS = []
for i, m in enumerate(mats):
    c, r, mt, k = M.get(m, (None, BL.get(m, {}).get('rough', 0.45), BL.get(m, {}).get('met', 0.0), 'misc'))
    if c is None: c = tuple(l2s(BL[m]['dc'][:3])) if m in BL else (0.6, 0.6, 0.6)
    TAB[i] = (*c, r, mt); CLS.append(k)
CLS = np.array(CLS)
# ---- raster (C rasteriser: last triangle wins; texel centres) ----
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1.0 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
pre = '/tmp/claude-0/gdr_paint'; TT.tofile(pre + '_tris.f32')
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
n1 = vnoise(X, 0.25); n2 = vnoise(X + 7.1, 0.03); n3 = vnoise(X + 3.3, 0.6)
nstreak = vnoise(X * np.array([1.0, 0.12, 1.0]) + 1.7, 0.02)          # stretched along STA = flow streaks
col = TAB[m, :3].copy(); rough = TAB[m, 3].copy(); metal = TAB[m, 4].copy()
col *= (1 + 0.025 * n3)[:, None]; rough += 0.03 * n1 + 0.02 * n2
ao = np.array(Image.open(AOP).convert('L')).reshape(-1)[cov] / 255.0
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
mp = np.isin(cls, ['paint', 'primer'])
col[mp] = col[mp] * (1 - 0.45 * ew[mp, None]) + CHIP * 0.45 * ew[mp, None]; metal[mp] = np.maximum(metal[mp], 0.55 * ew[mp]); rough[mp] -= 0.08 * ew[mp]
rep['chip_mean_paint'] = float(ew[mp].mean()) if mp.any() else 0
# dust (as GEAR_BAYS: gear down, lower parts dustier), streaked
DUST = np.array([0.43, 0.39, 0.34])
dd = sstep((1.25 - X[:, 2]) / 0.9) * (0.6 + 0.4 * sstep(0.5 + n1)) * (0.7 + 0.3 * sstep(0.45 + 0.8 * nstreak)) * (cls != 'chrome')
col = col * (1 - 0.30 * dd[:, None]) + DUST * 0.30 * dd[:, None]; rough += 0.2 * dd
rep['dust_mean'] = float(dd.mean())
# r2: super-dirty orange stop pads - dark grime / scuff blotches (fine noise), heavier away from the pad edges, overall darkening
pm = cls == 'pad'
if pm.any():
    nf = vnoise(X[pm] + 5.9, 0.006); nm = vnoise(X[pm] + 2.2, 0.015)
    face = 0.55 + 0.45 * sstep(dedge[pm] / 0.004)                        # pad edges keep a little more orange
    dirt = np.clip((0.06 + 0.34 * sstep(0.5 + 1.6 * nm) + 0.18 * sstep(0.5 + 2.0 * nf)) * face, 0, 0.85)
    DIRT = np.array([0.11, 0.10, 0.09])
    col[pm] = (col[pm] * np.array([0.97, 0.90, 0.82])) * (1 - dirt[:, None]) + DIRT * dirt[:, None]; rough[pm] = 0.78 + 0.12 * dirt
    rep['pad_texels'] = int(pm.sum()); rep['pad_dirt_mean'] = float(dirt.mean())
# grime from AO
g = sstep((0.95 - ao) / 0.32) * (0.65 + 0.35 * sstep(0.5 + n1))
k = np.array([GRIME_K.get(c, 0.5) for c in cls]); g = np.clip(g * k, 0, 1)
col = np.clip(col, 0, 1); rough = np.clip(rough, 0.04, 1); metal = np.clip(metal, 0, 1)
rep['grime_mean'] = float(g.mean())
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
