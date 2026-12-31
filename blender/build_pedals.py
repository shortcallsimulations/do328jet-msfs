# DO328JET - RUDDER PEDALS v2 (v0.60, 2026-10-12, the author's v0.59 sim test).  Airframe step (never registered): run after build_cockpit2.py
# (which builds the v1 pedals / cranks) - _fix60run step 7.4.
# the author: "yoke should be in the center of the rudders which should be in the center of the seat", then "Rudder pedals should be way closer
# to sidewall" with two front photos (refphotos_v060/cockpit_front_blue_nesenyuk.jpg, cockpit_front_grey.jpg).
# [FRONT] camera solved on the five DU bezels (rms 1.0 px, tools: scratchpad solve_front.py): inboard pedals BL +0.28 / -0.32, outboard
#         ~0.62-0.68, i.e. half spacing ~0.18 about the column; pedal plates ~85-90 mm wide, ~0.20 m tall, black, slightly scooped; a navy
#         pedal-adjust housing between each pair in front of the column with a 'PEDAL ADJUSTMENT' placard on its aft face (FWD L / AFT R
#         legible on the photo).  The same photo puts the columns at ~+-0.49 (the model's seat / yoke line is 0.436 from the UHQ fit) -
#         the pedals follow the model's seat / yoke centreline as the author asked; whether the whole line should move out is open.
# v2.1 (2026-10-12 night; the author on v2: 'rudders look better but please check the pics again'): the front photo's camera re-solved with
#   12 off-plane points (CDU / RMU screen corners on the pedestal) - the DU-only solve sat 1.4 m too far back (planar target: depth /
#   focal ambiguity).  Refined camera (STA 5.04, WL 2.99, f 1255 px, rms 2.0 / 3.4 px): yoke hub BL 0.426-0.44 (model 0.436 - the yoke
#   line stays), pedals at STA ~2.95: inboard 0.31, outboard 0.68 -> pair centre BL 0.49 (+-0.01), half spacing 0.185, i.e. ~5 cm
#   OUTBOARD of the yoke; the outboard pedal sits next to the footwell's outboard wall.  Rendered from the solved camera, 0.49 lands
#   on the photo's pedals within a few px both sides (review/v060_pedals_v3.jpg).  PEDAL_X 0.436 -> 0.49 (pending the author's OK).
# v3 (2026-10-12 night; the author sent TMJ Flight Controls p.27-16 - Fig. 9 + the photo with the floor panels off): the pedals are FLOOR
#   mounted - each pad sits on a black arm that comes up through the floor, on a short chrome toe-brake axle at the pad's BOTTOM on the
#   pair-inner side; the adjust crank is a round black housing with a fold-out chrome T-handle, low between the arms.  In service the
#   arms are inside the navy housing between the pads (the front photo shows only the chrome axle stubs between pad and housing) and
#   the crank / PEDAL ADJUSTMENT placard sit low on its aft side.  v2's pivot shaft + hangers from under the panel are gone.  Heights from
#   the re-solved front photo at STA 2.95: pads WL 2.14-2.34 (outboard) / 2.16-2.40 (inboard), housing top 2.35, placard 2.11.
#   Pad origin = toe-brake axle (rotate about X for the brakes); rudder travel not animated yet.
# v3.1 (the author: 'The pedals are actually hinged to the floor airbus style' + 'the outer pedal is very close to the sidewall ... where
#   is that discrepancy in our model?'): front photo through the re-solved camera - the light-grey riveted wall right outboard of the
#   outer pedal is a vertical face at BL ~0.74 whose top edge (WL 2.44 -> 2.39, STA 2.99 -> 3.32) is the side-console top carried
#   forward under the panel to the pedals; the model's consoles stop at the panel plane with their inner face at BL 0.82, so forward of
#   it the footwell was open to the lining (~0.95).  CKPT_FootwellWall_<s>: that console extension (inner face BL FW_X, STA FW_Y0 ->
#   3.32, then angled back to the console's 0.82 by STA 3.60; top = the registered console top, navy; rivet heads).  CKPT_PedalTread_<s><n>:
#   ribbed heel ramp under each pad (photo: dark ribbed plates sloping aft from the pad bottoms), its top edge at the pad hinge - the pads
#   hinge at the floor (hinge barrel across each pad bottom).
# v3.2 (the author's close-up of I-AIRX, both seats; photo by Nubifer CC BY-SA 3.0 - reference only, never packaged): the housing is a
#   molded navy block with large radii; the adjust 'crank' is a round recessed SOCKET low on its aft step (no handle showing), below a
#   label printed on the navy (white rounded outline, PEDAL ADJ., curved arrow, FWD captain / AFT F/O); each pad has a ribbed chrome heel
#   roll across its bottom and a BRASS axle stub into the housing; the heel plates are smooth matte-black trapezoids (narrow under the
#   pad, wider at the floor) with screws.
# v3.3 (the author: 'The ramp is just a skid plate on the floor' + 'the cockpit floor is one height'; floor_raise.py lifts the cockpit floor to
#   WL 2.115 over the nose-gear well): FL 2.040 -> 2.115; flat 3 mm skid plates under the pads; pads hinged right on them (axle FL+0.015,
#   pads WL 2.122-2.332 - the front photo's 2.14-2.34); housing top stays 2.35; aft step 2.245 so the label and socket clear the floor.
# v3.4 (the author on v3.3: 'They actually aren't hinged on the skid plate though, they are this style where they kind of move through a
#   channel' (+ a home-cockpit A320 pedal unit as an example of the mechanism) and 'should be centered with the yoke'):
#   * pair centre = the yoke / column line (CKPT_Column_<s>, BL 0.436 - UHQ 8-point fit of the yoke hub); the 0.49 from the blue front
#     photo was depth-coupled: the same camera puts the photo's COLUMN at ~0.47 too, i.e. in the photo the pedals are centred on the
#     column, as the author says.  The footwell wall keeps the photo's ~3 cm from the outboard channel (FW_X follows the pedals: 0.69).
#   * pads float: they ride on the arms inside the housing (TMJ Fig. 9) - the brass axle stub runs in a fore-aft SLOT in the housing
#     side wall, the heel roll ~35 mm clear above a black CHANNEL on the floor (blue front photo zoom + I-AIRX: black plate with low
#     raised rims, ribbed insert under the pad, screws at the corners), inner rim only aft of the housing (the housing wall is the
#     channel's inboard side under the pad).  Channel ends at STA 3.175 (pedestal nose 3.19).
#   * pads 180 mm tall (were 210): the photo's pads are ~1.9x as tall as wide (ours 2.4x); through the solved camera at STA 2.975 the
#     photo's pads (mean of the deflected pair - right pedals aft on both sides) span WL ~2.19-2.37 -> pads WL 2.182-2.362, heel roll
#     ~65 mm over the floor.
# v3.5 (the author's D-BADA / Varisco / dark-seat front photos - reference only, never packaged): the black floor channels run from under
#   the pads all the way aft under the seat cushions (v3.4 stopped 0.2 m aft of the pads), next to the pedestal (inboard) and along the
#   console base (outboard), walls visibly taller; the inboard pad sits just outboard of the pedestal's side.  -> DX 0.180 -> 0.160 (the
#   front photo's pad spacing is ~1.8x the pad width; keeps the inboard pad 7 mm clear of the pedestal line BL 0.225), channels STA
#   2.90 -> 3.80 (the seat tracks start at 3.81 - aft end ESTIMATED), 100 mm wide with 25 mm rims; footwell wall stays at BL 0.688 (the
#   AIRFLOW face was fitted to it); folded black T-handle in the adjust-crank socket (D-BADA: lever pointing inboard, slightly down).
# v3.6 (the author: no column checklist card - operator specific; 'the rudder box and travel can be way deeper' = longer fore-aft): housing
#   main body STA 2.905-3.040 -> 2.780-3.120 (runs forward under the panel), aft step 3.120-3.200 (4 cm ahead of the column) now the
#   housing's full width; side slots 76 -> 220 mm (pedal travel ~+-100 mm); outboard channels start at STA 2.80 (inboard ones at 2.90,
#   where the nose-gear well's toe slope meets the floor); PEDAL ADJ. label + crank moved 60 / 52 mm inboard of the column line - every
#   photo (I-AIRX both seats, D-BADA, blue front) shows them beside the column on its inboard side, not behind it.
# v3.7 (the author: 'the box can be a bit more streamlined - in the pics it goes up to about the halfway point on the pedals'; the 328
#   turboprop high-res front + the stripped-cockpit photo): one lofted, streamlined housing instead of a tall box + aft step - top at the
#   pads' mid height (WL 2.272), rounded nose under the panel, the aft end rolled down (R 45 mm) into a low vertical aft face at STA
#   3.170 (rounded in plan), PEDAL ADJ. label on its upper part and the crank socket low, both inboard of the column line.
# v3.8 (v0.61, the author's v0.60 sim test: 'pedals and brakes need to be animated', 'rudder skid plates should stop where the base of
#   the yoke ends'): each pad hangs on CKPT_PedalArm_<s><k> (the brass axle stub, origin on the axle, local Z = forward) - clip
#   pedal_<s><k> slides it fore-aft along the housing slot with the rudder (LZ +-PED_TRAVEL; frame 0 = full LEFT rudder: the pilot's
#   left pedal forward, the right one aft); the pad itself (child) tilts about the axle with its toe brake (clip brake_<s><k>, RX
#   0 -> BRAKE_DEG, top forward).  Pilot's left pedal = L1 (captain outboard) / R2 (F/O inboard).  make_cfg pedal_components.
#   Floor channels end at the column base's aft edge (STA 3.41 = CKPT_Column_L bbox).  Travel / brake angle ESTIMATED.
# v1 (build_cockpit.py): pads 90 x 170 mm on COL_X 0.525 +- 0.115 (9 cm outboard of the seat / yoke, narrow).
#   CKPT_Pedal_<s>1 / _<s>2    outboard / inboard pedal, origin on the pivot (STA 2.950, WL 2.440), rotate about X (not animated yet)
#   CKPT_PedalSupport_<s>      pivot shaft + two hangers up under the panel
#   CKPT_PedalBox_<s>          pedal-adjust housing (navy) between the pedals, placard on its aft face
#   CKPT_PedalCrank_<s>        adjust crank on the housing's aft face, above the placard (TMJ Flight Controls 2.2: 'crank handle ...
#                              located between the associated pedals') - shape INFERRED
# CKPT_NLGHump (INFERRED box over the NLG well): its flat top aft of STA 2.90 comes down 17 mm (2.115 -> 2.098, still 15 mm over the NLG
# bay roof 2.083) so the inboard pedals clear it (the photo shows no hump beside the pedestal).  Sizes ESTIMATED from the photo.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
for _lib in ("eng_lib.py", "ctl_lib.py", "legend_lib.py"):
    exec(open(SCR+"\\"+_lib, encoding="utf-8").read())
PALETTE.update({'M_PedalTreadIns': (0.075, 0.075, 0.080, 1), 'M_PedalBrass': (0.62, 0.45, 0.20, 1), 'M_PedalSocket': (0.012, 0.012, 0.014, 1), 'M_PedalTread': (0.030, 0.030, 0.034, 1), 'M_CkLiner': (0.66, 0.70, 0.74, 1), 'M_CkPanel': (0.10, 0.16, 0.40, 1), 'M_PedalPad': (0.025, 0.025, 0.028, 1), 'M_CkMetal': (0.35, 0.36, 0.38, 1), 'M_PedalBox': (0.10, 0.15, 0.32, 1),
                'M_PL_Dark': (0.06, 0.06, 0.07, 1), 'M_PL_TxtW': (0.90, 0.90, 0.88, 1), 'M_CkLever': (0.08, 0.08, 0.09, 1)})
for k_, (rg, mt) in {'M_PedalPad': (0.55, 0.0), 'M_PedalBox': (0.55, 0.0)}.items():
    m_ = mat(k_); m_.diffuse_color = PALETTE[k_]; m_.roughness = rg; m_.metallic = mt
C_CK = bpy.data.collections['INT_Cockpit']
R = {'warn': []}
_col = bpy.data.objects.get('CKPT_Column_L')
XC0 = globals().get('PEDAL_X', round(abs(_col.matrix_world.translation.x), 4) if _col else 0.436)   # v3.4: the yoke / column line (v2.1-3.3 0.49)
DX = globals().get('PEDAL_DX', 0.160)          # half spacing (v3.5; v2-3.4 0.180)  [FRONT]
FL = 2.115                                     # v3.3: raised cockpit floor (floor_raise.py; was 2.040)
PY, PZ = 2.975, FL+0.075                       # v3.4: toe-brake axle, pad clear of the floor channel (v3.3 FL+0.015 = on the plate)
PAD_W, PAD_T, PAD_TOP, PAD_BOT = 88.0, 12.0, PZ+0.172, PZ-0.008   # mm / mm / WL / WL (v3.4 2.182-2.362, 180 mm; v3.3 2.122-2.332)
PAD_LEAN = 47.0                                                    # mm the pad top leans forward of its bottom (~15 deg; v3.3 55 / 210)
BOX_Y0, BOX_AFT = 2.780, 3.170                               # v3.7 streamlined housing: nose / aft face STA (v3.6 2.780-3.200 with a step)
BOX_R_TOP, BOX_R_AFT, BOX_R_PLAN = 30.0, 45.0, 18.0           # mm: top-edge radius, aft roll-over radius, aft corners in plan
LBL_DX, CRANK_DX = 0.035, 0.043                               # v3.7 label / crank hub inboard of the column line (photos: beside it)
FW_X, FW_Y0, FW_Y1, FW_Y2, FW_OUT, FW_TOP = 0.745, 2.860, 3.320, 3.600, 0.825, 2.4035    # v3.1 footwell wall (top 1.5 mm under the
                                                                                     # registered console top 2.405 - no z-fight)
TREAD_Y0, TREAD_Y1, TREAD_T, TREAD_W = 2.900, 3.800, 0.003, 100.0                   # v3.5 floor channel: STA, plate thickness, width mm
_boot = bpy.data.objects.get('CKPT_ColumnBoot_L')                                 # v3.8: end at the aft edge of the column base (the
if _boot is not None:                                                              # floor boot) - the author: 'skid plates should stop where
    TREAD_Y1 = round(max((_boot.matrix_world @ Vector(c_)).y for c_ in _boot.bound_box), 4)   # the base of the yoke ends'
PED_TRAVEL, BRAKE_DEG = 0.090, 15.0                                                # v3.8 rudder travel each way (m), toe-brake tilt (deg)
TREAD_Y0_OUT = 2.800                                                               # v3.6 outboard channels start further forward (the
                                                                                   # inboard ones stop at the NLG-well toe slope, STA 2.90)
CH_RIM_W, CH_RIM_H, SLOT_L, SLOT_H = 7.0, 25.0, 220.0, 26.0                        # v3.6 channel rims (mm), housing side slot (mm; v3.4 76)
FW_FLUSH = globals().get('FW_FLUSH', True)                                          # v3.9 (the author: AIRFLOW face = side wall width, all the way back)
FW_X = globals().get('FOOTWELL_X', 0.688)                                           # v3.4 wall (AIRFLOW face x_in 0.703 fitted to it)
                                                                                   # (photo: ~3 cm pad -> wall; v3.1-3.3 0.745)
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for s_ in 'LR':
    for n in ('CKPT_Pedal_%s1' % s_, 'CKPT_Pedal_%s2' % s_, 'CKPT_PedalSupport_%s' % s_, 'CKPT_PedalCrank_%s' % s_, 'CKPT_PedalBox_%s' % s_,
              'CKPT_FootwellWall_%s' % s_, 'CKPT_PedalTread_%s1' % s_, 'CKPT_PedalTread_%s2' % s_, 'CKPT_PedalChannel_%s1' % s_,
              'CKPT_PedalChannel_%s2' % s_, 'CKPT_PedalArm_%s1' % s_, 'CKPT_PedalArm_%s2' % s_, 'CKPT_FootwellFill_%s' % s_): kill(n)
def prism_flat(loop, z0, z1, bev, nb, mats):
    """prism() with one extra flat ring 2 mm inside the top bevel: the top cap's vertices then carry vertical normals (no diagonal
    shading streak across small rounded tops - v3.6)"""
    rings = [(loop, z0), (loop, z1-bev)]
    for k_ in range(1, nb+1):
        t_ = math.pi/2*k_/nb; rings.append((offset(loop, -bev*(1-math.cos(t_))), z1-bev+bev*math.sin(t_)))
    rings.append((offset(loop, -bev-2.0), z1))
    return loft(rings, True, True, mats)
def side_plate(xf, t, yc, zc, hy, hz, r, mat):
    """thin rounded-rect plate on a face normal to local X (mm): x xf -> xf+t, centred (yc, zc)"""
    V, F, M_ = loft([(rr_loop(hy, hz, r, 3), min(xf, xf+t)), (rr_loop(hy, hz, r, 3), max(xf, xf+t))], True, True, (mat, mat, mat))
    return [(c, a+yc*mm, b+zc*mm) for a, b, c in V], F, M_
made = []
def pad_rings():
    """pad cross-sections (horizontal), top -> bottom: rounded rectangle, ends narrowed for the rounded outline; y = lean + scoop.
    v3: local origin = the toe-brake axle at the pad bottom; the top leans 55 mm forward (~15 deg), 10 mm scoop"""
    H = (PAD_TOP-PAD_BOT)*1000.0; out = []; NT = 14
    for i in range(NT+1):
        t = i/NT; z = (PAD_TOP-PZ)*1000.0-H*t                     # mm above (+) / below (-) the axle
        e = min(t, 1-t); hx = PAD_W/2*(0.80+0.20*min(1.0, e/0.08))**0.5 if e < 0.08 else PAD_W/2
        y = 8.0-PAD_LEAN*(1.0-t)-10.0*math.sin(math.pi*t)         # bottom 8 mm aft of the axle, top PAD_LEAN forward of the bottom
        out.append(([(x, yy+y) for x, yy in rr_loop(hx, PAD_T/2, 4.0, 3)], z))
    return out[::-1]                                              # loft runs bottom -> top
for s, tag in ((1, 'L'), (-1, 'R')):
    XC = s*XC0
    # ---- pedals
    for k, xp in ((1, XC+s*DX), (2, XC-s*DX)):
        W = Matrix.Translation((xp, PY, PZ)); mb = MB(); a = Acc(W, mb)
        a.add(loft(pad_rings(), True, True, ('M_PedalPad', 'M_PedalPad', 'M_PedalPad')))
        H_ = (PAD_TOP-PAD_BOT)*1000.0; Z0_ = (PAD_TOP-PZ)*1000.0
        def y_at(z):                                                   # pad centre-line y at local height z (same law as pad_rings)
            t = (Z0_-z)/H_; return 8.0-PAD_LEAN*(1.0-t)-10.0*math.sin(math.pi*t)
        for zr in (-6.0, 2.0, 10.0):                                   # heel ribs across the lower pad face (TMJ photo)
            yr = y_at(zr)+PAD_T/2
            a.add(box(-PAD_W/2+7.0, PAD_W/2-7.0, yr-1.0, yr+2.2, zr-1.5, zr+1.5, 'M_PedalPad', r=0.8))
        # toe-brake axle: chrome stub from inside the pad's pair-inner edge 4 mm into the housing wall (12 mm gap), black boss on the pad
        side = 1.0 if XC > xp else -1.0                                # local X towards the pair centre
        wall = DX*1000.0-(DX*1000.0-PAD_W/2-12.0)                      # pad centre -> housing wall (mm)
        ya = y_at(0.0)
        amb = MB(); Acc(W, amb).add(cyl_x(min(side*(PAD_W/2-8.0), side*(wall+4.0)), max(side*(PAD_W/2-8.0), side*(wall+4.0)), ya, 0.0, 9.5, 16,
                                          'M_PedalBrass'))                       # v3.8: the stub belongs to the arm (travel only)
        a.add(cyl_x(min(side*(PAD_W/2-8.0), side*(PAD_W/2+3.0)), max(side*(PAD_W/2-8.0), side*(PAD_W/2+3.0)), ya, 0.0, 13.0, 16, 'M_PedalPad'))
        xr0 = -PAD_W/2+2.0; nr_ = 12; dr_ = (PAD_W-4.0)/nr_                    # v3.2 ribbed chrome heel roll along the pad bottom (hinge line)
        for i_ in range(nr_):
            a.add(cyl_x(xr0+i_*dr_, xr0+(i_+1)*dr_-0.01, ya+2.0, -2.0, 8.0 if i_ % 2 == 0 else 7.0, 16, 'M_CkMetal' if i_ % 2 == 0 else 'M_PedalPad'))
        # v3.4 floor channel under the pad (separate static object): black plate, outboard rim full length, inboard rim only aft of the
        # housing (the housing wall is that side under the pad), ribbed insert under the pad, 4 countersunk screws
        ty0 = TREAD_Y0_OUT if k == 1 else TREAD_Y0
        tm = MB(); Wt = Matrix.Translation((xp, (ty0+TREAD_Y1)/2, FL)); ta = Acc(Wt, tm)
        hl_ = (TREAD_Y1-ty0)*500.0; zt_ = TREAD_T*1000.0; hw_ = TREAD_W/2
        ta.add(prism(rr_loop(hw_, hl_, 6.0, 3), -1.0, zt_, bev=1.0, nb=1, mats=('M_PedalTread',)*3))
        so_ = -side                                                    # local X towards the outboard (away from the housing) rim
        xo0, xo1 = sorted((so_*(hw_-CH_RIM_W), so_*hw_))
        ta.add(prism([(x+(xo0+xo1)/2, y) for x, y in rr_loop(CH_RIM_W/2, hl_, 3.0, 2)], zt_-0.5, zt_+CH_RIM_H, bev=3.0, nb=2, mats=('M_PedalTread',)*3))
        yi0 = (BOX_AFT+0.006-(ty0+TREAD_Y1)/2)*1000.0; xi0, xi1 = sorted((side*(hw_-CH_RIM_W), side*hw_))
        ta.add(prism([(x+(xi0+xi1)/2, y+(yi0+hl_)/2) for x, y in rr_loop(CH_RIM_W/2, (hl_-yi0)/2, 3.0, 2)], zt_-0.5, zt_+CH_RIM_H, bev=3.0,
                     nb=2, mats=('M_PedalTread',)*3))
        yc_ = (ty0+TREAD_Y1)/2                                         # ribbed insert under the pad's travel (front photo: lighter patch)
        yf0, yf1 = max(-hl_+14.0, (PY-0.090-yc_)*1000.0), (PY+0.100-yc_)*1000.0; wi_ = hw_-CH_RIM_W-4.0
        ta.add(box(-wi_, wi_, yf0, yf1, zt_-0.3, zt_+0.4, 'M_PedalTreadIns', r=3.0))
        yr_ = yf0+5.0
        while yr_ < yf1-4.0:
            ta.add(box(-wi_+2.0, wi_-2.0, yr_-1.0, yr_+1.0, zt_+0.3, zt_+1.3, 'M_PedalTreadIns')); yr_ += 7.0
        xs_ = hw_-CH_RIM_W-9.0
        for sx_ in (-1, 1):
            for yy_ in (-hl_+7.0, hl_-9.0):
                ta.add(lathe([(zt_, 0.0), (zt_, 3.0), (zt_+0.5, 2.8), (zt_+0.9, 1.5), (zt_+1.0, 0.0)], 12, c=(sx_*xs_, yy_), mat='M_CkMetal'))
        o_ = tm.build("CKPT_PedalChannel_%s%d" % (tag, k), C_CK, frame=Wt, sharp=40); made.append(o_.name)
        o_["detail"] = ("Floor channel under the %s %s pedal (v3.4: the pad rides on its arm above it, not hinged to it - the author; black plate "
                        "%.0f mm wide, %.0f mm rims, ribbed insert under the pad, 4 screws - blue front photo zoom + I-AIRX) - STA %.3f-%.3f - "
                        "ESTIMATED" % ('outboard' if k == 1 else 'inboard', tag, TREAD_W, CH_RIM_H, ty0, TREAD_Y1))
        o = mb.build("CKPT_Pedal_%s%d" % (tag, k), C_CK, frame=W, sharp=40); made.append(o.name)
        # v3.8 animation: arm (stub) = travel node, local Z forward; pad = its child, tilts about local X
        left_ = (tag == 'L' and k == 1) or (tag == 'R' and k == 2)
        arm = amb.build("CKPT_PedalArm_%s%d" % (tag, k), C_CK, frame=W @ Matrix.Rotation(math.radians(90.0), 4, 'X'), sharp=40); made.append(arm.name)
        arm['anim_clip'] = 'pedal_%s%d' % (tag.lower(), k); arm['anim_kind'] = 'LZ'
        arm['anim_keys'] = [PED_TRAVEL, 0.0, -PED_TRAVEL] if left_ else [-PED_TRAVEL, 0.0, PED_TRAVEL]
        arm['detail'] = ("Rudder pedal %s%d arm stub (brass, into the housing slot): clip pedal_%s%d slides it %.0f mm fore / aft with the rudder "
                         "(frame 0 = full left rudder, %s pedal); carries the pad - ESTIMATED" % (tag, k, tag.lower(), k, PED_TRAVEL*1000,
                                                                                                 "the pilot's LEFT" if left_ else "the pilot's RIGHT"))
        o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
        o['anim_clip'] = 'brake_%s%d' % (tag.lower(), k); o['anim_kind'] = 'RX'; o['anim_keys'] = [0.0, BRAKE_DEG/2, BRAKE_DEG]
        o['brake'] = 'LEFT' if left_ else 'RIGHT'
        o["detail"] = ("Rudder / brake pedal v3.4 (%s, %s): black scooped plate %.0f x %.0f mm with heel ribs and a chrome heel roll on a "
                       "toe-brake axle at its bottom, brass stub into the housing side slot (floor-mounted arm inside the housing - TMJ "
                       "Flight Controls Fig. 9 + photo), clear above the floor channel; origin on the axle (STA %.3f WL %.3f), rotate about X "
                       "(brakes), slides fore-aft with the rudder - ESTIMATED" % ('outboard' if k == 1 else 'inboard', tag, PAD_W,
                                                                          (PAD_TOP-PAD_BOT)*1000, PY, PZ))
    # ---- v3.7 streamlined housing between the pads (covers the floor-mounted arms), 12 mm clear of each pad: lofted fore-aft from
    #      rounded cross-sections (local a = across, b = up, c = aft from the nose; world = (-a, c, b) + origin, det +1)
    HW_ = DX*1000.0-PAD_W/2-12.0
    BH_ = ((PAD_TOP+PAD_BOT)/2-FL)*1000.0                          # top at the pads' mid height
    LC_ = (BOX_AFT-BOX_Y0)*1000.0
    def xsec(hw, h, r, ns=6):
        r = max(1.0, min(r, h-2.0, hw-2.0)); pts = [(-hw, -2.0), (hw, -2.0)]
        for k_ in range(ns+1):
            t_ = math.pi/2*k_/ns; pts.append((hw-r+r*math.cos(t_), h-r+r*math.sin(t_)))
        for k_ in range(ns+1):
            t_ = math.pi/2+math.pi/2*k_/ns; pts.append((-hw+r+r*math.cos(t_), h-r+r*math.sin(t_)))
        return pts
    secs = [(0.0, HW_-14.0, BH_-14.0), (4.0, HW_-5.0, BH_-5.0), (14.0, HW_, BH_)]           # rounded nose (under the panel)
    ca0 = LC_-BOX_R_AFT
    for c_ in (60.0, 120.0, 180.0, 240.0, 300.0):
        if c_ < ca0: secs.append((c_, HW_, BH_))
    for k_ in range(0, 9):                                                                 # aft roll-over + plan rounding
        t_ = math.pi/2*k_/8; c_ = ca0+BOX_R_AFT*math.sin(t_); h_ = BH_-BOX_R_AFT*(1-math.cos(t_))
        dp_ = c_-(LC_-BOX_R_PLAN); hw_ = HW_-(BOX_R_PLAN-math.sqrt(max(0.0, BOX_R_PLAN**2-dp_**2))) if dp_ > 0 else HW_
        secs.append((c_, hw_, h_))
    rings = [(xsec(hw, h, BOX_R_TOP), c) for c, hw, h in secs]
    LV, LF, LM = loft(rings, True, True, ('M_PedalBox',)*3)
    W = Matrix.Translation((XC, BOX_Y0, FL)); mb = MB(); a = Acc(W, mb)
    a.add(([(-v[0], v[2], v[1]) for v in LV], LF, LM))
    for sd_ in (-1.0, 1.0):                                            # v3.4 fore-aft slot in each side wall for the pedal's axle stub
        a.add(side_plate(sd_*HW_-(0.4 if sd_ > 0 else -0.4), sd_*0.9, (PY-BOX_Y0)*1000.0, (PZ-FL)*1000.0, SLOT_L/2, SLOT_H/2, 9.0, 'M_PedalSocket'))
    o = mb.build("CKPT_PedalBox_"+tag, C_CK, frame=W, sharp=40); made.append(o.name)
    o["detail"] = ("Rudder-pedal housing v3.7 (navy, streamlined) between the %s pads over the floor-mounted pedal arms: STA %.3f-%.3f, top WL "
                   "%.3f (the pads' mid height - the author / photos), aft end rolled down into a %.0f mm aft face (label + crank), fore-aft slot "
                   "%.0f mm in each side wall for the axle stubs - TMJ Fig. 9 + front photos, ESTIMATED"
                   % (tag, BOX_Y0, BOX_AFT, FL+BH_/1000.0, BH_-BOX_R_AFT, SLOT_L))
    YB1 = BOX_AFT-0.0040                                               # (placard / socket offsets below were written for the step face)
    # placard (reads from aft): local X = to the reader's right (world -X), Y = up, Z = aft
    Wp = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); Wp.translation = Vector((XC-s*LBL_DX, YB1+0.0042, FL+0.070))
    pm = MB(); pa = Acc(Wp, pm)
    # v3.2 printed label (I-AIRX close-up): white rounded outline straight on the navy, PEDAL ADJ. / curved arrow / FWD (L) or AFT (R)
    o_l = rr_loop(30.0, 21.0, 5.0, 4); i_l = rr_loop(29.1, 20.1, 4.1, 4); n_l = len(o_l)
    pa.add(([(x*mm, y*mm, 0.30*mm) for x, y in o_l+i_l], [(k_, (k_+1) % n_l, n_l+(k_+1) % n_l, n_l+k_) for k_ in range(n_l)], ['M_PL_TxtW']*n_l))
    pa.add(text_vfm('PEDAL ADJ.', 4.0, 0.0, 12.5, 0.32, 'M_PL_TxtW', wmax=52.0))
    lab = 'FWD' if tag == 'L' else 'AFT'                                     # as legible on the photos
    sg_ = 1.0 if tag == 'L' else -1.0                                        # arrow turns clockwise (L) / counter-clockwise (R) seen from aft
    pa.add(text_vfm(lab, 4.4, sg_*6.0, -12.0, 0.32, 'M_PL_TxtW'))
    ac_ = (-sg_*12.0, -6.0); R1, R2 = 10.0, 8.4; A0, A1 = (100.0, -10.0) if sg_ > 0 else (80.0, 190.0)
    ring_ = []
    for k_ in range(13):
        t_ = math.radians(A0+(A1-A0)*k_/12.0); ring_.append(((ac_[0]+R1*math.cos(t_)), (ac_[1]+R1*math.sin(t_)), (ac_[0]+R2*math.cos(t_)), (ac_[1]+R2*math.sin(t_))))
    Va = []; Fa = []
    for k_, (x1, y1, x2, y2) in enumerate(ring_):
        Va += [(x1*mm, y1*mm, 0.32*mm), (x2*mm, y2*mm, 0.32*mm)]
        if k_: Fa.append((2*k_-2, 2*k_-1, 2*k_+1, 2*k_))
    te_ = math.radians(A1); tx_, ty_ = ac_[0]+9.2*math.cos(te_), ac_[1]+9.2*math.sin(te_); dd_ = math.radians(A1+(-90.0 if sg_ > 0 else 90.0))
    Va += [((tx_+3.0*math.cos(te_))*mm, (ty_+3.0*math.sin(te_))*mm, 0.32*mm), ((tx_-3.0*math.cos(te_))*mm, (ty_-3.0*math.sin(te_))*mm, 0.32*mm),
           ((tx_+4.5*math.cos(dd_))*mm, (ty_+4.5*math.sin(dd_))*mm, 0.32*mm)]
    nv_ = len(Va); Fa.append((nv_-3, nv_-2, nv_-1))
    pa.add((Va, Fa, ['M_PL_TxtW']*len(Fa)))
    # v3.2 crank socket (I-AIRX close-up): round dark recess with a rim low on the step's aft face, a screw head beside it
    Wc = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); Wc.translation = Vector((XC-s*CRANK_DX, YB1+0.0040, FL+0.025)); cm = MB(); ca = Acc(Wc, cm)
    ca.add(lathe([(0.0, 0.0), (0.0, 17.5), (1.0, 17.0), (1.6, 15.5), (1.6, 13.0), (0.6, 12.6), (0.6, 0.0)], 32, mat='M_PedalBox'))   # rim
    ca.add(lathe([(0.0, 0.0), (0.0, 12.8), (0.7, 12.8), (0.7, 0.0)], 32, mat='M_PedalSocket'))                             # dark socket face
    ca.add(lathe([(0.0, 0.0), (0.0, 3.4), (0.9, 3.2), (1.5, 2.0), (1.6, 0.0)], 12, c=(-s*34.0, 8.0), mat='M_CkMetal'))    # screw head
    # v3.5 folded T-handle (D-BADA front photo; TMJ p.27-16 photo): black hub in the socket, flat lever ~55 mm towards the pair's inboard
    # pad (local X = world -X, so +s = inboard), the T-knob folded along the lever at its end
    ca.add(lathe([(0.6, 0.0), (0.6, 11.0), (5.5, 10.5), (6.5, 9.0), (6.5, 0.0)], 24, mat='M_CkLever'))
    ca.add(box(min(0.0, s*34.0), max(0.0, s*34.0), -4.5, 4.5, 2.0, 6.0, 'M_CkLever', r=2.0))
    ca.add(cyl_x(min(s*26.0, s*40.0), max(s*26.0, s*40.0), -1.0, 9.5, 5.0, 16, 'M_CkLever'))
    o = cm.build("CKPT_PedalCrank_"+tag, C_CK, frame=Wc, sharp=40); made.append(o.name)
    o["detail"] = ("Rudder-pedal adjust crank socket v3.2 (I-AIRX close-up + TMJ Flight Controls p.27-16): round recess dia 35 mm low on the "
                   "housing's aft step, screw head beside it - sizes ESTIMATED")
    o = pm.build("CKPT_PedalPlacard_"+tag, C_CK, frame=Wp, sharp=40); made.append(o.name)
    o["detail"] = "PEDAL ADJ. label printed on the pedal housing (v3.2, I-AIRX close-up): white rounded outline, curved arrow, %s" % lab
    # ---- v3.1 footwell outboard wall = the side console carried forward under the panel to the pedals (plan loop CCW, world mm)
    P_ = [(FW_X, FW_Y0), (FW_OUT, FW_Y0), (FW_OUT, FW_Y2), (0.820, FW_Y2), (FW_X, FW_Y1)]
    if FW_FLUSH:                                                       # v3.9: the console's inner face is this wall's plane all the way back
        P_ = [(FW_X, FW_Y0), (FW_OUT, FW_Y0), (FW_OUT, FW_Y1+0.002), (FW_X, FW_Y1+0.002)]   # (build_lhside v1.2) - no angle back to 0.820
    lp = [(s*x_*1000.0, y_*1000.0) for x_, y_ in P_]
    if s < 0: lp = lp[::-1]
    Wf = Matrix.Translation((0.0, 0.0, FL)); fm = MB(); fa = Acc(Wf, fm)
    fa.add(prism(lp, -2.0, (FW_TOP-FL)*1000.0, bev=6.0, nb=2, mats=('M_CkLiner', 'M_CkLiner', 'M_CkPanel')))
    for zr in (0.060, 0.150, 0.240):                                   # rivet heads on the inner face (photo: rows of light rivets)
        yr_ = FW_Y0+0.060
        while yr_ < FW_Y1-0.030:
            xr_ = s*(FW_X-0.0012)*1000.0
            fa.add(box(min(xr_, xr_-s*1.6), max(xr_, xr_-s*1.6), yr_*1000.0-2.2, yr_*1000.0+2.2, zr*1000.0-2.2, zr*1000.0+2.2, 'M_CkMetal', r=1.0))
            yr_ += 0.105
    o = fm.build("CKPT_FootwellWall_"+tag, C_CK, frame=Wf, sharp=40); made.append(o.name)
    o["detail"] = ("Footwell outboard wall v3.1 = side-console inner face carried forward under the panel to the pedals: BL %.3f from STA "
                   "%.2f to %.2f, angled back to the console's 0.820 by STA %.2f, navy top WL %.4f (registered console top), grey riveted "
                   "face - front photo through the re-solved camera, ESTIMATED" % (s*FW_X, FW_Y0, FW_Y1, FW_Y2, FW_TOP))
    if FW_FLUSH:
        o["detail"] = ("Footwell outboard wall v3.9 = side-console inner face carried forward under the panel to the pedals: BL %.3f from STA "
                       "%.2f to the console (STA %.2f; build_lhside v1.2 continues the plane aft), navy top WL %.4f, grey riveted face - "
                       "ESTIMATED" % (s*FW_X, FW_Y0, FW_Y1, FW_TOP))
        # v3.9 filler (the author on the v0.60 sim shot: 'the red shaded area should be filled in'): forward of the AIRFLOW face, between this
        # wall's top and the panel above, the wall's plane continues up - a 4 mm plate from FW_Y0 aft to the back of the AIRFLOW face slab
        # (CKPT_WingLower_<s>, 55 mm behind its face; the slab's own inboard side is the same plane from there to the face), up to the
        # underside of the panel above (rays).  Before, the crew looked past the face's inboard edge onto the wall's navy top under the panel.
        dgf = bpy.context.evaluated_depsgraph_get(); scn_ = bpy.context.scene
        SKIPF = ('CKPT_FootwellWall_', 'CKPT_Pedal', 'CKPT_FootwellFill_', 'CKPT_MicCord')
        def rc(o_, d_, dist):
            o_ = Vector(o_); d_ = Vector(d_).normalized()
            for _ in range(10):
                h = scn_.ray_cast(dgf, o_, d_, distance=dist)
                if not h[0]: return None
                if h[4].name.startswith(SKIPF) or h[4].hide_render: o_ = h[1]+d_*0.0005; continue
                return h[1], h[4].name
            return None
        xs_ = s*(FW_X+0.002); z0f = FW_TOP-0.004; FT_ = 0.004
        zs_ = [z0f+k*0.008 for k in range(20)]
        yback = {}; fill_hits = {}
        for z_ in zs_:
            h = rc((xs_, FW_Y0+0.002, z_), (0, 1, 0), 0.7)
            if h:
                fill_hits[h[1]] = fill_hits.get(h[1], 0)+1
                if h[1].startswith('CKPT_WingLower'): yback[z_] = h[0].y-0.0002
        ztop = {}
        nyf = 24
        y_hi = max(yback.values()) if yback else FW_Y1
        for i in range(nyf+1):
            y_ = FW_Y0+0.002+(y_hi-FW_Y0-0.002)*i/nyf
            h = rc((xs_, y_, FW_TOP+0.003), (0, 0, 1), 0.5)
            ztop[i] = min(h[0].z-0.0005, 2.62) if h else 2.52
        R['fill_%s' % tag] = {'hits': fill_hits, 'yback': [round(min(yback.values()), 4), round(max(yback.values()), 4)] if yback else None,
                              'ztop': [round(min(ztop.values()), 4), round(max(ztop.values()), 4)]}
        if yback:
            zb = sorted(yback)
            def y_aft(z_):                                             # slab back at height z (clamped to the sampled range)
                if z_ <= zb[0]: return yback[zb[0]]
                if z_ >= zb[-1]: return yback[zb[-1]]
                for a_, b_ in zip(zb, zb[1:]):
                    if a_ <= z_ <= b_: t_ = (z_-a_)/(b_-a_); return yback[a_]*(1-t_)+yback[b_]*t_
            NZ = 10; VV = []; FF = []
            for i in range(nyf+1):
                y_ = FW_Y0+0.002+(y_hi-FW_Y0-0.002)*i/nyf
                for j in range(NZ+1):
                    z_ = z0f+(ztop[i]-z0f)*j/NZ
                    VV.append((y_, z_))
            cols = NZ+1
            Vw = []
            for (y_, z_) in VV: Vw.append(Vector((xs_-s*0.002, min(y_, y_aft(z_)), z_)))             # wall plane (FW_X)
            for (y_, z_) in VV: Vw.append(Vector((xs_-s*0.002+s*FT_, min(y_, y_aft(z_)), z_)))       # 4 mm outboard
            nV = len(VV)
            for i in range(nyf):
                for j in range(NZ):
                    a_, b_, c_, d_ = i*cols+j, (i+1)*cols+j, (i+1)*cols+j+1, i*cols+j+1
                    FF.append((a_, b_, c_, d_)); FF.append((nV+d_, nV+c_, nV+b_, nV+a_))
            for i in range(nyf):                                       # bottom / top rims
                for j in (0, NZ):
                    a_, b_ = i*cols+j, (i+1)*cols+j; FF.append((a_, nV+a_, nV+b_, b_))
            for j in range(NZ):                                        # forward / aft rims
                for i in (0, nyf):
                    a_, b_ = i*cols+j, i*cols+j+1; FF.append((a_, b_, nV+b_, nV+a_))
            mef = bpy.data.meshes.new('CKPT_FootwellFill_'+tag); mef.from_pydata([tuple(p) for p in Vw], [], FF); mef.update()
            bmf = bmesh.new(); bmf.from_mesh(mef); bmesh.ops.remove_doubles(bmf, verts=bmf.verts, dist=1e-6)
            bmesh.ops.recalc_face_normals(bmf, faces=bmf.faces); bmf.to_mesh(mef); bmf.free()
            mef.materials.append(mat('M_CkLiner')); mef.set_sharp_from_angle(angle=math.radians(40))
            of = bpy.data.objects.new('CKPT_FootwellFill_'+tag, mef); C_CK.objects.link(of); made.append(of.name)
            of["detail"] = ("Footwell wall filler v3.9 (the author: 'the red shaded area should be filled in'): the wall plane BL %.3f continued up "
                            "from the wall top to the panel above, from STA %.3f aft to the back of the AIRFLOW face slab (STA %.3f) - 4 mm plate, "
                            "ESTIMATED" % (s*FW_X, FW_Y0, y_hi))
# ---- NLG hump: flat top aft of STA 2.90 down 17 mm (idempotent: tagged)
h = bpy.data.objects.get('CKPT_NLGHump')
if h and not h.get('v060_lowered'):
    M = h.matrix_world; Mi = M.inverted(); n_ = 0
    for v in h.data.vertices:
        p = M @ v.co
        if p.z > 2.05 and p.y > 2.65:
            d = 0.017*min(1.0, (p.y-2.65)/0.25); v.co = Mi @ Vector((p.x, p.y, p.z-d)); n_ += 1
    h.data.update(); h['v060_lowered'] = 0.017; R['hump_verts'] = n_
    h['detail'] = str(h.get('detail', ''))+" | v0.60: flat top aft of STA 2.90 lowered 17 mm (2.115 -> 2.098) so the inboard pedals clear it"
# ---- overlap check
def tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    T_ = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T_
bpy.context.view_layer.update()
X = {}
TT = {n: tree(bpy.data.objects[n]) for n in made}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name in made or not any(c.name.startswith('INT') for c in o.users_collection): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if min(p.z for p in bb) > 2.7 or max(p.y for p in bb) < 2.8 or min(p.y for p in bb) > 3.2: continue
    to = tree(o)
    for n, tn in TT.items():
        k = len(tn.overlap(to))
        if k: X.setdefault(n, {})[o.name] = k
R.update(made=made, overlaps=X, pedal_x=[round(XC0-DX, 3), round(XC0+DX, 3)], xc=XC0, fw_x=FW_X, pz=round(PZ, 4))
PEDALS = R
result = R
