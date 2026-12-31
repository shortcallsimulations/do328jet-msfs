// v0.35 RF bench (2026-10-09, after the KGUC RNAV 24 test): fly the fixture STAR RFS1 at KRFT - TF, RF left r 6.72, RF left r 4.50
// with a 4 deg near-tangent junction (as HELUP / ROMLY), TF - at 280 kt ground speed with the SDK LNAV + roll steering, the FGC's
// 3 deg/s rate limit, the bank limit of Appr (30 deg on RF legs) and the sim's bank hold as fitted from the flight log (2nd order,
// wn 0.45 rad/s, zeta 0.6), with / without the RF junction patch (fms/core/RfPatch.ts) and the bank-reference lead (shared/BankLead.ts).
//   node fms_build.mjs fms_rf_bench.ts fms_rf_bench.js && node fms_rf_bench.js
import './sim_shim';
import { EventBus, LegType } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { RF_PATCH } from '../ts/src/fms/core/RfPatch';
import { bankLead } from '../ts/src/shared/BankLead';
import { FixtureNav } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const WN = 0.45, ZETA = 0.6;

async function fly(patch: boolean, lead: boolean): Promise<{ maxXtk: number; rfXtk: number; wrongWay: number; seq: string; legs: string }> {
  RF_PATCH.on = patch;
  // start 4 NM before RFA on the 070 inbound course
  const ac = { lat: 39.894754 - 4 / 60 * Math.cos(70 * Math.PI / 180), lon: -99.949995 - 4 / 60 * Math.sin(70 * Math.PI / 180) / Math.cos(39.9 * Math.PI / 180),
    hdg: 70, bank: 0, bankV: 0, gs: 280, alt: 12000, t: 0 };
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
    onGround: () => false, ias: () => 220, tas: () => ac.gs, vs: () => 0, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
  };
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KRFT');
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: -1, apprTrans: -1 });
  await sleep(50);
  const p = fms.plan; let ia = -1;
  for (let i = 0; i < p.length; i++) { if (p.getLeg(i).name === 'RFA') { ia = i; } }
  p.setLateralLeg(ia); p.setCalculatingLeg(ia); await p.calculate(0);
  const legs = []; for (let i = ia; i < p.length; i++) { const l = p.getLeg(i); legs.push(`${l.name}:${LegType[l.leg.type]}`); }
  const g = new Guidance(bus, fms.planner, host);
  const dt = 0.1; let ln = 0, lastAct = -1, maxXtk = 0, rfXtk = 0, wrongWay = 0; const seq: string[] = [];
  for (let i = 0; i < 400 / dt; i++) {
    ac.t += dt; const now = ac.t * 1000; (globalThis as any).__APPTIME = now;
    const o = g.update(now);
    const act = p.activeLateralLeg, l = p.tryGetLeg(act);
    if (act !== lastAct) { seq.push(`${Math.round(ac.t)}s:${l ? l.name : '?'}`); lastAct = act; }
    const rf = !!l && l.leg.type === LegType.RF, lim = rf ? 30 : 25;
    g.maxBank = lim;
    if (o.valid) {
      const want = Math.max(-lim, Math.min(lim, o.bank)), prev = ln;
      ln += Math.max(-3 * dt, Math.min(3 * dt, want - ln));
      const ref = lead ? bankLead(ln, prev, dt, ac.bank, lim) : ln;
      const a = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * ac.bankV; ac.bankV += a * dt; ac.bank += ac.bankV * dt;
      if (ac.t > 15) { maxXtk = Math.max(maxXtk, Math.abs(o.xtk)); }
      if (rf) { rfXtk = Math.max(rfXtk, Math.abs(o.xtk)); if (o.bank < -3) { wrongWay = Math.max(wrongWay, -o.bank); } }
    }
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    if (i % 50 === 0) { await p.calculate(Math.max(0, p.activeLateralLeg - 1)); }
    if (l && l.name === 'RFD' && o.legRemain < 0.5) { break; }
    if (o.suspended) { break; }
  }
  return { maxXtk, rfXtk, wrongWay, seq: seq.join(' '), legs: legs.join(' ') };
}

(async () => {
  const a = await fly(false, false), b = await fly(true, false), c = await fly(true, true);
  console.log('legs:', c.legs);
  console.log('SDK junction, no lead:  RF xtk %s NM, max wrong-way (right) bank command %s deg  %s', a.rfXtk.toFixed(3), a.wrongWay.toFixed(1), a.seq);
  console.log('RF patch, no lead:      RF xtk %s NM, wrong-way %s deg  %s', b.rfXtk.toFixed(3), b.wrongWay.toFixed(1), b.seq);
  console.log('RF patch + bank lead:   RF xtk %s NM, wrong-way %s deg  %s', c.rfXtk.toFixed(3), c.wrongWay.toFixed(1), c.seq);
  check('legs flown to RFD (RFA RFB RFC RFD sequenced)', /RFB.*RFC.*RFD/.test(c.seq), c.seq);
  check('RF patch: no wrong-way (right) bank on the left arcs', b.wrongWay < 3 && c.wrongWay < 3, `${b.wrongWay.toFixed(1)} / ${c.wrongWay.toFixed(1)} deg`);
  check('RF patch + lead: RF cross-track within half RNP 0.3 (0.15 NM)', c.rfXtk < 0.15, c.rfXtk.toFixed(3) + ' NM');
  check('RF patch + lead no worse than the SDK junction without lead', c.rfXtk <= a.rfXtk + 0.01, `${c.rfXtk.toFixed(3)} vs ${a.rfXtk.toFixed(3)}`);
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
