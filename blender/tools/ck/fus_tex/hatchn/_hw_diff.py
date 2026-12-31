# Datablock fingerprint for a main / copy diff (2026-10-23): per object transform, parent, materials, modifiers, mesh geometry,
# corner normals, every UV layer and every attribute, hashed.  usage: blender -b <file.blend> --python _hw_diff.py -- <out.json>
import bpy, sys, json, hashlib
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1]
def h(a): return hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest()[:12]
R = {}
for o in bpy.data.objects:
    r = {'type': o.type, 'parent': o.parent.name if o.parent else None, 'mw': h(np.array(o.matrix_world, np.float32)),
         'mods': [m.type for m in o.modifiers], 'hide_render': o.hide_render,
         'anim': (o.animation_data.action.name if o.animation_data and o.animation_data.action else None)}
    if o.type == 'MESH':
        me = o.data; r['mesh'] = me.name; r['mats'] = [m.name if m else None for m in me.materials]
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); r['co'] = h(co)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); r['loops'] = h(lv)
        cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); r['cn'] = h(np.round(cn, 5))
        r['uv'] = {}
        for u in me.uv_layers:
            a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a); r['uv'][u.name] = h(a)
        r['attr'] = {}
        for at in me.attributes:
            if at.name.startswith('.') or at.data_type not in ('FLOAT', 'INT', 'BOOLEAN', 'FLOAT_VECTOR', 'FLOAT2', 'BYTE_COLOR', 'FLOAT_COLOR', 'INT8'): continue
            if at.name in [u.name for u in me.uv_layers]: continue
            try:
                n = len(at.data); key = 'value' if at.data_type in ('FLOAT', 'INT', 'BOOLEAN', 'INT8') else ('vector' if at.data_type in ('FLOAT_VECTOR', 'FLOAT2') else 'color')
                w = {'value': 1, 'vector': 3 if at.data_type == 'FLOAT_VECTOR' else 2, 'color': 4}[key]
                dt = bool if at.data_type == 'BOOLEAN' else (np.int32 if at.data_type in ('INT', 'INT8') else np.float32)
                a = np.empty(n * w, dt); at.data.foreach_get(key, a); r['attr'][at.name] = h(a)
            except Exception as e:
                r['attr'][at.name] = 'ERR'
    R[o.name] = r
json.dump({'file': bpy.data.filepath, 'objects': R}, open(OUT, 'w'), indent=0)
print('HW_DIFF_DONE', len(R))
