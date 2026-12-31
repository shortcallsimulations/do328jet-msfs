"""DO328JET - dump the cockpit's render-visible triangles (world coords, Blender axes) + materials to an npz for cloud analysis / GL renders.
Read-only on the .blend (nothing saved).  Box: |x| < 1.3, 2.5 < y < 4.9, 1.5 < z < 4.0 (triangle centroids).
Usage: blender -b <file.blend> --factory-startup --python dump_cock.py -- <out.npz>
npz: V (n,3) f32 world verts, T (m,3) i32 indices into V, M (m,) u16 material id, O (m,) u16 object id, mats / objs (json strings)
"""
import bpy, sys, json, time, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
t0 = time.time()
sc = bpy.context.scene; sc.frame_set(0); vl = bpy.context.view_layer; vl.update()
dg = bpy.context.evaluated_depsgraph_get()
BOX = np.array([[-1.3, 2.5, 1.5], [1.3, 4.9, 4.0]])
SKIP = ('REF_', 'CUT', 'SF_CUT', 'INT_EnvOccluder')
def col_ok(o):
    return all(not c.hide_render for c in o.users_collection)
mats, mat_id, objs = [], {}, []
Vs, Ts, Ms, Os = [], [], [], []
nv = 0
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or not col_ok(o) or o.name.startswith(SKIP): continue
    mw = np.array(o.matrix_world)
    c = np.array([mw @ np.array([*b, 1.0]) for b in o.bound_box])[:, :3]
    if (c.max(0) < BOX[0]).any() or (c.min(0) > BOX[1]).any(): continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles()
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    nt = len(me.loop_triangles); tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    mi = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', mi)
    cen = co[tri].mean(1); keep = ((cen > BOX[0]) & (cen < BOX[1])).all(1)
    if not keep.any(): oe.to_mesh_clear(); continue
    slots = []
    for s in o.material_slots:
        m = s.material; nm = m.name if m else '<none>'
        if nm not in mat_id:
            info = {'name': nm}
            if m:
                info['diffuse'] = list(m.diffuse_color); info['bfc'] = bool(m.use_backface_culling)
                info['blend'] = getattr(m, 'blend_method', '') or getattr(m, 'surface_render_method', '')
                try:
                    pb = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
                    info['base'] = list(pb.inputs['Base Color'].default_value); info['alpha'] = float(pb.inputs['Alpha'].default_value)
                    info['base_linked'] = pb.inputs['Base Color'].is_linked
                except Exception: pass
            mat_id[nm] = len(mats); mats.append(info)
        slots.append(mat_id[nm])
    if not slots:
        if '<none>' not in mat_id: mat_id['<none>'] = len(mats); mats.append({'name': '<none>'})
        slots = [mat_id['<none>']]
    mi = np.clip(mi, 0, len(slots) - 1); gm = np.array(slots)[mi]
    oid = len(objs); objs.append(o.name)
    Vs.append(co.astype(np.float32)); Ts.append(tri[keep] + nv); Ms.append(gm[keep].astype(np.uint16)); Os.append(np.full(int(keep.sum()), oid, np.uint16))
    nv += n; oe.to_mesh_clear()
V = np.concatenate(Vs); T = np.concatenate(Ts); M = np.concatenate(Ms); O = np.concatenate(Os)
np.savez_compressed(OUT, V=V, T=T, M=M, O=O, mats=json.dumps(mats), objs=json.dumps(objs))
print('DUMP ok objs %d tris %d verts %d  %.1fs' % (len(objs), len(T), len(V), time.time() - t0))
