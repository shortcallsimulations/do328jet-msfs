# DO328JET cockpit junction REVIEW (2026-10-18): pull lifted cockpit vertices (['cr_dz'] meshes) that sit outside the fuselage inner
# wall (or within MARGIN of it) radially inward to MARGIN inside it.  Radial = from the nose polar axis (0, y, ZC(y)); the inner wall is
# the first FUS_Fuselage hit along that ray whose normal faces the axis.  Rays through the glazing (no hit) are skipped (cr_clip handles
# the glass).  Junction box only.  Backups <mesh>_pre_jn (fake user).  -> tools/ck/_jn_clip.json
import bpy, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MARGIN = globals().get('MARGIN', 0.002); BOX = globals().get('BOX', [[0.40, 2.95, 2.55], [0.95, 3.55, 3.00]]); DRY = globals().get('DRY', False)
SKIP = tuple(globals().get('SKIP', ['CKPT_GSCloseout']))
dg = bpy.context.evaluated_depsgraph_get()
sk = bpy.data.objects['FUS_Fuselage'].evaluated_get(dg); me = sk.to_mesh(); M = sk.matrix_world
V = [M @ v.co for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]; sk.to_mesh_clear()
bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)
Fd = json.load(open(r"C:\dev\do328jet\blender\tools\ck\cr\_ns4c_field.json")); Yf = np.array(Fd['Y']); ZC = np.array(Fd['ZC'])
R = {'moved': {}, 'dry': DRY}
lo = np.array(BOX[0]); hi = np.array(BOX[1])
for o in bpy.data.objects:
    if o.type != 'MESH' or o.get('cr_dz') is None or o.name.startswith(SKIP) or o.data is None or len(o.data.vertices) == 0: continue
    if o.hide_render and o.get('jn_hid') is not None: continue
    me = o.data; n = len(me.vertices); co = np.empty(n*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    A = np.array(o.matrix_world); W = co @ A[:3, :3].T + A[:3, 3]; ax = np.abs(W[:, 0])
    sel = np.where((ax >= lo[0]) & (ax <= hi[0]) & (W[:, 1] >= lo[1]) & (W[:, 1] <= hi[1]) & (W[:, 2] >= lo[2]) & (W[:, 2] <= hi[2]))[0]
    if len(sel) == 0: continue
    Ai = np.linalg.inv(A[:3, :3]); moved = 0; dmax = 0.0; new = co.copy()
    for i in sel:
        P = Vector(W[i]); zc = float(np.interp(P.y, Yf, ZC)); Ox = Vector((0.0, P.y, zc)); d = P - Ox; r = d.length
        if r < 1e-6: continue
        d.normalize(); loc, nrm, idx, dist = bvh.ray_cast(Ox, d, 3.0)
        # first hit facing the axis = inner wall
        k = 0
        while loc is not None and nrm.dot(d) > 0 and k < 4:
            loc, nrm, idx, dist2 = bvh.ray_cast(loc + d*1e-4, d, 3.0); dist = (loc - Ox).length if loc is not None else None; k += 1
        if loc is None: continue
        lim = dist - MARGIN
        if r > lim:
            Q = Ox + d*lim; dmax = max(dmax, r - lim); moved += 1
            new[i] = Ai @ (np.array(Q) - A[:3, 3])
    if moved:
        R['moved'][o.name] = [moved, round(dmax*1000, 1)]
        if not DRY:
            if bpy.data.meshes.get(me.name + '_pre_jn') is None:
                b = me.copy(); b.name = me.name + '_pre_jn'; b.use_fake_user = True
            if me.users > 1: o.data = me = me.copy()
            me.vertices.foreach_set('co', new.ravel()); me.update()
            o['jn_clip'] = moved
bpy.context.view_layer.update()
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\_jn_clip.json", 'w'))
result = R
