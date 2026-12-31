# DO328JET  -  CABIN PASS 2 (v1, 2026-10-10).  Pipeline step 20c (after build_cabin2.py 20 and build_cabin3.py 20b; re-run all three
#   in that order).  Run from a bpy.app.timers callback (_genrun.make).  SECTIONS global (default: all):
#   'seats'    passenger seats rebuilt from the Sun-Air side close-up: X-leg on a floor track under the aisle armrest (both kinds),
#              cast seat-pan side frames sweeping up into an L-arm that carries the armrest pivot, armrests with a black front pad,
#              grab handle on the back, grey leather (the author); LH rows at the seat map's 30 in ahead of the exit (cabin2_geom v2); seat tracks.
#   'overhead' RH bins with 8 top-hinged doors (animated, clickable), LH closed fairing raised over the LH exit, PSU strips per row
#              (mask door, NO SMOKING / FASTEN BELT lit signs, reading lights + call buttons (clickable, lit), gaspers, grilles),
#              wall-wash and cove light strips, ceiling downlights, EXIT signs under the LH fairing.
#   'sidewall' raised border panels with recessed window bays, deep white window bezels, cylindrical pull-down shades (animated,
#              clickable), row placards, ceiling joints and grilles.
#   'lav'      lavatory interior rebuilt from five photos; bi-fold door re-hinged on the inboard jamb.
#   'lav'      (v0.42a) door slide lock + OCCUPIED light on leaf B; toilet light split (17LJ above the basin on lock, 13LJ boarding).
#   'fa'       (v0.42a) flight attendant panel 19VE (TMJ Lights + E&F Fig. 13): toggles, lamps, LAMP TEST, TEMP ADJUST; passenger
#              information panel at the FA seat.  'seats' v0.42a: row-1 harnesses (1A, 1B, 1C), table armrests; PSU v2 (E&F Fig. 12).
# Data + sources: cabin4_geom.py (C4), cabin2_geom.py (G), cabin_geom.py (CG).  Collections: INT_Cabin/INT_Seats, INT_Overhead,
# INT_Sidewall, INT_Lav; cutters CUTTERS/CUT_Cabin4.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
TAG = "cabin4"; made = []; checks = {}; warn = []
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
G = {}; exec(open(SCR+r"\cabin2_geom.py", encoding="utf-8").read(), G)
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
C4 = {}; exec(open(SCR+r"\cabin4_geom.py", encoding="utf-8").read(), C4)
SECTIONS = globals().get('SECTIONS', ['seats', 'overhead', 'sidewall', 'lav', 'fa'])
T0 = time.time(); scn = bpy.context.scene; vl = bpy.context.view_layer
FW = CG['FLOOR_WL']
scn.frame_set(0)
def coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent.children.get(c.name) is None: parent.children.link(c)
    return c
C_INT = bpy.data.collections['INT_Cabin']
C_SEAT = coll("INT_Seats", C_INT); C_OH = coll("INT_Overhead", C_INT); C_SW = coll("INT_Sidewall", C_INT); C_LAV = coll("INT_Lav", C_INT)
C_CUT = coll("CUT_Cabin4", bpy.data.collections['CUTTERS'])
def tagged(sec): return [o for o in bpy.data.objects if o.get("tag") == TAG and o.get("sec") == sec]
def clear(sec):
    for o in tagged(sec): kill(o)
_obj0 = obj
def obj(name, me, colls, M=None):                     # geo_lib.obj + section tag
    old = bpy.data.objects.get(name)
    if old is not None: kill(old)
    o = _obj0(name, me, colls, M); o["sec"] = SEC; return o
def node(o, **props):
    o["msfs_node"] = 1
    for k, v in props.items(): o[k] = v
    return o
def nb(name, mb, colls, sharp=35, origin=None):
    """MB -> object; origin = world matrix of the object frame (mesh stored relative to it)"""
    me = mb.mesh(name, sharp=sharp, origin=origin); return obj(name, me, colls, origin)

# ------------------------------------------------------------------ materials
M_LEATHER = mat("M_SeatLeather", C4['SEATC']['leather'], 0.0, 0.55)        # v2: grey leather (the author)
M_LEATHER_HI = mat("M_SeatHeadrest", C4['SEATC']['leather_hi'], 0.0, 0.6)    # lighter grey headrest panel
M_SFRAME = mat("M_SeatFrame", (0.62, 0.63, 0.65, 1), 0.7, 0.35)
M_SPLAS = mat("M_SeatPlastic", (0.55, 0.56, 0.57, 1), 0.0, 0.5)
M_ARM = mat("M_SeatArmrest", (0.06, 0.06, 0.07, 1), 0.0, 0.5)
M_BELT = mat("M_SeatBelt", (0.12, 0.12, 0.14, 1), 0.0, 0.8)
M_CHR = mat("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
M_PLAC = mat("M_PlacardWhite", (0.92, 0.91, 0.86, 1))
M_TRACK = mat("M_SeatTrack", (0.05, 0.05, 0.055, 1), 0.2, 0.6)
M_BIN = mat("M_CabBin", (0.80, 0.80, 0.78, 1), 0.0, 0.45)
M_BININ = mat("M_CabBinInside", (0.62, 0.62, 0.61, 1), 0.0, 0.7)
M_PSU = mat("M_PSU", (0.70, 0.705, 0.71, 1), 0.0, 0.45)
M_PSUD = mat("M_PSUDark", (0.10, 0.10, 0.11, 1), 0.0, 0.5)
M_LENS = mat("M_PSULens", (0.86, 0.85, 0.80, 1), 0.0, 0.2)
M_LENSD = mat("M_CabLightLens", (0.90, 0.89, 0.85, 1), 0.0, 0.25)
M_GROOVE = mat("M_CabGroove", (0.30, 0.30, 0.30, 1), 0.0, 0.8)
M_LINER = bpy.data.materials.get("M_CabLiner") or mat("M_CabLiner", (0.86, 0.85, 0.80, 1))
M_PANEL = mat("M_CabSidePanel", (0.86, 0.855, 0.82, 1), 0.0, 0.55)
M_BEZEL = mat("M_WinBezel", (0.90, 0.90, 0.88, 1), 0.0, 0.35)
M_SHADE = mat("M_WinShade", (0.84, 0.84, 0.82, 1), 0.0, 0.6)
M_SIGNF = mat("M_ExitSignFace", (0.85, 0.83, 0.78, 1))
M_SRED = mat("M_ExitSignRed", (0.80, 0.06, 0.05, 1))
M_CLICK = bpy.data.materials.get("M_OH_Click") or mat("M_OH_Click", (1.0, 0.0, 1.0, 0.2))
M_LITC = mat("M_OH_LitC", (1.0, 0.9, 0.7, 1))           # cabin warm light (msfs_export LIT 'C')
M_LITW = mat("M_OH_LitW", (1.0, 0.93, 0.8, 1))
M_LITR = mat("M_OH_LitR", (1.0, 0.1, 0.08, 1))
M_LITA = mat("M_OH_LitA", (1.0, 0.55, 0.05, 1))
M_LITB = mat("M_OH_LitB", (0.3, 0.62, 1.0, 1))
M_DARK = mat("M_GripDark", (0.10, 0.10, 0.11, 1), 0.0, 0.6)
M_STEEL = mat("M_SteelBrushed", (0.72, 0.72, 0.74, 1), 1.0, 0.3)

# ------------------------------------------------------------------ cabin lining law (as build_cabin / build_cabin2)
_FB = bpy.data.objects['FUS_Body']
_tmp_me = _FB.data.copy(); _tmp = bpy.data.objects.new("_tmpF4", _tmp_me); scn.collection.objects.link(_tmp)
_mm = _tmp.modifiers.new("M", 'MIRROR'); _mm.use_axis[0] = True; _mm.use_mirror_merge = True
vl.update(); FMESH = bpy.data.meshes.new_from_object(_tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(_tmp, do_unlink=True); bpy.data.meshes.remove(_tmp_me)
_SEC = {}
def section(y):
    key = round(y, 4)
    if key in _SEC: return _SEC[key]
    bm = bmesh.new(); bm.from_mesh(FMESH)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    A = sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P)
    A = [(a-2*math.pi, r_) for a, r_ in A[-3:]]+A+[(a+2*math.pi, r_) for a, r_ in A[:3]]
    xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
    import bisect as _bs
    def rf(phi):                                                   # binary search (v1 scanned linearly - 5 min for the bezels)
        i = _bs.bisect_left(xs, phi)
        if i <= 0: return rs[0]
        if i >= len(xs): return rs[-1]
        t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
    _SEC[key] = (zc, rf); return _SEC[key]
def liner_pt(y, phi, gap=0.0):
    """inner lining surface at STA y, angle phi (0 top, +90 LH), offset inward (toward the axis) by gap"""
    zc, rf = section(y); r0 = rf(phi); z0 = zc+r0*math.cos(phi); r = r0-CG['liner_inset'](z0)-gap
    return (r*math.sin(phi), zc+r*math.cos(phi))
def phi_of_z(y, z, s, gap=0.0, lo=2.0, hi=178.0):
    """angle on side s (+1 LH / -1 RH) where the (offset) lining reaches height z"""
    a, b = math.radians(lo), math.radians(hi)
    for _ in range(50):
        m = 0.5*(a+b)
        if liner_pt(y, s*m, gap)[1] > z: a = m
        else: b = m
    return s*0.5*(a+b)
def liner_x(y, z, s, gap=0.0): return liner_pt(y, phi_of_z(y, z, s, gap), gap)[0]
def phi_of_x(y, x, gap=0.0):
    """upper-half angle where the (offset) lining reaches |x|"""
    s = 1 if x > 0 else -1; a, b = 0.0, math.radians(100)
    for _ in range(50):
        m = 0.5*(a+b)
        if abs(liner_pt(y, s*m, gap)[0]) < abs(x): a = m
        else: b = m
    return s*0.5*(a+b)
def skin_pt(y, phi, inset):
    zc, rf = section(y); r = rf(phi)-inset
    return (r*math.sin(phi), zc+r*math.cos(phi))
def catmull(P, n_per=6):
    """Catmull-Rom through P (open), n_per samples per span"""
    P = [Vector(p) for p in P]; Q = [P[0]-(P[1]-P[0])]+P+[P[-1]+(P[-1]-P[-2])]; out = []
    for i in range(1, len(Q)-2):
        p0, p1, p2, p3 = Q[i-1], Q[i], Q[i+1], Q[i+2]
        for k in range(n_per):
            t = k/n_per; t2 = t*t; t3 = t2*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    out.append(P[-1]); return [(v.x, v.y) for v in out]
def offset_curve(C, d, side=1):
    """open polyline C offset by d to its left (side 1) / right (-1)"""
    out = []
    for i, p in enumerate(C):
        a = Vector(C[max(i-1, 0)]); b = Vector(C[min(i+1, len(C)-1)]); t = (b-a).normalized(); n = Vector((-t.y, t.x))*side
        out.append((p[0]+n.x*d, p[1]+n.y*d))
    return out
def ribbon(curves_by_y, close=False):
    """loft open (x, z) polylines (same count) along STA: [(y, [(x, z)...])] -> (V, F)"""
    V = []; F = []; n = len(curves_by_y[0][1])
    for y, C in curves_by_y: V += [(x, y, z) for (x, z) in C]
    for j in range(len(curves_by_y)-1):
        for k in range(n-1 if not close else n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    return V, F
def plane_frame(c, n, up_hint=(0, 0, 1)):
    """orthonormal frame on a plane through c with normal n: (ey = +STA, ez = in-plane 'up', n)"""
    n = Vector(n).normalized(); ey = Vector((0, 1, 0)); ey = (ey-n*ey.dot(n)).normalized(); ez = n.cross(ey).normalized()
    if ez.dot(Vector(up_hint)) < 0: ez = -ez
    return Vector(c), ey, ez, n
def bvh_world(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V
def overlaps(A, B):
    out = {}
    TB = {}
    for a in A:
        ta = bvh_world(a)[0]
        for b in B:
            if b is a or b.type != 'MESH': continue
            if b.name not in TB: TB[b.name] = bvh_world(b)[0]
            k = len(ta.overlap(TB[b.name]))
            if k: out[a.name+'|'+b.name] = k
    return out
OB = lambda *n: [bpy.data.objects[x] for x in n if bpy.data.objects.get(x)]

# ======================================================================================== 1. SEATS
SEC = 'seats'
if 'seats' in SECTIONS:
    S = G['SEAT']; REC = math.radians(S['back_recline']); sR, cR = math.sin(REC), math.cos(REC)
    UL = C4['SEATC']['u_leg']
    def seat_mesh(kind, name, stud_u=None, no_aisle_arm=False, trim=0.0, no_centre_arm=False):
        s = 1 if kind == 'S' else -1
        L = lambda u, v, w: Vector((s*u, v, w))
        mb = MB()
        if kind == 'S': places = [(0.05, 0.51)]; arms = [(0.0, 0.05), (0.51-trim, 0.56-trim)]; rails = [0.05, 0.51-trim]; u_end = 0.56-trim
        else: places = [(0.05, 0.51), (0.56, 1.02)]; arms = [(0.0, 0.05), (0.51, 0.56)]; rails = [0.05, 0.535, 1.00]; u_end = 1.02
        if no_aisle_arm: arms = arms[1:]
        if no_centre_arm: arms = [a for a in arms if not (0.4 < a[0] < 0.6)]            # v0.42a: row 1 doubles - table armrests (TMJ F&E)
        # ---- cushions (as v1: raised rounded front edge)
        PC = resample(fillet(ccw([(0.02, 0.335), (0.48, 0.335), (0.48, 0.415), (0.07, 0.447), (0.02, 0.43)]), [0.02, 0.02, 0.03, 0.05, 0.02], 4), 48)
        wtop = lambda v: 0.447-0.032*(v-0.07)/0.41
        for (u0, u1) in places:
            mb.add(pillow(PC, u1-u0-0.004, 0.03, lambda a, b, c, u0=u0: L(u0+0.002+c, a, b)), M_LEATHER, True)
        # ---- backs: v1 outline / recline / thickness law (seat 1A's harness is fitted to it) + raised headrest panel, side
        #      bolsters, grab handle on the top (SA09 / grey photo), tray table, latch, placard, literature pocket
        PB = resample(fillet(ccw([(-0.225, -0.08), (0.225, -0.08), (0.212, 0.18), (0.236, 0.44), (0.240, 0.60), (0.20, 0.715), (-0.20, 0.715),
                                  (-0.240, 0.60), (-0.236, 0.44), (-0.212, 0.18)]), [0.02, 0.02, 0, 0, 0, 0.07, 0.07, 0, 0, 0], 6), 72)
        TB = 0.085; bv, bw = S['back_base']
        tb = lambda b: 0.095-0.025*min(max(b/0.715, 0.0), 1.0)
        def bmap(uc, cfun): return lambda a, b, c: L(uc+a, bv+b*sR+cfun(b, c)*cR, bw+b*cR-cfun(b, c)*sR)
        PH = resample(fillet(ccw([(-0.19, 0.47), (0.19, 0.47), (0.19, 0.67), (-0.19, 0.67)]), [0.03, 0.03, 0.07, 0.07], 5), 40)
        PBL = resample(fillet(ccw([(-0.215, 0.02), (-0.165, 0.02), (-0.165, 0.45), (-0.215, 0.45)]), 0.02, 3), 24)
        PT = fillet(ccw([(-0.17, 0.26), (0.17, 0.26), (0.17, 0.54), (-0.17, 0.54)]), 0.02, 4)
        PP = fillet(ccw([(-0.175, 0.04), (0.175, 0.04), (0.175, 0.23), (-0.175, 0.23)]), 0.015, 3)
        PL = ccw([(-0.07, 0.47), (0.07, 0.47), (0.07, 0.50), (-0.07, 0.50)])
        for (u0, u1) in places:
            uc = (u0+u1)/2
            mb.add(pillow(PB, TB, 0.022, bmap(uc, lambda b, c: c*tb(b)/TB)), M_LEATHER, True)
            mb.add(pillow(PH, 0.010, 0.005, bmap(uc, lambda b, c: c-0.008)), M_LEATHER_HI, True)          # headrest panel (front)
            for sg in (-1, 1):                                                                            # side bolsters (front)
                Q = [(sg*a, b) for (a, b) in PBL]
                mb.add(pillow(ccw(Q), 0.010, 0.005, bmap(uc, lambda b, c: c-0.008)), M_LEATHER, True)
            mb.add(pillow(PT, 0.009, 0.003, bmap(uc, lambda b, c: tb(b)-0.002+c)), M_SPLAS, False)           # tray table (rear)
            mb.add(pillow(PL, 0.001, 0.0, bmap(uc, lambda b, c: tb(b)+0.007+c)), M_PLAC, False)              # life-vest placard
            mb.add(pillow(PP, 0.012, 0.004, bmap(uc, lambda b, c: tb(b)-0.004+c)), M_LEATHER, True)          # literature pocket
            m0 = bmap(uc, lambda b, c: tb(b)+c)
            mb.add(box(m0(0.0, 0.552, 0.006), (s, 0, 0), (0, cR, -sR), (0, sR, cR), 0.03, 0.008, 0.009), M_SPLAS)   # tray latch
            # grab handle on the top of the back, centre (SA09: grey U-handle) - a flattened loop standing on the top edge
            hb = 0.712; hp = [m0(-0.045, hb-0.015, -0.035), m0(-0.045, hb+0.020, -0.030), m0(-0.030, hb+0.034, -0.026), m0(0.030, hb+0.034, -0.026),
                              m0(0.045, hb+0.020, -0.030), m0(0.045, hb-0.015, -0.035)]
            mb.add(tube(hp, 0.0065, 8), M_SPLAS)
            # lap belt (as v1)
            for sg in (-1, 1):
                pts = [(uc+sg*0.205, 0.47), (uc+sg*0.12, 0.37), (uc+sg*0.03, 0.315)]
                for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
                    A = L(ua, va, wtop(va)+0.004); B = L(ub, vb, wtop(vb)+0.004); ax = (B-A).normalized()
                    ay = Vector((0, 0, 1)).cross(ax).normalized(); az = ax.cross(ay).normalized()
                    mb.add(box((A+B)/2, ax, ay, az, (B-A).length/2+0.004, 0.022, 0.0015), M_BELT)
            mb.add(box(L(uc, 0.31, wtop(0.31)+0.009), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.035, 0.022, 0.006), M_CHR)
        # ---- seat-pan side frames: cast plates under the cushion with a flared lower lip, sweeping up at the rear into the L-arm that
        #      carries the armrest pivot (SITZ close-up).  At every armrest line; the double's window end gets the plate without the arm.
        SP_ARM = fillet(ccw([(0.030, 0.258), (0.380, 0.258), (0.455, 0.300), (0.488, 0.400), (0.492, 0.578), (0.455, 0.598), (0.438, 0.560),
                             (0.430, 0.425), (0.400, 0.350), (0.340, 0.328), (0.030, 0.328)]), [0.012, 0.03, 0.05, 0.03, 0.01, 0.012, 0.01, 0.03, 0.04, 0.02, 0.012], 4)
        SP_LOW = fillet(ccw([(0.030, 0.258), (0.400, 0.258), (0.440, 0.300), (0.440, 0.328), (0.030, 0.328)]), [0.012, 0.03, 0.02, 0.01, 0.012], 4)
        lines = [((a0+a1)/2 if (kind == 'D' or a0 < 0.3) else 0.524-trim, True) for (a0, a1) in arms]   # single: wall-side frame 11 mm in
        if no_aisle_arm: lines.append((0.025, False))
        if kind == 'D': lines.append((u_end-0.025, False))
        for (ul, with_arm) in lines:
            P = SP_ARM if with_arm else SP_LOW
            mb.add(pillow(P, 0.014, 0.004, lambda a, b, c, ul=ul: L(ul-0.007+c, a, b)), M_SFRAME, True)
            lw = 0.030 if ul < u_end-0.04 else 0.014                                                    # narrower at the wall line
            lo = ul-lw/2 if ul < u_end-0.04 else ul-0.016
            mb.add(pillow(fillet(ccw([(0.03, 0.252), (0.40, 0.252), (0.40, 0.266), (0.03, 0.266)]), 0.005, 2), lw, 0.005,
                          lambda a, b, c, lo=lo: L(lo+c, a, b)), M_SFRAME, True)                                  # flared lower lip
        # ---- armrests: grey body, black pad on the front half, pivot hub at the top of the L-arm
        PA = fillet(ccw([(0.060, 0.583), (0.470, 0.583), (0.470, 0.632), (0.060, 0.632)]), [0.02, 0.012, 0.012, 0.02], 4)
        PAD = fillet(ccw([(0.040, 0.600), (0.270, 0.600), (0.270, 0.646), (0.040, 0.646)]), [0.022, 0.006, 0.010, 0.022], 4)
        for (a0, a1) in arms:
            ac = (a0+a1)/2
            mb.add(pillow(PA, a1-a0-0.004, 0.010, lambda a, b, c, a0=a0: L(a0+0.002+c, a, b)), M_SPLAS, True)
            mb.add(pillow(PAD, a1-a0, 0.012, lambda a, b, c, a0=a0: L(a0+c, a, b)), M_ARM, True)
            mb.add(cyl(L(a0+0.002, 0.462, 0.588), L(a1-0.002, 0.462, 0.588), 0.016, 14), M_SFRAME)
        # ---- pan rails + front / rear cross tubes (as v1)
        for ur in rails: mb.add(box(L(ur, 0.255, 0.300), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.010, 0.205, 0.018), M_SFRAME)
        for vt in (0.07, 0.43): mb.add(cyl(L(0.015, vt, 0.300), L(u_end-0.015, vt, 0.300), 0.016, 12), M_SFRAME)
        # ---- X-leg on the floor track (SITZ): base rail with the front stud and rear track fittings, front post with a lightening
        #      hole, two crossing flat struts (rear fitting -> pan front, front post foot -> pan rear)
        def bar(p0, p1, w, t):
            p0 = Vector(p0); p1 = Vector(p1); ax = (p1-p0).normalized(); az = Vector((s, 0, 0)); ay = az.cross(ax).normalized()
            return box((p0+p1)/2, ax, ay, az, (p1-p0).length/2, w/2, t/2)
        mb.add(bar(L(UL, 0.065, 0.026), L(UL, 0.530, 0.026), 0.030, 0.022), M_SFRAME)                          # base rail
        mb.add(box(L(UL, 0.095, 0.018), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.016, 0.040, 0.014), M_SFRAME)        # front stud fitting (on the 3 mm track)
        mb.add(box(L(UL, 0.505, 0.020), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.017, 0.045, 0.016), M_SFRAME)       # rear track fitting
        mb.add(cyl(L(UL-0.022, 0.520, 0.030), L(UL+0.022, 0.520, 0.030), 0.007, 10), M_CHR)                    # its bolt
        out = fillet(ccw([(0.070, 0.040), (0.185, 0.040), (0.165, 0.262), (0.085, 0.262)]), 0.012, 3)
        inn = fillet(ccw([(0.105, 0.085), (0.150, 0.085), (0.138, 0.215), (0.112, 0.215)]), 0.010, 3)
        mb.add(plate_hole(out, inn, 0.016, lambda a, b, c: L(UL-0.008+c, a, b)), M_SFRAME)                      # front post
        mb.add(bar(L(UL, 0.505, 0.035), L(UL, 0.170, 0.250), 0.032, 0.016), M_SFRAME)                          # diagonal 1
        mb.add(bar(L(UL, 0.150, 0.060), L(UL, 0.430, 0.250), 0.028, 0.014), M_SFRAME)                          # diagonal 2
        mb.add(cyl(L(UL-0.012, 0.292, 0.150), L(UL+0.012, 0.292, 0.150), 0.010, 10), M_SFRAME)                 # crossing bolt
        # ---- baggage-bar tube (as v1, from the leg line outboard)
        if kind == 'S':
            bar_ = [(UL, 0.14, 0.04), (0.25, 0.13, 0.045), (0.36, 0.115, 0.055), (0.425, 0.10, 0.08), (0.46, 0.09, 0.13), (0.48, 0.08, 0.20), (0.495, 0.075, 0.29)]
        else:
            bar_ = [(UL, 0.14, 0.04), (0.70, 0.13, 0.045), (0.85, 0.115, 0.055), (0.93, 0.10, 0.075), (0.965, 0.09, 0.12), (0.985, 0.08, 0.20), (1.00, 0.075, 0.29)]
        mb.add(tube([L(*p) for p in bar_], 0.012), M_SFRAME)
        if kind == 'S' and stud_u:                       # v0.42a: TMJ F&E 3.2.1 'The outboard legs are secured to wall fittings' - singles too
            # the LH lower lining curves in UNDER the seat's outboard edge (lining at h 0.075 ~ u 0.46 vs the frame line 0.52): plate on
            # the lining, a short stud and a strut up to the wall-side frame at h 0.29, all inside the lining (first run: 4 cm into it)
            mb.add(box(L(stud_u-0.003, 0.10, 0.075), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.022, 0.022), M_SFRAME)
            mb.add(cyl(L(stud_u-0.026, 0.10, 0.075), L(stud_u-0.005, 0.10, 0.075), 0.008, 10), M_SFRAME)
            mb.add(tube([L(0.495, 0.078, 0.29), L(stud_u-0.022, 0.10, 0.098)], 0.010), M_SFRAME)
        if kind == 'D' and stud_u:                                                                             # FCOM 'SIDE STUD'
            mb.add(cyl(L(0.925, 0.10, 0.075), L(stud_u-0.006, 0.10, 0.075), 0.008, 10), M_SFRAME)
            mb.add(box(L(stud_u-0.006, 0.10, 0.075), (s, 0, 0), (0, 1, 0), (0, 0, 1), 0.003, 0.022, 0.022), M_SFRAME)
            mb.add(tube([L(0.985, 0.078, 0.29), L(0.975, 0.10, 0.12), L(0.94, 0.10, 0.075)], 0.010), M_SFRAME)       # window-end strut to the stud
        me = mb.mesh(name, sharp=40)
        return me
    xw = liner_x(9.0, FW+0.075-0.022, -1); stud_u = G['RH_INB']-xw
    # v0.42a fix: the analytic liner_x lies ~8 cm outside the modelled LH lower lining here (first run: studs 4 cm into CAB_Liner /
    # FUS_Body) - the single's wall-fitting length is now ray-cast on CAB_Liner at the plate's lower edge / centre for the rows using it
    _TL = bvh_world(bpy.data.objects["CAB_Liner"])[0]
    def stud_s(ys):
        d = 9.0
        for y in ys:
            for h in (0.053, 0.075, 0.097):
                hit = _TL.ray_cast(Vector((G['LH_INB']+0.30, y+0.10, FW+h)), Vector((1, 0, 0)), 1.0)
                if hit[0] is not None: d = min(d, hit[0].x)
        return d-G['LH_INB']-0.001
    MNAMES = ("ME_SeatSingle", "ME_SeatDouble", "ME_SeatSingle_L08", "ME_SeatSingle_L11", "ME_SeatSingleBox", "ME_SeatDouble_R01")
    for nm in MNAMES:
        me0 = bpy.data.meshes.get(nm)
        if me0: me0.name = nm+"_old"
    LF = G['LH_FRONT']
    ME_S = seat_mesh('S', "ME_SeatSingle", stud_s([LF[k] for k in range(len(LF)) if k not in (0, 7, 10)])); ME_D = seat_mesh('D', "ME_SeatDouble", stud_u)
    ME_8 = seat_mesh('S', "ME_SeatSingleBox", stud_s([LF[0], LF[7]]), no_aisle_arm=True)  # L01 + L08: table in the aisle armrest (box)
    ME_11 = seat_mesh('S', "ME_SeatSingle_L11", stud_s([LF[10]]), trim=0.008)            # last LH row: the cabin narrows aft of STA 14.4
    checks['stud_s'] = [round(stud_s([LF[k] for k in range(len(LF)) if k not in (0, 7, 10)]), 4), round(stud_s([LF[0], LF[7]]), 4), round(stud_s([LF[10]]), 4)]
    ME_D1 = seat_mesh('D', "ME_SeatDouble_R01", stud_u, no_aisle_arm=True, no_centre_arm=True)   # R01 (1B / 1C): tables in both armrests
    seats = []
    for k, y in enumerate(G['LH_FRONT']):
        o = bpy.data.objects["CAB_Seat_L%02d" % (k+1)]
        o.data = ME_8 if k in (0, 7) else (ME_11 if k == 10 else ME_S); o.matrix_world = Matrix.Translation((G['LH_INB'], y, FW)); o["front_sta"] = y; seats.append(o)
    for k, y in enumerate(G['RH_FRONT']):
        o = bpy.data.objects["CAB_Seat_R%02d" % (k+1)]; o.data = ME_D1 if k == 0 else ME_D; o.matrix_world = Matrix.Translation((G['RH_INB'], y, FW)); seats.append(o)
    for nm in [n+"_old" for n in MNAMES]:
        me0 = bpy.data.meshes.get(nm)
        if me0 and me0.users == 0: bpy.data.meshes.remove(me0)
    for o in seats:
        o["detail"] = ("Passenger seat v2 (cabin pass 2, 2026-10-10): Sun-Air 'Sitzabstand' close-up - X-leg on a floor track under the aisle "
                       "armrest (front post with a lightening hole, two crossing struts, front stud + rear track fitting), cast seat-pan side "
                       "frames sweeping up into the L-arm with the armrest pivot, armrests with a black front pad, grab handle on the back; "
                       "grey leather (the author).  Back outline / recline as v1.  Sizes ESTIMATED.  Origin = inboard-front edge on the carpet")
    # seat tracks (floor) under the legs: LH BL 0.48+u_leg, RH BL 0.023-u_leg, from the first to the last seat
    clear('seats')
    tw = C4['SEATC']['track_w']; tt = C4['SEATC']['track_t']; mb = MB()
    xl = G['LH_INB']+UL; xr = G['RH_INB']-UL
    mb.add(bx(xl-tw/2, xl+tw/2, G['LH_FRONT'][0]-0.10, G['LH_FRONT'][-1]+0.62, FW-0.001, FW+tt), M_TRACK)
    mb.add(bx(xr-tw/2, xr+tw/2, G['RH_FRONT'][0]-0.10, G['RH_FRONT'][-1]+0.62, FW-0.001, FW+tt), M_TRACK)
    o = nb("CAB_SeatTracks", mb, [C_SEAT]); o["detail"] = "Seat tracks / track covers under the seat legs (SITZ), 32 mm wide - ESTIMATED"
    # ---- v0.42a: row 1 - shoulder harnesses on 1A, 1B, 1C (the author: '1B and C should have the shoulder harness too, similar to 1A') and
    #      table armrests (TMJ F&E 3.2.1: 'The front row of seats has tables stowed in the armrests'; FCOM E&F: also the seat aft of the LH
    #      exit) - box armrests on L01 / L08 (aisle) and R01 (aisle + centre).  Harness as build_cabin3 (reel on the top of the back at each
    #      place's wall-side shoulder - INFERRED), strap now lying on the v2 side bolster / headrest panel (12.5 mm proud of the back face).
    M_REEL = mat("M_HarnessReel", (0.18, 0.18, 0.19, 1), 0.0, 0.5); M_SHELL = mat("M_SeatShellGrey", (0.55, 0.56, 0.57, 1), 0.0, 0.5)
    bv, bw = S['back_base']; tb = lambda b: 0.095-0.025*min(max(b/0.715, 0.0), 1.0)
    def harness(seat, places, s, name):
        mb = MB(); EA = Vector((s, 0, 0)); EB = Vector((0, sR, cR)); EC = Vector((0, cR, -sR))
        for uc in places:
            def bp(a, b, c, uc=uc): return Vector((s*(uc+a), bv+b*sR+c*cR, bw+b*cR-c*sR))
            A_ = 0.165; btop = 0.645+math.sqrt(max(0.0, 0.07**2-(A_-0.13)**2))
            hc = bp(A_, btop+0.005, tb(btop)/2)
            mb.add(box(hc, EA, EB, EC, 0.036, 0.028, tb(btop)/2+0.004), M_REEL)
            mb.add(cyl(hc+EA*0.036, hc+EA*0.040, 0.022, 16), M_REEL)
            mb.add(box(bp(A_, btop-0.030, -0.016), EA, EB, EC, 0.030, 0.006, 0.004), M_CHR)                # strap guide
            b0s, b1s = 0.10, btop-0.024; n = 10
            for k in range(n):
                ba = b0s+(b1s-b0s)*k/n; bb = b0s+(b1s-b0s)*(k+1)/n
                p0 = bp(A_, ba, -0.0125); p1 = bp(A_, bb, -0.0125)
                mb.add(box((p0+p1)/2, EA, EB, EC, 0.0225, (bb-ba)/2+0.001, 0.0008), M_BELT)
            mb.add(box(bp(A_, 0.085, -0.0145), EA, EB, EC, 0.016, 0.028, 0.0015), M_CHR)                   # tongue
            mb.add(box(bp(A_, 0.115, -0.0140), EA, EB, EC, 0.024, 0.008, 0.0022), M_REEL)
        me = mb.mesh(name, sharp=40); me.transform(seat.matrix_world)
        o = obj(name, me, list(seat.users_collection)); parent_keep(o, seat); return o
    def armbox(seat, s, name, centre=False):
        mb = MB(); B = lambda x, y, z: Vector((s*x, y, z))
        boxes = [(0.012, 0.034)]+([(0.535, 0.024)] if centre else [])
        for (uc_, hw) in boxes:
            if centre or uc_ < 0.1:
                mb.add(box(B(uc_, 0.265, 0.475), (1, 0, 0), (0, 1, 0), (0, 0, 1), hw, 0.205, 0.140), M_SHELL)
                mb.add(box(B(uc_, 0.265, 0.628), (1, 0, 0), (0, 1, 0), (0, 0, 1), hw+0.002, 0.215, 0.014), M_ARM)
                mb.add(box(B(uc_-s*0*0+(-hw-0.0005 if uc_ < 0.1 else 0.0)*1.0, 0.265, 0.470), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.0006, 0.180, 0.100), M_ARM)
        me = mb.mesh(name, sharp=40); me.transform(seat.matrix_world)
        o = obj(name, me, list(seat.users_collection)); parent_keep(o, seat)
        o["detail"] = "Table armrest (box type, tray stowed inside) - TMJ F&E 3.2.1 front row / FCOM E&F seat aft of the LH exit; 70 / 50 mm wide ESTIMATED"
        return o
    L01 = bpy.data.objects['CAB_Seat_L01']; L08_ = bpy.data.objects['CAB_Seat_L08']; R01 = bpy.data.objects['CAB_Seat_R01']
    h1 = harness(L01, [0.28], 1, "CAB_Seat_L01_Harness")
    h2 = harness(R01, [0.28, 0.79], -1, "CAB_Seat_R01_Harness")
    for o_ in (h1, h2): o_["detail"] = "Three-point belt (shoulder harness) - row 1 (the author: 1A, 1B, 1C); reel on the back top at the wall-side shoulder INFERRED"
    a1 = armbox(L01, 1, "CAB_Seat_L01_ArmBox"); a8 = armbox(L08_, 1, "CAB_Seat_L08_ArmBox"); a2 = armbox(R01, -1, "CAB_Seat_R01_ArmBox", centre=True)
    vl.update()
    cab_fixed = OB("CAB_Liner", "CAB_Frames", "CAB_Floor", "CAB_Bin_L", "CAB_Bin_R", "CAB_PartitionFwd", "CAB_PartitionAft", "CAB_FASeatUnit",
                   "CAB_BulkheadEntranceL", "HATCH_TypeIII_L", "HATCH_TypeIII_R", "HATCH_TypeIII_L_Trim", "HATCH_TypeIII_R_Trim", "CAB_Galley",
                   "CAB_LavShell", "CAB_DadoGrille_L", "CAB_ExitSign_L", "FUS_Body")
    kids = OB("CAB_Seat_L01_Harness", "CAB_Seat_R01_Harness", "CAB_Seat_L01_ArmBox", "CAB_Seat_L08_ArmBox", "CAB_Seat_R01_ArmBox")
    checks['seat_clash'] = overlaps(seats+kids, cab_fixed+seats)
    lin = bvh_world(bpy.data.objects['CAB_Liner'])[0]
    def min_clear(o):
        best = (9.0, None)
        for p in bvh_world(o)[1]:
            r = lin.find_nearest(p, 0.2)
            if r[0] is not None and r[3] < best[0]: best = (r[3], p)
        q = o.matrix_world.inverted() @ best[1] if best[1] is not None else None
        return [round(best[0], 4)]+([round(abs(q.x), 3), round(q.y, 3), round(q.z, 3)] if q is not None else [])
    checks['seat_to_lining_min'] = {o.name: min_clear(o) for o in seats}
    fr = bvh_world(bpy.data.objects['CAB_Frames'])[0]
    def frame_hits(o):
        out = []
        for p in bvh_world(o)[1]:
            r = fr.find_nearest(p, 0.01)
            if r[0] is not None and r[3] < 0.004:
                q = o.matrix_world.inverted() @ p; out.append([round(abs(q.x), 3), round(q.y, 3), round(q.z, 3)])
        return out[:6]
    checks['frame_hits'] = {o.name: frame_hits(o) for o in seats if frame_hits(o)}
    L07 = bpy.data.objects['CAB_Seat_L07']; L08 = bpy.data.objects['CAB_Seat_L08']
    V7 = bvh_world(L07)[1]; V8 = bvh_world(L08)[1]
    checks['exit_L'] = dict(L07_back_max_y=round(max(v.y for v in V7 if v.z > FW+0.30), 3), cutout=(11.682, 12.242), lining_clear=(11.708, 12.216),
                            L08_front=round(min(v.y for v in V8), 3),
                            L08_outb_arm_front=round(min(v.y for v in V8 if v.z > FW+0.45 and v.x > 0.95), 3))
    L11 = bpy.data.objects['CAB_Seat_L11']
    checks['L11_to_rear_partition'] = round(CG['AFT_PARTITION']-max(v.y for v in bvh_world(L11)[1]), 3)
    checks['tris'] = {m.name: sum(len(p.vertices)-2 for p in m.polygons) for m in (ME_S, ME_D, ME_8, ME_11, ME_D1)}
    checks['kids_vs_own_seat'] = {k.name: len(bvh_world(k)[0].overlap(bvh_world(k.parent)[0])) for k in kids}

# ======================================================================================== 2. OVERHEAD (bins, LH fairing, PSUs, lights)
SEC = 'overhead'
def text_vf(body, size, extrude=0.0004, align='CENTER'):
    """Blender's built-in font -> (V, F) in the text plane (a right, b up, c out), centred"""
    cu = bpy.data.curves.new("_c4txt", 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new("_c4txt", cu); scn.collection.objects.link(o); vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; bpy.data.meshes.remove(me)
    return V, F
def mapped(VF, fm):
    V, F = VF; return [fm(v.x, v.y, v.z) for v in V], F
if 'overhead' in SECTIONS:
    clear('overhead')
    for n_ in ("CAB_Bin_R", "CAB_Bin_L"):
        o_ = bpy.data.objects.get(n_)
        if o_ is not None and o_.get("tag") != TAG: kill(o_)
    BR = C4['BIN_R']; BLc = C4['BIN_L']; PS = C4['PSU']; LT = C4['LIGHT']
    def zz(P): return [(x, FW+h) for (x, h) in P]
    FACE_R = catmull(zz(BR['face']), 6); BOT_R = catmull(zz(BR['bottom']), 6)[1:]
    FACE_L = catmull(zz(BLc['face']), 6); BOT_L = catmull(zz(BLc['bottom']), 6)[1:]
    def curve_z(C, x):
        """z on a polyline C at |x| (C ordered inboard -> outboard)"""
        for (x0, z0), (x1, z1) in zip(C[:-1], C[1:]):
            if (abs(x0)-abs(x))*(abs(x1)-abs(x)) <= 0 and abs(x1-x0) > 1e-9:
                t = (x-x0)/(x1-x0); return z0+t*(z1-z0)
        return C[-1][1] if abs(x) >= abs(C[-1][0]) else C[0][1]
    NARC = 24
    def outline(y, side, gap=0.004, face=None, bot=None):
        """closed section of an overhead unit: face (top -> lip), bottom (lip -> wall), lining arc (wall -> top)"""
        s = side; face = face or (FACE_R if s < 0 else FACE_L); bot = bot or (BOT_R if s < 0 else BOT_L)
        a_top = phi_of_x(y, face[0][0], gap); xt, zt = liner_pt(y, a_top, gap)
        zw = bot[-1][1]; a_w = phi_of_z(y, zw, s, gap); xw = liner_pt(y, a_w, gap)[0]
        B = [((min(x, xw-0.006) if s > 0 else max(x, xw+0.006)), z) for (x, z) in bot]
        arc = [liner_pt(y, a_w+(a_top-a_w)*k/NARC, gap) for k in range(NARC+1)]
        F = [(face[0][0], zt)]+face[1:]
        return F+B+arc[1:-1], (xw, zw), (xt, zt)
    # ---------------------------------------------------------------- RH bins: fixed structure
    y0, y1 = BR['y0'], BR['y1']; nd = BR['n_doors']; dl = (y1-y0)/nd; joints = [y0+k*dl for k in range(nd+1)]
    def slab_poly(y):
        _, (xw, zw), _ = outline(y, -1)
        Bt = [p for p in BOT_R if p[0] <= -0.205]
        B = [(max(x, xw+0.003), z) for (x, z) in Bt]+[(xw+0.003, zw)]
        T = offset_curve(B, BR['t_floor'], side=-1)          # upward (left of an inboard->outboard path going -X is +Z)
        return ccw(B+T[::-1])
    P0 = slab_poly(9.0)
    if P0 and area2(P0) < 0: P0 = P0[::-1]
    mb = MB()
    mb.add(prism_y(slab_poly(9.0), y0+BR['cap_t'], y1-BR['cap_t']), M_BIN)
    zl = lambda y, x: liner_pt(y, phi_of_x(y, x, 0.004), 0.004)[1]
    rail = [(-0.033, FW+BR['hinge'][1]+0.002), (-0.066, FW+BR['hinge'][1]+0.002), (-0.066, zl(9.0, -0.066)), (-0.033, zl(9.0, -0.033))]
    mb.add(prism_y(ccw(rail), y0+BR['cap_t'], y1-BR['cap_t']), M_BIN)
    for yc, t in ((y0, BR['cap_t']), (y1-BR['cap_t'], BR['cap_t'])):
        O, _, _ = outline(yc+t/2, -1); mb.add(prism_y(ccw(O), yc, yc+t), M_BIN)
    for yj in joints[1:-1]:                                    # dividers behind the door joints (inside the bin)
        O, _, _ = outline(yj, -1, gap=0.006)
        inner = offset_curve(FACE_R, BR['t_door']+0.030, side=-1)
        D = [p for p in inner]+[q for q in O[len(FACE_R):]]
        mb.add(prism_y(ccw(D), yj-0.003, yj+0.003), M_BININ)
    o = nb("CAB_Bin_R", mb, [C_OH], sharp=30)
    o["detail"] = ("RH overhead bins v2 (cabin pass 2): CabinFuse profile smoothed (Catmull-Rom), floor slab = PSU surface, hinge rail at the "
                   "ceiling, end caps, dividers at the %d door joints; doors CAB_BinDoor_R01-%02d hinge at the top and swing up over the "
                   "aisle (Sun-Air photo).  STA %.2f-%.2f ESTIMATED" % (nd, nd, y0, y1))
    for f in o.data.polygons: f.use_smooth = True
    # ---------------------------------------------------------------- RH bin doors (animated, clickable)
    H = Vector((BR['hinge'][0], 0.0, FW+BR['hinge'][1]))
    DOOR_OUT = [p for p in FACE_R]; DOOR_IN = offset_curve(DOOR_OUT, BR['t_door'], side=-1)        # into the bin
    for k in range(nd):
        ya = joints[k]+BR['gap']/2+(BR['cap_t'] if k == 0 else 0.0); yb = joints[k+1]-BR['gap']/2-(BR['cap_t'] if k == nd-1 else 0.0)
        Mh = Matrix(((0, 0, 1, H.x), (1, 0, 0, ya), (0, 1, 0, H.z), (0, 0, 0, 1)))    # local X = +STA (hinge axis), Y = up, Z = +BL
        poly = ccw(DOOR_OUT+DOOR_IN[::-1])
        mb = MB().add(prism_y(poly, ya, yb), M_BIN, True)
        lx, lz = DOOR_OUT[-2]; ym = 0.5*(ya+yb); la, lh = BR['latch']
        mb.add(bx(lx-0.004, lx+0.0005, ym-la/2, ym+la/2, lz-0.002, lz+lh), M_DARK)                     # latch recess (lower edge)
        name = "CAB_BinDoor_R%02d" % (k+1)
        o = nb(name, mb, [C_OH], sharp=30, origin=Mh)
        node(o, anim_clip="bin_r%02d" % (k+1), anim_kind="RX", anim_keys=[0.0, -BR['open_deg']/2, -BR['open_deg']])
        o["detail"] = "RH overhead bin door %d, hinge along the top (local X = STA); clip bin_r%02d 0 = closed -> 100 = open %.0f deg" % (k+1, k+1, BR['open_deg'])
    # ---------------------------------------------------------------- LH fairing (closed hat rack, raised over the LH exit)
    yy = [BLc['y0']]+[round(BLc['y0']+0.25*k, 3) for k in range(1, int((BLc['y1']-BLc['y0'])/0.25)+1) if BLc['y0']+0.25*k < BLc['y1']-0.05]+[BLc['y1']]
    rings = [[(x, y, z) for (x, z) in ccw(outline(y, 1)[0])] for y in yy]
    V, F = close_loft(rings)
    o = nb("CAB_Bin_L", MB().add((V, F), M_BIN, True), [C_OH], sharp=30)
    o["detail"] = ("LH overhead fairing v2 (closed hat rack, no doors - Sun-Air / dbfoto36 photos): CabinFuse face, bottom raised to 1.432 above "
                   "the carpet at the wall so it sits on top of the LH Type III exit (photo: the hatch handle cover touches it); STA %.2f-%.2f" % (BLc['y0'], BLc['y1']))
    # ---------------------------------------------------------------- PSU strips (v0.42a: layout of TMJ F&E Fig. 12 'Passenger Service Unit')
    # per row, fwd -> aft: oxygen drop-out unit door, passenger information lights (narrow lens: NO SMOKING inboard / FASTEN BELT outboard),
    # reading-light panel (RH two lights side by side across the strip, LH one), button column (reading switch per seat + ONE attendant
    # CALL button per unit), fresh-air outlets (one per seat), loudspeaker grille.  TMJ Lights: LH PSUs one reading light, RH two.
    def band_frame(side, y=9.0):
        """PSU plane on the bottom surface: origin at the band's inboard edge, ea lateral (outboard), n down (into the cabin)"""
        b0, b1 = (PS['R_band'][1], PS['R_band'][0]) if side < 0 else PS['L_band']     # inboard, outboard edge
        C = BOT_R if side < 0 else BOT_L
        p0 = Vector((b0, 0, curve_z(C, b0))); p1 = Vector((b1, 0, curve_z(C, b1)))
        ea = (p1-p0).normalized(); n = Vector((0, 1, 0)).cross(ea).normalized()
        if n.z > 0: n = -n
        return p0, ea, n, (p1-p0).length
    def fm_band(side):
        p0, ea, n, L_ = band_frame(side)
        return (lambda a, b, c: p0+ea*a+Vector((0, b, 0))+n*c), L_, ea, n
    def rect(a0, a1, b0, b1, r=0.004): return fillet(ccw([(a0, b0), (a1, b0), (a1, b1), (a0, b1)]), r, 2)
    mbP = MB(); seats_psu = []; rows_psu = []
    for side, fronts, ids in ((-1, G['RH_FRONT'], ["R%02d" % (k+1) for k in range(len(G['RH_FRONT']))]),
                              (1, G['LH_FRONT'], ["L%02d" % (k+1) for k in range(len(G['LH_FRONT']))])):
        fm, LW, ea, n = fm_band(side); sd = 'R' if side < 0 else 'L'
        mbNS = MB(); mbFSB = MB()
        ylo, yhi = (BR['y0']+BR['cap_t']+0.01, BR['y1']-BR['cap_t']-0.01) if side < 0 else (BLc['y0']+0.01, BLc['y1']-0.01)
        mbP.add(pillow(rect(0.0, LW, ylo, yhi, 0.01), 0.0015, 0.0005, fm), M_PSU)                         # PSU channel rail
        ac = LW/2; HW = 0.090 if side < 0 else 0.080                                                       # module half-width (lateral)
        for k, yf in enumerate(fronts):
            yr = min(max(yf+PS['RL_DY'], ylo+0.060), yhi-0.230)
            Z0 = 0.0015
            def P(a0, a1, b0, b1, t, mt, r=0.004, z=Z0, mb=mbP):
                mb.add(pillow(rect(a0, a1, yr+b0, yr+b1, r), t, min(0.0008, t/3), lambda a, b, c: fm(a, b, z+c)), mt)
            if yr-0.215 > ylo:                                                                               # oxygen drop-out unit door
                P(ac-HW+0.004, ac+HW-0.004, -0.215, -0.105, 0.0010, M_GROOVE, 0.006)
                P(ac-HW+0.007, ac+HW-0.007, -0.212, -0.108, 0.0016, M_PSU, 0.005)
            P(ac-0.068, ac+0.068, -0.093, -0.061, 0.0022, M_PSUD, 0.004)                                     # information lights lens
            for (cx, mbx, kind) in ((ac-0.034, mbNS, 'NS'), (ac+0.034, mbFSB, 'FSB')):
                yc = yr-0.077
                for mb_, mt, dz in ((mbP, M_PSU, Z0+0.0024), (mbx, M_LITR if kind == 'NS' else M_LITA, Z0+0.0027)):
                    if kind == 'NS':
                        mb_.add(plate_hole(ellipse((cx, yc), 0.0115, 0.0115, 20), ellipse((cx, yc), 0.0088, 0.0088, 20), 0.0004,
                                           lambda a, b, c, dz=dz: fm(a, b, dz+c), n=20), mt)
                        mb_.add(box(fm(cx, yc, dz+0.0002), ea*0.7071+Vector((0, 0.7071, 0)), ea*-0.7071+Vector((0, 0.7071, 0)), n, 0.0105, 0.0012, 0.0002), mt)
                        mb_.add(box(fm(cx, yc, dz+0.0002), ea, Vector((0, 1, 0)), n, 0.0075, 0.0017, 0.0002), mt)
                    else:
                        mb_.add(plate_hole(rect(cx-0.008, cx+0.008, yc-0.006, yc+0.006, 0.0015), rect(cx-0.0055, cx+0.0055, yc-0.0037, yc+0.0037, 0.001),
                                           0.0004, lambda a, b, c, dz=dz: fm(a, b, dz+c), n=20), mt)
                        for sg in (-1, 1): mb_.add(box(fm(cx+sg*0.0145, yc, dz+0.0002), ea, Vector((0, 1, 0)), n, 0.0055, 0.0022, 0.0002), mt)
            P(ac-HW+0.010, ac+HW-0.010, -0.052, 0.104, 0.0030, M_PSU, 0.008)                                # reading / gasper unit plate
            P(ac-HW+0.016, ac+HW-0.016, -0.047, 0.019, 0.0010, M_PSUD, 0.006, z=Z0+0.0030)                  # recessed reading-light panel
            lens = [ac-0.034, ac+0.034] if side < 0 else [ac]
            zf = Z0+0.0040
            for j, a_ in enumerate(lens):
                sid = ids[k]+(("A" if j == 0 else "W") if side < 0 else "")
                mbP.add(cyl(fm(a_, yr-0.014, zf-0.0005), fm(a_, yr-0.014, zf+0.0020), PS['lens_r']+0.003, 24), M_SFRAME)   # bezel ring
                mbP.add(pillow(ellipse((a_, yr-0.014), PS['lens_r'], PS['lens_r'], 28), 0.0028, 0.0012, lambda a, b, c: fm(a, b, zf+0.0006+c)), M_LENS, True)
                mbP.add(pillow(ellipse((a_, yr+0.075), PS['gasper_r'], PS['gasper_r'], 20), 0.0055, 0.0026, lambda a, b, c: fm(a, b, zf+c)), M_PSU, True)
                mbP.add(cyl(fm(a_, yr+0.075, zf+0.004), fm(a_, yr+0.075, zf+0.0095), 0.0055, 12), M_PSUD)              # air outlet nozzle
                ab = a_ if side < 0 else ac-0.022                                                                           # reading switch
                mbP.add(pillow(ellipse((ab, yr+0.034), 0.0060, 0.0060, 14), 0.0025, 0.0008, lambda a, b, c: fm(a, b, zf+c)), M_PSUD)
                rl = MB().add(pillow(ellipse((a_, yr-0.014), PS['lens_r']-0.002, PS['lens_r']-0.002, 28), 0.0004, 0.0, lambda a, b, c: fm(a, b, zf+0.0035+c)), M_LITW)
                o = nb("CAB_PSU_RdgLit_"+sid, rl, [C_OH]); node(o)
                if side < 0: ca0, ca1 = (a_-0.022, a_+0.022)
                else: ca0, ca1 = (ac-0.036, ac+0.012)
                ck = MB().add(pillow(rect(ca0, ca1, yr-0.042, yr+0.044, 0.002), 0.010, 0.0, lambda a, b, c: fm(a, b, zf-0.001+c)), M_CLICK)
                o = nb("CAB_PSU_RdgClick_"+sid, ck, [C_OH]); node(o)
                seats_psu.append(sid)
            # one attendant CALL button per unit (Fig. 12: square, between the reading switches) + its lamp + click spot
            acl = ac if side < 0 else ac+0.022
            mbP.add(pillow(rect(acl-0.0075, acl+0.0075, yr+0.0265, yr+0.0415, 0.0015), 0.0030, 0.0008, lambda a, b, c: fm(a, b, zf+c)), M_PSUD)
            cl = MB().add(pillow(rect(acl-0.0055, acl+0.0055, yr+0.0285, yr+0.0395, 0.001), 0.0004, 0.0, lambda a, b, c: fm(a, b, zf+0.0031+c)), M_LITB)
            o = nb("CAB_PSU_CallLit_"+ids[k], cl, [C_OH]); node(o)
            ck = MB().add(pillow(rect(acl-0.011 if side < 0 else ac+0.013, acl+0.011, yr+0.024, yr+0.046, 0.002), 0.010, 0.0, lambda a, b, c: fm(a, b, zf-0.001+c)), M_CLICK)
            o = nb("CAB_PSU_CallClick_"+ids[k], ck, [C_OH]); node(o)
            rows_psu.append(ids[k])
            # loudspeaker grille
            P(ac-HW+0.012, ac+HW-0.012, 0.112, 0.222, 0.0020, M_PSU, 0.006)
            for j in range(9):
                yj = yr+0.120+j*0.011
                mbP.add(box(fm(ac, yj+0.003, Z0+0.0022), ea, Vector((0, 1, 0)), n, HW-0.024, 0.0020, 0.0002), M_PSUD)
        o = nb("CAB_PSU_LitNS_"+sd, mbNS, [C_OH]); node(o); o["detail"] = "NO SMOKING symbols lit, %s PSUs (sign && PSU power %s)" % (sd, sd)
        o = nb("CAB_PSU_LitFSB_"+sd, mbFSB, [C_OH]); node(o); o["detail"] = "FASTEN SEAT BELT symbols lit, %s PSUs" % sd
    o = nb("CAB_PSU", mbP, [C_OH], sharp=40)
    o["detail"] = ("Passenger service units v2 (TMJ F&E Fig. 12 photo; TMJ Lights 8 / 10 / 11): per row fwd -> aft: oxygen drop-out door, "
                   "information lights lens (NO SMOKING / FASTEN SEAT BELT), reading light(s) (RH 2, LH 1) in a recessed panel, reading "
                   "switch per seat + one attendant CALL button, fresh-air outlet per seat, loudspeaker grille; sizes from the photo ESTIMATED")
    checks['psu_seats'] = seats_psu; checks['psu_rows'] = rows_psu
    # ---------------------------------------------------------------- light strips: wall wash + coves + ceiling downlights (unlit lens + lit twin)
    # v0.42a (TMJ Lights 6 / 7): three fluorescent strips - the CENTERLINE strip in the RH PSU channel's centreline edge (+ the LH
    # fairing's top edge, Sun-Air photo) = CABIN CENT, the LH and RH SIDEWALL strips = CABIN LH/RH; five dome lights (boarding lights 4LJ-8LJ
    # with integrated emergency lights) on the ceiling at the cabin omni-light stations.  Lit nodes per circuit.
    mbL = MB(); mbLitS = {-1: MB(), 1: MB()}; mbLitC = MB(); mbLitDA = MB(); mbLitDB = MB()
    for side in (-1, 1):
        mbLit = mbLitS[side]
        ya_, yb_ = (BR['y0']+0.02, BR['y1']-0.02) if side < 0 else (BLc['y0']+0.02, BLc['y1']-0.02)
        C = BOT_R if side < 0 else BOT_L
        xw = liner_x(9.0, C[-1][1], side, 0.004); w_ = LT['wash_w']
        xa = xw-side*0.004; xb = xw-side*(0.004+w_)
        pa = Vector((xa, 0, curve_z(C, xa) if abs(xa) < abs(C[-1][0]) else C[-1][1])); pb = Vector((xb, 0, curve_z(C, xb)))
        ea = (pb-pa).normalized(); n = Vector((0, 1, 0)).cross(ea).normalized()
        if n.z > 0: n = -n
        f0 = lambda a, b, c, pa=pa, ea=ea, n=n: pa+ea*a+Vector((0, b, 0))+n*c
        L_ = (pb-pa).length
        mbL.add(pillow(ccw([(0, ya_), (L_, ya_), (L_, yb_), (0, yb_)]), 0.004, 0.0015, f0), M_LENSD)
        mbLit.add(pillow(ccw([(0.002, ya_), (L_-0.002, ya_), (L_-0.002, yb_), (0.002, yb_)]), 0.0003, 0.0, lambda a, b, c: f0(a, b, 0.0042+c)), M_LITC)
        # cove: on the inboard face just under the ceiling
        if side < 0:
            xf = -0.033; z1 = FW+BR['hinge'][1]+0.032; z0 = z1-LT['cove_h']; nx = Vector((1, 0, 0))
        else:
            xf = BLc['face'][0][0]; z1 = zl(9.0, xf)-0.008; z0 = z1-LT['cove_h']; nx = Vector((-1, 0, 0))
        fc = lambda a, b, c, xf=xf, z0=z0, nx=nx: Vector((xf, b, z0+a))+nx*c
        mbL.add(pillow(ccw([(0, ya_), (z1-z0, ya_), (z1-z0, yb_), (0, yb_)]), 0.003, 0.001, fc), M_LENSD)
        mbLitC.add(pillow(ccw([(0.002, ya_), (z1-z0-0.002, ya_), (z1-z0-0.002, yb_), (0.002, yb_)]), 0.0003, 0.0, lambda a, b, c, fc=fc: fc(a, b, 0.0032+c)), M_LITC)
    DL = dict(LT['down'], w=0.150, l=0.070)
    for kd, yd in enumerate((6.0, 8.0, 10.0, 12.0, 14.0)):                    # dome lights 4LJ .. 8LJ (TIMER lights 4LJ, 6LJ, 8LJ)
        mbLit = mbLitDB if kd in (0, 2, 4) else mbLitDA
        a0_ = phi_of_x(yd, DL['bl']); x0_, z0_ = liner_pt(yd, a0_, 0.0)
        nn = Vector((-x0_, 0, section(yd)[0]-z0_)).normalized()
        cfr, ey_, ez_, nrm = plane_frame((x0_, yd, z0_), nn, (1, 0, 0))
        fdl = lambda a, b, c, cfr=cfr, ey_=ey_, ez_=ez_, nrm=nrm: cfr+ez_*a+ey_*b+nrm*c
        P = fillet(ccw([(-DL['w']/2, -DL['l']/2), (DL['w']/2, -DL['l']/2), (DL['w']/2, DL['l']/2), (-DL['w']/2, DL['l']/2)]), 0.006, 2)
        mbL.add(pillow(P, 0.004, 0.0015, lambda a, b, c: fdl(a, b, 0.0005+c)), M_LENSD)
        mbLit.add(pillow(offset_in(P, 0.004), 0.0003, 0.0, lambda a, b, c: fdl(a, b, 0.0047+c)), M_LITC)
    o = nb("CAB_CabinLights", mbL, [C_OH], sharp=40); o["detail"] = "Cabin light lenses (TMJ Lights 6 / 7): sidewall strips under both overheads' outboard edges, centreline strip along the RH bins' top edge (+ LH fairing top), five dome lights"
    for nm_, mb_, det in (("CAB_LitCabinLH", mbLitS[1], "LH sidewall strip lit (L:DO328_LTS_CAB_LH)"), ("CAB_LitCabinRH", mbLitS[-1], "RH sidewall strip lit (L:DO328_LTS_CAB_RH)"),
                          ("CAB_LitCabinCent", mbLitC, "centreline strip lit (L:DO328_LTS_CAB_CENT)"), ("CAB_LitDomeA", mbLitDA, "dome lights 5LJ / 7LJ lit (L:DO328_LTS_DOME_A)"),
                          ("CAB_LitDomeB", mbLitDB, "dome lights 4LJ / 6LJ / 8LJ lit (L:DO328_LTS_DOME_B, also on the boarding TIMER)")):
        o = nb(nm_, mb_, [C_OH]); node(o); o["detail"] = det
    # ---------------------------------------------------------------- EXIT signs under the LH fairing (fwd '<EXIT', aft 'EXIT>') + over the cockpit doorway
    mbE = MB(); mbEL = MB()
    def exit_sign(c, ey_, ez_, nrm, arrow, w=0.220, h=0.056, d=0.026):
        f = lambda a, b, c_: c+ey_*a+ez_*b+nrm*c_
        P = fillet(ccw([(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]), 0.018, 4)
        mbE.add(pillow(P, d, 0.006, lambda a, b, c_: f(a, b, c_)), M_SIGNF, True)
        tv = text_vf("EXIT", 0.040, 0.0003)
        dx = 0.022 if arrow == '<' else (-0.022 if arrow == '>' else 0.0)
        for mbx, mt, z_ in ((mbE, M_SRED, 0.0004), (mbEL, M_LITR, 0.0010)):
            mbx.add(mapped(tv, lambda a, b, c_, z_=z_: f(a+dx, b-0.001, d+z_+c_)), mt)
            if arrow in '<>':
                sg = -1 if arrow == '<' else 1; xa = sg*0.078
                tri = [(xa+sg*0.020, 0.0), (xa, 0.014), (xa, -0.014)]
                mbx.add(pillow(ccw(tri), 0.0006, 0.0, lambda a, b, c_, z_=z_: f(a, b, d+z_+c_)), mt)
    for ys, arrow in C4['EXIT_SIGNS']:
        zf = FW+1.565; xf = curve_z([(p[1], p[0]) for p in FACE_L[::-1]], zf) if False else None
        # face point at height zf on the LH fairing face (search the polyline)
        xf = None
        for (xa_, za_), (xb_, zb_) in zip(FACE_L[:-1], FACE_L[1:]):
            if (za_-zf)*(zb_-zf) <= 0 and abs(zb_-za_) > 1e-9: xf = xa_+(zf-za_)/(zb_-za_)*(xb_-xa_); break
        c = Vector((xf-0.0005, ys, zf)); nrm = Vector((-1, 0, 0))
        exit_sign(c, Vector((0, -1, 0)), Vector((0, 0, 1)), nrm, arrow)
    yd = CG['FWD_PARTITION']+0.06; zc_ = liner_pt(yd, phi_of_x(yd, -0.025))[1]
    c = Vector((-0.025, yd, zc_-0.085)); exit_sign(c, Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), '')   # faces aft (text right = -X)
    for xr_ in (-0.105, 0.055): mbE.add(bx(xr_-0.003, xr_+0.003, yd+0.010, yd+0.016, zc_-0.060, zc_+0.005), M_SFRAME)       # hanger rods
    o = nb("CAB_ExitSigns", mbE, [C_OH], sharp=40); o["detail"] = "EXIT signs: two on the LH fairing face at the LH exit ('<EXIT' fwd, 'EXIT>' aft - Sun-Air / dbfoto36), one hanging over the cockpit doorway (Sun-Air)"
    o = nb("CAB_LitExit", mbEL, [C_OH]); node(o); o["detail"] = "EXIT legends lit with the emergency lights (L:DO328_LTS_EMG)"
    vl.update()
    # ---------------------------------------------------------------- checks: doors closed / open vs lining, fairing vs hatch, PSU vs seats
    doors = [bpy.data.objects["CAB_BinDoor_R%02d" % (k+1)] for k in range(nd)]
    fixed = OB("CAB_Liner", "CAB_Frames", "CAB_Bin_L", "CAB_PartitionFwd", "CAB_Galley", "HATCH_TypeIII_L", "HATCH_TypeIII_L_Trim", "HATCH_TypeIII_R_Trim",
               "CAB_FASeatUnit", "CAB_FASeatPanel", "CAB_BulkheadEntranceL")
    checks['bin_doors_closed'] = overlaps(doors, fixed+[bpy.data.objects['CAB_Bin_R']]+doors)
    sw = {}
    for f in (35, 70, 100):
        th = -BR['open_deg']*f/100.0
        for d in doors: d.matrix_world = d.matrix_world @ Matrix.Rotation(math.radians(th), 4, 'X')
        vl.update(); r = overlaps(doors, fixed)
        if r: sw[f] = r
        for d in doors: d.matrix_world = d.matrix_world @ Matrix.Rotation(math.radians(-th), 4, 'X')
    vl.update(); checks['bin_doors_swing'] = sw
    # open door lip height above the carpet (head clearance)
    checks['fairing_vs_exit_L'] = overlaps(OB("CAB_Bin_L"), OB("HATCH_TypeIII_L", "HATCH_TypeIII_L_Trim", "CAB_ExitPlacard_L"))
    checks['overhead_vs_seats'] = overlaps(OB("CAB_Bin_R", "CAB_Bin_L", "CAB_PSU", "CAB_ExitSigns"), [o for o in C_SEAT.objects])
    checks['fairing_bottom_wall_WL'] = round(min(v.z for v in bvh_world(bpy.data.objects['CAB_Bin_L'])[1] if 11.6 < v.y < 12.3), 4)

# ======================================================================================== 3. SIDEWALL (bay panels, bezels, shades, placards, ceiling)
SEC = 'sidewall'
def surf_x(y, z, s, inset):
    """x of the surface 'inset' (m) inside the outer skin at height z, side s (section radial law)"""
    a, b = math.radians(2.0), math.radians(178.0)
    for _ in range(50):
        m = 0.5*(a+b)
        if skin_pt(y, s*m, inset)[1] > z: a = m
        else: b = m
    return skin_pt(y, s*0.5*(a+b), inset)[0]
def rrect_yz(cy, cz, w, h, r, n=6):
    P = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccy = cy+sx*(w/2-r); ccz = cz+sz*(h/2-r)
        for k in range(n+1):
            a = math.radians(a0+90*k/n); P.append((ccy+r*math.cos(a), ccz+r*math.sin(a)))
    return P
if 'sidewall' in SECTIONS:
    clear('sidewall')
    SD = C4['SIDE']; BZ = C4['BEZEL']; SH = C4['SHADE']; PL_ = C4['PLACARD']; CE = C4['CEIL']
    WINS = {'L': CG['WIN_L'], 'R': CG['WIN_R']}
    # ---------------------------------------------------------------- raised border shell with recessed bays
    cut_V = []; cut_F = []
    def add_cut(VF):
        o_ = len(cut_V); cut_V.extend(VF[0]); cut_F.extend([tuple(i+o_ for i in f) for f in VF[1]])
    shells = []
    for sd in ('L', 'R'):
        s = 1 if sd == 'L' else -1; ya, yb = SD['y_'+sd]; h_hi = SD['h_hi_'+sd]
        ys = [ya]+[round(ya+0.1*k, 3) for k in range(1, int((yb-ya)/0.1)+1) if ya+0.1*k < yb-0.02]+[yb]
        NZ = 40; rings = []
        for y in ys:
            p0 = phi_of_z(y, FW+SD['h_lo'], s, SD['gap']); p1 = phi_of_z(y, FW+h_hi, s, SD['gap'])
            outer = [liner_pt(y, p0+(p1-p0)*k/NZ, SD['gap']) for k in range(NZ+1)]
            p0i = phi_of_z(y, FW+SD['h_lo'], s, SD['gap']+SD['t']); p1i = phi_of_z(y, FW+h_hi, s, SD['gap']+SD['t'])
            inner = [liner_pt(y, p0i+(p1i-p0i)*k/NZ, SD['gap']+SD['t']) for k in range(NZ+1)]
            rings.append([(x, y, z) for (x, z) in outer+inner[::-1]])
        V, F = close_loft(rings)
        sh = nb("CAB_SidewallPanels_"+sd, MB().add((V, F), M_PANEL, True), [C_SW], sharp=30); shells.append(sh)
        # bays: windows closer than merge_below share one bay
        W = sorted(WINS[sd]); groups = [[W[0]]]
        for w in W[1:]:
            if w-groups[-1][-1] < SD['merge_below']: groups[-1].append(w)
            else: groups.append([w])
        x0, x1 = (0.6, 1.4) if s > 0 else (-1.4, -0.6)
        bays = []
        for gp in groups:
            ya_ = gp[0]-SD['bay_w']/2; yb_ = gp[-1]+SD['bay_w']/2
            bays.append((ya_, yb_))
            P = rrect_yz(0.5*(ya_+yb_), FW+0.5*(SD['bay_h'][0]+SD['bay_h'][1]), yb_-ya_, SD['bay_h'][1]-SD['bay_h'][0], SD['bay_r'])
            add_cut(close_loft([[(x0, y_, z_) for (y_, z_) in P], [(x1, y_, z_) for (y_, z_) in P]]))
        for (a_, b_), (c_, d_) in zip(bays[:-1], bays[1:]):                     # panel joints midway between bays
            ym = 0.5*(b_+c_); jw = SD['joint_w']/2
            add_cut(close_loft([[(x0, ym-jw, FW+0.25), (x0, ym+jw, FW+0.25), (x0, ym+jw, FW+1.5), (x0, ym-jw, FW+1.5)],
                                [(x1, ym-jw, FW+0.25), (x1, ym+jw, FW+0.25), (x1, ym+jw, FW+1.5), (x1, ym-jw, FW+1.5)]]))
        for (sd_, y0_, y1_, z0_) in SD['cuts']:
            if sd_ == sd:
                add_cut(close_loft([[(x0, y0_, z0_), (x0, y1_, z0_), (x0, y1_, FW+1.6), (x0, y0_, FW+1.6)],
                                    [(x1, y0_, z0_), (x1, y1_, z0_), (x1, y1_, FW+1.6), (x1, y0_, FW+1.6)]]))
        checks.setdefault('bays', {})[sd] = [[round(a_, 3), round(b_, 3)] for (a_, b_) in bays]
    if cut_V:
        c = cutter("CUT_C4_Bays", (cut_V, cut_F))
        for sh in shells:
            c2 = c.copy(); c2.data = c.data.copy(); C_CUT.objects.link(c2)
            apply_bools(sh, [c2])
        kill(c)
    for sh in shells:
        sh["detail"] = ("Sidewall panels (Sun-Air 'Sitzabstand', dbfoto36): raised border band (6 mm) from the dado line to the overhead with a "
                        "recessed bay (0.58 x 0.88, r 0.08) around each window - two close windows share one bay - and joints at the frames "
                        "between bays.  Sizes ESTIMATED")
    # ---------------------------------------------------------------- window bezels (rim + deep reveal to the glass)
    mbB = MB(); NP = 48
    rim_o = BZ['rim']; lin_h = BZ['liner']; skn = BZ['skin']
    shade_info = []
    for sd in ('L', 'R'):
        s = 1 if sd == 'L' else -1
        for i, yw in enumerate(WINS[sd]):
            zw = CG['WIN_WL']; c2 = (yw, zw)
            R_o = polar(rrect_yz(yw, zw, rim_o[0], rim_o[1], rim_o[2]), c2, NP)
            R_o2 = polar(rrect_yz(yw, zw, rim_o[0]-0.024, rim_o[1]-0.024, rim_o[2]-0.012), c2, NP)
            R_i2 = polar(rrect_yz(yw, zw, lin_h[0]+0.014, lin_h[1]+0.014, lin_h[2]+0.007), c2, NP)
            R_h = polar(rrect_yz(yw, zw, lin_h[0], lin_h[1], lin_h[2]), c2, NP)
            def at_gap(P, gap): return [(liner_x(y_, z_, s, gap), y_, z_) for (y_, z_) in P]
            rings = [at_gap(R_o, SD['gap']+0.0005), at_gap(R_o2, BZ['rim_proud']), at_gap(R_i2, BZ['rim_proud']), at_gap(R_h, 0.002),
                     at_gap(R_h, -0.009)]
            for t in (0.5, 1.0):
                w_ = lin_h[0]+(skn[0]-lin_h[0])*t; h_ = lin_h[1]+(skn[1]-lin_h[1])*t; r_ = lin_h[2]+(skn[2]-lin_h[2])*t
                Q = polar(rrect_yz(yw, zw, w_, h_, r_), c2, NP)
                xin = [liner_x(y_, z_, s, -0.009) for (y_, z_) in Q]; xsk = [surf_x(yw, z_, s, BZ['skin_inset']+0.001) for (y_, z_) in Q]
                rings.append([(a+(b-a)*t, y_, z_) for a, b, (y_, z_) in zip(xin, xsk, Q)])
            mbB.add(loop_tube(rings, False, False), M_BEZEL, True)
            # ---- shade: cylindrical patch about the fuselage axis at SH['inset'] inside the skin, rotates down to close
            zc, rf = section(yw)
            li_o = CG['liner_inset'](zw)-0.009                                                # inset of the lining's outer face
            tS = min(max((li_o-SH['inset'])/(li_o-BZ['skin_inset']), 0.0), 1.0)
            wS = lin_h[0]+(skn[0]-lin_h[0])*tS+2*SH['margin']; hS = lin_h[1]+(skn[1]-lin_h[1])*tS
            def phi_z(z_):
                a, b = math.radians(2.0), math.radians(178.0)
                for _ in range(50):
                    m = 0.5*(a+b)
                    if skin_pt(yw, s*m, SH['inset'])[1] > z_: a = m
                    else: b = m
                return s*0.5*(a+b)
            ph_bot = phi_z(zw-hS/2-SH['margin']); ph_top = phi_z(zw+hS/2+0.030)            # closed: bottom overlap, top hidden
            ph_open_bot = phi_z(zw+hS/2-SH['show'])
            dlt = abs(ph_bot-ph_open_bot)                                                     # closing rotation (rad)
            sgn = 1 if s > 0 else -1
            NPh = 14; mbS = MB()
            def shp(phi, y_, d):
                x_, z_ = skin_pt(yw, phi, SH['inset']+d); return Vector((x_, y_, z_))
            rot = Matrix.Rotation(-sgn*dlt, 4, 'Y')                                          # build closed, rotate to the open rest pose
            Cc = Vector((0.0, yw, zc))
            def R_(p): return Cc+(rot @ (p-Cc))
            rings = []
            for k in range(NPh+1):
                ph = ph_bot+(ph_top-ph_bot)*k/NPh
                rings.append([R_(shp(ph, yw-wS/2, 0.0)), R_(shp(ph, yw+wS/2, 0.0)), R_(shp(ph, yw+wS/2, SH['t'])), R_(shp(ph, yw-wS/2, SH['t']))])
            mbS.add(loop_tube(rings), M_SHADE)
            # bottom rail + grip tab (faces the cabin)
            gw, gd, gh = SH['grip']
            pb = shp(ph_bot, yw, SH['t']); pin = shp(ph_bot, yw, SH['t']+gd)
            nrm = (pin-pb).normalized(); up = (shp(ph_bot+math.radians(1.0)*(-sgn), yw, SH['t'])-pb).normalized()
            mbS.add(box(R_(pb+nrm*0.003+up*0.006), Vector((0, 1, 0)), (rot.to_3x3() @ up), (rot.to_3x3() @ nrm), wS/2-0.004, 0.006, 0.003), M_SHADE)
            mbS.add(box(R_(pb+nrm*(gd/2+0.002)+up*0.004), Vector((0, 1, 0)), (rot.to_3x3() @ up), (rot.to_3x3() @ nrm), gw/2, gh/2, gd/2), M_DARK)
            Ms = Matrix(((0, 0, 1, 0.0), (1, 0, 0, yw), (0, 1, 0, zc), (0, 0, 0, 1)))       # local X = +STA through the fuselage axis
            name = "CAB_Shade_%s%02d" % (sd, i+1)
            o = nb(name, mbS, [C_SW], sharp=30, origin=Ms)
            node(o, anim_clip="shade_%s%02d" % (sd.lower(), i+1), anim_kind="RX", anim_keys=[0.0, sgn*math.degrees(dlt)/2, sgn*math.degrees(dlt)])
            o["detail"] = ("Window shade (cylindrical, %.0f mm inside the skin, rotates about the fuselage axis): clip shade_%s%02d 0 = up "
                           "(open, grip showing at the top of the reveal) -> 100 = closed; travel %.1f deg" % (SH['inset']*1000, sd.lower(), i+1, math.degrees(dlt)))
            shade_info.append([name, round(math.degrees(dlt), 2)])
    o = nb("CAB_WinBezels", mbB, [C_SW], sharp=40)
    o["detail"] = ("Window bezels (photos): white rim on the lining around each reveal (0.37 x 0.52) and a deep reveal from the lining hole "
                   "(0.29 x 0.44) to the window cut-out at the skin (0.25 x 0.40) - replaces the dark gap between lining and glass")
    checks['shades'] = shade_info
    # ---------------------------------------------------------------- row placards ('n A' LH / 'n DF' RH, Sun-Air style) under the light strip
    mbR = MB()
    for sd, fronts, letters in (('L', G['LH_FRONT'], 'A'), ('R', G['RH_FRONT'], 'BC')):            # v0.42a: the author's lettering (1A, 1B / 1C)
        s = 1 if sd == 'L' else -1; hc = (SD['h_hi_'+sd]-0.050)
        for k, yf in enumerate(fronts):
            yr = yf+C4['PSU']['RL_DY']; zr = FW+hc
            ph = phi_of_z(yr, zr, s, SD['gap']+SD['t']); x_, z_ = liner_pt(yr, ph, SD['gap']+SD['t'])
            nn = Vector((-x_, 0, section(yr)[0]-z_)).normalized()
            cfr, ey_, ez_, nrm = plane_frame((x_, yr, z_), nn)
            ey_ = Vector((0, -1, 0)) if s > 0 else Vector((0, 1, 0))
            f = lambda a, b, c, cfr=cfr, ey_=ey_, ez_=ez_, nrm=nrm: cfr+ey_*a+ez_*b+nrm*c
            P = fillet(ccw([(-PL_['w']/2, -PL_['h']/2), (PL_['w']/2, -PL_['h']/2), (PL_['w']/2, PL_['h']/2), (-PL_['w']/2, PL_['h']/2)]), 0.006, 3)
            mbR.add(pillow(P, PL_['t'], 0.001, f), M_PLAC)
            tv = text_vf("%d  %s" % (k+1, letters), 0.016, 0.0002)
            mbR.add(mapped(tv, lambda a, b, c, f=f: f(a, b-0.0005, PL_['t']+0.0003+c)), M_PSUD)
    o = nb("CAB_RowPlacards", mbR, [C_SW], sharp=40)
    o["detail"] = "Row placards at the top of the sidewall under the light strip (Sun-Air '8 DF', dbfoto36 '2 A'); numbering LH 1A.. (seat 1A = L01, the author), RH 1DF.. - INFERRED"
    # ---------------------------------------------------------------- ceiling: transverse joints + speaker grilles
    mbC = MB(); yj = 5.30
    while yj < 15.25:
        pa = phi_of_x(yj, -0.030); pb = phi_of_x(yj, 0.555)
        arc = [liner_pt(yj, pa+(pb-pa)*k/16, -0.0004) for k in range(17)]
        arc2 = [liner_pt(yj, pa+(pb-pa)*k/16, 0.0006) for k in range(17)]
        w2 = CE['joint_w']/2
        V = [(x, yj-w2, z) for (x, z) in arc]+[(x, yj+w2, z) for (x, z) in arc]+[(x, yj+w2, z) for (x, z) in arc2]+[(x, yj-w2, z) for (x, z) in arc2]
        n_ = 17; F = []
        for k in range(n_-1):
            for (a, b) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                F.append((a*n_+k, a*n_+k+1, b*n_+k+1, b*n_+k))
        mbC.add((V, F), M_GROOVE)
        yj += CE['joint_every']
    yg = 6.20
    while yg < 15.0:
        x_, z_ = liner_pt(yg, phi_of_x(yg, 0.10), 0.0); nn = Vector((-x_, 0, section(yg)[0]-z_)).normalized()
        cfr, ey_, ez_, nrm = plane_frame((x_, yg, z_), nn, (1, 0, 0))
        f = lambda a, b, c, cfr=cfr, ey_=ey_, ez_=ez_, nrm=nrm: cfr+ez_*a+ey_*b+nrm*c
        gw_, gl_ = CE['grille']
        mbC.add(pillow(fillet(ccw([(-gw_/2, -gl_/2), (gw_/2, -gl_/2), (gw_/2, gl_/2), (-gw_/2, gl_/2)]), 0.006, 2), 0.003, 0.001, lambda a, b, c: f(a, b, 0.0005+c)), M_PSU)
        for j in range(7):
            mbC.add(box(f(0.0, -gl_/2+0.010+j*0.0067, 0.0036), ez_, ey_, nrm, gw_/2-0.012, 0.0018, 0.0002), M_PSUD)
        yg += CE['grille_every']
    o = nb("CAB_CeilingDetail", mbC, [C_SW], sharp=40); o["detail"] = "Ceiling panel joints every 0.6 m and speaker grilles (dbfoto36, Sun-Air) - ESTIMATED"
    vl.update()
    # ---------------------------------------------------------------- checks
    shades = [o for o in C_SW.objects if o.name.startswith("CAB_Shade_")]
    fixed = OB("CAB_Liner", "CAB_Frames", "FUS_Body", "GLASS_Cabin", "CAB_Bin_R", "CAB_Bin_L")
    checks['shade_open'] = overlaps(shades, fixed)
    for o in shades: o.matrix_world = o.matrix_world @ Matrix.Rotation(math.radians(o['anim_keys'][2]), 4, 'X')
    vl.update(); checks['shade_closed'] = overlaps(shades, fixed+OB("CAB_SidewallPanels_L", "CAB_SidewallPanels_R"))
    for o in shades: o.matrix_world = o.matrix_world @ Matrix.Rotation(math.radians(-o['anim_keys'][2]), 4, 'X')
    vl.update()
    seats_all = [o for o in C_SEAT.objects]
    checks['sidewall_vs_seats'] = overlaps(OB("CAB_SidewallPanels_L", "CAB_SidewallPanels_R", "CAB_WinBezels", "CAB_RowPlacards"), seats_all)
    checks['sidewall_vs_fixed'] = overlaps(OB("CAB_SidewallPanels_L", "CAB_SidewallPanels_R", "CAB_WinBezels"),
                                           OB("CAB_Bin_R", "CAB_Bin_L", "HATCH_TypeIII_L_Trim", "HATCH_TypeIII_R_Trim", "HATCH_TypeIII_L", "HATCH_TypeIII_R",
                                              "CAB_BulkheadEntranceL", "CAB_Galley", "CAB_PartitionFwdTrim", "CAB_PartitionAft", "CAB_Frames"))

# ======================================================================================== 4. LAVATORY (interior from five photos)
SEC = 'lav'
if 'lav' in SECTIONS:
    clear('lav')
    for n_ in ("CAB_LavInterior", "CAB_LavVanity", "CAB_LavDoorA", "CAB_LavDoorB"):
        o_ = bpy.data.objects.get(n_)
        if o_ is not None: kill(o_)
    for a_ in [a for a in bpy.data.actions if a.name.startswith("door_lav_")]: bpy.data.actions.remove(a_)
    LV = G['LAV']; y0l, y1l = LV['y0'], LV['y1']; WT = LV['wall_t']; xl = LV['bl_in']; GI = LV['gap']+WT
    yi0, yi1 = y0l+WT, y1l-WT; xi = xl-WT                                   # inner faces: forward / aft wall, inboard wall
    M_LAV = mat("M_LavWhite", (0.88, 0.87, 0.84, 1), 0.0, 0.4); M_LAVG = mat("M_LavGrey", (0.70, 0.70, 0.70, 1), 0.2, 0.4)
    M_LAVF = mat("M_LavFloor", (0.05, 0.06, 0.09, 1), 0.0, 0.8); M_MIR = mat("M_Mirror", (0.85, 0.88, 0.90, 1), 1.0, 0.03)
    M_RED = mat("M_HandleRed", (0.75, 0.06, 0.05, 1), 0.0, 0.4); M_ORG = mat("M_CallOrange", (0.85, 0.35, 0.05, 1), 0.0, 0.4)
    def wx(y, h, extra=0.0): return liner_x(y, FW+h, -1, GI+extra)        # outboard (curved) inner wall x at height h
    mb = MB()
    # ---- floor mat (dark, photos)
    Pfl = [(xi, yi0), (wx(yi0, 0.01, 0.002), yi0), (wx(yi1, 0.01, 0.002), yi1), (xi, yi1)]
    mb.add(pillow(ccw([(y, x) for (x, y) in Pfl]), 0.006, 0.0, lambda a, b, c: Vector((b, a, FW+0.001+c))), M_LAVF)
    # ---- toilet: shroud with its back to the outboard wall, facing inboard (photos), rounded inboard corners
    TY0, TY1, TXF = 14.615, 15.075, -0.600
    rings = []
    for h in (0.002, 0.20, 0.375, 0.398):
        xb = wx(0.5*(TY0+TY1), h, 0.004); ins = 0.0 if h < 0.39 else 0.012
        P = fillet(ccw([(xb, TY0+ins), (TXF+ins-0.02*(h < 0.1), TY0+ins), (TXF+ins-0.02*(h < 0.1), TY1-ins), (xb, TY1-ins)]), [0.0, 0.10, 0.10, 0.0], 6)
        rings.append([(x, y, FW+h) for (x, y) in resample(P, 40)])
    mb.add(close_loft(rings), M_LAV, True)
    zt_ = FW+0.398; SEc = (-0.790, 0.5*(TY0+TY1)); sa, sb = 0.190, 0.168
    ring_o = ellipse(SEc, sa, sb, 40); ring_i = ellipse(SEc, sa-0.060, sb-0.055, 40)
    mb.add(plate_hole(ring_o, ring_i, 0.020, lambda a, b, c: Vector((a, b, zt_+c)), n=40), M_LAV)                          # seat ring
    mb.add(pillow(ellipse(SEc, sa+0.004, sb+0.004, 40), 0.016, 0.006, lambda a, b, c: Vector((a, b, zt_+0.021+c))), M_LAV, True)   # lid (closed)
    mb.add(bx(SEc[0]-sa-0.040, SEc[0]-sa+0.004, SEc[1]-0.085, SEc[1]+0.085, zt_, zt_+0.045), M_LAVG)                     # hinge block
    # ---- PUSH TO FLUSH placard + red triangle button on the outboard wall above the toilet back (Sun-Air 27)
    def wall_frame(y, h, extra=0.001):
        x_ = wx(y, h, extra); x2 = wx(y, h+0.01, extra); t_ = Vector((x2-x_, 0, 0.01)).normalized(); n_ = Vector((t_.z, 0, -t_.x))
        if n_.x < 0: n_ = -n_                                                  # into the lav (+X)
        return Vector((x_, y, FW+h)), n_, t_
    cw, nw, tw = wall_frame(14.700, 0.640)
    f = lambda a, b, c: cw+Vector((0, a, 0))+tw*b+nw*c
    mb.add(pillow(fillet(ccw([(-0.040, -0.014), (0.040, -0.014), (0.040, 0.014), (-0.040, 0.014)]), 0.006, 2), 0.002, 0.0005, f), M_PLAC)
    mb.add(pillow(ccw([(-0.016, -0.030), (0.016, -0.030), (0.0, -0.055)]), 0.004, 0.001, f), M_RED)
    # ---- waste cabinet behind the toilet (outboard, aft) with the access panel + latch (n429fj), up to the counter
    HC = 0.860; YW0 = 15.115
    Pw = []
    for h in (0.002, 0.30, 0.60, HC):
        Pw.append((wx(YW0, h, 0.003), FW+h))
    Pcab = ccw([(-0.626, FW+0.002)]+Pw+[(-0.626, FW+HC)])
    mb.add(prism_y(Pcab, YW0, yi1-0.002), M_LAV)
    cpan = fillet(ccw([(-0.645, FW+0.080), (wx(YW0, 0.08, 0.04), FW+0.080), (wx(YW0, 0.80, 0.04), FW+0.800), (-0.645, FW+0.800)]), 0.010, 2)
    mb.add(pillow([(x, z) for (x, z) in cpan], 0.002, 0.0006, lambda a, b, c: Vector((a, YW0-c, b))), M_LAVG)            # access panel line
    mb.add(bx(-0.700, -0.660, YW0-0.010, YW0-0.002, FW+0.500, FW+0.530), M_STEEL)                                         # latch
    # ---- angled waste panel on top of it, rising outboard from the counter (photos): WASTE push flap + no-cigarette plaque
    pA = Vector((-0.626, 0, FW+HC)); pB = Vector((wx(15.25, 1.10, 0.004), 0, FW+1.100))
    ea = (pB-pA).normalized(); en = Vector((0, 1, 0)).cross(ea).normalized()
    if en.z < 0: en = -en
    fa = lambda a, b, c: pA+ea*a+Vector((0, b, 0))+en*c
    La = (pB-pA).length
    mb.add(prism_y([(pA.x, pA.z), (pB.x, pB.z), (pB.x-0.002, FW+HC)], YW0+0.03, yi1-0.002), M_LAVG)                       # wedge
    mb.add(pillow(fillet(ccw([(0.040, YW0+0.07), (0.150, YW0+0.07), (0.150, YW0+0.18), (0.040, YW0+0.18)]), 0.010, 2), 0.003, 0.001,
                  lambda a, b, c: fa(a, b, 0.001+c)), M_LAV)                                                                # WASTE flap
    mb.add(pillow(fillet(ccw([(0.170, YW0+0.07), (min(La-0.02, 0.24), YW0+0.07), (min(La-0.02, 0.24), YW0+0.18), (0.170, YW0+0.18)]), 0.006, 2), 0.001, 0.0003,
                  lambda a, b, c: fa(a, b, 0.001+c)), M_PLAC)                                                               # plaque
    # ---- vanity: counter + apron with the front bulging round a big flat-bottomed oval basin (photos 28 / 2551734359)
    VY = 15.165; BC = (-0.330, 15.215); BA, BB = 0.175, 0.095
    front = [(xi, VY+0.005), (-0.130, VY-0.010), (-0.250, VY-0.060), (-0.330, VY-0.072), (-0.420, VY-0.060), (-0.540, VY-0.012), (-0.626, VY)]
    front = catmull(front, 5)
    Pc = ccw(front+[(-0.626, yi1-0.002), (xi, yi1-0.002)])
    van = MB().add(pillow([(x, y) for (x, y) in Pc], 0.20, 0.012, lambda a, b, c: Vector((a, b, FW+HC-0.20+c))), M_LAV, True)
    vo = van.build("CAB_LavVanity", [C_LAV], sharp=30); vo["sec"] = SEC
    sph = bmesh.new(); bmesh.ops.create_uvsphere(sph, u_segments=40, v_segments=20, radius=1.0)
    for v in sph.verts:
        zz_ = v.co.z; zz_ = max(zz_, -0.62)                                           # flat bottom
        v.co = Vector((BC[0]+v.co.x*BA, BC[1]+v.co.y*BB, FW+HC+0.004+zz_*0.150))
    mtmp = bpy.data.meshes.new("cut_basin4"); sph.to_mesh(mtmp); sph.free()
    c_b = bpy.data.objects.new("cut_basin4", mtmp); C_CUT.objects.link(c_b); c_b.hide_render = True
    apply_bools(vo, [c_b])
    vo["detail"] = "Lavatory vanity (photos): moulded counter, front bulging round a big flat-bottomed oval basin; counter 0.86 above the floor - ESTIMATED"
    # cabinet below the apron: straight front, toilet-paper recess (outboard) + cabinet door with latch (inboard), toe kick
    mb.add(bx(-0.626, xi, VY+0.020, yi1-0.002, FW+0.060, FW+HC-0.200), M_LAV)
    mb.add(bx(-0.600, -0.470, VY+0.012, VY+0.020, FW+0.500, FW+0.640), M_LAVG)                                            # TP recess rim
    mb.add(cyl((-0.585, VY-0.028, FW+0.555), (-0.485, VY-0.028, FW+0.555), 0.046, 20), M_PLAC)                         # roll (under the apron)
    mb.add(cyl((-0.592, VY-0.028, FW+0.555), (-0.478, VY-0.028, FW+0.555), 0.006, 8), M_STEEL)                          # spindle
    mb.add(bx(-0.420, -0.070, VY+0.016, VY+0.020, FW+0.090, FW+0.630), M_LAVG)                                            # cabinet door
    mb.add(bx(-0.120, -0.090, VY+0.008, VY+0.016, FW+0.540, FW+0.580), M_STEEL)
    mb.add(bx(-0.626, xi, VY+0.040, yi1-0.002, FW+0.000, FW+0.060), M_LAVF)                                               # toe kick
    # tap (single lever, blue / red dot) + soap pump behind the basin
    yt_ = yi1-0.032-0.017                                                    # tap on the counter in front of the backsplash
    mb.add(cyl((BC[0], yt_, FW+HC), (BC[0], yt_, FW+HC+0.075), 0.016, 16), M_STEEL)
    mb.add(tube([(BC[0], yt_, FW+HC+0.065), (BC[0], yt_-0.050, FW+HC+0.080), (BC[0], yt_-0.090, FW+HC+0.060)], 0.008, 10), M_STEEL)
    mb.add(box((BC[0]+0.030, yt_+0.005, FW+HC+0.085), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.030, 0.008, 0.006), M_STEEL)   # lever
    mb.add(cyl((BC[0]-0.150, yt_, FW+HC), (BC[0]-0.150, yt_, FW+HC+0.060), 0.014, 14), M_STEEL)                         # soap pump
    mb.add(tube([(BC[0]-0.150, yt_, FW+HC+0.055), (BC[0]-0.150, yt_-0.040, FW+HC+0.060)], 0.006, 8), M_STEEL)
    # ---- mirror in a moulded surround on the aft wall, outboard-lower corner chamfered like the waste panel, sloping sill
    MZ0, MZ1 = 0.930, 1.560
    Pm = fillet(ccw([(-0.070, FW+MZ0), (-0.470, FW+MZ0), (-0.600, FW+MZ0+0.13), (-0.600, FW+MZ1), (-0.070, FW+MZ1)]), 0.010, 2)
    Psr = fillet(ccw([(xi-0.004, FW+HC), (-0.626, FW+HC), (-0.640, FW+HC+0.03), (-0.640, FW+MZ1+0.05), (xi-0.004, FW+MZ1+0.05)]), 0.010, 2)
    mb.add(pillow([(x, z) for (x, z) in Psr], 0.030, 0.008, lambda a, b, c: Vector((a, yi1-0.002-c, b))), M_LAV)       # surround
    mb.add(pillow([(x, z) for (x, z) in Pm], 0.002, 0.0, lambda a, b, c: Vector((a, yi1-0.0335-c, b))), M_MIR)        # mirror
    mb.add(prism_y([(-0.070, FW+MZ0-0.002), (-0.600, FW+MZ0-0.002), (-0.600, FW+MZ0+0.008), (-0.070, FW+MZ0+0.008)], yi1-0.075, yi1-0.032), M_LAV)  # sill
    # ---- outboard upper wall: tall cabinet door with an arched outboard edge + shelf above it (2551734359 / n429fj)
    for (yc_, hc_) in ((14.845, 1.230),):
        cwf, nwf, twf = wall_frame(yc_, hc_, 0.003)
        fd = lambda a, b, c, cwf=cwf, nwf=nwf, twf=twf: cwf+Vector((0, a, 0))+twf*b+nwf*c
        Pd = fillet(ccw([(-0.140, -0.230), (0.140, -0.230), (0.140, 0.230), (-0.140, 0.230)]), [0.03, 0.03, 0.14, 0.14], 6)
        mb.add(pillow(Pd, 0.012, 0.003, fd), M_LAV)
        mb.add(box(fd(0.0, -0.170, 0.016), Vector((0, 1, 0)), twf, nwf, 0.022, 0.008, 0.004), M_STEEL)
    cws, nws, tws = wall_frame(14.840, 1.560, 0.002)
    mb.add(box(Vector((cws.x+0.052, cws.y, cws.z)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)), 0.220, 0.008, 0.050), M_LAV)   # shelf (level)
    # ---- inboard wall: tissue dispenser + attendant-call unit (Sun-Air 28: right of the mirror)
    mb.add(bx(xi-0.050, xi-0.0005, 15.120, 15.300, FW+1.080, FW+1.330), M_LAV)
    mb.add(bx(xi-0.051, xi-0.049, 15.150, 15.270, FW+1.150, FW+1.300), M_PSUD)                                          # tissue slot face
    mb.add(bx(xi-0.022, xi-0.0005, 15.185, 15.255, FW+0.960, FW+1.030), M_LAVG)                                          # call unit plate
    mb.add(bx(xi-0.030, xi-0.022, 15.205, 15.235, FW+0.980, FW+1.010), M_ORG)                                            # orange call button
    lc = MB().add(bx(xi-0.0315, xi-0.0302, 15.208, 15.232, FW+0.983, FW+1.007), M_LITA)
    o = nb("CAB_Lav_CallLit", lc, [C_LAV]); node(o); o["detail"] = "lavatory attendant-call button lit (L:DO328_LAV_CALL)"
    ck = MB().add(bx(xi-0.040, xi-0.001, 15.190, 15.250, FW+0.965, FW+1.025), M_CLICK)
    o = nb("CAB_Lav_CallClick", ck, [C_LAV]); node(o)
    # v0.42a RETURN TO SEAT information light (TMJ 33 11.1 5WJ, 'located in the toilet') above the tissue dispenser - position INFERRED
    mb.add(bx(xi-0.010, xi-0.0005, 15.140, 15.280, FW+1.370, FW+1.430), M_PSUD)                                         # dark sign face
    tv_ = text_vf("RETURN TO SEAT", 0.0105, 0.0001)
    mb.add(mapped(tv_, lambda u, v, w: Vector((xi-0.0102-w, 15.210-u, FW+1.400+v))), M_PLAC)                            # printed legend
    lr_ = MB().add(mapped(tv_, lambda u, v, w: Vector((xi-0.0107-w, 15.210-u, FW+1.400+v))), M_LITA)                    # lit twin
    o = nb("CAB_Lav_RTS", lr_, [C_LAV]); node(o); o["detail"] = "RETURN TO SEAT lit with the seat-belt sign (L:DO328_LTS_RTS)"
    # ---- ceiling: smoke detector + light lenses (above the mirror, over the toilet) - lit with cabin power
    xs_, zs_ = liner_pt(14.80, phi_of_x(14.80, -0.35, GI), GI)
    mb.add(cyl((xs_, 14.80, zs_-0.002), (xs_, 14.80, zs_-0.028), 0.040, 24), M_LAV)
    mb.add(cyl((xs_, 14.80, zs_-0.028), (xs_, 14.80, zs_-0.032), 0.020, 16), M_PSUD)
    mbL_ = MB(); mbLL = MB()
    lens1 = (-0.560, -0.090, yi1-0.040, yi1-0.004, FW+MZ1+0.055, FW+MZ1+0.095)
    mbL_.add(bx(*lens1), M_LENSD); mbLL.add(bx(lens1[0]+0.004, lens1[1]-0.004, lens1[2]-0.0005, lens1[2], lens1[4]+0.004, lens1[5]-0.004), M_LITC)
    cwl, nwl, twl = wall_frame(14.840, 1.620, 0.002)
    mbL_.add(box(cwl+nwl*0.012, Vector((0, 1, 0)), twl, nwl, 0.180, 0.022, 0.012), M_LENSD)
    mbLL.add(box(cwl+nwl*0.0245, Vector((0, 1, 0)), twl, nwl, 0.172, 0.016, 0.0004), M_LITC)
    o = nb("CAB_LavLights", mbL_, [C_LAV], sharp=40)
    # v0.42a (TMJ Lights 9.3 / 7): the light above the washbasin (17LJ) comes on when the door is LOCKED (microswitch 16LJ, NON ESS 1);
    # the toilet light 13LJ is part of the boarding system (BOARDING ON).  Split into two lit twins.
    mbLM = MB(); mbLM.add(bx(lens1[0]+0.004, lens1[1]-0.004, lens1[2]-0.0005, lens1[2], lens1[4]+0.004, lens1[5]-0.004), M_LITC)
    mbLL = MB(); mbLL.add(box(cwl+nwl*0.0245, Vector((0, 1, 0)), twl, nwl, 0.172, 0.016, 0.0004), M_LITC)
    for n_ in ("CAB_LitLav", "CAB_LitLavMirror"):
        o_ = bpy.data.objects.get(n_)
        if o_ is not None: kill(o_)
    o = nb("CAB_LitLavMirror", mbLM, [C_LAV]); node(o); o["detail"] = "toilet light 17LJ above the washbasin: door locked (L:DO328_LTS_LAV_MIRROR)"
    o = nb("CAB_LitLav", mbLL, [C_LAV]); node(o); o["detail"] = "toilet light 13LJ (boarding system, BOARDING ON) (L:DO328_LTS_LAV)"
    # ---- vestibule face (forward face, outboard of the door): NO SMOKING IN LAVATORY placard + ashtray (n429fj)
    mb.add(bx(-0.760, -0.620, y0l-0.002, y0l, FW+1.120, FW+1.180), M_PLAC)
    mb.add(bx(-0.740, -0.640, y0l-0.030, y0l, FW+0.930, FW+1.040), M_STEEL)
    mb.add(bx(-0.735, -0.645, y0l-0.032, y0l-0.030, FW+1.000, FW+1.034), M_DARK)
    # ---- vent slider + grille + placard low on the inboard (aisle) wall, outside (E&F p19; v1)
    VN = LV['vent']
    mb.add(bx(xl, xl+0.004, VN['y'][0], VN['y'][1], FW+VN['z'][0], FW+VN['z'][1]), M_LAVG)
    for k in range(5):
        zz = FW+VN['z'][0]+0.016+k*0.022
        mb.add(bx(xl+0.004, xl+0.008, VN['y'][0]+0.01, VN['y'][1]-0.06, zz, zz+0.008), M_DARK)
    mb.add(bx(xl+0.004, xl+0.012, VN['y'][1]-0.05, VN['y'][1]-0.02, FW+VN['z'][0]+0.03, FW+VN['z'][1]-0.03), M_STEEL)
    mb.add(bx(xl, xl+0.002, VN['y'][0]+0.02, VN['y'][1]-0.02, FW+VN['z'][1]+0.02, FW+VN['z'][1]+0.06), M_PLAC)
    o = nb("CAB_LavInterior", mb, [C_LAV], sharp=40)
    o["detail"] = ("Lavatory interior v2 (photos n429fj, 2551734359, Sun-Air 27 / 28, images): toilet against the outboard wall facing inboard, "
                   "PUSH TO FLUSH, waste cabinet with access panel behind it, angled WASTE panel, vanity with oval basin, tap, soap, mirror "
                   "surround, TP recess, cabinet, tall wall cabinet + shelf, tissue / attendant-call unit, smoke detector, lights, dark floor, "
                   "NO SMOKING IN LAVATORY + ashtray outside.  Sizes ESTIMATED")
    # ---- bi-fold door, now stacking on the INBOARD jamb (photos: nothing folds against the toilet side)
    DR = LV['door']; t_ = DR['t']; ym = y0l+WT/2
    xpa = DR['x_in']-t_/2-0.003; wl = (xpa-(DR['x_out']+0.003))/2
    zl0, zl1 = DR['sill']+0.003, DR['h']-0.004
    def leaf(ya, yb, x1, extra=None):
        m = MB(); Pd = fillet(ccw([(-wl, zl0), (x1, zl0), (x1, zl1), (-wl, zl1)]), 0.006, 2)
        m.add(pillow(Pd, yb-ya, 0.003, lambda a, b, c: Vector((a, ya+c, b))), M_LAV)
        if extra: extra(m)
        return m
    def A_extra(m): m.add(cyl((0.0, 0.0, zl0+0.02), (0.0, 0.0, zl1-0.02), 0.005, 10), M_STEEL)
    def B_extra(m):
        for zz in (zl0+0.25, (zl0+zl1)/2, zl1-0.25):
            m.add(cyl((0.0, 0.0, zz-0.04), (0.0, 0.0, zz+0.04), 0.0045, 10), M_STEEL)
        m.add(bx(-wl+0.025, -wl+0.075, -0.006, 0.0, 1.02, 1.07), M_STEEL)                                   # OCCUPIED / VACANT
        m.add(bx(-wl+0.030, -wl+0.070, -0.007, -0.006, 1.035, 1.055), M_RED)
        m.add(bx(-wl+0.030, -wl+0.070, -0.004, 0.0, 0.86, 0.98), M_DARK)                                     # grip recess
    MA = Matrix.Translation((xpa, ym, FW)); MBm = Matrix.Translation((xpa-wl, ym-t_/2, FW))
    la = leaf(-t_/2, t_/2, 0.0, A_extra).build("CAB_LavDoorA", [C_LAV], sharp=40); la["sec"] = SEC
    lb = leaf(0.0, t_, -0.001, B_extra).build("CAB_LavDoorB", [C_LAV], sharp=40); lb["sec"] = SEC
    la.matrix_world = MA; lb.matrix_world = MBm; parent_keep(lb, la)
    for o_ in (la, lb): o_.rotation_mode = 'XYZ'
    TH = math.radians(DR['open_deg'])
    def rpz(f): t = min(max(f/100.0, 0.0), 1.0); return t*t*(3-2*t)
    for f in range(0, 101, 5):
        th = TH*rpz(f); la.rotation_euler = (0, 0, -th); lb.rotation_euler = (0, 0, 2*th)
        la.keyframe_insert('rotation_euler', frame=f); lb.keyframe_insert('rotation_euler', frame=f)
    la.rotation_euler = (0, 0, 0); lb.rotation_euler = (0, 0, 0)
    for o_ in (la, lb):
        o_.animation_data.action.name = "door_lav_"+o_.name; o_["anim"] = "door_lav"; o_["anim_seconds"] = 1.5
    # ---- v0.42a door lock (E&F 'Lavatory Door': slide lock, the lock switches the light on, vacant / occupied indicating light;
    # unlockable from outside through a slot).  Slide on the inside face of leaf B near its free edge (node, LZ toward the free edge),
    # OCCUPIED lit twin on the outside indicator, click spot inside.  All children of leaf B (ride with the fold).
    scn.frame_set(0); vl.update()
    for n_ in ("CAB_Lav_LockSlide", "CAB_Lav_LockClick", "CAB_Lav_OccLit", "CAB_Lav_LockPlate"):
        o_ = bpy.data.objects.get(n_)
        if o_ is not None: kill(o_)
    Wb = lb.matrix_world.copy()
    mp = MB().add(bx(-wl+0.020, -wl+0.090, t_, t_+0.003, 1.020, 1.072), M_STEEL)
    mp.add(bx(-wl+0.004, -wl+0.016, t_, t_+0.010, 1.036, 1.056), M_STEEL)                                    # keeper on the free edge
    def on_leaf(name, m):                                                    # m in leaf-B local coordinates
        o_ = nb(name, m, [C_LAV]); o_.matrix_world = Wb; parent_keep(o_, lb); return o_
    o = on_leaf("CAB_Lav_LockPlate", mp)
    ks = Wb @ Vector((-wl+0.066, t_+0.003, 1.046))
    Mz = Matrix(((0, 0, -1, ks.x), (0, 1, 0, ks.y), (1, 0, 0, ks.z), (0, 0, 0, 1)))                        # local Z = -X (toward the free edge)
    ms = MB()
    ms.add(box(Mz @ Vector((0, 0.0025, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, 1, 0)), 0.006, 0.014, 0.0025), M_STEEL)   # bolt body
    ms.add(box(Mz @ Vector((0, 0.008, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, 1, 0)), 0.0045, 0.004, 0.003), M_RED)      # thumb tab
    o = nb("CAB_Lav_LockSlide", ms, [C_LAV], sharp=40, origin=Mz); parent_keep(o, lb)
    node(o, anim_clip="lav_lock", anim_kind="LZ", anim_keys=[0.0, 0.0075, 0.015])
    o["detail"] = "lavatory door slide lock (L:DO328_LAV_LOCK 0 vacant / 1 locked) - slides 15 mm toward the free edge; size ESTIMATED"
    mo = MB().add(bx(-wl+0.031, -wl+0.069, -0.0075, -0.0070, 1.036, 1.054), M_LITR)
    o = on_leaf("CAB_Lav_OccLit", mo); node(o)
    o["detail"] = "OCCUPIED indicating light on the door (locked)"
    mc = MB().add(bx(-wl+0.020, -wl+0.100, t_, t_+0.030, 1.005, 1.085), M_CLICK)
    o = on_leaf("CAB_Lav_LockClick", mc); node(o)
    la["anim_note"] = ("door_lav 0-100 (v2): bi-fold door stacking on the INBOARD jamb - leaf A 0 -> -%d deg about its jamb pivot, leaf B "
                       "(child, hinged on A's vestibule face) +2x so its free edge stays on the door line; folds into the lavatory" % DR['open_deg'])
    vl.update()
    # ---- checks: door swing vs the interior, interior vs shell / galley / seats
    parts = OB("CAB_LavInterior", "CAB_LavVanity", "CAB_LavShell", "CAB_LavLights")
    sw = {}
    for f in (0, 25, 50, 75, 100):
        scn.frame_set(f); vl.update(); r = overlaps([la, lb]+OB("CAB_Lav_LockSlide", "CAB_Lav_LockPlate"), parts); r.update(overlaps([la], [lb]))
        r.update(overlaps(OB("CAB_Lav_LockSlide", "CAB_Lav_LockPlate"), [la]))
        r = {k: v for k, v in r.items() if not (k.startswith("CAB_LavDoorA|CAB_LavDoorB") or k.startswith("CAB_LavDoorB|CAB_LavDoorA"))} if f == 0 else r
        if r: sw[f] = r
    scn.frame_set(0); vl.update()
    checks['lav_door_swing'] = sw
    checks['lav_interior_vs'] = overlaps(OB("CAB_LavInterior", "CAB_LavVanity", "CAB_LavLights"), OB("CAB_LavShell", "CAB_Galley", "CAB_Seat_L11", "CAB_PartitionAft", "CAB_Liner"))

# ======================================================================================== 5. FLIGHT ATTENDANT PANEL 19VE + attendant unit info panel
# v0.42a (the author: 'the flight attendant panel is detailed in TMJ lights and also some good info in furnishings and equipment'): TMJ Lights
# p. 33-6 (overview, panel 19VE drawing), 6-12 (cabin, boarding, reading, toilet, call, information lights), stairway / emergency lights;
# TMJ F&E 3.2.3.4 Fig. 13 (photo of the toggle-switch panel = the TMJ Lights drawing): 'located on the forward partition on the LH side
# near the passenger / crew door' (TMJ Fig. 9 shows the rectangle outboard of the FA seat at headrest height).  Photo scale 0.18 mm / px
# (indicator caps ~21 mm) -> plate 0.166 x 0.232 - ESTIMATED.  Passenger information panel at the FA station (FCOM Lights: NO SMOKING /
# FASTEN SEAT BELT symbols, TOILET OCCUPIED, attendant EXIT light) on the seat's top housing - position INFERRED from TMJ Fig. 9.
SEC = 'fa'
FA_SW = {  # id: (photo x, y px, positions, default position, legends)
    'CAB_LHRH': (220, 285, 2, 0), 'CAB_CENT': (360, 285, 2, 0), 'BOARDING': (800, 302, 3, 1), 'CAB_DIM': (230, 545, 3, 0),
    'READ_LH': (510, 548, 2, 0), 'READ_RH': (646, 548, 2, 0), 'READ_TEST': (785, 560, 2, 1), 'EMG': (240, 760, 2, 1), 'STAIR': (775, 752, 3, 2)}
FA_LT = {'ON': (507, 718, 104, 46), 'NOTARM': (507, 778, 104, 46), 'CALL_L': (221, 945, 50, 88), 'CALL_R': (279, 945, 50, 88),
         'TOILET': (382, 945, 108, 88), 'CAPT': (508, 945, 108, 88), 'WATER': (640, 945, 108, 88), 'WASTE': (768, 945, 108, 88)}
FA_TXT = [("LIGHTS", 515, 95, 0.0105), ("CABIN", 300, 160, 0.0075), ("LH/RH", 228, 205, 0.0068), ("CENT", 368, 205, 0.0068),
          ("ON", 296, 240, 0.0055), ("OFF", 300, 340, 0.0055), ("ON", 436, 240, 0.0055), ("OFF", 440, 340, 0.0055),
          ("BOARDING", 795, 210, 0.0068), ("ON", 856, 250, 0.0055), ("OFF", 880, 300, 0.0055), ("TIMER", 872, 350, 0.0055),
          ("READING", 650, 420, 0.0068), ("LH", 510, 466, 0.0068), ("RH", 648, 466, 0.0068), ("TEST", 786, 470, 0.0068),
          ("ON", 572, 505, 0.0055), ("OFF", 575, 598, 0.0055), ("ON", 708, 505, 0.0055), ("OFF", 712, 598, 0.0055),
          ("ON", 845, 508, 0.0055), ("OFF", 848, 600, 0.0055), ("CAB DIM", 235, 460, 0.0068), ("100 %", 332, 500, 0.0055),
          ("50 %", 336, 546, 0.0055), ("10 %", 324, 592, 0.0055), ("EMG", 245, 665, 0.0068), ("ON", 300, 705, 0.0055), ("ARM", 312, 795, 0.0055),
          ("STAIR", 776, 676, 0.0068), ("ON", 835, 712, 0.0055), ("OFF", 858, 757, 0.0055), ("AUTO", 846, 800, 0.0055),
          ("CALL", 362, 866, 0.0068), ("SIGNS", 706, 871, 0.0068), ("CABIN", 252, 1040, 0.0068), ("CABIN", 700, 1048, 0.0068),
          ("LAMP", 258, 1256, 0.0062), ("TEST", 258, 1286, 0.0062), ("COLD", 617, 1268, 0.0055), ("HOT", 777, 1268, 0.0055),
          ("TEMP ADJUST", 700, 1302, 0.0068)]
FA_CAP_TXT = {'ON': ["ON"], 'NOTARM': ["NOT", "ARM"], 'CALL_L': ["L", "H"], 'CALL_R': ["R", "H"], 'TOILET': ["TOILET"], 'CAPT': ["CAPT"],
              'WATER': ["WATER", "LEVEL", "LOW"], 'WASTE': ["WASTE", "TANK", "FULL"]}
if 'fa' in SECTIONS:
    clear('fa')
    for n_ in ("CAB_FA_Panel", "CAB_FA_CabinLtSel", "CAB_FA_CabinLtClick"):           # v0.42 INFERRED selector - superseded
        o_ = bpy.data.objects.get(n_)
        if o_ is not None: kill(o_)
    M_FAP = mat("M_FAPanelPlate", (0.80, 0.79, 0.74, 1), 0.0, 0.5); M_FAT = mat("M_FAPanelText", (0.12, 0.12, 0.13, 1), 0.0, 0.6)
    M_FAR = mat("M_FAPanelRing", (0.88, 0.88, 0.85, 1), 0.0, 0.5); M_CAP = mat("M_FACapGrey", (0.72, 0.72, 0.70, 1), 0.0, 0.3)
    M_BLUE = mat("M_FAArcBlue", (0.25, 0.55, 0.85, 1), 0.0, 0.5); M_REDA = mat("M_FAArcRed", (0.75, 0.10, 0.08, 1), 0.0, 0.5)
    dg = bpy.context.evaluated_depsgraph_get()
    K = 0.00018; PX0, PY0 = 515, 690
    BLc_, HC_ = 0.752, 1.228                                                       # panel centre BL / height above the carpet
    hits = []
    for (da, db) in ((0, 0), (-0.08, -0.11), (0.08, -0.11), (-0.08, 0.11), (0.08, 0.11)):
        h_ = scn.ray_cast(dg, Vector((BLc_-da, 5.06, FW+HC_+db)), Vector((0, -1, 0)), distance=0.3)   # v0.42a fix: from the recess between
                                                                                                       # the partition and the door frame
        if h_[0]: hits.append((h_[1].y, h_[4].name))
    yf = max(h for h, _ in hits)+0.0005 if hits else CG['FWD_PARTITION']+0.0005
    checks['fa_panel_face'] = [round(yf, 4), sorted({n for _, n in hits})]
    XL, YL, ZL = Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    O = Vector((BLc_, yf, FW+HC_))
    def pa(px, py): return ((px-PX0)*K, (PY0-py)*K)
    def F(a, b, c): return O+XL*a+YL*b+ZL*c
    T = 0.003
    mb = MB()
    mb.add(pillow(fillet(ccw([(-0.0828, -0.1166), (0.0828, -0.1166), (0.0828, 0.1161), (-0.0828, 0.1161)]), 0.006, 3), T, 0.0012, F), M_FAP)
    for (fx, fy) in ((105, 140), (920, 140), (105, 1240), (920, 1240)):                              # Dzus fasteners
        a, b = pa(fx, fy); mb.add(pillow(ellipse((a, b), 0.004, 0.004, 16), 0.0012, 0.0005, lambda u, v, w: F(u, v, T+w)), M_STEEL, True)
        mb.add(box(F(a, b, T+0.0013), XL, YL, ZL, 0.0028, 0.0004, 0.0002), M_FAT)
    for (txt, x, y, sz) in FA_TXT:
        a, b = pa(x, y); tv = text_vf(txt, sz, 0.00015)
        mb.add(mapped(tv, lambda u, v, w, a=a, b=b: F(a+u, b+v, T+0.0002+w)), M_FAT)
    for (x0, x1, y_) in ((180, 228, 160), (372, 420, 160), (455, 560, 420), (740, 845, 420), (270, 312, 866), (412, 560, 866), (580, 640, 871), (770, 830, 871)):
        a0, b_ = pa(x0, y_); a1, _ = pa(x1, y_)
        mb.add(box(F((a0+a1)/2, b_, T+0.0002), XL, YL, ZL, abs(a1-a0)/2, 0.00035, 0.0002), M_FAT)            # legend rules
    for (x, y) in [(v[0], v[1]) for v in FA_SW.values()]:                                            # mounting rings round the toggles
        a, b = pa(x, y); mb.add(pillow(ellipse((a, b), 0.0095, 0.0095, 28), 0.0006, 0.0002, lambda u, v, w: F(u, v, T+w)), M_FAR)
    for (x0, x1, y0, y1, m_) in ((520, 600, 215, 390, M_LENS), (625, 680, 225, 385, M_LENSD)):           # the two vertical lenses (photo)
        a0, b0 = pa(x0, y1); a1, b1 = pa(x1, y0)
        mb.add(pillow(fillet(ccw([(a0, b0), (a1, b0), (a1, b1), (a0, b1)]), 0.002, 2), 0.0025, 0.0008, lambda u, v, w: F(u, v, T+w)), m_)
    # indicator ON / NOT ARM bezel and the CALL / SIGNS strip bezel, caps + legends (lit twins below the legend, above the cap)
    for (x0, x1, y0, y1) in ((430, 585, 680, 825), (178, 842, 885, 1003)):
        a0, b0 = pa(x0, y1); a1, b1 = pa(x1, y0)
        mb.add(pillow(fillet(ccw([(a0, b0), (a1, b0), (a1, b1), (a0, b1)]), 0.002, 2), 0.0040, 0.0010, lambda u, v, w: F(u, v, T+w)), M_PSUD)
    lit = {}
    for key, (x, y, w, h) in FA_LT.items():
        a, b = pa(x, y); hw = w*K/2; hh = h*K/2
        mb.add(pillow(fillet(ccw([(a-hw, b-hh), (a+hw, b-hh), (a+hw, b+hh), (a-hw, b+hh)]), 0.0008, 2), 0.0016, 0.0004, lambda u, v, w_: F(u, v, T+0.0040+w_)), M_CAP)
        lines = FA_CAP_TXT[key]; sz = 0.0034 if len(lines) > 2 else 0.0040
        for j, ln in enumerate(lines):
            tv = text_vf(ln, sz, 0.0001); bj = b+((len(lines)-1)/2-j)*sz*1.15
            mb.add(mapped(tv, lambda u, v, w_, a=a, bj=bj: F(a+u, bj+v, T+0.0061+w_)), M_FAT)
        lm = MB().add(pillow(fillet(ccw([(a-hw+0.0008, b-hh+0.0008), (a+hw-0.0008, b-hh+0.0008), (a+hw-0.0008, b+hh-0.0008), (a-hw+0.0008, b+hh-0.0008)]), 0.0006, 2),
                             0.0002, 0.0, lambda u, v, w_: F(u, v, T+0.0057+w_)), M_LITA if key == 'NOTARM' else M_LITW)
        o = nb("CAB_FA_LT_"+key, lm, [C_INT]); node(o); lit[key] = o.name
    # LAMP TEST push button (bezel ring + cap) - momentary
    a, b = pa(255, 1170)
    mb.add(cyl(F(a, b, T), F(a, b, T+0.0030), 0.0105, 24), M_PSUD)
    mb.add(cyl(F(a, b, T+0.0030), F(a, b, T+0.0055), 0.0062, 20), M_ARM)
    ck = MB().add(box(F(a, b, T+0.004), XL, YL, ZL, 0.012, 0.012, 0.006), M_CLICK)
    o = nb("CAB_FA_LampTestClick", ck, [C_INT]); node(o)
    # TEMP ADJUST: blue -> red arc and the knob (node, RZ)
    ac_, bc_ = pa(700, 1180)
    for k in range(24):
        t0 = math.radians(-135+270*k/24); t1 = math.radians(-135+270*(k+1)/24)
        Q = [(ac_+0.0215*math.sin(t), bc_+0.0215*math.cos(t)) for t in (t0, t1)]+[(ac_+0.0172*math.sin(t), bc_+0.0172*math.cos(t)) for t in (t1, t0)]
        mb.add(pillow(ccw(Q), 0.0004, 0.0, lambda u, v, w: F(u, v, T+w)), M_BLUE if k < 12 else M_REDA)
    Mk = Matrix(((XL.x, YL.x, ZL.x, F(ac_, bc_, T).x), (XL.y, YL.y, ZL.y, F(ac_, bc_, T).y), (XL.z, YL.z, ZL.z, F(ac_, bc_, T).z), (0, 0, 0, 1)))
    mk = MB()
    mk.add(cyl(Mk @ Vector((0, 0, 0)), Mk @ Vector((0, 0, 0.004)), 0.0135, 28), M_ARM)                    # skirt
    mk.add(cyl(Mk @ Vector((0, 0, 0.004)), Mk @ Vector((0, 0, 0.016)), 0.0100, 24), M_ARM)                 # grip
    mk.add(box(Mk @ Vector((0, 0.0085, 0.0162)), XL, YL, ZL, 0.0006, 0.0055, 0.0003), M_PLAC)              # white pointer line
    mk.add(box(Mk @ Vector((0, 0.0125, 0.0042)), XL, YL, ZL, 0.0008, 0.0015, 0.0003), M_PLAC)
    o = nb("CAB_FA_TempKnob", mk, [C_INT], sharp=40, origin=Mk)
    node(o, anim_clip="fa_temp", anim_kind="RZ", anim_keys=[135.0, 0.0, -135.0])
    ck = MB().add(box(F(ac_, bc_, T+0.008), XL, YL, ZL, 0.016, 0.016, 0.009), M_CLICK)
    o = nb("CAB_FA_TempClick", ck, [C_INT]); node(o)
    # toggle switches: nut + bat (nodes, RX about the panel's horizontal axis; bat modelled straight out = centre)
    for sid, (x, y, npos, dflt) in FA_SW.items():
        a, b = pa(x, y)
        Ms = Matrix(((XL.x, YL.x, ZL.x, F(a, b, T).x), (XL.y, YL.y, ZL.y, F(a, b, T).y), (XL.z, YL.z, ZL.z, F(a, b, T).z), (0, 0, 0, 1)))
        mb.add(cyl(Ms @ Vector((0, 0, 0.0006)), Ms @ Vector((0, 0, 0.0035)), 0.0062, 6), M_STEEL)          # hex nut
        mb.add(cyl(Ms @ Vector((0, 0, 0.0035)), Ms @ Vector((0, 0, 0.0075)), 0.0042, 16), M_STEEL)         # bushing
        ms = MB()
        ms.add(tube([Ms @ Vector((0, 0, 0.0055)), Ms @ Vector((0, 0, 0.0120)), Ms @ Vector((0, 0, 0.0190))], 0.0022, 10), M_ARM)
        ms.add(cyl(Ms @ Vector((0, 0, 0.0185)), Ms @ Vector((0, 0, 0.0215)), 0.0026 if sid != 'EMG' else 0.0030, 12), M_PLAC if sid in ('CAB_LHRH', 'CAB_CENT', 'BOARDING', 'CAB_DIM', 'READ_TEST', 'STAIR') else M_ARM)
        if sid == 'EMG':                                                                                    # lever-lock collar (photo ring)
            ms.add(cyl(Ms @ Vector((0, 0, 0.0090)), Ms @ Vector((0, 0, 0.0120)), 0.0040, 14), M_PLAC)
        name = "CAB_FA_SW_"+sid
        o = nb(name, ms, [C_INT], sharp=40, origin=Ms)
        keys = [-22.0, 0.0, 22.0] if npos == 2 else [-25.0, 0.0, 25.0]
        node(o, anim_clip="fa_sw_"+sid.lower(), anim_kind="RX", anim_keys=keys)
        o["detail"] = "FA panel 19VE toggle %s: %d positions, default position %d (L:DO328_FA_%s; pos = (L + %d) %% %d, 0 = lever up)" % (sid, npos, dflt, sid, dflt, npos)
        ck = MB().add(box(Ms @ Vector((0, 0, 0.010)), XL, YL, ZL, 0.010, 0.013, 0.012), M_CLICK)
        o2 = nb(name+"_Click", ck, [C_INT]); node(o2)
    o = nb("CAB_FA_Panel", mb, [C_INT], sharp=40)
    o["detail"] = ("Flight attendant panel 19VE (TMJ Lights p. 33-6 + TMJ F&E Fig. 13 photo): CABIN LH/RH, CENT, BOARDING ON/OFF/TIMER, "
                   "CAB DIM 100/50/10 %, READING LH / RH / TEST, EMG ON/ARM + ON / NOT ARM light, STAIR ON/OFF/AUTO, CALL (L|R H, TOILET, "
                   "CAPT) and SIGNS (WATER LEVEL LOW, WASTE TANK FULL) lights, LAMP TEST, CABIN TEMP ADJUST.  On the forward partition LH of "
                   "the FA seat; size from the photo (caps ~21 mm) ESTIMATED")
    # ---- passenger information panel on the FA seat's top housing: NO SMOKING / FASTEN SEAT BELT / TOILET OCCUPIED + attendant EXIT light
    xk, zk = 0.430, FW+1.470
    hit = scn.ray_cast(dg, Vector((xk, 5.60, zk)), Vector((0, -1, 0)), distance=1.0)
    yi = hit[1].y+0.0005 if hit[0] else 5.110
    Oi = Vector((xk, yi, zk)); Fi = lambda a, b, c: Oi+XL*a+YL*b+ZL*c
    mi = MB()
    mi.add(pillow(fillet(ccw([(-0.075, -0.030), (0.075, -0.030), (0.075, 0.030), (-0.075, 0.030)]), 0.005, 2), 0.004, 0.001, Fi), M_PSUD)
    cells = {'NS': (-0.050, 0.010), 'FSB': (-0.017, 0.010), 'OCC': (0.033, 0.010), 'EXIT': (0.0, -0.016)}
    for key, (a, b) in cells.items():
        hw, hh = ((0.014, 0.011) if key in ('NS', 'FSB') else (0.034, 0.011) if key == 'OCC' else (0.060, 0.008))
        mi.add(pillow(fillet(ccw([(a-hw, b-hh), (a+hw, b-hh), (a+hw, b+hh), (a-hw, b+hh)]), 0.002, 2), 0.0012, 0.0003, lambda u, v, w: Fi(u, v, 0.004+w)), M_PSUD if key != 'EXIT' else M_SIGNF)
        ml = MB(); mt = {'NS': M_LITR, 'FSB': M_LITA, 'OCC': M_LITW, 'EXIT': M_LITR}[key]; z_ = 0.0055
        if key == 'NS':
            ml.add(plate_hole(ellipse((a, b), 0.0085, 0.0085, 20), ellipse((a, b), 0.0065, 0.0065, 20), 0.0003, lambda u, v, w: Fi(u, v, z_+w), n=20), mt)
            ml.add(box(Fi(a, b, z_+0.0002), XL*0.7071+YL*0.7071, XL*-0.7071+YL*0.7071, ZL, 0.0078, 0.0009, 0.0002), mt)
        elif key == 'FSB':
            ml.add(plate_hole(fillet(ccw([(a-0.006, b-0.0045), (a+0.006, b-0.0045), (a+0.006, b+0.0045), (a-0.006, b+0.0045)]), 0.001, 2),
                              fillet(ccw([(a-0.004, b-0.0027), (a+0.004, b-0.0027), (a+0.004, b+0.0027), (a-0.004, b+0.0027)]), 0.0006, 2), 0.0003,
                              lambda u, v, w: Fi(u, v, z_+w), n=20), mt)
            for sg in (-1, 1): ml.add(box(Fi(a+sg*0.010, b, z_+0.0002), XL, YL, ZL, 0.004, 0.0016, 0.0002), mt)
        else:
            tv = text_vf("OCCUPIED" if key == 'OCC' else "EXIT", 0.0085 if key == 'OCC' else 0.0105, 0.0001)
            ml.add(mapped(tv, lambda u, v, w, a=a, b=b: Fi(a+u, b+v, z_+w)), mt)
            if key == 'EXIT':
                ml.add(pillow(ccw([(a+0.050, b), (a+0.038, b+0.006), (a+0.038, b-0.006)]), 0.0003, 0.0, lambda u, v, w: Fi(u, v, z_+w)), mt)
        o = nb("CAB_FA_INFO_"+key, ml, [C_INT]); node(o)
    o = nb("CAB_FA_InfoPanel", mi, [C_INT], sharp=40)
    o["detail"] = ("Passenger information panel at the FA station (FCOM Lights: NO SMOKING / FASTEN SEAT BELT symbols, TOILET OCCUPIED, "
                   "attendant EXIT light 13LK) on the seat's top housing - layout INFERRED (TMJ Fig. 9 shows two small boxes + a rectangle there)")
    vl.update()
    checks['fa_vs'] = overlaps([o for o in C_INT.objects if o.get('sec') == 'fa' and o.get('tag') == TAG], OB("CAB_FASeatUnit", "CAB_FASeatPan", "CAB_FASeatCushions", "CAB_FASeatPanel", "CAB_Liner", "CAB_PartitionFwd",
                                                                                                          "DOOR_Main_L", "DOOR_MainStairs_L", "DOOR_MainStructure_L", "FUS_DoorFrameMain_L"))

result = {"made": made, "checks": checks, "warn": warn, "t": round(time.time()-T0, 1)}
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile()
