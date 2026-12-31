# WINGS / TAIL / NACELLES base maps + grime mask (4K, UV_TEX v1.08), as fus_tex/raster_base2.py for the fuselage:
#   paint (M_Blockout / M_Control / M_NacPaint) white sRGB (0.91, 0.91, 0.90), roughness 0.30 + 0.04 n(0.9 m) + 0.02 n(0.25 m), tone +-1.2 %;
#   other materials keep their Blender colour / roughness / metallic (wtn_matprops_189b.json, 'dc' linear -> sRGB).
#   grime mask: recesses from the baked AO (ORM R of a Painter export; 0 above 0.95, 1 at 0.65) x 3D noise, plus
#     WINGS: faint film on the lower surfaces (0.10); NACELLES: soot round / behind the exhaust (afterbody + pylon underside, 0.6, sigma 0.25 m);
#     TAIL: none extra.  Inside / hidden faces get no grime.
#   usage: python3 raster_wtn.py <SET> <wtn_geo.npz> <wtn_uv.npz> <matprops.json> <orm_png or -> <out_dir>
import sys, json, time, numpy as np
sys.path.insert(0, '/home/claude/do328/wtn')
from wtn_lib import Geo
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S, GEO, UVZ, MATS, ORM, OUTD = sys.argv[1:7]; N = 4096
g = Geo(GEO); UV = np.load(UVZ)['UV'].astype(np.float64); MP = json.load(open(MATS))
objs = [i for i, m in enumerate(g.meta) if m['set'] == S]; P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
sel = np.isin(g.TP, P); TL = g.TL[sel]; TP = g.TP[sel]
PAINT = {'M_Blockout', 'M_Control', 'M_NacPaint'}
WHITE_SRGB = np.array((0.91, 0.91, 0.90)); WHITE_ROUGH = 0.30
def lin2srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
mats = g.mats; TAB = np.zeros((len(mats), 5)); PI = np.zeros(len(mats), bool)
for i, m in enumerate(mats):
    if m in PAINT or m not in MP: TAB[i] = (*WHITE_SRGB, WHITE_ROUGH, 0.0); PI[i] = m in PAINT
    else: TAB[i, :3] = lin2srgb(MP[m]['dc'][:3]); TAB[i, 3] = MP[m]['rough']; TAB[i, 4] = MP[m]['met']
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
# per-triangle extras: hidden (texel density << template) -> no grime; normal for the lower-surface film
X3 = g.V[g.LV[TL]]; U2 = UV[TL]
a3 = 0.5 * np.linalg.norm(np.cross(X3[:, 1] - X3[:, 0], X3[:, 2] - X3[:, 0]), axis=1)
f1 = (U2[:, 1] - U2[:, 0]) * N; f2 = (U2[:, 2] - U2[:, 0]) * N; a2 = 0.5 * np.abs(f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0])
dens = np.sqrt(a2 / np.maximum(a3, 1e-12)); dmax = np.percentile(dens[a3 > 1e-4], 90); HID = dens < 0.3 * dmax
NZ_T = g.PN[TP, 2]
# exhaust axis points (NACELLES): centre of the afterbody's aft rim per side
EXH = []
if S == 'NACELLES':
    for side in ('L', 'R'):
        p_ = g.polys('NAC_Afterbody_' + side); v_ = g.V[np.unique(g.LV[np.isin(g.LP, p_)])]; ymax = v_[:, 1].max(); rim = v_[v_[:, 1] > ymax - 0.03]
        EXH.append(rim.mean(0))
BC = np.zeros((N, N, 3), np.uint8); RO = np.zeros((N, N), np.uint8); ME = np.zeros((N, N), np.uint8)
G3 = np.zeros((N, N), np.float32); NZ = np.zeros((N, N), np.float32); COV = np.zeros((N, N), bool); HM = np.zeros((N, N), bool)
MAT_T = g.PM[TP]
def raster(idx):
    T = UV[TL[idx]]; Q = X3[idx]; MM = MAT_T[idx]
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
        tt = tri[ins]; Qs = Q[s][tt]; yy = iy[ins]; xx = ix[ins]; m = MM[s][tt]; ti = idx[s][tt]
        X = Qs[:, 0] * w0[ins, None] + Qs[:, 1] * w1[ins, None] + Qs[:, 2] * w2[ins, None]
        n1 = vnoise(X, 0.9); n2 = vnoise(X + 17.3, 0.25); paint = PI[m]
        col = TAB[m, :3].copy(); col[paint] *= (1 + 0.012 * n1[paint])[:, None]
        ro = TAB[m, 3].copy(); ro[paint] += 0.04 * n1[paint] + 0.02 * n2[paint]
        BC[yy, xx] = np.round(np.clip(col, 0, 1) * 255).astype(np.uint8); RO[yy, xx] = np.round(np.clip(ro, 0, 1) * 255).astype(np.uint8)
        ME[yy, xx] = np.round(TAB[m, 4] * 255).astype(np.uint8)
        extra = np.zeros(len(X))
        if S == 'WINGS': extra = np.where(NZ_T[ti] < -0.3, 0.10 * (0.5 + 0.5 * vnoise(X + 5.1, 0.6)), 0.0)
        if S == 'NACELLES':
            for E in EXH:
                d_ = np.linalg.norm((X - E) * np.array([1.0, 0.35, 1.0]), axis=1)          # elongated aft-wards
                extra = np.maximum(extra, 0.6 * np.exp(-0.5 * (d_ / 0.25) ** 2) * (X[:, 1] > E[1] - 0.6))
        G3[yy, xx] = extra; NZ[yy, xx] = 0.65 + 0.35 * vnoise(X + 9.7, 0.35); COV[yy, xx] = True; HM[yy, xx] = HID[ti]
t0 = time.time(); raster(np.arange(len(TL))); print('raster %.1f s' % (time.time() - t0))
if ORM != '-':
    ao = np.array(Image.open(ORM))[:, :, 0].astype(np.float32) / 255.0
    g_ao = np.clip((0.95 - ao) / 0.30, 0, 1); g_ao = g_ao * g_ao * (3 - 2 * g_ao)
else: g_ao = np.zeros((N, N), np.float32)
G = np.clip(np.maximum(g_ao * NZ, G3), 0, 1); G[~COV] = 0; G[HM] = 0
from scipy.ndimage import distance_transform_edt
dist, (diy, dix) = distance_transform_edt(~COV, return_indices=True); far = dist > 16; del dist
BC = BC[diy, dix]; RO = RO[diy, dix]; ME = ME[diy, dix]; G = G[diy, dix]; G[far] = 0; del diy, dix
Image.fromarray(BC).save(OUTD + '/%s_base_color_srgb.png' % S); Image.fromarray(RO).save(OUTD + '/%s_base_roughness.png' % S)
Image.fromarray(ME).save(OUTD + '/%s_base_metallic.png' % S); Image.fromarray(np.round(G * 255).astype(np.uint8)).save(OUTD + '/%s_grime_mask.png' % S)
# grime layer bitmaps (as the fuselage): colour multiply (sRGB) and roughness add
gm = np.round(G * 255).astype(np.uint8)
# same mapping as the approved fuselage grime (base_r2): stored sRGB multiply 1 - g * (48, 50, 53) / 255, roughness add g * 35 / 255
mult = 1 - G[..., None] * (np.array([48, 50, 53]) / 255.0)
Image.fromarray(np.round(np.clip(mult, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_mult_srgb.png' % S)
Image.fromarray(np.round(np.clip(G * 35 / 255.0, 0, 1) * 255).astype(np.uint8)).save(OUTD + '/%s_grime_rough_add.png' % S)
json.dump({'set': S, 'paint': sorted(PAINT), 'paint_rough': [WHITE_ROUGH, 0.04, 0.02], 'tone': 0.012, 'ao_from': ORM, 'exhaust': [list(map(float, e)) for e in EXH],
           'grime_mean': float(G.mean()), 'hidden_px': int(HM.sum())}, open(OUTD + '/%s_base_info.json' % S, 'w'), indent=1)
print('done %.1f s' % (time.time() - t0))
