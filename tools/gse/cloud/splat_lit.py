# lit point-splat preview of ALBD (+ COMP AO) on the carts: Lambert sun + sky, z-buffered (nearest wins), supersampled
import sys, numpy as np
from PIL import Image
pre, NPZ, ALBD, COMP, OUT = sys.argv[1:6]
N = 4096
d = np.load(NPZ); names = [str(x) for x in d['names']]
tid = np.fromfile(pre + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]
pos = np.asarray(np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64)
nrm = np.asarray(np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)[cov], np.float64)
part = d['PART'][tid[cov]]
al = np.array(Image.open(ALBD).convert('RGB')).reshape(-1, 3)[cov] / 255.0
co = np.array(Image.open(COMP).convert('RGB')).reshape(-1, 3)[cov] / 255.0
lin = np.where(al <= 0.04045, al / 12.92, ((al + 0.055) / 1.055) ** 2.4)
sun = np.array([0.45, -0.55, 0.70]); sun /= np.linalg.norm(sun)
def tile(ks, cen, ext, az, el, W=1000):
    a = np.radians(az); e = np.radians(el)
    fwd = np.array([np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), -np.sin(e)])
    rt = np.cross(fwd, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fwd)
    sel = np.isin(part, ks) & ((nrm @ -fwd) > 0.0)
    q = pos[sel] - cen; x = q @ rt; y = q @ up; z = q @ fwd
    S = 2; WW = W * S
    ix = ((x / ext + 1) * 0.5 * (WW - 1)).round().astype(int); iy = ((1 - (y / ext + 1) * 0.5) * (WW - 1)).round().astype(int)
    ok = (ix >= 0) & (ix < WW) & (iy >= 0) & (iy < WW)
    n = nrm[sel][ok]; ndl = np.clip(n @ sun, 0, 1); sky = 0.5 + 0.5 * n[:, 2]
    c = lin[sel][ok] * (2.2 * ndl[:, None] + 0.55 * sky[:, None] * co[sel][ok, 0:1])
    c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
    o = np.argsort(-z[ok]); img = np.full((WW, WW, 3), 0.42); img[iy[ok][o], ix[ok][o]] = c[o]
    # fill pinholes: max-filter the coverage
    m = np.zeros((WW, WW), bool); m[iy[ok], ix[ok]] = True
    from scipy import ndimage
    _, (jy, jx) = ndimage.distance_transform_edt(~m, return_indices=True); dist = ndimage.distance_transform_edt(~m)
    img = np.where((dist <= 2)[..., None], img[jy, jx], img)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((W, W), Image.LANCZOS)
    return np.array(im)
tiles = []
groups = [('GPU', ['GSE_GPU', 'GSE_GPU_Cable']), ('ACU', ['GSE_ACU', 'GSE_ACU_Hose']), ('ASU', ['GSE_ASU', 'GSE_ASU_Hose'])]
for g, gl in groups:
    ks = [names.index(x) for x in gl]; s = part == ks[0]; cen = pos[s].mean(0); ext = np.percentile(np.abs(pos[s] - cen), 99, axis=0).max() * 1.2
    for az in (35, 215): tiles.append(tile(ks, cen, ext, az, 22))
# hose close-ups
for nmh, az in (('GSE_ACU_Hose', 120), ('GSE_ASU_Hose', 60), ('GSE_GPU_Cable', 160)):
    k = names.index(nmh); s = part == k; p_ = pos[s]; c_ = p_[np.argmin(p_[:, 2])] + np.array([0, 0, 0.1]); tiles.append(tile([k], c_, 0.6, az, 35))
tiles.append(np.full_like(tiles[0], 107))
rows = [np.concatenate(tiles[i:i + 2], 1) for i in range(0, len(tiles), 2)]
Image.fromarray(np.concatenate(rows, 0)).resize((1400, 2800), Image.LANCZOS).save(OUT, quality=88)
