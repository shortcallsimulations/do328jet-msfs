// DO328JET FMS - CROSSING POINTS (FMZ-2000 POM A28-1146-133 p. 6-171..6-177, figs 6-208..6-212), from NAV INDEX 2/2 3R.
//   CROSSING POINTS 1/1 (index): 1L PPOS DIR, 1R LAT/LON, 2L CROSS RADIAL, 2R PT ABEAM.  3L EQ TIME PT / 3R PT NO RTN are FULL PERF only
//   ('This option is only available when operating in FULL PERF mode') - not shown (basic perf, as the other FULL PERF prompts).
//   A scratchpad entry with the index key opens the page with that entry (POM 6-172: 'enter DEN into the scratchpad and press line
//   select 1L'); without one the page opens empty.
//   PPOS DIRECT  1L waypoint, 1R RAD/DIS FR (radial / distance from the waypoint to the aircraft), 2L DIRECT TO.
//   POINT ABEAM  1L waypoint, 1R the abeam point as radial / distance from the waypoint, 2L its definition (P/B/D).  The point along the
//                flight plan ahead where the aircraft passes abeam the waypoint (perpendicular foot, the closest one).
//   CROSS RADIAL 1L waypoint, 1R radial (0.0-360.0), 2L definition 'DEN/180.0/117' with 'AT 117NM' above it - the first point along the
//                flight plan ahead where it crosses the radial.
//   CROSS LAT/LON 1L latitude or 1R longitude (entered large, the computed coordinate small), 2L the point - the closest crossing of
//                the flight plan ahead ('If more than one intersection with the flight plan exists, the closest one is displayed').
//   Lines 3: CRS / DIST / ETE / FUEL flying direct from the present position (magnetic course, current ground speed, FMS fuel and fuel
//   flow as PROGRESS: thousands, one decimal).  4L CROSS PTS.  2L line-selects the definition to the scratchpad (a temporary waypoint).
//   No crossing: NO CROSSING POINT FOUND in the scratchpad.
// Flight plan ahead = present position -> the active leg's fix -> the following fixes (to the destination; the missed approach once
// active), straight great-circle segments between the fixes (turns not modelled), broken at a discontinuity.  [impl]
// Radials are magnetic with the aircraft's variation, as P/B/D entries on the flight plan pages (Fpl.ts), so a line-selected definition
// gives back the same point.  [impl] colours: green (lateral), labels white; box prompts before an entry.
import { Facility } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { Fms, bearingTrue, gcNm } from '../../core/Fms';
import { MSG, fmtCrs, fmtEte, fmtLat, fmtLon, norm360, parseLat, parseLon } from '../../core/Format';
import { prompt, resolveIdent } from './Common';
import { SimData } from './Prog';

export const MSG_NO_XPT = 'NO CROSSING POINT FOUND';
export interface CrossLinks { crossPts(): Page }
export type CrossKind = 'PPOS' | 'ABEAM' | 'RADIAL' | 'LATLON';
type LL = { lat: number; lon: number };
type V3 = [number, number, number];
const G = 'g' as const, R = Math.PI / 180;

// ---------------------------------------------------------------------------------------------------------------- geometry
const v3 = (p: LL): V3 => [Math.cos(p.lat * R) * Math.cos(p.lon * R), Math.cos(p.lat * R) * Math.sin(p.lon * R), Math.sin(p.lat * R)];
const ll = (v: V3): LL => ({ lat: Math.asin(Math.max(-1, Math.min(1, v[2]))) / R, lon: Math.atan2(v[1], v[0]) / R });
const dot = (a: V3, b: V3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const nrm = (a: V3): V3 => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const ang = (a: V3, b: V3): number => Math.atan2(Math.hypot(...cross(a, b)), dot(a, b));
/** point at fraction t of the great-circle segment a -> b */
const slerp = (a: V3, b: V3, t: number): V3 => {
  const w = ang(a, b); if (w < 1e-12) { return a; }
  const s = Math.sin(w), ka = Math.sin((1 - t) * w) / s, kb = Math.sin(t * w) / s;
  return [ka * a[0] + kb * b[0], ka * a[1] + kb * b[1], ka * a[2] + kb * b[2]];
};
const onSeg = (a: V3, b: V3, x: V3): boolean => ang(a, x) + ang(x, b) - ang(a, b) < 1e-9;

/** the flight plan ahead as great-circle segments (present position first) */
export function planAhead(f: Fms): [LL, LL][] {
  const p = f.plan, pos = f.host.pos(), out: [LL, LL][] = [];
  if (!isFinite(pos.lat) || p.length < 2) { return out; }
  const last = f.missedActive ? p.length - 1 : f.lastPrimaryIndex();
  let prev: LL | null = { lat: pos.lat, lon: pos.lon };
  for (let i = Math.max(1, p.activeLateralLeg); i <= last && i < p.length; i++) {
    const l = p.getLeg(i);
    if (Fms.isDisc(l)) { prev = null; continue; }
    const c = l.calculated; if (!c || c.endLat === undefined || c.endLon === undefined) { continue; }
    const pt = { lat: c.endLat, lon: c.endLon };
    if (prev && gcNm(prev.lat, prev.lon, pt.lat, pt.lon) > 0.01) { out.push([prev, pt]); }
    prev = pt;
  }
  return out;
}
/** point abeam w: the closest perpendicular foot on the segments (null when none falls inside a segment) */
export function abeamPoint(segs: [LL, LL][], w: LL): LL | null {
  const W = v3(w); let best: V3 | null = null, bd = Infinity;
  for (const [a, b] of segs) {
    const A = v3(a), B = v3(b), n = nrm(cross(A, B)), s = dot(W, n);
    const F = nrm([W[0] - s * n[0], W[1] - s * n[1], W[2] - s * n[2]]);
    if (!onSeg(A, B, F)) { continue; }
    const d = ang(W, F); if (d < bd) { bd = d; best = F; }
  }
  return best ? ll(best) : null;
}
/** first crossing of the radial (true bearing) from w along the segments */
export function radialPoint(segs: [LL, LL][], w: LL, brgT: number): LL | null {
  const W = v3(w), e: V3 = [-Math.sin(w.lon * R), Math.cos(w.lon * R), 0];
  const nth: V3 = [-Math.sin(w.lat * R) * Math.cos(w.lon * R), -Math.sin(w.lat * R) * Math.sin(w.lon * R), Math.cos(w.lat * R)];
  const D: V3 = [e[0] * Math.sin(brgT * R) + nth[0] * Math.cos(brgT * R), e[1] * Math.sin(brgT * R) + nth[1] * Math.cos(brgT * R),
    e[2] * Math.sin(brgT * R) + nth[2] * Math.cos(brgT * R)];
  const nr = nrm(cross(W, D));
  for (const [a, b] of segs) {
    const A = v3(a), B = v3(b), m = cross(cross(A, B), nr);
    if (Math.hypot(...m) < 1e-12) { continue; }                          // segment along the radial
    const cand = [nrm(m), nrm([-m[0], -m[1], -m[2]])].filter(x => onSeg(A, B, x) && dot(x, D) > 0 && ang(W, x) > 1e-7)
      .sort((x, y) => ang(A, x) - ang(A, y));
    if (cand.length) { return ll(cand[0]); }
  }
  return null;
}
/** crossings of a parallel (lat) or meridian (lon) along the segments; the one closest to `from` */
export function latLonPoint(segs: [LL, LL][], lat: number | null, lon: number | null, from: LL): LL | null {
  const fn = (p: LL): number => lat !== null ? p.lat - lat : ((p.lon - (lon as number) + 540) % 360) - 180;
  const found: LL[] = [];
  for (const [a, b] of segs) {
    const A = v3(a), B = v3(b), N = Math.max(8, Math.ceil(ang(A, B) / R * 4));   // ~0.25 deg samples
    let t0 = 0, p0 = ll(A), f0 = fn(p0);
    for (let k = 1; k <= N; k++) {
      const t1 = k / N, p1 = ll(slerp(A, B, t1)), f1 = fn(p1);
      if (f0 === 0) { found.push(p0); }
      else if (f0 * f1 < 0 && Math.abs(f1 - f0) < 90) {
        let lo = t0, hi = t1, flo = f0;
        for (let it = 0; it < 50; it++) { const m = (lo + hi) / 2, fm = fn(ll(slerp(A, B, m))); if (fm * flo <= 0) { hi = m; } else { lo = m; flo = fm; } }
        found.push(ll(slerp(A, B, (lo + hi) / 2)));
      }
      t0 = t1; p0 = p1; f0 = f1;
    }
    if (f0 === 0) { found.push(p0); }
  }
  if (!found.length) { return null; }
  found.sort((x, y) => gcNm(from.lat, from.lon, x.lat, x.lon) - gcNm(from.lat, from.lon, y.lat, y.lon));
  const p = found[0];
  return lat !== null ? { lat, lon: p.lon } : { lat: p.lat, lon: lon as number };
}

// ---------------------------------------------------------------------------------------------------------------- formats
const p3 = (d: number): string => String(Math.round(norm360(d)) % 360).padStart(3, '0');
const dstr = (nm: number): string => nm < 99.95 ? nm.toFixed(1) : String(Math.round(nm));
/** lat/lon in the entry format (N3324.9W10000.0) for the scratchpad */
export function llEntry(p: LL): string {
  const part = (v: number, w: number, pos: string, neg: string): string => {
    const a = Math.abs(v); let d = Math.floor(a), m = Math.round((a - d) * 600) / 10; if (m >= 60) { m = 0; d++; }
    return (v >= 0 ? pos : neg) + String(d).padStart(w, '0') + m.toFixed(1).padStart(4, '0');
  };
  return part(p.lat, 2, 'N', 'S') + part(p.lon, 3, 'E', 'W');
}

// ---------------------------------------------------------------------------------------------------------------- pages
export class CrossIndexPage implements Page {
  public readonly id = 'CROSSIDX';
  constructor(private readonly sim: SimData, private readonly links: CrossLinks) { }
  public render(g: Grid): void {
    g.title('CROSSING POINTS', '1/1');
    prompt(g, 2, 'L', 'PPOS DIR', 'g'); prompt(g, 2, 'R', 'LAT/LON', 'g');
    prompt(g, 4, 'L', 'CROSS RADIAL', 'g'); prompt(g, 4, 'R', 'PT ABEAM', 'g');
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    const kind: CrossKind | null = n === 1 ? (side === 'L' ? 'PPOS' : 'LATLON') : n === 2 ? (side === 'L' ? 'RADIAL' : 'ABEAM') : null;
    if (!kind) { if (c.entry()) { c.msg(MSG.NO_INPUT); } return; }
    const p = new CrossPage(kind, this.sim, this.links); c.show(p);
    const e = c.entry();
    if (e && e !== 'DELETE') { return p.lsk(c, kind === 'LATLON' && /^[EW]/.test(e) ? 'R' : 'L', 1); }
  }
}

const TITLE: Record<CrossKind, string> = { PPOS: 'PPOS DIRECT', ABEAM: 'POINT ABEAM', RADIAL: 'CROSS RADIAL', LATLON: 'CROSS LAT/LON' };

export class CrossPage implements Page {
  public readonly id = 'CROSS';
  public wpt: { ident: string; lat: number; lon: number } | null = null;
  public radial: number | null = null;                                  // magnetic, entered
  public lat: number | null = null; public lon: number | null = null;   // the entered coordinate (the other one null)
  private noneShown = '';
  constructor(public readonly kind: CrossKind, private readonly sim: SimData, private readonly links: CrossLinks) { }

  /** the computed point (null: no entry yet or no crossing) */
  public point(c: Cdu): LL | null {
    const f = c.fms;
    if (this.kind === 'PPOS') { return this.wpt; }
    if (this.kind === 'ABEAM') { return this.wpt ? abeamPoint(planAhead(f), this.wpt) : null; }
    if (this.kind === 'RADIAL') { return this.wpt && this.radial !== null ? radialPoint(planAhead(f), this.wpt, norm360(this.radial + f.host.magvar())) : null; }
    if (this.lat === null && this.lon === null) { return null; }
    const pos = f.host.pos();
    return latLonPoint(planAhead(f), this.lat, this.lon, pos);
  }
  private ready(): boolean {
    return this.kind === 'LATLON' ? this.lat !== null || this.lon !== null : !!this.wpt && (this.kind !== 'RADIAL' || this.radial !== null);
  }
  /** the 2L definition (scratchpad format) */
  public def(c: Cdu, x: LL): string {
    const f = c.fms, w = this.wpt;
    if (this.kind === 'PPOS') { return w ? w.ident : ''; }
    if (this.kind === 'LATLON') { return llEntry(x); }
    if (!w) { return ''; }
    const d = dstr(gcNm(w.lat, w.lon, x.lat, x.lon));
    if (this.kind === 'RADIAL') { return `${w.ident}/${(this.radial as number).toFixed(1).padStart(5, '0')}/${d}`; }
    return `${w.ident}/${p3(f.trueToMag(bearingTrue(w.lat, w.lon, x.lat, x.lon)))}/${d}`;
  }

  public render(g: Grid, c: Cdu): void {
    const f = c.fms, w = this.wpt, k = this.kind;
    g.title(TITLE[k], '1/1');
    const x = this.point(c);
    if (this.ready() && !x && this.noneShown !== this.key()) { this.noneShown = this.key(); c.msg(MSG_NO_XPT); }
    // line 1
    if (k === 'LATLON') {
      g.put(2, 2, 'LAT'); g.putR(2, 'LON', {}, 23);
      if (this.lat !== null) { g.put(3, 1, fmtLat(this.lat), { big: true, col: G }); }
      else if (x) { g.put(3, 1, fmtLat(x.lat), { col: G }); } else { g.put(3, 1, '□□□°□□.□', { big: true, col: G }); }
      if (this.lon !== null) { g.putR(3, fmtLon(this.lon), { big: true, col: G }); }
      else if (x) { g.putR(3, fmtLon(x.lon), { col: G }); } else { g.putR(3, '□□□□°□□.□', { big: true, col: G }); }
    } else {
      g.put(2, 2, 'WAYPOINT');
      g.put(3, 1, w ? w.ident : '□□□□□', { big: true, col: G });
      if (k === 'PPOS') {
        g.putR(2, 'RAD/DIS FR', {}, 22);
        const pos = f.host.pos();
        if (w && isFinite(pos.lat)) {
          g.putR(3, `${p3(f.trueToMag(bearingTrue(w.lat, w.lon, pos.lat, pos.lon)))}/${dstr(gcNm(w.lat, w.lon, pos.lat, pos.lon))}`, { big: true, col: G }, 23);
        }
      } else if (k === 'ABEAM') {
        g.putR(2, 'PT ABEAM', {}, 22);
        if (w && x) { g.putR(3, this.def(c, x).substring(w.ident.length + 1), { big: true, col: G }, 23); }
      } else {
        g.put(2, 12, 'CROSS'); g.put(3, 12, 'RADIAL');
        g.putR(3, this.radial !== null ? this.radial.toFixed(1).padStart(5, '0') : '□□□.□', { big: true, col: G });
      }
    }
    // line 2: the definition
    g.put(4, 2, 'DIRECT TO');
    if (k === 'RADIAL') { g.put(4, 13, 'AT'); }
    if (x) {
      g.put(5, 1, k === 'LATLON' ? `${fmtLat(x.lat)} ${fmtLon(x.lon)}` : this.def(c, x), { big: true, col: G });
      if (k === 'RADIAL' && w) { g.putR(4, `${dstr(gcNm(w.lat, w.lon, x.lat, x.lon))}NM`, { col: G }, 23); }
      // line 3: direct from the present position
      const pos = f.host.pos();
      if (isFinite(pos.lat)) {
        g.put(6, 3, 'CRS'); g.put(6, 8, 'DIST'); g.put(6, 14, 'ETE'); g.put(6, 19, 'FUEL');
        const d = gcNm(pos.lat, pos.lon, x.lat, x.lon), gs = Math.max(f.host.gs(), 60);
        g.put(7, 2, fmtCrs(f.trueToMag(bearingTrue(pos.lat, pos.lon, x.lat, x.lon))), { big: true, col: G });
        g.putR(7, dstr(d), { big: true, col: G }, 11);
        g.put(7, 13, fmtEte(d / gs * 60), { big: true, col: G });
        g.putR(7, this.fuelAt(c, d, gs), { big: true, col: G }, 23);
      }
    }
    prompt(g, 8, 'L', 'CROSS PTS');
  }
  private key(): string { return `${this.wpt ? this.wpt.ident : ''}|${this.radial}|${this.lat}|${this.lon}`; }
  /** fuel remaining at the point flying direct (thousands of lb / kg, one decimal - PROGRESS) */
  private fuelAt(c: Cdu, nm: number, gs: number): string {
    const fm = c.fms.fuelMgt, fq = fm.fuelLb(), on = fq !== null;
    const ff = on ? fm.ffLbh() : this.sim.ffLbh(), q = on ? (fq as number) : this.sim.fuelLb();
    const k = c.fms.ext.kg ? 0.45359237 : 1;
    return (Math.max(0, q - (ff > 0 ? ff * nm / gs : 0)) * k / 1000).toFixed(1);
  }

  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    const e = c.entry(), k = this.kind;
    if (n === 4) { if (side === 'L') { c.show(this.links.crossPts()); } return; }
    if (!e) {
      if (n === 2 && side === 'L') { const x = this.point(c); if (x) { c.setSp(this.def(c, x)); } }
      return;
    }
    if (n === 1 && side === 'L' && k !== 'LATLON') {
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      if (!/^[A-Z0-9]{1,5}$/.test(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const cu = c.fms.custom, pw = cu ? cu.wpt(e) : null;
      if (pw) { this.wpt = { ident: pw.ident, lat: pw.lat, lon: pw.lon }; c.consume(); return; }
      c.consume();
      return resolveIdent(c, e, (fac: Facility) => { this.wpt = { ident: fac.icaoStruct.ident, lat: fac.lat, lon: fac.lon }; this.noneShown = ''; });
    }
    if (n === 1 && side === 'R' && k === 'RADIAL') {
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      // radial: 0.0-360 in 0.1 (sec. 10 'Radial')
      if (!/^\d{1,3}(\.\d)?$/.test(e) || parseFloat(e) > 360) { c.msg(MSG.INVALID_ENTRY); return; }
      this.radial = parseFloat(e); this.noneShown = ''; c.consume(); return;
    }
    if (n === 1 && k === 'LATLON') {
      if (e === 'DELETE') { c.msg(MSG.INVALID_DELETE); return; }
      const v = side === 'L' ? parseLat(e) : parseLon(e);
      if (v === null) { c.msg(MSG.INVALID_ENTRY); return; }
      if (side === 'L') { this.lat = v; this.lon = null; } else { this.lon = v; this.lat = null; }
      this.noneShown = ''; c.consume(); return;
    }
    c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT);
  }
}
