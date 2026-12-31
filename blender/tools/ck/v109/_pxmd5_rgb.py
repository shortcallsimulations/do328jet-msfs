# pixel md5 of RGB PNGs (uint8, top row first, as PIL reads them) to verify files after a device commit (PNG bytes are re-encoded).
#   usage: blender -b --factory-startup --python _pxmd5_rgb.py -- <out.json> <png> [<png> ...]
import bpy, sys, json, hashlib, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; R = {}
for p in a[1:]:
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1]
    u8 = np.round(px[:, :, :3] * 255).astype(np.uint8)
    R[p.replace('\\', '/').split('/')[-1]] = hashlib.md5(u8.tobytes()).hexdigest(); bpy.data.images.remove(im)
json.dump(R, open(OUT, 'w'), indent=1); print('PXMD5_DONE', len(R))
