// Offline test of CasLogic (+ ApuLogic fault causes): mock SimVar + clock.
// Run: esbuild --bundle --platform=node test/cas_bench.ts --outfile=test/cas_bench.js && node test/cas_bench.js
import { CasLogic } from '../ts/src/systems/CasLogic';
import { ApuLogic } from '../ts/src/systems/ApuLogic';
import { CAS_INDEX, CAS_WORDS, CAS_TABLE } from '../ts/src/shared/CasTable';
import { APU, CAS, FAIL, OH } from '../ts/src/shared/LVars';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; } else { V[n] = v; }
    return Promise.resolve();
  },
};
const cas = new CasLogic(); const apu = new ApuLogic(); const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; apu.update(); cas.update(); } };
const active = (k: string): boolean => { const n = CAS_INDEX[k]; return (V[CAS.word(Math.floor(n / 30))] & (1 << (n % 30))) !== 0; };
const list = (): string[] => CAS_TABLE.filter((_m, n) => (V[CAS.word(Math.floor(n / 30))] & (1 << (n % 30))) !== 0).map(m => m.k);
// powered aircraft on the ground, engines off (inhibit phase 1)
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
for (const i of [14, 15, 19, 21]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 115; }
V['SIM ON GROUND'] = 1; V['FUEL TOTAL QUANTITY'] = 600; V['AMBIENT TEMPERATURE'] = 15; V['L:DO328_AIR_CAB_ALT'] = 0; V['L:DO328_AIR_LAND_ELEV'] = 100;
V['L:DO328_AIR_PACK_L'] = 1; V['L:DO328_AIR_PACK_R'] = 1; V['L:DO328_AIR_OXY_PAX'] = 1; V[OH.HYD_SYS_A] = 1; V[OH.HYD_SYS_B] = 1;
V['L:DO328_HYD_PMP_A_SRC'] = 1; V['L:DO328_HYD_PMP_B_SRC'] = 2; V['L:DO328_HYD_P_A'] = 3000; V['L:DO328_HYD_P_B'] = 3000;
for (const i of [1, 2]) { V[`GENERAL ENG OIL PRESSURE:${i}`] = 70; }
run(2);
check(V[CAS.PHASE] === 1, 'phase 1 on the ground, engines off');
log.push('     active: ' + list().join(', '));
check(!active('RWP_DOORS') && !V[CAS.MW], 'doors closed: no DOORS warning');
V['L:DO328_DOOR_MAIN'] = 100; run(1);
check(active('RWP_DOORS') && V[CAS.MW] === 1, 'PAX door open: DOORS (red) + MASTER WARNING');
V[CAS.RESET] = 1; run(0.2); check(V[CAS.MW] === 0 && active('RWP_DOORS'), 'reset: MW off, DOORS stays');
V['L:DO328_DOOR_MAIN'] = 0; run(1); check(!active('RWP_DOORS'), 'door closed: DOORS out');
V['L:DO328_FAIL_DOOR_SENS'] = 2; run(1);
check(active('DOOR_SWITCH_FAIL') === false, 'DOOR SWITCH FAIL inhibited in phase 1 (FCOM: inhibit 1 2 3)');
check(active('RWP_DOORS'), 'sensor disagree lights DOORS');
V['L:DO328_FAIL_DOOR_SENS'] = 0; run(1);
// APU start / stop status, ground fault -> APU FAIL with cause, flight limit -> APU LIMIT EXCEED
V[OH.APU_MASTER] = 1; V[OH.APU_START] = 1; run(1);
check(active('APU_START_STOP'), 'APU START/STOP (blue) during the start');
run(40); check(!active('APU_START_STOP') && V[APU.STATE] === 2, 'running: START/STOP out');
V[FAIL.APU] = 3; run(1);
check(V[APU.STATE] === 3 && V[APU.CAUSE] === 3, 'ground: OVERCURRENT ECU -> automatic shutdown, cause 3');
check(V[CAS.PHASE] === 1 && active('APU_FAIL'), 'ground: APU FAIL shown (FCOM inhibits it only in take-off / landing)');
V[FAIL.APU] = 0; run(60); V[OH.APU_START] = 1; run(40);
V['SIM ON GROUND'] = 0; V['PLANE ALT ABOVE GROUND'] = 5000; V['RADIO HEIGHT'] = 5000;
for (const i of [1, 2]) { V[`TURB ENG N2:${i}`] = 90; V[`TURB ENG N1:${i}`] = 85; V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 70; V[`L:DO328_TLA_${i}`] = 70; }
for (const i of [1, 2]) { V[`GENERAL ENG COMBUSTION:${i}`] = 1; V[`TURB ENG FUEL FLOW PPH:${i}`] = 900; V[`GENERAL ENG MIXTURE LEVER POSITION:${i}`] = 100; }
run(1); check(V[CAS.PHASE] === 0, 'airborne cruise: no inhibit phase');
// v0.26: ENG FAIL - no nuisance message while spooling up from the sim's in-flight idle (N2 ~52 %)
for (const i of [1, 2]) { V[`TURB ENG N2:${i}`] = 52; V[`TURB ENG FUEL FLOW PPH:${i}`] = 240; V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 0; V[`L:DO328_TLA_${i}`] = 0; }
run(2); check(!active('L_ENG_FAIL') && !active('R_ENG_FAIL'), 'in-flight idle N2 52 %: no ENG FAIL');
for (const i of [1, 2]) { V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 80; V[`L:DO328_TLA_${i}`] = 80; }
run(2); check(!active('L_ENG_FAIL') && !active('R_ENG_FAIL'), 'levers advanced, N2 still 52 %: no ENG FAIL (v0.25 showed it)');
V['GENERAL ENG COMBUSTION:1'] = 0; V['TURB ENG FUEL FLOW PPH:1'] = 0; run(2); check(active('L_ENG_FAIL') && !active('R_ENG_FAIL'), 'LH flame-out: L ENG FAIL');
V['GENERAL ENG COMBUSTION:1'] = 1; V['TURB ENG FUEL FLOW PPH:1'] = 900; run(2); check(!active('L_ENG_FAIL'), 'relit: cleared');
V['GENERAL ENG MIXTURE LEVER POSITION:2'] = 0; run(2); check(active('R_ENG_FAIL'), 'RH lever to CUT OFF in flight: R ENG FAIL');
V['GENERAL ENG MIXTURE LEVER POSITION:2'] = 100; for (const i of [1, 2]) { V[`TURB ENG N2:${i}`] = 90; V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 70; V[`L:DO328_TLA_${i}`] = 70; }
run(2); check(!active('L_ENG_FAIL') && !active('R_ENG_FAIL'), 'both running: no ENG FAIL');
V[FAIL.APU] = 5; run(1);
check(V[APU.STATE] === 2 && V[APU.LIMIT] === 1 && V[APU.CAUSE] === 5 && active('APU_LIMIT_EXCEED'), 'flight: OIL TEMP HIGH -> keeps running, APU LIMIT EXCEED');
V[FAIL.APU] = 2; run(1); check(V[APU.STATE] === 3 && V[APU.CAUSE] === 1, 'flight: OVERSPEED -> shutdown');
check(active('APU_FAIL') && V[CAS.MC] === 1, 'APU FAIL (amber) + MASTER CAUTION');
V[FAIL.APU] = 0;
// engine exceedance + ice + T/O CONF
V['TURB ENG N1:2'] = 107; run(1); check(active('R_ENG_EXCEEDED'), 'N1 107 %: R ENG EXCEEDED');
V['TURB ENG N1:2'] = 85; run(1); check(!active('R_ENG_EXCEEDED'), 'back to 85 %: cleared');
V['L:DO328_ICE_DETECTED'] = 1; run(1); check(active('ICE_DETECTED'), 'ICE DETECTED (blue)');
// take-off phase: on the ground, T/O power, flaps 0 -> T/O CONF red warning; DOOR SWITCH FAIL inhibited
V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = 10; for (const i of [1, 2]) { V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 90; V[`L:DO328_TLA_${i}`] = 90; }
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 0; V['ELEVATOR TRIM PCT'] = 0; run(1);
check(V[CAS.PHASE] === 2, 'take-off phase armed'); check(active('RWP_T_O_CONF'), 'flaps 0 at T/O power: T/O CONF');
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 12; run(1); check(!active('RWP_T_O_CONF'), 'flaps 12: T/O CONF out');
V['L:DO328_FAIL_DOOR_SENS'] = 1; run(1); check(!active('DOOR_SWITCH_FAIL'), 'DOOR SWITCH FAIL inhibited during take-off');
V['SIM ON GROUND'] = 0; V['PLANE ALT ABOVE GROUND'] = 500; run(1); check(V[CAS.PHASE] === 0 && active('DOOR_SWITCH_FAIL'), 'above 400 ft: phase ends, message shows');
// v0.31: model lamps - RWP segments follow the sensor even in an inhibit phase, glareshield WARN / CAUTN, lamp test, power
V['L:DO328_FAIL_DOOR_SENS'] = 0; V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = 0;
for (const i of [1, 2]) { V[`GENERAL ENG THROTTLE LEVER POSITION:${i}`] = 0; V[`L:DO328_TLA_${i}`] = 0; V[`TURB ENG N2:${i}`] = 0; V[`GENERAL ENG OIL PRESSURE:${i}`] = 0; }
V[CAS.RESET] = 1; run(2);
check(V[CAS.PHASE] === 1 && V['L:DO328_RWP_L_OIL_PRS'] === 1 && V['L:DO328_RWP_R_OIL_PRS'] === 1, 'engines off on the ground: L / R OIL PRS lit on the RWP');
check(V['L:DO328_RWP_DOORS'] === 0 && V['L:DO328_RWP_LH_ENG_FIRE'] === 0, 'other RWP segments dark');
V['L:DO328_DOOR_MAIN'] = 100; run(1);
check(V['L:DO328_RWP_DOORS'] === 1 && V['L:DO328_LT_MW'] === 1, 'door open: RWP DOORS + glareshield WARN lit');
V[CAS.RESET] = 1; run(0.3); check(V['L:DO328_LT_MW'] === 0 && V['L:DO328_RWP_DOORS'] === 1, 'WARN pushed: WARN out, DOORS stays');
V['L:DO328_DOOR_MAIN'] = 0; run(1); check(V['L:DO328_RWP_DOORS'] === 0, 'door closed: DOORS out');
V['L:DO328_LAMP_TEST'] = 1; run(0.3);
check(['LH_ENG_FIRE', 'BAT_2_OVHT', 'OXYGEN', 'T_O_CONF', 'RH_ENG_FIRE'].every(k => V['L:DO328_RWP_' + k] === 1) && V['L:DO328_LT_MW'] === 1 && V['L:DO328_LT_MC'] === 1,
      'lamp test: all 15 RWP segments, WARN and CAUTN');
V['L:DO328_LAMP_TEST'] = 0; for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 0; } run(0.3);
check(V['L:DO328_RWP_L_OIL_PRS'] === 0, 'no DC power: RWP dark');
log.push(`     ${Object.keys(CAS_INDEX).length} messages in the table, ${CAS_WORDS} words`);
console.log(log.join('\n')); console.log(fails ? `${fails} FAILED` : 'all passed');
