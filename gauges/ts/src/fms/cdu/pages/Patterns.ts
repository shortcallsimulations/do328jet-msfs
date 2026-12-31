// DO328JET FMS - PATTERNS, HOLDING PATTERN, PROCEDURE TURN and INTERCEPT pages (FMS build 3, 2026-10-09; FMZ-2000 POM 6-121..6-144,
// 9-3..9-13; spec_F 11, spec_D figs 9-3..9-12).
//   PATTERNS: HOLD and FLYOVER put *HOLD* / *FLYOVER* in the scratchpad (then the LSK of the fix on the flight plan), PCDR TURN shows
//   the procedure turn of the plan, REVIEW the patterns in the plan (NEXT / PREV).  ORBIT and RADIAL need FLIGHT CONFIG SPECIAL
//   MISSION, OFF by default (PT-2) - their prompts stay blank.
//   HOLDING PATTERN (figs 6-165..6-170): defaults inbound = the plan course into the fix, right turns, 1.0 min below 14 000 ft / 1.5
//   min above, distance at 250 / 350 kt, speed 200 kt or the speed at the fix; QUAD sets the inbound course (table, PT-16); ENTRY
//   (DIRECT / TEARDROP / PARALLEL, Fig 6-161); the value the pilot entered is large.  ACTIVATE / CLEAR / DELETE.  The 1R label: the
//   figure shows MAX END SPD (FULL PERF); with the basic methods 'HOLD SPD' (INFERRED, OQ-F4).
//   PROCEDURE TURN (fig 6-177): PT FIX, BOUNDARY DIST, INBD CRS display only; PT ANG L / R 20-90 deg changes the turn-out course;
//   OUTBD TIME / DIST show the computed outbound leg (the msfs-sdk builds the turn - not adjustable here).
//   INTERCEPT (figs 9-4..9-11): FROM radial / course out (1L) or HDG SEL (1R), TO radial (3L) or inbound course (3R), ACTIVATE.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { Fms, HoldDef } from '../../core/Fms';
import { MSG } from '../../core/Format';
import { prompt, R_ARROW } from './Common';

export interface PatLinks { activeFpl(page?: number): Page }
const QUAD: Record<string, number> = { N: 180, NE: 225, E: 270, SE: 315, S: 0, SW: 45, W: 90, NW: 135 };
const QN = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
const d3 = (v: number): string => String(Math.round(((v % 360) + 360) % 360) || 360).padStart(3, '0') + '°';
export function quadOf(inbound: number): string { const q = ((inbound + 180) % 360 + 360) % 360; return QN[Math.round(q / 45) % 8]; }

/** the patterns of the active plan for REVIEW: holds (fix index) and procedure turns */
function patternList(f: Fms): { kind: 'H' | 'P'; i: number }[] {
  const out: { kind: 'H' | 'P'; i: number }[] = [], p = f.plan;
  for (let i = Math.max(1, p.activeLateralLeg - 1); i < p.length; i++) {
    const l = p.getLeg(i);
    if (Fms.isHoldLeg(l)) { out.push({ kind: 'H', i: i - 1 }); }
    if (l.leg.type === 16 /* LegType.PI */) { out.push({ kind: 'P', i }); }
  }
  return out;
}

export class PatternsPage implements Page {
  public readonly id = 'PATTERNS';
  constructor(private readonly links: PatLinks, private readonly back: Page | null) { }
  public render(g: Grid): void {
    g.title('PATTERNS', '1/1', 9);
    prompt(g, 2, 'L', 'HOLD'); prompt(g, 2, 'R', 'PCDR TURN');
    prompt(g, 4, 'L', 'FLYOVER');
    prompt(g, 8, 'L', 'REVIEW');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const ret = (): Page => this.back && this.back.id === 'FPL' ? this.back : this.links.activeFpl(1);
    if (side === 'L' && n === 1) { c.setSp('*HOLD*'); c.show(ret()); return; }
    if (side === 'L' && n === 2) { c.setSp('*FLYOVER*'); c.show(ret()); return; }
    if (side === 'R' && n === 1) { c.show(new ProcTurnPage(this.links, c.fms.ptIndex(), this)); return; }
    if (side === 'L' && n === 4) {
      const l = patternList(c.fms); if (!l.length) { return; }
      c.show(reviewPage(this.links, l, 0, this)); return;
    }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}
function reviewPage(links: PatLinks, list: { kind: 'H' | 'P'; i: number }[], k: number, back: Page): Page {
  const it = list[k];
  return it.kind === 'H' ? new HoldPage(links, it.i, false, back, { list, k }) : new ProcTurnPage(links, it.i, back, { list, k });
}

export class HoldPage implements Page {
  public readonly id = 'HOLD';
  private def: HoldDef | null = null;
  private existing = false;
  private modified = false;
  private undef = false;
  constructor(private readonly links: PatLinks, private fixIdx: number, private readonly ppos: boolean, private readonly back: Page | null,
    private readonly review?: { list: { kind: 'H' | 'P'; i: number }[]; k: number }) { }
  private load(c: Cdu): void {
    if (this.def || this.undef) { return; }
    const f = c.fms, h = this.ppos ? -1 : f.holdAfter(this.fixIdx);
    if (h >= 0) { this.def = f.holdDef(h); this.existing = true; }
    else { this.def = f.holdDefault(this.fixIdx, this.ppos); }
  }
  private ident(c: Cdu): string { if (this.ppos) { return '*PPOS'; } const l = c.fms.plan.tryGetLeg(this.fixIdx); return l ? l.name || '' : ''; }
  public next(c: Cdu): void { const r = this.review; if (r && r.k < r.list.length - 1) { c.show(reviewPage(this.links, r.list, r.k + 1, this.back || this)); } }
  public prev(c: Cdu): void { const r = this.review; if (r && r.k > 0) { c.show(reviewPage(this.links, r.list, r.k - 1, this.back || this)); } }
  public render(g: Grid, c: Cdu): void {
    this.load(c);
    const pg = this.review ? `${this.review.k + 1}/${this.review.list.length}` : '1/1';
    g.title('HOLDING PATTERN', pg, 5);
    g.put(2, 3, 'HOLD FIX');
    if (this.undef || !this.def) { g.put(3, 2, 'UNDEFINED', { big: true }); return; }
    const d = this.def, E = (k: string): boolean => !!d.entered[k], f = c.fms;
    g.put(3, 2, this.ident(c), { big: true, col: 'g' });
    g.putR(2, f.perf.mode === 'GSFF' || f.perf.mode === 'SPDFF' ? 'HOLD SPD ' : 'MAX END SPD ');
    g.putR(3, String(Math.round(d.spd)), { big: E('spd'), col: 'c' });
    g.put(4, 2, 'QUAD'); g.put(4, 8, 'ENTRY'); g.put(4, 16, 'LEG TIME');
    g.put(5, 1, quadOf(d.inbound), { big: E('quad'), col: 'g' });
    const ent = f.entryFor(d, this.fixIdx); g.put(5, ent === 'DIRECT' ? 8 : 7, ent, { col: 'g' });
    g.putR(5, d.time.toFixed(1) + 'MIN', { big: d.mode === 'TIME', col: 'g' });
    g.put(6, 2, 'INBD CRS/DIR'); g.put(6, 16, 'LEG DIST');
    g.put(7, 1, d3(d.inbound) + '/', { big: E('crs'), col: 'g' }); g.put(7, 6, d.turn, { big: E('turn'), col: 'g' }); g.put(7, 8, 'TURN', { col: 'g' });
    g.putR(7, d.dist.toFixed(1) + 'NM', { big: d.mode === 'DIST', col: 'g' });
    if (!this.existing || this.modified) { prompt(g, 8, 'L', 'CLEAR'); prompt(g, 8, 'R', 'ACTIVATE'); } else { prompt(g, 8, 'R', 'DELETE'); }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    this.load(c);
    const f = c.fms, e = c.entry(), d = this.def;
    if (n === 4) {
      if (!d || this.undef) { return; }
      if (side === 'L' && (!this.existing || this.modified)) {
        if (this.existing) { this.def = null; this.modified = false; this.load(c); } else { this.undef = true; this.def = null; }
        return;
      }
      if (side === 'R') {
        if (this.existing && !this.modified) {
          const m = f.deleteHold(f.holdAfter(this.fixIdx)); if (m) { c.msg(m); return; }
          this.undef = true; this.def = null; return;
        }
        if (f.inHold() && f.holdAfter(this.fixIdx) === f.plan.activeLateralLeg) { c.msg('UNABLE HOLD CHANGE'); return; }
        const m = f.setHold(this.fixIdx, d, this.ppos); if (m) { c.msg(m); return; }
        c.show(this.back && this.back.id === 'FPL' ? this.back : this.links.activeFpl(1)); return;
      }
      return;
    }
    if (!d || this.undef || !e) { return; }
    const kt = f.holdKt(0);
    const ok = (k: string): void => { if (k) { d.entered[k] = true; } this.modified = true; c.consume(); };
    if (side === 'R' && n === 1) {
      if (e === 'DELETE') { d.spd = f.holdDefault(this.fixIdx, this.ppos).spd; delete d.entered.spd; this.modified = true; c.consume(); return; }
      if (!/^\d{2,3}$/.test(e) || +e < 75 || +e > 450) { c.msg(MSG.INVALID_ENTRY); return; }
      d.spd = +e; ok('spd'); return;
    }
    if (side === 'L' && n === 2) {
      if (QUAD[e] === undefined) { c.msg(MSG.INVALID_ENTRY); return; }
      d.inbound = QUAD[e]; ok('quad'); return;
    }
    if (side === 'R' && n === 2) {
      const v = parseFloat(e); if (!/^\d(\.\d)?$/.test(e) || v < 0.5 || v > 3) { c.msg(MSG.INVALID_ENTRY); return; }
      d.time = v; d.dist = Math.round(v * kt / 6) / 10; d.mode = 'TIME'; ok(''); return;
    }
    if (side === 'R' && n === 3) {
      const v = parseFloat(e); if (!/^\d{1,2}(\.\d)?$/.test(e) || v < 1 || v > 20) { c.msg(MSG.INVALID_ENTRY); return; }
      d.dist = v; d.time = Math.round(v / kt * 600) / 10; d.mode = 'DIST'; ok(''); return;
    }
    if (side === 'L' && n === 3) {
      const m = /^(\d{1,3})?(?:\/([LR]))?$/.exec(e);
      if (!m || (!m[1] && !m[2]) || (m[1] && +m[1] > 360) || (!m[1] && !e.startsWith('/'))) { c.msg(MSG.INVALID_ENTRY); return; }
      if (m[1]) { d.inbound = +m[1] % 360; d.entered.crs = true; delete d.entered.quad; }
      if (m[2]) { d.turn = m[2] as 'L' | 'R'; d.entered.turn = true; }
      ok(''); return;
    }
    c.msg(MSG.NO_INPUT);
  }
}

export class ProcTurnPage implements Page {
  public readonly id = 'PCDRTURN';
  private ang: { side: 'L' | 'R'; ang: number } | null = null;
  constructor(private readonly links: PatLinks, private idx: number, private readonly back: Page | null,
    private readonly review?: { list: { kind: 'H' | 'P'; i: number }[]; k: number }) { }
  public next(c: Cdu): void { const r = this.review; if (r && r.k < r.list.length - 1) { c.show(reviewPage(this.links, r.list, r.k + 1, this.back || this)); } }
  public prev(c: Cdu): void { const r = this.review; if (r && r.k > 0) { c.show(reviewPage(this.links, r.list, r.k - 1, this.back || this)); } }
  public render(g: Grid, c: Cdu): void {
    const pg = this.review ? `${this.review.k + 1}/${this.review.list.length}` : '1/1';
    g.title('PROCEDURE TURN', pg, 6);
    g.put(2, 3, 'PT FIX');
    const t = c.fms.ptInfo(this.idx);
    if (!t) { g.put(3, 2, 'UNDEFINED', { big: true }); return; }
    g.put(2, 10, 'BOUNDARY DIST');
    g.put(3, 2, t.ident, { big: true, col: 'g' }); g.putR(3, t.boundary.toFixed(1) + 'NM', { col: 'g' }, 23);
    g.put(4, 2, 'PT ANG(CRS)'); g.put(4, 14, 'OUTBD TIME');
    const side = this.ang ? this.ang.side : t.side, a = this.ang ? this.ang.ang : t.ang;
    const out = (t.inbound + 180) % 360, crs = (out + (side === 'L' ? -a : a) + 360) % 360;
    g.put(5, 1, `${side}${a}°(${d3(crs)})`, { big: !!this.ang, col: 'g' });
    const gs = Math.max(c.fms.host.gs(), 60), kt = 210;
    void gs;
    g.putR(5, (t.outNm / kt * 60).toFixed(1) + 'MIN', { col: 'g' });
    g.put(6, 3, 'INBD CRS'); g.put(6, 14, 'OUTBD DIST');
    g.put(7, 2, d3(t.inbound), { col: 'g' }); g.putR(7, t.outNm.toFixed(1) + 'NM', { col: 'g' }, 23);
    if (this.ang) { prompt(g, 8, 'L', 'CLEAR'); prompt(g, 8, 'R', 'ACTIVATE'); } else { prompt(g, 8, 'R', 'DELETE'); }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const f = c.fms, e = c.entry(), t = f.ptInfo(this.idx);
    if (!t) { return; }
    if (n === 4) {
      if (side === 'L' && this.ang) { this.ang = null; return; }
      if (side === 'R') {
        if (this.ang) { const m = f.setPtAngle(this.idx, this.ang.side, this.ang.ang); if (m) { c.msg(m); return; } this.ang = null; c.show(this.links.activeFpl(1)); return; }
        const m = f.deletePt(this.idx); if (m) { c.msg(m); return; } c.show(this.links.activeFpl(1)); return;
      }
      return;
    }
    if (!e) { return; }
    if (side === 'L' && n === 2) {
      const m = /^([LR])(\d{2})$/.exec(e); if (!m || +m[2] < 20 || +m[2] > 90) { c.msg(MSG.INVALID_ENTRY); return; }
      if (t.done) { c.msg('UNABLE PCDR TURN CHANGE'); return; }
      this.ang = { side: m[1] as 'L' | 'R', ang: +m[2] }; c.consume(); return;
    }
    c.msg(MSG.INVALID_ENTRY);
  }
}

export class InterceptPage implements Page {
  public readonly id = 'INTERCEPT';
  private radOut: number | null = null;
  private hdgSel = false;
  private inbound: number | null = null;
  private inEntered: 'RAD' | 'CRS' | '' = '';
  constructor(private readonly links: PatLinks, private readonly toIdx: number) { }
  public dsply(): boolean { return true; }
  public render(g: Grid, c: Cdu): void {
    const p = c.fms.plan, from = p.tryGetLeg(this.toIdx - 1), to = p.tryGetLeg(this.toIdx);
    g.title('INTERCEPT', '1/1', 8);
    g.put(2, 2, 'FROM'); g.put(2, 7, from ? from.name || '' : '', { col: 'g' });
    if (this.hdgSel) { g.put(3, 1, 'FLY HDG SEL', { big: true }); }
    else if (this.radOut !== null) { g.put(3, 1, d3(this.radOut).replace('°', ''), { big: true, col: 'g' }); g.put(3, 4, '°'); g.put(3, 6, 'RAD/CRS', { big: true }); }
    else { g.put(3, 1, '---'); g.put(3, 4, '°'); g.put(3, 6, 'RAD/CRS OR', { big: true }); g.putR(3, 'HDG SEL' + R_ARROW, { big: true }); }
    g.put(6, 2, 'TO'); g.put(6, 5, to ? to.name || '' : '', { col: 'g' });
    if (this.inbound !== null) {
      const rad = (this.inbound + 180) % 360;
      g.put(7, 1, d3(rad), { big: this.inEntered === 'RAD', col: 'g' }); g.putR(7, d3(this.inbound), { big: this.inEntered === 'CRS', col: 'g' });
    } else { g.put(7, 1, '---°'); g.putR(7, '---°'); }
    g.put(7, 6, 'RAD', { big: true }); g.put(7, 12, 'OR', { big: true }); g.put(7, 17, 'CRS', { big: true });
    prompt(g, 8, 'L', 'CLEAR');
    if ((this.radOut !== null || this.hdgSel) && this.inbound !== null) { prompt(g, 8, 'R', 'ACTIVATE'); }
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const f = c.fms, e = c.entry();
    if (n === 4) {
      if (side === 'L') { c.show(this.links.activeFpl(1)); return; }
      if ((this.radOut === null && !this.hdgSel) || this.inbound === null) { return; }
      const m = this.hdgSel ? await f.interceptHdg(this.toIdx, this.inbound) : await f.interceptRadial(this.toIdx, this.radOut!, this.inbound);
      if (m) { c.msg(m); return; }
      c.show(this.links.activeFpl(1)); return;
    }
    if (side === 'R' && n === 1 && !e) { if (this.radOut === null) { this.hdgSel = true; } return; }
    if (!e) { return; }
    const v = /^\d{1,3}$/.test(e) ? +e : NaN;
    if (isNaN(v) || v > 360) { c.msg(MSG.INVALID_ENTRY); return; }
    if (side === 'L' && n === 1) { this.radOut = v % 360; this.hdgSel = false; c.consume(); return; }
    if (side === 'L' && n === 3) { this.inbound = (v + 180) % 360; this.inEntered = 'RAD'; c.consume(); return; }
    if (side === 'R' && n === 3) { this.inbound = v % 360; this.inEntered = 'CRS'; c.consume(); return; }
    c.msg(MSG.NO_INPUT);
  }
}
