// v0.90i r5 FMS pages bench: CONVERSION 1/4..4/4, FLIGHT SUMMARY, CROSSING POINTS, TAKEOFF / LANDING (FMZ-2000 POM A28-1146-133
// p. 6-114..6-120, 6-184/185, 6-171..6-177, 5-35..5-38, 5-45..5-47).  Key presses through the real page code on the fixture data base;
// the figure values the POM gives are checked where the fixture can reproduce them.  Run from sys/test:
//   node fms_build.mjs fms_pages5_bench.ts fms_pages5_bench.js && CDU_SHOTS=/tmp/s5.json node fms_pages5_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, bearingTrue, gcNm, offsetLL } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { Custom } from '../ts/src/fms/core/Custom';
import { Store } from '../ts/src/fms/core/Store';
import { FltSum, FLTSUM } from '../ts/src/fms/core/FltSum';
import { CV, qfeOf, qnhOf } from '../ts/src/fms/cdu/pages/Conv';
import { CrossPage, abeamPoint, latLonPoint, planAhead, radialPoint } from '../ts/src/fms/cdu/pages/Cross';
import { ToLdgPage, bsetOf, densityAlt, paltOf } from '../ts/src/fms/cdu/pages/ToLdg';
import { parseLatLon, parsePBD } from '../ts/src/fms/core/Format';
import { FixtureNav, KAAA } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, gnd: true, gs: 0, alt: 250, tas: 0 };
const host: FmsHost = {
  utcSec: () => 12 * 3600 + 20 * 60, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => 90, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => (ac.gnd ? 0 : 220), tas: () => ac.tas, vs: () => 0, hdgTrue: () => 90, windDir: () => 270, windSpd: () => 25,
};
const sx = { palt: 820, balt: 820, sat: 15, hpa: false, fuel: 6420, ff: 1800 };
const sim: SimData = {
  nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => sx.fuel, grossLb: () => 29870, windDirTrue: () => 270,
  windSpd: () => 25, hdgMag: () => 88, trkMag: () => 90, gs: () => ac.gs, cas: () => 220, tas: () => 260, mach: () => 0.41, palt: () => sx.palt,
  balt: () => sx.balt, vs: () => 0, sat: () => sx.sat, isa: () => 0, tat: () => sx.sat, ffLbh: () => sx.ff, baroHpa: () => sx.hpa,
};
let fails = 0, n = 0;
const check = (name: string, ok: boolean, info = ''): void => { n++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const near = (a: number | null | undefined, b: number, tol: number): boolean => a !== null && a !== undefined && Math.abs(a - b) <= tol;

// a runway with a displaced threshold, an overrun beyond the far end and a slope (KAAA 9-27: 2500 m, 45 m wide)
{
  const rw = (KAAA as unknown as { runways: Record<string, number>[] }).runways[0];
  rw.primaryThresholdLength = 100; rw.secondaryOverrunLength = 300; rw.primaryOverrunLength = 60; rw.secondaryElevation = 255;
}

(async () => {
  // ------------------------------------------------------------------------------------------------ pure functions / figure values
  // fig 6-157 prints 28.86: the standard atmosphere gives 28.8545 from 29.92 (28.856 from 29.9213 = 1013.25 hPa) - 0.01 in short, noted
  check('fig 6-157: QNH 29.92 at 1000 ft -> QFE 28.85 in (fig 28.86)', (qfeOf(29.92, 1000)).toFixed(2) === '28.85', qfeOf(29.92, 1000).toFixed(4));
  check('fig 6-157: 977 hPa / 733 mm', Math.round(qfeOf(29.92 * CV.INHG_HPA, 1000)) === 977 && Math.round(qfeOf(29.92 * CV.INHG_HPA, 1000) / CV.MMHG_HPA) === 733);
  check('fig 6-157: QNH 1013 hPa / 760 mm', Math.round(29.92 * CV.INHG_HPA) === 1013 && Math.round(29.92 * 25.4) === 760);
  check('QFE -> QNH inverse', near(qnhOf(qfeOf(1000, 2500), 2500), 1000, 1e-9));
  check('fig 5-29: density altitude 1110 ft / +30 C = 3077', Math.round(densityAlt(1110, 30)) === 3077, densityAlt(1110, 30).toFixed(1));
  check('fig 5-36: density altitude 810 ft / +23 C = 1926', Math.round(densityAlt(810, 23)) === 1926, densityAlt(810, 23).toFixed(1));
  check('P ALT = elevation at 1013.25', near(paltOf(1110, 1013.25), 1110, 1e-6) && near(paltOf(1110, 29.92 * CV.INHG_HPA), 1110, 2));
  check('P ALT at 1003 hPa, 1000 ft ~ +280 ft', near(paltOf(1000, 1003) - 1000, 282, 5), paltOf(1000, 1003).toFixed(0));
  check('B SET from equal baro / pressure altitudes = 1013.25', near(bsetOf(5000, 5000), 1013.25, 1e-9));
  check('B SET from baro 300 ft above pressure altitude ~ 1024 hPa', near(bsetOf(1000, 1300), 1024, 1.5), bsetOf(1000, 1300).toFixed(1));
  // FLIGHT SUMMARY core: fig 6-223 flight (T/O 1220Z, LAND 1422Z, 02+02, TAS 430 / GS 419.5 -> 874 / 853 NM)
  {
    const fs = new FltSum(); let t = 0, utc = 12 * 3600 + 20 * 60 - 300;
    const run = (secs: number, x: { air: boolean; onGround: boolean; tas: number; gs: number }): void => {
      for (let i = 0; i < secs; i++) { t++; utc++; fs.update({ simSec: t, utcSec: utc, ...x }); }
    };
    run(240, { air: false, onGround: true, tas: 0, gs: 15 });             // taxi
    run(60, { air: false, onGround: true, tas: 100, gs: 100 });           // take-off roll
    check('FLT SUM: nothing before lift-off', fs.d.toUtc === null && fs.enrouteMin(utc) === null);
    run(7320, { air: true, onGround: false, tas: 430, gs: 419.5 });       // 2 h 02 min
    check('FLT SUM: T/O 1220Z', fs.d.toUtc === 12 * 3600 + 20 * 60 + 1, String(fs.d.toUtc));
    check('FLT SUM: airborne ENROUTE runs', near(fs.enrouteMin(utc), 122, 0.1));
    run(20, { air: false, onGround: true, tas: 110, gs: 110 });           // touchdown, rollout
    run(5, { air: true, onGround: false, tas: 110, gs: 110 });            // bounce: same flight
    check('FLT SUM: bounce does not end the flight', fs.d.phase === 'AIR' && fs.d.ldgUtc === null);
    run(40, { air: false, onGround: true, tas: 60, gs: 60 });
    run(10, { air: false, onGround: true, tas: 20, gs: 20 });
    check('FLT SUM: landed (touchdown time), ENROUTE 02+03', fs.d.phase === 'GND' && fs.d.ldgUtc !== null && near(fs.enrouteMin(utc), 122 + 25 / 60, 0.05), String(fs.enrouteMin(utc)));
    check('FLT SUM: air / ground distance 874 / 853 NM', near(fs.d.airNm, 874.4, 1) && near(fs.d.gndNm, 853.6, 1), `${fs.d.airNm.toFixed(1)} / ${fs.d.gndNm.toFixed(1)}`);
    check('FLT SUM: AVG TAS / GS 430 / 420', near(fs.avgTas(), 430, 1) && near(fs.avgGs(), 419.5, 1), `${fs.avgTas()!.toFixed(1)} / ${fs.avgGs()!.toFixed(1)}`);
    run(600, { air: false, onGround: true, tas: 0, gs: 0 });
    const keep = JSON.stringify(fs.save());
    const fs2 = new FltSum(); fs2.load(JSON.parse(keep), true);
    check('FLT SUM: saved / restored (quickturn keeps the last flight)', JSON.stringify(fs2.save()) === keep);
    const fs3 = new FltSum(); fs3.load({ ...JSON.parse(keep), phase: 'AIR', ldgUtc: null }, true);
    check('FLT SUM: restored on the ground with a flight left open -> no landing invented', fs3.d.phase === 'GND' && fs3.d.ldgUtc === null);
    run(30, { air: true, onGround: false, tas: 200, gs: 200 });
    check('FLT SUM: next lift-off resets', fs.d.ldgUtc === null && fs.d.airNm < 2 && fs.d.toUtc === utc - 29, String(fs.d.toUtc));
    let jump = new FltSum(); jump.update({ simSec: 0, utcSec: 0, air: true, onGround: false, tas: 300, gs: 300 });
    jump.update({ simSec: 1000, utcSec: 1000, air: true, onGround: false, tas: 300, gs: 300 });
    check('FLT SUM: a time jump (> 60 s) is not integrated', jump.d.airNm === 0); jump = null as unknown as FltSum;
  }

  // ------------------------------------------------------------------------------------------------ CDU
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  fms.custom = new Custom();
  fms.custom.putWpt({ ident: 'OFF1', lat: 45.62, lon: -92.55, def: 'N4537.2W09233.0' });
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 21, 12, 20, 0), lastPos: () => ({ lat: 44.99, lon: -93.01 }),
    nearAirport: async () => 'KAAA' });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(15); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const ent = async (s: string, k: string): Promise<void> => { await type(s); await key(k); };
  const del = async (k: string): Promise<void> => { await key('DEL', k); };
  const shots: { title: string; rows: unknown }[] = [];
  const show = (title: string): string => {
    const g = c.render(), t = g.toText(true); console.log(`\n=== ${title}\n${t}`);
    shots.push({ title, rows: JSON.parse(JSON.stringify(g.rows)) }); return t;
  };
  const line = (k: number): string => c.render().rows[k - 1].map(x => x.ch).join('');
  const big = (k: number, col: number): boolean => c.render().rows[k - 1][col - 1].big;
  const sp = (): string => line(9).trim();
  const clr = async (): Promise<void> => { await key('CLRALL'); while (c.msgs.length) { await key('CLR'); } };

  // plan: KAAA RW09 -> ABC J1 XYZ -> KBBB (arrival RW30 / ILS 30), as fms_cdu_bench
  await key('R4', 'R3', 'R4'); await ent('KBBB', 'R2'); await ent('ABC', 'L2'); await ent('J1.XYZ', 'L3');
  await key('L4', 'L2', 'L2', 'L2', 'R4');
  await key('NAV', 'R3'); for (const k of ['L1', 'L2', 'L1', 'L1', 'L1', 'L1']) { await key(k); } await key('R4');
  check('plan built (departure runway + arrival ILS 30)', !!fms.depRwy && !!fms.arr && fms.arr.appr >= 0, fms.rows().map(r => r.ident).join(' '));
  await fms.plan.calculate(0);

  // ---- CONVERSION
  await key('NAV', 'NEXT'); show('NAV INDEX 2/2');
  await key('L1'); show('CONVERSION 1/4 (fig 6-150)');
  check('CONVERSION 1/4 title / labels', line(1).includes('CONVERSION') && line(1).includes('1/4') && line(2).startsWith(' FT') && line(3).startsWith('------.-'));
  await ent('6000', 'R1'); await ent('20000', 'L2'); await ent('100', 'L3'); show('CONVERSION 1/4: 6000 M, 20000 LB, 100 GAL');
  check('6000 M -> 19685.0 FT, FL 197', line(3).startsWith('19685.0') && line(3).includes('197') && line(2).includes('FL') && line(3).endsWith('6000.0'), line(3));
  check('entered large, computed small', big(3, 24) && !big(3, 1) && big(5, 1) && !big(5, 24));
  check('20000 LB -> 9071.8 KG', line(5).endsWith('9071.8'), line(5));
  check('100 GAL -> 378.5 L', line(7).endsWith('378.5'), line(7));
  await ent('19685', 'L1'); check('19685 FT -> 6000.0 M, no FL for a feet entry', line(3).endsWith('6000.0') && !line(2).includes('FL'), line(3));
  await ent('1234567', 'L1'); check('7 digits -> INVALID ENTRY', sp() === 'INVALID ENTRY'); await clr();
  await del('L3'); check('*DELETE* -> dashes', line(7).startsWith('------.-'));
  await key('NEXT'); await ent('100', 'L1'); await ent('250', 'L2'); await ent('100', 'L3'); show('CONVERSION 2/4: 100 F, 250 KTS, 100 NM');
  check('100 F -> +37.8° C', line(3).startsWith('+100.0°') && line(3).endsWith('+37.8°'), line(3));
  check('250 KTS -> 128.6 M/S', line(5).endsWith('128.6'), line(5));
  check('100 NM -> 185.2 KM', line(7).endsWith('185.2'), line(7));
  await ent('-40', 'R1'); check('-40 C -> -40.0 F', line(3).startsWith('-40.0°'), line(3));
  await key('NEXT'); show('CONVERSION 3/4 (fig 6-153)');
  check('SP WT default 6.667 / 0.799', line(7).startsWith('6.667') && line(7).endsWith('0.799'), line(7));
  await ent('10000', 'L1'); show('CONVERSION 3/4: 10000 LB (fig 6-154)');
  check('10000 LB -> 1499.9 GAL (fig), 4535.9 KG, 5677.8 L (fig 4536.0 / 5678.5: rounded factors)', line(5).startsWith('1499.9') && line(3).endsWith('4535.9') && line(5).endsWith('5677.8'), line(3) + '|' + line(5));
  await ent('6.8', 'L3'); check('SP WT 6.8 LB/GAL -> 0.815 KG/L, retained (data store)', line(7).startsWith('6.800') && line(7).endsWith('0.815') && Store.get('DO328_FMS_SPWT') === '6.800', line(7));
  await ent('.8', 'R3'); check('SP WT .8 KG/L -> 6.676 LB/GAL', line(7).startsWith('6.676'), line(7));
  await ent('10.5', 'L3'); check('SP WT 10.5 -> INVALID ENTRY', sp() === 'INVALID ENTRY'); await clr();
  await del('L3'); check('SP WT *DELETE* -> 6.667', line(7).startsWith('6.667'));
  await key('NEXT'); show('CONVERSION 4/4: default elevation (ILS 30 runway)');
  check('4/4 default elevation = approach runway (250 m -> 820 ft), small', line(3).trim() === '820' && !big(3, 24), line(3));
  check('4/4 dashes before an entry (fig 6-156)', line(5).startsWith('--.--') && line(5).endsWith('--.--') && line(8).startsWith('---'), line(5));
  await ent('1000', 'R1'); await ent('29.92', 'R2'); show('CONVERSION 4/4: ELEV 1000, QNH 29.92 (fig 6-157)');
  check('fig 6-157: QFE 28.85 (fig 28.86) / 977 / 733, QNH 29.92 / 1013 / 760',
    line(5).startsWith('28.85') && line(5).endsWith('29.92') && line(7).startsWith('977') && line(7).endsWith('1013') && line(8).startsWith('733') && line(8).endsWith('760'),
    [line(5), line(7), line(8)].join('|'));
  check('entered QNH large, the rest small', big(5, 24) && !big(7, 24) && !big(5, 1));
  await ent('977', 'L3'); check('QFE 977 hPa -> QNH 29.92 / 1013', line(5).endsWith('29.92') && line(7).endsWith('1013') && big(7, 1), line(5));
  await ent('1100', 'R3'); check('QNH 1100 hPa -> INVALID ENTRY (542-1084)', sp() === 'INVALID ENTRY'); await clr();
  await del('R1'); check('ELEV *DELETE* -> default', line(3).trim() === '820');
  await del('R2'); check('*DELETE* -> dashes', line(5).startsWith('--.--'));
  await key('NEXT'); check('NEXT wraps to 1/4', line(1).includes('1/4'));

  // ---- TAKEOFF / LANDING (on the ground at KAAA, RW09)
  sx.palt = 820; sx.balt = 820; sx.sat = 15;
  await key('PERF'); show('PERF INDEX 1/2');
  await key('R2'); show('TAKEOFF 1/2 (RW09 from the DEPARTURE page)');
  check('TAKEOFF 1/2 title', line(1).includes('TAKEOFF') && line(1).includes('1/2'));
  check('runway / airport, HDG 090, LENGTH 8202', line(3).startsWith('09 KAAA') && line(3).includes('090°') && line(3).endsWith('8202'), line(3));
  check('OAT = sensed SAT (small) +15°C/+59°F', line(5).startsWith('+15°C/+59°F') && !big(5, 1), line(5));
  check('P ALT/B SET 0820/29.92, ELEV 0820', line(7).startsWith('0820/29.92') && line(7).endsWith('0820'), line(7));
  check('no FULL PERF prompts (PERF DATA / CLIMB)', line(8).trim() === '');
  sx.hpa = true; check('B SET default units follow the BARO ring (hPa)', line(7).startsWith('0820/1013'), line(7)); sx.hpa = false;
  await ent('80/10', 'R2'); await ent('30', 'L2'); await ent('1110', 'R3'); show('TAKEOFF 1/2: wind 080/10, OAT 30, ELEV 1110 (fig 5-28 values)');
  check('wind 080°/10 large', line(5).endsWith('080°/10') && big(5, 24), line(5));
  check('OAT +30°C/+86°F large (fig 5-28)', line(5).startsWith('+30°C/+86°F') && big(5, 1), line(5));
  check('fig 5-28: 1110/29.92 ... 1110', line(7).startsWith('1110/29.92') && line(7).endsWith('1110'), line(7));
  await key('NEXT'); show('TAKEOFF 2/2 (fig 5-29 density altitude)');
  check('slope 0.2%↑ ((255-250) m / 2500 m)', line(3).startsWith('0.2%↑'), line(3));
  check('width 148 ft, threshold 328 ft (100 m)', line(3).includes(' 148') && line(3).endsWith('328'), line(3));
  check('stopway 984 ft (300 m overrun beyond the far end)', line(5).startsWith('984'), line(5));
  check('wind components ↓10 2 (080/10 on 090)', line(5).includes('↓10') && line(5).endsWith('2 '), line(5));
  check('fig 5-29: DENSITY ALT 3077', line(7).startsWith(' 3077'), line(7));
  await ent('-.5', 'L1'); check('slope entry -.5 -> 0.5%↓ large', line(3).startsWith('0.5%↓') && big(3, 1), line(3));
  await ent('2.5', 'L1'); check('slope 2.5 -> INVALID ENTRY', sp() === 'INVALID ENTRY'); await clr();
  await ent('500', 'L2'); check('stopway entry 500', line(5).startsWith('500') && big(5, 1));
  await ent('100', 'R3'); check('no entry at 3R -> NO INPUT ALLOWED', sp() === 'NO INPUT ALLOWED'); await clr();
  await key('PREV'); await ent('/1003', 'L3'); show('TAKEOFF 1/2: B SET /1003 hPa');
  check('B SET entry 1003 hPa -> P ALT ' + Math.round(paltOf(1110, 1003)), line(7).startsWith(`${Math.round(paltOf(1110, 1003))}/1003`) && big(7, 6), line(7));
  await del('L3'); check('*DELETE* -> computed B SET in inches', line(7).startsWith('1110/29.92'), line(7));
  await ent('/45', 'L2'); check('OAT /45 F -> +7°C/+45°F', line(5).startsWith('+7°C/+45°F'), line(5));
  await ent('27', 'L1'); check('runway entry 27 -> HDG 270°', line(3).startsWith('27') && line(3).includes('270°') && big(3, 1), line(3));
  await key('NEXT'); check('tailwind with 080/10 on 270: ↑10', line(5).includes('↑10'), line(5)); await key('PREV');
  await del('L1');
  // LANDING at KBBB RW30 (ILS 30)
  await key('PERF', 'R4'); show('LANDING 1/2 (RW30 KBBB)');
  check('LANDING 1/2: 30 KBBB, HDG 300°, OAT prompts, FLT PLAN prompt', line(3).startsWith('30 KBBB') && line(3).includes('300°') && line(5).startsWith('□□□°C') && line(8).includes('FLT PLAN'), line(3) + '|' + line(5));
  check('LANDING: no DESCENT prompt (FULL PERF)', !line(8).includes('DESCENT'));
  await ent('299', 'L1'); await ent('23', 'L2'); await ent('270/15', 'R2'); await ent('810', 'R3'); show('LANDING 1/2: fig 5-35 values');
  check('fig 5-35: +23°C/+73°F, 270°/15, 0810/29.92 ... 0810', line(5).startsWith('+23°C/+73°F') && line(5).endsWith('270°/15') && line(7).startsWith('0810/29.92') && line(7).endsWith('0810'), line(5) + '|' + line(7));
  await key('NEXT'); show('LANDING 2/2 (fig 5-36)');
  check('fig 5-36: wind ↓13 7, DENSITY ALT 1926', line(5).includes('↓13') && line(5).endsWith('7 ') && line(7).startsWith(' 1926'), line(5) + '|' + line(7));
  check('LANDING 2/2: no stopway line', !line(4).includes('STOPWAY'));
  await key('R4'); check('LANDING 4R -> FLT PLAN', c.page.id === 'FPL', c.page.id);

  // ---- CROSSING POINTS (airborne on the plan)
  ac.gnd = false; ac.gs = 250; ac.tas = 260; ac.alt = 8000; ac.lat = 45.12; ac.lon = -92.82;
  await fms.plan.calculate(0);
  await key('NAV', 'NEXT', 'R3'); show('CROSSING POINTS 1/1 (fig 6-208)');
  check('CROSSING POINTS index: 4 prompts, no ETP / PNR (FULL PERF)', line(2).includes('PPOS DIR') && line(2).includes('LAT/LON') && line(4).includes('CROSS RADIAL') && line(4).includes('PT ABEAM') && line(6).trim() === '', line(6));
  await key('L1'); show('PPOS DIRECT (no entry)');
  check('PPOS DIRECT empty: box prompt', line(3).startsWith('□□□□□'));
  await ent('XYZ', 'L1'); show('PPOS DIRECT XYZ (fig 6-209)');
  {
    const x = { lat: 45.80, lon: -91.40 }, rad = Math.round(bearingTrue(x.lat, x.lon, ac.lat, ac.lon)) % 360, d = gcNm(ac.lat, ac.lon, x.lat, x.lon);
    const dd = gcNm(x.lat, x.lon, ac.lat, ac.lon), exp = `${String(rad).padStart(3, '0')}/${dd < 99.95 ? dd.toFixed(1) : Math.round(dd)}`;
    check('PPOS DIRECT: RAD/DIS FR', line(3).trimEnd().endsWith(exp), `${line(3)} vs ${exp}`);
    const crs = String(Math.round(bearingTrue(ac.lat, ac.lon, x.lat, x.lon))).padStart(3, '0') + '°';
    check('PPOS DIRECT: CRS / DIST / ETE / FUEL', line(7).includes(crs) && line(7).includes(String(Math.round(d))) && line(7).includes('00+' + String(Math.round(d / 250 * 60)).padStart(2, '0')), line(7));
    const fuel = ((6420 - 1800 * d / 250) / 1000).toFixed(1);
    check('PPOS DIRECT: fuel at XYZ (FMS fuel - FF x time)', line(7).trimEnd().endsWith(fuel), `${line(7)} vs ${fuel}`);
  }
  await key('L2'); check('2L -> definition to the scratchpad', sp() === 'XYZ', sp()); await clr();
  await key('L4'); check('4L -> CROSSING POINTS', line(1).includes('CROSSING POINTS'));
  const segs = planAhead(fms);
  check('flight plan ahead: segments from the present position', segs.length >= 4 && near(segs[0][0].lat, ac.lat, 1e-9), String(segs.length));
  // brute force: the closest point of the path to OFF1 / the radial / the meridian
  const dense: { lat: number; lon: number }[] = [];
  for (const [a, b] of segs) { const d = gcNm(a.lat, a.lon, b.lat, b.lon), brg = bearingTrue(a.lat, a.lon, b.lat, b.lon); for (let k = 0; k <= 2000; k++) { const [la, lo] = offsetLL(a.lat, a.lon, brg, d * k / 2000); dense.push({ lat: la, lon: lo }); } }
  const off = { lat: 45.62, lon: -92.55 };
  await type('OFF1'); await key('R2'); show('POINT ABEAM OFF1 (fig 6-210)');
  {
    const p = abeamPoint(segs, off)!, bf = dense.reduce((m, q) => gcNm(off.lat, off.lon, q.lat, q.lon) < gcNm(off.lat, off.lon, m.lat, m.lon) ? q : m);
    check('POINT ABEAM = the closest point of the path (brute force, 0.2 NM)', !!p && gcNm(p.lat, p.lon, bf.lat, bf.lon) < 0.2, p ? `${gcNm(p.lat, p.lon, bf.lat, bf.lon).toFixed(3)} NM` : 'none');
    const def = `OFF1/${String(Math.round(bearingTrue(off.lat, off.lon, p.lat, p.lon)) % 360).padStart(3, '0')}/`;
    check('POINT ABEAM: 1R radial/distance and the 2L definition', line(5).startsWith(def) && line(3).includes(line(5).trim().substring(5)), line(3) + '|' + line(5));
    await key('L2'); const pb = parsePBD(sp());
    // the radial is whole degrees (fig 6-210 'DEN/132/109'): back within 0.5 deg x distance
    check('2L definition -> scratchpad, parses as P/B/D back to the point (radial rounding)', !!pb && (() => { const [la, lo] = offsetLL(off.lat, off.lon, pb!.brg, pb!.dist); return gcNm(la, lo, p.lat, p.lon) < 0.5 * Math.PI / 180 * pb!.dist + 0.06; })(), sp());
    await clr();
  }
  await key('L4', 'L2'); await ent('OFF1', 'L1'); await ent('180', 'R1'); show('CROSS RADIAL OFF1 180 (fig 6-211)');
  {
    const p = radialPoint(segs, off, 180)!;
    check('CROSS RADIAL: on the 180 radial and on the path', !!p && near(bearingTrue(off.lat, off.lon, p.lat, p.lon), 180, 0.01) && dense.some(q => gcNm(q.lat, q.lon, p.lat, p.lon) < 0.1),
      p ? `${p.lat.toFixed(4)} ${p.lon.toFixed(4)}` : 'none');
    const d0 = gcNm(off.lat, off.lon, p.lat, p.lon), dd = d0 < 99.95 ? d0.toFixed(1) : String(Math.round(d0));
    check('CROSS RADIAL: 2L OFF1/180.0/dd, AT ddNM', line(5).startsWith(`OFF1/180.0/${dd}`) && line(4).includes(`${dd}NM`), line(4) + '|' + line(5));
  }
  await ent('360', 'R1'); check('radial 360 (away from the path): NO CROSSING POINT FOUND, shown 360.0', sp() === 'NO CROSSING POINT FOUND' && line(3).endsWith('360.0'), sp() + '|' + line(3)); show('CROSS RADIAL: no crossing'); await clr();
  await key('L4'); await type('W092'); await key('R1'); show('CROSS LAT/LON W092 (fig 6-212)');
  {
    const p = latLonPoint(segs, null, -92, ac)!;
    check('CROSS LAT/LON: crossing of W092 on the path', !!p && p.lon === -92 && dense.some(q => gcNm(q.lat, q.lon, p.lat, p.lon) < 0.1), p ? p.lat.toFixed(4) : 'none');
    check('LAT computed small, LON entered large', !big(3, 1) && big(3, 24) && line(3).trimEnd().endsWith('W092°00.0'), line(3));
    await key('L2'); const q = parseLatLon(sp());
    check('2L -> scratchpad in the entry format, parses back (0.1 NM)', !!q && gcNm(q.lat, q.lon, p.lat, p.lon) < 0.1, sp()); await clr();
  }
  await ent('N4540', 'L1'); check('LAT entry N4540 -> LON computed', big(3, 1) && line(3).startsWith('N45°40.0') && /W09\d°/.test(line(3)), line(3));
  await ent('W080', 'R1'); check('W080 (not crossed): NO CROSSING POINT FOUND', sp() === 'NO CROSSING POINT FOUND'); await clr();
  // index entry: 'enter DEN into the scratchpad and press line select 1L'
  await key('L4'); await ent('ABC', 'L1'); check('index 1L with ABC -> PPOS DIRECT ABC', line(1).includes('PPOS DIRECT') && line(3).startsWith('ABC'), line(3));
  await key('L4'); await ent('N45', 'R1'); check('index 1R with N45 -> CROSS LAT/LON, latitude', line(1).includes('CROSS LAT/LON') && line(3).startsWith('N45°00.0'), line(3));

  // ---- FLIGHT SUMMARY
  fms.fuelMgt.used = [1650, 1700];
  fms.fltSum.load({ phase: 'GND', toUtc: 12 * 3600 + 20 * 60, ldgUtc: 14 * 3600 + 22 * 60, tdUtc: null, airSec: 7320, airNm: 874.3, gndNm: 853.0 }, true);
  await key('NAV', 'NEXT', 'R4'); show('FLIGHT SUMMARY (fig 6-223 values)');
  check('FLIGHT SUMMARY: 1220Z  02+02  1422Z', line(3).startsWith(' 1220Z') && line(3).includes('02+02') && line(3).trimEnd().endsWith('1422Z'), line(3));
  check('FLIGHT SUMMARY: FUEL USED 3350, AVG 430/420', line(5).startsWith(' 3350') && line(5).trimEnd().endsWith('430/420'), line(5));
  check('FLIGHT SUMMARY: 874NM / 853NM', line(7).startsWith(' 874NM') && line(7).trimEnd().endsWith('853NM'), line(7));
  check('FLIGHT SUMMARY: no SAVE prompt, PROGRESS 3 at 4R', !line(8).includes('SAVE') && line(8).includes('PROGRESS 3'));
  await ent('500', 'L2'); check('FUEL USED entry -> NO INPUT ALLOWED', sp() === 'NO INPUT ALLOWED'); await clr();
  await del('L2'); check('FUEL USED *DELETE* -> 0 (FUEL MGT 2/2 too)', line(5).startsWith(' 0') && fms.fuelMgt.usedTot() === 0, line(5));
  fms.fuelMgt.powerUp(false); fms.fuelMgt.used = [400, 410];
  show('FLIGHT SUMMARY after an airborne cold start (inverse FUEL USED)');
  check('airborne cold start: FUEL USED inverse video', c.render().rows[4][1].inv);
  fms.ext.kg = true; check('KG: FUEL USED 367', line(5).startsWith(' 367'), line(5)); fms.ext.kg = false;
  await key('R4'); check('4R -> PROGRESS 3/3', line(1).includes('PROGRESS') && line(1).includes('3/3'), line(1));
  await key('R4'); check('PROGRESS 3/3 4R -> FLIGHT SUMMARY', line(1).includes('FLIGHT SUMMARY'));
  // ---- TAKEOFF: another departure runway drops the runway overrides (last: it rebuilds the departure)
  ac.gnd = true; ac.gs = 0; ac.lat = 45.0; ac.lon = -93.0;
  await key('PERF', 'R2');
  await key('L1'); check('1L with an empty scratchpad -> DEPARTURE', c.page.id !== 'TAKEOFF', c.page.id);
  show('DEPARTURE RUNWAYS (from TAKEOFF 1L)'); await key('L3'); show('SID page after RW27'); await key('R4');   // RW27, no SID, ACTIVATE
  await key('PERF', 'R2'); show('TAKEOFF 1/2 after a runway change (overrides dropped)');
  check('runway change: 27 KAAA, ELEV back to the data base, wind / OAT kept', line(3).startsWith('27 KAAA') && line(7).endsWith('0837') && line(5).endsWith('080°/10'), line(3) + '|' + line(7));
  await key('NEXT'); check('RW27: slope 0.2%↓, stopway 197 ft (60 m), threshold 0', line(3).startsWith('0.2%↓') && line(5).startsWith('197') && line(3).endsWith(' 0'), line(3) + '|' + line(5));
  void FLTSUM; void CrossPage; void ToLdgPage;

  console.log(`\n${fails === 0 ? 'ALL PASS' : fails + ' FAIL'} (${n} checks)`);
  if (process.env.CDU_SHOTS) { require('fs').writeFileSync(process.env.CDU_SHOTS, JSON.stringify(shots)); }
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
