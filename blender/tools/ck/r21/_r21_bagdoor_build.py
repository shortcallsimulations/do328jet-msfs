# DO328JET r21 - LH aft baggage door lowered along the skin (the author 2026-10-24 on pm_audit/26_cargo_door_overlay: "Yes you can lower
#   to the green outline. Going for as accurate as possible").
#   Evidence: two LH photos (Left Side.jpg, low left.jpg; homographies from the LH window centres + main door + LH exit, rms 1.1 / 1.3 px)
#   put the door at WL ~1.66-1.68 to 3.28-3.31 (model 1.88-3.47); STA matches within ~5 cm.  arc = least squares on the mean top /
#   bottom heights of the moved outline (0.2975 m along the skin, residual 6 mm).
#   BACKGROUND on the r20 review copy, saves another COPY:
#     blender -b <r20 copy.blend> --python _r21_bagdoor_build.py -- <out_copy.blend> <result.json> [arc_m]
#   Aft of the wing the section tapers (R 1.19 at STA 14.8 -> 1.03 at 16.4) and its centre rises, so the move is a SLIDE ALONG THE SKIN
#   about a centre line (x, z linear in y from per-station circle fits): (y, r, phi) -> (y, r + Rs(y, phi') - Rs(y, phi), phi'),
#   phi' = phi - w * dphi(y), dphi(y) = arc / Rs(y, door mid phi); Rs = the outer skin radius, a (y, phi) polynomial fitted to the
#   skin outside the door (rms 0.3 mm) - every point keeps its offset from the skin, so the skin shape is unchanged and only the opening
#   moves.  Weight w = wy(y) * wphi(y, phi) * wr(r):
#     wy   1 from 5 cm fwd of the door to 5 cm aft, C1 ramp to 0 at STA 14.92 (the window at 14.73 stays) and 16.92;
#     wphi 1 from 5 cm below the door to 5 cm above, C1 ramp to 0 at phi -88 / +88 deg (the LH UV island ends on the crown / belly
#          centre line, so the island seams never move);
#     wr   1 outside r 0.85, 0 inside 0.70 (interior parts near the axis stay).
#   * FUS_Fuselage: every vertex (both skin layers + reveals); outer LH-island UV_TEX loops get UV + F(y, phi') - F(y, phi), F = the
#     island's own (y, phi) fit -> the texture stays where it is on the aircraft (the FUSELAGE maps need the Painter re-bake).
#   * the same field on CAB_Frames, BAG_Lining, BAG_Ceiling, BAG_Jamb (frame stubs, compartment lining and jamb follow the opening).
#   * rigid door group: DOOR_Baggage_L (+ children liner / handle / lever / arm bracket), DOOR_BaggageArm_L, DOOR_BaggageArmFitting_L,
#     DET_RainGutter_BagL - best-fit rigid motion (Kabsch) of the door panel onto its slid position (delta_rotation_euler + location /
#     location keys of the door_baggage clips, arm rotation keys unchanged), then each vertex corrected onto its slid position (mm);
#     cutters CUT_DOOR_Baggage_L / CUTP_DOOR_Baggage_L moved rigidly.
#   * BAG_DoorSill (new): the door bottom is now ~21 cm below the compartment floor - a sill face just inboard of the closed door from
#     the new opening bottom up to the floor top (lower and upper floor), with a threshold strip over the floor edge.
import bpy, bmesh, sys, json, math, hashlib, os, time
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUTB, RES = a[0], a[1]; ARC = float(a[2]) if len(a) > 2 else 0.2975
R_ = {'base': bpy.data.filepath, 't0': time.strftime('%H:%M:%S'), 'arc': ARC}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
try:
    if os.path.abspath(OUTB).lower() == os.path.abspath(bpy.data.filepath).lower(): raise SystemExit('refusing to overwrite the open file')
    if 'dev\\do328jet_model' in bpy.data.filepath.lower(): raise SystemExit('run this on the r20 review copy, not the main file')
    R_['base_md5'] = md5f(bpy.data.filepath)
    D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); vl = bpy.context.view_layer
    # ------------------------------------------------------------------ centre line + skin radius model
    PX, PZ = (0.02605684, -0.36608484), (0.0582289, 1.63567752)      # per-station circle centres (non-door stations), linear in y
    def cen(y): return PX[0] * y + PX[1], PZ[0] * y + PZ[1]
    def cyl(p):
        xc, zc = cen(p[1]); return p[1], math.hypot(p[0] - xc, p[2] - zc), math.atan2(p[2] - zc, p[0] - xc)
    def from_cyl(y, r, ph):
        xc, zc = cen(y); return Vector((xc + r * math.cos(ph), y, zc + r * math.sin(ph)))
    sk = D.objects['FUS_Fuselage']; Ms = sk.matrix_world.copy(); Msi = Ms.inverted(); me = sk.data; M3 = Ms.to_3x3()
    dr = D.objects['DOOR_Baggage_L']; Md0 = dr.matrix_world.copy()
    # door outline = boundary of the door panel's outward faces
    def outward(cw, nw):
        xc, zc = cen(cw.y); rad = Vector((cw.x - xc, 0.0, cw.z - zc)).normalized(); return nw.dot(rad) > 0.5
    dsel = [p for p in dr.data.polygons if outward(Md0 @ p.center, (Md0.to_3x3() @ p.normal).normalized())]
    ec = {}
    for p in dsel:
        for k in p.edge_keys: ec[k] = ec.get(k, 0) + 1
    ov = sorted({i for k, n in ec.items() if n == 1 for i in k})
    OL = np.array([tuple(Md0 @ dr.data.vertices[i].co) for i in ov])
    if len(OL) < 40: raise RuntimeError('door outline not found (%d points)' % len(OL))
    R_['door_before'] = {'y': [round(float(OL[:, 1].min()), 4), round(float(OL[:, 1].max()), 4)], 'z': [round(float(OL[:, 2].min()), 4), round(float(OL[:, 2].max()), 4)]}
    Y0, Y1 = float(OL[:, 1].min()), float(OL[:, 1].max())
    OC = np.array([cyl(p) for p in OL])                               # (y, r, phi)
    zb, zt = OL[:, 2].min(), OL[:, 2].max()
    bot, top = OL[:, 2] < zb + 0.0006, OL[:, 2] > zt - 0.0006
    PB = np.polyfit(OC[bot, 0], OC[bot, 2], 1); PT = np.polyfit(OC[top, 0], OC[top, 2], 1)
    # skin outer vertices away from the door (fit set)
    outer_f = []
    for p in me.polygons:
        cw = Ms @ p.center
        if 14.0 < cw.y < 18.0 and cw.x > -0.6 and outward(cw, (M3 @ p.normal).normalized()): outer_f.append(p.index)
    ovs = {i for fi in outer_f for i in me.polygons[fi].vertices}
    pts = np.array([tuple(Ms @ me.vertices[i].co) for i in ovs])
    dmin = np.full(len(pts), 9.0)
    for q in OL: dmin = np.minimum(dmin, np.linalg.norm(pts - q, axis=1))
    ins = (pts[:, 1] > Y0 - 0.03) & (pts[:, 1] < Y1 + 0.03) & (pts[:, 2] > zb - 0.02) & (pts[:, 2] < zt + 0.02) & (pts[:, 0] > 0.3)
    pts = pts[(dmin > 0.04) & ~ins]
    C3 = np.array([cyl(p) for p in pts]); m = (C3[:, 0] > 14.7) & (C3[:, 0] < 17.0) & (np.abs(C3[:, 2]) < math.radians(100)); C3 = C3[m]
    YM, YS, DY, DP = 15.85, 1.2, 5, 8
    def feats(y, ph): return np.stack([((y - YM) / YS) ** i * ph ** j for i in range(DY + 1) for j in range(DP + 1)], 1)
    A = feats(C3[:, 0], C3[:, 2]); keep = np.ones(len(C3), bool)
    for it in range(3):
        CR, *_ = np.linalg.lstsq(A[keep], C3[keep, 1], rcond=None); res = A @ CR - C3[:, 1]
        keep = np.abs(res) < max(0.004, 3 * res[keep].std())
    R_['rs_fit'] = {'n': int(len(C3)), 'kept': int(keep.sum()), 'rms_mm': round(float(res[keep].std()) * 1000, 3), 'max_mm': round(float(np.abs(res[keep]).max()) * 1000, 3)}
    if res[keep].std() > 0.0008 or keep.sum() < 0.98 * len(C3): raise RuntimeError('skin radius model poor: %s' % R_['rs_fit'])
    def Rs(y, ph): return float(feats(np.array([y]), np.array([ph])) @ CR)
    # ------------------------------------------------------------------ the slide field
    MARG = 0.05; YF, YA = 14.92, 16.92; PLO, PHI = math.radians(-88.0), math.radians(88.0)
    def ramp(t):
        e = 0.2; t = min(1.0, max(0.0, t)); v = 1.0 / (1.0 - e)
        if t < e: return 0.5 * v * t * t / e
        if t > 1.0 - e: return 1.0 - 0.5 * v * (1.0 - t) ** 2 / e
        return 0.5 * v * e + v * (t - e)
    def wgt(y, r, ph):
        if not (YF < y < YA) or not (PLO < ph < PHI): return 0.0
        if y < Y0 - MARG: wy = ramp((y - YF) / (Y0 - MARG - YF))
        elif y > Y1 + MARG: wy = ramp((YA - y) / (YA - Y1 - MARG))
        else: wy = 1.0
        pb = float(np.polyval(PB, y)) - MARG / 1.1; pt = float(np.polyval(PT, y)) + MARG / 1.1
        if ph < pb: wp = ramp((ph - PLO) / (pb - PLO))
        elif ph > pt: wp = ramp((PHI - ph) / (PHI - pt))
        else: wp = 1.0
        wr = ramp((r - 0.70) / 0.15)
        return wy * wp * wr
    def dphi(y):
        pm = 0.5 * (float(np.polyval(PB, y)) + float(np.polyval(PT, y))); return ARC / Rs(y, pm)
    def slide(p, w=None):
        y, r, ph = cyl(p)
        if w is None: w = wgt(y, r, ph)
        if w <= 0.0: return None, y, ph, ph, 0.0
        ph2 = ph - w * dphi(y); r2 = r + Rs(y, ph2) - Rs(y, ph)
        return from_cyl(y, r2, ph2), y, ph, ph2, w
    # compression / stretch check along phi at the door's mid station (worst case of the C1 ramps)
    yc = 0.5 * (Y0 + Y1); ss = []
    for k in range(1, 176):
        p0, p1 = math.radians(-88 + k - 1), math.radians(-88 + k)
        q0 = p0 - wgt(yc, 1.1, p0) * dphi(yc); q1 = p1 - wgt(yc, 1.1, p1) * dphi(yc); ss.append((q1 - q0) / (p1 - p0))
    R_['phi_scale_min_max'] = [round(min(ss), 3), round(max(ss), 3)]
    if min(ss) < 0.4: raise RuntimeError('field folds the skin: %s' % R_['phi_scale_min_max'])
    # ------------------------------------------------------------------ UV fit (outer LH island) before anything moves
    uvl = me.uv_layers['UV_TEX']; UVB = (0.5996, 0.7889, 0.7903, 0.9671)
    def in_island(u): return UVB[0] - 0.002 <= u[0] <= UVB[1] + 0.002 and UVB[2] - 0.002 <= u[1] <= UVB[3] + 0.002
    Yf, Pf, Uf = [], [], []
    for fi in outer_f:
        p = me.polygons[fi]; cw = Ms @ p.center
        if not (14.8 < cw.y < 17.0 and cw.x > 0.0): continue
        uvs = [tuple(uvl.data[li].uv) for li in p.loop_indices]
        if not all(in_island(u) for u in uvs): continue
        for li, vi in zip(p.loop_indices, p.vertices):
            y, r, ph = cyl(Ms @ me.vertices[vi].co); Yf.append(y); Pf.append(ph); Uf.append(tuple(uvl.data[li].uv))
    Yf, Pf, Uf = np.array(Yf), np.array(Pf), np.array(Uf)
    UD, UP = 5, 8
    def ufeats(y, ph): return np.stack([((y - YM) / YS) ** i * ph ** j for i in range(UD + 1) for j in range(UP + 1)], 1)
    AU = ufeats(Yf, Pf); CU, *_ = np.linalg.lstsq(AU, Uf[:, 0], rcond=None); CV, *_ = np.linalg.lstsq(AU, Uf[:, 1], rcond=None)
    rr = np.c_[AU @ CU - Uf[:, 0], AU @ CV - Uf[:, 1]] * 4096
    R_['uv_fit'] = {'n': int(len(Yf)), 'rms_px4k': round(float(np.sqrt((rr ** 2).mean())), 3), 'max_px4k': round(float(np.abs(rr).max()), 3)}
    if R_['uv_fit']['rms_px4k'] > 0.5: raise RuntimeError('UV island fit poor: %s' % R_['uv_fit'])
    def FU(y, ph):
        f = ufeats(np.array([y]), np.array([ph])); return Vector((float(f @ CU), float(f @ CV)))
    # ------------------------------------------------------------------ door group: slid targets (w = 1) + rigid fit
    GROUP_ROOTS = ['DOOR_Baggage_L', 'DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L', 'DET_RainGutter_BagL']
    group = []
    for n in GROUP_ROOTS:
        o = D.objects[n]
        if o.parent is not None: raise RuntimeError(n + ' has a parent')
        if any(abs(x) > 1e-9 for x in o.delta_rotation_euler) or any(abs(x) > 1e-9 for x in o.delta_location): raise RuntimeError(n + ' has deltas')
        group.append(o); group += [c for c in o.children_recursive if c.type == 'MESH']
    W0 = {o.name: o.matrix_world.copy() for o in group}
    TGT = {}
    for o in group:
        Wo = W0[o.name]; TGT[o.name] = [slide(Wo @ v.co, 1.0)[0] for v in o.data.vertices]
    X = np.array([tuple(Md0 @ v.co) for v in dr.data.vertices]); Yt = np.array([tuple(q) for q in TGT['DOOR_Baggage_L']])
    Xc, Yc = X.mean(0), Yt.mean(0); H = (X - Xc).T @ (Yt - Yc); U_, S_, Vt = np.linalg.svd(H)
    d_ = np.sign(np.linalg.det(Vt.T @ U_.T)); Rr = Vt.T @ np.diag([1.0, 1.0, d_]) @ U_.T; tt = Yc - Rr @ Xc
    TR = Matrix(((Rr[0, 0], Rr[0, 1], Rr[0, 2], tt[0]), (Rr[1, 0], Rr[1, 1], Rr[1, 2], tt[1]), (Rr[2, 0], Rr[2, 1], Rr[2, 2], tt[2]), (0, 0, 0, 1)))
    fitres = np.linalg.norm((X @ Rr.T + tt) - Yt, axis=1)
    rot = TR.to_quaternion(); ax, ang = rot.to_axis_angle()
    R_['rigid'] = {'angle_deg': round(math.degrees(ang), 4), 'axis': [round(c, 4) for c in ax], 't': [round(float(c), 4) for c in tt],
                   'door_fit_res_mm': {'rms': round(float(np.sqrt((fitres ** 2).mean())) * 1000, 2), 'max': round(float(fitres.max()) * 1000, 2)}}
    if fitres.max() > 0.02: raise RuntimeError('door is not near-rigid under the slide: %s' % R_['rigid'])
    # ------------------------------------------------------------------ skin
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); luv = bm.loops.layers.uv['UV_TEX']
    old = {}; moved = 0; wmax = 0.0; disp = 0.0; newco = {}
    for v in bm.verts:
        w0 = Ms @ v.co
        if w0.x < -0.3 or not (YF - 0.01 < w0.y < YA + 0.01): continue
        q, y, ph, ph2, w = slide(w0)
        if q is None: continue
        old[v.index] = (y, ph, ph2); disp = max(disp, (q - w0).length); newco[v.index] = Msi @ q; moved += 1; wmax = max(wmax, w)
    bm.normal_update(); nb = {f.index: f.normal.copy() for f in bm.faces if any(v.index in old for v in f.verts)}
    for v in bm.verts:
        if v.index in newco: v.co = newco[v.index]
    bm.normal_update(); bm.faces.ensure_lookup_table()
    flips = sum(1 for fi, n0 in nb.items() if bm.faces[fi].normal.dot(n0) < 0.0)
    R_['skin_face_normal_turn_max_deg'] = round(max(math.degrees(bm.faces[fi].normal.angle(n0, 0.0)) for fi, n0 in nb.items()), 2)
    nuv = 0
    for f in bm.faces:
        cf = Ms @ f.calc_center_median()
        if cf.x < -0.05 or not outward(cf, (M3 @ f.normal).normalized()): continue     # after the move: still outward (shape kept)
        for l in f.loops:
            if l.vert.index in old and in_island(tuple(l[luv].uv)):
                y, ph, ph2 = old[l.vert.index]; l[luv].uv = l[luv].uv + (FU(y, ph2) - FU(y, ph)); nuv += 1
    bm.to_mesh(me); me.update(); bm.free()
    R_['skin'] = {'moved_verts': moved, 'uv_loops': nuv, 'w_max': round(wmax, 3), 'max_disp_m': round(disp, 4), 'flipped_faces': flips}
    if flips: raise RuntimeError('%d skin faces flipped' % flips)
    # ------------------------------------------------------------------ interior parts that follow the field
    FLD = {}
    for n in ('CAB_Frames', 'BAG_Lining', 'BAG_Ceiling', 'BAG_Jamb'):
        o = D.objects[n]; Mo = o.matrix_world.copy(); Mi = Mo.inverted(); k = 0
        for v in o.data.vertices:
            w0 = Mo @ v.co
            if w0.x < -0.3 or not (YF - 0.01 < w0.y < YA + 0.01): continue
            q = slide(w0)[0]
            if q is None: continue
            v.co = Mi @ q; k += 1
        o.data.update(); FLD[n] = k
    R_['field_objects'] = FLD
    # ------------------------------------------------------------------ door UVs (before the object moves)
    #   every loop of the panel's outer AND edge faces whose UV is in the LH island (r21b uvdump: the edge faces left behind at the
    #   old place shared texels with the skin that now covers it - 120 texels at 2K)
    duv = dr.data.uv_layers['UV_TEX']; nd = 0
    for p in dr.data.polygons:
        cw = Md0 @ p.center; nw = (Md0.to_3x3() @ p.normal).normalized(); xc, zc = cen(cw.y)
        if nw.dot(Vector((cw.x - xc, 0.0, cw.z - zc)).normalized()) < -0.5: continue          # inner face
        for li, vi in zip(p.loop_indices, p.vertices):
            u = tuple(duv.data[li].uv)
            if not in_island(u): continue
            y, r, ph = cyl(Md0 @ dr.data.vertices[vi].co); ph2 = cyl(TGT['DOOR_Baggage_L'][vi])[2]
            duv.data[li].uv = Vector(u) + (FU(y, ph2) - FU(y, ph)); nd += 1
    R_['door_uv_loops'] = nd
    # ------------------------------------------------------------------ r20 follow-up: DOOR_Service_R edge faces
    #   r20 re-mapped only the service door's outward faces (n.rad >= 0.5 about BL 0 / WL 2.5); its edge faces kept their UVs at the
    #   door's old place (57 texels at 2K shared with the skin).  r20 motion: rotation -0.10 / 1.2 rad about (BL 0, WL 2.5), RH side.
    sv = D.objects['DOOR_Service_R']; Mv = sv.matrix_world.copy(); svu = sv.data.uv_layers['UV_TEX']
    XC2, ZC2, SIDE2, DPHI2 = 0.0, 2.5, -1, 0.10 / 1.2; UVB2 = (0.355, 0.43, 0.536, 0.692)
    def phi2(x, z): return math.atan2(z - ZC2, (x - XC2) * SIDE2)
    def in2(u): return UVB2[0] - 0.002 <= u[0] <= UVB2[1] + 0.002 and UVB2[2] - 0.002 <= u[1] <= UVB2[3] + 0.002
    Y2, P2, U2 = [], [], []; uvl2 = me.uv_layers['UV_TEX']
    for p in me.polygons:                                         # the RH island's own (STA, phi) projection, as r20 fitted it
        cw = Ms @ p.center
        if not (13.3 < cw.y < 14.9 and cw.x < 0): continue
        nw = (M3 @ p.normal).normalized()
        if nw.dot(Vector((cw.x - XC2, 0.0, cw.z - ZC2)).normalized()) < 0.5: continue
        uvs = [tuple(uvl2.data[li].uv) for li in p.loop_indices]
        if not all(in2(u) for u in uvs): continue
        for k_, vi in enumerate(p.vertices):
            w_ = Ms @ me.vertices[vi].co; Y2.append(w_.y); P2.append(phi2(w_.x, w_.z)); U2.append(uvs[k_])
    Y2, P2, U2 = np.array(Y2), np.array(P2), np.array(U2); YM2 = float(Y2.mean())
    def f2(yn, pn): return np.stack([yn ** i * pn ** j for i in range(5) for j in range(5) if i + j <= 4], 1)
    A2 = f2(Y2 - YM2, P2); C2U, *_ = np.linalg.lstsq(A2, U2[:, 0], rcond=None); C2V, *_ = np.linalg.lstsq(A2, U2[:, 1], rcond=None)
    r2_ = np.c_[A2 @ C2U - U2[:, 0], A2 @ C2V - U2[:, 1]] * 4096
    R_['svc_uv_fit'] = {'n': int(len(Y2)), 'rms_px4k': round(float(np.sqrt((r2_ ** 2).mean())), 3)}
    if R_['svc_uv_fit']['rms_px4k'] > 0.5: raise RuntimeError('service-door island fit poor %s' % R_['svc_uv_fit'])
    def F2(y, ph):
        f = f2(np.array([y - YM2]), np.array([ph])); return Vector((float(f @ C2U), float(f @ C2V)))
    ns = 0
    for p in sv.data.polygons:
        cw = Mv @ p.center; nw = (Mv.to_3x3() @ p.normal).normalized(); dt_ = nw.dot(Vector((cw.x - XC2, 0.0, cw.z - ZC2)).normalized())
        if dt_ >= 0.5 or dt_ < -0.5: continue                     # outward faces were done in r20; inner faces have their own UVs
        for li, vi in zip(p.loop_indices, p.vertices):
            u = tuple(svu.data[li].uv)
            if not in2(u): continue
            w_ = Mv @ sv.data.vertices[vi].co; ph = phi2(w_.x, w_.z)
            svu.data[li].uv = Vector(u) + (F2(w_.y, ph) - F2(w_.y, ph + DPHI2)); ns += 1
    R_['svc_edge_uv_loops'] = ns
    # ------------------------------------------------------------------ rigid move of the roots (keys + delta rotation)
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
    eul = TR.to_3x3().to_euler('XYZ'); RB = {}
    for n in GROUP_ROOTS:
        o = D.objects[n]
        if o.rotation_mode != 'XYZ': raise RuntimeError(n + ' rotation mode ' + o.rotation_mode)
        fl = {fc.array_index: fc for fc in fcurves(o) if fc.data_path == 'location'}
        interp = sorted({kp.interpolation for fc in fl.values() for kp in fc.keyframe_points})
        if fl:
            if sorted(fl) != [0, 1, 2]: raise RuntimeError(n + ' location fcurves incomplete')
            ks = [len(fl[i].keyframe_points) for i in range(3)]
            if len(set(ks)) != 1: raise RuntimeError(n + ' key counts differ')
            for k in range(ks[0]):
                kp = [fl[i].keyframe_points[k] for i in range(3)]
                if len({round(q.co[0], 4) for q in kp}) != 1: raise RuntimeError(n + ' key frames differ')
                P = Vector([q.co[1] for q in kp]); dl = (TR @ P) - P
                for i in range(3):
                    q = kp[i]; q.co[1] += dl[i]; q.handle_left[1] += dl[i]; q.handle_right[1] += dl[i]
            for i in range(3): fl[i].update()
        o.location = TR @ o.location
        o.delta_rotation_euler = eul
        RB[n] = {'keys': bool(fl), 'interp': interp}
    vl.update(); sc.frame_set(0); vl.update()
    for o in group:
        err = o.matrix_world - TR @ W0[o.name]
        RB.setdefault(o.name, {})['rest_err'] = round(max(abs(err[i][j]) for i in range(3) for j in range(4)), 7)
        if RB[o.name]['rest_err'] > 1e-4: raise RuntimeError(o.name + ' rigid move mismatch %s' % RB[o.name]['rest_err'])
    # ------------------------------------------------------------------ per-vertex correction onto the slid positions
    #   (the arm and its fitting stay rigid - mechanism parts turning about their own pivots; the skin-flush parts are corrected)
    corr = {}; RIGID_ONLY = ('DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L')
    for o in group:
        Wi = o.matrix_world.inverted(); cmax = 0.0
        for v, q in zip(o.data.vertices, TGT[o.name]):
            n_ = Wi @ q; cmax = max(cmax, (n_ - v.co).length)
            if o.name not in RIGID_ONLY: v.co = n_
        o.data.update(); corr[o.name] = round(cmax * 1000, 2) if o.name not in RIGID_ONLY else 'rigid (would be %.1f)' % (cmax * 1000)
    R_['vertex_corr_mm'] = corr
    for n in ('CUT_DOOR_Baggage_L', 'CUTP_DOOR_Baggage_L'):
        o = D.objects[n]; Mo = o.matrix_world; Mi = Mo.inverted()
        for v in o.data.vertices: v.co = Mi @ (TR @ (Mo @ v.co))
        o.data.update()
    vl.update(); sc.frame_set(0); vl.update()
    # ------------------------------------------------------------------ door after
    Md = dr.matrix_world
    OL2 = np.array([tuple(Md @ dr.data.vertices[i].co) for i in ov])
    R_['door_after'] = {'y': [round(float(OL2[:, 1].min()), 4), round(float(OL2[:, 1].max()), 4)], 'z': [round(float(OL2[:, 2].min()), 4), round(float(OL2[:, 2].max()), 4)],
                        'bottom_edge_z': [round(float(OL2[bot, 2].min()), 4), round(float(OL2[bot, 2].max()), 4), round(float(OL2[bot, 2].mean()), 4)],
                        'top_edge_z': [round(float(OL2[top, 2].min()), 4), round(float(OL2[top, 2].max()), 4), round(float(OL2[top, 2].mean()), 4)]}
    json.dump({'DOOR_Baggage_L': [[round(float(c), 4) for c in p] for p in OL2]}, open(os.path.splitext(RES)[0] + '_outline.json', 'w'))
    # ------------------------------------------------------------------ sill (BAG_DoorSill)
    fl_ = D.objects['BAG_Floor']; Mf = fl_.matrix_world; FV = np.array([tuple(Mf @ v.co) for v in fl_.data.vertices])
    low = FV[(FV[:, 2] < 1.95) & (FV[:, 0] > 0.3)]; YSTEP = float(low[:, 1].max())          # riser foot = aft end of the lower floor
    low = low[low[:, 1] < YSTEP - 0.05]; upp = FV[(FV[:, 2] > 2.1) & (FV[:, 2] < 2.3) & (FV[:, 0] > 0.3) & (FV[:, 1] > YSTEP + 0.05) & (FV[:, 1] < 16.6)]
    HL, HU = float(low[:, 2].max()), float(upp[:, 2].max())
    if not (1.88 < HL < 1.91 and 2.20 < HU < 2.24): raise RuntimeError('floor heights unexpected %.4f %.4f' % (HL, HU))
    R_['floor'] = {'lower_top_before': round(HL, 4), 'upper_top': round(HU, 4), 'step_y': round(YSTEP, 4)}
    # ------------------------------------------------------------------ lower compartment floor dropped to the door sill
    #   the author's walk-round frames (2026-10-24): the lower floor runs out to the door at sill level, a ~10-12 cm metal sill face below
    #   it down to the opening's bottom edge (FCOM cargo sill = entrance + 83 mm ~ WL 1.81).  Lower floor top 1.897 -> FLOOR_TOP.
    #   Every moved point keeps its depth below the skin (mirrored LH skin model on the RH): the narrower section lower down pulls the
    #   floor edges / wall corners in exactly as far as needed, so they still meet the lining.
    FLOOR_TOP = 1.79; DZ = HL - FLOOR_TOP
    def keep_depth(x, y, z, z2):
        sg = 1.0 if x >= 0 else -1.0; ax = abs(x)
        y_, r0, p0 = cyl((ax, y, z)); d0 = Rs(y, p0) - r0
        y_, r1, p1 = cyl((ax, y, z2))
        if Rs(y, p1) - r1 >= d0 - 1e-5: return x
        xc, zc = cen(y); ax2 = ax
        for it in range(4):
            rt = Rs(y, p1) - d0; q = rt * rt - (z2 - zc) ** 2
            if q <= 0: break
            ax2 = xc + math.sqrt(q); p1 = math.atan2(z2 - zc, ax2 - xc)
        return sg * ax2
    FD = {}
    def drop_scaled(o, sel):
        # lower the selected vertices by DZ; per side (x >= 0 / x < 0) the outermost vertex within +-3 cm of each station keeps its
        # depth below the skin (keep_depth); every vertex is scaled about BL 0 by that station's factor (smooth in STA, interpolated)
        Mo = o.matrix_world; Mi = Mo.inverted(); idx = []; P = []
        for v in o.data.vertices:
            w0 = Mo @ v.co
            if sel(w0): idx.append(v.index); P.append(tuple(w0))
        P = np.array(P); yg = np.arange(P[:, 1].min() - 0.01, P[:, 1].max() + 0.02, 0.01); SG = {1: [], -1: []}
        for sd in (1, -1):
            for y in yg:
                m = (np.abs(P[:, 1] - y) < 0.03) & ((P[:, 0] >= 0) if sd > 0 else (P[:, 0] < 0))
                if not m.any() or np.abs(P[m, 0]).max() < 0.05: SG[sd].append(1.0); continue
                k = np.nonzero(m)[0][np.argmax(np.abs(P[m, 0]))]; x, y_, z = P[k]
                SG[sd].append(min(1.0, abs(keep_depth(x, y_, z, z - DZ)) / abs(x)))
        smin = 1.0
        for i, (x, y, z) in zip(idx, P):
            f = float(np.interp(y, yg, SG[1 if x >= 0 else -1])); smin = min(smin, f)
            o.data.vertices[i].co = Mi @ Vector((x * f, y, z - DZ))
        o.data.update(); return {'moved': len(idx), 'min_scale': round(smin, 4)}
    FD['BAG_Floor'] = drop_scaled(fl_, lambda w: w.z < 1.95 and w.y < YSTEP + 0.02)
    FD['BAG_Walls_fwd_bottom'] = drop_scaled(D.objects['BAG_Walls'], lambda w: w.y < 15.42 and w.z < 1.91)
    def wz(z, z0, z1):                                            # 1 below z0, smooth to 0 at z1
        t = min(1.0, max(0.0, (z - z0) / (z1 - z0))); return 1.0 - t * t * (3 - 2 * t)
    o = D.objects['BAG_Lining']; Mo = o.matrix_world; Mi = Mo.inverted(); k = 0
    for v in o.data.vertices:                                     # RH lining slides down along itself to the new floor
        w0 = Mo @ v.co
        if not (w0.x < -0.3 and w0.y < YSTEP + 0.02 and w0.z < 2.20): continue
        w = wz(w0.z, 1.90, 2.20)
        if w <= 0: continue
        y_, r0, p0 = cyl((-w0.x, w0.y, w0.z)); xc, zc = cen(w0.y); z2 = w0.z - DZ * w; p1 = p0; r1 = r0
        for it in range(4):
            p1 = math.asin(max(-1.0, min(1.0, (z2 - zc) / r1)))
            r1 = r0 + Rs(w0.y, p1) - Rs(w0.y, p0)
        v.co = Mi @ Vector((-(xc + r1 * math.cos(p1)), w0.y, zc + r1 * math.sin(p1))); k += 1
    o.data.update(); FD['BAG_Lining_RH_lower'] = k
    o = D.objects['BAG_Nets']; Mo = o.matrix_world; Mi = Mo.inverted(); k = 0
    for v in o.data.vertices:                                     # fwd nets: bottom anchors down to the floor
        w0 = Mo @ v.co
        if w0.y < 15.42 and w0.z < 2.30:
            w = wz(w0.z, 1.92, 2.30)
            if w > 0: v.co = Mi @ Vector((w0.x, w0.y, w0.z - DZ * w)); k += 1
    o.data.update(); FD['BAG_Nets_fwd'] = k
    vl.update()
    FV = np.array([tuple(Mf @ v.co) for v in fl_.data.vertices]); low = FV[(FV[:, 2] < 1.85) & (FV[:, 0] > 0.3) & (FV[:, 1] < YSTEP - 0.05)]
    HL = float(low[:, 2].max()); FD['lower_top_after'] = round(HL, 4); FD['dz'] = round(DZ, 4)
    if abs(HL - FLOOR_TOP) > 0.002: raise RuntimeError('floor drop check %.4f' % HL)
    R_['floor_drop'] = FD
    # depth of the closed door (panel + liner) in the lower part, measured from the skin surface
    dep = 0.0
    for o in group:
        if o.name not in ('DOOR_Baggage_L', 'DOOR_BaggageLiner_L'): continue
        Mo = o.matrix_world
        for v in o.data.vertices:
            p = Mo @ v.co
            if p.z > HU + 0.05: continue
            y, r, ph = cyl(p); dep = max(dep, Rs(y, ph) - r)
    DS = dep + 0.008; TH = 0.006
    R_['sill'] = {'door_depth_mm': round(dep * 1000, 1), 'face_depth_mm': round(DS * 1000, 1)}
    # bottom of the new opening (phi) per station from the moved outline
    OC2 = np.array([cyl(p) for p in OL2]); PB2 = np.polyfit(OC2[bot, 0], OC2[bot, 2], 1)
    sbm = bmesh.new(); vmap = {}
    def face_patch(ya, yb, hz):
        ny = max(2, int(round((yb - ya) / 0.02)) + 1); nph = 12; rows_o, rows_i = [], []
        for iy in range(ny):
            y = ya + (yb - ya) * iy / (ny - 1)
            p0 = float(np.polyval(PB2, y)) - 0.035
            p1 = p0
            for it in range(6):                       # phi where the face (r = Rs - DS) reaches the floor top
                xc, zc = cen(y); r_ = Rs(y, p1) - DS; p1 = math.asin(max(-1.0, min(1.0, (hz - zc) / r_)))
            ro, ri = [], []
            for k in range(nph + 1):
                ph = p0 + (p1 - p0) * k / nph; rs_ = Rs(y, ph)
                ro.append(sbm.verts.new(from_cyl(y, rs_ - DS, ph))); ri.append(sbm.verts.new(from_cyl(y, rs_ - DS - TH, ph)))
            rows_o.append(ro); rows_i.append(ri)
        for iy in range(ny - 1):
            for k in range(nph):
                sbm.faces.new((rows_o[iy][k], rows_o[iy][k + 1], rows_o[iy + 1][k + 1], rows_o[iy + 1][k]))
                sbm.faces.new((rows_i[iy][k], rows_i[iy + 1][k], rows_i[iy + 1][k + 1], rows_i[iy][k + 1]))
        for iy in range(ny - 1):                      # bottom + top rims
            for k in (0, nph):
                f = sbm.faces.new((rows_o[iy][k], rows_o[iy + 1][k], rows_i[iy + 1][k], rows_i[iy][k]))
        for iy in (0, ny - 1):                         # end caps
            for k in range(nph):
                sbm.faces.new((rows_o[iy][k], rows_i[iy][k], rows_i[iy][k + 1], rows_o[iy][k + 1]))
        # threshold strip: from the face top edge inward 9 cm, 3 mm over the floor top, 15 mm thick
        top_o = [rows_o[iy][nph].co.copy() for iy in range(ny)]
        st = []
        for c in top_o:
            xc, zc = cen(c.y); out = Vector((c.x, c.y, hz + 0.003)); inn = Vector((c.x - 0.09, c.y, hz + 0.003))
            st.append([sbm.verts.new(out), sbm.verts.new(inn), sbm.verts.new(inn - Vector((0, 0, 0.015))), sbm.verts.new(out - Vector((0, 0, 0.015)))])
        for iy in range(ny - 1):
            for k in range(4):
                a0, a1, b0, b1 = st[iy][k], st[iy][(k + 1) % 4], st[iy + 1][k], st[iy + 1][(k + 1) % 4]
                sbm.faces.new((a0, b0, b1, a1)).material_index = 1
        for iy, s in ((0, st[0]), (ny - 1, st[-1])):
            f = sbm.faces.new(s if iy else list(reversed(s))); f.material_index = 1
    ya, yb = Y0 + 0.004, Y1 - 0.004
    face_patch(ya, min(YSTEP, yb), HL)
    if YSTEP < yb - 0.01: face_patch(YSTEP, yb, HU)
    bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
    smesh = D.meshes.new('BAG_DoorSill'); sbm.to_mesh(smesh); sbm.free()
    for p in smesh.polygons: p.use_smooth = p.material_index == 0
    so = D.objects.new('BAG_DoorSill', smesh)
    for c in fl_.users_collection: c.objects.link(so)
    mats = {s.material.name: s.material for o_ in (fl_, D.objects['BAG_Jamb']) for s in o_.material_slots if s.material}
    for mn in ('M_BagSill', 'M_BagSill'):                  # metal sill face + threshold (walk-round frames: bare metal sill)
        if mn not in mats: raise RuntimeError('material missing ' + mn)
        smesh.materials.append(mats[mn])
    for k in fl_.keys():
        if k not in ('_RNA_UI',): so[k] = fl_[k]
    if fl_.data.uv_layers:
        ul = smesh.uv_layers.new(name=fl_.data.uv_layers[0].name)
        for p in smesh.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                c = smesh.vertices[vi].co; ul.data[li].uv = (c.y * 0.5, (c.z + c.x) * 0.5)
    R_['sill'].update({'faces': len(smesh.polygons), 'collections': [c.name for c in so.users_collection]})
    # ------------------------------------------------------------------ tags + save
    for n in ('DOOR_Baggage_L', 'DOOR_BaggageArm_L'):
        D.objects[n]['r21'] = 'baggage door lowered %.0f mm along the skin (slide about the aft-fuselage centre line; rigid %.3f deg)' % (ARC * 1000, math.degrees(ang))
    sk['r21'] = 'LH baggage door opening lowered %.0f mm along the skin (field: STA 14.92-16.92, phi -88..+88); UV_TEX LH island re-mapped (texture static)' % (ARC * 1000)
    vl.update(); sc.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True, compress=True)
    R_['saved'] = OUTB; R_['new_md5'] = md5f(OUTB); R_['ok'] = True; R_['t1'] = time.strftime('%H:%M:%S')
    json.dump(R_, open(RES, 'w'), indent=1); print('R21_BUILD_DONE')
except BaseException:
    import traceback; R_['ok'] = False; R_['err'] = traceback.format_exc()[-3000:]; json.dump(R_, open(RES, 'w'), indent=1); raise
