/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD compass display format (v0.85, 2026-10-19; the author: 'Since you're going into the TMJ you can also add the MFD compass
// display').  Source: TMJ 31 Ind. & Rec. Fig. 58 'MFD Compass Display' (328-300): full compass rose round a fixed aircraft symbol, lubber
// line, drift bug, heading bug, course select / desired track pointer with the lateral deviation bar and two dots each side, vertical
// deviation scale on the right (four dots + centre box), select heading readout top left, CRS / DTK readout bottom left, distance /
// ident / time-to-go bottom right, navigation source annunciator top right, WX field + SAT / TAS / GS in the lower band (no vertical
// profile).  Autoflight p. 20 'Navigation Source Select': the source drives 'the PFDs HSI and the compass rose display on the MFD';
// p. 21: the bearing pointers show 'on the PFDs HSI and on the MFD (when applicable)'; p. 32: the VOR / LOC preview shows 'on either
// HSI compass (and on the MFD compass display)'.  Colours as the PFD HSI (green VOR / LOC, magenta FMS, cyan heading bug, dim white
// preview, magenta drift bug with the FMS - v0.84 video frames); sizes scaled from the PFD rose (INFERRED - the figure is black and white).
// The MapPage keeps the header / readouts / lower band; this class draws the rose and its pointers.
import { C, S, W, Y, hdgBug, line, num, poly, rect, setA, show, svg, text as text0 } from './DuKit';
/** v1.34b (the author: wider letter spacing 'should apply to all text'): every text on this page is fixed-pitch (DuKit text mono) */
const text = (p: Element, x: number, y: number, t: string, o: Parameters<typeof text0>[4] = {}): SVGTextElement => text0(p, x, y, t, { ...o, mono: true });
import { BRG, PREV } from '../shared/LVars';

const D2R = Math.PI / 180;
const DIM = '#BDBDBD';
const FSM = S(0.025), FSB = S(0.029);
/** rose centre / radius (Fig. 58: centre at 36 % of the screen height, outer tick radius 27 % of the height / 36 % of the width - the
 *  art is taller than the glass, r between the two); Fig. 58 proportions (fractions of the
 *  rose radius): lateral dots 0.27 / 0.54, deviation bar +-0.29, course pointer head 0.70 .. 0.56 with the shaft on to 0.84 and in to
 *  0.32, tail 0.32 .. 0.84; vertical scale dots at the same spacing; full scale = 2.5 dots (as the PFD) */
export const CMP = { cx: W / 2, cy: Y(0.36), r: S(0.28), dot: 66, full: 165, gsx: W - 40, gdot: 66 };
const wrap180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
function path(p: Element, d: string, o: { stroke?: string; fill?: string; sw?: number } = {}): SVGPathElement {
  return svg('path', { d, fill: o.fill || 'none', stroke: o.stroke || 'none', 'stroke-width': o.sw || 2, 'stroke-linejoin': 'round' }, p);
}

export class CompassFmt {
  public readonly g: SVGGElement;
  private card: SVGGElement; private bug: SVGGElement; private trkT: SVGPathElement;
  private crsG: SVGGElement; private crsFill: Element[] = []; private cdi: SVGLineElement; private toFrom: SVGPolygonElement; private crsCol = '';
  private brg: SVGGElement[] = [];
  private pvG: SVGGElement; private pvCdi: SVGRectElement;
  private gsG: SVGGElement; private gsPtr: SVGPolygonElement; private gsPv: SVGPolygonElement;
  private fail: SVGGElement;
  private hdgHeld = 0;

  constructor(parent: Element) {
    const g = this.g = svg('g', {}, parent), h = CMP;
    // ---- rotating card: ticks every 5 deg (10 deg long), labels every 30 deg (N / E / S / W letters), as the PFD rose
    this.card = svg('g', {}, g);
    let d = '';
    for (let a = 0; a < 360; a += 5) {
      const s = Math.sin(a * D2R), c = Math.cos(a * D2R), len = a % 10 === 0 ? 26 : 15;
      d += `M ${(h.cx + h.r * s).toFixed(1)} ${(h.cy - h.r * c).toFixed(1)} L ${(h.cx + (h.r - len) * s).toFixed(1)} ${(h.cy - (h.r - len) * c).toFixed(1)} `;
      if (a % 30 === 0) {
        const lbl = a === 0 ? 'N' : a === 90 ? 'E' : a === 180 ? 'S' : a === 270 ? 'W' : String(a / 10);
        const x = h.cx + (h.r - 50) * s, y = h.cy - (h.r - 50) * c;
        const t = text(this.card, x, y, lbl, { anchor: 'middle', size: a % 90 === 0 ? FSB : FSM });
        t.setAttribute('dominant-baseline', 'central'); t.setAttribute('transform', `rotate(${a} ${x.toFixed(1)} ${y.toFixed(1)})`);
      }
    }
    path(this.card, d, { stroke: C.white, sw: 3 });
    // fixed 45-deg index marks
    for (const a of [45, 135, 225, 315]) {
      const s = Math.sin(a * D2R), c = Math.cos(a * D2R);
      line(g, h.cx + (h.r + 5) * s, h.cy - (h.r + 5) * c, h.cx + (h.r + 20) * s, h.cy - (h.r + 20) * c, C.white, 3);
    }
    // drift bug (ground track 'T', magenta with the FMS) under the lubber triangle; heading bug (cyan, notched) on the card rim
    this.trkT = path(g, `M ${h.cx} ${h.cy - h.r - 2} L ${h.cx} ${h.cy - h.r - 19} M ${h.cx - 7} ${h.cy - h.r - 19} L ${h.cx + 7} ${h.cy - h.r - 19}`, { stroke: C.white, sw: 2.8 });
    poly(g, [[h.cx, h.cy - h.r + 2], [h.cx - 13, h.cy - h.r - 20], [h.cx + 13, h.cy - h.r - 20]], { stroke: C.white, sw: 2.8, fill: C.black });
    // v1.34: the Primus block bug of the PFD rose / MFD arc (the author's OY-NCJ frames) - INFERRED for this format (Fig. 58 is black and white)
    this.bug = hdgBug(g, h.cx, h.cy - h.r, C.cyan);
    // bearing pointers 1 (cyan circle, single line) and 2 (white diamond, double line) - as the PFD HSI (FCOM p. 7 drawing)
    this.brg = [this.brgPtr(g, 1), this.brgPtr(g, 2)];
    // preview course pointer (hollow, dim white) under the course pointer
    const R = (f: number): number => Math.round(f * h.r);
    const ptr = (w: number): [number, number][] => [[h.cx - w, h.cy - R(0.84)], [h.cx + w, h.cy - R(0.84)], [h.cx + w, h.cy - R(0.70)], [h.cx + 16, h.cy - R(0.56)],
      [h.cx + w, h.cy - R(0.56)], [h.cx + w, h.cy - R(0.32)], [h.cx - w, h.cy - R(0.32)], [h.cx - w, h.cy - R(0.56)], [h.cx - 16, h.cy - R(0.56)], [h.cx - w, h.cy - R(0.70)]];
    { const st = { fill: 'none', stroke: DIM, sw: 2.2 };
      this.pvG = svg('g', {}, g);
      poly(this.pvG, [[h.cx - 5, h.cy - R(0.84)], [h.cx + 5, h.cy - R(0.84)], [h.cx + 5, h.cy - R(0.72)], [h.cx + 16, h.cy - R(0.56)], [h.cx + 5, h.cy - R(0.56)],
        [h.cx + 5, h.cy - R(0.32)], [h.cx - 5, h.cy - R(0.32)], [h.cx - 5, h.cy - R(0.56)], [h.cx - 16, h.cy - R(0.56)], [h.cx - 5, h.cy - R(0.72)]], st);
      rect(this.pvG, h.cx - 5, h.cy + R(0.32), 10, R(0.84) - R(0.32), st);
      this.pvCdi = rect(this.pvG, h.cx - 5, h.cy - R(0.29), 10, 2 * R(0.29), st); }
    // course pointer (head with the shaft through it to the rim, Fig. 58) with the lateral deviation bar, two dots each side, TO / FROM
    this.crsG = svg('g', {}, g);
    for (const dx of [-2, -1, 1, 2]) { svg('circle', { cx: h.cx + dx * h.dot, cy: h.cy, r: 7, fill: 'none', stroke: C.white, 'stroke-width': 2.5 }, this.crsG); }
    this.crsFill.push(poly(this.crsG, ptr(4), { fill: C.green }));
    this.crsFill.push(rect(this.crsG, h.cx - 4, h.cy + R(0.32), 8, R(0.84) - R(0.32), { fill: C.green }));
    this.cdi = line(this.crsG, h.cx, h.cy - R(0.29), h.cx, h.cy + R(0.29), C.green, 8);
    this.toFrom = poly(this.crsG, [[h.cx + 40, h.cy - 62], [h.cx + 29, h.cy - 42], [h.cx + 51, h.cy - 42]], { fill: C.green }) as SVGPolygonElement;
    this.crsFill.push(this.toFrom);
    // aircraft symbol (white outline airplane, fixed - Fig. 58 draws the MAP format's airplane)
    { const k = 1.1, hp: [number, number][] = [[0, -30], [3.5, -26], [3.5, -9], [29, 4], [29, 9], [3.5, 3], [3.5, 17], [12, 23], [12, 27], [2, 26], [0, 28]];
      const pts = hp.concat(hp.slice(1, -1).reverse().map(([a, b]) => [-a, b] as [number, number])).map(([a, b]) => [h.cx + a * k, h.cy + b * k] as [number, number]);
      poly(g, pts, { fill: C.black, stroke: C.white, sw: 2.5 }); }
    // vertical deviation scale (right, Fig. 58: dots + centre box) with the glideslope (green) / VNAV path (magenta) pointer
    this.gsG = svg('g', {}, g);
    for (const k of [-2, -1, 1, 2]) { svg('circle', { cx: h.gsx, cy: h.cy + k * h.gdot, r: 6, fill: 'none', stroke: C.white, 'stroke-width': 2.5 }, this.gsG); }
    rect(this.gsG, h.gsx - 7, h.cy - 7, 14, 14, { stroke: C.white, sw: 2.5 });
    this.gsPtr = poly(this.gsG, [[h.gsx - 16, h.cy], [h.gsx, h.cy - 9], [h.gsx + 16, h.cy], [h.gsx, h.cy + 9]], { fill: C.green, stroke: C.black, sw: 1 }) as SVGPolygonElement;
    // glideslope preview (FCOM p. 32 'vertical deviation preview scale', as the PFD): hollow dim white pointer on the same scale
    this.gsPv = poly(this.gsG, [[h.gsx - 16, h.cy], [h.gsx, h.cy - 9], [h.gsx + 16, h.cy], [h.gsx, h.cy + 9]], { fill: 'none', stroke: DIM, sw: 2 }) as SVGPolygonElement;
    // heading invalid (AHRS failed / aligning): card frozen, pointers removed, red stacked HDG / FAIL (as the MAP format)
    this.fail = svg('g', {}, g);
    rect(this.fail, h.cx - 42, h.cy - h.r + 64, 84, 66, { stroke: C.red, sw: 2, fill: C.black });
    text(this.fail, h.cx, h.cy - h.r + 84, 'HDG', { anchor: 'middle', size: FSB, fill: C.red });
    text(this.fail, h.cx, h.cy - h.r + 111, 'FAIL', { anchor: 'middle', size: FSB, fill: C.red });
  }

  /** bearing pointer about the rose centre, pointing up (rotated by update) */
  private brgPtr(p: Element, k: 1 | 2): SVGGElement {
    const h = CMP, cx = h.cx, cy = h.cy, r = h.r, gg = svg('g', {}, p), c = k === 1 ? C.cyan : C.white, i0 = 0.40 * r, sw = 2.8;
    if (k === 1) {
      const yc = cy - 0.68 * r, rc = 13;
      path(gg, `M ${cx} ${cy - r + 8} L ${cx} ${yc - rc} M ${cx} ${yc + rc} L ${cx} ${cy - i0} M ${cx} ${cy + i0} L ${cx} ${cy + r - 8}`, { stroke: c, sw });
      svg('circle', { cx, cy: yc, r: rc, fill: 'none', stroke: c, 'stroke-width': sw }, gg);
    } else {
      const yd = cy - 0.70 * r, w = 6, dh = 22, dw = 14, yt = cy + 0.80 * r;
      path(gg, `M ${cx} ${cy - r + 8} L ${cx} ${yd - dh} M ${cx - w} ${yd + dh * (1 - w / dw)} L ${cx - w} ${cy - i0} M ${cx + w} ${yd + dh * (1 - w / dw)} L ${cx + w} ${cy - i0} ` +
        `M ${cx - w} ${cy + i0} L ${cx - w} ${yt} L ${cx + w} ${yt} L ${cx + w} ${cy + i0} M ${cx} ${yt} L ${cx} ${cy + r - 8}`, { stroke: c, sw });
      poly(gg, [[cx, yd - dh], [cx + dw, yd], [cx, yd + dh], [cx - dw, yd]], { stroke: c, sw, fill: 'none' });
    }
    return gg;
  }

  /** side = this MFD's DCP side (nav source, preview, bearing pointers); hdgF = this side's AHRS heading invalid */
  public update(side: number, hdgF: boolean): void {
    const h = CMP, i = side;
    if (!hdgF) { this.hdgHeld = num('PLANE HEADING DEGREES MAGNETIC', 'degree'); }
    const hdg = this.hdgHeld, rot = (a: number): string => `rotate(${a.toFixed(2)} ${h.cx} ${h.cy})`;
    show(this.fail, hdgF);
    setA(this.card, 'transform', rot(-hdg));
    const gs = num('GROUND VELOCITY', 'knots'), drift = gs > 30 ? wrap180(num('GPS GROUND MAGNETIC TRACK', 'degree') - hdg) : 0;
    const fms = num(`L:DO328_NAVSRC_${i}`) > 0.5, fmsOk = fms && num('L:DO328_FMS_VALID') > 0.5;
    setA(this.trkT, 'transform', rot(drift)); setA(this.trkT, 'stroke', fms ? C.magenta : C.white); show(this.trkT, !hdgF);
    const bug = num('AUTOPILOT HEADING LOCK DIR:1', 'degree');
    setA(this.bug, 'transform', rot(wrap180(bug - hdg))); show(this.bug, !hdgF);
    // course pointer / deviation (as the PFD HSI: FMS = DTK, cross-track over the FMS full scale; VOR / LOC = OBS, NAV CDI)
    const crs = fms ? num('L:DO328_FMS_DTK') : num(`NAV OBS:${i}`, 'degree'), col = fms ? C.magenta : C.green;
    if (col !== this.crsCol) { this.crsCol = col; for (const e of this.crsFill) { setA(e, 'fill', col); } setA(this.cdi, 'stroke', col); }
    setA(this.crsG, 'transform', hdgF ? '' : rot(wrap180(crs - hdg)));
    for (const e of this.crsFill) { if (e !== this.toFrom) { show(e, !hdgF); } }
    const hasNav = fms ? fmsOk : num(`NAV HAS NAV:${i}`, 'bool') > 0.5, loc = !fms && num(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5;
    const fsd = Math.max(0.1, num('L:DO328_FMS_FSD') || 5);
    const cdiN = fms ? -num('L:DO328_FMS_XTK') / fsd * 127 : num(`NAV CDI:${i}`, 'number');
    setA(this.cdi, 'transform', `translate(${hasNav ? (clamp(cdiN / 127, -1, 1) * h.full).toFixed(1) : '0'} 0)`); show(this.cdi, hasNav && !hdgF);
    const tf = fms ? (fmsOk ? 1 : 0) : Math.round(num(`NAV TOFROM:${i}`, 'enum'));
    show(this.toFrom, hasNav && !loc && tf > 0 && !hdgF);
    setA(this.toFrom, 'transform', tf === 2 ? `rotate(180 ${h.cx + 40} ${h.cy - 52})` : '');
    // preview (FCOM p. 32): onside VOR / LOC course as the hollow dim white pointer with its deviation bar once a station is received
    const pv = fms && num(PREV.ON(i)) > 0.5, pvNav = pv && num(`NAV HAS NAV:${i}`, 'bool') > 0.5;
    show(this.pvG, pv && !hdgF);
    if (pv) {
      setA(this.pvG, 'transform', rot(wrap180(num(`NAV OBS:${i}`, 'degree') - hdg)));
      show(this.pvCdi, pvNav); setA(this.pvCdi, 'transform', `translate(${(clamp(num(`NAV CDI:${i}`, 'number') / 127, -1, 1) * h.full).toFixed(1)} 0)`);
    }
    // bearing pointers (DCP circle / diamond selections of this side)
    for (const k of [1, 2] as const) {
      const src = Math.round(num(BRG.SRC(k, i))) % BRG.N;
      let rel: number | null = null;
      if (src === BRG.VOR) {
        if (num(`NAV HAS NAV:${k}`, 'bool') > 0.5 && num(`NAV HAS LOCALIZER:${k}`, 'bool') < 0.5) { rel = wrap180(num(`NAV RADIAL:${k}`, 'degree') + 180 - hdg); }
      } else if (src === BRG.ADF) {
        if (num(`ADF SIGNAL:${k}`, 'number') > 0 && num(`ADF ACTIVE FREQUENCY:${k}`, 'KHz') >= 100) { rel = wrap180(num(`ADF RADIAL:${k}`, 'degree')); }
      } else if (src === BRG.FMS) {
        if (num('L:DO328_FMS_VALID') > 0.5 && num('L:DO328_FMS_TO_ID') > 0) { rel = wrap180(num('L:DO328_FMS_TO_BRG') - hdg); }
      }
      const on = rel !== null && !hdgF; show(this.brg[k - 1], on);
      if (on) { setA(this.brg[k - 1], 'transform', rot(rel as number)); }
    }
    // vertical deviation: ILS glideslope (LOC source with a glideslope, green) or the FMS VNAV path (magenta), as the PFD scale; the
    // glideslope preview (hollow dim white) with the FMS source and V/L pushed
    const lim = 2.2 * h.gdot, gsi = (): string => `translate(0 ${clamp(num(`NAV GSI:${i}`, 'number') / 127 * 2.5 * h.gdot, -lim, lim).toFixed(1)})`;
    const hasGs = loc && num(`NAV HAS GLIDE SLOPE:${i}`, 'bool') > 0.5;
    const vdevOn = !hasGs && fms && num('L:DO328_FMS_VDEV_ON') > 0.5;
    const pvGs = pv && num(`NAV HAS GLIDE SLOPE:${i}`, 'bool') > 0.5;
    show(this.gsG, (hasGs || vdevOn || pvGs) && !hdgF); show(this.gsPtr, hasGs || vdevOn); show(this.gsPv, pvGs);
    if (hasGs) { setA(this.gsPtr, 'transform', gsi()); }
    if (vdevOn) { setA(this.gsPtr, 'transform', `translate(0 ${clamp(num('L:DO328_FMS_VDEV') / 250 * h.gdot, -lim, lim).toFixed(1)})`); }
    if (pvGs) { setA(this.gsPv, 'transform', gsi()); }
    setA(this.gsPtr, 'fill', vdevOn ? C.magenta : C.green);
  }
}
