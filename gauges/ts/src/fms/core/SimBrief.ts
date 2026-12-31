// DO328JET FMS - SimBrief OFP import as the FMZ datalink flight plan uplink (POM sec. 6 'Datalink flight plan', spec_B rules 32-40):
// only the route and the procedure NAMES are uplinked; the FMS builds SID / STAR legs from its own (the sim's) data base.
// API: https://www.simbrief.com/api/xml.fetcher.php?username=<user>|userid=<id>&json=1 (latest OFP of that pilot).
// the author (2026-10-08): 'Would like to either do sim brief import or manual entry.'
import { Facility, RunwayUtils } from '@microsoft/msfs-sdk';
import { Fms, gcNm } from './Fms';
import { isAirport } from './NavData';
import { CEILING } from './Perf';

import type { Uplink, UplinkFix } from '../../shared/Ofp';
// v0.45: OFP fetch / parse moved to shared/Ofp.ts (also used by the EFB SimBrief app); re-exported for the CDU pages
export type { Uplink, UplinkFix } from '../../shared/Ofp';
export { fetchSimBrief, parseOfp, uplinkRows } from '../../shared/Ofp';

/** build the active flight plan from an uplink; returns warnings (procedures not found in the sim's data base) */
export async function loadUplink(fms: Fms, u: Uplink): Promise<string[]> {
  const warn: string[] = [];
  fms.clear();
  let m = await fms.setOrigin(u.origin); if (m) { return [m]; }
  m = await fms.setDest(u.dest); if (m) { return [m]; }
  const near = async (fx: UplinkFix): Promise<Facility | null> => {
    const l = await fms.nav.search(fx.ident); if (!l.length) { return null; }
    if (!isFinite(fx.lat)) { return l[0]; }
    return l.slice().sort((a, b) => gcNm(fx.lat, fx.lon, a.lat, a.lon) - gcNm(fx.lat, fx.lon, b.lat, b.lon))[0];
  };
  // enroute: DCT fixes inserted, airway runs as AWY.EXIT from the previous fix
  const f = u.fixes; let k = 0;
  while (k < f.length) {
    const fx = f[k];
    if (k > 0 && fx.via !== 'DCT' && !(k === f.length - 1 && fx.proc && u.star)) {
      let e = k; while (e + 1 < f.length && f[e + 1].via === fx.via) { e++; }
      const r = await fms.insertAirway(fx.via, f[e].ident, fms.viaToIndex());
      if (r) {                                                         // airway not in the data base: the fixes one by one
        for (let i = k; i <= e; i++) { const fac = await near(f[i]); if (fac) { fms.insertFix(fac, fms.viaToIndex()); } else { warn.push(f[i].ident); } }
      }
      k = e + 1; continue;
    }
    const fac = await near(fx);
    if (fac) { fms.insertFix(fac, fms.viaToIndex()); } else { warn.push(fx.ident); }
    k++;
  }
  fms.closePlan();
  // procedures from the data base
  const oa = fms.origin, da = fms.dest;
  if (oa && isAirport(oa)) {
    const rwy = u.depRwy ? RunwayUtils.getOneWayRunwaysFromAirport(oa).find(r => r.designation === u.depRwy.padStart(2, '0') || r.designation === u.depRwy) || null : null;
    const si = u.sid ? oa.departures.findIndex(d => d.name.toUpperCase() === u.sid) : -1;
    if (u.sid && si < 0) { warn.push('SID ' + u.sid); }
    if (rwy || si >= 0) {
      const dep = si >= 0 ? oa.departures[si] : null;
      const rt = dep && rwy ? dep.runwayTransitions.findIndex(t => RunwayUtils.getRunwayNameString(t.runwayNumber, t.runwayDesignation, true) === rwy.designation) : -1;
      const et = dep ? dep.enRouteTransitions.findIndex(t => t.name.toUpperCase() === u.sidTrans) : -1;
      fms.activateDeparture(rwy, dep ? { proc: si, rwyTrans: rt, enrTrans: et } : null);
    }
  }
  if (da && isAirport(da) && (u.star || u.arrRwy)) {
    const st = u.star ? da.arrivals.findIndex(a => a.name.toUpperCase() === u.star) : -1;
    if (u.star && st < 0) { warn.push('STAR ' + u.star); }
    const tr = st >= 0 ? da.arrivals[st].enRouteTransitions.findIndex(t => t.name.toUpperCase() === u.starTrans) : -1;
    if (st >= 0) { fms.activateArrival({ rwy: u.arrRwy ? u.arrRwy.padStart(2, '0') : null, star: st, starTrans: tr, appr: -1, apprTrans: -1 }); }
  }
  // build 3: the OFP initial altitude fills PERF INIT 3/4 INIT CRZ ALT (and the cruise altitude), capped at the ceiling (v0.70: FL350 option)
  if (u.cruiseFt > 0) {
    const pf = fms.perf; pf.initCrz = Math.min(CEILING, Math.round(u.cruiseFt / 100) * 100); pf.crzAlt = pf.initCrz; pf.changed();
  }
  return warn;
}
