import sys, numpy as np
from PIL import Image
P = sys.argv[1]; side = sys.argv[2] if len(sys.argv) > 2 else 'LH'
idm = np.asarray(Image.open('elev_id.png').convert('RGBA')).astype(int); al = idm[..., 3] > 128; c = idm[..., :3]
sh = np.asarray(Image.open('elev_shade.png').convert('RGBA')).astype(float)
def m(rgb, tol=12): return al & (np.abs(c - np.array(rgb)).max(-1) < tol)
fus = np.asarray(Image.open(P + '_fus_%s.png' % side).convert('RGB')).astype(float)
fin = np.asarray(Image.open(P + '_fin_%s.png' % side).convert('RGB')).astype(float)
nac = np.asarray(Image.open(P + '_nac_%s.png' % side).convert('RGB')).astype(float)
out = np.full(fus.shape, 255.0)
lum = sh[..., :3].mean(-1) / 255.0; lum = np.clip(0.55 + 0.6 * (lum - lum[al].mean()), 0.35, 1.15)[..., None]
base = sh[..., :3]
out[al] = base[al]
for mask, art in ((m((255, 255, 255)) | m((238, 250, 255)), fus), (m((194, 225, 255)), fin), (m((178, 178, 188)), nac)):
    out[mask] = (art * lum)[mask]
for rgb in ((219, 219, 219), (203, 203, 203)):
    mm = m(rgb); out[mm] = (np.full(fus.shape, 244.0) * lum)[mm]
img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
if side == 'RH': img = img.transpose(Image.FLIP_LEFT_RIGHT)
img.save(P + '_preview2d_%s.png' % side); img.resize((2220, 800), Image.LANCZOS).save(P + '_preview2d_%s_small.jpg' % side, quality=90)
