# DO328JET  -  FLIGHT COMPARTMENT (cockpit interior) data, v1 "basic cockpit shell" (2026-10-05).  Pure python; exec'd by
# build_cockpit.py.  Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.  Glazing data stays in cockpit_geom.py.
#
# SOURCES
#   [TMJ-F2]  TMJ Furnishing & Equipment Fig. 2 "Flight Compartment" (plan): seats, stowage boxes, pedestal, emergency-equipment
#             (step) stowage box, observer seat, avionic racks, FA seat.  Text: flight compartment = STA 2050 (fwd pressure
#             bulkhead) to STA 4975 (fwd partition).  Scaled 176 px/m along STA (nose tip STA 1.498 and the partition), 174 px/m
#             across (fuselage breadth at STA 4.5-5.3 = 2.40 m).  FCOM E&F p4 is the same plan (D1-AMMX-25-0001-002).
#   [FCOM-E5] FCOM Equipment & Furnishing p5 "Flight Compartment (Sheet 2)": perspective with the overhead CB panel, overhead
#             panel, glareshield, instrument panel, side panels, tiller (LH side panel), control columns, centre pedestal,
#             LH / RH circuit-breaker panels on the side walls.
#   [SEAT]    FCOM p6 / TMJ Fig. 3 pilot seats (angled tracks: back + sideways; vertical / fore-aft / recline / thigh pads, two
#             folding armrests); FCOM p7 / TMJ Fig. 4 observer seat (fwd facing, foldable pan + back, mounted at the LEFT side of
#             the cockpit entrance, blocks the entry when unfolded).
#   [STEP]    TMJ 7.2.x: axe, fire extinguisher and PBE are in the "flight compartment step stowage" (Fig. 31 photo: carpeted step
#             over a box with a fold-down door) = the Emergency Equipment Stowage Box of Fig. 2.
#   [NOSE]    Nose.png (Fuselage Stations): cockpit floor line WL 2.037 from FR1 to FR11 (4.856); lower (cabin) floor line from
#             FR9 (4.136) aft; NLG well hump above the floor between FR1 and FR4.  Calibration checked on the keel (+-0.01 m).
#   [CH-1/2/3] Colour handout 328-300: overhead panel, main instrument panel + glareshield, centre pedestal (2-D layouts).
#             Main panel scaled 886 px/m (ch-02_v.png) from the DU spacing below; pedestal 1050 px/m (lower width = plan 0.34 m).
#   [DU]      the author: Primus 2000 DU-870 CRT, screens 8 x 7 in.  "cockpit main panel.jpg" (Sony DSC-W380, 4.25 mm, panel almost
#             face-on): black screen area aspect 1.14 = 8/7 -> screen 7.0 in wide x 8.0 in tall; bezel 0.195 x 0.257 m;
#             PFD centres BL +-0.534, MFD +-0.310 (all five bezels at one height and one depth).
#   [PHOTO]   "cockpit.jpg": camera solved on the six windshield corners (STA 4.553, WL 3.259, BL 0, 31 deg down, f 630 px on
#             1220 - rms 6 px) - with "cockpit main panel.jpg" this triangulates the panel face (STA 3.15-3.18 bottom-to-top,
#             i.e. ~8 deg tilt), glareshield (FGP 2.78-2.87, lip 2.75 at STA 3.20, coaming 2.92) and pedestal front (3.27, 2.40);
#             photo 1 alone with the handout lengths gives the level pedestal top 2.27 (quadrant 3.52-3.84, aft panels to ~4.08).
#   [TMJ-FC]  TMJ Flight Controls Fig. 9 (rudder pedals hanging from a pivot, crank adjustment), Fig. 17 (square control
#             columns with a curved top and ram's-horn yokes, pivot box at the floor).
# Everything else is INFERRED / ESTIMATED and marked so.

# ------------------------------------------------------------------ compartment, floors
FWD_BULKHEAD = 2.050                 # FR1, TMJ-F2 text
PART_FWD_FACE = 4.9865-0.030         # cabin_geom FWD_PARTITION (aft face) - PARTITION_T -> 4.9565 (TMJ text 4975)
FLOOR_WL = 2.040                     # [NOSE] raised cockpit floor (top of carpet)
FLOOR_T = 0.025
WALK_WL = 1.760                      # [NOSE] lower floor = cabin carpet level, from FR9
WALK = dict(x0=-0.31, x1=0.26, y0=4.120)   # [TMJ-F2] entrance passage between the racks (centre -0.025, 0.57 wide), from the
                                           # step box aft to the partition.  y0 = aft face of the pedestal / step box (plan 4.12)
STEP_BOX = dict(x0=-0.14, x1=0.14, y0=4.120, y1=4.320, top=1.900)   # [TMJ-F2]+[STEP]; height = half the 0.28 step INFERRED
LINER_INSET = 0.070                  # cockpit side/ceiling lining inset from the outer skin (frames + panel) - INFERRED
LINER_T = 0.008
LINER_Y0 = 2.100                     # liner from just aft of FR1
REVEAL_FLARE = 0.025                 # glazing trim flares open by this much at the lining (photo 1: the glass is visible to
                                     # its frame corners) - not on the windshield centre-post edges - INFERRED
# NLG well: bay roof (nlg_geom ROOF) (2.000, 2.140) (2.448, 2.289) (2.900, 2.083) (3.785, 2.096), bay walls BL +-0.335.  The
# roof is 4-6 cm above the Nose.png floor line, so the well is boxed in as a carpeted hump between the pilots' feet, under
# the pedestal (Nose.png draws the forward hump above the floor) - top INFERRED (encloses the retracted gear)
HUMP = dict(x=0.360, pts=[(2.060, 2.200), (2.250, 2.330), (2.650, 2.330), (2.900, 2.115), (3.800, 2.115)], bottom=2.000)
# v1.1: aft part only covers the modelled bay roof (2.083-2.096); the photo-derived pedestal (below) sits at 2.17-2.24 there, so the
# NLG bay roof / retracted drag strut (bbox 2.155) are ~6 cm higher than the Nose.png floor line allows - see the NLG open item

# ------------------------------------------------------------------ main instrument panel  [DU] [CH-2] [PHOTO]
PANEL_P0 = (0.0, 3.167, 2.540)       # centre of the DU row (bezel centre) on the panel face
PANEL_TILT = 8.0                     # deg, top leaning forward ([PHOTO] triangulation 7-10 deg)
PANEL_DEPTH = 0.150                  # panel box depth forward of the face, back face tapered (stays inside the nose skin) - INFERRED
PANEL_T = 0.012
PANEL_TOP_V = 0.194                  # [CH-2] panel top 0.06 above the DU tops (centre hump |u| <= 0.545)
PANEL_BOT_V = -0.148                 # [CH-2] 0.02 below the DU bottoms -> WL 2.393
PANEL_SHOULDER = [(0.545, 0.194), (0.613, 0.137), (0.660, 0.118)]   # [CH-2] top edge stepping down outboard
PANEL_FLAT_U = 0.660                 # flat centre part to |u| 0.66; then the wings
PANEL_WING = dict(angle=40.0, length=0.270, top_v_end=0.040, depth=0.050)       # wings angle aft to the side walls ([PHOTO], [TMJ-F2]
                                                                    # plan line 3.154 -> 3.245) - angle/length INFERRED
DU_BEZEL = (0.195, 0.257)            # w, h  [DU]
DU_SCREEN = (0.1778, 0.2032, 0.015)  # 7.0 x 8.0 in active face, centre 0.015 above the bezel centre (button strip below)
DU_PROUD = 0.024                     # bezel front face proud of the panel face
DU_SCREEN_RECESS = 0.014             # screen apex behind the bezel front face
DU_SAG = 0.004                       # CRT faceplate dome (sagitta at the edges) - INFERRED (CRT look; flat-ish DU-870 tube)
DU_GLASS_GAP = 0.002                 # cover glass in front of the screen apex
DUS = [("PFD_L", 0.534), ("MFD_L", 0.310), ("EICAS", 0.0), ("MFD_R", -0.310), ("PFD_R", -0.534)]
# standby instruments, gear panel, misc (u = BL, v = up along the panel from the DU-row centre)  [CH-2] at 886 px/m
STBY = [("StbyADI", 0.148, 0.073, 0.090), ("StbyAltASI", 0.148, -0.027, 0.090)]
GEAR_PANEL = dict(u0=-0.194, u1=-0.121, v0=-0.123, v1=0.012)
GEAR_LEVER = dict(u=-0.157, v=-0.040, knob_r=0.022, stalk=0.055)     # wheel-shaped knob, lever DOWN
SMALL_UNIT = dict(u0=-0.192, u1=-0.124, v0=0.052, v1=0.128)          # small display unit above the gear lever
ANNUNC = [(-0.126, 0.133, 0.143, 0.179),                               # EICAS-top annunciator strip (u0, u1, v0, v1)
          (0.292, 0.318, 0.142, 0.168), (-0.318, -0.292, 0.142, 0.168)]  # MASTER WARN / CAUT style lights above the MFDs
FUEL_PLACARD = (0.105, 0.209, -0.142, -0.117)

# ------------------------------------------------------------------ glareshield  [CH-2] [PHOTO] [TMJ 2.2.4 GFRP honeycomb]
GLARE = dict(half_span=0.697, flat_u=0.240, sweep_deg=27.0,
             lip_sta=3.200, face_lean=0.035,           # face top 0.035 forward of the lip (FGP 3.159-3.182 triangulated)
             zb_c=2.755, zb_end=2.745, zb_flat_u=0.550, # face bottom (lip)
             zt_c=2.885, zt_end=2.806,                 # face top (handout: 0.108 tall centre, 0.040 at the ends)
             rim_up=0.030, rim_fwd=0.040)              # padded coaming rim above the face top ([PHOTO] coaming 2.917)
FGP = dict(u0=-0.223, u1=0.223, z0=2.786, z1=2.863, proud=0.020)     # flight guidance panel (handout x 600-995)
CHRONO = [(0.353, 0.066), (-0.354, 0.066)]                           # chronometers (u, size), centred on the face height
GLARE_LIGHTS = [(0.28, 2.835), (0.28, 2.800), (-0.28, 2.835), (-0.28, 2.800)]   # small switch/lights beside the FGP

# ------------------------------------------------------------------ centre pedestal  [CH-3] [PHOTO] [TMJ-F2]
PED_PROFILE = [(3.188, 2.400), (3.270, 2.400), (3.500, 2.240), (3.800, 2.170), (4.060, 2.150)]  # (STA, top WL)
# v1.1: photo 2 (camera solved on the 5 DU bezels with the EXIF focal length; pitch 8.2 deg confirmed by the columns' vanishing
# point) + the handout lengths (CDU/RMU face 0.25, strip 0.05, quadrant 0.30) give (3.27, 2.40) -> (3.51, 2.22) -> (3.80, 2.14);
# both photos triangulated gave (3.47, 2.22) / (3.73, 2.13).  Raised ~0.02 as a compromise with photo 1.  Aft panels to the plan end.
PED_WIDTH = [(3.188, 0.245), (3.450, 0.245), (3.600, 0.172), (4.060, 0.172)]    # half-width
PED_S0 = 3.270                       # along-surface s = 0 here (handout top of the CDU/RMU section)
# items on the pedestal surface: (name, u (+LH), s0, s1, half-width, proud)  [CH-3] 1050 px/m, centre x 405, top y 95
PED_ITEMS = [("AudioL", 0.150, 0.024, 0.105, 0.076, 0.004), ("AudioR", -0.150, 0.024, 0.105, 0.076, 0.004),
             ("RMU_L", 0.157, 0.110, 0.238, 0.050, 0.012), ("RMU_R", -0.143, 0.110, 0.238, 0.050, 0.012),
             ("CDU", 0.010, 0.024, 0.248, 0.076, 0.012), ("TestStrip", 0.000, 0.248, 0.300, 0.230, 0.003),
             ("TrimPanel", 0.080, 0.605, 0.700, 0.080, 0.003), ("AftPanels", 0.000, 0.700, 0.820, 0.165, 0.003),
             ("ElevTrimPanel", -0.080, 0.605, 0.700, 0.080, 0.003)]
POWER_LEVERS = [(0.090, 0.505), (0.045, 0.505)]          # (u, s) at IDLE: handout slots x 300-330 / 340-370, IDLE y 625
FLAP_LEVER = (-0.135, 0.516)                             # flaps 0 (UP)
PARK_BRAKE = (-0.130, 0.276, 0.471)                      # long handle lying along the surface
LDG_EMG = (-0.051, 0.37, 0.44, 0.039)                    # emergency gear handle (u, s0, s1, half-width)

# ------------------------------------------------------------------ crew seats  [TMJ-F2] [SEAT]
SEAT_X = 0.500                       # plan: +0.523 / -0.489 -> +-0.50
SEAT = dict(front=3.510, cushion_top=2.320, cushion_d=0.48, cushion_w=0.48, cushion_t=0.090,
            back_base_sta=4.000, back_base_wl=2.300, back_len=0.70, head_len=0.22, recline=14.0, back_t=0.11,
            back_w=0.48, head_w=0.30, arm_wl=2.550, arm_len=0.32, base_w=0.34, base_y=(3.62, 4.06),
            rails=(3.55, 4.30), rail_dx=0.17, rail_splay=0.06)
# cushion top 2.32 (0.28 above the floor) puts the design eye at WL ~3.08 with a 0.76 m seated eye height - INFERRED
EYE = (0.500, 3.940, 3.080)          # design eye point (captain; FO mirrored) - INFERRED, see doc

# ------------------------------------------------------------------ control columns, yokes, rudder pedals  [TMJ-FC] [PHOTO]
COL_X = 0.525                        # photo 2: column / hub at BL ~0.51-0.52; PFD at 0.534
COL = dict(sta=3.390, top=2.420, w=0.075, d=0.090, hub=(3.460, 2.530), hub_r=0.050)   # photo 2: column top 2.40, hub 2.52; photo 1: 2.53-2.59
YOKE = dict(tilt=10.0, r=0.018, horn=[(0.090, 0.000), (0.145, 0.015), (0.170, 0.065), (0.160, 0.120), (0.135, 0.150)])
PEDAL = dict(dx=0.115, pivot=(2.950, 2.420), pad_c=(2.985, 2.190), pad=(0.090, 0.170), tilt=20.0)

# ------------------------------------------------------------------ side consoles, tiller  [TMJ-F2] [FCOM-E5] [PHOTO]
CONSOLE = dict(x_in=0.820, y0=3.320, y1=4.550, top=2.400)   # plan inner edge +-0.82 (2.85-4.55); top: photo 1 2.44, photo 2 2.32
TILLER = dict(x=0.880, y=3.460)                             # LH console, front part - position INFERRED
STOWAGE = dict(y0=3.750, y1=4.110, x_in=0.830, h=0.060)     # [TMJ-F2] Captain / F/O stowage boxes on the aft console, STA 3.75-4.11
                                                            # (plan BL +-0.81..0.98); open-top trays, height INFERRED

# ------------------------------------------------------------------ overhead  [CH-1] [FCOM-E5]
OVERHEAD = dict(half_w=0.400, front_hw=0.140, front_slope=1.082, y0=3.330, y_cb=3.800, y1=3.980, depth=0.050)
# v1.1 (the author's new cockpit photos: 'cockpit mx', 'cockpit with pilots', 'people cockpit 3', 'sitting sideways in cockpit'): the
# overhead is much wider than v1's 0.50 - it fills the roof between the side-window frames (~0.8 m, scaled on the DU spacing in
# 'cockpit mx', +-15 %) and its front runs forward to the windshield top frame, narrowing toward the centre post.  Planform:
# front 0.28 wide at STA 3.33, the sides parallel to the windshield top edges (5 cm aft of the glass, dx/dy 1.082) out to
# BL +-0.40, then straight aft; CB panel to STA 3.98.  ESTIMATED from photos (no dimensions)
COMPASS = (0.0, 3.255, 3.165)        # standby compass on the centre post under the overhead ([PHOTO])

# ------------------------------------------------------------------ racks, observer seat  [TMJ-F2] [SEAT]
RACK_Y = (4.546, 4.952)
RACK_L_X = 0.264; RACK_R_X = -0.310   # inner faces (the entrance passage between them)
OBS_STOWED = dict(x0=0.200, x1=0.258, y0=4.580, y1=4.930, z0=2.100, z1=2.880)
OBS_DEPLOYED = dict(x0=-0.150, x1=0.190, y0=4.550, y1=4.920, pan_wl=2.210, back_y=(4.900, 4.940), back_top=2.900)
