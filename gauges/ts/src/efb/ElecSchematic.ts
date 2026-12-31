// DO328JET EFB - 328 Systems > ELEC: live pilot's-guide electrical schematic (v1.93e, 2026-11-18).
// the author 2026-11-17: replace the systems pages with "a visual schematic like you'd see in a pilots guide"; design r2 approved 2026-11-18
// ("Start with 1-3": own component icons, current-flow direction, tap a bus -> its overhead breakers; font = the avionics' D-DIN).
// Our own drawing of our network (gauges/elec_model.py, TMJ ATA 24 Fig. 31 / 48); colour logic like the EICAS ELECTR page.
// Static drawing = SVG with presentation attributes only (no CSS on SVG in the sim's view, as acplan.ts); flow chevrons, tap targets,
// the info card and the breaker sheet are HTML (CSS animation works on HTML in Coherent).  Portrait 744 px wide.
import { BATT, BUS, GEN, LINE } from '../shared/ElecTopology';
import { APU, ELEC, FAIL, LT, OH } from '../shared/LVars';
import { CBS } from '../shared/OhGen';
import { el, onTap, onTapStop } from './ui';
import { extDcAvail } from '../shared/Gse';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
const NS = 'http://www.w3.org/2000/svg';
export const ESC_H = 770;                       // drawing height (px); the info card sits below it
const K = {
  dc: '#34C759', ac: '#40B8F5', inv: '#B48CFF', dead: '#454B54', amber: '#FFB000', txt: '#E8EAED', dim: '#9AA0A6', faint: '#5F6670',
  panel: '#1C1F24', bg: '#14161A', grid: '#262A30', blue: '#40B8F5',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';
type Pt = [number, number];
type BusKey = keyof typeof BUS; type LineKey = keyof typeof LINE;

/** one SVG element whose attributes are written only when they change */
class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}

export class ElecSchematic {
  private svg: SVGSVGElement; private flowL: HTMLElement; private cardEl: HTMLElement;
  private ups: (() => void)[] = [];
  private flows: Record<string, HTMLElement> = {};
  private sel = ''; private selBox!: Node;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];
  private cardT!: HTMLElement; private cardL!: HTMLElement; private cardS!: HTMLElement; private cardB!: HTMLElement;
  private st: Record<string, number> = {};

  constructor(page: HTMLElement, upd: (() => void)[], private num: Num, private setL: SetL) {
    const root = el('div', 'esc', page);
    const wrap = el('div', 'esc-wrap', root);
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(ESC_H)); this.svg.setAttribute('viewBox', `0 0 744 ${ESC_H}`);
    wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', wrap);
    this.draw(wrap);
    this.cardEl = el('div', 'esc-card', root);
    this.buildCard();
    upd.push(() => this.update());
  }

  // ======================================================================== SVG helpers
  private s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  private t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true, p?: Element): Node {
    const n = this.s('text', { x, y, 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR }, p);
    n.e.textContent = s; return n;
  }
  private wire(pts: Pt[], col: () => string, w = 5): void {
    const n = this.s('polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: K.dead, 'stroke-width': w,
      'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    this.ups.push(() => n.set('stroke', col()));
  }
  private bar(x0: number, x1: number, y: number, col: () => string, h = 10): void {
    const n = this.s('rect', { x: x0, y: y - h / 2, width: x1 - x0, height: h, rx: 3, fill: K.dead });
    this.ups.push(() => n.set('fill', col()));
  }
  /** contactor / relay: terminals 20 px apart on the wire; closed = bar between them, open = bar swung 38 deg */
  private relay(x: number, y: number, closed: () => boolean, col: () => string, vertical = true, label?: string, side: 'l' | 'r' = 'r'): void {
    const g = this.s('g', {});
    const a: Pt = vertical ? [x, y - 10] : [x - 10, y]; const b: Pt = vertical ? [x, y + 10] : [x + 10, y];
    const open: Pt = vertical ? [x + 12, y + 6] : [x + 6, y - 12];
    const bl = this.s('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: K.dead, 'stroke-width': 3.5, 'stroke-linecap': 'round' }, g.e);
    const c1 = this.s('circle', { cx: a[0], cy: a[1], r: 4.2, fill: K.bg, stroke: K.dead, 'stroke-width': 2.5 }, g.e);
    const c2 = this.s('circle', { cx: b[0], cy: b[1], r: 4.2, fill: K.bg, stroke: K.dead, 'stroke-width': 2.5 }, g.e);
    if (label) { this.t(vertical ? x + (side === 'r' ? 15 : -15) : x, vertical ? y + 4 : y + 26, label, 11, K.faint, vertical ? (side === 'r' ? 'start' : 'end') : 'middle', true, g.e); }
    this.ups.push(() => {
      const c = col(), cl = closed(); const tip = cl ? b : open;
      bl.set('x2', tip[0]); bl.set('y2', tip[1]); bl.set('stroke', c); c1.set('stroke', c); c2.set('stroke', c);
    });
  }
  private icon(kind: string, cx: number, cy: number): Node[] {
    const g = this.s('g', {}); const out: Node[] = [];
    const st = (n: Node): Node => { out.push(n); return n; };
    const sw = { fill: 'none', 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', stroke: K.faint };
    if (kind === 'batt') {
      st(this.s('rect', { x: cx - 15, y: cy - 9, width: 30, height: 20, rx: 3, ...sw }, g.e));
      st(this.s('path', { d: `M${cx - 10},${cy - 11} h6 M${cx + 4},${cy - 11} h6 M${cx - 10},${cy + 1} h6 M${cx - 7},${cy - 2} v6 M${cx + 4},${cy + 1} h6`, ...sw }, g.e));
    } else if (kind === 'gen' || kind === 'alt') {
      st(this.s('circle', { cx, cy, r: 15, ...sw }, g.e));
      st(this.s('path', { d: `M${cx + 15},${cy} h5`, ...sw, 'stroke-width': 3 }, g.e));
      const tt = this.t(cx, cy + 3, 'G', 14, K.faint, 'middle', true, g.e); out.push(tt); tt.e.setAttribute('data-fill', '1');
      st(this.s('path', { d: kind === 'gen' ? `M${cx - 6},${cy + 7} h12 M${cx - 6},${cy + 10.5} h12` : `M${cx - 7},${cy + 9} q3.5,-4 7,0 t7,0`, ...sw, 'stroke-width': 1.7 }, g.e));
    } else if (kind === 'plug') {
      st(this.s('rect', { x: cx - 11, y: cy - 4, width: 22, height: 16, rx: 4, ...sw }, g.e));
      st(this.s('path', { d: `M${cx - 5},${cy - 4} v-9 M${cx + 5},${cy - 4} v-9 M${cx},${cy + 12} v5`, ...sw }, g.e));
    } else {   // tru (~ to =) / inv (= to ~)
      st(this.s('rect', { x: cx - 14, y: cy - 14, width: 28, height: 28, rx: 3, ...sw }, g.e));
      st(this.s('path', { d: `M${cx - 14},${cy + 14} L${cx + 14},${cy - 14}`, ...sw, 'stroke-width': 1.6 }, g.e));
      const wave = (x: number, y: number): string => `M${x - 5},${y} q2.5,-3.5 5,0 t5,0`;
      const eq = (x: number, y: number): string => `M${x - 5},${y - 2} h10 M${x - 5},${y + 2} h10`;
      const [a, b] = kind === 'tru' ? [wave(cx - 6, cy - 6), eq(cx + 6, cy + 6)] : [eq(cx - 6, cy - 6), wave(cx + 6, cy + 6)];
      st(this.s('path', { d: a + ' ' + b, ...sw, 'stroke-width': 1.7 }, g.e));
    }
    return out;
  }
  /** source / converter box: outline + icon follow col(); name, sub-caption, a live value line and an optional amber flag */
  private box(id: string, x: number, y: number, w: number, h: number, name: string, sub: string, ic: string, col: () => string,
              val: () => [string, string], flag?: () => string): void {
    const r = this.s('rect', { x, y, width: w, height: h, rx: 9, fill: K.panel, stroke: K.dead, 'stroke-width': 2.5 });
    const icn = this.icon(ic, x + 26, y + h / 2);
    const tx = x + 26 + (w - 26) / 2 + 3;
    this.t(tx, y + 22, name, 16, K.txt);
    this.t(tx, y + 38, sub, 12, K.dim, 'middle', false);
    const v = this.t(tx, y + h - 10, '', 15, K.txt);
    let fr: Node | null = null; let ft: Node | null = null;
    if (flag) {
      fr = this.s('rect', { x: x + w - 44, y: y - 10, width: 44, height: 19, rx: 4, fill: K.amber, visibility: 'hidden' });
      ft = this.t(x + w - 22, y + 4, '', 12, '#111', 'middle', true); ft.set('visibility', 'hidden');
    }
    this.ups.push(() => {
      const c = col(); r.set('stroke', c);
      const ic2 = c === K.dead ? K.faint : c;
      for (const n of icn) { n.set(n.e.getAttribute('data-fill') ? 'fill' : 'stroke', ic2); }
      const [s, vc] = val(); v.text(s); v.set('fill', vc);
      if (flag && fr && ft) { const f = flag(); fr.set('visibility', f ? 'visible' : 'hidden'); ft.set('visibility', f ? 'visible' : 'hidden'); ft.text(f); }
    });
    this.tap(id, x, y, w, h);
  }
  private busLabel(x: number, y: number, name: string, sub: string[], anchor = 'start'): void {
    this.t(x, y, name, 14, K.txt, anchor);
    sub.forEach((s, i) => this.t(x, y + 16 + i * 15, s, 12, K.dim, anchor, false));
  }
  /** invisible HTML tap target over a drawing element -> info card */
  private tap(id: string, x: number, y: number, w: number, h: number): void {
    const d = el('div', 'esc-hit', this.flowL.parentElement as HTMLElement);
    d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px';
    onTap(d, () => this.select(id, x, y, w, h));
  }

  // ======================================================================== flow chevrons (HTML, CSS opacity wave)
  /** chevrons along a polyline in the direction of the points; the group is shown / hidden by the update */
  private flow(id: string, pts: Pt[], bar = false): void {
    const g = el('div', 'esc-fg', this.flowL); g.style.display = 'none';
    const step = bar ? 18 : 14, speed = 70, period = 1.2;
    let dist = 0;
    for (let i = 0; i + 1 < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; const L = Math.hypot(x1 - x0, y1 - y0); if (L < 1) { continue; }
      const ux = (x1 - x0) / L, uy = (y1 - y0) / L; const ang = Math.atan2(uy, ux) * 180 / Math.PI;
      for (let d = 7; d < L - 3; d += step) {
        const c = el('div', 'esc-fw' + (bar ? ' b' : ''), g);
        const s = bar ? 7 : 5;
        c.style.left = (x0 + ux * d - s / 2 - 1) + 'px'; c.style.top = (y0 + uy * d - s / 2 - 1) + 'px';
        c.style.transform = `rotate(${(ang + 45).toFixed(0)}deg)`;
        c.style.animationDelay = (-(period - ((dist + d) / speed) % period)).toFixed(2) + 's';
      }
      dist += L;
    }
    this.flows[id] = g;
  }
  private show(id: string, on: boolean): void { const g = this.flows[id]; if (g) { const v = on ? 'block' : 'none'; if (g.style.display !== v) { g.style.display = v; } } }

  // ======================================================================== state
  private v(b: BusKey): number { return this.num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts'); }
  private ln(n: LineKey): boolean { return this.num(`LINE CONNECTION ON:${LINE[n]}`, 'bool') > 0.5; }
  private lamp(n: string): boolean { return this.num(ELEC.LAMP_TEST) < 0.5 && this.num(n) > 0.5; }
  private dcC(v: number): string { return v > 18 && v < 32 ? K.dc : (v > 5 ? K.amber : K.dead); }
  private acC(v: number): string { return v > 98 && v < 132 ? K.ac : (v > 20 ? K.amber : K.dead); }
  private invC(v: number, lo: number, hi: number): string { return v > lo && v < hi ? K.inv : (v > lo / 5 ? K.amber : K.dead); }

  private draw(wrap: HTMLElement): void {
    const S = this.st; const g = (k: string): number => S[k] || 0;
    const on = (k: string): boolean => g(k) > 0.5;
    const dc = (b: BusKey): string => this.dcC(g(b)); const ac = (b: BusKey): string => this.acC(g(b));
    void wrap;
    // ---------------------------------------------------------------- frame
    this.t(12, 22, 'DC  28 V', 13, K.faint, 'start');
    this.s('line', { x1: 10, y1: 382, x2: 734, y2: 382, stroke: K.grid, 'stroke-width': 1.5 });
    this.t(12, 404, 'AC  115 / 200 V', 13, K.faint, 'start');
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 10, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });

    // ---------------------------------------------------------------- DC: wires first
    const yS = 34, yH = 136, yM = 204, yL = 296;
    const BX = [10, 130, 250, 382, 502, 622]; const CX = BX.map(x => x + 56);
    const [cB1, cGL, cEX, cAP, cGR, cB2] = CX;
    // batteries -> hot buses -> battery relays -> main buses
    this.wire([[cB1, yS + 70], [cB1, yH]], () => dc('HOT_BUS_1')); this.wire([[cB2, yS + 70], [cB2, yH]], () => dc('HOT_BUS_2'));
    this.wire([[cB1, yH], [cB1, 160]], () => dc('HOT_BUS_1')); this.wire([[cB2, yH], [cB2, 160]], () => dc('HOT_BUS_2'));
    this.wire([[cB1, 180], [cB1, yM]], () => on('L_BATRLY_1') ? dc('HOT_BUS_1') : K.dead);
    this.wire([[cB2, 180], [cB2, yM]], () => on('L_BATRLY_2') ? dc('HOT_BUS_2') : K.dead);
    this.relay(cB1, 170, () => on('L_BATRLY_1'), () => dc('HOT_BUS_1'), true, 'BATT', 'r');
    this.relay(cB2, 170, () => on('L_BATRLY_2'), () => dc('HOT_BUS_2'), true, 'BATT', 'l');
    this.bar(10, 122, yH, () => dc('HOT_BUS_1')); this.bar(622, 734, yH, () => dc('HOT_BUS_2'));
    this.t(12, yH - 11, 'HOT 1', 12, K.dim, 'start'); this.t(732, yH - 11, 'HOT 2', 12, K.dim, 'end');
    // generators / external / APU feeders
    const feeder = (x: number, line: string, label: string): void => {
      this.wire([[x, yS + 70], [x, 160]], () => on(line) ? K.dc : K.dead);
      this.wire([[x, 180], [x, yM]], () => on(line) ? K.dc : K.dead);
      this.relay(x, 170, () => on(line), () => on(line) ? K.dc : K.dead, true, label);
    };
    feeder(cGL, 'L_GLR_L', 'GLR'); feeder(cEX, 'L_EPR', 'EPR'); feeder(cAP, 'L_GLR_APU', 'GLR'); feeder(cGR, 'L_GLR_R', 'GLR');
    // main buses + tie
    this.bar(10, 330, yM, () => dc('MAIN_BUS_1')); this.bar(414, 734, yM, () => dc('MAIN_BUS_2'));
    this.t(78, yM - 12, 'MAIN BUS 1', 14, K.txt, 'start'); this.t(572, yM - 12, 'MAIN BUS 2', 14, K.txt, 'start');
    const v1 = this.t(250, yM - 12, '', 14, K.txt, 'start'); const v2 = this.t(454, yM - 12, '', 14, K.txt, 'start');
    this.ups.push(() => { for (const [n, b] of [[v1, 'MAIN_BUS_1'], [v2, 'MAIN_BUS_2']] as [Node, BusKey][]) {
      const vv = g(b); n.text(vv > 5 ? vv.toFixed(1) + ' V' : ''); n.set('fill', vv > 18 && vv < 32 ? K.txt : K.amber); } });
    const tieC = (): string => on('L_BTR') && (g('MAIN_BUS_1') > 5 || g('MAIN_BUS_2') > 5) ? K.dc : K.dead;
    this.wire([[330, yM], [362, yM]], () => on('L_BTR') ? tieC() : dc('MAIN_BUS_1'));
    this.wire([[382, yM], [414, yM]], () => on('L_BTR') ? tieC() : dc('MAIN_BUS_2'));
    this.relay(372, yM, () => on('L_BTR'), () => on('L_BTR') ? tieC() : K.faint, false);
    this.t(372, yM - 20, 'BUS TIE', 12, K.dim);
    const tieT = this.t(372, yM + 30, '', 12, K.faint);
    this.ups.push(() => { tieT.text(on('L_BTR') ? 'CLOSED' : 'OPEN'); tieT.set('fill', on('L_BTR') ? K.dc : K.faint); });
    this.tap('TIE', 340, yM - 34, 64, 70);
    // lower buses: NON ESS 1 | DC BUS 1 | ESSENTIAL | DC BUS 2 | NON ESS 2
    const drop = (x: number, upper: () => string, closed: (() => boolean) | null, lower: () => string, label?: string): void => {
      this.wire([[x, yM], [x, yL - 62]], upper);
      this.wire([[x, yL - 42], [x, yL]], lower);
      if (closed) { this.relay(x, yL - 52, closed, upper, true, label); } else {
        const f = this.s('rect', { x: x - 6, y: yL - 61, width: 12, height: 18, rx: 2, fill: K.bg, stroke: K.dead, 'stroke-width': 2.5 });
        this.ups.push(() => f.set('stroke', upper())); this.t(x + 13, yL - 48, 'fuse', 11, K.faint, 'start');
      }
    };
    drop(cB1, () => dc('MAIN_BUS_1'), () => on('L_NEBR_1'), () => on('L_NEBR_1') ? dc('NON_ESS_1') : K.dead, 'NON-ESS');
    drop(202, () => dc('MAIN_BUS_1'), null, () => dc('DC_BUS_1'));
    drop(300, () => dc('MAIN_BUS_1'), () => on('L_CHOR_A'), () => on('L_CHOR_A') ? dc('ESS_BUS') : K.dead);
    drop(444, () => dc('MAIN_BUS_2'), () => on('L_CHOR_B'), () => on('L_CHOR_B') ? dc('ESS_BUS') : K.dead);
    drop(542, () => dc('MAIN_BUS_2'), null, () => dc('DC_BUS_2'));
    drop(cB2, () => dc('MAIN_BUS_2'), () => on('L_NEBR_2'), () => on('L_NEBR_2') ? dc('NON_ESS_2') : K.dead, 'NON-ESS');
    this.t(372, yL - 48, 'change-over', 11, K.faint);
    this.bar(10, 122, yL, () => dc('NON_ESS_1')); this.bar(142, 262, yL, () => dc('DC_BUS_1')); this.bar(282, 462, yL, () => dc('ESS_BUS'));
    this.bar(482, 602, yL, () => dc('DC_BUS_2')); this.bar(622, 734, yL, () => dc('NON_ESS_2'));
    this.busLabel(10, yL + 24, 'NON ESS 1', ['cabin · galley']);
    this.busLabel(142, yL + 24, 'DC BUS 1', ['COM 2 · FMS', 'AP servo · NWS']);
    this.busLabel(290, yL + 24, 'ESSENTIAL BUS', ['PFD 1 · MFD 1 · EICAS', 'COM 1 · NAV 1 · INV 1']);
    this.busLabel(482, yL + 24, 'DC BUS 2', ['PFD 2 · MFD 2', 'ADC 2 · AHRS 2']);
    this.busLabel(622, yL + 24, 'NON ESS 2', ['INV 2 · cabin']);
    const shed1 = this.t(122, yL - 12, '', 12, K.amber, 'end'); const shed2 = this.t(734, yL - 12, '', 12, K.amber, 'end');
    const essT = this.t(372, yL - 12, '', 12, K.amber, 'middle');
    this.ups.push(() => {
      shed1.text(on('L_NEBR_1') || g('MAIN_BUS_1') < 5 ? '' : 'SHED'); shed2.text(on('L_NEBR_2') || g('MAIN_BUS_2') < 5 ? '' : 'SHED');
      essT.text(on('L_TRU') ? 'ON TRU' : '');
    });
    // TRU -> ESS (up), diode
    this.wire([[452, 410], [452, yL]], () => on('L_TRU') ? K.dc : K.dead);
    const dio = this.s('path', { d: 'M445,360 L459,360 L452,348 Z', fill: K.dead }); const dio2 = this.s('rect', { x: 444, y: 344, width: 16, height: 2.5, fill: K.dead });
    this.ups.push(() => { const c = on('L_TRU') ? K.dc : K.dead; dio.set('fill', c); dio2.set('fill', c); });

    // ---------------------------------------------------------------- AC
    const yA = 416, yAB = 540;
    const acFeed = (x: number, line: string, label: string): void => {
      this.wire([[x, yA + 70], [x, yAB - 30]], () => on(line) ? K.ac : K.dead);
      this.wire([[x, yAB - 10], [x, yAB]], () => on(line) ? K.ac : K.dead);
      this.relay(x, yAB - 20, () => on(line), () => on(line) ? K.ac : K.dead, true, label, 'l');
    };
    acFeed(cB1, 'L_ALR_L', 'ALR'); acFeed(cGL, 'L_EXT_AC', 'EPR'); acFeed(cB2, 'L_ALR_R', 'ALR');
    this.bar(10, 300, yAB, () => ac('AC_BUS_1')); this.bar(444, 734, yAB, () => ac('AC_BUS_2'));
    const acT = (): string => on('L_AC_TIE') ? K.ac : K.dead;
    this.wire([[300, yAB], [362, yAB]], () => on('L_AC_TIE') ? acT() : ac('AC_BUS_1'));
    this.wire([[382, yAB], [444, yAB]], () => on('L_AC_TIE') ? acT() : ac('AC_BUS_2'));
    this.relay(372, yAB, () => on('L_AC_TIE'), () => on('L_AC_TIE') ? K.ac : K.faint, false);
    this.t(372, yAB + 30, 'AC TIE', 12, K.dim);
    this.tap('ACTIE', 340, yAB - 24, 64, 64);
    this.busLabel(10, yAB + 24, 'AC BUS 1', ['hyd pump A · windshield']);
    this.busLabel(452, yAB + 24, 'AC BUS 2', ['hyd pump B · windshield']);
    const a1 = this.t(300, yAB + 24, '', 14, K.txt, 'end'); const a2 = this.t(734, yAB + 24, '', 14, K.txt, 'end');
    this.ups.push(() => { for (const [n, b] of [[a1, 'AC_BUS_1'], [a2, 'AC_BUS_2']] as [Node, BusKey][]) {
      const vv = g(b); n.text(vv > 20 ? Math.round(vv) + ' V' : ''); n.set('fill', vv > 98 && vv < 132 ? K.txt : K.amber); } });
    // TRU inputs (selector 1 / 2)
    this.wire([[262, yAB], [262, 504], [432, 504], [432, 478]], () => on('L_TRU_SEL_1') ? ac('AC_BUS_1') : K.dead, 4);
    this.wire([[602, yAB], [602, 504], [472, 504], [472, 478]], () => on('L_TRU_SEL_2') ? ac('AC_BUS_2') : K.dead, 4);
    const truSel = this.t(452, 522, '', 11, K.faint);
    this.ups.push(() => { const s = Math.round(g('TRU_SW')); truSel.text(s === 1 ? 'TRU sw  1' : (s === 2 ? 'TRU sw  2' : 'TRU sw  OFF')); });
    // inverters (400 Hz)
    const yI = 640;
    const inv = (x0: number, n: 1 | 2, fed: string): void => {
      const k = (n === 1 ? 'INV1' : 'INV2');
      const b115: BusKey = n === 1 ? 'AC115_BUS_1' : 'AC115_BUS_2', b26: BusKey = n === 1 ? 'AC26_BUS_1' : 'AC26_BUS_2';
      this.t(x0, yI - 34, fed, 12, K.faint, 'start');
      const col = (): string => this.lamp(n === 1 ? LT.INV_1_FAIL : LT.INV_2_FAIL) ? K.amber : (on(n === 1 ? 'L_INV_1' : 'L_INV_2') ? K.inv : K.dead);
      this.wire([[x0 + 120, yI], [x0 + 166, yI]], col);
      this.wire([[x0 + 146, yI], [x0 + 146, yI + 34], [x0 + 166, yI + 34]], col, 4);
      this.bar(x0 + 166, x0 + 270, yI, () => this.invC(g(b115), 98, 132), 9); this.bar(x0 + 166, x0 + 270, yI + 34, () => this.invC(g(b26), 16, 30), 9);
      this.t(x0 + 278, yI + 5, '115 V', 13, K.txt, 'start'); this.t(x0 + 278, yI + 39, '26 V', 13, K.txt, 'start');
      this.box(k, x0, yI - 24, 120, 58, `INV ${n}`, '400 Hz', 'inv', col, () => ['', K.txt],
        () => this.lamp(n === 1 ? LT.INV_1_FAIL : LT.INV_2_FAIL) ? 'FAIL' : '');
    };
    inv(10, 1, 'from ESS BUS'); inv(384, 2, 'from NON ESS 2');
    this.t(10, yI + 70, 'instrument / avionics AC (inverter buses swap over if one inverter fails)', 12, K.dim, 'start', false);
    // legend
    let lx = 10; const ly = 742;
    for (const [c, s] of [[K.dc, 'DC powered'], [K.ac, 'AC powered'], [K.inv, '400 Hz'], [K.dead, 'not powered'], [K.amber, 'fault / out of limits']] as [string, string][]) {
      this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: c }); this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false);
      lx += 40 + s.length * 6.3 + 10;
    }

    // ---------------------------------------------------------------- source boxes (on top of the wires)
    const amps = (a: number, warn = 400): [string, string] => [Math.round(a) + ' A', a > warn ? K.amber : K.txt];
    const batt = (n: 1 | 2): void => {
      const rl = n === 1 ? 'L_BATRLY_1' : 'L_BATRLY_2', hot: BusKey = n === 1 ? 'HOT_BUS_1' : 'HOT_BUS_2';
      this.box(n === 1 ? 'BATT1' : 'BATT2', BX[n === 1 ? 0 : 5], yS, 112, 70, `BATT ${n}`, '24 V NiCd', 'batt',
        () => this.lamp(n === 1 ? LT.BAT_1_FAIL : LT.BAT_2_FAIL) ? K.amber : dc(hot),
        () => { if (!on(rl)) { return ['OFF', K.faint]; } const a = g(n === 1 ? 'BLOAD1' : 'BLOAD2');
          return Math.abs(a) < 0.5 ? ['0 A', K.txt] : (a > 0 ? ['−' + Math.round(a) + ' A', K.amber] : ['+' + Math.round(-a) + ' A', K.txt]); },
        () => this.lamp(n === 1 ? LT.BAT_1_FAIL : LT.BAT_2_FAIL) ? 'FAIL' : '');
    };
    batt(1); batt(2);
    const gen = (id: string, x: number, name: string, line: string, gi: string, failL: string): void => {
      this.box(id, x, yS, 112, 70, name, '28 V DC', 'gen', () => this.lamp(failL) ? K.amber : (on(line) ? K.dc : K.dead),
        () => on(line) ? amps(g(gi)) : ['OFF', K.faint], () => this.lamp(failL) ? 'FAIL' : '');
    };
    gen('GENL', BX[1], 'GEN LH', 'L_GLR_L', 'AGL', LT.GEN_LH_FAIL); gen('GENR', BX[4], 'GEN RH', 'L_GLR_R', 'AGR', LT.GEN_RH_FAIL);
    gen('APU', BX[3], 'APU GEN', 'L_GLR_APU', 'AGA', LT.GEN_APU_FAIL);
    this.box('EXTDC', BX[2], yS, 112, 70, 'EXT DC', 'ground power', 'plug', () => on('L_EPR') ? K.dc : K.dead,
      () => on('L_EPR') ? ['ON', K.dc] : (on('XDC') ? ['AVAIL', K.blue] : ['OFF', K.faint]));
    // AC sources + TRU
    const alt = (id: string, x: number, name: string, line: string, gi: string, failL: string): void => {
      this.box(id, x, yA, 112, 70, name, '30 kVA', 'alt', () => this.lamp(failL) ? K.amber : (on(line) ? K.ac : K.dead),
        () => on(line) ? amps(g(gi), 9999) : ['OFF', K.faint], () => this.lamp(failL) ? 'FAIL' : '');
    };
    alt('ALTL', BX[0], 'ALT LH', 'L_ALR_L', 'AAL', LT.ALT_LH_FAIL); alt('ALTR', BX[5], 'ALT RH', 'L_ALR_R', 'AAR', LT.ALT_RH_FAIL);
    this.box('EXTAC', BX[1], yA, 112, 70, 'EXT AC', 'ground power', 'plug', () => on('L_EXT_AC') ? K.ac : K.dead,
      () => on('L_EXT_AC') ? ['ON', K.ac] : (this.lamp(LT.EXT_AC_AVAIL) ? ['AVAIL', K.blue] : ['OFF', K.faint]));
    const truFail = (): boolean => g('TRU_SW') > 0.5 && !on('L_TRU') || on('FTRU');
    this.box('TRU', 392, 410, 120, 66, 'TRU', 'AC → 28 V DC', 'tru',
      () => truFail() ? K.amber : (on('L_TRU') ? K.dc : (on('L_TRU_SEL_1') || on('L_TRU_SEL_2') ? K.ac : K.dead)),
      () => on('L_TRU') ? ['ON', K.dc] : ['', K.txt], () => truFail() ? 'FAIL' : '');

    // ---------------------------------------------------------------- bus tap targets
    this.tap('HOT1', 10, yH - 24, 112, 34); this.tap('HOT2', 622, yH - 24, 112, 34);
    this.tap('MAIN1', 10, yM - 28, 320, 40); this.tap('MAIN2', 414, yM - 28, 320, 40);
    this.tap('NE1', 10, yL - 14, 112, 74); this.tap('DC1', 142, yL - 14, 120, 74); this.tap('ESS', 282, yL - 14, 180, 74);
    this.tap('DC2', 482, yL - 14, 120, 74); this.tap('NE2', 622, yL - 14, 112, 74);
    this.tap('AC1', 10, yAB - 14, 290, 60); this.tap('AC2', 444, yAB - 14, 290, 60);

    // ---------------------------------------------------------------- flows
    const V = (x: number, a: number, b: number): Pt[] => [[x, a], [x, b]];
    this.flow('b1dn', [...V(cB1, yS + 72, yH - 6)]); this.flow('b1dn2', V(cB1, yH + 6, 160)); this.flow('b1dn3', V(cB1, 180, yM - 6));
    this.flow('b1up', V(cB1, yM - 6, 180)); this.flow('b1up2', V(cB1, 160, yH + 6)); this.flow('b1up3', V(cB1, yH - 6, yS + 72));
    this.flow('b2dn', V(cB2, yS + 72, yH - 6)); this.flow('b2dn2', V(cB2, yH + 6, 160)); this.flow('b2dn3', V(cB2, 180, yM - 6));
    this.flow('b2up', V(cB2, yM - 6, 180)); this.flow('b2up2', V(cB2, 160, yH + 6)); this.flow('b2up3', V(cB2, yH - 6, yS + 72));
    for (const [id, x] of [['gl', cGL], ['ex', cEX], ['ap', cAP], ['gr', cGR]] as [string, number][]) {
      this.flow(id, V(x, yS + 72, 160)); this.flow(id + '2', V(x, 180, yM - 6));
    }
    // bus bars: from each possible feed point to both ends
    const barFlows = (id: string, x0: number, x1: number, y: number, pts: number[]): void => {
      for (const p of pts) { this.flow(`${id}@${p}L`, [[p - 8, y], [x0 + 4, y]], true); this.flow(`${id}@${p}R`, [[p + 8, y], [x1 - 4, y]], true); }
    };
    barFlows('m1', 10, 330, yM, [cB1, cGL, cEX, 330]); barFlows('m2', 414, 734, yM, [414, cAP, cGR, cB2]);
    barFlows('ac1', 10, 300, yAB, [cB1, cGL, 300]); barFlows('ac2', 444, 734, yAB, [444, cB2]);
    this.flow('tieR', [[334, yM], [358, yM]]); this.flow('tieR2', [[386, yM], [410, yM]]);
    this.flow('tieL', [[410, yM], [386, yM]]); this.flow('tieL2', [[358, yM], [334, yM]]);
    this.flow('actR', [[304, yAB], [358, yAB]]); this.flow('actR2', [[386, yAB], [440, yAB]]);
    this.flow('actL', [[440, yAB], [386, yAB]]); this.flow('actL2', [[358, yAB], [304, yAB]]);
    for (const x of [cB1, 202, 300, 444, 542, cB2]) { this.flow('d' + x, V(x, yM + 6, yL - 62)); this.flow('d' + x + 'b', V(x, yL - 42, yL - 6)); }
    this.flow('tru', V(452, 408, 362)); this.flow('tru2', V(452, 344, yL + 6));
    this.flow('ts1', [[262, yAB - 6], [262, 504], [432, 504], [432, 480]]); this.flow('ts2', [[602, yAB - 6], [602, 504], [472, 504], [472, 480]]);
    for (const [id, x] of [['al', cB1], ['xa', cGL], ['ar', cB2]] as [string, number][]) { this.flow(id, V(x, yA + 72, yAB - 30)); this.flow(id + '2', V(x, yAB - 10, yAB - 6)); }
    this.flow('i1', [[132, yI], [176, yI]]); this.flow('i2', [[506, yI], [550, yI]]);
    this.ups.push(() => this.updFlows(cB1, cGL, cEX, cAP, cGR, cB2));
  }

  private updFlows(cB1: number, cGL: number, cEX: number, cAP: number, cGR: number, cB2: number): void {
    const S = this.st; const g = (k: string): number => S[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const sh = (id: string, v: boolean): void => this.show(id, v);
    // batteries: + load = discharging (down into the bus), - = charging (up into the battery)
    for (const [n, rl, ld] of [['b1', 'L_BATRLY_1', 'BLOAD1'], ['b2', 'L_BATRLY_2', 'BLOAD2']]) {
      const a = on(rl) ? g(ld) : 0;
      for (const s of ['', '2', '3']) { sh(n + 'dn' + s, a > 0.5); sh(n + 'up' + s, a < -0.5); }
    }
    for (const [id, l] of [['gl', 'L_GLR_L'], ['ex', 'L_EPR'], ['ap', 'L_GLR_APU'], ['gr', 'L_GLR_R']]) { sh(id, on(l)); sh(id + '2', on(l)); }
    // dominant feed point on each bar -> chevrons to both ends
    const own1: [number, number][] = [[cGL, on('L_GLR_L') ? g('AGL') + 1 : 0], [cEX, on('L_EPR') ? 999 : 0], [cB1, on('L_BATRLY_1') && g('BLOAD1') > 0.5 ? g('BLOAD1') : 0]];
    const own2: [number, number][] = [[cGR, on('L_GLR_R') ? g('AGR') + 1 : 0], [cAP, on('L_GLR_APU') ? g('AGA') + 1 : 0], [cB2, on('L_BATRLY_2') && g('BLOAD2') > 0.5 ? g('BLOAD2') : 0]];
    const has1 = own1.some(o => o[1] > 0), has2 = own2.some(o => o[1] > 0), tie = on('L_BTR');
    const pick = (own: [number, number][], tiePt: number, tieFeeds: boolean): number => {
      let best = -1, x = -1; for (const [p, a] of own) { if (a > best && a > 0) { best = a; x = p; } } return x >= 0 ? x : (tieFeeds ? tiePt : -1);
    };
    const f1 = g('MAIN_BUS_1') > 5 ? pick(own1, 330, tie && has2) : -1, f2 = g('MAIN_BUS_2') > 5 ? pick(own2, 414, tie && has1) : -1;
    for (const p of [cB1, cGL, cEX, 330]) { sh(`m1@${p}L`, f1 === p && p !== cB1); sh(`m1@${p}R`, f1 === p); }
    for (const p of [414, cAP, cGR, cB2]) { sh(`m2@${p}L`, f2 === p); sh(`m2@${p}R`, f2 === p && p !== cB2); }
    const tR = tie && has1 && !has2, tL = tie && has2 && !has1;
    sh('tieR', tR); sh('tieR2', tR); sh('tieL', tL); sh('tieL2', tL);
    // drops
    sh('d' + cB1, on('L_NEBR_1') && g('NON_ESS_1') > 5); sh('d' + cB1 + 'b', on('L_NEBR_1') && g('NON_ESS_1') > 5);
    sh('d202', g('DC_BUS_1') > 5); sh('d202b', g('DC_BUS_1') > 5);
    sh('d300', on('L_CHOR_A') && g('ESS_BUS') > 5); sh('d300b', on('L_CHOR_A') && g('ESS_BUS') > 5);
    sh('d444', on('L_CHOR_B') && g('ESS_BUS') > 5); sh('d444b', on('L_CHOR_B') && g('ESS_BUS') > 5);
    sh('d542', g('DC_BUS_2') > 5); sh('d542b', g('DC_BUS_2') > 5);
    sh('d' + cB2, on('L_NEBR_2') && g('NON_ESS_2') > 5); sh('d' + cB2 + 'b', on('L_NEBR_2') && g('NON_ESS_2') > 5);
    sh('tru', on('L_TRU')); sh('tru2', on('L_TRU')); sh('ts1', on('L_TRU_SEL_1') && g('AC_BUS_1') > 20); sh('ts2', on('L_TRU_SEL_2') && g('AC_BUS_2') > 20);
    // AC
    const aL = on('L_ALR_L'), aX = on('L_EXT_AC'), aR = on('L_ALR_R'), at = on('L_AC_TIE');
    sh('al', aL); sh('al2', aL); sh('xa', aX); sh('xa2', aX); sh('ar', aR); sh('ar2', aR);
    const h1 = aL || aX, h2 = aR;
    const p1 = g('AC_BUS_1') > 20 ? (aX ? cGL : (aL ? cB1 : (at && h2 ? 300 : -1))) : -1;
    const p2 = g('AC_BUS_2') > 20 ? (aR ? cB2 : (at && h1 ? 444 : -1)) : -1;
    for (const p of [cB1, cGL, 300]) { sh(`ac1@${p}L`, p1 === p && p !== cB1); sh(`ac1@${p}R`, p1 === p); }
    for (const p of [444, cB2]) { sh(`ac2@${p}L`, p2 === p); sh(`ac2@${p}R`, p2 === p && p !== cB2); }
    const acR = at && h1 && !h2, acL = at && h2 && !h1;
    sh('actR', acR); sh('actR2', acR); sh('actL', acL); sh('actL2', acL);
    sh('i1', on('L_INV_1') && g('AC115_BUS_1') > 98); sh('i2', on('L_INV_2') && g('AC115_BUS_2') > 98);
  }

  // ======================================================================== update (5 Hz from the EFB)
  private update(): void {
    const S = this.st, n = this.num;
    for (const b of Object.keys(BUS) as BusKey[]) { S[b] = this.v(b); }
    for (const l of Object.keys(LINE) as LineKey[]) { S[l] = this.ln(l) ? 1 : 0; }
    S.AGL = n(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_L}`, 'amperes'); S.AGR = n(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_R}`, 'amperes');
    S.AGA = n(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_APU}`, 'amperes');
    S.AAL = n(`ELECTRICAL GENERATOR AMPS:${GEN.ALT_L}`, 'amperes'); S.AAR = n(`ELECTRICAL GENERATOR AMPS:${GEN.ALT_R}`, 'amperes');
    S.BLOAD1 = n(`ELECTRICAL BATTERY LOAD:${BATT.BATT_1}`, 'amperes'); S.BLOAD2 = n(`ELECTRICAL BATTERY LOAD:${BATT.BATT_2}`, 'amperes');
    S.XDC = extDcAvail() ? 1 : 0; S.TRU_SW = n(OH.TRU); S.FTRU = n(FAIL.TRU); S.APUA = n(APU.AVAIL);   // v1.99G2: XDC + our GPU
    for (const u of this.ups) { u(); }
    if (this.sel) { this.updCard(); }
    if (this.cbSheet) { for (const u of this.cbUpd) { u(); } }
  }

  // ======================================================================== info card (below the drawing)
  private buildCard(): void {
    this.cardT = el('div', 'esc-ct', this.cardEl, 'Tap any part of the schematic');
    this.cardS = el('div', 'esc-cs', this.cardEl, '');
    this.cardL = el('div', 'esc-cl', this.cardEl, 'Buses, sources and ties show what they do, where their power comes from and what happens when they fail.');
    this.cardB = el('div', 'esc-cb', this.cardEl, 'Breakers ›'); this.cardB.style.display = 'none';
    onTap(this.cardB, () => { const sec = CARD[this.sel] && CARD[this.sel].cb; if (sec) { this.openCb(sec, CARD[this.sel].t); } });
  }
  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', x - 6); this.selBox.set('y', y - 6); this.selBox.set('width', w + 12); this.selBox.set('height', h + 12); this.selBox.set('visibility', 'visible');
    const c = CARD[id]; if (!c) { return; }
    this.cardT.textContent = c.t; this.cardL.textContent = c.l;
    this.cardB.style.display = c.cb ? 'block' : 'none';
    if (c.cb) { this.cardB.textContent = `${CBS.filter(b => b.sect === c.cb).length} breakers ›`; }
    this.updCard();
  }
  private updCard(): void {
    const S = this.st; const g = (k: string): number => S[k] || 0;
    const busS = (b: BusKey, ac = false): string => { const v = g(b); return v < 5 ? 'Not powered' : (ac ? Math.round(v) + ' V' : v.toFixed(1) + ' V'); };
    const lineS = (l: string, a?: string): string => g(l) > 0.5 ? 'On line' + (a ? ' · ' + Math.round(g(a)) + ' A' : '') : 'Off line';
    const m: Record<string, () => string> = {
      BATT1: () => busS('HOT_BUS_1') + (g('L_BATRLY_1') > 0.5 ? ' · relay closed' : ' · relay open'),
      BATT2: () => busS('HOT_BUS_2') + (g('L_BATRLY_2') > 0.5 ? ' · relay closed' : ' · relay open'),
      GENL: () => lineS('L_GLR_L', 'AGL'), GENR: () => lineS('L_GLR_R', 'AGR'), APU: () => lineS('L_GLR_APU', 'AGA') + (g('APUA') > 0.5 ? ' · APU ready' : ''),
      EXTDC: () => g('L_EPR') > 0.5 ? 'ON' : (g('XDC') > 0.5 ? 'Available' : 'Not connected'),
      HOT1: () => busS('HOT_BUS_1'), HOT2: () => busS('HOT_BUS_2'), MAIN1: () => busS('MAIN_BUS_1'), MAIN2: () => busS('MAIN_BUS_2'),
      TIE: () => g('L_BTR') > 0.5 ? 'Closed' : 'Open', NE1: () => g('L_NEBR_1') > 0.5 ? busS('NON_ESS_1') : 'Shed / off',
      NE2: () => g('L_NEBR_2') > 0.5 ? busS('NON_ESS_2') : 'Shed / off', DC1: () => busS('DC_BUS_1'), DC2: () => busS('DC_BUS_2'),
      ESS: () => g('ESS_BUS') < 5 ? 'Not powered' : busS('ESS_BUS') + ' \u00b7 from ' + (g('L_TRU') > 0.5 ? 'the TRU' : (g('L_CHOR_A') > 0.5 ? 'MAIN BUS 1' : (g('L_CHOR_B') > 0.5 ? 'MAIN BUS 2' : 'the batteries'))),
      ALTL: () => lineS('L_ALR_L', 'AAL'), ALTR: () => lineS('L_ALR_R', 'AAR'), EXTAC: () => g('L_EXT_AC') > 0.5 ? 'ON' : 'Off',
      AC1: () => busS('AC_BUS_1', true), AC2: () => busS('AC_BUS_2', true), ACTIE: () => g('L_AC_TIE') > 0.5 ? 'Closed' : 'Open',
      TRU: () => g('L_TRU') > 0.5 ? 'Feeding the ESSENTIAL BUS' : (g('TRU_SW') > 0.5 ? 'Selected, not feeding' : 'Switch OFF (normal)'),
      INV1: () => g('L_INV_1') > 0.5 ? '115 V bus ' + busS('AC115_BUS_1', true) : 'Off', INV2: () => g('L_INV_2') > 0.5 ? '115 V bus ' + busS('AC115_BUS_2', true) : 'Off',
    };
    const f = m[this.sel]; const s = f ? f() : '';
    if (this.cardS.textContent !== s) { this.cardS.textContent = s; }
  }

  // ======================================================================== breaker sheet (tap a bus -> its overhead breakers)
  private openCb(sect: string, title: string): void {
    this.closeCb();
    const root = this.cardEl.parentElement as HTMLElement;
    const sh = el('div', 'esc-cbs', root); this.cbSheet = sh; this.cbUpd = [];
    const head = el('div', 'esc-cbh', sh);
    const ht = el('div', 'esc-cbht', head); el('div', 'esc-cbt', ht, title);
    const cbs = CBS.filter(b => b.sect === sect);
    el('div', 'esc-cbst', ht, `${cbs.length} overhead breakers · tap one to pull / push it (same as the overhead)`);
    const x = el('div', 'esc-cbx', head, '✕'); onTapStop(x, () => this.closeCb());
    for (const r of ['A', 'B', 'C', 'D', 'E']) {
      const row = cbs.filter(b => b.id[0] === r).sort((a, b) => parseInt(a.id.slice(1), 10) - parseInt(b.id.slice(1), 10));
      if (!row.length) { continue; }
      el('div', 'esc-cbr', sh, 'ROW ' + r);
      const grid = el('div', 'esc-cbg', sh);
      for (const b of row) {
        const tile = el('div', 'esc-cbtile', grid);
        el('div', 'esc-cbl', tile, b.label.replace(/\(.*?\)/g, '').trim());
        const ft = el('div', 'esc-cbf', tile); el('span', 'esc-cba', ft, b.amps.replace('7.5', '7½') + ' A'); const st = el('span', 'esc-cbd', ft, '');
        onTapStop(tile, () => this.setL(b.lvar, this.num(b.lvar) > 0.5 ? 0 : 1));
        this.cbUpd.push(() => { const out = this.num(b.lvar) > 0.5; const c = 'esc-cbtile' + (out ? ' out' : ''); if (tile.className !== c) { tile.className = c; st.textContent = out ? 'OUT' : ''; st.className = 'esc-cbd' + (out ? ' out' : ''); } });
      }
    }
    const foot = el('div', 'esc-cbft', sh); const ps = el('div', 'esc-cbp', foot, ''); const all = el('div', 'esc-cball', foot, 'PUSH ALL IN');
    onTapStop(all, () => { for (const b of cbs) { this.setL(b.lvar, 0); } });
    this.cbUpd.push(() => { const p = cbs.filter(b => this.num(b.lvar) > 0.5); const s = p.length ? `${p.length} pulled: ` + p.map(b => b.label.replace(/\(.*?\)/g, '').trim() + ' (' + b.id + ')').join(', ') : 'All breakers in';
      if (ps.textContent !== s) { ps.textContent = s; ps.className = 'esc-cbp' + (p.length ? ' a' : ''); } });
    for (const u of this.cbUpd) { u(); }
  }
  private closeCb(): void { if (this.cbSheet) { this.cbSheet.remove(); this.cbSheet = null; this.cbUpd = []; } }
}

/** info cards: what it is, where its power comes from, what happens when it fails (our words; TMJ ATA 24 / our ElecLogic) */
const CARD: Record<string, { t: string; l: string; cb?: string }> = {
  BATT1: { t: 'BATTERY 1', l: '24 V NiCd, 40 Ah. Always feeds HOT BUS 1; with the BATT pb in, its relay joins it to MAIN BUS 1, where it charges. Amber amps = discharging.' },
  BATT2: { t: 'BATTERY 2', l: '24 V NiCd, 40 Ah. Always feeds HOT BUS 2; with the BATT pb in, its relay joins it to MAIN BUS 2, where it charges. Amber amps = discharging.' },
  GENL: { t: 'GEN LH', l: 'Left engine starter-generator, 28 V DC / 400 A. Comes on line above about 56 % N2 with the GEN pb in and feeds MAIN BUS 1. FAIL = not on line with the engine running.' },
  GENR: { t: 'GEN RH', l: 'Right engine starter-generator, 28 V DC / 400 A. Comes on line above about 56 % N2 with the GEN pb in and feeds MAIN BUS 2. FAIL = not on line with the engine running.' },
  APU: { t: 'APU GENERATOR', l: 'APU starter-generator, 28 V DC / 400 A. On line once the APU is ready and GEN APU is pushed; feeds MAIN BUS 2.' },
  EXTDC: { t: 'EXTERNAL DC', l: '28 V ground power at the nose plug. When ON, the batteries and generators drop off line and the BUS TIE closes, so it powers both sides.' },
  HOT1: { t: 'HOT BUS 1', l: 'Wired straight to BATT 1 - live whenever the battery has charge, even with everything switched off.' },
  HOT2: { t: 'HOT BUS 2', l: 'Wired straight to BATT 2 - live whenever the battery has charge, even with everything switched off.' },
  MAIN1: { t: 'MAIN BUS 1', l: 'Collects GEN LH, BATT 1 and EXT DC. Feeds NON ESS 1, DC BUS 1 and (through the change-over) the ESSENTIAL BUS.' },
  MAIN2: { t: 'MAIN BUS 2', l: 'Collects GEN RH, the APU generator and BATT 2. Feeds NON ESS 2, DC BUS 2 and (through the change-over) the ESSENTIAL BUS.' },
  TIE: { t: 'BUS TIE', l: 'Joins MAIN BUS 1 and 2. Closed with the DC TIE pb, or automatically with EXT DC on or both engine generators off line.' },
  NE1: { t: 'NON ESS BUS 1', l: 'Non-essential loads. Shed automatically when GEN LH is off line; back once the BUS TIE is closed. Its breakers are on the side console (not modelled).' },
  NE2: { t: 'NON ESS BUS 2', l: 'Non-essential loads and INV 2. Shed automatically when GEN RH is off line; back once the BUS TIE is closed. Its breakers are on the side console (not modelled).' },
  DC1: { t: 'DC BUS 1', l: 'Fed from MAIN BUS 1 through a fuse. COM 2, FMS, AP / YD servos, NWS, standby instruments, left-side lights and air.', cb: 'BUS 1' },
  DC2: { t: 'DC BUS 2', l: 'Fed from MAIN BUS 2 through a fuse. PFD 2, MFD 2, ADC 2, AHRS 2 and right-side items.', cb: 'BUS 2' },
  ESS: { t: 'ESSENTIAL BUS', l: 'Feeds PFD 1, MFD 1, EICAS, COM 1 / NAV 1, INV 1, gear, fuel and fire protection. Takes the higher of MAIN BUS 1 / 2; if both are lost, the TRU feeds it from AC (ESSENTIAL lights amber).', cb: 'ESSENTIAL' },
  ALTL: { t: 'ALT LH', l: 'Left engine alternator, 115 / 200 V AC wild frequency, 30 kVA. Feeds AC BUS 1 (hydraulic pump A, windshield heat).' },
  ALTR: { t: 'ALT RH', l: 'Right engine alternator, 115 / 200 V AC wild frequency, 30 kVA. Feeds AC BUS 2 (hydraulic pump B, windshield heat).' },
  EXTAC: { t: 'EXTERNAL AC', l: 'AC ground power - only with the DC ground power on. Feeds AC BUS 1; the AC TIE takes it to AC BUS 2.' },
  AC1: { t: 'AC BUS 1', l: '115 / 200 V AC from ALT LH (or EXT AC). Feeds hydraulic pump A, windshield heat and the TRU (switch position 1).' },
  AC2: { t: 'AC BUS 2', l: '115 / 200 V AC from ALT RH. Feeds hydraulic pump B, windshield heat and the TRU (switch position 2).' },
  ACTIE: { t: 'AC TIE', l: 'If one alternator is lost, joins its dead AC bus to the other alternator.' },
  TRU: { t: 'TRU', l: 'Transformer-rectifier: AC to 28 V DC. The back-up for the ESSENTIAL BUS, fed from AC BUS 1 or 2 by the guarded TRU switch.' },
  INV1: { t: 'INVERTER 1', l: 'Makes 115 V and 26 V AC at 400 Hz from the ESSENTIAL BUS for instruments and avionics. If it fails, INV 2 takes over its buses.' },
  INV2: { t: 'INVERTER 2', l: 'Makes 115 V and 26 V AC at 400 Hz from NON ESS BUS 2 for instruments and avionics. If it fails, INV 1 takes over its buses.' },
};
