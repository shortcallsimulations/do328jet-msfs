# v1.30 cockpit dump: every rendered mesh in the cockpit box (world triangles, material index, object tags) for the pano registration
#   blender -b <blend> --factory-startup --python _v130_dumpck.py -- <out.npz>
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
BOX = (-1.40, 1.40, 2.20, 5.40, 1.60, 3.80)
dg = bpy.context.evaluated_depsgraph_get(); out = {}; meta = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if o.name.startswith(('CAB_', 'EXT_', 'WING_', 'BAY_', 'CUT', 'NLG', 'MLG', 'ENG', 'EMP')): pass
    try: ev = o.evaluated_get(dg); me = ev.to_mesh()
    except Exception: continue
    try:
        n = len(me.vertices)
        if n == 0: continue
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
        inb = (co[:, 0] > BOX[0]) & (co[:, 0] < BOX[1]) & (co[:, 1] > BOX[2]) & (co[:, 1] < BOX[3]) & (co[:, 2] > BOX[4]) & (co[:, 2] < BOX[5])
        if not inb.any(): continue
        me.calc_loop_triangles(); nt = len(me.loop_triangles)
        if nt == 0: continue
        tri = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
        mi = np.empty(nt, np.int64); me.loop_triangles.foreach_get('material_index', mi)
        m = inb[tri].any(1)
        if not m.any(): continue
        out[o.name + '__T'] = co[tri[m]].astype(np.float32); out[o.name + '__mi'] = mi[m].astype(np.int16)
        tags = {k: (float(o[k]) if isinstance(o[k], (int, float)) else str(o[k])[:60]) for k in ('reg_dz', 'cr_dz', 'kind', 'part', 'panel') if k in o.keys()}
        meta[o.name] = {'mats': [x.name if x else None for x in me.materials], 'n': int(m.sum()), 'colls': [c_.name for c_ in o.users_collection],
                        'parent': o.parent.name if o.parent else None, 'tags': tags}
    finally:
        ev.to_mesh_clear()
np.savez_compressed(OUT, **out); json.dump(meta, open(OUT + '.json', 'w'))
print('DUMPCK', len(meta), sum(v['n'] for v in meta.values()))
