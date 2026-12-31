// Offline test of the v0.44 flight compartment door logic (CabinLogic.updateFcd): cockpit knob / cabin key open, slide timing, door
// locking device + release, automatic latching on closing, reversal while sliding, decompression-flap hook + ground reset.
// Run: esbuild --bundle --platform=node test/fcd_bench.ts --outfile=test/fcd_bench.js && node test/fcd_bench.js
import { CabinLogic } from '../ts/src/systems/CabinLogic';
import { BUS } from '../ts/src/shared/ElecTopology';
import { AIR, CAB } from '../ts/src/shared/LVars';
import { OH_DEFAULTS } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => { if (!n.startsWith('K:')) { V[n] = v; } return Promise.resolve(); },
};
for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; }
for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = 28; }
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const C = new CabinLogic();
const run = (s: number): void => { for (let i = 0; i < Math.round(s * 20); i++) { T += 50; C.update(); } };
run(1);
check(V[CAB.FCD_POS] === 0 && V[CAB.FCD_LOCK] === 1 && V[CAB.FCD_FLAP] === 0, 'new flight: door closed and latched, flap shut');
V[CAB.FCD] = 1; run(0.3);
check(V[CAB.FCD_POS] === 0 && V[CAB.FCD_LOCK] === 0 && V[CAB.FCD_KNOB] > 50 && V[CAB.FCD_KEY] === 0, 'cockpit knob: latch withdrawn, knob turned, door not moving yet');
run(0.9);
check(V[CAB.FCD_POS] > 20 && V[CAB.FCD_POS] < 80, 'sliding open (eased)');
run(1.5);
check(V[CAB.FCD_POS] === 100 && V[CAB.FCD_KNOB] === 0, 'open after ~2 s, held by the door locking device; knob back');
const s0 = V[CAB.FCD_SND];
V[CAB.FCD] = 0; run(0.1);
check(V[CAB.FCD_POS] === 100, 'release device: 0.2 s before it moves');
run(1.0);
check(V[CAB.FCD_POS] < 100 && V[CAB.FCD_POS] > 0 && V[CAB.FCD_LOCK] === 0, 'sliding closed');
V[CAB.FCD] = 1; run(0.3);
const pRev = V[CAB.FCD_POS];
run(0.3);
check(V[CAB.FCD_POS] > pRev, 'reversed while closing: opens again without unlatching');
V[CAB.FCD] = 0; run(2.5);
check(V[CAB.FCD_POS] === 0 && V[CAB.FCD_LOCK] === 1 && V[CAB.FCD_SND] > s0, 'closed: the lock engages automatically (FCOM), sound events counted');
V[CAB.FCD] = 2; run(0.3);
check(V[CAB.FCD_KEY] > 50 && V[CAB.FCD_KNOB] === 0, 'from the cabin: key turned in the lock plate');
run(2.2);
check(V[CAB.FCD_POS] === 100 && V[CAB.FCD_KEY] === 0, 'opened with the key');
V[CAB.FCD] = 0; run(2.5);
V[AIR.CAB_RATE] = 3000; run(2);
check(V[CAB.FCD_FLAP] === 0, 'normal cabin climb: flap stays shut');
V[AIR.CAB_RATE] = 9000; run(0.5);
check(V[CAB.FCD_FLAP] === 0, 'rapid decompression < 1 s: not yet');
run(0.7);
check(V[CAB.FCD_FLAP] === 100, 'rapid decompression (> 7000 ft/min for 1 s): decompression flap open');
V[AIR.CAB_RATE] = 0; V[CAB.FCD_FLAP_RST] = 1; run(0.2);
check(V[CAB.FCD_FLAP] === 100 && V[CAB.FCD_FLAP_RST] === 0, 'reset in the air: ignored');
V['SIM ON GROUND'] = 1; V[CAB.FCD_FLAP_RST] = 1; run(0.2);
check(V[CAB.FCD_FLAP] === 0, 'reset on the ground: flap refitted');
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
