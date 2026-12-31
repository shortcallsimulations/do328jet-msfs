# DO328JET - CABIN PASS 2 data (v1, 2026-10-10).  Pure python, exec'd by build_cabin4.py.  Frame: X = BL (+ = LEFT), Y = STA,
# Z = WL; "h" = height above the carpet (WL 1.760).  All values ESTIMATED from photos unless a source is named.
# SOURCES (the author's 'Cabin' folder, 2026-10-10; ref.md item 72):
#   [SA09]  Sun-Air OY-NCO cabin view (aisle, looking forward from beside the LH Type III; RH bin door open)
#   [SITZ]  Sun-Air 'Sitzabstand' (RH double side-on: sidewall bay panels, PSU strip, row placards, seat frame close-up)
#   [DBF]   dbfoto36 cabin (looking aft from the front; PSU signs lit, window bays, ceiling)
#   [LAV]   n429fj-lav, 2551734359 (M. Davis), Sun-Air 27 toilet / 28 sink, images.jpg - lavatory from the door
#   [LOPA]  Dornier 32-pax seat map ('32 seat pitch.png')
#   [CF]    CabinFuse.png (the bin profiles traced in cabin_geom)

# ---------------------------------------------------------------- RH overhead bins [SA09, SITZ; profile CF]
# face (= door outer skin) and bottom (= PSU surface) as (x, h) control points, sampled as a Catmull-Rom spline.  The traced CF profile
# (cabin_geom.BIN_R_PROF) with its kinks smoothed; doors hinge at the top and swing up over the aisle [SA09].
BIN_R = dict(y0=5.750, y1=13.300, n_doors=8, gap=0.004, t_door=0.016, t_floor=0.030, cap_t=0.008,
             hinge=(-0.035, 1.772),                         # hinge line (door top) - 6 cm below the ceiling at the crown
             face=[(-0.035, 1.772), (-0.037, 1.710), (-0.045, 1.655), (-0.060, 1.603), (-0.082, 1.557), (-0.112, 1.522),
                   (-0.150, 1.497), (-0.200, 1.481)],       # door: hinge -> lower lip (wraps just under the front edge)
             bottom=[(-0.200, 1.481), (-0.290, 1.465), (-0.430, 1.446), (-0.570, 1.426), (-0.700, 1.408), (-0.800, 1.403)],
             open_deg=100.0,                                 # door open angle (SA09: the open door stands up near the ceiling)
             latch=(0.050, 0.012))                           # latch recess at the door's lower edge: length (STA), height
# LH overhead: a closed hat-rack fairing, no doors [SA09, DBF].  CF face kept; the bottom is RAISED so the outboard lower edge sits
# on top of the LH Type III exit (SA09: the hatch's 'REMOVE COVER AND PULL HANDLE' cover touches it; CF gave 1.376 at the wall, 4 cm
# below the exit's cut-out top 1.419) -> 1.432 at the wall.
BIN_L = dict(y0=6.350, y1=15.250, cap_t=0.008,
             face=[(0.563, 1.690), (0.564, 1.610), (0.568, 1.552), (0.577, 1.512), (0.592, 1.484), (0.615, 1.465)],
             bottom=[(0.615, 1.465), (0.660, 1.450), (0.740, 1.441), (0.840, 1.435), (0.940, 1.432)])
# ---------------------------------------------------------------- PSU strips (per seat row) [SITZ, DBF]
# order fwd -> aft (SITZ, camera facing RH): oxygen-mask door, sign panel (NO SMOKING over FASTEN BELT), reading-light / gasper / call
# unit (centred on the row), speaker grille, blank.  Row reference y_r = seat front + RL_DY (the RL unit over the seated passenger).
PSU = dict(RL_DY=0.300,
           mask=(-0.370, -0.170), sign=(-0.150, -0.090), rl=(-0.060, 0.060), grille=(0.090, 0.230),   # STA ranges about y_r
           R_band=(-0.640, -0.360), L_band=(0.655, 0.855),     # lateral band of the strip (BL)
           R_lens=(-0.430, -0.570), L_lens=(0.720,),          # reading lights: aisle / window seat (RH), single (LH)
           lens_r=0.021, gasper_r=0.016, btn=0.013, call_r=0.009, proud=0.002)
# ---------------------------------------------------------------- cabin lighting strips (emissive)
LIGHT = dict(wash_w=0.022,        # wall-wash lens along the overheads' outboard lower edge [SITZ: warm band at the top of the sidewall]
             cove_h=0.016,        # cove lens along the overheads' inboard top edge (ceiling wash) [SA09, DBF]
             down=dict(w=0.080, l=0.045, every=1.60, bl=0.240))   # small rectangular ceiling downlights [DBF]
# ---------------------------------------------------------------- sidewall [SITZ, DBF]: recessed window-bay panels
SIDE = dict(h_lo=0.300, h_hi_R=1.392, h_hi_L=1.424,   # raised border band (dado line .. just under the overhead)
            t=0.006, gap=0.0008,                      # border shell thickness / gap to the lining (the bays are recessed by t)
            bay_w=0.580, bay_h=(0.420, 1.300), bay_r=0.080, merge_below=0.650,
            joint_w=0.003,                            # panel joint groove at the frame between two bays
            y_L=(6.040, 15.300), y_R=(5.022, 13.330),
            cuts=[('L', 11.675, 12.250, 2.195), ('R', 5.160, 5.740, 2.195)])   # Type III exits: (side, y0, y1, z0 WL) - band removed above z0
# window bezel (deep white reveal from the lining hole to the glass) + rim on the lining
BEZEL = dict(liner=(0.290, 0.440, 0.100),             # lining hole (cabin_geom.LINER_WIN, r 0.10 as build_cabin)
             skin=(0.250, 0.400, 0.090),              # exterior cut-out (cabin_geom note) at the skin's inner face
             rim=(0.370, 0.520, 0.140), rim_proud=0.010, skin_inset=0.022)
SHADE = dict(inset=0.060, t=0.003, margin=0.003, show=0.015, grip=(0.060, 0.012, 0.010))   # cylindrical pull-down shade
PLACARD = dict(w=0.095, h=0.026, t=0.003, h_c=1.345)   # row placard (number + seat letters) under the light strip [SITZ, DBF]
# ---------------------------------------------------------------- ceiling [DBF, SA09]
CEIL = dict(joint_every=0.600, joint_w=0.004, grille=(0.140, 0.060), grille_every=3.20)
# ---------------------------------------------------------------- seats [SITZ close-up, 'dornier-328-interior' grey leather]
SEATC = dict(leather=(0.205, 0.216, 0.231, 1.0), leather_hi=(0.305, 0.314, 0.330, 1.0),   # grey leather (the author: 'Grey leather')
             u_leg=0.100,                    # X-leg under the aisle armrest on BOTH kinds [SITZ: the double's leg is at its aisle end]
             track_t=0.003, track_w=0.032)
# ---------------------------------------------------------------- EXIT signs under the LH fairing [SA09, DBF]: '<EXIT' fwd, 'EXIT>' aft
EXIT_SIGNS = [(11.430, '<'), (12.500, '>')]
