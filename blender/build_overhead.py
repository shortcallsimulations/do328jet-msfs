# DO328JET  -  OVERHEAD PANEL v2.1 (systems pass 1: lettering, live ELECTRIC panel; v2 cockpit pass 2, 2026-10-07).  Pipeline step 14c.
# v2.1: legends are the handout lettering (legend_lib.py); switch-light housings black with a white painted outline; ELECTRIC
#       panel silk-screen lettering + bus mimic lines (oh_art.py); panels in oh_sys.SYS_PANELS get lit legend twins (_Lit, own node), invisible
#       click spots (_Click / _GuardClick / _LeverClick, own node), animation props (anim_clip / anim_kind / anim_keys -> msfs_export.py)
#       and the DC voltmeter gauge screens (_Screen, material M_OH_DCV_Screen -> VCockpit texture $OH_DCV).
# Data + sources: oh_geom.py.  v2 changes (the author, 2026-10-07):
#   * "the overhead panel as a whole shouldn't be 'sunken in' to the ceiling like it currently is near the front ... the overhead
#     might actually be extruded a bit": the console now HANGS BELOW the lining everywhere - dark walls from the panel edges up
#     to the lining, no recess cut in CKPT_Liner (Boolean 'OH_Recess' and CUT_OH_Recess removed).  Placement solve: oh_geom.py.
#   * "The buttons and switches on the overhead will need to be as high quality as possible and eventually be animated": every
#     control is rebuilt from the FCOM sub-panel sheets + photo 'overhead panel.jpg'; fixed parts (bezels, nuts, bushings,
#     skirts, housings, hinge knuckles) are merged into the sub-panel mesh, every MOVING part is its own object with its origin
#     on the pivot and its axes = the panel axes (local X = panel right / towards the F/O, local Y = up the panel / aft, local Z =
#     out of the panel into the cockpit), parented to its panel with an identity parent-inverse, so an animation only has to key
#     ONE channel:
#        switch-light cap   OH_<P>_<ID>            push = location.z -1.8 mm
#        legends            OH_<P>_<ID>_LegU/_LegL/_Leg   children of the cap (or of the panel for annunciators): one node per
#                                                  lamp for the emissive pass
#        toggle lever       OH_<P>_<ID>            rotation_euler.x (+ = towards the lower / forward legend), rest pose set
#        horizontal toggle  OH_<P>_<ID>            rotation_euler.y (DROP-OUT: - = AUTO)
#        knobs              OH_<P>_<ID>            rotation_euler.z (+ = counter-clockwise seen from below); pointer at 0 = up-panel
#        concentric dimmer  OH_<P>_<ID> (outer) + OH_<P>_<ID>_Inner (child)
#        fire button        OH_FIRE_<ID>           location.z: pushed -2 mm, OUT +8 mm (FCOM 'Engine fire extinguishing sequence')
#        fire cover         OH_FIRE_<ID>_Cover     rotation_euler.x, open = -100 deg (hinge on the aft edge)
#        guards             OH_<P>_<ID>_Guard      rotation_euler.x, open = -95 deg
#        flood lamp eyeball OH_PEDFLOOD_PED_FLOOD_LAMP  rotation (aimed at the pedestal), lens = _Lens child
#     custom props on every part: control, kind, part, motion, rest (and legend / colour on legends).
# Collections: INT_Cockpit / INT_Overhead (OH_Console) / OH_<PANEL> (panel + its control parts), OH_CB, OH_GRILLE.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
_BLOG = SCR+r"\..\previews\oh_build.log"                                   # v3: progress log (survives a crash)
def blog(msg):
    try:
        with open(_BLOG, 'a', encoding='utf-8') as f: f.write("%7.1f s  %s\n" % (time.time()-T0, msg))
    except Exception: pass
blog("==== build_overhead start " + time.strftime("%Y-%m-%d %H:%M:%S"))
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
G = {}; exec(open(SCR+r"\oh_geom.py", encoding="utf-8").read(), G)
PALETTE.update({
    'M_OH_Panel': (0.07, 0.17, 0.38, 1), 'M_OH_PanelBlack': (0.025, 0.025, 0.03, 1), 'M_OH_Wall': (0.075, 0.08, 0.095, 1),
    'M_OH_Back': (0.02, 0.02, 0.025, 1), 'M_OH_Bezel': (0.06, 0.06, 0.065, 1), 'M_OH_BezelSilver': (0.55, 0.57, 0.60, 1),
    'M_OH_CapBody': (0.03, 0.03, 0.035, 1), 'M_OH_Lens': (0.015, 0.015, 0.02, 1),
    # v0.22 (the author, v0.21 bug report: 'text on buttons that are not lit should be more difficult to read' - real overhead photos):
    # unlit legends ~0.35 of the v0.6 brightness (was W 0.20, A 0.30/0.17/0.04, G 0.06/0.20/0.08, R 0.40/0.04/0.05, B 0.05/0.12/0.25)
    'M_OH_LegW': (0.07, 0.07, 0.075, 1), 'M_OH_LegA': (0.10, 0.055, 0.015, 1), 'M_OH_LegG': (0.02, 0.065, 0.03, 1),
    'M_OH_LegR': (0.12, 0.018, 0.02, 1), 'M_OH_LegB': (0.018, 0.04, 0.085, 1),
    'M_OH_Dzus': (0.58, 0.64, 0.74, 1), 'M_OH_Screw': (0.74, 0.75, 0.77, 1), 'M_OH_Slot': (0.04, 0.04, 0.05, 1),
    'M_OH_Knob': (0.06, 0.06, 0.065, 1), 'M_OH_KnobLine': (0.92, 0.92, 0.90, 1), 'M_OH_Skirt': (0.55, 0.57, 0.60, 1),
    'M_OH_Fire': (0.80, 0.06, 0.08, 1), 'M_OH_FireLens': (0.28, 0.03, 0.04, 1), 'M_OH_CoverGlass': (0.85, 0.12, 0.10, 0.55),
    'M_OH_Chrome': (0.82, 0.83, 0.85, 1), 'M_OH_GuardRed': (0.86, 0.10, 0.08, 1), 'M_OH_GuardYel': (0.95, 0.76, 0.05, 1),
    'M_OH_Stripe': (0.02, 0.02, 0.02, 1), 'M_OH_Display': (0.02, 0.05, 0.035, 1), 'M_OH_Green': (0.25, 0.75, 0.20, 1),
    'M_OH_Red': (0.85, 0.05, 0.12, 1), 'M_OH_LensGrey': (0.62, 0.64, 0.66, 1), 'M_OH_CBWhite': (0.90, 0.90, 0.88, 1),
    'M_OH_CBBlack': (0.03, 0.03, 0.035, 1), 'M_OH_Grille': (0.05, 0.06, 0.08, 1), 'M_OH_GrilleLight': (0.55, 0.58, 0.62, 1),
    'M_OH_Nut': (0.42, 0.43, 0.45, 1), 'M_OH_FloodLens': (0.62, 0.70, 0.82, 1), 'M_OH_White': (0.90, 0.90, 0.88, 1),
    # systems pass 1: lit legend twins (emissive in the sim, msfs_export.py LIT), click spots (invisible + collision), DC voltmeter screen
    'M_OH_LitW': (1.0, 0.93, 0.80, 1), 'M_OH_LitA': (1.0, 0.55, 0.05, 1), 'M_OH_LitG': (0.25, 1.0, 0.30, 1),
    'M_OH_LitB': (0.30, 0.62, 1.0, 1), 'M_OH_LitR': (1.0, 0.10, 0.08, 1), 'M_OH_Click': (1.0, 0.0, 1.0, 0.0),
    'M_OH_DCV_Screen': (0.0, 0.0, 0.0, 1), 'M_OH_ELEV_Screen': (0.0, 0.0, 0.0, 1),
    'M_OH_Paint': (0.86, 0.87, 0.87, 1),                  # v2.1: white silk-screen paint (lettering, bus lines, switch-light outlines)
    'M_OH_PaintGreen': (0.30, 0.72, 0.20, 1),             # v2.2: green fuel mimic lines (handout / photo)
    'M_OH_NutDark': (0.13, 0.13, 0.14, 1),                # v3: dark knurled toggle nut / bushing (photos)
    'M_OH_FireLeg': (0.62, 0.60, 0.58, 1),                # v3: grey lettering on the FIRE buttons (photo)
    'M_OH_PaintBlue': (0.10, 0.62, 0.92, 1), 'M_OH_PaintRed': (0.88, 0.08, 0.12, 1),   # v3: TEMP SEL cold / hot arcs (handout)
    'M_OH_SkirtGrey': (0.30, 0.31, 0.33, 1),              # v3: top face of the knob skirts (handout grey disc)
    'M_OH_CBStrip': (0.20, 0.27, 0.42, 1),                # v3: light-blue CB label strips (handout)
})
scn = bpy.context.scene; vl = bpy.context.view_layer
S = G['S_PX']; XC = G['X_C']; mm = 0.001
# ------------------------------------------------------------------ remove the previous overhead (v1 block-out + pass 1 + v2)
for n in ("CKPT_Overhead", "CKPT_OverheadCB", "CKPT_OverheadCBs", "CKPT_OverheadGrille", "CUT_OH_Recess"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for o in [o for o in bpy.data.objects if o.name.startswith("OH_")]:
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
for me in [m for m in bpy.data.meshes if m.name.startswith("OH_") and m.users == 0]: bpy.data.meshes.remove(me)
_cc = bpy.data.collections.get("CUT_Overhead")
if _cc and len(_cc.all_objects) == 0: bpy.data.collections.remove(_cc)
LIN = bpy.data.objects["CKPT_Liner"]
for m_ in [m_ for m_ in LIN.modifiers if m_.name == "OH_Recess"]: LIN.modifiers.remove(m_)     # v2: no recess
vl.update()
C_CK = bpy.data.collections["INT_Cockpit"]
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
C_OH = coll("INT_Overhead", C_CK)
# ------------------------------------------------------------------ lining / skin
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V
LT, _ = wtree(LIN)
SKT, _ = wtree(bpy.data.objects["FUS_Body"])
def lz(y, x):
    h = LT.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, 1)), 2.0)
    return h[0].z if h[0] else None
def skz(x, y):
    h = SKT.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, 1)), 2.0)
    return h[0].z if h[0] else None
# ------------------------------------------------------------------ placement solve (oh_geom.py v2)
X0, X1 = G['OUTLINE']['x0'], G['OUTLINE']['x1']
HW = (X1-X0)/2*S
LA = (G['Y_FOLD']-G['Y_AFT'])*S; LB = (G['Y_FWD']-G['Y_FOLD'])*S
def lside(y): return min(lz(y, HW), lz(y, -HW))
zA = lside(G['STA_AFT'])-G['PROT_AFT']
a = math.radians(28.0)
for _ in range(80):
    yF = G['STA_AFT']-LA*math.cos(a); zF = lside(yF)-G['PROT_FOLD']
    a = 0.5*a+0.5*math.asin(max(-0.95, min(0.95, (zA-zF)/LA)))
yF = G['STA_AFT']-LA*math.cos(a); zF = zA-LA*math.sin(a)
GRY1 = G['GRILLE']['y'][1]
gam = math.atan2((min(lz(GRY1, G['GRILLE']['hw']), lz(GRY1, -G['GRILLE']['hw']))-G['PROT_GRILLE'])-zA, GRY1-G['STA_AFT'])
EU = Vector((-1, 0, 0))
def dirs(t): return Vector((0, -math.cos(t), -math.sin(t))), Vector((0, math.sin(t), -math.cos(t)))
EVA, NA = dirs(a); EVG, NG = dirs(gam)
PA0 = Vector((0.0, G['STA_AFT'], zA)); PF = PA0+EVA*LA
b = 0.0; EVB, NB = dirs(b)
def face(py):
    if py < G['Y_AFT']-1e-6: return (EVG, NG)
    return (EVA, NA) if py <= G['Y_FOLD']+1e-6 else (EVB, NB)
def P(px, py, h=0.0):
    u = (px-XC)*S
    if py < G['Y_AFT']-1e-6: base = PA0+EVG*(py-G['Y_AFT'])*S; n = NG
    elif py <= G['Y_FOLD']+1e-6: base = PA0+EVA*(py-G['Y_AFT'])*S; n = NA
    else: base = PF+EVB*(py-G['Y_FOLD'])*S; n = NB
    return base+EU*u+n*h
FWD_OUT = [(X0, G['Y_FOLD']), (X0, 1653.0), (G['FWD_X'][0], G['Y_FWD']), (G['FWD_X'][1], G['Y_FWD']), (X1, 1653.0), (X1, G['Y_FOLD'])]
def densify(pts, step_px=25.0, closed=True):
    out = []; m = len(pts)
    for i in range(m if closed else m-1):
        p0, p1 = Vector(pts[i]), Vector(pts[(i+1) % m]); n = max(1, int((p1-p0).length/step_px))
        for k in range(n): out.append(tuple(p0+(p1-p0)*k/n))
    if not closed: out.append(tuple(pts[-1]))
    return out
def fwd_prot():
    out = 9.0
    for x, y in densify(FWD_OUT, 12.0, closed=False):
        p = P(x, y); z = lz(p.y, p.x)
        if z is not None: out = min(out, z-p.z)
    return out
zfr = G['Z_FRONT']
for _ in range(30):
    b = math.asin(max(-0.95, min(0.95, (zF-zfr)/LB))); EVB, NB = dirs(b)
    pr = fwd_prot()
    if pr >= G['PROT_FWD']-2e-4: break
    zfr -= (G['PROT_FWD']-pr)+0.0005
def FRAME(px, py, h=0.0):
    """matrix: origin on the face at (px, py), X = panel right, Y = up the panel (aft), Z = out of the panel"""
    ev, n = face(py); X = EU; Y = -ev; Z = n
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1)))
    M.translation = P(px, py, h); return M
def xform(V, M): return [tuple(M @ Vector(v)) for v in V]
def add(mb, VF, m, M, smooth=False):
    v, f = VF; mb.add(xform(v, M), f, m, smooth=smooth)
MM = lambda px: px*S
geom = dict(alpha_deg=round(math.degrees(a), 2), beta_deg=round(math.degrees(b), 2), grille_deg=round(math.degrees(gam), 2),
            zA=round(zA, 4), fold=[round(c, 4) for c in PF], z_front=round(zfr, 4), front=[round(c, 4) for c in P(XC, G['Y_FWD'])],
            fwd_min_wall=round(fwd_prot(), 4), hw=round(HW, 4), LA=round(LA, 4), LB=round(LB, 4))
# =================================================================== local geometry toolkit (ctl_lib.py)
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())               # systems pass 1: legend lettering
leg_face(globals().get('OH_FACE', 'din'))                                  # v0.64: condensed DIN silk-screen (the author's close-ups)
OS = {}; exec(open(SCR+r"\oh_sys.py", encoding="utf-8").read(), OS)     # live controls: lamps, clicks, animations
OA = {}; exec(open(SCR+r"\oh_art.py", encoding="utf-8").read(), OA)     # panel lettering + bus mimic lines (ELECTRIC so far)
# =================================================================== panels
PT = G['PANEL_T']; GP = G['GAP']/2/S
def slot_bar(acc, L, w, ang, z, m='M_OH_Slot'):
    ca, sa = math.cos(ang), math.sin(ang); lp = [(ca*L/2-sa*w/2, sa*L/2+ca*w/2), (-ca*L/2-sa*w/2, -sa*L/2+ca*w/2),
                                                (-ca*L/2+sa*w/2, -sa*L/2-ca*w/2), (ca*L/2+sa*w/2, sa*L/2-ca*w/2)]
    acc.add(loft([(lp, z-0.25), (lp, z+0.25)], True, True, (m, m, m)))
def fastener(mbp, px, py, kind, slot='\\'):
    acc = Acc(FRAME(px, py), mbp)
    if kind == 'dz':      # Dzus stud head: domed, 7.6 mm, slot
        acc.add(lathe([(0, 0), (0, 3.8), (0.8, 3.8), (1.3, 3.2), (1.6, 1.8), (1.7, 0)], 20, mat='M_OH_Dzus'), True)
        slot_bar(acc, 6.2, 0.9, math.radians(-45 if slot == '\\' else 45), 1.55)
    elif kind == 'ph':    # Phillips pan head 6.2 mm
        acc.add(lathe([(0, 0), (0, 3.1), (0.7, 3.0), (1.1, 2.2), (1.2, 0)], 18, mat='M_OH_Screw'), True)
        for ang in (0.0, math.pi/2): slot_bar(acc, 4.0, 0.8, ang, 1.15)
    else:                 # small slotted screw 4 mm
        acc.add(lathe([(0, 0), (0, 2.0), (0.5, 1.9), (0.8, 0)], 14, mat='M_OH_Screw'), True)
        slot_bar(acc, 3.0, 0.6, math.radians(45), 0.75)
def panel_outline(p):
    x0, y0, x1, y1 = p['rect']; sh = p.get('shape', 'rect'); g = GP
    if sh == 'trapL':  return [(x0+g, y0+g), (x1-g, y0+g), (x1-g, y1-g-1), (x0+g+0.0, 1653.0+g*1.4)]
    if sh == 'trapR':  return [(x0+g, y0+g), (x1-g, y0+g), (x1-g, 1653.0+g*1.4), (x0+g, y1-g-1)]
    return [(x0+g, y0+g), (x1-g, y0+g), (x1-g, y1-g), (x0+g, y1-g)]
def round_poly(poly, r_px, n=3):
    out = []; m = len(poly)
    for i in range(m):
        p0, p1, p2 = Vector(poly[i-1]), Vector(poly[i]), Vector(poly[(i+1) % m])
        d1 = (p0-p1).normalized(); d2 = (p2-p1).normalized(); ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        t = r_px/math.tan(ang/2); a_ = p1+d1*t; b_ = p1+d2*t
        bis = (d1+d2).normalized(); c = p1+bis*(r_px/math.sin(ang/2))
        a0 = math.atan2(a_.y-c.y, a_.x-c.x); a1 = math.atan2(b_.y-c.y, b_.x-c.x)
        da = (a1-a0+math.pi) % (2*math.pi)-math.pi
        for k in range(n+1): ang_k = a0+da*k/n; out.append((c.x+r_px*math.cos(ang_k), c.y+r_px*math.sin(ang_k)))
    return out
def plate(mb, poly_px, z0=-PT, z1=0.0, ch=0.0006, m='M_OH_Panel'):
    poly = round_poly(poly_px, 0.0025/S, 3); n = len(poly)
    cx = sum(p[0] for p in poly)/n; cy = sum(p[1] for p in poly)/n
    def ins(p, d_px):
        v = Vector((cx-p[0], cy-p[1])); L = v.length
        return (p[0]+v.x/L*d_px, p[1]+v.y/L*d_px) if L > 1e-6 else p
    rings = [[P(x, y, z0) for x, y in poly], [P(x, y, z1-ch) for x, y in poly], [P(*ins(p, ch/S), z1) for p in poly]]
    V = [tuple(v) for r in rings for v in r]; F = [tuple(reversed(range(n))), tuple(range(2*n, 3*n))]
    for j in range(2):
        for k in range(n): F.append((j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k))
    mb.add(V, F, m, smooth=False)
# =================================================================== controls
LEG_COL = {'FAIL': 'A', 'ICE': 'A', 'LOOP': 'A', 'ALT BRK': 'A', 'NOT ARM': 'A', 'AVAIL': 'G', 'READY': 'G', 'SQUIB': 'G', 'HIGH': 'B'}
def leg_mat(txt, col):
    c = col or LEG_COL.get(txt, 'W'); return 'M_OH_Leg'+c
class Ctl:
    def __init__(s, pid, cid, kind, px, py, ex):
        s.pid, s.cid, s.kind, s.ex = pid, cid, kind, ex; s.M = FRAME(px, py); s.px, s.py = px, py
        s.stat = Acc(s.M); s.parts = []; s.cg = {}           # cg: click-spot geometry per suffix (Ml, VFM), used by wire()
    def part(s, suf, Ml=I4, parent=None, **props):
        acc = Acc(s.M @ Ml); s.parts.append(dict(suf=suf, W=s.M @ Ml, acc=acc, parent=parent, props=props)); return acc
# ---- switch-light (Korry style; handout: lens 39 x 36 px = 16.3 x 15.1 mm in a 52 x 50 px = 21.8 x 20.9 mm bezel)
CAP_HX, CAP_HY, CAP_TOP = 8.15, 7.55, 3.6
def flat_ring(outer, inner, z, mat):
    """flat annulus between two loops with the same point count (mm), facing +Z"""
    n = len(outer); V = [(x*mm, y*mm, z*mm) for x, y in outer+inner]
    return V, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], [mat]*n
HOUSE = (10.15, 9.8)          # v0.64: housing half-size, mm (the author's close-ups: 20.3 x 19.6 mm; was 10.9 x 10.45 = the handout outline)
OUTL = (11.4, 10.85, 1.9)      # v0.64: painted outline centre line half-size + corner radius, mm (photo; 0.9 mm clear of the housing)
def bezel_sq(acc, ohx=HOUSE[0], ohy=HOUSE[1], ihx=8.6, ihy=8.0, ztop=3.0, mat='M_OH_Bezel', outline=True):
    # v2.1 (the author: "the silver borders around the buttons are actually all just thin white lines"): the switch-light housing is
    # black like the cap body, and a 0.6 mm white line is painted on the panel round its foot (handout outline, photo).
    # outline=False: stacked pairs (fuel AUTO + ELPMP) share one open-top bracket drawn with the panel art (oh_art 'brackets')
    # v0.64: the outline is painted by sl_outline() (gap to the housing, broken where mimic lines cross); outline=True here only
    # for callers without a control (unbroken ring at the v0.64 position)
    if outline: acc.add(flat_ring(rr_loop(OUTL[0]+0.25, OUTL[1]+0.25, 2.15, 4), rr_loop(OUTL[0]-0.25, OUTL[1]-0.25, 1.65, 4), 0.35, 'M_OH_Paint'))
    n = 4
    seq = [(rr_loop(ohx, ohy, 1.6, n), -0.4), (rr_loop(ohx, ohy, 1.6, n), ztop-0.6), (rr_loop(ohx-0.6, ohy-0.6, 1.0, n), ztop),
           (rr_loop(ihx+0.4, ihy+0.4, 1.4, n), ztop), (rr_loop(ihx, ihy, 1.0, n), ztop-0.4), (rr_loop(ihx, ihy, 1.0, n), -0.4)]
    acc.add(ring_loft(seq, mat))
    acc.add(loft([(rr_loop(ihx, ihy, 1.0, n), -0.2), (rr_loop(ihx, ihy, 1.0, n), 0.05)], True, True, ('M_OH_Back',)*3))   # dark well
def cap_sq(acc, hx=CAP_HX, hy=CAP_HY, top=CAP_TOP, lens='M_OH_Lens'):
    acc.add(prism(rr_loop(hx, hy, 0.8, 3), -2.0, top, bev=0.35, nb=2, mats=('M_OH_CapBody', 'M_OH_CapBody', lens)), True)
def legends(c, leg, col, parent, top=CAP_TOP, hx=7.25, hy=6.85):
    """legend artwork per lamp (oh_sys.legend_spec, legend_lib.legend_vfm): the unlit legend (tinted lettering / bars on the dark lens)
    and, on live panels, a lit twin 0.1 mm above it (emissive material, its own node, shown by the model behaviours while the
    lamp L:var is on).  v2 had one tinted plate per lamp; systems pass 1 draws the handout lettering."""
    ex = dict(c.ex); ex['leg'] = leg; ex['col'] = col
    kind = c.kind if c.kind in ('pb', 'pbv', 'ann', 'loop') else 'pb'
    lits = OS['lit_spec'](c.pid, c.cid, kind, ex); mir = bool(c.ex.get('mirror'))
    mot = 'rides with its cap' if parent is not None else '-'
    for el in OS['legend_spec'](c.cid, kind, ex):
        # v0.64 (the author's close-ups): dead-front legends - FAIL / AVAIL / ... upper legends, unboxed lower legends and the TIE / X-BLEED
        # flow-bar symbols cannot be seen until lit; boxed legends (OFF, ON, MAN, HIGH) and the NON-ESS / PACK bar + OFF can
        dead = c.ex.get('dead') or el['role'] in ('upper', 'fb_h', 'fb_v', 'fb_vs') or (el['role'] == 'lower' and kind != 'ann')
        if not dead:
            acc = c.part(el['suf'], parent=parent, part='legend', legend=el['text'] or el['role'], colour=el['col'], motion=mot, rest='-')
            acc.add(legend_vfm(el, top+0.10, 'M_OH_Leg'+el['col'], mir))
        else: DEAD_LEG.append(c.pid+'/'+c.cid+el['suf'])
        for suf, ps, lv in lits:
            if ps == el['suf']:
                lt = c.part(suf, parent=parent, part='lamp', lamp=lv, msfs_node=1, colour=el['col'], motion=mot, rest='-')
                lt.add(legend_vfm(el, top+0.20, 'M_OH_Lit'+el['col'], mir))
ART_CUR = {}                     # v0.64: the current panel's artwork (line ends fitted to the housings), for the outline gaps
def sl_outline(c, ol=None):
    """v0.64: white outline round a switch-light (or guard) on the panel paint layer, broken 1.3 mm clear of crossing mimic lines"""
    hx, hy, dy = ol or (OUTL[0], OUTL[1], 0.0)
    segs = art_segs(ART_CUR, c.px, c.py, S*1000.0, OA) if ART_CUR else []
    c.stat.add(broken_path_vfm(rrect_path(0.0, dy, hx, hy, OUTL[2]), OA['OL_W'], 0.35, 'M_OH_Paint', segs, OA['OL_CLR']))
DEAD_LEG = []
def k_pb(c, ann=False):
    ex = c.ex; bezel_sq(c.stat, outline=False)
    if ex.get('outline', True): sl_outline(c)
    if ann:
        cap_sq(c.stat); legends(c, ex.get('leg', ('', '')), ex.get('col'), None)
    else:
        cap = c.part('', part='cap', motion='push: location.z -1.8 mm', rest='out (0)'); cap_sq(cap)
        legends(c, ex.get('leg', ('', '')), ex.get('col'), '')
# ---- fire push button + hinged security cover (v3: FCOM 'Fire Protection Panel' + 'Engine Fire Extinguishing Sequence' sheets, photo
#      'overhead panel.jpg').  The button sits IN; pushing it releases it OUT (shut-off functions, SQUIB armed), pushing again resets
#      it IN.  The red cover (frame + translucent red window, two hinge ears either side of a black hinge block, locking tongue with a
#      hole) must be lifted first; it hinges on its aft edge and folds back.  Face lettering grey on dark red (photo): ENG / FIRE small,
#      LH / APU / CARGO / RH large, PUSH.
FIRE_FACE = (21.0, 10.25)                                     # button face half-size, mm (FCOM sheet, 42 x 20.5 mm)
def clip_convex(subj, clip):
    """Sutherland-Hodgman: polygon subj clipped by the convex CCW polygon clip"""
    out = list(subj)
    for i in range(len(clip)):
        a_, b_ = clip[i], clip[(i+1) % len(clip)]
        inside = lambda p: (b_[0]-a_[0])*(p[1]-a_[1])-(b_[1]-a_[1])*(p[0]-a_[0]) >= 0
        def inter(p, q):
            x1, y1, x2, y2 = p[0], p[1], q[0], q[1]; x3, y3, x4, y4 = a_[0], a_[1], b_[0], b_[1]
            d = (x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
            if abs(d) < 1e-12: return q
            t = ((x1-x3)*(y3-y4)-(y1-y3)*(x3-x4))/d; return (x1+t*(x2-x1), y1+t*(y2-y1))
        src = out; out = []
        for j in range(len(src)):
            cur, prv = src[j], src[j-1]
            if inside(cur):
                if not inside(prv): out.append(inter(prv, cur))
                out.append(cur)
            elif inside(prv): out.append(inter(prv, cur))
        if not out: break
    return out
def ccw(pl):
    return pl if sum(pl[i][0]*pl[(i+1) % len(pl)][1]-pl[(i+1) % len(pl)][0]*pl[i][1] for i in range(len(pl))) > 0 else pl[::-1]
def k_fire(c):
    n = 4; fx, fy = FIRE_FACE
    # housing round the button (static)
    c.stat.add(ring_loft([(rr_loop(fx+2.6, fy+2.6, 2.0, n), -0.4), (rr_loop(fx+2.6, fy+2.6, 2.0, n), 2.1), (rr_loop(fx+2.1, fy+2.1, 1.6, n), 2.6),
                          (rr_loop(fx+0.6, fy+0.6, 1.5, n), 2.6), (rr_loop(fx+0.6, fy+0.6, 1.5, n), -0.4)], 'M_OH_Bezel'))
    c.stat.add(loft([(rr_loop(fx+0.6, fy+0.6, 1.5, n), -0.2), (rr_loop(fx+0.6, fy+0.6, 1.5, n), 0.05)], True, True, ('M_OH_Back',)*3))
    # black hinge block between the cover's ears (static, photo)
    BY0, BY1, HY, HZ = 14.6, 22.8, 19.6, 5.2
    c.stat.add(box(-11.6, 11.6, BY0, BY1, 0.0, 6.4, 'M_OH_Bezel', r=0.8))
    btn = c.part('', part='button', motion='location.z: IN (0) / OUT +6 mm (pushed: released out, FCOM)', rest='in (0)')
    btn.add(prism(rr_loop(fx, fy, 1.4, 3), -4.0, 2.0, bev=0.4, nb=2, mats=('M_OH_CapBody', 'M_OH_CapBody', 'M_OH_FireLens')), True)
    leg = c.ex.get('leg', ('ENG', 'XX', 'FIRE'))
    fc = c.part('_Face', parent='', part='legend', legend=' '.join(t for t in leg if t)+' PUSH', colour='R', motion='rides with the button', rest='-')
    zt = 2.0+0.22
    parts_ = []
    if leg[0]:
        parts_ += [text_vfm(leg[0], 3.0, -13.2, 7.4, zt, 'M_OH_FireLeg', face='arial'), text_vfm(leg[2], 3.0, 12.9, 7.4, zt, 'M_OH_FireLeg', face='arial')]
    else:
        parts_ += [text_vfm(leg[2], 3.0, 0.0, 7.4, zt, 'M_OH_FireLeg', face='arial')]
    big = leg[1]; capb = 9.0 if len(big) <= 2 else 8.2
    parts_ += [text_vfm(big, capb, 0.0, 0.6, zt, 'M_OH_FireLeg', 34.0, face='arial'), text_vfm('PUSH', 2.6, 0.0, -7.2, zt, 'M_OH_FireLeg', face='arial')]   # v0.64: as v0.63 (no close-up)
    fc.add(join_vfm(parts_))
    for sx in (-1, 1):                                                       # two face screws (FCOM / photo)
        fc.add(lathe([(2.0, 0), (2.0, 1.05), (2.35, 0.9), (2.5, 0)], 12, c=(sx*18.6, 0.6), mat='M_OH_Chrome'), True)
    for suf, ps, lv in OS['lit_spec'](c.pid, c.cid, c.kind, c.ex):          # lit: the face glows red under the lettering
        lt = c.part(suf, parent='', part='lamp', lamp=lv, msfs_node=1, colour='R', motion='rides with the button', rest='-')
        lt.add(box(-fx+0.6, fx-0.6, -fy+0.6, fy-0.6, 2.0+0.06, 2.0+0.12, 'M_OH_LitR'))
    # cover (moving): outline with the U-notch for the hinge block, window, tongue, ears; pivot on the hinge pin
    cv = c.part('_Cover', Ml=T(0, HY, HZ), part='cover', motion='rotation_euler.x: open = -135 deg (hinge on the aft edge, folds back)',
                rest='closed (0)')
    CX, CY0, CY1 = 25.7, -12.6, 24.5                                        # outer (face coords)
    WX, WY0, WY1 = 21.0, -11.0, BY0-0.4                                     # window
    sh = lambda pl: [(x, y-HY) for x, y in pl]
    z0, z1 = 2.7-HZ, 6.2-HZ                                                  # frame bottom / top (hinge coords)
    # frame = band round the window (4 convex boxes) + ears beside the block
    for (x0, x1, y0, y1) in ((-CX, CX, CY0, WY0), (-CX, -WX, WY0, BY0-0.2), (WX, CX, WY0, BY0-0.2)):
        cv.add(box(x0, x1, y0-HY, y1-HY, z0, z1, 'M_OH_Fire', r=0.4))
    for sx in (-1, 1):                                                       # hinge ears (raised, red)
        x0, x1 = sorted((sx*12.0, sx*CX))
        cv.add(box(x0, x1, BY0-0.4-HY, CY1-HY, z0, z1+1.2, 'M_OH_Fire', r=0.8))
    cv.add(box(-WX-0.3, WX+0.3, WY0-HY-0.3, WY1-HY+0.3, z1-1.6, z1-0.8, 'M_OH_CoverGlass'))
    hc = (0.0, -16.4-HY)                                                     # tongue with a hole
    pts = circ(3.4, 40, hc)+[(-6.0, CY0-HY+0.6), (6.0, CY0-HY+0.6)]
    outer = resample(hull(pts), 40)
    ang0 = [math.atan2(y-hc[1], x-hc[0]) for x, y in outer]
    inner = [(hc[0]+1.5*math.cos(t), hc[1]+1.5*math.sin(t)) for t in ang0]
    cv.add(ring_loft([(outer, z0), (outer, z0+1.4), (inner, z0+1.4), (inner, z0)], 'M_OH_Fire'), False)
    cv.add(cyl_x(-CX+0.8, CX-0.8, 0.0, 0.0, 1.0, 12, 'M_OH_Chrome'))       # hinge pin
    c.cg['_CoverClick'] = (T(0, HY, HZ), box(-CX-0.5, CX+0.5, CY0-HY-0.5, CY1-HY+0.5, z0-0.5, z1+2.0, 'M_OH_Click'))
    c.cg['_Click'] = (I4, box(-fx-0.6, fx+0.6, -fy-0.6, fy+0.6, -0.3, 2.6, 'M_OH_Click'))
# ---- toggles (v3, the author: "pay attention to the shape of the switches ... the landing lights and the covered switch on the electrical
#      panel is currently incorrect"): from the handout + photos ('overhead panel.jpg', cockpit 2026): every toggle sits on a BLACK
#      plate with a WHITE painted ring round it (round 16.7 mm; FIRE TEST toggles in narrow vertical ovals, FCOM cargo-fire sheet), dark
#      knurled nut + bushing, BLACK lever with a chrome ball tip.  v2 had silver hex nuts and chrome levers.
def toggle_base(acc, k=1.0, plate='round', ring=True):
    lp = rr_loop(4.3*k, 6.7*k, 4.25*k, 6) if plate == 'oval' else (circ(5.6*k, 32) if plate == 'washer' else circ(8.35*k, 40))
    acc.add(prism(lp, 0.0, 1.0*k, bev=0.3*k, nb=2, mats=('M_OH_Bezel',)*3), True)                              # black plate
    if ring: acc.add(flat_ring(offset(lp, 0.65), offset(lp, 0.05), 0.35, 'M_OH_Paint'))                         # white ring
    if plate != 'oval':                                                                                      # washer: under guards
        acc.add(prism(fluted(4.9*k, 18, 0.06, 72), 1.0*k, 3.1*k, bev=0.3*k, nb=1, mats=('M_OH_NutDark',)*3), True)   # knurled nut
    hb = 5.4*k                                                                                               # bushing top
    acc.add(lathe([(1.0*k, 0), (1.0*k, 2.8*k), (hb-0.3, 2.8*k), (hb, 2.5*k), (hb, 1.8*k), (hb-0.6, 1.8*k), (hb-0.6, 0)], 24, mat='M_OH_NutDark'), True)
    acc.add(lathe([(hb-0.7, 0), (hb-0.7, 1.85*k), (hb-0.55, 1.85*k), (hb-0.55, 0)], 16, mat='M_OH_Back'))
    return hb
def ball_tip(acc, zc, rb, mat='M_OH_Chrome'):
    acc.add(lathe([(zc+rb*math.cos(t), rb*math.sin(t)) for t in [math.pi*(1-j/10) for j in range(11)]], 18, mat=mat), True)
def lever(acc, k=1.0, lock=False, L=17.0):
    L = L*k; rb = 1.55*k; zc = L-rb
    acc.add(lathe([(-1.5, 0), (-1.5, 1.75*k), (0.8*k, 1.75*k), (1.6*k, 1.5*k), (zc-0.6*k, 1.25*k), (zc+0.2*k, 0.9*k), (zc+0.2*k, 0)], 18,
                  mat='M_OH_Knob'), True)
    ball_tip(acc, zc, rb)
def k_tog(c, under=False, Mbase=I4, rest=None, small=None, lock=None, axis='x', plate=None):
    ex = c.ex; k = 0.72 if (ex.get('small') if small is None else small) else 1.0
    lk = ex.get('lock', False) if lock is None else lock
    base = Acc(c.M @ Mbase, c.stat.mb); hb = toggle_base(base, k, plate or ex.get('plate', 'round'), ring=not under)
    L = 24.0 if lk else 17.0
    rst = ex.get('rest', 0) if rest is None else rest
    pos = ex.get('pos', ())
    mot = ('rotation_euler.x (+ = towards the lower / forward legend), throw +-25 deg' if axis == 'x' else
           'rotation_euler.y (- = towards local -X), throw +-25 deg')
    lv = c.part('', Ml=Mbase @ T(0, 0, hb), part='lever', motion=mot, rest='%+d deg' % rst, positions=' / '.join(p for p in pos if p),
                spring=bool(ex.get('spring', False)))
    if lk:      # EMG LIGHTS lever-lock (handout / photo): long black knurled sleeve, chrome end cap, chrome lock collar at the base
        lv.add(lathe([(-1.5, 0), (-1.5, 1.7), (L-9.0, 1.4), (L-9.0, 0)], 18, mat='M_OH_Knob'), True)
        lv.add(prism(fluted(2.75, 16, 0.10, 64), L-9.2, L-1.6, bev=0.3, nb=1, mats=('M_OH_Knob',)*3), True)
        lv.add(lathe([(L-1.7, 0), (L-1.7, 2.75), (L-0.9, 2.75), (L-0.2, 2.2), (L+0.2, 0)], 20, mat='M_OH_Chrome'), True)
        lv.add(lathe([(0.6, 0), (0.6, 2.4), (1.0, 2.6), (3.4, 2.6), (3.8, 2.4), (3.8, 0)], 20, mat='M_OH_Chrome'), True)   # lock collar
    else:
        lever(lv, k, False, L)
    c.parts[-1]['rest_rot'] = (math.radians(rst), 0, 0) if axis == 'x' else (0, math.radians(rst), 0)
    c.cg['_LeverClick'] = (Mbase @ T(0, 0, hb), box(-3.6, 3.6, -3.6, 3.6, 2.5, L+1.5, 'M_OH_Click'))   # rides with the lever
def k_land(c):
    # LAND LH / RH (handout + photos): an ordinary toggle whose lever ends in a wide black paddle, its end face with three white dots
    # (the handout draws it end-on: OFF is the middle position, lever straight out; ON up, RECOG down).  v2 had a fixed oval plate.
    ex = c.ex; hb = toggle_base(Acc(c.M, c.stat.mb), 1.0); rst = ex.get('rest', 0); L = 12.5; ZE = L+5.6
    lv = c.part('', Ml=T(0, 0, hb), part='lever', motion='rotation_euler.x (+ = towards RECOG), throw +-25 deg', rest='%+d deg' % rst,
                positions=' / '.join(p for p in ex.get('pos', ()) if p))
    lv.add(lathe([(-1.5, 0), (-1.5, 1.75), (0.8, 1.75), (1.6, 1.5), (L, 1.45), (L, 0)], 18, mat='M_OH_Knob'), True)
    lv.add(prism(rr_loop(8.5, 3.75, 3.7, 6), L-0.6, ZE, bev=0.9, nb=2, mats=('M_OH_Knob',)*3), True)           # paddle 17 x 7.5 mm
    for dx in (-5.0, 0.0, 5.0):
        lv.add(lathe([(ZE-0.3, 0), (ZE-0.3, 1.25), (ZE+0.1, 1.2), (ZE+0.1, 0)], 14, c=(dx, 0), mat='M_OH_White'), True)
    c.parts[-1]['rest_rot'] = (math.radians(rst), 0, 0)
    c.cg['_LeverClick'] = (T(0, 0, hb), box(-9.5, 9.5, -4.5, 4.5, 2.0, ZE+1.0, 'M_OH_Click'))
# ---- narrow LOOP FAIL lamp (FCOM cargo-fire sheet): black stadium bezel, recessed lens, L-O-O-P | F-A-I-L in two columns
def k_loop(c):
    n = 4; hx, hy = 3.9, 8.3
    c.stat.add(flat_ring(rr_loop(hx+0.6, hy+0.6, 1.8, n), rr_loop(hx-0.05, hy-0.05, 1.2, n), 0.35, 'M_OH_Paint'))
    c.stat.add(ring_loft([(rr_loop(hx, hy, 1.2, n), -0.4), (rr_loop(hx, hy, 1.2, n), 2.0), (rr_loop(hx-0.5, hy-0.5, 0.8, n), 2.4),
                          (rr_loop(hx-0.9, hy-0.9, 0.6, n), 2.4), (rr_loop(hx-0.9, hy-0.9, 0.6, n), 1.6), (rr_loop(hx-0.9, hy-0.9, 0.6, n), -0.4)], 'M_OH_Bezel'))
    c.stat.add(box(-hx+0.95, hx-0.95, -hy+0.95, hy-0.95, 1.4, 1.6, 'M_OH_Lens'))
    legends(c, ('', ''), None, None, top=1.6)
# ---- knobs
def k_knob(c):
    R = MM(c.ex.get('r', 26))/mm; ex = c.ex
    cont = ex.get('cont', False)
    kb = c.part('', part='knob', motion=('rotation_euler.z (+ = CCW seen from below), continuous +-135 deg' if cont else
                                         'rotation_euler.z (+ = CCW seen from below), detents 45 deg'), rest='pointer up-panel (0)',
                positions=' / '.join(p for p in ex.get('pos', ()) if p))
    if ex.get('skirt') and ex.get('style') == 'bar':
        # v0.64b (the author's OXY / ECS close-up): TEMP SEL = all-black knob - round skirt, a wide raised bar right across it (parallel
        # sides, rounded nose at the pointer end sloping down to the skirt, blunt chevron at the tail), white index line from the
        # centre along the top and down over the nose (the 'curved' white line in the photo).  Sizes from the rectified photo,
        # heights ESTIMATED.
        kb.add(lathe([(0, 0), (0, 1.0*R), (1.4, 1.0*R), (2.4, 0.97*R), (2.9, 0.92*R), (2.9, 0)], 40, mat='M_OH_Knob'), True)
        z0, z1, rnz, rs = 2.6, 14.5, 5.0, 1.5; h0, ytip0 = 0.48*R, 0.97*R      # base 0.96 R wide, sides sloping to a ~5 mm top (photo)
        circ_dz = lambda r_, d_: r_-math.sqrt(max(0.0, r_*r_-d_*d_))
        def bar_loop(z):
            sr = circ_dz(rs, z-(z1-rs)) if z > z1-rs else 0.0
            nr = circ_dz(rnz, z-(z1-rnz)) if z > z1-rnz else 0.0
            h = h0*(1.0-0.38*(z-z0)/(z1-z0))-sr; yt = ytip0-nr; yc = yt-h
            ys0 = -0.55*R+0.04*(z-z0); ytl = -0.93*R+sr+0.06*(z-z0); tw = max(0.3, 1.5-sr)
            arc = [(h*math.cos(math.pi*k/16), yc+h*math.sin(math.pi*k/16)) for k in range(17)]
            return [(h, ys0)]+arc+[(-h, ys0), (-tw, ytl), (tw, ytl)]
        kb.add(loft([(bar_loop(z), z) for z in (z0, 5.0, 8.0, 9.5, 10.75, 12.0, 13.0, 13.6, 14.1, 14.4, z1)], True, True, ('M_OH_Knob',)*3), True)
        # white index line: centre -> top of the nose -> round the nose -> down its face (0.9 mm wide, 0.08 mm proud)
        pts = [(0.0, z1, 0.0, 1.0), (ytip0-rnz, z1, 0.0, 1.0)]
        for k in range(1, 11):
            t = math.pi/2*(1-k/10); pts.append((ytip0-rnz+rnz*math.cos(t), z1-rnz+rnz*math.sin(t), math.cos(t), math.sin(t)))
        pts.append((ytip0, 4.0, 1.0, 0.0))
        V = []; F = []
        for (y_, z_, ny, nz) in pts:
            for x_ in (-0.45, 0.45): V.append((x_*mm, (y_+0.08*ny)*mm, (z_+0.08*nz)*mm))
        for i in range(len(pts)-1): F.append((2*i, 2*i+1, 2*i+3, 2*i+2))
        kb.add((V, F, ['M_OH_KnobLine']*len(F)))
        c.cg['_Click'] = (I4, box(-(R+1.5), R+1.5, -(R+1.5), R+1.5, -0.3, 16.0, 'M_OH_Click'))
        if ex.get('arcs'): _temp_arcs(c, R)
        return
    if ex.get('skirt'):
        # v3 (handout + photo): MAN CAB ALT / TEMP SEL - long tapered bar knob on a round skirt (dark rim, grey top), pointer line on
        # the narrow end; the skirt turns with the knob
        kb.add(lathe([(0, 0), (0, 1.0*R), (1.4, 1.0*R), (2.4, 0.97*R), (2.9, 0.92*R), (2.9, 0)], 40, mat='M_OH_Knob'), True)
        kb.add(lathe([(2.85, 0.80*R), (2.95, 0.80*R), (2.95, 0)], 40, mat='M_OH_SkirtGrey'), True)
        lp = resample(hull(circ(0.25*R, 32, (0, -0.66*R))+circ(0.33*R, 32, (0, -0.12*R))+circ(0.085*R, 20, (0, 0.92*R))), 52)
        kb.add(prism(lp, 2.6, 15.0, bev=1.0, nb=2, draft=0.95, mats=('M_OH_Knob',)*3), True)
        kb.add(box(-0.5, 0.5, 0.05*R, 0.80*R, 14.85, 15.12, 'M_OH_KnobLine'))
        if ex.get('arcs'): _temp_arcs(c, R)
        c.cg['_Click'] = (I4, box(-(R+1.5), R+1.5, -(R+1.5), R+1.5, -0.3, 16.0, 'M_OH_Click'))
        return
    kb.add(lathe([(0, 0), (0, 0.95*R), (1.4, 0.95*R), (2.0, 0.88*R), (2.0, 0)], 32, mat='M_OH_Knob'), True)
    tail, tip = 0.36*R, 0.11*R
    pts = circ(tail, 48, (0, -0.28*R))+circ(tip, 24, (0, 0.90*R))
    lp = resample(hull(pts), 44)
    kb.add(prism(lp, 1.6, 14.0, bev=0.9, nb=2, draft=0.94, mats=('M_OH_Knob',)*3), True)
    kb.add(box(-0.5, 0.5, -0.20*R, 0.66*R, 13.85, 14.12, 'M_OH_KnobLine'))
    c.cg['_Click'] = (I4, box(-(R+1.5), R+1.5, -(R+1.5), R+1.5, -0.3, 15.5, 'M_OH_Click'))   # live panels: click spot round the knob
def _temp_arcs(c, R):
    """TEMP SEL: blue COLD / red HOT crescents painted round the skirt (handout).  v0.64 (the author's close-up): wider and thicker -
    outer edge 18.4 mm from the knob centre, band 2.2 mm at the ends and ~6 mm in the middle (its inner part under the skirt); blue
    from 7:30 over the top to 1 o'clock, red from 11 o'clock down the right to 4:30 o'clock, its upper end drawn in to 15.6 mm so the
    blue shows outside it (photo)"""
    RO = 18.4; n = 48; sm = lambda e0, e1, x: (lambda t: t*t*(3-2*t))(max(0.0, min(1.0, (x-e0)/(e1-e0))))
    for (t0, t1, m, dz, red) in ((132.0, -18.0, 'M_OH_PaintBlue', 0.02, False), (18.0, -132.0, 'M_OH_PaintRed', 0.0, True)):
        V = []; F = []
        for k in range(n+1):
            u = k/n; t = math.radians(90.0+t0+(t1-t0)*u)
            ro = RO-(2.8*(1.0-sm(0.0, 0.45, u)) if red else 0.0)
            ri = max(R+0.15, ro-(2.2+3.8*math.sin(math.pi*u)))
            V += [(ri*math.cos(t)*mm, ri*math.sin(t)*mm, (0.35+dz)*mm), (ro*math.cos(t)*mm, ro*math.sin(t)*mm, (0.35+dz)*mm)]
        for k in range(n): F.append((2*k, 2*k+2, 2*k+3, 2*k+1))
        c.stat.add((V, F, [m]*n))
def k_knobr(c):
    R = MM(c.ex.get('r', 30))/mm
    kb = c.part('', part='knob', motion='rotation_euler.z (+ = CCW seen from below)', rest='pointer up-panel (0)',
                positions=' / '.join(c.ex.get('pos', ())))
    kb.add(lathe([(0, 0), (0, 1.0*R), (1.8, 1.0*R), (2.5, 0.90*R), (2.5, 0)], 40, mat='M_OH_Knob'), True)
    kb.add(prism(fluted(0.70*R, 30, 0.07, 120), 2.2, 15.0, bev=1.0, nb=2, draft=0.96, mats=('M_OH_Knob',)*3), True)
    kb.add(box(-0.55, 0.55, 0.05*R, 0.55*R, 14.85, 15.12, 'M_OH_KnobLine'))
    kb.add(box(-0.55, 0.55, 0.73*R, 0.88*R, 2.4, 2.62, 'M_OH_KnobLine'))
def k_pot(c):
    R = MM(c.ex.get('r', 20))/mm
    kb = c.part('', part='knob', motion='rotation_euler.z (+ = CCW seen from below), ~270 deg travel', rest='0')
    kb.add(lathe([(0, 0), (0, 1.12*R), (1.2, 1.12*R), (1.7, 1.0*R), (1.7, 0)], 36, mat='M_OH_Knob'), True)
    kb.add(prism(fluted(0.80*R, 24, 0.08, 96), 1.5, 16.0, bev=0.8, nb=2, draft=0.97, mats=('M_OH_Knob',)*3), True)
    kb.add(box(-0.45, 0.45, 0.10*R, 0.66*R, 15.85, 16.1, 'M_OH_KnobLine'))
    c.cg['_Click'] = (I4, box(-(1.12*R+1.0), 1.12*R+1.0, -(1.12*R+1.0), 1.12*R+1.0, -0.3, 17.0, 'M_OH_Click'))
def k_pot2(c):
    R = MM(c.ex.get('r', 20))/mm
    ok = c.part('', part='outer knob', motion='rotation_euler.z (outer: PFD / captain brightness, FCOM lights)', rest='0')
    ok.add(lathe([(0, 0), (0, 1.15*R), (1.2, 1.15*R), (1.7, 1.04*R), (1.7, 0)], 36, mat='M_OH_Knob'), True)
    out = fluted(0.98*R, 28, 0.07, 112); ins_ = circ(0.50*R, 112)
    top = scale_loop(out, 0.97)
    ok.add(ring_loft([(out, 1.5), (top, 8.2), (offset(top, -0.6), 8.8), (ins_, 8.8), (ins_, 1.5)], 'M_OH_Knob'), True)
    ok.add(box(-0.45, 0.45, 0.62*R, 0.86*R, 8.7, 8.95, 'M_OH_KnobLine'))
    ik = c.part('_Inner', parent=None, part='inner knob', motion='rotation_euler.z (inner: MFD / F/O brightness; own clip, so not a child of the outer)', rest='0')
    ik.add(lathe([(6.0, 0), (6.0, 0.30*R), (9.0, 0.30*R), (9.0, 0)], 16, mat='M_OH_Chrome'), True)
    ik.add(prism(fluted(0.54*R, 18, 0.10, 72), 9.0, 18.0, bev=0.6, nb=2, draft=0.97, mats=('M_OH_Knob',)*3), True)
    ik.add(box(-0.4, 0.4, 0.05*R, 0.42*R, 17.85, 18.1, 'M_OH_KnobLine'))
    c.cg['_Click'] = (I4, box(-(1.15*R+1.0), 1.15*R+1.0, -(1.15*R+1.0), 1.15*R+1.0, -0.3, 9.6, 'M_OH_Click'))      # outer ring
    c.cg['_InnerClick'] = (I4, box(-0.6*R, 0.6*R, -0.6*R, 0.6*R, 9.0, 19.0, 'M_OH_Click'))                # inner knob (in front)
def k_hexk(c):
    R = MM(c.ex.get('r', 26))/mm
    kb = c.part('', part='knob', motion='rotation_euler.z (pedestal flood dimmer)', rest='0')
    kb.add(lathe([(0, 0), (0, 0.98*R), (1.6, 0.98*R), (2.2, 0.90*R), (2.2, 0)], 36, mat='M_OH_Knob'), True)
    hexa = [((0.90*R-1.8)*math.cos(math.radians(90+60*j)), (0.90*R-1.8)*math.sin(math.radians(90+60*j))) for j in range(6)]
    lp = resample(hull([p for v in hexa for p in circ(1.8, 12, v)]), 48)
    kb.add(prism(lp, 2.0, 17.0, bev=1.0, nb=2, draft=0.95, mats=('M_OH_Knob',)*3), True)
    kb.add(box(-0.55, 0.55, 0.05*R, 0.62*R, 16.85, 17.12, 'M_OH_KnobLine'))
    c.cg['_Click'] = (I4, box(-(R+1.0), R+1.0, -(R+1.0), R+1.0, -0.3, 18.0, 'M_OH_Click'))
def k_flood(c):
    R = MM(c.ex.get('r', 30))/mm
    c.stat.add(ring_loft([(circ(1.0*R, 40), -0.3), (circ(1.0*R, 40), 1.6), (circ(0.94*R, 40), 3.4), (circ(0.86*R, 40), 4.0),
                          (circ(0.78*R, 40), 3.6), (circ(0.78*R, 40), -0.3)], 'M_OH_Chrome'))
    c.stat.add(loft([(circ(0.78*R, 40), -0.2), (circ(0.78*R, 40), 0.05)], True, True, ('M_OH_Back',)*3))
    Rs = 0.74*R; zc = 1.2; th0 = math.radians(42)
    prof = [(-Rs, 0)]+[(-Rs*math.cos(t), Rs*math.sin(t)) for t in [math.radians(15*k) for k in range(1, 12)] if t < math.pi-th0]
    zl = Rs*math.cos(th0); rl = Rs*math.sin(th0)
    prof += [(zl, rl), (zl+0.3, rl*0.94), (zl+0.3, rl*0.82), (zl-0.4, rl*0.80), (zl-0.4, 0)]
    eb = c.part('', Ml=T(0, 0, zc), part='eyeball', motion='rotation (swivel, +-30 deg); aimed at the pedestal', rest='aimed')
    eb.add(lathe(prof, 32, mat='M_OH_Knob'), True)
    ln = c.part('_Lens', Ml=T(0, 0, zc), parent='', part='lens', legend='PEDESTAL FLOOD', colour='W', motion='rides with the eyeball', rest='-')
    ln.add(lathe([(zl-0.45, 0), (zl-0.45, rl*0.81), (zl-0.15, rl*0.81), (zl-0.05, rl*0.5), (zl-0.03, 0)], 32, mat='M_OH_FloodLens'), True)
    tgt = Vector(c.ex.get('aim', (0.0, 3.95, 2.30)))
    W = c.M @ T(0, 0, zc); d = (W.inverted().to_3x3() @ (tgt-W.translation)).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d); ang = q.angle
    if ang > math.radians(30): q = Quaternion(q.axis, math.radians(30))
    c.parts[-2]['rest_rot'] = tuple(q.to_euler()); c.parts[-2]['props']['aim_deg'] = round(math.degrees(ang), 1)
def k_rb(c):
    R = MM(c.ex.get('r', 13))/mm; col = c.ex.get('col')
    m = {'green': 'M_OH_Green', 'red': 'M_OH_Red'}.get(col, 'M_OH_LensGrey')
    c.stat.add(ring_loft([(circ(R+1.8, 32), -0.3), (circ(R+1.8, 32), 1.5), (circ(R+1.3, 32), 2.0), (circ(R+0.6, 32), 2.0),
                          (circ(R+0.3, 32), 1.6), (circ(R+0.3, 32), -0.3)], 'M_OH_Skirt'))
    c.stat.add(loft([(circ(R+0.3, 32), -0.2), (circ(R+0.3, 32), 0.05)], True, True, ('M_OH_Back',)*3))
    bt = c.part('', part='button', motion='push: location.z -1.5 mm', rest='out (0)')
    bt.add(lathe([(-2.0, 0), (-2.0, 0.86*R), (3.0, 0.86*R), (3.7, 0.80*R), (4.2, 0.55*R), (4.35, 0)], 32, mat=m), True)
    c.cg['_Click'] = (I4, box(-(R+2.0), R+2.0, -(R+2.0), R+2.0, -0.3, 5.5, 'M_OH_Click'))      # live panels: click spot over the skirt
    for suf, ps, lv in OS['lit_spec'](c.pid, c.cid, c.kind, c.ex):          # v3: lit round button (CVR TEST green)
        lt = c.part(suf, parent=ps, part='lamp', lamp=lv, msfs_node=1, colour='G', motion='rides with the button', rest='-')
        lt.add(lathe([(-1.9, 0), (-1.9, 0.86*R+0.06), (3.06, 0.86*R+0.06), (3.76, 0.80*R+0.06), (4.26, 0.55*R+0.06), (4.41, 0)], 32,
                     mat='M_OH_Lit'+{'green': 'G', 'red': 'R'}.get(col, 'W')), True)
def k_lamp(c):
    R = MM(c.ex.get('r', 8))/mm
    c.stat.add(ring_loft([(circ(R+1.4, 24), -0.3), (circ(R+1.4, 24), 1.4), (circ(R+0.9, 24), 1.8), (circ(R, 24), 1.8), (circ(R, 24), -0.3)], 'M_OH_Bezel'))
    ln = c.part('_Lens', part='lens', legend=c.cid, colour=c.ex.get('col', 'G'), motion='-', rest='-')
    ln.add(lathe([(0, 0), (0, R), (1.9, R), (2.6, 0.7*R), (2.9, 0)], 24, mat='M_OH_Leg'+c.ex.get('col', 'G')), True)
    for suf, ps, lv in OS['lit_spec'](c.pid, c.cid, c.kind, c.ex):           # live lamp: lit twin just outside the lens
        lt = c.part(suf, parent=ps, part='lamp', lamp=lv, msfs_node=1, colour=c.ex.get('col', 'G'), motion='-', rest='-')
        lt.add(lathe([(0, 0), (0, R+0.06), (1.95, R+0.06), (2.66, 0.7*R+0.06), (2.97, 0)], 24, mat='M_OH_Lit'+c.ex.get('col', 'G')), True)
def k_jack(c):
    R = MM(c.ex.get('r', 10))/mm
    c.stat.add(ring_loft([(circ(R+1.2, 24), -0.3), (circ(R+1.2, 24), 2.2), (circ(R+0.8, 24), 2.6), (circ(0.5*R, 24), 2.6),
                          (circ(0.5*R, 24), 1.0), (circ(0.5*R, 24), -0.3)], 'M_OH_Chrome'), True)
    c.stat.add(loft([(circ(0.5*R, 24), 0.9), (circ(0.5*R, 24), 1.05)], True, True, ('M_OH_Back',)*3))
CUTS = {}                                                                    # v0.22: per panel, hole cutters (MB, world coordinates)
def k_disp(c):
    # v0.22 (the author: 'landing elevation and voltage displays should be slightly recessed'): low flush bezel (0.5 mm) round a hole in
    # the panel; the window sits 2.6 mm below the panel face at the bottom of a dark well (was a 2.2 mm raised bezel with the window
    # 1.2 mm proud - the readout looked stuck on).  The hole is cut by bool_cut() when the panel plate is built.
    w, h = MM(c.ex['w'])/mm, MM(c.ex['h'])/mm; n = 3; RC = 0.6
    c.stat.add(ring_loft([(rr_loop(w/2+2.0, h/2+2.0, 1.2, n), -0.3), (rr_loop(w/2+2.0, h/2+2.0, 1.2, n), 0.3), (rr_loop(w/2+1.4, h/2+1.4, 0.9, n), 0.55),
                          (rr_loop(w/2+RC, h/2+RC, 0.5, n), 0.55), (rr_loop(w/2+RC, h/2+RC, 0.5, n), -3.4)], 'M_OH_Bezel'))
    Acc(c.M, CUTS.setdefault(c.pid, MB())).add(prism(rr_loop(w/2+RC+0.05, h/2+RC+0.05, 0.5, n), -PT/mm-1.5, 0.2, mats=('M_OH_Back',)*3), True)
    dp = c.part('_Disp', part='display', legend='7-segment', colour='G', motion='-', rest='-')
    dp.add(box(-w/2-RC, w/2+RC, -h/2-RC, h/2+RC, -3.4, -2.6, 'M_OH_Display'))
    uv = {'DC_VOLT_1': (0.0, 0.5), 'DC_VOLT_2': (0.5, 1.0), 'LAND_ELEV': (0.0, 1.0)}.get(c.cid)
    smat = 'M_OH_ELEV_Screen' if c.cid == 'LAND_ELEV' else 'M_OH_DCV_Screen'        # v3: LAND ELEV window -> VCockpit $OH_ELEV
    if OS['live'](c.pid) and uv:                                            # systems pass 1: gauge screen (panel.cfg $OH_DCV)
        sc = c.part('_Screen', parent='_Disp', part='screen', msfs_node=1, screen_uv=list(uv), motion='-', rest='-')
        zq = -1.8      # 0.8 mm above the window (v0.22: -2.6): the sim quantises the big static mesh coarsely - 0.06 mm z-fought (flicker)
        V = [(-w/2*mm, -h/2*mm, zq*mm), (w/2*mm, -h/2*mm, zq*mm), (w/2*mm, h/2*mm, zq*mm), (-w/2*mm, h/2*mm, zq*mm)]
        sc.add((V, [(0, 1, 2, 3)], [smat]))
# ---- guards
def stripes(acc, x0, x1, y0, y1, z, wd=3.0, per=6.2, ang=50):
    """black diagonal bands clipped to the rectangle (yellow-black guards, handout)"""
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); nx, ny = -uy, ux
    cx, cy = (x0+x1)/2, (y0+y1)/2; L = 100.0
    for j in range(-12, 13):
        px_, py_ = cx+nx*j*per, cy+ny*j*per
        pts = [(px_+ux*L-nx*wd/2, py_+uy*L-ny*wd/2), (px_+ux*L+nx*wd/2, py_+uy*L+ny*wd/2),
               (px_-ux*L+nx*wd/2, py_-uy*L+ny*wd/2), (px_-ux*L-nx*wd/2, py_-uy*L-ny*wd/2)]
        pl = clip_poly(pts, x0, x1, y0, y1)
        if len(pl) < 3: continue
        if sum(pl[i][0]*pl[(i+1) % len(pl)][1]-pl[(i+1) % len(pl)][0]*pl[i][1] for i in range(len(pl))) < 0: pl = pl[::-1]
        acc.add(loft([(pl, z-0.05), (pl, z+0.12)], True, True, ('M_OH_Stripe',)*3))
def k_grd(c):
    ex = c.ex; W, H = MM(ex['w'])/mm, MM(ex['h'])/mm; typ = ex.get('guard', 'cross'); und = ex.get('under', ('pb', ('', ''), None))
    n = 3
    if typ == 'cross':
        # guarded switch-light: normal bezel + cap + legends, red cross-bar cage hinged at its aft edge
        # v0.64 (the author's PAX SUPPLY close-up): outline round the whole guard (taller than wide, reaching below it), solid red hinge
        # bar across the top of the cage between two light hinge knuckles, no lift tabs unless the control asks for them (CAB DUMP)
        bezel_sq(c.stat, outline=False); sl_outline(c, ex.get('ol', (12.1, 13.6, -1.7)))
        cap = c.part('', part='cap', motion='push: location.z -1.8 mm (guard open)', rest='out (0)'); cap_sq(cap)
        legends(c, und[1], und[2], '')
        hx, hy = W/2, H/2; HY, HZ = hy-1.2, 4.6
        zb = (3.2 if (hx-1.2 < HOUSE[0] and hy-1.2 < HOUSE[1]) else 0.4)-HZ    # skirt bottom (hinge coords)
        for sx in (-1, 1):
            c.stat.add(box(min(sx*(hx-0.4), sx*(hx-3.4)), max(sx*(hx-0.4), sx*(hx-3.4)), HY-1.6, HY+1.4, 2.6, HZ, 'M_OH_GuardRed'))
            c.stat.add(cyl_x(sx*(hx-3.4), sx*(hx-0.4), HY, HZ, 1.1, 10, 'M_OH_GuardRed'))
            c.stat.add(cyl_x(min(sx*(hx-0.3), sx*(hx+0.7)), max(sx*(hx-0.3), sx*(hx+0.7)), HY, HZ, 1.35, 12, 'M_OH_Chrome'))   # v0.64: light knuckle caps (photo)
        gd = c.part('_Guard', Ml=T(0, HY, HZ), part='guard', motion='rotation_euler.x: open = -95 deg', rest='closed (0)')
        oy = -HY
        lp = lambda a_, b_, r: [(x, y+oy) for x, y in rr_loop(a_, b_, r, n)]
        # v0.64: cage band 1.7 mm (was 2.6) and cross bars 1.3 mm (was 1.8) - the photo's cage is open, thin bars
        gd.add(ring_loft([(lp(hx, hy, 1.4), zb), (lp(hx, hy, 1.4), 1.6), (lp(hx-0.5, hy-0.5, 0.9), 2.1),
                          (lp(hx-1.7, hy-1.7, 0.8), 2.1), (lp(hx-1.7, hy-1.7, 0.8), 0.7), (lp(hx-1.2, hy-1.2, 1.0), 0.7),
                          (lp(hx-1.2, hy-1.2, 1.0), zb)], 'M_OH_GuardRed'), True)
        gd.add(box(-0.65, 0.65, oy-hy+1.4, oy+hy-1.4, 0.7, 2.0, 'M_OH_GuardRed'))         # cross bars (handout / photo)
        gd.add(box(-hx+1.4, hx-1.4, oy-0.65, oy+0.65, 0.7, 2.0, 'M_OH_GuardRed'))
        gd.add(cyl_x(-(hx-3.6), hx-3.6, 0.0, 0.0, 1.1, 10, 'M_OH_GuardRed'))
        gd.add(box(-(hx-1.2), hx-1.2, -4.2, 0.6, 0.7, 2.1, 'M_OH_GuardRed', r=0.4))      # v0.64: hinge bar across the top (photo)
        c.cg['_GuardClick'] = (T(0, HY, HZ), box(-hx-0.5, hx+0.5, oy-hy-3.0, oy+hy+0.5, zb-0.3, 2.6, 'M_OH_Click'))   # rides with the guard
        for sx in ((-1, 1) if ex.get('tabs', True) else ()):   # v3: two lift tabs on the forward edge (handout / photo 'CAB DUMP')
            gd.add(box(min(sx*0.6, sx*0.42*hx), max(sx*0.6, sx*0.42*hx), oy-hy-2.6, oy-hy+1.0, 1.1, 2.1, 'M_OH_GuardRed', r=0.4))
    else:
        hood_guard(c)
# ---- yellow / black striped hood guards (v3, the author: "the covered switch on the electrical panel is currently incorrect").  Handout
#      (TRU, DROP-OUT) + photos 'overhead panel.jpg' / cockpit 2026: a striped lid hinged on a dark U-shaped base (bar across the aft end,
#      cheeks down both sides of the aft part); the lid is narrower between the cheeks and full width forward of them (the 'shoulder'
#      in the handout); its forward part is a hood with side skirts over the toggle; a keyhole slot (round end on the toggle) lets the
#      lever stick out in its guarded position - TRU: OFF (lever forward), slot open to the forward edge; DROP-OUT: AUTO (lever to the
#      left), slot open to the left edge.  Closing the lid forces the lever back (oh_sys click code).  Dimensions: handout, mm
#      relative to the control position; heights ESTIMATED (photos).
HOOD_ZT, HOOD_T, HOOD_SK, HOOD_CL = 11.0, 1.6, 1.6, 6.4      # lid top, lid thickness, skirt bottom, skirt clearance round the toggle
def hood_loop(hd, yp, tog, r=3.8, g=0.2):
    """lid outline (CCW, mm) with the keyhole slot, the convex stripe pieces and the lower (hood) polygon"""
    x0, x1, ysh, ch = hd['x0'], hd['x1'], hd['ysh'], hd.get('ch', 1.3); r = hd.get('r', r)
    ix0, ix1 = x0+ch+g, x1-ch-g
    low = [(x0, ysh)]+[tuple(p) for p in hd['low']]+[(x1, ysh)]            # lower part, convex (left side down, across, right side up)
    xc, yc = tog
    arc = lambda a0, a1, n=14: [(xc+r*math.cos(math.radians(a0+(a1-a0)*k/n)), yc+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
    out = [(ix0, yp), (ix0, ysh)]
    if hd['slot'] == 'down':                                               # slot through the forward (bottom) edge: split the bottom run
        yb = min(p[1] for p in low)
        for i, p in enumerate(low):
            out.append(p)
            q = low[(i+1) % len(low)]
            if abs(p[1]-yb) < 1e-6 and abs(q[1]-yb) < 1e-6 and p[0] < xc < q[0]:
                out += [(xc-r, yb)]+arc(180, 0)+[(xc+r, yb)]
    else:                                                                  # slot through the left edge
        out.append(low[0]); out += [(x0, yc+r)]+arc(90, -90)+[(x0, yc-r)]; out += low[1:]
    out += [(ix1, ysh), (ix1, yp)]
    i0 = 0.45
    L = offset(ccw(low), -i0)
    BIG = 99.0
    rect = lambda a, b, c_, d: [(a, c_), (b, c_), (b, d), (a, d)]
    if hd['slot'] == 'down':
        cut = [rect(-BIG, BIG, yc+r+i0, ysh-i0), rect(-BIG, xc-r-i0, -BIG, yc+r+i0), rect(xc+r+i0, BIG, -BIG, yc+r+i0)]
    else:
        cut = [rect(-BIG, BIG, yc+r+i0, ysh-i0), rect(-BIG, BIG, -BIG, yc-r-i0), rect(xc+r+i0, BIG, yc-r-i0, yc+r+i0)]
    pieces = [rect(ix0+i0, ix1-i0, ysh+i0, yp-1.0)]+[clip_convex(L, q) for q in cut]
    return out, [pc for pc in pieces if len(pc) >= 3], low
def stripes_in(acc, pieces, z, wd=2.3, per=6.0, ang=45.0, ph=0.5, org=(0.0, 0.0)):
    """black diagonal bands (handout: '/' at 45 deg, 2.2 mm black / 3.7 mm yellow, phase as drawn) clipped to convex pieces"""
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); nx, ny = -uy, ux; L = 60.0
    for j in range(-12, 13):
        px_, py_ = org[0]+nx*(j+ph)*per, org[1]+ny*(j+ph)*per
        band = [(px_-ux*L-nx*wd/2, py_-uy*L-ny*wd/2), (px_+ux*L-nx*wd/2, py_+uy*L-ny*wd/2),
                (px_+ux*L+nx*wd/2, py_+uy*L+ny*wd/2), (px_-ux*L+nx*wd/2, py_-uy*L+ny*wd/2)]
        for pc in pieces:
            pl = clip_convex(band, ccw(pc))
            if len(pl) >= 3: acc.add(loft([(ccw(pl), z-0.05), (ccw(pl), z+0.10)], True, True, ('M_OH_Stripe',)*3))
def wall_strip(acc, loop, keep, z0, z1, t, mat):
    """skirt: wall t mm thick inside the closed CCW loop, built per segment where keep(p, q)"""
    D = densify(loop, 1.2/1.0); inner = offset(D, -t); n = len(D)
    for i in range(n):
        j = (i+1) % n; p, q = D[i], D[j]
        if not keep(p, q): continue
        lp = [p, inner[i], inner[j], q]
        if sum(lp[k][0]*lp[(k+1) % 4][1]-lp[(k+1) % 4][0]*lp[k][1] for k in range(4)) < 0: lp = lp[::-1]
        acc.add(loft([(lp, z0), (lp, z1)], True, True, (mat,)*3))
def hood_guard(c):
    ex = c.ex; hd = ex['hood']; und = ex['under']; tog = tuple(ex.get('tog', (0.0, 0.0)))
    x0, x1, ytop, ysh, ch = hd['x0'], hd['x1'], hd['ytop'], hd['ysh'], hd.get('ch', 1.3)
    zt, th = HOOD_ZT, HOOD_T; zp = zt-th/2; yp = ytop-ch-th/2-0.2                # pivot: knuckle axis at the lid's aft end
    htog = und[0] == 'htog'
    # toggle (no plate, no painted ring under a guard: washer, nut, bushing)
    k_tog(c, under=True, Mbase=T(tog[0], tog[1], 0.0), rest=und[1], small=False, axis='y' if htog else 'x', plate='washer')
    # static base: light hinge cheeks + bar across the aft end + pin; v0.64 (the author's TRU / DROP-OUT close-ups): the base is a solid
    # black block under the lid's upper part (seen round the lid edges), the cheeks are bright metal
    for a_, b_ in ((x0, x0+ch), (x1-ch, x1)):
        c.stat.add(box(a_, b_, ysh+0.2, ytop, 0.0, zt, 'M_OH_Chrome', r=0.3))
    c.stat.add(box(x0+ch-0.05, x1-ch+0.05, ysh+0.2, yp-th/2-0.4, 0.0, zp-th/2-0.4, 'M_OH_Bezel', r=0.3))
    c.stat.add(cyl_x(x0-0.15, x0+0.1, yp, zp, 0.75, 12, 'M_OH_Chrome')); c.stat.add(cyl_x(x1-0.1, x1+0.15, yp, zp, 0.75, 12, 'M_OH_Chrome'))   # pin heads
    c.stat.add(box(x0+ch-0.05, x1-ch+0.05, yp+th/2+0.2, ytop, 0.0, zp+0.2, 'M_OH_Bezel', r=0.3))
    c.stat.add(cyl_x(x0+0.2, x1-0.2, yp, zp, 0.45, 10, 'M_OH_Chrome'))
    # lid (moving): plate with the keyhole, knuckle round the pin, skirts, stripes
    loop, pieces, low = hood_loop(hd, yp, tog)
    gd = c.part('_Guard', Ml=T(0, yp, zp), part='guard', motion='rotation_euler.x: open = -95 deg (pivot on the aft edge)', rest='closed (0)')
    sh = lambda pl: [(x, y-yp) for x, y in pl]
    gd.add(prism(ccw(sh(loop)), -th/2, th/2, bev=0.35, nb=2, mats=('M_OH_GuardYel',)*3), True)
    gd.add(cyl_x(x0+ch+0.25, x1-ch-0.25, 0.0, 0.0, th/2, 14, 'M_OH_GuardYel'), True)
    near = lambda p, q: math.hypot((p[0]+q[0])/2-tog[0], (p[1]+q[1])/2-tog[1]) < HOOD_CL
    keep = lambda p, q: not ((p[1]+q[1])/2 > ysh+0.05 or near(p, q))
    wall_strip(gd, ccw(sh(loop)), lambda p, q: keep((p[0], p[1]+yp), (q[0], q[1]+yp)), HOOD_SK-zp, -th/2+0.05, 1.0, 'M_OH_GuardYel')
    stripes_in(gd, [sh(pc) for pc in pieces], th/2, ph=hd.get('ph', 0.5), org=(0.0, -yp))          # bands phased on the control centre (handout)
    c.cg['_GuardClick'] = (T(0, yp, zp), box(x0-0.5, x1+0.5, min(p[1] for p in low)-yp-0.5, 0.8, HOOD_SK-zp, th/2+1.5, 'M_OH_Click'))
# ---- circuit breakers (v3): one control per breaker, from the handout transcription (sys/cb_gen.py -> oh_geom C['CB']): light-grey
#      hex nut 14.4 mm across corners, white or black collar, black button with the amperage in white; the button pulls out 4 mm and
#      shows a white band (oh_sys: L:DO328_OH_CB_<id>, 1 = pulled).  C2 is a blank grey plug.  Sizes from the handout (+-0.5 mm).
def k_cb(c):
    ex = c.ex
    if ex.get('blank'):
        c.stat.add(lathe([(0, 0), (0, 6.6), (1.6, 6.6), (2.3, 6.1), (2.6, 5.2), (2.6, 0)], 32, mat='M_OH_LensGrey'), True)
        c.stat.add(lathe([(2.55, 0), (2.55, 2.0), (2.7, 2.0), (2.7, 0)], 20, mat='M_OH_Back'), True)
        return
    c.stat.add(prism(circ(7.2, 6), 0.0, 2.0, bev=0.3, nb=1, mats=('M_OH_Nut',)*3), True)                       # hex nut
    c.stat.add(lathe([(1.9, 0), (1.9, 5.9), (2.8, 5.9), (3.1, 5.4), (3.1, 0)], 32,
                     mat='M_OH_CBWhite' if ex.get('collar') == 'W' else 'M_OH_CBBlack'), True)                     # collar
    c.stat.add(lathe([(2.9, 0), (2.9, 3.9), (7.0, 3.9), (7.0, 0)], 24, mat='M_OH_CBWhite'), True)               # pulled-indicator band
    bt = c.part('', part='button', motion='location.z: pulled +4 mm', rest='in (0)', legend=' / '.join(ex.get('lab', ())), amps=ex.get('amps', ''))
    bt.add(lathe([(3.0, 0), (3.0, 4.6), (8.0, 4.6), (8.6, 4.2), (8.9, 3.2), (9.0, 0)], 32, mat='M_OH_CBBlack'), True)
    if ex.get('amps'): bt.add(text_vfm(ex['amps'], 2.8, 0.0, 0.0, 9.03, 'M_OH_White', wmax=6.6))
    c.cg['_Click'] = (I4, box(-7.6, 7.6, -7.6, 7.6, -0.3, 10.5, 'M_OH_Click'))
def wire(c):
    """live panels (oh_sys): animation props on the moving parts (read by msfs_export.py) and invisible click spots"""
    for a in OS['anim_spec'](c.pid, c.cid, c.kind, c.ex):
        for pt in c.parts:
            if pt['suf'] == a['suf']: pt['props'].update(anim_clip=a['clip'], anim_kind=a['akind'], anim_keys=[float(k) for k in a['keys']])
    for k in OS['click_spec'](c.pid, c.cid, c.kind, c.ex):
        Ml, vfm = c.cg.get(k['suf']) or (I4, box(-10.9, 10.9, -10.45, 10.45, -0.3, CAP_TOP+1.0, 'M_OH_Click'))   # switch-light bezel
        c.part(k['suf'], Ml=Ml, parent=k['parent'], part='click', msfs_node=1, click_var=OS['ctl_var'](c.cid), tooltip=k['tip'],
               motion='-', rest='-').add(vfm)
KIND = dict(pb=k_pb, pbv=k_pb, ann=lambda c: k_pb(c, ann=True), fire=k_fire, tog=k_tog, land=k_land, knob=k_knob, knobr=k_knobr,
            pot=k_pot, pot2=k_pot2, hexk=k_hexk, flood=k_flood, rb=k_rb, lamp=k_lamp, jack=k_jack, disp=k_disp, grd=k_grd, loop=k_loop, cb=k_cb)
# =================================================================== build the panels
made = []; info = {}; CTL_STAT = {}; PARTS = {}
DZ_SLOT = {}
try:
    for (x, y, w, h, sl) in json.load(open(SCR+r"\oh_dz_slots.json")): DZ_SLOT[(round(x), round(y))] = sl
except Exception: pass
def slot_of(px, py):
    best = '\\'; bd = 9e9
    for (x, y), sl in DZ_SLOT.items():
        d = (x-px)**2+(y-py)**2
        if d < bd: bd, best = d, sl
    return best if bd < 100 else '\\'
HOUSED = ('pb', 'pbv', 'ann')
def housings(pid):
    """(px, py) of every switch-light housing on a panel (cross guards included)"""
    return [(cx_, cy_) for (cid, kind, cx_, cy_, ex) in G['CONTROLS'].get(pid, [])
            if kind in HOUSED or (kind == 'grd' and ex.get('guard') == 'cross')]
def fix_art(pid):
    """v0.64: copy of the panel artwork with every axis-aligned mimic line / bus-bar end that meets a switch-light housing (ends
    within 4 px outside its v0.63 edge, 26 x 25 px, or anywhere inside it) set to end under the wall of the smaller v0.64 housing
    (wall 8.6 - 10.15 mm across, 8.0 - 9.8 mm up / down): end point 9.6 / 9.4 mm from the centre, square cap w/2 beyond it - neither
    short of the housing nor showing in the gap round the cap"""
    import copy
    A = copy.deepcopy(OA['ART'].get(pid, {})); H = housings(pid); n = [0]
    EX, EY = 9.6/(S*1000.0), 9.4/(S*1000.0)
    def fit(x, y, ox, oy):
        for (cx_, cy_) in H:
            dx, dy = x-cx_, y-cy_
            if abs(dx) > 30 or abs(dy) > 29: continue
            if abs(ox-x) < 1e-6 and abs(dx) < 22 and abs(oy-cy_) > abs(dy) and abs(dy) > 1.0:    # vertical, from above / below
                n[0] += 1; return x, cy_+math.copysign(EY, dy)
            if abs(oy-y) < 1e-6 and abs(dy) < 21 and abs(ox-cx_) > abs(dx) and abs(dx) > 1.0:    # horizontal, from the side
                n[0] += 1; return cx_+math.copysign(EX, dx), y
        return x, y
    for key in ('lines', 'thick', 'glines', 'small_lines'):
        out = []
        for t_ in A.get(key, []):
            x0, y0, x1, y1 = t_[:4]
            a_ = fit(x0, y0, x1, y1); b_ = fit(x1, y1, x0, y0)
            out.append(tuple(a_)+tuple(b_)+tuple(t_[4:]))
        if key in A: A[key] = out
    bars = []
    for (x0, x1, y, rl, rr) in A.get('bars', []):
        if not rl: x0 = fit(x0, y, x1, y)[0]
        if not rr: x1 = fit(x1, y, x0, y)[0]
        bars.append((x0, x1, y, rl, rr))
    if 'bars' in A: A['bars'] = bars
    FIXED_ENDS[pid] = n[0]
    return A
FIXED_ENDS = {}; LABEL_BOX = {}
# ---- v0.64 label fitter.  the author's close-ups put the silk-screen labels at 4.0 mm (titles 4.5 mm) - the handout drew them 2.7 / 4.1.
#      On the photographed panels (ELECTRIC, OXY / ECS) they fit as placed.  Elsewhere the handout positions were drawn round the
#      smaller lettering, so every label is checked against the panel's control footprints, mimic lines, fasteners, other labels and
#      the panel edge: at 4.0 / 4.5 mm if it is clear (or clear after a vertical nudge of up to 4 px = 1.7 mm, within the handout's
#      accuracy), else the largest size that is clear (down to the v0.63 size, where it was before).
MMPX = S*1000.0                       # mm per handout px
def footprints(pid):
    """control footprints on a panel, handout px: ('r', x0, x1, y0, y1) / ('c', x, y, r)"""
    out = []; f = lambda mm_: mm_/MMPX
    for (cid, kind, x, y, ex) in G['CONTROLS'].get(pid, []):
        if kind in ('pb', 'pbv', 'ann'):
            hx_, hy_ = ((OUTL[0]+0.25, OUTL[1]+0.25) if ex.get('outline', True) else HOUSE); out.append(('r', x-f(hx_), x+f(hx_), y-f(hy_), y+f(hy_)))
        elif kind == 'grd':
            if ex.get('guard') == 'cross':
                hx_, hy_, dy_ = ex.get('ol', (12.1, 13.6, -1.7)); out.append(('r', x-f(hx_+0.25), x+f(hx_+0.25), y-f(dy_)-f(hy_+0.25), y-f(dy_)+f(hy_+0.25)))
            else:
                hd = ex['hood']; lo = min(q[1] for q in hd['low']); out.append(('r', x+f(hd['x0']-0.5), x+f(hd['x1']+0.5), y-f(hd['ytop']+0.5), y-f(lo-0.5)))
        elif kind in ('tog', 'land'):
            k_ = 0.72 if ex.get('small') else 1.0
            if ex.get('plate') == 'oval': out.append(('r', x-f(5.0*k_), x+f(5.0*k_), y-f(7.4*k_), y+f(7.4*k_)))
            else: out.append(('c', x, y, f(9.0*k_)))
        elif kind == 'knob':
            R_ = ex.get('r', 26)
            if ex.get('arcs'):                                             # TEMP SEL: skirt + the painted arcs (above the 4:30 - 7:30 ends)
                out.append(('c', x, y, R_)); out.append(('r', x-f(18.4), x+f(18.4), y-f(18.4), y+f(12.4)))
            else: out.append(('c', x, y, R_*(1.0 if ex.get('skirt') else 1.02)))     # pointer bar tip at 1.01 R
        elif kind in ('knobr', 'flood'): out.append(('c', x, y, ex.get('r', 30)))
        elif kind == 'pot': out.append(('c', x, y, 1.12*ex.get('r', 20)))
        elif kind == 'pot2': out.append(('c', x, y, 1.15*ex.get('r', 20)))
        elif kind == 'hexk': out.append(('c', x, y, 0.98*ex.get('r', 26)))
        elif kind == 'rb': out.append(('c', x, y, ex.get('r', 13)+f(1.8)))
        elif kind == 'lamp': out.append(('c', x, y, ex.get('r', 8)+f(1.4)))
        elif kind == 'jack': out.append(('c', x, y, ex.get('r', 10)+f(1.2)))
        elif kind == 'disp': out.append(('r', x-ex['w']/2-f(2.0), x+ex['w']/2+f(2.0), y-ex['h']/2-f(2.0), y+ex['h']/2+f(2.0)))
        elif kind == 'fire': out.append(('r', x-f(25.7), x+f(25.7), y-f(24.5), y+f(12.6)))
        elif kind == 'cb': out.append(('c', x, y, f(7.2)))
        elif kind == 'loop': out.append(('r', x-f(4.6), x+f(4.6), y-f(9.0), y+f(9.0)))
    for (fx, fy, k_) in G['FASTENERS'].get(pid, []): out.append(('c', fx, fy, f(4.0)))
    return out
def _hit(b, o, m):
    x0, x1, y0, y1 = b
    if o[0] == 'r': return x0 < o[2]+m and o[1]-m < x1 and y0 < o[4]+m and o[3]-m < y1
    cx_, cy_, r_ = o[1], o[2], o[3]+m; dx = max(x0-cx_, 0, cx_-x1); dy = max(y0-cy_, 0, cy_-y1); return dx*dx+dy*dy < r_*r_
def _hit_seg(b, sg, m):
    ax, ay, bx, by, hw = sg; return _hit(b, ('r', min(ax, bx)-hw, max(ax, bx)+hw, min(ay, by)-hw, max(ay, by)+hw), m)
FITLOG = {}
OH_KEEP_ARIAL = ('CB',)
def fit_labels(pid, prect, A):
    """returns the labels list with absolute caps ('abs') and nudged positions; log in FITLOG[pid]"""
    TT = OA['CAP_TITLE']; CM = OA['CAP_MAP']; HX = A.get('hx', OA['LBL_HX']); m_ = 0.35/MMPX
    obs = footprints(pid)
    segs = [(t_[0], t_[1], t_[2], t_[3], (t_[4] if len(t_) > 4 else w)/2/MMPX)
            for key, w in (('lines', OA['LW']), ('thick', 2.0), ('small_lines', 1.0), ('glines', OA['LW']), ('rlines', OA['LW']))
            for t_ in A.get(key, [])]
    H_ = 2*OA['BAR_T']+OA['BAR_GAP']
    segs += [(x0, y, x1, y, H_/2/MMPX) for (x0, x1, y, rl, rr) in A.get('bars', [])]
    for (kx, ky, r0, r1, angs) in A.get('ticks', []):                      # detent ticks round knobs
        for ag in angs:
            t_ = math.radians(ag); segs.append((kx+math.sin(t_)*r0, ky-math.cos(t_)*r0, kx+math.sin(t_)*r1, ky-math.cos(t_)*r1, 0.4/MMPX))
    for vt in A.get('vtext', []):                                          # letter stacks as obstacles
        vc = (vt[4] if len(vt) > 4 else OA['CAP_VTEXT'])/MMPX
        for k_ in range(len(vt[0])): obs.append(('r', vt[1]-vc*0.45, vt[1]+vc*0.45, vt[2]+k_*vt[3]-vc/2, vt[2]+k_*vt[3]+vc/2))
    px0, py0, px1, py1 = prect; edge = 2.0/MMPX
    placed = []; out = []; log = []
    labs = A.get('labels', [])
    order = sorted(range(len(labs)), key=lambda i: -labs[i][3])            # titles first
    res = [None]*len(labs)
    for i in order:
        lab = labs[i]; txt, x, y, cap, wpx = lab[:5]; opt = lab[5] if len(lab) > 5 else ''
        title = cap >= TT-1e-6; c0 = CM.get(cap, cap); face = A.get('title_face') if title else None
        def width(c_):                                                     # a smaller size keeps the letter proportions
            if wpx and (not title or 'fit' in opt): return wpx*c_/c0
            nat = text_w(txt, c_, face, HX)/MMPX; return min(nat, wpx) if wpx else nat
        best = None; steps = int(round((c0-cap)/0.2))
        for j in range(steps+1):
            c_ = c0-0.2*j if j < steps else cap; w_ = width(c_); h_ = c_/MMPX
            for sh in [0.0]+[s_*d for d in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0) for s_ in (1, -1)]:
                b = (x-w_/2, x+w_/2, y+sh-h_/2, y+sh+h_/2)
                if b[0] < px0+edge or b[1] > px1-edge or b[2] < py0+edge or b[3] > py1-edge: continue
                if any(_hit(b, o, m_) for o in obs) or any(_hit_seg(b, sg, m_) for sg in segs) or any(_hit(b, ('r',)+pb, m_) for pb in placed): continue
                best = (c_, sh, b); break
            if best: break
        if best is None:                                                   # as v0.63 (it was there before)
            w_ = width(cap); h_ = cap/MMPX; best = (cap, 0.0, (x-w_/2, x+w_/2, y-h_/2, y+h_/2)); log.append((txt, 'kept v0.63 size'))
        elif best[0] < c0-1e-6 or best[1]: log.append((txt, round(best[0], 1), best[1]))
        placed.append(best[2]); res[i] = (txt, x, y+best[1], best[0], (wpx*best[0]/c0 if (wpx and (not title or 'fit' in opt)) else wpx), (opt+',abs'))
    FITLOG[pid] = log
    return res
def label_boxes(A):
    """v0.64 check: label extents in handout px (x0, x1, y0, y1, text) as built (cap map, fitted widths)"""
    TT = OA['CAP_TITLE']; CM = OA['CAP_MAP']; out = []
    for lab in A.get('labels', [])+A.get('mlabels', []):
        txt, px_, py_, cap, wpx = lab[:5]; opt_ = lab[5] if len(lab) > 5 else ''; cm_ = cap if 'abs' in opt_ else CM.get(cap, cap); c2 = cm_/(S*1000.0)
        w = (wpx if wpx and (len(lab) > 5 or cap < TT-1e-6) else min(wpx or 1e9, text_w(txt, cm_, A.get('title_face') if cap >= TT-1e-6 else None, OA['LBL_HX'])/(S*1000.0)))
        out.append((px_-w/2, px_+w/2, py_-c2/2, py_+c2/2, txt))
    return out
def link_part(ob, parent):
    ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4)
for p in G['PANELS']:
    pid = p['id']; C_P = coll("OH_"+pid, C_OH); blog("panel "+pid)
    mb = MB(); pm = MB(); poly = panel_outline(p); plate(pm, poly, m=p.get('mat', 'M_OH_Panel'))   # v0.22: plate apart (holes)
    for (fx, fy, kind) in G['FASTENERS'].get(pid, []): fastener(mb, fx, fy, kind, slot_of(fx, fy))
    ctls = []
    ART_CUR.clear(); ART_CUR.update(fix_art(pid))                              # v0.64: line ends under the smaller housings
    # v0.64: the CB panel keeps its v0.63 lettering (Arial Bold, stretched to the handout widths) - no close-up of it yet
    if pid in OH_KEEP_ARIAL: leg_face('arial'); ART_CUR.update(hx=1.0, track=False)
    else: leg_face(globals().get('OH_FACE', 'din'))
    for (cid, kind, cxp, cyp, ex) in G['CONTROLS'].get(pid, []):
        c = Ctl(pid, cid, kind, cxp, cyp, ex); KIND[kind](c); wire(c); ctls.append(c)
        mb.merge(c.stat.mb); CTL_STAT[pid+'/'+cid] = c.stat.mb
    if pid in CUTS: pm = bool_cut(pm, CUTS[pid], C_P, '_OHCUT_'+pid); blog("panel %s: %d display hole(s) cut" % (pid, len(CUTS[pid].f)//10))
    mb.merge(pm)
    if pid in OA['ART']:                                                       # v2.1: silk-screen artwork, 0.35 mm proud of the face
        if globals().get('OH_FIT', True): ART_CUR['labels'] = fit_labels(pid, p['rect'], ART_CUR)   # v0.64 label sizes
        ax_, ay_ = (p['rect'][0]+p['rect'][2])/2, (p['rect'][1]+p['rect'][3])/2
        Acc(FRAME(ax_, ay_), mb).add(art_vfm(ART_CUR, ax_, ay_, S*1000.0, 0.35, 'M_OH_Paint', OA, 'M_OH_PaintGreen'))
        LABEL_BOX[pid] = label_boxes(ART_CUR)
    x0, y0, x1, y1 = p['rect']; cy = (y0+y1)/2; cx = (x0+x1)/2
    Mp = FRAME(cx, min(max(cy, y0+1), y1-1) if p.get('shape', 'rect') == 'rect' else y0+5)
    ob = mb.build("OH_%s_Panel" % pid, C_P, frame=Mp, sharp=40)
    nf = G['FASTENERS'].get(pid, [])
    ob["detail"] = ("Overhead sub-panel '%s' (colour handout overhead page: outline %s px, %.0f x %.0f mm) with its %d fasteners as drawn "
                    "and the FIXED parts of its controls (bezels, nuts, bushings, housings, hinge knuckles); moving parts are child objects"
                    % (p['label'], p['rect'], (x1-x0)*S*1000, (y1-y0)*S*1000, len(nf)))
    made.append(ob.name); info[pid] = dict(fasteners=len(nf), controls=len(ctls), parts=0)
    for c in ctls:
        objs = {}; Wp = {}
        for pt in c.parts:
            nm = "OH_%s_%s%s" % (pid, c.cid, pt['suf'])
            o = pt['acc'].mb.build(nm, C_P, frame=pt['W'], sharp=40)
            if pt['parent'] is None or pt['parent'] not in objs: par, PW = ob, Mp
            else: par, PW = objs[pt['parent']], Wp[pt['parent']]
            link_part(o, par); o.matrix_basis = PW.inverted() @ pt['W']; Wp[pt['suf']] = pt['W']
            if 'rest_rot' in pt:
                o.rotation_mode = 'XYZ'; o.rotation_euler = pt['rest_rot']
            o["control"] = c.cid; o["kind"] = c.kind; o["panel"] = pid
            for k_, v_ in pt['props'].items(): o[k_] = v_
            if pt['props'].get('part') == 'click': o.display_type = 'WIRE'; o.hide_set(True)      # invisible in the sim
            if pt['props'].get('part') == 'lamp': o.hide_set(True)                                 # lit twin: shown by the sim
            if 'screen_uv' in pt['props']:                                                          # gauge UVs (u range, v 0..1)
                u0, u1 = pt['props']['screen_uv']; me = o.data; uvl = me.uv_layers.new(name='UVMap')
                xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
                x0_, x1_, y0_, y1_ = min(xs), max(xs), min(ys), max(ys)
                for lp in me.loops:
                    co = me.vertices[lp.vertex_index].co
                    uvl.data[lp.index].uv = (u0+(co.x-x0_)/(x1_-x0_)*(u1-u0), (co.y-y0_)/(y1_-y0_))
            objs[pt['suf']] = o; made.append(o.name); info[pid]['parts'] += 1; PARTS[o.name] = pid+'/'+c.cid
blog("panels done, %d objects" % len(made))
# ------------------------------------------------------------------ grille panel (aft of the CB panel, own plane)
GR = G['GRILLE']; C_G = coll("OH_GRILLE", C_OH)
def py_of_sta(sta): return G['Y_AFT']-(sta-G['STA_AFT'])/math.cos(gam)/S
gy0, gy1 = py_of_sta(GR['y'][1]), py_of_sta(GR['y'][0])
mb = MB(); plate(mb, [(XC-GR['hw']/S, gy0), (XC+GR['hw']/S, gy0), (XC+GR['hw']/S, gy1), (XC-GR['hw']/S, gy1)])
q0, q1 = py_of_sta(GR['gy'][1]), py_of_sta(GR['gy'][0])
for k, (bl0, bl1) in enumerate(GR['grilles']):
    m = 'M_OH_GrilleLight' if k == 1 else 'M_OH_Grille'
    xa, xb = XC-bl1/S, XC-bl0/S
    for (u0, u1, v0, v1) in ((xa, xb, q0, q0+8), (xa, xb, q1-8, q1), (xa, xa+8, q0, q1), (xb-8, xb, q0, q1), ((xa+xb)/2-3, (xa+xb)/2+3, q0, q1)):
        acc = Acc(FRAME((u0+u1)/2, (v0+v1)/2), mb); hu, hv = MM(u1-u0)/2/mm, MM(v1-v0)/2/mm
        acc.add(box(-hu, hu, -hv, hv, 0.0, 4.0, m, r=0.4))
    ns = int(MM(q1-q0)/0.012)
    for j in range(1, ns):
        vv = q0+(q1-q0)*j/ns; acc = Acc(FRAME((xa+xb)/2, vv), mb); hu = MM(xb-xa)/2/mm-3.0
        acc.add(box(-hu, hu, -1.1, 1.1, 0.0, 3.6, m, r=0.3))
    acc = Acc(FRAME((xa+xb)/2, (q0+q1)/2), mb); hu, hv = MM(xb-xa)/2/mm-2.0, MM(q1-q0)/2/mm-2.0
    acc.add(box(-hu, hu, -hv, hv, -0.8, -0.2, 'M_OH_Back'))
og = mb.build("OH_GRILLE_Panel", C_G, frame=FRAME(XC, (gy0+gy1)/2), sharp=40)
og["detail"] = ("Grille panel between the CB panel and the crew hatch (STA %.2f-%.2f), three louvred grilles with the centre one light "
                "(the author's video frame 'vid_overhead_cb'); in its own plane - sizes ESTIMATED" % GR['y'])
made.append(og.name)
# ------------------------------------------------------------------ console: walls from the panel edges up to the lining + back plate
mb = MB()
perim_px = [(X0, gy0), (X0, G['Y_AFT']), (X0, G['Y_FOLD']), (X0, 1653.0), (G['FWD_X'][0], G['Y_FWD']), (G['FWD_X'][1], G['Y_FWD']),
            (X1, 1653.0), (X1, G['Y_FOLD']), (X1, G['Y_AFT']), (X1, gy0)]
ring = densify(perim_px, 10.0)
RIM, WT = G['RIM'], G['WALL_T']
bot = [P(x, y, RIM) for x, y in ring]
nr = len(bot); cen = sum(bot, Vector())/nr
def hn(i, j):
    d = bot[j]-bot[i]; d.z = 0.0
    if d.length < 1e-9: return None
    n = Vector((d.y, -d.x, 0)).normalized()
    if n.dot(Vector((bot[i].x-cen.x, bot[i].y-cen.y, 0))) < 0: n = -n
    return n
outn = []
for i in range(nr):
    n1 = hn(i-1 if i > 0 else nr-1, i); n2 = hn(i, (i+1) % nr); n1 = n1 or n2; n2 = n2 or n1
    nv = (n1+n2).normalized(); c_ = max(0.4, nv.dot(n1)); outn.append(nv/c_)
wall_dz = []; Vw = []
for i in range(nr):
    bi = bot[i]; bo = bi+outn[i]*WT
    zi = lz(bi.y, bi.x); zo = lz(bo.y, bo.x)
    zi = (zi if zi is not None else bi.z+0.03)+0.004; zo = (zo if zo is not None else bo.z+0.03)+0.004
    wall_dz.append(zi-0.004-bi.z)
    Vw += [tuple(bi), tuple(bo), (bo.x, bo.y, zo), (bi.x, bi.y, zi)]
Fw = []
for i in range(nr):
    j = (i+1) % nr; a_, b_ = 4*i, 4*j
    Fw += [(a_, b_, b_+1, a_+1), (a_+1, b_+1, b_+2, a_+2), (a_+2, b_+2, b_+3, a_+3), (a_+3, b_+3, b_, a_)]
mb.add(Vw, Fw, 'M_OH_Wall', smooth=False)
grl = [(X0, gy0), (X1, gy0), (X1, G['Y_AFT']), (X0, G['Y_AFT'])]
aft = [(X0, G['Y_AFT']), (X1, G['Y_AFT']), (X1, G['Y_FOLD']), (X0, G['Y_FOLD'])]
fwd = [(X0, G['Y_FOLD']), (X1, G['Y_FOLD']), (X1, 1653.0), (G['FWD_X'][1], G['Y_FWD']), (G['FWD_X'][0], G['Y_FWD']), (X0, 1653.0)]
for poly in (grl, aft, fwd):
    n = len(poly); V = [tuple(P(x, y, -PT-0.0012)) for x, y in poly]+[tuple(P(x, y, -PT-0.0032)) for x, y in poly]
    F = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]+[(k, n+k, n+(k+1) % n, (k+1) % n) for k in range(n)]
    mb.add(V, F, 'M_OH_Back', smooth=False)
oc = mb.build("OH_Console", C_OH, frame=FRAME(XC, G['Y_FOLD']), sharp=30)
oc["detail"] = ("Overhead console v2: hangs below the lining (no recess) - %.0f mm walls joining the panel edges to the lining "
                "(%.0f-%.0f mm tall), dark back plate behind the sub-panels. Faces: grille %.1f, aft %.1f, forward %.1f deg below "
                "horizontal; forward edge WL %.3f (ESTIMATED from photos, solve in oh_geom.py)"
                % (WT*1000, min(wall_dz)*1000, max(wall_dz)*1000, math.degrees(gam), math.degrees(a), math.degrees(b), zfr))
made.append(oc.name)
vl.update()
blog("console done")
# =================================================================== checks
chk = {}
def tree_of_ob(o):
    if o is None or o.type != 'MESH' or len(o.data.polygons) == 0: return None
    return wtree(o)
def bb(V):
    return (Vector((min(v.x for v in V), min(v.y for v in V), min(v.z for v in V))), Vector((max(v.x for v in V), max(v.y for v in V), max(v.z for v in V))))
def bbo(b1, b2, e=0.0): return all(b1[0][i]-e <= b2[1][i] and b2[0][i]-e <= b1[1][i] for i in range(3))
FIXN = ["CKPT_Liner", "GLASS_Cockpit", "CKPT_Reveal_Windshield_L", "CKPT_Reveal_Windshield_R", "CKPT_StbyCompass", "CKPT_PostPlacards",
        "CKPT_SunVisorRails_L", "CKPT_SunVisorRails_R", "HATCH_Roof", "CKPT_Glareshield", "CKPT_Reveal_RoofHatch", "FUS_Body",
        "CKPT_EFBMount_L", "CKPT_EFBMount_R"]
FT = {n: tree_of_ob(bpy.data.objects.get(n)) for n in FIXN}
HELPER = ('click', 'lamp', 'screen')                     # v2.1: click spots / lit twins / gauge quads overlap their controls on purpose
OT = {n: tree_of_ob(bpy.data.objects.get(n)) for n in made if bpy.data.objects[n].get('part') not in HELPER}
OB = {n: bb(t[1]) for n, t in OT.items() if t}
FB = {n: bb(t[1]) for n, t in FT.items() if t}
X = {}
for n, t in OT.items():
    if not t: continue
    for m_, tf in FT.items():
        if not tf or not bbo(OB[n], FB[m_]): continue
        if n == "OH_Console" and m_ == "CKPT_Liner": continue
        k = len(t[0].overlap(tf[0]))
        if k: X["%s|%s" % (n, m_)] = k
chk['vs_cockpit'] = X
# moving parts vs other controls (their parts and their fixed bases) and vs other panels
ST = {}
for key, smb in CTL_STAT.items():
    if smb.v: ST[key] = (BVHTree.FromPolygons([Vector(v) for v in smb.v], smb.f), bb([Vector(v) for v in smb.v]))
Y = {}
pn = [n for n in PARTS if n in OT]
for i, n in enumerate(pn):
    t = OT.get(n)
    if not t: continue
    for key, (ts, bs) in ST.items():
        if key == PARTS[n] or not bbo(OB[n], bs): continue
        k = len(t[0].overlap(ts))
        if k: Y["%s|base:%s" % (n, key)] = k
    for m_ in pn[i+1:]:
        if PARTS[m_] == PARTS[n] or not OT.get(m_) or not bbo(OB[n], OB[m_]): continue
        k = len(t[0].overlap(OT[m_][0]))
        if k: Y["%s|%s" % (n, m_)] = k
chk['ctl_clash'] = Y
chk['wall_dz_mm'] = [round(min(wall_dz)*1000, 1), round(max(wall_dz)*1000, 1)]
# back plate / walls vs the outer skin: smallest skin clearance above the console outline
sk_cl = 9.0
for (x, y) in ring[::3]:
    pp = P(x, y, -PT-0.0032); z = skz(pp.x, pp.y)
    if z is not None: sk_cl = min(sk_cl, z-pp.z)
chk['min_skin_above_backplate_mm'] = round(sk_cl*1000, 1)
if FT.get("GLASS_Cockpit"):
    tg = FT["GLASS_Cockpit"][0]; dmin = 9.0
    for x, y in densify(FWD_OUT, 8.0, closed=False):
        r = tg.find_nearest(P(x, y)); dmin = min(dmin, r[3]) if r[0] else dmin
    chk['front_edge_to_glass_mm'] = round(dmin*1000, 1)
# v0.64 lettering checks: labels overlapping each other / a switch-light housing / a mimic line (handout px, 0.5 px tolerance)
def _ov(a, b, t=0.5): return a[0] < b[1]-t and b[0] < a[1]-t and a[2] < b[3]-t and b[2] < a[3]-t
LC = {}
hx_px, hy_px = HOUSE[0]/(S*1000.0), HOUSE[1]/(S*1000.0)
for pid_, boxes in LABEL_BOX.items():
    bad = []
    for i in range(len(boxes)):
        for j in range(i+1, len(boxes)):
            if _ov(boxes[i], boxes[j]): bad.append('%s ~ %s' % (boxes[i][4], boxes[j][4]))
        for (hx0, hy0) in housings(pid_):
            if _ov(boxes[i], (hx0-hx_px, hx0+hx_px, hy0-hy_px, hy0+hy_px)): bad.append('%s ~ housing@%g,%g' % (boxes[i][4], hx0, hy0))
    if bad: LC[pid_] = bad
chk['label_clash'] = LC
chk['label_fit'] = FITLOG; chk['font'] = dict(LEG_FONT_USED); chk['dead_legends'] = len(DEAD_LEG); chk['line_ends_fitted'] = FIXED_ENDS
chk['track'] = dict(n=len(TRACK_LOG), sp_min=min([t[1] for t in TRACK_LOG] or [1]), sp_max=max([t[1] for t in TRACK_LOG] or [1]),
                    stretch=[t for t in TRACK_LOG if abs(t[2]-1.0) > 0.03][:40])
chk['n_objects'] = len(made); chk['panels'] = info; chk['t_s'] = round(time.time()-T0, 1)
chk['live'] = {k: sorted(o.name for o in bpy.data.objects if o.name.startswith('OH_') and o.get('part') == k) for k in HELPER}
chk['anim'] = sorted('%s:%s' % (o.name, o['anim_clip']) for o in bpy.data.objects if o.name.startswith('OH_') and o.get('anim_clip'))
chk['liner_mods'] = [m_.name for m_ in LIN.modifiers]
_ls = bpy.data.scenes.get('_LEG_SCENE')                                      # legend_lib glyph scratch scene
if _ls: bpy.data.scenes.remove(_ls)
blog("checks done, saving")
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile(); blog("saved")   # v0.64: SAVE=False for comparison runs
result = {"geom": geom, "checks": chk}
