# FUSELAGE base material maps (2026-10-23): base colour / roughness / metallic per original Blender material, rasterised in UV_TEX
# (fus_uvdump.npz of main e7cf6c8c: the 56 FUSELAGE parts as the Painter mesh, frame 0).  The skin / door paint materials become one
# plain white gloss paint; every other material keeps the colour, metallic and roughness it has in the sim today (Blender's viewport
# colour = the exporter's baseColorFactor, linear).  Draw order as the skin maps: FUS_Fuselage first, the other parts on top.
# Output: 8K PNGs - base colour sRGB 8-bit RGB, roughness / metallic 8-bit grey (linear values), material index map (16-bit) and a
# paint mask; 16 px gutter dilation (nearest texel).
import sys, json, time, numpy as np
from PIL import Image
NPZ, MATS, OUTD = sys.argv[1], sys.argv[2], sys.argv[3]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 8192
d = np.load(NPZ); P = d['P']; UV = d['UV']; PART = d['PART']; MAT = d['MAT']; names = list(d['names']); mats = [str(m) for m in d['mats']]
MP = json.load(open(MATS))
PAINT = {'M_Blockout', 'M_Door', 'M_PanelBake', 'M_FastenerBake'}
WHITE_SRGB = (0.91, 0.91, 0.90); WHITE_ROUGH = 0.30
def lin2srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
TAB = np.zeros((len(mats), 5), np.float64)            # srgb r g b, rough, metal
for i, m in enumerate(mats):
    if m in PAINT: TAB[i] = (*WHITE_SRGB, WHITE_ROUGH, 0.0); continue
    p = MP.get(m)
    if p is None: TAB[i] = (*WHITE_SRGB, WHITE_ROUGH, 0.0); print('no props for', m); continue
    TAB[i, :3] = lin2srgb(p['dc'][:3]); TAB[i, 3] = p['rough']; TAB[i, 4] = p['met']
BC = np.zeros((N, N, 3), np.uint8); RO = np.zeros((N, N), np.uint8); ME = np.zeros((N, N), np.uint8)
MI = np.zeros((N, N), np.uint16); COV = np.zeros((N, N), np.uint8)
TAB8 = np.round(TAB * 255).clip(0, 255).astype(np.uint8)
def raster(idx):
    T = UV[idx].astype(np.float64); MM = MAT[idx]
    tx = T[:, :, 0] * N - 0.5; ty = (1.0 - T[:, :, 1]) * N - 0.5
    x0 = np.clip(np.floor(tx.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.ceil(tx.max(1)), 0, N - 1).astype(np.int64)
    y0 = np.clip(np.floor(ty.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.ceil(ty.max(1)), 0, N - 1).astype(np.int64)
    nx = x1 - x0 + 1; ny = y1 - y0 + 1; cnt = nx * ny
    order = np.argsort(cnt); start = 0; LIM = 8_000_000
    while start < len(order):
        c = np.cumsum(cnt[order[start:]]); end = start + max(1, int(np.searchsorted(c, LIM)))
        sel = order[start:end]; start = end
        cs = cnt[sel]; tri = np.repeat(np.arange(len(sel)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        ix = x0[sel][tri] + off % nx[sel][tri]; iy = y0[sel][tri] + off // nx[sel][tri]
        ax, ay = tx[sel, 0][tri], ty[sel, 0][tri]; bx, by = tx[sel, 1][tri], ty[sel, 1][tri]; cx, cy = tx[sel, 2][tri], ty[sel, 2][tri]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        e = -1e-4; ins = (w0 >= e) & (w1 >= e) & (w2 >= e)
        if not ins.any(): continue
        m = MM[sel][tri[ins]]; yy = iy[ins]; xx = ix[ins]
        BC[yy, xx] = TAB8[m, :3]; RO[yy, xx] = TAB8[m, 3]; ME[yy, xx] = TAB8[m, 4]; MI[yy, xx] = m + 1; COV[yy, xx] = 1
t0 = time.time(); SK = names.index('FUS_Fuselage')
raster(np.where(PART == SK)[0]); raster(np.where(PART != SK)[0]); print('raster %.1f s' % (time.time() - t0))
from scipy.ndimage import distance_transform_edt
dist, (diy, dix) = distance_transform_edt(COV == 0, return_indices=True); far = dist > 16; del dist
BC = BC[diy, dix]; RO = RO[diy, dix]; ME = ME[diy, dix]; MI2 = MI[diy, dix]; MI2[far] = 0; del diy, dix
PM = np.isin(MI2 - 1, [i for i, m in enumerate(mats) if m in PAINT]) & (MI2 > 0)
Image.fromarray(BC).save(OUTD + '/FUSELAGE_base_color_srgb.png')
Image.fromarray(RO).save(OUTD + '/FUSELAGE_base_roughness.png')
Image.fromarray(ME).save(OUTD + '/FUSELAGE_base_metallic.png')
Image.fromarray((PM * 255).astype(np.uint8)).save(OUTD + '/FUSELAGE_paint_mask.png')
Image.fromarray(MI2).save(OUTD + '/FUSELAGE_material_index_u16.png')
Image.fromarray(BC).resize((2048, 2048), Image.BOX).save(OUTD + '/_preview_base_2k.png')
json.dump({'mats': mats, 'table_srgb_rough_metal': TAB.round(4).tolist(), 'paint': sorted(PAINT), 'white_srgb': WHITE_SRGB, 'white_rough': WHITE_ROUGH,
           'coverage': float(COV.mean())}, open(OUTD + '/base_info.json', 'w'), indent=1)
print('done %.1f s' % (time.time() - t0))
