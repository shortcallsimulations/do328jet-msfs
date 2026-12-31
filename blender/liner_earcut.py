# DO328JET - lining cut-outs under the glareshield ears (v0.57, 2026-10-11; the author on the RH-end comparison: 'This can use another pass').
# Airframe step: run AFTER the cockpit builders and _register.py MODE='apply' (the ears must sit in their final, registered place).
# Why: CKPT_Liner is the generic 'cockpit side / ceiling lining, 0.070 m inset from the skin' (build_cockpit, INFERRED).  It belongs to the
# airframe frame; the panel group (panel, glareshield, ears) moved +0.115 m with the photo registration, so under / behind each glareshield
# end the lining now stands in front of the panel wing's navy face and pokes out under the soffit in front of the panel top / DU corner.
#   1. CKPT_Reveal_Windshield_<s> / CKPT_Seal_Windshield_<s> vertices under an ear (within 0.15 m), or from the ear tip U_TIP outboard
#      under the glareshield soffit / body (within 0.05 m), are lifted LIFT m above that surface (behind it).
#   2. CKPT_Liner, outboard of |BL| U_DENSE: the v0.57 cut (faces whose centre is under an ear / the soffit and that every eye sees in
#      front of cockpit geometry go).  Then all vertices within PRESS m under an ear / soffit / glareshield body (|BL| >= U_TIP) are
#      pressed up LIFT m behind it.
#   3. inboard of U_DENSE, the v0.57b dense cut (the author: 'Just some clipping in the screens'): ray fans from the crew / photo eyes (EYES_R, mirrored for the LH
#      side) over the box BOX at each glareshield end; a lining / reveal / seal face that some ray sees first goes if every such ray,
#      continued through it, hits cockpit (INT_*) geometry within BEHIND m and not more than SKIN_TOL beyond the fuselage skin (no
#      hole opens; openings under 3 mm (CRACK) are ignored and up to max(HOLE_N rays, HOLE_F of them) may leak through mesh seams).
#      Repeated until stable.
#      (v0.57 tested only face centres before the press - stretched / partly hidden faces survived as shards.)
#   4. v0.59 WING PRESS + CUT (finding J; the author 2026-10-11: 'Go for the J fix'): the generic lining stood in front of the outboard third of each
#      panel wing (and of the AIRFLOW / mic-bay face under it) - in the photos the wing face runs to the wall.  Lining faces in WING_BOX
#      are subdivided (WING_CUTS) for a clean edge; a face goes when some eye (EYES_R, mirrored) sees it and, for every eye and sample
#      point that sees it, the line of sight continued through it meets PANEL-GROUP geometry (INT_MainPanel / INT_Glareshield and the
#      COVER names) within WING_BEHIND m before the fuselage skin - so the lining is only removed where the panel is right behind it
#      (no hole can open, and the lining's own back surface does not count as cover).  Repeated until stable.
#      v0.59b: that cut alone left slivers along the wing outline, so first every lining vertex some eye sees in front of a wing face is
#      pressed forward onto that face (wing_press); the cut then only removes what is left.  v0.59c: pocket faces excluded from the
#      press, unpressed neighbours follow part of the press (fillet, WING_FILLET); v0.59d: lining inside the mic-bay pocket deleted.
#   v0.60 (the author's v0.59 sim test: 'theres some clipping going on near the panel'): step 4 is OFF (WING_CUT False) - the shards it left
#      came from wings built for the unlifted panel (their outboard ends stood 3-5 cm through the lining after _register.py's lift).
#      build_mainpanel v3.8 fits the wings to the lining where they finally sit, so the lining stays whole there (the wing face meets it).
#      EAR_LEGACY / EAR_PRESS switch the v0.57 cut and press under the ears (glare_v7 v7.2 ears lie on the cabin side of the lining).
# Idempotent: the untouched meshes are kept as '<mesh>__src' (fake user); every run starts from a copy.  MODE='undo' puts the untouched
# meshes back - the pipeline does that together with _register.py undo, because build_mainpanel reads the lining (wing fairing).  If an object was rebuilt since
# (no 'earcut' prop), its current mesh becomes the new source.  Writes _earcut_result.json.
import bpy, bmesh, json, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_earcut_result.json"
U_HI = 0.955; Y_LO, Y_HI = 3.09, 3.65; Z_LO = 2.25; BEHIND = 0.60; PRESS = 0.03; LIFT = 0.004; U_TIP = 0.42
UP = Vector((0, 0, 1))
U_DENSE = 0.66                                     # v0.57b: dense cut inboard of this |BL| (ear tip, DU corner, panel up to the yoke);
                                                   # outboard the v0.57 face-centre cut stays (finer cuts there left a jagged edge
                                                   # between lining and panel wing under the ear strip; v0.57's look was approved)
BOX = ((0.42, 3.08, 2.55), (U_DENSE, 3.50, 2.98))  # v0.57b dense cut: |BL|, STA, WL (registered) around each ear tip / DU corner
RAY_UP = 0.35
COVER_COLLS = ('INT_MainPanel', 'INT_Glareshield', 'INT_Pedestal')
COVER_NAMES = ('CKPT_Glareshield', 'CKPT_SideConsole_L', 'CKPT_SideConsole_R', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
               'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R', 'CKPT_Reveal_SideWin_L', 'CKPT_Reveal_SideWin_R', 'CKPT_GSEar_L', 'CKPT_GSEar_R')
SPACING = globals().get('SPACING', 0.001)           # ray-fan spacing on the box (m); the front photo camera's pixel is ~0.8 mm there
HOLE_N, HOLE_F = 2, 0.01       # a face still goes with up to max(2 rays, 1 %) 'hole' rays: single rays leak through the seams between
                               # separate meshes (panel top / soffit / DU bezel) where no real gap is
CRACK = 0.0015                 # a 'hole' ray counts only if the parallel rays 1.5 mm above and below leak too: the photo cameras sit
                               # level with the panel top and graze through the < 3 mm wedge between panel top and soffit at the ear tip
MAXIT = 6; SKIN_TOL = 0.04     # cockpit geometry up to 4 cm beyond the skin still counts as cover (the panel wings' top / outboard edges
                               # reach 0.5-3 cm outside FUS_Body under the ears; the sim culls the skin from inside, so the crew sees them)
WING_BOX = ((0.55, 3.00, 2.10), (0.99, 3.42, 2.86))   # v0.59 wing cut: |BL|, STA, WL (registered)
WING_CUTS = 3; WING_BEHIND = 0.30; WING_IT = 4
WING_PRESS = 0.10; WING_SINK = 0.004; WING_FILLET = 0.03      # v0.59b: lining vertices in front of a wing face pressed up to 10 cm forward, 4 mm into it
WING_OBJ = ('CKPT_PanelWing_%s', 'CKPT_PanelWing_%s_Fairing', 'CKPT_WingLower_%s')
WING_CUT = globals().get('WING_CUT', False); EAR_LEGACY = globals().get('EAR_LEGACY', True); EAR_PRESS = globals().get('EAR_PRESS', True)
EYES_R = [(0.006, 4.546, 2.813), (-0.027, 4.309, 2.889), (0.436, 4.15, 3.115), (-0.436, 4.15, 3.115), (-0.436, 3.94, 3.08), (0.0, 4.0, 2.95),
          (-0.60, 3.95, 2.95)]      # photo cams (registered), crew sim eyes, design eye, centre, F/O leaning outboard
def fresh(o):
    """restore o's mesh from its __src copy (make the copy the first time / after a rebuild)"""
    sn = o.name+'__src'; src = bpy.data.meshes.get(sn); made = False
    if src is None or not o.get('earcut'):
        if src is not None and src is not o.data: src.name = sn+'_old'; src.use_fake_user = False
        src = o.data.copy(); src.name = sn; src.use_fake_user = True; made = True
    old = o.data; new = src.copy(); new.name = o.name+'_earcut'; o.data = new
    if old is not src and old.users == 0: bpy.data.meshes.remove(old)
    return new, made
def opaque(o):
    """False for what the sim does not draw solid: glass / screen cover glass, glazing, invisible click boxes, cutters / references"""
    if 'Glass' in o.name or 'Glazing' in o.name or o.name.endswith('_Click') or o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_')): return False
    if o.get('msfs_env_occluder'): return False
    ms = [m.material.name for m in o.material_slots if m.material]
    return not ms or not all(('Glass' in n or n == 'M_OH_Click') for n in ms)
def bvh(names):
    dg = bpy.context.evaluated_depsgraph_get(); V = []; P = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; k = len(V)
        V += [M @ v.co for v in me.vertices]; P += [tuple(k+i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P) if P else None
def scene_bvh():
    """what the sim draws between the crew / photo eyes and the glareshield ends: every opaque rendered mesh in that space except the
    fuselage skin (closed exterior mesh, culled from inside).  Returns (BVH, [(object index, polygon index)], [object names],
    [object is cockpit interior (INT_* collection)])."""
    dg = bpy.context.evaluated_depsgraph_get(); V = []; P = []; OWN = []; NM = []; INT = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name in ('FUS_Body', 'FUS_Dorsal') or not opaque(o): continue
        bb = [o.matrix_world @ Vector(b) for b in o.bound_box]
        if max(b.y for b in bb) < 2.9 or min(b.y for b in bb) > 4.7 or max(b.z for b in bb) < 2.3 or min(b.z for b in bb) > 3.4: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; k = len(V); oi = len(NM); NM.append(o.name)
        INT.append(any(c.name.startswith('INT_') for c in o.users_collection))
        V += [M @ v.co for v in me.vertices]
        for p in me.polygons: P.append(tuple(k+i for i in p.vertices)); OWN.append((oi, p.index))
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P), OWN, NM, INT
def fan(E, lo, hi):
    """ray directions from eye E covering the box lo..hi at about SPACING m on the box"""
    c = (lo+hi)*0.5; Z = (c-E).normalized(); X = Z.cross(UP).normalized(); Y = Z.cross(X); a = []; b = []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                w = Vector((x, y, z))-E; dz = max(w.dot(Z), 0.05); a.append(w.dot(X)/dz); b.append(w.dot(Y)/dz)
    st = SPACING/(c-E).length; a0, a1, b0, b1 = min(a), max(a), min(b), max(b)
    na = int((a1-a0)/st)+1; nb = int((b1-b0)/st)+1
    for i in range(na):
        for j in range(nb):
            yield (Z+X*(a0+i*st)+Y*(b0+j*st)).normalized()
def leak(T, INT, OWN, SK, q, d):
    """True when the line of sight continued from q leaves the cockpit: no cockpit (INT_*) geometry within BEHIND m, or only beyond the
    fuselage skin (+SKIN_TOL)"""
    hb = T.ray_cast(q, d, BEHIND); hs = SK.ray_cast(q, d, BEHIND) if SK else (None, None, None, None)
    return hb[0] is None or not INT[OWN[hb[2]][0]] or (hs[0] is not None and hs[3] < hb[3]-SKIN_TOL)
def dense(objs):
    """v0.57b: delete lining / reveal / seal faces that some eye sees in front of cockpit geometry and that no eye sees in front of a hole"""
    D = {'iter': [], 'deleted': {}}; SK = bvh(['FUS_Body', 'FUS_Dorsal']); proc = {o.name: o for o in objs}; eyes = []
    for t in 'LR':
        s = 1 if t == 'L' else -1
        lo = Vector((min(s*BOX[0][0], s*BOX[1][0]), BOX[0][1], BOX[0][2])); hi = Vector((max(s*BOX[0][0], s*BOX[1][0]), BOX[1][1], BOX[1][2]))
        for e in EYES_R: eyes.append((t, Vector(e) if t == 'R' else Vector((-e[0], e[1], e[2])), lo, hi))
    for it in range(MAXIT):
        T, OWN, NM, INT = scene_bvh(); cnt = {}; nr = 0
        for t, E, lo, hi in eyes:
            for d in fan(E, lo, hi):
                nr += 1; h = T.ray_cast(E, d, 3.0)
                if h[0] is None: continue
                oi, fi = OWN[h[2]]; n = NM[oi]
                if n not in proc: continue
                q = h[0]
                if not (lo.x <= q.x <= hi.x and lo.y <= q.y <= hi.y and lo.z <= q.z <= hi.z): continue
                c = cnt.setdefault((n, fi), [0, 0, q]); c[0] += 1
                if all(leak(T, INT, OWN, SK, q+d*0.002+Vector((0, 0, dz)), d) for dz in (0.0, -CRACK, CRACK)): c[1] += 1
        kill = {}; mixed = []; tol = 0
        for (n, fi), (v, hl, q) in cnt.items():
            if hl <= max(HOLE_N, HOLE_F*v): kill.setdefault(n, []).append(fi); tol += hl > 0
            else: mixed.append([n, fi, v, hl, [round(x, 3) for x in q]])
        for n, fl in kill.items():
            o = proc[n]; me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in set(fl)], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
            o['earcut'] = 1; D['deleted'][n] = D['deleted'].get(n, 0)+len(set(fl))
        D['iter'].append({'rays': nr, 'seen': len(cnt), 'killed': {n: len(f) for n, f in kill.items()}, 'tolerated': tol, 'mixed': len(mixed)})
        D['mixed'] = sorted(mixed, key=lambda m: -m[2])[:40]
        if not kill: break
    return D
def legacy_cut(bm, M, EAR, UPPER, R):
    """v0.57 cut, kept for |BL| > U_DENSE: lining faces whose centre lies under an ear (ray up within RAY_UP) or within 0.10 m under the
    glareshield soffit / body go where every eye that sees the centre sees cockpit geometry behind it before the skin (EYES_R)"""
    names = set(COVER_NAMES)
    for cn in COVER_COLLS:
        c = bpy.data.collections.get(cn)
        if c: names |= {o.name for o in c.all_objects if o.type == 'MESH' and not o.hide_render and opaque(o)}
    COVER = bvh(sorted(names)); SKIN = bvh(['FUS_Body']); kill = []; R['legacy'] = {'deleted': {}, 'kept': {}}
    for f in bm.faces:
        c = M @ f.calc_center_median(); u = abs(c.x)
        if not (U_DENSE < u <= U_HI and Y_LO <= c.y <= Y_HI and c.z >= Z_LO): continue
        tag = 'L' if c.x > 0 else 'R'; up = c+Vector((0, 0, 0.0005))
        if not ((EAR[tag] is not None and EAR[tag].ray_cast(up, UP, RAY_UP)[0] is not None) or UPPER[tag].ray_cast(up, UP, 0.10)[0] is not None):
            continue
        seen = False; hole = False
        for e in EYES_R:
            E = Vector(e) if tag == 'R' else Vector((-e[0], e[1], e[2])); d = c-E; L = d.length; d.normalize()
            if COVER.ray_cast(E, d, L-0.003)[0] is not None: continue
            seen = True
            hc = COVER.ray_cast(c+d*0.002, d, BEHIND); hs = SKIN.ray_cast(c+d*0.002, d, BEHIND) if SKIN else (None, None, None, None)
            if hc[0] is None or (hs[0] is not None and hs[3] < hc[3]): hole = True; break
        k = 'kept' if (not seen or hole) else 'deleted'; R['legacy'][k][tag] = R['legacy'][k].get(tag, 0)+1
        if k == 'deleted': kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
def cover_names():
    names = set(COVER_NAMES)
    for cn in COVER_COLLS:
        c = bpy.data.collections.get(cn)
        if c: names |= {o.name for o in c.all_objects if o.type == 'MESH' and not o.hide_render and opaque(o)}
    return sorted(names)
def in_wbox(p):
    return WING_BOX[0][0] <= abs(p.x) <= WING_BOX[1][0] and WING_BOX[0][1] <= p.y <= WING_BOX[1][1] and WING_BOX[0][2] <= p.z <= WING_BOX[1][2]
def bvh_shell(names, mats=('M_CkPanel', 'M_CkLiner')):
    """BVH of the named objects' faces in the shell materials only (v0.59c: the mic-bay pocket / slots / labels are left out, so the
    press never sinks lining into the bay; the cut removes what is left in front of it)"""
    dg = bpy.context.evaluated_depsgraph_get(); V = []; P = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        ms = [s_.material.name if s_.material else '' for s_ in o.material_slots]
        oe = o.evaluated_get(dg); me = oe.to_mesh(); Mo = o.matrix_world; k = len(V)
        V += [Mo @ v.co for v in me.vertices]
        P += [tuple(k+i for i in p.vertices) for p in me.polygons if p.material_index < len(ms) and ms[p.material_index] in mats]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P) if P else None
def wing_press(bm, M, Mi):
    """v0.59b: the per-face cut left lining slivers along the wing outline (faces straddling the wing edge keep, else a hole opens).
    Instead, every lining vertex that some eye sees through to a wing face (the eye's line through the vertex meets the wing within
    WING_BEHIND m) is moved forward (-STA) onto the wing face it stands in front of, WING_SINK into it - the lining folds in behind the
    wing outline and stays closed; beyond the outline it keeps its place, so the wall meets the wing's edge."""
    n = {'L': 0, 'R': 0}; pressed = []; done_ = set(); bm.verts.index_update()
    for tag in 'LR':
        WP = bvh_shell([x % tag for x in WING_OBJ])
        if WP is None: continue
        s_ = 1 if tag == 'L' else -1
        eyes = [Vector(e) if tag == 'R' else Vector((-e[0], e[1], e[2])) for e in EYES_R]
        for v in bm.verts:
            p = M @ v.co
            if p.x*s_ <= 0 or not in_wbox(p): continue
            front = False
            for E in eyes:
                d = (p-E).normalized()
                if WP.ray_cast(p+d*0.0005, d, WING_BEHIND)[0] is not None: front = True; break
            if not front: continue
            h = WP.ray_cast(p, Vector((0, -1, 0)), WING_PRESS)
            if h[0] is None: continue
            pressed.append((p.copy(), h[0].y-WING_SINK-p.y)); done_.add(v.index); v.co = Mi @ Vector((p.x, h[0].y-WING_SINK, p.z)); n[tag] += 1
        # v0.59c fillet: the hard press left an accordion band where pressed and unpressed vertices meet at the wing's outer edge; the
        # unpressed vertices within WING_FILLET (3-D, original positions) of a pressed one follow part of its move (smoothstep)
        if pressed:
            kd = KDTree(len(pressed))
            for i, (q, dy) in enumerate(pressed): kd.insert(q, i)
            kd.balance(); moved = 0
            for v in bm.verts:
                if v.index in done_: continue
                p = M @ v.co
                if p.x*s_ <= 0 or not in_wbox(p): continue
                q, i, dist = kd.find(p)
                if q is None or dist < 1e-6 or dist > WING_FILLET: continue
                t = 1.0-dist/WING_FILLET; w = t*t*(3-2*t)
                v.co = Mi @ Vector((p.x, p.y+w*pressed[i][1], p.z)); moved += 1
            n[tag+'_fillet'] = moved
        pressed.clear()
    return n
def pocket_clear(bm, M):
    """v0.59d: lining faces with a vertex inside the hand-mic bay pocket (box round the pocket's M_GP_Slot faces of CKPT_WingLower_<s>,
    1.5 mm margin) go - the J press uncovered the bay, and the generic lining runs through the pocket behind the face (it showed as
    grey shards inside the bay).  The pocket is closed except its opening, so nothing opens up."""
    n = 0; boxes = []
    for tag in 'LR':
        o = bpy.data.objects.get('CKPT_WingLower_'+tag)
        if o is None: continue
        ms = [s_.material.name if s_.material else '' for s_ in o.material_slots]
        if 'M_GP_Slot' not in ms: continue
        k = ms.index('M_GP_Slot'); Mo = o.matrix_world; P = []
        for poly in o.data.polygons:
            if poly.material_index == k: P += [Mo @ o.data.vertices[i].co for i in poly.vertices]
        if not P: continue
        lo = Vector([min(p[i] for p in P)-0.0015 for i in range(3)]); hi = Vector([max(p[i] for p in P)+0.0015 for i in range(3)])
        hi.y += 0.006                         # v0.59e: the pocket's dark lining starts 5 mm behind the face (light lip) - reach the face
        boxes.append((lo, hi))
    if not boxes: return 0
    kill = []
    for f in bm.faces:
        for v in f.verts:
            p = M @ v.co
            if any(lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y and lo.z <= p.z <= hi.z for lo, hi in boxes): kill.append(f); break
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES'); n = len(kill)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    return n
def wing_cut(lin):
    """v0.59 (finding J): delete lining faces that stand in front of the panel wing / the face under it from the crew and photo eyes"""
    D = {'iter': [], 'deleted': 0}; COVER = bvh(cover_names()); SK = bvh(['FUS_Body', 'FUS_Dorsal']); M = lin.matrix_world
    for it in range(WING_IT):
        T, OWN, NM, INT = scene_bvh(); li = NM.index(lin.name) if lin.name in NM else -1
        me = lin.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); kill = []; seen_n = 0; hole_n = 0
        for f in bm.faces:
            c = M @ f.calc_center_median()
            if not in_wbox(c): continue
            tag = 'L' if c.x > 0 else 'R'
            S = [c]+[c.lerp(M @ v.co, 0.7) for v in f.verts]
            seen = False; hole = False
            for e in EYES_R:
                E = Vector(e) if tag == 'R' else Vector((-e[0], e[1], e[2]))
                for q in S:
                    d = q-E; L = d.length; d.normalize(); h = T.ray_cast(E, d, L+0.003)
                    if h[0] is None or OWN[h[2]][0] != li or (h[0]-q).length > 0.004: continue
                    seen = True
                    hc = COVER.ray_cast(q+d*0.002, d, WING_BEHIND); hs = SK.ray_cast(q+d*0.002, d, WING_BEHIND) if SK else (None, None, None, None)
                    if hc[0] is None or (hs[0] is not None and hs[3] < hc[3]): hole = True; break
                if hole: break
            seen_n += seen; hole_n += hole
            if seen and not hole: kill.append(f)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            loose = [v for v in bm.verts if not v.link_faces]
            if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
        D['iter'].append({'seen': seen_n, 'hole': hole_n, 'killed': len(kill)}); D['deleted'] += len(kill)
        if not kill: break
    return D
def run():
    t0 = time.time(); R = {'lifted': {}}
    EAR = {t: bvh(['CKPT_GSEar_'+t]) for t in 'LR'}
    # ---- 2 first: lift the reveal / seal so the cover set below sees them in their final place.  v7.2: also where the glareshield
    #      soffit / body is right above (the reveal's bottom band and the lining showed as a grey patch in front of the panel's top
    #      corner at the ear tip, |BL| 0.46-0.49)
    UPPER = {t: bvh(['CKPT_GSEar_'+t, 'CKPT_GS_Soffit', 'CKPT_Glareshield']) for t in 'LR'}
    for tag in 'LR':
        for n in ('CKPT_Reveal_Windshield_'+tag, 'CKPT_Seal_Windshield_'+tag):
            o = bpy.data.objects.get(n)
            if o is None or EAR[tag] is None: continue
            me, made = fresh(o); M = o.matrix_world; Mi = M.inverted(); k = 0
            for v in me.vertices:
                p = M @ v.co
                loc = EAR[tag].ray_cast(p+Vector((0, 0, 0.0005)), UP, 0.15)[0]
                if loc is None and U_TIP <= abs(p.x) <= U_HI: loc = UPPER[tag].ray_cast(p+Vector((0, 0, 0.0005)), UP, 0.05)[0]
                if loc is not None: v.co = Mi @ Vector((p.x, p.y, loc.z+LIFT)); k += 1
            me.update(); o['earcut'] = 1; R['lifted'][n] = k
    # ---- 1. lining (v0.57b, after the author's 'Just some clipping in the screens'): press first, then cut what the eyes see.
    #      (a) vertices within PRESS m under an ear (or, from the ear tip U_TIP outboard, under the glareshield soffit / body) are pressed
    #      up to LIFT m behind it, so the lining that the +0.115 registration left inside the glareshield end stays out of sight;
    #      (b) DENSE visibility cut (replaces v0.57's face-centre test, which missed faces the press had stretched and the corners of
    #      faces whose centre was hidden): from every eye (EYES_R, mirrored for the LH side) a ray fan (STEP rad) covers the box BOX
    #      around each glareshield end / DU corner.  Every ray whose first visible hit is a lining / reveal / seal face counts for that
    #      face; the ray continued through it must hit cockpit geometry within BEHIND m before the fuselage skin, else it is a 'hole'
    #      ray.  Faces seen by at least one ray and with no hole ray are deleted; repeat until nothing changes (what was behind a
    #      deleted face can be lining too).
    lin = bpy.data.objects['CKPT_Liner']; me, made = fresh(lin); R['liner_new_source'] = made
    M = lin.matrix_world; Mi = M.inverted(); bm = bmesh.new(); bm.from_mesh(me); npress = 0
    if EAR_LEGACY: legacy_cut(bm, M, EAR, UPPER, R)
    for v in bm.verts:
        if not EAR_PRESS: break
        if not v.link_faces: continue
        p = M @ v.co; u = abs(p.x)
        if not (U_TIP <= u <= U_HI+0.02 and Y_LO <= p.y <= Y_HI+0.05 and p.z >= Z_LO): continue
        tag = 'L' if p.x > 0 else 'R'
        if EAR[tag] is None: continue
        loc = EAR[tag].ray_cast(p+Vector((0, 0, 0.0005)), UP, PRESS)[0]
        if loc is None: loc = UPPER[tag].ray_cast(p+Vector((0, 0, 0.0005)), UP, PRESS)[0]
        if loc is not None: v.co = Mi @ Vector((p.x, p.y, loc.z+LIFT)); npress += 1
    # v0.59: finer lining faces over the panel wings for the wing cut's edge (27 mm -> ~7 mm)
    if WING_CUT:
        sub = [f for f in bm.faces if in_wbox(M @ f.calc_center_median())]
        eds = list({e for f in sub for e in f.edges})
        if eds: bmesh.ops.subdivide_edges(bm, edges=eds, cuts=WING_CUTS, use_grid_fill=True)
        R['wing_sub_faces'] = len(sub)
        R['wing_pressed'] = wing_press(bm, M, Mi)
    R['pocket_cleared'] = pocket_clear(bm, M)
    bm.to_mesh(me); bm.free(); me.update(); lin['earcut'] = 1
    R['pressed'] = npress; R['flags'] = dict(WING_CUT=WING_CUT, EAR_LEGACY=EAR_LEGACY, EAR_PRESS=EAR_PRESS)
    if WING_CUT: R['wingcut'] = wing_cut(lin)
    R['dense'] = dense([lin]+[bpy.data.objects[n] for n in ('CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R', 'CKPT_Seal_Windshield_L',
                                                            'CKPT_Seal_Windshield_R') if n in bpy.data.objects])
    lin['earcut_detail'] = ("v0.57b: lining under the glareshield ears / at the ear tips and DU corners cut away / pressed behind them; v0.59: "
                            "cut where it stood in front of the panel wings / the faces under them (liner_earcut.py; uncut mesh %s__src)" % lin.name)
    R.update(ok=True, t=round(time.time()-t0, 2)); json.dump(R, open(OUT, 'w')); return R
def undo():
    """put the untouched meshes back (pipeline: before any builder that reads the lining, e.g. build_mainpanel's wing fairing)"""
    R = {'restored': []}
    for n in ('CKPT_Liner', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R', 'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R'):
        o = bpy.data.objects.get(n); src = bpy.data.meshes.get(n+'__src')
        if o is None or src is None or not o.get('earcut'): continue
        old = o.data; o.data = src.copy(); o.data.name = n+'_orig'
        if old is not src and old.users == 0: bpy.data.meshes.remove(old)
        R['restored'].append(n)
    json.dump(R, open(OUT, 'w')); return R
if __name__ == '__main__':
    result = undo() if globals().get('MODE') == 'undo' else run()
