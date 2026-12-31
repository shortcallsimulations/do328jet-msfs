// v0.70 bench: ILS autotune + front course preset on an LNAV transition (the author 2026-10-14: 'if we're doing an LNAV transition to an
// ILS it should auto tune and select the correct front course. If it's just a vector it stays manual').  Tune.ts ilsUpdate.
//   node fms_build.mjs fms_ils_tune_bench.ts /tmp/claude-0/b/fms_ils_tune_bench.js && node /tmp/claude-0/b/fms_ils_tune_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, SEG } from '../ts/src/fms/core/Fms';
import { Tuner, TuneHost } from '../ts/src/fms/core/Tune';
import { FixtureNav, KBBB } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
// KBBB runway 30 with an ILS (the fixture has none): 110.30, localizer course 302
const rw = (KBBB as unknown as { runways: Record<string, unknown>[] }).runways[0];
rw['primaryILSFrequency'] = { freqMHz: 110.3, localizerCourse: 302, magvar: 0, name: 'IBBB', hasGlideslope: true, glideslopeAngle: 3, hasBackcourse: false };
const appr = (KBBB as unknown as { approaches: { approachType: number }[] }).approaches[0];
const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: 45.9, lon: -91.3 }), gs: () => 200, trkTrue: () => 90, magvar: () => 0, altFt: () => 5000,
  onGround: () => false, ias: () => 200, tas: () => 220, vs: () => 0, hdgTrue: () => 90, windDir: () => 0, windSpd: () => 0,
};
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host, 'ilstune'); fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(60);
  await fms.plan.calculate(0); await sleep(30);
  const radio = { 1: 113.9, 2: 116.3 } as Record<1 | 2, number>, crs = { 1: 90, 2: 90 } as Record<1 | 2, number>; let src2Vor = true;
  const th: TuneHost = { navMhz: (n) => radio[n], navIdent: () => '', setNav: (n, m) => { radio[n] = m; }, setAdf: () => { /* */ }, setCom: () => { /* */ },
    setXpdr: () => { /* */ }, vorSrc: (n) => n === 2 && src2Vor, fmsEnabled: () => true, setCrs: (n, d) => { crs[n] = d; } };
  const tu = new Tuner(fms, th); fms.tune = tu;
  let now = 1e6; const tick = (k = 3): void => { for (let i = 0; i < k; i++) { now += 1500; tu.update(now); } };
  const p = fms.plan, s = p.getSegment(SEG.APPR);
  const enr = p.getSegment(SEG.ENR), arrS = p.getSegment(SEG.ARR);
  const before = arrS.legs.length ? arrS.offset : enr.offset + Math.max(0, enr.legs.length - 1);
  // 1. approach in the plan, LNAV on, still before the approach segment: nothing
  p.setLateralLeg(Math.max(1, before)); fms.ext['lnav'] = true; tick();
  check('ILS approach loaded, LNAV, before the approach transition: radios untouched', radio[1] === 113.9 && crs[1] === 90, `${radio[1]} ${crs[1]}`);
  // 2. on the approach transition but in HDG (vectors): stays manual
  p.setLateralLeg(s.offset + 1); fms.ext['lnav'] = false; tick();
  check('on the transition in HDG (vectors): stays manual', radio[1] === 113.9 && crs[1] === 90, `${radio[1]} ${crs[1]}`);
  // 3. LNAV on the transition: NAV 1 to the localizer, course 302; NAV 2 is PFD 2's source (V) - left alone
  fms.ext['lnav'] = true; tick();
  check('LNAV transition: NAV 1 tuned to the ILS 110.30, front course 302 preset', radio[1] === 110.3 && crs[1] === 302 && tu.mode(1) === 'R', `${radio[1]} ${crs[1]} ${tu.mode(1)}`);
  check('NAV 2 in use as PFD 2 source (V): left alone', radio[2] === 116.3 && crs[2] === 90, `${radio[2]} ${crs[2]}`);
  // 4. once per selection: the pilot changes NAV 1 / course afterwards - not overridden
  radio[1] = 109.5; crs[1] = 120; tick(4);
  check('after the preset the pilot\'s own tuning stays (once per approach selection)', radio[1] === 109.5 && crs[1] === 120, `${radio[1]} ${crs[1]}`);
  // 5. new approach selection with NAV 2 free: both radios, both courses
  src2Vor = false; tu.setAuto(1); tu.setAuto(2);
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: -1 }); await sleep(60); await p.calculate(0); await sleep(30);
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(60); await p.calculate(0); await sleep(30);
  p.setLateralLeg(p.getSegment(SEG.APPR).offset + 1); tick();
  check('approach selected again, NAV 2 free: both radios on the ILS, both courses 302', radio[1] === 110.3 && radio[2] === 110.3 && crs[1] === 302 && crs[2] === 302, `${radio[1]} ${radio[2]} ${crs[1]} ${crs[2]}`);
  // 6. no localizer course in the data base: the runway course (magnetic)
  rw['primaryILSFrequency'] = { freqMHz: 110.3, magvar: 0, name: 'IBBB' }; tu.ilsDone = ''; radio[1] = 113.9; crs[1] = 90; tick();
  check('no localizer course in the data: runway course 300', radio[1] === 110.3 && crs[1] === 300, `${crs[1]}`);
  // 7. an RNAV approach: nothing
  appr.approachType = 10; tu.ilsDone = ''; radio[1] = 113.9; crs[1] = 90; tick();
  check('RNAV approach: no ILS tuning', radio[1] === 113.9 && crs[1] === 90, `${radio[1]} ${crs[1]}`);
  appr.approachType = 4;
  // 8. v1.83 (KCAE GA 2026-11-16): a radio the FMS never commanded (NAV 1 in V as the PFD's source at start-up), tuned by the pilot to the
  //    ILS, must count as R - before, the plan change at the GA autotuned it away
  {
    const r2 = { 1: 113.9, 2: 116.3 } as Record<1 | 2, number>; let v1 = true, busy = false; const tuned: number[] = [];
    const h2: TuneHost = { navMhz: (n) => r2[n], navIdent: () => '', setNav: (n, m) => { r2[n] = m; tuned.push(n); }, setAdf: () => { /* */ },
      setCom: () => { /* */ }, setXpdr: () => { /* */ }, vorSrc: (n) => n === 1 && v1, fmsEnabled: () => true, apLocBusy: () => busy };
    const t2 = new Tuner(fms, h2); let n2 = 2e6; const tk = (k = 3): void => { for (let i = 0; i < k; i++) { n2 += 1500; t2.update(n2); } };
    tk(8);                                                                 // > 10 s settle
    check('v1.83 NAV 1 as the PFD source at start-up: V, never commanded', t2.mode(1) === 'V', t2.mode(1));
    r2[1] = 108.3; tk(2);
    check('v1.83 pilot tunes NAV 1 to the ILS (FMS never commanded it): R', t2.mode(1) === 'R', t2.mode(1));
    v1 = false; fms.rev++; tk(4);
    check('v1.83 source switched away + a plan change (GA): NAV 1 stays on the ILS', r2[1] === 108.3, String(r2[1]));
    // localizer guard: an AUTO radio on a localizer frequency with LOC / GS / GA busy is not retuned (it would be at once otherwise)
    const vor = { ident: 'XYZ', mhz: 115.7, lat: 45.95, lon: -91.25, elevFt: 1000, cls: 'T', vor: true, dme: true, icao: undefined } as unknown as typeof t2.cands[0];
    r2[1] = 109.5; tk(1); t2.setAuto(1); busy = true; tuned.length = 0; t2.cands = [vor]; tk(2);
    check('v1.83 AUTO radio on a localizer with LOC / GS / GA engaged: not retuned', r2[1] === 109.5 && tuned.indexOf(1) < 0, `${r2[1]} ${t2.mode(1)}`);
    busy = false; t2.cands = [vor]; tk(2);
    check('v1.83 control: the same radio with the AP off the approach is autotuned (115.70)', r2[1] === 115.7, `${r2[1]} ${t2.mode(1)}`);
    // start-up settle: frequencies that change during the first 10 s are learnt, not taken as pilot tunes
    const r3 = { 1: 113.9, 2: 116.3 } as Record<1 | 2, number>;
    const t3 = new Tuner(fms, { ...h2, navMhz: (n) => r3[n], setNav: (n, m) => { r3[n] = m; }, vorSrc: () => true });
    let n3 = 3e6; t3.update(n3); r3[1] = 110.9; n3 += 3000; t3.update(n3); for (let i = 0; i < 8; i++) { n3 += 1500; t3.update(n3); }
    check('v1.83 a frequency restored by the sim during the first 10 s: not an override', t3.mode(1) === 'V', t3.mode(1));
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
