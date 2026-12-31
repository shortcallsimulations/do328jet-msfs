# DO328JET - fingerprint of every object / mesh in the open file (audit before saving a review state).  OUT = json path.
import bpy, json, hashlib, numpy as np
OUT = globals().get('OUT')
def h(a): return hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
vl = bpy.context.view_layer; inl = set(o.name for o in vl.objects)
R = {'file': bpy.data.filepath, 'objects': {}, 'meshes': {}, 'counts': {}}
for o in bpy.data.objects:
    M = np.round(np.array(o.matrix_world), 6)
    d = {'t': o.type, 'p': o.parent.name if o.parent else None, 'mw': h(M), 'data': o.data.name if o.data else None,
         'hr': o.hide_render, 'hv': o.hide_viewport, 'hg': (o.hide_get() if o.name in inl else None),
         'col': sorted(c.name for c in o.users_collection), 'props': sorted(k for k in o.keys() if not k.startswith('_')),
         'mods': [m.type for m in o.modifiers]}
    R['objects'][o.name] = d
for me in bpy.data.meshes:
    n = len(me.vertices); co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get('co', co)
    fi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get('vertex_index', fi)
    R['meshes'][me.name] = {'v': n, 'f': len(me.polygons), 'co': h(np.round(co.astype(np.float64), 5)), 'top': h(fi),
                            'mat': [m.name if m else None for m in me.materials], 'fake': me.use_fake_user, 'users': me.users}
for k in ('objects', 'meshes', 'materials', 'images', 'cameras', 'collections', 'node_groups', 'actions'):
    R['counts'][k] = len(getattr(bpy.data, k))
json.dump(R, open(OUT, 'w'))
result = {'out': OUT, 'counts': R['counts']}
