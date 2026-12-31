# DO328JET main door r8c (the author 2026-11-29 on the floor-slot sheet: "Yes" = two-pivot hinge + grey entry floor).  BACKGROUND, on MAIN
# (read only) -> r8c candidate copy.  Main untouched.  Geometry from cloud gen8c.py (r8c_parts.json).
#   0. Stairs: TWO pivots.  New object DOOR_MainArm_L = the two hinge arms (r7's fins, photo shape) turning about r7's floor pin
#      A0 (0.735, 1.695) through the r7 floor slots (unchanged); the stairs hang on the arms' outer ends at J (open (1.100, 1.653)).
#      Open pose = r7 (photo), stowed = entrance-pano fit (as r8).  Arm 133.4 deg, stairs 112.2 deg, both on r7's angle profile.
#      Old stairs action kept as door_main_DOOR_MainStairs_L__pre_r8c.
#   1. Stairs mesh: r7 fins, their 4 pin heads and the strut stud move to the arm (fins rebuilt: top edge 1-3 deg lower between the
#      pin and the crown so the folded arm clears the floor); clevis lugs (fin leg below J, 6 mm plates either side of each arm, r7's
#      lightening hole) + J pin heads added; side plates trimmed (r8).
#   2b. Folded handrails straight (r8b).   3. Door upper inner housing shallower (r8).
#   4. Floor: NO change (r7 slots).  4b. New CAB_EntryFloor: grey 1.5 mm entry floor plate (M_EntryFloor) + alu edge strip.
#   5. Gas strut: same wall bracket, stud on the aft ARM; body 0.35 / rod 0.37 m; actions re-baked.
#   Checks: poses of everything else unchanged; stairs open pose unchanged, stowed = pano fit; arm / stairs share J every frame; strut on
#   the stud every frame; clash scan every 2nd frame vs the main baseline (arm counted with the stairs); FA pan DEPLOYED frames 0-50;
#   other meshes unchanged.
#   blender -b <main.blend> --python r8c_build.py -- <r8c_parts.json> <out.blend> <log.json>
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
a = sys.argv[sys.argv.index('--') + 1:]; PARTS, OUT, LOG = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; O = D.objects
TAG = 'door r8c 2026-11-29'
P = json.load(open(PARTS))
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'parts': PARTS, 'problems': []}
ARMN = 'DOOR_MainArm_L'; PLATEN = 'CAB_EntryFloor'
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type,)
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest())
def mdiff(A, B): return max(abs(x - y) for ra, rb in zip(A, B) for x, y in zip(ra, rb))
def comps(bm):
    bm.faces.index_update(); seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        out.append(comp)
    return out
def add_geom(bm, Minv, g, mi, uvl, uv):
    vs = [bm.verts.new(Minv @ Vector(p)) for p in g['v']]; new = []
    for f in g['f']:
        try: nf = bm.faces.new([vs[i] for i in f])
        except ValueError: continue
        nf.material_index = mi; nf.smooth = False; new.append(nf)
        if uvl is not None and uv is not None:
            for l in nf.loops: l[uvl].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=new)
    return new
LEAF = ['DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainHandle_L', 'DOOR_MainHandleLever_L']
STG = ['DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L', ARMN]
FUSG = ['FUS_Fuselage', 'FUS_DoorFrameMain_L', 'FUS_DoorJambMain_L', 'FUS_DoorSillMain_L']
NEARG = FUSG + ['CAB_Liner', 'CAB_MainDoorSill', 'CAB_Floor', 'FUS_DoorSeals', 'FUS_DoorJambPads_L', 'CAB_BulkheadEntranceL', 'CAB_FASeatUnit', 'CAB_FASeatPanel',
         'CAB_FASeatPan', 'CAB_FASeatCushions', 'CAB_FACurtain', 'CAB_PartitionFwd', 'CAB_SidewallPanels_L', 'CAB_FloorBeams', 'CAB_Frames', 'CAB_SeatTracks']
def _near(o):
    if o.type != 'MESH' or o.library is not None or o.hide_render or o.name == 'INT_EnvOccluder' or o.name.startswith('DOOR_') or o.name.startswith('CUT'): return False
    if not (o.name.startswith('CAB_') or o.name.startswith('INT_') or o.name.startswith('LIGHT_')): return False
    W = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(p[i] for p in W) for i in range(3)]; hi = [max(p[i] for p in W) for i in range(3)]
    return hi[0] > -0.40 and lo[0] < 1.40 and hi[1] > 4.90 and lo[1] < 6.10 and hi[2] > 1.50 and lo[2] < 3.80
def near_names(): return [n for n in NEARG if n in O] + sorted(o.name for o in O if _near(o) and o.name not in NEARG)
STRUT = ['DOOR_MainStrutBody_L', 'DOOR_MainStrutRod_L']
FR = list(range(0, 101, 2))
def tri_world(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    if abs(M.to_3x3().determinant()) < 1e-9: oe.to_mesh_clear(); return None
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F) if F else None
def group_bvh(names):
    out = []
    for n in names:
        o = O.get(n)
        if o is None or o.hide_render or o.type != 'MESH': continue
        b = tri_world(o)
        if b is not None: out.append((n, b))
    return out
ALIAS = {ARMN: 'DOOR_MainStairs_L'}           # the arms were part of the stairs mesh before (r7 fins): compare them as stairs
def overlaps(G1, G2):
    tot = 0; per = {}
    for n1, b1 in G1:
        for n2, b2 in G2:
            if n1 == n2: continue
            k = len(b1.overlap(b2))
            if k:
                key = '%s|%s' % (ALIAS.get(n1, n1), ALIAS.get(n2, n2)); per[key] = per.get(key, 0) + k; tot += k
    return tot, per
def clash_scan():
    out = {}; sc.frame_set(0); NE = near_names(); NX = [n for n in NE if n not in FUSG]
    F = group_bvh(FUSG); N = group_bvh(NE); X = group_bvh(NX)
    for f in FR:
        sc.frame_set(f)
        L = group_bvh(LEAF); S = group_bvh(STG); T = group_bvh(STRUT)
        ls, lsp = overlaps(L, S); lf, lfp = overlaps(L, F); sf, sfp = overlaps(S, F)
        tn, tnp = overlaps(T, N + L + S) if T else (0, {})
        sx, sxp = overlaps(S, X); lx, lxp = overlaps(L, X)
        out[f] = {'leaf_stairs': ls, 'leaf_fus': lf, 'stairs_fus': sf, 'strut_any': tn, 'stairs_cab': sx, 'leaf_cab': lx, 'ls_pairs': lsp, 'lf_pairs': lfp,
                  'sf_pairs': sfp, 'st_pairs': tnp, 'sx_pairs': sxp, 'lx_pairs': lxp}
    sc.frame_set(0); return out
def arm_vs_stairs(frames):
    out = {}
    for f in frames:
        sc.frame_set(f)
        A = group_bvh([ARMN]); S = group_bvh([n for n in STG if n != ARMN])
        tot = 0; per = {}
        for n1, b1 in A:
            for n2, b2 in S:
                k = len(b1.overlap(b2))
                if k: per[n2] = k; tot += k
        if tot: out[f] = per
    sc.frame_set(0); return out
def pan_deployed_scan(frames):
    pan = O['CAB_FASeatPan']; r0 = pan.rotation_euler[0]; out = {}
    try:
        pan.rotation_euler[0] = 0.0; bpy.context.view_layer.update()
        for f in frames:
            sc.frame_set(f); pb = group_bvh(['CAB_FASeatPan', 'CAB_FASeatCushions']); S = group_bvh(STG + STRUT)
            n, per = overlaps(pb, S)
            if n: out[f] = per
    finally:
        pan.rotation_euler[0] = r0; bpy.context.view_layer.update(); sc.frame_set(0)
    return out
def key_linear(act, sl):
    for fc in anim_utils.action_get_channelbag_for_slot(act, sl).fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
try:
    R['src_md5'] = md5f(D.filepath)
    if ARMN in O or PLATEN in O: raise RuntimeError('main already has %s / %s' % (ARMN, PLATEN))
    sc.frame_set(0)
    st = O['DOOR_MainStairs_L']; dst = O['DOOR_MainStructure_L']
    HIER = [o.name for o in O if o.name.startswith('DOOR_Main') and o.type == 'MESH']
    CHG = {'DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_MainStrutBody_L', 'DOOR_MainStrutRod_L', 'DOOR_MainRailsStowed_L'}
    FP0 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG}
    WB = {n: [] for n in HIER}
    for f in range(101):
        sc.frame_set(f)
        for n in HIER: WB[n].append(O[n].matrix_world.copy())
    sc.frame_set(0)
    OPENM = WB['DOOR_MainStairs_L'][100].copy()
    R['open_matches_parts'] = round(mdiff(OPENM, Matrix(P['open_M'])), 7)
    if R['open_matches_parts'] > 1e-5: raise RuntimeError('main open pose differs from the parts file %r' % R['open_matches_parts'])
    R['clash_before'] = clash_scan()
    R['pan_deployed_before'] = pan_deployed_scan(range(0, 51, 2))
    # ---------------------------------------------------------------- 0. stairs: new action (hung on the arms' ends)
    sad = st.animation_data; olda = sad.action
    olda.name = 'door_main_DOOR_MainStairs_L__pre_r8c'; olda.use_fake_user = True
    na_ = D.actions.new('door_main_DOOR_MainStairs_L'); ns_ = na_.slots.new(id_type='OBJECT', name=st.name)
    sad.action = na_; sad.action_slot = ns_
    if st.rotation_mode != 'XYZ': raise RuntimeError('stairs rotation mode %s' % st.rotation_mode)
    for f, fr in enumerate(P['stairs_frames']):
        st.location = Vector(fr['loc']); st.rotation_euler = (0.0, fr['ry'], 0.0)
        st.keyframe_insert('location', frame=f); st.keyframe_insert('rotation_euler', frame=f)
    key_linear(na_, ns_)
    st['r8c_hinge'] = '%s: two pivots - hinge arms (%s) turn %.1f deg about the floor pin A0 %r, the stairs hang on the arms\' ends at J (open %r) and turn %.1f deg' % (
        TAG, ARMN, -P['arm_swing_deg'], P['A0'], P['J_open'], -P['stairs_swing_deg'])
    sc.frame_set(100); R['open_pose_diff'] = round(mdiff(st.matrix_world, OPENM), 7)
    sc.frame_set(0); R['stowed_pose_diff'] = round(mdiff(st.matrix_world, Matrix(P['stowed_M'])), 7)
    if R['open_pose_diff'] > 1e-5 or R['stowed_pose_diff'] > 1e-5: raise RuntimeError('stairs poses %r %r' % (R['open_pose_diff'], R['stowed_pose_diff']))
    # ---------------------------------------------------------------- 1. stairs mesh: fins / pin heads / stud out, lugs / J pins / side plates in
    me = st.data; mats = [s.material.name if s.material else '' for s in st.material_slots]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.active
    Wo = lambda co: OPENM @ co
    wi = mats.index('M_StairWhite'); ai = mats.index('M_Alu')
    kill = []; nfin = nboss = nside = nstud = 0; uv_white = None; uv_alu = None; carry = []      # carry: faces for the arm (world open, uv, mat)
    for comp in comps(bm):
        Pw = [Wo(v.co) for f in comp for v in f.verts]
        xs = [p.x for p in Pw]; ys = [p.y for p in Pw]; zs = [p.z for p in Pw]; ms = {f.material_index for f in comp}
        cx, cy, cz = sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs)
        inslab = (5.245 < min(ys) and max(ys) < 5.261) or (5.699 < min(ys) and max(ys) < 5.715)
        if ms == {wi} and inslab and 0.70 < min(xs) and max(xs) < 1.15 and 1.55 < min(zs) and max(zs) < 1.83:
            uv_white = uv_white or comp[0].loops[0][uvl].uv.copy(); kill += comp; nfin += 1
        elif ms == {ai} and abs(cx - 0.735) < 0.01 and abs(cz - 1.695) < 0.01:
            uv_alu = uv_alu or comp[0].loops[0][uvl].uv.copy(); kill += comp; nboss += 1; carry.append(comp)
        elif ms == {ai} and abs(cx - 0.920) < 0.012 and abs(cz - 1.780) < 0.012 and 5.712 < min(ys) and max(ys) < 5.722:
            kill += comp; nstud += 1; carry.append(comp)
        elif ms == {wi} and inslab and 0.95 < min(xs) and max(xs) > 2.10 and 0.80 < min(zs) and max(zs) < 1.57:
            uv_white = uv_white or comp[0].loops[0][uvl].uv.copy(); kill += comp; nside += 1
    R['stairs_removed'] = {'fins': nfin, 'pin_heads': nboss, 'stud_parts': nstud, 'side_plates': nside, 'faces': len(kill)}
    if nfin != 2 or nboss != 4 or nside != 2 or nstud != 2: raise RuntimeError('stairs removal %r' % R['stairs_removed'])
    carried = [[([tuple(Wo(v.co)) for v in f.verts], [tuple(l[uvl].uv) for l in f.loops], f.material_index, f.smooth) for f in comp] for comp in carry]
    bmesh.ops.delete(bm, geom=list({f for f in kill}), context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    Minv = OPENM.inverted(); nadd = 0
    for g in P['lugs']: nadd += len(add_geom(bm, Minv, g, wi, uvl, uv_white))
    for g in P['jpins']: nadd += len(add_geom(bm, Minv, g, ai, uvl, uv_alu))
    for g in P['sideplates']: nadd += len(add_geom(bm, Matrix.Identity(4), g, wi, uvl, uv_white))        # already in local coords
    R['stairs_added_faces'] = nadd
    bm.to_mesh(me); me.update(); bm.free()
    st['r8c'] = '%s: hinge fins / their pin heads / the strut stud moved to %s; clevis lugs (fin leg below J, r7 lightening hole) + J pin heads added; side plates trimmed at the far end (r8)' % (TAG, ARMN)
    # ---------------------------------------------------------------- 1b. the arm object
    org = Vector(P['arm_origin'])
    am = D.meshes.new(ARMN); am.materials.append(D.materials['M_StairWhite']); am.materials.append(D.materials['M_Alu'])
    ab = bmesh.new(); aul = ab.loops.layers.uv.new('UV_TEX'); Mo = Matrix.Translation(-org)
    na = 0
    for g in P['arm_plates']: na += len(add_geom(ab, Matrix.Identity(4), g, 0, aul, uv_white))        # already arm-local
    for comp in carried:
        vmap = {}
        for vs, uvs, mi_, sm in comp:
            vv = []
            for c in vs:
                k = tuple(round(x, 7) for x in c)
                if k not in vmap: vmap[k] = ab.verts.new(Mo @ Vector(c))
                vv.append(vmap[k])
            try: nf = ab.faces.new(vv)
            except ValueError: continue
            nf.material_index = 0 if mats[mi_] == 'M_StairWhite' else 1; nf.smooth = sm; na += 1
            for l, uv in zip(nf.loops, uvs): l[aul].uv = uv
    ab.to_mesh(am); am.update(); ab.free()
    arm = D.objects.new(ARMN, am)
    for c in st.users_collection: c.objects.link(arm)
    arm.location = org; arm.rotation_mode = 'XYZ'; arm.rotation_euler = (0.0, 0.0, 0.0)
    arm.animation_data_create(); aa = D.actions.new('door_main_' + ARMN); asl = aa.slots.new(id_type='OBJECT', name=ARMN)
    arm.animation_data.action = aa; arm.animation_data.action_slot = asl
    for f, ry in enumerate(P['arm_frames']):
        arm.location = org; arm.rotation_euler = (0.0, ry, 0.0)
        arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
    key_linear(aa, asl)
    arm['detail'] = '%s: main-door hinge arms (two plates in r7\'s fin planes, photo shape) + floor-pin heads + aft strut stud; turn %.1f deg about the floor pin A0 %r (r7 floor slots); the stairs hang on their outer ends at J' % (TAG, -P['arm_swing_deg'], P['A0'])
    arm['anim'] = 'door_main'
    R['arm'] = {'faces': na, 'verts': len(am.vertices), 'collections': [c.name for c in arm.users_collection]}
    # ---------------------------------------------------------------- 2b. folded handrails straight (r8b)
    RS = P.get('rails_straight')
    if RS:
        rs_ = O['DOOR_MainRailsStowed_L']; me = rs_.data
        def intra(): return overlaps(group_bvh(['DOOR_MainRailsStowed_L']), group_bvh(['DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L']))
        IFR = [0, 20, 40, 60, 72]
        ib = {}
        for f in IFR: sc.frame_set(f); ib[f] = intra()
        sc.frame_set(0)
        for side, g in RS.items():
            co = [tuple(me.vertices[i].co) for i in g['tube_verts']]
            lo_ = [min(c[k] for c in co) for k in range(3)]; hi_ = [max(c[k] for c in co) for k in range(3)]
            if max(abs(a - b) for a, b in zip(lo_ + hi_, g['tube_local_bounds'][0] + g['tube_local_bounds'][1])) > 1e-4: raise RuntimeError('rail tube %s bounds differ %r' % (side, (lo_, hi_)))
            if (me.vertices[g['moves'][0][0]].co - Vector(g['first_move_old'])).length > 1e-4: raise RuntimeError('rail collar %s not where expected' % side)
            for vi, c in g['moves']: me.vertices[vi].co = Vector(c)
        me.update()
        rm = [s.material.name if s.material else '' for s in rs_.material_slots]; ci = rm.index('M_Chrome')
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); ul = bm.loops.layers.uv.active
        kill = [bm.verts[i] for side, g in RS.items() for i in g['tube_verts']]
        if {f.material_index for v in kill for f in v.link_faces} != {ci}: raise RuntimeError('rail tube faces are not all chrome')
        uvc = next((f.loops[0][ul].uv.copy() for v in kill for f in v.link_faces), None) if ul is not None else None
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); nt = 0
        for side, g in RS.items():
            new = add_geom(bm, Matrix.Identity(4), g['tube'], ci, ul, uvc)
            for f in new:
                if len(f.verts) == 4: f.smooth = True
            nt += len(new)
        bm.to_mesh(me); me.update(); bm.free()
        ia = {}
        for f in IFR: sc.frame_set(f); ia[f] = intra()
        sc.frame_set(0)
        R['rails_straight'] = {'faces_added': nt, 'collar_boss_moved': sum(len(g['moves']) for g in RS.values()), 'rot_deg': [round(g['rot_deg'], 2) for g in RS.values()],
                               'intra_before': {f: v[1] for f, v in ib.items()}, 'intra_after': {f: v[1] for f, v in ia.items()}}
        if any(ia[f][0] > ib[f][0] for f in IFR): R['problems'].append('straight rails touch the stairs more than before %r' % R['rails_straight'])
        rs_['r8b'] = '%s: folded handrails straight from the lower pivot boss to the top fitting (pano), r 16 mm; collar + boss turned %.1f deg onto the new axis (was an S-bend toward the cabin)' % (TAG, list(RS.values())[0]['rot_deg'])
    # ---------------------------------------------------------------- 3. door upper inner housing: shallower (r8)
    I = P['item']; lo = Vector(I['box_world_f0'][0]); hi = Vector(I['box_world_f0'][1]); Md = dst.matrix_world.copy(); Mdi = Md.inverted()
    bm = bmesh.new(); bm.from_mesh(dst.data); nit = 0; vmoved = 0
    for comp in comps(bm):
        Pw = [Md @ v.co for f in comp for v in f.verts]
        if all(lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y and lo.z <= p.z <= hi.z for p in Pw):
            nit += 1
            for v in {v for f in comp for v in f.verts}:
                w = Md @ v.co; w.x = I['x_out'] - (I['x_out'] - w.x) * I['factor']; v.co = Mdi @ w; vmoved += 1
    R['item'] = {'comps': nit, 'verts': vmoved}
    if nit != 2: raise RuntimeError('door item comps %d' % nit)
    bm.to_mesh(dst.data); dst.data.update(); bm.free()
    dst['r8_item'] = '%s: upper inner housing (top centre) made shallower from the inboard side (folded stairs clear it by 8 mm)' % TAG
    # ---------------------------------------------------------------- 4b. grey entry floor plate
    em = D.materials.get('M_EntryFloor')
    if em is None:
        em = D.materials.new('M_EntryFloor'); em.use_nodes = True
    em.diffuse_color = (0.115, 0.117, 0.122, 1.0); em.metallic = 0.0; em.roughness = 0.85
    bsdf = next((n for n in em.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None:
        bsdf.inputs['Base Color'].default_value = (0.115, 0.117, 0.122, 1.0); bsdf.inputs['Roughness'].default_value = 0.85; bsdf.inputs['Metallic'].default_value = 0.0
    if hasattr(em, 'blend_method'): em.blend_method = D.materials['M_CabFloor'].blend_method
    em['detail'] = '%s: entry-area floor covering (grey plate; top-step photo + entrance pano: the doorway floor is not carpet)' % TAG
    pm = D.meshes.new(PLATEN); pm.materials.append(em); pm.materials.append(D.materials['M_Alu'])
    pb_ = bmesh.new(); pul = pb_.loops.layers.uv.new('UV_TEX')
    nf_ = add_geom(pb_, Matrix.Identity(4), P['entry_plate'], 0, pul, None)
    for f in nf_:
        for l in f.loops: l[pul].uv = (l.vert.co.x * 2.0, l.vert.co.y * 2.0)
    ns = add_geom(pb_, Matrix.Identity(4), P['entry_strip'], 1, pul, Vector((0.5, 0.5)))
    pb_.to_mesh(pm); pm.update(); pb_.free()
    plate = D.objects.new(PLATEN, pm)
    for c in O['CAB_Floor'].users_collection: c.objects.link(plate)
    plate['detail'] = '%s: grey entry floor plate, 1.5 mm on the WL 1.707 entry floor (cockpit partition -> bulkhead line, cabin-door sill -> RH step), holes at the r7 hinge-arm slots; aluminium edge strip where the aisle carpet starts' % TAG
    R['entry_plate'] = {'faces': len(pm.polygons), 'verts': len(pm.vertices), 'collections': [c.name for c in plate.users_collection]}
    # ---------------------------------------------------------------- 5. strut: new meshes, re-baked actions (stud on the arm)
    S = P['strut']; U = Vector(S['U'])
    def strut_mesh(name, parts, mats_):
        m = D.meshes.new(name + '_r8c'); b = bmesh.new(); u = b.loops.layers.uv.new('UV_TEX')
        for g, mn in zip(parts, mats_):
            if mn not in [x.name for x in m.materials]: m.materials.append(D.materials[mn])
            add_geom(b, Matrix.Identity(4), g, [x.name for x in m.materials].index(mn), u, Vector((0.5, 0.5)))
        b.to_mesh(m); b.free(); return m
    body = O['DOOR_MainStrutBody_L']; rod = O['DOOR_MainStrutRod_L']
    for ob, parts, mats_ in ((body, S['body'], ['M_Alu', 'M_Dark', 'M_Alu']), (rod, S['rod'], ['M_Alu', 'M_Chrome', 'M_Alu'])):
        old = ob.data; ob.data = strut_mesh(ob.name, parts, mats_); nm_ = old.name
        if old.users == 0: D.meshes.remove(old)
        ob.data.name = nm_
        ad = ob.animation_data; oa = ad.action; oa.name = oa.name + '__pre_r8c'; oa.use_fake_user = True
        act = D.actions.new(oa.name.replace('__pre_r8c', '')); sl = act.slots.new(id_type='OBJECT', name=ob.name)
        ad.action = act; ad.action_slot = sl; prev = None
        for f, fr in enumerate(S['frames']):
            q = Matrix(fr['R']).to_quaternion()
            if prev is not None and q.dot(prev) < 0: q = -q
            prev = q
            ob.location = U if ob is body else Vector(fr['A']); ob.rotation_quaternion = q
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_quaternion', frame=f)
        key_linear(act, sl)
        ob['r8c'] = '%s: aft gas strut (%s %.2f m) re-baked: stud on the hinge arm (%s), same wall bracket' % (TAG, 'body' if ob is body else 'rod', S['LB'] if ob is body else S['LR'], ARMN)
    # ---------------------------------------------------------------- 6. checks
    def under_stairs(o):
        while o is not None:
            if o.name == 'DOOR_MainStairs_L': return True
            o = o.parent
        return False
    SUBTREE = {n for n in HIER if under_stairs(O[n])}; R['stairs_subtree'] = sorted(SUBTREE)
    bad = {}
    for n in HIER:
        if n in STRUT: continue
        worst = 0.0
        for f in range(0, 101, 2):
            sc.frame_set(f)
            if n in SUBTREE and n != 'DOOR_MainStairs_L':
                M_old = WB['DOOR_MainStairs_L'][f]
                d_ = mdiff(O[n].matrix_world, O['DOOR_MainStairs_L'].matrix_world @ M_old.inverted() @ WB[n][f]) if abs(M_old.determinant()) > 1e-9 else 0.0
            elif n == 'DOOR_MainStairs_L': d_ = mdiff(O[n].matrix_world, OPENM) if f == 100 else 0.0
            else: d_ = mdiff(O[n].matrix_world, WB[n][f])
            worst = max(worst, d_)
        if worst > 1e-5: bad[n] = round(worst, 7)
    sc.frame_set(0); R['poses_changed'] = bad
    if bad: R['problems'].append('poses changed %r' % bad)
    # arm and stairs share J; arm open pose = rest (its mesh is the open-pose world shape)
    Jw = Vector((P['J_open'][0], 5.25, P['J_open'][1])); J_arm = Jw - org; J_st = OPENM.inverted() @ Jw; jw = 0.0
    for f in range(101):
        sc.frame_set(f); jw = max(jw, ((arm.matrix_world @ J_arm) - (st.matrix_world @ J_st)).length)
    sc.frame_set(100); R['arm_open_offset'] = round(mdiff(arm.matrix_world, Matrix.Translation(org)), 7)
    sc.frame_set(0); R['J_gap_max_mm'] = round(jw * 1000, 4)
    if jw > 2e-4: R['problems'].append('arm / stairs J gap %.2f mm' % (jw * 1000))
    sl_ = []; Ast_local = Vector(S['stud_open']) - org
    for f in range(101):
        sc.frame_set(f)
        A_ = rod.matrix_world.translation; Ub = body.matrix_world.translation; Ast = arm.matrix_world @ Ast_local
        L = (A_ - Ub).length; sl_.append(L)
        if (A_ - Ast).length > 2e-4: R['problems'].append('rod off the stud at f%d %.4f' % (f, (A_ - Ast).length)); break
        ax_b = body.matrix_world.to_3x3() @ Vector((0, 0, -1)); ax_r = rod.matrix_world.to_3x3() @ Vector((0, 0, 1))
        if ax_b.dot((A_ - Ub).normalized()) < 0.9999 or ax_r.dot((Ub - A_).normalized()) < 0.9999: R['problems'].append('strut axis off at f%d' % f); break
    sc.frame_set(0)
    R['strut_len'] = [round(min(sl_), 4), round(max(sl_), 4)]
    if max(sl_) - S['LB'] > S['LR'] - 0.03 or min(sl_) - S['LB'] < 0.03: R['problems'].append('strut travel %r' % R['strut_len'])
    R['arm_vs_stairs'] = arm_vs_stairs(range(0, 101, 2))
    if R['arm_vs_stairs']: R['problems'].append('arm touches the stairs group %r' % list(R['arm_vs_stairs'].items())[:4])
    R['clash_after'] = clash_scan()
    news = []
    for f in FR:
        b = R['clash_before'][f]; c = R['clash_after'][f]
        for k, kp in (('leaf_fus', 'lf_pairs'), ('stairs_fus', 'sf_pairs'), ('leaf_stairs', 'ls_pairs'), ('stairs_cab', 'sx_pairs')):
            nk = {q: c[kp][q] for q in c[kp] if c[kp][q] > b[kp].get(q, 0)}
            if nk: news.append('f%d %s %r' % (f, k, nk))
        nk = [q for q in c['lx_pairs'] if q not in b['lx_pairs']]
        if nk: news.append('f%d leaf_cab new pairs %r' % (f, {q: c['lx_pairs'][q] for q in nk}))
        nk = {q: v for q, v in c['st_pairs'].items() if v > R['clash_before'][f]['st_pairs'].get(q, 0)}
        if nk: news.append('f%d strut %r' % (f, nk))
    R['clash_new'] = news
    if news: R['problems'].append('%d new clashes' % len(news))
    R['clash_after_any'] = {f: {k: v for k, v in R['clash_after'][f].items() if k.endswith('_pairs') and v} for f in FR if any(R['clash_after'][f][k] for k in ('leaf_stairs', 'stairs_fus', 'stairs_cab', 'strut_any'))}
    R['pan_deployed_after'] = pan_deployed_scan(range(0, 51, 2))
    if R['pan_deployed_after']: R['problems'].append('deployed FA pan touches the stairs / arm / strut %r' % list(R['pan_deployed_after'])[:6])
    FP1 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG and o.name not in (ARMN, PLATEN)}
    R['other_meshes_unchanged'] = FP0 == FP1
    if not R['other_meshes_unchanged']: R['problems'].append('mesh changed: %r' % [k for k in set(FP0) | set(FP1) if FP0.get(k) != FP1.get(k)][:10])
    R['counts'] = {n: [len(O[n].data.vertices), len(O[n].data.polygons)] for n in sorted(CHG | {ARMN, PLATEN})}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_md5_after'] = md5f(D.filepath); R['src_unchanged'] = R['src_md5_after'] == R['src_md5']
    R['out'] = OUT; R['out_md5'] = md5f(OUT); R['ok'] = not R['problems'] and R['src_unchanged']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
for k in ('clash_before', 'clash_after'):
    if k in R: R[k] = {f: {kk: vv for kk, vv in v.items() if vv} for f, v in R[k].items()}
json.dump(R, open(LOG, 'w'), indent=1, default=str); print('R8C_BUILD', R.get('ok'))
