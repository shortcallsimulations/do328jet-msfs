// MFD map bench (FMS build 2): the FMS display model on the fixture route, flown with the SDK LNAV on a toy aircraft.
//   node fms_build.mjs map_bench.ts map_bench.js && node map_bench.js [dump dir]
// Checks the published legs (FROM on, paths sampled, arcs, missed approach + hold flags, constraints) and the XFER lat / lon text, and
// dumps {plan, sv} snapshots for pageshot/map_shot.py.
import './sim_shim';
import * as fs from 'fs';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { buildDispPlan } from '../ts/src/fms/core/MapPublisher';
import { parseLatLon } from '../ts/src/fms/core/Format';
import { LF, fmtLatLonEntry } from '../ts/src/shared/MapBus';
import { FixtureNav, KAAA } from './fms_fixture';

const ac = { lat: 45.0, lon: -93.0, hdg: 90, bank: 0, gs: 250, alt: 300, vs: 2000, t: 0 };
const host: FmsHost = {
  utcSec: () => 43200 + ac.t, pos: () => ({ lat: ac.lat, lon: ac.lon }), gs: () => ac.gs, trkTrue: () => ac.hdg, magvar: () => 0, altFt: () => ac.alt,
  onGround: () => false, ias: () => 200, tas: () => ac.gs, vs: () => ac.vs, hdgTrue: () => ac.hdg, windDir: () => 0, windSpd: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const out = process.argv[2] || '';
(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: 0 });
  await fms.insertAirway('J1', 'XYZ', fms.viaToIndex());
  fms.activateArrival({ rwy: '30', star: 0, starTrans: -1, appr: 0, apprTrans: 0 });
  fms.posInit = true;
  await fms.plan.calculate(0); await sleep(50);
  // ---- static checks on the full plan
  let d = buildDispPlan(fms, 1);
  console.log(d.legs.map(l => `${l.id || '-'}${l.f ? '[' + l.f + ']' : ''}:${l.p.length / 2}`).join(' '));
  check('legs published', d.legs.length >= 10, `${d.legs.length}`);
  check('active leg index', d.act >= 0 && d.act < d.legs.length, `act ${d.act} ${d.legs[d.act] && d.legs[d.act].id}`);
  const withPath = d.legs.filter(l => !(l.f & LF.DISC) && l.p.length >= 4).length;
  check('paths sampled', withPath >= d.legs.length - 3, `${withPath}/${d.legs.length}`);
  const missed = d.legs.filter(l => l.f & LF.MISSED);
  check('missed approach flagged', missed.length >= 2, missed.map(l => l.id).join(' '));
  check('hold flagged', d.legs.some(l => (l.f & LF.HOLD) && (l.f & LF.MISSED)));
  const hold = d.legs.find(l => l.f & LF.HOLD);
  check('hold path is a racetrack (many points)', !!hold && hold.p.length / 2 >= 20, hold ? `${hold.p.length / 2} pts` : '');
  const delta = d.legs.find(l => l.id === 'DELTA');
  check('DELTA AT 6000 constraint', !!delta && delta.ad === 1 && Math.abs(delta.alt - 6000) < 2, delta ? `${delta.ad} ${delta.alt}` : '');
  const turnLeg = d.legs.find(l => l.p.length / 2 >= 6 && !(l.f & LF.HOLD));
  check('an arc / long leg sampled', !!turnLeg, turnLeg ? `${turnLeg.id} ${turnLeg.p.length / 2} pts` : '');
  check('JSON size reasonable', JSON.stringify(d).length < 40000, `${JSON.stringify(d).length} B`);
  // ---- XFER text round trip (FMZ R4)
  for (const [la, lo] of [[45.2051, -92.5083], [-33.9461, 151.1772], [0.0001, -0.0001], [59.99999, 179.99999]]) {
    const t = fmtLatLonEntry(la, lo), p = parseLatLon(t);
    check(`XFER ${t}`, !!p && Math.abs(p.lat - la) < 0.002 && Math.abs(p.lon - lo) < 0.002, p ? `${p.lat.toFixed(4)} ${p.lon.toFixed(4)}` : 'parse failed');
  }
  // ---- fly and snapshot
  const g = new Guidance(bus, fms.planner, host);
  const dt = 0.5; const shots: Record<string, number> = { climb: 6 * 60, cruise: 17 * 60, approach: 1e9 };
  let fafT = 0;
  const dumps: Record<string, unknown> = {};
  for (let i = 0; i < 2400 * 2 && Object.keys(dumps).length < Object.keys(shots).length; i++) {
    ac.t += dt;
    (globalThis as any).__APPTIME = ac.t * 1000; const o = g.update(ac.t * 1000);
    fms.lnavDist = o.valid ? o.legRemain : null;
    if (o.valid) { const db = Math.max(-3 * dt, Math.min(3 * dt, o.bank - ac.bank)); ac.bank += db; }
    const v = ac.gs * 0.514444, rate = 9.80665 * Math.tan(ac.bank * Math.PI / 180) / v * 180 / Math.PI;
    ac.hdg = ((ac.hdg - rate * dt) % 360 + 360) % 360;
    const dd = ac.gs * dt / 3600 / 60;
    ac.lat += dd * Math.cos(ac.hdg * Math.PI / 180); ac.lon += dd * Math.sin(ac.hdg * Math.PI / 180) / Math.cos(ac.lat * Math.PI / 180);
    ac.alt = ac.t < 20 * 60 ? Math.min(15000, ac.alt + ac.vs * dt / 60) : Math.max(3500, ac.alt - 1500 * dt / 60);
    if (i % 20 === 0) { await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1)); }
    { const al = fms.plan.tryGetLeg(fms.plan.activeLateralLeg); if (!fafT && al && al.name === 'FAFPT') { fafT = ac.t; shots.approach = ac.t + 60; } }
    for (const [name, t] of Object.entries(shots)) {
      if (!dumps[name] && ac.t >= t) {
        await fms.plan.calculate(Math.max(0, fms.plan.activeLateralLeg - 1));
        d = buildDispPlan(fms, 2);
        const toD = fms.distToActive() || 0;
        dumps[name] = {
          plan: d, sv: {
            'PLANE LATITUDE': ac.lat, 'PLANE LONGITUDE': ac.lon, 'PLANE HEADING DEGREES TRUE': ac.hdg, 'PLANE HEADING DEGREES MAGNETIC': ac.hdg,
            'GPS GROUND TRUE TRACK': (ac.hdg + 4) % 360, 'GROUND VELOCITY': ac.gs, 'AIRSPEED TRUE': ac.gs + 12, 'AMBIENT TEMPERATURE': -21,
            'AMBIENT WIND DIRECTION': 250, 'AMBIENT WIND VELOCITY': 39, 'INDICATED ALTITUDE': Math.round(ac.alt),
            'AUTOPILOT ALTITUDE LOCK VAR:1': name === 'approach' ? 3000 : 17000, 'AUTOPILOT HEADING LOCK DIR:1': (ac.hdg + 25) % 360,
            'L:DO328_NAVSRC_1': 1, 'L:DO328_FMS_VALID': o.valid ? 1 : 0, 'L:DO328_FMS_DTK': Math.round(o.dtkTrue), 'L:DO328_FMS_XTK': Math.round(o.xtk * 100) / 100,
            'L:DO328_FMS_TO_DIST': Math.round(toD * 10) / 10, 'L:DO328_FMS_TO_ETE': Math.round(toD / ac.gs * 600) / 10, 'ATC ID': 'D-BJET',
          },
        };
        console.log(`snapshot ${name}: t ${(ac.t / 60).toFixed(1)} min, TO ${d.legs[d.act] && d.legs[d.act].id}, ${d.legs.length} legs, alt ${Math.round(ac.alt)}`);
      }
    }
  }
  check('three snapshots', Object.keys(dumps).length === 3, Object.keys(dumps).join(' '));
  if (out) { for (const [k, v] of Object.entries(dumps)) { fs.writeFileSync(`${out}/map_${k}.json`, JSON.stringify(v)); } }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})();
