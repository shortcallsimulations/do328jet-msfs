// Offline test of PedTrimLogic (v0.41 trim pass): aileron main / standby, rudder + RUD OFF, standby elevator, latches, lamps, power, AP.
// Run: esbuild --bundle --platform=node test/pedtrim_bench.ts --outfile=test/pedtrim_bench.js && node test/pedtrim_bench.js
import { PedTrimLogic, PT_LV, PT_RATE } from '../ts/src/systems/PedTrimLogic';
import { CB } from '../ts/src/shared/Cb';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const K: Array<[string, number]> = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n.startsWith('K:')) {
      K.push([n.slice(2), v]);
      if (n === 'K:AILERON_TRIM_SET_EX1') { V['AILERON TRIM PCT'] = v / 16384; }
      if (n === 'K:RUDDER_TRIM_SET_EX1') { V['RUDDER TRIM PCT'] = v / 16384; }
      if (n === 'K:ELEVATOR_TRIM_SET') { V['ELEVATOR TRIM PCT'] = v / 16383; }
      if (n === 'K:AUTOPILOT_OFF') { V['AUTOPILOT MASTER'] = 0; }
      if (n === 'K:RUDDER_TRIM_DISABLED_SET') { V['RUDDER TRIM DISABLED'] = v; }
    } else { V[n] = v; }
    return Promise.resolve();
  },
};
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const pt = new PedTrimLogic();
const tick = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; V['E:SIMULATION TIME'] = T / 1000; CB.refresh(); pt.update(T); } };
const hold = (c: string, d: number, s: number): void => { V[PT_LV.HOLD(c)] = d; tick(s); V[PT_LV.HOLD(c)] = 0; tick(0.2); };
const near = (a: number, b: number, e = 0.012): boolean => Math.abs(a - b) < e;
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
V['AILERON TRIM PCT'] = 0; V['RUDDER TRIM PCT'] = 0; V['ELEVATOR TRIM PCT'] = 0;
tick(1);
check(V['RUDDER TRIM DISABLED'] === 0, 'power-up: sim rudder trim enabled');
// ---- aileron main
hold('AIL', -1, 2);
check(near(V['AILERON TRIM PCT'], -2 * PT_RATE.AIL), `AIL LH 2 s: ${V['AILERON TRIM PCT'].toFixed(3)} (want ${(-2 * PT_RATE.AIL).toFixed(3)})`);
hold('AIL', 1, 2);
check(near(V['AILERON TRIM PCT'], 0), `AIL RH 2 s back to ~0: ${V['AILERON TRIM PCT'].toFixed(3)}`);
// wheel pulse: 0.25 s at the main rate
V[PT_LV.PD('AIL')] = 1; V[PT_LV.PE('AIL')] = V['E:SIMULATION TIME'] + 0.25; tick(1);
check(near(V['AILERON TRIM PCT'], 0.25 * PT_RATE.AIL, 0.012), `AIL wheel pulse RH: ${V['AILERON TRIM PCT'].toFixed(3)}`);
// ---- standby aileron: latches STBY AIL, main locked out, white lamp
const a0 = V['AILERON TRIM PCT'];
hold('SAIL', -1, 2);
check(near(a0 - V['AILERON TRIM PCT'], 2 * PT_RATE.SAIL), `STBY AIL LH 2 s: -${(a0 - V['AILERON TRIM PCT']).toFixed(3)} (standby rate)`);
check(V[PT_LV.STBY_AIL] === 1 && V[PT_LV.LT_STBY_AIL] === 1, 'STBY AIL latched + white STBY AIL lamp');
const a1 = V['AILERON TRIM PCT']; hold('AIL', 1, 1);
check(V['AILERON TRIM PCT'] === a1, 'main aileron trim locked out while STBY AIL latched');
V[PT_LV.STBY_AIL] = 0; tick(0.2);                                   // RESET STBY AIL (make_cfg, guard open)
check(V[PT_LV.LT_STBY_AIL] === 0, 'reset: lamp out');
hold('AIL', 1, 1);
check(near(V['AILERON TRIM PCT'] - a1, PT_RATE.AIL), 'reset: main aileron trim works again');
// ---- standby aileron unpowered: no latch, no motion
V['L:DO328_OH_CB_B6'] = 1; const a2 = V['AILERON TRIM PCT']; hold('SAIL', 1, 1);
check(V['AILERON TRIM PCT'] === a2 && V[PT_LV.STBY_AIL] === 0, 'CB B6 STBY AIL TRIM pulled: nothing, no latch'); V['L:DO328_OH_CB_B6'] = 0;
// ---- main aileron CB
V['L:DO328_OH_CB_B9'] = 1; hold('AIL', 1, 1);
check(V['AILERON TRIM PCT'] === a2, 'CB B9 AIL TRIM pulled: no main trim'); V['L:DO328_OH_CB_B9'] = 0;
// ---- rudder
hold('RUD', 1, 3);
check(near(V['RUDDER TRIM PCT'], 3 * PT_RATE.RUD), `RUD R 3 s: ${V['RUDDER TRIM PCT'].toFixed(3)}`);
V[PT_LV.RUD_OFF] = 1; tick(0.2);
check(V['RUDDER TRIM DISABLED'] === 1 && V[PT_LV.LT_RUD_OFF] === 1, 'RUD pushed in: sim rudder trim disabled + white OFF');
const r1 = V['RUDDER TRIM PCT']; hold('RUD', -1, 1);
check(V['RUDDER TRIM PCT'] === r1, 'RUD OFF: selector does nothing');
V[PT_LV.RUD_OFF] = 0; tick(0.2);
check(V['RUDDER TRIM DISABLED'] === 0 && V[PT_LV.LT_RUD_OFF] === 0, 'RUD out: enabled, lamp out');
V['ELECTRICAL BUS VOLTAGE:10'] = 0; hold('RUD', -1, 1);
check(V['RUDDER TRIM PCT'] === r1, 'ESS BUS off: no rudder trim'); V['ELECTRICAL BUS VOLTAGE:10'] = 28;
// ---- standby elevator: rate, latch, AP disengage
V['AUTOPILOT MASTER'] = 1; const e0 = V['ELEVATOR TRIM PCT'];
hold('SELEV', -1, 2);
check(near(e0 - V['ELEVATOR TRIM PCT'], 2 * PT_RATE.SELEV, 0.01), `STBY ELEV DN 2 s: -${(e0 - V['ELEVATOR TRIM PCT']).toFixed(3)}`);
check(V['AUTOPILOT MASTER'] === 0 && K.filter(k => k[0] === 'AUTOPILOT_OFF').length === 1, 'STBY ELEV TRIM disengages the AP (once)');
check(V[PT_LV.STBY_ELEV] === 1 && V[PT_LV.LT_STBY_ELEV] === 1, 'STBY ELEV latched + white STBY ELEV lamp');
V['ELECTRICAL BUS VOLTAGE:8'] = 0; tick(0.2);
check(V[PT_LV.LT_STBY_ELEV] === 0 && V[PT_LV.STBY_ELEV] === 1, 'DC BUS 1 off: lamp dark, latch kept'); V['ELECTRICAL BUS VOLTAGE:8'] = 28;
// ---- fail-safe: lost release
hold('AIL', -1, 25);
check(V[PT_LV.HOLD('AIL')] === 0, 'held 25 s: released at 20 s');
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
