# Reduced JPEG copies of review PNGs (C: was full on 2026-10-24: renders live on D:\do328_work, which is not a connected folder -
# the small JPEGs go to a connected folder for staging).
#   blender -b --factory-startup --python _jpg_copy.py -- <png_dir> <jpg_dir> <scale> [prefix]
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST, SC = a[0], a[1], float(a[2]); PRE = a[3] if len(a) > 3 else ''
os.makedirs(DST, exist_ok=True); n = 0
for f in sorted(os.listdir(SRC)):
    if not f.lower().endswith('.png') or not f.startswith(PRE): continue
    im = bpy.data.images.load(os.path.join(SRC, f))
    w, h = im.size
    if SC != 1.0: im.scale(max(1, int(w * SC)), max(1, int(h * SC)))
    im.file_format = 'JPEG'; im.filepath_raw = os.path.join(DST, f[:-4] + '.jpg')
    bpy.context.scene.render.image_settings.quality = 88
    im.save(); n += 1; bpy.data.images.remove(im)
print('JPG_COPY_DONE', n)
