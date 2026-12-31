# DO328JET - fingerprint v2 (fp_dump + custom-property values, rotations, material colours). OUT = json path. Read only.
import bpy, json, hashlib, numpy as np, os, sys
OUT = globals().get('OUT') or os.environ.get('FP_OUT')
def h(a): return hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
def hs(s): return hashlib.md5(s.encode('utf-8')).hexdigest()[:16]
def pval(v):
    try: return str(v.to_dict())
    except Exception:
        try: return str(list(v))
        except Exception: return str(v)
vl = bpy.context.view_layer; inl = set(o.name for o in vl.objects)
R = {'file': bpy.data.filepath, 'objects': {}, 'meshes': {}, 'materials': {}, 'counts': {}}
for o in bpy.data.objects:
    M = np.round(np.array(o.matrix_world), 6)
    d = {'t': o.type, 'p': o.parent.name if o.parent else None, 'mw': h(M), 'data': o.data.name if o.data else None,
         'hr': o.hide_render, 'hv': o.hide_viewport, 'hg': (o.hide_get() if o.name in inl else None),
         'col': sorted(c.name for c in o.users_collection), 'props': sorted(k for k in o.keys() if not k.startswith('_')),
         'pv': hs(repr(sorted((k, pval(o[k])) for k in o.keys() if not k.startswith('_')))),
         'rot': [round(x, 6) for x in o.rotation_euler], 'mods': [m.type for m in o.modifiers]}
    R['objects'][o.name] = d
for me in bpy.data.meshes:
    n = len(me.vertices); co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get('co', co)
    fi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get('vertex_index', fi)
    mi = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('material_index', mi)
    R['meshes'][me.name] = {'v': n, 'f': len(me.polygons), 'co': h(np.round(co.astype(np.float64), 5)), 'top': h(fi), 'mi': h(mi),
                            'mat': [m.name if m else None for m in me.materials], 'fake': me.use_fake_user, 'users': me.users}
for m in bpy.data.materials:
    R['materials'][m.name] = {'dc': [round(x, 4) for x in m.diffuse_color], 'users': m.users,
                              'nt': hs(repr(sorted((n.bl_idname, n.name) for n in m.node_tree.nodes))) if m.node_tree else None}
for k in ('objects', 'meshes', 'materials', 'images', 'cameras', 'collections', 'node_groups', 'actions'):
    R['counts'][k] = len(getattr(bpy.data, k))
json.dump(R, open(OUT, 'w'))
result = {'out': OUT, 'counts': R['counts']}
print('FP2_DONE')
