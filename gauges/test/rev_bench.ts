// Offline test of the v0.41 reversion logic: CAS status messages and the AP mode cancel on an SG reversion of the coupled side.
// Run: esbuild --bundle --platform=node test/rev_bench.ts --outfile=test/rev_bench.js && node test/rev_bench.js
import { ApLogic, AP_LV } from '../ts/src/systems/ApLogic';
import { REV, revSrc } from '../ts/src/shared/LVars';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const K: string[] = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n.startsWith('K:')) {
      const k = n.slice(2); K.push(k);
      if (k === 'AP_HDG_HOLD_ON') { V['AUTOPILOT HEADING LOCK'] = 1; }
      if (k === 'AP_HDG_HOLD_OFF') { V['AUTOPILOT HEADING LOCK'] = 0; }
      if (k === 'AP_MASTER' || k === 'AUTOPILOT_ON') { V['AUTOPILOT MASTER'] = 1; }
    } else { V[n] = v; }
    return Promise.resolve();
  },
};
(globalThis as any).Coherent = { call: () => Promise.resolve(), on: () => ({ clear() { /* */ } }) };
(globalThis as any).RegisterViewListener = () => ({ on() { /* */ }, call: () => Promise.resolve(), unregister() { /* */ } });
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
check(revSrc(-1, 2) === 1 && revSrc(1, 1) === 2 && revSrc(0, 2) === 2, 'revSrc: left = 1, right = 2, NORM = own side');
const ap = new ApLogic();
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
V['SIM ON GROUND'] = 0; V['AUTOPILOT MASTER'] = 1; V['INDICATED ALTITUDE:1'] = 8000;
const tick = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; ap.update(T); } };
tick(1);
ap.onH('DO328_FGP_HDG', T); tick(1);
check(V[AP_LV.LAT] === 2 && V['AUTOPILOT HEADING LOCK'] !== 1, 'HDG engaged (v0.70: our law on the bank hold, not the sim HDG hold)');
V[REV.SG] = -1; tick(1);                                  // SG 1: PFD 1 still driven by SG 1 -> nothing
check(V[AP_LV.LAT] === 2, 'SG 1 selected (coupled PFD 1 keeps SG 1): HDG stays');
V[REV.SG] = 1; tick(1);                                   // SG 2 now drives PFD 1 -> modes cancel
check(V[AP_LV.LAT] !== 2, 'SG 2 selected (drives the coupled PFD): HDG cancelled');
check(V['AUTOPILOT MASTER'] === 1, 'AP stays engaged (STBY-like cancel)');
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
