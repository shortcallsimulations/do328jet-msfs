# warp the r15 UHQ pedestal region renders (pinhole) into the UHQ photo's distorted pixels; photo crop from rg/uhq_ped_photo.jpg
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/pm')
from PIL import Image
from scipy.ndimage import map_coordinates
from cams import load
from rovl import local_map
C = load(); cam = C['uhq'][0]
dbox = (2095, 2103, 3841, 3825); pbox = (2039, 2097, 3907, 3825); s = 1.0
up, vp = local_map(cam, s, dbox); ox, oy = pbox[0] * s, pbox[1] * s
RD = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
for tag, path in (('before', RD + 'r15_before2/uhqped_ped_ev.png'), ('after', RD + 'r15_after/uhqped_ped_ev.png')):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float)
    w = np.stack([map_coordinates(im[..., k], [vp - oy, up - ox], order=1, mode='nearest') for k in range(3)], -1)
    Image.fromarray(np.clip(w, 0, 255).astype(np.uint8)).save('/tmp/claude-0/r15/uhq_ped_%s.jpg' % tag, quality=92)
    print(tag, w.shape)
