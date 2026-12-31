# DO328JET - PW306B external hardware under the cowls (exec'd after eng_core.py; same globals)
# Every item here is placed from the TMJ references, with nothing added that they don't show:
#   te-001  RH side, cowls open        te-002  LH side, cowls open       te-003  underside (RH/bottom)
#   pp-007  front-mount yoke (front view, engine removed)    pp-008  yoke end lug + isolator
#   pp-009  aft mount (chevron isolator + 2 links)           pp-015  DC generator / AGB close-up (RH bottom)
#   pp-000/001  door interiors (outlets the engine-side ports mate with)
# Engine-local coordinates: x aft of flange A, phi in degrees (+ = engine LH side, - = RH side), r radial.
# Routing is clearance-checked against the case (CASE) and the cowl skin / door frames (rmax) so nothing
# pierces the closed nacelle.
import math
from mathutils import Vector

def case_r(x):
    if x < 0.0: return CASE[0][1]
    if x > X_CASE_END: return 0.30
    return lin(CASE, x)
EDGE_DEG = math.degrees(TH_H)
def rmax(x, ph):
    """largest radius usable at (x, phi) without touching the cowl skin, frames, edge members"""
    sta = STA_A+x; r = r_oml(sta, math.radians(ph))-T_SKIN-0.004
    for xf in DOOR_FRAMES:
        if abs(sta-xf) < 0.020: r -= (0.018 if xf > 9.2 else 0.022)
    a = abs(((ph+180.0) % 360.0)-180.0)
    if abs(a-EDGE_DEG-1.4) < 3.5 or a > 175.5: r -= 0.026
    return r
def rp(x, ph, rad, off=0.005):
    return min(case_r(x)+rad+off, rmax(x, ph)-rad)
def route(mb, pts, rad, mname, n=14, off=0.005, seg=6):
    """pts: (x, phi) -> radius from the clearance rule, or (x, phi, r) explicit. Long circumferential runs are
    subdivided (every <= 8 deg) so the swept tube follows the case instead of cutting a chord through it"""
    Q = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(int(math.ceil(abs(b[1]-a[1])/8.0)), int(math.ceil(abs(b[0]-a[0])/0.06)))
        for i in range(1, k):
            t = i/k; x = a[0]+(b[0]-a[0])*t; ph = a[1]+(b[1]-a[1])*t
            if len(a) == 3 and len(b) == 3: Q.append((x, ph, a[2]+(b[2]-a[2])*t))
            else: Q.append((x, ph))
        Q.append(b)
    P = [p if len(p) == 3 else (p[0], p[1], rp(p[0], p[1], rad, off)) for p in Q]
    pipe(mb, P, rad, mname, n=n, seg=max(2, seg//2) if len(P) > 8 else seg)
    return P
def _path(P, seg=6):
    pts = catmull([ew(*p) for p in P], seg); L = [0.0]
    for a, b in zip(pts[:-1], pts[1:]): L.append(L[-1]+(b-a).length)
    return pts, L
def at_t(P, t):
    pts, L = _path(P); s = t*L[-1]
    for i in range(len(pts)-1):
        if L[i+1] >= s:
            u = (s-L[i])/max(L[i+1]-L[i], 1e-9); c = pts[i].lerp(pts[i+1], u)
            return c, (pts[i+1]-pts[i]).normalized()
    return pts[-1], (pts[-1]-pts[-2]).normalized()
def bands(mb, P, rad, ts, mname='M_Alu', w=0.012, k=1.22):
    """couplings / P-clamps / cable ties at fractions ts along a routed pipe"""
    for t in ts:
        c, d = at_t(P, t); cyl_pts(mb, c-d*(w/2), c+d*(w/2), rad*k+0.0015, mname, n=14)

# =====================================================================================================
# ACCESSORY GEARBOX + ACCESSORIES  (te-001/te-003/pp-015)
# =====================================================================================================
mba = MB()
# AGB: curved silver casting under the fan case, tower shaft at x ~0.43 (pp-015: ribbed casting, pads)
for k in range(9):
    ph = 152+56*k/8
    box_at(mba, 0.30, ph, 0.478, 0.034, 0.14, 0.052, 'M_Casting', rad=0.020)
for k in range(5):                                                               # casting ribs
    box_at(mba, 0.20+0.05*k, 180, 0.534, 0.10, 0.004, 0.006, 'M_Casting', rad=0.003)
cyl_pts(mba, ew(0.43, 180, 0.42), ew(0.40, 180, 0.50), 0.035, 'M_Casting')       # tower-shaft housing
for x in (0.165, 0.435):                                                         # AGB end covers
    box_at(mba, x, 180, 0.478, 0.16, 0.012, 0.056, 'M_Casting', rad=0.010)
# air turbine starter (RH bottom front; its exhaust mates with the RH door ATS outlet, pp-001)
APH, AR = -178, 0.530
cyl_ax(mba, 0.035, 0.155, APH, AR, 0.066, 'M_Alu', n=28)
cyl_ax(mba, 0.005, 0.035, APH, AR, 0.054, 'M_Alu', n=28, r1=0.066)
cyl_ax(mba, 0.155, 0.175, APH, AR, 0.058, 'M_Alu', n=28)
B = ew(0.12, -170, 0.598); A = ew(0.12, APH, AR); dv = (B-A).normalized()       # exhaust port -> RH door outlet
cyl_pts(mba, A+dv*0.060, B-dv*0.010, 0.022, 'M_Alu', n=20)
cyl_pts(mba, B-dv*0.010, B, 0.028, 'M_BlueSeal', n=20)
# DC generator (pp-015: long silver can on the AGB aft face, rectangular mount frame, red-rimmed cooling inlet
# box at its aft end facing the RH door duct, caution label)
GPH, GR, GRAD = -158, 0.515, 0.068
cyl_ax(mba, 0.455, 0.475, GPH, GR, GRAD+0.010, 'M_Alu', n=32)                    # mount flange
cyl_ax(mba, 0.475, 0.840, GPH, GR, GRAD, 'M_Stainless', n=32)
for x0 in (0.58, 0.70):
    cyl_ax(mba, x0, x0+0.006, GPH, GR, GRAD+0.003, 'M_Alu', n=32)
cyl_ax(mba, 0.840, 0.852, GPH, GR, GRAD-0.010, 'M_Alu', n=32)
tc, ta, nn = frame_at(GPH); C = ew(0.505, GPH, GR)                               # mount frame (rectangular loop)
for (a, b, hx, hz) in ((0, 0.079, 0.086, 0.007), (0, -0.079, 0.086, 0.007), (0.079, 0, 0.007, 0.086), (-0.079, 0, 0.007, 0.086)):
    P = C+tc*a+nn*b; v, f = rbox(P, (hx, 0.008, hz), axes=(tc, ta, nn), r=0.003); mba.add(v, f, 'M_Alu')
tcl, tal, nnl = frame_at(-146); P = ew(0.66, -146, 0.585)                        # caution label
v, f = rbox(P, (0.030, 0.040, 0.002), axes=(tcl, tal, nnl), r=0.001); mba.add(v, f, 'M_Label')
tci, tai, nni = frame_at(-146); P = ew(0.876, -146, 0.545)                       # cooling inlet box + red rim
v, f = rbox(P, (0.048, 0.030, 0.026), axes=(tci, tai, nni), r=0.004); mba.add(v, f, 'M_Alu')
Q = P+nni*0.027
for (a, b, hx, hy) in ((0, 0.027, 0.050, 0.005), (0, -0.027, 0.050, 0.005), (0.045, 0, 0.005, 0.032), (-0.045, 0, 0.005, 0.032)):
    v, f = rbox(Q+tci*a+tai*b, (hx, hy, 0.004), axes=(tci, tai, nni), r=0.002); mba.add(v, f, 'M_Rubber')
v, f = rbox(Q-nni*0.002, (0.040, 0.022, 0.002), axes=(tci, tai, nni), r=0.001); mba.add(v, f, 'M_Dark')
B = ew(0.62, -166, 0.608); A = ew(0.62, GPH, GR); dv = (B-A).normalized()     # cooling-air exhaust -> RH door
cyl_pts(mba, A+dv*0.060, B-dv*0.010, 0.022, 'M_Alu', n=20)
cyl_pts(mba, B-dv*0.010, B, 0.028, 'M_BlueSeal', n=20)
# alternator (AC generator, PMA) front RH with its red-rimmed inlet box (te-001)
cyl_ax(mba, 0.03, 0.20, -150, 0.495, 0.050, 'M_Alu', n=28)
cyl_ax(mba, 0.20, 0.215, -150, 0.495, 0.040, 'M_Alu', n=28)
cyl_ax(mba, 0.215, 0.245, -152, 0.520, 0.026, 'M_Alu', n=20)
tcq, taq, nnq = frame_at(-154); P = ew(0.265, -154, 0.548)
v, f = rbox(P, (0.034, 0.024, 0.020), axes=(tcq, taq, nnq), r=0.003); mba.add(v, f, 'M_Alu')
Q = P+nnq*0.021
for (a, b, hx, hy) in ((0, 0.021, 0.036, 0.004), (0, -0.021, 0.036, 0.004), (0.032, 0, 0.004, 0.025), (-0.032, 0, 0.004, 0.025)):
    v, f = rbox(Q+tcq*a+taq*b, (hx, hy, 0.004), axes=(tcq, taq, nnq), r=0.002); mba.add(v, f, 'M_Rubber')
# ignition exciters (te-001: two blue Unison boxes, one above the other, on the RH teal case) + leads
for ph in (-102, -121):
    box_at(mba, 0.665, ph, 0.458, 0.046, 0.080, 0.024, 'M_Exciter', rad=0.006)
    box_at(mba, 0.640, ph, 0.483, 0.030, 0.040, 0.0015, 'M_Label', rad=0.001)    # label plate
    box_at(mba, 0.700, ph, 0.483, 0.022, 0.012, 0.0016, 'M_ConnRed', rad=0.001)
    cyl_pts(mba, ew(0.745, ph, 0.458), ew(0.765, ph, 0.458), 0.012, 'M_Alu', n=12)
# EEC (te-002: large grey box low on the LH fan case, connectors on top, caution label)
box_at(mba, 0.165, 131, 0.458, 0.150, 0.135, 0.040, 'M_Alu', rad=0.010)
box_at(mba, 0.165, 131, 0.499, 0.030, 0.035, 0.0015, 'M_Label', rad=0.001)
for (xx, dph) in ((0.07, -8), (0.07, 8), (0.25, 0)):
    cyl_pts(mba, ew(xx, 131+dph, 0.497), ew(xx, 131+dph, 0.522), 0.017, 'M_Dark', n=14)
for (xx, dph) in ((0.04, -15), (0.04, 15), (0.29, -15), (0.29, 15)):                # isolator mounts
    cyl_pts(mba, ew(xx, 131+dph, 0.413), ew(xx, 131+dph, 0.420), 0.012, 'M_Rubber', n=12)
# HMU / fuel pump / fuel filter cluster (te-002 lower, te-003 LH-bottom)
box_at(mba, 0.56, 150, 0.522, 0.062, 0.140, 0.048, 'M_Alu', rad=0.012)
box_at(mba, 0.52, 150, 0.573, 0.025, 0.040, 0.0015, 'M_Label', rad=0.001)
cyl_ax(mba, 0.440, 0.500, 168, 0.528, 0.042, 'M_Alu', n=24)                      # fuel pump on the AGB
cyl_pts(mba, ew(0.36, 142, 0.47), ew(0.36, 142, 0.565), 0.032, 'M_Stainless', n=20)   # fuel filter bowl
cyl_pts(mba, ew(0.36, 142, 0.565), ew(0.36, 142, 0.575), 0.024, 'M_Alu', n=20)
# N2 speed sensor + chip detector + oil filter bosses (AGB)
for (x, ph, r) in ((0.30, -164, 0.53), (0.12, 170, 0.53), (0.36, -172, 0.535)):
    cyl_pts(mba, ew(x, ph, r), ew(x, ph, r+0.035), 0.014, 'M_Alu')
# oil tank (LH upper, under the oil access door) + filler neck with the yellow cap (pp-008)
def tank_surf(x, ph, r): return eng_world(x, math.radians(ph), r)
us = [0.46+0.16*k/8 for k in range(9)]; vs = [36+38*k/12 for k in range(13)]
v, f = shell_patch(lambda x, ph: tank_surf(x, ph, case_r(x)+0.050), lambda x, ph: tank_surf(x, ph, case_r(x)+0.004), us, vs)
mba.add(v, f, 'M_Casting')
cyl_pts(mba, ew(0.52, 52, case_r(0.52)+0.045), ew(0.52, 52, case_r(0.52)+0.082), 0.020, 'M_Alu')
cyl_pts(mba, ew(0.52, 52, case_r(0.52)+0.082), ew(0.52, 52, case_r(0.52)+0.096), 0.026, 'M_Yellow')
cyl_pts(mba, ew(0.56, 66, case_r(0.56)+0.045), ew(0.56, 66, case_r(0.56)+0.060), 0.016, 'M_Alu')   # sight gauge
# RH outer-bypass-duct access panel with handle (te-001)
us = [1.05+0.28*k/8 for k in range(9)]; vs = [-116+41*k/10 for k in range(11)]
v, f = shell_patch(lambda x, ph: eng_world(x, math.radians(ph), case_r(x)+0.005),
                   lambda x, ph: eng_world(x, math.radians(ph), case_r(x)-0.002), us, vs)
mba.add(v, f, 'M_CaseOrange')
box_at(mba, 1.19, -95, case_r(1.19)+0.016, 0.006, 0.050, 0.004, 'M_Alu', rad=0.002)
for xx in (1.15, 1.23):
    box_at(mba, xx, -95, case_r(xx)+0.010, 0.005, 0.005, 0.006, 'M_Alu', rad=0.002)
made.append(mba.build("ENG_Accessories_L", CL, sharp=40).name)

# =====================================================================================================
# DUCTS & PIPES (te-001 RH, te-002 LH, te-003 bottom)
# =====================================================================================================
mbd = MB()
# RH: polished rigid air duct - aft bottom junction, forward along the lower RH side of the outer bypass duct,
# up its front, forward over the teal case (under the front-mount yoke), down at the fan case to the starter
D1 = route(mbd, [(1.46, -132), (1.30, -125), (1.12, -121), (1.01, -116), (0.975, -98), (0.965, -78), (0.955, -62),
                 (0.86, -55), (0.66, -54), (0.46, -54, 0.455), (0.40, -54, 0.452), (0.34, -54, 0.462), (0.31, -54, 0.470),
                 (0.20, -55, 0.468), (0.08, -58, 0.468), (0.05, -64, 0.470), (0.030, -82), (0.020, -104), (0.018, -126),
                 (0.016, -146, 0.530), (0.05, -160, 0.560), (0.09, -168, 0.560)], 0.024, 'M_Stainless')
bands(mbd, D1, 0.024, (0.03, 0.30, 0.52, 0.80, 0.97), 'M_Alu')
# RH bottom: insulated bleed duct with the red silicone coupling, into the aft precooler box (te-001/te-003)
D2 = route(mbd, [(0.95, -146), (1.02, -154), (1.10, -158), (1.30, -163), (1.46, -163), (1.56, -160)], 0.024, 'M_Insulation')
bands(mbd, D2, 0.024, (0.06, 0.45), 'M_Dark', w=0.022)
c, d = at_t(D2, 0.86); cyl_pts(mbd, c-d*0.02, c+d*0.02, 0.031, 'M_Rubber', n=18)
cyl_pts(mbd, ew(*D1[0]), ew(1.46, -163, rp(1.46, -163, 0.02)), 0.020, 'M_Stainless', n=14)   # tee into D2
box_at(mbd, 1.625, -150, case_r(1.625)+0.030, 0.090, 0.050, 0.022, 'M_Stainless', rad=0.012)   # aft precooler
# RH aft: insulated flexible duct rising from the precooler along the aft end of the bypass duct
D2b = route(mbd, [(1.62, -136), (1.62, -118), (1.615, -100), (1.61, -84)], 0.016, 'M_Insulation', off=0.004)
bands(mbd, D2b, 0.016, (0.15, 0.85), 'M_Dark', w=0.020)
# RH: braided flex bleed duct climbing diagonally across the teal case, black couplings (te-001)
D7 = route(mbd, [(0.95, -146), (0.90, -132), (0.84, -108), (0.78, -86), (0.75, -74)], 0.026, 'M_Braid', off=0.018)
bands(mbd, D7, 0.026, (0.04, 0.42, 0.96), 'M_Dark', w=0.030)
cyl_pts(mbd, ew(0.75, -72, case_r(0.75)), ew(0.75, -72, case_r(0.75)+0.035), 0.036, 'M_Alu', n=20)   # bleed port flange
# LH: big insulated bleed duct from the upper teal case (valve) aft and down, then aft along the lower LH side
# of the outer bypass duct with a black valve body (te-002)
cyl_ax(mbd, 0.635, 0.705, 58, rp(0.67, 58, 0.040), 0.040, 'M_Alu', n=24)        # shut-off valve body
box_at(mbd, 0.67, 58, rp(0.67, 58, 0.040)+0.044, 0.020, 0.024, 0.012, 'M_Dark', rad=0.004)   # valve actuator
D3 = route(mbd, [(0.70, 58), (0.82, 60), (0.94, 70), (1.00, 88), (1.03, 106), (1.08, 120), (1.22, 124),
                 (1.40, 124), (1.56, 122), (1.62, 116)], 0.024, 'M_Insulation')
bands(mbd, D3, 0.024, (0.12, 0.30, 0.52, 0.97), 'M_Dark', w=0.026)
c, d = at_t(D3, 0.80); cyl_pts(mbd, c-d*0.035, c+d*0.035, 0.032, 'M_Dark', n=18)   # valve body
# LH lower: wing de-ice duct with valve + precooler (cone body) exhausting through the LH door (te-002/te-003)
D4 = route(mbd, [(0.99, 140), (1.08, 142), (1.16, 142)], 0.022, 'M_Insulation')
bands(mbd, D4, 0.022, (0.10, 0.6), 'M_Dark', w=0.022)
RPC = min(rp(x_, 142, 0.032) for x_ in (1.16, 1.28, 1.36))
cyl_ax(mbd, 1.16, 1.21, 142, RPC, 0.020, 'M_Stainless', n=24, r1=0.032)            # precooler (cone body)
cyl_ax(mbd, 1.21, 1.36, 142, RPC, 0.032, 'M_Stainless', n=24)
cyl_ax(mbd, 1.36, 1.42, 142, RPC, 0.032, 'M_Stainless', n=24, r1=0.018)
A = ew(1.40, 147.5, RPC); B = ew(1.40, 148, rmax(1.40, 148)-0.004)
cyl_pts(mbd, A, B, 0.022, 'M_Stainless', n=18)                                     # to the LH door exit
# LH forward: inlet anti-ice supply down to the anti-ice valve at the inlet bulkhead (te-002 front)
D6 = route(mbd, [(0.17, 2, 0.60), (0.17, 8, 0.53), (0.15, 24), (0.12, 50), (0.07, 80, 0.472), (0.03, 96, 0.468),
                 (-0.015, 98, 0.452)], 0.018, 'M_Insulation')
bands(mbd, D6, 0.018, (0.2, 0.6), 'M_Dark', w=0.02)
cyl_ax(mbd, 0.085, 0.125, 72, rp(0.105, 72, 0.028), 0.028, 'M_Alu', n=20)       # anti-ice valve
# top stainless lines along both sides of the bypass duct with P-clamps (te-001 / te-002)
for s_ in (1, -1):
    T1 = route(mbd, [(0.45, 33*s_), (0.55, 32*s_), (0.80, 31*s_), (1.10, 32*s_), (1.40, 34*s_), (1.58, 37*s_)], 0.0065, 'M_Stainless', n=8, off=0.003)
    bands(mbd, T1, 0.0065, (0.1, 0.25, 0.4, 0.55, 0.7, 0.85), 'M_Alu', w=0.008, k=1.35)
# vertical thin lines on the aft bypass duct (te-001 RH, te-002 LH)
T2 = route(mbd, [(1.52, -40), (1.53, -60), (1.54, -78)], 0.005, 'M_Stainless', n=8)
T3 = route(mbd, [(1.55, 40), (1.56, 60), (1.57, 82)], 0.005, 'M_Stainless', n=8)
# LH misc lines on the teal case (oil pressure / scavenge / P3 sense)
for k, ph in enumerate((98, 108, 118)):
    Tk = route(mbd, [(0.38, 148-4*k), (0.48, ph), (0.70, ph), (0.92, ph+4)], 0.006, 'M_Stainless', n=8, off=0.004+0.010*k)
    bands(mbd, Tk, 0.006, (0.3, 0.7), 'M_Alu', w=0.008, k=1.6)
# further small lines where the photos show tube clusters: LH teal case (te-002), RH teal case (te-001)
for (pts, rad, off) in ((((0.42, 70), (0.60, 74), (0.85, 80)), 0.006, 0.004),
                        (((0.50, 88), (0.62, 100), (0.76, 132), (0.90, 146)), 0.0055, 0.004),
                        (((0.52, 92), (0.66, 104), (0.80, 136), (0.92, 150)), 0.0055, 0.012),
                        (((0.70, 146), (0.80, 142), (0.93, 136)), 0.007, 0.004),
                        (((0.40, -80), (0.70, -84), (0.92, -88)), 0.005, 0.004),
                        (((0.45, -136), (0.62, -130), (0.88, -126)), 0.006, 0.004),
                        (((0.47, -88), (0.56, -92), (0.60, -100)), 0.005, 0.010)):
    Tq = route(mbd, list(pts), rad, 'M_Stainless', n=8, off=off)
    bands(mbd, Tq, rad, (0.35, 0.75), 'M_Alu', w=0.007, k=1.5)
cyl_pts(mbd, ew(0.93, 136, case_r(0.93)), ew(0.93, 136, case_r(0.93)+0.022), 0.012, 'M_Alu', n=12)   # fuel inlet boss
made.append(mbd.build("ENG_Ducts_L", CL, sharp=40).name)

# =====================================================================================================
# HARNESSES (black bundles with white ties) + ignition leads
# =====================================================================================================
mbh = MB()
for x, rr in ((0.05, 0.432), (0.31, 0.432)):
    v, f = torus_ring(x, rr, 0.012, n=96, m=10); mbh.add(v, f, 'M_Harness')
pipe(mbh, [(0.31, 0, 0.432), (0.34, 0, 0.46), (0.40, 2, 0.52), (0.42, 4, 0.62)], 0.016, 'M_Harness', n=10)
pipe(mbh, [(0.05, 8, 0.432), (0.12, 12, 0.47), (0.30, 14, 0.50), (0.45, 6, 0.56), (0.47, 3, 0.62)], 0.014, 'M_Harness', n=10)
H1 = route(mbh, [(0.31, -100), (0.40, -112), (0.52, -130), (0.62, -136), (0.68, -140), (0.72, -146)], 0.014, 'M_Harness', n=10, off=0.012)
bands(mbh, H1, 0.014, (0.15, 0.3, 0.45, 0.6, 0.75, 0.9), 'M_Label', w=0.010, k=1.15)
H2 = route(mbh, [(0.075, -112), (0.18, -116), (0.31, -112)], 0.012, 'M_Harness', n=10, off=0.012)
bands(mbh, H2, 0.012, (0.3, 0.7), 'M_Label', w=0.010, k=1.15)
pipe(mbh, [(0.31, 118, 0.432), (0.26, 120, 0.50)], 0.010, 'M_Harness', n=8)       # to the EEC
H3 = route(mbh, [(0.31, -104), (0.48, -104), (0.60, -102)], 0.010, 'M_Harness', n=8, off=0.010)  # to the exciters
for k in range(2):                                                                     # LH fwd black hoses (te-002)
    route(mbh, [(-0.01, 104+4*k, 0.455), (0.12, 104+4*k, 0.455), (0.26, 105+4*k, 0.452), (0.34, 118+4*k), (0.40, 132+4*k)], 0.009, 'M_Harness', n=8, off=0.003)
for ph in (-102, -121):                                                                # ignition leads -> igniters
    route(mbh, [(0.765, ph), (0.84, ph+2), (0.92, ph+3)], 0.006, 'M_Braid', n=8, off=0.004)
    cyl_pts(mbh, ew(0.92, ph+3, case_r(0.92)), ew(0.92, ph+3, case_r(0.92)+0.030), 0.012, 'M_Alu', n=12)
for x in (0.05, 0.31):                                                                 # p-clamps on the rings
    for k in range(10):
        ph = 18+36*k
        box_at(mbh, x, ph, 0.432, 0.010, 0.016, 0.016, 'M_Alu', rad=0.004)
made.append(mbh.build("ENG_Harness_L", CL, sharp=40).name)

# =====================================================================================================
# MOUNTS: front yoke (pp-007/008), aft mount (pp-009)
# =====================================================================================================
mbm = MB()
XY, HY = 0.40, 0.024                    # yoke plane and half thickness
R_IN, R_OUT, PH_END = 0.488, 0.532, 62.0
def yoke_pt(ph, r, dx=0.0): return eng_world(XY+dx, math.radians(ph), r)
n_y = 48
phs = [-PH_END+2*PH_END*k/n_y for k in range(n_y+1)]
for (r0, r1, hx) in ((R_IN, R_IN+0.010, HY), (R_OUT-0.010, R_OUT, HY), (R_IN, R_OUT, 0.006)):
    us = [-hx, hx]
    v, f = shell_patch(lambda dx, ph, r1=r1: yoke_pt(ph, r1, dx), lambda dx, ph, r0=r0: yoke_pt(ph, r0, dx), us, phs)
    mbm.add(v, f, 'M_Alu')
for k in range(9):                                                   # rib webs between the lightening pockets
    ph = -PH_END+8+(2*PH_END-16)*k/8
    tc, ta, nn = frame_at(ph); P = ew(XY, ph, 0.5*(R_IN+R_OUT))
    v, f = rbox(P, (0.005, HY, 0.5*(R_OUT-R_IN)), axes=(tc, ta, nn), r=0.002); mbm.add(v, f, 'M_Alu')
box_at(mbm, XY, 0, R_OUT+0.040, 0.060, HY+0.004, 0.040, 'M_Alu', rad=0.008)       # pylon attach block
for s_ in (1, -1):                                                   # end lugs + cylindrical isolators (pp-008)
    ph = s_*PH_END
    box_at(mbm, XY, ph, 0.478, 0.034, HY+0.006, 0.036, 'M_Alu', rad=0.010)
    cyl_ax(mbm, XY-0.040, XY+0.040, ph, 0.470, 0.026, 'M_Stainless', n=24)
    for dx in (-0.032, 0.032):
        cyl_ax(mbm, XY+dx-0.003, XY+dx+0.003, ph, 0.470, 0.029, 'M_Stainless', n=24)
    box_at(mbm, XY, ph, case_r(XY)+0.010, 0.030, 0.050, 0.010, 'M_CaseTeal', rad=0.004)   # case mount pad
# aft mount (pp-009): machined fitting with 2 lugs into the pylon, 2 chevron elastomer pads, 2 grey links
XA = 1.05; rA = case_r(XA)
box_at(mbm, XA, 0, rA+0.045, 0.040, 0.060, 0.036, 'M_Alu', rad=0.008)
for dx in (-0.035, 0.035):
    box_at(mbm, XA+dx, 0, rA+0.098, 0.022, 0.020, 0.024, 'M_Alu', rad=0.010)
    cyl_pts(mbm, ew(XA+dx, -3, rA+0.104), ew(XA+dx, 3, rA+0.104), 0.011, 'M_Stainless', n=14)
tc, ta, nn = frame_at(5)
for dz in (0.030, 0.052):                                            # chevron pads on the LH face
    for sgn in (1, -1):
        P = ew(XA+sgn*0.022, 5.2, rA+dz)
        ax = (tc, (ta+nn*(0.55*sgn)).normalized(), (nn-ta*(0.55*sgn)).normalized())
        v, f = rbox(P, (0.004, 0.026, 0.006), axes=ax, r=0.002); mbm.add(v, f, 'M_Dark')
for (x0, x1) in ((XA-0.040, XA-0.150), (XA+0.040, XA+0.150)):      # links to the case clevises
    v, f = tube([ew(x0, 7, rA+0.020), ew(x1, 7, case_r(x1)+0.012)], 0.010, n=10, smooth=False); mbm.add(v, f, 'M_LinkGrey')
    box_at(mbm, x1, 7, case_r(x1)+0.008, 0.012, 0.016, 0.008, 'M_CaseOrange', rad=0.003)
    cyl_pts(mbm, ew(x1, 3.5, case_r(x1)+0.012), ew(x1, 10.5, case_r(x1)+0.012), 0.008, 'M_Stainless', n=12)
made.append(mbm.build("ENG_Mounts_L", CL, sharp=40).name)
