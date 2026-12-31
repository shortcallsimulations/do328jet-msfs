// LNAV turn study (route test 2026-10-13: 'turns hold half bank for a few seconds then go to full bank'): fixture route at 286 kt GS,
// plan recalculated every 3 s as in FmsInstrument; prints the FMS bank command and the toy aircraft's bank round each leg change.
//   node fms_build.mjs lnav_turn_study.ts lnav_turn_study.js && node lnav_turn_study.js [gs] [recalcSec] - - - [q = metric only] - [anticipation rate]
import './sim_shim';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { FixtureNav, KAAA } from './fms_fixture';
const GS = +(process.argv[2] || 286), RC = +(process.argv[3] || 3);
if (process.argv[9]) { Guidance.ANT_RATE = +process.argv[9]; }
let maxX = 0, sumX2 = 0, nX = 0;
const ac = { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 180, alt: 300, vs: 2000, t: 0 };
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => false, ias: () => 200, tas: () => ac.gs, vs: () => ac.vs, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
};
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
  const g = new Guidance(bus, fms.planner, host);
  const dt = 0.5; let lastAct = -1; const log: string[] = [];
  for (let i = 0; i < 2400; i++) {
    ac.t += dt; ac.gs = Math.min(GS, ac.gs + 2 * dt);
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    const act = fms.plan.activeLateralLeg;
    if (act !== lastAct) { log.push(`${ac.t.toFixed(1)} SEQ -> ${fms.plan.getLeg(act).name}`); lastAct = act; }
    if (o.valid && ac.t > 20) { maxX = Math.max(maxX, Math.abs(o.xtk)); sumX2 += o.xtk * o.xtk; nX++; }
    if (o.valid) { const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db; }
    const sc = g.lnav.steerCommand.get() as any; const rr = Math.min(sc.trackRadius, Math.PI - sc.trackRadius); const Rm = rr * 6378137;
    log.push(`${ac.t.toFixed(1)} R=${sc.trackRadius === Math.PI / 2 ? 'GC' : (Rm / 1852).toFixed(2) + 'NM'} cmd=${o.bank.toFixed(1)} bank=${ac.bank.toFixed(1)} hdg=${ac.hdg.toFixed(1)} cts=${o.courseToSteer.toFixed(1)} dtk=${o.dtkTrue.toFixed(1)} xtk=${o.xtk.toFixed(3)} rem=${o.legRemain.toFixed(2)}`);
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    ac.alt = Math.min(25000, ac.alt + ac.vs * dt / 60);
    if (i % Math.max(1, Math.round(RC / dt)) === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    if (o.suspended) { break; }
  }
  console.log(`METRIC maxXtk=${maxX.toFixed(3)} NM rms=${Math.sqrt(sumX2 / Math.max(1, nX)).toFixed(3)} NM`);
  if (process.argv[7] === 'q') { return; }
  // print +-40 s around each SEQ
  const seqIdx = log.map((l, k) => l.includes('SEQ') ? k : -1).filter(k => k >= 0);
  for (const k of seqIdx.slice(1, 6)) { console.log('-----'); for (let j = Math.max(0, k - 70); j < Math.min(log.length, k + 50); j += 2) { console.log(log[j]); } }
})();
