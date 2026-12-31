// FMS build 3 bench: holds (pilot hold at CHARL flown by the SDK LNAV: entry, circuits, EXIT, sequencing), flyover, radial / course and
// heading-select intercepts, lateral offset (guidance displaced, XTK from the offset path, cancel before the STAR), alternate flight
// plan (route, ALTERNATE activation, direct to an alternate waypoint), stored flight plans (save, activate, invert), pilot waypoints,
// VOR / DME autotune (A / R / V / M modes, override, *DELETE*).
//   node fms_build.mjs fms_pattern_bench.ts fms_pattern_bench.js && node fms_pattern_bench.js
import './sim_shim';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, gcNm, SEG } from '../ts/src/fms/core/Fms';
import { buildDispPlan } from '../ts/src/fms/core/MapPublisher';
import { LF } from '../ts/src/shared/MapBus';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { Custom } from '../ts/src/fms/core/Custom';
import { Tuner, TuneHost } from '../ts/src/fms/core/Tune';
import { FixtureNav, KAAA, W } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 220, alt: 12000, t: 0, gnd: false };
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => 200, tas: () => ac.gs, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const ids = (f: Fms): string => f.rows().map(r => (r.isTo ? '>' : '') + (r.kind === 'disc' ? '--' : r.ident) + r.pattern).join(' ');

async function plan(f: Fms): Promise<void> {
  f.clear(); await f.setOrigin('KAAA'); await f.setDest('KBBB');
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  f.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
  await f.insertAirway('J1', 'XYZ', f.viaToIndex());
  f.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  await sleep(60); await f.plan.calculate(0);
}
/** fly the toy aircraft on the guidance for `sec` seconds (stop early when `stop` says so) */
async function fly(f: Fms, g: Guidance, sec: number, stop: () => boolean = () => false): Promise<void> {
  const dt = 0.5; let last = f.plan.activeLateralLeg;
  for (let i = 0; i < sec / dt; i++) {
    ac.t += dt; (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    f.lnavSuspended = o.suspended;
    if (o.valid) { const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db; }
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    const act = f.plan.activeLateralLeg;
    if (act !== last) { f.onActiveLegChanged(last, act); if (f.holdExiting >= 0 && act !== f.holdExiting) { f.holdExiting = -1; } f.offsetCheck(); last = act; }
    if (i % 20 === 0) { await f.plan.calculate(Math.max(0, f.plan.activeLateralLeg - 1)); }
    if (stop()) { return; }
  }
}

(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host); fms.posInit = true;
  const msgs: string[] = []; fms.onMessage = (m) => { msgs.push(m); };
  const g = new Guidance(bus, fms.planner, host);
  await plan(fms);
  console.log(ids(fms));

  // ---------------------------------------------------------------- hold at CHARL
  const ci = fms.rows().find(r => r.ident === 'CHARL')!.index;
  const def = fms.holdDefault(ci, false);
  check('hold default: inbound = course into CHARL, R, 1.0 min, 4.2 NM, 200 kt', def.turn === 'R' && def.time === 1 && def.dist === 4.2 && def.spd === 200 && def.inbound > 40 && def.inbound < 80, JSON.stringify(def));
  fms.setHold(ci, def); await fms.plan.calculate(0);
  const cr = fms.rows().find(r => r.ident === 'CHARL')!;
  check('CHARL shows INV H, hold leg hidden', cr.pattern === 'H' && cr.holdIdx === ci + 1 && fms.rows().filter(r => r.ident === 'CHARL').length === 1, ids(fms));
  check('entry DIRECT on the airway inbound', fms.holdEntry(ci + 1) === 'DIRECT', fms.holdEntry(ci + 1));
  // start between BRAVO and CHARL on the airway
  ac.lat = W.BRAVO.lat + 0.03; ac.lon = W.BRAVO.lon + 0.1; ac.hdg = 60;
  fms.directTo(ci); await fms.plan.calculate(0);
  let exitSeen = false, maxD = 0;
  await fly(fms, g, 1200, () => { if (fms.exitAvailable() && !fms.inHold()) { exitSeen = true; } return fms.inHold() && fms.lnavSuspended; });
  check('EXIT prompt one minute before the fix', exitSeen);
  check('in the hold (HM active, LNAV suspended)', fms.inHold() && fms.lnavSuspended, `act ${fms.plan.activeLateralLeg}`);
  const tHold = ac.t;
  await fly(fms, g, 420, () => { maxD = Math.max(maxD, gcNm(ac.lat, ac.lon, W.CHARL.lat, W.CHARL.lon)); return false; });
  check('stays in the racetrack (< 8 NM from CHARL over 7 min)', maxD < 8 && fms.inHold(), `${maxD.toFixed(1)} NM, ${(ac.t - tHold) | 0} s`);
  check('holding speed command 200', fms.holdSpeed() === 200, String(fms.holdSpeed()));
  fms.exitHold();
  // v0.71b: in the hold EXIT = a direct-to back to the hold fix (FMZ 6-131 'turns back to the holding fix, crosses the fix, and
  // continues'); EXITING HOLD / RESUME HOLD until the fix
  const toExit = fms.rows().find(r => r.isTo);
  check('EXITING HOLD (direct-to back to CHARL)', fms.exitingHoldDir() && !fms.inHold() && !!toExit && toExit.ident === 'CHARL', toExit ? toExit.ident : '-');
  await fly(fms, g, 600, () => !fms.exitingHoldDir());
  const toAfter = fms.rows().find(r => r.isTo);
  check('hold exited, continues to XYZ', !fms.inHold() && !!toAfter && toAfter.ident === 'XYZ', toAfter ? toAfter.ident : '-');

  // ---------------------------------------------------------------- flyover, intercepts
  await plan(fms); ac.lat = 45.05; ac.lon = -92.65; ac.hdg = 80;
  const bi = fms.rows().find(r => r.ident === 'BRAVO')!.index;
  fms.setFlyover(bi, true);
  check('flyover set on BRAVO', fms.rows().find(r => r.ident === 'BRAVO')!.flyover);
  fms.setFlyover(bi, false);
  check('flyover removed', !fms.rows().find(r => r.ident === 'BRAVO')!.flyover);
  const ci2 = fms.rows().find(r => r.ident === 'CHARL')!.index;
  const m1 = await fms.interceptRadial(ci2, 30, 120); await fms.plan.calculate(0);
  const rr = fms.rows().find(r => /^\*RR/.test(r.ident)); console.log('after RR:', m1, ids(fms));
  check('radial / course intercept inserts *RRxx between BRAVO and CHARL', !m1 && !!rr && /BRAVO \*RR\d\d CHARL/.test(ids(fms)), `${m1} ${ids(fms)}`);
  const xi = fms.rows().find(r => r.ident === 'XYZ')!.index;
  const m2 = await fms.interceptHdg(xi, 90); await fms.plan.calculate(0);
  const hs = fms.rows().find(r => r.hdgSel);
  check('HDG SEL intercept leg inserted before XYZ', !m2 && !!hs && /HDG SEL XYZ/.test(ids(fms)), `${m2} ${ids(fms)}`);
  // v0.85c (the author 2026-10-19: intercept on an ILS fix): the intercept point goes right before an ARRIVAL / APPROACH fix (was: appended to
  // the en-route end), an intercept on the ACTIVE leg starts at once, the map gets no line / symbol for the heading leg
  {
    await plan(fms);
    const segOf = (i: number): number => fms.plan.getSegmentIndex(i);
    const appr: number[] = []; for (let i = 1; i < fms.plan.length; i++) { if (segOf(i) === SEG.APPR && fms.plan.getLeg(i).name) { appr.push(i); } }
    console.log('approach legs:', appr.map(i => fms.plan.getLeg(i).name).join(' '), '| plan:', ids(fms));
    const ti = appr.length >= 2 ? appr[1] : appr[0], tname = fms.plan.getLeg(ti).name;
    const m3 = await fms.interceptHdg(ti, 300); await fms.plan.calculate(0);
    const k3 = fms.plan.getLegIndexFromLeg ? -1 : -1; void k3;
    let hsI = -1; for (let i = 0; i < fms.plan.length; i++) { const l = fms.plan.getLeg(i); if (l.userData && l.userData.hdgSel) { hsI = i; } }
    const after = hsI >= 0 ? fms.plan.tryGetLeg(hsI + 1) : null;
    check('v0.85c: HDG SEL intercept on an approach fix sits right before that fix, in the approach segment', !m3 && hsI > 0 && !!after && after.name === tname && segOf(hsI) === SEG.APPR,
      `${m3} hdgSel@${hsI} seg ${hsI >= 0 ? segOf(hsI) : -1} next ${after ? after.name : '-'} (${tname}) ${ids(fms)}`);
    const dp = buildDispPlan(fms, 1), dl = dp.legs.find(l => l.gi === hsI);
    check('v0.85c: map - the heading leg has no path, no symbol, no distance', !!dl && (dl.f & LF.HDGSEL) !== 0 && (dl.f & LF.NOSYM) !== 0 && dl.p.length === 0 && dl.d === 0,
      dl ? `f ${dl.f} p ${dl.p.length} d ${dl.d}` : 'missing');
    await plan(fms);
    const appr2: number[] = []; for (let i = 1; i < fms.plan.length; i++) { if (segOf(i) === SEG.APPR && fms.plan.getLeg(i).name) { appr2.push(i); } }
    const ti2 = appr2.length >= 2 ? appr2[1] : appr2[0], tname2 = fms.plan.getLeg(ti2).name, fc = fms.plan.getLeg(ti2 - 1).calculated, tc = fms.plan.getLeg(ti2).calculated;
    let crs = 0; if (fc && tc && fc.endLat !== undefined && tc.endLat !== undefined) { const dy = tc.endLat - fc.endLat, dx = (tc.endLon! - fc.endLon!) * Math.cos(tc.endLat * Math.PI / 180); crs = (Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360; }
    const m4 = await fms.interceptRadial(ti2, (crs + 330) % 360, (crs + 30) % 360); await fms.plan.calculate(0);
    let rrI = -1; for (let i = 0; i < fms.plan.length; i++) { if (/^\*RR/.test(fms.plan.getLeg(i).name || '')) { rrI = i; } }
    check('v0.85c: radial intercept on an approach fix: *RR right before it, in the approach segment', !m4 && rrI > 0 && fms.plan.getLeg(rrI + 1).name === tname2 && segOf(rrI) === SEG.APPR, `${m4} *RR@${rrI} ${ids(fms)}`);
    // intercept on the active leg (vectoring): the heading leg becomes active at once
    await plan(fms); ac.gnd = false; ac.gs = 220;
    const bv = fms.rows().find(r => r.ident === 'BRAVO')!.index; fms.directTo(bv); await fms.plan.calculate(0);
    const actB = fms.plan.activeLateralLeg;
    const m5 = await fms.interceptHdg(actB, 90); await fms.plan.calculate(0);
    const al = fms.plan.tryGetLeg(fms.plan.activeLateralLeg), nx = fms.plan.tryGetLeg(fms.plan.activeLateralLeg + 1);
    check('v0.85c: HDG SEL intercept on the ACTIVE leg: the heading leg is the active leg (LN-8 then arms the inbound course)', !m5 && !!al && !!al.userData && !!al.userData.hdgSel && !!nx && nx.name === 'BRAVO',
      `${m5} act ${al ? al.name : '-'} next ${nx ? nx.name : '-'} ${ids(fms)}`);
    check('v1.89: LN-8 hands the active heading leg over to the inbound-course leg', fms.hdgSelHandover(true) && fms.plan.tryGetLeg(fms.plan.activeLateralLeg)!.name === 'BRAVO',
      `act ${fms.plan.tryGetLeg(fms.plan.activeLateralLeg)!.name} ${ids(fms)}`);
    // v1.89 (KCMH-KDCA 2026-11-17): intercept to a LATER fix (inserted before it, not active), then the active leg and the legs before the
    // heading leg are deleted - the heading leg slides into the active slot at the same index; LN-8 must still hand over
    await plan(fms); ac.gnd = false; ac.gs = 220;
    fms.directTo(fms.rows().find(r => r.ident === 'BRAVO')!.index); await fms.plan.calculate(0);
    const actC = fms.plan.activeLateralLeg, xi6 = fms.rows().find(r => r.ident === 'XYZ')!.index;
    const m6 = await fms.interceptHdg(xi6, 90); await fms.plan.calculate(0);
    const actAfterIns = fms.plan.activeLateralLeg, act6 = fms.plan.tryGetLeg(actAfterIns)!;
    let hs6 = -1; for (let i = 0; i < fms.plan.length; i++) { const l = fms.plan.getLeg(i); if (l.userData && l.userData.hdgSel) { hs6 = i; } }
    check('v1.89: intercept to a later fix stays downstream (POM 7-18: no waypoints deleted), the active leg unchanged',
      !m6 && hs6 > actAfterIns && act6.name === 'BRAVO' && actAfterIns === actC, `${m6} act ${act6.name}@${actAfterIns} hdgSel@${hs6} ${ids(fms)}`);
    let guard = 0;
    while (guard++ < 20) {
      const a = fms.plan.activeLateralLeg, l = fms.plan.tryGetLeg(a);
      if (!l || (l.userData && l.userData.hdgSel)) { break; }
      fms.deleteAt(a); await fms.plan.calculate(0);
    }
    const a7 = fms.plan.activeLateralLeg, l7 = fms.plan.tryGetLeg(a7)!;
    check('v1.89: after deleting the active leg(s) the heading leg is in the active slot (the KDCA case)', !!l7.userData && !!l7.userData.hdgSel && a7 === actC,
      `act ${l7.name}@${a7} (was @${actC}) ${ids(fms)}`);
    const moved = fms.hdgSelHandover(true), l8 = fms.plan.tryGetLeg(fms.plan.activeLateralLeg)!;
    check('v1.89: LN-8 hands over without an index change -> XYZ (the inbound-course leg) is active', moved && l8.name === 'XYZ',
      `moved ${moved} act ${l8.name}@${fms.plan.activeLateralLeg} ${ids(fms)}`);
    const xa = fms.plan.activeLateralLeg, m9 = await fms.interceptHdg(xa, 90); await fms.plan.calculate(0);
    const g9 = fms.plan.tryGetLeg(fms.plan.activeLateralLeg)!, gm = fms.hdgSelHandover(false);
    check('v1.89: LN-8 does nothing on the ground (heading leg stays active)', !m9 && !!g9.userData && !!g9.userData.hdgSel && !gm &&
      fms.plan.tryGetLeg(fms.plan.activeLateralLeg) === g9, `${m9} act ${g9.name} moved ${gm}`);
  }

  // ---------------------------------------------------------------- lateral offset on J1
  await plan(fms); ac.lat = 45.42; ac.lon = -92.45; ac.hdg = 60;
  fms.directTo(fms.rows().find(r => r.ident === 'BRAVO')!.index); await fms.plan.calculate(0);
  await fly(fms, g, 60);
  const om = fms.setOffset('R', 5);
  check('offset R5 accepted on J1', !om && !!fms.offset, String(om));
  g.offsetNm = fms.offsetNm();
  await fly(fms, g, 240);
  const raw = g.lnav.steerCommand.get().xtk, o = g.out.xtk;
  check('flown 5 NM right of the track (raw XTK ~ +5, offset XTK ~ 0)', Math.abs(raw - 5) < 0.6 && Math.abs(o) < 0.6, `raw ${raw.toFixed(2)} off ${o.toFixed(2)}`);
  check('UNABLE OFFSET in the terminal area (10 NM of the origin)', (() => { const sv = { lat: ac.lat, lon: ac.lon }; ac.lat = 45.02; ac.lon = -92.95; const r = fms.setOffset('L', 2); ac.lat = sv.lat; ac.lon = sv.lon; return r === 'UNABLE OFFSET'; })());
  await fly(fms, g, 1800, () => !fms.offset);
  check('offset cancelled before the STAR / arrival (OFFSET CANCEL NEXT WPT, OFFSET CANCEL)', !fms.offset && msgs.indexOf('OFFSET CANCEL NEXT WPT') >= 0 && msgs.indexOf('OFFSET CANCEL') >= 0, msgs.join(','));
  g.offsetNm = 0;

  // ---------------------------------------------------------------- alternate
  await plan(fms); ac.lat = 45.0; ac.lon = -92.6;
  await fms.setAltDest('KAAA'); await fms.altInsert(W.ABC, 0); await fms.altInsert(KAAA, 1);
  check('alternate KBBB ABC KAAA closed', fms.altn.closed && fms.altRowsCache.map(r => r.ident).join(' ') === 'KBBB ABC KAAA', fms.altRowsCache.map(r => r.ident).join(' '));
  ac.lat = 45.9; ac.lon = -91.15; fms.directTo(fms.rows().find(r => r.ident === 'FAFPT')!.index); await fms.plan.calculate(0);
  check('no ALTERNATE prompt before MISSED APPR (approach in the plan)', !fms.alternateAvailable());
  fms.missedActive = true;
  check('ALTERNATE prompt within 25 NM after MISSED APPR', fms.alternateAvailable(), String(fms.destDist()));
  fms.activateAlternate(); await sleep(30); await fms.plan.calculate(0);
  const after = fms.rows().map(r => r.ident).join(' ');
  check('alternate appended, destination KAAA', !!fms.dest && fms.dest.icaoStruct.ident === 'KAAA' && /ABC KAAA$/.test(after) && !fms.altn.dest, after);
  await plan(fms); await fms.setAltDest('KAAA'); await fms.altInsert(W.ABC, 0); await fms.altInsert(KAAA, 1);
  const dm = fms.directToAlternate(0); await fms.plan.calculate(0);
  const to = fms.rows().find(r => r.isTo);
  check('direct to the alternate waypoint ABC', !dm && !!to && to.ident === 'ABC' && fms.dest!.icaoStruct.ident === 'KAAA', `${dm} ${ids(fms)}`);
  await fms.setDest('KBBB');
  check('a new destination clears the alternate', !fms.altn.dest);

  // ---------------------------------------------------------------- stored plans / pilot waypoints
  const cu = new Custom(); fms.custom = cu;
  // a plan without procedures (FP-34e strips SIDs / STARs / approaches)
  fms.clear(); await fms.setOrigin('KAAA'); await fms.setDest('KBBB'); await fms.insertFix(W.ABC, fms.viaToIndex()); await fms.insertAirway('J1', 'XYZ', fms.viaToIndex()); fms.closePlan();
  await sleep(30); ac.gnd = true;
  check('SAVE ACTIVE FLT PLAN TO KAAA-KBBB', cu.saveActive(fms, 'KAAA-KBBB') === null && cu.get('KAAA-KBBB')!.wpts.map(w => w.ident).join(' ') === 'ABC BRAVO CHARL XYZ', JSON.stringify(cu.get('KAAA-KBBB')!.wpts.map(w => w.ident)));
  check('duplicate name refused', cu.saveActive(fms, 'KAAA-KBBB') === 'DUPLICATE FLT PLAN NAME');
  fms.clear();
  const am = await cu.activate(fms, 'KAAA-KBBB', false); await sleep(30);
  check('stored plan activated', !am && fms.rows().map(r => r.ident).join(' ').indexOf('ABC BRAVO CHARL XYZ') >= 0 && fms.closed, `${am} ${fms.rows().map(r => r.ident).join(' ')}`);
  const im = await cu.activate(fms, 'KAAA-KBBB', true); await sleep(30);
  check('INVERT/ACTIVATE: KBBB origin, XYZ CHARL BRAVO ABC', !im && fms.origin!.icaoStruct.ident === 'KBBB' && fms.rows().map(r => r.ident).join(' ').indexOf('XYZ CHARL BRAVO ABC') >= 0, `${im} ${fms.rows().map(r => r.ident).join(' ')}`);
  cu.putWpt({ ident: 'HOME', lat: 45.3, lon: -92.2, def: '' });
  check('pilot waypoint stored', !!cu.wpt('HOME') && cu.wpts().length === 1);
  ac.gnd = false;

  // ---------------------------------------------------------------- autotune
  await plan(fms); ac.lat = 45.45; ac.lon = -92.2; ac.alt = 8000;
  fms.directTo(fms.rows().find(r => r.ident === 'CHARL')!.index); await fms.plan.calculate(0);
  const radio = { 1: 0, 2: 0 } as Record<1 | 2, number>; let vor1 = false, enabled = true;
  const th: TuneHost = { navMhz: (n) => radio[n], navIdent: () => '', setNav: (n, m) => { radio[n] = m; }, setAdf: () => { /* */ }, setCom: () => { /* */ }, setXpdr: () => { /* */ },
    vorSrc: (n) => n === 1 && vor1, fmsEnabled: () => enabled };
  const tu = new Tuner(fms, th); fms.tune = tu;
  let now = 1e6;
  for (let i = 0; i < 6; i++) { now += 1500; tu.update(now); await sleep(5); }
  check('autotune: NAV 1 = XYZ (next VOR of the plan), NAV 2 = ABC (nearest VOR/DME)', radio[1] === 116.3 && radio[2] === 113.9 && tu.mode(1) === 'A' && tu.magenta(1), `${radio[1]} ${radio[2]} ${tu.mode(1)}`);
  radio[1] = 110.3; now += 3000; tu.update(now);
  check('RMU override -> R, frequency kept', tu.mode(1) === 'R' && radio[1] === 110.3 && !tu.magenta(1));
  check('*DELETE* -> autotune again', tu.setAuto(1) === null && (() => { for (let i = 0; i < 3; i++) { now += 1500; tu.update(now); } return tu.mode(1) === 'A' && radio[1] === 116.3; })(), `${radio[1]}`);
  vor1 = true; check('VOR 1 as nav source -> V (suspended)', tu.mode(1) === 'V'); vor1 = false;
  enabled = false; check('RMU FMS DISABLED -> M, CDU tuning refused', tu.mode(2) === 'M' && (await tu.tuneNav(2, '115.00')) === 'UNABLE TUNE REQUEST'); enabled = true;
  check('CDU tune by ident XYZ on NAV 2 -> R', (await tu.tuneNav(2, 'XYZ')) === null && radio[2] === 116.3 && tu.mode(2) === 'R');
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
