// DO328JET FMS - ACTIVE FLT PLAN pages (FMZ-2000 POM sec. 4 / 7 / 9; spec_A 2.0 + figs 4-9..4-21, 4-39, 4-43, spec_D FP-10..FP-30,
// DIR mode fig 9-1), the MISSED APPROACH pages (fig 4-62) and the ALTERNATE FPL pages (figs 4-22..4-24, 4-63).  Page 1: FROM slot
// (ORIGIN/ETD on the ground) + 2 waypoints; later pages 3 waypoints; after the route the VIA.TO / DEST slot (open plan) or the DEST
// slot (closed); on the ground SAVE ACTIVE FLT PLAN TO (fig 7-8).  Line 8: prompts.
// Build 3 (2026-10-09): SPD CMD at 1R of page 1 (SPD CMD / SPD INTV / LATCHED, speed intervention entry, spec_H SPD-2/3/19); VNAV
// predictions (altitude / speed / VS small, constraints large, path angles 'd.d°'), CLB / DES types, angle and C / D entries at the
// RSKs, vertical DIRECT-TO (DIR + RSK, VN-30); patterns (*HOLD* / *FLYOVER* tokens from PATTERNS, INV H / F / P, HOLDING / EXITING
// HOLD / PROCEDURE TURN on the FROM line, EXIT / RESUME HOLD at 4L, delete order FLYOVER, HOLD - spec_F); *INTERCEPT* (INTERCEPT page,
// FLY HDG SEL / TO INTERCEPT legs); ALTERNATE prompt / pages / direct-to into the alternate (spec_F AL-n); SAVE (stored plans).
import { AltitudeRestrictionType, LegType } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { Row, gcNm, Fms, offsetLL } from '../../core/Fms';
import { MSG, isIdent, parseAirway, parseConstraint, parseLatLon, parsePBD, parsePD } from '../../core/Format';
import { PLAN_KT, isWindow, legData, legLabel, legTime, prompt, resolveIdent, resolvePoint } from './Common';
import { isAirport } from '../../core/NavData';
import { isPlanName } from '../../core/Custom';
import type { WptPred } from '../../core/Vnav';
import { CEILING } from '../../core/Perf';

type Slot = { t: 'from'; r: Row | null } | { t: 'wpt'; r: Row } | { t: 'via' } | { t: 'dest' } | { t: 'save' } | { t: 'none' };
type ASlot = { t: 'aorig'; r: Row | null } | { t: 'awpt'; r: Row; k: number } | { t: 'avia' } | { t: 'aentry' };
export interface FplLinks {
  departure(): Page; arrival(): Page; perfIndex(): Page; progress(): Page; navIndex(): Page; perfInit(): Page; perfPlan(pg?: number): Page;
  patterns(back: Page | null): Page; intercept(toIdx: number): Page; hold(fixIdx: number, ppos: boolean): Page; storedPlan(name: string): Page;
}

export class ActiveFplPage implements Page {
  public readonly id = 'FPL';
  constructor(private pg: number, private readonly links: FplLinks) { }
  private slots(c: Cdu): Slot[] {
    const f = c.fms, rows = f.rows();
    const out: Slot[] = [{ t: 'from', r: rows[0] || null }];
    for (let i = 1; i < rows.length; i++) { out.push({ t: 'wpt', r: rows[i] }); }
    if (f.origin || f.dest) { out.push(f.closed ? { t: 'dest' } : { t: 'via' }); }
    if (f.origin && !f.airborne() && f.custom) { out.push({ t: 'save' }); }
    return out;
  }
  private missed(f: Fms): Row[] { return f.arr && f.arr.appr >= 0 && !f.missedActive ? f.missedRows() : []; }
  private aslots(f: Fms): ASlot[] {
    if (!f.dest) { return []; }
    const a = f.altn; if (!a.dest) { return [{ t: 'aentry' }]; }
    const rows = f.altRowsCache, out: ASlot[] = [{ t: 'aorig', r: rows[0] || null }];
    for (let k = 1; k < rows.length; k++) { out.push({ t: 'awpt', r: rows[k], k: k - 1 }); }
    if (!a.closed) { out.push({ t: 'avia' }); }
    return out;
  }
  private fplPages(c: Cdu): number { return Math.max(1, Math.ceil(this.slots(c).length / 3)); }
  private missedPages(c: Cdu): number { const m = this.missed(c.fms).length; return m ? Math.ceil(m / 3) : 0; }
  private altPages(c: Cdu): number { const a = this.aslots(c.fms).length; return a ? Math.ceil(a / 3) : 0; }
  public pageCount(c: Cdu): number { return this.fplPages(c) + this.missedPages(c) + this.altPages(c); }
  public dsply(c: Cdu): boolean { void c; return this.pg !== 1; }
  public next(c: Cdu): void { if (this.pg < this.pageCount(c)) { this.pg++; } }
  public prev(c: Cdu): void { if (this.pg > 1) { this.pg--; } else { c.msg(MSG.PREV_NA); } }
  private pred(c: Cdu, r: Row): WptPred | undefined { const v = c.fms.vnav; return v && c.fms.perf.ok() ? v.pred.get(r.index) : undefined; }

  public render(g: Grid, c: Cdu): void {
    const f = c.fms, n = this.pageCount(c);
    this.pg = Math.min(this.pg, n);
    const fp = this.fplPages(c), mp = this.missedPages(c);
    if (this.pg > fp + mp) { this.renderAlt(g, c, this.pg - fp - mp - 1, n); return; }
    if (this.pg > fp) { this.renderMissed(g, c, this.pg - fp - 1, n); return; }
    g.title('ACTIVE FLT PLAN', `${this.pg}/${n}`, 4);
    const sl = this.slots(c).slice((this.pg - 1) * 3, this.pg * 3);
    const trans = f.perf.transAlt;
    for (let k = 0; k < 3; k++) {
      const s = sl[k], L = 2 + k * 2; if (!s) { continue; }
      if (s.t === 'from') { this.renderFrom(g, c, s.r, L); }
      else if (s.t === 'wpt') {
        const pr = this.pred(c, s.r);
        if (c.dir && k === 0 && this.pg > 1) { g.put(L, 1, '-----'); g.put(L, 7, 'DIRECT', { inv: true }); } else { legLabel(g, L, s.r, 0, pr, trans); }
        if (!pr && s.r.altDesc && s.r.kind === 'wpt' && !isWindow(s.r)) { g.putR(L, this.consType(c, s.r), { col: 'c' }); }
        const ete = s.r.dist !== null ? s.r.dist / PLAN_KT * 60 : null;
        const elev = s.r.isDest && f.dest && isAirport(f.dest) ? f.dest.altitude / 0.3048 : undefined;
        legData(g, L + 1, s.r, s.r.kind === 'wpt' ? legTime(c, s.r, ete) : '', trans, elev, pr);
      } else if (s.t === 'via') {
        g.put(L, 2, 'VIA.TO'); g.put(L + 1, 1, '-----', { big: true });
        g.put(L, 20, 'DEST'); if (f.dest) { g.putR(L + 1, f.dest.icaoStruct.ident, { big: true, col: 'g' }); } else { g.putR(L + 1, '-----'); }
      } else if (s.t === 'dest') { g.put(L, 20, 'DEST'); if (f.dest) { g.putR(L + 1, f.dest.icaoStruct.ident, { big: true, col: 'g' }); } }
      else if (s.t === 'save') { g.put(L, 4, 'SAVE ACTIVE FLT'); g.put(L + 1, 7, 'PLAN TO'); g.putR(L + 1, '----------'); }
    }
    this.renderPrompts(g, c);
  }
  /** 'CLB' in the first half of the plan, 'DES' after (FP-33) - without VNAV predictions */
  private consType(c: Cdu, r: Row): string { const last = c.fms.lastPrimaryIndex(); return r.index <= last / 2 ? 'CLB' : 'DES'; }
  private renderFrom(g: Grid, c: Cdu, r: Row | null, L: number): void {
    const f = c.fms;
    if (c.dir) { g.put(L, 1, '-----', {}); g.put(L, 7, 'DIRECT', { inv: true }); }
    else if (!f.airborne()) { g.put(L, 2, 'ORIGIN/ETD'); }
    this.spdCmd(g, c, L);
    if (!f.origin && !r) { if (!c.dir) { g.put(L + 1, 1, '----', { big: true }); } return; }
    if (!r) { g.put(L + 1, 1, f.origin ? f.origin.icaoStruct.ident : '----', { big: true, col: 'y' }); return; }
    // spec_F IM-12: HOLDING / EXITING HOLD / PROCEDURE TURN replace the FROM ident
    const act = f.plan.activeLateralLeg, al = f.plan.tryGetLeg(act);
    if (al && Fms.isHoldLeg(al) && f.airborne()) { g.put(L + 1, 1, f.holdExiting === act ? 'EXITING HOLD' : 'HOLDING', { big: true, col: 'y' }); return; }
    if (f.exitingHoldDir()) { g.put(L + 1, 1, 'EXITING HOLD', { big: true, col: 'y' }); return; }      // v0.71b: EXIT = direct-to back to the hold fix
    if (al && al.leg.type === LegType.PI && f.airborne() && f.lnavDist !== null) { g.put(L + 1, 1, 'PROCEDURE TURN', { big: true, col: 'y' }); return; }
    if (r.index === 0 && f.origin) {
      const id = f.depRwy ? `RW${f.depRwy.designation} ${f.origin.icaoStruct.ident}` : f.origin.icaoStruct.ident;
      g.put(L + 1, 1, id, { big: true, col: 'y' });
    } else {
      g.put(L + 1, 1, r.hdgSel ? 'HDG SEL' : r.ident, { big: true, col: 'y' });
      const t = legTime(c, r, null); if (t) { g.put(L + 1, 8, t, { col: 'g' }); }
    }
  }
  /** SPD CMD (spec_H SPD-2/3): active value large; CAS and Mach in climb / descent; INV when the FMS cannot comply */
  private spdCmd(g: Grid, c: Cdu, L: number): void {
    const v = c.fms.vnav; if (!v || !c.fms.perf.ok()) { return; }
    g.putR(L, v.spdLabel + ' ', {});
    const inv = v.cannot, C = { col: 'c' as const, inv };
    const m = '.' + String(Math.round(v.spdMach * 100)).padStart(2, '0');
    if (v.spdBoth) {
      const a = `${v.spd}/`; const st = 25 - (a.length + m.length + 1);
      g.put(L + 1, st, String(v.spd), { big: !v.spdIsMach, ...C }); g.put(L + 1, st + a.length - 1, '/', { ...C });
      g.put(L + 1, st + a.length, m, { big: v.spdIsMach, ...C }); g.put(L + 1, 24, 'M', { ...C });
    } else if (v.spdIsMach) { g.putR(L + 1, m, { big: true, ...C }, 23); g.put(L + 1, 24, 'M', { ...C }); }
    else { g.put(L + 1, 19, String(v.spd), { big: true, ...C }); }
  }
  private renderPrompts(g: Grid, c: Cdu): void {
    if (c.dir) { prompt(g, 8, 'L', 'PATTERN'); prompt(g, 8, 'R', 'INTERCEPT'); return; }
    const l = this.leftPrompt(c), r = this.rightPrompt(c);
    if (l) { prompt(g, 8, 'L', l); }
    if (r) { prompt(g, 8, 'R', r); }
  }
  /** spec_F IM-10 priority: RESUME HOLD, EXIT, MISSED APPR, ALTERNATE, DEPARTURE */
  private leftPrompt(c: Cdu): string {
    const f = c.fms;
    if ((f.inHold() && f.holdExiting === f.plan.activeLateralLeg && f.airborne()) || f.exitingHoldDir()) { return 'RESUME HOLD'; }
    if (f.exitAvailable()) { return 'EXIT'; }
    if (f.missedApprAvailable()) { return 'MISSED APPR'; }
    if (f.alternateAvailable()) { return 'ALTERNATE'; }
    if (f.origin && isAirport(f.origin)) {
      const p = f.host.pos();
      if (!f.airborne() || gcNm(p.lat, p.lon, f.origin.lat, f.origin.lon) < 50) { return 'DEPARTURE'; }
    }
    return '';
  }
  private rightPrompt(c: Cdu): string {
    const f = c.fms;
    if (f.ext.clearFplT !== undefined && (f.ext.clearFplT as number) > 0) { return 'CLEAR FPL'; }
    const dd = f.destDist();
    if (f.dest && isAirport(f.dest) && ((dd !== null && dd < 200 && f.airborne()) || (f.closed && !f.arr && !f.airborne() && f.depRwy))) { return 'ARRIVAL'; }
    if (f.airborne() || f.perf.ok()) { return 'PERF PLAN'; }
    return 'PERF INIT';
  }
  private left4(c: Cdu, p: string): void {
    const f = c.fms;
    switch (p) {
      case 'DEPARTURE': c.show(this.links.departure()); break;
      case 'MISSED APPR': f.activateMissed(); break;
      case 'EXIT': f.exitHold(); break;
      case 'RESUME HOLD': f.resumeHold(); break;
      case 'ALTERNATE': f.activateAlternate(); this.pg = 1; break;
      case 'PATTERN': c.dir = false; c.show(this.links.patterns(this)); break;
    }
  }
  private right4(c: Cdu, p: string): void {
    const f = c.fms;
    switch (p) {
      case 'ARRIVAL': c.show(this.links.arrival()); break;
      case 'PERF INIT': c.show(this.links.perfInit()); break;
      case 'PERF PLAN': c.show(this.links.perfPlan()); break;   // v1.94: the PERF PLAN page (was PERF INDEX)
      case 'CLEAR FPL': f.clear(); f.ext.clearFplT = 0; break;
      case 'INTERCEPT': c.dir = false; c.setSp('*INTERCEPT*'); break;
    }
  }

  // ------------------------------------------------------------------------------------------------------------------ keys
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const f = c.fms, fp = this.fplPages(c), mp = this.missedPages(c);
    if (n === 4) { if (side === 'L') { this.left4(c, c.dir ? 'PATTERN' : this.leftPrompt(c)); } else { this.right4(c, c.dir ? 'INTERCEPT' : this.rightPrompt(c)); } return; }
    if (this.pg > fp + mp) { return this.lskAlt(c, side, n, this.pg - fp - mp - 1); }
    if (this.pg > fp) { return this.lskMissed(c, side, n); }
    const s = this.slots(c)[(this.pg - 1) * 3 + n - 1];
    if (!s) { if (c.entry()) { c.msg(MSG.NO_INPUT); } return; }
    const e = c.entry();
    if (side === 'R') { return this.right(c, s, e); }
    // ---------------------------------------------------------------- tokens (spec_F PT-4, spec_D fig 9-3)
    if (e === '*HOLD*') {
      if (s.t === 'from' && f.airborne()) {
        const xtk = Math.abs((f.ext.xtk as number) || 0);
        if (!f.ext.lnav || xtk >= 0.25) { c.msg(MSG.INVALID_ENTRY); return; }
        c.consume(); c.show(this.links.hold(-1, true)); return;
      }
      if (s.t !== 'wpt' || s.r.kind !== 'wpt' || s.r.hdgSel || s.r.isHold && s.r.index === f.plan.activeLateralLeg) { c.msg(MSG.INVALID_ENTRY); return; }
      c.consume(); c.show(this.links.hold(s.r.holdIdx >= 0 ? s.r.holdIdx - 1 : s.r.index, false)); return;
    }
    if (e === '*FLYOVER*') {
      if (s.t !== 'wpt' || s.r.kind !== 'wpt') { c.msg(MSG.INVALID_ENTRY); return; }
      const m = f.setFlyover(s.r.index, true); if (m) { c.msg(m); } else { c.consume(); } return;
    }
    if (e === '*INTERCEPT*') {
      if (s.t !== 'wpt' || s.r.kind !== 'wpt' || s.r.index < 2 || s.r.isFrom) { c.msg(MSG.INVALID_ENTRY); return; }
      c.consume(); c.show(this.links.intercept(s.r.index)); return;
    }
    // ---------------------------------------------------------------- left keys
    if (s.t === 'from') {
      if (c.dir) {
        if (!e || e === 'DELETE') { c.msg(MSG.INVALID_DIR); return; }
        if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
        await resolvePoint(c, e, (fac) => { const m = f.directTo(fac); if (m) { c.msg(m); } else { c.consume(); c.dir = false; this.pg = 1; } },
          (w) => { const m = this.dirToPoint(c, w); if (m) { c.msg(m); } else { c.consume(); c.dir = false; this.pg = 1; } });
        return;
      }
      if (!e) { if (f.origin && s.r && s.r.index === 0) { c.setSp(f.origin.icaoStruct.ident); } else if (s.r) { c.setSp(s.r.ident); } return; }
      if (e === 'DELETE') {
        if (f.airborne()) {
          const act = f.plan.activeLateralLeg, al = f.plan.tryGetLeg(act);
          if (al && al.leg.type === LegType.PI) { const m = f.deletePt(act); if (m) { c.msg(m); } else { c.consume(); } return; }   // PT-36
          c.msg(MSG.INVALID_DELETE); return;
        }
        f.clear(); c.consume(); return;
      }
      if (f.airborne()) { c.msg(MSG.INVALID_ENTRY); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const m = await f.setOrigin(e); if (m) { c.msg(m); } else { c.consume(); }
      return;
    }
    if (s.t === 'wpt') {
      if (c.dir) {
        if (e) { c.msg(MSG.INVALID_DIR); return; }
        const m = f.directTo(s.r.index); if (m) { c.msg(m); } else { c.dir = false; this.pg = 1; }
        return;
      }
      if (!e) { if (s.r.kind === 'wpt' && !s.r.hdgSel) { c.setSp(s.r.ident.replace(/^\*/, '')); } return; }
      if (e === 'DELETE') {
        // delete order FLYOVER, HOLD (spec_F PT-47), then the procedure turn / the waypoint
        const l = s.r.leg;
        if (s.r.flyover && l.userData && l.userData.pilotFlyover) { const m = f.setFlyover(s.r.index, false); if (m) { c.msg(m); } else { c.consume(); } return; }
        if (s.r.holdIdx >= 0) { const m = f.deleteHold(s.r.holdIdx); if (m) { c.msg(m); } else { c.consume(); } return; }
        if (l.leg.type === LegType.PI) { const m = f.deletePt(s.r.index); if (m) { c.msg(m); } else { c.consume(); } return; }
        if (s.r.isHold && s.r.index === f.plan.activeLateralLeg && f.lnavSuspended) { c.msg(MSG.INVALID_DELETE); return; }
        const m = f.deleteAt(s.r.index); if (m) { c.msg(m); } else { c.consume(); } return;
      }
      return this.insert(c, e, s.r.index);
    }
    if (s.t === 'via') {
      if (!e) { return; }
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      if (!f.origin) { c.msg(MSG.INVALID_ENTRY); return; }
      return this.insert(c, e, f.viaToIndex());
    }
    if (e) { c.msg(MSG.NO_INPUT); }
  }
  /** direct-to a pilot waypoint: inserted before the TO and made active */
  private dirToPoint(c: Cdu, w: { ident: string; lat: number; lon: number }): string | null {
    const f = c.fms, at = Math.max(1, f.plan.activeLateralLeg);
    const m = f.insertPoint(w.lat, w.lon, at, '*LL', w.ident); if (m) { return m; }
    return f.directTo(at);
  }
  /** VIA.TO / waypoint-line entries (FP-20): ident (pilot waypoint first), AWY.END, START.AWY.END, lat/long, place/bearing/distance */
  private async insert(c: Cdu, e: string, at: number): Promise<void> {
    const f = c.fms;
    if (isIdent(e)) {
      if (f.dest && !f.closed && f.dest.icaoStruct.ident === e && at >= f.viaToIndex()) { f.closePlan(); c.consume(); return; }
      await resolvePoint(c, e, (fac) => { const m = f.insertFix(fac, at); if (m) { c.msg(m); } else { c.consume(); } },
        (w) => { const m = f.insertPoint(w.lat, w.lon, at, '*LL', w.ident); if (m) { c.msg(m); } else if (c.entry() === w.ident) { c.consume(); } });
      return;
    }
    const aw = parseAirway(e);
    if (aw && aw.end) { const m = await f.insertAirway(aw.awy, aw.end, at, aw.start); if (m) { c.msg(m); } else { c.consume(); } return; }
    const ll = parseLatLon(e);
    if (ll) { const m = f.insertPoint(ll.lat, ll.lon, at, '*LL'); if (m) { c.msg(m); } else { c.consume(); } return; }
    const pd = parsePD(e);                                                 // v0.90 place//distance (+ /ALT): *PDxx along the plan
    if (pd) { const m = f.insertPD(pd.place, pd.dist, at, pd.alt); if (m) { c.msg(m); } else { c.consume(); } return; }
    const pbd = parsePBD(e);
    if (pbd) {
      const list = await f.nav.search(pbd.place);
      const pw = f.custom ? f.custom.wpt(pbd.place) : null;
      if (!list.length && !pw) { c.msg(MSG.NOT_IN_DB); return; }
      const fac = pw || list[0], brg = pbd.isTrue ? pbd.brg : pbd.brg + f.host.magvar();
      const [lat, lon] = offsetLL(fac.lat, fac.lon, brg, pbd.dist);
      const m = f.insertPoint(lat, lon, at, '*PBD'); if (m) { c.msg(m); return; }
      if (pbd.alt) { f.constrainPoint(lat, lon, at - 1, pbd.alt); }        // v0.90: P/B/D/ALT - the constraint was parsed but dropped
      c.consume(); return;
    }
    c.msg(MSG.INVALID_ENTRY);
  }
  private right(c: Cdu, s: Slot, e: string): void | Promise<void> {
    const f = c.fms;
    if (s.t === 'from') {                                                  // 1R SPD CMD: speed intervention (SPD-19a)
      if (!e) { return; }
      if (!f.vnav) { c.msg(MSG.NO_INPUT); return; }
      const m = f.vnav.setIntv(e); if (m) { c.msg(m); } else { c.consume(); } return;
    }
    if (s.t === 'save') {
      if (!e) { return; }
      if (!isPlanName(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const m = f.custom ? f.custom.saveActive(f, e) : MSG.INVALID_ENTRY; if (m) { c.msg(m); return; }
      c.consume(); c.show(this.links.storedPlan(e)); return;
    }
    if (s.t === 'via' || s.t === 'dest') {
      if (!e) { if (f.dest) { c.setSp(f.dest.icaoStruct.ident); } return; }
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      return f.setDest(e).then(m => { if (m) { c.msg(m); } else { c.consume(); } });
    }
    if (s.t === 'wpt' && s.r.kind === 'wpt') {
      // vertical DIRECT-TO (VN-30): DIR, then the RSK of a waypoint with an altitude constraint
      if (c.dir) {
        if (s.r.altDesc === AltitudeRestrictionType.Unused || !f.vnav) { c.msg(MSG.INVALID_DIR); return; }
        const m = f.vnav.vertDirect(s.r.index); c.dir = false; if (m) { c.msg(m); } return;
      }
      if (!e) { return; }
      if (e === 'DELETE') { f.setConstraint(s.r.index, null); f.setVert(s.r.index, { angle: null, vtype: null }); c.consume(); return; }
      if (/^(C|CLB|D|DES)$/.test(e)) {                                   // VN-45 type override
        if (s.r.altDesc === AltitudeRestrictionType.Unused) { c.msg(MSG.INVALID_ENTRY); return; }
        f.setVert(s.r.index, { vtype: e[0] as 'C' | 'D' }); c.consume(); return;
      }
      const am = /^(?:\/\/)?(\d\.\d)$/.exec(e);                          // PATH-2 angle 'd.d' / '//d.d' (an altitude never has a decimal point)
      if (am) {
        const a = +am[1]; if (a < 1 || a > 6) { c.msg(MSG.INVALID_ENTRY); return; }
        if (s.r.altDesc === AltitudeRestrictionType.Unused) { c.msg('ALT CONSTRAINT REQUIRED'); return; }
        f.setVert(s.r.index, { angle: a, vtype: 'D' }); c.consume(); return;
      }
      const cons = parseConstraint(e);
      if (!cons || cons.mach !== undefined) { c.msg(MSG.INVALID_ENTRY); return; }
      if (cons.alt !== undefined && cons.alt > CEILING) { c.msg(MSG.CERT_CEIL); return; }   // v0.70: FL350 option
      f.setConstraint(s.r.index, cons); f.setVert(s.r.index, {}); c.consume(); return;
    }
    if (e) { c.msg(MSG.NO_INPUT); }
  }

  // ------------------------------------------------------------------------------------------------------------------ missed approach pages
  private renderMissed(g: Grid, c: Cdu, k: number, n: number): void {
    g.title('MISSED APPROACH', `${this.pg}/${n}`, 3);
    const rows = this.missed(c.fms).slice(k * 3, k * 3 + 3);
    rows.forEach((r, i) => {
      const L = 2 + i * 2;
      if (!(k === 0 && i === 0)) { legLabel(g, L, r, 0, undefined, c.fms.perf.transAlt); }
      legData(g, L + 1, { ...r, isTo: false, isFrom: false }, '', c.fms.perf.transAlt);
    });
    this.renderPrompts(g, c);
  }
  private lskMissed(c: Cdu, side: Side, n: number): void { void side; void n; if (c.entry()) { c.msg(MSG.NO_INPUT); } }

  // ------------------------------------------------------------------------------------------------------------------ alternate pages
  private renderAlt(g: Grid, c: Cdu, k: number, n: number): void {
    const f = c.fms;
    g.title('ALTERNATE FPL', `${this.pg}/${n}`, 6);
    const sl = this.aslots(f).slice(k * 3, k * 3 + 3), trans = f.perf.transAlt;
    sl.forEach((s, i) => {
      const L = 2 + i * 2;
      if (s.t === 'aentry') { g.put(4, 15, 'ALTERNATE'); g.putR(5, '-----'); return; }
      if (s.t === 'aorig') { if (c.dir && i === 0) { g.put(L, 1, '-----'); g.put(L, 7, 'DIRECT', { inv: true }); } g.put(L + 1, 1, f.dest ? f.dest.icaoStruct.ident : '', { big: true }); return; }
      if (s.t === 'avia') { g.put(L, 2, 'VIA.TO'); g.put(L + 1, 1, '-----', { big: true }); g.put(L, 20, 'ALTN'); if (f.altn.dest) { g.putR(L + 1, f.altn.dest.icaoStruct.ident, { big: true, col: 'g' }); } return; }
      const r = s.r, ete = r.dist !== null ? r.dist / Math.max(f.host.gs(), PLAN_KT) * 60 : null;
      legLabel(g, L, r, 0, undefined, trans);
      const elev = r.isDest && f.altn.dest && isAirport(f.altn.dest) ? f.altn.dest.altitude / 0.3048 : undefined;
      legData(g, L + 1, { ...r, isTo: false, isFrom: false }, ete !== null ? fmtEteLocal(ete) : '', trans, elev);
    });
    this.renderPrompts(g, c);
  }
  private async lskAlt(c: Cdu, side: Side, n: number, k: number): Promise<void> {
    const f = c.fms, e = c.entry(), sl = this.aslots(f);
    // v0.90 (the author 2026-10-20: "would like to be able to add an airport on alternate flightplan page"): with no alternate yet the page
    // has a single slot drawn on line 2 (ALTERNATE / -----), but the key lookup used line 1 -> R2 always gave NO INPUT ALLOWED
    const s = sl.length === 1 && sl[0].t === 'aentry' ? (n === 2 ? sl[0] : undefined) : sl[k * 3 + n - 1];
    if (!s) { if (e) { c.msg(MSG.NO_INPUT); } return; }
    const done = (m: string | null): void => { if (m) { c.msg(m); } else { c.consume(); } };
    if (s.t === 'aentry' || (s.t === 'avia' && side === 'R')) {
      if (side !== 'R' || (s.t === 'aentry' && n !== 2)) { if (e) { c.msg(MSG.NO_INPUT); } return; }
      if (!e) { if (f.altn.dest) { c.setSp(f.altn.dest.icaoStruct.ident); } return; }
      if (e === 'DELETE') { done(await f.setAltDest(null)); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      done(await f.setAltDest(e)); return;
    }
    if (side === 'R') { if (e) { c.msg(MSG.NO_INPUT); } return; }
    const at = s.t === 'awpt' ? s.k : f.altn.fixes.length;
    if (c.dir && s.t === 'awpt') { if (e) { c.msg(MSG.INVALID_DIR); return; } const m = f.directToAlternate(s.k); c.dir = false; if (m) { c.msg(m); } else { this.pg = 1; } return; }
    if (s.t === 'aorig') { if (e) { c.msg(MSG.NO_INPUT); } return; }
    if (!e) { if (s.t === 'awpt') { c.setSp(s.r.ident); } return; }
    if (e === 'DELETE') { if (s.t !== 'awpt') { c.msg(MSG.INVALID_DELETE); return; } done(await f.altDelete(s.k)); return; }
    if (isIdent(e)) {
      if (f.altn.dest && f.altn.dest.icaoStruct.ident === e && s.t === 'avia') { done(await f.altInsert(f.altn.dest, at)); return; }
      await resolveIdent(c, e, async (fac) => { done(await f.altInsert(fac, at)); }); return;
    }
    const aw = parseAirway(e);
    if (aw && aw.end) {
      const from = at > 0 ? f.altn.fixes[at - 1] : f.dest;
      if (!from) { c.msg(MSG.INVALID_ENTRY); return; }
      const w = await f.nav.airwayLeg(aw.awy, from, aw.end);
      if (w === null) { c.msg(MSG.WPT_NOT_FOUND); return; } if (w === 'end') { c.msg(MSG.END_NOT_FOUND); return; }
      let pos = at; for (const x of w) { const m = await f.altInsert(x, pos++); if (m) { c.msg(m); return; } }
      c.consume(); return;
    }
    c.msg(MSG.INVALID_ENTRY);
  }
}
function fmtEteLocal(min: number): string { const m = Math.round(min), h = Math.floor(m / 60); return String(h).padStart(2, '0') + '+' + String(m % 60).padStart(2, '0'); }
