// DO328JET FMS - NAV IDENT (power-up page) and POSITION INIT (FMZ-2000 POM figs 4-6..4-8, 4-44/45, 6-182, 6-205..6-207; spec_A rules
// 46-50, spec_B rules 49-50).  Date / time follow the sim clock (GPS synchronised: pilot entry -> UNABLE MASTER TIME RQST).  The NDB
// cycle shown is the sim's AIRAC cycle when known (INFERRED: the msfs-sdk AiracUtils from the date); the second cycle is the next one.
// POSITION INIT: LAST POS, REF WPT (runway threshold of the activated departure runway, else the origin / nearest airport within 3 NM,
// else entry), GPS 1 POS; LOAD makes the FMS position valid (the sim's GPS position is used either way - the FMS has no drift model).
import { AiracUtils, Facility } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { fmtLat, fmtLon, isIdent, parseLatLon } from '../../core/Format';
import { gcNm } from '../../core/Fms';
import { prompt, resolveIdent } from './Common';

const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
export interface InitLinks { posInit(): Page; maintenance(): Page; posSensors(): Page; activeFpl(): Page }

export class NavIdentPage implements Page {
  public readonly id = 'IDENT';
  constructor(private readonly links: InitLinks, private readonly dateMs: () => number) { }
  public render(g: Grid, c: Cdu): void {
    g.title('NAV IDENT', '1/1', 9);
    const d = new Date(this.dateMs());
    g.put(2, 2, 'DATE'); g.put(2, 12, 'ACTIVE NDB');
    g.put(3, 1, `${String(d.getUTCDate()).padStart(2, '0')}${MON[d.getUTCMonth()]}${String(d.getUTCFullYear() % 100).padStart(2, '0')}`, { big: true });
    g.put(4, 2, 'UTC');
    g.put(5, 1, `${String(d.getUTCHours()).padStart(2, '0')}${String(d.getUTCMinutes()).padStart(2, '0')}`, { big: true }); g.put(5, 5, 'Z');
    try {
      const a = AiracUtils.getCurrentCycle(d), nx = AiracUtils.getOffsetCycle(a, 1);
      const f = (t: number): string => { const x = new Date(t); return `${String(x.getUTCDate()).padStart(2, '0')}${MON[x.getUTCMonth()]}`; };
      const yr = (t: number): string => String(new Date(t).getUTCFullYear() % 100).padStart(2, '0');
      g.put(3, 10, `${f(a.effectiveTimestamp)} ${f(a.expirationTimestamp - 86400000)}/${yr(a.expirationTimestamp)}`, { big: true, col: 'g' });
      g.put(5, 10, `${f(nx.effectiveTimestamp)} ${f(nx.expirationTimestamp - 86400000)}/${yr(nx.expirationTimestamp)}`, { big: true, col: 'a' });
    } catch (e) { g.put(3, 10, 'SIM NAV DATA', { big: true, col: 'g' }); }
    g.put(6, 3, 'SW'); g.put(6, 12, 'NDB MSFS');
    g.put(7, 2, 'NZ5.2', { big: true }); g.put(7, 12, 'WORLD', { big: true });
    prompt(g, 8, 'L', 'MAINTENANCE'); prompt(g, 8, 'R', 'POS INIT', 'w', !c.fms.posInit);
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const e = c.entry();
    if (n <= 2 && side === 'L' && e) { c.msg('UNABLE MASTER TIME RQST'); return; }
    if (n === 4) { c.show(side === 'L' ? this.links.maintenance() : this.links.posInit()); return; }
    if (e) { c.msg('NO INPUT ALLOWED'); }
  }
}

export class PosInitPage implements Page {
  public readonly id = 'POSINIT';
  private ref: Facility | { lat: number; lon: number; ident: string } | null = null;
  private loaded = '';
  constructor(private readonly links: InitLinks, private readonly last: () => { lat: number; lon: number } | null) { }
  private autoRef(c: Cdu): { lat: number; lon: number; ident: string } | null {
    const f = c.fms, p = f.host.pos();
    if (f.depRwy && f.origin) { return { lat: f.depRwy.latitude, lon: f.depRwy.longitude, ident: `${f.origin.icaoStruct.ident}.${f.depRwy.designation}` }; }
    if (f.origin && gcNm(p.lat, p.lon, f.origin.lat, f.origin.lon) < 3) { return { lat: f.origin.lat, lon: f.origin.lon, ident: f.origin.icaoStruct.ident }; }
    return null;
  }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, p = f.host.pos(), air = f.airborne() && f.posInit;
    g.title('POSITION INIT', '1/1', 6);
    const ll = (q: { lat: number; lon: number }): string => `${fmtLat(q.lat)} ${fmtLon(q.lon)}`;
    if (air) {
      g.put(2, 2, 'LAST POS'); prompt(g, 2, 'R', 'UPDATE');
      g.put(3, 1, ll(p), { big: true, col: 'g' });
    } else {
      const last = this.last() || p;
      g.put(2, 2, 'LAST POS'); if (this.loaded === 'LAST') { g.put(2, 16, '(LOADED)'); }
      g.put(3, 1, ll(last), { big: true, col: 'g' }); g.putR(3, 'LOAD▶', { big: true });
      const r = this.ref ? { lat: this.ref.lat, lon: this.ref.lon, ident: (this.ref as { ident?: string }).ident || (this.ref as Facility).icaoStruct.ident } : this.autoRef(c);
      if (r) {
        g.put(4, 1, `${r.ident} REF WPT`); if (this.loaded === 'REF') { g.put(4, 16, '(LOADED)'); }
        g.put(5, 1, ll(r), { big: true, col: 'g' }); g.putR(5, 'LOAD▶', { big: true });
      } else { g.put(4, 1, '----- REF WPT OR'); g.put(5, 1, '---°--.- ----°--.-'); }
      g.put(6, 2, 'GPS 1 POS'); if (this.loaded === 'GPS') { g.put(6, 16, '(LOADED)'); }
      g.put(7, 1, ll(p), { big: true, col: 'g' }); g.putR(7, 'LOAD▶', { big: true });
    }
    prompt(g, 8, 'L', 'POS SENSORS');
    if (f.posInit) { prompt(g, 8, 'R', 'FLT PLAN'); }
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const f = c.fms, e = c.entry();
    if (n === 4) { if (side === 'L') { c.show(this.links.posSensors()); } else if (f.posInit) { c.show(this.links.activeFpl()); } return; }
    if (side === 'R' && !(f.airborne() && f.posInit)) {
      const key = n === 1 ? 'LAST' : n === 2 ? 'REF' : 'GPS';
      if (n === 2 && !this.ref && !this.autoRef(c)) { return; }
      this.loaded = key; f.posInit = true;
      if (!f.origin) {                                                        // spec_A rule 50: an airport within 3 NM becomes ORIGIN
        const p = f.host.pos(); const cands = this.near ? await this.near(p.lat, p.lon) : null;
        if (cands) { await f.setOrigin(cands); }
      }
      return;
    }
    if (side === 'L' && n === 2 && e) {
      if (e === 'DELETE') { this.ref = null; c.consume(); return; }
      const ll = parseLatLon(e);
      if (ll) { this.ref = { lat: ll.lat, lon: ll.lon, ident: 'LL' }; c.consume(); return; }
      if (!isIdent(e)) { c.msg('INVALID ENTRY'); return; }
      await resolveIdent(c, e, (fac) => { this.ref = fac; c.consume(); });
      return;
    }
    if (e) { c.msg('NO INPUT ALLOWED'); }
  }
  /** set by the instrument: nearest airport ident within 3 NM (sim nearest search) */
  public near: ((lat: number, lon: number) => Promise<string | null>) | null = null;
}
