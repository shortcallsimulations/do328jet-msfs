import json, numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates
c = json.load(open('cam_wide.json')); k1 = c['k1']; pp = np.array(c['pp'])
im = np.asarray(Image.open('/home/claude/do328/refphotos/wide_blue_cockpit.jpg').convert('RGB')).astype(float)
H, W = im.shape[:2]
ys, xs = np.mgrid[0:H, 0:W].astype(float)
ux = xs-pp[0]; uy = ys-pp[1]; r2 = ux**2+uy**2
sx = pp[0]+ux*(1+k1*r2); sy = pp[1]+uy*(1+k1*r2)
out = np.stack([map_coordinates(im[..., ch], [sy, sx], order=1, mode='constant', cval=0) for ch in range(3)], -1)
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save('wide_undist.jpg', quality=92)
Image.fromarray(out.clip(0, 255).astype(np.uint8)).resize((W//2, H//2), Image.LANCZOS).save('wide_undist_half.jpg', quality=92)
print('ok')
