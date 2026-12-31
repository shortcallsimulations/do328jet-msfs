// DO328JET FMS - CD-810 CDU controller (FMZ-2000 POM sec. 3; spec_A 1.1-1.9, spec_E 2.1): scratchpad (keyboard entries only go
// here, kept across page changes), CLR (one message per press; whole entry when it starts with * or #; else one character), DEL
// (*DELETE*, inhibited while a message shows), line select (empty scratchpad copies the line, an entry is moved to the line), the
// seven function keys, message stack (alerting > advisory > *DELETE* > entry), annunciators (DSPLY MSG APRCH DGRAD DR OFFSET).
// INFERRED: typing clears advisory messages; paging stops at the first / last page; DIR mode ends on any other function key or DIR again.
// v1.34: FUNCTION KEY PAGING (FLIGHT CONFIG 3/3, POM 6-165): ON - PERF / NAV / FPL / PROG pressed while that function's page is shown
// gives its next page (as NEXT); DIR keeps its DIR-mode toggle (INFERRED).
import { Grid } from './Grid';
import type { Fms } from '../core/Fms';

export type Side = 'L' | 'R';
export interface Page {
  readonly id: string;
  render(g: Grid, c: Cdu): void;
  lsk?(c: Cdu, side: Side, n: number): void | Promise<void>;
  next?(c: Cdu): void;
  prev?(c: Cdu): void;
  /** DSPLY annunciator condition for this page (airborne) */
  dsply?(c: Cdu): boolean;
}
export interface Msg { text: string; alert: boolean }
export interface PageFactory {
  navIndex(): Page; perfIndex(): Page; activeFpl(page?: number): Page; progress(): Page; navIdent(): Page;
}

export class Cdu {
  public sp = '';
  public del = false;
  public readonly msgs: Msg[] = [];
  public page: Page;
  public dir = false;
  public busy = false;
  private readonly grid = new Grid();
  private dirty = true;
  /** optional extra state the guidance / instrument shares with the pages */
  public ext: Record<string, unknown> = {};

  constructor(public readonly fms: Fms, public readonly pages: PageFactory) {
    this.page = pages.navIdent();
    fms.onMessage = (m) => this.msg(m);
  }
  public show(p: Page): void { this.page = p; this.dirty = true; }
  public touch(): void { this.dirty = true; }
  public isDirty(): boolean { return this.dirty; }
  /** the scratchpad as the pages see it: 'DELETE' for *DELETE*, else the pilot entry ('' = empty) */
  public entry(): string { return this.del ? 'DELETE' : this.sp; }
  public consume(): void { if (this.del) { this.del = false; } else { this.sp = ''; } this.dirty = true; }
  public setSp(t: string): void { this.sp = t.substring(0, 24); this.del = false; this.dirty = true; }
  public msg(text: string, alert = false): void {
    if (this.msgs.length && this.msgs[this.msgs.length - 1].text === text) { return; }
    this.msgs.push({ text, alert }); this.msgs.sort((a, b) => Number(a.alert) - Number(b.alert)); this.dirty = true;
  }
  public clearMsg(text: string): void { const i = this.msgs.findIndex(m => m.text === text); if (i >= 0) { this.msgs.splice(i, 1); this.dirty = true; } }

  public key(k: string): void {
    this.dirty = true;
    if (this.busy) { return; }
    if (/^[A-Z0-9./-]$/.test(k)) {
      for (let i = this.msgs.length - 1; i >= 0; i--) { if (!this.msgs[i].alert) { this.msgs.splice(i, 1); } }
      if (this.msgs.length) { return; }
      if (this.del) { this.del = false; }
      if (this.sp.length < 24) { this.sp += k; }
      return;
    }
    switch (k) {
      case 'CLR':
        if (this.msgs.length) { this.msgs.pop(); return; }
        if (this.del) { this.del = false; return; }
        if (this.sp[0] === '*' || this.sp[0] === '#') { this.sp = ''; return; }
        this.sp = this.sp.substring(0, Math.max(0, this.sp.length - 1)); return;
      case 'CLRALL': this.sp = ''; this.del = false; return;
      case 'DEL':
        if (this.msgs.length) { return; }
        this.del = true; return;
      case 'PERF': this.dir = false; if (this.fnPage('PERFIDX')) { return; } this.show(this.pages.perfIndex()); return;
      case 'NAV': this.dir = false; if (this.fnPage('NAVIDX')) { return; } this.show(this.pages.navIndex()); return;
      case 'FPL': this.dir = false; if (this.fnPage('FPL')) { return; } this.show(this.pages.activeFpl(1)); return;
      case 'PROG': this.dir = false; if (this.fnPage('PROG')) { return; } this.show(this.pages.progress()); return;
      case 'DIR':
        if (this.dir && this.page.id === 'FPL') { this.dir = false; return; }
        this.dir = true; if (this.page.id !== 'FPL') { this.show(this.pages.activeFpl(1)); } return;
      case 'NEXT': if (this.page.next) { this.page.next(this); } return;
      case 'PREV': if (this.page.prev) { this.page.prev(this); } return;
    }
    const m = /^([LR])([1-4])$/.exec(k);
    if (m && this.page.lsk) {
      const r = this.page.lsk(this, m[1] as Side, +m[2]);
      if (r && typeof (r as Promise<void>).then === 'function') {
        this.busy = true;
        (r as Promise<void>).then(() => { this.busy = false; this.dirty = true; }, (e) => { this.busy = false; this.dirty = true; console.error('[DO328 FMS] lsk', e); this.msg('INVALID ENTRY'); });
      }
    }
  }

  /** FUNCTION KEY PAGING: the function's own page shown -> its next page */
  private fnPage(id: string): boolean {
    if (!this.fms.setup.fnPaging || this.page.id !== id || !this.page.next) { return false; }
    this.page.next(this); return true;
  }

  public render(): Grid {
    const g = this.grid; g.clear();
    try { this.page.render(g, this); } catch (e) { console.error('[DO328 FMS] render', e); }
    g.clear(9, 9);
    const top = this.msgs[this.msgs.length - 1];
    if (top) { g.put(9, 1, top.text.substring(0, 24), { big: true, col: top.alert ? 'a' : 'w' }); }
    else if (this.del) { g.put(9, 1, '*DELETE*', { big: true }); }
    else if (this.sp) { g.put(9, 1, this.sp, { big: true }); }
    this.dirty = false;
    return g;
  }
}
