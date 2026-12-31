// DO328JET FMS - FLIGHT SUMMARY 1/1 (FMZ-2000 POM A28-1146-133 p. 6-184 / 6-185, fig 6-223), from NAV INDEX 2/2 4R and PROGRESS 2/3,
// 3/3 4R.  Data: core/FltSum.ts (times, distances, averages) and FuelMgt (FUEL USED = FUEL MGT 2/2 total fuel used).
//   1L / 1R  T/O, ENROUTE, LAND - no entry.
//   2L       FUEL USED (aircraft weight units); *DELETE* sets it to zero (it then counts up again; FUEL MGT 2/2 shows the same reset);
//            no pilot entry; inverse video after a cold start in the air.
//   2R       AVG TAS/GS - no entry.   3L / 3R  AIR <--DIST--> GROUND - no entry.   4R  PROGRESS 3.
//   4L SAVE: not shown - 'not displayed if NONE is selected as the flight summary output configuration' (no disk / printer here).
// Columns measured from fig 6-223 (values start in column 2, right-hand values end in column 23, as drawn).
// Before the first take-off the times show dashes; the averages need a minute airborne.  [impl] colours green (navigation page, as
// PROGRESS), labels white.
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { MSG, fmtEte, fmtZulu } from '../../core/Format';
import { prompt } from './Common';

export interface FltSumLinks { progress3(): Page }
const LBKG = 0.45359237;
const G = 'g' as const;

export class FltSumPage implements Page {
  public readonly id = 'FLTSUM';
  constructor(private readonly links: FltSumLinks) { }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, s = f.fltSum, d = s.d, fm = f.fuelMgt, k = f.ext.kg ? LBKG : 1;
    g.title('FLIGHT SUMMARY', '1/1', 5);
    g.put(2, 2, 'T/O'); g.put(2, 9, 'ENROUTE'); g.putR(2, 'LAND', {}, 23);
    const time = (sec: number | null, col: number, right: boolean): void => {
      const t = sec !== null ? fmtZulu(sec).substring(0, 4) : '----', at = right ? 23 - 4 : col;
      g.put(3, at, t, sec !== null ? { big: true, col: G } : {}); g.put(3, at + 4, 'Z', sec !== null ? { col: G } : {});
    };
    time(d.toUtc, 2, false);
    const en = s.enrouteMin(f.host.utcSec());
    if (en !== null) { g.put(3, 10, fmtEte(en), { big: true, col: G }); } else { g.put(3, 10, '--+--'); }
    time(d.ldgUtc, 0, true);
    g.put(4, 2, 'FUEL USED'); g.putR(4, 'AVG TAS/GS', {}, 23);
    g.put(5, 2, String(Math.round(fm.usedTot() * k)), { big: true, col: G, inv: fm.airStart });
    const tas = s.avgTas(), gs = s.avgGs();
    if (tas !== null && gs !== null) { g.putR(5, `${Math.round(tas)}/${Math.round(gs)}`, { big: true, col: G }, 23); } else { g.putR(5, '---/---', {}, 23); }
    g.put(6, 3, 'AIR <--DIST--> GROUND');
    const dist = (nm: number, right: boolean): void => {
      const t = String(Math.round(nm));
      if (right) { g.putR(7, 'NM', { col: G }, 23); g.putR(7, t, { big: true, col: G }, 21); }
      else { g.put(7, 2, t, { big: true, col: G }); g.put(7, 2 + t.length, 'NM', { col: G }); }
    };
    if (d.toUtc !== null) { dist(d.airNm, false); dist(d.gndNm, true); } else { g.put(7, 2, '---'); g.putR(7, '---', {}, 23); }
    prompt(g, 8, 'R', 'PROGRESS 3');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (side === 'R' && n === 4) { c.show(this.links.progress3()); return; }
    const e = c.entry(); if (!e) { return; }
    if (side === 'L' && n === 2 && e === 'DELETE') { c.fms.fuelMgt.resetUsed(); c.consume(); return; }
    c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT);
  }
}
