// v1.94 PERF PLAN + WIND/TEMP bench (FMZ-2000 POM A28-1146-133 p. 5-31..5-34, figs 5-25..5-27; methods p. 5-10 / 5-25 / 5-26).
// Run from sys/test:  node fms_build.mjs fms_perfplan_bench.ts fms_perfplan_bench.js && CDU_SHOTS=/tmp/pp.json node fms_perfplan_bench.js
import './sim_shim';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Cdu } from '../ts/src/fms/cdu/Cdu';
import { Pages } from '../ts/src/fms/cdu/Pages';
import { SimData } from '../ts/src/fms/cdu/pages/Prog';
import { Vnav, VnavIn } from '../ts/src/fms/core/Vnav';
import { PP, WindTemp, aKt, blendWt, clbK, isaC, perfPlan, sensedW, tasOf } from '../ts/src/fms/core/PerfPlan';
import { fmtFuelK, parseAltEntry, planInput } from '../ts/src/fms/cdu/pages/PerfPlan';
import { Perf } from '../ts/src/fms/core/Perf';
import { FixtureNav, KAAA } from './fms_fixture';

let fails = 0, n = 0;
const check = (name: string, ok: boolean, info = ''): void => { n++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const near = (a: number | null | undefined, b: number, tol: number): boolean => a !== null && a !== undefined && Math.abs(a - b) <= tol;

const ac = { lat: 45.0, lon: -93.0, gnd: true, gs: 0, alt: 250, tas: 0, wd: 270, ws: 0 };
const host: FmsHost = {
  utcSec: () => 14 * 3600, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => 90, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => ac.gnd, ias: () => (ac.gnd ? 0 : 250), tas: () => ac.tas, vs: () => 0, hdgTrue: () => 90, windDir: () => ac.wd, windSpd: () => ac.ws,
};
const sx = { sat: 15, ff: 0 };
const sim: SimData = {
  nav: () => ({ id: '', mhz: 0, auto: false }), fuelLb: () => 6000, grossLb: () => 29870, windDirTrue: () => ac.wd, windSpd: () => ac.ws, hdgMag: () => 90,
  trkMag: () => 90, gs: () => ac.gs, cas: () => 250, tas: () => ac.tas, mach: () => 0.5, palt: () => ac.alt, balt: () => ac.alt, vs: () => 0, sat: () => sx.sat,
  isa: () => 0, tat: () => sx.sat, ffLbh: () => sx.ff,
};

(async () => {
  // ------------------------------------------------------------------------------------------------ pure functions
  check('ISA: 15 C at sea level, -56.5 C at / above the tropopause', near(isaC(0), 15, 1e-9) && near(isaC(36089), -56.5, 0.05) && isaC(41000) === -56.5);
  check('speed of sound 661.5 kt at 15 C', near(aKt(15), 661.47, 0.05), aKt(15).toFixed(2));
  check('TAS of 250 KCAS at 10,000 ft ISA ~ 288 kt', near(tasOf(250, 10000, 0), 288.5, 1.0), tasOf(250, 10000, 0).toFixed(1));
  check('TAS +20 C ISA ~ +3.6 % at fixed Mach (POM 5-34 "roughly 5 % for +20 C")', near(tasOf(250, 30000, 20) / tasOf(250, 30000, 0), 1.0434, 0.005), (tasOf(250, 30000, 20) / tasOf(250, 30000, 0)).toFixed(4));
  check('sensed blend 100 % / 50 % at 200 NM / 20 % at 400 NM (POM 5-34)', sensedW(0) === 1 && near(sensedW(200), 0.5, 1e-12) && near(sensedW(400), 0.2, 1e-12));
  check('climb FF factor 2.6 at SL, 2.0 at FL150, 1.4 at FL300 and above', near(clbK(0), 2.6, 1e-9) && near(clbK(15000), 2.0, 1e-9) && near(clbK(35000), 1.4, 1e-9));
  check('fuel format: thousands, one decimal; kg', fmtFuelK(16480, false) === '16.5' && fmtFuelK(6000, true) === '2.7' && fmtFuelK(null, false) === '--.-');
  check('altitude entries FL370 / 370 / 37000 / 9500; 46000 and 3-letter rejected', parseAltEntry('FL370') === 37000 && parseAltEntry('370') === 37000 &&
    parseAltEntry('37000') === 37000 && parseAltEntry('9500') === 9500 && parseAltEntry('46000') === null && parseAltEntry('ABC') === null);
  // wind model
  {
    const pf = new Perf(false); const wt = new WindTemp(); const legs = [{}, {}, {}, {}] as never[];
    const env = { perf: pf, wt, legs, airborne: false, acAltFt: 0, sensed: null };
    check('no entry: zero wind, ISA', blendWt(env, 2, 20000, 0).spd === 0 && near(blendWt(env, 2, 20000, 0).sat, isaC(20000), 1e-9));
    pf.wind = { dir: 270, spd: 60, alt: 30000 }; pf.isa = 10;
    const a = blendWt(env, 1, 15000, 0), b = blendWt(env, 1, 33000, 0);
    check('average entry: ramped to 30 kt at half the entered altitude, 60 kt above it; ISA +10', near(a.spd, 30, 1e-6) && near(a.dir, 270, 1e-6) && near(b.spd, 60, 1e-6) && near(a.isaDev, 10, 1e-9));
    wt.set(legs[2], { altFt: 20000, dir: 90, spd: 40, tempC: -30 });
    const c1 = blendWt(env, 1, 20000, 0), c2 = blendWt(env, 2, 20000, 0), c3 = blendWt(env, 3, 25000, 0);
    check('waypoint entry: replaces the average from its waypoint on (applied forward)', near(c1.spd, 40, 1e-6) && near(c1.dir, 270, 1e-6) && near(c2.dir, 90, 1e-6) && near(c2.spd, 40, 1e-6) && near(c3.dir, 90, 1e-6));
    check('waypoint temperature kept as its ISA deviation (-30 C at 20,000 ft = ISA +4.6)', near(c2.isaDev, -30 - isaC(20000), 1e-9) && near(c3.sat, isaC(25000) + (-30 - isaC(20000)), 1e-9));
    const env2 = { ...env, airborne: true, acAltFt: 20000, sensed: { dir: 270, spd: 40, sat: isaC(20000) } };
    const s0 = blendWt(env2, 3, 20000, 0), s2 = blendWt(env2, 3, 20000, 200);
    check('sensed wind 100 % at the aircraft, 50 / 50 at 200 NM (opposite winds cancel)', near(s0.spd, 40, 1e-6) && near(s0.dir, 270, 1e-6) && near(s2.spd, 0, 1e-6));
    wt.set(legs[2], null); check('entry cleared: back to the average', near(blendWt(env, 3, 33000, 0).spd, 60, 1e-6));
  }

  // ------------------------------------------------------------------------------------------------ flight plan + pages
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  fms.posInit = true;
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
  await fms.insertAirway('J1', 'XYZ', fms.viaToIndex());
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  await fms.plan.calculate(0); await sleep(50);
  const pf = fms.perf;
  const vin: VnavIn = {
    alt: () => ac.alt, vs: () => 0, cas: () => 250, mach: () => 0.4, gs: () => ac.gs, sel: () => 15000, selSet: () => true,
    apVert: () => 0, simCap: () => false, lnav: () => true, vnavOn: () => false, flchN: () => 0, fmsSrc: () => true,
    gearDown: () => false, flapIdx: () => 0, onGround: () => ac.gnd, ga: () => false, idle: () => false,
  };
  const v = new Vnav(fms, pf, vin); fms.vnav = v;
  const pages = new Pages({ sim, guid: () => null, dateMs: () => Date.UTC(2026, 10, 18, 14), lastPos: () => null, nearAirport: async () => null });
  const c = new Cdu(fms, pages); pages.cdu = c;
  const settle = async (): Promise<void> => { for (let i = 0; i < 100 && c.busy; i++) { await sleep(5); } await sleep(5); };
  const key = async (...ks: string[]): Promise<void> => { for (const k of ks) { c.key(k); await settle(); } };
  const type = async (s: string): Promise<void> => { for (const ch of s) { c.key(ch); } await settle(); };
  const shots: { title: string; rows: unknown }[] = [];
  const show = (title: string): string => { const g = c.render(), t = g.toText(true); console.log(`\n=== ${title}\n${t}`); shots.push({ title, rows: JSON.parse(JSON.stringify(g.rows)) }); return t; };
  const line = (k: number): string => c.render().rows[k - 1].map(x => x.ch).join('');
  const styl = (k: number): string => c.render().toText(true).split('\n')[k - 1];
  // fuel: the gauge, engines off on the ground
  let t = 100; const fm = fms.fuelMgt;
  const tick = (gauge: number, ff: [number, number], run: [boolean, boolean]): void => { t += 1; fm.update({ simSec: t, gaugeLb: gauge, ff, run, onGround: ac.gnd }); };
  tick(6000, [0, 0], [false, false]);

  // before PERF INIT: dashes
  await key('PERF', 'L2'); show('PERF PLAN before PERF INIT');
  check('PERF INDEX 2L -> PERF PLAN 1/n', line(1).includes('PERF PLAN') && /1\/\d/.test(line(1)), line(1));
  check('fig 5-25 labels: FROM / FUEL/ETE, TO; FROM = the departure runway on the ground', line(2).includes('FROM') && line(2).includes('FUEL/ETE') && line(4).includes('TO') && line(3).startsWith('RW09'), line(2) + '|' + line(3));
  check('before PERF INIT: fuel / ETE dashes', line(5).includes('--.-/--+--'), line(5));
  check('W/T prompts on the waypoint lines, PERF INIT at 4L, nothing at 4R (PERF DATA = FULL PERF)', line(3).trimEnd().endsWith('W/T▶') && line(5).trimEnd().endsWith('W/T▶') &&
    line(8).startsWith('◀PERF INIT') && !line(8).includes('PERF DATA'), line(8));
  // PERF INIT complete (CURRENT GS/FF)
  pf.tail = 'D-BJET'; pf.initCrz = 15000; pf.crzAlt = 15000; pf.bow = 21000; pf.cargo = 500; pf.pax = 20; pf.confirmed = true; pf.changed();
  v.compute(); await sleep(10);
  const x0 = planInput(fms, pages.windTempEnt, sim)!;
  const pts0 = perfPlan(x0);
  const dest = pts0[pts0.length - 1];
  check('plan points: FROM (departure runway) ... destination runway RW30 last, missed approach not included', pts0[0].isFrom && pts0[0].ident === 'RW09' && dest.isDest && dest.ident === 'RW30', pts0.map(p => p.ident).join(' '));
  check('GS/FF on the ground: default groundspeed 300 kt (ETE = distance / 300)', pts0.slice(1).every(p => p.cumNm === null || near(p.eteMin, p.cumNm / PP.PLAN_KT * 60, 1e-6)), `${dest.cumNm!.toFixed(1)} NM -> ${dest.eteMin!.toFixed(1)} min`);
  check('GS/FF engines off: no fuel flow -> fuel stays 6000 (current conditions only, POM 5-26)', pts0.every(p => near(p.fuelLb, 6000, 0.01)));
  show('PERF PLAN 1 (GS/FF, ground)');
  const ete = (m: number): string => `${String(Math.floor(Math.round(m) / 60)).padStart(2, '0')}+${String(Math.round(m) % 60).padStart(2, '0')}`;
  check('page 1: FROM RW09 6.0/ (no ETE), TO line fuel/ETE large green', line(3).startsWith('RW09') && line(3).includes('6.0/') && !/\d\+\d/.test(line(3)) &&
    line(5).includes(`6.0/${ete(pts0[1].eteMin!)}`) && styl(5).includes('GGG'), line(3) + '|' + line(5));
  const npg = Math.ceil(pts0.length / 3);
  await key('NEXT'); show('PERF PLAN 2');
  check('NEXT: page 2 lists the next three waypoints without labels', line(1).includes(`2/${npg}`) && line(3).startsWith(pts0[3].ident.substring(0, 6)) && line(2).trim() === '', line(1) + '|' + line(3));
  for (let i = 2; i < npg; i++) { await key('NEXT'); }
  show('PERF PLAN last page'); check('last page shows the destination', c.render().rows.some(r => r.map(x => x.ch).join('').startsWith(dest.ident.substring(0, 6))));
  await key('NEXT'); check('NEXT wraps to 1', line(1).includes(`1/${npg}`));
  await key('PREV'); check('PREV wraps to the last page', line(1).includes(`${npg}/${npg}`));
  // ACTIVE FLT PLAN 4R (on the ground, arrival already in: PERF PLAN once the performance is initialised)
  await key('FPL'); show('ACTIVE FLT PLAN');
  check('ACTIVE FLT PLAN 4R shows PERF PLAN', line(8).includes('PERF PLAN'), line(8));
  await key('R4'); check('FPL 4R -> the PERF PLAN page (was PERF INDEX)', line(1).includes('PERF PLAN'), line(1));
  // engines running: sensed FF
  tick(6000, [600, 600], [true, true]); tick(6000, [600, 600], [true, true]);
  const pts1 = perfPlan(planInput(fms, pages.windTempEnt, sim)!);
  const d1 = pts1[pts1.length - 1];
  check('GS/FF taxi: fuel - FF x ETE (1200 lb/h)', near(d1.fuelLb, fm.fuelLb()! - 1200 * d1.eteMin! / 60, 0.01), `${d1.fuelLb!.toFixed(0)} lb at ${d1.eteMin!.toFixed(1)} min`);
  // airborne, GS 240
  ac.gnd = false; ac.gs = 240; ac.alt = 8000; ac.tas = 260; ac.lat = 45.05; ac.lon = -92.9; ac.ws = 45; ac.wd = 270;
  for (let i = 0; i < 3; i++) { tick(5900, [900, 900], [true, true]); }
  await fms.plan.calculate(0);
  const pts2 = perfPlan(planInput(fms, pages.windTempEnt, sim)!);
  const to2 = pts2.find(p => p.isTo)!, d2 = pts2[pts2.length - 1];
  check('GS/FF airborne: current groundspeed 240 (ETE = distance from present position / 240)', near(to2.eteMin, to2.cumNm! / 240 * 60, 1e-6) && near(d2.eteMin, d2.cumNm! / 240 * 60, 1e-6), `${d2.cumNm!.toFixed(1)} NM`);
  check('GS/FF airborne: FUEL MGT fuel flow 1800', near(d2.fuelLb, fm.fuelLb()! - 1800 * d2.eteMin! / 60, 0.01));
  fm.ffPilot = 2400;
  check('GS/FF: a pilot fuel flow (FUEL MGT 1R) is used', near(perfPlan(planInput(fms, pages.windTempEnt, sim)!).pop()!.fuelLb, fm.fuelLb()! - 2400 * d2.eteMin! / 60, 0.01));
  fm.ffPilot = null;
  // PILOT SPD/FF
  pf.mode = 'SPDFF'; pf.crzFf = 1800; pf.changed(); v.compute(); await sleep(10);
  const x3 = planInput(fms, pages.windTempEnt, sim)!; const pts3 = perfPlan(x3); const d3 = pts3[pts3.length - 1];
  check('SPD/FF: predictions present and the fuel decreases along the plan', pts3.slice(1).every((p, i, a) => p.fuelLb !== null && p.eteMin !== null && (i === 0 || p.fuelLb! <= a[i - 1].fuelLb! + 1e-6)), pts3.map(p => `${p.ident}:${p.fuelLb?.toFixed(0)}`).join(' '));
  // a single level cruise leg by hand: FL150, cruise 280/.63 -> 280 KCAS, ISA, no wind
  {
    const pfx = new Perf(false); pfx.crzFf = 1800;
    const env = { perf: pfx, wt: new WindTemp(), legs: [{}, {}] as never[], airborne: false, acAltFt: 15000, sensed: null };
    const r = perfPlan({ mode: 'SPDFF', fuelLb: 5000, ffLbh: 0, gs: 0, airborne: false, acAltFt: 15000, startAltFt: 15000, crzAltFt: 15000, env,
      pts: [{ index: 0, ident: 'A', leg: env.legs[0], isFrom: true, isTo: false, isDest: false, cumNm: null, crsTrue: 90, altFt: 15000 },
        { index: 1, ident: 'B', leg: env.legs[1], isFrom: false, isTo: true, isDest: true, cumNm: 100, crsTrue: 90, altFt: 15000 }] });
    const tas = tasOf(280, 15000, 0);
    check('SPD/FF cruise leg: ETE = 100 NM / TAS(280 KCAS, FL150, ISA), fuel - 1800 lb/h x ETE', near(r[1].eteMin, 100 / tas * 60, 1e-6) && near(r[1].fuelLb, 5000 - 1800 * 100 / tas, 1e-6), `TAS ${tas.toFixed(1)}`);
    pfx.wind = { dir: 90, spd: 50, alt: 15000 };
    const r2 = perfPlan({ mode: 'SPDFF', fuelLb: 5000, ffLbh: 0, gs: 0, airborne: false, acAltFt: 15000, startAltFt: 15000, crzAltFt: 15000, env,
      pts: [{ index: 0, ident: 'A', leg: env.legs[0], isFrom: true, isTo: false, isDest: false, cumNm: null, crsTrue: 90, altFt: 15000 },
        { index: 1, ident: 'B', leg: env.legs[1], isFrom: false, isTo: true, isDest: true, cumNm: 100, crsTrue: 90, altFt: 15000 }] });
    check('SPD/FF: a 50 kt headwind (wind from 090 on a 090 track) -> GS = TAS - 50', near(r2[1].eteMin, 100 / (tas - 50) * 60, 1e-6), `${r2[1].eteMin!.toFixed(2)} min`);
    const r3 = perfPlan({ mode: 'SPDFF', fuelLb: 5000, ffLbh: 0, gs: 0, airborne: false, acAltFt: 0, startAltFt: 0, crzAltFt: 15000, env: { ...env, perf: (() => { const q = new Perf(false); q.crzFf = 1800; return q; })() },
      pts: [{ index: 0, ident: 'A', leg: env.legs[0], isFrom: true, isTo: false, isDest: false, cumNm: null, crsTrue: 90, altFt: 0 },
        { index: 1, ident: 'B', leg: env.legs[1], isFrom: false, isTo: true, isDest: true, cumNm: 40, crsTrue: 90, altFt: 15000 }] });
    const ffAvg = (5000 - r3[1].fuelLb!) / (r3[1].eteMin! / 60);
    check('SPD/FF climb leg (SL -> FL150): the climb fuel flow factor applies (average ~2.3 x CRZ FF)', ffAvg > 1800 * 2.0 && ffAvg < 1800 * 2.6, `${ffAvg.toFixed(0)} lb/h`);
  }
  // WIND/TEMP page from the PERF PLAN W/T prompt
  await key('PERF', 'L2'); await key('R2'); show('WIND/TEMP (from TO line)');
  const wpk = pts3[1];
  check('W/T 2R -> WIND/TEMP 2/n for that waypoint; RETURN at 1R', line(1).includes('WIND/TEMP') && line(1).includes(`2/${pts3.length}`) && line(3).startsWith(wpk.ident) && line(2).includes('RETURN▶'), line(1) + '|' + line(3));
  check('labels WAYPOINT / ALTITUDE / WIND / TEMP (fig 5-26); no CLEAR / ENTER yet', line(2).includes('WAYPOINT') && line(4).includes('ALTITUDE') && line(4).includes('WIND') && line(6).includes('TEMP') &&
    !line(8).includes('CLEAR') && !line(8).includes('ENTER'), line(8));
  check('blended wind / temperature shown small (dddT/ss, sDD°C)', /\d{3}T\/\d+\s*$/.test(line(5)) && /[+-]\d+°C\s*$/.test(line(7)), line(5) + '|' + line(7));
  await type('270/45'); await key('R2'); show('wind typed');
  check('wind entry inverse, no ENTER without an altitude (POM 5-33); CLEAR at 4L upon any entry (fig 5-27)', line(5).includes('270T/45') && !line(8).includes('ENTER') && line(8).startsWith('◀CLEAR'), line(8));
  await type('FL140'); await key('L2'); await type('M25'); await key('R3'); show('altitude + temp typed');
  check('altitude + wind + temp entered: CLEAR 4L + ENTER 4R (14000 below the transition altitude)', line(5).startsWith('14000') && line(7).includes('-25°C') && line(8).startsWith('◀CLEAR') && line(8).trimEnd().endsWith('ENTER▶'), line(8));
  await key('R4'); show('ENTER');
  const e = pages.windTempEnt.get(wpk.leg);
  check('ENTER stores the entry on that waypoint', !!e && e.altFt === 14000 && e.dir === 270 && e.spd === 45 && e.tempC === -25);
  check('after ENTER: CLEAR at 4L, ENTER gone; entered values large', line(8).startsWith('◀CLEAR') && !line(8).includes('ENTER') && /C{4}/.test(styl(5)), line(8));
  await key('NEXT'); show('WIND/TEMP next waypoint');
  check('NEXT: the next waypoint shows the entry applied forward (270T/45 blend, no CLEAR there)', line(1).includes(`3/${pts3.length}`) && !line(8).includes('CLEAR') && /27\dT\/4\d/.test(line(5)), line(5) + '|' + line(8));
  await key('PREV', 'L4'); check('CLEAR removes the entry', pages.windTempEnt.get(wpk.leg) === null && !line(8).includes('CLEAR'));
  await type('300/20'); await key('R2', 'L4');
  check('CLEAR with a pending (not ENTERed) wind: back to the predicted values, nothing stored', !line(5).includes('300T/20') && !line(8).includes('CLEAR') && pages.windTempEnt.get(wpk.leg) === null, line(5) + '|' + line(8));
  await type('999/10'); await key('R2'); check('wind 999/10: INVALID ENTRY', line(9).includes('INVALID ENTRY')); await key('CLRALL', 'CLR');
  await type('FL500'); await key('L2'); check('altitude FL500: INVALID ENTRY', line(9).includes('INVALID ENTRY')); await key('CLRALL', 'CLR');
  await key('R1'); check('RETURN -> PERF PLAN', line(1).includes('PERF PLAN'), line(1));
  await type('5'); await key('R1'); check('entries on PERF PLAN: NO INPUT ALLOWED', line(9).includes('NO INPUT ALLOWED')); await key('CLRALL', 'CLR');
  await key('L4'); check('4L -> PERF INIT', line(1).includes('PERFORMANCE INIT'), line(1));
  await key('NEXT', 'NEXT'); show('PERF INIT 3/4 (PERF PLAN prompt)');
  check('PERF INIT 3/4: PERF PLAN prompt at 4L (POM fig 5-19, p. 5-24)', line(1).includes('3/4') && line(8).startsWith('◀PERF PLAN'), line(1) + '|' + line(8));
  await key('L4'); check('PERF INIT 3/4 4L -> PERF PLAN', line(1).includes('PERF PLAN') && line(1).includes('1/'), line(1));
  await key('PERF', 'L2');
  // KG
  fms.ext.kg = true; show('PERF PLAN kg');
  check('kg: fuel in thousands of kg', line(3).includes(`${fmtFuelK(fm.fuelLb(), true)}/`), line(3));
  fms.ext.kg = false;
  if (process.env.CDU_SHOTS) { require('fs').writeFileSync(process.env.CDU_SHOTS, JSON.stringify(shots)); }
  console.log(`${n} checks, ` + (fails ? `${fails} FAILED` : 'ALL PASS')); if (fails) { process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
