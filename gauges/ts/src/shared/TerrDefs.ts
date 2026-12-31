// DO328JET v1.99TD - EGPWS terrain display picture: bands, densities, reference altitude, threat areas and the sweep painter.  No DOM and
// no sim calls (benched in test/terr_bench.ts); du/TerrainView.ts puts it on the MFD.
// the author 2026-11-25: 'The way the terrain smoothly grows on screen when [it] approaches the ground is incorrect I believe' - the v0.34 picture
// was the sim's Bing renderer with the PLANE reference, which recoloured the whole picture against the live altitude twice a second (100 ft
// steps), so the bands crept outward smoothly in a descent.  He chose 'Own picture' and, for the refresh, 'Centre out to both sides' (the
// EGPWS terrain displays he has flown with).
// Sources:
//   TMJ 34 Navigation 17.7: the EGPWS video reaches the DU on the WX picture bus 'in the same manner as the WX picture' (left / right scan
//     bits in the CGS header); it is erased (erase bit, scan bits off) when GPWS Map Enable transitions to enabled, the range changes or
//     differs from the GPWS map range, the map is N/A, the data is invalid or the map inop -> the picture is painted by a sweep and only
//     changes where the sweep passes.  Fig. 82 (dot fill; caution area solid yellow, warning area solid red), Fig. 83 (bands +2000 / +1000 /
//     -500 'variable' / -1000 / -2000 ft about the aircraft).
//   Honeywell MK V / MK VII EGPWS Pilot's Guide 060-4241-000 rev D (2000) p. 32 / 37: 50 % red > +2000 ft, 50 % yellow +1000..+2000, 25 %
//     yellow -500 (-250 gear down)..+1000, 50 % green -500 (-250 gear down)..-1000, 16 % green -1000..-2000, black below; solid red / yellow
//     = 100 % density (p. 33).  Rev E (2003) p. 30-31: terrain within 400 ft (vertical) of the nearest runway elevation is not displayed
//     (black); the bands are 'biased upward proportional to the descent rate when greater than 1000 feet per minute' (MK VI / VIII guide
//     060-4314-000 p. 33: 'approximately a 30-second advance display'); magenta = unknown terrain (no data base data).
// INFERRED (no 328JET source): sweep centre-out to both sides (the author), 45 deg/s; 2 px dots on a fixed random screen (Fig. 82 speckle);
//   magenta density 50 %; the bias formula (altitude 30 s ahead while descending more than 1000 fpm); the threat areas = terrain that
//   penetrates the look-ahead envelope (Egpws.Flta clearances, 60 s caution / 30 s + 100 ft warning) in a corridor along the track +-0.25 NM
//   + 3 deg; nearest 'runway' elevation = the nearest published airport's elevation (DataStore DO328_GPWS_APTS, airports within 20 NM).

/** bands (index into TB_COL / TB_DENS) */
export const TB = { BLACK: 0, G16: 1, G50: 2, Y25: 3, Y50: 4, R50: 5, MAG: 6, CAUT: 7, WARN: 8 } as const;
export const TB_COL: readonly (readonly [number, number, number])[] = [
  [0, 0, 0], [0, 230, 30], [0, 230, 30], [242, 236, 0], [242, 236, 0], [255, 28, 16], [240, 0, 240], [230, 210, 0], [224, 0, 0]];
export const TB_DENS: readonly number[] = [0, 0.16, 0.5, 0.25, 0.5, 0.5, 0.5, 1, 1];
export const TB_NAME = ['black', '16% green', '50% green', '25% yellow', '50% yellow', '50% red', 'magenta', 'solid yellow', 'solid red'];

/** Honeywell density band for terrain rel ft above (+) / below (-) the reference altitude */
export function terrBand(rel: number, gearDown: boolean): number {
  if (rel > 2000) { return TB.R50; }
  if (rel > 1000) { return TB.Y50; }
  if (rel > (gearDown ? -250 : -500)) { return TB.Y25; }
  if (rel > -1000) { return TB.G50; }
  if (rel > -2000) { return TB.G16; }
  return TB.BLACK;
}
export const BIAS_S = 30, BIAS_VS = 1000, RWY_BLACK_FT = 400;
/** display reference altitude: geometric altitude, projected BIAS_S ahead while descending faster than BIAS_VS fpm */
export function refAlt(altFt: number, vsFpm: number): number { return vsFpm < -BIAS_VS ? altFt + vsFpm / 60 * BIAS_S : altFt; }

/** look-ahead distance and required terrain clearance - the same rules as systems/Egpws.ts Flta.evaluate (phase '' - the MFD does not know
 *  the core's take-off mode) */
export const lookNm = (gsKt: number): number => Math.min(Math.max(gsKt, 80) * 60 / 3600, 8);
export function lookRtc(vsFpm: number, dAptNm: number, aptElevFt: number, gearDown: boolean, altFt: number): number {
  const desc = vsFpm < -500;
  let rtc = desc ? 500 : 700;
  if (dAptNm < 15) { rtc = desc ? 300 : 350; }
  if (dAptNm < 5 && gearDown) { rtc = desc ? 100 : 150; }
  if (dAptNm < 5 && vsFpm > 300 && altFt - aptElevFt < 1500) { rtc = 100; }
  return rtc;
}
export const THREAT_W0 = 0.25, THREAT_DEG = 3;
/** solid caution (TB.CAUT) / warning (TB.WARN) or -1 for a ground point along / cross NM from the aircraft (track axes) */
export function threatAt(along: number, cross: number, terrFt: number, t: { altFt: number; vsFpm: number; gsKt: number; rtc: number; alert: number }): number {
  if (t.alert < 2 || along <= 0) { return -1; }
  const gs = Math.max(t.gsKt, 80), look = lookNm(gs);
  if (along > look || Math.abs(cross) > THREAT_W0 + along * Math.tan(THREAT_DEG * Math.PI / 180)) { return -1; }
  const sec = along / gs * 3600, h = t.altFt + t.vsFpm / 60 * sec;
  if (t.alert >= 3 && sec <= 30 && terrFt + 100 > h) { return TB.WARN; }
  if (sec <= 60 && terrFt + t.rtc > h) { return TB.CAUT; }
  return -1;
}

// ------------------------------------------------------------------------------------------------ elevation grid
/** north-up elevation grid about (lat0, lon0): n x n samples, +-ext NM; row j = north -ext + j * cell, column i = east -ext + i * cell
 *  (east in NM at cos(lat0)); ft, NaN = no data */
export interface TerrGrid { lat0: number; lon0: number; ext: number; n: number; ft: Float32Array; rangeNm: number; t: number }
export const GRID_N = 80, GRID_EXT = 1.25, GRID_MOVE = 0.15;
export function gridRowPath(lat0: number, lon0: number, ext: number, n: number, j: number): { lat: number; lon: number }[] {
  const cell = 2 * ext / (n - 1), north = -ext + j * cell, dLon = ext / (60 * Math.cos(lat0 * Math.PI / 180));
  const lat = lat0 + north / 60;
  return [{ lat, lon: lon0 - dLon }, { lat, lon: lon0 + dLon }];
}
/** bilinear elevation (ft) at east / north NM from the grid centre: NaN with a missing corner (no terrain data -> magenta), -Infinity
 *  outside the grid (not fetched - black) */
export function gridElev(g: TerrGrid, east: number, north: number): number {
  const cell = 2 * g.ext / (g.n - 1), fx = (east + g.ext) / cell, fy = (north + g.ext) / cell;
  if (!(fx >= 0 && fy >= 0 && fx <= g.n - 1 && fy <= g.n - 1)) { return -Infinity; }
  const i = Math.min(g.n - 2, Math.floor(fx)), j = Math.min(g.n - 2, Math.floor(fy)), u = fx - i, v = fy - j, k = j * g.n + i;
  const a = g.ft[k], b = g.ft[k + 1], c = g.ft[k + g.n], d = g.ft[k + g.n + 1];
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;        // NaN propagates
}
/** elevations (m) along a row -> ft, NaN for missing / implausible values */
export function rowToFt(el: number[] | null, n: number): Float32Array | null {
  if (!el || el.length < 2) { return null; }
  const o = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const v = el[Math.round(i * (el.length - 1) / (n - 1))];
    o[i] = typeof v === 'number' && isFinite(v) && v > -500 && v < 9000 ? v / 0.3048 : NaN;
  }
  return o;
}

// ------------------------------------------------------------------------------------------------ sweep
export const SWEEP_DPS = 45;
/** centre-out sweep to both sides: bins (whole degrees off the nose, 0..179) painted between two calls; restarts at the nose after 180 */
export class TerrSweep {
  private t0 = 0; private done = 0; public running = false; public sweeps = 0;
  public start(now: number): void { this.t0 = now; this.done = 0; this.running = true; }
  public stop(): void { this.running = false; this.done = 0; }
  /** [from, to) bins to paint now (empty when nothing new); after the tail the next sweep starts from the nose at once */
  public advance(now: number): [number, number] {
    if (!this.running) { return [0, 0]; }
    if (this.done >= 180) { this.t0 = now; this.done = 0; this.sweeps++; }
    const to = Math.min(180, Math.floor((now - this.t0) * SWEEP_DPS / 1000) + 1), from = this.done;
    this.done = Math.max(this.done, to);
    return [from, this.done];
  }
  public get angle(): number { return this.done; }
}

// ------------------------------------------------------------------------------------------------ painter
/** picture area on the display: the circle (cx, cy, r) between rows yMin..yMax; the buffer covers x0..x0 + w, y0..y0 + h */
export interface PicGeom { cx: number; cy: number; r: number; yMin: number; yMax: number }
export interface PaintIn {
  ppn: number;                       // px per NM
  hdgTrue: number; trkTrue: number;  // deg
  /** elevation (ft, NaN = no data) at east / north NM from the aircraft */
  elev: (east: number, north: number) => number;
  ref: number;                       // display reference altitude, ft (refAlt)
  altFt: number; vsFpm: number; gsKt: number; gearDown: boolean;
  alert: number;                     // look-ahead 0 off, 1 clear, 2 caution, 3 warning
  rtc: number;
  /** nearest runway (airport) elevation, ft - NaN = none known */
  rwyElev: number;
  /** runway thresholds east / north NM from the aircraft with their field elevation (look-ahead runway exclusion) */
  rwys: { e: number; n: number; elevFt: number }[];
}
export const DOT = 2;
export class TerrPainter {
  public readonly x0: number; public readonly y0: number; public readonly w: number; public readonly h: number;
  /** full range radius, px */
  public readonly r: number;
  /** RGBA buffer w x h (useBuffer: paint straight into a canvas ImageData) */
  public px: Uint8ClampedArray;
  /** per side (0 right, 1 left) and bin: the cell indices (cell = DOT x DOT px block, index into cx_ / cy_ / thr) */
  private readonly bins: Int32Array[][] = [[], []];
  private readonly cdx: Float32Array; private readonly cdy: Float32Array; private readonly thr: Float32Array;
  private readonly cpx: Int32Array; private readonly cpy: Int32Array;
  public dirty: [number, number, number, number] | null = null;
  public painted = 0;
  constructor(g: PicGeom, seed = 328) {
    this.r = g.r; this.x0 = Math.floor(g.cx - g.r); this.y0 = Math.floor(Math.max(g.yMin, g.cy - g.r));
    this.w = Math.ceil(2 * g.r) + DOT; this.h = Math.ceil(Math.min(g.yMax, g.cy + g.r)) - this.y0;
    this.w -= this.w % DOT; this.h -= this.h % DOT;
    this.px = new Uint8ClampedArray(this.w * this.h * 4);
    const nx = this.w / DOT, ny = this.h / DOT, list: number[][][] = [[], []];
    for (let s = 0; s < 2; s++) { for (let b = 0; b < 180; b++) { list[s].push([]); } }
    const dx: number[] = [], dy: number[] = [], th: number[] = [], qx: number[] = [], qy: number[] = [];
    let sd = seed;
    const rnd = (): number => { sd = (sd * 1103515245 + 12345) & 0x7fffffff; return sd / 0x7fffffff; };
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const t = rnd();
        const px = this.x0 + i * DOT + DOT / 2, py = this.y0 + j * DOT + DOT / 2, ex = px - g.cx, ey = g.cy - py;
        if (ex * ex + ey * ey > g.r * g.r || py < g.yMin || py > g.yMax) { continue; }
        const a = Math.atan2(ex, ey) * 180 / Math.PI, side = a >= 0 ? 0 : 1, bin = Math.min(179, Math.floor(Math.abs(a)));
        list[side][bin].push(dx.length);
        dx.push(ex); dy.push(ey); th.push(t); qx.push(i * DOT); qy.push(j * DOT);
      }
    }
    this.cdx = Float32Array.from(dx); this.cdy = Float32Array.from(dy); this.thr = Float32Array.from(th);
    this.cpx = Int32Array.from(qx); this.cpy = Int32Array.from(qy);
    for (let s = 0; s < 2; s++) { for (let b = 0; b < 180; b++) { this.bins[s].push(Int32Array.from(list[s][b])); } }
  }
  public get cells(): number { return this.cdx.length; }
  public useBuffer(b: Uint8ClampedArray): void { if (b.length !== this.w * this.h * 4) { throw new Error('TerrPainter buffer size'); } this.px = b; }
  /** black buffer (alpha 255 - an opaque picture under the map symbols) */
  public erase(): void {
    for (let k = 0; k < this.px.length; k += 4) { this.px[k] = 0; this.px[k + 1] = 0; this.px[k + 2] = 0; this.px[k + 3] = 255; }
    this.dirty = [0, 0, this.w, this.h];
  }
  /** band of one ground point (ft terrain, NaN = no data) */
  public static bandAt(terr: number, along: number, cross: number, east: number, north: number, p: PaintIn): number {
    if (isNaN(terr)) { return TB.MAG; }
    if (p.alert >= 2) {
      const th = threatAt(along, cross, terr, p);
      if (th >= 0 && !p.rwys.some(r => terr <= r.elevFt + 100 && (r.e - east) * (r.e - east) + (r.n - north) * (r.n - north) < 1)) { return th; }
    }
    if (!isNaN(p.rwyElev) && Math.abs(terr - p.rwyElev) < RWY_BLACK_FT) { return TB.BLACK; }
    return terrBand(terr - p.ref, p.gearDown);
  }
  /** paint bins [b0, b1) on both sides with the state now */
  public paint(b0: number, b1: number, p: PaintIn): void {
    const hr = p.hdgTrue * Math.PI / 180, ch = Math.cos(hr), sh = Math.sin(hr), tr = p.trkTrue * Math.PI / 180, ct = Math.cos(tr), st = Math.sin(tr);
    const k = 1 / p.ppn, W4 = this.w * 4;
    let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
    for (let s = 0; s < 2; s++) {
      for (let b = b0; b < b1; b++) {
        const L = this.bins[s][b];
        for (let q = 0; q < L.length; q++) {
          const c = L[q], rx = this.cdx[c] * k, fy = this.cdy[c] * k;          // NM right / ahead (heading up)
          const east = rx * ch + fy * sh, north = -rx * sh + fy * ch;
          const along = east * st + north * ct, cross = east * ct - north * st;
          const band = TerrPainter.bandAt(p.elev(east, north), along, cross, east, north, p);
          const on = this.thr[c] < TB_DENS[band], col = TB_COL[band];
          const r = on ? col[0] : 0, gr = on ? col[1] : 0, bl = on ? col[2] : 0;
          const px = this.cpx[c], py = this.cpy[c];
          for (let yy = 0; yy < DOT; yy++) {
            let o = (py + yy) * W4 + px * 4;
            for (let xx = 0; xx < DOT; xx++) { this.px[o] = r; this.px[o + 1] = gr; this.px[o + 2] = bl; this.px[o + 3] = 255; o += 4; }
          }
          if (px < x0) { x0 = px; } if (py < y0) { y0 = py; } if (px + DOT > x1) { x1 = px + DOT; } if (py + DOT > y1) { y1 = py + DOT; }
          this.painted++;
        }
      }
    }
    if (x1 < 0) { return; }
    const d = this.dirty;
    this.dirty = d ? [Math.min(d[0], x0), Math.min(d[1], y0), Math.max(d[2], x1), Math.max(d[3], y1)] : [x0, y0, x1, y1];
  }
  /** colour at a display pixel (bench / renders) */
  public at(x: number, y: number): [number, number, number] {
    const o = ((y - this.y0) * this.w + (x - this.x0)) * 4; return [this.px[o], this.px[o + 1], this.px[o + 2]];
  }
}
