// DO328JET EFB - 328 Systems > FUEL: live pilot's-guide fuel schematic (v1.93f, 2026-11-18).
// Design r2 approved (the author: "Looks much better deploy"): the airframe is OUR exterior model's plan view (acplanData.ts, the same trace
// the GSX ground map uses); per wing inner (root) / outer / feeder (outboard) tanks with live fill, the feeder's jet + electric booster
// pumps, jet transfer pumps, engine fuel SOVs, X-FEED, APU suction feed (gauges/ref/fuel_spec.md; spanwise tank split INFERRED).
// Same conventions as ElecSchematic.ts: SVG presentation attributes only, HTML flow chevrons / tap targets / card / breaker sheet.
import { APU, ELEC, FUEL, LT, OH } from '../shared/LVars';
import { CBS } from '../shared/OhGen';
import { PLAN } from './acplanData';
import { el, onTap, onTapStop } from './ui';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
type Pt = [number, number];
const NS = 'http://www.w3.org/2000/svg';
const K = {
  feed: '#34C759', xfer: '#40B8F5', dead: '#454B54', amber: '#FFB000', txt: '#E8EAED', dim: '#9AA0A6', faint: '#5F6670',
  bg: '#14161A', wing: '#1A1D22', wingE: '#3A404A', fuel: '#1F5675', tank: '#0E1116', tankE: '#4A5260', nac: '#22262D', name: '#8FA3B3',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';
// plan view: render px (2400 = 24 m, nose up) -> page px
const SC = 0.33, CX = 372, Y0 = 12, PY0 = 251;
const SX = (px: number): number => CX + (px - 1200) * SC;
const SY = (py: number): number => Y0 + (py - PY0) * SC;
export const FSC_H = Math.round(SY(2373)) + 40;
const LE: Pt[] = [[206, 1138], [272, 1084], [789, 1018], [1034, 1018], [1100, 992], [1200, 992]];
const TE: Pt[] = [[201, 1216], [518, 1234], [832, 1249], [1200, 1249]];
const lerp = (pts: Pt[], x: number): number => {
  if (x <= pts[0][0]) { return pts[0][1]; }
  for (let i = 0; i + 1 < pts.length; i++) {
    const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
    if (x <= x1) { return y0 + (y1 - y0) * (x - x0) / (x1 - x0); }
  }
  return pts[pts.length - 1][1];
};
type Side = 'L' | 'R';
/** LH plan px p (0 = tip side) on side s at chord fraction f -> page point */
const P = (s: Side, p: number, f: number): Pt => {
  const le = lerp(LE, p), te = lerp(TE, p);
  return [SX(s === 'L' ? p : 2400 - p), SY(le + f * (te - le))];
};
const FEED_F = 0.08, SPAR_F = 0.18, SPAR_R = 0.60, XFER_F = 0.69, APU_F = 0.83;
const GAL = { feed: 28.3, outer: 217.9, inner: 353.7 };
const TANKS: [keyof typeof GAL, number, number, string][] = [['inner', 1085, 852, 'INNER'], ['outer', 838, 468, 'OUTER'], ['feed', 454, 296, 'FEEDER']];
const NAC = 845, PJ = 424, PE = 336, XY = 985;       // nacelle centre, JET / EL pump stations (LH plan px), cross-feed line (plan py)
const FEED_LOW = 160, JET_ON = 8.5;
const FUEL_CBS = ['C1', 'C13', 'C14', 'C15', 'C16', 'C23', 'C24', 'C25', 'C26'];
const planD = (key: keyof typeof PLAN): string => PLAN[key].split('M').filter(x => x.trim()).map(sub => {
  const n = (sub.match(/-?\d+\.?\d*/g) || []).map(Number); const pts: string[] = [];
  for (let i = 0; i + 1 < n.length; i += 2) { pts.push(SX(n[i]).toFixed(1) + ',' + SY(n[i + 1]).toFixed(1)); }
  return 'M' + pts.join(' L') + (sub.indexOf('Z') >= 0 ? ' Z' : '');
}).join(' ');

class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}

export class FuelSchematic {
  private svg: SVGSVGElement; private flowL: HTMLElement; private wrap: HTMLElement; private cardEl: HTMLElement;
  private ups: (() => void)[] = []; private flows: Record<string, HTMLElement> = {};
  private st: Record<string, number> = {};
  private sel = ''; private selBox!: Node;
  private cardT!: HTMLElement; private cardS!: HTMLElement; private cardL!: HTMLElement; private cardB!: HTMLElement;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];

  constructor(page: HTMLElement, upd: (() => void)[], private num: Num, private setL: SetL) {
    const root = el('div', 'esc', page);
    this.wrap = el('div', 'esc-wrap', root); this.wrap.style.height = FSC_H + 'px';
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(FSC_H)); this.svg.setAttribute('viewBox', `0 0 744 ${FSC_H}`);
    this.wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', this.wrap); this.flowL.style.height = FSC_H + 'px';
    this.draw();
    this.cardEl = el('div', 'esc-card', root);
    this.cardT = el('div', 'esc-ct', this.cardEl, 'Tap any part of the fuel system');
    this.cardS = el('div', 'esc-cs', this.cardEl, '');
    this.cardL = el('div', 'esc-cl', this.cardEl, 'Tanks, pumps and valves show what they do and their live state. Tank quantities are under each wing.');
    this.cardB = el('div', 'esc-cb', this.cardEl, `Fuel breakers ›`); this.cardB.style.display = 'none';
    onTap(this.cardB, () => this.openCb());
    upd.push(() => this.update());
  }

  // ======================================================================== helpers (as ElecSchematic)
  private s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  private t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true): Node {
    const n = this.s('text', { x: x.toFixed(1), y: y.toFixed(1), 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR });
    n.e.textContent = s; return n;
  }
  private pl(pts: Pt[], col: () => string, w = 3.5): void {
    const n = this.s('polyline', { points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none', stroke: K.dead,
      'stroke-width': w, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    this.ups.push(() => n.set('stroke', col()));
  }
  /** shut-off valve: circle + bar; bar along the line = open, across = closed */
  private valve(x: number, y: number, r: number, vertical: boolean, open: () => number, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r, fill: K.bg, stroke: K.dead, 'stroke-width': 2.2 });
    const b = this.s('line', { x1: x - r + 3, y1: y, x2: x + r - 3, y2: y, stroke: K.dead, 'stroke-width': 2.8, 'stroke-linecap': 'round' });
    this.ups.push(() => {
      const o = Math.max(0, Math.min(1, open())); const a = (vertical ? 90 : 0) + (1 - o) * 90; const cl = col();
      b.set('transform', `rotate(${a.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})`); b.set('stroke', cl); c.set('stroke', cl);
    });
  }
  private pump(x: number, y: number, kind: 'el' | 'jet', k: number, col: () => string): void {
    const parts: Node[] = [];
    if (kind === 'el') {
      parts.push(this.s('circle', { cx: x, cy: y, r: 12 * k, fill: K.bg, stroke: K.dead, 'stroke-width': 2.2 }));
      let d = ''; for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2;
        d += `M${x.toFixed(1)},${y.toFixed(1)} q${(5 * k * Math.cos(a + 0.6)).toFixed(1)},${(5 * k * Math.sin(a + 0.6)).toFixed(1)} ${(9 * k * Math.cos(a)).toFixed(1)},${(9 * k * Math.sin(a)).toFixed(1)} `; }
      parts.push(this.s('path', { d, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 }));
    } else {
      const q = (dx: number, dy: number): string => `${(x + dx * k).toFixed(1)},${(y + dy * k).toFixed(1)}`;
      parts.push(this.s('path', { d: `M${q(-12, -8)} L${q(2, -3)} L${q(12, -7)} L${q(12, 7)} L${q(2, 3)} L${q(-12, 8)} Z`, fill: K.bg, stroke: K.dead, 'stroke-width': 2, 'stroke-linejoin': 'round' }));
    }
    this.ups.push(() => { const c = col(); for (const n of parts) { n.set('stroke', c); } });
  }
  private flow(id: string, pts: Pt[]): void {
    const g = el('div', 'esc-fg', this.flowL); g.style.display = 'none';
    const step = 14, speed = 70, period = 1.2; let dist = 0;
    for (let i = 0; i + 1 < pts.length; i++) {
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
    d.style.left = x.toFixed(0) + 'px'; d.style.top = y.toFixed(0) + 'px'; d.style.width = w.toFixed(0) + 'px'; d.style.height = h.toFixed(0) + 'px';
    onTap(d, () => this.select(id, x, y, w, h));
  }
  private lamp(n: string): boolean { return this.num(ELEC.LAMP_TEST) < 0.5 && this.num(n) > 0.5; }

  // ======================================================================== drawing
  private draw(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const col = (b: boolean, c = K.feed): string => b ? c : K.dead;
    // airframe
    for (const k of ['tail', 'wingL', 'wingR', 'fus'] as (keyof typeof PLAN)[]) {
      this.s('path', { d: planD(k), fill: K.wing, stroke: K.wingE, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
    }
    this.s('path', { d: planD('glass'), fill: '#0C0F13', stroke: '#30363F', 'stroke-width': 0.8 });
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 8, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });
    for (const s of ['L', 'R'] as Side[]) {
      // ---- tanks: outline, live fill from the rear spar, name + quantity under the trailing edge
      for (const [k, p0, p1, name] of TANKS) {
        const ps: number[] = []; for (let i = 0; i <= 12; i++) { ps.push(p0 + (p1 - p0) * i / 12); }
        const top = ps.map(p => P(s, p, SPAR_F)), bot = ps.map(p => P(s, p, SPAR_R));
        const poly = (pts: Pt[]): string => 'M' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' L') + ' Z';
        this.s('path', { d: poly([...top, ...bot.slice().reverse()]), fill: K.tank, stroke: K.tankE, 'stroke-width': 1.3 });
        const fill = this.s('path', { d: '', fill: K.fuel });
        const key = `Q_${k}_${s}`;
        this.ups.push(() => {
          const frac = Math.max(0, Math.min(1, g(key) / g('CAP_' + k)));
          if (frac < 0.02) { fill.set('d', ''); return; }
          const fl = ps.map(p => P(s, p, SPAR_R - (SPAR_R - SPAR_F) * frac));
          fill.set('d', poly([...fl, ...bot.slice().reverse()]));
          fill.set('fill', k === 'feed' && g(key) < FEED_LOW ? K.amber : K.fuel);
        });
        const [nx, ny] = P(s, (p0 + p1) / 2, 1.0);
        this.t(nx, ny + 15, name, 10, K.name);
        const qt = this.t(nx, ny + 32, '', 16, K.txt);
        this.ups.push(() => { const q = g(key); qt.text((Math.round(q / 5) * 5).toLocaleString('en-US')); qt.set('fill', k === 'feed' && q < FEED_LOW ? K.amber : K.txt); });
        const xs = [...top, ...bot].map(p => p[0]), ys = [...top, ...bot].map(p => p[1]);
        const x0 = Math.min(...xs), x1 = Math.max(...xs);
        this.tap(`${k}_${s}`, x0, Math.min(...ys) - 2, x1 - x0, ny + 36 - Math.min(...ys));
      }
      // ---- nacelle on top + engine readouts
      this.s('path', { d: planD(s === 'L' ? 'nacL' : 'nacR'), fill: K.nac, stroke: K.wingE, 'stroke-width': 1.4 });
      const ex = SX(s === 'L' ? NAC : 2400 - NAC);
      this.t(ex, SY(735), s === 'L' ? 'ENG 1' : 'ENG 2', 14, K.txt);
      const ff = this.t(ex, SY(735) - 18, '', 12, K.dim); const us = this.t(ex, SY(735) - 34, '', 11, K.faint);
      this.ups.push(() => { const f = g('FF_' + s); ff.text(`FF ${(Math.round(f / 5) * 5).toLocaleString('en-US')} lb/h`); ff.set('fill', f > 1 ? K.dim : K.faint); us.text(`USED ${(Math.round(g('USED_' + s) / 5) * 5).toLocaleString('en-US')} lb`); });
      this.tap('ENG_' + s, ex - 50, SY(735) - 48, 100, 56);
      // ---- feed: pumps (front spar of the feeder) -> feed line (0.08 c) -> nacelle -> SOV -> engine
      const sup = (): boolean => on('EL_' + s) || on('JET_' + s);
      const fy = (p: number): Pt => P(s, p, FEED_F);
      this.pl([P(s, PJ, SPAR_F), fy(PJ)], () => col(on('JET_' + s)));
      this.pl([P(s, PE, SPAR_F), fy(PE)], () => col(on('EL_' + s)));
      const feedPts: Pt[] = [fy(PE), fy(PJ)]; for (let p = PJ + 40; p < NAC; p += 40) { feedPts.push(fy(p)); } feedPts.push(fy(NAC));
      this.pl([...feedPts, [ex, SY(XY)]], () => col(sup()));
      this.pl([[ex, SY(XY)], [ex, SY(940)]], () => col(sup() || on('FEDTO_' + s)));
      this.valve(ex, SY(925), 8, true, () => g('SOV_' + s), () => on('SOVF_' + s) ? K.amber : col(g('SOV_' + s) > 0.5 && (sup() || on('FEDTO_' + s))));
      this.t(ex + (s === 'R' ? 16 : -16), SY(925) + 4, 'SOV', 10, K.dim, s === 'R' ? 'start' : 'end');
      this.pl([[ex, SY(910)], [ex, SY(860)]], () => col(g('SOV_' + s) > 0.5 && (sup() || on('FEDTO_' + s))));
      this.tap('SOV_' + s, ex - 14, SY(925) - 14, 28, 28);
      const jp = P(s, PJ, SPAR_F + 0.10), ep = P(s, PE, SPAR_F + 0.10);
      this.pump(jp[0], jp[1], 'jet', 0.55, () => on('JETF_' + s) ? K.amber : col(on('JET_' + s)));
      this.pump(ep[0], ep[1], 'el', 0.6, () => on('ELF_' + s) ? K.amber : col(on('EL_' + s)));
      const lp = P(s, (PJ + PE) / 2, 0);
      this.t(lp[0], lp[1] - 8, s === 'L' ? 'EL  JET' : 'JET  EL', 10, K.dim);
      this.tap('JET_' + s, jp[0] - 12, jp[1] - 12, 24, 24); this.tap('EL_' + s, ep[0] - 12, ep[1] - 12, 24, 24);
      // ---- transfer (0.69 c) inner / outer -> feeder
      const xl: Pt[] = []; for (let p = 1000; p >= PE + 40; p -= 40) { xl.push(P(s, p, XFER_F)); }
      this.pl(xl, () => col(on('XI_' + s) || on('XO_' + s), K.xfer), 3);
      this.pl([P(s, PE + 40, XFER_F), P(s, PE + 40, SPAR_R)], () => col(on('XI_' + s) || on('XO_' + s), K.xfer), 3);
      const ti = P(s, 1000, XFER_F), to = P(s, 650, XFER_F);
      this.pump(ti[0], ti[1], 'jet', 0.55, () => col(on('XI_' + s), K.xfer)); this.pump(to[0], to[1], 'jet', 0.55, () => col(on('XO_' + s), K.xfer));
      this.tap('XFER_' + s, Math.min(ti[0], to[0]) - 12, ti[1] - 12, Math.abs(ti[0] - to[0]) + 24, 24);
      // ---- APU suction line along the trailing edge into the fuselage
      const al: Pt[] = []; for (let p = 380; p <= 1080; p += 50) { al.push(P(s, p, APU_F)); }
      al.push(P(s, 1080, APU_F)); al.push([SX(1200), SY(1290)]);
      this.pl(al, () => col(on('APU_SOV') && on('APU_RUN')), 2.5);
      // ---- flows
      this.flow('feed_' + s, [...feedPts.slice(1), [ex, SY(XY)], [ex, SY(942)]]);
      this.flow('eng_' + s, [[ex, SY(908)], [ex, SY(862)]]);
      this.flow('xi_' + s, [...xl, P(s, PE + 40, XFER_F), P(s, PE + 40, SPAR_R + 0.02)]);
      const xo: Pt[] = []; for (let p = 650; p >= PE + 40; p -= 40) { xo.push(P(s, p, XFER_F)); }
      this.flow('xo_' + s, [...xo, P(s, PE + 40, XFER_F), P(s, PE + 40, SPAR_R + 0.02)]);
      this.flow('apu_' + s, al);
    }
    // ---- cross-feed across the wing root, X-FEED valve on the centreline
    const xy = SY(XY), xl = SX(NAC), xr = SX(2400 - NAC);
    this.pl([[xl, xy], [CX - 12, xy]], () => col(on('XOPEN') && g('XSEL') !== 0));
    this.pl([[CX + 12, xy], [xr, xy]], () => col(on('XOPEN') && g('XSEL') !== 0));
    this.valve(CX, xy, 9, false, () => g('XPOS'), () => on('XFAIL') ? K.amber : col(on('XOPEN')));
    this.t(CX, xy - 18, 'X-FEED', 10.5, K.dim);
    const xt = this.t(CX, xy + 26, '', 10.5, K.faint);
    this.ups.push(() => { const o = on('XOPEN'), sl = Math.round(g('XSEL')); xt.text(on('XFAIL') ? 'FAIL' : (o ? (sl < 0 ? 'LH ← RH' : (sl > 0 ? 'LH → RH' : 'OPEN')) : (g('XPOS') > 0.02 ? 'MOVING' : 'CLOSED')));
      xt.set('fill', on('XFAIL') ? K.amber : (o ? K.feed : K.faint)); });
    this.tap('XFEED', CX - 30, xy - 30, 60, 62);
    this.flow('xRL', [[xr, xy], [CX + 14, xy], [CX - 14, xy], [xl, xy], [xl, SY(942)]]);
    this.flow('xLR', [[xl, xy], [CX - 14, xy], [CX + 14, xy], [xr, xy], [xr, SY(942)]]);
    // ---- APU: SOV + unit in the tail cone
    const ay = SY(2050);
    this.pl([[CX, SY(1290)], [CX, ay - 9]], () => col(on('APU_SOV') && on('APU_RUN')), 2.5);
    this.valve(CX, ay, 8, true, () => g('APU_SOV'), () => col(on('APU_SOV')));
    this.t(CX + 16, ay + 4, 'APU SOV', 10, K.dim, 'start');
    this.pl([[CX, ay + 9], [CX, SY(2170)]], () => col(on('APU_SOV') && on('APU_RUN')), 2.5);
    const ab = this.s('rect', { x: CX - 15, y: SY(2170).toFixed(1), width: 30, height: (SY(2290) - SY(2170)).toFixed(1), rx: 8, fill: K.nac, stroke: K.dead, 'stroke-width': 2 });
    this.ups.push(() => ab.set('stroke', col(on('APU_RUN'))));
    this.t(CX, SY(2240), 'APU', 10.5, K.txt);
    this.tap('APU', CX - 30, ay - 14, 60, SY(2290) - ay + 14);
    this.flow('apuC', [[CX, SY(1294)], [CX, ay - 11], [CX, ay + 11], [CX, SY(2168)]]);
    // ---- totals (beside the nose), wing groups (beside the aft fuselage), legend
    this.t(16, 28, 'TOTAL', 12, K.faint, 'start'); const tot = this.t(16, 56, '', 27, K.txt, 'start');
    this.t(16, 84, 'PRESELECTED', 11, K.faint, 'start'); const pre = this.t(16, 104, '', 16, K.dim, 'start');
    this.t(728, 28, 'BALANCE', 12, K.faint, 'end'); const bal = this.t(728, 56, '', 22, K.txt, 'end');
    const wl = this.t(SX(700), SY(1460), '', 18, K.txt), wr = this.t(SX(1700), SY(1460), '', 18, K.txt);
    this.t(SX(700), SY(1460) + 18, 'wing group', 11, K.faint); this.t(SX(1700), SY(1460) + 18, 'wing group', 11, K.faint);
    this.ups.push(() => {
      const L = g('Q_feed_L') + g('Q_outer_L') + g('Q_inner_L'), R = g('Q_feed_R') + g('Q_outer_R') + g('Q_inner_R');
      const r5 = (v: number): string => (Math.round(v / 5) * 5).toLocaleString('en-US');
      tot.text(r5(L + R) + ' lb'); wl.text('LH  ' + r5(L) + ' lb'); wr.text('RH  ' + r5(R) + ' lb');
      pre.text(g('PRESEL') > 0 ? r5(g('PRESEL')) + ' lb' : '- - -');
      const d = Math.abs(L - R); bal.text(d < 5 ? 'even' : r5(d) + ' lb ' + (L > R ? 'LH' : 'RH')); bal.set('fill', d > 260 ? K.amber : K.txt);
    });
    let lx = 16; const ly = SY(2373) + 24;
    for (const [c, s] of [[K.feed, 'fuel feed'], [K.xfer, 'transfer'], [K.fuel, 'fuel in tank'], [K.dead, 'no flow / closed'], [K.amber, 'fault / low']] as [string, string][]) {
      this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: c }); this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false);
      lx += 40 + s.length * 6.3 + 14;
    }
  }

  // ======================================================================== state + update (5 Hz)
  private update(): void {
    const S = this.st, n = this.num;
    const lbGal = n('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    S.CAP_feed = GAL.feed * lbGal; S.CAP_outer = GAL.outer * lbGal; S.CAP_inner = GAL.inner * lbGal;
    const sel = Math.round(n(OH.FUEL_XFEED_SEL)), xpos = n(FUEL.XFEED_POS), xOpen = xpos > 0.98;
    S.XSEL = sel; S.XPOS = xpos; S.XOPEN = xOpen ? 1 : 0; S.XFAIL = n(FUEL.XFEED_FAIL);
    S.APU_SOV = n(APU.FUEL_SOV); S.APU_RUN = n(APU.N) > 5 ? 1 : 0; S.PRESEL = n(FUEL.PRESEL);
    const D = [
      { s: 'L', i: 1, sgn: -1, q: [FUEL.Q_FEED_L, FUEL.Q_OUTER_L, FUEL.Q_INNER_L], el: FUEL.ELPMP_L, jet: FUEL.JET_P_L, elF: LT.ELPMP_LH_FAIL, jetF: LT.JETPMP_LH_FAIL },
      { s: 'R', i: 2, sgn: 1, q: [FUEL.Q_FEED_R, FUEL.Q_OUTER_R, FUEL.Q_INNER_R], el: FUEL.ELPMP_R, jet: FUEL.JET_P_R, elF: LT.ELPMP_RH_FAIL, jetF: LT.JETPMP_RH_FAIL },
    ];
    for (const d of D) {
      S['Q_feed_' + d.s] = n(d.q[0]); S['Q_outer_' + d.s] = n(d.q[1]); S['Q_inner_' + d.s] = n(d.q[2]);
      S['EL_' + d.s] = n(d.el) > 0.5 ? 1 : 0; S['JET_' + d.s] = n(d.jet) > JET_ON ? 1 : 0;
      S['ELF_' + d.s] = this.lamp(d.elF) ? 1 : 0; S['JETF_' + d.s] = this.lamp(d.jetF) ? 1 : 0;
      S['SOV_' + d.s] = n(`GENERAL ENG FUEL VALVE:${d.i}`, 'bool');
      S['FF_' + d.s] = n(`TURB ENG FUEL FLOW PPH:${d.i}`, 'pounds per hour');
      const used = n(`GENERAL ENG FUEL USED SINCE START:${d.i}`, 'pounds'), ref = n(d.i === 1 ? FUEL.USED_REF_1 : FUEL.USED_REF_2);
      S['USED_' + d.s] = Math.max(0, used >= ref ? used - ref : used);
      S['FEDTO_' + d.s] = sel === d.sgn && xOpen ? 1 : 0;          // this engine is fed from the other wing
    }
    for (const d of D) {
      const s = d.s, o = d.s === 'L' ? 'R' : 'L';
      const sup = S['EL_' + s] > 0.5 || S['JET_' + s] > 0.5;
      // transfer pumps run on the booster motive flow: inner first, then outer (TankLogic)
      S['XI_' + s] = sup && S['Q_inner_' + s] > 5 ? 1 : 0; S['XO_' + s] = sup && S['Q_inner_' + s] <= 5 && S['Q_outer_' + s] > 5 ? 1 : 0;
      const engFlow = S['SOV_' + s] > 0.5 && S['FF_' + s] > 1;
      const feedsOther = S['FEDTO_' + o] > 0.5;
      this.show('feed_' + s, sup && ((engFlow && S['FEDTO_' + s] < 0.5) || feedsOther));
      this.show('eng_' + s, engFlow);
      this.show('xi_' + s, S['XI_' + s] > 0.5); this.show('xo_' + s, S['XO_' + s] > 0.5);
      this.show('apu_' + s, S.APU_SOV > 0.5 && S.APU_RUN > 0.5);
    }
    this.show('xRL', S.FEDTO_L > 0.5 && S.FF_L > 1); this.show('xLR', S.FEDTO_R > 0.5 && S.FF_R > 1);
    this.show('apuC', S.APU_SOV > 0.5 && S.APU_RUN > 0.5);
    for (const u of this.ups) { u(); }
    if (this.sel) { this.updCard(); }
    if (this.cbSheet) { for (const u of this.cbUpd) { u(); } }
  }

  // ======================================================================== info card
  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', (x - 5).toFixed(1)); this.selBox.set('y', (y - 5).toFixed(1)); this.selBox.set('width', (w + 10).toFixed(1)); this.selBox.set('height', (h + 10).toFixed(1));
    this.selBox.set('visibility', 'visible');
    const key = id.replace(/_(L|R)$/, ''), side = /_L$/.test(id) ? 'LH' : (/_R$/.test(id) ? 'RH' : '');
    const c = CARD[key]; if (!c) { return; }
    this.cardT.textContent = c.t + (side ? `  (${side})` : ''); this.cardL.textContent = c.l;
    this.cardB.style.display = 'block'; this.updCard();
  }
  private updCard(): void {
    const g = (k: string): number => this.st[k] || 0;
    const id = this.sel, s = /_R$/.test(id) ? 'R' : 'L', key = id.replace(/_(L|R)$/, '');
    const lb = (v: number): string => (Math.round(v / 5) * 5).toLocaleString('en-US') + ' lb';
    let t = '';
    if (key === 'feed' || key === 'outer' || key === 'inner') {
      const q = g(`Q_${key}_${s}`), cap = g('CAP_' + key); t = lb(q) + ' of ' + lb(cap) + (key === 'feed' && q < FEED_LOW ? ' · LOW' : '');
    } else if (key === 'EL') { t = g('ELF_' + s) > 0.5 ? 'FAIL' : (g('EL_' + s) > 0.5 ? 'Running' : 'Off (AUTO standby)'); }
    else if (key === 'JET') { t = g('JETF_' + s) > 0.5 ? 'FAIL - low pressure' : (g('JET_' + s) > 0.5 ? 'Running (motive flow)' : 'Off'); }
    else if (key === 'XFER') { t = g('XI_' + s) > 0.5 ? 'Moving inner tank fuel to the feeder' : (g('XO_' + s) > 0.5 ? 'Moving outer tank fuel to the feeder' : 'Idle'); }
    else if (key === 'SOV') { t = g('SOV_' + s) > 0.5 ? 'Open' : 'Closed'; }
    else if (key === 'ENG') { t = `FF ${Math.round(g('FF_' + s) / 5) * 5} lb/h · used ${lb(g('USED_' + s))}` + (g('FEDTO_' + s) > 0.5 ? ' · fed from the other wing' : ''); }
    else if (key === 'XFEED') { const sl = Math.round(g('XSEL')); t = g('XFAIL') > 0.5 ? 'FAIL - not where selected' : (g('XOPEN') > 0.5 ? (sl < 0 ? 'Open · LH engine fed from the RH group' : (sl > 0 ? 'Open · RH engine fed from the LH group' : 'Open')) : 'Closed'); }
    else if (key === 'APU') { t = (g('APU_SOV') > 0.5 ? 'APU SOV open' : 'APU SOV closed') + (g('APU_RUN') > 0.5 ? ' · APU running' : ''); }
    if (this.cardS.textContent !== t) { this.cardS.textContent = t; }
  }

  // ======================================================================== fuel breakers
  private openCb(): void {
    if (this.cbSheet) { this.cbSheet.remove(); }
    const sh = el('div', 'esc-cbs', this.cardEl.parentElement as HTMLElement); this.cbSheet = sh; this.cbUpd = [];
    const cbs = FUEL_CBS.map(id => CBS.find(b => b.id === id)).filter(b => !!b) as typeof CBS;
    const head = el('div', 'esc-cbh', sh); const ht = el('div', 'esc-cbht', head);
    el('div', 'esc-cbt', ht, 'FUEL BREAKERS');
    el('div', 'esc-cbst', ht, `${cbs.length} overhead breakers · tap one to pull / push it (same as the overhead)`);
    const x = el('div', 'esc-cbx', head, '✕'); onTapStop(x, () => { if (this.cbSheet) { this.cbSheet.remove(); this.cbSheet = null; this.cbUpd = []; } });
    const grid = el('div', 'esc-cbg', sh); grid.style.marginTop = '14px';
    for (const b of cbs) {
      const tile = el('div', 'esc-cbtile', grid);
      el('div', 'esc-cbl', tile, b.label.replace(/\(.*?\)/g, '').trim());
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

/** info cards (our words; gauges/ref/fuel_spec.md) */
const CARD: Record<string, { t: string; l: string }> = {
  feed: { t: 'FEEDER TANK', l: 'The engine feeds from here. Two jet booster pumps (driven by motive flow from the engine) and the electric pump push fuel to the engine; the jet transfer pumps keep it full - inner tank first, then outer. Amber below 160 lb.' },
  outer: { t: 'OUTER TANK', l: 'Middle tank of the wing. Fuel flows one way (inner → outer → feeder) through flapper valves; its jet transfer pump tops up the feeder once the inner tank is empty.' },
  inner: { t: 'INNER TANK', l: 'Largest tank, at the wing root. Pressure refuelling fills it first; in flight its jet transfer pump keeps the feeder full until it is empty.' },
  EL: { t: 'ELECTRIC BOOSTER PUMP', l: 'In the feeder. AUTO runs it for engine start, cross-feed (feeding side), low fuel or a jet pump failure; ON runs it all the time.' },
  JET: { t: 'JET BOOSTER PUMPS', l: 'Two jet pumps in the feeder, driven by motive flow from the engine\'s HP pump (JETPMP pb). The normal engine feed once the engine runs; FAIL below 8.5 psi.' },
  XFER: { t: 'JET TRANSFER PUMPS', l: 'Driven by the booster pumps\' motive flow. They move fuel from the inner tank (then the outer) into the feeder; extra spills back into the outer tank.' },
  SOV: { t: 'ENGINE FUEL SOV', l: 'Fire cock in the engine feed line. Closed by the thrust lever at CUT-OFF or by the fire push button.' },
  ENG: { t: 'ENGINE FUEL', l: 'Fuel flow and fuel used for this engine (FUEL SET > RESET USED on the MFD resets the used figure).' },
  XFEED: { t: 'X-FEED VALVE', l: 'One valve between the wing groups. Selector LEFT = LH engine fed from the RH group (RH electric pump runs, LH jet pumps stop); RIGHT = the reverse; middle = closed. Use it to fix an imbalance over 260 lb.' },
  APU: { t: 'APU FUEL', l: 'The APU sucks fuel from both feeder tanks through the APU SOV (APU MASTER). For long APU runs switch both electric pumps ON so the feeders stay above ~170 lb.' },
};
