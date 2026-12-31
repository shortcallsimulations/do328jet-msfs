// DO328JET FMS - DEPARTURE and ARRIVAL selection pages (FMZ-2000 POM sec. 4 figs 4-35..4-38, 4-53..4-58; sec. 6 figs 6-96..6-112;
// spec_A / spec_C): DEPARTURE RUNWAYS -> SIDs -> DEPARTURE TRANS -> PROCEDURE (REVIEW / ACTIVATE); ARRIVAL (runway / approach / STAR in
// any order) with <APT> RUNWAY, APPROACH, APPROACH TRANS, STAR, STAR TRANS lists, ARRIVAL summary and ARRIVAL REVIEW.
// Procedures come from the sim's data base (procedure legs are never uplinked or stored: FMZ rule).  INFERRED: list layout of more than
// four / six items (paged with NEXT / PREV), (ACT) / (SEL) marks next to list items, RW POS / TAKEOFF / LANDING prompts not shown.
import { AirportFacility, ApproachProcedure, FlightPlan, FlightPlanLeg, LegDefinitionFlags, LegType, OneWayRunway, RunwayUtils } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { ArrSel, DepSel, Fms, Row } from '../../core/Fms';
import { isAirport } from '../../core/NavData';
import { MSG, isIdent } from '../../core/Format';
import { L_ARROW, R_ARROW, legData, legLabel, prompt } from './Common';

export interface ProcLinks { activeFpl(): Page }
const rwName = (n: number, d: number): string => RunwayUtils.getRunwayNameString(n, d, true);
/** approach type label (FMZ fig 4-54: 'ILS', 'NDB', ...) */
export function apprType(a: ApproachProcedure): string {
  const t: Record<number, string> = { 1: 'GPS', 2: 'VOR', 3: 'NDB', 4: 'ILS', 5: 'LOC', 6: 'SDF', 7: 'LDA', 8: 'VORDME', 9: 'NDBDME', 10: 'RNAV', 11: 'BAC', 99: 'VIS' };
  return (t[a.approachType as number] || 'APPR') + (a.approachSuffix ? '-' + a.approachSuffix : '');
}
export const apprRwy = (a: ApproachProcedure): string => rwName(a.runwayNumber, a.runwayDesignator as number);
/** v0.90 (the author 2026-10-20, KCAE APPROACH listed LOC 11 / RNAV 11 / ILS 11: 'the precision approach (ILS) should be on top'): APPROACH
 *  list order = runway (number, then L / C / R - FMZ POM fig 4-54: ILS 04, 12L, 12R, 22, 30L, 30R), then precision first (fig 6-106:
 *  ILS 30L above NDB 30L): ILS, RNAV / GPS (the author: 'we can do RNAV above loc'), LOC / LDA / SDF, back course, VOR, NDB, others;
 *  circling (no runway) last.  The order after ILS is the author's choice / INFERRED (the sim's data base order was used before). */
const APPR_RANK: Record<number, number> = { 4: 0, 10: 1, 1: 1, 5: 2, 7: 2, 6: 2, 11: 3, 8: 4, 2: 4, 9: 5, 3: 5 };
const DESIG_RANK: Record<number, number> = { 1: 0, 3: 1, 2: 2 };                // RunwayDesignator LEFT 1, CENTER 3, RIGHT 2
export function apprOrder(a: ApproachProcedure, ia: number, b: ApproachProcedure, ib: number): number {
  const ra = a.runwayNumber > 0 ? a.runwayNumber : 99, rb = b.runwayNumber > 0 ? b.runwayNumber : 99;
  if (ra !== rb) { return ra - rb; }
  const da = DESIG_RANK[a.runwayDesignator as number] ?? 3, db = DESIG_RANK[b.runwayDesignator as number] ?? 3;
  if (da !== db) { return da - db; }
  const ta = APPR_RANK[a.approachType as number] ?? 6, tb = APPR_RANK[b.approachType as number] ?? 6;
  if (ta !== tb) { return ta - tb; }
  const sa = a.approachSuffix || '', sb = b.approachSuffix || '';
  return sa !== sb ? (sa < sb ? -1 : 1) : ia - ib;
}
/** runways a SID serves (all when it has no runway transitions) */
function sidRunways(ap: AirportFacility, i: number): string[] {
  const d = ap.departures[i]; return d.runwayTransitions.map(t => rwName(t.runwayNumber, t.runwayDesignation));
}
/** shared list renderer: items at 1L/2L/3L then 1R/2R/3R (or 2L.. when the airport takes line 3) */
function listItems(g: Grid, items: string[], pg: number, perPage: number, firstSlot: number, big: boolean, marks: string[] = []): void {
  for (let k = 0; k < perPage; k++) {
    const i = pg * perPage + k, t = items[i]; if (t === undefined) { continue; }
    const slot = firstSlot + (k % (4 - firstSlot)), right = k >= 4 - firstSlot, L = 1 + slot * 2;
    if (right) { g.putR(L, R_ARROW, {}); g.putR(L, t, { big, col: 'g' }, 23); if (marks[i]) { g.putR(L - 1, marks[i], {}, 23); } }
    else { g.put(L, 1, L_ARROW, {}); g.put(L, 2, t, { big, col: 'g' }); if (marks[i]) { g.put(L - 1, 2, marks[i], {}); } }
  }
}
function pickItem(n: number, side: Side, pg: number, perPage: number, firstSlot: number): number {
  const rows = 4 - firstSlot, slot = n - 1 - (firstSlot - 1);
  if (slot < 0 || slot >= rows) { return -1; }
  return pg * perPage + (side === 'R' ? rows : 0) + slot;
}

// ======================================================================================================================== DEPARTURE
interface DepState { ap: AirportFacility | null; rwy: OneWayRunway | null; sid: number; trans: number }
function depState(c: Cdu): DepState {
  let s = c.ext.dep as DepState | undefined;
  const f = c.fms, ap = f.origin && isAirport(f.origin) ? f.origin : null;
  if (!s || (ap && s.ap && s.ap.icaoStruct.ident !== ap.icaoStruct.ident)) {
    s = { ap, rwy: f.depRwy, sid: f.dep ? f.dep.proc : -1, trans: f.dep ? f.dep.enrTrans : -1 }; c.ext.dep = s;
  }
  return s;
}
export class DepRunwaysPage implements Page {
  public readonly id = 'DEPRWY';
  private pg = 0;
  constructor(private readonly links: ProcLinks) { }
  private rwys(s: DepState): OneWayRunway[] { return s.ap ? RunwayUtils.getOneWayRunwaysFromAirport(s.ap) : []; }
  public render(g: Grid, c: Cdu): void {
    const s = depState(c), r = this.rwys(s), pages = Math.max(1, Math.ceil(r.length / 4));
    this.pg = Math.min(this.pg, pages - 1);
    g.title('DEPARTURE RUNWAYS', `${this.pg + 1}/${pages}`, 3);
    g.put(3, 1, s.ap ? s.ap.icaoStruct.ident : '----', { big: true, col: 'g' });
    listItems(g, r.map(x => x.designation), this.pg, 4, 2, true, r.map(x => c.fms.depRwy && c.fms.depRwy.designation === x.designation ? '(ACT)' : s.rwy && s.rwy.designation === x.designation ? '(SEL)' : ''));
  }
  public next(): void { this.pg++; }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const s = depState(c), e = c.entry();
    if (n === 1 && side === 'L') {
      if (!e || e === 'DELETE') { return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const ap = await c.fms.nav.airport(e); if (!ap) { c.msg(MSG.NOT_AIRPORT); return; }
      c.ext.dep = { ap, rwy: null, sid: -1, trans: -1 }; c.consume(); return;
    }
    const i = pickItem(n, side, this.pg, 4, 2), r = this.rwys(s)[i];
    if (!r) { return; }
    s.rwy = r; s.sid = -1; s.trans = -1;
    c.show(new SidsPage(this.links));
  }
}
export class SidsPage implements Page {
  public readonly id = 'SIDS';
  private pg = 0;
  constructor(private readonly links: ProcLinks) { }
  private sids(s: DepState): number[] {
    if (!s.ap) { return []; }
    const out: number[] = [];
    s.ap.departures.forEach((d, i) => { const r = sidRunways(s.ap as AirportFacility, i); if (!s.rwy || !r.length || r.indexOf(s.rwy.designation) >= 0) { out.push(i); } });
    return out;
  }
  public render(g: Grid, c: Cdu): void {
    const s = depState(c), l = this.sids(s), pages = Math.max(1, Math.ceil(l.length / 4)); this.pg = Math.min(this.pg, pages - 1);
    g.title('SID', `${this.pg + 1}/${pages}`, 11); g.put(1, 14, 's');
    g.put(3, 1, `${s.ap ? s.ap.icaoStruct.ident : ''} ${s.rwy ? 'RW' + s.rwy.designation : ''}`, { big: true, col: 'g' });
    listItems(g, l.map(i => (s.ap as AirportFacility).departures[i].name), this.pg, 4, 2, true);
    if (canActivateDep(c, s)) { prompt(g, 8, 'R', 'ACTIVATE'); }
  }
  public next(): void { this.pg++; }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = depState(c);
    if (n === 4 && side === 'R') { activateDep(c, s, this.links); return; }
    const i = this.sids(s)[pickItem(n, side, this.pg, 4, 2)]; if (i === undefined) { return; }
    s.sid = i; s.trans = -1;
    const tr = (s.ap as AirportFacility).departures[i].enRouteTransitions;
    c.show(tr.length ? new DepTransPage(this.links) : new ProcSummaryPage(this.links));
  }
}
export class DepTransPage implements Page {
  public readonly id = 'DEPTRANS';
  private pg = 0;
  constructor(private readonly links: ProcLinks) { }
  public render(g: Grid, c: Cdu): void {
    const s = depState(c), d = s.ap && s.sid >= 0 ? s.ap.departures[s.sid] : null, l = d ? d.enRouteTransitions.map(t => t.name) : [];
    const pages = Math.max(1, Math.ceil(l.length / 4)); this.pg = Math.min(this.pg, pages - 1);
    g.title('DEPARTURE TRANS', `${this.pg + 1}/${pages}`, 5);
    g.put(3, 1, depName(s, false), { big: true, col: 'g' });
    listItems(g, l, this.pg, 4, 2, true);
    prompt(g, 8, 'L', 'REVIEW'); if (canActivateDep(c, s)) { prompt(g, 8, 'R', 'ACTIVATE'); }
  }
  public next(): void { this.pg++; }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    const s = depState(c);
    if (n === 4) { if (side === 'L') { return showDepReview(c, s, this.links); } activateDep(c, s, this.links); return; }
    const d = s.ap && s.sid >= 0 ? s.ap.departures[s.sid] : null; if (!d) { return; }
    const i = pickItem(n, side, this.pg, 4, 2); if (!d.enRouteTransitions[i]) { return; }
    s.trans = i; c.show(new ProcSummaryPage(this.links));
  }
}
function depName(s: DepState, withTrans: boolean): string {
  const d = s.ap && s.sid >= 0 ? s.ap.departures[s.sid] : null;
  let t = `${s.ap ? s.ap.icaoStruct.ident : ''} ${s.rwy ? 'RW' + s.rwy.designation : ''}`;
  if (d) { t += ' ' + d.name; if (withTrans && s.trans >= 0 && d.enRouteTransitions[s.trans]) { t += '.' + d.enRouteTransitions[s.trans].name; } }
  return t;
}
function canActivateDep(c: Cdu, s: DepState): boolean { return !!s.ap && !!c.fms.origin && c.fms.origin.icaoStruct.ident === s.ap.icaoStruct.ident; }
function depSel(s: DepState): DepSel | null {
  if (!s.ap || s.sid < 0) { return null; }
  const d = s.ap.departures[s.sid];
  const rt = s.rwy ? d.runwayTransitions.findIndex(t => rwName(t.runwayNumber, t.runwayDesignation) === (s.rwy as OneWayRunway).designation) : -1;
  return { proc: s.sid, rwyTrans: rt, enrTrans: s.trans };
}
function activateDep(c: Cdu, s: DepState, links: ProcLinks): void {
  if (!canActivateDep(c, s)) { return; }
  const m = c.fms.activateDeparture(s.rwy, depSel(s));
  if (m) { c.msg(m); return; }
  c.show(links.activeFpl());
}
async function showDepReview(c: Cdu, s: DepState, links: ProcLinks): Promise<void> {
  if (!s.ap) { return; }
  const legs: FlightPlanLeg[] = [];
  if (s.rwy) { legs.push(FlightPlan.createLeg({ type: LegType.IF, fixIcaoStruct: RunwayUtils.getRunwayFacilityIcaoValue(s.ap, s.rwy) })); }
  const sel = depSel(s); if (sel) { legs.push(...Fms.depLegs(s.ap, sel)); }
  const rows = await c.fms.reviewRows(legs);
  c.show(new ProcReviewPage('SID REVIEW', depName(s, true), '', rows, c.page, links, () => canActivateDep(c, s), () => activateDep(c, s, links), true, s.rwy ? s.rwy.elevation / 0.3048 : undefined));
}
export class ProcSummaryPage implements Page {
  public readonly id = 'PROC';
  constructor(private readonly links: ProcLinks) { }
  public render(g: Grid, c: Cdu): void {
    g.title('PROCEDURE', '1/1', 8);
    g.put(3, 1, depName(depState(c), true), { big: true, col: 'g' });
    prompt(g, 8, 'L', 'REVIEW'); if (canActivateDep(c, depState(c))) { prompt(g, 8, 'R', 'ACTIVATE'); }
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    if (n !== 4) { return; }
    const s = depState(c);
    if (side === 'L') { return showDepReview(c, s, this.links); }
    activateDep(c, s, this.links);
  }
}

// ======================================================================================================================== review
/** SID REVIEW / ARRIVAL REVIEW (figs 6-100..6-102, 6-111/112): rows like the flight plan, END OF PROCEDURE at the end, CLEAR / ACTIVATE */
export class ProcReviewPage implements Page {
  public readonly id = 'REVIEW';
  private pg = 0;
  constructor(private readonly title: string, private readonly head: string, private readonly head2: string, private readonly rows: Row[],
    private readonly back: Page, private readonly links: ProcLinks, private readonly canAct: () => boolean, private readonly act: () => void,
    private readonly firstIsRunway: boolean, private readonly rwyElev?: number) { }
  private items(): (Row | 'END')[] { return [...this.rows.slice(this.firstIsRunway ? 1 : 0), 'END']; }
  public dsply(): boolean { return true; }
  private get pages(): number { return 1 + Math.ceil(Math.max(0, this.items().length - 2) / 3); }
  public render(g: Grid): void {
    g.title(this.title, `${this.pg + 1}/${this.pages}`, this.title.length > 12 ? 4 : 7);
    let list: (Row | 'END')[], slot0 = 0;
    if (this.pg === 0) {
      g.putR(2, 'RETURN' + R_ARROW);
      g.put(3, 1, this.head.substring(0, 24), { big: !this.head2, col: 'g' });
      if (this.head2) { g.put(2, 3, this.head2); }
      list = this.items().slice(0, 2); slot0 = 1;
      if (this.firstIsRunway && this.rows[0]) {
        const r = this.rows[0]; list = [r as Row | 'END'].concat(this.items().slice(0, 1)); slot0 = 1;
      }
    } else { list = this.items().slice(2 + (this.pg - 1) * 3, 2 + this.pg * 3); }
    list.forEach((r, k) => {
      const L = 2 + (slot0 + k) * 2;
      if (r === 'END') { g.put(L + 1, 1, 'END OF PROCEDURE', { big: true }); return; }
      if (!(this.firstIsRunway && this.pg === 0 && k === 0)) { legLabel(g, L, r); }
      legData(g, L + 1, { ...r, isTo: false, isFrom: false }, '', 18000, this.firstIsRunway && this.pg === 0 && k === 0 ? this.rwyElev : undefined);
    });
    prompt(g, 8, 'L', 'CLEAR'); if (this.canAct()) { prompt(g, 8, 'R', 'ACTIVATE'); }
  }
  public next(): void { if (this.pg < this.pages - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 1 && side === 'R' && this.pg === 0) { c.show(this.back); return; }
    if (n !== 4) { return; }
    if (side === 'L') { c.show(this.back); } else if (this.canAct()) { this.act(); }
  }
}

// ======================================================================================================================== ARRIVAL
interface ArrState { ap: AirportFacility | null; sel: ArrSel }
function arrState(c: Cdu): ArrState {
  let s = c.ext.arr as ArrState | undefined;
  const f = c.fms, ap = f.dest && isAirport(f.dest) ? f.dest : null;
  if (!s || (ap && (!s.ap || s.ap.icaoStruct.ident !== ap.icaoStruct.ident))) {
    s = { ap, sel: f.arr ? { ...f.arr } : { rwy: null, star: -1, starTrans: -1, appr: -1, apprTrans: -1 } }; c.ext.arr = s;
  }
  return s;
}
const isDestAp = (c: Cdu, s: ArrState): boolean => !!s.ap && !!c.fms.dest && c.fms.dest.icaoStruct.ident === s.ap.icaoStruct.ident;
function arrNames(s: ArrState): { rwy: string; appr: string; star: string } {
  const ap = s.ap, x = s.sel;
  const a = ap && x.appr >= 0 ? ap.approaches[x.appr] : null, st = ap && x.star >= 0 ? ap.arrivals[x.star] : null;
  return {
    rwy: x.rwy ? 'RW' + x.rwy : '',
    appr: a ? `${x.apprTrans >= 0 && a.transitions[x.apprTrans] ? a.transitions[x.apprTrans].name + '.' : ''}${apprType(a)} ${apprRwy(a)}` : '',
    star: st ? `${x.starTrans >= 0 && st.enRouteTransitions[x.starTrans] ? st.enRouteTransitions[x.starTrans].name + '.' : ''}${st.name}` : '',
  };
}
function activateArr(c: Cdu, s: ArrState, links: ProcLinks): void {
  if (!isDestAp(c, s)) { return; }
  const m = c.fms.activateArrival({ ...s.sel }); if (m) { c.msg(m); return; }
  c.show(links.activeFpl());
}
async function showArrReview(c: Cdu, s: ArrState, links: ProcLinks, back: Page): Promise<void> {
  if (!s.ap) { return; }
  const star = s.sel.star >= 0 ? Fms.arrLegs(s.ap, s.sel) : [];
  const ap = s.sel.appr >= 0 ? Fms.apprLegs(s.ap, s.sel) : { legs: [], missed: [] };
  let appr = ap.legs; if (star.length && appr.length && appr[0].type === LegType.IF) { appr = appr.slice(1); }
  const legs = star.concat(appr).concat(ap.missed), flags = star.concat(appr).map(() => 0).concat(ap.missed.map(() => LegDefinitionFlags.MissedApproach));
  const rows = await c.fms.reviewRows(legs, flags);
  const nm = arrNames(s);
  c.show(new ProcReviewPage('ARRIVAL REVIEW', `${nm.rwy} ${s.ap.icaoStruct.ident}`.trim(), nm.star || nm.appr, rows, back, links,
    () => isDestAp(c, s), () => activateArr(c, s, links), false));
}
export class ArrivalPage implements Page {
  public readonly id = 'ARR';
  constructor(private readonly links: ProcLinks) { }
  public render(g: Grid, c: Cdu): void {
    const s = arrState(c), nm = arrNames(s);
    g.title('ARRIVAL', '1/1', 9);
    prompt(g, 2, 'L', 'RUNWAY'); g.put(2, 15, 'AIRPORT');
    g.putR(3, s.ap ? s.ap.icaoStruct.ident : '----', { big: true, col: 'g' });
    if (nm.rwy) { g.put(3, 2, nm.rwy, { big: true, col: 'g' }); }
    prompt(g, 4, 'L', 'APPROACH'); if (nm.appr) { g.put(5, 2, nm.appr, { big: true, col: 'g' }); }
    prompt(g, 6, 'L', 'STAR'); if (nm.star) { g.put(7, 2, nm.star, { big: true, col: 'g' }); }
    if (nm.rwy || nm.appr || nm.star) { prompt(g, 8, 'L', 'REVIEW'); if (isDestAp(c, s)) { prompt(g, 8, 'R', 'ACTIVATE'); } }
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const s = arrState(c), e = c.entry();
    if (side === 'R' && n === 1) {
      if (!e) { return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const ap = await c.fms.nav.airport(e); if (!ap) { c.msg(MSG.NOT_AIRPORT); return; }
      c.ext.arr = { ap, sel: { rwy: null, star: -1, starTrans: -1, appr: -1, apprTrans: -1 } }; c.consume(); return;
    }
    if (side === 'L' && n <= 3 && e === 'DELETE') {                 // selections can only be deleted here
      if (n === 1) { s.sel.rwy = null; } else if (n === 2) { s.sel.appr = -1; s.sel.apprTrans = -1; } else { s.sel.star = -1; s.sel.starTrans = -1; }
      c.consume(); return;
    }
    if (!s.ap) { return; }
    if (side === 'L' && n === 1) { c.show(new ArrListPage('RUNWAY', this.links)); }
    else if (side === 'L' && n === 2) { c.show(new ArrListPage('APPROACH', this.links)); }
    else if (side === 'L' && n === 3) { c.show(new ArrListPage('STAR', this.links)); }
    else if (side === 'L' && n === 4) { return showArrReview(c, s, this.links, this); }
    else if (side === 'R' && n === 4) { activateArr(c, s, this.links); }
  }
}
type ArrKind = 'RUNWAY' | 'APPROACH' | 'APPROACH TRANS' | 'STAR' | 'STAR TRANS';
export class ArrListPage implements Page {
  public readonly id = 'ARRLIST';
  private pg = 0;
  constructor(private readonly kind: ArrKind, private readonly links: ProcLinks) { }
  private items(s: ArrState): { name: string; sub?: string; idx: number; mark: string }[] {
    const ap = s.ap as AirportFacility, x = s.sel;
    switch (this.kind) {
      case 'RUNWAY': return RunwayUtils.getOneWayRunwaysFromAirport(ap).map((r, i) => ({ name: r.designation, idx: i, mark: x.rwy === r.designation ? '(SEL)' : '' }));
      case 'APPROACH': return ap.approaches.map((a, i) => ({ a, i })).filter(o => !x.rwy || apprRwy(o.a) === x.rwy)
        .sort((p, q) => apprOrder(p.a, p.i, q.a, q.i))                    // v0.90: runway, then precision first
        .map(o => ({ name: apprType(o.a), sub: apprRwy(o.a), idx: o.i, mark: x.appr === o.i ? '(SEL)' : '' }));
      case 'APPROACH TRANS': return x.appr >= 0 ? ap.approaches[x.appr].transitions.map((t, i) => ({ name: t.name, idx: i, mark: x.apprTrans === i ? '(SEL)' : '' })) : [];
      case 'STAR': return ap.arrivals.map((a, i) => ({ a, i })).filter(o => !x.rwy || !o.a.runwayTransitions.length || o.a.runwayTransitions.some(t => rwName(t.runwayNumber, t.runwayDesignation) === x.rwy))
        .map(o => ({ name: o.a.name, idx: o.i, mark: x.star === o.i ? '(SEL)' : '' }));
      case 'STAR TRANS': return x.star >= 0 ? ap.arrivals[x.star].enRouteTransitions.map((t, i) => ({ name: t.name, idx: i, mark: x.starTrans === i ? '(SEL)' : '' })) : [];
    }
  }
  public render(g: Grid, c: Cdu): void {
    const s = arrState(c), it = this.items(s), pages = Math.max(1, Math.ceil(it.length / 6)); this.pg = Math.min(this.pg, pages - 1);
    const t = `${s.ap ? s.ap.icaoStruct.ident : ''} ${this.kind}`;
    g.title(t, `${this.pg + 1}/${pages}`, Math.max(1, 20 - t.length - 1 > 0 ? Math.floor((21 - t.length) / 2) + 1 : 1));
    if (this.kind === 'APPROACH') {
      for (let k = 0; k < 6; k++) {
        const o = it[this.pg * 6 + k]; if (!o) { continue; }
        const L = 2 + (k % 3) * 2;
        if (k < 3) { g.put(L, 1, L_ARROW + o.name, {}); g.put(L + 1, 2, (o.sub || '') + (o.mark ? ' ' + o.mark : ''), { big: true, col: 'g' }); }
        else { g.putR(L, o.name + R_ARROW, {}); g.putR(L + 1, (o.sub || ''), { big: true, col: 'g' }, 23); }
      }
    } else { listItems(g, it.map(o => o.name), this.pg, 6, 1, this.kind === 'RUNWAY' ? false : false, it.map(o => o.mark)); }
    const left = this.kind === 'RUNWAY' ? 'APPROACH' : this.kind.indexOf('APPROACH') === 0 ? 'STAR' : 'RUNWAY';
    prompt(g, 8, 'L', left); prompt(g, 8, 'R', 'ARRIVAL', 'w', true);
  }
  public next(): void { this.pg++; }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = arrState(c), x = s.sel;
    if (n === 4) {
      if (side === 'R') { c.show(new ArrivalPage(this.links)); return; }
      const left = this.kind === 'RUNWAY' ? 'APPROACH' : this.kind.indexOf('APPROACH') === 0 ? 'STAR' : 'RUNWAY';
      c.show(new ArrListPage(left as ArrKind, this.links)); return;
    }
    const k = (side === 'R' ? 3 : 0) + n - 1, o = this.items(s)[this.pg * 6 + k]; if (!o) { return; }
    const ap = s.ap as AirportFacility;
    switch (this.kind) {
      case 'RUNWAY': {
        x.rwy = o.name;
        if (x.appr >= 0 && apprRwy(ap.approaches[x.appr]) !== x.rwy) { x.appr = -1; x.apprTrans = -1; }   // not supported by the new runway
        c.show(new ArrListPage('APPROACH', this.links)); break;
      }
      case 'APPROACH': {
        x.appr = o.idx; x.apprTrans = -1; x.rwy = apprRwy(ap.approaches[o.idx]);   // the approach selects its runway
        c.show(ap.approaches[o.idx].transitions.length ? new ArrListPage('APPROACH TRANS', this.links) : new ArrListPage('STAR', this.links)); break;
      }
      case 'APPROACH TRANS': x.apprTrans = o.idx; c.show(new ArrListPage('STAR', this.links)); break;
      case 'STAR': x.star = o.idx; x.starTrans = -1; c.show(ap.arrivals[o.idx].enRouteTransitions.length ? new ArrListPage('STAR TRANS', this.links) : new ArrivalPage(this.links)); break;
      case 'STAR TRANS': x.starTrans = o.idx; c.show(new ArrivalPage(this.links)); break;
    }
  }
}
