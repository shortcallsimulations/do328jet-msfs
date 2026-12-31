// DO328JET FMS - helpers shared by the CDU pages: prompts, flight plan row formats (spec_D FP-12 / FP-13, spec_A rules 76-81),
// identifier resolution with WAYPOINT SELECT for duplicates (spec_B fig 6-32).
import { AltitudeRestrictionType, Facility } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Col, Grid } from '../Grid';
import { Row, gcNm } from '../../core/Fms';
import { MSG, fmtAlt, fmtCrs, fmtDist, fmtEte, fmtLat, fmtLon, fmtZulu } from '../../core/Format';
import type { WptPred } from '../../core/Vnav';

export const L_ARROW = '◀', R_ARROW = '▶';
/** prompt on line `line`: left '<TEXT' from col 1, right 'TEXT>' ending col 24 (small, white unless given) */
export function prompt(g: Grid, line: number, side: Side, text: string, col: Col = 'w', inv = false): void {
  if (side === 'L') { g.put(line, 1, L_ARROW + text, { col, inv }); } else { g.putR(line, text + R_ARROW, { col, inv }); }
}
export const PLAN_KT = 300;                                   // INFERRED: ETE before PERF INIT at 300 kt (fig 4-11 169 NM -> 00+33)

/** speed / altitude field (FP-13): constraint large, prediction small; '---/-----' = none.  Build 3 (spec_H 6.11): VNAV predictions
 *  (small) and, on a descent path segment, the path angle 'd.d°' in place of the speed (pilot / procedure angle large, computed small) */
export function spdAlt(g: Grid, line: number, r: Row, transAlt: number, elevFt?: number, pr?: WptPred): void {
  const hasAlt = r.altDesc !== AltitudeRestrictionType.Unused && isFinite(r.alt1Ft);
  const parts: { t: string; big: boolean }[] = [];
  if (pr && pr.ang > 0 && !(r.spd > 0)) { parts.push({ t: `${pr.ang.toFixed(1)}°`, big: pr.angSrc === 'P' || pr.angSrc === 'D' }); }
  else if (r.spd > 0) { parts.push({ t: String(Math.round(r.spd)), big: true }); }
  else if (pr && pr.spd > 0) { parts.push({ t: pr.mach ? '.' + String(Math.round(pr.spd)).padStart(2, '0') + 'M' : String(Math.round(pr.spd)), big: false }); }
  else { parts.push({ t: '---', big: false }); }
  parts.push({ t: '/', big: r.spd > 0 && !(pr && pr.ang > 0) });
  if (hasAlt) {
    const alt = r.altDesc === AltitudeRestrictionType.Between ? r.alt2Ft : r.alt1Ft;
    parts.push({ t: fmtAlt(alt, transAlt), big: true });
    if (r.altDesc === AltitudeRestrictionType.AtOrAbove || r.altDesc === AltitudeRestrictionType.Between) { parts.push({ t: 'A', big: false }); }
    else if (r.altDesc === AltitudeRestrictionType.AtOrBelow) { parts.push({ t: 'B', big: false }); }
  } else if (elevFt !== undefined) { parts.push({ t: fmtAlt(elevFt, 99999), big: false }); }
  else if (pr && isFinite(pr.alt)) { parts.push({ t: fmtAlt(Math.round(pr.alt / 10) * 10, transAlt), big: false }); }
  else { parts.push({ t: '-----', big: false }); }
  let col = 25 - parts.reduce((n, p) => n + p.t.length, 0);
  for (const p of parts) { g.put(line, col, p.t, { big: p.big, col: 'c' }); col += p.t.length; }
}
/** label line of a waypoint slot: course c2-5, INV flag c6, distance right-justified to c10 + 'NM'; CLB / DES c22-24.
 *  Traffic + weather build (the author, KDEN TBARR4 STAR: 'the fixes down most of the arrival are windows ... only showing hard altitudes'):
 *  an altitude WINDOW (database 'between' constraint; the FMZ-2000 pages only know AT / A / B) shows its top here, small, right-justified
 *  above its bottom on the data line - 'FL220B' over '270/FL190A', stacked like the chart (INFERRED layout); the predicted VS and
 *  CLB / DES give way on that line. */
export const isWindow = (r: Row): boolean => r.altDesc === AltitudeRestrictionType.Between && isFinite(r.alt2Ft) && isFinite(r.alt1Ft) && r.alt1Ft > r.alt2Ft;
export function legLabel(g: Grid, line: number, r: Row, magVarFix = 0, pr?: WptPred, transAlt = 18000): void {
  if (r.kind === 'disc') { return; }
  if (r.hdgSel) { g.put(line, 1, 'FLY HDG SEL', { col: 'g' }); return; }
  if (isWindow(r)) {
    g.putR(line, fmtAlt(r.alt1Ft, transAlt) + 'B', { col: 'c' });
    if (pr && pr.ang > 0 && r.spd > 0) { g.putR(line, String(Math.round(r.spd)), { big: true, col: 'c' }, 17); }
  } else if (pr) {
    // predicted VS right-justified c20 (or the speed constraint above an angle, 7-17); CLB / DES c22-24 at constrained waypoints
    if (pr.ang > 0 && r.spd > 0) { g.putR(line, String(Math.round(r.spd)), { big: true, col: 'c' }, 20); }
    else if (Math.abs(pr.vs) >= 50) { g.putR(line, `${Math.round(Math.abs(pr.vs) / 100) * 100}${pr.vs > 0 ? '↑' : '↓'}`, { col: 'c' }, 20); }
    if (pr.type && r.altDesc !== AltitudeRestrictionType.Unused) { g.putR(line, pr.type, { col: 'c' }); }
  }
  if (r.crs !== null) { g.put(line, 2, fmtCrs(r.crs + magVarFix), { col: 'g' }); }
  if (r.turn) { g.put(line, 1, r.turn, { inv: true }); }
  if (r.flyover) { g.put(line, 6, 'F', { inv: true }); }
  if (r.dist !== null) { const d = fmtDist(r.dist); g.put(line, 11 - d.length, d, { col: 'g' }); g.put(line, 11, 'NM', { col: 'g' }); }
}
/** data line of a waypoint slot: ident c1 (TO magenta, FROM yellow), pattern INV letter, time c8-12, spd/alt to c24 */
export function legData(g: Grid, line: number, r: Row, time: string, transAlt: number, elevFt?: number, pr?: WptPred): void {
  if (r.kind === 'disc') { g.put(line, 1, '-- DISCONTINUITY --', { big: true }); return; }
  if (r.hdgSel) { g.put(line, 1, 'TO INTERCEPT', { big: true, col: r.isTo ? 'm' : 'g' }); return; }
  g.put(line, 1, r.ident, { big: true, col: r.isTo ? 'm' : r.isFrom ? 'y' : 'g' });
  if (r.pattern) { g.put(line, r.ident.length + 1, r.pattern, { inv: true }); }
  if (time) { g.put(line, 8, time, { col: 'g' }); }
  spdAlt(g, line, r, transAlt, elevFt, pr);
}
export function legTime(c: Cdu, r: Row, legEteMin: number | null): string {
  const f = c.fms;
  if (f.airborne()) {
    if (r.isFrom) { return r.ataSec !== null ? fmtZulu(r.ataSec) : ''; }
    const d = f.distTo(r.index), gs = Math.max(f.host.gs(), 60);
    return d !== null ? fmtZulu(f.host.utcSec() + d / gs * 3600) : '';
  }
  if (f.etdSec !== null && legEteMin !== null) { return ''; }
  return legEteMin !== null ? fmtEte(legEteMin) : '';
}

// ------------------------------------------------------------------------------------------------------------- WAYPOINT SELECT
export class WaypointSelect implements Page {
  public readonly id = 'WPTSEL';
  private pg = 0;
  constructor(private readonly ident: string, private readonly list: Facility[], private readonly back: Page,
    private readonly done: (f: Facility) => void | Promise<void>) { }
  private get pages(): number { return Math.max(1, Math.ceil(this.list.length / 3)); }
  public render(g: Grid): void {
    g.title('WAYPOINT SELECT', `${this.pg + 1}/${this.pages}`);
    g.putR(2, 'RETURN' + R_ARROW);
    for (let k = 0; k < 3; k++) {
      const f = this.list[this.pg * 3 + k]; if (!f) { continue; }
      g.put(2 + k * 2, 2, f.icaoStruct.ident.padEnd(6) + (f.region || ''), {});
      g.put(3 + k * 2, 1, L_ARROW, {}); g.put(3 + k * 2, 2, fmtLat(f.lat) + ' ' + fmtLon(f.lon), { big: true, col: 'g' });
    }
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    if (side === 'R' && n === 1) { c.show(this.back); return; }
    if (side === 'L' && n <= 3) { const f = this.list[this.pg * 3 + n - 1]; if (f) { c.show(this.back); return this.done(f); } }
  }
  public next(): void { if (this.pg < this.pages - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
}
/** resolve an identifier: none -> NOT IN DATA BASE, one -> done, several -> WAYPOINT SELECT (nearest first) */
export async function resolveIdent(c: Cdu, ident: string, done: (f: Facility) => void | Promise<void>): Promise<void> {
  const list = await c.fms.nav.search(ident);
  if (!list.length) { c.msg(MSG.NOT_IN_DB); return; }
  if (list.length === 1) { await done(list[0]); return; }
  const p = c.fms.host.pos();
  if (isFinite(p.lat)) { list.sort((a, b) => gcNm(p.lat, p.lon, a.lat, a.lon) - gcNm(p.lat, p.lon, b.lat, b.lon)); }
  c.show(new WaypointSelect(ident, list, c.page, done));
}
/** build 3: a waypoint entry where pilot waypoints are allowed - pilot waypoint first, then the data base; an unknown identifier opens
 *  the PILOT WAYPOINT definition page with RETURN (spec_B rule 22: the entry is completed when the waypoint was defined) */
export async function resolvePoint(c: Cdu, ident: string, onFac: (f: Facility) => void | Promise<void>,
  onPilot: (w: { ident: string; lat: number; lon: number }) => void | Promise<void>): Promise<void> {
  const cu = c.fms.custom, pw = cu ? cu.wpt(ident) : null;
  if (pw) { await onPilot(pw); return; }
  const list = await c.fms.nav.search(ident);
  if (!list.length) {
    const mk = (c.pages as unknown as { pilotWpt?: (id: string, back: Page | null, done?: (w: { ident: string; lat: number; lon: number }) => void | Promise<void>) => Page }).pilotWpt;
    if (mk && cu) { c.show(mk(ident, c.page, onPilot)); return; }
    c.msg(MSG.NOT_IN_DB); return;
  }
  return resolveIdent(c, ident, onFac);
}
/** placeholder page for functions of later builds */
export class StubPage implements Page {
  public readonly id = 'STUB';
  constructor(private readonly title: string, private readonly back: () => Page, private readonly backLabel = 'RETURN') { }
  public render(g: Grid): void {
    g.title(this.title, '1/1');
    g.put(5, 2, 'NOT AVAILABLE IN THIS', { col: 'c' }); g.put(6, 2, 'DO328JET BUILD', { col: 'c' });
    prompt(g, 8, 'L', this.backLabel);
  }
  public lsk(c: Cdu, side: Side, n: number): void { if (side === 'L' && n === 4) { c.show(this.back()); } }
}
