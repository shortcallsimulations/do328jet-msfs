// Offline test of the v0.53 gear / hydraulics pass: HydLogic v2 (pump fail 2610 psi, STBY switch points, CONT over-pressure, leaks,
// overheat, change-over valve + monitors), GearLogic v2 (lever lock, sim handle as a slave of the selector valve, A pressure, emergency
// extension on B), BrakeLogic (pedal gate, E/P lever + accumulator, anti-skid, touchdown protection), NwsLogic (authority) and a few
// CasLogic conditions.  Mock SimVar / DataStorage + a small 'sim' plant for the pumps, gear and brakes.
// Run: esbuild --bundle --platform=node test/gear_bench.ts --outfile=test/gear_bench.js && node test/gear_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {}; const DS: Record<string, string> = {}; const U: Record<string, string> = {};   // v0.64c: unit of the last write
const K: [string, number][] = [];                                  // key events seen (name, value)
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string): number => V[n] || 0,
  SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => {
    if (n.startsWith('K:')) { key(n.slice(2), v); } else { V[n] = v; U[n] = _u; if (n === 'HYDRAULIC VALVE TARGET POS:' + HVALVE.LdgAltExt) { valveOpen = v > 0.5; } }
    return Promise.resolve();
  },
};
(globalThis as any).GetStoredData = (k: string): string => DS[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string): void => { DS[k] = v; };
let nowMs = 1e6;
const realNow = Date.now; Date.now = (): number => nowMs;
import { BUS } from '../ts/src/shared/ElecTopology';
import { HLINE, HPUMP, HVALVE } from '../ts/src/shared/HydTopology';
import { BRK, FAIL, GEARX, HYD, LEVER, NWS, OH } from '../ts/src/shared/LVars';
import { HydLogic } from '../ts/src/systems/HydLogic';
import { GEAR, GearLogic } from '../ts/src/systems/GearLogic';
import { BrakeLogic, axisToFrac, fracToAxis } from '../ts/src/systems/BrakeLogic';
import { NwsLogic, nwsProp } from '../ts/src/systems/NwsLogic';
import { CasLogic } from '../ts/src/systems/CasLogic';
import { FailLogic } from '../ts/src/systems/FailLogic';
import { CAS_TABLE } from '../ts/src/shared/CasTable';
import { CB } from '../ts/src/shared/Cb';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };

// ---------------------------------------------------------------- the 'sim'
let valveOpen = false, valveDeafK = false;                          // valveDeafK: the sim ignores the valve key events (T10 worst case)
function key(k: string, v: number): void {
  K.push([k, v]);
  if (k === 'HYDRAULIC_SWITCH_TOGGLE') { V['HYDRAULIC SWITCH:' + v] = V['HYDRAULIC SWITCH:' + v] ? 0 : 1; }
  else if (k === 'GEAR_DOWN') { V['GEAR HANDLE POSITION'] = 1; } else if (k === 'GEAR_UP') { V['GEAR HANDLE POSITION'] = 0; }
  else if (k === 'HYDRAULIC_VALVE_OPEN' && v === HVALVE.LdgAltExt) { if (!valveDeafK) { valveOpen = true; } }
  else if (k === 'HYDRAULIC_VALVE_CLOSE' && v === HVALVE.LdgAltExt) { if (!valveDeafK) { valveOpen = false; } }
  else if (k === 'FLAPS_SET') { V['FLAPS HANDLE INDEX'] = Math.round(v / 16383 * 3); }
  else if (k === 'PARKING_BRAKE_SET') { V['BRAKE PARKING POSITION'] = v ? 1 : 0; }
  else if (k === 'ANTISKID_BRAKES_TOGGLE') { V['ANTISKID BRAKES ACTIVE'] = V['ANTISKID BRAKES ACTIVE'] ? 0 : 1; }
  else if (k === 'AXIS_LEFT_BRAKE_SET') { V['BRAKE LEFT POSITION'] = axisToFrac(v); } else if (k === 'AXIS_RIGHT_BRAKE_SET') { V['BRAKE RIGHT POSITION'] = axisToFrac(v); }
}
const trig = (k: string, v: number): void => key(k, v);
const LA = 'HYDRAULIC LINE OUTPUT SIDE PRESSURE:' + HLINE.PumpAToSysA, LB = 'HYDRAULIC LINE OUTPUT SIDE PRESSURE:' + HLINE.PumpsToSysB;
let holdA = -1, holdB = -1;                                        // force a system pressure (-1 = from the pumps)
function plant(dt: number): void {
  const act = (i: number): boolean => (V['HYDRAULIC SWITCH:' + i] || 0) > 0.5;
  V['HYDRAULIC PUMP ACTIVE:' + HPUMP.PumpA] = act(HPUMP.PumpA) ? 1 : 0;
  V['HYDRAULIC PUMP ACTIVE:' + HPUMP.PumpB] = act(HPUMP.PumpB) ? 1 : 0;
  V['HYDRAULIC PUMP ACTIVE:' + HPUMP.PumpStby] = act(HPUMP.PumpStby) ? 1 : 0;
  const tgtA = act(HPUMP.PumpA) ? 3000 : 0, tgtB = act(HPUMP.PumpB) || act(HPUMP.PumpStby) ? 3000 : 0;
  V[LA] = holdA >= 0 ? holdA : V[LA] + (tgtA - V[LA]) * Math.min(1, dt / 1.5);
  V[LB] = holdB >= 0 ? holdB : V[LB] + (tgtB - V[LB]) * Math.min(1, dt / (act(HPUMP.PumpB) ? 1.5 : 20));
  // gear: speed in proportion to the feed pressure (EX1: MinimalPressure 1500, DropPressure 500), times 13 s down / 8 s up
  const feed = Math.max(V[LA], valveOpen ? V[LB] : 0), spd = feed < 500 ? 0 : Math.min(1, feed / 1500);
  const tgt = V['GEAR HANDLE POSITION'] > 0.5 ? 1 : 0;
  for (const leg of ['GEAR LEFT POSITION', 'GEAR CENTER POSITION', 'GEAR RIGHT POSITION']) {
    const p = V[leg] || 0, rate = (tgt > p ? 1 / 13 : 1 / 8) * spd * dt;
    V[leg] = tgt > p ? Math.min(1, p + rate) : tgt < p ? Math.max(0, p - rate) : p;
  }
  V['GEAR TOTAL PCT EXTENDED'] = V['GEAR CENTER POSITION'];
  V['HYDRAULIC VALVE POS:' + HVALVE.LdgAltExt] = valveOpen ? 1 : 0;
}
const hyd = new HydLogic(), gear = new GearLogic(hyd, trig), brakes = new BrakeLogic(hyd, gear, trig), nws = new NwsLogic(hyd), cas = new CasLogic();
const fl = new FailLogic(trig, hyd);
const tick = (n = 1): void => {
  for (let i = 0; i < n; i++) { nowMs += 100; plant(0.1); CB.refresh(); hyd.update(); gear.update(); brakes.update(nowMs); nws.update(nowMs); fl.update(nowMs); cas.update(); }
};
const sec = (s: number): void => tick(Math.round(s * 10));
const casOn = (k: string): boolean => { const n = CAS_TABLE.findIndex(m => m.k === k); return n >= 0 && ((V['L:DO328_CAS_' + Math.floor(n / 30)] || 0) & (1 << (n % 30))) !== 0; };
const ground = (on: boolean): void => { V['SIM ON GROUND'] = on ? 1 : 0; for (const i of [0, 1, 2]) { V['CONTACT POINT IS ON GROUND:' + i] = on ? 1 : 0; } };

// electrical: every DC bus 28 V, AC buses 115 V
for (const [k, i] of Object.entries(BUS)) { V['ELECTRICAL BUS VOLTAGE:' + i] = /AC/.test(k) ? 115 : 28; }
V['AMBIENT TEMPERATURE'] = 15; V['FUEL WEIGHT PER GALLON'] = 6.7; V[LA] = 0; V[LB] = 0; V['PUSHBACK STATE'] = 3;
ground(true); V['GEAR HANDLE POSITION'] = 1; for (const leg of ['GEAR LEFT POSITION', 'GEAR CENTER POSITION', 'GEAR RIGHT POSITION']) { V[leg] = 1; }
V[OH.HYD_SYS_A] = 1; V[OH.HYD_SYS_B] = 1; V[OH.HYD_STBY] = 0;
sec(12);

// ================================================================ hydraulic power
check(V[HYD.P_A] > 2900 && V[HYD.P_B] > 2900 && V[HYD.PMP_A_FAIL] === 0, `pumps on: A ${V[HYD.P_A]} / B ${V[HYD.P_B]} psi, no PMP FAIL`);
holdA = 2500; sec(9); check(V[HYD.PMP_A_FAIL] === 0, 'A at 2500 psi for 9 s: no PMP FAIL yet');
sec(2); check(V[HYD.PMP_A_FAIL] === 1, 'A below 2610 psi for > 10 s: HYD A PMP FAIL (T-HYD p38, not FCOM 2160)');
holdA = -1; sec(3); check(V[HYD.PMP_A_FAIL] === 0, 'pressure back: PMP FAIL clears');
// STBY: B pump off, AUTO -> the DC pump cycles 1958 / 2886
V[OH.HYD_SYS_B] = 0; holdB = 2000; sec(2);
check(V['HYDRAULIC SWITCH:' + HPUMP.PumpStby] === 0 && V[HYD.STBY_ST] === 1, 'B 2000 psi, AUTO: DC pump off (switch closes at 1958), page STBY');
holdB = 1950; sec(2); check(V['HYDRAULIC SWITCH:' + HPUMP.PumpStby] === 1 && V[HYD.STBY_ST] === 2, 'B 1950 psi: DC pump ON (pressure switch 9DA), page ON');
holdB = 2880; sec(2); check(V['HYDRAULIC SWITCH:' + HPUMP.PumpStby] === 1, 'B 2880 psi: still running (opens at 2886)');
holdB = 2890; sec(2); check(V['HYDRAULIC SWITCH:' + HPUMP.PumpStby] === 0, 'B 2890 psi: DC pump off');
// CONT: relief valve -> PRSS HIGH
holdB = 3000; V[OH.HYD_STBY] = 1; sec(15);
check(V[HYD.P_B] > 3189 && V[HYD.STBY_ST] === 3, `CONT: indicated B ${V[HYD.P_B]} psi (DC pump flow over the 3480 relief), page CONT`);
check(casOn('HYD_B_PRSS_HIGH') && casOn('HYD_STBY_PMP_CONT'), 'CAS HYD B PRSS HIGH (expected in CONT, QRH p151) + HYD STBY PMP CONT');
V[OH.HYD_STBY] = 0; holdB = -1; V[OH.HYD_SYS_B] = 1; sec(15);
check(V[HYD.P_B] < 3100 && !casOn('HYD_B_PRSS_HIGH'), 'back to AUTO + AC pump: over-pressure decays');
// leak and starvation
V[FAIL.HYD_LEAK_A] = 2; sec(130);
check(V[HYD.RES_A] === 1 && casOn('HYD_A_QTY_LOW'), `burst: reservoir A ${V[HYD.QTY_A]} l -> QTY LOW`);
sec(70); check(V['HYDRAULIC SWITCH:' + HPUMP.PumpA] === 0, 'reservoir empty: pump A stops (cavitation)');
holdA = 3000;                                                       // the sim's accumulator keeps its charge (nothing bleeds it in EX1)
sec(15); check(V[HYD.PMP_A_FAIL] === 1 && casOn('HYD_A_PRSS_LOW'), 'then PRSS LOW and PMP FAIL (relay on, no pressure)');
check(hyd.pA < 1000 && V[HYD.P_A_SYS] < 1000, `starved with the sim accumulator still at 3000 psi: the add-on's A pressure bled to ${Math.round(hyd.pA)} psi`);
V[FAIL.HYD_LEAK_A] = 0; V[OH.HYD_SYS_A] = 0; sec(2);
check(V[HYD.RES_A] === 0 && V[HYD.QTY_A] > 5.5, 'repaired on the ground, SYSTEM A out: serviced although the sim still holds 3000 psi');
holdA = -1; V[OH.HYD_SYS_A] = 1; sec(8);
check(V[HYD.RES_A] === 0 && V[HYD.P_A] > 2900, 'pump A back on: A normal');
// pump overheat
V[FAIL.HYD_OVHT_B] = 1; sec(240);
check((V[HYD.PMP_OVHT] & 2) !== 0 && casOn('HYD_B_TEMP_HIGH'), `B pump overheat: PMP OVHT + TEMP HIGH (fluid ${V[HYD.T_B]} C)`);
V[FAIL.HYD_OVHT_B] = 0; sec(1200); check(!casOn('HYD_B_TEMP_HIGH'), `repaired: cools down, TEMP HIGH clears (${V[HYD.T_B]} C)`);
// brake change-over valve
holdB = 2000; sec(1); check(V[HYD.COV] === 1 && V[HYD.ALT_BRK] === 2 && casOn('ALT_BRK_ON'), 'B < 2300 psi with A normal: automatic change-over, ALT BRK ON (blue)');
holdB = 2320; sec(3); check(V[HYD.COV] === 1 && !casOn('NORM_BRK_FAIL'), 'B climbing through 2300-2350 psi (valve still alternate): no NORM BRK FAIL (review #1)');
holdB = -1; sec(3); check(V[HYD.COV] === 0 && !casOn('ALT_BRK_ON'), 'B back: normal brakes');
holdA = 2000; V[OH.HYD_ALT_BRK] = 1; sec(1); check(V[HYD.COV] === 0, 'BRK COV pushed with A < 2300 psi: the valve stays normal (T-LG p72)');
holdA = -1; sec(2); check(V[HYD.COV] === 1 && V[HYD.ALT_BRK] === 1, 'A normal: BRK COV selects alternate');
V[OH.HYD_ALT_BRK] = 0; sec(1); V[FAIL.BRK_COV] = 1; holdB = 200; sec(2);
check(V[HYD.COV] === 0 && casOn('ALT_BRK_FAIL'), 'valve stuck normal, B lost: ALT BRK FAIL');
check(brakes.k === 0, 'and the pedals have no brake pressure (B dead behind the stuck valve)');
V[FAIL.BRK_COV] = 0; holdB = -1; sec(3); V[FAIL.BRK_XDCR] = 1; sec(1);
check(casOn('BRK_COV_FAIL') && V[HYD.COV_FAIL] === 1 && brakes.k === 1, 'supply transducer: BRK COV FAIL, brakes still work');
V[FAIL.BRK_XDCR] = 0; sec(1);

// ================================================================ landing gear
check(V[LEVER.GEAR] === 1 && V[GEAR.DN + 'N'] === 1 && V[GEAR.UNLK + 'N'] === 0, 'on the ground: lever DN, three greens');
V[GEARX.REQ] = 1; sec(1); check(V[LEVER.GEAR] === 1 && V[GEARX.LOCKED] === 1, 'lever UP on the ground: refused (lever lock, WOW)');
V[GEAR.DNLCKREL] = 1; V[GEARX.REQ] = 1; sec(1);
check(V[LEVER.GEAR] === 0 && V['GEAR HANDLE POSITION'] === 1 && V[GEAR.UNLK + 'L'] === 1, 'DN LCK REL: lever UP, gear stays down (PSEU), UNLK red');
V[GEARX.REQ] = 1; sec(3); check(V[LEVER.GEAR] === 1 && V[GEAR.UNLK + 'L'] === 0, 'lever back DN');
gear.onGearKey('GEAR_UP', 0); sec(1); check(V[LEVER.GEAR] === 1, 'hardware GEAR UP on the ground: refused');
// take-off and retraction
ground(false); sec(1); gear.onGearKey('GEAR_TOGGLE', 0); sec(1);
check(V[LEVER.GEAR] === 0 && V['GEAR HANDLE POSITION'] === 0 && V[GEARX.SEL] === 1, 'airborne: lever UP, UP solenoid, sim handle UP');
check(gear.retracting && V['BRAKE LEFT POSITION'] > 0.15, 'wheel de-spin: ~20 % brake while retracting');
sec(10); check(V['GEAR CENTER POSITION'] < 0.01 && V[GEARX.SEL] === 0 && V[GEAR.UNLK + 'N'] === 0, 'gear up and locked in ~8 s: selector neutral, lights out');
check(V['BRAKE LEFT POSITION'] < 0.01, 'de-spin off');
// system A lost, lever DN: nothing happens
V[OH.HYD_SYS_A] = 0; sec(5); holdA = 0; sec(1);
V[GEARX.REQ] = 1; sec(5);
check(V[LEVER.GEAR] === 1 && V['GEAR HANDLE POSITION'] === 0 && V['GEAR CENTER POSITION'] < 0.01, 'A lost: lever DN, the gear stays up');
check(V[GEAR.UNLK + 'L'] === 1 && V[GEAR.UNLK + 'N'] === 1 && V[GEAR.DN + 'N'] === 0, 'three red UNLK (lever DN, not down-locked - F-LG p4)');
// emergency extension on B
V[GEARX.EMG] = 1; sec(5); check(casOn('LDG_EMG_ACTIVATED') && V['GEAR HANDLE POSITION'] === 0, 'LDG EMG pulled: ACTIVATED, uplocks releasing (restricted B)');
sec(8); check(V['GEAR HANDLE POSITION'] === 1 && valveOpen, 'after 12 s: sim handle DN, EX1 valve LdgAltExt open (B feeds the gear)');
sec(14); check(V[GEAR.DN + 'L'] === 1 && V[GEAR.DN + 'N'] === 1 && V[GEAR.DN + 'R'] === 1, 'three greens about 25 s after the pull (F-LG p22)');
V[GEARX.REQ] = 1; sec(2); check(V['GEAR HANDLE POSITION'] === 1, 'handle pulled: lever UP does nothing (normal circuit bypassed)');
V[GEARX.REQ] = 1; sec(1);
// emergency with B dead too: no extension
ground(false); V['GEAR HANDLE POSITION'] = 0; for (const leg of ['GEAR LEFT POSITION', 'GEAR CENTER POSITION', 'GEAR RIGHT POSITION']) { V[leg] = 0; }
V[GEARX.REQ] = 3;                                                   // bench reset of the sim handle: keep the lever DN
V[GEARX.EMG] = 0; sec(1); holdB = 0; V[GEARX.EMG] = 1; valveDeafK = true; sec(30);
check(V['GEAR HANDLE POSITION'] === 0 && V['GEAR CENTER POSITION'] < 0.01, 'A and B lost: the emergency handle cannot extend the gear (QRH p168)');
holdB = -1; sec(30); check(V['GEAR CENTER POSITION'] > 0.99 && valveOpen, 'B restored with the handle pulled: the gear comes down (valve key ignored: opened by the TARGET POS fallback)');
valveDeafK = false;
V[GEARX.EMG] = 0; holdA = -1; V[OH.HYD_SYS_A] = 1; sec(5); valveOpen = false; sec(6);
check(!valveOpen || K.slice(-40).some(k => k[0] === 'HYDRAULIC_VALVE_CLOSE'), 'handle stowed: the valve is closed again');
// GEAR_RET failure
V[FAIL.GEAR_RET] = 1; V[GEARX.REQ] = 2; sec(5); check(V[LEVER.GEAR] === 0 && V['GEAR HANDLE POSITION'] === 1, 'gear will not retract: lever UP, gear stays down');
V[FAIL.GEAR_RET] = 0; sec(10); check(V['GEAR CENTER POSITION'] < 0.01, 'repaired: the gear follows the lever up');
V[GEARX.REQ] = 3; sec(15); check(V['GEAR CENTER POSITION'] > 0.99, 'lever DN: down in < 15 s');
V['GEAR HANDLE POSITION'] = 0; sec(10);                              // a WASM / SimConnect tool moves the sim handle (bypasses the intercepts)
check(V[LEVER.GEAR] === 0 && V['GEAR CENTER POSITION'] < 0.01, 'external sim handle UP in the air: taken as a lever request, gear up (review #6)');
V['GEAR HANDLE POSITION'] = 1; sec(15); check(V[LEVER.GEAR] === 1 && V['GEAR CENTER POSITION'] > 0.99, 'external handle DOWN: lever DN, gear down');

// ================================================================ brakes
check(Math.abs(axisToFrac(0) - 0.27) < 1e-6 && fracToAxis(0.27) === 0 && fracToAxis(1) === 16383 && fracToAxis(0) === -16383, 'brake axis curve and its inverse (SDK)');
ground(true); sec(5);
K.length = 0; brakes.onBrakeKey('AXIS_LEFT_BRAKE_SET', 8191); check(K.length === 1 && K[0][1] === 8191, 'normal hydraulics: the pilot axis goes through untouched');
holdB = 1000; sec(1); holdA = 1000; sec(1);
check(brakes.k > 0.5 && brakes.k < 0.6, `A and B at 1000 psi: pedal effect ${Math.round(brakes.k * 100)} %`);
K.length = 0; brakes.onBrakeKey('AXIS_LEFT_BRAKE_SET', 16383);
check(K.length === 1 && Math.abs(axisToFrac(K[0][1]) - brakes.k) < 0.02, `full pedal re-sent scaled (${K[0][1]})`);
holdA = 0; holdB = 0; sec(1); K.length = 0; brakes.onBrakeKey('BRAKES', 0); check(K.length === 0 && brakes.k === 0, 'no pressure: keyboard brake dropped, k = 0');
holdA = -1; holdB = -1; sec(3); brakes.onBrakeKey('AXIS_LEFT_BRAKE_SET', -16383); brakes.onBrakeKey('AXIS_RIGHT_BRAKE_SET', -16383);
// E/P brake: park, applications, accumulator
V[OH.HYD_SYS_B] = 0; V[OH.HYD_STBY] = -1; sec(2); holdB = 0; sec(1);
V[BRK.PBRK_REQ] = 1; sec(2); check(V[BRK.PBRK] === 2 && V['BRAKE PARKING POSITION'] === 1 && V[BRK.EP_ON] === 1, 'PARK: sim park brake set, E/P-BRK ON (B off - accumulator holds it)');
check(casOn('P_BRK_ON_S') && !casOn('P_BRK_ON'), 'P-BRK ON blue (no T/O power)');
let n = 0; const p0 = V[HYD.P_BRK];
for (let i = 0; i < 12 && V[HYD.P_BRK] >= 1958; i++) { V[BRK.PBRK_REQ] = 1; sec(1); V[BRK.PBRK_REQ] = 1; sec(1); n++; }
check(n >= 6 && n <= 8, `${n} park applications from ${p0} psi until ACCU PRSS LOW (>= 6, F-HYD p26)`);
check(casOn('E_P_BRK_ACCU_PRSS'), 'E/P-BRK ACCU PRSS');
holdB = -1; V[OH.HYD_SYS_B] = 1; V[OH.HYD_STBY] = 0; sec(10);
check(V[HYD.P_BRK] > 2900 && !casOn('E_P_BRK_ACCU_PRSS'), `B back: accumulator recharged through the check valve (${V[HYD.P_BRK]} psi)`);
V[BRK.PBRK_REQ] = 4; sec(1); V[BRK.PBRK_REQ] = 2; sec(1); V[BRK.PBRK_REQ] = 2; sec(1); V[BRK.PBRK_REQ] = 2; sec(1);
check(Math.abs(V[BRK.PBRK] - 0.3) < 0.01 && Math.abs(V['BRAKE LEFT POSITION'] - 0.3) < 0.03 && V['BRAKE PARKING POSITION'] === 0, 'emergency brake 30 %: symmetric braking, no park brake');
V[BRK.PBRK_REQ] = 4; sec(1); check(V['BRAKE LEFT POSITION'] < 0.01, 'lever OFF: released');
brakes.onParkKey('PARKING_BRAKES', 0); sec(1); check(V[BRK.PBRK] === 2, 'hardware park brake key: PARK');
brakes.onParkKey('PARKING_BRAKE_SET', 0); sec(1); check(V[BRK.PBRK] === 0 && V['BRAKE PARKING POSITION'] === 0, 'PARKING_BRAKE_SET 0: released');
V['BRAKE PARKING POSITION'] = 1; sec(2); check(V[BRK.PBRK] === 2 && V['BRAKE PARKING POSITION'] === 1, 'external park brake set (WASM tool): lever to PARK, not undone (review #6)');
V['BRAKE PARKING POSITION'] = 0; sec(2); check(V[BRK.PBRK] === 0 && V['BRAKE PARKING POSITION'] === 0, 'external release: lever OFF');
// anti-skid and touchdown protection
check(V[BRK.ASKID_NORM] === 0 && V['ANTISKID BRAKES ACTIVE'] === 1, 'normal anti-skid ok; the sim anti-skid follows');
V[FAIL.ASKID_NORM] = 2; sec(2); check(casOn('NORM_ANTISKID_FAIL') && V['ANTISKID BRAKES ACTIVE'] === 0, 'NORM ANTISKID FAIL: the sim anti-skid off (normal brakes selected)');
V[OH.HYD_ALT_BRK] = 1; sec(2); check(V['ANTISKID BRAKES ACTIVE'] === 1, 'BRK COV -> alternate brakes: alternate anti-skid works (QRH p214)');
V[OH.HYD_ALT_BRK] = 0; V[FAIL.ASKID_NORM] = 0; sec(2);
ground(false); sec(1); check(brakes.k === 0, 'in the air: brakes dumped (touchdown protection)');
ground(true); V['GROUND VELOCITY'] = 20; sec(1); check(brakes.k === 0, 'touchdown at 20 kt: still dumped');
sec(3); check(brakes.k === 1, 'released 3 s after WOW');
V['GROUND VELOCITY'] = 0;
// brake temperature
V['BRAKE LEFT POSITION'] = 1; V['BRAKE RIGHT POSITION'] = 1; V['GROUND VELOCITY'] = 60; const t0 = V['L:DO328_BRK_T_LIB'];
sec(10); check(V['L:DO328_BRK_T_LIB'] - t0 > 80, `braking at 60 kt for 10 s: inboard brake +${V['L:DO328_BRK_T_LIB'] - t0} C`);
V['BRAKE LEFT POSITION'] = 0; V['BRAKE RIGHT POSITION'] = 0; V['GROUND VELOCITY'] = 0;
V[FAIL.BRK_TEMP] = 1; sec(1); check(casOn('BRK_TEMP_FAIL') && V[BRK.T_FAIL] === 15, 'BTMS failure: BRK TEMP FAIL'); V[FAIL.BRK_TEMP] = 0; sec(1);

// ================================================================ flaps: FCU gate on the real B pressure, B run dry
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 0; V['FLAPS HANDLE INDEX'] = 0; sec(1);
V['L:DO328_OH_CB_D13'] = 1; sec(1);                                  // CB D13 (B pressure transducer) pulled
V['FLAPS HANDLE INDEX'] = 1; sec(1);
check(!casOn('FLAP_CTRL_FAIL'), `flap selected with the B transducer unpowered (P_B ${V[HYD.P_B]}): no FLAP CTRL FAIL (review #5)`);
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 12; V['L:DO328_OH_CB_D13'] = 0; sec(1);
V[FAIL.HYD_LEAK_B] = 2; holdB = 3000; let tt = 0; while (!hyd.starvedB && tt++ < 400) { sec(1); } sec(30);
check(hyd.starvedB && hyd.pB < 2600, `B run dry (sim accumulator 3000 psi): the add-on's B ${Math.round(hyd.pB)} psi`);
fl.onFlapKey('FLAPS_INCR', 0); V['FLAPS HANDLE INDEX'] = 2; sec(1);
check(V['FLAPS HANDLE INDEX'] === 1 && V[LEVER.FLAP] === 2, 'flap lever 20 with B dry: the sim handle is held at 12 (the EX1 flaps would still run on the accumulator)');
check(casOn('FLAP_CTRL_FAIL'), 'and FLAP CTRL FAIL (lever moved, flaps do not follow)');
V[FAIL.HYD_LEAK_B] = 0; V[OH.HYD_SYS_B] = 0; V[OH.HYD_STBY] = -1; sec(2); holdB = -1; V[OH.HYD_SYS_B] = 1; V[OH.HYD_STBY] = 0; sec(5);
check(!hyd.starvedB && V['FLAPS HANDLE INDEX'] === 2, 'serviced: the flaps run to the lever');
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 20; sec(1); check(!casOn('FLAP_CTRL_FAIL'), 'FLAP CTRL FAIL clears');

// ================================================================ nosewheel steering
const deg = (): number => Math.round(V['NOSEWHEEL MAX STEERING ANGLE'] || 0);          // v0.64c: degrees, written as a plain number
V['RUDDER POSITION'] = 1;   // v1.91: full pedal - the limit written is the authority x pedal (nwsProp), so the authority checks below hold at full pedal
V[NWS.OFF] = 1; sec(2); check(deg() === 0 && casOn('NWS_INOP'), 'NWS OFF: no steering, NWS INOP');
V[NWS.OFF] = 0; sec(2); check(deg() === 10 && V[NWS.ACTIVE] === 1, 'NWS ON: pedals +-10 deg (T-LG p82)');
check(U['NOSEWHEEL MAX STEERING ANGLE'] === 'number', 'v0.64c: steering limit written as plain degrees (the sim does not convert units for this var)');
V['STEER INPUT CONTROL'] = 0.4; sec(1); check(deg() === 10, 'tiller without NWS HIGH: nothing more');
V[NWS.HIGH] = 1; sec(1); check(deg() === 60 && casOn('NWS_HIGH_S'), 'NWS HIGH + tiller: +-60 deg, NWS HIGH blue');
V['L:DO328_TLA_1'] = 90; V['L:DO328_TLA_2'] = 90; sec(1); check(casOn('NWS_HIGH'), 'NWS HIGH with T/O power: amber'); V['L:DO328_TLA_1'] = 0; V['L:DO328_TLA_2'] = 0;
V['STEER INPUT CONTROL'] = 0; V[NWS.HIGH] = 0; V[NWS.FULL] = 1; sec(2); check(deg() === 10, "v1.23 setting 'pedals 60', NWS HIGH off (take-off / landing): pedals +-10 deg (was +-60 at any speed)");
V[NWS.HIGH] = 1; sec(2); check(deg() === 60, "v1.23 setting 'pedals 60', NWS HIGH on, taxi speed: pedals +-60 deg (stand in for the tiller)");
V['GROUND VELOCITY'] = 21; sec(1); check(Math.abs(V[NWS.MAX] - 35) <= 1, `v1.23 ... 21 kt: faded to ~35 deg (${V[NWS.MAX]})`);
V['GROUND VELOCITY'] = 60; sec(1); check(Math.abs(V[NWS.MAX] - 1) <= 0.6, `v1.23 ... 60 kt with NWS HIGH still on: pedal authority (v1.83: scheduled, 1 deg: ${V[NWS.MAX]})`);
V['GROUND VELOCITY'] = 0; V[NWS.HIGH] = 0; V[NWS.FULL] = 0; sec(2);
for (const [kt, want] of [[0, 10], [15, 10], [20, 10], [40, 5.5], [50, 3.25], [60, 1], [80, 1], [140, 1]] as [number, number][]) {
  V['GROUND VELOCITY'] = kt; sec(1); check(Math.abs(nws.maxDeg - want) < 0.05, `v1.83 pedal schedule ('real'): ${kt} kt -> ${nws.maxDeg.toFixed(2)} deg (want ${want})`);
}
V['GROUND VELOCITY'] = 120; V['STEER INPUT CONTROL'] = 0.4; V[NWS.HIGH] = 1; sec(1); check(deg() === 60, 'v1.79: the tiller (NWS HIGH) is not scheduled');
V['STEER INPUT CONTROL'] = 0; V[NWS.HIGH] = 1; V[NWS.FULL] = 1; sec(1);
V['GROUND VELOCITY'] = 0;
// v0.60 (the author: 'it seems to automatically change back to real'): after start-up the store no longer overrides the L:var
DS[NWS.CFG] = 'real'; sec(3); check(deg() === 60 && V[NWS.FULL] === 1, "v0.60: a stale store value does not put the mode back to 'real'");
{ const n2 = new NwsLogic(hyd); DS[NWS.CFG] = 'full'; V[NWS.FULL] = 0; n2.update(nowMs); check(V[NWS.FULL] === 1, "v0.60: the stored 'full' is restored at start-up");
  V[NWS.FULL] = 0; n2.update(nowMs + 6000); check(V[NWS.FULL] === 0, 'v0.60: ... but only during the first 5 s'); }
V[NWS.FULL] = 0; V[NWS.HIGH] = 0; DS[NWS.CFG] = 'real'; sec(2);   // v1.23: HIGH back off as before
holdB = 1150; sec(1); check(deg() === 5, `B 1150 psi (DC pump only): authority reduced to ${deg()} deg`);
holdB = -1; sec(3);
V[FAIL.NWS] = 1; sec(1); check(deg() === 0 && (V[NWS.FAIL] & 1) === 1 && !casOn('NWS_FAIL'), 'NWS control unit failure: no steering, NWS FAIL (CAS inhibited on the ground with engines off)');
V['PUSHBACK STATE'] = 1; sec(1); check(deg() === 60, 'towing (sim pushback turning): free to 60 deg');
V['PUSHBACK STATE'] = 3; V[FAIL.NWS] = 0; sec(2);
ground(false); V['CONTACT POINT IS ON GROUND:0'] = 0; sec(1); check(deg() === 0 && V[NWS.ACTIVE] === 0, 'nose wheel off the ground: no steering');
ground(true); sec(0.3); check(deg() === 0, 'touchdown: not before 0.5 s'); sec(0.5); check(deg() === 10, 'then pedal steering (T-LG p83)');

// ---------------------------------------------------------------- v1.91 proportional pedal limit (live session 4)
{ const near = (a: number, b: number): boolean => Math.abs(a - b) < 0.02;
  check(near(nwsProp(1, 0.2, 100, false), 0.2), `v1.91 100 kt, 1 deg authority, 20 % pedal: 0.2 deg (${nwsProp(1, 0.2, 100, false)})`);
  check(near(nwsProp(1, 0.02, 100, false), 0.02), 'v1.91 ... 2 % pedal: 0.02 deg (v1.90: the full 1 deg from ~2 %)');
  check(near(nwsProp(10, 0.05, 10, false), 3) && near(nwsProp(10, 0.5, 10, false), 10), 'v1.91 taxi (10 kt): the sim\'s own 60 deg per pedal, clipped at 10 (as before)');
  check(near(nwsProp(60, 0.5, 5, false), 30), "v1.91 'pedals 60' + NWS HIGH at 5 kt: 30 deg at half pedal (as before)");
  check(near(nwsProp(7.75, 0.1, 30, false), Math.min(7.75, (60 + (7.75 - 60) * 0.5) * 0.1)), 'v1.91 30 kt: half way between the sim gain and the authority');
  check(near(nwsProp(5.5, 0.4, 40, false), 2.2), 'v1.91 40 kt: proportional (5.5 x 0.4)');
  check(near(nwsProp(60, 0, 120, true), 60) && near(nwsProp(60, 0, 3, true), 60), 'v1.91 tiller / towing: passed through at any pedal');
  check(nwsProp(0, 1, 50, false) === 0 && nwsProp(-1, 1, 50, false) === 0, 'v1.91 no authority (NWS off / failed): 0');
  // continuity across the blend edges (no jump in the limit for a fixed pedal as the speed changes)
  const sched = (kt: number): number => 10 + (1 - 10) * Math.max(0, Math.min(1, (kt - 20) / 40));
  const step = (h: number): number => { let w = 0;
    for (let p = 0.02; p <= 1; p += 0.02) { for (let kt = 0; kt < 80; kt += h) { w = Math.max(w, Math.abs(nwsProp(sched(kt + h), p, kt + h, false) - nwsProp(sched(kt), p, kt, false))); } }
    return w; };
  const w1 = step(0.25), w2 = step(0.01);
  check(w2 < w1 / 10 && w2 < 0.03, `v1.91 limit continuous over speed (largest change per 0.25 kt ${w1.toFixed(3)} deg, per 0.01 kt ${w2.toFixed(4)} - shrinks with the step: no jump)`);
  // in the loop: 100 kt, 'real', 1 deg authority, 20 % pedal -> written 0.2; fast() follows a pedal change without an update()
  V['GROUND VELOCITY'] = 100; V['RUDDER POSITION'] = 0.2; sec(1);
  check(near(V['NOSEWHEEL MAX STEERING ANGLE'], 0.2) && near(nws.maxDeg, 1), `v1.91 loop: 100 kt, 20 % pedal -> limit ${V['NOSEWHEEL MAX STEERING ANGLE']} (authority ${nws.maxDeg})`);
  V['RUDDER POSITION'] = -0.5; nws.fast(nowMs + 16);
  check(near(V['NOSEWHEEL MAX STEERING ANGLE'], 0.5), `v1.91 fast(): pedal -50 % -> ${V['NOSEWHEEL MAX STEERING ANGLE']} within the frame`);
  V['GROUND VELOCITY'] = 0; V['RUDDER POSITION'] = 1; sec(1); check(deg() === 10, 'v1.91 back to taxi: 10 deg at full pedal');
}

Date.now = realNow;
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
if (fails) { process.exitCode = 1; }
