// DO328JET FMS - TAKEOFF 1/2, 2/2 and LANDING 1/2, 2/2 (FMZ-2000 POM A28-1146-133 p. 5-35..5-38 figs 5-28..5-30, p. 5-45..5-47 figs
// 5-35..5-37), from PERF INDEX 1/2 2R / 4R.  'The FMS computes head/tail and crosswind components as well as density altitude for
// takeoff / landing.'  Not FULL PERF pages (the POM does not tie them to it, unlike CLIMB / CRUISE / DESCENT).
//   The third page (TAKEOFF 3/3 V1 / VR / V2, LANDING 3/3 VAPP / VREF) is 'displayed if VSPEEDS have been configured'; on the 328JET the
//   speeds are set on the EICAS REF DATA menu and drive the PFD bugs from there, so the FMS has no VSPEED labels configured and the
//   pages are 1/2 and 2/2.
//   v1.34: titles entered on MAINTENANCE > SETUP > VSPD LABELS (T.O. / LDG VSPEED LABELS, core/Setup.ts) make the pages 1/3..3/3 (fig
//   5-30 / 5-37): each titled slot (1L 1R 2L 2R 3L 3R) shows its title (small) and the entered speed large in the slot's bug colour
//   ('---' until entered; CAS entry 75-450 kt as sec. 10 'Speed'; *DELETE* removes).  TAKEOFF speeds are cancelled at 1500 ft AGL and
//   10 kt above the highest VSPEED, LANDING speeds on landing; LANDING 3/3 4L CLEAR removes them all.  CDU only - not sent to the PFD
//   (INFERRED).  TAKEOFF 3/3 4L PERF DATA / 4R CLIMB are FULL PERF pages - blank, as on 1/3 and 2/3.
//   1/2  1L runway + airport (DEPARTURE / ARRIVAL runway; dashes without one; empty-scratchpad select -> the DEPARTURE / ARRIVAL page;
//        entry of the runway heading as a two-digit runway number (29 = 290) or three-digit degrees), 1R magnetic heading and length (ft,
//        data base; entry 2000-16000 ft; box prompts without a runway), 2L OAT (TAKEOFF: sensed SAT; LANDING: box prompts; entry C or /F),
//        2R surface wind (entry dir/speed, magnetic like the runway heading), 3L pressure altitude / barometric setting (computed from the
//        sensed baro and pressure altitudes - the setting in use - and the elevation; entries P ALT, /B SET in inches (decimal) or
//        millibars; *DELETE* -> defaults and units), 3R runway elevation (data base; entry -2000-19999).  4L / 4R: TAKEOFF PERF DATA /
//        CLIMB and LANDING DESCENT are FULL PERF pages - blank; LANDING 4R FLT PLAN.
//   2/2  1L slope (far end minus near end elevation over the length, 0.0%, up / down arrow; entry -2.0-2.0), 1R width (ft) and
//        displaced threshold (ft; TAKEOFF default 0, entry 0-9999), TAKEOFF 2L stopway (ft, entry 0-9999), 2R head / tail and cross
//        wind components (runway heading vs the wind entry), 3L density altitude (pressure altitude + OAT).
// Density altitude: the standard-atmosphere density height - reproduces both figures exactly (1110 ft / +30 C -> 3077, fig 5-29;
// 810 ft / +23 C -> 1926, fig 5-36).  Wind arrows: down = headwind (fig 5-36: runway 299, wind 270/15 -> 13 / 7), up = tailwind.
// Data base values small, pilot entries large (figs 5-28 / 5-35).  Columns measured from the figures.
// [impl] runway overrides (heading, length, elevation, slope, threshold, stopway) are dropped when another runway is selected; the
// default barometric units follow the captain's BARO ring (IN / hPa); stopway = the sim's overrun length beyond the far end (the
// navigation data base stopway); colours: runway data green, atmospheric / vertical cyan, labels white.  The METAR is not used
// (the FMZ-2000 has no such source for these pages).
import { MagVar, OneWayRunway, RunwayUtils } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { MSG, fmtCrs, norm360 } from '../../core/Format';
import { prompt } from './Common';
import { SimData } from './Prog';
import { CV } from './Conv';
import { VSPD_COL } from './Maint';

export interface ToLdgLinks { departure(): Page; arrival(): Page; activeFpl(page?: number): Page }
export type ToLdgKind = 'TO' | 'LDG';
const G = 'g' as const, C = 'c' as const, FT = 0.3048, P0 = 1013.25;

/** pilot entries of one page set (kept while the FMS runs) */
export class ToLdgEnt {
  public rwyKey = '';
  public hdg: number | null = null; public hdgTxt = '';
  public lenFt: number | null = null; public elevFt: number | null = null; public slope: number | null = null;
  public thrFt: number | null = null; public stopFt: number | null = null;
  public oatC: number | null = null; public wind: { dir: number; kt: number } | null = null;
  public palt: number | null = null; public bset: { hpa: number; inch: boolean } | null = null;
  public clearRwy(): void { this.hdg = null; this.hdgTxt = ''; this.lenFt = null; this.elevFt = null; this.slope = null; this.thrFt = null; this.stopFt = null; }
}

/** pressure altitude (ft) of a field at `elevFt` with the setting `hpa` (standard atmosphere) */
export const paltOf = (elevFt: number, hpa: number): number => (1 - Math.pow(hpa / P0 * Math.pow(1 - CV.K * elevFt, CV.N), 1 / CV.N)) / CV.K;
/** the altimeter setting (hPa) that makes the baro-corrected altitude from the pressure altitude */
export const bsetOf = (paltFt: number, baltFt: number): number => P0 * Math.pow((1 - CV.K * paltFt) / (1 - CV.K * baltFt), CV.N);
/** density altitude (ft) from pressure altitude and OAT */
export function densityAlt(paFt: number, oatC: number): number {
  const sigma = Math.pow(1 - CV.K * paFt, CV.N) / ((oatC + 273.15) / 288.15);
  return (1 - Math.pow(sigma, 1 / (CV.N - 1))) / CV.K;
}
const pad4 = (v: number): string => (v < 0 ? '-' : '') + String(Math.abs(Math.round(v))).padStart(4, '0');
const temp = (c: number): string => { const f = c * 1.8 + 32, s = (v: number): string => (v < 0 ? '-' : '+') + Math.abs(Math.round(v)); return `${s(c)}°C/${s(f)}°F`; };

interface Rwy { r: OneWayRunway; apt: string; stopM: number | null }

export class ToLdgPage implements Page {
  public readonly id: string;
  constructor(public readonly kind: ToLdgKind, private readonly e: ToLdgEnt, private readonly sim: SimData, private readonly links: ToLdgLinks, private pg = 1) {
    this.id = kind === 'TO' ? 'TAKEOFF' : 'LANDING';
  }
  /** v1.34: 3 pages once VSPEED titles are configured */
  private count(c: Cdu): number { const s = c.fms.setup; return (this.kind === 'TO' ? s.toConfigured() : s.ldgConfigured()) ? 3 : 2; }
  public next(c: Cdu): void { const n = this.count(c); this.pg = this.pg % n + 1; }
  public prev(c: Cdu): void { const n = this.count(c); this.pg = (this.pg + n - 2) % n + 1; }

  /** the selected runway: DEPARTURE runway / the destination's ARRIVAL runway */
  public rwy(c: Cdu): Rwy | null {
    const f = c.fms;
    type Apt = { icaoStruct: { ident: string }; runways?: unknown[] };
    let r: OneWayRunway | null = null, apt: Apt | null = null;
    try {
      if (this.kind === 'TO') { r = f.depRwy; apt = f.origin as unknown as Apt | null; }
      else if (f.dest && f.arr && f.arr.rwy && (f.dest as unknown as Apt).runways) {
        r = RunwayUtils.matchOneWayRunwayFromDesignation(f.dest as never, f.arr.rwy) || null; apt = f.dest as unknown as Apt;
      }
    } catch (e) { r = null; }
    if (!r || !apt) { return null; }
    // stopway: the overrun beyond the far end (primary runway end -> the secondary end's overrun)
    let stopM: number | null = null;
    const ar = apt.runways && (apt.runways[r.parentRunwayIndex] as { direction: number; primaryOverrunLength?: number; secondaryOverrunLength?: number } | undefined);
    if (ar) {
      const primary = Math.abs(((r.course - ar.direction + 540) % 360) - 180) < 90;
      const v = primary ? ar.secondaryOverrunLength : ar.primaryOverrunLength;
      stopM = typeof v === 'number' && isFinite(v) ? Math.max(0, v) : null;
    }
    return { r, apt: apt.icaoStruct.ident, stopM };
  }
  /** everything the two pages show, entries applied */
  public data(c: Cdu): {
    rw: Rwy | null; ident: string; hdg: number | null; len: number | null; elev: number | null; oat: number | null; bsetHpa: number; inch: boolean;
    palt: number | null; da: number | null; head: number | null; cross: number | null; slope: number | null; width: number | null; thr: number | null; stop: number | null;
  } {
    const e = this.e, rw = this.rwy(c);
    const key = rw ? `${rw.apt}.${rw.r.designation}` : '';
    if (key !== e.rwyKey) { e.rwyKey = key; e.clearRwy(); }
    const r = rw ? rw.r : null;
    let mv = 0; if (r) { try { mv = MagVar.get(r.latitude, r.longitude); } catch (x) { mv = c.fms.host.magvar(); } }
    const hdg = e.hdg !== null ? e.hdg : r ? norm360(r.course - mv) : null;
    const len = e.lenFt !== null ? e.lenFt : r ? r.length / FT : null;
    const elev = e.elevFt !== null ? e.elevFt : r ? r.elevation / FT : null;
    const inch = e.bset ? e.bset.inch : !(this.sim.baroHpa && this.sim.baroHpa());
    const bsetHpa = e.bset ? e.bset.hpa : bsetOf(this.sim.palt(), this.sim.balt());
    const palt = e.palt !== null ? e.palt : elev !== null ? paltOf(elev, bsetHpa) : null;
    const oat = e.oatC !== null ? e.oatC : this.kind === 'TO' ? this.sim.sat() : null;
    const da = palt !== null && oat !== null ? densityAlt(palt, oat) : null;
    let head: number | null = null, cross: number | null = null;
    if (e.wind && hdg !== null) { const a = (e.wind.dir - hdg) * Math.PI / 180; head = e.wind.kt * Math.cos(a); cross = e.wind.kt * Math.sin(a); }
    const slope = e.slope !== null ? e.slope : r && r.length > 0 ? (r.elevationEnd - r.elevation) / r.length * 100 : null;
    const thr = e.thrFt !== null ? e.thrFt : r ? (r.startThresholdLength || 0) / FT : this.kind === 'TO' ? 0 : null;
    const stop = e.stopFt !== null ? e.stopFt : rw && rw.stopM !== null ? rw.stopM / FT : null;
    const ident = e.hdgTxt ? e.hdgTxt : r && rw ? `${RunwayUtils.getRunwayNameString(r.direction, r.runwayDesignator, true)} ${rw.apt}` : '';
    return { rw, ident, hdg, len, elev, oat, bsetHpa, inch, palt, da, head, cross, slope, width: r ? r.width / FT : null, thr, stop };
  }

  public render(g: Grid, c: Cdu): void {
    const e = this.e, d = this.data(c), to = this.kind === 'TO', np = this.count(c);
    if (this.pg > np) { this.pg = 1; }
    g.title(to ? 'TAKEOFF' : 'LANDING', `${this.pg}/${np}`);
    if (this.pg === 3) { this.vspeeds(g, c); return; }
    if (this.pg === 1) {
      g.put(2, 1, '◀RUNWAY'); g.put(2, 12, 'HDG'); g.putR(2, 'LENGTH', {}, 23);
      if (d.ident) { g.put(3, 1, d.ident, { big: !!e.hdgTxt, col: G }); } else { g.put(3, 1, '---'); }
      if (d.hdg !== null) { g.put(3, 12, fmtCrs(d.hdg), { big: e.hdg !== null, col: G }); }
      if (d.len !== null) { g.putR(3, String(Math.round(d.len)), { big: e.lenFt !== null, col: G }); } else { g.putR(3, '□□□□□', { big: true, col: G }); }
      g.put(4, 2, 'OAT<---SURFACE--->WIND');
      if (d.oat !== null) { g.put(5, 1, temp(d.oat), { big: e.oatC !== null, col: C }); } else { g.put(5, 1, '□□□°C/□□□°F', { big: true, col: C }); }
      if (e.wind) { g.putR(5, `${String(Math.round(e.wind.dir) % 360 || 360).padStart(3, '0')}°/${Math.round(e.wind.kt)}`, { big: true, col: C }); }
      else { g.putR(5, '---°/--'); }
      g.put(6, 2, 'P ALT/B SET'); g.putR(6, 'ELEV', {}, 23);
      const bs = d.inch ? (d.bsetHpa / CV.INHG_HPA).toFixed(2) : String(Math.round(d.bsetHpa));
      const pa = d.palt !== null ? pad4(d.palt) : '----';
      g.put(7, 1, pa, d.palt !== null ? { big: e.palt !== null, col: C } : {});
      g.put(7, 1 + pa.length, '/' + bs, { big: !!e.bset, col: C });
      if (d.elev !== null) { g.putR(7, pad4(d.elev), { big: e.elevFt !== null, col: C }); } else { g.putR(7, '□□□□', { big: true, col: C }); }
      if (!to) { prompt(g, 8, 'R', 'FLT PLAN'); }
      return;
    }
    g.put(2, 3, 'SLOPE'); g.put(2, 10, 'WIDTH'); g.putR(2, 'THRSHLD', {}, 23);
    if (d.slope !== null) {
      const s = Math.round(d.slope * 10) / 10;
      g.put(3, 1, `${Math.abs(s).toFixed(1)}%${s > 0 ? '↑' : s < 0 ? '↓' : ''}`, { big: this.e.slope !== null, col: C });
    } else { g.put(3, 1, '□.□%', { big: true, col: C }); }
    if (d.width !== null) { g.putR(3, String(Math.round(d.width)), { col: G }, 13); }
    if (d.thr !== null) { g.putR(3, String(Math.round(d.thr)), { big: this.e.thrFt !== null, col: G }); } else { g.putR(3, '□□□□', { big: true, col: G }); }
    if (to) {
      g.put(4, 3, 'STOPWAY');
      if (d.stop !== null) { g.put(5, 1, String(Math.round(d.stop)), { big: this.e.stopFt !== null, col: G }); } else { g.put(5, 1, '□□□□', { big: true, col: G }); }
    }
    g.put(4, 16, 'WIND -->');
    if (d.head !== null && d.cross !== null) {
      const h = Math.round(d.head);
      g.put(5, 17, `${h >= 0 ? '↓' : '↑'}${Math.abs(h)}`, { col: C }); g.putR(5, String(Math.abs(Math.round(d.cross))), { col: C }, 23);
    } else { g.put(5, 17, '---'); g.putR(5, '--', {}, 23); }
    g.put(6, 3, 'DENSITY ALT');
    if (d.da !== null) { g.putR(7, String(Math.round(d.da)), { col: C }, 5); } else { g.putR(7, '----', {}, 5); }
    if (!to) { prompt(g, 8, 'R', 'FLT PLAN'); }
  }

  /** v1.34 TAKEOFF 3/3 / LANDING 3/3 (figs 5-30 / 5-37) */
  private vspeeds(g: Grid, c: Cdu): void {
    const st = c.fms.setup, to = this.kind === 'TO', lbl = to ? st.toLbl : st.ldgLbl, spd = to ? st.toSpd : st.ldgSpd;
    for (let k = 0; k < 6; k++) {
      if (!lbl[k]) { continue; }
      const L = 2 + 2 * Math.floor(k / 2), v = spd[k], col = VSPD_COL[k];
      if (k % 2 === 0) { g.put(L, 3, lbl[k]); if (v !== null) { g.put(L + 1, 2, String(v), { big: true, col }); } else { g.put(L + 1, 2, '---'); } }
      else { g.putR(L, lbl[k], {}, 22); if (v !== null) { g.putR(L + 1, String(v), { big: true, col }, 23); } else { g.putR(L + 1, '---', {}, 23); } }
    }
    if (!to) { prompt(g, 8, 'L', 'CLEAR'); prompt(g, 8, 'R', 'FLT PLAN'); }
  }
  private vspdLsk(c: Cdu, side: Side, n: number): void {
    const st = c.fms.setup, to = this.kind === 'TO', x = c.entry(), lbl = to ? st.toLbl : st.ldgLbl, spd = to ? st.toSpd : st.ldgSpd;
    if (n === 4) {
      if (x) { c.msg(MSG.NO_INPUT); return; }
      if (!to && side === 'L') { for (let k = 0; k < 6; k++) { spd[k] = null; } }
      if (!to && side === 'R') { c.show(this.links.activeFpl(1)); }
      return;
    }
    const k = (n - 1) * 2 + (side === 'R' ? 1 : 0);
    if (!x) { return; }
    if (!lbl[k]) { c.msg(x === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); return; }
    if (x === 'DELETE') { if (spd[k] === null) { c.msg(MSG.INVALID_DELETE); return; } spd[k] = null; c.consume(); return; }
    if (!/^\d{2,3}$/.test(x) || +x < 75 || +x > 450) { c.msg(MSG.INVALID_ENTRY); return; }
    spd[k] = +x; c.consume();
  }

  public lsk(c: Cdu, side: Side, n: number): void {
    const e = this.e, x = c.entry(), to = this.kind === 'TO';
    if (this.pg === 3) { this.vspdLsk(c, side, n); return; }
    if (n === 4) { if (side === 'R' && !to) { c.show(this.links.activeFpl(1)); } else if (x) { c.msg(MSG.NO_INPUT); } return; }
    if (this.pg === 1 && side === 'L' && n === 1 && !x) { c.show(to ? this.links.departure() : this.links.arrival()); return; }
    if (!x) { return; }
    this.data(c);                                                           // runway change -> overrides dropped first
    const del = x === 'DELETE';
    const undo = (has: boolean, f: () => void): void => { if (!has) { c.msg(MSG.INVALID_DELETE); return; } f(); c.consume(); };
    const bad = (): void => c.msg(MSG.INVALID_ENTRY);
    if (this.pg === 1) {
      if (side === 'L' && n === 1) {
        if (del) { undo(e.hdg !== null, () => { e.hdg = null; e.hdgTxt = ''; }); return; }
        if (/^\d{2}$/.test(x) && +x >= 1 && +x <= 36) { e.hdg = +x * 10; e.hdgTxt = x; c.consume(); return; }
        if (/^\d{3}$/.test(x) && +x <= 360) { e.hdg = +x % 360; e.hdgTxt = x; c.consume(); return; }
        bad(); return;
      }
      if (side === 'R' && n === 1) {
        if (del) { undo(e.lenFt !== null, () => { e.lenFt = null; }); return; }
        if (/^\d{4,5}$/.test(x) && +x >= 2000 && +x <= 16000) { e.lenFt = +x; c.consume(); return; }
        bad(); return;
      }
      if (side === 'L' && n === 2) {
        if (del) { undo(e.oatC !== null, () => { e.oatC = null; }); return; }
        let m = /^(-?\d{1,2})$/.exec(x);
        if (m && +m[1] >= -80 && +m[1] <= 54) { e.oatC = +m[1]; c.consume(); return; }
        m = /^\/(-?\d{1,3})$/.exec(x);
        if (m && +m[1] >= -112 && +m[1] <= 129) { e.oatC = (+m[1] - 32) / 1.8; c.consume(); return; }
        bad(); return;
      }
      if (side === 'R' && n === 2) {
        if (del) { undo(!!e.wind, () => { e.wind = null; }); return; }
        const m = /^(\d{1,3})\/(\d{1,3})$/.exec(x);
        if (m && +m[1] <= 360 && +m[2] <= 250) { e.wind = { dir: +m[1] % 360, kt: +m[2] }; c.consume(); return; }
        bad(); return;
      }
      if (side === 'L' && n === 3) {
        if (del) { undo(e.palt !== null || !!e.bset, () => { e.palt = null; e.bset = null; }); return; }
        const m = /^(-?\d{1,5})?(?:\/(\d{2}\.\d{1,2}|\d{3,4}))?$/.exec(x);
        if (!m || (m[1] === undefined && m[2] === undefined)) { bad(); return; }
        let bs: { hpa: number; inch: boolean } | null = null, pa: number | null = null;
        if (m[2] !== undefined) {
          const v = parseFloat(m[2]);
          if (m[2].indexOf('.') >= 0) { if (v < 16 || v > 32) { bad(); return; } bs = { hpa: v * CV.INHG_HPA, inch: true }; }
          else { if (v < 542 || v > 1083) { bad(); return; } bs = { hpa: v, inch: false }; }
        }
        if (m[1] !== undefined) { pa = +m[1]; if (pa < -1300 || pa > 60000) { bad(); return; } }
        if (bs) { e.bset = bs; } if (pa !== null) { e.palt = pa; }
        c.consume(); return;
      }
      if (side === 'R' && n === 3) {
        if (del) { undo(e.elevFt !== null, () => { e.elevFt = null; }); return; }
        if (/^-?\d{1,5}$/.test(x) && +x >= -2000 && +x <= 19999) { e.elevFt = +x; c.consume(); return; }
        bad(); return;
      }
      c.msg(del ? MSG.INVALID_DELETE : MSG.NO_INPUT); return;
    }
    if (side === 'L' && n === 1) {
      if (del) { undo(e.slope !== null, () => { e.slope = null; }); return; }
      if (/^-?(\d(\.\d)?|\.\d)$/.test(x) && Math.abs(parseFloat(x)) <= 2) { e.slope = parseFloat(x); c.consume(); return; }
      bad(); return;
    }
    if (side === 'R' && n === 1) {
      if (del) { undo(e.thrFt !== null, () => { e.thrFt = null; }); return; }
      if (/^\d{1,4}$/.test(x)) { e.thrFt = +x; c.consume(); return; }
      bad(); return;
    }
    if (to && side === 'L' && n === 2) {
      if (del) { undo(e.stopFt !== null, () => { e.stopFt = null; }); return; }
      if (/^\d{1,4}$/.test(x)) { e.stopFt = +x; c.consume(); return; }
      bad(); return;
    }
    c.msg(del ? MSG.INVALID_DELETE : MSG.NO_INPUT);
  }
}
