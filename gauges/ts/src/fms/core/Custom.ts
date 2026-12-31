// DO328JET FMS - custom data base (FMS build 3, 2026-10-09): stored flight plans and pilot-defined waypoints (FMZ-2000 POM sec. 6
// 'Flight Plan List' / 'Flight Plan Select' / 'Pilot Waypoint List', sec. 7 FP-34; spec_B rules 11-23, spec_D FP-34a..f).
//   stored plan: name 6-10 characters ('KPHX-KMSP' fills ORIGIN / DEST), origin + route waypoints + destination, no procedures,
//     temporary waypoints, alternate or constraints; GS for DIST/ETE (default 300 kt).  Stored with SetStoredData (custom data base).
//   SAVE ACTIVE FLT PLAN TO (ground): the active plan's enroute waypoints with a data base identity (procedures, temporaries,
//     heading-select / intercept legs stripped, FP-34e); duplicate name -> DUPLICATE FLT PLAN NAME.
//   ACTIVATE / INVERT/ACTIVATE replace the active plan (the route rebuilt through the normal plan editing, so it is identical to a
//     typed-in plan); a waypoint no longer in the data base is skipped with FLT PLAN CHANGED (INFERRED message use).
//   pilot waypoint: identifier 1-5 characters, lat / lon (entered, P/B/D or P/B/P/B); up to 200; usable wherever a waypoint is entered
//   (inserted as a lat / lon point named with the identifier).
import { Facility, ICAO, IcaoValue } from '@microsoft/msfs-sdk';
import { Store } from './Store';
import { Fms, SEG } from './Fms';

export interface SWpt { ident: string; icao: { type: string; region: string; airport: string; ident: string } | null; lat: number; lon: number }
export interface SPlan { name: string; origin: string; dest: string; closed: boolean; wpts: SWpt[]; gs: number; gsEntered: boolean; oLat?: number; oLon?: number; dLat?: number; dLon?: number }
export interface PWpt { ident: string; lat: number; lon: number; def: string }
const K_FPL = 'DO328_FMS_SFPL', K_WPT = 'DO328_FMS_PWPT';
export const isPlanName = (s: string): boolean => /^[A-Z0-9][A-Z0-9-]{5,9}$/.test(s);

export class Custom {
  public plans(): string[] { return Object.keys(Store.json<Record<string, SPlan>>(K_FPL, {})).sort(); }
  public get(name: string): SPlan | null { return Store.json<Record<string, SPlan>>(K_FPL, {})[name] || null; }
  public put(p: SPlan): void { const m = Store.json<Record<string, SPlan>>(K_FPL, {}); m[p.name] = p; Store.setJson(K_FPL, m); }
  public del(name: string): void { const m = Store.json<Record<string, SPlan>>(K_FPL, {}); delete m[name]; Store.setJson(K_FPL, m); }
  /** a new stored plan; 'XXXX-YYYY[n]' fills origin / destination (rule 12) */
  public create(name: string): SPlan {
    const m = /^([A-Z0-9]{4})-([A-Z0-9]{4})[A-Z0-9]?$/.exec(name);
    const p: SPlan = { name, origin: m ? m[1] : '', dest: m ? m[2] : '', closed: false, wpts: [], gs: 300, gsEntered: false };
    this.put(p); return p;
  }
  /** FP-34e: store the active plan (enroute data base waypoints only) */
  public saveActive(fms: Fms, name: string): string | null {
    if (!isPlanName(name)) { return 'INVALID ENTRY'; }
    if (this.get(name)) { return 'DUPLICATE FLT PLAN NAME'; }
    if (!fms.origin) { return 'INVALID ENTRY'; }
    const s = fms.plan.getSegment(SEG.ENR), wpts: SWpt[] = [];
    for (const l of s.legs) {
      if (Fms.isDisc(l) || !ICAO.isValueFacility(l.leg.fixIcaoStruct) || (l.userData && (l.userData.hdgSel)) || /^\*/.test(l.name || '')) { continue; }
      const i = l.leg.fixIcaoStruct, c = l.calculated;
      wpts.push({ ident: l.name || i.ident, icao: { type: i.type, region: i.region, airport: i.airport, ident: i.ident }, lat: c && c.endLat !== undefined ? c.endLat : 0, lon: c && c.endLon !== undefined ? c.endLon : 0 });
    }
    const o = fms.origin, d = fms.dest;
    this.put({ name, origin: o.icaoStruct.ident, dest: d ? d.icaoStruct.ident : '', closed: fms.closed, wpts, gs: 300, gsEntered: false,
      oLat: o.lat, oLon: o.lon, dLat: d ? d.lat : undefined, dLon: d ? d.lon : undefined } as SPlan);
    return null;
  }
  /** FP-34f: replace the active plan by a stored plan (invert = reversed route) */
  public async activate(fms: Fms, name: string, invert: boolean): Promise<string | null> {
    const p = this.get(name); if (!p) { return 'NOT IN DATA BASE'; }
    let msg: string | null = null;
    const origin = invert ? p.dest : p.origin, dest = invert ? p.origin : p.dest;
    const wpts = invert ? [...p.wpts].reverse() : p.wpts;
    fms.clear();
    if (origin) { const m = await fms.setOrigin(origin); if (m) { return m; } }
    if (dest) { const m = await fms.setDest(dest); if (m) { msg = m; } }
    for (const w of wpts) {
      let f: Facility | null = null;
      if (w.icao) { f = await fms.nav.facility(ICAO.value(w.icao.type, w.icao.region, w.icao.airport, w.icao.ident) as IcaoValue); }
      const pw = !f ? this.wpt(w.ident) : null;
      if (f) { const m = fms.insertFix(f, fms.viaToIndex()); if (m) { msg = m; break; } }
      else if (pw) { fms.insertPoint(pw.lat, pw.lon, fms.viaToIndex(), '*LL', pw.ident); }
      else { msg = 'FLT PLAN CHANGED'; }
    }
    if (dest && (p.closed || invert)) { fms.closePlan(); }
    return msg;
  }
  // ------------------------------------------------------------------------------------------------ pilot waypoints
  public wpts(): PWpt[] { return Object.values(Store.json<Record<string, PWpt>>(K_WPT, {})).sort((a, b) => a.ident < b.ident ? -1 : 1); }
  public wpt(ident: string): PWpt | null { return Store.json<Record<string, PWpt>>(K_WPT, {})[ident] || null; }
  public putWpt(w: PWpt): string | null {
    const m = Store.json<Record<string, PWpt>>(K_WPT, {});
    if (!m[w.ident] && Object.keys(m).length >= 200) { return 'PILOT WPT LIST FULL'; }
    m[w.ident] = w; Store.setJson(K_WPT, m); return null;
  }
  public delWpt(ident: string): void { const m = Store.json<Record<string, PWpt>>(K_WPT, {}); delete m[ident]; Store.setJson(K_WPT, m); }
}
