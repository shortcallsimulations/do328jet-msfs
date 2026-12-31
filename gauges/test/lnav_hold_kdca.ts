// v1.93n KDCA variant of lnav_hold_study.ts (KCMH-KDCA 2026-11-17, ALWYZ hold at 10,000 ft: command 0 -> 30 deg where the entry joins the
// racetrack): 1-min hold, inbound IN (env, default 119), TURN L / R, HMODE TIME / DIST, MINS flown, ARR = arrival course to the fix,
// ANT=0 = the SDK anticipation (HoldAntPatch off).  Prints maxcmd (largest command in the hold) and per-leg metrics; 'v' = trace.
//   node fms_build.mjs lnav_hold_kdca.ts /tmp/claude-0/b/lnav_hold_kdca.js && ANT=1 IN=119 TURN=L node /tmp/claude-0/b/lnav_hold_kdca.js gs 285 312 9 [v]
// The bench version with checks is fms_hold_join_bench.ts.
// LNAV hold-in-wind study (2026-10-14 KDAB flight, the author: 'something weird happened on this most recent turn in holding' / 'doing the
// same thing back on the outbound'): OMN hold, 17 NM legs, right turns, inbound ~102 deg, 200 KIAS at 4,000 ft fine, at the higher
// levels each 180 deg turn ran wide and S-turned back onto the next leg.  Hypothesis: the flight path calculator sizes the hold turns
// from the PRESENT ground speed (FlightPathAirplaneSpeedMode.GroundSpeed), recalculated every 3 s (FmsInstrument), so in wind the drawn
// turn is too tight for the downwind half (and changes size while it is flown); TrueAirspeedPlusWind sizes it from TAS + wind speed
// (the highest ground speed in the turn), so 25 deg is always enough.
//   node fms_build.mjs lnav_hold_study.ts /tmp/claude-0/b/lnav_hold_study.js && node /tmp/claude-0/b/lnav_hold_study.js [mode gs|tasw] [tas] [wdir] [wspd] [v]
import './sim_shim';
import { EventBus, FlightPathAirplaneSpeedMode, GeoPoint } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { FixtureNav } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';
import { HOLD_ANT } from '../ts/src/fms/core/HoldAntPatch';
const MODE = process.argv[2] || 'gs'; let TAS = +(process.argv[3] || 285); const TAS2 = +(process.env.TAS2 || 0), T2 = +(process.env.T2 || 600), WDIR = +(process.argv[4] || 270), WSPD = +(process.argv[5] || 45);
const VERB = process.argv[6] === 'v';
HOLD_ANT.on = process.env.ANT !== '0';
// 'real' chain (default): ApLogic.steerLnav rate limit 3 deg/s + bankLead -> the sim's bank hold (2nd order wn 0.45, zeta 0.6, BankLead.ts
// fit) capped at the sim AP's max_bank 27; 'ideal' = the old toy (bank follows the command at 3 deg/s)
const CHAIN = process.argv[7] || 'real';
const WN = +(process.env.WN || 0.45), ZETA = +(process.env.ZETA || 0.6);
const IN = +(process.env.IN || 119), LEG = 17, TURN = (process.env.TURN || 'L') as 'L' | 'R', HMODE = (process.env.HMODE || 'TIME') as 'TIME' | 'DIST';
const D2R = Math.PI / 180, NM = 1 / 3440.065;
const ARR = +(process.env.ARR || IN);
const FIX = new GeoPoint(29.3, -81.1), P1 = FIX.offset((ARR + 180) % 360, 40 * NM, new GeoPoint(0, 0));
const START = FIX.offset((ARR + 180) % 360, 12 * NM, new GeoPoint(0, 0));
const ac = { lat: START.lat, lon: START.lon, hdg: ARR, bank: 0, alt: 18000, t: 0, trk: IN, gs: TAS };
function kin(): void {
  const vx = TAS * Math.sin(ac.hdg * D2R) - WSPD * Math.sin(WDIR * D2R), vy = TAS * Math.cos(ac.hdg * D2R) - WSPD * Math.cos(WDIR * D2R);
  ac.gs = Math.hypot(vx, vy); ac.trk = (Math.atan2(vx, vy) / D2R + 360) % 360;
}
for (let k = 0; k < 20; k++) { kin(); ac.hdg = (ac.hdg + (ARR - ac.trk + 540) % 360 - 180 + 360) % 360; }
kin();
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.trk, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => false, ias: () => 200, tas: () => TAS, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => WDIR, windSpd: () => WSPD,
};
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host); fms.posInit = true;
  if (MODE === 'tasw') { ((fms as any).calc.options as any).airplaneSpeedMode = FlightPathAirplaneSpeedMode.TrueAirspeedPlusWind; }
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  let at = 1; for (const p of [P1, FIX]) { fms.insertPoint(p.lat, p.lon, at++, '*LL'); }
  await fms.plan.calculate(0);
  const fi = 2;
  fms.setHold(fi, { inbound: IN, turn: TURN, mode: HMODE, time: 1, dist: LEG, spd: 230, entered: {} });
  await fms.plan.calculate(0);
  fms.plan.setLateralLeg(fi); fms.plan.setCalculatingLeg(fi);
  await fms.plan.calculate(0); await sleep(50);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 30;   // FMS Appr: 30 deg in holds
  const dt = 0.5; const rows: string[] = [];
  // per-straight-leg metrics: a 'leg' starts when the track comes within 15 deg of IN or IN+180 after a turn
  type Seg = { course: number; t0: number; maxX: number; rev: number; lastSg: number; maxBank: number; tSettle: number };
  const segs: Seg[] = []; let cur: Seg | null = null; let inTurn = false; let maxBankAll = 0; let lnBank = 0, bRate = 0, allX = 0; let last = fms.plan.activeLateralLeg;
  for (let i = 0; i < 2 * 60 * +(process.env.MINS || 12); i++) {
    ac.t += dt; if (TAS2 > 0 && ac.t > T2 && TAS < TAS2) { TAS = Math.min(TAS2, TAS + 0.5 * dt); }
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    fms.lnavSuspended = o.suspended;
    if (o.valid) {
      if (CHAIN === 'ideal') { const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db; }
      else {
        const lim = Math.min(30, g.maxBank), want = Math.max(-lim, Math.min(lim, o.bank)), prev = lnBank;
        lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
        const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, lim)));
        const n = 10, h = dt / n;                                     // sim bank hold: 2nd order, sub-stepped
        for (let k = 0; k < n; k++) { const acc = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * bRate; bRate += acc * h; ac.bank += bRate * h; }
      }
    }
    if (fms.inHold()) { maxBankAll = Math.max(maxBankAll, Math.abs(ac.bank)); (globalThis as any).__MAXCMD = Math.max((globalThis as any).__MAXCMD || 0, Math.abs(o.bank)); }
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (TAS * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360; kin();
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.trk * D2R); ac.lon += d * Math.sin(ac.trk * D2R) / Math.cos(ac.lat * D2R);
    const act = fms.plan.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; }
    if (i % 6 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    if (!fms.inHold()) { continue; }
    if (ac.t > 300) { allX = Math.max(allX, Math.abs(o.xtk)); }
    // straight-leg detection on the path's desired track
    const onIn = Math.abs(((o.dtkTrue - IN + 540) % 360) - 180) < 3, onOut = Math.abs(((o.dtkTrue - IN - 180 + 540) % 360) - 180) < 3;
    if ((onIn || onOut) && !cur && inTurn) { cur = { course: onIn ? IN : IN + 180, t0: ac.t, maxX: 0, rev: 0, lastSg: 0, maxBank: 0, tSettle: -1 }; segs.push(cur); inTurn = false; }
    if (!(onIn || onOut)) { if (cur) { cur = null; } inTurn = true; }
    if (cur) {
      cur.maxX = Math.max(cur.maxX, Math.abs(o.xtk)); cur.maxBank = Math.max(cur.maxBank, Math.abs(ac.bank));
      const sg = Math.abs(ac.bank) > 3 ? Math.sign(ac.bank) : 0; if (sg && cur.lastSg && sg !== cur.lastSg) { cur.rev++; } if (sg) { cur.lastSg = sg; }
      if (cur.tSettle < 0 && Math.abs(o.xtk) < 0.1 && Math.abs(ac.bank) < 2) { cur.tSettle = ac.t - cur.t0; }
    }
    if (VERB && i % 4 === 0) {
      rows.push(`${ac.t.toFixed(0)} v ${o.legIdx}/${o.vecIdx}/${o.transMode} trk ${ac.trk.toFixed(0)} gs ${ac.gs.toFixed(0)} cmd ${o.bank.toFixed(1)} bank ${ac.bank.toFixed(1)} dtk ${o.dtkTrue.toFixed(0)} xtk ${o.xtk.toFixed(2)}`);
    }
  }
  const worst = segs.slice(1).reduce((a, s) => Math.max(a, s.maxX), 0), revs = segs.slice(1).reduce((a, s) => a + s.rev, 0);
  console.log(`ARR ${ARR} maxcmd ${((globalThis as any).__MAXCMD || 0).toFixed(1)} ` + `${MODE.toUpperCase()} TAS ${TAS} wind ${WDIR}/${WSPD}: legs ${segs.length}, worst |xtk| on a leg ${worst.toFixed(2)} NM, bank reversals on legs ${revs}, max bank ${maxBankAll.toFixed(1)}, max |xtk| anywhere in the hold ${allX.toFixed(2)} NM`);
  for (const s of segs) {
    console.log(`  leg ${(s.course % 360).toString().padStart(3)} from t ${s.t0.toFixed(0)}: max |xtk| ${s.maxX.toFixed(2)} NM, reversals ${s.rev}, max bank ${s.maxBank.toFixed(1)}, settled ${s.tSettle < 0 ? 'never' : s.tSettle.toFixed(0) + ' s'}`);
  }
  if (VERB) { console.log(rows.join('\n')); }
})();
