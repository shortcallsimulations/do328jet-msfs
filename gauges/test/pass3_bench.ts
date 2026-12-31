// Offline test of IceLogic / FuelLogic / HydLogic: mock SimVar + clock, bus voltages set directly, crude hydraulic pressure model.
// Run: esbuild --bundle --platform=node test/pass3_bench.ts --outfile=test/pass3_bench.js && node test/pass3_bench.js
import { IceLogic } from '../ts/src/systems/IceLogic';
import { FuelLogic } from '../ts/src/systems/FuelLogic';
import { HydLogic } from '../ts/src/systems/HydLogic';
import { BUS, CIRC } from '../ts/src/shared/ElecTopology';
import { FAIL, FUEL, HYD, ICE, LT, OH } from '../ts/src/shared/LVars';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const ev: string[] = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; }
    else if (n.startsWith('K:')) {
      ev.push(`${n}=${v}`);
      const map: Record<string, string> = { 'K:ANTI_ICE_SET_ENG1': 'ENG ANTI ICE:1', 'K:ANTI_ICE_SET_ENG2': 'ENG ANTI ICE:2',
        'K:WINDSHIELD_DEICE_SET': 'WINDSHIELD DEICE SWITCH', 'K:PITOT_HEAT_SET': 'PITOT HEAT', 'K:FUEL_SELECTOR_SET': 'FUEL TANK SELECTOR:1',
        'K:FUEL_SELECTOR_2_SET': 'FUEL TANK SELECTOR:2' };
      if (map[n]) { V[map[n]] = v; }
      if (n === 'K:TOGGLE_STRUCTURAL_DEICE') { V['STRUCTURAL DEICE SWITCH'] = V['STRUCTURAL DEICE SWITCH'] ? 0 : 1; }
      if (n === 'K:HYDRAULIC_SWITCH_TOGGLE') { const k = `HYDRAULIC SWITCH:${v}`; V[k] = V[k] ? 0 : 1; }
    } else { V[n] = v; }
    return Promise.resolve();
  },
};
const bus = (b: keyof typeof BUS, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = v; };
const circOn = (c: keyof typeof CIRC): boolean => !!V[`CIRCUIT SWITCH ON:${CIRC[c]}`];
for (const c of Object.keys(CIRC) as (keyof typeof CIRC)[]) { V[`CIRCUIT SWITCH ON:${CIRC[c]}`] = 1; }   // sim default: switches on
V['FUEL WEIGHT PER GALLON'] = 6.7; V['FUEL TANK LEFT MAIN QUANTITY'] = 400; V['FUEL TANK RIGHT MAIN QUANTITY'] = 400;
V['AMBIENT TEMPERATURE'] = 15; V['AMBIENT PRECIP STATE'] = 2; V['FUEL TANK SELECTOR:1'] = 1; V['FUEL TANK SELECTOR:2'] = 1;
const ice = new IceLogic(), fuel = new FuelLogic(), hyd = new HydLogic();
const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
// crude hydraulics: accumulator pressure rises with a running pump (needs its circuit on and its supply bus live), else bleeds down
const busOk = (b: keyof typeof BUS, ac = false): boolean => { const v = V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] || 0; return ac ? v > 98 : v > 18; };
// as the sim does: a pump runs with its pump switch (HYDRAULIC SWITCH:i) on and its circuit powered; the circuit switch follows the pump switch
function hydSim(dt: number): void {
  for (const [i, c] of [[1, 'HYD_PMP_A'], [2, 'HYD_PMP_B'], [3, 'HYD_PMP_STBY']] as [number, keyof typeof CIRC][]) { V[`CIRCUIT SWITCH ON:${CIRC[c]}`] = V[`HYDRAULIC SWITCH:${i}`] ? 1 : 0; }
  const a = !!V['HYDRAULIC SWITCH:1'] && (busOk('AC_BUS_1', true) || busOk('AC_BUS_2', true));
  const b = !!V['HYDRAULIC SWITCH:2'] && (busOk('AC_BUS_1', true) || busOk('AC_BUS_2', true));
  const s = !!V['HYDRAULIC SWITCH:3'] && busOk('HYD_SUB_BUS');
  V['HYDRAULIC PUMP ACTIVE:1'] = a ? 1 : 0; V['HYDRAULIC PUMP ACTIVE:2'] = b ? 1 : 0; V['HYDRAULIC PUMP ACTIVE:3'] = s ? 1 : 0;
  const step = (k: string, rate: number, max: number): void => { V[k] = Math.max(0, Math.min(max, (V[k] || 0) + rate * dt)); };
  step('HYDRAULIC LINE OUTPUT SIDE PRESSURE:2', a ? 1500 : -30, 3000);
  step('HYDRAULIC LINE OUTPUT SIDE PRESSURE:7', b ? 1500 : (s ? 120 : -30), b ? 3000 : 2990);   // v0.53: PumpsToSysB = line 7 (hyd_model v2)
}
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; hydSim(0.1); ice.update(); fuel.update(); hyd.update(); } };
const lit = (k: keyof typeof LT): boolean => V[LT[k]] === 1;

// ---------------------------------------------------------------- dead aircraft: nothing lit, de-ice bleed valves fail open
run(1);
check(!lit('PROBES_1_OFF') && !lit('FUEL_AUTO_LH_OFF') && !lit('HYD_SYS_A_OFF'), 'dead aircraft: lamps dark');
check(V[ICE.BLEED_L] === 1 && V[ICE.ENG_AI_L] === 1, 'no ESS power: de-ice bleed / engine anti-ice valves de-energised open');
// ---------------------------------------------------------------- batteries on (DC buses, no AC)
for (const b of ['HOT_BUS_1', 'HOT_BUS_2', 'MAIN_BUS_1', 'MAIN_BUS_2', 'DC_BUS_1', 'DC_BUS_2', 'ESS_BUS', 'HYD_SUB_BUS'] as (keyof typeof BUS)[]) { bus(b, 25.5); }
run(1);
check(lit('PROBES_1_OFF') && lit('WSHLD_1_OFF') && lit('AIRFOIL_LH_OFF') && lit('FUEL_AUTO_LH_OFF') && lit('JETPMP_RH_OFF') && lit('HYD_SYS_A_OFF') && lit('HYD_SYS_B_OFF'),
  'batteries: OFF legends of the pushed-out buttons lit');
check(lit('FUEL_SOV_LH_CLOSED') && !lit('FUEL_SOV_LH_OPEN') && lit('FUEL_XFEED_CLOSED'), 'engine SOVs closed, X-FEED vertical bar');
check(V[ICE.BLEED_L] === 0 && V[ICE.ENG_AI_L] === 0, 'ESS powered: bleed SOVs held closed, engine anti-ice off');
run(5); check(V[HYD.STBY] === 1, 'STBY AUTO: DC pump runs with system B below 1958 psi');
let tStop = 0; for (let i = 0; i < 900 && !tStop; i++) { run(0.1); if (V[HYD.STBY] === 0) { tStop = i / 10; } }
check(tStop > 0 && V[HYD.P_B] >= 2870, `STBY AUTO: stops at 2886 psi (v0.53: T-HYD p32 switch; B ${V[HYD.P_B]}, after ${tStop} s)`);
let pMin = 9999, tRe = 0; for (let i = 0; i < 900 && !tRe; i++) { run(0.1); pMin = Math.min(pMin, V[HYD.P_B]); if (V[HYD.STBY] === 1) { tRe = i / 10; } }
check(tRe > 0 && pMin < 1958 && pMin > 1800, `STBY AUTO: restarts below 1958 psi (v0.53; min ${pMin}, after ${tRe} s)`);
V[OH.HYD_STBY] = -1; run(2); check(V[HYD.STBY] === 0 && !circOn('HYD_PMP_STBY'), 'STBY OFF');
V[OH.HYD_STBY] = 0;
// ---------------------------------------------------------------- probes, windshield (no AC): probe 2 on NON-ESS 2 (dead) -> FAIL
V[OH.PROBES_1] = 1; V[OH.PROBES_2] = 1; V[OH.PROBES_STBY] = 1; V[OH.WSHLD_1] = 1; run(2);
check(V[ICE.PROBE_1] === 1 && V[ICE.PROBE_S] === 1 && !lit('PROBES_1_FAIL') && !lit('PROBES_1_OFF'), 'probes 1 / STBY heating, dark');
check(lit('PROBES_2_FAIL') && V[ICE.PROBE_2] === 0, 'probe 2 without NON-ESS 2: FAIL');
check(V['PITOT HEAT'] === 1 && V[ICE.WSHLD_1] === 0 && !lit('WSHLD_1_OFF'), 'sim pitot heat on; WSHLD 1 dark but no heating without AC');
// ---------------------------------------------------------------- fuel AUTO before start: ELPMP runs, JETPMP FAIL
V[OH.FUEL_AUTO_LH] = 1; V[OH.FUEL_AUTO_RH] = 1; V[OH.JETPMP_LH] = 1; V[OH.JETPMP_RH] = 1; run(2);
check(V[FUEL.ELPMP_L] === 1 && V[FUEL.ELPMP_R] === 1 && !lit('FUEL_AUTO_LH_OFF'), 'AUTO: booster pumps run before engine start');
check(lit('JETPMP_LH_FAIL') && V['FUEL TANK SELECTOR:1'] === 2 && V['FUEL TANK SELECTOR:2'] === 3, 'jet pumps FAIL (no motive flow); selectors LEFT / RIGHT');
// ---------------------------------------------------------------- engines running: AC, jet pumps, ELPMP off
V['TURB ENG N2:1'] = 60; V['TURB ENG N2:2'] = 60; V['GENERAL ENG FUEL VALVE:1'] = 1; V['GENERAL ENG FUEL VALVE:2'] = 1;
bus('AC_BUS_1', 115); bus('AC_BUS_2', 115); bus('NON_ESS_2', 27.5); run(2);
check(V[FUEL.ELPMP_L] === 0 && !lit('JETPMP_LH_FAIL') && V[FUEL.JET_P_L] > 15.2, `engines: jet pumps ${V[FUEL.JET_P_L]} psi, ELPMP off`);
check(lit('FUEL_SOV_LH_OPEN') && !lit('FUEL_SOV_LH_CLOSED'), 'SOV open: vertical bar');
check(V[ICE.WSHLD_1] === 1 && V['WINDSHIELD DEICE SWITCH'] === 1 && !lit('PROBES_2_FAIL'), 'WSHLD 1 heating with AC; probe 2 OK');
V[OH.HYD_SYS_A] = 1; V[OH.HYD_SYS_B] = 1; run(5);
check(V[HYD.P_A] >= 2900 && V[HYD.PMP_A_SRC] === 1 && V[HYD.PMP_B_SRC] === 2 && !lit('HYD_SYS_A_OFF'), 'AC pumps A (AC 1) / B (AC 2) pressurised');
bus('AC_BUS_1', 0); run(1); check(V[HYD.PMP_A_SRC] === 2, 'AC BUS 1 lost: pump A changes over to AC BUS 2'); bus('AC_BUS_1', 115);
// ---------------------------------------------------------------- jet pump failure -> AUTO starts the ELPMP
V[FAIL.JETPMP_LH] = 1; run(1); check(V[FUEL.ELPMP_L] === 1 && lit('JETPMP_LH_FAIL'), 'jet pump LH failure: FAIL + ELPMP on in AUTO'); V[FAIL.JETPMP_LH] = 0;
// ---------------------------------------------------------------- cross-feed LH: LH engine from the RH tanks
V[OH.FUEL_XFEED_SEL] = -1; run(1);
check(!lit('FUEL_XFEED_OPEN') && !lit('FUEL_XFEED_CLOSED'), 'X-FEED valve in transit: no bar');
run(3);
check(lit('FUEL_XFEED_OPEN') && V[FUEL.JET_P_L] === 0 && !lit('JETPMP_LH_FAIL') && V[FUEL.ELPMP_R] === 1 && V[FUEL.ELPMP_L] === 0,
  'X-FEED LH: valve open, LH jet pump + AUTO off, RH ELPMP on');
check(V['FUEL TANK SELECTOR:1'] === 3 && V['FUEL TANK SELECTOR:2'] === 3, 'sim: engine 1 from RIGHT');
V[OH.FUEL_XFEED_SEL] = 0; run(4); check(lit('FUEL_XFEED_CLOSED') && V['FUEL TANK SELECTOR:1'] === 2, 'X-FEED OFF: closed, selectors back');
// ---------------------------------------------------------------- ice detector + test
V[OH.DETECTOR_TEST] = 1; run(1);
check(lit('DETECTOR_TEST_FAIL') && lit('DETECTOR_TEST_ICE') && V[OH.DETECTOR_TEST] === 0, 'DETECTOR TEST: FAIL + ICE, button springs back');
run(6); check(!lit('DETECTOR_TEST_FAIL') && !lit('DETECTOR_TEST_ICE'), 'test over');
V['AMBIENT TEMPERATURE'] = -5; V['AMBIENT IN CLOUD'] = 1; run(1); check(lit('DETECTOR_TEST_ICE') && V[ICE.DETECTED] === 1, 'icing: ICE lit, ICE DETECTED');
V['AMBIENT IN CLOUD'] = 0; run(61); check(!lit('DETECTOR_TEST_ICE') && V[ICE.DETECTED] === 1, 'ICE out after 60 s, message held');
run(240); check(V[ICE.DETECTED] === 0, 'ICE DETECTED gone after 5 min');
// ---------------------------------------------------------------- airfoil de-ice: SINGLE, then F / S cycles
V[OH.AIRFOIL_LH] = 1; V[OH.AIRFOIL_RH] = 1; V[OH.DEICE_SINGLE] = 1; run(1);
check(lit('DEICE_SINGLE_ON') && V[ICE.MODE] === 3 && lit('AIRFOIL_LH_BAR'), 'SINGLE: ON lit, bleed bar');
let steps = new Set<number>(); let sd = 0;
for (let i = 0; i < 450; i++) { run(0.1); if (V[ICE.STEP]) { steps.add(V[ICE.STEP]); } if (V['STRUCTURAL DEICE SWITCH']) { sd++; } }
check(steps.size === 5 && !lit('DEICE_SINGLE_ON') && V[ICE.MODE] === 0, `single cycle: 5 groups inflated, ON out after 42 s (sim de-ice on ${sd / 10} s)`);
V[OH.DEICE_CYCLE] = 1; run(1); check(V[ICE.MODE] === 2 && V[ICE.STEP] === 1, 'F: cycle starts immediately');
V[OH.DEICE_CYCLE] = -1; run(1); check(V[ICE.MODE] === 1 && V[ICE.CYCLE_T] <= 1, 'S: restarts immediately with the new mode');
check(V[ICE.BOOTS_FAIL] === 0, 'S: boots inflating normally');
V[OH.AIRFOIL_LH] = 0; V[OH.AIRFOIL_RH] = 0; run(15); check(V[ICE.BOOTS_FAIL] === 1, 'bleed SOVs closed during a boot sequence: AIRFOIL DEICE FAIL');
check(V['L:DO328_ICE_BOOTS_FAIL_MASK'] > 0 && V['L:DO328_ICE_BOOTS_FAIL_MASK'] < 31, 'v0.21: only the groups that found no pressure are failed (mask ' + V['L:DO328_ICE_BOOTS_FAIL_MASK'] + ')');
V[OH.AIRFOIL_LH] = 1; V[OH.AIRFOIL_RH] = 1; run(180); check(V[ICE.BOOTS_FAIL] === 0 && V['L:DO328_ICE_BOOTS_FAIL_MASK'] === 0, 'v0.21: valves open again - next good inflations clear the fail');
V[OH.DEICE_CYCLE] = 0; run(1); check(V[ICE.MODE] === 0, 'OFF');
// ---------------------------------------------------------------- engine anti-ice + horns
V[OH.ENG_AI_LH] = 1; V[OH.HORN_LH] = 1; run(2);
check(lit('ENG_AI_LH_ON') && V['ENG ANTI ICE:1'] === 1 && V['ENG ANTI ICE:2'] === 0 && lit('HORN_LH_ON') && V[ICE.HORN_L] === 1, 'engine AI LH + horn LH on');
// ---------------------------------------------------------------- ALT BRK
V[OH.HYD_ALT_BRK] = 1; run(1); check(lit('HYD_ALT_BRK') && V[HYD.ALT_BRK] === 1, 'BRK COV: ALT BRK lit');
V[OH.HYD_ALT_BRK] = 0; V[OH.HYD_SYS_B] = 0; V[OH.HYD_STBY] = -1; run(60); check(V[HYD.ALT_BRK] === 2, `B lost: automatic change-over (B ${V[HYD.P_B]})`);
console.log(log.join('\n')); console.log(fails ? `${fails} FAILED` : 'ALL PASSED'); process.exit(fails ? 1 : 0);
