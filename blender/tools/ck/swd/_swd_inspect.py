# inspect objects in a blend (background): mesh name, world bbox, vertex count, tags -> <out json>
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; names = sys.argv[sys.argv.index('--') + 2].split(',')
R = {}
for n in names:
    o = bpy.data.objects.get(n)
    if o is None: R[n] = None; continue
    me = o.data; Mw = o.matrix_world; P = [Mw @ v.co for v in me.vertices] if o.type == 'MESH' else []
    R[n] = {'mesh': me.name if me else None, 'nv': len(P), 'lo': [round(min(p[k] for p in P), 4) for k in range(3)] if P else None,
            'hi': [round(max(p[k] for p in P), 4) for k in range(3)] if P else None, 'swd': o.get('swd_r1'), 'hide_render': o.hide_render,
            'mats': [m.name if m else None for m in me.materials] if o.type == 'MESH' else None}
R['_meshes_pre'] = [m.name for m in bpy.data.meshes if m.name.endswith('_pre_swd')]
json.dump(R, open(out, 'w'), indent=1); print('INSPECT_DONE')
