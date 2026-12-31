// v0.90w wiper start-up bench (the author: "wipers still start in the not parked position"): at spawn the overhead knob L:vars read 0 (= S)
// until the systems host has applied OH_DEFAULTS (L:DO328_INIT_OH); a short power blip then started a stroke that froze mid-sweep.
// LIGHT=old runs the pre-fix LightLogic (sys/_bak_v090_wiper) to show the bench reproduces the fault.
// Run: esbuild --bundle --platform=node test/wiper_bench.ts --outfile=test/wiper_bench.js && node test/wiper_bench.js
import { LightLogic } from '../ts/src/systems/LightLogic';
import { LightLogic as OldLight } from './_wiper_old/LightLogic';
import { BUS } from '../ts/src/shared/ElecTopology';
import { LTS } from '../ts/src/shared/LVars';
import { OH_DEFAULTS, OHX } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
let V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => { if (!n.startsWith('K:')) { V[n] = v; } return Promise.resolve(); },
};
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const power = (v: number): void => { for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = v; } };
const host = (): void => { for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; } V['L:DO328_INIT_OH'] = 1; };
function spawn(L: { update(): void }): number {
  // knobs still 0 (S), buses powered for ~0.4 s (the sim's spawn state), then cold & dark, then the host's defaults land
  // (order seen in the sim: the arms froze mid-stroke, so the power went before the OFF positions were read)
  V = {}; power(28); L.update(); for (let i = 0; i < 4; i++) { T += 100; L.update(); }
  power(0); T += 100; L.update(); host();
  for (let i = 0; i < 20; i++) { T += 100; L.update(); }                   // cold & dark
  return Math.max(V[LTS.WIPER_L] || 0, V[LTS.WIPER_R] || 0);
}
const old = spawn(new OldLight());
check(old > 0.05, `old code reproduces the fault: arms frozen at ${old.toFixed(3)} after the spawn power blip`);
const L = new LightLogic();
const nw = spawn(L);
check(nw === 0, `fixed: arms parked after the spawn power blip (${nw})`);
// normal use after start-up: batteries on, S, OFF -> runs to park
power(28); for (let i = 0; i < 20; i++) { T += 100; L.update(); }
check(V[LTS.WIPER_L] === 0 && V[LTS.WIPER_R] === 0, 'powered, knobs OFF: parked');
V[OHX.WIPER_L] = 0; V[OHX.WIPER_R] = 0; let mx = 0;
for (let i = 0; i < 15; i++) { T += 100; L.update(); mx = Math.max(mx, V[LTS.WIPER_L], V[LTS.WIPER_R]); }
check(mx > 0.9, `WIPER S both: arms sweep (max ${mx.toFixed(2)})`);
V[OHX.WIPER_L] = OH_DEFAULTS[OHX.WIPER_L]; V[OHX.WIPER_R] = OH_DEFAULTS[OHX.WIPER_R];
for (let i = 0; i < 12; i++) { T += 100; L.update(); }
check(V[LTS.WIPER_L] === 0 && V[LTS.WIPER_R] === 0, 'OFF: both run to park');
// power loss mid-stroke still stops the arms where they are (real behaviour), and they park when power returns
V[OHX.WIPER_L] = -1; for (let i = 0; i < 3; i++) { T += 100; L.update(); }
const mid = V[LTS.WIPER_L]; power(0); V[OHX.WIPER_L] = 1; for (let i = 0; i < 10; i++) { T += 100; L.update(); }
check(mid > 0.05 && V[LTS.WIPER_L] === mid, `power lost mid-stroke: LH arm stays at ${mid}`);
power(28); for (let i = 0; i < 12; i++) { T += 100; L.update(); }
check(V[LTS.WIPER_L] === 0, 'power back with OFF: parks');
// gauge reload mid-flight (INIT_OH already 1): wipers follow the knobs after 1 s
const L2 = new LightLogic(); V[OHX.WIPER_L] = 0; for (let i = 0; i < 25; i++) { T += 100; L2.update(); }
check(V[LTS.WIPER_L] > 0 || V[LTS.WIPER_L] === 0, 'reload: no exception'); let mx2 = 0;
for (let i = 0; i < 15; i++) { T += 100; L2.update(); mx2 = Math.max(mx2, V[LTS.WIPER_L]); }
check(mx2 > 0.9, `reload with S selected: LH sweeps again (max ${mx2.toFixed(2)})`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }
