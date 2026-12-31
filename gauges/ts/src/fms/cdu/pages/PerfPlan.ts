// DO328JET FMS - PERF PLAN and WIND/TEMP pages (FMZ-2000 POM A28-1146-133 p. 5-31..5-34, figs 5-25 / 5-26 / 5-27).
// the author 2026-11-18: "After the modeling you can work on the perf plan page".  Predictions: core/PerfPlan.ts (basic perf methods).
// PERF PLAN (fig 5-25): three waypoints a page, each ident (large) with FUEL/ETE (fuel remaining in thousands of the aircraft weight
//   units, one decimal; cumulative ETE hh+mm) and a W/T prompt at the right; page 1 labels FROM / FUEL/ETE over the first line and TO over
//   the second.  The FROM line shows the fuel only.  No flight plan changes here; PREV / NEXT page through the plan.  4L PERF INIT; 4R
//   PERF DATA is a FULL PERF page (not in the basic methods, POM 5-10) - blank.  Dashes until the performance initialisation is complete
//   and there is a flight plan.
// WIND/TEMP (figs 5-26 / 5-27): 1L the waypoint (PREV / NEXT step through the waypoints), 1R RETURN to PERF PLAN, 2L the altitude
//   (VNAV predicted, small; an entry large), 2R the wind 'dddT/ss' (true), 3R the temperature 'sDD°C' - the blended values small,
//   entries large and inverse until ENTER (4R, shown once an altitude and a wind and / or temperature are entered - POM 5-33); 4L CLEAR
//   (shown upon any entry - pending or stored, fig 5-27) removes them and returns the predicted values.  Entries apply to this and the later waypoints (core/PerfPlan.ts WindTemp).
//   Altitude entry: FL370 / 370 (FL) / 4-5 digits ft; wind ddd/ss or dddT/ss (dir 0-360, speed 0-250); temperature -99..+60 (M for minus).
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { Fms, Row } from '../../core/Fms';
import { fmtAlt, fmtEte } from '../../core/Format';
import { PlanIn, PlanPt, WindTemp, WtEntry, WtEnv, blendWt, isaC, perfPlan } from '../../core/PerfPlan';
import { R_ARROW, prompt } from './Common';
import type { SimData } from './Prog';
import { BitFlags, LegDefinitionFlags } from '@microsoft/msfs-sdk';

export interface PerfPlanLinks { perfInit(): Page; perfPlan(pg?: number): Page; windTemp(k: number, back: Page): Page }
const LBKG = 0.45359237;

/** the PERF PLAN inputs from the FMS state (null: no flight plan) */
export function planInput(f: Fms, wt: WindTemp, sim: SimData | null): PlanIn | null {
  if (!f.hasPlan()) { return null; }
  const last = f.dest ? f.lastPrimaryIndex() : f.plan.length - 1;
  const rows = f.rows(false).filter(r => r.kind === 'wpt' && r.index <= last && !BitFlags.isAll(r.leg.flags, LegDefinitionFlags.MissedApproach));
  const ok = f.perf.ok(), v = f.vnav;
  const ftOf = (m: number | undefined): number | null => (m !== undefined && isFinite(m) ? m / 0.3048 : null);
  const destElev = f.dest && (f.dest as unknown as { altitude?: number }).altitude !== undefined ? ftOf((f.dest as unknown as { altitude: number }).altitude) : null;
  const orgElev = f.origin && (f.origin as unknown as { altitude?: number }).altitude !== undefined ? ftOf((f.origin as unknown as { altitude: number }).altitude) : null;
  const pts = rows.map((r: Row) => {
    const pr = ok && v ? v.pred.get(r.index) : undefined;
    const c = r.leg.calculated;
    const crsTrue = r.crs !== null && c ? (r.crs + (c.courseMagVar || 0) + 360) % 360 : null;
    const isDest = r.index === last && !!f.dest;
    const alt = pr && isFinite(pr.alt) ? pr.alt : isDest ? destElev : null;
    return { index: r.index, ident: r.ident, leg: r.leg, isFrom: r.isFrom, isTo: r.isTo, isDest, cumNm: r.isFrom ? null : f.distTo(r.index), crsTrue, altFt: alt };
  });
  const air = f.airborne();
  const legs: PlanIn['env']['legs'] = []; for (let i = 0; i < f.plan.length; i++) { legs.push(f.plan.getLeg(i)); }
  const env: WtEnv = {
    perf: f.perf, wt, legs, airborne: air, acAltFt: f.host.altFt(),
    sensed: air ? { dir: f.host.windDir(), spd: f.host.windSpd(), sat: sim ? sim.sat() : isaC(f.host.altFt()) + (f.perf.isa || 0) } : null,
  };
  return {
    mode: f.perf.mode, pts, fuelLb: f.fuelMgt.fuelLb(), ffLbh: f.fuelMgt.ffLbh(), gs: f.host.gs(), airborne: air, acAltFt: f.host.altFt(),
    startAltFt: orgElev !== null ? orgElev : f.host.altFt(), crzAltFt: f.perf.crzAlt !== null ? f.perf.crzAlt : f.perf.initCrz, env,
  };
}

/** fuel '16.5' (thousands, aircraft weight units) */
export function fmtFuelK(lb: number | null, kg: boolean): string {
  if (lb === null || !isFinite(lb)) { return '--.-'; }
  return (Math.max(0, lb) * (kg ? LBKG : 1) / 1000).toFixed(1);
}

export class PerfPlanPage implements Page {
  public readonly id = 'PERFPLAN';
  private pts: PlanPt[] = [];
  constructor(private readonly links: PerfPlanLinks, private readonly wt: WindTemp, private readonly sim: SimData | null, private pg = 1) { }
  private compute(c: Cdu): void {
    const x = planInput(c.fms, this.wt, this.sim);
    this.pts = x ? perfPlan(x) : [];
  }
  private pages(): number { return Math.max(1, Math.ceil(this.pts.length / 3)); }
  public next(c: Cdu): void { this.compute(c); this.pg = this.pg >= this.pages() ? 1 : this.pg + 1; }
  public prev(c: Cdu): void { this.compute(c); this.pg = this.pg <= 1 ? this.pages() : this.pg - 1; }
  public render(g: Grid, c: Cdu): void {
    this.compute(c);
    const n = this.pages(); this.pg = Math.min(Math.max(1, this.pg), n);
    g.title('PERF PLAN', `${this.pg}/${n}`);
    const f = c.fms, ok = f.perf.ok(), kg = !!f.ext.kg;
    const sl = this.pts.slice((this.pg - 1) * 3, this.pg * 3);
    if (this.pg === 1) {
      g.put(2, 2, sl[0] && sl[0].isFrom ? 'FROM' : 'TO'); g.put(2, 8, 'FUEL/ETE');
      if (sl[0] && sl[0].isFrom) { g.put(4, 2, 'TO'); }
    }
    sl.forEach((p, k) => {
      const L = 3 + k * 2;
      g.put(L, 1, p.ident.substring(0, 6), { big: true, col: p.isTo ? 'm' : 'g' });
      const fu = ok ? fmtFuelK(p.fuelLb, kg) : '--.-';
      const ete = p.isFrom ? '' : ok && p.eteMin !== null ? fmtEte(p.eteMin) : '--+--';
      g.put(L, 8, `${fu}/${ete}`, { big: true, col: 'g' });
      g.putR(L, `W/T${R_ARROW}`);
    });
    if (!this.pts.length) { g.put(3, 1, '-----', { big: true }); }
    prompt(g, 8, 'L', 'PERF INIT');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (side === 'L' && n === 4) { c.show(this.links.perfInit()); return; }
    if (c.entry()) { c.msg('NO INPUT ALLOWED'); return; }
    if (side === 'R' && n <= 3) {
      this.compute(c);
      const k = (this.pg - 1) * 3 + (n - 1);
      if (k < this.pts.length) { c.show(this.links.windTemp(k, this)); }
    }
  }
}

interface Pend { alt: number | null; dir: number | null; spd: number | null; temp: number | null }
export class WindTempPage implements Page {
  public readonly id = 'WINDTEMP';
  private pend: Pend = { alt: null, dir: null, spd: null, temp: null };
  constructor(private readonly links: PerfPlanLinks, private readonly wt: WindTemp, private readonly sim: SimData | null, private k: number, private readonly back: Page) { }
  private ctx(c: Cdu): { x: PlanIn | null; pts: PlanPt[] } { const x = planInput(c.fms, this.wt, this.sim); return { x, pts: x ? perfPlan(x) : [] }; }
  private clearPend(): void { this.pend = { alt: null, dir: null, spd: null, temp: null }; }
  public next(c: Cdu): void { const n = this.ctx(c).pts.length; if (n) { this.k = (this.k + 1) % n; this.clearPend(); } }
  public prev(c: Cdu): void { const n = this.ctx(c).pts.length; if (n) { this.k = (this.k + n - 1) % n; this.clearPend(); } }
  private pendValid(): boolean { const p = this.pend; return p.alt !== null && ((p.dir !== null && p.spd !== null) || p.temp !== null); }
  private anyPend(): boolean { const p = this.pend; return p.alt !== null || p.dir !== null || p.temp !== null; }
  public render(g: Grid, c: Cdu): void {
    const { x, pts } = this.ctx(c), n = Math.max(1, pts.length);
    this.k = Math.min(this.k, Math.max(0, pts.length - 1));
    g.title('WIND/TEMP', `${this.k + 1}/${n}`);
    g.put(2, 3, 'WAYPOINT'); g.putR(2, `RETURN${R_ARROW}`);
    const p = pts[this.k];
    if (!p || !x) { g.put(3, 1, '-----', { big: true }); return; }
    g.put(3, 1, p.ident, { big: true, col: 'g' });
    const trans = c.fms.perf.transAlt;
    const e = this.wt.get(p.leg);
    const altFt = this.pend.alt !== null ? this.pend.alt : e ? e.altFt : p.altFt;
    g.put(4, 3, 'ALTITUDE'); g.putR(4, 'WIND', {}, 22);
    if (this.pend.alt !== null) { g.put(5, 1, fmtAlt(this.pend.alt, trans), { big: true, inv: true, col: 'c' }); }
    else if (altFt !== null) { g.put(5, 1, fmtAlt(Math.round(altFt / 10) * 10, trans), { big: !!e, col: 'c' }); }
    else { g.put(5, 1, '-----'); }
    const wtNow = altFt !== null ? blendWt(x.env, p.index, altFt, p.cumNm !== null ? p.cumNm : 0) : null;
    const wind = (d: number, s: number): string => `${String(Math.round(d) % 360 || (s > 0 ? 360 : 0)).padStart(3, '0')}T/${Math.round(s)}`;
    if (this.pend.dir !== null && this.pend.spd !== null) { g.putR(5, wind(this.pend.dir, this.pend.spd), { big: true, inv: true, col: 'c' }); }
    else if (wtNow) { g.putR(5, wind(wtNow.dir, wtNow.spd), { big: !!(e && e.dir !== null), col: 'c' }); }
    else { g.putR(5, '---T/--'); }
    g.putR(6, 'TEMP', {}, 22);
    const tmp = (t: number): string => `${t < -0.5 ? '-' : '+'}${Math.abs(Math.round(t))}°C`;
    if (this.pend.temp !== null) { g.putR(7, tmp(this.pend.temp), { big: true, inv: true, col: 'c' }); }
    else if (wtNow) { g.putR(7, tmp(wtNow.sat), { big: !!(e && e.tempC !== null), col: 'c' }); }
    else { g.putR(7, '---°C'); }
    if (e || this.anyPend()) { prompt(g, 8, 'L', 'CLEAR'); }                       // POM 5-33: 'upon entry of any data' (fig 5-27)
    if (this.pendValid()) { prompt(g, 8, 'R', 'ENTER'); }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = c.entry();
    if (side === 'R' && n === 1) { if (s) { c.msg('NO INPUT ALLOWED'); return; } c.show(this.back); return; }
    const { pts } = this.ctx(c), p = pts[this.k];
    if (!p) { return; }
    if (side === 'L' && n === 4) {
      if (s) { c.msg('NO INPUT ALLOWED'); return; }
      if (this.wt.get(p.leg) || this.anyPend()) { this.wt.set(p.leg, null); this.clearPend(); }
      return;
    }
    if (side === 'R' && n === 4) {
      if (s) { c.msg('NO INPUT ALLOWED'); return; }
      if (!this.pendValid()) { return; }
      const old = this.wt.get(p.leg), pd = this.pend;
      const ent: WtEntry = { altFt: pd.alt!, dir: pd.dir !== null ? pd.dir : old ? old.dir : null, spd: pd.spd !== null ? pd.spd : old ? old.spd : null,
        tempC: pd.temp !== null ? pd.temp : old ? old.tempC : null };
      this.wt.set(p.leg, ent); this.clearPend(); return;
    }
    if (!s) { return; }
    if (side === 'L' && n === 2) {
      const a = parseAltEntry(s); if (a === null) { c.msg('INVALID ENTRY'); return; }
      this.pend.alt = a; c.consume(); return;
    }
    if (side === 'R' && n === 2) {
      const m = /^(\d{1,3})T?\/(\d{1,3})$/.exec(s); if (!m) { c.msg('INVALID ENTRY'); return; }
      const d = +m[1], v = +m[2]; if (d > 360 || v > 250) { c.msg('INVALID ENTRY'); return; }
      this.pend.dir = d % 360; this.pend.spd = v; c.consume(); return;
    }
    if (side === 'R' && n === 3) {
      const m = /^([-+M]?)(\d{1,2})$/.exec(s); if (!m) { c.msg('INVALID ENTRY'); return; }
      const t = (m[1] === '-' || m[1] === 'M' ? -1 : 1) * +m[2]; if (t < -99 || t > 60) { c.msg('INVALID ENTRY'); return; }
      this.pend.temp = t; c.consume(); return;
    }
    c.msg('NO INPUT ALLOWED');
  }
}
/** WIND/TEMP altitude entry: FL370, 370 (flight level), 4-5 digits (feet); 0..45000 ft */
export function parseAltEntry(s: string): number | null {
  let m = /^FL(\d{1,3})$/.exec(s); if (m) { const v = +m[1] * 100; return v <= 45000 ? v : null; }
  m = /^(\d{1,3})$/.exec(s); if (m) { const v = +m[1] * 100; return v <= 45000 ? v : null; }
  m = /^(\d{4,5})$/.exec(s); if (m) { const v = +m[1]; return v <= 45000 ? v : null; }
  return null;
}
