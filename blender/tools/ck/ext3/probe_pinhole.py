import bpy, sys, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
P0 = Vector((0.916, 4.965, 1.718)); R = {'rays': []}
for eye in (Vector((4.0, 5.2, 2.0)), Vector((2.6, -1.6, 2.3)), Vector((3.0, 4.9, 0.8))):
    for dx in range(-6, 7, 2):
        for dz in range(-6, 7, 2):
            tg = P0 + Vector((0, dx * 0.003, dz * 0.003)); d = (tg - eye).normalized(); o = eye.copy(); seq = []
            for _ in range(6):
                ok, loc, nrm, idx, ob, mx = sc.ray_cast(dg, o, d, distance=20)
                if not ok: break
                seq.append([ob.name, [round(x, 4) for x in loc], round(nrm.dot(d), 2)])
                o = loc + d * 1e-4
            if seq and not seq[0][0].startswith(('FUS_', 'DOOR_')): R['rays'].append({'eye': list(eye), 'tg': [round(x, 4) for x in tg], 'seq': seq})
            elif len(seq) > 1 and seq[0][2] > 0: R['rays'].append({'eye': list(eye), 'tg': [round(x, 4) for x in tg], 'seq': seq})
# nearby objects
near = []
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render: continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(p[i] for p in bb) for i in range(3)]; hi = [max(p[i] for p in bb) for i in range(3)]
    if all(lo[i] - 0.03 <= P0[i] <= hi[i] + 0.03 for i in range(3)) and (o.name.startswith(('FUS', 'DOOR', 'EXT')) or o.users_collection[0].name.startswith('EXT')): near.append(o.name)
R['near'] = near
json.dump(R, open(OUT, 'w'), indent=1)
