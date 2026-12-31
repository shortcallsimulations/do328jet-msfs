# DO328JET main door r5 (the author 2026-11-23, after his 6 reference photos: "r5: all four details").  BACKGROUND, on the r4 candidate (read
# only) -> r5 candidate copy.  Main untouched.  Geometry comes from the cloud generator gen5.py (r5_parts.json, closed-pose world coords).
#   1. Hinge fins: the stairs get a hinge fin on each side (photos: tall white plate with a round lightening hole, pointed tip at the hinge,
#      convex top, concave lower edge, bolt head near the tip), in the side plates' planes, present at every frame.  Replaces the r4
#      hinge stubs on the stairs and the two fin plates of the deployed handrails (DOOR_MainRails_L, which only appeared at frames 91-93).
#      The fins thread through the frame's lower inboard flange and the shut door's inner bottom flange near the hinge: both get narrow
#      slots (exact boolean with the fin's swept outline, 3 mm clearance), FUS_DoorFrameMain_L and DOOR_MainStructure_L.
#   2. Step lights: oval (stadium) lens + bezel in place of the rounded rectangles (same planes, depths, materials, UV colours).
#   3. Gas strut, aft side of the doorway: DOOR_MainStrutBody_L (black body, pivots on a bracket on the cabin liner's aft return) and
#      DOOR_MainStrutRod_L (chrome rod, on a stud on the aft fin); both baked per frame in the door_main clip.
#   4. Interior handle (door, forward side): the staple handle becomes the photos' crank on the existing white housing with the red
#      stripe - red hub and arm from the housing's centre, cream grip, red knob.
#   Checks: clash scan (door / stairs / fuselage groups + the strut) at every 2nd frame vs the r4 baseline; poses of every existing part
#   unchanged; other meshes unchanged; strut length within the rod travel.
#   blender -b <r4 candidate> --python r5_build.py -- <r5_parts.json> <out.blend> <log.json>
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
a = sys.argv[sys.argv.index('--') + 1:]; PARTS, OUT, LOG = a[0], a[1], a[2]
D = bpy.data; sc = bpy.context.scene; O = D.objects
TAG = 'door r5 2026-11-23'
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
NEARG = FUSG + ['CAB_Liner', 'CAB_MainDoorSill', 'CAB_Floor', 'FUS_DoorSeals', 'FUS_DoorJambPads_L', 'CAB_BulkheadEntranceL']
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
    out = {}; sc.frame_set(0); F = group_bvh(FUSG); N = group_bvh(NEARG)          # fixed parts: built once per scan
    for f in FR:
        sc.frame_set(f)
        L = group_bvh(LEAF); S = group_bvh(STG); T = group_bvh(STRUT)
        ls, lsp = overlaps(L, S); lf, lfp = overlaps(L, F); sf, sfp = overlaps(S, F)
        tn, tnp = overlaps(T, N + L + S) if T else (0, {})
        out[f] = {'leaf_stairs': ls, 'leaf_fus': lf, 'stairs_fus': sf, 'strut_any': tn, 'ls_pairs': lsp, 'lf_pairs': lfp, 'sf_pairs': sfp, 'st_pairs': tnp}
    sc.frame_set(0); return out
try:
    R['src_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    st = O['DOOR_MainStairs_L']; door = O['DOOR_Main_L']; dst = O['DOOR_MainStructure_L']; lights = O['DOOR_MainStepLights_L']
    rails = O['DOOR_MainRails_L']; frame = O['FUS_DoorFrameMain_L']
    if any(n in O for n in STRUT): raise RuntimeError('strut objects already exist')
    HIER = [o.name for o in O if o.name.startswith('DOOR_Main')]
    CHG = {'DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainRails_L', 'DOOR_MainStructure_L', 'FUS_DoorFrameMain_L'}
    FP0 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG}
    WB = {n: [] for n in HIER}
    for f in range(101):
        sc.frame_set(f)
        for n in HIER: WB[n].append(O[n].matrix_world.copy())
    sc.frame_set(0)
    R['clash_before'] = clash_scan()
    # ---------------------------------------------------------------- frame-0 / frame-100 matrices
    sc.frame_set(100); W100 = {n: O[n].matrix_world.copy() for n in ('DOOR_MainStairs_L', 'DOOR_MainRails_L', 'DOOR_MainStepLights_L')}; sc.frame_set(0)
    Mst0 = st.matrix_world.copy(); Mli0 = lights.matrix_world.copy(); Mds0 = dst.matrix_world.copy(); Mfr = frame.matrix_world.copy()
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
    st['r5'] = '%s: hinge fins with lightening hole + bolt heads (side-plate planes), strut stud on the aft fin, oval step-light bezels; r4 stubs removed' % TAG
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
    rails['r5'] = '%s: the two fin plates moved to the stairs (hinge fins, always present)' % TAG
    # ---------------------------------------------------------------- 2. step lights: oval lenses
    me = lights.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); luvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.active
    uv_lens = bm.faces[0].loops[0][luvl].uv.copy() if luvl is not None else None
    n_old = len(bm.faces); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    Minv = Mli0.inverted(); nl = 0
    for g in P['lights']: nl += len(add_geom(bm, Minv, g, 0, luvl, uv_lens))
    bm.to_mesh(me); me.update(); bm.free(); R['lights_faces'] = [n_old, nl]
    lights['r5'] = '%s: oval (stadium) lenses 75 x 22 mm, same plane / depth / material' % TAG
    # ---------------------------------------------------------------- 3. slots (exact boolean): door inner bottom flange, frame lower inboard flange
    def cutter(name, geoms, target, matname, uv):
        cm = D.meshes.new(name); cbm = bmesh.new(); cuv = cbm.loops.layers.uv.new(target.data.uv_layers.active.name)
        for g in geoms: add_geom(cbm, Matrix.Identity(4), g, 0, cuv, uv)
        cbm.to_mesh(cm); cbm.free(); cm.materials.append(D.materials[matname])
        co = D.objects.new(name, cm); sc.collection.objects.link(co); co.hide_render = True; return co
    def do_bool(target, co):
        nbefore = len(target.data.polygons)
        md = target.modifiers.new('r5_slot', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
        md.use_hole_tolerant = True; md.use_self = False; md.material_mode = 'TRANSFER'
        dg = bpy.context.evaluated_depsgraph_get(); ev = target.evaluated_get(dg)
        nm = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        others = [(m.name, m.type) for m in target.modifiers if m != md]
        if others: raise RuntimeError('%s has other modifiers %r' % (target.name, others))
        target.modifiers.remove(md); old = target.data; target.data = nm; nm.name = old.name; D.meshes.remove(old)
        D.objects.remove(co, do_unlink=True)
        return nbefore, len(nm.polygons)
    dmats = [s.material.name if s.material else '' for s in dst.material_slots]
    bm = bmesh.new(); bm.from_mesh(dst.data); duvl = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
    di = dmats.index('M_Door')
    uv_door = uv_of(bm, duvl, lambda f: f.material_index == di and (Mds0 @ f.calc_center_median()).z < 1.9)
    bm.free()
    fmats = [s.material.name if s.material else '' for s in frame.material_slots]
    bm = bmesh.new(); bm.from_mesh(frame.data); fuvl = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
    fwi = fmats.index('M_StairWhite'); fai = fmats.index('M_Alu') if 'M_Alu' in fmats else None
    uv_fw = uv_of(bm, fuvl, lambda f: f.material_index == fwi and (Mfr @ f.calc_center_median()).z < 1.85)
    uv_fa = uv_of(bm, fuvl, lambda f: fai is not None and f.material_index == fai)
    bm.free()
    if dst.modifiers or frame.modifiers: raise RuntimeError('targets carry modifiers')
    # cutters are in closed world coords; targets' frame-0 matrices are identity (checked) so object space = world
    for o_ in (dst, frame):
        if mdiff(o_.matrix_world, Matrix.Identity(4)) > 1e-6: raise RuntimeError('%s not identity at frame 0' % o_.name)
    # isolate: only the components near each cutter piece go through the boolean (the exact solver assumes one clean solid; run on the
    # whole door structure it dropped ~1000 faces of overlapping detail parts), then they are merged back
    def iso_bool(target, g, matname, uv, tag):
        # every component whose bounding box meets the cutter piece goes through its OWN boolean (the exact solver assumes one clean
        # solid: run on the whole door structure it dropped ~1000 faces of overlapping detail parts), then the results are merged back
        pts = np.array(g['v']); lo = pts.min(0) - 0.002; hi = pts.max(0) + 0.002
        bm = bmesh.new(); bm.from_mesh(target.data); picked = []
        for comp in comps(bm):
            cs = np.array([tuple(v.co) for f in comp for v in f.verts]); clo = cs.min(0); chi = cs.max(0)
            if np.all(clo <= hi) and np.all(chi >= lo): picked.append(comp)
        out = []; temps = []
        for k, comp in enumerate(picked):
            keep = {f.index for f in comp}
            bm2 = bm.copy(); bm2.faces.ensure_lookup_table()
            bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in keep], context='FACES')
            bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if not v.link_faces], context='VERTS')
            closed0 = all(len(e.link_faces) == 2 for e in bm2.edges)
            bb0 = np.array([tuple(v.co) for v in bm2.verts]); bb0 = (bb0.min(0), bb0.max(0))
            tm = D.meshes.new('r5_tmp_%s_%d' % (tag, k)); bm2.to_mesh(tm); bm2.free()
            for m in target.data.materials: tm.materials.append(m)
            tmp = D.objects.new(tm.name, tm); sc.collection.objects.link(tmp)
            nb, na = do_bool(tmp, cutter('R5_CUT_%s_%d' % (tag, k), [g], tmp, matname, uv))
            if [m.name for m in tmp.data.materials][:len(target.data.materials)] != [m.name for m in target.data.materials]: raise RuntimeError('material order changed ' + tag)
            b3 = bmesh.new(); b3.from_mesh(tmp.data)
            closed1 = all(len(e.link_faces) == 2 for e in b3.edges); bb1 = np.array([tuple(v.co) for v in b3.verts]); bb1 = (bb1.min(0), bb1.max(0)); b3.free()
            r_ = {'faces': [nb, na], 'closed': [closed0, closed1], 'bbox_moved_mm': round(float(max(np.abs(bb1[0] - bb0[0]).max(), np.abs(bb1[1] - bb0[1]).max())) * 1000, 2)}
            if (closed0 and not closed1) or na < nb - 4 or na - nb > 600: R['problems'].append('slot %s comp %d %r' % (tag, k, r_))
            out.append(r_); temps.append(tmp)
        if picked:
            bmesh.ops.delete(bm, geom=list({f for comp in picked for f in comp}), context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            for tmp in temps:
                bm.from_mesh(tmp.data); me_ = tmp.data; D.objects.remove(tmp, do_unlink=True); D.meshes.remove(me_)
            bm.to_mesh(target.data); target.data.update()
        bm.free()
        return out
    R['slot_door'] = [iso_bool(dst, g, 'M_Door', uv_door, 'DOOR%d' % i) for i, g in enumerate(P['cut_door'])]
    R['slot_frame'] = [iso_bool(frame, g, 'M_StairWhite', uv_fw, 'FRAME%d' % i) for i, g in enumerate(P['cut_frame'])]
    R['struct_faces_after_slots'] = len(dst.data.polygons); R['frame_faces_after_slots'] = len(frame.data.polygons)
    dst['r5_slot'] = '%s: hinge-fin slots in the inner bottom flange (fin swept outline + 3 mm, y %r)' % (TAG, [[5.234, 5.263], [5.697, 5.725]])
    frame['r5_slot'] = '%s: hinge-fin slots in the lower inboard flange (fin swept outline + 3 mm)' % TAG
    # ---------------------------------------------------------------- 4. crank handle on the door (replaces the staple handle)
    dmats = [s.material.name if s.material else '' for s in dst.material_slots]
    bm = bmesh.new(); bm.from_mesh(dst.data); bm.faces.ensure_lookup_table(); duvl = bm.loops.layers.uv.active
    HM = {'M_HandleRed', 'M_HandleGrip', 'M_LinkGrey'}; kill = []; nh = 0; uvs = {}
    for comp in comps(bm):
        ms = {dmats[f.material_index] for f in comp}
        if not ms <= HM: continue
        Pw = [Mds0 @ v.co for f in comp for v in f.verts]; xs = [p.x for p in Pw]; ys = [p.y for p in Pw]; zs = [p.z for p in Pw]
        if 0.903 < min(xs) and max(xs) < 0.975 and 5.105 < min(ys) and max(ys) < 5.226 and 2.995 < min(zs) and max(zs) < 3.06:
            for f in comp: uvs.setdefault(dmats[f.material_index], f.loops[0][duvl].uv.copy())
            kill += comp; nh += 1
    R['handle_removed_comps'] = nh
    if nh != 5: raise RuntimeError('old handle comps %d' % nh)
    uv_dw = uv_of(bm, duvl, lambda f: dmats[f.material_index] == 'M_StairWhite')
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    ri = slot(dst, 'M_HandleRed'); gi = slot(dst, 'M_HandleGrip'); swi = slot(dst, 'M_StairWhite')
    Minv = Mds0.inverted(); C = P['crank']; nc = 0
    for k in ('hub', 'arm', 'knob', 'pin'): nc += len(add_geom(bm, Minv, C[k], ri, duvl, uvs.get('M_HandleRed')))
    nc += len(add_geom(bm, Minv, C['grip'], gi, duvl, uvs.get('M_HandleGrip')))
    bm.to_mesh(dst.data); dst.data.update(); bm.free(); R['crank_faces'] = nc
    dst['r5_crank'] = '%s: interior crank on the existing white housing (red hub / arm / knob, cream grip) replaces the staple handle' % TAG
    # ---------------------------------------------------------------- 5. strut bracket (fixed, on the frame object) + strut body / rod
    bm = bmesh.new(); bm.from_mesh(frame.data); fuvl = bm.loops.layers.uv.active
    fai = slot(frame, 'M_Alu'); nb = 0
    for g in P['bracket']: nb += len(add_geom(bm, Matrix.Identity(4), g, fai, fuvl, uv_fa))
    bm.to_mesh(frame.data); frame.data.update(); bm.free(); R['bracket_faces'] = nb
    frame['r5_bracket'] = '%s: gas-strut bracket + pin on the cabin liner aft return (0.96, 5.79-5.83, 2.30)' % TAG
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
        ob['r5'] = '%s: aft gas strut (%s), baked per frame in the door_main clip; bracket on the liner aft return, stud on the aft hinge fin' % (TAG, 'body' if ob is body else 'rod')
    # ---------------------------------------------------------------- 6. checks
    bad = {}
    for n in HIER:
        worst = 0.0
        for f in range(0, 101, 2):
            sc.frame_set(f); worst = max(worst, mdiff(O[n].matrix_world, WB[n][f]))
        if worst > 1e-5: bad[n] = round(worst, 7)
    sc.frame_set(0); R['poses_changed'] = bad
    if bad: R['problems'].append('poses changed %r' % bad)
    # strut: eyes on the pin / stud every frame, rod inside the body
    sl_ = []
    for f in range(101):
        sc.frame_set(f)
        A_ = rod.matrix_world.translation; Ub = body.matrix_world.translation
        Ast = st.matrix_world @ (Mst0.inverted() @ Vector(S['frames'][0]['A']))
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
        for k, kp in (('leaf_fus', 'lf_pairs'), ('stairs_fus', 'sf_pairs'), ('leaf_stairs', 'ls_pairs')):
            if c[k] > b[k]: news.append('f%d %s %d>%d %r' % (f, k, c[k], b[k], c[kp]))
        if c['strut_any']: news.append('f%d strut %r' % (f, c['st_pairs']))
    R['clash_new'] = news
    if news: R['problems'].append('%d new clashes' % len(news))
    FP1 = {o.name: fp(o) for o in O if o.library is None and o.name not in CHG and o.name not in STRUT}
    R['other_meshes_unchanged'] = FP0 == FP1
    if not R['other_meshes_unchanged']: R['problems'].append('mesh changed: %r' % [k for k in FP0 if FP0.get(k) != FP1.get(k)][:10])
    R['counts'] = {n: [len(O[n].data.vertices), len(O[n].data.polygons)] for n in sorted(CHG | set(STRUT))}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_md5_after'] = md5f(D.filepath); R['src_unchanged'] = R['src_md5_after'] == R['src_md5']
    R['out'] = OUT; R['ok'] = not R['problems'] and R['src_unchanged']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(LOG, 'w'), indent=1, default=str); print('R5_BUILD', R.get('ok'))
