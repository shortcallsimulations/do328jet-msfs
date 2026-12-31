# Render named views with every CAB_Shade_* at its anim_keys[-1] pose (closed), exactly as the exporter builds the clip:
# world = W0 @ Rotation(deg, 4, 'X').   blender -b <blend> --python shade_closed_views.py -- <views.json> <out dir>
import bpy, sys, math, os
from mathutils import Matrix
for o in bpy.data.objects:
    if o.name.startswith('CAB_Shade_') and o.get('anim_keys') is not None:
        W0 = o.matrix_world.copy(); o.matrix_world = W0 @ Matrix.Rotation(math.radians(float(list(o['anim_keys'])[-1])), 4, 'X')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cab_views.py'), encoding='utf-8').read())
