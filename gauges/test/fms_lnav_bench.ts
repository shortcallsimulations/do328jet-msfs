// LNAV bench: fly the fixture route with the SDK LNAV computer + roll steering on a toy aircraft (bank-rate limited, coordinated turns).
//   node fms_build.mjs fms_lnav_bench.ts fms_lnav_bench.js && node fms_lnav_bench.js
import './sim_shim';
import { BitFlags, EventBus, LegDefinitionFlags, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { FixtureNav, KAAA } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 250, alt: 300, vs: 2000, t: 0 };
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => false, ias: () => 200, tas: () => ac.gs, vs: () => ac.vs, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
  await fms.insertAirway('J1', 'XYZ', fms.viaToIndex());
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  await sleep(100);
  console.log(fms.rows().map(r => r.ident).join(' '));
  const g = new Guidance(bus, fms.planner, host);
  const dt = 0.5; let maxXtk = 0, lastAct = -1; const seq: string[] = []; let t0 = 0;
  for (let i = 0; i < 2400 * 2; i++) {
    ac.t += dt;
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    const act = fms.plan.activeLateralLeg;
    if (act !== lastAct) { seq.push(`${(ac.t / 60).toFixed(1)}m:${fms.plan.getLeg(act).name}`); lastAct = act; t0 = ac.t; }
    if (o.valid) {
      const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db;
      if (ac.t - t0 > 60) { maxXtk = Math.max(maxXtk, Math.abs(o.xtk)); }
    }
    // coordinated turn: positive bank = left
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60;                                                  // degrees of arc
    ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    ac.alt = Math.min(15000, ac.alt + ac.vs * dt / 60);
    if (i % 20 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    if (o.suspended) { break; }
  }
  console.log(seq.join(' '));
  const names = seq.map(s => s.split(':')[1]);
  check('sequenced to the runway', names.indexOf('RW30') >= 0, names.join(' '));
  check('xtk small on legs', maxXtk < 0.6, maxXtk.toFixed(2) + ' NM');
  // missed approach: activate -> continues on the missed legs
  fms.activateMissed(); await sleep(30);
  for (let i = 0; i < 600; i++) { ac.t += dt; (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000); const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db;
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI; ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60; ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    if (i % 20 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); } }
  const actName = fms.plan.getLeg(fms.plan.activeLateralLeg).name;
  check('missed approach flying', /XYZ|\*ALT/.test(actName || ''), actName);
  check('missed approach: LNAV not suspended (v0.34)', !g.out.suspended, String(g.out.suspended));
  // v0.65 (route test 2026-10-13): a new approach selected while the missed approach is flown keeps the missed legs (from the FROM leg,
  // hold included), then a DISCONTINUITY, then the new approach; the active leg stays the one being flown
  {
    const p = fms.plan, actLeg = p.getLeg(p.activeLateralLeg), actName0 = actLeg.name, actType0 = actLeg.leg.type;
    const rest0: string[] = []; for (let i = p.activeLateralLeg; i < p.length; i++) { const l = p.getLeg(i); if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { rest0.push(l.name || ''); } }
    fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(30); await p.calculate(0);
    const a = p.activeLateralLeg, now = p.getLeg(a);
    const names: string[] = []; for (let i = a; i < p.length; i++) { const l = p.getLeg(i); names.push(Fms.isDisc(l) ? '(DISC)' : (l.name || '?')); }
    const di = names.indexOf('(DISC)');
    check('new approach during the missed: still on the missed leg being flown', now.name === actName0 && now.leg.type === actType0, `${actName0} -> ${now.name}`);
    check('  ... the rest of the missed approach kept, then a DISCONTINUITY, then the new approach', di === rest0.length && names.slice(0, di).join(' ') === rest0.join(' ') && names.length > di + 2 && !fms.missedActive,
      names.join(' '));
  }
  // v0.34: a suspend left over (MAP / hold) must not survive a direct-to - the fix is sequenced, not overflown (second FMS, same route)
  {
    const bus2 = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
    Object.assign(ac, { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 250, alt: 3000, vs: 0 });
    const f2 = new Fms(bus2, new FixtureNav(), host);
    await f2.setOrigin('KAAA'); await f2.setDest('KBBB');
    f2.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
    await f2.insertAirway('J1', 'XYZ', f2.viaToIndex());
    f2.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
    await sleep(50);
    const g2 = new Guidance(bus2, f2.planner, host);
    const step = async (i: number): Promise<{ suspended: boolean }> => { ac.t += dt; (globalThis as any).__APPTIME = ac.t * 1000; const o = g2.update(ac.t * 1000);
      if (o.valid) { const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db; }
      const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI; ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
      const d = ac.gs * dt / 3600 / 60; ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
      if (i % 20 === 0) { await f2.plan.calculate(Math.max(0, f2.plan.activeLateralLeg - 1)); } return o; };
    for (let i = 0; i < 240; i++) { await step(i); }
    bus2.getPublisher<Record<string, boolean>>().pub('suspend_sequencing', true, false); await sleep(10);
    let o = await step(0); check('suspend set for the test', o.suspended);
    const names = [...Array(f2.plan.length).keys()].map(i => f2.plan.getLeg(i).name);
    const ci = names.indexOf('CHARL');
    const err = ci > f2.plan.activeLateralLeg ? f2.directTo(ci) : 'CHARL not ahead'; await sleep(10);
    check('direct-to CHARL accepted', err === null, String(err));
    const dfIdx = f2.plan.activeLateralLeg;
    let passed = false;
    for (let i = 0; i < 2400 && !passed; i++) { o = await step(i); if (f2.plan.activeLateralLeg > dfIdx) { passed = true; } }
    check('direct-to clears the suspend and sequences past the fix (v0.34)', passed, `suspended ${o.suspended}, active ${f2.plan.getLeg(f2.plan.activeLateralLeg).name}`);
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
