# DO328JET - OVERHEAD PANEL data (v2 = cockpit pass 2, 2026-10-07; pass 1 2026-10-07).  exec()'d by build_overhead.py.
# v2: console hangs BELOW the lining (the author: "the overhead panel as a whole shouldn't be 'sunken in' to the ceiling ... I believe
# the overhead might actually be extruded a bit"); control types corrected from the smartcockpit FCOM sub-panel sheets
# (refdocs\ohfcom\*.png) and the photo 'overhead panel.jpg' (airliners.net, J. Drejing): fire buttons with hinged security
# covers, 3-position TEST toggles, concentric EFIS / INSTRUMENTS dimmers, guarded CAB DUMP / PAX SUPPLY / TRU / DROP-OUT,
# pedestal flood light (the author: the unlabelled unit is the centre-pedestal flood light).
# SOURCE: Dornier 328-300 Training Manual "Colour Handout", Overhead Panel page (Issue 12.00 ETM/X, `refdocs\cockpit\ch-01.png`,
# 1653 x 2339 px).  All positions below are in that image's pixels (x right = towards the F/O = BL-, y down = FORWARD along the
# panel face).  The handout draws every sub-panel outline, its Dzus quarter-turn fasteners (dark 'D' symbol with a slot) and the
# Phillips screws (white disc with a cross) - those are modelled where drawn.
# SCALE: the 28 circuit-breaker columns are 45.52 px apart = 0.75 in (19.05 mm), the usual CB pitch; the left panel column is then
# 5.69 in wide (Dzus-rail standard 5.75 in).  -> 0.4185 mm/px; the whole panel is 1420 px = 0.594 m wide (v1.1 model had 0.80 from
# photos, +-15 %).  The handout's 45-degree forward corners narrow the front to 728 px = 0.305 m (v1.1 photo estimate 0.28).
# Cross-checks: the author's video frames (vid_overhead, vid_overhead_cb), photo 'cockpit_efb_mounts' (2026-10-07): same panel split,
# fasteners on the panel edges, the forward section (ENGINE / lights) on a steeper face than the aft section, long dimmer knobs.
S_PX = 19.05e-3/45.52                     # m per handout px
X_C = 863.0                               # handout x of the aircraft centre line (outline 153..1573)
Y_AFT = 426.0                             # aft edge of the CB panel
Y_FOLD = 1642.0                           # ELECTRIC / ENGINE boundary = fold between the aft face and the steeper forward face
Y_FWD = 2009.0                            # forward edge
OUTLINE = dict(x0=153.0, x1=1573.0)       # full width aft of Y_FOLD; forward of it the corners run in at 45 deg (handout)
FWD_X = (505.0, 1236.0)                   # forward edge between the 45-deg corners
# ------------------------------------------------------------------ sub-panels: id, label, rect (x0, y0, x1, y1), shape
# 'shape': 'rect' or 'trapL'/'trapR' (forward side pieces with the 45-deg outer edge).  Panel joints (light lines in the handout)
# at x 507 / 1238, y 878 (CB panel), 1003 (CVR | OXYGEN), 1060 (FIRE | CALLS), 1143 (CALLS | APU), 1250 (APU | ELECTRIC),
# 1642.  White lines inside a panel (ICE | FUEL at 1297, OXYGEN | ECS at 1117, the red ENGINE border) are printed graphics: the
# fasteners show those are single panels.
PANELS = [
    dict(id='CB',       label='CIRCUIT BREAKERS (5 rows x 28)', rect=(153, 426, 1573, 878)),
    dict(id='ICEFUEL',  label='ICE-PROTECTION / FUEL / HYD PWR', rect=(153, 880, 507, 1642)),
    dict(id='FIRE',     label='FIRE',               rect=(510, 880, 1236, 1059)),
    dict(id='CALLS',    label='CALLS / SELCAL',     rect=(510, 1062, 825, 1142)),
    dict(id='APU',      label='APU',                rect=(510, 1145, 825, 1249)),
    dict(id='PEDFLOOD', label='PEDESTAL FLOOD LIGHT (dimmer knob + eyeball lamp; the author 2026-10-07)', rect=(827, 1062, 920, 1249), mat='M_OH_PanelBlack'),
    dict(id='PRESS',    label='PRESSURIZATION',     rect=(922, 1062, 1236, 1249)),
    dict(id='ELEC',     label='ELECTRIC (DC / AC)', rect=(510, 1252, 1236, 1640)),
    dict(id='CVR',      label='COCKPIT VOICE RECORDER', rect=(1240, 880, 1573, 1001)),
    dict(id='OXYECS',   label='OXYGEN / ECS',       rect=(1240, 1004, 1573, 1640)),
    dict(id='LDIM',     label='INT-LIGHT DIM (L) / WIPER', rect=(153, 1645, 505, 2009), shape='trapL'),
    dict(id='ENGLT',    label='ENGINE / EXT-LIGHTS / INT-LIGHTS / SIGNS', rect=(508, 1645, 1236, 2009)),
    dict(id='RDIM',     label='INT-LIGHT DIM (R) / WIPER', rect=(1238, 1645, 1573, 2009), shape='trapR'),
]
# ------------------------------------------------------------------ fasteners: (x, y, kind) - 'dz' Dzus, 'ph' Phillips, 'sc' small slotted screw
FASTENERS = {
    'ICEFUEL': [(169, 901, 'dz'), (493, 902, 'dz'), (169, 1170, 'dz'), (494, 1170, 'dz'), (169, 1354, 'dz'), (493, 1355, 'dz'),
                (169, 1607, 'dz'), (493, 1609, 'dz')],
    'FIRE':    [(521.2, 912.0, 'dz'), (1223.0, 912.0, 'dz'), (521.2, 1025.0, 'dz'), (1223.0, 1025.0, 'dz'),        # v3: FCOM cargo-fire sheet
                (532.3, 969.3, 'dz'), (1211.0, 969.3, 'dz'), (701.0, 901.5, 'sc'), (890.9, 901.5, 'sc'), (1045.0, 901.5, 'sc'),
                (730.4, 1035.2, 'sc'), (824.6, 1035.2, 'sc'), (1016.3, 1035.2, 'sc')],
    'CALLS':   [(519, 1105, 'dz'), (815, 1087, 'dz')],
    'APU':     [(519, 1171, 'dz'), (519, 1224, 'dz'), (814, 1170, 'dz'), (814, 1223, 'dz')],
    'PRESS':   [(931, 1086, 'dz'), (930, 1221, 'dz'), (1227, 1085, 'dz'), (1227, 1220, 'dz'),
                (947, 1072, 'sc'), (1208, 1072, 'sc'), (1036, 1239, 'sc'), (1125, 1239, 'sc')],   # v3: 1207 -> 1125 (handout)
    'ELEC':    [(518, 1284, 'dz'), (1227, 1284, 'dz'), (518, 1613, 'dz'), (1227, 1613, 'dz')],
    'CVR':     [(1252.5, 901.5, 'ph'), (1558.5, 901.5, 'ph'), (1252.5, 985, 'ph'), (1558.5, 984.5, 'ph')],
    'OXYECS':  [(1249, 1036, 'dz'), (1563, 1038, 'dz'), (1249, 1285, 'dz'), (1561.5, 1286.5, 'dz'), (1249, 1613, 'dz'), (1562, 1615, 'dz')],
    'LDIM':    [(186.5, 1668.5, 'dz')],
    'ENGLT':   [(528.5, 1672.5, 'ph'), (1222.5, 1672.5, 'ph'), (528.5, 1963.5, 'ph'), (1221.5, 1962.5, 'ph')],
    'RDIM':    [(1557.5, 1669.5, 'dz')],
    'CB':      [],     # none drawn (the CB panel frame screws are not shown in the handout)
}
# ------------------------------------------------------------------ controls
# kinds (v2 - every moving part is its own object, origin on its pivot; bezels / nuts / skirts are merged into the panel):
#   pb    switch-light (lens 39 x 36 px in a 52 x 50 px bezel, handout); leg=(upper, lower): both -> two legend halves, upper only ->
#         full-face legend, lower only -> lower half.  The cap pushes in (local -Z); each legend is its own child node (emissive later).
#   pbv   switch-light with the vertical 'OFF' bar (NON-ESS, PACK, BLEED): bar + vertical OFF in a box (mirror=True: OFF on the left)
#   ann   annunciator (same body as pb, not a push button): LOOP FAIL, fuel SOV / X-FEED flow-bar lights, NOT ARM
#   fire  ENG / APU fire push button under a hinged red security cover (FCOM 26 sheet 'Engine fire extinguishing sequence': cover
#         lifted, button pushed -> it stays OUT; handout: red cover with top hinge bar and a lock tongue with a hole)
#   tog   toggle: hex nut + bushing (panel) and lever (object, pivot on the bushing top, rotates about local X; +angle = towards the
#         lower / forward legend).  ex: pos=(upper, mid, lower) labels, rest=deg, small=True, lock=True (lever-lock, long lever)
#   land  LAND light switch: oval plate with three dots (FCOM lights sheet 1) + toggle
#   knob  pointer selector (bar knob with white pointer, FCOM / photo), turns about local Z (+ = counter-clockwise seen from below)
#   knob  ex det=(a-1, a0, a+1): detent angles (deg clockwise from up) of L:var -1 / 0 / +1 (default -45 / 0 / +45; wipers 0..90)
#         skirt=True: bar knob on a round skirt (MAN CAB ALT, TEMP SEL - handout / photo, v3); cont=True: continuous (L:var 0..100,
#         +-135 deg; TEMP SEL COLD..HOT, MAN CAB ALT from the full-CCW AUTO stop through DN to UP, FCOM 'Pressurization Control Panel');
#         arcs=True: blue / red COLD-HOT arcs painted round it
#   knobr round fluted knob (unused since v3)
#   pot   dimmer knob (fluted, skirt); pot2 = concentric dimmer (outer + inner knob: EFIS 1/2, INSTRUMENTS upper - FCOM lights 1/2)
#   hexk  hexagonal dimmer knob (pedestal flood)       flood = eyeball flood lamp (swivels; aimed at the pedestal)
#   rb    round push button (r px, col)    lamp = indicator lamp    jack = headset jack    disp = 7-segment window (w, h px)
#   grd   guarded control: guard=('cross' red cross-bar cage | 'stripe' yellow-black cover), under=('pb', leg) or ('tog', rest),
#         w, h = guard size px; guard hinges at its aft (upper) edge about local X
# legend colours: A amber, W white, G green, R red, B blue (unlit tints now; emissive in the systems pass)
# Each control: (id, kind, x, y, extra dict)
C = {}
FB = 'flowbar'                         # flow-bar legend (one full-face legend node, shape by texture later)
C['ICEFUEL'] = [
    ('DETECTOR_TEST', 'pb', 431, 936.5, dict(leg=('FAIL', 'ICE'), col=('A', 'A'), mom=True)),   # momentary test (FCOM 30)
    ('ENG_AI_LH', 'pb', 235.5, 1021, dict(leg=('', 'ON'))), ('ENG_AI_RH', 'pb', 300.5, 1021, dict(leg=('', 'ON'))),
    ('WSHLD_1', 'pb', 404.5, 1020.5, dict(leg=('FAIL', 'OFF'))), ('WSHLD_2', 'pb', 461, 1020.5, dict(leg=('FAIL', 'OFF'))),
    ('AIRFOIL_LH', 'pb', 236.5, 1109.5, dict(leg=('BARH', 'OFF'))), ('AIRFOIL_RH', 'pb', 300.5, 1109.5, dict(leg=('BARH', 'OFF'))),   # DE-ICE BLEED: bar = SOV open
    ('PROBES_1', 'pb', 404.5, 1108.5, dict(leg=('FAIL', 'OFF'))), ('PROBES_2', 'pb', 461, 1108.5, dict(leg=('FAIL', 'OFF'))),
    ('PROBES_STBY', 'pb', 431, 1172, dict(leg=('FAIL', 'OFF'))),
    ('DEICE_CYCLE', 'knob', 220.5, 1222.5, dict(r=26, pos=('S', 'OFF', 'F'))),
    ('DEICE_SINGLE', 'pb', 318.5, 1225, dict(leg=('', 'ON'), mom=True)),        # ON stays lit until the single cycle completes
    ('HORN_LH', 'pb', 404.5, 1257.5, dict(leg=('FAIL', 'ON'))), ('HORN_RH', 'pb', 461, 1257.5, dict(leg=('FAIL', 'ON'))),
    ('FUEL_SOV_LH', 'ann', 220, 1355.5, dict(leg=('SOV', ''), col=('G', ''))),
    ('FUEL_XFEED', 'ann', 334, 1347, dict(leg=(FB, ''), col=('G', ''), fbw=('OPEN', 'CLOSED'), fb_short=True)),
    ('FUEL_SOV_RH', 'ann', 445, 1355, dict(leg=('SOV', ''), col=('G', ''), mirror=True)),
    ('FUEL_XFEED_SEL', 'knob', 333, 1408, dict(r=24, pos=('LH', 'OFF', 'RH'))),
    ('FUEL_AUTO_LH', 'pb', 220, 1427.5, dict(leg=('FAIL', 'OFF'), outline=False)), ('FUEL_AUTO_RH', 'pb', 445, 1428, dict(leg=('FAIL', 'OFF'), outline=False)),
    ('ELPMP_LH', 'pb', 220, 1481.5, dict(leg=('FAIL', 'ON'), outline=False)), ('JETPMP_LH', 'pb', 290, 1480.5, dict(leg=('FAIL', 'OFF'))),
    ('JETPMP_RH', 'pb', 378, 1480.5, dict(leg=('FAIL', 'OFF'))), ('ELPMP_RH', 'pb', 445, 1481.5, dict(leg=('FAIL', 'ON'), outline=False)),
    ('HYD_SYS_A', 'pb', 215.5, 1583.5, dict(leg=('', 'OFF'))), ('HYD_ALT_BRK', 'pb', 299, 1584, dict(leg=('ALT BRK', ''), col=('W', ''))),
    ('HYD_STBY', 'knob', 386, 1592, dict(r=26, pos=('OFF', 'AUTO', 'CONT'))), ('HYD_SYS_B', 'pb', 453, 1583.5, dict(leg=('', 'OFF'))),
]
# FIRE panel v3 (2026-10-06, the author: "some of the material I gave you has a cargo fire push button in between the APU and RH engine.
# I would like ours to have that installed as well"): layout from the FCOM 'Fire Protection Panel (Cockpit Panel)' sheet with the
# CARGO button (refdocs\ohfcom\fire_p1.png), scaled into the handout's FIRE panel outline (the 3-button handout layout is
# superseded).  Mapping: handout x = 510 + (x_fcom - 20) * 0.3723, y = 880 + (y_fcom - 25) * 0.3768 (FCOM crop 2x of fire_p1).
# fire: button face centre; cover / tongue sized from the same sheet (k_fire).  TEST toggles in narrow vertical oval bezels (FCOM),
# LOOP FAIL = narrow vertical lamp (kind 'loop'), SQUIB buttons with SQUIB (G) / DIS (W) / AGN (G) lamps.
C['FIRE'] = [
    ('FIRE_LH', 'fire', 613.5, 953.5, dict(leg=('ENG', 'LH', 'FIRE'))), ('FIRE_APU', 'fire', 779.9, 953.5, dict(leg=('', 'APU', 'FIRE'))),
    ('FIRE_CARGO', 'fire', 967.2, 953.5, dict(leg=('', 'CARGO', 'FIRE'))), ('FIRE_RH', 'fire', 1132.5, 953.5, dict(leg=('ENG', 'RH', 'FIRE'))),
    ('TEST_LH', 'tog', 701.0, 947.8, dict(pos=('FIRE SQUIB', '', 'FAIL AGN'), rest=0, spring=True, plate='oval')),
    ('TEST_APU', 'tog', 856.2, 947.8, dict(pos=('FIRE SQUIB', '', 'FAIL AGN'), rest=0, spring=True, plate='oval')),
    ('TEST_CARGO', 'tog', 889.7, 947.8, dict(pos=('FIRE SQUIB', '', 'FAIL AGN'), rest=0, spring=True, plate='oval')),
    ('TEST_RH', 'tog', 1045.4, 947.8, dict(pos=('FIRE SQUIB', '', 'FAIL AGN'), rest=0, spring=True, plate='oval')),
    ('SQUIB_LH_BTL1', 'pb', 570.7, 1026.2, dict(squib=True, mom=True)), ('SQUIB_LH_BTL2', 'pb', 656.3, 1026.2, dict(squib=True, mom=True)),
    ('LOOP_LH', 'loop', 701.0, 1027.0, dict()),
    ('SQUIB_APU', 'pb', 779.2, 1026.2, dict(squib=True, mom=True)), ('LOOP_APU', 'loop', 856.2, 1027.0, dict()),
    ('LOOP_CARGO', 'loop', 889.7, 1027.0, dict()), ('SQUIB_CARGO', 'pb', 967.2, 1026.2, dict(squib=True, mom=True)),
    ('LOOP_RH', 'loop', 1043.5, 1027.0, dict()),
    ('SQUIB_RH_BTL1', 'pb', 1085.0, 1026.2, dict(squib=True, mom=True)), ('SQUIB_RH_BTL2', 'pb', 1168.2, 1026.2, dict(squib=True, mom=True)),
]
C['CALLS'] = [
    ('SELCAL', 'pb', 557.5, 1101, dict(leg=('HF', 'VHF2'), mom=True)), ('SELCAL_RESET', 'rb', 613, 1097, dict(r=13, hold=True)),   # SELCAL TEST (FCOM: round TEST button)
    ('CALL_EMG', 'pb', 663.5, 1100.5, dict(leg=('CALL', ''), col=('A', ''), mom=True)), ('CALL_CABIN', 'pb', 719.5, 1100.5, dict(leg=('CALL', ''), mom=True)),
    ('CALL_GND', 'pb', 776.5, 1100.5, dict(leg=('CALL', ''), mom=True)),
]
C['APU'] = [
    ('APU_MASTER', 'pb', 574.5, 1199, dict(leg=('', 'ON'))), ('APU_STOP', 'rb', 667.5, 1198.5, dict(r=14)),
    ('APU_START', 'pb', 758.5, 1199, dict(leg=('READY', 'START'), col=('G', 'W'), mom=True)),   # momentary (FCOM 49)
]
C['PEDFLOOD'] = [
    ('PED_FLOOD_DIM', 'hexk', 868, 1113, dict(r=26, init=0)), ('PED_FLOOD_LAMP', 'flood', 872, 1206, dict(r=30, aim=(0.0, 3.95, 2.30))),
]
C['PRESS'] = [
    ('LAND_ELEV', 'disp', 1074, 1134, dict(w=90, h=36)), ('ELV_SET', 'tog', 1177, 1131, dict(small=True, pos=('+', '', '-'), rest=0, spring=True)),
    ('PRESS_AUTO_MAN', 'pb', 977.5, 1211.5, dict(leg=('', 'MAN'))), ('MAN_CAB_ALT', 'knob', 1079, 1213, dict(r=30, skirt=True, cont=True, init=0, pos=('DN', '', 'UP'))),
    ('CAB_DUMP', 'grd', 1179, 1206, dict(w=50, h=56, guard='cross', under=('pb', ('DUMP', ''), ('A', '')))),
]
C['ELEC'] = [
    ('NONESS_1', 'pbv', 578.5, 1361, dict(leg=('OFF', ''))), ('NONESS_2', 'pbv', 892.5, 1361, dict(leg=('OFF', ''), mirror=True)),
    # amber lights 22PX / 23PX at the ends of the ESSENTIAL bus-bar symbol: lit while the TRU feeds the ESS bus (TMJ 24 9.3.5);
    # positions from the handout dots, r ESTIMATED
    ('ESS_LAMP_A', 'lamp', 688.0, 1359.0, dict(r=4, col='A', lamp='L:DO328_LT_ESS_TRU')),   # v0.22: r 5 -> 4 (the author: 'slightly smaller')
    ('ESS_LAMP_B', 'lamp', 782.5, 1359.0, dict(r=4, col='A', lamp='L:DO328_LT_ESS_TRU')),
    ('DC_VOLT_1', 'disp', 673, 1436, dict(w=80, h=32)), ('DC_VOLT_2', 'disp', 783, 1436, dict(w=80, h=32)),
    ('DC_TIE', 'pb', 732.5, 1487, dict(leg=(FB, ''))),
    ('GEN_LH', 'pb', 567.5, 1582.5, dict(leg=('FAIL', 'OFF'))), ('BAT_1', 'pb', 631.5, 1582.5, dict(leg=('FAIL', 'OFF'))),
    ('EXT_DC', 'pb', 699.5, 1582.5, dict(leg=('AVAIL', 'ON'), col=('G', 'W'))), ('GEN_APU', 'pb', 768.5, 1582.5, dict(leg=('FAIL', 'ON'))),
    ('BAT_2', 'pb', 834.5, 1582.5, dict(leg=('FAIL', 'OFF'))), ('GEN_RH', 'pb', 902.5, 1582.5, dict(leg=('FAIL', 'OFF'))),
    ('ALT_LH', 'pb', 1014.5, 1361, dict(leg=('FAIL', 'OFF'))),
    # TRU v3: striped hood guard (handout shape, oh_geom 'hood' in mm about the toggle): lever OFF = +25 deg (forward) through the keyhole
    ('TRU', 'grd', 1084, 1365, dict(w=50, h=70, guard='stripe', under=('tog', 25), tog=(0.0, 0.0), pos=('2', '1', 'OFF'),
                                    hood=dict(x0=-10.25, x1=10.25, ytop=16.8, ysh=7.0, slot='down', ph=0.72,
                                              low=[(-10.25, -0.84), (-7.4, -9.4), (-6.8, -10.0), (6.8, -10.0), (7.4, -9.4), (10.25, -0.84)]))),
    ('ALT_RH', 'pb', 1157.5, 1361, dict(leg=('FAIL', 'OFF'))), ('AC_TIE', 'pb', 1121.5, 1432, dict(leg=(FB, ''))),
    ('EXT_AC', 'pb', 1005.5, 1461, dict(leg=('AVAIL', 'ON'), col=('G', 'W'))),
    ('INV_1', 'pb', 1004.5, 1582.5, dict(leg=('FAIL', 'OFF'))), ('INV_2', 'pb', 1158.5, 1582.5, dict(leg=('FAIL', 'OFF'))),
]
C['CVR'] = [
    ('CVR_TEST', 'rb', 1287.5, 933.5, dict(r=13, col='green', lit='TEST', hold=True)), ('CVR_HOLD', 'lamp', 1357.5, 933.5, dict(r=8, col='G', lamp='L:DO328_LT_CVR_HOLD')),
    ('CVR_HEADSET', 'jack', 1450.5, 933.5, dict(r=10)), ('CVR_ERASE', 'rb', 1509.5, 934.5, dict(r=13, col='red', hold=True)),
]
C['OXYECS'] = [
    # v0.64 (the author's close-up): cage 21.8 x 23.4 mm like CAB DUMP (w / h 66 px was the outline), no lift tabs, outline round the guard
    ('OXY_PAX_SUPPLY', 'grd', 1303, 1060, dict(w=52, h=56, guard='cross', tabs=False, ol=(12.1, 13.6, -1.7), under=('pb', ('OFF', ''), ('W', '')))),
    ('OXY_DROPOUT', 'grd', 1441, 1058, dict(w=50, h=62, guard='stripe', under=('htog', -25), pos=('AUTO', 'MAN'), tog=(-6.0, -5.9),
                                            hood=dict(x0=-8.6, x1=10.0, ytop=12.1, ysh=3.4, slot='left', r=3.6, ph=0.22,     # v0.64: photo
                                                      low=[(-8.6, -10.0), (-4.4, -11.4), (8.6, -11.4), (10.0, -10.0)]))),
    ('FAN_RECIRC', 'pb', 1305.5, 1204, dict(leg=('', 'OFF'))), ('FAN_EFIS', 'pb', 1373.5, 1204, dict(leg=('FAIL', 'OFF'))),
    ('FAN_AVIONIC', 'pb', 1441.5, 1204, dict(leg=('FAIL', 'OFF'))),
    ('TEMP_CABIN_MAN', 'pb', 1305.5, 1294, dict(leg=('', 'MAN'))), ('FLOW_MODE', 'pb', 1405.5, 1294, dict(leg=('', 'HIGH'), col=('', 'B'))),
    ('TEMP_COCKPIT_MAN', 'pb', 1504.5, 1294, dict(leg=('', 'MAN'))),
    # v0.64b: style='bar' - all-black bar knob with the white index line over the nose (the author's close-up)
    ('TEMP_SEL_CABIN', 'knob', 1300, 1385, dict(r=30, skirt=True, cont=True, arcs=True, style='bar', pos=('COLD', '', 'HOT'))),
    ('TEMP_SEL_COCKPIT', 'knob', 1506, 1385, dict(r=30, skirt=True, cont=True, arcs=True, style='bar', pos=('COLD', '', 'HOT'))),
    ('PACK_LH', 'pbv', 1311.5, 1472, dict(leg=('OFF', ''))), ('PACK_RH', 'pbv', 1496.5, 1472, dict(leg=('OFF', ''))),
    ('XBLEED', 'pb', 1371.5, 1526, dict(leg=(FB, ''), col=('W', ''), fbw=('OPEN', 'CLOSED'), fb_short=True, outline=False)),   # FCOM Pneumatic: horizontal bar = open
    ('BLEED_LH', 'pbv', 1313.5, 1583, dict(leg=('OFF', ''), outline=False)), ('BLEED_EXT', 'pb', 1375.5, 1583, dict(leg=('', 'EXT'), col=('', 'G'), ind=True, dead=True, outline=False)),   # indicator only (FCOM: EXT green = HP ground door open)
    ('BLEED_APU', 'pb', 1436.5, 1583, dict(leg=('AVAIL', 'ON'), col=('G', 'W'), outline=False)), ('BLEED_RH', 'pbv', 1496.5, 1583, dict(leg=('OFF', ''), outline=False)),   # v0.64: one frame (oh_art)
]
C['LDIM'] = [
    ('DIM_EFIS1', 'pot2', 288.5, 1701.5, dict(r=20, init=80)), ('DIM_EICAS', 'pot', 365.5, 1701.5, dict(r=20, init=80)), ('DIM_STBY', 'pot', 444.5, 1701.5, dict(r=20, init=80)),
    ('DIM_FLOOD', 'pot', 444.5, 1776.5, dict(r=20, init=0)), ('EFIS1_PFD_MFD', 'tog', 288, 1766, dict(small=True, pos=('PFD', '', 'MFD'), rest=-20)),
    ('WIPER_L', 'knob', 443.5, 1889.5, dict(r=28, pos=('F', 'S', 'OFF'), init=1, det=(-90, -45, 0))),   # handout detents: OFF up
]
C['ENGLT'] = [
    ('ENG_CONT_LH', 'pb', 688, 1698, dict(leg=('CONT', 'IG1 IG2'), ign=True)), ('ENG_START_LH', 'pb', 780, 1695, dict(leg=('START', ''), mom=True)),
    ('ENG_START_RH', 'pb', 969, 1695, dict(leg=('START', ''), mom=True)), ('ENG_CONT_RH', 'pb', 1057, 1698, dict(leg=('CONT', 'IG1 IG2'), ign=True)),
    ('ENG_MODE_LH', 'knob', 780.5, 1780.5, dict(r=28, pos=('RUN', 'OFF', 'VENT'))), ('ENG_MODE_RH', 'knob', 967.5, 1780.5, dict(r=28, pos=('VENT', 'OFF', 'RUN'))),
    ('LT_ANTICOLL', 'tog', 575, 1886, dict(pos=('ON', '', 'OFF'), rest=20)), ('LT_NAV', 'tog', 649, 1886, dict(pos=('ON', '', 'OFF'), rest=20)),
    ('LT_STROBE', 'tog', 720, 1886, dict(pos=('ON', '', 'OFF'), rest=20)), ('LT_LOGO', 'tog', 792, 1886, dict(pos=('ON', '', 'OFF'), rest=20)),
    ('LT_LAND_LH', 'land', 576.5, 1953.5, dict(pos=('ON', 'OFF', 'RECOG'), rest=0)), ('LT_LAND_RH', 'land', 649.5, 1953.5, dict(pos=('ON', 'OFF', 'RECOG'), rest=0)),
    ('LT_TAXI', 'tog', 721, 1953, dict(pos=('ON', '', 'OFF'), rest=20)), ('LT_WING', 'tog', 794, 1953, dict(pos=('ON', '', 'OFF'), rest=20)),
    ('LT_CKP', 'tog', 978, 1878, dict(pos=('ON', 'OFF', 'TIMER'), rest=0)), ('LT_LAMPTEST', 'rb', 974, 1955, dict(r=15, hold=True)),
    ('LT_ANNUN', 'tog', 898, 1953, dict(pos=('DAY', '', 'NIGHT'), rest=-20)),
    ('SIGN_SEATBELT', 'tog', 1076, 1884, dict(pos=('ON', 'AUTO', 'OFF'), rest=25)), ('SIGN_NOSMOKING', 'tog', 1160, 1884, dict(pos=('ON', 'AUTO', 'OFF'), rest=25)),
    ('EMG_LIGHTS', 'tog', 1074, 1950, dict(lock=True, pos=('ON', 'ARM', 'OFF'), rest=25)),
    ('EMG_NOT_ARM', 'ann', 1163, 1954, dict(leg=('NOT ARM', ''), col=('A', ''))),
]
C['RDIM'] = [
    ('DIM_INSTR_1', 'pot2', 1289.5, 1701.5, dict(r=20, init=60)), ('DIM_INSTR_2', 'pot', 1287.5, 1776.5, dict(r=20, init=60)),
    ('DIM_OVERH', 'pot', 1373.5, 1701.5, dict(r=20, init=60)), ('DIM_EFIS2', 'pot2', 1453.5, 1700.5, dict(r=20, init=80)),
    ('EFIS2_PFD_MFD', 'tog', 1455, 1766, dict(small=True, pos=('PFD', '', 'MFD'), rest=-20)),
    ('WIPER_R', 'knob', 1286.5, 1888.5, dict(r=28, pos=('OFF', 'S', 'F'), init=-1, det=(0, 45, 90))),
]
CONTROLS = C
# ------------------------------------------------------------------ circuit breakers (handout, Hough-detected)
CB_ROWS_Y = [482.9, 563.3, 643.5, 723.6, 803.4]           # rows A..E
CB_X0, CB_PITCH, CB_N = 246.6, 45.52, 28
CB_R = 13.0                                               # collar radius px (5.4 mm)
# collar colour per row (handout ring colour: W white collar, B black) - the same pattern shows in 'vid_overhead_cb'
CB_COLLARS = ['BBBBBBBWBBWWWWWWWWBBBBBBBWWW', 'WBBWBBBBBBBBBBBBBBBBBBBBBBWW', 'BBBBBBBBBBBBBWBBBBBBBBBBWBWW',
              'BBBBBBBBBBBBBBBBBBBBBBBBBBWB', 'BBBBBBBBBBBBWBBBBBBBWBBBBBBB']
CB_STRIPS_Y = [432, 513, 593, 673, 753, 842]              # white label-strip lines (row labels above each row; bus labels at 842)
# ------------------------------------------------------------------ 3-D placement (ESTIMATED: no dimensioned drawing)
# v2 (2026-10-07): the console HANGS BELOW the lining everywhere (pass 1 was recessed into the roof by up to 0.1 m at the forward
# corners - the author: "shouldn't be 'sunken in' to the ceiling ... might actually be extruded a bit").  Photos ('cockpit mx',
# 'sitting sideways in cockpit', 'cockpit pilot 2', 'people cockpit 3'): a box with dark side walls under the light lining, its
# forward edge a little BELOW the windshield top edge, the 45-deg chamfers parallel to the windshield V.
#   aft face  (CB panel .. ELECTRIC / ICE / ECS): plane through the aft edge (STA_AFT) and the fold, both with the side edges
#             PROT_AFT / PROT_FOLD below the lining (the lining drops steeply towards the windshield corners, so the face ends up
#             steeper than in pass 1).
#   forward section (ENGINE / LIGHTS / INT-LIGHT DIM, = the chamfered part): its own plane from the fold to the forward edge at
#             Z_FRONT (photos: ~4 cm below the windshield top edge, WL 3.245).  The roof skin right behind the windshield corners
#             is only ~6 cm above the lining (WL 3.287 at BL 0.30 / STA 3.50), so this section cannot follow the aft face's slope
#             down to a low front edge without breaking out of the roof: it comes out FLATTER than the aft face (solved; reported
#             as beta).  If the chamfer edges would end up less than PROT_FWD below the lining, Z_FRONT is lowered.
#   grille panel (aft of the CB panel to STA 4.25): own plane, aft corners PROT_GRILLE below the lining.
STA_AFT = 3.980
PROT_AFT = 0.022                           # side-wall height at the aft corners of the CB panel
PROT_FOLD = 0.012                          # side-wall height at the fold corners (tightest place)
Z_FRONT = 3.205                            # forward edge of the console face (WL)
PROT_FWD = 0.008                           # minimum wall along the chamfers / forward edge
PROT_GRILLE = 0.012
WALL_T = 0.003                             # console wall thickness; rim RIM proud of the panel faces
RIM = 0.0010
PANEL_T = 0.0032                          # 1/8 in aluminium panels
GAP = 0.0010                              # between adjacent panels
# grille panel aft of the CB panel (the author's video frame 'vid_overhead_cb'): same width as the CB panel, three louvred grilles
GRILLE = dict(y=(3.990, 4.250), hw=0.2965, depth=0.030, grilles=[(-0.282, -0.097), (-0.093, 0.093), (0.097, 0.282)], gy=(4.025, 4.215))   # v2: inside the console walls
# >>> CB GENERATED by sys/cb_gen.py from sys/cb_labels.json - do not edit by hand
# 139 circuit breakers (5 rows x 28, C2 = blank plug), labels / amps / collars as printed on the colour handout overhead page.
C['CB'] = [
    ('CB_A1', 'cb', 246.60, 482.9, {'lab': ('STBY', 'ATT'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A2', 'cb', 292.12, 482.9, {'lab': ('STBY', 'ALT/ASI'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A3', 'cb', 337.64, 482.9, {'lab': ('STBY', 'INST LTS'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A4', 'cb', 383.16, 482.9, {'lab': ('CLOCK', '1'), 'amps': '1', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A5', 'cb', 428.68, 482.9, {'lab': ('EM', 'PWR'), 'amps': '15', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A6', 'cb', 474.20, 482.9, {'lab': ('GCU', '2'), 'amps': '10', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A7', 'cb', 519.72, 482.9, {'lab': ('RMU1', 'PRI(A23)'), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_A8', 'cb', 565.24, 482.9, {'lab': ('DAU', 'CH 1B'), 'amps': '1', 'collar': 'W', 'sect': 'BUS 1'}),
    ('CB_A9', 'cb', 610.76, 482.9, {'lab': ('DAU', 'CH 1A'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A10', 'cb', 656.28, 482.9, {'lab': ('DAU', 'CH 2A'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A11', 'cb', 701.80, 482.9, {'lab': ('PFD', '1'), 'amps': '15', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A12', 'cb', 747.32, 482.9, {'lab': ('MFD', '1'), 'amps': '15', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A13', 'cb', 792.84, 482.9, {'lab': ('EICAS',), 'amps': '15', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A14', 'cb', 838.36, 482.9, {'lab': ('IAC', '1'), 'amps': '10', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A15', 'cb', 883.88, 482.9, {'lab': ('ADC', '1'), 'amps': '1', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A16', 'cb', 929.40, 482.9, {'lab': ('FD/AP& DISP', 'CTL1'), 'amps': '3', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A17', 'cb', 974.92, 482.9, {'lab': ('TONE', 'GEN1'), 'amps': '1', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A18', 'cb', 1020.44, 482.9, {'lab': ('BACK-UP', 'BATT'), 'amps': '15', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A19', 'cb', 1065.96, 482.9, {'lab': ('AOA/STALL', 'WARN LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A20', 'cb', 1111.48, 482.9, {'lab': ('DC TIE', 'IND'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A21', 'cb', 1157.00, 482.9, {'lab': ('TRU',), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A22', 'cb', 1202.52, 482.9, {'lab': ('INV', '1'), 'amps': '15', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A23', 'cb', 1248.04, 482.9, {'lab': ('RMU1', 'AUX(A7)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A24', 'cb', 1293.56, 482.9, {'lab': ('RMU2', 'AUX(U1)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A25', 'cb', 1339.08, 482.9, {'lab': ('AHRS 1', 'AUX(F1)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_A26', 'cb', 1384.60, 482.9, {'lab': ('AHS2', 'AUX(C28)'), 'amps': '5', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_A27', 'cb', 1430.12, 482.9, {'lab': ('PFD', '2'), 'amps': '15', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_A28', 'cb', 1475.64, 482.9, {'lab': ('MFD', '2'), 'amps': '15', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_B1', 'cb', 246.60, 563.3, {'lab': ('COM', '2'), 'amps': '10', 'collar': 'W', 'sect': 'BUS 1'}),
    ('CB_B2', 'cb', 292.12, 563.3, {'lab': ('ADF', '1'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B3', 'cb', 337.64, 563.3, {'lab': ('AUDIO', '3'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B4', 'cb', 383.16, 563.3, {'lab': ('FMS', 'CDU'), 'amps': '5', 'collar': 'W', 'sect': 'BUS 1'}),
    ('CB_B5', 'cb', 428.68, 563.3, {'lab': ('STBY RUD', 'LIMIT(B11)'), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B6', 'cb', 474.20, 563.3, {'lab': ('STBY AIL', 'TRIM(B9)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B7', 'cb', 519.72, 563.3, {'lab': ('STBY ELEV', 'TRIM(B8)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B8', 'cb', 565.24, 563.3, {'lab': ('ELEV', 'TRIM(B7)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_B9', 'cb', 610.76, 563.3, {'lab': ('AIL', 'TRIM(B6)'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B10', 'cb', 656.28, 563.3, {'lab': ('RUDDER', 'TRIM'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B11', 'cb', 701.80, 563.3, {'lab': ('RUDDER', 'LIMIT(B5)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B12', 'cb', 747.32, 563.3, {'lab': ('GND SPOIL', 'A'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B13', 'cb', 792.84, 563.3, {'lab': ('GND SPOIL', 'B'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B14', 'cb', 838.36, 563.3, {'lab': ('FLAPS',), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B15', 'cb', 883.88, 563.3, {'lab': ('HGS', 'OHU'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B16', 'cb', 929.40, 563.3, {'lab': ('HGS', 'HCP'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B17', 'cb', 974.92, 563.3, {'lab': ('HGS', 'COMP'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B18', 'cb', 1020.44, 563.3, {'lab': ('RAD ALT', '1'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B19', 'cb', 1065.96, 563.3, {'lab': ('CLR DLY', 'HEAD'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B20', 'cb', 1111.48, 563.3, {'lab': ('NAV', '1'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B21', 'cb', 1157.00, 563.3, {'lab': ('DME', '1'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B22', 'cb', 1202.52, 563.3, {'lab': ('ATC', '1'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B23', 'cb', 1248.04, 563.3, {'lab': ('COM', '1'), 'amps': '10', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B24', 'cb', 1293.56, 563.3, {'lab': ('PAX', 'BRIEF'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B25', 'cb', 1339.08, 563.3, {'lab': ('PAX', 'ADDRESS'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B26', 'cb', 1384.60, 563.3, {'lab': ('AUDIO', '1'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_B27', 'cb', 1430.12, 563.3, {'lab': ('IAC', '2'), 'amps': '10', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_B28', 'cb', 1475.64, 563.3, {'lab': ('ADC', '2'), 'amps': '1', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_C1', 'cb', 246.60, 643.5, {'lab': ('REFUEL', 'RH'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C2', 'cb', 292.12, 643.5, {'blank': True}),
    ('CB_C3', 'cb', 337.64, 643.5, {'lab': ('NRM A-SKID', 'PRIM(C9)'), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C4', 'cb', 383.16, 643.5, {'lab': ('NWS',), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C5', 'cb', 428.68, 643.5, {'lab': ('AP', 'SERVO'), 'amps': '7.5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C6', 'cb', 474.20, 643.5, {'lab': ('YD', 'SERVO'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C7', 'cb', 519.72, 643.5, {'lab': ('WARN PANEL', 'PRI(C8)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C8', 'cb', 565.24, 643.5, {'lab': ('WARN PANEL', 'AUX(C7)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_C9', 'cb', 610.76, 643.5, {'lab': ('NRM A-SKID', 'PRIM(C3)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C10', 'cb', 656.28, 643.5, {'lab': ('ALTA-SKID', 'SEC(X8)'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C11', 'cb', 701.80, 643.5, {'lab': ('GEAR', 'RETRACT'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C12', 'cb', 747.32, 643.5, {'lab': ('GEAR', 'EXTEND'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C13', 'cb', 792.84, 643.5, {'lab': ('FUEL', 'XFEED LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C14', 'cb', 838.36, 643.5, {'lab': ('ELPMP', 'LH'), 'amps': '25', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_C15', 'cb', 883.88, 643.5, {'lab': ('JETPMP', 'LH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C16', 'cb', 929.40, 643.5, {'lab': ('FUEL SOV', 'LH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C17', 'cb', 974.92, 643.5, {'lab': ('FIRE DET', 'LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C18', 'cb', 1020.44, 643.5, {'lab': ('FIRE BOT', 'LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C19', 'cb', 1065.96, 643.5, {'lab': ('APU FIRE', 'DET'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C20', 'cb', 1111.48, 643.5, {'lab': ('APU FIRE', 'BOT'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C21', 'cb', 1157.00, 643.5, {'lab': ('FIRE DET', 'RH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C22', 'cb', 1202.52, 643.5, {'lab': ('FIRE BOT', 'RH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C23', 'cb', 1248.04, 643.5, {'lab': ('FUEL SOV', 'RH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C24', 'cb', 1293.56, 643.5, {'lab': ('JET PMP', 'RH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C25', 'cb', 1339.08, 643.5, {'lab': ('EL PMP', 'RH'), 'amps': '25', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_C26', 'cb', 1384.60, 643.5, {'lab': ('FUEL', 'XFEED RH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_C27', 'cb', 1430.12, 643.5, {'lab': ('DAU', 'CH 2B'), 'amps': '1', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_C28', 'cb', 1475.64, 643.5, {'lab': ('AHRS 2', 'PRI(A26)'), 'amps': '5', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_D1', 'cb', 246.60, 723.6, {'lab': ('LDG LTS', 'LH1'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D2', 'cb', 292.12, 723.6, {'lab': ('LDG LTS', 'LH2'), 'amps': '20', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D3', 'cb', 337.64, 723.6, {'lab': ('DIMMER', 'AUX(V5)'), 'amps': '15', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D4', 'cb', 383.16, 723.6, {'lab': ('NAV', 'LIGHTS'), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D5', 'cb', 428.68, 723.6, {'lab': ('CAB PRSS', 'PRI(X7)'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D6', 'cb', 474.20, 723.6, {'lab': ('TTO 1', 'LH'), 'amps': '10', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D7', 'cb', 519.72, 723.6, {'lab': ('TTO 1', 'RH'), 'amps': '10', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D8', 'cb', 565.24, 723.6, {'lab': ('FADEC B', 'LH'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_D9', 'cb', 610.76, 723.6, {'lab': ('HYD STBY', 'PMP AUTO'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D10', 'cb', 656.28, 723.6, {'lab': ('HYD SUB', 'PMP MAN'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D11', 'cb', 701.80, 723.6, {'lab': ('HYD PRSS', 'IND A'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D12', 'cb', 747.32, 723.6, {'lab': ('BRK COV',), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D13', 'cb', 792.84, 723.6, {'lab': ('HYD PRSS', 'IND B'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D14', 'cb', 838.36, 723.6, {'lab': ('OIL PRSS', 'LH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D15', 'cb', 883.88, 723.6, {'lab': ('FADEC A', 'LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D16', 'cb', 929.40, 723.6, {'lab': ('CONT IGN', 'IND LH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D17', 'cb', 974.92, 723.6, {'lab': ('IGN', 'LH'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D18', 'cb', 1020.44, 723.6, {'lab': ('START B', 'LH'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D19', 'cb', 1065.96, 723.6, {'lab': ('START A', 'LH'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D20', 'cb', 1111.48, 723.6, {'lab': ('START A', 'RH'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D21', 'cb', 1157.00, 723.6, {'lab': ('START B', 'RH'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D22', 'cb', 1202.52, 723.6, {'lab': ('ING', 'RH'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D23', 'cb', 1248.04, 723.6, {'lab': ('CONT IGN', 'IND RH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D24', 'cb', 1293.56, 723.6, {'lab': ('FADEC A', 'RH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D25', 'cb', 1339.08, 723.6, {'lab': ('OIL PRSS', 'RH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D26', 'cb', 1384.60, 723.6, {'lab': ('CAB PRSS', 'DUMP'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_D27', 'cb', 1430.12, 723.6, {'lab': ('CAB PRESS', 'BACKUP'), 'amps': '3', 'collar': 'W', 'sect': 'BUS 2'}),
    ('CB_D28', 'cb', 1475.64, 723.6, {'lab': ('FADEC B', 'RH'), 'amps': '1', 'collar': 'B', 'sect': 'BUS 2'}),
    ('CB_E1', 'cb', 246.60, 803.4, {'lab': ('ENG BLEED', 'LH'), 'amps': '5', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E2', 'cb', 292.12, 803.4, {'lab': ('ECS PACK', 'LH'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E3', 'cb', 337.64, 803.4, {'lab': ('FLOW MODE', 'PRI(X2)'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E4', 'cb', 383.16, 803.4, {'lab': ('CAB TEMP', 'CTL'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E5', 'cb', 428.68, 803.4, {'lab': ('OXYGEN',), 'amps': '3', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E6', 'cb', 474.20, 803.4, {'lab': ('ICE PROT', 'AIRF CYCLE'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E7', 'cb', 519.72, 803.4, {'lab': ('WIPER', 'LH'), 'amps': '10', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E8', 'cb', 565.24, 803.4, {'lab': ('WS HEAT', 'SIDE LH'), 'amps': '2', 'collar': 'B', 'sect': 'BUS 1'}),
    ('CB_E9', 'cb', 610.76, 803.4, {'lab': ('VIB MTR', 'LH'), 'amps': '3', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E10', 'cb', 656.28, 803.4, {'lab': ('MLS', '1'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E11', 'cb', 701.80, 803.4, {'lab': ('AOA', 'HEAT LH'), 'amps': '10', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E12', 'cb', 747.32, 803.4, {'lab': ('EL-HORN LH', 'RUD-HORN'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E13', 'cb', 792.84, 803.4, {'lab': ('PITOT', 'HEAT LH'), 'amps': '10', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_E14', 'cb', 838.36, 803.4, {'lab': ('DE ICE', 'PRSS LH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E15', 'cb', 883.88, 803.4, {'lab': ('BLEED LEAK', 'DET LH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E16', 'cb', 929.40, 803.4, {'lab': ('XBLEED', 'AUX(X3)'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E17', 'cb', 974.92, 803.4, {'lab': ('BLEED LEAK', 'DET RH'), 'amps': '1', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E18', 'cb', 1020.44, 803.4, {'lab': ('DE ICE', 'PRSS RH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E19', 'cb', 1065.96, 803.4, {'lab': ('ICE', 'DET'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E20', 'cb', 1111.48, 803.4, {'lab': ('ICE PROT', 'AIRF SGL'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E21', 'cb', 1157.00, 803.4, {'lab': ('TAT', 'HEAT'), 'amps': '15', 'collar': 'W', 'sect': 'ESSENTIAL'}),
    ('CB_E22', 'cb', 1202.52, 803.4, {'lab': ('WS HEAT', 'SIDE LH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E23', 'cb', 1248.04, 803.4, {'lab': ('WS HEAT', 'SIDE RH'), 'amps': '2', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E24', 'cb', 1293.56, 803.4, {'lab': ('ENG A-ICE', 'LH'), 'amps': '7.5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E25', 'cb', 1339.08, 803.4, {'lab': ('PROXI', 'A/1'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E26', 'cb', 1384.60, 803.4, {'lab': ('PROXI', 'B/1'), 'amps': '5', 'collar': 'B', 'sect': 'ESSENTIAL'}),
    ('CB_E27', 'cb', 1430.12, 803.4, {'lab': ('LDG LTS', 'RH 1'), 'amps': '3', 'collar': 'B', 'sect': 'BUS 2'}),
    ('CB_E28', 'cb', 1475.64, 803.4, {'lab': ('LDG LTS', 'RH 2'), 'amps': '20', 'collar': 'B', 'sect': 'BUS 2'}),
]
# <<< CB GENERATED
