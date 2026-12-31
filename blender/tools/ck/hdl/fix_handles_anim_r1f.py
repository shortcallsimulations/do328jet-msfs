"""DO328JET hdl r1 (2026-10-29): door / exit handles animate before the door moves (photo-studio squawk #7b: "handle doesnt move on any of
them"; the author 10-29: "Go ahead and do the handles and cleanup").
- door_main: the lever turned at frames 2-10 (0.33 s of the 4.17 s clip) -> pops out 12 deg over 0-6, turns 90 deg (tip up) over 6-24;
  the rest of the clip (old 10-100: plug unseat, swing, rails, flip step) is re-timed into 26-100 (swing ~18 % quicker).
- door_service / door_baggage: the flush levers (DOOR_ServiceHandleLever_R / DOOR_BaggageHandleLever_L, children of the doors, static so
  far) get the main lever's motion (pop out 12 deg over 0-5, turn tip-up 90 deg over 5-20); door + arm (old 2-100) -> 22-100.  Each lever
  is re-based first: origin on its pivot (pivot bush centre + 14.7 mm along the skin normal, as the main lever), axes X lever / Z out.
- hatch_typeiii_l / _r: the flush bar of the outside handle is split off HATCH_TypeIII_x_ExtHandle (M_Alu islands) into
  HATCH_TypeIII_x_ExtBar (child of the hatch, origin on the aft hinge end at the bar bottom); it pops straight out 8 mm (1-5) and its PUSH
  (forward) end swings out 30 deg (5-13), then springs back flush (13-18) (r1b: a 35 deg swing in the slot cut the slot / flange lip);
  the hatch (old 4-100) -> 18-100.
- Re-timing re-samples every channel of every object in the clip at integer frames 0-100 (values from the old curves at the mapped
  time; CONSTANT steps kept; quaternions re-normalised).  Clip lengths and node names are unchanged -> Exterior.xml unchanged.
Checks: lever / bar vs its door / hatch (BVH overlap) at frames 0-30 in 0.5 steps; moving-frame ranges per object after the re-timing.
Usage: blender -b <in.blend> --factory-startup --python fix_handles_anim.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
def ss(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def fcurves(act):
    try: return list(act.fcurves)
    except Exception:
        out = []
        for l in act.layers:
            for st in l.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out
def clear_keys(fc):
    kp = fc.keyframe_points
    try: kp.clear()
    except Exception:
        while len(kp): kp.remove(kp[0], fast=True)
# ------------------------------------------------------------------ 1. re-time the clips
CLIPS = {'door_main_': (10, 26), 'door_service_': (0, 22), 'door_baggage_': (0, 22), 'hatch_typeiii_l_': (4, 18), 'hatch_typeiii_r_': (4, 18)}
# r1b: service / baggage f0 0 (their doors move from frame 0: 25 mm out over 0-6) -> held shut while the lever turns
SKIP = {'DOOR_MainHandleLever_L'}
def g(F, f0, H): return F * f0 / H if F <= H else f0 + (F - H) * (100.0 - f0) / (100.0 - H)   # f0 = 0: held at 0 until H
def moving(o):
    ad = o.animation_data
    if not (ad and ad.action): return None
    fr = []
    for fc in fcurves(ad.action):
        kp = fc.keyframe_points
        ch = [k.co[0] for i, k in enumerate(kp) if i > 0 and abs(k.co[1] - kp[i - 1].co[1]) > 1e-6]
        if ch: fr += [ch[0], ch[-1]]
    return [round(min(fr), 1), round(max(fr), 1)] if fr else None
R['retime'] = {}
for o in list(bpy.data.objects):
    ad = o.animation_data
    if not (ad and ad.action) or o.name in SKIP: continue
    pre = next((p for p in CLIPS if ad.action.name.startswith(p)), None)
    if not pre: continue
    f0, H = CLIPS[pre]; before = moving(o)
    fcs = fcurves(ad.action); S = {}
    for fc in fcs:
        kp = list(fc.keyframe_points); vals = []; itp = []
        for F in range(101):
            s = g(F, f0, H); vals.append(fc.evaluate(s))
            prev = None
            for k in kp:
                if k.co[0] <= s + 1e-6: prev = k
                else: break
            itp.append('CONSTANT' if (prev or kp[0]).interpolation == 'CONSTANT' else 'LINEAR')
        S[fc] = [vals, itp]
    qf = sorted([fc for fc in fcs if fc.data_path == 'rotation_quaternion'], key=lambda fc: fc.array_index)
    if len(qf) == 4:
        for F in range(101):
            q = Quaternion([S[fc][0][F] for fc in qf]).normalized()
            for i, fc in enumerate(qf): S[fc][0][F] = q[i]
    for fc, (vals, itp) in S.items():
        clear_keys(fc); fc.keyframe_points.add(101)
        for F in range(101):
            k = fc.keyframe_points[F]; k.co = (F, vals[F]); k.interpolation = itp[F]
        fc.update()
    R['retime'][o.name] = {'clip': pre[:-1], 'before': before, 'after': moving(o)}
sc.frame_set(0); vl.update()
# ------------------------------------------------------------------ 2. levers
def islands_of(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        out.append(comp)
    bm.free(); return out
def door_tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); o.evaluated_get(dg).to_mesh_clear(); return t
def lever_keys(o, q0, T1, T2, sgn, theta=12.0, phi=90.0, name=None, R1=None):
    o.rotation_mode = 'QUATERNION'
    if o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        for fc in fcurves(act):
            if fc.data_path == 'rotation_quaternion': clear_keys(fc)
    for F in range(101):
        th = math.radians(theta) * ss(F / T1); ph = sgn * math.radians(phi) * ss((F - T1) / (T2 - T1))
        if R1 is not None:      # r1e: once the door is unlatched the lever turns back (R1..R1+8) and drops flush (R1+8..R1+11)
            ph *= 1 - ss((F - R1) / 8.0); th *= 1 - ss((F - R1 - 8) / 3.0)
        o.rotation_quaternion = q0 @ Quaternion((0, 0, 1), ph) @ Quaternion((0, -1, 0), th)
        o.keyframe_insert(data_path='rotation_quaternion', frame=F)
    act = o.animation_data.action
    if name: act.name = name
    for fc in fcurves(act):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        fc.update()
    return act.name
LEV = [dict(door='DOOR_Main_L', lever='DOOR_MainHandleLever_L', rec='DOOR_MainHandle_L', side=1, T1=6, T2=24, R1=None, clip='door_main'),
       dict(door='DOOR_Service_R', lever='DOOR_ServiceHandleLever_R', rec='DOOR_ServiceHandle_R', side=-1, T1=5, T2=20, R1=None, clip='door_service'),
       dict(door='DOOR_Baggage_L', lever='DOOR_BaggageHandleLever_L', rec='DOOR_BaggageHandle_L', side=1, T1=5, T2=20, R1=None, clip='door_baggage')]
R['levers'] = {}
for L in LEV:
    door = bpy.data.objects[L['door']]; lev = bpy.data.objects[L['lever']]; rec = bpy.data.objects[L['rec']]
    if L['lever'] == 'DOOR_MainHandleLever_L':
        sc.frame_set(0); vl.update()
        Mw = lev.matrix_world.copy(); Y = (Mw.to_3x3() @ Vector((0, 1, 0))).normalized()
        q0 = lev.rotation_quaternion.copy()
        nm = lever_keys(lev, q0, L['T1'], L['T2'], 1.0 if Y.z > 0 else -1.0, R1=L['R1'])
        R['levers'][L['lever']] = {'rebased': False, 'action': nm, 'sgn': 1.0 if Y.z > 0 else -1.0}
        continue
    # pivot from the recess object's bush (48-vert island, r 10 mm) + tip stop pad (32-vert island, r 6 mm)
    mwr = rec.matrix_world; isl = islands_of(rec.data)
    cs = []
    for comp in isl:
        P = [mwr @ rec.data.vertices[i].co for i in comp]; c = sum(P, Vector()) / len(P); rad = max((p - c).length for p in P)
        cs.append((len(comp), c, rad))
    bush = min((x for x in cs if 0.0095 < x[2] < 0.0115), key=lambda x: -x[0])[1]
    tip = min((x for x in cs if 0.0050 < x[2] < 0.0070), key=lambda x: -x[0])[1]
    radial = Vector((bush.x, 0.0, bush.z - 2.5)).normalized()
    Z0 = radial if radial.x * L['side'] > 0 else -radial
    T = door_tree(door); X0 = (tip - bush); X0 = (X0 - Z0 * X0.dot(Z0)).normalized(); Y0 = Z0.cross(X0)
    ns = Vector()
    for dx, dy in ((0.0, 0.06), (0.0, -0.06), (-0.06, 0.0), (0.06, 0.03)):
        q = bush + X0 * dx + Y0 * dy + Z0 * 0.03
        loc, n, i, d = T.find_nearest(q)
        if loc is not None: ns += n if n.dot(Z0) > 0 else -n
    Z = ns.normalized(); X = (tip - bush); X = (X - Z * X.dot(Z)).normalized(); Y = Z.cross(X)
    piv = bush + Z * 0.0147
    Mn = Matrix.Translation(piv) @ Matrix((X, Y, Z)).transposed().to_4x4()
    if lev.data.users > 1: lev.data = lev.data.copy()
    old = lev.matrix_world.copy()
    lev.data.transform(Mn.inverted() @ old); lev.data.update()
    lev.rotation_mode = 'QUATERNION'; lev.matrix_world = Mn; vl.update()
    q0 = lev.rotation_quaternion.copy(); sgn = 1.0 if Y.z > 0 else -1.0
    nm = lever_keys(lev, q0, L['T1'], L['T2'], sgn, name='%s_%s' % (L['clip'], L['lever']), R1=L['R1'])
    R['levers'][L['lever']] = {'rebased': True, 'pivot': [round(c, 4) for c in piv], 'X': [round(c, 3) for c in X], 'Z': [round(c, 3) for c in Z],
                               'action': nm, 'sgn': sgn, 'move_check_mm': round((lev.matrix_world @ Vector() - piv).length * 1e3, 3)}
sc.frame_set(0); vl.update()
# ------------------------------------------------------------------ 3. Type III flush bars
R['bars'] = {}
for side, sg in (('L', 1), ('R', -1)):
    hat = bpy.data.objects['HATCH_TypeIII_%s' % side]; ho = bpy.data.objects['HATCH_TypeIII_%s_ExtHandle' % side]
    mats = [s.material.name if s.material else None for s in ho.material_slots]
    if 'M_Alu' not in mats: R['warn'].append('no M_Alu on ' + ho.name); continue
    ai = mats.index('M_Alu'); mw = ho.matrix_world.copy()
    bm = bmesh.new(); bm.from_mesh(ho.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen = set(); bar_faces = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; comp = []; seen.add(f.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.edges:
                for g2 in e.link_faces:
                    if g2.index not in seen: seen.add(g2.index); st.append(g2)
        if sum(1 for q in comp if q.material_index == ai) > len(comp) / 2: bar_faces += comp
    W = [mw @ v.co for f in bar_faces for v in f.verts]
    c = sum(W, Vector()) / len(W)
    radial = Vector((c.x, 0.0, c.z - 2.5)).normalized(); Z0 = radial if radial.x * sg > 0 else -radial
    # r1c: skin normal from 4 points on the hatch skin just outside the doubler flange (r1b took the nearest face to a point 30 mm out
    # = an edge face of the hatch -> Z pointed up, the bar 'popped' into the flange)
    T = door_tree(hat); X0 = Vector((0, 1, 0)); X0 = (X0 - Z0 * X0.dot(Z0)).normalized(); Y0 = Z0.cross(X0); ns = Vector()
    for dx, dy in ((0.16, 0.0), (-0.16, 0.0), (0.0, 0.07), (0.0, -0.07)):
        loc, n, i, d = T.find_nearest(c + X0 * dx + Y0 * dy)
        if loc is not None and abs(n.dot(Z0)) > 0.9: ns += n if n.dot(Z0) > 0 else -n
    Z = ns.normalized() if ns.length > 0 else Z0
    X = Vector((0, 1, 0)); X = (X - Z * X.dot(Z)).normalized(); Y = Z.cross(X)
    xs = [(p - c).dot(X) for p in W]
    # bar bottom from the long islands only (the hidden hinge pin reaches 7 mm deeper into the slot)
    zs = []; fset = set(bar_faces); seenf = set()
    for f in bar_faces:
        if f.index in seenf: continue
        st = [f]; comp = []; seenf.add(f.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.edges:
                for g2 in e.link_faces:
                    if g2 in fset and g2.index not in seenf: seenf.add(g2.index); st.append(g2)
        P = [mw @ v.co for q in comp for v in q.verts]; ex = max((p - c).dot(X) for p in P) - min((p - c).dot(X) for p in P)
        if ex > 0.02: zs += [(p - c).dot(Z) for p in P]
    # hinge: centre of the aft rounded end (B_W/2 = 11 mm in from the aft tip) at the bar bottom
    hinge = c + X * (max(xs) - 0.011) + Z * min(zs)
    # new object with the bar faces
    nb = bmesh.new(); vmap = {}
    for f in bar_faces:
        vs = []
        for v in f.verts:
            if v.index not in vmap: vmap[v.index] = nb.verts.new(mw @ v.co)
            vs.append(vmap[v.index])
        nf = nb.faces.new(vs); nf.material_index = f.material_index; nf.smooth = f.smooth
    bmesh.ops.delete(bm, geom=list({f for f in bar_faces}), context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ho.data); bm.free(); ho.data.update()
    Mn = Matrix.Translation(hinge) @ Matrix((X, Y, Z)).transposed().to_4x4()
    nb.transform(Mn.inverted()); me = bpy.data.meshes.new('HATCH_TypeIII_%s_ExtBar' % side); nb.to_mesh(me); nb.free()
    for s in ho.material_slots: me.materials.append(s.material)
    ob = bpy.data.objects.new('HATCH_TypeIII_%s_ExtBar' % side, me)
    for col in ho.users_collection: col.objects.link(ob)
    ob.parent = hat; ob.rotation_mode = 'QUATERNION'; ob.matrix_world = Mn; vl.update()
    for k_ in ('single_sided',):
        if ho.get(k_) is not None: ob[k_] = ho[k_]
    ob['detail'] = 'Type III outside handle flush bar (split from the ExtHandle, hdl r1b): pops out 8 mm, PUSH end swings out 30 deg about the aft hinge'
    q0 = ob.rotation_quaternion.copy(); l0 = ob.location.copy(); zl = q0 @ Vector((0, 0, 1))
    for F in range(101):
        # r1b: pops straight out 8 mm (1-5, clear of the slot / flange lip), then the PUSH end swings out 30 deg about the aft hinge (5-13)
        # r1d: springs back flush (angle 13-16, travel 15-18) before the hatch moves (19)
        a = math.radians(30.0) * ss((F - 5) / 8.0) * (1 - ss((F - 13) / 3.0)); dz = 0.008 * ss((F - 1) / 4.0) * (1 - ss((F - 15) / 3.0))
        ob.rotation_quaternion = q0 @ Quaternion((0, 1, 0), a); ob.keyframe_insert(data_path='rotation_quaternion', frame=F)
        ob.location = l0 + zl * dz; ob.keyframe_insert(data_path='location', frame=F)
    act = ob.animation_data.action; act.name = 'hatch_typeiii_%s_HATCH_TypeIII_%s_ExtBar' % (side.lower(), side)
    for fc in fcurves(act):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        fc.update()
    R['bars'][ob.name] = {'faces': len(me.polygons), 'hinge': [round(v_, 4) for v_ in hinge], 'X': [round(v_, 3) for v_ in X], 'Z': [round(v_, 3) for v_ in Z], 'Z_radial': [round(v_, 3) for v_ in Z0],
                          'bar_len_mm': round((max(xs) - min(xs)) * 1e3, 1), 'action': act.name, 'handle_faces_left': len(ho.data.polygons)}
sc.frame_set(0); vl.update()
# ------------------------------------------------------------------ 4. checks
_ST = {}
def ov(a, b):
    if b.name == 'FUS_Fuselage':
        if b.name not in _ST: _ST[b.name] = door_tree(b)
        tb = _ST[b.name]
    else: tb = door_tree(b)
    return len(door_tree(a).overlap(tb))
R['clash'] = {}
pairs = [('DOOR_MainHandleLever_L', 'DOOR_Main_L'), ('DOOR_ServiceHandleLever_R', 'DOOR_Service_R'), ('DOOR_BaggageHandleLever_L', 'DOOR_Baggage_L'),
         ('HATCH_TypeIII_L_ExtBar', 'HATCH_TypeIII_L'), ('HATCH_TypeIII_R_ExtBar', 'HATCH_TypeIII_R'),
         ('HATCH_TypeIII_L_ExtBar', 'HATCH_TypeIII_L_ExtHandle'), ('HATCH_TypeIII_R_ExtBar', 'HATCH_TypeIII_R_ExtHandle')]
pairs += [('DOOR_MainHandleLever_L', 'FUS_Fuselage'), ('DOOR_ServiceHandleLever_R', 'FUS_Fuselage'), ('DOOR_BaggageHandleLever_L', 'FUS_Fuselage')]
for a, b in pairs:
    if not (bpy.data.objects.get(a) and bpy.data.objects.get(b)): continue
    res = {}
    rng = range(0, 201, 2) if b == 'FUS_Fuselage' else range(0, 101)
    for f2 in rng:
        f = f2 / 2.0; sc.frame_set(int(f), subframe=f - int(f)); vl.update()
        n_ = ov(bpy.data.objects[a], bpy.data.objects[b])
        if n_: res[f] = n_
    R['clash']['%s|%s' % (a, b)] = res or 0
    if b == 'FUS_Fuselage':
        T_ = _ST.get('FUS_Fuselage') or door_tree(bpy.data.objects[b]); md = {}
        for F in range(40, 101, 4):
            sc.frame_set(F); vl.update(); o_ = bpy.data.objects[a]; dmin = 9.0
            me_ = o_.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            for v in list(me_.vertices)[::3]:
                h = T_.find_nearest(o_.matrix_world @ v.co, 0.2)
                if h[0] is not None and h[3] < dmin: dmin = h[3]
            o_.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); md[F] = round(dmin * 1000, 1)
        R.setdefault('lever_skin_mm', {})[a] = md
sc.frame_set(0); vl.update()
# final moving ranges
R['moving_after'] = {o.name: moving(o) for o in bpy.data.objects if o.animation_data and o.animation_data.action and any(o.animation_data.action.name.startswith(p) for p in CLIPS)}
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:3000])
