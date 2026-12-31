# DO328JET v0.67 - EFB stow (the author 2026-10-14: 'for the efb stow we should click on the suction cup to hide and click on where it was to
# bring it back').  Per side: CKPT_EFB_<s> (tablet, its screen child rides along) and CKPT_EFBMount_<s> (suction-cup mount) become sim
# nodes (msfs_node) so the model XML can hide them (make_cfg efb_components, L:DO328_EFB_HIDE_<s>); CKPT_EFB_Stow_Click_<s> = an
# invisible box (M_OH_Click -> ASOBO_material_invisible + Collision): it stays clickable when the EFB is hidden, so the same spot hides
# and brings it back.  Idempotent; re-run after build_efb.
# v0.68c (the author: 'the click spot should just be the suction cup (above the iPad) Right now clicking on the iPad screen in the wrong spot
# can hide it'): the v0.67 box took every mount vertex within 45 mm of the glass (149 x 212 x 46 mm, both cups and the arm) and reached
# down over the top of the tablet.  Now it is the UPPER cup only (the cup material's vertices split into the two cups by height), 8 mm
# margin, from the cup's glass face to 10 mm inboard of the cup - all of it above the tablet's top edge.  Checks: no tablet vertex inside
# the box, and from the design eye (cameras.cfg eyepoint, mirrored for the F/O) the box projects above the tablet's top edge.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
R = {'made': [], 'nodes': [], 'warn': [], 'checks': {}}
mc = bpy.data.materials.get('M_OH_Click')
dg = bpy.context.evaluated_depsgraph_get()
gl = bpy.data.objects['GLASS_Cockpit']
EYE = {'L': Vector((0.436, 3.94, 3.08)), 'R': Vector((-0.436, 3.94, 3.08))}     # cameras.cfg captain design eye (BL, STA, WL); F/O mirrored
MARGIN, INB = 0.008, 0.010
def cup_verts(mnt):
    """world positions of the mount's suction-cup material (M_EFB_Cup*)"""
    ids = {i for i, m in enumerate(mnt.data.materials) if m and m.name.startswith('M_EFB_Cup')}
    vi = {v for p in mnt.data.polygons if p.material_index in ids for v in p.vertices}
    return np.array([tuple(mnt.matrix_world @ mnt.data.vertices[i].co) for i in sorted(vi)])
for sd, s in (('L', 1.0), ('R', -1.0)):
    efb = bpy.data.objects.get('CKPT_EFB_%s' % sd); mnt = bpy.data.objects.get('CKPT_EFBMount_%s' % sd)
    if efb is None or mnt is None: R['warn'].append('EFB %s missing' % sd); continue
    for o in (efb, mnt): o['msfs_node'] = 1; R['nodes'].append(o.name)
    C = cup_verts(mnt)
    if len(C) < 8: R['warn'].append('%s: cup material not found' % sd); continue
    # two cups: 2-means on height, the upper one is the one above the tablet
    lo, hi = C[:, 2].min(), C[:, 2].max(); c0, c1 = lo, hi
    for _ in range(20):
        a = np.abs(C[:, 2] - c0) <= np.abs(C[:, 2] - c1); c0, c1 = C[a, 2].mean(), C[~a, 2].mean()
    up = C[~a] if c1 > c0 else C[a]
    # glass normal at the upper cup: ray from its centroid outboard onto the side glass
    cc = Vector(up.mean(0)); ge = gl.evaluated_get(dg); Mi = ge.matrix_world.inverted()
    hit, loc, nrm, idx = ge.ray_cast(Mi @ (cc - Vector((s * 0.05, 0, 0))), (Mi.to_3x3() @ Vector((s, 0, 0))).normalized(), distance=0.4)
    if not hit: R['warn'].append('%s: glass not found' % sd); continue
    P = ge.matrix_world @ loc; n = (ge.matrix_world.to_3x3() @ nrm).normalized()
    if n.x * s < 0: n = -n                                                  # outboard
    u = Vector((0, 1, 0)); u = (u - n * u.dot(n)).normalized(); w = n.cross(u).normalized()
    if w.z < 0: w = -w                                                     # w up (the box is symmetric in u / w / n)
    fr = lambda X: ((X - np.array(P)) @ np.array(u), (X - np.array(P)) @ np.array(w), (X - np.array(P)) @ np.array(n))
    cu, cw, cd = fr(up)
    u0, u1, w0, w1 = cu.min() - MARGIN, cu.max() + MARGIN, cw.min() - MARGIN, cw.max() + MARGIN
    t0, t1 = cd.min() - INB, cd.max() + 0.001                               # 10 mm inboard of the cup to its glass face
    corners = [P + u * (u0, u1)[a_] + w * (w0, w1)[b] + n * (t0, t1)[c] for a_ in (0, 1) for b in (0, 1) for c in (0, 1)]
    bm = bmesh.new(); vs = {}
    for a_ in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                vs[(a_, b, c)] = bm.verts.new(P + u * (u0, u1)[a_] + w * (w0, w1)[b] + n * (t0, t1)[c])
    for q in (((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
              ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))):
        bm.faces.new([vs[k] for k in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    name = 'CKPT_EFB_Stow_Click_%s' % sd
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mc)
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data; old.data = me
        if om.users == 0: bpy.data.meshes.remove(om)
        ob = old
    else:
        ob = bpy.data.objects.new(name, me); mnt.users_collection[0].objects.link(ob)
    me.name = name; ob['msfs_node'] = 1; ob['tag'] = 'efb_stow_v0.68c'
    ob['detail'] = 'EFB %s stow click box (invisible) over the upper suction cup only: click hides / shows the EFB (L:DO328_EFB_HIDE_%s)' % (sd, sd)
    # ---- checks: tablet vertices inside the box; screen-space separation from the design eye
    T = np.array([tuple(efb.matrix_world @ v.co) for v in efb.data.vertices])
    for ch in efb.children:
        if ch.type == 'MESH': T = np.vstack([T, [tuple(ch.matrix_world @ v.co) for v in ch.data.vertices]])
    tu, tw, td = fr(T)
    inside = int(((tu > u0) & (tu < u1) & (tw > w0) & (tw < w1) & (td > t0) & (td < t1)).sum())
    E = EYE[sd]
    def elev(X):                                                            # angle above / below the eye's horizontal, deg
        d = np.array(X) - np.array(E); return np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    box_low = float(elev(np.array([tuple(c) for c in corners])).min()); tab_high = float(elev(T).max())
    R['checks'][sd] = dict(tablet_verts_in_box=inside, box_lowest_deg=round(box_low, 2), tablet_highest_deg=round(tab_high, 2),
                           clear_deg=round(box_low - tab_high, 2), upper_cup_wl=[round(float(up[:, 2].min()), 4), round(float(up[:, 2].max()), 4)],
                           tablet_top_wl=round(float(T[:, 2].max()), 4))
    R['made'].append(dict(name=name, size_mm=[round((u1 - u0) * 1000), round((w1 - w0) * 1000), round((t1 - t0) * 1000)],
                          centre=[round(v, 4) for v in (P + u * (u0 + u1) / 2 + w * (w0 + w1) / 2 + n * (t0 + t1) / 2)]))
bpy.context.view_layer.update()
result = R
