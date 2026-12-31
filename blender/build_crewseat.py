# DO328JET - CREW SEATS v3 (2026-10-09) - pipeline step 14b2: run after build_cockpit2.py (step 14b builds the v2 seats this script
# replaces) and again after any re-run of it.  From a bpy.app.timers callback (_csrun.py, result -> _cs_result.json), ~20 s.
#
# the author 2026-10-09: "redesigning the seats completely.  Currently they are too far forward and obstruct the view when trying to look out
# of the window.  I think typically in flight sims the seats are modelled as far back as possible to avoid getting in the way of the
# camera.  Also I would like the armrests closest to the pedestal to be foldable so they don't block the view of what's on the pedestal.
# Finally, currently the yoke isn't centered with the seat."  + sheepskin covers with shell + fin fur (colour: cream / off-white),
# inboard armrests folded up at the start of a flight, pilot eye point moved to the seat / yoke centreline (msfs/positions.py).
#
# v3.1 (v0.63, 2026-10-13; the author on the door-photo comparison: 'I agree with the seats and the armrests are too far out'): seats smaller -
#   back 60 mm narrower (0.39 m at the shoulders) and 100 mm shorter (top ~WL 2.99 instead of 3.10; three photos - the cabin-door GoPro,
#   'full cockpit and yoke shape', 'cockpit aft pedastak' - all put the visible back tops well below ours, though backs may be reclined /
#   folded there), cushion 30 mm narrower; armrests 33 mm closer in (centre 0.262 from the seat centre, same fleece clearance when
#   folded); position and heights unchanged.  ESTIMATED.
# Findings that set the layout (doc/ref.md item 64):
#   * v2 seat centre BL 0.50 (TMJ plan) vs the yoke hub BL 0.436 (8-point UHQ photo fit) -> the UHQ cushion notch (traced, camA4) puts
#     the seat centre at BL 0.41-0.46: the SEAT was off.  Seat centre = yoke hub, BL +-0.436.
#   * the pilot camera (cameras.cfg 'Pilot': design eye + (0, -0.08, -0.21) = STA 4.15, WL 3.00, the author's preferred view) sat 3 mm in
#     front of the v2 head pad, its shoulder straps 85 mm either side (the 'grey slab' in the author's screenshots).  The UHQ cushions sit
#     ~0.14 m further aft and ~0.08 m lower than v2 (thigh-pad top WL ~2.27 = the camera's WL 3.00 minus a 0.73-0.76 m seated eye
#     height) -> cushion top WL 2.27 / pads 2.29, cushion front STA 3.73 = the fleece 0.19 m behind the camera at eye height
#     (sim placement on the aft part of the track, as sims do; the real track also moves the seat outboard going aft - not modelled).
# Sources: TMJ Equip. & Furn. 2.2.1 Fig. 3 'Flight Crew Seats' (base on angled tracks 'moved back and sideways simultaneously for easy
#   access'; sprung thigh pads, fore / aft, vertical movement, recline, thigh-pad adjustment, lumbar up/down + in/out, inertia-reel lock;
#   'two folding adjustable armrests', 'inertia reel shoulder harness', life-vest stowage on the back), FCOM E&F p6; photos
#   'ultra high qualiry cockpit' (cream sheepskin U cushions, notch ~7 cm wide / ~0.19 m deep), 'full cockpit and yoke shape' (fleece
#   wrapping the top and sides of the backs), 'cockpit aft pedastak', n255ds (the author 2026-10-09: cream cushion, grey crotch strap lying
#   in the notch, light grey armrests, captain's inboard armrest folded up beside the back, navy vinyl back with a stitched pouch,
#   black VERT placard on the inboard side of the base).  Sizes not in a source are ESTIMATED.
#
# Objects (INT_Cockpit), per side T = L (captain, BL +) / R (F/O):
#   CKPT_Seat_T            static: rails carriages, base, pan, cushion + back cores (navy), hinge plates, posts, controls, harness
#   CKPT_SeatTracks_T      angled rails (STA 3.81-4.12, splay 0.08 m/m outboard going aft - INFERRED angle)
#   CKPT_SeatFleece_T      sheepskin: root layer (M_Fleece_Base) + 10 alpha-tested shells (M_Fleece_S01..S10) + fins on the rim ring
#                          (M_Fleece_Fin).  Textures tex/gen_fleece.py; msfs_export FLEECE wires them (alpha MASK + cutoffs).
#   CKPT_SeatArm_T_In/Out  folding armrests, origin on the hinge (rear-bottom of the pad), anim_clip seat_arm_<t>_<in|out>, RX
#                          0 = down -> -104 deg folded up alongside the back (14 deg recline); clickable (make_cfg seat_components)
import bpy, bmesh, math, json, time, os
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
TAG = "crewseat_v3"; made = []; checks = {}; warn = []; T0 = time.time()
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
C_CK = bpy.data.collections['INT_Cockpit']
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

FL = 2.040
S3 = dict(x=0.436, front=3.730,
          cush=dict(hw=0.195, d=0.470, bot=0.170, top=0.228, pad_top=0.250, pad_d=0.200, r=0.030,
                    notch_hw=0.060, notch_d=0.170),
          base=dict(hw=0.150, v=(0.080, 0.390), w=(0.025, 0.155)),
          pan=dict(hw=0.180, v=(0.030, 0.440), w=(0.150, 0.172)),
          back=dict(v=0.460, w=0.250, recline=14.0, len=0.700, t=(0.100, 0.075), r=0.030, dish=0.030, lumbar=0.012),
          arm=dict(u=0.262, v=0.430, w=0.390, len=0.300, hw=0.0325, t=0.050, fold=-104.0),
          rails=dict(u=0.130, sta=(3.810, 4.120), splay=0.08),
          fleece=dict(pile=0.022, shells=10, drape=0.028, drape_cu=0.020, tile=0.25, fin=1.15))
CAM = Vector((S3['x'], 4.150, 3.000))          # cameras.cfg 'Pilot' (design eye STA 3.94 / WL 3.08 + (0, -0.08, -0.21)), BL = seat centre
CUT = [0.063, 0.149, 0.200, 0.243, 0.282, 0.322, 0.361, 0.408, 0.459, 0.529]   # shell alpha cutoffs -> lock coverage 88 % ... 12 % (tex/gen_fleece.py v2)

# ------------------------------------------------------------------ 0. 'before' numbers (v2 seat) for the report
def bvh_of(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def view_block(bvhs, eye, maxd=1.0):
    """fraction of view directions (yaw -120..+120 from straight ahead, pitch -45..+30) hitting the seat within maxd"""
    hit = tot = 0; side = {}
    for yaw in range(-120, 121, 6):
        for pit in range(-45, 31, 5):
            y, p = math.radians(yaw), math.radians(pit)
            d = Vector((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p)))       # yaw + = towards +X (captain's left)
            tot += 1
            if any(b.ray_cast(eye, d, maxd)[0] is not None for b in bvhs):
                hit += 1; side[yaw] = side.get(yaw, 0)+1
    return round(hit/tot, 3), {k: v for k, v in side.items() if v >= 3}
old = [bpy.data.objects.get(n) for n in ("CKPT_Seat_L",)]
if old[0] is not None:
    eye_old = Vector((0.50, 4.150, 3.000))
    b = bvh_of(old[0]); checks['v2_cam_dist'] = round((b.find_nearest(eye_old)[0]-eye_old).length, 3)
    checks['v2_view_blocked'] = view_block([b], eye_old)

# ------------------------------------------------------------------ 1. clean up (v2 seats + tracks, earlier v3 objects)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for n in ("CKPT_Seat_L", "CKPT_Seat_R", "CKPT_SeatTracks_L", "CKPT_SeatTracks_R"):
    o = bpy.data.objects.get(n)
    if o: kill(o)
vl.update()

# ------------------------------------------------------------------ 2. materials
def M_(name, rgba=None, metal=0.0, rough=0.5, keep=False):
    m = bpy.data.materials.get(name)
    if m is None: m = mat(name, rgba or (0.5, 0.5, 0.5, 1), metal, rough)
    elif rgba and not keep: m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough
    return m
M_SEAT = M_("M_CkSeat", keep=True)                                   # navy fabric (TMJ Fig. 3 photo, handout scheme)
M_SFR = M_("M_CkSeatFrame", keep=True)                               # light grey-blue structure
M_VIN = M_("M_CkSeatVinyl", (0.06, 0.08, 0.17, 1), 0.0, 0.45)        # navy vinyl back shell / pouch (n255ds)
M_ARM = M_("M_CkArmrest", (0.56, 0.60, 0.65, 1), 0.0, 0.65)          # light grey padded armrests (n255ds)
M_HARN = M_("M_CkHarness", (0.36, 0.37, 0.38, 1), 0.0, 0.85)         # grey webbing (n255ds)
M_CHR = M_("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2, keep=True)
M_BLK = M_("M_BlackPlastic", (0.03, 0.03, 0.035, 1), keep=True)
M_LEV = M_("M_CkLever", keep=True); M_MET = M_("M_CkMetal", keep=True); M_RED = M_("M_HandleRed", (0.75, 0.06, 0.05, 1), keep=True)
TEXDIR = SCR+r"\tex"
TIP = (0.770, 0.700, 0.595)                                          # linear of sRGB (226, 218, 202) - texture tip colour
def img(name, noncolor=False):
    im = bpy.data.images.get(name)
    if im is None: im = bpy.data.images.load(os.path.join(TEXDIR, name), check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    else: im.alpha_mode = 'STRAIGHT'
    return im
def fleece_mat(name, tex, cut=None, fac=1.0, norm=None):
    """preview node tree (Eevee: alpha > cutoff = hard clip) + props read by msfs_export FLEECE"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img(tex); ti.interpolation = 'Linear'
    vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs['Scale'].default_value = fac
    nt.links.new(ti.outputs['Color'], vm.inputs[0]); nt.links.new(vm.outputs['Vector'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.92; bs.inputs['Metallic'].default_value = 0.0
    if cut is not None:
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = cut
        nt.links.new(ti.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs['Alpha'])
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
        m.use_backface_culling = False
    if norm:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img(norm, True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        # the PNG is DirectX (green down): flip G for Blender's OpenGL convention
        sep = nt.nodes.new('ShaderNodeSeparateColor'); com = nt.nodes.new('ShaderNodeCombineColor'); inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(tn.outputs['Color'], sep.inputs[0]); nt.links.new(sep.outputs[0], com.inputs[0]); nt.links.new(sep.outputs[1], inv.inputs[1])
        nt.links.new(inv.outputs[0], com.inputs[1]); nt.links.new(sep.outputs[2], com.inputs[2]); nt.links.new(com.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    nt.links.new(bs.outputs[0], out.inputs[0])
    m.diffuse_color = (TIP[0]*fac, TIP[1]*fac, TIP[2]*fac, 1.0)
    m['fleece_tex'] = tex; m['fleece_fac'] = fac
    if cut is not None: m['fleece_cut'] = cut
    if norm: m['fleece_norm'] = norm
    return m
NSH = S3['fleece']['shells']
M_FB = fleece_mat("M_Fleece_Base", "DO328_FLEECE_BASE_ALBD.PNG", None, 0.85)          # no normal map in the sim (see msfs_export FLEECE)
M_FS = [fleece_mat("M_Fleece_S%02d" % (i+1), "DO328_FLEECE_SHELL_ALBD.PNG", CUT[i], round(0.45+0.55*((i+1)/NSH)**0.8, 3)) for i in range(NSH)]
M_FF = fleece_mat("M_Fleece_Fin", "DO328_FLEECE_FIN_ALBD.PNG", 0.5, 1.0)

# ------------------------------------------------------------------ 3. helpers
def area2d(P): return 0.5*sum(P[i][0]*P[(i+1) % len(P)][1]-P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P)))
def inside(P, q):
    x, y = q; c = False; n = len(P)
    for i in range(n):
        x1, y1 = P[i]; x2, y2 = P[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1+1e-12)+x1: c = not c
    return c
def dist_poly(P, q):
    q = Vector(q); best = 1e9
    for i in range(len(P)):
        a = Vector(P[i]); b = Vector(P[(i+1) % len(P)]); ab = b-a; t = max(0.0, min(1.0, (q-a).dot(ab)/max(ab.length_squared, 1e-12)))
        best = min(best, (a+ab*t-q).length)
    return best
def cdt_fill(B, spacing):
    """triangulate the inside of the CCW boundary B (list of 2D) with an interior grid; returns (2D verts, faces, boundary index -> vert)"""
    xs = [p[0] for p in B]; ys = [p[1] for p in B]; inner = []
    nx = int((max(xs)-min(xs))/spacing)+1; ny = int((max(ys)-min(ys))/spacing)+1
    for i in range(nx+1):
        for j in range(ny+1):
            q = (min(xs)+i*spacing+(0.5*spacing if j % 2 else 0.0), min(ys)+j*spacing*0.866)
            if inside(B, q) and dist_poly(B, q) > 0.55*spacing: inner.append(q)
    pts = [Vector(p) for p in B]+[Vector(q) for q in inner]
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt(pts, [], [list(range(len(B)))], 1, 1e-7)
    bmap = {}
    for k, src in enumerate(ov):
        for s_ in src:
            if s_ < len(B): bmap[s_] = k
    if len(bmap) != len(B): warn.append("cdt_fill: %d of %d boundary verts kept" % (len(bmap), len(B)))
    return [(v.x, v.y) for v in vo], [tuple(f) for f in fo], bmap
def padded(P, n_out):
    P = resample(P, n_out)
    if area2d(P) < 0: P = P[::-1]
    return P
def solid_cover(P, r, nr, drape, spacing, place, depth_fn, uvfn):
    """closed rounded solid over outline P (CCW, 2D) + the bookkeeping for its fleece cover.
    place(a, b, z) -> world point at depth z below the face (z measured along the rim profile, then down the side wall);
    depth_fn(a, b) = full thickness.  Returns V, F (outward winding after recalc), normals, cover face ids, fin rings, uv per vertex."""
    n = len(P); th = [math.pi/2*k/nr for k in range(nr+1)]
    R2 = [offset_in(P, r*(1-math.sin(t))) for t in th]; zs = [r*(1-math.cos(t)) for t in th]
    T2, TF, bmap = cdt_fill(R2[0], spacing)
    V = [place(a, b, 0.0) for (a, b) in T2]; UV = [uvfn(a, b) for (a, b) in T2]
    rings = [[bmap[i] for i in range(n)]]
    for k in range(1, nr+1):
        ids = []
        for i, (a, b) in enumerate(R2[k]):
            d = Vector(R2[k][i])-Vector(R2[0][i]); out = d.normalized() if d.length > 1e-9 else Vector((0, 0))
            ex = r*th[k]-d.length; q = Vector((a, b))+out*ex
            ids.append(len(V)); V.append(place(a, b, zs[k])); UV.append(uvfn(q.x, q.y))
        rings.append(ids)
    ids = []                                                     # drape edge (cover ends here) on the side wall
    for i, (a, b) in enumerate(P):
        d = Vector(P[i])-Vector(R2[0][i]); out = d.normalized() if d.length > 1e-9 else Vector((0, 0))
        q = Vector((a, b))+out*(r*math.pi/2-r+drape)
        ids.append(len(V)); V.append(place(a, b, r+drape)); UV.append(uvfn(q.x, q.y))
    rings.append(ids)
    ids = []
    for i, (a, b) in enumerate(P):
        ids.append(len(V)); V.append(place(a, b, max(depth_fn(a, b), r+drape+0.004))); UV.append((0.0, 0.0))
    rings.append(ids)
    F = list(TF); ncov_faces = len(TF)
    for k in range(len(rings)-1):
        A = rings[k]; B_ = rings[k+1]
        for i in range(n): F.append((A[i], A[(i+1) % n], B_[(i+1) % n], B_[i]))
        if k == len(rings)-3: ncov_faces = len(F)           # top + rim + drape band
    F.append(tuple(reversed(rings[-1])))
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in V]; ncov_ok = 0; nbad = 0
    for k, f in enumerate(F):
        try:
            bm.faces.new([vs[i] for i in f])
            if k < ncov_faces: ncov_ok += 1
        except ValueError: nbad += 1
    if nbad: warn.append("solid_cover: %d faces skipped" % nbad)
    bm.faces.ensure_lookup_table(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    Fo = [tuple(v.index for v in f.verts) for f in bm.faces]; Nv = [v.normal.copy() for v in bm.verts]
    covF = Fo[:ncov_ok]; bm.free()
    return dict(V=V, F=Fo, N=Nv, cov=covF, rings=rings, UV=UV, n=n, nr=nr)

def strap(mb, pts, wd=0.045, t=0.002, up=None, material=None):
    for A, B in zip(pts[:-1], pts[1:]):
        ax = (B-A).normalized(); ref = up or EZ
        ay = ref.cross(ax) if abs(ax.dot(ref)) < 0.9 else EX.cross(ax); ay.normalize(); az = ax.cross(ay)
        mb.add(box((A+B)/2, ax, ay, az, (B-A).length/2+0.002, wd/2, t/2), material or M_HARN)

# ------------------------------------------------------------------ 4. seats
CU = S3['cush']; BK = S3['back']; AR = S3['arm']; FLC = S3['fleece']
R_ = math.radians(BK['recline']); DV = Vector((0, math.sin(R_), math.cos(R_))); NB = Vector((0, math.cos(R_), -math.sin(R_)))
def smooth(x0, x1, x):
    t = min(max((x-x0)/(x1-x0), 0.0), 1.0); return t*t*(3-2*t)
def ctop(b): return CU['pad_top']+(CU['top']-CU['pad_top'])*smooth(CU['pad_d'], CU['pad_d']+0.07, b)
P_CU = [(-CU['hw'], 0.0), (-CU['notch_hw'], 0.0), (-CU['notch_hw'], CU['notch_d']), (CU['notch_hw'], CU['notch_d']),
        (CU['notch_hw'], 0.0), (CU['hw'], 0.0), (CU['hw'], CU['d']), (-CU['hw'], CU['d'])]
R_CU = [0.050, 0.032, 0.050, 0.050, 0.032, 0.050, 0.035, 0.035]
L_BK = BK['len']
P_BK = [(-0.185, -0.03), (0.185, -0.03), (0.195, 0.31), (0.195, 0.45), (0.148, 0.52), (0.145, L_BK), (-0.145, L_BK), (-0.148, 0.52),
        (-0.195, 0.45), (-0.195, 0.31)]          # v3.1 (v0.63): 60 mm narrower, 100 mm shorter
R_BK = [0.035, 0.035, 0.0, 0.06, 0.05, 0.05, 0.05, 0.05, 0.06, 0.0]
assert area2d(P_CU) > 0 and area2d(P_BK) > 0
def bthick(b): return BK['t'][0]+(BK['t'][1]-BK['t'][0])*min(max(b/L_BK, 0.0), 1.0)

made_seats = {}
for s, tag in ((1, 'L'), (-1, 'R')):
    XC = s*S3['x']; Y0 = S3['front']
    W = lambda u, v, w: Vector((XC+u, Y0+v, FL+w))
    ui = lambda a: -s*a; uo = lambda a: s*a                                   # inboard / outboard lateral offsets
    B0 = W(0, BK['v'], BK['w'])
    dish = lambda a, b: -BK['dish']*(a/0.195)**2-BK['lumbar']*math.sin(math.pi*min(max((b-0.08)/0.30, 0.0), 1.0))**2   # side bolsters + lumbar
    Bw = lambda a, b, c: B0+EX*a+DV*b+NB*(c+dish(a, b))
    ofs = s*0.37                                                              # different fleece pattern phase per seat
    # --- cushion + back cores (+ cover bookkeeping)
    cu = solid_cover(padded(fillet(P_CU, R_CU, 6), 150), CU['r'], 5, FLC['drape_cu'], 0.030,
                     lambda a, b, z: W(a, b, ctop(b)-z), lambda a, b: ctop(b)-CU['bot'],
                     lambda a, b: ((a+ofs)/FLC['tile'], b/FLC['tile']))
    bk = solid_cover(padded(fillet(P_BK, R_BK, 6), 170), BK['r'], 5, FLC['drape'], 0.032,
                     lambda a, b, z: Bw(a, b, z), lambda a, b: bthick(b),
                     lambda a, b: ((a-ofs)/FLC['tile'], (b+1.3)/FLC['tile']))
    mb = MB()
    mb.add((cu['V'], cu['F']), M_SEAT, True); mb.add((bk['V'], bk['F']), M_SEAT, True)
    # --- base on the rails, pan, back hinge plates, rear pouch, harness guides
    bv0, bv1 = S3['base']['v']; bw0, bw1 = S3['base']['w']; bhw = S3['base']['hw']
    rbox(mb, W(0, (bv0+bv1)/2, (bw0+bw1)/2), EX, EY, EZ, bhw, (bv1-bv0)/2, (bw1-bw0)/2, M_SFR, r=0.010)
    for u in (-S3['rails']['u'], S3['rails']['u']):                          # carriages on the rails
        for v in (bv0+0.03, bv1-0.03):
            rbox(mb, W(u, v, 0.030), EX, EY, EZ, 0.020, 0.030, 0.010, M_BLK, r=0.003)
    pv0, pv1 = S3['pan']['v']; pw0, pw1 = S3['pan']['w']
    rbox(mb, W(0, (pv0+pv1)/2, (pw0+pw1)/2), EX, EY, EZ, S3['pan']['hw'], (pv1-pv0)/2, (pw1-pw0)/2, M_SFR, r=0.006)
    rbox(mb, W(0, (pv0+pv1)/2, (bw1+pw0)/2), EX, EY, EZ, bhw-0.02, (bv1-bv0)/2-0.01, (pw0-bw1)/2+0.004, M_MET, r=0.004)   # scissor / column
    for sg in (-1, 1):                                                        # recline hinge plates
        x0 = sg*(0.185+0.006)                                             # v3.1 narrower back
        hp = [(0.36, 0.165), (0.52, 0.165), (0.56, 0.24), (0.52, 0.34), (0.44, 0.30)]
        mb.add(close_loft([[(x0-0.004, Y0+v, FL+w) for v, w in hp], [(x0+0.004, Y0+v, FL+w) for v, w in hp]]), M_SFR)
        mb.add(cyl(W(x0-0.012, 0.47, 0.25), W(x0+0.012, 0.47, 0.25), 0.016, 16), M_MET)
    PV = fillet([(-0.17, 0.16), (0.17, 0.16), (0.17, 0.50), (-0.17, 0.50)], 0.04, 4)          # life-vest pouch on the back rear
    mb.add(pillow(PV, 0.034, 0.012, lambda a, b, c: Bw(a, b, bthick(b)-0.003+c)), M_VIN, True)
    mb.add(box(Bw(0, 0.50, bthick(0.50)+0.034), EX, DV, NB, 0.15, 0.004, 0.002), M_VIN)       # pouch flap seam
    for pu in (-0.085, 0.085):                                                # harness guides on top of the back
        ring = [Bw(pu, L_BK-0.004+0.032*math.sin(t), bthick(L_BK)*0.5-(bthick(L_BK)*0.5+0.010)*math.cos(t)) for t in [math.pi*k/12 for k in range(13)]]
        mb.add(tube(ring, 0.007, 8), M_SFR)
    # --- armrest posts (static) + brackets; star knobs (height adjustment)
    for side_ in ('In', 'Out'):
        ua = (ui if side_ == 'In' else uo)(AR['u'])
        mb.add(tube([W(ua*0.73, AR['v'], 0.180), W(ua, AR['v'], 0.180)], 0.009, 8), M_SFR)
        mb.add(cyl(W(ua, AR['v'], 0.172), W(ua, AR['v'], AR['w']-0.006), 0.011, 12), M_SFR)
        sx = (1 if ua > 0 else -1)
        mb.add(cyl(W(ua+sx*0.010, AR['v'], 0.285), W(ua+sx*0.026, AR['v'], 0.285), 0.017, 6), M_BLK)
    # --- controls (TMJ Fig. 3): fore / aft bar (front), vertical-movement handle + VERT placard (inboard), thigh-pad knob, recline
    #     lever, inertia-reel lock, lumbar knob (outboard)
    mb.add(tube([W(-0.055, bv0+0.004, 0.120), W(-0.055, bv0-0.028, 0.124), W(0.055, bv0-0.028, 0.124), W(0.055, bv0+0.004, 0.120)], 0.0065, 8), M_LEV)
    mb.add(tube([W(ui(bhw-0.002), 0.20, 0.128), W(ui(bhw+0.024), 0.205, 0.130), W(ui(bhw+0.024), 0.295, 0.130), W(ui(bhw-0.002), 0.30, 0.128)], 0.0065, 8), M_LEV)
    mb.add(box(W(ui(bhw+0.0012), 0.25, 0.080), EY, EZ, EX*(-s), 0.040, 0.012, 0.0012), M_BLK)          # VERT placard
    mb.add(cyl(W(uo(bhw-0.002), 0.13, 0.110), W(uo(bhw+0.020), 0.13, 0.110), 0.017, 14), M_BLK)
    mb.add(tube([W(uo(0.218), 0.40, 0.200), W(uo(0.236), 0.35, 0.208), W(uo(0.236), 0.28, 0.212)], 0.006, 8), M_LEV)
    mb.add(cyl(W(uo(0.221), 0.28, 0.212), W(uo(0.221), 0.255, 0.214), 0.010, 10), M_BLK)
    mb.add(tube([W(ui(0.203), 0.38, 0.198), W(ui(0.221), 0.33, 0.204)], 0.006, 8), M_LEV)
    mb.add(cyl(W(ui(0.221), 0.33, 0.204), W(ui(0.221), 0.31, 0.206), 0.009, 10), M_RED)
    mb.add(cyl(Bw(uo(0.185), 0.12, 0.05), Bw(uo(0.210), 0.12, 0.05), 0.016, 12), M_BLK)
    # --- harness, unoccupied seat: shoulder straps retracted (end fittings at the guides), lap belts lying on the cushion sides,
    #     crotch strap lying in the notch (n255ds photo)
    lift = FLC['pile']+0.004
    for pu in (-0.085, 0.085):
        pts = [Bw(pu, L_BK+0.022, bthick(L_BK)*0.45), Bw(pu, L_BK+0.010, -0.012), Bw(pu, L_BK-0.040, -lift), Bw(pu, L_BK-0.115, -lift)]
        strap(mb, pts, 0.044, 0.002, up=-NB)
        e = Bw(pu, L_BK-0.135, -lift-0.002)
        mb.add(box(e, EX, DV, NB, 0.022, 0.024, 0.003), M_CHR)
    for sg in (-1, 1):
        a0 = sg*(CU['hw']+0.004)
        pts = [W(a0, 0.44, 0.200), W(sg*(CU['hw']-0.012), 0.425, ctop(0.425)+lift), W(sg*(CU['hw']-0.030), 0.32, ctop(0.32)+lift),
               W(sg*(CU['hw']-0.050), 0.25, ctop(0.25)+lift)]
        strap(mb, pts, 0.045, 0.002)
    bk_c = W(uo(CU['hw']-0.060), 0.205, ctop(0.205)+lift)                    # rotary buckle on the outboard half
    mb.add(cyl(bk_c, bk_c+EZ*0.012, 0.038, 24), M_CHR); mb.add(cyl(bk_c+EZ*0.012, bk_c+EZ*0.018, 0.020, 16), M_BLK)
    tg = W(ui(CU['hw']-0.060), 0.215, ctop(0.215)+lift)
    mb.add(box(tg, EY, EX, EZ, 0.028, 0.018, 0.0025), M_CHR)
    strap(mb, [W(0, CU['notch_d']+0.05, 0.176), W(0, CU['notch_d']-0.02, 0.175), W(0, 0.05, 0.175)], 0.040, 0.0025)
    rbox(mb, W(0, 0.035, 0.179), EX, EY, EZ, 0.030, 0.040, 0.004, M_HARN, r=0.004)
    seat = mb.build("CKPT_Seat_"+tag, [C_CK], sharp=50, origin=Matrix.Translation(W(0, 0.235, 0.0)))
    seat["detail"] = ("Crew seat v3 (TMJ Fig. 3, photos UHQ / n255ds): base on angled rails, pan, U cushion with sprung thigh pads and the "
                      "crotch-strap notch, reclined back (14 deg) with harness guides and the life-vest pouch, recline hinge, armrest posts "
                      "with height knobs, fore / aft bar, vertical-movement handle + VERT placard, thigh-pad knob, recline lever, inertia-reel "
                      "lock, lumbar knob; harness unoccupied (shoulder straps retracted, lap belts on the cushion, crotch strap in the notch). "
                      "Centre BL %.3f (yoke hub), cushion front STA %.3f (sim aft position) - sizes ESTIMATED" % (XC, Y0))
    # --- rails (angled: outboard going aft)
    mb = MB(); ra = S3['rails']; ymid = Y0+(bv0+bv1)/2
    for u in (-ra['u'], ra['u']):
        y0_, y1_ = ra['sta']
        x0_ = XC+u+s*ra['splay']*(y0_-ymid); x1_ = XC+u+s*ra['splay']*(y1_-ymid)
        A = Vector((x0_, y0_, FL+0.011)); Bp = Vector((x1_, y1_, FL+0.011)); ax = (Bp-A).normalized(); ay = EZ.cross(ax)
        mb.add(box((A+Bp)/2, ax, ay, EZ, (Bp-A).length/2, 0.016, 0.011), M_MET)
        mb.add(box((A+Bp)/2+EZ*0.0105, ax, ay, EZ, (Bp-A).length/2-0.004, 0.005, 0.0012), M_BLK)
        for k in range(int((Bp-A).length/0.0254)):                            # locking holes
            c = A+ax*(0.012+0.0254*k)+EZ*0.0112
            mb.add(cyl(c, c+EZ*0.0006, 0.0035, 8), M_BLK)
    trk = mb.build("CKPT_SeatTracks_"+tag, [C_CK], sharp=50)
    trk["detail"] = "Angled seat rails (TMJ: 'moved back and sideways simultaneously'), STA %.2f-%.2f, splay %.2f m/m - angle INFERRED" % (ra['sta'][0], ra['sta'][1], ra['splay'])
    # --- fleece: root layer + shells + fins (one mesh, UV 'UVMap')
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); mats_ = [M_FB]+M_FS+[M_FF]
    pile = FLC['pile']; h_sh = [0.002+pile*(i+1)/NSH for i in range(NSH)]
    nfin = 0
    for cov in (cu, bk):
        V, N, UV = cov['V'], cov['N'], cov['UV']
        used = sorted({i for f in cov['cov'] for i in f})
        for layer in range(NSH+1):
            h = 0.002 if layer == 0 else h_sh[layer-1]
            ang = 2.4*layer; cr = 0.0075*layer/NSH                           # 'curl': tips lean on a turning direction (<= 1.5 mm)
            du, dv = cr*math.cos(ang), cr*math.sin(ang)
            vm = {i: bm.verts.new(V[i]+N[i]*h) for i in used}
            for f in cov['cov']:
                try: face = bm.faces.new([vm[i] for i in f])
                except ValueError: continue
                face.material_index = layer; face.smooth = True
                for lp, i in zip(face.loops, f): lp[uvl].uv = (UV[i][0]+du, UV[i][1]+dv)
        # fins on the 72 deg rim ring (near the side face - where the cover's silhouette is): strands seen edge-on
        hf = pile*FLC['fin']
        for k in (4,):
            ids = cov['rings'][k]; n = len(ids); acc = 0.0
            for j in range(n):
                a, b_ = ids[j], ids[(j+1) % n]
                pa = V[a]+N[a]*0.002; pb = V[b_]+N[b_]*0.002; L_ = (pb-pa).length
                q = [bm.verts.new(pa), bm.verts.new(pb), bm.verts.new(pb+N[b_]*hf), bm.verts.new(pa+N[a]*hf)]
                face = bm.faces.new(q); face.material_index = NSH+1
                u0, u1 = acc/FLC['tile'], (acc+L_)/FLC['tile']; acc += L_
                for lp, uv in zip(face.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]): lp[uvl].uv = uv
                nfin += 1
    me = bpy.data.meshes.new("CKPT_SeatFleece_"+tag); bm.to_mesh(me); bm.free()
    for m in mats_: me.materials.append(m)
    fl = obj("CKPT_SeatFleece_"+tag, me, [C_CK])
    fl["detail"] = ("Sheepskin covers (cream, the author 2026-10-09; UHQ / n255ds photos): root layer + %d alpha-tested shells over %.0f mm pile + "
                    "%d fins on the rim; textures tex/gen_fleece.py (procedural); msfs_export FLEECE sets alpha MASK + cutoffs" % (NSH, pile*1000, nfin))
    checks['fleece_%s' % tag] = dict(verts=len(me.vertices), faces=len(me.polygons), fins=nfin)
    # --- armrests (moving parts, origin on the hinge = rear-bottom of the pad)
    for side_ in ('In', 'Out'):
        ua = (ui if side_ == 'In' else uo)(AR['u']); piv = W(ua, AR['v'], AR['w'])
        mb = MB()
        PA = fillet([(-AR['len'], -AR['hw']), (0.0, -AR['hw']), (0.0, AR['hw']), (-AR['len'], AR['hw'])], [0.025, 0.012, 0.012, 0.025], 4)
        mb.add(pillow(PA, AR['t'], 0.014, lambda p_, q_, c: piv+EY*p_+EX*q_+EZ*(0.002+c)), M_ARM, True)
        mb.add(cyl(piv+EX*(-0.018), piv+EX*0.018, 0.012, 14), M_SFR)                          # hinge knuckle
        mb.add(box(piv+EY*(-0.05)+EZ*0.002, EX, EY, EZ, 0.022, 0.05, 0.003), M_SFR)           # under-plate
        arm = mb.build("CKPT_SeatArm_%s_%s" % (tag, side_), [C_CK], sharp=50, origin=Matrix.Translation(piv))
        arm['anim_clip'] = 'seat_arm_%s_%s' % (tag.lower(), side_.lower()); arm['anim_kind'] = 'RX'
        arm['anim_keys'] = (0.0, AR['fold']/2, AR['fold']); arm['msfs_node'] = True
        arm["detail"] = ("%s %s folding armrest (TMJ Fig. 3: 'two folding adjustable armrests'): hinge at the rear of the pad on its post, "
                         "folds %.0f deg up alongside the back; click = fold / lower (%s)" % (tag, side_.lower(), -AR['fold'],
                         "starts folded up - the author" if side_ == 'In' else "starts down"))
    made_seats[tag] = (seat, fl)

# ------------------------------------------------------------------ 5. checks
vl.update()
NEW = [o for o in bpy.data.objects if o.get("tag") == TAG and o.type == 'MESH']
newnames = {o.name for o in NEW}
def bvh_world(o):
    return bvh_of(o)
seatL = [bpy.data.objects[n] for n in ("CKPT_Seat_L", "CKPT_SeatFleece_L", "CKPT_SeatArm_L_In", "CKPT_SeatArm_L_Out")]
bv = [bvh_world(o) for o in seatL]
checks['cam'] = [round(c, 3) for c in CAM]
checks['cam_dist'] = {o.name: round((b.find_nearest(CAM)[0]-CAM).length, 3) for o, b in zip(seatL, bv)}
checks['view_blocked'] = view_block(bv, CAM)
# fleece front at eye height (WL 3.00) straight behind the camera
hit = bv[1].ray_cast(CAM, Vector((0, 1, 0)), 1.0); checks['fleece_behind_cam'] = round(hit[3], 3) if hit[0] is not None else None
# clashes against the cockpit (armrests down and folded)
ENV = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in newnames and not o.hide_render and
       any(c.name in ('INT_Cockpit', 'INT_MainPanel', 'INT_SideWall', 'INT_Pedestal') for c in o.users_collection)]
def aabb(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(v[i] for v in ws) for i in range(3)], [max(v[i] for v in ws) for i in range(3)]
def ov(a, b, pad=0.0): return all(a[0][i]-pad <= b[1][i] and b[0][i]-pad <= a[1][i] for i in range(3))
def clashes(objs):
    out = {}
    for o in objs:
        ab = aabb(o); bo = bvh_world(o)
        for e in ENV:
            if e.name.startswith(('CKPT_Seat', 'CKPT_Fleece')): continue
            if not ov(ab, aabb(e)): continue
            pairs = bo.overlap(bvh_world(e))
            if pairs: out.setdefault(o.name, []).append("%s(%d)" % (e.name, len(pairs)))
    return out
checks['clash_down'] = clashes(NEW)
arms = [o for o in NEW if o.name.startswith('CKPT_SeatArm_')]
for a in arms: a.rotation_euler.x = math.radians(S3['arm']['fold'])
vl.update()
checks['clash_folded'] = clashes(arms)
checks['arm_vs_seat_folded'] = {}
for a in arms:
    tag = a.name.split('_')[2]; ba = bvh_world(a)
    for n in ("CKPT_Seat_"+tag, "CKPT_SeatFleece_"+tag):
        k = len(ba.overlap(bvh_world(bpy.data.objects[n])))
        if k: checks['arm_vs_seat_folded'].setdefault(a.name, []).append("%s(%d)" % (n, k))
for a in arms: a.rotation_euler.x = 0.0
vl.update()
checks['made'] = made; checks['t'] = round(time.time()-T0, 1)
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile()
result = dict(ok=True, checks=checks, warn=warn)
