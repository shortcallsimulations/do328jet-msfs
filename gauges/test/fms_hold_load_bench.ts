// v0.70 bench: a new approach loaded while flying the missed-approach hold (KDAB 2026-10-14 19:55, the author: 'loading another approach while
// in the hold seemed to work on screen but really threw off the LNAV' - recording: a 270 deg turn, 2.3 NM off, then a reversal).
// Fms.activateArrival re-creates the kept missed-approach legs; Fms.HOLD_CARRY keeps the hold's racetrack and puts LNAV back on it.
// Toy chain as fms_hold_bench (Guidance + steerLnav rate limit + bankLead + the fitted sim bank hold).
//   node fms_build.mjs fms_hold_load_bench.ts /tmp/claude-0/b/fms_hold_load_bench.js && node /tmp/claude-0/b/fms_hold_load_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { FixtureNav } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const D2R = Math.PI / 180, WN = 0.45, ZETA = 0.6, TAS = 200;
type Res = { loaded: boolean; vecAtLoad: number; maxXtkAfter: number; maxXtkBefore: number; ingressAfter: boolean; holdAfter: boolean; legs: string };

async function run(id: string, carry: boolean, loadOn: number): Promise<Res> {
  Fms.HOLD_CARRY = carry;
  const ac = { lat: 0, lon: 0, hdg: 0, bank: 0, t: 0 };
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => TAS, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => 3000,
    onGround: () => false, ias: () => 190, tas: () => TAS, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host, id); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(50);
  await fms.plan.calculate(0); await sleep(30);
  const p = fms.plan; let hi = -1;
  for (let i = 0; i < p.length; i++) { if (Fms.isHoldLeg(p.getLeg(i))) { hi = i; } }
  const df = hi - 1;                                                      // DF XYZ, then HM XYZ
  fms.missedActive = true; p.setLateralLeg(df); p.setCalculatingLeg(df); await p.calculate(0); await sleep(30);
  const v0 = p.getLeg(df).calculated!.flightPath[0];
  ac.lat = v0.startLat; ac.lon = v0.startLon;
  { const y = Math.sin((v0.endLon - v0.startLon) * D2R) * Math.cos(v0.endLat * D2R), x = Math.cos(v0.startLat * D2R) * Math.sin(v0.endLat * D2R) - Math.sin(v0.startLat * D2R) * Math.cos(v0.endLat * D2R) * Math.cos((v0.endLon - v0.startLon) * D2R); ac.hdg = (Math.atan2(y, x) / D2R + 360) % 360; }
  const g = new Guidance(bus, fms.planner, host); g.maxBank = 30;
  const dt = 0.5; let lnBank = 0, bRate = 0, last = p.activeLateralLeg, loaded = false, vecAtLoad = -1, maxXtkAfter = 0, maxXtkBefore = 0, ingressAfter = false, holdAfter = true;
  let holdT = -1, dbgN = 0;
  for (let i = 0; i < 1600 / dt; i++) {
    ac.t += dt; (globalThis as any).__APPTIME = ac.t * 1000;
    if (fms.lnavRestore) { if (g.restore(fms.lnavRestore) || p.activeLateralLeg !== fms.lnavRestore.legIdx) { fms.lnavRestore = null; } }   // as FmsInstrument
    const o = g.update(ac.t * 1000);
    fms.lnavSuspended = o.suspended; fms.lnavTrack = { legIdx: o.legIdx, vecIdx: o.vecIdx, mode: o.transMode };
    if (o.valid) {
      const want = Math.max(-30, Math.min(30, o.bank)), prev = lnBank;
      lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
      const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, 30)));
      const n = 10, h = dt / n;
      for (let k = 0; k < n; k++) { const acc = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * bRate; bRate += acc * h; ac.bank += bRate * h; }
    }
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (TAS * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = TAS * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * D2R); ac.lon += d * Math.sin(ac.hdg * D2R) / Math.cos(ac.lat * D2R);
    const act = p.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; }
    if (i % 6 === 0) { await p.calculate(Math.max(0, p.activeLateralLeg - 1)); }
    if (fms.inHold() && o.suspended && holdT < 0) { holdT = ac.t; }
    // established in the hold (2 laps), on the outbound leg (vector 1): load the approach again
    if (!loaded && holdT > 0 && ac.t - holdT > 400 && o.transMode === 0 && o.vecIdx === loadOn) {
      loaded = true; vecAtLoad = o.vecIdx;
      fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(20); await p.calculate(Math.max(0, p.activeLateralLeg - 1)); await sleep(20);
      continue;
    }
    if (holdT > 0 && ac.t - holdT > 300 && !loaded) { maxXtkBefore = Math.max(maxXtkBefore, Math.abs(o.xtk)); }
    if (loaded && process.env.DBG === id && Math.round(ac.t * 2) % 4 === 0 && dbgN++ < 400) { console.log(`  t ${ac.t.toFixed(0)} leg ${o.legIdx}/${p.activeLateralLeg} vec ${o.vecIdx} mode ${o.transMode} susp ${o.suspended} xtk ${o.xtk.toFixed(2)} bank ${ac.bank.toFixed(0)} hdg ${ac.hdg.toFixed(0)} restore ${!!fms.lnavRestore}`); }
    if (loaded) {
      maxXtkAfter = Math.max(maxXtkAfter, Math.abs(o.xtk));
      if (o.transMode === 1) { ingressAfter = true; }
      if (!fms.inHold()) { holdAfter = false; }
    }
  }
  const legs = fms.rows().map(r => r.ident).join(' ');
  return { loaded, vecAtLoad, maxXtkAfter, maxXtkBefore, ingressAfter, holdAfter, legs };
}

(async () => {
  const f = (r: Res): string => `loaded on vector ${r.vecAtLoad}; |xtk| max ${r.maxXtkBefore.toFixed(2)} NM before, ${r.maxXtkAfter.toFixed(2)} NM after; entry restarted ${r.ingressAfter}; still holding ${r.holdAfter}`;
  for (const v of [0, 1, 2, 3]) {
    const a = await run(`hl_off_${v}`, false, v);
    if (v === 2) { console.log(`info v0.65 behaviour, loaded in the inbound turn (the restarted entry happens to fit there) - ${f(a)}`); }
    else { check(`v0.65 behaviour, approach loaded on hold vector ${v}: LNAV restarts the entry (reproduces the flight)`, a.loaded && (a.ingressAfter || a.maxXtkAfter > 0.5), f(a)); }
    const b = await run(`hl_on_${v}`, true, v);
    check(`v0.70 HOLD_CARRY, approach loaded on hold vector ${v}: LNAV stays on the racetrack`, b.loaded && !b.ingressAfter && b.maxXtkAfter < 0.2 && b.holdAfter, f(b));
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
