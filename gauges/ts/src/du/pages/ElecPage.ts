/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD ELECTR synoptic (SYSTEM 2/3 -> ELECTR), EICAS pass 2026-10-07: one page, DC-POWER on top, AC-POWER below.
// Art: TMJ Electrical Fig 50 / 51 / 52 (T-EL p83-85) + colour handout p20 / p21.  Logic: T-EL table p79-81 (sys/ref/pages_sys23.md 1.2).
// Positions are the normalised training-art frame measured on those figures (DuKit X / Y); sizes from the height (S).
import { SysPage } from '../SysPages';
import { BUS, GEN, LINE } from '../../shared/ElecTopology';
import { ELEC, FAIL, LT, OH } from '../../shared/LVars';
import { C, S, X, Y, line, num, poly, rect, setA, setT, show, svg, text } from '../DuKit';

// ---------------------------------------------------------------------------------------------------- values with no source yet
const GEN_LH_OVHT = 'L:DO328_ELEC_GEN_LH_OVHT';     // NEW (no source yet) LH DC generator overheat (L DC GEN OVHT), 0/1
const GEN_RH_OVHT = 'L:DO328_ELEC_GEN_RH_OVHT';     // NEW (no source yet) RH DC generator overheat (R DC GEN OVHT), 0/1
const GEN_APU_OVHT = 'L:DO328_ELEC_GEN_APU_OVHT';   // NEW (no source yet) APU generator overheat (APU GEN OVHT), 0/1
const BAT_1_OVHT = 'L:DO328_ELEC_BAT_1_OVHT';       // NEW (no source yet) battery 1 overheat (RWP BAT 1 OVHT), 0/1
const BAT_2_OVHT = 'L:DO328_ELEC_BAT_2_OVHT';       // NEW (no source yet) battery 2 overheat (RWP BAT 2 OVHT), 0/1
/** failed alternator phases per AC bus, bit mask 1 = phase 1, 2 = phase 2, 4 = phase 3 (the sim network is single-phase) */
const AC1_PHASE_FAIL = 'L:DO328_ELEC_AC1_PHASE_FAIL'; // NEW (no source yet)
const AC2_PHASE_FAIL = 'L:DO328_ELEC_AC2_PHASE_FAIL'; // NEW (no source yet)

const FS = S(0.026), FT = S(0.031);
const LWF = Math.max(2.5, S(0.0034));               // feeder / duct line
const LWB = Math.max(2, S(0.003));                  // readout / message box outline
const BAR_T = S(0.005);                             // bus bar: two bars 0.005 H thick

const busV = (b: keyof typeof BUS): number => num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts');
const lineOn = (k: keyof typeof LINE): boolean => num(`LINE CONNECTION ON:${LINE[k]}`, 'bool') > 0.5;
const inBand = (v: number, lo: number, hi: number): boolean => v > lo && v < hi;

/** green feeder line in normalised coordinates */
function feed(p: Element, x0: number, y0: number, x1: number, y1: number): SVGLineElement { return line(p, X(x0), Y(y0), X(x1), Y(y1), C.green, LWF); }

/** double bus bar (+ its label); label and bars take the bus colour together */
class BusBar {
  private els: SVGElement[] = []; private lab?: SVGTextElement;
  constructor(p: Element, x0: number, x1: number, ya: number, yb: number, label?: [string, number, number]) {
    for (const y of [ya, yb]) {
      const l = line(p, X(x0), Y(y), X(x1), Y(y), C.green, BAR_T); l.setAttribute('stroke-linecap', 'round'); this.els.push(l);
    }
    if (label) { this.lab = text(p, X(label[1]), Y(label[2]), label[0], { anchor: 'middle', fill: C.green, size: FS }); }
  }
  public set(col: string): void { this.els.forEach(e => setA(e, 'stroke', col)); if (this.lab) { setA(this.lab, 'fill', col); } }
}

/** outline rect from the measured OUTER edges (normalised), inset by half the stroke */
function box(p: Element, x0: number, y0: number, x1: number, y1: number, stroke: string, sw: number): SVGRectElement {
  return rect(p, X(x0) + sw / 2, Y(y0) + sw / 2, X(x1) - X(x0) - sw, Y(y1) - Y(y0) - sw, { stroke, fill: C.black, sw });
}

/** cyan readout box (black fill hides the feeder behind it), right-aligned digits, unit outside (white, or the value colour when
 *  unitFollows - the GEN / APU load 'A' turns amber with its digits in Fig 50 and CH p21) */
class Rd {
  public g: SVGGElement; private val: SVGTextElement; private unit: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, unit: string, private unitFollows = false) {
    this.g = svg('g', {}, p);
    box(this.g, x0, y0, x1, y1, C.cyan, LWB);
    const cy = (Y(y0) + Y(y1)) / 2 + S(0.001);
    this.val = text(this.g, X(x1) - S(0.0065), cy, '', { anchor: 'end', size: FS });
    this.unit = text(this.g, X(x1) + S(0.004), cy, unit, { size: FS });
  }
  public set(t: string, col: string): void {
    setT(this.val, t); setA(this.val, 'fill', col);
    if (this.unitFollows) { setA(this.unit, 'fill', col); }
  }
}

/** boxed message (outline + text in one colour, black fill); drawn only while active */
class Msg {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, col: string) {
    this.g = svg('g', {}, p);
    this.r = box(this.g, x0, y0, x1, y1, col, LWB);
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: col, size: FS });
  }
  public set(on: boolean, col?: string, label?: string): void {
    show(this.g, on);
    if (col) { setA(this.r, 'stroke', col); setA(this.t, 'fill', col); }
    if (label !== undefined) { setT(this.t, label); }
  }
}

/** bus tie relay: white square, flow bar horizontal white = tie closed, vertical green = tie open (T-EL p79) */
class Tie {
  private bar: SVGLineElement; private cx: number; private cy: number; private h: number;
  constructor(p: Element, xc: number, yc: number) {
    this.cx = X(xc); this.cy = Y(yc); this.h = (S(0.032) - LWF) / 2;
    rect(p, this.cx - this.h, this.cy - this.h, 2 * this.h, 2 * this.h, { stroke: C.white, fill: C.black, sw: LWF });
    this.bar = line(p, this.cx - this.h, this.cy, this.cx + this.h, this.cy, C.white, LWF);
  }
  public set(closed: boolean): void {
    const { cx, cy, h } = this;
    if (closed) { setA(this.bar, 'x1', cx - h); setA(this.bar, 'y1', cy); setA(this.bar, 'x2', cx + h); setA(this.bar, 'y2', cy); setA(this.bar, 'stroke', C.white); }
    else { setA(this.bar, 'x1', cx); setA(this.bar, 'y1', cy - h); setA(this.bar, 'x2', cx); setA(this.bar, 'y2', cy + h); setA(this.bar, 'stroke', C.green); }
  }
}

/** AC bus voltage: phase 1 alone while every phase is good, else the 3-phase stack (failed phases amber) */
class AcVolt {
  private one: Rd; private stack: Rd[] = []; private sg: SVGGElement;
  constructor(p: Element, x0: number, x1: number) {
    this.one = new Rd(p, x0, 0.399, x1, 0.431, 'V');
    this.sg = svg('g', {}, p);
    const ys = [0.405, 0.435, 0.466, 0.496];
    for (let i = 0; i < 3; i++) { this.stack.push(new Rd(this.sg, x0, ys[i], x1, ys[i + 1], 'V')); }
  }
  /** v = bus voltage, mask = failed phases (bits 0..2) */
  public set(v: number, mask: number): void {
    const ok = inBand(v, 98, 132), all = !ok ? 7 : (mask & 7);
    show(this.one.g, all === 0); show(this.sg, all !== 0);
    if (all === 0) { this.one.set(String(Math.round(v)), C.white); return; }
    this.stack.forEach((r, i) => {
      const bad = (all >> i) & 1, pv = bad ? (ok ? 0 : Math.max(0, v)) : v;
      r.set(String(Math.round(pv)), bad ? C.amber : C.white);
    });
  }
}

export class ElecPage implements SysPage {
  public g: SVGGElement;
  private nonEss1: BusBar; private dc1: BusBar; private dc2: BusBar; private nonEss2: BusBar; private ess: BusBar;
  private main1: BusBar; private main2: BusBar;
  private essArrow: SVGGElement[] = [];
  private vEss: Rd; private vMain1: Rd; private vMain2: Rd;
  private aGenL: Rd; private aApu: Rd; private aGenR: Rd;
  private fail: Msg[] = []; private ovht: Msg[] = [];          // GEN LH, BATT 1, APU, BATT 2, GEN RH
  private dcTie: Tie; private dcExt: SVGGElement; private dcExtBox: Msg;
  private acBus1: BusBar; private acBus2: BusBar; private acV1: AcVolt; private acV2: AcVolt;
  private acTie: Tie; private acExt: SVGGElement; private acExtBox: Msg;
  private altFail: Msg[] = []; private truBox: SVGRectElement; private truTxt: SVGTextElement; private truFail: Msg;
  private invV: Rd[] = []; private invBar: BusBar[] = []; private invFail: Msg[] = [];

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    // =============================================================================================== DC-POWER
    text(g, X(0.501), Y(0.040), 'DC POWER', { anchor: 'middle', size: FT });
    // feeders first (static green, T-EL art); boxes drawn later hide them where they cross
    feed(g, 0.151, 0.080, 0.151, 0.342);                 // NON-ESS 1 -> GEN LH
    feed(g, 0.311, 0.080, 0.311, 0.342);                 // DC BUS 1 -> BATT 1
    feed(g, 0.574, 0.171, 0.574, 0.342);                 // APU (bus 2 half)
    feed(g, 0.689, 0.080, 0.689, 0.342);                 // DC BUS 2 -> BATT 2
    feed(g, 0.851, 0.080, 0.851, 0.342);                 // NON-ESS 2 -> GEN RH
    feed(g, 0.225, 0.158, 0.225, 0.168); feed(g, 0.770, 0.158, 0.770, 0.168);   // voltmeter stubs
    this.dcExt = svg('g', {}, g);
    feed(this.dcExt, 0.427, 0.171, 0.427, 0.342);        // DC EXT (bus 1 half)
    // ESS feed arrows (E7): from the bus 1 / bus 2 feeders, filled heads
    const ah = S(0.024) / 2, al = S(0.020);
    for (const [xs, tip, dir] of [[0.311, 0.413, 1], [0.689, 0.590, -1]] as [number, number, number][]) {
      const a = svg('g', {}, g), y = Y(0.093), xt = X(tip);
      line(a, X(xs), y, xt - dir * al, y, C.green, LWF);
      poly(a, [[xt, y], [xt - dir * al, y - ah], [xt - dir * al, y + ah]], { fill: C.green });
      this.essArrow.push(a);
    }
    this.nonEss1 = new BusBar(g, 0.096, 0.207, 0.073, 0.083, ['NON ESS1', 0.149, 0.057]);
    this.dc1 = new BusBar(g, 0.257, 0.368, 0.073, 0.083, ['1', 0.3095, 0.057]);
    this.dc2 = new BusBar(g, 0.635, 0.747, 0.073, 0.083, ['2', 0.6895, 0.057]);
    this.nonEss2 = new BusBar(g, 0.796, 0.907, 0.073, 0.083, ['NON ESS2', 0.852, 0.057]);
    this.ess = new BusBar(g, 0.423, 0.582, 0.0905, 0.0995, ['ESSENTIAL', 0.5025, 0.0745]);
    // DC MAIN BUS 1 / 2 (E10): double line either side of the tie
    this.main1 = new BusBar(g, 0.150, 0.490, 0.1675, 0.1745); this.main2 = new BusBar(g, 0.513, 0.852, 0.1675, 0.1745);
    this.dcTie = new Tie(g, 0.5015, 0.171);
    this.vEss = new Rd(g, 0.457, 0.110, 0.532, 0.142, 'V');
    this.vMain1 = new Rd(g, 0.187, 0.125, 0.262, 0.158, 'V');
    this.vMain2 = new Rd(g, 0.732, 0.125, 0.807, 0.158, 'V');
    this.aGenL = new Rd(g, 0.108, 0.224, 0.193, 0.256, 'A', true);
    this.aApu = new Rd(g, 0.532, 0.224, 0.617, 0.256, 'A', true);
    this.aGenR = new Rd(g, 0.808, 0.224, 0.893, 0.256, 'A', true);
    // FAIL / OVHT slots 0.091 W wide (Fig 50 GEN LH, BATT 2, GEN RH); BATT 1 and APU centred on their feeders (INFERRED)
    const slots: [number, number][] = [[0.108, 0.199], [0.2655, 0.3565], [0.5285, 0.6195], [0.646, 0.737], [0.806, 0.897]];
    slots.forEach(([x0, x1], i) => {
      this.fail.push(new Msg(g, x0, 0.259, x1, 0.291, 'FAIL', C.amber));
      this.ovht.push(new Msg(g, x0, 0.295, x1, 0.327, 'OVHT', i === 1 || i === 3 ? C.red : C.amber));
    });
    this.dcExtBox = new Msg(this.dcExt, 0.385, 0.295, 0.470, 0.328, 'OFF', C.cyan);
    text(this.dcExt, X(0.428), Y(0.359), 'EXT', { anchor: 'middle', size: FS });
    const nb = '  ';
    ([['GEN LH', 0.150], [`BATT${nb}1`, 0.311], ['APU', 0.573], [`BATT${nb}2`, 0.690], ['GEN RH', 0.850]] as [string, number][])
      .forEach(([t, x]) => text(g, X(x), Y(0.359), t, { anchor: 'middle', size: FS }));
    line(g, X(0.059), Y(0.3855), X(0.936), Y(0.3855), C.cyan, Math.max(2, S(0.003)));
    // =============================================================================================== AC-POWER
    text(g, X(0.500), Y(0.408), 'AC POWER', { anchor: 'middle', size: FT });
    feed(g, 0.123, 0.446, 0.123, 0.595); feed(g, 0.876, 0.446, 0.876, 0.595);   // ALT LH / RH feeders
    feed(g, 0.121, 0.501, 0.430, 0.501); feed(g, 0.455, 0.501, 0.878, 0.501);   // AC tie line
    feed(g, 0.180, 0.610, 0.556, 0.610); feed(g, 0.626, 0.610, 0.816, 0.610);   // TRU supply (either AC side)
    this.acExt = svg('g', {}, g);
    feed(this.acExt, 0.303, 0.501, 0.303, 0.572);
    // inverter distribution (E34, reproduced as drawn)
    feed(g, 0.121, 0.765, 0.878, 0.765);
    feed(g, 0.123, 0.741, 0.123, 0.810); feed(g, 0.260, 0.746, 0.260, 0.765);
    feed(g, 0.703, 0.746, 0.703, 0.765); feed(g, 0.876, 0.741, 0.876, 0.810);
    this.acBus1 = new BusBar(g, 0.068, 0.178, 0.4385, 0.4485, [`BUS${nb}1`, 0.124, 0.422]);
    this.acBus2 = new BusBar(g, 0.822, 0.932, 0.4385, 0.4485, [`BUS${nb}2`, 0.8795, 0.422]);
    this.acV1 = new AcVolt(g, 0.219, 0.301); this.acV2 = new AcVolt(g, 0.688, 0.776);
    this.acTie = new Tie(g, 0.4425, 0.501);
    this.acExtBox = new Msg(this.acExt, 0.261, 0.521, 0.346, 0.554, 'OFF', C.cyan);
    text(this.acExt, X(0.305), Y(0.585), 'EXT', { anchor: 'middle', size: FS });
    this.altFail.push(new Msg(g, 0.077, 0.521, 0.168, 0.553, 'FAIL', C.amber));
    this.altFail.push(new Msg(g, 0.832, 0.521, 0.923, 0.553, 'FAIL', C.amber));
    text(g, X(0.120), Y(0.611), 'ALT LH', { anchor: 'middle', size: FS });
    text(g, X(0.874), Y(0.611), 'ALT RH', { anchor: 'middle', size: FS });
    // TRU + ESS-DC arrow (open chevron)
    const ax = X(0.591), ay = Y(0.565), cw = S(0.011);
    line(g, ax, Y(0.589), ax, ay + LWF / 2, C.white, LWF);
    poly(g, [[ax - cw, ay + cw], [ax, ay], [ax + cw, ay + cw]], { stroke: C.white, sw: LWF, closed: false });
    text(g, X(0.590), Y(0.548), 'ESS DC', { anchor: 'middle', size: FS });
    this.truBox = rect(g, X(0.555), Y(0.589), X(0.627) - X(0.555), Y(0.631) - Y(0.589), { stroke: C.white, fill: C.black, sw: LWF });
    this.truTxt = text(g, X(0.591), Y(0.611), 'TRU', { anchor: 'middle', size: FS });
    this.truFail = new Msg(g, 0.462, 0.617, 0.553, 0.649, 'FAIL', C.amber);
    // inverter buses: 115 V / 1, 26 V / 1, 26 V / 2, 115 V / 2
    const inv: [number, number, number, number][] = [[0.080, 0.157, 0.068, 0.179], [0.217, 0.294, 0.204, 0.316],
      [0.662, 0.739, 0.650, 0.761], [0.833, 0.910, 0.820, 0.931]];
    for (const [r0, r1, b0, b1] of inv) {
      this.invV.push(new Rd(g, r0, 0.697, r1, 0.729, 'V'));
      this.invBar.push(new BusBar(g, b0, b1, 0.734, 0.744));
    }
    this.invFail.push(new Msg(g, 0.077, 0.780, 0.168, 0.812, 'FAIL', C.amber));
    this.invFail.push(new Msg(g, 0.831, 0.780, 0.922, 0.812, 'FAIL', C.amber));
    text(g, X(0.122), Y(0.828), `INV${nb}1`, { anchor: 'middle', size: FS });
    text(g, X(0.879), Y(0.828), `INV${nb}2`, { anchor: 'middle', size: FS });
  }

  public update(): void {
    const test = num(ELEC.LAMP_TEST) > 0.5;
    const lamp = (lv: string): boolean => !test && num(lv) > 0.5;
    const ground = num('SIM ON GROUND', 'bool') > 0.5;
    // ---------------------------------------------------------------- DC (T-EL p79: synoptic green 18-32 V, digits white 18.0-32.0)
    const dcCol = (v: number): string => (inBand(v, 18, 32) ? C.green : C.amber);
    const dcDig = (r: Rd, v: number): void => r.set(Math.max(0, v).toFixed(1), v >= 18 && v <= 32 ? C.white : C.amber);
    const vM1 = busV('MAIN_BUS_1'), vM2 = busV('MAIN_BUS_2');
    this.nonEss1.set(dcCol(busV('NON_ESS_1'))); this.nonEss2.set(dcCol(busV('NON_ESS_2')));
    this.dc1.set(dcCol(busV('DC_BUS_1'))); this.dc2.set(dcCol(busV('DC_BUS_2')));
    const vEss = busV('ESS_BUS');
    this.ess.set(dcCol(vEss)); this.main1.set(dcCol(vM1)); this.main2.set(dcCol(vM2));
    dcDig(this.vEss, vEss); dcDig(this.vMain1, vM1); dcDig(this.vMain2, vM2);
    // ESS feed arrow: the main bus feeding the ESS bus through 10PP-A / 10PP-B (ELEC.ESS_SRC 1 / 2); none on TRU (3) - INFERRED,
    // the art draws both.  Also hidden while that main bus is dead (INFERRED).
    const src = Math.round(num(ELEC.ESS_SRC));
    show(this.essArrow[0], src === 1 && vM1 > 18); show(this.essArrow[1], src === 2 && vM2 > 18);
    // generator loads (GCU current), 0 while the line relay is open; amber above 400 A
    const amps = (r: Rd, gi: number, ln: keyof typeof LINE): void => {
      const a = lineOn(ln) ? Math.max(0, num(`ELECTRICAL GENERATOR AMPS:${gi}`, 'amperes')) : 0;
      r.set(String(Math.round(a)), a > 400 ? C.amber : C.white);
    };
    amps(this.aGenL, GEN.GEN_L, 'L_GLR_L'); amps(this.aApu, GEN.GEN_APU, 'L_GLR_APU'); amps(this.aGenR, GEN.GEN_R, 'L_GLR_R');
    // FAIL (amber) / OVHT (GEN amber per the T-EL table, BATT red) - order GEN LH, BATT 1, APU, BATT 2, GEN RH
    [LT.GEN_LH_FAIL, LT.BAT_1_FAIL, LT.GEN_APU_FAIL, LT.BAT_2_FAIL, LT.GEN_RH_FAIL].forEach((lv, i) => this.fail[i].set(lamp(lv)));
    [GEN_LH_OVHT, BAT_1_OVHT, GEN_APU_OVHT, BAT_2_OVHT, GEN_RH_OVHT].forEach((lv, i) => this.ovht[i].set(num(lv) > 0.5));
    this.dcTie.set(lineOn('L_BTR'));                                   // relay 9PP: TIE pb or BPCU auto (both gens off / EXT)
    show(this.dcExt, ground);                                          // EXT synoptic removed in flight
    this.dcExtBox.set(ground, undefined, lineOn('L_EPR') ? 'ON' : 'OFF');
    // ---------------------------------------------------------------- AC (98-132 VAC)
    const acCol = (v: number): string => (inBand(v, 98, 132) ? C.green : C.amber);
    const vA1 = busV('AC_BUS_1'), vA2 = busV('AC_BUS_2');
    this.acBus1.set(acCol(vA1)); this.acBus2.set(acCol(vA2));
    this.acV1.set(vA1, Math.round(num(AC1_PHASE_FAIL))); this.acV2.set(vA2, Math.round(num(AC2_PHASE_FAIL)));
    this.acTie.set(lineOn('L_AC_TIE'));
    show(this.acExt, ground);
    this.acExtBox.set(ground, undefined, lineOn('L_EXT_AC') ? 'ON' : 'OFF');
    this.altFail[0].set(lamp(LT.ALT_LH_FAIL)); this.altFail[1].set(lamp(LT.ALT_RH_FAIL));
    // TRU: green operating (ESS fed from the TRU), amber failed while selected, white off.  Fig 51 draws TRU FAIL with a white
    // TRU, so a failed TRU that is not selected (switch OFF) stays white (INFERRED); the FAIL box follows CAS TRU FAIL (FAIL.TRU)
    const truFail = num(FAIL.TRU) > 0.5, truSel = Math.round(num(OH.TRU)) !== 0;
    const truCol = truFail && truSel ? C.amber : (src === 3 ? C.green : C.white);
    setA(this.truBox, 'stroke', truCol); setA(this.truTxt, 'fill', truCol);
    this.truFail.set(truFail);
    // inverter buses: 115 V white / green 98-132, 26 V 16-30
    const invB: [keyof typeof BUS, number, number][] = [['AC115_BUS_1', 98, 132], ['AC26_BUS_1', 16, 30], ['AC26_BUS_2', 16, 30], ['AC115_BUS_2', 98, 132]];
    invB.forEach(([b, lo, hi], i) => {
      const v = busV(b), ok = inBand(v, lo, hi);
      this.invV[i].set(String(Math.max(0, Math.round(v))), ok ? C.white : C.amber);
      this.invBar[i].set(ok ? C.green : C.amber);
    });
    this.invFail[0].set(lamp(LT.INV_1_FAIL)); this.invFail[1].set(lamp(LT.INV_2_FAIL));
  }
}
