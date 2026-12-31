// DO328JET EFB - 328 Systems > AIR: live bleed air / packs / zones / pressurisation schematic (v1.93i, 2026-11-18; design r2 approved: "Incredible. Deploy").
// Block diagram, LH side left / RH side right: engine HP + LP ports -> precooler -> bleed valve (MD PRSOV) -> duct; start valves back to
// the engines; X-BLEED across; APU (load control valve) and the HP ground connection into the RH duct; packs (FCSOV) -> cabin (LH pack)
// and cockpit (RH pack, excess to the cabin); pressurisation strip.  Sources: BleedLogic / EcsLogic / CpcsLogic (sys/ref/ecs_airpath.md),
// live keys AIR / ENG / APU / OHX.  Same conventions as Elec / Fuel / HydSchematic (SVG presentation attributes only, HTML overlays).
import { AIR, APU, ENG } from '../shared/LVars';
import { CBS, OHX } from '../shared/OhGen';
import { PLAN } from './acplanData';
import { el, onTap, onTapStop } from './ui';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
type Pt = [number, number];
type Side = 'L' | 'R';
const NS = 'http://www.w3.org/2000/svg';
const K = {
  on: '#34C759', cond: '#40B8F5', dead: '#454B54', amber: '#FFB000', red: '#FF453A', txt: '#E8EAED', dim: '#9AA0A6', faint: '#5F6670',
  bg: '#14161A', box: '#1E2228', boxE: '#3A404A', name: '#8FA3B3', pale: '#C9CDD2',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';
export const ASC_H = 770;
const P_MIN = 8, P_OVP = 41;                                       // psig: below ~8 nothing flows; OVPRSS 41 psig (BleedLogic)
const AIR_CBS = ['E1', 'E2', 'E3', 'E4', 'E15', 'E17', 'E16', 'D18', 'D19', 'D20', 'D21', 'D5', 'D26', 'D27'];
// side view of our airframe for the zones: plan (px, py) -> nose right, aircraft left at the top, the FUEL page's scale (0.33)
const FK = 0.33, FXR = 717, FYC = 612;
const FX = (py: number): number => FXR - (py - 251) * FK;
const FY = (px: number): number => FYC + (px - 1200) * FK;
const sideD = (key: keyof typeof PLAN, minN = 0): string => PLAN[key].split('M').filter(x => (x.match(/-?\d+\.?\d*/g) || []).length > minN).map(sub => {
  const n = (sub.match(/-?\d+\.?\d*/g) || []).map(Number); const pts: string[] = [];
  for (let i = 0; i + 1 < n.length; i += 2) { pts.push(FX(n[i + 1]).toFixed(1) + ',' + FY(n[i]).toFixed(1)); }
  return 'M' + pts.join(' L') + (sub.indexOf('Z') >= 0 ? ' Z' : '');
}).join(' ');
const PHASE = ['on ground - outflow open', 'pre-pressurisation', 'take-off', 'AUTO', 'depressurising', 'MAN', 'no controller'];

class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}

export class AirSchematic {
  private svg: SVGSVGElement; private flowL: HTMLElement; private wrap: HTMLElement; private cardEl: HTMLElement;
  private ups: (() => void)[] = []; private flows: Record<string, HTMLElement> = {};
  private st: Record<string, number> = {};
  private sel = ''; private selBox!: Node;
  private cardT!: HTMLElement; private cardS!: HTMLElement; private cardL!: HTMLElement; private cardB!: HTMLElement;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];

  constructor(page: HTMLElement, upd: (() => void)[], private num: Num, private setL: SetL) {
    const root = el('div', 'esc', page);
    this.wrap = el('div', 'esc-wrap', root); this.wrap.style.height = ASC_H + 'px';
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(ASC_H)); this.svg.setAttribute('viewBox', `0 0 744 ${ASC_H}`);
    this.wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', this.wrap); this.flowL.style.height = ASC_H + 'px';
    this.draw();
    this.cardEl = el('div', 'esc-card', root);
    this.cardT = el('div', 'esc-ct', this.cardEl, 'Tap any part of the air system');
    this.cardS = el('div', 'esc-cs', this.cardEl, '');
    this.cardL = el('div', 'esc-cl', this.cardEl, 'Engines, valves, packs, the cabin and cockpit zones and pressurisation show what they do and their live state.');
    this.cardB = el('div', 'esc-cb', this.cardEl, 'Air breakers ›'); this.cardB.style.display = 'none';
    onTap(this.cardB, () => this.openCb());
    upd.push(() => this.update());
  }

  // ======================================================================== helpers (as HydSchematic)
  private s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  private t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true): Node {
    const n = this.s('text', { x, y, 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR });
    n.e.textContent = s; return n;
  }
  private pl(pts: Pt[], col: () => string, w = 5, dash = ''): void {
    const a: Record<string, string | number> = { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: K.dead, 'stroke-width': w,
      'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
    if (dash) { a['stroke-dasharray'] = dash; }
    const n = this.s('polyline', a);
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
  /** shut-off valve: circle + bar; bar along the line = open, across = closed (as FuelSchematic) */
  private valve(x: number, y: number, r: number, vertical: boolean, open: () => number, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r, fill: K.bg, stroke: K.dead, 'stroke-width': 2.2 });
    const b = this.s('line', { x1: x - r + 3, y1: y, x2: x + r - 3, y2: y, stroke: K.dead, 'stroke-width': 2.8, 'stroke-linecap': 'round' });
    this.ups.push(() => {
      const o = Math.max(0, Math.min(1, open())); const a = (vertical ? 90 : 0) + (1 - o) * 90; const cl = col();
      b.set('transform', `rotate(${a.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})`); b.set('stroke', cl); c.set('stroke', cl);
    });
  }
  /** non-return valve: circle + arrow head in the flow direction */
  private check(x: number, y: number, dir: 1 | -1, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r: 9, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const p = this.s('path', { d: `M${x - 5 * dir},${y - 5} L${x + 4 * dir},${y} L${x - 5 * dir},${y + 5} Z`, fill: K.dead });
    this.ups.push(() => { const k = col(); c.set('stroke', k); p.set('fill', k); });
  }
  private icon(kind: string, x: number, y: number, flip = 1): Node[] {
    const out: Node[] = []; const sw = { fill: 'none', stroke: K.dead, 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' };
    const f = (dx: number): number => x + dx * flip;
    if (kind === 'eng') {          // nacelle: intake lip, fan face, nozzle
      out.push(this.s('path', { d: `M${f(-14)},${y - 9} L${f(8)},${y - 9} L${f(14)},${y - 5} L${f(14)},${y + 5} L${f(8)},${y + 9} L${f(-14)},${y + 9} Z`, ...sw }));
      out.push(this.s('path', { d: `M${f(-8)},${y - 9} L${f(-8)},${y + 9}`, ...sw }));
    } else if (kind === 'pack') {  // air-cycle machine: compressor + turbine on one shaft
      out.push(this.s('path', { d: `M${x - 14},${y - 9} L${x - 3},${y - 4} L${x - 3},${y + 4} L${x - 14},${y + 9} Z M${x + 14},${y - 9} L${x + 3},${y - 4} L${x + 3},${y + 4} L${x + 14},${y + 9} Z M${x - 3},${y} L${x + 3},${y}`, ...sw }));
    } else if (kind === 'fan') {   // recirculation fan
      out.push(this.s('circle', { cx: x, cy: y, r: 9, ...sw, 'stroke-width': 1.8 }));
      let d = ''; for (let i = 0; i < 3; i++) { const a = i * 2 * Math.PI / 3; d += `M${x},${y} q${(4 * Math.cos(a + 0.7)).toFixed(1)},${(4 * Math.sin(a + 0.7)).toFixed(1)} ${(7 * Math.cos(a)).toFixed(1)},${(7 * Math.sin(a)).toFixed(1)} `; }
      out.push(this.s('path', { d, ...sw, 'stroke-width': 1.6 }));
    } else if (kind === 'plug') {  // ground connection
      out.push(this.s('path', { d: `M${x + 12},${y - 7} L${x - 2},${y - 7} L${x - 9},${y} L${x - 2},${y + 7} L${x + 12},${y + 7} Z M${x + 12},${y - 3} L${x + 18},${y - 3} M${x + 12},${y + 3} L${x + 18},${y + 3}`, ...sw }));
    } else if (kind === 'zone') {  // thermometer
      out.push(this.s('path', { d: `M${x - 3},${y + 4} L${x - 3},${y - 10} Q${x},${y - 14} ${x + 3},${y - 10} L${x + 3},${y + 4}`, ...sw, 'stroke-width': 1.8 }));
      out.push(this.s('circle', { cx: x, cy: y + 8, r: 5, ...sw, 'stroke-width': 1.8 }));
    } else if (kind === 'press') { // gauge
      out.push(this.s('path', { d: `M${x - 11},${y + 5} A12,12 0 1 1 ${x + 11},${y + 5}`, ...sw }));
      out.push(this.s('path', { d: `M${x},${y + 1} L${x + 6},${y - 7}`, ...sw }));
    }
    return out;
  }
  private paint(nodes: Node[], c: string): void { for (const n of nodes) { n.set('stroke', c === K.dead ? K.faint : c); } }

  // ======================================================================== drawing (portrait 744)
  private draw(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const lock = (s: Side): boolean => (Math.round(g('FLT' + s)) & 3) !== 0;
    const dc = (s: Side): string => { const p = g('D' + s); return p > P_OVP ? K.amber : (p >= P_MIN ? K.on : (p > 1 ? K.amber : K.dead)); };   // a lockout shows on the valve
    const eng = (s: Side): boolean => on('MD' + s) && g('N' + s) > 45;
    const dl = (): string => dc('L'), dr = (): string => dc('R');
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 10, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });

    // ---------------------------------------------------------------- per side (LH drawn, RH mirrored)
    const side = (s: Side): void => {
      const M = (x: number): number => s === 'L' ? x : 744 - x; const MX = (x: number, w: number): number => s === 'L' ? x : 744 - x - w;
      const out = s === 'L' ? 'end' : 'start', inn = s === 'L' ? 'start' : 'end', dir: 1 | -1 = s === 'L' ? 1 : -1;
      const D = M(236), SX = M(90);
      // engine box
      const ex = MX(24, 132);
      const eb = this.s('rect', { x: ex, y: 50, width: 132, height: 78, rx: 9, fill: K.box, stroke: K.dead, 'stroke-width': 2.2 });
      const ei = this.icon('eng', M(46), 76, dir);
      this.t(M(68), 82, s === 'L' ? 'LH ENGINE' : 'RH ENGINE', 14, K.txt, inn);
      const en = this.t(M(68), 101, '', 12.5, K.dim, inn); const ep = this.t(M(68), 118, '', 11, K.faint, inn, false);
      this.ups.push(() => {
        const n2 = g('N' + s), run = n2 > 45; const c = run ? K.on : (n2 > 5 ? K.pale : K.dead); eb.set('stroke', c); this.paint(ei, c);
        en.text(n2 > 1 ? 'N2 ' + Math.round(n2) + ' %' : 'shut down'); en.set('fill', run ? K.dim : K.faint);
        ep.text(on('ATS' + s) ? 'starting' : (!on('MD' + s) ? 'no bleed' : (on('HP' + s) ? 'HP port' : 'LP port')));
      });
      this.tap('ENG' + s, ex, 50, 132, 78);
      // HP port + HP PRSOV, LP port + non-return valve
      const hpC = (): string => on('HP' + s) && g('N' + s) > 20 ? K.on : K.dead, lpC = (): string => !on('HP' + s) && eng(s) ? K.on : K.dead;
      this.pl([[M(156), 66], [M(187), 66]], hpC); this.pl([[M(205), 66], [D, 66], [D, 110]], hpC);
      this.valve(M(196), 66, 9, false, () => g('HP' + s), () => (Math.round(g('SOVF')) & (s === 'L' ? 4 : 8)) ? K.amber : hpC());
      this.t(M(196), 46, 'HP', 10, K.faint); this.t(M(196), 136, 'LP', 10, K.faint);
      this.pl([[M(156), 110], [M(187), 110]], lpC); this.pl([[M(205), 110], [D, 110]], lpC);
      this.check(M(196), 110, dir, lpC);
      // precooler + main-duct PRSOV (BLEED), duct readout
      const upC = (): string => on('MD' + s) ? dc(s) : K.dead;
      this.pl([[D, 110], [D, 196]], upC); this.pl([[D, 216], [D, 262]], () => dc(s));
      const pc = this.s('rect', { x: D - 12, y: 144, width: 24, height: 32, rx: 4, fill: K.bg, stroke: K.dead, 'stroke-width': 2.2 });
      const pz = this.s('path', { d: `M${D - 8},${150} L${D + 8},${155} L${D - 8},${160} L${D + 8},${165} L${D - 8},${170}`, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 });
      this.ups.push(() => { const c = upC(); pc.set('stroke', c); pz.set('stroke', c); });
      this.t(M(220), 164, 'PRECOOLER', 10, K.faint, out);
      this.valve(D, 206, 10, true, () => g('MD' + s), () => (Math.round(g('SOVF')) & (s === 'L' ? 1 : 2)) || lock(s) ? K.amber : (on('MD' + s) ? dc(s) : K.dead));
      this.t(M(220), 210, 'BLEED', 10, K.faint, out);
      const dp = this.t(M(252), 214, '', 24, K.on, inn), dt = this.t(M(252), 231, '', 11, K.dim, inn, false), df = this.t(M(252), 248, '', 11, K.amber, inn);
      this.ups.push(() => {
        const p = g('D' + s); dp.text(String(Math.max(0, Math.round(p)))); dp.set('fill', p >= 1 ? dc(s) : K.faint);
        dt.text('psig · ' + Math.round(g('T' + s)) + ' °C');
        const f = Math.round(g('FLT' + s)); const w: string[] = [];
        if (f & 1) { w.push('OVPRSS'); } if (f & 2) { w.push('OVHT'); } if (f & 4) { w.push('LEAK'); } if (Math.round(g('SOVF')) & (s === 'L' ? 1 : 2)) { w.push('SOV FAIL'); }
        df.text(w.join(' · '));
      });
      this.tap('PC' + s, MX(176, 92), 140, 92, 42); this.tap('MD' + s, MX(176, 168), 188, 168, 64);
      this.tap('PORT' + s, MX(168, 50), 50, 50, 78);
      // start (ATS) valve back up to the engine
      this.pl([[D, 262], [SX, 262], [SX, 206]], () => dc(s)); this.pl([[SX, 186], [SX, 128]], () => on('ATS' + s) ? dc(s) : K.dead);
      this.valve(SX, 196, 9, true, () => g('ATS' + s), () => on('ATS' + s) ? dc(s) : K.dead);
      this.t(M(76), 200, 'START', 10, K.faint, out);
      this.tap('ST' + s, MX(46, 64), 174, 64, 46);
      // pack valve + pack
      this.pl([[D, s === 'L' ? 262 : 337], [D, 390]], () => dc(s)); this.pl([[D, 410], [D, 420]], () => g('PK' + s) > 0.05 ? K.on : K.dead);
      this.valve(D, 400, 10, true, () => on('PBP' + s) && !on('PF' + s) ? 1 : 0, () => on('PF' + s) ? K.amber : (g('PK' + s) > 0.05 ? K.on : K.dead));
      this.t(M(220), 404, 'PACK VALVE', 10, K.faint, out);
      const px = MX(146, 180);
      const pb = this.s('rect', { x: px, y: 420, width: 180, height: 70, rx: 9, fill: K.box, stroke: K.dead, 'stroke-width': 2.2 });
      const pi = this.icon('pack', px + 28, 446);
      this.t(px + 52, 446, s === 'L' ? 'PACK L' : 'PACK R', 14, K.txt, 'start');
      const p1 = this.t(px + 52, 465, '', 12.5, K.dim, 'start'), p2 = this.t(px + 14, 482, '', 11, K.dim, 'start', false);
      this.ups.push(() => {
        const fl = g('PK' + s), bad = on('PF' + s) || on('PO' + s); const c = bad ? K.amber : (fl > 0.05 ? K.cond : K.dead);
        pb.set('stroke', c); this.paint(pi, c);
        p1.text(bad ? (on('PO' + s) ? 'PACK OVHT' : 'PACK FAIL') : (fl > 0.05 ? (on('ECON') ? 'ECON' : 'HIGH') + ' · ' + Math.round(fl * 100) + ' %' : (on('PBP' + s) ? 'no flow' : 'off')));
        p1.set('fill', bad ? K.amber : K.dim);
        const hx = on('HXF' + s) ? ' · HX FAN FAIL' : (on('HX' + s) ? ' · HX fan on' : '');
        p2.text('CDT ' + Math.round(g('CDT' + s)) + ' °C' + hx); p2.set('fill', on('HXF' + s) ? K.amber : K.dim);
      });
      this.tap('PACK' + s, px, 386, 180, 104);
    };
    side('L'); side('R');
    this.flow('packL', [[236, 264], [236, 388]]); this.flow('packR', [[508, 339], [508, 388]]);
    this.flow('midRdn', [[508, 264], [508, 335]]); this.flow('midRup', [[508, 335], [508, 264]]);

    // ---------------------------------------------------------------- X-BLEED
    this.pl([[236, 262], [361, 262]], dl); this.pl([[383, 262], [508, 262], [508, 337]], dr);
    this.valve(372, 262, 11, false, () => g('XB'), () => (Math.round(g('SOVF')) & 32) ? K.amber : (on('XB') ? K.on : K.dead));
    this.t(372, 244, 'X-BLEED', 11, K.txt);
    const xs = this.t(372, 290, '', 11, K.dim);
    this.ups.push(() => { const f = (Math.round(g('SOVF')) & 32) !== 0; xs.text(f ? 'X-BLEED FAIL' : (on('XB') ? 'OPEN' : 'closed')); xs.set('fill', f ? K.amber : (on('XB') ? K.on : K.faint)); });
    this.tap('XB', 336, 228, 72, 70);
    this.flow('xbLR', [[238, 262], [358, 262]], [[386, 262], [506, 262]]); this.flow('xbRL', [[506, 262], [386, 262]], [[358, 262], [238, 262]]);

    // ---------------------------------------------------------------- APU + load control valve, HP ground air -> RH duct
    const ab = this.s('rect', { x: 300, y: 312, width: 112, height: 50, rx: 9, fill: K.box, stroke: K.dead, 'stroke-width': 2.2 });
    const ai = this.icon('eng', 322, 337);
    this.t(342, 333, 'APU', 14, K.txt, 'start'); const as = this.t(342, 351, '', 11.5, K.dim, 'start', false);
    this.ups.push(() => { const c = on('APU_AV') ? K.on : K.dead; ab.set('stroke', on('APULEAK') ? K.amber : c); this.paint(ai, c); as.text(on('APULEAK') ? 'BLEED LEAK' : (on('APU_AV') ? 'available' : 'off')); as.set('fill', on('APULEAK') ? K.amber : K.dim); });
    this.pl([[412, 337], [443, 337]], () => on('APU_AV') ? K.on : K.dead); this.pl([[461, 337], [508, 337]], () => on('LCV') ? K.on : K.dead);
    this.valve(452, 337, 9, false, () => g('LCV'), () => (Math.round(g('SOVF')) & 16) ? K.amber : (on('LCV') ? K.on : K.dead));
    this.t(452, 321, 'LCV', 10, K.faint);
    this.tap('APU', 296, 308, 176, 58);
    this.flow('apu', [[414, 337], [442, 337]], [[462, 337], [506, 337]]);
    const gi = this.icon('plug', 640, 337);
    this.pl([[508, 337], [630, 337]], () => on('EXT') ? K.on : K.dead);
    this.t(646, 362, 'HP GROUND AIR', 10, K.faint); const gs = this.t(646, 377, '', 11, K.dim, 'middle', false);
    this.ups.push(() => { this.paint(gi, on('EXT') ? K.on : K.dead); gs.text(on('EXT') ? 'cart connected' : 'not connected'); gs.set('fill', on('EXT') ? K.on : K.faint); });
    this.tap('EXT', 596, 318, 112, 66);
    this.flow('ext', [[628, 337], [512, 337]]);

    // ---------------------------------------------------------------- the airplane: our fuselage outline, nose right (r2, the author: "overlay of
    // the plane similar to fuel") - cockpit (RH pack) in the nose, cabin (LH pack + RH excess) back to the aft pressure bulkhead, tail cone
    // + stabiliser; cabin altitude / rate / dP inside the cabin, outflow valves on the skin (positions INFERRED)
    const zoneAir = (z: 'CAB' | 'CKP'): boolean => z === 'CAB' ? g('PKL') > 0.05 || g('PKR') > 0.05 : g('PKR') > 0.05;
    for (const k of ['tail', 'fus'] as (keyof typeof PLAN)[]) {
      this.s('path', { d: sideD(k, k === 'fus' ? 12 : 0), fill: '#1A1D22', stroke: K.boxE, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
    }
    const zf = (keys: (keyof typeof PLAN)[], z: 'CAB' | 'CKP'): void => {
      const n = this.s('path', { d: keys.map(k => sideD(k)).join(' '), fill: K.cond, 'fill-opacity': 0, stroke: 'none' });
      this.ups.push(() => n.set('fill-opacity', zoneAir(z) ? 0.24 : 0));
    };
    zf(['secFwd', 'secCtr', 'secAft'], 'CAB'); zf(['secNose'], 'CKP');
    this.s('path', { d: sideD('glass'), fill: '#0C0F13', stroke: '#30363F', 'stroke-width': 0.8 });
    for (const [py, a, b] of [[570, 1080, 1319], [2050, 1142, 1257]] as [number, number, number][]) {
      this.s('line', { x1: FX(py), y1: FY(a), x2: FX(py), y2: FY(b), stroke: K.pale, 'stroke-opacity': 0.45, 'stroke-width': 1.6, 'stroke-dasharray': '3 3' });
    }
    this.t(FX(2200), FYC + 4, 'APU', 9.5, K.faint);
    // conditioned air: PACK L -> cabin, PACK R -> cockpit, RH excess -> cabin
    this.pl([[236, 490], [236, 575]], () => g('PKL') > 0.05 ? K.cond : K.dead);
    this.pl([[508, 490], [508, 532], [668, 532], [668, 580]], () => g('PKR') > 0.05 ? K.cond : K.dead);
    this.pl([[508, 532], [508, 572]], () => g('PKR') > 0.05 ? K.cond : K.dead, 3, '6 4');
    this.t(516, 558, 'excess', 10, K.faint, 'start');
    this.flow('condL', [[236, 492], [236, 573]]); this.flow('condR', [[508, 492], [508, 532], [668, 532], [668, 578]]);
    this.flow('excess', [[508, 536], [508, 570]]);
    // zone names + temperatures inside the fuselage
    const zt = (z: 'CAB' | 'CKP', x: number, name: string, nsz: number, tsz: number): void => {
      this.t(x, 601, name, nsz, K.txt); const v = this.t(x, 631, '', tsz, K.txt);
      this.ups.push(() => { v.text(Math.round(g('T' + z)) + '°'); v.set('fill', zoneAir(z) ? K.txt : K.dim); });
    };
    zt('CAB', 312, 'CABIN', 12, 26); zt('CKP', 656, 'COCKPIT', 10, 19);
    // pressurisation inside the cabin
    this.t(470, 593, 'CABIN ALT', 9.5, K.faint);
    const ca = this.t(470, 614, '', 18, K.txt), cr = this.t(470, 633, '', 11, K.dim, 'middle', false);
    // outflow valves on the skin
    this.valve(FX(1969), FY(1271), 7, true, () => g('OFA'), () => g('OFA') > 0.02 ? K.pale : K.dead);
    this.valve(585, FY(1319), 7, true, () => g('OFF'), () => g('OFF') > 0.02 ? K.pale : K.dead);
    const oa = this.t(FX(1969) + 13, 668, '', 10.5, K.dim, 'start', false), of = this.t(573, 668, '', 10.5, K.dim, 'end', false);
    this.ups.push(() => {
      const w = on('CWARN'); ca.text((Math.round(g('CABALT') / 10) * 10).toLocaleString('en-US') + ' ft'); ca.set('fill', w ? K.red : K.txt);
      const rt = Math.round(g('RATE') / 10) * 10; cr.text((rt > 0 ? '+' : '') + rt.toLocaleString('en-US') + ' ft/min · ΔP ' + g('DP').toFixed(1) + ' psi');
      oa.text('aft outflow ' + Math.round(g('OFA') * 100) + ' %'); of.text('fwd outflow ' + Math.round(g('OFF') * 100) + ' %');
    });
    // detail rows under the airplane
    const row = (z: 'CAB' | 'CKP', y: number, name: string, fan: string): void => {
      const fi = this.icon('fan', 150, y - 4); this.t(166, y, name, 12, K.txt, 'start');
      const d = this.t(268, y, '', 11.5, K.dim, 'start', false);
      this.ups.push(() => {
        const bit = z === 'CKP' ? 1 : 2, fail = (Math.round(g('RECF')) & bit) !== 0, run = !fail && on('RECPB') && on('RECRUN');
        d.text((on('MAN' + z) ? 'MAN temperature' : 'selected ' + Math.round(g('S' + z)) + ' °C · AUTO') + ' · supply air ' + Math.round(g('SUP' + z)) + ' °C · ' + fan + (fail ? 'FAIL' : (run ? (on('RECFAST') ? 'high' : 'low') : 'off')));
        d.set('fill', fail ? K.amber : K.dim); this.paint(fi, fail ? K.amber : (run ? K.cond : K.dead));
      });
    };
    row('CAB', 694, 'CABIN', 'aft rec fan '); row('CKP', 714, 'COCKPIT', 'fwd rec fan ');
    const pi2 = this.icon('press', 150, 734); this.paint(pi2, K.pale);
    this.t(166, 736, 'PRESSURISATION', 12, K.txt, 'start'); const pm = this.t(268, 736, '', 11.5, K.dim, 'start', false);
    this.ups.push(() => {
      const ph = Math.round(g('PH')), ed = Math.round(g('ELEVD'));
      pm.text((PHASE[ph] || '-') + ' · LDG ELEV ' + (ed === 1 ? Math.round(g('ELEV')).toLocaleString('en-US') + ' ft' : '----')); pm.set('fill', ph >= 5 ? K.amber : K.dim);
    });
    // taps: zones (inside + their row), pressurisation (cabin altitude block, outflow labels, its row)
    this.tap('CAB', Math.round(FX(2050)), 572, Math.round(400 - FX(2050)), 80); this.tap('CAB', 136, 680, 584, 20);
    this.tap('CKP', 612, 572, 106, 80); this.tap('CKP', 136, 702, 584, 20);
    this.tap('PRESS', 400, 572, 210, 80); this.tap('PRESS', 136, 722, 584, 22);


    // legend
    let lx = 16; const ly = ASC_H - 12;
    for (const [c, s] of [[K.on, 'bleed air (pressure)'], [K.cond, 'conditioned air'], [K.amber, 'fault / out of limits'], [K.dead, 'no pressure / flow']] as [string, string][]) {
      this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: c }); this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false);
      lx += 44 + s.length * 6.3 + 14;
    }
  }

  // ======================================================================== state + update (5 Hz)
  private update(): void {
    const S = this.st, n = this.num, oh = (k: keyof typeof OHX): number => n(OHX[k]);
    S.NL = n('TURB ENG N2:1', 'percent'); S.NR = n('TURB ENG N2:2', 'percent');
    S.HPL = n(AIR.HP_L); S.HPR = n(AIR.HP_R); S.MDL = n(AIR.BLEED_L); S.MDR = n(AIR.BLEED_R);
    S.DL = n(AIR.DUCT_L); S.DR = n(AIR.DUCT_R); S.TL = n(AIR.DUCT_T_L); S.TR = n(AIR.DUCT_T_R);
    S.FLTL = n(AIR.BLEED_FAULT_L); S.FLTR = n(AIR.BLEED_FAULT_R); S.SOVF = n(AIR.SOV_FAIL);
    S.ATSL = n(ENG.ATS_L); S.ATSR = n(ENG.ATS_R);
    S.XB = n(AIR.XBLEED); S.LCV = n(AIR.APU_LCV); S.APU_AV = n(APU.AVAIL); S.APULEAK = n(AIR.APU_LEAK); S.EXT = n(AIR.EXT_AIR);
    S.PKL = n(AIR.PACK_L); S.PKR = n(AIR.PACK_R); S.PBPL = oh('PACK_LH'); S.PBPR = oh('PACK_RH'); S.ECON = oh('FLOW_MODE');
    S.PFL = n(AIR.PACK_FAIL_L); S.PFR = n(AIR.PACK_FAIL_R); S.POL = n(AIR.PACK_OVHT_L); S.POR = n(AIR.PACK_OVHT_R);
    S.CDTL = n(AIR.CDT_L); S.CDTR = n(AIR.CDT_R); S.HXL = n(AIR.HX_FAN_L); S.HXR = n(AIR.HX_FAN_R); S.HXFL = n(AIR.HX_FAN_FAIL_L); S.HXFR = n(AIR.HX_FAN_FAIL_R);
    S.TCAB = n(AIR.T_CAB); S.TCKP = n(AIR.T_CKP); S.SCAB = n(AIR.T_CAB_SEL); S.SCKP = n(AIR.T_CKP_SEL);
    S.SUPCAB = n(AIR.SUPPLY_CAB); S.SUPCKP = n(AIR.SUPPLY_CKP); S.MANCAB = oh('TEMP_CABIN_MAN'); S.MANCKP = oh('TEMP_COCKPIT_MAN');
    S.RECF = n(AIR.REC_FAN_FAIL); S.RECRUN = n(AIR.FAN_REC); S.RECFAST = n(AIR.REC_FAST); S.RECPB = oh('FAN_RECIRC');
    S.CABALT = n(AIR.CAB_ALT); S.RATE = n(AIR.CAB_RATE); S.DP = n(AIR.DP); S.ELEV = n(AIR.LAND_ELEV); S.ELEVD = n(AIR.ELEV_DISP);
    S.PH = n(AIR.CPCS_PHASE); S.OFF = n(AIR.OUTFLOW_FWD); S.OFA = n(AIR.OUTFLOW_AFT); S.CWARN = n(AIR.CAB_WARN);
    for (const u of this.ups) { u(); }
    // flows: engine ports -> duct, X-BLEED from the side that has air to the side that uses it, APU / cart into the RH duct, starts, packs
    const engL = S.MDL > 0.5 && S.NL > 45, engR = S.MDR > 0.5 && S.NR > 45, apu = S.LCV > 0.5, ext = S.EXT > 0.5;
    const pkL = S.PKL > 0.05, pkR = S.PKR > 0.05, stL = S.ATSL > 0.5 && S.DL > 5, stR = S.ATSR > 0.5 && S.DR > 5, xb = S.XB > 0.5;
    this.show('hpL', engL && S.HPL > 0.5); this.show('lpL', engL && S.HPL < 0.5); this.show('topL', engL);
    this.show('hpR', engR && S.HPR > 0.5); this.show('lpR', engR && S.HPR < 0.5); this.show('topR', engR);
    const leftSup = engL, rightSup = engR || apu || ext;
    const lr = xb && leftSup && !rightSup && (pkR || stR), rl = xb && rightSup && !leftSup && (pkL || stL);
    this.show('xbLR', lr); this.show('xbRL', rl);
    this.show('apu', apu); this.show('ext', ext);
    this.show('midRdn', (engR || lr) && pkR); this.show('midRup', (apu || ext) && !engR && (rl || stR));
    this.show('stL', stL); this.show('stR', stR);
    this.show('packL', pkL); this.show('packR', pkR); this.show('condL', pkL); this.show('condR', pkR); this.show('excess', pkR);
    if (this.sel) { this.updCard(); }
    if (this.cbSheet) { for (const u of this.cbUpd) { u(); } }
  }

  // ======================================================================== info card
  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', x - 5); this.selBox.set('y', y - 5); this.selBox.set('width', w + 10); this.selBox.set('height', h + 10); this.selBox.set('visibility', 'visible');
    const c = CARD[id.replace(/[LR]$/, '')] || CARD[id]; if (!c) { return; }
    const sd = id.endsWith('L') && id !== 'APU' ? 'LH ' : (id.endsWith('R') && id !== 'XB' ? 'RH ' : '');
    this.cardT.textContent = (c.side ? sd : '') + c.t; this.cardL.textContent = c.l; this.cardB.style.display = 'block'; this.updCard();
  }
  private updCard(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const id = this.sel, s = id.slice(-1);
    const flt = (x: string): string => { const f = Math.round(g('FLT' + x)); return (f & 1 ? ' · OVPRSS LOCKOUT' : '') + (f & 2 ? ' · OVHT LOCKOUT' : '') + (f & 4 ? ' · LEAK' : ''); };
    let out = '';
    switch (id.replace(/[LR]$/, '')) {
      case 'ENG': out = g('N' + s) > 1 ? 'N2 ' + Math.round(g('N' + s)) + ' % · ' + (!on('MD' + s) ? 'bleed valve closed' : (on('HP' + s) ? 'feeding from the HP port' : 'feeding from the LP port')) : 'Shut down'; break;
      case 'PORT': out = on('HP' + s) ? 'HP PRSOV open - HP port feeding' : (on('MD' + s) && g('N' + s) > 45 ? 'HP PRSOV closed - LP port feeding' : 'No bleed from this engine'); break;
      case 'PC': out = Math.round(g('T' + s)) + ' °C downstream' + flt(s); break;
      case 'MD': out = (on('MD' + s) ? 'Open' : 'Closed') + ' · ' + Math.round(g('D' + s)) + ' psig · ' + Math.round(g('T' + s)) + ' °C' + flt(s); break;
      case 'ST': out = on('ATS' + s) ? 'Open - starter turning (' + Math.round(g('D' + s)) + ' psig)' : 'Closed'; break;
      case 'PACK': out = (on('PO' + s) ? 'PACK OVHT · valve closed' : (on('PF' + s) ? 'PACK FAIL · valve closed' : '')) + (on('PF' + s) || on('PO' + s) ? '' : g('PK' + s) > 0.05 ? Math.round(g('PK' + s) * 100) + ' % flow (' + (on('ECON') ? 'ECONOMY' : 'HIGH') + ')' : (on('PBP' + s) ? 'Valve open, no flow (duct pressure)' : 'PACK pb off')) + ' · CDT ' + Math.round(g('CDT' + s)) + ' °C'; break;
      default: break;
    }
    if (!out) {
      const m: Record<string, () => string> = {
        XB: () => (Math.round(g('SOVF')) & 32) ? 'X-BLEED FAIL (not where commanded)' : (on('XB') ? 'Open - LH and RH ducts joined' : 'Closed'),
        APU: () => on('APULEAK') ? 'APU BLEED LEAK' : (on('LCV') ? 'LCV open - APU air into the RH duct' : (on('APU_AV') ? 'APU available, LCV closed' : 'APU not available')),
        EXT: () => on('EXT') ? 'HP cart connected - feeding the RH duct' : 'Not connected',
        CAB: () => `${Math.round(g('TCAB'))} °C · selected ${Math.round(g('SCAB'))} °C` + (on('MANCAB') ? ' · MAN' : ' · AUTO') + ` · supply ${Math.round(g('SUPCAB'))} °C`,
        CKP: () => `${Math.round(g('TCKP'))} °C · selected ${Math.round(g('SCKP'))} °C` + (on('MANCKP') ? ' · MAN' : ' · AUTO') + ` · supply ${Math.round(g('SUPCKP'))} °C`,
        PRESS: () => (PHASE[Math.round(g('PH'))] || '-') + ` · cabin ${(Math.round(g('CABALT') / 10) * 10).toLocaleString('en-US')} ft · ΔP ${g('DP').toFixed(1)} psi`,
      };
      const f = m[id]; out = f ? f() : '';
    }
    if (this.cardS.textContent !== out) { this.cardS.textContent = out; }
  }

  // ======================================================================== air breakers
  private openCb(): void {
    if (this.cbSheet) { this.cbSheet.remove(); }
    const sh = el('div', 'esc-cbs', this.cardEl.parentElement as HTMLElement); this.cbSheet = sh; this.cbUpd = [];
    const cbs = AIR_CBS.map(id => CBS.find(b => b.id === id)).filter(b => !!b) as typeof CBS;
    const head = el('div', 'esc-cbh', sh); const ht = el('div', 'esc-cbht', head);
    el('div', 'esc-cbt', ht, 'BLEED, AIR & PRESSURISATION BREAKERS');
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

/** info cards (our words; BleedLogic / EcsLogic / CpcsLogic headers, sys/ref/ecs_airpath.md). side: prefix LH / RH */
const CARD: Record<string, { t: string; l: string; side?: boolean }> = {
  ENG: { t: 'ENGINE BLEED', side: true, l: 'Each engine gives bleed air from two compressor ports: HP at low power, LP at higher power. The FADEC picks the port; the crew only has the BLEED pb.' },
  PORT: { t: 'HP / LP PORTS', side: true, l: 'The HP PRSOV feeds the duct at low power. It closes when T3 reaches about 315 °C or the LP port alone holds the pressure, and the LP non-return valve takes over.' },
  PC: { t: 'PRECOOLER', side: true, l: 'Cools the bleed air before the main duct. Above 265 °C downstream (OVHT) the bleed and HP valves and that side\'s pack valve close and lock out.' },
  MD: { t: 'BLEED VALVE (MD PRSOV)', side: true, l: 'Regulates the duct to 32 psig. OVHT (265 °C) or OVPRSS (41 psig) closes it with a lockout: cycle the BLEED pb once the fault is gone, then the PACK pb. The engine FIRE push closes it too.' },
  ST: { t: 'START VALVE', side: true, l: 'The FADEC opens the starter valve for a start or dry motoring. Air comes from this duct, the APU, an HP cart or the other side through the X-BLEED.' },
  XB: { t: 'X-BLEED VALVE', l: 'Joins the LH and RH ducts. Motor valve on DC BUS 2, automatic changeover to ESS. The FADEC opens it for a start when that side has no air of its own.' },
  APU: { t: 'APU BLEED', l: 'The load control valve opens only with APU BLEED in, the APU available and both engine BLEED pbs out. About 38 psig into the RH duct; the LH side through the X-BLEED.' },
  EXT: { t: 'HP GROUND AIR', l: 'An HP ground cart at the external air connection feeds the RH duct - starts without the APU.' },
  PACK: { t: 'PACK', side: true, l: 'The pack valve opens with the PACK pb in and needs about 12 psig in the duct. FLOW MODE ECONOMY = 75 % flow. LH pack -> cabin, RH pack -> cockpit (excess to the cabin). Below 120 KCAS a heat-exchanger fan cools it.' },
  CAB: { t: 'CABIN', l: 'AUTO: the cabin controller holds the selected temperature (18-30 °C, attendant +-5 °C) with the LH pack\'s temperature valve. MAN drives the valve directly. Supply air is limited to 80 °C.' },
  CKP: { t: 'COCKPIT', l: 'AUTO: the cockpit controller holds the selected temperature with the RH pack\'s temperature valve. MAN drives the valve directly. Supply air is limited to 80 °C.' },
  PRESS: { t: 'PRESSURISATION', l: 'The controller schedules the cabin altitude from LDG ELEV and the aircraft altitude and drives the aft outflow valve (the forward one in MAN). Cabin altitude above about 9,500 ft warns (CAB ALT).' },
};
