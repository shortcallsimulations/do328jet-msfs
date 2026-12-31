// DO328JET FMS - FUEL MGT 1/2 and 2/2 (FMZ-2000 POM A28-1146-133 p. 5-56 / 5-57, figs 5-48 / 5-49), from PERF INDEX 2/2 3L.
// 1/2: 1L FMS fuel weight (= PERFORMANCE INIT fuel, large; dashes until the performance initialisation is complete; entry -> PERF INIT
//      fuel, *DELETE* -> dashes and de-initialises the performance function, VNAV drops), 1R fuel flow (sensed small, pilot entry
//      large, *DELETE* -> sensed), 2L / 2R ground speed / true airspeed, 3L / 3R ground / air specific range (from the speeds and the
//      fuel flow shown), 4L PERF INIT.  PERF DATA (4R) is a FULL PERF page - not shown (basic perf, spec_H 6.1).
// 2/2: per-engine and total fuel flow (sensed) and fuel used since the last power-up on the ground (FLIGHT SUMMARY resets it).
//      No APU line: the 328JET APU does not report a fuel flow to the FMS ('APU fuel flow is not available on all aircraft').
// Column layout measured from figs 5-48 / 5-49; colours as the other performance pages (values cyan, labels white).
// Weights follow the aircraft units (v0.59 L:DO328_UNITS_KG): FUEL MGT-LB / FUEL MGT-KG, NM/LB / NM/KG.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { prompt } from './Common';

export interface FuelLinks { perfInit(): Page }
const LBKG = 0.45359237;
const C = 'c' as const;
/** specific range '.145' (large) + unit (small), or dashes without a fuel flow */
export function fmtSr(nmPerUnit: number | null): string {
  if (nmPerUnit === null || !isFinite(nmPerUnit) || nmPerUnit <= 0) { return '----'; }
  return nmPerUnit < 1 ? '.' + String(Math.min(999, Math.round(nmPerUnit * 1000))).padStart(3, '0') : nmPerUnit < 10 ? nmPerUnit.toFixed(2) : nmPerUnit.toFixed(1);
}

export class FuelMgtPage implements Page {
  public readonly id = 'FUELMGT';
  constructor(private readonly links: FuelLinks, private pg = 1) { }
  public next(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public prev(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, fm = f.fuelMgt, kg = !!f.ext.kg, u = kg ? 'KG' : 'LB', k = kg ? LBKG : 1, w = (lb: number): string => String(Math.round(lb * k));
    g.title(`FUEL MGT-${u}`, `${this.pg}/2`);
    if (this.pg === 1) {
      g.put(2, 2, 'FUEL'); g.putR(2, 'FUEL FLOW', {}, 23);
      const q = fm.fuelLb();
      if (f.perf.ok() && q !== null) { g.put(3, 1, w(q), { big: true, col: C }); } else { g.put(3, 1, '-----'); }
      g.putR(3, w(fm.ffLbh()), { big: fm.ffPilot !== null, col: C });
      g.put(4, 2, 'GRD<----SPEED---->TRUE');
      const gs = Math.max(0, f.host.gs()), tas = Math.max(0, f.host.tas()), ff = fm.ffLbh() * k;
      g.put(5, 1, String(Math.round(gs)), { big: true, col: C }); g.putR(5, String(Math.round(tas)), { big: true, col: C });
      g.put(6, 2, 'GRD<----SP RNG---->AIR');
      const gsr = fmtSr(ff > 0 ? gs / ff : null), asr = fmtSr(ff > 0 ? tas / ff : null), unit = `NM/${u}`;
      g.put(7, 1, gsr, { big: true, col: C }); g.put(7, 1 + gsr.length, unit, { col: C });
      g.putR(7, unit, { col: C }); g.putR(7, asr, { big: true, col: C }, 24 - unit.length);
    } else {
      g.put(2, 3, 'ENG'); g.put(2, 8, 'FLOW<-FUEL->USED');
      const row = (L: number, id: string, flow: number, used: number): void => {
        g.put(L, id.length > 1 ? 3 : 4, id); g.putR(L, w(flow), { col: C }, 11); g.putR(L, w(used), { col: C }, 23);
      };
      row(3, '1', fm.ffSensed[0], fm.used[0]); row(4, '2', fm.ffSensed[1], fm.used[1]);
      row(7, 'TOT', fm.ffSensedTot(), fm.usedTot());
    }
    prompt(g, 8, 'L', 'PERF INIT');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const f = c.fms, pf = f.perf, fm = f.fuelMgt, e = c.entry(), kg = !!f.ext.kg;
    if (side === 'L' && n === 4) { c.show(this.links.perfInit()); return; }
    if (!e) { return; }
    if (this.pg === 1 && side === 'L' && n === 1) {
      if (e === 'DELETE') {                                                // POM 5-56: dashes, performance de-initialised, VNAV drops
        pf.fuel = null; pf.entered.delete('fuel'); pf.confirmed = false; pf.changed(); c.consume(); return;
      }
      if (!/^\d{1,5}$/.test(e)) { c.msg('INVALID ENTRY'); return; }
      pf.fuel = kg ? +e / LBKG : +e; pf.entered.add('fuel'); pf.changed(); c.consume(); return;
    }
    if (this.pg === 1 && side === 'R' && n === 1) {
      if (e === 'DELETE') { if (fm.ffPilot === null) { c.msg('INVALID DELETE'); return; } fm.ffPilot = null; c.consume(); return; }
      const v = +e; if (!/^\d{1,4}$/.test(e) || v <= 0) { c.msg('INVALID ENTRY'); return; }
      fm.ffPilot = kg ? v / LBKG : v; c.consume(); return;
    }
    c.msg('NO INPUT ALLOWED');
  }
}
