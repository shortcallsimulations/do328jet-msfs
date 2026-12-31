# Mesh health sweep - triangle budget (BACKGROUND on the main, read only): per rendered mesh object at frame 0 (evaluated = with
# modifiers): triangles, surface area, bounding-box size, triangles per m2, share of tiny triangles (< 1 mm2), shortest-edge median,
# collection / parent; exterior vs interior by the export collections the object sits in (as the exporter's scene split: the INT_ /
# CKPT_ / CAB_ / OH_ / BAG_ / PED_ ... names go to the interior).
#   blender -b <main> --python mh_tris.py -- <out.json>
import bpy, sys, json, time, traceback
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1]
R = {'t0': time.strftime('%H:%M:%S'), 'objects': {}}
try:
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        try:
            me.calc_loop_triangles(); nt = len(me.loop_triangles)
            if nt == 0: continue
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(ev.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
            tv = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
            P = co[tv]; ar = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
            el = np.linalg.norm(P - np.roll(P, 1, axis=1), axis=2).min(1)
            lo = co.min(0); hi = co.max(0); A = float(ar.sum())
            mats = sorted({m.name for m in me.materials if m})
            R['objects'][o.name] = {'tris': int(nt), 'area_m2': round(A, 5), 'size_m': round(float(np.linalg.norm(hi - lo)), 4),
                                    'tris_per_m2': round(nt / max(A, 1e-9), 1), 'tiny_frac': round(float((ar < 1e-6).mean()), 3),
                                    'min_edge_med_mm': round(float(np.median(el)) * 1000, 2), 'colls': sorted(c.name for c in o.users_collection),
                                    'parent': o.parent.name if o.parent else None, 'mats': mats[:6], 'nmats': len(mats),
                                    'center': np.round((lo + hi) / 2, 3).tolist(), 'mods': [m.type for m in o.modifiers]}
        finally:
            ev.to_mesh_clear()
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S'); json.dump(R, open(OUT, 'w'), indent=0); print('MH_TRIS', R.get('ok'), len(R['objects']))
