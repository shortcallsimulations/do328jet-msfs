/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD ECS page (SYSTEM 2/3 -> ECS): air conditioning + bleed air synoptic.  Spec sys/ref/pages_sys23.md section 2
// (elements C1-C32, valve colour logic 2.2, other logic 2.3).  Art: TMJ Air Conditioning Fig 55 / Starting Fig 18 / Pneumatic Fig 20
// (colour), FCOM ECS page (B/W: REC FAN FAIL and X-BLEED FAIL slots), colour handout p22 (valve legends).
// Valve symbol: circle + bar, bar ALONG the duct = open, ACROSS = closed.  Colour: green = normal state, white = non-normal state the
// crew selected, amber + FAIL box = valve not in its commanded position after the FAIL timer (computed here, commanded vs actual).
import { SysPage } from '../SysPages';
import { AIR, ENG } from '../../shared/LVars';
import { OHX } from '../../shared/OhGen';
import { C, Readout, S, X, Y, busOk, line, num, poly, setA, setT, show, svg, text } from '../DuKit';

const LW = Math.max(2.5, S(0.0034)), FSZ = S(0.026), VR = S(0.031), BOX_W = Math.max(2, S(0.003));

/** message box: outline + text in one colour, filled black so it hides the duct behind it; drawn only while active */
class Msg {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string, size = FSZ) {
    this.g = svg('g', {}, p);
    this.r = svg('rect', { x: X(x0), y: Y(y0), width: X(x1) - X(x0), height: Y(y1) - Y(y0), fill: C.black, stroke: colour, 'stroke-width': BOX_W }, this.g);
    this.t = text(this.g, (X(x0) + X(x1)) / 2, (Y(y0) + Y(y1)) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size });
    show(this.g, false);
  }
  public set(on: boolean, colour?: string, label?: string): void {
    show(this.g, on);
    if (colour) { setA(this.r, 'stroke', colour); setA(this.t, 'fill', colour); }
    if (label !== undefined) { setT(this.t, label); }
  }
}

/** filled flow arrow head, tip at (x, y) in raster px, pointing 'u' / 'l' / 'r' */
function head(p: Element, x: number, y: number, dir: 'u' | 'l' | 'r', colour = C.green): void {
  const L = S(0.021), h = S(0.0115);
  const pts: [number, number][] = dir === 'u' ? [[x, y], [x - h, y + L], [x + h, y + L]]
    : dir === 'l' ? [[x, y], [x + L, y - h], [x + L, y + h]] : [[x, y], [x - L, y - h], [x - L, y + h]];
  poly(p, pts, { fill: colour });
}

/** valve: black-filled circle (hides the duct) + diameter bar; optional FAIL box */
class Valve {
  private circ: SVGCircleElement; private bar: SVGLineElement; private fail: Msg | null; private since = -1;
  private cx: number; private cy: number;
  constructor(p: Element, xn: number, yn: number, private vertDuct: boolean, fail?: [number, number, number, number]) {
    this.cx = X(xn); this.cy = Y(yn);
    this.circ = svg('circle', { cx: this.cx, cy: this.cy, r: VR, fill: C.black, stroke: C.green, 'stroke-width': LW }, p);
    this.bar = line(p, this.cx, this.cy - VR, this.cx, this.cy + VR, C.green, LW);
    this.fail = fail ? new Msg(p, fail[0], fail[1], fail[2], fail[3], 'FAIL', C.amber) : null;
  }
  public draw(open: boolean, colour: string): void {
    const vBar = this.vertDuct === open, cx = this.cx, cy = this.cy;
    setA(this.bar, 'x1', vBar ? cx : cx - VR); setA(this.bar, 'x2', vBar ? cx : cx + VR);
    setA(this.bar, 'y1', vBar ? cy - VR : cy); setA(this.bar, 'y2', vBar ? cy + VR : cy);
    setA(this.bar, 'stroke', colour); setA(this.circ, 'stroke', colour);
  }
  /** commanded vs actual (spec 2.2): during the FAIL timer the commanded position in its settled colour (INFERRED), after it the
   *  actual position in amber + FAIL box */
  public judge(cmd: boolean, act: boolean, now: number, tFail: number, openCol: string, shutCol: string): void {
    if (cmd === act) { this.since = -1; } else if (this.since < 0) { this.since = now; }
    const failed = this.since >= 0 && now - this.since >= tFail * 1000;
    const pos = failed ? act : cmd;
    this.draw(pos, failed ? C.amber : (pos ? openCol : shutCol));
    if (this.fail) { this.fail.set(failed); }
  }
  /** v0.50: actual position, amber + FAIL when the systems host reports a disagree (AIR.SOV_FAIL, timers there) */
  public state(act: boolean, failed: boolean, openCol: string, shutCol: string): void {
    this.draw(act, failed ? C.amber : (act ? openCol : shutCol));
    if (this.fail) { this.fail.set(failed); }
  }
}

export class EcsPage implements SysPage {
  public g: SVGGElement;
  private flow: Msg; private tCkp: Readout; private tCab: Readout; private recFwd: Msg; private recAft: Msg;
  private packL: Valve; private packR: Valve; private atsL: Valve; private atsR: Valve; private mdL: Valve; private mdR: Valve;
  private hpL: Valve; private hpR: Valve; private xb: Valve; private apu: Valve;
  private hxL: Msg; private hxR: Msg; private ovhtPackL: Msg; private ovhtPackR: Msg;
  private stackL: Msg[] = []; private stackR: Msg[] = []; private apuLeak: Msg;
  private pL: Readout; private pR: Readout;

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p), G = C.green;
    const pl = (pts: [number, number][]): void => { poly(g, pts.map(q => [X(q[0]), Y(q[1])] as [number, number]), { stroke: G, sw: LW, closed: false }); };
    const lbl = (xn: number, yn: number, t: string, anchor = 'middle'): void => { text(g, X(xn), Y(yn), t, { anchor, size: FSZ }); };

    // ------------------------------------------------------------ ducts (static green, spec 0 INFERRED)
    pl([[0.144, 0.783], [0.144, 0.403], [0.855, 0.403], [0.855, 0.783]]);                       // C6 pack-outlet manifold + LH / RH risers
    pl([[0.280, 0.403], [0.280, 0.223], [0.310, 0.223]]); head(g, X(0.333), Y(0.223), 'r');       // C7 LH supply -> CABIN
    pl([[0.709, 0.403], [0.709, 0.118], [0.680, 0.118]]); head(g, X(0.654), Y(0.118), 'l');       // C7 RH supply -> COCKPIT
    // C11 crossbleed duct with the C14 ATS branches up to the ENGINE ATS arrows (C16)
    pl([[0.097, 0.112], [0.097, 0.248], [0.046, 0.248], [0.046, 0.529], [0.952, 0.529], [0.952, 0.248], [0.904, 0.248], [0.904, 0.112]]);
    head(g, X(0.097), Y(0.094), 'u'); head(g, X(0.904), Y(0.094), 'u');
    pl([[0.607, 0.529], [0.607, 0.783]]);                                                       // C28 APU line
    pl([[0.430, 0.783], [0.430, 0.648], [0.607, 0.648]]);                                       // C32 EXT (HP ground connector)
    pl([[0.144, 0.754], [0.276, 0.754], [0.276, 0.783]]);                                       // C22 LH HP port
    pl([[0.855, 0.752], [0.711, 0.752], [0.711, 0.783]]);                                       // C25 RH HP port

    // ------------------------------------------------------------ compartments (C1-C5)
    svg('rect', { x: X(0.331), y: Y(0.044), width: X(0.654) - X(0.331), height: Y(0.290) - Y(0.044), rx: S(0.004), fill: 'none', stroke: G, 'stroke-width': LW }, g);
    line(g, X(0.331), Y(0.168), X(0.654), Y(0.168), G, LW);
    this.flow = new Msg(g, 0.370, 0.006, 0.613, 0.039, 'ECONOMY', C.cyan);
    lbl(0.484, 0.058, 'COCKPIT'); lbl(0.483, 0.183, 'CABIN');
    this.tCkp = new Readout(g, X(0.441), Y(0.072), X(0.525), Y(0.104), C.cyan, FSZ);
    this.tCab = new Readout(g, X(0.441), Y(0.198), X(0.525), Y(0.230), C.cyan, FSZ);
    lbl(0.530, 0.088, '°C', 'start'); lbl(0.530, 0.213, '°C', 'start');
    this.recFwd = new Msg(g, 0.370, 0.120, 0.613, 0.152, 'REC FAN FAIL', C.amber);
    this.recAft = new Msg(g, 0.370, 0.245, 0.613, 0.277, 'REC FAN FAIL', C.amber);

    // ------------------------------------------------------------ engine ATS (C15-C18)
    lbl(0.097, 0.041, 'ENGINE'); lbl(0.097, 0.071, 'ATS'); lbl(0.862, 0.042, 'ENGINE'); lbl(0.862, 0.073, 'ATS');
    this.atsL = new Valve(g, 0.097, 0.172, true, [0.142, 0.120, 0.240, 0.153]);
    this.atsR = new Valve(g, 0.904, 0.172, true, [0.775, 0.120, 0.861, 0.153]);
    this.pL = new Readout(g, X(0.143), Y(0.159), X(0.228), Y(0.191), C.cyan, FSZ); lbl(0.233, 0.176, 'PSI', 'start');
    this.pR = new Readout(g, X(0.776), Y(0.159), X(0.861), Y(0.191), C.cyan, FSZ); lbl(0.771, 0.176, 'PSI', 'end');

    // ------------------------------------------------------------ packs, X-BLEED (C8-C13)
    this.hxL = new Msg(g, 0.021, 0.285, 0.263, 0.316, 'HX FAN FAIL', C.amber); this.ovhtPackL = new Msg(g, 0.021, 0.316, 0.263, 0.347, 'PACK OVHT', C.amber);
    this.hxR = new Msg(g, 0.724, 0.285, 0.966, 0.316, 'HX FAN FAIL', C.amber); this.ovhtPackR = new Msg(g, 0.724, 0.316, 0.966, 0.347, 'PACK OVHT', C.amber);
    this.packL = new Valve(g, 0.144, 0.472, true); this.packR = new Valve(g, 0.855, 0.472, true);
    lbl(0.190, 0.475, 'LH PACK', 'start'); lbl(0.814, 0.475, 'RH PACK', 'end'); lbl(0.458, 0.475, 'X-BLEED');
    this.xb = new Valve(g, 0.442, 0.529, false, [0.300, 0.548, 0.397, 0.580]);

    // ------------------------------------------------------------ bleed sources (C19-C31)
    const rows = [0.546, 0.576, 0.607, 0.637], words = ['OVPRSS', 'OVHT', 'LEAK'];
    words.forEach((w, i) => {
      this.stackL.push(new Msg(g, 0.023, rows[i], 0.266, rows[i + 1], w, C.amber));
      this.stackR.push(new Msg(g, 0.736, rows[i], 0.978, rows[i + 1], w, C.amber));
    });
    this.apuLeak = new Msg(g, 0.488, 0.604, 0.731, 0.637, 'LEAK', C.amber);
    this.mdL = new Valve(g, 0.144, 0.696, true, [0.042, 0.738, 0.139, 0.771]);
    this.hpL = new Valve(g, 0.201, 0.754, false, [0.246, 0.715, 0.343, 0.748]);
    this.mdR = new Valve(g, 0.855, 0.696, true, [0.861, 0.738, 0.958, 0.771]);
    this.hpR = new Valve(g, 0.786, 0.752, false, [0.657, 0.715, 0.754, 0.748]);
    this.apu = new Valve(g, 0.607, 0.696, true, [0.470, 0.715, 0.568, 0.747]);
    lbl(0.147, 0.799, 'LP'); lbl(0.278, 0.799, 'HP'); lbl(0.208, 0.828, 'LH'); lbl(0.350, 0.767, 'BLEED');
    lbl(0.432, 0.799, 'EXT'); lbl(0.604, 0.828, 'APU');
    lbl(0.713, 0.799, 'HP'); lbl(0.859, 0.799, 'LP'); lbl(0.789, 0.828, 'RH');
  }

  public update(now: number): void {
    const on = (k: keyof typeof OHX): boolean => num(OHX[k]) > 0.5;
    const b = (n: string): boolean => num(n) > 0.5;
    const bit = (n: string, m: number): boolean => (Math.round(num(n)) & m) !== 0;

    // C1 flow mode (F-AC p6): ECONOMY = FLOW MODE pb in (solenoid powered from DC BUS 1 or 2), HIGH = out / unpowered (AirLogic)
    const econ = on('FLOW_MODE') && (busOk(8) || busOk(9));
    this.flow.set(true, C.cyan, econ ? 'ECONOMY' : 'HIGH');
    // C3 / C4 zone temperatures: white integer in AUTO, dashes below 12 / above 35 deg C or in MAN (F-AC p5, p19)
    const temp = (v: number, man: boolean): string => (man || v < 12 || v > 35 ? '--' : String(Math.round(v)));
    this.tCkp.set(temp(num(AIR.T_CKP), on('TEMP_COCKPIT_MAN')));
    this.tCab.set(temp(num(AIR.T_CAB), on('TEMP_CABIN_MAN')));
    // C5 REC FAN FAIL: fwd fan under COCKPIT, aft fan under CABIN (EcsLogic, 5 s start blanking)
    this.recFwd.set(bit(AIR.REC_FAN_FAIL, 1)); this.recAft.set(bit(AIR.REC_FAN_FAIL, 2));
    // C10 HX FAN FAIL / PACK OVHT (pack overheat relay latched, T-AC p25 / p83)
    this.hxL.set(b(AIR.HX_FAN_FAIL_L)); this.hxR.set(b(AIR.HX_FAN_FAIL_R));
    this.ovhtPackL.set(b(AIR.PACK_OVHT_L)); this.ovhtPackR.set(b(AIR.PACK_OVHT_R));

    // C8 / C9 pack FCSOVs: selected position only (F-AC p17) - green open (pb in), white closed (INFERRED)
    this.packL.draw(on('PACK_LH'), on('PACK_LH') ? C.green : C.white);
    this.packR.draw(on('PACK_RH'), on('PACK_RH') ? C.green : C.white);

    // C15 ATS (start) valves: commanded open by the FADEC while a start / vent runs, open = white, closed = green, FAIL after 3 s
    // (T-PN p32; F-PN p3 says 2 s)
    const startL = num(ENG.START_L) > 0, startR = num(ENG.START_R) > 0;
    this.atsL.judge(startL, b(ENG.ATS_L), now, 3, C.white, C.green);
    this.atsR.judge(startR, b(ENG.ATS_R), now, 3, C.white, C.green);
    // C18 starting pressure = duct pressure upstream of the ATS valve: white 0-62, amber > 62, amber dashes > 80 psig (T-ST p23)
    const psi = (r: Readout, v: number): void => {
      if (v > 80) { r.set('--', C.amber); } else { r.set(String(Math.max(0, Math.round(v))), v > 62 ? C.amber : C.white); }
    };
    const dL = num(AIR.DUCT_L), dR = num(AIR.DUCT_R);
    psi(this.pL, dL); psi(this.pR, dR);

    // v0.50: valve positions and disagree flags from BleedLogic (AIR.SOV_FAIL bits 1 LH MD, 2 RH MD, 4 LH HP, 8 RH HP, 16 APU LCV,
    // 32 X-BLEED; timers 3 / 3 / 15 / 10 s, F-PN p2-3) - the commanded state includes the lockout / fire / interlock logic there.
    // C21 / C25 main-duct PRSOVs: open green, closed white
    this.mdL.state(b(AIR.BLEED_L), bit(AIR.SOV_FAIL, 1), C.green, C.white);
    this.mdR.state(b(AIR.BLEED_R), bit(AIR.SOV_FAIL, 2), C.green, C.white);
    // C22 / C25 HP PRSOVs: closed (automatically or selected) green, open white
    this.hpL.state(b(AIR.HP_L), bit(AIR.SOV_FAIL, 4), C.white, C.green);
    this.hpR.state(b(AIR.HP_R), bit(AIR.SOV_FAIL, 8), C.white, C.green);
    // C12 X-BLEED: closed green, open white
    this.xb.state(b(AIR.XBLEED), bit(AIR.SOV_FAIL, 32), C.white, C.green);
    // C30 APU load control valve: closed green, open white
    this.apu.state(b(AIR.APU_LCV), bit(AIR.SOV_FAIL, 16), C.white, C.green);

    // C19 / C20 bleed duct messages (T-AC p83): OVPRSS > 41 psi (also from the duct pressure), OVHT, LEAK
    const stack = (m: Msg[], fault: string, duct: number): void => {
      m[0].set(bit(fault, 1) || duct > 41); m[1].set(bit(fault, 2)); m[2].set(bit(fault, 4));
    };
    stack(this.stackL, AIR.BLEED_FAULT_L, dL); stack(this.stackR, AIR.BLEED_FAULT_R, dR);
    this.apuLeak.set(b(AIR.APU_LEAK));
  }
}
