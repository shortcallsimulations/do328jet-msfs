/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD FLIGHT CONTROL page (SYSTEM 1/3), page pass 2026-10-07.
// Layout: TMJ Flight Controls Fig. 69 (colour, p.27-96) - spec sys/ref/pages_sys1.md section 1; logic: TMJ Flight Controls CAS /
// FLT CTRL PAGE tables p.100-102, surface travel p.6 / 23 / 29, flaps p.59, spoilers p.73 / 84-85.  Coordinates: normalised art
// frame (DuKit X / Y), several re-measured on the Fig. 69 crop (trim ladders, arc, stacks).
// Surface sign conventions are the model's animation conventions (msfs/positions.py, doc/ref.md):
//   ELEVATOR DEFLECTION PCT  +100 = 30 deg up, -100 = 25 deg down        RUDDER DEFLECTION PCT  +100 = 24 deg right
//   AILERON LEFT DEFLECTION PCT  -100 = 30 deg up, +100 = 25 deg down    AILERON RIGHT DEFLECTION PCT  +100 = 30 deg up
//   roll spoilers rise with the up-going aileron from 13.3 % (4 deg) to 68 deg; ELEVATOR TRIM PCT +100 = tab 10 deg down (nose up)
import { C, Readout, S, X, Y, line, num, poly, rect, setA, setT, show, svg, text } from '../DuKit';
import { SysPage } from '../SysPages';

// ---------------------------------------------------------------------------------------------------- values with no source yet
const ELEV_DISC = 'L:DO328_FCTL_ELEV_DISC';      // NEW (no source yet): elevator disconnect unit activated (0/1)
const AIL_DISC = 'L:DO328_FCTL_AIL_DISC';        // NEW (no source yet): aileron disconnect unit activated (0/1)
/** NEW (no source yet): rudder limiter: 0 normal (spring tab locks > 160 kt, unlocks < 155 kt), 1 tab stuck unlocked, 2 tab stuck
 *  locked, 3 limiter failed (RUDDER LIMIT FAIL - MADC 1 / 2 disagree) */
const RUD_LIM_FAIL = 'L:DO328_FCTL_RUD_LIM_FAIL';
/** NEW (no source yet): pitch trim speed: 0 normal (FAST below 200 kt, SLOW above), 1 stuck FAST, 2 stuck SLOW */
const TRIM_SPD_FAIL = 'L:DO328_FCTL_TRIM_SPD_FAIL';
const PTRIM_DIFF = 'L:DO328_FCTL_PTRIM_DIFF';    // NEW (no source yet): RH minus LH elevator trim, ladder % (tab deg x 10); > 20 = ASYM
const FLAP_FAIL = 'L:DO328_FCTL_FLAP_FAIL';      // NEW (no source yet): flap control unit failed (FLAP CTRL FAIL)
const FLAP_ASYM = 'L:DO328_FCTL_FLAP_ASYM';      // NEW (no source yet): flap asymmetry detected by the FCU (also computed L/R > 3 deg)
/** NEW (no source yet): position transducer / proximity sensor failures (amber cross instead of the synoptic), bit mask:
 *  1 LH elev, 2 RH elev, 4 rudder, 8 LH ail, 16 RH ail, 32 LH roll spoiler, 64 RH roll spoiler, 128 LH flap, 256 RH flap,
 *  512 LH OB gnd spoiler, 1024 LH IB, 2048 RH IB, 4096 RH OB */
const SENS_FAIL = 'L:DO328_FCTL_SENS_FAIL';

const FSZ = S(0.027);                             // labels / box text (cap ~0.020 H as Fig. 69)
const LWS = Math.max(2.5, S(0.0034));             // lines
const lerp = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};
const clamp = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v));

/** status box: black-filled frame + text in one colour (shown only while active) */
class Box {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string) {
    this.g = svg('g', {}, p);
    this.r = rect(this.g, X(x0), Y(y0), X(x1) - X(x0), Y(y1) - Y(y0), { stroke: colour, fill: C.black, sw: Math.max(2, S(0.0025)) });
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size: FSZ });
    show(this.g, false);
  }
  public set(on: boolean, colour?: string, label?: string): void {
    show(this.g, on);
    if (colour) { setA(this.r, 'stroke', colour); setA(this.t, 'fill', colour); }
    if (label !== undefined) { setT(this.t, label); }
  }
}

/** cyan synoptic bar with a thin white outline + an amber cross shown instead of it on a sensor failure */
class Surf {
  public bar: SVGRectElement; private x: SVGGElement;
  constructor(p: Element, cross: [number, number, number, number]) {
    this.bar = rect(p, 0, 0, 0, 0, { fill: C.cyanA, stroke: C.white, sw: Math.max(1, S(0.0012)) });
    this.x = svg('g', {}, p);
    const [x0, y0, x1, y1] = cross, w = Math.max(2.5, S(0.0035));
    line(this.x, X(x0), Y(y0), X(x1), Y(y1), C.amber, w); line(this.x, X(x0), Y(y1), X(x1), Y(y0), C.amber, w);
    show(this.x, false);
  }
  /** raster rectangle (zero size hides the bar), fill colour, failed */
  public set(x0: number, y0: number, x1: number, y1: number, fill: string, failed: boolean): void {
    const w = Math.abs(x1 - x0), h = Math.abs(y1 - y0);
    setA(this.bar, 'x', Math.min(x0, x1).toFixed(1)); setA(this.bar, 'y', Math.min(y0, y1).toFixed(1));
    setA(this.bar, 'width', w.toFixed(1)); setA(this.bar, 'height', h.toFixed(1)); setA(this.bar, 'fill', fill);
    show(this.bar, !failed && w > 0.4 && h > 0.4); show(this.x, failed);
  }
}

// elevator trim ladder (Fig. 69, re-measured): rung y for ladder % (tab deg x 10): +100 .. 0 every 25 %, then -50 / -65 (ND)
const ET_PCT = [-65, -50, 0, 25, 50, 75, 100], ET_Y = [0.5729, 0.5543, 0.5303, 0.5019, 0.4728, 0.4434, 0.4135];
const ET_RAIL = [0.5231, 0.5377];
const TO_BAND = [-0.4, 0.4];                      // T/O trim range, ELEVATOR TRIM PCT (as CasLogic T/O CONF: 30-70 % of travel, INFERRED)
const etPct = (p: number): number => (p >= 0 ? p * 100 : p * 65);   // ELEVATOR TRIM PCT (-1..1) -> ladder % (tab +10 / -6.5 deg)
const AT_C: [number, number] = [0.3447, 0.5042], AT_RO = 0.0817, AT_RI = 0.0742, AT_MAX = 62;   // aileron trim arc
const RT_X = [0.2373, 0.4521], RT_Y = [0.5258, 0.5333];              // rudder trim ladder
const FLAP_DEG = [0, 12, 20, 32], FLAP_Y = [0.727, 0.780, 0.812, 0.863];

export class FltCtlPage implements SysPage {
  public g: SVGGElement;
  private elev: Surf[] = []; private ail: Surf[] = []; private rud: Surf; private roll: Surf[] = []; private gsp: Surf[] = [];
  private flap: Surf[] = []; private flapSel: SVGLineElement[] = []; private flapDig: Readout[] = [];
  private elevDisc: SVGRectElement; private ailDisc: SVGRectElement;
  private bElev: Box; private bRud: Box; private bAil: Box; private bAsym: Box; private bTrimSpd: Box;
  private bGsp: Box; private bFlapAsym: Box; private bFlapFail: Box;
  private ailPtr: SVGPolygonElement; private rudPtr: SVGPolygonElement; private pitL: SVGPolygonElement; private pitR: SVGPolygonElement;
  private toBand: SVGRectElement;
  private rudLocked = false;

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    const t = (x: number, y: number, s: string, anchor = 'middle'): SVGTextElement => text(g, X(x), Y(y), s, { anchor, size: FSZ });
    t(0.0825, 0.0585, 'LH'); t(0.9225, 0.0585, 'RH');
    // ------------------------------------------------------------ elevators (F2-F6)
    t(0.293, 0.104, 'ELEVATOR', 'end');
    const tick = (x0: number, x1: number, y: number): void => { line(g, X(x0), Y(y), X(x1), Y(y), C.white, Math.max(3, S(0.005))); };
    for (const [a, b] of [[0.320, 0.350], [0.649, 0.679]]) { tick(a, b, 0.0615); tick(a, b, 0.1475); }
    this.elev.push(new Surf(g, [0.352, 0.071, 0.452, 0.137]), new Surf(g, [0.548, 0.071, 0.648, 0.137]));
    line(g, X(0.310), Y(0.104), X(0.692), Y(0.104), C.white, LWS);            // reference line incl. the thin connect bar
    this.elevDisc = rect(g, X(0.461), Y(0.098), X(0.537) - X(0.461), Y(0.112) - Y(0.098), { fill: C.amber });
    // ------------------------------------------------------------ ailerons (F11-F15)
    t(0.213, 0.261, 'AILERON');
    for (const [a, b] of [[0.120, 0.149], [0.850, 0.879]]) { tick(a, b, 0.2805); tick(a, b, 0.365); }
    this.ail.push(new Surf(g, [0.155, 0.290, 0.285, 0.356]), new Surf(g, [0.715, 0.290, 0.848, 0.356]));
    line(g, X(0.118), Y(0.323), X(0.875), Y(0.323), C.white, LWS);
    this.ailDisc = rect(g, X(0.299), Y(0.316), X(0.704) - X(0.299), Y(0.331) - Y(0.316), { fill: C.amber });
    // ------------------------------------------------------------ rudder (F7-F10): bar under the centre line
    t(0.436, 0.226, 'RUDDER', 'end');
    this.rud = new Surf(g, [0.452, 0.170, 0.548, 0.276]);
    line(g, X(0.500), Y(0.043), X(0.500), Y(0.362), C.white, Math.max(3, S(0.0045)));
    for (const x of [0.4445, 0.5535]) { line(g, X(x), Y(0.279), X(x), Y(0.300), C.white, Math.max(3, S(0.006))); }
    // ------------------------------------------------------------ status stacks (F16, F17, F30)
    this.bElev = new Box(g, 0.579, 0.172, 0.944, 0.2005, 'ELEV DISCONNECT', C.amber);
    this.bRud = new Box(g, 0.579, 0.2005, 0.944, 0.229, 'RUDDER NOT LIMITED', C.cyanA);
    this.bAil = new Box(g, 0.579, 0.229, 0.944, 0.258, 'AIL DISCONNECT', C.amber);
    this.bAsym = new Box(g, 0.348, 0.369, 0.652, 0.400, 'PITCH TRIM ASYM', C.amber);
    this.bTrimSpd = new Box(g, 0.603, 0.444, 0.971, 0.476, 'TRIM SPEED FAST', C.cyanA);
    // ------------------------------------------------------------ aileron trim arc (F18-F21)
    t(0.264, 0.4265, 'TRIM', 'end');
    const tw = Math.max(2, S(0.0026)), cx = X(AT_C[0]), cy = Y(AT_C[1]), ro = S(AT_RO), ri = S(AT_RI);
    const arc = (r: number): string => {
      const a = AT_MAX * Math.PI / 180, x0 = cx - r * Math.sin(a), x1 = cx + r * Math.sin(a), y = cy - r * Math.cos(a);
      return `M ${x0.toFixed(1)} ${y.toFixed(1)} A ${r.toFixed(1)} ${r.toFixed(1)} 0 0 1 ${x1.toFixed(1)} ${y.toFixed(1)}`;
    };
    svg('path', { d: arc(ro), fill: 'none', stroke: C.white, 'stroke-width': tw }, g);
    svg('path', { d: arc(ri), fill: 'none', stroke: C.white, 'stroke-width': tw }, g);
    const radial = (deg: number, r0: number, r1: number, w: number): void => {
      const a = deg * Math.PI / 180;
      line(g, cx + r0 * Math.sin(a), cy - r0 * Math.cos(a), cx + r1 * Math.sin(a), cy - r1 * Math.cos(a), C.white, w);
    };
    for (let k = -4; k <= 4; k++) {
      const a = k * AT_MAX / 4;
      if (Math.abs(k) === 4) { radial(a, ri - S(0.009), ro + S(0.004), tw * 1.3); }
      else if (k === 0) { radial(a, ri, ro + S(0.0055), tw); }
      else { radial(a, ri, ro, tw); }
    }
    const pw = S(0.0098), ph = S(0.0194);
    this.ailPtr = poly(g, [[0, -ri], [-pw, -ri + ph], [pw, -ri + ph]], { fill: C.white }) as SVGPolygonElement;
    t(0.346, 0.466, 'AIL');
    // ------------------------------------------------------------ rudder trim ladder (F22-F24)
    line(g, X(RT_X[0]), Y(RT_Y[0]), X(RT_X[1]), Y(RT_Y[0]), C.white, tw); line(g, X(RT_X[0]), Y(RT_Y[1]), X(RT_X[1]), Y(RT_Y[1]), C.white, tw);
    for (let k = 0; k <= 8; k++) {
      const x = X(RT_X[0]) + (X(RT_X[1]) - X(RT_X[0])) * k / 8, long = k === 0 || k === 4 || k === 8;
      line(g, x, Y(long ? 0.5213 : RT_Y[0]), x, Y(long ? 0.5378 : RT_Y[1]), C.white, tw);
    }
    this.rudPtr = poly(g, [[0, Y(0.5363)], [-S(0.0101), Y(0.5558)], [S(0.0101), Y(0.5558)]], { fill: C.white }) as SVGPolygonElement;
    t(0.3466, 0.5715, 'RUD');
    // ------------------------------------------------------------ elevator trim ladder (F25-F29)
    'ELEV'.split('').forEach((ch, k) => t(0.4845, [0.4561, 0.4881, 0.5188, 0.5493][k], ch));
    const [rl, rr] = [X(ET_RAIL[0]), X(ET_RAIL[1])];
    const bandY0 = Y(lerp(etPct(TO_BAND[1]), ET_PCT, ET_Y)), bandY1 = Y(lerp(etPct(TO_BAND[0]), ET_PCT, ET_Y));
    this.toBand = rect(g, (rl + rr) / 2 - S(0.0025), bandY0, S(0.005), bandY1 - bandY0, { fill: C.green });
    line(g, rl, Y(ET_Y[6]), rl, Y(ET_Y[0]), C.white, tw); line(g, rr, Y(ET_Y[6]), rr, Y(ET_Y[0]), C.white, tw);
    ET_Y.forEach((y, k) => {
      if (k === 2) { svg('line', { x1: X(0.5135), y1: Y(y), x2: X(0.5480), y2: Y(y), stroke: C.white, 'stroke-width': Math.max(4, S(0.0065)), 'stroke-linecap': 'round' }, g); }
      else if (k === 0 || k === 6) { line(g, X(0.5185), Y(y), X(0.5422), Y(y), C.white, Math.max(2.5, S(0.0035))); }
      else { line(g, rl, Y(y), rr, Y(y), C.white, tw); }
    });
    t(0.563, 0.4307, 'NU', 'start'); t(0.563, 0.5633, 'ND', 'start');
    const aw = S(0.0172), ah = S(0.009);
    this.pitL = poly(g, [[0, 0], [-aw, -ah], [-aw, ah]], { fill: C.white }) as SVGPolygonElement;
    this.pitR = poly(g, [[0, 0], [aw, -ah], [aw, ah]], { fill: C.white }) as SVGPolygonElement;
    // ------------------------------------------------------------ spoilers (F31-F36)
    t(0.159, 0.6305, 'ROLL'); t(0.8365, 0.6305, 'ROLL');
    line(g, X(0.107), Y(0.643), X(0.213), Y(0.643), C.white, Math.max(2, S(0.003)));
    line(g, X(0.784), Y(0.643), X(0.889), Y(0.643), C.white, Math.max(2, S(0.003)));
    t(0.291, 0.660, 'GND'); t(0.717, 0.660, 'GND');
    this.roll.push(new Surf(g, [0.124, 0.677, 0.196, 0.727]), new Surf(g, [0.804, 0.677, 0.876, 0.727]));
    for (const [a, b] of [[0.222, 0.284], [0.292, 0.355], [0.648, 0.711], [0.718, 0.781]]) { this.gsp.push(new Surf(g, [a, 0.677, b, 0.727])); }
    // ------------------------------------------------------------ flaps (F37-F42): marks under the synoptics
    for (const [deg, y] of [[12, 0.780], [20, 0.8115], [32, 0.866]] as [number, number][]) {
      line(g, X(0.463), Y(y), X(0.480), Y(y), C.white, Math.max(2.5, S(0.004))); line(g, X(0.520), Y(y), X(0.536), Y(y), C.white, Math.max(2.5, S(0.004)));
      t(0.4995, y, String(deg));
    }
    this.flap.push(new Surf(g, [0.375, 0.735, 0.457, 0.800]), new Surf(g, [0.542, 0.735, 0.625, 0.800]));
    for (const [a, b] of [[0.369, 0.463], [0.536, 0.631]]) { this.flapSel.push(line(g, X(a) - S(0.004), 0, X(b) + S(0.004), 0, C.amber, Math.max(2.5, S(0.004)))); }
    line(g, X(0.107), Y(0.727), X(0.886), Y(0.727), C.white, LWS);            // wing / spoiler baseline
    t(0.498, 0.709, 'FLAPS');
    this.flapDig.push(new Readout(g, X(0.252), Y(0.809), X(0.305), Y(0.841), C.cyan, FSZ), new Readout(g, X(0.698), Y(0.809), X(0.751), Y(0.841), C.cyan, FSZ));
    this.bGsp = new Box(g, 0.357, 0.609, 0.645, 0.638, 'GND SPOILER OFF', C.amber);
    this.bFlapAsym = new Box(g, 0.357, 0.638, 0.645, 0.667, 'FLAP ASYM', C.amber);
    this.bFlapFail = new Box(g, 0.357, 0.667, 0.645, 0.696, 'FLAP CTRL FAIL', C.amber);
  }

  public update(): void {
    const pct = (n: string): number => clamp(num(n, 'percent') / 100, -1, 1);
    const fail = Math.round(num(SENS_FAIL)), bad = (bit: number): boolean => (fail & bit) !== 0;
    const wow = num('SIM ON GROUND', 'bool') > 0.5, ias = num('AIRSPEED INDICATED', 'knots');
    const tlTo = Math.max(num('L:DO328_TLA_1'), num('L:DO328_TLA_2')) >= 80;    // v0.26b: thrust lever % (FadecLogic)
    // ------------------------------------------------------------ elevators: up above the line, 30 deg up / 25 deg down = 0.043 H
    const el = pct('ELEVATOR DEFLECTION PCT'), yE = Y(0.104), hE = Math.abs(el) * S(0.043);
    [[0.344, 0.460], [0.540, 0.656]].forEach(([a, b], k) => this.elev[k].set(X(a), yE, X(b), el >= 0 ? yE - hE : yE + hE, C.cyanA, bad(1 << k)));
    show(this.elevDisc, num(ELEV_DISC) > 0.5); this.bElev.set(num(ELEV_DISC) > 0.5);
    // ------------------------------------------------------------ ailerons (left PCT + = down, right PCT + = up)
    const aL = pct('AILERON LEFT DEFLECTION PCT'), aR = pct('AILERON RIGHT DEFLECTION PCT'), yA = Y(0.323);
    this.ail[0].set(X(0.144), yA, X(0.295), yA + aL * S(0.043), C.cyanA, bad(8));
    this.ail[1].set(X(0.705), yA, X(0.858), yA - aR * S(0.043), C.cyanA, bad(16));
    show(this.ailDisc, num(AIL_DISC) > 0.5); this.bAil.set(num(AIL_DISC) > 0.5);
    // ------------------------------------------------------------ rudder: bar toward the deflection side, 24 deg = 0.0555 W
    const rd = pct('RUDDER DEFLECTION PCT');
    this.rud.set(X(0.500), Y(0.167), X(0.500 + 0.0555 * rd), Y(0.279), C.cyanA, bad(4));
    // ------------------------------------------------------------ rudder limiter (FC-T p100): tab locks > 160 kt, unlocks < 155 kt
    const rlf = Math.round(num(RUD_LIM_FAIL));
    if (ias > 160) { this.rudLocked = true; } else if (ias < 155) { this.rudLocked = false; }
    const locked = rlf === 1 ? false : (rlf === 2 ? true : this.rudLocked);
    if (rlf === 3) { this.bRud.set(true, C.amber, 'RUDDER LIMIT FAIL'); }
    else if (locked) { this.bRud.set(true, ias < 155 ? C.amber : C.cyanA, 'RUDDER LIMITED'); }
    else { this.bRud.set(true, ias > 160 ? C.amber : C.cyanA, 'RUDDER NOT LIMITED'); }
    // ------------------------------------------------------------ trims
    const at = clamp(num('AILERON TRIM PCT', 'percent over 100'), -1, 1);
    setA(this.ailPtr, 'transform', `translate(${X(AT_C[0]).toFixed(1)},${Y(AT_C[1]).toFixed(1)}) rotate(${(at * AT_MAX).toFixed(1)})`);
    const rt = clamp(num('RUDDER TRIM PCT', 'percent over 100'), -1, 1);
    setA(this.rudPtr, 'transform', `translate(${(X(0.3447) + rt * (X(RT_X[1]) - X(0.3447))).toFixed(1)},0)`);
    const ep = clamp(num('ELEVATOR TRIM PCT', 'percent over 100'), -1, 1), diff = num(PTRIM_DIFF), asym = Math.abs(diff) > 20;
    const lPct = etPct(ep), rPct = clamp(lPct + diff, -65, 100);
    const inBand = wow && ep >= TO_BAND[0] && ep <= TO_BAND[1];
    const pCol = asym ? C.amber : (inBand ? C.green : C.white);
    setA(this.pitL, 'transform', `translate(${X(ET_RAIL[0]).toFixed(1)},${Y(lerp(lPct, ET_PCT, ET_Y)).toFixed(1)})`); setA(this.pitL, 'fill', pCol);
    setA(this.pitR, 'transform', `translate(${X(ET_RAIL[1]).toFixed(1)},${Y(lerp(rPct, ET_PCT, ET_Y)).toFixed(1)})`);
    setA(this.pitR, 'fill', asym ? C.amber : (wow && Math.abs(rPct - lPct) < 1 && inBand ? C.green : C.white));
    show(this.toBand, wow); this.bAsym.set(asym);
    // trim speed (FC-T p100-101, MADC 1 IAS): FAST normal below 200 kt, SLOW above
    const tsf = Math.round(num(TRIM_SPD_FAIL)), fast = tsf === 1 ? true : (tsf === 2 ? false : ias < 200);
    this.bTrimSpd.set(true, fast ? (ias > 200 ? C.amber : C.cyanA) : (ias < 200 ? C.amber : C.cyanA), fast ? 'TRIM SPEED FAST' : 'TRIM SPEED SLOW');
    // ------------------------------------------------------------ roll spoilers: from 4 deg up-going aileron (13.3 %) to 68 deg = 0.080 H
    const yB = Y(0.727);
    const rsL = clamp((-aL * 100 - 13.3) / 86.7, 0, 1), rsR = clamp((aR * 100 - 13.3) / 86.7, 0, 1);
    this.roll[0].set(X(0.124), yB, X(0.196), yB - rsL * S(0.080), C.cyanA, bad(32));
    this.roll[1].set(X(0.804), yB, X(0.876), yB - rsR * S(0.080), C.cyanA, bad(64));
    // ------------------------------------------------------------ ground spoilers (discrete; IB / OB not split in the sim): deployed =
    // handle out and the side's spoiler position up (keeps spoileron deflection out - INFERRED)
    const hdl = num('SPOILERS HANDLE POSITION', 'percent') > 5;
    // v0.26b: GndSpoilerLogic stages them (L:DO328_GSP_STATE 2 = inboard pair out, 3 = both)
    const gst = num('L:DO328_GSP_STATE'), ib = hdl && gst >= 2, ob = hdl && gst >= 3;
    const depL = ib || ob, depR = depL;
    [[0.222, 0.284, ob], [0.292, 0.355, ib], [0.648, 0.711, ib], [0.718, 0.781, ob]].forEach(([a, b, d], k) =>
      this.gsp[k].set(X(a as number), yB, X(b as number), d ? Y(0.679) : yB, C.cyanA, bad(512 << k)));
    // GND SPOILER OFF / NOT STOW (FC-T): switch = GND SPOIL button (v0.26b L:DO328_GSP_OFF); MLG down-locked; TL at T/O = >= 80 %
    const armed = num('L:DO328_GSP_OFF') < 0.5, notStow = depL || depR;
    const mlg = num('GEAR LEFT POSITION', 'percent over 100') > 0.99 && num('GEAR RIGHT POSITION', 'percent over 100') > 0.99;
    if (notStow && (!wow || tlTo)) { this.bGsp.set(true, C.amber, 'GND SPOILER NOT STOW'); }
    else if (!armed && ((wow && tlTo) || (!wow && mlg))) { this.bGsp.set(true, C.amber, 'GND SPOILER OFF'); }
    else if (!armed && wow && mlg) { this.bGsp.set(true, C.cyanA, 'GND SPOILER OFF'); }
    else { this.bGsp.set(false); }
    // ------------------------------------------------------------ flaps (FC-T p101; 0 / 12 / 20 / 32 deg)
    const fl = num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees'), fr = num('TRAILING EDGE FLAPS RIGHT ANGLE', 'degrees');
    const sel = FLAP_DEG[clamp(Math.round(num('FLAPS HANDLE INDEX', 'number')), 0, 3)];
    const asymF = Math.abs(fl - fr) > 3 || num(FLAP_ASYM) > 0.5;
    const transit = Math.abs(fl - sel) > 0.7 || Math.abs(fr - sel) > 0.7;
    const toBad = wow && tlTo && !(Math.abs(fl - 12) < 1.5 || Math.abs(fl - 20) < 1.5);
    const amber = asymF || transit || toBad;
    [[0.369, 0.463, fl], [0.536, 0.631, fr]].forEach(([a, b, ang], k) => {
      this.flap[k].set(X(a), yB, X(b), Y(lerp(Math.max(0, ang), FLAP_DEG, FLAP_Y)), amber ? C.amber : C.cyanA, bad(128 << k));
      this.flapDig[k].set(bad(128 << k) ? '' : String(Math.round(Math.max(0, ang))), amber ? C.amber : C.white);
      const ys = Y(lerp(sel, FLAP_DEG, FLAP_Y)).toFixed(1);
      setA(this.flapSel[k], 'y1', ys); setA(this.flapSel[k], 'y2', ys); show(this.flapSel[k], transit);
    });
    this.bFlapAsym.set(asymF); this.bFlapFail.set(num(FLAP_FAIL) > 0.5);
  }
}
