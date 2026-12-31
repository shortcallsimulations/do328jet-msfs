# DO328JET - hydraulic power system (systems pass 3, 2026-10-06): single source for
#   * the MSFS 2024 modular hydraulics section [HYDRAULICS_SYSTEM_EX1] of systems.cfg (replaces the template's legacy
#     [HYDRAULIC_SYSTEM] with its engine-driven pumps - the 328JET has none)
#   * ts/src/shared/HydTopology.ts (component indices for HydLogic.ts and the EFB)
# Usage: python3 hyd_model.py <out_cfg_txt> <out_ts>
# Source: FCOM 12-29 Hydraulic Power (Feb 11/02), Training Manual ATA 29 (TMJ).  Two independent systems A / B, each an AC motor pump
# (9.5 l/min, 3000 psi), reservoir (6.8 l, TMJ 29 7.x), filter package, system accumulator; system B also a DC standby pump
# (1.0 l/min, AUTO 1850 - 2990 psi) and the emergency / park brake accumulator.
#   A: normal landing gear, outboard ground spoilers, alternate brakes.   B: normal brakes, park brake, NWS, flaps, roll spoilers,
#   inboard ground spoilers, emergency gear extension.
# v2 (v0.53 gear / hydraulics pass, 2026-10-11; specs sys/ref/hyd_spec.md, gear_spec.md, msfs_gear.md):
#   * every actuator gets an explicit DropPressure (Version 1 defaults it to 0 = the actuator creeps at no pressure, SDK).
#   * Flaps: MinimalPressure 2900 / DropPressure 2600 = the flap control unit's pressure gate (T-FC p59, QRH p109: the flaps stop below
#     2600 psi and run again above 2900) - on the DC standby pump alone they now move in steps, as the QRH describes.
#   * emergency gear extension (LDG EMG): the gear actuator sits on its own junction JctGear, fed by system A (normal) and by system B
#     through the ShutOff valve LdgAltExt (no circuit; GearLogic.ts opens it with HYDRAULIC_VALVE_OPEN while the handle is pulled) -
#     T-LG p46: restricted system B pressure releases the uplocks and assists the main gear down.
#   * brakes: junction JctBrk fed by system B (with the park / emergency brake accumulator AccBrk on its line) and by system A, both
#     non-return - whichever system has pressure can brake the aircraft in the sim; BrakeLogic.ts decides which one the 328's
#     change-over valve really selects and scales the pedal input (normal = B, alternate = A, park / emergency = AccBrk, T-LG p65-74).
#   * spoilers: junction JctSpl fed by A and B - inboard ground spoilers are system B, outboard system A (T-FC p84-91); the sim has one
#     spoiler handle, GndSpoilerLogic.ts deploys 50 % per available pair.
# Simplifications (v1, kept where not replaced above): one lumped spoiler actuator; fluid volumes ESTIMATED.
# Simplifications (v1 history): brakes are fed from system B + the park brake accumulator only.  The brake change-over to system A
# (BRK COV / ALT BRK) is modelled in HydLogic.ts for the indication, not in the sim's brake supply yet (the SDK does not say whether
# an actuator may be fed by two lines).  Outboard ground spoilers (A) are not split from the spoiler actuator (B).
# Actuator FluidVolume = flow drawn at full speed (ml/s, measured in the sim - see ACTUATORS), ESTIMATED.
# Found in the sim (2026-10-06): a pump only runs with its pump switch (HYDRAULIC SWITCH:i) on - a circuit toggle alone is undone by
# the sim; system pressure = HYDRAULIC LINE OUTPUT SIDE PRESSURE of the pump line (an empty accumulator reads 0).
import sys, json

RESERVOIRS = [('ResA', 6.8), ('ResB', 6.8)]                       # litres (TMJ 29: 6.8 l, normal content 5.6 l)
PUMPS = [   # name, normal psi, displacement ml/s, circuit
    ('PumpA',    3000, 158, 'HYD_PMP_A'),                          # 9.5 l/min = 158 ml/s
    ('PumpB',    3000, 158, 'HYD_PMP_B'),
    ('PumpStby', 3000,  17, 'HYD_PMP_STBY'),                       # 1.0 l/min; AUTO 1850 / 2990 psi by HydLogic.  v1.3: 3000 psi rating
                                                                   # (was 2990: the pressure only creeps towards the pump's own limit,
                                                                   # so the 2990 psi switch-off was never reached - the author: "still AUTO
                                                                   # running at 2990")
]
ACCUMULATORS = [   # name, normal psi, precharge psi, capacity ml  (ESTIMATED)
    # v1.2: system accumulators 300 -> 500 ml so a brake / spoiler movement on the 1 l/min DC pump alone does not empty system B
    ('AccA',   3000, 1000, 500),
    ('AccB',   3000, 1000, 500),
    ('AccBrk', 3000, 1000, 400),                                   # emergency / park brake accumulator (TMJ 29 4.2.6.2)
]
ACTUATORS = [   # name, type, minimal psi, FluidVolume (ESTIMATED), drop psi (v2: below it the actuator cannot move)
    # v1.4 (the author: flaps "almost completely run the B system out of pressure" on the AC pump): recorded live, an actuator draws about
    # FluidVolume ml PER SECOND while moving at full speed (flaps 300 -> ~350 ml/s at the start of the run, spoilers 150 -> ~143 ml/s),
    # and its speed falls in proportion to pressure below MinimalPressure.  So FluidVolume is set as the full-speed flow: flap drive
    # ~80 ml/s (half the 158 ml/s AC pump, so B stays up and the 17 ml/s DC pump alone gives 'restricted' slow flaps), gear ~200 ml/s
    # (a little more than pump A - the accumulator covers the retraction, as on the aircraft).
    # v1.2 (the author: system B "fluctuating all over the place" on the DC pump): measured in the sim, a moving actuator draws about its
    # FluidVolume per full stroke at the stroke speed (spoilers 150 ml over 1.5 s = ~100 ml/s, brakes 60 ml) and the speed falls with
    # pressure, so on the 17 ml/s standby pump every brake or spoiler movement pulled system B down to ~30-700 psi for 20 s.
    # Volumes cut to realistic piston displacements: 4 brake units ~15 ml, spoiler actuators ~60 ml.
    # v1.5 (the author, v0.21 report: "flaps and gear at the same time bring system A down to 1000 psi"): the gear drew 200 ml/s, more than
    # the 158 ml/s AC pump A, so every gear cycle emptied the accumulator to its 1000 psi precharge.  Now 110 ml/s (70 % of pump A,
    # ESTIMATED): the pump carries a full gear cycle and system A dips only while the accumulator recharges.
    # v2 (v0.53): explicit DropPressure (ESTIMATED except the flap gate); flaps gated 2600 / 2900 psi (T-FC p59, QRH p109)
    ('Gear',     'LandingGear', 1500, 110,  500),
    ('Flaps',    'Flaps',       2900,  80, 2600),   # the gate also stops retraction (real FCU: >= 1445 psi to retract, hyd_spec 2.2 / 8.1 -
                                                    # one EX1 actuator cannot split the directions; accepted, v0.53 review #7)
    ('Spoilers', 'Spoilers',    1500,  60,  300),
    ('Brakes',   'Brakes',       500,  15,  100),
]
VALVES = [   # v2: name, type, extra (no circuit: commanded by the systems host with HYDRAULIC_VALVE_OPEN / _CLOSE or HYDRAULIC VALVE
             # TARGET POS, index = Valve.N, position read back - GearLogic.ts).  v2.1 (v0.53 review): RestPosition -1 = hold, so a valve
             # the sim treats as unpowered keeps the commanded position instead of falling closed (msfs_gear.md 5, T10)
    ('LdgAltExt', 'ShutOff', '#RestPosition:-1'),                  # emergency gear extension: system B to the gear (T-LG p46)
]
JUNCTIONS = ['JctA', 'JctB', 'JctGear', 'JctBrk', 'JctSpl']
LINES = [   # name, inputs, outputs, extra
    ('ResAToPumpA',   ['ResA'],              ['PumpA'],               ''),
    ('PumpAToSysA',   ['PumpA'],             ['JctA'],                '#Accumulator:AccA'),
    ('SysAToGear',    ['JctA'],              ['JctGear'],             '#NonReturn'),
    ('SysBToGearEmg', ['JctB'],              ['JctGear'],             '#NonReturn #Valves:LdgAltExt'),
    ('GearSupply',    ['JctGear'],           ['Gear'],                ''),
    ('ResBToPumps',   ['ResB'],              ['PumpB', 'PumpStby'],   ''),
    ('PumpsToSysB',   ['PumpB', 'PumpStby'], ['JctB'],                '#Accumulator:AccB'),
    ('SysBToFlaps',   ['JctB'],              ['Flaps'],               ''),
    ('SysBToSpl',     ['JctB'],              ['JctSpl'],              '#NonReturn'),
    ('SysAToSpl',     ['JctA'],              ['JctSpl'],              '#NonReturn'),
    ('SplSupply',     ['JctSpl'],            ['Spoilers'],            ''),
    ('SysBToBrakes',  ['JctB'],              ['JctBrk'],              '#Accumulator:AccBrk #NonReturn'),
    ('SysAToBrakes',  ['JctA'],              ['JctBrk'],              '#NonReturn'),
    ('BrkSupply',     ['JctBrk'],            ['Brakes'],              ''),
]

def build():
    L = ["; DO328JET hydraulic power, systems pass 3 (2026-10-06), v2 gear / brakes (v0.53, 2026-10-11) - generated by sys/hyd_model.py; DO NOT EDIT BY HAND.",
         "; FCOM 12-29 / TMJ 29: systems A and B, AC motor pumps on AC BUS 1 / 2 (auto change-over), DC standby pump on system B.",
         "; A pump runs when its pump switch (HYDRAULIC SWITCH:<pump index>, HYDRAULIC_SWITCH_TOGGLE) is on and its CIRCUIT_HYDRAULIC_PUMP is",
         "; powered - the sim keeps the circuit switch in step with the pump switch.  HydLogic.ts sets the pump switches.",
         "Version = 1"]
    for i, (n, c) in enumerate(RESERVOIRS, 1): L.append("Reservoir.%d = Name:%s #MaxCapacity:%g" % (i, n, c))
    for i, (n, p, d, c) in enumerate(PUMPS, 1):
        L.append("Pump.%d = Name:%s #Type:Electric #NormalPressure:%d #NominalDisplacement:%d #Circuit:%s #Mode:Default" % (i, n, p, d, c))
    for i, (n, p, ip, cap) in enumerate(ACCUMULATORS, 1):
        L.append("Accumulator.%d = Name:%s #NormalPressure:%d #InitialPressure:%d #Capacity:%d" % (i, n, p, ip, cap))
    for i, (n, t, mp, fv, dp) in enumerate(ACTUATORS, 1):
        L.append("Actuator.%d = Name:%s #Type:%s #MinimalPressure:%d #DropPressure:%d #FluidVolume:%d" % (i, n, t, mp, dp, fv))
    for i, n in enumerate(JUNCTIONS, 1): L.append("Junction.%d = Name:%s" % (i, n))
    for i, (n, t, x) in enumerate(VALVES, 1): L.append(("Valve.%d = Name:%s #Type:%s " % (i, n, t) + x).strip())
    for i, (n, a, b, x) in enumerate(LINES, 1):
        L.append(("Line.%d = Name:%s #Inputs:%s #Outputs:%s %s" % (i, n, ','.join(a), ','.join(b), x)).rstrip())
    idx = lambda lst: {x[0]: i for i, x in enumerate(lst, 1)}
    return L, dict(pump=idx(PUMPS), accumulator=idx(ACCUMULATORS), reservoir=idx(RESERVOIRS), actuator=idx(ACTUATORS), line=idx(LINES),
                   valve=idx(VALVES), junction={n: i for i, n in enumerate(JUNCTIONS, 1)})

if __name__ == '__main__':
    L, topo = build()
    open(sys.argv[1], 'w').write("\n".join(L)+"\n")
    ts = ["// GENERATED by sys/hyd_model.py - do not edit. Component indices of [HYDRAULICS_SYSTEM_EX1] in systems.cfg.", "/* eslint-disable */"]
    for k, nm in (('pump', 'HPUMP'), ('accumulator', 'HACC'), ('reservoir', 'HRES'), ('actuator', 'HACT'), ('line', 'HLINE'), ('valve', 'HVALVE'), ('junction', 'HJCT')):
        ts.append("export const %s = %s as const;" % (nm, json.dumps(topo[k])))
    open(sys.argv[2], 'w').write("\n".join(ts)+"\n")
