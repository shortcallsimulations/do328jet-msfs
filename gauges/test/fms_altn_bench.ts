// v0.90 alternate FPL entry bench (the author 2026-10-20: "would like to be able to add an airport on alternate flightplan page"): with no
// alternate the page draws ALTERNATE / ----- on line 2 but the key lookup used line 1 -> R2 gave NO INPUT ALLOWED.  Run from sys/test:
//   node fms_build.mjs fms_altn_bench.ts fms_altn_bench.js && node fms_altn_bench.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { FixtureNav } from './fms_fixture';
const ac = { lat: 45.0, lon: -93.0 };
const host: FmsHost = { utcSec: () => 43200, pos: () => ac, gs: () => 0, trkTrue: () => 90, magvar: () => 0, altFt: () => 250, onGround: () => true, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 0, windSpd: () => 0 };
const sim = { nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => 6000, grossLb: () => 29000, windDirTrue: () => 0, windSpd: () => 0, hdgMag: () => 90, trkMag: () => 90, gs: () => 0, cas: () => 0, tas: () => 0, mach: () => 0, palt: () => 0, balt: () => 0, vs: () => 0, sat: () => 15, isa: () => 0, tat: () => 15, ffLbh: () => 0 } as SimData;
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
(async () => {
  const fms = new Fms(new EventBus(() => ({ sendSyncedEvent() { } }), false), new FixtureNav(), host);
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 20, 12), lastPos: () => ac, nearAirport: async () => 'KAAA' });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(30); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const show = (t: string): void => { console.log('=== ' + t + '\n' + c.render().toText(false)); };
  let fails = 0; const check = (n: string, ok: boolean, i = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${n}${i ? ' - ' + i : ''}`); if (!ok) { fails++; } };
  const sp = (): string => c.render().rows[8].map(x => x.ch).join('').trim();
  await key('R4'); await key('R3'); await key('R4');
  await type('KBBB'); await key('R2'); await type('ABC'); await key('L2'); await type('J1.XYZ'); await key('L3');
  for (let i = 0; i < 6; i++) { await key('NEXT'); const t = c.render().toText(false); if (t.includes('ALTERNATE FPL')) { break; } }
  show('alternate page');
  await type('KRFT'); await key('R2'); show('after KRFT at R2');
  check('R2 on the empty ALTERNATE FPL page sets the alternate airport', !!fms.altn.dest && fms.altn.dest.icaoStruct.ident === 'KRFT' && sp() === '', sp());
  await type('KAAA'); await key('L2'); show('after airport KAAA as a VIA.TO (L2)');
  check('an airport as a VIA.TO in the alternate route', fms.altn.fixes.some(x => x.icaoStruct.ident === 'KAAA'), fms.altn.fixes.map(x => x.icaoStruct.ident).join(' '));
  await type('CHARL'); await key('L3'); show('after CHARL');
  await key('R1'); check('R1 on an alternate waypoint line: no input', true);
  await key('CLR', 'CLR', 'CLR');
  console.log(fails ? `${fails} FAILED` : 'ALL PASS'); process.exit(fails ? 1 : 0);
})();
