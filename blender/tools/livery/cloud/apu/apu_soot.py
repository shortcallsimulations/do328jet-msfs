# APU exhaust soot on the FUSELAGE set (2026-11-13; Painter candidate list from the author: "tires, other gear objects, fan blades, APU exhaust").
# The APU exhaust (FUS_APUExhaust) is a vertical elliptical duct opening UP on top of the tail cone (centre BL 0 / STA 22.00, semi-axes
# 0.073 x 0.128 m, lip WL ~3.30; soot plate M_Soot at the bottom). Overlay on the DEPLOYED maps (default + Memphis ALBD, COMP), nothing else:
#   skin  : soot ring round the lip (~3.5 cm) + a plume streaked aft over the top of the cone to the tip (STA 22.41), wider aft, x streak noise
#   duct  : r2 - inner wall dark with depth, outer wall light soot + dark lip, straw / bronze heat tint up top, less metallic where sooted;
#           duct base colour = the default ALBD in every livery (the Memphis bake had put pink on the aft lip)
#   ALBD  : linear blend toward soot (sRGB 0.09 / 0.085 / 0.08) at 0.9 x a;  COMP: G (roughness) + 0.22 x a, B (metal) x (1 - 0.6 a) in the duct
# Texel positions / normals from the v1.57b FUSELAGE raster (r4b, = fus_tex_v157.npz, the deployed v1.57 UV layout); padding texels round the
# changed islands follow their nearest covered texel (crop only).
#   python3 apu_soot.py <def ALBD> <mem ALBD> <COMP> <fus_tex_v157.npz> <raster prefix> <out dir>
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
A_DEF, A_MEM, COMP, NPZ, PRE, OUT = sys.argv[1:7]; N = 8192; os.makedirs(OUT, exist_ok=True)
d = np.load(NPZ); P = d['P']; PART = d['PART']; MAT = d['MAT']; names = [str(x) for x in d['names']]; mats = [str(x) for x in d['mats']]
TT = np.fromfile(PRE + '_tris.f32', np.float32).reshape(-1, 3, 8)
a = np.ascontiguousarray(TT[:, :, 2:5].reshape(len(TT), 9)).view(np.void(36)).ravel(); b = np.ascontiguousarray(P.astype(np.float32).reshape(len(P), 9)).view(np.void(36)).ravel()
sb = np.argsort(b); pos = np.clip(np.searchsorted(b[sb], a), 0, len(b) - 1); m = sb[pos]; assert (b[m] == a).all(), 'raster / dump mismatch'
tid = np.fromfile(PRE + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]
Pm = np.memmap(PRE + '_pos.f32', np.float32, 'r').reshape(-1, 3); Nm = np.memmap(PRE + '_nrm.f32', np.float32, 'r').reshape(-1, 3)
sta = np.asarray(Pm[cov, 1]); cand = cov[sta > 21.3]
di = m[tid[cand]]; pn = np.array(names)[PART[di]]; mn = np.array(mats)[MAT[di]]
X = np.asarray(Pm[cand], np.float64)
# r4b raster has no normals (raster_r4 writes position only): face normal of the texel's triangle, oriented away from the cone axis
Q = P[di].astype(np.float64); NN = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-12)[:, None]
radial = np.stack([X[:, 0], np.zeros(len(X)), X[:, 2] - 3.16], 1); NN *= np.where((NN * radial).sum(1) < 0, -1.0, 1.0)[:, None]
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
rng = np.random.default_rng(7); PERM = rng.integers(0, 2**31 - 1, 4096)
def hash3(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); return (PERM[np.abs(h) % 4096] % 100000) / 50000.0 - 1.0
def vnoise(Y):
    i = np.floor(Y).astype(np.int64); f = Y - i; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
CX, CS, AX, AS = 0.0, 22.0, 0.073, 0.128
x, s, z = X[:, 0], X[:, 1], X[:, 2]
rho = np.sqrt(((x - CX) / AX) ** 2 + ((s - CS) / AS) ** 2); dist = np.maximum(rho - 1, 0) * 0.095
skin = (pn == 'FUS_Fuselage'); duct = (pn == 'FUS_APUExhaust') & (mn == 'M_ExhaustSteel')
top = sstep((NN[:, 2] + 0.15) / 0.5) * (z > 3.0)
ring = np.exp(-dist / 0.035)
w = 0.075 + 0.35 * np.clip(s - 21.95, 0, None)
plume = np.exp(-(x / w) ** 2) * sstep((s - 21.95) / 0.10) * (1 - 0.35 * sstep((s - 22.13) / 0.28))
streak = 0.45 + 0.55 * np.clip(0.5 + 0.7 * vnoise(np.stack([x * 90, s * 3, z * 90], 1)), 0, 1) * (0.8 + 0.2 * vnoise(np.stack([x * 300, s * 40, z * 300], 1) + 5.0))
a_sk = np.clip(1.0 * ring + 0.85 * plume * streak, 0, 1) * top * skin
t = np.clip((3.32 - z) / 0.24, 0, 1)
# r2: inner wall (face normal towards the duct axis) much darker than the outer wall; outer wall: soot on the lip + heat tint up top
Q0 = P[di].astype(np.float64); FN = np.cross(Q0[:, 1] - Q0[:, 0], Q0[:, 2] - Q0[:, 0])
rad_d = np.stack([(x - CX) / AX ** 2, (s - CS) / AS ** 2], 1); inner = (FN[:, 0] * rad_d[:, 0] + FN[:, 1] * rad_d[:, 1]) < 0
dn = vnoise(np.stack([x * 120, s * 120, z * 120], 1))
lip = np.exp(-np.clip(3.32 - z, 0, None) / 0.012)
a_du = np.where(inner, 0.55 + 0.42 * t, 0.12 + 0.5 * lip + 0.15 * t) * (0.85 + 0.15 * dn) * duct
heat = np.where(inner, 0.15, 0.35) * np.exp(-np.clip(3.32 - z, 0, None) / 0.02) * duct
A = np.clip(a_sk + a_du, 0, 1)
ch = (A > 1.0 / 255) | (heat > 1.0 / 255)
idx = cand[ch]; A = A[ch]; H = heat[ch]; DU = duct[ch]
iy, ix = idx // N, idx % N
del Pm, Nm, X, NN
# padding: per 256 px tile that holds changed texels (+24 px margin): padding texels (not covered, <= 16 px out) take the change of their
# nearest covered texel (memory: 7 GB box - no full-sheet EDT)
def s2l(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
SOOT = s2l(np.array([0.09, 0.085, 0.08])); HEAT = s2l(np.array([0.62, 0.50, 0.32]))
TID = tid.reshape(N, N); TS = 256; MG = 24
tiles = sorted(set(zip((iy // TS).tolist(), (ix // TS).tolist())))
R = {'changed_texels_covered': int(len(idx)), 'tiles': len(tiles), 'a_max': float(A.max()), 'a_mean': float(A.mean()),
     'skin_texels': int((ch & skin).sum()), 'duct_texels': int(DU.sum())}
FULL_A = {}; 
for ty, tx in tiles:
    y0, y1, x0, x1 = max(ty * TS - MG, 0), min((ty + 1) * TS + MG, N), max(tx * TS - MG, 0), min((tx + 1) * TS + MG, N)
    sel = (iy >= y0) & (iy < y1) & (ix >= x0) & (ix < x1)
    covc = TID[y0:y1, x0:x1] >= 0
    Ac = np.zeros(covc.shape); Hc = np.zeros(covc.shape); Dc = np.zeros(covc.shape, bool)
    Ac[iy[sel] - y0, ix[sel] - x0] = A[sel]; Hc[iy[sel] - y0, ix[sel] - x0] = H[sel]; Dc[iy[sel] - y0, ix[sel] - x0] = DU[sel]
    dd, (ny, nx) = ndimage.distance_transform_edt(~covc, return_indices=True)
    pad = ~covc & (dd <= 16)
    Ac[pad] = Ac[ny[pad], nx[pad]]; Hc[pad] = Hc[ny[pad], nx[pad]]; Dc[pad] = Dc[ny[pad], nx[pad]]
    # write back only the tile's own (non-margin) area so neighbouring tiles do not fight
    cy0, cx0 = ty * TS - y0, tx * TS - x0
    FULL_A[(ty, tx)] = (ty * TS, tx * TS, Ac[cy0:cy0 + TS, cx0:cx0 + TS], Hc[cy0:cy0 + TS, cx0:cx0 + TS], Dc[cy0:cy0 + TS, cx0:cx0 + TS])
# tiles next to a changed tile can hold padding of its texels: add the 8 neighbours (padding only)
extra = set()
for ty, tx in tiles:
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            k = (ty + dy, tx + dx)
            if k not in FULL_A and 0 <= k[0] < N // TS and 0 <= k[1] < N // TS: extra.add(k)
for ty, tx in extra:
    y0, y1, x0, x1 = max(ty * TS - MG, 0), min((ty + 1) * TS + MG, N), max(tx * TS - MG, 0), min((tx + 1) * TS + MG, N)
    sel = (iy >= y0) & (iy < y1) & (ix >= x0) & (ix < x1)
    if not sel.any(): continue
    covc = TID[y0:y1, x0:x1] >= 0
    Ac = np.zeros(covc.shape); Hc = np.zeros(covc.shape); Dc = np.zeros(covc.shape, bool)
    Ac[iy[sel] - y0, ix[sel] - x0] = A[sel]; Hc[iy[sel] - y0, ix[sel] - x0] = H[sel]; Dc[iy[sel] - y0, ix[sel] - x0] = DU[sel]
    dd, (ny, nx) = ndimage.distance_transform_edt(~covc, return_indices=True)
    pad = ~covc & (dd <= 16)
    Ac[pad] = Ac[ny[pad], nx[pad]]; Hc[pad] = Hc[ny[pad], nx[pad]]; Dc[pad] = Dc[ny[pad], nx[pad]]
    cy0, cx0 = ty * TS - y0, tx * TS - x0
    FULL_A[(ty, tx)] = (ty * TS, tx * TS, Ac[cy0:cy0 + TS, cx0:cx0 + TS], Hc[cy0:cy0 + TS, cx0:cx0 + TS], Dc[cy0:cy0 + TS, cx0:cx0 + TS])
R['tiles_with_padding'] = len(FULL_A)
BASE_DUCT = None   # r2: the duct takes the DEFAULT ALBD as its base in every livery (the Memphis bake had painted pink on its aft lip)
def apply_albd(src, dst):
    global BASE_DUCT
    im = np.array(Image.open(src)); nchg = 0; IM0 = im.copy()
    if BASE_DUCT is None: BASE_DUCT = {k: im[v[0]:v[0] + v[2].shape[0], v[1]:v[1] + v[2].shape[1], :3].copy() for k, v in FULL_A.items()}
    for (ty, tx), (Y0, X0, Ac, Hc, Dc) in FULL_A.items():
        mk = (Ac > 0) | (Hc > 0)
        if not mk.any(): continue
        blk = im[Y0:Y0 + Ac.shape[0], X0:X0 + Ac.shape[1]]
        sub0 = blk[..., :3]; sub0[Dc] = BASE_DUCT[(ty, tx)][Dc]
        L = s2l(blk[..., :3].astype(np.float64) / 255)
        L = L * (1 - Hc[..., None]) + HEAT * Hc[..., None]; L = L * (1 - 0.9 * Ac[..., None]) + SOOT * 0.9 * Ac[..., None]
        new = np.round(l2s(L) * 255).astype(np.uint8); old = IM0[Y0:Y0 + Ac.shape[0], X0:X0 + Ac.shape[1], :3]
        sub = blk[..., :3]; sub[mk] = new[mk]; nchg += int((np.abs(sub.astype(int) - old).max(-1) > 0).sum())
    Image.fromarray(im).save(dst); return {'channels': int(im.shape[2]), 'texels_changed': nchg}
R['def'] = apply_albd(A_DEF, os.path.join(OUT, 'DO328_FUS_ALBD_def.PNG'))
R['mem'] = apply_albd(A_MEM, os.path.join(OUT, 'DO328_FUS_ALBD_mem.PNG'))
im = np.array(Image.open(COMP)); nchg = 0; F = N // im.shape[0]   # the FUS COMP is 4096 (ALBD / NORM 8192): box-average the soot field
for (ty, tx), (Y0, X0, Ac, Hc, Dc) in FULL_A.items():
    if F > 1:
        h_, w_ = Ac.shape[0] // F, Ac.shape[1] // F
        Ac = Ac[:h_ * F, :w_ * F].reshape(h_, F, w_, F).mean((1, 3)); Dc = Dc[:h_ * F, :w_ * F].reshape(h_, F, w_, F).any((1, 3)); Y0 //= F; X0 //= F
    mk = (Ac > 0)
    if not mk.any(): continue
    blk = im[Y0:Y0 + Ac.shape[0], X0:X0 + Ac.shape[1]]; f = blk.astype(np.float64) / 255; old = blk.copy()
    g = np.clip(f[..., 1] + 0.22 * Ac, 0, 1); bm = np.clip(f[..., 2] * np.where(Dc, 1 - 0.6 * Ac, 1.0), 0, 1)
    blk[..., 1][mk] = np.round(g * 255).astype(np.uint8)[mk]; blk[..., 2][mk] = np.round(bm * 255).astype(np.uint8)[mk]
    nchg += int((np.abs(blk.astype(int) - old).max(-1) > 0).sum())
Image.fromarray(im).save(os.path.join(OUT, 'DO328_FUS_COMP.PNG')); R['comp'] = {'channels': int(im.shape[2]), 'texels_changed': nchg}
json.dump(R, open(os.path.join(OUT, 'apu_soot_report.json'), 'w'), indent=1); print(R)
