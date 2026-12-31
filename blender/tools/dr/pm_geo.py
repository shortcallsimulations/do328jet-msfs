# Photo match: world-space edges of the door-area objects with the main door OPEN (frame 100), read-only.
#   blender -b <blend> --python pm_geo.py -- <out.npz>
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(100); dg = bpy.context.evaluated_depsgraph_get()
PRE = ('DOOR_Main', 'FUS_DoorFrameMain', 'CUT_DOOR_Main', 'GLASS_Cabin', 'FUS_DoorMain', 'DOOR_Seal')
A = {}; meta = {}
for o in D.objects:
    if o.type != 'MESH' or not o.name.startswith(PRE): continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = np.array(o.matrix_world)
    V = np.array([v.co[:] for v in me.vertices], float)
    if len(V): V = V @ M[:3, :3].T + M[:3, 3]
    E = np.array([e.vertices[:] for e in me.edges], np.int32).reshape(-1, 2)
    # boundary / sharp-ish edges: count faces per edge, and the face normals for a crease test
    fe = {}
    for p in me.polygons:
        for k in p.edge_keys: fe.setdefault(k, []).append(np.array(p.normal[:]))
    keep = []
    for i, (a, b) in enumerate(E):
        ns = fe.get((min(a, b), max(a, b)), [])
        if len(ns) != 2 or float(np.dot(ns[0], ns[1])) < 0.94: keep.append(i)
    ev.to_mesh_clear()
    A['V|' + o.name] = V.astype(np.float32); A['E|' + o.name] = E; A['K|' + o.name] = np.array(keep, np.int32)
    meta[o.name] = {'nv': len(V), 'ne': len(E), 'nkeep': len(keep), 'hide_render': o.hide_render, 'visible': o.visible_get(),
                    'scale': [round(x, 4) for x in o.matrix_world.to_scale()], 'parent': o.parent.name if o.parent else ''}
np.savez_compressed(OUT, **A); json.dump(meta, open(OUT[:-4] + '.json', 'w'), indent=1)
print('PM_GEO_DONE', len(meta))
