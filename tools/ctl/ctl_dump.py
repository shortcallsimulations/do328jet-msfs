# CONTROLS texture set - geometry dump for the cloud paint (paint_ctl.py; from tools\ytex\yk_dump.py).  Background, read only.
#   blender -b <ctl.blend> --python ctl_dump.py -- <out.npz>
# Occluders = every visible mesh whose world box comes within 6 cm of a set object (pedal housings, floor, columns, yokes ...), set flag 0.
# Frame 0, evaluated meshes, loop triangles.  Per triangle: world positions (3), corner normals (3, world), UV_TEX (3), object index,
# material name index, set flag (the face takes the YOKE set: no tex_slots, or its slot is listed).  Occluders (the yoke's buttons,
# the column boots, the floor / pedestal round the column foot) are dumped too, set flag 0, for the AO.  + each object's matrix_world.
import bpy, sys, json, numpy as np
out = sys.argv[sys.argv.index('--') + 1]
SET = [o.name for o in bpy.data.objects if 'texture set CONTROLS (' in str(o.get('tex_set_uv', ''))]
from mathutils import Vector
def wbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]; return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
SB = [wbox(bpy.data.objects[n]) for n in SET]; MG = 0.06
def near(o):
    lo, hi = wbox(o)
    return any(all(lo[i] <= b[1][i] + MG and hi[i] >= b[0][i] - MG for i in range(3)) for b in SB)
OCC = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in SET and not o.hide_render and 'Click' not in o.name
       and not o.name.startswith(('CUT', 'REF_', 'BAKE_', 'COLLISION', 'PrevCam')) and len(o.data.polygons) < 400000 and near(o)]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
P = []; N = []; U = []; OI = []; MI = []; SF = []; MATS = []; OBJS = []; MW = {}
for name in SET + OCC:
    o = bpy.data.objects[name]; oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    M = np.array(o.matrix_world); MW[name] = M.tolist(); OBJS.append(name); oi = len(OBJS) - 1
    nt = len(me.loop_triangles)
    vi = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', vi)
    li = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', li)
    pi = np.zeros(nt, np.int32); me.loop_triangles.foreach_get('polygon_index', pi)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cn = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    w = co @ M[:3, :3].T + M[:3, 3]; Nm = np.linalg.inv(M[:3, :3]).T
    wn = cn @ Nm.T; wn /= np.maximum(np.linalg.norm(wn, axis=1)[:, None], 1e-12)
    P.append(w[vi].reshape(-1, 3, 3)); N.append(wn[li].reshape(-1, 3, 3))
    uvl = me.uv_layers.get('UV_TEX')
    if uvl is not None:
        uv = np.zeros(len(me.loops) * 2); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); U.append(uv[li].reshape(-1, 3, 2))
    else: U.append(np.full((nt, 3, 2), -1.0))
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    mnames = [m.name if m else '' for m in me.materials]; gidx = []
    for mn in mnames:
        if mn not in MATS: MATS.append(mn)
        gidx.append(MATS.index(mn))
    gidx = np.array(gidx or [0]); MI.append(gidx[mi[pi]] if len(mnames) else np.zeros(nt, np.int32))
    sl = o.get('tex_slots'); sl = list(sl) if sl is not None else None
    if name in SET: SF.append(np.array([sl is None or (mnames[k] in sl) for k in mi[pi]], bool))
    else: SF.append(np.zeros(nt, bool))
    OI.append(np.full(nt, oi, np.int32)); oe.to_mesh_clear()
np.savez_compressed(out, P=np.concatenate(P).astype(np.float32), N=np.concatenate(N).astype(np.float32), U=np.concatenate(U).astype(np.float32),
                    OI=np.concatenate(OI), MI=np.concatenate(MI), SF=np.concatenate(SF))
json.dump({'objects': OBJS, 'materials': MATS, 'matrix_world': MW, 'src': bpy.data.filepath, 'tris': int(sum(len(x) for x in OI))}, open(out + '.json', 'w'), indent=1)
print('YK_DUMP ok', sum(len(x) for x in OI))
