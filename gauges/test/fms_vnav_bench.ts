// FMS build 3 VNAV bench: the fixture route KAAA -> KBBB (SID ALPH1 with ALPHA 4000B, J1, STAR XYZ1 with DELTA AT 6000, ILS 30 with
// FAFPT 3000A and RW30 AT 1035) flown by a toy aircraft on the SDK LNAV and a toy FGC that executes the FMS's VNAV submode requests as
// ApLogic does (VFLCH = climb / descend at +-1800 fpm towards the preselector, VASL / VPTH = the FMS vertical speed, VALT = hold the
// target).  Checks the climb cap at ALPHA, the climb resume, cruise / speed phases, TOD, the path descent through the constraints, the
// stop at the preselector, the late descent and the speed command.
//   node fms_build.mjs fms_vnav_bench.ts fms_vnav_bench.js && node fms_vnav_bench.js
import './sim_shim';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance, lnavDistOf } from '../ts/src/fms/core/Guidance';
import { VM, Vnav, VnavIn } from '../ts/src/fms/core/Vnav';
import { FixtureNav, KAAA } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 250, alt: 300, vs: 0, t: 0, gnd: false, ias: 200 };
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => ac.ias, tas: () => ac.gs, vs: () => ac.vs, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
};
const ap = { sel: 15000, vnavOn: false, flchN: 0, vsCmd: 0 };
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const NAMES = ['OFF', 'ARM', 'VFLCH', 'VASL', 'VALT', 'VPTH'];

(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
  await fms.insertAirway('J1', 'XYZ', fms.viaToIndex());
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  await sleep(100);
  const pf = fms.perf;
  pf.tail = 'D-BJET'; pf.initCrz = 15000; pf.crzAlt = 15000; pf.bow = 21000; pf.cargo = 500; pf.pax = 20; pf.confirmed = true;
  check('perf complete', pf.ok());
  const vin: VnavIn = {
    alt: () => ac.alt, vs: () => ac.vs, cas: () => ac.ias, mach: () => 0.4, gs: () => ac.gs, sel: () => ap.sel, selSet: () => true,
    apVert: () => 0, simCap: () => false, lnav: () => true, vnavOn: () => ap.vnavOn, flchN: () => ap.flchN, fmsSrc: () => true,
    gearDown: () => false, flapIdx: () => 0, onGround: () => ac.gnd, ga: () => false, idle: () => false,
  };
  const v = new Vnav(fms, pf, vin); fms.vnav = v;
  const msgs: string[] = []; v.onMessage = (m) => { msgs.push(m); if (process.env.MDBG) { const nc = [...(v as any).ccons, ...(v as any).dcons].filter((x: any) => x.s > 0).sort((a: any, b: any) => a.s - b.s)[0]; console.log(`MSG ${m} t${ac.t} h${Math.round(ac.alt)} vs${Math.round(ac.vs)} ${NAMES[v.mode]} ${v.phase} nc ${nc ? [nc.idx, fms.plan.getLeg(nc.idx).name, nc.s.toFixed(1), nc.lo, nc.hi, (v as any).ccons.indexOf(nc) >= 0 ? "C" : "D"].join(" ") : "-"}`); } };
  const g = new Guidance(bus, fms.planner, host);
  const dt = 0.5; let lastAct = fms.plan.activeLateralLeg;
  const log: string[] = []; let lastMode = -1;
  const ev: Record<string, number> = {};
  let maxVdev = 0, vpthT = 0, deltaAlt = NaN, spdAt8000 = 0, spdDep = 0, crzPhaseT = -1, todSeen = NaN;
  let seqJump = 0, seqJumpMax = 0, vdPrev = NaN, actPrev = -1;    // v0.85c: VDEV step at a leg sequence (KCVG-KCLE 2026-10-19: +2,900..+6,700 ft for one sample)
  let todChainBad = 0, chainSeen = 0;          // v0.68c: no TOD at a segment that carries straight on from the previous one
  for (let i = 0; i < 3600 * 2 / dt && ac.t < 3600; i++) {
    ac.t += dt; const now = ac.t * 1000;
    (globalThis as any).__APPTIME = now; const o = g.update(now);
    fms.lnavDist = lnavDistOf(o, fms.gcToActive());                               // v0.85c: as FmsInstrument (the LNAV computer's leg distance)
    if (o.valid) {
      const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db;
      const vv = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / vv * 180 / Math.PI;
      ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    }
    const d = ac.gs * dt / 3600 / 60;
    ac.lat += d * Math.cos(ac.hdg * Math.PI / 180); ac.lon += d * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    const act = fms.plan.activeLateralLeg;
    if (act !== lastAct) { fms.onActiveLegChanged(lastAct, act); if (act === lastAct + 1) { v.noteSequenced(lastAct, now); } lastAct = act; }
    if (i % 20 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    // the pilot: VNAV on at 400 ft; selector 3000 two minutes before the TOD; MDA 1500 after levelling at 3000
    if (!ap.vnavOn && ac.alt > 400) { ap.vnavOn = true; }
    v.update(now);
    if (ac.t < 60 && !spdDep) { spdDep = v.spd; }
    if (v.mode !== lastMode) { log.push(`${(ac.t / 60).toFixed(1)}m ${NAMES[v.mode]} h${Math.round(ac.alt)} tgt${Math.round(v.tgt)}`); lastMode = v.mode; ev[NAMES[v.mode]] = (ev[NAMES[v.mode]] || 0) + 1; }
    if (v.phase === 'CRZ' && crzPhaseT < 0) { crzPhaseT = ac.t; }
    if (ap.sel === 15000 && v.todS !== null && v.todS > 0 && v.todS < 8 && v.phase === 'CRZ') { ap.sel = 3000; todSeen = v.todS; }
    if (ap.sel === 3000 && v.mode === VM.VALT && Math.abs(ac.alt - 3000) < 30 && ac.t > 600) { ap.sel = 1500; }
    if (Math.abs(ac.alt - 8000) < 50 && ac.vs > 0) { spdAt8000 = v.spd; }
    // toy FGC: execute the submode
    let tv = ac.vs;
    switch (v.mode) {
      case VM.VFLCH: tv = ap.sel > ac.alt ? 1800 : -1800; if (Math.abs(ap.sel - ac.alt) < 20) { tv = 0; } break;
      case VM.VASL: case VM.VPTH: tv = v.vsCmd; break;
      case VM.VALT: tv = Math.max(-1500, Math.min(1500, (v.tgt - ac.alt) * 4)); break;
      default: tv = ac.alt < 400 ? 1500 : 0;
    }
    ac.vs += (tv - ac.vs) * Math.min(1, dt / 2);
    ac.alt += ac.vs * dt / 60;
    if (process.env.VDBG && i % 40 === 0 && ac.t > 900) { console.log(`t${Math.round(ac.t)} h${Math.round(ac.alt)} vs${Math.round(ac.vs)} ${NAMES[v.mode]} vdev${Math.round(v.vdev)} vsp${Math.round(v.vsPath)} cmd${v.vsCmd} tgt${Math.round(v.tgt)} seg${v.inSeg ? [v.inSeg.s0, v.inSeg.s1, v.inSeg.h1, v.inSeg.ang].map(x => x.toFixed(1)).join(',') : '-'} segs${v.segs.map(x => [x.s0, x.s1, x.h0, x.h1].map(y => y.toFixed(0)).join('/')).join(' ')}`); }
    if (v.mode === VM.VPTH) { vpthT += dt; if (v.inSeg) { maxVdev = Math.max(maxVdev, Math.abs(v.vdev)); } }
    if (v.mode === VM.VPTH && isFinite(vdPrev) && act !== actPrev) { const j = Math.abs(v.vdev - vdPrev); seqJumpMax = Math.max(seqJumpMax, j); if (j > 300) { seqJump++; } }
    if (v.mode === VM.VPTH && isFinite(vdPrev) && act === actPrev) { const j = Math.abs(v.vdev - vdPrev); if (j > 300) { seqJump++; seqJumpMax = Math.max(seqJumpMax, j); } }
    vdPrev = v.mode === VM.VPTH ? v.vdev : NaN; actPrev = act;
    if (v.segs.some((sg, k) => k > 0 && sg.s0 <= v.segs[k - 1].s1 + 0.1)) { chainSeen++; }
    if (v.todS !== null && v.todS > 0) { const k = v.segs.findIndex(sg => Math.abs(sg.s0 - (v.todS as number)) < 1e-6); if (k > 0 && v.segs[k].s0 <= v.segs[k - 1].s1 + 0.1) { todChainBad++; } }
    const dl = fms.rows().find(r => r.ident === 'DELTA');
    if (dl && dl.isFrom && isNaN(deltaAlt)) { deltaAlt = ac.alt; }
    if (o.suspended) { break; }
    if (ap.sel === 1500 && v.mode === VM.VALT && Math.abs(ac.alt - 1500) < 30) { break; }
  }
  console.log(log.join('\n'));
  console.log('messages:', msgs.join(' | '));
  check('departure speed 160 near the airport', spdDep === 160, String(spdDep));
  check('climb speed below 10 000 = 210 (CLIMB 210/.56, under the 250 limit)', spdAt8000 === 210, String(spdAt8000));
  check('VALT at the ALPHA cap 4000B', log.some(l => / VALT h(39|40)\d\d tgt4000/.test(l)), '');
  check('climb resumed after ALPHA (VFLCH again)', (ev.VFLCH || 0) >= 2, String(ev.VFLCH));
  check('cruise phase reached at 15000', crzPhaseT > 0, String(crzPhaseT));
  check('TOD computed ahead', isFinite(todSeen), String(todSeen));
  check('v0.68c: no TOD drawn where the path carries straight on (chained descent segments)', chainSeen > 0 && todChainBad === 0, `chained frames ${chainSeen}, TOD at a chain joint ${todChainBad}`);
  check('VPTH flown', vpthT > 120, `${vpthT} s`);
  // v0.65: VPTH command rate-limited (300 fpm/s, up to 600 above the path) - the late re-capture from level at 3000 overshoots more than
  // the old V/S step did (298 ft); limit 400 ft
  check('path tracked (|VDEV| < 400 ft in VPTH, incl. the late-descent re-capture)', maxVdev < 400, `${Math.round(maxVdev)} ft`);
  check('v0.85c: no VDEV step > 300 ft between two samples in VPTH (leg sequences included)', seqJump === 0, `steps ${seqJump}, max ${Math.round(seqJumpMax)} ft`);
  check('DELTA crossed near 6000 (AT)', Math.abs(deltaAlt - 6000) < 350, String(Math.round(deltaAlt)));
  check('stopped at the preselector 3000 (VALT)', log.some(l => / VALT h(29|30)\d\d tgt3000/.test(l)), '');
  check('late descent to the MDA preselector 1500', Math.abs(ac.alt - 1500) < 60 && v.mode === VM.VALT, `${Math.round(ac.alt)} ${NAMES[v.mode]}`);
  check('RESET ALT SEL? not needed (selector set before the TOD)', msgs.indexOf('RESET ALT SEL?') < 0, msgs.join(','));
  // ---- v0.35 (hold test 2026-10-09): level below AT OR ABOVE constraints whose back-computed 3 deg path lies above the aircraft
  //      (KGUC RNAV 24 from the HBU hold at 13000: WADDU / METVY 13000A, the path back from JAMSS 9500 put WADDU at 18259 ft).  The path
  //      must start at the present level: DELTA 2000A here (path back from FAFPT 3000A ~4600 ft) with the aircraft level at 4000.
  {
    const ac2 = { lat: 45.0, lon: -93.0 };
    const host2: FmsHost = { ...host, pos: () => ({ lat: ac2.lat, lon: ac2.lon }), altFt: () => 4000, vs: () => 0, gs: () => 250, onGround: () => false };
    const bus2 = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
    const f2 = new Fms(bus2, new FixtureNav(), host2); f2.posInit = true;
    await f2.setOrigin('KAAA'); await f2.setDest('KBBB');
    f2.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
    await f2.insertAirway('J1', 'XYZ', f2.viaToIndex());
    f2.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
    await sleep(100);
    const p2 = f2.perf; p2.tail = 'D-BJET'; p2.initCrz = 4000; p2.crzAlt = 4000; p2.bow = 21000; p2.cargo = 500; p2.pax = 20; p2.confirmed = true;
    let di = -1; for (let i = 0; i < f2.plan.length; i++) { if (f2.plan.getLeg(i).name === 'DELTA') { di = i; } }
    f2.setConstraint(di, { alt: 2000, desc: 'A' });
    await f2.plan.calculate(0);
    const vin2: VnavIn = { ...vin, alt: () => 4000, vs: () => 0, gs: () => 250, sel: () => 4000, vnavOn: () => true };
    const v2 = new Vnav(f2, p2, vin2); f2.vnav = v2;
    v2.compute();
    const top = v2.segs.length ? v2.segs[0].h0 : NaN, dDelta = f2.distTo(di) ?? NaN;
    check('path below an AT OR ABOVE: starts at the present level (4000)', top <= 4001 && v2.todH <= 4001, `first seg h0 ${Math.round(top)}, TOD at ${Math.round(v2.todH)} ft`);
    check('TOD after DELTA (the path meets 4000 between DELTA and FAFPT)', v2.todS !== null && v2.todS > dDelta - 0.05, `TOD ${v2.todS?.toFixed(1)} NM, DELTA ${dDelta.toFixed(1)} NM`);
  }
  // ---- v0.65 (route test 2026-10-13 TBARR4: 'VNAV is aiming for the top of every altitude window vs a continuous descent'): CHARL
  //      AT OR BELOW 12000, DELTA AT 6000 33 NM later - the 3 deg path back from DELTA (16,500 ft at CHARL) is above the limit.  Was: level
  //      at 12000 from CHARL, then 3 deg from 18.8 NM before DELTA.  Now one continuous segment CHARL -> DELTA at ~1.7 deg.
  {
    const host4: FmsHost = { ...host, pos: () => ({ lat: 45.0, lon: -93.0 }), altFt: () => 15000, vs: () => 0, gs: () => 250, onGround: () => false };
    const f4 = new Fms(new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false), new FixtureNav(), host4); f4.posInit = true;
    await f4.setOrigin('KAAA'); await f4.setDest('KBBB');
    f4.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 }); await f4.insertAirway('J1', 'XYZ', f4.viaToIndex());
    f4.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(100);
    const p4 = f4.perf; p4.tail = 'D-BJET'; p4.initCrz = 15000; p4.crzAlt = 15000; p4.bow = 21000; p4.cargo = 500; p4.pax = 20; p4.confirmed = true;
    let ci = -1, dl = -1; for (let i = 0; i < f4.plan.length; i++) { const n = f4.plan.getLeg(i).name; if (n === 'CHARL') { ci = i; } if (n === 'DELTA' && dl < 0) { dl = i; } }
    f4.setConstraint(ci, { alt: 12000, desc: 'B' }); await f4.plan.calculate(0);
    const v4 = new Vnav(f4, p4, { ...vin, alt: () => 15000, vs: () => 0, gs: () => 250, sel: () => 3000, vnavOn: () => true }); f4.vnav = v4;
    v4.compute();
    const sC = f4.distTo(ci) ?? NaN, seg = v4.segs.find(x => x.bodIdx === dl);
    check('window top above the 3 deg path: continuous descent from it (no level segment)', !!seg && Math.abs(seg.s0 - sC) < 0.15 && Math.abs(seg.h0 - 12000) < 30,
      seg ? `DELTA piece from ${seg.s0.toFixed(1)} NM / ${Math.round(seg.h0)} ft (CHARL ${sC.toFixed(1)} NM), ${seg.ang.toFixed(2)} deg` : 'no piece');
    check('  ... at the shallower angle that joins 12000 to DELTA 6000 (1-3 deg)', !!seg && seg.ang > 1 && seg.ang < 2.5, seg ? `${seg.ang.toFixed(2)} deg` : '');
  }
  // ---- v0.36 (RNP test 2026-10-09): UNABLE NEXT ALT - direct to DELTA (AT 6000) from 6.6 NM south of it.  12000 ft: 8.5 deg needed ->
  //      posted; 8000 ft: 2.7 deg -> not posted; 9000 ft, 8 NM, descending 1000 fpm off the path (VFLCH): 7100 ft at DELTA -> posted;
  //      back at 8000 ft level for 10 s -> withdrawn from the CDU.
  {
    const st = { alt: 12000, vs: 0, lat: 45.90 - 6.6 / 60 };
    const host3: FmsHost = { ...host, pos: () => ({ lat: st.lat, lon: -91.20 }), altFt: () => st.alt, vs: () => st.vs, gs: () => 250, trkTrue: () => 0, hdgTrue: () => 0, onGround: () => false };
    const bus3 = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
    const f3 = new Fms(bus3, new FixtureNav(), host3); f3.posInit = true;
    await f3.setOrigin('KAAA'); await f3.setDest('KBBB');
    f3.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
    await f3.insertAirway('J1', 'XYZ', f3.viaToIndex());
    f3.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
    await sleep(100);
    const p3 = f3.perf; p3.tail = 'D-BJET'; p3.initCrz = 15000; p3.crzAlt = 15000; p3.bow = 21000; p3.cargo = 500; p3.pax = 20; p3.confirmed = true;
    let di = -1; for (let i = 0; i < f3.plan.length; i++) { if (f3.plan.getLeg(i).name === 'DELTA') { di = i; } }
    const dr = f3.directTo(di); await f3.plan.calculate(0); await sleep(50);
    const vin3: VnavIn = { ...vin, alt: () => st.alt, vs: () => st.vs, gs: () => 250, sel: () => 6000, vnavOn: () => true, onGround: () => false };
    const v3 = new Vnav(f3, p3, vin3); f3.vnav = v3;
    const m3: string[] = [], c3: string[] = []; v3.onMessage = (m) => { m3.push(m); }; v3.onClearMessage = (m) => { c3.push(m); };
    (v3 as any).phase = 'DES';
    const tick = (now: number): void => { (v3 as any).lastCalc = -1e9; v3.compute(); (v3 as any).messages(now, true); };
    const dD = f3.distTo(f3.plan.activeLateralLeg) ?? NaN;
    for (let t = 1000; t <= 4000; t += 1000) { tick(t); }
    check('UNABLE NEXT ALT: 12000 ft, DELTA AT 6000 6.6 NM ahead (8.5 deg) -> posted', m3.indexOf('UNABLE NEXT ALT') >= 0, `DIR ${dr ?? 'ok'}, ${dD.toFixed(1)} NM, msgs ${m3.join(',')}`);
    st.alt = 8000; m3.length = 0;
    for (let t = 5000; t <= 17000; t += 1000) { tick(t); }
    check('UNABLE NEXT ALT: 8000 ft (2.7 deg) -> not posted, withdrawn after 10 s', m3.indexOf('UNABLE NEXT ALT') < 0 && c3.indexOf('UNABLE NEXT ALT') >= 0, `msgs ${m3.join(',')} cleared ${c3.join(',')}`);
    st.alt = 9000; st.vs = -1000; st.lat = 45.90 - 8 / 60; m3.length = 0;
    for (let t = 20000; t <= 23000; t += 1000) { tick(t); }
    check('UNABLE NEXT ALT: 9000 ft, 8 NM, -1000 fpm off the path (7100 ft at DELTA) -> posted', m3.indexOf('UNABLE NEXT ALT') >= 0, `msgs ${m3.join(',')}`);
    st.vs = -2500; m3.length = 0; c3.length = 0;
    for (let t = 24000; t <= 36000; t += 1000) { tick(t); }
    check('UNABLE NEXT ALT: same place at -2500 fpm (5900 ft at DELTA) -> withdrawn, not re-posted', m3.length === 0 && c3.indexOf('UNABLE NEXT ALT') >= 0, `msgs ${m3.join(',')} cleared ${c3.join(',')}`);
  }
  // ---- v0.71 (KDAB 2026-10-16: holding at OMN ~7 NM from KDAB, climb to FL350 and descent - VFLCH kept the approach speed 200): the
  //      approach speed phase is entered 15 flight-plan NM out / 5 NM before the first approach fix / gear or flaps (FMZ 7-36) and is left
  //      again once none of them holds (was: latched for the rest of the flight).
  {
    const st5 = { lat: 45.92, lon: -91.12, alt: 8000 };
    const host5: FmsHost = { ...host, pos: () => ({ lat: st5.lat, lon: st5.lon }), altFt: () => st5.alt, vs: () => 0, gs: () => 220, onGround: () => false };
    const f5 = new Fms(new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false), new FixtureNav(), host5); f5.posInit = true;
    await f5.setOrigin('KAAA'); await f5.setDest('KBBB');
    f5.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 }); await f5.insertAirway('J1', 'XYZ', f5.viaToIndex());
    f5.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(100);
    const p5 = f5.perf; p5.tail = 'D-BJET'; p5.initCrz = 15000; p5.crzAlt = 15000; p5.bow = 21000; p5.cargo = 500; p5.pax = 20; p5.confirmed = true;
    let di5 = -1; for (let i = 0; i < f5.plan.length; i++) { if (f5.plan.getLeg(i).name === 'DELTA' && di5 < 0) { di5 = i; } }
    let gear = false, flaps = 0;
    const v5 = new Vnav(f5, p5, { ...vin, alt: () => st5.alt, vs: () => 0, gs: () => 220, sel: () => 3000, vnavOn: () => true, onGround: () => false,
      gearDown: () => gear, flapIdx: () => flaps }); f5.vnav = v5;
    (v5 as any).phase = 'DES';
    const ph = async (): Promise<string> => { await f5.plan.calculate(0); await sleep(20); v5.compute(); (v5 as any).updatePhase(); (v5 as any).updateSpeed(); return v5.phase; };
    st5.lat = 45.88; st5.lon = -91.30; f5.directTo(di5); const a1 = await ph(); const d1 = f5.destDist();
    check('v0.71 approach phase: near the destination (plan distance <= 15 NM, inbound to DELTA) -> APP, approach speed', a1 === 'APP' && v5.spd === 200, `${a1} ${v5.spd} kt, ${d1?.toFixed(1)} NM`);
    st5.lat = 45.80; st5.lon = -91.95; st5.alt = 12000; const a2 = await ph(); const d2 = f5.destDist();
    check('v0.71: same leg, now 40 NM out (e.g. climbing away / holding far side) -> APP left (DES), descent speed', a2 === 'DES' && v5.spd > 200, `${a2} ${v5.spd} kt, ${d2?.toFixed(1)} NM`);
    gear = true; const a3 = await ph(); gear = false; const a4 = await ph();
    check('v0.71: gear down -> APP; gear up again far out -> DES', a3 === 'APP' && a4 === 'DES', `${a3} / ${a4}`);
    flaps = 1; const a5 = await ph(); flaps = 0;
    check('v0.71: flaps out -> APP (stays while they are out)', a5 === 'APP', a5);
  }
  // ---- v0.71 (KDAB RNAV 34 2026-10-16 19:34:43): VPTH engaged at the TOD from VALT 2,000; the path was rebuilt with its TOD 0.5 NM further
  //      on while the aircraft was still level at the top -> v0.70 reverted to VFLCH ('path-end', a speed descent to the next AT OR
  //      ABOVE below the path, 80 s VFLCH while level).  Now: VALT at the present level, VPTH armed, until the new TOD.
  {
    const host6: FmsHost = { ...host, pos: () => ({ lat: 45.88, lon: -91.30 }), altFt: () => 2032, vs: () => 150, gs: () => 200, onGround: () => false };
    const f6 = new Fms(new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false), new FixtureNav(), host6); f6.posInit = true;
    await f6.setOrigin('KAAA'); await f6.setDest('KBBB');
    f6.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 }); await f6.insertAirway('J1', 'XYZ', f6.viaToIndex());
    f6.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(100);
    const p6 = f6.perf; p6.tail = 'D-BJET'; p6.initCrz = 15000; p6.crzAlt = 15000; p6.bow = 21000; p6.cargo = 500; p6.pax = 20; p6.confirmed = true;
    const v6 = new Vnav(f6, p6, { ...vin, alt: () => 2032, vs: () => 150, gs: () => 200, sel: () => 500, vnavOn: () => true, onGround: () => false }); f6.vnav = v6;
    const vv = v6 as any; const now6 = 5_000_000;
    vv.wasOn = true; vv.mode = VM.VPTH; vv.lastCalc = now6; vv.calcRev = f6.rev;
    vv.segs = [{ s0: 0.5, s1: 6, h0: 2032, h1: 1600, ang: 3, bodIdx: -1 }]; vv.inSeg = null; vv.pathAhead = true; vv.todS = 0.5; vv.todH = 2032; vv.spdDescent = false;
    v6.update(now6);
    check('v0.71 VPTH, TOD moved 0.5 NM ahead while level at its top: VALT at the present level (v0.70: VFLCH below the path)', v6.mode === VM.VALT && Math.abs(v6.tgt - 2030) <= 10, `${NAMES[v6.mode]} tgt ${Math.round(v6.tgt)}`);
    vv.lastCalc = now6 + 100; vv.segs = [{ s0: 0.05, s1: 5.5, h0: 2032, h1: 1600, ang: 3, bodIdx: -1 }]; vv.inSeg = vv.segs[0]; vv.todS = 0.05; vv.vdev = 0; vv.vsPath = -1060;
    v6.update(now6 + 200);
    check('v0.71 ... and VPTH again at the new TOD', v6.mode === VM.VPTH, NAMES[v6.mode]);
  }
  // ---- v0.71b (KDAB 2026-10-16 22:14:14): VFLCH to the 9,000 ft selector at -1,380 fpm; the sim began its own capture of it at 9,431 ft
  //      (the FGC reports simCap inside max(300, lead + 150) ft) -> v0.71 VALT at the present 9,450 and climbed back to it.  Now VALT at
  //      the selector; still capturing, the TOD rules wait (the selector then lowered to 1,600 below the path TOD ahead).
  {
    const st7 = { alt: 9431, vs: -1380, cap: true, sel: 9000 };
    const host7: FmsHost = { ...host, pos: () => ({ lat: 45.80, lon: -91.95 }), altFt: () => st7.alt, vs: () => st7.vs, gs: () => 230, onGround: () => false };
    const f7 = new Fms(new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false), new FixtureNav(), host7); f7.posInit = true;
    await f7.setOrigin('KAAA'); await f7.setDest('KBBB');
    f7.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 }); await f7.insertAirway('J1', 'XYZ', f7.viaToIndex());
    f7.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 }); await sleep(100);
    const p7 = f7.perf; p7.tail = 'D-BJET'; p7.initCrz = 15000; p7.crzAlt = 15000; p7.bow = 21000; p7.cargo = 500; p7.pax = 20; p7.confirmed = true;
    const v7 = new Vnav(f7, p7, { ...vin, alt: () => st7.alt, vs: () => st7.vs, gs: () => 230, sel: () => st7.sel, simCap: () => st7.cap, vnavOn: () => true, onGround: () => false }); f7.vnav = v7;
    const vv = v7 as any; const now7 = 6_000_000;
    vv.wasOn = true; vv.mode = VM.VFLCH; vv.tgt = 9000; vv.lastCalc = now7; vv.calcRev = f7.rev;
    vv.segs = [{ s0: 2.5, s1: 30, h0: 9450, h1: 1600, ang: 3, bodIdx: -1 }]; vv.inSeg = null; vv.pathAhead = true; vv.todS = 2.5; vv.todH = 9450; vv.spdDescent = false;
    v7.update(now7);
    check('v0.71b the sim captured the selector 431 ft above it: VALT at the selector 9,000 (v0.71: 9,450)', v7.mode === VM.VALT && v7.tgt === 9000, `${NAMES[v7.mode]} tgt ${Math.round(v7.tgt)}`);
    st7.cap = false; st7.alt = 9300; st7.vs = -700; st7.sel = 1600; vv.lastCalc = now7 + 2990; vv.calcRev = f7.rev; vv.spdDescent = true; vv.todS = 0; v7.update(now7 + 3000);   // a speed-descent TOD due
    check('v0.71b ... still capturing it with the selector lowered to 1,600: VALT 9,000 kept (no VPTH / VFLCH mid-capture)', v7.mode === VM.VALT && v7.tgt === 9000, `${NAMES[v7.mode]} tgt ${Math.round(v7.tgt)}`);
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
