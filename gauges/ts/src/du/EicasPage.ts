/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - primary EICAS page (centre DU-870).  EICAS pass, 2026-10-07.
// Layout, colours, scales and logic: sys/ref/eicas_main.md (research from the TMJ colour art and FCOM, every number cited there).
// Coordinates below are the normalised art frame (DuKit X / Y), sizes in display heights (S).
import { CAS_TABLE, CAS_WORDS } from '../shared/CasTable';
import { AIR, CAS, ENG, tlaPct } from '../shared/LVars';
import { engAdjust } from '../shared/EngVar';
import { OHX } from '../shared/OhGen';
import { fqDisplay } from '../shared/Fuel';
import { ffUnit, isKg, wUnit } from '../shared/Units';
import { Annun, C, FS, LW, Readout, S, X, Y, arcPath, line, num, poly, polar, rect, setA, setT, show, svg, text } from './DuKit';

const R = S(0.0773);                                  // dial radius (art 13.0 pt)
const DEG_N = 2.72;                                   // N1 / N2: 2.72 deg per % (fit to the labelled N1 ticks, INFERRED)
const DEG_ITT = 0.30;                                 // ITT: 0.30 deg per deg C (920 C -> 276 deg as Fig. 13, INFERRED)
const PARK = 300;                                     // pointer stop (110 % / 1000 C)
// v1.32 (UHQ 328JET photo, CAS field: one 'AHRS 1-2 NO AUX' line): the TMJ tables list the dual-system messages as 'X 1 - 2 Y' with one
// message number for both (Navigation 3.5.1 AHRS, 4.5.1 IRS, ADC / SSEC, DME, ADF, ATC, RAD ALT); with both sides active the CAS shows
// a single 'X 1-2 Y' line, placed as the newer of the two.  Photo-confirmed for AHRS NO AUX; the same rule for the other families INFERRED.
const PAIR_RX = /^(ADC|SSEC|AHRS|IRS|DME|ADF|ATC|RAD ALT) ([12]) (.+)$/;
const PAIR2: Record<number, number> = {};             // CAS index of the '1' message -> its '2' twin
const PAIR_T: Record<number, string> = {};            // ... and the combined text
(() => {
  const by: Record<string, number> = {};
  CAS_TABLE.forEach((m, n) => { const r = PAIR_RX.exec(m.t); if (r && m.l !== 'W') { by[r[1] + '|' + r[2] + '|' + r[3]] = n; } });
  for (const key of Object.keys(by)) {
    const [a, s, b] = key.split('|'); const t = by[a + '|2|' + b];
    if (s === '1' && t !== undefined && CAS_TABLE[t].l === CAS_TABLE[by[key]].l) { PAIR2[by[key]] = t; PAIR_T[by[key]] = a + ' 1-2 ' + b; }
  }
})();
const lerp = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};

/** round dial: white arc from 12 o'clock clockwise, zero bar, white / red ticks, pointer, readout box, exceedance band */
class Dial {
  private arc: SVGPathElement; private band: SVGPathElement; private ptr: SVGLineElement; private red: SVGLineElement;
  private idle: SVGLineElement | null = null; public box: Readout;
  private tgt: SVGPolygonElement | null = null;                         // v0.55: cyan N1 target (REF DATA PWR-N1-MAN)
  constructor(p: Element, private cx: number, private cy: number, private deg: number, whiteTick: number | null, ticks: boolean, idle: boolean) {
    const g = svg('g', {}, p), w = Math.max(2.5, S(0.0032));
    this.arc = svg('path', { d: '', fill: 'none', stroke: C.white, 'stroke-width': w }, g);
    this.band = svg('path', { d: '', fill: 'none', stroke: C.red, 'stroke-width': w * 2.2 }, g);
    const [a0, b0] = polar(cx, cy, 0.89 * R, 0), [a1, b1] = polar(cx, cy, 1.11 * R, 0);
    line(g, a0, b0, a1, b1, C.white, w);                                           // zero bar
    if (ticks) {                                                                    // N1: minor ticks every 10 % (EI p11)
      for (let v = 10; v <= 90; v += 10) {
        const [x0, y0] = polar(cx, cy, 0.99 * R, v * deg), [x1, y1] = polar(cx, cy, 1.065 * R, v * deg); line(g, x0, y0, x1, y1, C.white, w * 0.8);
      }
    }
    if (whiteTick !== null) {
      const [x0, y0] = polar(cx, cy, 0.93 * R, whiteTick * deg), [x1, y1] = polar(cx, cy, 1.22 * R, whiteTick * deg); line(g, x0, y0, x1, y1, C.white, w);
    }
    this.red = line(g, 0, 0, 0, 0, C.red, w);
    if (idle) { this.idle = line(g, 0, 0, 0, 0, C.amber, w * 1.5); }
    this.ptr = line(g, cx, cy, cx, cy - R, C.white, w);
    this.box = new Readout(p, cx - 1.113 * R, cy - 1.252 * R, cx - 0.069 * R, cy - 0.864 * R);
    if (ticks) { this.tgt = poly(g, [], { fill: C.cyan }) as SVGPolygonElement; }
  }
  /** v0.55: the cyan N1 target arrowhead outside the arc, pointing in (EI p13 'thrust target, can individually be set by flight crew');
   *  NaN / 0 = none */
  public target(v: number): void {
    if (!this.tgt) { return; }
    if (!(v > 0)) { setA(this.tgt, 'points', ''); return; }
    const a = v * this.deg, [tx, ty] = polar(this.cx, this.cy, 1.03 * R, a), [lx, ly] = polar(this.cx, this.cy, 1.22 * R, a - 4), [rx, ry] = polar(this.cx, this.cy, 1.22 * R, a + 4);
    setA(this.tgt, 'points', `${tx.toFixed(1)},${ty.toFixed(1)} ${lx.toFixed(1)},${ly.toFixed(1)} ${rx.toFixed(1)},${ry.toFixed(1)}`);
  }
  /** value, red line value, white arc end value, exceeded, idle tick value (NaN = none) */
  public set(v: number, redV: number, endV: number, exceed: boolean, digits: string, flash: boolean, idleV = NaN): void {
    const a = Math.min(PARK, Math.max(0, v * this.deg)), ar = redV * this.deg;
    const [px, py] = polar(this.cx, this.cy, R, a);
    setA(this.ptr, 'x2', px.toFixed(1)); setA(this.ptr, 'y2', py.toFixed(1)); setA(this.ptr, 'stroke', exceed ? C.red : C.white);
    const [r0x, r0y] = polar(this.cx, this.cy, 0.90 * R, ar), [r1x, r1y] = polar(this.cx, this.cy, 1.13 * R, ar);
    setA(this.red, 'x1', r0x.toFixed(1)); setA(this.red, 'y1', r0y.toFixed(1)); setA(this.red, 'x2', r1x.toFixed(1)); setA(this.red, 'y2', r1y.toFixed(1));
    setA(this.arc, 'd', arcPath(this.cx, this.cy, R, 0, exceed ? ar : endV * this.deg));
    setA(this.band, 'd', exceed ? arcPath(this.cx, this.cy, 1.02 * R, ar, ar + 20) : '');
    this.box.set(digits, exceed ? (flash ? C.red : C.black) : C.white);
    if (this.idle) {
      if (isNaN(idleV)) { setA(this.idle, 'visibility', 'hidden'); }
      else {
        const [i0x, i0y] = polar(this.cx, this.cy, 0.84 * R, idleV * this.deg), [i1x, i1y] = polar(this.cx, this.cy, 0.97 * R, idleV * this.deg);
        setA(this.idle, 'x1', i0x.toFixed(1)); setA(this.idle, 'y1', i0y.toFixed(1)); setA(this.idle, 'x2', i1x.toFixed(1)); setA(this.idle, 'y2', i1y.toFixed(1));
        setA(this.idle, 'visibility', 'visible');
      }
    }
  }
}

/** oil temperature / pressure linear scale: piecewise breakpoints, static coloured segments, pop-up blocks, triangle pointer */
class OilScale {
  private ptr: SVGPolygonElement; private blocks: SVGRectElement[] = [];
  constructor(p: Element, private xs: number[], private vals: number[], private yBase: number, private yTop: number, private apex: number,
    private base: number, private kind: 'temp' | 'press') {
    const g = svg('g', {}, p), w = Math.max(2, S(0.0026));
    const x = (v: number): number => lerp(v, vals, xs);
    const seg = (v0: number, v1: number, col: string): void => { line(g, x(v0), yBase, x(v1), yBase, col, w); };
    const up = (v: number, col: string): void => { line(g, x(v), yBase, x(v), yTop, col, w); };
    for (let i = 0; i < vals.length - 1; i++) {                       // pop-up blocks under the static drawing
      this.blocks.push(rect(g, x(vals[i]), yTop, x(vals[i + 1]) - x(vals[i]), yBase - yTop, { fill: C.amber }));
      show(this.blocks[i], false);
    }
    if (kind === 'temp') {        // -54 | -40 | 16 | 135 | 143 | 150  (EI p23 Fig. 19)
      seg(-54, -40, C.red); up(-54, C.red); up(-40, C.red);
      seg(-40, 16, C.amber);
      rect(g, x(16), yTop, x(135) - x(16), yBase - yTop, { stroke: C.white, sw: w });
      seg(135, 143, C.amber);
      up(143, C.red); up(150, C.red); line(g, x(143) + w * 1.5, yBase, x(143) + w * 1.5, yTop, C.red, w); seg(143, 150, C.red);
    } else {                      // 0 | 20 | 36 | 110 | 220  (EI p26 Fig. 21; 0-20 bracket red as the overview, recommended)
      seg(0, 20, C.red); up(0, C.red); up(20, C.red);
      seg(20, 36, C.amber);
      rect(g, x(36), yTop, x(110) - x(36), yBase - yTop, { stroke: C.white, sw: w });
      seg(110, 220, C.amber); up(220, C.amber);
    }
    const tw = S(0.0195), th = base - apex;
    this.ptr = poly(g, [[0, apex], [-tw / 2, apex + th], [tw / 2, apex + th]], { fill: C.white }) as SVGPolygonElement;
  }
  /** v = value, blocks = [segment index, colour][] to pop up, pointer colour */
  public set(v: number, blocks: [number, string][], col: string): void {
    const x = lerp(Math.max(this.vals[0], Math.min(this.vals[this.vals.length - 1], v)), this.vals, this.xs);
    setA(this.ptr, 'transform', `translate(${x.toFixed(1)},0)`); setA(this.ptr, 'fill', col);
    this.blocks.forEach((b, i) => { const hit = blocks.find(q => q[0] === i); show(b, !!hit); if (hit) { setA(b, 'fill', hit[1]); } });
  }
}

export class EicasMain {
  public g: SVGGElement;
  private n1: Dial[] = []; private itt: Dial[] = []; private n2: Dial[] = [];
  private toga: Annun; private nosync: Annun; private ign: Annun[] = []; private start: Annun[] = []; private vib: Annun[] = [];
  private oilT: OilScale[] = []; private oilP: OilScale[] = []; private ff: Readout[] = []; private fq: Readout[] = [];
  private ffLbl!: SVGTextElement; private fqLbl!: SVGTextElement; private kgShown = false;   // v0.59 weight units
  private casLines: SVGTextElement[] = []; private upG: SVGGElement; private dnG: SVGGElement; private upN: SVGTextElement; private dnN: SVGTextElement;
  private cabAlt: Readout; private cabRate: Readout; private cabTemp: Readout; private rateArrow: SVGGElement; private tempG: SVGGElement;
  private ailPtr: SVGPolygonElement; private rudPtr: SVGPolygonElement; private pitL: SVGPolygonElement; private pitR: SVGPolygonElement;
  private toBand: SVGRectElement;
  private spl: SVGRectElement[] = []; private flapBar: SVGRectElement[] = []; private flapDig: Readout[] = [];
  private exceedT: Record<string, number> = {};
  private seen: Record<number, number> = {};          // CAS message index -> first time seen (newest first within a level)
  private lastSeq = -1; private words: number[] = new Array(CAS_WORDS).fill(0);
  public scroll = 0;                                   // CAS lines scrolled off the top (EICAS knob in MSG mode)
  private nMsgs = 0; private endT!: SVGTextElement;

  constructor(p: Element) {
    this.g = svg('g', {}, p);
    const g = this.g, sepW = Math.max(2, S(0.0025));
    // ------------------------------------------------------------ separators (cyan A)
    line(g, X(0.5989), Y(0.0227), X(0.5989), Y(0.8826), C.cyanA, sepW);
    line(g, X(0.6034), Y(0.5287), X(0.9541), Y(0.5287), C.cyanA, sepW);
    line(g, X(0.6034), Y(0.6048), X(0.9541), Y(0.6048), C.cyanA, sepW);
    // ------------------------------------------------------------ dials
    const cxs = [X(0.1422), X(0.4752)];
    for (let i = 0; i < 2; i++) {
      this.n1.push(new Dial(g, cxs[i], Y(0.1308), DEG_N, 100.4, true, false));
      this.itt.push(new Dial(g, cxs[i], Y(0.3372), DEG_ITT, null, false, false));
      this.n2.push(new Dial(g, cxs[i], Y(0.5633), DEG_N, 100, false, true));
    }
    text(g, X(0.3052), Y(0.1112), 'N1', { anchor: 'middle' });
    text(g, X(0.3072), Y(0.2957), 'ITT', { anchor: 'middle' });
    text(g, X(0.3072), Y(0.5405), 'N2', { anchor: 'middle' });
    // ------------------------------------------------------------ annunciators
    this.toga = new Annun(g, X(0.2509), Y(0.0462), X(0.3498), Y(0.0751), 'TOGA', C.cyan);
    this.nosync = new Annun(g, X(0.2322), Y(0.1949), X(0.3815), Y(0.2237), 'NO SYNC', C.amber);
    this.ign.push(new Annun(g, X(0.2453), Y(0.3800), X(0.3117), Y(0.4090), 'IGN', C.cyan), new Annun(g, X(0.3253), Y(0.3800), X(0.3912), Y(0.4090), 'IGN', C.cyan));
    this.start.push(new Annun(g, X(0.1979), Y(0.4201), X(0.3117), Y(0.4490), 'START', C.cyan), new Annun(g, X(0.3253), Y(0.4201), X(0.4395), Y(0.4490), 'START', C.cyan));
    this.vib.push(new Annun(g, X(0.2242), Y(0.6298), X(0.2971), Y(0.6587), 'VIB', C.amber), new Annun(g, X(0.3314), Y(0.6298), X(0.4044), Y(0.6587), 'VIB', C.amber));
    // ------------------------------------------------------------ oil scales (EI p4 geometry)
    text(g, X(0.3160), Y(0.7127), 'OIL', { anchor: 'middle' }); text(g, X(0.3160), Y(0.7352), 'TEMP', { anchor: 'middle' });
    text(g, X(0.3160), Y(0.7717), 'OIL', { anchor: 'middle' }); text(g, X(0.3160), Y(0.7943), 'PRSS', { anchor: 'middle' });
    const tv = [-54, -40, 16, 135, 143, 150], pv = [0, 20, 36, 110, 220];
    const txL = [0.0375, 0.0499, 0.1010, 0.2009, 0.2131, 0.2201].map(X), txR = [0.4037, 0.4162, 0.4673, 0.5672, 0.5794, 0.5863].map(X);
    const pxL = [0.0409, 0.0727, 0.1044, 0.2043, 0.2242].map(X), pxR = [0.4025, 0.4344, 0.4660, 0.5660, 0.5859].map(X);
    this.oilT.push(new OilScale(g, txL, tv, Y(0.7316), Y(0.7180), Y(0.7343), Y(0.7528), 'temp'), new OilScale(g, txR, tv, Y(0.7316), Y(0.7180), Y(0.7343), Y(0.7528), 'temp'));
    this.oilP.push(new OilScale(g, pxL, pv, Y(0.7828), Y(0.7693), Y(0.7841), Y(0.8025), 'press'), new OilScale(g, pxR, pv, Y(0.7828), Y(0.7693), Y(0.7841), Y(0.8025), 'press'));
    // ------------------------------------------------------------ fuel flow / quantity
    this.ff.push(new Readout(g, X(0.1050), Y(0.8160), X(0.2084), Y(0.8463)), new Readout(g, X(0.4429), Y(0.8160), X(0.5463), Y(0.8463)));
    this.fq.push(new Readout(g, X(0.1050), Y(0.8463), X(0.2084), Y(0.8765)), new Readout(g, X(0.4429), Y(0.8463), X(0.5463), Y(0.8765)));
    this.ffLbl = text(g, X(0.3328), Y(0.8323), 'FF LBS / HR', { anchor: 'middle' });       // v0.59: LBS / KG (shared/Units.ts)
    text(g, X(0.2402), Y(0.8617), 'FQ'); this.fqLbl = text(g, X(0.3203), Y(0.8617), 'LBS');
    // ------------------------------------------------------------ CAS field: 15 lines (EI p4), scroll indicators
    for (let k = 0; k < 15; k++) { this.casLines.push(text(g, X(0.6098), Y(0.0335 + k * 0.02846), '', { size: S(0.0225) })); }
    // v1.24 (the author 2026-10-25, the UHQ 328JET photo): a white 'END' marker, centred in the CAS field, on the line after the last message
    // (photo: FGC WSHR FAIL / WINDSHEAR FAIL / E/P-BRK ACCU PRSS / AHRS 1-2 NO AUX / NO VALID LAND ELEV / END).  It scrolls with the list
    // (one more line).  the author 2026-10-25: 'The "end" does show when there's no messages' -> END on the first line of an empty list.
    this.endT = text(g, X(0.773), Y(0.0335), 'END', { size: S(0.0225), anchor: 'middle' }); show(this.endT, false);
    this.upG = svg('g', {}, g); this.dnG = svg('g', {}, g);
    const arrow = (pg: Element, xn: number, upward: boolean): void => {
      const x = X(xn), y0 = Y(0.4860), y1 = Y(0.5230), hw = S(0.007);
      line(pg, x, y0, x, y1, C.white, Math.max(2, S(0.0028)));
      if (upward) { poly(pg, [[x, y0 - 1], [x - hw, y0 + S(0.016)], [x + hw, y0 + S(0.016)]], { fill: C.white }); }
      else { poly(pg, [[x, y1 + 1], [x - hw, y1 - S(0.016)], [x + hw, y1 - S(0.016)]], { fill: C.white }); }
    };
    arrow(this.upG, 0.6382, true); arrow(this.upG, 0.7137, true); this.upN = text(this.upG, X(0.6807), Y(0.5141), '', { anchor: 'middle' });
    arrow(this.dnG, 0.7866, false); arrow(this.dnG, 0.8621, false); this.dnN = text(this.dnG, X(0.8291), Y(0.5141), '', { anchor: 'middle' });
    // ------------------------------------------------------------ cabin block
    text(g, X(0.6144), Y(0.5508), 'CABIN');
    this.cabAlt = new Readout(g, X(0.7672), Y(0.5352), X(0.8706), Y(0.5654));
    text(g, X(0.8768), Y(0.5511), 'FT');
    this.cabRate = new Readout(g, X(0.7672), Y(0.5654), X(0.8706), Y(0.5957));
    text(g, X(0.8761), Y(0.5810), 'FPM');
    this.rateArrow = svg('g', {}, g);
    line(this.rateArrow, X(0.7770), Y(0.5745), X(0.7770), Y(0.5900), C.white, Math.max(2, S(0.0025)));
    poly(this.rateArrow, [[X(0.7770), Y(0.5735)], [X(0.7770) - S(0.005), Y(0.5800)], [X(0.7770) + S(0.005), Y(0.5800)]], { fill: C.white });
    this.tempG = svg('g', {}, g);
    this.cabTemp = new Readout(this.tempG, X(0.6203), Y(0.5704), X(0.6616), Y(0.5972), C.cyan);
    text(this.tempG, X(0.6677), Y(0.5838), '°C');
    // v1.25 (the author 2026-10-25, EICAS frame: 'Cabin doesn't have V/S in front of the cabin vertical speed'): no 'V/S' label
    // ------------------------------------------------------------ trims (FC p95 / p96)
    const tw = Math.max(2, S(0.0024));
    const acx = X(0.7277), acy = Y(0.7275), ro = S(0.0957), ri = S(0.0886);
    svg('path', { d: arcPath(acx, acy, ro, -60, 60), fill: 'none', stroke: C.white, 'stroke-width': tw }, g);
    svg('path', { d: arcPath(acx, acy, ri, -60, 60), fill: 'none', stroke: C.white, 'stroke-width': tw }, g);
    for (let a = -60; a <= 60; a += 15) {
      const [x0, y0] = polar(acx, acy, ri, a), [x1, y1] = polar(acx, acy, a === 0 ? ro + S(0.012) : ro, a); line(g, x0, y0, x1, y1, C.white, tw);
    }
    for (const a of [-60, 60]) { const [x0, y0] = polar(acx, acy, ri - S(0.004), a), [x1, y1] = polar(acx, acy, ro + S(0.006), a); line(g, x0, y0, x1, y1, C.white, tw * 1.4); }
    const trW = S(0.0223), trH = S(0.0222);
    this.ailPtr = poly(g, [[0, 0], [-trW / 2, trH], [trW / 2, trH]], { fill: C.white }) as SVGPolygonElement;
    // rudder ladder
    const rx0 = X(0.6184), rx1 = X(0.8370), ry0 = Y(0.7309), ry1 = Y(0.7397);
    line(g, rx0, ry0, rx1, ry0, C.white, tw); line(g, rx0, ry1, rx1, ry1, C.white, tw);
    for (let k = 0; k <= 8; k++) {
      const x = rx0 + (rx1 - rx0) * k / 8, long = k === 0 || k === 4 || k === 8;
      line(g, x, ry0 - (long ? S(0.004) : 0), x, ry1 + (long ? S(0.004) : 0), C.white, tw);
    }
    this.rudPtr = poly(g, [[0, 0], [-trW / 2, trH], [trW / 2, trH]], { fill: C.white }) as SVGPolygonElement;
    // pitch ladder: 0 % (ND, bottom) .. 100 % (NU, top) - mapping INFERRED (T/O range 30-70 %, FC p96)
    const px0 = X(0.8671), px1 = X(0.8766), py0 = Y(0.6196), py1 = Y(0.7640);
    this.toBand = rect(g, px0 - S(0.006), py1 - (py1 - py0) * 0.7, S(0.005), (py1 - py0) * 0.4, { fill: C.green });
    line(g, px0, py0, px0, py1, C.white, tw); line(g, px1, py0, px1, py1, C.white, tw);
    for (let k = 0; k <= 8; k++) { const y = py0 + (py1 - py0) * k / 8; line(g, px0, y, px1, y, C.white, tw); }
    line(g, px0 - S(0.006), py0, px1 + S(0.006), py0, C.white, tw); line(g, px0 - S(0.006), py1, px1 + S(0.006), py1, C.white, tw);
    text(g, X(0.8949), Y(0.6340), 'NU'); text(g, X(0.8949), Y(0.7550), 'ND');
    const pw = S(0.0152), ph = S(0.0151);
    this.pitL = poly(g, [[0, 0], [-pw, -ph / 2], [-pw, ph / 2]], { fill: C.white }) as SVGPolygonElement;
    this.pitR = poly(g, [[0, 0], [pw, -ph / 2], [pw, ph / 2]], { fill: C.white }) as SVGPolygonElement;
    // ------------------------------------------------------------ ground spoilers + flaps
    line(g, X(0.6230), Y(0.8213), X(0.9396), Y(0.8213), C.white, Math.max(2.5, S(0.0048)));
    for (const [a, b] of [[0.6331, 0.6644], [0.6709, 0.7022], [0.8602, 0.8865], [0.9077, 0.9340]]) {
      this.spl.push(rect(g, X(a), Y(0.8002), X(b) - X(a), Y(0.8186) - Y(0.8002), { fill: C.cyan }));
    }
    for (const [a, b] of [[0.7284, 0.7697], [0.7967, 0.8380]]) { this.flapBar.push(rect(g, X(a), Y(0.8208), X(b) - X(a), 1, { fill: C.cyan })); }
    line(g, X(0.7116), Y(0.8622), X(0.8546), Y(0.8622), C.white, Math.max(2.5, S(0.0048)));
    line(g, X(0.7744), Y(0.8483), X(0.7916), Y(0.8483), C.white, Math.max(2, S(0.0033)));
    line(g, X(0.7744), Y(0.8755), X(0.7916), Y(0.8755), C.white, Math.max(2, S(0.0033)));
    this.flapDig.push(new Readout(g, X(0.6313), Y(0.8626), X(0.6727), Y(0.8895), C.cyan), new Readout(g, X(0.8788), Y(0.8626), X(0.9201), Y(0.8895), C.cyan));
    text(g, X(0.6760), Y(0.8740), '°', { size: S(0.02) }); text(g, X(0.9235), Y(0.8740), '°', { size: S(0.02) });
  }

  private toDone = false;                                               // v0.55: take-off phase over (as the PFD's V-speed bugs)
  public update(now: number, flash: boolean): void {
    // v0.55: which REF DATA N1 target shows (INFERRED): T/O on the ground and until 200 kt / flaps 20+, then LANDG (go-around) with flaps
    // 20+ or the gear down, else CRUISE
    const gndT = num('SIM ON GROUND', 'bool') > 0.5, flapT = Math.round(num('FLAPS HANDLE INDEX', 'number'));
    if (gndT) { this.toDone = false; } else if (num('AIRSPEED INDICATED', 'knots') > 200 || flapT >= 2) { this.toDone = true; }
    const n1Tgt = !this.toDone ? num('L:DO328_REF_N1T_TO') : (flapT >= 2 || num('GEAR HANDLE POSITION', 'bool') > 0.5 ? num('L:DO328_REF_N1T_LDG') : num('L:DO328_REF_N1T_CRZ'));
    const e = (v: string, i: number, u: string): number => num(`${v}:${i + 1}`, u);
    const wow = num('SIM ON GROUND', 'bool') > 0.5;
    const kg = isKg(k => num(k));                                            // v0.59: LBS / KG operator option
    if (kg !== this.kgShown) { this.kgShown = kg; setT(this.ffLbl, 'FF ' + ffUnit(kg).replace('/', ' / ')); setT(this.fqLbl, wUnit(kg)); }
    for (let i = 0; i < 2; i++) {
      // sim test 2026-10-07: while the engine only motors, the sim moves just the CORRECTED N1 / N2 (TURB ENG N1 / N2 stay 0) - show
      // those until the actual values come alive (sea-level difference a few %; same fallback as EngLogic)
      const n1a = e('TURB ENG N1', i, 'percent'), n2a = e('TURB ENG N2', i, 'percent');
      const motoring = e('GENERAL ENG STARTER', i, 'bool') > 0.5;            // corrected values only mean something while motoring
      // v0.21: engine-to-engine variation (shared/EngVar.ts - same offsets on the MFD ENGINE / FUEL pages)
      const ev = engAdjust(i, {
        n1: n1a > 0.5 || !motoring ? n1a : e('TURB ENG CORRECTED N1', i, 'percent'), n2: n2a > 0.5 || !motoring ? n2a : e('TURB ENG CORRECTED N2', i, 'percent'),
        itt: e('TURB ENG ITT', i, 'celsius') + num(i === 0 ? ENG.ITT_ADD_1 : ENG.ITT_ADD_2),   // v1.83: + compressor-stall surge heat (FadecLogic)
        ff: e('TURB ENG FUEL FLOW PPH', i, 'pounds per hour'),
        oilT: e('GENERAL ENG OIL TEMPERATURE', i, 'celsius'), oilP: e('GENERAL ENG OIL PRESSURE', i, 'psi') });
      const n1 = ev.n1, n2 = ev.n2, itt = ev.itt;
      const starting = num(i === 0 ? ENG.START_L : ENG.START_R) > 0;
      const tla = num(i === 0 ? ENG.TLA_1 : ENG.TLA_2);                 // v0.26b: thrust lever % (FadecLogic), not the FADEC command
      // exceedances (EI p12-20): N1 / N2 > 105 % for 20 s or > 106 %; ITT > 920 C (950 C during start) - zone timers simplified
      const ex = (k: string, v: number, lim: number, hard: number): boolean => {
        if (v > lim) { if (!this.exceedT[k]) { this.exceedT[k] = now; } } else { this.exceedT[k] = 0; }
        return v > hard || (v > lim && now - this.exceedT[k] > 20000);
      };
      const exN1 = ex('n1' + i, n1, 105, 106), exN2 = ex('n2' + i, n2, 105, 106), ittRed = starting ? 950 : 920, exItt = itt > ittRed;
      this.n1[i].set(n1, 105, 106, exN1, Math.min(115, n1).toFixed(1), flash);
      this.n1[i].target(n1Tgt);
      this.itt[i].set(Math.min(itt, 1000), ittRed, starting ? 967 : ittRed, exItt, String(Math.round(Math.min(1100, itt))), flash);
      // amber idle tick (EI p16-17): ground idle 57 % (WOW, lever at idle), flight idle 65 % (airborne) - altitude effect not modelled
      const idleV = tla < 5 && n2 > 30 ? (wow ? 57 : 65) : NaN;
      this.n2[i].set(n2, 105, 106, exN2, Math.min(115, n2).toFixed(1), flash, idleV);
      // IGN (EI p21): igniters on;  START (EI p34): blue with the ATS valve open, amber on switch / valve miscompare
      this.ign[i].set(num(i === 0 ? ENG.IGN_L : ENG.IGN_R) > 0);
      const ats = num(i === 0 ? ENG.ATS_L : ENG.ATS_R) > 0.5;
      this.start[i].set(starting || ats, starting && !ats ? C.amber : C.cyan);
      this.vib[i].set(false);                                                     // no vibration data (> 0.9 in/s)
      // oil (EI p23-31, state tables simplified: no 90 s / 25 s timers; colours only with the engine running - INFERRED)
      const running = n2 > 50, oT = ev.oilT, oP = ev.oilP;
      let tb: [number, string][] = [], tc = C.white;
      if (running) {
        if (oT < -40) { tb = [[0, C.red]]; tc = C.red; } else if (oT < 16 && tla > 30) { tb = [[1, wow ? C.red : C.amber]]; tc = wow ? C.red : C.amber; }
        else if (oT > 143.5) { tb = [[3, C.amber], [4, C.red]]; tc = C.red; } else if (oT > 135.5) { tb = [[3, C.amber]]; tc = C.amber; }
      }
      this.oilT[i].set(oT, tb, tc);
      let pb: [number, string][] = [], pc = C.white;
      if (running) {
        if (oP < 20) { pb = [[0, C.red]]; pc = C.red; } else if (oP < 36) { pb = [[1, C.amber]]; pc = C.amber; }
        else if (oP > 220) { pb = [[3, C.red]]; pc = C.red; } else if (oP > 110) { pb = [[3, C.amber]]; pc = C.amber; }
      }
      this.oilP[i].set(oP, pb, pc);
      // FF lb/h; FQ = wing tank group, lb (FUEL p37).  v0.59: in the aircraft's units (EFB operator option), 10 lb / 5 kg steps
      this.ff[i].set(String(kg ? Math.round(ev.ff * 0.45359237 / 5) * 5 : Math.round(ev.ff / 10) * 10));
      // v0.54 (FqLogic): gauged white; gauging failed -> calculated in amber with 'C', or amber dashes if it failed before the start
      const fqd = fqDisplay(i, k => num(k), kg);
      this.fq[i].set(fqd.txt, fqd.amber ? C.amber : C.white);
    }
    // flight-phase / rating box (EI p33, TMJ 77 Fig. 25): TOGA / CLB / CRZ, single engine CONT / S-CL / S-CR.
    // v0.84 (the author 2026-10-19: 'I thought thats what the detents should be for' -> 'for now just make it follow lever position'): from
    // the thrust lever zone (TMJ 76 3.3 detents MAX CRUISE 44 / MAX CLIMB 52 / TAKE OFF 70 deg TLA): past MCL -> TOGA, MCR..MCL -> CLB,
    // MCR and below -> CRZ (0.5 deg tolerance at each detent, INFERRED); single engine = airborne with the other engine's N2 below
    // 50 %, the running engine's lever.  Was INFERRED from the flight state (ground / flaps / V/S).  The FADEC thrust still follows the
    // lever linearly - the rating schedule between the detents is the pinned throttle-detent item.
    const run = [e('TURB ENG N2', 0, 'percent') > 50, e('TURB ENG N2', 1, 'percent') > 50];
    const lv = [num(ENG.TLA_1), num(ENG.TLA_2)];
    const single = !wow && run[0] !== run[1];
    const lever = single ? lv[run[0] ? 0 : 1] : Math.max(lv[0], lv[1]);
    const zone = lever > tlaPct(52.5) ? 2 : (lever > tlaPct(44.5) ? 1 : 0);
    this.toga.set(true, undefined, (single ? ['S-CR', 'S-CL', 'CONT'] : ['CRZ', 'CLB', 'TOGA'])[zone]);
    const n1a = e('TURB ENG N1', 0, 'percent'), n1b = e('TURB ENG N1', 1, 'percent');
    this.nosync.set(e('TURB ENG N2', 0, 'percent') > 55 && e('TURB ENG N2', 1, 'percent') > 55 && Math.abs(n1a - n1b) > 5);
    // ------------------------------------------------------------ cabin (FC p95, AC p78)
    const ca = num(AIR.CAB_ALT), cr = num(AIR.CAB_RATE);
    this.cabAlt.set(String(Math.round(ca / 10) * 10), ca > 9500 ? C.red : C.white);
    this.cabRate.set(String(Math.round(Math.abs(cr) / 10) * 10));
    show(this.rateArrow, Math.abs(cr) >= 50);
    setA(this.rateArrow, 'transform', cr < 0 ? `rotate(180 ${X(0.7770).toFixed(1)} ${Y(0.5810).toFixed(1)})` : '');
    show(this.tempG, num(OHX.TEMP_CABIN_MAN) < 0.5);                              // temperature only in AUTO mode
    this.cabTemp.set(String(Math.round(num(AIR.T_CAB))));
    // ------------------------------------------------------------ trims
    const ail = num('AILERON TRIM PCT', 'percent over 100') * 100, rud = num('RUDDER TRIM PCT', 'percent over 100') * 100;
    const pit = (num('ELEVATOR TRIM PCT', 'percent over 100') + 1) * 50;            // 0 (ND) .. 100 % (NU), INFERRED
    const acx = X(0.7277), acy = Y(0.7275), ri = S(0.0886);
    const aa = Math.max(-60, Math.min(60, ail * 0.6));
    setA(this.ailPtr, 'transform', `translate(${acx.toFixed(1)},${(acy - ri + 2).toFixed(1)}) rotate(${aa.toFixed(1)} 0 ${(ri - 2).toFixed(1)})`);
    const rx = acx + Math.max(-100, Math.min(100, rud)) / 100 * (X(0.8370) - acx);
    setA(this.rudPtr, 'transform', `translate(${rx.toFixed(1)},${Y(0.7416).toFixed(1)})`);
    const py = Y(0.7640) - (Y(0.7640) - Y(0.6196)) * Math.max(0, Math.min(100, pit)) / 100;
    const inTo = wow && pit >= 30 && pit <= 70;
    setA(this.pitL, 'transform', `translate(${X(0.8671).toFixed(1)},${py.toFixed(1)})`); setA(this.pitL, 'fill', wow ? (inTo ? C.green : C.white) : C.white);
    setA(this.pitR, 'transform', `translate(${X(0.8766).toFixed(1)},${py.toFixed(1)})`); setA(this.pitR, 'fill', wow ? (inTo ? C.green : C.white) : C.white);
    show(this.toBand, wow);
    // ------------------------------------------------------------ spoilers / flaps (FC p95-96)
    // v0.21: ground spoilers only (SPOILERS LEFT / RIGHT POSITION include the spoileron deflection) - handle out and the side up
    const hdl = num('SPOILERS HANDLE POSITION', 'percent') > 5;
    // v0.26b: GndSpoilerLogic stages them (L:DO328_GSP_STATE 2 = inboard pair out, 3 = both); panels left to right OB, IB, IB, OB
    const gst = num('L:DO328_GSP_STATE'), ib = hdl && gst >= 2, ob = hdl && gst >= 3;
    [ob, ib, ib, ob].forEach((d, k) => show(this.spl[k], d));
    const fl = num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees'), fr = num('TRAILING EDGE FLAPS RIGHT ANGLE', 'degrees');
    const sel = [0, 12, 20, 32][Math.max(0, Math.min(3, Math.round(num('FLAPS HANDLE INDEX', 'number'))))];
    const amber = Math.abs(fl - fr) > 3 || Math.abs(fl - sel) > 0.7 || Math.abs(fr - sel) > 0.7;
    [fl, fr].forEach((a, k) => {
      const h = S(lerp(Math.max(0, a), [0, 12, 20, 32], [0, 0.027, 0.041, 0.054]));
      setA(this.flapBar[k], 'height', Math.max(0.5, h).toFixed(1)); setA(this.flapBar[k], 'fill', amber ? C.amber : C.cyan);
      this.flapDig[k].set(String(Math.round(Math.max(0, a))), amber ? C.amber : C.white);
    });
    this.updateCas(now);
  }

  /** CAS field: amber cautions on top, then blue status, newest first within a level (ordering INFERRED, sys/ref/eicas_main.md 3) */
  private updateCas(now: number): void {
    const seq = num(CAS.SEQ);
    if (seq !== this.lastSeq) {
      this.lastSeq = seq;
      for (let w = 0; w < CAS_WORDS; w++) { this.words[w] = num(CAS.word(w)); }
    }
    const all: number[] = [];
    for (let n = 0; n < CAS_TABLE.length; n++) {
      const on = (this.words[Math.floor(n / 30)] & (1 << (n % 30))) !== 0 && CAS_TABLE[n].l !== 'W';
      if (on) { if (!this.seen[n]) { this.seen[n] = now; } all.push(n); } else if (this.seen[n]) { delete this.seen[n]; }
    }
    // v1.32: both sides of a '1 - 2' message -> one 'X 1-2 Y' line on the '1' entry, timed as the newer of the two
    const isOn: Record<number, boolean> = {}; all.forEach(n => { isOn[n] = true; });
    const both = (n: number): boolean => PAIR2[n] !== undefined && !!isOn[PAIR2[n]];
    const folded: Record<number, boolean> = {}; all.forEach(n => { if (both(n)) { folded[PAIR2[n]] = true; } });
    const act = all.filter(n => !folded[n]);
    const ts = (n: number): number => both(n) ? Math.max(this.seen[n], this.seen[PAIR2[n]]) : this.seen[n];
    act.sort((a, b) => {
      const la = CAS_TABLE[a].l === 'C' ? 0 : 1, lb = CAS_TABLE[b].l === 'C' ? 0 : 1;
      return la !== lb ? la - lb : (ts(b) - ts(a)) || (a - b);
    });
    const nLines = act.length + 1;                                             // messages + the END marker line (always shown)
    this.nMsgs = nLines;
    this.scroll = Math.max(0, Math.min(this.scroll, nLines - 15));
    let endRow = -1;
    for (let k = 0; k < 15; k++) {
      const i = k + this.scroll, n = act[i];
      if (n === undefined) { setT(this.casLines[k], ''); if (i === act.length) { endRow = k; } continue; }
      setT(this.casLines[k], both(n) ? PAIR_T[n] : CAS_TABLE[n].t); setA(this.casLines[k], 'fill', CAS_TABLE[n].l === 'C' ? C.amber : C.cyan);
    }
    show(this.endT, endRow >= 0);
    if (endRow >= 0) { setA(this.endT, 'y', String(Y(0.0335 + endRow * 0.02846))); }
    const up = Math.min(this.scroll, act.length), dn = Math.max(0, act.length - 15 - this.scroll);   // message counts (END is not a message)
    show(this.upG, up > 0); setT(this.upN, String(up)); show(this.dnG, dn > 0); setT(this.dnN, String(dn));
  }
  /** knob in MSG mode: scroll the message list one line per detent */
  public scrollBy(d: number): void { this.scroll = Math.max(0, Math.min(this.scroll + d, Math.max(0, this.nMsgs - 15))); }
}
export { FS, LW };
