# DO328JET  -  main landing gear: bay cut-out, gear bay structure, doors and the detailed MLG (LH built, RH mirrored).
# Run AFTER build_cuts.py (adds its own boolean "MLGBay" to FUS_Body and FUS_BellyFairing).
# Default pose = gear DOWN, static on the ground, doors open.  Every moving part is its own object with its origin
# on its pivot and an 'open_motion' custom property describing the motion (MSFS animation set-up later).
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\fairing_geom.py", encoding="utf-8").read())
exec(open(SCR+r"\mlg_geom.py", encoding="utf-8").read())

PALETTE.update({
    'M_GearPaint': (0.70, 0.73, 0.75, 1), 'M_Chrome': (0.90, 0.91, 0.93, 1), 'M_Tire': (0.035, 0.035, 0.04, 1),
    'M_Wheel': (0.60, 0.63, 0.64, 1), 'M_Bronze': (0.62, 0.47, 0.24, 1), 'M_Carbon': (0.09, 0.09, 0.10, 1),
    'M_BrakeSteel': (0.36, 0.37, 0.39, 1), 'M_BayPrimer': (0.80, 0.74, 0.58, 1), 'M_BayWhite': (0.86, 0.86, 0.84, 1),
    'M_Brush': (0.05, 0.05, 0.06, 1), 'M_HubCap': (0.08, 0.08, 0.09, 1), 'M_Blockout': (0.82, 0.83, 0.86, 1)})
C_GEAR = get_coll("EXT_Gear")
CL = coll("EXT_MLG_L", C_GEAR); CR = coll("EXT_MLG_R", C_GEAR)
clear_coll(CL); clear_coll(CR)
C_CUTTERS = bpy.data.collections["CUTTERS"]
C_CUTMLG = coll("CUT_MLGBay", C_CUTTERS); clear_coll(C_CUTMLG)
made = []
Vy = Vector((0, 1, 0)); Vx = Vector((1, 0, 0)); Vz = Vector((0, 0, 1))

# =====================================================================================================
# 0. GENERIC HELPERS
# =====================================================================================================
def axW(origin, axis, ref):
    """revolve mapping (a, phi, r) about an axis through origin; phi measured from ref towards axis x ref"""
    O = Vector(origin); A = Vector(axis).normalized(); R = (Vector(ref)-A*Vector(ref).dot(A)).normalized(); S = A.cross(R)
    return lambda a, ph, r: tuple(O+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
def sweep_rr(points, hw, hh, up, p=4.0, n=24, seg=5, caps=True, smooth=True):
    """sweep a rounded rectangle (superellipse, exponent p) along a path. hw/hh: half sizes (scalar or per point)"""
    pts = catmull(points, seg) if (smooth and len(points) > 2) else [Vector(q) for q in points]
    m = len(pts)
    def interp(vals):
        if not isinstance(vals, (list, tuple)): return [vals]*m
        out = []
        for i in range(m):
            t = i/(m-1)*(len(vals)-1); k = min(int(t), len(vals)-2); u = t-k; out.append(vals[k]*(1-u)+vals[k+1]*u)
        return out
    W_, H_ = interp(hw), interp(hh)
    v = []
    for i, P in enumerate(pts):
        T = (pts[min(i+1, m-1)]-pts[max(i-1, 0)]).normalized()
        u = Vector(up)
        if abs(T.dot(u.normalized())) > 0.98: u = Vector((0, 0, 1)) if abs(T.z) < 0.9 else Vector((0, 1, 0))
        B = T.cross(u).normalized(); N = B.cross(T).normalized()
        for k in range(n):
            t = 2*math.pi*k/n; c, s = math.cos(t), math.sin(t)
            x = W_[i]*math.copysign(abs(c)**(2/p), c); y = H_[i]*math.copysign(abs(s)**(2/p), s)
            v.append(tuple(P+B*x+N*y))
    f = []
    for i in range(m-1):
        for k in range(n):
            k2 = (k+1) % n; f.append((i*n+k, i*n+k2, (i+1)*n+k2, (i+1)*n+k))
    if caps:
        f.append(tuple(reversed(range(n)))); f.append(tuple(range((m-1)*n, m*n)))
    return v, f
def ccyl(mb, p0, p1, r, mname, n=20, r1=None):
    v, f = cylinder(Vector(p0), Vector(p1), r, n=n, r1=r1); mb.add(v, f, mname)
def cbox(mb, c, half, mname, axes=None, rad=0.004, seg=1):
    v, f = rbox(Vector(c), half, axes=axes, r=rad, seg=seg); mb.add(v, f, mname)
def sphere(mb, c, r, mname, n=16, m=8):
    C = Vector(c); v = []; f = []
    for i in range(m+1):
        th = math.pi*i/m
        for k in range(n):
            ph = 2*math.pi*k/n; v.append(tuple(C+Vector((r*math.sin(th)*math.cos(ph), r*math.sin(th)*math.sin(ph), r*math.cos(th)))))
    for i in range(m):
        for k in range(n):
            k2 = (k+1) % n; f.append((i*n+k, i*n+k2, (i+1)*n+k2, (i+1)*n+k))
    mb.add(v, f, mname)
def helix(mb, p0, p1, r_coil, r_wire, turns, mname, n_per=16):
    P0 = Vector(p0); P1 = Vector(p1); a, b, c = _frame_from(P1-P0); L = (P1-P0).length
    pts = []
    N = int(turns*n_per)
    for i in range(N+1):
        t = i/N; ph = 2*math.pi*turns*t
        pts.append(P0+a*(L*t)+r_coil*(math.cos(ph)*b+math.sin(ph)*c))
    v, f = tube(pts, r_wire, n=8, smooth=False); mb.add(v, f, mname)
def clevis(mb, c, pin_axis, ear_dir, gap, ear_t, ear_len, ear_h, mname, pin_r=0.012):
    """two ears either side of a pin (pin along pin_axis), ears extending along ear_dir"""
    A = Vector(pin_axis).normalized(); D = Vector(ear_dir).normalized(); H = A.cross(D).normalized(); C = Vector(c)
    for sg in (-1, 1):
        cbox(mb, C+A*(sg*(gap/2+ear_t/2))+D*(ear_len/2-ear_h*0.3), (ear_t/2, ear_len/2+ear_h*0.3, ear_h/2), mname, axes=(A, D, H), rad=min(ear_t, ear_h)*0.45)
    ccyl(mb, C-A*(gap/2+ear_t+0.006), C+A*(gap/2+ear_t+0.006), pin_r, 'M_Chrome', n=14)
def obj_frame(origin, xaxis=None, yaxis=None):
    """4x4 frame with origin; if given, local X/Y axes (orthonormalised)"""
    if xaxis is None and yaxis is None: return Matrix.Translation(Vector(origin))
    if yaxis is None: yaxis = Vector((0, 1, 0))
    X = Vector(xaxis).normalized() if xaxis is not None else Vector(yaxis).cross(Vector((0, 0, 1))).normalized()
    Y = (Vector(yaxis)-X*Vector(yaxis).dot(X)).normalized(); Z = X.cross(Y)
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(origin); return M
REG = []
def build(mb, name, frame=None, parent=None, motion=None, sharp=35, world=None, recalc=True):
    """mb verts in world coords of the CLOSED / reference pose; frame = object origin frame in that pose;
       world = optional posed matrix_world (doors default OPEN). Registered for the RH mirror (section 7)."""
    o = mb.build(name, CL, frame=frame, recalc=recalc, sharp=sharp)
    if world is not None:
        o.matrix_world = world
        if frame is not None: o["closed_matrix"] = [float(v) for row in frame for v in row]   # pose with the door closed
    if parent is not None:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    if motion: o["open_motion"] = motion
    made.append(o.name)
    REG.append(dict(mb=mb, name=name, frame=frame, world=world, parent=parent.name if parent is not None else None,
                    motion=motion, sharp=sharp, recalc=recalc))
    return o
def quad_in(mb, q, ref, mname, smooth=False):
    """add one quad / polygon oriented so its normal faces the point ref"""
    P = [Vector(p) for p in q]; n = (P[1]-P[0]).cross(P[2]-P[0])
    if len(P) > 3 and n.length < 1e-12: n = (P[2]-P[0]).cross(P[3]-P[0])
    c = sum(P, Vector())/len(P)
    if n.dot(Vector(ref)-c) < 0: P = list(reversed(P))
    mb.add([tuple(p) for p in P], [tuple(range(len(P)))], mname, smooth=smooth)

# =====================================================================================================
# 1. FAIRING SECTION PARAMETRISATION (LH half: s = arc length from the keel centre up to the top attachment)
# =====================================================================================================
class Sec:
    def __init__(self, y):
        self.P = belly_half(y); self.L = [0.0]
        for a, b in zip(self.P[:-1], self.P[1:]): self.L.append(self.L[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
    def at(self, s):
        L = self.L; P = self.P; s = min(max(s, 0.0), L[-1]); i = 0
        while i < len(L)-2 and L[i+1] < s: i += 1
        sl = max(L[i+1]-L[i], 1e-9); t = (s-L[i])/sl
        x = P[i][0]+t*(P[i+1][0]-P[i][0]); z = P[i][1]+t*(P[i+1][1]-P[i][1])
        # vertex-averaged tangent for smooth offsets
        def seg_t(j):
            j = min(max(j, 0), len(P)-2); dx = P[j+1][0]-P[j][0]; dz = P[j+1][1]-P[j][1]; l = math.hypot(dx, dz) or 1e-9
            return dx/l, dz/l
        ta, tb = seg_t(i-1 if t < 0.5 else i), seg_t(i if t < 0.5 else i+1)
        w = t+0.5 if t < 0.5 else t-0.5
        tx = ta[0]*(1-w)+tb[0]*w; tz = ta[1]*(1-w)+tb[1]*w; l = math.hypot(tx, tz) or 1e-9
        return (x, z), (tz/l, -tx/l)                      # outward normal
    def s_of(self, fn, target):
        """first s where fn(point) >= target (fn monotonic along the curve from the keel)"""
        P = self.P; L = self.L
        for i in range(len(P)-1):
            a, b = fn(P[i]), fn(P[i+1])
            if a <= target <= b and b > a:
                return L[i]+(target-a)/(b-a)*(L[i+1]-L[i])
        return L[-1]
    def s_x(self, x): return self.s_of(lambda p: p[0], x)
    def s_z(self, z): return self.s_of(lambda p: p[1], z)
_SC = {}
def sec(y):
    k = round(y, 5)
    if k not in _SC: _SC[k] = Sec(y)
    return _SC[k]
def skin(y, s, off=0.0):
    (x, z), (nx, nz) = sec(y).at(s); return Vector((x+nx*off, y, z+nz*off))
YM = 0.5*(BAY_Y0+BAY_Y1)
SM = sec(YM)
S_TOP, S_SPLIT, S_KEEL = SM.s_z(Z_TOP_EDGE), SM.s_z(Z_SPLIT), SM.s_x(KEEL_EDGE)
H_SPLIT = skin(YM, S_SPLIT)                   # common door hinge line (on the skin)

# =====================================================================================================
# 2. BAY CAVITY CUTTERS (live booleans on FUS_BellyFairing and FUS_Body)
# =====================================================================================================
R_CAV = 1.19                                    # bay inboard wall radius: inside the 20 mm fuselage skin (r 1.18-1.20)
def circ_x(z, r=R_CAV): return math.sqrt(max(r*r-(2.5-z)**2, 0.0))
def cavity_poly():
    out = []
    for k in range(41):
        s = S_KEEL+(S_TOP-S_KEEL)*k/40; (x, z), (nx, nz) = SM.at(s); out.append((x+nx*0.07, z+nz*0.07))
    (xt, zt), (nx, nz) = SM.at(S_TOP)
    top_in = (xt-nx*0.06, zt-nz*0.06+0.015)
    z_corner = top_in[1]
    poly = out+[top_in, (circ_x(z_corner), z_corner)]
    z_roof = 2.5-math.sqrt(1.18**2-0.739**2)
    for k in range(1, 9):
        z = z_corner+(z_roof-z_corner)*k/8; poly.append((circ_x(z), z))
    poly += [(KEEL_EDGE, z_roof)]
    return poly, z_roof
POLY, ROOF_Z = cavity_poly()
def prism(name, poly, y0, y1, mname='M_BayPrimer', mirror=False):
    n = len(poly); sx = -1 if mirror else 1
    v = [(sx*x, y0, z) for (x, z) in poly]+[(sx*x, y1, z) for (x, z) in poly]
    f = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    f.append(tuple(reversed(range(n)))); f.append(tuple(range(n, 2*n)))
    mb = MB().add(v, f, mname, smooth=False)
    o = mb.build(name, C_CUTMLG, sharp=0); return o
def vcyl(name, cx, cy, r, z0, z1, mirror=False, n=64):
    sx = -1 if mirror else 1
    v, f = cylinder(Vector((sx*cx, cy, z0)), Vector((sx*cx, cy, z1)), r, n=n)
    mb = MB().add(v, f, 'M_BayPrimer', smooth=False); return mb.build(name, C_CUTMLG, sharp=0)
cut_objs = []
for side, mir in (('L', False), ('R', True)):
    cut_objs.append(prism(f"CUT_MLGBay_{side}", POLY, BAY_Y0, BAY_Y1, mirror=mir))
    cut_objs.append(vcyl(f"CUT_MLGTyre_{side}", NOTCH_C.x, NOTCH_C.y, CYL_R, 0.90, ROOF_Z, mirror=mir))
for o in cut_objs:
    o.display_type = 'WIRE'; o.hide_render = True
C_CUTMLG.hide_render = True
def add_bay_boolean(obname, solver):
    ob = bpy.data.objects.get(obname)
    if ob is None: return
    for m in list(ob.modifiers):
        if m.name == "MLGBay": ob.modifiers.remove(m)
    b = ob.modifiers.new("MLGBay", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = solver
    b.operand_type = 'COLLECTION'; b.collection = C_CUTMLG
    if solver == 'EXACT':
        b.use_hole_tolerant = True; b.material_mode = 'TRANSFER'
    if "M_BayPrimer" not in [m.name for m in ob.data.materials if m]: ob.data.materials.append(mat('M_BayPrimer'))
add_bay_boolean("FUS_BellyFairing", 'EXACT')
add_bay_boolean("FUS_Body", 'MANIFOLD')   # input is manifold (Mirror+Solidify+MANIFOLD cuts): 0.3 s vs 10 s EXACT

# =====================================================================================================
# 3. DOORS - TMJ Fig. 13 (+ text 2.2.5, photos "landing gear", p010):
#    lower door (8) carried by the main door bracket (6) pivoting at PD inside the bay, driven by the door actuating
#    rod (5) from the leg; middle door (10) on piano hinges (9) to the lower door and (1) to the upper door; upper
#    door (2) on piano hinges (3) to the fuselage at the top edge of the opening.  Closed = the fairing skin.
#    Gear down: lower door horizontal-ish outboard ('fender', brush seal (7) round the tyre notch at its outer end),
#    middle door upright, upper door folded up over it (upper door stops (11), fuselage stops (4)).
# =====================================================================================================
T_DOOR = 0.018
def door_shell(mb, y_list, s_lo_fn, s_hi_fn, nv, m_out='M_Blockout', m_in='M_BayWhite'):
    us = y_list; vs = [k/nv for k in range(nv+1)]
    def P(y, v, off):
        s = s_lo_fn(y)+(s_hi_fn(y)-s_lo_fn(y))*v; return tuple(skin(y, s, off))
    v, f = shell_patch(lambda y, v_: P(y, v_, 0.0), lambda y, v_: P(y, v_, -T_DOOR), us, vs)
    nq = (len(us)-1)*(len(vs)-1)
    ms = [(m_out if i % 2 == 0 else m_in) if i < 2*nq else m_in for i in range(len(f))]
    mb.add(v, f, ms)
def door_rib(mb, y, s0, s1, depth=0.03, w=0.010, mname='M_BayWhite', n=12):
    v, f = shell_patch(lambda u, k: tuple(skin(y+u, s0+(s1-s0)*k/n, -T_DOOR+0.001)),
                       lambda u, k: tuple(skin(y+u, s0+(s1-s0)*k/n, -T_DOOR-depth)), [-w/2, w/2], list(range(n+1)))
    mb.add(v, f, mname)
def door_stringer(mb, y0, y1, s_fn, depth=0.022, w=0.012, mname='M_BayWhite', n=16):
    us = [y0+(y1-y0)*k/n for k in range(n+1)]
    v, f = shell_patch(lambda y, d: tuple(skin(y, s_fn(y)+d, -T_DOOR+0.001)), lambda y, d: tuple(skin(y, s_fn(y)+d, -T_DOOR-depth)),
                       us, [-w/2, w/2])
    mb.add(v, f, mname)
Y0d, Y1d = BAY_Y0+DOOR_GAP, BAY_Y1-DOOR_GAP
ys_door = [Y0d+(Y1d-Y0d)*k/40 for k in range(41)]
# ---- 2D kinematics in the section plane (x = BL, z = WL); rot_y(+deg) turns a direction angle by -deg
def ang(v): return math.degrees(math.atan2(v[1], v[0]))
def d2(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])
def rot2(p, c, deg):
    a = math.radians(deg); dx, dz = p[0]-c[0], p[1]-c[1]
    return (c[0]+dx*math.cos(a)+dz*math.sin(a), c[1]-dx*math.sin(a)+dz*math.cos(a))
def wrap(a): return (a+180.0) % 360.0-180.0
def P2(v): return (v.x, v.z)
def V3(p, y=None): return Vector((p[0], YM if y is None else y, p[1]))
L_OPEN = S_TOP-S_KEEL
S9 = S_KEEL+DOOR_F_LOWER*L_OPEN                  # lower / middle door split (piano hinge 9)
S1 = S_TOP-DOOR_F_UPPER*L_OPEN                   # middle / upper door split (piano hinge 1)
# hinge axes: 3 and 9 on the outer skin line (outer faces fold together), 1 on the inner face (inner faces fold)
H3 = P2(skin(YM, S_TOP, 0.003)); H9 = P2(skin(YM, S9, 0.003)); H1 = P2(skin(YM, S1, -T_DOOR-0.003))
K0 = P2(skin(YM, S_KEEL)); PD2 = (PD.x, PD.z)
TH_L = wrap(ang((K0[0]-H9[0], K0[1]-H9[1]))-DOOR_CHORD_DEG)      # lower door + bracket, rot_y about PD
H9o = rot2(H9, PD2, TH_L)
r_m, r_u = d2(H1, H9), d2(H1, H3)
dd = d2(H9o, H3); a_ = (r_m**2-r_u**2+dd**2)/(2*dd); h_ = math.sqrt(max(r_m**2-a_**2, 0.0))
ex = ((H3[0]-H9o[0])/dd, (H3[1]-H9o[1])/dd); pm = (H9o[0]+a_*ex[0], H9o[1]+a_*ex[1])
cands = [(pm[0]-h_*ex[1], pm[1]+h_*ex[0]), (pm[0]+h_*ex[1], pm[1]-h_*ex[0])]
H1o = max(cands, key=lambda p: p[1])                                # Fig. 13: apex up
TH_M = wrap(ang((H1[0]-H9[0], H1[1]-H9[1]))-ang((H1o[0]-H9o[0], H1o[1]-H9o[1])))
TH_U = wrap(ang((H1[0]-H3[0], H1[1]-H3[1]))-ang((H1o[0]-H3[0], H1o[1]-H3[1])))
M_L = about(V3(PD2), rot_y(TH_L))
M_M = Matrix.Translation(V3(H9o)) @ rot_y(TH_M) @ Matrix.Translation(-V3(H9))
M_U = about(V3(H3), rot_y(TH_U))
DOOR_INFO = dict(TH_L=TH_L, TH_M=TH_M, TH_U=TH_U, H9o=H9o, H1o=H1o, gap_H9o_H3=dd)
def knuckles(mb, p2, parity, r=0.0055, seg=0.05, mname='M_GearPaint'):
    """piano hinge knuckles along Y at section point p2; parity 0/1 picks alternate knuckles"""
    n = int((Y1d-Y0d-0.02)/seg)
    for k in range(n):
        if k % 2 != parity: continue
        y0 = Y0d+0.01+k*seg+0.002; ccyl(mb, V3(p2, y0), V3(p2, y0+seg-0.004), r, mname, n=10)
# ---- upper door (2): S1 .. S_TOP
mbu = MB()
s_u0 = lambda y: S1+DOOR_GAP/2; s_u1 = lambda y: S_TOP-DOOR_GAP/2
door_shell(mbu, ys_door, s_u0, s_u1, 8)
for y in (10.10, 10.57, 11.04):
    door_rib(mbu, y, S1+0.01, S_TOP-0.01, depth=0.025)
door_stringer(mbu, Y0d+0.02, Y1d-0.02, lambda y: 0.5*(S1+S_TOP), depth=0.018)
for y in (10.30, 10.85):                                           # upper door stops (11): contact the leg
    p = skin(y, S_TOP-0.07, -T_DOOR-0.010); cbox(mbu, p, (0.018, 0.018, 0.012), 'M_Rubber', rad=0.006)
knuckles(mbu, H3, 1); knuckles(mbu, H1, 0)
o_up = build(mbu, "MLG_DoorUpper_L", frame=Matrix.Translation(V3(H3)), world=M_U @ Matrix.Translation(V3(H3)),
             motion=(f"Upper MLG door (TMJ Fig. 13 item 2). Piano hinge (3) to the fuselage at the top edge of the opening, local Y. "
                     f"Default pose OPEN; rotate {-TH_U:+.1f} deg about local Y to close (follows the middle door)."))
# ---- lower door (8): notch edge .. S9, with the main door bracket (6) and forward hinge arm to the pivot PD
mbl = MB()
def x_in(y):
    dy = y-NOTCH_C.y
    return KEEL_EDGE+(math.sqrt(NOTCH_R**2-dy*dy) if abs(dy) < NOTCH_R else 0.0)+DOOR_GAP
s_l0 = lambda y: sec(y).s_x(x_in(y)); s_l1 = lambda y: S9-DOOR_GAP/2
ys_low = sorted(set(ys_door+[NOTCH_C.y+NOTCH_R*math.sin(math.radians(a)) for a in range(-88, 90, 4)]))
ys_low = [y for y in ys_low if Y0d <= y <= Y1d]
door_shell(mbl, ys_low, s_l0, s_l1, 18)
for y in (10.10, 10.30, 10.50, 10.70, 10.90, 11.06):
    door_rib(mbl, y, s_l0(y)+0.015, S9-0.01)
for f_ in (0.35, 0.75):
    door_stringer(mbl, Y0d+0.02, Y1d-0.02, lambda y, f_=f_: s_l0(Y0d)+(S9-s_l0(Y0d))*f_)
# brush seal (7) round the tyre notch: dark bristle strip in the skin plane, reaching into the notch
for k in range(36):
    a0 = math.radians(-86+172*k/36); a1 = math.radians(-86+172*(k+1)/36)
    ya, yb = NOTCH_C.y+NOTCH_R*math.sin(a0), NOTCH_C.y+NOTCH_R*math.sin(a1)
    pa, pb = skin(ya, s_l0(ya), -0.004), skin(yb, s_l0(yb), -0.004)
    c = 0.5*(pa+pb); d = (pb-pa); L = d.length; d.normalize()
    rad_in = (Vector((NOTCH_C.x, NOTCH_C.y, c.z))-c); rad_in.z = 0; rad_in.normalize()
    cbox(mbl, c+rad_in*0.016, (L/2+0.001, 0.016, 0.006), 'M_Brush', axes=(d, rad_in, d.cross(rad_in).normalized()), rad=0.002)
    cbox(mbl, c-rad_in*0.006, (L/2+0.001, 0.006, 0.004), 'M_Alu', axes=(d, rad_in, d.cross(rad_in).normalized()), rad=0.0015)
knuckles(mbl, H9, 1)
# bracket arms: a tapered box beam from the pivot boss to the door inner face near hinge 9, plus a diagonal brace
Y_BRK = Y1d-0.06                                   # main door bracket (aft, carries the actuating-rod lug)
Y_FWA = Y0d+0.06                                   # forward hinge arm
def bracket(mb, y, main):
    p_piv = V3(PD2, y); p_a = skin(y, S9-0.04, -T_DOOR-0.004); p_b = skin(y, S9-(0.36 if main else 0.28), -T_DOOR-0.004)
    v, f = sweep_rr([p_piv, p_piv.lerp(p_a, 0.5)+Vector((0.0, 0.0, 0.0)), p_a], [0.016, 0.014, 0.012], [0.030, 0.026, 0.020], up=Vy, seg=3)
    mb.add(v, f, 'M_GearPaint')
    v, f = sweep_rr([p_piv.lerp(p_a, 0.35), p_b], 0.011, 0.018, up=Vy, seg=2); mb.add(v, f, 'M_GearPaint')
    cbox(mb, p_a.lerp(p_b, 0.5)+(p_a-p_b).cross(Vy).normalized()*0.0, ((p_b-p_a).length/2+0.02, 0.020, 0.004), 'M_GearPaint',
         axes=((p_b-p_a).normalized(), Vy, (p_b-p_a).normalized().cross(Vy)), rad=0.002)      # attachment doubler
    ccyl(mb, V3(PD2, y-0.026), V3(PD2, y+0.026), 0.024, 'M_GearPaint', n=20)                    # pivot boss
    ccyl(mb, V3(PD2, y-0.030), V3(PD2, y+0.030), 0.010, 'M_Chrome', n=12)                       # pivot bolt
    return p_piv, p_a, p_b
bracket(mbl, Y_FWA, False)
_, pa_m, pb_m = bracket(mbl, Y_BRK, True)
# actuating-rod lug on the main bracket: B' (open pose) per Fig. 13 = 0.34 m outboard of the pivot, 0.01 below it
B_OPEN = V3((PD2[0]+0.34, PD2[1]-0.01), Y_BRK+0.004)
B_CL = (M_L.inverted() @ B_OPEN)                    # same point in the closed (modelled) pose
lug_base = skin(Y_BRK, S9-0.20, -T_DOOR-0.004)
v, f = sweep_rr([lug_base, B_CL], 0.012, 0.016, up=Vy, seg=2); mbl.add(v, f, 'M_GearPaint')
clevis(mbl, B_CL, Vy, (B_CL-lug_base).normalized(), 0.022, 0.008, 0.03, 0.034, 'M_GearPaint', pin_r=0.008)
o_lo = build(mbl, "MLG_DoorLower_L", frame=Matrix.Translation(V3(PD2)), world=M_L @ Matrix.Translation(V3(PD2)),
             motion=(f"Lower MLG door ('fender', TMJ Fig. 13 item 8) on the main door bracket. Pivot = local Y through the origin. "
                     f"Default pose OPEN; rotate {-TH_L:+.1f} deg about local Y to close. Driven by the door actuating rod "
                     f"from the MLG leg (TMJ 2.2.5)."))
# ---- middle door (10): S9 .. S1, child of the lower door, origin on piano hinge 9
mbm = MB()
s_m0 = lambda y: S9+DOOR_GAP/2; s_m1 = lambda y: S1-DOOR_GAP/2
door_shell(mbm, ys_door, s_m0, s_m1, 14)
for y in (10.10, 10.40, 10.75, 11.04):
    door_rib(mbm, y, S9+0.012, S1-0.012)
door_stringer(mbm, Y0d+0.02, Y1d-0.02, lambda y: 0.5*(S9+S1))
knuckles(mbm, H9, 0); knuckles(mbm, H1, 1)
o_mid = build(mbm, "MLG_DoorMiddle_L", frame=Matrix.Translation(V3(H9)), world=M_M @ Matrix.Translation(V3(H9)), parent=o_lo,
              motion=(f"Middle MLG door (TMJ Fig. 13 item 10), child of the lower door, piano hinge (9) = local Y through the origin. "
                      f"Relative to the lower door rotate {-(TH_M-TH_L):+.1f} deg about local Y to close (four-bar with the upper door)."))


# =====================================================================================================
# 4. GEAR BAY STRUCTURE (fixed): bulkhead stiffeners, roof frames with lightening holes, keel-wall stiffeners,
#    leg pivot bearing housings, side-strut fitting, actuator fitting, uplock, hydraulic lines and harness
#    (TMJ Fig. 3/4/6, photos: beige primer structure with lightening holes, tubes along the roof)
# =====================================================================================================
mbb = MB()
def roof_path(n=24, nf=30):
    """bay roof line in a section, from the keel edge up to the top inner corner (BL, WL); the flat roof part is split in
       nf pieces so the frame depth can follow the stowed-tyre clearance"""
    z_roof = ROOF_Z; xa, xb = KEEL_EDGE+0.005, circ_x(z_roof-0.004, R_CAV-0.004)
    pts = [(xa+(xb-xa)*k/nf, z_roof-0.004) for k in range(nf+1)]
    zc = POLY[42][1]
    for k in range(1, n):
        z = z_roof+(zc-z_roof)*k/n; pts.append((circ_x(z, R_CAV-0.004), z))
    return pts
# stowed inboard tyre envelope (gear up; static and in-air trailing-arm positions): vertical cylinder, centre (x, y),
#   radius = tyre OD/2, top = inboard tyre side face.  The roof frames joggle shallow above it, lines run in the gap.
STOW_TYRES = []
for _ax in (AXLE, AXLE_AIR):
    _w = M_RETRACT @ (_ax-Vector((WHEEL_SP/2, 0, 0)))
    STOW_TYRES.append((_w.x, _w.y, _w.z+TIRE_W/2+0.0015))
STOW_R = TIRE_OD/2; STOW_CLR = 0.012; FRAME_DEPTHS = {}
def stow_ok(p):
    for (cx, cy, zt) in STOW_TYRES:
        if math.hypot(p.x-cx, p.y-cy) < STOW_R+STOW_CLR and p.z < zt+STOW_CLR: return False
    return True
def frame_depth(a, b, nrm, depth, flange):
    """deepest frame (<= depth) whose inner edge (both flange sides) clears the stowed tyre"""
    dd = depth
    while dd > 0.012:
        if all(stow_ok(q+nrm*dd+Vector((0, sg*flange/2, 0))) for q in (a, 0.5*(a+b), b) for sg in (-1, 1)): break
        dd -= 0.002
    return max(dd, 0.012)
def frame_along(y, pts2d, depth=0.045, web_t=0.010, flange=0.032, holes=True):
    P = [Vector((x, y, z)) for (x, z) in pts2d]; D = []
    for a, b in zip(P[:-1], P[1:]):
        d = b-a; L = d.length
        if L < 1e-6: D.append(depth); continue
        d.normalize(); nrm = Vector((0, 1, 0)).cross(d).normalized()
        if nrm.dot(Vector((1.05, 0, 1.40))-a) < 0: nrm = -nrm         # point into the well (v13 fix: ref was above the roof)
        dp = frame_depth(a, b, nrm, depth, flange); D.append(dp)  # v14: joggles shallow above the stowed tyre
        c = 0.5*(a+b)+nrm*(dp/2)
        cbox(mbb, c, (L/2+0.002, web_t/2, dp/2), 'M_BayPrimer', axes=(d, Vector((0, 1, 0)), nrm), rad=0.002)
        cbox(mbb, 0.5*(a+b)+nrm*(dp-0.002), (L/2+0.002, flange/2, 0.002), 'M_BayPrimer', axes=(d, Vector((0, 1, 0)), nrm), rad=0.001)
    FRAME_DEPTHS[round(y, 3)] = (round(min(D), 4), round(max(D), 4))
    if holes:                                                     # lightening holes: dark ovals on the web faces
        Ltot = sum((b-a).length for a, b in zip(P[:-1], P[1:])); nh = max(2, int(Ltot/0.13))
        acc = 0.0; targets = [(k+0.5)*Ltot/nh for k in range(nh)]; ti = 0
        for seg_i, (a, b) in enumerate(zip(P[:-1], P[1:])):
            L = (b-a).length
            while ti < len(targets) and targets[ti] <= acc+L:
                t = (targets[ti]-acc)/L; q = a.lerp(b, t); d = (b-a).normalized()
                nrm = Vector((0, 1, 0)).cross(d).normalized()
                if nrm.dot(Vector((1.05, 0, 1.40))-q) < 0: nrm = -nrm
                if D[min(int(seg_i), len(D)-1)] < depth-0.004: ti += 1; continue     # no holes in the shallow joggle
                for sg in (-1, 1):
                    cbox(mbb, q+nrm*(depth*0.5)+Vector((0, sg*(web_t/2+0.0006), 0)), (0.030, 0.0008, depth*0.28), 'M_Inside',
                         axes=(d, Vector((0, 1, 0)), nrm), rad=0.012)
                ti += 1
            acc += L
RP = roof_path()
for y in (10.30, 10.57, 10.84):
    frame_along(y, RP)
# bulkhead stiffeners (vertical, flanged) on the forward and aft bay walls
for (yw, sg) in ((BAY_Y0, 1), (BAY_Y1, -1)):
    for xs in (0.62, 0.86, 1.10):
        z_lo = SM.at(SM.s_x(xs))[0][1]+0.03 if xs < 1.30 else 1.2
        z_hi = ROOF_Z-0.01 if xs <= 0.739 else min(2.5-math.sqrt((R_CAV-0.004)**2-xs**2), POLY[42][1])-0.012
        if z_hi-z_lo < 0.06: continue
        cbox(mbb, (xs, yw+sg*0.020, 0.5*(z_lo+z_hi)), (0.005, 0.020, (z_hi-z_lo)/2), 'M_BayPrimer', rad=0.002)
        cbox(mbb, (xs, yw+sg*0.039, 0.5*(z_lo+z_hi)), (0.016, 0.0015, (z_hi-z_lo)/2), 'M_BayPrimer', rad=0.001)
    # horizontal stiffener across the bulkhead
    cbox(mbb, (0.80, yw+sg*0.018, 1.30), (0.27, 0.018, 0.005), 'M_BayPrimer', rad=0.002)
# keel-wall stiffeners (inboard wall, fore and aft of the tyre pocket)
for y in (10.12, 11.06):
    cbox(mbb, (KEEL_EDGE+0.02, y, 0.5*(1.04+ROOF_Z)), (0.020, 0.005, (ROOF_Z-1.04)/2-0.01), 'M_BayPrimer', rad=0.002)
# leg pivot bearing housings on the fore and aft bulkheads + their fittings
for (yw, sg) in ((BAY_Y0, 1), (BAY_Y1, -1)):
    c = Vector((PIV.x, yw+sg*0.035, PIV.z))
    ccyl(mbb, c-Vector((0, 0.035, 0)), c+Vector((0, 0.035, 0)), 0.068, 'M_GearPaint', n=28)
    ccyl(mbb, c-Vector((0, 0.037, 0)), c+Vector((0, 0.037, 0)), 0.050, 'M_Bronze', n=24)
    cbox(mbb, c+Vector((-0.05, 0, 0.045)), (0.07, 0.030, 0.04), 'M_GearPaint', rad=0.010)
    for dx, dz in ((-0.09, 0.07), (0.05, 0.07), (-0.11, -0.03)):
        ccyl(mbb, c+Vector((dx, -sg*0.03, dz)), c+Vector((dx, sg*0.04, dz)), 0.008, 'M_Chrome', n=10)
# side-strut upper fittings: two clevises on the upper hinge axis (A-frame upper brace, photo), hung from the roof frame
for u in (U_SS, U_SS2):
    z_top = 2.5-math.sqrt(max((R_CAV-0.002)**2-u.x**2, 0.0))
    cbox(mbb, Vector((u.x, u.y, 0.5*(u.z+0.03+z_top))), (0.035, 0.022, max((z_top-u.z-0.03)/2, 0.01)), 'M_GearPaint', rad=0.008)
    clevis(mbb, u, Vy, Vector((0, 0, 1)), 0.030, 0.012, 0.04, 0.05, 'M_GearPaint')
    for sg in (-1, 1):                                            # spring anchor eyes either side of the fitting
        ccyl(mbb, u+Vector((0.0, sg*0.040, 0.03)), u+Vector((0.0, sg*0.052, 0.03)), 0.012, 'M_GearPaint', n=12)
# lower-door pivot fittings (main door bracket, Fig. 13 item 6) on the fwd / aft bulkheads + fuselage stops (4)
for (yw, sg) in ((BAY_Y0, 1), (BAY_Y1, -1)):
    c = Vector((PD.x, yw+sg*0.02, PD.z))
    cbox(mbb, c+Vector((0.0, 0.0, 0.0)), (0.035, 0.018, 0.035), 'M_GearPaint', rad=0.008)
    ccyl(mbb, c-Vector((0, 0.022, 0)), c+Vector((0, 0.022, 0)), 0.020, 'M_GearPaint', n=16)
    for dx, dz in ((-0.022, 0.022), (0.022, 0.022), (-0.022, -0.022), (0.022, -0.022)):
        ccyl(mbb, c+Vector((dx, -sg*0.02, dz)), c+Vector((dx, sg*0.024, dz)), 0.005, 'M_Chrome', n=8)
    zs = SM.at(S_KEEL)[0][1]
    cbox(mbb, Vector((KEEL_EDGE-0.025, yw+sg*0.05, zs+0.03)), (0.022, 0.025, 0.02), 'M_GearPaint', rad=0.005)
    ccyl(mbb, Vector((KEEL_EDGE-0.004, yw+sg*0.05, zs+0.03)), Vector((KEEL_EDGE+0.012, yw+sg*0.05, zs+0.03)), 0.008, 'M_Rubber', n=10)
# actuator anchor: beam from the aft bulkhead to the anchor clevis (pin along Y)
cbox(mbb, Vector((F_ACT.x, 0.5*(F_ACT.y+BAY_Y1), F_ACT.z)), (0.035, (BAY_Y1-F_ACT.y)/2, 0.035), 'M_GearPaint', rad=0.010)
clevis(mbb, F_ACT, Vy, Vector((0, -1, 0)), 0.045, 0.012, 0.05, 0.06, 'M_GearPaint')
# uplock (hook box) at the retracted uplock-roller position, hung from the bay structure
ROLLER = Vector((LEG_P1.x-0.075, 10.40, LEG_P1.z))
ROLLER_RET = M_RETRACT @ ROLLER
UPL = ROLLER_RET+Vector((0, 0, 0.065))
cbox(mbb, UPL, (0.045, 0.06, 0.04), 'M_GearPaint', rad=0.010)
cbox(mbb, UPL+Vector((0, 0, 0.08)), (0.02, 0.05, 0.05), 'M_BayPrimer', rad=0.006)
cbox(mbb, UPL+Vector((0.0, 0.0, -0.045)), (0.012, 0.03, 0.02), 'M_Chrome', rad=0.005)          # hook
ccyl(mbb, UPL+Vector((0.04, 0.05, 0.0)), UPL+Vector((0.075, 0.05, 0.0)), 0.010, 'M_Dark')     # proximity sensor
cbox(mbb, UPL+Vector((0, 0, 0.16)), (0.06, 0.03, 0.006), 'M_BayPrimer', rad=0.003)            # mounting plate
# hydraulic lines along the roof (stainless) with P-clamps: actuator up/down, uplock release, downlock release, brakes
def run(points, r, mname='M_Stainless', clamps=4):
    v, f = tube([Vector(p) for p in points], r, n=10); mbb.add(v, f, mname)
    pts = catmull([Vector(p) for p in points], 6)
    for k in range(1, clamps+1):
        i = int(k*(len(pts)-1)/(clamps+1)); d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized()
        ccyl(mbb, pts[i]-d*0.006, pts[i]+d*0.006, r+0.004, 'M_Alu', n=10)
zr = ROOF_Z-0.014                                                # v14: lines run in the 35 mm gap above the stowed tyre
run([(0.58, BAY_Y0+0.01, zr), (0.60, 10.60, zr), (0.62, 10.90, zr), (F_ACT.x-0.03, F_ACT.y-0.05, F_ACT.z+0.02)], 0.006)
run([(0.62, BAY_Y0+0.01, zr), (0.64, 10.60, zr), (0.70, 10.88, zr), (F_ACT.x+0.02, F_ACT.y-0.20, F_ACT.z+0.04)], 0.006)
run([(0.66, BAY_Y0+0.01, zr), (0.80, 10.15, zr-0.022), (UPL.x, UPL.y, UPL.z+0.05)], 0.005)     # under the brake lines (no tyre here)
run([(0.70, BAY_Y0+0.01, zr), (0.72, 10.04, 1.52), (U_SS.x+0.05, U_SS.y+0.02, U_SS.z-0.02)], 0.005)
for k, dx in enumerate((0.0, 0.022)):                             # brake lines (side by side) to the swivel fitting at the aft bearing
    run([(0.74+dx, BAY_Y0+0.01, zr), (0.76+dx, 10.60, zr), (0.80+dx, BAY_Y1-0.05, zr), (1.05, BAY_Y1-0.03, 1.66-0.022*k),
         (PIV.x-0.05, BAY_Y1-0.035, PIV.z+0.075-0.022*k)], 0.0055, clamps=4)
ccyl(mbb, Vector((PIV.x, BAY_Y1-0.012, PIV.z)), Vector((PIV.x, BAY_Y1+0.04, PIV.z)), 0.030, 'M_Label', n=18)   # swivel fitting
cbox(mbb, Vector((PIV.x-0.03, BAY_Y1-0.035, PIV.z+0.06)), (0.025, 0.012, 0.022), 'M_Alu', rad=0.004)          # line manifold
v, f = tube([Vector(p) for p in [(0.54, BAY_Y0+0.01, zr), (0.56, 10.50, zr), (0.555, BAY_Y1-0.01, zr)]], 0.010, n=10)
mbb.add(v, f, 'M_Harness')
knuckles(mbb, H3, 0)                                              # fixed knuckles of piano hinge 3
o_bay = build(mbb, "MLG_Bay_L", sharp=40)
# ---- well liner: closes the wheel well (the cavity cut opens both the fairing and the fuselage underside).
#      Inset 2 mm inside the cutter so the boolean faces stay hidden behind it.
mbw = MB()
INS = 0.002
REF_IN = Vector((1.0, YM, 1.35))
z_c = POLY[42][1]-INS; z_r = ROOF_Z-INS; R_L = R_CAV-INS
TOPL = [P2(skin(YM, S_TOP)), (POLY[41][0], POLY[41][1]-INS), (circ_x(z_c, R_L), z_c)]
TOPL += [(circ_x(z_c+(z_r-z_c)*k/10, R_L), z_c+(z_r-z_c)*k/10) for k in range(1, 11)]
X_RF = TOPL[-1][0]                                                # roof meets the circular wall here (~BL 0.74)
for a, b in zip(TOPL[:-1], TOPL[1:]):
    quad_in(mbw, [V3(a, BAY_Y0), V3(b, BAY_Y0), V3(b, BAY_Y1), V3(a, BAY_Y1)], REF_IN, 'M_BayPrimer')
R_P = CYL_R-INS
def x_wall(y):
    dy = y-NOTCH_C.y
    return min(KEEL_EDGE+INS, NOTCH_C.x-math.sqrt(R_P*R_P-dy*dy)) if abs(dy) < R_P else KEEL_EDGE+INS
def z_bot(x, y): return sec(y).at(sec(y).s_x(max(x, 0.02)))[0][1]
ys_w = sorted(set([BAY_Y0, BAY_Y1]+[NOTCH_C.y+R_P*math.sin(math.radians(a)) for a in range(-90, 91, 6)]))
NX = 8
for y0, y1 in zip(ys_w[:-1], ys_w[1:]):
    xa, xb = x_wall(y0), x_wall(y1)
    for k in range(NX):                                           # roof strip
        u0, u1 = k/NX, (k+1)/NX
        q = [(xa+(X_RF-xa)*u0, y0), (xa+(X_RF-xa)*u1, y0), (xb+(X_RF-xb)*u1, y1), (xb+(X_RF-xb)*u0, y1)]
        quad_in(mbw, [Vector((x, y, z_r)) for (x, y) in q], REF_IN, 'M_BayPrimer')
    za, zb = z_bot(xa, y0), z_bot(xb, y1)                         # keel wall / tyre pocket strip
    ref = Vector((NOTCH_C.x+0.15, NOTCH_C.y, 0.5*(za+z_r)))
    for k in range(4):
        u0, u1 = k/4, (k+1)/4
        quad_in(mbw, [Vector((xa, y0, za+(z_r-za)*u0)), Vector((xa, y0, za+(z_r-za)*u1)),
                      Vector((xb, y1, zb+(z_r-zb)*u1)), Vector((xb, y1, zb+(z_r-zb)*u0))], ref, 'M_BayPrimer')
for yb in (BAY_Y0, BAY_Y1):                                       # end bulkheads (one n-gon each)
    sc = sec(yb); sk, st = sc.s_x(KEEL_EDGE+INS), sc.s_z(Z_TOP_EDGE)
    ring = [Vector((sc.at(sk+(st-sk)*k/40)[0][0], yb, sc.at(sk+(st-sk)*k/40)[0][1])) for k in range(41)]
    ring += [V3(p, yb) for p in TOPL[1:]]
    ring += [Vector((KEEL_EDGE+INS, yb, z_r)), Vector((KEEL_EDGE+INS, yb, z_bot(KEEL_EDGE+INS, yb)+0.002))]
    quad_in(mbw, ring, Vector((1.0, YM, 1.35)), 'M_BayPrimer')
o_lin = build(mbw, "MLG_WellLiner_L", recalc=False, sharp=30)

# =====================================================================================================
# 5. MLG LEG (forging: pivot beam + A-frame + leg + swivel boss), origin on the pivot axis
# =====================================================================================================
mbg = MB()
PY0, PY1 = PIV_Y0-0.035, PIV_Y1+0.035
ccyl(mbg, (PIV.x, PY0, PIV.z), (PIV.x, PY1, PIV.z), 0.046, 'M_GearPaint', n=28)          # pivot beam
for y in (PIV_Y0, PIV_Y1):                                                                   # journals
    ccyl(mbg, (PIV.x, y-0.04, PIV.z), (PIV.x, y+0.04, PIV.z), 0.040, 'M_Chrome', n=24)
for y in (ARM_FWD_Y, ARM_AFT_Y):
    ccyl(mbg, (PIV.x, y-0.035, PIV.z), (PIV.x, y+0.035, PIV.z), 0.060, 'M_GearPaint', n=28)
cam_y = PIV_Y1-0.09                                                                          # cam (door/sequencing)
ccyl(mbg, (PIV.x, cam_y-0.012, PIV.z), (PIV.x, cam_y+0.012, PIV.z), 0.075, 'M_GearPaint', n=28)
# A-frame arms
for yb, ymid in ((ARM_FWD_Y, 10.24), (ARM_AFT_Y, 10.62)):
    v, f = sweep_rr([(PIV.x, yb, PIV.z-0.01), (1.34, ymid, 1.47), (LEG_P1.x, LEG_P1.y+(0.03 if yb > 10.5 else -0.03), LEG_P1.z)],
                    [0.050, 0.042, 0.040], [0.026, 0.024, 0.030], up=Vx, seg=6)
    mbg.add(v, f, 'M_GearPaint')
# web plate between the arms (with recessed pocket outline)
A = Vector((PIV.x, ARM_FWD_Y+0.05, PIV.z-0.04)); B_ = Vector((PIV.x, ARM_AFT_Y-0.05, PIV.z-0.04))
C_ = Vector((LEG_P1.x-0.002, 10.42, LEG_P1.z+0.06)); D_ = Vector((LEG_P1.x-0.002, 10.30, LEG_P1.z+0.06))
def quad_plate(mb, a, b, c, d, t, mname, n=6):
    nn = (b-a).cross(d-a).normalized()
    v, f = shell_patch(lambda u, w: tuple((a.lerp(b, u)).lerp(d.lerp(c, u), w)+nn*(t/2)),
                       lambda u, w: tuple((a.lerp(b, u)).lerp(d.lerp(c, u), w)-nn*(t/2)),
                       [k/n for k in range(n+1)], [k/n for k in range(n+1)])
    mb.add(v, f, mname)
quad_plate(mbg, A, B_, C_, D_, 0.016, 'M_GearPaint')
# main leg: P1 -> knee -> swivel
v, f = sweep_rr([LEG_P1+Vector((0, 0, 0.05)), LEG_P1, LEG_K, T_PIV+Vector((0, 0, 0.06)), T_PIV+Vector((0, 0, 0.02))],
                [0.062, 0.066, 0.066, 0.060, 0.058], [0.055, 0.058, 0.056, 0.052, 0.050], up=Vy, seg=6)
mbg.add(v, f, 'M_GearPaint')
# swivel boss (trailing-arm pivot, lateral)
ccyl(mbg, T_PIV-Vector((0.072, 0, 0)), T_PIV+Vector((0.072, 0, 0)), 0.062, 'M_GearPaint', n=32)
# shock upper lug: bracket from the leg to the shock eye, clevis (pin along X)
p_leg = LEG_P1.lerp(LEG_K, (LEG_P1.z-SHOCK_TOP.z)/(LEG_P1.z-LEG_K.z))
v, f = sweep_rr([p_leg, SHOCK_TOP+Vector((-0.02, -0.02, 0.02))], 0.030, 0.026, up=Vz, seg=2); mbg.add(v, f, 'M_GearPaint')
clevis(mbg, SHOCK_TOP, Vx, (SHOCK_TOP-p_leg).normalized(), 0.064, 0.013, 0.05, 0.055, 'M_GearPaint', pin_r=0.014)
# side-strut lug (front) + jacking adapter dome
p_leg2 = LEG_K.lerp(T_PIV, (LEG_K.z-J_SS.z)/(LEG_K.z-T_PIV.z))
v, f = sweep_rr([p_leg2, J_SS+Vector((0, 0.025, 0))], 0.032, 0.028, up=Vz, seg=2); mbg.add(v, f, 'M_GearPaint')
clevis(mbg, J_SS, Vy, Vector((0, 1, 0)), 0.03, 0.012, 0.04, 0.05, 'M_GearPaint')
sphere(mbg, J_SS+Vector((0, 0.03, -0.055)), 0.032, 'M_Chrome')
ccyl(mbg, J_SS+Vector((0, 0.03, -0.02)), J_SS+Vector((0, 0.03, -0.05)), 0.022, 'M_GearPaint')
# actuator lug below the pivot (pin along Y)
v, f = sweep_rr([Vector((PIV.x, Q_ACT.y, PIV.z)), Q_ACT+Vector((0, 0, 0.02))], 0.028, 0.032, up=Vx, seg=2); mbg.add(v, f, 'M_GearPaint')
clevis(mbg, Q_ACT, Vy, Vector((0, 0, -1)), 0.035, 0.012, 0.04, 0.05, 'M_GearPaint')
# door actuating-rod lug and uplock roller
DOOR_LUG = Vector((1.44, 10.50, 1.37))
cbox(mbg, DOOR_LUG, (0.018, 0.02, 0.02), 'M_GearPaint', rad=0.006)
cbox(mbg, ROLLER+Vector((0.04, 0, 0)), (0.04, 0.018, 0.02), 'M_GearPaint', rad=0.006)
ccyl(mbg, ROLLER-Vector((0, 0.025, 0)), ROLLER+Vector((0, 0.025, 0)), 0.020, 'M_Chrome', n=20)
# WOW proximity sensors (2) on a bracket near the shock top + targets
for k in range(2):
    c = Vector((1.425, 10.47+0.03*k, 1.31))
    cbox(mbg, c+Vector((0.02, 0, 0)), (0.02, 0.012, 0.03), 'M_GearPaint', rad=0.004)
    ccyl(mbg, c+Vector((0.03, 0, 0)), c+Vector((0.075, 0, 0)), 0.010, 'M_Dark', n=12)
# hydraulic brake lines: from the swivel fitting at the aft bearing (FCOM p1) forward along the beam, down the aft
# A-frame arm and the leg front to the trailing-arm swivel fitting on the outboard end of the swivel axis
# (TMJ Fig. 5 / p058 photo: stainless line entering the swivel cap through a window); harness on the inboard side
CAP_C = T_PIV+Vector((0.135, 0.0, 0.0))
def leg_run(off_x, off_y, r, mname, end):
    pts = [Vector((PIV.x+0.03, PIV_Y1-0.03, PIV.z+0.042)), Vector((PIV.x+0.04, ARM_AFT_Y+0.03, PIV.z+0.040)),
           Vector((1.375+off_x*0.5, 10.66, 1.47)), Vector((1.40+off_x*0.8, 10.45+off_y, 1.395)),
           LEG_P1+Vector((off_x, off_y-0.03, -0.03)), LEG_K+Vector((off_x, off_y-0.02, 0)), T_PIV+Vector((off_x, off_y-0.02, 0.13))]+end
    v, f = tube(pts, r, n=10); mbg.add(v, f, mname); return pts
bl1 = leg_run(0.070, -0.040, 0.0055, 'M_Stainless', [CAP_C+Vector((-0.004, -0.012, 0.09)), CAP_C+Vector((-0.004, -0.012, 0.02))])
bl2 = leg_run(0.070, -0.018, 0.0055, 'M_Stainless', [CAP_C+Vector((0.004, 0.010, 0.09)), CAP_C+Vector((0.004, 0.010, 0.02))])
hn = leg_run(-0.070, -0.030, 0.007, 'M_Harness', [T_PIV+Vector((-0.10, -0.03, 0.06)), T_PIV+Vector((-0.115, 0.02, 0.0))])
pts_h = catmull(hn, 6)
for k in range(1, 9):
    i = int(k*(len(pts_h)-1)/9); d = (pts_h[i+1]-pts_h[i-1]).normalized()
    ccyl(mbg, pts_h[i]-d*0.005, pts_h[i]+d*0.005, 0.0095, 'M_Yellow', n=10)
for pts_ in (bl1, bl2):
    pc = catmull(pts_, 6)
    for k in range(1, 7):
        i = int(k*(len(pc)-1)/7); d = (pc[i+1]-pc[i-1]).normalized()
        ccyl(mbg, pc[i]-d*0.005, pc[i]+d*0.005, 0.009, 'M_Alu', n=10)
# door actuating-rod lug (Fig. 13 item 5): lug position solved so the rod has the same length gear-down/door-open
# and gear-up/door-closed (the Fig. 13 position, 0.25 m outboard / 0.14 m below the door pivot, is within 1 cm)
def _rod_err(z, x=1.55, y=10.66):
    A = Vector((x, y, z)); return (A-B_OPEN).length-((M_RETRACT @ A)-B_CL).length
_root = None
_zs = [1.10+0.005*k for k in range(71)]
for za, zb in zip(_zs[:-1], _zs[1:]):
    if _rod_err(za)*_rod_err(zb) <= 0:
        lo, hi = za, zb
        for _ in range(40):
            mid = 0.5*(lo+hi)
            if _rod_err(lo)*_rod_err(mid) <= 0: hi = mid
            else: lo = mid
        if _root is None or abs(lo-1.27) < abs(_root-1.27): _root = lo
A_ROD = Vector((1.55, 10.66, _root if _root is not None else 1.27))
p_sb = p_leg.lerp(SHOCK_TOP, 0.55)
v, f = sweep_rr([p_sb, p_sb.lerp(A_ROD, 0.5)+Vector((0, 0, 0.01)), A_ROD+Vector((0, -0.02, 0.0))], [0.024, 0.020, 0.016], [0.022, 0.018, 0.015], up=Vx, seg=3)
mbg.add(v, f, 'M_GearPaint')
clevis(mbg, A_ROD, Vx, (A_ROD-p_sb).normalized(), 0.024, 0.009, 0.035, 0.036, 'M_GearPaint', pin_r=0.009)
# grease nipples on the swivel boss and beam bosses; ID plate
for p in (T_PIV+Vector((0.0, -0.05, 0.05)), Vector((PIV.x, ARM_FWD_Y, PIV.z+0.065)), Vector((PIV.x, ARM_AFT_Y, PIV.z+0.065))):
    ccyl(mbg, p, p+Vector((0, 0, 0.015)), 0.005, 'M_ConnRed', n=8)
cbox(mbg, LEG_K+Vector((0.0, -0.058, 0.06)), (0.03, 0.002, 0.02), 'M_Label', rad=0.001)
LEG_ORIGIN = Vector((PIV.x, YM, PIV.z))
o_leg = build(mbg, "MLG_Leg_L", frame=obj_frame(LEG_ORIGIN),
              motion=f"MLG leg (main strut). Pivots about local Y (fore-aft axis through the pivot beam). "
                     f"Retract: rotate +{RETRACT_DEG:.0f} deg about local Y (LH; RH: -{RETRACT_DEG:.0f}) - the leg swings inboard and up.")

# =====================================================================================================
# 6. TRAILING ARM + AXLE, WHEELS + TYRES, BRAKES, SHOCK ABSORBER, SIDE STRUT, MLG ACTUATOR, DOOR ROD
#    (TMJ Fig. 3-7, 12, 40/41 + photos: aft view p009, wheel photos p049, brakes p059, swivel p058, side strut p008)
# =====================================================================================================
D_TA = (AXLE-T_PIV).normalized()                     # trailing arm direction (static)
N_TA = Vector((0.0, -D_TA.z, D_TA.y))                # arm 'up' normal (y-z plane)
def ta(d, up=0.0, dx=0.0): return T_PIV+D_TA*d+N_TA*up+Vector((dx, 0, 0))
mbt = MB()
# fork ears either side of the leg's swivel boss (boss +-0.072), pin along X
for sg in (-1, 1):
    xe = sg*0.092
    ccyl(mbt, ta(0, dx=xe-0.016), ta(0, dx=xe+0.016), 0.066, 'M_GearPaint', n=32)
    v, f = sweep_rr([ta(0.0, dx=xe), ta(0.08, dx=xe), ta(0.14, dx=sg*0.075)], [0.060, 0.058, 0.066], 0.016, up=Vx, seg=3)
    mbt.add(v, f, 'M_GearPaint')
# main arm (rounded box section, deeper than wide) from the fork to the axle housing
v, f = sweep_rr([ta(0.075), ta(0.16), ta(0.27), ta(0.36)], [0.064, 0.068, 0.066, 0.062], [0.088, 0.068, 0.058, 0.055], up=Vx, seg=4)
mbt.add(v, f, 'M_GearPaint')
# axle housing, brake torque flanges, axle
ccyl(mbt, AXLE-Vector((0.104, 0, 0)), AXLE+Vector((0.104, 0, 0)), 0.068, 'M_GearPaint', n=32)
for sg in (-1, 1):
    ccyl(mbt, AXLE+Vector((sg*0.090, 0, 0)), AXLE+Vector((sg*0.104, 0, 0)), 0.096, 'M_GearPaint', n=32)
    for k in range(6):                                            # flange bolts
        ph = math.radians(30+60*k); p = AXLE+Vector((sg*0.104, 0.082*math.cos(ph), 0.082*math.sin(ph)))
        ccyl(mbt, p, p+Vector((sg*0.006, 0, 0)), 0.006, 'M_Chrome', n=6)
    # torque lug under the housing towards the brake's torque block
    cbox(mbt, AXLE+Vector((sg*0.085, 0.0, -0.088)), (0.022, 0.022, 0.028), 'M_GearPaint', rad=0.006)
ccyl(mbt, AXLE-Vector((0.262, 0, 0)), AXLE+Vector((0.262, 0, 0)), 0.040, 'M_Chrome', n=24)
# swivel fitting cap (outboard end of the swivel axis, window for the brake line - p058) + inboard cap
ccyl(mbt, ta(0, dx=0.108), ta(0, dx=0.160), 0.050, 'M_GearPaint', n=28)
ccyl(mbt, ta(0, dx=0.108), ta(0, dx=0.113), 0.052, 'M_Bronze', n=28)
cbox(mbt, ta(0, up=0.048, dx=0.136), (0.016, 0.022, 0.006), 'M_Inside', rad=0.003)
ccyl(mbt, ta(0, dx=-0.108), ta(0, dx=-0.128), 0.050, 'M_GearPaint', n=28)
ccyl(mbt, ta(0, dx=-0.128), ta(0, dx=-0.140), 0.020, 'M_GearPaint', n=6)
# shock absorber lower clevis on top of the arm
SL = ta_point(SHOCK_ARM, 0.0, 0.07)
clevis(mbt, SL, Vx, -N_TA, 0.050, 0.016, 0.05, 0.07, 'M_GearPaint', pin_r=0.014)
# jacking pad under the arm (TMJ Fig. 5 'jacking pad', swing-arm lift for tyre change)
jp = ta(0.30, up=-0.064)
ccyl(mbt, jp, jp-N_TA*0.018, 0.030, 'M_GearPaint', n=20); sphere(mbt, jp-N_TA*0.018, 0.024, 'M_Chrome')
# grease nipples
for p in (ta(0, up=0.066, dx=0.092), ta(0, up=0.066, dx=-0.092), AXLE+Vector((0.06, 0, 0.068))):
    ccyl(mbt, p, p+N_TA*0.014, 0.005, 'M_ConnRed', n=8)
cbox(mbt, ta(0.20, dx=0.0581), (0.0015, 0.03, 0.018), 'M_Label', rad=0.001)       # ID plate
# brake lines: swivel cap -> along the arm sides -> flexible hoses into each brake housing (lower, toward the arm)
INL = {+1: AXLE+Vector((0.112, -0.050, -0.090)), -1: AXLE+Vector((-0.112, -0.050, -0.090))}
for sg in (1, -1):
    pts = [CAP_C+Vector((-0.010, 0.030*sg, -0.035)), ta(0.10, up=-0.02, dx=sg*0.080), ta(0.20, up=-0.03, dx=sg*0.068),
           ta(0.27, up=-0.04, dx=sg*0.064)]
    v, f = tube(pts, 0.0050, n=10); mbt.add(v, f, 'M_Stainless')
    v, f = tube([pts[-1], pts[-1]+Vector((sg*0.02, 0.03, -0.03)), INL[sg]], 0.0068, n=10); mbt.add(v, f, 'M_Harness')
    ccyl(mbt, pts[-1]-D_TA*0.008, pts[-1]+D_TA*0.008, 0.009, 'M_Alu', n=10)
o_arm = build(mbt, "MLG_TrailingArm_L", frame=obj_frame(T_PIV), parent=o_leg,
              motion=(f"Trailing arm. Pivots about local X (swivel axis). Static on the ground in the default pose; "
                      f"in the air (shock fully extended) rotate {TA_DROP_AIR:.0f} deg about local X, axle moving down."))

# ---------------- wheels and tyres (25.75x6.75-14 tubeless, ribbed tread; light-alloy split wheel, 18 slots)
def frame_axis(C, e):
    A = Vector(e).normalized(); R = (Vz-A*Vz.dot(A)).normalized(); S = A.cross(R); return Vector(C), A, R, S
def tyre_outline():
    side = [(0.0620, 0.1785), (0.0660, 0.1860), (0.0700, 0.1960), (0.0735, 0.2070), (0.0760, 0.2170), (0.0792, 0.2290),
            (0.0824, 0.2420), (0.0846, 0.2555), (0.0855, 0.2680), (0.0846, 0.2810), (0.0818, 0.2935), (0.0772, 0.3050),
            (0.0712, 0.3145), (0.0646, 0.3210), (0.0580, 0.3250), (0.0540, 0.3262)]
    grooves = [-0.039, -0.013, 0.013, 0.039]; gw, gd = 0.0076, 0.0085
    def rt(a): return 0.3272-0.55*a*a
    tread = []
    marks = [-0.050]
    for g in grooves: marks += [g-gw/2, g-gw/2+0.0012, g+gw/2-0.0012, g+gw/2]
    marks += [0.050]
    for i, a in enumerate(marks):
        k = (i-1) % 4 if 0 < i < len(marks)-1 else None
        depth = gd if k in (1, 2) else 0.0
        tread.append((a, rt(a)-depth))
        if k == 3 or i == 0:                                      # ribs: add mid samples for the crown
            a2 = marks[i+1] if i+1 < len(marks) else None
            if a2 is not None:
                for t in (0.33, 0.67): tread.append((a+(a2-a)*t, rt(a+(a2-a)*t)))
    return [(-a, r) for (a, r) in side]+tread+[(a, r) for (a, r) in reversed(side)]
TYRE_OUT = tyre_outline()
RIM_OUT = [(-0.083, 0.163), (-0.083, 0.205), (-0.081, 0.214), (-0.077, 0.2185), (-0.071, 0.2185), (-0.067, 0.213), (-0.0655, 0.190),
           (-0.062, 0.1790), (-0.050, 0.1775), (0.0, 0.1765), (0.050, 0.1775), (0.062, 0.1790), (0.0655, 0.190), (0.067, 0.213),
           (0.071, 0.2185), (0.077, 0.2185), (0.081, 0.214), (0.083, 0.205), (0.083, 0.163)]
def a_web(r): return 0.022+(0.159-r)/0.087*0.030                   # dished web (front face)
def slot_outline(m=40, r0=0.0925, r1=0.1425, w0=0.0045, w1=0.0095):
    """teardrop slot (narrow end inboard) in local 2D (u radial, v tangential), CCW"""
    def hw(u):
        if u <= r0: return math.sqrt(max(w0*w0-(u-r0)**2, 0.0))
        if u >= r1: return math.sqrt(max(w1*w1-(u-r1)**2, 0.0))
        return w0+(w1-w0)*(u-r0)/(r1-r0)
    n = m//2; us = [r0-w0+(r1+w1-(r0-w0))*(0.5-0.5*math.cos(math.pi*k/n)) for k in range(n+1)]
    pts = [(u, -hw(u)) for u in us]+[(u, hw(u)) for u in reversed(us[1:-1])]
    return pts
SLOT = slot_outline()
def ray_poly(c, th, poly):
    """first intersection of a ray from c at angle th with a closed polygon"""
    dx, dy = math.cos(th), math.sin(th); best = None
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i+1) % len(poly)]
        ex, ey = x2-x1, y2-y1; den = dx*ey-dy*ex
        if abs(den) < 1e-14: continue
        t = ((x1-c[0])*ey-(y1-c[1])*ex)/den; u = ((x1-c[0])*dy-(y1-c[1])*dx)/den
        if t > 1e-9 and -1e-9 <= u <= 1+1e-9 and (best is None or t < best): best = t
    return (c[0]+best*dx, c[1]+best*dy)
def web_mesh(mb, C, A, R, S, nslot=18, r_in=0.072, r_out=0.159, thick=0.011, mname='M_Wheel', nray=32):
    sect = math.pi/nslot; c0 = (0.5*(0.0925+0.1425), 0.0)
    bnd = [(r_in*math.cos(t), r_in*math.sin(t)) for t in [-sect+2*sect*k/12 for k in range(13)]]
    bnd += [(r_in+(r_out-r_in)*k/10)*Vector((math.cos(sect), math.sin(sect))) for k in range(1, 10)]
    bnd = [tuple(p) for p in bnd]
    bnd += [(r_out*math.cos(t), r_out*math.sin(t)) for t in [sect-2*sect*k/16 for k in range(17)]]
    bnd += [tuple((r_out-(r_out-r_in)*k/10)*Vector((math.cos(-sect), math.sin(-sect)))) for k in range(1, 10)]
    rays = [2*math.pi*(k+0.5)/nray for k in range(nray)]
    sp = [ray_poly(c0, t, SLOT) for t in rays]; bp = [ray_poly(c0, t, bnd) for t in rays]
    vid = {}; V = []; F = []; M_ = []
    def P(u, v, ph0, face):
        r = math.hypot(u, v); ph = ph0+math.atan2(v, u); a = a_web(r)-(thick if face == 'b' else 0.0)
        return tuple(C+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
    def vi(p):
        k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if k not in vid: vid[k] = len(V); V.append(p)
        return vid[k]
    for j in range(nslot):
        ph0 = 2*math.pi*(j+0.5)/nslot
        for k in range(nray):
            k2 = (k+1) % nray
            for face in ('f', 'b'):
                q = [vi(P(*sp[k], ph0, face)), vi(P(*sp[k2], ph0, face)), vi(P(*bp[k2], ph0, face)), vi(P(*bp[k], ph0, face))]
                F.append(tuple(q) if face == 'f' else tuple(reversed(q))); M_.append(mname)
            q = [vi(P(*sp[k], ph0, 'f')), vi(P(*sp[k], ph0, 'b')), vi(P(*sp[k2], ph0, 'b')), vi(P(*sp[k2], ph0, 'f'))]
            F.append(tuple(q)); M_.append(mname)
    mb.add(V, F, M_, smooth=False)
def wheel(name_w, name_t, C, e, parent):
    C, A, R, S = frame_axis(C, e)
    W = lambda a, ph, r: tuple(C+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
    pol = lambda a, ph, r: Vector(W(a, ph, r))
    mw = MB()
    v, f = closed_revolve(RIM_OUT, [(-0.083, 0.157), (0.083, 0.157)], n=96, to_world=W); mw.add(v, f, 'M_Wheel')
    for rr in (0.181, 0.197):                                     # flange face rings (removable flange + lock ring)
        v, f = torus_ring(0.0835, rr, 0.0018, n=96, m=6, to_world=W); mw.add(v, f, 'M_Wheel')
    web_mesh(mw, C, A, R, S)
    hub_o = [(-0.080, 0.058), (-0.079, 0.064), (-0.060, 0.070), (0.025, 0.079), (0.054, 0.079), (0.061, 0.073), (0.064, 0.060)]
    v, f = closed_revolve(hub_o, [(-0.080, 0.041), (0.064, 0.041)], n=48, to_world=W); mw.add(v, f, 'M_Wheel')
    for a0, a1 in ((0.060, 0.068), (-0.086, -0.078)):           # bronze bearing cups / retainers
        v, f = closed_revolve([(a0, 0.056), (a1, 0.056)], [(a0, 0.043), (a1, 0.043)], n=40, to_world=W); mw.add(v, f, 'M_Bronze')
    v, f = closed_revolve([(0.066, 0.043), (0.071, 0.043)], [(0.066, 0.037), (0.071, 0.037)], n=32, to_world=W); mw.add(v, f, 'M_Label')
    for k in range(3):                                            # three-lobed bearing retainer plate + screws
        ph = math.radians(90+120*k)
        ccyl(mw, pol(0.064, ph, 0.064), pol(0.069, ph, 0.064), 0.011, 'M_Bronze', n=14)
        ccyl(mw, pol(0.069, ph, 0.064), pol(0.073, ph, 0.064), 0.0045, 'M_Chrome', n=8)
    # hub cap / wheel-speed transducer drive cap (dark dome)
    v, f = revolve([(0.064, 0.054), (0.074, 0.054), (0.086, 0.049), (0.095, 0.039), (0.100, 0.024), (0.102, 0.0)], n=40,
                   cap0=True, to_world=W); mw.add(v, f, 'M_HubCap')
    # inflation valve with yellow cap (on a spoke, 1 o'clock), safety plug, locking plate, label, balance tabs
    ph = math.radians(40); pv = pol(a_web(0.135), ph, 0.135)
    ccyl(mw, pv, pv+A*0.020+R*0.004, 0.0035, 'M_Chrome', n=8); ccyl(mw, pv+A*0.020+R*0.004, pv+A*0.031+R*0.006, 0.0050, 'M_Yellow', n=10)
    ph = math.radians(220); pp = pol(a_web(0.150), ph, 0.150); ccyl(mw, pp, pp+A*0.007, 0.0065, 'M_Chrome', n=6)
    ph = math.radians(180); tg = (R*(-math.sin(ph))+S*math.cos(ph)).normalized(); rd = (R*math.cos(ph)+S*math.sin(ph)).normalized()
    cbox(mw, pol(0.0845, ph, 0.189), (0.0018, 0.024, 0.006), 'M_Alu', axes=(A, tg, rd), rad=0.001)
    for sgn in (-1, 1): ccyl(mw, pol(0.0845, ph, 0.189)+tg*(sgn*0.017), pol(0.0880, ph, 0.189)+tg*(sgn*0.017), 0.0035, 'M_Chrome', n=8)
    ph = math.radians(200); tg = (R*(-math.sin(ph))+S*math.cos(ph)).normalized(); rd = (R*math.cos(ph)+S*math.sin(ph)).normalized()
    nrm_w = (A-rd*0.345).normalized()
    cbox(mw, pol(a_web(0.120)+0.0008, ph, 0.120), (0.0006, 0.010, 0.016), 'M_Label', axes=(nrm_w, tg, nrm_w.cross(tg)), rad=0.0004)
    # nine drive keys on the inner barrel + heat shield
    for k in range(9):
        ph = 2*math.pi*k/9; tg = (R*(-math.sin(ph))+S*math.cos(ph)).normalized(); rd = (R*math.cos(ph)+S*math.sin(ph)).normalized()
        cbox(mw, pol(-0.045, ph, 0.150), (0.035, 0.011, 0.0075), 'M_Wheel', axes=(A, tg, rd), rad=0.002)
    v, f = closed_revolve([(-0.080, 0.1525), (-0.006, 0.1525)], [(-0.080, 0.1505), (-0.006, 0.1505)], n=72, to_world=W); mw.add(v, f, 'M_Stainless')
    ow = build(mw, name_w, frame=obj_frame(C), parent=parent, sharp=40,
               motion="Wheel. Rotates about local X (axle). Static in the default pose.")
    mt = MB()
    v, f = closed_revolve(TYRE_OUT, [(-0.062, 0.1765), (0.062, 0.1765)], n=96, to_world=W); mt.add(v, f, 'M_Tire')
    build(mt, name_t, frame=obj_frame(C), parent=ow, sharp=50, motion="Tyre (child of the wheel).")
    return ow
o_wo = wheel("MLG_WheelOut_L", "MLG_TireOut_L", WHEEL_OUT, Vx, o_arm)
o_wi = wheel("MLG_WheelIn_L", "MLG_TireIn_L", WHEEL_IN, -Vx, o_arm)

# ---------------- carbon brakes (heat stack inside each wheel, pentagonal 5-piston housing towards the arm - p059)
mbk = MB()
for Cw, e in ((WHEEL_OUT, Vx), (WHEEL_IN, -Vx)):
    C, A, R, S = frame_axis(Cw, e)
    W = lambda a, ph, r, C=C, A=A, R=R, S=S: tuple(C+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
    a = -0.050
    for k in range(7):                                            # rotors (OD keyed to the wheel) / stators (ID keyed)
        ro, ri = (0.149, 0.084) if k % 2 == 0 else (0.140, 0.071)
        v, f = closed_revolve([(a, ro), (a+0.0092, ro)], [(a, ri), (a+0.0092, ri)], n=64, to_world=W); mbk.add(v, f, 'M_Carbon')
        a += 0.0102
    v, f = closed_revolve([(-0.057, 0.140), (-0.051, 0.140)], [(-0.057, 0.071), (-0.051, 0.071)], n=64, to_world=W); mbk.add(v, f, 'M_BrakeSteel')
    v, f = closed_revolve([(-0.060, 0.068), (0.030, 0.068)], [(-0.060, 0.050), (0.030, 0.050)], n=40, to_world=W); mbk.add(v, f, 'M_BrakeSteel')
    # housing: rounded pentagon prism (circumradius 0.085 + 0.034 corner radius), one corner up, flat bottom
    outl = []
    for k in range(5):
        tk = math.radians(90+72*k)
        for t in [tk-math.radians(36)+math.radians(72)*i/6 for i in range(7)]:
            outl.append((0.085*math.cos(tk)+0.034*math.cos(t), 0.085*math.sin(tk)+0.034*math.sin(t)))
    def hp(a, uv): return C+A*a+R*uv[0]+S*uv[1]
    n = len(outl); a0, a1 = -0.087, -0.058
    v = [tuple(hp(a0, p)) for p in outl]+[tuple(hp(a1, p)) for p in outl]
    f = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]+[tuple(reversed(range(n))), tuple(range(n, 2*n))]
    mbk.add(v, f, 'M_GearPaint', smooth=False)
    for k in range(5):                                            # piston housings (bosses) towards the arm
        tk = math.radians(90+72*k); c = hp(-0.087, (0.085*math.cos(tk), 0.085*math.sin(tk)))
        ccyl(mbk, c, c-A*0.026, 0.031, 'M_GearPaint', n=24)
        sphere(mbk, c-A*0.026, 0.024, 'M_GearPaint', n=16, m=6)
    for k in range(10):                                           # housing bolts
        t = math.radians(18+36*k); c = hp(-0.087, (0.056*math.cos(t), 0.056*math.sin(t)))
        ccyl(mbk, c, c-A*0.006, 0.0058, 'M_Chrome', n=6)
    for t in (126, 54):                                           # wear indicator pins
        c = hp(-0.087, (0.110*math.cos(math.radians(t)), 0.110*math.sin(math.radians(t))))
        ccyl(mbk, c+A*0.02, c-A*0.03, 0.0035, 'M_Chrome', n=8)
    cb = hp(-0.072, (0.0, -0.118)); cbox(mbk, cb, (0.016, 0.022, 0.016), 'M_GearPaint', axes=(A, S, R), rad=0.004)   # torque block
    for du, mn in ((-0.03, 'M_ConnRed'), (0.03, 'M_Chrome')):     # bleed valve (red cap) + inlet fitting, bottom corners
        c = hp(-0.112, (-0.075, du)); ccyl(mbk, c, c-R*0.018, 0.006, 'M_Chrome', n=6); ccyl(mbk, c-R*0.018, c-R*0.026, 0.0065, mn, n=10)
o_brk = build(mbk, "MLG_Brakes_L", frame=obj_frame(AXLE), parent=o_arm, sharp=35, motion="Brake assemblies (static on the arm).")

# ---------------- shock absorber (oleo-pneumatic, inverted: chrome rod up) - TMJ Fig. 12, photos p007/p009
U_SH = (SHOCK_TOP-SL).normalized(); L_SH = (SHOCK_TOP-SL).length
NAFT = (Vy-U_SH*Vy.dot(U_SH)).normalized()
def sp(d): return SL+U_SH*d
msc = MB()
ccyl(msc, SL-Vector((0.024, 0, 0)), SL+Vector((0.024, 0, 0)), 0.032, 'M_GearPaint', n=24)          # lower eye
ccyl(msc, SL-Vector((0.024, 0, 0)), SL+Vector((0.024, 0, 0)), 0.014, 'M_Chrome', n=12)
v, f = tube([SL+U_SH*0.012, sp(0.030), sp(0.045)], 0.030, n=24, radii=[0.030, 0.050, 0.060]); msc.add(v, f, 'M_GearPaint')
ccyl(msc, sp(0.045), sp(0.200), 0.060, 'M_GearPaint', n=40)                                          # cylinder
ccyl(msc, sp(0.200), sp(0.215), 0.063, 'M_GearPaint', n=12)                                          # gland nut
ccyl(msc, sp(0.060), sp(0.068), 0.0625, 'M_GearPaint', n=40)                                         # end band
TG = U_SH.cross(NAFT).normalized()
cbox(msc, sp(0.13)+NAFT*0.0605, (0.050, 0.026, 0.0008), 'M_Label', axes=(U_SH, TG, NAFT), rad=0.0005)
cbox(msc, sp(0.09)+NAFT*0.0605+TG*0.012, (0.012, 0.016, 0.0008), 'M_ConnRed', axes=(U_SH, TG, NAFT), rad=0.0005)
build(msc, "MLG_ShockCyl_L", frame=obj_frame(SL), parent=o_arm, sharp=40,
      motion="Shock absorber cylinder (child of the trailing arm). Aim local axis at the rod's upper eye (track-to) when the arm moves.")
msr = MB()
ccyl(msr, sp(0.10), SHOCK_TOP-U_SH*0.050, 0.045, 'M_Chrome', n=40)                                   # chrome piston rod
ccyl(msr, SHOCK_TOP-U_SH*0.072, SHOCK_TOP-U_SH*0.022, 0.052, 'M_GearPaint', n=32)                   # top head
ccyl(msr, SHOCK_TOP-Vector((0.030, 0, 0)), SHOCK_TOP+Vector((0.030, 0, 0)), 0.030, 'M_GearPaint', n=24)   # top eye
pv = SHOCK_TOP-U_SH*0.050+NAFT*0.050                                                                   # filling & charging valve
ccyl(msr, pv, pv+NAFT*0.014, 0.009, 'M_Chrome', n=6); ccyl(msr, pv+NAFT*0.014, pv+NAFT*0.024, 0.0075, 'M_ConnRed', n=10)
build(msr, "MLG_ShockRod_L", frame=obj_frame(SHOCK_TOP), parent=o_leg, sharp=40,
      motion="Shock absorber chrome rod + head (child of the leg). Telescopes into the cylinder as the trailing arm moves.")

# ---------------- side strut (A-frame upper brace with 2 downlock springs + downlock release actuator, lower brace)
U_M = (U_SS+U_SS2)/2; KN = U_M+(J_SS-U_M)*0.47
D_SS = (J_SS-U_M).normalized(); N_LK = D_SS.cross(Vy).normalized()      # lock side = up/outboard face (photo)
mbs = MB()
for u, dy in ((U_SS, -0.032), (U_SS2, 0.032)):
    kn_ = KN+Vector((0, dy, 0))
    v, f = sweep_rr([u+(kn_-u).normalized()*0.02, u.lerp(kn_, 0.5), kn_], [0.026, 0.022, 0.020], 0.016, up=N_LK, seg=3)
    mbs.add(v, f, 'M_GearPaint')
    ccyl(mbs, u-Vector((0, 0.014, 0)), u+Vector((0, 0.014, 0)), 0.024, 'M_GearPaint', n=20)
    ccyl(mbs, kn_-Vector((0, 0.012, 0)), kn_+Vector((0, 0.012, 0)), 0.026, 'M_GearPaint', n=20)       # knee fork ears
quad_plate(mbs, U_SS.lerp(KN, 0.18)+Vector((0, 0.03, 0)), U_SS2.lerp(KN, 0.18)-Vector((0, 0.03, 0)),
           U_SS2.lerp(KN, 0.62)-Vector((0, 0.02, 0)), U_SS.lerp(KN, 0.62)+Vector((0, 0.02, 0)), 0.007, 'M_GearPaint')
ccyl(mbs, KN-Vector((0, 0.046, 0)), KN+Vector((0, 0.046, 0)), 0.010, 'M_Chrome', n=12)               # knee pin
# lock-link crank pin near the knee (springs pull it over centre), springs and the release actuator
KC = KN-D_SS*0.035+N_LK*0.050
for u, dy in ((U_SS, 0.0), (U_SS2, 0.0)):
    top = u+(KN-u).normalized()*0.035+N_LK*0.040
    bot = KC+Vector((0, (u.y-U_M.y)*0.62, 0))
    helix(mbs, top+(bot-top).normalized()*0.02, bot-(bot-top).normalized()*0.02, 0.020, 0.0034, 24, 'M_Stainless', n_per=12)
    for p, q in ((top, top+(bot-top).normalized()*0.02), (bot, bot-(bot-top).normalized()*0.02)):
        ccyl(mbs, p, q, 0.006, 'M_Stainless', n=8)
a_top = U_M+(KN-U_M)*0.08+N_LK*0.036; a_bot = KC-D_SS*0.02
d_ = (a_bot-a_top); L_ = d_.length; d_.normalize()
ccyl(mbs, a_top+d_*0.015, a_top+d_*(0.62*L_), 0.020, 'M_GearPaint', n=20)                           # release actuator body
ccyl(mbs, a_top+d_*(0.62*L_), a_bot-d_*0.012, 0.0075, 'M_Chrome', n=12)
cbox(mbs, a_top+d_*(0.35*L_)+N_LK*0.0202, (0.020, 0.012, 0.0006), 'M_Label', axes=(d_, Vy, N_LK), rad=0.0004)
for p in (a_top, a_bot): ccyl(mbs, p-Vector((0, 0.010, 0)), p+Vector((0, 0.010, 0)), 0.010, 'M_GearPaint', n=12)
v, f = tube([a_top+d_*0.03+Vector((0, 0.022, 0.0)), a_top+Vector((0.0, 0.05, 0.06)), Vector((U_M.x-0.05, U_M.y+0.05, 1.70))], 0.0055, n=8)
mbs.add(v, f, 'M_Harness')
# downlock proximity sensors (2) on a bracket at the knee + cables with yellow tags up the brace (photo)
for dy in (-0.05, 0.05):
    ps = KN-D_SS*0.06+N_LK*0.030+Vector((0, dy, 0))
    cbox(mbs, ps, (0.012, 0.014, 0.010), 'M_GearPaint', axes=(D_SS, Vy, N_LK), rad=0.003)
    ccyl(mbs, ps+N_LK*0.008, ps+N_LK*0.034, 0.0095, 'M_Dark', n=12)
    pts = [ps+N_LK*0.034, ps+N_LK*0.06-D_SS*0.05, U_M.lerp(KN, 0.5)+N_LK*0.06+Vector((0, dy*0.8, 0)),
           U_M+N_LK*0.05+Vector((0, dy*1.2, 0.02)), Vector((U_M.x-0.03, U_M.y+dy*1.2, 1.69))]
    v, f = tube(pts, 0.0045, n=8); mbs.add(v, f, 'M_Harness')
    pc = catmull(pts, 6)
    for k in (3, 9, 15):
        i = min(k, len(pc)-2); dd_ = (pc[i+1]-pc[i-1]).normalized(); ccyl(mbs, pc[i]-dd_*0.004, pc[i]+dd_*0.004, 0.0065, 'M_Yellow', n=8)
o_ssu = build(mbs, "MLG_SideStrutUpper_L", frame=obj_frame(U_M), sharp=40,
              motion=("Side strut upper brace (A-frame) with the downlock springs and release actuator. Pivots about local Y "
                      "(upper hinge axis). Folds ~158 deg relative to the lower brace on retraction (TMJ: ~157 deg), knee moving up."))
mbs2 = MB()
v, f = tube([KN+D_SS*0.03, KN.lerp(J_SS, 0.5), J_SS-D_SS*0.03], 0.028, n=24, smooth=False); mbs2.add(v, f, 'M_GearPaint')
ccyl(mbs2, KN-Vector((0, 0.019, 0)), KN+Vector((0, 0.019, 0)), 0.024, 'M_GearPaint', n=20)
ccyl(mbs2, J_SS-Vector((0, 0.014, 0)), J_SS+Vector((0, 0.014, 0)), 0.022, 'M_GearPaint', n=20)
for p in (KN+D_SS*0.03, J_SS-D_SS*0.03):
    v, f = tube([p, p+(J_SS-KN).normalized()*(0.03 if p != J_SS-D_SS*0.03 else -0.03)], 0.032, n=24, smooth=False); mbs2.add(v, f, 'M_GearPaint')
# over-centre crank + lower secondary strut (FCOM p1) and the sensor target plate
KL = KN+D_SS*0.17+N_LK*0.030
for dy in (-0.022, 0.022):
    v, f = sweep_rr([KC+Vector((0, dy, 0)), KN+Vector((0, dy, 0))], 0.013, 0.006, up=Vy, seg=2); mbs2.add(v, f, 'M_GearPaint')
v, f = sweep_rr([KC, KC.lerp(KL, 0.5)+N_LK*0.006, KL], 0.014, 0.010, up=Vy, seg=3); mbs2.add(v, f, 'M_GearPaint')
ccyl(mbs2, KC-Vector((0, 0.040, 0)), KC+Vector((0, 0.040, 0)), 0.008, 'M_Chrome', n=10)
ccyl(mbs2, KL-Vector((0, 0.016, 0)), KL+Vector((0, 0.016, 0)), 0.011, 'M_GearPaint', n=12)
cbox(mbs2, KC-D_SS*0.035+N_LK*0.006, (0.018, 0.075, 0.003), 'M_Alu', axes=(D_SS, Vy, N_LK), rad=0.002)   # target plate
build(mbs2, "MLG_SideStrutLower_L", frame=obj_frame(J_SS), parent=o_leg, sharp=40,
      motion="Side strut lower brace + over-centre crank / secondary strut (child of the leg, pivots about local Y at the jacking adapter).")

# ---------------- MLG actuator (cylinder anchored on the bay structure, rod end on the leg below the pivot; pulls to retract)
D_AC = (Q_ACT-F_ACT).normalized(); L_AC = (Q_ACT-F_ACT).length
UPA = D_AC.cross(Vy).normalized()
if UPA.z < 0: UPA = -UPA
mac = MB()
ccyl(mac, F_ACT-Vector((0, 0.020, 0)), F_ACT+Vector((0, 0.020, 0)), 0.026, 'M_GearPaint', n=20)
v, f = tube([F_ACT+D_AC*0.012, F_ACT+D_AC*0.035], 0.03, n=24, smooth=False, radii=[0.026, 0.046]); mac.add(v, f, 'M_GearPaint')
ccyl(mac, F_ACT+D_AC*0.035, F_ACT+D_AC*0.270, 0.042, 'M_GearPaint', n=32)
for a0 in (0.035, 0.250):
    ccyl(mac, F_ACT+D_AC*a0, F_ACT+D_AC*(a0+0.022), 0.047, 'M_GearPaint', n=32)
ccyl(mac, F_ACT+D_AC*0.270, F_ACT+D_AC*0.284, 0.034, 'M_GearPaint', n=24)                           # gland
cbox(mac, F_ACT+D_AC*0.15+UPA*0.0425, (0.03, 0.02, 0.0008), 'M_Label', axes=(D_AC, D_AC.cross(UPA), UPA), rad=0.0005)
for a0, dy in ((0.055, 0.0), (0.245, 0.0)):                      # ports + braided hoses up to the roof
    pb = F_ACT+D_AC*a0+UPA*0.046
    cbox(mac, pb, (0.016, 0.016, 0.010), 'M_GearPaint', axes=(D_AC, D_AC.cross(UPA), UPA), rad=0.004)
    ccyl(mac, pb+UPA*0.008, pb+UPA*0.024, 0.008, 'M_Alu', n=6)
    v, f = tube([pb+UPA*0.024, pb+UPA*0.07+D_AC*0.03, Vector((F_ACT.x-0.10+a0*0.3, F_ACT.y-0.02-a0*0.4, ROOF_Z+0.02))], 0.0085, n=10)
    mac.add(v, f, 'M_Braid')
build(mac, "MLG_ActuatorCyl_L", frame=obj_frame(F_ACT), sharp=40,
      motion="MLG actuator cylinder. Pivots at the anchor (local origin); aim at the rod end on the leg (track-to).")
mar = MB()
ccyl(mar, F_ACT+D_AC*0.200, Q_ACT-D_AC*0.030, 0.024, 'M_Chrome', n=24)
ccyl(mar, Q_ACT-D_AC*0.045, Q_ACT-D_AC*0.016, 0.028, 'M_GearPaint', n=20)
ccyl(mar, Q_ACT-Vector((0, 0.016, 0)), Q_ACT+Vector((0, 0.016, 0)), 0.022, 'M_GearPaint', n=20)
build(mar, "MLG_ActuatorRod_L", frame=obj_frame(Q_ACT), parent=o_leg, sharp=40,
      motion=f"MLG actuator rod (child of the leg). Static length {L_AC:.3f} m (gear down); retracts on gear up.")

# ---------------- door actuating rod (leg lug -> main door bracket)
D_DR = (B_OPEN-A_ROD).normalized(); L_DR = (B_OPEN-A_ROD).length
mdr = MB()
ccyl(mdr, A_ROD+D_DR*0.020, B_OPEN-D_DR*0.020, 0.013, 'M_GearPaint', n=16)
ccyl(mdr, A_ROD+D_DR*(0.30*L_DR), A_ROD+D_DR*(0.70*L_DR), 0.019, 'M_GearPaint', n=20)
for t in (0.30, 0.70):
    ccyl(mdr, A_ROD+D_DR*(t*L_DR-0.008), A_ROD+D_DR*(t*L_DR+0.008), 0.016, 'M_Chrome', n=6)    # lock nuts
ccyl(mdr, A_ROD-Vector((0.011, 0, 0)), A_ROD+Vector((0.011, 0, 0)), 0.017, 'M_GearPaint', n=16)
ccyl(mdr, B_OPEN-Vector((0, 0.010, 0)), B_OPEN+Vector((0, 0.010, 0)), 0.016, 'M_GearPaint', n=16)
for p, q in ((A_ROD, A_ROD+D_DR*0.022), (B_OPEN, B_OPEN-D_DR*0.022)):
    v, f = tube([p, q], 0.013, n=16, smooth=False); mdr.add(v, f, 'M_GearPaint')
build(mdr, "MLG_DoorRod_L", frame=obj_frame(A_ROD), parent=o_leg, sharp=40,
      motion=f"Door actuating rod {L_DR:.3f} m (TMJ Fig. 13 item 5). Child of the leg; aim at the main door bracket lug (track-to).")

# =====================================================================================================
# 7. RH GEAR = MIRROR (BL -> -BL); then save
# =====================================================================================================
SMIR = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
R_OBJ = {}
def rname(n): return n[:-2]+"_R" if n.endswith("_L") else n+"_R"
for r in REG:
    mb = MB(); mb.v = [(-x, y, z) for (x, y, z) in r['mb'].v]; mb.f = [tuple(reversed(f)) for f in r['mb'].f]
    mb.m = list(r['mb'].m); mb.s = list(r['mb'].s)
    fr = SMIR @ r['frame'] @ SMIR if r['frame'] is not None else None
    o = mb.build(rname(r['name']), CR, frame=fr, recalc=r['recalc'], sharp=r['sharp'])
    if r['world'] is not None:
        o.matrix_world = SMIR @ r['world'] @ SMIR
        if fr is not None: o["closed_matrix"] = [float(v) for row in fr for v in row]
    if r['parent'] is not None:
        par = R_OBJ[rname(r['parent'])]; o.parent = par; o.matrix_parent_inverse = par.matrix_world.inverted()
    if r['motion']: o["open_motion"] = r['motion']+"  [RH gear: mirror image - rotation senses reversed]"
    R_OBJ[o.name] = o; made.append(o.name)
try:
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()
except Exception as ex:
    print("save failed", ex)
result = {"objects": len(made), "faces": 2*sum(len(r['mb'].f) for r in REG),
          "door_deg": {k: round(v, 1) if isinstance(v, float) else v for k, v in DOOR_INFO.items() if k.startswith('TH')},
          "rod_lug_z": round(A_ROD.z, 4), "keel_edge": round(KEEL_EDGE, 4), "roof_z": round(ROOF_Z, 4),
          "stow_tyres": [[round(c, 4) for c in t] for t in STOW_TYRES], "frame_depths": {str(k): v for k, v in FRAME_DEPTHS.items()}}
