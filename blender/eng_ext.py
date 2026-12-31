# DO328JET - nacelle exterior details (exec'd by build_engine.py after the cowls; same globals)
# Positions from TMJ Powerplant Fig. 12/13 (LH / RH cowling: vents, NACA inlets, doors, drains), Fig. 1/2
# (door interiors) and the in-flight photos ("rh engine wing view": LH-side features; "lh engine wing view" and
# "cowling in flight": RH-side NACA inlets + drain mast).  phi > 0 = LH side of the nacelle (+X), phi < 0 = RH side.
import math
from mathutils import Vector

def S(sta, phi_deg, dr=0.0):
    ph = math.radians(phi_deg); return Vector(W(sta, ph, r_oml(sta, ph)+dr))
def surf_frame(sta, phi_deg):
    """(t_circ, t_axial, normal) on the nacelle OML"""
    ph = math.radians(phi_deg); h = 0.004
    P0 = Vector(W(sta, ph, r_oml(sta, ph)))
    Px = Vector(W(sta+h, ph, r_oml(sta+h, ph)))-Vector(W(sta-h, ph, r_oml(sta-h, ph)))
    Pp = Vector(W(sta, ph+h, r_oml(sta, ph+h)))-Vector(W(sta, ph-h, r_oml(sta, ph-h)))
    n = Pp.cross(Px).normalized()
    if n.dot(P0-Vector((BLE, sta, ZE))) < 0: n = -n
    ta = Px.normalized(); tc = ta.cross(n).normalized()
    return tc, n.cross(tc).normalized(), n
def dphi(sta, ph, length):
    return math.degrees(length/r_oml(sta, math.radians(ph)))
def patch(mb, sta0, sta1, ph0, ph1, mname, up=0.0012, down=0.003, nx=6, np_=6):
    """conformal raised panel (flush door / access panel outline)"""
    us = [sta0+(sta1-sta0)*k/nx for k in range(nx+1)]; vs = [ph0+(ph1-ph0)*k/np_ for k in range(np_+1)]
    v, f = shell_patch(lambda x, p: S(x, p, up), lambda x, p: S(x, p, -down), us, vs); mb.add(v, f, mname)
def screws(mb, sta0, sta1, ph0, ph1, nx=3, np_=3, inset=0.010):
    """screw heads around an access panel"""
    pts = []
    di = dphi(0.5*(sta0+sta1), 0.5*(ph0+ph1), inset)
    for k in range(nx+1):
        x = sta0+inset+(sta1-sta0-2*inset)*k/nx; pts += [(x, ph0+di), (x, ph1-di)]
    for k in range(1, np_):
        p = ph0+di+(ph1-ph0-2*di)*k/np_; pts += [(sta0+inset, p), (sta1-inset, p)]
    for (x, p) in pts:
        tc, ta, nn = surf_frame(x, p); P = S(x, p, 0.0008)
        v, f = cylinder(P, P+nn*0.0012, 0.0035, n=8); mb.add(v, f, 'M_Alu')
def flush_latch(mb, sta, ph, L=0.045, w=0.010):
    tc, ta, nn = surf_frame(sta, ph); P = S(sta, ph, 0.0012)
    v, f = rbox(P, (w/2, L/2, 0.0012), axes=(tc, ta, nn), r=0.001); mb.add(v, f, 'M_Alu')
    v, f = rbox(P+nn*0.0008, (w/2-0.002, L/2-0.008, 0.0008), axes=(tc, ta, nn), r=0.0006); mb.add(v, f, 'M_Dark')
def louvre_grid(mb, sta0, sta1, rows, nslot=5, slot_ax=0.018, slot_c=0.026):
    """anti-ice exhaust louvres: rows of short slots (dark opening + raised forward lip)"""
    for ph in rows:
        dp = dphi(0.5*(sta0+sta1), ph, slot_c)
        for k in range(nslot):
            x = sta0+(sta1-sta0-slot_ax)*k/(nslot-1)
            patch(mb, x, x+slot_ax, ph-dp/2, ph+dp/2, 'M_Dark', up=0.0006, down=0.002, nx=1, np_=2)
            tc, ta, nn = surf_frame(x+0.002, ph); P = S(x+0.002, ph, 0.002)
            v, f = rbox(P, (slot_c/2, 0.003, 0.0022), axes=(tc, ta, nn), r=0.001); mb.add(v, f, 'M_NacPaint')
def naca_inlet(mb, sta0, L, ph_c, W_aft, depth=0.012):
    """NACA submerged inlet: dark ramp narrowing forward, opening at the aft end under a raised lip"""
    def w(t): return W_aft*(0.10+0.90*t**1.6)
    us = [k/10 for k in range(11)]; vs = [-1+2*k/6 for k in range(7)]
    def P(t, s, dr):
        x = sta0+L*t; return S(x, ph_c+s*dphi(x, ph_c, w(t)/2), dr)
    v, f = shell_patch(lambda t, s: P(t, s, 0.0006), lambda t, s: P(t, s, -0.002), us, vs); mb.add(v, f, 'M_Dark')
    xa = sta0+L; tc, ta, nn = surf_frame(xa, ph_c)
    # thin lip over the opening (flush with the skin at its ends), dark opening face beneath it
    arc = [S(xa, ph_c+s*dphi(xa, ph_c, W_aft/2+0.002), 0.0) for s in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)]
    lip = [p+nn*(depth*math.sin(math.pi*(k/8))**0.5) for k, p in enumerate(arc)]
    v, f = tube(lip, 0.0022, n=8); mb.add(v, f, 'M_NacPaint')
    C = S(xa-0.001, ph_c, depth*0.42)
    v, f = rbox(C, (W_aft/2-0.002, 0.0015, depth*0.42), axes=(tc, ta, nn), r=0.001); mb.add(v, f, 'M_Dark')
def outlet(mb, sta, ph, r=0.022, depth=0.008, mname='M_Alu'):
    tc, ta, nn = surf_frame(sta, ph); P = S(sta, ph, -0.004)
    v, f = cylinder(P, P+nn*(0.004+depth), r, n=20, r1=r*0.92); mb.add(v, f, mname)
    v, f = cylinder(P+nn*(0.004+depth-0.003), P+nn*(0.004+depth+0.0005), r*0.78, n=20); mb.add(v, f, 'M_Dark')
def rect_outlet(mb, sta, ph, ax=0.040, circ=0.022, hood=0.010):
    """small rectangular exhaust with an overhanging lip facing aft (cowling-in-flight photo)"""
    tc, ta, nn = surf_frame(sta, ph)
    patch(mb, sta-ax/2, sta+ax/2, ph-dphi(sta, ph, circ/2), ph+dphi(sta, ph, circ/2), 'M_Dark', up=0.0006, down=0.002, nx=2, np_=2)
    v, f = rbox(S(sta-ax*0.1, ph, hood*0.5), (circ/2+0.003, ax*0.45, hood*0.5), axes=(tc, ta, nn), r=0.003); mb.add(v, f, 'M_NacPaint')
    v, f = rbox(S(sta+ax*0.36, ph, hood*0.5), (circ/2, 0.0015, hood*0.45), axes=(tc, ta, nn), r=0.001); mb.add(v, f, 'M_Dark')
def oval_outlet(mb, sta, ph, a=0.045, b=0.018, mname='M_Alu'):
    tc, ta, nn = surf_frame(sta, ph); P = S(sta, ph, 0.001)
    v, f = rbox(P, (b, a, 0.004), axes=(tc, ta, nn), r=min(a, b)*0.9); mb.add(v, f, mname)
    v, f = rbox(P+nn*0.002, (b*0.75, a*0.85, 0.0035), axes=(tc, ta, nn), r=min(a, b)*0.7); mb.add(v, f, 'M_Dark')
def drain_mast(mb, sta, ph, chord=0.10, height=0.085, sweep=35.0, t=0.13):
    tc, ta, nn = surf_frame(sta, ph); base = S(sta, ph, -0.006)
    secs_ = []
    for k in range(6):
        s_ = k/5; c = chord*(1-0.45*s_); h = 0.006+height*s_
        off = ta*(h*math.tan(math.radians(sweep)))
        row = []
        for j in range(17):
            a = 2*math.pi*j/16; u = 0.5*(1-math.cos(a)); side = 1 if j <= 8 else -1
            yt = 5*t*(0.2969*math.sqrt(max(u, 0))-0.1260*u-0.3516*u*u+0.2843*u**3-0.1036*u**4)
            row.append(tuple(base+off+nn*h+ta*(u*c)+tc*(side*yt*c)))
        secs_.append(row)
    v, f = grid(secs_)
    f.append(tuple(range(5*17, 6*17)))
    mb.add(v, f, 'M_LinkGrey')
    tip = base+nn*(height+0.006)+ta*((height)*math.tan(math.radians(sweep))+0.03)
    v, f = cylinder(tip-ta*0.01, tip+ta*0.012, 0.005, n=10); mb.add(v, f, 'M_Stainless')

# route each feature to the panel it sits on, so it moves with that panel (doors open)
MBX = {'in': MB(), 'dL': MB(), 'dR': MB(), 'ab': MB()}
def T(sta, ph):
    if sta < STA_J1: return MBX['in']
    if sta > STA_J2: return MBX['ab']
    return MBX['dL'] if ph > 0 else MBX['dR']
# ---------------- LH side (phi > 0)  [Fig. 12 + "rh engine wing view"] ----------------
louvre_grid(T(7.50, 150), 7.42, 7.58, rows=(141, 150, 159))             # anti-ice exhaust louvres, 3 x 5
patch(T(7.48, 104), 7.38, 7.59, 92, 117, 'M_NacPaint')                   # anti-ice nozzle access door
screws(T(7.48, 104), 7.38, 7.59, 92, 117, nx=3, np_=3)
patch(T(8.22, 53), 8.15, 8.29, 43, 63, 'M_NacPaint')                     # oil fill / blowout door
flush_latch(T(8.22, 53), 8.255, 59.5); flush_latch(T(8.22, 53), 8.265, 46.5)
patch(T(8.67, 159), 8.62, 8.72, 152, 166, 'M_NacPaint')                  # fire extinguisher access door
outlet(T(9.10, 148), 9.10, 148, r=0.026)                                 # wing de-ice pre-cooler exit
# ---------------- RH side (phi < 0)  [Fig. 13 + "lh engine wing view" / "cowling in flight"] ----------------
naca_inlet(T(8.18, -36), 8.10, 0.16, -36, 0.052)                         # nacelle ventilation intake (NACA)
naca_inlet(T(8.21, -135), 8.12, 0.18, -135, 0.058)                       # DC generator cooling intake (NACA)
outlet(T(7.50, -155), 7.50, -155, r=0.014, depth=0.003)                  # alternator intake (inlet cowl)
patch(T(8.61, -156), 8.55, 8.68, -162, -150, 'M_NacPaint')               # fire extinguisher access door
# afterbody features: measured on the v10 afterbody (9.40-10.10) and mapped onto the v11.2 one (9.42-10.30) in proportion
patch(T(9.71, -120), 9.634, 9.798, -128, -112, 'M_NacPaint')             # afterbody access panel
screws(T(9.71, -120), 9.634, 9.798, -128, -112, nx=2, np_=2, inset=0.008)
oval_outlet(T(9.735, -150), 9.735, -150, a=0.060, b=0.018)               # ECS pre-cooler exhaust
# ---------------- bottom ----------------
rect_outlet(T(9.22, -174), 9.22, -174, ax=0.036, circ=0.020)            # nacelle ventilation exhaust
rect_outlet(T(8.32, -166), 8.32, -166, ax=0.050, circ=0.028)            # DC generator cooling exhaust
rect_outlet(T(7.97, -160), 7.97, -160, ax=0.034, circ=0.022)            # alternator cooling exhaust
outlet(T(7.82, -170), 7.82, -170, r=0.020)                               # air turbine starter exhaust
drain_mast(T(8.36, -178), 8.36, -178)                                    # main drain mast (RH door)
PARENT = {'in': "NAC_InletCowl_L", 'dL': "NAC_CowlDoorL_L", 'dR': "NAC_CowlDoorR_L", 'ab': "NAC_Afterbody_L"}
NAMES = {'in': "NAC_InletDetails_L", 'dL': "NAC_DoorLDetails_L", 'dR': "NAC_DoorRDetails_L", 'ab': "NAC_AftDetails_L"}
for k, mbk in MBX.items():
    if not mbk.f: continue
    od = mbk.build(NAMES[k], CL, sharp=40); par = bpy.data.objects[PARENT[k]]
    od.parent = par; od.matrix_parent_inverse = par.matrix_world.inverted(); made.append(od.name)

# ---------------- RH door inner side (TMJ Powerplant Fig. 2): DC generator inlet duct from the NACA inlet to the
# generator's cooling-air box, outlet frames for the DC/AC generator, starter and nacelle exhausts ----------
mbi = MB()
def inner(sta, ph, d): return S(sta, ph, -T_SKIN-d)
path = [(8.30, -135, 0.022), (8.38, -137, 0.026), (8.46, -141, 0.024), (8.53, -145, 0.018), (8.565, -146, 0.010)]
segs = [inner(*p) for p in path]
for a, b in zip(segs[:-1], segs[1:]):                                     # rectangular duct (box segments)
    c = 0.5*(a+b); d = (b-a); L = d.length; d.normalize()
    tc, ta, nn = surf_frame(STA_A+0.0+(c.y-STA_A), -140)
    nrm = (nn-d*nn.dot(d)).normalized(); side = d.cross(nrm).normalized()
    v, f = rbox(c, (L/2+0.008, 0.042, 0.016), axes=(d, side, nrm), r=0.006); mbi.add(v, f, 'M_Primer')
tcn, tan_, nnn = surf_frame(8.21, -135)                                   # NACA backside (triangular ramp box)
v, f = rbox(inner(8.21, -135, 0.012), (0.030, 0.09, 0.010), axes=(tcn, tan_, nnn), r=0.005); mbi.add(v, f, 'M_Primer')
tcs, tas, nns = surf_frame(8.576, -146)                                   # seal frame on the generator box
P = inner(8.576, -146, 0.004)
for (a, b, hx, hy) in ((0, 0.030, 0.052, 0.005), (0, -0.030, 0.052, 0.005), (0.048, 0, 0.005, 0.034), (-0.048, 0, 0.005, 0.034)):
    v, f = rbox(P+tcs*a+tas*b, (hx, hy, 0.004), axes=(tcs, tas, nns), r=0.002); mbi.add(v, f, 'M_Rubber')
for (sta, ph, ax, ci) in ((8.32, -166, 0.070, 0.050), (7.97, -158, 0.055, 0.040), (7.82, -170, 0.060, 0.060), (9.22, -174, 0.060, 0.045)):
    tc, ta, nn = surf_frame(sta, ph); P = inner(sta, ph, 0.006)          # outlet frames with seals
    for (a, b, hx, hy) in ((0, ax/2, ci/2+0.006, 0.005), (0, -ax/2, ci/2+0.006, 0.005), (ci/2, 0, 0.005, ax/2), (-ci/2, 0, 0.005, ax/2)):
        v, f = rbox(P+tc*a+ta*b, (hx, hy, 0.006), axes=(tc, ta, nn), r=0.002); mbi.add(v, f, 'M_Primer')
    v, f = rbox(P-nn*0.006, (ci/2+0.004, ax/2+0.004, 0.0015), axes=(tc, ta, nn), r=0.002); mbi.add(v, f, 'M_BlueSeal')
oi = mbi.build("NAC_DoorRInner_L", CL, sharp=40)
dR = bpy.data.objects["NAC_CowlDoorR_L"]
oi.parent = dR; oi.matrix_parent_inverse = dR.matrix_world.inverted()
made.append(oi.name)
