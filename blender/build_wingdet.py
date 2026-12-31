# DO328JET  -  WING DETAILS (v11, 2026-10-05).  Pipeline step 11 (after build_nose.py).
#   * WING_FlapCanoe{Fwd,Aft}_{In,Out,End}_{L,R}: flap-hinge fairings ("canoes") at BL +-1.64 / +-5.60 (head-on telephoto,
#     bundle camera) and +-6.37 (v12: "gear retracting" photo, both wings - was 6.77); fixed front part + aft
#     part parented to WING_Flap_* (rotates with the flap about its hinge axis).
#   * PYL_FlapFairing_L/R: aft end of the pylon fairing behind the flap hinge, cut from PYL_Pylon by a live boolean
#     ("FlapSplit") and parented to the flap ("flap canoe" photo: the pylon tail moves down with the flap; actuator there).
#   * WING_DeiceBoot_L/R: pneumatic LE de-icer boots (TMJ Structures 5.2.3: LE parts 1-5, rib 4 to rib 24; boots on all)
#   * LIGHT_WingTip_L/R: nav (red LH / green RH) + white strobe in a common housing at the tip (TMJ Lights 19/20); layout
#     from the "wingtip light static wick" close-up (RH, solved camera): dark elliptical base + clear dome at the outermost
#     point of the raked tip, a wick at the TE corner just behind it
#   * WING_StaticWicks_L/R: 4 per side on the outer TE ("wingtip light static wick" close-up, solved camera, +-2 cm)
#   * WING_FuelCap_L/R (gravity filler cap, TMJ Fuel 1 / Fig. 14; top-view photo)
# Frame: X = BL (+ = LEFT), Y = STA, Z = WL.  Sources and estimates: doc/ref.md "Wing details (v11)".
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\wing_geom.py", encoding="utf-8").read())
init_foil(open(SCR+r"\doa5.dat", encoding="utf-8").read().split('\n'))
exec(open(SCR+r"\ctrl_geom.py", encoding="utf-8").read())
import numpy as np
SOLVER = 'MANIFOLD'
scn = bpy.context.scene; vl = bpy.context.view_layer
TAG = "wingdet_v11"

# ------------------------------------------------------------------ data
# (name, BL, max width, tail position relative to the wing TE)
#   BL 1.64 / 5.60: head-on telephoto (both sides agree).  BL 6.77: 3rd fairing at the flap's outboard end (rib 18), outside
#   the head-on frame - ADAC D-BADC from below (solved camera, rms 4.6 px, ~50 px/m) + RH wingtip close-up; BL +-0.05.
#   Tails: ALL canoes end at about the TE (the author: only the nacelle/pylon fairing runs past the TE, and only slightly; ADAC: tails
#   on the flap TE line with the flaps down; RH close-up: aft end ~STA 11.26 vs TE 11.34) -> -0.05, EST +-0.05.  (v11.0 had the
#   inboard canoe 0.31 m past the TE - that side-view feature is the pylon tail, 0.16 m past the TE in the side drawing.)
# v12 (wing pass, 2026-10-06): the outboard canoe moves 6.77 -> 6.37.  "gear retracting.jpg" (head-on from below, both wings):
#   along the TE the image x is linear in BL (flap-end step 6.822, In canoe 1.64, tip light 10.488 and the wicks 9.232 / 9.834
#   all fit within 0.07 m at ~88 px/m); the two outboard canoes read 5.47 / 6.28 (RH) and 5.63 / 6.45 (LH) -> Out 5.55 (kept
#   5.60) and End 6.37 +-0.1, i.e. ~0.45 m INBOARD of the flap end.  "gear almost retracted.jpg" (D-BGAL, RH) agrees (outer canoe
#   well inboard of the flap end).  The v11 value came from views along the span (ADAC, RH close-up) that resolve BL poorly.
CANOES = [("In", 1.64, 0.100, -0.05), ("Out", 5.60, 0.078, -0.05), ("End", 6.37, 0.070, -0.05)]
CANOE_SRC = {"In": "head-on telephoto (BL, keel); tail at the TE per the author", "Out": "head-on telephoto; ADAC + RH close-up for the tail",
             "End": "v12: 'gear retracting' head-on-from-below photo, both wings (BL 6.28 / 6.45); width/profile EST"}
CANOE_NOSE_X = 10.70          # nose meets the wing lower surface (Fairchild side view 10.70-10.72)
CANOE_KEEL_BELOW_HINGE = 0.06 # keel ~WL 3.42 (head-on photo 3.40, Fairchild front view 0.32 m below the wing)
CANOE_FLAT = (10.92, 11.30)   # flat keel (Fairchild side view 10.88-11.35)
CANOE_INSET = 0.002           # aft (moving) part 2 mm narrower than the fixed part (no coplanar faces in motion)
BOOT_SEGS = [(1.36, 2.81), (2.83, 3.39), (3.72, 4.28), (4.30, 6.785), (6.805, 9.184)]   # rib 4 .. rib 24; joints at rib 8
                              # (EST BL), pylon (PYL BL 3.401-3.711), rib 12 (4.289), rib 18 (6.794, joint seen in the top view)
BOOT_U = (0.07, 0.11)         # chordwise extent upper / lower (fraction of chord) - EST
BOOT_PROUD = 0.0022           # boot outer skin above the wing (m)
FUEL_CAP = (1.87, 10.25, 0.045)  # (BL, STA, radius): top-view photo (homography on the wing planform, both wings) - EST +-0.2
# static dischargers: RH close-up, camera solved on fuselage landmarks + wing TE/LE/tip (TE fit 0-4 px, ~7 px/cm at the tip):
#   roots BL 10.482 (TE corner, behind the light base) / 10.275 (fixed TE outboard of the aileron) / 9.834 / 9.232 (aileron);
#   none on the TE from BL 9.2 in to ~5.5 (flaps).  Visible length aft of the TE 0.147-0.161 m.  Direction: chordwise (one
#   view cannot separate a small droop from an inboard angle - the photo allows up to ~7 deg droop).  HNA LH photo: 3-4.
WICKS_BL = [9.232, 9.834, 10.275, 10.470]
WICK_L = 0.155                # rod length aft of the TE
WICK_R = (0.0030, 0.0024)     # rod radius root / tip (photo ~6 mm dia at 3.5 m)
# wingtip light (RH close-up at ~7 px/cm): ONE compact unit on the outermost point of the raked tip - a dark elliptical base
# (STA 11.03-11.15) carrying a clear dome (STA 11.04-11.11) with a bright reflector/lamp assembly inside; no separate
# coloured lens outside (HNA LH photo shows red there -> coloured nav filter modelled INSIDE the dome, INF).  (BL, STA, semi-axes)
TIP_BASE = (10.485, 11.090, (0.020, 0.060, 0.012))
TIP_DOME = (10.488, 11.075, (0.017, 0.036, 0.019))
TIP_FILTER = (10.488, 11.058, (0.009, 0.013, 0.010))   # nav filter (red LH / green RH) inside the dome, fwd half
TIP_TUBE = (11.078, 11.100, 0.0045)                     # strobe flash tube inside the dome, aft half (STA from/to, radius)

def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
C_WING = get_coll("EXT_Wing")
C_DET = coll("EXT_WingDetails", C_WING)
C_CTRL = bpy.data.collections["EXT_WingControls"]
C_MISC = get_coll("EXT_Misc")
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUTWD = coll("CUT_WingDet", C_CUTTERS)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for o in list(C_CUTWD.objects): kill(o)

def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_CTRL = bpy.data.materials.get("M_Control") or mat("M_Control", (0.72, 0.75, 0.80, 1))
M_GREY = bpy.data.materials.get("M_Blockout")
M_BOOT = mat("M_DeiceBoot", (0.06, 0.06, 0.065, 1), 0.0, 0.85)
M_LENS_W = mat("M_LensClear", (0.95, 0.95, 0.92, 0.6), 0.0, 0.05)
M_LENS_RED = mat("M_LensRed", (0.85, 0.05, 0.03, 0.8), 0.0, 0.05)
M_LENS_GRN = mat("M_LensGreen", (0.05, 0.75, 0.15, 0.8), 0.0, 0.05)
M_BASE = mat("M_LightBase", (0.15, 0.15, 0.15, 1), 0.6, 0.4)
M_WICK = mat("M_WickBlack", (0.03, 0.03, 0.03, 1), 0.2, 0.6)
M_CAP = mat("M_FuelCap", (0.35, 0.18, 0.12, 1), 0.6, 0.45)
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))
M_PYL = bpy.data.materials.get("M_NacPaint") or M_GREY

class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []
    def add(self, V, F, material):
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F)
    def build(self, name, colls, origin=None, smooth=True, sharp=40):
        M = origin if origin is not None else Matrix.Identity(4); Mi = M.inverted()
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(Mi @ Vector(p)) for p in self.v], [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        for p, mi in zip(me.polygons, self.m): p.material_index = mi
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me); o.matrix_world = M
        for c in colls: c.objects.link(o)
        o["tag"] = TAG
        return o
def loop_tube(rings, cap0=True, cap1=True):
    V = []; F = []; n = len(rings[0])
    for r in rings: V += [tuple(p) for p in r]
    for j in range(len(rings)-1):
        for k in range(n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    if cap0: F.append(tuple(reversed(range(n))))
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return V, F
def circle(c, a1, a2, r, n=24):
    return [c+(a1*math.cos(2*math.pi*k/n)+a2*math.sin(2*math.pi*k/n))*r for k in range(n)]
def cylinder(c0, c1, r0, r1=None, n=24, cap0=True, cap1=True):
    r1 = r0 if r1 is None else r1
    ax = (c1-c0).normalized(); a1 = ax.orthogonal().normalized(); a2 = ax.cross(a1)
    return loop_tube([circle(c0, a1, a2, r0, n), circle(c1, a1, a2, r1, n)], cap0, cap1)
def ellipsoid(c, ax, ay, az, n=24, nl=12):
    V = []; F = []
    for i in range(1, nl):
        th = math.pi*i/nl
        for k in range(n):
            ph = 2*math.pi*k/n
            V.append((c.x+ax*math.sin(th)*math.cos(ph), c.y+ay*math.cos(th), c.z+az*math.sin(th)*math.sin(ph)))
    p0 = len(V); V.append((c.x, c.y+ay, c.z)); p1 = len(V); V.append((c.x, c.y-ay, c.z))
    for i in range(nl-2):
        for k in range(n):
            a = i*n+k; b = i*n+(k+1) % n; F.append((a, b, b+n, a+n))
    for k in range(n):
        F.append((p0, (k+1) % n, k)); F.append((p1, (nl-2)*n+k, (nl-2)*n+(k+1) % n))
    return V, F

made = []
def zl(b, x): return z_surf(sec(b), x, -1)
def zu(b, x): return z_surf(sec(b), x, 1)

# ================================================================== CANOES (flap-track fairings)
def canoe_section(b, x, w, zt, zk, n_arc=10):
    """closed section in the plane STA = x: flat top zt (embedded in the wing), straight sides, round bottom at zk"""
    h = max(zt-zk, 0.004); hw = max(w/2, 0.002); r = min(hw, h*0.9)
    pts = [(b-hw, zt)]
    zc = zk+r
    pts.append((b-hw, zc))
    for i in range(1, n_arc):
        a = math.pi+math.pi*i/n_arc                      # 180 -> 360 deg (bottom half circle, left -> right)
        pts.append((b+hw*math.cos(a), zc+r*math.sin(a)))
    pts.append((b+hw, zc)); pts.append((b+hw, zt))
    return [Vector((px, x, pz)) for (px, pz) in pts]
canoe_info = {}
for sd, sg in (('L', 1), ('R', -1)):
    for nm, bc, w0, tpast in CANOES:
        S = sec(bc); te = S['te']; hx, hz = flap_pivot(bc)
        zb = hz-CANOE_KEEL_BELOW_HINGE
        z_te = z_cam(S, te-0.003)
        tail_x = te+tpast
        if tpast > 0: tail_z = z_te-0.05; flat1 = CANOE_FLAT[1]; taper0 = 11.35
        else: tail_z = zl(bc, tail_x)+0.008; flat1 = min(CANOE_FLAT[1], tail_x-0.22); taper0 = flat1+0.04   # closes on the wing
        x0 = CANOE_NOSE_X; z0 = zl(bc, x0)
        def keel(x):
            if x <= CANOE_FLAT[0]:
                t = (x-x0)/(CANOE_FLAT[0]-x0); s = 1-(1-t)**2.2         # rounded nose: steep at the wing, flat at the keel
                return z0+(zb-z0)*s
            if x <= flat1: return zb
            t = (x-flat1)/(tail_x-flat1); return zb+(tail_z-zb)*t**1.15
        def top(x):
            if x <= te-0.005: return zl(bc, x)+0.03
            t = (x-(te-0.005))/(tail_x-(te-0.005)); return (z_te+0.0)+(tail_z-z_te)*t
        def width(x):
            wn = min(max((x-x0)/0.14, 0.0), 1.0)**0.5
            wt = 1.0 if x < taper0 else max(1.0-(x-taper0)/(tail_x-taper0)*0.85, 0.15)
            return w0*wn*wt
        xs = [x0+0.004]+list(np.arange(x0+0.02, tail_x-0.004, 0.02))+[tail_x-0.004]
        xs = sorted(set([round(v, 4) for v in xs]+[round(hx, 4)]))
        rings_f = []; rings_a = []
        for x in xs:
            w = width(x); zt = top(x); zk = keel(x)
            if x <= hx+1e-6: rings_f.append(canoe_section(sg*bc, x, w, zt, zk))
            if x >= hx-1e-6: rings_a.append(canoe_section(sg*bc, x, max(w-2*CANOE_INSET, 0.003), zt, zk))
        # fixed front part (nose closes to a pole on the wing)
        mb = MB(); V, F = loop_tube(rings_f, True, True); mb.add(V, F, M_GREY)
        of = mb.build(f"WING_FlapCanoeFwd_{nm}_{sd}", [C_DET], origin=Matrix.Translation(Vector((sg*bc, hx, hz))), sharp=50)
        of["detail"] = (f"Flap-track fairing (canoe) fixed part at BL {bc} ({CANOE_SRC[nm]}). "
                        f"Width {w0:.3f} m, keel WL {zb:.3f}, nose STA {x0}; houses a flap hinge (2 milled Al parts, TMJ Structures 5.2.4.4)")
        made.append(of.name)
        mb = MB(); V, F = loop_tube(rings_a, True, True); mb.add(V, F, M_CTRL)
        oa = mb.build(f"WING_FlapCanoeAft_{nm}_{sd}", [C_CTRL], origin=Matrix.Translation(Vector((sg*bc, hx, hz))), sharp=50)
        flap = bpy.data.objects.get(f"WING_Flap_{sd}")
        if flap: oa.parent = flap; oa.matrix_parent_inverse = flap.matrix_world.inverted()
        oa["detail"] = (f"Flap-track fairing aft part at BL {bc}, attached to the flap (child of WING_Flap_{sd}); split on the "
                        f"vertical through the hinge (STA {hx:.3f}); tail {tpast:+.2f} m from the wing TE")
        made.append(oa.name)
        canoe_info[f"{nm}_{sd}"] = dict(hinge=[round(hx, 3), round(hz, 3)], keel=round(zb, 3), tail=[round(tail_x, 3), round(tail_z, 3)])

# ================================================================== PYLON FLAP FAIRING (moving pylon tail)
pyl_info = {}
for sd, sg in (('L', 1), ('R', -1)):
    pyl = bpy.data.objects.get(f"PYL_Pylon_{sd}")
    flap = bpy.data.objects.get(f"WING_Flap_{sd}")
    if pyl is None or flap is None: continue
    for m in list(pyl.modifiers):
        if m.name == "FlapSplit": pyl.modifiers.remove(m)
    vl.update()
    hx, hz = flap_pivot(3.556)
    def boxVF(x0, x1, y0, y1, z0, z1):
        V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        return V, F
    bl0, bl1 = sorted((sg*3.20, sg*3.92))
    # cutter: everything of the pylon aft of the vertical through the hinge
    V, F = boxVF(bl0, bl1, hx, 12.5, 2.9, 4.2)
    cme = bpy.data.meshes.new(f"CUTF_PylonTail_{sd}"); cme.from_pydata(V, [], F); cme.update(); cme.materials.append(M_CUT)
    cut = bpy.data.objects.new(f"CUTF_PylonTail_{sd}", cme); C_CUTWD.objects.link(cut); cut.display_type = 'WIRE'; cut.hide_render = True
    # moving part: pylon tail inset 2 mm on both sides (no coplanar faces as it rotates)
    xin0, xin1 = sorted((sg*3.403, sg*3.709))
    V2, F2 = boxVF(xin0, xin1, hx+0.0005, 12.5, 2.9, 4.2)
    ime = bpy.data.meshes.new("_tmp_pyl_in"); ime.from_pydata(V2, [], F2); ime.update()
    icut = bpy.data.objects.new("_tmp_pyl_in", ime); scn.collection.objects.link(icut)
    tmp = bpy.data.objects.new("_tmp_pyl", pyl.data); scn.collection.objects.link(tmp); tmp.matrix_world = pyl.matrix_world
    bmod = tmp.modifiers.new("X", 'BOOLEAN'); bmod.operation = 'INTERSECT'; bmod.solver = SOLVER; bmod.object = icut
    vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); me.transform(pyl.matrix_world)
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.objects.remove(icut, do_unlink=True); bpy.data.meshes.remove(ime)
    org = Matrix.Translation(Vector((sg*3.556, hx, hz)))
    me.transform(org.inverted()); me.name = f"PYL_FlapFairing_{sd}"
    o = bpy.data.objects.new(f"PYL_FlapFairing_{sd}", me); o.matrix_world = org; C_CTRL.objects.link(o); o["tag"] = TAG
    o.parent = flap; o.matrix_parent_inverse = flap.matrix_world.inverted()
    o["detail"] = ("Aft end of the pylon fairing behind the flap hinge, moving with the flap ('flap canoe' photo: the pylon tail rotates "
                   "down with the flap; the single flap actuator is exposed there). Split on the vertical through the hinge - INFERRED")
    made.append(o.name)
    b = pyl.modifiers.new("FlapSplit", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER; b.object = cut
    pyl_info[sd] = dict(hinge=[round(hx, 3), round(hz, 3)], verts=len(me.vertices))

# ================================================================== LE DE-ICE BOOTS
def boot_ring(b, side):
    """LE strip at BL b: upper u<=BOOT_U[0], lower u<=BOOT_U[1], offset outward (2D normal in the section plane)"""
    S = sec(b)
    U = [u for u in cos_u(44)]
    uu = [u for u in U if u < BOOT_U[0]]+[BOOT_U[0]]
    ul = [u for u in U if 0 < u < BOOT_U[1]]+[BOOT_U[1]]
    xu_, zu_ = sec_pts(S, uu[::-1], 1); xl_, zl_ = sec_pts(S, ul, -1)
    P = list(zip(xu_, zu_))+list(zip(xl_, zl_))           # upper aft-end -> LE -> lower aft-end
    out = []; inn = []
    for i, (x, z) in enumerate(P):
        a = P[max(i-1, 0)]; c = P[min(i+1, len(P)-1)]
        tx, tz = c[0]-a[0], c[1]-a[1]; L = math.hypot(tx, tz) or 1e-9
        nx, nz = tz/L, -tx/L                               # left normal of the upper->lower direction = outward (forward)
        out.append(Vector((side*b, x+nx*BOOT_PROUD, z+nz*BOOT_PROUD)))
        inn.append(Vector((side*b, x-nx*0.004, z-nz*0.004)))
    # taper the proud height to zero at the chordwise ends (feathered edges)
    for j in (0, len(P)-1):
        out[j] = Vector((side*b, P[j][0], P[j][1]))+(out[j]-Vector((side*b, P[j][0], P[j][1])))*0.25
    return out+inn[::-1]
boot_info = {}
for sd, sg in (('L', 1), ('R', -1)):
    mb = MB()
    for (b0, b1) in BOOT_SEGS:
        ST_ = [0.981, 1.05, 1.15, 1.25, 1.35, 1.45, 1.55, 1.664, 1.8, 2.0, 2.25, 2.5, 2.75, 3.0, 3.25, 3.45, 3.559, 3.7, 3.85,
               3.97, BL_LEK]
        bb = BL_LEK
        while bb+0.28 < BL_TIPS-0.05:
            bb = round(bb+0.28, 3); ST_.append(bb)
        ST_.append(BL_TIPS)
        sts = sorted(set([b0, b1]+[v for v in ST_ if b0+0.02 < v < b1-0.02]))
        rings = [boot_ring(b, sg) for b in sts]
        V, F = loop_tube(rings, True, True); mb.add(V, F, M_BOOT)
    o = mb.build(f"WING_DeiceBoot_{sd}", [C_DET], sharp=60)
    o["detail"] = ("Pneumatic LE de-icer boots (TMJ Structures 5.2.3: LE parts 1-5 rib 4..24, all with boots; Ice&Rain: cycle OSW,OSS,"
                   "ISS,MSS,ISW). Span BL 1.36-9.18 with joints at rib 8 (BL EST), the pylon, rib 12 and rib 18 (joint visible in the "
                   "top view); chordwise extent 7 % upper / 11 % lower EST; 2 mm proud")
    made.append(o.name); boot_info[sd] = len(o.data.vertices)

# ================================================================== WINGTIP NAV / STROBE LIGHTS
tip_info = {}
def tip_z(b, y):
    S = sec(min(b, BL_TIP-0.001)); y = min(max(y, S['le']+0.002), S['te']-0.002); return z_cam(S, y)
for sd, sg in (('L', 1), ('R', -1)):
    mb = MB()
    b, y, (ax, ay, az) = TIP_BASE; cb = Vector((sg*b, y, tip_z(b, y)))
    V, F = ellipsoid(cb, ax, ay, az); mb.add(V, F, M_BASE)
    b, y, (ax, ay, az) = TIP_DOME; c = Vector((sg*b, y, tip_z(b, y)))
    V, F = ellipsoid(c, ax, ay, az); mb.add(V, F, M_LENS_W)
    b, y, (ax, ay, az) = TIP_FILTER; cf = Vector((sg*b, y, tip_z(b, y)))
    V, F = ellipsoid(cf, ax, ay, az); mb.add(V, F, M_LENS_RED if sd == 'L' else M_LENS_GRN)
    y0, y1, r = TIP_TUBE
    mb.add(*cylinder(Vector((sg*TIP_DOME[0], y0, c.z)), Vector((sg*TIP_DOME[0], y1, c.z)), r, n=12), M_BASE)
    o = mb.build(f"LIGHT_WingTip_{sd}", [C_MISC], origin=Matrix.Translation(c))
    o["detail"] = (("Red" if sd == 'L' else "Green")+" navigation light + white strobe in a common housing at the wingtip "
                   "(TMJ Lights 19/20, Fig. 37/39). RH close-up (solved camera, ~7 px/cm): one compact unit on the outermost "
                   "point - dark elliptical base STA 11.03-11.15, clear dome 11.04-11.11 with the lamp assembly inside. Coloured "
                   "filter inside the dome = INF (HNA LH photo shows red at the tip). Sizes EST +-5 mm")
    made.append(o.name); tip_info[sd] = [round(v, 3) for v in c]

# ================================================================== STATIC WICKS
for sd, sg in (('L', 1), ('R', -1)):
    mb = MB()
    for b in WICKS_BL:
        S = sec(b); xs, zs = sec_pts(S, [0.90, 1.0], 1); xs2, zs2 = sec_pts(S, [0.90, 1.0], -1)
        p_te = Vector((sg*b, 0.5*(xs[1]+xs2[1]), 0.5*(zs[1]+zs2[1])))
        dv = Vector((0, 0.5*(xs[1]+xs2[1]-xs[0]-xs2[0]), 0.5*(zs[1]+zs2[1]-zs[0]-zs2[0]))).normalized()   # chord direction at the TE
        p0 = p_te-dv*0.03; p1 = p_te+dv*0.02; p2 = p_te+dv*WICK_L
        mb.add(*cylinder(p0, p1, 0.0045, 0.0040, n=10), M_WICK)                 # holder clamped on the TE
        mb.add(*cylinder(p1, p2, WICK_R[0], WICK_R[1], n=8), M_WICK)            # discharger rod
        mb.add(*cylinder(p2, p2+dv*0.010, WICK_R[1], 0.0006, n=8), M_WICK)      # tip
    o = mb.build(f"WING_StaticWicks_{sd}", [C_DET], sharp=60)
    o["detail"] = ("static dischargers on the outer TE at BL 9.23 / 9.83 (aileron) / 10.28 (fixed TE) / 10.47 (tip corner); RH "
                   "close-up with solved camera (+-2 cm), length 0.155 m aft of the TE, chordwise (droop not resolvable)")
    made.append(o.name)

# ================================================================== GRAVITY FUEL FILLER CAPS
for sd, sg in (('L', 1), ('R', -1)):
    b, x, r = FUEL_CAP; S = sec(b); z = z_surf(S, x, 1)
    n = Vector((0, -slope_surf(S, x, 1), 1)).normalized(); c = Vector((sg*b, x, z))
    mb = MB()
    mb.add(*cylinder(c-n*0.002, c+n*0.0012, r, n=32), M_CAP)
    mb.add(*cylinder(c+n*0.0010, c+n*0.0020, r*0.35, n=16), M_BASE)
    o = mb.build(f"WING_FuelCap_{sd}", [C_DET], origin=Matrix.Translation(c))
    o["detail"] = ("Gravity refuel filler cap (lockable) on the inner tank (TMJ Fuel 1 + Fig. 14); position from the Hainan top-view "
                   "photo (homography on the wing planform, both wings) - EST +-0.2 m")
    made.append(o.name)

lc_root = vl.layer_collection
def find_lc(name, root=lc_root):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
lc = find_lc("CUT_WingDet")
if lc: lc.hide_viewport = True
bpy.ops.wm.save_mainfile()
result = {"made": made, "canoes": canoe_info, "pylon": pyl_info, "boots_verts": boot_info, "tips": tip_info}
