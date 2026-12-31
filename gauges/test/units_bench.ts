// v0.59 units bench (the author: LBS / KG operator option): shared/Units helpers, fqDisplay in kg, and the FMS PERFORMANCE INIT page in kg
// (display converted, entries stored in pounds).  Run from sys/test:
//   node fms_build.mjs units_bench.ts units_bench.js && node units_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { PerfInitPage } from '../ts/src/fms/cdu/pages/Perf';
import { fqDisplay } from '../ts/src/shared/Fuel';
import { LB_KG, fromLb, isKg, toLb, wRound, wUnit, ffUnit } from '../ts/src/shared/Units';
import { FixtureNav } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const near = (a: number, b: number, t = 0.6): boolean => Math.abs(a - b) <= t;

// ---- 1. helpers
check('LB_KG', LB_KG === 0.45359237);
check('fromLb / toLb round trip', near(toLb(fromLb(5000, true), true), 5000, 1e-9));
check('wRound 1000 lb -> 455 kg (5 kg steps)', wRound(1000, true, 5) === 455, String(wRound(1000, true, 5)));
check('wRound 1234 lb -> 1230 lb', wRound(1234, false) === 1230);
check('labels', wUnit(true) === 'KG' && wUnit(false) === 'LBS' && ffUnit(true) === 'KG/HR' && ffUnit(false) === 'LBS/HR');
const L: Record<string, number> = { 'L:DO328_UNITS_KG': 1, 'L:DO328_FUEL_FQ_L': 2350, 'L:DO328_FUEL_FQ_MODE_L': 0, 'L:DO328_FUEL_FQ_R': 2350, 'L:DO328_FUEL_FQ_MODE_R': 2 };
const n = (k: string): number => L[k] ?? 0;
check('isKg', isKg(n) && !isKg(() => 0));
// ---- 2. fqDisplay
const a = fqDisplay(0, n, false), b = fqDisplay(0, n, true), cR = fqDisplay(1, n, true);
check('FQ lb: 2350', a.txt === '2350' && !a.amber, a.txt);
check('FQ kg: 2350 lb -> 1065 kg', b.txt === '1065', b.txt);
check('FQ kg calculated: C1065 amber', cR.txt === 'C1065' && cR.amber, cR.txt);

// ---- 3. FMS PERFORMANCE INIT 4/4 in kg
const host: FmsHost = {
  utcSec: () => 43200, pos: () => ({ lat: 45, lon: -93 }), gs: () => 0, trkTrue: () => 90, magvar: () => 0, altFt: () => 250,
  onGround: () => true, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 270, windSpd: () => 25,
};
const sim: SimData = {
  nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => 6420, grossLb: () => 29870, windDirTrue: () => 270, windSpd: () => 25, hdgMag: () => 88,
  trkMag: () => 90, gs: () => 0, cas: () => 0, tas: () => 0, mach: () => 0, palt: () => 0, balt: () => 0, vs: () => 0, sat: () => 15, isa: () => 0, tat: () => 15,
  ffLbh: () => 1800,
};
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 11, 12, 0, 0), lastPos: () => ({ lat: 45, lon: -93 }), nearAirport: async () => 'KAAA' });
  const c = new Cdu(fms, pages); pages.cdu = c;
  fms.ext.kg = true; fms.ext.fuelLb = 6420;
  const pg = new PerfInitPage({ activeFpl: () => pg, perfIndex: () => pg }, 4); c.show(pg);
  const scr = (): string => c.render().toText(true).replace(/Ø/g, '0');           // the CDU draws slashed zeros
  const t0 = scr(); console.log(t0);
  check('title PERFORMANCE INIT-KG', /PERFORMANCE INIT-KG/i.test(t0));
  check('PASS/@ KG label', /PASS\/@ KG/i.test(t0));
  check('gauge fuel 6420 lb shown as (2912)', t0.includes('(2912)'), '');
  c.setSp('9500'); pg.lsk(c, 'L', 1);
  check('BOW 9500 kg stored as 20944 lb', near(fms.perf.bow as number, 9500 / LB_KG, 0.01), String(fms.perf.bow));
  c.setSp('12/86'); pg.lsk(c, 'R', 1);
  check('pax 12 / 86 kg stored as 190 lb', fms.perf.pax === 12 && fms.perf.paxWt === Math.round(86 / LB_KG), String(fms.perf.paxWt));
  c.setSp('1000'); pg.lsk(c, 'L', 3);
  const t1 = scr(); console.log(t1);
  check('BOW shows 9500', t1.includes('9500'));
  check('cargo shows 1000', /1000/.test(t1));
  fms.ext.kg = false;
  const t2 = scr(); console.log(t2);
  check('back in LB: title INIT-LB and BOW 20944', /PERFORMANCE INIT-LB/i.test(t2) && t2.includes('20944'));
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
