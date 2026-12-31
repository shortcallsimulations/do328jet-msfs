# DO328JET  -  main entrance door (pax/crew door, LH, Type II) detail data (v1, 2026-10-05).  Pure python; exec'd by build_door.py.
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.  The door object itself (DOOR_Main_L, skin plate) is baked by
# build_cuts.py from DOORS['DOOR_Main_L'] = rrect(5.480, 2.590, 0.760, 1.720, r 0.10); origin on the sill hinge line.
# Sources:
#   TMJ-Doors (ch. 52) Fig. 1/3 (photos), Fig. 4 "Pax Door Operation" (inboard elevation + Section A-A: external handle 12 low
#     on the door near its FORWARD edge, internal handle 1 at the top-forward corner, main hinge 17 at the sill), Fig. 6
#     "Pax Door Stair Case" (open side view with a 1.75 m figure, view from inside, closed section); text p6/p10: plug door,
#     main hinge at the bottom of the doorframe, 2 gas springs, each step with a step light and anti-slip surface, two middle
#     steps with removable inserts, bottom FLIP step, viewing device (40 deg down); p9: 12 adjustable doorstops + 4 roller stops.
#   FCOM Doors p10 (open door with stairs and both handrails; view from inside), p14 (external handle: PUSH end, LOCKED /
#     OPEN / UNLOCKED placard, lock symbol on the lever).
#   Photos: "Door open.jpg" (Sun-Air BA, LH, open), "air stair.jpg" (Key Lime Air, open, looking aft): 4 box steps + flip step,
#     a step light in each of the 4 risers, dark anti-slip treads, yellow/black nose strip on the flip step, white side plates,
#     red/white internal handle with a white disc housing at the far end of the open door, two handrails (forward: inverted-U
#     loop; aft: long diagonal rail with a post and a strut); "7134611.jpg" (ADAC D-BADC, closed): flush external handle
#     ~0.45 m above the door bottom, PUSH end forward, ~0.30 m long, black dot ~0.12 m above it.
# Everything not measured is marked INFERRED / ESTIMATED.

DOOR = dict(cs=5.480, cw=2.590, w=0.760, h=1.720, r=0.10)          # build_cuts.py (DOOR_Main_L)
GAP = 0.005                                                        # build_cuts.py
HINGE_WL = DOOR['cw']-DOOR['h']/2                                  # 1.730: door bottom edge on the outer skin = hinge line
GROUND_WL = 0.570                                                  # static ground line (ref.md open item 1)
OPEN_DEG = 130.0          # INFERRED: pure rotation about the sill line that puts the door "rocker" 0.17 m and its far end
                          # 0.20 m above the ground, as drawn in TMJ Fig. 6 (scaled 290 px/m on the 1.75 m figure).  The real
                          # door hangs from swinging links (plug action) - the sim animation is a single rotation.
# --- door structure (closed pose, measured inward along the skin normal) ---
DOOR_DEPTH = 0.090        # ESTIMATED from TMJ Fig. 4 Section A-A (inner frame depth ~ 1/20 of the door height)
WEB_T = 0.004
STOPS_PER_EDGE = 6        # TMJ: 12 adjustable doorstops (+ 4 roller stops) - split 6/6 fwd/aft, even spacing INFERRED
ROLLERS_WL = (0.45, 1.27) # roller stops: 2 per long edge, heights above the door bottom INFERRED
# --- exterior handle (closed pose, on the skin) ---  ADAC photo (70 px/m) + TMJ Fig. 4 item 12 agree:
# ADAC crop scale 362 px/m on the door height; TMJ Fig. 4 reads pivot 0.285 aft of the fwd edge, lever ~0.30, 0.44 up.
HANDLE = dict(pivot_sta=DOOR['cs']-DOOR['w']/2+0.27,               # PUSH end / pivot ~0.27 aft of the door's forward edge
              wl=HINGE_WL+0.44,                                     # 0.44 above the door bottom
              length=0.27, width=0.045, recess_w=0.075, recess_l=0.33,
              lock_frac=0.53,                                       # lock symbol on the lever (FCOM p14), 53 % from the PUSH end
              dot_dsta=0.11, dot_dwl=0.25)                          # black dot above the handle (ADAC) - identity UNCLEAR
# --- stairs, OPEN pose (d = distance outboard of the hinge line, WL absolute) ---
# 4 box steps + flip step (photos, FCOM p10).  Riser height: the TMJ Fig. 6 figure stands on the flip step ~0.28 m above
# the ground; with the sill at 1.73 and the flip step 0.35 up, the five drops sill -> flip are 0.162 (drawing reads 0.15-0.18).  Tread depth 0.285
# (drawing 0.29); widths: stairs 0.44 between the side plates (v1.2, 2026-10-07: TMJ Fig. 6 'view from inside' 114 px on the
# 0.76 m door = 257 px/m -> 0.44; FCOM p10 'view from inside' 160 px at 375 px/m -> 0.43; was 0.46).
FLIP_ABOVE_GROUND = 0.35  # TMJ Fig. 6 figure stands ~0.28 m up; raised to 0.35 so the flip step clears the open door's far end
RISER = (HINGE_WL-(GROUND_WL+FLIP_ABOVE_GROUND))/5.0
TREAD_D = 0.285
D0 = 0.170                                                          # back edge of the top tread (T1) outboard of the hinge (clears the door's lower inner structure in the open pose)
STEPS = [dict(z=HINGE_WL-RISER*(k+1), d0=D0+TREAD_D*k, d1=D0+TREAD_D*(k+1)) for k in range(4)]
FLIP = dict(z=HINGE_WL-RISER*5, d0=D0+TREAD_D*4+0.010, d1=D0+TREAD_D*4+0.330,
            pivot_d=D0+TREAD_D*4+0.030,   # fold axis just outboard of the T4 nose
            half_w=0.210,                # v1.2: fits between the folded handrails (on the side-plate lines, inner edges +-0.216); was 0.24
            stow_deg=-90.0)              # stowed: folded up against the T4 riser - INFERRED (TMJ: 'the folding step allows the
                                         # flip step to be stowed'; the stowed drawings show it at the top end of the stair stack)
STAIR_W = 0.44
STAIR_Y = (DOOR['cs']-STAIR_W/2, DOOR['cs']+STAIR_W/2)
SIDE_T = 0.014
TREAD_T = 0.028
RISER_T = 0.012
LIGHT = dict(w=0.075, h=0.022, proud=0.004)                         # step light lens in each of the 4 risers (photos)
# --- STOWED pose (door closed): TMJ Fig. 6 'view from inside' + closed section, FCOM p10 'view from inside' ---
# The stairs are rigid with the door: in the closed pose the open-pose step profile nests in the door's curvature, and the
# treads land where both inside views draw the step panels (heights above the door bottom along the chord: drawing
# 0.11-0.48 / 0.51-0.73 / 0.84-1.08 / 1.18-1.51 vs model T1 0.22-0.45, T2 0.55-0.78, T3 0.87-1.11, T4 1.20-1.44; the two
# middle panels carry the 'removable step inserts').  Handrails fold flat along the stair sides: two straight tubes ON the
# side-plate lines (v1.2: TMJ Fig. 6 inside view rail feet 120 px apart = 0.467 m, FCOM p10 173 px = 0.461 m; v1.1 had 0.54,
# outboard of the plates), parallel to the door chord, the most inboard element of the stack (closed section, item 2), running
# from ~0.18 to ~1.50 above the door bottom.  Viewing-device housing: the keyhole shape at the top centre of both inside views.
RAIL_STOW = dict(sta=(DOOR['cs']-0.232, DOOR['cs']+0.232), s0=0.18, s1=1.50, extra_in=0.02)
VIEWER = dict(up=1.53, w=0.07, h=0.11, depth=0.035)    # top-centre housing on the door inner face (identity per TMJ text)
# --- handrails, OPEN pose (d, WL, STA) - shapes from FCOM p10 + photos, positions from TMJ Fig. 6 - INFERRED ---
RAIL_R = 0.016
# v1.2: the rail ends stand RAIL_R + 2 mm off the side-plate faces (their fittings bridge the gap); v1.1 had the tube axis on the face
RAIL_STANDOFF = 0.016+0.002
RAIL_AFT = dict(top=(0.14, 2.40, 5.79), end=(1.22, 1.64, 5.77),     # long diagonal rail (TMJ Fig. 6 item 2)
                post_low=(0.42, 1.58, STAIR_Y[1]+SIDE_T+RAIL_STANDOFF),            # post from the rail top down to the aft side plate
                strut_rail=0.86, strut_low=(0.70, 1.22, STAIR_Y[1]+SIDE_T+RAIL_STANDOFF))
RAIL_FWD = dict(leg_out=(0.58, 1.40, STAIR_Y[0]-SIDE_T-RAIL_STANDOFF), top=(0.20, 2.42, 5.215), leg_in=(0.03, 1.92, 5.215))
# v1.2: the open-shape rails replace the folded ones late in the swing (door at 110 deg; v1.1 swapped at 70 deg) - the rails are
# rigid with the door in the model (the fold linkage is not documented), and at 70-110 deg the open-shape forward loop swept
# through the flight-attendant seat beside the door.  INFERRED timing (FCOM: 'the handrail unfolds while opening').
RAIL_SWAP_DEG = 110.0
# --- internal handle (door inner face, top-forward corner; TMJ Fig. 4 item 1, photo "air stair") ---
IHANDLE = dict(disc_sta=DOOR['cs']-DOOR['w']/2+0.072, disc_up=1.52, disc_r=0.058,   # white disc housing, red stripe
               grip_sta0=DOOR['cs']-DOOR['w']/2+0.018, grip_sta1=DOOR['cs']-DOOR['w']/2+0.112, grip_up=1.36, stand=0.05)
# INFERRED arrangement: the photo shows the disc nearer the door's top end and the grip (pale green, red caps) beside it,
# both FORWARD of the stairs' forward side plate (they must clear the stairs in the open pose)
