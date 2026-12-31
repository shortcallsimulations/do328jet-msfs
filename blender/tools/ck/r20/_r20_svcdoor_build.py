# DO328JET r20 - RH galley service door lowered 10 cm along the skin (the author 2026-10-24: "yes I would like the service door fixed").
#   Evidence: side-on photos (side shot.jpg, Right side door.jpg) put the door at WL ~1.70-3.12 (model 1.81-3.22, STA matches);
#   FCOM sill heights entrance 1108 / service 1117 mm (the two sills within 1 cm, model 8 cm apart); photo 20 + the author's inside photo:
#   the door opens at floor level (the cabin lining opening started 13 cm above the floor).
#   BACKGROUND on the main file, saves a COPY (never the main file):
#     blender -b <main.blend> --python _r20_svcdoor_build.py -- <out_copy.blend> <result.json> [arc_m]
#   The barrel at the door is a circle R 1.200 about (BL 0, WL 2.500) (fit residual 0.2 mm), so the move is a rotation about the
#   fuselage axis by dphi = arc / R (down = toward the belly):
#   * rigid: DOOR_Service_R (+ children lining, bracket, handle, lever), DOOR_ServiceArm_R, DOOR_ServiceArmFitting_R (base rotation in
#     delta_rotation_euler, location keys of the door_service clip rotated with handles), DET_RainGutter_SvcR, the body cutters
#     CUT_DOOR_Service_R / CUTP_DOOR_Service_R (mesh)
#   * FUS_Fuselage: every vertex rotated by dphi * w, w = 1 within 5 cm of the door outline, smoothstep to 0 at 25 cm beyond (both skin
#     layers + the reveal); outer-island UV_TEX loops get UV + F(sta, phi_new) - F(sta, phi_old) with F the island's own degree-4 fit
#     (residual 0.1 px rms at 4K) - the texture stays where it is on the aircraft; the door panel's outer loops the same (its UVs are in
#     the same projection, 0.12 px) -> the FUSELAGE maps need a re-bake round the door (Painter) before a deploy
#   * cabin: CUTC_Door_R2 top -arc, bottom to WL 1.735 (lining opening down to the floor); CAB_SignExitService (EXIT over the door) -arc
import bpy, bmesh, sys, json, math, hashlib, os, time
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUTB, RES = a[0], a[1]; ARC = float(a[2]) if len(a) > 2 else 0.10
R = {'main': bpy.data.filepath, 't0': time.strftime('%H:%M:%S'), 'arc': ARC}
try:
    if os.path.abspath(OUTB).lower() == os.path.abspath(bpy.data.filepath).lower(): raise SystemExit('refusing to overwrite the main file')
    D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); vl = bpy.context.view_layer
    XC, ZC, RAD = 0.0, 2.5, 1.2; SIDE = -1                       # RH side
    Y0, Y1, Z0, Z1 = 13.785, 14.425, 1.81, 3.22                 # door outline (DOOR_Service_R)
    MARG, BAND = 0.05, 0.25
    DPHI = ARC / RAD
    ALPHA = SIDE * DPHI                                         # rotation about +Y: RH side down = negative angle
    ROT = Matrix.Rotation(ALPHA, 4, 'Y'); C = Vector((XC, 0.0, ZC))
    TR = Matrix.Translation(C) @ ROT @ Matrix.Translation(-C)  # world rigid motion
    def phi_of(x, z): return math.atan2(z - ZC, (x - XC) * SIDE)
    PH0, PH1 = math.asin((Z0 - ZC) / RAD), math.asin((Z1 - ZC) / RAD)          # door outline on the circle
    def sstep(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    def weight(y, ph):
        dy = max(Y0 - MARG - y, 0.0, y - (Y1 + MARG)); da = RAD * max(PH0 - MARG / RAD - ph, 0.0, ph - (PH1 + MARG / RAD))
        return 1.0 - sstep(0.0, BAND, math.hypot(dy, da))
    # check the section really is the circle
    sk = D.objects['FUS_Fuselage']; Ms = sk.matrix_world.copy(); Msi = Ms.inverted()
    me = sk.data
    chk = [abs(math.hypot((Ms @ v.co).x - XC, (Ms @ v.co).z - ZC) - RAD) for v in me.vertices
           if 13.40 < (Ms @ v.co).y < 14.80 and (Ms @ v.co).x < -0.5 and math.hypot((Ms @ v.co).x - XC, (Ms @ v.co).z - ZC) > RAD - 0.004]
    R['outer_circle_dev_max'] = round(max(chk), 5) if chk else None
    if not chk or max(chk) > 0.006: raise RuntimeError('section is not the R 1.2 circle here')   # 4 mm = the opening lip bevel
    # ---- UV field fit on the outer island round the door
    uvl = me.uv_layers['UV_TEX']; UVB = (0.355, 0.43, 0.536, 0.692)
    def feats(yn, pn, deg=4): return np.stack([yn ** i * pn ** j for i in range(deg + 1) for j in range(deg + 1) if i + j <= deg], 1)
    Yf, Pf, Uf = [], [], []
    for p in me.polygons:
        c = Ms @ p.center
        if not (13.3 < c.y < 14.9 and c.x < 0): continue
        uvs = [uvl.data[li].uv for li in p.loop_indices]
        if not all(UVB[0] <= u.x <= UVB[1] and UVB[2] <= u.y <= UVB[3] for u in uvs): continue
        for li, vi in zip(p.loop_indices, p.vertices):
            w = Ms @ me.vertices[vi].co; Yf.append(w.y); Pf.append(phi_of(w.x, w.z)); Uf.append(tuple(uvl.data[li].uv))
    Yf = np.array(Yf); Pf = np.array(Pf); Uf = np.array(Uf); YM = float(Yf.mean())
    A = feats(Yf - YM, Pf); CU, *_ = np.linalg.lstsq(A, Uf[:, 0], rcond=None); CV, *_ = np.linalg.lstsq(A, Uf[:, 1], rcond=None)
    rr = np.c_[A @ CU - Uf[:, 0], A @ CV - Uf[:, 1]] * 4096
    R['uv_fit'] = {'n': len(Yf), 'rms_px4k': round(float(np.sqrt((rr ** 2).mean())), 3), 'max_px4k': round(float(np.abs(rr).max()), 3)}
    def F(y, ph):
        f = feats(np.array([y - YM]), np.array([ph])); return Vector(((f @ CU)[0], (f @ CV)[0]))
    def in_island(u): return UVB[0] - 0.002 <= u.x <= UVB[1] + 0.002 and UVB[2] - 0.002 <= u.y <= UVB[3] + 0.002
    # ---- skin
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); luv = bm.loops.layers.uv['UV_TEX']
    moved = 0; wmax = 0.0; old = {}
    for v in bm.verts:
        w0 = Ms @ v.co
        if w0.x > -0.3 or not (Y0 - MARG - BAND - 0.01 < w0.y < Y1 + MARG + BAND + 0.01): continue
        ph = phi_of(w0.x, w0.z); w = weight(w0.y, ph)
        if w <= 0.0: continue
        r_ = math.hypot(w0.x - XC, w0.z - ZC); ph2 = ph - DPHI * w
        w1 = Vector((XC + SIDE * r_ * math.cos(ph2), w0.y, ZC + r_ * math.sin(ph2)))
        old[v.index] = (w0.y, ph, ph2); v.co = Msi @ w1; moved += 1; wmax = max(wmax, w)
    nuv = 0
    for f in bm.faces:
        cf = Ms @ f.calc_center_median(); nf = (Ms.to_3x3() @ f.normal).normalized(); rad = Vector((cf.x - XC, 0.0, cf.z - ZC)).normalized()
        if nf.dot(rad) < 0.5: continue                             # outward skin faces only (not the reveal, not the inner layer)
        for l in f.loops:
            if l.vert.index in old and in_island(l[luv].uv):
                y, ph, ph2 = old[l.vert.index]; l[luv].uv = l[luv].uv + (F(y, ph2) - F(y, ph)); nuv += 1
    bm.to_mesh(me); me.update(); bm.free()
    R['skin'] = {'moved_verts': moved, 'uv_loops': nuv, 'w_max': round(wmax, 3)}
    # ---- door panel UVs (outer loops) before the object moves
    dr = D.objects['DOOR_Service_R']; Md = dr.matrix_world.copy(); dme = dr.data; duv = dme.uv_layers['UV_TEX']; nd = 0
    for p in dme.polygons:
        cf = Md @ p.center; nf = (Md.to_3x3() @ p.normal).normalized(); rad = Vector((cf.x - XC, 0.0, cf.z - ZC)).normalized()
        if nf.dot(rad) < 0.5: continue
        for li, vi in zip(p.loop_indices, p.vertices):
            u = duv.data[li].uv
            if not in_island(u): continue
            w0 = Md @ dme.vertices[vi].co; ph = phi_of(w0.x, w0.z)
            duv.data[li].uv = u + (F(w0.y, ph - DPHI) - F(w0.y, ph)); nd += 1
    R['door_uv_loops'] = nd
    # ---- rigid objects
    def fcurves(o):
        ad = o.animation_data; fcs = []
        if not ad or not ad.action: return fcs
        try: return list(ad.action.fcurves)
        except Exception: pass
        for lay in ad.action.layers:
            for st in lay.strips:
                cb = st.channelbag(ad.action_slot)
                if cb: fcs += list(cb.fcurves)
        return fcs
    RB = {}
    for n in ('DOOR_Service_R', 'DOOR_ServiceArm_R', 'DOOR_ServiceArmFitting_R', 'DET_RainGutter_SvcR'):
        o = D.objects[n]
        if o.parent is not None: raise RuntimeError(n + ' has a parent')
        if any(abs(x) > 1e-9 for x in o.delta_rotation_euler) or any(abs(x) > 1e-9 for x in o.delta_location): raise RuntimeError(n + ' has deltas')
        W0 = o.matrix_world.copy()
        fl = {fc.array_index: fc for fc in fcurves(o) if fc.data_path == 'location'}
        if fl:
            if sorted(fl) != [0, 1, 2]: raise RuntimeError(n + ' location fcurves incomplete')
            ks = [len(fl[i].keyframe_points) for i in range(3)]
            if len(set(ks)) != 1: raise RuntimeError(n + ' key counts differ')
            for k in range(ks[0]):
                kp = [fl[i].keyframe_points[k] for i in range(3)]
                if len({round(q.co[0], 4) for q in kp}) != 1: raise RuntimeError(n + ' key frames differ')
                P = Vector([q.co[1] for q in kp]); Pn = TR @ P; dlt = Pn - P
                for i in range(3):
                    q = kp[i]; q.co[1] += dlt[i]; q.handle_left[1] += dlt[i]; q.handle_right[1] += dlt[i]
            for i in range(3): fl[i].update()
        o.location = TR @ o.location
        o.rotation_mode = 'XYZ'; o.delta_rotation_euler = (0.0, ALPHA, 0.0)
        vl.update(); sc.frame_set(0); vl.update()
        err = (o.matrix_world - TR @ W0); RB[n] = {'keys': bool(fl), 'rest_err': round(max(abs(err[i][j]) for i in range(3) for j in range(4)), 7)}
    R['rigid'] = RB
    for n in ('CUT_DOOR_Service_R', 'CUTP_DOOR_Service_R'):
        o = D.objects[n]; Mo = o.matrix_world; Mi = Mo.inverted()
        for v in o.data.vertices: v.co = Mi @ (TR @ (Mo @ v.co))
        o.data.update()
    # ---- cabin
    o = D.objects['CUTC_Door_R2']; Mo = o.matrix_world; Mi = Mo.inverted(); zs = [(Mo @ v.co).z for v in o.data.vertices]; zt, zb = max(zs), min(zs)
    zb2, zt2 = 1.735, zt - ARC                                  # proportional: keeps the rounded corners
    for v in o.data.vertices:
        w = Mo @ v.co; w.z = zb2 + (w.z - zb) * (zt2 - zb2) / (zt - zb); v.co = Mi @ w
    o.data.update(); R['liner_cut'] = [round(zb, 3), round(zt, 3), '->', zb2, round(zt2, 3)]
    o = D.objects['CAB_SignExitService']; o.location.z -= ARC
    vl.update(); sc.frame_set(0); vl.update()
    # ---- report
    dv = [D.objects['DOOR_Service_R'].matrix_world @ v.co for v in D.objects['DOOR_Service_R'].data.vertices]
    R['door_after'] = {'y': [round(min(p.y for p in dv), 4), round(max(p.y for p in dv), 4)], 'z': [round(min(p.z for p in dv), 4), round(max(p.z for p in dv), 4)]}
    for n in ('DOOR_Service_R', 'DOOR_ServiceArm_R'):
        D.objects[n]['r20'] = 'service door lowered %.0f mm along the skin (rotation %.3f deg about the fuselage axis)' % (ARC * 1000, math.degrees(ALPHA))
    sk['r20'] = 'service door opening lowered %.0f mm (field w: 5 cm margin, 25 cm band); UV_TEX outer island re-mapped (texture static)' % (ARC * 1000)
    bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True, compress=True)
    R['saved'] = OUTB; R['md5'] = hashlib.md5(open(OUTB, 'rb').read()).hexdigest(); R['base_md5'] = hashlib.md5(open(bpy.data.filepath, 'rb').read()).hexdigest()
    R['ok'] = True; R['t1'] = time.strftime('%H:%M:%S')
    json.dump(R, open(RES, 'w'), indent=1); print('R20_BUILD_DONE')
except Exception:
    import traceback; R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]; json.dump(R, open(RES, 'w'), indent=1); raise
