# FUSELAGE texture-set triangles for the cloud rasteriser (2026-10-21): the 56 FUSELAGE-set objects at frame 0 exactly as
# _fus_painter_fbx.py writes them (world positions, loop triangles, UV_TEX), one npz.  Background on the main file, nothing saved.
#   usage: blender -b <main.blend> --python _fus_uvdump.py -- <out.npz>
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; bpy.context.scene.frame_set(0)
SET = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
names = [n for n in SET if n != 'DOOR_MainRails_L' and D.objects.get(n) is not None and D.objects[n].type == 'MESH']
P = []; UV = []; PART = []; MAT = []; mats = []
for k, n in enumerate(names):
    o = D.objects[n]; me = o.data; me.calc_loop_triangles()
    nv = len(me.vertices); co = np.empty(nv * 3, np.float64); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
    nt = len(me.loop_triangles); tv = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    tp = np.empty(nt, np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
    uvd = np.empty(len(me.loops) * 2, np.float64); me.uv_layers['UV_TEX'].data.foreach_get('uv', uvd); uvd = uvd.reshape(-1, 2)
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    mnames = [m.name if m else '' for m in me.materials] or ['']
    gm = []
    for mn in mnames:
        if mn not in mats: mats.append(mn)
        gm.append(mats.index(mn))
    P.append(W[tv].astype(np.float32)); UV.append(uvd[tl].astype(np.float32)); PART.append(np.full(nt, k, np.int16))
    MAT.append(np.array(gm, np.int16)[np.clip(mi[tp], 0, len(gm) - 1)])
np.savez_compressed(OUT, P=np.concatenate(P), UV=np.concatenate(UV), PART=np.concatenate(PART), MAT=np.concatenate(MAT),
                    names=np.array(names), mats=np.array(mats))
print('UVDUMP_DONE', OUT, sum(len(p) for p in P))
