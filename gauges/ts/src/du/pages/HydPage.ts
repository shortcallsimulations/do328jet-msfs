/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD SYSTEM 1/3 HYDR page: hydraulic systems A / B, brakes (BRK COV, E/P brake), emergency gear extension, NWS, PSEU,
// anti-skid and brake temperatures.  Pages pass, 2026-10-07.
// Geometry: sys/ref/pages_sys1.md section 2 (TMJ Landing Gear Fig. 79 = primary, TMJ Hydraulic Fig. 22, FCOM HYDR sheets), measured
// on the full crops (normalised art frame, DuKit X / Y).  Logic: section 2.2 / 2.3.  INFERRED / NEW (no source yet) marked below.
import { BUS } from '../../shared/ElecTopology';
import { BRK, GEARX, HYD, NWS, OH } from '../../shared/LVars';
import { C, Readout, S, X, Y, line, num, poly, rect, setA, setT, show, svg, text } from '../DuKit';
import { SysPage } from '../SysPages';

// ------------------------------------------------------------------------------------------------ v0.53: every input now has a source
// (HydLogic / GearLogic / BrakeLogic / NwsLogic, gear / hydraulics pass); PSEU failures are not modelled yet (PSEU_FAIL stays 0)
const PSEU_FAIL = 'L:DO328_GEAR_PSEU_FAIL';        // bits 1 SSA, 2 SSB, 4 MLG WOW, 8 NLG WOW, 16 LOCK, 32 BYPASS
const BRK_T = ['L:DO328_BRK_T_LOB', 'L:DO328_BRK_T_LIB', 'L:DO328_BRK_T_RIB', 'L:DO328_BRK_T_ROB'];  // deg C (BrakeLogic)

// ------------------------------------------------------------------------------------------------ limits (FCOM / TMJ, pages_sys1 2.2-2.3)
const P_LO = 1813, P_HI = 3189, P_MAX = 4351;      // psi: white band, amber outside, scale top 4351 psi = 300 bar (F-HYD p7)
const T_AMB = 102, T_AMB_RST = 98, T_RED = 135;    // hydraulic fluid deg C
const ACCU_LOW = 1958;                             // park / emergency brake accumulator, psi
const BT_AMB = 226, BT_MAINT = 415;                // brake temperature deg C

const FS0 = S(0.026), FSS = S(0.024);
const LWL = Math.max(2.5, S(0.0034));              // lines / outlines
const LWB = Math.max(2, S(0.0025));                // message boxes
const lerp = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};
const busOn = (b: keyof typeof BUS, lo: number, hi: number): boolean => { const v = num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts'); return v > lo && v < hi; };
const cbIn = (id: string): boolean => num(`L:DO328_OH_CB_${id}`) < 0.5;

/** segment with square caps (scale outlines: the colour changes along one edge must join without notches) */
function seg(p: Element, x1: number, y1: number, x2: number, y2: number, col: string, w = LWL): SVGLineElement {
  const l = line(p, x1, y1, x2, y2, col, w); l.setAttribute('stroke-linecap', 'square'); return l;
}

/** boxed message with a black fill (it hides the flow line it sits on); shown only while active */
class Msg {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string, size = FS0) {
    this.g = svg('g', {}, p);
    this.r = rect(this.g, X(x0), Y(y0), X(x1) - X(x0), Y(y1) - Y(y0), { stroke: colour, fill: C.black, sw: LWB });
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size });
    show(this.g, false);
  }
  public set(on: boolean, colour?: string, label?: string): void {
    show(this.g, on);
    if (!on) { return; }
    if (colour) { setA(this.r, 'stroke', colour); setA(this.t, 'fill', colour); }
    if (label !== undefined) { setT(this.t, label); }
  }
}

/** debounce: true once `cond` has held for `ms` (re-arms when it drops) */
class Deb {
  private t0 = -1;
  public on(cond: boolean, now: number, ms: number): boolean {
    if (!cond) { this.t0 = -1; return false; }
    if (this.t0 < 0) { this.t0 = now; }
    return now - this.t0 >= ms;
  }
}

// =================================================================================================== hydraulic system gauge
/** PRSS + TEMP double bargraph of one system (LG79: outline coloured per band, pointers outside, readouts beside).  dx = x offset of
 *  system B from system A (0.732). */
class HydGauge {
  private pPtr: SVGPolygonElement; private tPtr: SVGPolygonElement; private pBox: Readout; private tBox: Readout;
  private hi: { pLo: SVGRectElement; pHi: SVGRectElement; tAmb: SVGRectElement; tRed: SVGRectElement };
  private yP = [0.511, 0.4496, 0.399, 0.355];          // 0 / 1813 / 3189 / 4351 psi
  private yT = [0.511, 0.4023, 0.3762, 0.355];         // -40 / 102 / 135 / 160 deg C (white band starts at -40, INFERRED)
  private dLo = new Deb(); private dHi = new Deb(); private dT = new Deb(); private tAmb = false;
  constructor(p: Element, private dx: number, pBox: [number, number, number, number], tBox: [number, number, number, number],
    psiX: number, cX: number) {
    const g = svg('g', {}, p), x = (v: number): number => X(v + dx);
    const xL = x(0.1153), xPR = x(0.1313), xTL = x(0.1411), xR = x(0.1606), xMid = x(0.1366);
    const yt = Y(0.355), yb = Y(0.511), yP1 = Y(0.4496), yP2 = Y(0.399), yT1 = Y(0.4023), yT2 = Y(0.3762);
    // pressure: amber high band / white normal box / amber low band; temperature: red / amber / white
    seg(g, xL, yt, xMid, yt, C.amber); seg(g, xMid, yt, xR, yt, C.red);
    seg(g, xL, yt, xL, yP2, C.amber); seg(g, xL, yP1, xL, yb, C.amber); seg(g, xL, yb, xTL, yb, C.amber);
    seg(g, xL, yP2, xL, yP1, C.white); seg(g, xPR, yP2, xPR, yP1, C.white);
    seg(g, xL, yP2, xPR, yP2, C.amber); seg(g, xL, yP1, xPR, yP1, C.amber);
    seg(g, xR, yt, xR, yT2, C.red); seg(g, x(0.1387), yT2, xR, yT2, C.red);
    seg(g, xR, yT2, xR, yT1, C.amber); seg(g, xTL, yT1, xR, yT1, C.amber);
    seg(g, xTL, yT1, xTL, yb, C.white); seg(g, xR, yT1, xR, yb, C.white); seg(g, xTL, yb, xR, yb, C.white);
    // "analog scale expands to the high / low direction" (FHY): the band holding the pointer gets a closed heavy outline (INFERRED)
    const hl = (x0: number, y0: number, x1: number, y1: number, col: string): SVGRectElement => {
      const r = rect(g, x0, y0, x1 - x0, y1 - y0, { stroke: col, sw: LWL * 1.6 }); show(r, false); return r;
    };
    this.hi = { pLo: hl(xL, yP1, xPR, yb, C.amber), pHi: hl(xL, yt, xPR, yP2, C.amber), tAmb: hl(xTL, yT2, xR, yT1, C.amber), tRed: hl(xTL, yt, xR, yT2, C.red) };
    // pointers: pressure points right (left of the column), temperature points left (right of the column); 0.0196 H tall
    const pw = S(0.0105), ph = S(0.0196);
    const pa = x(0.1105), ta = x(0.1662);
    this.pPtr = poly(g, [[pa, 0], [pa - pw, -ph / 2], [pa - pw, ph / 2]], { fill: C.white }) as SVGPolygonElement;
    this.tPtr = poly(g, [[ta, 0], [ta + pw, -ph / 2], [ta + pw, ph / 2]], { fill: C.white }) as SVGPolygonElement;
    this.pBox = new Readout(g, X(pBox[0]), Y(pBox[1]), X(pBox[2]), Y(pBox[3]), C.cyan, FS0);
    this.tBox = new Readout(g, X(tBox[0]), Y(tBox[1]), X(tBox[2]), Y(tBox[3]), C.cyan, FS0);
    text(g, X(psiX), Y(0.4615), 'PSI', { anchor: 'middle', size: FS0 });
    text(g, X(cX), Y(0.4615), 'C', { anchor: 'middle', size: FS0 });
  }
  public set(p: number, t: number, now: number, inop = false): void {
    // pressure (HY-T p38-40): <= 1813 psi amber after 1 s, > 3189 psi amber after 2 s; v0.53: transducer invalid = amber INOP (F-HYD p7)
    const lo = this.dLo.on(p <= P_LO, now, 1000), hi = this.dHi.on(p > P_HI, now, 2000);
    const pc = lo || hi || inop ? C.amber : C.white;
    const py = Y(lerp(Math.max(0, Math.min(P_MAX, p)), [0, P_LO, P_HI, P_MAX], this.yP));
    setA(this.pPtr, 'transform', `translate(0,${py.toFixed(1)})`); setA(this.pPtr, 'fill', pc); show(this.pPtr, !inop);
    this.pBox.set(inop ? 'INOP' : String(Math.max(0, Math.round(p / 10) * 10)), pc);
    show(this.hi.pLo, lo); show(this.hi.pHi, hi);
    // temperature (HY-T p42): amber > 102 C for 1 s (resets below 98 C), red > 135 C
    if (this.dT.on(t > T_AMB, now, 1000)) { this.tAmb = true; } else if (t < T_AMB_RST) { this.tAmb = false; }
    const red = t > T_RED, tc = red ? C.red : (this.tAmb ? C.amber : C.white);
    const ty = Y(lerp(Math.max(-60, Math.min(160, t)), [-40, T_AMB, T_RED, 160], this.yT));
    setA(this.tPtr, 'transform', `translate(0,${ty.toFixed(1)})`); setA(this.tPtr, 'fill', tc);
    this.tBox.set(String(Math.round(t)), tc);
    show(this.hi.tAmb, this.tAmb && !red); show(this.hi.tRed, red);
  }
}

// =================================================================================================== brake temperature bar
/** one brake: white outline 0-225 C, amber bracket 225-250 C (closed on the pointer side), pointer, magenta trend vector, readout */
class BrkBar {
  private ptr: SVGPolygonElement; private trend: SVGRectElement; private cell: SVGRectElement; private box: Readout;
  private y = (v: number): number => Y(lerp(v, [0, 225, 250], [0.839, 0.700, 0.681]));
  private prevT = NaN; private prevNow = 0; public rate = 0;      // deg C per minute (smoothed)
  constructor(p: Element, x0n: number, x1n: number, private side: -1 | 1, boxN: [number, number]) {
    const g = svg('g', {}, p), x0 = X(x0n), x1 = X(x1n), yTop = Y(0.681), y225 = Y(0.700), yBot = Y(0.839);
    const sw = S(0.0062);                                              // trend strip width (0.007 W)
    this.trend = rect(g, side < 0 ? x0 - sw : x1, 0, sw, 0, { fill: C.magenta }); show(this.trend, false);
    this.cell = rect(g, x0, yTop, x1 - x0, y225 - yTop, { fill: C.amber }); show(this.cell, false);
    seg(g, x0, y225, x0, yBot, C.white); seg(g, x1, y225, x1, yBot, C.white); seg(g, x0, yBot, x1, yBot, C.white);
    seg(g, x0, yTop, x1, yTop, C.amber); seg(g, x0, y225, x1, y225, C.amber);          // bracket top + 225 C tick
    const xo = side < 0 ? x0 : x1; seg(g, xo, yTop, xo, y225, C.amber);
    const pw = S(0.0102), ph = S(0.0196), ax = side < 0 ? x0 - S(0.0015) : x1 + S(0.0015);
    this.ptr = poly(g, [[ax, 0], [ax + side * pw, -ph / 2], [ax + side * pw, ph / 2]], { fill: C.white }) as SVGPolygonElement;
    this.box = new Readout(g, X(boxN[0]), Y(0.707), X(boxN[1]), Y(0.739), C.cyan, FS0);
    text(g, X(boxN[1]) + S(0.010), Y(0.723), 'C', { size: FS0 });
  }
  /** returns [high (T or trend >= 226), invalid] */
  public set(t: number, valid: boolean, now: number): [boolean, boolean] {
    if (!valid) {
      this.box.set('---', C.amber); show(this.ptr, false); show(this.trend, false); show(this.cell, false); this.prevT = NaN;
      return [false, true];
    }
    // trend: dT/dt smoothed (time constant 3 s), deg C per minute
    if (!isNaN(this.prevT) && now > this.prevNow) {
      const dt = (now - this.prevNow) / 1000, inst = (t - this.prevT) / dt * 60, k = dt / (3 + dt);
      this.rate += (inst - this.rate) * k;
    }
    if (isNaN(this.prevT)) { this.rate = 0; }
    this.prevT = t; this.prevNow = now;
    const pred = t + this.rate, amber = t >= BT_AMB || pred >= BT_AMB;
    const yv = this.y(Math.max(0, Math.min(250, t))), yp = this.y(Math.max(0, Math.min(250, pred)));
    show(this.ptr, true); setA(this.ptr, 'transform', `translate(0,${yv.toFixed(1)})`); setA(this.ptr, 'fill', amber ? C.amber : C.white);
    const h = Math.abs(yp - yv);
    show(this.trend, h >= 1); setA(this.trend, 'y', Math.min(yv, yp).toFixed(1)); setA(this.trend, 'height', h.toFixed(1));
    show(this.cell, amber);                                            // amber cell filled while the pointer is amber (INFERRED)
    const c = Math.max(-55, Math.min(800, Math.round(t)));
    this.box.set(String(c), c >= BT_AMB ? C.amber : C.white);
    return [t > 225 || pred > 225, false];
  }
}

// =================================================================================================== page
export class HydPage implements SysPage {
  public g: SVGGElement;
  private gA: HydGauge; private gB: HydGauge;
  private pmp: Msg[][] = [];                          // [A, B][row 0 PMP INOP / FAIL, row 1 QTY LOW / FAIL, row 2 PMP OVHT]
  private stby: Msg;
  private altP: Readout; private normP: Readout; private altG: SVGGElement; private normG: SVGGElement;
  private cov: { circ: SVGCircleElement[]; bar: SVGLineElement[]; x: SVGGElement[] }; private covFail: Msg;
  private act: Msg; private actLink: SVGLineElement; private ldgAlt: SVGTextElement;
  private epSt: SVGTextElement; private accu: Msg;
  private nws: Msg[] = []; private proxi: Msg[] = []; private askid: Msg[] = []; private brkMsg: Msg;
  private bars: BrkBar[] = [];
  private covC: [number, number][] = []; private covR = 0;

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    const box = (x0: number, y0: number, x1: number, y1: number, col = C.white): SVGRectElement =>
      rect(g, X(x0), Y(y0), X(x1) - X(x0), Y(y1) - Y(y0), { stroke: col, sw: LWB });
    const tx = (x: number, y: number, t: string, size = FS0, fill: string = C.white): SVGTextElement => text(g, X(x), Y(y), t, { anchor: 'middle', size, fill });
    const gl = (x1: number, y1: number, x2: number, y2: number): SVGLineElement => line(g, X(x1), Y(y1), X(x2), Y(y2), C.green, LWL);

    // ------------------------------------------------------------ green distribution lines (static, H12)
    gl(0.136, 0.119, 0.136, 0.355); gl(0.136, 0.511, 0.136, 0.559);          // system A trunk
    gl(0.868, 0.192, 0.868, 0.355); gl(0.868, 0.511, 0.868, 0.559);          // system B trunk
    gl(0.136, 0.297, 0.309, 0.297); gl(0.409, 0.297, 0.868, 0.297);          // brake header
    gl(0.308, 0.163, 0.308, 0.208); gl(0.308, 0.281, 0.308, 0.297);          // ALT riser
    gl(0.410, 0.163, 0.410, 0.208); gl(0.410, 0.281, 0.410, 0.297);          // NORM riser
    gl(0.589, 0.178, 0.589, 0.297);                                          // E/P brake riser
    gl(0.731, 0.535, 0.868, 0.535); gl(0.731, 0.535, 0.731, 0.559); gl(0.731, 0.584, 0.731, 0.603);   // standby pump tap

    // ------------------------------------------------------------ consumer boxes and brakes (H1, H2, H10)
    box(0.020, 0.061, 0.242, 0.119);
    tx(0.131, 0.0765, 'LDG NORMAL'); tx(0.131, 0.1025, 'GNDSP OUTB');
    box(0.260, 0.061, 0.463, 0.163);
    line(g, X(0.260), Y(0.126), X(0.463), Y(0.126), C.white, LWB); line(g, X(0.360), Y(0.126), X(0.360), Y(0.163), C.white, LWB);
    tx(0.3615, 0.0815, 'NORMAL', S(0.029)); tx(0.3615, 0.1120, 'BRAKES', S(0.029));
    tx(0.310, 0.1450, 'ALT'); tx(0.4115, 0.1450, 'NORM');
    box(0.757, 0.061, 0.978, 0.192);
    this.ldgAlt = tx(0.8675, 0.0765, 'LDG ALT EXT', FSS);
    tx(0.8675, 0.1015, 'GNDSP INB', FSS); tx(0.8675, 0.1270, 'FLAPS', FSS); tx(0.8675, 0.1520, 'NWS', FSS); tx(0.8675, 0.1770, 'ROLL SPOILER', FSS);
    // emergency extension (H8): ACTIVATED + link to the system B box
    this.act = new Msg(g, 0.510, 0.063, 0.736, 0.088, 'ACTIVATED', C.amber);
    this.actLink = line(g, X(0.736), Y(0.0755), X(0.757), Y(0.0755), C.amber, LWB);
    // E/P-BRK (H9)
    box(0.510, 0.115, 0.712, 0.146); tx(0.611, 0.1310, 'E/P-BRK');
    rect(g, X(0.510), Y(0.146), X(0.712) - X(0.510), Y(0.178) - Y(0.146), { stroke: C.cyan, fill: C.black, sw: LWB });
    this.epSt = tx(0.611, 0.1625, 'OFF', FS0, C.cyan);
    this.accu = new Msg(g, 0.473, 0.224, 0.704, 0.249, 'ACCU PRSS LOW', C.amber, S(0.022));
    // brake supply readouts (H3-H5): only the active side is shown
    this.altG = svg('g', {}, g); this.normG = svg('g', {}, g);
    this.altP = new Readout(this.altG, X(0.215), Y(0.170), X(0.296), Y(0.199), C.cyan, FS0);
    this.normP = new Readout(this.normG, X(0.420), Y(0.170), X(0.501), Y(0.199), C.cyan, FS0);
    tx(0.361, 0.1800, 'PSI');
    // BRK COV block (H6, H7)
    rect(g, X(0.260), Y(0.208), X(0.462) - X(0.260), Y(0.281) - Y(0.208), { stroke: C.green, sw: LWL });
    this.covR = S(0.030); this.covC = [[X(0.308), Y(0.245)], [X(0.410), Y(0.245)]];
    this.cov = { circ: [], bar: [], x: [] };
    for (const [cx, cy] of this.covC) {
      this.cov.circ.push(svg('circle', { cx, cy, r: this.covR, fill: C.black, stroke: C.green, 'stroke-width': LWL }, g));
      this.cov.bar.push(line(g, cx, cy - this.covR, cx, cy + this.covR, C.green, LWL));
      const xg = svg('g', {}, g), d = this.covR * 0.62;
      line(xg, cx - d, cy - d, cx + d, cy + d, C.amber, LWL); line(xg, cx - d, cy + d, cx + d, cy - d, C.amber, LWL);
      show(xg, false); this.cov.x.push(xg);
    }
    this.covFail = new Msg(g, 0.165, 0.266, 0.251, 0.291, 'FAIL', C.amber);

    // ------------------------------------------------------------ system gauges (H13-H19)
    tx(0.0745, 0.3330, 'PRSS', S(0.028)); tx(0.1915, 0.3330, 'TEMP', S(0.028));
    tx(0.806, 0.3330, 'PRSS', S(0.028)); tx(0.923, 0.3330, 'TEMP', S(0.028));
    this.gA = new HydGauge(g, 0, [0.006, 0.413, 0.099, 0.453], [0.181, 0.412, 0.262, 0.452], 0.051, 0.209);
    this.gB = new HydGauge(g, 0.732, [0.738, 0.413, 0.830, 0.453], [0.913, 0.412, 0.993, 0.452], 0.783, 0.941);
    // pump / reservoir stacks (H20), standby pump (H21), system names (H22)
    const rows = [0.559, 0.584, 0.608, 0.630];
    for (const [x0, x1] of [[0.054, 0.217], [0.787, 0.950]]) {
      this.pmp.push([0, 1, 2].map(k => new Msg(g, x0, rows[k], x1, rows[k + 1], '', C.amber, S(0.022))));
    }
    this.stby = new Msg(g, 0.689, 0.559, 0.776, 0.584, 'STBY', C.cyan, S(0.023));
    tx(0.7315, 0.6185, 'STBY', FSS); tx(0.7315, 0.6440, 'PMP', FSS);
    tx(0.1365, 0.6570, 'SYSTEM A'); tx(0.8675, 0.6570, 'SYSTEM B');

    // ------------------------------------------------------------ NWS (H23), PROXI / PSEU (H24)
    this.nws.push(new Msg(g, 0.285, 0.319, 0.674, 0.354, 'NWS INOP', C.cyan), new Msg(g, 0.285, 0.354, 0.674, 0.390, 'NWS BYPASS FAIL', C.amber));
    const py = [0.406, 0.441, 0.477, 0.513, 0.550, 0.586, 0.622];
    ['PROXI SSA FAIL', 'PROXI SSB FAIL', 'PROXI MLG WOW FAIL', 'PROXI NLG WOW FAIL', 'PROXI LOCK FAIL', 'PROXI BYPASS FAIL']
      .forEach((t, k) => this.proxi.push(new Msg(g, 0.285, py[k], 0.674, py[k + 1], t, C.amber)));

    // ------------------------------------------------------------ brakes section (H25-H32)
    line(g, X(0.030), Y(0.673), X(0.980), Y(0.673), C.cyan, LWB);
    tx(0.073, 0.6905, 'LH'); tx(0.881, 0.6905, 'RH');
    this.bars.push(new BrkBar(g, 0.186, 0.209, -1, [0.055, 0.128]), new BrkBar(g, 0.222, 0.245, 1, [0.262, 0.333]),
      new BrkBar(g, 0.757, 0.780, -1, [0.627, 0.698]), new BrkBar(g, 0.793, 0.816, 1, [0.833, 0.903]));
    this.brkMsg = new Msg(g, 0.377, 0.704, 0.619, 0.733, 'BRK TEMP HIGH', C.amber);
    this.askid.push(new Msg(g, 0.285, 0.764, 0.674, 0.800, '', C.amber), new Msg(g, 0.285, 0.800, 0.674, 0.836, '', C.amber));
  }

  public update(now: number): void {
    const pA = num(HYD.P_A), pB = num(HYD.P_B);
    this.gA.set(pA, num(HYD.T_A), now, num(HYD.P_A_INOP) > 0.5); this.gB.set(pB, num(HYD.T_B), now, num(HYD.P_B_INOP) > 0.5);

    // ------------------------------------------------------------ main AC pumps (FHY p2-3; same INOP rule as the CAS HYD x PMP INOP)
    const ovht = Math.round(num(HYD.PMP_OVHT));
    const sys = [
      { sw: OH.HYD_SYS_A, src: HYD.PMP_A_SRC, fail: HYD.PMP_A_FAIL, res: HYD.RES_A, ov: 1 },
      { sw: OH.HYD_SYS_B, src: HYD.PMP_B_SRC, fail: HYD.PMP_B_FAIL, res: HYD.RES_B, ov: 2 },
    ];
    sys.forEach((s, i) => {
      const fail = num(s.fail) > 0.5, inop = !fail && (num(s.sw) < 0.5 || num(s.src) < 0.5);
      this.pmp[i][0].set(fail || inop, fail ? C.amber : C.cyan, fail ? 'PMP FAIL' : 'PMP INOP');
      const res = Math.round(num(s.res));
      this.pmp[i][1].set(res === 1 || res === 2, C.amber, res === 2 ? 'QTY FAIL' : 'QTY LOW');
      this.pmp[i][2].set((ovht & s.ov) !== 0, C.amber, 'PMP OVHT');
    });
    // standby DC pump (F-HYD p4, T-HYD p41): OFF / STBY / ON (AUTO) / CONT cyan, FAIL amber - HydLogic's monitor (v0.53)
    const st = Math.round(num(HYD.STBY_ST));
    this.stby.set(true, st === 4 ? C.amber : C.cyan, ['OFF', 'STBY', 'ON', 'CONT', 'FAIL'][st] || 'STBY');

    // ------------------------------------------------------------ brakes: change-over valve, supply pressure (FLG p9-15)
    const alt = Math.round(num(HYD.COV)) === 1, covFail = num(HYD.COV_FAIL) > 0.5;
    const covCol = covFail ? C.amber : (alt ? C.white : C.green);
    for (let k = 0; k < 2; k++) {                     // k 0 = ALT valve, 1 = NORM valve; bar along the flow (vertical) = open
      const open = k === 0 ? alt : !alt, [cx, cy] = this.covC[k], r = this.covR, b = this.cov.bar[k];
      setA(this.cov.circ[k], 'stroke', covCol); show(this.cov.x[k], covFail); show(b, !covFail);
      setA(b, 'stroke', covCol);
      setA(b, 'x1', open ? cx : cx - r); setA(b, 'y1', open ? cy - r : cy); setA(b, 'x2', open ? cx : cx + r); setA(b, 'y2', open ? cy + r : cy);
    }
    this.covFail.set(covFail);
    const supP = alt ? num(HYD.SUP_ALT) : num(HYD.SUP_NORM), supC = supP >= P_LO && supP <= P_HI ? C.white : C.amber;   // v0.53 transducers
    show(this.altG, alt); show(this.normG, !alt);
    (alt ? this.altP : this.normP).set(String(Math.max(0, Math.round(supP / 10) * 10)), supC);
    // park / emergency brake (H9, H11)
    const park = num(BRK.EP_ON) > 0.5;                // v0.53: park brake pressure switch, not the lever alone (T-LG p101, p104)
    setT(this.epSt, park ? 'ON' : 'OFF');
    this.accu.set(num(HYD.P_BRK) < ACCU_LOW);
    // emergency gear extension (H8, H10): lever pulled -> ACTIVATED and LDG ALT EXT amber
    const emer = num(GEARX.EMG) > 0.5;
    this.act.set(emer); show(this.actLink, emer); setA(this.ldgAlt, 'fill', emer ? C.amber : C.white);

    // ------------------------------------------------------------ NWS (FLG p11): INOP = NLG down-locked and NWS off; FAIL = ECU fault or
    // NWS on without power (CB C4 NWS on DC BUS 1); the 'NLG not down-locked' clause is only applied with NWS engaged (INFERRED)
    const nlgDn = num('GEAR CENTER POSITION', 'percent over 100') > 0.99, nwsOff = num(NWS.OFF) > 0.5, nf = Math.round(num(NWS.FAIL));
    const nFail = (nf & 1) !== 0, nInop = !nFail && nlgDn && nwsOff;      // v0.53: NwsLogic
    this.nws[0].set(nFail || nInop, nFail ? C.amber : C.cyan, nFail ? 'NWS FAIL' : 'NWS INOP');
    this.nws[1].set((nf & 2) !== 0);
    const pf = Math.round(num(PSEU_FAIL));
    this.proxi.forEach((m, k) => m.set((pf & (1 << k)) !== 0));
    // anti-skid (H32), BrakeLogic: 0 ok, 1 DEGR, 2 FAIL, 3 = 2 s power-up test (shown as FAIL, T-LG p66)
    const an = Math.round(num(BRK.ASKID_NORM)), aa = Math.round(num(BRK.ASKID_ALT));
    this.askid[0].set(an > 0, C.amber, an >= 2 ? 'NORM ANTI SKID FAIL' : 'NORM ANTI SKID DEGR');
    this.askid[1].set(aa > 0, C.amber, aa >= 2 ? 'ALT ANTISKID FAIL' : 'ALT ANTISKID DEGR');

    // ------------------------------------------------------------ brake temperatures (FLG p16-17)
    const tf = Math.round(num(BRK.T_FAIL));
    let high = false, inval = false, maint = num(BRK.MAINT) > 0.5;
    this.bars.forEach((b, k) => {
      const t = num(BRK_T[k]), [h, iv] = b.set(t, (tf & (1 << k)) === 0, now);
      high = high || h; inval = inval || iv; maint = maint || (!iv && t > BT_MAINT);
    });
    // one message slot: BRK TEMP HIGH > BRK TEMP FAIL > BRK MAINT (priority INFERRED)
    this.brkMsg.set(high || inval || maint, C.amber, high ? 'BRK TEMP HIGH' : (inval ? 'BRK TEMP FAIL' : 'BRK MAINT'));
  }
}
