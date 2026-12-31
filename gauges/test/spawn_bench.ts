// v0.90 parked-spawn bench (the author 2026-10-20: 'start flights with the gust lock and parking brake engaged if able').
// SpawnLogic + the real BrakeLogic (the park request goes in as the sim's PARKING_BRAKE_SET key and comes out as the lever + the sim key).
// Run: esbuild --bundle --platform=node test/spawn_bench.ts --outfile=test/spawn_bench.js && node test/spawn_bench.js
import { SpawnLogic, SPAWN } from '../ts/src/systems/SpawnLogic';
import { BrakeLogic } from '../ts/src/systems/BrakeLogic';
import { BRK, ENG } from '../ts/src/shared/LVars';
import { BUS } from '../ts/src/shared/ElecTopology';
let T = 1_000_000; (Date as any).now = () => T;
let V: Record<string, number> = {};
const keys: string[] = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => { if (!n.startsWith('K:')) { V[n] = v; } return Promise.resolve(); },
};
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
interface Spawn { gnd: boolean; rwy: boolean; gs: number; n2: number; n2Late?: number; rwyLate?: number; tla?: number; pB?: number;
  loadMs?: number; loadGs?: number; ias?: number; simReleaseAt?: number; gustClearAt?: number }
function run(s: Spawn, secs = 25): { sp: SpawnLogic; br: BrakeLogic; parkKeys: number[] } {
  V = {}; keys.length = 0; T += 100000;
  for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = 28; }
  const parkKeys: number[] = [];
  // the sim's park brake follows the key (as the sim does), one tick later
  let pending: number | null = null;
  const br = new BrakeLogic({ pA: s.pB ?? 3000, pB: s.pB ?? 3000, cov: 0 }, { retracting: false },
    (k, v) => { keys.push(k); if (k === 'PARKING_BRAKE_SET') { parkKeys.push(v); pending = v; } });
  const sp = new SpawnLogic(on => br.onParkKey('PARKING_BRAKE_SET', on ? 1 : 0));
  const t0 = T;
  for (let i = 0; i < secs * 10; i++) {
    const t = T - t0;
    const loading = s.loadMs !== undefined && t < s.loadMs;
    V['SIM ON GROUND'] = s.gnd && !loading ? 1 : 0; V['GROUND VELOCITY'] = loading ? (s.loadGs ?? 0) : s.gs;
    V['AIRSPEED INDICATED'] = loading ? 0 : (s.ias ?? (s.gnd ? 0 : 250));
    if (s.simReleaseAt !== undefined && t === s.simReleaseAt) { V['BRAKE PARKING POSITION'] = 0; }
    if (s.gustClearAt !== undefined && t === s.gustClearAt) { V[ENG.GUST_LOCK] = 0; }
    V['ON ANY RUNWAY'] = s.rwy || (s.rwyLate !== undefined && t >= s.rwyLate) ? 1 : 0;
    const n2 = s.n2Late !== undefined && t >= s.n2Late ? 58 : s.n2;
    V['TURB ENG N2:1'] = n2; V['TURB ENG N2:2'] = n2; V['GENERAL ENG COMBUSTION:1'] = n2 > 50 ? 1 : 0; V['GENERAL ENG COMBUSTION:2'] = n2 > 50 ? 1 : 0;
    V['L:DO328_TLA_1'] = s.tla ?? 0; V['L:DO328_TLA_2'] = s.tla ?? 0;
    if (pending !== null) { V['BRAKE PARKING POSITION'] = pending; pending = null; }
    sp.update(T); br.update(T);
    T += 100;
  }
  return { sp, br, parkKeys };
}
const lever = (): number => V[BRK.PBRK]; const gust = (): number => V[ENG.GUST_LOCK] || 0; const simPark = (): number => V['BRAKE PARKING POSITION'] || 0;

// 1. cold & dark at a gate (our apron.flt: engines 0, levers CUT OFF)
let r = run({ gnd: true, rwy: false, gs: 0, n2: 0 });
check(lever() === 2 && simPark() === 1 && gust() === 1, `cold & dark gate: PARK (lever ${lever()}, sim ${simPark()}) + gust lock ${gust()} [${r.sp.result}]`);
// the pilot can still release both (no re-apply after the decision)
V[ENG.GUST_LOCK] = 0; r.br.onParkKey('PARKING_BRAKE_SET', 0);
for (let i = 0; i < 30; i++) { r.sp.update(T); r.br.update(T); T += 100; }
check(gust() === 0 && lever() === 0, 'pilot releases both: they stay released');

// 2. runway spawn, engines running, N2 reads 0 for the first 1.5 s (sim test 2026-10-07), ON ANY RUNWAY true
r = run({ gnd: true, rwy: true, gs: 0, n2: 0, n2Late: 1500 });
check(lever() === 0 && simPark() === 0 && gust() === 0 && r.parkKeys.filter(v => v === 1).length === 0, `runway spawn: nothing set [${r.sp.result}]`);

// 3. worst case: runway spawn whose ON ANY RUNWAY and N2 both read 0 past the settle time (5 s) -> set, then undone by the watch
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, n2Late: 5000, rwyLate: 5000 });
check(lever() === 0 && simPark() === 0 && gust() === 0, `late runway evidence: both undone (lever ${lever()}, sim ${simPark()}, gust ${gust()}) [${r.sp.result}]`);

// 4. air spawn
r = run({ gnd: false, rwy: false, gs: 250, n2: 80 });
check(lever() === 0 && gust() === 0 && r.parkKeys.filter(v => v === 1).length === 0, `air spawn: nothing set [${r.sp.result}]`);

// 5. parked with the engines running (hot gate): PARK only
r = run({ gnd: true, rwy: false, gs: 0, n2: 58 });
check(lever() === 2 && simPark() === 1 && gust() === 0, `hot gate: PARK only [${r.sp.result}]`);

// 6. engines found running only after the settle time (hot gate, late N2): the gust lock is taken off again, PARK stays
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, n2Late: 6000 });
check(lever() === 2 && gust() === 0, `hot gate, late N2: gust lock undone, PARK kept [${r.sp.result}]`);

// 7. levers not at IDLE / CUT OFF: the T-bar cannot engage -> PARK only
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, tla: 20 });
check(lever() === 2 && gust() === 0, `levers forward: no gust lock [${r.sp.result}]`);

// 8. rolling (e.g. a saved flight while taxiing)
r = run({ gnd: true, rwy: false, gs: 12, n2: 58 });
check(lever() === 0 && gust() === 0, `taxiing: nothing set [${r.sp.result}]`);

// 9. 'if able': E/P accumulator without charge and no system B pressure -> lever in PARK, the sim brake not set (BrakeLogic)
V = {}; (globalThis as any).GetStoredData = (k: string) => (k === 'DO328_EP_ACCU' ? '0' : '');
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, pB: 0 });
check(lever() === 2 && simPark() === 0 && gust() === 1, `accumulator empty: lever PARK, no sim park brake (${simPark()}), gust ${gust()}`);
delete (globalThis as any).GetStoredData;

// 11. v1.22: MSFS 2024 loading phase - the host ticks while the aircraft is still being placed (not on the ground, no airspeed,
//     6 s), then it is parked: the decision waits for the settled state instead of giving up as 'air'
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, loadMs: 6000 }, 30);
check(lever() === 2 && simPark() === 1 && gust() === 1, `2024 load phase 6 s, then parked: PARK + gust [${r.sp.result}]`);
// 12. same, the aircraft creeping at 2 kt while it settles (neither still nor moving): waits
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, loadMs: 4000, loadGs: 2 }, 30);
check(lever() === 2 && gust() === 1, `settling creep, then parked: PARK + gust [${r.sp.result}]`);
// 13. the spawn releases the sim park brake / clears the gust lock 2 s after the decision: put back once
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, simReleaseAt: 5000, gustClearAt: 5000 }, 30);
check(lever() === 2 && simPark() === 1 && gust() === 1 && r.sp.result.includes('again'), `spawn undoes it at 5 s: put back [${r.sp.result}]`);
// 14. a pilot releasing both after the re-assert window keeps them released
r = run({ gnd: true, rwy: false, gs: 0, n2: 0 }, 16);
V[ENG.GUST_LOCK] = 0; r.br.onParkKey('PARKING_BRAKE_SET', 0);
for (let i = 0; i < 100; i++) { r.sp.update(T); r.br.update(T); T += 100; }
check(gust() === 0 && lever() === 0, `pilot releases both at 16 s: stay released [${r.sp.result}]`);
// 15. a long load (25 s) still decides
r = run({ gnd: true, rwy: false, gs: 0, n2: 0, loadMs: 25000 }, 40);
check(lever() === 2 && gust() === 1, `25 s load phase: PARK + gust [${r.sp.result}]`);

// 16. v1.99R (the author 2026-11-24, runway restart held in the briefing stage > 20 s): game state 2 for 30 s with the aircraft on a temporary
//     spot (on the ground, still, not on a runway, engines winding down) -> then in game on the runway, engines running: nothing set
{
  V = {}; keys.length = 0; T += 100000;
  for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = 28; }
  const pk: number[] = [];
  const br = new BrakeLogic({ pA: 3000, pB: 3000, cov: 0 }, { retracting: false }, (k, v) => { keys.push(k); if (k === 'PARKING_BRAKE_SET') { pk.push(v); V['BRAKE PARKING POSITION'] = v; } });
  const sp = new SpawnLogic(on => br.onParkKey('PARKING_BRAKE_SET', on ? 1 : 0));
  const t0 = T;
  for (let i = 0; i < 600; i++) {
    const t = T - t0, inGame = t >= 30000;
    V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = 0; V['AIRSPEED INDICATED'] = 0; V['ON ANY RUNWAY'] = inGame ? 1 : 0;
    const n2 = inGame ? 58 : 11; V['TURB ENG N2:1'] = n2; V['TURB ENG N2:2'] = n2; V['GENERAL ENG COMBUSTION:1'] = inGame ? 1 : 0; V['GENERAL ENG COMBUSTION:2'] = inGame ? 1 : 0;
    sp.update(T, inGame ? 3 : 2); br.update(T); T += 100;
  }
  check(lever() === 0 && (V['BRAKE PARKING POSITION'] || 0) === 0 && gust() === 0 && pk.filter(v => v === 1).length === 0 && sp.result === 'runway',
    `briefing 30 s on a temporary spot, then runway in game: nothing set [${sp.result}]`);
}
// 17. v1.99R: cold & dark gate after a 30 s briefing stage: still PARK + gust once in game
{
  V = {}; keys.length = 0; T += 100000;
  for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = 28; }
  const br = new BrakeLogic({ pA: 3000, pB: 3000, cov: 0 }, { retracting: false }, (k, v) => { if (k === 'PARKING_BRAKE_SET') { V['BRAKE PARKING POSITION'] = v; } });
  const sp = new SpawnLogic(on => br.onParkKey('PARKING_BRAKE_SET', on ? 1 : 0));
  const t0 = T;
  for (let i = 0; i < 450; i++) {
    const t = T - t0; V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = 0; V['ON ANY RUNWAY'] = 0; V['TURB ENG N2:1'] = 0; V['TURB ENG N2:2'] = 0;
    sp.update(T, t >= 30000 ? 3 : 2); br.update(T); T += 100;
  }
  check(lever() === 2 && gust() === 1, `briefing 30 s, then cold & dark gate in game: PARK + gust [${sp.result}]`);
}
// 10. nothing happens before the settle time
r = run({ gnd: true, rwy: false, gs: 0, n2: 0 }, SPAWN.SETTLE_MS / 1000 - 0.5);
check(lever() === 0 && gust() === 0, `before ${SPAWN.SETTLE_MS} ms: untouched`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }
