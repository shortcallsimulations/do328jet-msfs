import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; F, OUT = a[0], a[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=F)
R = {'objects': 0, 'tris': 0, 'uv_layers': {}, 'uv_min': [9, 9], 'uv_max': [-9, -9], 'mats': set(), 'names': []}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data; R['objects'] += 1; R['names'].append(o.name); R['tris'] += sum(len(p.vertices) - 2 for p in me.polygons)
    for l in me.uv_layers: R['uv_layers'][l.name] = R['uv_layers'].get(l.name, 0) + 1
    if me.uv_layers:
        u = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2)
        R['uv_min'] = [min(R['uv_min'][0], float(u[:, 0].min())), min(R['uv_min'][1], float(u[:, 1].min()))]
        R['uv_max'] = [max(R['uv_max'][0], float(u[:, 0].max())), max(R['uv_max'][1], float(u[:, 1].max()))]
    for m in me.materials: R['mats'].add(m.name if m else None)
R['mats'] = sorted(map(str, R['mats'])); R['names'] = R['names'][:12]
json.dump(R, open(OUT, 'w'), indent=1)
