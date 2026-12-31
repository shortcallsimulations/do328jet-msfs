# Undistort the photo to the pinhole camera of the render, then: 50 % blend, model-edge overlay (material boundaries + creases).
import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates, binary_dilation
camf, photo, pre, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
cj = json.load(open(camf)); par = cj['par']; f, k1, k2 = par[:3]
im = np.asarray(Image.open(photo).convert('RGB')).astype(np.float32); H, W = im.shape[:2]; CX, CY = W / 2, H / 2
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x = (xx - CX) / f; y = (yy - CY) / f; r2 = x * x + y * y; s = 1 + k1 * r2 + k2 * r2 * r2
sx = x * s * f + CX; sy = y * s * f + CY
und = np.stack([map_coordinates(im[..., c], [sy, sx], order=1, mode='constant', cval=0) for c in range(3)], -1)
lit = np.asarray(Image.open(pre + '_lit.png').convert('RGB')).astype(np.float32)
mat = np.asarray(Image.open(pre + '_mat.png').convert('RGB')).astype(np.int32); mid = mat[..., 0] + 256 * mat[..., 1]
nrm = np.asarray(Image.open(pre + '_nrm.png').convert('RGB')).astype(np.float32) / 127.5 - 1
edge = np.zeros((H, W), bool)
for dy, dx in ((0, 1), (1, 0)):
    a = mid[:H - dy, :W - dx]; b = mid[dy:, dx:]; e = a != b
    na = nrm[:H - dy, :W - dx]; nb = nrm[dy:, dx:]; cosang = (na * nb).sum(-1) / (np.linalg.norm(na, axis=-1) * np.linalg.norm(nb, axis=-1) + 1e-6)
    e |= (cosang < np.cos(np.radians(35))) & (a > 0) & (b > 0)
    edge[:H - dy, :W - dx] |= e
edge = binary_dilation(edge, iterations=1)
Image.fromarray(und.clip(0, 255).astype(np.uint8)).save(out + '_photo_undist.jpg', quality=92)
blend = 0.5 * und + 0.5 * lit; Image.fromarray(blend.clip(0, 255).astype(np.uint8)).save(out + '_blend.jpg', quality=92)
ov = und.copy() * 0.85; ov[edge] = [255, 230, 0]; Image.fromarray(ov.clip(0, 255).astype(np.uint8)).save(out + '_edges.jpg', quality=92)
np.save(out + '_mid.npy', mid.astype(np.int32))
print('done', out)
