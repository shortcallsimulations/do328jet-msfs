# dump every rendered mesh near the cockpit windows (world-space triangles + material names) from a .blend, for the window-lining audit
#   blender -b <blend> --factory-startup --python _v128c_dumpwin.py -- <out.npz>
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
BOX = (-1.25, 1.25, 2.55, 4.70, 2.55, 3.55)
dg = bpy.context.evaluated_depsgraph_get(); out = {}; meta = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    try: ev = o.evaluated_get(dg); me = ev.to_mesh()
    except Exception: continue
    try:
        n = len(me.vertices)
        if n == 0: continue
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
        if not ((co[:, 0] > BOX[0]) & (co[:, 0] < BOX[1]) & (co[:, 1] > BOX[2]) & (co[:, 1] < BOX[3]) & (co[:, 2] > BOX[4]) & (co[:, 2] < BOX[5])).any(): continue
        me.calc_loop_triangles(); nt = len(me.loop_triangles)
        tri = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
        mi = np.empty(nt, np.int64); me.loop_triangles.foreach_get('material_index', mi)
        T = co[tri]; c = T.mean(1)
        m = (c[:, 0] > BOX[0]) & (c[:, 0] < BOX[1]) & (c[:, 1] > BOX[2]) & (c[:, 1] < BOX[3]) & (c[:, 2] > BOX[4]) & (c[:, 2] < BOX[5])
        if not m.any(): continue
        out[o.name + '__T'] = T[m].astype(np.float32); out[o.name + '__mi'] = mi[m].astype(np.int16)
        meta[o.name] = {'mats': [x.name if x else None for x in me.materials], 'n': int(m.sum()), 'colls': [c_.name for c_ in o.users_collection]}
    finally:
        ev.to_mesh_clear()
np.savez_compressed(OUT, **out); json.dump(meta, open(OUT + '.json', 'w'))
print('DUMPWIN', len(meta), sum(v['n'] for v in meta.values()))
