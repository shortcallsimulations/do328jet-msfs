# DO328JET - LH SIDE (captain's side console + side-wall furnishing) to the TMJ Furnishing p25 photo (v0.59f, 2026-10-11).
# the author: "the location of the tiller is currently too far forward. I'd like you to compare with the TMJ furnishings ref photo and detail the
# rest of the lh side too" -> "Yes, full LH side": shorter navy console top with a lid, open stowage unit with dividers aft of it, the cup
# holder above that, the CB panel, the dimmer knob on its plate (build_ckptlights), a stowage door forward of the alcove, no mask niche.
# Positions: TMJ photo through its solved camera (photosolve/tmj) with the layout anchored on the document door at the exterior hatch
# (STA 3.627, build_docdoor2.py); heights relative to the registered console top WL 2.405 - all ESTIMATED.
# Pipeline: _tex1run step 4.55 (registration UNDONE = panel frame).  Registered parts are built in the panel frame and lifted by
# _register apply like before: CKPT_SideConsole_L (STRETCH: top 2.290 -> 2.405), CKPT_StowageLid_L / CKPT_Flashlight_L (SHIFT +0.115).
# Airframe parts (never registered) are built at their final heights: CKPT_ConsoleTrim_L, CKPT_StowUnit_L, CKPT_CupHolder_L,
# CKPT_SideCBPanel_L, CKPT_StowDoor_L.  Deleted (LH): CKPT_DocBoxDividers_L, CKPT_MaskNiche_L, CKPT_CrewMask_L.
#   CKPT_SideConsole_L   console box STA 3.320-3.900 (was 4.540), inner face BL 0.820, outboard face 4 mm off the lining, navy top
#   CKPT_StowageLid_L    lid STA 3.737-3.896 (seam aft of the tiller), finger hole near its forward-outboard corner [TMJ round hole]
#   CKPT_Flashlight_L    flashlight in its clip on the forward panel of the inner face (moved from the old box front)
#   CKPT_ConsoleTrim_L   inner-face panel seam (STA 3.640), louvred grille on the aft panel, screws, pull slot on the aft face
#   CKPT_StowUnit_L      open stowage unit aft of the console, STA 3.902-4.450: low cubby with a divider, front box with two finger
#                        holes and a white strap, deeper trough along the wall with a divider
#   CKPT_CupHolder_L     wall plate + tray with a round cup ring (forward) and a square pen cup with slots, STA 3.875-4.085
#   CKPT_SideCBPanel_L   CB panel in a raised light frame, navy panel, 7 rows x 10 breakers with label bars, STA 4.10-4.36
#   CKPT_StowDoor_L      latched stowage door with a bottom lip forward of the alcove, STA 3.23-3.41 (crew-mask stowage INFERRED)
# v0.59g (2026-10-12, the author: "Yes please build it that way"): the wall items sit on CKPT_SidePanel_L (build_lhpanel.py, 40 mm inboard of
# the lining): the wall ray / frame use the panel + lining; console top outboard edge and lid stop at the panel face; the stowage unit's
# trough ends at the panel; the stow door is built on the lining as before and pressed onto the tapering panel vertex by vertex, and is
# narrower (aft edge 3.47 -> 3.41) so the hand mic can hang between it and the alcove (v0.59f: the mic went through the door).
import bpy, bmesh, math, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T0 = time.time(); TAG = "lhside_v1.1"; made = []
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
G = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G)
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections['INT_Cockpit']; C_SW = bpy.data.collections.get('INT_SideWall') or C_CK
DZ = 0.115                                     # registration (panel frame -> airframe) of the console top
CS = G['CONSOLE']; FL = G['FL']; TOP_P = CS['top']; TOP_A = TOP_P+DZ          # 2.290 panel / 2.405 airframe
# v1.2 (v0.61, the author: 'where the airflow lever is should match the width of the side wall. and extend all the way back'): the console's
# inner face is the footwell wall's plane (build_pedals FW_X 0.688, the AIRFLOW face flush with it) from STA 3.32 to the console's aft end
# - was cockpit2_geom CONSOLE x_in 0.820 with the footwell wall angling back to it; seat cushion ~17 mm inboard of it
XI = float(globals().get('CONSOLE_XI', 0.688))
Y0, Y1 = CS['y0'], 3.900; Y_SEAM = 3.737; Y_PSEAM = 3.640
def M_(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    return m if m is not None else mat(name, rgba, metal, rough)
M_LIN = M_("M_CkLiner", (0.66, 0.70, 0.74, 1)); M_PAN = M_("M_CkPanel", (0.07, 0.11, 0.24, 1)); M_DARK = M_("M_GripDark", (0.10, 0.10, 0.11, 1))
M_BLK = M_("M_BlackPlastic", (0.03, 0.03, 0.035, 1)); M_HOLE = M_("M_DocHole", (0.02, 0.02, 0.02, 1)); M_WHT = M_("M_OH_KnobLine", (0.92, 0.92, 0.9, 1))
M_STRAP = M_("M_StowStrap", (0.90, 0.89, 0.86, 1), 0.0, 0.8); M_CHR = M_("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
M_UNIT = M_("M_CkUnit", (0.20, 0.21, 0.22, 1)); M_PLAC = M_("M_CkPlacard", (0.85, 0.85, 0.82, 1)); M_CBK = M_("M_CBHead", (0.04, 0.04, 0.045, 1), 0.0, 0.5)
M_CBW = M_("M_CBCollar", (0.88, 0.88, 0.86, 1), 0.0, 0.5)
R = {'warn': []}
for n in ("CKPT_SideConsole_L", "CKPT_StowageLid_L", "CKPT_Flashlight_L", "CKPT_DocBoxDividers_L", "CKPT_MaskNiche_L", "CKPT_CrewMask_L",
          "CKPT_CupHolder_L", "CKPT_SideCBPanel_L", "CKPT_ConsoleTrim_L", "CKPT_StowUnit_L", "CKPT_StowDoor_L"):
    o = bpy.data.objects.get(n)
    if o: kill(o)
vl.update()
# wall: ray onto CKPT_SidePanel_L (v0.59g) + CKPT_Liner (world) - the panel face where it exists, else the lining; LT0 = lining only
def _tree(names):
    V_ = []; F_ = []
    for n_ in names:
        o_ = bpy.data.objects.get(n_)
        if o_ is None or o_.type != 'MESH': continue
        M_ = o_.matrix_world; k_ = len(V_)
        V_ += [M_ @ v.co for v in o_.data.vertices]; F_ += [tuple(i+k_ for i in p.vertices) for p in o_.data.polygons]
    return BVHTree.FromPolygons(V_, F_)
LT0 = _tree(['CKPT_Liner']); LT = _tree(['CKPT_SidePanel_L', 'CKPT_Liner'])
if bpy.data.objects.get('CKPT_SidePanel_L') is None: R['warn'].append('no CKPT_SidePanel_L - run build_lhpanel.py first')
def lin_x(y, z):
    h = LT.ray_cast(Vector((0.60, y, z)), Vector((1, 0, 0)), 0.8)
    if h[0] is not None: return h[0].x
    for dz in (0.02, -0.02, 0.04, -0.04, 0.07, -0.07):
        h = LT.ray_cast(Vector((0.60, y, z+dz)), Vector((1, 0, 0)), 0.8)
        if h[0] is not None: return h[0].x
    R['warn'].append('lining miss %.3f %.3f' % (y, z)); return 1.08
def wall(y, z):
    """lining point + inward unit normal (towards the cockpit) at (y, z)"""
    h = LT.ray_cast(Vector((0.60, y, z)), Vector((1, 0, 0)), 0.8)
    if h[0] is None: return Vector((lin_x(y, z), y, z)), Vector((-1, 0, 0))
    n = h[1].normalized()
    if n.x > 0: n = -n
    return h[0], n
def wall_frame(y, z):
    """frame on the wall: origin on the lining, ey up the wall, ez into the cockpit, ex = ey x ez (aft-ish)"""
    p, n = wall(y, z); ez = n; ey = (Vector((0, 0, 1))-ez*ez.z).normalized(); ex = ey.cross(ez).normalized()
    if ex.y < 0: ex = -ex                                                           # ex aft, ey up, ez in (left-handed on the LH wall)
    return p, ex, ey, ez

# =================================================================== 1. console box (panel frame), lid, flashlight
def sec(y):
    xo_b = lin_x(y, FL+0.004)-0.004; xo_t = lin_x(y, TOP_A+0.003)-0.001             # outboard top: wall panel face (v0.59g) at the registered height
    return [Vector((XI, y, FL+0.001)), Vector((xo_b, y, FL+0.001)), Vector((xo_t, y, TOP_P)), Vector((XI, y, TOP_P))]
ny = 12; ys = [Y0+(Y1-Y0)*k/ny for k in range(ny+1)]; rings = [sec(y) for y in ys]
V = [tuple(p) for r_ in rings for p in r_]; F = []; Ms = []
for i in range(ny):
    for k in range(4):
        F.append((i*4+k, i*4+(k+1) % 4, (i+1)*4+(k+1) % 4, (i+1)*4+k)); Ms.append(M_PAN if k == 2 else M_LIN)   # k 2 = top (corners 2-3)
F.append((3, 2, 1, 0)); Ms.append(M_LIN); F.append(tuple(range(ny*4, ny*4+4))); Ms.append(M_LIN)
mb = MB()
for f, m in zip(F, Ms): mb.add(([V[i] for i in f], [tuple(range(len(f)))]), m)
con = mb.build("CKPT_SideConsole_L", [C_CK], sharp=30)
bm = bmesh.new(); bm.from_mesh(con.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(con.data); bm.free(); con.data.update()
con['top_wl'] = TOP_P                                                              # console_lower.py guard (already at the photo height)
con["detail"] = ("Captain's side console v0.59f (TMJ Furnishing p25 through its solved camera): box STA %.3f-%.3f (was 4.540 incl. the old "
                 "stowage / document boxes - the photo's console ends where the open stowage unit starts), inner face BL %.3f, navy top "
                 "WL %.3f after registration, lid aft of the tiller, light sides - ESTIMATED" % (Y0, Y1, XI, TOP_A))
R['console_y'] = [Y0, Y1]
# lid (panel frame, rigidly lifted by _register): 2 mm proud plate, finger hole  [TMJ]
mb = MB(); zl0 = TOP_P+0.0004; zl1 = zl0+0.0020
xl_o = min(lin_x(y, TOP_A+0.004) for y in (Y_SEAM, (Y_SEAM+Y1)/2, Y1))-0.010
P = [(XI+0.004, zl0), (xl_o, zl0), (xl_o, zl1), (XI+0.004, zl1)]
mb.add(prism_y(P, Y_SEAM, Y1-0.004), M_PAN)
mb.add(pillow(ellipse((0.945, 3.776), 0.011, 0.011, 24), 0.0006, 0.0, lambda a, b, c: Vector((a, b, zl1+c-0.0002))), M_HOLE)
lid = mb.build("CKPT_StowageLid_L", [C_CK], sharp=35, origin=Matrix.Translation((xl_o, (Y_SEAM+Y1)/2, zl0)))
lid["detail"] = ("Captain's stowage box lid v0.59f (TMJ Furnishing p25: the console top's aft panel with a round finger hole, seam just aft of "
                 "the tiller) STA %.3f-%.3f, hinge on the outboard edge (origin) - ESTIMATED" % (Y_SEAM, Y1))
# v0.60 (the author 2026-10-12, sim test: 'remove flashlight and ground evacuation placard from both sides'): no flashlight unless
# FLASHLIGHT=True is passed (the old object is still deleted above)
if globals().get('FLASHLIGHT', False):
    # flashlight on the forward panel of the inner face (panel frame, lifted by _register)
    FLs = G['FLASHLIGHT']; yfl = 3.450; mb = MB(); xc = XI-FLs['head_r']-0.004
    mb.add(bx(XI-0.012, XI, yfl-0.03, yfl+0.03, FLs['z0']+0.02, FLs['z0']+0.10), M_UNIT)
    mb.add(cyl((xc, yfl, FLs['z0']), (xc, yfl, FLs['z0']+FLs['len']-0.04), FLs['r'], 16), M_BLK)
    mb.add(cyl((xc, yfl, FLs['z0']+FLs['len']-0.04), (xc, yfl, FLs['z0']+FLs['len']), FLs['head_r'], 16), M_BLK)
    mb.add(cyl((xc, yfl, FLs['z0']+FLs['len']), (xc, yfl, FLs['z0']+FLs['len']+0.002), FLs['head_r']-0.004, 16), M_CHR)
    mb.add(bx(XI-0.002, XI, yfl+0.05, yfl+0.10, FLs['z0']+0.02, FLs['z0']+0.07), M_PLAC)
    fl = mb.build("CKPT_Flashlight_L", [C_CK], sharp=35)
    fl["detail"] = "Flashlight in its clip (TMJ 7.2.4 / Fig. 30) on the forward panel of the LH console's inner face (v0.59f: the old box front is gone) - ESTIMATED"

# =================================================================== 2. console trim on the inner face (airframe, final heights)
XT = XI-0.0005; mb = MB()
def on_face(y0, y1, z0, z1, d, m):                                                 # thin plate on the inner face, d = proud (m)
    mb.add(bx(XT-d, XT, y0, y1, z0, z1), m)
on_face(Y_PSEAM-0.0008, Y_PSEAM+0.0008, FL+0.006, TOP_A-0.004, 0.0004, M_DARK)        # panel seam
GY, GZ = (3.792, 3.862), (2.135, 2.290)                                              # louvred grille  [TMJ]
on_face(GY[0], GY[1], GZ[0], GZ[1], 0.0006, M_DARK)
for c in range(2):
    ya = GY[0]+0.004+c*(GY[1]-GY[0]-0.008)/2+0.0015; yb = GY[0]+0.004+(c+1)*(GY[1]-GY[0]-0.008)/2-0.0015
    for r_ in range(12):
        za = GZ[0]+0.005+r_*(GZ[1]-GZ[0]-0.010)/12; on_face(ya, yb, za+0.0035, za+0.0095, 0.0018, M_LIN)
for (yy, zz) in [(Y0+0.012, TOP_A-0.012), (Y_PSEAM-0.012, TOP_A-0.012), (Y_PSEAM+0.012, TOP_A-0.012), (Y1-0.012, TOP_A-0.012),
                 (Y0+0.012, FL+0.020), (Y_PSEAM-0.012, FL+0.020), (Y_PSEAM+0.012, FL+0.020), (Y1-0.012, FL+0.020),
                 ((Y0+Y_PSEAM)/2, TOP_A-0.012), ((Y_PSEAM+Y1)/2, TOP_A-0.012)]:
    V_, F_ = cyl((XT, yy, zz), (XT-0.0008, yy, zz), 0.0022, 12); mb.add((V_, F_), M_DARK)  # screws
# pull slot on the aft face, near its inner edge  [TMJ]
mb.add(bx(XI+0.022, XI+0.034, Y1+0.0002, Y1+0.0012, 2.150, 2.250), M_DARK)
trim = mb.build("CKPT_ConsoleTrim_L", [C_CK], sharp=35)
trim["detail"] = ("LH console inner-face trim v0.59f (TMJ Furnishing p25): panel seam at STA %.3f, louvred grille on the aft panel (STA %.3f-%.3f, "
                  "WL %.3f-%.3f), panel screws, pull slot on the aft face - airframe, final heights - ESTIMATED" % (Y_PSEAM, GY[0], GY[1], GZ[0], GZ[1]))

# =================================================================== 3. stowage unit aft of the console (airframe)  [TMJ]
SU_Y = (3.902, 4.450); X_IN = 0.870; X_TR = 0.970; Z_SH = 2.270; Z_TOP = 2.395; Z_RIM = 2.430; T_ = 0.010
def xw(y, z): return lin_x(y, z)-0.003
mb = MB()
def slab_x(x0, x1, y0, y1, z0, z1, m=M_LIN): mb.add(bx(x0, x1, y0, y1, z0, z1), m)
def side_panel(y0, y1, z_top):                                                     # end panel from the inner face to the wall
    nz = 6; P_ = []
    for k in range(nz+1):
        z = FL+0.001+(z_top-FL-0.001)*k/nz; P_.append((xw((y0+y1)/2, z), z))
    poly = [(X_IN, FL+0.001)]+P_+[(X_IN if z_top <= Z_TOP else X_TR, z_top)]
    if z_top > Z_TOP: poly.insert(-1, (X_TR, z_top)); poly[-1] = (X_TR, Z_TOP); poly.append((X_IN, Z_TOP))
    mb.add(prism_y(poly, y0, y1), M_LIN)
side_panel(SU_Y[0], SU_Y[0]+T_, Z_RIM); side_panel(SU_Y[1]-T_, SU_Y[1], Z_RIM)
# lower cubby: floor, shelf (its roof), back = lining, divider
ya, yb = SU_Y[0]+T_, SU_Y[1]-T_
mb.add(prism_y([(X_IN, FL+0.001), (xw((ya+yb)/2, FL+0.01), FL+0.001), (xw((ya+yb)/2, FL+0.01), FL+0.012), (X_IN, FL+0.012)], ya, yb), M_LIN)
mb.add(prism_y([(X_IN, Z_SH-T_), (xw((ya+yb)/2, Z_SH), Z_SH-T_), (xw((ya+yb)/2, Z_SH), Z_SH), (X_IN, Z_SH)], ya, yb), M_LIN)
mb.add(prism_y([(X_IN+0.006, FL+0.012), (xw(4.17, 2.15), FL+0.012), (xw(4.17, Z_SH-T_), Z_SH-T_), (X_IN+0.006, Z_SH-T_)], 4.165, 4.175), M_LIN)
mb.add(prism_y([(xw((ya+yb)/2, 2.06)-0.004, FL+0.012), (xw((ya+yb)/2, 2.06), FL+0.012), (xw((ya+yb)/2, Z_SH), Z_SH-T_), (xw((ya+yb)/2, Z_SH)-0.004, Z_SH-T_)], ya, yb), M_DARK)  # back shadow plate
# front box (closed, lid with two finger holes) + white strap
slab_x(X_IN, X_IN+T_, ya, yb, Z_SH, Z_TOP)                                          # front face
slab_x(X_TR-T_, X_TR, ya, yb, Z_SH, Z_RIM)                                          # wall between box and trough (rises to the rim)
top_outer = [(ya, X_IN), (yb, X_IN), (yb, X_TR-T_), (ya, X_TR-T_)]
holes = [ellipse((4.140, X_IN+0.030), 0.011, 0.011, 20), ellipse((4.200, X_IN+0.030), 0.011, 0.011, 20)]
def flat_with_holes(outer, holes_, z, m, step=0.012):
    from mathutils.geometry import delaunay_2d_cdt
    pts = list(outer); ed = [(k, (k+1) % len(outer)) for k in range(len(outer))]
    for h in holes_:
        o_ = len(pts); pts += h; ed += [(o_+k, o_+(k+1) % len(h)) for k in range(len(h))]
    def inside(p, poly):
        x, y = p; c = False
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
        return c
    res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
    tris = [f for f in res[2] if len(f) == 3 and inside((sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3), outer)
            and not any(inside((sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3), h) for h in holes_)]
    Vv = [(x, y, z) for y, x in vco]                                                # (y, x) pairs -> world
    Ff = []
    for f in tris:
        a, b, c = [Vector(Vv[i]) for i in f]; Ff.append(tuple(f) if (b-a).cross(c-a).z > 0 else tuple(reversed(f)))
    mb.add((Vv, Ff), m)
flat_with_holes(top_outer, holes, Z_TOP, M_LIN)
for h in holes:                                                                    # dark finger wells
    mb.add(loop_tube([[(x, y, Z_TOP) for y, x in h], [(x, y, Z_TOP-0.025) for y, x in h]], False, True), M_HOLE)
ys_ = 4.215; sw = 0.0125
mb.add(bx(X_IN-0.0012, X_TR-T_, ys_-sw, ys_+sw, Z_TOP, Z_TOP+0.0012), M_STRAP)     # strap over the lid
mb.add(bx(X_IN-0.0012, X_IN, ys_-sw, ys_+sw, Z_TOP-0.065, Z_TOP+0.0012), M_STRAP)  # and down the front
# trough along the wall: floor + divider (open top)
mb.add(prism_y([(X_TR, Z_SH), (xw((ya+yb)/2, Z_SH+0.01), Z_SH), (xw((ya+yb)/2, Z_SH+0.01), Z_SH+0.008), (X_TR, Z_SH+0.008)], ya, yb), M_LIN)
mb.add(prism_y([(X_TR, Z_SH+0.008), (xw(4.12, Z_SH+0.05), Z_SH+0.008), (xw(4.12, Z_RIM-0.01), Z_RIM-0.012), (X_TR, Z_RIM-0.012)], 4.116, 4.124), M_LIN)
su = mb.build("CKPT_StowUnit_L", [C_CK], sharp=35)
su["detail"] = ("Open stowage unit aft of the LH console v0.59f (TMJ Furnishing p25): STA %.3f-%.3f, low cubby with a centre divider (shelf WL "
                "%.3f), front box with two finger holes and a white strap (top WL %.3f), deeper trough along the wall with a divider (rim WL "
                "%.3f) - replaces the old document box with dividers - sizes ESTIMATED" % (SU_Y[0], SU_Y[1], Z_SH, Z_TOP, Z_RIM))

# =================================================================== 4. side-wall furnishing (airframe)  [TMJ]
def wall_obj(name, yc, zc, build_fn, detail):
    p, ex, ey, ez = wall_frame(yc, zc); mbw = MB()
    fm = lambda a, b, c: p+ex*a+ey*b+ez*c
    build_fn(mbw, fm, p, ex, ey, ez); o = mbw.build(name, [C_SW], sharp=35); o["detail"] = detail; return o
# cup holder: wall plate + tray (round cup forward, square pen cup aft)
def cup_fn(mbw, fm, p, ex, ey, ez):
    mbw.add(pillow(fillet(ccw([(-0.105, -0.072), (0.105, -0.072), (0.105, 0.072), (-0.105, 0.072)]), 0.022, 4), 0.010, 0.003,
                   lambda a, b, c: fm(a, b, c-0.004)), M_LIN)                                      # wall plate (scoop; 4 mm into the wall)
    mbw.add(pillow(fillet(ccw([(-0.092, -0.050), (0.092, -0.050), (0.092, 0.040), (-0.092, 0.040)]), 0.018, 4), 0.002, 0.0008,
                   lambda a, b, c: fm(a, b, 0.0055+c)), M_DARK)                                     # shadowed scoop face
    # tray: outline in (a, c) at the plate bottom, top at b = -0.050, 0.045 tall
    out_ = [(-0.100, 0.004), (0.100, 0.004), (0.100, 0.070), (-0.100, 0.070)]
    tray = fillet(ccw(out_), 0.012, 4)
    zt, zb = -0.042, -0.090
    ring_t = [fm(a, zt, c) for a, c in tray]; ring_b = [fm(a, zb, c) for a, c in tray]
    mbw.add(loop_tube([ring_b, ring_t], True, False), M_LIN)
    rc = ellipse((-0.050, 0.040), 0.031, 0.031, 28)                                      # round cup (forward)
    sq = fillet(ccw([(0.020, 0.016), (0.075, 0.016), (0.075, 0.062), (0.020, 0.062)]), 0.004, 2)     # square pen cup (aft)
    from mathutils.geometry import delaunay_2d_cdt
    pts = list(tray)+rc+sq; ed = [(k, (k+1) % len(tray)) for k in range(len(tray))]
    o_ = len(tray); ed += [(o_+k, o_+(k+1) % len(rc)) for k in range(len(rc))]; o2 = o_+len(rc); ed += [(o2+k, o2+(k+1) % len(sq)) for k in range(len(sq))]
    res = delaunay_2d_cdt([Vector(q) for q in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
    def inside(pt, poly):
        x, y = pt; c = False
        for k in range(len(poly)):
            (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
            if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
        return c
    tris = [f for f in res[2] if len(f) == 3 and inside((sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3), tray)
            and not inside((sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3), rc) and not inside((sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3), sq)]
    Vt = [tuple(fm(a, zt, c)) for a, c in vco]; Ft = []
    for f in tris:
        A_, B_, C_ = [Vector(Vt[i]) for i in f]; Ft.append(tuple(f) if (B_-A_).cross(C_-A_).dot(ey) > 0 else tuple(reversed(f)))
    mbw.add((Vt, Ft), M_LIN)
    for loop_, m in ((rc, M_DARK), (sq, M_DARK)):
        mbw.add(loop_tube([[fm(a, zt, c) for a, c in loop_], [fm(a, zt-0.036, c) for a, c in loop_]], False, True), m)
    for k in range(1, 3):                                                                 # pen slots in the square cup
        a_ = 0.020+0.055*k/3; mbw.add(box(fm(a_, zt-0.012, 0.039), ex, ey, ez, 0.0010, 0.012, 0.022), M_LIN)
cup = wall_obj("CKPT_CupHolder_L", 3.980, 2.570, cup_fn,
               "LH cup holder v0.59f (TMJ Furnishing p25): wall plate with a shadowed scoop, tray with a round cup (forward) and a square pen "
               "cup with slots, STA 3.875-4.085 above the stowage unit's trough - sizes ESTIMATED")
# CB panel: raised light frame, navy panel, 7 rows x 10 breakers with white label bars
def cb_fn(mbw, fm, p, ex, ey, ez):
    W2, H2 = 0.130, 0.145
    outer = fillet(ccw([(-W2, -H2), (W2, -H2), (W2, H2), (-W2, H2)]), 0.020, 4)
    inner = fillet(ccw([(-W2+0.022, -H2+0.022), (W2-0.022, -H2+0.022), (W2-0.022, H2-0.022), (-W2+0.022, H2-0.022)]), 0.006, 3)
    mbw.add(plate_hole(outer, inner, 0.026, lambda a, b, c: fm(a, b, c-0.012)), M_LIN)                  # frame (12 mm into the curved wall)
    mbw.add(pillow(inner, 0.018, 0.0, lambda a, b, c: fm(a, b, c-0.008)), M_PAN)                       # panel (recessed 4 mm)
    for j in range(7):
        bz = -H2+0.040+j*(2*H2-0.068)/6
        mbw.add(box(fm(0.0, bz+0.011, 0.0103), ex, ey, ez, W2-0.032, 0.0018, 0.0003), M_WHT)            # label bar
        for i in range(10):
            a = -W2+0.036+i*(2*W2-0.072)/9; c0 = fm(a, bz, 0.010)
            mbw.add(cyl(c0, c0+ez*0.009, 0.0045, 12), M_CBK)
            if (i+2*j) % 9 == 0: mbw.add(cyl(c0+ez*0.0005, c0+ez*0.003, 0.0060, 12), M_CBW)              # a few white collars
cb = wall_obj("CKPT_SideCBPanel_L", 4.230, 2.590, cb_fn,
              "LH circuit-breaker panel v0.59f (TMJ Furnishing p25: blue panel with 7 rows of breakers in a raised light frame, below the "
              "side window's aft end, above the stowage unit): STA ~4.10-4.36, WL ~2.445-2.735 (was 4.38-4.54 / 2.47-2.93) - 7 x 10 breakers, ESTIMATED")
# stowage door forward of the alcove: latched panel with a bottom lip (crew-mask stowage INFERRED)
def sd_fn(mbw, fm, p, ex, ey, ez):
    # v0.59g: aft edge 0.118 -> 0.058 (mic aft of it); top 0.105 -> 0.058 and centre WL 2.600 -> 2.585: the panel's forward top edge runs
    # under the GS ear (~WL 2.66-2.69) and a door reaching above it got bent back onto the lining
    P = [(-0.120, -0.088), (0.058, -0.088), (0.058, 0.058), (-0.050, 0.052), (-0.105, 0.038), (-0.120, 0.010)]
    P = fillet(ccw(P), 0.014, 4)
    ac = -0.031                                                                                      # centre of the door's width
    mbw.add(pillow([(ac+(a-ac)*1.012, b*1.012) for a, b in P], 0.0075, 0.0, lambda a, b, c: fm(a, b, c-0.0070)), M_DARK)  # seam shadow
    mbw.add(pillow(P, 0.0110, 0.0018, lambda a, b, c: fm(a, b, c-0.0060)), M_LIN)                    # door (6 mm into the curved wall)
    rbox(mbw, fm(ac, -0.084, 0.011), ex, ey, ez, 0.075, 0.007, 0.0080, M_LIN, r=0.003)               # bottom lip
    rbox(mbw, fm(ac, 0.042, 0.0075), ex, ey, ez, 0.016, 0.0060, 0.0035, M_UNIT, r=0.002)             # latch tab
def wall_obj_lining(name, yc, zc, build_fn, detail):
    """v0.59g: build on the lining frame (as v0.59f), then press every vertex onto the panel: x -= lining - wall at its (y, z)"""
    global LT
    keep = LT; LT = LT0
    try: o = wall_obj(name, yc, zc, build_fn, detail)
    finally: LT = keep
    M_ = o.matrix_world; Mi = M_.inverted(); mx = 0.0
    for v in o.data.vertices:
        w_ = M_ @ v.co; a_ = LT0.ray_cast(Vector((0.60, w_.y, w_.z)), Vector((1, 0, 0)), 0.8)[0]; b_ = LT.ray_cast(Vector((0.60, w_.y, w_.z)), Vector((1, 0, 0)), 0.8)[0]
        if a_ is not None and b_ is not None and a_.x-b_.x > 0.0:
            w_.x -= a_.x-b_.x; mx = max(mx, a_.x-b_.x); v.co = Mi @ w_
    o.data.update(); R['stowdoor_press_mm'] = round(mx*1000, 1); return o
door_ = wall_obj_lining("CKPT_StowDoor_L", 3.350, 2.585, sd_fn,
                 "Stowage door forward of the document alcove (TMJ Furnishing p25 + UHQ: latched panel with a bottom lip, STA 3.23-3.41 "
                 "(v0.59g: was 3.47 - the hand mic hangs aft of it), WL 2.50-2.64 (was 2.49-2.71 - kept under the panel's top edge below the GS ear), on the tapering forward end of the wall panel) - crew "
                 "oxygen-mask stowage INFERRED (replaces the v2 arched mask niche at STA 3.90-4.10, where the photo has the cup holder) - "
                 "static, sizes ESTIMATED")

# =================================================================== 5. checks
def tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    T_ = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T_
MADE = ["CKPT_SideConsole_L", "CKPT_StowageLid_L", "CKPT_Flashlight_L", "CKPT_ConsoleTrim_L", "CKPT_StowUnit_L", "CKPT_CupHolder_L",
        "CKPT_SideCBPanel_L", "CKPT_StowDoor_L"]
OTH = ["CKPT_SidePanel_L", "CKPT_DocAlcove", "CKPT_DocBackWall", "CKPT_DocAlcoveFill", "CKPT_HandMic_L", "CKPT_MicHolder_L", "CKPT_MicCord_L", "CKPT_EFBMount_L",
       "CKPT_ConsLt_L", "CKPT_Seat_L", "CKPT_SeatArm_L_Out", "CKPT_ConsoleFwd_L", "CKPT_Reveal_SideWin_L"]
X = {}
TT = {n: tree(bpy.data.objects[n]) for n in MADE if bpy.data.objects.get(n)}
for a, ta in TT.items():
    for b in OTH+[m for m in MADE if m != a]:
        o = bpy.data.objects.get(b)
        if o is None or o.type != 'MESH' or (b in MADE and b < a): continue
        k = len(ta.overlap(TT[b] if b in TT else tree(o)))
        if k: X[a+'|'+b] = k
R.update(made=MADE, overlaps=X, t=round(time.time()-T0, 1))
LHSIDE = R
result = R
