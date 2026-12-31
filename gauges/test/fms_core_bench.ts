// FMS core bench: plan building on the fixture data base (no CDU).  Run from sys/test:
//   node fms_build.mjs fms_core_bench.ts fms_core_bench.js && node fms_core_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { FixtureNav, KAAA, W } from './fms_fixture';

const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: 45.0, lon: -93.0 }), gs: () => 0, trkTrue: () => 90, magvar: () => 0, altFt: () => 250,
  onGround: () => true, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 0, windSpd: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const list = (f: Fms): string => f.rows().map(r => (r.isTo ? '>' : r.isFrom ? '<' : ' ') + (r.kind === 'disc' ? '---DISC---' : r.ident) +
  (r.dist !== null ? `(${r.crs !== null ? Math.round(r.crs) : '-'}/${r.dist.toFixed(1)})` : '')).join(' ');

(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  check('origin', (await fms.setOrigin('KAAA')) === null);
  check('dest', (await fms.setDest('KBBB')) === null);
  check('add ABC', fms.insertFix(W.ABC, fms.viaToIndex()) === null);
  check('airway J1.XYZ', (await fms.insertAirway('J1', 'XYZ', fms.viaToIndex())) === null);
  await sleep(50);
  console.log(list(fms));
  check('route', fms.rows().map(r => r.ident).join(' ') === 'KAAA ABC BRAVO CHARL XYZ', fms.rows().map(r => r.ident).join(' '));
  check('airway wrong end', (await fms.insertAirway('J1', 'NOPE', fms.viaToIndex())) === 'ENDING WPT NOT FOUND');
  fms.closePlan(); await sleep(50);
  check('closed', fms.rows().map(r => r.ident).join(' ') === 'KAAA ABC BRAVO CHARL XYZ KBBB', list(fms));
  // forward search: inserting CHARL before BRAVO deletes BRAVO (closes up)
  fms.insertFix(W.CHARL, 2); await sleep(30);
  check('insert closes up', fms.rows().map(r => r.ident).join(' ') === 'KAAA ABC CHARL XYZ KBBB', list(fms));
  fms.insertFix(W.BRAVO, 2); await sleep(30);
  check('insert new', fms.rows().map(r => r.ident).join(' ') === 'KAAA ABC BRAVO CHARL XYZ KBBB', list(fms));
  // departure: RW09, ALPH1, BRAVO transition -> SID ends at BRAVO (common point): ABC/BRAVO enroute deleted
  const rwys = (await import('@microsoft/msfs-sdk')).RunwayUtils.getOneWayRunwaysFromAirport(KAAA);
  const r09 = rwys.find(r => r.designation === '09') || null;
  check('runway 09', !!r09, rwys.map(r => r.designation).join(','));
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 }); await sleep(50);
  console.log(list(fms));
  check('SID linked', fms.rows().map(r => r.ident).join(' ') === 'RW09 *ALT01 ALPHA ABC BRAVO CHARL XYZ KBBB', fms.rows().map(r => r.ident).join(' '));
  // arrival: STAR XYZ1 via CHARL + ILS 30 via DELTA
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(50);
  console.log(list(fms));
  check('arrival linked', fms.rows().map(r => r.ident).join(' ') === 'RW09 *ALT01 ALPHA ABC BRAVO CHARL XYZ DELTA FAFPT RW30', fms.rows().map(r => r.ident).join(' '));
  // build 3: the missed approach hold (DF XYZ + HM XYZ) shows as one XYZ row with the INV 'H' (spec_F PT-7)
  check('missed rows', /^RW30 \*ALT\d\d XYZ$/.test(fms.missedRows().map(r => r.ident).join(' ')) && fms.missedRows()[2].pattern === 'H', fms.missedRows().map(r => r.ident + r.pattern).join(' '));
  // delete a waypoint (no discontinuity)
  fms.deleteAt(fms.rows().findIndex(r => r.ident === 'BRAVO')); await sleep(30);
  check('delete', fms.rows().map(r => r.ident).join(' ') === 'RW09 *ALT01 ALPHA ABC CHARL XYZ DELTA FAFPT RW30', fms.rows().map(r => r.ident).join(' '));
  // direct to XYZ (ground, from the origin)
  (host as any).pos = () => ({ lat: 45.4, lon: -92.4 }); (host as any).gs = () => 250; (host as any).trkTrue = () => 60;
  check('dir XYZ', fms.directTo(fms.rows().findIndex(r => r.ident === 'XYZ') + Math.max(0, fms.plan.activeLateralLeg - 1)) === null);
  await sleep(30);
  console.log(list(fms));
  check('after dir', fms.rows().map(r => r.ident).join(' ') === 'PPOS XYZ DELTA FAFPT RW30', fms.rows().map(r => r.ident).join(' '));
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
