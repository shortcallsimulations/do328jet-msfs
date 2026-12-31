# DO328JET  -  DOOR ANIMATION PASS (v1.2, 2026-10-06).  Pipeline step 21 (after build_cuts 6, build_door 13, build_cabin 12,
#   build_bays 17 + bays_pose, build_wing2 19, build_cabin2 20 - the Type III motion is solved against its seats).
#   Run from a bpy.app.timers callback (~45 s).
# Every door / hatch gets one action per object, keyed frames 0 (closed) -> 100 (open), named "<anim>_<object>" (MSFS: one
# animation per door; drive it from the door simvar 0..1).  Sources per door in the ANIMS table below and doc/ref.md
# "Door animations (v1)".  Dornier training films (Movies\*.mov, 1998, 320x240 @ 8.33 fps) were read frame by frame:
#   PDROpeou/PDROpein/PDRCloin/PDRCloou (passenger door), CDROpe/CDRClo (baggage door), SDROpein/SDRCloin (galley service door,
#   from inside), EmExiOpe (Type III exit, inside), HDROpein (crew roof hatch, handle only), FCDClo (flight-compartment door).
# New parts:
#   DOOR_{Baggage,Service}Arm_{L,R}       hinge arm (dog-leg plate, 2x2 lightening holes) - pivots on the aft jamb (CDRClo frames
#                                         76-88: a white plate with 2x2 holes between the jamb post and the door's forward part)
#   DOOR_{Baggage,Service}ArmFitting_*    fixed jamb post at the pivot;  DOOR_{..}ArmBracket_* bracket on the door (child)
#   HATCH_TypeIII_{L,R}_Trim              inner trim panel of the plug exit (EmExiOpe: the removed hatch carries its own lining
#                                         panel with the window reveal, the red handle under a cover and a lower grip) + the
#                                         CUTC_Door_L2 / CUTC_Door_R1 lining cutters enlarged to the trim so it can be pulled in.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
T0 = time.time()
scn = bpy.context.scene; vl = bpy.context.view_layer
TAG = "door_anim_v1"
checks = {}; made = []; warn = []

def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_ARM = mat("M_DoorArm", (0.86, 0.86, 0.84, 1), 0.1, 0.5)          # white-painted arm (films)
M_HOLE = bpy.data.materials.get("M_Inside") or mat("M_Inside", (0.05, 0.05, 0.05, 1))
M_STEEL = bpy.data.materials.get("M_Chrome") or mat("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
M_LINER = bpy.data.materials.get("M_CabLiner") or mat("M_CabLiner", (0.86, 0.85, 0.80, 1))
M_RED = mat("M_HandleRed", (0.75, 0.06, 0.05, 1), 0.0, 0.4)
M_PLAC = mat("M_PlacardWhite", (0.92, 0.92, 0.90, 1), 0.0, 0.5)
M_DARK = mat("M_GripDark", (0.10, 0.10, 0.11, 1), 0.0, 0.6)
C_DOORS = bpy.data.collections["EXT_Doors"]
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
vl.update()

class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []; self.sm = []
    def add(self, V, F, material, smooth=False):
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F); self.sm += [smooth]*len(F)
        return self
    def build(self, name, colls, origin=None, sharp=35, recalc=True):
        M = origin if origin is not None else Matrix.Identity(4); Mi = M.inverted()
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(Mi @ Vector(p)) for p in self.v], [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        me.polygons.foreach_set('material_index', self.m); me.polygons.foreach_set('use_smooth', self.sm)
        if recalc:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me); o.matrix_world = M
        for c in colls: c.objects.link(o)
        o["tag"] = TAG; made.append(name); return o
def loop_tube(rings, cap0=True, cap1=True):
    V = []; F = []; n = len(rings[0])
    for r in rings: V += [tuple(p) for p in r]
    for j in range(len(rings)-1):
        for k in range(n):
            a = j*n+k; b = j*n+(k+1) % n; F.append((a, b, b+n, a+n))
    if cap0: F.append(tuple(reversed(range(n))))
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return V, F
def cyl(c0, c1, r, n=20):
    ax = (c1-c0).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
    ring = lambda c: [c+(e1*math.cos(2*math.pi*k/n)+e2*math.sin(2*math.pi*k/n))*r for k in range(n)]
    return loop_tube([ring(c0), ring(c1)])
def box(c, ax, ay, az, hx, hy, hz):
    V = [c+ax*sx*hx+ay*sy*hy+az*sz*hz for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return V, F
def parent_keep(ch, par):
    ch.parent = par; ch.matrix_parent_inverse = par.matrix_world.inverted()
def rrect(cu, cv, w, h, r, n=8):
    r = min(r, w/2-1e-4, h/2-1e-4); pts = []
    for (ccx, ccy, a0) in [(cu+w/2-r, cv-h/2+r, -90), (cu+w/2-r, cv+h/2-r, 0), (cu-w/2+r, cv+h/2-r, 90), (cu-w/2+r, cv-h/2+r, 180)]:
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((ccx+r*math.cos(a), ccy+r*math.sin(a)))
    return pts
def oval(cu, cv, w, h, p=2.6, n=40):
    pts = []
    for k in range(n):
        t = 2*math.pi*k/n; c = math.cos(t); s = math.sin(t)
        pts.append((cu+w/2*math.copysign(abs(c)**(2/p), c), cv+h/2*math.copysign(abs(s)**(2/p), s)))
    return pts
def densify(loop, step=0.004):
    out = []
    for i in range(len(loop)):
        (u0, v0), (u1, v1) = loop[i], loop[(i+1) % len(loop)]; k = max(int(math.hypot(u1-u0, v1-v0)/step), 1)
        out += [(u0+(u1-u0)*j/k, v0+(v1-v0)*j/k) for j in range(k)]
    return out
def polar(loop, c, n):
    """resample a star-shaped loop (u, v) about centre c at n equal polar angles (loop densified first: straight edges
       must not be interpolated in r across a large angular gap)"""
    cu, cv = c; A = []
    for (u, v) in densify(loop): A.append((math.atan2(v-cv, u-cu), math.hypot(u-cu, v-cv)))
    A.sort(); A = [(a-2*math.pi, r) for a, r in A[-2:]]+A+[(a+2*math.pi, r) for a, r in A[:2]]
    out = []
    for k in range(n):
        t = -math.pi+2*math.pi*k/n
        for i in range(1, len(A)):
            if t <= A[i][0]:
                f = (t-A[i-1][0])/max(A[i][0]-A[i-1][0], 1e-9); r = A[i-1][1]+f*(A[i][1]-A[i-1][1]); break
        out.append((cu+r*math.cos(t), cv+r*math.sin(t)))
    return out

# ------------------------------------------------------------------ evaluated fuselage skin (checks / surface sampling)
dg = bpy.context.evaluated_depsgraph_get()
def ev_bvh(names, mats_skip=()):
    V = []; F = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world; off = len(V)
        V += [M @ v.co for v in me.vertices]; F += [tuple(off+i for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F) if F else None
FUS = ev_bvh(["FUS_Body"])
def skin_x(y, z, sx):
    """outer skin point at (STA y, WL z) on side sx"""
    h = FUS.ray_cast(Vector((sx*3.0, y, z)), Vector((-sx, 0, 0)), 4.0)
    return h[0].x if h[0] is not None else None
def signed_out(p):
    loc, nrm, idx, d = FUS.find_nearest(p, 0.6)
    if loc is None: return 9.0, 9.0
    return (p-loc).dot(nrm), d

# ------------------------------------------------------------------ animation helpers
F0, F1 = 0, 100
def cl(t): return min(max(t, 0.0), 1.0)
def ss(t): t = cl(t); return t*t*(3-2*t)
def rp(f, a, b): return ss((f-a)/(b-a))
def start_anim(ob):
    if ob.animation_data: ob.animation_data_clear()
def finish_anim(ob, anim):
    nm = f"{anim}_{ob.name}"
    ad = ob.animation_data
    if ad is None or ad.action is None: return None
    a_old = bpy.data.actions.get(nm)
    if a_old and a_old != ad.action: bpy.data.actions.remove(a_old)
    ad.action.name = nm; ob["anim"] = anim; return nm
def kf(ob, f, loc=False, rot=False, scl=False):
    if loc: ob.keyframe_insert('location', frame=f)
    if rot: ob.keyframe_insert('rotation_quaternion' if ob.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
    if scl: ob.keyframe_insert('scale', frame=f)
FR_STEP = 2
FRAMES = list(range(F0, F1+1, FR_STEP))
anims = {}

# ================================================================== 1. PASSENGER / CREW DOOR (airstair)
# FCOM: unlocked from outside by pressing the forward end of the flush handle (it deflects out) and turning it CCW (up);
# then "when pushed out of the closed position the door continues to open under its own weight supported by gas springs.
# The handrail unfolds while opening.  The door locks in the full open position."  Film PDROpeou: handle frames 30-56, the
# whole door first moves OUT of the frame (plug, frames 64-80), then rotates down about the sill (84-132, ~6 s); the bottom
# flip step is unfolded by hand at the end (frames 132-150).  Hinge angle 130 deg (v1, INFERRED from TMJ Fig. 6).
door = bpy.data.objects["DOOR_Main_L"]; lever = bpy.data.objects.get("DOOR_MainHandleLever_L")
rails = bpy.data.objects.get("DOOR_MainRails_L"); rails_st = bpy.data.objects.get("DOOR_MainRailsStowed_L")
flip = bpy.data.objects.get("DOOR_MainFlipStep_L")
ANG = math.radians(door.get("open_angle_deg", 130.0))
door.rotation_mode = 'XYZ'; door.rotation_euler = (0, 0, 0); vl.update()
L0 = door.location.copy()
UNSEAT = Vector((0.025, 0.0, -0.010))     # plug: door out of the frame stops before it swings (film) - amount ESTIMATED
def main_swing(f): return rp(f, 16, 92)
SWAP = None; SWAP_DEG = float(door.get("rail_swap_deg", 70.0))     # v1.3: from build_door (door_geom.RAIL_SWAP_DEG)
for f in range(16, 93):
    if math.degrees(ANG*main_swing(f)) >= SWAP_DEG: SWAP = f; break
for o in (door, lever, rails, rails_st, flip):
    if o: start_anim(o); o.hide_viewport = False; o.hide_render = False
if lever:
    lever.rotation_mode = 'QUATERNION'; q_lv = lever.matrix_basis.to_quaternion()
if flip: flip.rotation_mode = 'XYZ'
for f in FRAMES+[SWAP-1, SWAP+1]:
    door.location = L0+UNSEAT*rp(f, 10, 16); door.rotation_euler = (0.0, ANG*main_swing(f), 0.0); kf(door, f, loc=True, rot=True)
    if lever:   # pop the aft end out 8 deg (PUSH end), then turn 90 deg CCW (up) about the skin normal (lever local Z)
        q = q_lv @ Quaternion((0, 0, 1), math.radians(90.0)*rp(f, 4, 10)) @ Quaternion((0, 1, 0), math.radians(-8.0)*rp(f, 0, 4))
        lever.rotation_quaternion = q; kf(lever, f, rot=True)
    if rails:   # visibility swap by scale (MSFS-safe): open rails appear as the door passes SWAP_DEG ("handrail unfolds while opening")
        s = 1.0 if f > SWAP else (0.0 if f < SWAP else 0.5); rails.scale = (s, s, s); kf(rails, f, scl=True)
    if rails_st:
        s = 0.0 if f > SWAP else (1.0 if f < SWAP else 0.5); rails_st.scale = (s, s, s); kf(rails_st, f, scl=True)
    if flip: flip.rotation_euler = (0.0, math.radians(-90.0)*(1.0-rp(f, 92, 100)), 0.0); kf(flip, f, rot=True)
anims['door_main'] = [finish_anim(o, 'door_main') for o in (door, lever, rails, rails_st, flip) if o]
door["anim_seconds"] = 10.0
door["anim_note"] = ("door_main 0-100: 0-4 handle pops out at the aft end, 4-10 handle turns 90 deg up (UNLOCKED), 10-16 plug unseat "
                     "(door out 25 mm / down 10 mm), 16-92 swing 0->130 deg about the sill, rails swap at %.0f deg (frame %d), 92-100 flip "
                     "step unfolds.  Film PDROpeou: handle ~3 s, plug+swing ~6 s, flip step by hand." % (SWAP_DEG, SWAP))
checks['main_swap_frame'] = SWAP

# ================================================================== 2. PARALLEL-ARM PLUG DOORS (baggage LH, galley service RH)
# FCOM: "Pull the door and swing it back maintaining the door parallel to the fuselage. Push the door outward and aftward until
# it is locked in the full open position."  Inside (service door): the internal handle "will unlatch the door and cause it to be
# lifted out of the door frame".  Films CDROpe (outside, frames 61-127) / SDROpein (inside, 41-68): the door moves out first, then
# aft, and stops with its forward edge at the aft jamb, standing a little off the skin.  CDRClo 76-88: ONE white hinge-arm plate
# (2x2 lightening holes) at mid height, from the aft jamb post to the door's forward part.
# Model: vertical-axis arm, pivot just inside the aft jamb, attach at the door's centre STA (so 180 deg of arm = one door width
# aft); the door only translates.  Arm end angle chosen so the door clears the skin by >= 30 mm.  Arm shape: dog-leg so it
# leaves the opening before running aft (no skin penetration).  Pivot depth, elbow, plate size ESTIMATED.
def arm_door(name, side, W, H, anim, seconds, DP=0.040, e=0.060, arm_z=None, p_off=0.025, hp=0.16, holes=True, src=None):
    d = bpy.data.objects[name]; sx = 1 if side == 'L' else -1
    start_anim(d); d.rotation_mode = 'XYZ'; d.rotation_euler = (0, 0, 0); vl.update()
    O = d.location.copy(); yA = O.y+W/2                                      # aft jamb (door aft edge)
    zc = O.z; za = zc if arm_z is None else arm_z                            # arm height (v1.2: per door)
    xP = skin_x(yA+0.012, za, sx)                                           # skin at the arm height just aft of the door
    xA = O.x if arm_z is None else xP                                       # door origin = outer skin at its centre
    P = Vector((xP-sx*DP, yA-p_off, za)); A0 = Vector((xA-sx*DP, O.y, za))
    v0 = A0-P; v0.z = 0.0
    def rotz(v, th): c, s = math.cos(th), math.sin(th); return Vector((v.x*c-v.y*s, v.x*s+v.y*c, v.z))
    def disp(th): return rotz(v0, sx*th)-v0
    # door vertices (world, closed) + the door's furnishing children (inner lining etc. - v1.2), not its arm bracket
    DV = [d.matrix_world @ v.co for v in d.data.vertices]
    for ch in d.children:
        if ch.type == 'MESH' and 'Arm' not in ch.name:
            DV += [ch.matrix_world @ v.co for v in ch.data.vertices]; checks[name+'_solve_includes'] = checks.get(name+'_solve_includes', [])+[ch.name]
    LIFT_O = Vector((sx*0.025, 0.0, 0.0)); LIFT_U = Vector((0.0, 0.0, 0.020))   # "lifted out of the door frame": out, then up - ESTIMATED
    LIFT = LIFT_O+LIFT_U
    def clear_out(p):
        """|x| of p beyond the outer skin at its (STA, WL); None over the opening (no skin there)"""
        if p.y < yA+0.015 and p.y > O.y-W/2-0.015 and abs(p.z-zc) < H/2+0.015: return None
        x = skin_x(p.y, p.z, sx)
        return None if x is None else sx*(p.x-x)
    th_f = None; rep = []
    for deg in range(178, 139, -1):
        D = disp(math.radians(deg))+LIFT; mind = 9.0
        for p in DV[::2]:
            c = clear_out(p+D)
            if c is not None: mind = min(mind, c)
        rep.append((deg, round(mind, 4)))
        if mind >= 0.030: th_f = math.radians(deg); break
    if th_f is None: th_f = math.radians(165.0); warn.append(name+": no clear end angle, 165 used")
    checks[name+'_end_deg'] = round(math.degrees(th_f), 1); checks[name+'_end_clear_m'] = rep[-1][1]
    # ---- arm (built closed, origin on the pivot, rotates about world Z)
    o_dir = Vector((sx, 0, 0)); tp = 0.012                         # DP pivot/attach depth, e elbow, hp plate height - ESTIMATED
    Qc = P+rotz(o_dir*e, -sx*th_f)                                        # elbow in the closed pose
    path = [P, Qc, A0]
    mb = MB()
    for a, b in zip(path[:-1], path[1:]):
        t = (b-a); t.z = 0.0; Lseg = t.length; t.normalize(); nrm = Vector((0, 0, 1)).cross(t)
        V, F = box(0.5*(a+b), t, nrm, Vector((0, 0, 1)), Lseg/2+0.008, tp/2, hp/2); mb.add(V, F, M_ARM)
    # lightening holes 2x2 on the long segment (dark discs both faces)
    t = (A0-Qc); t.z = 0.0; Lg = t.length; t.normalize(); nrm = Vector((0, 0, 1)).cross(t)
    for fu in ((0.33, 0.66) if holes else ()):
        for fz in (-0.035, 0.035):
            c = Qc+t*(Lg*fu)+Vector((0, 0, fz))
            for sg in (-1, 1):
                V, F = cyl(c+nrm*sg*(tp/2-0.0003), c+nrm*sg*(tp/2+0.0004), min(0.022, Lg*0.09), n=16); mb.add(V, F, M_HOLE)
    V, F = cyl(P-Vector((0, 0, hp/2+0.01)), P+Vector((0, 0, hp/2+0.01)), 0.016); mb.add(V, F, M_ARM)          # pivot barrel
    V, F = cyl(A0+Vector((0, 0, 0.012)), A0+Vector((0, 0, hp/2)), 0.014); mb.add(V, F, M_ARM)               # door-end barrel (upper)
    V, F = cyl(A0-Vector((0, 0, hp/2)), A0-Vector((0, 0, 0.012)), 0.014); mb.add(V, F, M_ARM)               # door-end barrel (lower)
    arm = mb.build(name.replace("DOOR_", "DOOR_").replace("_"+side, "")+"Arm_"+side, [C_DOORS], origin=Matrix.Translation(P), sharp=40)
    arm["detail"] = src or (f"Hinge arm of the {name} (film CDRClo: white plate with 2x2 lightening holes from the aft jamb post to the door). "
                            "Pivot just inside the aft jamb, vertical axis; dog-leg shape and size ESTIMATED")
    arm.rotation_mode = 'XYZ'
    # fixed jamb post + door bracket
    mb = MB(); V, F = box(P+Vector((sx*0.012, 0.0, 0.0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.022, 0.018, hp/2+0.06); mb.add(V, F, M_ARM)
    V, F = cyl(P-Vector((0, 0, hp/2+0.05)), P+Vector((0, 0, hp/2+0.05)), 0.006); mb.add(V, F, M_STEEL)
    fit = mb.build(name.replace("_"+side, "")+"ArmFitting_"+side, [C_DOORS], origin=Matrix.Translation(P))
    fit["detail"] = "fixed hinge post on the aft door-frame jamb carrying the arm pivot (film CDRClo) - size ESTIMATED"
    mb = MB(); xin = xA-sx*0.019
    V, F = box(Vector((0.5*(xin+A0.x), A0.y, za)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), abs(xin-A0.x)/2+0.004, 0.022, 0.010); mb.add(V, F, M_ARM)
    V, F = cyl(A0-Vector((0, 0, 0.011)), A0+Vector((0, 0, 0.011)), 0.014); mb.add(V, F, M_ARM)
    V, F = cyl(A0-Vector((0, 0, hp/2+0.004)), A0+Vector((0, 0, hp/2+0.004)), 0.005); mb.add(V, F, M_STEEL)
    brk = mb.build(name.replace("_"+side, "")+"ArmBracket_"+side, [C_DOORS], origin=Matrix.Translation(A0)); parent_keep(brk, d)
    brk["detail"] = "door-side hinge bracket + pin for the arm (child of the door) - ESTIMATED"
    # ---- keys
    start_anim(arm)
    for f in FRAMES:
        th = th_f*rp(f, 12, 100); lift = LIFT_O*rp(f, 0, 6)+LIFT_U*rp(f, 6, 12)
        d.location = O+lift+disp(th); kf(d, f, loc=True)
        arm.location = P+Vector((0, 0, lift.z)); arm.rotation_euler = (0.0, 0.0, sx*th); kf(arm, f, loc=True, rot=True)
    anims[anim] = [finish_anim(d, anim), finish_anim(arm, anim)]
    d["anim_seconds"] = seconds
    d["anim_note"] = (f"{anim} 0-100: 0-6 out of the frame 25 mm, 6-12 up 20 mm, 12-100 arm swings 0->{math.degrees(th_f):.0f} deg "
                      "about its pivot on the aft jamb; the door only translates (stays parallel to the fuselage)")
    d["open_motion"] = ("Plug door on a hinge arm: lifts out of the frame, then swings outward and aft staying parallel to the fuselage "
                        "(FCOM; films CDROpe/SDROpein). Animated: translation only, arm DOOR_*Arm rotates about world Z at its pivot.")
    # arm clearance at the end pose: arm vertices aft of the jamb must be outside the skin
    vl.update(); arm.location = P; arm.rotation_euler = (0, 0, sx*th_f); vl.update()
    bad = 0; worst = 9.0
    for v in arm.data.vertices:
        p = arm.matrix_world @ v.co
        if p.y > yA+0.015:
            x = skin_x(p.y, p.z, sx)
            if x is not None:
                c = sx*(p.x-x); worst = min(worst, c)
                if c < 0.002: bad += 1
    checks[name+'_arm_in_skin_verts'] = bad; checks[name+'_arm_min_clear_m'] = round(worst, 4)
    arm.rotation_euler = (0, 0, 0); arm.location = P
    return th_f
arm_door("DOOR_Baggage_L", 'L', 0.94, 1.59, "door_baggage", 7.0)
# v1.2: service-door arm = the bar seen across the door's inner lining in the author's galley photo (lower third, ~WL 2.30): it lies just
# inboard of the lining when closed, pivot on the aft jamb face of the clear opening; a bar, not the baggage door's plate.
arm_door("DOOR_Service_R", 'R', 0.64, 1.41, "door_service", 4.0, DP=0.050, e=0.060, arm_z=2.300, p_off=0.084, hp=0.045, holes=False,
         src="Hinge arm of the galley service door = the bar across the door's inner lining in the author's galley photo (lower third): lies "
             "just inboard of the lining when closed; pivot on the aft jamb face of the clear opening (TCDS 0.508), vertical axis; "
             "height WL 2.30, section, dog-leg ESTIMATED")

# ================================================================== 3. TYPE III EXITS (plug hatches, LH aft / RH fwd)
# FCOM: "Take hold of the emergency exit panel with the upper red lever and the lower grip. Pull the red lever down to the OPEN
# position and tilt the top half of the emergency exit hatch inwards the cabin. Lift the exit panel upwards and pull it inwards."
# Film EmExiOpe: cover off + handle down (frames 1-44), top tilts in (50-80), lifted and pulled in (87-118); the removed hatch
# carries a deep frame and its own inner lining panel with the window reveal.
LIN = CG['liner_inset']
def hatch_trim(name, side, cSTA):
    h = bpy.data.objects[name]; sx = 1 if side == 'L' else -1
    cWL = 2.694; Wh, Hh, Rh = 0.560, 0.970, 0.090
    hb = ev_bvh([name])
    def outer(y, z):
        r = hb.ray_cast(Vector((sx*3.0, y, z)), Vector((-sx, 0, 0)), 4.0)
        if r[0] is not None: return r[0]
        q = Vector((sx*math.sqrt(max(1.44-(z-2.5)**2, 0.0))+sx*0.05, y, z))          # outside the shell -> nearest = outer face
        loc, nrm, idx, d = hb.find_nearest(q, 0.3); return loc
    def radial(p): u = Vector((p.x, 0.0, p.z-2.5)); return u.normalized()
    win_c = (cSTA, CG['WIN_WL'] if 'WIN_WL' in CG else 2.757)
    N = 96
    TR = polar(rrect(cSTA, cWL, Wh-0.010, Hh-0.010, Rh-0.005, n=10), win_c, N)    # trim outline (5 mm inside the hatch edge)
    WN = polar(oval(win_c[0], win_c[1], 0.25+0.016, 0.40+0.016, n=64), win_c, N)  # window reveal (8 mm round the glass)
    def depth_pts(loop, inset_fn):
        out = []
        for (y, z) in loop:
            po = outer(y, z)
            if po is None: return None
            out.append(po-radial(po)*inset_fn(po.z))
        return out
    sk_in = depth_pts(TR, lambda z: 0.020)                      # hatch skin inner face along the outline
    tr_f = depth_pts(TR, lambda z: LIN(z))                      # trim cabin face
    tr_b = depth_pts(TR, lambda z: LIN(z)-0.008)                # trim back face
    wn_f = depth_pts(WN, lambda z: LIN(z)); wn_b = depth_pts(WN, lambda z: LIN(z)-0.008)
    wn_g = depth_pts(WN, lambda z: 0.024)                       # reveal runs out to just behind the glass
    if None in (sk_in, tr_f, tr_b, wn_f, wn_b, wn_g): warn.append(name+": trim sampling miss"); return None
    mb = MB()
    V, F = loop_tube([sk_in, tr_b], False, False); mb.add(V, F, M_LINER)        # deep frame (tunnel) skin -> trim
    V, F = loop_tube([tr_f, wn_f], False, False); mb.add(V, F, M_LINER)          # trim panel cabin face
    V, F = loop_tube([wn_b, tr_b], False, False); mb.add(V, F, M_LINER)          # trim back face
    V, F = loop_tube([tr_b, tr_f], False, False); mb.add(V, F, M_LINER)          # trim outer edge
    V, F = loop_tube([wn_f, wn_g], False, False); mb.add(V, F, M_LINER)          # window reveal
    # red handle under the cover (top centre) + lower grip (FCOM / film)
    def on_trim(y, z, off):
        po = outer(y, z); u = radial(po); return po-u*(LIN(po.z)+off), u
    top = cWL+Hh/2
    pc, u = on_trim(cSTA, top-0.085, 0.004)
    ay = Vector((0, 1, 0)); az = u.cross(ay).normalized()
    V, F = box(pc, -u, ay, az, 0.004, 0.090, 0.050); mb.add(V, F, M_PLAC)        # cover "REMOVE COVER AND PULL HANDLE"
    pr, _ = on_trim(cSTA, top-0.050, 0.012)
    V, F = cyl(pr-ay*0.07, pr+ay*0.07, 0.009); mb.add(V, F, M_RED)                 # red lever bar (above the cover)
    pg, _ = on_trim(cSTA, cWL-Hh/2+0.10, 0.002)
    V, F = box(pg, -u, ay, az, 0.004, 0.070, 0.018); mb.add(V, F, M_DARK)          # lower grip recess
    o = mb.build(name+"_Trim", [C_DOORS], sharp=40); parent_keep(o, h)
    o["detail"] = ("Inner trim of the plug Type III exit: deep frame from the hatch skin to the cabin lining, lining panel with the "
                   "window reveal, red handle under its placard cover at the top, grip recess at the bottom (FCOM; film EmExiOpe "
                   "frames 1-118). Depth = cabin lining law; handle/cover/grip sizes ESTIMATED")
    # enlarge the lining cutter to the trim outline + 5 mm so the hatch + trim can be pulled into the cabin
    cut = bpy.data.objects.get("CUTC_Door_"+("L2" if side == 'L' else "R1"))
    if cut:
        loop = rrect(cSTA, cWL, Wh+0.002, Hh+0.002, Rh+0.001, n=10); n = len(loop)
        xa, xb = (0.4, 1.4) if sx > 0 else (-1.4, -0.4)
        Vc = [(xa, y, z) for (y, z) in loop]+[(xb, y, z) for (y, z) in loop]
        Fc = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]+[tuple(reversed(range(n))), tuple(range(n, 2*n))]
        me = cut.data; me.clear_geometry(); me.from_pydata([tuple(cut.matrix_world.inverted() @ Vector(v)) for v in Vc], [], Fc); me.update()
        cut["detail"] = "lining cut-out = Type III hatch outline + 1 mm (door_anim v1: the hatch carries its own trim panel)"
    return o
trims = {}
for nm, sd, y in (("HATCH_TypeIII_L", 'L', 11.962), ("HATCH_TypeIII_R", 'R', 5.450)):
    trims[nm] = hatch_trim(nm, sd, y)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def typeiii(name, side, anim):
    """v2 (cabin fit check): the plug hatch is tilted, lifted and pulled in only as far as the seats allow (solved against the
       INT_Seats objects of build_cabin2.py, step 20), then removed (scale 0) - the passenger lifts it out / throws it out."""
    h = bpy.data.objects[name]; sx = 1 if side == 'L' else -1
    start_anim(h); h.rotation_mode = 'XYZ'; h.rotation_euler = (0, 0, 0); h.scale = (1, 1, 1); vl.update()
    O = h.location.copy(); zb = 2.694-0.485
    hb = ev_bvh([name]); r = hb.ray_cast(Vector((sx*3.0, O.y, zb+0.012)), Vector((-sx, 0, 0)), 4.0)
    xb = r[0].x if r[0] is not None else O.x
    B = Vector((xb-sx*LIN(zb), O.y, zb))                                     # tilt about the trim's inner bottom edge
    TILT = math.radians(12.0); LIFTZ = 0.030
    def pose(f, pull):
        a = TILT*rp(f, 12, 40); phi = -sx*a; R = Matrix.Rotation(phi, 3, 'Y')
        lift = LIFTZ if pull >= 0.15 else 0.0                   # only lifted when it can be pulled clear of the opening
        org = B+R @ (O-B)+Vector((-sx*0.008*rp(f, 4, 12), 0, 0))+Vector((0, 0, lift*rp(f, 40, 55)))+Vector((-sx*pull*rp(f, 55, 80), 0, 0))
        return org, phi
    # local meshes of the hatch and its trim (child) for the clearance solve
    dg_ = bpy.context.evaluated_depsgraph_get()
    def local(o):
        oe = o.evaluated_get(dg_); me = oe.to_mesh(); V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        oe.to_mesh_clear(); return V, F
    parts = [(Matrix.Identity(4), local(h))]
    tr = bpy.data.objects.get(name+"_Trim")
    if tr: parts.append((tr.matrix_parent_inverse @ tr.matrix_basis, local(tr)))
    def world_bvh(f, pull):
        org, phi = pose(f, pull); M = Matrix.Translation(org) @ Matrix.Rotation(phi, 4, 'Y'); V = []; F = []
        for (Mc, (Vl, Fl)) in parts:
            off = len(V); MM = M @ Mc; V += [MM @ v for v in Vl]; F += [tuple(off+i for i in fc) for fc in Fl]
        return BVHTree.FromPolygons(V, F)
    def static(names):
        out = {}
        for o in names:
            if o is None: continue
            oe = o.evaluated_get(dg_); me = oe.to_mesh(); M = o.matrix_world
            out[o.name] = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
        return out
    seats = static(list(bpy.data.collections['INT_Seats'].objects) if 'INT_Seats' in bpy.data.collections else [])
    solid = seats                                              # solved against the seats; bins / frames reported
    bins = static([bpy.data.objects.get('CAB_Bin_L'), bpy.data.objects.get('CAB_Bin_R')])
    def clashes(pull, trees, frames, first=False):
        hit = {}
        for f in frames:
            wb = world_bvh(f, pull)
            for n, t in trees.items():
                k = len(wb.overlap(t))
                if k:
                    hit.setdefault(n, []).append(f)
                    if first: return hit
        return hit
    # largest pull, then largest tilt, that clears the seats (the bins are reported, not solved - open item)
    PULL = 0.45; TILT = math.radians(12.0); ok = not seats
    if seats:
        for pull in [0.45-0.025*k for k in range(18)]+[0.01, 0.0]:
            for td in (12.0, 10.0, 8.0, 6.0, 4.0, 2.0, 0.0):
                TILT = math.radians(td)
                if not clashes(pull, solid, range(80, 11, -4), first=True): PULL = pull; ok = True; break
            if ok: break
        if not ok: PULL = 0.0; TILT = math.radians(12.0)
    checks[name+'_pull'] = round(PULL, 3); checks[name+'_tilt_deg'] = round(math.degrees(TILT), 1); checks[name+'_solved'] = ok
    checks[name+'_seat_clash_at_pull'] = clashes(PULL, solid, range(0, 81, 4)) if seats else {}
    checks[name+'_bin_clash_at_pull'] = clashes(PULL, bins, range(0, 81, 4))
    for f in FRAMES:
        org, phi = pose(min(f, 80), PULL)
        h.location = org; h.rotation_euler = (0.0, phi, 0.0); h.scale = (1, 1, 1) if f <= 80 else (0, 0, 0)
        kf(h, f, loc=True, rot=True, scl=True)
    h.scale = (1, 1, 1)
    anims[anim] = [finish_anim(h, anim)]
    h["anim_seconds"] = 6.0
    h["anim_pull"] = round(PULL, 3)
    h["anim_tilt_deg"] = round(math.degrees(TILT), 1)
    h["anim_note"] = (f"{anim} 0-100: 4-12 handle pulled (hatch off its seal 8 mm), 12-40 top tilts {math.degrees(TILT):.0f} deg into the cabin about the "
                      f"inner bottom edge, 40-55 lifted 30 mm, 55-80 pulled {PULL:.2f} m into the cabin (as far as the seats allow - "
                      "cabin fit check), 82-100 removed (scale 0: lifted out / thrown out by the passenger). FCOM sequence; film EmExiOpe")
typeiii("HATCH_TypeIII_L", 'L', "hatch_typeiii_l")
typeiii("HATCH_TypeIII_R", 'R', "hatch_typeiii_r")

# ================================================================== 4. CREW (ROOF) HATCH
# FCOM: opened from inside only: remove the cover, hold the hatch by the hand grip, pull the handle forward to OPEN, "pull the
# crew hatch inwards into the flight compartment".  Film HDROpein shows only the handle.  Motion INFERRED: drop out of the frame,
# then lowered with the aft edge tipping down.
hr = bpy.data.objects["HATCH_Roof"]; start_anim(hr); hr.rotation_mode = 'XYZ'; hr.rotation_euler = (0, 0, 0); vl.update()
Oh = hr.location.copy(); Pf = Vector((0.0, 4.575-0.247, 3.70))                 # forward edge (v0.65d: hatch centre 4.520 -> 4.575)
for f in FRAMES:
    b = math.radians(-25.0)*rp(f, 30, 100); R = Matrix.Rotation(b, 3, 'X')
    org = Pf+R @ (Oh-Pf)+Vector((0, 0, -0.030*rp(f, 15, 30)-0.30*rp(f, 30, 100)))
    hr.location = org; hr.rotation_euler = (b, 0.0, 0.0); kf(hr, f, loc=True, rot=True)
anims['hatch_crew'] = [finish_anim(hr, 'hatch_crew')]
hr["anim_seconds"] = 4.0
hr["anim_note"] = "hatch_crew 0-100: 15-30 drops 30 mm out of the frame, 30-100 lowered 0.30 m with the aft edge tipping 25 deg down - INFERRED"
hr["open_motion"] = "Crew escape hatch, opened from inside only: pulled down into the flight compartment (FCOM)."

# ================================================================== 5. single-hinge service doors not baked before
def hinge_x(name, anim, deg, seconds):
    o = bpy.data.objects.get(name)
    if o is None: return
    start_anim(o); o.rotation_mode = 'XYZ'; x0 = o.get("rest_rot_x", o.rotation_euler.x); o["rest_rot_x"] = x0
    for f in FRAMES:
        o.rotation_euler.x = x0+math.radians(deg)*rp(f, 0, 100); kf(o, f, rot=True)
    o.rotation_euler.x = x0
    anims[anim] = [finish_anim(o, anim)]; o["anim_seconds"] = seconds
rf = bpy.data.objects.get("DOOR_Refuel_R")
hinge_x("DOOR_Refuel_R", "door_refuel", rf.get("open_deg", -78.0) if rf else -78.0, 2.0)
hinge_x("FUS_ExtPwrDoor", "door_extpwr", 180.0, 2.0)

# ================================================================== checks at the open pose (frame 100) and closed (frame 0)
_BVH = {}
def obj_bvh(o):
    if o.name in _BVH: return _BVH[o.name]
    oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    _BVH[o.name] = BVHTree.FromPolygons(V, F); return _BVH[o.name]
scn.frame_set(100); vl.update()
def overlaps(a_names, b_names):
    out = {}
    for an in a_names:
        a = bpy.data.objects.get(an)
        if a is None: continue
        ba = obj_bvh(a)
        for bn in b_names:
            b = bpy.data.objects.get(bn)
            if b is None or b == a or b.type != 'MESH': continue
            k = len(ba.overlap(obj_bvh(b)))
            if k: out[an+'/'+bn] = k
    return out
cab = [o.name for o in bpy.data.collections['INT_Cabin'].all_objects]
ck = [o.name for o in bpy.data.collections['INT_Cockpit'].all_objects] if 'INT_Cockpit' in bpy.data.collections else []
checks['open_roofhatch_vs_cockpit'] = overlaps(["HATCH_Roof"], ck+["FUS_Body", "FUS_Dorsal"])
checks['open_armdoors_vs_body'] = overlaps(["DOOR_Baggage_L", "DOOR_Service_R", "DOOR_BaggageArm_L", "DOOR_ServiceArm_R"], ["FUS_Body"])
scn.frame_set(80); vl.update(); _BVH.clear()                      # Type III: last visible frame (removed from 82)
checks['open_typeiii_vs_cabin'] = overlaps(["HATCH_TypeIII_L", "HATCH_TypeIII_L_Trim", "HATCH_TypeIII_R", "HATCH_TypeIII_R_Trim"], cab+["FUS_Body"])
scn.frame_set(0); vl.update(); _BVH.clear()
checks['closed_trims_vs_cabin'] = overlaps(["HATCH_TypeIII_L_Trim", "HATCH_TypeIII_R_Trim"], cab)
checks['closed_arms_vs_cabin'] = overlaps(["DOOR_BaggageArm_L", "DOOR_ServiceArm_R", "DOOR_BaggageArmBracket_L", "DOOR_ServiceArmBracket_R"], cab+["FUS_Body"])
checks['anims'] = anims; checks['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks, "warn": warn}
