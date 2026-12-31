# per-object fingerprints (background, read only): name -> type, data, counts, md5 of world verts (0.01 mm), materials, props, parent, visibility
import bpy, sys, json, hashlib, numpy as np
out = sys.argv[sys.argv.index('--') + 1]
R = {}
for o in bpy.data.objects:
    d = {'type': o.type, 'parent': o.parent.name if o.parent else None, 'hide_render': o.hide_render,
         'coll': sorted(c.name for c in o.users_collection), 'mw': hashlib.md5(np.round(np.array(o.matrix_world), 6).tobytes()).hexdigest()[:12],
         'props': hashlib.md5(json.dumps({k: str(o[k]) for k in sorted(o.keys())}).encode()).hexdigest()[:12]}
    if o.type == 'MESH':
        me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        d.update(data=me.name, nv=len(me.vertices), nf=len(me.polygons), mats=[m.name if m else None for m in me.materials],
                 geo=hashlib.md5(np.round(co, 5).tobytes()).hexdigest()[:12], uv=[l.name for l in me.uv_layers])
    R[o.name] = d
json.dump(R, open(out, 'w'), indent=0); print('FP_DONE', len(R))
