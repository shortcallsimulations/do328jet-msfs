// v1.99TL wingtip light sets (LightLogic TIP_POTS): only the chosen set gets the exterior level (pot 1, 100 when unread).
// Run: esbuild --bundle --platform=node test/tipl_bench.ts --outfile=test/tipl_bench.js && node test/tipl_bench.js
import { LightLogic } from '../ts/src/systems/LightLogic';
import { BUS, CIRC } from '../ts/src/shared/ElecTopology';
import { CAB, LTS } from '../ts/src/shared/LVars';
import { OH_DEFAULTS, OHX } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; }
    else if (n === 'K:TOGGLE_CABIN_LIGHTS') { V['LIGHT CABIN'] = V['LIGHT CABIN'] ? 0 : 1; }
    else if (n.startsWith('K:LIGHT_POTENTIOMETER_')) { V['POT' + n.split('_')[2]] = v; }
    else if (!n.startsWith('K:')) { V[n] = v; }
    return Promise.resolve();
  },
};
for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; }
const STORE: Record<string, string> = {};
(globalThis as any).GetStoredData = (k: string): string => STORE[k] || '';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const near = (a: number, b: number): boolean => Math.abs(a - b) < 0.005;
const L = new LightLogic();
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; L.update(); } };
import { TIP_POTS } from '../ts/src/systems/LightLogic';
const pots = (): number[] => TIP_POTS.map(p => V['POT' + p] ?? -1);
run(2); check(JSON.stringify(pots()) === JSON.stringify([100, 0, 0]), `default: fixed set on (pots 25 / 26 / 27 = ${pots()})`);
V[LTS.TIP_SET] = 1; run(2); check(JSON.stringify(pots()) === JSON.stringify([0, 100, 0]), `TIP_SET 1: node set, LocalPosition 0 (${pots()})`);
V[LTS.TIP_SET] = 2; run(2); check(JSON.stringify(pots()) === JSON.stringify([0, 0, 100]), `TIP_SET 2: node set, datum position (${pots()})`);
V['LIGHT POTENTIOMETER:1'] = 60; run(2); check(pots()[2] === 60, `follows potentiometer 1 (${pots()})`);
V[LTS.TIP_SET] = 7; run(2); check(pots()[0] === 60 && pots()[2] === 0, `out of range -> fixed (${pots()})`);
console.log(fails ? `${fails} FAIL` : 'ALL PASS'); if (fails) process.exit(1);
