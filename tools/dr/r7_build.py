# DO328JET main door r7 (the author 2026-11-23: "can we check the position of the hinge though? I don't think it's right at the sill" -> check
# -> "Build r7 now").  BACKGROUND, on the r4 candidate (read only) -> r7 candidate copy.  Main untouched.  Geometry from the cloud
# generator gen7.py (r7_parts.json).  = r6 with the pin moved to where the photos put it:
#   0. The stairs rotate 130 deg (same angle profile) about a FIXED PIN HP7 = (BL 0.735, WL 1.695) in the cabin floor slab, ~18 cm
#      inboard of the doorway edge, 1.2 cm under the floor (side-on photo with the re-solved camera, the top-step video frame, the
#      overhead cabin photo, the maker's door diagram ~BL 0.72).  The folded stairs stand ~25 cm further into the
#      cabin, over the hinge (as the overhead photo).  Open stairs 12 cm further in and 1 cm lower (side-on photo; the far end
#      must pass under the doorway head).  Old action kept as door_main_DOOR_MainStairs_L__pre_r7.
#   1. Hinge fins arch over the doorway edge: nose on the pin through a short floor slot, crown ~12 cm above the floor, underside clear of
#      the threshold / sill / seal / lining lip (>= 5 mm), outboard leg down outside the skin to the side plate; lightening hole, pin heads.
#   2. Slots only where the swing needs them: the cabin floor at the pin (~10 cm) and the frame's lower inboard lip.  Threshold, sill
#      plate, seals, lining and skin are untouched (r6 cut them).
#   3. Oval step lights; 4. crank housing + crank (as r6); 5. aft gas strut re-placed: stud on the aft fin's arch (0.92, 1.78),
#      body 0.34 / rod 0.36 m (length 0.45-0.66 m), same wall bracket.
#   Checks: clash scan every 2nd frame (door / stairs / fuselage / every cabin part near the door and the folded stairs / strut) vs the
#   r4 baseline; poses of all non-stairs parts unchanged, stairs open pose unchanged, stairs children unchanged relative to the stairs;
#   other meshes unchanged.
#   blender -b <r4 candidate> --python r7_build.py -- <r7_parts.json> <out.blend> <log.json>
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
a = sys.argv[sys.argv.index('--') + 1:]; PARTS, OUT, LOG = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; O = D.objects
TAG = 'door r7 2026-11-23'
SILL_X1 = 0.9105        # sill plate slot stops here (fin sweep reaches BL 0.9068 in the plate, + 2 mm); the outer 9 mm lip stays whole
P = json.load(open(PARTS))
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'parts': PARTS, 'problems': []}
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
def slot(o, name):
    for i, s in enumerate(o.material_slots):
        if s.material and s.material.name == name: return i
    o.data.materials.append(D.materials[name]); return len(o.material_slots) - 1
def uv_of(bm, uvl, pred):
    for f in bm.faces:
        if pred(f): return f.loops[0][uvl].uv.copy()
    return None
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
STG = ['DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L']
FUSG = ['FUS_Fuselage', 'FUS_DoorFrameMain_L', 'FUS_DoorJambMain_L', 'FUS_DoorSillMain_L']
NEARG = FUSG + ['CAB_Liner', 'CAB_MainDoorSill', 'CAB_Floor', 'FUS_DoorSeals', 'FUS_DoorJambPads_L', 'CAB_BulkheadEntranceL', 'CAB_FASeatUnit', 'CAB_FASeatPanel',
         'CAB_FASeatPan', 'CAB_FASeatCushions', 'CAB_FACurtain', 'CAB_PartitionFwd', 'CAB_SidewallPanels_L', 'CAB_FloorBeams', 'CAB_Frames', 'CAB_SeatTracks']
def _near(o):
    if o.type != 'MESH' or o.library is not None or o.hide_render or o.name == 'INT_EnvOccluder' or o.name.startswith('DOOR_') or o.name.startswith('CUT'): return False
    if not (o.name.startswith('CAB_') or o.name.startswith('INT_') or o.name.startswith('LIGHT_')): return False
    W = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(p[i] for p in W) for i in range(3)]; hi = [max(p[i] for p in W) for i in range(3)]
    return hi[0] > -0.40 and lo[0] < 1.40 and hi[1] > 4.90 and lo[1] < 6.10 and hi[2] > 1.50 and lo[2] < 3.80
NEARG = NEARG + sorted(o.name for o in O if _near(o) and o.name not in NEARG)      # r7: every cabin part around the door / folded stairs
NX = [n for n in NEARG if n not in FUSG]
STSUB = ['DOOR_MainStairs_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L']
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
def overlaps(G1, G2):
    tot = 0; per = {}
    for n1, b1 in G1:
        for n2, b2 in G2:
            k = len(b1.overlap(b2))
            if k: per['%s|%s' % (n1, n2)] = k; tot += k
    return tot, per
def clash_scan():
    out = {}; sc.frame_set(0); F = group_bvh(FUSG); N = group_bvh(NEARG); X = group_bvh(NX)   # fixed parts: built once per scan
    for f in FR:
        sc.frame_set(f)
        L = group_bvh(LEAF); S = group_bvh(STG); T = group_bvh(STRUT)
        ls, lsp = overlaps(L, S); lf, lfp = overlaps(L, F); sf, sfp = overlaps(S, F)
        tn, tnp = overlaps(T, N + L + S) if T else (0, {})
        sx, sxp = overlaps(S, X); lx, lxp = overlaps(L, X)
        out[f] = {'leaf_stairs': ls, 'leaf_fus': lf, 'stairs_fus': sf, 'strut_any': tn, 'stairs_cab': sx, 'leaf_cab': lx, 'ls_pairs': lsp, 'lf_pairs': lfp,
                  'sf_pairs': sfp, 'st_pairs': tnp, 'sx_pairs': sxp, 'lx_pairs': lxp}
    sc.frame_set(0); return out
try:
    R['src_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    st = O['DOOR_MainStairs_L']; door = O['DOOR_Main_L']; dst = O['DOOR_MainStructure_L']; lights = O['DOOR_MainStepLights_L']
    rails = O['DOOR_MainRails_L']; frame = O['FUS_DoorFrameMain_L']
    if any(n in O for n in STRUT): raise RuntimeError('strut objects already exist')
    HIER = [o.name for o in O if o.name.startswith('DOOR_Main')]
    CHG = {'DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainRails_L', 'DOOR_MainStructure_L'} | set(P['cuts'])
    FP0 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG}
    WB = {n: [] for n in HIER}
    for f in range(101):
        sc.frame_set(f)
        for n in HIER: WB[n].append(O[n].matrix_world.copy())
    sc.frame_set(0)
    R['clash_before'] = clash_scan()
    # ---------------------------------------------------------------- 0. stairs: fixed pin inside the floor edge (new action, same angle profile)
    sad = st.animation_data; olda = sad.action; olds = sad.action_slot
    olda.name = 'door_main_DOOR_MainStairs_L__pre_r7'; olda.use_fake_user = True
    na_ = D.actions.new('door_main_DOOR_MainStairs_L'); ns_ = na_.slots.new(id_type='OBJECT', name=st.name)
    sad.action = na_; sad.action_slot = ns_
    if st.rotation_mode != 'XYZ': raise RuntimeError('stairs rotation mode %s' % st.rotation_mode)
    for f, fr in enumerate(P['stairs_frames']):
        st.location = Vector(fr['loc']); st.rotation_euler = (0.0, fr['ry'], 0.0)
        st.keyframe_insert('location', frame=f); st.keyframe_insert('rotation_euler', frame=f)
    for fc in anim_utils.action_get_channelbag_for_slot(na_, ns_).fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    st['r7_hinge'] = '%s: stairs rotate about a fixed pin inside the floor edge, HP (x, z) = %r; open pose shifted %r m, stowed %r cm' % (TAG, P['HP'], P['open_shift'], P['notes']['stowed_shift_cm'])
    SH = Matrix.Translation(Vector(P['open_shift'])); SHi = SH.inverted()          # r7: open stairs 12 cm further in, 1 cm lower (photos / doorway head)
    sc.frame_set(100); R['open_pose_diff'] = round(mdiff(st.matrix_world, SH @ WB['DOOR_MainStairs_L'][100]), 7); sc.frame_set(0)
    if R['open_pose_diff'] > 1e-5: raise RuntimeError('open pose not the expected shift %r' % R['open_pose_diff'])
    # ---------------------------------------------------------------- frame-0 / frame-100 matrices
    # the gen7 stairs-group geometry is in the OLD open coords, so map it with the old open matrices (= new open pose minus the shift)
    sc.frame_set(100); W100 = {n: SHi @ O[n].matrix_world for n in ('DOOR_MainStairs_L', 'DOOR_MainRails_L', 'DOOR_MainStepLights_L')}; sc.frame_set(0)
    Mst0 = W100['DOOR_MainStairs_L']; Mli0 = W100['DOOR_MainStepLights_L']; Mds0 = dst.matrix_world.copy(); Mfr = frame.matrix_world.copy()   # stairs-group parts: OPEN coords
    # ---------------------------------------------------------------- 1a. stairs: remove r4 stubs + old bezels, add fins / bosses / stud / oval bezels
    me = st.data; mats = [s.material.name if s.material else '' for s in st.material_slots]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.active
    Wo = lambda co: W100['DOOR_MainStairs_L'] @ co
    wi = mats.index('M_StairWhite'); ai = mats.index('M_Alu')
    uv_white = uv_of(bm, uvl, lambda f: f.material_index == wi and abs(f.normal.y) > 0.99 and len(f.verts) >= 4)
    kill = []; nstub = 0; nbez = 0; uv_alu = None
    for comp in comps(bm):
        Pw = [Wo(v.co) for f in comp for v in f.verts]
        xs = [p.x for p in Pw]; ys = [p.y for p in Pw]; zs = [p.z for p in Pw]
        if len(comp) == 10 and 1.06 < min(xs) and max(xs) < 1.14 and 1.56 < min(zs) and max(zs) < 1.755 and \
           ((5.244 < min(ys) and max(ys) < 5.262) or (5.698 < min(ys) and max(ys) < 5.716)):
            kill += comp; nstub += 1
        elif all(f.material_index == ai for f in comp) and 5.43 < min(ys) and max(ys) < 5.53 and max(xs) - min(xs) < 0.004 and max(zs) - min(zs) < 0.036:
            if uv_alu is None: uv_alu = comp[0].loops[0][uvl].uv.copy()
            kill += comp; nbez += 1
    R['stairs_removed'] = {'stubs': nstub, 'bezels': nbez, 'faces': len(kill)}
    if nstub != 2 or nbez != 4: raise RuntimeError('stairs: stubs %d bezels %d' % (nstub, nbez))
    bmesh.ops.delete(bm, geom=list({f for f in kill}), context='FACES')
    Minv = Mst0.inverted(); nadd = 0
    for g in P['fins']: nadd += len(add_geom(bm, Minv, g, wi, uvl, uv_white))
    for g in P['bosses'] + P['stud'] + P['bezels']: nadd += len(add_geom(bm, Minv, g, ai, uvl, uv_alu))
    R['stairs_added_faces'] = nadd
    bm.to_mesh(me); me.update(); bm.free()
    st['r7'] = '%s: hinge fins from the floor pin (lightening hole, pin heads), strut stud on the aft fin, oval step-light bezels; r4 stubs removed' % TAG
    # ---------------------------------------------------------------- 1b. handrails: remove the two fin plates
    me = rails.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    rmats = [s.material.name if s.material else '' for s in rails.material_slots]; rwi = rmats.index('M_StairWhite')
    Wr = lambda co: W100['DOOR_MainRails_L'] @ co; kill = []; nr = 0
    for comp in comps(bm):
        if not all(f.material_index == rwi for f in comp): continue
        Pw = [Wr(v.co) for f in comp for v in f.verts]; xs = [p.x for p in Pw]; ys = [p.y for p in Pw]; zs = [p.z for p in Pw]
        if 1.07 < min(xs) and max(xs) < 1.38 and 1.57 < min(zs) and max(zs) < 1.805 and ((5.23 < min(ys) and max(ys) < 5.25) or (5.712 < min(ys) and max(ys) < 5.73)):
            kill += comp; nr += 1
    R['rails_fin_plates_removed'] = nr
    if nr != 2: raise RuntimeError('rails fin plates %d' % nr)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); me.update(); bm.free()
    rails['r7'] = '%s: the two fin plates moved to the stairs (hinge fins, always present)' % TAG
    # ---------------------------------------------------------------- 2. step lights: oval lenses
    me = lights.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); luvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.active
    uv_lens = bm.faces[0].loops[0][luvl].uv.copy() if luvl is not None else None
    n_old = len(bm.faces); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    Minv = Mli0.inverted(); nl = 0
    for g in P['lights']: nl += len(add_geom(bm, Minv, g, 0, luvl, uv_lens))
    bm.to_mesh(me); me.update(); bm.free(); R['lights_faces'] = [n_old, nl]
    lights['r7'] = '%s: oval (stadium) lenses 75 x 22 mm, same plane / depth / material' % TAG
    # ---------------------------------------------------------------- 3. slots (exact boolean): door inner bottom flange, frame lower inboard flange
    # ---------------------------------------------------------------- 3. slots (exact boolean) in the fixed parts the fins sweep through
    def cutter(name, geoms, target, matname, uv):
        cm = D.meshes.new(name); cbm = bmesh.new(); cuv = cbm.loops.layers.uv.new(target.data.uv_layers.active.name)
        for g in geoms: add_geom(cbm, Matrix.Identity(4), g, 0, cuv, uv)
        cbm.to_mesh(cm); cbm.free(); cm.materials.append(D.materials[matname])
        co = D.objects.new(name, cm); sc.collection.objects.link(co); co.hide_render = True; return co      # world coords
    def do_bool(target, co):
        nbefore = len(target.data.polygons)
        md = target.modifiers.new('r7_slot', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
        md.use_hole_tolerant = True; md.use_self = False; md.material_mode = 'TRANSFER'
        dg = bpy.context.evaluated_depsgraph_get(); ev = target.evaluated_get(dg)
        nm = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        target.modifiers.remove(md); old = target.data; target.data = nm; nm.name = old.name; D.meshes.remove(old)
        D.objects.remove(co, do_unlink=True)
        return nbefore, len(nm.polygons)
    def uv_for(target, matname):
        mats_ = [s.material.name if s.material else '' for s in target.material_slots]
        if matname not in mats_: return Vector((0.5, 0.5))
        mi_ = mats_.index(matname); b = bmesh.new(); b.from_mesh(target.data); ul = b.loops.layers.uv.active
        uv = uv_of(b, ul, lambda f: f.material_index == mi_) if ul is not None else None; b.free(); return uv
    def temp_of(target, faces_keep, bm, tag):
        keep = {f.index for f in faces_keep}
        bm2 = bm.copy(); bm2.faces.ensure_lookup_table()
        bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in keep], context='FACES')
        bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if not v.link_faces], context='VERTS')
        closed0 = all(len(e.link_faces) == 2 for e in bm2.edges)
        tm = D.meshes.new('r7_tmp_' + tag); bm2.to_mesh(tm); bm2.free()
        for m in target.data.materials: tm.materials.append(m)
        tmp = D.objects.new(tm.name, tm); sc.collection.objects.link(tmp); tmp.matrix_world = target.matrix_world.copy()
        return tmp, closed0
    def iso_bool(target, g, matname, uv, tag, patch=False):
        # components (or, with patch=True, only the faces) whose bounding box meets the cutter piece go through their OWN boolean, then
        # are merged back (a whole-object exact boolean on the door structure dropped ~1000 faces of overlapping detail parts in r5)
        Mi = target.matrix_world.inverted()
        pts = np.array([tuple(Mi @ Vector(p)) for p in g['v']]); lo = pts.min(0) - 0.004; hi = pts.max(0) + 0.004
        bm = bmesh.new(); bm.from_mesh(target.data); bm.faces.ensure_lookup_table(); picked = []
        groups = [[f] for f in bm.faces] if patch else comps(bm)
        for comp in groups:
            cs = np.array([tuple(v.co) for f in comp for v in f.verts]); clo = cs.min(0); chi = cs.max(0)
            if np.all(clo <= hi) and np.all(chi >= lo): picked.append(comp)
        if patch and picked: picked = [[f for comp in picked for f in comp]]
        out = []; temps = []
        nb_bnd0 = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        for k, comp in enumerate(picked):
            tmp, closed0 = temp_of(target, comp, bm, '%s_%d' % (tag, k))
            nb, na = do_bool(tmp, cutter('R7_CUT_%s_%d' % (tag, k), [g], tmp, matname, uv))
            if [m.name for m in tmp.data.materials][:len(target.data.materials)] != [m.name for m in target.data.materials]: raise RuntimeError('material order changed ' + tag)
            b3 = bmesh.new(); b3.from_mesh(tmp.data); closed1 = all(len(e.link_faces) == 2 for e in b3.edges); b3.free()
            r_ = {'faces': [nb, na], 'closed': [closed0, closed1]}
            if na < nb - 8 or na - nb > 800: R['problems'].append('slot %s comp %d %r' % (tag, k, r_))
            elif closed0 and not closed1:
                b4 = bmesh.new(); b4.from_mesh(tmp.data)
                r_['open_edges'] = [[round(c, 4) for c in (e.verts[0].co + e.verts[1].co) / 2] for e in b4.edges if len(e.link_faces) != 2][:8]; b4.free()
                R.setdefault('warnings', []).append('slot %s comp %d no longer closed %r' % (tag, k, r_))
            out.append(r_); temps.append(tmp)
        if picked:
            bmesh.ops.delete(bm, geom=list({f for comp in picked for f in comp}), context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            for tmp in temps:
                bm.from_mesh(tmp.data); me_ = tmp.data; D.objects.remove(tmp, do_unlink=True); D.meshes.remove(me_)
            if patch:   # weld the patch back along its border
                reg = [v for v in bm.verts if all(lo[i] - 0.06 <= v.co[i] <= hi[i] + 0.06 for i in range(3))]
                bmesh.ops.remove_doubles(bm, verts=reg, dist=1e-6)
                nb_bnd1 = sum(1 for e in bm.edges if len(e.link_faces) == 1)
                out.append({'boundary_edges': [nb_bnd0, nb_bnd1]})
                if nb_bnd1 != nb_bnd0: R['problems'].append('patch %s boundary %d -> %d' % (tag, nb_bnd0, nb_bnd1))
            bm.to_mesh(target.data); target.data.update()
        bm.free()
        return out
    def yslot_full(target, slots, region, matname, tag):
        # thin / simple parts the fin crosses over their whole width (sill plate, cabin threshold): cut clean y-slots - bisect at both slot
        # planes inside the region, delete what lies between, cap each cut face plane.  (The exact boolean left these two open / uncut.)
        Mi = target.matrix_world.inverted(); mi_ = slot(target, matname); uv = uv_for(target, matname)
        bm = bmesh.new(); bm.from_mesh(target.data); ul = bm.loops.layers.uv.active; f0 = len(bm.faces)
        (x0, z0, x1, z1) = region
        def inreg(f):
            c = target.matrix_world @ f.calc_center_median(); return x0 <= c.x <= x1 and z0 <= c.z <= z1
        res = []
        for (ya, yb) in slots:
            for yy in (ya, yb):
                fs = [f for f in bm.faces if inreg(f)]
                geom = list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}) + fs
                pc = Mi @ Vector((0, yy, 0)); pn = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized()
                bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=pc, plane_no=pn)
            kill = [f for f in bm.faces if inreg(f) and ya + 1e-5 < (target.matrix_world @ f.calc_center_median()).y < yb - 1e-5]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            caps = []
            for yy in (ya, yb):
                es = [e for e in bm.edges if len(e.link_faces) == 1 and all(abs((target.matrix_world @ v.co).y - yy) < 2e-5 for v in e.verts)]
                if es:
                    new = bmesh.ops.holes_fill(bm, edges=es, sides=0)['faces']
                    for nf in new:
                        nf.material_index = mi_
                        if ul is not None and uv is not None:
                            for l in nf.loops: l[ul].uv = uv
                    caps += new
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            res.append({'slot': [ya, yb], 'deleted': len(kill), 'caps': len(caps)})
        open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bm.to_mesh(target.data); target.data.update(); bm.free()
        res.append({'faces': [f0, len(target.data.polygons)], 'open_edges_after': open_e}); return res
    def yslot_plate(target, slots, region, x1, zb, matname):
        # The sill plate is an open shell (top + outer bevel, no underside: it sits on the skin's top face at WL zb).  The fins only cross
        # its inboard part (swept outline reaches BL 0.9068), so the slot stops at x1 and the outer lip stays whole: with the door shut the
        # door / sill seam shows the lip, not a hole (r6 first build cut the full width and left two dark notches visible outside).
        # Bisect at both slot planes and at x = x1 inside the band, delete the top between, then close it with real faces: a wedge cap on
        # each slot plane (top line down to zb) and a wall at x1.
        # The plate carries CUSTOM NORMALS: the first try showed a faint shading streak on the kept lip in the seam (the bisect / delete
        # re-based the stored normals).  So the original corner normals are recorded first and put back afterwards, interpolated inside the
        # original triangle each new piece came from; the caps and the wall get their own face normal.
        me0 = target.data; cn0 = [c.vector.copy() for c in me0.corner_normals]; ORIG = []
        for p in me0.polygons:
            vs = [me0.vertices[v].co.copy() for v in p.vertices]; ns = [cn0[l] for l in p.loop_indices]
            for i in range(1, len(vs) - 1): ORIG.append(((vs[0], vs[i], vs[i + 1]), (ns[0], ns[i], ns[i + 1]), p.normal.copy()))
        M = target.matrix_world; Mi = M.inverted(); M3 = M.to_3x3(); mi_ = slot(target, matname); uv = uv_for(target, matname)
        bm = bmesh.new(); bm.from_mesh(target.data); ul = bm.loops.layers.uv.active; f0 = len(bm.faces); all_new = []
        (x0, z0, xr, z1) = region
        def W(v): return M @ v.co
        def inreg(f):
            c = M @ f.calc_center_median(); return x0 <= c.x <= xr and z0 <= c.z <= z1
        res = []
        for (ya, yb) in slots:
            for yy in (ya, yb):
                fs = [f for f in bm.faces if inreg(f)]
                geom = list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}) + fs
                bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=Mi @ Vector((0, yy, 0)), plane_no=(Mi.to_3x3() @ Vector((0, 1, 0))).normalized())
            def inband(f):
                c = M @ f.calc_center_median(); return inreg(f) and ya + 1e-5 < c.y < yb - 1e-5
            fs = [f for f in bm.faces if inband(f)]
            geom = list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=Mi @ Vector((x1, 0, 0)), plane_no=(Mi.to_3x3() @ Vector((1, 0, 0))).normalized())
            kill = [f for f in bm.faces if inband(f) and (M @ f.calc_center_median()).x < x1 - 1e-5]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            def near(v, yy): w = W(v); return abs(w.y - yy) < 2e-5 and x0 - 1e-3 <= w.x <= x1 + 1e-5 and z0 <= w.z <= z1
            new = []; bot = {}
            for yy, want in ((ya, Vector((0, 1, 0))), (yb, Vector((0, -1, 0)))):
                ch = sorted([v for v in bm.verts if near(v, yy) and any(len(e.link_faces) == 1 for e in v.link_edges)], key=lambda v: W(v).x)
                if len(ch) < 2 or abs(W(ch[-1]).x - x1) > 1e-4: R['problems'].append('plate slot %s y %.3f chain %d end %.4f' % (target.name, yy, len(ch), W(ch[-1]).x if ch else 0)); continue
                b1 = bm.verts.new(Mi @ Vector((x1, yy, zb))); b0 = bm.verts.new(Mi @ Vector((W(ch[0]).x, yy, zb))); bot[yy] = (ch[-1], b1)
                nf = bm.faces.new(ch + [b1, b0]); new.append((nf, want))
            if ya in bot and yb in bot:
                tops = sorted([v for v in bm.verts if abs(W(v).x - x1) < 2e-5 and ya - 2e-5 <= W(v).y <= yb + 2e-5 and W(v).z > zb + 1e-4], key=lambda v: W(v).y)
                nf = bm.faces.new(tops + [bot[yb][1], bot[ya][1]]); new.append((nf, Vector((-1, 0, 0))))
            for nf, want in new:
                nf.normal_update()
                if (M3 @ nf.normal).dot(want) < 0: bmesh.ops.reverse_faces(bm, faces=[nf])
                nf.material_index = mi_
                if ul is not None and uv is not None:
                    for l in nf.loops: l[ul].uv = uv
            res.append({'slot': [ya, yb], 'deleted': len(kill), 'caps': len(new), 'x1': x1}); all_new += [nf for nf, _ in new]
        open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bm.faces.index_update(); new_idx = {nf.index for nf in all_new}
        bm.to_mesh(target.data); target.data.update(); bm.free()
        me = target.data; cur = [c.vector.copy() for c in me.corner_normals]; NRM = [None] * len(me.loops); unmatched = 0; nearest = 0; dev = 0.0
        def bary(p, t):
            a, b, c = t; v0 = b - a; v1 = c - a; v2 = p - a
            d00 = v0.dot(v0); d01 = v0.dot(v1); d11 = v1.dot(v1); d20 = v2.dot(v0); d21 = v2.dot(v1); den = d00 * d11 - d01 * d01
            if abs(den) < 1e-18: return None
            v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; return (1 - v - w, v, w)
        for p in me.polygons:
            if p.index in new_idx:
                for l in p.loop_indices: NRM[l] = p.normal.copy()
                continue
            hit = None; best = (1e9, None)
            for t, ns, fn in ORIG:
                pd = abs((p.center - t[0]).dot(fn)); bc = bary(p.center, t)
                if bc is None: continue
                out_ = max(0.0, -min(bc)) * (t[1] - t[0]).length       # how far outside the triangle (approx, m)
                if pd < 1e-5 and out_ < 1e-7 and fn.dot(p.normal) > 0.99: hit = (t, ns); break
                sc_ = pd + out_                                         # sliver pieces: normal unreliable -> nearest source triangle
                if sc_ < best[0]: best = (sc_, (t, ns))
            if hit is None:
                if best[0] < 5e-5: hit = best[1]; nearest += 1
                else:
                    unmatched += 1
                    for l in p.loop_indices: NRM[l] = cur[l]
                    continue
            for l in p.loop_indices:
                bc = bary(me.vertices[me.loops[l].vertex_index].co, hit[0]) or (1, 0, 0)
                n = (hit[1][0] * bc[0] + hit[1][1] * bc[1] + hit[1][2] * bc[2]).normalized(); NRM[l] = n
                dev = max(dev, math.degrees(n.angle(cur[l], 0.0)))
        me.normals_split_custom_set([tuple(n) for n in NRM]); me.update()
        got = [c.vector.copy() for c in me.corner_normals]; set_err = max(math.degrees(a.angle(b, 0.0)) for a, b in zip(got, NRM))
        if set_err > 1.0: R['problems'].append('plate slot %s: custom normals set with error %.2f deg' % (target.name, set_err))
        if unmatched: R['problems'].append('plate slot %s: %d faces with no source triangle for their normals' % (target.name, unmatched))
        res.append({'faces': [f0, len(target.data.polygons)], 'open_edges_after': open_e, 'normals_restored': len(me.loops) - sum(1 for p in me.polygons if p.index in new_idx for _ in p.loop_indices),
                    'max_change_vs_rebased_deg': round(dev, 2), 'unmatched': unmatched, 'nearest_src': nearest, 'set_err_deg': round(set_err, 3)}); return res
    R['slots'] = {}; uv_fa = uv_for(frame, 'M_Alu')
    YS = [(5.234, 5.263), (5.697, 5.725)]
    for n, c in P['cuts'].items():
        if n == 'CAB_Liner' or not c['pieces']: continue
        tgt = O[n]
        if tgt.modifiers: raise RuntimeError('%s has modifiers' % n)
        uv = uv_for(tgt, c['mat']); f0 = len(tgt.data.polygons)
        R['slots'][n] = [iso_bool(tgt, g, c['mat'], uv, '%s%d' % (n[:8], i), patch=(n == 'FUS_Fuselage')) for i, g in enumerate(c['pieces'])]
        R['slots'][n].append({'faces_total': [f0, len(tgt.data.polygons)]})
        tgt['r7_slot'] = '%s: hinge-fin slots (fin swept outline about the floor pin + 2-3 mm, y 5.234-5.263 / 5.697-5.725)' % TAG
    if P['cuts'].get('CAB_Liner', {}).get('pieces'):
        lin = O['CAB_Liner']; dg = bpy.context.evaluated_depsgraph_get(); ev = lin.evaluated_get(dg); f0 = len(ev.data.polygons)
        cc = D.collections['CUT_Cabin']; cm_ = D.materials.get('M_Cutter')
        for i, g in enumerate(P['cuts']['CAB_Liner']['pieces']):
            m = D.meshes.new('CUTC_HingeSlot_L1_%d' % i); b = bmesh.new(); add_geom(b, Matrix.Identity(4), g, 0, None, None); b.to_mesh(m); b.free()
            if cm_: m.materials.append(cm_)
            co = D.objects.new(m.name, m); cc.objects.link(co); co.hide_render = True; co.display_type = 'WIRE'; co.hide_viewport = True
            co['r7'] = '%s: cabin lining lip slot for the main-door hinge fin (Openings modifier)' % TAG
        dg = bpy.context.evaluated_depsgraph_get(); ev = lin.evaluated_get(dg); f1 = len(ev.data.polygons)
        R['slots']['CAB_Liner'] = {'eval_faces': [f0, f1]}
        if not (f0 <= f1 <= f0 + 600): R['problems'].append('liner eval faces %d -> %d' % (f0, f1))
    # ---------------------------------------------------------------- 4. crank handle on the door (replaces the staple handle)
    dmats = [s.material.name if s.material else '' for s in dst.material_slots]
    bm = bmesh.new(); bm.from_mesh(dst.data); bm.faces.ensure_lookup_table(); duvl = bm.loops.layers.uv.active
    HM = {'M_HandleRed', 'M_HandleGrip', 'M_LinkGrey'}; kill = []; nh = 0; uvs = {}
    for comp in comps(bm):
        if {dmats[f.material_index] for f in comp} == {'M_StairWhite'} and len(comp) == 87:    # the old 30 mm housing
            Pw = [Mds0 @ v.co for f in comp for v in f.verts]
            if 0.80 < min(p.x for p in Pw) and max(p.x for p in Pw) < 0.91 and 5.11 < min(p.y for p in Pw) and max(p.y for p in Pw) < 5.235:
                uvs.setdefault('M_StairWhite', comp[0].loops[0][duvl].uv.copy()); kill += comp; nh += 1; continue
        ms = {dmats[f.material_index] for f in comp}
        if not ms <= HM: continue
        Pw = [Mds0 @ v.co for f in comp for v in f.verts]; xs = [p.x for p in Pw]; ys = [p.y for p in Pw]; zs = [p.z for p in Pw]
        if 0.903 < min(xs) and max(xs) < 0.975 and 5.105 < min(ys) and max(ys) < 5.226 and 2.995 < min(zs) and max(zs) < 3.06:
            for f in comp: uvs.setdefault(dmats[f.material_index], f.loops[0][duvl].uv.copy())
            kill += comp; nh += 1
        elif ms == {'M_HandleRed'} and 0.835 < min(xs) and max(xs) < 0.852 and 5.115 < min(ys) and max(ys) < 5.226 and 3.16 < min(zs) and max(zs) < 3.19:
            kill += comp; nh += 1                                   # red bar across the old housing's top
    R['handle_removed_comps'] = nh
    if nh != 7: raise RuntimeError('old handle comps %d' % nh)
    uv_dw = uv_of(bm, duvl, lambda f: dmats[f.material_index] == 'M_StairWhite')
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    ri = slot(dst, 'M_HandleRed'); gi = slot(dst, 'M_HandleGrip'); swi = slot(dst, 'M_StairWhite')
    Minv = Mds0.inverted(); C = P['crank']; nc = 0
    nc += len(add_geom(bm, Minv, C['drum'], swi, duvl, uvs.get('M_StairWhite', uv_dw)))
    for k in ('band', 'hub', 'arm', 'knob', 'pin'): nc += len(add_geom(bm, Minv, C[k], ri, duvl, uvs.get('M_HandleRed')))
    nc += len(add_geom(bm, Minv, C['grip'], gi, duvl, uvs.get('M_HandleGrip')))
    bm.to_mesh(dst.data); dst.data.update(); bm.free(); R['crank_faces'] = nc
    dst['r7_crank'] = '%s: housing rebuilt 50 mm tall with a red band (photos); crank on it (red hub / arm / knob, cream grip) replaces the staple handle' % TAG
    # ---------------------------------------------------------------- 5. strut bracket (fixed, on the frame object) + strut body / rod
    if mdiff(frame.matrix_world, Matrix.Identity(4)) > 1e-6: raise RuntimeError('frame not identity')
    bm = bmesh.new(); bm.from_mesh(frame.data); fuvl = bm.loops.layers.uv.active
    fai = slot(frame, 'M_Alu'); nb = 0
    for g in P['bracket']: nb += len(add_geom(bm, Matrix.Identity(4), g, fai, fuvl, uv_fa))
    bm.to_mesh(frame.data); frame.data.update(); bm.free(); R['bracket_faces'] = nb
    frame['r7_bracket'] = '%s: gas-strut bracket + pin on the cabin liner aft return (0.96, 5.79-5.83, 2.30)' % TAG
    S = P['strut']; U = Vector(S['U']); col = door.users_collection[0]
    def strut_obj(name, parts, mats_):
        m = D.meshes.new(name); b = bmesh.new(); u = b.loops.layers.uv.new('UV_TEX')
        for g, mn in zip(parts, mats_):
            if mn not in [x.name for x in m.materials]: m.materials.append(D.materials[mn])
            add_geom(b, Matrix.Identity(4), g, [x.name for x in m.materials].index(mn), u, Vector((0.5, 0.5)))
        b.to_mesh(m); b.free()
        ob = D.objects.new(name, m); col.objects.link(ob); ob.rotation_mode = 'QUATERNION'; return ob
    body = strut_obj('DOOR_MainStrutBody_L', S['body'], ['M_Alu', 'M_Dark', 'M_Alu'])
    rod = strut_obj('DOOR_MainStrutRod_L', S['rod'], ['M_Alu', 'M_Chrome', 'M_Alu'])
    for ob, nm in ((body, 'door_main_DOOR_MainStrutBody_L'), (rod, 'door_main_DOOR_MainStrutRod_L')):
        act = D.actions.new(nm); sl = act.slots.new(id_type='OBJECT', name=ob.name)
        ob.animation_data_create(); ob.animation_data.action = act; ob.animation_data.action_slot = sl
        prev = None
        for f, fr in enumerate(S['frames']):
            Rm = Matrix(fr['R']); q = Rm.to_quaternion()
            if prev is not None and q.dot(prev) < 0: q = -q
            prev = q
            ob.location = U if ob is body else Vector(fr['A']); ob.rotation_quaternion = q
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_quaternion', frame=f)
        for fc in anim_utils.action_get_channelbag_for_slot(act, sl).fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        ob['r7'] = '%s: aft gas strut (%s), baked per frame in the door_main clip; bracket on the liner aft return, stud on the aft hinge fin' % (TAG, 'body' if ob is body else 'rod')
    # ---------------------------------------------------------------- 6. checks
    bad = {}
    for n in HIER:
        worst = 0.0
        for f in range(0, 101, 2):
            sc.frame_set(f)
            if n in STSUB:     # stairs subtree: same pose relative to the stairs as before, and the open pose unchanged
                exp = O['DOOR_MainStairs_L'].matrix_world @ WB['DOOR_MainStairs_L'][f].inverted() @ WB[n][f] if n != 'DOOR_MainStairs_L' else None
                d_ = mdiff(O[n].matrix_world, exp) if exp is not None and abs(WB['DOOR_MainStairs_L'][f].determinant()) > 1e-9 else 0.0
                if f >= 94: d_ = max(d_, mdiff(O[n].matrix_world, SH @ WB[n][f]))
            else: d_ = mdiff(O[n].matrix_world, WB[n][f])
            worst = max(worst, d_)
        if worst > 1e-5: bad[n] = round(worst, 7)
    sc.frame_set(0); R['poses_changed'] = bad
    if bad: R['problems'].append('poses changed %r' % bad)
    # strut: eyes on the pin / stud every frame, rod inside the body
    sl_ = []
    for f in range(101):
        sc.frame_set(f)
        A_ = rod.matrix_world.translation; Ub = body.matrix_world.translation
        Ast = st.matrix_world @ ((SH @ Mst0).inverted() @ Vector(S['frames'][100]['A']))
        L = (A_ - Ub).length; sl_.append(L)
        if (A_ - Ast).length > 2e-4: R['problems'].append('rod off the stud at f%d %.4f' % (f, (A_ - Ast).length)); break
        ax_b = body.matrix_world.to_3x3() @ Vector((0, 0, -1)); ax_r = rod.matrix_world.to_3x3() @ Vector((0, 0, 1))
        if ax_b.dot((A_ - Ub).normalized()) < 0.9999 or ax_r.dot((Ub - A_).normalized()) < 0.9999: R['problems'].append('strut axis off at f%d' % f); break
    sc.frame_set(0)
    R['strut_len'] = [round(min(sl_), 4), round(max(sl_), 4)]
    if max(sl_) - S['LB'] > S['LR'] - 0.01 or min(sl_) - S['LB'] < 0.03: R['problems'].append('strut travel %r' % R['strut_len'])
    R['clash_after'] = clash_scan()
    news = []
    for f in FR:
        b = R['clash_before'][f]; c = R['clash_after'][f]
        for k, kp in (('leaf_fus', 'lf_pairs'), ('stairs_fus', 'sf_pairs'), ('leaf_stairs', 'ls_pairs'), ('stairs_cab', 'sx_pairs')):
            if c[k] > b[k]: news.append('f%d %s %d>%d %r' % (f, k, c[k], b[k], c[kp]))
        nk = [q for q in c['lx_pairs'] if q not in b['lx_pairs']]
        if nk: news.append('f%d leaf_cab new pairs %r' % (f, {q: c['lx_pairs'][q] for q in nk}))
        elif c['leaf_cab'] != b['leaf_cab']: R.setdefault('leaf_cab_retess', []).append('f%d %d->%d (pre-existing door / liner / seal overlap, same pairs)' % (f, b['leaf_cab'], c['leaf_cab']))
        if c['strut_any']: news.append('f%d strut %r' % (f, c['st_pairs']))
    R['clash_new'] = news
    if news: R['problems'].append('%d new clashes' % len(news))
    FP1 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG and o.name not in STRUT and not o.name.startswith('CUTC_HingeSlot')}
    R['other_meshes_unchanged'] = FP0 == FP1
    if not R['other_meshes_unchanged']: R['problems'].append('mesh changed: %r' % [k for k in FP0 if FP0.get(k) != FP1.get(k)][:10])
    R['counts'] = {n: [len(O[n].data.vertices), len(O[n].data.polygons)] for n in sorted(CHG | set(STRUT))}
    R['stairs_frame0'] = [round(x, 5) for x in O['DOOR_MainStairs_L'].matrix_world.translation]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_md5_after'] = md5f(D.filepath); R['src_unchanged'] = R['src_md5_after'] == R['src_md5']
    R['out'] = OUT; R['ok'] = not R['problems'] and R['src_unchanged']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(LOG, 'w'), indent=1, default=str); print('R7_BUILD', R.get('ok'))
