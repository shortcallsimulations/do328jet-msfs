import bpy, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
R = {}
for name in ('DOOR_HydA_L', 'DOOR_HydB_R'):
    o = bpy.data.objects[name]; mw = o.matrix_world; me = o.data
    mats = [s.material.name if s.material else None for s in o.material_slots]
    gi = mats.index('M_SightClear')
    fs = [p for p in me.polygons if p.material_index == gi]
    R[name] = {'mats': mats, 'n_disc': len(fs), 'disc': [{'c': [round(x, 4) for x in mw @ p.center], 'n': [round(x, 3) for x in (mw.to_3x3() @ p.normal).normalized()], 'nv': len(p.vertices), 'area_cm2': round(p.area * 1e4, 2)} for p in fs],
               'hide_render': o.hide_render, 'collections': [c.name for c in o.users_collection], 'modifiers': [m.type for m in o.modifiers]}
    m = bpy.data.materials['M_SightClear']; R['mat'] = {'dc': list(m.diffuse_color), 'rough': m.roughness, 'keys': list(m.keys())}
E = Vector((1.5313, 11.6061, 1.5211)); H = Vector((1.3727, 11.5545, 1.5508)); d = (H - E).normalized(); st = E; tr = []
for k in range(6):
    ok, hl, hn, fi, ob, mx = sc.ray_cast(dg, st, d, distance=2.0)
    if not ok: break
    pm = ob.data.polygons[fi].material_index if ob.type == 'MESH' and fi < len(ob.data.polygons) else None
    tr.append((ob.name, round((hl - E).length, 4), round(hn.dot(d), 2), ob.material_slots[pm].material.name if pm is not None and ob.material_slots else None))
    st = hl + d * 0.0002
R['ray_H4'] = tr
import os
TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
R['in_texset'] = {k: [n for n in ('DOOR_HydA_L', 'DOOR_HydB_R') if n in v['objects']] for k, v in TS.items()}
json.dump(R, open(REP, 'w'), indent=1)
