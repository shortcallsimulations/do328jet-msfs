# GEAR_BAYS / ENGINE base maps (4K) for the Painter projects (2026-11-13; the author: texture the gear, tires, whole engine incl. under the
# cowl and the exhaust). Same idea as tools/wtn/cloud/raster_wtn.py: every part keeps its Blender colour (or a designed PBR value for
# the real material), plus procedural wear from the Painter bakes and the 3D position of each texel:
#   grime   : recesses from the baked AO (occluder pass) x 3D noise, strength per material class (primer / core heavier, chrome light)
#   edges   : convex edges from the baked curvature -> worn paint (lighter, a little metal), polished fan-blade edges
#   dust    : GEAR_BAYS - road / brake dust on the lower gear (gear down), heavier on up-facing faces; brake dust on the wheel centres
#   tyres   : tread (faces parallel to the axle) scuffed lighter grey, sidewalls dark, rubber roughness
#   heat    : ENGINE exhaust (M_HotMetal) - straw -> bronze -> blue-grey heat tint along the cone, soot towards the exit
# r2 (2026-11-13): rubber albedo fixed - tyres / rubber / black hoses / carbon brakes were sRGB 0.05-0.11 (= linear 0.004-0.012,
#   darker than real rubber); now sRGB 0.15-0.21 (linear ~0.02-0.04), tread scuff 0.27
# Outputs (<out>/<SET>_*.png, 4096): base_color_srgb, base_roughness, base_metallic, grime_mult_srgb (multiply), grime_rough_add, cov.npy
#   python3 paint_gbe.py <SET> <dump.npz> <ao.png|-> <curv.png|-> <out_dir>
import sys, os, json, time, subprocess, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
S, NPZ, AOP, CVP, OUTD = sys.argv[1:6]; N = 4096; os.makedirs(OUTD, exist_ok=True)
d = np.load(NPZ); TEX = d['TEX']; P = d['P'][TEX].astype(np.float64); UV = d['UV'][TEX].astype(np.float64); PART = d['PART'][TEX]; MAT = d['MAT'][TEX]
names = [str(x) for x in d['names']]; mats = [str(x) for x in d['mats']]
def s2l(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
# ---- material table: (sRGB colour or None = Blender colour, roughness, metallic, class) -------------------------------------------------
BL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gbe_matprops.json')))   # Blender diffuse (linear) / rough / metal
M = {'M_GearPaint': (None, 0.42, 0.0, 'paint'), 'M_Chrome': ((0.93, 0.93, 0.94), 0.10, 1.0, 'chrome'), 'M_Alu': ((0.80, 0.81, 0.83), 0.38, 1.0, 'metal'),
     'M_Stainless': ((0.76, 0.77, 0.78), 0.30, 1.0, 'metal'), 'M_Bronze': ((0.80, 0.62, 0.40), 0.35, 1.0, 'metal'),
     'M_Tire': ((0.20, 0.20, 0.21), 0.86, 0.0, 'tire'), 'M_Wheel': (None, 0.45, 0.25, 'wheel'), 'M_HubCap': (None, 0.40, 0.0, 'paint'),
     'M_BrakeSteel': ((0.55, 0.55, 0.56), 0.55, 1.0, 'brake'), 'M_Carbon': ((0.17, 0.17, 0.18), 0.72, 0.0, 'dark'),
     'M_BayPrimer': (None, 0.62, 0.0, 'primer'), 'M_BayWhite': (None, 0.50, 0.0, 'primer'), 'M_BayBeige': (None, 0.55, 0.0, 'primer'),
     'M_BayGrey': (None, 0.55, 0.0, 'primer'), 'M_BayJamb': (None, 0.55, 0.0, 'primer'), 'M_SvcBeige': (None, 0.55, 0.0, 'primer'),
     'M_Rubber': ((0.16, 0.16, 0.16), 0.85, 0.0, 'rubber'), 'M_HoseBlack': ((0.15, 0.15, 0.15), 0.80, 0.0, 'rubber'),
     'M_Harness': (None, 0.70, 0.0, 'rubber'), 'M_Braid': ((0.62, 0.63, 0.64), 0.45, 1.0, 'metal'), 'M_HoseBraid': ((0.62, 0.63, 0.64), 0.45, 1.0, 'metal'),
     'M_Dark': (None, 0.55, 0.0, 'dark'), 'M_Inside': (None, 0.70, 0.0, 'dark'),
     # engine
     'M_FanBlade': (None, 0.32, 0.8, 'blade'), 'M_Spinner': (None, 0.38, 0.0, 'paint'), 'M_Ti': ((0.55, 0.56, 0.57), 0.35, 1.0, 'metal'),
     'M_Abradable': (None, 0.85, 0.0, 'primer'), 'M_DuctLiner': (None, 0.75, 0.0, 'primer'), 'M_HotMetal': ((0.50, 0.42, 0.33), 0.55, 0.85, 'hot'),
     'M_LipFast': ((0.80, 0.81, 0.83), 0.30, 1.0, 'metal'), 'M_Casting': ((0.70, 0.71, 0.72), 0.55, 1.0, 'core_metal'),
     'M_CaseOrange': (None, 0.55, 0.0, 'core'), 'M_CaseTeal': (None, 0.55, 0.0, 'core'), 'M_BlueSeal': (None, 0.50, 0.0, 'core'),
     'M_Exciter': (None, 0.45, 0.0, 'core'), 'M_Insulation': (None, 0.80, 0.0, 'core'), 'M_LinkGrey': (None, 0.50, 0.3, 'core'),
     'M_Primer': (None, 0.60, 0.0, 'primer')}
GRIME_K = {'paint': 0.55, 'chrome': 0.30, 'metal': 0.45, 'tire': 0.25, 'wheel': 0.55, 'brake': 0.6, 'dark': 0.25, 'primer': 0.85, 'rubber': 0.3,
           'blade': 0.25, 'hot': 0.5, 'core': 0.9, 'core_metal': 0.8, 'misc': 0.5}
TAB = np.zeros((len(mats), 5)); CLS = []
for i, m in enumerate(mats):
    c, r, mt, k = M.get(m, (None, BL.get(m, {}).get('rough', 0.45), BL.get(m, {}).get('met', 0.0), 'misc'))
    if c is None: c = tuple(l2s(BL[m]['dc'][:3])) if m in BL else (0.6, 0.6, 0.6)
    TAB[i] = (*c, r, mt); CLS.append(k)
CLS = np.array(CLS)
# ---- raster (C rasteriser: last triangle wins; texel centres) ----------------------------------------------------------------------
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
TT = np.zeros((len(P), 3, 8), np.float32); TT[:, :, 0] = UV[:, :, 0]; TT[:, :, 1] = 1.0 - UV[:, :, 1]; TT[:, :, 2:5] = P; TT[:, :, 5:8] = nrm[:, None, :]
pre = '/tmp/claude-0/gbe_%s' % S; TT.tofile(pre + '_tris.f32')
subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(len(TT)), pre], check=True)
tid = np.fromfile(pre + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]; t = tid[cov]
X = np.asarray(np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64)
NN = np.asarray(np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-9)[:, None]
m = MAT[t]; part = PART[t]; cls = CLS[m]; pn = np.array(names)[part]
rng = np.random.default_rng(11); PERM = rng.integers(0, 2**31 - 1, 4096)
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
n1 = vnoise(X, 0.35); n2 = vnoise(X + 7.1, 0.08); n3 = vnoise(X + 3.3, 0.9)
col = TAB[m, :3].copy(); rough = TAB[m, 3].copy(); metal = TAB[m, 4].copy()
col *= (1 + 0.03 * n3)[:, None]; rough += 0.04 * n1 + 0.02 * n2
ao = np.array(Image.open(AOP).convert('RGB'))[:, :, 0].reshape(-1)[cov] / 255.0 if AOP != '-' else np.ones(len(cov))
cv = np.array(Image.open(CVP).convert('L')).reshape(-1)[cov] / 255.0 if CVP != '-' else np.full(len(cov), 0.5)
rep = {'set': S, 'texels': int(len(cov))}
# edges (convex): worn paint / polished blades
ew = sstep((cv - 0.56) / 0.14) * (0.55 + 0.45 * n2)
mp = np.isin(cls, ['paint', 'wheel', 'primer'])
col[mp] = col[mp] * (1 - 0.35 * ew[mp, None]) + np.array([0.72, 0.73, 0.74]) * 0.35 * ew[mp, None]; metal[mp] = np.maximum(metal[mp], 0.6 * ew[mp]); rough[mp] -= 0.1 * ew[mp]
mb = cls == 'blade'; col[mb] += 0.18 * ew[mb, None]; rough[mb] -= 0.1 * ew[mb]
# tyres: tread (normal perpendicular to the axle = X) vs sidewall
mt_ = cls == 'tire'
if mt_.any():
    tread = sstep((0.55 - np.abs(NN[:, 0])) / 0.25)
    tc = np.array([0.27, 0.27, 0.28]) * (1 + 0.15 * n2)[:, None]
    col[mt_] = col[mt_] * (1 - tread[mt_, None]) + tc[mt_] * tread[mt_, None]; rough[mt_] += 0.06 * tread[mt_]
# GEAR_BAYS: dust on the lower gear (gear down), brake dust round the wheel centres
DUST = np.array([0.43, 0.39, 0.34])
if S == 'GEAR_BAYS':
    gear = ~np.char.startswith(pn, 'BAY_') & ~np.char.find(pn, 'Bay').__ge__(0) & ~np.char.find(pn, 'WellLiner').__ge__(0)
    up = np.clip(NN[:, 2], 0, 1)
    dd = sstep((1.25 - X[:, 2]) / 0.9) * (0.35 + 0.65 * up) * (0.6 + 0.4 * n1) * gear * (cls != 'tire')
    col = col * (1 - 0.30 * dd[:, None]) + DUST * 0.30 * dd[:, None]; rough += 0.2 * dd
    BRK = np.array([0.30, 0.26, 0.22])
    for wn in sorted({n for n in names if 'Wheel' in n or 'Brakes' in n}):
        k = names.index(wn); mk = part == k
        if not mk.any(): continue
        Pw = P[PART == k].reshape(-1, 3); c0 = 0.5 * (Pw.min(0) + Pw.max(0))
        rr = np.hypot(X[mk, 1] - c0[1], X[mk, 2] - c0[2]); rmax = 0.5 * max(np.ptp(Pw[:, 1]), np.ptp(Pw[:, 2]))
        b = sstep((0.85 - rr / max(rmax, 1e-3)) / 0.5) * (0.55 + 0.45 * n2[mk])
        col[mk] = col[mk] * (1 - 0.45 * b[:, None]) + BRK * 0.45 * b[:, None]; rough[mk] += 0.15 * b
    rep['dust_mean'] = float(dd.mean())
# ENGINE: heat tint + soot along the exhaust (M_HotMetal), axis = STA
if S == 'ENGINE':
    mh = cls == 'hot'
    if mh.any():
        y = X[mh, 1]; y0, y1 = np.percentile(y, 2), np.percentile(y, 99.5); tt = np.clip((y - y0) / max(y1 - y0, 1e-3), 0, 1)
        ramp = np.array([[0.60, 0.50, 0.35], [0.50, 0.38, 0.27], [0.36, 0.34, 0.42], [0.22, 0.21, 0.22], [0.12, 0.11, 0.11]])
        q = tt * (len(ramp) - 1) + 0.25 * n1[mh]; q = np.clip(q, 0, len(ramp) - 1.001); i0 = np.floor(q).astype(int); fr = (q - i0)[:, None]
        col[mh] = ramp[i0] * (1 - fr) + ramp[i0 + 1] * fr; rough[mh] = 0.5 + 0.2 * tt + 0.05 * n2[mh]; metal[mh] = 0.85 - 0.4 * tt
        rep['exhaust_sta'] = [float(y0), float(y1)]
# grime from AO
g = sstep((0.95 - ao) / 0.30) * (0.65 + 0.35 * n1)
k = np.array([GRIME_K.get(c, 0.5) for c in cls]); g = np.clip(g * k, 0, 1)
col = np.clip(col, 0, 1); rough = np.clip(rough, 0.04, 1); metal = np.clip(metal, 0, 1)
rep['grime_mean'] = float(g.mean())
def img(vals, ch):
    A = np.zeros((N * N, ch) if ch > 1 else N * N, np.float32); A[cov] = vals; return A.reshape((N, N, ch) if ch > 1 else (N, N))
COV = np.zeros(N * N, bool); COV[cov] = True; COV = COV.reshape(N, N)
dist, (iy, ix) = ndimage.distance_transform_edt(~COV, return_indices=True); far = dist > 12
def dil(A): B = A[iy, ix]; B[far] = 0; return B
BC = dil(img(col, 3)); RO = dil(img(rough, 1)); ME = dil(img(metal, 1)); G = dil(img(g, 1))
mult = 1 - G[..., None] * (np.array([70, 66, 60]) / 255.0)          # oily / sooty grime multiply (stored sRGB)
Image.fromarray(np.round(BC * 255).astype(np.uint8)).save(OUTD + '/%s_base_color_srgb.png' % S)
Image.fromarray(np.round(RO * 255).astype(np.uint8)).save(OUTD + '/%s_base_roughness.png' % S)
Image.fromarray(np.round(ME * 255).astype(np.uint8)).save(OUTD + '/%s_base_metallic.png' % S)
Image.fromarray(np.round(np.clip(mult, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_mult_srgb.png' % S)
Image.fromarray(np.round(np.clip(G * 0.18, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_rough_add.png' % S)
np.save(OUTD + '/%s_cov.npy' % S, COV)
json.dump(rep, open(OUTD + '/%s_paint_info.json' % S, 'w'), indent=1); print(rep)
