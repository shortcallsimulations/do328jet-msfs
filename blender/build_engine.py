# DO328JET  -  PW306B engines, nacelles and pylons (detail pass).
# Run after build_wing.py (the pylon is fitted to the wing).  Builds the LEFT installation from the data in
# eng_geom.py, then copies it to the right wing (identical engines: same handedness, fan turns the same way;
# only the pylon is mirrored).
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_geom.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\wing_geom.py", encoding="utf-8").read())
init_foil(open(SCR+r"\doa5.dat", encoding="utf-8").read().split('\n'))

scn = bpy.context.scene
C_NAC = bpy.data.collections["EXT_Nacelles"]
for n in ("NAC_Nacelle", "NAC_Pylon", "NAC_FanFace", "NAC_Exhaust"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
CL = coll("EXT_Engine_L", C_NAC); CR = coll("EXT_Engine_R", C_NAC)
clear_coll(CL); clear_coll(CR)

def W(sta, phi, r):
    return (BLE+r*math.sin(phi), sta, ZE+r*math.cos(phi))
NPHI = 128
GAP = 0.003           # cowl joint gaps
T_SKIN = 0.014        # cowl thickness
TH_H = 0.40           # door hinge line angle from top (rad); apron between +-TH_H
made = []

# =====================================================================================================
# 1. INLET COWL  (lip + inlet duct + rear bulkhead) - one closed solid
# =====================================================================================================
def inlet_loop(phi):
    """closed meridian loop: outer (joint -> highlight) -> inner duct (-> flange A) -> bulkhead.
    returns list of (sta, r, material of the segment that starts here)"""
    pts = []
    xs_o = [STA_J1-GAP-(STA_J1-GAP-X_LIPEND)*k/14 for k in range(15)]                 # joint -> lip end
    lip = [X_LIPEND-(X_LIPEND-STA_HL)*(1-math.cos(0.5*math.pi*k/16)) for k in range(1, 17)]  # dense near HL
    for x in xs_o: pts.append((x, r_oml(x, phi), 'M_NacPaint' if x > 7.26 else 'M_LipMetal'))
    for x in lip: pts.append((x, r_oml(x, phi), 'M_LipMetal'))
    xi = [STA_HL+(0.095)*(1-math.cos(0.5*math.pi*k/10)) for k in range(1, 11)]
    xi += [STA_HL+0.095+(STA_A-STA_HL-0.095)*k/12 for k in range(1, 13)]
    for x in xi: pts.append((x, r_inlet(x), 'M_LipMetal' if x < 7.215 else 'M_DuctLiner'))
    pts[-1] = (pts[-1][0], pts[-1][1], 'M_Primer')                                    # bulkhead face
    pts.append((STA_A, r_oml(STA_J1-GAP, phi)-0.03, 'M_Primer'))
    return pts
def loop_solid_fast(loop_fn, nphi=NPHI):
    """same as loop_solid but with shared vertices (welded)"""
    rows = [loop_fn(2*math.pi*j/nphi) for j in range(nphi)]; L = len(rows[0])
    mb = MB(); verts = [W(x, 2*math.pi*j/nphi, r) for j, row in enumerate(rows) for (x, r, m) in row]
    mb.v = verts
    for j in range(nphi):
        j2 = (j+1) % nphi
        for k in range(L):
            k2 = (k+1) % L
            mb.f.append((j*L+k, j*L+k2, j2*L+k2, j2*L+k)); mb.m.append(rows[j][k][2]); mb.s.append(True)
    return mb
mb = loop_solid_fast(inlet_loop)
made.append(mb.build("NAC_InletCowl_L", CL).name)

# =====================================================================================================
# 2. ACCESS COWL DOORS (LH / RH, hinged at the apron edges) + APRON (fixed, under the pylon)
# =====================================================================================================
XD0, XD1 = STA_J1+GAP, STA_J2-GAP
def door_xs(n=40): return [XD0+(XD1-XD0)*k/n for k in range(n+1)]
def cowl_panel(phi0, phi1, nphi, x0=XD0, x1=XD1, nx=40, t=T_SKIN, mo='M_NacPaint', mi='M_Primer'):
    us = [x0+(x1-x0)*k/nx for k in range(nx+1)]; vs = [phi0+(phi1-phi0)*k/nphi for k in range(nphi+1)]
    v, f = shell_patch(lambda x, ph: W(x, ph, r_oml(x, ph)), lambda x, ph: W(x, ph, r_oml(x, ph)-t), us, vs)
    nq = (len(us)-1)*(len(vs)-1)
    ms = [(mo if i % 2 == 0 else mi) if i < 2*nq else 'M_Primer' for i in range(len(f))]
    return MB().add(v, f, ms)
def frame_rib(x, phi0, phi1, nphi, depth=0.03, w=0.018, t_off=T_SKIN):
    us = [x-w/2, x+w/2]; vs = [phi0+(phi1-phi0)*k/nphi for k in range(nphi+1)]
    return shell_patch(lambda xx, ph: W(xx, ph, r_oml(xx, ph)-t_off+0.001), lambda xx, ph: W(xx, ph, r_oml(xx, ph)-t_off-depth), us, vs)
def long_rib(phi, x0, x1, depth=0.025, w=0.016, nx=30):
    us = [x0+(x1-x0)*k/nx for k in range(nx+1)]
    dphi = w/0.5
    vs = [phi-dphi/2, phi+dphi/2]
    return shell_patch(lambda xx, ph: W(xx, ph, r_oml(xx, ph)-T_SKIN+0.001), lambda xx, ph: W(xx, ph, r_oml(xx, ph)-T_SKIN-depth), us, vs)

DOOR_FRAMES = [XD0+0.03, 8.27, 8.86, XD1-0.03]     # TMJ Powerplant Fig. 1/2 (door interior views)
HINGES_X = [7.82, 8.53, 9.24]
LATCH_X = [7.80, 8.20, 8.62, 9.05]
def build_door(side):
    s = 1 if side == 'L' else -1
    p0, p1 = (TH_H+GAP/0.55, math.pi-GAP/0.6) if s > 0 else (-math.pi+GAP/0.6, -TH_H-GAP/0.55)
    mb = cowl_panel(p0, p1, 56)
    # inner structure: circumferential frames, edge members, hinge fittings, latch keepers
    for x in DOOR_FRAMES:
        v, f = frame_rib(x, p0+0.02, p1-0.02, 40, depth=(0.018 if x > 9.2 else 0.022)); mb.add(v, f, 'M_Primer')
    for ph in (p0+0.025, p1-0.025):
        v, f = long_rib(ph, XD0+0.02, XD1-0.02); mb.add(v, f, 'M_Primer')
    ph_h = p0 if s > 0 else p1
    for x in HINGES_X:                      # hinge knuckles at the apron edge
        P = Vector(W(x, ph_h, r_oml(x, ph_h)-0.012)); tang = Vector(W(x, ph_h+0.01, 1.0))-Vector(W(x, ph_h, 1.0))
        v, f = rbox(P, (0.016, 0.035, 0.012), r=0.004); mb.add(v, f, 'M_Alu')
    ph_b = p1 if s > 0 else p0
    for x in LATCH_X:                       # latch keepers (inner) + flush latch handles (outer)
        P = Vector(W(x, ph_b-s*0.03, r_oml(x, ph_b)-0.030))
        v, f = rbox(P, (0.03, 0.025, 0.012), r=0.004); mb.add(v, f, 'M_Alu')
        Po = Vector(W(x, ph_b-s*0.012, r_oml(x, ph_b)+0.0015))
        v, f = rbox(Po, (0.012, 0.045, 0.004), r=0.002); mb.add(v, f, 'M_Dark')
    # hold-open rods stowed along the inner skin (fwd + aft)
    # (TMJ Powerplant Fig. 1: the rods lie along the forward and aft frames, clipped to them)
    for x in (XD0+0.058, XD1-0.052):
        pts = [W(x, ph_h+s*(0.10+0.9*k/12), r_oml(x, ph_h+s*(0.10+0.9*k/12))-T_SKIN-0.020) for k in range(13)]
        v, f = tube(pts, 0.008, n=10); mb.add(v, f, 'M_Alu')
        for k in (1, 6, 11):                # stow clips
            P = Vector(pts[k]); v, f = rbox(P, (0.012, 0.012, 0.012), r=0.003); mb.add(v, f, 'M_Primer')
        P = Vector(pts[-1]); v, f = rbox(P, (0.016, 0.016, 0.016), r=0.005); mb.add(v, f, 'M_Alu')   # end fitting
    # fire-detection loop on the inner skin
    ring = []
    for (x, ph) in [(7.80, ph_h+s*0.35), (8.85, ph_h+s*0.35), (8.85, ph_h+s*1.8), (8.10, ph_h+s*1.8), (8.10, ph_h+s*1.1),
                    (7.80, ph_h+s*1.1), (7.80, ph_h+s*0.36)]:
        ring.append(W(x, ph, r_oml(x, ph)-T_SKIN-0.010))
    v, f = tube(ring, 0.003, n=6, smooth=False); mb.add(v, f, 'M_Stainless')
    # hinge axis: straight line through the fwd and aft hinge points (outer skin, apron edge)
    hp0 = W(HINGES_X[0], ph_h, r_oml(HINGES_X[0], ph_h)); hp1 = W(HINGES_X[-1], ph_h, r_oml(HINGES_X[-1], ph_h))
    fr = hinge_frame(hp0, hp1)
    o = mb.build(f"NAC_CowlDoor{side}_L", CL, frame=fr)
    o["open_motion"] = ("Access cowl door, hinged at the apron (3 hinges, quick-disconnect pins); opens upward ~100 deg "
                        "(gull-wing) and is held by a forward and an aft hold-open rod. Rotate about local X.")
    return o
for sd in ('L', 'R'):
    made.append(build_door(sd).name)
mb = cowl_panel(-TH_H+GAP/0.55, TH_H-GAP/0.55, 20, mi='M_Primer')
made.append(mb.build("NAC_Apron_L", CL).name)

# =====================================================================================================
# 3. AFTERBODY + EXHAUST NOZZLE (fixed)  - closed solid
# =====================================================================================================
_X0 = STA_CE+0.006
_AFT_IN = ([(STA_EXIT, R_EXIT_I)]+[(STA_EXIT-(STA_EXIT-_X0)*k/24, r_nozzle(STA_EXIT-(STA_EXIT-_X0)*k/24)) for k in range(1, 25)]
           +[(STA_CE+0.004, R_NOZ_BORE-0.001), (STA_CE-0.010, R_NOZ_BORE), (STA_J2+GAP, R_NOZ_BORE)])
def aft_loop(phi):
    pts = []
    xs = [STA_J2+GAP+(STA_EXIT-STA_J2-GAP)*k/30 for k in range(31)]
    for x in xs: pts.append((x, r_oml(x, phi), 'M_NacPaint'))
    pts[-1] = (STA_EXIT, R_EXIT_O, 'M_HotMetal')
    for (x, r) in _AFT_IN[:-1]: pts.append((x, r, 'M_HotMetal'))
    pts.append((_AFT_IN[-1][0], _AFT_IN[-1][1], 'M_Primer'))
    return pts
mb = loop_solid_fast(aft_loop)
made.append(mb.build("NAC_Afterbody_L", CL).name)

# =====================================================================================================
# 4. PYLON  (Flight Controls side view: LE from the nacelle top at STA 7.56 to the wing LE; aft fairing to PYL_TAIL_END)
# =====================================================================================================
_SW = sec(BLE)
def wing_low(x):
    if x <= _SW['le']+0.002 or x >= _SW['te']: return te_point(_SW)[1] if x >= _SW['te'] else le_point(_SW)[1]
    return z_surf(_SW, x, -1)
# LE line from the side view; the nose is a blunt bull-nose (photos: "cowling in flight", "rh engine wing view")
# rising almost vertically off the nacelle top, not a knife edge
_LE = pchip([7.552, 7.556, 7.566, 7.590, 7.640, 7.700, 7.837, 8.157, 8.414, 8.751, 9.000, 9.172],
            [3.447, 3.468, 3.487, 3.508, 3.540, 3.575, 3.656, 3.755, 3.805, 3.840, 3.858, 3.866])
# v11.3 aft pylon fairing.  SIDE PROFILE from the author's LH side-on ground photo (Philip Rushmore), scaled by the wing chord
# right above it (LE u 810 = STA 9.170, TE u 1617 = 11.488; WL from the nozzle-exit centre = WL 2.90 and the wing TE =
# WL 3.82, 341 px/m): the dark edge under the fairing runs from the top of the nozzle exit (3.19 @10.32) through 3.24
# @10.55, 3.30 @10.84, 3.38 @11.07, 3.49 @11.30, 3.59 @11.40, 3.69 @11.48 to the tip at STA 11.525 / WL 3.77 - about
# 4 cm behind and 5 cm below the wing TE (the author: only the pylon fairing passes the TE, "by a very small amount").  The
# photo also shows a vertical panel line at STA ~10.84, i.e. at the flap-hinge vertical (10.90) where PYL_FlapFairing
# splits off.  PLAN WIDTH: the documented 0.31 m with the v11.2 rounded taper from 11.01 (in-flight cabin photos; those
# cameras were solved with the old 10.099 exit, so the v11.2 fairing came out 6-13 cm too shallow in the side view).
# v11.0: deep body to 11.66; v11.2: shallow body to 11.50.  Tools: Model/scripts/tools/p3fit/ (side photo), tools/pyl/.
PYL_TAIL_END = 11.525
_PBOT = pchip([STA_EXIT, 10.45, 10.65, 10.85, 11.05, 11.25, 11.40, 11.48, PYL_TAIL_END],
              [ZE+r_oml(STA_EXIT, 0.0)-0.012, 3.214, 3.257, 3.300, 3.372, 3.459, 3.594, 3.693, 3.771])
_PTAIL_X0 = 11.20
_PTAIL_TOP = pchip([_PTAIL_X0, 11.35, 11.46, PYL_TAIL_END], [3.86, 3.85, 3.825, 3.781])
_PW_X0, _PW_L, _P_AFT = 11.011, 0.463, 2.545   # width taper start / length, aft superellipse exponent
def pyl_bot(x):
    if x <= STA_EXIT: return ZE+r_oml(x, 0.0)-0.012
    return _PBOT(x)
def pyl_top(x):
    """pylon top: sloped leading edge up to the wing LE stagnation point, then 35 mm inside the wing"""
    if x < 9.12: return _LE(x)
    zw = wing_low(min(max(x, _SW['le']+0.01), _SW['te']-0.01))+0.035
    if x < 9.30:
        k = sstep(9.12, 9.30, x); return (1-k)*_LE(min(x, 9.172))+k*zw
    if x > _PTAIL_X0: return _PTAIL_TOP(x)
    return zw
def pyl_w(x):
    t = min(max((x-7.552)/0.07, 0.0), 1.0)
    w = 0.155*math.sqrt(max(1.0-(1.0-t)**2, 0.0))           # elliptical (blunt) nose in plan
    if x > _PW_X0:                                          # full width to ~11.0, then a rounded nose-cone tail
        w *= math.sqrt(max(1.0-((x-_PW_X0)/_PW_L)**2, 0.02))
    return max(w, 0.004)
def pyl_section(x, n=40, p=None):
    if p is None: p = 3.2-(3.2-_P_AFT)*sstep(10.3, 11.3, x)  # rounder sections aft
    zb, zt, w = pyl_bot(x), pyl_top(x), pyl_w(x)
    zc = 0.5*(zb+zt); h = max(0.5*(zt-zb), 0.002); pts = []
    for k in range(n):
        t = 2*math.pi*k/n; c = math.cos(t); s_ = math.sin(t)
        pts.append((BLE+w*math.copysign(abs(c)**(2/p), c), x, zc+h*math.copysign(abs(s_)**(2/p), s_)))
    return pts
xs = [7.5525, 7.554, 7.556, 7.559, 7.563, 7.568, 7.575, 7.585, 7.60, 7.62, 7.65, 7.70, 7.78, 7.88]+[7.88+0.1*k for k in range(1, 36)]+\
     [STA_EXIT, 10.32, 10.35, 10.40, 10.45, 10.55, 10.65, 10.75, 10.85, 10.95, 11.05, 11.15, 11.25, 11.35, 11.40, 11.44, 11.47, 11.49, 11.505, 11.513]
xs = sorted(set([round(x, 4) for x in xs if x <= PYL_TAIL_END-0.009]))
rows = [pyl_section(x) for x in xs]
v, f = grid(rows, closed_u=False, closed_v=True)
f += [tuple(reversed(fc)) for fc in cap_ring(v, list(range(40)), (BLE, xs[0], 0.5*(pyl_bot(xs[0])+pyl_top(xs[0]))))]
base = (len(rows)-1)*40
f += cap_ring(v, [base+k for k in range(40)], (BLE, PYL_TAIL_END, pyl_top(PYL_TAIL_END-0.01)-0.01))
mb = MB().add(v, f, 'M_NacPaint')
made.append(mb.build("PYL_Pylon_L", CL).name)

# pylon side inspection panels (TMJ Powerplant Fig. 12/13: three oval panels each side) with the small NACA
# ventilation inlets the photos show in the forward two ("rh engine wing view", "cowling in flight")
PYL_P = 3.2
def pyl_side(x, z, side, dr=0.0):
    zb, zt, w = pyl_bot(x), pyl_top(x), pyl_w(x); zc = 0.5*(zb+zt); h = 0.5*(zt-zb)
    u = min(abs((z-zc)/h), 0.999)
    return Vector((BLE+side*(w*(1.0-u**PYL_P)**(1.0/PYL_P)+dr), x, z))
def disc(s, t): return s*math.sqrt(max(1-t*t/2, 0)), t*math.sqrt(max(1-s*s/2, 0))
mbp = MB()
PANELS = [(8.55, 3.610, True), (9.37, 3.550, True), (9.68, 3.520, False)]   # (STA, WL centre, NACA vent)
for side in (1, -1):
    for (xc, zc_, vent) in PANELS:
        A, B = 0.120, 0.075
        g = [-1+2*k/8 for k in range(9)]
        def pp(s, t, dr, xc=xc, zc_=zc_):
            a, b = disc(s, t); return pyl_side(xc+A*a, zc_+B*b, side, dr)
        v, f = shell_patch(lambda s, t: pp(s, t, 0.0008), lambda s, t: pp(s, t, -0.002), g, g)
        if side < 0: f = [tuple(reversed(fc)) for fc in f]
        mbp.add(v, f, 'M_NacPaint')
        for k in range(18):                                    # fastener ring
            th = 2*math.pi*k/18; P = pyl_side(xc+(A-0.011)*math.cos(th), zc_+(B-0.011)*math.sin(th), side, 0.0008)
            v, f = cylinder(P, P+Vector((side*0.0012, 0, 0)), 0.003, n=8); mbp.add(v, f, 'M_Alu')
        if not vent: continue
        L, Wa, dep = 0.068, 0.022, 0.005                         # NACA: point forward, opening aft
        x0 = xc-0.040
        def wv(t): return Wa*(0.12+0.88*t**1.6)
        def pv(t, s, dr, x0=x0, zc_=zc_):
            return pyl_side(x0+L*t, zc_+s*wv(t)/2, side, dr)
        us = [k/8 for k in range(9)]; vs = [-1+2*k/4 for k in range(5)]
        v, f = shell_patch(lambda t, s: pv(t, s, 0.0012), lambda t, s: pv(t, s, -0.0015), us, vs)
        if side < 0: f = [tuple(reversed(fc)) for fc in f]
        mbp.add(v, f, 'M_Dark')
        xa = x0+L
        lip = [pyl_side(xa, zc_+s*(Wa/2+0.002), side, 0.0012+dep*math.sin(math.pi*(k/6))**0.5) for k, s in enumerate([-1+2*j/6 for j in range(7)])]
        v, f = tube(lip, 0.0018, n=8); mbp.add(v, f, 'M_NacPaint')
        C = pyl_side(xa-0.001, zc_, side, 0.0012+dep*0.45)
        v, f = rbox(C, (dep*0.45, 0.0012, Wa/2-0.002), r=0.0008); mbp.add(v, f, 'M_Dark')
made.append(mbp.build("PYL_Details_L", CL, sharp=40).name)

# =====================================================================================================
# ENGINE (fan, static fan module, casings, exhaust) + external hardware
# =====================================================================================================
exec(open(SCR+r"\eng_core.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_acc.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_ext.py", encoding="utf-8").read())

# =====================================================================================================
# 5. COPY TO THE RIGHT WING (translate; pylon mirrored)
# =====================================================================================================
DX = -2*BLE
def copy_right(ob):
    nm = ob.name[:-2]+"_R"
    old = bpy.data.objects.get(nm)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    me = ob.data.copy(); me.name = nm
    o2 = bpy.data.objects.new(nm, me); CR.objects.link(o2)
    if ob.name.startswith("PYL_"):
        me.transform(ob.matrix_world); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals()
        o2.matrix_world = Matrix.Identity(4)
    else:
        o2.matrix_world = Matrix.Translation((DX, 0, 0)) @ ob.matrix_world
    for k in ob.keys(): o2[k] = ob[k]
    return o2
CMAP = {}
for ob in list(CL.objects):
    CMAP[ob.name] = copy_right(ob)
for ob in list(CL.objects):                       # keep the parenting (details ride on their doors)
    if ob.parent is not None and ob.parent.name in CMAP:
        c = CMAP[ob.name]; p = CMAP[ob.parent.name]; Mw = c.matrix_world.copy()
        c.parent = p; c.matrix_parent_inverse = p.matrix_world.inverted(); c.matrix_world = Mw
bpy.ops.wm.save_mainfile()
result = {"made": made, "R": [o.name for o in CR.objects],
          "faces": {o.name: len(o.data.polygons) for o in CL.objects}}
