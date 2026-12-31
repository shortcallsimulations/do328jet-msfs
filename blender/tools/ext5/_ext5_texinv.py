# DO328JET ext5 texture inventory (BACKGROUND, read-only): per visible exterior mesh object -> world surface area, tris, material
# slots with their face areas, collection, parent, animation, UV layers, mirrored-pair partner; written for the UV / texture-set plan.
#   blender -b <file.blend> --python _ext5_texinv.py -- <out.json>
import bpy, sys, json, time, re
OUT = sys.argv[sys.argv.index('--')+1]
T0 = time.time(); dg = bpy.context.evaluated_depsgraph_get()
INT_PREFIX = ('CKPT_', 'OH_', 'CAB_', 'INT_', 'PED_', 'MP_', 'GS_', 'EFB', 'LIGHT_Int', 'BAG_')
def is_interior(o):
    cs = [c.name for c in o.users_collection]
    return any(c.startswith(('INT_', 'CAB_', 'CKPT')) for c in cs) or o.name.startswith(INT_PREFIX)
rep = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or is_interior(o) or o.name.startswith(('BAKE_', 'CUT', 'REF_', 'x5')): continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    me.transform(mw)
    am = {}
    for p in me.polygons:
        m = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else None
        am[m] = am.get(m, 0.0) + p.area
    rep[o.name] = {'area': round(sum(am.values()), 5), 'mat_area': {k: round(v, 5) for k, v in am.items()},
                   'tris': sum(len(p.vertices)-2 for p in me.polygons), 'coll': [c.name for c in o.users_collection],
                   'parent': o.parent.name if o.parent else None, 'anim': bool(o.animation_data and o.animation_data.action) or bool(o.get('anim') or o.get('anim_clip')),
                   'uv': [u.name for u in o.data.uv_layers], 'users': o.data.users}
    ev.to_mesh_clear()
json.dump({'objects': rep, 'file': bpy.data.filepath, 'sec': round(time.time()-T0, 1)}, open(OUT, 'w'), indent=1)
