# background: dump evaluated meshes (world coords, loop triangles, polys, material names) of the named objects to an npz
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; names = a[1].split(',')
dg = bpy.context.evaluated_depsgraph_get(); out = {}; meta = {}
for n in names:
    o = bpy.data.objects.get(n)
    if o is None: meta[n] = 'missing'; continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); mw = np.array(o.matrix_world)
    co = np.array([v.co[:] for v in me.vertices], np.float64); co = co @ mw[:3, :3].T + mw[:3, 3]
    out[n + '__co'] = co.astype(np.float32); out[n + '__tri'] = np.array([t.vertices[:] for t in me.loop_triangles], np.int32)
    out[n + '__mi'] = np.array([t.material_index for t in me.loop_triangles], np.int32)
    pl = [list(p.vertices) for p in me.polygons]
    out[n + '__ps'] = np.array([len(p) for p in pl], np.int32); out[n + '__pv'] = np.array([i for p in pl for i in p], np.int32)
    out[n + '__pm'] = np.array([p.material_index for p in me.polygons], np.int32)
    meta[n] = {'mats': [m.name if m else None for m in me.materials], 'props': {k: str(o[k])[:60] for k in o.keys()}}
    oe.to_mesh_clear()
np.savez_compressed(OUT, **out); json.dump(meta, open(OUT + '.json', 'w'), indent=1); print('DUMP_OK')
