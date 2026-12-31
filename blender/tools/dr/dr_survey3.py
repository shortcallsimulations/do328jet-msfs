# r3 survey (read-only): open-pose / stowed rail objects (parent, swap frames, materials, UVs, props) + triangles of everything near the
# main door at frame 100 (door open) for cloud ray casting.   blender -b <blend> --python dr_survey3.py -- <out.json> <tris.npz>
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TRI = a[0], a[1]
D = bpy.data; sc = bpy.context.scene; R = {'frame_range': [sc.frame_start, sc.frame_end]}
RAILS = ('DOOR_MainRails_L', 'DOOR_MainRailsStowed_L')
samp = {}
for fr in list(range(0, 131, 5)):
    sc.frame_set(fr)
    samp[fr] = {n: round(D.objects[n].matrix_world.to_scale()[0], 4) for n in RAILS}
    samp[fr]['door_rot'] = [round(x, 4) for x in D.objects['DOOR_Main_L'].matrix_world.to_euler()]
R['swap_samples'] = samp
for n in RAILS + ('DOOR_MainStairs_L', 'DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainFlipStep_L'):
    o = D.objects[n]; me = o.data
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    uvs = {}
    for uvl in me.uv_layers:
        uv = np.zeros(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        per = {}
        for k in np.unique(mi):
            li = [l for p in me.polygons if p.material_index == k for l in p.loop_indices]
            u = uv[li]; per[int(k)] = [round(float(x), 4) for x in (u[:, 0].min(), u[:, 1].min(), u[:, 0].max(), u[:, 1].max())]
        uvs[uvl.name] = per
    ad = o.animation_data
    R[n] = {'parent': o.parent.name if o.parent else '', 'parent_type': o.parent_type, 'nv': len(me.vertices), 'nf': len(me.polygons),
            'mesh': me.name, 'mesh_users': me.users, 'mats': [s.material.name if s.material else '' for s in o.material_slots],
            'mat_face_counts': {int(k): int((mi == k).sum()) for k in np.unique(mi)}, 'uv_layers': [u.name for u in me.uv_layers],
            'uv_active_render': [u.name for u in me.uv_layers if u.active_render], 'uv_bbox_per_mat': uvs,
            'props': {k: (v if isinstance(v, (int, float, str)) else str(list(v)) if hasattr(v, '__len__') else str(v)) for k, v in o.items()},
            'action': ad.action.name if ad and ad.action else '', 'drivers': len(ad.drivers) if ad else 0,
            'mpi_identity': all(abs(o.matrix_parent_inverse[i][j] - (1 if i == j else 0)) < 1e-6 for i in range(4) for j in range(4)),
            'smooth': bool(me.polygons[0].use_smooth) if len(me.polygons) else None,
            'attrs': [at.name for at in me.attributes]}
mats = set()
for n in RAILS + ('DOOR_MainStairs_L', 'DOOR_MainStructure_L'):
    for s in D.objects[n].material_slots:
        if s.material: mats.add(s.material.name)
R['materials'] = {}
for m in sorted(mats):
    mm = D.materials[m]; info = {'diffuse': [round(x, 3) for x in mm.diffuse_color], 'users': mm.users}
    if mm.use_nodes:
        bs = [nd for nd in mm.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED']
        if bs:
            b = bs[0]; info['base'] = [round(x, 3) for x in b.inputs['Base Color'].default_value]; info['metal'] = round(b.inputs['Metallic'].default_value, 3)
            info['rough'] = round(b.inputs['Roughness'].default_value, 3); info['base_linked'] = b.inputs['Base Color'].is_linked
        info['images'] = [nd.image.name for nd in mm.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image]
    R['materials'][m] = info
# triangles near the door at frame 100 (door open), everything renderable except the rails
sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
B0, B1 = np.array([0.2, 4.4, 0.4]), np.array([3.0, 6.6, 3.8]); T = []; L = []; names = []
for o in D.objects:
    if o.type != 'MESH' or o.name in RAILS or o.hide_render or o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder', 'CUT_')): continue
    if o.matrix_world.to_scale().length < 1e-4: continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    if not len(me.loop_triangles): ev.to_mesh_clear(); continue
    M = np.array(o.matrix_world); V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    t = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); ev.to_mesh_clear()
    P = V[t]; c = P.mean(1); k = np.all((c > B0) & (c < B1), 1)
    if k.sum() == 0: continue
    names.append(o.name); T.append(P[k].astype(np.float32)); L.append(np.full(k.sum(), len(names) - 1, np.int16))
np.savez_compressed(TRI, tri=np.concatenate(T), lab=np.concatenate(L), names=np.array(names))
R['tri_objects'] = {n: int((np.concatenate(L) == i).sum()) for i, n in enumerate(names)}
json.dump(R, open(OUT, 'w'), indent=1); print('SURVEY3_DONE', len(names))
