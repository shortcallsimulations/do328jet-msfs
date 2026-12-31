# DO328JET  -  basic cabin framing data (v1, 2026-10-05).  Pure python; exec'd by build_cabin.py.
# Frame: X = BL (+ = aircraft LEFT), Y = STA (m), Z = WL (m).  Everything here is a DIMENSION CHECK shell, not furnishing.
# Sources:
#   * CabinFuse.png = Dornier "Typical Fuselage Cross Section (Rear View)" (ICN D1-A-0610-D0002).  REAR VIEW = looking
#     forward: drawing-left = aircraft LH (confirmed: the single-seat side is drawing-left in Intro p17 and the FCOM puts the
#     single seats LH).  Outer skin 2400 circle on WL 2500; TOP OF CARPET WL 1760; the AISLE CENTRELINE is a separate vertical
#     line 255 mm LH of the fuselage centreline; aisle trough 53 mm deep, symmetric about the aisle CL: top +-275, bottom
#     +-230 (so its RH top edge is 20 mm RH of the fuselage CL and its RH bottom edge 25 mm LH of it - the 20 / 25 mm dims);
#     trough floor -> ceiling 1888 at the fuselage CL and 1863 at the aisle CL (pixel check); inner widths 1825 (floor),
#     2051, 2180 (max); above the carpet: 249 (lower sidewall panel joint), 997 (window centreline tick - the window opening
#     is drawn as the gap in the hatched wall section, 0.79 -> 1.19 above the carpet), 1403 (RH bin lower outboard edge).
#     Overhead stowage: large RH bin (inboard face ~BL 0.04 RH), small LH bin (inboard face BL 0.56 LH) - traced from the
#     drawing at 0.1722 px/mm (circle 416 px = 2400 mm; 1403 dim 241 px), +-1 px = +-6 mm.
#   * Intro p17 (Fairchild "328JET Wide-body Cabin Cross Section"): 1.89 m standing height, 2.18 m width, 1.82 m floor
#     width, 0.46 m aisle, 0.46 m seat cushion width; 2+1 seating.
#   * Equipment & Furnishing (FCOM) p9-10: single seats LH, double seats RH, up to 33 pax; rear-facing FA seat on the
#     forward partition next to the passenger/crew door; overhead bins above the RH seat rows; galley + service door RH aft,
#     lavatory aft, rear partition, baggage compartment behind it; LH pitch 1066 mm between seats 6 and 7 (exit row).
#   * TMJ Structures 2.1/2.2: pressure bulkheads at FR1 and FR45; centre fuselage front FR15 (6411) -> FR22 (9176), middle
#     FR22 -> FR35 (14391), aft (baggage compartment) FR35 -> FR45 (STA 17976.5, AFRP aft pressure bulkhead); floor =
#     CFRP honeycomb panels screwed to the structure.
#   * TCDS exits (clear openings): entrance Type II 1.700 x 0.700, service door 1.250 x 0.508, 2 x Type III 0.916 x 0.508,
#     top hatch 0.494 x 0.522.
#   * Frame stations: Nose.png (FR1-15) and SRM 51-00-00 Fig. 4 (tail_geom.FRAMES, FR15-52B).
FLOOR_WL = 1.760                 # top of carpet (CabinFuse)
FLOOR_T = 0.025                  # panel + carpet thickness - ESTIMATED
AISLE = dict(cbl=0.255, depth=0.053, top=0.275, bot=0.230)   # CabinFuse: aisle CL at BL 255 LH (X+ = LH), trough +-275 / +-230
CEIL_WL = FLOOR_WL-0.053+1.888   # 3.595: trough floor + 1888 at the fuselage CL (CabinFuse); 1863 at the aisle CL
# liner = sidewall/ceiling lining.  Documented half-widths: 0.9125 at the floor, 1.0255 (2051, placed at the 249 mm sidewall
# line - INFERRED), 1.090 max (2180, at the fuselage centre height - INFERRED).  Expressed as a radial inset from the OUTER
# skin (tube: r 1.200 about WL 2.500) so the same law can follow the tapering section aft of STA ~14.4.
LINER_INSET = [(1.760, 0.025), (2.009, 0.0675), (2.500, 0.116), (3.300, 0.112), (3.700, 0.105), (9.0, 0.105)]  # widths 1825/2051/2180, top 1888/1863 (tuned on the STA 9 section)
LINER_T = 0.008
SKIN_T = 0.020                   # FUS_Body Solidify (inward)
FRAME_DEPTH = 0.065              # radial (behind the liner) - ESTIMATED (Z-frame ~75 mm, drawing band ~80-110 incl. lining)
FRAME_W = 0.022                  # axial
BEAM_DEPTH, BEAM_W = 0.120, 0.030  # under-floor cross beams at the frames - ESTIMATED; clears the MLG bay roof WL 1.575
# stations
FR = {'12': 5.080, '13': 5.468, '14': 5.856, '14A': 6.016}                 # Nose.png
FR45 = 17.9765                                                             # TMJ Structures 2.2.5 (SRM sheet 4 had 18.065)
# Partitions from Intro p17 / Cabin.jpg (Fairchild "328JET wide-body cabin" plan): passenger compartment 406.7 in = 10.329 m,
# baggage compartment 104.7 in = 2.661 m, measured from the rear (pressure) bulkhead.  With FR45 at 17.9765:
# rear partition 15.3155, forward partition (flight-deck wall, FA seat on it) 4.9865.  The plan itself, scaled on the five
# doors (98 px/m, +-5 cm), reads 15.29 / 4.99 / bulkhead 18.01 - consistent.  (v1 had 5.080 = FR12 INFERRED and 15.30.)
# The planes below are the passenger-compartment faces of the partitions.
FWD_PARTITION = 4.9865
AFT_PARTITION = 15.3155
PARTITION_T = 0.030              # ESTIMATED
FWD_DOOR = dict(cbl=-0.025, w=0.570, h=1.950)   # v1.2 (2026-10-06): h 1.75 -> 1.95 = cut through to the ceiling (the author's photo
                                                 # 'cockpit_doorway.jpg': the opening runs up to the ceiling arc, no header)   # v1.1 (cockpit pass): flight-compartment entrance between the avionic racks
                                                 # (TMJ Furnishing Fig. 2 plan: passage BL -0.31..+0.26; the author's 'looking forward'
                                                 # photo: door at the end of the aisle, near the centre).  Height 1.75 INFERRED
AISLE_Y = (FWD_PARTITION, AFT_PARTITION)
# overhead stowage, traced from CabinFuse (X, height above the carpet).  Open profiles from the top (where the face meets the
# lining) down the inboard face and along the bottom to the lining; build_cabin closes them along the local lining arc.
BIN_R_PROF = [(-0.035, 1.777), (-0.035, 1.754), (-0.041, 1.684), (-0.052, 1.638), (-0.064, 1.591), (-0.075, 1.568),
              (-0.090, 1.545), (-0.107, 1.522), (-0.136, 1.499), (-0.197, 1.478), (-0.290, 1.464), (-0.429, 1.446),
              (-0.568, 1.426), (-0.707, 1.405), (-0.754, 1.403), (-0.95, 1.403)]   # outboard lower edge = the 1403 dim
BIN_L_PROF = [(0.563, 1.690), (0.563, 1.632), (0.563, 1.580), (0.566, 1.530), (0.572, 1.490), (0.581, 1.458), (0.590, 1.440),
              (0.607, 1.423), (0.645, 1.405), (0.700, 1.397), (0.743, 1.388), (0.790, 1.376), (0.95, 1.376)]
BIN_R = dict(y0=5.75, y1=13.30)   # STA extents: FCOM layout first/last RH seat rows - ESTIMATED
BIN_L = dict(y0=6.35, y1=15.25)   # LH seat rows run further aft (galley + lavatory are RH aft) - ESTIMATED
# openings in the liner (clear sizes where the TCDS gives them; else the skin cut-out) - (cSTA, cWL, w, h, r)
LINER_DOORS = {
    'L': [(5.480, 2.590, 0.700, 1.700, 0.10),       # entrance Type II clear 1.700 x 0.700 (TCDS), on the skin cut-out centre
          (11.962, 2.694, 0.508, 0.916, 0.08)],     # Type III clear 0.916 x 0.508 (TCDS), on the v12.2 hatch centre
    'R': [(5.450, 2.694, 0.508, 0.916, 0.08),
          (14.105, 2.515, 0.508, 1.250, 0.08)],     # service door clear 1.250 x 0.508 (TCDS)
}
LINER_WIN = dict(w=0.29, h=0.44)                     # reveal opening = exterior cut-out (0.25 x 0.40) + 2 cm - ESTIMATED
# dimension-check outcome (v12.2, applied to build_cuts.py with the author's OK): window centreline WL 2.82 (GA side view) ->
#   2.757 (CabinFuse 997 above the carpet); Type III skin cut-out 0.50 x 0.87 @ 2.765 -> 0.56 x 0.97 @ 2.694 (D-BADC photo;
#   TCDS clear 0.916 x 0.508; JAR/CS 25.807 Type III step-up <= 0.508 -> cut-out sill now 0.449 above the carpet).
# exterior window cut-outs (same values as build_cuts.py) - the liner reveals follow them
WIN_WL = 2.757
WIN_L = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.861, 13.982, 14.729]
WIN_R = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.040, 12.861]
# exterior door cut-outs (build_cuts.py) for the frame interruptions: side, (cSTA, cWL, w, h)
DOOR_CUTS = [('L', (5.480, 2.590, 0.760, 1.720)), ('L', (11.962, 2.694, 0.560, 0.970)), ('L', (15.800, 2.675, 0.940, 1.590)),
             ('R', (5.450, 2.694, 0.560, 0.970)), ('R', (14.105, 2.515, 0.640, 1.410))]
def liner_inset(z):
    P = LINER_INSET
    if z <= P[0][0]: return P[0][1]
    for (z0, d0), (z1, d1) in zip(P[:-1], P[1:]):
        if z <= z1: return d0+(d1-d0)*(z-z0)/(z1-z0)
    return P[-1][1]

# ------------------------------------------------------------------ flight attendant seat (v1.2, 2026-10-05)
# TMJ Furnishing 3.2.1.3 / Fig. 9 + FCOM E&F p13: "installed at the forward end of the passenger compartment next to the main
# entrance door; faces aft; headrest; combined safety belt + retractable shoulder harness; folded down from the forward partition
# wall; returns automatically to the folded position".  Fig. 9 (iso): a seat unit standing on the partition's aft face, its
# inboard side straight down to the floor beside the cockpit doorway, the partition continuing outboard of it (placard frame)
# to the lining arc; top housing = attendant panel / O2 drop-out unit ("one drop-out unit with a single mask for the attendant
# in the upper area of the attendant seat", TMJ 7.2.12); stowage below the seat (flashlight, life vest - TMJ 7.2.x).
# Photo "flight attendant and flight deck jumpseat.jpg": beige leather, separate headrest pad, tall back, pan folded up over the
# lower back, harness hanging on the left, stowage box below, the doorway post on its inboard side.
# All dimensions ESTIMATED (Fig. 9 is a perspective sketch without dimensions); heights above the carpet (FLOOR_WL).
FA_SEAT = dict(
    # v1.1 (2026-10-07, the author: "in the photos there is no interference between the jump seat and the railing"): narrower and
    # shallower so the closed door's stair stack (forward stowed rail STA 5.232, side plate 5.246, reaching BL ~0.60-0.65 at seat
    # height) clears both the folded and the deployed seat.  Width from 'cockpit door.jpg' scaled on the 0.57 m doorway (209 px/m at
    # the partition): seat ~0.34-0.36 wide, then a ~0.10 white partition strip to the door - ESTIMATED.  v1: BL 0.29-0.75, 0.10 deep.
    bl0=0.290, bl1=0.650,               # unit inboard / outboard faces (doorway edge BL +0.26 + 30 mm post)
    depth=0.080,                        # unit (back frame) depth aft of the partition aft face
    box_h=0.320, box_depth=0.150,       # stowage box under the pan
    back=(0.45, 1.06, 0.330, 0.060),    # back cushion z0, z1 (above carpet), width, thickness
    head=(1.08, 1.34, 0.260, 0.070),    # headrest pad
    housing=(1.40, 0.120),              # top housing (attendant panel / O2 unit) from 1.40 up to the lining, depth
    pan=dict(hinge_dy=0.070, hinge_z=0.380, depth=0.370, width=0.300, t=0.050, stow_deg=90.0, dx=-0.010,
             taper=dict(inset=0.050, len=0.24)),   # outboard edge set in 50 mm at the hinge end, full width 0.24 forward: the
             # closed door's forward folded handrail (TMJ Fig. 6: innermost element of the stair stack) is at BL 0.61 at pan height
    placard=(0.680, 0.780, 1.10, 1.35),  # frame on the partition outboard of the unit (Fig. 9 rectangle) - identity UNCLEAR
    strap_w=0.045)
