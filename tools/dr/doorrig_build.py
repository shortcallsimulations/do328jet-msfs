# DO328JET main door re-rig r4 (r3 + the panel above the top step removed: the author's side-on 328-100 photo 2026-11-22 shows that panel is
# the FUSELAGE - its screw row runs on across the skin beside the door's lower corner - so the real top step has an open riser and you
# step up onto the doorway sill like any other step; through it you see our own skin in the livery's paint).
# r3: r2 + the author 2026-11-22: "the panel should be white", "yes please for the frame touch fix".
# r2: the author 2026-11-21 after the look-fix sheet, "we might have to go with the other more involved option".
# BACKGROUND, on the main (read only) -> candidate copy.  Sources: TMJ Doors (the stairs hang from the main hinge at the bottom of the
# doorframe; the plug door hangs separately on swinging links), AAIB Bulletin 3/2004 G-BWIR (stairs on a pair of hinge arms pivoting
# roughly in the cabin-floor plane; the door is carried by the stairs and lies beneath them when deployed), TMJ Fig. 6 (open side view:
# the door's hinge end ~0.3 m below the floor, far end ~0.2 m above the ground), the author's open-airstair photo (hinge-end corner low).
#   1. DOOR_MainStairs_L becomes its own animated carrier: origin on the sill line, action door_main_DOOR_MainStairs_L = a copy of the
#      old door motion (+130 deg about the sill line), so the stairs keep exactly today's closed and open poses.  The handrails, stowed
#      rails, flip step and step lights move from DOOR_Main_L to the stairs (world poses unchanged at every frame).
#   2. DOOR_Main_L (+ structure, handle, lever) gets a new door_main action: the old motion composed with a lowering rotation about a
#      point near the door's far end (open pose (2.30, 0.80)), -12 deg at frame 92, eased in from frame 44 (door clear of the frame).
#      Open: ~118 deg, hinge end ~0.3 m lower and ~0.15 m inboard, far end where it was.  Frames 0-44 and the closed pose unchanged.
#   3. Stairs top: the panel above the top step stays as the threshold riser but takes the fuselage paint behind it (photo: navy);
#      both side plates end level with the top step (open z = top tread top + 12 mm, capped) except a hinge-arm stub at their inboard
#      end (original outline there); + a 4 mm white soffit under the steps along the side plates' bottom edge, from the top step to open x 1.98
#      (short of the viewing-device housing on the door), since the door no longer covers it.
#   r3: (a) the panel above the top step stays white (no fuselage paint); (b) frame touches that were already in the main: the door's
#       bottom edge ran 14 mm through the sill lining at frames 27-29 and the stairs' top grazed the frame's lower flange at 29-38 -> the
#       door pushes a further 35 mm outboard at the start of the swing (frames 14-24, after the 25 mm unseat; a lift was tried and hits
#       the skin above the cut-out), faded out over 44-70, so its closed and open poses are unchanged; the stairs keep their path and the
#       hinge stubs get a 30 mm chamfer on the inboard-top corner (the corner that grazed the flange); the
#       door's forward edge web outer face (DOOR_MainStructure_L, closed y 5.101) slid coplanar over the frame stops at 37-46 -> only the
#       vertices ON that plane (|y - 5.101| < 0.6 mm) move 2.5 mm inboard.
#   4. Checks: world poses of every moved-but-unchanged part at frames 0..100; clash (BVH overlap) door vs stairs group and door vs
#      fuselage / frame / jamb / sill at frames 0..100 step 4 against the same counts on the main; door lowest point vs the ground.
#   blender -b <MAIN> --python doorrig_build.py -- <out.blend> <log.json> <open_geo.npz>
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG, GEO = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene
TAG = 'doorrig r4 2026-11-22'
DELTA = math.radians(12.0); C_OPEN = Vector((2.30, 5.48, 0.80)); G0, G1 = 44, 92; GROUND = 0.523
PUSH = 0.035                                                                  # extra outboard travel (m) at the start of the swing
def sm(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def OD(f): return Vector((PUSH * sm((f - 14) / 10.0) * (1 - sm((f - 44) / 26.0)), 0, 0))     # door: in over 14-24, out over 44-70
def OS(f): return Vector((0.0, 0.0, 0.0))                                   # stairs keep their old path (the hinge-stub chamfer clears the frame flange)
FR = list(range(0, 101, 4)) + [100]
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': [], 'params': {'delta_deg': 12.0, 'c_open': list(C_OPEN), 'g_frames': [G0, G1], 'push_m': PUSH}}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type,)
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots))
def mdiff(A, B): return max(abs(x - y) for ra, rb in zip(A, B) for x, y in zip(ra, rb))
def tri_world(o):
    me = o.data; M = o.matrix_world
    if abs(M.to_3x3().determinant()) < 1e-9: return None
    V = [M @ v.co for v in me.vertices]; return BVHTree.FromPolygons(V, [tuple(p.vertices) for p in me.polygons])
def group_bvh(names):
    out = []
    for n in names:
        o = D.objects.get(n)
        if o is None or o.hide_render: continue
        b = tri_world(o)
        if b is not None: out.append((n, b))
    return out
def overlaps(G1_, G2_):
    tot = 0; per = {}
    for n1, b1 in G1_:
        for n2, b2 in G2_:
            k = len(b1.overlap(b2))
            if k: per['%s|%s' % (n1, n2)] = k; tot += k
    return tot, per
LEAF = ['DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainHandle_L', 'DOOR_MainHandleLever_L']
STG = ['DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L']
FUSG = ['FUS_Fuselage', 'FUS_DoorFrameMain_L', 'FUS_DoorJambMain_L', 'FUS_DoorSillMain_L']
TO_STAIRS = ['DOOR_MainRails_L', 'DOOR_MainRailsStowed_L', 'DOOR_MainFlipStep_L', 'DOOR_MainStepLights_L']
def clash_scan(tag):
    out = {}
    for f in FR:
        sc.frame_set(f)
        L = group_bvh(LEAF); S = group_bvh(STG); F = group_bvh(FUSG)
        ls, lsp = overlaps(L, S); lf, lfp = overlaps(L, F); sf, sfp = overlaps(S, F)
        zmin = min((o.matrix_world @ v.co).z for n in LEAF for o in [D.objects[n]] for v in o.data.vertices)
        out[f] = {'leaf_stairs': ls, 'leaf_fus': lf, 'stairs_fus': sf, 'leaf_zmin': round(zmin, 4), 'ls_pairs': lsp, 'lf_pairs': lfp, 'sf_pairs': sfp}
    sc.frame_set(0); return out
try:
    R['src_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    O = D.objects; door = O['DOOR_Main_L']; st = O['DOOR_MainStairs_L']
    kids = sorted(c.name for c in door.children); R['door_children_before'] = kids
    unknown = [k for k in kids if k not in TO_STAIRS + ['DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_MainHandle_L', 'DOOR_MainHandleLever_L']]
    if unknown: raise RuntimeError('unexpected door children %r' % unknown)
    if st.data.users != 1: raise RuntimeError('stairs mesh shared')
    M0 = door.matrix_world.copy()
    if mdiff(M0.to_3x3(), Matrix.Identity(3)) > 1e-6: raise RuntimeError('door rotated at frame 0')
    loc0 = M0.translation.copy()
    HIER = [o.name for o in O if o.name.startswith('DOOR_Main')]
    FP0 = {o.name: fp(o) for o in O if o.library is None and o.name not in ('DOOR_MainStairs_L', 'DOOR_MainStructure_L')}
    # world poses before (every frame) + clash baseline on the main
    WB = {n: [] for n in HIER}; MOLD = []
    for f in range(101):
        sc.frame_set(f); MOLD.append(door.matrix_world.copy())
        for n in HIER: WB[n].append(O[n].matrix_world.copy())
    sc.frame_set(0)
    R['clash_before'] = clash_scan('before')
    # ------------------------------------------------ 1. stairs carrier
    ad = door.animation_data; old = ad.action; oslot = ad.action_slot
    sact = old.copy(); sact.name = 'door_main_DOOR_MainStairs_L'
    stc = [c for c in st.children]
    for c in stc: c.matrix_parent_inverse = M0.inverted() @ c.matrix_parent_inverse
    st.data.transform(Matrix.Translation(-loc0))
    st.parent = None; st.matrix_parent_inverse = Matrix.Identity(4)
    st.rotation_mode = door.rotation_mode; st.location = loc0; st.rotation_euler = (0, 0, 0); st.scale = (1, 1, 1)
    D.actions.remove(sact)
    sact = D.actions.new('door_main_DOOR_MainStairs_L'); sslot = sact.slots.new(id_type='OBJECT', name=st.name)
    st.animation_data_create(); st.animation_data.action = sact; st.animation_data.action_slot = sslot
    for f in range(101):
        Ms = Matrix.Translation(OS(f)) @ MOLD[f]
        st.location = Ms.translation; st.rotation_euler = (0.0, math.atan2(Ms[0][2], Ms[0][0]), 0.0)
        st.keyframe_insert('location', frame=f); st.keyframe_insert('rotation_euler', frame=f)
    for fc in anim_utils.action_get_channelbag_for_slot(sact, sslot).fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for n in TO_STAIRS:
        mpi = O[n].matrix_parent_inverse.copy(); mb = O[n].matrix_basis.copy()
        O[n].parent = st; O[n].matrix_parent_inverse = mpi; O[n].matrix_basis = mb     # the RNA setter recomputes parentinv from the stale parent matrix
    # ------------------------------------------------ 2. door: new motion
    old.name = 'door_main_DOOR_Main_L__pre_doorrig'; old.use_fake_user = True
    nact = D.actions.new('door_main_DOOR_Main_L')
    slot = nact.slots.new(id_type='OBJECT', name=door.name)
    ad.action = nact; ad.action_slot = slot
    C_loc = MOLD[100].inverted() @ C_OPEN
    THETA = []
    for f in range(101):
        t = min(max((f - G0) / (G1 - G0), 0.0), 1.0); g = t * t * (3 - 2 * t)
        Cw = MOLD[f] @ C_loc
        Mn = Matrix.Translation(OD(f)) @ Matrix.Translation(Cw) @ Matrix.Rotation(-DELTA * g, 4, 'Y') @ Matrix.Translation(-Cw) @ MOLD[f]
        th = math.atan2(Mn[0][2], Mn[0][0]); THETA.append(th)
        door.location = Mn.translation; door.rotation_euler = (0.0, th, 0.0)
        door.keyframe_insert('location', frame=f); door.keyframe_insert('rotation_euler', frame=f)
    cb = anim_utils.action_get_channelbag_for_slot(nact, slot)
    for fc in cb.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    R['door_open_deg'] = round(math.degrees(THETA[100]), 3)
    # ------------------------------------------------ 3. stairs top
    sc.frame_set(100); Wst = st.matrix_world.copy(); sc.frame_set(0)
    Wo = lambda co: Wst @ co; Wi = Wst.inverted(); W3 = Wst.to_3x3()
    me = st.data; mats = [s.material.name if s.material else '' for s in st.material_slots]
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.get('UV_TEX')
    # a. the panel above the top step: connected components entirely inside its open-pose box
    seen = set(); kill = []
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        P = [Wo(v.co) for g in comp for v in g.verts]
        if all(1.108 < p.x < 1.134 and 1.550 < p.z < 1.728 for p in P): kill += comp
    R['riser_faces'] = len(kill); R['riser'] = 'removed (open riser)'
    if not 50 <= len(kill) <= 1000: R['problems'].append('riser faces %d' % len(kill))
    # r4: removed (open riser; the panel in the photos is the fuselage below the doorway)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # b. side plates level with the top step
    ztread = max(Wo(f.calc_center_median()).z for f in bm.faces if mats[f.material_index] == 'M_Tread' and (W3 @ f.normal).normalized().z > 0.95
                 and Wo(f.calc_center_median()).z < 1.65)
    ZC = ztread + 0.012; R['top_tread_z_open'] = round(ztread, 4); R['plate_cut_z_open'] = round(ZC, 4)
    Wc = lambda co: Vector((co.x + loc0.x, co.y + loc0.y, co.z + loc0.z))       # mesh -> closed world (y unchanged)
    def plate_face(f):
        ys = [Wc(v.co).y for v in f.verts]; n = f.normal; cy = sum(ys) / len(ys)
        if all(5.2455 <= y <= 5.2605 for y in ys): return not (n.y < -0.9 and cy > 5.255)
        if all(5.6995 <= y <= 5.7145 for y in ys): return not (n.y > 0.9 and cy < 5.705)
        return False
    PF = [f for f in bm.faces if plate_face(f)]; R['plate_faces_before'] = len(PF)
    # plate bottom chain (open pose) for the soffit, from the outer face y = 5.246 before the cut
    OF = [f for f in PF if all(abs(Wc(v.co).y - 5.246) < 0.001 for v in f.verts)]
    ec = {}
    for f in OF:
        for e in f.edges: ec[e] = ec.get(e, 0) + 1
    bv = {v for e, c in ec.items() if c == 1 for v in e.verts}
    zt = lambda x: 1.717 + (x - 1.155) * (1.092 - 1.717) / (2.255 - 1.155)
    chain = sorted([(Wo(v.co).x, Wo(v.co).z) for v in bv if 1.10 <= Wo(v.co).x <= 2.24 and Wo(v.co).z < zt(Wo(v.co).x) - 0.05])
    R['soffit_chain_n'] = len(chain); R['soffit_chain_ends'] = [[round(c, 3) for c in chain[0]], [round(c, 3) for c in chain[-1]]] if chain else None
    pv = {v for f in PF for v in f.verts}; pe = {e for f in PF for e in f.edges}
    A_ = Wi; co_m = A_ @ Vector((1.2, 5.48, ZC)); no_m = (A_.to_3x3() @ Vector((0, 0, 1))).normalized()
    res = bmesh.ops.bisect_plane(bm, geom=list(pv) + list(pe) + PF, dist=1e-6, plane_co=co_m, plane_no=no_m, clear_outer=True, clear_inner=False)
    cut_e = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    cap = bmesh.ops.holes_fill(bm, edges=cut_e, sides=0)['faces']; R['cap_faces'] = len(cap)
    wi = mats.index('M_StairWhite')
    for f in cap:
        f.material_index = wi
        if (W3 @ f.normal).z < 0: f.normal_flip()
        if uvl is not None:
            for l in f.loops:
                src = next((l2 for l2 in l.vert.link_loops if l2.face is not f), None)
                if src is not None: l[uvl].uv = src[uvl].uv.copy()
    # c. soffit: 4 mm slab, 3-7 mm above the plates' bottom edge, between the plates' inner faces; starts under the top tread's back edge
    uv0 = None
    if uvl is not None:
        for f in PF:
            if f.is_valid: uv0 = f.loops[0][uvl].uv.copy(); break
    pts = [(1.103, 1.530)] + [c for c in chain if 1.112 < c[0] <= 1.98]     # stops short of the viewing-device housing (open x 2.0-2.2)
    Y0, Y1 = 5.2615, 5.6985
    def V(x, z, y): return bm.verts.new(Wi @ Vector((x, y, z)))
    lo = [(V(x, z + 0.003, Y0), V(x, z + 0.003, Y1)) for x, z in pts]; hi = [(V(x, z + 0.007, Y0), V(x, z + 0.007, Y1)) for x, z in pts]
    sof = []
    for i in range(len(pts) - 1):
        sof.append(bm.faces.new((lo[i][0], lo[i + 1][0], lo[i + 1][1], lo[i][1])))     # underside
        sof.append(bm.faces.new((hi[i][0], hi[i][1], hi[i + 1][1], hi[i + 1][0])))     # top
        sof.append(bm.faces.new((lo[i][0], hi[i][0], hi[i + 1][0], lo[i + 1][0])))     # fwd edge
        sof.append(bm.faces.new((lo[i][1], lo[i + 1][1], hi[i + 1][1], hi[i][1])))     # aft edge
    sof.append(bm.faces.new((lo[0][0], lo[0][1], hi[0][1], hi[0][0]))); sof.append(bm.faces.new((lo[-1][0], hi[-1][0], hi[-1][1], lo[-1][1])))
    bm.normal_update()
    # orient (open pose): underside down, top up, side edges away from the slab's centre plane, ends along the chain away from it
    Wi3 = Wi.to_3x3(); nseg = len(pts) - 1; nfl = 0
    for k, f in enumerate(sof):
        if k < 4 * nseg:
            i = k // 4; r = k % 4
            if r == 0: want = Vector((0, 0, -1))
            elif r == 1: want = Vector((0, 0, 1))
            else: want = Vector((0, -1 if r == 2 else 1, 0))
            if r in (0, 1):
                d = Vector((pts[i + 1][0] - pts[i][0], 0, pts[i + 1][1] - pts[i][1])).normalized()
                nrm = Vector((-d.z, 0, d.x)) if r == 1 else Vector((d.z, 0, -d.x))
                if nrm.z * want.z < 0: nrm = -nrm
                want = nrm
        else:
            j0, j1 = (0, 1) if k == 4 * nseg else (nseg, nseg - 1)
            want = Vector((pts[j0][0] - pts[j1][0], 0, pts[j0][1] - pts[j1][1])).normalized()
        if f.normal.dot(Wi3 @ want) < 0: f.normal_flip(); nfl += 1
        f.material_index = wi
        if uvl is not None and uv0 is not None:
            for l in f.loops: l[uvl].uv = uv0
    R['soffit_faces'] = len(sof); R['soffit_flipped'] = nfl
    # d. hinge-arm stubs (AAIB: the stairs hang on a pair of channel-section hinge arms pivoting near the floor plane): the side plates'
    #    inboard end keeps its original outline above the cut (open x 1.065-1.135, up to 1.75) as a closed prism per plate.
    #    (No threshold plate: anything rigid with the stairs inboard of open x 1.065 runs into the closed door's hinge end.)
    def zt2(x): return 1.717 + (x - 1.155) * (1.75 - 1.717) / (1.115 - 1.155)
    # r3: 30 mm chamfer on the inboard-top corner: that corner swept 3 mm through the frame's lower inboard flange early in the swing (main too)
    POLY = [(1.0805, ZC - 0.002), (1.135, ZC - 0.002), (1.135, zt2(1.135)), (1.115, 1.750), (1.095, 1.750), (1.065, 1.720), (1.067, 1.610), (1.077, 1.579)]
    def prism(poly, y0, y1, mi, uv):
        a_ = [bm.verts.new(Wi @ Vector((x, y0, z))) for x, z in poly]; b_ = [bm.verts.new(Wi @ Vector((x, y1, z))) for x, z in poly]
        out = [bm.faces.new(a_), bm.faces.new(b_[::-1])]
        for i in range(len(poly)):
            j = (i + 1) % len(poly); out.append(bm.faces.new((a_[i], b_[i], b_[j], a_[j])))
        bm.normal_update()
        cen = Wi @ Vector((sum(p[0] for p in poly) / len(poly), (y0 + y1) / 2, sum(p[1] for p in poly) / len(poly)))
        for f in out:
            if f.normal.dot(f.calc_center_median() - cen) < 0: f.normal_flip()
            f.material_index = mi
            if uvl is not None and uv is not None:
                for l in f.loops: l[uvl].uv = uv
        return out
    stubs = prism(POLY, 5.246, 5.260, wi, uv0) + prism(POLY, 5.700, 5.714, wi, uv0)
    R['stub_faces'] = len(stubs)
    bm.to_mesh(me); me.update(); bm.free()
    st['doorrig'] = ('%s: own carrier on the sill line (action door_main_DOOR_MainStairs_L = the old door motion); top riser in fuselage paint, side plates '
                     'end at the top step (open z %.3f) + hinge-arm stubs, soffit under the steps') % (TAG, ZC)
    st['pose'] = 'own hinge on the sill line: +130 deg about local Y (same as the old door); carries rails, flip step, step lights'
    door['open_motion'] = ('Plug door on swinging links (TMJ Doors, AAIB 3/2004): frames 0-44 as before (handle, unseat, first part of the swing); 44-92 the old swing about the sill '
                           'line composed with a lowering rotation about a point near the far end (open (2.30, 0.80)), eased to -12 deg -> open ~%.1f deg, '
                           'hinge end ~0.3 m below the floor (TMJ Fig. 6 / the author\'s photo). Stairs are a separate carrier.' % math.degrees(THETA[100]))
    door['open_angle_deg'] = '%.1f' % math.degrees(THETA[100]); door['doorrig'] = TAG
    # e. the door's forward edge web: outer face (closed y 5.101) inset 2.5 mm so it no longer slides coplanar over the frame stops
    stc_ = O['DOOR_MainStructure_L']; Mc = stc_.matrix_world.copy(); Mci = Mc.inverted(); nin = 0
    for v in stc_.data.vertices:
        w = Mc @ v.co
        if abs(w.y - 5.101) < 0.0006: w.y += 0.0025; v.co = Mci @ w; nin += 1
    stc_.data.update(); R['web_inset_verts'] = nin
    if not 4 <= nin <= 2000: R['problems'].append('web inset verts %d' % nin)
    stc_['doorrig'] = '%s: forward edge web outer face inset 2.5 mm (was coplanar with the frame stops during the swing)' % TAG
    # ------------------------------------------------ 4. checks
    bad = {}
    for n in HIER:
        if n in LEAF: continue
        worst = 0.0
        for f in range(0, 101, 2):
            sc.frame_set(f); m = O[n].matrix_world
            exp = Matrix.Translation(OS(f)) @ WB[n][f]
            if n == 'DOOR_MainStairs_L': worst = max(worst, mdiff(m @ Matrix.Translation(-loc0), exp))
            else: worst = max(worst, mdiff(m, exp))
        if worst > 1e-4: bad[n] = round(worst, 6)
    sc.frame_set(0)
    R['stairs_group_pose_changed'] = bad
    if bad: R['problems'].append('stairs group poses changed %r' % bad)
    lw = {}
    for n in LEAF:
        worst = 0.0
        for f in range(0, G0 + 1):
            sc.frame_set(f); worst = max(worst, mdiff(O[n].matrix_world, Matrix.Translation(OD(f)) @ WB[n][f]))
        lw[n] = round(worst, 6)
    sc.frame_set(0); R['leaf_frames_0_G0_diff'] = lw
    if max(lw.values()) > 1e-4: R['problems'].append('door frames 0-%d changed' % G0)
    R['clash_after'] = clash_scan('after')
    news = []
    for f in FR:
        b = R['clash_before'][f]; c = R['clash_after'][f]
        if c['leaf_fus'] > b['leaf_fus']: news.append('f%d leaf-fus %d>%d %r' % (f, c['leaf_fus'], b['leaf_fus'], c['lf_pairs']))
        if c['stairs_fus'] > b['stairs_fus']: news.append('f%d stairs-fus %d>%d %r' % (f, c['stairs_fus'], b['stairs_fus'], c['sf_pairs']))
        if c['leaf_stairs'] > b['leaf_stairs']: news.append('f%d leaf-stairs %d>%d %r' % (f, c['leaf_stairs'], b['leaf_stairs'], c['ls_pairs']))
        if c['leaf_zmin'] < GROUND + 0.10: news.append('f%d door %.3f above ground' % (f, c['leaf_zmin'] - GROUND))
    R['clash_new'] = news
    R['fixed_touches_after'] = {f: {'leaf_fus': c['lf_pairs'], 'stairs_fus': c['sf_pairs']} for f, c in R['clash_after'].items() if c['leaf_fus'] or c['stairs_fus']}
    if news: R['problems'].append('%d new clashes' % len(news))
    FP1 = {o.name: fp(o) for o in O if o.library is None and o.name not in ('DOOR_MainStairs_L', 'DOOR_MainStructure_L')}
    R['other_meshes_unchanged'] = FP0 == FP1
    if not R['other_meshes_unchanged']: R['problems'].append('mesh changed: %r' % [k for k in FP0 if FP0.get(k) != FP1.get(k)][:10])
    # open-pose geometry for the cloud overlays (Fig. 6, photo)
    sc.frame_set(100); A = {}
    for n in LEAF + STG:
        o = O.get(n)
        if o is None: continue
        M = o.matrix_world; me2 = o.data
        A['V|' + n] = np.array([(M @ v.co)[:] for v in me2.vertices], np.float32)
        A['L|' + n] = np.array([len(p.vertices) for p in me2.polygons], np.int32)
        A['I|' + n] = np.array([i for p in me2.polygons for i in p.vertices], np.int32)
        A['M|' + n] = np.array([p.material_index for p in me2.polygons], np.int16)
    sc.frame_set(0)
    os.makedirs(os.path.dirname(GEO), exist_ok=True); np.savez_compressed(GEO, **A)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_md5_after'] = md5f(D.filepath); R['src_unchanged'] = R['src_md5_after'] == R['src_md5']
    R['out'] = OUT; R['ok'] = not R['problems'] and R['src_unchanged']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(LOG, 'w'), indent=1, default=str); print('DOORRIG_BUILD', R.get('ok'))
