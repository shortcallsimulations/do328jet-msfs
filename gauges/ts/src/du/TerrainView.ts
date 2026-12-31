// DO328JET v1.99TD - EGPWS terrain picture on the MFD, drawn by the MFD itself (shared/TerrDefs.ts has the sources and what is INFERRED).
// Replaces the v0.34 Bing picture for TERR (du/WxView.tsx keeps its TERR branch only as the fallback below).
//   - terrain: a north-up GRID_N x GRID_N elevation grid (80 x 80, +-1.25 x range) from the sim's terrain profile service (JS_LISTENER_PROFILE_CUT
//     GET_WORLD_ELEVATIONS_PATH - the same call as the look-ahead, systems/AuralLogic.ts), one path per grid row; refetched on a range change,
//     after 15 % of the range flown or after 90 s (outside the grid = black, a grid point without data = magenta).
//   - painted by a centre-out sweep to both sides (TerrSweep, 45 deg/s) into a canvas ImageData; between passes the picture holds (radar video);
//     the bands use the reference altitude / gear / alert at the moment the sweep passes.
//   - erased (black) and repainted from the nose when TERR comes on and on every range change (TMJ 34 17.7); a new caution / warning (or its
//     end) restarts the sweep at the nose without erasing, so the threat area is painted first (INFERRED).
//   - fallback: when the terrain service never answers (15 s or 3 failed grids before the first good one) update() returns false and the
//     MFD shows the old Bing picture; retried every 30 s.
import { GRID_EXT, GRID_MOVE, GRID_N, PaintIn, PicGeom, TerrGrid, TerrPainter, TerrSweep, gridElev, gridRowPath, lookRtc, refAlt, rowToFt } from '../shared/TerrDefs';

declare const RegisterViewListener: ((name: string, cb?: () => void) => { call(fn: string, ...a: unknown[]): Promise<unknown> }) | undefined;
declare const LatLong: (new (lat: number, lon: number) => unknown) | undefined;
type Listener = { call(fn: string, ...a: unknown[]): Promise<unknown> };
let listenerP: Promise<Listener> | null = null;
const timeout = <T>(p: Promise<T>, ms: number): Promise<T | null> => Promise.race([p, new Promise<null>(r => setTimeout(() => r(null), ms))]);
/** one terrain profile (elevations in metres, evenly spaced from the first to the last point) - null on no answer */
export async function simProfile(pts: { lat: number; lon: number }[], n: number): Promise<number[] | null> {
  if (typeof RegisterViewListener === 'undefined' || typeof LatLong === 'undefined') { return null; }
  if (!listenerP) { listenerP = new Promise(res => { const l = RegisterViewListener!('JS_LISTENER_PROFILE_CUT', () => res(l)); }); }
  const l = await timeout(listenerP, 4000); if (!l) { return null; }
  const r = await timeout(l.call('GET_WORLD_ELEVATIONS_PATH', pts.map(p => new LatLong!(p.lat, p.lon)), n), 4000) as { elevations?: number[] } | null;
  return r && Array.isArray(r.elevations) && r.elevations.length ? r.elevations : null;
}
export type ProfileFn = (pts: { lat: number; lon: number }[], n: number) => Promise<number[] | null>;

export interface TerrState {
  rangeNm: number; lat: number; lon: number; hdgTrue: number; trkTrue: number;
  altFt: number; vsFpm: number; gsKt: number; gearDown: boolean; alert: number;
  /** DataStore DO328_GPWS_APTS airports (FMS gauge), may be empty */
  apts: { lat: number; lon: number; elevFt: number; rwys: { lat: number; lon: number }[] }[];
}
const D2R = Math.PI / 180;
const wrap180 = (a: number): number => ((a % 360) + 540) % 360 - 180;

export class TerrainView {
  public readonly painter: TerrPainter;
  public readonly sweep = new TerrSweep();
  public grid: TerrGrid | null = null;
  private readonly canvas: HTMLCanvasElement | null = null;
  private readonly ctx: CanvasRenderingContext2D | null = null;
  private img: ImageData | null = null;
  private shown = false; private rng = -1; private alertWas = 0;
  private fetching = false; private fails = 0; private okEver = false; private firstReq = 0; private retryAt = 0;
  public fallback = false;
  public stats = { grids: 0, rowsBad: 0, puts: 0 };

  constructor(parent: HTMLElement | null, g: PicGeom, private readonly profile: ProfileFn = simProfile) {
    this.painter = new TerrPainter(g);
    if (!parent) { this.painter.erase(); return; }
    try {
      const c = document.createElement('canvas'); c.width = this.painter.w; c.height = this.painter.h;
      const s = c.style; s.position = 'absolute'; s.left = `${this.painter.x0}px`; s.top = `${this.painter.y0}px`;
      s.width = `${this.painter.w}px`; s.height = `${this.painter.h}px`; s.display = 'none';
      const x = c.getContext('2d');
      if (x) {
        this.img = x.createImageData(this.painter.w, this.painter.h); this.painter.useBuffer(this.img.data);
        parent.appendChild(c); this.canvas = c; this.ctx = x;
      }
    } catch (e) { console.error('[DO328 TERR] canvas', e); }
    this.painter.erase();
  }

  /** on = TERR shown on this MFD; false when the picture cannot be drawn (fallback to the Bing picture) */
  public update(now: number, on: boolean, st: TerrState): boolean {
    if (!on) {
      if (this.shown) { this.shown = false; this.sweep.stop(); if (this.canvas) { this.canvas.style.display = 'none'; } }
      return true;
    }
    // terrain grid for this range around the aircraft
    const g = this.grid, moved = g ? Math.hypot((st.lat - g.lat0) * 60, wrap180(st.lon - g.lon0) * 60 * Math.cos(g.lat0 * D2R)) : 0;
    const need = !g || g.rangeNm !== st.rangeNm || moved > GRID_MOVE * st.rangeNm || now - g.t > 90000;
    if (need && !this.fetching && now >= this.retryAt) {
      if (!this.firstReq) { this.firstReq = now; }
      void this.fetch(st.lat, st.lon, st.rangeNm, now);
    }
    if (!this.okEver && (this.fails >= 3 || (this.firstReq && now - this.firstReq > 15000))) {
      if (!this.fallback) { console.warn('[DO328 TERR] no terrain profile service - Bing picture'); }
      this.fallback = true;
    }
    if (this.fallback) { if (this.canvas) { this.canvas.style.display = 'none'; } this.shown = false; return false; }
    // erase + repaint from the nose: TERR on, range change
    if (!this.shown || st.rangeNm !== this.rng) {
      this.shown = true; this.rng = st.rangeNm; this.sweep.stop(); this.painter.erase();
      if (this.canvas) { this.canvas.style.display = 'block'; }
    }
    const gg = this.grid;
    if (!this.sweep.running && gg && gg.rangeNm === st.rangeNm) { this.sweep.start(now); this.alertWas = st.alert; }
    const lvl = (a: number): number => a >= 3 ? 3 : a >= 2 ? 2 : 0;
    if (this.sweep.running && lvl(st.alert) !== lvl(this.alertWas)) { this.sweep.start(now); }
    this.alertWas = st.alert;
    if (this.sweep.running && gg) {
      const [b0, b1] = this.sweep.advance(now);
      if (b1 > b0) { this.painter.paint(b0, b1, this.paintIn(st, gg)); }
    }
    this.flush();
    return true;
  }

  private paintIn(st: TerrState, g: TerrGrid): PaintIn {
    const cl = Math.cos(g.lat0 * D2R), offN = (st.lat - g.lat0) * 60, offE = wrap180(st.lon - g.lon0) * 60 * cl;
    const ce = Math.cos(st.lat * D2R);
    let dApt = 99, aptElev = NaN;
    const rwys: { e: number; n: number; elevFt: number }[] = [];
    for (const a of st.apts) {
      const e = wrap180(a.lon - st.lon) * 60 * ce, n = (a.lat - st.lat) * 60, d = Math.hypot(e, n);
      if (d < dApt) { dApt = d; aptElev = a.elevFt; }
      for (const r of a.rwys) { rwys.push({ e: wrap180(r.lon - st.lon) * 60 * ce, n: (r.lat - st.lat) * 60, elevFt: a.elevFt }); }
    }
    return {
      ppn: this.painter.r / Math.max(0.1, st.rangeNm),
      hdgTrue: st.hdgTrue, trkTrue: st.gsKt > 30 ? st.trkTrue : st.hdgTrue,
      elev: (e: number, n: number) => gridElev(g, e + offE, n + offN),
      ref: refAlt(st.altFt, st.vsFpm), altFt: st.altFt, vsFpm: st.vsFpm, gsKt: st.gsKt, gearDown: st.gearDown, alert: st.alert,
      rtc: lookRtc(st.vsFpm, dApt, isNaN(aptElev) ? 0 : aptElev, st.gearDown, st.altFt), rwyElev: aptElev, rwys,
    };
  }

  private flush(): void {
    const d = this.painter.dirty;
    if (!d || !this.ctx || !this.img) { return; }
    this.painter.dirty = null;
    try { this.ctx.putImageData(this.img, 0, 0, d[0], d[1], d[2] - d[0], d[3] - d[1]); }
    catch (e) { try { this.ctx.putImageData(this.img, 0, 0); } catch (e2) { /* */ } }
    this.stats.puts++;
  }

  private async fetch(lat0: number, lon0: number, rangeNm: number, now: number): Promise<void> {
    this.fetching = true;
    const n = GRID_N, ext = rangeNm * GRID_EXT, ft = new Float32Array(n * n);
    let bad = 0;
    try {
      for (let j0 = 0; j0 < n && bad === 0; j0 += 10) {
        const js: number[] = []; for (let j = j0; j < Math.min(n, j0 + 10); j++) { js.push(j); }
        const rows = await Promise.all(js.map(j => this.profile(gridRowPath(lat0, lon0, ext, n, j), n).catch(() => null)));
        rows.forEach((r, k) => { const f = rowToFt(r, n); if (!f) { bad++; } else { ft.set(f, js[k] * n); } });
      }
    } catch (e) { bad++; }
    this.fetching = false;
    if (bad) { this.fails++; this.stats.rowsBad += bad; this.retryAt = now + (this.fallback ? 30000 : 2000); return; }
    this.grid = { lat0, lon0, ext, n, ft, rangeNm, t: Date.now() }; this.fails = 0; this.okEver = true; this.stats.grids++;
    if (this.fallback) { this.fallback = false; this.shown = false; }
  }
}
