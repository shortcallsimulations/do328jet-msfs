# DO328JET - engine cowl + oil-door maintenance animations (v0.56, 2026-10-11).  Pipeline step 21c: run after fan_anim.py (21b) and
# again after any build_engine.py run (that rebuilds the doors).  Idempotent: the first run keeps the cowl doors' and NAC_DoorLDetails'
# original meshes as '<name>__src' (fake user) and every run starts again from them.  ~20 s.
# Per engine e (L / R; the RH installation is the LH one translated, eng_geom.py):
#  1. hold-open rods (TMJ 71 Fig. 2: one along the forward and one along the aft frame of each door) are split out of the doors into
#     NAC_CowlRod<F|A><door>_<e> (child of the door, origin = pivot at the hinge-side end, local X = the door hinge axis).  Deployed
#     position ESTIMATED from TMJ 71 Fig. 5 (rods hang almost vertically from the upper door down to the engine): swung about the pivot
#     until the free-end fitting sits on a socket on the case (ENG_CowlRodSockets_<e>, new).
#  2. the doors' inner structure (frames, edge members, hinges, keepers, rod clips, fire loop) -> NAC_Door<L|R>Frames_<e> (child of the
#     door, its own sim node so the sim can hide it while the cowl is shut).  The skin shell + outer latch handles stay in the door.
#  3. oil access door (TMJ 71 Fig. 2 "OIL ACCESS DOOR"; outline + latches from eng_ext.py: STA 8.15-8.29, phi 43-63 on the LH door, over
#     the oil tank's yellow filler cap; moved 2 deg down, phi 45-65): NAC_OilDoor_<e>, a 14 mm panel hinged on its forward edge (the two flush latches are at the aft
#     edge), opens 95 deg (ESTIMATED).  Its old raised outline + latches are removed from NAC_DoorLDetails_<e> and a matching hole
#     (1.5 mm gap) is cut through the LH door skin and its frames.
#  4. clips (glTF): cowl_<e> = both doors 0 -> 100 deg over frames 0-70 (render_eng.py angle), then the four rods swing to their sockets
#     over 70-100;  oil_<e> = oil door 0 -> 95 deg.  Both eased (smoothstep).  The systems host ramps L:DO328_COWL_POS_<e> /
#     L:DO328_OIL_POS_<e> (0-100) - no ANIM_LAG.
#  5. export props: msfs_group 'undercowl_<e>' on ENG_Accessories / Ducts / Harness / Mounts + the sockets (msfs_export.py merges them
#     into their own static meshes undercowl_<e>_NN); msfs_node on the frames objects and NAC_DoorRInner_<e>.  make_cfg.py shows all of
#     them only while that engine's cowl or oil door is open (a large part of each installation's ~180 k faces).
import bpy, bmesh, math, json, os, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_geom.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
T0 = time.time()
RES = {'warn': [], 'rods': {}, 'oil': {}, 'parts': {}}
T_SKIN = 0.014                                   # build_engine.py
OPEN_DEG = 100.0                                 # cowl door opening (render_eng.py DOORS; TMJ 71 Fig. 5 reads ~90-110 deg)
DOOR_F = 70                                      # frames 0-70 doors, 70-100 rods
OIL = dict(sta0=8.15, sta1=8.29, ph0=45.0, ph1=65.0, open=95.0, gap=0.0015)   # eng_ext.py had phi 43-63: +2 deg keeps the hole
#                                                  clear of the fire-detection loop along phi 43.3 (build_engine.py ph_h + 0.35 rad)
SOCKET_H = 0.030                                 # rod-fitting centre above the case: socket post 14 mm + fitting half-size 16 mm
ENG = {'L': BLE, 'R': -BLE}
SENSE = {'L': -1.0, 'R': 1.0}                    # door opening sense about its local X (render_eng.py: L -100, R +100)
UNDER = ['ENG_Accessories', 'ENG_Ducts', 'ENG_Harness', 'ENG_Mounts']
GEN = ('NAC_CowlRod', 'NAC_DoorLFrames_', 'NAC_DoorRFrames_', 'NAC_OilDoor_', 'ENG_CowlRodSockets_', 'CUT_OilDoor_')
scn = bpy.context.scene; vl = bpy.context.view_layer
scn.frame_set(0)

def W(e, sta, ph, r): return Vector((ENG[e]+r*math.sin(ph), sta, ZE+r*math.cos(ph)))
def S(e, sta, phd, dr=0.0):
    ph = math.radians(phd); return W(e, sta, ph, r_oml(sta, ph)+dr)
def sframe(e, sta, phd):
    """(t_circ, t_axial, outward normal) on the nacelle OML"""
    h = 0.004; P0 = S(e, sta, phd)
    ta = (S(e, sta+h, phd)-S(e, sta-h, phd)).normalized(); tc = (S(e, sta, phd+0.2)-S(e, sta, phd-0.2)).normalized()
    n = tc.cross(ta).normalized()
    if n.dot(P0-Vector((ENG[e], sta, ZE))) < 0: n = -n
    return ta.cross(n).normalized(), n.cross(ta.cross(n)).normalized(), n
def ease(t): t = max(0.0, min(1.0, t)); return t*t*(3.0-2.0*t)
def radial(e, p): return math.hypot(p.x-ENG[e], p.z-ZE)
def phi_of(e, p): return math.degrees(math.atan2(p.x-ENG[e], p.z-ZE))

# ------------------------------------------------------------------------------------------------ mesh helpers
def islands(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    mats = [m.name if m else '' for m in me.materials]; seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; comp = []; seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for ed in g.edges:
                for h in ed.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        vs = list({v for q in comp for v in q.verts})
        co = [v.co.copy() for v in vs]
        mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        out.append({'faces': {q.index for q in comp}, 'mats': {mats[q.material_index] for q in comp}, 'co': co,
                    'c': sum(co, Vector())/len(co), 'diag': (mx-mn).length})
    bm.free(); return out
def sub_mesh(me, keep, name):
    m = me.copy(); m.name = name
    bm = bmesh.new(); bm.from_mesh(m); bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if f.index not in keep]
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(m); bm.free(); m.update(); return m
def keep_only(o, keep):
    new = sub_mesh(o.data, keep, o.name+'_tmp'); old = o.data; o.data = new
    if old.users == 0: bpy.data.meshes.remove(old)
    new.name = o.name
def fresh(o):
    """working mesh = a copy of the stored source mesh (stored on the first run)"""
    k = o.name+'__src'; src = bpy.data.meshes.get(k)
    if src is None: src = o.data.copy(); src.name = k; src.use_fake_user = True
    old = o.data; new = src.copy(); o.data = new
    if old.users == 0: bpy.data.meshes.remove(old)
    new.name = o.name
def rest(o):
    """drop this script's action and put the object back on its stored rest matrix"""
    ad = o.animation_data
    if ad and ad.action:
        a = ad.action; ad.action = None
        if a.users == 0: bpy.data.actions.remove(a)
    if 'rest_mw' in o.keys(): o.matrix_world = Matrix([list(o['rest_mw'][i*4:(i+1)*4]) for i in range(4)])
    else: o['rest_mw'] = [v for r in o.matrix_world for v in r]
def obj_bvh(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def new_obj(name, me, coll, parent, Mw):
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if parent is not None: ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_world = Mw; return ob
def key_rot(o, act_name, angle_fn, axis='X'):
    """one action <clip>_<object>: rotation about the object's local axis, keyed every frame 0..100 (linear between keys)"""
    o.rotation_mode = 'QUATERNION'; B0 = o.matrix_basis.copy(); loc, q0, sc = B0.decompose()
    old = bpy.data.actions.get(act_name)
    if old: bpy.data.actions.remove(old)
    if not o.animation_data: o.animation_data_create()
    act = bpy.data.actions.new(act_name); o.animation_data.action = act
    ax = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}[axis]
    for f in range(0, 101):
        o.location = loc; o.rotation_quaternion = q0 @ Quaternion(ax, math.radians(angle_fn(f)))
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    except AttributeError:
        for fc in act.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return act

# ------------------------------------------------------------------------------------------------ 0. reset previous runs
for o in list(bpy.data.objects):
    if o.name.startswith(GEN):
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for a in list(bpy.data.actions):
    if (a.name.startswith('cowl_') or a.name.startswith('oil_')) and a.users == 0: bpy.data.actions.remove(a)

for e in ('L', 'R'):
    coll_e = bpy.data.collections['EXT_Engine_'+e]
    doors = {d: bpy.data.objects['NAC_CowlDoor%s_%s' % (d, e)] for d in ('L', 'R')}
    det = bpy.data.objects['NAC_DoorLDetails_'+e]
    for o in doors.values(): rest(o); fresh(o)
    fresh(det)
    vl.update()
    cases = obj_bvh(bpy.data.objects['ENG_Cases_'+e])
    under = {n: obj_bvh(bpy.data.objects['%s_%s' % (n, e)]) for n in UNDER}
    def case_r(p):
        d = Vector((p.x-ENG[e], 0.0, p.z-ZE)); d.normalize()
        o = Vector((ENG[e], p.y, ZE))+d*1.2
        hit = cases.ray_cast(o, -d, 1.2)
        return (1.2-hit[3]) if hit[0] is not None else 0.0
    sock = MB(); rods = []
    # -------------------------------------------------------------------------------------------- 1 + 2. rods / frames out of the doors
    for d, o in doors.items():
        me = o.data; Wd = o.matrix_world.copy(); isl = islands(me)
        shell = max((i for i in isl if 'M_NacPaint' in i['mats']), key=lambda i: len(i['faces']))
        handles = [i for i in isl if i['mats'] == {'M_Dark'}]
        alu = [i for i in isl if i['mats'] == {'M_Alu'}]
        tubes = [i for i in alu if i['diag'] > 0.2]
        if len(tubes) != 2: raise RuntimeError('%s: %d rod tubes' % (o.name, len(tubes)))
        used = [shell]+handles
        for t in tubes:
            fits = [i for i in alu if i['diag'] < 0.08 and min((i['c']-v).length for v in t['co']) < 0.03]
            if len(fits) != 1: raise RuntimeError('%s: rod fittings %d' % (o.name, len(fits)))
            fit = fits[0]; used += [t, fit]
            far = max(t['co'], key=lambda v: (v-fit['c']).length)
            ring = [v for v in t['co'] if (v-far).length < 0.03]; piv = sum(ring, Vector())/len(ring)
            fa = 'F' if (Wd @ t['c']).y < 8.5 else 'A'
            name = 'NAC_CowlRod%s%s_%s' % (fa, d, e)
            M = Wd.copy(); M.translation = Wd @ piv
            rme = sub_mesh(me, t['faces'] | fit['faces'], name)
            rme.transform(M.inverted() @ Wd)
            # pivot boss on the hinge axis direction (looks the same as the rod turns about it)
            bv, bf = cylinder(Vector((-0.016, 0, 0)), Vector((0.016, 0, 0)), 0.010, n=12)
            bm = bmesh.new(); bm.from_mesh(rme)
            vv = [bm.verts.new(p) for p in bv]
            mi = [m.name for m in rme.materials].index('M_Alu')
            for fc in bf:
                try: nf = bm.faces.new([vv[k] for k in fc]); nf.material_index = mi; nf.smooth = True
                except ValueError: pass
            bm.to_mesh(rme); bm.free()
            ro = new_obj(name, rme, coll_e, o, M)
            rods.append({'o': ro, 'door': o, 'd': d, 'fit_w': Wd @ fit['c'], 'piv_w': M.translation.copy(), 'tube_n': len(t['faces'])})
        frames = set()
        for i in isl:
            if not any(i is u for u in used): frames |= i['faces']
        fn = 'NAC_Door%sFrames_%s' % (d, e)
        fo = new_obj(fn, sub_mesh(me, frames, fn), coll_e, o, Wd); fo['msfs_node'] = True
        keep_only(o, shell['faces'] | set().union(*[h['faces'] for h in handles]))
        RES['parts'][o.name] = {'shell': len(shell['faces']), 'handles': len(handles), 'frames': len(frames), 'left': len(o.data.polygons)}
    vl.update()
    # -------------------------------------------------------------------------------------------- 3. oil access door
    dL = doors['L']; WdL = dL.matrix_world.copy()
    isl = islands(det.data); Wdet = det.matrix_world.copy(); oil_isl = []
    for i in isl:
        c = Wdet @ i['c']; ph = phi_of(e, c)
        if 8.14 <= c.y <= 8.30 and 42.0 <= ph <= 64.0: oil_isl.append(i)          # the eng_ext.py outline (phi 43-63) + latches
    npaint = sum(1 for i in oil_isl if 'M_NacPaint' in i['mats'])
    if npaint != 1 or len(oil_isl) != 5: RES['warn'].append('%s: oil-door outline islands %d (paint %d), expected 5 (1)' % (det.name, len(oil_isl), npaint))
    gone = set().union(*[i['faces'] for i in oil_isl]) if oil_isl else set()
    keep_only(det, {f.index for f in det.data.polygons} - gone)
    s0, s1, p0, p1 = OIL['sta0'], OIL['sta1'], OIL['ph0'], OIL['ph1']; pm = 0.5*(p0+p1)
    mid = S(e, s0, pm, 0.0012)
    tc, ta, nn = sframe(e, s0, pm)
    X = ta.cross(nn).normalized(); Z = nn; Y = Z.cross(X).normalized()
    Moil = Matrix((X, Y, Z)).transposed().to_4x4(); Moil.translation = mid
    mb = MB()
    us = [s0+(s1-s0)*k/6 for k in range(7)]; vs = [p0+(p1-p0)*k/6 for k in range(7)]
    v, f = shell_patch(lambda x, p: S(e, x, p, 0.0012), lambda x, p: S(e, x, p, -T_SKIN), us, vs); nq = 36
    mb.add(v, f, [('M_NacPaint' if k % 2 == 0 else 'M_Primer') if k < 2*nq else 'M_Primer' for k in range(len(f))])
    for (sta, ph) in ((8.255, 61.5), (8.265, 48.5)):                       # eng_ext.py flush_latch() (+2 deg with the door)
        a_, b_, c_ = sframe(e, sta, ph); P = S(e, sta, ph, 0.0012)
        v, f = rbox(P, (0.005, 0.0225, 0.0012), axes=(a_, b_, c_), r=0.001); mb.add(v, f, 'M_Alu')
        v, f = rbox(P+c_*0.0008, (0.003, 0.0145, 0.0008), axes=(a_, b_, c_), r=0.0006); mb.add(v, f, 'M_Dark')
        Pk = S(e, sta, ph, -T_SKIN-0.006)                                   # latch hook under the panel
        v, f = rbox(Pk, (0.008, 0.012, 0.006), axes=(a_, b_, c_), r=0.002); mb.add(v, f, 'M_Alu')
    h0 = S(e, s0+0.007, p0+1.5, -T_SKIN-0.004); h1 = S(e, s0+0.007, p1-1.5, -T_SKIN-0.004)   # hinge barrel under the forward edge
    v, f = cylinder(h0, h1, 0.004, n=10); mb.add(v, f, 'M_Alu')
    ob = mb.build('NAC_OilDoor_'+e, coll_e, frame=Moil)
    ob.parent = dL; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_world = Moil
    # the hole: conformal prism over the outline + gap, through the skin and the frames
    g = OIL['gap']; dg = math.degrees(g/r_oml(0.5*(s0+s1), math.radians(pm)))
    us = [s0-g+(s1-s0+2*g)*k/8 for k in range(9)]; vs = [p0-dg+(p1-p0+2*dg)*k/8 for k in range(9)]
    v, f = shell_patch(lambda x, p: S(e, x, p, 0.012), lambda x, p: S(e, x, p, -0.060), us, vs)
    cm = MB(); cm.add(v, f, 'M_Primer', smooth=False); cut = cm.build('CUT_OilDoor_'+e, coll_e, sharp=0)
    vl.update()
    for tgt in (dL, bpy.data.objects['NAC_DoorLFrames_'+e]):
        n0 = len(tgt.data.polygons)
        md = tgt.modifiers.new('OilCut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut
        try: md.solver = 'EXACT'
        except TypeError: pass
        try: md.material_mode = 'TRANSFER'
        except (AttributeError, TypeError): pass
        dgr = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(tgt.evaluated_get(dgr))
        tgt.modifiers.remove(md); old = tgt.data; tgt.data = new
        if old.users == 0: bpy.data.meshes.remove(old)
        new.name = tgt.name
        RES['oil'][tgt.name] = (n0, len(new.polygons))
    cme = cut.data; bpy.data.objects.remove(cut, do_unlink=True); bpy.data.meshes.remove(cme)
    cap = None
    for i in islands(bpy.data.objects['ENG_Accessories_'+e].data):
        if 'M_Yellow' in i['mats']: cap = bpy.data.objects['ENG_Accessories_'+e].matrix_world @ i['c']
    RES['oil'][e] = {'cap_under_hole': cap is not None and s0 < cap.y < s1 and p0 < phi_of(e, cap) < p1,
                     'cap': [round(cap.y, 3), round(phi_of(e, cap), 1), round(radial(e, cap), 3)] if cap else None}
    vl.update()
    # -------------------------------------------------------------------------------------------- 4. rod deployment + sockets
    for r in rods:
        o = r['door']; Wd = o.matrix_world.copy(); sg = SENSE[r['d']]
        Ropen = Wd @ Matrix.Rotation(math.radians(sg*OPEN_DEG), 4, 'X') @ Wd.inverted()
        Po = Ropen @ r['piv_w']; Fo = Ropen @ r['fit_w']; u = (Wd.to_3x3() @ Vector((1, 0, 0))).normalized()
        def F(k): return Po+(Matrix.Rotation(math.radians(k), 3, u) @ (Fo-Po))
        def gap(k): p = F(k); return radial(e, p)-(case_r(p)+SOCKET_H)
        dirn = 1.0 if radial(e, F(2.0)) < radial(e, F(-2.0)) else -1.0
        k = 0.0; g0 = gap(0.0); hit = None
        while abs(k) < 200.0:
            k2 = k+dirn*1.0
            if gap(k2) <= 0: hit = (k, k2); break
            k = k2
        if hit is None:
            best = min((radial(e, F(dirn*q))-case_r(F(dirn*q)) for q in range(0, 200)))
            raise RuntimeError('%s: rod does not reach the case (closest %.3f m above it)' % (r['o'].name, best))
        a, b = hit
        for _ in range(40):
            m_ = 0.5*(a+b)
            if gap(m_) > 0: a = m_
            else: b = m_
        k_case = 0.5*(a+b)
        # where a duct / harness / accessory is in the way, stop the rod just short of it (>= 4 mm clear) - the socket bracket then
        # stands on whatever is under the fitting (ESTIMATED: the real rods engage brackets on the engine)
        ro = r['o']; Wr = ro.matrix_world.copy()
        verts = [Ropen @ (Wr @ vv.co) for vv in ro.data.vertices]
        ALL = list(under.items())+[('cases', cases)]
        def clear(kk, every=1):
            R3 = Matrix.Rotation(math.radians(kk), 3, u); dmin = 9.0; who = ''
            for p in verts[::every]:
                q = Po+(R3 @ (p-Po))
                for nm, t in ALL:
                    h = t.find_nearest(q, 0.03)
                    if h[0] is not None and h[3] < dmin: dmin = h[3]; who = nm
            return round(dmin, 4), who
        kd = k_case; c0 = clear(kd)
        while c0[0] < 0.004 and abs(kd) > 1.0:
            kd -= dirn*0.5; c0 = clear(kd)
        L = F(kd); r['k'] = kd; r['land'] = L
        dn = Vector((L.x-ENG[e], 0.0, L.z-ZE)).normalized()
        top = L-dn*0.016                                                     # fitting bottom
        surf = None
        for nm, t in ALL:
            h = t.ray_cast(top-dn*0.001, -dn, 0.3)
            if h[0] is not None and (surf is None or h[3] < surf[1]): surf = (nm, h[3])
        base = top-dn*(surf[1]+0.001); post = surf[1]+0.001
        ax_ = Vector((0, 1, 0)); tcs = ax_.cross(dn).normalized()
        v, f = rbox(base+dn*0.002, (0.018, 0.018, 0.0035), axes=(tcs, ax_, dn), r=0.002); sock.add(v, f, 'M_Primer')
        v, f = cylinder(base, top, 0.008 if post < 0.03 else 0.009, n=12); sock.add(v, f, 'M_Alu')
        v, f = cylinder(top-dn*0.006, top, 0.013, n=14); sock.add(v, f, 'M_Alu')
        r['clear_dep'] = c0
        r['clear_swing'] = min((clear(kd*j/8.0, 3) for j in range(0, 8)), key=lambda t: t[0])
        RES['rods'][ro.name] = {'swing_deg': round(kd, 1), 'case_landing_deg': round(k_case, 1), 'land_sta': round(L.y, 3),
                                'land_phi': round(phi_of(e, L), 1), 'fit_r': round(radial(e, L), 3), 'socket_on': surf[0], 'post_m': round(post, 3),
                                'pivot_open_r': round(radial(e, Po), 3), 'clear_deployed': r['clear_dep'], 'clear_swing': r['clear_swing']}
    so = sock.build('ENG_CowlRodSockets_'+e, coll_e)
    # -------------------------------------------------------------------------------------------- 5. clips + export props
    for d, o in doors.items():
        sg = SENSE[d]
        key_rot(o, 'cowl_%s_%s' % (e.lower(), o.name), lambda f, sg=sg: sg*OPEN_DEG*ease(f/float(DOOR_F)))
    for r in rods:
        kd = r['k']
        key_rot(r['o'], 'cowl_%s_%s' % (e.lower(), r['o'].name), lambda f, kd=kd: kd*ease((f-DOOR_F)/float(100-DOOR_F)))
    oo = bpy.data.objects['NAC_OilDoor_'+e]
    key_rot(oo, 'oil_%s_%s' % (e.lower(), oo.name), lambda f: OIL['open']*ease(f/100.0))
    for n in UNDER: bpy.data.objects['%s_%s' % (n, e)]['msfs_group'] = 'undercowl_'+e.lower()
    so['msfs_group'] = 'undercowl_'+e.lower()
    bpy.data.objects['NAC_DoorRInner_'+e]['msfs_node'] = True
    for o in list(doors.values())+[r['o'] for r in rods]+[oo]:
        o['anim'] = ('oil_' if o is oo else 'cowl_')+e.lower()
scn.frame_set(0); vl.update()
# checks: frame 0 = closed / stowed, frame 70 = doors open, 100 = rods on their sockets
chk = {}
for f in (0, 70, 100):
    scn.frame_set(f)
    chk[f] = {o.name: [round(v, 4) for v in o.matrix_world.translation] for o in bpy.data.objects if o.name.startswith('NAC_CowlRodF')}
scn.frame_set(100)
for rn, rr in RES['rods'].items():
    o = bpy.data.objects[rn]; e = rn[-1]
    fit = max(o.data.vertices, key=lambda v: v.co.length)
    rr['fit_r_at_100'] = round(radial(e, o.matrix_world @ fit.co), 3)
scn.frame_set(0); vl.update()
RES['chk'] = chk
RES['t'] = round(time.time()-T0, 1)
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile()
result = RES
