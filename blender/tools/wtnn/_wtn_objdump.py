# WINGS / TAIL / NACELLES texture sets: per-object triangle dump for the panel-line layout (2026-11-13).  Read-only on the open
# main file (frame 0, evaluated meshes = what the exporter writes), nothing saved.  Out: npz with P (n,3,3) world, UV (n,3,2) UV_TEX,
# OBJ (n) object index, MAT (n) material index, names, mats, SET (n) set index.
#   g = {'OUT': r'...\wtn_objdump.npz'}; exec(open(p).read(), g); result = g['RESULT']
import bpy, json, numpy as np
OUT = globals()['OUT']
TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
sc = bpy.context.scene; assert sc.frame_current == 0
dg = bpy.context.evaluated_depsgraph_get()
P, UV, OB, MT, ST = [], [], [], [], []; names = []; mats = []; sets = ['WINGS', 'TAIL', 'NACELLES']; R = {'objects': {}}
for si, S in enumerate(sets):
    for n in TS[S]['objects']:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH' or o.data.uv_layers.get('UV_TEX') is None: R['objects'][n] = 'skip'; continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
        uvl = me.uv_layers.get('UV_TEX')
        if uvl is None: oe.to_mesh_clear(); R['objects'][n] = 'no UV after eval'; continue
        nt = len(me.loop_triangles); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world, np.float64); cw = co @ M[:3, :3].T + M[:3, 3]
        lv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', lv); ll = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', ll)
        mi = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', mi)
        uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        oi = len(names); names.append(n)
        slot_m = []
        for ms in o.material_slots:
            mn = ms.material.name if ms.material else 'None'
            if mn not in mats: mats.append(mn)
            slot_m.append(mats.index(mn))
        slot_m = np.array(slot_m if slot_m else [0], np.int32)
        P.append(cw[lv].reshape(-1, 3, 3).astype(np.float32)); UV.append(uv[ll].reshape(-1, 3, 2)); OB.append(np.full(nt, oi, np.int16))
        MT.append(slot_m[np.clip(mi, 0, len(slot_m) - 1)].astype(np.int16)); ST.append(np.full(nt, si, np.int8))
        R['objects'][n] = nt; oe.to_mesh_clear()
np.savez_compressed(OUT, P=np.concatenate(P), UV=np.concatenate(UV), OBJ=np.concatenate(OB), MAT=np.concatenate(MT), SET=np.concatenate(ST),
                    names=np.array(names), mats=np.array(mats), sets=np.array(sets))
R['tris'] = int(sum(len(x) for x in OB)); R['n_obj'] = len(names); R['dirty'] = bpy.data.is_dirty
RESULT = R
