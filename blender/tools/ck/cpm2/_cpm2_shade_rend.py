# cpm2: render with every window shade CLOSED (pose = anim_keys[2] about the shade's local X, as the MSFS clip end), then run the
# standard cabin review renderer.   blender -b <file> --factory-startup --python _cpm2_shade_rend.py -- <args.json> <out_dir> <tag>
import bpy, math, sys
from mathutils import Matrix
n = 0
for o in bpy.data.objects:
    if o.name.startswith('CAB_Shade_') and 'anim_keys' in o:
        o.matrix_world = o.matrix_world @ Matrix.Rotation(math.radians(float(o['anim_keys'][2])), 4, 'X'); n += 1
print('SHADES_CLOSED', n)
exec(open(r"C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py", encoding='utf-8').read())
