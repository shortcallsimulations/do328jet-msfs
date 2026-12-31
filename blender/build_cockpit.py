# DO328JET  -  BASIC FLIGHT COMPARTMENT (v1, 2026-10-05).  Pipeline step 14 (after build_door.py; needs steps 1 + 12).
# A dimension-check shell of the cockpit: raised floor + entrance passage + step box, NLG-well hump, side/ceiling lining with
# glazing reveals, main instrument panel with 5 DU-870 display units (separate bezel / domed CRT screen / cover glass for the
# CRT look later), standby instruments, gear panel, glareshield with FGP + chronometers, centre pedestal with levers,
# 2 crew seats on angled tracks, control columns + yokes, rudder pedals, side consoles + tiller, overhead + CB panel,
# avionic racks, observer seat (stowed; deployed variant hidden).  All data + sources in ckpt_geom.py.
# Moving parts have their origin on the hinge: columns (pitch, X), yokes (roll, local Y), pedals (X), power/flap levers.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
CK = {}; exec(open(SCR+r"\cockpit_geom.py", encoding="utf-8").read(), CK)
PALETTE.update({
    'M_CkLiner': (0.66, 0.70, 0.74, 1), 'M_CkPanel': (0.10, 0.16, 0.40, 1), 'M_CkGlare': (0.09, 0.14, 0.34, 1),
    'M_CkCoaming': (0.05, 0.05, 0.06, 1), 'M_CkBezel': (0.17, 0.18, 0.19, 1), 'M_CkCRT': (0.015, 0.02, 0.025, 1),
    'M_CkGlass': (0.70, 0.78, 0.85, 0.12), 'M_CkCarpet': (0.13, 0.15, 0.24, 1), 'M_CkSeat': (0.10, 0.14, 0.38, 1),
    'M_CkSeatFrame': (0.55, 0.62, 0.70, 1), 'M_CkYoke': (0.14, 0.23, 0.48, 1), 'M_CkMetal': (0.60, 0.62, 0.65, 1),
    'M_CkPedestal': (0.12, 0.18, 0.42, 1), 'M_CkUnit': (0.16, 0.17, 0.19, 1), 'M_CkPlacard': (0.88, 0.86, 0.78, 1),
    'M_CkWarn': (0.80, 0.10, 0.08, 1), 'M_CkRack': (0.58, 0.63, 0.68, 1), 'M_CkLever': (0.12, 0.12, 0.13, 1),
    'M_CkKnob': (0.86, 0.86, 0.86, 1), 'M_CkYellow': (0.88, 0.72, 0.10, 1), 'M_CkReveal': (0.55, 0.59, 0.63, 1)})
for k in ('M_CkGlass',):
    m = mat(k); m.diffuse_color = PALETTE[k]
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = coll("INT_Cockpit", scn.collection); clear_coll(C_CK)
C_CUTK = coll("CUT_Cockpit", coll("CUTTERS", scn.collection)); clear_coll(C_CUTK)
made = []; checks = {}; notes = {}
def build(mb, name, origin=None, frame=None, detail=None, sharp=35.0):
    o = mb.build(name, C_CK, origin=origin, frame=frame, sharp=sharp)
    if detail: o["detail"] = detail
    made.append(o.name); return o
def V3(*a): return Vector(a)
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def rb(mb, c, h, mname, axes=None, r=0.004, seg=1):
    v, f = rbox(Vector(c), h, axes=axes, r=r, seg=seg); mb.add(v, f, mname, smooth=False); return mb
def close_loft(rings, cap=True):
    V = []; F = []; L = len(rings[0]); idx = []
    for r in rings: idx.append(len(V)); V += [tuple(p) for p in r]
    for a, b in zip(idx[:-1], idx[1:]):
        for k in range(L): F.append((a+k, a+(k+1) % L, b+(k+1) % L, b+k))
    if cap: F.append(tuple(idx[0]+k for k in reversed(range(L)))); F.append(tuple(idx[-1]+k for k in range(L)))
    return V, F
def rot_x(deg):
    a = math.radians(deg); return (EX, Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a))))
FL = KG['FLOOR_WL']; FT = KG['FLOOR_T']; WL_ = KG['WALK_WL']; Y_AFT = KG['PART_FWD_FACE']
# ------------------------------------------------------------------ fuselage outer sections (FUS_Body base mesh + mirror)
fb = bpy.data.objects['FUS_Body']
_me = fb.data.copy(); _tmp = bpy.data.objects.new("_tmpK", _me); scn.collection.objects.link(_tmp)
_m = _tmp.modifiers.new("M", 'MIRROR'); _m.use_axis[0] = True; _m.use_mirror_merge = True
vl.update(); FMESH = bpy.data.meshes.new_from_object(_tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(_tmp, do_unlink=True); bpy.data.meshes.remove(_me)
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
    def rf(phi):
        for i in range(1, len(xs)):
            if phi <= xs[i]:
                t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
        return rs[-1]
    _SEC[key] = (zc, rf); return _SEC[key]
INSET = KG['LINER_INSET']
def skin_pt(y, phi, inset=0.0):
    zc, rf = section(y); r = rf(phi)-inset
    return (r*math.sin(phi), zc+r*math.cos(phi))
def liner_pt(y, phi): return skin_pt(y, phi, INSET)
def phi_z(y, z, side, fn=liner_pt):
    lo, hi = math.radians(3), math.radians(178)
    for _ in range(50):
        mid = 0.5*(lo+hi)
        if fn(y, side*mid)[1] > z: lo = mid
        else: hi = mid
    return side*0.5*(lo+hi)
def phi_x(y, x, fn=liner_pt):
    """upper half: angle where the liner reaches |x| (side from the sign of x)"""
    s = 1 if x >= 0 else -1; lo, hi = 0.0, math.radians(89)
    for _ in range(50):
        mid = 0.5*(lo+hi)
        if abs(fn(y, s*mid)[0]) < abs(x): lo = mid
        else: hi = mid
    return s*0.5*(lo+hi)
def liner_x(y, z): return liner_pt(y, phi_z(y, z, 1))[0]          # LH half-width of the lining at height z
def liner_z(y, x): return liner_pt(y, phi_x(y, x))[1]             # lining height above BL x (upper half)
# ================================================================== LINER (sidewalls + ceiling) with glazing openings
ys = [KG['LINER_Y0']+0.025*k for k in range(int((3.6-KG['LINER_Y0'])/0.025)+1)]
ys += [3.6+0.05*k for k in range(1, int((Y_AFT-3.6)/0.05)+1) if 3.6+0.05*k < Y_AFT-0.01]+[Y_AFT]
N = 140; rings = []
for y in ys:
    pr = phi_z(y, FL, -1); pl = phi_z(y, FL, 1)
    ins = [liner_pt(y, pr+(pl-pr)*k/N) for k in range(N+1)]
    zc, rf = section(y); out = []
    for (x, z) in ins:
        dx, dz = x, z-zc; d = math.hypot(dx, dz) or 1.0; t = KG['LINER_T']
        out.append((x+dx/d*t, z+dz/d*t))
    rings.append([(x, y, z) for (x, z) in ins+out[::-1]])
V, F = close_loft(rings)
mb = MB().add(V, F, 'M_CkLiner', smooth=True)
liner = build(mb, "CKPT_Liner", detail="Cockpit side/ceiling lining, %.3f m radial inset from the outer skin (INFERRED), floor edge "
              "(WL %.3f) to floor edge, STA %.3f-%.3f; openings = radial projections of the windshield, side-window and roof-hatch "
              "outlines" % (INSET, FL, KG['LINER_Y0'], Y_AFT))
# radial cutters + reveal bands
def radial(y, x, z):
    zc, _ = section(y); d = Vector((x, 0, z-zc)); return d.normalized()
def outline_ws(side, n=10):
    P = CK['WS']; out = []
    for i in range(4):
        (x0, z0), (x1, z1) = P[i], P[(i+1) % 4]
        for k in range(n): t = k/n; x = x0+(x1-x0)*t; z = z0+(z1-z0)*t; out.append(Vector((side*x, CK['ws_y'](x, z), z)))
    return out
def outline_sw(side):
    out = []
    for (y, z) in CK['SW']:
        out.append(Vector((side*CK['skin_x'](y, z), y, z)))
    return out
def cutter_and_reveal(name, P, axis=None, d_out=0.05, d_in=0.16, reveal=INSET+0.002, flare=0.0, noflare=None):
    D = [(Vector(axis) if axis is not None else radial(p.y, p.x, p.z)) for p in P]
    cen = sum(P, Vector())/len(P); O = []
    for p, d in zip(P, D):
        o = (p-cen)-(p-cen).dot(d)*d; o = o.normalized() if o.length > 1e-9 else Vector()
        k = 0.0 if (noflare and noflare(p)) else flare/reveal
        O.append(o*k)                                  # flare per unit inward depth
    outer = [p+d*d_out-o*d_out for p, d, o in zip(P, D, O)]; inner = [p-d*d_in+o*d_in for p, d, o in zip(P, D, O)]
    V, F = close_loft([outer, inner])
    mc = MB().add(V, F, 'M_Cutter', smooth=False); oc = mc.build("CUTK_"+name, C_CUTK)
    oc.display_type = 'WIRE'; oc.hide_render = True
    a = [p for p in P]; b = [p-d*reveal+o*reveal for p, d, o in zip(P, D, O)]
    V, F = close_loft([a, b], cap=False)
    mr = MB().add(V, F, 'M_CkReveal', smooth=True)
    build(mr, "CKPT_Reveal_"+name, detail="Lining reveal band from the glazing/hatch edge to the lining")
    return oc
for s, tag in ((1, 'L'), (-1, 'R')):
    cutter_and_reveal("Windshield_"+tag, outline_ws(s), flare=KG['REVEAL_FLARE'], noflare=lambda p: abs(p.x) < 0.07)
    cutter_and_reveal("SideWin_"+tag, outline_sw(s), flare=KG['REVEAL_FLARE'])
_hr = []
for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
    cx_ = sx*(0.522/2-0.05); cy_ = 4.575+sz*(0.494/2-0.05)                       # v0.65d: 4.520 -> 4.575 (build_cuts.ROOF_HATCH)
    for k in range(5):
        a = math.radians(a0+90*k/4); _hr.append((cx_+0.05*math.cos(a), cy_+0.05*math.sin(a)))
_hz = lambda x, y: liner_z(y, x)+INSET-0.004
cutter_and_reveal("RoofHatch", [Vector((x, y, _hz(x, y))) for (x, y) in _hr], axis=(0, 0, 1), d_in=0.25, reveal=INSET-0.002)
_dh = bpy.data.objects.get("CUTN_DocHatch")          # document-hatch tunnel through the lining (FUS_DocHatchWell niche behind it)
if _dh:
    _c = _dh.copy(); _c.data = _dh.data.copy(); _c.name = "CUTK_DocHatch"
    for _cl in list(_c.users_collection): _cl.objects.unlink(_c)
    C_CUTK.objects.link(_c)
bm_ = liner.modifiers.new("Openings", 'BOOLEAN'); bm_.operation = 'DIFFERENCE'; bm_.solver = 'MANIFOLD'
bm_.operand_type = 'COLLECTION'; bm_.collection = C_CUTK
vl.update()
_lm = bpy.data.meshes.new_from_object(liner.evaluated_get(bpy.context.evaluated_depsgraph_get()))
liner.modifiers.clear(); _old = liner.data; liner.data = _lm; _lm.name = "CKPT_Liner"
if _old.users == 0: bpy.data.meshes.remove(_old)
_lm.shade_smooth(); _lm.set_sharp_from_angle(angle=math.radians(40))
# ================================================================== FLOORS
def floor_strip(y0, y1, xa, xb, ztop, t, name, mname, detail):
    """xa/xb: functions of y (or numbers) giving the strip edges"""
    fa = xa if callable(xa) else (lambda y, v=xa: v); fb_ = xb if callable(xb) else (lambda y, v=xb: v)
    yy = [y0+(y1-y0)*k/max(int((y1-y0)/0.05), 1) for k in range(max(int((y1-y0)/0.05), 1)+1)]
    rings = [[(fa(y), y, ztop-t), (fb_(y), y, ztop-t), (fb_(y), y, ztop), (fa(y), y, ztop)] for y in yy]
    V, F = close_loft(rings); m = MB().add(V, F, mname, smooth=False); return build(m, name, detail=detail)
xf = lambda y: liner_x(y, FL)-0.002
W = KG['WALK']
floor_strip(KG['LINER_Y0'], W['y0'], lambda y: -xf(y), xf, FL, FT, "CKPT_Floor", 'M_CkCarpet',
            "Raised cockpit floor, top of carpet WL %.3f (Nose.png floor line FR1-FR11), FR1 to the step box" % FL)
floor_strip(W['y0'], Y_AFT, W['x1'], xf, FL, FT, "CKPT_FloorSide_L", 'M_CkCarpet', "Raised floor LH of the entrance passage")
floor_strip(W['y0'], Y_AFT, lambda y: -xf(y), W['x0'], FL, FT, "CKPT_FloorSide_R", 'M_CkCarpet', "Raised floor RH of the passage")
floor_strip(W['y0'], Y_AFT, W['x0'], W['x1'], WL_, FT, "CKPT_FloorWalkway", 'M_CkCarpet',
            "Entrance passage at cabin-floor level WL %.3f (Nose.png lower floor line from FR9) between the avionic racks "
            "(TMJ Fig. 2: BL %+.2f..%+.2f)" % (WL_, W['x0'], W['x1']))
mb = MB()
rb(mb, ((W['x1']+0.005), (W['y0']+Y_AFT)/2, (WL_+FL)/2), (0.005, (Y_AFT-W['y0'])/2, (FL-WL_)/2), 'M_CkLiner', r=0.002)
rb(mb, ((W['x0']-0.005), (W['y0']+Y_AFT)/2, (WL_+FL)/2), (0.005, (Y_AFT-W['y0'])/2, (FL-WL_)/2), 'M_CkLiner', r=0.002)
rb(mb, ((W['x0']+W['x1'])/2, W['y0']-0.005, (WL_+FL)/2), ((W['x1']-W['x0'])/2, 0.005, (FL-WL_)/2), 'M_CkLiner', r=0.002)
build(mb, "CKPT_WalkwayRisers", detail="Risers between the raised floor and the entrance passage (0.28 step)")
sb = KG['STEP_BOX']; mb = MB()
rb(mb, ((sb['x0']+sb['x1'])/2, (sb['y0']+sb['y1'])/2, (WL_+sb['top'])/2-0.004), ((sb['x1']-sb['x0'])/2, (sb['y1']-sb['y0'])/2, (sb['top']-WL_)/2-0.004), 'M_CkLiner', r=0.006)
rb(mb, ((sb['x0']+sb['x1'])/2, (sb['y0']+sb['y1'])/2, sb['top']-0.004), ((sb['x1']-sb['x0'])/2, (sb['y1']-sb['y0'])/2, 0.004), 'M_CkCarpet', r=0.003)
build(mb, "CKPT_StepStowage", detail="Flight-compartment step stowage (TMJ Fig. 2 'Emergency Equipment Stowage Box', TMJ 7.2: axe, "
      "fire extinguisher, PBE inside; carpeted top). Step height INFERRED (half the 0.28 m rise)")
# NLG-well hump
H = KG['HUMP']; hp = H['pts']
def hump_top(y):
    for (y0, z0), (y1, z1) in zip(hp[:-1], hp[1:]):
        if y0 <= y <= y1: return z0+(z1-z0)*(y-y0)/(y1-y0)
    return hp[-1][1]
yy = sorted(set([p[0] for p in hp]+[hp[0][0]+0.05*k for k in range(int((hp[-1][0]-hp[0][0])/0.05)+1)]))
rings = [[(-H['x'], y, H['bottom']), (H['x'], y, H['bottom']), (H['x'], y, hump_top(y)), (H['x']-0.03, y, hump_top(y)+0.012),
          (-H['x']+0.03, y, hump_top(y)+0.012), (-H['x'], y, hump_top(y))] for y in yy]
V, F = close_loft(rings); mb = MB().add(V, F, 'M_CkCarpet', smooth=False)
build(mb, "CKPT_NLGHump", detail="Carpeted box over the NLG well (bay roof 2.08-2.29 sits above the Nose.png floor line; the well hump "
      "is drawn above the floor at FR1-FR4). BL +-0.36, top INFERRED to enclose the retracted gear")
# ================================================================== MAIN INSTRUMENT PANEL
P0 = Vector(KG['PANEL_P0']); T = math.radians(KG['PANEL_TILT'])
PV = Vector((0, -math.sin(T), math.cos(T))); PN = Vector((0, math.cos(T), math.sin(T)))   # up along the face, aft normal
def pp(u, v, d=0.0): return P0+u*EX+v*PV+d*PN
PANEL_AX = (EX, PN, PV)       # rbox axes: (lateral, normal, up)
def slab(mb, poly_uv, d0, d1, mname, fn=pp, back=None):
    a = [fn(u, v, d0) for (u, v) in poly_uv]; b = [fn(*(back(u, v) if back else (u, v)), d1) for (u, v) in poly_uv]
    V, F = close_loft([a, b]); mb.add(V, F, mname, smooth=False)
top = [(-u, v) for (u, v) in reversed(KG['PANEL_SHOULDER'])]+[(u, v) for (u, v) in KG['PANEL_SHOULDER']]
fu = KG['PANEL_FLAT_U']; bv = KG['PANEL_BOT_V']
poly = [(fu, bv)]+[p for p in reversed(top)]+[(-fu, bv)]
mb = MB(); slab(mb, poly, 0.0, -KG['PANEL_DEPTH'], 'M_CkPanel', back=lambda u, v: (u*0.85, v-0.05 if v > 0 else v))
build(mb, "CKPT_Panel", detail="Main instrument panel, flat centre |BL| <= %.2f, face through STA %.3f / WL %.3f (DU-row centre), "
      "tilted %.0f deg top-forward; outline from the colour handout (top 0.06 above the DUs, bottom 0.02 below)" %
      (fu, P0.y, P0.z, KG['PANEL_TILT']))
PW = KG['PANEL_WING']
for s, tag in ((1, 'L'), (-1, 'R')):
    a = math.radians(PW['angle']); wdir = (s*math.cos(a))*EX+math.sin(a)*PN
    org = pp(s*fu, 0, 0)
    def wp(sv, v, d, org=org, wdir=wdir, s=s):
        nrm = PV.cross(wdir).normalized()
        if nrm.dot(EY) < 0: nrm = -nrm
        return org+sv*wdir+v*PV+d*nrm
    L_ = PW['length']; vt0 = top[-1][1]
    wpoly = [(0.0, bv), (L_, bv), (L_, PW['top_v_end']), (0.0, vt0)]
    mb = MB(); slab(mb, wpoly, 0.0, -PW['depth'], 'M_CkPanel', fn=wp)
    rb(mb, wp(0.07, 0.02, 0.003), (0.035, 0.003, 0.055), 'M_CkPlacard', axes=(wdir.normalized(), PV.cross(wdir).normalized(), PV), r=0.001)
    build(mb, "CKPT_PanelWing_"+tag, detail="Outboard panel wing (speed-limitation placard), angled %.0f deg aft to the side wall - "
          "INFERRED from the photos / TMJ Fig. 2 plan" % PW['angle'])
# --- display units: bezel / CRT screen / cover glass
bw, bh = KG['DU_BEZEL']; sw_, sh_, sv0 = KG['DU_SCREEN']; DP = KG['DU_PROUD']
d_apex = DP-KG['DU_SCREEN_RECESS']; sag = KG['DU_SAG']
for nm, uc in KG['DUS']:
    mb = MB()
    o_ = [(uc-bw/2, -bh/2), (uc+bw/2, -bh/2), (uc+bw/2, bh/2), (uc-bw/2, bh/2)]
    i_ = [(uc-sw_/2, sv0-sh_/2), (uc+sw_/2, sv0-sh_/2), (uc+sw_/2, sv0+sh_/2), (uc-sw_/2, sv0+sh_/2)]
    Vb = [pp(u, v, DP) for (u, v) in o_]+[pp(u, v, DP) for (u, v) in i_]+[pp(u, v, 0.0) for (u, v) in o_]+[pp(u, v, d_apex-sag-0.002) for (u, v) in i_]
    Fb = []
    for k in range(4):
        k2 = (k+1) % 4
        Fb.append((k, k2, 4+k2, 4+k))              # front frame
        Fb.append((8+k, 8+k2, k2, k))              # outer sides
        Fb.append((4+k, 4+k2, 12+k2, 12+k))        # screen reveal
    Fb.append((15, 14, 13, 12))                    # back of the tube (behind the screen)
    mb.add(Vb, Fb, 'M_CkBezel', smooth=False)
    for i in range(6):                             # line-select buttons + knob on the bottom strip
        rb(mb, pp(uc-0.075+0.024*i, -0.1075, DP+0.003), (0.008, 0.003, 0.006), 'M_CkUnit', axes=PANEL_AX, r=0.001)
    kc = pp(uc+0.078, -0.1075, DP); v, f = cylinder(kc, kc+0.012*PN, 0.009, n=16); mb.add(v, f, 'M_CkUnit', smooth=True)
    build(mb, "CKPT_DU_%s_Bezel" % nm, detail="Honeywell DU-870 display unit bezel %.3f x %.3f (7 x 8 in screen + button strip)" % (bw, bh))
    # CRT faceplate: domed grid, UV 0-1 over the active area, origin at the apex
    ni, nj = 14, 16; Vs = []; Fs = []; UV = []
    for j in range(nj+1):
        for i in range(ni+1):
            a_ = i/ni-0.5; b_ = j/nj-0.5
            d = d_apex-sag*((2*a_)**2+(2*b_)**2)/2
            Vs.append(pp(uc+a_*sw_, sv0+b_*sh_, d)); UV.append((i/ni, j/nj))
    for j in range(nj):
        for i in range(ni):
            k = j*(ni+1)+i; Fs.append((k, k+1, k+ni+2, k+ni+1))
    centre = pp(uc, sv0, d_apex)
    me = bpy.data.meshes.new("CKPT_DU_%s_Screen" % nm); me.from_pydata([tuple(p-centre) for p in Vs], [], Fs); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for poly_ in me.polygons:
        for li in poly_.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
    me.materials.append(mat('M_CkCRT')); me.shade_smooth()
    os_ = bpy.data.objects.new(me.name, me); C_CK.objects.link(os_); os_.location = centre
    os_["detail"] = ("DU-870 CRT faceplate, active area 7.0 x 8.0 in, domed %.0f mm (CRT look), UV 0-1 = gauge render target; "
                     "recessed %.0f mm behind the bezel" % (sag*1000, KG['DU_SCREEN_RECESS']*1000)); made.append(os_.name)
    g0 = pp(uc, sv0, d_apex+KG['DU_GLASS_GAP'])
    gq = [pp(uc+a_*(sw_+0.002), sv0+b_*(sh_+0.002), d_apex+KG['DU_GLASS_GAP'])-g0 for (a_, b_) in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
    me = bpy.data.meshes.new("CKPT_DU_%s_Glass" % nm); me.from_pydata([tuple(p) for p in gq], [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
    me.materials.append(mat('M_CkGlass'))
    og = bpy.data.objects.new(me.name, me); C_CK.objects.link(og); og.location = g0
    og["detail"] = "Cover glass (single plane, reflections / anti-glare layer), %.0f mm in front of the CRT apex" % (KG['DU_GLASS_GAP']*1000)
    made.append(og.name)
# --- standby instruments, gear panel, annunciators, placards
mb = MB()
for nm, u, v, sz in KG['STBY']:
    rb(mb, pp(u, v, 0.012), (sz/2, 0.012, sz/2), 'M_CkUnit', axes=PANEL_AX, r=0.004)
    c = pp(u, v, 0.024); v_, f_ = cylinder(c-0.004*PN, c+0.001*PN, sz*0.42, n=32); mb.add(v_, f_, 'M_CkCRT', smooth=False)
gp = KG['GEAR_PANEL']; rb(mb, pp((gp['u0']+gp['u1'])/2, (gp['v0']+gp['v1'])/2, 0.008), ((gp['u1']-gp['u0'])/2, 0.008, (gp['v1']-gp['v0'])/2), 'M_CkUnit', axes=PANEL_AX, r=0.003)
su = KG['SMALL_UNIT']; rb(mb, pp((su['u0']+su['u1'])/2, (su['v0']+su['v1'])/2, 0.010), ((su['u1']-su['u0'])/2, 0.010, (su['v1']-su['v0'])/2), 'M_CkUnit', axes=PANEL_AX, r=0.003)
for (u0, u1, v0, v1) in KG['ANNUNC']:
    rb(mb, pp((u0+u1)/2, (v0+v1)/2, 0.006), ((u1-u0)/2, 0.006, (v1-v0)/2), 'M_CkUnit', axes=PANEL_AX, r=0.002)
u0, u1, v0, v1 = KG['FUEL_PLACARD']; rb(mb, pp((u0+u1)/2, (v0+v1)/2, 0.002), ((u1-u0)/2, 0.002, (v1-v0)/2), 'M_CkPlacard', axes=PANEL_AX, r=0.001)
build(mb, "CKPT_PanelInstruments", detail="Standby ADI + altimeter/ASI (3ATI cases), gear panel, small display unit above it, "
      "annunciator strips, fuel placard - layout from the colour handout")
GL_ = KG['GEAR_LEVER']; mb = MB()
c0 = pp(GL_['u'], GL_['v'], 0.016); c1 = c0+GL_['stalk']*PN
v_, f_ = cylinder(c0, c1, 0.006, n=12); mb.add(v_, f_, 'M_CkMetal', smooth=True)
v_, f_ = cylinder(c1-0.010*EX, c1+0.010*EX, GL_['knob_r'], n=24); mb.add(v_, f_, 'M_CkKnob', smooth=True)
build(mb, "CKPT_GearLever", origin=tuple(c0), detail="Landing-gear lever (wheel knob), DOWN; origin at the gate")
# ================================================================== GLARESHIELD
G = KG['GLARE']
def g_lip(u): return G['lip_sta']+max(0.0, abs(u)-G['flat_u'])*math.tan(math.radians(G['sweep_deg']))
def g_zb(u):
    a = abs(u); return G['zb_c'] if a <= G['zb_flat_u'] else G['zb_c']+(G['zb_end']-G['zb_c'])*(a-G['zb_flat_u'])/(G['half_span']-G['zb_flat_u'])
def g_zt(u):
    a = abs(u); return G['zt_c'] if a <= G['flat_u'] else G['zt_c']+(G['zt_end']-G['zt_c'])*(a-G['flat_u'])/(G['half_span']-G['flat_u'])
def glass_bottom(u):
    x = max(abs(u), 0.06); (x0, z0), (x1, z1) = CK['WS'][0], CK['WS'][1]
    z = z0+(z1-z0)*(x-x0)/(x1-x0); return CK['ws_y'](x, z), z
us = sorted(set([round(-G['half_span']+0.03*k, 4) for k in range(int(2*G['half_span']/0.03)+1)]+[G['half_span'], -G['half_span'], G['flat_u'], -G['flat_u'], 0.06, -0.06, G['zb_flat_u'], -G['zb_flat_u']]))
rings = []
for u in us:
    lip = g_lip(u); zb = g_zb(u); zt = g_zt(u)
    ft_y = lip-G['face_lean']; rim_y = ft_y-G['rim_fwd']; gy, gz = glass_bottom(u)
    dy = min(gy+0.006, rim_y-0.006)
    rings.append([(u, lip, zb), (u, ft_y, zt), (u, ft_y-0.012, zt+G['rim_up']*0.8), (u, rim_y, zt+G['rim_up']),
                  (u, dy, gz-0.006), (u, dy, zb)])
V, F = close_loft(rings); mb = MB(); mb.add(V, F, 'M_CkGlare', smooth=False)
build(mb, "CKPT_Glareshield", detail="Glareshield (GFRP honeycomb, TMJ 2.2.4): face %.3f-%.3f at the centre (handout 0.108 tall, "
      "0.040 at the ends, span %.2f), lip at STA %.3f swept %.0f deg outboard to follow the windshield sill; padded rim up to "
      "WL %.3f (photo triangulation 2.92); deck down to the windshield bottom edge" %
      (G['zb_c'], G['zt_c'], 2*G['half_span'], G['lip_sta'], G['sweep_deg'], G['zt_c']+G['rim_up']))
def gface(u, z, d=0.0):
    lip = g_lip(u); zb = g_zb(u); zt = g_zt(u); t = (z-zb)/(zt-zb)
    p = Vector((u, lip-G['face_lean']*t, z))
    tv = Vector((0, -G['face_lean'], zt-zb)).normalized(); nv = Vector((0, tv.z, -tv.y))
    return p+d*nv, (EX, nv, tv)
mb = MB(); f = KG['FGP']
c, ax = gface(0.0, (f['z0']+f['z1'])/2, f['proud']/2)
rb(mb, c, ((f['u1']-f['u0'])/2, f['proud']/2, (f['z1']-f['z0'])/2), 'M_CkUnit', axes=ax, r=0.003)
for u, sz in KG['CHRONO']:
    c, ax = gface(u, (g_zb(u)+g_zt(u))/2, 0.008); rb(mb, c, (sz/2, 0.008, min(sz/2, (g_zt(u)-g_zb(u))/2-0.004)), 'M_CkUnit', axes=ax, r=0.004)
for u, z in KG['GLARE_LIGHTS']:
    c, ax = gface(u, z, 0.006); rb(mb, c, (0.011, 0.006, 0.011), 'M_CkUnit', axes=ax, r=0.002)
build(mb, "CKPT_GlareshieldUnits", detail="Flight guidance panel (handout: 0.446 wide), 2 chronometers, master warning/caution "
      "style lights - layout from the colour handout")
# ================================================================== CENTRE PEDESTAL
prof = KG['PED_PROFILE']; wid = KG['PED_WIDTH']
def interp(tbl, y):
    for (y0, a), (y1, b) in zip(tbl[:-1], tbl[1:]):
        if y0 <= y <= y1: return a+(b-a)*(y-y0)/(y1-y0)
    return tbl[0][1] if y < tbl[0][0] else tbl[-1][1]
yy = sorted(set([p[0] for p in prof]+[p[0] for p in wid]+[prof[0][0]+0.04*k for k in range(int((prof[-1][0]-prof[0][0])/0.04)+1)]))
rings = []
for y in yy:
    w = interp(wid, y); zt = interp(prof, y); r_ = 0.015
    rings.append([(-w, y, FL), (w, y, FL), (w, y, zt-r_), (w-0.004, y, zt-0.004), (w-r_, y, zt), (-w+r_, y, zt), (-w+0.004, y, zt-0.004), (-w, y, zt-r_)])
V, F = close_loft(rings); mb = MB(); mb.add(V, F, 'M_CkPedestal', smooth=False)
build(mb, "CKPT_Pedestal", detail="Centre pedestal: top meets the panel bottom (STA 3.19, WL 2.40), CDU/RMU face sloping 25 deg to "
      "WL 2.272 at STA 3.52, level quadrant + aft panels to STA 4.08; half-width 0.245 -> 0.172 (handout / plan 0.34 m)")
# surface parameter s along the top (s = 0 at PED_S0)
segs = [(Vector((0, prof[i][0], prof[i][1])), Vector((0, prof[i+1][0], prof[i+1][1]))) for i in range(len(prof)-1)]
s_base = 0.0; S0 = None; table = []
for a, b in segs:
    L = (b-a).length; table.append((s_base, a, b, L)); s_base += L
s_at0 = None
for (sb_, a, b, L) in table:
    if a.y <= KG['PED_S0'] <= b.y: s_at0 = sb_+(KG['PED_S0']-a.y)/(b.y-a.y)*L
def ped(u, s, d=0.0):
    sg = s+s_at0
    for (sb_, a, b, L) in table:
        if sg <= sb_+L or (sb_, a, b, L) == table[-1]:
            t = (sg-sb_)/L; p = a+(b-a)*t; tv = (b-a).normalized(); nv = Vector((0, -tv.z, tv.y))
            if nv.z < 0: nv = -nv
            return Vector((u, p.y, p.z))+d*nv, (EX, tv, nv)
mb = MB()
for nm, u, s0, s1, hw, proud in KG['PED_ITEMS']:
    c, ax = ped(u, (s0+s1)/2, proud/2)
    rb(mb, c, (hw, (s1-s0)/2, proud/2), 'M_CkUnit' if proud > 0.005 else 'M_CkLever', axes=ax, r=0.002)
u_, s0, s1, hw = KG['LDG_EMG']; c, ax = ped(u_, (s0+s1)/2, 0.015); rb(mb, c, (hw, (s1-s0)/2, 0.015), 'M_CkWarn', axes=ax, r=0.004)
u_, s0, s1 = KG['PARK_BRAKE']; c, ax = ped(u_, (s0+s1)/2, 0.022); rb(mb, c, (0.014, (s1-s0)/2, 0.010), 'M_CkYellow', axes=ax, r=0.004)
build(mb, "CKPT_PedestalUnits", detail="Pedestal layout from the colour handout: audio panels, RMUs, FMS CDU, test strip, trim and "
      "aft panels, emergency gear handle, parking-brake handle")
for i, (u_, s_) in enumerate(KG['POWER_LEVERS']):
    c, ax = ped(u_, s_, 0.0); mb = MB()
    top_ = c+0.10*ax[2]+0.02*ax[1]
    v_, f_ = cylinder(c, top_, 0.006, n=10); mb.add(v_, f_, 'M_CkMetal', smooth=True)
    rb(mb, top_, (0.016, 0.014, 0.016), 'M_CkLever', axes=ax, r=0.006)
    build(mb, "CKPT_PowerLever_%d" % (i+1), origin=tuple(c), detail="Power lever %d at IDLE; origin on the slot (pivot below the quadrant - INFERRED)" % (i+1))
c, ax = ped(KG['FLAP_LEVER'][0], KG['FLAP_LEVER'][1], 0.0); mb = MB()
top_ = c+0.075*ax[2]; v_, f_ = cylinder(c, top_, 0.006, n=10); mb.add(v_, f_, 'M_CkMetal', smooth=True)
rb(mb, top_, (0.022, 0.012, 0.010), 'M_CkKnob', axes=ax, r=0.004)
build(mb, "CKPT_FlapLever", origin=tuple(c), detail="Flap lever at 0 (UP); origin on the slot")
# ================================================================== CREW SEATS
SE = KG['SEAT']
for s, tag in ((1, 'L'), (-1, 'R')):
    xs = s*KG['SEAT_X']; mb = MB()
    cz = SE['cushion_top']-SE['cushion_t']/2; cy = SE['front']+SE['cushion_d']/2
    rb(mb, (xs, cy, cz), (SE['cushion_w']/2, SE['cushion_d']/2, SE['cushion_t']/2), 'M_CkSeat', axes=rot_x(-4), r=0.03, seg=2)
    for dx in (-0.115, 0.115):
        rb(mb, (xs+dx, SE['front']+0.05, SE['cushion_top']+0.005), (0.105, 0.05, 0.03), 'M_CkSeat', axes=rot_x(-8), r=0.02, seg=2)
    by0, by1 = SE['base_y']
    rb(mb, (xs, (by0+by1)/2, FL+0.11), (SE['base_w']/2, (by1-by0)/2, 0.11), 'M_CkSeatFrame', r=0.01)
    rc = math.radians(SE['recline']); up = Vector((0, math.sin(rc), math.cos(rc))); aft = Vector((0, math.cos(rc), -math.sin(rc)))
    B = Vector((xs, SE['back_base_sta'], SE['back_base_wl']))
    rb(mb, B+up*(SE['back_len']/2)+aft*(SE['back_t']/2), (SE['back_w']/2, SE['back_t']/2, SE['back_len']/2), 'M_CkSeat', axes=(EX, aft, up), r=0.03, seg=2)
    rb(mb, B+up*(SE['back_len']+SE['head_len']/2+0.01)+aft*(SE['back_t']/2+0.01), (SE['head_w']/2, SE['back_t']/2-0.01, SE['head_len']/2), 'M_CkSeat', axes=(EX, aft, up), r=0.03, seg=2)
    rb(mb, B+up*0.4+aft*(SE['back_t']+0.03), (SE['back_w']/2-0.03, 0.03, 0.36), 'M_CkSeatFrame', axes=(EX, aft, up), r=0.01)
    for dx in (-1, 1):
        ax_ = xs+dx*(SE['back_w']/2+0.03)
        rb(mb, (ax_, SE['back_base_sta']+0.03-SE['arm_len']/2, SE['arm_wl']), (0.028, SE['arm_len']/2, 0.028), 'M_CkSeatFrame', r=0.01)
    build(mb, "CKPT_Seat_"+tag, origin=(xs, (by0+by1)/2, FL),
          detail="Crew seat envelope (FCOM p6 / TMJ Fig. 3): cushion top WL %.2f, front edge STA %.2f (TMJ Fig. 2 plan), back "
                 "reclined %.0f deg, headrest, 2 armrests at WL %.2f. Heights INFERRED from the design eye" %
                 (SE['cushion_top'], SE['front'], SE['recline'], SE['arm_wl']))
    mb = MB(); r0, r1 = SE['rails']
    for dx in (-1, 1):
        x0 = xs+dx*SE['rail_dx']; x1 = x0+s*SE['rail_splay']; d = Vector((x1-x0, r1-r0, 0)); dn = d.normalized()
        rb(mb, Vector(((x0+x1)/2, (r0+r1)/2, FL+0.018)), (0.015, d.length/2, 0.018), 'M_CkMetal', axes=(dn.cross(EZ).normalized(), dn, EZ), r=0.003)
    build(mb, "CKPT_SeatTracks_"+tag, detail="Angled seat tracks (seat moves back and outboard), splay INFERRED")
# ================================================================== CONTROL COLUMNS + YOKES
CO = KG['COL']; YO = KG['YOKE']
for s, tag in ((1, 'L'), (-1, 'R')):
    xc = s*KG['COL_X']; mb = MB()
    rb(mb, (xc, CO['sta'], FL+0.008), (0.065, 0.085, 0.010), 'M_CkLever', r=0.004)
    rb(mb, (xc, CO['sta'], (FL+CO['top'])/2), (CO['w']/2, CO['d']/2, (CO['top']-FL)/2), 'M_CkYoke', r=0.012, seg=2)
    hy, hz = CO['hub']
    v_, f_ = tube([(xc, CO['sta'], CO['top']-0.03), (xc, CO['sta'], CO['top']+0.05), (xc, CO['sta']+0.03, hz-0.02), (xc, hy-0.02, hz)], 0.034, n=16, seg=6)
    mb.add(v_, f_, 'M_CkYoke', smooth=True)
    build(mb, "CKPT_Column_"+tag, origin=(xc, CO['sta'], FL-0.04),
          detail="Control column (TMJ Fig. 17: square column, curved top), in line with the PFD; origin = pitch pivot below the "
                 "floor (INFERRED), rotate about X")
    t = math.radians(YO['tilt']); ly = Vector((0, math.cos(t), -math.sin(t))); lz = Vector((0, math.sin(t), math.cos(t)))
    hub = Vector((xc, hy, hz))
    def yl(a, b, c): return hub+a*EX+b*lz+c*ly
    mb = MB()
    v_, f_ = cylinder(yl(0, 0, -0.02), yl(0, 0, 0.035), CO['hub_r'], n=24); mb.add(v_, f_, 'M_CkYoke', smooth=True)
    rb(mb, yl(0, 0, 0.03), (0.075, 0.012, 0.035), 'M_CkYoke', axes=(EX, ly, lz), r=0.012, seg=2)
    for sg in (-1, 1):
        pts = [yl(sg*0.05, -0.005, 0.03)]+[yl(sg*a, b, 0.03) for (a, b) in YO['horn']]
        v_, f_ = tube(pts, YO['r'], n=12, seg=5); mb.add(v_, f_, 'M_CkYoke', smooth=True)
    M = Matrix((EX, ly, lz)).transposed().to_4x4(); M.translation = hub
    ob = build(mb, "CKPT_Yoke_"+tag, frame=M, detail="Ram's-horn yoke (TMJ Fig. 17, photos), span 0.34, tilted %.0f deg; origin at "
               "the hub, roll about local Y" % YO['tilt'])
    ob.parent = bpy.data.objects["CKPT_Column_"+tag]; ob.matrix_parent_inverse = ob.parent.matrix_world.inverted()
# ================================================================== RUDDER PEDALS
PD = KG['PEDAL']
for s, tag in ((1, 'L'), (-1, 'R')):
    xc = s*KG['COL_X']; py, pz = PD['pivot']; mb = MB()
    v_, f_ = cylinder((xc-0.17, py, pz), (xc+0.17, py, pz), 0.016, n=14); mb.add(v_, f_, 'M_CkMetal', smooth=True)
    for dx in (-0.17, 0.17):
        rb(mb, (xc+dx, py, pz+0.06), (0.012, 0.03, 0.07), 'M_CkMetal', r=0.003)
    build(mb, "CKPT_PedalSupport_"+tag, detail="Rudder-pedal pivot shaft + hangers (TMJ Fig. 9) - position INFERRED")
    for k, dx in enumerate((s*PD['dx'], -s*PD['dx'])):
        xp = xc+dx; mb = MB(); cy_, cz_ = PD['pad_c']
        rb(mb, (xp, (py+cy_)/2-0.005, (pz+cz_+PD['pad'][1]/2)/2), (0.012, 0.012, (pz-cz_-PD['pad'][1]/2)/2+0.01), 'M_CkMetal', r=0.003)
        rb(mb, (xp, cy_, cz_), (PD['pad'][0]/2, 0.012, PD['pad'][1]/2), 'M_CkLever', axes=rot_x(PD['tilt']), r=0.006)
        build(mb, "CKPT_Pedal_%s%d" % (tag, k+1), origin=(xp, py, pz),
              detail="Rudder/brake pedal (%s, %s); origin on the pivot, rotate about X" % ('inboard' if k == 1 else 'outboard', tag))
# ================================================================== SIDE CONSOLES, TILLER
CS = KG['CONSOLE']
for s, tag in ((1, 'L'), (-1, 'R')):
    yy = [CS['y0']+(CS['y1']-CS['y0'])*k/24 for k in range(25)]
    rings = [[(s*CS['x_in'], y, FL), (s*CS['x_in'], y, CS['top']), (s*(liner_x(y, CS['top'])-0.004), y, CS['top']), (s*(liner_x(y, FL+0.002)-0.004), y, FL)] for y in yy]
    V, F = close_loft(rings); mb = MB(); mb.add(V, F, 'M_CkLiner', smooth=False)
    build(mb, "CKPT_SideConsole_"+tag, detail="Side console: inner face BL %+.2f STA %.2f-%.2f (TMJ Fig. 2), top WL %.2f (photo)" %
          (s*CS['x_in'], CS['y0'], CS['y1'], CS['top']))
ST = KG['STOWAGE']
for s, tag in ((1, 'L'), (-1, 'R')):
    mb = MB(); ym = (ST['y0']+ST['y1'])/2; xo = liner_x(ym, CS['top']+ST['h'])-0.012; xi = ST['x_in']
    c = Vector((s*(xi+xo)/2, ym, CS['top']+ST['h']/2)); hs = ((xo-xi)/2, (ST['y1']-ST['y0'])/2, ST['h']/2)
    rb(mb, c, hs, 'M_CkLiner', r=0.008)
    rb(mb, c+Vector((0, 0, 0.004)), (hs[0]-0.015, hs[1]-0.015, hs[2]), 'M_CkCRT', r=0.004)
    build(mb, "CKPT_StowageBox_"+tag, detail="%s stowage box on the aft side console (TMJ Fig. 2), open-top tray - height INFERRED" % ('Captain' if s > 0 else 'F/O'))
TI = KG['TILLER']; mb = MB(); b0 = Vector((TI['x'], TI['y'], CS['top']))
v_, f_ = cylinder(b0, b0+0.015*EZ, 0.035, n=20); mb.add(v_, f_, 'M_CkUnit', smooth=True)
v_, f_ = tube([b0+0.01*EZ, b0+0.07*EZ, b0+Vector((-0.03, 0.02, 0.10)), b0+Vector((-0.06, 0.03, 0.105))], 0.011, n=10, seg=5); mb.add(v_, f_, 'M_CkLever', smooth=True)
v_, f_ = cylinder(b0+Vector((-0.06, 0.03, 0.09)), b0+Vector((-0.06, 0.03, 0.135)), 0.016, n=14); mb.add(v_, f_, 'M_CkLever', smooth=True)
build(mb, "CKPT_Tiller", origin=tuple(b0), detail="Nose-wheel steering tiller on the LH side console (FCOM p5) - position INFERRED")
# ================================================================== OVERHEAD + COMPASS
OH = KG['OVERHEAD']
def oh_hw(y): return min(OH['half_w'], OH['front_hw']+max(y-OH['y0'], 0.0)*OH['front_slope'])
def ovh(name, y0, y1, depth, detail):
    n = max(int((y1-y0)/0.02), 8); yy = [y0+(y1-y0)*k/n for k in range(n+1)]
    yk = OH['y0']+(OH['half_w']-OH['front_hw'])/OH['front_slope']
    if y0 < yk < y1: yy = sorted(set(yy+[yk]))
    rings = []
    for y in yy:
        hw = oh_hw(y); zs = liner_z(y, hw)-0.003; zc0 = liner_z(y, 0.0)-0.003; zf = zs-depth
        rings.append([(-hw, y, zf), (hw, y, zf), (hw, y, zs), (hw*0.5, y, liner_z(y, hw*0.5)-0.003), (0.0, y, zc0), (-hw*0.5, y, liner_z(y, hw*0.5)-0.003), (-hw, y, zs)])
    V, F = close_loft(rings); mb = MB(); mb.add(V, F, 'M_CkPanel', smooth=False); return build(mb, name, detail=detail)
ovh("CKPT_Overhead", OH['y0'], OH['y_cb'], OH['depth'], "Overhead panel (colour handout layout), BL +-%.2f, STA %.2f-%.2f, front narrowing "
    "to +-%.2f along the windshield top frames, face %.2f below the lining at its edges - from photos, ESTIMATED" % (OH['half_w'], OH['y0'], OH['y_cb'], OH['front_hw'], OH['depth']))
ovh("CKPT_OverheadCB", OH['y_cb'], OH['y1'], OH['depth']*0.6, "Overhead circuit-breaker panel (FCOM p5: aft of the overhead panel)")
mb = MB(); rb(mb, KG['COMPASS'], (0.035, 0.03, 0.03), 'M_CkUnit', r=0.008)
build(mb, "CKPT_StbyCompass", detail="Standby compass on the windshield centre post (photos)")
# ================================================================== RACKS, OBSERVER SEAT
def rack(name, x_in, side, detail):
    y = 0.5*(KG['RACK_Y'][0]+KG['RACK_Y'][1]); pts = [(x_in, FL)]
    ztop = liner_z(y, x_in)-0.01; pts.append((x_in, ztop))
    p0 = phi_x(y, x_in); p1 = phi_z(y, FL+0.002, side)
    for k in range(1, 21):
        ph = p0+(p1-p0)*k/20; x, z = liner_pt(y, ph); pts.append((x-side*0.006, z-0.006 if k < 20 else FL))
    V, F = close_loft([[(x, KG['RACK_Y'][0], z) for (x, z) in pts], [(x, KG['RACK_Y'][1], z) for (x, z) in pts]])
    mb = MB(); mb.add(V, F, 'M_CkRack', smooth=False); return build(mb, name, detail=detail)
rack("CKPT_Rack_L", KG['RACK_L_X'], 1, "LH avionic rack (TMJ Fig. 2): STA %.3f-%.3f, inner face BL %+.3f; full height to the lining INFERRED" % (KG['RACK_Y'][0], KG['RACK_Y'][1], KG['RACK_L_X']))
rack("CKPT_Rack_R", KG['RACK_R_X'], -1, "RH avionic rack (TMJ Fig. 2): STA %.3f-%.3f, inner face BL %+.3f; full height INFERRED" % (KG['RACK_Y'][0], KG['RACK_Y'][1], KG['RACK_R_X']))
o_ = KG['OBS_STOWED']; mb = MB()
rb(mb, ((o_['x0']+o_['x1'])/2, (o_['y0']+o_['y1'])/2, (o_['z0']+o_['z1'])/2), ((o_['x1']-o_['x0'])/2, (o_['y1']-o_['y0'])/2, (o_['z1']-o_['z0'])/2), 'M_CkSeat', r=0.015, seg=2)
rb(mb, ((o_['x0']+o_['x1'])/2, (o_['y0']+o_['y1'])/2, o_['z1']+0.04), (0.03, 0.05, 0.04), 'M_CkUnit', r=0.006)
build(mb, "CKPT_ObserverSeat_Stowed", detail="Observer seat folded against the LH side of the entrance (FCOM p7 / TMJ Fig. 4: mounted "
      "at the left side of the cockpit entrance; must be stowed for egress) - stowed shape INFERRED")
o_ = KG['OBS_DEPLOYED']; mb = MB()
rb(mb, ((o_['x0']+o_['x1'])/2, (o_['y0']+o_['y1'])/2, o_['pan_wl']-0.03), ((o_['x1']-o_['x0'])/2, (o_['y1']-o_['y0'])/2, 0.03), 'M_CkSeat', r=0.015, seg=2)
rb(mb, ((o_['x0']+o_['x1'])/2, sum(o_['back_y'])/2, (o_['pan_wl']+o_['back_top'])/2), ((o_['x1']-o_['x0'])/2, (o_['back_y'][1]-o_['back_y'][0])/2, (o_['back_top']-o_['pan_wl'])/2), 'M_CkSeat', r=0.015, seg=2)
ob = build(mb, "CKPT_ObserverSeat_Deployed", detail="Observer seat unfolded across the entrance passage (TMJ Fig. 2 position) - hidden by default")
ob.hide_viewport = True; ob.hide_render = True
# hide the cutters
def find_lc(name, root=vl.layer_collection):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
lc = find_lc("CUT_Cockpit")
if lc: lc.hide_viewport = True
# ================================================================== CHECKS
vl.update()
for side, tag in ((1, 'L'),):
    E = Vector(KG['EYE'])
    gy, gz = glass_bottom(E.x)
    checks['eye'] = tuple(round(c, 3) for c in E)
    checks['eye_above_floor'] = round(E.z-FL, 3)
    checks['eye_above_cushion'] = round(E.z-SE['cushion_top'], 3)
    checks['down_angle_to_glass_bottom_deg'] = round(math.degrees(math.atan2(E.z-gz, E.y-gy)), 1)
    rim_y = g_lip(E.x)-G['face_lean']-G['rim_fwd']; rim_z = g_zt(E.x)+G['rim_up']
    checks['down_angle_to_glareshield_rim_deg'] = round(math.degrees(math.atan2(E.z-rim_z, E.y-rim_y)), 1)
    (x0, z0), (x1, z1) = CK['WS'][3], CK['WS'][2]; zt_ = z0+(z1-z0)*(E.x-x0)/(x1-x0); yt_ = CK['ws_y'](E.x, zt_)
    checks['up_angle_to_windshield_top_deg'] = round(math.degrees(math.atan2(zt_-E.z, E.y-yt_)), 1)
    pfd = pp(0.534, KG['DU_SCREEN'][2], 0.0)
    checks['eye_to_PFD_m'] = round((pfd-E).length, 3)
    checks['PFD_look_down_deg'] = round(math.degrees(math.atan2(E.z-pfd.z, E.y-pfd.y)), 1)
    checks['PFD_view_angle_off_normal_deg'] = round(math.degrees((E-pfd).angle(PN)), 1)
    checks['glareshield_lip_to_panel_top_gap'] = round(g_zb(0.0)-pp(0, KG['PANEL_TOP_V']).z, 3)
    checks['panel_bottom_above_floor'] = round(pp(0, KG['PANEL_BOT_V']).z-FL, 3)
    checks['pedestal_top_above_floor_at_quadrant_and_aft'] = (round(interp(prof, 3.70)-FL, 3), round(prof[-1][1]-FL, 3)); checks['pedestal_top_minus_hump_top_at_3.70'] = round(interp(prof, 3.70)-hump_top(3.70), 3)
    checks['head_clearance_to_lining'] = round(liner_z(E.y, E.x)-(E.z+0.13), 3)
def evmesh(o):
    hv = o.hide_viewport; o.hide_viewport = False; vl.update()
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    o.hide_viewport = hv; return me
BV = {}
def bvh(name):
    if name not in BV:
        me = evmesh(bpy.data.objects[name]); BV[name] = (BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]),
                                                         [v.co.copy() for v in me.vertices]); bpy.data.meshes.remove(me)
    return BV[name]
def mindist(a, b):
    ta, va = bvh(a); tb, vb = bvh(b); d = 9.0
    for p in va:
        r = tb.find_nearest(p)
        if r[0] is not None: d = min(d, r[3])
    for p in vb:
        r = ta.find_nearest(p)
        if r[0] is not None: d = min(d, r[3])
    return round(d, 3)
for a, b in (("CKPT_Yoke_L", "CKPT_DU_PFD_L_Bezel"), ("CKPT_Yoke_L", "CKPT_Panel"), ("CKPT_Yoke_L", "CKPT_Seat_L"),
             ("CKPT_Column_L", "CKPT_Pedestal"), ("CKPT_Column_L", "CKPT_Seat_L"), ("CKPT_Pedal_L2", "CKPT_NLGHump"),
             ("CKPT_Seat_L", "CKPT_Pedestal"), ("CKPT_Seat_L", "CKPT_SideConsole_L"), ("CKPT_Seat_R", "CKPT_SideConsole_R"),
             ("CKPT_Seat_L", "CKPT_Rack_L"), ("CKPT_Pedestal", "CKPT_StepStowage"), ("CKPT_Overhead", "CKPT_Liner"),
             ("CKPT_Glareshield", "CKPT_Panel"), ("CKPT_Tiller", "CKPT_PanelWing_L"), ("CKPT_PanelWing_L", "CKPT_Liner")):
    checks['gap %s / %s' % (a[5:], b[5:])] = mindist(a, b)
# unexpected overlaps among the cockpit parts
names = [n for n in made if not n.endswith("_Glass") and n != "CKPT_ObserverSeat_Deployed"]
ok_pairs = {("CKPT_Floor", "CKPT_NLGHump"), ("CKPT_Floor", "CKPT_Pedestal"), ("CKPT_NLGHump", "CKPT_Pedestal"), ("CKPT_Panel", "CKPT_Pedestal")}
over = []
for i, a in enumerate(names):
    ta = bvh(a)[0]
    for b in names[i+1:]:
        if (a, b) in ok_pairs or (b, a) in ok_pairs: continue
        if ta.overlap(bvh(b)[0]): over.append(a[5:]+" x "+b[5:])
checks['overlaps'] = over
_sk = BVHTree.FromPolygons([v.co.copy() for v in FMESH.vertices], [tuple(p.vertices) for p in FMESH.polygons]); outside = {}
for n in names:
    if n == "CKPT_Liner" or n.startswith("CKPT_Reveal"): continue
    for p in bvh(n)[1]:
        if _sk.ray_cast(p, Vector((1 if p.x >= 0 else -1, 0, 0)))[0] is None:
            d = _sk.find_nearest(p)[3]
            if d > outside.get(n, 0.0): outside[n] = round(d, 3)
checks['outside_skin'] = outside
bpy.data.meshes.remove(FMESH)
bpy.ops.wm.save_mainfile()
result = {"made": len(made), "objects": made, "checks": checks}
import json
json.dump(result, open(SCR+r"\_ck_result.json", "w"), indent=1)
