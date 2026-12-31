/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET RM-855 - shared bits of the RMU pages (v0.28, 2026-10-08): tuning steps (moved from RmuInstrument.ts), SVG / SimVar
// helpers and the display colours, so the backup navigation (RmuNav.ts) and backup engine (RmuEngine.ts) pages use the same ones.
// v0.78 (the author: 'switch our RM850 on the pedestal to the RM855 ... the newer radio supports the new euro 3 digit spacing requirement'):
// 8.33 kHz COM channel names, WIDE / NARROW per COM, five / six digit COM display, fast inner knob (PRIMUS II ch. 11) - also used by
// the CD-850 (CdhInstrument.ts).
export const W = 576, H = 666;
export const NS = 'http://www.w3.org/2000/svg';
export const FONT = 'Arial, Helvetica, sans-serif';
export const C = { white: '#FFFFFF', cyan: '#1EB4F0', green: '#3CE63C', yellow: '#F2E600', magenta: '#F048F0', amber: '#FFB000', red: '#FF3030',
  grey: '#BEBEBE', black: '#000000' };
/** line select key rows (fig. 3-1 scaled to the 70 x 81 mm display) */
export const LSK_Y = [104, 189, 305, 392, 523, 600];

export const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
export const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
export const wrap = (v: number, n: number): number => ((v % n) + n) % n;
export const wrap180 = (d: number): number => { let a = wrap(d, 360); if (a > 180) { a -= 360; } return a; };
export function el<T extends keyof SVGElementTagNameMap>(tag: T, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[T] {
  const e = document.createElementNS(NS, tag); for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); } return e;
}
/** text node with a change cache (set() only touches the DOM when the string or colour changes) */
export class Txt {
  private key = '';
  public readonly e: SVGTextElement;
  constructor(g: SVGGElement, x: number, y: number, size: number, fill: string, anchor = 'middle', s = '') {
    this.e = el('text', { x, y, fill, 'font-family': FONT, 'font-size': size, 'text-anchor': anchor, 'dominant-baseline': 'central' }, g);
    this.set(s, fill);
  }
  public set(s: string, fill?: string): void {
    const k = s + '|' + (fill || '');
    if (k === this.key) { return; }
    this.key = k; this.e.textContent = s; if (fill) { this.e.setAttribute('fill', fill); }
  }
}
/** show / hide: 'display' AND 'visibility' (v0.33c, as DuKit.show - with 'display' alone the sim left static text of a page shown later
 *  unpainted: blank page menu, backup engine page with only its moving parts) */
export function show(e: Element, on: boolean): void {
  const v = on ? 'inline' : 'none', w = on ? 'visible' : 'hidden';
  if (e.getAttribute('display') !== v) { e.setAttribute('display', v); }
  if (e.getAttribute('visibility') !== w) { e.setAttribute('visibility', w); }
}
/** v0.34: hide a GROUP that holds static text by moving it 20,000 px up instead of display / visibility - in the sim a group hidden that
 *  way could stop drawing its texts for good (RMU page menu, 2026-10-09, see RmuInstrument.show).  Only for groups without their own
 *  transform. */
export function showT(g: Element, on: boolean): void {
  const t = on ? 'translate(0,0)' : 'translate(0,-20000)';
  if (g.getAttribute('transform') !== t) { g.setAttribute('transform', t); }
  if (g.hasAttribute('display')) { g.removeAttribute('display'); g.removeAttribute('visibility'); }
}

/** COM channel names (v0.78 8.33 kHz, PRIMUS II ch. 11): WIDE = 25 kHz 118.000-136.975; NARROW = the 8.33 kHz channel names
 *  118.000-136.990 - per 50 kHz .000 .005 .010 .015 .025 .030 .035 .040 (11-2: '.020, .045, .070, .095 intentionally skipped'; .000 / .025
 *  = the 25 kHz channels, .005 / .010 / .015 = the 8.33 kHz channels on and above 118.000).  The sim keeps these channel names as its
 *  COM frequencies (msfs-sdk RadioUtils.isCom833Frequency) once COM SPACING MODE:n = 1. */
const E833 = [0, 5, 10, 15, 25, 30, 35, 40];
/** COM n spacing: L:DO328_COM<n>_833 = 1 NARROW (8.33 kHz) / 0 WIDE (25 kHz); RmuInstrument keeps it across flights and in the sim */
export const comNarrow = (n: number): boolean => num(`L:DO328_COM${n}_833`) > 0.5;
/** a COM channel name -> its 25 kHz channel (118.015 -> 118.000, 118.040 -> 118.025) */
export function snap25(mhz: number): number {
  const m = Math.floor(mhz + 1e-6), khz = Math.round((mhz - m) * 1000);
  return Math.round((m + Math.min(975, Math.floor(khz / 25) * 25) / 1000) * 1000) / 1000;
}
/** COM tuning: outer 1 MHz; inner one channel (25 kHz WIDE / one 8.33 channel name NARROW), fast inner in NARROW = .050 MHz (11-2:
 *  'rotating the inner knob quickly changes the last three digits in .050 MHz increments'); both wrap inside 118-136 / the MHz */
export function stepCom(mhz: number, dO: number, dI: number, narrow = false, fast = false): number {
  let m = Math.floor(mhz + 1e-6), khz = Math.round((mhz - m) * 1000);
  if (khz >= 1000) { khz -= 1000; m++; }
  m = 118 + wrap(m - 118 + dO, 19);
  if (!narrow) { const k = wrap(Math.min(39, Math.floor(khz / 25)) + dI, 40); return Math.round((m + k * 0.025) * 1000) / 1000; }
  const b = Math.floor(khz / 50), e = khz - b * 50;
  let j = 0; for (let i = 1; i < E833.length; i++) { if (Math.abs(E833[i] - e) < Math.abs(E833[j] - e)) { j = i; } }
  const c = wrap(b * 8 + j + dI * (fast ? 8 : 1), 160);
  return Math.round((m + (Math.floor(c / 8) * 50 + E833[c % 8]) / 1000) * 1000) / 1000;
}
/** COM display: six digits NARROW, five WIDE (the third decimal dropped: 118.025 -> 118.02, guide 11-2 / RadioFrequencyFormatter) */
export function fmtCom(mhz: number, narrow: boolean): string {
  if (!(mhz > 100)) { return narrow ? '---.---' : '---.--'; }
  const s = mhz.toFixed(3); return narrow ? s : s.slice(0, -1);
}
/** inner-knob speed for the NARROW fast step: detents in the last 400 ms, fast from 6 on (15 / s - INFERRED, the guide gives no rate) */
export class KnobRate {
  private h: number[] = [];
  public fast(now: number, d: number): boolean {
    for (let i = 0; i < Math.min(20, Math.abs(d)); i++) { this.h.push(now); }
    while (this.h.length && now - this.h[0] > 400) { this.h.shift(); }
    return this.h.length >= 6;
  }
}
/** NAV: 108.00-117.95, outer 1 MHz, inner 50 kHz */
export function stepNav(mhz: number, dO: number, dI: number): number {
  let m = Math.floor(mhz + 1e-6), k = Math.round((mhz - m) / 0.05);
  if (k >= 20) { k = 0; m++; }
  m = 108 + wrap(m - 108 + dO, 10); k = wrap(k + dI, 20);
  return Math.round((m + k * 0.05) * 100) / 100;
}
/** ADF 100.0-1799.5 kHz: outer 10 kHz, inner 0.5 kHz */
export function stepAdf(khz: number, dO: number, dI: number): number {
  let v = Math.round((khz + dO * 10 + dI * 0.5) * 2) / 2;
  while (v > 1799.5) { v -= 1700; } while (v < 100) { v += 1700; }
  return v;
}
/** ATC code (decimal-written octal 0000-7777): outer = left pair, inner = right pair, each wrapping 00-77 */
export function stepAtc(code: number, dO: number, dI: number): number {
  const s = String(Math.round(code)).padStart(4, '0');
  const oct = (t: string): number => parseInt(t[0], 10) * 8 + parseInt(t[1], 10);
  const str = (v: number): string => `${Math.floor(v / 8)}${v % 8}`;
  return parseInt(str(wrap(oct(s.slice(0, 2)) + dO, 64)) + str(wrap(oct(s.slice(2)) + dI, 64)), 10);
}
/** ADF frequency (kHz) -> K:ADF(2)_ACTIVE_SET value (BCD32 Hz) */
export const adfBcd = (khz: number): number => parseInt(String(Math.round(khz * 1000)), 16);

/** primary engine displays (EICAS on ESS + CB A13, MFD 1 on DC BUS 1 + A12, MFD 2 on DC BUS 2 + A28) all inoperable - the trigger for the
 *  automatic backup engine page on the RH RMU (TMJ 77 1: 'In case of a total loss of the EICAS and MFDs leading engine parameters
 *  automatically are displayed on the right RMU').  Bus indices as shared/ElecTopology (DC 1 = 8, DC 2 = 9, ESS = 10). */
export function primaryEngDisplaysLost(): boolean {
  const ok = (bus: number, cb: string): boolean => {
    const v = num(`ELECTRICAL BUS VOLTAGE:${bus}`, 'volts');
    return v > 18 && v < 32 && num(`L:DO328_OH_CB_${cb}`) < 0.5;
  };
  return !ok(10, 'A13') && !ok(8, 'A12') && !ok(9, 'A28');
}
