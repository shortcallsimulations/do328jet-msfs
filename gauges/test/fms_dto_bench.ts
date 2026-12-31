// v0.36 direct-to bench (route test 2026-10-09, ORAGE: a 1.3 NM direct-to at 245 kt was sequenced 0.6 NM past the fix and the next
// leg was flown as a long-way-round turn).  Direct to XYZ (fixture plan; next leg TF XYZ -> DELTA, 054 deg, 10.3 NM) from 1.3 NM away
// at every heading (30 deg steps) and fix bearings 0 / +-30 / +-60 deg off the nose, 245 kt, flown on the SDK LNAV + roll steering
// with the FGC 3 deg/s rate limit, 25 deg bank and the sim's bank hold (2nd order, wn 0.45, zeta 0.6) with the bank lead.
// Measured: the closest approach to the fix, where it sequenced (fix angle off the direct course: <= 90 = before / abeam), the
// heading change from the sequencing to established on the next leg (|XTK| < 0.1 NM, track within 10 deg) - the short way.
//   node fms_build.mjs fms_dto_bench.ts fms_dto_bench.js && node fms_dto_bench.js       (ONE=hdg,rel traces one case)
import './sim_shim';
import { EventBus, LegType } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { bankLead } from '../ts/src/shared/BankLead';
import { FixtureNav } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const WN = 0.45, ZETA = 0.6, D2R = Math.PI / 180;
const FIX = { lat: 45.80, lon: -91.40 };      // the direct-to fix: XYZ (next leg TF XYZ -> FIX, 054 deg, 10.3 NM)
const off = (p: { lat: number; lon: number }, brg: number, nm: number): { lat: number; lon: number } =>
  ({ lat: p.lat + nm / 60 * Math.cos(brg * D2R), lon: p.lon + nm / 60 * Math.sin(brg * D2R) / Math.cos(p.lat * D2R) });
const dist = (a: { lat: number; lon: number }, b: { lat: number; lon: number }): number =>
  Math.hypot((a.lat - b.lat) * 60, (a.lon - b.lon) * 60 * Math.cos(a.lat * D2R));
let TRACE = false, dcrs = 0;
const wrap = (a: number): number => ((a % 360) + 540) % 360 - 180;

interface Res { hdg: number; rel: number; closest: number; seqAt: number; seqRel: number; turn: number; est: boolean; vec: string; t: number }

async function fly(hdg0: number, rel: number, d0 = 1.3, gs = 245): Promise<Res> {
  const st = off(FIX, hdg0 + rel + 180, d0);
  const ac = { lat: st.lat, lon: st.lon, hdg: hdg0, bank: 0, bankV: 0, gs, t: 0 };
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => 9000,
    onGround: () => false, ias: () => 220, tas: () => ac.gs, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  await fms.insertAirway('J1', 'XYZ', fms.viaToIndex());
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  await sleep(20);
  const p = fms.plan; let di = -1;
  for (let i = 0; i < p.length; i++) { if (p.getLeg(i).name === 'XYZ') { di = i; break; } }
  const r = fms.directTo(di); dcrs = p.getLeg(p.activeLateralLeg).leg.course; if (r) { throw new Error('DIR ' + r); }
  await p.calculate(0);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 25;
  const dt = 0.1; let ln = 0, closest = 99, seqAt = NaN, seqRel = NaN, dfDtk = 0, turn = 0, est = false, seqT = -1, vec = '', lastAct = p.activeLateralLeg;
  for (let i = 0; i < 360 / dt; i++) {
    ac.t += dt; const now = ac.t * 1000; (globalThis as any).__APPTIME = now;
    const o = g.update(now), act = p.activeLateralLeg, l = p.tryGetLeg(act);
    if (act !== lastAct) {
      lastAct = act;
      if (l && l.name === 'DELTA' && seqT < 0) {
        seqT = ac.t; seqAt = dist(ac, FIX);
        seqRel = Math.abs(wrap(Math.atan2((FIX.lon - ac.lon) * Math.cos(ac.lat * D2R), FIX.lat - ac.lat) / D2R - dfDtk));
        const fp = l.calculated ? l.calculated.flightPath : [];
        vec = fp.map(v => `${v.radius > 1.5 ? 'GC' : (v.radius < Math.PI / 2 ? 'L' : 'R')}${(v.distance / 1852).toFixed(2)}`).join(' ');
      }
    }
    if (seqT < 0) { closest = Math.min(closest, dist(ac, FIX)); if (o.valid) { dfDtk = o.dtkTrue; } }
    if (TRACE && i % 30 === 0) { console.log(`  t${ac.t.toFixed(0)} ${l ? l.name + ':' + LegType[l.leg.type] : '-'} xtk ${o.xtk.toFixed(2)} dtk ${o.dtkTrue.toFixed(0)} cmd ${o.bank.toFixed(1)} bank ${ac.bank.toFixed(1)} hdg ${ac.hdg.toFixed(0)} dFIX ${dist(ac, FIX).toFixed(2)} rem ${o.legRemain.toFixed(2)} trk ${o.tracking} hd ${o.isHeading}`); }
    if (o.valid) {
      const want = Math.max(-25, Math.min(25, o.bank)), prev = ln;
      ln += Math.max(-3 * dt, Math.min(3 * dt, want - ln));
      const ref = bankLead(ln, prev, dt, ac.bank, 25);
      const a = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * ac.bankV; ac.bankV += a * dt; ac.bank += ac.bankV * dt;
    }
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * D2R) / v / D2R;
    const h1 = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    if (seqT >= 0 && !est) { turn += wrap(h1 - ac.hdg); }
    ac.hdg = h1;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * D2R); ac.lon += d * Math.sin(ac.hdg * D2R) / Math.cos(ac.lat * D2R);
    if (i % 50 === 0) {
      await p.calculate(Math.max(0, p.activeLateralLeg - 1));
      if (TRACE) {
        const fv = (x: any): string => `${x.radius > 1.5 ? 'GC' : 'T'}${(x.distance / 1852).toFixed(2)}r${(x.radius * 3440).toFixed(2)}`;
        for (let k = p.activeLateralLeg; k <= Math.min(p.length - 1, p.activeLateralLeg + 1); k++) {
          const c = p.getLeg(k).calculated; if (!c) { continue; }
          console.log(`    calc ${p.getLeg(k).name}: path ${c.flightPath.map(fv).join(' ')} | in ${c.ingress.map(fv).join(' ')} | out ${c.egress.map(fv).join(' ')} | it ${c.ingressToEgress.map(fv).join(' ')}`);
        }
      }
    }
    if (seqT >= 0 && o.valid && Math.abs(o.xtk) < 0.1 && Math.abs(wrap(ac.hdg - o.dtkTrue)) < 10 && ac.t - seqT > 3) { est = true; break; }
    if (o.suspended) { break; }
  }
  return { hdg: hdg0, rel, closest, seqAt, seqRel, turn, est, vec, t: ac.t };
}

// v0.71 (KDAB 2026-10-16 18:14:24, the author: 'Initial HDG to LNAV transition worked just a bit of hesitation in the handoff'): a direct-to
// made in HDG during a 27 deg turn at 175 kt, LNAV engaged 3 s later.  The recording: XTK 0.38 NM at once, FMS bank 14 deg (the
// aircraft rolled 27 -> 14) for 13 s, then 25 deg again.  Here: the same in the fixture - the bank trace through the handoff.
let turnRuns = 0;
async function flyTurn(bank0: number, gs = 175, relFix = -150, dNm = 10, tLnav = 3, trace = false, inPlan = false, re = false, lead = true): Promise<{ x0: number; minBank: number; maxBank: number; dip: number; tr: string[]; reOk: boolean; nLegs: number[] }> {
  const hdg0 = 10; const nav = new FixtureNav(); const fac = (await nav.search(inPlan ? 'XYZ' : 'DELTA'))[0];
  const st = off({ lat: fac.lat, lon: fac.lon }, hdg0 + relFix + 180, dNm);
  const ac = { lat: st.lat, lon: st.lon, hdg: hdg0, bank: bank0, bankV: 0, gs, t: 0 };
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => 4000,
    onGround: () => false, ias: () => 170, tas: () => ac.gs, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0, bank: () => (lead ? ac.bank : 0),
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, nav, host, `dtoturn${++turnRuns}`); fms.posInit = true;   // own planner (FlightPlanner.getPlanner is per id)
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  let tgt: number | typeof fac = fac;
  if (inPlan) {                                                         // KDAB: the D-> replaces an active leg the aircraft is far off
    await fms.insertAirway('J1', 'XYZ', fms.viaToIndex()); await sleep(20);
    const pl = fms.plan; for (let i = 0; i < pl.length; i++) { if (pl.getLeg(i).name === 'XYZ') { tgt = i; pl.setLateralLeg(i); break; } }
    await pl.calculate(0);
  }
  await sleep(20);
  const r = fms.directTo(tgt); if (r) { throw new Error('DIR ' + r); }
  const p = fms.plan; await p.calculate(0);
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 25;
  const dt = 0.1; let ln = bank0, x0 = NaN, minBank = 99, maxBank = -99, reOk = false, reDone = false; const tr: string[] = []; const nLegs = [p.length];
  for (let i = 0; i < 60 / dt; i++) {
    ac.t += dt; const now = ac.t * 1000; (globalThis as any).__APPTIME = now;
    if (re && !reDone && ac.t >= tLnav) {
      const dump = (): string => { const a: string[] = []; for (let k = 0; k < p.length; k++) { const L = p.getLeg(k); a.push(`${k}${k === p.activeLateralLeg ? '*' : ''}:${L.name}/${LegType[L.leg.type]}/s${p.getSegmentIndex(k)}`); } return a.join(' '); };
      if (trace) { tr.push('before ' + dump()); for (const k of [p.activeLateralLeg - 1, p.activeLateralLeg]) { const c = p.getLeg(k).calculated; tr.push(`  ${p.getLeg(k).name} flags ${p.getLeg(k).flags} crs ${p.getLeg(k).leg.course.toFixed(1)} lat ${(p.getLeg(k).leg.lat ?? 0).toFixed(4)}: ` + (c ? c.flightPath.map(v => `${v.radius > 1.5 ? 'GC' : 'T'}${(v.distance / 1852).toFixed(2)} s${v.startLat.toFixed(4)},${v.startLon.toFixed(4)}`).join(' ') : 'nocalc')); } }
      reDone = true; reOk = fms.reanchorDirect(); await p.calculate(Math.max(0, p.activeLateralLeg - 1)); nLegs.push(p.length);
      if (trace) {
        tr.push('after  ' + dump());
        for (const k of [p.activeLateralLeg - 1, p.activeLateralLeg]) { const c = p.getLeg(k).calculated; tr.push(`  ${p.getLeg(k).name} flags ${p.getLeg(k).flags} crs ${p.getLeg(k).leg.course.toFixed(1)} lat ${(p.getLeg(k).leg.lat ?? 0).toFixed(4)}: ` + (c ? c.flightPath.map(v => `${v.radius > 1.5 ? 'GC' : 'T'}${(v.distance / 1852).toFixed(2)} s${v.startLat.toFixed(4)},${v.startLon.toFixed(4)}`).join(' ') : 'nocalc')); }
        tr.push(`  ac ${ac.lat.toFixed(4)},${ac.lon.toFixed(4)} hdg ${ac.hdg.toFixed(0)}`);
      }
    }
    const o = g.update(now);
    if (isNaN(x0) && o.valid) { x0 = o.xtk; }
    const lnav = ac.t >= tLnav && o.valid;
    const want = lnav ? Math.max(-25, Math.min(25, o.bank)) : bank0, prev = ln;   // HDG holds the turn at bank0 until LNAV engages
    ln += Math.max(-3 * dt, Math.min(3 * dt, want - ln));
    const ref = bankLead(ln, prev, dt, ac.bank, 27);
    const a = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * ac.bankV; ac.bankV += a * dt; ac.bank += ac.bankV * dt;
    if (lnav && ac.t < 40) { minBank = Math.min(minBank, ac.bank); maxBank = Math.max(maxBank, ac.bank); }
    if (trace && i % 10 === 0) { tr.push(`t${ac.t.toFixed(0)} xtk ${o.xtk.toFixed(2)} dtk ${o.dtkTrue.toFixed(0)} cmd ${o.bank.toFixed(1)} bank ${ac.bank.toFixed(1)} hdg ${ac.hdg.toFixed(0)}`); }
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * D2R) / v / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * D2R); ac.lon += d * Math.sin(ac.hdg * D2R) / Math.cos(ac.lat * D2R);
    if (i % 50 === 0) { await p.calculate(Math.max(0, p.activeLateralLeg - 1)); }
  }
  return { x0, minBank, maxBank, dip: bank0 - minBank, tr, reOk, nLegs };
}

(async () => {
  if (process.env.OLD) { (Fms as any).directCourse = (_p: unknown, trk: number): number => trk; console.log('OLD: DF course = present track'); }
  if (process.env.ONE) { const [h, r] = process.env.ONE.split(',').map(Number); TRACE = true; const x = await fly(h, r); console.log(x); return; }
  if (process.env.TURN) { const [b, g, r, d, ip, re] = process.env.TURN.split(",").map(Number); const x = await flyTurn(b, g, r, d, 3, true, !!ip, !!re); console.log(x.tr.join('\n')); console.log({ x0: x.x0, minBank: x.minBank, dip: x.dip }); return; }
  const res: Res[] = [];
  for (const rel of [0, 30, -30, 60, -60]) {
    for (let h = 0; h < 360; h += 30) { res.push(await fly(h, rel)); }
  }
  let worstTurn = 0, worstRel = 0, notEst = 0, worstT = 0;
  for (const r of res) {
    // v0.65: within 0.05 NM of the fix its bearing off the course means nothing - sequenced AT the fix (a 5 deg fly-by has ~no lead
    // with the half-time turn anticipation of Guidance.ANT_RATE)
    if (r.seqAt < 0.05) { r.seqRel = Math.min(r.seqRel, 90); }
    const bad = Math.abs(r.turn) > 225 || !r.est || !(r.seqRel <= 100);
    if (bad || process.env.ALL) {
      console.log(`hdg ${String(r.hdg).padStart(3)} rel ${String(r.rel).padStart(3)}: closest ${r.closest.toFixed(2)} seq at ${r.seqAt.toFixed(2)} NM (fix ${r.seqRel.toFixed(0)} deg off the course), turn ${r.turn.toFixed(0)} deg ${r.est ? 'est' : 'NOT est'} ${r.t.toFixed(0)}s${bad ? '  <<' : ''}`);
    }
    worstTurn = Math.max(worstTurn, Math.abs(r.turn)); worstRel = Math.max(worstRel, isFinite(r.seqRel) ? r.seqRel : 999); worstT = Math.max(worstT, r.t); if (!r.est) { notEst++; }
  }
  // the next leg joined the short way: at most 180 deg of heading change plus the intercept angle
  check('direct-to 1.3 NM / 245 kt: next leg established in every case', notEst === 0, `${notEst} of ${res.length} not established, slowest ${worstT.toFixed(0)} s`);
  check('direct-to 1.3 NM / 245 kt: next leg joined the short way (< 225 deg of turn)', worstTurn < 225, `worst ${worstTurn.toFixed(0)} deg`);
  check('direct-to 1.3 NM / 245 kt: sequenced no later than abeam the fix (FMZ 7-4; fix <= 100 deg off the direct course)', worstRel <= 100, `worst ${worstRel.toFixed(0)} deg`);
  // v0.71 KDAB 18:14 handoff: direct-to in HDG at 27 deg, LNAV 3 s later (the FGC asks the FMS to re-anchor it: Fms.reanchorDirect)
  {
    const base = await flyTurn(27, 228, -109, 11, 3, false, false, false, false), fix = await flyTurn(27, 228, -109, 11, 3, false, false, true);
    const pb = Fms.planBank(228);
    check('v0.71 D-> in a 27 deg HDG turn at 228 kt, LNAV 3 s later: re-anchored, the bank settles from 27 to the planned turn without a dip',
      fix.reOk && fix.minBank > pb - 3.5 && fix.minBank > base.minBank, `planned ${pb.toFixed(1)}, min ${fix.minBank.toFixed(1)} (without the re-anchor / lead ${base.minBank.toFixed(1)})`);
    const b175 = await flyTurn(27, 175, -150, 10, 3, false, false, true);
    check('v0.71 same at 175 kt (bank table 20.4 deg): the dip roughly halved (was 27 -> 9 deg)', b175.reOk && b175.minBank > 15, `min ${b175.minBank.toFixed(1)}`);
    const late = await flyTurn(27, 228, -109, 11, 35, false, false, true);
    check('v0.71 LNAV engaged 35 s after the direct-to: not re-anchored (the D-> path stands)', !late.reOk);
    check('v0.71 re-anchor: one new IF / DF pair (the old IF kept as history)', fix.nLegs.length === 2 && fix.nLegs[1] === fix.nLegs[0] + 1, fix.nLegs.join(' -> '));
  }
  void LegType;
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
