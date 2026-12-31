# DO328JET v0.66 - flatter side window (the author 2026-10-14: 'yes you should apply the flatter side window').
# Moves everything that sits on / behind the nose skin round the side window by the change of the fair nose surface
# (nose_surface.json v10 -> v0.66, candidate N of tools/winshape/fair66.py; field file tex/_nose66_field.json = polar radius of both
# surfaces on the rings STA 3.25-4.70).  Each vertex moves along the ring's polar radius by dr(STA, angle) of the skin point radially
# outward of it (a parallel shift: glass stays 10 mm in, lining keeps its gap).  FUS_Body's base vertices ARE the ring nodes -> exactly
# the new surface.  EFB mount + tablet move rigidly with the glass under the suction cups.  FUS_Barrel (quad nose) is rebuilt instead
# (build_fusquad NOSE + INSTALL).  Only objects with a vertex within -0.13 / +0.10 m of the skin are touched; dr == 0 outside
# STA 3.46-4.43 / WL 2.47-3.32.  Undo = revert the .blend (the on-disk file is v0.66 before this step).
import bpy, json, numpy as np
from mathutils import Vector
F = json.load(open(globals().get('FIELD', r"C:\dev\do328jet\blender\tex\_nose66_field.json")))
Y = np.array(F['Y']); TH = np.array(F['TH']); ZC = np.array(F['ZC']); R0 = np.array(F['R0']); R1 = np.array(F['R1'])
DRY = globals().get('DRY', False)
def field(W):
    x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
    ok = (y > Y[0]) & (y < Y[-1]) & (x > 0.2)
    i = np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2); t = np.clip((y-Y[i])/(Y[i+1]-Y[i]), 0, 1)
    zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
    j = np.clip(np.searchsorted(TH, th)-1, 0, len(TH)-2); u = np.clip((th-TH[j])/(TH[j+1]-TH[j]), 0, 1)
    def bil(A): return (A[i, j]*(1-u)+A[i, j+1]*u)*(1-t)+(A[i+1, j]*(1-u)+A[i+1, j+1]*u)*t
    r0 = bil(R0); dr = np.where(ok, bil(R1)-r0, 0.0); depth = r-r0
    dr = np.where((depth > -0.13) & (depth < 0.10), dr, 0.0)
    e = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    return dr[:, None]*e, dr, depth
SKIP = ('CUT', 'BAKE_', 'REF_', '_', 'FUS_Barrel')
RIGID = {'CKPT_EFBMount_L': ['CKPT_EFB_L'], 'CKPT_EFBMount_R': ['CKPT_EFB_R']}
R = {'moved': {}, 'rigid': {}, 'shape_keys': [], 'dry': DRY}
def world_co(me, mw):
    co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(mw); return co, co @ M[:3, :3].T + M[:3, 3], M
def move_mesh(me, mw, tag):
    co, W, M = world_co(me, mw); D, dr, _ = field(W)
    if np.abs(dr).max() < 5e-5: return
    Minv = np.linalg.inv(M[:3, :3]); co2 = co + D @ Minv.T
    if me.shape_keys: R['shape_keys'].append(me.name)
    if not DRY:
        me.vertices.foreach_set('co', co2.ravel()); me.update()
        if me.shape_keys:
            for kb in me.shape_keys.key_blocks:
                k = np.empty(len(kb.data)*3); kb.data.foreach_get('co', k); k = k.reshape(-1, 3); kb.data.foreach_set('co', (k + D @ Minv.T).ravel())
    R['moved'][tag] = [int((np.abs(dr) > 5e-5).sum()), round(float(np.abs(dr).max())*1000, 1)]
done = set()
rigid_all = set(RIGID) | {c for v in RIGID.values() for c in v}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith(SKIP) or o.name in rigid_all or o.data is None: continue
    if o.data.name in done or len(o.data.vertices) == 0: continue
    if o.parent and o.parent.name in rigid_all: continue
    done.add(o.data.name); move_mesh(o.data, o.matrix_world, o.name)
# lining sources (fake-user meshes restored by liner_relief / liner_earcut) in CKPT_Liner's frame
lin = bpy.data.objects['CKPT_Liner']
for mn in ('CKPT_Liner__src', 'CKPT_Liner__src_prerelief'):
    me = bpy.data.meshes.get(mn)
    if me and mn not in done: done.add(mn); move_mesh(me, lin.matrix_world, mn)
# EFB: rigid with the glass under the suction cups
for mn, kids in RIGID.items():
    m = bpy.data.objects.get(mn)
    if m is None: continue
    co, W, M = world_co(m.data, m.matrix_world); D, dr, depth = field(W)
    sel = depth > np.percentile(depth, 95)                      # the cup faces on the glass
    d = Vector(D[sel].mean(0))
    R['rigid'][mn] = [round(v*1000, 1) for v in d]
    if not DRY:
        for n in [mn]+kids:
            ob = bpy.data.objects.get(n)
            if ob and ob.parent is None: ob.location = ob.location + d
bpy.context.view_layer.update()
result = R
