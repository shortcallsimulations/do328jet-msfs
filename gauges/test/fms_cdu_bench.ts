// FMS CDU bench: drives the CDU with key presses on the fixture data base and prints the screens (Grid.toText with styles:
// lower case = small, UPPER = large, # = inverse; w g c m y o a = colours).  Run from sys/test:
//   node fms_build.mjs fms_cdu_bench.ts fms_cdu_bench.js && node fms_cdu_bench.js
import './sim_shim';
import { parseConstraint } from '../ts/src/fms/core/Format';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { dl } from '../ts/src/fms/cdu/pages/Datalink';
import { parseOfp } from '../ts/src/fms/core/SimBrief';
import { FixtureNav } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, gnd: true, gs: 0, alt: 250 };
const host: FmsHost = {
  utcSec: () => 12 * 3600 + 345, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => 90, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => (ac.gnd ? 0 : 220), tas: () => ac.gs, vs: () => 0, hdgTrue: () => 90, windDir: () => 270, windSpd: () => 25,
};
const sim: SimData = {
  nav: (i) => ({ id: i === 1 ? 'ABC' : '', mhz: i === 1 ? 113.4 : 0, auto: false }), fuelLb: () => 6420, grossLb: () => 29870, windDirTrue: () => 270,
  windSpd: () => 25, hdgMag: () => 88, trkMag: () => 90, gs: () => ac.gs, cas: () => 220, tas: () => 260, mach: () => 0.41, palt: () => 15000,
  balt: () => 15020, vs: () => 1500, sat: () => -15, isa: () => 0, tat: () => -7, ffLbh: () => 1800,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));

(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 8, 12, 5, 45), lastPos: () => ({ lat: 44.99, lon: -93.01 }),
    nearAirport: async () => 'KAAA' });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(15); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const shots: { title: string; rows: unknown }[] = [];
  const show = (title: string): string => {
    const g = c.render(), t = g.toText(true); console.log(`\n=== ${title}\n${t}`);
    shots.push({ title, rows: JSON.parse(JSON.stringify(g.rows)) }); return t;
  };
  const line = (n: number): string => c.render().rows[n - 1].map(x => x.ch).join('');

  show('power up: NAV IDENT');
  check('NAV IDENT title', line(1).includes('NAV IDENT'));
  await key('R4'); show('POSITION INIT');
  await key('R3'); show('POS INIT after GPS LOAD');
  check('pos init + origin from the nearest airport', fms.posInit && !!fms.origin && fms.origin.icaoStruct.ident === 'KAAA');
  await key('R4'); show('FLT PLAN (from POS INIT)');
  await type('KBBB'); await key('R2'); show('dest KBBB');
  check('dest set', !!fms.dest && fms.dest.icaoStruct.ident === 'KBBB');
  await type('ABC'); await key('L2'); show('VIA.TO ABC');
  await type('J1.XYZ'); await key('L3'); show('J1.XYZ');
  await key('NEXT'); show('FPL page 2');
  await key('PREV');
  await type('XXXX'); await key('L2'); show('unknown ident');
  check('NOT IN DATA BASE', line(9).includes('NOT IN DATA BASE'), line(9));
  await key('CLR', 'CLR', 'CLR', 'CLR', 'CLR');
  check('scratchpad cleared', line(9).trim() === '', `'${line(9)}'`);
  // departure
  await key('L4'); show('DEPARTURE RUNWAYS');
  await key('L2'); show('after runway pick');
  await key('L2'); show('after next pick');
  await key('L2'); show('after next pick 2');
  await key('R4'); show('after R4');
  await key('FPL'); show('FPL after departure');
  // arrival via NAV INDEX
  await key('NAV'); show('NAV INDEX');
  await key('R3'); show('ARRIVAL');
  for (const k of ['L1', 'L2', 'L1', 'L1', 'L1', 'L1']) { await key(k); show(`ARRIVAL after ${k}`); }
  check('arrival selections', line(3).includes('RW30') && line(5).includes('DELTA.ILS 30') && line(7).includes('CHARL.XYZ1'), line(5) + '|' + line(7));
  await key('L4'); show('ARRIVAL REVIEW'); await key('NEXT'); show('ARRIVAL REVIEW 2'); await key('L4');
  await key('R4'); show('FPL after arrival');
  check('arrival activated', !!fms.arr && fms.rows().some(r => r.ident === 'RW30'), fms.rows().map(r => r.kind === 'disc' ? '--' : r.ident).join(' '));
  for (let i = 0; i < 4; i++) { await key('NEXT'); show(`FPL NEXT ${i + 1}`); }
  // airborne: DIR
  ac.gnd = false; ac.gs = 250; ac.alt = 8000; ac.lat = 45.0; ac.lon = -92.7;
  await key('FPL'); await key('DIR'); show('DIR mode');
  await key('L3'); show('after DIR L3');
  check('direct-to made active', fms.rows().some(r => r.isTo), fms.rows().map(r => (r.isTo ? '>' : '') + r.ident).join(' '));
  await key('PROG'); show('PROGRESS 1/3');
  await key('NEXT'); show('PROGRESS 2/3');
  await key('NEXT'); show('PROGRESS 3/3');
  await key('L4'); show('AIR DATA');
  // datalink review on a canned OFP
  const ofp = {
    origin: { icao_code: 'KAAA', plan_rwy: '09' }, destination: { icao_code: 'KBBB', plan_rwy: '30' }, general: { initial_altitude: '17000' },
    navlog: { fix: [
      { ident: 'ALPHA', via_airway: 'ALPH1', is_sid_star: '1', type: 'wpt', pos_lat: '45.0', pos_long: '-92.8' },
      { ident: 'ABC', via_airway: 'ALPH1', is_sid_star: '1', type: 'vor', pos_lat: '45.0', pos_long: '-92.5' },
      { ident: 'BRAVO', via_airway: 'J1', is_sid_star: '0', type: 'wpt', pos_lat: '45.0', pos_long: '-92.0' },
      { ident: 'CHARL', via_airway: 'J1', is_sid_star: '0', type: 'wpt', pos_lat: '45.0', pos_long: '-91.5' },
      { ident: 'XYZ', via_airway: 'XYZ1', is_sid_star: '1', type: 'vor', pos_lat: '45.0', pos_long: '-91.0' },
    ] },
  };
  ac.gnd = true; ac.gs = 0; ac.lat = 45.0; ac.lon = -93.0;
  const s = dl(c); s.user = '123456'; s.up = parseOfp(ofp as never); s.state = 'received';
  await key('NAV', 'R2'); show('DATALINK INDEX');
  await key('L1'); show('DATALINK FLT PLAN');
  await key('R3'); show('DATALINK FPL REVIEW');
  await key('NEXT'); show('DATALINK FPL REVIEW 2');
  await key('R4'); show('confirm');
  await key('R4'); await sleep(50); show('after ACTIVATE');
  check('uplink loaded', !!fms.dest && fms.dest.icaoStruct.ident === 'KBBB' && fms.rows().some(r => r.ident === 'CHARL'), fms.rows().map(r => r.ident).join(' '));
  check('uplink: OFP initial altitude -> PERF INIT CRZ ALT 17000', fms.perf.initCrz === 17000 && fms.perf.crzAlt === 17000, String(fms.perf.initCrz));
  await key('NEXT'); show('uplinked FPL 2');
  await key('NEXT'); show('uplinked FPL 3');
  // v0.71b (the author, 10-16 second flight: '/10000' at OMN gave INVALID ENTRY): the speed before the slash is optional
  { const a = parseConstraint('/10000'), b = parseConstraint('250/10000A'), c2 = parseConstraint('250/'), d = parseConstraint('/'), e = parseConstraint('/FL120B');
    check('v0.71b constraint entry: /10000 = altitude only; 250/10000A, 250/, /FL120B as before; / alone invalid',
      !!a && a.alt === 10000 && a.spd === undefined && a.desc === 'AT' && !!b && b.spd === 250 && b.alt === 10000 && b.desc === 'A' && !!c2 && c2.spd === 250 && c2.alt === undefined && d === null && !!e && e.alt === 12000 && e.desc === 'B',
      JSON.stringify([a, b, c2, d, e])); }
  // v0.84 (the author 2026-10-19: 'put in cruise winds and altitude in any order'): wind first waits with box prompts at 3R
  { const pf = fms.perf; pf.wind = null; pf.windPend = null;
    await key('CLRALL', 'PERF', 'L1'); for (let i = 0; i < 4 && !line(1).includes('3/'); i++) { await key('NEXT'); }
    show('PERF INIT 3 (no wind)');
    await type('250/45'); await key('L3'); const t1 = show('wind first: box prompts at 3R');
    check('v0.84 wind before altitude: accepted, pending, box prompts at 3R', pf.wind === null && !!pf.windPend && pf.windPend.dir === 250 && pf.windPend.spd === 45
      && line(7).startsWith('250T/45') && line(7).trimEnd().endsWith('□□□□□') && line(9).trim() === '', `'${line(7)}' '${line(9)}'`); void t1;
    await type('FL220'); await key('R3'); show('then altitude');
    check('v0.84 then altitude: wind 250/45 at 22000', !!pf.wind && pf.wind.dir === 250 && pf.wind.spd === 45 && pf.wind.alt === 22000 && pf.windPend === null, JSON.stringify(pf.wind));
    await key('DEL', 'L3'); check('v0.84 DELETE clears the wind', pf.wind === null && pf.windPend === null);
    await type('FL240'); await key('R3'); await type('300/60'); await key('L3'); show('altitude first, then wind');
    check('v0.84 altitude first (as before): wind 300/60 at 24000', !!pf.wind && pf.wind.dir === 300 && pf.wind.spd === 60 && pf.wind.alt === 24000, JSON.stringify(pf.wind));
    await type('280/30'); await key('L3'); check('v0.84 new wind keeps the altitude', !!pf.wind && pf.wind.dir === 280 && pf.wind.spd === 30 && pf.wind.alt === 24000, JSON.stringify(pf.wind));
    await key('DEL', 'L3'); await type('200/20'); await key('L3'); await key('DEL', 'R3');
    check('v0.84 DELETE at 3R clears a pending wind', pf.wind === null && pf.windPend === null);
    await type('400/20'); await key('L3'); check('v0.84 bad wind still INVALID ENTRY', pf.windPend === null && line(9).includes('INVALID'), line(9));
    await key('CLRALL', 'CLR'); }
  if (process.env.CDU_SHOTS) { require('fs').writeFileSync(process.env.CDU_SHOTS, JSON.stringify(shots)); }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
