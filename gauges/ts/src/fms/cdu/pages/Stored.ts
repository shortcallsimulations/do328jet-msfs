// DO328JET FMS - custom data base pages (FMS build 3, 2026-10-09; FMZ-2000 POM 6-3..6-12, figs 6-7..6-18; spec_B rules 11-23):
// FLIGHT PLAN LIST (stored plans, 4 per page in column order, SHOW FPL creates / opens), the stored plan page '<NAME> FPL' (ORIGIN,
// DIST/ETE @ GS, route by VIA.TO, DEST - close by moving the destination into VIA.TO), FLT PLAN SELECT (ACTIVATE / INVERT/ACTIVATE
// with CONFIRM REPLACING ACTIVE FLIGHT PLAN), PILOT WPT LIST and PILOT WAYPOINT (LAT LON, P/B/D or P/B/P/B; RETURN completes the
// entry that opened it - rule 22).  STORED FPL PERF needs FULL PERF (not in this installation): NOT AVAILABLE.
import { Facility, GeoCircle, GeoPoint, ICAO, MagVar } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { gcNm, bearingTrue, offsetLL } from '../../core/Fms';
import { MSG, fmtCrs, fmtEte, fmtLat, fmtLon, isIdent, parseAirway, parseLatLon } from '../../core/Format';
import { SPlan, SWpt, isPlanName } from '../../core/Custom';
import { L_ARROW, R_ARROW, StubPage, prompt, resolveIdent } from './Common';

export interface StoredLinks { activeFpl(page?: number): Page; navIndex(): Page }
const swpt = (f: Facility): SWpt => ({ ident: f.icaoStruct.ident, icao: { type: f.icaoStruct.type, region: f.icaoStruct.region, airport: f.icaoStruct.airport, ident: f.icaoStruct.ident }, lat: f.lat, lon: f.lon });
/** name list 4 per page: 2L, 3L, 2R, 3R (column order, fig 6-8) */
function listSlots(names: string[], pg: number): (string | undefined)[] { return [names[pg * 4], names[pg * 4 + 2], names[pg * 4 + 1], names[pg * 4 + 3]]; }

export class FplListPage implements Page {
  public readonly id = 'FPLLIST';
  private pg = 0;
  constructor(private readonly links: StoredLinks) { }
  private names(c: Cdu): string[] { return c.fms.custom ? c.fms.custom.plans() : []; }
  public next(c: Cdu): void { if ((this.pg + 1) * 4 < this.names(c).length) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public render(g: Grid, c: Cdu): void {
    const ns = this.names(c), pages = Math.max(1, Math.ceil(ns.length / 4)); this.pg = Math.min(this.pg, pages - 1);
    g.title('FLIGHT PLAN LIST', `${this.pg + 1}/${pages}`, 3);
    g.put(2, 2, 'SHOW FPL'); g.put(2, 15, 'ORG/DEST');
    g.put(3, 1, '----------'); g.putR(3, '-----');
    const sl = listSlots(ns, this.pg);
    if (sl[0]) { g.put(4, 1, sl[0], { col: 'o' }); } if (sl[1]) { g.putR(4, sl[1], { col: 'o' }); }
    if (sl[2]) { g.put(6, 1, sl[2], { col: 'o' }); } if (sl[3]) { g.putR(6, sl[3], { col: 'o' }); }
    prompt(g, 8, 'R', 'FPL SEL');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const e = c.entry(), cu = c.fms.custom; if (!cu) { return; }
    if (n === 4 && side === 'R') { c.show(new FplSelectPage(this.links)); return; }
    if (n === 1 && side === 'L') {
      if (!e) { return; } if (!isPlanName(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      if (!cu.get(e)) { cu.create(e); }
      c.consume(); c.show(new StoredPlanPage(e, this.links)); return;
    }
    if (n === 2 || n === 3) {
      const sl = listSlots(this.names(c), this.pg), name = sl[(n - 2) * 2 + (side === 'R' ? 1 : 0)];
      if (!name) { if (e) { c.msg(MSG.NO_INPUT); } return; }
      if (!e) { c.setSp(name); return; }
      if (e === 'DELETE') { cu.del(name); c.consume(); return; }
      c.msg(MSG.INVALID_ENTRY); return;
    }
    if (e) { c.msg(MSG.NO_INPUT); }
  }
}

type PSlot = { t: 'orig' } | { t: 'wpt'; k: number } | { t: 'via' } | { t: 'dest' };
export class StoredPlanPage implements Page {
  public readonly id = 'SFPL';
  private pg = 1;
  constructor(private readonly name: string, private readonly links: StoredLinks) { }
  private plan(c: Cdu): SPlan | null { return c.fms.custom ? c.fms.custom.get(this.name) : null; }
  private slots(p: SPlan): PSlot[] { const out: PSlot[] = [{ t: 'orig' }]; p.wpts.forEach((_w, k) => out.push({ t: 'wpt', k })); out.push(p.closed ? { t: 'dest' } : { t: 'via' }); return out; }
  private pages(p: SPlan): number { return Math.max(1, Math.ceil(this.slots(p).length / 3)); }
  public next(c: Cdu): void { const p = this.plan(c); if (p && this.pg < this.pages(p)) { this.pg++; } }
  public prev(): void { if (this.pg > 1) { this.pg--; } }
  /** points with positions: origin, waypoints, destination */
  private pts(p: SPlan): { lat: number; lon: number }[] {
    const o = p as SPlan & { oLat?: number; oLon?: number; dLat?: number; dLon?: number };
    const a: { lat: number; lon: number }[] = [];
    if (o.oLat !== undefined) { a.push({ lat: o.oLat, lon: o.oLon! }); }
    for (const w of p.wpts) { a.push(w); }
    if (o.dLat !== undefined) { a.push({ lat: o.dLat, lon: o.dLon! }); }
    return a;
  }
  public render(g: Grid, c: Cdu): void {
    const p = this.plan(c);
    if (!p) { g.title('FLIGHT PLAN LIST', '1/1', 3); g.put(5, 4, 'PLAN DELETED'); prompt(g, 8, 'L', 'FPL LIST'); return; }
    const n = this.pages(p); this.pg = Math.min(this.pg, n);
    g.title(`${p.name} FPL`, `${this.pg}/${n}`);
    const pts = this.pts(p); let tot = 0; for (let i = 1; i < pts.length; i++) { tot += gcNm(pts[i - 1].lat, pts[i - 1].lon, pts[i].lat, pts[i].lon); }
    const sl = this.slots(p).slice((this.pg - 1) * 3, this.pg * 3);
    const o = p as SPlan & { oLat?: number; oLon?: number };
    sl.forEach((s, i) => {
      const L = 2 + i * 2;
      if (s.t === 'orig') {
        g.put(L, 2, 'ORIGIN'); g.put(L, 11, 'DIST/ETE'); g.put(L, 22, 'GS');
        g.put(L + 1, 1, p.origin || '----', { big: !!p.origin, col: 'g' });
        if (pts.length > 1) { g.put(L + 1, 8, `${Math.round(tot)}/${fmtEte(tot / p.gs * 60)}`, { col: 'g' }); }
        g.put(L + 1, 19, '@'); g.putR(L + 1, String(p.gs), { big: p.gsEntered, col: 'c' }, 23);
      } else if (s.t === 'wpt') {
        const w = p.wpts[s.k], prev = s.k === 0 ? (o.oLat !== undefined ? { lat: o.oLat, lon: o.oLon! } : null) : p.wpts[s.k - 1];
        if (prev) { const d = gcNm(prev.lat, prev.lon, w.lat, w.lon); g.put(L, 2, fmtCrs(bearingTrue(prev.lat, prev.lon, w.lat, w.lon) - c.fms.host.magvar()), { col: 'g' }); g.put(L, 7, (d < 100 ? d.toFixed(1) : String(Math.round(d))) + 'NM', { col: 'g' }); }
        g.put(L + 1, 1, w.ident, { big: true, col: 'g' });
      } else if (s.t === 'via') {
        g.put(L, 2, 'VIA.TO'); g.put(L, 20, 'DEST'); g.put(L + 1, 1, '------'); g.putR(L + 1, p.dest || '-----', { big: !!p.dest, col: 'g' });
      } else { g.put(L, 20, 'DEST'); g.putR(L + 1, p.dest, { big: true, col: 'g' }); }
    });
    prompt(g, 8, 'L', 'FPL LIST'); prompt(g, 8, 'R', 'FPL SEL');
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const cu = c.fms.custom, p = this.plan(c), e = c.entry();
    if (n === 4) { c.show(side === 'L' ? new FplListPage(this.links) : new FplSelectPage(this.links, this.name)); return; }
    if (!cu || !p) { return; }
    const s = this.slots(p)[(this.pg - 1) * 3 + n - 1]; if (!s) { if (e) { c.msg(MSG.NO_INPUT); } return; }
    const save = (): void => { cu.put(p); c.consume(); };
    const ap = async (id: string): Promise<Facility | null> => { const a = await c.fms.nav.airport(id); return a || (await c.fms.nav.search(id))[0] || null; };
    const o = p as SPlan & { oLat?: number; oLon?: number; dLat?: number; dLon?: number };
    if (s.t === 'orig') {
      if (side === 'R') {
        if (!e) { return; } const v = +e; if (!/^\d{2,3}$/.test(e) || v < 75 || v > 750) { c.msg(MSG.INVALID_ENTRY); return; }
        p.gs = v; p.gsEntered = true; save(); return;
      }
      if (!e) { if (p.origin) { c.setSp(p.origin); } return; }
      if (e === 'DELETE') { cu.del(p.name); c.consume(); c.show(new FplListPage(this.links)); return; }   // rule 16(b)
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const f = await ap(e); if (!f) { c.msg(MSG.NOT_IN_DB); return; }
      p.origin = e; o.oLat = f.lat; o.oLon = f.lon; save(); return;
    }
    if ((s.t === 'via' || s.t === 'dest') && side === 'R') {
      if (!e) { if (p.dest) { c.setSp(p.dest); } return; }
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const f = await ap(e); if (!f) { c.msg(MSG.NOT_IN_DB); return; }
      p.dest = e; p.closed = false; o.dLat = f.lat; o.dLon = f.lon; save(); return;
    }
    if (side === 'R') { if (e) { c.msg(MSG.NO_INPUT); } return; }
    const at = s.t === 'wpt' ? s.k : p.wpts.length;
    if (!e) { if (s.t === 'wpt') { c.setSp(p.wpts[s.k].ident); } return; }
    if (e === 'DELETE') {
      if (s.t === 'wpt') { p.wpts.splice(s.k, 1); save(); return; }
      if (s.t === 'dest') { p.closed = false; save(); return; }
      c.msg(MSG.INVALID_DELETE); return;
    }
    if (s.t === 'dest') { c.msg(MSG.NO_INPUT); return; }
    if (isIdent(e)) {
      if (p.dest === e && s.t === 'via') { p.closed = true; save(); return; }               // rule 15
      const pw = cu.wpt(e);
      if (pw) { p.wpts.splice(at, 0, { ident: pw.ident, icao: null, lat: pw.lat, lon: pw.lon }); save(); return; }
      await resolveIdent(c, e, (f) => { p.wpts.splice(at, 0, swpt(f)); save(); });
      return;
    }
    const aw = parseAirway(e);
    if (aw && aw.end) {
      const prev = at > 0 ? p.wpts[at - 1] : null;
      let from: Facility | null = null;
      if (aw.start) { from = (await c.fms.nav.search(aw.start))[0] || null; if (from) { p.wpts.splice(at, 0, swpt(from)); } }
      else if (prev && prev.icao) { from = await c.fms.nav.facility(ICAO.value(prev.icao.type, prev.icao.region, prev.icao.airport, prev.icao.ident)); }
      if (!from) { c.msg(MSG.WPT_NOT_FOUND); return; }
      const w = await c.fms.nav.airwayLeg(aw.awy, from, aw.end);
      if (w === null) { c.msg(MSG.WPT_NOT_FOUND); return; } if (w === 'end') { c.msg(MSG.END_NOT_FOUND); return; }
      p.wpts.splice(at + (aw.start ? 1 : 0), 0, ...w.map(swpt)); save(); return;
    }
    c.msg(MSG.INVALID_ENTRY);                                            // temporary waypoints are not allowed in stored plans (rule 14)
  }
}

export class FplSelectPage implements Page {
  public readonly id = 'FPLSEL';
  private confirm: 'ACT' | 'INV' | '' = '';
  constructor(private readonly links: StoredLinks, private name = '') { }
  public render(g: Grid, c: Cdu): void {
    g.title('FLT PLAN SELECT', '1/1', 5);
    if (this.confirm) { g.put(5, 4, 'CONFIRM  REPLACING', { big: true }); g.put(6, 4, 'ACTIVE FLIGHT PLAN', { big: true }); prompt(g, 8, 'L', 'NO'); prompt(g, 8, 'R', 'YES'); return; }
    g.put(2, 2, 'FLT PLAN');
    if (this.name) { g.put(3, 1, this.name, { big: true, col: 'o' }); } else { g.put(3, 1, '----------'); }
    g.putR(3, 'ACTIVATE' + R_ARROW, { big: true }); g.putR(5, 'INVERT/ACTIVATE' + R_ARROW, { big: true }); g.putR(7, 'STORED FPL PERF' + R_ARROW, { big: true });
    prompt(g, 8, 'L', 'FPL LIST');
    void c;
  }
  private async go(c: Cdu, inv: boolean): Promise<void> {
    const cu = c.fms.custom; if (!cu) { return; }
    const m = await cu.activate(c.fms, this.name, inv); if (m) { c.msg(m); }
    this.confirm = ''; c.show(this.links.activeFpl(1));
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const e = c.entry(), cu = c.fms.custom; if (!cu) { return; }
    if (this.confirm) {
      if (n === 4 && side === 'L') { this.confirm = ''; return; }
      if (n === 4 && side === 'R') { await this.go(c, this.confirm === 'INV'); }
      return;
    }
    if (n === 4 && side === 'L') { c.show(new FplListPage(this.links)); return; }
    if (n === 1 && side === 'L') {
      if (!e) { return; } if (!isPlanName(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      c.consume();
      if (!cu.get(e)) { cu.create(e); c.show(new StoredPlanPage(e, this.links)); return; }       // rule 18: undefined -> definition
      this.name = e; return;
    }
    if (side === 'R' && (n === 1 || n === 2)) {
      if (!this.name || !cu.get(this.name)) { c.msg(MSG.INVALID_ENTRY); return; }
      if (c.fms.hasPlan()) { this.confirm = n === 1 ? 'ACT' : 'INV'; return; }
      await this.go(c, n === 2); return;
    }
    if (side === 'R' && n === 3) { c.show(new StubPage('STORED FPL PERF', () => this, 'RETURN')); return; }
    if (e) { c.msg(MSG.NO_INPUT); }
  }
}

export class PilotWptListPage implements Page {
  public readonly id = 'WPTLIST';
  private pg = 0;
  constructor(private readonly links: StoredLinks) { }
  private ids(c: Cdu): string[] { return c.fms.custom ? c.fms.custom.wpts().map(w => w.ident) : []; }
  public next(c: Cdu): void { if ((this.pg + 1) * 4 < this.ids(c).length) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public render(g: Grid, c: Cdu): void {
    const ids = this.ids(c), pages = Math.max(1, Math.ceil(ids.length / 4)); this.pg = Math.min(this.pg, pages - 1);
    g.title('PILOT WPT LIST', `${this.pg + 1}/${pages}`, 6);
    g.put(2, 2, 'SHOW WAYPOINT'); g.put(3, 1, '-----');
    const sl = listSlots(ids, this.pg);
    if (sl[0]) { g.put(4, 1, sl[0], { col: 'g' }); } if (sl[1]) { g.putR(4, sl[1], { col: 'g' }); }
    if (sl[2]) { g.put(6, 1, sl[2], { col: 'g' }); } if (sl[3]) { g.putR(6, sl[3], { col: 'g' }); }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const e = c.entry(), cu = c.fms.custom; if (!cu) { return; }
    if (n === 1 && side === 'L') { if (!e) { return; } if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; } c.consume(); c.show(new PilotWptPage(e, null, this.links)); return; }
    if (n === 2 || n === 3) {
      const sl = listSlots(this.ids(c), this.pg), id = sl[(n - 2) * 2 + (side === 'R' ? 1 : 0)];
      if (!id) { if (e) { c.msg(MSG.NO_INPUT); } return; }
      if (!e) { c.show(new PilotWptPage(id, null, this.links)); return; }
      if (e === 'DELETE') { cu.delWpt(id); c.consume(); return; }
    }
    if (e) { c.msg(MSG.NO_INPUT); }
  }
}

export class PilotWptPage implements Page {
  public readonly id = 'PILOTWPT';
  constructor(private readonly ident: string, private readonly back: Page | null, private readonly links: StoredLinks,
    private readonly done?: (w: { ident: string; lat: number; lon: number }) => void | Promise<void>) { }
  public render(g: Grid, c: Cdu): void {
    const w = c.fms.custom ? c.fms.custom.wpt(this.ident) : null;
    g.title('PILOT WAYPOINT', '1/1', 5);
    g.put(2, 2, 'WAYPOINT'); g.put(3, 1, this.ident, { big: true, col: 'g' });
    if (this.back) { prompt(g, 2, 'R', 'RETURN'); }
    if (!w) {
      g.put(4, 2, 'LAT LON'); g.put(5, 1, '---°--.-- ----°--.--');
      g.put(6, 2, 'P/B/D OR P/B/P/B'); g.put(7, 1, '-----');
    } else {
      g.put(5, 1, `${fmtLat(w.lat)} ${fmtLon(w.lon)}`, { big: true, col: 'g' });
      g.put(6, 16, 'MAG VAR');
      let mv = 0; try { mv = MagVar.get(w.lat, w.lon); } catch (e) { mv = 0; }
      g.putR(7, `${Math.abs(Math.round(mv))}°${mv >= 0 ? 'E' : 'W'}`, { big: true, col: 'g' }, 23);
      if (w.def) { g.put(7, 1, w.def, { big: true, col: 'g' }); }
    }
    prompt(g, 8, 'L', 'WPT LIST');
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const cu = c.fms.custom, e = c.entry(); if (!cu) { return; }
    if (n === 4 && side === 'L') { c.show(new PilotWptListPage(this.links)); return; }
    if (n === 1 && side === 'R' && this.back) {
      const w = cu.wpt(this.ident); c.show(this.back);
      if (w && this.done) { await this.done(w); }
      return;
    }
    if (!e) { return; }
    if (n === 2 && side === 'L') {
      const ll = parseLatLon(e); if (!ll) { c.msg(MSG.INVALID_ENTRY); return; }
      const m = cu.putWpt({ ident: this.ident, lat: ll.lat, lon: ll.lon, def: '' }); if (m) { c.msg(m); } else { c.consume(); } return;
    }
    if (n === 3 && side === 'L') {
      const mv = c.fms.host.magvar();
      const place = async (id: string): Promise<{ lat: number; lon: number } | null> => { const pw = cu.wpt(id); if (pw) { return pw; } const l = await c.fms.nav.search(id); return l[0] || null; };
      let m = /^([A-Z0-9]{1,5})\/(\d{1,3}(?:\.\d)?)(T?)\/(\d{1,4}(?:\.\d)?)$/.exec(e);
      if (m) {
        const p = await place(m[1]); if (!p) { c.msg(MSG.NOT_IN_DB); return; }
        const brg = +m[2] + (m[3] ? 0 : mv), d = +m[4]; if (+m[2] > 360 || d > 9999.9) { c.msg(MSG.INVALID_ENTRY); return; }
        const [lat, lon] = offsetLL(p.lat, p.lon, brg, d);
        const r = cu.putWpt({ ident: this.ident, lat, lon, def: `${m[1]}/${m[2]}${m[3]}/${(+m[4]).toFixed(1)}` }); if (r) { c.msg(r); } else { c.consume(); } return;
      }
      m = /^([A-Z0-9]{1,5})\/(\d{1,3}(?:\.\d)?)(T?)\/([A-Z0-9]{1,5})\/(\d{1,3}(?:\.\d)?)(T?)$/.exec(e);
      if (m) {
        const p1 = await place(m[1]), p2 = await place(m[4]); if (!p1 || !p2) { c.msg(MSG.NOT_IN_DB); return; }
        const a = new GeoCircle(new Float64Array(3), 0).setAsGreatCircle(p1, +m[2] + (m[3] ? 0 : mv));
        const b = new GeoCircle(new Float64Array(3), 0).setAsGreatCircle(p2, +m[5] + (m[6] ? 0 : mv));
        const out = [new GeoPoint(0, 0), new GeoPoint(0, 0)], k = a.intersectionGeoPoint(b, out);
        if (k < 1) { c.msg(MSG.INVALID_ENTRY); return; }
        const q = k === 1 || gcNm(p1.lat, p1.lon, out[0].lat, out[0].lon) < gcNm(p1.lat, p1.lon, out[1].lat, out[1].lon) ? out[0] : out[1];
        const r = cu.putWpt({ ident: this.ident, lat: q.lat, lon: q.lon, def: '' }); if (r) { c.msg(r); } else { c.consume(); } return;
      }
      c.msg(MSG.INVALID_ENTRY); return;
    }
    if (n === 1 && side === 'L' && e === 'DELETE') { cu.delWpt(this.ident); c.consume(); return; }
    c.msg(MSG.NO_INPUT);
  }
}
void L_ARROW;
