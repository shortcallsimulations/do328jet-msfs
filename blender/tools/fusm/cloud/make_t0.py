# FUSELAGE master: T0 = the shipped NORM (f19f44e1) outside the height-layer zones, flat (128,128,255) inside them (dilated 4 px), so the
# Painter export = T0 (Replace normal layer) + the live skin r4 / fairing r1 height layers + the (flat) low-as-high mesh normal.
import numpy as np, hashlib, json
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
N = 8192
fs = ['/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_joints_h16.png', '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_h16.png',
      '/home/claude/do328/fus157/r4/ship/FUSELAGE_skin_r4_rivets_est_h16.png',
      '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_fasteners_h16.png', '/mnt/user-data/uploads/do328jet_tex/resources/fair_r1/FUSELAGE_fairing_joints_h16.png']
H = np.zeros((N, N), bool)
for f in fs: H |= np.abs(np.asarray(Image.open(f)).astype(np.int32) - 32767) > 8
Hd = ndimage.binary_dilation(H, iterations=4)
A = np.array(Image.open('/home/claude/do328/fus157/DO328_FUS_NORM_v157b.PNG').convert('RGB'))
T0 = A.copy(); T0[Hd] = (128, 128, 255)
Image.fromarray(T0).save('res_m1/FUSELAGE_T0_normal_base.png')
np.save('/tmp/claude-0/fusm_Hd4.npy', np.packbits(Hd))
r = {'height_texels': int(H.sum()), 'zone_texels': int(Hd.sum()), 'shipped_nonflat_in_zone': int((np.abs(A[Hd].astype(int) - [128, 128, 255]).max(1) > 2).sum()),
     'T0_pixmd5': hashlib.md5(T0.tobytes()).hexdigest()[:10]}
json.dump(r, open('t0_info.json', 'w'), indent=1); print(r)
