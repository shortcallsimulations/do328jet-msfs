// DO328JET FMS - index pages (FMZ-2000 POM figs 3-2..3-5, 6-2/6-3/6-5; spec_A, spec_B 1.2): NAV INDEX 1/2 (DATALINK configured -
// the SimBrief import), NAV INDEX 2/2, PERF INDEX 1/2, 2/2.  Prompts on the label lines, small, green (index selections).
// Performance (PERF INIT ... THRUST MGT) is the alpha phase: those prompts open a NOT AVAILABLE page.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { StubPage, prompt } from './Common';

export interface IndexLinks {
  fplList(): Page; fplSel(): Page; wptList(): Page; datalink(): Page; departure(): Page; arrival(): Page; posSensors(): Page; tune(): Page;
  conversion(): Page; patterns(): Page; ident(): Page; maintenance(): Page; posInit(): Page; crossPts(): Page; dataLoad(): Page; fltSum(): Page;
  perfIndex(): Page; navIndex(): Page; perfInit(): Page; fuelMgt(): Page; takeoff(): Page; landing(): Page; perfPlan(pg?: number): Page;
}
const NAV = [
  [['FPL LIST', 'fplList'], ['FPL SEL', 'fplSel'], ['WPT LIST', 'wptList'], ['DATALINK', 'datalink'], ['DEPARTURE', 'departure'], ['ARRIVAL', 'arrival'], ['POS SENSORS', 'posSensors'], ['TUNE', 'tune']],
  [['CONVERSION', 'conversion'], ['PATTERNS', 'patterns'], ['IDENT', 'ident'], ['MAINTENANCE', 'maintenance'], ['POS INIT', 'posInit'], ['CROSS PTS', 'crossPts'], ['DATA LOAD', 'dataLoad'], ['FLT SUM', 'fltSum']],
] as const;

export class NavIndexPage implements Page {
  public readonly id = 'NAVIDX';
  constructor(private readonly links: IndexLinks, private pg = 0) { }
  public render(g: Grid): void {
    g.title('NAV INDEX', `${this.pg + 1}/2`, 8);
    NAV[this.pg].forEach(([t], i) => prompt(g, 2 + Math.floor(i / 2) * 2, i % 2 ? 'R' : 'L', t, 'g'));
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const e = NAV[this.pg][(n - 1) * 2 + (side === 'R' ? 1 : 0)];
    if (e) { c.show((this.links as unknown as Record<string, () => Page>)[e[1]]()); }
  }
  public next(): void { this.pg = (this.pg + 1) % 2; }
  public prev(): void { this.pg = (this.pg + 1) % 2; }
}

// build 3: basic perf (CURRENT GS/FF / PILOT SPD/FF) - the FULL PERF prompts (PERF DATA, CLIMB, CRUISE, DESCENT) are blank (spec_H 6.1)
const PERF1 = ['PERF INIT', '', 'PERF PLAN', 'TAKEOFF', '', '', '', 'LANDING'];
export class PerfIndexPage implements Page {
  public readonly id = 'PERFIDX';
  constructor(private readonly links: IndexLinks, private pg = 0) { }
  public render(g: Grid): void {
    g.title('PERF INDEX', `${this.pg + 1}/2`, 8);
    if (this.pg === 0) { PERF1.forEach((t, i) => { if (t) { prompt(g, 2 + Math.floor(i / 2) * 2, i % 2 ? 'R' : 'L', t, 'g'); } }); return; }
    g.put(2, 1, '◀INIT<--WHAT-IF--->DATA▶', { col: 'g' });
    g.put(4, 1, '◀INIT<-STORED FPL->DATA▶', { col: 'g' });
    prompt(g, 6, 'L', 'FUEL MGT', 'g'); prompt(g, 6, 'R', 'S.E. RANGE', 'g'); prompt(g, 8, 'L', 'THRUST MGT', 'g');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (this.pg === 1 && n === 4 && side === 'R') { return; }
    if (this.pg === 0 && n === 1 && side === 'L') { c.show(this.links.perfInit()); return; }
    if (this.pg === 1 && n === 3 && side === 'L') { c.show(this.links.fuelMgt()); return; }   // v0.90
    if (this.pg === 0 && n === 2 && side === 'R') { c.show(this.links.takeoff()); return; }   // v0.90i r5
    if (this.pg === 0 && n === 2 && side === 'L') { c.show(this.links.perfPlan()); return; }   // v1.94 PERF PLAN
    if (this.pg === 0 && n === 4 && side === 'R') { c.show(this.links.landing()); return; }
    const t = this.pg === 0 ? PERF1[(n - 1) * 2 + (side === 'R' ? 1 : 0)] : ['WHAT-IF INIT', 'WHAT-IF DATA', 'STORED FPL', 'STORED FPL', 'FUEL MGT', 'S.E. RANGE', 'THRUST MGT', ''][(n - 1) * 2 + (side === 'R' ? 1 : 0)];
    if (t) { c.show(new StubPage(t, () => this, 'PERF INDEX')); }
  }
  public next(): void { this.pg = (this.pg + 1) % 2; }
  public prev(): void { this.pg = (this.pg + 1) % 2; }
}
