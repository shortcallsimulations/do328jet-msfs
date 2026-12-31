// v1.54 VNAV speed-latch bench (KABE RNAV 2026-11-12: one-cycle path loss at the leg 14 -> 15 sequence -> VPTH -> VFLCH -> SPD-23
// latched the IAS 247 kt to touchdown).  Same fixture flight as fms_vnav_bench; injects the path loss in the VPTH descent.
// Based on the FMS build 3 VNAV bench: the fixture route KAAA -> KBBB (SID ALPH1 with ALPHA 4000B, J1, STAR XYZ1 with DELTA AT 6000, ILS 30 with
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
const cfg = { gear: false, flap: 0 };
const inj = { done: false, t: -1, ias0: 0, modes: new Set<number>(), latch: [] as (number | null)[] };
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
    gearDown: () => cfg.gear, flapIdx: () => cfg.flap, onGround: () => ac.gnd, ga: () => false, idle: () => false,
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
    // v1.54 injection: 30 s into the VPTH descent, the path segment vanishes for ~1 s (as at a waypoint sequence while the path is
    // rebuilt) with the IAS 40 kt off the speed command (SPD-23 latch condition)
    if (!inj.done && v.mode === VM.VPTH && vpthT > 30 && v.inSeg) {
      inj.done = true; inj.t = ac.t; inj.ias0 = ac.ias; ac.ias = v.spd + 40;
      (v as any).inSeg = null; (v as any).lastCalc = now;
    }
    if (inj.done && ac.t - inj.t <= 6) { inj.modes.add(v.mode); }
    if (inj.done && Math.abs(ac.t - inj.t - 6) < dt / 2) { ac.ias = inj.ias0; }
    v.update(now);
    if (inj.done && ac.t - inj.t <= 6) { inj.modes.add(v.mode); inj.latch.push(v.latched); }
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
  console.log(log.join('\n'));
  check('v1.54: injection happened in VPTH', inj.done, `t ${inj.t}`);
  check('v1.54: one-cycle path loss does not revert VPTH (no VFLCH within 6 s)', !inj.modes.has(VM.VFLCH) && inj.modes.has(VM.VPTH), [...inj.modes].map(m => NAMES[m]).join(','));
  check('v1.54: ... and nothing latched', inj.latch.every(x => x === null), inj.latch.filter(x => x !== null).slice(0, 3).join(','));
  // latch cleared on the way back into VPTH (a real reversion, then the path re-captured)
  { v.latched = 247; (v as any).mode = VM.VFLCH; (v as any).go(VM.VPTH, 1e9); check('v1.54: latch cleared when VPTH is re-captured', v.latched === null, String(v.latched)); }
  // APP phase: a flap / gear change clears a latch (FMZ 7-36: gear / flaps change the command to the approach schedule)
  {
    cfg.flap = 1; let tt = 2e9;
    for (let k = 0; k < 4; k++) { tt += 500; (globalThis as any).__APPTIME = tt; v.update(tt); }
    check('v1.54: flaps 12 -> APP phase', v.phase === 'APP', v.phase);
    v.latched = 247; tt += 500; v.update(tt);
    check('v1.54: latch kept while the configuration is unchanged', v.spd === 247 && v.latched === 247, `${v.spd} ${v.latched}`);
    cfg.flap = 2; tt += 500; v.update(tt);
    check('v1.54: flaps 20 clears the latch -> approach schedule 160', v.latched === null && v.spd === 160, `${v.spd} ${v.latched}`);
    v.latched = 200; cfg.gear = true; tt += 500; v.update(tt);
    check('v1.54: gear down clears a latch too', v.latched === null, String(v.latched));
  }

  console.log(fails ? `${fails} FAIL` : 'ALL PASS');
  process.exit(fails ? 1 : 0);
})();
