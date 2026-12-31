// v0.90 place//distance bench (the author 2026-10-20: "cross xx miles south of XYZ at xx feet" -> FMZ-2000 POM 7-18 Procedure 7-1 VNAV
// offset, sec. 10 P//D): 'PLACE//DIST[/ALT]' line-selected on the place's line = *PDxx DIST NM before the place along the plan, on the
// line below it = after; P/B/D/ALT now keeps its altitude.  Run from sys/test:
//   node fms_build.mjs fms_pd_bench.ts fms_pd_bench.js && node fms_pd_bench.js
import './sim_shim';
import { parsePD, parsePBD } from '../ts/src/fms/core/Format';
import { EventBus, AltitudeRestrictionType } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, gcNm, bearingTrue } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { FixtureNav, W } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, gnd: true, gs: 0, alt: 250 };
const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => 90, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 270, windSpd: () => 0,
};
const sim: SimData = {
  nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => 6000, grossLb: () => 29000, windDirTrue: () => 270, windSpd: () => 0, hdgMag: () => 90,
  trkMag: () => 90, gs: () => 0, cas: () => 0, tas: () => 0, mach: () => 0, palt: () => 0, balt: () => 0, vs: () => 0, sat: () => 15, isa: () => 0,
  tat: () => 15, ffLbh: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const FT = (m: number): number => Math.round(m / 0.3048);
(async () => {
  // parser
  { const a = parsePD('DRK//20'), b = parsePD('DRK//20.5/11000'), c2 = parsePD('DRK//20/FL150'), d = parsePD('DRK//0'), e = parsePD('DRK/20'),
      g = parsePD('DRK//20/250/'), h = parsePBD('GBN/270/45/FL150');
    check('P//D parse', !!a && a.place === 'DRK' && a.dist === 20 && !a.alt);
    check('P//D/ALT parse', !!b && b.dist === 20.5 && b.alt?.alt === 11000 && !!c2 && c2.alt?.alt === 15000);
    check('P//D rejects 0 NM, P/D and speed-only', !d && !e && !g);
    check('P/B/D/ALT parse (POM 7-2 GBN/270/45/FL150)', !!h && h.alt?.alt === 15000); }
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 20, 12), lastPos: () => ({ lat: 44.99, lon: -93.01 }),
    nearAirport: async () => 'KAAA' });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(30); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const lines = (): string[] => c.render().rows.map(r => r.map(x => x.ch).join(''));
  const idents = (): string => fms.rows().map(r => (r.kind === 'disc' ? '--' : r.ident)).join(' ');
  await key('R4'); await key('R3'); await key('R4');
  await type('KBBB'); await key('R2'); await type('ABC'); await key('L2'); await type('J1.XYZ'); await key('L3');
  console.log('plan:', idents());
  const rowOf = (id: string): number => fms.rows().findIndex(r => r.ident === id);
  const pidx = (id: string): number => { const r = fms.plan; for (let j = 0; j < r.length; j++) { const l = r.getLeg(j);
    if ((l.name || '') === id) { return j; } } return -1; };
  const lsk = async (id: string, after = false): Promise<string> => {           // line-select onto the line of `id` (or the line below it)
    for (let pg = 0; pg < 6; pg++) {
      const L = lines(); const target = after ? (() => { const r = fms.rows(); const k = rowOf(id); return r[k + 1] ? r[k + 1].ident : ''; })() : id;
      for (let n = 1; n <= 6; n++) {
        const row = 2 * n; if (row >= L.length) { break; }
        if (target && L[row] && L[row].includes(target) && !L[row].includes(target + '/')) { await key('L' + n); return `L${n} p${pg}`; }
      }
      await key('NEXT');
    }
    return 'not found';
  };
  const pt = (id: string): { lat: number; lon: number } => { const f = (W as Record<string, { lat: number; lon: number }>)[id]; return { lat: f.lat, lon: f.lon }; };
  const leg = (id: string) => fms.plan.getLeg(rowOf(id));
  // 1. BEFORE: BRAVO//12/11000 on BRAVO's line -> *PD01 12 NM before BRAVO on the ABC-BRAVO leg, AT 11000
  await key('FPL'); await type('BRAVO//12/11000'); const k1 = await lsk('BRAVO'); await settle();
  console.log('after 1:', k1, '|', idents(), '| sp', lines()[lines().length - 1]);
  { const i = rowOf('*PD01'), b = rowOf('BRAVO'), l = i >= 0 ? fms.plan.getLeg(i) : null;
    const P = l ? { lat: l.leg.lat!, lon: l.leg.lon! } : { lat: 0, lon: 0 }, B = pt('BRAVO'), A = pt('ABC');
    const dB = gcNm(P.lat, P.lon, B.lat, B.lon), xt = Math.abs(bearingTrue(A.lat, A.lon, P.lat, P.lon) - bearingTrue(A.lat, A.lon, B.lat, B.lon));
    check('before: *PD01 right before BRAVO', i >= 0 && i === b - 1, idents());
    check('before: 12.0 NM from BRAVO on the ABC-BRAVO leg', Math.abs(dB - 12) < 0.05 && xt < 0.2, `${dB.toFixed(2)} NM, ${xt.toFixed(2)} deg`);
    check('before: AT 11000 constraint', !!l && l.verticalData.altDesc === AltitudeRestrictionType.At && FT(l.verticalData.altitude1) === 11000); }
  // 2. AFTER: BRAVO//10 on the line below BRAVO -> *PD03 10 NM after BRAVO towards CHARL
  await type('BRAVO//10'); const k2 = await lsk('BRAVO', true); await settle();
  console.log('after 2:', k2, '|', idents());
  { const i = rowOf('*PD03'), b = rowOf('BRAVO'), l = i >= 0 ? fms.plan.getLeg(i) : null;
    const P = l ? { lat: l.leg.lat!, lon: l.leg.lon! } : { lat: 0, lon: 0 }, B = pt('BRAVO');
    check('after: *PD03 right after BRAVO', i >= 0 && i === b + 1, idents());
    check('after: 10.0 NM past BRAVO', Math.abs(gcNm(P.lat, P.lon, B.lat, B.lon) - 10) < 0.05, gcNm(P.lat, P.lon, B.lat, B.lon).toFixed(2)); }
  { const r = fms.plan; for (let j = 0; j < r.length; j++) { const l = r.getLeg(j), k = l.calculated;
      console.log(j, l.name, l.leg.type, k ? [k.endLat?.toFixed(4), k.endLon?.toFixed(4)].join(',') : 'nocalc', l.leg.lat?.toFixed(4), r.getSegmentIndex(j)); } }
  // 3. across legs: CHARL//40 before -> past *PD03 and BRAVO, onto the ABC-*PD01 leg (measured along the plan)
  console.log('activeLateralLeg', fms.plan.activeLateralLeg, 'viaTo', fms.viaToIndex());
  await type('CHARL//40'); const k3 = await lsk('CHARL'); await settle(); console.log('after 3:', k3, '|', idents());
  { const r = fms.plan; for (let j = 0; j < r.length; j++) { const l = r.getLeg(j), k = l.calculated;
      console.log(' ', j, l.name, l.leg.type, k ? [k.endLat?.toFixed(4), k.endLon?.toFixed(4)].join(',') : 'nocalc', l.leg.lat?.toFixed(4), l.leg.lon?.toFixed(4), r.getSegmentIndex(j)); } }
  { const i = pidx('*PD05'); let along = 0; const r = fms.plan; const posOf = (j: number) => { const l = r.getLeg(j); const k = l.calculated;
      return k && k.endLat !== undefined ? { lat: k.endLat, lon: k.endLon! } : { lat: l.leg.lat!, lon: l.leg.lon! }; };
    for (let j = i + 1; j <= pidx('CHARL'); j++) { const a = posOf(j - 1), b = posOf(j); along += gcNm(a.lat, a.lon, b.lat, b.lon); }
    check('multi-leg: *PD05 40 NM before CHARL along the plan', i >= 0 && Math.abs(along - 40) < 0.1 && pidx('KAAA') < i && i < pidx('ABC'), `${along.toFixed(2)} NM, ${idents()}`);
    check('multi-leg: the *PD on the active leg (ahead of the aircraft) becomes the TO waypoint', fms.plan.activeLateralLeg === i, String(fms.plan.activeLateralLeg)); }
  // 4. place not in the plan / walk off the plan end
  await type('DELTA//5'); await lsk('XYZ'); await settle();
  check('place not in the plan -> UNABLE *PD PLACEMENT', lines().some(x => x.includes('UNABLE *PD PLACEMENT')), lines()[lines().length - 1]);
  for (let i = 0; i < 12; i++) { await key('CLR'); }
  check('fms: walk past the origin -> UNABLE', fms.insertPD('ABC', 500, rowOf('ABC')) === 'UNABLE *PD PLACEMENT');
  // 5. P/B/D/ALT keeps the altitude (was parsed and dropped)
  await type('CHARL/090/5/9000'); console.log('sp before 5:', lines()[lines().length - 1], parsePBD('CHARL/090/5/9000'));
  const k5 = await lsk('XYZ'); await settle(); console.log('after 5:', k5, idents(), '|', lines().join('\n'));
  { let i = -1; for (let j = 0; j < fms.plan.length; j++) { if ((fms.plan.getLeg(j).name || '').startsWith('*PBD')) { i = j; } }
    const l = i >= 0 ? fms.plan.getLeg(i) : null;
    check('P/B/D/ALT: *PBD with AT 9000', !!l && l.verticalData.altDesc === AltitudeRestrictionType.At && FT(l.verticalData.altitude1) === 9000, idents()); }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS'); process.exit(fails ? 1 : 0);
})();
