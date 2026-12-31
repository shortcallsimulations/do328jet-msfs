# LH cockpit side-wall photo overlay (2026-10-21, READ-ONLY, background on the main file, nothing saved).
# Dumps world-space triangles (evaluated meshes, frame 0) of every render-visible mesh whose bbox touches the LH side-wall region,
# with the per-triangle material colour (diffuse_color) + object id -> <out>.npz + <out>.json (object names / collections / bboxes).
# Seats (not tracks) and the captain EFB are flagged so the cloud rasteriser can hide them like _ck_shot.py.
#   usage: blender -b <main.blend> --python _sw_geom.py -- <out_prefix>
import bpy, sys, json, numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
BOX = ((-0.30, 1.30), (2.75, 5.30), (1.90, 3.60))
tris, cols, oid, names = [], [], [], []
for o in D.objects:
    if o.type != 'MESH' or o.hide_render: continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(v[k] for v in bb) for k in range(3)]; hi = [max(v[k] for v in bb) for k in range(3)]
    if any(hi[k] < BOX[k][0] or lo[k] > BOX[k][1] for k in range(3)): continue
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    if me is None or len(me.polygons) == 0:
        oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); n = len(me.loop_triangles)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    vi = np.empty(n * 3, np.int64); me.loop_triangles.foreach_get('vertices', vi); vi = vi.reshape(-1, 3)
    mi = np.empty(n, np.int64); me.loop_triangles.foreach_get('material_index', mi)
    pal = []
    for s in oe.material_slots:
        m = s.material; pal.append(tuple(m.diffuse_color)[:3] if m else (0.8, 0.8, 0.8))
    if not pal: pal = [(0.8, 0.8, 0.8)]
    pal = np.array(pal, np.float32); mi = np.clip(mi, 0, len(pal) - 1)
    tris.append(co[vi].astype(np.float32)); cols.append(pal[mi]); oid.append(np.full(n, len(names), np.int32))
    cn = [c.name for c in o.users_collection]
    seat = any(c.startswith('INT_') for c in cn) and o.name.startswith('CKPT_') and 'Seat' in o.name and 'Track' not in o.name
    efb = 'INT_EFB' in cn and '_L' in o.name
    names.append({'name': o.name, 'col': cn, 'n': n, 'lo': [round(x, 4) for x in lo], 'hi': [round(x, 4) for x in hi],
                  'hide': bool(seat or efb), 'mats': [s.material.name if s.material else None for s in oe.material_slots]})
    oe.to_mesh_clear()
np.savez_compressed(OUT + '.npz', tris=np.concatenate(tris), cols=np.concatenate(cols), oid=np.concatenate(oid))
json.dump(names, open(OUT + '.json', 'w'), indent=0)
print('SW_GEOM_DONE', len(names), sum(x['n'] for x in names))
