// v0.84 bench (KCVG-KCLE 2026-10-19, squawk #28: the author re-entered the departure and arrival after the SimBrief import, LNAV then flew a
// ~200 deg circle on a duplicate fix).  FMZ POM 7-4 / 7-5: a procedure is linked to the flight plan at a common waypoint - no
// discontinuity; a waypoint inserted that already appears further on deletes what lies between (forward search).
//   node fms_build.mjs fms_reselect_bench.ts /tmp/claude-0/b/fms_reselect_bench.js && node /tmp/claude-0/b/fms_reselect_bench.js
import './sim_shim';
import { EventBus, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, FmsHost } from '../ts/src/fms/core/Fms';
import { FixtureNav, KAAA, W } from './fms_fixture';

const host: FmsHost = {
  utcSec: () => 12 * 3600, pos: () => ({ lat: 45.0, lon: -93.0 }), gs: () => 0, trkTrue: () => 90, magvar: () => 0, altFt: () => 250,
  onGround: () => true, ias: () => 0, tas: () => 0, vs: () => 0, hdgTrue: () => 90, windDir: () => 0, windSpd: () => 0,
};
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const sleep = (ms: number): Promise<void> => new Promise(r => setTimeout(r, ms));
const ids = (f: Fms): string => f.rows().map(r => r.kind === 'disc' ? 'DISC' : r.ident).join(' ');
const dupes = (f: Fms): string[] => { const r = f.rows().filter(x => x.kind !== 'disc').map(x => x.ident); return r.filter((x, i) => i > 0 && x === r[i - 1]); };

(async () => {
  const bus = new EventBus(() => ({ sendSyncedEvent() { /* local */ } }), false);
  const fms = new Fms(bus, new FixtureNav(), host);
  await fms.setOrigin('KAAA'); await fms.setDest('KBBB');
  fms.insertFix(W.ABC, fms.viaToIndex()); await fms.insertAirway('J1', 'XYZ', fms.viaToIndex()); fms.closePlan(); await sleep(50);
  const r09 = RunwayUtils.getOneWayRunwaysFromAirport(KAAA).find(r => r.designation === '09') || null;
  const dep = { proc: 0, rwyTrans: 0, enrTrans: 0 }, arr = { rwy: '30', star: 0, starTrans: 0, appr: 0, apprTrans: 0 };
  fms.activateDeparture(r09, dep); fms.activateArrival(arr); await sleep(50);
  const full = 'RW09 *ALT01 ALPHA ABC BRAVO CHARL XYZ DELTA FAFPT RW30';
  check('imported plan (SID linked at BRAVO, STAR at CHARL)', ids(fms) === full, ids(fms));
  // 1. the same SID / STAR selected again (the author: 're entered the arrival and departure')
  fms.activateDeparture(r09, { ...dep }); await sleep(30);
  check('SID re-selected: still linked at BRAVO, no discontinuity', ids(fms).replace(/\*ALT\d\d/, '*ALT01') === full, ids(fms));
  fms.activateArrival({ ...arr }); await sleep(30);
  check('STAR re-selected: still linked at CHARL, no discontinuity', ids(fms).replace(/\*ALT\d\d/, '*ALT01') === full, ids(fms));
  // 2. a SID ending elsewhere (no enroute transition: ends at ABC) -> discontinuity, as the POM says
  fms.activateDeparture(r09, { proc: 0, rwyTrans: 0, enrTrans: -1 }); await sleep(30);
  const withDisc = ids(fms);
  check('SID ending at ABC (not in the plan): DISCONTINUITY before CHARL', /ABC DISC CHARL/.test(withDisc), withDisc);
  // 3. the fix BEFORE the discontinuity typed into it: closes the discontinuity, no ABC ABC
  let di = fms.rows().findIndex(r => r.kind === 'disc');
  fms.insertFix(W.ABC, fms.rows()[di].index); await sleep(30);
  check('ABC entered into the DISC line after ABC: DISC closed, no duplicate', !/DISC/.test(ids(fms)) && dupes(fms).length === 0, ids(fms));
  // 4. the fix AFTER the discontinuity typed into it (the author's case: the link fix): forward search closes it, no CHARL CHARL
  fms.activateDeparture(r09, { ...dep }); await sleep(30);                                  // ends at BRAVO, no longer in the plan
  di = fms.rows().findIndex(r => r.kind === 'disc');
  check('BRAVO transition again (BRAVO no longer in the plan): DISCONTINUITY before CHARL', /BRAVO DISC CHARL/.test(ids(fms)), ids(fms));
  if (di >= 0) { fms.insertFix(W.CHARL, fms.rows()[di].index); await sleep(30); }
  check('CHARL entered into the DISC line before CHARL: DISC closed, no duplicate', !/DISC/.test(ids(fms)) && dupes(fms).length === 0, ids(fms));
  // 5. a fix inserted right after the same fix (ENR edit): no zero-length leg
  // 4b. the same SID once more: linked at its own link fix now (BRAVO) - no new discontinuity
  fms.activateDeparture(r09, { ...dep }); await sleep(30);
  check('same SID again after the DISC was closed: no discontinuity', !/DISC/.test(ids(fms)), ids(fms));
  const ci = fms.rows().findIndex(r => r.ident === 'CHARL');
  fms.insertFix(W.CHARL, fms.rows()[ci].index + 1); await sleep(30);
  check('CHARL inserted after CHARL: no duplicate', dupes(fms).length === 0, ids(fms));
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
