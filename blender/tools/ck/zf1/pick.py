# pick.py: background Blender - which object / material is hit along given rays at a given frame.  -- <json in> <json out>
import bpy, sys, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; J = json.load(open(a[0])); out = {}
for name, v in J.items():
    bpy.context.scene.frame_set(v.get('frame', 0)); dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for d in v['dirs']:
        eye = Vector(v['eye']); tgt = Vector(d); dr = (tgt - eye).normalized()
        hit, loc, nrm, fi, ob, mx = bpy.context.scene.ray_cast(dg, eye, dr)
        if hit:
            ev = ob.evaluated_get(dg); me = ev.data
            mi = me.polygons[fi].material_index if fi < len(me.polygons) else -1
            mat = ob.material_slots[mi].material.name if 0 <= mi < len(ob.material_slots) and ob.material_slots[mi].material else None
            res.append((list(d), ob.name, mat, [round(c, 3) for c in loc]))
        else: res.append((list(d), None))
    out[name] = res
json.dump(out, open(a[1], 'w'), indent=1)
