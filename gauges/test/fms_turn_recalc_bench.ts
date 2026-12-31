// v0.71b bench: the periodic recalculation (FmsInstrument, every 3 s) rebuilt the leg-to-leg turn being flown from the present ground
// speed - KDAB 2026-10-16 22:16:23 - 22:17:02, the turn onto the DME arc while decelerating 199 -> 191 kt: LNAV's roll command dipped
// 8 - 15 deg every 3.3 s ('LNAV hunts a little bit on the transition to the DME arc').  Now the recalculation waits while LNAV is in a
// turn (Fms.lnavTurning).  Plant as fms_hold_bench.  Also: the KDAB missed approach (CA then a climbing right turn, DF): the sequenced
// CA must keep its path while the aircraft climbs past its altitude (AltLegPatch) - 22:25:46 the turn vector moved, DTK 154 -> 202.
//   node fms_build.mjs fms_turn_recalc_bench.ts /tmp/claude-0/b/fms_turn_recalc_bench.js && node /tmp/claude-0/b/fms_turn_recalc_bench.js
import './sim_shim';
import { EventBus, GeoPoint, LegType } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { ALT_LEG_PATCH } from '../ts/src/fms/core/AltLegPatch';
import { FixtureNav, W } from './fms_fixture';
import { bankLead } from '../ts/src/shared/BankLead';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const D2R = Math.PI / 180, NM = 1 / 3440.065, WN = 0.45, ZETA = 0.6;

type Plant = { ac: { lat: number; lon: number; hdg: number; bank: number; t: number; trk: number; gs: number; tas: number; alt: number; vs: number }; host: FmsHost };
function plant(lat: number, lon: number, hdg: number, tas: number, alt = 3000): Plant {
  const ac = { lat, lon, hdg, bank: 0, t: 0, trk: hdg, gs: tas, tas, alt, vs: 0 };
  const host: FmsHost = {
    utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.trk, magvar: () => 0, altFt: () => ac.alt,
    onGround: () => false, ias: () => ac.tas, tas: () => ac.tas, vs: () => ac.vs, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
  };
  return { ac, host };
}

/** fly with the periodic recalculation every 3 s - 'old': always from the leg before the active one; 'new': not while LNAV turns */
async function fly(fms: Fms, g: Guidance, P: Plant, secs: number, policy: 'old' | 'new', each: (o: any) => void, tas?: (t: number) => number, vs?: (t: number) => number): Promise<void> {
  const ac = P.ac, dt = 0.5; let lnBank = 0, bRate = 0, last = fms.plan.activeLateralLeg, lastCalc = 0;
  for (let i = 0; i < secs / dt; i++) {
    ac.t += dt; if (tas) { ac.tas = tas(ac.t); } if (vs) { ac.vs = vs(ac.t); ac.alt += ac.vs * dt / 60; }
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    fms.lnavSuspended = o.suspended; fms.lnavTrack = { legIdx: o.legIdx, vecIdx: o.vecIdx, mode: o.transMode };
    if (o.valid) {
      const lim = 30, want = Math.max(-lim, Math.min(lim, o.bank)), prev = lnBank;
      lnBank += Math.max(-3 * dt, Math.min(3 * dt, want - lnBank));
      const ref = Math.max(-27, Math.min(27, bankLead(lnBank, prev, dt, ac.bank, lim)));
      const n = 10, h = dt / n;
      for (let k = 0; k < n; k++) { const acc = WN * WN * (ref - ac.bank) - 2 * ZETA * WN * bRate; bRate += acc * h; ac.bank += bRate * h; }
    }
    const rate = 9.80665 * Math.tan(ac.bank * D2R) / (ac.tas * 0.514444) / D2R;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360; ac.trk = ac.hdg; ac.gs = ac.tas;
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.trk * D2R); ac.lon += d * Math.sin(ac.trk * D2R) / Math.cos(ac.lat * D2R);
    const act = fms.plan.activeLateralLeg; if (act !== last) { fms.onActiveLegChanged(last, act); last = act; }
    if (ac.t - lastCalc >= 3 && !(policy === 'new' && fms.lnavTurning(o.suspended))) { lastCalc = ac.t; await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    each(o);
  }
}

(async () => {
  // 1. a 100 deg fly-by turn decelerating 199 -> 185 kt (0.25 kt/s), as the turn onto the KDAB DME arc
  for (const policy of ['old', 'new'] as const) {
    const FIX = new GeoPoint(29.20, -81.20), P0 = FIX.offset(86, -30 * NM, new GeoPoint(0, 0)), P2 = FIX.offset(186, 20 * NM, new GeoPoint(0, 0));
    const start = FIX.offset(86, -8 * NM, new GeoPoint(0, 0));
    const P = plant(start.lat, start.lon, 86, 199);
    const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
    const fms = new Fms(bus, new FixtureNav(), P.host, 'trc_' + policy); fms.posInit = true;
    await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
    let at = 1; for (const p of [P0, FIX, P2]) { fms.insertPoint(p.lat, p.lon, at++, '*LL'); }
    await fms.plan.calculate(0); fms.plan.setLateralLeg(2); fms.plan.setCalculatingLeg(2); await fms.plan.calculate(0); await sleep(30);
    const g = new Guidance(bus, fms.planner, P.host); g.maxBank = 30;
    let prevCmd = NaN, maxStep = 0, dips = 0, inTurn = false, peak = 0;
    await fly(fms, g, P, 260, policy, (o) => {
      const turning = o.transMode === 1 || o.transMode === 2;
      if (turning && o.valid) {
        const c = Math.abs(o.bank);
        if (!isNaN(prevCmd) && inTurn) { maxStep = Math.max(maxStep, Math.abs(c - prevCmd)); }
        if (c > peak) { peak = c; } else if (peak - c > 5 && c > 8) { dips++; peak = c; }
        prevCmd = c; inTurn = true;
      } else { inTurn = false; prevCmd = NaN; peak = 0; }
    }, (t) => Math.max(185, 199 - 0.25 * t));
    console.log(`${policy}: largest roll-command step in the turn ${maxStep.toFixed(1)} deg, dips ${dips}`);
    if (policy === 'old') { check('reproduces: the periodic recalculation dents the roll command in the decelerating turn (old policy)', maxStep > 4 || dips > 0, `step ${maxStep.toFixed(1)}, dips ${dips}`); }
    else { check('v0.71b: no recalculation while turning - the roll command steady through the turn', maxStep < 3 && dips === 0, `step ${maxStep.toFixed(1)}, dips ${dips}`); }
  }
  // 2. the missed approach of the fixture ILS 30 (CA 300 to 3,000 ft, then DF XYZ).  KDAB: the CA was sequenced at 801 ft (its end
  //    predicted from the 4,300 fpm GA climb), and the active leg's turn moved under the aircraft later in the climb (22:25:46, DTK
  //    154 -> 202).  The mechanism: after the sequence the recalculation from the leg before the active one sized the CA again from
  //    its start with (3,000 ft - plane altitude) left to climb - its end crept back and snapped to 0.1 NM once the aircraft was above
  //    it, and the CA -> DF transition was rebuilt from that end.  Check: the sequenced CA's end and the DF's flown vectors stay put
  //    while the aircraft climbs from 1,500 to 3,600 ft (patched), and move without the patch.
  for (const on of [false, true]) {
    ALT_LEG_PATCH.on = on; const fr0 = ALT_LEG_PATCH.frozen;
    const rw = new GeoPoint(45.95, -91.0);
    const P = plant(rw.lat, rw.lon, 300, 140, 1150);
    const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
    const fms = new Fms(bus, new FixtureNav(), P.host, 'ca_' + on); fms.posInit = true;
    await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
    fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(50);
    await fms.plan.calculate(0);
    let rwi = -1; for (let k = 0; k < fms.plan.length; k++) { if (fms.plan.getLeg(k).name === 'RW30') { rwi = k; break; } }
    fms.plan.setLateralLeg(rwi); fms.plan.setCalculatingLeg(rwi); await fms.plan.calculate(0);
    fms.activateMissed(); await fms.plan.calculate(0); await sleep(30);
    const caIdx = fms.plan.activeLateralLeg;
    fms.replaceLeg(caIdx + 1, { type: LegType.TF }); await fms.plan.calculate(0);   // a TF after the CA (rebuilt from the CA's end each time, as KDAB's leg)
    const ca = fms.plan.getLeg(caIdx), df = fms.plan.getLeg(caIdx + 1);
    // climbing fast: the CA's predicted end comes early; sequenced there (as LNAV did)
    P.ac.alt = 1500; P.ac.vs = 4300; await fms.plan.calculate(Math.max(0, caIdx - 1));
    fms.plan.setLateralLeg(caIdx + 1); fms.plan.setCalculatingLeg(caIdx + 1); await fms.plan.calculate(caIdx);
    const end0 = { lat: ca.calculated!.endLat!, lon: ca.calculated!.endLon! };
    const sig = (): string => (df.calculated ? [...df.calculated.flightPath, ...df.calculated.ingressToEgress].map(v => [v.startLat, v.startLon, v.endLat, v.endLon].map(x => x.toFixed(5)).join(',')).join(';') : '');
    const sig0 = sig(); let moved = 0, dfChanged = 0;
    for (let alt = 1500; alt <= 3600; alt += 150) {                       // the periodic recalculation as the aircraft climbs at 900 fpm
      P.ac.alt = alt; P.ac.vs = 900; await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1));
      moved = Math.max(moved, new GeoPoint(end0.lat, end0.lon).distance(ca.calculated!.endLat!, ca.calculated!.endLon!) / NM);
      if (sig() !== sig0) { dfChanged++; }
    }
    const fr = ALT_LEG_PATCH.frozen - fr0;
    console.log(`AltLegPatch ${on ? 'on' : 'off'}: CA (type ${ca.leg.type}) end moved ${moved.toFixed(2)} NM after its sequence; the next leg's path changed on ${dfChanged} of 15 recalculations; frozen ${fr}`);
    if (!on) { check('reproduces: the sequenced CA end creeps back / snaps as the aircraft climbs, the next leg path is rebuilt (patch off)', moved > 0.3 && dfChanged > 0, `${moved.toFixed(2)} NM, ${dfChanged}`); }
    else { check('v0.71b: the sequenced CA keeps its end, the next leg path is not rebuilt under the aircraft', moved < 0.01 && dfChanged === 0 && fr > 0, `${moved.toFixed(3)} NM, ${dfChanged}, frozen ${fr}`); }
  }
  ALT_LEG_PATCH.on = true;
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
