# image name -> filepath string as stored in the file (background, read only):  blender -b <blend> --python img_paths.py -- <out json>
import bpy, sys, json
out = sys.argv[sys.argv.index('--') + 1]
json.dump({im.name: im.filepath for im in bpy.data.images if im.source == 'FILE' and im.filepath}, open(out, 'w'), indent=0); print('IMG_PATHS_DONE')
