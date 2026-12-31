/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET RM-855 backup navigation display ('standby navigation display', v0.28, 2026-10-08).  the author: '... the backup engine gauges
// and the backup approach page'.  Sources: PRIMUS II guide A28-1146-121 ch. 14 (figs 14-1..14-6: 90 deg heading arc, VOR / ILS
// course pointer with a four-dot lateral deviation scale, glideslope scale + pointer with a localizer tuned (VOR pointer, readout and
// legend removed), VOR (circle, cyan) and ADF (diamond, white) bearing pointers with single / double out-of-view arrows, digital
// relative bearings, NAV / ADF frequency windows (white = tuned here, yellow = tuned elsewhere), CRS window (cursor home, TUNE large
// 10 deg / small 1 deg, cursor back to CRS 20 s after the last activity), DME distance, TO / FROM, marker beacons OM cyan / MM amber /
// IM white, failure dashes / X); TMJ 34 Navigation 9.5 (328JET: NAV and ADF of receiver No. 1, magnetic heading of AHRS 1, CRS
// generated in the RMU, the page called from PGE -> NAVIGATION).
// Sim: NAV 1 (NAV ACTIVE FREQUENCY / RADIAL / CDI / GSI / DME, HAS NAV / LOCALIZER / GLIDE SLOPE / DME), ADF 1 (ADF ACTIVE FREQUENCY,
// ADF RADIAL = relative bearing, ADF SIGNAL), MARKER BEACON STATE, PLANE HEADING DEGREES MAGNETIC.  The RMU's own course
// (L:DO328_RMU<n>_BKCRS, first set from NAV 1 OBS) drives the VOR deviation and TO / FROM from the radial (VOR: 5 deg per dot); the
// localizer deviation is the sim's CDI (2.5 dots full scale, as the PFD).  Tuning here writes NAV 1 / ADF 1 active.
// INFERRED: layout scaled from fig. 14-2 to the 576 x 666 display, pointer / arrow shapes, 'no signal' = pointer and deviation bar
// removed with amber dashes in the digital bearing.
import { C, LSK_Y, Txt, adfBcd, el, num, setL, show, showT, stepAdf, stepNav, wrap, wrap180 } from './RmuTune';

const CX = 288, CY = 470, R = 330;           // heading arc centre (= aircraft symbol) and radius: 90 deg of compass
const DOT = 52;                              // lateral deviation dot spacing
const GS = { x: 528, y: 418, dot: 46 };
type Fld = 'crs' | 'nav' | 'adf';

export class RmuNav {
  public readonly g: SVGGElement;
  private t: Record<string, Txt> = {};
  private card: SVGGElement; private crsG: SVGGElement; private dev: SVGGElement; private gsG: SVGGElement; private gsPtr: SVGPolygonElement;
  private vorHead: SVGGElement; private vorTail: SVGGElement; private adfHead: SVGGElement; private adfTail: SVGGElement;
  private arr: Record<string, SVGGElement> = {};
  private vorLeg: SVGGElement; private cursor: SVGRectElement;
  private cur: Fld = 'crs'; private lastAct = 0;
  private navLocal = 0; private adfLocal = 0; private pend: Record<string, { v: number; t: number }> = {};
  private crsInit = false; private cardHdg = NaN;

  constructor(parent: SVGGElement, private readonly idx: number) {
    const g = this.g = el('g', {}, parent);
    const ln = (x1: number, y1: number, x2: number, y2: number, stroke: string = C.white, w = 3, p: Element = g): SVGLineElement =>
      el('line', { x1, y1, x2, y2, stroke, 'stroke-width': w }, p);
    const T = (id: string, p: SVGGElement, x: number, y: number, size: number, fill: string, anchor = 'middle', s = ''): void => {
      this.t[id] = new Txt(p, x, y, size, fill, anchor, s);
    };
    const box = (x0: number, y0: number, x1: number, y1: number, title: string, tx: number): void => {
      el('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: 'none', stroke: C.white, 'stroke-width': 3 }, g);
      el('rect', { x: tx - 6, y: y0 - 13, width: title.length * 15 + 12, height: 26, fill: '#000' }, g);
      T('t' + title, g, tx, y0, 24, C.white, 'start', title);
    };
    // frequency windows, heading readout and the V lubber (fig. 14-2)
    box(30, 24, 222, 86, 'NAV', 52); box(354, 24, 546, 86, 'ADF', 376);
    T('nav', g, 126, 58, 40, C.white); T('adf', g, 450, 58, 40, C.white);
    T('hdg', g, CX, 34, 32, C.white);
    ln(222, 24, CX, 88); ln(354, 24, CX, 88); ln(CX, 88, CX, CY - R + 2);
    // heading arc (static) + card (ticks / labels rebuilt when the heading moves)
    const a0 = -45 * Math.PI / 180, a1 = 45 * Math.PI / 180;
    el('path', { d: `M ${CX + R * Math.sin(a0)} ${CY - R * Math.cos(a0)} A ${R} ${R} 0 0 1 ${CX + R * Math.sin(a1)} ${CY - R * Math.cos(a1)}`,
      fill: 'none', stroke: C.white, 'stroke-width': 3 }, g);
    this.card = el('g', {}, g);
    // out-of-view arrows: VOR single cyan, ADF double white (above the arc, left / right)
    const arrow = (id: string, x: number, y: number, dir: number, col: string, dbl: boolean): void => {
      const a = el('g', { transform: `translate(${x},${y})` }, g);
      for (const o of dbl ? [-5, 5] : [0]) {
        const ox = o, oy = -o * dir, tx = dir * 12 + ox, ty = 12 + oy;      // diagonal down / outward, double = two side by side
        el('path', { d: `M ${-dir * 12 + ox} ${-12 + oy} L ${tx} ${ty} M ${tx - dir * 11} ${ty} L ${tx} ${ty} L ${tx} ${ty - 11}`,
          stroke: col, 'stroke-width': 3, fill: 'none' }, a);
      }
      this.arr[id] = a;
    };
    arrow('vorL', 42, 118, -1, C.cyan, false); arrow('vorR', 534, 118, 1, C.cyan, false);
    arrow('adfL', 50, 156, -1, C.white, true); arrow('adfR', 526, 156, 1, C.white, true);
    // bearing pointers (stalk outside the arc; head: circle VOR / diamond ADF; tail: plain stalk / open bar)
    const ptr = (col: string, head: 'circle' | 'diamond' | 'bar' | 'none'): SVGGElement => {
      const p = el('g', {}, g);
      ln(CX, CY - R - 6, CX, CY - R - (head === 'none' ? 46 : 38), col, 3, p);
      if (head === 'circle') { el('circle', { cx: CX, cy: CY - R - 48, r: 10, fill: 'none', stroke: col, 'stroke-width': 3 }, p); }
      if (head === 'diamond') { el('polygon', { points: `${CX},${CY - R - 60} ${CX + 10},${CY - R - 48} ${CX},${CY - R - 36} ${CX - 10},${CY - R - 48}`, fill: 'none', stroke: col, 'stroke-width': 3 }, p); }
      if (head === 'bar') { el('rect', { x: CX - 6, y: CY - R - 58, width: 12, height: 20, fill: 'none', stroke: col, 'stroke-width': 3 }, p); }
      return p;
    };
    this.vorHead = ptr(C.cyan, 'circle'); this.vorTail = ptr(C.cyan, 'none');
    this.adfHead = ptr(C.white, 'diamond'); this.adfTail = ptr(C.white, 'bar');
    // course pointer, deviation bar and dots (rotate with the selected course)
    const cg = this.crsG = el('g', {}, g);
    ln(CX, CY - 212, CX, CY - 82, C.green, 8, cg);
    el('polygon', { points: `${CX},${CY - 236} ${CX + 15},${CY - 204} ${CX - 15},${CY - 204}`, fill: C.green }, cg);
    ln(CX, CY + 82, CX, CY + 172, C.green, 8, cg);
    for (const k of [-2, -1, 1, 2]) { el('circle', { cx: CX + k * DOT, cy: CY, r: 7, fill: 'none', stroke: C.white, 'stroke-width': 2.5 }, cg); }
    this.dev = el('g', {}, cg);
    ln(CX, CY - 70, CX, CY + 70, C.green, 8, this.dev);
    // aircraft symbol
    ln(CX, CY - 24, CX, CY + 22, C.white, 4); ln(CX - 26, CY - 4, CX + 26, CY - 4, C.white, 4); ln(CX - 11, CY + 18, CX + 11, CY + 18, C.white, 4);
    // glideslope scale + pointer (localizer tuned)
    const gg = this.gsG = el('g', {}, g);
    for (const k of [-2, -1, 1, 2]) { el('circle', { cx: GS.x, cy: GS.y + k * GS.dot, r: 7, fill: 'none', stroke: C.white, 'stroke-width': 2.5 }, gg); }
    this.gsPtr = el('polygon', { points: `${GS.x - 16},-8 ${GS.x - 2},-8 ${GS.x + 10},-14 ${GS.x + 10},14 ${GS.x - 2},8 ${GS.x - 16},8`, fill: 'none', stroke: C.green, 'stroke-width': 3 }, gg);
    // digital bearings
    this.vorLeg = el('g', {}, g);
    T('vorBrg', this.vorLeg, 28, 384, 30, C.cyan, 'start');
    el('circle', { cx: 40, cy: 418, r: 10, fill: 'none', stroke: C.cyan, 'stroke-width': 3 }, this.vorLeg);
    T('vorL', this.vorLeg, 58, 418, 26, C.cyan, 'start', 'VOR');
    T('adfBrg', g, 28, 468, 30, C.white, 'start');
    el('polygon', { points: '40,490 51,502 40,514 29,502', fill: 'none', stroke: C.white, 'stroke-width': 3 }, g);
    T('adfL', g, 58, 502, 26, C.white, 'start', 'ADF');
    // CRS / DME windows, TO / FROM, markers
    box(14, 574, 170, 642, 'CRS', 66); box(406, 574, 562, 642, 'DME', 458);
    T('crs', g, 92, 610, 38, C.green); T('dme', g, 484, 610, 38, C.green);
    T('tofr', g, 214, 614, 28, C.green); T('mkr', g, 356, 614, 28, C.cyan);
    this.cursor = el('rect', { x: 0, y: 0, width: 10, height: 10, fill: 'none', stroke: C.yellow, 'stroke-width': 3 }, g);
    void LSK_Y;
  }

  private lv(k: string): string { return `L:DO328_RMU${this.idx}_${k}`; }
  private rd(k: string, now: number, f: () => number): number { const p = this.pend[k]; return p && now - p.t < 400 ? p.v : f(); }
  private navF(now: number): number { return this.rd('nav', now, () => num('NAV ACTIVE FREQUENCY:1', 'MHz')); }
  private adfF(now: number): number { return this.rd('adf', now, () => num('ADF ACTIVE FREQUENCY:1', 'KHz')); }

  /** page called up: the cursor homes to CRS, the frequencies count as tuned here */
  public open(now: number): void {
    this.cur = 'crs'; this.lastAct = now; this.navLocal = this.navF(now); this.adfLocal = this.adfF(now);
  }
  public key(k: string, now: number): boolean {
    const f: Record<string, Fld> = { LSK_L1: 'nav', LSK_R1: 'adf', LSK_L6: 'crs' };
    if (!(k in f)) { return false; }
    this.cur = f[k]; this.lastAct = now; return true;
  }
  public knob(dO: number, dI: number, now: number): void {
    if (!dO && !dI) { return; }
    this.lastAct = now;
    if (this.cur === 'crs') { setL(this.lv('BKCRS'), wrap(Math.round(num(this.lv('BKCRS'))) + dO * 10 + dI, 360)); }
    else if (this.cur === 'nav') {
      const v = stepNav(this.navF(now), dO, dI); this.pend.nav = { v, t: now }; this.navLocal = v;
      SimVar.SetSimVarValue('K:NAV1_RADIO_SET_HZ', 'Hz', Math.round(v * 1e6));
    } else {
      const v = stepAdf(this.adfF(now), dO, dI); this.pend.adf = { v, t: now }; this.adfLocal = v;
      SimVar.SetSimVarValue('K:ADF_ACTIVE_SET', 'Frequency BCD32', adfBcd(v));
    }
  }

  private rot(e: Element, deg: number): void { e.setAttribute('transform', `rotate(${deg.toFixed(2)} ${CX} ${CY})`); }
  private buildCard(hdg: number): void {
    const g = this.card; while (g.firstChild) { g.removeChild(g.firstChild); }
    const first = Math.ceil((hdg - 45) / 5) * 5;
    for (let a = first; a <= hdg + 45 + 1e-6; a += 5) {
      const rel = (a - hdg) * Math.PI / 180, s = Math.sin(rel), c = Math.cos(rel), k = wrap(Math.round(a), 360);
      const len = k % 10 === 0 ? 22 : 12;
      el('line', { x1: CX + R * s, y1: CY - R * c, x2: CX + (R - len) * s, y2: CY - (R - len) * c, stroke: C.white, 'stroke-width': 3 }, g);
      if (k % 30 === 0) {
        const lab = k === 0 ? 'N' : k === 90 ? 'E' : k === 180 ? 'S' : k === 270 ? 'W' : String(k / 10);
        const x = CX + (R - 46) * s, y = CY - (R - 46) * c;
        const e = el('text', { x, y, fill: C.white, 'font-family': 'Arial, Helvetica, sans-serif', 'font-size': 30, 'text-anchor': 'middle',
          'dominant-baseline': 'central', transform: `rotate(${(a - hdg).toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)})` }, g);
        e.textContent = lab;
      }
    }
  }
  /** bearing pointer: head at rel (deg from the nose), tail opposite; returns whether the head or the tail is in view */
  private pointer(head: SVGGElement, tail: SVGGElement, rel: number | null): boolean {
    if (rel === null) { show(head, false); show(tail, false); return true; }
    const h = wrap180(rel), t = wrap180(rel + 180);
    show(head, Math.abs(h) <= 45); if (Math.abs(h) <= 45) { this.rot(head, h); }
    show(tail, Math.abs(t) <= 45); if (Math.abs(t) <= 45) { this.rot(tail, t); }
    return Math.abs(h) <= 45 || Math.abs(t) <= 45;
  }

  public draw(now: number): void {
    if (this.cur !== 'crs' && now - this.lastAct > 20000) { this.cur = 'crs'; }
    const hdg = wrap(num('PLANE HEADING DEGREES MAGNETIC', 'degrees'), 360);
    if (!this.crsInit) {
      this.crsInit = true;
      if (num(this.lv('BKCRS_SET')) < 0.5) { setL(this.lv('BKCRS'), Math.round(wrap(num('NAV OBS:1', 'degrees'), 360))); setL(this.lv('BKCRS_SET'), 1); }
    }
    const crs = wrap(Math.round(num(this.lv('BKCRS'))), 360);
    if (!(Math.abs(wrap180(hdg - this.cardHdg)) < 0.25)) { this.cardHdg = hdg; this.buildCard(hdg); }
    this.t.hdg.set(String(Math.round(hdg) % 360 || 360).padStart(3, '0'));
    // frequencies (white tuned here, yellow tuned elsewhere)
    const nf = this.navF(now), af = this.adfF(now);
    this.t.nav.set(nf > 100 ? nf.toFixed(2) : '---.--', nf > 100 ? (Math.abs(nf - this.navLocal) < 0.001 ? C.white : C.yellow) : C.amber);
    this.t.adf.set(af >= 100 ? af.toFixed(1) : '----.-', af >= 100 ? (Math.abs(af - this.adfLocal) < 0.01 ? C.white : C.yellow) : C.amber);
    // NAV 1: VOR from the radial against the RMU course, localizer from the sim's CDI
    const has = num('NAV HAS NAV:1', 'bool') > 0.5, loc = num('NAV HAS LOCALIZER:1', 'bool') > 0.5;
    this.rot(this.crsG, wrap180(crs - hdg));
    let dots = 0, tofr = '';
    if (has && loc) { dots = num('NAV CDI:1') / 127 * 2.5; }
    else if (has) {
      const r = num('NAV RADIAL:1', 'degrees'), from = Math.abs(wrap180(r - crs)) <= 90;
      dots = (from ? -wrap180(r - crs) : wrap180(r - crs - 180)) / 5; tofr = from ? 'FROM' : 'TO';
    }
    show(this.dev, has);
    this.dev.setAttribute('transform', `translate(${(Math.max(-2.4, Math.min(2.4, dots)) * DOT).toFixed(1)},0)`);
    this.t.tofr.set(tofr);
    const gs = loc && num('NAV HAS GLIDE SLOPE:1', 'bool') > 0.5;
    showT(this.gsG, loc); show(this.gsPtr, gs);
    if (gs) { this.gsPtr.setAttribute('transform', `translate(0,${(GS.y + Math.max(-1, Math.min(1, num('NAV GSI:1') / 127)) * 2 * GS.dot).toFixed(1)})`); }
    // bearing pointers + digital relative bearings (VOR removed with a localizer tuned)
    const vorRel = has && !loc ? wrap(num('NAV RADIAL:1', 'degrees') + 180 - hdg, 360) : null;
    const adfOk = num('ADF SIGNAL:1') > 0 && af >= 100, adfRel = adfOk ? wrap(num('ADF RADIAL:1', 'degrees'), 360) : null;
    showT(this.vorLeg, !loc);
    const vIn = this.pointer(this.vorHead, this.vorTail, vorRel);
    const aIn = this.pointer(this.adfHead, this.adfTail, adfRel);
    show(this.arr.vorL, !vIn && vorRel !== null && wrap180(vorRel) < 0); show(this.arr.vorR, !vIn && vorRel !== null && wrap180(vorRel) > 0);
    show(this.arr.adfL, !aIn && adfRel !== null && wrap180(adfRel) < 0); show(this.arr.adfR, !aIn && adfRel !== null && wrap180(adfRel) > 0);
    const deg = (v: number | null, col: string): [string, string] => v === null ? ['---°', C.amber] : [String(Math.round(v) % 360).padStart(3, '0') + '°', col];
    this.t.vorBrg.set(...deg(vorRel, C.cyan)); this.t.adfBrg.set(...deg(adfRel, C.white));
    // CRS, DME, markers
    this.t.crs.set(String(crs || 360).padStart(3, '0'));
    const dme = num('NAV HAS DME:1', 'bool') > 0.5 ? num('NAV DME:1', 'nautical miles') : -1;
    this.t.dme.set(dme < 0 ? '--.-' : dme < 100 ? dme.toFixed(1).padStart(4, '0') : String(Math.round(dme)), dme < 0 ? C.amber : C.green);
    const mk = Math.round(num('MARKER BEACON STATE'));
    this.t.mkr.set(mk === 1 ? 'OM' : mk === 2 ? 'MM' : mk === 3 ? 'IM' : '', mk === 1 ? C.cyan : mk === 2 ? C.amber : C.white);
    // cursor
    const b: Record<Fld, [number, number, number, number]> = { nav: [38, 34, 176, 48], adf: [362, 34, 176, 48], crs: [26, 588, 132, 46] };
    const r = b[this.cur];
    this.cursor.setAttribute('x', String(r[0])); this.cursor.setAttribute('y', String(r[1]));
    this.cursor.setAttribute('width', String(r[2])); this.cursor.setAttribute('height', String(r[3]));
  }
}
