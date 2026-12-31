// v0.90 FUEL MGT bench (FMZ-2000 POM 5-56 / 5-57, figs 5-48 / 5-49; COMPARE FUEL QUANTITY).  Run from sys/test:
//   node fms_build.mjs fms_fuel_bench.ts <out>.js && node <out>.js
import './sim_shim';
import { EventBus } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { FuelIn, FuelMgt, FUEL } from '../ts/src/fms/core/FuelMgt';
import { Perf } from '../ts/src/fms/core/Perf';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { fmtSr } from '../ts/src/fms/cdu/pages/Fuel';
import { FixtureNav } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const near = (a: number | null, b: number, tol = 0.5): boolean => a !== null && Math.abs(a - b) <= tol;

// ------------------------------------------------------------------------------------------------ core
{
  const pf = new Perf(false); pf.bow = 20000;
  const fm = new FuelMgt(pf);
  let t = 1000, gauge = 6000;
  const st = (x: Partial<FuelIn>, secs = 1, ff: [number, number] = [0, 0], burnGauge = true): number => {
    let r = 0;
    for (let i = 0; i < secs; i++) {
      t += 1;
      const f = x.ff ?? ff;
      if (burnGauge) { gauge -= (f[0] + f[1]) / 3600; }
      const v = fm.update({ simSec: t, gaugeLb: gauge, ff: f, run: x.run ?? [false, false], onGround: x.onGround ?? true });
      if (v !== 0) { r = v; }
    }
    return r;
  };
  st({}, 5);
  check('cold: FMS fuel = gauge', near(fm.fuelLb(), gauge, 0.01) && !fm.counting);
  gauge = 6500; st({}, 1);
  check('refuel at the gate: follows the gauge', near(fm.fuelLb(), 6500, 0.01));
  st({ run: [false, true], ff: [0, 450] }, 60);
  check('one engine running: still the gauge', near(fm.fuelLb(), gauge, 0.01) && !fm.counting, `${fm.fuelLb()} / ${gauge}`);
  st({ run: [true, true], ff: [450, 450] }, 1);
  check('both started: synced to the gauge, counting down', fm.counting && near(fm.fuelLb(), gauge, 0.5));
  const g0 = fm.fuelLb()!;
  st({ run: [true, true], ff: [1200, 1200], onGround: false }, 3600);
  check('1 h at 2400 lb/h: FMS fuel -2400', near(fm.fuelLb(), g0 - 2400, 1), `${fm.fuelLb()!.toFixed(1)}`);
  check('fuel used per engine (incl. one-engine taxi)', near(fm.used[0], 450 / 3600 + 1200, 1) && near(fm.used[1], 450 * 61 / 3600 + 1200, 1), fm.used.map(v => v.toFixed(1)).join(' / '));
  // leak: the gauge falls 600 lb faster over the next 30 min -> COMPARE above 2 % of BOW (400 lb)
  let shown = 0, at = -1;
  for (let i = 0; i < 1800; i++) { gauge -= 600 / 1800; const r = st({ run: [true, true], ff: [1200, 1200], onGround: false }, 1); if (r > 0) { shown++; at = i; } }
  check('leak: COMPARE FUEL QUANTITY once, after 400 lb', shown === 1 && at >= 1190 && at <= 1210, `shown ${shown} at ${at} s`);
  gauge += 400;                                                           // e.g. the gauge settles back (sloshing)
  const r = st({ run: [true, true], ff: [1200, 1200], onGround: false }, 1);
  check('difference back below 1.5 % BOW: message cleared', r < 0);
  // pilot fuel flow replaces the sensed one in the count-down, not in fuel used
  fm.ffPilot = 3000; const f1 = fm.fuelLb()!, u1 = fm.usedTot();
  st({ run: [true, true], ff: [1200, 1200], onGround: false }, 600, [1200, 1200], true);
  check('pilot FF 3000: FMS fuel -500 in 10 min, fuel used +400 (sensed)', near(fm.fuelLb(), f1 - 500, 1) && near(fm.usedTot(), u1 + 400, 1), `${(f1 - fm.fuelLb()!).toFixed(1)} / ${(fm.usedTot() - u1).toFixed(1)}`);
  fm.ffPilot = null;
  // manual fuel entry: counted down, no COMPARE
  pf.fuel = 4000; let any = 0;
  for (let i = 0; i < 600; i++) { gauge -= 2; if (st({ run: [true, true], ff: [1200, 1200], onGround: false }, 1) > 0) { any++; } }
  check('manual fuel 4000: counted down 400 in 10 min, COMPARE inhibited', near(pf.fuel, 3600, 1) && any === 0, `${pf.fuel!.toFixed(1)}`);
  pf.fuel = null;
  // landing, shutdown: back to the gauge
  st({ run: [true, false], ff: [300, 0], onGround: true }, 1);
  check('on the ground, one engine shut down: FMS fuel = gauge again', near(fm.fuelLb(), gauge, 0.01) && !fm.counting);
  // power-up on the ground resets fuel used; in the air it does not
  fm.powerUp(false); check('power-up in the air keeps fuel used', fm.usedTot() > 2000);
  fm.powerUp(true); check('power-up on the ground: fuel used 0', fm.usedTot() === 0);
  // a sim-time jump (flight reload, time change) is not integrated and restarts from the gauge
  st({ run: [true, true], ff: [1200, 1200], onGround: false }, 10);
  const before = fm.fuelLb()!; t += 3600; gauge = 3000;
  st({ run: [true, true], ff: [1200, 1200], onGround: false }, 1, [1200, 1200], false);
  check(`jump > ${FUEL.MAX_DT} s: no burn integrated, synced to the gauge`, near(fm.fuelLb(), 3000, 0.01) && fm.usedTot() < 10, `${before.toFixed(0)} -> ${fm.fuelLb()}`);
  // air spawn: counting from the first update
  const fm2 = new FuelMgt(new Perf(false));
  fm2.update({ simSec: 10, gaugeLb: 5000, ff: [1000, 1000], run: [true, true], onGround: false });
  fm2.update({ simSec: 11, gaugeLb: 5000, ff: [1000, 1000], run: [true, true], onGround: false });
  check('air spawn: starts at the gauge and counts down', fm2.counting && near(fm2.fuelLb(), 5000 - 2000 / 3600, 0.01));
  check('specific range format', fmtSr(0.1449) === '.145' && fmtSr(1.234) === '1.23' && fmtSr(null) === '----' && fmtSr(0) === '----');
}

// ------------------------------------------------------------------------------------------------ CDU pages
const ac = { lat: 45.0, lon: -93.0, gnd: false, gs: 470, alt: 31000, tas: 420 };
const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => 90, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => 250, tas: () => ac.tas, vs: () => 0, hdgTrue: () => 90, windDir: () => 270, windSpd: () => 25,
};
const sim: SimData = {
  nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => 12670, grossLb: () => 29870, windDirTrue: () => 270, windSpd: () => 25, hdgMag: () => 88,
  trkMag: () => 90, gs: () => ac.gs, cas: () => 250, tas: () => ac.tas, mach: () => 0.6, palt: () => 31000, balt: () => 31000, vs: () => 0, sat: () => -45,
  isa: () => 0, tat: () => -25, ffLbh: () => 3250,
};
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 9, 20, 12), lastPos: () => null, nearAirport: async () => null });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(5); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const shots: { title: string; rows: unknown }[] = [];
  const show = (title: string): string => { const g = c.render(), t = g.toText(true); console.log(`\n=== ${title}\n${t}`); shots.push({ title, rows: JSON.parse(JSON.stringify(g.rows)) }); return t; };
  const line = (n: number): string => c.render().rows[n - 1].map(x => x.ch).join('');
  const styl = (n: number): string => c.render().toText(true).split('\n')[n - 1];
  const fm = fms.fuelMgt, pf = fms.perf;
  pf.fuel = null; pf.tail = ''; pf.bow = null; pf.cargo = null; pf.pax = null; pf.confirmed = false; pf.initCrz = null;
  let t = 100;
  const tick = (gauge: number, ff: [number, number]): void => { t += 1; fm.update({ simSec: t, gaugeLb: gauge, ff, run: [true, true], onGround: ac.gnd }); };
  tick(12670, [1625, 1625]); tick(12670, [1625, 1625]);                 // counting: 12670 - 3250 lb/h x 1 s = 12669.1
  fms.ext.fuelLb = 12670;                                                 // the gauge (FmsInstrument sets it)

  await key('PERF', 'NEXT'); show('PERF INDEX 2/2');
  await key('L3'); show('FUEL MGT 1/2 (perf not initialised)');
  check('PERF INDEX 2/2 3L -> FUEL MGT-LB 1/2', line(1).includes('FUEL MGT-LB') && line(1).includes('1/2'), line(1));
  check('1L dashes before PERF INIT is complete', line(3).startsWith('-----'), line(3));
  check('1R sensed fuel flow 3250 small', line(3).trimEnd().endsWith('3250') && /c{4}$/.test(styl(3).trimEnd()), styl(3));
  check('speeds GS 470 / TAS 420 large', line(5).startsWith('470') && line(5).trimEnd().endsWith('420') && styl(5).includes('CCC'), line(5));
  check('specific ranges .145 / .129 NM/LB (fig 5-48)', line(7).startsWith('.145NM/LB') && line(7).trimEnd().endsWith('.129NM/LB'), line(7));
  check('labels as fig 5-48', line(2).includes('FUEL') && line(2).includes('FUEL FLOW') && line(4).includes('GRD<----SPEED---->TRUE') && line(6).includes('GRD<----SP RNG---->AIR'), line(4) + '|' + line(6));
  // initialise the performance function
  pf.tail = 'D-BDXA'; pf.initCrz = 31000; pf.bow = 20500; pf.cargo = 500; pf.pax = 20; pf.confirmed = true; pf.changed();
  show('FUEL MGT 1/2 (perf initialised)');
  check('1L FMS fuel 12669 large (counted down from the gauge)', line(3).startsWith('12669') && styl(3).includes('CCCCC'), line(3));
  // pilot fuel flow
  await type('3000'); await key('R1'); show('pilot FF 3000');
  check('1R pilot fuel flow 3000 large, specific ranges follow it', fm.ffPilot === 3000 && line(3).trimEnd().endsWith('3000') && /CCCC$/.test(styl(3).trimEnd()) && line(7).startsWith('.157'), line(3) + '|' + line(7));
  await key('DEL', 'R1'); check('1R *DELETE*: back to the sensed flow', fm.ffPilot === null && line(3).trimEnd().endsWith('3250'), line(3));
  await key('DEL', 'R1'); check('1R *DELETE* with no pilot entry: INVALID DELETE', line(9).includes('INVALID DELETE'), line(9)); await key('CLR');
  await type('0'); await key('R1'); check('1R 0: INVALID ENTRY', line(9).includes('INVALID ENTRY') && fm.ffPilot === null); await key('CLRALL', 'CLR');
  // fuel entry -> PERF INIT
  await type('12000'); await key('L1'); show('1L entry 12000');
  check('1L entry: PERF INIT fuel 12000 (pilot entry)', pf.fuel === 12000 && line(3).startsWith('12000') && pf.entered.has('fuel'), line(3));
  await key('PERF', 'L1'); for (let i = 0; i < 4 && !line(1).includes('4/4'); i++) { await key('NEXT'); }
  show('PERF INIT 4/4 after the FUEL MGT entry');
  check('PERF INIT 4/4 shows the same fuel (large)', line(5).startsWith('12000') && line(5).includes('(12670)'), line(5));
  check('gross weight from it: 20500 + 12000 + 500 + 20 x 170 = 36400', line(7).includes('36400'), line(7));
  await key('PERF', 'NEXT', 'L3');
  await key('DEL', 'L1'); show('1L *DELETE*');
  check('1L *DELETE*: dashes, performance de-initialised (VNAV drops)', pf.fuel === null && !pf.confirmed && !pf.ok() && line(3).startsWith('-----'), line(3));
  check('PERF INIT shows CONFIRM INIT again', (await (async () => { await key('PERF', 'L1'); for (let i = 0; i < 4 && !line(1).includes('4/4'); i++) { await key('NEXT'); } return line(8).includes('CONFIRM INIT'); })()), line(8));
  await key('R4'); check('CONFIRM INIT: performance initialised again', pf.ok());
  // page 2
  await key('PERF', 'NEXT', 'L3', 'NEXT'); show('FUEL MGT 2/2');
  fm.used = [6011, 5940];
  const p2 = show('FUEL MGT 2/2 (fig 5-49 values)'); void p2;
  check('2/2 title / header', line(1).includes('FUEL MGT-LB') && line(1).includes('2/2') && line(2).includes('ENG') && line(2).includes('FLOW<-FUEL->USED'), line(2));
  check('2/2 engine 1: 1625 / 6011', /^\s+1\s+1625\s+6011\s*$/.test(line(3)), line(3));
  check('2/2 engine 2: 1625 / 5940', /^\s+2\s+1625\s+5940\s*$/.test(line(4)), line(4));
  check('2/2 total: 3250 / 11951, no APU line', /^\s+TOT\s+3250\s+11951\s*$/.test(line(7)) && line(5).trim() === '', line(7));
  check('2/2 flows under FLOW, used under USED', line(2).indexOf('FLOW') + 3 === line(3).lastIndexOf('5', 12) && line(2).indexOf('USED') + 3 === line(3).trimEnd().length - 1, line(2) + '|' + line(3));
  await key('L4'); check('4L -> PERF INIT', line(1).includes('PERFORMANCE INIT'), line(1));
  // KG
  fms.ext.kg = true; await key('CLRALL', 'CLR', 'PERF', 'NEXT', 'L3'); show('FUEL MGT-KG 1/2');
  check('KG: title, fuel 5747 kg, FF 1474 kg/h, NM/KG', line(1).includes('FUEL MGT-KG') && line(3).startsWith('5747') && line(3).trimEnd().endsWith('1474') && line(7).includes('NM/KG'), line(3) + '|' + line(7));
  await type('1500'); await key('R1'); check('KG: pilot FF 1500 kg/h = 3307 lb/h', near(fm.ffPilot, 1500 / 0.45359237, 0.5), String(fm.ffPilot));
  fms.ext.kg = false; fm.ffPilot = null;
  // PROGRESS uses the FMS fuel and the FUEL MGT fuel flow
  pf.fuel = 10000; await key('PROG', 'NEXT'); show('PROGRESS 2/3 with FMS fuel');
  check('PROGRESS 2/3 FUEL QTY = FMS fuel 10000', line(5).includes('10000'), line(5));
  pf.fuel = null;
  if (process.env.CDU_SHOTS) { require('fs').writeFileSync(process.env.CDU_SHOTS, JSON.stringify(shots)); }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
