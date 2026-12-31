# survey (background, nothing saved): centre pedestal objects - names, parents, world bbox, materials, face counts; fasteners / legends
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; R = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    if not (abs(c[0]) < 0.20 and 3.2 < c[1] < 4.3 and 1.9 < c[2] < 2.75) and not o.name.startswith('CKPT_PED'): continue
    R[o.name] = {'par': o.parent.name if o.parent else '', 'c': [round(x, 4) for x in c], 'dim_mm': [round((hi[i] - lo[i]) * 1000, 1) for i in range(3)],
                 'f': len(o.data.polygons), 'mats': [m.name for m in o.data.materials if m][:5], 'props': {k: str(o[k])[:40] for k in o.keys() if not k.startswith('_')}}
json.dump(R, open(out, 'w'), indent=0)
print('PED_SURVEY_DONE', len(R))
