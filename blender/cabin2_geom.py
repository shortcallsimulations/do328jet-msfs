# DO328JET - CABIN FIT CHECK (v2, 2026-10-06): 31-seat layout, aft galley, lavatory, entrance bulkhead.  Pure python data,
# exec'd by build_cabin2.py.  Frame: X = BL (+ = LEFT), Y = STA, Z = WL.  Heights "z" are above the carpet (WL 1.760).
# SOURCES
#   [PLAN] FCOM Equipment & Furnishing plan D1-FCOM-12-0270-002 (pdfs/img/eq10_plan.png, 1936x2474): 32-seat layout drawn to
#          scale.  Scale from the partitions (fwd line y 522.5 px = STA 4.9865, rear line y 2022.5 px = 15.3155): 145.7 px/m.
#          Check: normal pitch 115 px = 0.789 m (31 in); the LH exit-row pitch 158 px = 1.084 m (FCOM text: 1066 mm / 42 in).
#          Lateral: skin 363 px = 2.40 m -> 151 px/m about x 1395.5 px: aisle between the LH single (inboard 1323 px) and the RH
#          double (inboard 1392 px) = 0.457 m (Intro p17: 0.46) centred on BL 0.252 (CabinFuse aisle CL 0.255).
#   [E&F]  FCOM E&F text: single seats LH, doubles RH, up to 33 pax; armrest tables in the first row and aft of the LH exit;
#          "pitch LH between the sixth and seventh seat increased to 1066 mm" (the drawn plan has SEVEN singles ahead of the
#          exit - the plan is followed); galley aft RH; lavatory rear RH, self-contained, folding door; vent slider at the bottom
#          of the inner sidewall.  Figures: single / double seat (p11/12), galley elevation (p17), lavatory iso (p19).
#   31-seat layout (the author): the [PLAN] 32-seat layout with the aft LH double replaced by a single (outboard) - INTERPRETATION.
PLAN_PX_M = 145.7; PLAN_Y0 = 522.5
def plan_sta(ypx): return 4.9865+(ypx-PLAN_Y0)/PLAN_PX_M
# seat-unit FRONT edge (forward end of the plan outline), plan px -> STA
LH_FRONT_PX = [713, 827, 941, 1057, 1173, 1288, 1403, 1561, 1676, 1791, 1907]          # 11 singles (row 11 = the aft row)
RH_FRONT_PX = [594, 710, 827, 941, 1057, 1173, 1288, 1403, 1520, 1636]                  # 10 doubles
LH_FRONT = [round(plan_sta(y), 3) for y in LH_FRONT_PX]
RH_FRONT = [round(plan_sta(y), 3) for y in RH_FRONT_PX]
# v2 (2026-10-10, cabin pass 2 - the author chose the seat map's pitch): Dornier's 32-pax seat map ('32 seat pitch.png') labels the LH rows
# ahead of the Type III exit '30" PITCH' (the RH rows and the LH rows aft of the exit 31") -> L02-L07 at 0.762 m from L01 (L01 stays
# 0.26 aft of the entrance bulkhead).  L07 moves 0.164 forward, out of the exit cut-out (was 2 cm into it).  The rows aft of the exit
# (L08-L11, 31" on the map) move 0.06 aft so L08's outboard armrest clears the exit's clear opening (was 5 cm into it); L11's back then
# stands 0.09 ahead of the rear partition.  LH_AFT_SHIFT INFERRED (the FCOM plan positions are +-5 cm).
LH_PITCH_FWD = 0.762; LH_AFT_SHIFT = 0.060
LH_FRONT = [LH_FRONT[0]+LH_PITCH_FWD*k for k in range(7)]+[y+LH_AFT_SHIFT for y in LH_FRONT[7:]]
LH_FRONT = [round(y, 3) for y in LH_FRONT]
# lateral: unit inboard faces (aisle edges) [PLAN] - 0.480 LH, 0.023 RH (aisle 0.457)
LH_INB, RH_INB = 0.480, 0.023
# seat geometry (heights above the carpet) - FCOM seat figures for the layout of parts, sizes ESTIMATED (typical economy seat)
SEAT = dict(cush_w=0.46, arm_w=0.050, side_w=0.046, cush_y=(0.02, 0.48), cush_z=(0.33, 0.445, 0.415),
            back_base=(0.46, 0.40), back_len=0.70, back_recline=12.0, back_t=(0.095, 0.070), head_len=0.20,
            arm_y=(0.05, 0.47), arm_z=(0.580, 0.640), leg_front_y=0.10, leg_rear_y=0.52, pan_z=0.33, bag_bar_z=0.075)
# galley [PLAN] 13.39-13.90 -> aft face moved to 13.845 so it stays clear of the service-door CLEAR opening (lining opening
# 13.851-14.359).  Height 1.79 (FCOM E&F p17 elevation, 324 px/m).  The FACE follows the author's photo "galley_atlas.jpg" (2026-10-06,
# from the vestibule looking forward): two half-size ATLAS trolleys in bays at the inboard end, a container compartment above
# each (one container with handle / label window / placard / latch knob each), a shelf, then two beverage taps (top inboard) and a
# wall handset (top, middle); a narrow outboard column (switch panel + two doors low, a door above) up to the curved wall.  Photo
# scale on the trolley (ATLAS half-size 0.302 x 0.405 x 1.031, standard dims) puts the trolley top at 1.03, the container row
# 1.06-1.46, the shelf ~1.47 and the photo top at ~1.8 = the FCOM height.  Positions ESTIMATED from the photo (oblique view).
GALLEY = dict(y0=13.340, y1=13.845, bl_in=-0.020, top=1.790, wall_gap=0.012)
# face layout: o = distance OUTBOARD of the galley inboard face (BL = bl_in - o); z above the carpet
GALLEY_FACE = dict(
    bays=[(0.025, 0.337), (0.355, 0.667)],        # trolley bays (2 x 0.312 = ATLAS half-size 0.302 + 10 mm)
    bay_z=(0.0, 1.065), bay_depth=0.425,          # bays open to the floor, depth for a 0.405 trolley
    rail_z=(1.065, 1.105),                        # latch rail with the red turn latches (2 per bay, photo)
    cont_z=(1.105, 1.485), cont_depth=0.420,      # container compartments (one container per bay, photo)
    shelf_z=(1.485, 1.505), shelf_proud=0.012,
    bev=(0.025, 0.380, 1.505, 1.700, 0.200),      # beverage recess o0, o1, z0, z1, depth - two taps (photo); top kept 6 cm
                                                  # under the ceiling curve
    taps_o=(0.125, 0.300), tap_z=1.640,
    phone=(0.420, 0.667, 1.505, 1.765), handset_o=0.470, handset_z=1.550,   # handset kept under the curved top (ceiling)
    col_o=0.685,                                  # outboard column from here to the curved wall
    col_parts=[('cb', 0.930, 1.040), ('door', 0.520, 0.900), ('door', 0.040, 0.480), ('door', 1.115, 1.475)])
TROLLEY = dict(w=0.302, d=0.405, h=1.031, wheel_r=0.035, face_in=0.008)   # ATLAS half-size (standard dims)
CONTAINER = dict(w=0.280, h=0.370, d=0.400)                              # fills the compartment (photo) - ESTIMATED
# lavatory [PLAN] (eq10_plan.png re-measured at 4x, 2026-10-06): forward face y 1911 px = STA 14.516 (modelled 14.50); inboard
# face x 1398.5 px = BL -0.020 (in line with the galley and the RH seat aisle edges); AFT wall y 2040 px = STA 15.40 - the plan
# steps the rear partition 0.09 m aft behind the lavatory (the LH part of the partition is at 15.3155); toilet compartment: inner
# wall at x 1490 px = BL -0.626 from the forward wall back to y 2004 px = STA 15.155, toilet seat outline 1486-1552 / 1932-1985 px
# (centre BL -0.82, STA 14.845, 0.44 x 0.36); vanity across the aft end from the inboard wall to the toilet wall, front edge
# y 2002 px = STA 15.14, basin 'D' 1418-1468 / 2002-2035 px (centre BL -0.315).  Door on the forward face (iso), folding (E&F).
# Fold direction (into the lavatory) and the leaf split INFERRED.  Wall thickness, heights ESTIMATED.
LAV = dict(y0=14.500, y1=15.400, bl_in=-0.020, wall_t=0.025, gap=0.012,
           door=dict(x_in=-0.060, x_out=-0.540, h=1.620, sill=0.012, t=0.022, open_deg=80.0),   # h: 3 cm under the lav ceiling at the outboard jamb
           toilet_wall=-0.626, toilet_y1=15.155, toilet_h=0.400,
           seat=dict(c=(-0.800, 14.845), a=0.200, b=0.170),
           vanity=dict(y0=15.140, h=0.860, basin=(-0.315, 15.250, 0.160, 0.095, 0.140)),
           mirror=dict(x=(-0.080, -0.580), z=(1.000, 1.550)),
           vent=dict(y=(14.560, 14.800), z=(0.050, 0.170)))
# entrance bulkhead ([PLAN] 'BULKHEAD' just aft of the passenger door, y 655-690 px = STA 5.90-6.14, LH wall -> BL ~0.5).
# the author's photo "fwd_rh_seats.jpg": a full-height blue-upholstered panel with a light edge trim on its inboard edge seen in the
# left foreground (consistent).  Height: full height INFERRED (photo shows it above the frame top).
BULKHEAD_L = dict(y=6.000, t=0.030, bl_in=0.500, trim_w=0.030, blue_top=1.376)   # blue to the LH bin bottom line (photo 'cockpit_doorway': dark panel below, light above) - ESTIMATED
# forward partition, cabin side, RH of the cockpit doorway (photos "cockpit_doorway.jpg" + "fwd_rh_seats.jpg"): a white face
# ~0.2 m wide next to the doorway with a louvred grille at the bottom and a small monitor near the top, then a dark-blue
# upholstered panel behind the first RH row.  Sizes ESTIMATED from the photos.
PART_RH = dict(white=(-0.310, -0.510), grille=(-0.335, -0.485, 0.050, 0.320), monitor=(-0.365, -0.465, 1.470, 1.560),
               blue=(-0.520, 0.300, 1.420))
# cockpit doorway: the photo shows the opening running up to the cabin ceiling (no header) -> cutter top above the lining
FWD_DOOR_TOP = 1.95       # above the carpet (ceiling 1.835 at the centreline) - the opening's top is the ceiling arc
