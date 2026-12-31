// Offline test of the v0.54 fuel quantity gauging (FqLogic): processors (fault / power, 5 s ARINC timeout), QTY FAIL before / after
// engine start, calculated fuel, FUEL SET LMAN / RMAN entry, QTY ACCUR attitude error, contamination, low-level sensor, the refuel panel
// on the processors' reading (HELP, state 10), CAS conditions and the EICAS / RMU text.  Mock SimVar / DataStorage + clock.
// Run: esbuild --bundle --platform=node test/fq_bench.ts --outfile=test/fq_bench.js && node test/fq_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {}; const DS: Record<string, string> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string): number => V[n] || 0,
  SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => { V[n] = v; return Promise.resolve(); },
};
(globalThis as any).GetStoredData = (k: string): string => DS[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string): void => { DS[k] = v; };
let nowMs = 1e6;
const realNow = Date.now; Date.now = (): number => nowMs;
import { BUS } from '../ts/src/shared/ElecTopology';
import { RF, fqDisplay } from '../ts/src/shared/Fuel';
import { FAIL, FUEL } from '../ts/src/shared/LVars';
import { TankLogic } from '../ts/src/systems/TankLogic';
import { FqLogic } from '../ts/src/systems/FqLogic';
import { RefuelLogic } from '../ts/src/systems/RefuelLogic';
import { CasLogic } from '../ts/src/systems/CasLogic';
import { CAS_TABLE } from '../ts/src/shared/CasTable';
import { CB } from '../ts/src/shared/Cb';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const tanks = new TankLogic(), fq = new FqLogic(), rf = new RefuelLogic(), cas = new CasLogic();
const tick = (n = 1): void => {
  for (let i = 0; i < n; i++) { nowMs += 100; CB.refresh(); tanks.update(0.1); fq.update(nowMs, tanks); rf.update(nowMs, 0.1, tanks, fq); cas.update(); }
};
const sec = (s: number): void => tick(Math.round(s * 10));
const casOn = (k: string): boolean => { const n = CAS_TABLE.findIndex(m => m.k === k); return n >= 0 && ((V['L:DO328_CAS_' + Math.floor(n / 30)] || 0) & (1 << (n % 30))) !== 0; };
const G = 6.7, L = 'FUEL TANK LEFT MAIN QUANTITY', R = 'FUEL TANK RIGHT MAIN QUANTITY';
const BUSV = (k: string): string => 'ELECTRICAL BUS VOLTAGE:' + (BUS as Record<string, number>)[k];
for (const [k, i] of Object.entries(BUS)) { V['ELECTRICAL BUS VOLTAGE:' + i] = /AC/.test(k) ? 115 : 28; }
V['SIM ON GROUND'] = 1; V['FUEL WEIGHT PER GALLON'] = G; V['AMBIENT TEMPERATURE'] = 15;
V[L] = 2500 / G; V[R] = 2500 / G; sec(1);
const eng = (n: number, on: boolean): void => { V['GENERAL ENG COMBUSTION:' + n] = on ? 1 : 0; V['TURB ENG N2:' + n] = on ? 70 : 0; V['L:DO328_ENG_RUN_' + n] = on ? 1 : 0; };
const burn = (n: number, lbs: number): void => {                     // engine n burns lbs from its wing over 10 s
  for (let i = 0; i < 100; i++) { V[n === 1 ? L : R] -= lbs / 100 / G; V['GENERAL ENG FUEL USED SINCE START:' + n] = (V['GENERAL ENG FUEL USED SINCE START:' + n] || 0) + lbs / 100; tick(1); }
};

// ================================================================ normal gauging
check(V[FUEL.FQ_MODE_L] === 0 && V[FUEL.FQ_L] === 2500 && V[FUEL.FQ_GAUGE_L] === 2500 && V[FUEL.QTY_FAIL] === 0, 'normal: FQ 2500 lb gauged, processor reading 2500');
check(fqDisplay(0, k => V[k] || 0).txt === '2500' && !fqDisplay(0, k => V[k] || 0).amber, 'EICAS / RMU text: 2500 white');
eng(1, true); eng(2, true); sec(1); burn(1, 300); burn(2, 300);
check(Math.abs(V[FUEL.CALC_L] - 2200) < 1 && V[FUEL.FQ_L] === 2200, `engines running, 300 lb burnt: gauged 2200, calculated ${V[FUEL.CALC_L]}`);
// ================================================================ processor fault after engine start -> calculated, amber C
V[FAIL.FQ_PROC_L] = 1; sec(1);
check((V[FUEL.QTY_FAIL] & 1) === 1 && V[FUEL.FQ_MODE_L] === 2 && V[FUEL.FQ_L] === 2200, 'LH processor fault after start: QTY FAIL, calculated 2200 (QRH: automatic reversion)');
const d1 = fqDisplay(0, k => V[k] || 0);
check(d1.txt === 'C2200' && d1.amber, `EICAS shows '${d1.txt}' in amber`);
check(casOn('L_FUEL_QTY_FAIL') && (V[FUEL.MAN_OK] & 1) === 0, 'CAS L FUEL QTY FAIL; LMAN not offered (failed after the start)');
burn(1, 200); check(V[FUEL.FQ_L] === 2000, `calculated counts down with the fuel used: ${V[FUEL.FQ_L]}`);
check(V[FUEL.FQ_GAUGE_L] === -1, 'processor reading invalid (refuel panel dashes)');
check(!casOn('L_FEED_TANK_LOW') || V[FUEL.Q_FEED_L] >= 160, 'FEED TANK LOW not from a failed processor');
eng(1, false); sec(2); check(V[FUEL.FQ_MODE_L] === 2 && V[FUEL.FQ_L] === 2000, 'engine shut down: the calculated value stays (gauging still failed)');
V[FAIL.FQ_PROC_L] = 0; sec(1); check(V[FUEL.FQ_MODE_L] === 0 && V[FUEL.FQ_L] === 2000 && !casOn('L_FUEL_QTY_FAIL'), 'repaired: gauged again');
// ================================================================ failure before engine start (DC BUS 2 lost: no ARINC data for 5 s)
eng(2, false); sec(1);
V[BUSV('DC_BUS_2')] = 0; sec(4); check((V[FUEL.QTY_FAIL] & 1) === 0, 'LH processor unpowered 4 s: not failed yet');
sec(1.5); check((V[FUEL.QTY_FAIL] & 1) === 1 && V[FUEL.FQ_MODE_L] === 1 && (V[FUEL.MAN_OK] & 1) === 1, 'after 5 s without data: QTY FAIL before engine start -> amber dashes, LMAN offered');
check(fqDisplay(0, k => V[k] || 0).txt === '----', 'EICAS: ----');
V[FUEL.MAN_L] = 2001; sec(0.5); check(V[FUEL.FQ_MODE_L] === 2 && V[FUEL.FQ_L] === 2000, 'LMAN 2000 entered (magna-sticks): shown as C2000');
V['GENERAL ENG FUEL USED SINCE START:1'] = 0; eng(1, true); sec(1); burn(1, 150);
check(V[FUEL.FQ_L] === 1850 && V[FUEL.FQ_MODE_L] === 2, `engine started, 150 lb used: C${V[FUEL.FQ_L]}`);
V[BUSV('DC_BUS_2')] = 28; sec(1);
check(V[FUEL.FQ_MODE_L] === 0 && V[FUEL.MAN_L] === 0 && (V[FUEL.MAN_OK] & 1) === 0, 'power back: gauged, the manual entry dropped');
// ================================================================ QTY ACCUR: attitude-sensitive error
V[FAIL.FQ_UNIT_R] = 1; sec(1); check((V[FUEL.QTY_ACCUR] & 2) === 2 && casOn('R_FUEL_QTY_ACCUR') && (V[FUEL.QTY_FAIL] & 2) === 0, 'RH probe failed: QTY ACCUR (blue), not FAIL');
const tR = tanks.total('R');
V['PLANE PITCH DEGREES'] = -8; sec(90);
check(V[FUEL.FQ_R] > tR * 1.03 && V[FUEL.FQ_R] < tR * 1.045, `8 deg nose up for 90 s: reads ${V[FUEL.FQ_R]} for ${Math.round(tR)} lb`);
V['PLANE PITCH DEGREES'] = 0; sec(120); check(Math.abs(V[FUEL.FQ_R] - tR) < 10, 'level again: the error settles out');
V[FAIL.FQ_UNIT_R] = 0; sec(1);
// ================================================================ contamination
V[FAIL.FUEL_CONTAM_R] = 1; sec(1);
check(casOn('R_FUEL_CONTAMIN') && (V[FUEL.QTY_ACCUR] & 2) === 2 && Math.abs(V[FUEL.FQ_R] - tR * 1.03) < 2, `water in RH fuel: CONTAMIN + ACCUR, reads 3 % high (${V[FUEL.FQ_R]})`);
// ================================================================ low-level sensor
V[FAIL.FUEL_LOWSNS_L] = 1; sec(1); check((V[FUEL.LOW_FAIL] & 1) === 1 && casOn('L_FUEL_LOW_FAIL'), 'LH low-level sensor: L FUEL LOW FAIL');
V[FAIL.FUEL_LOWSNS_L] = 0; sec(1);
// ================================================================ imbalance from the indicated quantities
V[FAIL.FUEL_CONTAM_R] = 0; eng(1, false); eng(2, false); sec(1);
V[L] = 2000 / G; V[R] = 2400 / G; sec(1); check(casOn('FUEL_ASYM'), 'imbalance 400 lb: FUEL ASYM');
V[BUSV('DC_BUS_2')] = 0; sec(6); check(!casOn('FUEL_ASYM') && V[FUEL.FQ_MODE_L] === 1, 'LH gauging lost before start (dashes): no imbalance message');
V[BUSV('DC_BUS_2')] = 28; sec(1); V[L] = 2400 / G; sec(1);
// ================================================================ refuel panel on the processors
V['L:DO328_DOOR_REFUEL'] = 100; V[RF.MASTER] = 1; V[RF.TRUCK] = 1; V[RF.SET] = 6001; sec(1);
check(V[RF.STATE] === 2 && V[RF.VALVE_L] === 1 && V[RF.VALVE_R] === 1, 'automatic refuel to 6000 lb: both valves open');
V[FAIL.FUEL_CONTAM_R] = 1; sec(1);
let t = 0; while (V[RF.STATE] === 2 && t++ < 3000) { tick(1); }
const trueR = tanks.total('R');
check(Math.abs(V[FUEL.FQ_GAUGE_R] - 3000) < 15 && trueR < 2930 && trueR > 2890, `RH contaminated: its processor stops at ${V[FUEL.FQ_GAUGE_R]} - really ${Math.round(trueR)} lb in the wing`);
V[FAIL.FUEL_CONTAM_R] = 0; V[RF.SET] = 7001; sec(0.5);
V[FAIL.FQ_PROC_L] = 1; sec(1);
check(V[RF.STATE] === 10 && V[RF.VALVE_L] === 0 && V[FUEL.FQ_GAUGE_L] === -1, 'LH processor fault while refuelling: LH valve closed, state 10 (HELP)');
V[FAIL.FQ_PROC_L] = 0; V[RF.MASTER] = 0; V[RF.TRUCK] = 0; sec(1);

// ================================================================ v1.86: the 5 s power-loss timer runs on update steps / sim time
{
  const busy = (): boolean => (V[FUEL.QTY_FAIL] & 1) === 1;
  // a sim freeze: the bus reads unpowered on the frame before an 8 s freeze and on the first frame after it -> no QTY FAIL
  V[BUSV('DC_BUS_2')] = 0; tick(1); nowMs += 8000; tick(1);
  check(!busy(), 'v1.86 freeze: 8 s wall-clock jump with the bus off for 2 frames - no L FUEL QTY FAIL (was: failed)');
  V[BUSV('DC_BUS_2')] = 28; sec(1);
  // a real power loss still fails after 5 s
  V[BUSV('DC_BUS_2')] = 0; sec(4.8); const early = busy(); sec(0.4);
  check(!early && busy(), 'v1.86 unpowered: not failed at 4.8 s, failed by 5.2 s (ARINC 5 s)');
  V[BUSV('DC_BUS_2')] = 28; sec(1); check(!busy(), 'v1.86 power back: gauged again');
  // sim time: paused (E:SIMULATION TIME stops) for 20 s of wall clock with the bus off -> not failed; 5 s of sim time later -> failed
  let simT = 1000; V['E:SIMULATION TIME'] = simT; tick(2);
  V[BUSV('DC_BUS_2')] = 0; tick(1);
  for (let i = 0; i < 200; i++) { tick(1); }                       // paused: sim time frozen
  const paused = busy();
  for (let i = 0; i < 52; i++) { simT += 0.1; V['E:SIMULATION TIME'] = simT; tick(1); }
  check(!paused && busy(), `v1.86 pause: 20 s paused with the bus off - not failed (${paused}); 5.2 s of sim time later - failed`);
  V[BUSV('DC_BUS_2')] = 28; for (let i = 0; i < 10; i++) { simT += 0.1; V['E:SIMULATION TIME'] = simT; tick(1); }
  check(!busy(), 'v1.86 sim time: power back - gauged again');
  V['E:SIMULATION TIME'] = 0; sec(1);
}

Date.now = realNow;
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
if (fails) { process.exitCode = 1; }
