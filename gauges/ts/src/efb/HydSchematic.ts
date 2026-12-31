// DO328JET EFB - 328 Systems > HYD: live hydraulics schematic with brakes and gear (v1.93h, 2026-11-18).
// Design r2 approved (the author: "Looks great. Deploy"): block diagram - system A down the left, B down the right (separate systems, no
// PTU), brakes in the middle where the COV picks B (normal) or A (alternate); brake temperatures bottom-left (BTMS, as the MFD HYDR page).
// Sources: gauges/hyd_model.py, gauges/ref/hyd_spec.md; live keys HYD / BRK / NWS / GEARX (LVars.ts), L:DO328_GSP_STATE.
// Same conventions as ElecSchematic / FuelSchematic: SVG presentation attributes only, HTML chevrons / tap targets / card / breakers.
import { BRK, ELEC, GEARX, HYD, NWS } from '../shared/LVars';
import { CBS } from '../shared/OhGen';
import { el, onTap, onTapStop } from './ui';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
type Pt = [number, number];
const NS = 'http://www.w3.org/2000/svg';
const K = {
  on: '#34C759', dead: '#454B54', amber: '#FFB000', red: '#FF453A', txt: '#E8EAED', dim: '#9AA0A6', faint: '#5F6670', bg: '#14161A',
  box: '#1E2228', boxE: '#3A404A', fluid: '#7A5BC9', name: '#8FA3B3', pale: '#C9CDD2',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';
export const HSC_H = 748;
const P_LO = 1813, P_HI = 3189;                                   // psi: white band on the MFD (F-HYD p7)
const BT_AMB = 226, BT_MAINT = 415;                               // brake temperature, deg C (HydPage.ts)
const RES_CAP = 6.8;                                              // l
const GSP_STATE = 'L:DO328_GSP_STATE';                            // 0 off, 1 armed, 2 inboard out, 3 both out (GndSpoilerLogic)
const BRK_T = ['L:DO328_BRK_T_LOB', 'L:DO328_BRK_T_LIB', 'L:DO328_BRK_T_RIB', 'L:DO328_BRK_T_ROB'];
const HYD_CBS = ['D9', 'D10', 'D11', 'D13', 'D12', 'C3', 'C9', 'C10', 'C11', 'C12', 'B12', 'B13', 'B14', 'C4'];

class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}

export class HydSchematic {
  private svg: SVGSVGElement; private flowL: HTMLElement; private wrap: HTMLElement; private cardEl: HTMLElement;
  private ups: (() => void)[] = []; private flows: Record<string, HTMLElement> = {};
  private st: Record<string, number> = {}; private flapPrev = NaN; private gsPrev = NaN;
  private sel = ''; private selBox!: Node;
  private cardT!: HTMLElement; private cardS!: HTMLElement; private cardL!: HTMLElement; private cardB!: HTMLElement;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];

  constructor(page: HTMLElement, upd: (() => void)[], private num: Num, private setL: SetL) {
    const root = el('div', 'esc', page);
    this.wrap = el('div', 'esc-wrap', root); this.wrap.style.height = HSC_H + 'px';
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(HSC_H)); this.svg.setAttribute('viewBox', `0 0 744 ${HSC_H}`);
    this.wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', this.wrap); this.flowL.style.height = HSC_H + 'px';
    this.draw();
    this.cardEl = el('div', 'esc-card', root);
    this.cardT = el('div', 'esc-ct', this.cardEl, 'Tap any part of the hydraulics');
    this.cardS = el('div', 'esc-cs', this.cardEl, '');
    this.cardL = el('div', 'esc-cl', this.cardEl, 'Pumps, reservoirs, users, brakes and the change-over valve show what they do and their live state.');
    this.cardB = el('div', 'esc-cb', this.cardEl, 'Hydraulic breakers ›'); this.cardB.style.display = 'none';
    onTap(this.cardB, () => this.openCb());
    upd.push(() => this.update());
  }

  // ======================================================================== helpers (as FuelSchematic)
  private s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  private t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true): Node {
    const n = this.s('text', { x, y, 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR });
    n.e.textContent = s; return n;
  }
  private pl(pts: Pt[], col: () => string, w = 5): void {
    const n = this.s('polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: K.dead, 'stroke-width': w,
      'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    this.ups.push(() => n.set('stroke', col()));
  }
  private flow(id: string, ...paths: Pt[][]): void {
    const g = el('div', 'esc-fg', this.flowL); g.style.display = 'none';
    const step = 14, speed = 70, period = 1.2; let dist = 0;
    for (const pts of paths) for (let i = 0; i + 1 < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; const L = Math.hypot(x1 - x0, y1 - y0); if (L < 1) { continue; }
      const ux = (x1 - x0) / L, uy = (y1 - y0) / L; const ang = Math.atan2(uy, ux) * 180 / Math.PI;
      for (let d = 6; d < L - 2; d += step) {
        const c = el('div', 'esc-fw', g);
        c.style.left = (x0 + ux * d - 3.5) + 'px'; c.style.top = (y0 + uy * d - 3.5) + 'px';
        c.style.transform = `rotate(${(ang + 45).toFixed(0)}deg)`;
        c.style.animationDelay = (-(period - ((dist + d) / speed) % period)).toFixed(2) + 's';
      }
      dist += L;
    }
    this.flows[id] = g;
  }
  private show(id: string, on: boolean): void { const g = this.flows[id]; if (g) { const v = on ? 'block' : 'none'; if (g.style.display !== v) { g.style.display = v; } } }
  private tap(id: string, x: number, y: number, w: number, h: number): void {
    const d = el('div', 'esc-hit', this.wrap);
    d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px';
    onTap(d, () => this.select(id, x, y, w, h));
  }
  private lampTest(): boolean { return this.num(ELEC.LAMP_TEST) > 0.5; }
  private pc(p: number): string { return p >= P_LO && p <= P_HI ? K.on : (p > 200 ? K.amber : K.dead); }

  // ======================================================================== drawing (portrait 744)
  private draw(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const cA = (): string => g('INOP_A') > 0.5 ? K.amber : this.pc(g('PA')), cB = (): string => g('INOP_B') > 0.5 ? K.amber : this.pc(g('PB'));
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 10, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });
    this.t(24, 30, 'SYSTEM A', 16, K.txt, 'start'); this.t(720, 30, 'SYSTEM B', 16, K.txt, 'end');
    this.t(24, 52, 'gear · outbd ground spoilers · alt brakes', 11, K.faint, 'start', false);
    this.t(720, 52, 'flaps · spoilers · NWS · brakes', 11, K.faint, 'end', false);
    // ---- reservoirs (sight glass: FULL / ADD marks), fluid temperature
    const res = (s: 'A' | 'B', x: number): void => {
      const w = 74, h = 84, y = 92;
      const r = this.s('rect', { x, y, width: w, height: h, rx: 10, fill: '#0E1116', stroke: K.dead, 'stroke-width': 2.2 });
      const f = this.s('rect', { x: x + 4, y: y + h - 4, width: w - 8, height: 0, rx: 6, fill: K.fluid });
      for (const [m, tt] of [[5.6 / RES_CAP, 'FULL'], [2.4 / RES_CAP, 'ADD']] as [number, string][]) {
        const yy = y + h - 4 - (h - 8) * m;
        const xo = s === 'A' ? x : x + w;                          // marks on the outer side, away from the pumps
        this.s('line', { x1: s === 'A' ? xo : xo - 14, y1: yy, x2: s === 'A' ? xo + 14 : xo, y2: yy, stroke: K.pale, 'stroke-width': 1.4 });
        this.t(s === 'A' ? xo - 4 : xo + 4, yy + 4, tt, 9, K.faint, s === 'A' ? 'end' : 'start');
      }
      this.t(x + w / 2, y - 10, 'RESERVOIR ' + s, 12, K.name);
      const q = this.t(x + w / 2, y + h + 18, '', 14, K.txt); const tp = this.t(x + w / 2, y + h + 34, '', 11, K.dim, 'middle', false);
      this.ups.push(() => {
        const ql = g('Q' + s), low = g('RES' + s) >= 1; const fh = (h - 8) * Math.max(0, Math.min(1, ql / RES_CAP));
        f.set('y', (y + h - 4 - fh).toFixed(1)); f.set('height', fh.toFixed(1)); f.set('fill', low ? K.amber : K.fluid);
        r.set('stroke', low ? K.amber : (on('PMP' + s) || (s === 'B' && on('STBY')) ? K.on : K.dead));
        q.text(g('RES' + s) >= 2 ? 'QTY FAIL' : ql.toFixed(1) + ' l' + (low ? ' LOW' : '')); q.set('fill', low ? K.amber : K.txt);
        const tc = g('T' + s); tp.text(Math.round(tc) + ' °C'); tp.set('fill', tc > 102 ? K.amber : K.dim);
      });
      this.tap('RES' + s, x - 4, y - 24, w + 8, h + 64);
    };
    res('A', 30); res('B', 640);
    // ---- pumps
    const mp = (id: string, x: number, y: number, kind: 'ac' | 'dc', label: string, col: () => string, sub: () => string): void => {
      const c = this.s('circle', { cx: x, cy: y, r: 19, fill: K.bg, stroke: K.dead, 'stroke-width': 2.4 });
      const m = this.t(x, y + 2, 'M', 13, K.dead);
      const d = this.s('path', { d: kind === 'ac' ? `M${x - 6},${y + 9} q3,-3.5 6,0 t6,0` : `M${x - 6},${y + 8} h12 M${x - 6},${y + 11} h12`, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 });
      this.t(x, y - 26, label, 12, K.txt); const st = this.t(x, y + 36, '', 11, K.dim, 'middle', false);
      this.ups.push(() => { const cc = col(); c.set('stroke', cc); m.set('fill', cc); d.set('stroke', cc); st.text(sub()); });
      this.tap(id, x - 34, y - 34, 68, 78);
    };
    const src = (k: string): string => ['AC power off', 'AC BUS 1', 'AC BUS 2'][Math.round(g(k))] || '-';
    this.pl([[104, 160], [150, 160]], () => g('QA') > 0.5 ? K.fluid : K.dead, 4);
    mp('PMPA', 170, 160, 'ac', 'PUMP A', () => g('FAIL_A') > 0.5 ? K.amber : (on('PMPA') ? K.on : K.dead), () => g('FAIL_A') > 0.5 ? 'FAIL' : (on('PMPA') ? src('SRC_A') : 'OFF'));
    this.pl([[189, 160], [250, 160], [250, 214]], cA);
    this.pl([[640, 160], [594, 160]], () => g('QB') > 0.5 ? K.fluid : K.dead, 4); this.pl([[615, 160], [615, 242], [594, 242]], () => g('QB') > 0.5 ? K.fluid : K.dead, 3);
    mp('PMPB', 574, 160, 'ac', 'PUMP B', () => g('FAIL_B') > 0.5 ? K.amber : (on('PMPB') ? K.on : K.dead), () => g('FAIL_B') > 0.5 ? 'FAIL' : (on('PMPB') ? src('SRC_B') : 'OFF'));
    mp('STBY', 574, 242, 'dc', 'STBY', () => g('STBY_ST') === 4 ? K.amber : (on('STBY') ? K.on : K.dead),
      () => ['OFF', 'AUTO · standby', 'AUTO · running', 'CONT · running', 'FAIL'][Math.round(g('STBY_ST'))] || '-');
    this.pl([[555, 160], [494, 160], [494, 214]], cB); this.pl([[555, 242], [520, 242], [520, 190], [494, 190]], () => on('STBY') ? K.on : K.dead, 3);
    // ---- accumulators + system pressures
    const accu = (x: number, y: number, col: () => string, label: string): void => {
      const r = this.s('rect', { x: x - 11, y: y - 20, width: 22, height: 40, rx: 11, fill: K.bg, stroke: K.dead, 'stroke-width': 2.2 });
      const l = this.s('line', { x1: x - 11, y1: y, x2: x + 11, y2: y, stroke: K.dead, 'stroke-width': 1.6 });
      if (label) { this.t(x, y + 34, label, 10, K.dim); }
      this.ups.push(() => { const c = col(); r.set('stroke', c); l.set('stroke', c); });
    };
    accu(250, 236, cA, 'ACCU'); accu(494, 236, cB, 'ACCU');
    const pa = this.t(264, 246, '', 26, K.on, 'start'), pb = this.t(480, 246, '', 26, K.on, 'end');
    this.t(264, 262, 'psi', 11, K.dim, 'start'); this.t(480, 262, 'psi', 11, K.dim, 'end');
    this.ups.push(() => {
      for (const [n, s] of [[pa, 'A'], [pb, 'B']] as [Node, string][]) {
        const p = g('P' + s); n.text(g('INOP_' + s) > 0.5 ? 'INOP' : (Math.round(p / 10) * 10).toLocaleString('en-US')); n.set('fill', g('INOP_' + s) > 0.5 ? K.amber : (p > 200 ? this.pc(p) : K.faint));
      }
    });
    this.tap('SYSA', 236, 206, 120, 62); this.tap('SYSB', 388, 206, 120, 62);
    // ---- rails + users
    this.pl([[250, 256], [250, 520]], cA); this.pl([[494, 256], [494, 660]], cB);
    const user = (id: string, x: number, y: number, kind: string, name: string, rail: () => string, status: () => [string, string], railX: number): void => {
      this.pl([[railX, y + 28], [railX < x ? x : x + 210, y + 28]], rail);
      const r = this.s('rect', { x, y, width: 210, height: 56, rx: 9, fill: K.box, stroke: K.dead, 'stroke-width': 2.2 });
      const ic = this.icon(kind, x + 26, y + 26);
      this.t(x + 50, y + 24, name, 14, K.txt, 'start'); const st = this.t(x + 50, y + 43, '', 12.5, K.dim, 'start');
      this.ups.push(() => { const c = rail(); r.set('stroke', c); for (const n of ic) { n.set(n.e.getAttribute('data-fill') ? 'fill' : 'stroke', c === K.dead ? K.faint : c); }
        const [s, sc] = status(); st.text(s); st.set('fill', sc); });
      this.tap(id, x, y, 210, 56);
    };
    const gearS = (): [string, string] => {
      const gp = Math.min(g('GC'), g('GL'), g('GR')), gx = Math.max(g('GC'), g('GL'), g('GR'));
      return gp > 0.99 ? ['DOWN and locked', K.on] : (gx < 0.01 ? ['UP and locked', K.dim] : ['in transit', K.amber]);
    };
    user('GEAR', 20, 300, 'gear', 'LANDING GEAR', cA, gearS, 250);
    user('OGS', 20, 372, 'spl', 'OUTBD GND SPOILERS', cA, () => g('GSP') >= 3 ? ['DEPLOYED', K.on] : (g('GSP') >= 1 ? ['armed', K.dim] : ['stowed', K.dim]), 250);
    user('FLAPS', 514, 300, 'flap', 'FLAPS', cB, () => [Math.round(g('FLAP')) + '°' + (on('FLAPMOV') ? ' · moving' : ''), K.dim], 494);
    user('RSPL', 514, 372, 'spl', 'ROLL SPOILERS', cB, () => g('PB') >= P_LO ? ['active (roll)', K.dim] : ['no pressure', K.amber], 494);
    user('IGS', 514, 444, 'spl', 'INBD GND SPOILERS', cB, () => g('GSP') >= 2 ? ['DEPLOYED', K.on] : (g('GSP') >= 1 ? ['armed', K.dim] : ['stowed', K.dim]), 494);
    user('NWS', 514, 516, 'nws', 'NOSE-WHEEL STEERING', cB, () => (Math.round(g('NWS_FAIL')) & 1) ? ['FAIL', K.amber] : (on('NWS_ON') ? [on('NWS_HIGH') ? 'ON (high - tiller)' : 'ON (low)', K.dim] : ['off', K.faint]), 494);
    user('EMG', 514, 588, 'emg', 'EMERG GEAR EXTENSION', cB, () => on('EMG') ? ['handle PULLED', K.amber] : ['handle stowed', K.dim], 494);
    // ---- brakes: A / B supplies -> COV -> BRAKES; E/P accumulator from B through a check valve
    const alt = (): boolean => on('COV');
    this.pl([[250, 470], [338, 470]], () => alt() ? cA() : K.dead); this.pl([[494, 470], [406, 470]], () => !alt() ? cB() : K.dead);
    this.t(294, 462, 'alt', 10, K.faint); this.t(450, 462, 'normal', 10, K.faint);
    const covC = (): string => on('COV_FAIL') ? K.amber : (alt() ? cA() : cB());
    const cv = this.s('rect', { x: 346, y: 448, width: 52, height: 44, rx: 6, fill: K.bg, stroke: K.dead, 'stroke-width': 2.4 });
    this.t(372, 468, 'COV', 11, K.txt);
    const ca = this.s('line', { x1: 360, y1: 482, x2: 372, y2: 482, stroke: K.dead, 'stroke-width': 2.4 });
    const ct = this.t(382, 522, '', 11, K.dim, 'start');
    this.ups.push(() => { const c = covC(); cv.set('stroke', c); ca.set('stroke', c); ca.set('x1', alt() ? 360 : 384);
      ct.text(on('COV_FAIL') ? 'BRK COV FAIL' : (alt() ? 'ALTERNATE (A)' : 'NORMAL (B)')); ct.set('fill', c); });
    this.tap('COV', 330, 440, 84, 72);
    this.pl([[372, 492], [372, 540]], covC);
    const bb = this.s('rect', { x: 272, y: 540, width: 200, height: 74, rx: 9, fill: K.box, stroke: K.dead, 'stroke-width': 2.2 });
    const bi = this.icon('brk', 298, 572);
    this.t(324, 566, 'BRAKES', 15, K.txt, 'start'); const b1 = this.t(324, 584, '', 12, K.dim, 'start'); const b2 = this.t(324, 601, '', 11.5, K.dim, 'start', false);
    this.ups.push(() => {
      const c = covC(); bb.set('stroke', c); for (const n of bi) { n.set('stroke', c === K.dead ? K.faint : c); }
      b1.text((alt() ? 'alternate (A)' : 'normal (B)') + (g('BRKP') > 0.05 ? ' · braking' : ''));
      const ask = Math.round(g(alt() ? 'ASK_ALT' : 'ASK_NORM')); b2.text((alt() ? 'ALT' : 'NORM') + ' anti-skid ' + (['ok', 'DEGR', 'FAIL', 'test'][ask] || '-'));
      b2.set('fill', ask === 1 || ask === 2 ? K.amber : K.dim);
    });
    this.tap('BRK', 272, 540, 200, 74);
    // E/P accumulator, check valve, park brake
    const epC = (): string => g('PBRK') > 1500 ? K.on : (g('PBRK') > 200 ? K.amber : K.dead);
    this.pl([[494, 660], [430, 660]], cB); this.pl([[400, 660], [372, 660]], epC);
    const ck = this.s('circle', { cx: 410, cy: 660, r: 9, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const ckp = this.s('path', { d: 'M405,655 L414,660 L405,665 Z', fill: K.dead });
    this.ups.push(() => { const c = cB(); ck.set('stroke', c); ckp.set('fill', c); });
    accu(372, 664, epC, '');
    this.pl([[372, 644], [372, 614]], () => on('EP_ON') ? K.on : K.dead, 3);
    const ep = this.t(350, 660, '', 15, K.txt, 'end'); this.t(350, 676, 'E/P BRAKE ACCU', 10, K.dim, 'end');
    const pk = this.t(390, 700, '', 12, K.faint, 'start');
    this.ups.push(() => { const p = g('PBRK'); ep.text((Math.round(p / 10) * 10).toLocaleString('en-US') + ' psi'); ep.set('fill', p > 1500 ? K.txt : K.amber);
      pk.text(on('EP_ON') ? 'PARK BRAKE SET' : 'park brake off'); pk.set('fill', on('EP_ON') ? K.on : K.faint); });
    this.tap('EP', 250, 636, 190, 74);
    // ---- brake temperatures (bottom-left)
    this.s('rect', { x: 20, y: 452, width: 210, height: 196, rx: 9, fill: '#191C21', stroke: K.boxE, 'stroke-width': 2.2 });
    this.t(36, 478, 'BRAKE TEMPS', 14, K.txt, 'start'); this.t(214, 478, '°C', 11, K.dim, 'end');
    const yAmb = 583 - 86 * BT_AMB / 450;
    ['LOB', 'LIB', 'RIB', 'ROB'].forEach((nm, i) => {
      const x = 36 + i * 44 + (i >= 2 ? 14 : 0);
      this.s('rect', { x, y: 494, width: 30, height: 92, rx: 8, fill: '#0E1116', stroke: '#4A5260', 'stroke-width': 1.6 });
      const f = this.s('rect', { x: x + 3, y: 583, width: 24, height: 0, rx: 5, fill: K.pale, 'fill-opacity': 0.35 });
      this.s('line', { x1: x - 2, y1: yAmb, x2: x + 32, y2: yAmb, stroke: K.amber, 'stroke-width': 1, 'stroke-dasharray': '3 2' });
      const v = this.t(x + 15, 606, '', 14, K.txt); this.t(x + 15, 622, nm, 9.5, K.faint);
      this.ups.push(() => {
        const inval = (Math.round(g('BT_FAIL')) & (1 << i)) !== 0, t = g('BT' + i), hot = t >= BT_AMB, mt = t > BT_MAINT;
        const c = mt ? K.red : (hot ? K.amber : K.pale); const fh = inval ? 0 : 86 * Math.max(0, Math.min(1, t / 450));
        f.set('y', (583 - fh).toFixed(1)); f.set('height', fh.toFixed(1)); f.set('fill', c); f.set('fill-opacity', hot ? 0.9 : 0.35);
        v.text(inval ? '---' : String(Math.round(t))); v.set('fill', inval ? K.amber : (hot ? c : K.txt));
      });
    });
    this.t(76, 638, 'LH main gear', 9.5, K.faint); this.t(178, 638, 'RH main gear', 9.5, K.faint);
    this.tap('BTMS', 20, 452, 210, 196);
    // ---- flows
    this.flow('pA', [[189, 160], [250, 160], [250, 212]]); this.flow('pB', [[555, 160], [494, 160], [494, 212]]);
    this.flow('stby', [[555, 242], [520, 242], [520, 190], [494, 190], [494, 212]]);
    this.flow('gear', [[250, 328], [232, 328]]); this.flow('ogs', [[250, 400], [232, 400]]);
    this.flow('flaps', [[494, 328], [512, 328]]); this.flow('igs', [[494, 472], [512, 472]]);
    this.flow('brkB', [[494, 470], [400, 470]], [[372, 494], [372, 538]]); this.flow('brkA', [[250, 470], [344, 470]], [[372, 494], [372, 538]]);
    this.flow('ep', [[494, 660], [421, 660]], [[399, 660], [384, 660]]);
    // legend
    let lx = 16; const ly = HSC_H - 14;
    for (const [c, s] of [[K.on, 'pressure (3,000 psi)'], [K.amber, 'low pressure / fault'], [K.dead, 'no pressure'], [K.fluid, 'fluid / supply']] as [string, string][]) {
      this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: c }); this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false);
      lx += 44 + s.length * 6.3 + 14;
    }
  }
  private icon(kind: string, x: number, y: number): Node[] {
    const out: Node[] = []; const sw = { fill: 'none', stroke: K.dead, 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' };
    if (kind === 'gear') { out.push(this.s('circle', { cx: x, cy: y + 4, r: 9, ...sw })); const d = this.s('circle', { cx: x, cy: y + 4, r: 3, fill: K.dead }); d.e.setAttribute('data-fill', '1'); out.push(d); out.push(this.s('path', { d: `M${x},${y - 5} v-9`, ...sw })); }
    else if (kind === 'flap') { out.push(this.s('path', { d: `M${x - 14},${y - 4} h18 l10,4 M${x + 5},${y + 2} l9,9`, ...sw })); }
    else if (kind === 'spl') { out.push(this.s('path', { d: `M${x - 14},${y + 6} h28 M${x - 2},${y + 6} l10,-14`, ...sw })); }
    else if (kind === 'nws') { out.push(this.s('circle', { cx: x, cy: y, r: 10, ...sw })); out.push(this.s('path', { d: `M${x - 10},${y} h20 M${x},${y} v10`, ...sw })); }
    else if (kind === 'emg') { out.push(this.s('path', { d: `M${x - 8},${y - 10} h16 v8 h-5 v12 h-6 v-12 h-5 Z`, ...sw })); }
    else if (kind === 'brk') { out.push(this.s('circle', { cx: x, cy: y, r: 11, ...sw })); out.push(this.s('circle', { cx: x, cy: y, r: 4, ...sw })); out.push(this.s('path', { d: `M${x + 8},${y - 12} q6,12 0,24`, ...sw, 'stroke-width': 3 })); }
    return out;
  }

  // ======================================================================== state + update (5 Hz)
  private update(): void {
    const S = this.st, n = this.num, lt = this.lampTest();
    S.PA = n(HYD.P_A); S.PB = n(HYD.P_B); S.PBRK = n(HYD.P_BRK); S.INOP_A = n(HYD.P_A_INOP); S.INOP_B = n(HYD.P_B_INOP);
    S.PMPA = n(HYD.PMP_A); S.PMPB = n(HYD.PMP_B); S.SRC_A = n(HYD.PMP_A_SRC); S.SRC_B = n(HYD.PMP_B_SRC);
    S.FAIL_A = !lt && n(HYD.PMP_A_FAIL) > 0.5 ? 1 : 0; S.FAIL_B = !lt && n(HYD.PMP_B_FAIL) > 0.5 ? 1 : 0;
    S.STBY = n(HYD.STBY); S.STBY_ST = Math.round(n(HYD.STBY_ST));
    S.QA = n(HYD.QTY_A); S.QB = n(HYD.QTY_B); S.RESA = Math.round(n(HYD.RES_A)); S.RESB = Math.round(n(HYD.RES_B)); S.TA = n(HYD.T_A); S.TB = n(HYD.T_B);
    S.COV = n(HYD.COV); S.COV_FAIL = n(HYD.COV_FAIL); S.EP_ON = n(BRK.EP_ON); S.ASK_NORM = n(BRK.ASKID_NORM); S.ASK_ALT = n(BRK.ASKID_ALT);
    S.BRKP = Math.max(n('BRAKE LEFT POSITION', 'position'), n('BRAKE RIGHT POSITION', 'position'));
    S.BT_FAIL = n(BRK.T_FAIL); BRK_T.forEach((k, i) => { S['BT' + i] = n(k); });
    S.GC = n('GEAR CENTER POSITION', 'percent over 100'); S.GL = n('GEAR LEFT POSITION', 'percent over 100'); S.GR = n('GEAR RIGHT POSITION', 'percent over 100');
    const flap = n('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees'); S.FLAPMOV = isFinite(this.flapPrev) && Math.abs(flap - this.flapPrev) > 0.05 ? 1 : 0; this.flapPrev = flap; S.FLAP = flap;
    const gs = Math.round(n(GSP_STATE)); S.GSMOV = isFinite(this.gsPrev) && gs !== this.gsPrev ? 1 : 0; this.gsPrev = gs; S.GSP = gs;
    S.NWS_ON = n(NWS.ON); S.NWS_HIGH = n(NWS.HIGH); S.NWS_FAIL = n(NWS.FAIL); S.EMG = n(GEARX.EMG);
    for (const u of this.ups) { u(); }
    // flows: pump delivery, users while they move, brake supply while braking, E/P accumulator charging
    const gearMov = Math.min(S.GC, S.GL, S.GR) < 0.99 && Math.max(S.GC, S.GL, S.GR) > 0.01;
    this.show('pA', S.PMPA > 0.5 && S.FAIL_A < 0.5); this.show('pB', S.PMPB > 0.5 && S.FAIL_B < 0.5); this.show('stby', S.STBY > 0.5);
    this.show('gear', gearMov && S.PA > 1000); this.show('ogs', S.GSMOV > 0.5 && S.PA > 1000);
    this.show('flaps', S.FLAPMOV > 0.5 && S.PB > 1000); this.show('igs', S.GSMOV > 0.5 && S.PB > 1000);
    const braking = S.BRKP > 0.05; this.show('brkB', braking && S.COV < 0.5 && S.PB > 1000); this.show('brkA', braking && S.COV > 0.5 && S.PA > 1000);
    this.show('ep', S.PB > 1000 && S.PBRK < S.PB - 60);
    if (this.sel) { this.updCard(); }
    if (this.cbSheet) { for (const u of this.cbUpd) { u(); } }
  }

  // ======================================================================== info card
  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', x - 5); this.selBox.set('y', y - 5); this.selBox.set('width', w + 10); this.selBox.set('height', h + 10); this.selBox.set('visibility', 'visible');
    const c = CARD[id]; if (!c) { return; }
    this.cardT.textContent = c.t; this.cardL.textContent = c.l; this.cardB.style.display = 'block'; this.updCard();
  }
  private updCard(): void {
    const g = (k: string): number => this.st[k] || 0;
    const psi = (p: number): string => (Math.round(p / 10) * 10).toLocaleString('en-US') + ' psi';
    const m: Record<string, () => string> = {
      RESA: () => `${g('QA').toFixed(1)} l · ${Math.round(g('TA'))} °C` + (g('RESA') === 1 ? ' · QTY LOW' : (g('RESA') === 2 ? ' · QTY FAIL' : '')),
      RESB: () => `${g('QB').toFixed(1)} l · ${Math.round(g('TB'))} °C` + (g('RESB') === 1 ? ' · QTY LOW' : (g('RESB') === 2 ? ' · QTY FAIL' : '')),
      PMPA: () => g('FAIL_A') > 0.5 ? 'FAIL' : (g('PMPA') > 0.5 ? 'Running on ' + (['-', 'AC BUS 1', 'AC BUS 2'][Math.round(g('SRC_A'))] || '-') : 'Off'),
      PMPB: () => g('FAIL_B') > 0.5 ? 'FAIL' : (g('PMPB') > 0.5 ? 'Running on ' + (['-', 'AC BUS 1', 'AC BUS 2'][Math.round(g('SRC_B'))] || '-') : 'Off'),
      STBY: () => ['OFF', 'AUTO - standing by', 'AUTO - running', 'CONT - running', 'FAIL'][Math.round(g('STBY_ST'))] || '-',
      SYSA: () => psi(g('PA')) + (g('INOP_A') > 0.5 ? ' · indication INOP' : ''), SYSB: () => psi(g('PB')) + (g('INOP_B') > 0.5 ? ' · indication INOP' : ''),
      GEAR: () => { const lo = Math.min(g('GC'), g('GL'), g('GR')), hi = Math.max(g('GC'), g('GL'), g('GR')); return lo > 0.99 ? 'Down and locked' : (hi < 0.01 ? 'Up and locked' : 'In transit'); },
      OGS: () => g('GSP') >= 3 ? 'Deployed' : (g('GSP') >= 1 ? 'Armed' : 'Stowed'), IGS: () => g('GSP') >= 2 ? 'Deployed' : (g('GSP') >= 1 ? 'Armed' : 'Stowed'),
      FLAPS: () => Math.round(g('FLAP')) + '°', RSPL: () => g('PB') >= P_LO ? 'Active' : 'No pressure',
      NWS: () => (Math.round(g('NWS_FAIL')) & 1) ? 'FAIL' : (g('NWS_ON') > 0.5 ? (g('NWS_HIGH') > 0.5 ? 'On - HIGH (tiller)' : 'On - LOW (pedals)') : 'Off'),
      EMG: () => g('EMG') > 0.5 ? 'Handle pulled - gear free-falling / down' : 'Handle stowed',
      COV: () => g('COV_FAIL') > 0.5 ? 'BRK COV FAIL' : (g('COV') > 0.5 ? 'Alternate - system A' : 'Normal - system B'),
      BRK: () => (g('COV') > 0.5 ? 'Alternate (A)' : 'Normal (B)') + ' · anti-skid ' + (['ok', 'DEGR', 'FAIL', 'test'][Math.round(g(g('COV') > 0.5 ? 'ASK_ALT' : 'ASK_NORM'))] || '-'),
      EP: () => psi(g('PBRK')) + (g('EP_ON') > 0.5 ? ' · park brake SET' : ''),
      BTMS: () => [0, 1, 2, 3].map(i => (Math.round(g('BT_FAIL')) & (1 << i)) ? '---' : Math.round(g('BT' + i)) + '').join(' / ') + ' °C',
    };
    const f = m[this.sel]; const s = f ? f() : '';
    if (this.cardS.textContent !== s) { this.cardS.textContent = s; }
  }

  // ======================================================================== hydraulic breakers
  private openCb(): void {
    if (this.cbSheet) { this.cbSheet.remove(); }
    const sh = el('div', 'esc-cbs', this.cardEl.parentElement as HTMLElement); this.cbSheet = sh; this.cbUpd = [];
    const cbs = HYD_CBS.map(id => CBS.find(b => b.id === id)).filter(b => !!b) as typeof CBS;
    const head = el('div', 'esc-cbh', sh); const ht = el('div', 'esc-cbht', head);
    el('div', 'esc-cbt', ht, 'HYDRAULIC, GEAR & BRAKE BREAKERS');
    el('div', 'esc-cbst', ht, `${cbs.length} overhead breakers · tap one to pull / push it (same as the overhead)`);
    const x = el('div', 'esc-cbx', head, '✕'); onTapStop(x, () => { if (this.cbSheet) { this.cbSheet.remove(); this.cbSheet = null; this.cbUpd = []; } });
    const grid = el('div', 'esc-cbg', sh); grid.style.marginTop = '14px';
    for (const b of cbs) {
      const tile = el('div', 'esc-cbtile', grid);
      el('div', 'esc-cbl', tile, b.label.replace(/\(.*?\)/g, '').replace('ALTA-SKID', 'ALT A-SKID').trim());
      const ft = el('div', 'esc-cbf', tile); el('span', 'esc-cba', ft, b.amps.replace('7.5', '7½') + ' A'); const st = el('span', 'esc-cbd', ft, '');
      onTapStop(tile, () => this.setL(b.lvar, this.num(b.lvar) > 0.5 ? 0 : 1));
      this.cbUpd.push(() => { const out = this.num(b.lvar) > 0.5; const c = 'esc-cbtile' + (out ? ' out' : ''); if (tile.className !== c) { tile.className = c; st.textContent = out ? 'OUT' : ''; st.className = 'esc-cbd' + (out ? ' out' : ''); } });
    }
    const foot = el('div', 'esc-cbft', sh); const ps = el('div', 'esc-cbp', foot, ''); const all = el('div', 'esc-cball', foot, 'PUSH ALL IN');
    onTapStop(all, () => { for (const b of cbs) { this.setL(b.lvar, 0); } });
    this.cbUpd.push(() => { const p = cbs.filter(b => this.num(b.lvar) > 0.5); const s = p.length ? `${p.length} pulled: ` + p.map(b => b.label.replace(/\(.*?\)/g, '').trim() + ' (' + b.id + ')').join(', ') : 'All breakers in';
      if (ps.textContent !== s) { ps.textContent = s; ps.className = 'esc-cbp' + (p.length ? ' a' : ''); } });
    for (const u of this.cbUpd) { u(); }
  }
}

/** info cards (our words; gauges/ref/hyd_spec.md) */
const CARD: Record<string, { t: string; l: string }> = {
  RESA: { t: 'RESERVOIR A', l: '6.8 l unpressurised reservoir. The cockpit has no quantity gauge, only QTY LOW (2.4 l); this level is what the sight glass would show (FULL / ADD).' },
  RESB: { t: 'RESERVOIR B', l: '6.8 l unpressurised reservoir for pump B and the standby pump. The cockpit has no quantity gauge, only QTY LOW (2.4 l); this level is what the sight glass would show.' },
  PMPA: { t: 'PUMP A', l: 'AC motor pump, 3,000 psi. Runs from AC BUS 1 and changes over to AC BUS 2 automatically. SYSTEM A pb; there is no engine-driven pump.' },
  PMPB: { t: 'PUMP B', l: 'AC motor pump, 3,000 psi. Runs from AC BUS 2 and changes over to AC BUS 1 automatically. SYSTEM B pb.' },
  STBY: { t: 'STANDBY PUMP (DC)', l: 'Small DC pump for system B. AUTO starts it below ~1,960 psi and stops it at ~2,890 psi; it charges the park brake when there is no AC. Low flow - B users work slowly. CONT only when the QRH says so.' },
  SYSA: { t: 'SYSTEM A', l: 'Landing gear, outboard ground spoilers and the alternate brakes (through the COV). Separate from B - no PTU.' },
  SYSB: { t: 'SYSTEM B', l: 'Flaps, roll and inboard ground spoilers, nose-wheel steering, normal brakes, emergency gear extension and the E/P brake accumulator.' },
  GEAR: { t: 'LANDING GEAR', l: 'Normal retraction and extension on system A. If A is lost, the emergency extension (system B) releases the uplocks and assists the gear down.' },
  OGS: { t: 'OUTBOARD GROUND SPOILERS', l: 'System A. Deploy automatically on touchdown when armed (after the inboard ones), stow with the thrust levers forward or below ~25 kt.' },
  IGS: { t: 'INBOARD GROUND SPOILERS', l: 'System B. Deploy first on touchdown when armed; need the normal anti-skid working for the automatic deployment.' },
  FLAPS: { t: 'FLAPS', l: 'System B. The flap control unit only extends with at least ~2,600 psi, so on the standby pump alone they move slowly.' },
  RSPL: { t: 'ROLL SPOILERS', l: 'System B. Assist the ailerons in roll.' },
  NWS: { t: 'NOSE-WHEEL STEERING', l: 'System B (works on the standby pump too). LOW = rudder pedals, HIGH = tiller for tight turns.' },
  EMG: { t: 'EMERGENCY GEAR EXTENSION', l: 'Pulling the LDG EMG handle uses system B to release the uplocks and push the gear down - for a system A failure.' },
  COV: { t: 'BRAKE CHANGE-OVER VALVE', l: 'Normal brakes run on B. Below 2,300 psi in B the valve switches to A by itself (ALT BRK), as long as A has 2,300 psi; BRK COV does it by hand.' },
  BRK: { t: 'BRAKES', l: 'Four carbon brakes with anti-skid. Normal anti-skid goes with the B supply, alternate anti-skid with A.' },
  EP: { t: 'E/P BRAKE ACCUMULATOR', l: 'Charged from system B through a check valve and held at about 3,000 psi - it powers the park brake and the emergency brake lever.' },
  BTMS: { t: 'BRAKE TEMPERATURES', l: 'Left outboard / inboard, right inboard / outboard. Amber from 226 °C; over 415 °C the brakes need a maintenance check (BRK MAINT). Lower the gear in flight to cool them.' },
};
