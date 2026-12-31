# warp the wide pinhole UHQ render (b6) into distorted photo coordinates (scale s=0.5) over a photo box
import sys, json, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
sys.path.insert(0, '/home/claude/do328/pm'); import cams
from rovl import local_map
S = '/mnt/user-data/uploads/do328jet/blender/review/pm/b6/'
cam, ph = cams.load()['uhq']
def warp(box, s=0.5, mode='ev'):
    up, vp = local_map(cam, s, box)
    im = np.asarray(Image.open(S + 'uhqW_full_%s.png' % mode).convert('RGB')).astype(float)
    ox, oy = 1000 * s, 700 * s
    order = 1 if mode == 'ev' else 0
    w = np.stack([map_coordinates(im[..., k], [vp + oy, up + ox], order=order, mode='constant', cval=255 if k == 0 else 0) for k in range(3)], -1)
    return Image.fromarray(np.clip(w, 0, 255).astype(np.uint8))
def photo(box, s=0.5):
    P = Image.open(ph).convert('RGB'); P = P.resize((int(round(cam.W * s)), int(round(cam.H * s))), Image.LANCZOS)
    return P.crop(tuple(int(round(b * s)) for b in box))
if __name__ == '__main__':
    print(Image.open(S + 'uhqW_full_ev.png').size)
    for nm, box in (('top', (0, 0, 3300, 1300)), ('wL', (0, 0, 1400, 1800))):
        w = warp(box); p = photo(box); w.save('/tmp/claude-0/pm/w6_%s_rend.jpg' % nm, quality=90); p.save('/tmp/claude-0/pm/w6_%s_photo.jpg' % nm, quality=90)
        o = warp(box, mode='oid'); o.save('/tmp/claude-0/pm/w6_%s_oid.png' % nm)
        print(nm, w.size, p.size)
