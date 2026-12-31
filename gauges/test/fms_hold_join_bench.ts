// v1.93n bench (KCMH-KDCA 2026-11-17, ALWYZ hold at 10,000 ft):
//  A. roll-in anticipation where the hold entry joins the racetrack (HoldAntPatch.ts) - KDCA case reproduced with the patch off
//     (command 0 -> 30 deg at the join, held at the limit, path overshoot), fixed with it on (rolls in early like every other racetrack
//     turn), and never worse for any entry geometry (8 arrival courses x L / R turns);
//  B. maximum holding speed (Fms.maxHoldKt / holdAltFt): a speed the pilot did not enter is capped at 200 / 230 / 265 kt for the
//     hold's altitude (constraint, VNAV prediction, present altitude in the hold); a pilot-entered speed is kept.
//   node fms_build.mjs fms_hold_join_bench.ts /tmp/claude-0/b/fms_hold_join_bench.js && node /tmp/claude-0/b/fms_hold_join_bench.js
import './sim_shim';
import { EventBus, GeoPoint, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { FixtureNav, KAAA, W } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';
import { HOLD_ANT } from '../ts/src/fms/core/HoldAntPatch';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const D2R = Math.PI / 180, NM = 1 / 3440.065;

interface Run { joinCmd: number; joinBank: number; joinXtk: number; turnCmd: number; maxCmd: number; maxXtk: number; steps: number; tJoin: number }

/** fly a 1-min hold at a fix from arrival course `arr` (KDCA: inbound 119, left turns, 285 kt TAS, wind 312/9) with the sim's bank chain
 *  (ApLogic 3 deg/s limit + bankLead -> 2nd-order bank hold wn 0.45 zeta 0.6, 27 deg sim cap) - same model as lnav_hold_kdca.ts */
async function fly(ant: boolean, arr: number, turn: 'L' | 'R', inb = 119, tas = 285, wdir = 312, wspd = 9, mins = 12): Promise<Run> {
  HOLD_ANT.on = ant; const steps0 = HOLD_ANT.steps;
  const SV = (globalThis as any).__SV as Record<string, number>; for (const k of Object.keys(SV)) { delete SV[k]; }   // every run from a clean sim state
  const FIX = new GeoPoint(29.3, -81.1), P1 = FIX.offset((arr + 180) % 360, 40 * NM, new GeoPoint(0, 0));
  const S = FIX.offset((arr + 180) % 360, 12 * NM, new GeoPoint(0, 0));
  const ac = { lat: S.lat, lon: S.lon, hdg: arr, bank: 0, alt: 10000, t: 0, trk: arr, gs: tas };
  const kin = (): void => {
    const vx = tas * Math.sin(ac.hdg * D2R) - wspd * Math.sin(wdir * D2R), vy = tas * Math.cos(ac.hdg * D2R) - wspd * Math.cos(wdir * D2R);
    ac.gs = Math.hypot(vx, vy); ac.trk = (Math.atan2(vx, vy) / D2R + 360) % 360;
  };
  for (let k = 0; k < 20; k++) { kin(); ac.hdg = (ac.hdg + (arr - ac.trk + 540) % 360 - 180 + 360) % 360; }
  kin();
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.trk, magvar: () => 0, altFt: () => ac.alt,
    onGround: () => false, ias: () => 230, tas: () => tas, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => wdir, windSpd: () => wspd,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  let at = 1; for (const p of [P1, FIX]) { fms.insertPoint(p.lat, p.lon, at++, '*LL'); }
  await fms.plan.calculate(0);
  const fi = 2;
  fms.setHold(fi, { inbound: inb, turn, mode: 'TIME', time: 1, dist: 4.8, spd: 230, entered: {} });
  await fms.plan.calculate(0);
  fms.plan.setLateralLeg(fi); fms.plan.setCalculatingLeg(fi);
  await fms.plan.calculate(0); await sleep(20);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 30;
  const dt = 0.5; let lnBank = 0, bRate = 0, last = fms.plan.activeLateralLeg;
  const r: Run = { joinCmd: 0, joinBank: 0, joinXtk: 0, turnCmd: 0, maxCmd: 0, maxXtk: 0, steps: 0, tJoin: -1 };
  let prevMode = -1, nJoin = 0, tTurn = -1;
  for (let i = 0; i < 2 * 60 * mins; i++) {
    ac.t += dt; (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    fms.lnavSuspended = o.suspended;
    if (o.valid) {
      const lim = Math.min(30, g.maxBank), want = Math.max(-lim, Math.min(lim, o.bank)), prev = lnBank;
      lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
      const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, lim)));
      const n = 10, h = dt / n;
      for (let k = 0; k < n; k++) { const acc = 0.45 * 0.45 * (ref - ac.bank) - 2 * 0.6 * 0.45 * bRate; bRate += acc * h; ac.bank += bRate * h; }
    }
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (tas * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360; kin();
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.trk * D2R); ac.lon += d * Math.sin(ac.trk * D2R) / Math.cos(ac.lat * D2R);
    const act = fms.plan.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; }
    if (i % 6 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    if (!fms.inHold()) { continue; }
    const cmd = Math.abs(o.bank), x = Math.abs(o.xtk);
    if (process.env.DBG && process.env.DBG === `${turn}${arr}` && (ac.t * 2) % 8 === 0) { console.log(`dbg ${ant ? 1 : 0} ${turn}${arr} t ${ac.t} v ${o.legIdx}/${o.vecIdx}/${o.transMode} cmd ${o.bank.toFixed(1)} bank ${ac.bank.toFixed(1)} dtk ${o.dtkTrue.toFixed(0)} xtk ${o.xtk.toFixed(2)}`); }
    r.maxCmd = Math.max(r.maxCmd, cmd); r.maxXtk = Math.max(r.maxXtk, x);
    // the join: the first switch from the entry (ingress, mode 1) to the racetrack (mode 0); window -15 .. +40 s around it
    const mode = Number(o.transMode);
    if (prevMode === 1 && mode === 0 && nJoin++ === 0) { r.tJoin = ac.t; }
    prevMode = mode;
    if (r.tJoin >= 0 && ac.t - r.tJoin <= 40) { r.joinCmd = Math.max(r.joinCmd, cmd); r.joinBank = Math.max(r.joinBank, Math.abs(ac.bank)); r.joinXtk = Math.max(r.joinXtk, x); }
    // a regular racetrack turn for comparison: the next outbound -> inbound roll-in after a full circuit (dtk within 3 deg of the
    // outbound course, then leaving it), 80 s window
    const outC = (inb + 180) % 360, onOut = Math.abs(((o.dtkTrue - outC + 540) % 360) - 180) < 3;
    if (r.tJoin >= 0 && ac.t - r.tJoin > 200 && tTurn < 0 && onOut) { tTurn = ac.t; }
    if (tTurn >= 0 && ac.t - tTurn <= 80) { r.turnCmd = Math.max(r.turnCmd, cmd); }
  }
  r.steps = HOLD_ANT.steps - steps0;
  return r;
}

async function speeds(): Promise<void> {
  const ac = { lat: 45.0, lon: -93.0, hdg: 60, gs: 250, alt: 10000 };
  const host: FmsHost = {
    utcSec: () => 43200, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
    onGround: () => false, ias: () => 250, tas: () => ac.gs, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const f = new Fms(bus, new FixtureNav(), host); f.posInit = true;
  const plan = async (): Promise<number> => {
    f.clear(); await f.setOrigin('KAAA'); await f.setDest('KBBB');
    const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
    f.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
    await f.insertAirway('J1', 'XYZ', f.viaToIndex());
    f.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
    await sleep(30); await f.plan.calculate(0);
    return f.rows().find(r => r.ident === 'CHARL')!.index;
  };
  check('max holding speed table 200 / 230 / 265 (6,000 / 14,000 ft)', Fms.maxHoldKt(4000) === 200 && Fms.maxHoldKt(6000) === 200 && Fms.maxHoldKt(6001) === 230
    && Fms.maxHoldKt(14000) === 230 && Fms.maxHoldKt(14001) === 265 && Fms.maxHoldKt(25000) === 265);
  let ci = await plan();
  const tab: [number, 'AT' | 'A' | 'B', number, number][] = [[10000, 'AT', 250, 230], [5000, 'AT', 250, 200], [16000, 'A', 250, 250], [12000, 'B', 280, 230], [20000, 'AT', 280, 265]];
  for (const [alt, desc, spd, want] of tab) {
    f.setConstraint(ci, { alt, desc, spd }); await f.plan.calculate(0);
    const d = f.holdDefault(ci, false);
    check(`hold default at a ${spd} kt fix constrained ${desc} ${alt} ft -> ${want} kt`, d.spd === want, `${d.spd} (hold alt ${f.holdAltFt(ci).toFixed(0)})`);
  }
  f.setConstraint(ci, null); await f.plan.calculate(0);
  ac.alt = 12000;
  check('no constraint, 12,000 ft: 200 kt default unchanged', f.holdDefault(ci, false).spd === 200, String(f.holdDefault(ci, false).spd));
  f.setConstraint(ci, { spd: 250 }); await f.plan.calculate(0);
  check('250 kt speed-only constraint at 12,000 ft (present altitude) -> 230', f.holdDefault(ci, false).spd === 230, String(f.holdDefault(ci, false).spd));
  ac.alt = 18000;
  check('250 kt speed-only constraint at 18,000 ft -> 250 (limit 265)', f.holdDefault(ci, false).spd === 250, String(f.holdDefault(ci, false).spd));

  // holdSpeed: a stored 250 kt hold the pilot did not enter (KDCA: the STAR fix's 250 copied in) - in the hold, at the present altitude
  ci = await plan();
  f.setHold(ci, { inbound: 60, turn: 'R', mode: 'TIME', time: 1, dist: 4.2, spd: 250, entered: {} }); await f.plan.calculate(0);
  f.plan.setLateralLeg(ci + 1); await f.plan.calculate(0);
  for (const [alt, want] of [[10000, 230], [5000, 200], [16000, 250]] as const) {
    ac.alt = alt; check(`in the hold at ${alt} ft, 250 kt not pilot-entered -> ${want}`, f.holdSpeed() === want, String(f.holdSpeed()));
  }
  // pilot-entered 250 kt is kept
  ci = await plan();
  f.setHold(ci, { inbound: 60, turn: 'R', mode: 'TIME', time: 1, dist: 4.2, spd: 250, entered: { spd: true } }); await f.plan.calculate(0);
  f.plan.setLateralLeg(ci + 1); await f.plan.calculate(0); ac.alt = 10000;
  check('pilot-entered 250 kt at 10,000 ft is kept', f.holdSpeed() === 250, String(f.holdSpeed()));
  // before the hold: the cap uses the hold's altitude (the fix constraint), not the present altitude - 1 NM before CHARL at 7,000 ft,
  // fix constrained AT 5,000 -> 200
  ci = await plan();
  f.setConstraint(ci, { alt: 5000, desc: 'AT' });
  f.setHold(ci, { inbound: 60, turn: 'R', mode: 'TIME', time: 1, dist: 4.2, spd: 250, entered: {} }); await f.plan.calculate(0);
  f.plan.setLateralLeg(ci); await f.plan.calculate(0);
  const c = W.CHARL; ac.lat = c.lat - 1 / 60 * Math.cos(60 * D2R); ac.lon = c.lon - 1 / 60 * Math.sin(60 * D2R) / Math.cos(c.lat * D2R); ac.alt = 7000;
  check('1 NM before the fix at 7,000 ft, hold constrained AT 5,000 -> 200 (the hold altitude, not the present one)', f.holdSpeed() === 200, `${f.holdSpeed()} (hold alt ${f.holdAltFt(ci).toFixed(0)})`);
}

(async () => {
  // ---------------------------------------------------------------- A. KDCA join
  const off = await fly(false, 119, 'L'), on = await fly(true, 119, 'L');
  const s = (r: Run): string => `join cmd ${r.joinCmd.toFixed(1)} bank ${r.joinBank.toFixed(1)} xtk ${r.joinXtk.toFixed(2)}, racetrack turn cmd ${r.turnCmd.toFixed(1)}, steps ${r.steps}`;
  console.log('KDCA patch off: ' + s(off)); console.log('KDCA patch on:  ' + s(on));
  check('KDCA reproduced with the patch off: command at the 30 deg limit at the join, path overshoot >= 0.08 NM', off.joinCmd >= 29.5 && off.joinXtk >= 0.08 && off.steps === 0, s(off));
  check('patch on: join command <= 26 deg, xtk <= 0.03 NM', on.joinCmd <= 26 && on.joinXtk <= 0.03 && on.steps > 0, s(on));
  check('patch on: the join looks like a regular racetrack turn (command within 2 deg)', Math.abs(on.joinCmd - on.turnCmd) <= 2, s(on));
  check('later racetrack turns unchanged by the patch (within 1 deg)', Math.abs(on.turnCmd - off.turnCmd) <= 1, `${off.turnCmd.toFixed(1)} / ${on.turnCmd.toFixed(1)}`);
  // ---------------------------------------------------------------- every entry geometry: never worse
  let worse = 0, better = 0; const rows: string[] = [];
  for (const turn of ['L', 'R'] as const) {
    for (const arr of [0, 60, 119, 150, 210, 240, 299, 330]) {
      const a = await fly(false, arr, turn), b = await fly(true, arr, turn);
      const w = b.maxCmd > a.maxCmd + 0.3 || b.maxXtk > a.maxXtk + 0.01, bt = b.maxCmd < a.maxCmd - 0.3 || b.maxXtk < a.maxXtk - 0.01;
      if (w) { worse++; } if (bt) { better++; }
      rows.push(`  ${turn} arr ${String(arr).padStart(3)}: max cmd ${a.maxCmd.toFixed(1)} -> ${b.maxCmd.toFixed(1)}, max xtk ${a.maxXtk.toFixed(2)} -> ${b.maxXtk.toFixed(2)}${w ? '  WORSE' : bt ? '  better' : ''}`);
    }
  }
  console.log(rows.join('\n'));
  check('16 entry geometries (8 arrival courses x L / R): never worse with the patch', worse === 0, `${better} better, ${16 - better - worse} same, ${worse} worse`);
  HOLD_ANT.on = true;
  // ---------------------------------------------------------------- B. hold speeds
  await speeds();
  console.log(fails === 0 ? 'ALL PASS' : `${fails} FAIL`);
  process.exit(fails ? 1 : 0);
})();
