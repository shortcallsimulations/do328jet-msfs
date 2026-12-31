
import bpy, json, math, sys
from mathutils import Vector
sc = bpy.context.scene; sc.frame_set(0)
for o in sc.objects:
    if o.name.startswith(('BAKE_','CUT','REF_')): o.hide_viewport = True; o.hide_render = True
dg = bpy.context.evaluated_depsgraph_get()
eye = Vector((1.95, 16.05, 2.95)); tgt = Vector((1.17, 16.0, 2.75))
f = (tgt-eye).normalized(); r = f.cross(Vector((0,0,1))).normalized(); u = r.cross(f)
fl = 50/36*900; out = []
for px, py in [(181,583),(181,578),(176,583),(186,583),(181,588),(300,500)]:
    d = (f + r*(px-450)/fl + u*(300-py)/fl).normalized(); o = eye.copy(); hits = []
    for k in range(4):
        ok, loc, nrm, idx, ob, M = sc.ray_cast(dg, o, d)
        if not ok: break
        mat = None
        try:
            ev = ob.evaluated_get(dg); me = ev.data; mi = me.polygons[idx].material_index; mat = ob.material_slots[mi].material.name if mi < len(ob.material_slots) and ob.material_slots[mi].material else None
        except Exception as e: mat = str(e)
        hits.append({'ob': ob.name, 'loc': [round(x,4) for x in loc], 'mat': mat, 'parent': ob.parent.name if ob.parent else None, 'facing': round(nrm.dot(d),3)})
        o = loc + d*0.0005
    out.append({'px': [px,py], 'hits': hits})
json.dump(out, open(r'C:\dev\do328jet\blender\tools\ext5\_dotprobe.json','w'), indent=1)
