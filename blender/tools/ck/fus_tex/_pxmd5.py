# pixel md5 of PNGs (uint8, as PIL would read them: top row first, RGB / L) to verify files after a device commit.
#   usage: blender -b --factory-startup --python _pxmd5.py -- <out.json> <png> [<png> ...]
import bpy, sys, json, hashlib, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; R = {}
for p in a[1:]:
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; c = im.channels
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1]
    nch = 3 if p.lower().find('color') >= 0 else 1
    u8 = np.round(px[:, :, :nch] * 255).astype(np.uint8)
    if nch == 1: u8 = u8[:, :, 0]
    R[p] = {'size': [w, h], 'channels': c, 'md5': hashlib.md5(u8.tobytes()).hexdigest()[:12]}
    bpy.data.images.remove(im)
json.dump(R, open(OUT, 'w'), indent=1)
