# Default-livery fuselage colour map at 8192 (the author 2026-11-12: "8K colour maps, keep layout").
# Source: Painter export _r21_fus_8k BaseColor (the same r21 project the deployed 4K came from). The deployed 4K (57f2378e) differs from
# the r21 4K export on 0.63 % of the covered texels: the later clean-up of the gear-fairing door panels (HydA / HydB / O2 doors; old
# outlines and marks painted out). Those texels (mask dilated 2 px) are taken from the deployed 4K, upsampled bicubic, so the 8K map
# shows exactly what is deployed today, at twice the resolution.
import numpy as np, hashlib, sys
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
dep = Image.open('/home/claude/do328/liv5/in/texture__DO328_FUS_ALBD.PNG').convert('RGB')
r4 = np.asarray(Image.open('r21_4k_BaseColor.png').convert('RGB')).astype(np.int16)
d4 = np.asarray(dep).astype(np.int16)
m4 = np.abs(d4 - r4).max(-1) > 2
m4 = ndimage.binary_dilation(m4, iterations=2)
print('edited texels at 4K (dilated):', int(m4.sum()))
r8 = np.asarray(Image.open('r21_8k_BaseColor.png').convert('RGB')).copy()
up = np.asarray(dep.resize((8192, 8192), Image.BICUBIC))
m8 = np.repeat(np.repeat(m4, 2, 0), 2, 1)
r8[m8] = up[m8]
Image.fromarray(r8).save('DO328_FUS_ALBD_8k_default.PNG', optimize=False)
chk = np.asarray(Image.fromarray(r8).resize((4096, 4096), Image.BOX)).astype(np.int16)
tid = np.fromfile('/tmp/claude-0/tl_FUS_tid.i32', np.int32).reshape(4096, 4096); cov = tid >= 0
dd = np.abs(chk - d4).max(-1)
print('8K box-down vs deployed 4K on covered texels: mean %.2f, >8: %.3f %%, >24: %.3f %%' % (dd[cov].mean(), 100 * (dd[cov] > 8).mean(), 100 * (dd[cov] > 24).mean()))
print('md5', hashlib.md5(open('DO328_FUS_ALBD_8k_default.PNG', 'rb').read()).hexdigest())
