// DO328JET EFB - iPad-style building blocks: navigation bar with large title, inset grouped lists, rows, steppers, switches,
// segmented controls, buttons.
import { ICON } from './icons';
import { Scroller, el, onTap, svg } from './ui';

export interface NavBtn { label?: string; icon?: keyof typeof ICON; bold?: boolean; run(): void }
export interface PageView { root: HTMLElement; body: HTMLElement; scroller: Scroller; title: HTMLElement; small: HTMLElement; right: HTMLElement }

/** full-height page: compact nav bar (+ back button), large title, scrolling body */
export function page(parent: HTMLElement, o: { title: string; back?: NavBtn; right?: NavBtn[]; large?: boolean }): PageView {
  const root = el('div', 'pg', parent);
  const nav = el('div', 'navbar', root);
  const l = el('div', 'nav-l', nav);
  if (o.back) { const b = el('div', 'nav-btn back', l); b.appendChild(svg(ICON.chevL)); el('span', '', b, o.back.label || 'Back'); onTap(b, o.back.run); }
  const small = el('div', 'nav-title', nav, o.large === false ? o.title : '');
  const right = el('div', 'nav-r', nav);
  for (const r of o.right || []) { navButton(right, r); }
  const sc = new Scroller(el('div', 'pg-body', root));
  const title = el('div', 'ltitle', sc.inner, o.title);
  if (o.large === false) { title.style.display = 'none'; }
  return { root, body: sc.inner, scroller: sc, title, small, right };
}
export function navButton(parent: HTMLElement, r: NavBtn): HTMLElement {
  const b = el('div', 'nav-btn' + (r.bold ? ' bold' : ''), parent);
  if (r.icon) { b.appendChild(svg(ICON[r.icon])); }
  if (r.label) { el('span', '', b, r.label); }
  onTap(b, r.run); return b;
}

export function section(parent: HTMLElement, header?: string, footer?: string): HTMLElement {
  const w = el('div', 'sect', parent);
  if (header) { el('div', 'list-h', w, header); }
  const l = el('div', 'list', w);
  if (footer) { el('div', 'list-foot', w, footer); }
  return l;
}

export interface Row { root: HTMLElement; val: HTMLElement; set(text: string, cls?: string): void; sub: HTMLElement }
export function row(list: HTMLElement, o: { label: string; value?: string; sub?: string; chevron?: boolean; icon?: keyof typeof ICON; tile?: string; tap?: () => void; cls?: string }): Row {
  const r = el('div', 'row' + (o.tap ? ' tap' : '') + (o.cls ? ' ' + o.cls : ''), list);
  if (o.icon) { const t = el('div', 'row-ico ' + (o.tile || 't-gray'), r); t.appendChild(svg(ICON[o.icon])); }
  const lc = el('div', 'row-lc', r); el('div', 'row-l', lc, o.label); const sub = el('div', 'row-sub', lc, o.sub || '');
  if (!o.sub) { sub.style.display = 'none'; }
  const val = el('div', 'row-v', r, o.value || '');
  if (o.chevron) { r.appendChild(svg(ICON.chevR, 'ico chev')); }
  if (o.tap) { onTap(r, o.tap); }
  return { root: r, val, sub, set: (t: string, cls?: string) => { val.textContent = t; val.className = 'row-v' + (cls ? ' ' + cls : ''); } };
}

/** iOS stepper (- | +) at the end of a row */
export function stepper(r: Row, step: (dir: number) => void): void {
  const s = el('div', 'stepper', r.root);
  const m = el('div', 'st-b', s); m.appendChild(svg(ICON.minus)); el('div', 'st-sep', s);
  const p = el('div', 'st-b', s); p.appendChild(svg(ICON.plus));
  onTap(m, () => step(-1)); onTap(p, () => step(1));
}

/** iOS switch */
export function toggle(r: Row, get: () => boolean, set: (v: boolean) => void): () => void {
  const sw = el('div', 'switch', r.root); el('div', 'knob', sw);
  const paint = (): void => { sw.classList.toggle('on', get()); };
  onTap(sw, () => { set(!get()); paint(); }); paint(); return paint;
}

export function segmented(parent: HTMLElement, items: string[], idx: number, change: (i: number) => void): { set(i: number): void; root: HTMLElement } {
  const s = el('div', 'seg', parent); const els: HTMLElement[] = [];
  const set = (i: number): void => { els.forEach((e, j) => e.classList.toggle('on', j === i)); };
  items.forEach((t, i) => { const e = el('div', 'seg-i', s, t); els.push(e); onTap(e, () => { set(i); change(i); }); });
  set(idx); return { set, root: s };
}

export function button(parent: HTMLElement, label: string, o: { filled?: boolean; red?: boolean; icon?: keyof typeof ICON; small?: boolean }, run: () => void): HTMLElement {
  const b = el('div', 'btn' + (o.filled ? ' filled' : ' tinted') + (o.red ? ' red' : '') + (o.small ? ' small' : ''), parent);
  if (o.icon) { b.appendChild(svg(ICON[o.icon])); }
  el('span', '', b, label); onTap(b, run); return b;
}

/** label / value pair grid for summaries */
export function stat(parent: HTMLElement, label: string, value = '', cls = ''): HTMLElement {
  const s = el('div', 'stat ' + cls, parent); el('div', 'stat-l', s, label); return el('div', 'stat-v', s, value);
}
