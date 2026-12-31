# v2: + material per triangle.  BAKE_Panels detail triangles on the FUSELAGE set (world, frame 0) for the cloud footprint mask.  Background on main, nothing saved.
#   usage: blender -b <main.blend> --python _bake_detail_dump.py -- <out.npz>
import bpy, sys, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1]; bpy.context.scene.frame_set(0)
DETAIL = ['BAKE_FairingSeams', 'BAKE_FairingPanels', 'BAKE_TopFairingSeams', 'BAKE_TailCone', 'BAKE_RadAlt']
T = []; K = []; MT = []; MN = []; dg = bpy.context.evaluated_depsgraph_get()
for k, n in enumerate(DETAIL):
    o = bpy.data.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
    tv = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tp = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    mn = [m.name if m else '' for m in me.materials] or ['']
    gm = []
    for x in mn:
        if x not in MN: MN.append(x)
        gm.append(MN.index(x))
    MT.append(np.array(gm, np.int16)[np.clip(mi[tp], 0, len(gm) - 1)])
    T.append(W[tv].astype(np.float32)); K.append(np.full(len(tv), k, np.int16)); oe.to_mesh_clear()
np.savez_compressed(OUT, T=np.concatenate(T), K=np.concatenate(K), M=np.concatenate(MT), mats=np.array(MN), names=np.array(DETAIL)); print('DETAIL_DUMP_DONE')
