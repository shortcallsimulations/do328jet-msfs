# DO328JET - centre pedestal v2 data (cockpit detail pass 4, 2026-10-07).  Read by build_pedestal.py.
# SOURCES
#   [CH-3]  Colour handout 328-300, Centre Pedestal Panel (refdocs\cockpit\ch-03.png, 1653 x 2339): layout of every unit and
#           control, drawn face-on per section (round knobs stay round).  Scale 2411 px/m: the audio panels are 352 px = 146 mm
#           (ARINC / Dzus 5.75 in), the width the UHQ photo gives them at the panel scale (0.146 m).  Centre line x 868.
#   [UHQ]   'ultra high qualiry cockpit.jpg' (N57TT): 3D shapes (levers, knobs, quadrant hump, flap gate, parking brake handle).
#   [CMP]   'cockpit main panel.jpg' (Sony DSC-W380, 328JET in the handout colours and layout): camera solved at scale K
#           (camB.json).
#   [FIT]   PROFILE FIT (tools\uhq\ped_fit*.py): both photo cameras (CMP camB, UHQ camA4) at once - 9 + 12 unit / panel rows
#           on the centre line, the outer edges of the grey rim on both sides every 15 px (49 + 38 rows; width -> depth,
#           handout outline half-width), and 12 quadrant marks seen in both photos (their along-surface position free):
#           rms 3.5 px.  Result: front face 35.8 deg from the panel bottom; quadrant = hump arc R 0.105 about (3.494, 2.161)
#           from -40.7 to +39.4 deg (top WL 2.266 at STA 3.494) + a 39.4 deg plane; aft panels 14.6 deg from (3.654, 2.166).
#           The hump marks sit up to 4 cm off the handout rows (the handout stretches the hump): QMAP below.
#   [RM855] Honeywell A28-1146-121 PRIMUS II radio system pilot's guide: RM-855 RMU (fig. 3-1), AV-850A audio panel (ch. 12).
# Positions in handout px (x, y): u = (HX0 - x) / HPX (BL, + = LH), s = (y - Y_TOP) / HPX (developed along the top surface).
# Everything without a dimensioned source is ESTIMATED.
import math
HPX = 2411.0; HX0 = 868.0
Y_TOP, Y_Q, Y_A, Y_END = 205.0, 905.0, 1550.0, 2085.0          # top edge | front face -> quadrant | quadrant -> aft panels | aft end
PROF = dict(top=(3.190, 2.410), a_front=35.75, R=0.1052, th0=-40.73, a_q=39.35, a_aft=14.65)   # [FIT]: STA/WL of the top edge, deg
STEP_BOX_WL = 2.150                                              # aft (NO STEP) stowage box top: above the pocket (2.14), v1 2.177
# handout row -> fitted row on the quadrant (anchors measured in both photos, piecewise linear) [FIT]
QMAP_L = [(905.0, 905.0), (1130.0, 1031.0), (1197.0, 1093.0), (1322.0, 1271.0), (1380.0, 1334.0), (1550.0, 1550.0)]
QMAP_R = [(905.0, 905.0), (1152.0, 1042.0), (1189.0, 1114.0), (1223.0, 1155.0), (1322.0, 1271.0), (1380.0, 1334.0), (1550.0, 1550.0)]
def qmap(y, side='L'):
    A = QMAP_L if side == 'L' else QMAP_R
    if y <= A[0][0]: return y
    for (a0, b0), (a1, b1) in zip(A[:-1], A[1:]):
        if y <= a1: return b0+(b1-b0)*(y-a0)/(a1-a0)
    return y
FLOOR = 2.040
def half_width(y):
    """pedestal half-width (m) at handout row y (handout outline: 0.225 to y 470, straight taper to 0.152 at y 1250)"""
    if y <= 470: return 0.225
    if y >= 1250: return 0.152
    return 0.225+(0.152-0.225)*(y-470)/(1250-470)
TRIM_R = 0.006                                                   # light grey rounded rim along the top edges (photos)
RIM_OUT = 0.0013                                                 # [FIT] rim outer edge outside the handout outline
# ------------------------------------------------------------------ front face units (x0, x1, y0, y1, proud m)  [CH-3]
# v3 (upper pedestal pass, 2026-10-07): RMUs 113 x 132 mm (photo 'More pedastal' [C]: 0.78 of the audio panel width = RM-855
# 4.5 in; top 7 mm under the audio panel, bottom where the navy cover starts), TEST_L / ENGM_R now sit in recesses under the
# push-to-open covers (COVER below)
# v3.1 (v0.21 bug report, the author: 'all panels on the center pedestal (except the hidden ones) should be flush with the pedestal'): every
# unit face 1.5 mm proud (was 3-12 mm); the RMUs and the CDU sit in holes cut in the pedestal face (their screens are recessed)
UNITS = {'AUDIO_L': (340, 692, 258, 447, 0.0015), 'AUDIO_R': (1045, 1390, 258, 447, 0.0015),
         'CDU': (693, 1043, 258, 710, 0.0020), 'RMU_L': (418, 690, 462, 780, 0.0020), 'RMU_R': (1046, 1318, 462, 780, 0.0020),   # v3.2: 2 mm, no holes
         'SELECT': (693, 1043, 712, 849, 0.0015), 'BLANK_C': (693, 1043, 851, 901, 0.0015)}
# audio panel (AV-850A), positions relative to its handout rect (dx from left, dy from top, px) - v3: re-measured on a 3x crop of
# the handout panel; ST / MKR / MUTE and MIC-MASK are knobs (handout + pilot's guide fig. 12-1), not toggles
AUDIO_PB = [(52.3, 30.3, 'VHF1'), (94.7, 30.3, 'VHF2'), (135.7, 30.3, 'AUX'), (177.0, 30.3, 'HF'), (218.0, 30.3, 'INT'), (259.7, 30.3, 'PA'),
            (302.0, 30.3, 'EMER')]
AUDIO_PB_LBL = 47.0                                             # MIC key legends (dy, below the keys)
AUDIO_BRACKET = dict(y=10.3, tick=23.7, mic=(19.0, 277.0), emer=(285.0, 323.0))   # MICROPHONE / EMER bracket lines (dx range)
AUDIO_VOL1 = [(52.3, 63.7), (94.7, 63.7), (135.7, 63.7), (177.0, 63.7), (218.0, 63.7)]
AUDIO_MICMASK = (300.0, 63.7)
AUDIO_VOL2 = [(51.3, 105.3, 'NAV1'), (93.0, 105.3, 'NAV2'), (133.0, 105.3, 'ADF1'), (174.7, 105.3, 'ADF2'), (216.3, 105.3, 'DME'),
              (258.0, 105.3, 'MLS'), (299.7, 105.3, 'BOTH')]
AUDIO_VOL2_LBL = 88.7
AUDIO_BIG = [(73.0, 150.3, 'SPEAKER'), (278.7, 150.3, 'HEADPHONE')]
AUDIO_BIG_LBL = 173.7
AUDIO_SMALL = [(113.0, 148.7, 'ST', 130.3), (156.3, 152.0, 'MKR', 132.0), (197.0, 150.3, 'MUTE', 132.0)]
AUDIO_SCREWS = [(11.3, 38.7), (11.3, 152.0), (338.0, 38.7), (338.0, 152.0)]
# RMU (RM-855), pilot's guide fig. 3-1 measured as fractions of the bezel (x from the left edge of the width, y from the top of the
# height): chamfered corners, black screen mask, 3 pairs of line keys per side (top pair = swap arrows), 2 x 4 function keys,
# concentric TUNE knob, Honeywell logo, photocell
RMU_FIG = dict(ch_top=0.093, ch_bot=0.080, mask=(0.172, 0.828, 0.088, 0.735), disp=(0.190, 0.810, 0.104, 0.718),
               lk_x=(0.086, 0.914), lk_y=[0.198, 0.276, 0.389, 0.469, 0.584, 0.665], lk=(8.6, 5.0),
               bk_x=[0.210, 0.331, 0.448, 0.566], bk_y=[0.831, 0.928], bk=(10.0, 6.4),
               bk_t=[['SQ', 'DIM', '1/2', 'STO'], ['ID', 'PGE', 'TST', 'DME']],
               tune=(0.770, 0.900, 9.2, 6.0), tune_lbl=(0.770, 0.790), logo=(0.240, 0.033), cell=(0.855, 0.040))
# push-to-open covers over the AUTO SPOIL / ENG VIB test panel (LH) and the ENG MAINT panel (RH) - photos C / D: plain navy
# covers under each RMU between the pedestal rim and the select panel, down to the quadrant hump; the author: "push down on it and it
# pops open"; v3.1 (the author: 'covered panels hinge wrong way, they should hinge upward toward the RTUs') -> hinge at the UPPER (forward)
# edge under the RMU, the cover swings up towards it; the whole cover is the click spot.  Rows / inset / depth ESTIMATED.
COVER = dict(y0=786.0, y1=897.0, inset_mm=13.0, x_in=(690.0, 1046.0), depth=24.0, gap=0.8, thick=3.0, open_deg=100.0)
# CDU (FMS): display, annunciators, line keys, function keys, alpha / numeric keys
# v4.6 (2026-10-16): the CDU geometry is build_cdu.py (CDU4 there); only CDU_ANN and CDU_FN below are still read.  CDU_DISP / CDU_LK_Y /
# CDU_ALPHA / CDU_NUM are the v3.6 layout (kept for reference; v3.6 put X Y Z one column too far left).
CDU_DISP = (39, 302, 42, 232)
# v3.6 (FMS first build, FMZ-2000 POM fig. 3-1 / spec_A rule 5): annunciator DGRAD (was DEGRAD); 4 line keys per side (were 5) at a two-line
# pitch level with screen lines 2.25 / 4.25 / 6.25 / 8.25 of the 9-line raster (CduRenderer: 400 px, 6 px pad, 43.1 px lines over
# CDU_DISP y 42..232) - fig. 3-1 shows them evenly spaced with the 4th key at the prompt line 8; function keys PERF (was PREF);
# alpha row 4 'S T U V W' shifted one key right, DEL / CLR under E / F; numeric rows '. 0' and '- /' (was '+/').
CDU_ANN = ['DSPLY', 'DR', 'DGRAD', 'MSG', 'OFFSET', 'APRCH']
CDU_LK_Y = [42 + (6 + (n - 0.5) * 388 / 9) / 400 * 190 for n in (2.25, 4.25, 6.25, 8.25)]
CDU_FN = ['PERF', 'NAV', 'PREV', 'NEXT', 'FPL', 'PROG', 'DIR']
CDU_ALPHA = ['ABCDEF', 'GHIJKL', 'MNOPQR', ' STUVW', 'XYZ']
CDU_NUM = ['123', '456', '789', '.0', '-/']
CDU_KEY_ID = {'.': 'DOT', '-': 'DASH', '/': 'SLASH'}                 # numeric pad node ids (CKPT_PED_CDU_D<digit> / _DOT / _DASH / _SLASH)
# select panel knobs (MFD1 SG MFD2 / ATT/HDG DAU ADC), test panel, ENG MAINT panel (absolute handout px)
# v3: re-measured on a 3x crop: (x, y knob centre, name, left label, right label); NORM straight up, positions +-45 deg, ticks
SELECT_KNOBS = [(758, 750, 'MFD1', 'PFD1', 'EICAS'), (867, 750, 'SG', '1', '2'), (979, 750, 'MFD2', 'EICAS', 'PFD2'),
                (758, 815, 'ATT/HDG', '1', '2'), (867, 815, 'DAU', '1B', '2B'), (979, 815, 'ADC', '1', '2')]
SELECT_SCREWS = [(707, 750), (707, 815), (1028, 750), (1028, 815)]
TEST_L = [('pbr', 530, 815, 'AUTO SPOIL TEST'), ('pbr', 625, 815, 'TRIM TEST'), ('pbr', 485, 865, 'ENG VIB LH'), ('pbr', 558, 865, 'ENG VIB RH'),
          ('tog', 605, 865, 'MADC 1 SEC DISABLE'), ('tog', 648, 865, 'MADC 2 SEC DISABLE')]
ENGM_R = [('tog', 1087, 841, 'ENG MAINT SEL LH'), ('tog', 1139, 841, 'ENG MAINT SEL RH'), ('tog', 1190, 841, 'ENG SYNC MST SEL'), ('pb', 1243, 810, 'ACTR GO')]
# v3: panel lettering (text, x, y) re-measured on the handout crop
TEST_L_LBL = [('AUTO SPOIL', 497, 791), ('TEST', 497, 799), ('TRIM', 652, 791), ('TEST', 652, 799), ('ENG VIB', 522, 839), ('TEST', 522, 847),
              ('LH', 505, 879), ('RH', 577, 879), ('MADC', 623, 840), ('1', 601, 840), ('2', 645, 840), ('SEC DISABLE', 620, 884)]
ENGM_R_LBL = [('ENG MAINT', 1115, 794), ('SEL', 1115, 802), ('LH', 1089, 815), ('RH', 1142, 815), ('NORM MAINT', 1087, 866), ('NORM MAINT', 1139, 866),
              ('ENG SYNC', 1190, 794), ('MST SEL', 1190, 802), ('LH    RH', 1190, 866), ('TEST', 1283, 801), ('TAB', 1283, 809), ('LOCK', 1283, 817)]
# ------------------------------------------------------------------ quadrant (arc)  [CH-3] [UHQ]
# handout rows (mapped with qmap in the build); NWS / GND SPOIL / ACTIVATED are fitted rows directly
PWR = [('PWR_L', 655.0, 648.0), ('PWR_R', 792.0, 762.0)]          # (name, shaft x, knob centre x): the RH knob sits inboard
PWR_MARK = [('TAKE OFF', 999.0), ('MAX CLIMB', 1130.0), ('MAX CRUISE', 1197.0), ('IDLE', 1322.0), ('CUT OFF', 1380.0)]
PWR_MARK_X = (590.0, 842.0)                                      # LH / RH mark columns
GUST = dict(x=723.0, y_stow=975.0, y_on=1313.0, bar=(647.0, 813.0))
LDG_EMG = dict(x=960.0, y_base=1245.0, box=(865.0, 1058.0, 1017.0, 1087.0))   # v4.5b: in line with NWS HIGH (the author, was x 982)
PBRAKE = dict(x=1127.0, y_rel=1090.0, y_max=1189.0, y_park=1223.0)   # y_rel: fitted row where the stem leaves the slot
# levers [UHQ] [CMP]: radial levers on the quadrant axis.  Knob centre 70 mm above the hump (photo B: knobs above the hump with the
# levers forward; photo A: IDLE knobs over the IDLE / CUT OFF marks): the lever angle for a mark = the mark's own angle + 7 deg.
# The black curved 'arms' along the slots in both photos are raised slot surrounds (fixed), ends measured on photo B (fitted rows).
LEVER = dict(knob_h=0.070, knob_d=38.0, knob_l=44.0, mark_offset=7.0, gust_h=0.040, gust_bar=90.0)
SLOTS = dict(PWR=(925.0, 1400.0), GUST=(925.0, 1300.0), LDG=(925.0, 1140.0))
NWS_HIGH = (960.0, 1276.0); GND_SPOIL = (958.0, 1448.0); ACTIVATED = (1040.0, 1042.0)
FLAPS = dict(rect=(1065.0, 1225.0, 1280.0, 1515.0), x=1145.0, pos=[('0', 1357.0), ('12', 1397.0), ('20', 1439.0), ('32', 1481.0)])
# ------------------------------------------------------------------ aft panels (Dzus panels; x0, x1, y0, y1)  [CH-3]
AFT_PANELS = [('TRIM', 530, 877, 1550, 1817), ('TREND', 530, 877, 1819, 1895), ('TESTAB', 530, 877, 1898, 1979), ('BLANK_L', 530, 877, 1981, 2062),
              ('BLANK_R1', 877, 1225, 1550, 1576), ('BLANK_R2', 877, 1225, 1578, 1666), ('BLANK_R3', 877, 1225, 1668, 1756),
              ('ELT', 877, 1225, 1758, 1895), ('BLANK_R4', 877, 1225, 1898, 2062)]
# v4.5: TREND EXCEED / IMT FDR are large push-buttons (the author, 2026-10-13)
AFT_CTL = [('rock2', 603, 1613, 'AIL TRIM'), ('gpb', 687, 1613, 'STBY AIL'), ('knobt', 580, 1703, 'RUD TRIM'), ('pbs', 581, 1779, 'RUD OFF'),
           ('gpb', 688, 1777, 'STBY ELEV'), ('rock2', 787, 1613, 'STBY AIL TRIM'), ('rock4', 787, 1730, 'STBY ELEV TRIM'),
           ('pbr', 587, 1860, 'TREND EXCEED'), ('pbr', 640, 1860, 'IMT FDR'), ('tog', 695, 1860, 'REFUEL QTY'), ('pbs', 755, 1860, 'GND SPOIL OFF'),
           ('pbs', 809, 1860, 'UNLIMIT'), ('pbs', 725, 1940, 'TEST A'), ('pbs', 790, 1940, 'TEST B'),
           ('gtog', 961, 1820, 'ELT'), ('lamp', 1020, 1782, 'BACK UP'), ('lamp', 1020, 1818, 'EMG'), ('pbs', 1143, 1800, 'PUSHER OFF'),
           ('pbr', 1020, 1853, 'TEST BAT'), ('pbr', 1070, 1853, 'TEST T/O CONF'), ('pbr', 1121, 1853, 'TEST LH STALL'), ('pbr', 1171, 1853, 'TEST WARN RH')]
