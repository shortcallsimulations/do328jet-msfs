// DO328JET FMS - CD-810 display renderer: draws the 24 x 9 Grid as SVG (one text cell per character, changed cells only).
// Raster 620 x 400 px over the CKPT_PED_CDU_Screen quad (v0.76 / build_cdu.py CD-810 v4: 110.8 x 71.5 mm, aspect 1.55 from the author's CDU
// photos; was 554 x 400 for the v3.6 handout screen, aspect 1.384).
// Font: the sim's Roboto (as the DUs) drawn narrow to the CDU's tall character cell; large = data / title / scratchpad, small = labels.
// v0.48 (the author's photo of a 328 CDU BITE page): glyphs widened (x scale 0.62 -> 0.78) and medium weight - the real characters nearly
// fill their cells (24 across the screen), the old ones looked letter-spaced; the BITE colour bars confirm the palette below.  Zeros are slashed (FMZ-2000 POM: 'Ø' zero, letter O plain).  Inverse cells: coloured box, black character.
// Colours (POM table 3-2): white titles / prompts, green lateral data, cyan vertical / atmospheric, magenta TO, yellow FROM, orange
// flight plan names, amber alerting.  ESTIMATED hues (no colour chips in the guide).
import { COLS, Cell, Col, Grid, ROWS } from './Grid';

export const CDU_W = 620, CDU_H = 400;                    // v0.76: 554 -> 620 (wider screen, same rows: the line keys keep their lines)
const NS = 'http://www.w3.org/2000/svg';
const PAD_X = 9, PAD_Y = 6, CW = (CDU_W - 2 * PAD_X) / COLS, RH = (CDU_H - 2 * PAD_Y) / ROWS, SX = 0.876;   // v0.76: 0.78 x 602 / 536 - glyphs keep filling the wider cells
const FS_BIG = 37, FS_SMALL = 28;
export const CDU_COL: Record<Col, string> = {
  w: '#FFFFFF', g: '#2BFF4A', c: '#22E5FF', m: '#FF4DF5', y: '#FFF22E', o: '#FF9F2E', a: '#FFB800',
};
function el<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag) as SVGElementTagNameMap[K];
  for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); }
  return e;
}
interface CellView { box: SVGRectElement; txt: SVGTextElement; slash: SVGLineElement; sym: SVGPathElement; x: number; top: number; key: string }
// v0.60 (the author 2026-10-12 sim test: 'still have weird squares on fms'): the sim's Roboto has no degree sign, triangles or arrows - those
// cells are drawn as SVG paths in the cell box instead (unit square: x 0..1 across the cell, y 0..1 down the row)
type SymFn = (ox: number, oy: number, w: number, h: number) => string;
const P = (ox: number, oy: number, w: number, h: number, u: number, v: number): string => (ox + u * w).toFixed(2) + ',' + (oy + v * h).toFixed(2);
const SYM: Record<string, { d: SymFn; fill: boolean }> = {
  '°': { d: (ox, oy, w, h) => { const r = 0.15 * w, ry = 0.11 * h; return 'M' + P(ox, oy, w, h, 0.35, 0.24) + ' a' + r.toFixed(2) + ',' + ry.toFixed(2) + ' 0 1,0 ' + (2 * r).toFixed(2) + ',0'
                                   + ' a' + r.toFixed(2) + ',' + ry.toFixed(2) + ' 0 1,0 ' + (-2 * r).toFixed(2) + ',0'; }, fill: false },
  '▶': { d: (ox, oy, w, h) => 'M' + P(ox, oy, w, h, 0.22, 0.30) + ' L' + P(ox, oy, w, h, 0.82, 0.55) + ' L' + P(ox, oy, w, h, 0.22, 0.80) + ' Z', fill: true },
  '◀': { d: (ox, oy, w, h) => 'M' + P(ox, oy, w, h, 0.78, 0.30) + ' L' + P(ox, oy, w, h, 0.18, 0.55) + ' L' + P(ox, oy, w, h, 0.78, 0.80) + ' Z', fill: true },
  '↑': { d: (ox, oy, w, h) => 'M' + P(ox, oy, w, h, 0.5, 0.88) + ' L' + P(ox, oy, w, h, 0.5, 0.30) + ' M' + P(ox, oy, w, h, 0.24, 0.52) + ' L' + P(ox, oy, w, h, 0.5, 0.24)
                             + ' L' + P(ox, oy, w, h, 0.76, 0.52), fill: false },
  '↓': { d: (ox, oy, w, h) => 'M' + P(ox, oy, w, h, 0.5, 0.20) + ' L' + P(ox, oy, w, h, 0.5, 0.78) + ' M' + P(ox, oy, w, h, 0.24, 0.56) + ' L' + P(ox, oy, w, h, 0.5, 0.84)
                             + ' L' + P(ox, oy, w, h, 0.76, 0.56), fill: false },
  // v0.84: box prompt (required entry), one outlined box per cell
  '□': { d: (ox, oy, w, h) => 'M' + P(ox, oy, w, h, 0.16, 0.22) + ' L' + P(ox, oy, w, h, 0.84, 0.22) + ' L' + P(ox, oy, w, h, 0.84, 0.86)
                             + ' L' + P(ox, oy, w, h, 0.16, 0.86) + ' Z', fill: false },
};

export class CduRenderer {
  public readonly svg: SVGSVGElement;
  private readonly cells: CellView[][] = [];
  constructor(parent: Element) {
    this.svg = el('svg', { width: CDU_W, height: CDU_H, viewBox: `0 0 ${CDU_W} ${CDU_H}` });
    (this.svg as unknown as HTMLElement).style.position = 'absolute';
    (this.svg as unknown as HTMLElement).style.left = '0'; (this.svg as unknown as HTMLElement).style.top = '0';
    parent.appendChild(this.svg);
    el('rect', { x: 0, y: 0, width: CDU_W, height: CDU_H, fill: '#000' }, this.svg);
    const boxes = el('g', {}, this.svg);
    const narrow = el('g', { transform: `scale(${SX},1)` }, this.svg);
    for (let r = 0; r < ROWS; r++) {
      const row: CellView[] = [];
      const top = PAD_Y + r * RH, base = top + RH * 0.80;
      for (let c = 0; c < COLS; c++) {
        const x = PAD_X + c * CW, cx = (x + CW / 2) / SX;
        const box = el('rect', { x: x - 0.3, y: top + RH * 0.10, width: CW + 0.6, height: RH * 0.80, fill: '#FFF', visibility: 'hidden' }, boxes);
        const txt = el('text', { x: cx, y: base, 'font-family': 'Roboto, Arial, sans-serif', 'font-size': FS_BIG, 'font-weight': '500', 'text-anchor': 'middle', fill: '#FFF' }, narrow);
        const sym = el('path', { d: '', fill: 'none', stroke: '#FFF', 'stroke-width': 2.2, visibility: 'hidden' }, boxes);
        const slash = el('line', { x1: cx - 6 / SX, y1: base - 2, x2: cx + 6 / SX, y2: base - FS_BIG * 0.70, stroke: '#FFF', 'stroke-width': 2.4, visibility: 'hidden' }, narrow);
        row.push({ box, txt, slash, sym, x, top, key: '' });
      }
      this.cells.push(row);
    }
  }
  public draw(g: Grid): void {
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) { this.cell(this.cells[r][c], g.rows[r][c]); }
    }
  }
  private cell(v: CellView, s: Cell): void {
    const key = s.ch + (s.big ? 'B' : 'b') + s.col + (s.inv ? 'I' : 'i');
    if (key === v.key) { return; }
    v.key = key;
    const col = CDU_COL[s.col] || '#FFF', blank = s.ch === ' ';
    const fs = s.big ? FS_BIG : FS_SMALL;
    const sy = SYM[s.ch];
    v.txt.textContent = blank || sy ? '' : s.ch;
    if (sy) {                                                    // symbol cell: path scaled into the cell (small font = 0.8 x)
      const k = s.big ? 1 : 0.8, w = CW * k, h = RH * k, ox = v.x + (CW - w) / 2, oy = v.top + (RH - h) * 0.7, c2 = s.inv ? '#000' : col;
      const d = sy.d(ox, oy, w, h);
      v.sym.setAttribute('d', d); v.sym.setAttribute('visibility', 'visible');
      v.sym.setAttribute('fill', sy.fill ? c2 : 'none'); v.sym.setAttribute('stroke', c2);
    } else { v.sym.setAttribute('visibility', 'hidden'); }
    v.txt.setAttribute('font-size', String(fs));
    v.txt.setAttribute('fill', s.inv ? '#000' : col);
    v.box.setAttribute('visibility', s.inv ? 'visible' : 'hidden');
    if (s.inv) { v.box.setAttribute('fill', col); }
    if (s.ch === '0') {
      const cx = parseFloat(v.txt.getAttribute('x') || '0'), base = parseFloat(v.txt.getAttribute('y') || '0'), w = (s.big ? 6 : 4.6) / SX;
      v.slash.setAttribute('x1', String(cx - w)); v.slash.setAttribute('x2', String(cx + w));
      v.slash.setAttribute('y1', String(base - 2)); v.slash.setAttribute('y2', String(base - fs * 0.70));
      v.slash.setAttribute('stroke', s.inv ? '#000' : col); v.slash.setAttribute('stroke-width', s.big ? '2.4' : '2');
      v.slash.setAttribute('visibility', 'visible');
    } else { v.slash.setAttribute('visibility', 'hidden'); }
  }
}
