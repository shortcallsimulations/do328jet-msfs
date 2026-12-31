/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD TCAS traffic display in the MAP format (traffic + weather build, 2026-10-09; the author: 'Traffic + weather').
// TMJ 34 13.5 / Figs. 59, 61:
//   * symbols (Table 6): RA solid red square, TA solid amber circle, proximate traffic solid cyan diamond, other traffic hollow cyan
//     diamond - other traffic 'only in view when no RA or TA is in progress' (13.5.3.4); white = own aircraft, range ring, annunciations
//   * data tag (13.5.4) in the symbol colour, above the symbol for traffic above / below for traffic below: ALT REL '+03' (hundreds of
//     feet) or ALT FL '225' (RMU TCAS DSPY window), vertical arrow for more than 500 fpm
//   * two-mile range ring (12 white dots, Fig. 59), off-scale TA / RA as half symbols at the edge of the display area (Fig. 59)
//   * proximate / other traffic only inside the selected surveillance window (NORMAL +-2700 ft, ABOVE +7000 / -2700, BELOW +2700 /
//     -7000, 13.4.3.5) and the display range; TA / RA always
//   * mode annunciations at the right (Fig. 59 'TCAS DISPLAY MODES'): 'FL' with ALT FL, 'ABV' / 'BLW' with ABOVE / BELOW, the mode
//     ('TA ONLY', 'TCAS OFF' white, 'TCAS FAIL' amber, 'TCAS TEST' white)
//   * self-test pattern (Fig. 61) while L:DO328_TCAS_TEST_MFD
// Not modelled: NO BEARING traffic (sim traffic always has a bearing).
import { C, S, Y, poly, setA, setT, show, svg, text as text0 } from './DuKit';
/** v1.34b (the author: wider letter spacing 'should apply to all text'): every text on this page is fixed-pitch (DuKit text mono) */
const text = (p: Element, x: number, y: number, t: string, o: Parameters<typeof text0>[4] = {}): SVGTextElement => text0(p, x, y, t, { ...o, mono: true });
import { BAND_WIN, LVL, TEST_PATTERN, TMODE, TcasTgt, tagText, trendOf } from '../shared/TcasDefs';

const D2R = Math.PI / 180;
const COL = [C.cyanA, C.cyanA, C.amber, C.red];
const FSS = S(0.021);
export interface TcasView {
  on: boolean; cx: number; cy: number; ppn: number; rMax: number; y0: number; y1: number;
  lat: number; lon: number; hdgTrue: number; band: number; fl: boolean; mode: number; test: boolean;
  tgts: TcasTgt[]; age: number;
  /** annunciations shown (TCAS display selected, MAP format) */
  ann: boolean;
}
interface Sym { g: SVGGElement; sq: SVGRectElement; ci: SVGCircleElement; di: SVGPolygonElement; tag: SVGTextElement; arr: SVGPathElement }

export class TcasLayer {
  private g: SVGGElement; private ring: SVGGElement; private pool: Sym[] = []; private ann: SVGTextElement[] = [];
  constructor(mapG: Element, page: Element) {
    this.g = svg('g', {}, mapG);
    this.ring = svg('g', {}, this.g);
    for (let k = 0; k < 12; k++) { svg('circle', { cx: 0, cy: 0, r: 2.6, fill: C.white }, this.ring); }
    // v1.34 (OY-NCJ frame: 'ABV' / 'TCAS' straddle the aircraft / ring-label level; London City frame: just below it): one row higher
    // (FL / ABV / mode at 0.435 / 0.465 / 0.495 H, was 0.465 / 0.495 / 0.525), the window annunciation cyan
    for (let k = 0; k < 3; k++) { this.ann.push(text(page, 744, Y(0.435 + k * 0.03), '', { anchor: 'end', size: S(0.025), fill: k === 1 ? C.cyan : C.white })); }
  }
  private sym(n: number): Sym {
    while (this.pool.length <= n) {
      const g = svg('g', {}, this.g);
      const sq = svg('rect', { x: -6.5, y: -6.5, width: 13, height: 13, fill: C.red }, g);
      const ci = svg('circle', { cx: 0, cy: 0, r: 7, fill: C.amber }, g);
      const di = poly(g, [[0, -9], [9, 0], [0, 9], [-9, 0]], { stroke: C.cyanA, sw: 2.2 }) as SVGPolygonElement;
      const tag = text(g, 0, 0, '', { anchor: 'middle', size: FSS });
      const arr = svg('path', { d: '', fill: 'none', 'stroke-width': 2.2 }, g);
      this.pool.push({ g, sq, ci, di, tag, arr });
    }
    return this.pool[n];
  }

  public update(v: TcasView): void {
    show(this.g, v.on);
    // annunciations (shown with the TCAS display selected, whatever the range / format)
    // v1.34 (OY-NCJ + London City MFD frames: cyan 'ABV' over a white 'TCAS'): TA / RA shows 'TCAS', the ABOVE / BELOW window cyan
    const mt = v.mode === TMODE.NOPWR ? 'TCAS FAIL' : v.mode === TMODE.STBY ? 'TCAS OFF' : v.mode === TMODE.TAONLY ? 'TA ONLY' : v.mode === TMODE.TEST ? 'TCAS TEST'
      : v.mode === TMODE.TARA ? 'TCAS' : '';
    const sel = v.ann;
    setT(this.ann[0], sel && v.fl ? 'FL' : ''); setT(this.ann[1], sel ? ['', 'ABV', 'BLW'][v.band] || '' : ''); setT(this.ann[2], sel ? mt : '');
    setA(this.ann[2], 'fill', v.mode === TMODE.NOPWR ? C.amber : C.white);
    if (!v.on) { return; }
    // two-mile ring round the aircraft symbol
    const rr = 2 * v.ppn;
    this.ring.childNodes.forEach((c, k) => { const a = k * 30 * D2R; setA(c as Element, 'cx', (v.cx + rr * Math.sin(a)).toFixed(1)); setA(c as Element, 'cy', (v.cy - rr * Math.cos(a)).toFixed(1)); });
    show(this.ring, rr < v.rMax);
    // targets: relative bearing / distance / relative altitude / vertical speed / level
    const list: { brg: number; nm: number; rel: number; palt: number; vs: number; lvl: number }[] = [];
    if (v.test) {
      for (const t of TEST_PATTERN) { list.push({ brg: t.brg, nm: t.nm, rel: t.rel, palt: 0, vs: t.vs, lvl: t.lvl }); }
    } else {
      const dt = Math.max(0, Math.min(2, v.age / 1000));
      const p1 = v.lat * D2R;
      for (const t of v.tgts) {
        // extrapolate since the TCAS published it (2 Hz), then bearing / distance from the aircraft (flat earth inside 40 NM)
        const d = t.gs * dt / 3600, la = t.lat + d * Math.cos(t.trk * D2R) / 60, lo = t.lon + d * Math.sin(t.trk * D2R) / 60 / Math.max(0.05, Math.cos(la * D2R));
        const dn = (la - v.lat) * 60, de = (lo - v.lon) * 60 * Math.cos(p1);
        list.push({ brg: Math.atan2(de, dn) / D2R - v.hdgTrue, nm: Math.hypot(dn, de), rel: t.rel + t.vs * dt / 60, palt: t.palt, vs: t.vs, lvl: t.lvl });
      }
    }
    const threat = list.some(t => t.lvl >= LVL.TA);
    const [up, dn] = BAND_WIN[v.band] || BAND_WIN[0];
    let n = 0;
    // draw the lowest levels first (RA on top)
    list.sort((a, b) => a.lvl - b.lvl);
    for (const t of list) {
      const advisory = t.lvl >= LVL.TA;
      if (!advisory && (t.rel > up || t.rel < dn)) { continue; }
      if (t.lvl === LVL.OT && threat && !v.test) { continue; }
      const sx = Math.sin(t.brg * D2R), sy = -Math.cos(t.brg * D2R);
      // farthest visible point along the bearing (range circle, top / bottom of the map area)
      let lim = v.rMax;
      if (sy < -1e-6) { lim = Math.min(lim, (v.cy - v.y0) / -sy); }
      if (sy > 1e-6) { lim = Math.min(lim, (v.y1 - v.cy) / sy); }
      let rp = t.nm * v.ppn;
      if (rp > lim) { if (!advisory) { continue; } rp = lim; }                  // off scale: half symbol on the edge (the map clip cuts it)
      const x = v.cx + rp * sx, y = v.cy + rp * sy, s = this.sym(n++), col = COL[t.lvl] || C.cyanA;
      show(s.g, true); setA(s.g, 'transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
      show(s.sq, t.lvl === LVL.RA); show(s.ci, t.lvl === LVL.TA); show(s.di, t.lvl <= LVL.PA);
      setA(s.di, 'fill', t.lvl === LVL.PA ? C.cyanA : C.black);
      const above = t.rel >= 0;
      setT(s.tag, tagText(t.rel, t.palt, v.fl)); setA(s.tag, 'fill', col); setA(s.tag, 'y', above ? -17 : 18);
      const tr = trendOf(t.vs);
      setA(s.arr, 'stroke', col);
      setA(s.arr, 'd', tr > 0 ? 'M 14 9 L 14 -9 M 9.5 -3.5 L 14 -9 L 18.5 -3.5' : tr < 0 ? 'M 14 -9 L 14 9 M 9.5 3.5 L 14 9 L 18.5 3.5' : '');
    }
    for (let k = n; k < this.pool.length; k++) { show(this.pool[k].g, false); }
  }
}
