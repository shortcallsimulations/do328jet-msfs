// DO328JET FMS - DATALINK pages mapped to the SimBrief import (FMZ-2000 POM figs 6-76..6-85, 6-91/6-92; spec_B rules 32-43):
// NAV INDEX 2R DATALINK -> DATALINK INDEX -> FLT PLAN: SEND REQST (fetches the latest OFP) -> SENDING -> FLIGHT PLAN RECEIVED,
// FPL REVIEW -> DATALINK FPL REVIEW pages (descriptor + ident rows) -> ACTIVATE (confirm replacing an active plan) / REJECT.
// The SimBrief pilot ID or user name is entered on DATALINK INDEX 2/2 -> ADDRESS -> FLT PLAN ADDRESS (INFERRED mapping of the
// 'company address'); stored with the sim's DataStorage (GetStoredData / SetStoredData, /JS/dataStorage.js in Fms.html).
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { Uplink, fetchSimBrief, loadUplink, uplinkRows } from '../../core/SimBrief';
import { StubPage, prompt } from './Common';

declare function GetStoredData(k: string): string | null;
declare function SetStoredData(k: string, v: string): void;
const KEY = 'DO328_SIMBRIEF_ID';
export function simbriefId(): string { try { return typeof GetStoredData === 'function' ? (GetStoredData(KEY) || '') : ''; } catch (e) { return ''; } }
function setSimbriefId(v: string): void { try { if (typeof SetStoredData === 'function') { SetStoredData(KEY, v); } } catch (e) { /* no storage */ } }

export interface DlState { id: string; state: 'idle' | 'sending' | 'received' | 'failed'; up: Uplink | null; err: string; user: string }
export function dl(c: Cdu): DlState {
  let s = c.ext.dl as DlState | undefined;
  if (!s) { s = { id: '', state: 'idle', up: null, err: '', user: simbriefId() }; c.ext.dl = s; }
  // v0.65 (route test 2026-10-13: SimBrief ID typed on the iPad, the FMS still had none): the ID is shared with the EFB through the
  // data store - read it every time (was read once, when the DATALINK state was first made)
  s.user = simbriefId();
  return s;
}
export interface DlLinks { navIndex(): Page; activeFpl(): Page; /** v1.34 */ dlWinds?(): Page; textWx?(): Page }

export class DatalinkIndexPage implements Page {
  public readonly id = 'DLIDX';
  constructor(private readonly links: DlLinks, private pg = 0) { }
  public render(g: Grid): void {
    g.title('DATALINK INDEX', `${this.pg + 1}/2`, 6);
    if (this.pg === 0) {
      prompt(g, 2, 'L', 'FLT PLAN', 'g'); prompt(g, 2, 'R', 'WINDS', 'g'); prompt(g, 4, 'L', 'REPORTS', 'g'); prompt(g, 4, 'R', 'PREFLIGHT', 'g');
      prompt(g, 6, 'L', 'TEXT WX', 'g'); prompt(g, 6, 'R', 'INFLT COMM', 'g'); prompt(g, 8, 'L', 'WX MAPS', 'g'); prompt(g, 8, 'R', 'MESSAGES', 'g');
    } else { prompt(g, 2, 'L', 'CONFIG', 'g'); prompt(g, 2, 'R', 'ADDRESS', 'g'); }
  }
  public next(): void { this.pg = (this.pg + 1) % 2; }
  public prev(): void { this.pg = (this.pg + 1) % 2; }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (this.pg === 0 && side === 'L' && n === 1) { c.show(new DatalinkFplPage(this.links)); return; }
    if (this.pg === 1 && side === 'R' && n === 1) { c.show(new FplAddressPage(this)); return; }
    // v1.34: WINDS (POM 6-56..6-59) and TEXT WX (DlWx.ts)
    if (this.pg === 0 && side === 'R' && n === 1 && this.links.dlWinds) { c.show(this.links.dlWinds()); return; }
    if (this.pg === 0 && side === 'L' && n === 3 && this.links.textWx) { c.show(this.links.textWx()); return; }
    const t = this.pg === 0 ? ['FLT PLAN', 'WINDS', 'REPORTS', 'PREFLIGHT', 'TEXT WX', 'INFLT COMM', 'WX MAPS', 'MESSAGES'][(n - 1) * 2 + (side === 'R' ? 1 : 0)]
      : n === 1 && side === 'L' ? 'CONFIG' : '';
    if (t) { c.show(new StubPage(t, () => this, 'DATALINK')); }
  }
}
export class FplAddressPage implements Page {
  public readonly id = 'DLADDR';
  constructor(private readonly back: Page) { }
  public render(g: Grid, c: Cdu): void {
    const s = dl(c);
    g.title('FLT PLAN ADDRESS', '1/1', 5);
    g.put(2, 2, 'SIMBRIEF PILOT ID/USER');
    if (s.user) { g.put(3, 1, s.user.substring(0, 24), { big: true, col: 'g' }); } else { g.put(3, 1, '----------'); }
    g.put(5, 2, 'LATEST OFP OF THIS PILOT', { col: 'c' }); g.put(6, 2, 'IS UPLINKED ON REQUEST', { col: 'c' });
    prompt(g, 8, 'L', 'DATALINK');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = dl(c), e = c.entry();
    if (n === 4 && side === 'L') { c.show(this.back); return; }
    if (n === 1 && side === 'L') {
      if (!e) { if (s.user) { c.setSp(s.user); } return; }
      if (e === 'DELETE') { s.user = ''; setSimbriefId(''); c.consume(); return; }
      if (!/^[A-Z0-9._-]{1,24}$/.test(e)) { c.msg('INVALID ENTRY'); return; }
      s.user = e; setSimbriefId(e); c.consume(); return;
    }
    if (e) { c.msg('NO INPUT ALLOWED'); }
  }
}
export class DatalinkFplPage implements Page {
  public readonly id = 'DLFPL';
  constructor(private readonly links: DlLinks) { }
  public render(g: Grid, c: Cdu): void {
    const s = dl(c);
    g.title('DATALINK FLT PLAN', '1/1', 4);
    g.put(2, 2, 'FPL ID');
    const id = s.state === 'received' && s.up ? s.up.id : s.id;
    if (id) { g.put(3, 1, id, { big: true, col: 'o' }); } else { g.put(3, 1, '----------'); }
    if (!s.user) { g.put(5, 2, 'SET SIMBRIEF PILOT ID:', { col: 'c' }); g.put(6, 2, 'DATALINK 2/2 ADDRESS', { col: 'c' }); }
    if (s.state === 'received') { prompt(g, 6, 'R', 'FPL REVIEW'); }
    prompt(g, 8, 'L', 'DATALINK');
    if (s.state === 'sending') { g.put(8, 17, 'SENDING'); } else if (s.user) { prompt(g, 8, 'R', 'SEND REQST'); }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = dl(c), e = c.entry();
    if (n === 4 && side === 'L') { c.show(new DatalinkIndexPage(this.links)); return; }
    if (n === 1 && side === 'L') {
      if (!e) { return; }
      if (e === 'DELETE') { s.id = ''; c.consume(); return; }
      if (e.length > 10 || e[0] === '-') { c.msg('INVALID ENTRY'); return; }
      s.id = e; c.consume(); return;
    }
    if (n === 3 && side === 'R' && s.state === 'received' && s.up) { c.show(new DatalinkReviewPage(s.up, this, this.links)); return; }
    if (n === 4 && side === 'R' && s.user && s.state !== 'sending') {
      s.state = 'sending'; c.touch();
      fetchSimBrief(s.user).then(up => {
        s.up = up; s.state = 'received'; c.msg('FLIGHT PLAN RECEIVED');
        if (s.id && s.id.replace('-', '') !== up.id.replace('-', '')) { c.msg('FPL ID ' + up.id); }
      }, (err) => { s.state = 'failed'; s.err = String(err && err.message || err); c.msg('NO UPLINK FPL AVAIL'); console.warn('[DO328 FMS] SimBrief', err); })
        .then(() => c.touch());
      return;
    }
    if (e) { c.msg('NO INPUT ALLOWED'); }
  }
}
export class DatalinkReviewPage implements Page {
  public readonly id = 'DLREV';
  private pg = 0; private confirm = false;
  private readonly rows: { label: string; ident: string }[];
  constructor(private readonly up: Uplink, private readonly back: Page, private readonly links: DlLinks) { this.rows = uplinkRows(up); }
  public dsply(): boolean { return true; }
  private items(): ({ label: string; ident: string } | 'DEST')[] { return [...this.rows, 'DEST']; }
  private get pages(): number { return 1 + Math.ceil(Math.max(0, this.items().length - 2) / 3); }
  public render(g: Grid, c: Cdu): void {
    if (this.confirm) {
      g.title('DATALINK FPL REVIEW', '1/1', 1);
      g.put(5, 4, 'CONFIRM  REPLACING', { big: true }); g.put(6, 4, 'ACTIVE FLIGHT PLAN', { big: true });
      prompt(g, 8, 'L', 'NO'); prompt(g, 8, 'R', 'YES'); return;
    }
    g.title('DATALINK FPL REVIEW', `${this.pg + 1}/${this.pages}`, 1);
    let list: ({ label: string; ident: string } | 'DEST')[], slot0 = 0;
    if (this.pg === 0) {
      g.put(2, 3, 'ORIGIN'); g.put(2, 16, 'FPL ID');
      g.put(3, 2, `${this.up.depRwy ? 'RW' + this.up.depRwy + ' ' : ''}${this.up.origin}`, { big: true, col: 'g' }); g.putR(3, this.up.id, { big: true, col: 'o' }, 23);
      list = this.items().slice(0, 2); slot0 = 1;
    } else { list = this.items().slice(2 + (this.pg - 1) * 3, 2 + this.pg * 3); }
    list.forEach((r, k) => {
      const L = 2 + (slot0 + k) * 2;
      if (r === 'DEST') { g.put(L, 19, 'DEST'); g.putR(L + 1, this.up.dest, { big: true, col: 'g' }, 23); return; }
      if (r.label) { g.put(L, 3, r.label.substring(0, 22)); }
      g.put(L + 1, 2, r.ident, { big: true, col: 'g' });
    });
    prompt(g, 8, 'L', 'REJECT'); prompt(g, 8, 'R', 'ACTIVATE');
    void c;
  }
  public next(): void { if (this.pg < this.pages - 1) { this.pg++; } }
  public prev(): void { if (this.pg > 0) { this.pg--; } }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    if (n !== 4) { return; }
    const s = dl(c);
    if (this.confirm) {
      if (side === 'L') { this.confirm = false; return; }
      return this.load(c);
    }
    if (side === 'L') { s.state = 'idle'; s.up = null; c.show(this.back); return; }
    if (c.fms.hasPlan()) { this.confirm = true; return; }
    return this.load(c);
  }
  private async load(c: Cdu): Promise<void> {
    const warn = await loadUplink(c.fms, this.up);
    dl(c).state = 'idle';
    c.show(this.links.activeFpl());
    for (const w of warn.slice(0, 3)) { c.msg(`${w} NOT IN DATA BASE`.substring(0, 24)); }
  }
}
