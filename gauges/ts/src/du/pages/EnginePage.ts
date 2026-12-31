/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD ENGINE page (SYSTEM 1/3), page pass 2026-10-07.
// Layout: colour handout 328-300 p.18 (CH18 engine page) + FCOM Engines p.4 (B/W) - spec sys/ref/pages_sys1.md section 3.
// Logic: TMJ Engine Indication (EI) p.12-35 (N1 / N2 / ITT / oil / VIB / START / exceedances), TMJ Starting p.21-22 (IGN / START),
// FCOM Fuel p.7-8, 12 (PRSS LOW, fuel SOV), FCOM Engines p.2 (FADEC status).  Coordinates: normalised art frame (DuKit X / Y).
// Engine reads are the same as the EICAS (EicasPage.ts): N1 / N2 fall back to the CORRECTED values while the sim starter motors the
// engine, ITT 'celsius', oil 'celsius' / 'psi', fuel flow 'pounds per hour'.
import { engAdjust } from '../../shared/EngVar';
import { ENG, FIRE, FUEL, tlaPct } from '../../shared/LVars';
import { C, Readout, S, X, Y, line, num, poly, rect, setA, setL, setT, show, svg, text } from '../DuKit';
import { SysPage } from '../SysPages';
import { ffUnit, isKg } from '../../shared/Units';

// ---------------------------------------------------------------------------------------------------- values with no source yet
const VIB_L = 'L:DO328_ENG_VIB_L', VIB_R = 'L:DO328_ENG_VIB_R';            // NEW (no source yet): engine vibration, in/s
const FADEC_L = 'L:DO328_ENG_FADEC_L', FADEC_R = 'L:DO328_ENG_FADEC_R';    // NEW (no source yet): 0 ok, 1 MINOR, 2 FAULT, 3 MAJOR
/** NEW (no source yet): exceedance latches recorded by the systems host (bit 0 N1, 1 ITT ZONE B, 2 ITT ZONE C, 3 N2, 4 OIL TEMP,
 *  5 OIL PRESS) - ORed with the latches this page records while it is displayed */
const EXC_L = 'L:DO328_ENG_EXCEED_L', EXC_R = 'L:DO328_ENG_EXCEED_R';
const EXC_RESET = 'L:DO328_ENG_EXCEED_RESET';                              // NEW (no source yet): written 1 by RESET EXCEEDANCES

// ---------------------------------------------------------------------------------------------------- limits (EI; CH18 issue 12 uses 100.4 / 100 %)
const N1_AMB = 105, N1_RED = 106, N1_EXC = 110;      // N1: white to 105 %, > 106 % or > 105 % for 20 s red; exceedance > 106 % 20 s / > 110 %
const N2_AMB = 105, N2_RED = 106, N2_EXC = 110;      // N2: as N1 (EI p16; exceedance thresholds as N1 - INFERRED)
const ITT_RED = 920, ITT_RED_START = 950;            // ITT: red > 920 C (> 950 C during start)
const TLA_HI = tlaPct(31.5);                          // TLA > 31.5 deg (v0.26b: lever % from the TMJ 76 TLA scale, was 30 INFERRED)
const SOV_FAIL_MS = 5000;                             // fuel SOV disagree time before FAIL (INFERRED)
const ELPMP_PSI = 20;                                 // electrical booster pump delivery pressure, psi (ESTIMATED)

const FSZ = S(0.026);                                 // text (cap ~0.019 H as CH18)
const LWS = Math.max(2.5, S(0.0034));                 // symbol lines
const SW = Math.max(2, S(0.0026));                    // scale lines
const lerp = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};

/** status box: black-filled frame + text, colours set separately (START keeps its cyan frame with amber text, EI p34) */
class Box {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string) {
    this.g = svg('g', {}, p);
    this.r = rect(this.g, X(x0), Y(y0), X(x1) - X(x0), Y(y1) - Y(y0), { stroke: colour, fill: C.black, sw: Math.max(2, S(0.0025)) });
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size: FSZ });
    show(this.g, false);
  }
  public set(on: boolean, frame?: string, txt?: string): void {
    show(this.g, on);
    if (frame) { setA(this.r, 'stroke', frame); }
    if (txt) { setA(this.t, 'fill', txt); }
  }
}

/** linear analog scale under a readout (VIB, OIL TEMP, OIL PRSS): static coloured segments, pop-up range blocks, triangle pointer */
class Scale {
  private ptr: SVGPolygonElement; private blocks: SVGRectElement[] = [];
  constructor(p: Element, private xs: number[], private vals: number[], yBase: number, yTop: number, ptrTop: number, ptrBot: number,
    kind: 'vib' | 'temp' | 'press') {
    const g = svg('g', {}, p);
    const x = (v: number): number => lerp(v, vals, xs), yb = Y(yBase), yt = Y(yTop);
    const seg = (v0: number, v1: number, col: string): void => { line(g, x(v0), yb, x(v1), yb, col, SW); };
    const up = (v: number, col: string, dx = 0): void => { line(g, x(v) + dx, yb + SW / 2, x(v) + dx, yt, col, SW); };
    const box = (v0: number, v1: number): void => { rect(g, x(v0), yt, x(v1) - x(v0), yb - yt, { stroke: C.white, sw: SW }); };
    if (kind === 'vib') {               // 0 | 1.3 | 2.0 in/s (EI Fig. 24)
      seg(0, 1.3, C.white); up(0, C.white); seg(1.3, 2, C.amber); up(1.3, C.amber); up(2, C.amber);
    } else if (kind === 'temp') {       // -54 | -40 | 16 | 135 | 143 | 150 C (EI Fig. 19, CH18)
      seg(-54, -40, C.red); up(-54, C.red); up(-40, C.red);
      seg(-40, 16, C.amber); seg(135, 143, C.amber);
      seg(143, 150, C.red); up(143, C.red); up(150, C.red);
      box(16, 135);
    } else {                            // 0 | 20 | 36 | 110 | 220 psid (CH18; EI Fig. 22 variant draws 0-20 amber)
      seg(0, 20, C.red); up(0, C.red); up(20, C.red);
      seg(20, 36, C.amber); seg(110, 220, C.amber); up(220, C.amber);
      box(36, 110);
    }
    for (let i = 0; i < vals.length - 1; i++) {           // pop-up range blocks ("bar pops up", EI p24 / p28-29)
      const b = rect(g, x(vals[i]), yt, x(vals[i + 1]) - x(vals[i]), yb - yt + SW / 2, { fill: C.amber });
      show(b, false); this.blocks.push(b);
    }
    const hw = S(0.0102), a = Y(ptrTop), b = Y(ptrBot);
    this.ptr = poly(g, [[0, a], [-hw, b], [hw, b]], { fill: C.white }) as SVGPolygonElement;
  }
  /** value, blocks to pop up ([segment index, colour]), pointer colour */
  public set(v: number, blocks: [number, string][], col: string): void {
    const x = lerp(Math.max(this.vals[0], Math.min(this.vals[this.vals.length - 1], v)), this.vals, this.xs);
    setA(this.ptr, 'transform', `translate(${x.toFixed(1)},0)`); setA(this.ptr, 'fill', col);
    this.blocks.forEach((bk, i) => { const hit = blocks.find(q => q[0] === i); show(bk, !!hit); if (hit) { setA(bk, 'fill', hit[1]); } });
  }
}

/** fuel shut-off valve: white circle, bar along the line = open, across = closed (FCOM Fuel p8 / p12) */
class Sov {
  private bar: SVGLineElement;
  constructor(p: Element, private cx: number, private cy: number, private r: number) {
    svg('circle', { cx, cy, r, fill: C.black, stroke: C.white, 'stroke-width': LWS }, p);
    this.bar = line(p, cx - r, cy, cx + r, cy, C.amber, LWS);
  }
  public set(open: boolean, colour: string): void {
    const { cx, cy, r } = this;
    if (open) { setA(this.bar, 'x1', cx); setA(this.bar, 'y1', cy - r); setA(this.bar, 'x2', cx); setA(this.bar, 'y2', cy + r); }
    else { setA(this.bar, 'x1', cx - r); setA(this.bar, 'y1', cy); setA(this.bar, 'x2', cx + r); setA(this.bar, 'y2', cy); }
    setA(this.bar, 'stroke', colour);
  }
}

const EXC_TEXT = ['ENGINE N1', 'ENG ITT ZONE B', 'ENG ITT ZONE C', 'ENGINE N2', 'ENGINE OIL TEMP', 'ENGINE OIL PRESS'];
const FADEC_TEXT = ['', 'FADEC MINOR', 'FADEC FAULT', 'FADEC MAJOR'];

export class EnginePage implements SysPage {
  public g: SVGGElement;
  private n1: Readout[] = []; private itt: Readout[] = []; private n2: Readout[] = []; private vib: Readout[] = [];
  private oilTd: Readout[] = []; private oilPd: Readout[] = []; private ff: Readout[] = [];
  private ffLbl!: SVGTextElement; private kgShown = false;                        // v0.59 LBS / KG
  private vibS: Scale[] = []; private oilT: Scale[] = []; private oilP: Scale[] = [];
  private ign: Box[] = []; private start: Box; private prssLow: Box[] = []; private sovFail: Box[] = []; private sov: Sov[] = [];
  private fadec: [SVGTextElement, SVGTextElement][] = []; private exc: [SVGTextElement, SVGTextElement][] = [];
  private since: Record<string, number> = {};          // condition timers (ms since true, 0 = false)
  private latch = [0, 0];                              // exceedances recorded while displayed (EXC_* bit layout)
  private itt920 = [0, 0]; private itt935 = [false, false];   // ITT zone C bookkeeping (excursion start, > 935 C for 20 s seen)

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    // ------------------------------------------------------------ N1 / ITT / N2 readouts (E1-E4)
    const rows: [number, number, string, string][] = [[0.039, 0.075, 'N1', '%'], [0.084, 0.120, 'ITT', 'C'], [0.131, 0.167, 'N2', '%']];
    rows.forEach(([y0, y1, lab, unit], k) => {
      const yc = Y((y0 + y1) / 2);
      text(g, X(0.285), yc, lab, { anchor: 'middle', size: FSZ });
      for (const dx of [0, 0.279]) {
        const ro = new Readout(g, X(0.079 + dx), Y(y0), X(0.187 + dx), Y(y1), C.cyanA, FSZ);
        text(g, X(0.194 + dx), yc, unit, { size: FSZ });
        (k === 0 ? this.n1 : k === 1 ? this.itt : this.n2).push(ro);
      }
    });
    // ------------------------------------------------------------ VIB (E5-E8)
    text(g, X(0.2795), Y(0.2775), 'VIB', { anchor: 'middle', size: FSZ });
    text(g, X(0.2795), Y(0.369), 'OIL', { anchor: 'middle', size: FSZ }); text(g, X(0.2795), Y(0.3975), 'TEMP', { anchor: 'middle', size: FSZ });
    text(g, X(0.2795), Y(0.459), 'OIL', { anchor: 'middle', size: FSZ }); text(g, X(0.2795), Y(0.4875), 'PRSS', { anchor: 'middle', size: FSZ });
    for (const [i, dx] of [[0, 0], [1, 0.309]] as [number, number][]) {
      const vbx = i === 0 ? [0.029, 0.102] : [0.337, 0.411];
      this.vib.push(new Readout(g, X(vbx[0]), Y(0.262), X(vbx[1]), Y(0.295), C.cyanA, FSZ));
      text(g, X(vbx[1] + 0.012), Y(0.2785), 'in/sec', { size: FSZ });
      this.vibS.push(new Scale(g, [0.033, 0.167, 0.216].map(v => X(v + dx)), [0, 1.3, 2], 0.310, 0.297, 0.312, 0.331, 'vib'));
      // OIL TEMP (E9-E12) / OIL PRSS (E13-E16)
      this.oilTd.push(new Readout(g, X(0.050 + dx), Y(0.352), X(0.158 + dx), Y(0.386), C.cyanA, FSZ));
      text(g, X(0.169 + dx), Y(0.369), 'C', { size: FSZ });
      this.oilT.push(new Scale(g, [0.0334, 0.0473, 0.0976, 0.196, 0.208, 0.2165].map(v => X(v + dx)), [-54, -40, 16, 135, 143, 150],
        0.4018, 0.3878, 0.4038, 0.4219, 'temp'));
      this.oilPd.push(new Readout(g, X(0.046 + dx), Y(0.435), X(0.154 + dx), Y(0.469), C.cyanA, FSZ));
      text(g, X(0.157 + dx), Y(0.452), 'PSI', { size: FSZ });
      this.oilP.push(new Scale(g, [0.0334, 0.0657, 0.0976, 0.196, 0.2165].map(v => X(v + dx)), [0, 20, 36, 110, 220],
        0.487, 0.474, 0.490, 0.507, 'press'));
    }
    // ------------------------------------------------------------ fuel feed column (E17-E24): green line drawn first, boxes on top
    for (const [i, lx] of [[0, 0.135], [1, 0.418]] as [number, number][]) {
      line(g, X(lx), Y(0.585), X(lx), Y(0.607), C.green, LWS);
      line(g, X(lx), Y(0.643), X(lx), Y(0.728), C.green, LWS);
      line(g, X(lx), Y(0.789), X(lx), Y(0.817), C.green, LWS);
      this.ign.push(new Box(g, i === 0 ? 0.096 : 0.379, 0.550, i === 0 ? 0.172 : 0.455, 0.585, 'IGN', C.cyanA));
      this.ff.push(new Readout(g, X(i === 0 ? 0.082 : 0.365), Y(0.607), X(i === 0 ? 0.191 : 0.474), Y(0.643), C.cyanA, FSZ));
      this.prssLow.push(new Box(g, i === 0 ? 0.041 : 0.324, 0.668, i === 0 ? 0.227 : 0.510, 0.704, 'PRSS LOW', C.amber));
      this.sov.push(new Sov(g, X(i === 0 ? 0.134 : 0.416), Y(0.758), S(0.031)));
      this.sovFail.push(new Box(g, i === 0 ? 0.007 : 0.450, 0.772, i === 0 ? 0.097 : 0.539, 0.808, 'FAIL', C.amber));
      text(g, X(i === 0 ? 0.1345 : 0.4175), Y(0.839), 'FUEL', { anchor: 'middle', size: FSZ });
    }
    this.start = new Box(g, 0.215, 0.550, 0.332, 0.585, 'START', C.cyanA);
    this.ffLbl = text(g, X(0.2775), Y(0.626), 'FF  LBS/HR', { anchor: 'middle', size: FSZ });
    // ------------------------------------------------------------ right half: FADEC status, EXCEEDANCES (E25-E29)
    const sep = Math.max(2, S(0.003));
    line(g, X(0.548), Y(0.016), X(0.548), Y(0.872), C.cyanA, sep);
    line(g, X(0.548), Y(0.121), X(0.928), Y(0.121), C.cyanA, sep);
    for (let k = 0; k < 2; k++) {
      const y = Y(0.0635 + k * 0.0285);
      this.fadec.push([text(g, X(0.564), y, '', { size: FSZ }), text(g, X(0.599), y, '', { size: FSZ })]);
    }
    text(g, X(0.564), Y(0.1415), 'EXCEEDANCES', { size: FSZ });
    for (let k = 0; k < 12; k++) {
      const y = Y(0.1865 + k * 0.0283);
      this.exc.push([text(g, X(0.564), y, '', { size: FSZ, fill: C.amber }), text(g, X(0.599), y, '', { size: FSZ, fill: C.amber })]);
    }
  }

  /** RESET EXCEEDANCES (SYSTEM 1/3 ENGINE pushed twice -> RESET, TMJ 31 Fig. 49): clears the recorded exceedances */
  public resetExceedances(): void { this.latch = [0, 0]; setL(EXC_RESET, 1); }

  /** ms a condition has been true (0 while false) */
  private held(k: string, cond: boolean, now: number): number {
    if (!cond) { this.since[k] = 0; return 0; }
    if (!this.since[k]) { this.since[k] = now; }
    return now - this.since[k];
  }

  public update(now: number, flash: boolean): void {
    const e = (v: string, i: number, u: string): number => num(`${v}:${i + 1}`, u);
    const wow = num('SIM ON GROUND', 'bool') > 0.5;
    const flashCol = (on: boolean, col: string): string => (on ? (flash ? C.red : C.black) : col);
    let startShow = false, startBad = false;
    const lbGal = num('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    const xOpen = num(FUEL.XFEED_POS) > 0.98;
    const feedP = (i: number): number => {          // tank-side delivery pressure: jet pump outlet or the electrical booster pump
      const q = num(i === 0 ? 'FUEL TANK LEFT MAIN QUANTITY' : 'FUEL TANK RIGHT MAIN QUANTITY', 'gallons') * lbGal;
      if (q < 5) { return 0; }
      return Math.max(num(i === 0 ? FUEL.JET_P_L : FUEL.JET_P_R), num(i === 0 ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5 ? ELPMP_PSI : 0);
    };
    const fp = [feedP(0), feedP(1)];
    for (let i = 0; i < 2; i++) {
      const L = i === 0, s = L ? 'L' : 'R';
      // speeds (same reads as the EICAS): corrected N1 / N2 only while the sim starter motors the engine
      const n1a = e('TURB ENG N1', i, 'percent'), n2a = e('TURB ENG N2', i, 'percent');
      const motoring = e('GENERAL ENG STARTER', i, 'bool') > 0.5;
      // v0.21: engine-to-engine variation (shared/EngVar.ts, the same offsets as the EICAS)
      const ev = engAdjust(i, {
        n1: n1a > 0.5 || !motoring ? n1a : e('TURB ENG CORRECTED N1', i, 'percent'), n2: n2a > 0.5 || !motoring ? n2a : e('TURB ENG CORRECTED N2', i, 'percent'),
        itt: e('TURB ENG ITT', i, 'celsius') + num(i === 0 ? ENG.ITT_ADD_1 : ENG.ITT_ADD_2),   // v1.83: + compressor-stall heat
        ff: e('TURB ENG FUEL FLOW PPH', i, 'pounds per hour'),
        oilT: e('GENERAL ENG OIL TEMPERATURE', i, 'celsius'), oilP: e('GENERAL ENG OIL PRESSURE', i, 'psi') });
      const n1 = ev.n1, n2 = ev.n2, itt = ev.itt;
      const st = Math.round(num(L ? ENG.START_L : ENG.START_R)), ats = num(L ? ENG.ATS_L : ENG.ATS_R) > 0.5;
      const starting = st > 0 || ats;
      const tla = num(L ? ENG.TLA_1 : ENG.TLA_2);                       // v0.26b: thrust lever % (FadecLogic)
      let exc = 0;
      // ---------------------------------------------------------- N1 / N2 / ITT digits (EI p12, p16, p18-19): red + flashing
      const n1Red = n1 > N1_RED || this.held('n1a' + s, n1 > N1_AMB, now) > 20000;
      const n2Red = n2 > N2_RED || this.held('n2a' + s, n2 > N2_AMB, now) > 20000;
      const ittLim = starting ? ITT_RED_START : ITT_RED, ittRed = itt > ittLim;
      this.n1[i].set(Math.max(0, Math.min(115, n1)).toFixed(1), flashCol(n1Red, C.white));
      this.n2[i].set(Math.max(0, Math.min(115, n2)).toFixed(1), flashCol(n2Red, C.white));
      this.itt[i].set(String(Math.round(Math.max(-60, Math.min(1100, itt)))), flashCol(ittRed, C.white));
      if (n1 > N1_EXC || this.held('n1e' + s, n1 > N1_RED, now) > 20000) { exc |= 1; }
      if (n2 > N2_EXC || this.held('n2e' + s, n2 > N2_RED, now) > 20000) { exc |= 8; }
      // ITT zone B = above the limit, zone C = > 935 C for > 20 s and > 5 min before back below 920 C (EI p20; split INFERRED)
      if (ittRed) { exc |= 2; }
      if (itt > ITT_RED) { if (!this.itt920[i]) { this.itt920[i] = now; } } else { this.itt920[i] = 0; this.itt935[i] = false; }
      if (this.held('itt935' + s, itt > 935, now) > 20000) { this.itt935[i] = true; }
      if (this.itt935[i] && this.itt920[i] && now - this.itt920[i] > 300000) { exc |= 4; }
      // ---------------------------------------------------------- VIB (EI Fig. 24): pointer amber above 1.3 in/s (INFERRED)
      const vib = Math.max(0, num(L ? VIB_L : VIB_R));
      this.vib[i].set(Math.min(5, vib).toFixed(1));
      this.vibS[i].set(vib, [], vib > 1.3 ? C.amber : C.white);
      // ---------------------------------------------------------- oil (EI p24, p28-31).  Colours only with the engine running or
      // starting (ATS = 1 / CUT-OFF qualifiers); engine at rest: white (INFERRED, as the EICAS)
      const running = n2 > 50 && !starting;
      const oT = ev.oilT, oP = ev.oilP;
      let tb: [number, string][] = [], tc = C.white;
      const tHi = this.held('oTh' + s, running && oT > 135.5 && oT <= 143.5, now);
      if (running) {
        if (oT < 16.5 && tla > TLA_HI) { tb = oT < -40.5 || wow ? [[0, C.red], [1, C.red]] : [[1, C.amber]]; tc = oT < -40.5 || wow ? C.red : C.amber; }
        else if (oT < -40.5) { tb = [[0, C.red]]; tc = C.red; }
        else if (oT > 143.5) { tb = [[3, C.red], [4, C.red]]; tc = C.red; }
        else if (oT > 135.5) { tb = [[3, tHi > 90000 ? C.red : C.amber]]; tc = tHi > 90000 ? C.red : C.amber; }
      }
      this.oilT[i].set(oT, tb, tc);
      this.oilTd[i].set(String(Math.round(Math.max(-54, Math.min(150, oT)))), tc);
      if (tc === C.red) { exc |= 16; }
      let pb: [number, string][] = [], pc = C.white;
      const pLo = this.held('oPl' + s, running && oP < 10.5, now), pMid = this.held('oPm' + s, running && oP >= 10.5 && oP < 20.5, now);
      const pHi = this.held('oPh' + s, running && oP > 110 && oP <= 220, now);
      if (starting && oP < 36 && n2 > 5) { pb = [[oP < 20.5 ? 0 : 1, C.amber]]; pc = C.amber; }   // start: amber bar pops up (ATS = 1)
      else if (running) {
        if (oP < 10.5) { if (pLo > 25000) { pb = [[0, C.red]]; pc = C.red; } else { pc = C.amber; } }
        else if (oP < 20.5) { if (pMid > 90000) { pb = [[0, C.red]]; pc = C.red; } else { pc = C.amber; } }
        else if (oP < 36) { pb = [[1, C.amber]]; pc = C.amber; }
        else if (oP > 220) { pb = [[3, C.red]]; pc = C.red; }
        else if (oP > 110) { const red = pHi > 90000 && oT > 16; pb = [[3, red ? C.red : C.amber]]; pc = red ? C.red : C.amber; }
      }
      this.oilP[i].set(oP, pb, pc);
      this.oilPd[i].set(String(Math.round(Math.max(0, Math.min(120, oP)))), pc);
      if (pc === C.red) { exc |= 32; }
      // ---------------------------------------------------------- IGN / START (EI p21, p34; TMJ Starting p21-22)
      this.ign[i].set(num(L ? ENG.IGN_L : ENG.IGN_R) > 0);
      if (st > 0 || ats) { startShow = true; }
      if ((st > 0 && st !== 3 && !ats) || (st === 3 && !ats) || (ats && st === 0)) { startBad = true; }
      // ---------------------------------------------------------- fuel flow, inlet pressure, SOV (FCOM Fuel p7-8, p12)
      const kg = isKg(k => num(k));                                          // v0.59: aircraft weight units
      if (i === 0 && kg !== this.kgShown) { this.kgShown = kg; setT(this.ffLbl, 'FF  ' + ffUnit(kg)); }
      this.ff[i].set(String(kg ? Math.round(ev.ff * 0.45359237 / 5) * 5 : Math.round(ev.ff / 10) * 10));
      const sovOpen = e('GENERAL ENG FUEL VALVE', i, 'bool') > 0.5;
      const sovCmd = num(L ? FIRE.LATCH_LH : FIRE.LATCH_RH) < 0.5 && num(L ? FIRE.ARM_LH : FIRE.ARM_RH) < 0.5;   // FireLogic
      const inlet = sovOpen ? Math.max(fp[i], xOpen ? fp[1 - i] : 0) : 0;
      this.prssLow[i].set(n2 >= 56 && inlet < 5);                   // < 5 psi, inhibited below 56 % N2
      const disagree = this.held('sov' + s, sovOpen !== sovCmd, now) > SOV_FAIL_MS;
      this.sov[i].set(sovOpen, sovOpen && sovCmd ? C.green : C.amber);
      this.sovFail[i].set(disagree);
      this.latch[i] |= exc;
    }
    this.start.set(startShow, C.cyanA, startBad ? C.amber : C.cyanA);
    // ------------------------------------------------------------ FADEC status lines (FEN p2): MINOR cyan, FAULT / MAJOR amber
    const fl: [string, number][] = [];
    for (const [sd, lv] of [['L', FADEC_L], ['R', FADEC_R]] as [string, string][]) {
      const f = Math.round(num(lv)); if (f >= 1 && f <= 3) { fl.push([sd, f]); }
    }
    this.fadec.forEach(([a, b], k) => {
      const it = fl[k], col = it && it[1] === 1 ? C.cyanA : C.amber;
      setT(a, it ? it[0] : ''); setT(b, it ? FADEC_TEXT[it[1]] : ''); setA(a, 'fill', col); setA(b, 'fill', col);
    });
    // ------------------------------------------------------------ exceedance list (latched, fixed order L then R)
    const ex = [this.latch[0] | Math.round(num(EXC_L)), this.latch[1] | Math.round(num(EXC_R))];
    const lines: [string, string][] = [];
    for (let i = 0; i < 2; i++) { for (let b = 0; b < 6; b++) { if (ex[i] & (1 << b)) { lines.push([i === 0 ? 'L' : 'R', EXC_TEXT[b]]); } } }
    this.exc.forEach(([a, b], k) => { setT(a, lines[k] ? lines[k][0] : ''); setT(b, lines[k] ? lines[k][1] : ''); });
  }
}
