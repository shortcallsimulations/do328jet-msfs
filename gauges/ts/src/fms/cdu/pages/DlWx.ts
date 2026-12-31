// DO328JET FMS - DATALINK WINDS / WINDS ALOFT and TEXT WX (v1.34, 2026-10-26), from DATALINK INDEX 1/2 1R / 3L.
// DATALINK WINDS 1/X, WINDS ALOFT 1/X: FMZ-2000 POM A28-1146-133 p. 6-56..6-59, figs 6-87..6-90.
//   1L / 1R INCLUDE FPL WPTS YES OR NO (default YES); 2L 3L 2R 3R waypoints for the request (identifier 1-5 characters, up to 52, four per
//   page, a '---' prompt at the next free slot): inverse video until winds aloft data exists for it, then a prompt to WINDS ALOFT;
//   *DELETE* removes.  4R SEND REQST -> SENDING -> NEW WINDS AVAIL (alerting) and the page shows <FPL WPTS (the active flight plan's
//   waypoints), the requested waypoints with data, 4L REJECT (wind model unchanged) / 4R ACCEPT (the flight plan waypoint winds loaded
//   into the FMS wind model).  4L DATALINK.
//   WINDS ALOFT: 1L waypoint, ALT / WIND / TEMP for four levels, NEXT / PREV through the waypoints, 4L DATALINK, 4R DLK WINDS.
//   DATA SOURCE (INFERRED mapping, as the FLT PLAN uplink): the 'ground service provider' is the SimBrief OFP of the pilot ID on DATALINK
//   2/2 ADDRESS - the same request DATALINK FLT PLAN makes (shared/Ofp fetchOfp; no other network access).  The OFP navlog winds
//   (wind_data levels per fix; else the fix's planned-altitude wind) of the waypoints that match the active plan (same identifier within
//   30 NM) / the requested identifiers.  Four levels shown (INFERRED): the highest OFP level at or below the planned cruise altitude
//   (+1000 ft) and the three below it.  Without a pilot ID: SET DATALINK ADDRESS; no answer: WINDS NOT RECEIVED (INFERRED messages).
//   NOT MODELLED: the FMS wind model has no user in this basic-perf FMS (CURRENT GS/FF predictions use the present ground speed and the
//   WIND/TEMP pages are FULL PERF) - ACCEPT stores the winds (fms.ext.dlWinds) only.
// TEXT WX (POM 6-49 / 6-50: a Management Unit function - 'Refer to the MU and/or GSP operating manual'; the pages are INFERRED from the
//   POM's own AFIS weather pages, AVAIL WX REPORTS / TERMINAL WEATHER figs 6-50 / 6-51):
//   TEXT WX 1/1: up to five stations 1L 1R 2L 2R 3L (default the active plan's origin, destination and alternate), identifier entry /
//   *DELETE*; inverse video until a report has been received, then a prompt to the report; 4R SEND REQST -> SENDING -> NEW WX REPORTS
//   AVAIL (alerting); 4L DATALINK.  Report page TEXT WX n/m: STATION / DATE, the METAR and TAF text wrapped (small), NEXT / PREV; 4L
//   DATALINK, 4R WX LIST.  DATA SOURCE: the sim's own weather reports (msfs-sdk FacilityLoader METAR / TAF - the weather the sim flies;
//   no network access); a station without a report stays inverse.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { MSG, isIdent } from '../../core/Format';
import { gcNm } from '../../core/Fms';
import type { OfpJson } from '../../../shared/Ofp';
import { R_ARROW, prompt } from './Common';
import { dl } from './Datalink';

export interface DlWxLinks { datalink(): Page; dateMs(): number }
export interface WindLvl { altFt: number; dir: number; kt: number; oatC: number | null }
export interface WptWind { ident: string; lat: number; lon: number; lvls: WindLvl[] }
export interface WxRep { ident: string; metar: string; taf: string; day: number; hour: number; min: number }
export type OfpSrc = (user: string) => Promise<OfpJson>;
export type WxSrc = (ident: string) => Promise<WxRep | null>;
const MAX_WPTS = 52;
export const MSG_WINDS = 'NEW WINDS AVAIL', MSG_WX = 'NEW WX REPORTS AVAIL';

// ------------------------------------------------------------------------------------------------------------------- OFP winds
const num = (v: unknown): number => { const x = parseFloat(String(v)); return isFinite(x) ? x : NaN; };
/** the OFP navlog winds per fix (TOC / TOD left out) and the planned cruise altitude */
export function ofpWinds(j: OfpJson): { cruiseFt: number; fixes: WptWind[] } {
  const raw = j.navlog && j.navlog.fix ? (Array.isArray(j.navlog.fix) ? j.navlog.fix : [j.navlog.fix]) : [];
  const fixes: WptWind[] = [];
  for (const f of raw as Record<string, unknown>[]) {
    const ident = String(f && f.ident || '').toUpperCase();
    if (!ident || ident === 'TOC' || ident === 'TOD') { continue; }
    const wd = f.wind_data as { level?: unknown } | undefined, lv = wd && wd.level ? (Array.isArray(wd.level) ? wd.level : [wd.level]) : [];
    let lvls: WindLvl[] = (lv as Record<string, unknown>[]).map(l => ({ altFt: num(l.altitude), dir: num(l.wind_dir), kt: num(l.wind_spd), oatC: isFinite(num(l.oat)) ? num(l.oat) : null }))
      .filter(l => isFinite(l.altFt) && isFinite(l.dir) && isFinite(l.kt));
    if (!lvls.length && isFinite(num(f.wind_dir)) && isFinite(num(f.altitude_feet))) {
      lvls = [{ altFt: num(f.altitude_feet), dir: num(f.wind_dir), kt: num(f.wind_spd) || 0, oatC: isFinite(num(f.oat)) ? num(f.oat) : null }];
    }
    if (!lvls.length) { continue; }
    lvls.sort((a, b) => a.altFt - b.altFt);
    fixes.push({ ident, lat: num(f.pos_lat), lon: num(f.pos_long), lvls });
  }
  const g = j.general as Record<string, unknown> | undefined;
  return { cruiseFt: g ? num(g.initial_altitude) || 0 : 0, fixes };
}
/** the four levels shown: the highest at or below the cruise altitude (+1000 ft) and the three below it */
export function pick4(lvls: WindLvl[], cruiseFt: number): WindLvl[] {
  let h = lvls.length - 1;
  if (cruiseFt > 0) { while (h > 0 && lvls[h].altFt > cruiseFt + 1000) { h--; } }
  return lvls.slice(Math.max(0, h - 3), h + 1);
}
const fAlt = (ft: number): string => (ft >= 18000 ? 'FL' + String(Math.round(ft / 100)).padStart(3, '0') : String(Math.round(ft)).padStart(5, '0'));
const fTemp = (c: number | null): string => (c === null ? '---°C' : `${c < 0 ? '-' : '+'}${Math.abs(Math.round(c))}°C`);

// ------------------------------------------------------------------------------------------------------------------- DATALINK WINDS
interface DlwState {
  incl: boolean; wpts: string[]; state: 'idle' | 'sending' | 'review'; cruiseFt: number;
  data: Record<string, WptWind>; fpl: WptWind[];
}
export function dlw(c: Cdu): DlwState {
  let s = c.ext.dlw as DlwState | undefined;
  if (!s) { s = { incl: true, wpts: [], state: 'idle', cruiseFt: 0, data: {}, fpl: [] }; c.ext.dlw = s; }
  return s;
}
/** slot k of a page: 2L, 3L, 2R, 3R */
const SLOT: [Side, number][] = [['L', 2], ['L', 3], ['R', 2], ['R', 3]];

export class DatalinkWindsPage implements Page {
  public readonly id = 'DLWINDS';
  private pg = 0;
  constructor(private readonly links: DlWxLinks, private readonly ofp: OfpSrc) { }
  private pages(c: Cdu): number { const s = dlw(c); return s.state === 'review' ? Math.max(1, Math.ceil(s.wpts.length / 4)) : Math.min(13, Math.floor(s.wpts.length / 4) + 1); }
  public next(c: Cdu): void { if (this.pg < this.pages(c) - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public render(g: Grid, c: Cdu): void {
    const s = dlw(c), np = this.pages(c); if (this.pg >= np) { this.pg = np - 1; }
    g.title('DATALINK WINDS', `${this.pg + 1}/${np}`);
    const review = s.state === 'review';
    if (review) { if (s.incl && s.fpl.length) { prompt(g, 3, 'L', 'FPL WPTS'); } }
    else {
      g.put(2, 3, 'INCLUDE FPL WPTS'); g.put(3, 1, s.incl ? 'YES' : 'NO', { big: true, col: 'c' });
      g.put(3, 18, 'OR', { big: true }); g.putR(3, (s.incl ? 'NO' : 'YES') + R_ARROW);
    }
    for (let k = 0; k < 4; k++) {
      const i = this.pg * 4 + k, id = s.wpts[i], [side, n] = SLOT[k], L = 2 * n + 1;
      if (id) {
        if (s.data[id]) { prompt(g, L, side, id); }
        else if (!review) { if (side === 'L') { g.put(L, 1, id, { inv: true }); } else { g.putR(L, id, { inv: true }); } }
      } else if (!review && i === s.wpts.length && i < MAX_WPTS) {
        if (side === 'L') { g.put(L, 1, '---'); } else { g.putR(L, '---'); }
      }
    }
    if (review) { prompt(g, 8, 'L', 'REJECT'); prompt(g, 8, 'R', 'ACCEPT'); return; }
    prompt(g, 8, 'L', 'DATALINK');
    if (s.state === 'sending') { g.putR(8, 'SENDING'); } else { prompt(g, 8, 'R', 'SEND REQST'); }
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const s = dlw(c), e = c.entry(), review = s.state === 'review';
    if (n === 4) {
      if (e) { c.msg(MSG.NO_INPUT); return; }
      if (review) {
        if (side === 'R') { c.fms.ext.dlWinds = s.fpl.slice(); }          // ACCEPT: into the FMS wind model (see the header)
        s.state = 'idle'; this.pg = 0; return;
      }
      if (side === 'L') { c.show(this.links.datalink()); return; }
      if (s.state !== 'sending') { return this.send(c); }
      return;
    }
    if (n === 1) {
      if (e) { c.msg(MSG.NO_INPUT); return; }
      if (review && side === 'L' && s.incl && s.fpl.length) { c.show(new WindsAloftPage(this.links, this, s.fpl, s.cruiseFt)); return; }
      if (!review && side === 'R') { s.incl = !s.incl; }
      return;
    }
    const k = SLOT.findIndex(([sd, ln]) => sd === side && ln === n), i = this.pg * 4 + k, id = s.wpts[i];
    if (!e) { if (id && s.data[id]) { c.show(new WindsAloftPage(this.links, this, [s.data[id]], s.cruiseFt)); } return; }
    if (review || s.state === 'sending') { c.msg(MSG.NO_INPUT); return; }
    if (e === 'DELETE') { if (!id) { c.msg(MSG.INVALID_DELETE); return; } s.wpts.splice(i, 1); c.consume(); return; }
    if (i > s.wpts.length || i >= MAX_WPTS) { c.msg(MSG.NO_INPUT); return; }
    if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
    if (!(c.fms.custom && c.fms.custom.wpt(e)) && !(await c.fms.nav.search(e)).length) { c.msg(MSG.NOT_IN_DB); return; }
    if (id) { s.wpts[i] = e; } else { s.wpts.push(e); }
    c.consume();
  }
  /** SEND REQST: the OFP winds for the active plan's waypoints and the requested ones */
  private async send(c: Cdu): Promise<void> {
    const s = dlw(c), user = dl(c).user;
    if (!user) { c.msg('SET DATALINK ADDRESS'); return; }
    s.state = 'sending'; c.touch();
    this.ofp(user).then(j => {
      const w = ofpWinds(j); s.cruiseFt = w.cruiseFt;
      const f = c.fms, fpl: WptWind[] = [];
      if (s.incl) {
        const pts: { ident: string; lat: number; lon: number }[] = [];
        for (const r of f.rows()) {
          const cl = r.leg.calculated;
          if (r.kind === 'wpt' && r.ident && cl && cl.endLat !== undefined && cl.endLon !== undefined) { pts.push({ ident: r.ident, lat: cl.endLat, lon: cl.endLon }); }
        }
        if (f.dest) { pts.push({ ident: f.dest.icaoStruct.ident, lat: f.dest.lat, lon: f.dest.lon }); }
        for (const p of pts) {
          const m = w.fixes.find(x => x.ident === p.ident && (!isFinite(x.lat) || gcNm(p.lat, p.lon, x.lat, x.lon) < 30));
          if (m && !fpl.some(x => x.ident === m.ident)) { fpl.push(m); }
        }
      }
      s.fpl = fpl;
      for (const id of s.wpts) { const m = w.fixes.find(x => x.ident === id); if (m) { s.data[id] = m; } }
      s.state = 'review'; this.pg = 0;
      c.msg(MSG_WINDS, true);
    }, (err) => { s.state = 'idle'; c.msg('WINDS NOT RECEIVED'); console.warn('[DO328 FMS] datalink winds', err); }).then(() => c.touch());
  }
}

export class WindsAloftPage implements Page {
  public readonly id = 'WINDSALOFT';
  private pg = 0;
  constructor(private readonly links: DlWxLinks, private readonly back: Page, private readonly list: WptWind[], private readonly cruiseFt: number) { }
  public next(): void { if (this.pg < this.list.length - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public render(g: Grid): void {
    const w = this.list[this.pg];
    g.title('WINDS ALOFT', `${this.pg + 1}/${Math.max(1, this.list.length)}`);
    if (!w) { return; }
    g.put(2, 2, w.ident, { big: true, col: 'g' });
    g.put(3, 3, 'ALT'); g.put(3, 10, 'WIND'); g.put(3, 19, 'TEMP');
    pick4(w.lvls, this.cruiseFt).forEach((l, k) => {
      const L = 4 + k;
      g.put(L, 2, fAlt(l.altFt), { col: 'c' });
      g.put(L, 9, `${String(Math.round(l.dir) % 360 || 360).padStart(3, '0')}/${String(Math.round(l.kt)).padStart(3)}`, { col: 'c' });
      g.putR(L, fTemp(l.oatC), { col: 'c' }, 22);
    });
    prompt(g, 8, 'L', 'DATALINK'); prompt(g, 8, 'R', 'DLK WINDS');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? this.links.datalink() : this.back); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

// ------------------------------------------------------------------------------------------------------------------- TEXT WX
interface TwxState { st: string[]; rep: Record<string, WxRep | null>; state: 'idle' | 'sending'; init: boolean }
export function twx(c: Cdu): TwxState {
  let s = c.ext.twx as TwxState | undefined;
  if (!s) { s = { st: ['', '', '', '', ''], rep: {}, state: 'idle', init: false }; c.ext.twx = s; }
  if (!s.init) {                                                         // first display: the active plan's airports (INFERRED)
    const f = c.fms, ids = [f.origin, f.dest, f.altn.dest].map(a => (a ? a.icaoStruct.ident : '')).filter((x, k, a) => !!x && a.indexOf(x) === k);
    if (ids.length) { s.init = true; ids.forEach((x, k) => { s!.st[k] = x; }); }
  }
  return s;
}
/** station slot k: 1L 1R 2L 2R 3L */
const WSLOT: [Side, number][] = [['L', 1], ['R', 1], ['L', 2], ['R', 2], ['L', 3]];

export class TextWxPage implements Page {
  public readonly id = 'TEXTWX';
  constructor(private readonly links: DlWxLinks, private readonly wx: WxSrc | null) { }
  public render(g: Grid, c: Cdu): void {
    const s = twx(c);
    g.title('TEXT WX', '1/1');
    WSLOT.forEach(([side, n], k) => {
      const id = s.st[k], L = 2 * n;
      if (!id) { if (side === 'L') { g.put(L, 1, '----'); } else { g.putR(L, '----'); } return; }
      if (s.rep[id]) { prompt(g, L, side, id); } else if (side === 'L') { g.put(L, 2, id, { inv: true }); } else { g.putR(L, id, { inv: true }, 23); }
    });
    prompt(g, 8, 'L', 'DATALINK');
    if (s.state === 'sending') { g.putR(8, 'SENDING'); } else { prompt(g, 8, 'R', 'SEND REQST'); }
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const s = twx(c), e = c.entry();
    if (n === 4) {
      if (e) { c.msg(MSG.NO_INPUT); return; }
      if (side === 'L') { c.show(this.links.datalink()); } else if (s.state !== 'sending') { this.send(c); }
      return;
    }
    const k = WSLOT.findIndex(([sd, ln]) => sd === side && ln === n); if (k < 0) { if (e) { c.msg(MSG.NO_INPUT); } return; }
    const id = s.st[k];
    if (!e) { const r = id ? s.rep[id] : null; if (r) { c.show(new WxReportPage(this.links, this, r)); } return; }
    if (e === 'DELETE') { if (!id) { c.msg(MSG.INVALID_DELETE); return; } s.st[k] = ''; c.consume(); return; }
    if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
    const ap = await c.fms.nav.airport(e);
    if (!ap) { c.msg((await c.fms.nav.search(e)).length ? MSG.NOT_AIRPORT : MSG.NOT_IN_DB); return; }
    s.st[k] = e; s.init = true; c.consume();
  }
  private send(c: Cdu): void {
    const s = twx(c), ids = s.st.filter(x => !!x), src = this.wx;
    s.state = 'sending'; s.init = true; c.touch();
    Promise.all(ids.map(id => (src ? src(id).catch(() => null) : Promise.resolve(null)).then(r => { s.rep[id] = r && (r.metar || r.taf) ? r : null; })))
      .then(() => { s.state = 'idle'; c.msg(MSG_WX, true); c.touch(); });
  }
}

const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
/** report text lines: 'METAR: ...' / 'TAF: ...' wrapped to the screen (first line column 2, continuation column 4) */
export function wxLines(r: WxRep): string[] {
  const body = (t: string, kw: string): string => t.trim().replace(new RegExp(`^${kw}\\s+`), '').replace(new RegExp(`^${r.ident}\\s+`), '').replace(/\s+/g, ' ');
  const out: string[] = [];
  const wrap = (head: string, t: string): void => {
    const words = (head + ' ' + t).split(' '); let cur = '', first = true;
    for (const w of words) {
      const max = first ? 23 : 21;
      if (cur && (cur + ' ' + w).length > max) { out.push((first ? ' ' : '   ') + cur); cur = w; first = false; } else { cur = cur ? cur + ' ' + w : w; }
      while (cur.length > (first ? 23 : 21)) { const m = first ? 23 : 21; out.push((first ? ' ' : '   ') + cur.substring(0, m)); cur = cur.substring(m); first = false; }
    }
    if (cur) { out.push((first ? ' ' : '   ') + cur); }
  };
  if (r.metar) { wrap('METAR:', body(r.metar, 'METAR')); }
  if (r.taf) { wrap('TAF:', body(r.taf, 'TAF')); }
  return out;
}
export class WxReportPage implements Page {
  public readonly id = 'WXREPORT';
  private pg = 0;
  private readonly lines: string[];
  private readonly date: string;
  constructor(private readonly links: DlWxLinks, private readonly back: Page, private readonly r: WxRep) {
    this.lines = wxLines(r);
    // report date: the observation day in the sim's month (the previous month when the day is ahead of today) - INFERRED
    const d = new Date(links.dateMs());
    let m = d.getUTCMonth(), y = d.getUTCFullYear(); if (r.day > d.getUTCDate()) { m--; if (m < 0) { m = 11; y--; } }
    this.date = r.day > 0 ? `${String(r.day).padStart(2, '0')}${MON[m]}${String(y % 100).padStart(2, '0')}` : '';
  }
  private get pages(): number { return Math.max(1, Math.ceil(this.lines.length / 4)); }
  public next(): void { if (this.pg < this.pages - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public render(g: Grid): void {
    g.title('TEXT WX', `${this.pg + 1}/${this.pages}`);
    g.put(2, 2, 'STATION'); g.put(2, 19, 'DATE');
    g.put(3, 1, this.r.ident, { big: true, col: 'g' }); if (this.date) { g.putR(3, this.date, {}, 23); }
    this.lines.slice(this.pg * 4, this.pg * 4 + 4).forEach((t, k) => g.put(4 + k, 1, t));
    prompt(g, 8, 'L', 'DATALINK'); prompt(g, 8, 'R', 'WX LIST');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? this.links.datalink() : this.back); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}
