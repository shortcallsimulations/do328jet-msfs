# DO328JET  -  exterior detailing data, pass 1 (2026-10-05).  Pure python; exec'd by build_extdet_tail.py (and later passes).
# Frame: X = BL (+ LH), Y = STA, Z = WL, metres.  2-D outlines are (STA, WL) on side views ('L' = seen from the left) or
# (STA, BL) on plan views ('T' from above, 'B' from below); panel_lib projects them onto the skin.
#
# SOURCES (tail pass)
#   [BADA]  "Side Spoilers.jpg" (ADAC D-BADA, LH, 1800 px) and [BADC] "7134611.jpg" (ADAC D-BADC, LH, 1600 px): fin-plane
#           homographies tools/tail/H_bada.npy, H_badc_c.npy (fitted in v12 to the GA fin LE, rudder TE, fin top, cone; rms
#           0.7 px ~ 1 cm on the fin plane).  Panel corners traced on 4-6x zooms in BOTH photos and averaged (agree 1-6 cm).
#   [S-F14] TMJ Structures Fig. 14 (bare fin box, LH): 6 access openings in a row parallel to the LE - matches the 6 fin panels.
#   [S-F15] TMJ Structures Fig. 15 (rudder): 9 = access covers on the rudder's forward part (2,1,2,1,2 from the top).
#   [S-F6]  TMJ Structures 2.2.7 / Fig. 6 (tail cone): front part pip-pinned at FR50, LH access door with an integrated
#           secondary door, bottom door for the pneumatic ground connector, RH APU air entrance with screen, top fairing between
#           rudder and cone (12 quick-release fasteners on the front part + 4 on the rear part).
#   [PNEU]  TMJ Pneumatic p37 photo (HP ground connection, cone underside between the ventral strakes, looking aft).
#   [ICE]   TMJ Ice & Rain Fig. 13: boots on the fin (LOWER FIN, UPPER FIN + tip) and HT (inner / outer section each side).
#   [7439]  "IMG_7439.JPG" (VH-PPJ RH HT from below; planform homography tools/tail/H_7439ht.npy): dark boot band on the LE,
#           4 static wicks on the elevator TE.
# Everything not measured is marked INFERRED / ESTIMATED.

# ------------------------------------------------------------------ fin access panels (LH side; RH side not documented)
# (centre STA, centre WL, width, height, rotation deg (negative = top leaning aft, parallel to the spars)), corner r 0.035
FIN_PANELS = {
    'A': (21.443, 6.716, 0.280, 0.365, -23.0),     # top aft, under the HT root fairing        BADA/BADC agree 1 cm
    'C': (21.176, 6.234, 0.257, 0.360, -20.0),     # aft, below A                               1 cm
    'J': (20.433, 5.942, 0.227, 0.250, -18.0),     # mid forward                                2 cm
    'G': (20.651, 5.198, 0.310, 0.420, -20.0),     # mid aft                                    3 cm
    'I': (19.779, 4.938, 0.255, 0.278, -19.0),     # low forward                                4 cm
    'H': (20.057, 4.182, 0.320, 0.450, -21.0)}     # low aft                                    5 cm
FIN_PANEL_R = 0.035
RUDDER_COVERS = {                                   # on the rudder skin (LH), the two single covers of [S-F15]
    'D': (21.430, 5.966, 0.193, 0.151, -13.0),
    'K': (20.696, 4.381, 0.211, 0.165, -15.0)}
RUDDER_COVER_R = 0.025
# the three PAIRS of covers in [S-F15] sit at the rudder's forward edge in the hinge-fairing steps - not resolved in the
# photos, NOT modelled.  Fin "air deflectors" (TMJ text: 4 on the upper quarter of each fin side, 4 under each HT inner quarter)
# are not visible in any photo - NOT modelled.

# ------------------------------------------------------------------ empennage de-icer boots  [ICE] [7439] [BADC]
# Fin: the dark/silver LE band starts exactly at the dorsal-fin corner and runs up to the HT LE fairing.  v0.68 (dorsal v3,
# tail_dorsal_v3.py): the corner is at STA 19.37 / WL 5.618 (D-BADA + OE-LJR solved photos; was the GA kink 18.47 / 4.46) and the
# chamfer below it carries no boot (TMJ Ice & Rain Fig. 13; D-BADA, D-BADC, OY-NCP, OY-NCM, UP-D3001 photos).  The LOWER / UPPER FIN
# split moves to mid-length (was 5.90, which would leave a 0.28 m lower boot; Fig. 13 draws both about equal) - INFERRED.
FIN_BOOT = dict(z0=5.2527, z_split=6.10, z1=6.95, chord=0.100, gap=0.010)   # chord = extent aft of the LE (side view),
                                                                              # both sides; split LOWER/UPPER FIN INFERRED
                                                                              # (v0.67: z0 4.4575, z_split 5.90)
HT_BOOT = dict(b0=0.27, b_split=1.65, b1=3.30, lower=(0.150, 0.100), upper=(0.100, 0.070), gap=0.010)
# HT: [7439] band edge 0.25 -> 0.14 aft of the LE (planform, oblique view) root -> tip on the lower surface; ends just past the
# tip-curve start.  Upper extent not seen - INFERRED.  Inner/outer split (ISS/OSS) INFERRED at mid-span.
BOOT_PROUD = 0.0022; BOOT_BACK = 0.003

# ------------------------------------------------------------------ static wicks
WICKS_RUDDER = [7.793, 7.600, 7.406]               # WL of the 3 wicks on the rudder TE, horizontal, aft [BADA top 5x zoom]
WICKS_ELEV = [1.891, 2.755, 3.174, 3.337]          # |BL| on each elevator TE [7439]; LH mirrored (INFERRED symmetric)
WICK_L = 0.155

# ------------------------------------------------------------------ tail cone  [S-F6] [BADA] [BADC] [PNEU]
FR50 = 19.902                                      # cone front joint (pip pins)
CONE_JOINT = 21.040                                # front / rear part joint: BADA 21.02-21.05 (~FR52 21.087)
APU_DOOR_L = [(20.197, 3.041), (20.665, 3.032), (20.666, 2.650), (20.021, 2.510)]   # LH APU access door [BADA], +-3 cm
# the photo's lower edge runs along the cone's bottom silhouette (aft-bottom corner read 2.557, below the keel 2.61 there): the
# door wraps under the cone; the side-view outline keeps the aft-bottom corner 4 cm above the keel line - INFERRED
APU_SECDOOR_L = dict(c=(20.402, 2.629), w=0.166, h=0.100, r=0.020)                  # integrated secondary door [BADA]
TOP_FAIRING = dict(y0=20.050, z0=3.390, y1=21.165, z1=3.315)                        # lower edges (side view)
# both ADAC photos put a line 20.05/3.47 -> 21.17/3.38 (agree 3 cm) - that is ON/ABOVE the model's cone crown (3.43 -> 3.35),
# i.e. the fairing's top silhouette under the rudder.  Its STA ends are used; the side edges are placed 3.5 cm below the crown
# (IMG_7437: a joint just under the rudder on the RH side) - INFERRED
TOP_FAIRING_QRF = (6, 2)                           # per side: front part / rear part ([S-F6]: 12 + 4 in total)
HP_DOOR = dict(c=(20.245, 0.0), w=0.230, h=0.210, r=0.020)   # (STA, BL) on the keel, 0.23 long x 0.21 wide - scaled on the
                                                             # 3 in HP connector bore [PNEU], ESTIMATED +-5 cm
HP_GRILLES = [dict(c=(19.700, 0.030), w=0.045, h=0.050, r=0.004), dict(c=(19.700, -0.030), w=0.045, h=0.050, r=0.004)]
APU_INLET_PANEL_R = dict(c=(20.620, 3.000), w=0.430, h=0.290, r=0.020)              # RH, round the APU inlet slot (v8 note)

# =====================================================================================================================
# ANTENNAS (fuselage pass 1)
#   [COMM4] TMJ Communication Fig. 4 "Antenna Locations" (LH side view, scaled 61 px/m, +-0.15 m)
#   [NAV]   TMJ Navigation Fig. 46 (AT-860 ADF: low teardrop housing), Fig. 53 (AT-910 TCAS directional: low elliptical
#           dome; typical bottom omni: small blade), Fig. 69 (AT-300 radio-altimeter antenna: flat plate with 4 screws)
#   (HF wire antenna, FCOM Communications p15: deliberately NOT modelled - the author 2026-10-05)
#   [LS]    "Left Side.jpg" (OE-LJR): full pinhole camera solved on 19 fuselage features (doors, exit, 4 windows, baggage
#           door, nose, tail tip, fin top; rms 2.6 px ~ 5 cm) -> tools/side/cam_ls.json; image points back-projected to BL 0
#   [BADA]  "Side Spoilers.jpg" (D-BADA): same method, rms 3.5 px -> tools/side/cam_bada.json
# Positions: (STA, BL) for 'T'/'B' items; blades: h = height, c = root/tip chord, sweep = LE sweep aft (deg), rake = tilt aft
ANT_TOP = {
    'TCAS_Top':  dict(kind='dome', y=4.980, b=0.0, L=0.200, W=0.240, h=0.035, src="COMM4 4.89 + BADA 4.88; 'top view.png' (camera above "
                      "the nose looking aft): a low oval dome AFT of the roof hatch, front edge ~0.1-0.2 behind it, ~0.24 wide - size ESTIMATED"),
    'ATC_Top':   dict(kind='blade', y=5.620, b=0.0, h=0.065, c=(0.075, 0.040), sweep=25.0, rake=0.0, t=0.012,
                      src="COMM4 5.62 (not resolved in the photos); small transponder blade - size ESTIMATED"),
    'GPS':       dict(kind='dome', y=6.565, b=0.0, L=0.130, W=0.090, h=0.025, src="COMM4 6.57 + LS 6.56 (low bump); size ESTIMATED"),
    'VHF1':      dict(kind='blade', y=11.760, b=0.0, h=0.250, c=(0.160, 0.085), sweep=30.0, rake=0.0, t=0.016, tip_ext=0.070,
                      src="COMM4 11.5 (raked blade with an L-shaped tip); LS 11.82 / BADA 11.70 (base) -> 11.76; height LS 0.24"),
}
ANT_ELT = dict(y=17.430, z=3.625, h=0.180, c=(0.080, 0.045), sweep=15.0, t=0.012,
               src="COMM4 ELT 1 at 17.6; LS 17.42 / BADA 17.44: a blade on the LH side of the dorsal fin near its root, ~0.18 long")
ANT_BOT = {
    'ATC1':      dict(kind='blade', y=4.030, b=0.30, h=0.060, c=(0.075, 0.040), sweep=25.0, rake=0.0, t=0.012,
                      src="COMM4 ATC1/ATC2 4.09; BADA side item at 4.00 ~0.09 above the keel -> a pair at BL +-0.30 (INFERRED)"),
    'ATC2':      dict(kind='blade', y=4.030, b=-0.30, h=0.060, c=(0.075, 0.040), sweep=25.0, rake=0.0, t=0.012, src="see ATC1"),
    'MKR':       dict(kind='dome', y=4.715, b=0.0, L=0.330, W=0.120, h=0.020, src="COMM4 4.40-4.95; LS plate 4.55-4.88"),
    'TCAS_Bot':  dict(kind='blade', y=5.660, b=0.0, h=0.060, c=(0.090, 0.050), sweep=0.0, rake=0.0, t=0.014,
                      src="COMM4 5.08-5.44; LS small stub at 5.66 (6 cm); shape = TMJ Nav Fig. 53 'typical bottom omni'"),
    'DME1':      dict(kind='blade', y=6.060, b=0.0, h=0.200, c=(0.100, 0.050), sweep=30.0, rake=0.0, t=0.014,
                      src="COMM4 ~6.4; LS mast 6.06 (0.23 tall incl. perspective); not on D-BADA"),
    'PLATE_6_9': dict(kind='dome', y=6.860, b=0.0, L=0.360, W=0.120, h=0.015,
                      src="COMM4 DME1/ADF2(opt) plate 6.31-6.86; LS plate 6.68-7.04; BADA item 6.93 - identity UNCLEAR"),
    'ADF1':      dict(kind='tear', y=7.450, b=0.0, L=0.400, W=0.220, h=0.035,
                      src="COMM4 7.01-7.56; LS 7.29-7.65; BADA 7.32-7.51; AT-860 teardrop housing (TMJ Nav Fig. 46)"),
    'VHF2':      dict(kind='blade', y=7.800, b=0.0, h=0.225, c=(0.150, 0.075), sweep=35.0, rake=0.0, t=0.016,
                      src="COMM4 7.80-8.26; LS base 7.80 tip 7.96; BADA base 7.795 tip 7.96 (raked blade)"),
}
ANT_RA = [dict(y=14.330, b=0.0, w=0.110, h=0.090), dict(y=14.530, b=0.0, w=0.110, h=0.090)]   # COMM4 RAD ALT 1 at 14.43; flush
                                                     # Tx + Rx plates (AT-300, TMJ Nav Fig. 69) - fore/aft pair INFERRED

# =====================================================================================================================
# LIGHTS (fuselage pass 1)
#   [L29]  TMJ Lights Fig. 29: landing lights 14LA/24LA in the front faces of the MLG fairings; 2 x 450 W sealed beam; beam axis
#          8 deg down, 2 deg 30 min outward (TMJ overview).  [FFF] "front front front.jpg" (telephoto head-on, camera solved on 8
#          windshield corners + inlets + 6 tyres, rms 1.8 px ~ 1.7 cm; tools/front/cam_fff.json): lit lamps at BL +-1.10, WL 1.54
#          (+-0.02), glare ~0.15 dia (PAR-46 = 0.146 m).  The 'oval lens' on the fairing in side photos is this lamp seen obliquely.
#   [L35]  TMJ Lights 33-59 text: lower anti-collision light "outside lower fuselage centerline, just aft of the main landing gear
#          fairing"; FCOM Lights p8 ~13.6; IMG_7405 (N429FJ from below): lit lamp at the fairing's aft end.  TMJ Fig. 35 schematic
#          scales ~11.9 (under the fairing) - conflicts; FCOM/photo used.
#   [L48]  TMJ Lights Fig. 48: external emergency lights 1LD (LH aft of the pax door), 2LD (RH, forward of the RH exit), 3LD (LH by
#          the Type III exit), 4LD (RH, forward of the service door).  [BADA] camera: 1LD 6.15 / 2.21, 3LD 12.48 / 2.32 (+-4 cm).
LAND_LIGHTS = dict(y=8.770, z=1.590, L=0.500, H=0.160, rim=0.012, dome=0.004)   # flush oval cover on the fairing's forward
# flank, traced in the side view: D-BADA camera (rms 3.5 px) STA 8.52-9.02, WL 1.51-1.67; the head-on photo puts the lit lamp at
# BL +-1.10 / WL 1.54 (glare centre), i.e. the lamp sits in the inboard-lower part of the cover - consistent
LOWER_ACL = dict(y=11.200, b=0.0, base_d=0.130, lens_d=0.100, lens_h=0.055, lens_L=0.150, lens_W=0.066, base_L=0.172, base_W=0.086)
#   v2 (fuselage pass 2): MOVED 13.55 -> 11.20.  TMJ Landing Gear Fig. 49 photos show the beacon on a skin tongue at the edge of
#   the brake-system compartment (keel, aft of the MLG wells); 'bottom gear up' / 'gear tucked' show it just aft of the retracted
#   wheels; TMJ Lights Fig. 35 draws it under the aft half of the MLG fairing.  The FCOM p8 leader (~13.6) and the TMJ text 'just
#   aft of the MLG fairing' are read as 'aft of the gear'.  Lens: elongated (fore-aft) red dome on a chrome base (Fig. 49) - size ESTIMATED
EMERG_LIGHTS = {'1LD': ('L', 6.150, 2.210), '3LD': ('L', 12.480, 2.320),
                '2LD': ('R', 4.789, 1.887), '4LD': ('R', 13.670, 2.310)}     # RH: ext5 R5 + ext6 (2026-10-21) from the RH photos
#   4LD: OY-NCW / N100UJ 13.65-13.685 / 2.31 (was 13.53 / 2.32 inferred).  2LD: ext6 - the RH-only low round fitting below the wing
#   inspection light (was the 'unidentified port' FUS_PortLow_R; identity INFERRED). ext5 R5 had put 2LD at 4.88 / 2.48 = the fitting
#   that is the RH wing inspection light 5LE ('1R door', OY-NCW, N100UJ).
EMERG_D = (0.068, 0.068)                                                    # ext6 R4: no rim, lens 68 mm (photos) - ESTIMATED
#   ext6 R4 (the author: "Flush with the fuselage with no rim"): dark glass lens flush with the skin (+0.3..0.4 mm), 8 screws on 88 mm.
#   build_extdet_fus.py still builds the old proud
#   bezel + dome - run blender/tools/ext5/_ext6_lights.py (run({'items': ['emerg', 'wingR']})) after a build_extdet_fus / nose rebuild.
