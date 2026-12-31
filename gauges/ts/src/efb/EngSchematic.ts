// v1.93m (2026-11-18, the author: "Deploy"): APU cut-away r2 after the maker's 36-150 brochure cut-away (concept reference only, own drawing).
// v1.93L (2026-11-18, the author: "Deploy"): engine cut-away r2 after the FCOM PW306 sectional view (concept reference only, own drawing).
// DO328JET EFB - 328 Systems > ENG and APU: live engine and APU cut-away schematics (v1.93k, 2026-11-18; design r1 approved: "for now you
// can deploy" - the author may send a more detailed engine cut-away as reference later; the start panel / APU panel stay below the pages).
// ENG: both PW306B engines as side-view cut-aways (inlet left): fan + LP turbine on the LP spool (N1), compressor + HP turbine on the HP
// spool (N2), combustor with flame and igniters, bypass / exhaust chevrons, accessory gearbox (starter-generator, alternator, fuel pump)
// with the start air (ATS valve) and the fuel feed (fuel SOV); readouts N1 / N2 / ITT / oil / fuel flow / thrust lever (same reads and
// limits as the MFD ENGINE page, EnginePage.ts).  Stage counts are drawn generic, not a copy of the real engine.
// APU: GTCP36-150 cut-away (compressor, combustor, turbine, gearbox + starter-generator), fuel SOV, bleed load control valve, start
// sequence bar (light-off 10 %, starter off 50 %, READY 94.5 %), RPM / EGT / state / fault cause (ApuLogic.ts).
// Same conventions as the other schematics (SVG presentation attributes only, HTML overlays: chevrons, taps, card, breaker sheet).
import { engAdjust } from '../shared/EngVar';
import { GEN, LINE } from '../shared/ElecTopology';
import { AIR, APU, ENG, FIRE } from '../shared/LVars';
import { CBS } from '../shared/OhGen';
import { ffUnit, fromLb, isKg } from '../shared/Units';
import { el, onTap, onTapStop } from './ui';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
type Pt = [number, number];
const NS = 'http://www.w3.org/2000/svg';
const K = {
  on: '#34C759', air: '#40B8F5', flame: '#FF7A1A', spark: '#FFE14D', dead: '#454B54', amber: '#FFB000', red: '#FF453A', txt: '#E8EAED',
  dim: '#9AA0A6', faint: '#5F6670', bg: '#14161A', box: '#1E2228', boxE: '#3A404A', shell: '#22262D', panel: '#191C21', pale: '#C9CDD2',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';

class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}
interface Card { t: string; l: string }

/** shared schematic plumbing: SVG + overlay, helpers, info card, breaker sheet (as the other schematic pages) */
abstract class Sch {
  protected svg: SVGSVGElement; protected flowL: HTMLElement; protected wrap: HTMLElement; protected cardEl: HTMLElement;
  protected ups: (() => void)[] = []; protected flows: Record<string, HTMLElement> = {};
  protected st: Record<string, number> = {};
  protected sel = ''; protected selBox!: Node;
  private cardT: HTMLElement; private cardS: HTMLElement; private cardL: HTMLElement; private cardB: HTMLElement;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];

  constructor(page: HTMLElement, upd: (() => void)[], protected num: Num, protected setL: SetL, private H: number,
    private cards: Record<string, Card>, private cbIds: string[], private cbTitle: string, hint: [string, string, string]) {
    const root = el('div', 'esc', page);
    this.wrap = el('div', 'esc-wrap', root); this.wrap.style.height = H + 'px';
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(H)); this.svg.setAttribute('viewBox', `0 0 744 ${H}`);
    this.wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', this.wrap); this.flowL.style.height = H + 'px';
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 10, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });
    this.draw();
    this.cardEl = el('div', 'esc-card', root);
    this.cardT = el('div', 'esc-ct', this.cardEl, hint[0]); this.cardS = el('div', 'esc-cs', this.cardEl, ''); this.cardL = el('div', 'esc-cl', this.cardEl, hint[1]);
    this.cardB = el('div', 'esc-cb', this.cardEl, hint[2]); this.cardB.style.display = 'none';
    onTap(this.cardB, () => this.openCb());
    upd.push(() => { this.read(); for (const u of this.ups) { u(); } this.flowsNow(); if (this.sel) { this.updCard(); } if (this.cbSheet) { for (const u of this.cbUpd) { u(); } } });
  }
  protected abstract draw(): void;
  protected abstract read(): void;
  protected abstract flowsNow(): void;
  protected abstract live(id: string): string;

  protected g(k: string): number { return this.st[k] || 0; }
  protected on(k: string): boolean { return (this.st[k] || 0) > 0.5; }
  protected s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  protected t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true): Node {
    const n = this.s('text', { x, y, 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR });
    n.e.textContent = s; return n;
  }
  protected pl(pts: Pt[], col: () => string, w = 4): void {
    const n = this.s('polyline', { points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none', stroke: K.dead, 'stroke-width': w,
      'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    this.ups.push(() => n.set('stroke', col()));
  }
  protected flow(id: string, ...paths: Pt[][]): void {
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
  protected show(id: string, on: boolean): void { const g = this.flows[id]; if (g) { const v = on ? 'block' : 'none'; if (g.style.display !== v) { g.style.display = v; } } }
  protected tap(id: string, x: number, y: number, w: number, h: number): void {
    const d = el('div', 'esc-hit', this.wrap);
    d.style.left = x.toFixed(0) + 'px'; d.style.top = y.toFixed(0) + 'px'; d.style.width = w.toFixed(0) + 'px'; d.style.height = h.toFixed(0) + 'px';
    onTap(d, () => this.select(id, x, y, w, h));
  }
  protected valve(x: number, y: number, r: number, vertical: boolean, open: () => number, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const b = this.s('line', { x1: x - r + 2.5, y1: y, x2: x + r - 2.5, y2: y, stroke: K.dead, 'stroke-width': 2.4, 'stroke-linecap': 'round' });
    this.ups.push(() => {
      const o = Math.max(0, Math.min(1, open())); const a = (vertical ? 90 : 0) + (1 - o) * 90; const cl = col();
      b.set('transform', `rotate(${a.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})`); b.set('stroke', cl); c.set('stroke', cl);
    });
  }
  /** small labelled machine on a gearbox: circle + caption inside */
  protected acc(x: number, y: number, cap: string, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r: 12, fill: K.bg, stroke: K.dead, 'stroke-width': 2 }); const tx = this.t(x, y + 3.5, cap, 8.5, K.faint);
    this.ups.push(() => { const k = col(); c.set('stroke', k); tx.set('fill', k === K.dead ? K.faint : k); });
  }
  /** horizontal bar under a readout: fill fraction + colour */
  protected bar(x: number, y: number, w: number, frac: () => number, col: () => string, marks: number[] = []): void {
    this.s('rect', { x, y, width: w, height: 6, rx: 3, fill: '#0E1116' });
    const f = this.s('rect', { x, y, width: 0, height: 6, rx: 3, fill: K.on });
    for (const m of marks) { this.s('line', { x1: x + w * m, y1: y - 3, x2: x + w * m, y2: y + 9, stroke: K.red, 'stroke-width': 1.6 }); }
    this.ups.push(() => { f.set('width', (w * Math.max(0, Math.min(1, frac()))).toFixed(1)); f.set('fill', col()); });
  }
  protected legend(items: [string, string][]): void {
    let lx = 16; const ly = this.H - 12;
    for (const [c, s] of items) { this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: c }); this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false); lx += 42 + s.length * 6.2 + 12; }
  }

  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', x - 5); this.selBox.set('y', y - 5); this.selBox.set('width', w + 10); this.selBox.set('height', h + 10); this.selBox.set('visibility', 'visible');
    const base = id.replace(/[12]$/, ''); const c = this.cards[base]; if (!c) { return; }
    const sd = /1$/.test(id) ? 'LH ' : (/2$/.test(id) ? 'RH ' : '');
    this.cardT.textContent = sd + c.t; this.cardL.textContent = c.l; this.cardB.style.display = this.cbIds.length ? 'block' : 'none'; this.updCard();
  }
  private updCard(): void { const out = this.live(this.sel); if (this.cardS.textContent !== out) { this.cardS.textContent = out; } }
  private openCb(): void {
    if (this.cbSheet) { this.cbSheet.remove(); }
    const sh = el('div', 'esc-cbs', this.cardEl.parentElement as HTMLElement); this.cbSheet = sh; this.cbUpd = [];
    const cbs = this.cbIds.map(id => CBS.find(b => b.id === id)).filter(b => !!b) as typeof CBS;
    const head = el('div', 'esc-cbh', sh); const ht = el('div', 'esc-cbht', head);
    el('div', 'esc-cbt', ht, this.cbTitle);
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

// ==================================================================================================================== ENGINES
const PH = 268, OY = [8, 8 + PH + 12];
export const ENG_H = OY[1] + PH + 34;
const START_TXT = ['', 'CRANKING · start valve open', 'LIGHT-UP · fuel + ignition', 'VENT · dry motoring'];

export class EngSchematic extends Sch {
  constructor(page: HTMLElement, upd: (() => void)[], num: Num, setL: SetL) {
    super(page, upd, num, setL, ENG_H, ENG_CARD, ['D15', 'D8', 'D24', 'D28', 'D19', 'D18', 'D20', 'D21', 'D17', 'D16', 'D23', 'C16', 'C23', 'D14', 'D25'],
      'ENGINE, FADEC, START & IGNITION BREAKERS', ['Tap any part of an engine', 'Fan, core, combustor, gearbox, start air, fuel and the readouts show what they do and their live state.', 'Engine breakers ›']);
  }
  protected draw(): void {
    for (const n of [1, 2]) { this.engine(n, OY[n - 1]); }
    this.legend([[K.on, 'turning / open'], [K.flame, 'combustion'], [K.air, 'airflow'], [K.amber, 'out of limits'], [K.dead, 'stopped / closed']]);
  }
  private engine(n: number, oy: number): void {
    const g = (k: string): number => this.g(k + n), on = (k: string): boolean => this.on(k + n);
    const C = oy + 112;
    const spool = (k: 'N1' | 'N2'): string => { const v = g(k); return v > 50 || (k === 'N1' && v > 18) ? K.on : (v > 3 ? K.pale : K.dead); };
    const fr = this.s('rect', { x: 8, y: oy, width: 728, height: PH, rx: 12, fill: K.panel, stroke: K.boxE, 'stroke-width': 2 });
    this.t(24, oy + 26, n === 1 ? 'LH ENGINE' : 'RH ENGINE', 15, K.txt, 'start');
    const stT = this.t(118, oy + 26, '', 12.5, K.dim, 'start');
    const fireT = this.t(482, oy + 26, '', 13, K.red, 'end');
    this.ups.push(() => {
      const st = Math.round(g('ST')), n2 = g('N2'), fire = on('FIRE');
      stT.text(st > 0 ? START_TXT[st] || '' : (on('STALL') ? 'COMPRESSOR STALL' : (n2 > 50 ? 'RUNNING · thrust lever ' + Math.round(g('TLA')) + ' %' : (n2 > 1 ? 'spooling down' : 'shut down'))));
      stT.set('fill', on('STALL') ? K.amber : (st > 0 ? K.air : (n2 > 50 ? K.on : K.faint)));
      fireT.text(fire ? 'FIRE' : ''); fr.set('stroke', fire ? K.red : K.boxE);
    });
    // ---------------------------------------------------------------- r2 (the author sent the FCOM sectional view of the PW306 - concept reference
    // only, own drawing, nothing traced): long-duct mixed-flow nacelle, single-stage fan, VIGV + 4 axial + centrifugal HP compressor with
    // diffuser tubes, annular combustor with two spark igniters, 2 HP + 3 LP turbine stages, lobed exhaust mixer + common nozzle, tail cone,
    // accessory gearbox under the front of the engine on a tower shaft.
    for (const d of [1, -1]) {
      const y = (r: number): number => C - d * r;
      // nacelle: fan case + bypass duct all the way to the common nozzle
      this.s('path', { d: `M36,${y(50)} Q38,${y(62)} 54,${y(62)} L380,${y(62)} Q440,${y(60)} 488,${y(46)} L488,${y(42)} Q440,${y(52)} 380,${y(54)} L58,${y(54)} Q46,${y(54)} 36,${y(50)} Z`,
        fill: K.shell, stroke: K.boxE, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
      // core casing: splitter, bulge round the combustor, lobed mixer trailing edge
      const lobes = [[388, 29], [395, 35], [403, 27], [410, 32], [418, 24], [424, 28], [430, 21]].map(([x, r]) => `L${x},${y(r)}`).join(' ');
      this.s('path', { d: `M104,${y(28)} L116,${y(33)} L226,${y(33)} Q234,${y(41)} 248,${y(41)} L292,${y(41)} Q302,${y(41)} 306,${y(35)} L380,${y(35)} ${lobes} L430,${y(19)} L380,${y(30)} L304,${y(30)} Q300,${y(37)} 292,${y(37)} L248,${y(37)} Q238,${y(37)} 230,${y(29)} L118,${y(29)} Z`,
        fill: K.shell, stroke: K.boxE, 'stroke-width': 1.2, 'stroke-linejoin': 'round' });
    }
    // fan + spinner + LP shaft (N1)
    const fan = this.s('path', { d: `M84,${C - 16} L84,${C - 52} M84,${C + 16} L84,${C + 52}`, fill: 'none', stroke: K.dead, 'stroke-width': 5, 'stroke-linecap': 'round' });
    const spn = this.s('path', { d: `M58,${C} Q66,${C - 14} 86,${C - 16} L86,${C + 16} Q66,${C + 14} 58,${C} Z`, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const lps = this.s('line', { x1: 86, y1: C, x2: 358, y2: C, stroke: K.dead, 'stroke-width': 3 });
    // HP spool (N2): drum, VIGV, 4 axial stages, centrifugal impeller, diffuser tubes, 2 HP turbine stages, tower shaft
    const hp: Node[] = [];
    hp.push(this.s('path', { d: `M120,${C - 6} L314,${C - 6} M120,${C + 6} L314,${C + 6}`, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 }));
    hp.push(this.s('path', { d: `M110,${C - 27} L116,${C - 18} M110,${C + 27} L116,${C + 18}`, fill: 'none', stroke: K.dead, 'stroke-width': 2.2, 'stroke-linecap': 'round' }));
    [124, 138, 152, 166].forEach((x, i) => {
      const tip = 26 - i * 1.6, hub = 7 + i;
      hp.push(this.s('path', { d: `M${x},${C - hub} L${x},${C - tip} M${x},${C + hub} L${x},${C + tip}`, fill: 'none', stroke: K.dead, 'stroke-width': 2.4 }));
    });
    hp.push(this.s('path', { d: `M176,${C - 8} Q190,${C - 10} 198,${C - 28} M176,${C + 8} Q190,${C + 10} 198,${C + 28}`, fill: 'none', stroke: K.dead, 'stroke-width': 3 }));
    hp.push(this.s('path', { d: `M198,${C - 28} Q214,${C - 37} 232,${C - 29} M198,${C + 28} Q214,${C + 37} 232,${C + 29}`, fill: 'none', stroke: K.dead, 'stroke-width': 2.2 }));
    for (const x of [302, 312]) { hp.push(this.s('path', { d: `M${x},${C - 7} L${x},${C - 25} M${x},${C + 7} L${x},${C + 25}`, fill: 'none', stroke: K.dead, 'stroke-width': 2.4 })); }
    // LP turbine (N1): 3 stages growing aft
    const lp: Node[] = [];
    [328, 342, 356].forEach((x, i) => { lp.push(this.s('path', { d: `M${x},${C - 8} L${x},${C - 25 - i} M${x},${C + 8} L${x},${C + 25 + i}`, fill: 'none', stroke: K.dead, 'stroke-width': 2.4 })); });
    this.ups.push(() => {
      const c1 = spool('N1'), c2 = spool('N2');
      fan.set('stroke', c1); spn.set('stroke', c1); lps.set('stroke', c1); for (const x of lp) { x.set('stroke', c1); } for (const x of hp) { x.set('stroke', c2); }
    });
    // annular combustor (outboard, fed by the diffuser tubes) + flame + spark igniters (IG1 top, IG2 bottom)
    const flames: Node[] = [];
    for (const d of [1, -1]) {
      const y0 = d > 0 ? C - 36 : C + 19;
      this.s('rect', { x: 234, y: y0, width: 58, height: 17, rx: 7, fill: K.bg, stroke: K.boxE, 'stroke-width': 1.6 });
      flames.push(this.s('path', { d: `M240,${y0 + 8.5} Q252,${y0 + 2} 264,${y0 + 6} Q276,${y0 + 8.5} 288,${y0 + 8.5} Q276,${y0 + 11} 264,${y0 + 11} Q252,${y0 + 15} 240,${y0 + 8.5} Z`, fill: K.flame, 'fill-opacity': 0 }));
    }
    for (const [d, bit] of [[1, 1], [-1, 2]] as [number, number][]) {
      const sy = C - d * 44, s = this.s('path', { d: `M238,${sy - 5 * d} L243,${sy} L240,${sy + d} L245,${sy + 6 * d}`, fill: 'none', stroke: K.dead, 'stroke-width': 2, 'stroke-linejoin': 'round' });
      this.ups.push(() => s.set('stroke', (Math.round(g('IGN')) & bit) ? K.spark : K.dead));
    }
    this.ups.push(() => { for (const f of flames) { f.set('fill-opacity', on('COMB') ? 0.9 : 0); } });
    // tail cone
    this.s('path', { d: `M358,${C - 15} Q404,${C - 14} 458,${C} Q404,${C + 14} 358,${C + 15} Z`, fill: K.bg, stroke: K.boxE, 'stroke-width': 1.4 });
    for (const [x, s] of [[84, 'FAN'], [150, 'COMPRESSOR'], [263, 'COMBUSTOR'], [330, 'TURBINES'], [410, 'MIXER']] as [number, string][]) { this.t(x, C - 68, s, 8.5, K.faint); }
    // ---------------------------------------------------------------- accessory gearbox under the front, tower shaft from the HP spool
    const gy = C + 85;
    this.pl([[128, C + 8], [150, gy - 16]], () => spool('N2'), 3);
    this.s('rect', { x: 100, y: gy - 16, width: 192, height: 32, rx: 8, fill: K.box, stroke: K.boxE, 'stroke-width': 1.6 });
    this.acc(134, gy, 'SG', () => on('ATS') ? K.air : (on('GEN') ? K.on : K.dead));
    this.acc(176, gy, 'ALT', () => on('ALT') ? K.on : K.dead);
    this.acc(262, gy, 'FP', () => g('FF') > 5 ? K.on : (g('N2') > 3 ? K.pale : K.dead));
    this.t(219, gy + 4, 'GEARBOX', 9, K.faint);
    // start air -> ATS valve -> starter-generator
    this.pl([[26, gy], [62, gy]], () => g('SP') >= 7 ? K.air : K.dead, 3); this.pl([[78, gy], [121, gy]], () => on('ATS') ? K.air : K.dead, 3);
    this.valve(70, gy, 8, false, () => g('ATS'), () => on('ATS') ? K.air : K.dead);
    const sa = this.t(26, gy - 10, '', 9.5, K.faint, 'start', false);
    this.ups.push(() => sa.text('START AIR ' + Math.round(g('SP')) + ' psig'));
    this.tap('START' + n, 22, gy - 24, 112, 40);
    // fuel -> SOV -> fuel pump -> combustor
    const fy = C + 132;
    const fc = (): string => g('FF') > 5 ? K.on : (on('SOV') ? K.pale : K.dead);
    this.pl([[26, fy], [62, fy]], () => on('SOV') || g('FF') > 5 ? K.pale : K.dead, 3); this.pl([[78, fy], [262, fy], [262, gy + 12]], fc, 3); this.pl([[262, gy - 12], [262, C + 37]], fc, 3);
    this.valve(70, fy, 8, false, () => g('SOV'), () => on('SOV') ? (g('FF') > 5 ? K.on : K.pale) : K.dead);
    this.t(26, fy - 10, 'FUEL SOV', 9.5, K.faint, 'start', false);
    const ffT = this.t(272, fy - 4, '', 11.5, K.dim, 'start');
    this.ups.push(() => { const kg = this.on('KG'); ffT.text(Math.round(fromLb(g('FF'), kg) / 5) * 5 + ' ' + ffUnit(kg).toLowerCase()); });
    this.tap('FUEL' + n, 22, fy - 22, 330, 36);
    // flows: bypass to the mixer, mixed exhaust, start air, fuel - bypass / exhaust chevrons ride on thin blue airflow lines
    const airC = (): string => g('N1') > 8 ? K.air : 'none';
    for (const d of [1, -1]) {
      this.pl([[96, C - d * 44], [380, C - d * 44], [430, C - d * 37]], airC, 3);
      this.pl([[436, C - d * 25], [488, C - d * 22]], () => on('COMB') || g('N1') > 8 ? K.air : 'none', 3);
    }
    this.flow('byp' + n, [[96, C - 44], [380, C - 44], [430, C - 37]], [[96, C + 44], [380, C + 44], [430, C + 37]]);
    this.flow('exh' + n, [[436, C - 25], [488, C - 22]], [[436, C + 25], [488, C + 22]]);
    this.flow('sta' + n, [[28, gy], [61, gy]], [[79, gy], [120, gy]]);
    this.flow('fuel' + n, [[28, fy], [61, fy]], [[79, fy], [262, fy], [262, gy + 13]], [[262, gy - 13], [262, C + 39]]);
    // taps on the engine
    this.tap('FAN' + n, 52, C - 64, 50, 128); this.tap('CORE' + n, 106, C - 40, 126, 80); this.tap('COMB' + n, 232, C - 48, 64, 96);
    this.tap('TURB' + n, 296, C - 40, 66, 80); this.tap('MIX' + n, 368, C - 62, 124, 124); this.tap('AGB' + n, 100, gy - 18, 192, 36);
    // ---------------------------------------------------------------- readouts (same reads / limits as the MFD ENGINE page)
    const X0 = 504, W = 216;
    const ro = (y: number, lab: string, size: number): Node => { this.t(X0, y, lab, 10.5, K.faint, 'start'); return this.t(X0 + W, y + 4, '', size, K.txt, 'end'); };
    const lim = (v: number): string => v > 106 ? K.red : (v > 105 ? K.amber : K.txt);
    const n1 = ro(oy + 50, 'N1', 26); this.bar(X0, oy + 60, W, () => g('N1') / 110, () => g('N1') > 106 ? K.red : (g('N1') > 105 ? K.amber : K.on), [106 / 110]);
    const n2 = ro(oy + 92, 'N2', 21); this.bar(X0, oy + 102, W, () => g('N2') / 110, () => g('N2') > 106 ? K.red : (g('N2') > 105 ? K.amber : K.on), [106 / 110]);
    const itt = ro(oy + 132, 'ITT  °C', 21);
    const ittLim = (): number => g('ST') > 0 || on('ATS') ? 950 : 920;
    this.bar(X0, oy + 142, W, () => g('ITT') / 1000, () => g('ITT') > ittLim() ? K.red : K.on, [0.92]);
    const oil = ro(oy + 176, 'OIL', 15), ff = ro(oy + 204, 'FUEL FLOW', 15), tl = ro(oy + 232, 'THRUST LEVER', 13);
    this.ups.push(() => {
      n1.text(g('N1').toFixed(1)); n1.set('fill', lim(g('N1'))); n2.text(g('N2').toFixed(1)); n2.set('fill', lim(g('N2')));
      const iv = g('ITT'); itt.text(String(Math.round(iv))); itt.set('fill', iv > ittLim() ? K.red : K.txt);
      const [ot, oc] = this.oilState(n); oil.text(Math.round(g('OP')) + ' psi · ' + Math.round(g('OT')) + ' °C'); oil.set('fill', oc); void ot;
      const kg = this.on('KG'); ff.text(Math.round(fromLb(g('FF'), kg) / 5) * 5 + ' ' + ffUnit(kg).toLowerCase());
      tl.text(Math.round(g('TLA')) + ' %' + (g('TGT') > 1 && g('N2') > 50 ? ' · N1 target ' + g('TGT').toFixed(1) : '')); tl.set('fill', K.dim);
    });
    this.tap('N1' + n, X0 - 8, oy + 34, W + 16, 36); this.tap('ITT' + n, X0 - 8, oy + 116, W + 16, 36); this.tap('OIL' + n, X0 - 8, oy + 160, W + 16, 24);
  }
  /** oil colours as the MFD ENGINE page (running only; start: low pressure amber), without its exceedance timers */
  private oilState(n: number): [string, string] {
    const p = this.g('OP' + n), t = this.g('OT' + n), n2 = this.g('N2' + n), starting = this.g('ST' + n) > 0 || this.on('ATS' + n);
    const running = n2 > 50 && !starting;
    if (starting && p < 36 && n2 > 5) { return ['low (start)', K.amber]; }
    if (!running) { return ['', K.txt]; }
    if (p < 10.5 || t > 143.5 || p > 220) { return ['limit', K.red]; }
    if (p < 36 || p > 110 || t > 135.5) { return ['caution', K.amber]; }
    return ['normal', K.txt];
  }
  protected read(): void {
    const S = this.st, n = this.num;
    S.KG = isKg(k => n(k)) ? 1 : 0;
    for (const e of [1, 2]) {
      const i = e - 1;
      const n1a = n(`TURB ENG N1:${e}`, 'percent'), n2a = n(`TURB ENG N2:${e}`, 'percent'), motoring = n(`GENERAL ENG STARTER:${e}`, 'bool') > 0.5;
      const ev = engAdjust(i, {
        n1: n1a > 0.5 || !motoring ? n1a : n(`TURB ENG CORRECTED N1:${e}`, 'percent'), n2: n2a > 0.5 || !motoring ? n2a : n(`TURB ENG CORRECTED N2:${e}`, 'percent'),
        itt: n(`TURB ENG ITT:${e}`, 'celsius') + n(e === 1 ? ENG.ITT_ADD_1 : ENG.ITT_ADD_2), ff: n(`TURB ENG FUEL FLOW PPH:${e}`, 'pounds per hour'),
        oilT: n(`GENERAL ENG OIL TEMPERATURE:${e}`, 'celsius'), oilP: n(`GENERAL ENG OIL PRESSURE:${e}`, 'psi') });
      S['N1' + e] = ev.n1; S['N2' + e] = ev.n2; S['ITT' + e] = ev.itt; S['FF' + e] = ev.ff; S['OT' + e] = ev.oilT; S['OP' + e] = ev.oilP;
      S['COMB' + e] = n(`GENERAL ENG COMBUSTION:${e}`, 'bool'); S['SOV' + e] = n(`GENERAL ENG FUEL VALVE:${e}`, 'bool');
      S['ST' + e] = Math.round(n(e === 1 ? ENG.START_L : ENG.START_R)); S['ATS' + e] = n(e === 1 ? ENG.ATS_L : ENG.ATS_R); S['IGN' + e] = n(e === 1 ? ENG.IGN_L : ENG.IGN_R);
      S['TLA' + e] = n(e === 1 ? ENG.TLA_1 : ENG.TLA_2); S['TGT' + e] = n(e === 1 ? ENG.N1TGT_1 : ENG.N1TGT_2); S['STALL' + e] = n(e === 1 ? ENG.STALL_1 : ENG.STALL_2) > 1.5 ? 1 : 0;
      S['FIRE' + e] = n(e === 1 ? FIRE.WARN_LH : FIRE.WARN_RH);
      S['GEN' + e] = n(`LINE CONNECTION ON:${LINE[e === 1 ? 'L_GLR_L' : 'L_GLR_R']}`, 'bool'); S['GA' + e] = n(`ELECTRICAL GENERATOR AMPS:${e === 1 ? GEN.GEN_L : GEN.GEN_R}`, 'amperes');
      S['ALT' + e] = n(`LINE CONNECTION ON:${LINE[e === 1 ? 'L_ALR_L' : 'L_ALR_R']}`, 'bool');
      S['SP' + e] = Math.max(n(ENG.START_P), n(e === 1 ? AIR.DUCT_L : AIR.DUCT_R));
    }
  }
  protected flowsNow(): void {
    for (const e of [1, 2]) {
      this.show('byp' + e, this.g('N1' + e) > 8); this.show('exh' + e, this.on('COMB' + e) || this.g('N1' + e) > 8);
      this.show('sta' + e, this.on('ATS' + e) && this.g('SP' + e) >= 7); this.show('fuel' + e, this.g('FF' + e) > 5);
    }
  }
  protected live(id: string): string {
    const e = Number(id.slice(-1)) || 1, base = id.replace(/[12]$/, ''), g = (k: string): number => this.g(k + e), on = (k: string): boolean => this.on(k + e);
    const kg = this.on('KG'), ff = Math.round(fromLb(g('FF'), kg) / 5) * 5 + ' ' + ffUnit(kg).toLowerCase();
    switch (base) {
      case 'MIX': return g('N1') > 8 ? 'Bypass and core exhaust mixing \u00b7 N1 ' + g('N1').toFixed(1) + ' %' : 'No flow';
      case 'FAN': return 'N1 ' + g('N1').toFixed(1) + ' %' + (g('N1') > 8 ? ' · bypass air flowing' : '');
      case 'CORE': return 'N2 ' + g('N2').toFixed(1) + ' %' + (on('STALL') ? ' · COMPRESSOR STALL' : '');
      case 'COMB': return (on('COMB') ? 'Burning' : 'No combustion') + ' · ITT ' + Math.round(g('ITT')) + ' °C · igniters ' + (['off', 'IG1', 'IG2', 'IG1 + IG2'][Math.round(g('IGN'))] || '-');
      case 'TURB': return 'ITT ' + Math.round(g('ITT')) + ' °C · N1 ' + g('N1').toFixed(1) + ' % · N2 ' + g('N2').toFixed(1) + ' %';
      case 'AGB': return 'Starter-generator ' + (on('ATS') ? 'turning the engine (start)' : (on('GEN') ? 'on line, ' + Math.round(g('GA')) + ' A' : 'off line')) + ' · alternator ' + (on('ALT') ? 'on line' : 'off line');
      case 'START': return (on('ATS') ? 'Start valve OPEN' : 'Start valve closed') + ' · start air ' + Math.round(g('SP')) + ' psig' + (g('ST') > 0 ? ' · ' + START_TXT[Math.round(g('ST'))] : '');
      case 'FUEL': return 'Fuel SOV ' + (on('SOV') ? 'open' : 'CLOSED') + ' · fuel flow ' + ff;
      case 'N1': return 'N1 ' + g('N1').toFixed(1) + ' % · N2 ' + g('N2').toFixed(1) + ' %' + (g('TGT') > 1 && g('N2') > 50 ? ' · FADEC N1 target ' + g('TGT').toFixed(1) + ' %' : '');
      case 'ITT': return 'ITT ' + Math.round(g('ITT')) + ' °C (limit ' + (g('ST') > 0 || on('ATS') ? '950 °C in a start' : '920 °C') + ')';
      case 'OIL': return 'Oil pressure ' + Math.round(g('OP')) + ' psi · temperature ' + Math.round(g('OT')) + ' °C';
      default: return '';
    }
  }
}

/** engine info cards (our words; EnginePage / FadecLogic / EngLogic headers) */
const ENG_CARD: Record<string, Card> = {
  FAN: { t: 'FAN (N1)', l: 'Single-stage fan (the LP compressor) - most of the air goes round the core through the full-length bypass duct, most of the thrust. It turns with the LP turbine on the low-pressure spool (N1).' },
  CORE: { t: 'HP COMPRESSOR (N2)', l: 'Variable inlet guide vanes, four axial stages and a centrifugal stage; diffuser tubes lead the air out to the combustor. It turns with the HP turbine (N2); the tower shaft to the gearbox and the bleed ports run off it.' },
  COMB: { t: 'COMBUSTOR + IGNITERS', l: 'Annular combustion chamber fed by the diffuser tubes, two spark igniters. In a start the FADEC adds fuel and one igniter at about 5 % N2 (light-up); ITT rises as it lights.' },
  TURB: { t: 'TURBINES', l: 'Two HP turbine stages drive the compressor (N2), three LP turbine stages the fan (N1). ITT is measured between them - red above 920 \u00b0C (950 \u00b0C in a start).' },
  AGB: { t: 'ACCESSORY GEARBOX', l: 'Under the front of the engine, driven by a tower shaft from the HP spool: the starter-generator (starter in a start, then 28 V DC generator), the AC alternator and the engine fuel pump.' },
  START: { t: 'START AIR', l: 'START opens the start valve: duct air (APU, ground cart or the other engine via X-BLEED) spins the starter. It closes at about 40 % N2. VENT + START = dry motoring.' },
  FUEL: { t: 'FUEL', l: 'Fuel from the wing feeder through the engine fuel SOV to the gearbox pump and the FADEC\'s metering unit, then into the combustor. Thrust lever CUT OFF closes it.' },
  N1: { t: 'N1 / N2', l: 'Fan and core speed, %. Amber above 105 %, red above 106 %. The FADEC sets N1 from the thrust lever and the rating.' },
  MIX: { t: 'EXHAUST MIXER + NOZZLE', l: 'The bypass duct runs the full length of the nacelle. A lobed mixer blends the hot core exhaust with the bypass air before the common nozzle; the tail cone closes the core.' },
  ITT: { t: 'ITT', l: 'Inter-turbine temperature, °C. Red above 920 °C, 950 °C during a start.' },
  OIL: { t: 'OIL', l: 'Oil pressure and temperature (running): pressure amber below 36 or above 110 psi, red below 10.5 psi; temperature amber above 135.5 °C, red above 143.5 °C.' },
};

// ==================================================================================================================== APU
export const APU_H = 470;
const APU_STATE = ['OFF', 'STARTING', 'RUNNING', 'SHUTTING DOWN'];
const APU_CAUSE = ['', 'OVERSPEED', 'OVERTEMP EGT', 'OVERCURRENT ECU', 'OIL PRESS LOW', 'OIL TEMP HIGH'];

export class ApuSchematic extends Sch {
  constructor(page: HTMLElement, upd: (() => void)[], num: Num, setL: SetL) {
    super(page, upd, num, setL, APU_H, APU_CARD, ['C19', 'C20'], 'APU FIRE BREAKERS',
      ['Tap any part of the APU', 'Compressor, combustor, turbine, gearbox, fuel, bleed and the start sequence show what they do and their live state.', 'APU breakers ›']);
  }
  protected draw(): void {
    const g = (k: string): number => this.g(k), on = (k: string): boolean => this.on(k);
    const run = (): string => g('N') > 50 ? K.on : (g('N') > 3 ? K.pale : K.dead);
    const fr = this.s('rect', { x: 8, y: 8, width: 728, height: 300, rx: 12, fill: K.panel, stroke: K.boxE, 'stroke-width': 2 });
    this.t(24, 34, 'APU', 15, K.txt, 'start'); this.t(64, 34, 'GTCP36-150 · tail cone', 11, K.faint, 'start', false);
    const stT = this.t(482, 34, '', 13, K.dim, 'end');
    this.ups.push(() => {
      const st = Math.round(g('ST')), fire = on('FIRE'), f = Math.round(g('FAULT'));
      stT.text(fire ? 'APU FIRE' : (f === 2 ? 'APU FAIL - ' + (APU_CAUSE[Math.round(g('CAUSE'))] || 'shutdown') : (f === 1 ? 'NO LIGHT-OFF' : (on('AV') ? 'READY' : APU_STATE[st] || '-'))));
      stT.set('fill', fire ? K.red : (f ? K.amber : (on('AV') ? K.on : (st ? K.air : K.faint)))); fr.set('stroke', fire ? K.red : K.boxE);
    });
    // ---------------------------------------------------------------- cut-away r2 (the author sent the maker's 36-150 brochure cut-away - concept
    // reference only, own drawing, nothing traced): gearbox + accessories at the front, tail-cone inlet into a plenum, single-stage centrifugal
    // compressor, reverse-flow annular combustor wrapped round a single-stage radial-inflow turbine, exhaust aft through the middle.
    const C = 150;
    // gearbox housing + reduction gear, starter-generator, fuel control unit, oil pump
    this.s('rect', { x: 96, y: C - 56, width: 58, height: 114, rx: 10, fill: K.box, stroke: K.boxE, 'stroke-width': 1.6 });
    const gear = this.s('circle', { cx: 125, cy: C - 6, r: 22, fill: 'none', stroke: K.dead, 'stroke-width': 4, 'stroke-dasharray': '3 2' });
    const hub = this.s('circle', { cx: 125, cy: C - 6, r: 6, fill: 'none', stroke: K.dead, 'stroke-width': 2 });
    const sgR = this.s('rect', { x: 28, y: C - 50, width: 62, height: 34, rx: 9, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const sgT = this.t(59, C - 29, 'SG', 10, K.faint);
    this.s('line', { x1: 90, y1: C - 33, x2: 103, y2: C - 22, stroke: K.boxE, 'stroke-width': 3 });
    const fcR = this.s('rect', { x: 36, y: C + 14, width: 56, height: 26, rx: 7, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const fcT = this.t(64, C + 31, 'FCU', 9.5, K.faint);
    this.s('line', { x1: 92, y1: C + 27, x2: 96, y2: C + 27, stroke: K.boxE, 'stroke-width': 3 });
    this.acc(125, C + 40, 'OIL', () => g('N') > 8 ? K.on : K.dead);
    this.ups.push(() => {
      const c = run(); gear.set('stroke', c); hub.set('stroke', c);
      const sg = on('STARTER') ? K.air : (on('GEN') ? K.on : K.dead); sgR.set('stroke', sg); sgT.set('fill', sg === K.dead ? K.faint : sg);
      const fu = on('SOV') && g('N') > 8 ? K.on : (on('SOV') ? K.pale : K.dead); fcR.set('stroke', fu); fcT.set('fill', fu === K.dead ? K.faint : fu);
    });
    // inlet duct from the tail-cone top into the plenum
    this.s('rect', { x: 156, y: C - 56, width: 40, height: 112, rx: 8, fill: '#15181D', stroke: K.boxE, 'stroke-width': 1.4 });
    this.s('path', { d: `M166,44 L166,${C - 56} M190,44 L190,${C - 56}`, fill: 'none', stroke: K.boxE, 'stroke-width': 2 });
    this.t(198, 52, 'AIR INLET', 9, K.faint, 'start');
    // centrifugal compressor
    const comp: Node[] = [];
    comp.push(this.s('path', { d: `M198,${C - 10} Q222,${C - 12} 230,${C - 46} M198,${C + 10} Q222,${C + 12} 230,${C + 46}`, fill: 'none', stroke: K.dead, 'stroke-width': 3 }));
    comp.push(this.s('path', { d: `M206,${C - 10} Q222,${C - 18} 226,${C - 40} M206,${C + 10} Q222,${C + 18} 226,${C + 40}`, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 }));
    comp.push(this.s('line', { x1: 233, y1: C - 46, x2: 233, y2: C + 46, stroke: K.dead, 'stroke-width': 2 }));
    // combustor casing (outer annulus), liner, transition into the turbine, exhaust duct
    for (const d of [1, -1]) {
      const y = (r: number): number => C - d * r;
      this.s('path', { d: `M234,${y(46)} L242,${y(62)} L388,${y(62)} Q412,${y(62)} 412,${y(38)} L412,${y(20)} L406,${y(20)} L406,${y(38)} Q406,${y(56)} 388,${y(56)} L246,${y(56)} L240,${y(46)} Z`,
        fill: K.shell, stroke: K.boxE, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
      this.s('path', { d: `M302,${y(32)} Q300,${y(22)} 312,${y(20)}`, fill: 'none', stroke: K.boxE, 'stroke-width': 2 });
      this.s('path', { d: `M334,${y(16)} L406,${y(16)} M412,${y(20)} L488,${y(26)}`, fill: 'none', stroke: K.boxE, 'stroke-width': 2 });
    }
    const flames: Node[] = [];
    for (const d of [1, -1]) {
      const y0 = d > 0 ? C - 48 : C + 30;
      this.s('rect', { x: 298, y: y0, width: 98, height: 18, rx: 8, fill: K.bg, stroke: K.boxE, 'stroke-width': 1.6 });
      flames.push(this.s('path', { d: `M388,${y0 + 9} Q372,${y0 + 2} 354,${y0 + 6} Q330,${y0 + 9} 306,${y0 + 9} Q330,${y0 + 12} 354,${y0 + 12} Q372,${y0 + 16} 388,${y0 + 9} Z`, fill: K.flame, 'fill-opacity': 0 }));
    }
    const spk = this.s('path', { d: `M372,${C - 64} L377,${C - 58} L374,${C - 57} L379,${C - 50}`, fill: 'none', stroke: K.dead, 'stroke-width': 2, 'stroke-linejoin': 'round' });
    // radial-inflow turbine + shaft
    const turb: Node[] = [];
    turb.push(this.s('path', { d: `M310,${C - 22} Q316,${C - 7} 334,${C - 7} L334,${C + 7} Q316,${C + 7} 310,${C + 22} Z`, fill: K.bg, stroke: K.dead, 'stroke-width': 2.4 }));
    turb.push(this.s('path', { d: `M314,${C - 15} Q320,${C - 9} 330,${C - 8} M314,${C + 15} Q320,${C + 9} 330,${C + 8}`, fill: 'none', stroke: K.dead, 'stroke-width': 1.6 }));
    const sh = this.s('line', { x1: 125, y1: C, x2: 312, y2: C, stroke: K.dead, 'stroke-width': 3 });
    this.ups.push(() => {
      const c = run(); sh.set('stroke', c); for (const x of comp) { x.set('stroke', c); } for (const x of turb) { x.set('stroke', c); }
      const lit = g('N') >= 10 && (g('ST') === 1 || g('ST') === 2) && !Number.isNaN(g('EGT')) && g('EGT') > 150;
      for (const f of flames) { f.set('fill-opacity', lit ? 0.9 : 0); }
      spk.set('stroke', g('ST') === 1 && g('N') >= 9 && g('N') < 60 ? K.spark : K.dead);
    });
    for (const [x, s, a] of [[125, 'GEARBOX', 'middle'], [212, 'COMPRESSOR', 'middle'], [322, 'TURBINE', 'middle'], [374, 'COMBUSTOR', 'middle'], [488, 'EXHAUST', 'end']] as [number, string, string][]) {
      this.t(x, C + 92, s, 8.5, K.faint, a);
    }
    // fuel: feeders -> APU SOV -> FCU -> combustor
    const fc = (): string => on('SOV') ? (g('N') > 8 ? K.on : K.pale) : K.dead;
    this.pl([[26, 262], [48, 262], [48, 248]], () => K.pale, 3); this.pl([[48, 232], [48, C + 40]], fc, 3);
    this.valve(48, 240, 7, true, () => g('SOV'), fc);
    this.pl([[84, C + 40], [84, C + 72], [366, C + 72], [366, C + 52]], fc, 3);
    this.t(60, 266, 'FUEL (both feeders) · APU SOV', 9.5, K.faint, 'start', false);
    this.tap('FUEL', 22, 222, 200, 54);
    // bleed: compressor discharge -> load control valve -> RH bleed duct
    const by = 52;
    this.pl([[262, C - 62], [262, by + 18], [300, by + 18]], () => g('N') > 50 ? K.on : K.dead, 3); this.pl([[318, by + 18], [470, by + 18]], () => on('LCV') ? K.on : K.dead, 3);
    this.valve(309, by + 18, 8, false, () => g('LCV'), () => on('LCV') ? K.on : (g('N') > 50 ? K.pale : K.dead));
    this.t(309, by + 4, 'LCV', 9, K.faint); this.t(340, by + 10, 'bleed → RH duct', 10, K.faint, 'start', false);
    this.tap('BLEED', 290, by, 190, 30);
    // airflow: inlet -> compressor eye, compressor discharge aft outside the liner, exhaust aft through the middle
    const airOn = (): string => g('N') > 8 ? K.air : 'none';
    this.pl([[178, 46], [178, C - 34], [196, C - 14]], airOn, 3);
    for (const d of [1, -1]) { this.pl([[238, C - d * 46], [250, C - d * 52], [398, C - d * 52]], airOn, 2); }
    this.pl([[340, C], [496, C]], airOn, 3);
    this.flow('inlet', [[178, 48], [178, C - 34], [196, C - 15]]); this.flow('exh', [[342, C], [496, C]]);
    this.flow('core', [[240, C - 47], [250, C - 52], [396, C - 52]], [[240, C + 47], [250, C + 52], [396, C + 52]]);
    this.flow('bleed', [[262, C - 64], [262, by + 18], [298, by + 18]], [[320, by + 18], [468, by + 18]]);
    this.flow('fuel', [[28, 262], [48, 262], [48, 249]], [[48, 231], [48, C + 41]], [[84, C + 41], [84, C + 72], [366, C + 72], [366, C + 54]]);
    // taps
    this.tap('GBX', 26, C - 58, 130, 118); this.tap('COMP', 156, C - 58, 80, 116); this.tap('COMB', 236, C - 66, 176, 132); this.tap('TURB', 302, C - 26, 40, 52);
    // ---------------------------------------------------------------- readouts
    const X0 = 504, W = 216;
    this.t(X0, 76, 'RPM  %', 10.5, K.faint, 'start'); const rpm = this.t(X0 + W, 80, '', 26, K.txt, 'end');
    this.bar(X0, 88, W, () => g('N') / 110, () => g('N') >= 108 ? K.red : (g('N') >= 103 ? K.amber : K.on), [108 / 110]);
    this.t(X0, 128, 'EGT  °C', 10.5, K.faint, 'start'); const egt = this.t(X0 + W, 132, '', 21, K.txt, 'end');
    this.bar(X0, 140, W, () => (Number.isNaN(g('EGT')) ? 0 : g('EGT')) / 1000, () => g('EGT') >= 974 ? K.red : (g('EGT') >= 680 ? K.amber : K.on), [0.974]);
    this.t(X0, 182, 'FUEL SOV', 10.5, K.faint, 'start'); const sov = this.t(X0 + W, 186, '', 13, K.dim, 'end');
    this.t(X0, 212, 'BLEED (LCV)', 10.5, K.faint, 'start'); const bl = this.t(X0 + W, 216, '', 13, K.dim, 'end');
    this.t(X0, 242, 'GENERATOR', 10.5, K.faint, 'start'); const gn = this.t(X0 + W, 246, '', 13, K.dim, 'end');
    this.t(X0, 272, 'LIMIT', 10.5, K.faint, 'start'); const lm = this.t(X0 + W, 276, '', 13, K.dim, 'end');
    this.ups.push(() => {
      rpm.text(g('N').toFixed(1)); rpm.set('fill', g('N') >= 108 ? K.red : (g('N') >= 103 ? K.amber : K.txt));
      const e = g('EGT'); egt.text(Number.isNaN(e) || e < -60 ? '--' : String(Math.round(e))); egt.set('fill', e >= 974 ? K.red : (e >= 680 ? K.amber : K.txt));
      sov.text(on('SOV') ? 'open' : 'closed'); sov.set('fill', on('SOV') ? K.on : K.faint);
      bl.text(on('LCV') ? 'open' : (on('AV') ? 'available' : 'closed')); bl.set('fill', on('LCV') ? K.on : (on('AV') ? K.dim : K.faint));
      gn.text(on('GEN') ? Math.round(g('GA')) + ' A' : 'off line'); gn.set('fill', on('GEN') ? K.on : K.faint);
      lm.text(on('LIMIT') ? 'APU LIMIT EXCEED' : (Math.round(g('CAUSE')) ? APU_CAUSE[Math.round(g('CAUSE'))] : 'none')); lm.set('fill', on('LIMIT') || g('CAUSE') > 0.5 ? K.amber : K.faint);
    });
    this.tap('RPM', X0 - 8, 60, W + 16, 92);
    // ---------------------------------------------------------------- start sequence (RPM scale with the ECU milestones)
    const sy = 340, sx = 40, sw = 664;
    this.s('rect', { x: 8, y: 318, width: 728, height: 118, rx: 12, fill: K.panel, stroke: K.boxE, 'stroke-width': 2 });
    this.t(24, sy - 2, 'START SEQUENCE', 13, K.txt, 'start');
    const seq = this.t(720, sy - 2, '', 11.5, K.dim, 'end', false);
    this.s('rect', { x: sx, y: sy + 26, width: sw, height: 10, rx: 5, fill: '#0E1116' });
    const fill = this.s('rect', { x: sx, y: sy + 26, width: 0, height: 10, rx: 5, fill: K.on });
    const mk: [number, string, string][] = [[10, 'light-off', 'fuel + ignition'], [50, 'starter off', 'self-sustaining'], [94.5, 'READY', 'bleed + generator']];
    const dots: [Node, number][] = [];
    for (const [p, a, b] of mk) {
      const x = sx + sw * p / 105;
      dots.push([this.s('circle', { cx: x, cy: sy + 31, r: 7, fill: K.bg, stroke: K.dead, 'stroke-width': 2 }), p]);
      this.t(x, sy + 58, a, 11.5, K.txt, 'middle'); this.t(x, sy + 74, b, 10, K.faint, 'middle', false);
    }
    this.t(sx, sy + 58, '0 %', 10, K.faint, 'start', false); this.t(sx + sw, sy + 58, '105 %', 10, K.faint, 'end', false);
    this.ups.push(() => {
      const nn = g('N'); fill.set('width', (sw * Math.max(0, Math.min(1, nn / 105))).toFixed(1));
      fill.set('fill', on('STARTER') ? K.air : (nn >= 94.5 ? K.on : K.pale));
      for (const [d, p] of dots) { const done = nn >= p && (p < 94 || on('AV')); d.set('stroke', done ? K.on : K.dead); d.set('fill', done ? K.on : K.bg); }
      const st = Math.round(g('ST'));
      seq.text(st === 1 ? (on('STARTER') ? 'starter turning the APU' : 'accelerating on its own') : (st === 2 ? (on('AV') ? 'running - ready to load' : 'running - READY in a few seconds') : (st === 3 ? 'running down - wait before a restart' : 'MASTER in, then START')));
    });
    this.tap('SEQ', 8, 318, 728, 118);
    this.legend([[K.on, 'turning / open'], [K.flame, 'combustion'], [K.air, 'airflow / starter'], [K.amber, 'caution'], [K.dead, 'stopped / closed']]);
  }
  protected read(): void {
    const S = this.st, n = this.num;
    S.N = n(APU.N); S.EGT = n(APU.EGT); S.ST = Math.round(n(APU.STATE)); S.AV = n(APU.AVAIL); S.SOV = n(APU.FUEL_SOV); S.STARTER = n(APU.STARTER);
    S.FAULT = n(APU.FAULT); S.CAUSE = n(APU.CAUSE); S.LIMIT = n(APU.LIMIT); S.LCV = n(AIR.APU_LCV); S.FIRE = n(FIRE.WARN_APU);
    S.GEN = n(`LINE CONNECTION ON:${LINE.L_GLR_APU}`, 'bool'); S.GA = n(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_APU}`, 'amperes');
  }
  protected flowsNow(): void {
    const N = this.g('N');
    this.show('inlet', N > 8); this.show('exh', N > 8); this.show('core', N > 8); this.show('bleed', this.on('LCV')); this.show('fuel', this.on('SOV') && N > 8);
  }
  protected live(id: string): string {
    const g = (k: string): number => this.g(k), on = (k: string): boolean => this.on(k);
    switch (id) {
      case 'GBX': return on('STARTER') ? 'Starter-generator turning the APU (start)' : (on('GEN') ? 'Generator on line · ' + Math.round(g('GA')) + ' A' : 'Generator off line');
      case 'COMP': return 'RPM ' + g('N').toFixed(1) + ' %' + (on('LCV') ? ' · bleed air out through the LCV' : '');
      case 'COMB': return 'EGT ' + (Number.isNaN(g('EGT')) ? '--' : Math.round(g('EGT'))) + ' °C · ' + (g('N') >= 10 && g('ST') > 0 && g('ST') < 3 ? 'burning' : 'no combustion');
      case 'TURB': return 'RPM ' + g('N').toFixed(1) + ' % · EGT ' + (Number.isNaN(g('EGT')) ? '--' : Math.round(g('EGT'))) + ' °C';
      case 'FUEL': return 'APU SOV ' + (on('SOV') ? 'open' : 'closed (MASTER out)');
      case 'BLEED': return on('LCV') ? 'LCV open - APU air into the RH duct' : (on('AV') ? 'APU ready - LCV closed (APU BLEED out or an engine BLEED in)' : 'APU not ready');
      case 'RPM': return 'RPM ' + g('N').toFixed(1) + ' % · EGT ' + (Number.isNaN(g('EGT')) ? '--' : Math.round(g('EGT'))) + ' °C · ' + (APU_STATE[Math.round(g('ST'))] || '-');
      case 'SEQ': return (APU_STATE[Math.round(g('ST'))] || '-') + (on('AV') ? ' · READY' : '') + (Math.round(g('FAULT')) === 1 ? ' · NO LIGHT-OFF' : (Math.round(g('FAULT')) === 2 ? ' · AUTO SHUTDOWN' : ''));
      default: return '';
    }
  }
}

/** APU info cards (our words; ApuLogic header, F-APU / T-APU) */
const APU_CARD: Record<string, Card> = {
  GBX: { t: 'GEARBOX + ACCESSORIES', l: 'Reduction gearbox at the front: the starter-generator (starter up to about 50 %, then the 28 V DC APU generator to MAIN BUS 2 once READY with GEN APU pushed in), the fuel control unit (FCU) and the oil pump behind it.' },
  COMP: { t: 'INLET + COMPRESSOR', l: 'Air comes in through the tail-cone inlet into a plenum round the shaft, then a single-stage centrifugal compressor. Its discharge feeds the combustor and the bleed air (through the load control valve).' },
  COMB: { t: 'COMBUSTOR (REVERSE FLOW)', l: 'Annular combustor wrapped round the turbine: compressor air runs aft outside the liner, burns flowing forward, then turns inward into the turbine. Fuel and ignition at about 10 % RPM (light-off); no light-off aborts the start.' },
  TURB: { t: 'TURBINE (RADIAL INFLOW)', l: 'Single-stage radial-inflow turbine on the same shaft - drives the compressor and the gearbox; the exhaust leaves aft through the middle. EGT white below 680 \u00b0C, red from 974 \u00b0C.' },
  FUEL: { t: 'APU FUEL', l: 'The APU draws fuel from both wing feeders through the APU SOV, which opens with MASTER in (HOT BUS).' },
  BLEED: { t: 'APU BLEED (LCV)', l: 'The load control valve opens with APU BLEED in, the APU READY and both engine BLEED pbs out. About 38 psig into the RH duct, the LH side through the X-BLEED.' },
  RPM: { t: 'RPM / EGT', l: 'RPM white to 102 %, amber 103-107 %, red from 108 %. The APU runs at 100 %.' },
  SEQ: { t: 'START SEQUENCE', l: 'MASTER in, then START: the starter turns the APU, fuel and ignition at 10 % (light-off), starter off at 50 %, READY at 94.5 % plus a few seconds. STOP (or MASTER out) shuts it down - wait for the run-down before a restart.' },
};
