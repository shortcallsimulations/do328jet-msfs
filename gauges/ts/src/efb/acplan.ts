// DO328JET EFB - the aircraft top view shared by the Ground and Failures apps (v1.84; the author: "less like settings and more like a graphic").
// The drawing is OUR exterior model seen from above (acplanData.ts, generated from a plan render of the paint-kit shell), in render px
// (2400 px = 24 m, nose up, aircraft left = screen left).  Parts can be tinted (a failed engine, an open door's section), leader lines run
// from the service / system points on the airframe to tappable pins.  The SVG carries its colours inline (presentation attributes, as the
// W&B chart: no CSS on SVG elements in the sim's view) and is rebuilt only when a colour changes; the pins are HTML over it.
import { PLAN, PlanPart } from './acplanData';
import { ICON } from './icons';
import { el, onTap, svg } from './ui';

export type PinState = 'blue' | 'orange' | 'yellow' | 'green' | 'red' | 'idle' | 'off';
export type Tint = 'red' | 'orange' | 'blue' | 'green' | '';
/** a small rectangle drawn on the airframe (an open door, a stair) - render px */
export interface Mark { x: number; y: number; w: number; h: number; t: Tint }
export interface PinDef {
  id: string; label: string; icon: keyof typeof ICON;
  at: [number, number][];                 // points on the airframe (render px) - leader lines
  pin: [number, number];                  // pin centre (render px)
  lab?: 'b' | 't' | 'l' | 'r';            // label below (default) / above / left / right of the pin
}

/** plan point of a model glTF position (x + left, z + fwd, metres) */
export const planPt = (xLeft: number, zFwd: number): [number, number] => [Math.round(1200 - 100 * xLeft), Math.round(1200 - 100 * (zFwd + 1.1))];

const VB = { x: 0, y: 30, w: 2400, h: 2540 };
const BASE: PlanPart[] = ['wingL', 'wingR', 'tail', 'fus'];
const SECTIONS: PlanPart[] = ['secNose', 'secFwd', 'secCtr', 'secAft', 'secTail'];
const OVER: PlanPart[] = ['nacL', 'nacR'];
interface Pal { body: string; edge: string; glass: string; lead: string; dot: string; t: Record<string, [string, string]> }
const LIGHT: Pal = { body: '#EDEFF3', edge: '#9EA3AB', glass: '#46505C', lead: '#C7C7CC', dot: '#AEAEB2',
  t: { red: ['rgba(255,59,48,0.30)', '#FF3B30'], orange: ['rgba(255,149,0,0.30)', '#FF9500'], blue: ['rgba(0,122,255,0.22)', '#007AFF'],
    green: ['rgba(52,199,89,0.26)', '#34C759'], yellow: ['rgba(255,204,0,0.30)', '#E0AE00'] } };
const DARK: Pal = { body: '#3A3A3E', edge: '#76767C', glass: '#0E0F12', lead: '#545458', dot: '#7C7C80',
  t: { red: ['rgba(255,69,58,0.42)', '#FF453A'], orange: ['rgba(255,159,10,0.40)', '#FF9F0A'], blue: ['rgba(10,132,255,0.36)', '#0A84FF'],
    green: ['rgba(48,209,88,0.36)', '#30D158'], yellow: ['rgba(255,214,10,0.36)', '#FFD60A'] } };
const LEAD_COL: Record<PinState, string> = { blue: 'blue', orange: 'orange', yellow: 'yellow', green: 'green', red: 'red', idle: '', off: '' };

interface Pin { def: PinDef; root: HTMLElement; sub: HTMLElement; badge: HTMLElement; st: PinState; subT: string; n: string; }

export class AcPlan {
  public readonly root: HTMLElement;
  private readonly art: HTMLElement;
  private readonly k: number; private readonly W: number; private readonly H: number;
  private readonly pins = new Map<string, Pin>();
  private tints: Partial<Record<PlanPart, Tint>> = {};
  private marks: Mark[] = [];
  private sel = ''; private artKey = '';

  constructor(parent: HTMLElement, defs: PinDef[], private readonly dark: () => boolean, onPin: (id: string) => void, width = 404) {
    this.k = width / VB.w; this.W = width; this.H = Math.round(VB.h * this.k);
    this.root = el('div', 'acp', parent); this.root.style.width = this.W + 'px'; this.root.style.height = this.H + 'px';
    this.art = el('div', 'acp-art', this.root);
    for (const d of defs) {
      const p = el('div', 'acp-pin p-idle lab-' + (d.lab || 'b'), this.root);
      p.style.left = Math.round((d.pin[0] - VB.x) * this.k) + 'px'; p.style.top = Math.round((d.pin[1] - VB.y) * this.k) + 'px';
      const dot = el('div', 'acp-dot', p); dot.appendChild(svg(ICON[d.icon]));
      const badge = el('div', 'acp-badge', dot);
      const tx = el('div', 'acp-tx', p), pill = el('div', 'acp-pill', tx); el('div', 'acp-lab', pill, d.label); const sub = el('div', 'acp-sub', pill);
      onTap(dot, () => onPin(d.id)); onTap(tx, () => onPin(d.id));
      this.pins.set(d.id, { def: d, root: p, sub, badge, st: 'idle', subT: '', n: '' });
    }
    this.paint();
  }

  /** pin colour, the small status line under its label, and a count badge ('' = none) */
  public setPin(id: string, st: PinState, sub = '', n = ''): void {
    const p = this.pins.get(id); if (!p) { return; }
    if (p.st !== st) { p.root.classList.remove('p-' + p.st); p.root.classList.add('p-' + st); p.st = st; }
    if (p.subT !== sub) { p.subT = sub; p.sub.textContent = sub; p.sub.style.display = sub ? 'block' : 'none'; }
    if (p.n !== n) { p.n = n; p.badge.textContent = n; p.badge.style.display = n ? 'block' : 'none'; }
  }
  public select(id: string): void {
    this.sel = id; this.pins.forEach((p, k) => p.root.classList.toggle('sel', k === id));
  }
  public setTints(t: Partial<Record<PlanPart, Tint>>): void { this.tints = t; }
  public setMarks(m: Mark[]): void { this.marks = m; }

  /** rebuild the SVG when a colour changed (theme, tints, pin states) - call after setPin / setTints */
  public paint(): void {
    const dk = this.dark();
    let key = (dk ? 'd' : 'l') + this.sel;
    this.pins.forEach(p => { key += p.st[0]; });
    for (const k of Object.keys(this.tints)) { key += k + (this.tints[k as PlanPart] || ''); }
    for (const m of this.marks) { key += `|${m.x},${m.y},${m.t}`; }
    if (key === this.artKey) { return; }
    this.artKey = key;
    const C = dk ? DARK : LIGHT, sw = (px: number): string => (px / this.k).toFixed(1);
    const part = (k: PlanPart, base: boolean): string => {
      const t = this.tints[k], tc = t ? C.t[t] : null;
      if (!base && !tc) { return ''; }
      const fill = base ? C.body : (tc as [string, string])[0];
      let s = `<path d="${PLAN[k]}" fill="${fill}" stroke="${tc && !base ? 'none' : C.edge}" stroke-width="${sw(1.1)}" stroke-linejoin="round"/>`;
      if (base && tc) { s += `<path d="${PLAN[k]}" fill="${tc[0]}" stroke="${tc[1]}" stroke-width="${sw(1.6)}" stroke-linejoin="round"/>`; }
      return s;
    };
    const g: string[] = [];
    for (const k of BASE) { g.push(part(k, true)); }
    for (const k of SECTIONS) {
      const t = this.tints[k]; if (!t) { continue; }
      g.push(`<path d="${PLAN[k]}" fill="${C.t[t][0]}" stroke="none"/>`);
    }
    for (const k of OVER) { g.push(part(k, true)); }
    g.push(`<path d="${PLAN.glass}" fill="${C.glass}" stroke="none"/>`);
    for (const m of this.marks) {
      if (!m.t) { continue; }
      g.push(`<rect x="${m.x}" y="${m.y}" width="${m.w}" height="${m.h}" rx="${sw(1.5)}" fill="${C.t[m.t][1]}" stroke="${dk ? '#000000' : '#FFFFFF'}" stroke-width="${sw(0.8)}"/>`);
    }
    // leader lines + airframe points, selected pin last (on top)
    const order = [...this.pins.values()].sort((a, b) => (a.def.id === this.sel ? 1 : 0) - (b.def.id === this.sel ? 1 : 0));
    for (const p of order) {
      const lc = LEAD_COL[p.st], sel = p.def.id === this.sel;
      const col = lc ? C.t[lc][1] : sel ? C.t.blue[1] : C.lead, dcol = lc ? C.t[lc][1] : sel ? C.t.blue[1] : C.dot;
      for (const a of p.def.at) {
        g.push(`<line x1="${a[0]}" y1="${a[1]}" x2="${p.def.pin[0]}" y2="${p.def.pin[1]}" stroke="${col}" stroke-width="${sw(sel ? 1.6 : lc ? 1.2 : 0.9)}"/>`);
        g.push(`<circle cx="${a[0]}" cy="${a[1]}" r="${sw(lc || sel ? 3 : 2.2)}" fill="${dcol}" stroke="${dk ? '#000000' : '#FFFFFF'}" stroke-width="${sw(1)}"/>`);
      }
    }
    this.art.innerHTML = `<svg viewBox="${VB.x} ${VB.y} ${VB.w} ${VB.h}" width="${this.W}" height="${this.H}" xmlns="http://www.w3.org/2000/svg">${g.join('')}</svg>`;
  }
}

/** a legend strip of coloured dots */
export function planLegend(parent: HTMLElement, items: [PinState, string][]): HTMLElement {
  const l = el('div', 'acp-legend', parent);
  for (const [st, t] of items) { const i = el('div', 'acp-li', l); el('span', 'acp-ld p-' + st, i); el('span', '', i, t); }
  return l;
}
