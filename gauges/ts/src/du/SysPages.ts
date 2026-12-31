/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD system synoptic pages (EICAS pass, 2026-10-07): DOORS and APU; the other pages of the SYSTEM menus are placeholders.
// DOORS: TMJ Doors Fig. 17 (colour) + FCOM Doors p.4-9 (logic).  APU: TMJ APU Fig. 23 (colour) + FCOM APU p.1-6 (logic, ranges).
// Positions are the normalised training-art frame measured on those figures (DuKit X / Y).
import { readDoors } from '../shared/Doors';
import { GEN } from '../shared/ElecTopology';
import { AIR, APU, LT, OH } from '../shared/LVars';
import { Annun, C, H, Readout, S, X, Y, arcPath, line, num, poly, polar, rect, setA, setT, show, svg, text } from './DuKit';

export interface SysPage { g: SVGGElement; update(now: number, flash: boolean): void; }

/** page not built yet: title + note */
export class PlaceholderPage implements SysPage {
  public g: SVGGElement;
  constructor(p: Element, title: string) {
    this.g = svg('g', {}, p);
    text(this.g, X(0.5), Y(0.40), title, { anchor: 'middle', size: S(0.032) });
    text(this.g, X(0.5), Y(0.45), 'SYNOPTIC NOT MODELLED YET', { anchor: 'middle', size: S(0.022), fill: C.grey });
  }
  public update(): void { }
}

// =================================================================================================== DOORS
/** door / hatch symbol: side bar (swings out when open), square (hatch, GND AIR, EXT AIR) or the slanted baggage bar */
class DoorSym {
  private g: SVGGElement; private bar: SVGRectElement; private x: SVGGElement; private open: Annun;
  constructor(p: Element, private kind: 'side' | 'square' | 'slant', cx: number, cy: number, w: number, h: number, private swing: number,
    openBox: [number, number, number, number], private pivot: [number, number], private base = 0) {
    this.g = svg('g', {}, p);
    this.bar = rect(this.g, cx - w / 2, cy - h / 2, w, h, { fill: C.green });
    this.x = svg('g', {}, this.g);
    const d = S(0.024);
    line(this.x, cx - d, cy - d, cx + d, cy + d, C.amber, Math.max(2, S(0.003))); line(this.x, cx - d, cy + d, cx + d, cy - d, C.amber, Math.max(2, S(0.003)));
    const [a, b, c, e] = openBox;
    this.open = new Annun(p, X(a), Y(b), X(c), Y(e), 'OPEN', C.red, S(0.026));
  }
  public set(open: boolean, sens1: boolean, sens2: boolean): void {
    show(this.x, sens2); show(this.bar, !sens2);
    this.open.set(open && !sens2);
    setA(this.bar, 'fill', sens2 ? C.amber : (open ? C.red : (sens1 ? C.amber : C.green)));
    if (this.kind !== 'square') {
      const [px, py] = this.pivot, base = this.base;
      setA(this.bar, 'transform', `rotate(${open ? base + this.swing : base} ${px.toFixed(1)} ${py.toFixed(1)})`);
    }
  }
}

export class DoorsPage implements SysPage {
  public g: SVGGElement;
  private syms: DoorSym[] = [];                      // DOOR_LIST order: PAX, SERVICE, BAGGAGE, EMERG_L, EMERG_R, HATCH, GND_AIR, EXT_AIR
  private swFail: Annun;
  constructor(p: Element) {
    const g = this.g = svg('g', {}, p), lw = Math.max(2.5, S(0.0034));
    // fuselage outline (TMJ Doors Fig. 17)
    poly(g, [[X(0.317), Y(0.729)], [X(0.317), Y(0.215)], [X(0.354), Y(0.130)], [X(0.493), Y(0.074)], [X(0.633), Y(0.130)], [X(0.670), Y(0.218)],
      [X(0.670), Y(0.729)], [X(0.597), Y(0.844)], [X(0.395), Y(0.844)], [X(0.385), Y(0.822)]], { stroke: C.white, sw: lw, closed: false });
    line(g, X(0.317), Y(0.729), X(0.336), Y(0.763), C.white, lw);                 // baggage taper (LH) up to the door
    line(g, X(0.317), Y(0.273), X(0.670), Y(0.273), C.white, lw);                 // cockpit / cabin
    line(g, X(0.317), Y(0.729), X(0.670), Y(0.729), C.white, lw);                 // cabin / baggage
    const fs = S(0.026);
    text(g, X(0.496), Y(0.148), 'COCKPIT', { anchor: 'middle', size: S(0.031) });
    text(g, X(0.448), Y(0.202), 'HATCH', { anchor: 'end', size: fs });
    text(g, X(0.340), Y(0.312), 'PAX', { size: fs });
    text(g, X(0.645), Y(0.312), 'EMERG', { anchor: 'end', size: fs });
    'CABIN'.split('').forEach((ch, i) => text(g, X(0.493), Y(0.440 + i * 0.0293), ch, { anchor: 'middle', size: S(0.03) }));
    text(g, X(0.556), Y(0.481), 'GND', { size: fs }); text(g, X(0.556), Y(0.510), 'AIR', { size: fs });
    text(g, X(0.340), Y(0.651), 'EMERG', { size: fs });
    text(g, X(0.645), Y(0.651), 'SERVICE', { anchor: 'end', size: fs });
    text(g, X(0.492), Y(0.786), 'BAGGAGE', { anchor: 'middle', size: S(0.031) });
    text(g, X(0.456), Y(0.827), 'EXT AIR', { size: S(0.022) });
    const bw = X(0.326) - X(0.309), bh = Y(0.336) - Y(0.286);
    // PAX (LH fwd, swings out forward-left), SERVICE (RH aft), BAGGAGE (LH taper), EMERG L (LH aft), EMERG R (RH fwd), HATCH, GND AIR, EXT AIR
    this.syms.push(new DoorSym(g, 'side', X(0.317), Y(0.311), bw, bh, 35, [0.180, 0.297, 0.287, 0.327], [X(0.317), Y(0.286)]));
    this.syms.push(new DoorSym(g, 'side', X(0.670), Y(0.653), bw, bh, -35, [0.700, 0.638, 0.807, 0.668], [X(0.670), Y(0.628)]));
    const A: [number, number] = [X(0.336), Y(0.763)], B: [number, number] = [X(0.385), Y(0.822)];
    const len = Math.hypot(B[0] - A[0], B[1] - A[1]), ang = -Math.atan2(B[0] - A[0], B[1] - A[1]) * 180 / Math.PI;
    this.syms.push(new DoorSym(g, 'slant', (A[0] + B[0]) / 2, (A[1] + B[1]) / 2, bw, len, 60, [0.185, 0.765, 0.291, 0.797], A, ang));
    this.syms.push(new DoorSym(g, 'side', X(0.317), Y(0.653), bw, bh, 35, [0.180, 0.638, 0.287, 0.668], [X(0.317), Y(0.628)]));
    this.syms.push(new DoorSym(g, 'side', X(0.670), Y(0.311), bw, bh, -35, [0.700, 0.297, 0.807, 0.327], [X(0.670), Y(0.286)]));
    this.syms.push(new DoorSym(g, 'square', X(0.493), Y(0.2015), S(0.053), S(0.053), 0, [0.534, 0.188, 0.641, 0.218], [0, 0]));
    this.syms.push(new DoorSym(g, 'square', X(0.6475), Y(0.495), S(0.024), S(0.024), 0, [0.700, 0.480, 0.807, 0.510], [0, 0]));
    this.syms.push(new DoorSym(g, 'square', X(0.435), Y(0.8275), S(0.017), S(0.017), 0, [0.255, 0.812, 0.362, 0.842], [0, 0]));
    this.swFail = new Annun(g, X(0.700), Y(0.077), X(0.921), Y(0.106), 'SWITCH FAIL', C.amber, S(0.026));
  }
  public update(): void {
    const d = readDoors();
    d.forEach((s, i) => this.syms[i].set(s.open, s.sens1, s.sens2));
    this.swFail.set(d.some(s => s.sens1 || s.sens2));
  }
}

// =================================================================================================== APU
/** APU round dial (double white arc from 12 o'clock, amber band, red tick, pointer, cyan readout box) */
class ApuDial {
  private arcO: SVGPathElement; private arcI: SVGPathElement; private amb: SVGPathElement; private red: SVGLineElement; private ptr: SVGLineElement;
  public box: Readout;
  constructor(p: Element, private cx: number, private cy: number, private r: number, label: string, lx: number, ly: number, box: [number, number, number, number]) {
    const g = svg('g', {}, p), w = Math.max(2.5, S(0.0034));
    this.arcO = svg('path', { d: '', fill: 'none', stroke: C.white, 'stroke-width': w }, g);
    this.arcI = svg('path', { d: '', fill: 'none', stroke: C.white, 'stroke-width': w }, g);
    this.amb = svg('path', { d: '', fill: 'none', stroke: C.amber, 'stroke-width': r * 0.11 }, g);
    const [a0, b0] = polar(cx, cy, r * 0.86, 0), [a1, b1] = polar(cx, cy, r * 1.06, 0);
    line(g, a0, b0, a1, b1, C.white, w);
    this.red = line(g, 0, 0, 0, 0, C.red, w * 1.3);
    this.ptr = line(g, cx, cy, cx, cy - r, C.white, w);
    text(g, lx, ly, label, { anchor: 'middle', size: S(0.026) });
    this.box = new Readout(p, X(box[0]), Y(box[1]), X(box[2]), Y(box[3]), C.cyan, S(0.026));
  }
  /** angles in degrees (12 o'clock = 0, clockwise) */
  public set(a: number, ambA0: number, redA: number, colour: string, digits: string): void {
    const ri = this.r * 0.9;
    setA(this.arcO, 'd', arcPath(this.cx, this.cy, this.r, 0, ambA0)); setA(this.arcI, 'd', arcPath(this.cx, this.cy, ri, 0, ambA0));
    setA(this.amb, 'd', arcPath(this.cx, this.cy, this.r * 0.95, ambA0, redA));
    const [r0x, r0y] = polar(this.cx, this.cy, ri * 0.97, redA), [r1x, r1y] = polar(this.cx, this.cy, this.r * 1.08, redA);
    setA(this.red, 'x1', r0x.toFixed(1)); setA(this.red, 'y1', r0y.toFixed(1)); setA(this.red, 'x2', r1x.toFixed(1)); setA(this.red, 'y2', r1y.toFixed(1));
    const [px, py] = polar(this.cx, this.cy, this.r * 0.92, Math.max(0, Math.min(300, a)));
    setA(this.ptr, 'x2', px.toFixed(1)); setA(this.ptr, 'y2', py.toFixed(1)); setA(this.ptr, 'stroke', colour);
    this.box.set(digits, colour);
  }
}

export class ApuPage implements SysPage {
  public g: SVGGElement;
  private n: ApuDial; private egt: ApuDial;
  private ready: Annun; private sov: Annun; private faults: Annun[] = []; private genOvht: Annun; private genFail: Annun;
  private amps: Readout; private elecLine: SVGPolylineElement; private bleedLine: SVGPolylineElement; private downLine: SVGPolylineElement;
  private arrows: SVGPolygonElement[] = []; private vBar: SVGLineElement; private vFail: Annun; private leak: Annun;
  constructor(p: Element) {
    const g = this.g = svg('g', {}, p), lw = Math.max(2.5, S(0.0034)), fs = S(0.026);
    const r = S(0.1029);
    this.n = new ApuDial(g, X(0.328), Y(0.195), r, 'N', X(0.320), Y(0.041), [0.251, 0.079, 0.317, 0.112]);
    this.egt = new ApuDial(g, X(0.660), Y(0.195), r, 'EGT', X(0.655), Y(0.041), [0.584, 0.079, 0.649, 0.112]);
    this.ready = new Annun(g, X(0.320), Y(0.329), X(0.662), Y(0.359), 'READY TO LOAD', C.cyan, fs);
    this.sov = new Annun(g, X(0.320), Y(0.359), X(0.662), Y(0.390), 'FUEL SOV CLOSED', C.cyan, fs);
    const fl = ['OVERSPEED', 'OVERTEMP EGT', 'OVERCURRENT ECU', 'OIL PRESS LOW', 'OIL TEMP HIGH'], fy = [0.410, 0.441, 0.470, 0.499, 0.529, 0.559];
    fl.forEach((t, i) => this.faults.push(new Annun(g, X(0.320), Y(fy[i]), X(0.662), Y(fy[i + 1]), t, C.amber, fs)));
    // ELECTRIC branch
    text(g, X(0.183), Y(0.381), 'ELECTRIC', { anchor: 'middle', size: fs });
    this.arrows.push(poly(g, [[X(0.180), Y(0.405)], [X(0.180) - S(0.012), Y(0.425)], [X(0.180) + S(0.012), Y(0.425)]], { fill: C.green }) as SVGPolygonElement);
    this.elecStub = poly(g, [[X(0.180), Y(0.425)], [X(0.180), Y(0.437)]], { stroke: C.green, sw: lw, closed: false }) as unknown as SVGPolylineElement;
    this.amps = new Readout(g, X(0.129), Y(0.437), X(0.232), Y(0.469), C.cyan, fs);
    text(g, X(0.236), Y(0.454), 'A', { size: fs });
    this.genOvht = new Annun(g, X(0.095), Y(0.480), X(0.264), Y(0.510), 'GEN OVHT', C.amber, fs);
    this.genFail = new Annun(g, X(0.095), Y(0.510), X(0.264), Y(0.541), 'GEN FAIL', C.amber, fs);
    // main lines: APU -> ELECTRIC PWR (left) and -> BLEED (right) -> valve -> LEAK -> ECS / ENGINE ATS
    const eL = poly(g, [[X(0.180), Y(0.469)], [X(0.180), Y(0.728)], [X(0.485), Y(0.728)], [X(0.485), Y(0.765)]], { stroke: C.green, sw: lw, closed: false });
    this.elecLine = eL as unknown as SVGPolylineElement;
    this.bleedLine = poly(g, [[X(0.525), Y(0.765)], [X(0.525), Y(0.728)], [X(0.831), Y(0.728)], [X(0.831), Y(0.661)]], { stroke: C.green, sw: lw, closed: false }) as unknown as SVGPolylineElement;
    this.downLine = poly(g, [[X(0.831), Y(0.587)], [X(0.831), Y(0.541)]], { stroke: C.green, sw: lw, closed: false }) as unknown as SVGPolylineElement;
    const up = poly(g, [[X(0.833), Y(0.510)], [X(0.833), Y(0.494)], [X(0.751), Y(0.494)], [X(0.751), Y(0.455)]], { stroke: C.green, sw: lw, closed: false });
    const up2 = poly(g, [[X(0.833), Y(0.494)], [X(0.912), Y(0.494)], [X(0.912), Y(0.455)]], { stroke: C.green, sw: lw, closed: false });
    const ext = line(g, X(0.831), Y(0.573), X(0.880), Y(0.573), C.green, lw);
    this.extra = [up as unknown as SVGPolylineElement, up2 as unknown as SVGPolylineElement, ext as unknown as SVGPolylineElement];
    for (const ax of [0.751, 0.912]) {
      this.arrows.push(poly(g, [[X(ax), Y(0.436)], [X(ax) - S(0.012), Y(0.456)], [X(ax) + S(0.012), Y(0.456)]], { fill: C.green }) as SVGPolygonElement);
    }
    text(g, X(0.752), Y(0.420), 'ECS', { anchor: 'middle', size: fs });
    text(g, X(0.912), Y(0.393), 'ENGINE', { anchor: 'middle', size: fs }); text(g, X(0.912), Y(0.419), 'ATS', { anchor: 'middle', size: fs });
    text(g, X(0.920), Y(0.576), 'EXT', { anchor: 'middle', size: fs });
    this.leakFill = line(g, X(0.831), Y(0.541), X(0.833), Y(0.510), C.green, lw);
    this.leak = new Annun(g, X(0.774), Y(0.510), X(0.887), Y(0.541), 'LEAK', C.amber, fs);
    // APU bleed SOV (FCOM APU p5): bar across = closed (green), along = open (white); FAIL amber on disagree
    const vc: [number, number] = [X(0.831), Y(0.624)], vr = S(0.0366);
    svg('circle', { cx: vc[0], cy: vc[1], r: vr, fill: 'none', stroke: C.white, 'stroke-width': lw }, g);
    this.vBar = line(g, vc[0], vc[1] - vr, vc[0], vc[1] + vr, C.white, lw);
    this.vFail = new Annun(g, X(0.679), Y(0.621), X(0.765), Y(0.651), 'FAIL', C.amber, fs);
    text(g, X(0.281), Y(0.709), 'ELECTRIC', { anchor: 'middle', size: fs }); text(g, X(0.425), Y(0.709), 'PWR', { anchor: 'middle', size: fs });
    text(g, X(0.680), Y(0.709), 'BLEED', { anchor: 'middle', size: fs }); text(g, X(0.506), Y(0.786), 'APU', { anchor: 'middle', size: fs });
    this.vc = vc; this.vr = vr;
  }
  private extra: SVGPolylineElement[] = []; private elecStub!: SVGPolylineElement; private leakFill!: SVGLineElement; private vc: [number, number] = [0, 0]; private vr = 0;

  public update(): void {
    const n = num(APU.N), egt = num(APU.EGT), state = num(APU.STATE), avail = num(APU.AVAIL) > 0.5;
    // N (FCOM APU p2): 0-102 % white, 103-108 % amber, > 108 % red; analog 0-108 %, 2.7 deg per % (108 % at 291.6 deg, INFERRED)
    const nCol = n > 108 ? C.red : (n > 102.5 ? C.amber : C.white);
    this.n.set(n * 2.7, 103 * 2.7, 108 * 2.7, nCol, String(Math.round(n)));
    // EGT (FCOM APU p2): white to 680 C; red limit 974 C (start, < 50 % RPM) falling to 732 C (>= 87 %); dial scaled so the red line
    // sits at 291.6 deg like the N dial (INFERRED)
    const red = n < 50 ? 974 : (n >= 87 ? 732 : 974 - (n - 50) / 37 * 242);
    const k = 291.6 / red, eCol = egt > red ? C.red : (egt > 680 ? C.amber : C.white);
    this.egt.set(egt * k, 680 * k, 291.6, eCol, String(Math.max(0, Math.round(egt))));
    this.ready.set(avail);
    this.sov.set(num(APU.FUEL_SOV) < 0.5 && num(OH.APU_MASTER) > 0.5);
    const cause = Math.round(num(APU.CAUSE));                // 1 OVERSPEED, 2 OVERTEMP EGT, 3 OVERCURRENT ECU, 4 OIL PRESS LOW, 5 OIL TEMP HIGH
    this.faults.forEach((f, i) => f.set(cause === i + 1));
    // generator (DC GEN APU, FCOM Electric): load in A, amber above 400 A; GEN FAIL from the overhead FAIL logic; OVHT not modelled
    const gOn = num(LT.GEN_APU_ON) > 0.5 && num('L:DO328_LAMP_TEST') < 0.5;
    const a = num(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_APU}`, 'amperes');
    this.amps.set(String(Math.round(gOn ? a : 0)), a > 400 ? C.amber : C.white);
    this.genFail.set(num(LT.GEN_APU_FAIL) > 0.5 && num('L:DO328_LAMP_TEST') < 0.5); this.genOvht.set(false);
    // lines: green with the APU running / feeding, white otherwise (INFERRED - the art only shows the running state)
    const running = state === 1 || state === 2, lcv = num(AIR.APU_LCV) > 0.5;
    const eCol2 = running && gOn ? C.green : C.white;
    setA(this.elecLine, 'stroke', eCol2); setA(this.elecStub, 'stroke', eCol2); setA(this.arrows[0], 'fill', eCol2);
    setA(this.bleedLine, 'stroke', running ? C.green : C.white);
    const down = running && avail && lcv;
    setA(this.downLine, 'stroke', down ? C.green : C.white); this.extra.forEach(e => setA(e, 'stroke', down ? C.green : C.white));
    setA(this.arrows[1], 'fill', down ? C.green : C.white); setA(this.arrows[2], 'fill', down ? C.green : C.white);
    const [cx, cy] = this.vc, r = this.vr;
    if (lcv) { setA(this.vBar, 'x1', cx); setA(this.vBar, 'y1', cy - r); setA(this.vBar, 'x2', cx); setA(this.vBar, 'y2', cy + r); setA(this.vBar, 'stroke', C.white); }
    else { setA(this.vBar, 'x1', cx - r); setA(this.vBar, 'y1', cy); setA(this.vBar, 'x2', cx + r); setA(this.vBar, 'y2', cy); setA(this.vBar, 'stroke', C.green); }
    this.vFail.set(false); this.leak.set(false);
    show(this.leakFill, true); setA(this.leakFill, 'stroke', down ? C.green : C.white);
  }
}
export { H, setT };
