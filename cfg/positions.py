# DO328JET -> MSFS: Dornier-frame inputs for make_cfg.py (metres: STA aft +, BL left +, WL up +).  Writes positions.json.
import json, sys, uuid
X = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}           # values measured in Blender (doors, clips)
P = {}
P['eye'] = (3.94, 0.466, 3.072)                                     # captain design eye (ref.md, INFERRED); v1.30: WL 3.128 -> 3.072 with the seats / floor (pano re-registration -0.056, the author option 2); v0.35: BL 0.50 -> 0.436 = crew-seat / yoke centreline; v0.81: WL 3.08 -> 3.128 with the cockpit lift (+0.048, cr_lift.py); v0.85s: BL 0.436 -> 0.466 with the seats (yoke columns at BL 0.466 since v0.77)
P['engine'] = {'L': (8.70, 3.556, 2.90), 'R': (8.70, -3.556, 2.90)}
P['fuel'] = {'L': (10.15, 3.5, 3.82), 'R': (10.15, -3.5, 3.82)}       # wing tank group centroid - ESTIMATED
P['weights'] = {}
P['stations'] = [
    {'name': 'Captain', 'w': 170, 'p': (3.84, 0.50, 2.45), 'type': 1},
    {'name': 'First officer', 'w': 170, 'p': (3.84, -0.50, 2.45), 'type': 2},
    {'name': 'Flight attendant', 'w': 170, 'p': (5.10, 0.0, 2.20), 'type': 3},
    # v0.45 (W&B app, shared/Wb.ts - same order / arms; the bench checks): zone arms = mean of the measured seats (seat front + 0.40 m)
    {'name': 'Passengers rows 1-3 (9 seats)', 'w': 0, 'p': (6.956, -0.077, 2.15), 'type': 3},
    {'name': 'Passengers rows 4-6 (9 seats)', 'w': 0, 'p': (9.304, -0.077, 2.15), 'type': 3},
    {'name': 'Passengers rows 7-9 (9 seats)', 'w': 0, 'p': (11.777, -0.077, 2.15), 'type': 3},
    {'name': 'Passengers rows 10-11 (4 seats)', 'w': 0, 'p': (13.81, 0.133, 2.15), 'type': 3},
    {'name': 'Aft baggage (max 1653 lb)', 'w': 0, 'p': (16.60, 0.0, 2.20), 'type': 6},
    {'name': 'Overhead bins (max 347 lb)', 'w': 0, 'p': (9.53, -0.44, 3.35), 'type': 6},      # RH bins STA 5.75-13.30 (TCDS 157 kg)
    {'name': 'Observer', 'w': 0, 'p': (4.72, 0.22, 2.35), 'type': 3}]                        # jump seat in the entrance passage
P['contact'] = [
    {'name': 'WheelNose', 'cls': 1, 'p': (3.2445, 0.0, 0.4458), 'brake': 0, 'r': 0.247/0.3048*1.0, 'steer': 60, 'static': 0.310, 'sound': 0},
    {'name': 'WheelLeft', 'cls': 1, 'p': (10.6795, 1.62, 0.4043), 'brake': 1, 'r': 0.327/0.3048, 'steer': 0, 'static': 0.389, 'sound': 2},
    {'name': 'WheelRight', 'cls': 1, 'p': (10.6795, -1.62, 0.4043), 'brake': 2, 'r': 0.327/0.3048, 'steer': 0, 'static': 0.389, 'sound': 3},
    # v0.72 (build_wing_det72.py wingtip light): tip contact at the outboard end of the strobe capsule (was the old lamp, 11.09 / 10.485 / 3.798)
    {'name': 'WingTipLeft', 'cls': 2, 'p': (11.140, 10.560, 3.800), 'sound': 5},
    {'name': 'WingTipRight', 'cls': 2, 'p': (11.140, -10.560, 3.800), 'sound': 6},
    {'name': 'TailCone', 'cls': 2, 'p': (17.10, 0.0, 1.71), 'sound': 9},
    {'name': 'TailCone2', 'cls': 2, 'p': (18.43, 0.0, 2.05), 'sound': 9},
    {'name': 'NacelleLeft', 'cls': 2, 'p': (8.50, 3.556, 2.40), 'sound': 5},
    {'name': 'NacelleRight', 'cls': 2, 'p': (8.50, -3.556, 2.40), 'sound': 6},
    {'name': 'NoseBottom', 'cls': 2, 'p': (2.20, 0.0, 1.45), 'sound': 4},
    {'name': 'BellyKeel', 'cls': 2, 'p': (10.60, 0.0, 0.99), 'sound': 4}]
P['ipoints'] = [
    {'name': 'main entrance door (LH)', 'rate': 0.15, 'p': (5.48, 1.20, 1.76), 'type': 0, 'hdg': -90},
    {'name': 'galley service door (RH)', 'rate': 0.25, 'p': (14.105, -1.20, 1.76), 'type': 0, 'hdg': 90},   # v1.20 GSX audit: sill 1.73 + 0.03 (was 1.89, pre-v1.13 lining)
    {'name': 'baggage door (LH)', 'rate': 0.14, 'p': (15.80, 1.19, 1.82), 'type': 1, 'hdg': -90},             # v1.20 GSX audit: loading sill 1.79 + 0.03 (was 1.88, pre-v1.13 door)
    {'name': 'Type III exit LH', 'rate': 0.5, 'p': (11.962, 1.18, 2.30), 'type': 2, 'hdg': -90},
    {'name': 'Type III exit RH', 'rate': 0.5, 'p': (5.45, -1.18, 2.30), 'type': 2, 'hdg': 90},
    {'name': 'crew roof hatch', 'rate': 0.5, 'p': (4.575, 0.0, 3.75), 'type': 2, 'hdg': 0},          # v0.65d: hatch centre 4.52 -> 4.575
    {'name': 'pressure refuel point (RH wing)', 'rate': 0.5, 'p': tuple(X.get('refuel', (9.611, -6.595, 3.786))), 'type': 3, 'hdg': 90},
    {'name': 'external power (LH nose)', 'rate': 0.5, 'p': tuple(X.get('extpwr', (4.034, 1.031, 1.894))), 'type': 4, 'hdg': -90}]
P['lights'] = [
    # v0.22 (the author: 'lights currently not functional'): exterior lightdefs Index 0 -> 1 (2024 aircraft with circuit-based lights - Black
    # Square Duke / Starship - bind Index:1 lights to the un-indexed CIRCUIT_LIGHT_* circuits; Index 0 matches no circuit of the modular
    # network, INFERRED) and the CJ4 effect files -> the generic LIGHT_ASOBO_* ones third-party 2024 aircraft use (A2A Aerostar)
    # v0.72 (build_wing_det72.py LIGHT_WingTip_<s>): nav = 20 mm out of the nav dome centre along its axis (forward-outboard), strobe =
    # 30 mm along the strobe capsule axis (outboard-aft) - R['lamps'] of the builder.  v0.71: nav (11.09, 10.485, 3.798), strobe (11.12, ...)
    {'type': 3, 'index': 1, 'p': (11.031, 10.510, 3.801), 'fx': 'LIGHT_ASOBO_NavigationRed'},
    {'type': 3, 'index': 1, 'p': (11.031, -10.510, 3.801), 'fx': 'LIGHT_ASOBO_NavigationGreen'},
    {'type': 2, 'index': 1, 'p': (11.136, 10.529, 3.800), 'rot': '0,0,90', 'fx': 'LIGHT_ASOBO_StrobeSmall'},
    {'type': 2, 'index': 1, 'p': (11.136, -10.529, 3.800), 'rot': '0,0,-90', 'fx': 'LIGHT_ASOBO_StrobeSmall'},
    {'type': 3, 'index': 1, 'p': (22.43, 0.0, 3.165), 'rot': '0,0,180', 'fx': 'LIGHT_ASOBO_NavigationWhite'},
    {'type': 1, 'index': 1, 'p': (21.5372, 0.0, 7.7289), 'fx': 'LIGHT_ASOBO_BeaconTop'},   # v1.99R2 fin top -0.14 m: beacon moved with the cap (was (21.65, 0.0, 7.86))
    {'type': 1, 'index': 1, 'p': (11.20, 0.0, 0.93), 'rot': '180,0,0', 'fx': 'LIGHT_ASOBO_BeaconBelly'},
    # landing lights v2.2 (2026-10-13): where the lamp axis leaves the clear cover (+1 mm; build_landing_lights.py v2.2, lamp centred
    # behind the cover as seen along the beam, face STA 8.969 BL 1.041 WL 1.618), aimed 8 down / 2.5 out (TMJ Lights).  v2: (8.965, 1.10, 1.556)
    {'type': 5, 'index': 1, 'p': (8.772, 1.049, 1.590), 'rot': '-8,0,2.5', 'fx': 'LIGHT_ASOBO_Landing'},
    {'type': 5, 'index': 1, 'p': (8.772, -1.050, 1.590), 'rot': '-8,0,-2.5', 'fx': 'LIGHT_ASOBO_Landing'},
    {'type': 9, 'index': 1, 'p': (21.41, 1.00, 6.99), 'rot': '20,0,-45', 'fx': 'LIGHT_ASOBO_LogoLight'},
    {'type': 9, 'index': 1, 'p': (21.41, -1.00, 6.99), 'rot': '20,0,45', 'fx': 'LIGHT_ASOBO_LogoLight'},
    # v0.23a (the author: 'the wing lights are facing straight backwards. They should be pointing at the leading edges of the wing'; FCOM
    # Lights p17: they light the wing leading edge AND the engine intake): aimed from the fuselage side (BL 1.21, STA 4.71, WL 2.51) at
    # the wing leading edge / inlet junction (BL ~3.2, STA ~8.0, WL ~3.4): 30 deg outboard of straight aft, 12 deg up.  Heading sign from
    # the author's sim shot: the old 170 / -170 pointed 10 deg OUTBOARD (beam grazing the skin), i.e. + = clockwise from above; pitch - = down
    # (landing lights)
    # v0.23b: the v0.23a heading sign was WRONG (the beam hit the fuselage right behind the light - the author: 'still need to be pointed up
    # at the wings').  + = COUNTER-clockwise seen from above (to the left), as Black Square's Starship ice lights (L +140 / R -140,
    # aft-outboard) and Duke wing light (LH nacelle, +92 = outboard); pitch + = up in the light's own frame (landing lights -8 = down)
    # v0.24 (the author: 'Now I can't see the light source at all ... they just need to be aimed at the wingtip'): beam axis from the light at
    # the wingtip (BL 10.49, STA 11.09, WL 3.80): 56 deg outboard of straight aft, 6 deg up - the cone sweeps the leading edge
    {'type': 8, 'index': 1, 'p': (4.71, 1.21, 2.51), 'rot': '6,0,124', 'fx': 'LIGHT_ASOBO_Wing'},
    # ext6 (2026-10-21): RH light moved aft to the RH photo position (LIGHT_WingInsp_R 4.709 / 2.508 -> 4.880 / 2.480; LH unchanged)
    {'type': 8, 'index': 1, 'p': (4.88, -1.21, 2.48), 'rot': '6,0,-124', 'fx': 'LIGHT_ASOBO_Wing'},
    # v0.43 cockpit lighting (build_ckptlights.py checks['light_aims']: positions at the modelled lamps, aims ESTIMATED; TMJ Lights 2-4).
    # Type 4 (panel) lights, one indexed CIRCUIT_LIGHT_PANEL:n per group (elec_model LT_CKP_*), brightness = light potentiometer (LightLogic).
    # Stock fs-base effects only (the LIGHT_CJ4_* names were not in the installed base effects).
    # v0.57: glareshield floods / spots at the lamps build_mainpanel 1c now puts on the soffit under the v7 face (build_ckptlights
    # light_aims, panel frame) + the cockpit registration +0.115 m WL (blender/_register.py)
    # v0.81: the four glareshield floods +0.048 m WL with the cockpit lift (cr_lift.py; were 2.825 / 2.803)
    # v1.30: all four floods +0.109 STA / -0.013 WL with the glareshield group (pano re-registration steps A + B)
    # v1.30 v10g: lamps recessed 4 mm into the new flat underside plane (the author 2026-10-26) - outer WL 2.860 -> 2.858, inner 2.838 -> 2.821
    # v0.88: outer floods 3.17 cm forward with the gs8 soffit outer facets (12 deg outer face sections; were STA 3.350)
    {'type': 4, 'index': 1, 'p': (3.427, 0.390, 2.858), 'rot': '-51,0,42', 'fx': 'LIGHT_ASOBO_Glareshield', 'pot': 5},    # floodlight 7LF, LH outer
    {'type': 4, 'index': 1, 'p': (3.427, -0.390, 2.858), 'rot': '-51,0,-42', 'fx': 'LIGHT_ASOBO_Glareshield', 'pot': 5},  # RH outer
    {'type': 4, 'index': 1, 'p': (3.330, 0.152, 2.821), 'rot': '-78,0,-23', 'fx': 'LIGHT_ASOBO_Glareshield', 'pot': 5},   # LH inner
    {'type': 4, 'index': 1, 'p': (3.330, -0.152, 2.821), 'rot': '-78,0,23', 'fx': 'LIGHT_ASOBO_Glareshield', 'pot': 5},   # RH inner
    {'type': 4, 'index': 2, 'p': (3.693, -0.004, 3.316), 'rot': '-76,0,179', 'fx': 'LIGHT_ASOBO_CockpitSpot', 'pot': 6},  # pedestal light 4LR
    {'type': 4, 'index': 3, 'p': (4.1661, 0.6402, 3.3225), 'rot': '-53,0,-39', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 7},   # reading LH 2LR (v1.40 r14: 5 mm in front of the new lens on the photo aim, 2LA455453-style lamp; was 4.002 / 0.586 / 3.311, -79,0,-82; v1.05 r17: re-seated 26.5 mm up on the flush ceiling lining, same plan spot / aim; v1.03 3.284, -78,0,-82; was 4.193 / 0.398 / 3.479, -76,0,11)
    {'type': 4, 'index': 3, 'p': (4.1661, -0.6402, 3.3225), 'rot': '-53,0,39', 'fx': 'LIGHT_ASOBO_CockpitSpotNarrow', 'pot': 8}, # reading RH 3LR (v1.40 r14 mirror; v1.05 r17, mirror)
    {'type': 4, 'index': 4, 'p': (3.875, 1.005, 2.690), 'rot': '-52,0,-8', 'fx': 'LIGHT_ASOBO_CockpitSpotWideShort', 'pot': 9},  # console LH 7LR (v1.35: 6 mm below the lens, lamp levelled in the ceiling of the new sloped recess - lens centre 3.875 / 1.005 / 2.696; was 3.839 / 0.984 / 2.702; v0.95: 6 mm below the lens of the lamp under the lip of the wall pocket, ltp r2 - lens centre 3.840 / 0.981 / 2.708; r7e pst: under the new molded fin, STA 3.832 / WL 2.668; was 3.931 / 0.980 / 2.689); v0.66: moved aft with the document alcove, v0.66b: side wall 1.7 cm in with the flatter side window; was 3.804 / 0.984 / 2.659)
    {'type': 4, 'index': 4, 'p': (3.875, -1.005, 2.690), 'rot': '-52,0,8', 'fx': 'LIGHT_ASOBO_CockpitSpotWideShort', 'pot': 10}, # console RH 8LR (v1.35: mirrors the LH; v0.95: mirrors the LH under the pocket lens; v0.66: mirrors the LH; was the stale pre-v0.61 spot 3.566 / 2.593)
    {'type': 4, 'index': 5, 'p': (4.130, 0.0, 3.504), 'rot': '-89,0,0', 'fx': 'LIGHT_ASOBO_CabinBounce', 'pot': 11},     # dome 12LJ (v1.40 ceiling r1: frosted diffuser between the vent grilles at the overhead aft end; was 4.890 / 3.594; v0.65d: 4.860 -> 4.890, aft of the moved crew hatch)
    # v0.91n (the author, 10-20 night flight: 'very bright at night'): the sim's minimal cockpit fill on potentiometer 30 (LightLogic, EFB
    # Settings > Aircraft > Night cockpit fill); the forward pair of cabin lights (STA 6.5 - was 6.0 - and 8.0) on potentiometer 29
    # (LightLogic: cabin level x 0.40 door closed .. 0.75 open - sim lights shine through the partition), the aft three on 28
    {'type': 13, 'p': (3.40, 0.0, 3.00), 'fx': 'LIGHT_ASOBO_CockpitMinimalAmbiantLow', 'pot': 30}] + [
    {'type': 10, 'index': 1, 'p': (sta, 0.0, 3.30), 'fx': 'LIGHT_ASOBO_CabinBounceLarge', 'pot': pot} for sta, pot in ((6.5, 29), (8.0, 29), (10.0, 28), (12.0, 28), (14.0, 28))]
D = "(A:INTERACTIVE POINT OPEN:%d, percent) (L:%s, number) max 0 max 100 min"   # sim exit OR DevMode/L:var override
# N1 fan: frame-rate independent accumulator (one clip = one turn = 100 frames): dt = sim-time step (0..0.1 s, so pause / reload
# never jumps), pos += N1[%] x FAN_REV_S x dt (100 frames per turn, 100 % N1 -> FAN_REV_S turns/s), wrapped to 0..100.
FAN_REV_S = 6.0                                                    # visual rate at 100 % N1 (real PW306B N1 is far faster: the eye
FAN = ("(E:SIMULATION TIME, seconds) (L:DO328_FAN%(n)d_T, number) - 0 max 0.1 min sp0 "      # sees a blur; tune here)
       "(E:SIMULATION TIME, seconds) (>L:DO328_FAN%(n)d_T, number) "
       "(L:DO328_FAN%(n)d_POS, number) (A:TURB ENG N1:%(n)d, percent) %(k).3f * l0 * + 100 %% d (>L:DO328_FAN%(n)d_POS, number)")
G = "(A:CONTACT POINT POSITION:%d, percent) (A:CONTACT POINT COMPRESSION:%d, percent) + 2 /"
P['components'] = {'Exterior': [
    ('GEAR_Nose', 'gear_nose', G % (0, 0), 'NLG: 0-50 retracted -> down (shock extended), 50-100 compression'),
    ('GEAR_Left', 'gear_left', G % (1, 1), 'LH MLG incl. doors'), ('GEAR_Right', 'gear_right', G % (2, 2), 'RH MLG incl. doors'),
    ('GEAR_Steering', 'steer_nose', '(A:GEAR STEER ANGLE:0, degrees) 60 + 120 / 100 * 0 max 100 min', 'nose wheel steering, 0-100 = 60 L -> 60 R'),
    ('WHEEL_Nose', 'wheel_nose', '(A:CENTER WHEEL ROTATION ANGLE, degrees) dnor 360 / 100 *', 'one turn'),
    ('WHEEL_Left', 'wheel_left', '(A:LEFT WHEEL ROTATION ANGLE, degrees) dnor 360 / 100 *', 'one turn'),
    ('WHEEL_Right', 'wheel_right', '(A:RIGHT WHEEL ROTATION ANGLE, degrees) dnor 360 / 100 *', 'one turn'),
    ('HANDLING_Aileron_L', 'aileron_l', '(A:AILERON LEFT DEFLECTION PCT, percent) 100 + 2 /', '0 = 30 up, 50 = 0, 100 = 25 down'),
    ('HANDLING_Aileron_R', 'aileron_r', '(A:AILERON RIGHT DEFLECTION PCT, percent) 100 + 2 /', '0 = 25 down, 50 = 0, 100 = 30 up'),
    ('HANDLING_Elevator', 'elevator', '(A:ELEVATOR DEFLECTION PCT, percent) 100 + 2 /', '0 = 25 down, 100 = 30 up'),
    ('HANDLING_ElevatorTrimTab', 'elev_trim_tab', '(A:ELEVATOR TRIM PCT, percent) 100 + 2 /', 'tab 6.5 up (nose-down trim) -> 10 down'),
    ('HANDLING_Rudder', 'rudder', '(A:RUDDER DEFLECTION PCT, percent) 100 + 2 /', '0 = 24 left, 100 = 24 right'),
    ('HANDLING_Flaps_L', 'flaps_l', '(A:TRAILING EDGE FLAPS LEFT ANGLE, degrees) 32 / 100 *', '0-32 deg, linear'),
    ('HANDLING_Flaps_R', 'flaps_r', '(A:TRAILING EDGE FLAPS RIGHT ANGLE, degrees) 32 / 100 *', '0-32 deg, linear'),
    ('HANDLING_GroundSpoilers_L', 'spoilers_gnd_l', '(A:SPOILERS HANDLE POSITION, percent)', 'ground spoilers 0-69.6 deg, from the SPOILERS handle (v0.21: SPOILERS LEFT/RIGHT POSITION include the spoileron deflection, so the ground spoilers moved with the roll spoilers - the author); lag 70 %/s ~ 1.5 s travel (ESTIMATED)', {'ANIM_LAG': 70}),
    ('HANDLING_GroundSpoilers_R', 'spoilers_gnd_r', '(A:SPOILERS HANDLE POSITION, percent)', 'ground spoilers 0-69.6 deg, from the SPOILERS handle (v0.21: SPOILERS LEFT/RIGHT POSITION include the spoileron deflection, so the ground spoilers moved with the roll spoilers - the author); lag 70 %/s ~ 1.5 s travel (ESTIMATED)', {'ANIM_LAG': 70}),
    ('HANDLING_RollSpoiler_L', 'spoiler_roll_l', '(A:AILERON LEFT DEFLECTION PCT, percent) neg 13.3 - 86.7 / 0 max 100 * (L:DO328_HYD_P_B_SYS, number) 1000 - 500 / 0 max 1 min *', 'rises with the up-going LH aileron from 4 deg (TMJ); v0.84: hydraulic system B (roll spoilers, hyd_model.py) - flush without pressure (factor 0 below 1000 psi .. 1 at 1500), lag 200 %/s', {'ANIM_LAG': 200}),
    ('HANDLING_RollSpoiler_R', 'spoiler_roll_r', '(A:AILERON RIGHT DEFLECTION PCT, percent) 13.3 - 86.7 / 0 max 100 * (L:DO328_HYD_P_B_SYS, number) 1000 - 500 / 0 max 1 min *', 'rises with the up-going RH aileron from 4 deg (TMJ); v0.84: hydraulic system B (roll spoilers, hyd_model.py) - flush without pressure (factor 0 below 1000 psi .. 1 at 1500), lag 200 %/s', {'ANIM_LAG': 200}),
    ('DOOR_Main', 'door_main', D % (0, 'DO328_DOOR_MAIN'), 'exit 1; L:DO328_DOOR_MAIN 0-100 forces it'),
    ('DOOR_Service', 'door_service', D % (1, 'DO328_DOOR_SERVICE'), 'exit 2; L:DO328_DOOR_SERVICE 0-100 forces it'),
    ('DOOR_Baggage', 'door_baggage', D % (2, 'DO328_DOOR_BAGGAGE'), 'exit 3; L:DO328_DOOR_BAGGAGE 0-100 forces it'),
    ('DOOR_TypeIII_L', 'hatch_typeiii_l', D % (3, 'DO328_EXIT_L'), 'exit 4; L:DO328_EXIT_L 0-100 forces it'),
    ('DOOR_TypeIII_R', 'hatch_typeiii_r', D % (4, 'DO328_EXIT_R'), 'exit 5; L:DO328_EXIT_R 0-100 forces it'),
    ('DOOR_RoofHatch', 'hatch_crew', D % (5, 'DO328_ROOF_HATCH'), 'exit 6; L:DO328_ROOF_HATCH 0-100 forces it'),
    ('DOOR_Refuel', 'door_refuel', D % (6, 'DO328_DOOR_REFUEL'), 'opens with the fuel hose point; L:DO328_DOOR_REFUEL 0-100 forces it'),
    ('DOOR_ExtPower', 'door_extpwr', D % (7, 'DO328_DOOR_EXTPWR'), 'opens with the ground power point; L:DO328_DOOR_EXTPWR 0-100 forces it'),
    ('DOOR_HydA', 'door_hyd_a', '(L:DO328_DOOR_HYD_A, number)', 'L:var 0-100'),
    ('DOOR_HydB', 'door_hyd_b', '(L:DO328_DOOR_HYD_B, number)', 'L:var 0-100'),
    ('DOOR_LPAir', 'door_lp_air', '(L:DO328_DOOR_LP_AIR, number)', 'L:var 0-100'),
    ('DOOR_O2Bottle', 'door_o2_bottle', '(L:DO328_DOOR_O2_BOTTLE, number)', 'L:var 0-100'),
    ('DOOR_O2Service', 'door_o2_service', '(L:DO328_DOOR_O2_SERVICE, number)', 'L:var 0-100'),
    # v0.59f (build_docdoor2.py): LH document hatch, plug door hinged at its bottom, swings into the cockpit; the cockpit model plays the
    # same clip on CKPT_DocDoor_Inner (make_cfg docdoor_components)
    ('DOOR_Document', 'doc_door', '(L:DO328_DOC_DOOR, number) 0 max 100 min', 'LH document hatch: L:DO328_DOC_DOOR 0 shut -> 100 open (cockpit latch + door clicks)', {'ANIM_LAG': 60}),
    ('ENGINE_Fan_L', 'fan_l', FAN % {'n': 1, 'k': FAN_REV_S}, 'N1 fan LH: accumulator, %.1f turns/s at 100 %% N1 (visual rate), wraps 0-100' % FAN_REV_S, {'ANIM_WRAP': 'TRUE'}),
    ('ENGINE_Fan_R', 'fan_r', FAN % {'n': 2, 'k': FAN_REV_S}, 'N1 fan RH', {'ANIM_WRAP': 'TRUE'}),
    # v0.39 (build_rain.py): wiper arms + the windshield materials' wiper1State (same clip), 0 = parked -> 100 = top of the stroke
    ('WIPER_L', 'wiper_l', '(L:DO328_LTS_WIPER_L, number) 100 * 0 max 100 min', 'LH wiper: LightLogic arm fraction (OFF / S / F), 72 deg sweep ESTIMATED'),
    ('WIPER_R', 'wiper_r', '(L:DO328_LTS_WIPER_R, number) 100 * 0 max 100 min', 'RH wiper'),
    # v0.56 (cowl_anim.py, EFB Ground > Maintenance): positions ramped by the systems host (MxLogic), so no ANIM_LAG
    ('ENGINE_Cowl_L', 'cowl_l', '(L:DO328_COWL_POS_L, number)', 'LH engine cowl doors: 0 shut -> 70 both doors up 100 deg -> 100 the four hold-open rods on their sockets'),
    ('ENGINE_Cowl_R', 'cowl_r', '(L:DO328_COWL_POS_R, number)', 'RH engine cowl doors'),
    ('ENGINE_OilDoor_L', 'oil_l', '(L:DO328_OIL_POS_L, number)', 'LH engine oil access door (on the LH cowl door, hinged forward, 95 deg)'),
    ('ENGINE_OilDoor_R', 'oil_r', '(L:DO328_OIL_POS_R, number)', 'RH engine oil access door'),
    # v1.10 wing flex (msfs_export FLEX: skinned wing + follower nodes; WingFlexLogic carries the dynamics, so no ANIM_LAG;
    #   0 = L:var not written yet -> 50, the straight wing)
    ('WING_Flex_L', 'wing_flex_l', '(L:DO328_WFLEX_L, number) 0.001 &lt; if{ 50 } els{ (L:DO328_WFLEX_L, number) 100 min }', 'LH wing flex: WingFlexLogic tip deflection, 50 = as modelled, 0 / 100 = tip -/+ 0.40 m (v1.10)'),
    ('WING_Flex_R', 'wing_flex_r', '(L:DO328_WFLEX_R, number) 0.001 &lt; if{ 50 } els{ (L:DO328_WFLEX_R, number) 100 min }', 'RH wing flex'),
    # v1.11 de-ice boot inflation (msfs_export boots: wing boots on the flex joints + inflation joints, tail boots on inflation joints;
    #   groups as the IcePage boot drawing; L:DO328_ICE_STEP 0 / unset = all deflated)
    ('WING_Boots_G1', 'boot_1', '(L:DO328_ICE_STEP, number) 1 == 100 *', 'v1.11 de-ice boots group 1 (OSW: outer wing, both sides) - IceLogic L:DO328_ICE_STEP 1..5 = group inflating (2 s each, 10 s apart); 0 deflated -> 100 inflated (~7 mm at the nose); lag 200 %/s ~ 0.5 s (ESTIMATED)', {'ANIM_LAG': 200}),
    ('EMP_Boots_G2', 'boot_2', '(L:DO328_ICE_STEP, number) 2 == 100 *', 'boots group 2 (OSS: fin upper, LH stab inner, RH stab outer - IcePage boot drawing)', {'ANIM_LAG': 200}),
    ('EMP_Boots_G3', 'boot_3', '(L:DO328_ICE_STEP, number) 3 == 100 *', 'boots group 3 (ISS: fin lower, LH stab outer, RH stab inner)', {'ANIM_LAG': 200}),
    ('WING_Boots_G4', 'boot_4', '(L:DO328_ICE_STEP, number) 4 == 100 *', 'boots group 4 (MSW: middle wing, both sides)', {'ANIM_LAG': 200}),
    ('WING_Boots_G5', 'boot_5', '(L:DO328_ICE_STEP, number) 5 == 100 *', 'boots group 5 (ISW: inner wing, both sides)', {'ANIM_LAG': 200}),
    # v1.19 AOA vanes (tools/ck/aoahl/_aoahl_build.py section aoa): free vanes, clip 0-100 = -40 .. +40 deg about the skin normal
    ('PROBE_AOA_L', 'aoa_l', '(A:AIRSPEED TRUE, knots) 40 &lt; if{ 31.25 } els{ (A:INCIDENCE ALPHA, degrees) 1.3 * -40 max 40 min 1.25 * 50 + }', 'AOA vane LH 2WH: local flow angle = INCIDENCE ALPHA x 1.3 (fuselage upwash, ESTIMATED), clip 0-100 = -40 .. +40 deg (50 = as modelled, + = tail up); parked -15 deg below 40 KTAS (ESTIMATED) (v1.19)', {'ANIM_LAG': 120}),
    ('PROBE_AOA_R', 'aoa_r', '(A:AIRSPEED TRUE, knots) 40 &lt; if{ 31.25 } els{ (A:INCIDENCE ALPHA, degrees) 1.3 * -40 max 40 min 1.25 * 50 + }', 'AOA vane RH 12WH (clip mirrored in the model)', {'ANIM_LAG': 120})],
    'Interior': [
    ('CABIN_LavDoor', 'door_lav', '(L:DO328_LAV_DOOR, number)', 'L:var 0-100; v0.42: click either leaf (make_cfg cabin_components), lag ~1.2 s', {'ANIM_LAG': 80}),
    ('CKPT_ObserverSeat', 'seat_observer', '(L:DO328_OBSERVER_SEAT, number)', 'L:var 0-100')]}
    # v0.63: ('CKPT_StepStowage', 'door_step_stowage', ...) removed - the entrance step box is gone (the author's cabin-door photo)
P['clips'] = X.get('clips', {'Exterior': [c[1] for c in P['components']['Exterior']], 'Interior': [c[1] for c in P['components']['Interior']]})
# v0.22: fixed model GUIDs (the sim drop's) - a run without the Blender inputs used to draw new ones
P['guid'] = X.get('guid') or {'Exterior': '10130a0f-1060-491c-9086-8dc5a50e3654', 'Interior': 'ad87c498-dc0a-49c4-94e5-b50fe1edc070'}
json.dump(P, open(sys.argv[1], 'w'), indent=1)
print('ok', len(P['components']['Exterior']), len(P['components']['Interior']))
