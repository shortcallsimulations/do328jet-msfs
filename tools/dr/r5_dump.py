# Main door r5 (hinge arms, step lights, gas strut, crank handle): READ-ONLY geometry dump of the r4 candidate for cloud design work.
#   blender -b <r4 candidate> --python r5_dump.py -- <out dir>
# Writes <out>/r5_dump.npz (closed-pose world meshes of every object near the doorway, cropped; DOOR_Main* in full) and
# <out>/r5_dump.json (object info, per-frame world matrices of DOOR_Main*, materials, modifiers, custom props).
import bpy, sys, os, json
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; O = D.objects
BOX = ((0.15, 2.6), (4.7, 6.3), (0.4, 3.8))                      # doorway + open stairs region (world, closed pose for fixed parts)
def inbox(P): return np.all((P[:, 0] >= BOX[0][0]) & (P[:, 0] <= BOX[0][1]) & (P[:, 1] >= BOX[1][0]) & (P[:, 1] <= BOX[1][1]) & (P[:, 2] >= BOX[2][0]) & (P[:, 2] <= BOX[2][1]))
def bbw(o):
    M = np.array(o.matrix_world); C = np.array([list(c) for c in o.bound_box]); W = C @ M[:3, :3].T + M[:3, 3]; return W.min(0), W.max(0)
sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
J = {'src': D.filepath, 'frame0': 0, 'objs': {}, 'mats': {}}; A = {}
for o in O:
    if o.type != 'MESH': continue
    door = o.name.startswith('DOOR_Main')
    lo, hi = bbw(o)
    if not door and (np.any(hi < [b[0] for b in BOX]) or np.any(lo > [b[1] for b in BOX])): continue
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    n = len(me.vertices)
    if n == 0: oe.to_mesh_clear(); continue
    co = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
    ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    inside = (W[:, 0] >= BOX[0][0]) & (W[:, 0] <= BOX[0][1]) & (W[:, 1] >= BOX[1][0]) & (W[:, 1] <= BOX[1][1]) & (W[:, 2] >= BOX[2][0]) & (W[:, 2] <= BOX[2][1])
    keep = np.ones(len(ls), bool) if door else np.array([inside[vi[s:s + t]].any() for s, t in zip(ls, lt)], bool)
    if not keep.any(): oe.to_mesh_clear(); continue
    idx = np.concatenate([vi[s:s + t] for s, t, k in zip(ls, lt, keep) if k]); L = lt[keep]
    used = np.unique(idx); remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used))
    A['V|' + o.name] = W[used].astype(np.float32); A['I|' + o.name] = remap[idx].astype(np.int32); A['L|' + o.name] = L; A['M|' + o.name] = mi[keep].astype(np.int16)
    A['W|' + o.name] = np.array(o.matrix_world, np.float64)
    if door: A['LV|' + o.name] = co.astype(np.float32)          # local (object) coords, all verts, same order as the full mesh
    if door: A['LI|' + o.name] = vi; A['LL|' + o.name] = lt; A['LM|' + o.name] = mi
    J['objs'][o.name] = {'parent': o.parent.name if o.parent else None, 'nverts_full': n, 'nfaces_kept': int(keep.sum()), 'cropped': not door,
                         'hide_render': o.hide_render, 'hide_viewport': o.hide_viewport, 'mats': [s.material.name if s.material else '' for s in o.material_slots],
                         'mods': [(m.type, m.name) for m in o.modifiers], 'props': {k: str(o[k])[:200] for k in o.keys()},
                         'colls': [c.name for c in o.users_collection], 'bb': [lo.tolist(), hi.tolist()],
                         'action': (o.animation_data.action.name if o.animation_data and o.animation_data.action else None)}
    oe.to_mesh_clear()
for o in O:
    if o.name in J['objs']:
        for s in o.material_slots:
            m = s.material
            if m and m.name not in J['mats']:
                J['mats'][m.name] = {'diffuse': list(m.diffuse_color), 'metallic': m.metallic, 'roughness': m.roughness,
                                     'props': {k: str(m[k])[:120] for k in m.keys()}}
DM = [o.name for o in O if o.name.startswith('DOOR_Main')]
MW = {n: [] for n in DM}
for f in range(101):
    sc.frame_set(f)
    for n in DM: MW[n].append(np.array(O[n].matrix_world).tolist())
sc.frame_set(0)
for n in DM: A['MW|' + n] = np.array(MW[n], np.float64)
J['actions'] = sorted(a_.name for a_ in D.actions if 'door_main' in a_.name.lower())
np.savez_compressed(os.path.join(OUT, 'r5_dump.npz'), **A)
json.dump(J, open(os.path.join(OUT, 'r5_dump.json'), 'w'), indent=1, default=str)
print('R5_DUMP_DONE', len(J['objs']))
