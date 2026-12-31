// v0.71b bench: EXIT HOLD pressed in the outbound turn just after the fix (KDAB 2026-10-16 second flight, 22:07:11: the OMN hold
// entered from the KDAB climb (course 038 into OMN, a direct entry), climbed in it to FL350 and descended in it again; EXIT HOLD
// 50 s after the fix crossing, 54 deg into the outbound turn - LNAV then stayed on that turn (vector 0, transition mode Unsuspend)
// for another 324 deg, a full circle of the 4.3 NM turn, and only left the hold on passing OMN again 5.7 min later).
// Same plant as fms_hold_bench (FMS + Guidance + steerLnav rate limit + bankLead + fitted sim bank hold).
//   node fms_build.mjs fms_hold_exit_bench.ts /tmp/claude-0/b/fms_hold_exit_bench.js && node /tmp/claude-0/b/fms_hold_exit_bench.js
import './sim_shim';
import { EventBus, GeoPoint } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { HOLD_PATCH } from '../ts/src/fms/core/HoldPatch';
import { FixtureNav, W } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const D2R = Math.PI / 180, NM = 1 / 3440.065, WN = 0.45, ZETA = 0.6;
let FIX = new GeoPoint(29.3036, -81.1112);                                    // OMN (lat/lon runs) / the fixture VOR XYZ (facility runs)

type Opt = { id: string; inb: number; turn: 'L' | 'R'; entryCrs: number; tas: (t: number, laps: number) => number; exitLap: number; exitAfterFixS: number;
  nextBrg: number; secs: number; mode?: 'TIME' | 'DIST'; dist?: number; fac?: boolean; resumeAfterS?: number };
type Res = { exitAsked: number; exitedAt: number; turnAfterExit: number; laps: number; trace: string[]; dump: string; crossNm: number; exitingShown: boolean; resumed: boolean; heldAgain: boolean; nextLegName: string };

async function run(o: Opt): Promise<Res> {
  HOLD_PATCH.on = true;
  FIX = o.fac ? new GeoPoint(W.XYZ.lat, W.XYZ.lon) : new GeoPoint(29.3036, -81.1112);
  const START = FIX.offset((o.entryCrs + 180) % 360, 8 * NM, new GeoPoint(0, 0)), P0 = FIX.offset((o.entryCrs + 180) % 360, 40 * NM, new GeoPoint(0, 0));
  const wdir = 270, wspd = 2;
  const ac = { lat: START.lat, lon: START.lon, hdg: o.entryCrs, bank: 0, t: 0, trk: o.entryCrs, gs: 240, tas: 240 };
  const kin = (): void => {
    const vx = ac.tas * Math.sin(ac.hdg * D2R) - wspd * Math.sin(wdir * D2R), vy = ac.tas * Math.cos(ac.hdg * D2R) - wspd * Math.cos(wdir * D2R);
    ac.gs = Math.hypot(vx, vy); ac.trk = (Math.atan2(vx, vy) / D2R + 360) % 360;
  };
  kin();
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.trk, magvar: () => 0, altFt: () => 18000,
    onGround: () => false, ias: () => 200, tas: () => ac.tas, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => wdir, windSpd: () => wspd,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host, o.id); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const P2 = FIX.offset(o.nextBrg, 14 * NM, new GeoPoint(0, 0));
  if (o.fac) { fms.insertPoint(P0.lat, P0.lon, 1, '*LL'); fms.insertFix(W.XYZ, 2); fms.insertPoint(P2.lat, P2.lon, 3, '*LL'); }
  else { let at = 1; for (const p of [P0, FIX, P2]) { fms.insertPoint(p.lat, p.lon, at++, '*LL'); } }
  await fms.plan.calculate(0);
  const fi = 2;
  fms.setHold(fi, { inbound: o.inb, turn: o.turn, mode: o.mode ?? 'TIME', time: 1, dist: o.dist ?? 5, spd: 200, entered: {} });
  await fms.plan.calculate(0);
  fms.plan.setLateralLeg(fi); fms.plan.setCalculatingLeg(fi);
  await fms.plan.calculate(0); await sleep(30);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 30;
  const dt = 0.5;
  let lnBank = 0, bRate = 0, last = fms.plan.activeLateralLeg, laps = 0, lastFixT = -1, prevVec = -1;
  let exitAsked = -1, exitedAt = -1, turnAfterExit = 0, prevHdg = ac.hdg, dump = ''; const trace: string[] = [];
  let crossNm = 99, exitingShown = false, resumed = false, heldAgain = false, nextLegName = '';
  const holdIdx = fi + 1;
  const dumpLeg = (tag: string): string => {
    const l = fms.plan.tryGetLeg(holdIdx); const c = l?.calculated; if (!c) { return tag + ' (no calcs)'; }
    const v = (x: any): string => `${(x.flags >>> 0).toString(16)}:${x.radius !== undefined ? (x.radius * 3440.065).toFixed(2) : '?'}nm ${(x.distance / 1852).toFixed(2)}nm`;
    return `${tag}: fp[${c.flightPath.map(v).join(' | ')}] ingress[${c.ingress.map(v).join(' | ')}] ij ${c.ingressJoinIndex} i2e[${c.ingressToEgress.map(v).join(' | ')}] egress[${c.egress.map(v).join(' | ')}]`;
  };
  for (let i = 0; i < o.secs / dt; i++) {
    ac.t += dt; ac.tas = o.tas(ac.t, laps);
    (globalThis as any).__APPTIME = ac.t * 1000; const out = g.update(ac.t * 1000);
    fms.lnavSuspended = out.suspended;
    if (out.valid) {
      const lim = 30, want = Math.max(-lim, Math.min(lim, out.bank)), prev = lnBank;
      lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
      const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, lim)));
      const n = 10, h = dt / n;
      for (let k = 0; k < n; k++) { const acc = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * bRate; bRate += acc * h; ac.bank += bRate * h; }
    }
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (ac.tas * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360; kin();
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.trk * D2R); ac.lon += d * Math.sin(ac.trk * D2R) / Math.cos(ac.lat * D2R);
    const act = fms.plan.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; if (fms.holdExiting >= 0 && act !== fms.holdExiting) { fms.holdExiting = -1; } }
    fms.holdResize(out.legIdx, out.vecIdx, out.transMode, ac.t * 1000); fms.holdExitTick(out.legIdx, out.vecIdx, out.transMode);
    if (i % 6 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    // a fix crossing: the hold leg's vector index wraps back to 0
    if (fms.inHold() && out.legIdx === holdIdx && out.transMode === 0 && out.vecIdx === 0 && prevVec === 3) { laps++; lastFixT = ac.t; }
    prevVec = out.transMode === 0 ? out.vecIdx : prevVec;
    const dFixNm = new GeoPoint(ac.lat, ac.lon).distance(FIX) / NM;
    if (exitAsked >= 0 && exitedAt < 0) {
      turnAfterExit += Math.abs(((ac.hdg - prevHdg + 540) % 360) - 180); crossNm = Math.min(crossNm, dFixNm);
      if (fms.exitingHoldDir() || fms.holdExiting >= 0) { exitingShown = true; }
      if (o.resumeAfterS !== undefined && !resumed && ac.t - exitAsked >= o.resumeAfterS) { fms.resumeHold(); resumed = true; }
      if (resumed && fms.inHold()) { heldAgain = true; }
      // left the hold: the fix crossed and the leg after it active (not a hold, not the direct-to back)
      const al = fms.plan.tryGetLeg(fms.plan.activeLateralLeg);
      if (!fms.inHold() && !fms.exitingHoldDir() && al && al.name !== 'XYZ' && dFixNm > 0.5 && crossNm < 1.5) { exitedAt = ac.t; nextLegName = al.name || ''; }
    }
    prevHdg = ac.hdg;
    if (exitAsked < 0 && laps >= o.exitLap && lastFixT > 0 && ac.t - lastFixT >= o.exitAfterFixS) { dump = dumpLeg('at EXIT'); fms.exitHold(); exitAsked = ac.t; }
    if (exitAsked >= 0 && exitedAt < 0 && i % 10 === 0) {
      trace.push(`t${ac.t} act${fms.plan.activeLateralLeg} leg${out.legIdx} vec${out.vecIdx} tm${out.transMode} hdg${ac.hdg.toFixed(0)} bank${ac.bank.toFixed(0)} xtk${out.xtk.toFixed(2)} susp${out.suspended} exit${fms.holdExiting} dFix ${(new GeoPoint(ac.lat, ac.lon).distance(FIX) / NM).toFixed(1)}`);
    }
    if (exitedAt > 0 || (resumed && heldAgain && ac.t - exitAsked > 600)) { break; }
  }
  return { exitAsked, exitedAt, turnAfterExit, laps, trace, dump, crossNm, exitingShown, resumed, heldAgain, nextLegName };
}

(async () => {
  // KDAB 2026-10-16 (2nd flight): OMN hold, inbound 267, right turns, 1 min, entered on course 038 at 240 kt TAS; up to 372 kt (climb),
  // down to 305 at the 5th fix crossing (descent), EXIT 50 s after it
  const kdabTas = (t: number, l: number): number => (l < 4 ? Math.min(372, 240 + 0.3 * t) : 305);
  const cases: { o: Opt; maxTurn: number; what: string }[] = [
    // facility hold (XYZ VOR): EXIT = direct-to back to the fix (FMZ 6-131)
    { o: { id: 'hx_fac_kdab', fac: true, inb: 267, turn: 'R', entryCrs: 38, tas: kdabTas, exitLap: 4, exitAfterFixS: 50, nextBrg: 267, secs: 4000 }, maxTurn: 380,
      what: 'KDAB 22:07 case at a VOR (EXIT 50 s past the fix, 4.3 NM turns): turns back to the fix, crosses it, next leg' },
    { o: { id: 'hx_fac_out', fac: true, inb: 267, turn: 'R', entryCrs: 38, tas: () => 240, exitLap: 2, exitAfterFixS: 90, nextBrg: 267, secs: 3000 }, maxTurn: 380,
      what: 'EXIT on the outbound leg (90 s past the fix): turns back to the fix, crosses it, next leg' },
    { o: { id: 'hx_fac_inb', fac: true, inb: 267, turn: 'R', entryCrs: 38, tas: () => 240, exitLap: 2, exitAfterFixS: 200, nextBrg: 267, secs: 3000 }, maxTurn: 120,
      what: 'EXIT on the inbound leg: straight on to the fix, next leg (no extra turn)' },
    { o: { id: 'hx_fac_resume', fac: true, inb: 267, turn: 'R', entryCrs: 38, tas: () => 240, exitLap: 2, exitAfterFixS: 50, nextBrg: 267, secs: 3000, resumeAfterS: 20 }, maxTurn: 9999,
      what: 'EXIT then RESUME HOLD: back to the fix and holding again' },
    // lat/lon hold: the SDK exit, released on the inbound leg
    { o: { id: 'hx_ll_kdab', inb: 267, turn: 'R', entryCrs: 38, tas: kdabTas, exitLap: 4, exitAfterFixS: 50, nextBrg: 267, secs: 4000 }, maxTurn: 400,
      what: 'lat/lon hold, EXIT 50 s past the fix: the pattern back to the fix (released on the inbound leg), next leg' },
    { o: { id: 'hx_ll_tear', inb: 267, turn: 'R', entryCrs: 120, tas: () => 240, exitLap: 2, exitAfterFixS: 50, nextBrg: 267, secs: 3000 }, maxTurn: 400,
      what: 'lat/lon hold (teardrop entry), EXIT 50 s past the fix: the pattern back to the fix, next leg' },
  ];
  for (const c of cases) {
    const r = await run(c.o);
    if (process.env.HDBG) { console.log(c.o.id, r.dump); console.log(r.trace.slice(0, 80).join('\n')); }
    if (c.o.resumeAfterS !== undefined) {
      check(`${c.o.id}: ${c.what}`, r.resumed && r.heldAgain && r.exitingShown, `resumed ${r.resumed}, holding again ${r.heldAgain}, EXITING shown ${r.exitingShown}`);
      continue;
    }
    check(`${c.o.id}: ${c.what}`, r.exitAsked > 0 && r.exitedAt > 0 && r.turnAfterExit < c.maxTurn && r.crossNm < 1.0 && r.exitingShown,
      `exit ${r.exitAsked} s, left ${r.exitedAt} s (${(r.exitedAt - r.exitAsked).toFixed(0)} s), turned ${r.turnAfterExit.toFixed(0)} deg, passed ${r.crossNm.toFixed(2)} NM from the fix, next ${r.nextLegName}, EXITING shown ${r.exitingShown}`);
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})();
