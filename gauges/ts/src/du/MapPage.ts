/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD navigation formats MAP and PLAN (FMS build 2, 2026-10-08).  the author: 'Both as one build!'.
// Sources: TMJ 31 Figs. 56 (MFD Map Lateral Display), 57 (MFD Plan Display), 59 (Map Display Vertical Profile), 49 (MFD menus); TMJ 34
// (Navigation format MAP / PLAN, ranges 5 .. 1000 NM full scale); photo 'panel.jpg' (both MFDs in MAP on the ground: proportions,
// colours).  Layout in raster px from the photo (the TMJ art is taller than the glass); INFERRED where marked.
//   MAP   heading-up: compass arc +-62 deg (ticks 5 / 10 deg, labels every 30 deg), aircraft at 46 % height, full range = arc radius,
//         white half-range ring with labels, cyan heading bug, white drift 'T' on the arc, green track line from the aircraft (photo).
//   PLAN  north-up (true, 'TRU / N' top left), centred on the designator, the half-range circle round it, the aircraft symbol where it is.
//   Both: flight plan from the FMS (shared/MapBus): active leg magenta, others white, missed approach cyan (INFERRED); waypoints = white
//         4-point stars (TO waypoint magenta) with idents (FMS menu WAYPNT IDENT); navaids green / airports cyan (v0.85; FMS menu NAVAID AIRPRT);
//         designator box (FMS / CURSOR menus) with its bearing / distance; DTK (or CRS), lateral deviation, distance / ident / ETE of
//         the TO waypoint, wind arrow, FLT ID (FMS TAIL #, v1.54; was the sim ATC ID), nav source annunciator; lower band: radar box (blank - radar not modelled),
//         vertical profile (aircraft, altitude preselector, flight plan at its constraint altitudes, green - photo), SAT / TAS / GS.
//   Not modelled: lightning, holding-pattern symbols beyond the computed path.
// v0.85 (2026-10-19; the author: banana bar 'confirmed on TMJ indicating and recording fig 56', 'add the MFD compass display'): MAP format -
// TOC / BOD prediction arc (dashed green arc round the aircraft at the distance where the climb / descent reaches the preselected
// altitude - Fig. 56, green dotted in the London City 328-300 video frame), active flight plan leg green (video frames D-CMHB / London
// City, OY-NCJ photo; TMJ 34 14.4.1 colour rules 'Lateral - Green, TO Waypoint - Magenta'); no track line from the aircraft (none in the
// video frames / photo; Fig. 56's 'TRACK LINE' label points at a leg) - the dotted line of Figs. 56 / 57 runs from the aircraft through
// the flight plan designator (Fig. 56: ~8 deg / ~55 NM = its '9 deg / 55.0 NM' designator readout; Fig. 57: through the designator box)
// -> designator line, dotted white (the author 2026-10-19: 'the track T is off to the left and wherever that dashed line is moves to the
// right'); colours as the D-CMHB frame (the author: 'make the colors match D-CMHB'): navaids + idents green, airports cyan, wind magenta;
// third format COMPASS (TMJ 31 Fig. 58, du/CompassFmt.ts) - MFD FORMAT steps
// MAP -> PLAN -> COMPASS (INFERRED: Fig. 58 shows the same MAIN 1/2 menu with MFD FORMAT; the manuals name no other selection).
// Traffic + weather build (2026-10-09): overlay group for the TCAS traffic (du/TcasLayer.ts), WX annunciation field in the left box of the
// lower band (TMJ 34 Figs. 59 / 80) and EGPWS mode field under SAT / TAS / GS (Fig. 87); the radar / terrain picture is under the SVG
// (du/WxView.tsx, MfdInstrument).
import { DispLeg, DispPlan, LF } from '../shared/MapBus';
import { C, H, S, W, Y, cardTicks, hdgBug, line, monoW, num, poly, rect, setA, setT, show, svg, text as text0 } from './DuKit';
/** v1.34b (the author: wider letter spacing 'should apply to all text'): every text on this page is fixed-pitch (DuKit text mono) */
const text = (p: Element, x: number, y: number, t: string, o: Parameters<typeof text0>[4] = {}): SVGTextElement => text0(p, x, y, t, { ...o, mono: true });
import { PREV, REV, revSrc } from '../shared/LVars';
import { unpackTail2 } from '../fms/core/Format';
import { CompassFmt } from './CompassFmt';

export const RANGES = [5, 10, 25, 50, 100, 200, 300, 500, 1000];
export const fmtRange = (r: number): string => (Math.round(r * 10) / 10).toString();
export type FacKind = 'V' | 'VD' | 'VT' | 'D' | 'N' | 'A';
export interface MapFac { id: string; lat: number; lon: number; k: FacKind }
export interface MapState {
  fmt: number;              // 0 MAP, 1 PLAN, 2 COMPASS (v0.85)
  rng: number;              // RANGES index
  wptId: boolean;           // FMS menu WAYPNT IDENT
  navApt: boolean;          // FMS menu NAVAID AIRPRT
  /** v0.85b: the MFD is in its CURSOR menu - the designator line shows only then (the author 2026-10-19) */
  cursor?: boolean;
  /** designator: on a flight plan leg (global index) or free (CURSOR BRG / DIS) */
  des: { gi: number; free: { lat: number; lon: number } | null; follow: boolean };
}

const D2R = Math.PI / 180;
const PV_DIM = '#BDBDBD';                                             // v0.72 preview 'dim white' (as the PFD)
// v1.26 artwork pass (the author 2026-10-25: 'on the real MFD some of the text is a little bit larger than we have it now'; his OY-NCJ MFD
// frames rectified onto this raster / measured against the band and the compass): data rows 1.3x, idents / FLT ID 1.4x, heading box +
// cardinal letters + nav source 1.4x, range-ring labels 1.5x (were S(0.025) / S(0.021) / S(0.029))
const FSM = S(0.033), FSS = S(0.029), FSB = S(0.040), FSP = S(0.025);
/** MAP: aircraft position and compass radius (= full range); PLAN: centre (designator) */
export const MAPG = { cx: W / 2, cy: Y(0.46), r: S(0.325), half: 62, pcy: Y(0.38) };
export const CLIP = { x0: 4, x1: W - 4, y0: Y(0.098), y1: Y(0.568) };    // map symbols stop above the data rows (Fig. 56)
/** v1.34 (the author's OY-NCJ MFD frame: the route line runs on below the aircraft to ~0.615 H, the FROM ident 'DIRECT' cut there; the London
 *  City frame's TCAS ring reaches the DTK row): MAP format - lower edge of the map content (inside the compass circle, clear of the data
 *  rows at the sides; PLAN keeps CLIP.y1) */
export const CLIP_MAP_Y1 = Y(0.612);
const BAND = { y0: Y(0.648), y1: Y(0.882), xl: Math.round(W * 0.205), xr: Math.round(W * 0.755) };
const PROF = { x0: BAND.xl + 10, x1: BAND.xr - 10, y0: BAND.y0 + 30, y1: BAND.y1 - 36, ax: BAND.xl + 48 };   // altitude band leaves room for idents / constraints

const wrap180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
const norm360 = (a: number): number => ((a % 360) + 360) % 360;
const pad3 = (v: number): string => { let d = Math.round(norm360(v)); if (d === 0) { d = 360; } return String(d).padStart(3, '0'); };
/** initial great-circle bearing (true, deg) and distance (NM) */
export function brgDist(lat1: number, lon1: number, lat2: number, lon2: number): [number, number] {
  const p1 = lat1 * D2R, p2 = lat2 * D2R, dl = (lon2 - lon1) * D2R;
  const a = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  const d = 2 * Math.asin(Math.min(1, Math.sqrt(a))) * 3440.065;
  const y = Math.sin(dl) * Math.cos(p2), x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return [norm360(Math.atan2(y, x) / D2R), d];
}
/** point at bearing (true) / distance (NM) */
export function destPoint(lat: number, lon: number, brg: number, nm: number): { lat: number; lon: number } {
  const d = nm / 3440.065, b = brg * D2R, p1 = lat * D2R, l1 = lon * D2R;
  const p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b));
  const l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
  return { lat: p2 / D2R, lon: ((l2 / D2R) + 540) % 360 - 180 };
}
const str = (n: string): string => { const v = SimVar.GetSimVarValue(n, 'string') as unknown; return typeof v === 'string' ? v : ''; };
function path(p: Element, d: string, o: { stroke?: string; fill?: string; sw?: number; dash?: string } = {}): SVGPathElement {
  const e = svg('path', { d, fill: o.fill || 'none', stroke: o.stroke || 'none', 'stroke-width': o.sw || 2, 'stroke-linejoin': 'round' }, p);
  if (o.dash) { e.setAttribute('stroke-dasharray', o.dash); }
  return e;
}
const STAR = (r: number): string => {
  const k = r * 0.24;
  return `M 0 ${-r} L ${k} ${-k} L ${r} 0 L ${k} ${k} L 0 ${r} L ${-k} ${k} L ${-r} 0 L ${-k} ${-k} Z`;
};
const HEX = (r: number): string => {
  let d = ''; for (let k = 0; k < 6; k++) { const a = (k * 60 + 30) * D2R; d += `${k ? 'L' : 'M'} ${(r * Math.sin(a)).toFixed(1)} ${(-r * Math.cos(a)).toFixed(1)} `; }
  return d + 'Z';
};
/** navaid / airport symbols (cyan), origin = the facility */
const FAC_SYM: Record<FacKind, string> = {
  V: HEX(7) + ' M -1 0 L 1 0',
  VD: HEX(6) + ' M -9 -8 L 9 -8 L 9 8 L -9 8 Z',
  VT: HEX(6) + ' M -3 -5.2 L -7.5 -13 L -13.5 -9.5 L -9 -1.7 M 3 -5.2 L 7.5 -13 L 13.5 -9.5 L 9 -1.7 M -6 5.2 L -6 14 L 6 14 L 6 5.2',
  D: 'M -7 -7 L 7 -7 L 7 7 L -7 7 Z',
  N: 'M 0 -5 A 5 5 0 1 1 -0.01 -5 Z',
  A: 'M 0 -9 A 9 9 0 1 1 -0.01 -9 Z',
};

interface Pool<T extends Element> { items: T[]; n: number }
function take<T extends Element>(pl: Pool<T>, make: () => T): T {
  if (pl.n >= pl.items.length) { pl.items.push(make()); }
  const e = pl.items[pl.n++]; show(e, true); return e;
}
function finish<T extends Element>(pl: Pool<T>): void { for (let k = pl.n; k < pl.items.length; k++) { show(pl.items[k], false); } pl.n = 0; }

/** v1.29: time readout - '21' under an hour, '1+05' from an hour (MFD photo 'ETE 21') */
function hmm(min: number): string { const m = Math.floor(min); return m < 60 ? String(m) : `${Math.floor(m / 60)}+${String(m % 60).padStart(2, '0')}`; }
export class MapPage {
  /** v0.84: VOR / LOC preview on the MAP format - off (FCOM p. 32: HSI compass + MFD compass display only); v0.85: on the COMPASS format */
  public static MAP_PREVIEW = false;
  /** v1.25: hollow diamond (TOD / TOC, map and profile), half-diagonal r */
  public static DIAMOND(r: number): string { return `M 0 ${-r} L ${r} 0 L 0 ${r} L ${-r} 0 Z`; }
  /** v1.25: six-spoke asterisk at (x, y), radius r - the '*' of '*TOD' / '*TOC' (the font's '*' sits high) */
  public static ASTER(x: number, y: number, r: number): string {
    let d = '';
    for (const a of [90, 30, 150]) { const c = Math.cos(a * Math.PI / 180) * r, s = Math.sin(a * Math.PI / 180) * r; d += `M ${(x - c).toFixed(1)} ${(y - s).toFixed(1)} L ${(x + c).toFixed(1)} ${(y + s).toFixed(1)} `; }
    return d;
  }
  /** v0.85b: designator line (dotted white) always on - false (the author 2026-10-19 in flight: "I don't believe it should be displayed all of
   *  the time" -> "only ... when cursor is selected on the MFD"): shown only while the MFD is in the CURSOR menu (MapState.cursor) */
  public static DES_LINE = false;
  public readonly g: SVGGElement;
  private mapG: SVGGElement; private ringG: SVGGElement; private ringC: SVGPathElement; private ringL: SVGTextElement[] = [];
  private legPool: Pool<SVGPolylineElement> = { items: [], n: 0 };
  private facPool: Pool<SVGGElement> = { items: [], n: 0 };
  private wptPool: Pool<SVGGElement> = { items: [], n: 0 };
  private legG: SVGGElement; private facG: SVGGElement; private wptG: SVGGElement;
  // FMS build 3: lateral offset path (dashed magenta), alternate route (dashed cyan), TOD / TOC symbols; profile TOD
  private offLine!: SVGPolylineElement; private altLine!: SVGPolylineElement; private todG!: SVGGElement; private tocG!: SVGGElement; private profTod!: SVGGElement; private profToc!: SVGGElement;
  /** trk: v0.85 designator line - dotted white from the aircraft through the designator to the display edge (Figs. 56 / 57) */
  private trk: SVGLineElement; private des: SVGRectElement; private acPlan: SVGGElement;
  /** v0.85: TOC / BOD prediction arc (MAP), compass format, the vertical speed filter for the arc, the lower band's top line middle part */
  private tocArc!: SVGPathElement; private cmp!: CompassFmt; private vsF = NaN; private vsT = 0; private bandMid!: SVGLineElement;
  // MAP compass
  private arcG: SVGGElement; private ticks!: SVGPathElement; private card: SVGGElement; private bug: SVGGElement; private drift: SVGPathElement; private cardLbl: { e: SVGTextElement; k: number }[] = [];
  private hdgBox: SVGGElement; private hdgTxt: SVGTextElement; private selHdgL: SVGTextElement; private selHdgV: SVGTextElement;
  private truG: SVGGElement; private hdgFail: SVGGElement;
  private cardHdg = 0;                                               // v1.99Q: last valid magnetic heading (the card freezes on it with HDG FAIL)
  private fltBox: SVGRectElement; private fltTxt: SVGTextElement;
  private navSrc: SVGTextElement;
  // v0.72 preview (ghost needles, FCOM p. 32 'the preview course pointer is displayed in dim white on the MFD'): MAP format course pointer with its deviation bar, preview source, CRS readout timer
  private pvG!: SVGGElement; private pvCdi!: SVGRectElement; private pvSrc!: SVGTextElement; private pvObs = NaN; private pvObsT = -1e9;
  private dtkL: SVGTextElement; private dtkV: SVGTextElement; private xtk: SVGTextElement; private desTxt: SVGTextElement;
  private toDist: SVGTextElement; private toId: SVGTextElement; private toEte: SVGTextElement; private toEteL: SVGTextElement;
  private windG: SVGGElement; private windArr: SVGGElement; private windTxt: SVGTextElement;
  // lower band
  private sat: SVGTextElement; private tas: SVGTextElement; private gs: SVGTextElement;
  private profG: SVGGElement; private profLine: SVGPolylineElement; private asel: SVGLineElement; private profAc: SVGPathElement;
  private profPool: Pool<SVGGElement> = { items: [], n: 0 };
  /** v0.90: the profile's altitude band, kept while it still fits (MapPage.profBand) */
  private pBand: { lo: number; hi: number } | null = null;
  /** traffic + weather build: group on top of the clipped map content (TCAS traffic), WX annunciation field (left box of the lower
   *  band, TMJ 34 Figs. 59 / 80: mode, RCT / TGT, tilt, gain), EGPWS mode field (right column, Fig. 87) */
  public overlay!: SVGGElement;
  private wxF: SVGTextElement[] = []; private tiltArr!: SVGPathElement; private terrF: SVGTextElement[] = [];
  private side: number; private pvOn = false;
  private circClip: string; private clipR: SVGRectElement;
  private static clipN = 0;

  constructor(parent: Element, side = 1) {
    this.side = side;
    const g = this.g = svg('g', {}, parent);
    const M = MAPG;
    // ------------------------------------------------------------------ clipped map content
    const defs = svg('defs', {}, g), cid = `mfdclip${side}_${MapPage.clipN++}`;
    this.clipR = rect(svg('clipPath', { id: cid }, defs), CLIP.x0, CLIP.y0, CLIP.x1 - CLIP.x0, CLIP.y1 - CLIP.y0, { fill: '#fff' });
    // MAP: content also inside the compass radius (= full range, Fig. 56 shows nothing beyond the arc); PLAN: the rectangle only
    this.circClip = `mfdcirc${side}_${MapPage.clipN++}`;
    svg('circle', { cx: M.cx, cy: M.cy, r: M.r + 6, fill: '#fff' }, svg('clipPath', { id: this.circClip }, defs));
    this.mapG = svg('g', {}, svg('g', { 'clip-path': `url(#${cid})` }, g));
    this.ringG = svg('g', {}, this.mapG);
    this.ringC = path(this.ringG, '', { stroke: C.white, sw: 2 });
    this.ringL = [text(this.ringG, 0, 0, '', { anchor: 'middle', size: FSM }), text(this.ringG, 0, 0, '', { anchor: 'middle', size: FSM })];
    this.facG = svg('g', {}, this.mapG);
    this.trk = line(this.mapG, M.cx, M.cy, M.cx, M.cy - M.r, C.white, 2); this.trk.setAttribute('stroke-dasharray', '4 6');   // v0.85: designator line (Figs. 56 / 57)
    this.legG = svg('g', {}, this.mapG);
    this.altLine = poly(this.mapG, [], { stroke: C.cyan, sw: 2, closed: false }) as SVGPolylineElement; this.altLine.setAttribute('stroke-dasharray', '10 8');
    this.offLine = poly(this.mapG, [], { stroke: C.magenta, sw: 2.5, closed: false }) as SVGPolylineElement; this.offLine.setAttribute('stroke-dasharray', '12 8');
    this.wptG = svg('g', {}, this.mapG);
    // v1.25 (the author 2026-10-25, OY-NCJ / London City MFD frames: 'Here's the correct TOC and TOD markers'): a white hollow diamond on the
    // path, the label '*TOD' / '*TOC' (asterisk + name, white) to its LEFT (was a green circle with the name to the right, INFERRED)
    const mk = (lbl: string): SVGGElement => {
      const gg = svg('g', {}, this.mapG);
      path(gg, MapPage.DIAMOND(10), { stroke: C.white, sw: 2.5, fill: C.black });
      const xe = -15, r = FSS * 0.3; text(gg, xe, 0, lbl, { size: FSS, fill: C.white, anchor: 'end' });   // 'central' baseline: caps centre ~+2
      path(gg, MapPage.ASTER(xe - monoW(lbl, FSS) - r - 1, 2, r), { stroke: C.white, sw: 2 });   // v1.27: D-DIN 'TOD' 0.565 em / char; v1.34b fixed pitch
      return gg;
    };
    this.todG = mk('TOD'); this.tocG = mk('TOC');
    this.tocArc = path(this.mapG, '', { stroke: C.green, sw: 3, dash: '3 8' }); this.tocArc.setAttribute('stroke-linecap', 'round');
    this.des = rect(this.mapG, -9, -9, 18, 18, { stroke: C.white, sw: 2 });
    this.acPlan = svg('g', {}, this.mapG);
    MapPage.airplane(this.acPlan, 0, 0, 0.8);
    this.overlay = svg('g', {}, this.mapG);
    // ------------------------------------------------------------------ MAP compass arc (card rotates, clipped to +-62 deg)
    this.arcG = svg('g', {}, g);
    this.hdgFail = svg('g', {}, g);                                    // v0.48: AHRS heading invalid flag (red stacked HDG / FAIL)
    rect(this.hdgFail, M.cx - 42, M.cy - M.r + 52, 84, 66, { stroke: C.red, sw: 2, fill: C.black });
    text(this.hdgFail, M.cx, M.cy - M.r + 72, 'HDG', { anchor: 'middle', size: FSB, fill: C.red });
    text(this.hdgFail, M.cx, M.cy - M.r + 99, 'FAIL', { anchor: 'middle', size: FSB, fill: C.red });
    show(this.hdgFail, false);
    {
      // v1.89: no wedge clip-path (Coherent dropped it for single frames - full tick ring flicker): the ticks are drawn per update for
      // the visible +-62 deg only (DuKit.cardTicks), the labels stay on the rotating card (shown within +-55 deg), the bug is hidden off
      // the arc
      this.ticks = path(this.arcG, '', { stroke: C.white, sw: 3 });
      this.card = svg('g', {}, this.arcG);
      for (let k = 0; k < 360; k += 5) {
        const s = Math.sin(k * D2R), c = Math.cos(k * D2R);
        if (k % 30 === 0) {
          const lbl = k === 0 ? 'N' : k === 90 ? 'E' : k === 180 ? 'S' : k === 270 ? 'W' : String(k / 10);
          const x = M.cx + (M.r - 42) * s, y = M.cy - (M.r - 42) * c;
          const t = text(this.card, x, y, lbl, { anchor: 'middle', size: k % 90 === 0 ? FSB : FSM });
          t.setAttribute('transform', `rotate(${k} ${x.toFixed(1)} ${y.toFixed(1)})`);
          this.cardLbl.push({ e: t, k });
        }
      }
      // the arc itself (photo: continuous white arc under the ticks)
      const A2 = M.half * D2R;
      path(this.arcG, `M ${(M.cx - M.r * Math.sin(A2)).toFixed(1)} ${(M.cy - M.r * Math.cos(A2)).toFixed(1)} A ${M.r} ${M.r} 0 0 1 ${(M.cx + M.r * Math.sin(A2)).toFixed(1)} ${(M.cy - M.r * Math.cos(A2)).toFixed(1)}`,
        { stroke: C.white, sw: 2.5 });
      this.drift = path(this.arcG, `M ${M.cx} ${M.cy - M.r - 3} L ${M.cx} ${M.cy - M.r - 19} M ${M.cx - 6} ${M.cy - M.r - 19} L ${M.cx + 6} ${M.cy - M.r - 19}`,
        { stroke: C.white, sw: 2.5 });
      // v1.34 (UHQ face-on MFD, London City frame: the heading box's line runs down to the arc - no lubber triangle): triangle off; the
      // Primus heading bug - 50 x 24 px block outside the arc, dark V notch, over the lubber line (DuKit hdgBug; OY-NCJ / UHQ / video frames)
      line(this.arcG, M.cx, M.cy - M.r - 26, M.cx, M.cy - M.r - 1, C.white, 2);
      this.bug = hdgBug(svg('g', {}, this.arcG), M.cx, M.cy - M.r, C.cyan);      // v1.89: no clip - hidden off the arc (update)
      MapPage.airplane(this.arcG, M.cx, M.cy, 1);
      // v0.72 preview course pointer through the aircraft (as the PFD arc: hollow head / shaft, deviation bar, tail - dim white)
      { const r = M.r, st = { fill: 'none', stroke: PV_DIM, sw: 2 }, cx = M.cx, cy = M.cy;
        this.pvG = svg('g', {}, this.arcG);
        poly(this.pvG, [[cx, cy - r * 0.88], [cx - 12, cy - r * 0.77], [cx - 4, cy - r * 0.77], [cx - 4, cy - r * 0.44], [cx + 4, cy - r * 0.44], [cx + 4, cy - r * 0.77], [cx + 12, cy - r * 0.77]], st);
        rect(this.pvG, cx - 4, cy + r * 0.26, 8, r * 0.08, st);
        this.pvCdi = rect(this.pvG, cx - 4, cy - r * 0.42, 8, r * 0.65, st); }
    }
    // ------------------------------------------------------------------ v0.85 compass format (TMJ 31 Fig. 58)
    this.cmp = new CompassFmt(g); show(this.cmp.g, false);
    // ------------------------------------------------------------------ header
    // v1.34 (OY-NCJ frame 67 x 38 px, its bottom on the heading bug; UHQ / London City / video frames: 24 - 33 px above the arc, a short
    // lubber line between): 72 x 40, bottom 26 px above the arc (was 80 x 47 at the top, 53 px above the arc)
    this.hdgBox = svg('g', {}, g);
    { const yb = M.cy - M.r - 26;
      rect(this.hdgBox, M.cx - 36, yb - 40, 72, 40, { stroke: C.white, sw: 2.5, fill: C.black });
      this.hdgTxt = text(this.hdgBox, M.cx, yb - 20 + 1, '', { anchor: 'middle', size: FSB }); }   // lubber line: arcG, under the bug
    this.selHdgL = text(g, 52, Y(0.033), 'HDG', { size: FSM, fill: C.cyan });
    this.selHdgV = text(g, 52, Y(0.064), '', { size: FSM, fill: C.cyan });
    this.truG = svg('g', {}, g);
    text(this.truG, 40, Y(0.033), 'TRU', { size: FSM });
    path(this.truG, `M 54 ${Y(0.082)} L 54 ${Y(0.052)} M 47 ${Y(0.062)} L 54 ${Y(0.050)} L 61 ${Y(0.062)}`, { stroke: C.white, sw: 2.5 });
    text(this.truG, 54, Y(0.098), 'N', { anchor: 'middle', size: FSM });
    text(g, 228, Y(0.030), 'FLT ID', { anchor: 'middle', size: FSS });
    this.fltBox = rect(g, 168, Y(0.046), 120, Y(0.034), { stroke: C.white, sw: 2 });
    this.fltTxt = text(g, 228, Y(0.063), '', { anchor: 'middle', size: FSS });
    this.navSrc = text(g, W - 30, Y(0.045), '', { anchor: 'end', size: FSB, fill: C.magenta });
    this.pvSrc = text(g, W - 30, Y(0.077), '', { anchor: 'end', size: FSM, fill: PV_DIM });   // v0.72 preview source (VOR1 / LOC1)
    // ------------------------------------------------------------------ wind, data rows
    this.windG = svg('g', {}, g);
    this.windArr = svg('g', {}, this.windG);
    path(this.windArr, 'M 0 -18 L 0 18 M -7 9 L 0 18 L 7 9', { stroke: C.magenta, sw: 2.5 });      // v0.85: magenta (D-CMHB / London City / OY-NCJ)
    this.windTxt = text(this.windG, 48, Y(0.43), '', { size: FSM, fill: C.magenta });
    // v1.26: rows 30 px apart for the larger text, the lowest row just over the band line (frames)
    this.dtkL = text(g, 30, Y(0.592), 'DTK', { size: FSM, fill: C.magenta });
    this.dtkV = text(g, 30, Y(0.630), '', { size: FSM, fill: C.magenta });
    this.xtk = text(g, 250, Y(0.630), '', { anchor: 'middle', size: FSM, fill: C.magenta });
    // v1.34b: centre 492 -> 466 - the fixed-pitch '045°/127 NM' (184 px) reached the ETE label at BAND.xr + 12
    this.desTxt = text(g, 466, Y(0.630), '', { anchor: 'middle', size: FSM });
    this.toDist = text(g, W - 26, Y(0.554), '', { anchor: 'end', size: FSM, fill: C.magenta });
    this.toId = text(g, W - 26, Y(0.592), '', { anchor: 'end', size: FSM, fill: C.magenta });
    // v1.29 (the author's MFD photo: 'ETE' in the SAT / TAS label column, '21' right-aligned): label + value apart, minutes under an hour
    this.toEte = text(g, W - 26, Y(0.630), '', { anchor: 'end', size: FSM, fill: C.magenta });
    this.toEteL = text(g, BAND.xr + 12, Y(0.630), '', { size: FSM, fill: C.magenta });
    // ------------------------------------------------------------------ lower band (photo: cyan frame lines, box dividers)
    const bl = Math.max(2, S(0.0025));
    line(g, 30, BAND.y0, BAND.xl, BAND.y0, C.cyan, bl); line(g, BAND.xr, BAND.y0, W - 44, BAND.y0, C.cyan, bl);   // v0.85: middle part off in COMPASS (Fig. 58)
    this.bandMid = line(g, BAND.xl, BAND.y0, BAND.xr, BAND.y0, C.cyan, bl);
    line(g, BAND.xl, BAND.y0, BAND.xl, BAND.y1, C.cyan, bl); line(g, BAND.xr, BAND.y0, BAND.xr, BAND.y1, C.cyan, bl);
    // traffic + weather build: rows closer together (TMJ 34 Fig. 87: SAT TAT TAS GSPD with the EGPWS mode field under them)
    text(g, BAND.xr + 12, Y(0.676), 'SAT', { size: FSM }); text(g, BAND.xr + 12, Y(0.718), 'TAS', { size: FSM }); text(g, BAND.xr + 12, Y(0.760), 'GS', { size: FSM });
    this.sat = text(g, W - 44, Y(0.676), '', { anchor: 'end', size: FSM });
    this.tas = text(g, W - 44, Y(0.718), '', { anchor: 'end', size: FSM });
    this.gs = text(g, W - 44, Y(0.760), '', { anchor: 'end', size: FSM, fill: C.magenta });   // v1.26: GS value magenta (frames)
    // v1.26 (the author: 'another small box underneath it (where TERR FAIL is displayed)'): a cyan line under the GS row closes the SAT / TAS /
    // GS box; the EGPWS mode field sits in the box below it
    line(g, BAND.xr, Y(0.786), W - 44, Y(0.786), C.cyan, bl);
    this.terrF = [text(g, BAND.xr + 12, Y(0.808), '', { size: FSM, fill: C.cyan }), text(g, BAND.xr + 12, Y(0.846), '', { size: FSM, fill: C.cyan })];
    // v1.34 (OY-NCJ + UHQ frames: 'STBY' and 'T4.0' + arrow both cyan): the tilt line and arrow cyan (mode colour from MfdInstrument)
    for (let k = 0; k < 4; k++) { this.wxF.push(text(g, 30, Y(0.676 + k * 0.044), '', { size: FSM, fill: k === 2 ? C.cyan : C.green })); }
    this.tiltArr = path(g, '', { stroke: C.cyan, sw: 2.2 });
    { const pid = `mfdprof${side}_${MapPage.clipN++}`;
      rect(svg('clipPath', { id: pid }, defs), BAND.xl + 2, BAND.y0 + 2, BAND.xr - BAND.xl - 4, BAND.y1 - BAND.y0 - 4, { fill: '#fff' });
      this.profG = svg('g', { 'clip-path': `url(#${pid})` }, g); }
    this.asel = line(this.profG, PROF.x0, 0, PROF.x1, 0, C.cyan, 2); this.asel.setAttribute('stroke-dasharray', '9 7');
    this.profLine = poly(this.profG, [], { stroke: C.green, sw: 2.5, closed: false }) as SVGPolylineElement;
    // v1.25 (the same frames): TOD / TOC on the profile line = the white hollow diamond, no label (was a green circle + 'TOD'; no TOC)
    this.profTod = svg('g', {}, this.profG); path(this.profTod, MapPage.DIAMOND(8), { stroke: C.white, sw: 2.2, fill: C.black });
    this.profToc = svg('g', {}, this.profG); path(this.profToc, MapPage.DIAMOND(8), { stroke: C.white, sw: 2.2, fill: C.black });
    this.profAc = path(this.profG, 'M -26 -3 L 12 -3 L 20 1 L 12 4 L -20 4 Z M -26 -3 L -30 -12 L -24 -12 L -16 -3', { stroke: C.white, sw: 2, fill: C.black });
  }

  /** WX annunciation field (lines: mode, RCT / TGT, 'T x.x' + arrow, 'G nn%') - empty strings clear it */
  public setWx(mode: string, modeCol: string, l2: string, tilt: number | null, gain: string): void {
    setT(this.wxF[0], mode); setA(this.wxF[0], 'fill', modeCol); setT(this.wxF[1], l2);
    // v1.34 (OY-NCJ + UHQ frames 'T4.0' + arrow): no space; the arrow 6 px after the text (D-DIN Bold: T 0.496, figures 0.51, '.' 0.215 em)
    const tt = tilt === null ? '' : `T${Math.abs(tilt).toFixed(1)}`; setT(this.wxF[2], tt); setT(this.wxF[3], gain);
    const ax = 30 + monoW(tt, FSM) + 7, ay = Y(0.764);   // v1.26: after 'T x.x' at the larger size; v1.34b fixed-pitch width
    setA(this.tiltArr, 'd', tilt === null || Math.abs(tilt) < 0.05 ? '' : tilt > 0 ? `M ${ax} ${ay + 9} L ${ax} ${ay - 9} M ${ax - 5} ${ay - 3} L ${ax} ${ay - 9} L ${ax + 5} ${ay - 3}`
      : `M ${ax} ${ay - 9} L ${ax} ${ay + 9} M ${ax - 5} ${ay + 3} L ${ax} ${ay + 9} L ${ax + 5} ${ay + 3}`);
  }
  /** EGPWS mode field (Fig. 87): two lines in one colour */
  public setTerr(l1: string, l2: string, col: string): void {
    setT(this.terrF[0], l1); setT(this.terrF[1], l2); setA(this.terrF[0], 'fill', col); setA(this.terrF[1], 'fill', col);
  }

  /** white outline airplane (PFD arc art), scaled */
  private static airplane(p: Element, x: number, y: number, k: number): void {
    const hp: [number, number][] = [[0, -30], [3.5, -26], [3.5, -9], [29, 4], [29, 9], [3.5, 3], [3.5, 17], [12, 23], [12, 27], [2, 26], [0, 28]];
    const pts = hp.concat(hp.slice(1, -1).reverse().map(([a, b]) => [-a, b] as [number, number])).map(([a, b]) => [x + a * k, y + b * k] as [number, number]);
    poly(p, pts, { fill: C.black, stroke: C.white, sw: 2.5 });
  }

  /** designator position: free point, or its flight plan leg (default the TO waypoint) */
  public static desPos(plan: DispPlan | null, st: MapState): { lat: number; lon: number; id: string; gi: number } | null {
    if (st.des.free) { return { lat: st.des.free.lat, lon: st.des.free.lon, id: '', gi: -1 }; }
    if (!plan || !plan.valid || plan.act < 0) { return null; }
    const legs = plan.legs;
    let l: DispLeg | undefined = st.des.follow ? legs[plan.act] : legs.find(x => x.gi === st.des.gi);
    if (!l || legs.indexOf(l) < plan.act) { l = legs[plan.act]; }
    return l && isFinite(l.lat) ? { lat: l.lat, lon: l.lon, id: l.id, gi: l.gi } : null;
  }

  public update(_now: number, plan: DispPlan | null, facs: MapFac[], st: MapState): void {
    const M = MAPG, i = this.side;
    const lat = num('PLANE LATITUDE', 'degree latitude'), lon = num('PLANE LONGITUDE', 'degree longitude');
    const hdgM = num('PLANE HEADING DEGREES MAGNETIC', 'degree'), hdgT = num('PLANE HEADING DEGREES TRUE', 'degree');
    const mv = wrap180(hdgT - hdgM);                                   // true = mag + mv
    const gsKt = num('GROUND VELOCITY', 'knots'), trkT = gsKt > 3 ? num('GPS GROUND TRUE TRACK', 'degree') : hdgT;
    const range = RANGES[Math.max(0, Math.min(RANGES.length - 1, st.rng))], ppn = M.r / range;
    const plan_ = st.fmt === 1, cmp_ = st.fmt === 2;
    const valid = !!plan && plan.valid;
    const des = MapPage.desPos(plan, st);
    // centre / rotation
    const cLat = plan_ && des ? des.lat : lat, cLon = plan_ && des ? des.lon : lon;
    const cx = M.cx, cy = plan_ ? M.pcy : M.cy, rot = plan_ ? 0 : hdgT;
    const P = (la: number, lo: number): [number, number] => {
      const [b, d] = brgDist(cLat, cLon, la, lo), a = (b - rot) * D2R, rp = d * ppn;
      return [cx + rp * Math.sin(a), cy - rp * Math.cos(a)];
    };
    // ---------------------------------------------------------------- compass / header per format
    // v0.48: this side's AHRS heading invalid (failed / initializing - SensorPowerLogic): MAP format card frozen, map content removed,
    // red stacked 'HDG / FAIL' under the arc (the author's start-up photo shows it on the MFD arc); PLAN format is north-up and stays
    const hdgF = num(`L:DO328_AHRS_VALID_${revSrc(num(REV.ATT), this.side)}`) < 0.5;
    show(this.hdgFail, hdgF && !plan_ && !cmp_); show(this.mapG, !cmp_ && !(hdgF && !plan_));
    setA(this.mapG, 'clip-path', plan_ ? 'none' : `url(#${this.circClip})`);
    const cy1 = plan_ ? CLIP.y1 : CLIP_MAP_Y1; setA(this.clipR, 'height', (cy1 - CLIP.y0).toFixed(1));   // v1.34
    show(this.arcG, !plan_ && !cmp_); show(this.hdgBox, !plan_ && !cmp_); show(this.selHdgL, !plan_); show(this.selHdgV, !plan_); show(this.truG, plan_);
    // v0.85 COMPASS format: the rose and its pointers (CompassFmt); no map content, heading box, designator, cross-track or profile
    show(this.cmp.g, cmp_); if (cmp_) { this.cmp.update(i, hdgF); }
    show(this.xtk, !cmp_); show(this.desTxt, !cmp_); show(this.profG, !cmp_); show(this.bandMid, !cmp_);
    if (!plan_ && !hdgF) { setT(this.selHdgV, pad3(num('AUTOPILOT HEADING LOCK DIR:1', 'degree'))); }
    // v1.99Q (the author 2026-11-24, MFD MAP at power-up with HDG FAIL: "the mfd is still displaying the whole compass rose"): the card, its
    // ticks and the label show / hide now also run while the heading is invalid, on the frozen (last valid) heading - before, nothing ran
    // with HDG FAIL from power-up, so every label of the rotating card stayed visible all the way round and the tick path was empty.
    if (!hdgF) { this.cardHdg = hdgM; }
    if (!plan_ && !cmp_) {
      const hc = this.cardHdg;
      setA(this.card, 'transform', `rotate(${(-hc).toFixed(2)} ${M.cx} ${M.cy})`);
      setA(this.ticks, 'd', cardTicks(M.cx, M.cy, M.r, hc, M.half, 22, 13));         // v1.89: visible ticks only (no clip-path)
      for (const l of this.cardLbl) { show(l.e, Math.abs(wrap180(l.k - hc)) <= 55); }
    }
    if (!plan_ && !cmp_ && !hdgF) {
      const bug = num('AUTOPILOT HEADING LOCK DIR:1', 'degree'), db = wrap180(bug - hdgM);
      setA(this.bug, 'transform', `rotate(${db.toFixed(2)} ${M.cx} ${M.cy})`); show(this.bug, Math.abs(db) <= M.half);
      const dt = wrap180(trkT - hdgT);
      setA(this.drift, 'transform', `rotate(${dt.toFixed(2)} ${M.cx} ${M.cy})`); show(this.drift, gsKt > 30 && Math.abs(dt) <= M.half);
      // v0.85 (the author's 328 video frames 2026-10-19: the ground-track 'T' is magenta with FMS selected): nav source colour, else white
      setA(this.drift, 'stroke', num(`L:DO328_NAVSRC_${i}`) > 0.5 ? C.magenta : C.white);
      setT(this.hdgTxt, pad3(hdgM));
    }
    // ---------------------------------------------------------------- half-range ring
    const rr = M.r / 2, half = fmtRange(range / 2);
    if (plan_) {
      setA(this.ringC, 'd', `M ${cx} ${cy - rr} A ${rr} ${rr} 0 1 1 ${cx - 0.01} ${cy - rr} Z`);
      setA(this.ringL[0], 'x', cx - rr + 26); setA(this.ringL[0], 'y', cy); setA(this.ringL[1], 'x', cx + rr - 26); setA(this.ringL[1], 'y', cy);
    } else {
      // v1.34 (OY-NCJ / UHQ / London City frames): the labels level with the aircraft at the ring's ends, the ring stopping above them
      // (was a half circle down to the aircraft's level, labels 20 px below its ends)
      const ye = cy - 22, xs = Math.sqrt(rr * rr - 22 * 22);
      setA(this.ringC, 'd', `M ${(cx - xs).toFixed(1)} ${ye} A ${rr} ${rr} 0 0 1 ${(cx + xs).toFixed(1)} ${ye}`);
      setA(this.ringL[0], 'x', (cx - xs).toFixed(1)); setA(this.ringL[0], 'y', cy + 1); setA(this.ringL[1], 'x', (cx + xs).toFixed(1)); setA(this.ringL[1], 'y', cy + 1);
    }
    setT(this.ringL[0], half); setT(this.ringL[1], half);
    const [ax, ay] = plan_ ? P(lat, lon) : [M.cx, M.cy];
    this.tocBod(_now, !plan_ && !cmp_ && !hdgF, gsKt, ppn);
    show(this.acPlan, plan_);
    if (plan_) { setA(this.acPlan, 'transform', `translate(${ax.toFixed(1)} ${ay.toFixed(1)}) rotate(${hdgT.toFixed(1)})`); }
    // v0.65 (the author, route test 2026-10-13: 'looks like a fix name is trying to draw in top left of MFD'): MAP format - a symbol beyond
    // the compass arc is clipped away but its name (drawn to the right) reached inside the arc; symbols outside the arc are not drawn
    const offArc = (x: number, y: number): boolean => !plan_ && Math.hypot(x - M.cx, y - M.cy) > M.r - 2;
    // ---------------------------------------------------------------- navaids / airports (cyan)
    if (st.navApt) {
      const lim = range * 1.5;
      for (const f of facs) {
        const [, d] = brgDist(cLat, cLon, f.lat, f.lon); if (d > lim) { continue; }
        const [x, y] = P(f.lat, f.lon); if (x < CLIP.x0 - 20 || x > CLIP.x1 + 20 || y < CLIP.y0 - 20 || y > cy1 + 20 || offArc(x, y)) { continue; }
        const e = take(this.facPool, () => {
          const gg = svg('g', {}, this.facG); path(gg, '', { stroke: C.cyan, sw: 2 }); text(gg, 12, 12, '', { size: FSS, fill: C.cyan }); return gg;
        });
        const fc = f.k === 'A' ? C.cyan : C.green;                     // v0.85 (D-CMHB frame): navaids green, airports cyan
        setA(e, 'transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
        setA(e.childNodes[0] as Element, 'd', FAC_SYM[f.k]); setA(e.childNodes[0] as Element, 'stroke', fc);
        setT(e.childNodes[1] as Element, f.id); setA(e.childNodes[1] as Element, 'fill', fc);
      }
    }
    finish(this.facPool);
    // ---------------------------------------------------------------- flight plan legs + waypoints
    if (valid && plan) {
      const legs = plan.legs;
      let prev: DispLeg | null = null;
      for (let k = 0; k < legs.length; k++) {
        const l = legs[k];
        if (k >= plan.act && plan.act >= 0 && !(l.f & (LF.DISC | LF.HDGSEL))) {   // v0.85c: no line for a FLY HDG SEL leg
          const pts: [number, number][] = [];
          if (l.p.length >= 4) { for (let j = 0; j < l.p.length; j += 2) { pts.push(P(l.p[j], l.p[j + 1])); } }
          else if (prev && isFinite(prev.lat) && isFinite(l.lat)) { pts.push(P(prev.lat, prev.lon), P(l.lat, l.lon)); }
          if (pts.length >= 2) {
            const e = take(this.legPool, () => poly(this.legG, [], { stroke: C.white, sw: 2.5, closed: false }) as SVGPolylineElement);
            setA(e, 'points', pts.map(q => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' '));
            // v0.85: active leg green; v1.25 (the author 2026-10-25, MFD frames: 'the whole route line is green'): every leg green, the missed
            // approach still cyan (INFERRED - not in the frames)
            setA(e, 'stroke', (l.f & LF.MISSED) ? C.cyan : C.green);
          }
        }
        prev = (l.f & LF.DISC) ? null : l;
      }
      // missed approach waypoints first, so a primary waypoint at the same fix (XYZ ... XYZ) is drawn on top in its own colour
      const order = legs.map((_l, k) => k).sort((a, b) => ((legs[b].f & LF.MISSED) - (legs[a].f & LF.MISSED)) || (a - b));
      for (const k of order) {
        const l = legs[k];
        if ((l.f & (LF.DISC | LF.NOSYM)) || !isFinite(l.lat)) { continue; }
        const [x, y] = P(l.lat, l.lon); if (x < CLIP.x0 - 20 || x > CLIP.x1 + 20 || y < CLIP.y0 - 20 || y > cy1 + 20 || offArc(x, y)) { continue; }
        const e = take(this.wptPool, () => {
          const gg = svg('g', {}, this.wptG); path(gg, STAR(12), { stroke: C.white, sw: 2, fill: C.black });
          text(gg, 11, -14, '', { size: FSS }); return gg;
        });
        const col = k === plan.act ? C.magenta : (l.f & LF.MISSED) ? C.cyan : C.white;
        setA(e, 'transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
        setA(e.childNodes[0] as Element, 'stroke', col);
        const t = e.childNodes[1] as SVGTextElement; setT(t, st.wptId ? l.id : ''); setA(t, 'fill', col);
      }
    }
    finish(this.legPool); finish(this.wptPool);
    // ---------------------------------------------------------------- FMS build 3: TOD / TOC (v1.25: white diamond, '*TOD' left), offset, alternate
    const vis = (q: number[] | undefined, e: SVGGElement): void => {
      if (!valid || !q || !isFinite(q[0])) { show(e, false); return; }
      const [x, y] = P(q[0], q[1]); show(e, x > CLIP.x0 - 10 && x < CLIP.x1 + 10 && y > CLIP.y0 - 10 && y < cy1 + 10);
      setA(e, 'transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
    };
    vis(plan ? plan.tod : undefined, this.todG); vis(plan ? plan.toc : undefined, this.tocG);
    {
      let pts: [number, number][] = [];
      if (valid && plan && plan.off && plan.act >= 0) {
        const end = plan.offEnd !== undefined && plan.offEnd >= 0 ? plan.offEnd : plan.legs.length - 1;
        const raw: [number, number][] = [[ax, ay]];
        for (let k = plan.act; k <= end && k < plan.legs.length; k++) { const l = plan.legs[k]; if (l.f & LF.DISC) { break; } if (isFinite(l.lat)) { raw.push(P(l.lat, l.lon)); } }
        const ppn = M.r / range, o = plan.off * ppn;
        // each segment shifted to its right (+) / left (-); corners where the shifted segments meet (fly-by, OF-7)
        for (let j = 1; j < raw.length; j++) {
          const [x0, y0] = raw[j - 1], [x1, y1] = raw[j], L = Math.hypot(x1 - x0, y1 - y0) || 1, nx = -(y1 - y0) / L * o, ny = (x1 - x0) / L * o;
          if (j === 1) { pts.push([x0 + nx, y0 + ny]); }
          pts.push([x1 + nx, y1 + ny]);
        }
        if (pts.length < 2) { pts = []; }
      }
      setA(this.offLine, 'points', pts.map(q => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' '));
      const a = valid && plan && plan.alt ? plan.alt : [];
      const ap: string[] = []; for (let j = 0; j + 1 < a.length; j += 2) { const [x, y] = P(a[j], a[j + 1]); ap.push(`${x.toFixed(1)},${y.toFixed(1)}`); }
      setA(this.altLine, 'points', ap.join(' '));
    }
    // ---------------------------------------------------------------- designator + its bearing / distance (white)
    // v1.34b (the author 2026-10-26 on his OY-NCJ frame, MAIN 1/2 menu, no box on TINKA and no readout: 'show them ONLY in the MFD CURSOR menu'):
    // box and readout only while the MFD is in the CURSOR menu (MapState.cursor, as the designator line since v0.85b).  The designator
    // itself (PLAN centre, FMS SCROLL, CURSOR XFER) is unchanged.
    const desOn = !!des && !!st.cursor;
    if (des && desOn) {
      const [x, y] = P(des.lat, des.lon); setA(this.des, 'transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
      const [b, d] = brgDist(lat, lon, des.lat, des.lon);
      setT(this.desTxt, `${pad3(b - mv)}°/${d < 100 ? d.toFixed(1) : Math.round(d)} NM`);
    } else { setT(this.desTxt, ''); }
    show(this.des, desOn);
    // v0.85 designator line (dotted white, Figs. 56 / 57): aircraft -> designator and on to the edge (clipped by the compass circle / the
    // map rectangle); off with no designator or the designator on the aircraft
    { const [x, y] = des ? P(des.lat, des.lon) : [ax, ay], L = Math.hypot(x - ax, y - ay), on = (MapPage.DES_LINE || !!st.cursor) && !!des && L > 3;
      show(this.trk, on);
      if (on) { const k = 2000 / L; setA(this.trk, 'x1', ax.toFixed(1)); setA(this.trk, 'y1', ay.toFixed(1)); setA(this.trk, 'x2', (ax + (x - ax) * k).toFixed(1)); setA(this.trk, 'y2', (ay + (y - ay) * k).toFixed(1)); } }
    // ---------------------------------------------------------------- header fields
    // v1.54 (the author: "the flight id doesn't match what's in the fms"): FLT ID = the FMS PERF INIT TAIL # (the sim's ATC ID unless the
    // pilot typed another); the sim's ATC ID while the FMS is off
    // v1.89: two L:vars (Format.packTail2) - the single one was over the sim's 2^32 L:var write limit and always read 0
    const atc = (unpackTail2(num('L:DO328_FMS_TAIL_A'), num('L:DO328_FMS_TAIL_B')) || str('ATC ID').toUpperCase()).substring(0, 8); setT(this.fltTxt, atc);
    const fw = Math.max(60, monoW(atc, FSS) + 14); setA(this.fltBox, 'width', fw); setA(this.fltBox, 'x', 228 - fw / 2);   // v1.34b fixed-pitch width
    const fms = num(`L:DO328_NAVSRC_${i}`) > 0.5, fmsOk = num('L:DO328_FMS_VALID') > 0.5;
    if (fms) { setT(this.navSrc, 'FMS'); setA(this.navSrc, 'fill', fmsOk ? C.magenta : C.amber); }
    else {
      const loc = num(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5, has = num(`NAV HAS NAV:${i}`, 'bool') > 0.5;
      setT(this.navSrc, `${loc ? 'LOC' : 'VOR'}${i}`); setA(this.navSrc, 'fill', has ? C.green : C.amber);
    }
    // ---------------------------------------------------------------- DTK / CRS, deviation, TO waypoint
    const crs = fms ? num('L:DO328_FMS_DTK') : num(`NAV OBS:${i}`, 'degree'), col = fms ? C.magenta : C.green;
    setT(this.dtkL, fms ? 'DTK' : 'CRS'); setA(this.dtkL, 'fill', col); setA(this.dtkV, 'fill', col);
    setT(this.dtkV, fms && !fmsOk ? '---' : pad3(crs));
    // v0.72 preview: MAP format pointer at the onside course (CRS knob) with its deviation bar once a station is received; the preview
    // source under the NAV source; the CRS knob turned - the DTK readout shows the preview course for 15 s (FCOM p. 32)
    // v0.84 (the author 2026-10-19: 'vor preview shows on this mfd page. I believe it should only show on the HSI page'): FCOM Autoflight p. 32
    // previews the course 'on either HSI compass (and on the MFD compass display)' - TMJ 31 Fig. 58 MFD Compass Display, a format of its
    // own (not built yet) - not on the MAP (Fig. 56) / PLAN (Fig. 57) formats -> off here (MapPage.MAP_PREVIEW); the PFDs keep it.
    // v0.85: on the COMPASS format (Fig. 58 - FCOM p. 32 'and on the MFD compass display'): CompassFmt draws the pointers, the MapPage
    // the preview source annunciator, the 15 s CRS readout and the preview station in the distance readout (as the PFD)
    { const pv = (MapPage.MAP_PREVIEW || cmp_) && fms && num(PREV.ON(i)) > 0.5, obs = num(`NAV OBS:${i}`, 'degree'), pvNav = pv && num(`NAV HAS NAV:${i}`, 'bool') > 0.5;
      if (isFinite(this.pvObs) && Math.abs(wrap180(obs - this.pvObs)) > 0.5) { this.pvObsT = _now; }
      this.pvObs = obs;
      show(this.pvG, pv && !plan_ && !cmp_ && !hdgF);
      if (pv && !plan_ && !cmp_) {
        setA(this.pvG, 'transform', `rotate(${wrap180(obs - hdgM).toFixed(2)} ${M.cx} ${M.cy})`);
        show(this.pvCdi, pvNav); setA(this.pvCdi, 'transform', `translate(${(Math.max(-1, Math.min(1, num(`NAV CDI:${i}`, 'number') / 127)) * M.r * 0.46).toFixed(1)} 0)`);
      }
      setT(this.pvSrc, pv ? `${num(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5 ? 'LOC' : 'VOR'}${i}` : '');
      const crsPv = pv && _now - this.pvObsT < 15000;
      if (crsPv) { setT(this.dtkL, 'CRS'); setT(this.dtkV, pad3(obs)); setA(this.dtkL, 'fill', PV_DIM); setA(this.dtkV, 'fill', PV_DIM); }
      this.pvOn = pv; }
    const xt = num('L:DO328_FMS_XTK');
    setT(this.xtk, fms && fmsOk ? `${Math.abs(xt) < 9.995 ? Math.abs(xt).toFixed(2) : Math.abs(xt).toFixed(1)}${xt >= 0 ? 'R' : 'L'}` : '');
    const to = valid && plan && plan.act >= 0 ? plan.legs[plan.act] : null, toD = Math.max(0, num('L:DO328_FMS_TO_DIST')), ete = num('L:DO328_FMS_TO_ETE');
    setT(this.toDist, to && fmsOk ? `${toD < 100 ? toD.toFixed(1) : Math.round(toD)}NM` : '');
    setT(this.toId, to && fmsOk ? to.id : '');
    const eteOn = !!to && fmsOk && ete > 0; setT(this.toEteL, eteOn ? 'ETE' : ''); setT(this.toEte, eteOn ? hmm(ete) : '');
    for (const e of [this.toDist, this.toId, this.toEte, this.toEteL]) { setA(e, 'fill', C.magenta); }
    // v0.85 COMPASS format with VOR / LOC as the source (Fig. 58: '280NM / KDVT / TTG 1+15'), or the FMS with a preview: the station -
    // DME distance, ident, time to go at the ground speed (green; preview dim white, as the PFD)
    if (cmp_ && (!fms || this.pvOn)) {
      const nav = num(`NAV HAS NAV:${i}`, 'bool') > 0.5, dme = nav && num(`NAV HAS DME:${i}`, 'bool') > 0.5, dd = num(`NAV DME:${i}`, 'nautical miles');
      const c = this.pvOn ? PV_DIM : C.green, idv = str(`NAV IDENT:${i}`), ttg = dme && gsKt > 30 ? dd / gsKt * 60 : -1;
      setT(this.toDist, dme ? `${dd < 100 ? dd.toFixed(1) : Math.round(dd)}NM` : nav ? '--.-NM' : ''); setA(this.toDist, 'fill', dme ? c : C.amber);
      setT(this.toId, nav ? idv : ''); setA(this.toId, 'fill', c);
      const ttgOn = ttg >= 0 && ttg < 600; setT(this.toEteL, ttgOn ? 'TTG' : ''); setT(this.toEte, ttgOn ? hmm(ttg) : ''); setA(this.toEte, 'fill', c); setA(this.toEteL, 'fill', c);
    }
    // ---------------------------------------------------------------- wind (arrow = where it blows, relative to the display up)
    const wd = num('AMBIENT WIND DIRECTION', 'degree'), ws = num('AMBIENT WIND VELOCITY', 'knots');
    show(this.windG, ws >= 2);
    // v0.85: upper left on the COMPASS format (Fig. 58); v1.34 (OY-NCJ / London City frames): MAP - level with the aircraft (was 0.43 H)
    const wy = cmp_ ? Y(0.177) : plan_ ? Y(0.43) : M.cy;
    setA(this.windArr, 'transform', `translate(30 ${wy.toFixed(1)}) rotate(${(wd - rot).toFixed(1)})`); setA(this.windTxt, 'y', wy.toFixed(1));
    setT(this.windTxt, String(Math.round(ws)));
    // ---------------------------------------------------------------- SAT / TAS / GS
    setT(this.sat, String(Math.round(num('AMBIENT TEMPERATURE', 'celsius'))));
    setT(this.tas, String(Math.round(num('AIRSPEED TRUE', 'knots'))));
    setT(this.gs, String(Math.round(gsKt)));
    if (!cmp_) { this.profile(plan, range, fmsOk); }
  }

  /** v0.85 TOC / BOD prediction arc (TMJ 31 Fig. 56; the author: 'Banana bar is confirmed'): dashed green arc centred on the aircraft, +-42 deg
   *  about the display up (Fig. 56), at the ground distance to the preselected altitude at the present vertical speed (filtered, 2 s) -
   *  d = GS / 60 x (ASEL - ALT) / VS.  Shown climbing or descending toward the preselector (|VS| >= 300 fpm, >= 150 ft to go), inside the
   *  range; INFERRED thresholds. */
  private tocBod(now: number, on: boolean, gsKt: number, ppn: number): void {
    const M = MAPG, vs = num('VERTICAL SPEED', 'feet per minute'), dt = Math.min(1, Math.max(0, (now - this.vsT) / 1000));
    this.vsF = isFinite(this.vsF) ? this.vsF + (vs - this.vsF) * (1 - Math.exp(-dt / 2)) : vs; this.vsT = now;
    const alt = num('INDICATED ALTITUDE', 'feet'), sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), togo = sel - alt, v = this.vsF;
    const d = Math.abs(v) >= 300 && Math.abs(togo) >= 150 && togo * v > 0 && gsKt > 30 ? gsKt / 60 * togo / v : -1;
    const rp = d * ppn, A = 42 * D2R;
    const ok = on && d > 0 && rp >= 12 && rp <= M.r;
    setA(this.tocArc, 'd', ok ? `M ${(M.cx - rp * Math.sin(A)).toFixed(1)} ${(M.cy - rp * Math.cos(A)).toFixed(1)} A ${rp.toFixed(1)} ${rp.toFixed(1)} 0 0 1 ${(M.cx + rp * Math.sin(A)).toFixed(1)} ${(M.cy - rp * Math.cos(A)).toFixed(1)}` : '');
  }

  /** vertical profile (TMJ Fig. 59): distance along the plan 0 .. range, altitude band round the aircraft / preselector / constraints */
  private profile(plan: DispPlan | null, range: number, fmsOk: boolean): void {
    const alt = num('INDICATED ALTITUDE', 'feet'), sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet');
    const pts: { x: number; a: number; l: DispLeg; act: boolean }[] = [];
    const sx = (PROF.x1 - PROF.ax - 10) / range;
    // v0.65 (the author, route test 2026-10-13, 10 NM range: the profile ended at the TOD - the next fix was 16.6 NM out): the first fix
    // beyond the range still extends the path line (off the right edge, clipped); no symbol
    let edge: { d: number; a: number } | null = null, lastD = 0, lastA = alt;
    if (plan && plan.valid && plan.act >= 0 && fmsOk) {
      let d = Math.max(0, num('L:DO328_FMS_TO_DIST')), a = alt;
      for (let k = plan.act; k < plan.legs.length; k++) {
        const l = plan.legs[k];
        if (k > plan.act) { d += l.d; }
        if (l.f & LF.MISSED) { break; }
        if (l.f & LF.DISC) { continue; }
        if (l.pa) { a = l.pa; } else if (l.ad) { a = l.ad === 4 ? (l.alt + l.alt2) / 2 : l.alt; }   // build 3: VNAV prediction first
        if (d > range * 1.02) { edge = { d, a }; break; }
        if (!(l.f & LF.NOSYM)) { pts.push({ x: PROF.ax + d * sx, a, l, act: k === plan.act }); lastD = d; lastA = a; }
      }
    }
    // build 3: the TOD (level until there) on the profile line; v1.25: the TOC too (level from there)
    const tod = plan && plan.valid && fmsOk && plan.tod && plan.tod[2] <= range * 1.02 ? plan.tod : null;
    const toc = plan && plan.valid && fmsOk && plan.toc && plan.toc[2] <= range * 1.02 ? plan.toc : null;
    for (const q of [toc, tod]) { if (q && q[2] > lastD) { lastD = q[2]; lastA = q[3]; } }
    // altitude where the line leaves the band (scale), between the last vertex and the fix beyond the range
    const aEdge = edge && edge.d > lastD ? lastA + (edge.a - lastA) * Math.min(1, (range - lastD) / (edge.d - lastD)) : NaN;
    let lo = Math.min(alt, sel), hi = Math.max(alt, sel);
    if (isFinite(aEdge)) { lo = Math.min(lo, aEdge); hi = Math.max(hi, aEdge); }
    for (const q of [toc, tod]) { if (q) { lo = Math.min(lo, q[3]); hi = Math.max(hi, q[3]); } }   // v1.25
    // v0.65: the band also takes in the constraint altitudes (they are drawn at their own height now)
    for (const p of pts) {
      lo = Math.min(lo, p.a); hi = Math.max(hi, p.a);
      if (p.l.ad) { lo = Math.min(lo, p.l.alt); hi = Math.max(hi, p.l.alt); if (p.l.ad === 4 && p.l.alt2 > 0) { lo = Math.min(lo, p.l.alt2); hi = Math.max(hi, p.l.alt2); } }
    }
    ({ lo, hi } = this.pBand = MapPage.profBand(this.pBand, lo, hi));
    const sy = (v: number): number => PROF.y1 - (v - lo) / (hi - lo) * (PROF.y1 - PROF.y0);
    const ay = sy(alt);
    setA(this.asel, 'y1', sy(sel).toFixed(1)); setA(this.asel, 'y2', sy(sel).toFixed(1));
    setA(this.profAc, 'transform', `translate(${PROF.ax - 16} ${ay.toFixed(1)})`);
    const all = pts.map(p => [p.x, sy(p.a)] as [number, number]);
    for (const q of [toc, tod]) { if (q) { const tx = PROF.ax + q[2] * sx; let k = all.findIndex(p => p[0] > tx); if (k < 0) { k = all.length; } all.splice(k, 0, [tx, sy(q[3])]); } }
    if (edge) { all.push([PROF.ax + edge.d * sx, sy(edge.a)]); }
    show(this.profTod, !!tod); show(this.profToc, !!toc);
    if (tod) { setA(this.profTod, 'transform', `translate(${(PROF.ax + tod[2] * sx).toFixed(1)} ${sy(tod[3]).toFixed(1)})`); }
    if (toc) { setA(this.profToc, 'transform', `translate(${(PROF.ax + toc[2] * sx).toFixed(1)} ${sy(toc[3]).toFixed(1)})`); }
    const line_: [number, number][] = [[PROF.ax, ay], ...all];
    setA(this.profLine, 'points', line_.length > 1 ? line_.map(q => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ') : '');
    for (const p of pts) {
      const e = take(this.profPool, () => {
        const gg = svg('g', {}, this.profG); path(gg, STAR(9), { stroke: C.white, sw: 2, fill: C.black });
        text(gg, 0, -21, '', { anchor: 'middle', size: FSP }); text(gg, 0, 24, '', { anchor: 'middle', size: FSP });
        path(gg, '', { stroke: C.white, sw: 1.5 }); text(gg, 0, 42, '', { anchor: 'middle', size: FSP });
        const ld = path(gg, '', { stroke: C.white, sw: 1.5 }); ld.setAttribute('stroke-dasharray', '3 3'); return gg;
      });
      const y = sy(p.a), col = p.act ? C.magenta : C.white;
      setA(e, 'transform', `translate(${p.x.toFixed(1)} ${y.toFixed(1)})`);
      setA(e.childNodes[0] as Element, 'stroke', col);
      setT(e.childNodes[1] as Element, p.l.id); setA(e.childNodes[1] as Element, 'fill', col);
      const cl = MapPage.cons(p.l, y, sy);
      setT(e.childNodes[2] as Element, cl.t1); setA(e.childNodes[2] as Element, 'y', cl.y1.toFixed(1));
      setT(e.childNodes[4] as Element, cl.t2); setA(e.childNodes[4] as Element, 'y', cl.y2.toFixed(1));
      setA(e.childNodes[3] as Element, 'd', cl.bars); setA(e.childNodes[5] as Element, 'd', cl.lead);
    }
    finish(this.profPool);
  }

  /** v0.90 (the author 2026-10-20, FL340 cruise: 'VSD sometimes jumps around ... look at the FO side MFD'): the band was re-quantised every
   *  frame - margins of 1,000 ft floored / ceiled to the next 1,000 ft, 4,000 ft minimum about the middle.  Level at the preselected
   *  altitude (a whole thousand), the indicated altitude a few feet either side of it flipped the band between three positions
   *  (FL340: 31500-35500 / 32000-36000 / 32500-36500 - the aircraft at 38 / 50 / 62 % from the top; his two shots show 38 and ~55 %),
   *  and the top of a long-range band between 35000 and 36000.  Now the band is kept while everything stays PAD ft inside it and it is
   *  not much larger than needed (KEEP); otherwise it is computed as before.  INFERRED (TMJ 31 Fig. 59 shows no scale behaviour). */
  public static readonly BAND_PAD = 300;
  public static profBand(cur: { lo: number; hi: number } | null, lo0: number, hi0: number): { lo: number; hi: number } {
    const need = Math.max(4000, hi0 - lo0 + 2000), P = MapPage.BAND_PAD;
    if (cur && cur.lo <= lo0 - P && cur.hi >= hi0 + P && cur.hi - cur.lo <= Math.max(need * 1.3, need + 3000)) { return cur; }
    const l = Math.round(lo0 / 100) * 100, h = Math.round(hi0 / 100) * 100;   // a level a few feet off its thousand: centred band
    let lo = Math.floor((l - 1000) / 1000) * 1000, hi = Math.ceil((h + 1000) / 1000) * 1000;
    if (hi - lo < 4000) { const m = (hi + lo) / 2; lo = m - 2000; hi = m + 2000; }
    return { lo, hi };
  }

  /** v0.65 (the author, route test 2026-10-13: 'HBU is at above 12500 which I am however its showing above me'): the waypoint stays on the
   *  predicted path (VNAV altitude at the fix), its constraint is drawn at the constraint's OWN height - bar AT the altitude, number on
   *  the allowed side (AT OR ABOVE: number over the bar = line under it, AT OR BELOW: line over it, AT: both, WINDOW: both limits) - with
   *  a dotted leader from the waypoint when they are apart.  Constraint met at the fix (its marks would touch the star): drawn under the
   *  star as before.  Offsets relative to the star (y = star); INFERRED layout (TMJ Fig. 59 shows single constraints under the fix). */
  public static cons(l: DispLeg, y: number, sy: (v: number) => number): { t1: string; y1: number; t2: string; y2: number; bars: string; lead: string } {
    const ad = l.ad, none = { t1: '', y1: 22, t2: '', y2: 38, bars: '', lead: '' };
    if (!ad) { return none; }
    const win = ad === 4 && l.alt2 > 0 && l.alt2 < l.alt, t1 = String(Math.round(l.alt)), t2 = win ? String(Math.round(l.alt2)) : '';
    const w = Math.max(monoW(t1, FSP), monoW(t2, FSP)) / 2, bar = (b: number): string => `M ${-w} ${b.toFixed(1)} L ${w} ${b.toFixed(1)} `;   // v1.34b
    // own-height layout (relative to the star)
    let y1: number, y2 = 0, bars = '', top: number, bot: number;
    const yc = sy(l.alt) - y;
    if (win) {
      const yb = sy(l.alt2) - y;
      if (yb - yc >= 36) { y1 = yc + 9; y2 = yb - 9; bars = bar(yc) + bar(yb); top = yc; bot = yb; }
      else { const ym = (yc + yb) / 2; y1 = ym - 8; y2 = ym + 8; bars = bar(ym - 17) + bar(ym + 17); top = ym - 17; bot = ym + 17; }
    } else if (ad === 2) { y1 = yc - 9; bars = bar(yc); top = yc - 17; bot = yc; }
    else if (ad === 3) { y1 = yc + 9; bars = bar(yc); top = yc; bot = yc + 17; }
    else { y1 = yc; bars = bar(yc - 9) + bar(yc + 9); top = yc - 9; bot = yc + 9; }
    if (bot > -30 && top < 13) {
      // touches the star / ident: under the star as before (number at +22, window lower limit at +38)
      return { t1, y1: 22, t2, y2: 38, lead: '', bars: win ? bar(13) + bar(47) : (ad === 2 || ad === 1 || ad === 4 ? bar(31) : '') + (ad === 3 || ad === 1 || ad === 4 ? bar(13) : '') };
    }
    const lead = top >= 13 ? `M 0 11 L 0 ${(top - 2).toFixed(1)}` : `M 0 -29 L 0 ${(bot + 2).toFixed(1)}`;
    return { t1, y1, t2, y2, bars, lead };
  }
}

export { H };
