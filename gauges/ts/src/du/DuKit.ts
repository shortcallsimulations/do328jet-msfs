/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - DU-870 display toolkit (EICAS pass, 2026-10-07): SVG drawing helpers, the Primus 2000 colour set, the layout frame and
// the bezel menu engine shared by the EICAS and the MFDs.  Plain DOM + SVG (a <canvas> froze on its first frame in the sim, see
// ohdisp/DcVolt.js), attributes are only written when a value changes.
//
// LAYOUT FRAME.  Coordinates in the research specs (sys/ref/eicas_main.md, pages_*.md) are normalised to the training-manual art:
// x 0..1 / y 0..1 over the black active area, aspect W/H = 0.784.  The DU-870 raster in the model is 150 x 171 mm (aspect 0.877,
// texture 768 x 876 px), so positions are stretched horizontally by SX = 1.10 around the centre while every size (radii, fonts,
// boxes drawn from a size) scales with the height only - circles stay round, the page fills the glass like the real one.
export const W = 768, H = 876;
export const ART_ASPECT = 0.784, SX = 1.10;
export const X = (xn: number): number => W / 2 + (xn - 0.5) * ART_ASPECT * H * SX;
export const Y = (yn: number): number => yn * H;
export const S = (v: number): number => v * H;
/** physical bezel key centres on the raster (build_mainpanel.py DU_BTN_X_MM / DU_KNOB_MM, 150 mm raster): '<', keys 1-5, knob */
export const KEY_X = [82, 187.5, 285.8, 384, 481.4, 578.8], KNOB_X = 711.5;

/** Primus 2000 colours sampled from the TMJ colour art (sys/ref/eicas_main.md 0) */
export const C = {
  white: '#FFFFFF', cyanA: '#3BBBEF', cyan: '#00A8EC', amber: '#F5CA00', red: '#DF0024', redO: '#E86B1A', green: '#12B232',
  greenBug: '#009F3C', magenta: '#E3007B', grey: '#7d8792', black: '#000000',
};
/** v1.27 (the author 2026-10-26, font trial vs his PFD / MFD photos: 'Go with your selection'): D-DIN Bold (OFL, DU/fonts, DuFont.css) for all
 *  DU text; D-DIN Condensed Bold (FONT_C) for the tall narrow digits of the PFD speed / altitude counters.  The files are the bold cuts
 *  under their own family names, so text is drawn at weight 'normal' (FW) - a 'bold' request would get a synthetic extra bold. */
export const FONT = 'D328DU, Roboto, Arial, sans-serif';
export const FONT_C = 'D328DUC, D328DU, Roboto, Arial, sans-serif';
/** v1.44: D-DIN Condensed regular (DU/fonts/D-DINCondensed.ttf, family 'D328DUCR' in DuFont.css) - the thin PFD FMA text */
export const FONT_CR = 'D328DUCR, D328DUC, D328DU, Roboto, Arial, sans-serif';
export const FW = 'normal';
/** v1.34 (photo-match pass): advance widths in 1/1000 em of the two shipped DU fonts (hmtx of DU/fonts D-DIN-Bold / D-DINCondensed-Bold),
 *  ASCII 32-126 + degree sign, as char + 3 digits - for glyph-by-glyph placement (Tracked, fixed-pitch text) and the condensed MFD menu
 *  label boxes; characters not listed count 0.45 em */
const ADV_B_SRC = " 229!249\"381#539$502%904&598'193(310)310*377+529,193-365.215/4050512134824933504452154976516745785259516:215;215<529=529>529?451@873A606B598C600D600E532F527G600H609I261J331K610L516M732N634O600P567Q600R600S548T496U614V554W833X593Y541Z505[315\\405]316^529_500`500a501b515c505d514e517f334g514h520i241j241k520l287m808n520o510p515q514r358s474t352u520v481w736x459y482z455{360|295}360~529\u00b0394";
const ADV_C_SRC = " 175!208\"351#462$428%762&514'171(272)272*336+419,171-351.175/2980409129323973399442754066400738184109400:175;175<419=419>419?376@714A485B456C468D463E375F371G468H460I214J266K460L367M571N474O468P434Q468R460S426T369U460V449W674X415Y415Z359[283\\298]283^419_425`500a405b410c407d410e411f287g410h410i206j206k419l240m622n410o411p410q410r306s392t302u410v409w609x380y409z384{319|264}319~419\u00b0325";
function advTable(src: string): { [c: string]: number } {
  const t: { [c: string]: number } = {};
  for (let k = 0; k + 3 < src.length; k += 4) { t[src[k]] = parseInt(src.substr(k + 1, 3), 10) / 1000; }
  return t;
}
export const ADV_B = advTable(ADV_B_SRC), ADV_C = advTable(ADV_C_SRC);
const adv1 = (t: { [c: string]: number }, ch: string): number => (t[ch] !== undefined ? t[ch] : 0.45);
/** advance width of a string in D-DIN Condensed Bold at font size fs (px) */
export function advC(s: string, fs: number): number { let u = 0; for (const ch of s) { u += adv1(ADV_C, ch); } return u * fs; }
/** v1.34b (the author: 'it should apply to all text'): the Primus 2000 face is fixed-pitch - in his OY-NCJ frames '.', '1', 'I' and spaces
 *  take a full cell ('0.64M', '16.7NM', '9112M', '0.01R', 'MAIN 1/2', 'DISPLAY').  Fixed-pitch text (text(..., { mono: true })) puts each
 *  glyph centred in a cell of max(its advance, CELL) em; the cell is the glyph pitch measured relative to the glyph size, ~0.55 em of
 *  D-DIN Bold (UHQ face-on MFD: 'MAIN 1/2' 135 px -> 136 at 0.55, 'RNG' 52 -> 53) and ~0.40 em of D-DIN Condensed ('DISPLAY' 92 -> 88).
 *  Wider glyphs (M, N, A, W ...) keep their own advance - no overlap. */
export const CELL_B = 0.55, CELL_C = 0.40;
/** width of fixed-pitch text at font size fs (px) */
export function monoW(s: string, fs: number, cond = false): number {
  const t = cond ? ADV_C : ADV_B, c = cond ? CELL_C : CELL_B; let u = 0;
  for (const ch of s) { u += Math.max(adv1(t, ch), c); }
  return u * fs;
}
/** v1.27: D-DIN has the degree sign (Roboto in the sim did not - v0.65 raised 'o' workaround, kept behind this switch) */
export const DEG_GLYPH = true;
export const FS = S(0.025);          // standard label / digit size
export const LW = Math.max(2, S(0.0028));   // standard stroke

const NS = 'http://www.w3.org/2000/svg';
export type Attrs = Record<string, string | number>;
export function svg<K extends keyof SVGElementTagNameMap>(tag: K, a: Attrs = {}, parent?: Element): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag);
  for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (parent) { parent.appendChild(e); }
  return e;
}
/** v1.34b fixed-pitch text: the <g> that stands in for a <text> (text(..., { mono: true })) carries its layout state; fill / font
 *  attributes sit on the <g> and are inherited by the glyph <text>s, x / y / font-size / text-anchor re-lay the glyphs (setA / setT) */
interface Mono { t: string; x: number; y: number; y0: number; size: number; anchor: string; cond: boolean; cs: SVGTextElement[]; tf?: boolean }
const monoOf = (e: Element): Mono | undefined => (e as unknown as { _mono?: Mono })._mono;
/** attribute cache: only touches the DOM when the value changes */
export function setA(e: Element, k: string, v: string | number): void {
  const anyE = e as unknown as { _c?: Record<string, string> };
  const c = anyE._c || (anyE._c = {}); const s = String(v);
  if (c[k] !== s) {
    c[k] = s;
    const m = monoOf(e);
    if (m && (k === 'x' || k === 'y' || k === 'font-size' || k === 'text-anchor')) {
      if (k === 'y') {
        // a moving label (tapes, profile): one transform write instead of one 'y' per glyph - unless the caller transforms the <g> itself
        m.y = parseFloat(s);
        if (m.tf || !e.hasAttribute('transform')) { m.tf = true; e.setAttribute('transform', `translate(0 ${(m.y - m.y0).toFixed(1)})`); return; }
      } else if (k === 'x') { m.x = parseFloat(s); } else if (k === 'text-anchor') { m.anchor = s; } else { m.size = parseFloat(s); e.setAttribute(k, s); }
      monoLayout(e, m); return;
    }
    e.setAttribute(k, s);
  }
}
export function setT(e: Element, t: string): void {
  const m = monoOf(e);
  if (m) { if (m.t !== t) { m.t = t; monoLayout(e, m); } return; }
  const anyE = e as unknown as { _t?: string };
  if (anyE._t !== t) { anyE._t = t; fillText(e, t); }
}
/** lay the glyphs of a fixed-pitch text out: each glyph centred in a cell of max(advance, CELL_B / CELL_C) em; glyph <text>s are created
 *  on demand, unused ones emptied; the per-element attribute cache keeps unchanged glyphs untouched */
function monoLayout(g: Element, m: Mono): void {
  const tab = m.cond ? ADV_C : ADV_B, cell = m.cond ? CELL_C : CELL_B, sz = m.size, w = monoW(m.t, sz, m.cond), y = (m.tf ? m.y0 : m.y).toFixed(1);
  let x = m.anchor === 'end' ? m.x - w : m.anchor === 'middle' ? m.x - w / 2 : m.x, n = 0;
  for (const ch of m.t) {
    const a = adv1(tab, ch), cw = Math.max(a, cell) * sz;
    if (ch !== ' ') {
      if (n >= m.cs.length) { m.cs.push(svg('text', { 'text-anchor': 'start', 'dominant-baseline': 'central' }, g)); }
      const e = m.cs[n++]; setT(e, ch); setA(e, 'x', (x + (cw - a * sz) / 2).toFixed(1)); setA(e, 'y', y);
    }
    x += cw;
  }
  for (let k = n; k < m.cs.length; k++) { setT(m.cs[k], ''); }
}
/** v0.65 (the author, route test 2026-10-13: '24 [box]C V/S' on the EICAS, '028[box]/16.7 NM' on the MFD): the DU font in the sim has no
 *  degree sign (U+00B0 draws as a box, like the en / em dashes and arrows before it).  Text with a degree sign gets it as a raised
 *  small 'o' (tspan, 62 % size, raised 0.36 em); everything else is plain textContent as before. */
export function fillText(e: Element, t: string): void {
  if (DEG_GLYPH || t.indexOf('\u00b0') < 0) { e.textContent = t; return; }
  while (e.firstChild) { e.removeChild(e.firstChild); }
  const fs = parseFloat(e.getAttribute('font-size') || '') || FS, up = (0.36 * fs).toFixed(1);
  t.split('\u00b0').forEach((part, i) => {
    if (i > 0) {
      const o = document.createElementNS(NS, 'tspan'); o.setAttribute('font-size', (0.62 * fs).toFixed(1)); o.setAttribute('dy', `-${up}`);
      o.textContent = 'o'; e.appendChild(o);
      if (part) { const r = document.createElementNS(NS, 'tspan'); r.setAttribute('dy', up); r.textContent = part; e.appendChild(r); }
    } else if (part) { e.appendChild(document.createTextNode(part)); }
  });
}
/** show / hide.  'display' as well as 'visibility': a child set visible would otherwise stay on screen inside a hidden parent (SVG
 *  visibility is inherited but overridable) - that left DOORS / APU symbols on top of the next MFD page (sim, 2026-10-07). */
export function show(e: Element, on: boolean): void { setA(e, 'display', on ? 'inline' : 'none'); setA(e, 'visibility', on ? 'visible' : 'hidden'); }

export function text(p: Element, x: number, y: number, t: string, o: { size?: number; fill?: string; anchor?: string; weight?: string; family?: string; mono?: boolean } = {}): SVGTextElement {
  if (o.mono) {                                                     // v1.34b: fixed-pitch stand-in (see Mono)
    const fam = o.family || FONT, size = o.size || FS;
    const g = svg('g', { fill: o.fill || C.white, 'font-family': fam, 'font-size': size, 'font-weight': o.weight || FW }, p);
    (g as unknown as { _mono: Mono })._mono = { t: '', x, y, y0: y, size, anchor: o.anchor || 'start', cond: fam === FONT_C, cs: [] };
    setT(g, t); return g as unknown as SVGTextElement;
  }
  const e = svg('text', { x, y, fill: o.fill || C.white, 'font-family': o.family || FONT, 'font-size': o.size || FS, 'font-weight': o.weight || FW,
    'text-anchor': o.anchor || 'start', 'dominant-baseline': 'central' }, p);
  fillText(e, t); return e;
}
/** v1.34 (the author's OY-NCJ PFD frame: the FMA letters are narrow but spaced wide - 'LNAV' / 'VPTH' ~25 px a letter at a 29 px cap height,
 *  more than any font we ship): a string drawn one <text> per glyph at the font's advance + `track` px.  Explicit glyph positions rather
 *  than SVG letter-spacing, which the sim's renderer is not known to support.  Advances from ADV_C (D-DIN Condensed Bold, FONT_C). */
export class Tracked {
  public readonly g: SVGGElement; private cs: SVGTextElement[] = []; private k = '';
  constructor(p: Element, private x: number, y: number, private size: number, fill: string, private anchor: 'start' | 'middle' | 'end', private track: number, max = 6, family = FONT_C) {
    this.g = svg('g', {}, p);
    for (let i = 0; i < max; i++) { this.cs.push(text(this.g, x, y, '', { size, fill, family })); }
  }
  /** drawn width of t at size */
  public width(t: string, size = this.size): number { return t ? advC(t, size) + this.track * (t.length - 1) : 0; }
  /** text, optionally a new anchor x / font size */
  public set(t: string, x = this.x, size = this.size): void {
    const key = `${t}|${x.toFixed(1)}|${size.toFixed(2)}`; if (key === this.k) { return; }
    this.k = key; this.x = x; this.size = size;
    const n = Math.min(t.length, this.cs.length), w = this.width(t.substring(0, n), size);
    let cx = this.anchor === 'end' ? x - w : this.anchor === 'middle' ? x - w / 2 : x;
    for (let i = 0; i < this.cs.length; i++) {
      const e = this.cs[i], ch = i < n ? t[i] : '';
      setT(e, ch === ' ' ? '' : ch);
      if (i < n) { setA(e, 'x', cx.toFixed(1)); setA(e, 'font-size', size.toFixed(1)); cx += advC(ch, size) + this.track; }
    }
  }
  public fill(c: string): void { for (const e of this.cs) { setA(e, 'fill', c); } }
}
export function line(p: Element, x1: number, y1: number, x2: number, y2: number, stroke = C.white, w = LW): SVGLineElement {
  return svg('line', { x1, y1, x2, y2, stroke, 'stroke-width': w, 'stroke-linecap': 'butt' }, p);
}
export function rect(p: Element, x: number, y: number, w: number, h: number, o: { stroke?: string; fill?: string; sw?: number } = {}): SVGRectElement {
  return svg('rect', { x, y, width: w, height: h, fill: o.fill || 'none', stroke: o.stroke || 'none', 'stroke-width': o.sw || LW }, p);
}
export function poly(p: Element, pts: [number, number][], o: { stroke?: string; fill?: string; sw?: number; closed?: boolean } = {}): SVGPolylineElement | SVGPolygonElement {
  const d = pts.map(q => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ');
  const tag = o.closed === false ? 'polyline' : 'polygon';
  return svg(tag as 'polygon', { points: d, fill: o.fill || 'none', stroke: o.stroke || 'none', 'stroke-width': o.sw || LW, 'stroke-linejoin': 'miter' }, p);
}
/** v1.89 (KCMH-KDCA 2026-11-17: "the right mfd ... was randomly flickering", both MFDs - a frame with the compass card's ticks all the way
 *  round, through the vertical-profile band): the rotating cards were trimmed by a url(#id) wedge clip-path that Coherent GT dropped for
 *  single frames.  Now the ticks are drawn in screen space for the headings within +-half of `hdg` only (5 deg, long every 10) - no clip
 *  needed; the labels stay on the rotating card with show / hide by angle. */
export function cardTicks(cx: number, cy: number, r: number, hdg: number, half: number, lenMaj: number, lenMin: number): string {
  let d = ''; const k0 = Math.ceil((hdg - half) / 5) * 5;
  for (let k = k0; k <= hdg + half + 1e-6; k += 5) {
    const a = (k - hdg) * Math.PI / 180, s = Math.sin(a), c = Math.cos(a), len = ((k % 10) + 10) % 10 === 0 ? lenMaj : lenMin;
    d += `M ${(cx + r * s).toFixed(1)} ${(cy - r * c).toFixed(1)} L ${(cx + (r - len) * s).toFixed(1)} ${(cy - (r - len) * c).toFixed(1)} `;
  }
  return d;
}
/** v1.34 (the author's OY-NCJ PFD + MFD frames, 328JET video MFD frame): the Primus heading bug - a cyan block 50 x 24 px standing on the
 *  outside of the compass card, a dark V notch (20 px wide, 16 deep) in its outer edge; drawn over the lubber (the notch black, so
 *  nothing under it shows through).  top = card edge y at the 12 o'clock position (was a 26 x 11 px notched bug inside the card). */
export function hdgBug(p: Element, cx: number, top: number, fill: string): SVGGElement {
  const g = svg('g', {}, p);
  poly(g, [[cx - 25, top + 1], [cx - 25, top - 24], [cx - 10, top - 24], [cx, top - 8], [cx + 10, top - 24], [cx + 25, top - 24], [cx + 25, top + 1]], { fill });
  poly(g, [[cx - 10, top - 24.5], [cx, top - 8], [cx + 10, top - 24.5]], { fill: C.black });
  return g;
}
/** point on a dial: angle in degrees clockwise from 12 o'clock */
export function polar(cx: number, cy: number, r: number, deg: number): [number, number] {
  const a = deg * Math.PI / 180; return [cx + r * Math.sin(a), cy - r * Math.cos(a)];
}
export function arcPath(cx: number, cy: number, r: number, a0: number, a1: number): string {
  if (a1 - a0 >= 359.9) { a1 = a0 + 359.9; }
  const [x0, y0] = polar(cx, cy, r, a0), [x1, y1] = polar(cx, cy, r, a1);
  return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}
/** cyan readout box with right-aligned white digits */
export class Readout {
  public box: SVGRectElement; public val: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, boxColour = C.cyanA, size = FS) {
    this.box = rect(p, x0, y0, x1 - x0, y1 - y0, { stroke: boxColour });
    this.val = text(p, x1 - S(0.008), (y0 + y1) / 2 + S(0.001), '', { anchor: 'end', size });
  }
  public set(t: string, colour = C.white): void { setT(this.val, t); setA(this.val, 'fill', colour); }
}
/** boxed annunciator (text + frame in one colour) */
export class Annun {
  public g: SVGGElement; private r: SVGRectElement; private t: SVGTextElement;
  constructor(p: Element, x0: number, y0: number, x1: number, y1: number, label: string, colour: string, size = FS) {
    this.g = svg('g', {}, p);
    this.r = rect(this.g, x0, y0, x1 - x0, y1 - y0, { stroke: colour, sw: Math.max(2, S(0.0025)) });
    this.t = text(this.g, (x0 + x1) / 2, (y0 + y1) / 2 + S(0.001), label, { anchor: 'middle', fill: colour, size });
  }
  public set(on: boolean, colour?: string, label?: string): void {
    show(this.g, on);
    if (colour) { setA(this.r, 'stroke', colour); setA(this.t, 'fill', colour); }
    if (label !== undefined) { setT(this.t, label); }
  }
}

// ---------------------------------------------------------------------------------------------------- bezel menu engine
/** menu item: label lines; 'sub' opens another menu, 'sel' is a selectable page / mode (white box while selected), 'mom' momentary */
export interface MenuItem {
  label: string[]; kind: 'sub' | 'sel' | 'mom' | 'tog' | 'val' | 'none'; target?: string;
  /** tog / val: L:var holding the value; tog: the options it cycles through; val: knob step, limits, format (0 = not set: '---') */
  lv?: string; opts?: number[]; step?: number; min?: number; max?: number; fmt?: (v: number) => string;
  /** traffic + weather build: part-label boxes (TMJ 34 Fig. 90 'TERR / RADAR', Fig. 49 'STBY / TEST', 'SC CP', 'PRE VAR'): BOX code or -1;
   *  when present it replaces the whole-label box of 'sel' items */
  box?: () => number;
  /** label lines from the state (e.g. SECTOR 120 / 60) */
  dyn?: () => string[];
}
/** part-label box codes: line 0, line 1, both lines, left / right word of line 0, left / right word of line 1 */
export const BOX = { L0: 0, L1: 1, BOTH: 2, W0L: 3, W0R: 4, W1L: 5, W1R: 6 } as const;
export interface MenuDef { title: string; items: (MenuItem | null)[]; knob: string; parent?: string;
  /** group headings on the title row ('— PFD —' over keys 1-2, '— MFD —' over keys 4-5, TMJ 34 Fig. 90) */
  groups?: { label: string; k0: number; k1: number }[]; }
export const NONE: MenuItem = { label: [], kind: 'none' };

/** v0.85b: label width estimate for the selection boxes - Arial Bold advance widths (per em; an upper bound for Roboto Bold too, so the
 *  text always fits inside its box).  the author 2026-10-19 in flight: WAYPNT IDENT + NAVAID AIR PRT boxes overlapped when both were on. */
const AW: { [c: string]: number } = { A: .722, B: .722, C: .722, D: .722, E: .667, F: .611, G: .778, H: .722, I: .278, J: .556, K: .722,
  L: .611, M: .833, N: .722, O: .778, P: .667, Q: .778, R: .722, S: .667, T: .611, U: .722, V: .667, W: .944, X: .667, Y: .667, Z: .611,
  ' ': .278, '/': .278, '-': .333, '.': .278, ',': .278, '+': .584, '%': .889, '(': .333, ')': .333, '0': .556, '1': .556, '2': .556,
  '3': .556, '4': .556, '5': .556, '6': .556, '7': .556, '8': .556, '9': .556 };
export function labelW(s: string, fs: number): number { let u = 0; for (const ch of s) { u += AW[ch] !== undefined ? AW[ch] : 0.722; } return u * fs; }
/** minimum clear gap between two neighbouring selection boxes (px) */
const BOX_GAP = 6;

/** v1.34: menu text style - label / long-label (6+ characters) / title / knob sizes, label line pitch, condensed labels.  The default is
 *  the EICAS (and pre-v1.34 MFD) style. */
export interface MenuStyle { label: number; long: number; title: number; knob: number; pitch: number; boxH: number; cond: boolean; mono?: boolean }
export const MENU_STYLE: MenuStyle = { label: S(0.027), long: S(0.0235), title: S(0.0285), knob: S(0.027), pitch: S(0.0285), boxH: S(0.034), cond: false };
/** v1.34 MFD (UHQ face-on MFD: label caps ~20 px at about the old widths - a tall narrow face; 'MAIN 1/2' / 'RNG' larger; the author's OY-NCJ
 *  frame larger still): labels D-DIN Condensed Bold 0.027 -> 0.033 H at every length (no 6-letter reduction needed: narrowest gap
 *  WAYPNT | NAVAID 19 px), title + knob D-DIN Bold 0.033 H, second label line 0.035 H lower (UHQ ~31 px), boxes 0.038 H tall.  The EICAS
 *  keeps MENU_STYLE. */
export const MENU_STYLE_MFD: MenuStyle = { label: S(0.033), long: S(0.033), title: S(0.033), knob: S(0.033), pitch: S(0.035), boxH: S(0.038), cond: true,
  mono: true };   // v1.34b: fixed-pitch text (UHQ: 'MAIN 1/2' 135 px, 'RNG' 52, 'DISPLAY' 92 -> 136 / 53 / 88)
/** menu block at the bottom of a DU: separator (y 0.8943 / 0.878), centred title, 5 labels over the keys, knob label */
export class MenuView {
  private outer: SVGGElement; private g: SVGGElement; private title: SVGTextElement; private knob: SVGTextElement;
  private labels: SVGTextElement[][] = []; private boxes: SVGRectElement[] = []; private grp: SVGTextElement[] = []; private grpL: SVGLineElement[] = [];
  constructor(p: Element, sepY: number, private titleY: number, private labelY: number, sepColour = C.cyan, sepX0 = 0.0378, sepX1 = 0.9412, private st: MenuStyle = MENU_STYLE) {
    // v1.44: separator line in the outer group, labels / title / knob in the body (MFD submenu keys redraw the body only)
    this.outer = svg('g', {}, p);
    line(this.outer, X(sepX0), Y(sepY), X(sepX1), Y(sepY), sepColour, Math.max(2, S(0.0025)));
    this.g = svg('g', {}, this.outer);
    const mono = !!st.mono;
    this.title = text(this.g, W / 2, Y(titleY), '', { anchor: 'middle', size: st.title, mono });
    const fam = st.cond ? FONT_C : FONT;
    for (let k = 1; k <= 5; k++) {
      this.boxes.push(rect(this.g, 0, 0, 0, 0, { stroke: C.white, sw: Math.max(2, S(0.0022)) }));
      this.labels.push([text(this.g, KEY_X[k], Y(labelY), '', { anchor: 'middle', size: st.label, family: fam, mono }),
        text(this.g, KEY_X[k], Y(labelY) + st.pitch, '', { anchor: 'middle', size: st.label, family: fam, mono })]);
    }
    this.knob = text(this.g, KNOB_X - S(0.02), Y(titleY + 0.012), '', { anchor: 'middle', size: st.knob, mono });
    for (let k = 0; k < 2; k++) {
      this.grp.push(text(this.g, 0, Y(titleY), '', { anchor: 'middle', size: S(0.021), mono }));
      this.grpL.push(line(this.g, 0, Y(titleY), 0, Y(titleY), C.white, 2), line(this.g, 0, Y(titleY), 0, Y(titleY), C.white, 2));
    }
  }
  /** v0.41: hide the whole menu block (MFD showing a reversionary PFD / EICAS format) */
  public setVisible(on: boolean): void { show(this.outer, on); }
  /** v1.44: menu text only (the separator line stays) */
  public setBodyVisible(on: boolean): void { show(this.g, on); }
  public render(m: MenuDef, selected: (it: MenuItem, k: number) => boolean, values?: (k: number) => string | undefined): void {
    setT(this.title, m.title); setT(this.knob, m.knob);
    for (let k = 0; k < 2; k++) {
      const gr = m.groups && m.groups[k];
      setT(this.grp[k], gr ? gr.label : '');
      show(this.grpL[2 * k], !!gr); show(this.grpL[2 * k + 1], !!gr);
      if (gr) {
        const xc = (KEY_X[gr.k0] + KEY_X[gr.k1]) / 2, hw = this.st.mono ? monoW(gr.label, S(0.021)) / 2 : gr.label.length * S(0.0135) / 2;
        setA(this.grp[k], 'x', xc.toFixed(1));
        setA(this.grpL[2 * k], 'x1', (xc - hw - 30).toFixed(1)); setA(this.grpL[2 * k], 'x2', (xc - hw - 6).toFixed(1));
        setA(this.grpL[2 * k + 1], 'x1', (xc + hw + 6).toFixed(1)); setA(this.grpL[2 * k + 1], 'x2', (xc + hw + 30).toFixed(1));
      }
    }
    // v0.85b pre-pass: text width of every label that gets a plain selection box (0 = no box) - for the neighbour gap below
    const selW: number[] = [];
    for (let k = 0; k < 5; k++) {
      const it = m.items[k] || NONE;
      if (it.kind === 'none' || it.box || !selected(it, k)) { selW.push(0); continue; }
      let v = values ? values(k) : undefined;
      if (v === undefined && (it.kind === 'tog' || it.kind === 'val') && it.lv) {
        const x = num(it.lv); v = it.fmt ? it.fmt(x) : (x ? String(Math.round(x)) : '---');
      }
      const l = v !== undefined ? [it.label[0] || '', v] : it.dyn ? it.dyn() : it.label;
      const fs = Math.max(...l.map(t => (t || '').length)) >= 6 ? this.st.long : this.st.label;
      selW.push(Math.max(...l.map(s => this.st.mono ? monoW(s || '', fs, this.st.cond) : this.st.cond ? advC(s || '', fs) : labelW(s || '', fs))));
    }
    for (let k = 0; k < 5; k++) {
      const it = m.items[k] || NONE;
      let v = values ? values(k) : undefined;
      if (v === undefined && (it.kind === 'tog' || it.kind === 'val') && it.lv) {
        const x = num(it.lv); v = it.fmt ? it.fmt(x) : (x ? String(Math.round(x)) : '---');
      }
      const l = v !== undefined ? [it.label[0] || '', v] : it.dyn ? it.dyn() : it.label;
      setT(this.labels[k][0], l[0] || ''); setT(this.labels[k][1], l[1] || '');
      // FMS build 2: six-letter labels side by side (SCROLL SCROLL CURSOR) touched at the full size - long labels a size smaller
      const fs = Math.max(...l.map(t => (t || '').length)) >= 6 ? this.st.long : this.st.label;
      setA(this.labels[k][0], 'font-size', fs); setA(this.labels[k][1], 'font-size', fs);
      const code = it.box ? it.box() : -1;
      const bh = this.st.boxH, pitch = this.st.pitch;                  // v1.34: per style (the condensed MFD labels are taller)
      if (it.box && code >= 0) {
        // part box: one line, or one word of a two-word line (char width ~0.0165 H; v1.34 condensed labels: the font's advances)
        const cw = S(0.0165), line_ = code === BOX.L1 || code === BOX.W1L || code === BOX.W1R ? 1 : 0, t = l[line_] || '';
        const pw = (s: string): number => this.st.mono ? monoW(s, fs, this.st.cond) : this.st.cond ? advC(s, fs) : s.length * cw;
        let x0 = KEY_X[k + 1] - pw(t) / 2, w = pw(t);
        if (code >= BOX.W0L) {
          const sp = t.indexOf(' '), left = code === BOX.W0L || code === BOX.W1L;
          const a = left ? 0 : sp + 1, b = left ? sp : t.length;
          x0 = x0 + pw(t.substring(0, a)); w = pw(t.substring(a, b));
        }
        const both = code === BOX.BOTH, y0 = Y(this.labelY) - bh / 2 + (both ? 0 : line_ * pitch);
        setA(this.boxes[k], 'x', x0 - S(0.006)); setA(this.boxes[k], 'y', y0);
        setA(this.boxes[k], 'width', w + S(0.012)); setA(this.boxes[k], 'height', bh + (both ? pitch : 0));
        show(this.boxes[k], true);
        continue;
      }
      const sel = it.kind !== 'none' && !it.box && selected(it, k);
      if (sel) {
        // v0.85b: box = widest line (estimated advance widths at the label's own size) + 4 px each side; next to another boxed label
        // the padding shrinks (to 2 px min) so the two boxes keep BOX_GAP between them (WAYPNT IDENT + NAVAID AIR PRT)
        const lines = l[1] ? 2 : 1, tw = selW[k];
        let pad = 4;
        for (const n of [k - 1, k + 1]) {
          if (n < 0 || n > 4 || selW[n] <= 0) { continue; }
          const sp = Math.abs(KEY_X[n + 1] - KEY_X[k + 1]);
          pad = Math.min(pad, Math.max(2, (sp - BOX_GAP - (tw + selW[n]) / 2) / 2));
        }
        const wpx = tw + 2 * pad;
        setA(this.boxes[k], 'x', KEY_X[k + 1] - wpx / 2); setA(this.boxes[k], 'y', Y(this.labelY) - bh / 2);
        setA(this.boxes[k], 'width', wpx); setA(this.boxes[k], 'height', bh + (lines - 1) * pitch);
      }
      show(this.boxes[k], sel);
    }
  }
}

/** bezel key / knob H events from the model (msfs/make_cfg.py du_components): H:DO328_<id>_KEY0..5, _KNOB_INC / _KNOB_DEC */
export function parseKey(ev: string, id: string): { key?: number; knob?: number } | null {
  const pre = `DO328_${id}_`;
  if (!ev || ev.indexOf(pre) !== 0) { return null; }
  const r = ev.substring(pre.length);
  if (r.indexOf('KEY') === 0) { return { key: parseInt(r.substring(3), 10) }; }
  if (r === 'KNOB_INC') { return { knob: 1 }; }
  if (r === 'KNOB_DEC') { return { knob: -1 }; }
  return null;
}

/** screen-side fallback: tap the key labels / knob label on the glass (also handy in the DevMode panel view) */
export function addTapZones(root: HTMLElement, onKey: (k: number) => void, onKnob: (d: number) => void, labelTop: number): void {
  const zone = (x: number, w: number, fn: () => void): void => {
    const d = document.createElement('div');
    d.style.position = 'absolute'; d.style.left = `${x - w / 2}px`; d.style.top = `${labelTop}px`; d.style.width = `${w}px`;
    d.style.height = `${H - labelTop}px`; d.style.zIndex = '5';
    let last = 0; const h = (): void => { const t = Date.now(); if (t - last > 250) { last = t; fn(); } };
    d.addEventListener('mouseup', h); d.addEventListener('click', h); root.appendChild(d);
  };
  for (let k = 0; k <= 5; k++) { zone(KEY_X[k], k === 0 ? 80 : 92, () => onKey(k)); }
  zone(KNOB_X - 30, 60, () => onKnob(-1)); zone(KNOB_X + 25, 50, () => onKnob(1));
}

export const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
export const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
/** DU power (msfs elec model circuits: EICAS = ESS BUS, MFD 1 = DC BUS 1, MFD 2 = DC BUS 2, sys/elec_model.py) */
export const busOk = (idx: number): boolean => { const v = num(`ELECTRICAL BUS VOLTAGE:${idx}`, 'volts'); return v > 18 && v < 32; };
/** overhead dimmer 0..100 -> black overlay opacity (fully dark only below ~5 %) */
export const dimOpacity = (dim: number): number => 1 - Math.min(1, 0.08 + 0.92 * Math.max(0, Math.min(100, dim)) / 100);
