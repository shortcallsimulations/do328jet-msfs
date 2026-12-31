# DO328JET - BELLY-FAIRING SERVICE BAYS: data (v1, 2026-10-05).  exec()'d by build_bays.py / bays_pose.py.
# Frame: X = BL (+ = LEFT), Y = STA, Z = WL (m).  Drawing coords: view 'L'/'R' = (STA, WL), view 'B' = (STA, BL).
# Positions of hydraulic components are given for the LH bay (BL > 0) and mirrored (x -> -x) for the RH bay.
#
# SOURCES
#   TMJ Hydraulic Power (ETM/X 8.00) 1 + 3.1/4.1 Figs. 3, 14, 15, 16 (bay photos), Fig. 9 (main reservoir), 6 (servicing:
#     reservoir 6.8 L / normal 5.6 L, fill to FULL on the oil eye, ADD mark; E/P brake accumulator gauge 3000 psi when
#     filled; accumulators have a pressure gauge + gas pre-charge valve; fluid MIL-H-5606 (red)).
#     "systems A and B are installed in the LH MLG fairing and in the RH ..." - bays directly aft of the gear wells.
#   TMJ Oxygen (ETM/X 4.00) 3.1 Figs. 2-3: sealed compartment in the RH MLG fairing, 2 x 77 cu ft bottles (green), strap
#     fasteners, bracket, maintenance access (service) panel with filling valve + 2 pressure gauges (PB Aero, 0-2500 psi),
#     shut-off valve (green knob), discharge indicator (green disc) above the bottle door; 1850 psi full (text 4.2).
#   TMJ Air Conditioning (BTM/X 9.03) 1.3.4.7 + Fig. 12: LP ground connector (bayonet cover, check valve, ground supply
#     duct) on the forward lower section of the RH landing-gear fairing between frames 22 and 23; photo: door hanging down.
#   Photos: D-BADA "Side Spoilers.jpg" (LH door, rays rms 3.5 px), RH wingtip video (RH doors, O2 door, service panel,
#     discharge indicator).  SRM frame stations (tail_geom.FRAMES): Fr 26 11.012, 27 11.423, 28 11.834, 29 12.245,
#     30 12.656, 31 13.066; Fr 22 9.176, 23 9.535.
#   ESTIMATED = sized from the photos with the opening as scale, or from typical hardware (marked per item).

# ------------------------------------------------------------------ hydraulic bays (A = LH, B = RH)
HYD_OUTLINE = dict(kind='rrect', c=(11.500, 1.5175), w=0.680, h=0.735, r=0.060)
#   STA 11.16-11.84 (D-BADA: fwd edge ~15 px aft of the MLG door edge, aft edge = Fr 28 11.834), WL 1.15-1.885 in side
#   view (top 0.05-0.08 below the fairing/fuselage junction; the bottom wraps onto the fairing's lower curve).  RH door =
#   mirror image (RH wingtip-video picks 11.10-11.82 / WL 1.78-1.84 agree within the video's accuracy).
HYD_BAY = dict(y0=11.140, y1=11.860, web_bl=0.450, r_tube=1.190, divider=11.430, div_w=0.036, div_depth=0.070)
#   cavity: MLG-bay aft wall -> just aft of Fr 28; inboard = fuselage skin + a keel web at BL 0.45 (INFERRED);
#   divider frame at the opening's 42 % point (hh5/hh21 photos) = Fr 27 (11.423) - the door seals against it.
HYD_DOOR = dict(gap=0.003, skin_t=0.003, hinge='top', open_deg=100.0, stiff_in=0.024, stiff_w=0.022, stiff_d=0.014)
#   top-hinged (gas strut holds it up in Figs. 3/14/16); open angle ESTIMATED (door is out of frame in every photo).
HYD_BUTTONS = [(11.206, 1.832), (11.210, 1.761), (11.351, 1.808), (11.569, 1.771), (11.572, 1.687)]
#   push-button latches (the author): D-BADA rays; the RH video shows the same 2-1-2 pattern (+0.04 WL, video accuracy).
HYD_INLET = dict(tip=(11.496, 1.292), aft_top=(11.633, 1.418), aft_bot=(11.637, 1.280))
#   triangular flush inlet on the door (D-BADA LH, RH video) - purpose not documented (pump-bay ventilation?)
RES = dict(c=(1.100, 11.580), z0=1.390, z1=1.700, d=0.170, flange_d=0.200, flange_t=0.012, eye_z=1.632, eye_r=0.0105,
           eye_hex=0.040, eye_boss=0.014)
#   main reservoir: TMJ Fig. 9 proportions (H/D ~1.8) + capacity 6.8 L -> D 0.17 / H 0.31 (ESTIMATED); vertical, upper
#   part above the shelf, lower part below (Figs. 3/14/16); level inspection eye (round, hex bezel) on the outboard face,
#   'FULL' at the top of the glass, 'ADD' at the bottom (Fig. 9), FULL/ADD placard beside it, Dornier data plate below.
SHELF = dict(y0=11.449, y1=11.845, x_out=1.300, z=1.565, t=0.004, lip=0.022)
ACMP = dict(x0=0.800, x1=1.060, head_x1=1.122, y=11.580, z=1.255, d=0.115, head_d=0.090)       # ESTIMATED size/place
DAMPER = dict(c=(1.080, 11.690), z0=1.200, z1=1.340, d=0.065)                                    # ESTIMATED
FILTER = dict(c=(1.150, 11.775), z0=1.420, z1=1.500, hx=0.035, hy=0.050, bowl_d=0.045, bowl_l=0.095)  # ESTIMATED
RETURN_CONN = (1.240, 11.700, 1.520)                                                             # "Return Outboard Connector"
ACC_AXIS = (0.80, 0.0, 0.57)            # cap end outboard + up (Figs. 3/14/15) - direction ESTIMATED
ACCUMS = {'A': [dict(name='A', cap=(1.220, 11.260, 1.700))],
          'B': [dict(name='B', cap=(1.220, 11.300, 1.720)), dict(name='EP', cap=(1.250, 11.240, 1.565))]}
ACC = dict(L=0.400, d_cap=0.125, cap_l=0.075, d_body=0.105, gauge_d=0.040, gauge_depth=0.030, gauge_off=0.030)
DCPUMP = dict(x0=0.820, x1=1.020, head_x1=1.065, y=11.770, z=1.245, d=0.085, head_d=0.070)      # B only, ESTIMATED
BRAKE_UNITS = [('MeteringUnit', (0.800, 11.180, 1.500), (0.030, 0.025, 0.045)),                # B only, Fig. 15 (fwd wall,
               ('SupplyTransducer', (0.840, 11.165, 1.400), (0.012, 0.012, 0.030)),             #  lower inboard) - ESTIMATED
               ('EPPressSwitch', (0.860, 11.165, 1.330), (0.014, 0.014, 0.030))]
STRUT = dict(y=11.800, low=(1.000, 1.660), door_drop=0.150, door_in=0.020, body_d=0.022, rod_d=0.010, body_L=0.210,
             rod_L=0.265)                                   # gas strut (aft half, Figs. 3/14/16); geometry ESTIMATED
HYD_GAUGE = dict(units='psi x1000', vmin=0.0, vmax=4.0, deg_min=-60.0, deg_max=60.0)
#   accumulator gauges 'PSI x 1000', white arc over the top (Fig. 15 close-up); range + sweep ESTIMATED
HYD_NOMINAL = {'A': 3.0, 'B': 3.0, 'EP': 3.0}               # preview values (E/P accumulator: 3000 psi when filled)

# ------------------------------------------------------------------ oxygen (RH)
O2_DOOR = dict(kind='rrect', c=(12.265, 1.6175), w=0.670, h=0.295, r=0.035)
#   bottle compartment door STA 11.93-12.60 (Fr 28-30), WL 1.47-1.765 (video rays: aft-top 12.60/1.76, aft-bottom 1.505)
O2_DOOR_HW = dict(gap=0.003, skin_t=0.003, hinge='bottom', open_deg=165.0, screw_pitch=0.10, screw_in=0.016)
#   hangs down from its lower edge with check straps (Fig. 2); perimeter screws (Fig. 2) - hinge INFERRED
O2_SVC = dict(kind='rrect', c=(12.880, 1.641), w=0.320, h=0.268, r=0.035)
#   maintenance access (service) panel STA 12.72-13.04 (Fr 30-31), WL 1.507-1.775 (video rays)
O2_SVC_HW = dict(gap=0.003, skin_t=0.003, hinge='bottom', open_deg=170.0, buttons=[(12.760, 1.745), (13.000, 1.745)])
#   two hinges on the lower edge, two latch housings near the free edge (Figs. 2/3); button positions ESTIMATED
O2_BAY = dict(y0=11.880, y1=13.070, frame=12.656, web_bl=0.450, r_tube=1.190)
O2_DISCH = dict(c=(12.249, 1.827), disc_d=0.018, bezel_d=0.030)        # green disc above the door (video ray; = Fr 29)
BOTTLE = dict(d=0.170, neck_d=0.050, valve=0.050, knob_d=0.045, knob_l=0.035)
#   77 cu ft cylinders: D ~6.9 in / body ~0.62 m typical (ESTIMATED); valve aft (green knob seen in the service opening)
BOTTLES = [dict(name='1', fwd=(1.000, 12.040, 1.650), aft=(1.000, 12.720, 1.674)),
           dict(name='2', fwd=(0.830, 12.040, 1.465), aft=(0.830, 12.720, 1.497))]
#   fwd = dome tip (rests in the forward bracket), aft = end of the neck; body cylinder ~12.10-12.66
#   upper / lower, aft end slightly higher (Fig. 2); placed to clear the tapering fairing and the fuselage
STRAPS = [12.130, 12.520]                                  # strap stations (Fig. 2)
O2_FWD_BRACKET = 12.035                                    # gusset bracket with lightening holes (Fig. 2)
SVC_PLATE = dict(depth=0.030, y_split=12.880, z_split=1.565)   # beige mounting plate (L-shape, Fig. 3)
SVC_FILLER = (12.950, 1.705); SVC_SPARE = (12.990, 1.710)       # filling valve + unused filler position (Fig. 3)
SVC_GAUGES = [('1', (12.997, 1.637)), ('2', (12.954, 1.637))]   # 2 gauges, one per bottle (Fig. 3)
O2_GAUGE = dict(units='psi', vmin=0.0, vmax=2500.0, deg_min=-90.0, deg_max=135.0, bezel_d=0.040, dial_d=0.032)
#   PB Aero 0-2500 psi: 500 psi labels every ~45 deg, 1000 at 12 o'clock (Fig. 3 close-up) - sweep ESTIMATED
O2_NOMINAL = {'1': 1850.0, '2': 1850.0}                    # full charge 1850 psi (TMJ 4.2)
SVC_BACK_BL = 0.940                                        # grey back wall (Fig. 3) - depth ESTIMATED

# ------------------------------------------------------------------ LP ground (conditioned) air connector (RH)
LP_DOOR = dict(kind='rrect', c=(9.356, -0.700), w=0.340, h=0.280, r=0.030)
#   view 'B'.  Between Fr 22 (9.176) and Fr 23 (9.535) on the forward lower RH fairing (TMJ text); BL and size ESTIMATED
LP_DOOR_HW = dict(gap=0.003, skin_t=0.003, hinge='inboard', open_deg=95.0, camlocks=[(9.276, -0.823), (9.436, -0.823)])   # v1.1: 12 mm further inboard (centres were 2 mm from the door edge)
#   hangs down showing its inner face + two hinge arms (Fig. 12 photo) -> hinge on the inboard edge; cam locks (FCOM)
LP_RECESS = dict(expand=0.015, ceil_z=1.330)
LP_CONN = dict(c=(-0.700, 9.356), flange_z=1.325, flange_d=0.240, body_d=0.205, body_z=1.235, cover_d=0.215,
               cover_z=1.190)                               # 8 in bayonet connector + bayonet cover (Fig. 12 detail B)

# ------------------------------------------------------------------ brake system compartment (keel, between hydraulic bays A/B)
BRAKE = dict(kind='notch', a0=11.200, a1=11.760, hw=0.400, r=0.060, na=11.200, nr=0.100)
#   view 'B' (STA, BL).  TMJ Landing Gear Fig. 49 "Brake System Compartment": a wide rounded opening (long axis athwartships,
#   ~0.9 x 0.55 m scaled on the beacon lens) with a semicircular skin tongue in the middle of one long edge that carries the
#   lower anti-collision light.  Photos "bottom gear up" / "gear tucked": the red beacon sits just aft of the retracted wheels
#   -> forward edge, on the keel between the hydraulic bays (webs at |BL| 0.45), under the floor - size/position ESTIMATED
BRAKE_BAY = dict(y0=11.145, y1=11.855, wall_bl=0.445, r_tube=1.190)
BRAKE_PANEL = dict(gap=0.003, skin_t=0.003, screw_pitch=0.065, screw_in=0.014)
#   screwed panel (nut-plate flange round the opening in Fig. 49) -> separate object, removable (visibility)
BRAKE_VALVES = [(-0.300, 11.560), (-0.105, 11.560), (0.105, 11.560), (0.300, 11.560)]   # 4 valve units (Fig. 49) - ESTIMATED
BRAKE_CENTRE = (0.0, 11.610)                                                            # centre valve block + solenoid (Fig. 49)
