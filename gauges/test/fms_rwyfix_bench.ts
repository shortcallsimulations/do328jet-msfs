// v0.70 bench: approach runway fixes with a region (MSFS 2024 data, KDAB flight 2026-10-14: RW34 = R / K7 / KDAB / RW34) against a
// facility client that builds runway facilities with an empty region (as the SDK FacilityLoader does).  Without the fix the runway leg
// is never calculated (the MAP / missed approach sit at the FAF); with Fms.RWY_ICAO_FIX the leg ends at the threshold.
//   node fms_build.mjs fms_rwyfix_bench.ts /tmp/claude-0/b/fms_rwyfix_bench.js && node /tmp/claude-0/b/fms_rwyfix_bench.js
import './sim_shim';
import { EventBus, Facility, FacilityType, ICAO, IcaoValue, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, gcNm } from '../ts/src/fms/core/Fms';
import { FixtureNav, KBBB, client } from './fms_fixture';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: 45.0, lon: -93.0 }), gs: () => 0, trkTrue: () => 90, magvar: () => 0, altFt: () => 250,
  onGround: () => true, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 0, windSpd: () => 0,
};
// the fixture client the way the sim's loader behaves: a runway ICAO is resolved by airport + ident whatever its region, and the facility
// comes back under the loader's own ICAO (region '')
const exact = { getFacilities: client.getFacilities, getFacility: client.getFacility, tryGetFacility: client.tryGetFacility };
const simLike = async (i: IcaoValue): Promise<Facility | null> => {
  const [f] = await exact.getFacilities([i]); if (f || i.type !== 'R') { return f; }
  const [g] = await exact.getFacilities([ICAO.value('R', '', i.airport, i.ident)]); return g;
};
client.getFacilities = async (icaos: readonly IcaoValue[]) => Promise.all(icaos.map(simLike));
client.getFacility = async (_t: FacilityType, i: IcaoValue) => simLike(i);
client.tryGetFacility = async (_t: FacilityType, i: IcaoValue) => simLike(i);
// the approach's runway fix with a region, as the 2024 data base has it
const appr = (KBBB as unknown as { approaches: { finalLegs: { fixIcaoStruct: IcaoValue }[] }[] }).approaches[0];
const rwLeg = appr.finalLegs[appr.finalLegs.length - 1];
rwLeg.fixIcaoStruct = ICAO.value('R', 'K7', 'KBBB', 'RW30');
const thr = RunwayUtils.getOneWayRunwaysFromAirport(KBBB).find(r => r.designation === '30')!;

async function run(fix: boolean): Promise<{ ok: boolean; info: string; missOk: boolean }> {
  Fms.RWY_ICAO_FIX = fix;
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host, fix ? 'rwfix_on' : 'rwfix_off');   // own planner per run (planners are cached by id)
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  fms.activateArrival({ rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 }); await sleep(60);
  await fms.plan.calculate(0); await sleep(30);
  const p = fms.plan; let ri = -1;
  for (let i = 0; i < p.length; i++) { const l = p.tryGetLeg(i); if (l && l.name === 'RW30') { ri = i; } }
  if (ri < 0) { return { ok: false, info: 'no RW30 leg', missOk: false }; }
  const c = p.getLeg(ri).calculated;
  const n = c ? c.flightPath.length : -1, d = c && c.endLat !== undefined ? gcNm(c.endLat, c.endLon!, thr.latitude, thr.longitude) : 99;
  const m = p.tryGetLeg(ri + 1), mc = m && m.calculated;
  const md = mc && mc.flightPath.length ? gcNm(mc.flightPath[0].startLat, mc.flightPath[0].startLon, thr.latitude, thr.longitude) : 99;
  return { ok: n > 0 && d < 0.05, info: `RW30 vectors ${n}, end ${d.toFixed(2)} NM from the threshold; missed starts ${md.toFixed(2)} NM from it`, missOk: md < 0.3 };
}

(async () => {
  const a = await run(false);
  check('without the fix the runway leg is NOT calculated (reproduces the flight)', !a.ok, a.info);
  const b = await run(true);
  check('with the fix the runway leg ends at the threshold', b.ok, b.info);
  check('with the fix the missed approach starts at the runway', b.missOk, b.info);
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})();
