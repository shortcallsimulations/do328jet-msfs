// DO328JET FMS - RADIO TUNING 1/2, 2/2 and the NAV 1 / NAV 2 navaid pages (FMS build 3, 2026-10-09; FMZ-2000 POM 6-102..6-109, figs
// 6-137..6-143; spec_G RT-n, MI-4).  Page 1/2: ADF 1 / 2 (1L / 1R), COM 1 / 2 (2L / 2R), NAV 1 / 2 (3L / 3R: ident or frequency =
// remote tune, *DELETE* = autotune; mode letter A / V / R / M), 4L / 4R the NAV 1 / NAV 2 lists (six closest VHF navaids).  Page 2/2:
// XPDR 1 / XPDR 2 (both set the sim's transponder - it has one); the 328JET has no FMS-tuned HF (its own HF control unit).
// ADF / COM / XPDR lines show the tuned value for 5 s, then the previous one (SEL PRV FRQ option, RT-13).  v1.34: DE-SEL PRV FRQ (RADIO
// CONFIG 4R, POM 6-159): the value is blanked after 5 s and the line select key puts the last tuned value into the scratchpad.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { L_ARROW, R_ARROW, prompt } from './Common';
import { SimData, navLines, navLsk } from './Prog';

export interface RadioLinks { progress(): Page; tune(): Page }

export class RadioTuningPage implements Page {
  public readonly id = 'RADIO';
  constructor(private readonly sim: SimData, private readonly links: RadioLinks, private pg = 0) { }
  public next(): void { this.pg = (this.pg + 1) % 2; }
  public prev(): void { this.pg = (this.pg + 1) % 2; }
  private val(c: Cdu, k: string): string {
    const t = c.fms.tune, x = t ? t.last[k] : undefined; if (!x) { return ''; }
    const v = Date.now() - x.t < 5000 ? x.v : c.fms.setup.prvFrq === 'DESEL' ? 0 : x.prev; if (!v) { return ''; }
    return k === 'XPDR' ? String(v).padStart(4, '0') : k[0] === 'A' ? v.toFixed(1) : v.toFixed(2);
  }
  public render(g: Grid, c: Cdu): void {
    g.title('RADIO TUNING', `${this.pg + 1}/2`, 7);
    if (this.pg === 0) {
      g.put(2, 2, 'ADF 1'); g.put(2, 19, 'ADF 2'); g.put(4, 2, 'COM 1'); g.put(4, 19, 'COM 2'); g.put(6, 2, 'NAV 1'); g.put(6, 19, 'NAV 2');
      const side = (L: number, a: string, b: string): void => { const x = this.val(c, a), y = this.val(c, b); if (x) { g.put(L, 1, L_ARROW + x); } if (y) { g.putR(L, y + R_ARROW); } };
      side(3, 'ADF1', 'ADF2'); side(5, 'COM1', 'COM2');
      navLines(g, 7, c, this.sim);
      g.put(8, 1, '◀NAV 1<--SELECT-->NAV 2▶');
    } else {
      g.put(2, 2, 'XPDR 1'); g.put(2, 18, 'XPDR 2');
      const x = this.val(c, 'XPDR'); if (x) { g.put(3, 1, L_ARROW + x); g.putR(3, x + R_ARROW); }
    }
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    const e = c.entry(), t = c.fms.tune;
    if (this.pg === 0 && n === 4) { c.show(new NavListPage(side === 'L' ? 1 : 2, this, this.links)); return; }
    if (this.pg === 0 && n === 3) { return navLsk(c, side === 'L' ? 1 : 2); }
    const k = this.pg === 0 ? (n === 1 ? (side === 'L' ? 'ADF1' : 'ADF2') : n === 2 ? (side === 'L' ? 'COM1' : 'COM2') : '') : n === 1 ? 'XPDR' : '';
    if (!k || !t) { if (e) { c.msg('NO INPUT ALLOWED'); } return; }
    if (!e) {
      const x = t.last[k];
      if (c.fms.setup.prvFrq === 'DESEL') { if (x && x.v) { c.setSp(k === 'XPDR' ? String(x.v).padStart(4, '0') : k[0] === 'A' ? x.v.toFixed(1) : x.v.toFixed(2)); } return; }
      if (x && x.prev) { t.tuneOther(k as never, k === 'XPDR' ? String(x.prev).padStart(4, '0') : String(x.prev)); }
      return;
    }
    if (e === 'DELETE') { c.msg('INVALID DELETE'); return; }
    const m = t.tuneOther(k as never, e); if (m) { c.msg(m); } else { c.consume(); }
  }
}

export class NavListPage implements Page {
  public readonly id = 'NAVLIST';
  private list: { ident: string; mhz: number }[] | null = null;
  constructor(private readonly n: 1 | 2, private readonly back: Page, private readonly links: RadioLinks) { }
  public render(g: Grid, c: Cdu): void {
    g.title(`NAV ${this.n}`, '1/1', 9);
    if (!this.list && c.fms.tune) { this.list = c.fms.tune.closest6().map(v => ({ ident: v.ident, mhz: v.mhz })); }   // frozen while shown
    const l = this.list || [];
    for (let k = 0; k < 6; k++) {
      const v = l[k]; if (!v) { continue; }
      const L = 2 + (k % 3) * 2;
      if (k < 3) { g.put(L, 1, L_ARROW); g.put(L, 2, `${v.ident.padEnd(3)} ${v.mhz.toFixed(2)}`, { col: 'g' }); }
      else { g.putR(L, `${v.ident.padEnd(3)} ${v.mhz.toFixed(2)}` + R_ARROW, { col: 'g' }); }
    }
    prompt(g, 8, 'L', 'PROGRESS'); prompt(g, 8, 'R', 'TUNE');
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    if (n === 4) { c.show(side === 'L' ? this.links.progress() : (this.back.id === 'RADIO' ? this.back : this.links.tune())); return; }
    const k = (side === 'L' ? 0 : 3) + n - 1, v = (this.list || [])[k];
    if (!v || !c.fms.tune) { return; }
    return c.fms.tune.tuneNav(this.n, v.ident).then(m => { if (m) { c.msg(m); } else { c.show(this.back); } });
  }
}
