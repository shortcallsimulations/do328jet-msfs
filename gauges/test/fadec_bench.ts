// v0.26b bench: FADEC flight-idle floor (FadecLogic) and ground spoilers (GndSpoilerLogic) against a first-order engine model.
//   node fms_build.mjs fadec_bench.ts fadec_bench.js && node fadec_bench.js
import { SV } from './sim_shim';
import { FadecLogic, GUST_MAX, ratingN1, STALL } from '../ts/src/systems/FadecLogic';
import { GndSpoilerLogic } from '../ts/src/systems/GndSpoilerLogic';

// the SDK's SimVars module (pulled in by ThrottleLeverManager) replaces SimVar.Get / SetSimVarValue with its own (native 'simvar')
// versions - put the shim's back
(globalThis as any).SimVar.GetSimVarValue = (n: string): number => SV[n] ?? 0;
(globalThis as any).SimVar.SetSimVarValue = (n: string, _u: string, v: number): Promise<void> => { SV[n] = v; return Promise.resolve(); };
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const lever = [0, 0];
(globalThis as any).window = { document: { addEventListener: (): void => { /* */ } } };   // GameStateProvider (key manager never ready in node)
(globalThis as any).GameState = {};                          // v0.29: the key manager's game-state wait (was an unhandled rejection after ALL PASS)
const f = new FadecLogic();
(f as any).ready = true;                                    // the key manager never comes up in node: drive the virtual levers directly
(f as any).tlm = { getThrottleLeverPos: (n: number) => lever[n - 1] };
const g = new GndSpoilerLogic();
SV['ELECTRICAL BUS VOLTAGE:10'] = 28;
SV['GENERAL ENG COMBUSTION:1'] = 1; SV['GENERAL ENG COMBUSTION:2'] = 1;
let n2 = [56, 56];
let n1 = [30, 30];                                          // v0.85c: N1 settles at 35 + 65.5 x throttle^1.28 (fitted on the KCVG-KCLE 2026-10-19 recording: 75 % -> 80.5, 87 % -> 89.8, 95 % -> 96.5), lag 3 s
let t = 1_000_000;
// engine: N2 settles at idleN2 + 64 x throttle (flight test 2026-10-08c: 56 % idle, 65 % at ~14 % throttle), lag 2.5 s
const step = (secs: number, idleN2 = 56): void => {
  for (let k = 0; k < secs * 10; k++) {
    t += 100;
    for (const i of [0, 1]) {
      const u = (SV[`GENERAL ENG THROTTLE LEVER POSITION:${i + 1}`] ?? 0) / 100;
      const ss = idleN2 + (100 - idleN2) * Math.pow(u, 0.8);
      n2[i] += (ss - n2[i]) * 0.1 / 2.5;
      SV[`TURB ENG N2:${i + 1}`] = n2[i];
      n1[i] += (35 + 65.5 * Math.pow(Math.max(0, u), 1.28) - n1[i]) * 0.1 / 3;
      SV[`TURB ENG N1:${i + 1}`] = n1[i];
    }
    // spoiler handle follows K:SPOILERS_SET at once
    if (SV['K:SPOILERS_SET'] !== undefined) { SV['SPOILERS HANDLE POSITION'] = SV['K:SPOILERS_SET'] / 16383 * 100; }
    f.update(t); g.update(t);
  }
};
const thr = (i: number): number => SV[`GENERAL ENG THROTTLE LEVER POSITION:${i}`];

// ---------------------------------------------------------------- FADEC
SV['SIM ON GROUND'] = 1; lever[0] = lever[1] = 0; step(5);
check('ground idle: command = lever (0)', (thr(1) ?? 0) === 0 && Math.abs(n2[0] - 56) < 0.5, `thr ${thr(1)} n2 ${n2[0].toFixed(1)}`);
lever[0] = lever[1] = 0.5; step(2);
check('ground: command = lever (50 %)', Math.abs(thr(1) - 50) < 0.01, `${thr(1)}`);
check('TLA L:var = lever %', Math.abs(SV['L:DO328_TLA_1'] - 50) < 0.1, `${SV['L:DO328_TLA_1']}`);
SV['SIM ON GROUND'] = 0; lever[0] = lever[1] = 0; step(40);
check('flight idle holds 65 % N2', Math.abs(n2[0] - 65) < 0.5 && Math.abs(n2[1] - 65) < 0.5, `n2 ${n2[0].toFixed(2)} / ${n2[1].toFixed(2)}, floor ${thr(1).toFixed(1)} %`);
let mx = 0; const fl = thr(1);
step(20, 53); mx = n2[0];
check('flight idle re-trims when the sim idle falls (altitude)', Math.abs(mx - 65) < 0.6 && thr(1) > fl, `n2 ${mx.toFixed(2)}, floor ${fl.toFixed(1)} -> ${thr(1).toFixed(1)} %`);
const floorNow = SV['L:DO328_FADEC_FLOOR_1'];
// ---- v0.85c rating schedule: each detent holds its rated N1 (PI trim over the lever law)
const det = (tla: number): number => (tla - 8) / 62;
const settle = (secs: number, idleN2 = 53): { max: number; min: number } => { let mx2 = -1, mn = 999; for (let s = 0; s < secs; s++) { step(1, idleN2); mx2 = Math.max(mx2, n1[0]); mn = Math.min(mn, n1[0]); } return { max: mx2, min: mn }; };
SV['PRESSURE ALTITUDE'] = 10000; SV['AMBIENT TEMPERATURE'] = -4.8;
const mcl10 = ratingN1('MCL', 10000, -4.8);
lever[0] = lever[1] = det(52); const r1 = settle(60);
check('v0.85c: MAX CLIMB detent at 10,000 ft holds the rated N1 (was 80 %)', Math.abs(n1[0] - mcl10) < 0.5 && Math.abs(n1[1] - mcl10) < 0.5 && r1.max < mcl10 + 1.5,
  `target ${mcl10.toFixed(1)} N1 ${n1[0].toFixed(1)} / ${n1[1].toFixed(1)}, max ${r1.max.toFixed(1)}, throttle ${thr(1).toFixed(1)} %`);
check('v0.85c: the N1 target is published', Math.abs(SV['L:DO328_FADEC_N1TGT_1'] - mcl10) < 0.1, `${SV['L:DO328_FADEC_N1TGT_1']}`);
SV['PRESSURE ALTITUDE'] = 24600; SV['AMBIENT TEMPERATURE'] = -27.5;
const mcr25 = ratingN1('MCR', 24600, -27.5), mcl25 = ratingN1('MCL', 24600, -27.5);
lever[0] = lever[1] = det(44); const r2 = settle(60);
check('v0.85c: MAX CRUISE detent at FL246 holds the rated N1 (~96 %; was 86 % = 259 KIAS decaying)', Math.abs(n1[0] - mcr25) < 0.5 && r2.max < mcr25 + 1.5,
  `target ${mcr25.toFixed(1)} N1 ${n1[0].toFixed(1)}, max ${r2.max.toFixed(1)}, min ${r2.min.toFixed(1)}`);
lever[0] = lever[1] = det(48); settle(40);
check('v0.85c: between MCR and MCL: halfway N1', Math.abs(n1[0] - (mcr25 + mcl25) / 2) < 0.5, `${n1[0].toFixed(1)} vs ${((mcr25 + mcl25) / 2).toFixed(1)}`);
lever[0] = lever[1] = 1; settle(30);
check('v0.85c: TAKE OFF at FL246: throttle 100 % (rating above what the engine gives)', Math.abs(thr(1) - 100) < 0.01, `${thr(1)} N1 ${n1[0].toFixed(1)}`);
lever[0] = lever[1] = det(44); const r3 = settle(40);
check('v0.85c: back to MAX CRUISE: no wind-up (N1 settles on the rating, no big dip)', Math.abs(n1[0] - mcr25) < 0.5 && r3.min > mcr25 - 3,
  `N1 ${n1[0].toFixed(1)} min ${r3.min.toFixed(1)}`);
lever[0] = lever[1] = det(26); settle(60);
check('v0.85c: halfway between IDLE and MAX CRUISE: between the flight-idle N1 and the rating', n1[0] > 45 && n1[0] < mcr25 - 5, `${n1[0].toFixed(1)}`);
lever[0] = lever[1] = 0; settle(40);
check('v0.85c: back at idle: flight-idle floor unchanged, trim cleared', Math.abs(n2[0] - 65) < 0.6 && Math.abs(SV['L:DO328_FADEC_FLOOR_1'] - floorNow) < 1.0,
  `n2 ${n2[0].toFixed(2)} floor ${floorNow.toFixed(1)} -> ${SV['L:DO328_FADEC_FLOOR_1'].toFixed(1)}`);
check('v0.85c: ratings ordered MCR < MCL <= TO at 0 / 10,000 / 25,000 / 35,000 ft', [0, 10000, 25000, 35000].every(a => {
  const o = 15 - 1.98 * a / 1000; return ratingN1('MCR', a, o) < ratingN1('MCL', a, o) && ratingN1('MCL', a, o) <= ratingN1('TO', a, o); }), '');
// ---- v1.77 cold-day rating (fm check 2026-11-12, proposal B): below ISA+10 hold the corrected N1 of the ISA+10 schedule
const isaT = (a: number): number => 15 - 1.98 * Math.max(0, a) / 1000;
const oldMcl = (a: number, o: number): number => {                       // the v0.85c schedule (physical N1 at any temperature below the corner)
  let m = 94 + 4 * Math.min(Math.max(a / 25000, 0), 1); if (o > isaT(a) + 15) { m -= 0.1 * (o - isaT(a) - 15); } return m; };
const n1c = (n: number, o: number): number => n / Math.sqrt((o + 273.15) / 288.15);
check('v1.77: ISA+10 and warmer unchanged (0 / 10,000 / 22,500 / 30,000 ft, ISA+10 / +15 / +25)', [0, 10000, 22500, 30000].every(a => [10, 15, 25].every(d => {
  const o = isaT(a) + d; return Math.abs(ratingN1('MCL', a, o) - Math.min(oldMcl(a, o), ratingN1('TO', a, o))) < 1e-9; })), '');
const r225 = ratingN1('MCL', 22500, isaT(22500) - 6);
check('v1.77: FL225 ISA-6 (12 Nov) MAX CLIMB 94.4 % N1 (was 97.5)', Math.abs(r225 - 94.4) < 0.1, `${r225.toFixed(2)} (old ${oldMcl(22500, isaT(22500) - 6).toFixed(2)})`);
check('v1.77: corrected N1 held from ISA+10 down to ISA-40 (0 / 10,000 / 22,500 / 30,000 ft)', [0, 10000, 22500, 30000].every(a => {
  const ref = n1c(ratingN1('MCL', a, isaT(a) + 10), isaT(a) + 10);
  return [5, 0, -6, -20, -40].every(d => Math.abs(n1c(ratingN1('MCL', a, isaT(a) + d), isaT(a) + d) - ref) < 1e-6); }), '');
check('v1.77: no step at ISA+10 (+-0.01 deg)', [0, 15000, 30000].every(a => Math.abs(ratingN1('MCL', a, isaT(a) + 10.01) - ratingN1('MCL', a, isaT(a) + 9.99)) < 0.01), '');
check('v1.77: colder = lower N1, about -0.2 % per deg C at FL225', (() => { const s1 = (ratingN1('MCL', 22500, isaT(22500)) - ratingN1('MCL', 22500, isaT(22500) - 10)) / 10;
  return s1 > 0.17 && s1 < 0.23; })(), `${((ratingN1('MCL', 22500, isaT(22500)) - ratingN1('MCL', 22500, isaT(22500) - 10)) / 10).toFixed(3)} %/deg`);
check('v1.77: MAX CRUISE stays 2 % below MAX CLIMB on a cold day', Math.abs(ratingN1('MCL', 22500, isaT(22500) - 20) - ratingN1('MCR', 22500, isaT(22500) - 20) - 2) < 1e-9, '');
SV['PRESSURE ALTITUDE'] = 22500; SV['AMBIENT TEMPERATURE'] = isaT(22500) - 6; lever[0] = lever[1] = det(52); settle(60);
check('v1.77: MAX CLIMB detent at FL225 ISA-6 holds the new rating', Math.abs(n1[0] - r225) < 0.5 && Math.abs(SV['L:DO328_FADEC_N1TGT_1'] - r225) < 0.1,
  `target ${r225.toFixed(1)} N1 ${n1[0].toFixed(1)}`);
lever[0] = lever[1] = 0; settle(30);
lever[0] = lever[1] = 1; step(1, 53);
SV['GENERAL ENG COMBUSTION:2'] = 0; lever[1] = 0; step(1, 53);
check('engine not running: command = lever', (thr(2) ?? 0) === 0, `${thr(2)}`);
SV['GENERAL ENG COMBUSTION:2'] = 1;
SV['SIM ON GROUND'] = 1; lever[0] = lever[1] = 0; step(10);
check('touchdown: back to ground idle', (thr(1) ?? 0) === 0 && n2[0] < 58, `n2 ${n2[0].toFixed(1)}`);

// ---- v1.23 gust lock (TMJ 27 9.3.1.1: 'prevents the thrust levers from being advanced above MAX CRUISE when the locks are engaged')
(f as any).tlm.setThrottleLeverPos = (n: number, v: number): void => { lever[n - 1] = v; };
SV['L:DO328_GUST_LOCK'] = 1; lever[0] = lever[1] = 0.3; step(2);
check('gust lock ON: taxi power below MAX CRUISE is allowed', Math.abs(lever[0] - 0.3) < 1e-9 && Math.abs(thr(1) - 30) < 0.01, `lever ${lever[0]} thr ${thr(1)}`);
lever[0] = lever[1] = 1; step(1);
check('gust lock ON: a lever beyond MAX CRUISE is held at MAX CRUISE (TLA 44 deg)', Math.abs(lever[0] - GUST_MAX) < 1e-9 && Math.abs(8 + lever[0] * 62 - 44) < 1e-6, `lever ${lever[0].toFixed(4)} TLA ${(8 + lever[0] * 62).toFixed(2)}`);
SV['L:DO328_GUST_LOCK'] = 0; lever[0] = lever[1] = 1; step(1);
check('gust lock OFF: full travel to TAKE OFF', lever[0] === 1 && Math.abs(thr(1) - 100) < 0.01, `lever ${lever[0]} thr ${thr(1)}`);
lever[0] = lever[1] = 0; step(5);

// ---------------------------------------------------------------- ground spoilers
const st = (): number => SV['L:DO328_GSP_STATE'];
const h = (): number => SV['SPOILERS HANDLE POSITION'] ?? 0;
SV['SIM ON GROUND'] = 0; SV['GEAR HANDLE POSITION'] = 0; SV['L:DO328_GEAR_LEVER'] = 0; SV['GROUND VELOCITY'] = 130; lever[0] = lever[1] = 0.3; step(1);
check('gear lever up: not armed', st() === 0 && h() === 0, `state ${st()}`);
SV['GEAR HANDLE POSITION'] = 1; SV['L:DO328_GEAR_LEVER'] = 1; step(1);
check('gear lever down: armed', st() === 1 && h() === 0);
lever[0] = lever[1] = 0; step(1);
check('in flight, levers idle: inhibited (no WOW)', h() === 0);
SV['SIM ON GROUND'] = 1; SV['GROUND VELOCITY'] = 105; step(0.5);
check('touchdown > 45 kt, levers < 15 deg: inboard out', st() === 2 && Math.abs(h() - 50) < 1, `state ${st()} handle ${h().toFixed(0)}`);
step(2);
check('outboard 2 s later', st() === 3 && Math.abs(h() - 100) < 1, `state ${st()} handle ${h().toFixed(0)}`);
SV['GROUND VELOCITY'] = 30; step(1);
check('held below 45 kt (ASCU latch)', st() === 3);
SV['GROUND VELOCITY'] = 24; step(1);
check('auto-stow below 25 kt', st() === 1 && h() === 0, `state ${st()}`);
// rejected take-off
SV['GROUND VELOCITY'] = 20; lever[0] = lever[1] = 1; step(1); SV['GROUND VELOCITY'] = 90; step(1);
check('take-off roll: levers at TO, stowed', h() === 0);
lever[0] = lever[1] = 0; step(2.5);
check('RTO: levers to idle above 45 kt -> deployed', st() === 3, `state ${st()}`);
lever[0] = 0.2; step(1);
check('lever above 15 deg TLA -> stow', h() === 0, `TLA ${SV['L:DO328_TLA_1']}`);
lever[0] = 0; SV['GROUND VELOCITY'] = 10; step(1);
check('slow, levers idle: stays stowed', h() === 0);
SV['L:DO328_GSP_MAN'] = 1; step(2.5);
check('MAN DEPLOY on the ground: out at any speed', st() === 3);
SV['L:DO328_GSP_MAN'] = 0; SV['L:DO328_GSP_OFF'] = 1; step(1);
check('GND SPOIL OFF: disarmed and stowed', st() === 0 && h() === 0);
SV['L:DO328_GSP_OFF'] = 0; SV['K:SPOILERS_SET'] = 16383; SV['SPOILERS HANDLE POSITION'] = 100; SV['SIM ON GROUND'] = 0; step(1);
check('stray spoiler input in flight pulled back', h() === 0);
// ---------------------------------------------------------------- v1.83 idle learning + compressor stall
{
  SV['SIM ON GROUND'] = 0; SV['PRESSURE ALTITUDE'] = 10000; SV['AMBIENT TEMPERATURE'] = -4.8; (f as any).rnd = () => 0.5;
  // idle learnt only when settled: from MAX CLIMB to idle, N1 still falling -> not learnt yet
  lever[0] = lever[1] = det(52); step(40); (f as any).idleN1 = [NaN, NaN]; lever[0] = lever[1] = 0; step(1);
  check('v1.83 idle N1 not learnt while spooling down', isNaN((f as any).idleN1[0]), `${(f as any).idleN1[0]}`);
  step(60); const il = (f as any).idleN1[0];
  check('v1.83 idle N1 learnt once settled', !isNaN(il) && Math.abs(il - n1[0]) < 1, `${il} vs N1 ${n1[0].toFixed(1)}`);
  // shared idle: different learnt values -> the same N1 target on both engines
  (f as any).idleN1 = [40, 46]; lever[0] = lever[1] = 0.25; step(3);
  check('v1.83 both engines use one flight-idle N1 (same target at the same lever)', Math.abs(SV['L:DO328_FADEC_N1TGT_1'] - SV['L:DO328_FADEC_N1TGT_2']) < 0.05,
    `${SV['L:DO328_FADEC_N1TGT_1'].toFixed(2)} / ${SV['L:DO328_FADEC_N1TGT_2'].toFixed(2)}`);
  // compressor stall on the LH engine at MAX CLIMB
  lever[0] = lever[1] = det(52); step(40); const base = n1[0];
  SV['L:DO328_FAIL_STALL_LH'] = 1; let mn = 999, mn2 = 999, snd = 0, prev = 0, ittMax = 0;
  for (let s = 0; s < 100; s++) { step(0.1); mn = Math.min(mn, n1[0]); mn2 = Math.min(mn2, n1[1]); const v = SV['L:DO328_SND_ENG_STALL_1'] ?? 0; if (v === 1 && prev !== 1) { snd++; } prev = v; ittMax = Math.max(ittMax, SV['L:DO328_ENG_ITT_ADD_1'] ?? 0); }
  check('v1.83 stall: LH surging (state 2), N1 rolls back >= 4 %, bangs, ITT added; RH untouched',
    SV['L:DO328_ENG_STALL_1'] === 2 && base - mn >= 4 && snd >= 3 && ittMax >= STALL.ITT_PER && base - mn2 < 1,
    `state ${SV['L:DO328_ENG_STALL_1']}, N1 ${base.toFixed(1)} -> min ${mn.toFixed(1)}, bangs ${snd}, ITT +${ittMax}, RH min ${mn2.toFixed(1)}`);
  lever[0] = 0.30; step(STALL.CLEAR_S + 1);
  check('v1.83 stall: lever back below P_OFF for CLEAR_S -> surging stops (state 1, still failed)', SV['L:DO328_ENG_STALL_1'] === 1, `${SV['L:DO328_ENG_STALL_1']}`);
  step(30);
  check('v1.83 stall: ITT addition decays to 0 after the surges', (SV['L:DO328_ENG_ITT_ADD_1'] ?? 0) === 0, `${SV['L:DO328_ENG_ITT_ADD_1']}`);
  lever[0] = det(52); step(2);
  check('v1.83 stall: advancing again brings the surges back', SV['L:DO328_ENG_STALL_1'] === 2, `${SV['L:DO328_ENG_STALL_1']}`);
  step(STALL.FLAMEOUT_S);
  check('v1.83 stall: sustained surging flames the engine out (FLAMEOUT_LH)', SV['L:DO328_FAIL_FLAMEOUT_LH'] === 1, `${SV['L:DO328_FAIL_FLAMEOUT_LH']}`);
  SV['L:DO328_FAIL_FLAMEOUT_LH'] = 0; SV['L:DO328_FAIL_STALL_LH'] = 0; step(2); let mn3 = 999; for (let s = 0; s < 30; s++) { step(0.1); mn3 = Math.min(mn3, thr(1)); }
  check('v1.83 stall repaired: state 0, no more command collapses', SV['L:DO328_ENG_STALL_1'] === 0 && mn3 > STALL.DIP_U * 100 + 1, `state ${SV['L:DO328_ENG_STALL_1']} min cmd ${mn3.toFixed(1)}`);
  // on the take-off roll too (rejected take-off scenario)
  SV['SIM ON GROUND'] = 1; lever[0] = lever[1] = 1; step(5); SV['L:DO328_FAIL_STALL_RH'] = 1; let mnG = 999; for (let s = 0; s < 40; s++) { step(0.1); mnG = Math.min(mnG, thr(2)); }
  check('v1.83 stall on the ground at TAKE OFF: the RH command collapses in the surges', mnG <= STALL.DIP_U * 100 + 0.01, `min cmd ${mnG.toFixed(1)}`);
  SV['L:DO328_FAIL_STALL_RH'] = 0; lever[0] = lever[1] = 0; step(2);
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
