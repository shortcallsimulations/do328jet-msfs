/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET EFB - DOM helpers shared by the iPad shell and its apps (plain DOM, no framework; Coherent GT in the sim, Chromium in the
// preview harness sys/test/efb_preview).

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, parent?: HTMLElement, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) { e.className = cls; }
  if (text !== undefined) { e.textContent = text; }
  if (parent) { parent.appendChild(e); }
  return e;
}

/** drag guard: a drag in a scroller (or a swipe) must not end as a tap on whatever is under the finger */
let dragUntil = 0;
export function markDrag(): void { dragUntil = Date.now() + 120; }

/** tap handler that survives the VCockpit's mouse quirks (mouseup and click both arrive on some screens): a tap fires on mouseup; a
 *  click right after that mouseup is the same tap.  v0.47: quick repeated taps (steppers) all count - only the paired click is dropped. */
export function onTap(e: HTMLElement, fn: (ev?: MouseEvent) => void): void {
  let lastUp = 0;
  const h = (ev: MouseEvent): void => {
    const t = Date.now(); if (t < dragUntil) { return; }
    if (ev.type === 'mouseup') { lastUp = t; fn(ev); } else if (t - lastUp > 400) { fn(ev); }
  };
  e.addEventListener('mouseup', h); e.addEventListener('click', h);
  e.addEventListener('mousedown', () => { e.classList.add('press'); });
  const up = (): void => { e.classList.remove('press'); };
  e.addEventListener('mouseup', up); e.addEventListener('mouseleave', up);
}

/** tap handler for a control inside another tappable element: the parent never sees the press */
export function onTapStop(e: HTMLElement, fn: () => void): void {
  let last = 0;
  const h = (ev: MouseEvent): void => {
    ev.stopPropagation(); const t = Date.now(); if (t < dragUntil) { return; }
    if (ev.type === 'mouseup' && t - last > 300) { last = t; fn(); }
  };
  e.addEventListener('mousedown', (ev) => { ev.stopPropagation(); e.classList.add('press'); });
  e.addEventListener('mouseup', (ev) => { e.classList.remove('press'); h(ev); }); e.addEventListener('click', h);
  e.addEventListener('mouseleave', () => { e.classList.remove('press'); });
}

/** inline SVG from a path-data / markup string in a 24 x 24 box */
export function svg(markup: string, cls = 'ico', box = '0 0 24 24'): HTMLElement {
  const d = document.createElement('span'); d.className = cls;
  d.innerHTML = `<svg viewBox="${box}" xmlns="http://www.w3.org/2000/svg">${markup}</svg>`;
  return d;
}

/** vertical drag-to-scroll (no native scrolling in the 744 x 1133 VCockpit view): content moves with translateY, momentum-free */
export class Scroller {
  public readonly inner: HTMLElement;
  private y = 0; private y0 = 0; private m0 = 0; private down = false; private moved = false;
  constructor(public readonly outer: HTMLElement) {
    outer.classList.add('scroll'); this.inner = el('div', 'scroll-in', outer);
    outer.addEventListener('mousedown', (ev) => { this.down = true; this.moved = false; this.m0 = ev.clientY; this.y0 = this.y; });
    outer.addEventListener('mousemove', (ev) => {
      if (!this.down) { return; }
      const d = ev.clientY - this.m0;
      if (!this.moved && Math.abs(d) > 6) { this.moved = true; }
      if (this.moved) { this.set(this.y0 + d); markDrag(); }
    });
    const end = (): void => { if (this.moved) { markDrag(); } this.down = false; };
    outer.addEventListener('mouseup', end); outer.addEventListener('mouseleave', end);
    outer.addEventListener('wheel', (ev) => { this.set(this.y - (ev as WheelEvent).deltaY); });
  }
  public set(y: number): void {
    const max = Math.max(0, this.inner.offsetHeight - this.outer.offsetHeight + 24);
    this.y = Math.min(0, Math.max(-max, y)); this.inner.style.transform = `translateY(${this.y}px)`;
  }
  public top(): void { this.set(0); }
  public pos(): number { return -this.y; }
  /** scroll so that a descendant is in view (keeps `margin` px above it) */
  public reveal(child: HTMLElement, margin = 140): void {
    let top = 0; let n: HTMLElement | null = child;
    while (n && n !== this.inner) { top += n.offsetTop; n = n.offsetParent as HTMLElement | null; }
    const vh = this.outer.offsetHeight; if (!vh) { return; }
    if (top - margin < -this.y || top + child.offsetHeight + 60 > -this.y + vh) { this.set(-(top - margin)); }
  }
}

// ---- persistence (the sim's DataStorage; shared by both iPads, the FMS and the CDU)
export function sget(k: string): string { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } }
export function sset(k: string, v: string): void { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } }
export function sgetJson<T>(k: string, def: T): T { const v = sget(k); if (!v) { return def; } try { return JSON.parse(v) as T; } catch (e) { return def; } }

// ---- formatting
export const pad2 = (v: number): string => (v < 10 ? '0' : '') + v;
export function grp(v: number): string { const s = String(Math.round(Math.abs(v))); return (v < 0 ? '-' : '') + s.replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
export function hm(min: number): string { const m = Math.max(0, Math.round(min)); return `${Math.floor(m / 60)}:${pad2(m % 60)}`; }
export function zulu(unix: number): string { if (!unix) { return '--:--'; } const d = new Date(unix * 1000); return `${pad2(d.getUTCHours())}${pad2(d.getUTCMinutes())}Z`; }
