# Pillar study: dump every render-visible triangle near the A-post feet (both sides) with object / material ids (read-only).
#   blender -b <file.blend> --python pst_dump2.py -- <out.npz> [x0:x1,y0:y1,z0:z1]  (|BL|, STA, WL box)
import bpy, sys, json, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
BOX = tuple(tuple(map(float, s.split(":"))) for s in a[1].split(",")) if len(a) > 1 else ((0.40, 1.20), (2.85, 4.10), (2.40, 3.25))   # "x0:x1,y0:y1,z0:z1"
tris, oid, mid, onames, mnames, info = [], [], [], [], [], {}
for o in D.objects:
    if o.type != 'MESH' or o.hide_render: continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [abs(v.x) for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    xmn = 0 if min(v.x for v in bb) < 0 < max(v.x for v in bb) else min(xs)
    if xmn > BOX[0][1] or max(xs) < BOX[0][0] or min(ys) > BOX[1][1] or max(ys) < BOX[1][0] or min(zs) > BOX[2][1] or max(zs) < BOX[2][0]: continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    me.calc_loop_triangles(); n = len(me.loop_triangles)
    if n == 0: oe.to_mesh_clear(); continue
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    vi = np.empty(n * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', vi); vi = vi.reshape(-1, 3)
    mi = np.empty(n, dtype=np.int64); me.loop_triangles.foreach_get('material_index', mi)
    T = co[vi]; c = T.mean(1)
    k = (np.abs(c[:, 0]) >= BOX[0][0]) & (np.abs(c[:, 0]) <= BOX[0][1]) & (c[:, 1] >= BOX[1][0]) & (c[:, 1] <= BOX[1][1]) & (c[:, 2] >= BOX[2][0]) & (c[:, 2] <= BOX[2][1])
    if k.any():
        j = len(onames); onames.append(o.name)
        ms = [s.material.name if s.material else '' for s in o.material_slots] or ['']
        mids = []
        for m in ms:
            if m not in mnames: mnames.append(m)
            mids.append(mnames.index(m))
        mi = np.clip(mi[k], 0, len(mids) - 1)
        tris.append(T[k]); oid.append(np.full(int(k.sum()), j)); mid.append(np.array(mids)[mi])
        info[o.name] = {'n': int(k.sum()), 'coll': [cc.name for cc in o.users_collection], 'parent': o.parent.name if o.parent else None,
                        'bbmin': list(map(float, T[k].reshape(-1, 3).min(0))), 'bbmax': list(map(float, T[k].reshape(-1, 3).max(0)))}
    oe.to_mesh_clear()
np.savez_compressed(OUT, tris=np.concatenate(tris).astype(np.float32), oid=np.concatenate(oid), mid=np.concatenate(mid))
json.dump({'objects': onames, 'materials': mnames, 'info': info, 'file': D.filepath}, open(OUT.replace('.npz', '.json'), 'w'), indent=0)
print('PST_DUMP_DONE', len(onames), sum(len(t) for t in tris))
