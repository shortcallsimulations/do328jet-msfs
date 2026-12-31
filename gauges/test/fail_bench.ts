// Offline test of the v0.47 failures: catalogue (shared/Failures.ts), the arming scheduler, and the host side (systems/FailLogic.ts)
// with stubbed SimVar / DataStorage.  Run: esbuild --bundle --platform=node test/fail_bench.ts --outfile=test/fail_bench.js && node test/fail_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {}; const DS: Record<string, string> = {}; const K: { k: string; v: number }[] = [];
const key = (n: string): string => n.replace(/^L:/, 'L:');
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string): number => V[key(n)] || 0,
  SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => { if (n.startsWith('K:')) { K.push({ k: n.slice(2), v }); } else { V[key(n)] = v; } return Promise.resolve(); },
};
(globalThis as any).GetStoredData = (k: string): string => DS[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string): void => { DS[k] = v; };

import { CAS_TABLE } from '../ts/src/shared/CasTable';
import { FAILURES, FAIL_GROUPS, FAIL_KEYS, FailCmd, Scheduler, failDef, isActive, valueFor } from '../ts/src/shared/Failures';
import { DOORFAIL, FAIL, LEVER } from '../ts/src/shared/LVars';
import { CAS_WIRED } from '../ts/src/systems/CasLogic';
import { FailLogic } from '../ts/src/systems/FailLogic';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };

// ---------------------------------------------------------------- catalogue
check(new Set(FAILURES.map(d => d.id)).size === FAILURES.length, `${FAILURES.length} failures, ids unique`);
const lvs = new Set<string>([...Object.values(FAIL), DOORFAIL.SENS]);
check(FAILURES.every(d => lvs.has(d.lv)), 'every failure drives a known L:var');
const keys = new Set(CAS_TABLE.map(c => c.k));
const badCas = FAILURES.flatMap(d => (d.cas || []).filter(k => !keys.has(k)));
check(badCas.length === 0, 'every expected CAS key exists' + (badCas.length ? ': ' + badCas.join(', ') : ''));
const wired = new Set(CAS_WIRED);
const unwired = [...new Set(FAILURES.flatMap(d => d.cas || []))].filter(k => !wired.has(k));
check(unwired.length === 0, 'every expected CAS message has a condition in CasLogic' + (unwired.length ? ': ' + unwired.join(', ') : ''));
check(FAIL_GROUPS.every(g => FAILURES.some(d => d.group === g)), 'every group has failures');
const egt = failDef('APU_EGT')!, ovs = failDef('APU_OVSPD')!, door = failDef('DOORSENS_BAGGAGE')!;
check(valueFor(egt, 0, true) === 1 && valueFor(ovs, 0, true) === 2 && isActive(ovs, 2) && !isActive(egt, 2) && valueFor(egt, 2, false) === 2,
  'value failures: APU causes share one L:var; repairing one does not clear another');
check(valueFor(door, 0b1, true) === 0b101 && isActive(door, 0b101) && valueFor(door, 0b101, false) === 0b1, 'door sensor bits');

// ---------------------------------------------------------------- scheduler
{
  const s = new Scheduler(() => 0.5);
  s.arm('GEN_LH', { k: 'time', min: 2 }, 1000);
  s.arm('HYD_A', { k: 'alt', ft: 10000, up: true }, 1000);
  s.arm('PACK_LH', { k: 'alt', ft: 8000, up: false }, 1000);
  s.arm('ADC_1', { k: 'ias', kt: 100, up: true }, 1000, { air: true });
  s.arm('FLAPS', { k: 'time', min: 1 }, 1000, { air: true });
  const st = (t: number, alt: number, ias: number, air: boolean): string[] => s.step({ t, alt, ias, air }).map(a => a.id);
  check(st(1000, 0, 0, false).length === 0, 'nothing due at t0');
  check(st(1060, 0, 90, false).length === 0, 'time + air-only waits on the ground (FLAPS at 1 min)');
  check(st(1070, 0, 110, false).length === 0, 'speed crossing on the ground with in-flight-only is skipped');
  const a = st(1125, 500, 150, true);
  check(a.indexOf('GEN_LH') >= 0 && a.indexOf('FLAPS') >= 0, `2 min timer fires; held in-flight timer fires after lift-off (${a})`);
  check(st(1130, 9990, 200, true).length === 0 && st(1131, 10010, 200, true)[0] === 'HYD_A', 'climbing through 10,000 ft');
  check(st(1140, 9000, 200, true).length === 0 && st(1150, 7990, 200, true)[0] === 'PACK_LH', 'descending through 8,000 ft');
  check(s.armed.length === 1 && s.armed[0].id === 'ADC_1', 'the skipped speed trigger stays armed');
  const r = new Scheduler((() => { let x = 0.1; return () => (x = (x * 9301 + 49297) % 233280 / 233280); })());
  const got = r.random({ count: 5, fromMin: 10, toMin: 20, groups: ['APU', 'Engines'], air: false }, 0);
  const lvUsed = got.map(a => failDef(a.id)!.lv);
  check(got.length === 5 && got.every(a => a.hidden && a.trig.k === 'time' && a.trig.min >= 10 && a.trig.min <= 20), 'random: 5 hidden timers inside 10-20 min');
  check(got.every(a => ['APU', 'Engines'].indexOf(failDef(a.id)!.group) >= 0 && !failDef(a.id)!.noRandom), 'random: only the chosen groups, never noRandom ones');
  check(new Set(lvUsed).size === lvUsed.length, 'random: one failure per L:var (no two APU causes)');
  check(got.filter(a => failDef(a.id)!.air).every(a => a.air), 'random: air-only failures stay in-flight-only');
}

// ---------------------------------------------------------------- host (FailLogic) with stubbed sim
{
  const trig: { k: string; v: number }[] = [];
  V['E:ABSOLUTE TIME'] = 5000; V['SIM ON GROUND'] = 0; V['INDICATED ALTITUDE'] = 12000; V['AIRSPEED INDICATED'] = 220;
  V['FLAPS HANDLE INDEX'] = 1; V['GEAR HANDLE POSITION'] = 0;
  V['GENERAL ENG MIXTURE LEVER POSITION:1'] = 100; V['GENERAL ENG MIXTURE LEVER POSITION:2'] = 100;
  DS[FAIL_KEYS.CMD + '1'] = '42|[{"s":42,"c":{"op":"arm","id":"GEN_RH","trig":{"k":"time","min":1}}}]';   // left over from an earlier session
  const h = new FailLogic((k, v) => { trig.push({ k, v }); });
  let now = 100000;
  const tick = (n = 1, dtS = 1): void => { for (let i = 0; i < n; i++) { now += dtS * 1000; V['E:ABSOLUTE TIME'] += dtS; h.update(now); } };
  tick(2);
  check(JSON.parse(DS[FAIL_KEYS.PLAN]).armed.length === 0, 'commands from an earlier session are not replayed');
  const q: { s: number; c: FailCmd }[] = [];
  const send = (c: FailCmd): void => { q.push({ s: (q.length ? q[q.length - 1].s : 100) + 1, c }); DS[FAIL_KEYS.CMD + '1'] = `${q[q.length - 1].s}|${JSON.stringify(q)}`; };
  send({ op: 'arm', id: 'GEN_LH', trig: { k: 'time', min: 1 } }); send({ op: 'arm', id: 'INV_2', trig: { k: 'time', min: 3 } });   // two quick taps
  tick(1);
  const plan = JSON.parse(DS[FAIL_KEYS.PLAN]);
  check(plan.armed.length === 2, 'two commands written back to back are both applied');
  tick(61);
  check(V[FAIL.GEN_LH] === 1 && !V[FAIL.INV_2], 'GEN LH fails after 1 min of sim time, INV 2 still armed');
  check(JSON.parse(DS[FAIL_KEYS.PLAN]).log[0].id === 'GEN_LH', 'fired failure logged in the plan');
  send({ op: 'disarmAll' }); tick(1);
  check(JSON.parse(DS[FAIL_KEYS.PLAN]).armed.length === 0, 'disarm all');
  // engine failure: the sim's own engine failure toggled until ENG FAILED matches
  V[FAIL.ENG_LH] = 1; trig.length = 0; tick(1);
  check(trig.some(t => t.k === 'TOGGLE_ENGINE1_FAILURE'), 'ENG LH -> K:TOGGLE_ENGINE1_FAILURE');
  V['ENG FAILED:1'] = 1; trig.length = 0; tick(3);
  check(!trig.some(t => t.k === 'TOGGLE_ENGINE1_FAILURE'), 'no more toggles once the sim engine is failed');
  V[FAIL.ENG_LH] = 0; tick(2); check(trig.some(t => t.k === 'TOGGLE_ENGINE1_FAILURE'), 'repair toggles it back');
  // flameout: cleared when the lever reaches CUT OFF (airstart)
  V[FAIL.FLAMEOUT_RH] = 1; tick(1); check(V[FAIL.FLAMEOUT_RH] === 1, 'flameout holds with the lever above CUT OFF');
  V['GENERAL ENG MIXTURE LEVER POSITION:2'] = 0; tick(1); check(V[FAIL.FLAMEOUT_RH] === 0, 'flameout cleared at CUT OFF (airstart can relight)');
  // flap jam: lever follows the pilot, the sim handle is put back, repair runs the flaps to the lever
  V[FAIL.FLAPS] = 1; trig.length = 0; h.update(now += 200);
  h.onFlapKey('FLAPS_INCR', 0); V['FLAPS HANDLE INDEX'] = 2; h.update(now += 200);
  check(V[LEVER.FLAP] === 2 && trig.some(t => t.k === 'FLAPS_SET' && t.v === Math.round(16383 / 3)), 'jammed: lever shows 2, handle put back to index 1');
  V['FLAPS HANDLE INDEX'] = 1; h.onFlapKey('FLAPS_INCR', 0); h.update(now += 200);
  check(V[LEVER.FLAP] === 3, 'lever keeps following the commands (3)');
  V[FAIL.FLAPS] = 0; trig.length = 0; h.update(now += 200);
  check(trig.some(t => t.k === 'FLAPS_SET' && t.v === 16383), 'repaired: the flaps run to the lever (index 3)');
  // gear will not extend: handle put back up, emergency extension works, repair follows the lever
  // v0.53: GEAR_EXT / GEAR_RET moved to GearLogic (tested in gear_bench.ts)
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
