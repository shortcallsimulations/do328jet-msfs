/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD SYSTEM 3/3 -> CPCS/OXYGEN synoptic (page pass, 2026-10-07).
// Geometry: TMJ Oxygen Fig. 19 (two cylinders, colour) measured on page_cpcs_oxy2_active.png; oxygen fill rules: TMJ Oxygen p27 inset;
// logic: sys/ref/pages_sys23.md section 4 (T-AC p79, F-AC p5-10, T-OX p25-27, F-OX p2).  INFERRED points are marked.
import { SysPage } from '../SysPages';
import { AIR, CPCS, OXY } from '../../shared/LVars';
import { Annun, C, Readout, S, X, Y, line, num, poly, rect, setA, show, svg, text } from '../DuKit';

// ---- v0.50: values from the systems host (AirLogic -> CpcsLogic / OxyLogic)
const OXY_QTY = [OXY.QTY_1, OXY.QTY_2], OXY_QTY_FAIL = [OXY.QTY_FAIL_1, OXY.QTY_FAIL_2];

// ---- scales (normalised y on the art, sys/ref/pages_sys23.md 4.2, re-measured on page_cpcs_oxy2_active.png)
const clampN = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v));
const altY = (ft: number): number => clampN(0.5077 - 0.0249 * ft / 1000, 0.128, 0.532);      // 0 ft 0.508, 8000 0.307, 9500 0.271
const dpY = (psi: number): number => clampN(0.506 - 0.05043 * psi, 0.128, 0.537);             // 6.9 psi 0.158, -0.2 0.516
const rateY = (fpm: number): number => clampN(0.330 - 0.081 * fpm / 1000, 0.128, 0.532);      // 0.0405 per 500 fpm, +-2500 at the ends
const OXY_Y: [number, number][] = [[0, 0.855], [20, 0.8175], [80, 0.7032], [110, 0.624], [120, 0.601]];
const oxyY = (q: number): number => {
  const v = clampN(q, 0, 120);
  for (let i = 1; i < OXY_Y.length; i++) {
    const [q0, y0] = OXY_Y[i - 1], [q1, y1] = OXY_Y[i];
    if (v <= q1) { return y0 + (v - q0) / (q1 - q0) * (y1 - y0); }
  }
  return OXY_Y[OXY_Y.length - 1][1];
};

/** filled pointer triangle pointing left, tip at x; moved with a translate */
class Ptr {
  private e: SVGPolygonElement;
  constructor(p: Element, tip: number) {
    const w = S(0.0172), h = S(0.022);                       // 0.022 W x 0.022 H on the art, sized from H (shape-true)
    this.e = poly(p, [[tip, 0], [tip + w, -h / 2], [tip + w, h / 2]], { fill: C.white }) as SVGPolygonElement;
  }
  public set(yn: number, colour: string, on = true): void {
    show(this.e, on); setA(this.e, 'transform', `translate(0 ${Y(yn).toFixed(1)})`); setA(this.e, 'fill', colour);
  }
}

/** oxygen cylinder tape: amber 110-120 bracket, white box 80-110, amber 0-80 line, zone fills, pointer, red FAIL cross */
class OxyTape {
  private fLow: SVGRectElement; private fRed: SVGRectElement; private fHigh: SVGRectElement;
  private ptr: Ptr; private cross: SVGGElement;
  private box: Readout; private fail: Annun;
  constructor(p: Element, private xl: number, private xr: number, title: string, tx: number, ptrTip: number,
    box: [number, number], pct: number, failBox: [number, number]) {
    const g = svg('g', {}, p), lw = Math.max(2.5, S(0.0034)), fs = S(0.026);
    text(g, X(tx), Y(0.578), title, { anchor: 'middle', size: fs });
    const x0 = X(xl), x1 = X(xr);
    // zone fills behind the outline (T-OX p27 inset): 0-80 amber (0-20 red at <= 20 %), 110-120 in the value colour
    this.fLow = rect(g, x0, Y(0.7032), x1 - x0, Y(0.855) - Y(0.7032), { fill: C.amber });
    this.fRed = rect(g, x0, Y(0.8175), x1 - x0, Y(0.855) - Y(0.8175), { fill: C.red });
    this.fHigh = rect(g, x0, Y(0.601), x1 - x0, Y(0.624) - Y(0.601), { fill: C.amber });
    const yA = Y(0.601), yB = Y(0.624), yC = Y(0.7032), yD = Y(0.855);
    line(g, x0, yB, x0, yC, C.white, lw); line(g, x1, yB, x1, yC, C.white, lw);           // white box 80-110 %
    line(g, x1, yA, x1, yB, C.amber, lw); line(g, x1, yC, x1, yD, C.amber, lw);           // amber scale line 110-120 / 0-80 %
    for (const y of [yA, yB, yC, yD]) { line(g, x0 - lw / 2, y, x1 + lw / 2, y, C.amber, lw); }
    this.ptr = new Ptr(g, X(ptrTip));
    // FAIL: red X across the quantity scale (T-OX p25) - size INFERRED (scale height, column width + 0.012 W each side)
    this.cross = svg('g', {}, g);
    const cx0 = X(xl - 0.012), cx1 = X(xr + 0.012);
    line(this.cross, cx0, yA, cx1, yD, C.red, lw); line(this.cross, cx0, yD, cx1, yA, C.red, lw);
    this.box = new Readout(g, X(box[0]), Y(0.679), X(box[1]), Y(0.710), C.cyan, fs);
    text(g, X(pct), Y(0.695), '%', { anchor: 'middle', size: fs });
    this.fail = new Annun(g, X(failBox[0]), Y(0.715), X(failBox[1]), Y(0.748), 'FAIL', C.amber, fs);
  }
  public set(q: number, failed: boolean): void {
    const qi = Math.round(q);
    // colour bands (T-OX p25): 0-20 red, 21-80 amber, 81-110 white, 111-120 amber, >= 121 red
    const col = qi <= 20 ? C.red : (qi <= 80 ? C.amber : (qi <= 110 ? C.white : (qi <= 120 ? C.amber : C.red)));
    this.fail.set(failed); show(this.cross, failed);
    if (failed) {                                            // INFERRED: amber dashes, no pointer, no fill
      this.box.set('---', C.amber); this.ptr.set(oxyY(0), C.white, false);
      show(this.fLow, false); show(this.fRed, false); show(this.fHigh, false); return;
    }
    this.box.set(String(Math.max(0, qi)), col);
    this.ptr.set(oxyY(qi), col);
    // INFERRED fill rule: <= 80 -> 0-80 amber (0-20 red at <= 20 %); > 110 -> 110-120 in the value colour
    show(this.fLow, qi <= 80);
    if (qi <= 80) { setA(this.fLow, 'height', ((qi <= 20 ? Y(0.8175) : Y(0.855)) - Y(0.7032)).toFixed(1)); }
    show(this.fRed, qi <= 20);
    show(this.fHigh, qi > 110); setA(this.fHigh, 'fill', col === C.red ? C.red : C.amber);
  }
}

export class CpcsPage implements SysPage {
  public g: SVGGElement;
  private alt: Readout; private dp: Readout; private rate: Readout; private elev: Readout;
  private altPtr: Ptr; private dpPtr: Ptr; private ratePtr: Ptr;
  private arrUp: SVGGElement; private arrDn: SVGGElement;
  private mode: Annun; private autoFail: Annun; private miscomp: Annun;
  private oxy: OxyTape[] = [];
  private pax: Annun; private crewLow: Annun; private paxLow: Annun; private dropOut: Annun;

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p), lw = Math.max(2.5, S(0.0034)), fs = S(0.026);
    const vl = (x: number, y0: number, y1: number, c: string): void => { line(g, X(x), Y(y0), X(x), Y(y1), c, lw); };
    const tick = (x0: number, x1: number, y: number, c: string, w = lw): void => { line(g, X(x0) - lw / 2, Y(y), X(x1) + lw / 2, Y(y), c, w); };
    // ---------------------------------------------------------------- titles (P1-P3)
    text(g, X(0.200), Y(0.030), 'CABIN', { anchor: 'middle', size: fs });
    text(g, X(0.200), Y(0.060), 'ALTITUDE', { anchor: 'middle', size: fs });
    text(g, X(0.437), Y(0.047), 'DIFF PRSS', { anchor: 'middle', size: fs });
    text(g, X(0.646), Y(0.047), 'CABIN RATE', { anchor: 'middle', size: fs });
    // ---------------------------------------------------------------- readouts (P4-P6)
    this.alt = new Readout(g, X(0.121), Y(0.088), X(0.235), Y(0.120), C.cyan, fs);
    text(g, X(0.239), Y(0.104), 'FT', { size: fs });
    this.dp = new Readout(g, X(0.358), Y(0.088), X(0.469), Y(0.120), C.cyan, fs);
    text(g, X(0.472), Y(0.104), 'PSI', { size: fs });
    this.rate = new Readout(g, X(0.553), Y(0.088), X(0.662), Y(0.120), C.cyan, fs);
    text(g, X(0.666), Y(0.104), 'FPM', { size: fs });
    // climb / descent arrow inside the rate box (x 0.566): shaft + filled head
    const ax = X(0.566), aw = Math.max(2, S(0.003)), hh = S(0.010), hw = S(0.006);
    this.arrUp = svg('g', {}, g); this.arrDn = svg('g', {}, g);
    line(this.arrUp, ax, Y(0.094) + hh * 0.8, ax, Y(0.115), C.white, aw);
    poly(this.arrUp, [[ax, Y(0.093)], [ax - hw, Y(0.093) + hh], [ax + hw, Y(0.093) + hh]], { fill: C.white });
    line(this.arrDn, ax, Y(0.093), ax, Y(0.114) - hh * 0.8, C.white, aw);
    poly(this.arrDn, [[ax, Y(0.115)], [ax - hw, Y(0.115) - hh], [ax + hw, Y(0.115) - hh]], { fill: C.white });

    // ---------------------------------------------------------------- cabin altitude tape (P7): red 9500-15000, white box -1500..9500
    const a0 = 0.149, a1 = 0.176;
    vl(a1, 0.128, 0.271, C.red);
    vl(a0, 0.271, 0.532, C.white); vl(a1, 0.271, 0.532, C.white);
    tick(a0, a1, 0.532, C.white); tick(a0, a1, 0.3069, C.white); tick(a0, a1, 0.5077, C.white);
    tick(a0, a1, 0.128, C.red); tick(a0, a1, 0.271, C.red);
    text(g, X(0.124), Y(0.508), '0', { anchor: 'middle', size: fs });
    this.altPtr = new Ptr(g, X(0.180));
    // ---------------------------------------------------------------- diff pressure tape (P8): amber 6.9-7.5 / -0.5..-0.2, white box
    const d0 = 0.3866, d1 = 0.4142;
    vl(d0, 0.158, 0.5153, C.white); vl(d1, 0.158, 0.5153, C.white);
    vl(d1, 0.128, 0.158, C.amber); vl(d1, 0.5153, 0.537, C.amber);
    tick(d0, d1, 0.506, C.white); tick(d0, d1, 0.158, C.amber); tick(d0, d1, 0.5153, C.amber);
    tick(d0, d1, 0.128, C.red); tick(d0, d1, 0.537, C.red);
    text(g, X(0.360), Y(0.508), '0', { anchor: 'middle', size: fs });
    this.dpPtr = new Ptr(g, X(0.418));
    // ---------------------------------------------------------------- cabin rate tape (P9): white box +-1000, amber to +-2500, ticks / 500
    const r0 = 0.598, r1 = 0.6247;
    vl(r0, 0.249, 0.411, C.white); vl(r1, 0.249, 0.411, C.white);
    vl(r1, 0.128, 0.249, C.amber); vl(r1, 0.411, 0.532, C.amber);
    tick(r0, r1, 0.2895, C.white); tick(r0, r1, 0.3704, C.white); tick(r0, r1, 0.330, C.white, lw * 1.3);
    for (const y of [0.1685, 0.2088, 0.249, 0.411, 0.451, 0.4914]) { tick(r0, r1, y, C.amber); }
    tick(r0, r1, 0.128, C.red); tick(r0, r1, 0.532, C.red);
    text(g, X(0.565), Y(0.179), 'UP', { anchor: 'middle', size: fs });
    text(g, X(0.573), Y(0.330), '0', { anchor: 'middle', size: fs });
    text(g, X(0.565), Y(0.475), 'DN', { anchor: 'middle', size: fs });
    this.ratePtr = new Ptr(g, X(0.630));
    // ---------------------------------------------------------------- CTRL MODE, LAND ELEV (P10, P11), CPCS cautions (P12)
    text(g, X(0.882), Y(0.197), 'CTRL MODE', { anchor: 'middle', size: fs });
    this.mode = new Annun(g, X(0.808), Y(0.210), X(0.918), Y(0.241), 'AUTO', C.cyan, fs);
    text(g, X(0.883), Y(0.277), 'LAND ELEV', { anchor: 'middle', size: fs });
    this.elev = new Readout(g, X(0.808), Y(0.290), X(0.918), Y(0.321), C.cyan, fs);
    text(g, X(0.922), Y(0.306), 'FT', { size: fs });
    this.autoFail = new Annun(g, X(0.667), Y(0.375), X(0.965), Y(0.406), 'AUTO CTRL FAIL', C.amber, fs);
    this.miscomp = new Annun(g, X(0.667), Y(0.406), X(0.965), Y(0.437), 'MISCOMPARE', C.amber, fs);
    // ---------------------------------------------------------------- separator (P13), oxygen (P14-P19)
    line(g, X(0.072), Y(0.558), X(0.969), Y(0.558), C.cyan, Math.max(2, S(0.0028)));
    this.oxy.push(new OxyTape(g, 0.248, 0.2726, 'OXY QTY 1', 0.263, 0.276, [0.128, 0.193], 0.212, [0.125, 0.221]));
    this.oxy.push(new OxyTape(g, 0.5013, 0.5259, 'OXY QTY 2', 0.516, 0.5295, [0.381, 0.446], 0.472, [0.378, 0.474]));
    const sx0 = X(0.665), sx1 = X(0.978);
    this.pax = new Annun(g, sx0, Y(0.682), sx1, Y(0.715), 'PAX AUTO', C.cyan, fs);
    this.crewLow = new Annun(g, sx0, Y(0.715), sx1, Y(0.746), 'CREW PRSS LOW', C.red, fs);
    this.paxLow = new Annun(g, sx0, Y(0.746), sx1, Y(0.777), 'PAX PRSS LOW', C.red, fs);
    this.dropOut = new Annun(g, sx0, Y(0.777), sx1, Y(0.808), 'OXY DROP OUT AUTO', C.cyan, S(0.024));
  }

  public update(): void {
    // ---------------------------------------------------------------- cabin altitude: white -1500..9500, red above (T-AC p79, F-AC p9)
    const cab = num(AIR.CAB_ALT), dp = num(AIR.DP), rate = num(AIR.CAB_RATE);
    const altCol = cab > 9500 ? C.red : C.white;
    this.alt.set(String(Math.round(cab / 10) * 10), altCol);   // 10 ft resolution INFERRED
    this.altPtr.set(altY(cab), altCol);
    // ---------------------------------------------------------------- diff pressure: amber < -0.2 / > 6.9 psi (F-AC p5)
    const dpCol = dp < -0.2 || dp > 6.9 ? C.amber : C.white;
    this.dp.set((Math.abs(dp) < 0.005 ? 0 : dp).toFixed(2), dpCol);
    this.dpPtr.set(dpY(dp), dpCol);
    // ---------------------------------------------------------------- cabin rate: magnitude + arrow, amber beyond +-1000 fpm (F-AC p9)
    const r10 = Math.round(rate / 10) * 10, rCol = Math.abs(rate) > 1000 ? C.amber : C.white;
    this.rate.set(String(Math.abs(r10)), rCol);
    show(this.arrUp, r10 >= 0); show(this.arrDn, r10 < 0);
    this.ratePtr.set(rateY(rate), rCol);
    // ---------------------------------------------------------------- CTRL MODE / LAND ELEV
    const ph = Math.round(num(AIR.CPCS_PHASE)), man = ph === 5 || ph === 6;   // mode discrete open: MAN selected or controller unpowered
    this.mode.set(true, C.cyan, man ? 'MAN' : 'AUTO');
    const disp = Math.round(num(AIR.ELEV_DISP));             // 0 blank (MAN / no controller), 1 value, 2 not set, 3 power-up test, 4 fault code
    if (man || disp === 0) { this.elev.set('-----', C.white); }        // MAN: white dashes (T-AC p79, ecs_cpcs.md 7.1-7)
    else if (disp === 1) { this.elev.set(String(Math.round(num(AIR.LAND_ELEV))), C.green); }
    else if (disp === 3) { this.elev.set('88888', C.green); }
    else { this.elev.set('-----', disp === 2 ? C.white : C.amber); }   // not set: white; fault (invalid data): amber (F-AC p10)
    // ---------------------------------------------------------------- CPCS cautions
    this.autoFail.set(num(CPCS.AUTO_FAIL) > 0.5);
    this.miscomp.set(num(CPCS.MISCOMPARE) > 0.5);
    // ---------------------------------------------------------------- oxygen
    for (let i = 0; i < 2; i++) { this.oxy[i].set(num(OXY_QTY[i]), num(OXY_QTY_FAIL[i]) > 0.5); }
    const pax = Math.round(num(AIR.OXY_PAX));                // -1 blank (CB E5 / BUS 1 off), 0 OFF, 1 AUTO, 2 ON (solenoids open)
    this.pax.set(pax >= 0, C.cyan, pax === 2 ? 'PAX ON' : (pax === 1 ? 'PAX AUTO' : 'PAX OFF'));
    this.crewLow.set(num(OXY.CREW_LOW) > 0.5);
    this.paxLow.set(num(OXY.PAX_LOW) > 0.5);
    this.dropOut.set(num(OXY.DROP_OUT_AUTO) > 0.5);                  // F-OX p2: field > 13000 ft, altitude < 15000 ft, cabin > 9000 ft
  }
}
