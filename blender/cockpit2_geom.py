# DO328JET - FLIGHT COMPARTMENT PASS 2 (2026-10-06): data.  exec'd by build_cockpit2.py.  Frame X = BL (+ = LH), Y = STA,
# Z = WL (m).  LH values; RH mirrored unless noted.  Cockpit floor (top of carpet) WL 2.040, entrance passage WL 1.760.
# SOURCES
#   [F2]   TMJ Furnishing Fig. 2 (plan): captain / F/O stowage boxes, emergency-equipment stowage box, observer seat, racks.
#   [F3]   TMJ Furnishing Fig. 3 + FCOM E&F p6 (crew seats): angled tracks, sprung thigh pads, tall back with the harness
#          guides at the top, lumbar, recline control, fore/aft, vertical movement, inertia-reel lock, two folding armrests on
#          posts, inertia-reel shoulder harness, life-vest stowage on the back.
#   [F4]   TMJ Furnishing Fig. 4 + FCOM E&F p7/8 (observer seat): forward facing; foldable seat pan + back rest "mounted at the
#          left side of the cockpit entrance"; unfolding: "move the seat pan UP into the lock" (red area on the wall-mounted
#          console concealed by the triangle trigger), "swing the backrest AFTWARD into the lock"; stowing: backrest forward,
#          pan lowered.  Fig. 4: back panel with an inertia reel on top + shoulder strap, pan on a frame with two pin fittings
#          on lanyards.  Photos 'flight attendant and flight deck jumpseat' (back + pan stacked on the LH passage wall) and
#          'cockpit mx' (panel with "WARNING SEAT BACK MUST BE LATCHED..." placard on the LH side of the entrance).
#   [F5]   TMJ Furnishing Fig. 5 (side wall removed / installed, LH): side-wall circuit-breaker panel at the aft end, open
#          document box with dividers below it, cup-holder recess (2 cups) below the side window, an arched niche next to it,
#          console top with the tiller.  FCOM E&F p5: LH / RH CIRCUIT BREAKER PANEL on the side walls.
#   [F30]  TMJ Fig. 30: captain's stowage box with the flashlight in a holder at its front (flashlight placard).
#   [F31]  TMJ Fig. 31: flight-compartment step stowage = box with a fold-down front, fire extinguisher strapped inside, PBE
#          cartons; photo 'flight attendant and flight deck jumpseat': its aft face carries flashlight / extinguisher / axe
#          placards and a round latch.
#   [LG64] TMJ Landing Gear Fig. 64 (photo): steering handle (tiller) on the LH console - round base, curved hand grip, pedal
#          disconnect button; placards on the console; hinged stowage lid with a finger hole aft of it; a small unit with a
#          knob at the console's forward end.
#   [OX]   TMJ Oxygen Fig. 8 / 13: three quick-donning masks with smoke goggles - captain and F/O masks at the side walls
#          outboard of the seats' aft end, observer's mask near the observer seat; mask stowage box photo (mask + harness).
#   [VIS]  FCOM E&F p8: two sun visors per side on the windshield frame, sliding on a perforated rail (trigger) and rotating
#          (knob); photo 'cockpit pilot view': two slotted rails on the post between the windshield and the side window.
#   [PH]   Photos: 'cockpit mx' (pedestal aft box with two NO STEP placards and a document pocket holding manuals + a
#          flashlight), 'n255ds_wide' (RH console aft tray in use, hand microphone with coiled cord on the RH side wall, the
#          pedestal document pocket), the author's video frames 2026-10-06 ('vid_overhead_cb': grille panel with three louvred
#          grilles between the overhead CB panel and the crew hatch, CB panel of 5 rows; 'vid_glareshield' / 'davis_panel_crt':
#          standby compass hanging from the overhead front on the centre post with the deviation-card holder below it).
#   [FC]   TMJ Flight Controls 2.2: "Each rudder pedal assembly is adjustable by turning a crank handle ... located between
#          the associated pedals."
# Sizes without a dimensioned source are ESTIMATED from the photos / figures and marked so in each object's 'detail'.

FL = 2.040; WALK = 1.760

# ------------------------------------------------------------------ side consoles (rebuilt in three sections)
CONSOLE = dict(x_in=0.820, top=2.290, y0=3.320, y1=4.540,
               box_y=(3.750, 4.110),            # [F2] captain / F/O stowage box
               doc_y=(4.110, 4.540),            # [F5] open document box with dividers (aft end, below the CB panel)
               wall=0.012, doc_floor=2.116, tray_floor=2.235, dividers=(4.255, 4.400))
# v3.0 (final panel pass, 2026-10-09): console top WL 2.400 -> 2.290 - the 'NO STORAGE AREA' placard on the console top triangulates to
# BL 0.80-0.82 / STA 3.37-3.39 / WL 2.289 on three photos ('cockpit main panel.jpg' EXIF camera, UHQ, the author's blue wide photo), the AIRFLOW
# face under the wing is ~0.115 m tall (wing bottom WL 2.41 -> 2.29), and the blue photo shows the console top below the seat cushion.
# The built consoles were remapped in place (console_lower.py: z' = FL + (z - FL) x 0.6936, so tray / document-box floors scale with it:
# was doc_floor 2.150, tray_floor 2.320); lid, tiller + placard, flashlight and dividers moved with them.
LID = dict(t=0.010, finger=(0.040, 0.020))       # [LG64] captain's box lid: finger hole near its inboard-aft corner (LH)
FLASHLIGHT = dict(y=3.800, z0=2.165, len=0.165, r=0.019, head_r=0.026)   # [F30] in a clip on the box front (inboard face); v3.0 z0 2.220 -> 2.165
TILLER = dict(x=0.875, y=3.650, base_r=0.042, base_h=0.016, neck=0.070, grip_r=0.016, button_r=0.008)   # [LG64]
# v0.59f (2026-10-11, the author: 'the location of the tiller is currently too far forward'): y 3.470 -> 3.650 - TMJ Furnishing p25 through
# its solved camera (photosolve/tmj) with the document door on the exterior hatch (STA 3.63): the steering axis is ~0.02-0.06 m aft of
# the door centre (3.65-3.69); the UHQ photo through its registered camera gives ~3.58 measured from the panel - ESTIMATED
FWD_UNIT = dict(y=(3.362, 3.418), x=(0.930, 1.020), h=0.045)   # [LG64] small unit with a knob at the console's fwd end (function?);
#   aft of the panel wing (ends STA 3.359) and forward / outboard of the tiller
# ------------------------------------------------------------------ side-wall furnishing  [F5] [OX] [PH]
MASK_NICHE = dict(y=(3.900, 4.100), z=(2.440, 2.705), depth=0.055)   # arched pod below the side window = crew-mask stowage (INFERRED id)
CUPS = dict(y=(4.150, 4.335), z=(2.425, 2.505), depth=0.075, r=0.036)
SW_CB = dict(y=(4.380, 4.535), z=(2.470, 2.930), proud=0.030, cols=4, rows=10)
HAND_MIC = dict(y=3.400, z=2.660)                # [PH] RH only (n255ds_wide); no LH one in any photo -> not modelled   (v1-v2.9; superseded)
# v3.0 (final panel pass, the author: 'In the pic I sent you for the seats I like how the hand mics are out of their bay and clipped into the
# holder. Let's recreate that'): both sides (the tan and navy photos show a mic bay under each wing, the blue wide photo an empty clip on
# each sill).  Spokesman photo: black hand mic (round head with a light face disc and a grille rim, body tapering to the cord exit) hanging
# head-up in a black clip with light-grey spring wings on the side lining just under the window sill, coiled cord down to the mic bay.
# build_handmic.py.  Clip centre on the lining (ray cast outboard at STA / WL), sizes mm - ESTIMATED from the photos.
HAND_MIC2 = dict(y=3.530, z=2.640, zf=2.785, head_r=19.0, head_len=30.0, body_r1=15.5, body_r2=11.5, body_len=78.0, face_r=12.5,
                 clip_w=36.0, clip_h=40.0, clip_off=38.0, cord_r=1.6, coil_r=6.5, turns=34, sag=0.06)
# v0.59h: zf = FINAL WL of the clip centre, both sides; z (panel-frame sampling height) is no longer used - sampling there and lifting by
# the registration put both clips ~8 cm behind the leaning lining.  v0.59h-2 (the author: "The first spot is correct. The clip is on the window
# frame right behind the pillar"): back to the first height (the v3.0 clip centre WL 2.755 final, +30 mm so the clip top meets the side
# window frame's forward-lower corner, ~WL 2.83) and STA 3.470 -> 3.530: the first STA put the clip inside the glareshield ear's aft end
# (to STA 3.505) - now just aft of it, under the side-window reveal (from STA 3.518).
# ------------------------------------------------------------------ crew seats (rebuilt)  [F3]
SEAT = dict(x=0.500, front=3.510, base_v=(0.110, 0.550), base_hw=0.170, base_top=0.200,
            cush=[(0.06, 0.245), (0.48, 0.245), (0.48, 0.300), (0.20, 0.310), (0.06, 0.292)], cush_hw=0.220,
            thigh_hw=(0.015, 0.205), thigh=[(0.00, 0.262), (0.15, 0.262), (0.15, 0.312), (0.03, 0.318), (0.00, 0.300)],
            back_base=(0.480, 0.265), recline=14.0, back_len=0.820, back_t=(0.110, 0.085),
            arm_u=0.275, arm_v=(0.120, 0.440), arm_w=(0.490, 0.530), arm_hw=0.030)
# ------------------------------------------------------------------ observer seat  [F4]
# Everything stays inside the LH rack span STA 4.546-4.952 (inner face BL +0.264); hinge axes 12 mm off the rack face.
OBS = dict(x_wall=0.252, rack_x=0.264,
           pan=dict(y=(4.552, 4.880), w=0.380, t=0.065, hinge_z=2.185),          # deployed top 2.25 = 0.49 above the passage
           back=dict(hinge_y=4.886, w=0.340, h=0.620, t=0.066, z0=2.260),        # stowed: STA 4.546-4.886 (forward to the rack end)
           hinge_plate=dict(z=(2.150, 2.172)),                                    # pan hinge plate on the rack face, below the hinge
           mount=dict(y=(4.888, 4.946), z=(2.120, 2.250), proud=0.022),          # lock console aft of the pan (red area + trigger)
           mask=dict(y=(4.700, 4.820), z=(2.920, 3.060), proud=0.060))          # [OX] observer's mask box (above the back)
# ------------------------------------------------------------------ step stowage  [F31]
STEP = dict(x=(-0.140, 0.140), y=(4.121, 4.320), z0=1.760, top=1.900, wall=0.010, door_t=0.012, open_deg=85.0, latch=0.004)
#   open 85 deg: the folded door + its latch stay above the passage floor
# ------------------------------------------------------------------ pedestal aft box + document pocket  [PH]
PED_AFT = dict(y=(4.030, 4.119), hw=0.170, top=2.175, pocket_y=(4.121, 4.179), pocket_z=(1.915, 2.140))
#   aft face in line with the floor riser (STA 4.12); the pocket hangs on the riser face above the step stowage
# ------------------------------------------------------------------ overhead aft  [PH 'vid_overhead_cb']
GRILLE = dict(y=(3.990, 4.250), hw=0.400, depth=0.030, grilles=[(-0.340, -0.125), (-0.105, 0.105), (0.125, 0.340)], gy=(4.025, 4.215))
CB_ROWS = dict(y=[3.818, 3.848, 3.878, 3.908, 3.938], n=28, x=(-0.345, 0.345), r=0.0065, h=0.012)
# ------------------------------------------------------------------ compass + centre-post placards  [PH]
COMPASS = dict(y=3.285, drop=0.060, r=0.036, d=0.055)
POST_PLACARDS = [(3.150, 0.075, 0.045), (3.060, 0.070, 0.030)]   # (STA on the post, width, height): deviation card, placard
# ------------------------------------------------------------------ sun visors + rails  [VIS]
# Photo 'cockpit pilot view' (crop): perforated rails on the windshield reveal side faces - two in line on the outboard
# (A-post) side, one on the upper centre-post side; t = fraction along the windshield side edge from its bottom.  The visor
# plates themselves are not visible in any photo -> not modelled.
#   Placed on the first post surface seen from the pilot's eye (ESTIMATED head position) just outboard of the visible glass edge.
VISOR = dict(eye=(0.45, 3.95, 3.00), edge_off=0.026, w=0.026, strip_w=0.014, t=0.004, slot=0.008,
             out=[(0.08, 0.45), (0.51, 0.93)], ctr=[(0.55, 0.92)])
# ------------------------------------------------------------------ rudder-pedal adjust cranks  [FC]
CRANK = dict(y=2.995, z=2.375, arm=0.045, knob_r=0.012)
# ------------------------------------------------------------------ galley service door inner lining  [galley photo, film SDROpein]
# Lining panel on the door's inner face (recessed in the opening as in the photo), inside the TCDS clear opening 0.508 x 1.25 so
# it clears the frame while the door moves out 25 mm and up 20 mm; its aft edge stops short of the hinge-arm post on the aft jamb
# (door_anim v1.2).  The bar across the lower third of the door in the photo is the hinge arm (door_anim), not part of the lining.
# Layout from the galley photo + film SDROpein (dy = STA offset from the lining centre, - = forward): hood with a bar under it at
# the top; OFFEN/OPEN placard on the forward side, red arrow pointing up and the handle lever at its base (film: pulled UP to
# open); raised lower box with the two instruction placards and a black grip at its aft end; round placard low.  All ESTIMATED.
SVC_LINING = dict(c=(14.095, 2.515), hw=0.220, hh=0.595, r=0.080, gap=0.003, struct=0.0, rim=0.010, t=0.008,
                  hood=dict(z=(2.945, 3.095), hw=0.205, c=(0.050, 0.024), r=0.065),
                  bar=dict(z=2.915, hw=0.160, c=0.026, r=0.008),
                  box=dict(y=(-0.105, 0.205), z=(2.350, 2.590), c=0.035),
                  knob=dict(dy=0.175, z=(2.592, 2.665), r=0.011, c=0.020),
                  open_pl=dict(dy=-0.175, z=(2.755, 2.815), w=0.070),
                  arrow=dict(dy=-0.175, z=(2.560, 2.735), w=0.010, head=0.034),
                  lever=dict(dy=(-0.200, -0.122), z=2.500, c=0.034, r=0.009),
                  plac=[(-0.015, 0.085, 0.115), (0.095, 0.085, 0.115)], plac_z=2.465,
                  round=dict(dy=-0.065, z=2.180, r=0.030),
                  sign=dict(z=3.300, hw=0.170, hh=0.028, t=0.024))
