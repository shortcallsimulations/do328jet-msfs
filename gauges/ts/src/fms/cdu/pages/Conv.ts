// DO328JET FMS - CONVERSION 1/4..4/4 (FMZ-2000 POM A28-1146-133 p. 6-114..6-120, figs 6-150..6-157; entry formats sec. 10), from
// NAV INDEX 2/2 1L.  the author 2026-10-20: missing FMS pages queue (FUEL MGT, CONVERSION, FLT SUM, CROSS PTS, TAKEOFF / LANDING), 'lets keep
// it accurate'.
//   1/4  FT <-> M (+ FL for a metric entry, fig 6-151), LB <-> KG, GAL <-> L.
//   2/4  F <-> C, KTS <-> M/S, NM <-> KM.
//   3/4  WT-VOLUME: LB / KG / GAL / L through the specific weight (3L LB/GAL, 3R KG/L; default 6.667 LB/GAL = 0.799 KG/L, pilot entry
//        1.000-9.999 LB/GAL, kept through shutdown - the FMS data store).
//   4/4  QFE-QNH: elevation 1R (default the destination elevation, the approach runway's once an approach is selected; entry in feet,
//        *DELETE* -> default), QFE 2L/3L/4L and QNH 2R/3R/4R in IN HG / MB-HPA / MM; one entry shows the other units, and with an
//        elevation the other side too (standard atmosphere - reproduces fig 6-157 exactly: QNH 29.92, 1000 ft -> QFE 28.86 / 977 / 733).
// The entered value is large, the computed ones small (figs 6-151 / 6-152 / 6-154 / 6-157).  Columns measured from the figures.
// Factors: the exact SI definitions (1 ft = 0.3048 m, 1 lb = 0.45359237 kg, 1 US gal = 3.785411784 l, 1 NM = 1.852 km, 1 kt =
// 1852/3600 m/s).  NOTE the POM figures were drawn with rounded factors (6000 M -> 19680.0 FT = x3.28, 20000 LB -> 9090.9 KG = /2.2,
// 10000 LB -> 4536.0 KG / 5678.5 L) and fig 6-152 shows 100 F = +38.1 C (37.8) - those digits are not reproduced.
// [impl] colours: values cyan (vertical / atmospheric, table 3-2), labels white; the figures are monochrome.
import { RunwayUtils } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { MSG } from '../../core/Format';
import { Store } from '../../core/Store';

export const CV = {
  FT_M: 0.3048, LB_KG: 0.45359237, GAL_L: 3.785411784, NM_KM: 1.852, KT_MS: 1852 / 3600,
  INHG_HPA: 33.8638866667, MMHG_HPA: 1.33322387415,
  SPWT_DEF: 6.667,                                                     // LB/GAL (fig 6-153)
  /** standard atmosphere (altimeter) constants: p = p0 (1 - K h)^N, h in feet */
  K: 6.8755856e-6, N: 5.2558797,
} as const;
const SPWT_KEY = 'DO328_FMS_SPWT';
const C = 'c' as const;

/** pressure at `elevFt` for the setting `qnh` (any unit): QFE = QNH (1 - K h)^N, and back */
export const qfeOf = (qnh: number, elevFt: number): number => qnh * Math.pow(1 - CV.K * elevFt, CV.N);
export const qnhOf = (qfe: number, elevFt: number): number => qfe / Math.pow(1 - CV.K * elevFt, CV.N);

/** shared state of the CONVERSION pages (kept while the FMS runs; the specific weight in the data store) */
export class ConvState {
  /** page 1/2 rows: the entered value and its side ('L' = English unit, 'R' = metric) */
  public rows: ({ v: number; side: Side } | null)[] = [null, null, null, null, null, null];
  /** page 3: the entered quantity (unit index 0 LB, 1 KG, 2 GAL, 3 L) */
  public wv: { v: number; u: number } | null = null;
  /** page 3: specific weight, LB/GAL */
  public spwt: number;
  /** page 4: the pilot elevation (ft), and the entered setting (hPa) with the side and the unit row it was entered on (2 / 3 / 4) */
  public elevFt: number | null = null;
  public q: { hpa: number; side: Side; row: number } | null = null;
  constructor() {
    const s = parseFloat(Store.get(SPWT_KEY));
    this.spwt = isFinite(s) && s >= 1 && s <= 9.999 ? s : CV.SPWT_DEF;
  }
  public setSpwt(lbGal: number): void { this.spwt = lbGal; Store.set(SPWT_KEY, lbGal.toFixed(3)); }
}

/** entry: digits with an optional tenth ('decimal required for tenths', 'not required if the tenths position is zero') */
function num(e: string, max: number, neg = false): number | null {
  if (!(neg ? /^-?(\d{1,6}(\.\d?)?|\.\d)$/ : /^(\d{1,6}(\.\d?)?|\.\d)$/).test(e)) { return null; }
  const v = parseFloat(e); return isFinite(v) && Math.abs(v) <= max ? v : null;
}
const f1 = (v: number): string => v.toFixed(1);
const sgn = (v: number): string => (v < 0 ? '-' : '+') + Math.abs(v).toFixed(1) + '°';

/** page 1/2 row definitions: label L, label R, L -> R conversion, the inverse, max entry, signed, format */
interface RowDef { l: string; r: string; toR(v: number): number; toL(v: number): number; max: number; neg: boolean; fmt(v: number): string; dash: string }
const ROWS: RowDef[] = [
  { l: 'FT', r: 'M', toR: v => v * CV.FT_M, toL: v => v / CV.FT_M, max: 999999.9, neg: false, fmt: f1, dash: '------.-' },
  { l: 'LB', r: 'KG', toR: v => v * CV.LB_KG, toL: v => v / CV.LB_KG, max: 999999.9, neg: false, fmt: f1, dash: '------.-' },
  { l: 'GAL', r: 'L', toR: v => v * CV.GAL_L, toL: v => v / CV.GAL_L, max: 999999.9, neg: false, fmt: f1, dash: '------.-' },
  { l: 'F', r: 'C', toR: v => (v - 32) / 1.8, toL: v => v * 1.8 + 32, max: 999.9, neg: true, fmt: sgn, dash: '------.-' },
  { l: 'KTS', r: 'M/S', toR: v => v * CV.KT_MS, toL: v => v / CV.KT_MS, max: 999.9, neg: false, fmt: f1, dash: '------.-' },
  { l: 'NM', r: 'KM', toR: v => v * CV.NM_KM, toL: v => v / CV.NM_KM, max: 999999.9, neg: false, fmt: f1, dash: '------.-' },
];

export class ConversionPage implements Page {
  public readonly id = 'CONV';
  constructor(private readonly st: ConvState, private pg = 1) { }
  public next(): void { this.pg = this.pg % 4 + 1; }
  public prev(): void { this.pg = (this.pg + 2) % 4 + 1; }

  /** default elevation (ft): the approach runway's once an approach is selected, else the destination's; null without one */
  public static defElev(c: Cdu): number | null {
    const f = c.fms, d = f.dest as unknown as { altitude?: number; runways?: unknown[] } | null;
    if (!d) { return null; }
    if (f.arr && f.arr.appr >= 0 && f.arr.rwy && d.runways) {
      try {
        const r = RunwayUtils.matchOneWayRunwayFromDesignation(d as never, f.arr.rwy);
        if (r) { return Math.round(r.elevation / CV.FT_M); }
      } catch (e) { /* the airport elevation */ }
    }
    return typeof d.altitude === 'number' ? Math.round(d.altitude / CV.FT_M) : null;
  }

  public render(g: Grid, c: Cdu): void {
    g.title('CONVERSION', `${this.pg}/4`, 8);
    if (this.pg <= 2) { this.unitRows(g); } else if (this.pg === 3) { this.wtVol(g); } else { this.qfeQnh(g, c); }
  }
  private unitRows(g: Grid): void {
    for (let k = 0; k < 3; k++) {
      const i = (this.pg - 1) * 3 + k, d = ROWS[i], e = this.st.rows[i], L = 2 + k * 2;
      g.put(L, 2, d.l); g.putR(L, d.r, {}, 23);
      if (!e) { g.put(L + 1, 1, d.dash); g.putR(L + 1, d.dash); continue; }
      const lv = e.side === 'L' ? e.v : d.toL(e.v), rv = e.side === 'R' ? e.v : d.toR(e.v);
      g.put(L + 1, 1, d.fmt(lv), { big: e.side === 'L', col: C });
      g.putR(L + 1, d.fmt(rv), { big: e.side === 'R', col: C });
      if (i === 0 && e.side === 'R') {                                   // fig 6-151: a metric entry also shows the flight level
        g.put(L, 12, 'FL'); g.put(L + 1, 11, String(Math.round(lv / 100)).padStart(3, '0'), { col: C });
      }
    }
  }
  private wtVol(g: Grid): void {
    const s = this.st, spL = s.spwt * CV.LB_KG / CV.GAL_L;               // KG/L
    g.put(2, 2, 'LB'); g.put(2, 8, 'WT-VOLUME'); g.putR(2, 'KG', {}, 23);
    g.put(4, 2, 'GAL'); g.putR(4, 'L', {}, 23);
    g.put(6, 2, 'LB/GAL <-SP WT->'); g.putR(6, 'KG/L', {}, 23);
    if (s.wv) {
      const lb = [s.wv.v, s.wv.v / CV.LB_KG, s.wv.v * s.spwt, s.wv.v * s.spwt / CV.GAL_L][s.wv.u];
      const v = [lb, lb * CV.LB_KG, lb / s.spwt, lb / s.spwt * CV.GAL_L];
      g.put(3, 1, f1(v[0]), { big: s.wv.u === 0, col: C }); g.putR(3, f1(v[1]), { big: s.wv.u === 1, col: C });
      g.put(5, 1, f1(v[2]), { big: s.wv.u === 2, col: C }); g.putR(5, f1(v[3]), { big: s.wv.u === 3, col: C });
    } else { g.put(3, 1, '-----.-'); g.putR(3, '----.-'); g.put(5, 1, '----.-'); g.putR(5, '----.-'); }
    const ent = s.spwt !== CV.SPWT_DEF;
    g.put(7, 1, s.spwt.toFixed(3), { big: ent, col: C }); g.putR(7, spL.toFixed(3), { big: ent, col: C });
  }
  private qfeQnh(g: Grid, c: Cdu): void {
    const s = this.st, def = ConversionPage.defElev(c), el = s.elevFt !== null ? s.elevFt : def;
    g.put(2, 9, 'QFE-QNH'); g.putR(2, 'ELEV', {}, 23);
    if (el !== null) { g.putR(3, String(el), { big: s.elevFt !== null, col: C }); } else { g.putR(3, '----'); }
    g.put(4, 2, 'QFE'); g.putR(4, 'QNH', {}, 23);
    g.put(5, 7, '<--IN HG-->'); g.put(7, 7, '<--MB/HPA->'); g.put(8, 7, '<----MM--->');
    const q = s.q;
    let qfe: number | null = null, qnh: number | null = null;
    if (q) {
      if (q.side === 'L') { qfe = q.hpa; qnh = el !== null ? qnhOf(q.hpa, el) : null; } else { qnh = q.hpa; qfe = el !== null ? qfeOf(q.hpa, el) : null; }
    }
    const put = (side: Side, hpa: number | null): void => {
      const big = (row: number): boolean => !!q && q.side === side && q.row === row;
      const at = (L: number, t: string, b: boolean): void => {
        if (side === 'L') { g.put(L, 1, t, hpa === null ? {} : { big: b, col: C }); } else { g.putR(L, t, hpa === null ? {} : { big: b, col: C }); }
      };
      if (hpa === null) { at(5, '--.--', false); at(7, side === 'L' ? '---' : '----', false); at(8, '---', false); return; }
      at(5, (hpa / CV.INHG_HPA).toFixed(2), big(2)); at(7, String(Math.round(hpa)), big(3)); at(8, String(Math.round(hpa / CV.MMHG_HPA)), big(4));
    };
    put('L', qfe); put('R', qnh);
  }

  public lsk(c: Cdu, side: Side, n: number): void {
    const e = c.entry(), s = this.st;
    if (!e) { return; }
    if (this.pg <= 2) {
      if (n > 3) { c.msg(MSG.NO_INPUT); return; }
      const i = (this.pg - 1) * 3 + n - 1, d = ROWS[i];
      if (e === 'DELETE') { if (!s.rows[i]) { c.msg(MSG.INVALID_DELETE); return; } s.rows[i] = null; c.consume(); return; }
      const v = num(e, d.max, d.neg); if (v === null) { c.msg(MSG.INVALID_ENTRY); return; }
      s.rows[i] = { v, side }; c.consume(); return;
    }
    if (this.pg === 3) {
      if (n === 1 || n === 2) {
        if (e === 'DELETE') { if (!s.wv) { c.msg(MSG.INVALID_DELETE); return; } s.wv = null; c.consume(); return; }
        const v = num(e, 999999.9); if (v === null) { c.msg(MSG.INVALID_ENTRY); return; }
        s.wv = { v, u: n === 1 ? (side === 'L' ? 0 : 1) : (side === 'L' ? 2 : 3) }; c.consume(); return;
      }
      if (n === 3) {
        // specific weight: 1.000-9.999 LB/GAL (.1198-1.1982 KG/L) in 0.001 steps; *DELETE* -> the default  [impl]
        if (e === 'DELETE') { if (s.spwt === CV.SPWT_DEF) { c.msg(MSG.INVALID_DELETE); return; } s.setSpwt(CV.SPWT_DEF); c.consume(); return; }
        if (!/^(\d(\.\d{0,3})?|\.\d{1,4})$/.test(e)) { c.msg(MSG.INVALID_ENTRY); return; }
        const v = parseFloat(e), lbGal = side === 'L' ? v : v * CV.GAL_L / CV.LB_KG;
        if (!(lbGal >= 0.9995 && lbGal <= 9.9995)) { c.msg(MSG.INVALID_ENTRY); return; }
        s.setSpwt(Math.round(lbGal * 1000) / 1000); c.consume(); return;
      }
      c.msg(MSG.NO_INPUT); return;
    }
    // 4/4
    if (n === 1) {
      if (side === 'L') { c.msg(MSG.NO_INPUT); return; }
      if (e === 'DELETE') { if (s.elevFt === null) { c.msg(MSG.INVALID_DELETE); return; } s.elevFt = null; c.consume(); return; }
      // elevation: the altitude entry format in feet (-1300 to 60000; a flight level is not an elevation)
      if (!/^-?\d{1,5}$/.test(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const v = parseInt(e, 10); if (v < -1300 || v > 60000) { c.msg(MSG.INVALID_ENTRY); return; }
      s.elevFt = v; c.consume(); return;
    }
    if (e === 'DELETE') { if (!s.q) { c.msg(MSG.INVALID_DELETE); return; } s.q = null; c.consume(); return; }
    // QFE / QNH: 16.00-32.00 IN HG, 542-1084 MB, 407-813 MM ('a decimal is not required if all zeros follow the decimal point')
    let hpa: number | null = null;
    if (n === 2 && /^\d{2}(\.\d{0,2})?$/.test(e)) { const v = parseFloat(e); if (v >= 16 && v <= 32) { hpa = v * CV.INHG_HPA; } }
    if (n === 3 && /^\d{3,4}(\.0*)?$/.test(e)) { const v = parseFloat(e); if (v >= 542 && v <= 1084) { hpa = v; } }
    if (n === 4 && /^\d{3}(\.0*)?$/.test(e)) { const v = parseFloat(e); if (v >= 407 && v <= 813) { hpa = v * CV.MMHG_HPA; } }
    if (hpa === null) { c.msg(MSG.INVALID_ENTRY); return; }
    s.q = { hpa, side, row: n }; c.consume();
  }
}
