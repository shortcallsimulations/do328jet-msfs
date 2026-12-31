# Fingerprint of a .blend for main-swap checks (2026-11-13, DETAILS UV swap): per object type / data / transform / modifiers / custom-prop
# keys / material slots, per mesh vertex + polygon counts, a coordinate hash and the UV-layer names; materials, images, actions.
# Read-only.  GUI:  g = {'FP_OUT': path}; exec(open(p).read(), g)     Background:  blender -b <blend> --python _fp_blend.py -- <out.json>
import bpy, sys, json, hashlib, numpy as np
OUTP = globals().get('FP_OUT') or sys.argv[sys.argv.index('--') + 1]
D = bpy.data; F = {'file': D.filepath, 'objects': {}, 'meshes': {}}
for o in D.objects:
    F['objects'][o.name] = {'type': o.type, 'data': o.data.name if o.data else None, 'parent': o.parent.name if o.parent else None,
                            'mb': [round(x, 5) for r in o.matrix_basis for x in r], 'mods': [(m.type, m.name) for m in o.modifiers],
                            'props': sorted(k for k in o.keys() if not k.startswith('_')), 'mats': [ms.material.name if ms.material else None for ms in o.material_slots],
                            'cols': sorted(c.name for c in o.users_collection), 'hide_render': o.hide_render,
                            'action': o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
for me in D.meshes:
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', co)
    pv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', pv)
    F['meshes'][me.name] = {'v': len(me.vertices), 'p': len(me.polygons), 'co': hashlib.md5(np.round(co, 5).tobytes()).hexdigest()[:10],
                            'loops': hashlib.md5(pv.tobytes()).hexdigest()[:10], 'uv': [u.name for u in me.uv_layers], 'mats': [m.name if m else None for m in me.materials]}
F['materials'] = sorted(m.name for m in D.materials); F['images'] = sorted(i.name for i in D.images); F['actions'] = sorted(a.name for a in D.actions)
F['collections'] = sorted(c.name for c in D.collections); F['scenes'] = sorted(s.name for s in D.scenes)
json.dump(F, open(OUTP, 'w'), indent=0); print('FP_DONE', len(F['objects']), len(F['meshes']))
