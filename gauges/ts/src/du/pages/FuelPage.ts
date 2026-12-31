/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD SYSTEM 1/3 FUEL page: engine feed (filters, inlet pressure, engine / APU SOV), cross-feed, booster pumps, tank
// synoptic and quantities.  Pages pass, 2026-10-07.
// Geometry: sys/ref/pages_sys1.md section 4 (TMJ Fuel Fig. 26 colour = primary, FCOM FUEL page sheets), measured on the full crop
// (normalised art frame, DuKit X / Y); the tank block and everything below it is lifted by LIFT to clear the MFD menu (section 0.4).
// Logic: section 4.2.  The FUEL SET sub-menu (section 5) and the AUX tank option (section 6) are not built here.
import { engAdjust, personalities } from '../../shared/EngVar';
import { APU, ELEC, FUEL, LT, OH } from '../../shared/LVars';
import { C, Readout, S, X, Y, line, num, poly, rect, setA, setT, show, svg, text } from '../DuKit';
import { SysPage } from '../SysPages';
import { ffUnit, isKg, wUnit } from '../../shared/Units';

// ------------------------------------------------------------------------------------------------ L:vars with no source yet
const TANK_T = 'L:DO328_FUEL_TANK_T';              // NEW (no source yet) fuel temperature, LH outer tank sensor, deg C
const PRESEL = FUEL.PRESEL;                        // v0.51 RefuelLogic: refuel preselect, total lb (0 = not set: dashes)
const FILTER = 'L:DO328_FUEL_FILTER';              // NEW (no source yet) filter impending bypass: bit 1 = LH, bit 2 = RH
const SOV_FAIL = 'L:DO328_FUEL_SOV_FAIL';          // NEW (no source yet) SOV position disagree: bit 1 = LH eng, 2 = RH eng, 4 = APU
const QTY_FAIL = FUEL.QTY_FAIL;                    // v0.54 FqLogic: gauging failed, bit 1 = LH wing, bit 2 = RH wing

// ------------------------------------------------------------------------------------------------ constants
const LIFT = 0.013;                                // lower block lift (TANK TEMP box 0.886 -> 0.873, menu separator 0.882)
const GAL = { feed: 28.3, outer: 217.9, inner: 353.7 };   // US gal per wing (TCDS, msfs/make_cfg.py)
const FEED_LOW = 160, FEED_LVL = 180;              // lb: FEED TANK LOW (feeder digits amber); FUEL LEVEL LOW also below 180 lb feeder
const JET_ON = 8.5, INLET_LOW = 5;                 // psi: JETPMP on / fail threshold (FFU), engine inlet PRSS LOW (FFU)
const PALE = '#DCEFFC';                            // tank readout frames (sampled on FU26)
const CY = C.cyanA;                                // FUEL page cyan (59,187,239 on FU26)
const FS0 = S(0.026);
const LWL = Math.max(2.5, S(0.0034)), LWB = Math.max(2, S(0.0025));
const YL = (y: number): number => Y(y - LIFT);
const lerp = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};
const r5 = (v: number): number => Math.max(0, Math.round(v / 5) * 5);
// v0.59 (the author: LBS / KG operator option, shared/Units.ts): quantities stay in pounds inside; dw() turns a pound value into the shown one
let KG = false;
const dw = (lb: number): number => (KG ? r5(lb * 0.45359237) : r5(lb));

/** wing tank group (lb) -> feeder / outer / inner.  The sim has one tank per wing (legacy [FUEL] LEFT / RIGHT MAIN); the split is
 *  INFERRED: the feeder is kept full by the transfer jet pumps, the inner tank empties faster than the outer - fitted so both TMJ
 *  examples come out (FU26: 185 / 970 / 780, FCOM: 185 / 1275 / 1405). */
function split(w: number, lbGal: number): [number, number, number] {
  const cf = GAL.feed * lbGal, co = GAL.outer * lbGal, ci = GAL.inner * lbGal;
  const feed = Math.min(cf, Math.max(0, w)), r = Math.max(0, w - feed);
  const outer = Math.min(co, co * lerp(r / (co + ci), [0, 0.4595, 0.705, 1], [0, 0.668, 0.878, 1]));
  return [feed, outer, Math.max(0, Math.min(ci, r - outer))];
}

/** boxed message, black fill (hides the line it sits on), shown only while active (or always for status boxes) */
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

/** shut-off valve: circle (black inside, hides the line) + diametral bar; vertical = open (bar along the flow) */
class Sov {
  private c: SVGCircleElement; private bar: SVGLineElement; public fail: Msg;
  constructor(p: Element, private cx: number, private cy: number, private r: number, failBox: [number, number, number, number]) {
    const g = svg('g', {}, p);
    this.c = svg('circle', { cx, cy, r, fill: C.black, stroke: C.green, 'stroke-width': LWL }, g);
    this.bar = line(g, cx, cy - r, cx, cy + r, C.green, LWL);
    this.fail = new Msg(p, failBox[0], failBox[1], failBox[2], failBox[3], 'FAIL', C.amber);
  }
  public set(open: boolean, colour: string, fail: boolean): void {
    const { cx, cy, r } = this;
    setA(this.c, 'stroke', colour); setA(this.bar, 'stroke', colour);
    setA(this.bar, 'x1', open ? cx : cx - r); setA(this.bar, 'y1', open ? cy - r : cy); setA(this.bar, 'x2', open ? cx : cx + r); setA(this.bar, 'y2', open ? cy + r : cy);
    this.fail.set(fail);
  }
}

/** one wing tank group: outline, feeder / outer / inner cells with cyan fill, readouts (inner digits in a notch cut from the fill) */
class Wing {
  private fill: SVGPolygonElement[] = []; private box: SVGRectElement[] = []; private dig: SVGTextElement[] = [];
  private notch: SVGPolylineElement; private m: (x: number) => number;
  // cells (LH art x): feeder 0.060-0.173 (top = slope 0.656 -> 0.646), outer 0.173-0.315 (flat top 0.646), inner 0.315-0.490 (top 0.628)
  private cells = [[0.060, 0.173, 0.656, 0.646], [0.173, 0.315, 0.646, 0.646], [0.315, 0.490, 0.628, 0.628]];
  constructor(p: Element, private rh: boolean) {
    const g = svg('g', {}, p), m = this.m = (x: number): number => X(rh ? 1 - x : x), bot = YL(0.727);
    for (const _c of this.cells) { this.fill.push(poly(g, [], { fill: CY }) as SVGPolygonElement); }
    this.notch = svg('polyline', { points: '', fill: C.black, stroke: PALE, 'stroke-width': LWB, 'stroke-linejoin': 'miter' }, g);
    // outline + dividers (white)
    poly(g, [[m(0.060), bot], [m(0.060), YL(0.656)], [m(0.173), YL(0.646)], [m(0.315), YL(0.628)], [m(0.490), YL(0.628)], [m(0.490), bot]],
      { stroke: C.white, sw: LWL });
    line(g, m(0.173), YL(0.646), m(0.173), bot, C.white, LWL);
    line(g, m(0.173), YL(0.646), m(0.315), YL(0.646), C.white, LWL);
    line(g, m(0.315), YL(0.628), m(0.315), bot, C.white, LWL);
    // readouts: feeder and outer boxed, inner digits only
    const bx = [[0.084, 0.152], [0.193, 0.297]];
    bx.forEach(([a, b]) => {
      const x0 = Math.min(m(a), m(b)), x1 = Math.max(m(a), m(b));
      this.box.push(rect(g, x0, YL(0.673), x1 - x0, YL(0.709) - YL(0.673), { stroke: PALE, fill: C.black, sw: LWB }));
      this.dig.push(text(g, (x0 + x1) / 2, YL(0.691) + S(0.001), '', { anchor: 'middle', size: FS0 }));
    });
    this.dig.push(text(g, m(0.401), YL(0.689) + S(0.001), '', { anchor: 'middle', size: FS0 }));
  }
  /** q = [feeder, outer, inner] lb; mode 0 normal, 1 dashes (QTY FAIL before engine start), 2 synoptic deleted, 4 blue dashes with the
   *  fills kept (v0.54: QTY ACCUR, F-FU p7) */
  public set(q: [number, number, number], caps: [number, number, number], mode: number, feedCol: string): void {
    const m = this.m, bot = YL(0.727), lw = LWL / 2;
    this.cells.forEach(([a, b, ta, tb], k) => {
      const f = mode === 0 || mode === 4 ? Math.max(0, Math.min(1, q[k] / caps[k])) : 0;
      const ya = bot - (bot - YL(ta)) * f, yb = bot - (bot - YL(tb)) * f;     // linear in height (INFERRED)
      const xa = m(a) + (this.rh ? -lw : lw), xb = m(b) + (this.rh ? lw : -lw);
      const pts = f > 0.002 ? `${xa.toFixed(1)},${(bot - lw).toFixed(1)} ${xa.toFixed(1)},${(ya + lw).toFixed(1)} ${xb.toFixed(1)},${(yb + lw).toFixed(1)} ${xb.toFixed(1)},${(bot - lw).toFixed(1)}` : '';
      setA(this.fill[k], 'points', pts);
      if (k === 2) {
        // notch around the inner digits: open-top trapezoid from the fill level down to 0.709 (sides 0.24 W per H, FU26)
        const yn = YL(0.709), yf = Math.max(YL(0.628), ya);
        if (f > 0.002 && yf < yn - S(0.004)) {
          const d = (yn - yf) / (Y(1) - Y(0)) * 0.24, x0 = m(0.350), x1 = m(0.457);
          const sgn = this.rh ? -1 : 1, xd = (v: number): number => v * (X(1) - X(0));
          setA(this.notch, 'points', `${(x0 - sgn * xd(d)).toFixed(1)},${yf.toFixed(1)} ${x0.toFixed(1)},${yn.toFixed(1)} ${x1.toFixed(1)},${yn.toFixed(1)} ${(x1 + sgn * xd(d)).toFixed(1)},${yf.toFixed(1)}`);
          show(this.notch, true);
        } else { show(this.notch, false); }
      }
    });
    if (mode !== 0 && mode !== 4) { show(this.notch, false); }
    this.box.forEach(b => show(b, mode !== 2));
    this.dig.forEach((d, k) => {
      show(d, mode !== 2);
      setT(d, mode === 1 || mode === 4 ? '---' : String(dw(q[k]))); setA(d, 'fill', mode === 1 ? C.amber : mode === 4 ? C.cyan : (k === 0 ? feedCol : C.white));
    });
  }
}

// =================================================================================================== page
export class FuelPage implements SysPage {
  public g: SVGGElement;
  private ff: Readout[] = []; private used: Readout[] = [];
  private uLbl: SVGTextElement[] = []; private kgShown = false;               // v0.59: unit labels (LBS / KG)
  private filter: Msg[] = []; private prssLow: Msg[] = []; private sov: Sov[] = []; private apuSov: Sov;
  private elp: Msg[] = []; private jet: Msg[] = [];
  private xArrow: SVGGElement; private xBar: SVGLineElement; private xCirc: SVGCircleElement; private xFail: Msg; private xHead: SVGPolygonElement;
  private xShaft: SVGLineElement; private xc: [number, number] = [0, 0];
  private wings: Wing[] = []; private wq: Readout[] = []; private tot: Readout; private presel: Readout; private temp: Readout;
  private tAmber = false;

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    const tx = (x: number, y: number, t: string, anchor = 'middle', size = FS0): SVGTextElement => text(g, X(x), y, t, { anchor, size });
    const gl = (x1: number, y1: number, x2: number, y2: number): SVGLineElement => line(g, X(x1), y1, X(x2), y2, C.green, LWL);
    const arrow = (xn: number, apex: number): void => {
      const w = S(0.0282) / 2; poly(g, [[X(xn), Y(apex)], [X(xn) - w, Y(apex) + S(0.025)], [X(xn) + w, Y(apex) + S(0.025)]], { fill: C.green });
    };
    const r = S(0.032);

    // ------------------------------------------------------------ flow lines (static green, U5 / U9 / U11 / U13)
    for (const xn of [0.141, 0.859]) {
      const xa = xn < 0.5 ? xn : 1 - xn, slope = YL(0.656 + (0.646 - 0.656) * (xa - 0.060) / (0.173 - 0.060));
      gl(xn, Y(0.128), xn, slope); arrow(xn, 0.103);
    }
    gl(0.141, Y(0.487), 0.859, Y(0.487));
    poly(g, [[X(0.391), Y(0.487)], [X(0.391), Y(0.408)], [X(0.610), Y(0.408)], [X(0.610), Y(0.487)]], { stroke: C.green, sw: LWL, closed: false });
    gl(0.501, Y(0.408), 0.501, Y(0.262)); arrow(0.501, 0.237);
    tx(0.500, Y(0.4295), 'X-FEED'); tx(0.509, Y(0.233), 'APU', 'start');

    // ------------------------------------------------------------ engines: labels, FF / USED (U1-U3)
    tx(0.142, Y(0.0575), 'LH'); tx(0.142, Y(0.0865), 'ENG'); tx(0.860, Y(0.0575), 'RH'); tx(0.860, Y(0.0865), 'ENG');
    for (const [a, b] of [[0.327, 0.408], [0.603, 0.684]]) {
      this.ff.push(new Readout(g, X(a), Y(0.037), X(b), Y(0.067), CY, FS0));
      this.used.push(new Readout(g, X(a), Y(0.067), X(b), Y(0.100), CY, FS0));
    }
    tx(0.420, Y(0.0530), 'FF', 'start'); this.uLbl.push(tx(0.597, Y(0.0530), 'LBS/HR', 'end')); this.uLbl.push(tx(0.509, Y(0.0810), 'USED LBS'));

    // ------------------------------------------------------------ feed line boxes, SOVs, pumps (U6-U8, U10)
    for (const [a, b] of [[0.030, 0.253], [0.747, 0.970]]) {
      this.filter.push(new Msg(g, a, 0.192, b, 0.228, 'FILTER', C.amber));
      this.prssLow.push(new Msg(g, a, 0.260, b, 0.297, 'PRSS LOW', C.amber));
      this.elp.push(new Msg(g, a, 0.515, b, 0.550, 'ELPMP OFF', CY));
      this.jet.push(new Msg(g, a, 0.550, b, 0.584, 'JETPMP OFF', CY));
    }
    this.sov.push(new Sov(g, X(0.141), Y(0.372), r, [0.190, 0.347, 0.271, 0.377]), new Sov(g, X(0.859), Y(0.372), r, [0.729, 0.347, 0.810, 0.377]));
    this.apuSov = new Sov(g, X(0.501), Y(0.308), r, [0.540, 0.323, 0.618, 0.352]);

    // ------------------------------------------------------------ cross-feed valve (U12): circle + arrow (up = closed, left / right = feed)
    const [cx, cy] = this.xc = [X(0.501), Y(0.487)];
    this.xCirc = svg('circle', { cx, cy, r, fill: C.black, stroke: C.green, 'stroke-width': LWL }, g);
    this.xArrow = svg('g', {}, g);
    const apex = -(r - S(0.004)), base = apex + S(0.020), hw = S(0.0107);
    this.xShaft = line(this.xArrow, cx, cy + base, cx, cy + r, C.green, LWL);
    this.xHead = poly(this.xArrow, [[cx, cy + apex], [cx - hw, cy + base], [cx + hw, cy + base]], { fill: C.green }) as SVGPolygonElement;
    this.xBar = line(g, cx - r, cy, cx + r, cy, C.amber, LWL); show(this.xBar, false);
    this.xFail = new Msg(g, 0.386, 0.516, 0.466, 0.545, 'FAIL', C.amber);

    // ------------------------------------------------------------ tanks and quantities (U14-U21), lifted by LIFT
    this.wings.push(new Wing(g, false), new Wing(g, true));
    tx(0.499, YL(0.755), 'TOTAL QTY');
    this.wq.push(new Readout(g, X(0.271), YL(0.774), X(0.374), YL(0.812), CY, FS0), new Readout(g, X(0.627), YL(0.774), X(0.730), YL(0.812), CY, FS0));
    this.tot = new Readout(g, X(0.449), YL(0.774), X(0.552), YL(0.812), CY, FS0);
    this.uLbl.push(tx(0.229, YL(0.795), 'LBS'), tx(0.774, YL(0.795), 'LBS'));
    tx(0.440, YL(0.8295), 'PRESEL QTY', 'end');
    this.presel = new Readout(g, X(0.449), YL(0.812), X(0.552), YL(0.850), CY, FS0);
    this.uLbl.push(tx(0.565, YL(0.8310), 'LBS', 'start'));
    tx(0.437, YL(0.8680), 'TANK TEMP.', 'end');
    this.temp = new Readout(g, X(0.449), YL(0.850), X(0.552), YL(0.886), CY, FS0);
    tx(0.567, YL(0.8680), '°C', 'start');
  }

  public update(): void {
    KG = isKg(k => num(k));                                                // v0.59: aircraft weight units
    if (KG !== this.kgShown && this.uLbl.length === 5) {
      this.kgShown = KG; const u = wUnit(KG);
      setT(this.uLbl[0], ffUnit(KG)); setT(this.uLbl[1], 'USED ' + u); setT(this.uLbl[2], u); setT(this.uLbl[3], u); setT(this.uLbl[4], u);
    }
    const lbGal = num('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    const caps: [number, number, number] = [GAL.feed * lbGal, GAL.outer * lbGal, GAL.inner * lbGal];
    const lampTest = num(ELEC.LAMP_TEST) > 0.5;
    const sel = Math.round(num(OH.FUEL_XFEED_SEL)), xpos = num(FUEL.XFEED_POS), xOpen = xpos > 0.98, xFailed = num(FUEL.XFEED_FAIL) > 0.5;
    const sovFail = Math.round(num(SOV_FAIL)), qFail = Math.round(num(QTY_FAIL)), filt = Math.round(num(FILTER));
    const S2 = [
      { s: -1, n: 1, elpSw: OH.ELPMP_LH, auto: OH.FUEL_AUTO_LH, autoFail: LT.FUEL_AUTO_LH_FAIL, run: FUEL.ELPMP_L, jetSw: OH.JETPMP_LH, jetP: FUEL.JET_P_L, low: FUEL.LOW_L, q: 'FUEL LEFT QUANTITY', tq: [FUEL.Q_FEED_L, FUEL.Q_OUTER_L, FUEL.Q_INNER_L] },
      { s: 1, n: 2, elpSw: OH.ELPMP_RH, auto: OH.FUEL_AUTO_RH, autoFail: LT.FUEL_AUTO_RH_FAIL, run: FUEL.ELPMP_R, jetSw: OH.JETPMP_RH, jetP: FUEL.JET_P_R, low: FUEL.LOW_R, q: 'FUEL RIGHT QUANTITY', tq: [FUEL.Q_FEED_R, FUEL.Q_OUTER_R, FUEL.Q_INNER_R] },
    ];
    // booster supply per side: ELPMP running or jet pump outlet above the inlet-low limit
    const sup = S2.map(x => num(x.run) > 0.5 || num(x.jetP) >= INLET_LOW);
    const wingTxt: string[] = [], wingCol: string[] = [], wingLb: number[] = [];
    let totDash = false, totCalc = false;

    S2.forEach((x, i) => {
      const feedTo = sel === x.s && xpos > 0.02;                                  // this engine is fed from the other wing
      // FF / USED (U2)
      // v0.21: engine-to-engine variation (shared/EngVar.ts): same FF as the EICAS, USED scaled by the engine's fixed FF offset
      const n2raw = num(`TURB ENG N2:${x.n}`, 'percent');
      const ffv = engAdjust(i, { n1: 0, n2: n2raw, itt: 0, ff: num(`TURB ENG FUEL FLOW PPH:${x.n}`, 'pounds per hour'), oilT: 0, oilP: 0 }).ff;
      this.ff[i].set(String(dw(ffv)));
      // v0.51: FUEL SET > RESET USED keeps the sim's counter at the reset as a reference (cleared by an engine restart)
      const usedSim = num(`GENERAL ENG FUEL USED SINCE START:${x.n}`, 'pounds'), ref = num(i === 0 ? FUEL.USED_REF_1 : FUEL.USED_REF_2);
      this.used[i].set(String(Math.max(0, Math.round((usedSim >= ref ? usedSim - ref : usedSim) * (1 + personalities()[i].ff) * (KG ? 0.45359237 : 1)))));
      // FILTER (NEW source) / PRSS LOW: engine running without booster supply - own side, or the other side through the open x-feed
      // valve when this engine is the feed-to side (INFERRED: no inlet pressure is modelled)
      const n2 = num(`TURB ENG N2:${x.n}`, 'percent'), running = n2 > 50;
      this.filter[i].set((filt & (1 << i)) !== 0);
      this.prssLow[i].set(running && !sup[i] && !(feedTo && xOpen && sup[1 - i]));
      // engine SOV (U8): green vertical = open, amber horizontal = closed, amber + FAIL = disagree (bar at the actual position)
      const open = num(`GENERAL ENG FUEL VALVE:${x.n}`, 'bool') > 0.5, sf = (sovFail & (1 << i)) !== 0;
      this.sov[i].set(open, sf || !open ? C.amber : C.green, sf);
      // ELPMP (U10 row 1, FFU p10)
      const man = num(x.elpSw) > 0.5, auto = num(x.auto) > 0.5, run = num(x.run) > 0.5;
      const autoFail = num(x.autoFail) > 0.5 && !lampTest;
      if (run) { this.elp[i].set(true, (!man && !auto) || (man && feedTo) ? C.amber : CY, 'ELPMP ON'); }
      else if (man || autoFail) { this.elp[i].set(true, C.amber, 'ELPMP FAIL'); }
      else { this.elp[i].set(true, CY, 'ELPMP OFF'); }
      // JETPMP (U10 row 2): ON above 8.5 psi (amber when switched off or on the feed-to side), FAIL when on and below 8.5 psi
      const jOn = num(x.jetSw) > 0.5, jp = num(x.jetP);
      if (jp > JET_ON) { this.jet[i].set(true, !jOn || feedTo ? C.amber : CY, 'JETPMP ON'); }
      else if (jOn && !feedTo) { this.jet[i].set(true, C.amber, 'JETPMP FAIL'); }
      else { this.jet[i].set(true, CY, 'JETPMP OFF'); }
      // quantities (U16-U19): QTY FAIL before engine start -> amber dashes; after start -> amber 'C' + calculated value, synoptic
      // deleted (v0.54: FqLogic decides - FQ_MODE 0 gauged / 1 dashes / 2 calculated, also after an LMAN / RMAN entry); QTY ACCUR ->
      // blue dashes in the synoptic, the wing total is the processor's (attitude-sensitive) reading.
      // v0.51: the systems host keeps the feeder / outer / inner split (TankLogic); the fitted split is the fallback before it runs
      const w = num(x.q, 'gallons') * lbGal, tq = x.tq.map(k => num(k)) as [number, number, number];
      const q = tq[0] + tq[1] + tq[2] > 0.5 || w < 0.5 ? tq : split(w, lbGal), qr = q.map(r5) as [number, number, number];
      const wl = qr[0] + qr[1] + qr[2]; wingLb.push(wl);
      const fqMode = Math.round(num(i === 0 ? FUEL.FQ_MODE_L : FUEL.FQ_MODE_R)), fqv = num(i === 0 ? FUEL.FQ_L : FUEL.FQ_R);
      const accur = (Math.round(num(FUEL.QTY_ACCUR)) & (1 << i)) !== 0;
      const fail = (qFail & (1 << i)) !== 0 || fqMode !== 0, calc = num(FUEL.SHOW_CALC) > 0.5;
      const mode = fail ? (fqMode === 2 ? 2 : 1) : (calc ? 3 : 0);
      this.wings[i].set(q, caps, mode === 3 || mode === 0 ? (accur ? 4 : 0) : mode, q[0] < FEED_LOW ? C.amber : C.white);
      if (accur && mode === 0) { wingLb[wingLb.length - 1] = r5(fqv); }
      if (mode === 1) { wingTxt.push('----'); wingCol.push(C.amber); totDash = true; }
      else if (mode === 2) { const cl = r5(fqv); wingLb[wingLb.length - 1] = cl; wingTxt.push('C' + dw(cl)); wingCol.push(C.amber); totCalc = true; }
      else if (mode === 3) { const cl = r5(num(i === 0 ? FUEL.CALC_L : FUEL.CALC_R)); wingLb[wingLb.length - 1] = cl; wingTxt.push('C' + dw(cl)); wingCol.push(C.amber); totCalc = true; }   // FUEL SET CALC
      else { wingTxt.push(String(dw(wingLb[wingLb.length - 1]))); wingCol.push(num(x.low) > 0.5 || q[0] < FEED_LVL ? C.amber : C.white); }
    });
    this.wq.forEach((r, i) => r.set(wingTxt[i], wingCol[i]));
    const tot = dw(wingLb[0] + wingLb[1]);
    this.tot.set(totDash ? '----' : (totCalc ? 'C' + tot : String(tot)), totDash || totCalc ? C.amber : C.white);

    // ------------------------------------------------------------ APU SOV (U13): green vertical open, white horizontal closed, amber + FAIL
    const aOpen = num(APU.FUEL_SOV) > 0.5, aFail = (sovFail & 4) !== 0;
    this.apuSov.set(aOpen, aFail ? C.amber : (aOpen ? C.green : C.white), aFail);

    // ------------------------------------------------------------ cross-feed valve (U12, FFU p6)
    // closed: arrow up; open: arrow towards the fed engine (sel -1 = RH tanks -> LH engine: left); FAIL after 5 s (FuelLogic):
    // selected to a side but closed -> amber arrow up; selected closed but open -> amber horizontal bar (no direction, INFERRED)
    const [cx, cy] = this.xc;
    const openIllegal = xFailed && sel === 0;
    const col = xFailed ? C.amber : C.green;
    const ang = xOpen && sel !== 0 ? (sel < 0 ? -90 : 90) : 0;
    show(this.xArrow, !openIllegal); show(this.xBar, openIllegal);
    setA(this.xArrow, 'transform', `rotate(${ang} ${cx.toFixed(1)} ${cy.toFixed(1)})`);
    setA(this.xShaft, 'stroke', col); setA(this.xHead, 'fill', col); setA(this.xCirc, 'stroke', col);
    this.xFail.set(xFailed);

    // ------------------------------------------------------------ PRESEL QTY, TANK TEMP (U20, U21)
    const ps = num(PRESEL);
    this.presel.set(ps > 0 ? String(Math.round(KG ? ps * 0.45359237 : ps)) : '----');
    const t = num(TANK_T);
    if (t < -38 || t > 55) { this.tAmber = true; } else if (t >= -36 && t <= 53) { this.tAmber = false; }   // hysteresis between
    this.temp.set(String(Math.round(t)), this.tAmber ? C.amber : C.white);
  }
}
