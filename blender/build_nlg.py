# DO328JET  -  nose landing gear: bay cut-out, bay structure, front + rear doors with their linkages, detailed NLG.
# Run AFTER build_cuts.py (adds its own boolean "NLGBay" to FUS_Body).  Geometry + kinematics: nlg_geom.py.
# Default pose = gear DOWN, static on the ground: rear doors open, front doors closed (TMJ 2.3.4).
# Every moving part is its own object with its origin on its pivot; custom props: 'nlg_part' (key into
# nlg_geom.solve_pose), 'nlg_side' (L / R / C), 'ref_matrix' (mesh reference frame: posed matrix_world =
# delta @ ref_matrix) and 'open_motion' (text).
# nlg_pose.py poses the whole gear for any retraction angle / compression and can bake the MSFS animation.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\nlg_geom.py", encoding="utf-8").read())

PALETTE.update({
    'M_GearPaint': (0.70, 0.73, 0.75, 1), 'M_Chrome': (0.90, 0.91, 0.93, 1), 'M_Tire': (0.035, 0.035, 0.04, 1),
    'M_Wheel': (0.60, 0.63, 0.64, 1), 'M_Bronze': (0.62, 0.47, 0.24, 1), 'M_BayPrimer': (0.80, 0.74, 0.58, 1),
    'M_BayWhite': (0.86, 0.86, 0.84, 1), 'M_HubCap': (0.08, 0.08, 0.09, 1), 'M_Blockout': (0.82, 0.83, 0.86, 1),
    'M_LampGlass': (0.85, 0.90, 0.95, 1), 'M_Reflector': (0.93, 0.93, 0.95, 1), 'M_Orange': (0.90, 0.45, 0.08, 1),
    'M_GreaseCap': (0.88, 0.80, 0.35, 1)})
C_GEAR = get_coll("EXT_Gear")
CN = coll("EXT_NLG", C_GEAR); CNR = coll("EXT_NLG_R", C_GEAR)
clear_coll(CN); clear_coll(CNR)
for _n in ('GEAR_NLG_Wheel', 'GEAR_NLG_Axle', 'GEAR_NLG_Leg', 'GEAR_NLG_Fork', 'GEAR_NLG_DragStrut', 'GEAR_NLG_Door'):
    _o = bpy.data.objects.get(_n)
    if _o: bpy.data.objects.remove(_o, do_unlink=True)          # v2 blockout replaced
C_CUTTERS = bpy.data.collections["CUTTERS"]
C_CUTNLG = coll("CUT_NLGBay", C_CUTTERS); clear_coll(C_CUTNLG)
made = []
Vx = Vector((1, 0, 0)); Vy = Vector((0, 1, 0)); Vz = Vector((0, 0, 1))

# =====================================================================================================
# 0. HELPERS (same conventions as build_mlg.py)
# =====================================================================================================
def axW(origin, axis, ref):
    O = Vector(origin); A = Vector(axis).normalized(); R = (Vector(ref)-A*Vector(ref).dot(A)).normalized(); S = A.cross(R)
    return lambda a, ph, r: tuple(O+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
def sweep_rr(points, hw, hh, up, p=4.0, n=24, seg=5, caps=True, smooth=True):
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
        Tg = (pts[min(i+1, m-1)]-pts[max(i-1, 0)]).normalized()
        u = Vector(up)
        if abs(Tg.dot(u.normalized())) > 0.98: u = Vector((0, 0, 1)) if abs(Tg.z) < 0.9 else Vector((0, 1, 0))
        B = Tg.cross(u).normalized(); N = B.cross(Tg).normalized()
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
def lug(mb, c, pin_axis, toward, r_eye, t, mname, length=None, r_pin=None, pin_len=None):
    """single eye lug: boss (radius r_eye, thickness t along pin_axis) + a tapered web back toward 'toward'"""
    C = Vector(c); A = Vector(pin_axis).normalized(); D = (Vector(toward)-C); L = length or D.length; D = D.normalized()
    ccyl(mb, C-A*(t/2), C+A*(t/2), r_eye, mname, n=20)
    H = A.cross(D).normalized()
    v, f = sweep_rr([C+D*(r_eye*0.6), C+D*L], [r_eye*0.85, r_eye*1.1], t/2, up=A, p=6, n=16, smooth=False)
    mb.add(v, f, mname)
    if r_pin: ccyl(mb, C-A*(pin_len/2), C+A*(pin_len/2), r_pin, 'M_Chrome', n=12)
def clevis(mb, c, pin_axis, toward, gap, ear_t, r_eye, mname, length=None, r_pin=None):
    """two ears either side of a pin (pin along pin_axis) with webs back toward 'toward'"""
    A = Vector(pin_axis).normalized(); C = Vector(c)
    for sg in (-1, 1):
        cc = C+A*(sg*(gap/2+ear_t/2)); lug(mb, cc, A, Vector(toward)+A*(sg*(gap/2+ear_t/2)), r_eye, ear_t, mname, length)
    if r_pin: ccyl(mb, C-A*(gap/2+ear_t+0.005), C+A*(gap/2+ear_t+0.005), r_pin, 'M_Chrome', n=12)
def obj_frame(origin, xaxis=None, yaxis=None):
    if xaxis is None and yaxis is None: return Matrix.Translation(Vector(origin))
    if yaxis is None: yaxis = Vector((0, 1, 0)) if abs(Vector(xaxis).normalized().dot(Vector((0, 1, 0)))) < 0.9 else Vector((0, 0, 1))
    X = Vector(xaxis).normalized() if xaxis is not None else Vector(yaxis).cross(Vector((0, 0, 1))).normalized()
    Y = (Vector(yaxis)-X*Vector(yaxis).dot(X)).normalized(); Z = X.cross(Y)
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(origin); return M
def quad_in(mb, q, ref, mname, smooth=False):
    P = [Vector(p) for p in q]; n = (P[1]-P[0]).cross(P[2]-P[0])
    if len(P) > 3 and n.length < 1e-12: n = (P[2]-P[0]).cross(P[3]-P[0])
    c = sum(P, Vector())/len(P)
    if n.dot(Vector(ref)-c) < 0: P = list(reversed(P))
    mb.add([tuple(p) for p in P], [tuple(range(len(P)))], mname, smooth=smooth)
def ray_poly(c, th, poly):
    dx, dy = math.cos(th), math.sin(th); best = None
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i+1) % len(poly)]
        ex, ey = x2-x1, y2-y1; den = dx*ey-dy*ex
        if abs(den) < 1e-14: continue
        t = ((x1-c[0])*ey-(y1-c[1])*ex)/den; u = ((x1-c[0])*dy-(y1-c[1])*dx)/den
        if t > 1e-9 and -1e-9 <= u <= 1+1e-9 and (best is None or t < best): best = t
    return (c[0]+best*dx, c[1]+best*dy)
def holed_plate(mb, outer, holes, O, U, Vv, N, t, mname, nray=40):
    """closed plate (thickness t along N, centred) with one hole: outer / hole are 2D polygons in (U, Vv) about O;
       meshed with rays from the hole centre (region must be star-shaped from it). holes = (centre2d, poly2d)"""
    c, hole = holes
    rays = [2*math.pi*(k+0.5)/nray for k in range(nray)]
    hp = [ray_poly(c, a, hole) for a in rays]; op = [ray_poly(c, a, outer) for a in rays]
    def W(p, s): return tuple(O+U*p[0]+Vv*p[1]+N*(s*t/2))
    v = []; f = []
    for s in (1, -1):
        for k in range(nray):
            v += [W(hp[k], s), W(op[k], s)]
    n2 = 2*nray
    for k in range(nray):
        k2 = (k+1) % nray
        f.append((2*k, 2*k2, 2*k2+1, 2*k+1)); f.append((n2+2*k, n2+2*k+1, n2+2*k2+1, n2+2*k2))
        f.append((2*k+1, 2*k2+1, n2+2*k2+1, n2+2*k+1)); f.append((2*k, n2+2*k, n2+2*k2, 2*k2))
    mb.add(v, f, mname, smooth=False)
def oval(cx, cy, a, b, n=24, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    return [(cx+a*math.cos(2*math.pi*k/n)*cr-b*math.sin(2*math.pi*k/n)*sr,
             cy+a*math.cos(2*math.pi*k/n)*sr+b*math.sin(2*math.pi*k/n)*cr) for k in range(n)]

REG = []          # LH-side objects mirrored to the RH side at the end
NFACE = [0]
POSE_OBJS = []    # (object, part key, side)
def build(mb, name, frame=None, parent=None, part=None, motion=None, side='C', sharp=35, coll_=None, world=None):
    o = mb.build(name, coll_ or CN, frame=frame, recalc=True, sharp=sharp)
    NFACE[0] += len(mb.f)*(2 if side == 'L' else 1)
    if world is not None: o.matrix_world = world
    if parent is not None:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    if motion: o["open_motion"] = motion
    if part: o["nlg_part"] = part
    o["nlg_side"] = side
    ref = frame if frame is not None else Matrix.Identity(4)
    o["ref_matrix"] = [float(v) for row in ref for v in row]     # mesh reference pose: posed world = delta @ ref
    made.append(o.name); POSE_OBJS.append((o, part, side))
    if side == 'L':
        REG.append(dict(mb=mb, name=name, frame=frame, world=world, parent=parent.name if parent is not None else None,
                        part=part, motion=motion, sharp=sharp))
    return o

# =====================================================================================================
# 1. BAY CUT-OUT (live boolean on FUS_Body: opening |BL| < 0.300, STA 2.000 - 3.785)
# =====================================================================================================
_cut = MB()
_v, _f = rbox(Vector((0.0, 0.5*(BAY_Y0+BAY_Y1), 1.45)), (OPEN_HW, 0.5*(BAY_Y1-BAY_Y0), 0.45), r=0.0, seg=0)
_cut.add(_v, _f, 'M_BayPrimer', smooth=False)
_co = _cut.build("CUT_NLGBay", C_CUTNLG, sharp=0); _co.display_type = 'WIRE'; _co.hide_render = True
C_CUTNLG.hide_render = True
def add_bay_boolean(obname, solver):
    ob = bpy.data.objects.get(obname)
    if ob is None: return
    for m in list(ob.modifiers):
        if m.name == "NLGBay": ob.modifiers.remove(m)
    b = ob.modifiers.new("NLGBay", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = solver
    b.operand_type = 'COLLECTION'; b.collection = C_CUTNLG
add_bay_boolean("FUS_Body", 'MANIFOLD')

# =====================================================================================================
# 2. BAY STRUCTURE (static): side walls, roof, end walls, frames, sill beams, trunnion / pintle fittings, uplock,
#    hinge fittings, split-lever mounts, plumbing + wiring.  Primer finish (TMJ Fig. 14 photos).
# =====================================================================================================
WT = 0.006
ZIN = lambda x, y: skin_z(x, y)+0.0205                       # skin inner surface (20 mm solidify)
def ys_bay(y0, y1, step=0.04):
    ys = [y0]+[r[0] for r in ROOF if y0 < r[0] < y1]+[y0+(y1-y0)*k/int((y1-y0)/step+1) for k in range(1, int((y1-y0)/step+1))]+[y1]
    return sorted(set(round(y, 5) for y in ys))
mbb = MB()
YB0, YB1 = BAY_Y0-0.002, BAY_Y1+0.002
ysb = ys_bay(YB0, YB1)
for sx in (1, -1):                                             # side walls (inner face at |x| = WALL_X)
    v, f = shell_patch(lambda y, t: (sx*WALL_X, y, skin_z(WALL_X, y)+0.010+(roof_z(y)-skin_z(WALL_X, y)-0.010)*t),
                       lambda y, t: (sx*(WALL_X+WT), y, skin_z(WALL_X, y)+0.010+(roof_z(y)-skin_z(WALL_X, y)-0.010)*t),
                       ysb, [0.0, 0.5, 1.0])
    mbb.add(v, f, 'M_BayPrimer', smooth=False)
xs_r = [-(WALL_X+WT)+(2*(WALL_X+WT))*k/16 for k in range(17)]
v, f = shell_patch(lambda y, x: (x, y, roof_z(y)), lambda y, x: (x, y, roof_z(y)+WT), ys_bay(YB0-WT, YB1+WT), xs_r)
mbb.add(v, f, 'M_BayPrimer', smooth=False)                   # roof (= underside of the flight-deck floor structure)
xs_e = [-WALL_X+2*WALL_X*k/24 for k in range(25)]
for ye, d in ((YB0, -1), (YB1, 1)):                            # forward / aft walls (Fr 1 area / Fr 8)
    v, f = shell_patch(lambda x, t: (x, ye, skin_z(x, ye)+0.008+(roof_z(ye)-skin_z(x, ye)-0.008)*t),
                       lambda x, t: (x, ye+d*WT, skin_z(x, ye)+0.008+(roof_z(ye)-skin_z(x, ye)-0.008)*t), xs_e, [0.0, 0.5, 1.0])
    mbb.add(v, f, 'M_BayPrimer', smooth=False)
# frames: Z-section stiffeners on the walls + roof beams at the fuselage frame stations inside the bay
for yf in FRAMES:
    if not (BAY_Y0+0.03 < yf < BAY_Y1-0.03): continue
    zr = roof_z(yf)
    for sx in (1, -1):
        z0 = skin_z(WALL_X, yf)+0.035; h = zr-z0
        cbox(mbb, (sx*(WALL_X-0.011), yf, z0+h/2), (0.011, 0.0016, h/2), 'M_BayPrimer', rad=0.0008)
        cbox(mbb, (sx*(WALL_X-0.0225), yf+0.008, z0+h/2), (0.0016, 0.0095, h/2), 'M_BayPrimer', rad=0.0008)
        cbox(mbb, (sx*(WALL_X-0.004), yf-0.010, z0+h/2), (0.004, 0.006, h/2), 'M_BayPrimer', rad=0.0008)   # attach angle
    cbox(mbb, (0.0, yf, zr-0.014), (WALL_X-0.002, 0.0016, 0.014), 'M_BayPrimer', rad=0.0008)
    cbox(mbb, (0.0, yf+0.008, zr-0.0285), (WALL_X-0.024, 0.0095, 0.0016), 'M_BayPrimer', rad=0.0008)
# horizontal stringer on each wall (mid height) + roof longerons
for sx in (1, -1):
    pts = [Vector((sx*(WALL_X-0.009), y, 0.5*(skin_z(WALL_X, y)+roof_z(y)))) for y in ys_bay(BAY_Y0+0.01, BAY_Y1-0.01, 0.1)]
    v, f = sweep_rr(pts, 0.009, 0.006, up=Vector((0, 0, 1)), p=8, n=12, smooth=False); mbb.add(v, f, 'M_BayPrimer')
    pts = [Vector((sx*0.20, y, roof_z(y)-0.008)) for y in ys_bay(BAY_Y0+0.01, BAY_Y1-0.01, 0.1)]
    v, f = sweep_rr(pts, 0.010, 0.008, up=Vector((0, 0, 1)), p=8, n=12, smooth=False); mbb.add(v, f, 'M_BayPrimer')
# sill beams (door hinge longerons) on the skin inside the opening edge
for sx in (1, -1):
    pts = [Vector((sx*0.3185, y, ZIN(0.3185, y)+0.016)) for y in ys_bay(BAY_Y0+0.004, BAY_Y1-0.004, 0.06)]
    v, f = sweep_rr(pts, 0.0155, 0.016, up=Vector((0, 0, 1)), p=10, n=16, smooth=False); mbb.add(v, f, 'M_BayPrimer')
o_bay = build(mbb, "NLG_Bay", sharp=30)

mbf = MB()                                                       # fittings (gear paint / primer + fasteners)
def wall_fitting(c, r_boss, plate_half, nbolt=6):
    for sx in (1, -1):
        C = Vector((sx*WALL_X, c.y, c.z))
        cbox(mbf, C+Vector((-sx*0.006, 0, 0)), (0.006, plate_half[0], plate_half[1]), 'M_GearPaint', rad=0.003)
        ccyl(mbf, C+Vector((-sx*0.012, 0, 0)), C+Vector((-sx*0.040, 0, 0)), r_boss, 'M_GearPaint', n=28)
        ccyl(mbf, C+Vector((-sx*0.040, 0, 0)), C+Vector((-sx*0.044, 0, 0)), r_boss*0.62, 'M_Chrome', n=20)   # bush
        for k in range(nbolt):
            a = 2*math.pi*(k+0.5)/nbolt; bc = C+Vector((-sx*0.012, plate_half[0]*0.78*math.cos(a), plate_half[1]*0.78*math.sin(a)))
            ccyl(mbf, bc, bc+Vector((-sx*0.006, 0, 0)), 0.0058, 'M_Chrome', n=6)
wall_fitting(T, 0.050, (0.085, 0.080), 8)                       # trunnion bearings
wall_fitting(P_DS, 0.038, (0.060, 0.055), 6)                     # drag strut pintle fittings
# uplock (Fig. 25): box hung from the roof, hook around the stowed uplock roller, release actuator, proximity sensor
RL = leg_M(RETRACT_DEG) @ UPLOCK_ROLLER
UB = Vector((0.0, RL.y-0.010, RL.z+0.085))
cbox(mbf, UB, (0.045, 0.065, 0.045), 'M_GearPaint', rad=0.008)
cbox(mbf, UB+Vector((0, 0.03, 0.055)), (0.06, 0.09, 0.008), 'M_GearPaint', rad=0.003)
for sx in (1, -1):
    for sy in (1, -1):
        p = UB+Vector((sx*0.045, sy*0.07, 0.06)); ccyl(mbf, p, Vector((p.x*1.6, p.y+sy*0.03, roof_z(p.y))), 0.008, 'M_GearPaint', n=8)
hook = [UB+Vector((0.0, 0.040, -0.040)), RL+Vector((0.0, 0.032, 0.012)), RL+Vector((0.0, 0.020, -0.026)), RL+Vector((0.0, -0.012, -0.030))]
for dx in (-0.016, 0.016):
    v, f = sweep_rr([h+Vector((dx, 0, 0)) for h in hook], 0.004, 0.012, up=Vector((1, 0, 0)), p=6, n=12, seg=4); mbf.add(v, f, 'M_GearPaint')
ccyl(mbf, UB+Vector((0.045, -0.02, 0.0)), UB+Vector((0.105, -0.02, 0.0)), 0.016, 'M_GearPaint', n=16)   # release actuator
ccyl(mbf, UB+Vector((-0.045, 0.02, -0.02)), UB+Vector((-0.075, 0.02, -0.02)), 0.0095, 'M_Dark', n=12)   # prox sensor
v, f = tube([UB+Vector((-0.075, 0.02, -0.02)), UB+Vector((-0.12, 0.05, 0.03)), Vector((-0.20, UB.y+0.12, roof_z(UB.y+0.12)-0.012))], 0.0045, n=8)
mbf.add(v, f, 'M_Harness')
# door hinge fittings on the sill beams (front: swan-neck hinge brackets, rear: plain hinge brackets)
for yh in FD_HINGES+RD_HINGES:
    H = hinge_pt(yh)
    for sx in (1, -1):
        Hs = Vector((sx*H.x, H.y, H.z))
        for dy in (-0.019, 0.019):
            cbox(mbf, Hs+Vector((sx*0.002, dy, 0.012)), (0.010, 0.0035, 0.022), 'M_GearPaint', rad=0.002)
        ccyl(mbf, Hs+Vector((0, -0.026, 0)), Hs+Vector((0, 0.026, 0)), 0.0045, 'M_Chrome', n=8)
# split lever mounting plates + pivot bosses on the side walls
for sx in (1, -1):
    Qs = Vector((sx*Q_SL.x, Q_SL.y, Q_SL.z))
    cbox(mbf, Vector((sx*(WALL_X-0.004), Q_SL.y, Q_SL.z)), (0.004, 0.05, 0.045), 'M_GearPaint', rad=0.002)
    ccyl(mbf, Vector((sx*(WALL_X-0.008), Q_SL.y, Q_SL.z)), Qs+Vector((sx*0.014, 0, 0)), 0.016, 'M_GearPaint', n=16)
    for k in range(4):
        a = math.pi/4+k*math.pi/2; bc = Vector((sx*(WALL_X-0.008), Q_SL.y+0.035*math.cos(a), Q_SL.z+0.032*math.sin(a)))
        ccyl(mbf, bc, bc+Vector((-sx*0.004, 0, 0)), 0.004, 'M_Chrome', n=6)
o_fit = build(mbf, "NLG_BayFittings", sharp=35)

# plumbing / wiring in the bay (static): hydraulic pressure + return lines from the aft wall along the LH roof edge
# to swivel fittings at the trunnion (steering, downlock) and at the pintle (NLG actuator); harnesses on the RH side
mbp = MB()
def bay_run(pts, r, mname, clamps=()):
    v, f = tube(pts, r, n=10); mbp.add(v, f, mname)
    for p in clamps:
        ccyl(mbp, p+Vector((0, -0.006, 0)), p+Vector((0, 0.006, 0)), r+0.004, 'M_GearPaint', n=10)
for k, dz in enumerate((0.0, 0.026)):
    zt = roof_z(3.70)-0.030-dz
    p0 = Vector((WALL_X-0.030-0.022*k, BAY_Y1+0.002, zt)); pT = Vector((WALL_X-0.045-0.020*k, T.y+0.10, T.z+0.07-dz))
    pts = [p0, Vector((p0.x, 3.60, zt)), pT+Vector((0, 0.04, 0.02)), Vector((WALL_X-0.045-0.020*k, T.y+0.035, T.z+0.035-dz*0.5))]
    bay_run(pts, 0.0055, 'M_Stainless', clamps=[Vector((p0.x, 3.68, zt))])
    pts2 = [Vector((p0.x, 3.60, zt)), Vector((p0.x-0.01, 3.30, roof_z(3.30)-0.03-dz)), Vector((p0.x-0.02, 3.00, roof_z(3.00)-0.03-dz)),
            Vector((WALL_X-0.05-0.02*k, P_DS.y+0.08, P_DS.z+0.06-dz)), Vector((WALL_X-0.05-0.02*k, P_DS.y+0.03, P_DS.z+0.03-dz*0.5))]
    bay_run(pts2, 0.0050, 'M_Stainless', clamps=[Vector((p0.x-0.01, 3.30, roof_z(3.30)-0.03-dz))])
for k in range(2):
    zt = roof_z(3.70)-0.035-0.022*k
    pts = [Vector((-(WALL_X-0.03), BAY_Y1+0.002, zt)), Vector((-(WALL_X-0.03), 3.55, zt)),
           Vector((-(WALL_X-0.05), T.y+0.08, T.z+0.06)), Vector((-(WALL_X-0.06), T.y+0.03, T.z+0.03))]
    bay_run(pts, 0.0065 if k == 0 else 0.0045, 'M_Harness', clamps=[Vector((-(WALL_X-0.03), 3.62, zt))])
o_plb = build(mbp, "NLG_BayPlumbing", sharp=40)

# =====================================================================================================
# 3. DOORS (LH built, RH = mirror).  Closed they are the fuselage skin over |BL| 0.0015-0.2985.
#    Front doors: closed on the ground, opened ~95 deg by the split lever mid-swing.  Rear doors: open on the ground,
#    closed by the actuating rod from the leg.  Origins on the hinge axis, local X = hinge axis (forward).
# =====================================================================================================
DX0, DX1 = 0.0015, OPEN_HW-0.0015
def door_skin(mb, y0, y1, ny):
    us = [y0+(y1-y0)*k/ny for k in range(ny+1)]; vs = [DX0+(DX1-DX0)*k/14 for k in range(15)]
    v, f = shell_patch(lambda y, x: tuple(skin_pt(x, y, 0.0)), lambda y, x: tuple(skin_pt(x, y, -DOOR_T)), us, vs)
    nq = (len(us)-1)*(len(vs)-1)
    ms = [('M_Blockout' if i % 2 == 0 else 'M_BayWhite') if i < 2*nq else 'M_BayWhite' for i in range(len(f))]
    mb.add(v, f, ms)
def door_rib_x(mb, y, x0, x1, depth, w=0.010, n=10):
    """transverse rib on the door inner face at station y"""
    v, f = shell_patch(lambda u, k: tuple(skin_pt(x0+(x1-x0)*k/n, y+u, -DOOR_T+0.001)),
                       lambda u, k: tuple(skin_pt(x0+(x1-x0)*k/n, y+u, -DOOR_T-depth)), [-w/2, w/2], list(range(n+1)))
    mb.add(v, f, 'M_BayWhite')
def door_rib_y(mb, x, y0, y1, depth, w=0.010, n=16):
    v, f = shell_patch(lambda yy, d: tuple(skin_pt(x+d, yy, -DOOR_T+0.001)), lambda yy, d: tuple(skin_pt(x+d, yy, -DOOR_T-depth)),
                       [y0+(y1-y0)*k/n for k in range(n+1)], [-w/2, w/2])
    mb.add(v, f, 'M_BayWhite')
def door_frame(mb, y0, y1, depth=0.022, ribs=()):
    door_rib_y(mb, DX0+0.008, y0+0.004, y1-0.004, depth, 0.012)          # free-edge member
    door_rib_y(mb, DX1-0.010, y0+0.004, y1-0.004, depth+0.004, 0.016)    # hinge-edge member
    door_rib_y(mb, 0.5*(DX0+DX1), y0+0.012, y1-0.012, depth*0.7, 0.008)
    for y in (y0+0.008, y1-0.008)+tuple(ribs):
        door_rib_x(mb, y, DX0+0.004, DX1-0.004, depth, 0.010 if y in (y0+0.008, y1-0.008) else 0.008)
def hinge_arm(mb, yh, ax, swan, mname='M_GearPaint'):
    """door hinge arm from the inner face to the hinge axis (eye boss on the axis)"""
    H = hinge_pt(yh); xb = 0.205
    b0 = skin_pt(xb, yh, -DOOR_T)
    if swan:   # gooseneck: rises inboard of the edge then hooks outboard / down onto the axis
        pts = [b0+Vector((0, 0, -0.002)), skin_pt(xb+0.004, yh, -DOOR_T-0.040), skin_pt(0.245, yh, -DOOR_T-0.066),
               Vector((0.292, yh, H.z+0.030)), Vector((H.x-0.002, yh, H.z+0.004))]
    else:
        pts = [b0+Vector((0, 0, -0.002)), skin_pt(0.235, yh, -DOOR_T-0.030), Vector((0.285, yh, H.z+0.012)), Vector((H.x-0.004, yh, H.z+0.002))]
    v, f = sweep_rr(pts, 0.0085, 0.010, up=Vector((0, 1, 0)), p=5, n=14, seg=5); mb.add(v, f, mname)
    d = (ax[1]-ax[0]).normalized()
    ccyl(mb, H-d*0.014, H+d*0.014, 0.0115, mname, n=16); ccyl(mb, H-d*0.019, H+d*0.019, 0.0045, 'M_Chrome', n=8)
    n_ = skin_n(xb, yh)
    cbox(mb, b0-n_*0.003, (0.022, 0.016, 0.003), mname, axes=(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), rad=0.002)
def fitting_to(mb, base_x, base_y, top, mname='M_GearPaint', half_y=0.016):
    """tapered bracket from the door inner face (base) up to a lug at 'top' (pin along X)"""
    b = skin_pt(base_x, base_y, -DOOR_T); top = Vector(top)
    cbox(mb, b+Vector((0, 0, 0.003)), (0.020, half_y+0.008, 0.003), mname, rad=0.002)
    for dy in (-half_y*0.6, half_y*0.6):
        v, f = sweep_rr([b+Vector((0, dy, 0.002)), top+Vector((0, dy*0.5, 0))], [0.016, 0.009], 0.0035, up=Vector((0, 1, 0)), p=6, n=12, smooth=False)
        mb.add(v, f, mname)
    ccyl(mb, top-Vector((0, 0.012, 0)), top+Vector((0, 0.012, 0)), 0.010, mname, n=14)
# ---- front door LH
mfd = MB()
door_skin(mfd, FD_Y0, FD_Y1, 34)
door_frame(mfd, FD_Y0, FD_Y1, ribs=FD_HINGES+[2.45, _G_Y])
for yh in FD_HINGES: hinge_arm(mfd, yh, FD_AX, True)
fitting_to(mfd, 0.245, _G_Y, G_FIT)                                     # front door actuating fitting (Fig. 16 item 10)
d_fd = (FD_AX[1]-FD_AX[0]).normalized()
FR_FD = obj_frame(FD_AX[0], xaxis=d_fd)
o_fdL = build(mfd, "NLG_FrontDoor_L", frame=FR_FD, part='front_door', side='L', sharp=40,
              motion="NLG front door. Rotates about local X (hinge axis, swan-neck hinges): closed on the ground and with "
                     "the gear up; opens to ~95 deg at mid-swing (split lever dead point, gear ~49 deg) - see nlg_pose.py.")
o_fdL["closed_matrix"] = [float(v) for row in FR_FD for v in row]
# ---- rear door LH (open in the default pose)
mrd = MB()
door_skin(mrd, RD_Y0, RD_Y1, 26)
door_frame(mrd, RD_Y0, RD_Y1, ribs=RD_HINGES+[3.40])
for yh in RD_HINGES: hinge_arm(mrd, yh, RD_AX, False)
fitting_to(mrd, 0.245, RR_DOOR.y, RR_DOOR)                                # rear door actuating fitting (Fig. 16 item 14)
# tow limit marking (TMJ 2.4.6: painted on the aft NLG doors) near the free edge, mid door
for k in range(5):
    y = 3.36+0.012*k; cbox(mrd, skin_pt(0.018, y, 0.0004), (0.016, 0.004, 0.0006), 'M_ConnRed', rad=0.0003)
d_rd = (RD_AX[1]-RD_AX[0]).normalized()
FR_RD = obj_frame(RD_AX[0], xaxis=d_rd)
o_rdL = build(mrd, "NLG_RearDoor_L", frame=FR_RD, part='rear_door', side='L', sharp=40,
              world=about_axis(RD_AX, RD_OPEN_DEG) @ FR_RD,
              motion=f"NLG rear door. Rotates about local X (hinge axis): open {RD_OPEN_DEG:.1f} deg on the ground (default "
                     f"pose), closed by the actuating rod from the leg as the gear retracts.")
o_rdL["closed_matrix"] = [float(v) for row in FR_RD for v in row]

# =====================================================================================================
# 4. LEG (fixed part of the strut: trunnion beam + upper housing, lugs, steering actuator, manifold, WOW sensors,
#    taxi lights, uplock roller, plumbing).  FCOM p3, TMJ Fig. 8/9/14/25/68.  Pivots about local X at the trunnion.
# =====================================================================================================
UP = -U_D                                             # up the strut
def Y2(u, v, w=0.0): return T+Vx*u+UP*v+N_AFT*w       # yoke plane coords: u = BL, v = up the strut from T, w = aft
def clip_band(poly, vmin, vmax):
    def clip(P, keep, vline):
        out = []
        for i in range(len(P)):
            a, b = P[i], P[(i+1) % len(P)]; ia, ib = keep(a), keep(b)
            if ia: out.append(a)
            if ia != ib:
                t = (vline-a[1])/(b[1]-a[1]); out.append((a[0]+t*(b[0]-a[0]), vline))
        return out
    return clip(clip(poly, lambda p: p[1] >= vmin, vmin), lambda p: p[1] <= vmax, vmax)
mlg_ = MB()
# ---- leg head: trunnion cross-beam with flanged end bosses + pins into the side-wall bearings (Fig. 25), forged head
#      block around the trunnion (FCOM p3 square boss) and gussets down to the strut housing
for su in (1, -1):
    ccyl(mlg_, T+Vx*(su*0.060), T+Vx*(su*0.218), 0.036, 'M_GearPaint', n=28)
    ccyl(mlg_, T+Vx*(su*0.218), T+Vx*(su*0.286), 0.046, 'M_GearPaint', n=28)
    ccyl(mlg_, T+Vx*(su*0.222), T+Vx*(su*0.232), 0.060, 'M_GearPaint', n=32)
    for k in range(6):
        a_ = 2*math.pi*(k+0.5)/6; bp = T+Vx*(su*0.232)+(N_AFT*math.cos(a_)+UP*math.sin(a_))*0.052
        ccyl(mlg_, bp, bp+Vx*(su*0.006), 0.0055, 'M_Chrome', n=6)
    ccyl(mlg_, T+Vx*(su*0.200), T+Vx*(su*(WALL_X-0.004)), 0.026, 'M_Chrome', n=20)
    ccyl(mlg_, T+Vx*(su*0.286), T+Vx*(su*0.292), 0.032, 'M_GearPaint', n=16)            # retaining nut
    v, f = sweep_rr([T+Vx*(su*0.150)-UP*0.010, sp(0.120, x=su*0.045)], [0.022, 0.030], 0.009, up=N_AFT, p=6, n=12, smooth=False)
    mlg_.add(v, f, 'M_GearPaint')
cbox(mlg_, T+UP*0.004, (0.080, 0.056, 0.082), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.016)
# ---- upper housing (shock strut cylinder) + top cap, filling & charging valve (FCOM p3: top, aft)
ccyl(mlg_, sp(S_CYL_TOP), sp(S_GLAND-0.012), R_CYL, 'M_GearPaint', n=40)
v, f = revolve([(0.0, R_CYL), (0.012, R_CYL*0.92), (0.022, R_CYL*0.62), (0.026, 0.0)], n=40, cap0=False,
               to_world=axW(sp(S_CYL_TOP), UP, N_AFT)); mlg_.add(v, f, 'M_GearPaint')
for s_b in (0.05, 0.30):
    ccyl(mlg_, sp(s_b-0.008), sp(s_b+0.008), R_CYL+0.004, 'M_GearPaint', n=40)       # forging bands
ccyl(mlg_, sp(S_GLAND-0.014), sp(S_GLAND+0.008), R_CYL+0.005, 'M_GearPaint', n=40)  # gland nut
for k in range(8):
    a = 2*math.pi*k/8; p = sp(S_GLAND-0.003)+(Vx*math.cos(a)+N_AFT*math.sin(a))*(R_CYL+0.005)
    cbox(mlg_, p, (0.004, 0.004, 0.009), 'M_GearPaint', axes=(Vx*math.cos(a)+N_AFT*math.sin(a), Vx*-math.sin(a)+N_AFT*math.cos(a), UP), rad=0.001)
pv = sp(S_CYL_TOP+0.012, aft=0.040)
ccyl(mlg_, pv, pv+UP*0.028, 0.010, 'M_Chrome', n=8); ccyl(mlg_, pv+UP*0.028, pv+UP*0.040, 0.0085, 'M_ConnRed', n=10)
cbox(mlg_, sp(0.16, aft=R_CYL+0.0006), (0.0006, 0.022, 0.035), 'M_Label', axes=(N_AFT, Vx, UP), rad=0.0004)    # servicing placard
# ---- actuator lever (above the pivot, LH side), drag strut + downlock lugs (front), door-linkage lugs (yoke)
A2c = A2_ACT; bas = T+Vx*ACT_X
clevis(mlg_, A2c, Vx, bas, 0.026, 0.012, 0.022, 'M_GearPaint', length=(A2c-bas).length)
v, f = sweep_rr([bas-UP*0.02, A2c], [0.030, 0.018], 0.013, up=Vx, p=6, n=14, smooth=False); mlg_.add(v, f, 'M_GearPaint')
clevis(mlg_, C_DS, Vx, sp(0.285), 0.032, 0.012, 0.024, 'M_GearPaint', r_pin=0.010)
clevis(mlg_, D_DL, Vx, sp(-0.01), 0.022, 0.010, 0.018, 'M_GearPaint', r_pin=0.008)
lug(mlg_, Q9_DLR, Vx, Vector((0.0, Q9_DLR.y+0.03, Q9_DLR.z+0.02)), 0.014, 0.012, 'M_GearPaint')
ccyl(mlg_, SPR_B0-Vx*0.099, SPR_B0+Vx*0.099, 0.0065, 'M_Chrome', n=10)                         # spring anchor pin
for su in (1, -1):
    r1 = Vector((su*RR_LEG.x, RR_LEG.y, RR_LEG.z)); f1 = Vector((su*F1_IN.x, F1_IN.y, F1_IN.z))
    lug(mlg_, r1, Vx, T+Vx*(su*RR_LEG.x), 0.015, 0.014, 'M_GearPaint', r_pin=0.006, pin_len=0.05)
    lug(mlg_, f1, Vx, T+Vx*(su*F1_IN.x), 0.015, 0.014, 'M_GearPaint', r_pin=0.006, pin_len=0.05)
# ---- downlock proximity switches (2) + bracket near the drag strut connection
for dx in (-0.032, 0.032):
    ps = sp(0.20, aft=-0.090)+Vx*dx
    cbox(mlg_, ps, (0.010, 0.013, 0.012), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.003)
    ccyl(mlg_, ps-N_AFT*0.010, ps-N_AFT*0.028, 0.0085, 'M_Dark', n=12)
v, f = sweep_rr([sp(0.20, aft=-0.060), sp(0.20, aft=-0.085)], 0.045, 0.010, up=UP, p=6, n=12, smooth=False); mlg_.add(v, f, 'M_GearPaint')
# ---- steering actuator (rack + LH/RH hydraulic cylinders, Fig. 68) behind the strut + collar housing
SA = sp(0.355, aft=0.078)
ccyl(mlg_, sp(0.305), sp(0.405), R_CYL+0.016, 'M_GearPaint', n=40)                      # actuator / pinion housing
cbox(mlg_, SA, (0.075, 0.034, 0.042), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.010)
for su in (1, -1):
    c0 = SA+Vx*(su*0.070); c1 = SA+Vx*(su*0.212)
    ccyl(mlg_, c0, c1, 0.034, 'M_GearPaint', n=28)
    ccyl(mlg_, c1-Vx*(su*0.012), c1+Vx*(su*0.008), 0.0375, 'M_GearPaint', n=28)          # end cap
    ccyl(mlg_, c0+Vx*(su*0.004), c0+Vx*(su*0.016), 0.0375, 'M_GearPaint', n=28)
    for k in range(4):
        a = math.pi/4+k*math.pi/2; bp = c1+Vx*(su*0.009)+(N_AFT*math.cos(a)+UP*math.sin(a))*0.027
        ccyl(mlg_, bp, bp+Vx*(su*0.006), 0.0045, 'M_Chrome', n=6)
    pt = c1-Vx*(su*0.025)+UP*0.034
    ccyl(mlg_, pt, pt+UP*0.012, 0.007, 'M_Alu', n=6)
cbox(mlg_, SA+UP*0.050+N_AFT*0.004, (0.034, 0.020, 0.012), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.004)   # feedback pots
MAN = sp(0.165, aft=0.088)                                                                  # steering control manifold
cbox(mlg_, MAN, (0.040, 0.024, 0.036), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.005)
cbox(mlg_, MAN+N_AFT*0.026+Vx*0.012, (0.016, 0.006, 0.018), 'M_Dark', axes=(Vx, N_AFT, UP), rad=0.003)      # solenoid connector
v, f = sweep_rr([sp(0.165, aft=R_CYL-0.004), sp(0.165, aft=0.066)], 0.030, 0.020, up=UP, p=6, n=12, smooth=False); mlg_.add(v, f, 'M_GearPaint')
for k, su in enumerate((1, -1)):
    a0 = MAN+Vx*(su*0.030)-UP*0.030; a1 = SA+Vx*(su*0.180)+UP*0.033
    v, f = tube([a0, a0-UP*0.04+Vx*(su*0.03), a1+UP*0.025, a1], 0.0048, n=8); mlg_.add(v, f, 'M_Stainless')
# WOW proximity sensors (piston covers them when compressed - TMJ 2.3.1)
for dx in (-0.022, 0.022):
    ws = sp(0.225, aft=R_CYL)+Vx*dx
    ccyl(mlg_, ws-N_AFT*0.004, ws+N_AFT*0.020, 0.0095, 'M_Dark', n=12)
    ccyl(mlg_, ws+N_AFT*0.008, ws+N_AFT*0.012, 0.0125, 'M_Chrome', n=6)
# ---- taxi lights: TMJ Lights 17 "Two 150 W sealed-beam taxi lights are installed on the nose landing gear" -> one lamp
#      per side.  (v9.1, the author: the smaller upper pair is removed.  Only the 'front front front' telephoto shows a second,
#      smaller lit pair above - an operator-specific addition; 'front.jpg' and the TMJ show two lamps.)
LAMP_AX = Vector((0.0, -math.cos(math.radians(4)), -math.sin(math.radians(4))))
def lamp(mb, C, r, depth):
    W = axW(C, LAMP_AX, Vz)
    v, f = closed_revolve([(0.0, r), (-depth*0.55, r), (-depth*0.80, r*0.88), (-depth, r*0.55)],
                          [(0.0, r-0.004), (-depth*0.6, r-0.004), (-depth*0.82, r*0.80), (-depth+0.004, r*0.45)], n=32, to_world=W)
    mb.add(v, f, 'M_Dark')
    v, f = closed_revolve([(0.003, r+0.002), (-0.006, r+0.002)], [(0.003, r-0.006), (-0.006, r-0.006)], n=32, to_world=W)
    mb.add(v, f, 'M_Dark')                                                                   # bezel
    v, f = revolve([(-0.010, r-0.006), (-0.022, r*0.55), (-0.030, r*0.20), (-0.032, 0.0)], n=32, to_world=W); mb.add(v, f, 'M_Reflector')
    v, f = revolve([(-0.001, r-0.005), (0.003, r*0.6), (0.0045, 0.0)], n=32, to_world=W); mb.add(v, f, 'M_LampGlass')
for su in (1, -1):
    LB = sp(0.335, aft=-0.088, x=su*0.168)
    lamp(mlg_, LB, 0.052, 0.070)
    yk = sp(0.31, aft=-0.03, x=su*0.168)                                                     # lamp yoke bracket
    v, f = sweep_rr([sp(0.33, aft=-0.02, x=su*(R_CYL+0.012)), sp(0.33, aft=-0.03, x=su*0.10), yk], 0.012, 0.007, up=UP, p=6, n=12, seg=3)
    mlg_.add(v, f, 'M_GearPaint')
    v, f = sweep_rr([yk, LB-LAMP_AX*-0.0+N_AFT*0.03], 0.010, 0.006, up=Vx, p=6, n=12, smooth=False); mlg_.add(v, f, 'M_GearPaint')
    v, f = tube([LB+N_AFT*0.06, yk+UP*0.02+N_AFT*0.01, sp(0.25, aft=0.03, x=su*0.07), sp(0.10, aft=0.05, x=su*0.05)], 0.0045, n=8)
    mlg_.add(v, f, 'M_Harness')
# ---- uplock roller (leg front, bottom of the housing)
ccyl(mlg_, UPLOCK_ROLLER-Vx*0.014, UPLOCK_ROLLER+Vx*0.014, 0.019, 'M_Chrome', n=20)
for dx in (-0.022, 0.022):
    v, f = sweep_rr([UPLOCK_ROLLER+Vx*dx, sp(0.47, aft=-R_CYL+0.01)+Vx*dx], 0.016, 0.005, up=Vx, p=6, n=12, smooth=False)
    mlg_.add(v, f, 'M_GearPaint')
ccyl(mlg_, UPLOCK_ROLLER-Vx*0.030, UPLOCK_ROLLER+Vx*0.030, 0.006, 'M_Chrome', n=8)
# ---- leg plumbing / wiring: swivel at the LH trunnion -> down the aft side; harness from the RH trunnion
v, f = tube([T+Vx*0.21+N_AFT*0.04+UP*0.03, T+Vx*0.12+N_AFT*0.06-UP*0.04, sp(0.08, aft=0.075, x=0.03), MAN+UP*0.036+Vx*0.01], 0.005, n=8)
mlg_.add(v, f, 'M_Stainless')
v, f = tube([T+Vx*0.21+N_AFT*0.05+UP*0.01, T+Vx*0.13+N_AFT*0.075-UP*0.05, sp(0.07, aft=0.09, x=0.045), MAN+UP*0.036+Vx*0.03], 0.005, n=8)
mlg_.add(v, f, 'M_Stainless')
v, f = tube([T-Vx*0.21+N_AFT*0.045+UP*0.02, T-Vx*0.13+N_AFT*0.07-UP*0.05, sp(0.12, aft=0.08, x=-0.03), sp(0.21, aft=0.076, x=-0.022)], 0.006, n=8)
mlg_.add(v, f, 'M_Harness')
for s_c in (0.10, 0.18):
    ccyl(mlg_, sp(s_c, aft=R_CYL-0.004, x=-0.03), sp(s_c, aft=R_CYL+0.012, x=-0.03), 0.009, 'M_GearPaint', n=8)
FR_LEG = obj_frame(T, xaxis=Vx, yaxis=-UP)
o_leg = build(mlg_, "NLG_Leg", frame=FR_LEG, part='leg', sharp=35,
              motion=f"NLG leg (trunnion beam + shock strut housing). Retracts FORWARD about local X (trunnion): rotate "
                     f"-{RETRACT_DEG:.0f} deg about +X (wheels move forward and up).")

# =====================================================================================================
# 5. STEERING COLLAR, PISTON + AXLE HOUSING, TORQUE LINKS, WHEELS (twin 19.5x6.75-8, TMJ Fig. 38/39)
# =====================================================================================================
mcl = MB()
ccyl(mcl, sp(0.408), sp(0.476), R_CYL+0.010, 'M_GearPaint', n=40)                        # rotating steering collar
ccyl(mcl, sp(0.418), sp(0.424), R_CYL+0.013, 'M_GearPaint', n=40)
TU = sp(0.515, aft=0.072)
v, f = sweep_rr([sp(0.452, aft=R_CYL), TU-UP*0.0], [0.024, 0.016], 0.014, up=Vx, p=6, n=12, smooth=False); mcl.add(v, f, 'M_GearPaint')
ccyl(mcl, TU-Vx*0.014, TU+Vx*0.014, 0.017, 'M_GearPaint', n=18)                          # torque link lug (single)
o_col = build(mcl, "NLG_SteerCollar", frame=obj_frame(sp(0.44), xaxis=Vx, yaxis=U_D), parent=o_leg, part='collar', sharp=35,
              motion="Steering collar (child of the leg). Nose wheel steering: rotate about local Y (strut axis), "
                     "+/-60 deg max (TMJ 6.2); carries the torque links, piston and wheels.")
# ---- piston, axle housing, axle, tow + jacking adapters
mps = MB()
S_AH = S_AXLE-0.080                                                                      # axle housing top
ccyl(mps, sp(0.30), sp(S_AH+0.01), R_PIST, 'M_Chrome', n=40)
v, f = revolve([(0.0, R_PIST+0.002), (0.020, R_PIST+0.010), (0.045, 0.054), (0.070, 0.050)], n=40,
               to_world=axW(sp(S_AH), U_D, Vx)); mps.add(v, f, 'M_GearPaint')               # housing neck
ccyl(mps, AXLE-Vx*0.072, AXLE+Vx*0.072, 0.050, 'M_GearPaint', n=36)                      # axle boss
cbox(mps, AXLE-U_D*0.030, (0.050, 0.044, 0.040), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.012)
ccyl(mps, AXLE-Vx*0.245, AXLE+Vx*0.245, 0.028, 'M_Chrome', n=24)                          # axle
for su in (1, -1):
    ccyl(mps, AXLE+Vx*(su*0.072), AXLE+Vx*(su*0.078), 0.056, 'M_GearPaint', n=32)          # thrust faces
TL0 = AXLE+UP*0.082+N_AFT*0.054
v, f = sweep_rr([AXLE+UP*0.035+N_AFT*0.030, TL0], [0.026, 0.020], 0.016, up=Vx, p=6, n=12, smooth=False); mps.add(v, f, 'M_GearPaint')
for dx in (-0.024, 0.024):
    ccyl(mps, TL0+Vx*(dx-0.007), TL0+Vx*(dx+0.007), 0.017, 'M_GearPaint', n=18)           # lower torque link fork
ccyl(mps, TL0-Vx*0.036, TL0+Vx*0.036, 0.0065, 'M_Chrome', n=10)
# towing adapter: spring-loaded swing arm hinged on the housing front, fork + shear pin (TMJ Fig. 23, FCOM p3)
TP0 = AXLE-N_AFT*0.050+UP*0.012
for dx in (-0.020, 0.020):
    cbox(mps, TP0+Vx*dx, (0.006, 0.018, 0.016), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.003)
ccyl(mps, TP0-Vx*0.030, TP0+Vx*0.030, 0.007, 'M_Chrome', n=10)
v, f = sweep_rr([TP0, TOW_P+N_AFT*0.012], [0.014, 0.011], 0.016, up=UP, p=6, n=12, smooth=False); mps.add(v, f, 'M_GearPaint')
for dx in (-0.016, 0.016):
    cbox(mps, TOW_P+Vx*dx, (0.006, 0.022, 0.016), 'M_GearPaint', axes=(Vx, N_AFT, UP), rad=0.004)
ccyl(mps, TOW_P-UP*0.022, TOW_P+UP*0.022, 0.0065, 'M_Chrome', n=10)                      # shear pin
for dx in (-0.012, 0.012):
    helix(mps, TP0+Vx*(dx*2.4)+UP*0.012, TP0+Vx*(dx*2.4)+UP*0.012-N_AFT*0.006, 0.008, 0.0016, 2, 'M_Stainless', n_per=10)
JP = AXLE-N_AFT*0.032-UP*0.050                                                           # jacking adapter (dome)
ccyl(mps, JP+UP*0.012, JP, 0.018, 'M_GearPaint', n=16)
v, f = revolve([(0.0, 0.018), (-0.008, 0.015), (-0.013, 0.008), (-0.015, 0.0)], n=16, to_world=axW(JP, UP, Vx)); mps.add(v, f, 'M_Chrome')
o_pis = build(mps, "NLG_Piston", frame=obj_frame(AXLE, xaxis=Vx, yaxis=U_D), parent=o_col, part='piston', sharp=35,
              motion=f"Shock strut piston + axle housing (child of the collar). Translates along local Y (strut axis): "
                     f"{S_AXLE_AIR-S_AXLE:.3f} m further out when fully extended (in the air).")
# ---- torque links (scissor, knee aft)
def tl_knee():
    d = TL0-TU; D = d.length; a = D/2; h = math.sqrt(max(0.184**2-a*a, 0.0)); e = d/D; n = Vector((0.0, -e.z, e.y))
    if n.dot(N_AFT) < 0: n = -n
    return TU+e*a+n*h
TK0 = tl_knee()
def link(mb, A, B, wa, wb, hole=True, t=0.016):
    d = (B-A); L = d.length; e = d/L; n = Vx.cross(e).normalized()
    outer = [(-wa, 0.0), (-wb, L), (wb, L), (wa, 0.0)]
    if hole:
        holed_plate(mb, outer, ((0.0, L*0.5), oval(0.0, L*0.5, min(wa, wb)*0.45, L*0.20)), A, Vx, e, n, t, 'M_GearPaint', nray=32)
    else:
        v, f = sweep_rr([A, B], [wa, wb], t/2, up=n, p=6, n=12, smooth=False); mb.add(v, f, 'M_GearPaint')
mtu = MB()
link(mtu, TU, TK0, 0.030, 0.020)
for dx in (-0.024, 0.024): ccyl(mtu, TU+Vx*(dx-0.008), TU+Vx*(dx+0.008), 0.019, 'M_GearPaint', n=18)
ccyl(mtu, TU-Vx*0.036, TU+Vx*0.036, 0.0065, 'M_Chrome', n=10)
ccyl(mtu, TK0-Vx*0.013, TK0+Vx*0.013, 0.016, 'M_GearPaint', n=16)
o_tlu = build(mtu, "NLG_TorqueLinkUpper", frame=obj_frame(TU, xaxis=Vx), parent=o_col, part='tl_upper', sharp=35,
              motion="Upper torque link (child of the collar). Rotates about local X with the strut stroke.")
mtl = MB()
link(mtl, TL0, TK0, 0.028, 0.022)
for dx in (-0.022, 0.022): ccyl(mtl, TK0+Vx*(dx-0.008), TK0+Vx*(dx+0.008), 0.017, 'M_GearPaint', n=16)
ccyl(mtl, TL0-Vx*0.013, TL0+Vx*0.013, 0.017, 'M_GearPaint', n=16)
ccyl(mtl, TK0-Vx*0.034, TK0+Vx*0.034, 0.0065, 'M_Chrome', n=10)
for dx in (-0.036, 0.036):
    ccyl(mtl, TK0+Vx*dx, TK0+Vx*(dx*1.12), 0.010, 'M_Chrome', n=6)                     # knee bolt head / nut
o_tll = build(mtl, "NLG_TorqueLinkLower", frame=obj_frame(TL0, xaxis=Vx), parent=o_pis, part='tl_lower', sharp=35,
              motion="Lower torque link (child of the piston). Rotates about local X with the strut stroke.")
# ---- wheels + tyres
SIDE_N = [(0.0570, 0.1023), (0.0610, 0.1096), (0.0650, 0.1194), (0.0690, 0.1302), (0.0725, 0.1400), (0.0770, 0.1518),
          (0.0815, 0.1645), (0.0845, 0.1777), (0.0857, 0.1900), (0.0846, 0.2027), (0.0818, 0.2150), (0.0772, 0.2263),
          (0.0712, 0.2356), (0.0646, 0.2419), (0.0580, 0.2459), (0.0540, 0.2470)]
def tyre_outline_n():
    grooves = [-0.027, 0.0, 0.027]; gw, gd = 0.0070, 0.0070
    def rt(a): return 0.24765-0.55*a*a
    marks = [-0.050]
    for g in grooves: marks += [g-gw/2, g-gw/2+0.0010, g+gw/2-0.0010, g+gw/2]
    marks += [0.050]
    tread = []
    for i, a in enumerate(marks):
        k = (i-1) % 4 if 0 < i < len(marks)-1 else None
        tread.append((a, rt(a)-(gd if k in (1, 2) else 0.0)))
        if (k == 3 or i == 0) and i+1 < len(marks):
            for t in (0.33, 0.67): a2 = marks[i+1]; tread.append((a+(a2-a)*t, rt(a+(a2-a)*t)))
    return [(-a, r) for (a, r) in SIDE_N]+tread+[(a, r) for (a, r) in reversed(SIDE_N)]
TYRE_N = tyre_outline_n()
RIM_N = [(-0.067, 0.108), (-0.067, 0.1135), (-0.064, 0.1168), (-0.0605, 0.1152), (-0.0590, 0.1050), (-0.0565, 0.1018),
         (0.0, 0.1012), (0.0565, 0.1018), (0.0590, 0.1050), (0.0605, 0.1152), (0.064, 0.1168), (0.067, 0.1135), (0.067, 0.108)]
def nose_wheel(name_w, name_t, C, e, parent):
    A = Vector(e).normalized(); R = (Vz-A*Vz.dot(A)).normalized(); S = A.cross(R)
    W = lambda a, ph, r: tuple(C+A*a+R*(r*math.cos(ph))+S*(r*math.sin(ph)))
    pol = lambda a, ph, r: Vector(W(a, ph, r))
    mw = MB()
    v, f = closed_revolve(RIM_N, [(-0.067, 0.094), (0.067, 0.094)], n=72, to_world=W); mw.add(v, f, 'M_Wheel')
    for sg in (1, -1):    # dished discs of both wheel halves (outboard half = +A) + hub
        out = [(sg*0.044, 0.0945), (sg*0.040, 0.088), (sg*0.036, 0.082), (sg*0.036, 0.070), (sg*0.041, 0.058), (sg*0.050, 0.047)]
        inn = [(sg*0.034, 0.0945), (sg*0.030, 0.088), (sg*0.027, 0.080), (sg*0.027, 0.068), (sg*0.031, 0.058), (sg*0.040, 0.047)]
        v, f = closed_revolve(out, inn, n=64, to_world=W); mw.add(v, f, 'M_Wheel')
        v, f = torus_ring(sg*0.037, 0.084, 0.0028, n=64, m=6, to_world=W); mw.add(v, f, 'M_Wheel')
        for k in range(8):                                      # 8 tie bolts (heads outboard, nuts inboard)
            ph = 2*math.pi*(k+0.5)/8
            ccyl(mw, pol(sg*0.036, ph, 0.073), pol(sg*0.044, ph, 0.073), 0.0078, 'M_Chrome' if sg > 0 else 'M_Wheel', n=6)
            ccyl(mw, pol(sg*0.030, ph, 0.073), pol(sg*0.036, ph, 0.073), 0.0045, 'M_Chrome', n=6)
    v, f = closed_revolve([(-0.076, 0.046), (0.074, 0.046)], [(-0.076, 0.030), (0.074, 0.030)], n=40, to_world=W); mw.add(v, f, 'M_Wheel')
    for a0, a1 in ((0.066, 0.074), (-0.076, -0.068)):
        v, f = closed_revolve([(a0, 0.044), (a1, 0.044)], [(a0, 0.030), (a1, 0.030)], n=32, to_world=W); mw.add(v, f, 'M_Bronze')
    v, f = revolve([(0.074, 0.034), (0.080, 0.034), (0.086, 0.030), (0.090, 0.022), (0.092, 0.0)], n=32, cap0=True, to_world=W)
    mw.add(v, f, 'M_GreaseCap')                                  # grease cap (yellow, Fig. 38)
    for k in range(6):
        ph = 2*math.pi*k/6; cbox(mw, pol(0.078, ph, 0.026), (0.004, 0.004, 0.003), 'M_Chrome',
                                   axes=(A, R*-math.sin(ph)+S*math.cos(ph), R*math.cos(ph)+S*math.sin(ph)), rad=0.001)   # castellated nut
    ph = math.radians(35); pv = pol(0.038, ph, 0.086)                              # inflation valve + orange cap
    ax_v = (A*0.8+(R*math.cos(ph)+S*math.sin(ph))*0.2).normalized()
    ccyl(mw, pv, pv+ax_v*0.018, 0.0032, 'M_Chrome', n=8); ccyl(mw, pv+ax_v*0.018, pv+ax_v*0.029, 0.0048, 'M_Orange', n=10)
    ph = math.radians(215); pp = pol(0.038, ph, 0.086); ccyl(mw, pp, pp+A*0.007, 0.0062, 'M_Chrome', n=6)   # safety plug
    ow = build(mw, name_w, frame=obj_frame(C, xaxis=Vx), parent=parent, part='piston', sharp=40,
               motion="Nose wheel. Rotates about local X (axle).")
    mt = MB()
    v, f = closed_revolve(TYRE_N, [(-0.057, 0.1012), (0.057, 0.1012)], n=96, to_world=W); mt.add(v, f, 'M_Tire')
    build(mt, name_t, frame=obj_frame(C, xaxis=Vx), parent=ow, part='piston', sharp=50, motion="Nose tyre (child of the wheel).")
    return ow
o_wl = nose_wheel("NLG_Wheel_L", "NLG_Tyre_L", AXLE+Vx*WHEEL_DX, Vx, o_pis)
o_wr = nose_wheel("NLG_Wheel_R", "NLG_Tyre_R", AXLE-Vx*WHEEL_DX, -Vx, o_pis)

# =====================================================================================================
# 6. DRAG STRUT (upper: T-head on 2 pintle pins, lower: universal joint -> leg), DOWNLOCK STRUT + 2 SPRINGS + RELEASE
#    ACTUATOR, NLG ACTUATOR.  FCOM p3 + TMJ Fig. 10.  Pose: nlg_geom.solve_pose().
# =====================================================================================================
u_ds = U_DS; n_ds = N_DS
def DS2(u, v, w=0.0): return P_DS+Vx*u+u_ds*v+n_ds*w   # frame-plane coords: u = BL, v = along the strut from the pintle axis
mdu = MB()
# upper section = forged Y-frame (TMJ Fig. 14 front photo): pintle bosses at the side walls, arms converging to the
# universal joint, lightening holes (one per arm, three slots in the centre web, one above the joint)
PB_U, PB_R = 0.262, 0.042
arc = [(PB_U+PB_R*math.cos(math.radians(a_)), PB_R*math.sin(math.radians(a_))) for a_ in range(140, 381, 20)]
half_ds = [(0.0, 0.190), (0.085, 0.125), (0.165, 0.055)]+arc+[(0.300, 0.040), (0.205, 0.220), (0.110, 0.330), (0.058, 0.400), (0.045, 0.452), (0.036, 0.470), (0.0, 0.470)]
def u_out(v):
    E_ = [(0.300, 0.040), (0.205, 0.220), (0.110, 0.330), (0.058, 0.400), (0.045, 0.452), (0.036, 0.470)]
    for (u0, v0), (u1, v1) in zip(E_[:-1], E_[1:]):
        if v <= v1: return u0+(u1-u0)*(v-v0)/(v1-v0)
    return E_[-1][0]
for su in (1, -1):
    def M2(poly): return [(su*u, v) for (u, v) in (poly if su > 0 else list(reversed(poly)))]
    armp = clip_band(half_ds, -0.06, 0.215)
    holed_plate(mdu, M2(armp), ((su*0.200, 0.105), M2(oval(0.200, 0.105, 0.040, 0.019, rot=math.radians(114)))), P_DS, Vx, u_ds, n_ds, 0.018, 'M_GearPaint', nray=40)
    webp = [(0.017, 0.215), (u_out(0.215), 0.215), (u_out(0.330), 0.330), (u_out(0.39), 0.39), (0.017, 0.39)]
    holed_plate(mdu, M2(webp), ((su*0.062, 0.290), M2(oval(0.062, 0.290, 0.017, 0.050))), P_DS, Vx, u_ds, n_ds, 0.018, 'M_GearPaint', nray=40)
    # flanges along the outer edge and the inner (V) edge, pintle boss + pin into the side-wall fitting
    oe = [DS2(su*u, v) for (u, v) in [(0.296, 0.030), (0.205, 0.220), (0.110, 0.330), (0.056, 0.400), (0.041, 0.462)]]
    v, f = sweep_rr(oe, 0.011, 0.028, up=n_ds, p=6, n=16, seg=4); mdu.add(v, f, 'M_GearPaint')
    ie = [DS2(su*u, v) for (u, v) in [(0.228, 0.030), (0.165, 0.055), (0.085, 0.125), (0.004, 0.189)]]
    v, f = sweep_rr(ie, 0.009, 0.024, up=n_ds, p=6, n=16, seg=4); mdu.add(v, f, 'M_GearPaint')
    ccyl(mdu, P_DS+Vx*(su*(PB_U-0.036)), P_DS+Vx*(su*(PB_U+0.036)), PB_R, 'M_GearPaint', n=28)
    ccyl(mdu, P_DS+Vx*(su*0.240), P_DS+Vx*(su*0.300), 0.020, 'M_Chrome', n=18)            # pintle pins (qty 2)
    ccyl(mdu, P_DS+Vx*(su*(PB_U-0.040)), P_DS+Vx*(su*(PB_U-0.036)), 0.030, 'M_GearPaint', n=16)
for vb in (0.228, 0.378):                                                                   # centre bridges (3rd slot)
    cbox(mdu, DS2(0.0, vb), (0.020, 0.012, 0.009), 'M_GearPaint', axes=(Vx, u_ds, n_ds), rad=0.002)
lowp = clip_band(half_ds, 0.39, 0.471); lowp = [(-u, v) for (u, v) in reversed(lowp)]+lowp
lowp = [p for i, p in enumerate(lowp) if i == 0 or (abs(p[0]-lowp[i-1][0]) > 1e-9 or abs(p[1]-lowp[i-1][1]) > 1e-9)]
holed_plate(mdu, lowp, ((0.0, 0.428), oval(0.0, 0.428, 0.016, 0.020)), P_DS, Vx, u_ds, n_ds, 0.018, 'M_GearPaint', nray=40)
clevis(mdu, K_DS, Vx, K_DS-u_ds*0.06, 0.034, 0.010, 0.026, 'M_GearPaint', r_pin=0.009)   # U-joint fork
ccyl(mdu, K_DS-u_ds*0.050+n_ds*0.012, K_DS-u_ds*0.050+n_ds*0.026, 0.006, 'M_ConnRed', n=8)  # ground safety pin hole boss
# actuator attachment lug on the LH arm (Fig. 10 item 2 / Fig. 14: actuator rises from the left-hand arm)
base_a = DS2(ACT_X, 0.135, 0.010)
clevis(mdu, A1_ACT, Vx, base_a, 0.028, 0.010, 0.020, 'M_GearPaint', r_pin=0.008)
v, f = sweep_rr([DS2(ACT_X, 0.135, 0.0), A1_ACT-n_ds*0.012], [0.026, 0.018], 0.020, up=Vx, p=6, n=12, smooth=False); mdu.add(v, f, 'M_GearPaint')
cbox(mdu, DS2(-0.20, 0.13, 0.0095), (0.030, 0.012, 0.0006), 'M_Label', axes=(Vx, u_ds, n_ds), rad=0.0004)   # part placard
o_dsu = build(mdu, "NLG_DragStrutUpper", frame=obj_frame(P_DS, xaxis=Vx), part='ds_upper', sharp=35,
              motion="Drag strut upper section (forged Y-frame). Rotates about local X (pintle axis): folds UP ~37 deg on retraction.")
u_dl = (C_DS-K_DS).normalized()
mdl = MB()
for ax_ in (Vx, Vx.cross(u_dl).normalized()):                                             # universal joint spider
    ccyl(mdl, K_DS-ax_*0.018, K_DS+ax_*0.018, 0.012, 'M_GearPaint', n=14)
v, f = tube([K_DS+u_dl*0.022, C_DS-u_dl*0.026], 0.027, n=24, smooth=False, radii=[0.030, 0.026]); mdl.add(v, f, 'M_GearPaint')
ccyl(mdl, K_DS+u_dl*0.012, K_DS+u_dl*0.040, 0.032, 'M_GearPaint', n=20)
ccyl(mdl, C_DS-Vx*0.0145, C_DS+Vx*0.0145, 0.024, 'M_GearPaint', n=20)                    # eye at the leg
ext = [K_DS+u_dl*0.02, E_DL]                                                              # U-joint extension (downlock)
for dx in (-0.014, 0.014):
    v, f = sweep_rr([p+Vx*dx for p in ext], [0.018, 0.013], 0.004, up=Vx, p=6, n=12, smooth=False); mdl.add(v, f, 'M_GearPaint')
ccyl(mdl, E_DL-Vx*0.020, E_DL+Vx*0.020, 0.006, 'M_Chrome', n=8)
cbox(mdl, K_DS+u_dl*0.065-Vx.cross(u_dl).normalized()*0.030, (0.035, 0.0015, 0.020), 'M_Alu',
     axes=(Vx, Vx.cross(u_dl).normalized(), u_dl), rad=0.001)                              # prox sensor target plate
o_dsl = build(mdl, "NLG_DragStrutLower", frame=obj_frame(K_DS, xaxis=Vx), parent=o_dsu, part='ds_lower', sharp=35,
              motion="Drag strut lower section (child of the upper). Rotates about local X at the universal joint.")
# downlock strut: lower arm (pair of plates on the U-joint extension), upper arm (single, to the leg) with the over-
# centre stop, spring pin and the release-actuator lug
mll = MB()
for dx in (-0.008, 0.008):
    v, f = sweep_rr([E_DL+Vx*dx, J_DL+Vx*dx], 0.011, 0.0035, up=Vx, p=6, n=12, smooth=False); mll.add(v, f, 'M_GearPaint')
    ccyl(mll, E_DL+Vx*(dx-0.0035), E_DL+Vx*(dx+0.0035), 0.013, 'M_GearPaint', n=14)
    ccyl(mll, J_DL+Vx*(dx-0.0035), J_DL+Vx*(dx+0.0035), 0.012, 'M_GearPaint', n=14)
o_dll = build(mll, "NLG_DownlockLower", frame=obj_frame(E_DL, xaxis=Vx), parent=o_dsl, part='dl_lower', sharp=35,
              motion="Downlock strut lower arm (child of the drag strut lower section). Rotates about local X.")
mlu = MB()
v, f = sweep_rr([J_DL, D_DL], 0.010, 0.0045, up=Vx, p=6, n=12, smooth=False); mlu.add(v, f, 'M_GearPaint')
ccyl(mlu, J_DL-Vx*0.0045, J_DL+Vx*0.0045, 0.011, 'M_GearPaint', n=14); ccyl(mlu, J_DL-Vx*0.016, J_DL+Vx*0.016, 0.0045, 'M_Chrome', n=8)
ccyl(mlu, D_DL-Vx*0.005, D_DL+Vx*0.005, 0.012, 'M_GearPaint', n=14)
cbox(mlu, J_DL+(D_DL-J_DL)*0.25+Vector((0, 0, 0.012)), (0.006, 0.010, 0.004), 'M_GearPaint', rad=0.001)  # over-centre stop
ccyl(mlu, SPR_A0-Vx*0.097, SPR_A0+Vx*0.097, 0.006, 'M_Chrome', n=10)                    # spring pin
v, f = sweep_rr([J_DL+(D_DL-J_DL)*0.3, SPR_A0], 0.008, 0.004, up=Vx, p=6, n=10, smooth=False); mlu.add(v, f, 'M_GearPaint')
v, f = sweep_rr([J_DL+(D_DL-J_DL)*0.45+Vector((0, 0, 0.004)), Q8_DLR], 0.008, 0.005, up=Vector((0, 0, 1)), p=6, n=10, smooth=False)
mlu.add(v, f, 'M_GearPaint')
ccyl(mlu, Q8_DLR-Vx*0.008, Q8_DLR+Vx*0.008, 0.010, 'M_GearPaint', n=12)
o_dlu = build(mlu, "NLG_DownlockUpper", frame=obj_frame(D_DL, xaxis=Vx), parent=o_leg, part='dl_upper', sharp=35,
              motion="Downlock strut upper arm (child of the leg). Rotates about local X; over-centre locked when down.")
msp = MB()
for dx in (-0.088, 0.088):
    a = SPR_A0+Vx*dx; b = SPR_B0+Vx*dx; d = (b-a).normalized()
    helix(msp, a+d*0.020, b-d*0.020, 0.0105, 0.0022, 15, 'M_Stainless', n_per=12)
    for p_, q_ in ((a, a+d*0.022), (b, b-d*0.022)):
        ccyl(msp, p_, q_, 0.0035, 'M_Stainless', n=8)
    for p_ in (a, b): ccyl(msp, p_-Vx*0.004, p_+Vx*0.004, 0.0075, 'M_Stainless', n=10)
o_spr = build(msp, "NLG_DownlockSprings", frame=obj_frame(SPR_A0, xaxis=Vx, yaxis=(SPR_B0-SPR_A0)), parent=o_dlu, part='spring', sharp=40,
              motion="Two downlock springs (child of the downlock upper arm). Aim local Y at the anchor pin on the leg "
                     "and scale local Y with the distance (stretch).")
d9 = (Q8_DLR-Q9_DLR).normalized(); L9 = (Q8_DLR-Q9_DLR).length
mrc = MB()
ccyl(mrc, Q9_DLR-Vx*0.006, Q9_DLR+Vx*0.006, 0.012, 'M_GearPaint', n=12)
ccyl(mrc, Q9_DLR+d9*0.012, Q9_DLR+d9*(0.55*L9), 0.0135, 'M_GearPaint', n=16)
ccyl(mrc, Q9_DLR+d9*(0.55*L9), Q9_DLR+d9*(0.55*L9+0.006), 0.010, 'M_GearPaint', n=12)
v, f = tube([Q9_DLR+d9*0.03+Vx.cross(d9).normalized()*0.013, Q9_DLR+d9*0.05+Vx.cross(d9).normalized()*0.04+Vector((0, 0.04, 0.02)),
             T+Vector((-0.20, 0.06, 0.03))], 0.0035, n=8)
mrc.add(v, f, 'M_Stainless')
o_drc = build(mrc, "NLG_DLReleaseCyl", frame=obj_frame(Q9_DLR, xaxis=Vx), parent=o_leg, part='dlr_cyl', sharp=40,
              motion="Downlock release actuator body (child of the leg). Aim at the lug on the downlock upper arm.")
mrr = MB()
ccyl(mrr, Q8_DLR-d9*(0.50*L9), Q8_DLR-d9*0.010, 0.0055, 'M_Chrome', n=10)
ccyl(mrr, Q8_DLR-Vx*0.004, Q8_DLR+Vx*0.004, 0.009, 'M_GearPaint', n=12)
o_drr = build(mrr, "NLG_DLReleaseRod", frame=obj_frame(Q8_DLR, xaxis=Vx), parent=o_dlu, part='dlr_rod', sharp=40,
              motion="Downlock release actuator rod (child of the downlock upper arm).")
# ---- NLG actuator (cylinder eye on the drag strut, rod end on the leg lever; extends to retract)
d_ac = (A2_ACT-A1_ACT).normalized(); L_AC0 = (A2_ACT-A1_ACT).length
up_ac = Vx.cross(d_ac).normalized()
if up_ac.z < 0: up_ac = -up_ac
mac = MB()
ccyl(mac, A1_ACT-Vx*0.013, A1_ACT+Vx*0.013, 0.020, 'M_GearPaint', n=18)
v, f = tube([A1_ACT+d_ac*0.012, A1_ACT+d_ac*0.040], 0.03, n=24, smooth=False, radii=[0.020, 0.034]); mac.add(v, f, 'M_GearPaint')
ccyl(mac, A1_ACT+d_ac*0.040, A1_ACT+d_ac*0.300, 0.034, 'M_GearPaint', n=32)
for a0 in (0.040, 0.282):
    ccyl(mac, A1_ACT+d_ac*a0, A1_ACT+d_ac*(a0+0.018), 0.038, 'M_GearPaint', n=32)
ccyl(mac, A1_ACT+d_ac*0.300, A1_ACT+d_ac*0.312, 0.025, 'M_GearPaint', n=24)                  # gland
cbox(mac, A1_ACT+d_ac*0.17+up_ac*0.0345, (0.032, 0.016, 0.0006), 'M_Label', axes=(d_ac, Vx, up_ac), rad=0.0004)
for a0 in (0.060, 0.262):                                                               # ports + hoses to the pintle swivels
    pb = A1_ACT+d_ac*a0+up_ac*0.036
    cbox(mac, pb, (0.013, 0.013, 0.008), 'M_GearPaint', axes=(d_ac, Vx, up_ac), rad=0.003)
    ccyl(mac, pb+up_ac*0.006, pb+up_ac*0.020, 0.0065, 'M_Alu', n=6)
    v, f = tube([pb+up_ac*0.020, pb+up_ac*0.034+Vx*0.035, P_DS+Vector((WALL_X-0.065-a0*0.1, 0.07, 0.025)),
                 P_DS+Vector((WALL_X-0.05-a0*0.1, 0.03, 0.015))], 0.0075, n=10)
    mac.add(v, f, 'M_Braid')
o_acc = build(mac, "NLG_ActuatorCyl", frame=obj_frame(A1_ACT, xaxis=Vx), parent=o_dsu, part='act_cyl', sharp=40,
              motion=f"NLG actuator cylinder (child of the drag strut upper). Aim at the rod end on the leg; length "
                     f"{L_AC0:.3f} m down, {solve_marched(RETRACT_DEG, 0.0)['act_len']:.3f} m up (extends to retract).")
reset_state()
mar = MB()
ccyl(mar, A2_ACT-d_ac*0.365, A2_ACT-d_ac*0.028, 0.0185, 'M_Chrome', n=24)
ccyl(mar, A2_ACT-d_ac*0.040, A2_ACT-d_ac*0.014, 0.022, 'M_GearPaint', n=20)
ccyl(mar, A2_ACT-Vx*0.012, A2_ACT+Vx*0.012, 0.019, 'M_GearPaint', n=18)
o_acr = build(mar, "NLG_ActuatorRod", frame=obj_frame(A2_ACT, xaxis=Vx), parent=o_leg, part='act_rod', sharp=40,
              motion="NLG actuator piston rod (child of the leg lever). Aim at the cylinder eye.")

# =====================================================================================================
# 7. DOOR LINKAGES (LH; RH mirrored): rear-door actuating rod, split lever (bellcrank) with input rod + shear rod.
#    TMJ 2.3.4 / Fig. 15-17.  Rods: origin on the first pin, aim at the other end (pose: nlg_geom.solve_pose).
# =====================================================================================================
def rod(mb, A, B, r, eye_r, eye_t, mname='M_GearPaint', mid=None):
    d = (B-A).normalized(); L = (B-A).length
    ccyl(mb, A+d*eye_r*0.8, B-d*eye_r*0.8, r, mname, n=14)
    for p in (A, B):
        ccyl(mb, p-Vx*(eye_t/2), p+Vx*(eye_t/2), eye_r, mname, n=16); ccyl(mb, p-Vx*(eye_t/2+0.002), p+Vx*(eye_t/2+0.002), eye_r*0.45, 'M_Chrome', n=8)
    if mid:   # turnbuckle / adjuster with lock nuts
        ccyl(mb, A+d*(L*mid[0]), A+d*(L*mid[1]), r*1.45, mname, n=14)
        for t_ in mid: ccyl(mb, A+d*(L*t_-0.005), A+d*(L*t_+0.005), r*1.30, 'M_Chrome', n=6)
mrr_ = MB(); rod(mrr_, RR_LEG, RR_OPEN, 0.0075, 0.014, 0.012, mid=(0.35, 0.62))
build(mrr_, "NLG_RearDoorRod_L", frame=obj_frame(RR_LEG, xaxis=Vx), parent=o_leg, part='rd_rod', side='L', sharp=40,
      motion=f"Rear door actuating rod {L_RROD:.3f} m (child of the leg). Aim at the rear door fitting.")
mir_ = MB(); rod(mir_, F1_IN, B1_IN, 0.0080, 0.014, 0.012, mid=(0.40, 0.62))
build(mir_, "NLG_SplitLeverInputRod_L", frame=obj_frame(F1_IN, xaxis=Vx), parent=o_leg, part='in_rod', side='L', sharp=40,
      motion=f"Split lever input rod {L_IN:.3f} m (child of the leg). Aim at the bellcrank input pin.")
# bellcrank (split lever assembly, Fig. 17): input crank + output crank (separable, hook + pin, spring), release handle
mbc = MB()
Qc = Q_SL
lug(mbc, Qc, Vx, B1_IN, 0.020, 0.010, 'M_GearPaint')
ccyl(mbc, B1_IN-Vx*0.005, B1_IN+Vx*0.005, 0.014, 'M_GearPaint', n=14)                    # input crank
v, f = sweep_rr([Qc-Vx*0.011, B2_OUT-Vx*0.011], [0.020, 0.013], 0.005, up=Vx, p=6, n=12, smooth=False); mbc.add(v, f, 'M_GearPaint')
ccyl(mbc, Qc-Vx*0.016, Qc-Vx*0.006, 0.022, 'M_GearPaint', n=16)                          # output crank
ccyl(mbc, B2_OUT-Vx*0.016, B2_OUT-Vx*0.006, 0.014, 'M_GearPaint', n=14)
ccyl(mbc, Qc-Vx*0.022, Qc+Vx*0.008, 0.007, 'M_Chrome', n=10)
hk = Qc+(B1_IN-Qc)*0.75
v, f = sweep_rr([Qc+(B2_OUT-Qc)*0.25-Vx*0.011, hk+Vector((0, 0.0, 0.016))-Vx*0.011, hk-Vx*0.004], 0.006, 0.004, up=Vx, p=6, n=10, seg=3)
mbc.add(v, f, 'M_GearPaint')                                                             # hook over the input-crank pin
helix(mbc, Qc+(B2_OUT-Qc)*0.35-Vx*0.016, hk-Vx*0.016+Vector((0, 0, 0.010)), 0.004, 0.0010, 6, 'M_Stainless', n_per=10)
cbox(mbc, Qc+(B2_OUT-Qc)*0.55-Vx*0.016, (0.002, 0.007, 0.007), 'M_GearPaint', rad=0.001)   # maintenance pin hole boss
hb = [Qc+(B2_OUT-Qc)*0.18-Vx*0.020, Qc+Vector((0.0, 0.035, -0.07))-Vx*0.020, Qc+Vector((0.0, 0.010, -0.15))-Vx*0.020,
      Qc+Vector((0.0, 0.030, -0.21))-Vx*0.020]
v, f = sweep_rr(hb, 0.008, 0.004, up=Vx, p=6, n=10, seg=4); mbc.add(v, f, 'M_GearPaint')    # door release handle
v, f = sweep_rr([hb[-1]+Vector((0, -0.002, 0.03)), hb[-1]+Vector((0, 0.006, -0.012))], 0.010, 0.006, up=Vx, p=6, n=12, smooth=False)
mbc.add(v, f, 'M_ConnRed')
build(mbc, "NLG_SplitLever_L", frame=obj_frame(Qc, xaxis=Vx), part='bellcrank', side='L', sharp=40,
      motion=f"Split lever bellcrank (front door). Rotates about local X on the side wall: 0 -> {PSI_MAX:.1f} deg (dead "
             f"point at ~49 deg of gear travel) -> 0.")
msh = MB(); rod(msh, B2_OUT, G_FIT, 0.0070, 0.013, 0.010, mid=(0.30, 0.48))
for t_ in (0.70,):
    d_ = (G_FIT-B2_OUT).normalized(); L_ = (G_FIT-B2_OUT).length
    ccyl(msh, B2_OUT+d_*(L_*t_-0.004), B2_OUT+d_*(L_*t_+0.004), 0.0050, 'M_GearPaint', n=12)   # shear neck
o_shL = build(msh, "NLG_ShearRod_L", frame=obj_frame(B2_OUT, xaxis=Vx), parent=bpy.data.objects["NLG_SplitLever_L"],
              part='shear_rod', side='L', sharp=40,
              motion=f"Front door actuating rod (shear rod) {L_SHEAR:.3f} m (child of the bellcrank). Aim at the door fitting.")

# =====================================================================================================
# 8. RH DOORS + LINKAGES = MIRROR (BL -> -BL); then save
# =====================================================================================================
R_OBJ = {}
def rname(n): return n[:-2]+"_R" if n.endswith("_L") else n
for r in REG:
    mb = MB(); mb.v = [(-x, y, z) for (x, y, z) in r['mb'].v]; mb.f = [tuple(reversed(f)) for f in r['mb'].f]
    mb.m = list(r['mb'].m); mb.s = list(r['mb'].s)
    fr = SMIR @ r['frame'] @ SMIR if r['frame'] is not None else None
    o = mb.build(rname(r['name']), CNR, frame=fr, recalc=True, sharp=r['sharp'])
    if r['world'] is not None: o.matrix_world = SMIR @ r['world'] @ SMIR
    if r['parent'] is not None:
        pn = rname(r['parent']); par = R_OBJ.get(pn) or bpy.data.objects[pn]
        o.parent = par; o.matrix_parent_inverse = par.matrix_world.inverted()
    if r['motion']: o["open_motion"] = r['motion']+"  [RH: mirror image - rotation senses reversed]"
    if r['part']: o["nlg_part"] = r['part']
    o["nlg_side"] = 'R'
    ref = fr if fr is not None else Matrix.Identity(4)
    o["ref_matrix"] = [float(v) for row in ref for v in row]
    if r['name'] in ("NLG_FrontDoor_L", "NLG_RearDoor_L"): o["closed_matrix"] = o["ref_matrix"]
    R_OBJ[o.name] = o; made.append(o.name)
try:
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()
except Exception as ex:
    print("save failed", ex)
_up = solve_marched(RETRACT_DEG, 0.0); reset_state()
_wret = leg_M(RETRACT_DEG) @ sp(S_AXLE_AIR)
result = {"objects": len(made), "faces": NFACE[0],
          "rear_door_open_deg": round(RD_OPEN_DEG, 1), "split_lever_deg": round(PSI_MAX, 1), "act_len_down_up": [round(L_AC0, 3), round(_up['act_len'], 3)],
          "wheel_static": [round(AXLE.y, 3), round(AXLE.z, 3)], "wheel_stowed": [round(_wret.y, 3), round(_wret.z, 3)],
          "rods": {"rear": round(L_RROD, 3), "input": round(L_IN, 3), "shear": round(L_SHEAR, 3)}}
