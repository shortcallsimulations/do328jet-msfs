# READ-ONLY signature of a .blend (background): per object transform / parent / mesh geometry + topology / materials / UV layers /
# modifiers / custom props, plus datablock lists (materials, images, actions with key hashes).  Used to prove that a build copy differs from
# the main only where intended.   usage: blender -b <file.blend> --python _wtn_sig.py -- <out.json>
import bpy, sys, json, hashlib, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
def h(a): return hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
S = {'file': bpy.data.filepath, 'objects': {}, 'materials': sorted(m.name for m in bpy.data.materials), 'images': sorted((i.name, i.filepath) for i in bpy.data.images)}
acts = {}
for a in bpy.data.actions:
    k = []
    try:
        for fc in a.fcurves:
            v = np.zeros(len(fc.keyframe_points) * 2); fc.keyframe_points.foreach_get('co', v); k.append((fc.data_path, fc.array_index, h(v)))
    except Exception as e: k = [str(e)]
    acts[a.name] = hashlib.md5(json.dumps(sorted(map(str, k))).encode()).hexdigest()[:16]
S['actions'] = acts
for o in bpy.data.objects:
    e = {'type': o.type, 'parent': o.parent.name if o.parent else None, 'M': h(np.round(np.array(o.matrix_world), 6)),
         'loc': [round(x, 6) for x in o.location], 'rot': [round(x, 6) for x in o.rotation_euler], 'scl': [round(x, 6) for x in o.scale],
         'hide_render': o.hide_render, 'props': sorted(k for k in o.keys()), 'mods': [(m.type, m.name) for m in o.modifiers],
         'mats': [ms.material.name if ms.material else None for ms in o.material_slots], 'data': o.data.name if o.data else None,
         'action': o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
         'colls': sorted(c.name for c in o.users_collection)}
    if o.type == 'MESH':
        me = o.data; nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons)
        co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get('co', co)
        lv = np.zeros(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
        ls = np.zeros(npo, np.int32); me.polygons.foreach_get('loop_start', ls); mi = np.zeros(npo, np.int32); me.polygons.foreach_get('material_index', mi)
        e['mesh'] = {'nv': nv, 'nl': nl, 'np': npo, 'co': h(co), 'lv': h(lv), 'ls': h(ls), 'mi': h(mi),
                     'attrs': sorted((a.name, a.domain, a.data_type) for a in me.attributes if not a.name.startswith('.')), 'users': me.users}
        uvs = {}
        for u in me.uv_layers:
            d = np.zeros(nl * 2, np.float32); u.data.foreach_get('uv', d); uvs[u.name] = h(d)
        e['uvs'] = uvs; e['uv_active'] = me.uv_layers.active.name if me.uv_layers.active else None
    S['objects'][o.name] = e
json.dump(S, open(OUT, 'w'), indent=0, sort_keys=True)
print('WTN_SIG_DONE', len(S['objects']))
