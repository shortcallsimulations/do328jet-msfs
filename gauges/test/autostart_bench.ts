// v1.89 AutoStartGuard: the simulator's ENGINE AUTO START / AUTO SHUTDOWN keys are swallowed (counted) unless L:DO328_AUTOSTART_ALLOW = 1.
//   node fms_build.mjs autostart_bench.ts autostart_bench.js && node autostart_bench.js
import { AutoStartGuard, ASG, ASG_KEYS } from '../ts/src/systems/AutoStartGuard';
const V: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string) => (n in V ? V[n] : 0), SetSimVarValue: (n: string, _u: string, v: number) => { V[n] = v; return Promise.resolve(); } };
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const fwd: string[] = [];
const g = new AutoStartGuard((k, v) => fwd.push(k + ':' + v));
check(ASG_KEYS.length === 2 && ASG_KEYS.indexOf('ENGINE_AUTO_START') >= 0 && ASG_KEYS.indexOf('ENGINE_AUTO_SHUTDOWN') >= 0, 'both auto keys hooked');
check(!g.onKey('ENGINE_AUTO_START', 0) && fwd.length === 0 && V[ASG.N] === 1 && V[ASG.KEY] === 1, 'ENGINE_AUTO_START (headset / Ctrl+E): swallowed, counted (1), key 1');
check(!g.onKey('ENGINE_AUTO_SHUTDOWN', 0) && fwd.length === 0 && V[ASG.N] === 2 && V[ASG.KEY] === 2, 'ENGINE_AUTO_SHUTDOWN: swallowed, counted (2), key 2');
V[ASG.ALLOW] = 1;
check(g.onKey('ENGINE_AUTO_START', 0) && fwd.join() === 'ENGINE_AUTO_START:0' && V[ASG.N] === 2, 'L:DO328_AUTOSTART_ALLOW = 1: passed on to the sim, not counted');
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
