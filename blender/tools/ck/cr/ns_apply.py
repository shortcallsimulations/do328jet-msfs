# DO328JET nose-shoulder REVIEW (2026-10-17): move FUS_Body's nose rings (and listed exterior parts) by the radial change of the fair
# nose surface (field file: Y, TH, ZC, R0 = live v0.66 radii, R1 = proposal).  Same field method as tools/winshape/apply_nose66.py, but
# ONLY the objects in NAMES move (cockpit / lining are NOT dragged along).  Backups <mesh>_pre_ns (fake user, first run only).
# exec with FIELD, NAMES, DRY.  Undo: UNDO=True restores the backups.
import bpy, json, numpy as np
from mathutils import Vector
FIELD = globals().get('FIELD', r"C:\dev\do328jet\blender\tools\ck\cr\_ns_field.json")
NAMES = list(globals().get('NAMES', ['FUS_Body']))
RIGID = set(globals().get('RIGID', []))
RIGID_OBJ = dict(globals().get('RIGID_OBJ', {}))   # name -> 'contact' | 'zmin': move the OBJECT (origin + mesh) by the field at its skin contact / lowest point       # moved as one piece by the field at their skin contact (|depth| < 15 mm)
DRY = globals().get('DRY', False); UNDO = globals().get('UNDO', False)
R = {'moved': {}, 'dry': DRY}
if UNDO:
    for n in NAMES:
        o = bpy.data.objects.get(n); b = bpy.data.meshes.get(o.data.name + '_pre_ns') if o else None
        if o and b:
            cur = o.data; o.data = b.copy(); o.data.name = cur.name + '_r'; R['moved'][n] = 'restored'
    result = R
else:
    F = json.load(open(FIELD))
    Y = np.array(F['Y']); TH = np.array(F['TH']); ZC = np.array(F['ZC']); R0 = np.array(F['R0']); R1 = np.array(F['R1'])
    def field(W):
        x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
        ok = (y > Y[0]) & (y < Y[-1])
        i = np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2); t = np.clip((y-Y[i])/(Y[i+1]-Y[i]), 0, 1)
        zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
        j = np.clip(np.searchsorted(TH, th)-1, 0, len(TH)-2); u = np.clip((th-TH[j])/(TH[j+1]-TH[j]), 0, 1)
        def bil(A): return (A[i, j]*(1-u)+A[i, j+1]*u)*(1-t)+(A[i+1, j]*(1-u)+A[i+1, j+1]*u)*t
        r0 = bil(R0); dr = np.where(ok, bil(R1)-r0, 0.0); depth = r-r0
        dr = np.where((depth > -0.13) & (depth < 0.10), dr, 0.0)
        e = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1)
        return dr[:, None]*e, dr, depth
    for n, mode in RIGID_OBJ.items():
        o = bpy.data.objects.get(n)
        if o is None: R['moved'][n] = 'missing'; continue
        me = o.data; co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        D, dr, depth = field(W)
        base_mode = mode.split('_')[0]
        sel = (W[:, 2] < W[:, 2].min()+0.02) if base_mode == 'zmin' else (np.abs(depth) < 0.015)
        if not sel.any(): sel = np.abs(depth) <= np.abs(depth).min()+0.005
        d = D[sel].mean(0)
        if mode.endswith('xproj'):          # keep STA / WL of the contact point (photo-placed from side views), move along X onto the new skin
            Pc = W[sel].mean(0); x, y, z = abs(Pc[0]), Pc[1], Pc[2]
            i = int(np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2)); t = (y-Y[i])/(Y[i+1]-Y[i]); zc = ZC[i]*(1-t)+ZC[i+1]*t
            def ring(RR): r = RR[i]*(1-t)+RR[i+1]*t; return r*np.sin(TH), zc+r*np.cos(TH)
            def x_at(RR):
                xs, zs = ring(RR); best = None
                for k in range(len(TH)-1):
                    if (zs[k]-z)*(zs[k+1]-z) <= 0 and zs[k] != zs[k+1]:
                        v = xs[k]+(z-zs[k])/(zs[k+1]-zs[k])*(xs[k+1]-xs[k]); best = v if best is None or v > best else best
                return best
            x0_, x1_ = x_at(R0), x_at(R1)
            d = np.array([np.sign(Pc[0])*((x1_ or x)-(x0_ or x)), 0.0, 0.0])
        if o.get('ns_loc0') is None: o['ns_loc0'] = list(o.location)
        if not DRY and o.parent is None: o.location = Vector(o['ns_loc0']) + Vector(d)
        R['moved'][n] = ['rigid_obj', [round(float(v)*1000, 1) for v in d], 'parent' if o.parent else '']
    for n in NAMES:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': R['moved'][n] = 'missing'; continue
        me = o.data
        if bpy.data.meshes.get(me.name + '_pre_ns') is None:
            b = me.copy(); b.name = me.name + '_pre_ns'; b.use_fake_user = True
        co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        D, dr, depth = field(W)
        if n in RIGID:
            base = np.abs(depth) < 0.015
            if not base.any(): base = np.abs(depth) <= np.abs(depth).min()+0.005
            D = np.repeat(D[base].mean(0)[None, :], len(D), 0); dr = np.repeat(dr[base].mean(), len(dr))
        Minv = np.linalg.inv(M[:3, :3]); co2 = co + D @ Minv.T
        if not DRY:
            me.vertices.foreach_set('co', co2.ravel()); me.update()
        R['moved'][n] = [int((np.abs(dr) > 5e-5).sum()), round(float(np.abs(dr).max())*1000, 1)]
    o['ns_field'] = FIELD
    bpy.context.view_layer.update()
    result = R
