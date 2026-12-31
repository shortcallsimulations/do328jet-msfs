// v0.29 bench: stall warning and prevention (SpsLogic) against a toy pitch model.
//   node fms_build.mjs sps_bench.ts sps_bench.js && node sps_bench.js
import { SpsLogic, spsThresholds, fwcPusherAllowed } from '../ts/src/systems/SpsLogic';
import { SPS, FAIL, OH } from '../ts/src/shared/LVars';
import { CB } from '../ts/src/shared/Cb';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
let simSign = 1;                     // the toy sim's ELEVATOR_SET sign (+1 = as documented)
let writes = 0;
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELEVATOR_SET') { V['ELEVATOR POSITION'] = simSign * v / 16383; writes++; } else if (n === 'K:AUTOPILOT_OFF') { V['AUTOPILOT MASTER'] = 0; } else { V[n] = v; }
    return Promise.resolve();
  },
};
const s = new SpsLogic(); let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
// toy pitch: AoA follows trim AoA + 25 deg per unit of elevator up (0.4 s lag), the AoA ramp drives the approach; load factor ~ AoA / trim
let trimAoa = 6, ramp = 0;
const pilot = (pos: number): void => { V['ELEVATOR POSITION'] = pos; s.pilotElevator(Math.round(pos * 16383), T); };
const run = (secs: number, each?: () => void): void => {
  for (let k = 0; k < secs * 40; k++) {
    T += 25;
    trimAoa += ramp * 0.025;
    const tgt = trimAoa + 25 * (V['ELEVATOR POSITION'] ?? 0) - 25 * (V['_pilotHold'] ?? 0);
    V['INCIDENCE ALPHA'] += (tgt - V['INCIDENCE ALPHA']) * 0.025 / 0.4;
    V['G FORCE'] = V['_gHold'] !== undefined ? V['_gHold'] : Math.max(-1, 1 + (V['INCIDENCE ALPHA'] - trimAoa) * 0.12);   // v1.23: _gHold pins it
    s.fast(T); if (k % 4 === 0) { CB.refresh(); s.update(T); }
    if (each) { each(); }
  }
};
const on = (k: string): boolean => (V[k] ?? 0) > 0.5;
const fault = (): number => V[SPS.FAULT] ?? 0;
// powered, on the ground, clean
V['ELECTRICAL BUS VOLTAGE:10'] = 28; V['ELECTRICAL BUS VOLTAGE:7'] = 28; V['SIM ON GROUND'] = 1; V['INCIDENCE ALPHA'] = 0;
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 0; V['AIRSPEED INDICATED'] = 0; V['G FORCE'] = 1;
run(12);
check('ground: no shaker, pusher not armed, no faults', !on(SPS.SHAKER_L) && !on(SPS.SHAKER_R) && !on(SPS.ARMED) && fault() === 0, `fault ${fault()}`);
const th0 = spsThresholds(0, false), th32 = spsThresholds(32, false), thI = spsThresholds(0, true);
console.log(`     thresholds clean ${th0.shk} / ${th0.psh}, flaps 32 ${th32.shk} / ${th32.psh}, clean + ice ${thI.shk} / ${thI.psh}`);
// lift-off: pusher inhibited 10 s
V['SIM ON GROUND'] = 0; V['AIRSPEED INDICATED'] = 150; trimAoa = 6; V['INCIDENCE ALPHA'] = 6; run(5);
check('5 s after lift-off: pusher not armed', !on(SPS.ARMED));
run(6);
check('11 s after lift-off, 150 KIAS: FWC monitor inhibits the pusher (q > 1.05 q_stall)', !on(SPS.ARMED));
V['AIRSPEED INDICATED'] = 105; run(0.3); check('105 KIAS, 1 g, clean: pusher armed', on(SPS.ARMED));
console.log(`     FWC limit at 1 g: clean ${[118, 126, 128, 130, 132].map(v => v + ':' + (fwcPusherAllowed(v, 1, 0) ? 'y' : 'n')).join(' ')}, flaps 32 ${[100, 103, 105, 107].map(v => v + ':' + (fwcPusherAllowed(v, 1, 32) ? 'y' : 'n')).join(' ')}`);
check('v1.23 FWC limit ~129 KIAS clean / ~104 flaps 32 at 1 g (Wmax 34,524 lb, CLmax x 0.88); 2 g doubles q_stall', fwcPusherAllowed(128, 1, 0) && !fwcPusherAllowed(130, 1, 0) && fwcPusherAllowed(103, 1, 32) && !fwcPusherAllowed(105, 1, 32) && fwcPusherAllowed(180, 2, 0) && !fwcPusherAllowed(80, 0, 0));
check('v1.23 the 2026-10-25 heavy clean stall (31,041 lb): pusher allowed at 118.5 KIAS / 1.02 g (was held off until 104 KIAS)', fwcPusherAllowed(118.5, 1.02, 0) && fwcPusherAllowed(122.6, 1.0, 0));
V['AIRSPEED INDICATED'] = 150; run(4);
const vsw = V[SPS.VSW_1], exp = 150 * Math.sqrt((6 - th0.a0) / (th0.shk - th0.a0));
check('low speed band: shaker speed from the AoA', Math.abs(vsw - exp) < 1.5 && V[SPS.VSW_2] > 0, `${vsw} kt (expected ${exp.toFixed(1)})`);
// slow approach to the stall with the AP on: shaker, AP off, pusher, elevator 10 deg down, reset, hand back
V['AIRSPEED INDICATED'] = 105; V['AUTOPILOT MASTER'] = 1; pilot(0.3); V['_pilotHold'] = 0.3; trimAoa = 6; ramp = 0.6;
let shkAt = NaN, pushAt = NaN, minPos = 1;
run(15, () => {
  if (isNaN(shkAt) && on(SPS.SHAKER_L)) { shkAt = V['INCIDENCE ALPHA']; }
  if (isNaN(pushAt) && on(SPS.PUSHER)) { pushAt = V['INCIDENCE ALPHA']; ramp = 0; trimAoa = 8; }   // the pilot eases off
  minPos = Math.min(minPos, V['ELEVATOR POSITION']);
});
check('shaker at the clean threshold (both sides)', Math.abs(shkAt - th0.shk) < 0.15 && on(SPS.SHAKER_R) === on(SPS.SHAKER_L), `AoA ${shkAt.toFixed(2)}`);
check('autopilot disconnected by the shaker', V['AUTOPILOT MASTER'] === 0);
check('pusher fired near the pusher threshold (AoA-rate lead)', pushAt > th0.psh - 0.6 && pushAt <= th0.psh + 0.1, `AoA ${pushAt.toFixed(2)}`);
check('pusher drove the elevator to 10 deg down (-0.4)', Math.abs(minPos + 0.4) < 0.01, `min ${minPos.toFixed(3)}`);
check('pusher reset after the AoA dropped', !on(SPS.PUSHER), `AoA ${V['INCIDENCE ALPHA'].toFixed(2)}`);
check('elevator handed back to the pilot\'s stick (+0.3)', Math.abs(V['ELEVATOR POSITION'] - 0.3) < 0.01, `${V['ELEVATOR POSITION'].toFixed(3)}`);
// pilot pulls through it (>= 60 % aft): no pusher writes while he holds it
V['AIRSPEED INDICATED'] = 90; V['_pilotHold'] = 0; trimAoa = 13; V['INCIDENCE ALPHA'] = 12.5; pilot(0);   // slow: the FWC monitor would cut the push as Nz falls at 105 kt
let fired = false; run(0.15, () => { fired = fired || on(SPS.PUSHER); });
check('pusher fires again', fired);
pilot(0.8); const w0 = writes; run(0.5);
check('pilot pulling 80 %: overridden, no elevator writes, still pushing', writes === w0 && Math.abs(V['ELEVATOR POSITION'] - 0.8) < 0.01 && on(SPS.PUSHER), `${writes - w0} writes`);
let low = 1; pilot(0.2); run(0.3, () => { low = Math.min(low, V['ELEVATOR POSITION']); });
check('pilot eases to 20 %: pusher pushes again', low < -0.3, `min ${low.toFixed(2)}`);
trimAoa = 5; run(3); pilot(0); run(2);
console.log(`     after the override: AoA ${V['INCIDENCE ALPHA'].toFixed(2)}, elevator ${V['ELEVATOR POSITION'].toFixed(3)}, pusher ${V[SPS.PUSHER]}`);
// v1.23: a running push is not cut by the FWC monitor when the IAS rises (the 2026-10-25 departure: the push stopped at 104 -> 108 KIAS)
// (toy: a deep-stall-like trim AoA of 25 deg, so the AoA stays above the shaker threshold while the pusher holds 10 deg down)
V['_pilotHold'] = 0; pilot(0); trimAoa = 13; V['INCIDENCE ALPHA'] = 12.5; V['AIRSPEED INDICATED'] = 118; let fired2 = false; run(0.1, () => { fired2 = fired2 || on(SPS.PUSHER); });
trimAoa = 25; V['_gHold'] = 1.0; V['AIRSPEED INDICATED'] = 175; let held = true; run(0.6, () => { held = held && on(SPS.PUSHER); });
check('v1.23 push started at 118 KIAS keeps pushing at 175 KIAS while the AoA is above the shaker', fired2 && held, `fired ${fired2} held ${held} AoA ${V['INCIDENCE ALPHA'].toFixed(1)}`);
delete V['_gHold']; trimAoa = 5; run(3); pilot(0); run(1);
check('v1.23 ... and resets once the AoA is below the shaker threshold', !on(SPS.PUSHER), `AoA ${V['INCIDENCE ALPHA'].toFixed(2)}`);
V['AIRSPEED INDICATED'] = 90;
// flaps 32 and icing thresholds
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 32; trimAoa = 9; V['INCIDENCE ALPHA'] = 9; run(1);
let shk32 = NaN, push32 = false; ramp = 0.5; run(3, () => { if (isNaN(shk32) && on(SPS.SHAKER_L)) { shk32 = V['INCIDENCE ALPHA']; } push32 = push32 || on(SPS.PUSHER); }); ramp = 0;
check('flaps 32: shaker at its lower threshold, no pusher below 11', Math.abs(shk32 - th32.shk) < 0.1 && !push32, `AoA ${shk32.toFixed(2)}`);
V['TRAILING EDGE FLAPS LEFT ANGLE'] = 0; trimAoa = 9; V['INCIDENCE ALPHA'] = 9; run(0.5);
check('clean at 9 deg: no shaker', !on(SPS.SHAKER_L));
V[OH.HORN_LH] = 1; run(0.3); check('one horn heat on: no icing threshold', !on(SPS.SHAKER_L));
V[OH.HORN_RH] = 1; run(0.3); check('both horn heats on: icing threshold (shaker at 9 deg)', on(SPS.SHAKER_L), `${V[SPS.AOA_SHK]}`);
V[OH.HORN_LH] = 0; V[OH.HORN_RH] = 0; trimAoa = 5; V['INCIDENCE ALPHA'] = 5; run(1);
// PUSHER OFF in flight: locked out until the ground
V[SPS.PUSHER_BTN] = 1; run(0.3); check('PUSHER OFF: disarmed, OFF lit', !on(SPS.ARMED) && on(SPS.PUSHER_OFF_LT));
V[SPS.PUSHER_BTN] = 0; run(0.3); check('pressed back in flight: still locked out', !on(SPS.ARMED) && on(SPS.PUSHER_OFF_LT));
trimAoa = 13; V['INCIDENCE ALPHA'] = 13; run(1); check('locked out: no push at 13 deg (shaker only)', !on(SPS.PUSHER) && on(SPS.SHAKER_L));
trimAoa = 2; V['INCIDENCE ALPHA'] = 2; V['SIM ON GROUND'] = 1; V['AIRSPEED INDICATED'] = 0; run(1);
check('on the ground with the button in: lockout cleared', !on(SPS.PUSHER_OFF_LT));
check('ground: shaker de-energised, band off', !on(SPS.SHAKER_L) && V[SPS.VSW_1] === 0);
// ground test: probe heat required; LH / RH shaker, both = pusher, release resets
V[SPS.TEST_L] = 1; run(0.3); check('test without probe heat: nothing', !on(SPS.SHAKER_L));
V[OH.PROBES_1] = 1; V[OH.PROBES_2] = 1; run(0.3); check('LH test: LH shaker only', on(SPS.SHAKER_L) && !on(SPS.SHAKER_R));
V[SPS.TEST_R] = 1; run(0.5); check('both: shakers + pusher, elevator down', on(SPS.SHAKER_R) && on(SPS.PUSHER) && V['ELEVATOR POSITION'] < -0.35);
V[SPS.TEST_L] = 0; run(0.6); check('one released: pusher resets, elevator back', !on(SPS.PUSHER) && !on(SPS.SHAKER_L) && on(SPS.SHAKER_R) && Math.abs(V['ELEVATOR POSITION']) < 0.01);
V[SPS.TEST_R] = 0; run(0.3);
// power / AOA failures -> CAS bits
V['L:DO328_OH_CB_A19'] = 1; run(0.3);
check('CB A19 pulled: L SHAKER FAIL + L AOA FAIL + PUSHER FAIL', fault() === (1 | 4 | 8), `fault ${fault()}`);
V['L:DO328_OH_CB_A19'] = 0; V['ELECTRICAL BUS VOLTAGE:7'] = 0; run(0.3);
check('NON ESS 2 off: R SHAKER FAIL + R AOA FAIL + PUSHER FAIL', fault() === (2 | 4 | 16), `fault ${fault()}`);
V['ELECTRICAL BUS VOLTAGE:7'] = 28; V[FAIL.AOA_R] = 1; V['SIM ON GROUND'] = 0; V['AIRSPEED INDICATED'] = 105; run(11);
check('R AOA failed in flight: RH band gone, LH band stays, no pusher', V[SPS.VSW_2] === 0 && V[SPS.VSW_1] > 0 && !on(SPS.ARMED));
trimAoa = 11; V['INCIDENCE ALPHA'] = 11; run(0.5); check('R AOA failed: LH shaker only', on(SPS.SHAKER_L) && !on(SPS.SHAKER_R));
V[FAIL.AOA_R] = 0; trimAoa = 5; V['INCIDENCE ALPHA'] = 5; run(11);
// ELEVATOR_SET sign self-check (fresh instance - the check runs once per session): a sim that takes the value the other way round
const s2 = new SpsLogic(); simSign = -1; V['SIM ON GROUND'] = 1; trimAoa = 5; V['INCIDENCE ALPHA'] = 5;
for (let k = 0; k < 40; k++) { T += 25; s2.fast(T); s2.update(T); }
V['SIM ON GROUND'] = 0; for (let k = 0; k < 480; k++) { T += 25; s2.fast(T); if (k % 4 === 0) { s2.update(T); } }
V['INCIDENCE ALPHA'] = 13; let lo2 = 1;
for (let k = 0; k < 24; k++) { T += 25; s2.fast(T); if (k % 4 === 0) { s2.update(T); } lo2 = Math.min(lo2, V['ELEVATOR POSITION']); }
check('reversed ELEVATOR_SET detected: elevator ends up down', V[SPS.PUSHER] === 1 && V['ELEVATOR POSITION'] < -0.3, `${V['ELEVATOR POSITION'].toFixed(2)} (first went to ${(-lo2).toFixed(2)} up at most)`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
