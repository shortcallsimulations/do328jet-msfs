// Offline test of v0.48 SensorPowerLogic: AHRS (AH-800) initialization 2 min ground / 15 s air, 200 ms hold-up, PRI / AUX supplies and
// their CAS conditions, MADC power-up; a flight loaded with power on starts aligned.
// v1.99R: loaded-ready-to-go completion (runway / air starts) incl. a replay of the live MSFS 2024 runway-start sequence.
// Run: esbuild --bundle --platform=node test/sens_bench.ts --outfile=test/sens_bench.js && node test/sens_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string): number => V[n] || 0, SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => { V[n] = v; return Promise.resolve(); } };
import { BUS } from '../ts/src/shared/ElecTopology';
import { FAIL } from '../ts/src/shared/LVars';
import { SENS, SensorPowerLogic } from '../ts/src/systems/SensorPowerLogic';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const bus = (b: keyof typeof BUS, on: boolean): void => { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = on ? 28 : 0; };
const all = (on: boolean): void => { bus('NON_ESS_1', on); bus('ESS_BUS', on); bus('DC_BUS_2', on); bus('DC_BUS_1', on); };
const valid = (n: number): boolean => V[SENS.AHRS_VALID + n] === 1;

{ // cold & dark -> power-up on the ground
  all(false); V['SIM ON GROUND'] = 1;
  const s = new SensorPowerLogic(); let t = 1000;
  s.update(t); check(!valid(1) && !valid(2) && V[SENS.ADC_VALID + 1] === 0, 'cold & dark: nothing valid');
  all(true); t += 1000; s.update(t);
  check(!valid(1) && V[SENS.AHRS_INIT + 1] === 120, 'power on (ground): AHRS initializing, 120 s');
  t += 6000; s.update(t); check(V[SENS.ADC_VALID + 1] === 1 && V[SENS.ADC_VALID + 2] === 1 && !valid(1), 'ADCs valid after 5 s, AHRS still initializing');
  t += 113000; s.update(t); check(!valid(1), '119 s: not yet');
  t += 2000; s.update(t); check(valid(1) && valid(2) && V[SENS.AHRS_INIT + 1] === 0, '2 min: both AHRS valid');
  // 150 ms interruption bridged, 2 s interruption -> reinitialization (in the air: 15 s)
  V['SIM ON GROUND'] = 0;
  bus('NON_ESS_1', false); bus('ESS_BUS', false); t += 100; s.update(t); check(!valid(1), 'AHRS 1 unpowered: invalid');
  bus('NON_ESS_1', true); bus('ESS_BUS', true); t += 50; s.update(t); check(valid(1), '150 ms interruption: bridged, still valid');
  bus('NON_ESS_1', false); bus('ESS_BUS', false); t += 100; s.update(t); t += 2000; s.update(t);
  bus('NON_ESS_1', true); bus('ESS_BUS', true); t += 100; s.update(t);
  check(!valid(1) && V[SENS.AHRS_INIT + 1] === 15, 'longer interruption in the air: reinitialize, 15 s');
  t += 15500; s.update(t); check(valid(1), 'valid again after 15 s');
  // supplies: PRI lost -> ON AUX; AUX lost -> NO AUX (pwr code 1 with the AUX flag off)
  bus('NON_ESS_1', false); t += 100; s.update(t);
  check(V[SENS.AHRS_PWR + 1] === 2 && valid(1), 'NON ESS 1 lost: AHRS 1 on AUX (ESS), still valid');
  bus('NON_ESS_1', true); bus('ESS_BUS', false); t += 100; s.update(t);
  check(V[SENS.AHRS_PWR + 1] === 1 && V['L:DO328_AHRS_AUX_1'] === 0 && valid(1), 'ESS lost: AHRS 1 on PRI, no AUX');
  bus('ESS_BUS', true);
  V[FAIL.AHRS_2] = 1; t += 100; s.update(t); check(!valid(2) && valid(1), 'failure injection: AHRS 2 invalid');
  V[FAIL.AHRS_2] = 0; V[FAIL.ADC_1] = 1; t += 100; s.update(t); check(valid(2) && V[SENS.ADC_VALID + 1] === 0, 'repaired AHRS 2; ADC 1 failed');
  V[FAIL.ADC_1] = 0;
}
{ // flight loaded with the aircraft powered (runway / in the air): aligned at once
  all(true); V['SIM ON GROUND'] = 0;
  const s = new SensorPowerLogic(); s.update(5000);
  check(valid(1) && valid(2) && V[SENS.ADC_VALID + 2] === 1, 'host starting with power on: sensors valid immediately');
}
const eng = (run: boolean, n2 = 60): void => { for (const n of [1, 2]) { V[`GENERAL ENG COMBUSTION:${n}`] = run ? 1 : 0; V[`TURB ENG N2:${n}`] = run ? n2 : 0; } };
const reset = (): void => { all(false); eng(false); V['SIM ON GROUND'] = 1; V['AIRSPEED INDICATED'] = 0; };
{ // runway start - the buses come up a few updates after the host starts, engines running -> aligned within the 2 s hold
  reset(); eng(true);
  const s = new SensorPowerLogic(); let t = 10000; s.update(t);
  for (let i = 0; i < 3; i++) { t += 100; s.update(t); }
  all(true); t += 100; s.update(t);
  for (let i = 0; i < 18; i++) { t += 100; s.update(t); }
  check(valid(1) && valid(2) && V[SENS.ADC_VALID + 1] === 1 && V[SENS.AHRS_INIT + 1] === 0, 'runway start, buses up 0.4 s late: AHRS + ADC valid by 2.2 s');
  // power cycle after the loading period on that flight: normal reinitialization (2 min on the ground)
  t = 10000 + 70000; s.update(t); all(false); t += 100; s.update(t); t += 3000; s.update(t); all(true); t += 100; s.update(t);
  t += 3000; s.update(t);
  check(!valid(1) && V[SENS.AHRS_INIT + 1] === 117, 'same flight, power cycled at 70 s: 2 min alignment as normal');
}
{ // v1.99R: REPLAY of the author's runway start 2026-11-24 (debugger: host t0, buses off 4.3-8.6 s, engines stopped 13.9-20.1 s, on the
  // runway at 20.1 s) - v1.99Q aligned at 128.6 s
  reset(); all(true); eng(true, 57.7); V['SIM ON GROUND'] = 0;
  const s = new SensorPowerLogic(); const t0 = 1795570890552; let firstValid = -1, lostAfter = false;
  for (let k = 0; k <= 1800; k++) {               // 180 s at 10 Hz
    const ts = k / 10, t = t0 + k * 100;
    if (ts >= 4.3 && ts < 8.6) { all(false); } else { all(true); }
    V['SIM ON GROUND'] = ts < 8.6 ? 0 : 1;
    if (ts >= 13.9 && ts < 20.1) { eng(false); V['TURB ENG N2:1'] = 7 + ts; V['TURB ENG N2:2'] = 4; } else { eng(true, ts < 13.9 ? 57.7 : 60.6); }
    s.update(t);
    const ok = valid(1) && valid(2) && V[SENS.ADC_VALID + 1] === 1 && V[SENS.ADC_VALID + 2] === 1;
    if (ok && firstValid < 0 && ts >= 8.6) { firstValid = ts; }
    if (firstValid >= 0 && ts >= 20.1 && !ok) { lostAfter = true; }
  }
  check(firstValid >= 0 && firstValid <= 10.7, `live runway sequence: valid again ${firstValid} s after host start (power back at 8.6 s; v1.99Q: 128.6 s)`);
  check(!lostAfter, 'live runway sequence: stays valid on the runway');
  check(s.log.some(e => e[1] === 'loaded ready'), 'log: loaded ready noted (' + s.log.map(e => e.join(' ')).join('; ') + ')');
}
{ // v1.99R: the same, but the power only returns with the runway placement (after the engines-stopped gap) -> valid 2 s later
  reset(); all(true); eng(true, 57.7);
  const s = new SensorPowerLogic(); const t0 = 50000; let firstValid = -1;
  for (let k = 0; k <= 600; k++) {
    const ts = k / 10, t = t0 + k * 100;
    all(!(ts >= 4.3 && ts < 20.1));
    if (ts >= 13.9 && ts < 20.1) { eng(false); } else { eng(true); }
    s.update(t);
    if (valid(1) && firstValid < 0 && ts >= 20.1) { firstValid = ts; }
  }
  check(firstValid >= 20.1 && firstValid <= 22.3, `power back with the placement at 20.1 s: valid at ${firstValid} s`);
}
{ // v1.99R: the sim still reports loading (game state 1) for 90 s, power up at 30 s, placed with the engines running at 85 s
  reset();
  const s = new SensorPowerLogic(); const t0 = 70000; let firstValid = -1;
  for (let k = 0; k <= 1200; k++) {
    const ts = k / 10, t = t0 + k * 100;
    all(ts >= 30); eng(ts >= 85);
    s.update(t, ts < 90 ? 1 : 3);
    if (valid(1) && firstValid < 0) { firstValid = ts; }
  }
  check(firstValid >= 87 && firstValid <= 87.2, `long load (game state loading to 90 s): valid at ${firstValid} s (run 85 s + 2 s hold)`);
}
{ // air start with the buses late -> aligned within the hold
  reset(); V['SIM ON GROUND'] = 0; V['AIRSPEED INDICATED'] = 220; eng(true, 75);
  const s = new SensorPowerLogic(); let t = 10000; s.update(t); t += 500; s.update(t); all(true);
  for (let i = 0; i < 16; i++) { t += 100; s.update(t); }
  check(valid(1) && valid(2), 'air start, buses late: valid by 2.1 s');
}
{ // cold & dark (engines off) - battery on 2 s after load: still the 2-min alignment
  reset();
  const s = new SensorPowerLogic(); let t = 10000; s.update(t); t += 2000; all(true); s.update(t);
  check(!valid(1) && V[SENS.AHRS_INIT + 1] === 120 && V[SENS.ADC_VALID + 1] === 0, 'cold & dark, battery on 2 s after load: AHRS 120 s, ADC 5 s');
  t += 6000; s.update(t); check(V[SENS.ADC_VALID + 1] === 1 && !valid(1), 'cold & dark: ADC valid at 5 s, AHRS still aligning');
}
{ // v1.99R: cold & dark load WITH a running-engines transient during loading (as the runway trace's first 14 s), buses dead afterwards,
  // battery on by the pilot at 40 s -> 2 min
  reset(); all(true); eng(true, 57);
  const s = new SensorPowerLogic(); const t0 = 90000; let validAt = -1;
  for (let k = 0; k <= 1800; k++) {
    const ts = k / 10, t = t0 + k * 100;
    all(ts < 4.3 || (ts >= 8.6 && ts < 14) || ts >= 40); eng(ts < 13.9, 57);
    s.update(t);
    if (ts >= 40 && valid(1) && validAt < 0) { validAt = ts; }
  }
  check(validAt >= 159.9 && validAt <= 160.2, `cold & dark after a loading transient, battery on at 40 s: valid at ${validAt} s (= 2 min)`);
}
{ // v1.99R: quick pilot - battery on at 30 s, engines running at 100 s (APU + start): the alignment is NOT cut short
  reset();
  const s = new SensorPowerLogic(); const t0 = 110000; let validAt = -1;
  for (let k = 0; k <= 1600; k++) {
    const ts = k / 10, t = t0 + k * 100;
    all(ts >= 30); eng(ts >= 100);
    s.update(t);
    if (valid(1) && validAt < 0) { validAt = ts; }
  }
  check(validAt >= 149.9 && validAt <= 150.2, `quick start (battery 30 s, engines 100 s): valid at ${validAt} s (= 2 min, not cut short)`);
}
{ // engines running but the buses only after the loading period -> normal alignment
  reset(); eng(true);
  const s = new SensorPowerLogic(); let t = 10000; s.update(t); t += 61000; s.update(t); all(true); t += 100; s.update(t);
  t += 3000; s.update(t);
  check(!valid(1) && V[SENS.AHRS_INIT + 1] === 117, 'power after the 60 s loading period: normal 2-min alignment');
  reset();
}
{ // v1.99R: three real flight restarts on the runway (debugger traces 2026-11-24, test/sens_restarts_20261124.json): game state 1 -> 2 -> 3,
  // buses and engines come up during 'briefing'; the AHRS must be valid within 3 s of the engines running and stay valid
  // eslint-disable-next-line @typescript-eslint/no-var-requires
  const R = require('./sens_restarts_20261124.json');
  for (const h of R.hosts) {
    for (const k of Object.keys(V)) delete V[k];
    const s = new SensorPowerLogic(); const T0 = 1000000; let runAt = -1, validAt = -1, lost = false;
    for (const r of h.rows) {
      const [t, b1, b2, b6, b9, b10, c1, c2, n2a, n2b, gnd, ias, gs] = r;
      V[`ELECTRICAL BUS VOLTAGE:1`] = b1; V[`ELECTRICAL BUS VOLTAGE:2`] = b2; V[`ELECTRICAL BUS VOLTAGE:6`] = b6; V[`ELECTRICAL BUS VOLTAGE:9`] = b9; V[`ELECTRICAL BUS VOLTAGE:10`] = b10;
      V['GENERAL ENG COMBUSTION:1'] = c1; V['GENERAL ENG COMBUSTION:2'] = c2; V['TURB ENG N2:1'] = n2a; V['TURB ENG N2:2'] = n2b; V['SIM ON GROUND'] = gnd; V['AIRSPEED INDICATED'] = ias;
      s.update(T0 + t * 1000, gs);
      if (runAt < 0 && (c1 > 0.5 && n2a > 50)) { runAt = t; }
      const ok = valid(1) && valid(2) && V[SENS.ADC_VALID + 1] === 1 && V[SENS.ADC_VALID + 2] === 1;
      if (runAt >= 0 && ok && validAt < 0) { validAt = t; }
      if (validAt >= 0 && !ok) { lost = true; }
    }
    check(runAt >= 0 && validAt >= 0 && validAt - runAt <= 3 && !lost, `real restart ${h.host}: engines running at ${runAt} s, AHRS + ADC valid at ${validAt} s, stays valid`);
  }
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
