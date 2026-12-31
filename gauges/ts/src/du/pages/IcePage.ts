/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD ICE PROTECT page (SYSTEM 2/3 -> ICE PROTECT).  Spec sys/ref/pages_sys23.md section 3 (elements I1-I18, logic 3.2).
// Art: TMJ Ice & Rain Fig 40 (colour), colour handout p23 (legends), F-IR p15 de-ice timing chart (boot groups).
// Boot groups (F-IR p15, ICE.STEP 1..5): OSW = both outer wing; OSS = HT RH outer + HT LH inner + fin upper; ISS = HT RH inner +
// HT LH outer + fin lower; MSW = both middle wing; ISW = both inner wing.  Boot: dark + green outline = deflated, solid green =
// inflated, amber = failed (CH p23).
import { SysPage } from '../SysPages';
import { FAIL, ICE, OH } from '../../shared/LVars';
import { ART_ASPECT, C, H, S, X, Y, line, num, poly, setA, setT, show, svg, text } from '../DuKit';

// ---------------------------------------------------------------------------------------------------- values with no source yet
const WSHLD_PANE_FAIL = 'L:DO328_ICE_WSHLD_PANE_FAIL';   // NEW (no source yet): pane heat FAIL bits 1 front LH, 2 side LH, 4 front RH, 8 side RH
const ENG_FAULT_L = 'L:DO328_ICE_ENG_FAULT_L';           // NEW (no source yet): LH engine bits 1 TTO HEAT FAIL, 2 ANTI-ICE HEAT FAIL,
const ENG_FAULT_R = 'L:DO328_ICE_ENG_FAULT_R';           //   4 INTAKE OVERHEAT, 8 ANTI-ICE OVERHEAT, 16 ENG ANTI-ICE FAIL; RH the same
const BOOTS_FAIL_MASK = 'L:DO328_ICE_BOOTS_FAIL_MASK';   // NEW (no source yet): failed boot groups, bit g-1 for group g (1 OSW .. 5 ISW)
const DEICE_FAULT_L = 'L:DO328_ICE_DEICE_FAULT_L';       // NEW (no source yet): LH de-ice bleed bits 1 PRSS FAIL, 2 OVERTEMP, 4 TEMP FAIL,
const DEICE_FAULT_R = 'L:DO328_ICE_DEICE_FAULT_R';       //   8 PRSS LOW (from the host; also computed here); RH the same

const LW = Math.max(2.5, S(0.0034)), FSZ = S(0.026), VR = S(0.030), BOX_W = Math.max(2, S(0.003));
const MODES = ['OFF', 'SLOW', 'FAST', 'SINGLE'];

/** message box: outline + text in one colour, filled black; drawn only while active */
class Msg {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string, size = FSZ) {
    this.g = svg('g', {}, p);
    this.r = svg('rect', { x: X(x0), y: Y(y0), width: X(x1) - X(x0), height: Y(y1) - Y(y0), fill: C.black, stroke: colour, 'stroke-width': BOX_W }, this.g);
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size });
    show(this.g, false);
  }
  public set(on: boolean, colour?: string, label?: string, size?: number): void {
    show(this.g, on);
    if (colour) { setA(this.r, 'stroke', colour); setA(this.t, 'fill', colour); }
    if (label !== undefined) { setT(this.t, label); }
    if (size !== undefined) { setA(this.t, 'font-size', size); }
  }
}

/** rounded boot rectangle (art frame x0..x1, y0..y1) */
class Boot {
  private r: SVGRectElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number) {
    this.r = svg('rect', { x: X(x0), y: Y(y0), width: X(x1) - X(x0), height: Y(y1) - Y(y0), rx: S(0.008), ry: S(0.008),
      fill: C.black, stroke: C.green, 'stroke-width': BOX_W }, p);
  }
  /** 0 deflated (dark, green outline), 1 inflated (solid green), 2 failed (amber fill, green outline as in the art) */
  public set(s: number): void { setA(this.r, 'fill', s === 1 ? C.green : (s === 2 ? C.amber : C.black)); }
}

export class IcePage implements SysPage {
  public g: SVGGElement;
  private det: Msg; private ws: Msg[] = []; private leaders: SVGLineElement[] = [];
  private engL: Msg[] = []; private engR: Msg[] = []; private aiL: Msg; private aiR: Msg; private mode: Msg;
  private boots: Boot[][] = [[], [], [], [], []];          // per group (index = ICE.STEP - 1)
  private sovBar: SVGLineElement[] = []; private sovCirc: SVGCircleElement[] = []; private sovC: [number, number][] = [];
  private slot1: Msg[] = []; private slot2: Msg[] = []; private lowT = [-1, -1];

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p), G = C.green;
    const lbl = (xn: number, yn: number, t: string, anchor = 'middle'): void => { text(g, X(xn), Y(yn), t, { anchor, size: FSZ }); };
    lbl(0.071, 0.057, 'LH'); lbl(0.922, 0.057, 'RH');                                              // I1
    this.det = new Msg(g, 0.357, 0.055, 0.659, 0.091, 'ICE DETECTED', C.cyan);                       // I2

    // I3 windshield symbol, shape-true around the apex (x offsets scaled from the height like circles, DuKit frame note)
    const WX = (xn: number): number => X(0.506) + (xn - 0.506) * ART_ASPECT * H;
    const pane = (pts: [number, number][]): void => { poly(g, pts.map(q => [WX(q[0]), Y(q[1])] as [number, number]), { stroke: C.white, sw: Math.max(2, S(0.003)) }); };
    pane([[0.506, 0.096], [0.430, 0.127], [0.458, 0.165], [0.506, 0.145]]);
    pane([[0.506, 0.096], [0.582, 0.127], [0.553, 0.164], [0.506, 0.145]]);
    pane([[0.430, 0.127], [0.397, 0.214], [0.445, 0.224], [0.458, 0.165]]);
    pane([[0.582, 0.127], [0.614, 0.214], [0.567, 0.224], [0.553, 0.164]]);
    lbl(0.507, 0.235, 'WSHLD');                                                                  // art 0.228: below the pane corners (bold font)
    // I4 pane FAIL boxes + white leaders (front LH, side LH, front RH, side RH; leaders shown with their box - INFERRED); leaders end on
    // the pane outlines (front panes y 0.112, side panes y 0.171)
    const wsBox: [number, number, number, number][] = [[0.290, 0.095, 0.382, 0.129], [0.290, 0.153, 0.382, 0.187], [0.631, 0.095, 0.724, 0.129], [0.631, 0.153, 0.724, 0.187]];
    const ld: [number, number, number][] = [[X(0.382), WX(0.4668), 0.112], [X(0.382), WX(0.4133), 0.171], [WX(0.5452), X(0.631), 0.112], [WX(0.5987), X(0.631), 0.171]];
    wsBox.forEach((b, i) => {
      this.leaders.push(line(g, ld[i][0], Y(ld[i][2]), ld[i][1], Y(ld[i][2]), C.white, Math.max(2, S(0.003))));
      this.ws.push(new Msg(g, b[0], b[1], b[2], b[3], 'FAIL', C.amber));
    });

    // I5 / I6 engine anti-ice message stacks, I7 ENGINE ANTI-ICE status
    const rows = [0.259, 0.291, 0.323, 0.356], words = ['TTO HEAT FAIL', 'ANTI-ICE HEAT FAIL', 'INTAKE OVERHEAT'];
    words.forEach((w, i) => {
      this.engL.push(new Msg(g, 0.038, rows[i], 0.364, rows[i + 1], w, C.amber));
      this.engR.push(new Msg(g, 0.650, rows[i], 0.976, rows[i + 1], w, C.amber));
    });
    lbl(0.507, 0.381, 'ENGINE ANTI-ICE');
    this.aiL = new Msg(g, 0.274, 0.363, 0.366, 0.397, 'OFF', C.cyan);
    this.aiR = new Msg(g, 0.650, 0.363, 0.758, 0.397, 'OFF', C.cyan);

    // I8 / I9 airfoil de-icer label + mode
    lbl(0.510, 0.467, 'AIRFOIL DE-ICER');
    this.mode = new Msg(g, 0.383, 0.480, 0.631, 0.514, 'OFF', C.cyan);

    // I11 spine, I14 de-ice bleed line (drawn first: the boots, valves and boxes cover it)
    line(g, X(0.515), Y(0.548), X(0.515), Y(0.696), G, LW);
    line(g, X(0.060), Y(0.659), X(0.959), Y(0.659), G, LW);
    const head = (tipX: number, dir: 1 | -1): void => {
      const L = S(0.021), h = S(0.0105), y = Y(0.659), x = X(tipX);
      poly(g, [[x, y], [x - dir * L, y - h], [x - dir * L, y + h]], { fill: G });
    };
    head(0.095, 1); head(0.473, 1); head(0.552, -1); head(0.920, -1);
    // I10 wing boots + connectors (y 0.548), I12 fin, I13 horizontal stabiliser
    line(g, X(0.150), Y(0.548), X(0.194), Y(0.548), G, LW); line(g, X(0.281), Y(0.548), X(0.335), Y(0.548), G, LW);
    line(g, X(0.422), Y(0.548), X(0.591), Y(0.548), G, LW);
    line(g, X(0.678), Y(0.548), X(0.731), Y(0.548), G, LW); line(g, X(0.818), Y(0.548), X(0.864), Y(0.548), G, LW);
    line(g, X(0.515), Y(0.754), X(0.515), Y(0.768), G, LW);
    line(g, X(0.385), Y(0.811), X(0.399), Y(0.811), G, LW); line(g, X(0.477), Y(0.811), X(0.494), Y(0.811), G, LW);
    line(g, X(0.536), Y(0.811), X(0.553), Y(0.811), G, LW); line(g, X(0.631), Y(0.811), X(0.645), Y(0.811), G, LW);
    const wy0 = 0.531, wy1 = 0.564, hy0 = 0.794, hy1 = 0.827;
    const boot = (grp: number, x0: number, y0: number, x1: number, y1: number): void => { this.boots[grp - 1].push(new Boot(g, x0, y0, x1, y1)); };
    boot(1, 0.062, wy0, 0.150, wy1); boot(1, 0.864, wy0, 0.952, wy1);                                // OSW
    boot(4, 0.194, wy0, 0.281, wy1); boot(4, 0.731, wy0, 0.818, wy1);                                // MSW
    boot(5, 0.335, wy0, 0.422, wy1); boot(5, 0.591, wy0, 0.678, wy1);                                // ISW
    boot(2, 0.494, 0.696, 0.536, 0.754); boot(2, 0.399, hy0, 0.477, hy1); boot(2, 0.645, hy0, 0.723, hy1);   // OSS: fin upper, HT LH inner, HT RH outer
    boot(3, 0.494, 0.768, 0.536, 0.826); boot(3, 0.307, hy0, 0.385, hy1); boot(3, 0.553, hy0, 0.631, hy1);   // ISS: fin lower, HT LH outer, HT RH inner

    // I15 de-ice SOVs (black-filled circle hides the line, bar along = open), I16 labels, I17 / I18 message slots
    for (const xn of [0.194, 0.828]) {
      const cx = X(xn), cy = Y(0.659);
      this.sovC.push([cx, cy]);
      this.sovCirc.push(svg('circle', { cx, cy, r: VR, fill: C.black, stroke: C.white, 'stroke-width': LW }, g));
      this.sovBar.push(line(g, cx, cy - VR, cx, cy + VR, C.white, LW));
    }
    lbl(0.105, 0.602, 'BLEED'); lbl(0.906, 0.602, 'BLEED');
    this.slot1.push(new Msg(g, 0.240, 0.619, 0.432, 0.652, 'PRSS LOW', C.amber)); this.slot2.push(new Msg(g, 0.240, 0.665, 0.432, 0.698, 'OVERTEMP', C.amber));
    this.slot1.push(new Msg(g, 0.591, 0.619, 0.783, 0.652, 'PRSS LOW', C.amber)); this.slot2.push(new Msg(g, 0.591, 0.665, 0.783, 0.698, 'OVERTEMP', C.amber));
  }

  public update(now: number): void {
    const b = (n: string): boolean => num(n) > 0.5;
    const bits = (n: string): number => Math.round(num(n));

    // I2 ice detector: ICE DETECTED blue (held 5 min, IceLogic) / ICE DETECTOR FAIL amber (F-IR p9) in the same slot
    const detFail = b(FAIL.ICE_DET), det = b(ICE.DETECTED);
    this.det.set(detFail || det, detFail ? C.amber : C.cyan, detFail ? 'ICE DETECTOR FAIL' : 'ICE DETECTED', detFail ? S(0.0235) : FSZ);

    // I4 windshield FAIL: WSHLD 1 (LH, ESS / AC 1) and WSHLD 2 (RH) switched on and failed light both panes of the side (side
    // mapping INFERRED); per-pane flags from the NEW mask
    const s1 = b(OH.WSHLD_1) && b(FAIL.WSHLD_1), s2 = b(OH.WSHLD_2) && b(FAIL.WSHLD_2), pm = bits(WSHLD_PANE_FAIL);
    [s1, s1, s2, s2].forEach((s, i) => { const f = s || (pm & (1 << i)) !== 0; this.ws[i].set(f); show(this.leaders[i], f); });

    // I5-I7 engine anti-ice (F-IR p6, p10; T-IR p57)
    const eng = (m: Msg[], st: Msg, mask: number, pb: boolean): void => {
      m[0].set((mask & 1) !== 0); m[1].set((mask & 2) !== 0);
      m[2].set((mask & 12) !== 0, undefined, (mask & 4) !== 0 ? 'INTAKE OVERHEAT' : 'ANTI-ICE OVERHEAT');
      if (mask & 16) { st.set(true, C.amber, 'FAIL'); } else { st.set(true, C.cyan, pb ? 'ON' : 'OFF'); }
    };
    eng(this.engL, this.aiL, bits(ENG_FAULT_L), b(OH.ENG_AI_LH));
    eng(this.engR, this.aiR, bits(ENG_FAULT_R), b(OH.ENG_AI_RH));

    // I9 de-icer mode: OFF / SLOW / FAST / SINGLE blue, '<mode> FAIL' amber while AIRFOIL DEICE FAIL (T-IR p18-19, F-IR p5)
    const m = Math.max(0, Math.min(3, Math.round(num(ICE.MODE)))), bf = b(ICE.BOOTS_FAIL) && m > 0;
    this.mode.set(true, bf ? C.amber : C.cyan, bf ? `${MODES[m]} FAIL` : MODES[m]);

    // I10-I13 boots: the inflating group (ICE.STEP) solid green; failed groups amber (NEW mask; without it every group while
    // AIRFOIL DEICE FAIL is active - IceLogic fails all groups alike: no pressure / FAIL.DEICE)
    const step = Math.round(num(ICE.STEP));
    let fm = bits(BOOTS_FAIL_MASK); if (bf && fm === 0) { fm = 31; }
    this.boots.forEach((grp, i) => { const s = step === i + 1 ? 1 : ((fm & (1 << i)) !== 0 ? 2 : 0); grp.forEach(bt => bt.set(s)); });

    // I15 de-ice SOVs: open green (bar along the line), closed white (bar vertical)
    [b(ICE.BLEED_L), b(ICE.BLEED_R)].forEach((open, i) => {
      const [cx, cy] = this.sovC[i], bar = this.sovBar[i], col = open ? C.green : C.white;
      setA(bar, 'x1', open ? cx - VR : cx); setA(bar, 'x2', open ? cx + VR : cx);
      setA(bar, 'y1', open ? cy : cy - VR); setA(bar, 'y2', open ? cy : cy + VR);
      setA(bar, 'stroke', col); setA(this.sovCirc[i], 'stroke', col);
    });

    // I17 / I18 de-ice bleed messages (T-IR p15, INFERRED slot rule): slot 1 PRSS FAIL (sensor) or PRSS LOW (< 15.5 psi with the SOV
    // open and N2 > 57 %, 11 s delay - here: no pressure bit from IceLogic), slot 2 TEMP FAIL (switch) or OVERTEMP (> 165 C)
    const pBits = bits(ICE.BLEED_P);
    [[DEICE_FAULT_L, ICE.BLEED_L, 'TURB ENG N2:1', 1], [DEICE_FAULT_R, ICE.BLEED_R, 'TURB ENG N2:2', 2]].forEach((d, i) => {
      const f = bits(d[0] as string);
      const low = b(d[1] as string) && num(d[2] as string, 'percent') > 57 && (pBits & (d[3] as number)) === 0;
      if (!low) { this.lowT[i] = -1; } else if (this.lowT[i] < 0) { this.lowT[i] = now; }
      const prssLow = (f & 8) !== 0 || (this.lowT[i] >= 0 && now - this.lowT[i] > 11000);
      this.slot1[i].set((f & 1) !== 0 || prssLow, undefined, (f & 1) !== 0 ? 'PRSS FAIL' : 'PRSS LOW');
      this.slot2[i].set((f & 6) !== 0, undefined, (f & 4) !== 0 ? 'TEMP FAIL' : 'OVERTEMP');
    });
  }
}
