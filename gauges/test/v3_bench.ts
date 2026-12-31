// Offline test of the v3 overhead-completion logic: CbLogic, FireLogic, EngLogic, AirLogic, LightLogic, MiscLogic (+ CB hooks in
// FuelLogic).  Mock SimVar + clock; bus voltages set directly; crude engine model (N2 follows the sim starter / combustion).
// Run: esbuild --bundle --platform=node test/v3_bench.ts --outfile=test/v3_bench.js && node test/v3_bench.js
import { CbLogic } from '../ts/src/systems/CbLogic';
import { FireLogic } from '../ts/src/systems/FireLogic';
import { ATS_ENGAGE, EngLogic, SND_END, VALVE_CLOSE_S, VALVE_OPEN_S, startSndVar } from '../ts/src/systems/EngLogic';
import { AirLogic } from '../ts/src/systems/AirLogic';
import { LightLogic } from '../ts/src/systems/LightLogic';
import { MiscLogic } from '../ts/src/systems/MiscLogic';
import { FuelLogic } from '../ts/src/systems/FuelLogic';
import { BUS, CIRC } from '../ts/src/shared/ElecTopology';
import { AIR, APU, ELEC, ENG, FAIL, FIRE, FUEL, LTS, MISC } from '../ts/src/shared/LVars';
import { LTX, OHX, OH_DEFAULTS } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const ev: string[] = [];
const TOG: Record<string, string> = {
  'K:TOGGLE_BEACON_LIGHTS': 'LIGHT BEACON', 'K:TOGGLE_NAV_LIGHTS': 'LIGHT NAV', 'K:STROBES_TOGGLE': 'LIGHT STROBE', 'K:TOGGLE_LOGO_LIGHTS': 'LIGHT LOGO',
  'K:TOGGLE_WING_LIGHTS': 'LIGHT WING', 'K:TOGGLE_TAXI_LIGHTS': 'LIGHT TAXI', 'K:LANDING_LIGHTS_TOGGLE': 'LIGHT LANDING',
  'K:TOGGLE_RECOGNITION_LIGHTS': 'LIGHT RECOGNITION', 'K:TOGGLE_CABIN_LIGHTS': 'LIGHT CABIN',
  'K:CABIN_SEATBELTS_ALERT_SWITCH_TOGGLE': 'CABIN SEATBELTS ALERT SWITCH', 'K:CABIN_NO_SMOKING_ALERT_SWITCH_TOGGLE': 'CABIN NO SMOKING ALERT SWITCH',
  'K:PRESSURIZATION_PRESSURE_DUMP_SWITCH': 'PRESSURIZATION DUMP SWITCH', 'K:TOGGLE_STARTER1': 'GENERAL ENG STARTER:1', 'K:TOGGLE_STARTER2': 'GENERAL ENG STARTER:2',
  'K:TOGGLE_FUEL_VALVE_ENG1': 'GENERAL ENG FUEL VALVE:1', 'K:TOGGLE_FUEL_VALVE_ENG2': 'GENERAL ENG FUEL VALVE:2',
};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; }
    else if (TOG[n]) { V[TOG[n]] = V[TOG[n]] ? 0 : 1; ev.push(n); }
    else if (n.startsWith('K:SET_STARTER') && n.endsWith('_HELD')) { V[`GENERAL ENG STARTER:${n.charAt(13)}`] = v ? 1 : 0; ev.push(`${n}=${v}`); }
    else if (n.startsWith('K:TURBINE_IGNITION_SWITCH_SET')) { V[`TURB ENG IGNITION SWITCH EX1:${n.slice(-1)}`] = v; }
    else if (n.startsWith('K:LIGHT_POTENTIOMETER_')) { V['POT' + n.split('_')[2]] = v; }
    else if (n.startsWith('K:')) { ev.push(`${n}=${v}`); }
    else { V[n] = v; }
    return Promise.resolve();
  },
};
const bus = (b: keyof typeof BUS, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = v; };
for (const c of Object.keys(CIRC) as (keyof typeof CIRC)[]) { V[`CIRCUIT SWITCH ON:${CIRC[c]}`] = 1; }
for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; }
V['SIM ON GROUND'] = 1; V['L:DO328_ADC_VALID_1'] = 1; V['L:DO328_ADC_VALID_2'] = 1; V['L:DO328_ICE_BLEED_P'] = 3; V['AMBIENT TEMPERATURE'] = 25; V['AMBIENT PRESSURE'] = 29.92; V['GENERAL ENG FUEL VALVE:1'] = 1; V['GENERAL ENG FUEL VALVE:2'] = 1;
V['GEAR CENTER POSITION'] = 1; V['FUEL WEIGHT PER GALLON'] = 6.7; V['FUEL TANK LEFT MAIN QUANTITY'] = 400; V['FUEL TANK RIGHT MAIN QUANTITY'] = 400;
const cb = new CbLogic(), fire = new FireLogic(), eng = new EngLogic(), air = new AirLogic(), light = new LightLogic(), misc = new MiscLogic(), fuel = new FuelLogic();
const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
// crude engine: starter spins N2 to 25 %, fuel (valve open) + ignition lights it above 12 %, then it accelerates to idle 56 %
function engSim(dt: number): void {
  for (const n of [1, 2]) {
    const k = `TURB ENG N2:${n}`; let n2 = V[k] || 0;
    const st = !!V[`GENERAL ENG STARTER:${n}`], fuelOn = !!V[`GENERAL ENG FUEL VALVE:${n}`], ign = (V[`TURB ENG IGNITION SWITCH EX1:${n}`] || 0) >= 1;
    let comb = !!V[`GENERAL ENG COMBUSTION:${n}`];
    if (!comb && fuelOn && ign && n2 > 12) { comb = true; }
    if (!fuelOn) { comb = false; }
    const tgt = comb ? 56 : (st ? 25 : 0);
    n2 += Math.sign(tgt - n2) * Math.min(Math.abs(tgt - n2), (comb ? 3 : 2) * dt);
    V[k] = n2; V[`GENERAL ENG COMBUSTION:${n}`] = comb ? 1 : 0;
  }
}
const run = (s: number): void => {
  for (let i = 0; i < s * 10; i++) { T += 100; engSim(0.1); cb.update(); fire.update(); eng.update(); air.update(); light.update(); misc.update(); fuel.update(); }
};
const lit = (k: string): boolean => V[(LTX as Record<string, string>)[k]] === 1;
const set = (k: keyof typeof OHX, v: number): void => { V[OHX[k]] = v; };
const allDc = (v: number): void => { for (const b of ['HOT_BUS_1', 'HOT_BUS_2', 'MAIN_BUS_1', 'MAIN_BUS_2', 'DC_BUS_1', 'DC_BUS_2', 'ESS_BUS', 'NON_ESS_1', 'NON_ESS_2'] as (keyof typeof BUS)[]) { bus(b, v); } };

// ---------------------------------------------------------------- dead aircraft
run(1);
check(!lit('FIRE_LH_FIRE') && !lit('BLEED_LH_OFF') && !lit('EMG_NOT_ARM_NOT_ARM'), 'dead aircraft: overhead lamps dark');
check(V['LIGHT NAV'] !== 1 && V['LIGHT BEACON'] !== 1, 'dead aircraft: no exterior lights');
// ---------------------------------------------------------------- power on
allDc(27.5); bus('AC_BUS_1', 115); bus('AC_BUS_2', 115); bus('AC115_BUS_2', 115); run(1);
check(lit('BLEED_LH_OFF') && lit('PACK_RH_OFF') && lit('XBLEED_CLOSED') && lit('FLOW_MODE_HIGH') && lit('FAN_EFIS_OFF'), 'power: ECS OFF / X-BLEED closed / FLOW HIGH lit');
check(lit('EMG_NOT_ARM_NOT_ARM'), 'EMG LIGHTS OFF: NOT ARM amber');
check(V[AIR.ELEV_DISP] === 3, 'LAND ELEV: 88888 power-up test');
run(11); check(V[AIR.ELEV_DISP] === 2, 'LAND ELEV: dashes after 10 s (not set)');
// ---------------------------------------------------------------- lamp test
set('LT_LAMPTEST', 1); run(0.5);
check(V[ELEC.LAMP_TEST] === 1 && lit('FIRE_CARGO_FIRE') && lit('SQUIB_LH_BTL1_DIS') && lit('LOOP_RH_FAIL') && lit('ENG_CONT_LH_IG2') && lit('CVR_TEST_TEST'), 'LAMP TEST lights the new lamps');
set('LT_LAMPTEST', 0); run(0.5); check(!lit('FIRE_LH_FIRE') && V[ELEC.LAMP_TEST] === 0, 'LAMP TEST released');
// ---------------------------------------------------------------- exterior lights + CB
set('LT_NAV', 1); set('LT_ANTICOLL', 1); set('LT_LAND_LH', 0); run(2);
check(V['LIGHT NAV'] === 1 && V['LIGHT BEACON'] === 1 && V['LIGHT LANDING'] === 1, 'NAV / ANTI-COLL / LAND LH RECOG -> sim lights');
V[OHX.LT_NAV.replace('OH_LT_NAV', 'OH_CB_D4')] = 1; run(2); check(V['LIGHT NAV'] === 0, 'CB D4 NAV LIGHTS pulled -> nav off');
V['L:DO328_OH_CB_D4'] = 0; set('LT_LAND_LH', 1); run(2); check(V['LIGHT NAV'] === 1 && V['LIGHT LANDING'] === 0, 'CB in: nav back; LAND OFF');
V['LIGHT NAV'] = 0; run(2); check(V['LIGHT NAV'] === 1, 'keyboard toggle undone (overhead is the authority)');
// ---------------------------------------------------------------- signs
set('SIGN_SEATBELT', 1); run(1); check(V['CABIN SEATBELTS ALERT SWITCH'] === 1, 'SEAT BELT AUTO with the gear down: on');
V['GEAR CENTER POSITION'] = 0; run(2); check(V['CABIN SEATBELTS ALERT SWITCH'] === 0, 'SEAT BELT AUTO gear up: off');
V['GEAR CENTER POSITION'] = 1;
// ---------------------------------------------------------------- emergency lights
set('EMG_LIGHTS', 1); run(1); check(!lit('EMG_NOT_ARM_NOT_ARM') && V[LTS.EMG] === 0, 'EMG ARM: NOT ARM dark, lights off');
bus('NON_ESS_2', 0); run(2); check(V[LTS.EMG] === 1, 'EMG ARM + NON-ESS 2 lost: emergency lights on'); bus('NON_ESS_2', 27.5); run(1);
// ---------------------------------------------------------------- CB circuits (CbLogic) + fuel pump CB
V['L:DO328_OH_CB_A11'] = 1; run(2); check(V[`CIRCUIT SWITCH ON:${CIRC.PFD_L}`] === 0, 'CB A11 PFD 1 pulled -> circuit off');
V['L:DO328_OH_CB_A11'] = 0; run(2); check(V[`CIRCUIT SWITCH ON:${CIRC.PFD_L}`] === 1, 'CB A11 in -> circuit on');
V[OHX.ENG_MODE_LH] = 0; V['L:DO328_OH_ELPMP_LH'] = 1; run(1); check(V[FUEL.ELPMP_L] === 1, 'ELPMP LH runs');
V['L:DO328_OH_CB_C14'] = 1; run(1); check(V[FUEL.ELPMP_L] === 0 && V[`CIRCUIT SWITCH ON:${CIRC.ELPMP_L}`] === 0, 'CB C14 ELPMP LH pulled -> pump stops');
V['L:DO328_OH_CB_C14'] = 0; V['L:DO328_OH_ELPMP_LH'] = 0; run(1);
// ---------------------------------------------------------------- APU bleed, X-BLEED, engine start (RH first, then LH via X-BLEED auto)
V[APU.AVAIL] = 1; set('BLEED_APU', 1); run(1);
check(V[AIR.APU_LCV] === 0, 'APU BLEED: LCV still closed after 1 s'); run(2);
check(lit('BLEED_APU_ON') && !lit('BLEED_APU_AVAIL') && V[AIR.APU_LCV] === 1 && V[AIR.DUCT_R] > 30 && V[AIR.DUCT_L] === 0, 'APU BLEED ON: LCV open after 2 s, RH duct pressurised');
set('ENG_MODE_RH', 1); set('ENG_START_RH', 1); run(0.5);
check(V[ENG.START_R] === 1 && V[ENG.ATS_R] === 1 && V['GENERAL ENG STARTER:2'] !== 1 && lit('ENG_START_RH_START') && eng.valve[2] > 0.08 && eng.valve[2] < 0.2,
  `v1.99ST RH START: ATS valve opening (${eng.valve[2].toFixed(2)} after 0.5 s; START AIR shown), sim starter not yet turning, START lit`);
{ let k = 0; for (; k < 40 && V['GENERAL ENG STARTER:2'] !== 1; k++) { run(0.1); }
  const tEng = 0.5 + k * 0.1;
  check(Math.abs(tEng - ATS_ENGAGE * VALVE_OPEN_S) <= 0.25, `v1.99ST sim starter turns the engine ${tEng.toFixed(1)} s after START (valve ${ATS_ENGAGE * 100} % of the ${VALVE_OPEN_S} s travel)`);
  check(V[startSndVar(2)] > 0 || V['TURB ENG N2:2'] < 0.05, 'v1.99ST start sound variable follows N2 during the start'); }
run(2.7); check(eng.valve[2] === 1, 'v1.99ST ATS valve fully open after ~4 s (TMJ 80 3.2: 3.5 - 4.5 s)');
run(1); check(V[ENG.START_R] === 2 && (V[ENG.IGN_R] === 1 || V[ENG.IGN_R] === 2) && lit('ENG_CONT_RH_IG1') !== lit('ENG_CONT_RH_IG2'), 'RH light-up: one igniter above 5.2 %');
let t = 0; for (; t < 400 && V[ENG.START_R] !== 0; t++) { run(0.1); }
check(V[ENG.START_R] === 0 && V['TURB ENG N2:2'] >= 40 && V[ENG.IGN_R] === 0, `RH start complete at 40 % (N2 ${V['TURB ENG N2:2'].toFixed(1)})`);
{ let k = 0; for (; k < 30 && V['GENERAL ENG STARTER:2'] === 1; k++) { run(0.1); }
  check(Math.abs(k * 0.1 - (1 - ATS_ENGAGE) * VALVE_CLOSE_S) <= 0.25, `v1.99ST sim starter released ${(k * 0.1).toFixed(1)} s after the 40 % cut (valve closing, < 2 s)`);
  let j = 0; for (; j < 30 && V[ENG.ATS_R] === 1; j++) { run(0.1); }
  check(V[ENG.ATS_R] === 0 && (k + j) * 0.1 <= 2.0, `v1.99ST START AIR gone ${((k + j) * 0.1).toFixed(1)} s after the cut (TMJ: close < 2 s)`); }
check(V[startSndVar(2)] > 40, `v1.99ST start sound still running after the cut (${V[startSndVar(2)]})`);
run(15); check(V['GENERAL ENG COMBUSTION:2'] === 1 && V['TURB ENG N2:2'] > 50, 'RH running');
check(V[startSndVar(2)] === 0, `v1.99ST start sound variable back to 0 at idle (N2 ${V['TURB ENG N2:2'].toFixed(1)}, ends at ${SND_END} % or steady)`);
set('ENG_MODE_LH', -1); set('ENG_START_LH', 1); run(5);
check(V[AIR.XBLEED] === 1 && V[ENG.ATS_L] === 1, 'LH start: X-BLEED opened by the FADEC, LH ATS open on APU air');
for (t = 0; t < 400 && V[ENG.START_L] !== 0; t++) { run(0.1); }
run(10); check(V['GENERAL ENG COMBUSTION:1'] === 1 && V[AIR.XBLEED] === 0, 'LH running; X-BLEED closed again');
// ---------------------------------------------------------------- VENT + CONT
set('ENG_CONT_LH', 1); run(1); check(lit('ENG_CONT_LH_CONT') && lit('ENG_CONT_LH_IG1') && lit('ENG_CONT_LH_IG2') && V['TURB ENG IGNITION SWITCH EX1:1'] === 2, 'CONT: both igniters, sim ignition ON');
set('ENG_CONT_LH', 0); run(1);
// ---------------------------------------------------------------- bleeds + packs + APU interlock
set('BLEED_LH', 1); set('BLEED_RH', 1); run(3);
check(V[AIR.APU_LCV] === 0 && lit('BLEED_APU_ON'), 'engine bleeds selected: APU LCV closes (interlock), ON stays lit (selection)');
set('PACK_LH', 1); set('PACK_RH', 1); run(6); check(V[AIR.PACK_L] >= 0.9 && V[AIR.PACK_R] >= 0.9, 'packs flowing (HIGH)');   // v0.50: FCSOV flow lag
set('FLOW_MODE', 1); run(6); check(V[AIR.PACK_L] >= 0.7 && V[AIR.PACK_L] <= 0.8 && !lit('FLOW_MODE_HIGH'), 'economy flow');
// ---------------------------------------------------------------- pressurization: climb to FL250 at 2000 fpm
V['SIM ON GROUND'] = 0; set('ELV_SET', 2); run(6); set('ELV_SET', 1); run(1);
check(V[AIR.LAND_ELEV] >= 1900 && V[AIR.LAND_ELEV] <= 2100 && V[AIR.ELEV_DISP] === 1, `ELV SET + for 6 s (200 ft/s x 5 s + 1000 ft/s): ${V[AIR.LAND_ELEV]} ft`);
const p = (a: number): number => 29.92 * Math.pow(1 - a / 145442.16, 5.25588);
for (let a = 0; a <= 25000; a += 200) { V['AMBIENT PRESSURE'] = p(a); V['VERTICAL SPEED'] = 2000; run(6); }
V['VERTICAL SPEED'] = 0; run(400);
check(Math.abs(V[AIR.CAB_ALT] - 5325) < 300 && V[AIR.DP] > 6 && V[AIR.DP] < 7.5, `FL250: cabin ${V[AIR.CAB_ALT]} ft, dp ${V[AIR.DP]} psi`);
set('CAB_DUMP', 1); run(60); check(V[AIR.CAB_ALT] > 7000 && lit('CAB_DUMP_DUMP') && V['PRESSURIZATION DUMP SWITCH'] === 1, `DUMP: cabin climbing (${V[AIR.CAB_ALT]} ft), sim dump on`);
run(400); check(V[AIR.CAB_ALT] > 13800 && V[AIR.OXY_PAX] === 2 && V[LTS.NOSMOKING] === 1, `cabin ${V[AIR.CAB_ALT]} ft: masks dropped, NO SMOKING forced`);
set('CAB_DUMP', 0); run(5);
// ---------------------------------------------------------------- engine fire LH: warning, push, squib
V['ENG ON FIRE:1'] = 1; run(1);
check(lit('FIRE_LH_FIRE') && V[FIRE.WARN_LH] === 1 && V[FIRE.MASTER_WARN] === 1, 'LH fire: red light, master warning');
set('FIRE_LH', 1); run(1);
check(lit('SQUIB_LH_BTL1_SQUIB') && lit('SQUIB_LH_BTL2_SQUIB') && V['GENERAL ENG FUEL VALVE:1'] === 0 && V[AIR.BLEED_L] === 0, 'fire push: squibs armed, fuel SOV + bleed closed');
set('SQUIB_LH_BTL1', 1); run(1);
check(lit('SQUIB_LH_BTL1_DIS') && !lit('SQUIB_LH_BTL1_SQUIB') && !lit('FIRE_LH_FIRE') && (V[FIRE.BTL] & 1) === 1, 'BTL1 discharged: DIS, fire out');
run(5); set('FIRE_LH', 0); run(1); check(V['GENERAL ENG FUEL VALVE:1'] === 0 && V[FIRE.LATCH_LH] === 1, 'reset with the engine running down: SOV still latched');
V['ENG ON FIRE:1'] = 0; for (t = 0; t < 600 && V['TURB ENG N2:1'] >= 5; t++) { run(0.1); }
run(2); check(V['GENERAL ENG FUEL VALVE:1'] === 1 && V[FIRE.LATCH_LH] === 0, 'engine stopped: latch released, SOV open');
// ---------------------------------------------------------------- fire tests + cargo
set('TEST_RH', 2); run(0.5); check(lit('FIRE_RH_FIRE') && lit('SQUIB_RH_BTL1_SQUIB') && lit('SQUIB_RH_BTL2_SQUIB'), 'TEST RH FIRE SQUIB: fire + squib lights');
set('TEST_RH', 0); run(0.5); check(lit('LOOP_RH_FAIL') && lit('SQUIB_RH_BTL1_AGN') && !lit('FIRE_RH_FIRE'), 'TEST RH FAIL AGN: LOOP FAIL + AGN');
set('TEST_LH', 0); run(0.5); check(lit('SQUIB_LH_BTL1_DIS') && !lit('SQUIB_LH_BTL1_AGN') && lit('SQUIB_LH_BTL2_AGN'), 'TEST LH FAIL AGN with BTL1 empty: DIS, no AGN');
set('TEST_RH', 1); set('TEST_LH', 1);
V[FAIL.LOOP_APU] = 1; V[FAIL.FIRE_APU] = 1; run(1); check(lit('LOOP_APU_FAIL') && !lit('FIRE_APU_FIRE'), 'APU loop fault: LOOP FAIL, fire not detected');
V[FAIL.LOOP_APU] = 0; run(1); check(lit('FIRE_APU_FIRE'), 'APU fire detected');
set('FIRE_APU', 1); set('SQUIB_APU', 1); run(1); check(V[FAIL.FIRE_APU] === 0 && lit('SQUIB_APU_DIS'), 'APU bottle: fire out (failure cleared), DIS');
V[FAIL.FIRE_CARGO] = 1; let fl = 0; for (let i = 0; i < 20; i++) { run(0.1); if (lit('FIRE_CARGO_FIRE')) { fl++; } }
check(fl > 4 && fl < 16, `cargo smoke: CARGO FIRE flashes (${fl}/20)`);
set('FIRE_CARGO', 1); set('SQUIB_CARGO', 1); run(1); check(lit('SQUIB_CARGO_DIS') && (V[FIRE.BTL] & 96) === 96, 'cargo: both bottles discharged');
V[FIRE.RECHARGE] = 1; run(1); check(V[FIRE.BTL] === 0 && !lit('SQUIB_CARGO_DIS'), 'EFB refill');
// ---------------------------------------------------------------- calls / SELCAL / CVR
set('CALL_CABIN', 1); run(1); check(lit('CALL_CABIN_CALL') && V[MISC.CALL] === 2, 'CALL CABIN on');
set('CALL_CABIN', 1); run(1); check(!lit('CALL_CABIN_CALL') && V[MISC.CALL] === 0, 'CALL CABIN cancelled');
V[MISC.SELCAL] = 2; run(1); check(lit('SELCAL_VHF2') && !lit('SELCAL_HF'), 'SELCAL VHF2');
set('SELCAL', 1); run(1); check(!lit('SELCAL_VHF2') && V[MISC.SELCAL] === 0, 'SELCAL reset');
set('CVR_TEST', 1); run(1); check(!lit('CVR_HOLD'), 'CVR test running'); run(5); check(lit('CVR_HOLD') && !lit('CVR_TEST_TEST'), 'CVR test passed after 5 s: green lamp next to the button, button dark');
set('CVR_TEST', 0); run(1);
// ---------------------------------------------------------------- dimmers -> potentiometers
set('DIM_FLOOD', 70); run(2); check(V['POT12'] === Math.round(Math.pow(0.7, 1.5) * 0.05 * 1000) / 10 && !V['POT15'] && !V['POT5'], 'FLOOD dimmer -> potentiometer 12 (v1.92f: the floods back on their original aim; the v1.88L default flood variant GlareshieldShort, full knob 5 %; v0.43 knob law ^1.5)');
console.log(log.join('\n'));
console.log(fails ? `\n${fails} FAILED` : '\nall passed');
if (fails) { process.exit(1); }
