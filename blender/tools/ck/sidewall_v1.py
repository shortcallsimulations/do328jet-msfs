# DO328JET - cockpit side console / AIRFLOW box / column + rudder pedals pass v3 (2026-10-16).  Builds the changes on copies (prefix SW1_)
# in collection CKREV_Sidewall for review; APPLY=True swaps them into the model objects (old meshes kept as <mesh>_pre_sw1, fake user),
# translates the moved roots and puts the new box objects into INT_MainPanel.  NOT idempotent: apply once, after the builders
# (build_lhside / build_mainpanel / build_pedals / build_simaids) - CKPT_SideConsole_L['sw_applied'] guards a second apply.
# the author: 'The sidewall is way too large. The airflow adjustment switch should be at about the halfway point of the rectangular indentation';
# mic opening ~6 cm from AIRFLOW; TMJ Furnishing photo = main reference (outboard side follows the fuselage, inboard side straight, the
# space to the rudder skid plates); remodel the boot; yoke may move; mirror RH (no document door / tiller on the RH side); v2 sheet:
# 'The green circle shouldn't be larger than the rest of the panel but yes fix 1 and 2 as well please'; 'confirm the distance between the
# wall and the rudder skid plate. The rudders and yoke may need to move a little bit?'; v3 sheets: 'Apply and deploy and commit as well'.
#   1. console inboard wall straight at |BL| 0.775 (DW 0.087): SideConsole, ConsoleTrim, FootwellWall, FootwellFill (navy), StowageLid
#   2. AIRFLOW / mic face (WingLower): inboard edge inside the box side, AIRFLOW unit AF_DX inboard, mic opening MIC_DX (6 cm from AIRFLOW,
#      plate re-tessellated with the opening as a hole), whole face DY aft (-0.105 -> STA ~3.30, U + B photo triangulation); cord follows
#   3. CKPT_AirflowRecess_<s>: navy box from under the panel wing to the face (inboard side on the wall line, top, sloped outboard side)
#   4. NO STORAGE AREA placard to the photo spot; column boot = leather gaiter; column + yoke COL_DX outboard (+0.03), outboard pedal +
#      skid plate PL1_DX outboard (+0.08; TMJ floor: plate 4 cm from the wall), pedal housing widened on its outboard side
# exec() with optional PFX, K, S0, DW, DY, TAB_DZ, AF_DX, MIC_DX, PLAC_DX, RIM, LID, COL_DX, PL1_DX, BOOT, BRACKET, APPLY.
import bpy, bmesh
from mathutils import Vector
PFX = globals().get('PFX', 'SW1_')
K = globals().get('K', 0.149); S0 = globals().get('S0', 3.74)
DY = globals().get('DY', -0.105)         # v3 (the author OK'd 'fix 1'): the AIRFLOW / mic face sits at the aft end of a navy box that protrudes from under
                                         # the panel wing (U + B triangulation: face STA ~3.30, the side panel's forward edge); DY < 0 = aft
LID = globals().get('LID', True)         # v3 (the author's green circle): the aft stowage lid follows the console's inboard wall
COL_DX = globals().get('COL_DX', 0.03)   # v3 ('fix 2' + 'the rudders and yoke may need to move'): control column + yoke + boot outboard
PL1_DX = globals().get('PL1_DX', 0.08)   # v3: outboard rudder pedal + its floor skid plate outboard (TMJ photo: plate 4 cm from the console wall)
TAB_DZ = globals().get('TAB_DZ', 0.0)
AF_DX = globals().get('AF_DX', -0.012)    # AIRFLOW unit inboard: slot centre |BL| 0.808 -> 0.796, under the middle of the wing's handle recess (|BL| 0.779 .. photo 0.794)
MIC_DX = globals().get('MIC_DX', -0.0415)   # v1d (the author: 'the distance between the mic opening and the airflow control is significantly smaller in the
                                          # reference photos'): mic opening centre |BL| 0.897 -> 0.856 = 6.0 cm from the AIRFLOW slot (TMJ 5.9, close-up 5.4, F/O photo 6.2; was 10.1)
MIC_C = (0.8975, 2.449)                   # mic opening centre (|BL|, WL) before the move
APPLY = globals().get('APPLY', False)
BOOT = globals().get('BOOT', True); BRACKET = globals().get('BRACKET', False)
import math     # True: swap the edited meshes into the model objects (old meshes kept as <name>_pre_sw1, fake user)
RIM = globals().get('RIM', 0.003)         # box edge proud of the face (v2: 25 mm recess rim; v3: flush box, 3 mm lip)
PLAC_DX = globals().get('PLAC_DX', 0.099)
W0 = 0.688
DW = globals().get('DW', 0.087)           # v2 (TMJ Furnishing photo, VP-calibrated: the console's inboard top edge is parallel to the floor rivet rows,
                                          # i.e. straight fore-aft; with the blue front photo's box edge -> |BL| 0.775 all along). None = v1 taper
def d(y): return DW if DW is not None else K * max(0.0, S0 - y)
def wall(y): return W0 + d(y)
sc = bpy.context.scene
coll = bpy.data.collections.get('CKREV_Sidewall')
if coll is None:
    coll = bpy.data.collections.new('CKREV_Sidewall')
if coll.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(coll)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_SideConsole_L'].get('sw_applied'):      # v3: not idempotent - only after the builders re-made the parts
    raise RuntimeError('sidewall pass already applied (%s) - re-run the builders first' % bpy.data.objects['CKPT_SideConsole_L']['sw_applied'])

def fresh(nm):
    old = bpy.data.objects.get(nm)
    if old is not None:
        me = old.data if old.type == 'MESH' else None
        bpy.data.objects.remove(old, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)

def dup(nm):
    o = bpy.data.objects[nm]; n = PFX + nm; fresh(n)
    c = o.copy(); c.data = o.data.copy(); c.name = n; c.data.name = n
    coll.objects.link(c); c.hide_render = False; c.hide_viewport = False; c['review_of'] = nm
    RV['made'].append(n); return c

def edit(obj, fn, bisect_y=None):
    mw = obj.matrix_world; mi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(obj.data)
    if bisect_y is not None:
        co = mi @ Vector((0.0, bisect_y, 0.0)); no = (mw.to_3x3().transposed() @ Vector((0.0, 1.0, 0.0))).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    mats = [m.name if m else '' for m in obj.data.materials]
    vmat = {}
    for f in bm.faces:
        for v in f.verts: vmat.setdefault(v.index, set()).add(mats[f.material_index] if f.material_index < len(mats) else '')
    bm.verts.index_update()
    n = 0
    for v in bm.verts:
        w = mw @ v.co; w2 = fn(w.copy(), vmat.get(v.index, set()))
        if w2 is not None and (w2 - w).length > 1e-7: v.co = mi @ w2; n += 1
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return n

def retess(obj, s):
    """re-fill the AIRFLOW / mic face plate (front and back) as a polygon with the mic opening as a hole - the builder's ring_loft pairs
    outer-loop and bay-loop vertices index by index, which folds once the bay moves sideways"""
    from mathutils.geometry import tessellate_polygon
    mw = obj.matrix_world
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
    mats = [m.name if m else '' for m in obj.data.materials]; ip = mats.index('M_CkPanel')
    nrm = mw.to_3x3()
    out = []
    for side, want in (('front', Vector((0.0, 0.99, 0.14))), ('back', Vector((0.0, -0.99, -0.14)))):
        fs = [f for f in bm.faces if f.material_index == ip and (nrm @ f.normal).normalized().dot(want) > 0.9
              and (((mw @ f.calc_center_median()).y > 3.165 - DY) == (side == 'front'))]
        fset = set(fs); bnd = [e for f in fs for e in f.edges if sum(1 for g in e.link_faces if g in fset) == 1]
        loops = []; left = set(bnd)
        while left:
            e0 = left.pop(); lp = [e0.verts[0], e0.verts[1]]
            while True:
                nxt = [e for e in lp[-1].link_edges if e in left]
                if not nxt: break
                e = nxt[0]; left.discard(e); v = e.other_vert(lp[-1])
                if v is lp[0]: break
                lp.append(v)
            loops.append(lp)
        if len(loops) != 2: out.append('%s: %d loops - skipped' % (side, len(loops))); continue
        loops.sort(key=lambda l: -(max((mw @ v.co).x for v in l) - min((mw @ v.co).x for v in l)))
        bmesh.ops.delete(bm, geom=fs, context='FACES_ONLY')
        P = [[((mw @ v.co).x, (mw @ v.co).z) for v in lp] for lp in loops]
        tris = tessellate_polygon([[Vector((x, z, 0.0)) for x, z in p] for p in P])
        flat = [v for lp in loops for v in lp]; nf = 0
        for t in tris:
            try:
                f = bm.faces.new([flat[i] for i in t])
            except ValueError:
                continue
            f.material_index = ip; f.smooth = False; f.normal_update()
            if (nrm @ f.normal).dot(want) < 0: f.normal_flip()
            nf += 1
        out.append('%s: %d -> %d faces' % (side, len(fs), nf))
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return out

for s, S in ((1.0, 'L'), (-1.0, 'R')):
    # 1. taper
    def f_console(w, m):
        ax = s * w.x; g = min(1.0, max(0.0, (1.0 - ax) / (1.0 - W0))); w.x = s * (ax + d(w.y) * g); return w
    def f_rigid(w, m):
        w.x = s * (s * w.x + d(w.y)); return w
    def f_fwall(w, m):
        ax = s * w.x
        w.x = s * (ax + d(w.y) if ax < 0.75 else ax + max(0.0, d(w.y) - 0.125)); return w
    o = dup('CKPT_SideConsole_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_console, bisect_y=S0)))
    o = dup('CKPT_ConsoleTrim_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_rigid, bisect_y=S0)))
    o = dup('CKPT_FootwellWall_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_fwall)))
    o = dup('CKPT_FootwellFill_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_rigid)))
    nav = bpy.data.materials.get('M_CkPanel')
    for i in range(len(o.data.materials)): o.data.materials[i] = nav
    # 2. AIRFLOW / mic face
    XM = [(0.688, 0.777), (0.784, 0.779), (0.795, 0.795 + AF_DX), (0.822, 0.822 + AF_DX), (0.860, 0.860)]   # v3: inboard edge inside the box side
    def xmap(ax):
        if ax <= XM[0][0]: return XM[0][1]
        for (a0, b0), (a1, b1) in zip(XM, XM[1:]):
            if ax <= a1: return b0 + (b1 - b0) * (ax - a0) / (a1 - a0)
        return ax
    def f_face(w, m):
        ax = s * w.x
        if 0.866 <= ax <= 0.926 and 2.42 <= w.z <= 2.48:          # mic opening: pocket, jack, rim ring
            w.x = s * (ax + MIC_DX); w.y -= DY; return w
        if ax < 0.86:
            ax = min(wall(w.y) - 0.003, 0.7838) if (w.z < 2.39 and ax < 0.70) else xmap(ax)
        w.x = s * ax
        if w.z > 2.39:
            w.y -= DY
            if DY < 0 and w.z < 2.41: w.z -= 0.004       # v3: plate bottom sinks under the console top (no z-fight aft of the old face)
        if 'M_CkPlacard' in m and w.z > 2.44: w.z += TAB_DZ; w.y += TAB_DZ * 0.1333
        return w
    o = dup('CKPT_WingLower_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_face)))
    src = bpy.data.objects['CKPT_WingLower_' + S]
    flip = sum(1 for pa, pb in zip(src.data.polygons, o.data.polygons) if pa.area > 1e-8 and pb.normal.dot(pa.normal) < 0.0)
    RV['notes'].append('%s flipped faces %d' % (o.name, flip))
    RV['notes'] += ['%s %s' % (o.name, t) for t in retess(o, s)]
    bad = sum(1 for p in o.data.polygons if (o.matrix_world @ p.center).y > 3.165 - DY and abs(p.normal.y) > 0.9 and p.normal.y < 0
              and o.data.materials[p.material_index].name == 'M_CkPanel')
    RV['notes'].append('%s backward front-plate faces after retess %d' % (o.name, bad))
    CY0, CY1 = 3.171, 3.537                     # cord span: jack .. mic clip
    def f_cord(w, m):
        dd = ((s * w.x - MIC_C[0]) ** 2 + (w.y - 3.17) ** 2 + (w.z - MIC_C[1]) ** 2) ** 0.5
        h = min(1.0, max(0.0, 1.0 - (dd - 0.03) / 0.22)); w.x += s * MIC_DX * h
        if w.y < CY1: w.y = CY1 - (CY1 - w.y) * (CY1 - (CY0 - DY)) / (CY1 - CY0)     # v3: coil compressed between the moved jack and the clip
        return w
    o = dup('CKPT_MicCord_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_cord)))
    o = dup('CKPT_ConsolePlacard_' + S); o.location.x += s * PLAC_DX
    if LID:                                     # v3: aft stowage lid onto the console's inboard wall (was 9 cm proud of it)
        o = dup('CKPT_StowageLid_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_console)))
    # 4d. v3: control column (+ yoke, yoke switches / click spots) and the outboard rudder pedal (+ arm, floor skid plate) move outboard;
    #     the pedal-adjust housing between the pedals widens on its outboard side; the inboard pedal stays next to the pedestal
    def mv(nm, dx, root=True):
        src_ = bpy.data.objects[nm]; mw_ = src_.matrix_world.copy(); c = dup(nm)
        c.parent = None; c.matrix_world = mw_; c.location.x += dx
        c['sw_move'] = dx if root else 0.0; c['sw_child'] = not root; return c
    if COL_DX:
        col = bpy.data.objects['CKPT_Column_' + S]
        mv(col.name, s * COL_DX)
        for ch in col.children_recursive: mv(ch.name, s * COL_DX, root=False)
    if PL1_DX:
        arm = bpy.data.objects['CKPT_PedalArm_%s1' % S]
        mv(arm.name, s * PL1_DX)
        for ch in arm.children_recursive: mv(ch.name, s * PL1_DX, root=False)
        mv('CKPT_PedalChannel_%s1' % S, s * PL1_DX)
        def f_pbox(w, m):
            ax = s * w.x; t = min(1.0, max(0.0, (ax - 0.440) / 0.030)); w.x = s * (ax + PL1_DX * t); return w
        o = dup('CKPT_PedalBox_' + S); RV['notes'].append('%s %d' % (o.name, edit(o, f_pbox)))

    # 4b. v2: control-column boot = soft black leather gaiter (TMJ Furnishing photo: wrinkled, flaring onto the floor) instead of the stepped rubber rings
    if BOOT:
        import math
        o = dup('CKPT_ColumnBoot_' + S); me = o.data; mw = o.matrix_world; mi = mw.inverted()
        cx, cy, z0 = s * (0.436 + COL_DX), 3.3254, 2.1135
        bm = bmesh.new()
        def rr(a, b, r, t):                      # rounded-rect point at angle-param t (0..1) - superellipse
            th = 2 * math.pi * t; c, si = math.cos(th), math.sin(th); n = 4.0
            return (a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(si) ** (2 / n), si))
        NS, NR = 48, 14; H = 0.165
        rings = []
        for j in range(NR + 1):
            u = j / NR; z = z0 + H * u
            # half-sizes: floor footprint 100 x 135 (clear of the pedal channels' inner rails) -> collar 47 x 52 mm; leather drape bulges a little at mid height
            a = 0.100 + (0.047 - 0.100) * (u ** 0.75) + 0.008 * math.sin(math.pi * u)
            b = 0.135 + (0.052 - 0.135) * (u ** 0.75) + 0.008 * math.sin(math.pi * u)
            if j == NR: a, b = 0.047, 0.052
            ring = []
            for i in range(NS):
                t = i / NS; x, y = rr(a, b, 0.0, t)
                k = (1.0 - u) ** 0.6 * u ** 0.5   # wrinkles strongest low-mid, none at the floor edge / collar
                w = 1.0 + k * (0.075 * math.sin(7 * 2 * math.pi * t + 1.3 * u * 6) + 0.035 * math.sin(3 * 2 * math.pi * t + 0.7))
                w *= 1.0 + 0.02 * math.sin(2 * math.pi * u * 2.5) * (1.0 - u)      # two soft horizontal folds
                ring.append(bm.verts.new(mi @ Vector((cx + s * x * w, cy + y * w, z))))
            rings.append(ring)
        top = [bm.verts.new(mi @ Vector((cx + s * x, cy + y, z0 + H + 0.012))) for x, y in (rr(0.047, 0.052, 0, i / NS) for i in range(NS))]
        rings.append(top)
        bmat = [m.name for m in me.materials].index('M_CkBoot') if 'M_CkBoot' in [m.name for m in me.materials] else 0
        for j in range(len(rings) - 1):
            for i in range(NS):
                f = bm.faces.new((rings[j][i], rings[j][(i + 1) % NS], rings[j + 1][(i + 1) % NS], rings[j + 1][i])); f.material_index = bmat; f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        # outward check (column axis): flip all if the first face points inward
        f0 = bm.faces[0]; f0.normal_update(); cen = f0.calc_center_median()
        if f0.normal.dot((mw @ cen) - Vector((cx, cy, (mw @ cen).z))) < 0:
            for f in bm.faces: f.normal_flip()
        me.clear_geometry(); bm.to_mesh(me); bm.free(); me.update()
        o['detail'] = ('Control-column boot v2 (TMJ Furnishing photo): soft black leather gaiter, floor footprint 200 x 270 mm flaring onto the floor between the pedal channels, '
                       '165 mm high to a collar round the column, wrinkled - ESTIMATED; click spot that hides / shows the column + yoke')
        RV['notes'].append('%s rebuilt (%d verts)' % (o.name, len(me.vertices)))
    # 4c. v2: mic clip mounting bracket (TMJ photo: beige plate with two screws behind the light spring prongs)
    if BRACKET:
        hb = bpy.data.objects['CKPT_MicHolder_' + S]
        nm = PFX + 'CKPT_MicBracket_' + S; fresh(nm)
        me = bpy.data.meshes.new(nm); ob = bpy.data.objects.new(nm, me); coll.objects.link(ob); RV['made'].append(nm)
        mb = bpy.data.materials.get('M_MicBracket') or bpy.data.materials.new('M_MicBracket'); mb.diffuse_color = (0.62, 0.55, 0.44, 1.0)
        ms = bpy.data.materials.get('M_CkMetal'); me.materials.append(mb); me.materials.append(ms)
        bb = [hb.matrix_world @ Vector(c) for c in hb.bound_box]
        bx = max(abs(v.x) for v in bb) + 0.0015; y0_, y1_ = min(v.y for v in bb) - 0.004, max(v.y for v in bb) + 0.004; z0_, z1_ = min(v.z for v in bb) + 0.012, max(v.z for v in bb) + 0.026
        bm = bmesh.new()
        def P(x, y, z): return bm.verts.new((s * x, y, z))
        t_ = 0.002
        v = [P(bx, y0_, z0_), P(bx, y1_, z0_), P(bx, y1_, z1_), P(bx, y0_, z1_), P(bx - t_, y0_, z0_), P(bx - t_, y1_, z0_), P(bx - t_, y1_, z1_), P(bx - t_, y0_, z1_)]
        for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in q])
        for zz in (z0_ + 0.25 * (z1_ - z0_), z0_ + 0.75 * (z1_ - z0_)):          # two screw heads
            c = Vector((s * (bx - t_ - 0.0006), (y0_ + y1_) / 2, zz)); rs = 0.0028
            ring = [bm.verts.new(c + Vector((0, rs * math.cos(a_), rs * math.sin(a_)))) for a_ in [2 * math.pi * k / 12 for k in range(12)]]
            f = bm.faces.new(ring); f.material_index = 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            f.normal_update()
            if f.normal.x * s > 0.5: f.normal_flip()
        bm.to_mesh(me); bm.free(); me.update()
        ob['detail'] = 'hand-mic clip mounting bracket (TMJ Furnishing photo): beige plate with two screws behind the spring prongs - ESTIMATED'
    # 3. v3 AIRFLOW / mic box: the face (moved DY aft) closes the aft end of a navy box that protrudes from under the panel wing - inboard
    #    side on the console wall line, top from under the wing to the face, sloped outboard side up against the side panel; edges RIM proud
    nm = PFX + 'CKPT_AirflowRecess_' + S; fresh(nm)
    me = bpy.data.meshes.new(nm); ob = bpy.data.objects.new(nm, me); coll.objects.link(ob); RV['made'].append(nm)
    for mn in ('M_CkPanel', 'M_CkGlare'): me.materials.append(bpy.data.materials.get(mn))
    bm = bmesh.new()
    def yf(z): return 3.189 + (2.496 - z) * 0.1333 - DY - 0.004          # 4 mm forward of the face front (tilted 8 deg)
    def yb(z): return yf(z) + 0.004 + RIM                                 # box aft edge
    ZF = 2.4042; ZT = 2.523; T = 0.005; TT = 0.008; YA = 3.128; YT0 = 3.172
    XO_T = 0.902; XO_B = 0.962                     # face outboard edge at the top / at the console top (sloped side)
    def V(x, y, z): return bm.verts.new((s * x, y, z))
    def F(vs, mat, want):
        f = bm.faces.new(vs); f.material_index = mat; f.smooth = False
        f.normal_update()
        if f.normal.dot(Vector((s * want[0], want[1], want[2]))) < 0: f.normal_flip()
        return f
    xi = lambda y: wall(y); xo = lambda y: wall(y) + T
    zc = ZT - TT                                   # sides run up under the top
    # inboard side (cheek) on the wall line
    c = [V(xi(YA), YA, ZF), V(xi(YA), yb(ZF), ZF), V(xi(YA), yb(zc), zc), V(xi(YA), YA, zc),
         V(xo(YA), YA, ZF), V(xo(YA), yb(ZF), ZF), V(xo(YA), yb(zc), zc), V(xo(YA), YA, zc)]
    F([c[0], c[1], c[2], c[3]], 0, (-1, 0, 0))     # inboard face
    F([c[4], c[5], c[6], c[7]], 1, (1, 0, 0))      # inside
    F([c[1], c[5], c[6], c[2]], 0, (0, 1, 0))      # aft edge
    # top: from under the wing's aft face to the box's aft edge
    t0 = [V(xi(YA), YT0, zc), V(XO_T, YT0, zc), V(XO_T, yb(ZT), zc), V(xi(YA), yb(ZT), zc)]
    t1 = [V(xi(YA), YT0, ZT), V(XO_T, YT0, ZT), V(XO_T, yb(ZT), ZT), V(xi(YA), yb(ZT), ZT)]
    F(t1, 0, (0, 0, 1))                            # top
    F(t0, 1, (0, 0, -1))                           # underside (inside the box)
    F([t0[3], t0[2], t1[2], t1[3]], 0, (0, 1, 0))  # aft edge
    F([t0[0], t0[3], t1[3], t1[0]], 0, (-1, 0, 0)) # inboard edge
    F([t0[1], t0[2], t1[2], t1[1]], 0, (1, 0, 0))  # outboard edge
    # sloped outboard side
    def xs(z): return XO_T + (XO_B - XO_T) * (zc - z) / (zc - ZF)
    o1 = [V(xs(zc), YA, zc), V(XO_B, YA, ZF), V(XO_B, yb(ZF), ZF), V(xs(zc), yb(zc), zc)]
    o2 = [V(xs(zc) - T, YA, zc), V(XO_B - T, YA, ZF), V(XO_B - T, yb(ZF), ZF), V(xs(zc) - T, yb(zc), zc)]
    F(o1, 0, (1, 0, -0.3))                         # outer face
    F(o2, 1, (-1, 0, 0.3))                         # inside
    F([o2[3], o2[2], o1[2], o1[3]], 0, (0, 1, 0))  # aft edge
    bm.to_mesh(me); bm.free(); me.update()
    ob['detail'] = 'review v3: AIRFLOW / mic box (inboard side on the console wall, top under the wing, sloped outboard side; face at its aft end)'

if APPLY:
    tgt = bpy.data.collections.get('INT_MainPanel')
    for n in list(RV['made']):
        c = bpy.data.objects[n]; orig = c.get('review_of')
        if orig and ('sw_move' in c.keys()):            # v3 moved part: translate the original root (children follow), drop the copy
            o = bpy.data.objects[orig]
            if not c['sw_child']: o.location.x += c['sw_move']; RV['notes'].append('moved %s %+.3f' % (orig, c['sw_move']))
            me_ = c.data; bpy.data.objects.remove(c, do_unlink=True)
            if me_ is not None and me_.users == 0: bpy.data.meshes.remove(me_)
            continue
        if orig:
            o = bpy.data.objects[orig]
            if orig.startswith('CKPT_ConsolePlacard_'):
                o.location = c.location
            else:
                old = o.data; keep = old.name; old.name = keep + '_pre_sw1'; old.use_fake_user = True
                o.data = c.data; o.data.name = keep
            bpy.data.objects.remove(c, do_unlink=True)
        else:
            c.name = n[len(PFX):]; c.data.name = c.name
            for cl in list(c.users_collection): cl.objects.unlink(c)
            tgt.objects.link(c); c['reg_dz'] = 0.115; c.hide_render = False; c.hide_viewport = False
            c['detail'] = ('AIRFLOW / mic box (v3 sidewall pass, tools/ck/sidewall_v1.py): navy box protruding aft from under the panel wing, '
                           'inboard side on the console wall line, top from the wing to the face, sloped outboard side; the AIRFLOW / mic face '
                           'closes its aft end at STA ~3.30 (U + B photo triangulation)')
            RV['notes'].append('new ' + c.name)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_SideConsole_L']['sw_applied'] = 'v3 DW %.3f DY %.3f COL_DX %.3f PL1_DX %.3f' % (DW or 0.0, DY, COL_DX, PL1_DX)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
