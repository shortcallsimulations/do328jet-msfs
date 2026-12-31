# DO328JET v0.67 - EFB stow (the author 2026-10-14: 'for the efb stow we should click on the suction cup to hide and click on where it was to
# bring it back').  Per side: CKPT_EFB_<s> (tablet, its screen child rides along) and CKPT_EFBMount_<s> (suction-cup mount) become sim
# nodes (msfs_node) so the model XML can hide them (make_cfg efb_components, L:DO328_EFB_HIDE_<s>); CKPT_EFB_Stow_Click_<s> = an
# invisible box (M_OH_Click -> ASOBO_material_invisible + Collision) over the two suction cups, from the glass's inner face 45 mm into
# the cockpit: it stays clickable when the EFB is hidden, so the same spot hides and brings it back.  Idempotent; re-run after build_efb.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
R = {'made': [], 'nodes': [], 'warn': []}
mc = bpy.data.materials.get('M_OH_Click')
dg = bpy.context.evaluated_depsgraph_get()
gl = bpy.data.objects['GLASS_Cockpit']
for sd, s in (('L', 1.0), ('R', -1.0)):
    efb = bpy.data.objects.get('CKPT_EFB_%s' % sd); mnt = bpy.data.objects.get('CKPT_EFBMount_%s' % sd)
    if efb is None or mnt is None: R['warn'].append('EFB %s missing' % sd); continue
    for o in (efb, mnt): o['msfs_node'] = 1; R['nodes'].append(o.name)
    W = np.array([mnt.matrix_world @ v.co for v in mnt.data.vertices])
    # glass normal at the cups: ray from the mount centroid outboard onto the side glass
    c0 = Vector(W.mean(0)); ge = gl.evaluated_get(dg); Mi = ge.matrix_world.inverted()
    hit, loc, nrm, idx = ge.ray_cast(Mi @ c0, (Mi.to_3x3() @ Vector((s, 0, 0))).normalized(), distance=0.3)
    if not hit: R['warn'].append('%s: glass not found' % sd); continue
    P = ge.matrix_world @ loc; n = (ge.matrix_world.to_3x3() @ nrm).normalized()
    if n.x*s < 0: n = -n                                                    # outboard
    d = (W - np.array(P)) @ np.array(n)                                     # 0 at the glass face hit, negative inboard
    cup = W[d > d.max()-0.045]                                              # the two cups (90 mm dia, on the glass)
    u = Vector((0, 1, 0)); u = (u - n*u.dot(n)).normalized(); w = n.cross(u).normalized()
    cu = (cup - np.array(P)) @ np.array(u); cw = (cup - np.array(P)) @ np.array(w)
    m = 0.010
    u0, u1, w0, w1 = cu.min()-m, cu.max()+m, cw.min()-m, cw.max()+m
    t0, t1 = d.max()-0.045, d.max()+0.001                                   # from 45 mm inboard to the cups' glass faces
    bm = bmesh.new(); vs = {}
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                p = P + u*(u0, u1)[a] + w*(w0, w1)[b] + n*(t0, t1)[c]; vs[(a, b, c)] = bm.verts.new(p)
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
    me.name = name; ob['msfs_node'] = 1; ob['tag'] = 'efb_stow_v0.67'
    ob['detail'] = 'EFB %s stow click box (invisible) over the suction cups: click hides / shows the EFB (L:DO328_EFB_HIDE_%s)' % (sd, sd)
    R['made'].append(dict(name=name, size_mm=[round((u1-u0)*1000), round((w1-w0)*1000), round((t1-t0)*1000)], centre=[round(v, 4) for v in (P + u*(u0+u1)/2 + w*(w0+w1)/2 + n*(t0+t1)/2)]))
bpy.context.view_layer.update()
result = R
