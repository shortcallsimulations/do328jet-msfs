// Offline test of ApuLogic: mock SimVar + clock.  Run: esbuild --bundle --platform=node test/apu_bench.ts --outfile=test/apu_bench.js
import { ApuLogic } from '../ts/src/systems/ApuLogic';
import { APU, LT, OH, FAIL } from '../ts/src/shared/LVars';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const bus = (i: number, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${i}`] = v; };
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; } else { V[n] = v; }
    return Promise.resolve();
  },
};
V['FUEL TOTAL QUANTITY'] = 600; V['AMBIENT TEMPERATURE'] = 15;
const apu = new ApuLogic(); const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; apu.update(); } };
for (const i of [1, 2]) { bus(i, 25.5); }                            // aircraft dead: only the hot battery buses are live
V[OH.APU_MASTER] = 1; run(1); V[OH.APU_START] = 1; run(3);
check(V[APU.STATE] === 0 && V[APU.STARTER] === 0 && !V['CIRCUIT SWITCH ON:30'] && V[APU.FUEL_SOV] === 0, 'dead aircraft: MASTER + START do nothing');
V[OH.APU_MASTER] = 0; run(1);
for (const i of [4, 5, 8, 9, 10]) { bus(i, 25.5); }                  // batteries on: main, DC, ESS buses
run(1); check(V[APU.STATE] === 0 && V[LT.APU_MASTER_ON] === 0, 'cold: off, MASTER dark');
V[OH.APU_START] = 1; run(1); check(V[APU.STATE] === 0, 'START without MASTER does nothing'); check(V[OH.APU_START] === 0, 'START pb springs back');
V[OH.APU_MASTER] = 1; run(1); check(V[LT.APU_MASTER_ON] === 1 && V[APU.FUEL_SOV] === 1, 'MASTER: ON lit, fuel SOV open');
V[OH.APU_START] = 1; run(0.5); check(V[APU.STATE] === 1 && V[LT.APU_START_START] === 1 && V['CIRCUIT SWITCH ON:30'] === 1, 'START: starting, START lit, starter circuit on');
let t50 = 0, t945 = 0, tReady = 0, t100 = 0, egtMax = 0;
for (let i = 1; i <= 600; i++) { T += 100; apu.update(); const n = V[APU.N]; egtMax = Math.max(egtMax, V[APU.EGT]);
  if (!t50 && n >= 50) { t50 = i / 10; } if (!t945 && n >= 94.5) { t945 = i / 10; } if (!tReady && V[LT.APU_START_READY]) { tReady = i / 10; } if (!t100 && V[APU.STATE] === 2) { t100 = i / 10; } }
log.push(`     50 % at ${t50} s, 94.5 % at ${t945} s, READY at ${tReady} s, running at ${t100} s, EGT max ${egtMax} C, now ${V[APU.EGT]} C`);
check(t50 > 10 && t50 < 20 && t100 > 22 && t100 < 40, 'start timing ~30 s'); check(V[LT.APU_START_START] === 0 && V[LT.APU_START_READY] === 1, 'START out, READY on');
check(V['CIRCUIT SWITCH ON:30'] === 0, 'starter circuit off'); check(V[APU.AVAIL] === 1 && tReady - t945 >= 3.9, 'AVAIL after the ignition-off delay');
V[OH.APU_STOP] = 1; run(0.5); check(V[APU.STATE] === 3 && V[LT.APU_START_READY] === 0, 'STOP: shutting down, READY out');
let tOff = 0; for (let i = 1; i <= 900; i++) { T += 100; apu.update(); if (!tOff && V[APU.STATE] === 0) { tOff = i / 10; } }
log.push(`     roll-down to 0 in ${tOff} s, EGT ${V[APU.EGT]} C`); check(tOff > 20 && tOff < 60, 'roll-down 20-60 s');
V[OH.APU_START] = 1; run(10); check(V[APU.STATE] === 1, 'restart'); V[OH.APU_MASTER] = 0; run(1); check(V[APU.STATE] === 3 && V[LT.APU_MASTER_ON] === 0, 'MASTER out during start: shutdown');
run(60); V[OH.APU_MASTER] = 1; V[FAIL.APU] = 1; V[OH.APU_START] = 1; run(40);
check(V[APU.STATE] === 3 || V[APU.STATE] === 0, 'failure injected: no light-off -> aborted'); check(V[APU.FAULT] === 1, 'fault = no light-off');
V[FAIL.APU] = 0; run(60); bus(9, 19); V[OH.APU_START] = 1; run(5); const nWeak = V[APU.N]; bus(9, 25.5); log.push(`     weak DC BUS 2 (19 V): ${nWeak} % after 5 s`);
check(nWeak > 0 && nWeak < 10, 'weak bus cranks slowly');
console.log(log.join('\n')); console.log(fails ? `${fails} FAILED` : 'ALL PASSED'); process.exit(fails ? 1 : 0);
