// v0.68c bench: DH / MDA kept apart (DH 0-2,500, MDA 0-16,000, PUSH PRE 200 / 1,500) and the captain / F/O baro + minimums sync.
// Run: esbuild --bundle --platform=node test/mins_bench.ts --outfile=test/mins_bench.js && node test/mins_bench.js
import { ApLogic, MINS } from '../ts/src/systems/ApLogic';
import { BARO_SYNC } from '../ts/src/shared/LVars';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const STORE: Record<string, string> = {};
(globalThis as any).GetStoredData = (k: string) => STORE[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string) => { STORE[k] = v; };
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => { if (n.indexOf('K:') !== 0) { V[n] = v; } return Promise.resolve(); },
};
(globalThis as any).Coherent = { call: (...a: (string | number)[]) => {
  if (a[0] === 'TRIGGER_KEY_EVENT' && a[1] === 'KOHLSMAN_SET') { const mb = (a[3] as number) / 16; V[`KOHLSMAN SETTING MB:${a[4]}`] = mb; }
  return Promise.resolve();
} };
(globalThis as any).RegisterViewListener = (_n: string, cb?: () => void) => { if (cb) { cb(); } return {}; };
Object.assign(V, { 'ELECTRICAL BUS VOLTAGE:8': 28, 'KOHLSMAN SETTING MB:1': 1013.25, 'KOHLSMAN SETTING MB:2': 1013.25, 'SIM ON GROUND': 1,
  'L:DO328_AHRS_VALID_1': 1, 'L:DO328_AHRS_VALID_2': 1, 'L:DO328_ADC_VALID_1': 1, 'L:DO328_ADC_VALID_2': 1 });
const lg = new ApLogic(); const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string, info = ''): void => { log.push((c ? 'ok   ' : 'FAIL ') + m + (info ? ' - ' + info : '')); if (!c) { fails++; } };
const run = (s: number): void => { for (let i = 0; i < Math.max(1, s * 10); i++) { T += 100; lg.update(T); } };
/** n detents on a knob, spaced ms apart (slow 400 ms = no acceleration) */
const turn = (id: string, n: number, ms = 400): void => {
  for (let k = 0; k < Math.abs(n); k++) { V[`L:DO328_FGP_K_${id}`] = (V[`L:DO328_FGP_K_${id}`] || 0) + Math.sign(n); T += ms; lg.update(T); }
  run(0.7);
};
const push = (id: string): void => { V[`L:DO328_FGP_N_${id}`] = (V[`L:DO328_FGP_N_${id}`] || 0) + 1; run(0.3); };
const ring = (i: number): void => { const lv = MINS.MDA(i); V[lv] = V[lv] > 0.5 ? 0 : 1; run(0.3); };
const st = (i: number): string => `DH ${V[MINS.DH(i)]} (${V[MINS.MDA(i)] > 0.5 ? 'MDA' : 'DH'}) dhv ${V[MINS.DHV(i)]} mdav ${V[MINS.MDAV(i)]}`;
run(1);
// ---- 1. carry-over of the old single value (v0.68 had DH_1 = 350 on the DH ring)
// (set before the first minsTick would be the real case; here a fresh logic object picks it up)
// ---- 2. DH: PUSH PRE 200, turn up fast, stops at 2,500
push('DH_L_P'); check(V[MINS.DH(1)] === 200 && V[MINS.DHV(1)] === 200, 'PUSH PRE on DH = 200 ft', st(1));
turn('DH_L', 60, 50); check(V[MINS.DH(1)] === 2500, 'DH stops at 2,500 ft', st(1));
// ---- 3. ring to MDA: shows the MDA value (none yet), PRE 1,500, spun up past 2,500 to the 16,000 limit
ring(1); check(V[MINS.DH(1)] === 0, 'ring -> MDA: last MDA value (none set) shown', st(1));
push('DH_L_P'); check(V[MINS.DH(1)] === 1500 && V[MINS.MDAV(1)] === 1500, 'PUSH PRE on MDA = 1,500 ft', st(1));
turn('DH_L', 30, 50); check(V[MINS.DH(1)] > 2500, 'MDA goes past 2,500 ft', st(1));
turn('DH_L', 80, 50); check(V[MINS.DH(1)] === 16000, 'MDA stops at 16,000 ft', st(1));
turn('DH_L', -5); check(V[MINS.DH(1)] === 15950, 'slow detents 10 ft', st(1));
// ---- 4. back to DH: the DH value is kept
ring(1); check(V[MINS.DH(1)] === 2500 && V[MINS.MDA(1)] === 0, 'ring -> DH: 2,500 kept', st(1));
check(!V[MINS.DH(2)] && !V[MINS.DHV(2)], 'F/O side untouched without sync', st(2));
// ---- 5. baro on the captain's side, F/O untouched
turn('BARO_L', 5); const b1 = V['KOHLSMAN SETTING MB:1'];
check(Math.abs(b1 - 1013.25) > 0.1 && V['KOHLSMAN SETTING MB:2'] === 1013.25, 'baro 1 changed, baro 2 not (sync off)', `${b1.toFixed(2)} / ${V['KOHLSMAN SETTING MB:2']}`);
// ---- 6. sync from CA: F/O gets baro, IN/hPa, ring and both values
V['L:DO328_BARO_HPA_1'] = 1; run(0.3);
V[BARO_SYNC.LV] = 1; run(0.5);
check(Math.abs(V['KOHLSMAN SETTING MB:2'] - b1) < 0.01, 'sync from CA: F/O baro = CA baro', `${V['KOHLSMAN SETTING MB:2']}`);
check(V['L:DO328_BARO_HPA_2'] === 1, 'sync from CA: hPa copied');
check(V[MINS.DH(2)] === 2500 && V[MINS.DHV(2)] === 2500 && V[MINS.MDAV(2)] === 15950 && V[MINS.MDA(2)] === 0, 'sync from CA: minimums copied', st(2));
// ---- 7. while synced: F/O knob sets both, rings follow, STD both
turn('DH_R', -3); check(V[MINS.DH(1)] === 2470 && V[MINS.DH(2)] === 2470, 'F/O DH knob sets both sides', `${st(1)} | ${st(2)}`);
ring(2); check(V[MINS.MDA(1)] === 1 && V[MINS.DH(1)] === 15950 && V[MINS.DH(2)] === 15950, 'F/O ring -> MDA on both', `${st(1)} | ${st(2)}`);
run(1); check(V[MINS.MDA(1)] === 1 && V[MINS.MDA(2)] === 1, 'rings stay on MDA (no ping-pong)', `${st(1)} | ${st(2)}`);
turn('BARO_R', 3); check(Math.abs(V['KOHLSMAN SETTING MB:1'] - V['KOHLSMAN SETTING MB:2']) < 0.01 && Math.abs(V['KOHLSMAN SETTING MB:1'] - b1) > 0.5, 'F/O baro knob sets both', `${V['KOHLSMAN SETTING MB:1']} / ${V['KOHLSMAN SETTING MB:2']}`);
const pre = V['KOHLSMAN SETTING MB:1'];
push('BARO_L_P'); check(V['L:DO328_BARO_STD_1'] === 1 && V['L:DO328_BARO_STD_2'] === 1 && V['KOHLSMAN SETTING MB:2'] === 1013.25, 'CA PUSH STD: both STD');
push('BARO_R_P'); check(V['L:DO328_BARO_STD_1'] === 0 && V['L:DO328_BARO_STD_2'] === 0 && Math.abs(V['KOHLSMAN SETTING MB:1'] - pre) < 0.01 && Math.abs(V['KOHLSMAN SETTING MB:2'] - pre) < 0.01, 'F/O PUSH STD again: both back to the previous setting', `${V['KOHLSMAN SETTING MB:1']} / ${V['KOHLSMAN SETTING MB:2']}`);
V['L:DO328_BARO_HPA_1'] = 0; run(0.5); check(V['L:DO328_BARO_HPA_2'] === 0, 'CA IN/hPa ring -> F/O follows');
run(1); check(V['L:DO328_BARO_HPA_1'] === 0 && V['L:DO328_BARO_HPA_2'] === 0, 'IN/hPa rings settle');
// ---- 8. sync off: independent again; sync from F/O copies the other way
V[BARO_SYNC.LV] = 0; run(0.3);
turn('DH_L', 2); check(V[MINS.DH(1)] === 15970 && V[MINS.DH(2)] === 15950, 'sync off: sides independent', `${st(1)} | ${st(2)}`);
V[BARO_SYNC.LV] = 2; run(0.5); check(V[MINS.DH(1)] === 15950 && V[MINS.MDAV(1)] === 15950, 'sync from F/O: CA gets the F/O minimums', st(1));
// ---- 9. stored choice restored on a new flight, old single value carried over
const lg2 = new ApLogic();
for (const k of Object.keys(V)) { if (k.indexOf('L:') === 0) { delete V[k]; } }
STORE[BARO_SYNC.KEY] = '1'; V[MINS.DH(1)] = 350; V[MINS.MDA(1)] = 0;
for (let i = 0; i < 10; i++) { T += 100; lg2.update(T); }
check(V[MINS.DHV(1)] === 350, 'v0.68 single DH value carried into DHV', st(1));
check(V[BARO_SYNC.LV] === 1 && V[MINS.DH(2)] === 350, 'stored sync choice restored and applied', st(2));
console.log(log.join('\n')); console.log(fails ? `${fails} FAIL` : 'ALL PASS'); if (fails) { process.exitCode = 1; }
