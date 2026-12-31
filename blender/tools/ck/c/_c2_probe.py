# Background probe on the C2 review copy: which object / face is seen at given pixels of given review views.
#   blender -b DO328JET_review_c2.blend --python _c2_probe.py -- <args.json> <out.json>
#   args: {"views": [view dicts as in c2_args], "probes": [[view_name, u, v], ...]}
import bpy, sys, json, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--')+1:]; A = json.load(open(a[0])); OUT = a[1]
V = {v['name']: v for v in A['views']}
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; res = []
for name, u, v in A['probes']:
    w = V[name]; M = Matrix(w['M']); W, H = w['rx'], w['ry']; f = w['lens']/w['sensor']*W
    sx, sy = w.get('shift', [0, 0])
    x = (u+0.5-W/2-sx*W)/f; y = -(v+0.5-H/2+sy*W)/f
    d = (M.to_3x3() @ Vector((x, y, -1.0))).normalized(); o = M.translation
    hits = []; org = o.copy()
    for k in range(4):
        ok, loc, nor, idx, ob, _ = sc.ray_cast(dg, org, d)
        if not ok: break
        hits.append({'obj': ob.name, 'face': idx, 'loc': [round(c, 5) for c in loc], 'dist': round((loc-o).length, 4),
                     'mat': (ob.material_slots[ob.data.polygons[idx].material_index].material.name if ob.type == 'MESH' and ob.material_slots and ob.material_slots[ob.data.polygons[idx].material_index].material else None),
                     'nor': [round(c, 3) for c in nor], 'hide_render': ob.hide_render})
        org = loc+d*1e-4
    res.append({'probe': [name, u, v], 'hits': hits})
json.dump(res, open(OUT, 'w'), indent=1)
