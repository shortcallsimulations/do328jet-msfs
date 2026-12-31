// DO328JET FMS - MAINTENANCE pages and FMS SETUP (v1.34, 2026-10-26).  FMZ-2000 POM A28-1146-133 p. 6-145..6-169, figs 6-184..6-204,
// Table 12-2.  Configuration / logic in core/Setup.ts, failed sensors in core/PosSensors.ts.  Reached from NAV INDEX 2/2 2R and NAV
// IDENT 4L.
//   FMS 1 MAINTENANCE 1/3 (fig 6-184): ACTIVE MODE (always SINGLE - one NZ-2000 here), SELECTED MODE + OR> -> OPERATING MODE (fig 6-185:
//     1L INITIATED XFER, 2L DUAL, 2R SINGLE, 3L INDEPENDENT, the selected one large with (SEL); 1R RETURN), 3R PROBLEMS> when they
//     differ -> OP MODE PROBLEMS (fig 6-186: 'FMS2 INOP', Table 12-2), 4L DATA LOAD, 4R NAV IDENT.
//   2/3 (fig 6-191): FAILED SENSORS (ADC / AHRS from the failure system, two columns), 4L SETUP, 4R SENSOR HISTORY (fig 6-192: FOR THIS
//     FLIGHT, 4R MAINTENANCE).
//   3/3 (fig 6-193): ACTIVE / SELECTED HDG MODE = MAG.  NOT MODELLED: TRUE mode and the high-latitude automatic switch (6-154) - the
//     FMS courses, entries and the EFIS course output are magnetic throughout this FMS, so the 'OR TRUE>' prompt is not offered.
//     4L RTN TO SRVC.
//   RETURN TO SERVICE 1/1 (fig 6-194): software identification and configuration bytes, display only.  ID NZ5.2 (as NAV IDENT); the FMS /
//     IOP part numbers and CFG bytes are the POM figure's (no 328JET data - INFERRED placeholders).  4L MAINTENANCE, 4R NAV IDENT.
//   FMS SETUP 1/1 (fig 6-196): <RADIO<-CONFIG->FLIGHT>, <VSPD LABELS, ENGR DATA>.
//   RADIO CONFIG 1/1 (fig 6-197): the RADIO TUNING layout of this installation (RADIO TUNE 1/2: ADF 1/2, COM 1/2, NAV 1/2; 2/2: XPDR 1/2;
//     NEXT / PREV) - fixed here (the 328JET has no HF / DGPS on the CDU), so no SAVE / TYPE / NO. prompts (INFERRED); 4R toggles the
//     frequency display option (the inactive one is shown: DE-SEL PRV FRQ> / SEL PRV FRQ>, Radio.ts), 4L SETUP.
//   FLIGHT CONFIG 1/3..3/3 (figs 6-198 / 6-199 / 6-201) and FLIGHT SUMMARY OUTPUT (fig 6-202): see core/Setup.ts for what changes.
//   T.O. VSPEED LABELS 1/2, LDG VSPEED LABELS 2/2 (fig 6-203): titles 1-8 characters at 1L-3R (*DELETE* removes), '---' + (COLOUR)
//     placeholders in the slot colour, 4L SAVE, 4R NO BUG COLOR> / BUG COLOR> (colour names shown / hidden).
//   ENGINEER DATA 1/1 (fig 6-204): DEBUG, NT DATA, DB VERIFY, DB HELP, CLEAR CDB, FPL WPTS, VN DATA, ZERO BITE - Honeywell engineering /
//     data loader functions, NOT SIMULATED (each opens the 'NOT AVAILABLE' page with a return to ENGR DATA).
// Layout measured from the figures; values large where the figures draw them large; labels white, values cyan (configuration), sensor
// names white small (as drawn).
import { Cdu, Page, Side } from '../Cdu';
import { Col, Grid } from '../Grid';
import { MSG } from '../../core/Format';
import { OpMode, VSPD_COL_NAME } from '../../core/Setup';
import { R_ARROW, StubPage, prompt } from './Common';

export interface MaintLinks { navIdent(): Page; dataLoad(): Page; maintenance(): Page }
/** CDU colour of each VSPEED slot's bug colour (BLUE drawn cyan - the CD-810 palette has no blue) */
export const VSPD_COL: Col[] = ['a', 'c', 'g', 'w', 'y', 'm'];
const C = 'c' as const;
const OR = (g: Grid, line: number, text: string): void => { g.put(line, 18, 'OR', { big: true }); g.putR(line, text + R_ARROW); };
/** two-column list (failed sensors, problems): left column col1, right column col2, from line `first`, three rows */
function list2(g: Grid, items: string[], first: number, col1: number, col2: number, rows = 3): void {
  items.slice(0, rows * 2).forEach((t, k) => g.put(first + (k % rows), k < rows ? col1 : col2, t));
}

// ------------------------------------------------------------------------------------------------------------------- MAINTENANCE
export class MaintPage implements Page {
  public readonly id = 'MAINT';
  constructor(private readonly links: MaintLinks, private pg = 1) { }
  public next(): void { this.pg = this.pg % 3 + 1; }
  public prev(): void { this.pg = (this.pg + 1) % 3 + 1; }
  public render(g: Grid, c: Cdu): void {
    const st = c.fms.setup, sn = c.fms.sensors;
    g.title('FMS 1 MAINTENANCE', `${this.pg}/3`);
    if (this.pg === 1) {
      g.put(2, 2, 'ACTIVE MODE'); g.put(3, 1, st.activeOp(), { big: true, col: C });
      g.put(4, 2, 'SELECTED MODE'); g.put(5, 1, st.opSel, { big: true, col: C });
      g.put(5, 22, 'OR', { big: true }); g.put(5, 24, R_ARROW);
      if (st.problems().length) { prompt(g, 6, 'R', 'PROBLEMS'); }
      prompt(g, 8, 'L', 'DATA LOAD'); prompt(g, 8, 'R', 'NAV IDENT');
    } else if (this.pg === 2) {
      g.put(2, 7, 'FAILED SENSORS');
      list2(g, sn.failed, 3, 4, 14);
      prompt(g, 8, 'L', 'SETUP'); prompt(g, 8, 'R', 'SENSOR HISTORY');
    } else {
      g.put(2, 2, 'ACTIVE HDG MODE'); g.put(3, 1, 'MAG', { big: true, col: C });
      g.put(4, 2, 'SELECTED HDG MODE'); g.put(5, 1, 'MAG', { big: true, col: C });
      prompt(g, 8, 'L', 'RTN TO SRVC');
    }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup, e = c.entry();
    if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); return; }
    if (this.pg === 1) {
      if (side === 'R' && n === 2) { c.show(new OpModePage(this.links)); return; }
      if (side === 'R' && n === 3 && st.problems().length) { c.show(new OpProblemsPage(this.links)); return; }
      if (n === 4) { c.show(side === 'L' ? this.links.dataLoad() : this.links.navIdent()); }
      return;
    }
    if (this.pg === 2 && n === 4) { c.show(side === 'L' ? new SetupPage(this.links) : new SensorHistoryPage(this.links)); return; }
    if (this.pg === 3 && n === 4 && side === 'L') { c.show(new RtnSvcPage(this.links)); }
  }
}

export class OpModePage implements Page {
  public readonly id = 'OPMODE';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid, c: Cdu): void {
    const sel = c.fms.setup.opSel;
    g.title('OPERATING MODE', '1/1');
    prompt(g, 2, 'R', 'RETURN');
    const item = (line: number, side: Side, m: OpMode): void => {
      const big = m === sel, t = big ? (side === 'L' ? `${m} (SEL)` : `(SEL) ${m}`) : m;
      if (side === 'L') { g.put(line, 1, '◀' + t, { big }); } else { g.putR(line, t + R_ARROW, { big }); }
    };
    item(3, 'L', 'INITIATED XFER'); item(5, 'L', 'DUAL'); item(5, 'R', 'SINGLE'); item(7, 'L', 'INDEPENDENT');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const e = c.entry(); if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); return; }
    const m: OpMode | null = side === 'L' ? (n === 1 ? 'INITIATED XFER' : n === 2 ? 'DUAL' : n === 3 ? 'INDEPENDENT' : null) : n === 2 ? 'SINGLE' : null;
    if (m) { c.fms.setup.setOp(m); }
    if (m || (side === 'R' && n === 1)) { c.show(new MaintPage(this.links, 1)); }
  }
}

export class OpProblemsPage implements Page {
  public readonly id = 'OPPROB';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid, c: Cdu): void {
    g.title('OP MODE PROBLEMS', '1/1');
    list2(g, c.fms.setup.problems(), 2, 4, 14, 4);
    prompt(g, 8, 'L', 'DATA LOAD'); prompt(g, 8, 'R', 'MAINTENANCE');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? this.links.dataLoad() : new MaintPage(this.links, 1)); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

export class SensorHistoryPage implements Page {
  public readonly id = 'SENSHIST';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid, c: Cdu): void {
    g.title('SENSOR HISTORY', '1/1');
    g.put(2, 6, 'FOR THIS FLIGHT');
    list2(g, c.fms.sensors.history, 3, 4, 14);
    prompt(g, 8, 'R', 'MAINTENANCE');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4 && side === 'R') { c.show(new MaintPage(this.links, 2)); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

/** POM fig 6-194 identification (INFERRED placeholders: no 328JET part numbers / configuration bytes available) */
export const RTS = { id: 'NZ5.2', fms: 'FMSG0498V001F11', iop: 'IOPNZ2970004F11', cfg: ['04 80 80 97 A7 90', '80 81 A2 E0 82 81'] };
export class RtnSvcPage implements Page {
  public readonly id = 'RTNSVC';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid): void {
    g.title('RETURN TO SERVICE', '1/1');
    g.put(2, 2, ` ID: ${RTS.id}`); g.put(3, 2, `FMS: ${RTS.fms}`); g.put(4, 2, `IOP: ${RTS.iop}`);
    g.put(6, 2, `CFG: ${RTS.cfg[0]}`); g.put(7, 7, RTS.cfg[1]);
    prompt(g, 8, 'L', 'MAINTENANCE'); prompt(g, 8, 'R', 'NAV IDENT');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? new MaintPage(this.links, 3) : this.links.navIdent()); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

// ------------------------------------------------------------------------------------------------------------------- FMS SETUP
export class SetupPage implements Page {
  public readonly id = 'SETUP';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid): void {
    g.title('FMS SETUP', '1/1');
    g.put(2, 1, '◀RADIO<-CONFIG->FLIGHT' + R_ARROW);
    prompt(g, 4, 'L', 'VSPD LABELS'); prompt(g, 4, 'R', 'ENGR DATA');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (c.entry()) { c.msg(MSG.NO_INPUT); return; }
    if (n === 1) { c.show(side === 'L' ? new RadioConfigPage(this.links) : new FlightConfigPage(this.links, 1)); return; }
    if (n === 2) { c.show(side === 'L' ? new VspdLabelsPage(this.links, 1) : new EngrDataPage(this.links)); }
  }
}

export class RadioConfigPage implements Page {
  public readonly id = 'RADIOCFG';
  private pg = 1;
  constructor(private readonly links: MaintLinks) { }
  public next(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public prev(): void { this.next(); }
  public render(g: Grid, c: Cdu): void {
    g.title('RADIO CONFIG', '1/1');
    g.put(3, 10, `RADIO TUNE ${this.pg}/2`);
    const rows = this.pg === 1 ? [['ADF 1', 'ADF 2'], ['COM 1', 'COM 2'], ['NAV 1', 'NAV 2']] : [['XPDR 1', 'XPDR 2']];
    rows.forEach(([a, b], k) => { g.put(4 + k, 10, a, { col: C }); g.putR(4 + k, b, { col: C }, 23); });
    prompt(g, 8, 'L', 'SETUP');
    prompt(g, 8, 'R', c.fms.setup.prvFrq === 'SEL' ? 'DE-SEL PRV FRQ' : 'SEL PRV FRQ');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup;
    if (c.entry()) { c.msg(MSG.NO_INPUT); return; }
    if (n === 4) { if (side === 'L') { c.show(new SetupPage(this.links)); } else { st.setPrvFrq(st.prvFrq === 'SEL' ? 'DESEL' : 'SEL'); } }
  }
}

export class FlightConfigPage implements Page {
  public readonly id = 'FLTCFG';
  constructor(private readonly links: MaintLinks, private pg = 1) { }
  public next(): void { this.pg = this.pg % 3 + 1; }
  public prev(): void { this.pg = (this.pg + 1) % 3 + 1; }
  public render(g: Grid, c: Cdu): void {
    const st = c.fms.setup;
    g.title('FLIGHT CONFIG', `${this.pg}/3`);
    if (this.pg === 1) {
      g.put(2, 3, 'BANK FACTOR'); g.put(3, 1, '7°', { big: true, col: C }); g.put(3, 5, '(0-15)', { col: C });
      g.put(4, 3, 'FPL AUTO PAGE'); g.put(5, 1, 'OFF', { big: true, col: C });
      g.put(6, 3, 'ORG/DEST DISPLAY'); g.put(7, 1, 'OFF', { big: true, col: C });
    } else if (this.pg === 2) {
      g.put(2, 3, 'SPECIAL MISSIONS'); g.put(3, 1, 'OFF', { big: true, col: C });
      g.put(4, 3, 'GEN BUS #2 CONFIG'); g.put(5, 1, 'STANDARD', { big: true, col: C });
    } else {
      g.put(2, 3, 'FUNCTION KEY PAGING'); g.put(3, 1, st.fnPaging ? 'ON' : 'OFF', { big: true, col: C }); OR(g, 3, st.fnPaging ? 'OFF' : 'ON');
      g.put(4, 3, 'FLIGHT SUMMARY OUTPUT'); g.put(5, 1, st.fsCdu ? 'CDU' : 'NONE', { big: true, col: C });
      g.put(5, 22, 'OR', { big: true }); g.put(5, 24, R_ARROW);
    }
    prompt(g, 8, 'L', 'SETUP');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup, e = c.entry();
    if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); return; }     // installation-fixed values take no entry
    if (n === 4 && side === 'L') { c.show(new SetupPage(this.links)); return; }
    if (this.pg === 3 && side === 'R' && n === 1) { st.setFnPaging(!st.fnPaging); return; }
    if (this.pg === 3 && side === 'R' && n === 2) { c.show(new FsOutputPage(this.links)); }
  }
}

export class FsOutputPage implements Page {
  public readonly id = 'FSOUT';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid, c: Cdu): void {
    const on = c.fms.setup.fsCdu;
    g.title('FLIGHT SUMMARY OUTPUT', '1/1');
    g.put(2, 3, 'CDU'); g.put(3, 1, on ? 'ON' : 'OFF', { big: true, col: C }); OR(g, 3, on ? 'OFF' : 'ON');
    g.put(4, 3, 'DISK'); g.put(5, 1, 'OFF', { big: true, col: C });              // no data loader disk (INFERRED: fixed)
    g.put(6, 3, 'PRINTER'); g.put(7, 1, 'OFF', { big: true, col: C });           // no printer
    prompt(g, 8, 'R', 'RETURN');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup, e = c.entry();
    if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); return; }
    if (side === 'R' && n === 1) { st.setFsCdu(!st.fsCdu); return; }
    if (side === 'R' && n === 4) { c.show(new FlightConfigPage(this.links, 3)); }
  }
}

export class VspdLabelsPage implements Page {
  public readonly id = 'VSPDLBL';
  constructor(private readonly links: MaintLinks, private pg: 1 | 2 = 1) { }
  public next(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public prev(): void { this.next(); }
  public render(g: Grid, c: Cdu): void {
    const st = c.fms.setup, lbl = this.pg === 1 ? st.toLbl : st.ldgLbl;
    g.title(this.pg === 1 ? 'T.O. VSPEED LABELS' : 'LDG VSPEED LABELS', `${this.pg}/2`);
    for (let k = 0; k < 6; k++) {
      const L = 2 + 2 * Math.floor(k / 2), left = k % 2 === 0, col = VSPD_COL[k], name = st.colorNames ? `(${VSPD_COL_NAME[k]})` : '';
      // '--- (YELLOW)(MAGENTA)---': the figure's row is 25 characters; the right colour name ends in column 21 so a row fits 24 (INFERRED)
      if (left) {
        if (lbl[k]) { g.put(L, 2, lbl[k]); }
        g.put(L + 1, 1, '---', { col }); if (name) { g.put(L + 1, 5, name, { col }); }
      } else {
        if (lbl[k]) { g.putR(L, lbl[k], {}, 23); }
        g.putR(L + 1, '---', { col }); if (name) { g.putR(L + 1, name, { col }, 21); }
      }
    }
    prompt(g, 8, 'L', 'SAVE'); prompt(g, 8, 'R', st.colorNames ? 'NO BUG COLOR' : 'BUG COLOR');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup, e = c.entry(), lbl = this.pg === 1 ? st.toLbl : st.ldgLbl;
    if (n === 4) {
      if (e) { c.msg(MSG.NO_INPUT); return; }
      if (side === 'L') { st.saveLabels(); } else { st.colorNames = !st.colorNames; }
      return;
    }
    if (!e) { return; }
    const k = (n - 1) * 2 + (side === 'R' ? 1 : 0);
    if (e === 'DELETE') { if (!lbl[k]) { c.msg(MSG.INVALID_DELETE); return; } lbl[k] = ''; c.consume(); return; }
    if (!/^[A-Z0-9./-]{1,8}$/.test(e)) { c.msg(MSG.INVALID_ENTRY); return; }      // title: up to 8 characters (6-167)
    lbl[k] = e; c.consume();
  }
}

const ENGR = [['DEBUG', 'NT DATA'], ['DB VERIFY', 'DB HELP'], ['CLEAR CDB', 'FPL WPTS'], ['VN DATA', 'ZERO BITE']];
export class EngrDataPage implements Page {
  public readonly id = 'ENGRDATA';
  constructor(private readonly links: MaintLinks) { }
  public render(g: Grid): void {
    g.title('ENGINEER DATA', '1/1');
    ENGR.forEach(([a, b], k) => { prompt(g, 2 + 2 * k, 'L', a); prompt(g, 2 + 2 * k, 'R', b); });
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (c.entry()) { c.msg(MSG.NO_INPUT); return; }
    const t = ENGR[n - 1][side === 'L' ? 0 : 1];
    c.show(new StubPage(t, () => this, 'ENGR DATA'));                    // Honeywell engineering functions: not simulated
  }
}
