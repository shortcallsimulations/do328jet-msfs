# DO328JET  -  FLIGHT COMPARTMENT PASS 2 (2026-10-06).  Pipeline step 14b: run after build_cockpit.py (step 14); re-run
# whenever step 14 is re-run.  From a bpy.app.timers callback (~40 s).  Data + sources: cockpit2_geom.py; helpers geo_lib.py.
# Replaces these v1 objects (same names): CKPT_Seat_L/R, CKPT_SideConsole_L/R, CKPT_Tiller, CKPT_StepStowage, CKPT_StbyCompass;
# deletes CKPT_StowageBox_L/R and CKPT_ObserverSeat_Stowed/_Deployed (now CKPT_StowageLid_L, console trays, CKPT_Observer*).
# Adds: side-wall furnishing (CB panels, crew-mask niches + masks, cup holders, hand microphones, document boxes), flashlight,
# console fwd unit, observer seat (mount / pan / back, animated 'seat_observer'), step-stowage door (animated
# 'door_step_stowage') + contents + placards, pedestal aft box with the document pocket, overhead grille panel + CB heads,
# compass + centre-post placards, sun visors + rails, rudder-pedal cranks, galley service-door inner lining + EXIT sign.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
TAG = "cockpit2_v1"; made = []; checks = {}; warn = []; T0 = time.time()
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
G = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G)
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
C_CK = bpy.data.collections['INT_Cockpit']
def coll(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent.children.get(c.name) is None: parent.children.link(c)
    return c
C_CUT = coll("CUT_Cockpit2", bpy.data.collections['CUTTERS'])
C_DOORS = bpy.data.collections['EXT_Doors']; C_CABF = bpy.data.collections.get('INT_Furnishing') or C_CK
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for o in list(C_CUT.objects): kill(o)
for n in ("CKPT_Seat_L", "CKPT_Seat_R", "CKPT_SideConsole_L", "CKPT_SideConsole_R", "CKPT_StowageBox_L", "CKPT_StowageBox_R",
          "CKPT_Tiller", "CKPT_StepStowage", "CKPT_StbyCompass", "CKPT_ObserverSeat_Stowed", "CKPT_ObserverSeat_Deployed"):
    o = bpy.data.objects.get(n)
    if o: kill(o)
for a in [a for a in bpy.data.actions if a.users == 0]: bpy.data.actions.remove(a)
vl.update()
def M_(name, rgba=None, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None and rgba: m = mat(name, rgba, metal, rough)
    return m
M_LIN = M_("M_CkLiner"); M_PAN = M_("M_CkPanel"); M_CARP = M_("M_CkCarpet"); M_SEAT = M_("M_CkSeat"); M_SFR = M_("M_CkSeatFrame")
M_MET = M_("M_CkMetal"); M_UNIT = M_("M_CkUnit"); M_PLAC = M_("M_CkPlacard"); M_WARN = M_("M_CkWarn"); M_LEV = M_("M_CkLever")
M_KNOB = M_("M_CkKnob"); M_YEL = M_("M_CkYellow"); M_RACK = M_("M_CkRack")
M_BELT = M_("M_SeatBelt", (0.12, 0.12, 0.14, 1), 0.0, 0.8); M_CHR = M_("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
M_DARK = M_("M_GripDark", (0.10, 0.10, 0.11, 1)); M_RED = M_("M_HandleRed", (0.75, 0.06, 0.05, 1))
M_BLK = M_("M_BlackPlastic", (0.03, 0.03, 0.035, 1)); M_HARN = M_("M_MaskHarness", (0.62, 0.70, 0.10, 1), 0.0, 0.6)
M_RUB = M_("M_MaskRubber", (0.06, 0.06, 0.07, 1), 0.0, 0.7); M_VIS = M_("M_CkVisor", (0.10, 0.12, 0.10, 0.55), 0.0, 0.1)
M_BLUEP = M_("M_PlacardBlue", (0.15, 0.30, 0.65, 1)); M_EXTG = M_("M_ExtinguisherRed", (0.72, 0.05, 0.04, 1), 0.2, 0.4)
M_BOOK = [M_("M_Manual_%d" % k, c) for k, c in enumerate([(0.10, 0.20, 0.55, 1), (0.85, 0.75, 0.15, 1), (0.10, 0.45, 0.20, 1), (0.75, 0.75, 0.72, 1)])]
M_CLIN = M_("M_CabLiner", (0.86, 0.85, 0.80, 1))
if M_VIS: M_VIS.diffuse_color = (0.10, 0.12, 0.10, 0.55)
def build(mb, name, colls=None, origin=None, detail=None, sharp=35):
    o = mb.build(name, colls or [C_CK], sharp=sharp, origin=origin)
    if detail: o["detail"] = detail
    return o
MO = lambda x, y, z: Matrix.Translation((x, y, z))
FL = G['FL']; WK = G['WALK']
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ------------------------------------------------------------------ cockpit lining law (as build_cockpit: FUS_Body sections, 0.07 inset)
FBM = bpy.data.objects['FUS_Body'].data
_SEC = {}
def section(y):
    key = round(y, 4)
    if key in _SEC: return _SEC[key]
    bm = bmesh.new(); bm.from_mesh(FBM)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    P = P+[Vector((-p.x, p.y, p.z)) for p in P]
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    A = sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P)
    A = [(a-2*math.pi, r_) for a, r_ in A[-3:]]+A+[(a+2*math.pi, r_) for a, r_ in A[:3]]
    xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
    def rf(phi):
        for i in range(1, len(xs)):
            if phi <= xs[i]:
                t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
        return rs[-1]
    _SEC[key] = (zc, rf); return _SEC[key]
INSET = KG['LINER_INSET']
def skin_pt(y, phi, inset=0.0):
    zc, rf = section(y); r = rf(phi)-inset; return (r*math.sin(phi), zc+r*math.cos(phi))
def liner_pt(y, phi): return skin_pt(y, phi, INSET)
def phi_z(y, z, side=1):
    lo, hi = math.radians(3), math.radians(178)
    for _ in range(50):
        mid = 0.5*(lo+hi)
        if liner_pt(y, side*mid)[1] > z: lo = mid
        else: hi = mid
    return side*0.5*(lo+hi)
def phi_x(y, x):
    s = 1 if x >= 0 else -1; lo, hi = 0.0, math.radians(89)
    for _ in range(50):
        mid = 0.5*(lo+hi)
        if abs(liner_pt(y, s*mid)[0]) < abs(x): lo = mid
        else: hi = mid
    return s*0.5*(lo+hi)
def liner_x(y, z): return liner_pt(y, phi_z(y, z, 1))[0]
def liner_z(y, x): return liner_pt(y, phi_x(y, x))[1]
def wall(y, z, s, off=0.0):
    """point on the lining (side s) at (STA y, WL z), its inward normal and the up tangent; off = inward offset"""
    ph = phi_z(y, z, s); x, zz = liner_pt(y, ph); zc = section(y)[0]
    n = Vector((-x, 0.0, zc-zz)); n.normalize()
    up = n.cross(EY) if s > 0 else EY.cross(n)
    if up.z < 0: up = -up
    up.normalize(); p = Vector((x, y, zz))+n*off
    return p, n, up

# ================================================================== 1. SIDE CONSOLES (forward part, stowage box, document box)
CS = G['CONSOLE']
def con_poly(y, s, inset=0.0, z0=None, z1=None):
    z0 = FL if z0 is None else z0; z1 = CS['top'] if z1 is None else z1
    xi = CS['x_in']+inset; xo_t = liner_x(y, CS['top'])-0.004-inset; xo_b = liner_x(y, FL+0.002)-0.004-inset
    xo0 = xo_b+(xo_t-xo_b)*(z0-FL)/(CS['top']-FL); xo1 = xo_b+(xo_t-xo_b)*(z1-FL)/(CS['top']-FL)
    return [(s*xi, z0), (s*xo0, z0), (s*xo1, z1), (s*xi, z1)]
def con_loft(y0, y1, s, **kw):
    n = max(int((y1-y0)/0.05), 2); ys = [y0+(y1-y0)*k/n for k in range(n+1)]
    return close_loft([[(x, y, z) for (x, z) in con_poly(y, s, **kw)] for y in ys])
for s, tag in ((1, 'L'), (-1, 'R')):
    o = MB().add(con_loft(CS['y0'], CS['y1'], s, z0=FL+0.001), M_LIN).build("CKPT_SideConsole_"+tag, [C_CK], sharp=30)
    o.data.materials.append(M_DARK)
    cuts = []
    d0, d1 = CS['doc_y']; w = CS['wall']
    V, F = con_loft(d0+w, d1-w, s, inset=w, z0=CS['doc_floor'], z1=CS['top']+0.05); cuts.append(cutter("cut_doc", (V, F), 1))
    if s < 0:                                                      # F/O box: open tray (photo n255ds)
        b0, b1 = CS['box_y']
        V, F = con_loft(b0+w, b1-w, s, inset=w, z0=CS['tray_floor'], z1=CS['top']+0.05); cuts.append(cutter("cut_tray", (V, F), 1))
    apply_bools(o, cuts)
    o["detail"] = ("Side console %s (TMJ Fig. 2 plan inner face BL %+.2f, STA %.2f-%.2f, top WL %.2f): forward part, %s stowage box STA "
                   "%.2f-%.2f, open document box with dividers aft (TMJ Fig. 5) STA %.2f-%.2f, floor WL %.2f - depths ESTIMATED" %
                   (tag, s*CS['x_in'], CS['y0'], CS['y1'], CS['top'], 'captain' if s > 0 else 'F/O (open tray)', CS['box_y'][0],
                    CS['box_y'][1], CS['doc_y'][0], CS['doc_y'][1], CS['doc_floor']))
    mb = MB()                                                      # document-box dividers
    for yd in CS['dividers']:
        P = con_poly(yd, s, inset=w+0.001, z0=CS['doc_floor'], z1=CS['top']-0.03)
        mb.add(prism_y(P, yd-0.004, yd+0.004), M_LIN)
    build(mb, "CKPT_DocBoxDividers_"+tag, detail="Dividers of the aft document box (TMJ Fig. 5 photo) - ESTIMATED")
# captain's stowage-box lid (LH, closed) with finger hole + label strip; flashlight in its clip on the box front  [F30] [LG64]
b0, b1 = CS['box_y']; LD = G['LID']; mb = MB()
zl0 = CS['top']+0.0005; zl1 = zl0+LD['t']                          # lid clear of the lining's tumblehome above the console
xl_o = min(liner_x(y, zl1+0.003) for y in (b0, (b0+b1)/2, b1))-0.012
P = [(CS['x_in']+0.006, zl0), (xl_o, zl0), (xl_o, zl1), (CS['x_in']+0.006, zl1)]
mb.add(prism_y(P, b0+0.004, b1-0.004), M_LIN)
xf_ = CS['x_in']+0.035; yf_ = b1-0.045
mb.add(pillow(ellipse((xf_, yf_), LD['finger'][0]/2, LD['finger'][1]/2, 20), 0.002, 0.0, lambda a, b, c: Vector((a, b, zl1+c-0.001))), M_DARK)
mb.add(bx(CS['x_in']+0.02, CS['x_in']+0.035, b0+0.03, b1-0.08, zl1, zl1+0.0015), M_PLAC)
lid = build(mb, "CKPT_StowageLid_L", origin=MO(xl_o, (b0+b1)/2, zl0),
            detail="Captain's stowage box lid (TMJ Fig. 2 / Fig. 64 photo: hinged lid with a finger hole aft of the tiller), hinge on the "
                   "outboard edge (origin) - sizes ESTIMATED")
FLs = G['FLASHLIGHT']; mb = MB(); xc = CS['x_in']-FLs['head_r']-0.004
mb.add(bx(CS['x_in']-0.012, CS['x_in'], FLs['y']-0.03, FLs['y']+0.03, FLs['z0']+0.02, FLs['z0']+0.10), M_UNIT)        # clip
mb.add(cyl((xc, FLs['y'], FLs['z0']), (xc, FLs['y'], FLs['z0']+FLs['len']-0.04), FLs['r'], 16), M_BLK)
mb.add(cyl((xc, FLs['y'], FLs['z0']+FLs['len']-0.04), (xc, FLs['y'], FLs['z0']+FLs['len']), FLs['head_r'], 16), M_BLK)
mb.add(cyl((xc, FLs['y'], FLs['z0']+FLs['len']), (xc, FLs['y'], FLs['z0']+FLs['len']+0.002), FLs['head_r']-0.004, 16), M_CHR)
mb.add(bx(CS['x_in']-0.002, CS['x_in'], FLs['y']+0.05, FLs['y']+0.10, FLs['z0']+0.02, FLs['z0']+0.07), M_PLAC)       # placard
build(mb, "CKPT_Flashlight_L", detail="Flashlight in its clip at the captain's stowage box (TMJ 7.2.4 / Fig. 30: one on the LH console) "
      "with its placard - position on the box ESTIMATED")
# tiller  [LG64]
TI = G['TILLER']; b0v = Vector((TI['x'], TI['y'], CS['top'])); mb = MB()
mb.add(cyl(b0v, b0v+EZ*TI['base_h'], TI['base_r'], 24), M_UNIT)
gd = Vector((0.40, 0.92, 0.0)).normalized()                       # grip runs aft-outboard (photo)
pts = [b0v+EZ*0.010, b0v+EZ*TI['neck'], b0v+EZ*(TI['neck']+0.020)+gd*0.018, b0v+EZ*(TI['neck']+0.030)+gd*0.050,
       b0v+EZ*(TI['neck']+0.028)+gd*0.085, b0v+EZ*(TI['neck']+0.022)+gd*0.105]
mb.add(tube(pts, TI['grip_r'], 14), M_UNIT, True)
mb.add(cyl(pts[-1]-gd*0.006, pts[-1]+gd*0.014, TI['grip_r']+0.003, 14), M_UNIT, True)
top = b0v+EZ*(TI['neck']+0.022)
mb.add(cyl(top, top+EZ*0.020, TI['button_r'], 12), M_BLK)                                                              # pedal disconnect
for k in range(9):                                                                                                      # steering scale arc
    a = math.radians(-60+15*k); c = b0v+Vector((math.sin(a)*0.060, -math.cos(a)*0.060, 0.0))
    mb.add(box(c+EZ*0.0012, (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), EZ, 0.008, 0.004, 0.0012), M_PLAC)
mb.add(bx(CS['x_in']+0.008, TI['x']-0.006, TI['y']+0.06, TI['y']+0.11, CS['top'], CS['top']+0.0015), M_PLAC)
build(mb, "CKPT_Tiller", origin=MO(*b0v), detail="Nose-wheel steering handle (TMJ LG Fig. 64 photo, FCOM: LH side console, pedal disconnect "
      "button on the tiller): round base, curved grip, placards. Origin on the base - steering rotation about local Z. Sizes ESTIMATED")
FU = G['FWD_UNIT']; mb = MB()
fx0 = FU['x'][0]; fx1 = min(FU['x'][1], min(liner_x(y, CS['top']+FU['h']+0.003) for y in FU['y'])-0.008)
rbox(mb, ((fx0+fx1)/2, (FU['y'][0]+FU['y'][1])/2, CS['top']+0.0005+FU['h']/2), EX, EY, EZ, (fx1-fx0)/2,
     (FU['y'][1]-FU['y'][0])/2, FU['h']/2, M_PAN, r=0.006)
kc = Vector((fx0+0.028, (FU['y'][0]+FU['y'][1])/2, CS['top']+0.0005+FU['h']))
mb.add(cyl(kc, kc+EZ*0.022, 0.014, 18), M_BLK)
mb.add(bx(fx1-0.030, fx1-0.014, FU['y'][0]+0.018, FU['y'][0]+0.034, CS['top']+FU['h'], CS['top']+FU['h']+0.018), M_KNOB)
build(mb, "CKPT_ConsoleFwdUnit_L", detail="Small unit with a knob and a switch at the LH console's forward end (TMJ LG Fig. 64 photo) - "
      "function not identified, size ESTIMATED")

# ================================================================== 2. SIDE-WALL FURNISHING  [F5] [OX] [PH]
MN = G['MASK_NICHE']; CU = G['CUPS']; SC = G['SW_CB']; HM = G['HAND_MIC']
def arch(w, h, r, n=10):
    P = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2-r)]
    for k in range(1, n):
        a = math.pi*k/n; P.append((r*math.cos(a), h/2-r+r*math.sin(a)))
    P.append((-w/2, h/2-r)); return P
for s, tag in ((1, 'L'), (-1, 'R')):
    # crew-mask niche (arched pod) + mask inside
    ym = (MN['y'][0]+MN['y'][1])/2; zm = (MN['z'][0]+MN['z'][1])/2; p, n, up = wall(ym, zm, s)
    w_ = MN['y'][1]-MN['y'][0]; h_ = MN['z'][1]-MN['z'][0]
    fm = lambda a, b, c, p=p, n=n, up=up: p+EY*a+up*b+n*c
    mb = MB()
    mb.add(plate_hole(arch(w_, h_, w_/2), arch(w_-0.03, h_-0.03, w_/2-0.015), MN['depth']+0.004, lambda a, b, c: fm(a, b, c-0.004), n=48), M_LIN)
    mb.add(pillow(arch(w_-0.028, h_-0.028, w_/2-0.014), 0.004, 0.0, lambda a, b, c: fm(a, b, c-0.004)), M_UNIT)
    build(mb, "CKPT_MaskNiche_"+tag, detail="Arched niche on the side wall below the side window (TMJ Fig. 5 / Fig. 64 photos); taken as the "
          "crew oxygen-mask stowage (TMJ Oxygen Fig. 13: masks at the side walls outboard of the seats' aft end) - identification INFERRED, "
          "size ESTIMATED")
    mb = MB()
    mb.add(pillow(ellipse((0.0, -0.010), 0.046, 0.058, 28), 0.060, 0.022, lambda a, b, c: fm(a, b, 0.004+c)), M_RUB, True)
    rbox(mb, fm(0.0, -0.075, 0.040), EY, up, n, 0.026, 0.020, 0.018, M_BLK, r=0.006)                                  # regulator
    mb.add(cyl(fm(0.0, -0.068, 0.058), fm(0.0, -0.068, 0.066), 0.012, 16), M_BLK)                                    # control knob
    ring = [fm(0.060*math.cos(t), 0.035+0.045*math.sin(t), 0.030) for t in [2*math.pi*k/24 for k in range(25)]]
    mb.add(tube(ring, 0.006, 8), M_HARN, True)                                                                        # inflatable harness
    mb.add(tube([fm(0.0, -0.095, 0.035), fm(0.012, -0.112, 0.030), fm(0.0, -0.120, 0.020)], 0.007, 8), M_BLK)       # hose
    build(mb, "CKPT_CrewMask_"+tag, detail="Quick-donning crew oxygen mask with inflatable harness and demand regulator (TMJ Oxygen Fig. 8 / "
          "13), stowed in the niche - shape ESTIMATED")
    # cup holders (axis-aligned box on the wall, 2 cup wells)
    y0c, y1c = CU['y']; z0c, z1c = CU['z']
    xw = min(liner_x(y, z) for y in (y0c, y1c) for z in (z0c, z1c))+0.004
    pod = MB().add(bx(s*xw, s*(xw-CU['depth']), y0c, y1c, z0c, z1c), M_LIN).build("CKPT_CupHolder_"+tag, [C_CK], sharp=30)
    pod.data.materials.append(M_DARK)
    cc = []
    for k in (0, 1):
        yc = y0c+(y1c-y0c)*(0.27+0.46*k); xc = s*(xw-CU['depth']/2-0.004)
        V, F = cyl((xc, yc, z0c+0.012), (xc, yc, z1c+0.02), CU['r'], 24); cc.append(cutter("cut_cup", (V, F), 1))
    apply_bools(pod, cc)
    pod["detail"] = "Cup holders below the side window, aft (TMJ Fig. 5 photo: recess with two cups) - size ESTIMATED"
    # side-wall circuit-breaker panel
    ym = (SC['y'][0]+SC['y'][1])/2; zm = (SC['z'][0]+SC['z'][1])/2; p, n, up = wall(ym, zm, s)
    w_ = SC['y'][1]-SC['y'][0]; h_ = SC['z'][1]-SC['z'][0]; mb = MB()
    rbox(mb, p+n*(SC['proud']/2-0.002), EY, up, n, w_/2, h_/2, SC['proud']/2+0.002, M_PAN, r=0.006)
    for i in range(SC['cols']):
        for j in range(SC['rows']):
            a = -w_/2+0.022+(w_-0.044)*i/max(SC['cols']-1, 1); b = -h_/2+0.030+(h_-0.060)*j/max(SC['rows']-1, 1)
            c0 = p+EY*a+up*b+n*SC['proud']
            mb.add(cyl(c0, c0+n*0.010, 0.0055, 12), M_BLK)
            if (i+3*j) % 7 == 0: mb.add(cyl(c0+n*0.0005, c0+n*0.004, 0.0075, 12), M_KNOB)
            mb.add(box(c0+up*0.012+n*0.0003, EY, up, n, 0.012, 0.0025, 0.0004), M_PLAC)
    build(mb, "CKPT_SideCBPanel_"+tag, detail="%s circuit-breaker panel on the side wall at the aft end above the document box (FCOM E&F p5, "
          "TMJ Fig. 5 photo: %d columns visible) - %d x %d breakers, size ESTIMATED" % (tag, SC['cols'], SC['cols'], SC['rows']))
    # hand microphone with coiled cord (photo n255ds: RH only - no LH one seen)
    if s > 0: continue
    p, n, up = wall(HM['y'], HM['z'], s); mb = MB()
    rbox(mb, p+n*0.016, EY, up, n, 0.022, 0.030, 0.016, M_BLK, r=0.005)                                             # holder
    rbox(mb, p+n*0.040-up*0.012, EY, up, n, 0.026, 0.048, 0.017, M_BLK, r=0.012, smooth=True)                        # mic
    mb.add(cyl(p+n*0.040-up*0.012+EY*0.026, p+n*0.040-up*0.012+EY*0.031, 0.007, 10), M_DARK)                        # PTT
    c0 = p+n*0.040-up*0.062; c1 = Vector((c0.x, c0.y+0.02, CS['top']+0.03))
    mb.add(helix(c0, c1-c0, 0.009, 0.008, (c1-c0).length, rw=0.0022, n=6, seg=10), M_BLK)
    build(mb, "CKPT_HandMic_"+tag, detail="Hand microphone in its holder with coiled cord on the RH side wall (photo n255ds_wide; no LH one "
          "seen in any photo) - ESTIMATED")

# ================================================================== 3. CREW SEATS  [F3]
SE = G['SEAT']; R_ = math.radians(SE['recline']); sR, cR = math.sin(R_), math.cos(R_)
for s, tag in ((1, 'L'), (-1, 'R')):
    xs = s*SE['x']; yf = SE['front']; mb = MB()
    W = lambda u, v, w: Vector((xs+u, yf+v, FL+w))
    v0, v1 = SE['base_v']                                                                                     # base / pedestal
    rbox(mb, W(0, (v0+v1)/2, SE['base_top']/2+0.02), EX, EY, EZ, SE['base_hw'], (v1-v0)/2, SE['base_top']/2-0.02, M_SFR, r=0.012)
    for u in (-SE['base_hw']+0.01, SE['base_hw']-0.01):
        mb.add(bx(xs+u-0.004, xs+u+0.004, yf+v0+0.02, yf+v1-0.02, FL+0.04, FL+0.18), M_MET)
    PC = fillet(ccw(SE['cush']), [0.02, 0.02, 0.03, 0.06, 0.03], 4)
    mb.add(pillow(resample(PC, 40), 2*SE['cush_hw'], 0.035, lambda a, b, c: W(-SE['cush_hw']+c, a, b)), M_SEAT, True)
    PT = fillet(ccw(SE['thigh']), [0.02, 0.02, 0.025, 0.03, 0.02], 3)
    for sg in (-1, 1):                                                                                         # sprung thigh pads
        u0, u1 = SE['thigh_hw']
        mb.add(pillow(resample(PT, 30), u1-u0, 0.025, lambda a, b, c, sg=sg, u0=u0: W(sg*(u0+c) if sg > 0 else -(u0+c), a, b)), M_SEAT, True)
    bv, bw = SE['back_base']; L = SE['back_len']
    PB = fillet(ccw([(-0.230, -0.04), (0.230, -0.04), (0.240, 0.40), (0.235, 0.56), (0.180, 0.62), (0.180, L), (-0.180, L),
                     (-0.180, 0.62), (-0.235, 0.56), (-0.240, 0.40)]), [0.03, 0.03, 0, 0.05, 0.04, 0.05, 0.05, 0.04, 0.05, 0], 5)
    PB = resample(PB, 80); t0, t1 = SE['back_t']
    tb = lambda b: t0+(t1-t0)*min(max(b/L, 0.0), 1.0)
    D = Vector((0, sR, cR)); N = Vector((0, cR, -sR))
    bmap = lambda cf: (lambda a, b, c: W(a, bv, bw)+D*b+N*cf(b, c)+Vector((0, -0, 0)))
    mb.add(pillow(PB, 0.10, 0.03, bmap(lambda b, c: c*tb(b)/0.10)), M_SEAT, True)
    PH = fillet(ccw([(-0.150, 0.60), (0.150, 0.60), (0.150, L-0.035), (-0.150, L-0.035)]), 0.04, 4)
    mb.add(pillow(PH, 0.012, 0.005, bmap(lambda b, c: c-0.010)), M_SEAT, True)                                # head pad
    PL = fillet(ccw([(-0.170, 0.10), (0.170, 0.10), (0.170, 0.30), (-0.170, 0.30)]), 0.04, 4)
    mb.add(pillow(PL, 0.016, 0.006, bmap(lambda b, c: c-0.014)), M_SEAT, True)                                # lumbar
    for pu in (-0.085, 0.085):                                                                                 # harness guides at the top
        ring = [W(pu, bv, bw)+D*(L-0.012+0.030*math.sin(t))+N*(tb(L)*0.5+0.035*math.cos(t))+EX*0 for t in [math.pi*k/12 for k in range(13)]]
        mb.add(tube(ring, 0.010, 8), M_SFR)
    PV = fillet(ccw([(-0.17, 0.18), (0.17, 0.18), (0.17, 0.50), (-0.17, 0.50)]), 0.05, 4)                     # life-vest pouch (rear)
    mb.add(pillow(PV, 0.045, 0.015, bmap(lambda b, c: tb(b)-0.002+c)), M_SEAT, True)
    for su in (-1, 1):                                                                                         # armrests on posts
        ua = su*SE['arm_u']; a0, a1 = SE['arm_v']; w0, w1 = SE['arm_w']
        PA = fillet(ccw([(a0, w0), (a1, w0), (a1, w1), (a0, w1)]), [0.02, 0.01, 0.01, 0.02], 3)
        mb.add(pillow(PA, 2*SE['arm_hw'], 0.012, lambda a, b, c, ua=ua: W(ua-SE['arm_hw']+c, a, b)), M_SEAT, True)
        mb.add(tube([W(ua, a1-0.02, w0+0.005), W(ua, a1+0.02, w0-0.06), W(ua, bv+0.02, bw+0.03)], 0.013, 10), M_SFR)
    # inertia-reel harness: shoulder straps down the back, lap belts, crotch strap, rotary buckle
    bk = W(0, 0.22, 0.322)
    def strap(pts, wd=0.042):
        for A, B in zip(pts[:-1], pts[1:]):
            ax = (B-A).normalized(); ay = EZ.cross(ax) if abs(ax.z) < 0.9 else EX.cross(ax); ay.normalize(); az = ax.cross(ay)
            mb.add(box((A+B)/2, ax, ay, az, (B-A).length/2+0.003, wd/2, 0.0018), M_BELT)
    for pu in (-0.085, 0.085):
        top = W(pu, bv, bw)+D*(L-0.03)+N*(-0.012)
        mid = W(pu*0.8, bv, bw)+D*0.30+N*(-0.035)
        strap([top, W(pu, bv, bw)+D*0.55+N*(-0.022), mid, bk+Vector((pu*0.35, 0.03, 0.01))])
    for su in (-1, 1):
        strap([W(su*0.205, 0.44, 0.300), W(su*0.12, 0.33, 0.315), bk+Vector((su*0.035, 0, 0))])
    strap([W(0, 0.06, 0.290), W(0, 0.14, 0.312), bk-Vector((0, 0.035, 0))], 0.038)
    mb.add(cyl(bk, bk+EZ*0.014, 0.040, 24), M_CHR); mb.add(cyl(bk+EZ*0.014, bk+EZ*0.020, 0.022, 16), M_BLK)
    # controls: recline + fore/aft levers (front of the pan), vertical-movement handle (side), inertia-reel lock lever
    mb.add(tube([W(s*0.18, 0.06, 0.215), W(s*0.20, 0.00, 0.205), W(s*0.20, -0.04, 0.200)], 0.008, 8), M_LEV)
    mb.add(tube([W(0.0, 0.10, 0.205), W(0.0, 0.04, 0.200), W(0.0, 0.00, 0.205)], 0.007, 8), M_LEV)
    mb.add(tube([W(-s*SE['base_hw'], 0.30, 0.150), W(-s*(SE['base_hw']+0.03), 0.28, 0.165), W(-s*(SE['base_hw']+0.03), 0.20, 0.17)], 0.008, 8), M_LEV)
    mb.add(cyl(W(s*0.235, 0.40, 0.255), W(s*0.235, 0.40, 0.280), 0.018, 14), M_BLK)
    build(mb, "CKPT_Seat_"+tag, origin=MO(xs, (KG['SEAT']['base_y'][0]+KG['SEAT']['base_y'][1])/2, FL),
          detail="Crew seat (TMJ Fig. 3 / FCOM p6): pedestal on angled tracks, cushion with two sprung thigh pads, tall back with head "
                 "section, lumbar cushion and two harness guides on top, life-vest pouch on the back, two folding armrests on posts, "
                 "inertia-reel shoulder harness + lap belts + crotch strap to a rotary buckle, recline / fore-aft / vertical levers and "
                 "the inertia-reel lock. Position from the TMJ plan; heights ESTIMATED (design eye)")

# ================================================================== 4. OBSERVER SEAT  [F4]
OB = G['OBS']; xw = OB['x_wall']; xr = OB['rack_x']; PN = OB['pan']; BK = OB['back']; MT = OB['mount']; HP = OB['hinge_plate']
mb = MB(); my0, my1 = MT['y']; zm0, zm1 = MT['z']
rbox(mb, Vector((xr-MT['proud']/2+0.0005, (my0+my1)/2, (zm0+zm1)/2)), EX, EY, EZ, MT['proud']/2, (my1-my0)/2, (zm1-zm0)/2, M_LIN, r=0.004)
xf = xr-MT['proud']
mb.add(bx(xf-0.001, xf+0.001, my0+0.010, my1-0.010, zm1-0.060, zm1-0.015), M_RED)                                   # red area
tri = [(my0+0.008, zm1-0.064), (my1-0.008, zm1-0.064), ((my0+my1)/2, zm1-0.012)]                                      # triangle trigger
mb.add(close_loft([[(xf-0.001, a, b) for a, b in tri], [(xf-0.006, a, b) for a, b in tri]]), M_MET)
mb.add(bx(xr-0.0115, xr-0.0005, PN['y'][0]+0.015, PN['y'][1]-0.015, HP['z'][0], HP['z'][1]), M_MET)                 # pan hinge plate
build(mb, "CKPT_ObserverMount", detail="Observer-seat wall fittings on the LH rack face: pan hinge plate below the pan hinge and the lock console "
      "aft of the pan with the red painted area and the triangle trigger (FCOM p8: 'the red area ... is concealed by the triangle "
      "shaped trigger' when the pan is locked up) - layout INFERRED, sizes ESTIMATED")
# pan (built deployed; origin on the hinge; stowed = rot Y -90, hanging down against the wall)
py0, py1 = PN['y']; hz = PN['hinge_z']; mb = MB()
PP = fillet(ccw([(0.0, py0), (-PN['w'], py0), (-PN['w'], py1), (0.0, py1)]), [0.004, 0.03, 0.03, 0.004], 4)
mb.add(pillow(PP, PN['t'], 0.018, lambda a, b, c: Vector((xw+a, b, hz+c))), M_SEAT, True)
for yy in (py0+0.035, py1-0.035):                                     # two pin fittings on the free edge, lanyards along the edge
    mb.add(cyl((xw-PN['w']+0.012, yy, hz+0.020), (xw-PN['w']-0.010, yy, hz+0.020), 0.007, 10), M_MET)
    mb.add(helix(Vector((xw-PN['w']-0.006, yy, hz+0.034)), (0, 1 if yy < (py0+py1)/2 else -1, 0), 0.005, 0.006, 0.07, rw=0.0013, n=6), M_MET)
mb.add(cyl((xw, py0+0.01, hz), (xw, py1-0.01, hz), 0.009, 12), M_MET)                                                # hinge (on the axis)
for sg in (-1, 1):
    yb = (py0+py1)/2+sg*0.10
    mb.add(box(Vector((xw-PN['w']*0.55, yb, hz+PN['t']+0.002)), EX, EY, EZ, 0.17, 0.021, 0.0018), M_BELT)
pan = build(mb, "CKPT_ObserverPan", origin=MO(xw, (py0+py1)/2, hz))
# back (built deployed across the passage; origin on the vertical hinge; stowed = rot Z +90, flat against the wall, rear face out)
hy = BK['hinge_y']; z0b = BK['z0']; mb = MB()
PBk = fillet(ccw([(0.0, z0b), (-BK['w'], z0b), (-BK['w'], z0b+BK['h']), (0.0, z0b+BK['h'])]), [0.01, 0.03, 0.04, 0.01], 4)
mb.add(pillow(PBk, BK['t'], 0.02, lambda a, b, c: Vector((xw+a, hy+c, b))), M_SEAT, True)
rbox(mb, Vector((xw-BK['w']*0.78, hy+0.035, z0b+BK['h']+0.03)), EX, EY, EZ, 0.045, 0.032, 0.030, M_UNIT, r=0.006)    # inertia reel
strapP = [Vector((xw-BK['w']*0.78, hy-0.004, z0b+BK['h'])), Vector((xw-BK['w']*0.55, hy-0.006, z0b+0.30)), Vector((xw-BK['w']*0.25, hy-0.006, z0b+0.04))]
for A, B in zip(strapP[:-1], strapP[1:]):
    ax = (B-A).normalized(); mb.add(box((A+B)/2, ax, EX, ax.cross(EX).normalized(), (B-A).length/2, 0.021, 0.0018), M_BELT)
mb.add(cyl((xw, hy, z0b+0.04), (xw, hy, z0b+BK['h']-0.04), 0.009, 12), M_MET)                                        # hinge (on the axis)
mb.add(bx(xw-BK['w']+0.06, xw-0.12, hy+BK['t'], hy+BK['t']+0.0015, z0b+BK['h']-0.16, z0b+BK['h']-0.10), M_BLUEP)     # WARNING placard
for k, (zz, mm) in enumerate(((0.36, M_PLAC), (0.28, M_PLAC), (0.20, M_PLAC), (0.12, M_PLAC))):                     # equipment icons
    mb.add(bx(xw-0.16, xw-0.10, hy+BK['t'], hy+BK['t']+0.0015, z0b+zz, z0b+zz+0.06), mm)
mb.add(bx(xw-0.155, xw-0.105, hy+BK['t'], hy+BK['t']+0.002, z0b+0.04, z0b+0.09), M_WARN)
back = build(mb, "CKPT_ObserverBack", origin=MO(xw, hy, z0b))
for o in (pan, back):
    o.rotation_mode = 'XYZ'
    if o.animation_data: o.animation_data_clear()
def ss_(t): t = min(max(t, 0.0), 1.0); return t*t*(3-2*t)
for f in range(0, 101, 5):
    pan.rotation_euler = (0, math.radians(-90)*(1-ss_(f/50.0)), 0); back.rotation_euler = (0, 0, math.radians(90)*(1-ss_((f-50)/50.0)))
    pan.keyframe_insert('rotation_euler', frame=f); back.keyframe_insert('rotation_euler', frame=f)
for o, nm in ((pan, "seat_observer_CKPT_ObserverPan"), (back, "seat_observer_CKPT_ObserverBack")):
    a_old = bpy.data.actions.get(nm)
    if a_old and a_old != o.animation_data.action: bpy.data.actions.remove(a_old)
    o.animation_data.action.name = nm; o["anim"] = "seat_observer"; o["anim_seconds"] = 4.0
pan["detail"] = ("Observer seat pan (TMJ Fig. 4: cushion on a frame, two pin fittings on lanyards; FCOM p7/8: foldable, mounted at the LH side "
                 "of the entrance, 'move the seat pan up into the lock'). Origin on the wall hinge, rotate about local Y: -90 = stowed "
                 "(hanging), 0 = deployed (top 0.49 above the passage floor). Within the LH rack span. Sizes ESTIMATED")
back["detail"] = ("Observer seat back (TMJ Fig. 4: back panel with the inertia reel on top and the shoulder strap; FCOM: 'swing the backrest "
                  "aftward into the lock'). Origin on its vertical wall hinge, rotate about local Z: +90 = stowed flat against the LH wall "
                  "(rear face showing the WARNING placard - photo 'cockpit mx' - and equipment placards - photo 'sitting sideways'), 0 = "
                  "deployed across the passage. Hinge type INFERRED, sizes ESTIMATED")
pan["anim_note"] = back["anim_note"] = "seat_observer 0-100: 0 stowed; 0-50 pan swings up into the lock; 50-100 back swings aft (FCOM p8 order)"
scn.frame_set(0)
OM = OB['mask']; mb = MB()
rbox(mb, Vector((xr-OM['proud']/2+0.0005, (OM['y'][0]+OM['y'][1])/2, (OM['z'][0]+OM['z'][1])/2)), EX, EY, EZ, OM['proud']/2,
     (OM['y'][1]-OM['y'][0])/2, (OM['z'][1]-OM['z'][0])/2, M_LIN, r=0.008)
mb.add(bx(xr-OM['proud']-0.0005, xr-OM['proud']+0.0005, OM['y'][0]+0.02, OM['y'][1]-0.02, OM['z'][1]-0.035, OM['z'][1]-0.015), M_PLAC)
build(mb, "CKPT_ObserverMaskBox", detail="Observer's quick-donning mask stowage (TMJ Oxygen Fig. 13: 'CREW MASK (OBSERVER)' at the observer "
      "seat) on the LH passage wall above the stowed back - position INFERRED, size ESTIMATED")

# ================================================================== 5. STEP STOWAGE (box, fold-down door, contents)  [F31]
ST = G['STEP']; x0, x1 = ST['x']; y0, y1 = ST['y']; z0 = ST['z0']; zt = ST['top']; w = ST['wall']
o = MB().add(bx(x0, x1, y0, y1, z0+0.001, zt-0.008), M_LIN).build("CKPT_StepStowage", [C_CK], sharp=30)
o.data.materials.append(M_UNIT)
apply_bools(o, [cutter("cut_step", bx(x0+w, x1-w, y0+w, y1+0.05, z0+w, zt-0.008-w), 1)])
mb = MB(); mb.add(bx(x0-0.002, x1+0.002, y0, y1+0.002, zt-0.008, zt), M_CARP)
build(mb, "CKPT_StepStowageTop", detail="Carpeted top of the step stowage (the step from the passage to the raised floor)")
o["detail"] = ("Flight-compartment step stowage = TMJ Fig. 2 'Emergency Equipment Stowage Box' (TMJ 7.2.5: portable fire extinguisher; Fig. 31 "
               "photo: extinguisher strapped inside, PBE cartons, fold-down front). Size from the plan, height INFERRED")
mb = MB(); dt = ST['door_t']                                                            # world coords, closed
mb.add(bx(x0+0.004, x1-0.004, y1, y1+dt, z0+0.004, zt-0.010), M_LIN)
for k, xx in enumerate((-0.085, -0.025, 0.035)):
    mb.add(bx(xx, xx+0.05, y1+dt, y1+dt+0.0015, z0+0.050, z0+0.100), M_PLAC)              # flashlight / extinguisher / axe placards
mb.add(cyl((x1-0.035, y1+dt, zt-0.035), (x1-0.035, y1+dt+ST['latch'], zt-0.035), 0.011, 14), M_CHR)   # round (flush) latch
door = build(mb, "CKPT_StepStowageDoor", origin=MO(0.0, y1+dt, z0+0.003))
door.rotation_mode = 'XYZ'
if door.animation_data: door.animation_data_clear()
for f in range(0, 101, 10):
    door.rotation_euler = (math.radians(-ST['open_deg'])*ss_(f/100.0), 0, 0); door.keyframe_insert('rotation_euler', frame=f)
door.rotation_euler = (0, 0, 0)
nm = "door_step_stowage_CKPT_StepStowageDoor"; a_old = bpy.data.actions.get(nm)
if a_old and a_old != door.animation_data.action: bpy.data.actions.remove(a_old)
door.animation_data.action.name = nm; door["anim"] = "door_step_stowage"; door["anim_seconds"] = 1.5
door["detail"] = ("Fold-down front of the step stowage (TMJ Fig. 31) with the flashlight / fire-extinguisher / axe placards and a round latch "
                  "(photo 'flight attendant and flight deck jumpseat'); origin on the bottom hinge, rotate about local X (-%d = open)" % ST['open_deg'])
scn.frame_set(0)
mb = MB()
mb.add(cyl((x0+0.016, (y0+y1)/2-0.005, z0+0.050), (x0+0.016+0.17, (y0+y1)/2-0.005, z0+0.050), 0.036, 20), M_EXTG)
mb.add(cyl((x0+0.186, (y0+y1)/2-0.005, z0+0.050), (x0+0.210, (y0+y1)/2-0.005, z0+0.050), 0.016, 12), M_BLK)
for xx in (x0+0.05, x0+0.14):
    ring = [Vector((xx, (y0+y1)/2-0.005+0.039*math.cos(t), z0+0.050+0.039*math.sin(t))) for t in [2*math.pi*k/16 for k in range(17)]]
    mb.add(tube(ring, 0.004, 6), M_BLK)
mb.add(bx(x1-0.060, x1-0.014, y0+0.02, y1-0.03, z0+w, z0+0.115), M_PLAC)
build(mb, "CKPT_StepStowageContents", detail="Contents of the step stowage (TMJ Fig. 31 photo): fire extinguisher in its straps, PBE carton - ESTIMATED")

# ================================================================== 6. PEDESTAL AFT BOX + DOCUMENT POCKET  [PH]
PA = G['PED_AFT']; ya0, ya1 = PA['y']; hw = PA['hw']; mb = MB()
rbox(mb, Vector((0, (ya0+ya1)/2, (FL+0.001+PA['top'])/2)), EX, EY, EZ, hw, (ya1-ya0)/2, (PA['top']-FL-0.001)/2, M_PAN, r=0.008)
for sg in (-1, 1):
    mb.add(bx(sg*0.055-0.035, sg*0.055+0.035, ya1-0.045, ya1-0.012, PA['top'], PA['top']+0.0015), M_PLAC)           # NO STEP
build(mb, "CKPT_PedestalAft", detail="Deeper aft end of the centre pedestal with two NO STEP placards on its top (photo 'cockpit mx') - ESTIMATED")
q0, q1 = PA['pocket_y']; zq0, zq1 = PA['pocket_z']
pk = MB().add(bx(-hw+0.02, hw-0.02, q0, q1, zq0, zq1), M_PAN).build("CKPT_DocPocket", [C_CK], sharp=30)
pk.data.materials.append(M_DARK)
apply_bools(pk, [cutter("cut_pocket", bx(-hw+0.03, hw-0.03, q0+0.006, q1-0.008, zq0+0.008, zq1+0.05), 1)])
pk["detail"] = "Open document pocket on the aft face of the pedestal (photos 'cockpit mx', 'n255ds_wide') - size ESTIMATED"
mb = MB(); xx = -hw+0.034
for k, (th, hh) in enumerate(((0.012, 0.20), (0.008, 0.18), (0.016, 0.21), (0.010, 0.17))):
    mb.add(bx(xx, xx+0.20 if k % 2 == 0 else xx+0.19, q0+0.008+k*0.010, q0+0.008+k*0.010+th*0.8, zq0+0.008, zq0+0.008+hh), M_BOOK[k])
fx = hw-0.055; fy = (q0+q1)/2
mb.add(cyl((fx, fy, zq0+0.01), (fx, fy, zq0+0.17), 0.016, 14), M_BLK); mb.add(cyl((fx, fy, zq0+0.17), (fx, fy, zq0+0.21), 0.022, 14), M_BLK)
build(mb, "CKPT_DocPocketContents", detail="Manuals / checklists and a flashlight in the pedestal pocket (photo 'cockpit mx')")

# ================================================================== 7. OVERHEAD: grille panel + CB heads  [PH vid_overhead_cb]
OH = KG['OVERHEAD']; GR = G['GRILLE']
def oh_face(y, hw_, depth): return liner_z(y, hw_)-0.003-depth
n = max(int((GR['y'][1]-GR['y'][0])/0.02), 8); rings = []
for k in range(n+1):
    y = GR['y'][0]+(GR['y'][1]-GR['y'][0])*k/n; hw_ = GR['hw']; zs = liner_z(y, hw_)-0.003; zf = zs-GR['depth']
    rings.append([(-hw_, y, zf), (hw_, y, zf), (hw_, y, zs), (hw_*0.5, y, liner_z(y, hw_*0.5)-0.003), (0.0, y, liner_z(y, 0.0)-0.003),
                  (-hw_*0.5, y, liner_z(y, hw_*0.5)-0.003), (-hw_, y, zs)])
mb = MB().add(close_loft(rings), M_PAN)
gy0, gy1 = GR['gy']
for k, (gx0, gx1) in enumerate(GR['grilles']):
    zf0 = oh_face(gy0, GR['hw'], GR['depth']); zf1 = oh_face(gy1, GR['hw'], GR['depth'])
    zf = lambda y: zf0+(zf1-zf0)*(y-gy0)/(gy1-gy0)
    mm = M_LIN if k == 1 else M_BLK
    mb.add(bx(gx0, gx1, gy0, gy1, min(zf0, zf1)-0.004, min(zf0, zf1)-0.001), mm)
    ny = int((gy1-gy0)/0.012)
    for j in range(ny+1):
        yy = gy0+(gy1-gy0)*j/ny; mb.add(bx(gx0+0.004, gx1-0.004, yy-0.0015, yy+0.0015, zf(yy)-0.010, zf(yy)-0.004), mm)
    mb.add(bx((gx0+gx1)/2-0.0015, (gx0+gx1)/2+0.0015, gy0, gy1, min(zf0, zf1)-0.011, min(zf0, zf1)-0.004), mm)
build(mb, "CKPT_OverheadGrille", detail="Grille panel between the overhead CB panel and the crew hatch with three louvred grilles, the centre one "
      "light (the author's video frame 'vid_overhead_cb') - STA %.2f-%.2f, sizes ESTIMATED" % GR['y'])
CB = G['CB_ROWS']; mb = MB()
white = {0: (7, 10, 11, 12, 13, 14, 15, 16, 26, 27), 1: (0, 3, 26, 27), 2: (12, 23, 25, 26), 3: (4,), 4: (10, 18, 27)}
yellow = {3: (4,), 4: (20,)}
for i, yr in enumerate(CB['y']):
    zf = oh_face(yr, OH['half_w'], OH['depth']*0.6)
    for j in range(CB['n']):
        xx = CB['x'][0]+(CB['x'][1]-CB['x'][0])*j/(CB['n']-1); c0 = Vector((xx, yr, zf))
        mb.add(cyl(c0, c0-EZ*CB['h'], CB['r'], 12), M_BLK)
        if j in white.get(i, ()): mb.add(cyl(c0-EZ*0.0005, c0-EZ*0.004, CB['r']+0.0025, 12), M_KNOB)
        if j in yellow.get(i, ()): mb.add(cyl(c0-EZ*0.0005, c0-EZ*0.004, CB['r']+0.0025, 12), M_YEL)
    mb.add(bx(CB['x'][0]-0.02, CB['x'][1]+0.02, yr+0.011, yr+0.014, zf-0.0012, zf-0.0002), M_PLAC)
build(mb, "CKPT_OverheadCBs", detail="Overhead circuit breakers: 5 rows x 28 with white / yellow collars as in the author's video frame "
      "'vid_overhead_cb' (pattern approximate) on the v1 CB panel face")

# ================================================================== 8. COMPASS + CENTRE-POST PLACARDS  [PH]
CP = G['COMPASS']; zc_ = liner_z(CP['y'], 0.0); mb = MB()
c0 = Vector((0.0, CP['y'], zc_-CP['drop']))
mb.add(bx(-0.012, 0.012, CP['y']-0.012, CP['y']+0.012, c0.z+0.02, zc_+0.004), M_BLK)                                   # bracket
mb.add(cyl(c0-EY*CP['d']/2, c0+EY*CP['d']/2, CP['r'], 28), M_BLK)
mb.add(cyl(c0+EY*CP['d']/2, c0+EY*(CP['d']/2+0.003), CP['r']-0.008, 28), M_KNOB)                                       # dial window
mb.add(cyl(c0-EY*(CP['d']/2+0.012), c0-EY*CP['d']/2, 0.010, 12), M_BLK)                                                 # adjuster
build(mb, "CKPT_StbyCompass", detail="Standby magnetic compass hanging from the overhead front on the windshield centre post, dial facing aft "
      "(photos 'davis_panel_crt', 'vid_glareshield') - size ESTIMATED")
mb = MB()
for (yp, wp, hp), mm in zip(G['POST_PLACARDS'], (M_YEL, M_PLAC)):
    za = liner_z(yp-0.01, 0.0); zb = liner_z(yp+0.01, 0.0); tng = Vector((0, 0.02, zb-za)).normalized(); nrm = Vector((0, -tng.z, tng.y))
    if nrm.z > 0: nrm = -nrm
    pc = Vector((0.0, yp, liner_z(yp, 0.0)))+nrm*0.004
    mb.add(box(pc, EX, tng, nrm, wp/2, hp/2, 0.004), M_UNIT); mb.add(box(pc+nrm*0.0045, EX, tng, nrm, wp/2-0.006, hp/2-0.006, 0.0006), mm)
build(mb, "CKPT_PostPlacards", detail="Compass deviation-card holder and a placard on the centre post below the compass (photo 'davis_panel_crt') "
      "- sizes ESTIMATED")

# ================================================================== 9. SUN-VISOR RAILS  [VIS] [photo 'cockpit pilot view']
# Rails on the windshield-frame posts as seen from the seat: for each point along the windshield side edge the ray from the
# pilot's eye is swept outboard from the glass until it meets the post (lining / reveal) = visible window edge; the rail centre
# sits edge_off beyond it.  The visor plates are not visible in any photo -> not modelled.
CKG = {}; exec(open(SCR+r"\cockpit_geom.py", encoding="utf-8").read(), CKG)
VI = G['VISOR']; WS = CKG['WS']; wy = CKG['ws_y']
def bvh_of(names):
    d_ = bpy.context.evaluated_depsgraph_get(); V = []; F = []; tagv = []
    for nm_ in names:
        o = bpy.data.objects.get(nm_)
        if o is None: continue
        oe = o.evaluated_get(d_); me = oe.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]; F += [tuple(b+i for i in p.vertices) for p in me.polygons]; tagv += [nm_]*len(me.polygons)
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), tagv
def ws_n(x, z, s):
    h = 0.01; fx = (wy(x+h, z)-wy(x-h, z))/(2*h); fz = (wy(x, z+h)-wy(x, z-h))/(2*h)
    return Vector((-s*fx, 1.0, -fz)).normalized()
xc_w = sum(p[0] for p in WS)/len(WS); zc_w = sum(p[1] for p in WS)/len(WS)
for s, tag in ((1, 'L'), (-1, 'R')):
    BV, TG = bvh_of(["CKPT_Liner", "CKPT_Reveal_Windshield_"+tag, "CKPT_Reveal_SideWin_"+tag, "GLASS_Cockpit", "CKPT_Overhead", "CKPT_Glareshield"])
    eye = Vector((s*VI['eye'][0], VI['eye'][1], VI['eye'][2])); Cw = Vector((s*xc_w, wy(xc_w, zc_w), zc_w))
    def edge(e, t):
        (xa, za), (xb, zb) = (WS[1], WS[2]) if e == 'out' else (WS[0], WS[3])
        x = xa+(xb-xa)*t; z = za+(zb-za)*t; return Vector((s*x, wy(x, z), z))
    POST = ("CKPT_Liner", "CKPT_Reveal_Windshield_"+tag, "CKPT_Reveal_SideWin_"+tag)
    def post_hit(Q):
        """first hit from the eye towards Q if it is on the post (lining / reveals); None for glass, misses or other parts"""
        h = BV.ray_cast(eye, (Q-eye).normalized(), 3.0)
        if h[0] is None or TG[h[2]] not in POST: return None
        return h
    mb = MB(); nrail = 0; miss = 0
    for e, spans in (('out', VI['out']), ('ctr', VI['ctr'])):
        for (t0, t1) in spans:
            P = []
            for k in range(13):
                t = t0+(t1-t0)*k/12; E = edge(e, t)
                tg = (edge(e, min(t+0.01, 1.0))-edge(e, max(t-0.01, 0.0))).normalized(); ng = ws_n(abs(E.x), E.z, s)
                u = tg.cross(ng); u = (u-ng*u.dot(ng)).normalized()
                if u.dot(Cw-E) > 0: u = -u                                    # u: away from the window centre (onto the post)
                lo = -0.03; hi = None
                for k2 in range(1, 31):                                       # first post hit outboard of the glass edge
                    dlt = -0.03+0.007*k2
                    if post_hit(E+u*dlt) is not None: hi = dlt; lo = dlt-0.007; break
                if hi is None: miss += 1; continue
                for _ in range(20):
                    mid = 0.5*(lo+hi)
                    if post_hit(E+u*mid) is None: lo = mid
                    else: hi = mid
                h0 = post_hit(E+u*hi); h1 = None; dd = 0.0
                for _ in range(40):                                           # walk along the post until edge_off from the edge
                    dd += 0.002; h1 = post_hit(E+u*(hi+dd))
                    if h1 is None or (h1[0]-h0[0]).length >= VI['edge_off']: break
                if h1 is None: miss += 1; continue
                nf = h1[1].normalized()
                if nf.dot(eye-h1[0]) < 0: nf = -nf
                P.append((h1[0], nf))
            if len(P) < 3: continue
            nrail += 1
            # straight rail: least-squares line through the hits, lifted onto the outermost hit along the mean normal
            import numpy as np
            A_ = np.array([tuple(p_) for p_, _ in P]); c_ = A_.mean(axis=0); _, _, vt = np.linalg.svd(A_-c_)
            dl = Vector(tuple(vt[0])); nm_ = Vector((0, 0, 0))
            for _, n_ in P: nm_ += n_
            nm_ = (nm_-dl*nm_.dot(dl)).normalized(); cc = Vector(tuple(c_))
            ts = [(p_-cc).dot(dl) for p_, _ in P]; lift = max((p_-cc).dot(nm_) for p_, _ in P)
            a0 = cc+dl*min(ts)+nm_*lift; a1 = cc+dl*max(ts)+nm_*lift
            P = [(a0+(a1-a0)*(k/6.0), nm_) for k in range(7)]
            for (pa, na), (pb, nb) in zip(P[:-1], P[1:]):
                d = pb-pa; Ls = d.length
                if Ls < 1e-4: continue
                d.normalize(); nn = (na+nb).normalized(); acr = d.cross(nn).normalized(); nn = acr.cross(d).normalized()
                if nn.dot(na) < 0: nn = -nn
                c = (pa+pb)/2
                mb.add(box(c+nn*(VI['t']/2+0.0005), d, acr, nn, Ls/2+0.0008, VI['w']/2, VI['t']/2), M_UNIT)            # rail body
                mb.add(box(c+nn*(VI['t']+0.0008), d, acr, nn, Ls/2+0.0008, VI['strip_w']/2, 0.0004), M_DARK)           # slotted strip
                ns = max(int(Ls/VI['slot']), 1)
                for i in range(ns):
                    mb.add(box(pa+d*(Ls*(i+0.5)/ns)+nn*(VI['t']+0.0014), d, acr, nn, 0.0022, VI['strip_w']/2-0.0025, 0.0003), M_PLAC)
            for (pe, ne), sg in ((P[0], -1), (P[-1], 1)):                                                            # end stops
                d = (P[1][0]-P[0][0]).normalized() if sg < 0 else (P[-1][0]-P[-2][0]).normalized(); acr = d.cross(ne).normalized()
                mb.add(box(pe+d*sg*0.004+ne*(VI['t']/2+0.0025), d, acr, ne, 0.006, VI['w']/2, VI['t']/2+0.002), M_UNIT)
    if nrail:
        build(mb, "CKPT_SunVisorRails_"+tag, detail="Sun-visor rails (FCOM E&F: 'two moveable color-toned sun-visors are attached to each windshield "
              "frame ... the visor slides along a rail'): perforated rails on the windshield-frame posts next to the glass edge as in the "
              "photo 'cockpit pilot view' - two in line on the A-post, one on the upper centre post. Visor plates not seen in any photo -> "
              "not modelled. Lengths from the photo, ESTIMATED")
    checks['visor_rails_'+tag] = (nrail, miss)

# ================================================================== 10. RUDDER-PEDAL ADJUST CRANKS  [FC]
CR = G['CRANK']
for s, tag in ((1, 'L'), (-1, 'R')):
    xc = s*KG['COL_X']; mb = MB(); hc = Vector((xc, CR['y'], CR['z']))
    mb.add(cyl(hc-EY*0.012, hc+EY*0.010, 0.014, 14), M_MET)
    arm_end = hc+Vector((0, 0.010, -CR['arm']))
    mb.add(tube([hc+EY*0.010, arm_end], 0.006, 8), M_MET)
    mb.add(cyl(arm_end, arm_end+EY*0.035, CR['knob_r'], 12), M_LEV)
    build(mb, "CKPT_PedalCrank_"+tag, origin=MO(*hc), detail="Rudder-pedal adjustment crank between the pedals (TMJ Flight Controls 2.2: 'crank "
          "handle ... located between the associated pedals') - shape and position INFERRED")

# ================================================================== 11. GALLEY SERVICE DOOR inner lining + EXIT sign (cabin)  [galley photo, film SDROpein]
def surf_slab(P, c0, c1, fmap, NR=6, n=96):
    """closed slab over a curved surface: outline P (a, b) (star-shaped about its centroid), offsets c0 / c1 (numbers or
    f(a, b)) along the surface normal via fmap(a, b, c); front / back as homothetic rings toward the centre + a fan"""
    P = ccw(P); cu = sum(p[0] for p in P)/len(P); cv = sum(p[1] for p in P)/len(P); O = polar(P, (cu, cv), n)
    C0 = c0 if callable(c0) else (lambda a, b: c0); C1 = c1 if callable(c1) else (lambda a, b: c1)
    R = [[(cu+(a-cu)*(1-k/NR), cv+(b-cv)*(1-k/NR)) for (a, b) in O] for k in range(NR)]
    V = []; F = []
    for CC in (C1, C0):
        base = len(V)
        for ring in R:
            V += [fmap(a, b, CC(a, b)) for (a, b) in ring]
        V.append(fmap(cu, cv, CC(cu, cv))); ctr = len(V)-1; fr = []
        for k in range(NR-1):
            for j in range(n):
                a_, b_ = base+k*n+j, base+k*n+(j+1) % n; c_, d_ = base+(k+1)*n+(j+1) % n, base+(k+1)*n+j
                fr.append((a_, b_, c_, d_))
        for j in range(n): fr.append((base+(NR-1)*n+j, base+(NR-1)*n+(j+1) % n, ctr))
        F += fr if CC is C1 else [tuple(reversed(f)) for f in fr]
    b1 = (NR*n+1)
    for j in range(n): F.append((j, b1+j, b1+(j+1) % n, (j+1) % n))
    return V, F
def rrect(cu, cv, hw, hh, r):
    r = r if isinstance(r, (list, tuple)) else [r]*4
    return fillet(ccw([(cu-hw, cv-hh), (cu+hw, cv-hh), (cu+hw, cv+hh), (cu-hw, cv+hh)]), list(r), 4)
dr = bpy.data.objects.get("DOOR_Service_R")
if dr:
    SD = G['SVC_LINING']; cyc, czc = SD['c']
    scn.frame_set(0); vl.update(); dgv = bpy.context.evaluated_depsgraph_get()
    oe = dr.evaluated_get(dgv); me = oe.to_mesh(); Md = dr.matrix_world
    DBV = BVHTree.FromPolygons([Md @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
    _XI = {}
    def xi(y, z):
        """x of the door's inner face at (STA y, WL z) - closed door, ray from the cabin outward"""
        k = (round(y, 5), round(z, 5))
        if k not in _XI:
            r = DBV.ray_cast(Vector((-0.3, y, z)), Vector((-1, 0, 0)), 2.0)
            _XI[k] = r[0].x if r[0] is not None else DBV.find_nearest(Vector((-1.15, y, z)))[0].x
        return _XI[k]
    G0 = SD['gap']+SD['struct']
    fm = lambda a, b, c: Vector((xi(a, b)+G0+c, a, b))                           # RH door: inboard = +x; c = 0 = lining back
    T = SD['t']; mb = MB(); RR = rrect(cyc, czc, SD['hw'], SD['hh'], SD['r'])
    mb.add(surf_slab(RR, 0.0, T, fm, NR=10, n=128), M_CLIN)                                                        # lining panel
    if SD['struct'] > 0:                                                                                           # door-structure rim
        mb.add(plate_hole(RR, offset_in(RR, SD['rim']), SD['struct']+0.0005, lambda a, b, c: fm(a, b, c-SD['struct']-0.0005), n=128), M_CLIN)
    HD = SD['hood']; hz0, hz1 = HD['z']                                                                            # hood at the top
    hc = lambda a, b: T+HD['c'][0]+(HD['c'][1]-HD['c'][0])*(b-hz0)/(hz1-hz0)
    mb.add(surf_slab(rrect(cyc, (hz0+hz1)/2, HD['hw'], (hz1-hz0)/2, [0.010, 0.010, HD['r'], HD['r']]), T-0.001, hc, fm, NR=4, n=64), M_CLIN)
    BR = SD['bar']                                                                                                 # bar under the hood
    pa_ = fm(cyc-BR['hw'], BR['z'], T+BR['c']); pb_ = fm(cyc+BR['hw'], BR['z'], T+BR['c'])
    mb.add(cyl(pa_, pb_, BR['r'], 12), M_UNIT)
    for yy in (cyc-BR['hw']+0.02, cyc+BR['hw']-0.02):
        mb.add(cyl(fm(yy, BR['z'], T-0.001), fm(yy, BR['z'], T+BR['c']), 0.006, 10), M_UNIT)
    for k in range(5):                                                                                             # red / white label
        yy = cyc-0.09+0.045*k; mb.add(box(fm(yy, BR['z'], T+BR['c']+BR['r']-0.001), EY, EZ, EX, 0.012, 0.004, 0.0012), M_RED)
    BXD = SD['box']; bz0, bz1 = BXD['z']                                                                           # lower raised box
    mb.add(surf_slab(rrect(cyc+(BXD['y'][0]+BXD['y'][1])/2, (bz0+bz1)/2, (BXD['y'][1]-BXD['y'][0])/2, (bz1-bz0)/2, 0.012), T-0.001, T+BXD['c'], fm, NR=4, n=64), M_CLIN)
    for (dy, wp, hp) in SD['plac']:                                                                                # instruction placards
        mb.add(surf_slab(rrect(cyc+dy, SD['plac_z'], wp/2, hp/2, 0.008), T+BXD['c']-0.0005, T+BXD['c']+0.0008, fm, NR=1, n=24), M_PLAC)
    KN = SD['knob']; kb = fm(cyc+KN['dy'], KN['z'][0], T+KN['c']); mb.add(cyl(kb, kb+EZ*(KN['z'][1]-KN['z'][0]), KN['r'], 14), M_BLK)
    OP = SD['open_pl']; oz0, oz1 = OP['z']                                                                         # OFFEN / OPEN placard
    mb.add(surf_slab(rrect(cyc+OP['dy'], (oz0+oz1)/2, OP['w']/2, (oz1-oz0)/2, 0.004), T-0.0005, T+0.0008, fm, NR=1, n=24), M_PLAC)
    for zz in (oz0+0.017, oz1-0.017):
        mb.add(surf_slab(rrect(cyc+OP['dy'], zz, OP['w']/2-0.008, 0.0065, 0.001), T+0.0006, T+0.0012, fm, NR=1, n=16), M_RED)
    AR = SD['arrow']; az0, az1 = AR['z']                                                                           # red arrow (up)
    mb.add(surf_slab(rrect(cyc+AR['dy'], (az0+az1-AR['head'])/2, AR['w']/2, (az1-AR['head']-az0)/2, 0.001), T-0.0005, T+0.0008, fm, NR=1, n=16), M_RED)
    mb.add(surf_slab([(cyc+AR['dy']-AR['head']*0.45, az1-AR['head']), (cyc+AR['dy']+AR['head']*0.45, az1-AR['head']), (cyc+AR['dy'], az1)],
                     T-0.0005, T+0.0008, fm, NR=1, n=24), M_RED)
    LV = SD['lever']                                                                                               # handle lever at the arrow base
    la = fm(cyc+LV['dy'][0], LV['z'], T+LV['c']); lb_ = fm(cyc+LV['dy'][1], LV['z'], T+LV['c'])
    mb.add(cyl(fm(cyc+LV['dy'][0], LV['z'], T-0.001), la, 0.016, 16), M_UNIT)                                      # pivot boss
    mb.add(cyl(la, lb_, LV['r'], 12), M_CHR); mb.add(cyl(lb_-EY*0.035, lb_+EY*0.006, LV['r']+0.003, 12), M_BLK)     # lever + grip
    RD = SD['round']                                                                                               # round placard
    mb.add(surf_slab(ellipse((cyc+RD['dy'], RD['z']), RD['r'], RD['r'], 28), T-0.0005, T+0.0008, fm, NR=2, n=28), M_RED)
    mb.add(surf_slab(ellipse((cyc+RD['dy'], RD['z']), RD['r']-0.006, RD['r']-0.006, 28), T+0.0008, T+0.0013, fm, NR=2, n=28), M_PLAC)
    dl = build(mb, "DOOR_Service_R_Lining", colls=[C_DOORS], detail="Inner lining of the galley service door on the door's inner face (recessed in "
               "the opening as in the author's galley photo; film SDROpein from inside): panel inside the TCDS clear opening, hood with a "
               "bar under it at the top, OFFEN/OPEN placard + red arrow pointing up on the forward side with the handle lever at its base "
               "(pulled UP to open), raised lower box with the PULL HANDLE AND PUSH DOOR / GRIFF ZIEHEN UND TUER DRUECKEN placards and a "
               "black grip, round placard. The bar across its lower third in the photo is the hinge arm (DOOR_ServiceArm_R, door_anim). "
               "Child of DOOR_Service_R - layout from the photo, sizes ESTIMATED")
    parent_keep(dl, dr)
    def cab_liner_x(y, z):                                                              # cabin lining law (cabin_geom LINER_INSET)
        lo, hi = math.radians(60), math.radians(178)
        for _ in range(50):
            mid = 0.5*(lo+hi); zc0, rf = section(y); r0 = rf(-mid); z0_ = zc0+r0*math.cos(mid)
            r = r0-CG['liner_inset'](z0_); zz = zc0+r*math.cos(mid)
            if zz > z: lo = mid
            else: hi = mid
        zc0, rf = section(y); r0 = rf(-mid); z0_ = zc0+r0*math.cos(mid); r = r0-CG['liner_inset'](z0_)
        return -r*math.sin(mid)
    SG = SD['sign']; ze = SG['z']; h_ = 0.01
    g0 = cab_liner_x(cyc, ze); gp = (cab_liner_x(cyc, ze+h_)-cab_liner_x(cyc, ze-h_))/(2*h_)
    Nn = Vector((1.0, 0.0, -gp)).normalized(); Tu = Vector((gp, 0.0, 1.0)).normalized()
    pe = Vector((g0, cyc, ze))+Nn*(SG['t']/2+0.002); mb = MB()
    rbox(mb, pe, EY, Tu, Nn, SG['hw'], SG['hh'], SG['t']/2, M_PLAC, r=0.006)
    mb.add(box(pe+Nn*(SG['t']/2+0.0004)-EY*0.07, EY, Tu, Nn, 0.045, 0.013, 0.0006), M_RED)                       # EXIT
    mb.add(box(pe+Nn*(SG['t']/2+0.0004)+EY*0.045, EY, Tu, Nn, 0.075, 0.011, 0.0006), M_RED)                      # AUSGANG
    build(mb, "CAB_SignExitService", colls=[C_CABF], detail="EXIT / AUSGANG sign on the lining above the galley service door (the author's galley "
          "photo) - size ESTIMATED")
else:
    warn.append("DOOR_Service_R not found")
vl.update()

# ================================================================== 12. CHECKS
dg = bpy.context.evaluated_depsgraph_get(); _B = {}
def obvh(o):
    if o.name in _B: return _B[o.name]
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    _B[o.name] = (BVHTree.FromPolygons(V, F), V); return _B[o.name]
def overlaps(A, B):
    out = {}
    for a in A:
        for b in B:
            if a is b or a is None or b is None or b.type != 'MESH': continue
            k = len(obvh(a)[0].overlap(obvh(b)[0]))
            if k: out[a.name+'/'+b.name] = k
    return out
OB_ = lambda *n: [bpy.data.objects[x] for x in n if bpy.data.objects.get(x)]
# designed contacts (mounted on / embedded 2-4 mm in their support, coplanar seats) - reported separately from real clashes
EXPECT = [("CKPT_OverheadCBs", "CKPT_Overhead"), ("CKPT_OverheadGrille", "CKPT_Liner"), ("CKPT_OverheadGrille", "CKPT_Overhead"),
          ("CKPT_MaskNiche_", "CKPT_Liner"), ("CKPT_SideCBPanel_", "CKPT_Liner"), ("CKPT_CupHolder_", "CKPT_Liner"),
          ("CKPT_HandMic_", "CKPT_Liner"), ("CKPT_StbyCompass", "CKPT_Overhead"), ("CKPT_StbyCompass", "CKPT_Liner"),
          ("CKPT_PostPlacards", "CKPT_Liner"), ("CKPT_PedestalAft", "CKPT_Pedestal"), ("CKPT_CrewMask_", "CKPT_MaskNiche_"),
          ("CKPT_DocBoxDividers_", "CKPT_SideConsole_"), ("CKPT_StepStowageContents", "CKPT_StepStowage"),
          ("CKPT_DocPocketContents", "CKPT_DocPocket"), ("CKPT_SunVisorRails_", "CKPT_Reveal_Windshield_"), ("CKPT_SunVisorRails_", "CKPT_Liner"), ("CKPT_SunVisorRails_", "CKPT_Reveal_SideWin_"),
          ("CKPT_Flashlight_L", "CKPT_SideConsole_L"), ("CKPT_Tiller", "CKPT_SideConsole_L"), ("CKPT_ConsoleFwdUnit_L", "CKPT_SideConsole_L"),
          ("CKPT_StepStowageTop", "CKPT_StepStowage"), ("CKPT_StepStowageDoor", "CKPT_StepStowage"), ("CKPT_PedalCrank_", "CKPT_Pedal"),
          ("CKPT_ObserverMount", "CKPT_Rack"), ("CKPT_ObserverMaskBox", "CKPT_Rack"), ("CKPT_StowageLid_L", "CKPT_SideConsole_L"),
          ("CKPT_CupHolder_", "CKPT_SideConsole_"), ("CKPT_SideCBPanel_", "CKPT_SideConsole_")]
def split_ov(d):
    exp = {}; bad = {}
    for k, v in d.items():
        a, b = k.split('/')
        (exp if any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in EXPECT) else bad)[k] = v
    return bad, exp
new = [bpy.data.objects[n] for n in made if bpy.data.objects.get(n)]
ck_all = [o for o in C_CK.objects if o.type == 'MESH' and o not in new]
NEWC = [o for o in new if o.name.startswith("CKPT_")]
b1, e1 = split_ov(overlaps(NEWC, ck_all+OB_("CAB_PartitionFwd", "FUS_Body")))
pairs = {}
for k, v in overlaps(NEWC, NEWC).items():
    a, b = k.split('/'); pairs['/'.join(sorted((a, b)))] = v
b2, e2 = split_ov(pairs)
checks['clash_vs_cockpit'] = b1; checks['clash_new_new'] = b2; checks['expected_contacts'] = sorted(list(e1)+list(e2))
checks['door_lining_closed'] = overlaps(OB_("DOOR_Service_R_Lining", "CAB_SignExitService"), OB_("DOOR_Service_R", "CAB_Liner", "CAB_Frames", "CAB_Galley", "CAB_GalleyFittings", "DOOR_ServiceArm_R", "DOOR_ServiceArmBracket_R", "CAB_LavShell"))
for f in (50, 100):
    scn.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for k in ("CKPT_ObserverPan", "CKPT_ObserverBack", "CKPT_StepStowageDoor", "DOOR_Service_R_Lining"): _B.pop(k, None)
    checks['anim_%d' % f] = split_ov(overlaps(OB_("CKPT_ObserverPan", "CKPT_ObserverBack", "CKPT_StepStowageDoor"),
                                     ck_all+OB_("CAB_PartitionFwd", "CKPT_ObserverMount", "CKPT_ObserverMaskBox", "CKPT_StepStowageContents",
                                                "CKPT_DocPocket", "CKPT_DocPocketContents", "CKPT_StepStowageTop")))[0]
scn.frame_set(100); vl.update(); dg = bpy.context.evaluated_depsgraph_get(); _B.clear()
checks['service_door_open_lining'] = overlaps(OB_("DOOR_Service_R_Lining"), OB_("FUS_Body", "CAB_Liner", "CAB_Galley", "CAB_LavShell"))
scn.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get(); _B.clear()
bkV = obvh(bpy.data.objects["CKPT_ObserverBack"])[1]
checks['passage_clear_with_observer_stowed'] = round(min(v.x for v in bkV)-KG['RACK_R_X'], 3)
sV = obvh(bpy.data.objects["CKPT_Seat_L"])[1]
checks['seat_back_top_wl'] = round(max(v.z for v in sV), 3)
checks['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks, "warn": warn}
