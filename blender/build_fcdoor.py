# DO328JET - FLIGHT COMPARTMENT DOOR (v0.44, 2026-10-10).  Pipeline step 22 (after build_cabin2 / build_faseat / build_cabin4).  Run
# from a bpy.app.timers callback (_genrun.make).  Sources: TMJ Doors (ATA 52, 328-300) 8.1 + Fig. 13; FCOM Doors p.2 (operation); film
# FCDClo (door closing, seen from the cabin); the author's photo 'cockpit_doorway.jpg' (door open: leading edge + lock plate at the RH jamb).
#   TMJ 8.1: sliding door in the RH forward partition between STA 4850 / FR11 and STA 5080 / FR12, fibre composite with honeycomb core.
#   Two roller tracks at the RH side guide the LOWER SECTION; when the door opens it slides into the RH forward partition and the
#   TRIANGULAR UPPER SECTION slides into the lower section "to allow for the curvature of the fuselage": hinged to the lower section at
#   its top LH corner, guided at its RH corner by a roller in a sloping side track.  Two spring-damped door stops in the partition, a door
#   locking device holds it open (released by a knob); a lockable latch mechanism with a shoot bolt holds it closed (key from the cabin,
#   FCOM: 'the lock engages automatically when closing the door'); a decompression flap in the lower half.
# Parts (collection INT_FCDoor under INT_Cabin):
#   CAB_FCD_Door        lower section (node, clip fcd_door: slides to the RH by D['travel']), lock plate on the cabin face, latch
#                       escutcheon on the cockpit face, flap hole
#   CAB_FCD_Upper       triangular upper section (child, clip fcd_door: rotates about its hinge so that its roller stays on the side
#                       track - solved per frame)
#   CAB_FCD_Flap        decompression flap (child, clip fcd_flap RX: blows open aft into the cabin)
#   CAB_FCD_KeyCyl      key cylinder in the lock plate (child, clip fcd_key RZ)      CKPT_FCD_Knob  latch knob, cockpit side (fcd_knob RZ)
#   CAB_FCD_KeyClick / CKPT_FCD_KnobClick / CAB_FCD_FlapClick   click spots (children)
#   CAB_FCD_Head        doorway head (partition plane + cabin-side lip), CAB_FCD_JambL  LH jamb / strike post, CAB_FCD_Sill threshold
#   CAB_FCD_PocketSkin  cabin-side skin of the door pocket (RH partition); CAB_PartitionFwdTrim moved aft onto it (+trim_dy) with a
#                       notch for the lock plate (live boolean FCD_Notch, cutter CUT_FCD_Notch) - the RH panel notch seen in the film
# Sizes ESTIMATED from Fig. 13 (perspective, no dimensions), the film and the photo; the doorway (BL -0.31..+0.26) is the cabin pass's.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
TAG = "fcdoor"; made = []; checks = {}; warn = []
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
T0 = time.time(); scn = bpy.context.scene; vl = bpy.context.view_layer
scn.frame_set(0)
C_CAB = bpy.data.collections['INT_Cabin']
C_FD = bpy.data.collections.get("INT_FCDoor") or bpy.data.collections.new("INT_FCDoor")
if C_CAB.children.get(C_FD.name) is None: C_CAB.children.link(C_FD)
C_CUT = bpy.data.collections['CUT_CabinPart']
TRIM = bpy.data.objects['CAB_PartitionFwdTrim']
for m in [m for m in TRIM.modifiers if m.name == 'FCD_Notch']: TRIM.modifiers.remove(m)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
for a in [a for a in bpy.data.actions if a.name.startswith("fcd_")]: bpy.data.actions.remove(a)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()

FW = 1.760                                   # top of the cabin carpet (cabin_geom FLOOR_WL)
Y_PA, Y_PF = 4.9865, 4.9565                  # forward partition aft (cabin) / forward faces
D = dict(y0=4.9905, t=0.030,                 # door slab STA 4.9905..5.0205 (just aft of the partition, inside the RH pocket)
         lead=0.257, W=0.610, travel=0.520,  # closed leading edge BL +0.257 (LH jamb post at 0.258), width, travel -> open edge BL -0.263
         zb=1.770,                           # door bottom (threshold top 1.763)
         z_lt=3.538, z_tt=3.118,             # lower section: top of the leading edge / of the trailing edge (sloping top edge)
         jr=-0.310, jl=0.260,                # doorway jambs (cabin pass: BL -0.31..+0.26)
         hinge=(0.018, 3.530),               # upper-section hinge (s from the leading edge, z) at the lower section's top LH corner
         up_t=0.022, R=(0.610, 3.520),       # upper section thickness; its roller corner (s, z) closed
         phi_open=-41.0,                     # upper-section rotation at full open (deg, about +Y = its RH corner going down)
         lock_z=FW+1.080, lock_s=0.004,      # latch / lock plate height (film + Fig. 13 ~0.38 of the height from the top), LH edge inset
         flap=(0.060, 0.460, 0.085, 0.615), flap_r=0.025,   # decompression flap s0, s1, z0, z1 above the door bottom (Fig. 13)
         skin=(5.0225, 5.0238), trim_dy=0.037,              # pocket skin STA; partition trim moved aft onto it
         notch=(0.050, 0.125, 0.018))                       # lock-plate notch in the RH jamb: depth, height, corner radius
def z_head(bl): return 3.555+(bl-0.26)*(0.005/0.57)        # doorway head: straight, 3.555 at the LH jamb -> 3.550 at the RH jamb
L = D['lead']; y0 = D['y0']; t = D['t']; yc = y0+t/2
def X(s): return L-s                                        # door coordinate s (to aircraft right) -> BL at the closed position

M_DOOR = bpy.data.materials.get("M_LavWhite") or mat("M_LavWhite", (0.88, 0.87, 0.84, 1), 0.0, 0.4)
M_GREY = bpy.data.materials.get("M_LavGrey") or mat("M_LavGrey", (0.70, 0.70, 0.70, 1), 0.2, 0.4)
M_BLK = bpy.data.materials.get("M_BlackPlastic") or mat("M_BlackPlastic", (0.03, 0.03, 0.035, 1), 0.0, 0.4)
M_PLATE = mat("M_FCD_Plate", (0.74, 0.74, 0.75, 1), 1.0, 0.32)          # satin aluminium lock plate (film close-up)
M_CHR = bpy.data.materials.get("M_OH_Chrome") or mat("M_OH_Chrome", (0.80, 0.80, 0.82, 1), 1.0, 0.2)
M_SILL = mat("M_FCD_Sill", (0.58, 0.58, 0.60, 1), 0.8, 0.45)
M_KNOB = bpy.data.materials.get("M_OH_Knob") or mat("M_OH_Knob", (0.05, 0.05, 0.055, 1), 0.0, 0.5)
M_CLICK = bpy.data.materials.get("M_OH_Click") or mat("M_OH_Click", (1.0, 0.0, 1.0, 0.2))
def node(o, **props):
    o["msfs_node"] = 1
    for k, v in props.items(): o[k] = v
    return o
def fm_y(y_0):
    return lambda a, b, c: Vector((a, y_0+c, b))           # (x, z, depth along +y) -> world
def rect(x0, x1, z0, z1): return [(min(x0, x1), z0), (max(x0, x1), z0), (max(x0, x1), z1), (min(x0, x1), z1)]
def liner_hit(org, d, obs=('CAB_Liner',)):
    best = None
    for nm in obs:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        oe = o.evaluated_get(dg); Mi = o.matrix_world.inverted()
        ok, loc, n, i = oe.ray_cast(Mi @ Vector(org), (Mi.to_3x3() @ Vector(d)).normalized())
        if ok:
            w = o.matrix_world @ loc
            if best is None or (w-Vector(org)).length < (best-Vector(org)).length: best = w
    return best
def ceil_at(bl, y=5.006):
    h = liner_hit((bl, y, 2.6), (0, 0, 1)); return h.z if h else None
def ceiling(bl):                                           # what the door has to pass under: doorway head, or the lining in the pocket
    return z_head(bl) if bl > D['jr'] else ceil_at(bl)

# ================================================================== 1. lower section (+ lock plate, latch escutcheon) with the flap hole
mb = MB()
P_low = [(X(0.0), D['zb']), (X(D['W']), D['zb']), (X(D['W']), D['z_tt']), (X(0.0), D['z_lt'])]
mb.add(pillow(P_low, t, 0.004, fm_y(y0)), M_DOOR)
lz = D['lock_z']; s0 = D['lock_s']
oct_ = [(0.0, -0.055), (0.063, -0.055), (0.085, -0.033), (0.085, 0.033), (0.063, 0.055), (0.0, 0.055)]   # flat LH side on the edge
P_pl = [(X(s0+a), lz+b) for (a, b) in oct_]
mb.add(pillow(P_pl, 0.006, 0.002, fm_y(y0+t)), M_PLATE)                     # lock plate, cabin face (film FCDClo 87-97)
mb.add(pillow(rect(X(s0), X(s0+0.040), lz-0.050, lz+0.050), 0.003, 0.001, lambda a, b, c: Vector((a, y0-c, b))), M_PLATE)   # cockpit escutcheon
door = mb.build("CAB_FCD_Door", [C_FD], sharp=35, origin=Matrix.Translation((L, yc, D['zb'])))
f0, f1, g0, g1 = D['flap']
P_hole = fillet(ccw(rect(X(f0), X(f1), D['zb']+g0, D['zb']+g1)), D['flap_r'], 4)
apply_bools(door, [cutter("CUT_FCD_FlapHole", prism_y(P_hole, y0-0.02, y0+t+0.02))])
node(door, anim="fcd_door")
door["detail"] = ("Flight compartment door, lower section (TMJ Doors 8.1 / Fig. 13: sliding, fibre composite with honeycomb core, slides "
                  "into the RH forward partition).  Leading edge BL %.3f closed, %.3f open; sloping top edge %.3f -> %.3f so that it fits "
                  "under the lining in the pocket; lock plate (cabin) / latch escutcheon (cockpit) at WL %.3f - ESTIMATED"
                  % (L, L-D['travel'], D['z_lt'], D['z_tt'], lz))

# ================================================================== 2. upper section (triangle) - hinged top LH, roller at its RH corner
Hs, Hz = D['hinge']; Rs, Rz = D['R']
P_up = [(0.006, 3.522), (0.006, 3.534), (0.030, z_head(X(0.030))-0.006), (X(0)-D['jr'], z_head(D['jr'])-0.006), (Rs, Rz),
        (Rs, D['z_tt']-0.005), (0.030, 3.512)]         # small corners round the hinge: nothing swings out past the leading edge
P_up = [(X(s), z) for (s, z) in P_up]
mu = MB().add(pillow(P_up, D['up_t'], 0.003, fm_y(yc-D['up_t']/2)), M_DOOR)
upper = mu.build("CAB_FCD_Upper", [C_FD], sharp=35, origin=Matrix.Translation((X(Hs), yc, Hz)))
parent_keep(upper, door); node(upper, anim="fcd_door")
upper["detail"] = ("Triangular upper section (TMJ 8.1): hinged to the lower section at its top LH corner, its RH corner rides a roller in a "
                   "sloping side track, so it folds down into the lower section as the door opens - rotation solved per frame")

# ---- kinematics: lower section travels T = travel * f / 100 to the RH; the roller corner stays on the straight side track
Lr = math.hypot(Rs-Hs, Rz-Hz); a0 = math.atan2(Rz-Hz, Rs-Hs)
def roller(T, ph): return (Hs+T+Lr*math.cos(a0+ph), Hz+Lr*math.sin(a0+ph))      # (s fixed to the closed door, z)
PO = math.radians(D['phi_open']); A_ = (Rs, Rz); B_ = roller(D['travel'], PO)
def side(p): return (B_[0]-A_[0])*(p[1]-A_[1])-(B_[1]-A_[1])*(p[0]-A_[0])
def solve(T):
    lo, hi = PO-math.radians(8), math.radians(4); flo = side(roller(T, lo))
    for _ in range(60):
        mid = 0.5*(lo+hi); fmid = side(roller(T, mid))
        if (fmid > 0) == (flo > 0): lo, flo = mid, fmid
        else: hi = mid
    return 0.5*(lo+hi)
PHI = [solve(D['travel']*f/100.0) for f in range(101)]
PHI[0] = 0.0; PHI[100] = PO
checks['track'] = {'from_bl_z': [round(X(A_[0]), 3), round(A_[1], 3)], 'to_bl_z': [round(X(B_[0]), 3), round(B_[1], 3)],
                   'slope_deg': round(math.degrees(math.atan2(A_[1]-B_[1], B_[0]-A_[0])), 1),
                   'phi_deg': [round(math.degrees(PHI[f]), 1) for f in (0, 10, 25, 50, 75, 90, 100)]}
mono = all(PHI[k+1] <= PHI[k]+1e-6 for k in range(100))
if not mono: warn.append("upper-section rotation not monotonic")
# ---- keyframes (clip fcd_door): door location.x linear, upper rotation about Y per frame
_pref = bpy.context.preferences.edit; _ip = _pref.keyframe_new_interpolation_type; _pref.keyframe_new_interpolation_type = 'LINEAR'
door.animation_data_create(); act = bpy.data.actions.new("fcd_door_CAB_FCD_Door"); door.animation_data.action = act
for f in (0, 100):
    door.location.x = L-D['travel']*f/100.0; door.keyframe_insert('location', index=0, frame=f)
upper.animation_data_create(); act2 = bpy.data.actions.new("fcd_door_CAB_FCD_Upper"); upper.animation_data.action = act2
for f in range(101):
    upper.rotation_euler.y = PHI[f]; upper.keyframe_insert('rotation_euler', index=1, frame=f)
_pref.keyframe_new_interpolation_type = _ip
scn.frame_set(0); door.location.x = L; upper.rotation_euler.y = 0.0

# ================================================================== 3. decompression flap, key cylinder, cockpit latch knob, click spots
P_fl = fillet(ccw(rect(X(f0)-0.002, X(f1)+0.002, D['zb']+g0+0.002, D['zb']+g1-0.002)), D['flap_r']-0.002, 4)
mf = MB().add(pillow(P_fl, 0.020, 0.003, fm_y(yc-0.010)), M_DOOR)
P_ring_o = fillet(ccw(rect(X(f0)+0.012, X(f1)-0.012, D['zb']+g0-0.012, D['zb']+g1+0.012)), D['flap_r']+0.012, 4)
mr = MB()
for yy, sg in ((y0+t, 1), (y0, -1)):                                          # grey frame round the flap on both faces (Fig. 13 double outline)
    mr.add(plate_hole(P_ring_o, P_hole, 0.0015, (lambda yy, sg: (lambda a, b, c: Vector((a, yy+sg*c, b))))(yy, sg), n=72), M_GREY)
ring = mr.build("CAB_FCD_FlapFrame", [C_FD], sharp=35); parent_keep(ring, door)
zhf = D['zb']+g1-0.002; xcf = X(0.5*(f0+f1))
flap = mf.build("CAB_FCD_Flap", [C_FD], sharp=35, origin=Matrix.Translation((xcf, yc, zhf)))
parent_keep(flap, door); node(flap, anim_clip="fcd_flap", anim_kind="RX", anim_keys=[0.0, 35.0, 70.0])
flap["detail"] = "Decompression flap (TMJ 8.1, FCOM): hinged at its top edge here, blows open aft into the cabin (clip fcd_flap) - INFERRED"
kc = Vector((X(s0+0.030), y0+t+0.006, lz))
mk = MB().add(cyl(kc, kc+Vector((0, 0.004, 0)), 0.013, 24), M_CHR)
mk.add(bx(kc.x-0.0015, kc.x+0.0015, kc.y+0.0040, kc.y+0.0046, lz-0.007, lz+0.007), M_BLK)     # keyway
keycyl = mk.build("CAB_FCD_KeyCyl", [C_FD], sharp=30, origin=Matrix.Translation(kc) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
parent_keep(keycyl, door); node(keycyl, anim_clip="fcd_key", anim_kind="RZ", anim_keys=[0.0, 45.0, 90.0])
nc = Vector((X(s0+0.020), y0-0.003, lz))
mn = MB().add(cyl(nc, nc-Vector((0, 0.010, 0)), 0.014, 24), M_KNOB)
mn.add(bx(nc.x-0.004, nc.x+0.004, nc.y-0.022, nc.y-0.008, lz-0.016, lz+0.016), M_KNOB)          # thumb-turn wing (vertical = latched)
knob = mn.build("CKPT_FCD_Knob", [C_FD], sharp=30, origin=Matrix.Translation(nc) @ Matrix.Rotation(math.radians(90), 4, 'X'))
parent_keep(knob, door); node(knob, anim_clip="fcd_knob", anim_kind="RZ", anim_keys=[0.0, -45.0, -90.0])
for nm, bb in (("CAB_FCD_KeyClick", (X(-0.003), X(s0+0.092), y0+t, y0+t+0.022, lz-0.065, lz+0.065)),
               ("CKPT_FCD_KnobClick", (X(-0.002), X(0.120), y0-0.035, y0, lz-0.150, lz+0.150)),   # wide: the stowed observer seat
                                                                               # hides the knob from the pilot seats
               ("CAB_FCD_FlapClick", (X(f0), X(f1), y0-0.004, y0+t+0.004, D['zb']+g0, D['zb']+g1))):
    ck = MB().add(bx(min(bb[0], bb[1]), max(bb[0], bb[1]), *bb[2:]), M_CLICK).build(nm, [C_FD], sharp=0)
    parent_keep(ck, door); node(ck)

# ================================================================== 4. head, LH jamb post, threshold
xl, xr = 0.2895, D['jr']
FUS = bpy.data.objects['FUS_Body']; FE = FUS.evaluated_get(dg); FMi = FUS.matrix_world.inverted(); FM = FUS.matrix_world
def skin_z(bl, y):
    ok, loc, n, i = FE.ray_cast(FMi @ Vector((bl, y, 3.0)), (FMi.to_3x3() @ Vector((0, 0, 1))).normalized())
    return (FM @ loc).z if ok else 3.62
xs = [xl+(xr-xl)*k/10 for k in range(11)]; xp = [D['jl']+(xr-D['jl'])*k/10 for k in range(11)]
P_hd = [(x, z_head(x)) for x in xp]+[(x, min(skin_z(x, 4.957), skin_z(x, 4.986))-0.008) for x in reversed(xp)]
mh = MB().add(prism_y(P_hd, Y_PF+0.0005, Y_PA), M_DOOR)                       # in the partition plane (closes the v1.2 cut above it)
P_lip = [(x, z_head(x)) for x in xs]+[(x, (ceil_at(x, 5.012) or 3.55)+0.004) for x in reversed(xs)]
mh.add(prism_y(P_lip, Y_PA, 5.032), M_DOOR)                                   # cabin-side head lip over the door's top edge
head = mh.build("CAB_FCD_Head", [C_FD], sharp=35)
head["detail"] = "Doorway head: straight, WL 3.555 (LH) -> 3.543 (RH jamb), partition plane + cabin-side lip to STA 5.032 - ESTIMATED"
zj = z_head(xl)
mj = MB().add(bx(0.258, xl, Y_PA, 5.032, 1.763, zj), M_DOOR)
mj.add(bx(0.2575, 0.2585, y0+0.006, y0+t-0.006, lz-0.04, lz+0.04), M_CHR)    # strike plate for the shoot bolt
jamb = mj.build("CAB_FCD_JambL", [C_FD], sharp=35)
jamb["detail"] = "LH jamb / strike post BL 0.258-0.2895 beside the FA seat unit (door stop + shoot-bolt strike) - INFERRED"
ms = MB().add(bx(xr, xl, Y_PF, 5.034, 1.757, 1.763), M_SILL)                   # threshold plate (aluminium)
ms.add(bx(xr, D['jl'], Y_PF+0.001, Y_PA, 1.700, 1.757), M_GREY)                    # fills the partition-thickness gap under the doorway
ms.add(bx(-0.020, xl, Y_PA, 5.033, 1.709, 1.757), M_GREY)                     # end of the aisle trough under the threshold
ms.add(bx(xr, xl, 5.033, 5.035, 1.745, 1.763), M_SILL)                        # nosing
sill = ms.build("CAB_FCD_Sill", [C_FD], sharp=35)
sill["detail"] = "Threshold: aluminium plate WL 1.763 across the doorway (the door runs 7 mm above it), riser into the aisle trough - ESTIMATED"

# ================================================================== 5. pocket skin (cabin side of the RH partition) + trim moved onto it, lock-plate notch
yS0, yS1 = D['skin']; ys = 0.5*(yS0+yS1)
org = Vector((-0.30, ys, 2.55)); hits = []
for k in range(0, 141):
    th = math.radians(-50+k*1.0)
    h = liner_hit(org, (-math.cos(th), 0.0, math.sin(th)), ('CAB_Liner', 'CAB_SidewallPanels_R'))
    if h is not None and h.z > FW+0.002 and h.x < xr: hits.append((h.x, h.z))
P_sk = [(xr, FW+0.001), (hits[0][0], FW+0.001)]+hits+[(xr, ceil_at(xr, ys) or 3.55)]
nd, nh, nr = D['notch']
zn0, zn1 = lz-nh/2, lz+nh/2
P_sk = clip_rect(P_sk, -1.2, xr, FW+0.001, 3.7)
P_sk = offset_in(ccw(P_sk), 0.003)
# notch in the jamb edge (the skin is rebuilt from a polygon with the notch cut by boolean - keeps the outline simple)
skin = MB().add(prism_y(P_sk, yS0, yS1), M_DOOR).build("CAB_FCD_PocketSkin", [C_FD], sharp=35)
P_n = fillet(ccw(rect(xr-nd, xr+0.02, zn0, zn1)), nr, 4)
apply_bools(skin, [cutter("CUT_FCD_NotchSkin", prism_y(P_n, yS0-0.01, yS1+0.01))])
skin["detail"] = ("Cabin-side skin of the door pocket (TMJ 8.1: the door slides into the RH forward partition), STA %.4f-%.4f, with the "
                  "lock-plate notch at the jamb (film FCDClo) - ESTIMATED" % (yS0, yS1))
TRIM.location.y = D['trim_dy']
cn = cutter("CUT_FCD_Notch", prism_y(P_n, yS0-0.005, 5.09)); cn["tag"] = TAG
mo = TRIM.modifiers.new("FCD_Notch", 'BOOLEAN'); mo.operation = 'DIFFERENCE'; mo.solver = 'EXACT'; mo.object = cn
TRIM["detail_fcd"] = "v0.44: moved aft %.3f onto the door-pocket skin; lock-plate notch (FCD_Notch)" % D['trim_dy']

# ================================================================== 6. checks
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# 6a. clearance of the moving parts under the head / lining, every 5 frames
up_loc = [Vector((x, yc, z)) for (x, z) in resample(P_up, 80)]
up_loc = [upper.matrix_world.inverted() @ p for p in up_loc]
lo_top = [Vector((X(D['W']*k/20), yc, D['z_lt']+(D['z_tt']-D['z_lt'])*k/20)) for k in range(21)]
lo_loc = [door.matrix_world.inverted() @ p for p in lo_top]
clr = {}; worst = (9.0, None)
for f in range(0, 101, 5):
    scn.frame_set(f); vl.update()
    pts = [upper.matrix_world @ p for p in up_loc]+[door.matrix_world @ p for p in lo_loc]
    m = 9.0
    for p in pts:
        c = ceiling(p.x)
        if c is not None: m = min(m, c-p.z)
    clr[f] = round(m*1000, 1)
    if m < worst[0]: worst = (m, f)
checks['ceiling_clearance_mm'] = clr
# 6b. folded upper section inside the lower section at full open
scn.frame_set(100); vl.update()
Wd = door.matrix_world.inverted()
inside = 0; outside = []
for p in [upper.matrix_world @ q for q in up_loc]:
    q = Wd @ p; s = -q.x; zz = q.z+D['zb']                                   # door-local: x = -s, z from the door bottom
    ztop = D['z_lt']+(D['z_tt']-D['z_lt'])*s/D['W']
    if -0.001 <= s <= D['W']+0.001 and zz <= ztop-0.002: inside += 1
    else: outside.append((round(s, 3), round(zz-ztop, 4)))
checks['upper_folded_inside'] = {'inside': inside, 'outside': outside[:8]}
scn.frame_set(0); vl.update()
# 6c. clashes at frames 0 / 50 / 100 against the surroundings
def bvh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    tr = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return tr
near_names = ("CAB_Liner", "CAB_PartitionFwd", "CAB_PartitionFwdTrim", "CAB_FASeatUnit", "CAB_FASeatPanel", "CAB_FASeatPan", "CAB_FASeatCushions",
              "CAB_Floor", "CAB_SidewallPanels_R", "CKPT_Rack_R", "CKPT_Rack_L", "CKPT_Liner", "FUS_Body", "CAB_ExitSigns", "CKPT_ObserverBack",
              "CKPT_ObserverMount")
near = [bpy.data.objects[n] for n in near_names if bpy.data.objects.get(n)]
static = [head, jamb, sill, skin]
moving = [door, upper, flap, keycyl, knob, ring]
clash = {}
for f in (0, 25, 50, 75, 100):
    scn.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    TB = {o.name: bvh(o) for o in near+static}
    for a in moving:
        ta = bvh(a)
        for b in near+static:
            k = len(ta.overlap(TB[b.name]))
            if k: clash.setdefault(a.name+'|'+b.name, []).append(f)
    for a in moving:
        for b in moving:
            if a.name < b.name and not (a.parent == b or b.parent == a):
                k = len(bvh(a).overlap(bvh(b)))
                if k: clash.setdefault(a.name+'|'+b.name, []).append(f)
scn.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
TB = {o.name: bvh(o) for o in near}
st_clash = {}
for a in static:
    ta = bvh(a)
    for b in near:
        k = len(ta.overlap(TB[b.name]))
        if k: st_clash[a.name+'|'+b.name] = k
checks['clash_moving'] = clash; checks['clash_static'] = st_clash
checks['door_bbox_closed'] = [[round(min((door.matrix_world @ Vector(c))[i] for c in door.bound_box), 4),
                               round(max((door.matrix_world @ Vector(c))[i] for c in door.bound_box), 4)] for i in range(3)]
result = {"made": made, "checks": checks, "warn": warn, "t": round(time.time()-T0, 1)}
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile()
