import json, sys, numpy as np, re
from PIL import Image
from scipy.ndimage import binary_dilation
pre, out = sys.argv[1], sys.argv[2]
mid = np.load(pre + '_mid.npy'); meta = json.load(open(pre + '_meta.json'))
nrm = np.asarray(Image.open(pre + '_nrm.png').convert('RGB')).astype(np.float32) / 127.5 - 1
und = np.asarray(Image.open(pre + '_photo_undist.jpg').convert('RGB')).astype(np.float32)
G = [('glare', r'CkGlare|GS_Top|GS_Under|GS_Soffit|GSEar', (255, 220, 0)), ('seal', r'SealRubber', (255, 120, 0)),
     ('liner', r'CkLiner', (0, 230, 255)), ('panel', r'CkPanel', (120, 160, 255)), ('ext', r'^EXT ', (255, 60, 220))]
def gname(i):
    if i == 0: return None
    i -= 1; tag = i // 4096; k = i % 4096
    return ('EXT ' if tag == 1 else 'INT ') + (meta['ext_mats'][k] if tag == 1 else meta['int_mats'][k])
u = np.unique(mid); lut = np.zeros(u.max() + 1, np.int32)        # 0 bg, 1.. groups, 9 other
for i in u:
    n = gname(int(i)); g = 0 if n is None else 9
    if n is not None:
        for k, (gn, rx, col) in enumerate(G):
            if re.search(rx, n): g = k + 1; break
    lut[i] = g
grp = lut[mid]; H, W = grp.shape
img = und * 0.8
def edges(mask_fn):
    e = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = grp[:H - dy, :W - dx]; b = grp[dy:, dx:]
        na = nrm[:H - dy, :W - dx]; nb = nrm[dy:, dx:]
        cs = (na * nb).sum(-1) / (np.linalg.norm(na, axis=-1) * np.linalg.norm(nb, axis=-1) + 1e-6)
        e[:H - dy, :W - dx] |= mask_fn(a, b, cs)
    return e
other = edges(lambda a, b, cs: ((a != b) & ((a == 9) | (b == 9))) | ((a == 9) & (b == 9) & (cs < np.cos(np.radians(40)))))
img[binary_dilation(other)] = img[binary_dilation(other)] * 0.4 + np.array([200, 200, 200]) * 0.6
for k, (gn, rx, col) in enumerate(G):
    g = k + 1
    e = edges(lambda a, b, cs: ((a == g) | (b == g)) & ((a != b) | (cs < np.cos(np.radians(25)))))
    img[binary_dilation(e)] = col
Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(out, quality=93)
