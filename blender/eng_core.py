# DO328JET - PW306B engine core, fan, exhaust, accessories (exec'd by build_engine.py; uses its globals)
# Engine-local frame: x aft of flange A (STA 7.70), phi from top toward +X (engine LH side), r radial.
import math
from mathutils import Vector

def ew(x, phi_deg, r):
    return Vector(eng_world(x, math.radians(phi_deg), r))
def frame_at(phi_deg):
    """(tangential, axial, radial) unit vectors at angle phi"""
    p = math.radians(phi_deg)
    return (Vector((math.cos(p), 0, -math.sin(p))), Vector((0, 1, 0)), Vector((math.sin(p), 0, math.cos(p))))
def box_at(mb, x, phi, r, hx_t, hy_a, hz_r, mname, rad=0.006):
    v, f = rbox(ew(x, phi, r), (hx_t, hy_a, hz_r), axes=frame_at(phi), r=rad); mb.add(v, f, mname)
def cyl_ax(mb, x0, x1, phi, r, rad, mname, n=20, r1=None):
    v, f = cylinder(ew(x0, phi, r), ew(x1, phi, r), rad, n=n, r1=r1); mb.add(v, f, mname)
def cyl_pts(mb, p0, p1, rad, mname, n=16, r1=None):
    v, f = cylinder(p0, p1, rad, n=n, r1=r1); mb.add(v, f, mname)
def pipe(mb, pts_cyl, rad, mname, n=14, seg=6):
    """pts_cyl: list of (x, phi_deg, r)"""
    v, f = tube([ew(*p) for p in pts_cyl], rad, n=n, seg=seg); mb.add(v, f, mname)
NE = 128
XF = 0.5*(FAN['x_le_tip']+FAN['x_te_root'])          # fan plane (rotation origin)

# =====================================================================================================
# FAN ROTOR (rotating object): spinner, hub, 22 wide-chord blades. Rotation clockwise seen from the rear.
# =====================================================================================================
mbf = MB()
x_le_r, x_te_r = FAN['x_le_root'], FAN['x_te_root']
r_hub_le, r_hub_te = FAN['r_root_le'], FAN['r_root_te']
def hub_r(x):
    if x <= x_le_r: return None
    t = min((x-x_le_r)/(x_te_r-x_le_r), 1.0); return r_hub_le+(r_hub_te-r_hub_le)*t
prof = []
a_sp = x_le_r-X_SPIN_TIP
for k in range(0, 25):                       # spinner: quarter ellipse, tip -> hub at the blade LE root
    t = k/24.0; ang = 0.5*math.pi*t
    prof.append((x_le_r-a_sp*math.cos(ang), r_hub_le*math.sin(ang)))
prof[0] = (X_SPIN_TIP, 0.003)
for k in range(1, 9):
    x = x_le_r+(x_te_r-x_le_r)*k/8; prof.append((x, hub_r(x)))
prof.append((x_te_r+0.012, r_hub_te)); prof.append((x_te_r+0.012, 0.02))
v, f = revolve(prof, n=NE, cap0=True, cap1=True)
ms = ['M_Spinner' if (i // NE) < 24 else 'M_Ti' for i in range(len(f))]
ms[-2*NE:-NE] = ['M_Spinner']*NE
mbf.add(v, f, ms)
v, f = rbox(ew(X_SPIN_TIP+0.004, 0, 0), (0.010, 0.006, 0.010), r=0.005); mbf.add(v, f, 'M_Dark')   # tip balance bolt
# blades
def blade_section(s, nu=18):
    """returns list of (axial, tangential, radius) for upper then lower surface (closed loop)"""
    r = 0.150+(FAN['r_tip']-0.150)*s
    if s == 0: r = 0.134
    beta = math.radians(FAN['stagger_root']+(FAN['stagger_tip']-FAN['stagger_root'])*(s**0.85))
    x_le = x_le_r+(FAN['x_le_tip']-x_le_r)*s; x_te = x_te_r+(FAN['x_te_tip']-x_te_r)*s
    a = x_te-x_le; c = a/math.cos(beta)
    t = FAN['t_root']+(FAN['t_tip']-FAN['t_root'])*s; m = FAN['camber_root']+(FAN['camber_tip']-FAN['camber_root'])*s
    us = [0.5*(1-math.cos(math.pi*i/nu)) for i in range(nu+1)]
    loop = []
    for side in (1, -1):
        seq = us if side == 1 else list(reversed(us))[1:-1]
        for u in seq:
            yt = 5*t*(0.2969*math.sqrt(u)-0.1260*u-0.3516*u*u+0.2843*u**3-0.1036*u**4)
            yc = 4*m*u*(1-u)
            v_ = yc+side*yt
            cu = (u-0.5)*c; cv = v_*c
            ax = 0.5*(x_le+x_te)+cu*math.cos(beta)+cv*math.sin(beta)
            tg = -cu*math.sin(beta)+cv*math.cos(beta)
            loop.append((ax, tg, r))
    return loop
NS = 14
secs = [blade_section(j/(NS-1)) for j in range(NS)]
L = len(secs[0])
for kb in range(FAN['n']):
    psi = 2*math.pi*kb/FAN['n']
    verts = []
    for sec_ in secs:
        for (ax, tg, r) in sec_:
            ang = psi-tg/r; verts.append(eng_world(ax, ang, r))
    faces = []
    for j in range(NS-1):
        for k in range(L):
            k2 = (k+1) % L; faces.append((j*L+k, j*L+k2, (j+1)*L+k2, (j+1)*L+k))
    faces.append(tuple(range((NS-1)*L, NS*L)))           # tip cap
    faces.append(tuple(reversed(range(L))))              # root cap (inside the hub)
    mbf.add(verts, faces, 'M_FanBlade')
ofan = mbf.build("ENG_Fan_L", CL, origin=eng_world(XF, 0, 0), sharp=50)
ofan["open_motion"] = ("N1 fan rotor (22 blades). Rotates about the engine axis (local Y, parallel to world Y): "
                       "clockwise seen from the rear, i.e. negative about local +Y.")
made.append(ofan.name)

# =====================================================================================================
# STATIC FAN MODULE: fan-case liner + rub strip, 48 OGVs, splitter, core inlet, bypass walls (dark aft)
# =====================================================================================================
mbs = MB()
liner = [(0.0, R_FAN), (FAN['x_le_tip']-0.05, R_FAN), (FAN['x_le_tip']-0.04, R_FAN+0.002), (FAN['x_te_tip']+0.01, R_FAN+0.002),
         (FAN['x_te_tip']+0.02, R_FAN), (OGV['x_te']+0.03, R_FAN), (X_B, R_FAN+0.004), (0.62, R_FAN+0.01)]
outer_tmp = [(x, r+0.012) for (x, r) in liner]
v, f = closed_revolve(outer_tmp, liner, n=NE)
ms = []
nseg = len(liner)*2
for i in range(len(f)):
    seg = i // NE
    ms.append('M_Abradable' if 1 <= seg <= 3 else 'M_DuctLiner')     # cream abradable rub strip (fan photo)
mbs.add(v, f, ms)
# splitter + bypass inner wall (core cowl) and core inlet hub wall
spl_o = [(X_SPLIT, R_SPLIT), (X_SPLIT+0.02, R_SPLIT+0.006), (OGV['x_le'], OGV['r_in']), (OGV['x_te']+0.04, OGV['r_in']+0.01),
         (0.62, 0.300)]
spl_i = [(X_SPLIT, R_SPLIT), (X_SPLIT+0.02, R_SPLIT-0.008), (0.33, 0.215), (0.45, 0.205), (0.62, 0.200)]
v, f = closed_revolve(spl_o, spl_i, n=NE); mbs.add(v, f, 'M_Alu')
core_hub = [(x_te_r+0.014, r_hub_te-0.003), (0.27, 0.172), (0.36, 0.160), (0.50, 0.150), (0.62, 0.15)]
v, f = revolve(core_hub, n=NE, cap1=True); mbs.add(v, f, 'M_Inside')
# OGVs (de-swirl vanes): cambered plates, 48
def ogv_section(s, nu=10):
    r = OGV['r_in']-0.004+(OGV['r_out']+0.004-OGV['r_in']+0.004)*s
    x0, x1 = OGV['x_le'], OGV['x_te']; c_ax = x1-x0
    beta_in, beta_out = math.radians(-32), math.radians(4)        # inflow swirl removed
    loop = []
    us = [0.5*(1-math.cos(math.pi*i/nu)) for i in range(nu+1)]
    pts = []
    tg = 0.0; ax = x0; prev = None
    line = []
    for u in us:
        b = beta_in+(beta_out-beta_in)*u
        line.append((x0+c_ax*u, 0.0, b))
    # integrate the camber line
    tgs = [0.0]
    for i in range(1, len(line)):
        dx = line[i][0]-line[i-1][0]; b = 0.5*(line[i][2]+line[i-1][2]); tgs.append(tgs[-1]+dx*math.tan(b))
    off = tgs[-1]*0.5
    for side in (1, -1):
        idxs = range(len(us)) if side == 1 else list(reversed(range(len(us))))[1:-1]
        for i in idxs:
            u = us[i]; th = 0.004*math.sin(math.pi*min(max(u, 0.02), 0.98))**0.7
            loop.append((line[i][0], tgs[i]-off+side*th, r))
    return loop
osec = [ogv_section(j/5) for j in range(6)]; Lo = len(osec[0])
for kb in range(OGV['n']):
    psi = 2*math.pi*(kb+0.5)/OGV['n']; verts = []
    for sec_ in osec:
        for (ax, tg, r) in sec_: verts.append(eng_world(ax, psi-tg/r, r))
    faces = [(j*Lo+k, j*Lo+(k+1) % Lo, (j+1)*Lo+(k+1) % Lo, (j+1)*Lo+k) for j in range(len(osec)-1) for k in range(Lo)]
    faces.append(tuple(range((len(osec)-1)*Lo, len(osec)*Lo))); faces.append(tuple(reversed(range(Lo))))
    mbs.add(verts, faces, 'M_Alu')
# dark annulus far aft in the bypass + core (end of visible duct)
v, f = closed_revolve([(0.60, 0.395), (0.62, 0.395)], [(0.60, 0.30), (0.62, 0.30)], n=NE); mbs.add(v, f, 'M_Inside')
# T2 (fan-inlet temperature) probes: two short probes through the duct wall just ahead of the fan rub strip,
# upper engine-LH side (n1 fan photo: ~1-2 o'clock seen from the front)
for ph in (35.0, 46.0):
    tc, ta, nn = frame_at(ph)
    P0 = ew(0.012, ph, R_FAN+0.002)
    v, f = cylinder(P0, P0-nn*0.007, 0.015, n=16); mbs.add(v, f, 'M_HotMetal')            # mounting boss
    v, f = rbox(P0-nn*0.020, (0.007, 0.011, 0.014), axes=(tc, ta, nn), r=0.003); mbs.add(v, f, 'M_Dark')   # strut
    Q = P0-nn*0.030
    v, f = cylinder(Q-ta*0.010, Q+ta*0.008, 0.0075, n=14); mbs.add(v, f, 'M_Dark')         # sensing head
    v, f = cylinder(Q-ta*0.0105, Q-ta*0.006, 0.0045, n=12); mbs.add(v, f, 'M_Inside')     # open inlet
made.append(mbs.build("ENG_FanStatic_L", CL, sharp=40).name)

# =====================================================================================================
# CASINGS: fan case (stainless, ribbed), intermediate + gas-generator case (teal), outer bypass duct (orange), flanges
# =====================================================================================================
mbc = MB()
inner = [(0.0, R_FAN+0.012), (X_B, R_FAN+0.016), (0.62, R_FAN+0.022), (1.20, 0.42), (1.50, 0.40), (X_CASE_END, 0.362)]
outer = [(x, r) for (x, r) in CASE]
outer[0] = (0.0, CASE[0][1]); outer[-1] = (X_CASE_END, CASE[-1][1])
v, f = closed_revolve(outer, inner, n=NE)
ms = []
nout = len(outer)
for i in range(len(f)):
    seg = i // NE
    if seg < nout-1:
        xm = 0.5*(outer[seg][0]+outer[seg+1][0])
        ms.append('M_Stainless' if xm < X_B else ('M_CaseTeal' if xm < X_D else 'M_CaseOrange'))   # open-cowl photos: teal B..D, orange D..end
    else:
        ms.append('M_Inside')
mbc.add(v, f, ms)
for nm, (x, r, w) in FLANGES.items():               # bolted flanges (D: teal fire-seal ring, TMJ Powerplant photo)
    rin = lin(CASE, x)-0.006
    v, f = flange(x, rin, r+0.004, w, n=NE); mbc.add(v, f, 'M_CaseTeal' if nm == 'D' else 'M_Alu')
# rear flange of the outer bypass duct (exhaust nozzle attach) - seen from behind through the nozzle
v, f = flange(X_CASE_END-0.006, 0.360, CASE[-1][1]+0.008, 0.012, n=NE); mbc.add(v, f, 'M_HotMetal')
for k in range(9):                                  # fan-case containment ribs
    x = 0.035+k*0.036
    v, f = torus_ring(x, lin(CASE, x)+0.002, 0.0045, n=NE, m=6); mbc.add(v, f, 'M_Stainless')
# intermediate case bosses (struts / ports) around the case
for k in range(8):
    ph = 22.5+45*k
    box_at(mbc, 0.45, ph, 0.435, 0.030, 0.035, 0.012, 'M_CaseTeal', rad=0.008)
made.append(mbc.build("ENG_Cases_L", CL, sharp=40).name)

# =====================================================================================================
# EXHAUST: 12-lobe scalloped forced mixer + plug + turbine exit (hot section)
# =====================================================================================================
mbx = MB()
nl = MIXER['n']; x0m, xtm = MIXER['x0'], MIXER['x_te']
r0, rc, rt = MIXER['r0'], MIXER['r_crest'], MIXER['r_trough']
def lobe_shape(phi):
    c = math.cos(nl*phi); return math.copysign(abs(c)**0.55, c)     # flat crests/troughs, steep side walls
def mixer_r(u, phi):
    """u 0 (root) .. 1 (TE); radius of the mixer sheet"""
    g = u**1.4
    rmean = r0+((rc+rt)/2-r0)*g; amp = ((rc-rt)/2)*g
    return rmean+amp*lobe_shape(phi)
def mixer_xte(phi):
    s = abs(lobe_shape(phi))
    return MIXER['x_notch']+(xtm-MIXER['x_notch'])*(s**1.5)
NM = nl*24; NU = 22
rows_o = []; rows_i = []
for j in range(NM):
    ph = 2*math.pi*j/NM; xte = mixer_xte(ph)
    ro = []; ri = []
    for k in range(NU+1):
        u = k/NU; x = x0m+(xte-x0m)*u; r = mixer_r((x-x0m)/(xtm-x0m), ph)
        ro.append(eng_world(x, ph, r+0.002)); ri.append(eng_world(x, ph, r-0.002))
    rows_o.append(ro); rows_i.append(ri)
verts = [p for row in rows_o for p in row]+[p for row in rows_i for p in row]; off = NM*(NU+1); faces = []
for j in range(NM):
    j2 = (j+1) % NM
    for k in range(NU):
        a, b, c_, d = j*(NU+1)+k, j*(NU+1)+k+1, j2*(NU+1)+k+1, j2*(NU+1)+k
        faces.append((a, b, c_, d)); faces.append((off+d, off+c_, off+b, off+a))
    faces.append((j*(NU+1)+NU, off+j*(NU+1)+NU, off+j2*(NU+1)+NU, j2*(NU+1)+NU))      # trailing edge
    faces.append((off+j*(NU+1), j*(NU+1), j2*(NU+1), off+j2*(NU+1)))                 # root
mbx.add(verts, faces, 'M_HotMetal')
v, f = revolve(PLUG[:-1]+[(PLUG[-1][0]-0.002, 0.010)], n=NE, cap0=True, cap1=True); mbx.add(v, f, 'M_HotMetal')
v, f = closed_revolve([(x0m-0.06, r0+0.004), (x0m, r0+0.004)], [(x0m-0.06, 0.15), (x0m, 0.15)], n=NE); mbx.add(v, f, 'M_Inside')
made.append(mbx.build("ENG_Exhaust_L", CL, sharp=50).name)
