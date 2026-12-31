/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - crew alerting (Fault Warning Computer part of the IAC): EICAS CAS-field messages, Red Warning Panel lights,
// MASTER WARNING / MASTER CAUTION.  EICAS pass, 2026-10-07.
// Sources: FCOM chapter tables "CAS Field and System Messages" (text, colour, inhibits), QRH, TMJ 31 Indicating & Recording
// (FWC: red = RWP + MW + triple chime, amber = MC + single chime, blue = CAS only), all collected in sys/ref/cas_messages.json ->
// shared/CasTable.ts.
//   - Only messages whose condition can be computed from the modelled systems are wired (COND below); the rest of the table waits for
//     its system.  Every condition says where it comes from.
//   - Inhibit phases (FCOM tables, columns 1 / 2 / 3; section 12-31-17-04 with the exact limits is not in our documents, so the limits
//     are INFERRED): 1 = on the ground with both engines not running; 2 = take-off: on the ground with take-off thrust or > 60 kt,
//     until 400 ft AGL or 60 s after lift-off; 3 = landing: below 200 ft radio altitude with the gear down, until < 80 kt on the ground.
//   - A message needs its condition for ON_DELAY (0.5 s, INFERRED de-bounce; some have longer documented delays) before it shows.
//   - MASTER CAUTION / WARNING come on when a new non-inhibited amber / red message appears and stay on until CAS.RESET.
//   - Aural tones (2026-10-09): a new red message counts L:DO328_CAS_NEWW (triple chime), a new amber one L:DO328_CAS_NEWC (single
//     chime) - AuralLogic plays them (TMJ 31 Fig. 31).
//   - v0.31 (cockpit pass): lamps for the model - Red Warning Panel L:DO328_RWP_<key> (TMJ 31 11.2.7-11.2.8: the segments are wired from
//     the sensors / IAC, so no FWC inhibit; powered from DC BUS 1 (CB 5WW) or ESS BUS (CB 1WW); +28 V lamp test) and the glareshield
//     WARN / CAUTN lamps L:DO328_LT_MW / _MC (MASTER WARNING / CAUTION or lamp test, any DC bus).
import { CAS_TABLE, CAS_INDEX, CAS_WORDS } from '../shared/CasTable';
import { readDoors } from '../shared/Doors';
import { AIR, ANN, APU, BRK, CAS, CPCS, ELEC, ENG, FAIL, FIRE, FUEL, GEARX, HYD, ICE, LEVER, LT, NWS, OH, OXY, REV, SPS, tlaPct } from '../shared/LVars';
import { NwsLogic } from './NwsLogic';
import { BALANCE_LB, ASYM_LB, FEED_LOW_LB, RF } from '../shared/Fuel';
import { LTX, OHX } from '../shared/OhGen';
import { ac, dc, lampPower, num, setL } from '../shared/SimUtil';
import { SENS } from './SensorPowerLogic';

const ON_DELAY = 500;
/** RWP segments: [table index, lamp key] (TMJ 31 Fig. 42) */
const RWP_IDX: [number, string][] = CAS_TABLE.map((m, n): [number, string] => [n, m.k]).filter(e => e[1].startsWith('RWP_'))
  .map(([n, k]): [number, string] => [n, k.slice(4)]);

interface Ctx {
  now: number; wow: boolean; lampTest: boolean;
  doors: ReturnType<typeof readDoors>;
  n1: [number, number]; n2: [number, number]; itt: [number, number]; oilP: [number, number]; oilT: [number, number];
  tla: [number, number]; starting: [boolean, boolean];
  comb: [boolean, boolean]; ff: [number, number]; cut: [boolean, boolean];      // v0.26: ENG FAIL inputs
}
type Cond = (c: Ctx) => boolean;
/** lamp L:var (already includes lamp power) - ignored during the annunciator lamp test */
const lamp = (c: Ctx, lv: string): boolean => !c.lampTest && num(lv) > 0.5;

/** v0.53: a condition that must hold for `ms` (the CAS tables' own debounces, on top of ON_DELAY) */
const holdT: Record<string, number> = {};
const held = (k: string, cond: boolean, ms: number): boolean => {
  if (!cond) { delete holdT[k]; return false; }
  const now = Date.now(); if (holdT[k] === undefined) { holdT[k] = now; }
  return now - holdT[k] >= ms;
};
/** v0.53: FLAP CTRL FAIL from the flap control unit's pressure gate - system B below 2600 psi while the flaps travel stops them, they run
 *  again above 2900 psi (QRH p109 [5-8]; the EX1 flap actuator is gated the same way, sys/hyd_model.py v2) */
let flapGate = false;
function flapGateFail(): boolean {
  // the crew's lever (FailLogic: = the sim handle unless the flaps are held) and the real B pressure - the FCU has its own pressure
  // switch, so a pulled transducer CB (P_B reads 0 / INOP) does not trip it (v0.53 review)
  const det = [0, 12, 20, 32][Math.max(0, Math.min(3, Math.round(num(LEVER.FLAP))))];
  const moving = Math.abs(num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees') - det) > 1;
  const pB = num(HYD.P_B_SYS);
  if (moving && pB < 2600) { flapGate = true; } else if (!moving || pB > 2900) { flapGate = false; }
  return flapGate;
}
const brkMon = (bit: number): boolean => (Math.round(num(HYD.BRK_MON)) & bit) !== 0;
const pbrkTo = (c: Ctx): boolean => c.wow && num(BRK.EP_ON) > 0.5 && Math.max(c.tla[0], c.tla[1]) >= tlaPct(36);
const nlgDownLocked = (): boolean => num('GEAR CENTER POSITION', 'percent over 100') > 0.99;
const BRK_TS = ['L:DO328_BRK_T_LOB', 'L:DO328_BRK_T_LIB', 'L:DO328_BRK_T_RIB', 'L:DO328_BRK_T_ROB'];

/** condition per CasTable key (pair [L, R] via the side helper) */
const COND: Record<string, Cond> = {
  // ---------------------------------------------------------------- red warnings (Red Warning Panel)
  RWP_DOORS: c => c.doors.some(d => d.open || d.sens1 || d.sens2),               // F-DOORS p4: any door not locked / sensor disagree
  RWP_CAB_ALT: () => num(AIR.CAB_WARN) > 0.5,                                    // F-AC: 9500 +/- 200 ft - controller or backup module discrete (v0.50)
  RWP_OXYGEN: () => num(OXY.CREW_LOW) > 0.5 || num(OXY.PAX_LOW) > 0.5,           // F-OX p2: crew LP switch < 33 psi, or pax LP (activated, > 14,000 ft)
  RWP_L_OIL_PRS: c => c.oilP[0] < 20, RWP_R_OIL_PRS: c => c.oilP[1] < 20,       // TMJ 77: < 20 psid
  RWP_LH_ENG_FIRE: () => num(FIRE.WARN_LH) > 0.5, RWP_RH_ENG_FIRE: () => num(FIRE.WARN_RH) > 0.5,
  RWP_APU_FIRE: () => num(FIRE.WARN_APU) > 0.5, RWP_CARG_FIRE: () => num(FIRE.WARN_CARGO) > 0.5,
  // T/O CONF (TMJ 31: flap, spoiler, stab trim, parking brake inputs): take-off power on the ground with flaps not at 12 / 20,
  // spoilers out, parking brake set or pitch trim outside the green T/O range (30-70 %)
  // v0.84 (the author after landing 2026-10-19: 'TO config test is currently inop'; QRH Taxi: 'T/O CONFIG Warning ... TEST'): the pedestal
  // TEST T/O CONF button (L:DO328_TOCONF_TEST, held) stands in for the take-off power input, so the warning shows if the aircraft is
  // not in take-off configuration - INFERRED (the TMJ only names the button)
  RWP_T_O_CONF: c => {
    const test = num('L:DO328_TOCONF_TEST') > 0.5;
    if (!c.wow || (!test && Math.max(c.tla[0], c.tla[1]) < tlaPct(36))) { return false; }   // v0.26b: T/O config cam switch 36 deg TLA (TMJ 76)
    const fl = num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees');
    const flapsOk = Math.abs(fl - 12) < 1.5 || Math.abs(fl - 20) < 1.5;
    const trim = (num('ELEVATOR TRIM PCT', 'percent over 100') + 1) * 50;           // 0..100 %, ESTIMATED mapping
    return !flapsOk || num('SPOILERS HANDLE POSITION', 'percent') > 5 || num('BRAKE PARKING POSITION', 'bool') > 0.5 || num(BRK.EP_ON) > 0.5 ||
      trim < 30 || trim > 70;
  },
  // ---------------------------------------------------------------- APU (F-APU p1-2)
  APU_FAIL: () => num(APU.FAULT) > 0 && num(OH.APU_MASTER) > 0.5,
  APU_LIMIT_EXCEED: () => num(APU.LIMIT) > 0.5,
  APU_START_STOP: () => { const s = num(APU.STATE); return s === 1 || s === 3; },
  // ---------------------------------------------------------------- doors (F-DOORS p4)
  DOOR_SWITCH_FAIL: c => c.doors.some(d => d.sens1 || d.sens2),
  // ---------------------------------------------------------------- electrical (TMJ 24 13.1 / QRH): bus bands 18-32 V DC, 98-132 V AC
  DC_BUS_1_FAIL: () => !dc('DC_BUS_1'), DC_BUS_2_FAIL: () => !dc('DC_BUS_2'), ESS_BUS_FAIL: () => !dc('ESS_BUS'),
  NON_ESS_1_FAIL: () => !dc('NON_ESS_1'), NON_ESS_2_FAIL: () => !dc('NON_ESS_2'),
  L_DC_GEN_FAIL: c => lamp(c, LT.GEN_LH_FAIL), R_DC_GEN_FAIL: c => lamp(c, LT.GEN_RH_FAIL), APU_GEN_FAIL: c => lamp(c, LT.GEN_APU_FAIL),
  BATT_1_FAIL: c => lamp(c, LT.BAT_1_FAIL), BATT_2_FAIL: c => lamp(c, LT.BAT_2_FAIL),
  L_ALT_FAIL: c => lamp(c, LT.ALT_LH_FAIL), R_ALT_FAIL: c => lamp(c, LT.ALT_RH_FAIL),
  INV_1_FAIL: c => lamp(c, LT.INV_1_FAIL), INV_2_FAIL: c => lamp(c, LT.INV_2_FAIL),
  INV_BUS_1_FAIL: () => num(OH.INV_1) > 0.5 && !ac('AC115_BUS_1'), INV_BUS_2_FAIL: () => num(OH.INV_2) > 0.5 && !ac('AC115_BUS_2'),
  TRU_FAIL: () => num(FAIL.TRU) > 0.5,
  // ---------------------------------------------------------------- fuel (F-FUEL CAS table)
  FUEL_ELPMP_FAIL: c => lamp(c, LT.ELPMP_LH_FAIL) || lamp(c, LT.ELPMP_RH_FAIL),
  FUEL_JETPMP_FAIL: c => lamp(c, LT.JETPMP_LH_FAIL) || lamp(c, LT.JETPMP_RH_FAIL),
  FUEL_XFEED_ACTIVE: () => num(FUEL.XFEED_POS) > 0.02, FUEL_XFEED_FAIL: () => num(FUEL.XFEED_FAIL) > 0.5,
  L_FUEL_LEVEL_LOW: () => num(FUEL.LOW_L) > 0.5, R_FUEL_LEVEL_LOW: () => num(FUEL.LOW_R) > 0.5,
  L_FUEL_SOV_CLSD: c => lamp(c, LT.FUEL_SOV_LH_CLOSED), R_FUEL_SOV_CLSD: c => lamp(c, LT.FUEL_SOV_RH_CLOSED),
  // v0.51 fuel pass (TankLogic / RefuelLogic): feeder levels, imbalance, refuel panel connect valve (F-FU p5-6)
  // v0.54: FEED TANK LOW comes from the feeder unit of the gauging - not with QTY FAIL (INFERRED); imbalance from the indicated quantities
  L_FEED_TANK_LOW: () => feed('L') < FEED_LOW_LB && !fqBit(FUEL.QTY_FAIL, 1), R_FEED_TANK_LOW: () => feed('R') < FEED_LOW_LB && !fqBit(FUEL.QTY_FAIL, 2),
  FUEL_BALANCE: () => imbal() > BALANCE_LB, FUEL_ASYM: () => imbal() > ASYM_LB,
  // v0.54 fuel quantity gauging (FqLogic; F-FU p6-7)
  L_FUEL_QTY_FAIL: () => fqBit(FUEL.QTY_FAIL, 1), R_FUEL_QTY_FAIL: () => fqBit(FUEL.QTY_FAIL, 2),
  L_FUEL_QTY_ACCUR: () => fqBit(FUEL.QTY_ACCUR, 1), R_FUEL_QTY_ACCUR: () => fqBit(FUEL.QTY_ACCUR, 2),
  L_FUEL_CONTAMIN: () => fqBit(FUEL.CONTAM, 1), R_FUEL_CONTAMIN: () => fqBit(FUEL.CONTAM, 2),
  L_FUEL_LOW_FAIL: () => fqBit(FUEL.LOW_FAIL, 1), R_FUEL_LOW_FAIL: () => fqBit(FUEL.LOW_FAIL, 2),
  FUEL_CONN_VLV_OPEN: () => num(RF.CONN) > 0.5 || (num(RF.MASTER) > 0.5 && num(RF.POWER) > 0.5),   // MASTER ON shows it regardless (F-FU p3)
  // ---------------------------------------------------------------- hydraulics (F-HYD CAS table)
  HYD_A_PMP_FAIL: () => num(HYD.PMP_A_FAIL) > 0.5, HYD_B_PMP_FAIL: () => num(HYD.PMP_B_FAIL) > 0.5,
  HYD_A_PMP_INOP: () => num(OH.HYD_SYS_A) < 0.5 || num(HYD.PMP_A_SRC) < 0.5,
  HYD_B_PMP_INOP: () => num(OH.HYD_SYS_B) < 0.5 || num(HYD.PMP_B_SRC) < 0.5,
  // v0.53: PRSS LOW < 1813 psi 1 s or transducer invalid with the pump relay on; PRSS HIGH > 3189 psi 2 s (F-HYD p2-3, T-HYD p39)
  HYD_A_PRSS_LOW: () => held('pla', num(HYD.P_A) < 1813 && (num(HYD.P_A_INOP) < 0.5 || num(HYD.PMP_A_SRC) > 0.5), 1000),
  HYD_B_PRSS_LOW: () => held('plb', num(HYD.P_B) < 1813 && (num(HYD.P_B_INOP) < 0.5 || num(HYD.PMP_B_SRC) > 0.5), 1000),
  HYD_A_PRSS_HIGH: () => held('pha', num(HYD.P_A) > 3189, 2000), HYD_B_PRSS_HIGH: () => held('phb', num(HYD.P_B) > 3189, 2000),
  HYD_A_QTY_LOW: () => Math.round(num(HYD.RES_A)) === 1, HYD_B_QTY_LOW: () => Math.round(num(HYD.RES_B)) === 1,
  HYD_A_QTY_FAIL: () => Math.round(num(HYD.RES_A)) === 2, HYD_B_QTY_FAIL: () => Math.round(num(HYD.RES_B)) === 2,
  HYD_A_TEMP_HIGH: () => (Math.round(num(HYD.TEMP_HIGH)) & 1) !== 0, HYD_B_TEMP_HIGH: () => (Math.round(num(HYD.TEMP_HIGH)) & 2) !== 0,
  HYD_STBY_PMP_OFF: () => Math.round(num(OH.HYD_STBY)) === -1,
  HYD_STBY_PMP_CONT: () => Math.round(num(HYD.STBY_ST)) === 3,       // CONT, relay on, pressure > 1850 psi (below: FAIL, F-HYD p4)
  HYD_STBY_PMP_FAIL: () => num(HYD.STBY_FAIL) > 0.5,
  // v0.53 brake supply monitors (HydLogic, T-LG p100) and the E/P brake accumulator (BrakeLogic)
  ALT_BRK_ON: () => brkMon(1), ALT_BRK_FAIL: () => brkMon(2), NORM_BRK_FAIL: () => brkMon(4), BRK_COV_FAIL: () => brkMon(8),
  E_P_BRK_ACCU_PRSS: () => num(HYD.P_BRK) < 1958,
  // ---------------------------------------------------------------- ice and rain (F-ICE CAS table)
  // traffic + weather build: EGPWS / TCAS (TMJ 34 17.9 / 13.5.8): no power (115 V AC BUS 1) or the EGPWS functional test
  GPWS_FAIL: () => !ac('AC115_BUS_1') || num('L:DO328_GPWS_MODE') === 10, WINDSHEAR_FAIL: () => !ac('AC115_BUS_1') || num('L:DO328_GPWS_MODE') === 10,
  // v1.32 (UHQ photo: FGC WSHR FAIL shown with WINDSHEAR FAIL): the FGC's windshear guidance needs the windshear detection - INFERRED
  FGC_WSHR_FAIL: () => !ac('AC115_BUS_1') || num('L:DO328_GPWS_MODE') === 10,
  // v1.90 (s3 squawk 9, YokeLogic): AP elevator servo load beyond the mistrim threshold for 10 s (+1 NOSE UP = servo holding nose-down);
  // AP engaged with the main elevator trim unpowered / locked out
  EL_MISTRIM_NOSE_UP: () => num('L:DO328_AP_MISTRIM') > 0.5, EL_MISTRIM_NOSE_DN: () => num('L:DO328_AP_MISTRIM') < -0.5,
  EL_TRIM_FAIL: () => num('L:DO328_AP_TRIM_FAIL') > 0.5,
  TCAS_FAIL: () => Math.round(num('L:DO328_TCAS_MODE')) === 0,
  ICE_DETECTED: () => num(ICE.DETECTED) > 0.5, AIRFOIL_DEICE_FAIL: () => num(ICE.BOOTS_FAIL) > 0.5,
  ICE_DETECTOR_FAIL: () => num(FAIL.ICE_DET) > 0.5 || num(ICE.DET_UNPWR) > 0.5,   // v0.22: also an unpowered detector
  PITOT_1_HEAT_FAIL: c => lamp(c, LT.PROBES_1_FAIL) || lamp(c, LT.PROBES_1_OFF),
  PITOT_2_HEAT_FAIL: c => lamp(c, LT.PROBES_2_FAIL) || lamp(c, LT.PROBES_2_OFF),
  PITOT_S_HEAT_FAIL: c => lamp(c, LT.PROBES_STBY_FAIL) || lamp(c, LT.PROBES_STBY_OFF),
  PITOT_HEAT_OFF: c => lamp(c, LT.PROBES_1_OFF) || lamp(c, LT.PROBES_2_OFF) || lamp(c, LT.PROBES_STBY_OFF),
  WSHLD_HEAT_FAIL: c => lamp(c, LT.WSHLD_1_FAIL) || lamp(c, LT.WSHLD_2_FAIL),
  L_ELEV_HEAT_FAIL: c => lamp(c, LT.HORN_LH_FAIL), R_ELEV_HEAT_FAIL: c => lamp(c, LT.HORN_RH_FAIL),
  // ---------------------------------------------------------------- air conditioning / pressurization / oxygen
  // v0.50 air systems pass 2 (AirLogic: BleedLogic / EcsLogic / CpcsLogic / OxyLogic) - triggers per F-AC p5-7, F-PN p2-3, F-OX p2
  L_PACK_INOP: () => num(OHX.PACK_LH) < 0.5 || num(AIR.DUCT_L) < 8, R_PACK_INOP: () => num(OHX.PACK_RH) < 0.5 || num(AIR.DUCT_R) < 8,   // no bleed to the pack
  L_PACK_FAIL: () => num(AIR.PACK_FAIL_L) > 0.5, R_PACK_FAIL: () => num(AIR.PACK_FAIL_R) > 0.5,   // bleed OVHT / OVPRSS lockout or pack OVHT
  AIR_COND_ON: c => c.wow && ((num(AIR.BLEED_L) > 0.5 && num(OHX.PACK_LH) > 0.5) || (num(AIR.BLEED_R) > 0.5 && num(OHX.PACK_RH) > 0.5)),
  HX_FAN_FAIL: () => num(AIR.HX_FAN_FAIL_L) > 0.5 || num(AIR.HX_FAN_FAIL_R) > 0.5,
  REC_FAN_FAIL: () => Math.round(num(AIR.REC_FAN_FAIL)) !== 0,
  EFIS_FAN_FAIL: c => lamp(c, LTX.FAN_EFIS_FAIL), AVIONIC_FAN_FAIL: c => lamp(c, LTX.FAN_AVIONIC_FAIL),
  CPCS_CTRL_MODE_MAN: () => { const ph = Math.round(num(AIR.CPCS_PHASE)); return ph === 5 || ph === 6; },   // mode discrete open (MAN or no controller)
  NO_VALID_LAND_ELEV: () => Math.round(num(AIR.ELEV_DISP)) === 2,
  CAB_DIFF_PRSS: () => num(CPCS.DIFF) > 0.5,
  CPCS_MISCOMPARE: () => num(CPCS.MISCOMPARE) > 0.5,
  OXY_PAX_OFF: () => Math.round(num(AIR.OXY_PAX)) === 0,
  OXY_QTY_LOW: () => num(OXY.QTY_LOW) > 0.5,
  OXY_QTY_FAIL: () => num(OXY.QTY_FAIL_1) > 0.5 || num(OXY.QTY_FAIL_2) > 0.5,
  OXY_DROP_OUT_AUTO: () => num(OXY.DROP_OUT_AUTO) > 0.5,
  BLEED_SOV_FAIL: () => (Math.round(num(AIR.SOV_FAIL)) & 31) !== 0, X_BLEED_FAIL: () => (Math.round(num(AIR.SOV_FAIL)) & 32) !== 0,
  APU_BLEED_LEAK: () => num(AIR.APU_LEAK) > 0.5,
  EXT_AIR_OVPRSS: () => num(AIR.DUCT_L) > 62 || num(AIR.DUCT_R) > 62,          // ATS duct > 62 psi (F-PN p2)
  // ---------------------------------------------------------------- engines (TMJ 77 p12-31, no exceedance timers yet)
  L_ENG_EXCEEDED: c => exceeded(c, 0), R_ENG_EXCEEDED: c => exceeded(c, 1),
  // ENG FAIL (CAS list): uncommanded shutdown in flight (N2 2 % below flight idle or fuel flow below 70 pph) or the power lever at
  // CUT OFF.  v0.26 (the author: 'Occasional ENG 1 and 2 fail message when advancing from idle power in flight'): v0.25 used 'N2 < 63 % with
  // the lever above idle' - the sim's in-flight idle N2 is ~52-58 % (no FADEC flight-idle floor), so every advance from idle showed
  // ENG FAIL while the engine spooled up.  Now: no combustion, fuel flow < 70 pph, N2 run down below 42 % (below any sim idle), or CUT OFF.
  L_ENG_FAIL: c => engFail(c, 0), R_ENG_FAIL: c => engFail(c, 1),
  // ---------------------------------------------------------------- ground spoilers (v0.26b, GndSpoilerLogic): NOT STOW = a spoiler out
  // in the air or with take-off power on the ground; OFF = button out with the gear lever down (QRH)
  GND_SPOIL_NOT_STOW: c => num('SPOILERS HANDLE POSITION', 'percent') > 5 && (!c.wow || Math.max(c.tla[0], c.tla[1]) >= tlaPct(36)),
  GND_SPOILER_OFF: () => num('L:DO328_GSP_OFF') > 0.5 && num(LEVER.GEAR) > 0.5,
  // ---------------------------------------------------------------- stall warning / prevention (v0.29, SpsLogic FAULT bits: side
  // unpowered - LH ESS BUS + CB A19, RH / pusher NON ESS 2 - or its AOA probe failed; the pusher needs both sides)
  L_SHAKER_FAIL: () => (num(SPS.FAULT) & 1) !== 0,
  R_SHAKER_FAIL: () => (num(SPS.FAULT) & 2) !== 0,
  PUSHER_FAIL: () => (num(SPS.FAULT) & 4) !== 0,
  L_AOA_FAIL: () => (num(SPS.FAULT) & 8) !== 0,
  R_AOA_FAIL: () => (num(SPS.FAULT) & 16) !== 0,
  // ---------------------------------------------------------------- landing gear
  // v0.53: P-BRK ON from the park brake pressure switch (E/P-BRK ON, BrakeLogic): amber with T/O power on the ground, blue otherwise
  P_BRK_ON: c => pbrkTo(c), P_BRK_ON_S: c => num(BRK.EP_ON) > 0.5 && !pbrkTo(c),
  LDG_EMG_ACTIVATED: () => num(GEARX.EMG) > 0.5,                    // v0.53: the pedestal LDG EMG handle (GearLogic, bypass microswitch 4DX)
  // v0.53 anti-skid (BrakeLogic: 0 ok, 1 DEGR, 2 FAIL, 3 = the 2 s power-up test - page only), BTMS, nosewheel steering (NwsLogic)
  NORM_ANTISKID_FAIL: () => Math.round(num(BRK.ASKID_NORM)) === 2, NORM_ANTISKID_DEGR: () => Math.round(num(BRK.ASKID_NORM)) === 1,
  ALT_ANTISKID_FAIL: () => Math.round(num(BRK.ASKID_ALT)) === 2, ALT_ANTISKID_DEGR: () => Math.round(num(BRK.ASKID_ALT)) === 1,
  BRK_TEMP_HIGH: () => num(BRK.T_FAIL) < 0.5 && BRK_TS.some(k => num(k) > 225),
  BRK_TEMP_FAIL: () => num(BRK.T_FAIL) > 0.5, BRK_MAINT: () => num(BRK.MAINT) > 0.5,
  NWS_FAIL: () => (Math.round(num(NWS.FAIL)) & 1) !== 0, NWS_BYPASS_FAIL: () => (Math.round(num(NWS.FAIL)) & 2) !== 0,
  NWS_INOP: () => nlgDownLocked() && num(NWS.OFF) > 0.5,
  NWS_HIGH: () => NwsLogic.highAmber(),
  NWS_HIGH_S: () => num(NWS.HIGH) > 0.5 && num('CONTACT POINT IS ON GROUND:0', 'bool') > 0.5 && !NwsLogic.highAmber(),
  // v0.41 reversionary control panel (Autoflight CAS table, blue status): knob off NORM -> both sides on one source
  CAT2_SG_REV: () => Math.abs(num(REV.SG)) > 0.5, CAT2_ADC: () => Math.abs(num(REV.ADC)) > 0.5 || num(FAIL.ADC_1) > 0.5 || num(FAIL.ADC_2) > 0.5,   // v0.47: 'in reversion or failed'
  CAT2_ATT_HDG: () => Math.abs(num(REV.ATT)) > 0.5, FGC_ATT_HDG_DATA: () => Math.abs(num(REV.ATT)) > 0.5 || num(FAIL.AHRS_1) > 0.5 || num(FAIL.AHRS_2) > 0.5,   // 'single source AHRS data'
  // ---------------------------------------------------------------- v0.47 Failures app: sensors, pressurization, bleed ducts, flaps
  // v0.48 (SensorPowerLogic): also no power at all (breakers) while the FWC has power; ON AUX / NO AUX from the AHRS supplies
  ADC_1_FAIL: () => num(FAIL.ADC_1) > 0.5 || sensUnpowered('ADC', 1), ADC_2_FAIL: () => num(FAIL.ADC_2) > 0.5 || sensUnpowered('ADC', 2),
  AHRS_1_FAIL: () => num(FAIL.AHRS_1) > 0.5 || sensUnpowered('AHRS', 1), AHRS_2_FAIL: () => num(FAIL.AHRS_2) > 0.5 || sensUnpowered('AHRS', 2),
  AHRS_1_ON_AUX: () => Math.round(num(SENS.AHRS_PWR + 1)) === 2, AHRS_2_ON_AUX: () => Math.round(num(SENS.AHRS_PWR + 2)) === 2,
  AHRS_1_NO_AUX: () => Math.round(num(SENS.AHRS_PWR + 1)) === 1 && num('L:DO328_AHRS_AUX_1') < 0.5,
  AHRS_2_NO_AUX: () => Math.round(num(SENS.AHRS_PWR + 2)) === 1 && num('L:DO328_AHRS_AUX_2') < 0.5,
  FGC_MADC_DATA: () => num(FAIL.ADC_1) > 0.5 || num(FAIL.ADC_2) > 0.5,
  CPCS_AUTO_FAIL: () => num(CPCS.AUTO_FAIL) > 0.5,
  L_BLEED_LEAK: () => (Math.round(num(AIR.BLEED_FAULT_L)) & 4) !== 0, R_BLEED_LEAK: () => (Math.round(num(AIR.BLEED_FAULT_R)) & 4) !== 0,   // leak loops (BleedLogic)
  FLAP_CTRL_FAIL: () => num(FAIL.FLAPS) > 0.5 || flapGateFail(),
};
const feed = (s: 'L' | 'R'): number => num(s === 'L' ? FUEL.Q_FEED_L : FUEL.Q_FEED_R);
const wingLb = (s: 'L' | 'R'): number => s === 'L' ? num(FUEL.Q_FEED_L) + num(FUEL.Q_OUTER_L) + num(FUEL.Q_INNER_L) : num(FUEL.Q_FEED_R) + num(FUEL.Q_OUTER_R) + num(FUEL.Q_INNER_R);
const fqBit = (k: string, b: number): boolean => (Math.round(num(k)) & b) !== 0;
/** v0.54: imbalance from the quantities the EICAS has (gauged or calculated); none while a wing shows dashes */
const imbal = (): number => {
  if (Math.round(num(FUEL.FQ_MODE_L)) === 1 || Math.round(num(FUEL.FQ_MODE_R)) === 1) { return 0; }
  const anyFq = num(FUEL.FQ_L) > 0 || num(FUEL.FQ_R) > 0;
  return anyFq ? Math.abs(num(FUEL.FQ_L) - num(FUEL.FQ_R)) : Math.abs(wingLb('L') - wingLb('R'));
};
/** v0.48: sensor without any power while the FWC (ESS BUS / DC BUS 1) has power */
function sensUnpowered(k: 'ADC' | 'AHRS', n: number): boolean {
  return num((k === 'ADC' ? SENS.ADC_PWR : SENS.AHRS_PWR) + n) < 0.5 && (dc('ESS_BUS') || dc('DC_BUS_1'));
}
function engFail(c: Ctx, i: number): boolean {
  return !c.wow && (c.cut[i] || !c.comb[i] || c.ff[i] < 70 || c.n2[i] < 42);
}
function exceeded(c: Ctx, i: number): boolean {
  const ittMax = c.starting[i] ? 950 : 920;
  return c.n1[i] > 106 || c.n2[i] > 106 || c.itt[i] > ittMax || c.oilT[i] > 143.5 || c.oilP[i] > 220;
}

export class CasLogic {
  private since: number[] = CAS_TABLE.map(() => 0);        // condition true since (ms), 0 = false
  private shown: boolean[] = CAS_TABLE.map(() => false);
  private words: number[] = new Array(CAS_WORDS).fill(-1);
  private seq = 0;
  private newW = 0; private newC = 0;
  private phase = 0;
  private toStart = 0;          // take-off phase: lift-off time (0 = still on the ground)
  private inTo = false;
  private inLdg = false;
  private warned = false;
  private lt: Record<string, number> = {};

  constructor() {
    const missing = Object.keys(COND).filter(k => CAS_INDEX[k] === undefined);
    if (missing.length) { console.error('[DO328 CAS] conditions without a table entry: ' + missing.join(', ')); }
  }

  public update(): void {
    const now = Date.now();
    const e = (v: string, i: number, u: string): number => num(`${v}:${i}`, u);
    const pair = (v: string, u: string): [number, number] => [e(v, 1, u), e(v, 2, u)];
    const c: Ctx = {
      now, wow: num('SIM ON GROUND', 'bool') > 0.5, lampTest: num(ELEC.LAMP_TEST) > 0.5, doors: readDoors(),
      n1: pair('TURB ENG N1', 'percent'), n2: pair('TURB ENG N2', 'percent'), itt: [e('TURB ENG ITT', 1, 'celsius') + num(ENG.ITT_ADD_1), e('TURB ENG ITT', 2, 'celsius') + num(ENG.ITT_ADD_2)],   // v1.83: + stall heat
      oilP: pair('GENERAL ENG OIL PRESSURE', 'psi'), oilT: pair('GENERAL ENG OIL TEMPERATURE', 'celsius'),
      tla: [num(ENG.TLA_1), num(ENG.TLA_2)],                        // v0.26b: thrust lever % (FadecLogic)
      starting: [num('L:DO328_ENG_START_L') > 0, num('L:DO328_ENG_START_R') > 0],
      comb: [e('GENERAL ENG COMBUSTION', 1, 'bool') > 0.5, e('GENERAL ENG COMBUSTION', 2, 'bool') > 0.5],
      ff: pair('TURB ENG FUEL FLOW PPH', 'pounds per hour'),
      cut: [e('GENERAL ENG MIXTURE LEVER POSITION', 1, 'percent') < 50, e('GENERAL ENG MIXTURE LEVER POSITION', 2, 'percent') < 50],   // CUT OFF = sim mixture
    };
    this.phase = this.flightPhase(c);
    const bit = this.phase > 0 ? 1 << (this.phase - 1) : 0;
    let newC = false, newW = false;
    const words: number[] = new Array(CAS_WORDS).fill(0);
    CAS_TABLE.forEach((m, n) => {
      const f = COND[m.k];
      let on = false;
      if (f) { try { on = f(c); } catch (err) { if (!this.warned) { this.warned = true; console.error('[DO328 CAS] ' + m.k, err); } } }
      if (on) { if (!this.since[n]) { this.since[n] = now; } } else { this.since[n] = 0; }
      const show = on && now - this.since[n] >= ON_DELAY && (m.i & bit) === 0;
      if (show && !this.shown[n]) { if (m.l === 'C') { newC = true; } if (m.l === 'W') { newW = true; } }
      this.shown[n] = show;
      if (show) { words[Math.floor(n / 30)] |= 1 << (n % 30); }
    });
    let changed = false;
    for (let w = 0; w < CAS_WORDS; w++) {
      if (words[w] !== this.words[w]) { this.words[w] = words[w]; setL(CAS.word(w), words[w]); changed = true; }
    }
    if (changed) { this.seq = (this.seq + 1) % 100000; setL(CAS.SEQ, this.seq); }
    let mc = num(CAS.MC) > 0.5, mw = num(CAS.MW) > 0.5;
    if (num(CAS.RESET) > 0.5) { setL(CAS.MC, 0); setL(CAS.MW, 0); setL(CAS.RESET, 0); mc = false; mw = false; }
    if (newC) { setL(CAS.MC, 1); mc = true; this.newC++; setL(CAS.NEW_C, this.newC); }
    if (newW) { setL(CAS.MW, 1); mw = true; this.newW++; setL(CAS.NEW_W, this.newW); }   // aural pass: chime counters (AuralLogic)
    setL(CAS.PHASE, this.phase);
    // v0.31: lamps for the model (see the header)
    const rwpPwr = dc('DC_BUS_1') || dc('ESS_BUS'), lp = lampPower();
    for (const [n, key] of RWP_IDX) {
      this.lamp(ANN.rwp(key), rwpPwr && (c.lampTest || (this.since[n] > 0 && now - this.since[n] >= ON_DELAY)));
    }
    this.lamp(ANN.MW, lp && (mw || c.lampTest));
    this.lamp(ANN.MC, lp && (mc || c.lampTest));
  }

  private lamp(lv: string, on: boolean): void {
    const v = on ? 1 : 0;
    if (this.lt[lv] !== v) { this.lt[lv] = v; setL(lv, v); }
  }

  /** inhibit phase (INFERRED limits - see the header) */
  private flightPhase(c: Ctx): number {
    const running = c.n2[0] > 50 || c.n2[1] > 50;
    const gs = num('GROUND VELOCITY', 'knots'), agl = num('PLANE ALT ABOVE GROUND', 'feet');
    // take-off: armed on the ground with T/O thrust or > 60 kt; ends 400 ft AGL or 60 s after lift-off
    if (c.wow) {
      this.toStart = 0;
      this.inTo = running && (Math.max(c.tla[0], c.tla[1]) >= 80 || gs > 60) && !this.inLdg;
    } else if (this.inTo) {
      if (!this.toStart) { this.toStart = c.now; }
      if (agl > 400 || c.now - this.toStart > 60000) { this.inTo = false; }
    }
    // landing: below 200 ft radio altitude, gear down, descending; ends below 80 kt on the ground
    const gearDown = num('GEAR HANDLE POSITION', 'bool') > 0.5;
    if (!c.wow && !this.inTo && gearDown && num('RADIO HEIGHT', 'feet') < 200 && num('VERTICAL SPEED', 'feet per minute') < 0) { this.inLdg = true; }
    if (this.inLdg && ((c.wow && gs < 80) || (!c.wow && num('RADIO HEIGHT', 'feet') > 400))) { this.inLdg = false; }
    if (this.inTo) { return 2; }
    if (this.inLdg) { return 3; }
    if (c.wow && !running) { return 1; }
    return 0;
  }
}

/** keys of the table that have a condition (EFB / documentation) */
export const CAS_WIRED = Object.keys(COND);
