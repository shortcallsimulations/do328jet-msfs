# DO328JET - MSFS 2024 EXPORT (sim drop v0.1, 2026-10-06; v0.5 emissive gauge screens; v0.6 live overhead controls).  Run from a bpy.app.timers callback (_msfsrun.py), ~5-10 min.
# Builds two export scenes from the working scene WITHOUT touching it (copies with modifiers applied), generates the sim
# animations, and writes glTF Separate files with Blender's own glTF exporter (the MSFS plugin only supports <= 4.5):
#   DO328JET_Exterior.gltf/.bin   collections EXT (+ EXT_Details), minus cutters / bake sources / references
#   DO328JET_Interior.gltf/.bin   collections INT_Cabin + INT_Cockpit
# Frame / units: glTF is +Y up, +Z forward, +X left, metres - the Blender frame (X = BL +left, Y = STA aft, Z = WL) exports
# 1:1 with "+Y up".  MSFS model centre = MSFS datum = REF below (25 % MAC, centreline, fuselage centre line WL 2.50);
# every .cfg position is relative to it (reference_datum_position = 0, 0, 0).
# Animations (one glTF animation per clip, every clip keyed 0..100, sampled every frame, linear):
#   - door / hatch / seat clips: sampled from the working scene's actions (door_anim.py, build_cabin2, build_cockpit2)
#   - control surfaces, flaps, spoilers, elevator trim tabs: rotation about each part's hinge axis (local X; rudder Z)
#   - gear: NLG with nlg_geom.solve_pose (doors, drag strut, links); MLG with the planar solver below (leg, trailing arm,
#     shock, side strut, actuator, door rod, 3 doors as a four-bar).  0-50 = retracted -> extended (shock extended),
#     50-100 = shock compression 0 -> max (MSFS: (CONTACT POINT POSITION + CONTACT POINT COMPRESSION) / 2)
#   - nose-wheel steering (+-60 deg) and wheel spin (0-100 = one turn)
# Static parts are merged per group and split so no mesh exceeds MAXV vertices.
# v1.10 wing flex (flex_wire in post): the static wing-side groups are skinned to spanwise station joints, the moving wing
# parts ride on follower nodes; clips wing_flex_l / wing_flex_r (50 = as modelled, 0 / 100 = tip -/+ FLEX['d_max']).
# v1.11 boot inflation (in flex_wire): de-icer boots in their own groups wboot / tboot, skinned to scale-about-the-LE joints
# (children of the flex station joints on the wing); clips boot_1 .. boot_5 = the F-IR p15 boot groups (0 deflated, 100 inflated).
import bpy, bmesh, math, json, os, re, time
from mathutils import Vector, Matrix, Quaternion
SCR = r"C:\dev\do328jet\blender"
OUT_DIR = globals().get('OUT_DIR', r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\model")
DO_EXPORT = globals().get('DO_EXPORT', True)
REF = Vector((0.0, 9.887, 2.50))                       # MSFS datum: STA 9.887 = LEMAC 9.378 + 0.25 x 2.037 (TCDS), WL 2.50
T_REF = Matrix.Translation(-REF)
MAXV = 45000                                           # Blender vertices per exported mesh (glTF splits per material)
FRAMES = list(range(0, 101))
T0 = time.time(); RES = {'warn': [], 'checks': {}, 'clips': {}}
src = bpy.context.scene; vl = bpy.context.view_layer
EXCL = re.compile(r'^(CUT|BAKE_|REF_|BP_|PrevCam|CmpCam)')
def log(k, v): RES['checks'][k] = v
def sname(n): return re.sub(r'[^A-Za-z0-9_]', '_', n)

# =====================================================================================================  1. object sets
def coll_objs(names):
    out = []
    for n in names:
        c = bpy.data.collections.get(n)
        if c: out += list(c.all_objects)
    return out
def usable(o): return o.type == 'MESH' and not EXCL.match(o.name) and not o.hide_render and len(o.data.polygons) > 0
EXT = {o.name: o for o in coll_objs(['EXT', 'EXT_Details']) if usable(o)}
INT = {o.name: o for o in coll_objs(['INT_Cabin', 'INT_Cockpit']) if usable(o) and o.name not in EXT}
log('n_ext_src', len(EXT)); log('n_int_src', len(INT))
src.frame_set(0); vl.update()
REST = {n: o.matrix_world.copy() for n, o in list(EXT.items())+list(INT.items())}

# =====================================================================================================  2. clips: world matrices per frame
CLIPS = {}            # clip -> {object name: [world matrix per frame]}   (only objects that move in that clip)
def clip_add(clip, name, mats):
    CLIPS.setdefault(clip, {})[name] = mats
# --- 2a. existing actions (sampled from the working scene)
ACT_OBJ = {}
for o in list(EXT.values())+list(INT.values()):
    ad = o.animation_data
    if ad and ad.action:
        a = ad.action.name; clip = a[:-len(o.name)-1] if a.endswith('_'+o.name) else (o.get('anim') or a)
        ACT_OBJ[o.name] = sname(str(clip))
def descendants(name, pool):
    out = []
    for o in pool.values():
        p = o.parent
        while p is not None:
            if p.name == name: out.append(o.name); break
            p = p.parent
    return out
POOL = dict(EXT); POOL.update(INT)
SAMPLE = set(ACT_OBJ)
for n in list(ACT_OBJ): SAMPLE |= set(descendants(n, POOL))
samp = {n: [] for n in SAMPLE}
for f in FRAMES:
    src.frame_set(f)
    for n in SAMPLE: samp[n].append(POOL[n].matrix_world.copy())
src.frame_set(0); vl.update()
# v0.56 (cowl_anim.py: oil door on a cowl door): the scene plays every action at once, so an object animated in a clip other than
# its nearest animated ancestor's gets only its motion relative to that ancestor, re-attached to the ancestor's rest pose
def anim_anc(n):
    p = POOL[n].parent
    while p is not None and p.name in POOL:
        if p.name in ACT_OBJ: return p.name
        p = p.parent
    return None
def own(n, a, d):
    if not a or ACT_OBJ[a] == ACT_OBJ[n]: return samp[d]
    return [REST[a] @ samp[a][f].inverted() @ samp[d][f] for f in FRAMES]
for n, clip in ACT_OBJ.items():
    a = anim_anc(n)
    clip_add(clip, n, own(n, a, n))
    for d in descendants(n, POOL):
        if d not in ACT_OBJ: clip_add(clip, d, own(n, a, d))
log('sampled_clips', sorted(set(ACT_OBJ.values())))

# --- 2b. hinge rotations (control surfaces, flaps, spoilers, trim tabs)
def lerp_pw(f, a0, a50, a100):
    return a0+(a50-a0)*f/50.0 if f <= 50 else a50+(a100-a50)*(f-50)/50.0
def hinge_clip(clip, name, axis, fn):
    o = POOL.get(name)
    if o is None: RES['warn'].append("missing "+name); return
    W0 = REST[name]; ax = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}[axis]
    mats = [W0 @ Matrix.Rotation(math.radians(fn(f)), 4, ax) for f in FRAMES]
    clip_add(clip, name, mats)
    for d in descendants(name, POOL):                               # children ride along (merged or animated separately)
        L = W0.inverted() @ REST[d]; clip_add(clip, d, [m @ L for m in mats])
# MSFS conventions (SDK animation pages): 0 -> 100 = left aileron UP -> DOWN, right DOWN -> UP; elevator DOWN -> UP;
# rudder LEFT -> RIGHT; flaps / spoilers retracted -> extended.  Local axes: + about X = trailing edge up; rudder + Z = TE right.
hinge_clip('aileron_l', 'WING_Aileron_L', 'X', lambda f: lerp_pw(f, 30.0, 0.0, -25.0))
hinge_clip('aileron_r', 'WING_Aileron_R', 'X', lambda f: lerp_pw(f, -25.0, 0.0, 30.0))
for s in ('L', 'R'):
    hinge_clip('elevator', 'EMP_Elevator_'+s, 'X', lambda f: lerp_pw(f, -25.0, 0.0, 30.0))
    hinge_clip('elev_trim_tab', 'EMP_ElevTab_'+s, 'X', lambda f: lerp_pw(f, 6.5, 0.0, -10.0))    # nose-down trim = tab TE up
    hinge_clip('flaps_'+s.lower(), 'WING_Flap_'+s, 'X', lambda f: -32.0*f/100.0)
    hinge_clip('spoilers_gnd_'+s.lower(), 'WING_SpoilerGndIn_'+s, 'X', lambda f: 69.6*f/100.0)
    hinge_clip('spoilers_gnd_'+s.lower(), 'WING_SpoilerGndOut_'+s, 'X', lambda f: 69.6*f/100.0)
    hinge_clip('spoiler_roll_'+s.lower(), 'WING_SpoilerRoll_'+s, 'X', lambda f: 68.0*f/100.0)
hinge_clip('rudder', 'EMP_Rudder', 'Z', lambda f: lerp_pw(f, -24.0, 0.0, 24.0))
# elevator tabs are children of the elevators: their elevator-clip motion comes from hinge_clip('elevator') above, so the tab
# clip must be relative to a resting elevator - handled in 3 (local = parent-in-same-clip^-1 @ world).

# --- 2c. nose gear (nlg_geom solver)
NG = {}; exec(open(SCR+r"\nlg_geom.py", encoding="utf-8").read(), NG)
def _M16(l): return Matrix((l[0:4], l[4:8], l[8:12], l[12:16]))
NLG = {n: o for n, o in EXT.items() if 'nlg_part' in o.keys()}
def nlg_worlds(th, comp, steer, marched=None):
    D = marched if marched is not None else NG['solve_marched'](th, comp, steer)
    out = {}
    for n, o in NLG.items():
        d = D[o['nlg_part']]; sc = None
        if isinstance(d, tuple): d, sc = d
        if o['nlg_side'] == 'R': d = NG['mirror_M'](d)
        W = d @ _M16(list(o['ref_matrix']))
        if sc is not None: W = W @ Matrix.Diagonal((1.0, sc, 1.0, 1.0))
        out[n] = W
    return out
# timing: the Dornier films (nlg_pose.NLG_TIMING); p = 0 up -> 1 down
NLG_TIMING = [(0.00, 98.0), (0.14, 94.0), (0.31, 85.0), (0.44, 62.0), (0.62, 40.0), (0.84, 14.0), (1.00, 0.0)]
def nlg_theta(p):
    P = NLG_TIMING; p = min(max(p, 0.0), 1.0); xs = [a for a, b in P]; ys = [b for a, b in P]; n = len(P)
    d = [(ys[i+1]-ys[i])/(xs[i+1]-xs[i]) for i in range(n-1)]
    m = [d[0]]+[0.0 if d[i-1]*d[i] <= 0 else 2.0/(1.0/d[i-1]+1.0/d[i]) for i in range(1, n-1)]+[d[-1]]; m[0] = 0.0; m[-1] = 0.0
    k = max(i for i in range(n-1) if xs[i] <= p) if p < 1.0 else n-2
    h = xs[k+1]-xs[k]; t = (p-xs[k])/h
    return (2*t**3-3*t*t+1)*ys[k]+(t**3-2*t*t+t)*h*m[k]+(-2*t**3+3*t*t)*ys[k+1]+(t**3-t*t)*h*m[k+1]
NLG_RATIO = 1.5                                                     # max / static compression (contact point)
if NLG:
    seq = []
    for f in FRAMES:
        if f <= 50: th, comp = nlg_theta(f/50.0), 0.0
        else: th, comp = 0.0, NLG_RATIO*(f-50)/50.0                 # comp = 1 = static (at 50 + 50/ratio)
        seq.append(nlg_worlds(th, comp, 0.0))
    for n in NLG: clip_add('gear_nose', n, [s[n] for s in seq])
    # steering (static pose): frame f -> MSFS angle -60 + 1.2 f (+ = right turn); our steer + = nose wheel LEFT
    seq = [nlg_worlds(0.0, 1.0, -(-60.0+1.2*f)) for f in FRAMES]
    for n in NLG: clip_add('steer_nose', n, [s[n] for s in seq])
    log('nlg_parts', len(NLG))
else:
    RES['warn'].append("no NLG parts")

# --- 2d. main gear (planar solver from mlg_geom / build_mlg constants)
MG = {}; exec(open(SCR+r"\mlg_geom.py", encoding="utf-8").read(), MG)
SMIR = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
def mir(M): return SMIR @ M @ SMIR
def about(p, M): return Matrix.Translation(p) @ M @ Matrix.Translation(-p)
def roty(deg): return Matrix.Rotation(math.radians(deg), 4, 'Y')
def rotx(deg): return Matrix.Rotation(math.radians(deg), 4, 'X')
def ang2(v): return math.degrees(math.atan2(v[1], v[0]))
def wrap(a): return (a+180.0) % 360.0-180.0
def circ2(c1, r1, c2, r2, near):
    """2D circle intersection closest to 'near' (points as (x, z))"""
    dx, dz = c2[0]-c1[0], c2[1]-c1[1]; d = math.hypot(dx, dz)
    a = (r1*r1-r2*r2+d*d)/(2*d); h = math.sqrt(max(r1*r1-a*a, 0.0))
    ex, ez = dx/d, dz/d; px, pz = c1[0]+a*ex, c1[1]+a*ez
    cands = [(px-h*ez, pz+h*ex), (px+h*ez, pz-h*ex)]
    return min(cands, key=lambda p: math.hypot(p[0]-near[0], p[1]-near[1]))
def aim(a0, b0, a, b):
    u0 = (b0-a0).normalized(); u1 = (b-a).normalized(); c = max(-1.0, min(1.0, u0.dot(u1))); axv = u0.cross(u1)
    R = Matrix.Identity(4) if axv.length < 1e-10 else Matrix.Rotation(math.acos(c), 4, axv.normalized())
    return Matrix.Translation(a) @ R @ Matrix.Translation(-a0)
def P2(v): return (v.x, v.z)
def V3(p, y): return Vector((p[0], y, p[1]))
MLG_RATIO = 1.5
ML = {}
for s in ('L', 'R'):
    for base in ("Leg", "TrailingArm", "ShockCyl", "ShockRod", "SideStrutUpper", "SideStrutLower", "ActuatorCyl", "ActuatorRod",
                 "DoorRod", "DoorLower", "DoorMiddle", "DoorUpper"):
        n = "MLG_%s_%s" % (base, s)
        if n in EXT: ML[(base, s)] = n
if ('Leg', 'L') in ML and ('DoorLower', 'L') in ML:
    PIV = MG['piv_pt'](); T_PIV = MG['T_PIV']; AXLE = MG['AXLE']
    SH_TOP = MG['SHOCK_TOP']; SH_LO = MG['ta_point'](MG['SHOCK_ARM'])
    U_M = (MG['U_SS']+MG['U_SS2'])/2; J_SS = MG['J_SS']; KN = U_M+(J_SS-U_M)*0.47
    F_ACT, Q_ACT = MG['F_ACT'], MG['Q_ACT']
    oL = EXT[ML[('DoorLower', 'L')]]; oU = EXT[ML[('DoorUpper', 'L')]]; oM = EXT[ML[('DoorMiddle', 'L')]]; oR = EXT[ML[('DoorRod', 'L')]]
    PD = REST[oL.name].translation.copy(); H3 = REST[oU.name].translation.copy(); H9o = REST[oM.name].translation.copy()
    # hinge 1 (middle / upper door) = the fixed point of the upper door's motion relative to the middle door's (closed -> open)
    Mc_L = _M16(list(oL['closed_matrix'])); Mc_M = _M16(list(oM['closed_matrix'])); Mc_U = _M16(list(oU['closed_matrix']))
    TH_L = wrap(ang2(P2((REST[oL.name].to_3x3() @ Vector((1, 0, 0)))))-ang2(P2((Mc_L.to_3x3() @ Vector((1, 0, 0))))))
    X = Mc_U @ REST[oU.name].inverted() @ REST[oM.name] @ Mc_M.inverted()      # closed frame: maps H1c onto itself
    R2 = X.to_3x3(); tx, tz = X.translation.x, X.translation.z
    a11, a12, a21, a22 = 1-R2[0][0], -R2[0][2], -R2[2][0], 1-R2[2][2]; det = a11*a22-a12*a21
    H1c = Vector(((a22*tx-a12*tz)/det, H9o.y, (-a21*tx+a11*tz)/det))
    H1o = REST[oU.name] @ Mc_U.inverted() @ H1c; H1o2 = P2(H1o); H9c = Mc_M.translation.copy()
    r_m = (H1c-H9c).length; r_u = (H1c-H3).length
    log('mlg_hinge1', {'H1c': [round(v, 4) for v in H1c], 'H1o': [round(v, 4) for v in H1o], 'r_m': round(r_m, 4), 'r_u': round(r_u, 4),
                       'check_mid': round(((REST[oM.name] @ Mc_M.inverted() @ H1c)-H1o).length, 5)})
    B_OPEN = Vector((PD.x+0.34, MG['BAY_Y1']-MG['DOOR_GAP']-0.06+0.004, PD.z-0.01))   # build_mlg B_OPEN
    A_ROD = REST[oR.name].translation.copy(); L_DR = (B_OPEN-A_ROD).length
    def mlg_deltas(th, alpha, st):
        """LH deltas (world) for leg angle th (0 down .. 90 up) and trailing-arm drop alpha (deg, + = axle down)"""
        D = {}
        Mleg = about(PIV, roty(th)); D['Leg'] = Mleg
        Marm = Mleg @ about(T_PIV, rotx(-alpha)); D['TrailingArm'] = Marm
        lo, top = Marm @ SH_LO, Mleg @ SH_TOP
        D['ShockCyl'] = aim(SH_LO, SH_TOP, lo, top); D['ShockRod'] = aim(SH_TOP, SH_LO, top, lo)
        J2 = P2(Mleg @ J_SS)
        K2 = circ2(P2(U_M), math.hypot(KN.x-U_M.x, KN.z-U_M.z), J2, math.hypot(J_SS.x-KN.x, J_SS.z-KN.z), st.get('K', P2(KN)))
        st['K'] = K2
        bu = wrap(ang2((KN.x-U_M.x, KN.z-U_M.z))-ang2((K2[0]-U_M.x, K2[1]-U_M.z)))
        D['SideStrutUpper'] = about(U_M, roty(bu))
        J3 = Mleg @ J_SS; gl = wrap(ang2((KN.x-J_SS.x, KN.z-J_SS.z))-ang2((K2[0]-J3.x, K2[1]-J3.z)))
        D['SideStrutLower'] = Matrix.Translation(J3) @ roty(gl) @ Matrix.Translation(-J_SS)
        q = Mleg @ Q_ACT; D['ActuatorCyl'] = aim(F_ACT, Q_ACT, F_ACT, q); D['ActuatorRod'] = aim(Q_ACT, F_ACT, q, F_ACT)
        # lower door: rotate about PD (from the open pose) until the door rod length is restored
        A = Mleg @ A_ROD
        def err(ph): return ((A-(about(PD, roty(ph)) @ B_OPEN)).length-L_DR)
        ph0 = st.get('ph', 0.0); best = None
        for k in range(-60, 61):
            ph = ph0+k*0.5
            e = abs(err(ph))
            if best is None or e < best[0]: best = (e, ph)
        ph = best[1]
        for _ in range(30):                                         # refine (secant)
            e1 = err(ph); e2 = err(ph+0.01)
            if abs(e2-e1) < 1e-12: break
            ph -= e1*0.01/(e2-e1)
        st['ph'] = ph; Dl = about(PD, roty(ph)); D['DoorLower'] = Dl; D['DoorRod'] = aim(A_ROD, B_OPEN, A, Dl @ B_OPEN)
        H9 = Dl @ H9o; H1 = circ2(P2(H9), r_m, P2(H3), r_u, st.get('H1', H1o2)); st['H1'] = H1
        bu2 = wrap(ang2((H1o2[0]-H3.x, H1o2[1]-H3.z))-ang2((H1[0]-H3.x, H1[1]-H3.z)))
        D['DoorUpper'] = about(H3, roty(bu2))
        gm = wrap(ang2((H1o2[0]-H9o.x, H1o2[1]-H9o.z))-ang2((H1[0]-H9.x, H1[1]-H9.z)))
        D['DoorMiddle'] = Matrix.Translation(H9) @ roty(gm) @ Matrix.Translation(-H9o)
        return D, ph
    def smooth(t): t = min(max(t, 0.0), 1.0); return t*t*(3-2*t)
    # march from gear down (th 0) to up so the linkages stay on their branches, then reverse into frames 0..50
    st = {}; table = {}
    ths = [90.0*(1.0-smooth(f/50.0)) for f in range(0, 51)]
    for th in sorted(set(ths)): pass
    order = sorted(range(51), key=lambda f: ths[f])                 # increasing th
    for f in order: table[f] = mlg_deltas(ths[f], 18.0, st)
    st2 = {'K': st.get('K'), 'H1': st.get('H1')}
    log('mlg_door_closed_check_deg', round(table[0][1]-TH_L, 2))   # 0 when the rod closes the lower door exactly
    seqL = []
    for f in FRAMES:
        if f <= 50: D = table[f][0]
        else:
            c = (f-50)/50.0; alpha = 18.0-c*18.0*MLG_RATIO            # 18 = extended; 0 = static (c = 1/ratio)
            D = mlg_deltas(0.0, alpha, {})[0]
        seqL.append(D)
    for s in ('L', 'R'):
        for (base, side), n in ML.items():
            if side != s: continue
            mats = []
            for D in seqL:
                d = D.get(base, Matrix.Identity(4))
                if s == 'R': d = mir(d)
                mats.append(d @ REST[n])
            clip_add('gear_'+('left' if s == 'L' else 'right'), n, mats)
            for dd in descendants(n, POOL):                         # wheels, tyres, brakes ride along
                if dd in ML.values(): continue
                L = REST[n].inverted() @ REST[dd]
                clip_add('gear_'+('left' if s == 'L' else 'right'), dd, [m @ L for m in mats])
    # check: gear-up doors vs the stored closed matrices
    errs = []
    for nm, Mc in ((oL.name, Mc_L), (oU.name, Mc_U), (oM.name, Mc_M)):
        W = CLIPS['gear_left'][nm][0]
        errs.append(round((W.translation-Mc.translation).length+(W.to_3x3()-Mc.to_3x3()).median_scale if False else
                          max(abs(a-b) for ra, rb in zip(W, Mc) for a, b in zip(ra, rb)), 4))
    log('mlg_doors_up_vs_closed_maxdiff', errs)
else:
    RES['warn'].append("MLG parts not found")

# --- 2e. wheel spin (local X = axle; + = rolling forward)
def spin_clip(clip, names):
    for n in names:
        if n not in POOL: continue
        W0 = REST[n]; mats = [W0 @ Matrix.Rotation(math.radians(3.6*f), 4, 'X') for f in FRAMES]
        clip_add(clip, n, mats)
        for d in descendants(n, POOL):
            L = W0.inverted() @ REST[d]; clip_add(clip, d, [m @ L for m in mats])
spin_clip('wheel_nose', ['NLG_Wheel_L', 'NLG_Wheel_R'])
spin_clip('wheel_left', ['MLG_WheelOut_L', 'MLG_WheelIn_L'])
spin_clip('wheel_right', ['MLG_WheelOut_R', 'MLG_WheelIn_R'])

# --- 2f. control clips from custom props (v0.6, systems pass 1: overhead controls wired by oh_sys.py / build_overhead.py v2.1)
#     anim_clip = clip name, anim_kind = LZ (translate along local Z, metres) | RX / RZ (rotate about local X / Z, deg), anim_keys = values
#     at frames 0 / 50 / 100 relative to the built pose; children (legends, lit twins, click spots) ride along
#     v0.40: anim_kind RXP = piecewise lever clip, anim_pts = [frame, deg about local X, lift m along local Z, ...] (build_pedestal v4)
#     v1.47: anim_kind RXS = piecewise rotate about local X + slide along local X, anim_pts = [frame, deg, slide m, ...] (seat armrests r8)
nctl = 0
for n, o in list(POOL.items()):
    clip = o.get('anim_clip')
    if not clip: continue
    kind = str(o.get('anim_kind', 'LZ')); keys = [float(v) for v in o.get('anim_keys', (0.0, 0.0, 0.0))]
    W0 = REST[n]
    if kind == 'RXP':                                       # v0.40 (build_pedestal v4 quadrant levers): piecewise keys anim_pts = flat
        q = [float(v) for v in o.get('anim_pts', ())]       # [frame, deg about local X, lift m along local Z, ...] relative to the rest
        K = [(q[i], q[i+1], q[i+2]) for i in range(0, len(q)-2, 3)]
        if len(K) < 2: RES['warn'].append("anim_pts on %s" % n); continue
        def _pw(f, j, K=K):
            if f <= K[0][0]: return K[0][j]
            for a, b in zip(K[:-1], K[1:]):
                if f <= b[0]: return a[j]+(b[j]-a[j])*(f-a[0])/max(1e-9, b[0]-a[0])
            return K[-1][j]
        mats = [W0 @ Matrix.Rotation(math.radians(_pw(f, 1)), 4, 'X') @ Matrix.Translation((0.0, 0.0, _pw(f, 2))) for f in FRAMES]
    elif kind == 'RXS':                                     # v1.47 (crew seat armrests r8): piecewise rotate about local X + slide along
        q = [float(v) for v in o.get('anim_pts', ())]       # local X: anim_pts = flat [frame, deg about local X, slide m along local X, ...]
        K = [(q[i], q[i+1], q[i+2]) for i in range(0, len(q)-2, 3)]
        if len(K) < 2: RES['warn'].append("anim_pts on %s" % n); continue
        def _ps(f, j, K=K):
            if f <= K[0][0]: return K[0][j]
            for a, b in zip(K[:-1], K[1:]):
                if f <= b[0]: return a[j]+(b[j]-a[j])*(f-a[0])/max(1e-9, b[0]-a[0])
            return K[-1][j]
        mats = [W0 @ Matrix.Translation((_ps(f, 2), 0.0, 0.0)) @ Matrix.Rotation(math.radians(_ps(f, 1)), 4, 'X') for f in FRAMES]
    elif kind == 'LZ': mats = [W0 @ Matrix.Translation((0.0, 0.0, lerp_pw(f, *keys))) for f in FRAMES]
    elif kind == 'RX': mats = [W0 @ Matrix.Rotation(math.radians(lerp_pw(f, *keys)), 4, 'X') for f in FRAMES]
    elif kind == 'RZ': mats = [W0 @ Matrix.Rotation(math.radians(lerp_pw(f, *keys)), 4, 'Z') for f in FRAMES]
    elif kind == 'RY': mats = [W0 @ Matrix.Rotation(math.radians(lerp_pw(f, *keys)), 4, 'Y') for f in FRAMES]   # v0.7: DROP-OUT lever
    else: RES['warn'].append("anim_kind %s on %s" % (kind, n)); continue
    clip = sname(str(clip)); clip_add(clip, n, mats); nctl += 1
    for d in descendants(n, POOL):
        L = W0.inverted() @ REST[d]; clip_add(clip, d, [m @ L for m in mats])
log('control_clips', nctl)

# =====================================================================================================  3. node tree
def det3(M): return abs(M.to_3x3().determinant())
def inv_or(M, fb):
    return M.inverted() if det3(M) > 1e-12 else fb
def rest_local(n, p):
    return (inv_or(REST[p], None) @ REST[n]) if (p and det3(REST[p]) > 1e-12) else (REST[n] if not p else Matrix.Identity(4))
def mesh_space(n):
    """world matrix defining node n's object space + accessor for other objects' worlds at the same instant (a part that is
    hidden by a zero scale at frame 0 - e.g. the deployed handrails - takes the first frame where it is visible)"""
    if det3(REST[n]) > 1e-12: return REST[n], (lambda m: REST[m])
    for clip, D in CLIPS.items():
        if n in D:
            for f, M in enumerate(D[n]):
                if det3(M) > 1e-12: return M, (lambda m, D=D, f=f: D[m][f] if m in D else REST[m])
    return None, None
def rel(Pw, W, L0):
    """local = Pw^-1 @ W; a zero-scaled parent (hidden part) keeps the child's rest local"""
    if abs(Pw.to_3x3().determinant()) < 1e-12: return L0.copy()
    return Pw.inverted() @ W
def moving(n):
    """clips in which object n has a motion of its own (relative to its parent)"""
    out = []
    for clip, D in CLIPS.items():
        if n not in D: continue
        o = POOL[n]; p = o.parent.name if (o.parent and o.parent.name in POOL) else None
        mats = D[n]
        for f in (0, 10, 25, 40, 50, 60, 75, 90, 100):
            Pw = (CLIPS[clip][p][f] if (p and p in CLIPS[clip]) else (REST[p] if p else None))
            L0 = rest_local(n, p)
            L = rel(Pw, mats[f], L0) if Pw is not None else mats[f]
            if max(abs(a-b) for ra, rb in zip(L, L0) for a, b in zip(ra, rb)) > 1e-5: out.append(clip); break
    return out
NODE = {n for n in POOL if moving(n) or POOL[n].get('msfs_node')}     # v0.6: msfs_node = keep as a node (lit legends, click spots,
                                                                       # gauge quads - model behaviours address them by name)
def node_parent(n):
    p = POOL[n].parent
    while p is not None and p.name not in NODE:
        p = p.parent if p.name in POOL else None
    return p.name if (p is not None and p.name in NODE) else None
def owner(n):
    """node this object's mesh is merged into (itself if it is a node), None = static"""
    if n in NODE: return n
    p = POOL[n].parent
    while p is not None:
        if p.name in NODE: return p.name
        if p.name not in POOL: return None
        p = p.parent
    return None
log('n_nodes', len(NODE))

# =====================================================================================================  4. export materials
MX = {}
# the working file shows the glazing opaque dark (exterior look); in the sim it has to be see-through
# v0.2 (2026-10-07): M_LightLens (flush emergency / ACL lenses ON the skin) is opaque now - a see-through lens over an uncut skin
# flickers in the sim (the author: landing lights).  The landing lights have their own clear cover (M_LandingLens) in a cut-out.
# v0.69 (the author 2026-10-14: 'windows are extremely tinted from the outside view'): window glass alpha 0.22 -> 0.12 (same neutral tint;
# the interior LODs - msfs/lod/make_lods.py - now keep the cockpit and cabin visible behind it from further out)
GLASS_OVR = {'M_Glass': (0.03, 0.05, 0.08, 0.12), 'M_LampGlass': (0.85, 0.90, 0.95, 0.35), 'M_LandingLens': (0.90, 0.93, 0.96, 0.12),
             'M_OH_CoverGlass': (0.85, 0.10, 0.08, 0.12),   # v0.3: fire-button security cover windows; v0.34 alpha 0.45 -> 0.12 (the author: 'clear up the glass over the fire switches')
             'M_CMP_Glass': (0.80, 0.85, 0.90, 0.10),       # v0.3: standby-compass window; v0.22 glass ball (seen through twice): alpha 0.10
             'M_CkGlass': (0.02, 0.025, 0.03, 0.04),        # v0.9 / v0.10: DU-870 cover glass - dark and faint (sun glare washed the screens out)
             'M_IN_Glass': (0.02, 0.025, 0.03, 0.04),       # v0.21: standby instrument glass (was the working colour 0.75 grey, alpha 0.15: 'very foggy' - the author)
             'M_GlassIn': (1.0, 1.0, 1.0, 0.01)}            # v0.23a: inner surface of the flight-deck glass (MSFS Glass, see GLASS_MSFS)
# v1.12 (r19, squawk #11 'rear position light lenses should be clear - two curved yellowish lenses'): the position / wingtip /
# wing-inspection light covers (M_LensClear, working colour cream 0.95 / 0.95 / 0.92 at alpha 0.6) export as clear glass like the
# landing-light covers: neutral, alpha 0.15, so the reflectors / bases inside show and no cream film
GLASS_OVR['M_LensClear'] = (0.92, 0.94, 0.96, 0.32)   # v1.57 (the author: 'lights to have a more frosted or clear lenses'): light frost, alpha 0.15 -> 0.32
# the tail position light has no lamp model under its lens (which wraps the tail-cone tip): own material, neutral silver-white, alpha 0.45
GLASS_OVR['M_LensClearTail'] = (0.92, 0.93, 0.95, 0.45)
# v0.22 (the author, v0.21 bug report: 'reduce reflections on cockpit glass', screens 'way too washed out in the daytime'): the sim keeps a
# blended surface's specular reflection whatever its alpha, so a dielectric glass (metallic 0 -> 4 % reflectance at normal incidence,
# rising to 100 % at grazing) laid a sky-bright film over every screen and window.  Glass is now METALLIC with a very dark base colour:
# reflectance at normal incidence = the base colour (0.6-2 %), the alpha still sets the tint.  (metallic, roughness, base colour):
GLASS_PBR = {'M_Glass': (1.0, 0.06, (0.018, 0.022, 0.026)),         # windows: half the old reflectance, neutral grey tint
             'M_CkGlass': (1.0, 0.05, (0.006, 0.007, 0.008)),       # DU-870 / chronometer cover glass: ~1/6 of the old reflectance
             'M_IN_Glass': (1.0, 0.05, (0.006, 0.007, 0.008)),      # standby instrument glass: same
             'M_CMP_Glass': (1.0, 0.05, (0.010, 0.011, 0.012)),     # standby compass window / glass ball
             'M_OH_CoverGlass': (1.0, 0.08, (0.030, 0.006, 0.005))}  # v0.34: fire-button covers - faint red, ~1/10 of the old sky film
# v0.2: back-face culling (glTF doubleSided = false) for every object whose evaluated mesh is closed (each edge shared by exactly
# two faces) with outward normals (signed volume > 0), and for objects flagged 'single_sided' (the belly-bay doors / brake panel,
# which the sim drew shredded).  Open sheets and see-through materials stay double-sided.
# v0.4 (2026-10-07, systems pass 1): gauge screens get their own material name = the panel.cfg [VCockpitN] 'texture' value.
# v0.5: the sim draws a VCockpit page through the material's EMISSIVE channel - working 2024 aircraft (CTL FA50, Black Square
# Starship) all use emissiveFactor [1,1,1], metallic 0, and name both the material and the panel.cfg texture '$Name'.  Ours had no
# emissive, so the page was multiplied by 0 -> black screens (fixed and confirmed in the sim 2026-10-06).  Screens follow the
# '$Name' convention of those aircraft (panel.cfg texture = $Name); the '$' also gives the material mouse collision, which the
# touch EFB needs (devsupport: '$' = legacy way to add collision to a material).
GAUGE_MAT = {'M_EFB_Screen_L': '$EFB_SCREEN_L', 'M_EFB_Screen_R': '$EFB_SCREEN_R',
             'M_OH_DCV_Screen': '$OH_DCV', 'M_OH_ELEV_Screen': '$OH_ELEV',   # v0.6 DC voltmeters (left / right half), v0.7 LAND ELEV
             # v0.8 (EICAS pass): DU-870 faceplates (build_mainpanel v2.1); PFDs get theirs when the PFD gauge exists
             'M_DU_EICAS_Screen': '$DU_EICAS', 'M_DU_MFD_L_Screen': '$DU_MFD1', 'M_DU_MFD_R_Screen': '$DU_MFD2',
             # v0.19 (glareshield v5): LC-60 chronometer LCDs (DO328/Chrono gauge, panel.cfg VCockpit09 / 10)
             'M_LC60_LCD_L': '$CHRONO_L', 'M_LC60_LCD_R': '$CHRONO_R',
             # v0.20 (standby pass): standby horizon / altimeter-airspeed dials (DO328/Stby gauge, panel.cfg VCockpit11 / 12)
             'M_STBY_ADI_Dial': '$STBY_ADI', 'M_STBY_ALT_Dial': '$STBY_ALT',
             # v0.22 (bug report v0.21): CD-850 clearance-delivery head LCD (DO328/Cdh gauge, panel.cfg VCockpit13)
             'M_CDH_LCD': '$CDH',
             # v0.23 (PFD / AFCS pass): DU-870 PFDs (DO328/DU/Pfd.html, panel.cfg VCockpit14 / 15)
             'M_DU_PFD_L_Screen': '$DU_PFD1', 'M_DU_PFD_R_Screen': '$DU_PFD2',
             # v0.24 (RMU pass): RM-855 displays (DO328/Rmu/Rmu.html, panel.cfg VCockpit16 / 17; build_pedestal.py v3.4)
             'M_RMU1_Screen': '$RMU1', 'M_RMU2_Screen': '$RMU2',
             # v0.27 (FMS first build): CD-810 CDU display (DO328/Fms/Fms.html, panel.cfg VCockpit18; build_pedestal.py v3.6)
             'M_CDU_Screen': '$CDU'}
GAUGE_GLTF = {'baseColorFactor': [0.0, 0.0, 0.0, 1.0], 'metallicFactor': 1.0, 'roughnessFactor': 1.0}    # written into the glTF by post()
# v0.22: metallic 1 (was 0).  A black DIELECTRIC still reflects 4 % of the environment - at roughness 1 a uniform grey film that
# lifted every black pixel of the pages by day ('all screens still way too washed out in the daytime' - the author).  A black METAL has
# zero reflectance: the screen shows the emissive page only, exactly as at night.
# v0.18 (2026-10-07): A/B for the author.  Group A = the CTL FA50 recipe exactly (its 2024 screens: baseColorFactor 0.8, metallic 0, no
# roughnessFactor = 1.0, emissive 1) - the gauge page is then also LIT by the cockpit light (brighter by day, unchanged at night),
# if the sim binds the page to the base colour as well as the emissive.  Group B keeps the black base.  Both now roughness 1.0
# (was 0.35: a sharp grey sheen) - the black-glass look itself comes from the new environment occluder (build_occluder.py).
GAUGE_BASE_A = set()      # v0.18b: A/B result (the author) - the black base (MFDs) looked better; every screen black again
DARK_SCREENS = ()        # v0.18b: PFD faces were black placeholders; v0.23 they are gauge screens ($DU_PFD1 / 2)
GAUGE_GLTF_A = {'baseColorFactor': [0.8, 0.8, 0.8, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}
# v0.18: environment occluder (closed shell just inside the skin, build_occluder.py) -> ASOBO_material_environment_occluder, as the
# working 2024 aircraft (CTL FA50, Black Square Starship / Duke).  Without it the cockpit is lit / reflects the outside sky probe.
ENV_OCC_MAT = 'MX_M_EnvOccluder'
# emissive scale per screen (Asobo exporter: emissiveFactor = colour x 'Emissive Scale', not clamped to 1).  1.0 was readable but dim
# (the author, 2026-10-06).  A/B 3 vs 6: the author picked 6 for daylight.  This is the MAXIMUM - the EFB page dims itself (brightness slider).
# v0.10: EFB 6 was right at night but unreadable by day (the author) - night brightness comes from the EFB / overhead dimmers
GAUGE_EMIS = {'$EFB_SCREEN_L': 14.0, '$EFB_SCREEN_R': 14.0, '$OH_DCV': 4.0, '$OH_ELEV': 4.0,
              '$DU_EICAS': 18.0, '$DU_MFD1': 18.0, '$DU_MFD2': 18.0,   # v0.10: day-readable (8 washed out in sunlight); dim with the overhead knobs
              # v0.20: chronometer LCDs and standby dials were left at the default 1.0 (unreadable by day, like the v0.9 DUs); EFB level -
              # the standby page scales itself with daylight / its dimmer (StbyInstrument.ts), the chrono with the INSTRUMENTS dimmer
              '$CHRONO_L': 14.0, '$CHRONO_R': 14.0, '$STBY_ADI': 14.0, '$STBY_ALT': 14.0, '$CDH': 14.0}
# v0.22b (the author, sim screenshot 2026-10-07, morning sun at EDMO: black screens now black, but every page still faint by day): measured
# on the screenshot, the standby sky (emissive 14 x 0.86) came out at ~1/20 of a readable level, the EICAS lines likewise.  The
# materials now carry the DAYLIGHT maximum, ~9-14x the old values, and every page dims itself by night with an automatic brightness
# ('photocell', shared/Daylight.ts: 1.0 by day .. 0.1 at night from the sun elevation) on top of its knob - night levels as before.
GAUGE_EMIS.update({'$DU_EICAS': 160.0, '$DU_MFD1': 160.0, '$DU_MFD2': 160.0, '$EFB_SCREEN_L': 160.0, '$EFB_SCREEN_R': 160.0,
                   '$CHRONO_L': 160.0, '$CHRONO_R': 160.0, '$STBY_ADI': 200.0, '$STBY_ALT': 200.0, '$CDH': 160.0,
                   '$OH_DCV': 40.0, '$OH_ELEV': 40.0})
GAUGE_EMIS.update({'$DU_PFD1': 160.0, '$DU_PFD2': 160.0, '$RMU1': 160.0, '$RMU2': 160.0})                     # v0.23: as the MFDs / EICAS
GAUGE_EMIS.update({'$CDU': 160.0})                                                                       # v0.27: as the RMUs
# v0.33c (flight test 2026-10-09, the author: 'I'd like you to remove whatever auto dim feature you have. If I move the time slider quickly
# the screens go from looking great for a split second before they dim to washed out'; by day all screens 'still very washed out',
# 'night time looks pretty good'): the gauges' photocell (2 s cached sun elevation, 0.1 by night .. 1 by day) is gone.  The materials
# now carry the NIGHT level that looked right (old maximum x the old night factor: DUs / EFB / CDU / CDH / chronos 160 x 0.1 = 16,
# RMUs 160 x 0.15 = 24, standby dials 200 x 0.065 = 13 with the STBY lights full) and the sim's OWN day multiplier
# (ASOBO_material_emissive emissiveDayMultiplier, as the PMDG 737's lamps; its DU screens run at emissive 400-500 by day) - 30 for the
# screens (480 by day, 3x the old daylight maximum that still read washed out), 75 for the printed standby dials (lit by day without
# the STBY lights: 13 x 75 x the 0.2 floor = the old 200).  Overhead DC voltmeters / LAND ELEV unchanged (never had a photocell).
GAUGE_EMIS.update({k: 16.0 for k in ('$DU_EICAS', '$DU_MFD1', '$DU_MFD2', '$DU_PFD1', '$DU_PFD2', '$EFB_SCREEN_L', '$EFB_SCREEN_R',
                                     '$CHRONO_L', '$CHRONO_R', '$CDH', '$CDU')})
GAUGE_EMIS.update({'$RMU1': 24.0, '$RMU2': 24.0, '$STBY_ADI': 13.0, '$STBY_ALT': 13.0})
GAUGE_DAY = {k: 30.0 for k in GAUGE_EMIS if k not in ('$OH_DCV', '$OH_ELEV')}
GAUGE_DAY.update({'$STBY_ADI': 75.0, '$STBY_ALT': 75.0})
# v0.70 (KDAB flight 2026-10-14, the author: 'standby instruments are dark'): 3x the standby dials' day multiplier (13 x 225 x 0.2 = 585 by day
# without the STBY lights; the DUs run 16 x 500 = 8,000).  The night level is unchanged (emissiveNightMultiplier 1).  ESTIMATED.
GAUGE_DAY.update({'$STBY_ADI': 225.0, '$STBY_ALT': 225.0})
# v0.34 daylight A/B (the author, route test 2026-10-09: day screens 'still very dim' with 16 x day multiplier 30).  Both working 2024 reference
# aircraft on the author's PC drive their VCockpit screen materials quite differently from us: emissiveFactor 1.0, NO ASOBO_material_emissive
# extension (the sim's own gauge-screen handling), metallic 0 - CTL Falcon 50 with a 0.8 grey base (the page also lit as a surface by
# day), Black Square Starship with a black base.  One screen per recipe so one daylight screenshot from the left seat compares them:
#   PFD 1  A  Falcon 50 recipe      e 1,  base 0.8, metallic 0, no extension
#   MFD 1  B  Starship recipe       e 1,  base 0,   metallic 0, no extension
#   EICAS  C  e 4,  black metal, no extension
#   MFD 2  D  e 16, black metal, no extension (the night level that looked right, without the day multiplier)
#   PFD 2  E  v0.33c as it is (e 16 x emissiveDayMultiplier 30)
# Everything else stays v0.33c.  Remove the winners' rows / apply the winner to every screen after the test.
SCREEN_AB = {}
# v0.34 (the author, overhead by day: 'it's too easy to read the "fail" text on the switches'): unlit switch-light legends (dead front) at
# 40 % of their build_overhead colour; the lit twins are unchanged.
LEG_DIM = {'M_OH_LegW': 0.13, 'M_OH_LegA': 0.13, 'M_OH_LegG': 0.13, 'M_OH_LegR': 0.13, 'M_OH_LegB': 0.13}
# v0.97 (the author's dead-front target 2026-10-22, Airbus overhead photo: unlit buttons near black, legends barely visible; his v0.96 sim
# screenshot: unlit legends + cap rims ~3x too bright - sky reflections on dark metal; sheet review/deadfront_caps_r1, the author: "Yes you
# can deploy the dark unlit buttons"): legends 0.40 -> 0.13, cap body roughness 0.7 -> 0.92 (DEADFRONT_ROUGH); lens and lit twins unchanged.
# v0.34b (the author: 'Maybe the problem with the buttons is that they could use the same treatment as the screens? Make them black instead
# of grey'): the switch-light lenses, cap bodies and unlit legends were dark DIELECTRIC - by day the sim adds ~4 % of the sky-lit
# environment as a grey film (the v0.22 screen problem).  Now dark METAL (reflectance = the base colour), roughness 0.7: black faces,
# the unlit lettering a faint tint of its colour.
DEADFRONT_METAL = {'M_OH_Lens', 'M_OH_CapBody', 'M_OH_LegW', 'M_OH_LegA', 'M_OH_LegG', 'M_OH_LegR', 'M_OH_LegB'}
DEADFRONT_ROUGH = {'M_OH_CapBody': 0.92}
# v0.34b result (the author, sim 2026-10-09 16:00 local, ground power): A-D black in daylight (every DU powered and drawing - checked in the
# debugger), E (16 x day 30) visible but dim.  So the sim's day multiplier is what reaches the daylight exposure and 480 is too little;
# the reference aircraft's 1.0 recipe does not carry over to our gauges.  Second A/B, all with the extension, night level unchanged (16):
#   PFD 1 x60, MFD 1 x120, EICAS x250, MFD 2 x500, PFD 2 x30 (as before).
GAUGE_DAY.update({'$DU_PFD1': 60.0, '$DU_MFD1': 120.0, '$DU_EICAS': 250.0, '$DU_MFD2': 500.0})
# v0.34c (the author on the second A/B: EICAS x250 'the best looking by far', then 'Actually lets do the 500x boost'): every screen x500 by day
# (16 x 500 = 8000); RMUs (night 24) x333 for the same daylight level; standby dials unchanged (x75).
GAUGE_DAY.update({k: 500.0 for k in GAUGE_DAY if k not in ('$STBY_ADI', '$STBY_ALT')})
GAUGE_DAY.update({'$RMU1': 333.0, '$RMU2': 333.0})
GAUGE_DAY.update({'$OH_DCV': 200.0, '$OH_ELEV': 200.0})        # v0.34 (the author: 'brighten the battery voltage and landing elevation')
# v0.6 (systems pass 1): lit legend twins 'M_OH_Lit<c>' -> emissive (colour x LIT_EMIS; ESTIMATED, tune in the sim), click spots
# 'M_OH_Click' -> ASOBO_material_invisible + ASOBO_tags Collision (as the CTL Falcon 50's collision boxes)
LIT = {'W': (1.0, 0.93, 0.80), 'A': (1.0, 0.55, 0.05), 'G': (0.25, 1.0, 0.30), 'B': (0.30, 0.62, 1.0), 'R': (1.0, 0.10, 0.08),
       'Y': (1.0, 0.80, 0.10),                                       # v0.23: FGP coupling arrows
       'C': (0.55, 0.47, 0.34)}                                      # v0.42: cabin light lenses (warm, half level - build_cabin4)
LIT_EMIS = 6.0
# v0.31 (cockpit pass, 2026-10-08: daylight lit states): the lit twins carry the DAYLIGHT level (x 40 / 6 = 6.7 x the old value) and every
# lit-twin component in the model XML scales it with <Material><EmissiveFactor> = (L:DO328_ANN_BRT) - LightLogic.ts: 0.15 at night
# (= the old 6.0) .. 1.0 in daylight with ANNUN DAY, 0.08 with ANNUN NIGHT.  ESTIMATED, tune in the sim.  'M_OH_Lit<c>g' = dim lens glow
# behind lit lettering (RWP), LIT_GLOW x the lettering level.
LIT_EMIS = 40.0
LIT_GLOW = 0.15
# v0.33c: no photocell (see GAUGE_DAY) - the lamps carry the old night level (40 x 0.15 = 6) and the sim's day multiplier 6.67 (= the old
# daylight 40); ANNUN NIGHT = 0.53 of the base (LightLogic.ts)
LIT_EMIS = 6.0
LIT_DAY = 40.0 / 6.0
# v0.43 (cockpit lighting; TMJ Lights 2 'Instrument lights': illumination strips under the text, dimmed per circuit by the INT-LIGHT DIM
# potentiometers - OVERH 3LF, INSTRUMENTS 15LF upper (instrument panel + glareshield) / lower (pedestal), STBY 16LF): the faces of these
# working materials are integral-lit.  In the static meshes they are cut out into one node per circuit, 'ILT_<circuit>_<group>_<k>';
# inside moving nodes their material slot is swapped.  Either way the material becomes 'MI_<working name>' = the same paint with an
# emissive colour (ILT_COL x ILT_EMIS, the sim's day multiplier ILT_DAY = backlighting washes out in daylight, as in the aircraft), and
# make_cfg gives every node listed in RES['ilt'] an EmissiveFactor from L:DO328_ILT_<circuit> (LightLogic).  Colours from the author's night
# photos (2026-10-10): the overhead lettering / mimic lines a warm incandescent yellow, the fuel lines green, the Honeywell avionics
# (FGP, DU / CD-850 / pedestal keys) whiter.  ESTIMATED, tune in the sim.
ILT = {'M_OH_Paint': ('OVERH', 'Y'), 'M_OH_PaintGreen': ('OVERH', 'G'), 'M_OH_PaintBlue': ('OVERH', 'B'), 'M_OH_PaintRed': ('OVERH', 'R'),
       'M_MP_LabelW': ('INSTR', 'Y'), 'M_FGP_LegW': ('INSTR', 'W'), 'M_FGP_Paint': ('INSTR', 'W'), 'M_LC60_Paint': ('INSTR', 'W'),
       'M_CDH_Leg': ('INSTR', 'W'), 'M_DU_KeyLeg': ('INSTR', 'W'),
       'M_PedLabel': ('PED', 'W'), 'M_PedKeyLeg': ('PED', 'W'), 'M_PedKnobLine': ('PED', 'W'),
       'M_CMP_CardInk': ('STBY', 'Y'),
       # v0.89 (standby pass stby3): AI-330K roll scale / index (white) and the miniature airplane (amber) on the STBY circuit
       'M_STBY_Mark': ('STBY', 'W'), 'M_STBY_Plane': ('STBY', 'Y')}
ILT_COL = {'Y': (1.0, 0.72, 0.36), 'W': (1.0, 0.90, 0.74), 'G': (0.35, 1.0, 0.30), 'B': (0.30, 0.60, 1.0), 'R': (1.0, 0.18, 0.10)}
# v0.92 (LTX, lettering as textures - tools/ck/ltx): a material carrying the prop 'ilt' = 'CIRCUIT,COLOUR' is integral-lit like the
# entries above (its quads hold the lettering atlas: tex_leg base colour + alpha, tex_leg_emis the lighting mask - see tex_wire).
for _m in bpy.data.materials:
    if 'ilt' in _m.keys():
        _c = str(_m['ilt']).split(','); ILT[_m.name] = (_c[0].strip(), (_c[1].strip() if len(_c) > 1 else 'W'))
ILT_EMIS = 3.0
ILT_DAY = 1.0
def ilt_base(xname):
    b = xname[3:] if xname.startswith(('MX_', 'MI_')) else xname
    b = re.sub(r'\.\d{3}$', '', b)        # v0.72b: Blender's '.001' suffix (MI_ copies left in the file by earlier exports) hid the colour -> all 'W'
    return b[:-3] if b.endswith('_SS') else b
# v0.23a (the author: 'weird reflections in the cockpit glass', standby horizon 'a bit hazy'): every window was a closed glass shell exported
# DOUBLE-sided, so from the seat the crew looked through two blended layers (inner surface + the back of the outer one), both reflecting
# the outside sky probe - a grey-brown film on the RH windshield at its grazing angle.  Now (as the SDK 'Windshield and windows' /
# 'Translucent elements' pages and the 2024 reference aircraft - A2A Aerostar, CTL FA50, Black Square Starship):
#   * window glass single-sided (closed shells: the outer surface faces out, the inner surface faces in - one layer from either side)
#   * the flight-deck glass's INNER surface gets its own material M_GlassIn = MSFS Glass (ASOBO_material_kitty_glass, white, alpha 0.01,
#     roughness 0, metallic 0): Glass materials reflect the cockpit cubemap chosen by cockpit.cfg [GENERAL] cockpit_type (now 1, closed
#     cockpit - the key was missing), not the outside sky; the outer surface keeps the dark exterior look (GLASS_OVR / GLASS_PBR)
#   * instrument cover glass (DU-870, LC-60, standby instruments, compass) = the same MSFS Glass recipe (GLASS_MSFS, post())
GLASS_SS = {'M_Glass', 'M_GlassIn', 'M_WSOut_L', 'M_WSOut_R', 'M_WSIn_L', 'M_WSIn_R'}
GLASS_IN_OBJ = {'GLASS_Cockpit'}                 # closed glass shells seen from the flight deck: inner faces -> M_GlassIn
# v0.39 (rain + wipers, build_rain.py; the author: 'checking the rain on the cockpit windows and pax windows' - no glass used the sim's
# Windshield material, so no rain showed anywhere): every closed glass shell is split, inner faces -> the inner twin of their material;
# the windshield panes carry their own pair (M_WSOut_<s> outside / M_WSIn_<s> inside) for the wiper mask + wiper1State animation.
# Inner = facing the design eye (flight-deck glass) or the fuselage axis (cabin windows, Type III exit glass).
GLASS_IN_OBJ = {'GLASS_Cockpit', 'GLASS_Cabin', 'GLASS_TypeIII_L', 'GLASS_TypeIII_R'}
INNER_OF = {'M_Glass': 'M_GlassIn', 'M_WSOut_L': 'M_WSIn_L', 'M_WSOut_R': 'M_WSIn_R'}
for _k in ('M_WSOut_L', 'M_WSOut_R'): GLASS_OVR[_k] = GLASS_OVR['M_Glass']; GLASS_PBR[_k] = GLASS_PBR['M_Glass']
for _k in ('M_WSIn_L', 'M_WSIn_R'): GLASS_OVR[_k] = GLASS_OVR['M_GlassIn']
# Windshield material (MSFS 2024 SDK: Schemas\ASOBO_material_windshield_v3 + ASOBO_material_rain_options; parameter names / defaults as
# the SDK Blender exporter io_scene_gltf2_msfs_2024 writes them).  Outer faces: rain on the front face (airframe glass); inner faces:
# 'Rain On Backface' (rainDropSide true - cockpit / cabin glass, SDK 'Windshield and windows').  RAIN_SCALE = Rain Drop Tiling
# (higher = smaller drops; exporter default 1.0) - tune in the sim.  Set RAIN = False to export the v0.38 glass.
RAIN = True; RAIN_SCALE = 1.0
WIPER_TEX = 'DO328_WIPER_MASK.PNG'                # build_rain.py writes it (+ .PNG.xml MTL_BITMAP_WIPERMASK) into the texture folder
WIPER_MATS = {'wiper_l': ('MX_M_WSOut_L_SS', 'MX_M_WSIn_L_SS'), 'wiper_r': ('MX_M_WSOut_R_SS', 'MX_M_WSIn_R_SS')}
WS_DEFAULTS = {'detail1Rough': 0.0, 'detail2Rough': 0.0, 'detail1Opacity': 0.0, 'detail2Opacity': 0.0, 'microScratchesTiling': 1.0,
               'microScratchesStrength': 1.0, 'detailNormalRefractScale': 1.0, 'wiperLines': False, 'wiperLinesStrength': 1.0,
               'wiperLinesTiling': 1.0, 'wiper1State': 0.0, 'UVScale': 1.0, 'ssrAttenuation': 1.0, 'cubemapReflectionMasking': False}
_KG = {'ASOBO_material_kitty_glass': {}, 'ASOBO_material_shadow_options': {'noCastShadow': True}}
GLASS_MSFS = {'MX_M_GlassIn': ({'baseColorFactor': [1.0, 1.0, 1.0, 0.01], 'metallicFactor': 0.0, 'roughnessFactor': 0.0},
                               dict(_KG, ASOBO_material_draw_order={'drawOrderOffset': 9})),
              'MX_M_CkGlass': ({'baseColorFactor': [1.0, 1.0, 1.0, 0.01], 'metallicFactor': 0.0, 'roughnessFactor': 0.0},
                               dict(_KG, ASOBO_material_draw_order={'drawOrderOffset': 8})),
              'MX_M_IN_Glass': ({'baseColorFactor': [1.0, 1.0, 1.0, 0.01], 'metallicFactor': 0.0, 'roughnessFactor': 0.0},
                                dict(_KG, ASOBO_material_draw_order={'drawOrderOffset': 8})),
              'MX_M_CMP_Glass': ({'baseColorFactor': [0.85, 0.88, 0.92, 0.04], 'metallicFactor': 0.0, 'roughnessFactor': 0.0},
                                 dict(_KG, ASOBO_material_draw_order={'drawOrderOffset': 8}))}
# v0.26 (the author, v0.25c bug report: '**Still can't read screens in the daylight**'): the cover glass over the self-lit screens (DU-870s,
# chronometers, CD-850, RMUs - M_CkGlass; standby instruments - M_IN_Glass) became MSFS Glass in v0.23a, which reflects the cockpit
# probe: by day the probe holds the sunlit windscreens, and even its 4 % head-on reflection laid a bright film over the pages (black
# turns grey, the lines lose contrast).  The screen glass is now not drawn at all (ASOBO_material_invisible) - the page is seen
# directly, as the real DU-870's anti-glare glass looks from the seats.  Set SCREEN_GLASS_OFF = set() to bring the glass back.
SCREEN_GLASS_OFF = {'MX_M_CkGlass', 'MX_M_IN_Glass'}
# v0.59 (texture plan item B): sim-painted registration (panel.cfg [VPainting01] texture = the material NAME, location interior).  The
# material keeps its Blender name in the glTF and becomes a geometry decal as the SDK asks (Registration Numbers page: Decal, albedo white,
# metallic 0, roughness 0.1, draw order against z-fighting; extension as the SDK Blender exporter io_scene_gltf2_msfs_2024 writes it)
REG_MAT = {'DO328_Registration_Int', 'DO328_Registration_Ext'}   # v1.60: + the exterior plates REG_Ext_L / _R (panel.cfg [VPainting02], location exterior)
REG_DECAL = {'enabled': True, 'mode': 'default', 'baseColorBlendFactor': 1.0, 'metallicBlendFactor': 1.0, 'roughnessBlendFactor': 1.0,
             'normalBlendFactor': 1.0, 'emissiveBlendFactor': 1.0, 'occlusionBlendFactor': 1.0, 'normalOverrideFactor': 1.0,
             'underClearcoat': True, 'decalChan0': True, 'decalChan1': False, 'decalChan2': True}
def mxmat(m, ss=False):
    if m is None: m = bpy.data.materials.get("M_Blockout") or bpy.data.materials.new("M_Blockout")
    ss = ss and (m.name in GLASS_SS or (m.name not in GLASS_OVR and m.diffuse_color[3] >= 0.999))
    key = m.name+("|SS" if ss else "")
    if key in MX: return MX[key]
    xn = GAUGE_MAT.get(m.name) or (m.name if m.name in REG_MAT else None) or "MX_"+m.name+("_SS" if ss else "")
    x = bpy.data.materials.get(xn) or bpy.data.materials.new(xn)
    x.use_backface_culling = ss
    x.use_nodes = True; nt = x.node_tree
    p = next((nd for nd in nt.nodes if nd.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if p is None: nt.nodes.clear(); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(p.outputs[0], out.inputs[0])
    c = list(m.diffuse_color); mt, rg = m.metallic, m.roughness
    if m.name in GLASS_OVR: c, mt, rg = list(GLASS_OVR[m.name]), 0.0, 0.05       # see-through glazing for the sim
    if m.name in GLASS_PBR:                                                          # v0.22: metallic dark glass (see GLASS_PBR)
        mt, rg, bc = GLASS_PBR[m.name]; c = [bc[0], bc[1], bc[2], c[3]]
    if m.name in GAUGE_MAT: c, mt, rg = [0.0, 0.0, 0.0, 1.0], 0.0, 0.35          # gauge screens: black base, emissive (v0.5; scale set in post())
    if m.name in DARK_SCREENS: c, mt, rg = [0.005, 0.005, 0.006, 1.0], 1.0, 1.0  # v0.18b: unpowered-look LCD (v0.22 metallic: no sheen)
    try:
        p.inputs['Emission Color'].default_value = (1.0, 1.0, 1.0, 1.0)
        p.inputs['Emission Strength'].default_value = 1.0 if m.name in GAUGE_MAT else 0.0
    except KeyError: pass
    p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0); p.inputs['Metallic'].default_value = mt
    p.inputs['Roughness'].default_value = rg; p.inputs['Alpha'].default_value = c[3]
    if c[3] < 0.999:
        try: x.surface_render_method = 'BLENDED'
        except Exception: pass
    x.diffuse_color = c; MX[key] = x; return x
# v1.07 (FUSELAGE paint set, tools/ck/fus_tex): every object of a painted texture set exports with ONE textured material (its Painter
# export in texture/: albedo DECAL0, COMP = R occlusion / G roughness / B metallic, normal map) instead of its 54 flat colours - except
# materials with their own sim behaviour (see-through glass, gauge screens, lit / ILT lettering, registration decal, other textures).
# The UVs are UV_TEX (-> TEXCOORD_0, see EVM below).  texsets_draft.json lists the objects of each set.
TEXSET_MATS = {'M_TEX_FUSELAGE': {'set': 'FUSELAGE', 'tex_base': 'DO328_FUS_ALBD.PNG', 'tex_orm': 'DO328_FUS_COMP.PNG',
                                  'tex_nrm': 'DO328_FUS_NORM.PNG'},
               # v1.09 (step 2 paint, UV_TEX from v1.08): 4K base colour + AO / roughness / metal; v1.61: + 4K normal map (panel lines /
               # fastener rows, tools/wtnn/wtn_layout.py)
               'M_TEX_WINGS': {'set': 'WINGS', 'tex_base': 'DO328_WNG_ALBD.PNG', 'tex_orm': 'DO328_WNG_COMP.PNG', 'tex_nrm': 'DO328_WNG_NORM.PNG'},
               'M_TEX_TAIL': {'set': 'TAIL', 'tex_base': 'DO328_TAIL_ALBD.PNG', 'tex_orm': 'DO328_TAIL_COMP.PNG', 'tex_nrm': 'DO328_TAIL_NORM.PNG'},
               'M_TEX_NACELLES': {'set': 'NACELLES', 'tex_base': 'DO328_NAC_ALBD.PNG', 'tex_orm': 'DO328_NAC_COMP.PNG', 'tex_nrm': 'DO328_NAC_NORM.PNG'},   # v1.61: + panel-line / fastener normal maps (tools/wtnn)
               # v1.58 (2026-11-13, Painter GEAR_BAYS_r6.spp / ENGINE_r6.spp, tools/gbe): gear legs / wheels / tyres / brakes / wells / service
               # bays and the whole engine (fan, inlet duct, core under the cowls, exhaust); 4K base colour + AO / roughness / metal, no
               # normal map.  GEAR_BAYS lists only the 94 UV'd objects (texsets_draft): the gear doors stay in FUSELAGE (tex_slots), the
               # dial / glass / needle / sight-glass parts keep their flat materials.
               'M_TEX_GEAR_BAYS': {'set': 'GEAR_BAYS', 'tex_base': 'DO328_GBY_ALBD.PNG', 'tex_orm': 'DO328_GBY_COMP.PNG'},
               'M_TEX_ENGINE': {'set': 'ENGINE', 'tex_base': 'DO328_ENG_ALBD.PNG', 'tex_orm': 'DO328_ENG_COMP.PNG'},
               # v1.62 (2026-11-13, Painter DETAILS_r2.spp, tools/det): antennas, VOR/LOC, wipers, light housings / wells / lamps, wx radar
               # dish, probes, static wicks (43 objects, UV_TEX from det_uv_build r2); 2K base colour + AO / roughness / metal, no normal map.
               # Clear / coloured lenses and the landing-light covers keep their own glass materials (tex_keep).
               'M_TEX_DETAILS': {'set': 'DETAILS', 'tex_base': 'DO328_DET_ALBD.PNG', 'tex_orm': 'DO328_DET_COMP.PNG'},
               # v1.64 (2026-11-13, Painter GEAR_DOORS_r1.spp, tools/gdr): the INSIDES of the 10 gear doors (bay white, gear paint, brush
               # seals, alu, chrome, rubber, connectors); 2K base colour + AO / roughness / metal.  The doors' outer skin stays FUSELAGE
               # (tex_slots, UV_TEX = livery template), so this set is a SECOND set on the same objects: 'uv' names the UV map
               # (UV_TEX2, gdr_uv_build.py) and o['tex_slots2'] the slots that take it (see TEXSETS2 / EVM / merge()).
               'M_TEX_GEAR_DOORS': {'set': 'GEAR_DOORS', 'tex_base': 'DO328_GDR_ALBD.PNG', 'tex_orm': 'DO328_GDR_COMP.PNG', 'uv': 'UV_TEX2'},
               # v1.78 (2026-11-16, Painter CAB_FLOOR_r7.spp / CAB_CARGO_r5.spp, tools/cabdec): INTERIOR sets.  CAB_FLOOR = carpet, cargo floor,
               # seat tracks, galley anti-slip plate, sills (incl. the new main-door threshold CAB_MainDoorSill); CAB_CARGO = cargo lining /
               # walls / ceiling / door jamb (o['tex_slots']: the label decal and the ceiling-light lenses keep their own materials).  2K base
               # colour + AO / roughness / metal, no normal map.  The cabin placards are NOT a set: M_CabDecal carries tex_base / tex_orm
               # (DO328_CAB_DECALS_ALBD / _COMP, 4K atlas) and exports textured on every object through tex_wire (tex_keep inside the sets).
               'M_TEX_CAB_FLOOR': {'set': 'CAB_FLOOR', 'tex_base': 'DO328_CAB_FLOOR_ALBD.PNG', 'tex_orm': 'DO328_CAB_FLOOR_COMP.PNG'},
               'M_TEX_CAB_CARGO': {'set': 'CAB_CARGO', 'tex_base': 'DO328_CAB_CARGO_ALBD.PNG', 'tex_orm': 'DO328_CAB_CARGO_COMP.PNG'},
               # v1.86 door-area pass (2026-11-16): the cargo door's inner skin inside the liner frame takes the cargo lining too - a SECOND
               # set on DOOR_Baggage_L (its outer skin stays FUSELAGE = livery), UV_TEX2 + o['tex_slots2'] as GEAR_DOORS; the liner frame
               # itself (DOOR_BaggageLiner_L, no other set) is a plain CAB_CARGO member (texsets_draft.json).
               'M_TEX_CAB_CARGO_DOOR': {'set': 'CAB_CARGO_DOOR', 'tex_base': 'DO328_CAB_CARGO_ALBD.PNG', 'tex_orm': 'DO328_CAB_CARGO_COMP.PNG', 'uv': 'UV_TEX2'},
               # v1.99GT (2026-11-24, Painter GSE_r3.spp + cloud tools/gse/cloud/paint_gse.py, tools/gse): the ground equipment - GPU + cable,
               # PCA cart + duct, air-start cart + hose (6 objects, UV_TEX from gse_uv_build.py r2); 4K base colour + AO / roughness / metal,
               # no normal map.  Every slot takes the set (no tex_keep materials on them).
               'M_TEX_GSE': {'set': 'GSE', 'tex_base': 'DO328_GSE_ALBD.PNG', 'tex_orm': 'DO328_GSE_COMP.PNG'},
               # v1.99Y (2026-11-24, tools/yoke): control wheels, columns and stick-shaker covers - navy cast paint, glossy centre pad, switch
               # module, legends (6 objects, UV_TEX from yk_uv_build.py r1); 4K base colour + AO / roughness / metal, no normal map.  The columns /
               # shakers carry o['tex_slots'] = ['M_CkYoke'] (their lever / boot / metal faces keep their flat materials).
               'M_TEX_YOKE': {'set': 'YOKE', 'tex_base': 'DO328_YOKE_ALBD.PNG', 'tex_orm': 'DO328_YOKE_COMP.PNG'},
               # v1.99C2 (2026-11-25, tools/ctl): rudder pedals (pads rebuilt with rounded corners / edges, chrome toe-brake rolls, brass
               # hubs), column boots, yoke trim rocker / AP DISC / TCS parts (16 objects, UV_TEX from ctl_build.py r1b); 2K base colour +
               # AO / roughness / metal, no normal map.  Every slot takes the set.
               'M_TEX_CONTROLS': {'set': 'CONTROLS', 'tex_base': 'DO328_CTL_ALBD.PNG', 'tex_orm': 'DO328_CTL_COMP.PNG'}}
TEXSETS = {}; TEXSETS2 = {}
if globals().get('TEXSET_ON', True):
    try:
        # v1.64: a test export may point at a candidate texsets file (env DO328_TEXSETS_JSON, set only by the chain-test .bat)
        _ts = json.load(open(os.environ.get('DO328_TEXSETS_JSON') or (SCR + r"\tools\ext5\texsets_draft.json")))
        for _mn, _cfg in TEXSET_MATS.items():
            _tm = bpy.data.materials.get(_mn) or bpy.data.materials.new(_mn)
            _tm.diffuse_color = (1.0, 1.0, 1.0, 1.0); _tm.metallic = 0.0; _tm.roughness = 0.4
            for _k, _v in _cfg.items():
                if _k not in ('set', 'uv'): _tm[_k] = _v
            for _n in _ts[_cfg['set']]['objects']:
                if _cfg.get('uv'): TEXSETS2[_n] = (_tm, _cfg['uv'])          # v1.64: second set on objects that keep their first one
                else: TEXSETS[_n] = _tm
    except Exception as _e:
        RES['warn'].append('texsets: %r' % (_e,)); TEXSETS = {}; TEXSETS2 = {}
def tex_keep(m):
    """a material that keeps its own export material inside a painted texture set"""
    return m is not None and (m.name in GLASS_OVR or m.name in GLASS_PBR or m.name in GAUGE_MAT or m.name in REG_MAT or m.name in ILT
                              or m.diffuse_color[3] < 0.999 or any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))   # zf1: 'tex_keep' custom prop
log('texset_objects', len(TEXSETS)); log('texset2_objects', len(TEXSETS2))

# =====================================================================================================  5. mesh building
src.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
EVM = {}
for n, o in POOL.items():                                            # all evaluated meshes first (before any datablock is added)
    EVM[n] = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
# v0.86 (2026-10-19, texture set 'DU' in the sim): the textured parts keep their Painter UVs in 'UV_TEX' (build_mainpanel's DU FREEZE
# saves / restores that layer by name); in the export copies UV_TEX becomes the single 'UVMap' layer, so every merged mesh has ONE UV
# set = TEXCOORD_0 for the textured faces (two names gave the merged meshes a TEXCOORD_1 on every vertex - v0.85s +5.5 MB - and made
# the texCoord index depend on which part came first in a merge).
# v1.64: objects with a second texture set (TEXSETS2: the gear-door insides) carry that set's UVs in their own map (UV_TEX2); for the
# faces of the slots in o['tex_slots2'] they are copied into UV_TEX here, so the single export UV set holds both (different materials,
# so the two sheets may overlap in UV space).  Every other face keeps its UV_TEX coordinates.
for _n, _me in EVM.items():
    if _n not in TEXSETS2 or 'UV_TEX' not in _me.uv_layers: continue
    _o = POOL[_n]; _s2 = set(_o.get('tex_slots2') or []); _uvn = TEXSETS2[_n][1]
    if not _s2 or _me.uv_layers.get(_uvn) is None: RES['warn'].append('texset2 %s: no %s / tex_slots2' % (_n, _uvn)); continue
    _sn = [ms.material.name if ms.material else None for ms in _o.material_slots]; _src = _me.uv_layers[_uvn].data; _dst = _me.uv_layers['UV_TEX'].data
    for _p in _me.polygons:
        if _p.material_index < len(_sn) and _sn[_p.material_index] in _s2:
            for _li in _p.loop_indices: _dst[_li].uv = _src[_li].uv
for _me in EVM.values():
    if 'UV_TEX' in _me.uv_layers:
        for _nm in [l.name for l in _me.uv_layers if l.name != 'UV_TEX']: _me.uv_layers.remove(_me.uv_layers[_nm])
        _me.uv_layers['UV_TEX'].name = 'UVMap'
def eval_mesh(o):
    return EVM[o.name].copy()
import numpy as np
def closed_outward(me):
    ne = len(me.edges); nl = len(me.loops)
    if ne == 0 or nl == 0: return False
    le = np.zeros(nl, dtype=np.int64); me.loops.foreach_get('edge_index', le)
    if not np.all(np.bincount(le, minlength=ne) == 2): return False
    co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tv = np.zeros(nt*3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    vol = np.einsum('ij,ij->i', co[tv[:, 0]], np.cross(co[tv[:, 1]], co[tv[:, 2]])).sum()/6.0
    return bool(vol > 0)
# v0.22c (2026-10-07, the author: 'one of the voltmeters appears correct while all the other screens appear washed out'): the face normals
# of most screen quads pointed AWAY from the crew - all five DU-870 faceplates (vertex order mirrored in build_mainpanel), their cover
# glasses, the LH DC voltmeter and LAND ELEV quads (single open quads: bmesh recalc_face_normals picked a side at random), the CD-850
# and LH chronometer glass.  The sim draws a back-facing gauge material dim and grey whatever its emissive (the RH voltmeter, the only
# overhead quad facing the crew, was the 'correct' one).  Every open (non-closed) mesh carrying a screen or instrument-glass material
# now has those faces turned towards the nearer design eye (ckpt_geom EYE, BL +-0.50 / STA 3.94 / WL 3.08).
from mathutils import Vector as _V
FACE_EYE = set(GAUGE_MAT) | set(DARK_SCREENS) | {k for k in GLASS_PBR if k not in ('M_Glass', 'M_CMP_Glass')}
_EYE_L, _EYE_R = _V((0.500, 3.940, 3.080)), _V((-0.500, 3.940, 3.080))
NFLIP = {}
for n, o in POOL.items():
    _nm = [ms.material.name if ms.material else '' for ms in o.material_slots]
    _hit = {i for i, x in enumerate(_nm) if x in FACE_EYE}
    if not _hit or closed_outward(EVM[n]): continue
    _M = o.matrix_world; _R = _M.to_3x3().inverted().transposed()
    _bm = bmesh.new(); _bm.from_mesh(EVM[n]); _k = 0
    for _f in _bm.faces:
        if _f.material_index not in _hit: continue
        _c = _M @ _f.calc_center_median(); _nw = _R @ _f.normal; _eye = _EYE_L if _c.x >= 0 else _EYE_R
        if _nw.dot(_eye-_c) < 0: _f.normal_flip(); _k += 1
    if _k: _bm.to_mesh(EVM[n]); NFLIP[n] = _k
    _bm.free()
log('faces_turned_to_crew', NFLIP)
# v0.23a: inner faces of the flight-deck glass shell -> M_GlassIn (an extra slot appended in merge(); the source objects are not touched)
# v0.39: every shell in GLASS_IN_OBJ, each glass material -> its inner twin (INNER_OF)
def _inner_mat(nm):
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.diffuse_color = (1.0, 1.0, 1.0, 0.01); return m
GLASS_IN = _inner_mat('M_GlassIn')
GSPLIT = {}; GSPLIT_SLOTS = {}
_EYE_C = _V((0.0, 3.940, 3.080))
for n in [n for n in POOL if n in GLASS_IN_OBJ]:
    o = POOL[n]; _nm = [ms.material.name if ms.material else '' for ms in o.material_slots]
    _tw = {i: INNER_OF[x] for i, x in enumerate(_nm) if x in INNER_OF}
    if not _tw: continue
    _new = {}; _extra = []
    for i, t in _tw.items(): _new[i] = len(_nm)+len(_extra); _extra.append(t)
    _M = o.matrix_world; _R = _M.to_3x3().inverted().transposed()
    _bm = bmesh.new(); _bm.from_mesh(EVM[n]); _k = 0
    for _f in _bm.faces:
        if _f.material_index not in _tw: continue
        _c = _M @ _f.calc_center_median()
        _in = _EYE_C if n == 'GLASS_Cockpit' else _V((0.0, _c.y, 2.75))
        if (_R @ _f.normal).dot(_in-_c) > 0: _f.material_index = _new[_f.material_index]; _k += 1
    _bm.to_mesh(EVM[n]); _bm.free(); GSPLIT[n] = _k; GSPLIT_SLOTS[n] = _extra
log('glass_inner_faces', GSPLIT)
SIDED = {n: bool(bool(POOL[n].get('single_sided')) or closed_outward(EVM[n])) for n in POOL}   # v0.8: plain bools (numpy.bool broke use_backface_culling)
log('single_sided_objects', sum(SIDED.values())); log('double_sided_objects', len(SIDED)-sum(SIDED.values()))
# v1.99P5 (the author 2026-11-24: "You can start 1 2 and 3 now" - P5): the static groups are merged and then cut into <= MAXV-vertex chunks
#   (split_mesh); each chunk used to get its own smooth normals, so the vertices along a cut were shaded from one side only - faint
#   shading seams on the cut lines (fuselage > 5 deg normal mismatch: 262 at v1.99GT, 98 at v1.99MH).  Now the corner normals are worked
#   out once on the whole merged mesh (with each part's own custom normals where it has them, e.g. the gear-bay pieces split for v1.99R2)
#   and carried through the cuts in a corner attribute 'p5_nrm'; every exported mesh gets them back as custom normals (p5_apply).
P5_ATTR = 'p5_nrm'
def _corner_normals(me):
    cn = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); return cn.reshape(-1, 3)
def p5_apply(me):
    """corner attribute 'p5_nrm' -> custom normals, attribute removed (no-op without it)"""
    at = me.attributes.get(P5_ATTR)
    if at is None: return False
    v = np.zeros(len(me.loops) * 3); at.data.foreach_get('vector', v); v = v.reshape(-1, 3)
    me.attributes.remove(at)
    if len(v) == 0: return False
    ln = np.linalg.norm(v, axis=1); bad = ln < 1e-9
    if bad.any(): v[bad] = _corner_normals(me)[bad]; ln[bad] = 1.0
    me.normals_split_custom_set((v / ln[:, None]).tolist())
    return True
def merge(parts, name):
    """parts = [(object, matrix into the target space)] -> one mesh with export materials"""
    mats = []; bm = bmesh.new()
    for o, M in parts:
        me = eval_mesh(o)
        if me.has_custom_normals and len(me.loops):                                   # v1.99P5: the part's own (custom) normals, carried
            _cn = _corner_normals(me); _N = np.array(M.to_3x3().inverted().transposed())
            _cn = _cn @ _N.T; _cn /= np.maximum(np.linalg.norm(_cn, axis=1)[:, None], 1e-12)
            _at = me.attributes.new(P5_ATTR, 'FLOAT_VECTOR', 'CORNER'); _at.data.foreach_set('vector', _cn.ravel())
        ss = SIDED.get(o.name, False)
        tm = TEXSETS.get(o.name)                                                   # v1.07: painted texture set (see TEXSET_MATS)
        _tsl = o.get('tex_slots')                                                   # v1.56 gear doors: only these slots take the set material
        if tm is not None: slots = [mxmat(ms.material if (tex_keep(ms.material) or (_tsl is not None and (ms.material is None or ms.material.name not in list(_tsl)))) else tm, ss) for ms in o.material_slots] or [mxmat(tm, ss)]
        else: slots = [mxmat(ms.material, ss) for ms in o.material_slots] or [mxmat(None, ss)]
        _t2 = TEXSETS2.get(o.name)                                                  # v1.64: second set (gear-door insides) on tex_slots2
        if _t2 is not None and o.get('tex_slots2'):
            _s2 = set(o['tex_slots2'])
            slots = [mxmat(_t2[0], ss) if (k < len(o.material_slots) and o.material_slots[k].material is not None and o.material_slots[k].material.name in _s2
                                         and not tex_keep(o.material_slots[k].material)) else x for k, x in enumerate(slots)]
        if o.name in GSPLIT: slots += [mxmat(_inner_mat(t), ss) for t in GSPLIT_SLOTS[o.name]]     # v0.23a / v0.39
        idx = []
        for x in slots:
            if x not in mats: mats.append(x)
            idx.append(mats.index(x))
        mi = [0]*len(me.polygons); me.polygons.foreach_get('material_index', mi)
        me.polygons.foreach_set('material_index', [idx[i] if i < len(idx) else idx[0] for i in mi])
        me.transform(M)
        if M.to_3x3().determinant() < 0: me.flip_normals()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for x in mats: out.materials.append(x)
    if len(out.loops):                                                                # v1.99P5: normals of the whole merged mesh
        _cn = _corner_normals(out); _at = out.attributes.get(P5_ATTR)
        if _at is not None:
            _pv = np.zeros(len(out.loops) * 3); _at.data.foreach_get('vector', _pv); _pv = _pv.reshape(-1, 3)
            _own = np.linalg.norm(_pv, axis=1) > 1e-9; _cn[_own] = _pv[_own]
        else:
            _at = out.attributes.new(P5_ATTR, 'FLOAT_VECTOR', 'CORNER')
        _at.data.foreach_set('vector', _cn.ravel())
    return out
def split_mesh(me, name):
    """split a mesh into pieces of <= MAXV vertices (recursive median cut on face centres)"""
    if len(me.vertices) <= MAXV: return [me]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    pieces = []
    def rec(face_idx, depth):
        vs = set()
        for i in face_idx:
            for v in bm.faces[i].verts: vs.add(v.index)
        if len(vs) <= MAXV or depth > 12:
            pieces.append(face_idx); return
        C = [bm.faces[i].calc_center_median() for i in face_idx]
        ext = [max(c[k] for c in C)-min(c[k] for c in C) for k in range(3)]; k = ext.index(max(ext))
        order = sorted(range(len(face_idx)), key=lambda j: C[j][k]); h = len(order)//2
        rec([face_idx[j] for j in order[:h]], depth+1); rec([face_idx[j] for j in order[h:]], depth+1)
    rec(list(range(len(bm.faces))), 0)
    out = []
    for k, fi in enumerate(pieces):
        b2 = bm.copy(); b2.faces.ensure_lookup_table(); keep = set(fi)
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in keep], context='FACES')
        m2 = bpy.data.meshes.new("%s_%02d" % (name, k)); b2.to_mesh(m2); b2.free()
        for x in me.materials: m2.materials.append(x)
        out.append(m2)
    bm.free(); bpy.data.meshes.remove(me)
    return out
MI = {}
def ilt_mat(x):
    """v0.43: the integral-lit twin of an export material (same paint; emissive set in post())"""
    if x.name in MI: return MI[x.name]
    y = x.copy(); y.name = 'MI_'+x.name[3:]; MI[x.name] = y; return y
def ilt_split(me):
    """v0.43: cut the integral-lit faces of a static mesh out into one mesh per circuit -> (rest, {circuit: mesh})"""
    slot = {i: ILT[ilt_base(x.name)][0] for i, x in enumerate(me.materials) if x and ilt_base(x.name) in ILT}
    if not slot: return me, {}
    bm = bmesh.new(); bm.from_mesh(me); out = {}
    for circ in sorted(set(slot.values())):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if slot.get(f.material_index) != circ], context='FACES')
        if not b2.faces: b2.free(); continue
        m2 = bpy.data.meshes.new(me.name+'_ILT_'+circ); b2.to_mesh(m2); b2.free()
        for i, x in enumerate(me.materials): m2.materials.append(ilt_mat(x) if i in slot else x)
        out[circ] = m2
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in slot], context='FACES')
    bm.to_mesh(me); bm.free()
    return me, out
def ilt_remap(me):
    """v0.43: inside a node mesh, swap the integral-lit material slots -> set of circuits"""
    used = {p.material_index for p in me.polygons}; circ = set()
    for i, x in enumerate(list(me.materials)):
        if x and i in used and ilt_base(x.name) in ILT: me.materials[i] = ilt_mat(x); circ.add(ILT[ilt_base(x.name)][0])
    return circ
RES['ilt'] = {}
GROUPS = [('EXT_Fuselage', 'fuselage'), ('EXT_Nose', 'nose'), ('EXT_Wing', 'wing'), ('EXT_Empennage', 'empennage'),
          ('EXT_Engine_L', 'engine_l'), ('EXT_Engine_R', 'engine_r'), ('EXT_Nacelles', 'nacelles'), ('EXT_MLG_L', 'mlg_l'),
          ('EXT_MLG_R', 'mlg_r'), ('EXT_NLG', 'nlg'), ('EXT_NLG_R', 'nlg'), ('EXT_Gear', 'gear'), ('EXT_Doors', 'doors'),
          ('EXT_Bays', 'bays'), ('EXT_Glass', 'glass'), ('EXT_Misc', 'misc'), ('EXT_Details', 'details'), ('EXT', 'exterior'),
          ('INT_Seats', 'cabin_seats'), ('INT_Galley', 'cabin_galley'), ('INT_Lav', 'cabin_lav'), ('INT_Furnishing', 'cabin_furn'),
          ('INT_Baggage', 'cabin_baggage'),                     # v0.38 baggage compartment (build_cargo.py)
          ('INT_Cabin', 'cabin'), ('INT_Cockpit', 'cockpit')]
def group_of(o):
    if o.get('msfs_env_occluder'): return 'env_occluder'           # v0.18: alone in its own mesh, so it stays one closed shell
    if o.get('msfs_group'): return sname(str(o['msfs_group']))      # v0.56: own static group (cowl_anim.py: undercowl_l / _r, shown by
                                                                   # make_cfg only while a cowl is open) -> RES['vis'][group] = nodes
    names = [c.name for c in o.users_collection]
    for cn, g in GROUPS:
        if cn in names: break
    else: g = 'misc'
    if o.name.startswith('WING_DeiceBoot_'): return 'wboot'                     # v1.11: boots inflate (flex_wire) - own groups
    if o.name.startswith('EMP_DeiceBoot_'): return 'tboot'
    if g in ('misc', 'details') and FLEX_WINGSIDE.match(o.name): g = 'wing'      # v1.10: wing-side static parts bend with the wing
    return g

def build_scene(scname, pool):
    sc = bpy.data.scenes.get(scname)
    if sc:
        for o in list(sc.objects):
            me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        for a in [a for a in bpy.data.actions if a.name.startswith(scname+"__")]: bpy.data.actions.remove(a)
    else:
        sc = bpy.data.scenes.new(scname)
    sc.frame_start = 0; sc.frame_end = 100; sc.render.fps = 24
    names = [n for n in pool]
    # --- static groups
    stat = {}
    for n in names:
        if owner(n) is None: stat.setdefault(group_of(pool[n]), []).append(n)
    placed = sum(1 for n in names if owner(n) is None or (owner(n) in pool))
    if placed != len(names): RES['warn'].append("%s: %d objects owned by nodes outside this model (dropped)" % (scname, len(names)-placed))
    nv = 0; nobj = 0
    for g, ns in sorted(stat.items()):
        ns2 = [n for n in ns if det3(REST[n]) > 1e-12]
        if len(ns2) < len(ns): RES['warn'].append("%s: %d zero-scaled static objects skipped" % (g, len(ns)-len(ns2)))
        if not ns2: continue
        me = merge([(pool[n], T_REF @ REST[n]) for n in ns2], g)
        me, ilt = ilt_split(me)                                              # v0.43: integral-lit lettering -> its own nodes
        for k, m in enumerate(split_mesh(me, g)):
            if p5_apply(m): RES['p5'] = RES.get('p5', 0) + 1                    # v1.99P5
            o = bpy.data.objects.new(sname("%s_%02d" % (g, k)), m); sc.collection.objects.link(o); nv += len(m.vertices); nobj += 1
            if g.startswith('undercowl'): RES.setdefault('vis', {}).setdefault(g, []).append(o.name)
        for circ, mi in ilt.items():
            for k, m in enumerate(split_mesh(mi, "ILT_%s_%s" % (circ, g))):
                if p5_apply(m): RES['p5'] = RES.get('p5', 0) + 1                # v1.99P5
                nm = sname("ILT_%s_%s_%02d" % (circ, g, k)); o = bpy.data.objects.new(nm, m); sc.collection.objects.link(o)
                nv += len(m.vertices); nobj += 1; RES['ilt'][nm] = circ
    # --- nodes (parents before children)
    nodes = [n for n in names if n in NODE]
    def depth(n):
        d = 0; p = node_parent(n)
        while p: d += 1; p = node_parent(p)
        return d
    nodes.sort(key=depth); made = {}
    for n in nodes:
        members = [m for m in names if owner(m) == n]
        Wn, getW = mesh_space(n)
        if Wn is None: RES['warn'].append("node %s never visible - skipped" % n); continue
        me = merge([(pool[m], Wn.inverted() @ getW(m)) for m in members], sname(n))
        ic = ilt_remap(me)                                                   # v0.43: integral-lit lettering on a moving part
        if ic:
            RES['ilt'][sname(n)] = sorted(ic)[0]
            if len(ic) > 1: RES['warn'].append("node %s: integral lighting of several circuits %s (first used)" % (n, sorted(ic)))
        if len(me.vertices) > MAXV: RES['warn'].append("node %s has %d verts (> %d, not split)" % (n, len(me.vertices), MAXV))
        if p5_apply(me): RES['p5_nodes'] = RES.get('p5_nodes', 0) + 1                # v1.99P5
        o = bpy.data.objects.new(sname(n), me); sc.collection.objects.link(o); made[n] = o; nv += len(me.vertices); nobj += 1
        p = node_parent(n)
        o.rotation_mode = 'QUATERNION'
        if p and p in made:
            o.parent = made[p]; o.matrix_parent_inverse = Matrix.Identity(4); L = rest_local(n, p)
        else:
            p = None; L = T_REF @ REST[n]
        o.matrix_basis = L
        o["src"] = n
    # --- animation: one action per (node, clip), pushed to an NLA track named after the clip
    nclip = {}
    for n, o in made.items():
        p = o.parent["src"] if o.parent is not None else None
        for clip, D in CLIPS.items():
            if n not in D: continue
            mats = D[n]; Ls = []
            for f in FRAMES:
                if p:
                    Pw = CLIPS[clip][p][f] if p in D else REST[p]
                    Ls.append(rel(Pw, mats[f], rest_local(n, p)))
                else:
                    Ls.append(T_REF @ mats[f])
            L0 = o.matrix_basis.copy()
            if max(abs(a-b) for L in Ls for ra, rb in zip(L, L0) for a, b in zip(ra, rb)) < 1e-5: continue
            if not o.animation_data: o.animation_data_create()
            act = bpy.data.actions.new(scname+"__"+clip+"__"+o.name); o.animation_data.action = act
            q_prev = None
            for f, L in zip(FRAMES, Ls):
                loc, q, s = L.decompose()
                if q_prev is not None and q_prev.dot(q) < 0: q = -q
                q_prev = q
                o.location = loc; o.rotation_quaternion = q; o.scale = s
                o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('scale', frame=f)
            slot = o.animation_data.action_slot if hasattr(o.animation_data, 'action_slot') else None
            o.animation_data.action = None
            tr = o.animation_data.nla_tracks.new(); tr.name = clip
            stp = tr.strips.new(clip, 0, act)
            if slot is not None and hasattr(stp, 'action_slot'):
                try: stp.action_slot = slot
                except Exception as ex: RES['warn'].append("slot %s: %s" % (o.name, ex))
            o.matrix_basis = L0
            nclip[clip] = nclip.get(clip, 0)+1
    RES['clips'][scname] = nclip
    log(scname+'_objects', nobj); log(scname+'_verts', nv)
    return sc

def export(sc, path):
    win = bpy.context.window_manager.windows[0]; old = win.scene
    win.scene = sc
    try:
        with bpy.context.temp_override(window=win, scene=sc):
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', use_active_scene=True, export_apply=False,
                export_yup=True, export_animations=True, export_animation_mode='ACTIONS', export_merge_animation='NLA_TRACK',
                export_force_sampling=True, export_optimize_animation_size=False, export_anim_slide_to_zero=True,
                export_frame_range=False, export_vertex_color='NONE', export_materials='EXPORT', export_image_format='NONE',
                export_extras=False, export_cameras=False, export_lights=False, export_normals=True, export_tangents=False,
                use_mesh_edges=False, use_mesh_vertices=False, export_skins=False, export_morph=False,
                export_draco_mesh_compression_enable=False, export_pointer_animation=False)
    finally:
        win.scene = old
# v0.35 (2026-10-09, crew seats v3 - build_crewseat.py): sheepskin covers.  The working file's M_Fleece_* materials carry
#   fleece_tex (texture file), fleece_fac (colour factor: the shells darken toward the roots), fleece_cut (alpha cutoff - shells / fins).
# Here they become textured glTF materials: shells and fins alphaMode MASK with rising cutoffs (one texture, lock heights in alpha:
# a texel shows up to the layer whose cutoff is below its height), double-sided; the root layer opaque.  The PNGs live in the
# aircraft's texture folder (PackageSources ...\Dornier328Jet\texture\ + one <name>.PNG.xml BitmapConfiguration each: MSFS 2024
# compiles SimObject textures only with one - the 2020 .PNG.json flags are ignored, v0.35b seats came out checkerboard) and are referenced relative to the model
# folder; the package build converts them.  No normal map (the root layer is mostly under the shells; tangents are not exported).
FLEECE_URI = '../texture/'
def fleece_wire(g):
    mats = [m for m in g.get('materials', []) if m.get('name', '').startswith('MX_M_Fleece_')]
    if not mats: return 0
    imgs = g.setdefault('images', []); texs = g.setdefault('textures', []); smp = g.setdefault('samplers', [])
    smp.append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}); si = len(smp)-1; idx = {}
    def tex(name):
        if name not in idx:
            imgs.append({'uri': FLEECE_URI+name}); texs.append({'sampler': si, 'source': len(imgs)-1}); idx[name] = len(texs)-1
        return idx[name]
    n = 0
    for m in mats:
        src = bpy.data.materials.get(re.sub(r'_SS$', '', m['name'])[3:])
        if src is None or 'fleece_tex' not in src.keys(): RES['warn'].append('fleece: no source for %s' % m['name']); continue
        f = float(src.get('fleece_fac', 1.0))
        m['pbrMetallicRoughness'] = {'baseColorTexture': {'index': tex(str(src['fleece_tex']))}, 'baseColorFactor': [f, f, f, 1.0],
                                     'metallicFactor': 0.0, 'roughnessFactor': 0.92}
        m.pop('emissiveFactor', None); m.pop('normalTexture', None)
        if 'fleece_cut' in src.keys():
            m['alphaMode'] = 'MASK'; m['alphaCutoff'] = round(float(src['fleece_cut']), 4); m['doubleSided'] = True
        else:
            m.pop('alphaMode', None); m.pop('alphaCutoff', None)
        n += 1
    return n
# v0.36 (RWP legends, rwp_tex.py): Blender material props -> glTF textures ('../texture/<name>', sampler linear-mipmap, clamped):
#   tex_base  baseColorTexture (factor 1, roughness tex_rough)
#   tex_emis  emissiveTexture x LIT_EMIS x emis_k, black base, the sim's day multiplier LIT_DAY (as the M_OH_Lit<c> lamps)
# every texture needs <name>.xml (BitmapConfiguration) beside it in PackageSources\SimObjects\...\texture (tex/gen_rwp.py writes them)
def tex_wire(g):
    mats = []
    for m in g.get('materials', []):
        src = bpy.data.materials.get(re.sub(r'_SS$', '', m.get('name', ''))[3:])
        if src is not None and ('tex_base' in src.keys() or 'tex_emis' in src.keys() or 'tex_leg' in src.keys()): mats.append((m, src))
    if not mats: return 0
    imgs = g.setdefault('images', []); texs = g.setdefault('textures', []); smp = g.setdefault('samplers', [])
    smp.append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}); si = len(smp)-1; idx = {}
    def tex(name):
        if name not in idx:
            imgs.append({'uri': FLEECE_URI+name}); texs.append({'sampler': si, 'source': len(imgs)-1}); idx[name] = len(texs)-1
        return idx[name]
    used = g.setdefault('extensionsUsed', [])
    for m, src in mats:
        if 'tex_leg' in src.keys():       # v0.92 LTX lettering quads: atlas base colour with alpha (BLEND - the mips fade the letters
            # smoothly with distance instead of breaking up), the ILT twin (MI_, emissive factor set in post) also gets the lighting mask
            m['pbrMetallicRoughness'] = {'baseColorTexture': {'index': tex(str(src['tex_leg']))}, 'baseColorFactor': [1.0, 1.0, 1.0, 1.0],
                                         'metallicFactor': float(src.get('tex_metal', 0.0)), 'roughnessFactor': float(src.get('tex_rough', 0.5))}
            # v1.00 (cap legends as texture): 'tex_metal' 1 on the unlit switch-light legends = the dead-front metal of DEADFRONT_METAL
            if 'lit' in src.keys() and 'tex_leg_emis' in src.keys():      # lit twin lettering (annunciator legends): LIT colour, own glow
                c = LIT.get(str(src['lit']), LIT['W']); m['emissiveFactor'] = [round(v*LIT_EMIS, 4) for v in c]
                m['emissiveTexture'] = {'index': tex(str(src['tex_leg_emis']))}
                m.setdefault('extensions', {})['ASOBO_material_emissive'] = {'emissiveDayMultiplier': round(LIT_DAY, 3), 'emissiveNightMultiplier': 1.0}
                if 'ASOBO_material_emissive' not in used: used.append('ASOBO_material_emissive')
            elif m.get('emissiveFactor') and 'tex_leg_emis' in src.keys(): m['emissiveTexture'] = {'index': tex(str(src['tex_leg_emis']))}
            else: m.pop('emissiveTexture', None); m.pop('emissiveFactor', None)
            m['alphaMode'] = 'BLEND'; m.pop('alphaCutoff', None); m.pop('normalTexture', None)
            continue
        if 'tex_base' in src.keys():
            m['pbrMetallicRoughness'] = {'baseColorTexture': {'index': tex(str(src['tex_base']))}, 'baseColorFactor': [1.0, 1.0, 1.0, 1.0],
                                         'metallicFactor': 0.0, 'roughnessFactor': float(src.get('tex_rough', 0.4))}
            if 'tex_orm' in src.keys():   # v0.86: Asobo COMP (MTL_BITMAP_METAL_ROUGH_AO: R occlusion, G roughness, B metallic), as Asobo's
                ti = tex(str(src['tex_orm']))   # exporter writes it: metallicRoughness + occlusion from the same image, factors 1
                m['pbrMetallicRoughness'].update({'metallicRoughnessTexture': {'index': ti}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0})
                m['occlusionTexture'] = {'index': ti}
            if 'tex_nrm' in src.keys():   # v1.07: tangent-space normal map (MTL_BITMAP_NORMAL; DirectX green, as the SDK asks)
                m['normalTexture'] = {'index': tex(str(src['tex_nrm'])), 'scale': float(src.get('tex_nrm_scale', 1.0))}
            m.pop('emissiveFactor', None); m.pop('emissiveTexture', None)
        if 'tex_emis' in src.keys():
            k = round(LIT_EMIS*float(src.get('emis_k', 1.0)), 4)
            m['pbrMetallicRoughness'] = {'baseColorFactor': [0.02, 0.0, 0.0, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.3}
            m['emissiveTexture'] = {'index': tex(str(src['tex_emis']))}; m['emissiveFactor'] = [k, k, k]
            m.setdefault('extensions', {})['ASOBO_material_emissive'] = {'emissiveDayMultiplier': round(LIT_DAY, 3), 'emissiveNightMultiplier': 1.0}
            if 'ASOBO_material_emissive' not in used: used.append('ASOBO_material_emissive')
        if 'tex_nrm' not in src.keys(): m.pop('normalTexture', None)
        m.pop('alphaMode', None); m.pop('alphaCutoff', None)
    return len(mats)
# v0.39: rain + wipers (see RAIN / WIPER_MATS).  Windshield materials get ASOBO_material_windshield_v3 + ASOBO_material_rain_options; the
# windshield panes the wiper mask; the clips wiper_l / wiper_r an ASOBO_property_animation channel per pane material
# ('materials/<i>/extensions/ASOBO_material_windshield_v3/wiper1State', as the SDK Blender exporter writes it), 0 -> 1 over the clip
# (= the arm angle fraction, the mask's R channel).  The new keyframe values are appended to the .bin.
import struct
def _bin_append(g, path, floats):
    buf = g['buffers'][0]; bp = os.path.join(os.path.dirname(path), buf['uri'])
    data = struct.pack('<%df' % len(floats), *floats)
    with open(bp, 'r+b') as f:
        f.seek(0, 2); end = f.tell(); pad = (-end) % 4; f.write(b'\0'*pad); off = end+pad; f.write(data)
    buf['byteLength'] = off+len(data)
    g.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
    g.setdefault('accessors', []).append({'bufferView': len(g['bufferViews'])-1, 'componentType': 5126, 'count': len(floats),
                                          'type': 'SCALAR', 'min': [min(floats)], 'max': [max(floats)]})
    return len(g['accessors'])-1
def _acc_read(g, path, ai):
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
    bp = os.path.join(os.path.dirname(path), g['buffers'][bv.get('buffer', 0)]['uri'])
    with open(bp, 'rb') as f:
        f.seek(bv.get('byteOffset', 0)+a.get('byteOffset', 0)); raw = f.read(4*a['count'])
    return list(struct.unpack('<%df' % a['count'], raw))
def rain_wire(g, path, need):
    if not RAIN: return {}
    info = {}; mats = g.get('materials', [])
    names = {m.get('name', ''): i for i, m in enumerate(mats)}
    tex_i = None
    if any(n in names for pair in WIPER_MATS.values() for n in pair):
        imgs = g.setdefault('images', []); texs = g.setdefault('textures', []); smp = g.setdefault('samplers', [])
        smp.append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071})
        imgs.append({'uri': FLEECE_URI+WIPER_TEX}); texs.append({'sampler': len(smp)-1, 'source': len(imgs)-1}); tex_i = len(texs)-1
    for m in mats:
        base = re.sub(r'_SS$', '', m.get('name', ''))
        if base not in ('MX_M_Glass', 'MX_M_WSOut_L', 'MX_M_WSOut_R', 'MX_M_GlassIn', 'MX_M_WSIn_L', 'MX_M_WSIn_R'): continue
        inner = base in ('MX_M_GlassIn', 'MX_M_WSIn_L', 'MX_M_WSIn_R')
        ws = dict(WS_DEFAULTS)
        if base.startswith('MX_M_WS') and tex_i is not None: ws['wiperMaskTexture'] = {'index': tex_i}
        ex = m.setdefault('extensions', {}); ex.pop('ASOBO_material_kitty_glass', None)
        ex['ASOBO_material_windshield_v3'] = ws
        ex['ASOBO_material_rain_options'] = {'rainDropScale': RAIN_SCALE, 'rainDropSide': inner}
        if inner:                                                   # the v0.23a MSFS-glass look from inside, now as Windshield
            m['pbrMetallicRoughness'] = {'baseColorFactor': [1.0, 1.0, 1.0, 0.01], 'metallicFactor': 0.0, 'roughnessFactor': 0.0}
            ex.setdefault('ASOBO_material_shadow_options', {'noCastShadow': True})
            ex.setdefault('ASOBO_material_draw_order', {'drawOrderOffset': 9})
        m['alphaMode'] = 'BLEND'; m.pop('emissiveFactor', None)
        info[m['name']] = 'in' if inner else 'out'
    anims = {a.get('name'): a for a in g.get('animations', [])}
    for clip, pair in WIPER_MATS.items():
        if not any(mn in names for mn in pair): continue                   # model without the windshield panes (interior)
        a = anims.get(clip)
        if a is None or not a.get('samplers') or not a.get('channels'): info['anim_'+clip] = 'missing'; continue
        tin = a['samplers'][a['channels'][0]['sampler']]['input']
        times = _acc_read(g, path, tin); t0, t1 = times[0], times[-1]
        vals = [round((t-t0)/(t1-t0), 6) if t1 > t0 else 0.0 for t in times]
        ao = _bin_append(g, path, vals)
        a['samplers'].append({'input': tin, 'output': ao, 'interpolation': 'LINEAR'}); si = len(a['samplers'])-1
        ch = [{'sampler': si, 'target': 'materials/%d/extensions/ASOBO_material_windshield_v3/wiper1State' % names[mn]} for mn in pair if mn in names]
        a.setdefault('extensions', {})['ASOBO_property_animation'] = {'channels': ch}
        info['anim_'+clip] = [len(ch), len(vals)]
    if info:
        need += ['ASOBO_material_windshield_v3', 'ASOBO_material_rain_options', 'ASOBO_material_shadow_options', 'ASOBO_material_draw_order']
        if any(k.startswith('anim_') and isinstance(v, list) for k, v in info.items()): need.append('ASOBO_property_animation')
    return info
# v1.10 (2026-10-23, plan step 2b): WING FLEX.  Done on the written glTF (Blender's skin export is not used):
#   - joints: WFX_Root (identity, = the centre section) with children WFX_L_01..N / WFX_R_01..N at spanwise stations s_k = k L / N
#     (s = |x| - x_root, L = x_tip - x_root, glTF x = +left).  Every joint RESTS at identity (inverse bind matrices = identity), and
#     its animated TRS is the bending transform at its station: rotation by the local slope about the fore-aft axis through the
#     wing's mid-thickness line, plus the deflection w(s) straight up.
#   - shape: uniformly loaded cantilever, w = d f(s/L), f(u) = u^2 (6 - 4u + u^2) / 3 (f(1) = 1, zero slope at the root)
#   - skin: the static wing-side group meshes (FLEX_SKIN: wing / engines / under-cowl parts; group_of moves the wing-side parts of
#     'misc' into 'wing') get JOINTS_0 / WEIGHTS_0 = linear between the two nearest stations (root joint inboard of x_root)
#   - followers: every root-level moving node on the wing (flaps, ailerons, spoilers + actuators, cowl doors, fans, refuel door)
#     is re-parented under a new node WFX_F_<name> (rest identity) that carries the bending transform at the node's centre - so
#     the part's own clip is untouched and it rides on the bent wing (rigid; error at the ends of the 5.8 m flap ~ 6 % of d^2-ish,
#     < 1 cm at the cruise deflection)
#   - clips wing_flex_l / wing_flex_r, keys 0..100 like every clip: d = (frame - 50) / 50 * d_max (tip deflection, metres)
#   - long moving parts (FLEX_SKINPART: flaps 5.8 m, ground spoilers) bend along their span instead: one hinge joint WFX_<part>_kk per
#     station they cross, child of that station's joint, carrying the part's own clip channels (moved off the part node, which
#     goes to identity with a skin of its own; vertices stay in the part's local space, inverse bind = identity)
FLEX = {'x_root': 0.95, 'x_tip': 10.60, 'n_st': 12, 'd_max': 0.40, 'y_root': 1.40, 'y_slope': -0.009}
FLEX_WINGSIDE = re.compile(r'^(WING_|LIGHT_WingTip_|BAY_RefuelAdapter_|PYL_|NAC_|ENG_)')
FLEX_SKIN = re.compile(r'^(wing|engine_l|engine_r|undercowl_l|undercowl_r|nacelles)_\d\d$')
FLEX_FOLLOW = re.compile(r'^(WING_|NAC_|ENG_|PYL_|DOOR_Refuel_)')
FLEX_SKINPART = re.compile(r'^WING_(Flap|SpoilerGndIn|SpoilerGndOut)_[LR]$')
# v1.11 (2026-10-24, plan step 2c): DE-ICER BOOT INFLATION.  Boot groups (F-IR p15 de-ice timing chart, as the MFD ICE PROTECT page and
# IceLogic's L:DO328_ICE_STEP 1..5): 1 OSW outer wing (both), 2 OSS fin upper + HT LH inner + HT RH outer, 3 ISS fin lower + HT LH outer
# + HT RH inner, 4 MSW middle wing, 5 ISW inner wing.  Wing boot = 5 segments per side (TMJ Structures 5.2.3; joints rib 8 / pylon /
# rib 12 / rib 18): inner = the two inboard of the pylon, middle = the next two, outer = the last (INFERRED from LVars 'MSW + pylon',
# 'ISW + pylon').  Each boot piece gets inflation joints that scale its cross-section (thickness + fore-aft axes, not the span) by 1 + e
# about the LE centre line (nose point moved aft by the local LE half-thickness h; linear fits along the piece), e = BOOT['bulge'] / h:
# the nose bulges BOOT['bulge'], tapering to 0 at the bonded aft edges (a = 1 - smoothstep(0.5, 1, chordwise fraction)) and at the
# segment ends (BOOT['end'] m).
# v1.11b (section review: the v1 single e = bulge / h over-inflated the thicker aft part of the boot - up to 12 mm a side - and the
# linear fits left 2-5 mm lips at some aft edges): slab tables along each piece (every 3 cm, np.interp) instead of linear fits, so the
# chordwise taper ends exactly at the local bonded edges; two scale factors per joint about the boot's half-chord centre - chordwise
# e_c = bulge / (nose - centre) moves the nose BOOT['bulge'] forward, thickness e_t = bulge / (half-thickness at the half chord) moves
# the surface there BOOT['bulge'] out (an elliptical offset of the LE); tail pieces get a joint every <= BOOT['tail_dx'] m (was 2).
# Slab rows whose boot chord is under 0.4 x the piece median (rows that only caught a cut-out rim) or over 1.8 x (the wrap round the
# stabiliser tip) are dropped; the half-thickness at the half chord comes from the vertices nearest that station on each side.
# The inflation share also fades to 0 within BOOT['edge'] m of the boot's rim (edges sharper than BOOT['sharp'] deg on the solidified
# shell: bonded aft edges, segment ends and the cut-out round the RH refuel coupling, which the slab taper did not see - 15 mm there).  Wing pieces: one joint per flex station the piece spans, child of that station joint (weights:
# flex k / k+1 x (1 - a), inflation k / k+1 x a) - inflated or not, the boot bends with the wing.  Tail pieces: one joint at each end,
# children of WFX_Root.  All joints rest at identity; clip boot_g animates its joints' scale / translation (0 deflated, 100 inflated).
BOOT = {'bulge': 0.007, 'edge': 0.05, 'sharp': 50.0, 'slab': 0.03, 'step': 0.03, 'taper0': 0.6, 'tail_dx': 0.15}
BOOT_WING = [(0.90, 2.82, 5), (2.82, 3.55, 5), (3.55, 4.29, 4), (4.29, 6.795, 4), (6.795, 9.20, 1)]     # |x| ranges -> group (v1.79: inner piece from 0.90 - the boot root now ends at |x| 0.96; was 1.35)
def _sstep(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3 - 2 * t)
def _boot_fit(P, span, thick):
    """slab table along a boot piece (every BOOT['step'] m, +- BOOT['slab']): nose fore-aft zn and thickness coord tn, aft edges z_up /
    z_lo, the boot's half-chord station zc with the section mid-line tc and half-thickness yc there"""
    import numpy as np
    p = P[:, span]; p0, p1 = float(p.min()), float(p.max()); rows = []
    for c in np.linspace(p0, p1, max(2, int(round((p1 - p0) / BOOT['step'])) + 1)):
        sel = np.abs(p - c) < BOOT['slab']
        if sel.sum() < 6: continue
        Q = P[sel]; i = int(np.argmax(Q[:, 2])); zn, tn = float(Q[i, 2]), float(Q[i, thick])
        up = Q[Q[:, thick] >= tn]; lo = Q[Q[:, thick] < tn]
        zup = float(up[:, 2].min()) if len(up) else zn - 0.1; zlo = float(lo[:, 2].min()) if len(lo) else zn - 0.1
        if not len(up) or not len(lo): continue
        zc = zn - 0.25 * ((zn - zup) + (zn - zlo))
        iu = int(np.argmin(np.abs(up[:, 2] - zc) - 1e-3 * up[:, thick])); il = int(np.argmin(np.abs(lo[:, 2] - zc) + 1e-3 * lo[:, thick]))
        tu, tl = float(up[iu, thick]), float(lo[il, thick]); tc, yc = (tu + tl) / 2, (tu - tl) / 2
        rows.append((c, zn, tn, zup, zlo, zc, tc, yc))
    R = np.array(rows)
    ch = np.minimum(R[:, 1] - R[:, 3], R[:, 1] - R[:, 4]); cx = np.maximum(R[:, 1] - R[:, 3], R[:, 1] - R[:, 4]); md = float(np.median(ch))
    good = (ch >= 0.4 * md) & (cx <= 1.8 * md)
    if good.sum() >= 2: R = R[good]
    F = {'p': R[:, 0]}
    for j, k in enumerate(('zn', 'tn', 'zup', 'zlo', 'zc', 'tc', 'yc'), 1): F[k] = R[:, j]
    F['p0'], F['p1'] = p0, p1; return F
def _bi(F, k, p):
    import numpy as np
    return np.interp(p, F['p'], F[k])
def _boot_a(P, F, span, thick, dist):
    """inflation share per vertex: 1 over the front of the boot, smoothstep to 0 towards the local bonded aft edge (chordwise fraction)
    and within BOOT['edge'] of the rim (dist = distance to the nearest rim vertex)"""
    import numpy as np
    p = P[:, span]; zn = _bi(F, 'zn', p); tn = _bi(F, 'tn', p)
    ze = np.where(P[:, thick] >= tn, _bi(F, 'zup', p), _bi(F, 'zlo', p))
    sc = np.clip((zn - P[:, 2]) / np.maximum(zn - ze, 1e-3), 0.0, 2.0)
    return (1.0 - _sstep(BOOT['taper0'], 1.0, sc)) * _sstep(0.0, BOOT['edge'], dist)
def _idx_read(g, path, ai):
    import numpy as np
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]; dt = np.dtype({5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']])
    bp = os.path.join(os.path.dirname(path), g['buffers'][bv.get('buffer', 0)]['uri'])
    with open(bp, 'rb') as f:
        f.seek(bv.get('byteOffset', 0) + a.get('byteOffset', 0)); raw = f.read(dt.itemsize * a['count'])
    return np.frombuffer(raw, dtype=dt).astype(np.int64)
def _boot_edge_dist(Ps, Is, Ls):
    """per primitive: distance of each vertex to the nearest rim vertex of the same piece (rim = edges whose faces meet at more than
    BOOT['sharp'] deg, found on the position-welded boot meshes)"""
    import numpy as np
    P = np.vstack(Ps); L = np.concatenate(Ls); offs = np.cumsum([0] + [len(x) for x in Ps])
    T = np.vstack([I.reshape(-1, 3) + o for I, o in zip(Is, offs[:-1])])
    _, wid = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True); wid = wid.reshape(-1)
    V = np.zeros((int(wid.max()) + 1, 3)); V[wid] = P; TW = wid[T]
    fn = np.cross(V[TW[:, 1]] - V[TW[:, 0]], V[TW[:, 2]] - V[TW[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    e = np.sort(np.stack([TW[:, [0, 1]], TW[:, [1, 2]], TW[:, [2, 0]]], 1).reshape(-1, 2), axis=1); fi = np.repeat(np.arange(len(TW)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, fi = e[o], fi[o]
    k = np.nonzero(np.all(e[1:] == e[:-1], axis=1))[0]
    sh = e[k][np.einsum('ij,ij->i', fn[fi[k]], fn[fi[k + 1]]) < np.cos(np.radians(BOOT['sharp']))]
    sv = np.zeros(len(V), bool); sv[sh.reshape(-1)] = True; vs = sv[wid]
    D = np.full(len(P), 9.0)
    for pc in set(L.tolist()):
        m = np.nonzero(L == pc)[0]; S = P[m[vs[m]]]
        if not len(S): continue
        for c in range(0, len(m), 400):
            D[m[c:c + 400]] = np.sqrt(((P[m[c:c + 400], None, :] - S[None, :, :]) ** 2).sum(-1)).min(1)
    return [D[offs[i]:offs[i + 1]] for i in range(len(Ps))]
def _boot_centre(F, pv, span, thick):
    """scale centre (glTF xyz) at span position pv and the two factors (e_chord, e_thick) at full inflation"""
    zn = float(_bi(F, 'zn', pv)); zc = float(_bi(F, 'zc', pv)); yc = max(0.01, float(_bi(F, 'yc', pv)))
    C = [0.0, 0.0, 0.0]; C[span] = float(pv); C[thick] = float(_bi(F, 'tc', pv)); C[2] = zc
    return C, BOOT['bulge'] / max(0.02, zn - zc), BOOT['bulge'] / yc
def flex_shape(d, s):
    """(w, slope) of the bent wing at span station s (metres outboard of x_root) for tip deflection d"""
    L = FLEX['x_tip'] - FLEX['x_root']; u = max(0.0, s) / L
    return d * u * u * (6.0 - 4.0 * u + u * u) / 3.0, d * 4.0 * u * (3.0 - 3.0 * u + u * u) / 3.0 / L
def flex_trs(side, s, d):
    """bending transform at station s of side +1 (left, x > 0) / -1 (right) as glTF (translation, rotation xyzw); rest = identity"""
    w, sl = flex_shape(d, s); th = side * math.atan(sl)
    x = side * (FLEX['x_root'] + max(0.0, s)); y = FLEX['y_root'] + FLEX['y_slope'] * abs(x)
    c, sn = math.cos(th), math.sin(th)
    t = (x - (c * x - sn * y), y + w - (sn * x + c * y), 0.0)        # P + w y^ - R P  (R about +z through the origin)
    return t, (0.0, 0.0, math.sin(th / 2.0), math.cos(th / 2.0))
def _bin_put(g, path, arr, ctype, atype, minmax=False):
    """append a numpy array to the .bin as a new bufferView + accessor -> accessor index"""
    import numpy as np
    buf = g['buffers'][0]; bp = os.path.join(os.path.dirname(path), buf['uri'])
    data = np.ascontiguousarray(arr).tobytes()
    with open(bp, 'r+b') as f:
        f.seek(0, 2); end = f.tell(); pad = (-end) % 4; f.write(b'\0' * pad); off = end + pad; f.write(data)
    buf['byteLength'] = off + len(data)
    g.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
    n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[atype]
    acc = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': atype}
    if minmax:
        a2 = arr.reshape(arr.shape[0], n); acc['min'] = [float(v) for v in a2.min(0)]; acc['max'] = [float(v) for v in a2.max(0)]
    g['accessors'].append(acc); return len(g['accessors']) - 1
def _pos_read(g, path, ai):
    import numpy as np
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
    bp = os.path.join(os.path.dirname(path), g['buffers'][bv.get('buffer', 0)]['uri'])
    st = bv.get('byteStride', 12)
    with open(bp, 'rb') as f:
        f.seek(bv.get('byteOffset', 0) + a.get('byteOffset', 0)); raw = f.read(st * (a['count'] - 1) + 12)
    if st == 12: return np.frombuffer(raw, dtype='<f4', count=3 * a['count']).reshape(-1, 3).copy()
    return np.array([np.frombuffer(raw, dtype='<f4', count=3, offset=i * st) for i in range(a['count'])])
def _trs_mat(n):
    q = n.get('rotation', [0, 0, 0, 1]); t = n.get('translation', [0, 0, 0]); sc = n.get('scale', [1, 1, 1])
    M = Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4()
    for k in range(3):
        for r in range(3): M[r][k] *= sc[k]
    M.translation = Vector(t); return M
def flex_wire(g, path):
    import numpy as np
    info = {}
    if not any(a.get('name') in ('aileron_l', 'flaps_l') for a in g.get('animations', [])): return info     # interior: no wing
    N = g['nodes']; scene = g['scenes'][g.get('scene', 0)]; roots = scene['nodes']
    L = FLEX['x_tip'] - FLEX['x_root']; NS = FLEX['n_st']; st = [k * L / NS for k in range(NS + 1)]
    # --- joints
    def add_node(d): N.append(d); return len(N) - 1
    jroot = add_node({'name': 'WFX_Root'}); roots.append(jroot); kids = []
    J = {('L', k): None for k in range(1, NS + 1)}
    for side in ('L', 'R'):
        for k in range(1, NS + 1):
            J[(side, k)] = add_node({'name': 'WFX_%s_%02d' % (side, k)}); kids.append(J[(side, k)])
    N[jroot]['children'] = kids
    joints = [jroot] + [J[('L', k)] for k in range(1, NS + 1)] + [J[('R', k)] for k in range(1, NS + 1)]
    jidx = {jroot: 0}; jidx.update({j: i for i, j in enumerate(joints)})
    ibm = _bin_put(g, path, np.tile(np.eye(4, dtype='<f4').reshape(1, 16), (len(joints), 1)), 5126, 'MAT4')
    g.setdefault('skins', []).append({'name': 'WFX_Skin', 'joints': joints, 'skeleton': jroot, 'inverseBindMatrices': ibm})
    skin = len(g['skins']) - 1
    def weights(P):
        x = P[:, 0]; s = np.abs(x) - FLEX['x_root']; side_l = x > 0
        j4 = np.zeros((len(P), 4), dtype='<u1'); w4 = np.zeros((len(P), 4), dtype='<f4')
        u = np.clip(s / (L / NS), 0.0, NS); k0 = np.floor(u).astype(int); k0 = np.minimum(k0, NS - 1); a = (u - k0).astype('<f4')
        def jcol(k, left):
            out = np.where(left, k, NS + k).astype('<u1'); return np.where(k == 0, 0, out).astype('<u1')
        j4[:, 0] = jcol(k0, side_l); j4[:, 1] = jcol(k0 + 1, side_l)
        w4[:, 0] = 1.0 - a; w4[:, 1] = a
        inb = s <= 0.0; j4[inb] = 0; w4[inb] = 0.0; w4[inb, 0] = 1.0
        same = j4[:, 0] == j4[:, 1]; w4[same, 0] = 1.0; w4[same, 1] = 0.0; j4[same, 1] = 0
        return j4, w4
    nsk = 0; nv = 0; cache = {}
    for ni in list(roots):
        n = N[ni]
        if 'mesh' not in n or not FLEX_SKIN.match(n.get('name', '')): continue
        if any(abs(v) > 1e-6 for v in n.get('translation', [])) or n.get('rotation') or n.get('scale'):
            RES['warn'].append('flex: skinned node %s not at identity' % n['name'])
        for p in g['meshes'][n['mesh']]['primitives']:
            pa = p['attributes']['POSITION']
            if pa not in cache:
                P = _pos_read(g, path, pa); j4, w4 = weights(P)
                cache[pa] = (_bin_put(g, path, j4, 5121, 'VEC4'), _bin_put(g, path, w4, 5126, 'VEC4')); nv += len(P)
            p['attributes']['JOINTS_0'], p['attributes']['WEIGHTS_0'] = cache[pa]
        n['skin'] = skin; nsk += 1
    info['skinned_nodes'] = nsk; info['skinned_verts'] = nv; info['joints'] = len(joints)
    # --- long moving parts: skinned to per-station hinge joints
    anim_of = {}
    for a in g.get('animations', []):
        for c in a['channels']: anim_of.setdefault(c['target'].get('node'), set()).add(a['name'])
    h = L / NS; parts = {}
    for ni in list(roots):
        n = N[ni]; nm = n.get('name', '')
        if 'mesh' not in n or not FLEX_SKINPART.match(nm) or ni not in anim_of or n.get('children'): continue
        W0 = _trs_mat(n); side = 'L' if nm.endswith('_L') else 'R'; prims = g['meshes'][n['mesh']]['primitives']
        xs = []
        for p in prims:
            a = g['accessors'][p['attributes']['POSITION']]
            for cx in (a['min'][0], a['max'][0]):
                for cy in (a['min'][1], a['max'][1]):
                    for cz in (a['min'][2], a['max'][2]): xs.append(abs((W0 @ Vector((cx, cy, cz))).x))
        k0 = max(0, int(math.floor((min(xs) - FLEX['x_root']) / h))); k1 = min(NS, int(math.ceil((max(xs) - FLEX['x_root']) / h)))
        ks = list(range(k0, k1 + 1)); H = []
        for k in ks:
            hj = add_node({'name': 'WFX_%s_%02d' % (nm, k)})
            for key in ('translation', 'rotation', 'scale'):
                if key in n: N[hj][key] = list(n[key])
            pj = jroot if k == 0 else J[(side, k)]; N[pj].setdefault('children', []).append(hj); H.append(hj)
        for a in g.get('animations', []):                                 # the part's own clip -> every hinge joint
            for c in [c for c in a['channels'] if c['target'].get('node') == ni]:
                smp = a['samplers'][c['sampler']]
                for hj in H:
                    a['samplers'].append(dict(smp)); a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': hj, 'path': c['target']['path']}})
            keep = [c for c in a['channels'] if c['target'].get('node') != ni]
            if len(keep) != len(a['channels']): a['channels'] = keep
        ibm2 = _bin_put(g, path, np.tile(np.eye(4, dtype='<f4').reshape(1, 16), (len(H), 1)), 5126, 'MAT4')
        g['skins'].append({'name': 'WFX_Skin_' + nm, 'joints': H, 'skeleton': jroot, 'inverseBindMatrices': ibm2})
        Wn = np.array(W0, dtype=np.float64); cache2 = {}
        for p in prims:
            pa = p['attributes']['POSITION']
            if pa not in cache2:
                P = _pos_read(g, path, pa); X = np.abs(P @ Wn[:3, :3].T + Wn[:3, 3])[:, 0]
                u = np.clip((X - FLEX['x_root']) / h, ks[0], ks[-1]); i0 = np.minimum(np.floor(u).astype(int), ks[-1] - 1 if len(ks) > 1 else ks[0]) - ks[0]
                a_ = (u - ks[0] - i0).astype('<f4'); j4 = np.zeros((len(P), 4), dtype='<u1'); w4 = np.zeros((len(P), 4), dtype='<f4')
                if len(ks) == 1: w4[:, 0] = 1.0
                else: j4[:, 0] = i0; j4[:, 1] = i0 + 1; w4[:, 0] = 1.0 - a_; w4[:, 1] = a_
                cache2[pa] = (_bin_put(g, path, j4, 5121, 'VEC4'), _bin_put(g, path, w4, 5126, 'VEC4'))
            p['attributes']['JOINTS_0'], p['attributes']['WEIGHTS_0'] = cache2[pa]
        for key in ('translation', 'rotation', 'scale'): n.pop(key, None)
        n['skin'] = len(g['skins']) - 1; parts[nm] = len(H)
    info['skinned_parts'] = parts
    # --- followers
    fol = {}
    for ni in list(roots):
        n = N[ni]; nm = n.get('name', '')
        if 'mesh' not in n or not FLEX_FOLLOW.match(nm) or ni not in anim_of or 'skin' in n: continue
        Mw = _trs_mat(n); lo = [1e9] * 3; hi = [-1e9] * 3
        for p in g['meshes'][n['mesh']]['primitives']:
            a = g['accessors'][p['attributes']['POSITION']]
            for k in range(3): lo[k] = min(lo[k], a['min'][k]); hi[k] = max(hi[k], a['max'][k])
        xs = [(Mw @ Vector((cx, cy, cz))).x for cx in (lo[0], hi[0]) for cy in (lo[1], hi[1]) for cz in (lo[2], hi[2])]
        cx = 0.5 * (min(xs) + max(xs))
        if abs(cx) <= FLEX['x_root']: continue
        fi = add_node({'name': 'WFX_F_' + nm, 'children': [ni]}); roots[roots.index(ni)] = fi
        fol[fi] = (1 if cx > 0 else -1, abs(cx) - FLEX['x_root'])
    info['followers'] = sorted(N[f]['name'][6:] for f in fol)
    # --- v1.11 boots: wing boots on the flex joints + inflation joints, tail boots on WFX_Root + inflation joints
    T = np.array([f / 24.0 for f in range(101)], dtype='<f4'); tin = _bin_put(g, path, T, 5126, 'SCALAR', True)
    bnodes = [ni for ni in list(roots) if 'mesh' in N[ni] and re.match(r'^(wboot|tboot)_\d\d$', N[ni].get('name', ''))]
    if bnodes:
        bj = list(joints); bjidx = {j: i for i, j in enumerate(bj)}; inf = {}           # (piece, k) -> node
        def inf_joint(piece, k, parent):
            key = (piece, k)
            if key not in inf:
                ni = add_node({'name': 'WFX_BOOT_%s_%02d' % (piece, k)}); N[parent].setdefault('children', []).append(ni)
                inf[key] = ni; bjidx[ni] = len(bj); bj.append(ni)
            return inf[key]
        prim_data = []; PIECE = {}                                                       # piece -> {'grp', 'span', 'thick', 'pts': [...]}
        for ni in bnodes:
            if any(abs(v) > 1e-6 for v in N[ni].get('translation', [])) or N[ni].get('rotation') or N[ni].get('scale'):
                RES['warn'].append('boots: node %s not at identity' % N[ni]['name'])
            wing = N[ni]['name'].startswith('wboot')
            for p in g['meshes'][N[ni]['mesh']]['primitives']:
                P = _pos_read(g, path, p['attributes']['POSITION'])
                if wing:
                    ax = np.abs(P[:, 0]); kk = np.full(len(P), len(BOOT_WING) - 1)
                    for j, (a0, a1, gg) in reversed(list(enumerate(BOOT_WING))): kk[(ax >= a0) & (ax < a1)] = j
                    lab = np.array(['W%s%d' % ('L' if P[i, 0] > 0 else 'R', kk[i] + 1) for i in range(len(P))], dtype=object)
                else:
                    fin = (np.abs(P[:, 0]) < 0.12) & (P[:, 1] < 4.47)
                    lab = np.where(fin, np.where(P[:, 1] < 3.6, 'FL', 'FU'),
                                   np.char.add(np.where(P[:, 0] > 0, 'HL', 'HR'), np.where(np.abs(P[:, 0]) < 1.65, 'I', 'O'))).astype(object)
                prim_data.append((p, P, lab, wing, _idx_read(g, path, p['indices'])))
                for pc in set(lab):
                    PIECE.setdefault(pc, {'pts': []})['pts'].append(P[lab == pc])
        EDGE = _boot_edge_dist([d_[1] for d_ in prim_data], [d_[4] for d_ in prim_data], [d_[2] for d_ in prim_data])      # v1.11b
        GRP = {'FL': 3, 'FU': 2, 'HLI': 2, 'HLO': 3, 'HRI': 3, 'HRO': 2}
        for pc, d in PIECE.items():
            Pp = np.vstack(d['pts'])
            if pc.startswith('W'): d['grp'] = BOOT_WING[int(pc[2]) - 1][2]; d['span'], d['thick'] = 0, 1
            elif pc.startswith('F'): d['grp'] = GRP[pc]; d['span'], d['thick'] = 1, 0
            else: d['grp'] = GRP[pc]; d['span'], d['thick'] = 0, 1
            d['fit'] = _boot_fit(Pp, d['span'], d['thick']); d['n'] = len(Pp)
            d['nt'] = 0 if pc.startswith('W') else max(2, int(np.ceil((d['fit']['p1'] - d['fit']['p0']) / BOOT['tail_dx'])) + 1)
        h_st = L / NS; nb = 0; jw = []
        for (p, P, lab, wing, _I), dist in zip(prim_data, EDGE):
            j4 = np.zeros((len(P), 4), dtype='<u1'); w4 = np.zeros((len(P), 4), dtype='<f4')
            for pc in set(lab):
                m = lab == pc; Q = P[m]; d = PIECE[pc]; F = d['fit']; a = _boot_a(Q, F, d['span'], d['thick'], dist[m]).astype('<f4')
                jj = np.zeros((len(Q), 4), dtype=int); ww = np.zeros((len(Q), 4), dtype='<f4')
                if pc.startswith('W'):
                    side = pc[1]; s_ = np.abs(Q[:, 0]) - FLEX['x_root']
                    u = np.clip(s_ / h_st, 0.0, NS); k0 = np.minimum(np.floor(u).astype(int), NS - 1); uu = (u - k0).astype('<f4')
                    for i in range(len(Q)):
                        k = int(k0[i]); fa = 0 if k == 0 else (k if side == 'L' else NS + k); fb = (k + 1) if side == 'L' else NS + k + 1
                        ia = inf_joint(pc, k, jroot if k == 0 else J[(side, k)]); ib = inf_joint(pc, k + 1, J[(side, k + 1)])
                        jj[i] = (fa, fb, bjidx[ia], bjidx[ib]); ww[i] = ((1 - uu[i]) * (1 - a[i]), uu[i] * (1 - a[i]), (1 - uu[i]) * a[i], uu[i] * a[i])
                else:                                                                    # v1.11b: a joint every <= tail_dx
                    nt = d['nt']; hs = max(1e-6, (F['p1'] - F['p0']) / (nt - 1)); tj = [bjidx[inf_joint(pc, kk, jroot)] for kk in range(nt)]
                    u = np.clip((Q[:, d['span']] - F['p0']) / hs, 0.0, nt - 1); k0 = np.minimum(np.floor(u).astype(int), nt - 2); uu = (u - k0).astype('<f4')
                    jj[:, 1] = np.array(tj)[k0]; jj[:, 2] = np.array(tj)[k0 + 1]; ww[:, 0] = 1 - a; ww[:, 1] = (1 - uu) * a; ww[:, 2] = uu * a
                j4[m] = jj.astype('<u1'); w4[m] = ww
            jw.append((p, j4, w4)); nb += len(P)
        if len(bj) > 255: raise RuntimeError('boots: more than 255 joints')
        for p, j4, w4 in jw:
            p['attributes']['JOINTS_0'] = _bin_put(g, path, j4, 5121, 'VEC4'); p['attributes']['WEIGHTS_0'] = _bin_put(g, path, w4, 5126, 'VEC4')
        ibm3 = _bin_put(g, path, np.tile(np.eye(4, dtype='<f4').reshape(1, 16), (len(bj), 1)), 5126, 'MAT4')
        g['skins'].append({'name': 'WFX_Skin_Boots', 'joints': bj, 'skeleton': jroot, 'inverseBindMatrices': ibm3}); sb = len(g['skins']) - 1
        for ni in bnodes: N[ni]['skin'] = sb
        # clips boot_1 .. boot_5: 0 deflated -> 100 inflated (scale 1 -> 1 + e about the LE centre)
        for grp in range(1, 6):
            an = {'name': 'boot_%d' % grp, 'channels': [], 'samplers': []}
            for (pc, k), ni in sorted(inf.items()):
                d = PIECE[pc]
                if d['grp'] != grp: continue
                F = d['fit']
                if pc.startswith('W'): pv = (1 if pc[1] == 'L' else -1) * (FLEX['x_root'] + k * h_st)
                else: pv = F['p0'] + k * (F['p1'] - F['p0']) / (d['nt'] - 1)
                C, e_c, e_t = _boot_centre(F, pv, d['span'], d['thick'])
                sc = np.ones((101, 3), dtype='<f4'); tr = np.zeros((101, 3), dtype='<f4')
                for f in range(101):
                    s3 = [1.0, 1.0, 1.0]; s3[d['thick']] = 1.0 + e_t * f / 100.0; s3[2] = 1.0 + e_c * f / 100.0
                    sc[f] = s3; tr[f] = [(1 - s3[i]) * C[i] for i in range(3)]
                for path_, arr, ty in (('translation', tr, 'VEC3'), ('scale', sc, 'VEC3')):
                    an['samplers'].append({'input': tin, 'output': _bin_put(g, path, arr, 5126, ty), 'interpolation': 'LINEAR'})
                    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': ni, 'path': path_}})
            g['animations'].append(an); info['boot_%d' % grp] = len(an['channels']) // 2
        info['boot_pieces'] = {pc: [d['grp'], d['n'], d['nt'], round(float(np.median(d['fit']['yc'])), 3)] for pc, d in sorted(PIECE.items())}
        info['boot_joints'] = len(inf); info['boot_verts'] = nb
    # --- clips
    D = [(f - 50) / 50.0 * FLEX['d_max'] for f in range(101)]
    for side, sg, clip in (('L', 1, 'wing_flex_l'), ('R', -1, 'wing_flex_r')):
        targets = [(J[(side, k)], st[k]) for k in range(1, NS + 1)] + [(fi, s) for fi, (sd, s) in fol.items() if sd == sg]
        an = {'name': clip, 'channels': [], 'samplers': []}
        for ni, s in targets:
            tr = np.zeros((101, 3), dtype='<f4'); rq = np.zeros((101, 4), dtype='<f4')
            for f, d in enumerate(D):
                t, q = flex_trs(sg, s, d); tr[f] = t; rq[f] = q
            for path_, arr, ty in (('translation', tr, 'VEC3'), ('rotation', rq, 'VEC4')):
                an['samplers'].append({'input': tin, 'output': _bin_put(g, path, arr, 5126, ty), 'interpolation': 'LINEAR'})
                an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': ni, 'path': path_}})
        g.setdefault('animations', []).append(an); info[clip] = len(targets)
    tip = flex_shape(FLEX['d_max'], L)[0]; info['tip_at_100'] = round(tip, 3)
    return info
def post(path):
    """check / clean the written glTF: extensions, names, per-primitive vertex counts, animation list"""
    g = json.load(open(path, encoding="utf-8")); info = {}
    used = g.get('extensionsUsed', []); info['ext_used_in'] = list(used)
    for m in g.get('materials', []):
        ex = m.get('extensions', {})
        for k in list(ex):
            if k.startswith('KHR_materials_'): ex.pop(k)
        if not ex: m.pop('extensions', None)
        if m.get('name') in GAUGE_MAT.values():                       # v0.5: VCockpit screen material (see GAUGE_MAT)
            e = GAUGE_EMIS.get(m['name'], 1.0); m['emissiveFactor'] = [e, e, e]
            m['pbrMetallicRoughness'] = dict(GAUGE_GLTF_A if m['name'] in GAUGE_BASE_A else GAUGE_GLTF)
            m.pop('emissiveTexture', None); m.pop('alphaMode', None)
            if m['name'] in SCREEN_AB:                                    # v0.34: daylight A/B (see SCREEN_AB)
                e, bc, mt, ext = SCREEN_AB[m['name']]; m['emissiveFactor'] = [e, e, e]
                m['pbrMetallicRoughness'] = {'baseColorFactor': list(bc), 'metallicFactor': mt, 'roughnessFactor': 1.0}
                if not ext: continue
            if m['name'] in GAUGE_DAY:                                    # v0.33c: the sim's day multiplier (see GAUGE_DAY)
                m.setdefault('extensions', {})['ASOBO_material_emissive'] = {'emissiveDayMultiplier': GAUGE_DAY[m['name']], 'emissiveNightMultiplier': 1.0}
                if 'ASOBO_material_emissive' not in used: used.append('ASOBO_material_emissive')
    for m in g.get('materials', []):                                  # v0.34: dead-front legends (see LEG_DIM)
        base = m.get('name', '').replace('MX_', '', 1)
        if base.endswith('_SS'): base = base[:-3]
        if base in DEADFRONT_METAL and 'pbrMetallicRoughness' in m:                # v0.34b: dead-front metal (see DEADFRONT_METAL)
            m['pbrMetallicRoughness']['metallicFactor'] = 1.0; m['pbrMetallicRoughness']['roughnessFactor'] = DEADFRONT_ROUGH.get(base, 0.7)
        if base in LEG_DIM and 'pbrMetallicRoughness' in m and 'baseColorFactor' in m['pbrMetallicRoughness']:
            bc = m['pbrMetallicRoughness']['baseColorFactor']; f = LEG_DIM[base]
            m['pbrMetallicRoughness']['baseColorFactor'] = [bc[0] * f, bc[1] * f, bc[2] * f, bc[3]]
    info['gauge_mats'] = [m for m in g.get('materials', []) if m.get('name') in GAUGE_MAT.values()]
    need = []; nlit = nclick = 0
    for m in g.get('materials', []):
        nm = m.get('name', '')
        if nm.startswith('MX_M_OH_Click'):                             # v0.6: invisible mouse-collision box
            m['pbrMetallicRoughness'] = {'baseColorFactor': [1.0, 0.0, 1.0, 1.0], 'metallicFactor': 0.0}
            m.pop('alphaMode', None); m.pop('emissiveFactor', None)
            ex = m.setdefault('extensions', {}); ex['ASOBO_material_invisible'] = {}; ex['ASOBO_tags'] = {'tags': ['Collision']}
            need += ['ASOBO_material_invisible', 'ASOBO_tags']; nclick += 1
        elif nm in REG_MAT:                                           # v0.59: sim-painted registration decal (see REG_MAT)
            m['pbrMetallicRoughness'] = {'baseColorFactor': [1.0, 1.0, 1.0, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.1}
            m['alphaMode'] = 'BLEND'; m.pop('emissiveFactor', None)
            m['extensions'] = {'ASOBO_material_geometry_decal': dict(REG_DECAL), 'ASOBO_material_draw_order': {'drawOrderOffset': 1}}
            need += ['ASOBO_material_geometry_decal', 'ASOBO_material_draw_order']; info['reg_decal'] = info.get('reg_decal', 0) + 1
        elif nm.startswith(ENV_OCC_MAT):                              # v0.18: environment occluder (see ENV_OCC_MAT)
            m['pbrMetallicRoughness'] = {'baseColorFactor': [0.0, 0.8, 0.0, 1.0], 'metallicFactor': 0.0}
            m.pop('alphaMode', None); m.pop('emissiveFactor', None)
            m['extensions'] = {'ASOBO_material_environment_occluder': {}}
            need += ['ASOBO_material_environment_occluder']; info['env_occluder'] = info.get('env_occluder', 0) + 1
        elif re.sub(r'_SS$', '', nm) in SCREEN_GLASS_OFF:               # v0.26: screen cover glass not drawn (see SCREEN_GLASS_OFF)
            m['pbrMetallicRoughness'] = {'baseColorFactor': [1.0, 1.0, 1.0, 1.0], 'metallicFactor': 0.0}
            m.pop('alphaMode', None); m.pop('emissiveFactor', None)
            m['extensions'] = {'ASOBO_material_invisible': {}}; need += ['ASOBO_material_invisible']
            info['screen_glass_off'] = info.get('screen_glass_off', 0) + 1
        elif re.sub(r'_SS$', '', nm) in GLASS_MSFS:                     # v0.23a: MSFS Glass material (see GLASS_MSFS)
            pbr, ext = GLASS_MSFS[re.sub(r'_SS$', '', nm)]
            m['pbrMetallicRoughness'] = dict(pbr); m['alphaMode'] = 'BLEND'; m.pop('emissiveFactor', None)
            m['extensions'] = json.loads(json.dumps(ext)); need += list(ext.keys()); info['msfs_glass'] = info.get('msfs_glass', 0) + 1
        elif nm.startswith('MI_'):                                    # v0.43: integral-lit lettering (see ILT)
            c = ILT_COL[ILT.get(ilt_base(nm), ('', 'W'))[1]]
            m['emissiveFactor'] = [round(v*ILT_EMIS, 4) for v in c]
            m.setdefault('extensions', {})['ASOBO_material_emissive'] = {'emissiveDayMultiplier': ILT_DAY, 'emissiveNightMultiplier': 1.0}
            need += ['ASOBO_material_emissive']; info['ilt_mats'] = info.get('ilt_mats', 0) + 1
        elif nm.startswith('MX_M_OH_Lit'):                             # v0.6: lit legend / lamp
            c = LIT.get(nm[len('MX_M_OH_Lit'):][:1], LIT['W'])
            kg = LIT_GLOW if nm[len('MX_M_OH_Lit')+1:].startswith('g') else 1.0           # v0.31: lens glow
            bc = [v*(0.3 if kg < 1.0 else 1.0) for v in c]                                   # glow: dark red lens base, lettering stands out
            m['pbrMetallicRoughness'] = {'baseColorFactor': [bc[0], bc[1], bc[2], 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.3}
            m['emissiveFactor'] = [round(v*LIT_EMIS*kg, 4) for v in c]; m.pop('alphaMode', None); nlit += 1
            m.setdefault('extensions', {})['ASOBO_material_emissive'] = {'emissiveDayMultiplier': round(LIT_DAY, 3), 'emissiveNightMultiplier': 1.0}
            need += ['ASOBO_material_emissive']                             # v0.33c: the sim's day multiplier (see LIT_DAY)
    info['lit_mats'] = nlit; info['click_mats'] = nclick
    info['fleece_mats'] = fleece_wire(g)                                 # v0.35: crew-seat sheepskin (see FLEECE_URI)
    info['tex_mats'] = tex_wire(g)                                       # v0.36: RWP legend atlases (see tex_wire)
    info['rain'] = rain_wire(g, path, need)                              # v0.39: rain on the glass + wiper material animation
    g['extensionsUsed'] = [e for e in used if not e.startswith('KHR_materials_')]
    for e in need:
        if e not in g['extensionsUsed']: g['extensionsUsed'].append(e)
    if not g['extensionsUsed']: g.pop('extensionsUsed')
    nn = [n.get('name', '') for n in g.get('nodes', [])]
    info['oh_nodes'] = {'lit': sum(1 for n in nn if n.startswith('OH_') and n.endswith('_Lit')),
                        'click': sum(1 for n in nn if n.startswith('OH_') and n.endswith('Click')),
                        'screen': sum(1 for n in nn if n.startswith('OH_') and n.endswith('_Screen')),
                        'anim': sorted(a['name'] for a in g.get('animations', []) if a['name'].startswith('oh_'))}
    g['asset']['generator'] = g['asset'].get('generator', '')+' / DO328JET msfs_export.py'
    taken = set(n.get('name', '') for n in g.get('nodes', []))
    for coll in ('nodes', 'meshes'):                                  # 'WING_Aileron_L.001' -> 'WING_Aileron_L' (the export copy's suffix)
        names = set(x.get('name', '') for x in g.get(coll, []))
        for x in g.get(coll, []):
            nm = x.get('name', ''); base = re.sub(r'\.\d{3}$', '', nm)
            if base != nm and base not in names: names.discard(nm); names.add(base); x['name'] = base
    info['flex'] = flex_wire(g, path)                                    # v1.10: wing flex (see FLEX)
    vmax = 0; nbig = 0
    for me in g.get('meshes', []):
        for p in me['primitives']:
            c = g['accessors'][p['attributes']['POSITION']]['count']; vmax = max(vmax, c); nbig += c > 65535
    info['prim_max_verts'] = vmax; info['prims_over_65535'] = nbig
    info['animations'] = sorted(a['name'] for a in g.get('animations', []))
    info['nodes'] = len(g.get('nodes', [])); info['materials'] = len(g.get('materials', []))
    names = [n.get('name', '') for n in g.get('nodes', [])]; info['dup_names'] = len(names)-len(set(names))
    json.dump(g, open(path, 'w', encoding="utf-8"), indent=1)
    return info

scE = build_scene("MSFS_EXT", EXT); scI = build_scene("MSFS_INT", INT)
log('t_build_s', round(time.time()-T0, 1))
if DO_EXPORT:
    os.makedirs(OUT_DIR, exist_ok=True)
    for sc, fn in ((scE, "DO328JET_Exterior.gltf"), (scI, "DO328JET_Interior.gltf")):
        p = os.path.join(OUT_DIR, fn); export(sc, p); RES['checks'][fn] = post(p)
for me in EVM.values(): bpy.data.meshes.remove(me)
def drop_scene(sc):
    """remove an export scene with its objects, meshes, actions (keeps the working .blend clean)"""
    for o in list(sc.objects):
        me = o.data if o.type == 'MESH' else None; ad = o.animation_data
        acts = [st.action for tr in ad.nla_tracks for st in tr.strips if st.action] if ad else []
        bpy.data.objects.remove(o)
        if me and me.users == 0: bpy.data.meshes.remove(me)
        for a in acts:
            if a.users == 0: bpy.data.actions.remove(a)
    bpy.data.scenes.remove(sc)
if not globals().get('KEEP_SCENES', False):
    drop_scene(scE); drop_scene(scI)
    for m in [m for m in bpy.data.materials if (m.name.startswith("MX_") or m.name in GAUGE_MAT.values()) and m.users == 0]: bpy.data.materials.remove(m)
log('t_total_s', round(time.time()-T0, 1))
result = RES
