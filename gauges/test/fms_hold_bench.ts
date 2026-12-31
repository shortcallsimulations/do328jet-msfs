// v0.70 bench: the active hold resized to the speed it is flown at (HoldPatch.ts, Fms.holdResize).  KDAB flight 2026-10-14: the OMN
// hold (17 NM legs, right turns) entered at 4,000 ft / ~210 kt TAS and flown up to FL310 (~320 kt TAS) - the racetrack stayed sized
// for 210 kt, LNAV ran past every turn and S-turned back (lnav_hold_study.ts reproduced it: 3.1 NM, 4 reversals per turn).
// Toy: the lnav_hold_study chain (FMS + Guidance + ApLogic.steerLnav rate limit 3 deg/s + bankLead + the fitted sim bank hold, 27 deg cap).
//   node fms_build.mjs fms_hold_bench.ts /tmp/claude-0/b/fms_hold_bench.js && node /tmp/claude-0/b/fms_hold_bench.js
import './sim_shim';
import { EventBus, GeoPoint } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { HOLD_PATCH, holdBuiltRadius } from '../ts/src/fms/core/HoldPatch';
import { FixtureNav } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const IN = 102, LEG = 17, D2R = Math.PI / 180, NM = 1 / 3440.065, WN = 0.45, ZETA = 0.6;
const FIX = new GeoPoint(29.3, -81.1), P1 = FIX.offset((IN + 180) % 360, 40 * NM, new GeoPoint(0, 0));
/** v0.84: the climb behind a TAS profile (altitude / V/S / preselector for Fms.holdResize's climb lead); null = level at 18,000 ft */
let CLB: { alt: (t: number) => number; vs: (t: number) => number; sel: number } | null = null;
const climbOf = (t0: number, t1: number, a0: number, a1: number): { alt: (t: number) => number; vs: (t: number) => number; sel: number } =>
  ({ alt: t => a0 + (a1 - a0) * Math.max(0, Math.min(1, (t - t0) / (t1 - t0))), vs: t => (t >= t0 && t < t1 ? (a1 - a0) / (t1 - t0) * 60 : 0), sel: a1 });
type Res = { worstLate: number; revLate: number; worstAll: number; maxBank: number; rebuilds: number[]; radiusNm: number; legs: number; exitAsked: number; exitedAt: number; turnAfterExit: number; turnPost: number; xtkPostEnd: number; trace: string[]; plan: string };

/** tas(t): TAS profile (kt); after: legs starting after this time count as 'late' */
async function run(id: string, fix: boolean, tas: (t: number) => number, wdir: number, wspd: number, secs: number, after: number, exitAfter = -1, nextBrg = IN, nextNm = 25, exitNm = 4, boostNm = -1, boostKt = 0): Promise<Res> {
  HOLD_PATCH.on = fix;
  const START = FIX.offset((IN + 180) % 360, 12 * NM, new GeoPoint(0, 0));
  const ac = { lat: START.lat, lon: START.lon, hdg: IN, bank: 0, t: 0, trk: IN, gs: tas(0), tas: tas(0) };
  const kin = (): void => {
    const vx = ac.tas * Math.sin(ac.hdg * D2R) - wspd * Math.sin(wdir * D2R), vy = ac.tas * Math.cos(ac.hdg * D2R) - wspd * Math.cos(wdir * D2R);
    ac.gs = Math.hypot(vx, vy); ac.trk = (Math.atan2(vx, vy) / D2R + 360) % 360;
  };
  for (let k = 0; k < 20; k++) { kin(); ac.hdg = (ac.hdg + (IN - ac.trk + 540) % 360 - 180 + 360) % 360; }
  kin();
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.trk, magvar: () => 0, altFt: () => CLB ? CLB.alt(ac.t) : 18000,
    onGround: () => false, ias: () => 200, tas: () => ac.tas, vs: () => CLB ? CLB.vs(ac.t) : 0, hdgTrue: () => ac.hdg, windDir: () => wdir, windSpd: () => wspd,
    selAltFt: () => CLB ? CLB.sel : 18000,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host, id); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const P2 = FIX.offset(nextBrg, nextNm * NM, new GeoPoint(0, 0));                  // v0.71: the leg after the hold (exit tests)
  let at = 1; for (const p of [P1, FIX, P2]) { fms.insertPoint(p.lat, p.lon, at++, '*LL'); }
  await fms.plan.calculate(0);
  const fi = 2;
  fms.setHold(fi, { inbound: IN, turn: 'R', mode: 'DIST', time: 4, dist: LEG, spd: 200, entered: {} });
  await fms.plan.calculate(0);
  fms.plan.setLateralLeg(fi); fms.plan.setCalculatingLeg(fi);
  await fms.plan.calculate(0); await sleep(30);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 30;
  const dt = 0.5;
  type Seg = { t0: number; maxX: number; rev: number; lastSg: number };
  const segs: Seg[] = []; let cur: Seg | null = null, inTurn = false, maxBank = 0, worstAll = 0, lnBank = 0, bRate = 0, last = fms.plan.activeLateralLeg;
  const rebuilds: number[] = []; let r0 = HOLD_PATCH.rebuilds;
  // v0.71: EXIT HOLD pressed on the first inbound leg after exitAfter s, 4 NM before the fix; then: left the hold at? total turn after it
  let exitAsked = -1, exitedAt = -1, turnAfterExit = 0, turnPost = 0, xtkPostEnd = NaN, prevHdg = ac.hdg; const trace: string[] = [];
  for (let i = 0; i < secs / dt; i++) {
    ac.t += dt; ac.tas = tas(ac.t);
    if (boostNm > 0 && exitAsked >= 0 && new GeoPoint(ac.lat, ac.lon).distance(FIX) / NM < boostNm) { ac.tas = Math.max(ac.tas, boostKt); }   // v0.71: speed jump at the fix -> resize due there
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    fms.lnavSuspended = o.suspended;
    if (o.valid) {
      const lim = 30, want = Math.max(-lim, Math.min(lim, o.bank)), prev = lnBank;
      lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
      const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, lim)));
      const n = 10, h = dt / n;
      for (let k = 0; k < n; k++) { const acc = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * bRate; bRate += acc * h; ac.bank += bRate * h; }
    }
    maxBank = Math.max(maxBank, Math.abs(ac.bank));
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (ac.tas * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360; kin();
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.trk * D2R); ac.lon += d * Math.sin(ac.trk * D2R) / Math.cos(ac.lat * D2R);
    const act = fms.plan.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; }
    fms.holdResize(o.legIdx, o.vecIdx, o.transMode, ac.t * 1000); fms.holdExitTick(o.legIdx, o.vecIdx, o.transMode);   // as FmsInstrument does each update
    if (HOLD_PATCH.rebuilds !== r0) { r0 = HOLD_PATCH.rebuilds; rebuilds.push(Math.round(ac.t)); }
    if (i % 6 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    if (exitAsked >= 0 && exitedAt < 0) { turnAfterExit += Math.abs(((ac.hdg - prevHdg + 540) % 360) - 180); if (!fms.inHold()) { exitedAt = ac.t; } }
    else if (exitedAt > 0 && ac.t - exitedAt < 400) { turnPost += Math.abs(((ac.hdg - prevHdg + 540) % 360) - 180); xtkPostEnd = o.xtk; }
    prevHdg = ac.hdg;
    if (process.env.HDBG && exitAsked >= 0 && i % 10 === 0) { trace.push(`t${ac.t} act${fms.plan.activeLateralLeg} vec${o.legIdx}/${o.vecIdx} tm${o.transMode} hdg${ac.hdg.toFixed(0)} bank${ac.bank.toFixed(0)} xtk${o.xtk.toFixed(2)} susp${o.suspended} exit${fms.holdExiting}`); }
    if (exitAfter >= 0 && exitAsked < 0 && ac.t > exitAfter && fms.inHold()) {
      const onInb = Math.abs(((o.dtkTrue - IN + 540) % 360) - 180) < 3, dFix = new GeoPoint(ac.lat, ac.lon).distance(FIX) / NM;
      if (onInb && dFix < exitNm) { fms.exitHold(); exitAsked = ac.t; }
    }
    if (!fms.inHold()) { continue; }
    if (ac.t > 300) { worstAll = Math.max(worstAll, Math.abs(o.xtk)); }
    const onIn = Math.abs(((o.dtkTrue - IN + 540) % 360) - 180) < 3, onOut = Math.abs(((o.dtkTrue - IN - 180 + 540) % 360) - 180) < 3;
    if ((onIn || onOut) && !cur && inTurn) { cur = { t0: ac.t, maxX: 0, rev: 0, lastSg: 0 }; segs.push(cur); inTurn = false; }
    if (!(onIn || onOut)) { cur = null; inTurn = true; }
    if (cur) {
      cur.maxX = Math.max(cur.maxX, Math.abs(o.xtk));
      const sg = Math.abs(ac.bank) > 3 ? Math.sign(ac.bank) : 0; if (sg && cur.lastSg && sg !== cur.lastSg) { cur.rev++; } if (sg) { cur.lastSg = sg; }
    }
  }
  const late = segs.filter(s => s.t0 > after);
  const hl = fms.plan.tryGetLeg(fms.plan.activeLateralLeg);
  return { worstLate: late.reduce((a, s) => Math.max(a, s.maxX), 0), revLate: late.reduce((a, s) => a + s.rev, 0), worstAll, maxBank,
    rebuilds, radiusNm: hl ? holdBuiltRadius(hl) / 1852 : NaN, legs: late.length, exitAsked, exitedAt, turnAfterExit, turnPost, xtkPostEnd, trace, plan: Array.from({ length: fms.plan.length }, (_, k) => k + ':' + fms.plan.getLeg(k).name).join(' ') + ' act ' + fms.plan.activeLateralLeg };
}

(async () => {
  const f = (r: Res): string => `late legs ${r.legs}: worst |xtk| ${r.worstLate.toFixed(2)} NM, reversals ${r.revLate}; anywhere ${r.worstAll.toFixed(2)} NM; max bank ${r.maxBank.toFixed(1)}; rebuilds at ${r.rebuilds.join(', ') || '-'} s; turn r ${r.radiusNm.toFixed(2)} NM`;
  // 1. constant 285 kt TAS, wind 270/45: the hold the SDK builds is flown as before - no rebuild
  const c = await run('hold_c', true, () => 285, 270, 45, 1800, 300);
  check('constant TAS, wind 270/45: no resize, legs flown clean', c.rebuilds.length === 0 && c.worstLate < 0.3 && c.revLate <= c.legs, f(c));
  // 2. KDAB: entered at 212 kt TAS, climbing in the hold to 325 kt (from 400 s, 0.5 kt/s), wind 270/2
  const climb = (t: number): number => t < 400 ? 212 : Math.min(325, 212 + 0.5 * (t - 400));
  const im = Guidance.INTERCEPT_MODE; Guidance.INTERCEPT_MODE = 0;   // v0.84: the flight's reproduction with the SDK intercept law of the time
  const a = await run('hold_off', false, climb, 270, 2, 3000, 1200); Guidance.INTERCEPT_MODE = im;
  check('KDAB climb in the hold, SDK as is: reproduces the wide turns / S-turns', a.worstLate > 1.5 && a.revLate >= 1.5 * a.legs, f(a));
  CLB = climbOf(400, 626, 4000, 31000); const b = await run('hold_on', true, climb, 270, 2, 3000, 1200); CLB = null;
  check('KDAB climb in the hold, resized on the inbound leg: legs clean after it', b.rebuilds.length >= 1 && b.worstLate < 0.3 && b.revLate <= b.legs, f(b));
  check('resized once the speed has settled (no repeated rebuilds)', b.rebuilds.length <= 3 && Math.abs(b.radiusNm - 3.2) < 0.4, f(b));
  // 3. descending in the hold 325 -> 212 kt: the oversized racetrack shrinks again
  const desc = (t: number): number => t < 400 ? 325 : Math.max(212, 325 - 0.5 * (t - 400));
  const d = await run('hold_dn', true, desc, 270, 2, 3000, 1500);
  check('descent in the hold 325 -> 212 kt: racetrack shrinks, legs clean', d.rebuilds.length >= 1 && d.worstLate < 0.3 && d.radiusNm < 2.0, f(d));
  // 4. wind 270/45 with the climb: TAS + wind sizing - the downwind turn fits
  CLB = climbOf(400, 626, 4000, 31000); const w = await run('hold_w', true, climb, 270, 45, 3000, 1200); CLB = null;
  check('KDAB climb with 45 kt of wind: legs clean after the resize', w.rebuilds.length >= 1 && w.worstLate < 0.4 && w.revLate <= w.legs, f(w));
  // 5a. reference: EXIT HOLD at constant speed (no resize due)
  const x0 = await run('hold_exit0', true, () => 212, 270, 2, 1500, 300, 300);
  check('EXIT HOLD at constant speed: leaves the hold at the fix', x0.exitAsked > 0 && x0.exitedAt > 0 && x0.exitedAt - x0.exitAsked < 120, `exit asked ${x0.exitAsked} s, left ${x0.exitedAt} s, turned ${x0.turnAfterExit.toFixed(0)} deg; plan ${x0.plan}`);
  const x1 = await run('hold_exit1', true, () => 212, 270, 2, 1500, 300, 300, (IN + 180) % 360, 20);
  check('EXIT HOLD at constant speed, next leg back over the hold (OMN -> HANA): leaves the hold, no circle', x1.exitAsked > 0 && x1.exitedAt > 0 && x1.exitedAt - x1.exitAsked < 120 && x1.turnAfterExit < 360, `exit asked ${x1.exitAsked} s, left ${x1.exitedAt} s, turned ${x1.turnAfterExit.toFixed(0)} deg; next 400 s: turned ${x1.turnPost.toFixed(0)} deg, xtk ${x1.xtkPostEnd.toFixed(2)}`);
  // 5. v0.71 (KDAB 2026-10-16 19:07, OMN hold at FL350): climbed in the hold, accelerated on the inbound leg (TAS 330 -> 372 kt) and EXIT
  //    HOLD pressed 4 NM before the fix while the inbound-leg resize was due - the FMS showed EXITING HOLD but the aircraft flew 1.7 full
  //    circles of constant radius at the fix (XTK 0.00: the path itself was a circle).  Must leave the hold at the fix, turning < 360.
  const acc = (t: number): number => t < 400 ? 212 : t < 640 ? 212 + 0.5 * (t - 400) : t < 1700 ? 330 : Math.min(372, 330 + 0.5 * (t - 1700));
  const x = await run('hold_exit', true, acc, 270, 2, 3600, 1700, 1700, (IN + 180) % 360, 20);
  if (process.env.HDBG) { console.log(x.trace.join('\n')); }
  check('v0.71 EXIT HOLD on the inbound leg while accelerating (resize due): leaves the hold at the fix', x.exitAsked > 0 && x.exitedAt > 0 && x.exitedAt - x.exitAsked < 120,
    `exit asked ${x.exitAsked} s, left the hold ${x.exitedAt} s, turned ${x.turnAfterExit.toFixed(0)} deg meanwhile; next 400 s: turned ${x.turnPost.toFixed(0)} deg, xtk ${x.xtkPostEnd.toFixed(2)}; rebuilds at ${x.rebuilds.join(', ')}`);
  check('v0.71 ... without circling (< 360 deg of turn before leaving)', x.turnAfterExit < 360, `${x.turnAfterExit.toFixed(0)} deg`);
  // 6. v0.71: EXIT HOLD 10 NM before the fix, the resize falls due right at the fix crossing (TAS +15 % within 0.6 NM of it) - KDAB:
  //    'I saw the hold resize crossing OMN again', FROM line EXITING HOLD, 1.7 circles
  const y = await run('hold_exit2', true, (t: number) => t < 400 ? 212 : t < 640 ? 212 + 0.5 * (t - 400) : 330, 270, 2, 3000, 1500, 1500, (IN + 180) % 360, 20, 10, 0.6, 372);
  if (process.env.HDBG) { console.log(y.trace.join('\n')); }
  check('v0.71 EXIT HOLD, resize due at the fix crossing: leaves the hold at the fix, no circle', y.exitedAt > 0 && y.exitedAt - y.exitAsked < 200 && y.turnAfterExit < 360 && y.turnPost < 400,
    `exit asked ${y.exitAsked} s, left ${y.exitedAt} s, turned ${y.turnAfterExit.toFixed(0)} deg in the hold; next 400 s ${y.turnPost.toFixed(0)} deg, xtk ${y.xtkPostEnd.toFixed(2)}; rebuilds at ${y.rebuilds.join(', ')}`);
  // 7. v0.84 (KDAB 2026-10-16b 21:53, climbing in the OMN hold, TAS 307 -> 320 kt over the inbound turn: 0.49 NM wide at the 30 deg
  //    bank limit): a slow climb in the hold (0.11 kt/s, as the flight) and a faster one (0.25 kt/s); racetrack sized for the TAS at the
  //    end of the second turn (Fms.HOLD_LEAD) vs the present TAS (v0.70)
  for (const [nm, rate, top] of [['0.11 kt/s', 0.11, 345], ['0.25 kt/s', 0.25, 345]] as [string, number, number][]) {
    const prof = (t: number): number => t < 400 ? 300 : Math.min(top, 300 + rate * (t - 400));
    CLB = climbOf(400, 400 + (top - 300) / rate, 20700, 35000);
    Fms.HOLD_LEAD = false; const o0 = await run('hold_slow0', true, prof, 270, 2, 3000, 1200);
    Fms.HOLD_LEAD = true; const o1 = await run('hold_slow1', true, prof, 270, 2, 3000, 1200); CLB = null;
    const need = 2 * ((top + 2) ** 2 / (11.26 * Math.tan(25 * D2R)) / 6076.12);
    console.log(`  climb ${nm} 300 -> ${top} kt, present-TAS sizing: ${f(o0)}`);
    check(`v0.84 climb in the hold ${nm}: sized ahead - smaller overshoot during the climb`, o1.worstAll < 0.3 && o1.worstAll <= o0.worstAll, f(o1));
    check(`v0.84 ... racetrack not oversized after the climb (turn r within 15 % of ${(need / 2).toFixed(2)} NM)`, Math.abs(o1.radiusNm / (need / 2) - 1) < 0.15, f(o1));
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})();
