# FUSELAGE base maps r2 + grime mask (2026-10-23).  r1 (raster_base.py) + light wear:
#   paint roughness 0.30 + 3D value noise (0.04 at ~0.9 m, 0.02 at ~0.25 m), paint tone +-1.2 % (same noise) - world-space noise, so no
#   UV seams; other materials as r1.
#   grime mask (8-bit, for a Painter fill layer mask): recesses from the baked AO (ORM R of a Painter export: 0 above AO 0.95, 1 at 0.65)
#   broken up by 3D noise, a faint belly film (underside, z below the cabin floor line), APU exhaust soot round the outlet.
import sys, json, time, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
NPZ, MATS, ORM, OUTD = sys.argv[1:5]; N = 8192
d = np.load(NPZ); P = d['P']; UV = d['UV']; PART = d['PART']; MAT = d['MAT']; names = list(d['names']); mats = [str(m) for m in d['mats']]
MP = json.load(open(MATS))
PAINT = {'M_Blockout', 'M_Door', 'M_PanelBake', 'M_FastenerBake'}; PI = np.array([m in PAINT for m in mats])
WHITE_SRGB = np.array((0.91, 0.91, 0.90)); WHITE_ROUGH = 0.30
def lin2srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
TAB = np.zeros((len(mats), 5))
for i, m in enumerate(mats):
    if m in PAINT or m not in MP: TAB[i] = (*WHITE_SRGB, WHITE_ROUGH, 0.0)
    else: TAB[i, :3] = lin2srgb(MP[m]['dc'][:3]); TAB[i, 3] = MP[m]['rough']; TAB[i, 4] = MP[m]['met']
# ---- 3D value noise
rng = np.random.default_rng(7); PERM = rng.integers(0, 2**31 - 1, 4096)
def hash3(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); return (PERM[np.abs(h) % 4096] % 100000) / 50000.0 - 1.0
def vnoise(X, scale):
    Y = X / scale; i = np.floor(Y).astype(np.int64); f = Y - i; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
APU = np.array([0.0, 22.13, 3.19])
BC = np.zeros((N, N, 3), np.uint8); RO = np.zeros((N, N), np.uint8); ME = np.zeros((N, N), np.uint8)
G3 = np.zeros((N, N), np.float32); NZ = np.zeros((N, N), np.float32); COV = np.zeros((N, N), bool)
def raster(idx):
    T = UV[idx].astype(np.float64); Q = P[idx].astype(np.float64); MM = MAT[idx]
    tx = T[:, :, 0] * N - 0.5; ty = (1.0 - T[:, :, 1]) * N - 0.5
    x0 = np.clip(np.floor(tx.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.ceil(tx.max(1)), 0, N - 1).astype(np.int64)
    y0 = np.clip(np.floor(ty.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.ceil(ty.max(1)), 0, N - 1).astype(np.int64)
    nx = x1 - x0 + 1; ny = y1 - y0 + 1; cnt = nx * ny
    order = np.argsort(cnt); start = 0; LIM = 4_000_000
    while start < len(order):
        c = np.cumsum(cnt[order[start:]]); end = start + max(1, int(np.searchsorted(c, LIM)))
        s = order[start:end]; start = end
        cs = cnt[s]; tri = np.repeat(np.arange(len(s)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        ix = x0[s][tri] + off % nx[s][tri]; iy = y0[s][tri] + off // nx[s][tri]
        ax, ay = tx[s, 0][tri], ty[s, 0][tri]; bx, by = tx[s, 1][tri], ty[s, 1][tri]; cx, cy = tx[s, 2][tri], ty[s, 2][tri]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        e = -1e-4; ins = (w0 >= e) & (w1 >= e) & (w2 >= e)
        if not ins.any(): continue
        tt = tri[ins]; Qs = Q[s][tt]; yy = iy[ins]; xx = ix[ins]; m = MM[s][tt]
        X = Qs[:, 0] * w0[ins, None] + Qs[:, 1] * w1[ins, None] + Qs[:, 2] * w2[ins, None]
        n1 = vnoise(X, 0.9); n2 = vnoise(X + 17.3, 0.25); paint = PI[m]
        col = TAB[m, :3].copy(); col[paint] *= (1 + 0.012 * n1[paint])[:, None]
        ro = TAB[m, 3].copy(); ro[paint] += 0.04 * n1[paint] + 0.02 * n2[paint]
        BC[yy, xx] = np.round(np.clip(col, 0, 1) * 255).astype(np.uint8); RO[yy, xx] = np.round(np.clip(ro, 0, 1) * 255).astype(np.uint8)
        ME[yy, xx] = np.round(TAB[m, 4] * 255).astype(np.uint8)
        belly = np.clip((1.75 - X[:, 2]) / 0.35, 0, 1) * 0.18 * (0.5 + 0.5 * vnoise(X + 5.1, 0.6))
        soot = 0.75 * np.exp(-0.5 * (np.linalg.norm(X - APU, axis=1) / 0.22) ** 2)
        G3[yy, xx] = np.maximum(belly, soot); NZ[yy, xx] = 0.65 + 0.35 * vnoise(X + 9.7, 0.35); COV[yy, xx] = True
t0 = time.time(); SK = names.index('FUS_Fuselage')
raster(np.where(PART == SK)[0]); raster(np.where(PART != SK)[0]); print('raster %.1f s' % (time.time() - t0))
ao = np.array(Image.open(ORM))[:, :, 0].astype(np.float32) / 255.0
g_ao = np.clip((0.95 - ao) / 0.30, 0, 1); g_ao = g_ao * g_ao * (3 - 2 * g_ao)
G = np.clip(np.maximum(g_ao * NZ, G3), 0, 1); G[~COV] = 0
from scipy.ndimage import distance_transform_edt
dist, (diy, dix) = distance_transform_edt(~COV, return_indices=True); far = dist > 16; del dist
BC = BC[diy, dix]; RO = RO[diy, dix]; ME = ME[diy, dix]; G = G[diy, dix]; G[far] = 0; del diy, dix
Image.fromarray(BC).save(OUTD + '/FUSELAGE_base_color_srgb.png'); Image.fromarray(RO).save(OUTD + '/FUSELAGE_base_roughness.png')
Image.fromarray(ME).save(OUTD + '/FUSELAGE_base_metallic.png'); Image.fromarray(np.round(G * 255).astype(np.uint8)).save(OUTD + '/FUSELAGE_grime_mask.png')
Image.fromarray(np.round(G * 255).astype(np.uint8)).resize((2048, 2048), Image.BOX).save(OUTD + '/_grime_2k.png')
json.dump({'paint_rough': [WHITE_ROUGH, 0.04, 0.02], 'tone': 0.012, 'grime': {'ao_from': ORM, 'ao_full_at': 0.65, 'ao_zero_above': 0.95, 'belly': 0.18,
           'apu_soot': [APU.tolist(), 0.22, 0.75]}, 'grime_mean': float(G.mean())}, open(OUTD + '/base2_info.json', 'w'), indent=1)
print('done %.1f s' % (time.time() - t0))
