/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - Primus 2000 PFD page (PFD pass, 2026-10-07), drawn on the 768 x 876 DU-870 raster (150 x 171 mm).
// Sources: TMJ 31 Figs. 51-54 (PFD ADI section, IAS / baro altitude / VS indication, arc mode) and 12.2.1; FCOM Autoflight (GP-300
// knobs, MSP modes, FMA colours: active green, armed white, AP green / disconnect flashing red); photos: UHQ (N57TT, both PFDs face-on:
// slate tapes, D-shaped blue / brown ADI, yellow single-cue aircraft symbol, full compass rose, 'HDG' / 'CRS' / nav source / DME
// fields, 'TCAS OFF', 'VSPD', 'MDA', baro '29.92'), the author's X-Plane 12 shot (FMA, magenta single-cue command bars).
// Layout measured on the UHQ photo of PFD 1 (the photo's lit area mapped onto the raster); scales: pitch 7.5 px/deg, speed 4 px/kt,
// altitude 75 px per 200 ft.  Not modelled yet (later passes): FMS / map data, radar, TCAS, glideslope / marker,
// comparator flags, arc format, metric altitude, speed trend from the real IAS rate filter.
// v0.41 (reversionary control panel, TMJ 31 12.2.2 / Fig. 46): SG reversion -> this page shows the selected symbol generator's side
// (its course, baro, minimums, nav source ...: `dataSide`); source annunciations per TMJ 31 Fig. 52 - ATTn above the ADI left of
// the coupling arrow, ADCn right of it, HDGn left of the lubber line over the compass, a boxed vertical 'SGn' inside the left edge
// of the ADI.  Shown amber on both PFDs while the knob is off NORM (both sides then use one source) - colour and both-sides INFERRED.
// v0.30 (the author: 'fine tune the art style on the PFD to more match the plane ... the artificial horizon and flight directors are perfect.
// Also ... GA text ... I think it's actually slightly offset'), from the TMJ AFCS (ch. 22) PFD figures (Figs. 15-36, ten Honeywell
// drawings of this display; Fig. 36 maps onto the raster within ~2 %) and the UHQ photo: FMA row level with the IAS / ALT select
// readouts, lateral active right-aligned just left of the centre line, vertical active left-aligned on it, armed modes outboard in
// white, larger; T/O / GA only in the vertical slot (Fig. 36: 'GA' starts at the centre line); AP at the upper left of the ADI; IAS
// readout with the units on a rolling drum in a taller window; cross-hatched ten-thousands digit below 10,000 ft (altitude readout and
// preselect); DME 'x.xNM' with the station ident below, amber dashes without DME.  ADI, aircraft symbol and FD untouched.
// Traffic + weather build (2026-10-09): TCAS RA guidance on the VSI (TMJ 34 Fig. 60: red bands, green corrective area) and the TCAS mode
// annunciation under it (TCAS OFF white per QRH 11-11, TA ONLY, TCAS TEST, TCAS FAIL amber - Fig. 79); weather radar picture in the
// arc + WX format (du/WxView.tsx; TMJ 31 Fig. 54) with the half-range ring labels from the on-side MFD range, test pattern, amber WX on
// a radar failure; FD display on / off and single cue / cross pointers from the MFD DISPLAY menu (TMJ 34 Fig. 90).
// v0.71 (the author, KDAB 2026-10-16: 'Bearing buttons inop'): bearing pointers - circle (VOR 1 / ADF 1 / FMS) and diamond (VOR 2 / ADF 2 / FMS)
// from the DCP selectors (FCOM Autoflight p. 21; shapes and the left-hand source annunciators from the p. 7 PFD drawing; colours INFERRED).
// The MFD's pointers are not drawn yet.
import { CELL_B, C, FONT_C, FONT_CR, H, S, Tracked, W, advC, cardTicks, hdgBug, line, monoW, poly, rect, setA, setT, show, svg, text } from './DuKit';
import { unpackIdent } from '../fms/core/Format';
import { NO_RED_HI, NO_RED_LO, TC, TMODE } from '../shared/TcasDefs';
import { DSP, WX, WX_MAX_RANGE, wxState } from '../shared/WxDefs';
import { WxView } from './WxView';
import { BRG, PREV, REV, revSrc } from '../shared/LVars';
import { RA_ZERO_FT } from '../shared/Radalt';
const MFD_RANGES = [5, 10, 25, 50, 100, 200, 300, 500, 1000];                    // MapPage.RANGES (MFD RNG, L:DO328_MFD<n>_RNG index)

const N = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
const wrap360 = (d: number): number => ((d % 360) + 360) % 360;
const wrap180 = (d: number): number => { const x = wrap360(d + 180) - 180; return x; };
const pad3 = (d: number): string => { const r = Math.round(wrap360(d)) % 360; return (r === 0 ? 360 : r).toString().padStart(3, '0'); };

/** PFD colours (Primus 2000; photo / handout) */
export const P = {
  sky: '#1E8FE3', ground: '#7E4E27', slate: '#4C4775', slateEdge: '#6A6496', yellow: '#F2D500', magenta: '#E3007B',
  cyan: '#00C4F0', green: '#12C23A', white: '#FFFFFF', amber: '#F5B800', red: '#E3001B', black: '#000000', grey: '#9aa3ad',
  symEdge: '#F9E064', symFill: '#221E20', fdFill: '#DCAEAE', fdEdge: '#FAC8DA',        // v0.24b: aircraft symbol / FD (the author's artwork)
  dim: '#BDBDBD',                                                                        // v0.72 preview 'dim white' (FCOM p. 32)
};
// ---------------------------------------------------------------------------------------------------- layout (raster px)
const CX = 384, CY = 282;                       // attitude reference (aircraft symbol)
const ADI_HW = 158, ADI_TOP_R = 177, ADI_BOT_R = 215, ADI_BOT = 456;
const PPD = 7.5;
const FD_TAU = 0.6, FD_BANK_RATE = 10, FD_PITCH_RATE = 4;      // v1.79: FD cue filter (s, deg/s, deg/s - ESTIMATED)
const GSX = 574;                                // v0.25: glideslope scale x (between the ADI and the altitude tape)                                // px per degree of pitch
// v1.34: 4.0 -> 5.2 px/kt (the author's OY-NCJ frame rectified: 5.15; UHQ face-on: 5.3; 328JET video frame: ~5.5 - labels 20 kt apart = ~104 px)
const SPD = { x0: 82, x1: 159, y0: 81, y1: 478, ppk: 5.2 };
const ALT = { x0: 623, x1: 707, y0: 81, y1: 478, ppf: 75 / 200 };
const VSI = { x: 652, cy: 712, half: 122, pivotX: 805, w: 88, frame: 134 };   // v0.24c: frame / radial ticks per TMJ Fig. 53 + photo; pivot off-screen
const HSI = { cx: 392, cy: 760, r: 156 };
const HSI_ARC = 128;
/** v0.24d arc format (FMT): centre = aircraft symbol, compass arc radius, visible half-angle (TMJ Fig. 54 + the author's arc artwork) */
const ARC = { cx: 392, cy: 777, r: 226, half: 62 };                            // v0.24c: compass arc ends +-128 deg from the lubber line (TMJ Fig. 55)
const FMA_Y1 = 48, FMA_Y2 = 121;                // v0.30: FMA baseline on the coupling arrow, level with the IAS / ALT selects; AP upper left
const FS = S(0.026), FSS = S(0.021), FSL = S(0.031);
// v1.26 artwork pass (the author 2026-10-25: 'some of the text is a little bit larger ... Same thing with the PFD'; his OY-NCJ / OY-NCW PFD
// frames rectified onto this raster): tape labels as before (measured ~1.0 / 1.08), the rest larger - selected IAS / ALT 1.35x, Mach
// 1.3x, baro / MDA / nav source / DME / HDG / CRS ~1.15-1.2x, readout big digits 1.1x
const FSR = S(0.0355), FSM2 = S(0.033), FSN = S(0.030), FSNS = S(0.0255), FSLR = S(0.034);
const FSF = S(0.051), FSA = S(0.043), FSAP = S(0.037);   // v0.30: FMA active / armed, AP (cap heights measured on TMJ AFCS Figs. 30, 33, 36)
// v1.27 (the author's PFD photo, rectified: 'LNAV VPTH' caps ~31 px, 'ASEL' ~24 px): active 0.041 -> 0.051, armed 0.035 -> 0.040
// v1.34 (same frame, glyph boxes measured, ~1 px bloom off each side): the FMA is a narrow face spaced wide - 'LNAV' 92 px / 'VPTH'
// 88 px at a 29 px cap height, 'ASEL' 64 px at 26 px.  D-DIN Condensed Bold (the counter font) drawn glyph by glyph (Tracked): active
// at 0.051 + 4 px between letters, armed 0.040 -> 0.043 + 1 px
const TRK_F = 4, TRK_A = 1;
/** v0.30: cross-hatch (Honeywell 'below 10,000 ft' digit) - 45 deg lines inside a w x h box, as one path */
function hatchD(x: number, y: number, w: number, h: number, step = 4): string {
  let d = `M ${x} ${y} L ${x + w} ${y} L ${x + w} ${y + h} L ${x} ${y + h} Z `;
  for (let c = step; c < w + h; c += step) {                // line x + (y' - y) = x + c, clipped to the box
    const x0 = x + Math.max(0, c - h), y0 = y + Math.min(h, c), x1 = x + Math.min(w, c), y1 = y + Math.max(0, c - w);
    d += `M ${x0.toFixed(1)} ${y0.toFixed(1)} L ${x1.toFixed(1)} ${y1.toFixed(1)} `;
  }
  return d;
}

/** L:vars written by the systems host (ApLogic.ts) */
export const FMA = {
  LAT: 'L:DO328_FMA_LAT', LAT_ARM: 'L:DO328_FMA_LAT_ARM', VERT: 'L:DO328_FMA_VERT', VERT_ARM: 'L:DO328_FMA_VERT_ARM', AP: 'L:DO328_FMA_AP',
  FD: 'L:DO328_FD_ON', IAS_SET: 'L:DO328_AP_IAS_SET', ALT_SET: 'L:DO328_AP_ALT_SET', BARO_HPA: 'L:DO328_BARO_HPA_', DH: 'L:DO328_DH_',
  LAT_FL: 'L:DO328_FMA_LAT_FL',
} as const;
export const LAT_TXT = ['', 'ROL', 'HDG', 'VOR', 'LOC', 'LNAV', 'T/O', 'GA', 'BC'];        // v0.25: VOR / LOC (armed white, captured green); v0.27: LNAV; v0.29: T/O / GA; v1.75: BC
export const VERT_TXT = ['', 'PIT', 'VS', 'ALT', 'ASEL', 'FLCH', 'GS', 'T/O', 'GA',      // v0.25: FLCH, GS; v0.29: T/O / GA (TM 22 4.3.8: 'T/O is displayed')
  'VFLCH', 'VASL', 'VALT', 'VPTH'];                                                     // FMS build 3: VNAV submodes (Autoflight p37-38)
/** FMS build 3: armed field from the bits 1 ASEL, 2 GS, 4 VASL, 8 VPTH, 16 VNAV (white) */
export function vertArmText(b: number): string {
  const w: string[] = [];
  if (b & 2) { w.push('GS'); } if (b & 8) { w.push('VPTH'); } if (b & 4) { w.push('VASL'); } if (b & 1) { w.push('ASEL'); } if (b & 16) { w.push('VNAV'); }
  return w.slice(0, 2).join(' ');
}
const LAT_GA = (l: number): boolean => l === 6 || l === 7, VERT_GA = (v: number): boolean => v === 7 || v === 8;
const VFLCH_CODE = 9, VPTH_CODE = 12;                                                // VFLCH 9, VASL 10, VALT 11, VPTH 12

function el<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number>, p: Element): SVGElementTagNameMap[K] { return svg(tag, a, p); }
function path(p: Element, d: string, o: { stroke?: string; fill?: string; sw?: number } = {}): SVGPathElement {
  return el('path', { d, fill: o.fill || 'none', stroke: o.stroke || 'none', 'stroke-width': o.sw || 2.5, 'stroke-linejoin': 'round' }, p);
}
const T = (p: Element, x: number, y: number, t: string, size: number, fill: string, anchor = 'middle'): SVGTextElement =>
  text(p, x, y, t, { size, fill, anchor, mono: true });   // v1.34b: fixed-pitch (DuKit text mono)
/** v1.27: speed / altitude counter digits - D-DIN Condensed Bold, 25 % taller than FSLR (the author's photo: tall narrow digits filling the box) */
const TXC = (p: Element, x: number, y: number, t: string, size: number, fill: string, anchor = 'middle'): SVGTextElement =>
  text(p, x, y, t, { size, fill, anchor, family: FONT_C });
const FSC = 1.25 * FSLR;
let CLIP_N = 0;
/** v0.65: advance of one big readout digit (Roboto / Arial figures are tabular: 0.56 em); v1.27: D-DIN Condensed figures 0.41 em at FSC */
const DIGW = 0.41 * FSC;
/** v0.65 odometer column: 'cur' on the readout line, 'next' one digit pitch above; r 0..1 rolls 'next' down into place */
function rollCol(c: SVGTextElement[], cur: string, next: string, r: number): void {
  const P = 38;                                         // v1.27: 26 -> 38 (taller digits; the next one stays out of the 46 px window)
  setT(c[0], cur); setA(c[0], 'y', (CY + 1 + r * P).toFixed(1));
  setT(c[1], r > 0 ? next : ''); setA(c[1], 'y', (CY + 1 + (r - 1) * P).toFixed(1));
}

export class PfdPage {
  public g: SVGGElement;
  private side: number;
  private dataSide = 1;                                  // v0.41: side whose data / selections are drawn (SG reversion)
  private rAtt!: SVGTextElement; private rAdc!: SVGTextElement; private rHdg!: SVGTextElement; private rSgG!: SVGGElement; private rSgN!: SVGTextElement;
  // ADI
  private ball!: SVGGElement; private ballPitch!: SVGGElement; private rollPtr!: SVGGElement; private slip!: SVGPolygonElement;
  private fd!: SVGGElement; private coupleArrow!: SVGGElement; private ra!: SVGTextElement; private ladderLabels: SVGTextElement[] = [];
  private locPtr!: SVGPolygonElement; private gsG!: SVGGElement; private gsPtr!: SVGPolygonElement;
  // speed
  private spdScale!: SVGGElement; private spdLabels: { e: SVGTextElement; v: number }[] = []; private spdTicks!: SVGPathElement;
  private spdVal!: SVGTextElement; private spdSel!: SVGTextElement; private spdBug!: SVGPolygonElement; private vmo!: SVGPathElement;
  private fmsSel!: SVGTextElement; private fmsBug!: SVGPolygonElement;      // v0.90: FMS speed target (VNAV), separate from the IAS knob bug
  private toDone = false;                                          // v0.55: take-off bugs done (approach bugs from now on)
  private mach!: SVGTextElement; private vspd!: SVGTextElement; private vBugs: { g: SVGGElement; key: string }[] = []; private vbG!: SVGGElement; private trend!: SVGLineElement;
  // altitude
  private altLabels: { e: SVGTextElement }[] = []; private altTicks!: SVGPathElement; private altBig!: SVGTextElement; private altSmall: SVGTextElement[] = [];
  /** v0.65 odometer columns of the big digits: [current, next] per column, units / hundreds side first */
  private spdCol: SVGTextElement[][] = []; private altCol: SVGTextElement[][] = [];
  private altSmallG!: SVGGElement; private altSel!: SVGTextElement; private altSelBox!: SVGRectElement; private altBug!: SVGPathElement; private baro!: SVGTextElement;
  private dhLbl!: SVGTextElement; private dhVal!: SVGTextElement; private altTrend!: SVGLineElement; private gndBand!: SVGRectElement;
  // vsi
  private vsNeedle!: SVGLineElement; private vsBox!: SVGRectElement; private vsVal!: SVGTextElement; private vsTgt!: SVGTextElement; private vsBug!: SVGPolygonElement;
  private vsTgtG!: SVGGElement; private vsTgtUp!: SVGPolygonElement; private vsTgtDn!: SVGPolygonElement; private vsTgtLbl!: SVGTextElement;
  // hsi
  private card!: SVGGElement; private hdgBug!: SVGGElement; private crsG!: SVGGElement; private cdi!: SVGLineElement; private toFrom!: SVGPolygonElement;
  private rTicks!: SVGPathElement; private rLbl: { e: SVGTextElement; k: number }[] = []; private aTicks!: SVGPathElement;
  private roseG!: SVGGElement; private arcG!: SVGGElement; private ringG!: SVGGElement; private aCard!: SVGGElement; private aBug!: SVGGElement;
  private crsFill: Element[] = []; private crsStroke: Element[] = []; private crsCol = ''; private crsLbl!: SVGTextElement; private wpt!: SVGTextElement; private trkT!: SVGPathElement; private aTrkT!: SVGPathElement;   // v0.27: FMS source colour
  private aCrs!: SVGGElement; private aCdi!: SVGGElement; private aTo!: SVGPolygonElement; private aLbl: { e: SVGTextElement; k: number }[] = [];
  private hdgVal!: SVGTextElement; private crsVal!: SVGTextElement; private navSrc!: SVGTextElement; private dme!: SVGTextElement;
  // v0.71 bearing pointers: [circle, diamond] on the rose and on the arc, source annunciators (symbol + text)
  private brgR: SVGGElement[] = []; private brgA: SVGGElement[] = []; private brgLbl: SVGTextElement[] = []; private brgSym: SVGGElement[] = [];
  // FMA
  private lsb!: SVGPathElement; private spdDrum: SVGTextElement[] = []; private altHatch!: SVGPathElement; private selHatch!: SVGPathElement;
  private dmeU!: SVGTextElement; private navId!: SVGTextElement;
  // v0.72 preview (ghost needles): course pointer + deviation bar (rose / arc), preview source, glideslope preview pointer, CRS readout timer
  private pvR!: SVGGElement; private pvRCdi!: SVGRectElement; private pvA!: SVGGElement; private pvACdi!: SVGRectElement; private pvSrc!: SVGTextElement;
  private gsPv!: SVGPolygonElement; private pvObs = NaN; private pvObsT = -1e9;
  private fLat!: Tracked; private fLatArm!: Tracked; private fVert!: Tracked; private fVertArm!: Tracked; private fVertArm2!: Tracked; private fAp!: SVGTextElement; private fVta!: SVGTextElement;
  // aural pass: EGPWS box in the ADI (TMJ 34 Fig. 86) and the altitude alert on the preselect window
  private gpwsG!: SVGGElement; private gpwsBox!: SVGRectElement; private gpwsT1!: SVGTextElement; private gpwsT2!: SVGTextElement;
  private gpwsAnn = 0; private gpwsOn = 0; private aaFlashOff = false;
  private lastT = 0; private ias = 0; private iasRate = 0; private alt = 0; private altRate = 0;
  // v1.79 (the author 2026-11-16: 'flight director is a little bit twitchy on the intercept'): the sim's FD bank command jumps up to ~15 deg from
  // one sample to the next on a LOC intercept (recording g1_120754: 3-sample cycle, ~1 Hz) while the AP's own bank is smooth (bank rate
  // limited).  The cue follows a filtered command: first-order lag FD_TAU s + rate limits (ESTIMATED).  Display only - the AP is unchanged.
  private fdB = NaN; private fdP = NaN; private fdWas = false;
  // traffic + weather build: TCAS RA bands on the VSI (Fig. 60) + mode annunciation, cross-pointer FD, arc + WX radar picture
  private raLo!: SVGRectElement; private raHi!: SVGRectElement; private raGrn!: SVGRectElement; private tcasTxt!: SVGTextElement;
  private cpG!: SVGGElement; private cpH!: SVGRectElement; private cpV!: SVGRectElement;
  private symSC!: SVGGElement; private symCP!: SVGGElement;          // v1.44: aircraft symbol for the single cue / the cross pointers
  private ringL: SVGTextElement[] = []; private wxMask!: SVGPathElement; private wxTest!: SVGGElement; private wxFail!: SVGTextElement;
  private wx: WxView | null = null;

  constructor(parent: Element, side = 1, underlay?: HTMLElement) {
    this.side = side === 2 ? 2 : 1; this.dataSide = this.side;
    this.g = svg('g', {}, parent);
    // radar picture mask (ground map: black outside the sector) - first, under everything else
    this.wxMask = path(this.g, '', { fill: P.black }); this.wxMask.setAttribute('fill-rule', 'evenodd');
    if (underlay) { try { this.wx = new WxView(underlay, `do328_pfd${this.side}_wx`); } catch (e) { console.error('[DO328 PFD] wx', e); } }
    this.buildAdi(); this.buildSpeed(); this.buildAlt(); this.buildVsi(); this.buildHsi(); this.buildFma();
    this.buildFlags();
  }

  // v0.47 (Failures app) / v0.48 (start-up photos): sensor flags on top of everything.  MADC invalid (failed, unpowered, power-up test):
  // red X over the speed and altitude tapes and the VSI with boxed 'IAS' / 'ALT' / 'VS'.  AHRS invalid (failed, unpowered or still
  // initializing - SensorPowerLogic): the ADI turns plain blue with a red stacked 'ATT / FAIL', the compass card stops (frozen at the
  // last valid heading) with a red stacked 'HDG / FAIL' (the author's night start-up photo of a 328JET PFD).  The side's source follows the
  // ATT/HDG and ADC reversion knobs.
  private adiClip!: SVGGElement; private fAttFill!: SVGGElement;
  private fAtt!: SVGGElement; private fHdgRose!: SVGGElement; private fHdgArc!: SVGGElement; private fSpd!: SVGGElement; private fAlt!: SVGGElement; private fVs!: SVGGElement;
  private hdgHeld = 0;
  /** v1.34: the readout index lines (speed, altitude) - they reach outside the tapes, so they go with the IAS / ALT flags */
  private idxL: SVGLineElement[] = [];
  private buildFlags(): void {
    const g = this.g;
    const label = (p: SVGGElement, x: number, y: number, t: string): void => {
      const w = t.length * 15 + 16; rect(p, x - w / 2, y - 17, w, 34, { fill: P.black, stroke: P.red, sw: 2.5 }); T(p, x, y + 1, t, FS, P.red);
    };
    const stacked = (p: SVGGElement, x: number, y: number, a: string, b: string, fill?: string): void => {
      rect(p, x - 40, y - 30, 80, 64, { stroke: P.red, sw: 2, fill }); T(p, x, y - 11, a, FS, P.red); T(p, x, y + 17, b, FS, P.red);
    };
    const xbox = (x0: number, y0: number, x1: number, y1: number, t: string): SVGGElement => {
      const fg = el('g', {}, g);
      rect(fg, x0, y0, x1 - x0, y1 - y0, { fill: P.black, stroke: P.red, sw: 2 });
      line(fg, x0, y0, x1, y1, P.red, 3); line(fg, x0, y1, x1, y0, P.red, 3);
      label(fg, (x0 + x1) / 2, (y0 + y1) / 2, t); show(fg, false); return fg;
    };
    this.fSpd = xbox(SPD.x0 - 8, SPD.y0, SPD.x1 + 4, SPD.y1, 'IAS');
    this.fAlt = xbox(ALT.x0 - 8, ALT.y0, ALT.x1 + 6, ALT.y1, 'ALT');
    this.fVs = xbox(VSI.x - 2, VSI.cy - VSI.frame, VSI.x + VSI.w, VSI.cy + VSI.frame, 'VS');
    // v0.48a (the author: 'the plane on the artificial horizon is still shown during the alignment'): the blue fill replaces only the
    // sphere (inside the ADI clip, under the aircraft symbol and wing markers); the FD bars go; the flag text sits on top
    this.fAttFill = el('g', {}, this.adiClip); rect(this.fAttFill, CX - 900, CY - 900, 1800, 1800, { fill: P.sky }); show(this.fAttFill, false);
    this.fAtt = el('g', {}, g); stacked(this.fAtt, CX, CY - 110, 'ATT', 'FAIL'); show(this.fAtt, false);
    this.fHdgRose = el('g', {}, g); stacked(this.fHdgRose, HSI.cx, HSI.cy - 72, 'HDG', 'FAIL', P.black); show(this.fHdgRose, false);
    this.fHdgArc = el('g', {}, g); stacked(this.fHdgArc, ARC.cx, ARC.cy - ARC.r + 92, 'HDG', 'FAIL', P.black); show(this.fHdgArc, false);
  }

  // ================================================================================================ build
  private adiOutline(): string {
    const yTop = CY - Math.sqrt(ADI_TOP_R * ADI_TOP_R - ADI_HW * ADI_HW);
    const yb = ADI_BOT - ADI_BOT_R, yBot = yb + Math.sqrt(ADI_BOT_R * ADI_BOT_R - ADI_HW * ADI_HW);
    return `M ${CX - ADI_HW} ${yBot.toFixed(1)} L ${CX - ADI_HW} ${yTop.toFixed(1)} A ${ADI_TOP_R} ${ADI_TOP_R} 0 0 1 ${CX + ADI_HW} ${yTop.toFixed(1)} ` +
      `L ${CX + ADI_HW} ${yBot.toFixed(1)} A ${ADI_BOT_R} ${ADI_BOT_R} 0 0 1 ${CX - ADI_HW} ${yBot.toFixed(1)} Z`;
  }
  private buildAdi(): void {
    const g = this.g;
    const id = `pfdclip${this.side}_${CLIP_N++}`;
    const defs = el('defs', {}, g); const cp = el('clipPath', { id }, defs); path(cp, this.adiOutline(), { fill: '#fff' });
    const clipped = el('g', { 'clip-path': `url(#${id})` }, g); this.adiClip = clipped;
    this.ball = el('g', {}, clipped); this.ballPitch = el('g', {}, this.ball);
    rect(this.ballPitch, CX - 900, CY - 2400, 1800, 2400, { fill: P.sky });
    rect(this.ballPitch, CX - 900, CY, 1800, 2400, { fill: P.ground });
    line(this.ballPitch, CX - 900, CY, CX + 900, CY, P.white, 2.5);
    // pitch ladder: 2.5 deg steps to +-30, 10-deg lines to +-90
    for (let d = -90; d <= 90; d += 2.5) {
      if (d === 0) { continue; }
      const y = CY - d * PPD, a = Math.abs(d);
      if (a > 30 && a % 10 !== 0) { continue; }
      const hw = a % 10 === 0 ? 46 : a % 5 === 0 ? 24 : 11;
      line(this.ballPitch, CX - hw, y, CX + hw, y, P.white, 2.5);
      if (a % 10 === 0) {
        const lbl = String(a);
        this.ladderLabels.push(T(this.ballPitch, CX - hw - 20, y + 1, lbl, FSS, P.white), T(this.ballPitch, CX + hw + 20, y + 1, lbl, FSS, P.white));
      }
    }
    // roll pointer (sky pointer, white triangle) + slip / skid trapezoid - rotate with the ball
    this.rollPtr = el('g', {}, clipped);
    poly(this.rollPtr, [[CX, CY - ADI_TOP_R + 2], [CX - 11, CY - ADI_TOP_R + 21], [CX + 11, CY - ADI_TOP_R + 21]], { fill: P.white });
    this.slip = poly(this.rollPtr, [[CX - 13, CY - ADI_TOP_R + 24], [CX + 13, CY - ADI_TOP_R + 24], [CX + 16, CY - ADI_TOP_R + 31], [CX - 16, CY - ADI_TOP_R + 31]],
      { fill: P.white }) as SVGPolygonElement;
    // outline + fixed roll scale (ticks outside the top arc)
    path(g, this.adiOutline(), { stroke: P.white, sw: 2 });
    for (const a of [-60, -45, -30, -20, -10, 10, 20, 30, 45, 60]) {
      const r0 = ADI_TOP_R, r1 = ADI_TOP_R + (Math.abs(a) === 30 || Math.abs(a) === 60 ? 18 : 11), s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180);
      if (Math.abs(a) === 45) {
        const p = (r: number, da: number): [number, number] => [CX + r * Math.sin((a + da) * Math.PI / 180), CY - r * Math.cos((a + da) * Math.PI / 180)];
        poly(g, [p(r0 + 2, 0), p(r0 + 13, -2.2), p(r0 + 13, 2.2)], { stroke: P.white, sw: 2 });
      } else { line(g, CX + r0 * s, CY - r0 * c, CX + r1 * s, CY - r1 * c, P.white, 2.5); }
    }
    poly(g, [[CX, CY - ADI_TOP_R - 1], [CX - 10, CY - ADI_TOP_R - 16], [CX + 10, CY - ADI_TOP_R - 16]], { stroke: P.white, sw: 2 });   // zero index
    // v0.24b (the author: 'make the PFD airplane and flight director match this one ... more accurate to the one on the actual plane'):
    // symbol, command bars and wing markers traced from his Primus artwork (ADI 454 px wide there -> scale 0.70; pitch 10.55 px/deg
    // there vs 7.5 here), colours sampled from it.
    // FD single-cue command bars: two pink blades beside the apex, outer ends squared off with an end facet, drawn in the aircraft frame
    this.fd = el('g', {}, g);
    for (const sx of [-1, 1]) {
      const q = (x: number, y: number): [number, number] => [CX + sx * x, CY + y];
      poly(this.fd, [q(9, 0.5), q(126, 22), q(126, 41), q(5.5, 0.5)], { fill: P.fdFill, stroke: P.fdEdge, sw: 2 });
      poly(this.fd, [q(126, 22), q(106.4, 34.5)], { stroke: P.fdEdge, sw: 2, closed: false });
    }
    // traffic + weather build: cross-pointer FD (MFD DISPLAY menu SC / CP, TMJ 34 Fig. 90 - INFERRED Primus cross pointers: pitch bar
    // 2 px per 0.27 deg as the single cue, roll bar 2.5 px per deg of bank error)
    this.cpG = el('g', {}, g);
    this.cpH = rect(this.cpG, CX - 110, CY - 2.5, 220, 5, { fill: P.fdFill, stroke: P.fdEdge, sw: 1.5 });
    this.cpV = rect(this.cpG, CX - 2.5, CY - 110, 5, 220, { fill: P.fdFill, stroke: P.fdEdge, sw: 1.5 });
    this.symSC = el('g', {}, g);
    // aircraft symbol: black delta with a yellow outline, ridge from the apex to the wing tips, raised centre notch in the trailing edge
    const sym = (pts: [number, number][], closed = true, p: Element = this.symSC): void => {
      const e = poly(p, pts.map(([x, y]) => [CX + x, CY + y] as [number, number]), { fill: closed ? P.symFill : undefined, stroke: P.symEdge, sw: 3, closed });
      e.setAttribute('stroke-miterlimit', '4');
    };
    sym([[0, 2], [101.5, 36.5], [35, 36.5], [35, 30.5], [-35, 30.5], [-35, 36.5], [-101.5, 36.5]]);
    sym([[0, 2], [0, 15]], false); sym([[-101.5, 36.5], [0, 15], [101.5, 36.5]], false);
    // v1.44 (the author's list): with the cross pointers the symbol is the Primus cross-pointer airplane - two L-shaped wings and a centre
    // square, black with the yellow outline; the cross bars are drawn over it (5 px)
    this.symCP = el('g', {}, g); show(this.symCP, false);
    for (const k of [-1, 1]) { sym([[k * 104, -4.5], [k * 34, -4.5], [k * 34, 19], [k * 42.5, 19], [k * 42.5, 4.5], [k * 104, 4.5]], true, this.symCP); }
    sym([[-5.5, -5.5], [5.5, -5.5], [5.5, 5.5], [-5.5, 5.5]], true, this.symCP);
    g.appendChild(this.cpG);
    // wing (horizon reference) markers at the ADI edges: black with a yellow outline
    rect(g, CX - ADI_HW - 1, CY - 2, 19.5, 8.5, { fill: P.symFill, stroke: P.symEdge, sw: 2 });
    rect(g, CX + ADI_HW - 18.5, CY - 2, 19.5, 8.5, { fill: P.symFill, stroke: P.symEdge, sw: 2 });
    // FD coupling arrow (green, points to the coupled side) and radio altitude
    // v0.24c: drawn (the sim's font has no arrow glyph - the author: 'showing as a box'); points to the coupled side (pilot's, ApLogic CPL)
    this.coupleArrow = el('g', {}, g);
    { const ay = CY - ADI_TOP_R - 32;
      poly(this.coupleArrow, [[CX - 17, ay], [CX - 4, ay - 9], [CX - 4, ay - 3], [CX + 17, ay - 3], [CX + 17, ay + 3], [CX - 4, ay + 3], [CX - 4, ay + 9]], { fill: P.green }); }
    this.ra = T(g, CX, ADI_BOT - 26, '', FSL, P.green);
    // localizer scale dots below the ADI (photo)
    for (const dx of [-60, -30, 0, 30, 60]) {
      if (dx === 0) { rect(g, CX - 5, ADI_BOT + 14, 10, 10, { stroke: P.white, sw: 2 }); } else { el('circle', { cx: CX + dx, cy: ADI_BOT + 19, r: 5, fill: 'none', stroke: P.white, 'stroke-width': 2 }, g); }
    }
    // v0.25 (APP mode): ADI localizer pointer on those dots and the glideslope scale + pointer right of the ADI (TMJ 31 Fig. 52 'ADI
    // localizer deviation scale and pointer', 'vertical deviation display'); green = NAV 1 source colour, shown with a LOC / GS signal
    this.locPtr = poly(g, [[CX, ADI_BOT + 12], [CX - 8, ADI_BOT + 27], [CX + 8, ADI_BOT + 27]], { fill: P.green, stroke: P.black, sw: 1 }) as SVGPolygonElement;
    this.gsG = el('g', {}, g);
    for (const dy of [-60, -30, 0, 30, 60]) {
      if (dy === 0) { rect(this.gsG, GSX - 5, CY - 5, 10, 10, { stroke: P.white, sw: 2 }); } else { el('circle', { cx: GSX, cy: CY + dy, r: 5, fill: 'none', stroke: P.white, 'stroke-width': 2 }, this.gsG); }
    }
    this.gsPtr = poly(this.gsG, [[GSX + 4, CY], [GSX + 19, CY - 8], [GSX + 19, CY + 8]], { fill: P.green, stroke: P.black, sw: 1 }) as SVGPolygonElement;
    // v0.72 glideslope preview (FCOM p. 32 'vertical deviation preview scale'): hollow dim white pointer on the same scale
    this.gsPv = poly(this.gsG, [[GSX + 4, CY], [GSX + 19, CY - 8], [GSX + 19, CY + 8]], { fill: 'none', stroke: P.dim, sw: 2 }) as SVGPolygonElement;
  }

  private buildSpeed(): void {
    const g = this.g, s = SPD;
    rect(g, s.x0, s.y0, s.x1 - s.x0, s.y1 - s.y0, { fill: P.slate });
    const id = `spdclip${this.side}_${CLIP_N++}`; const cp = el('clipPath', { id }, el('defs', {}, g)); rect(cp, s.x0, s.y0, s.x1 - s.x0, s.y1 - s.y0, { fill: '#fff' });
    const cl = el('g', { 'clip-path': `url(#${id})` }, g);
    this.spdScale = el('g', {}, cl);
    this.spdTicks = path(this.spdScale, '', { stroke: P.white, sw: 2.5 });
    for (let k = 0; k < 14; k++) { this.spdLabels.push({ e: T(this.spdScale, s.x1 - 22, 0, '', FS, P.white, 'end'), v: -1 }); }
    // v1.34 (OY-NCJ frame, 328JET video frame: a solid red bar down the tape's inner edge, no barber pole): solid, 7 px (was 9 px dashed)
    this.vmo = path(cl, '', { stroke: P.red, sw: 7 });
    this.lsb = path(cl, '', { stroke: P.red, sw: 9 });              // v0.29: low speed awareness (shaker speed, SpsLogic)
    this.trend = line(cl, s.x1 - 4, CY, s.x1 - 4, CY, P.green, 4);
    // v1.34 (OY-NCJ / UHQ / video frames): the tape's inner edge is a white line the ticks hang off (both tapes)
    line(g, s.x1, s.y0, s.x1, s.y1, P.white, 2.5);
    // v0.55: + VSEC 'S' (final segment) and the approach bugs VREF 'RF' (EICAS REF DATA LANDG 'VFLO') / VAPP 'AP' (INFERRED labels)
    // v0.84 (the author 2026-10-19, 328-300 video frame (London City): green bracket + 'SEC' at the final-segment speed; 'go for changing it to
    // SEC'): VSEC drawn as a green 'SEC' bug; the others stay cyan (INFERRED)
    // v0.85 (the author 2026-10-19: 'check the size of the speed references on the tape? They seem small in the sim'; London City frame: the
    // bug crosses the tape's right edge, the label outside the tape about the size of the tape numerals): 24 px x 4 px bug across the
    // edge, label right of the tape in the numeral size; clipped to the tape's height, off with the IAS flag
    { const idv = `spdvb${this.side}_${CLIP_N++}`; rect(el('clipPath', { id: idv }, el('defs', {}, g)), s.x0, s.y0, s.x1 - s.x0 + 66, s.y1 - s.y0, { fill: '#fff' });
      this.vbG = el('g', { 'clip-path': `url(#${idv})` }, g); }
    for (const [key, lbl] of [['V1', '1'], ['VR', 'R'], ['V2', '2'], ['VSEC', 'SEC'], ['VFLO', 'RF'], ['VAPP', 'AP']]) {
      const bc = key === 'VSEC' ? P.green : P.cyan;
      const bg = el('g', {}, this.vbG); line(bg, s.x1 - 13, 0, s.x1 + 11, 0, bc, 4); T(bg, s.x1 + 15, 1, lbl, FS, bc, 'start');
      this.vBugs.push({ g: bg, key });
    }
    // v1.26 (the author 2026-10-25, PFD frames: 'the cyan solid and magenta hollow speed bug ... are arrows on the outside of the speed tape vs
    // brackets on the inside'): a left-pointing triangle just outside the tape's right edge; off the tape it parks at the tape's end
    // (photo: IAS 156 selected at 241 kt - the cyan arrow at the bottom corner).  Not clipped.
    const bugPts: [number, number][] = [[s.x1 + 1, CY], [s.x1 + 18, CY - 10], [s.x1 + 18, CY + 10]];
    const bugG = el('g', {}, g);
    this.spdBug = poly(bugG, bugPts, { fill: P.cyan }) as SVGPolygonElement;
    // v0.90 (the author 2026-10-20, option A: 'if atc gives different speed or I'm getting vectored ... I'd like to know'): the FMS speed target
    // gets its own magenta bug, drawn hollow over the cyan knob bug so both read when they coincide (INFERRED symbol - the 328 FCOM shows
    // only the cyan IAS bug)
    this.fmsBug = poly(bugG, bugPts, { stroke: P.magenta, sw: 2.5 }) as SVGPolygonElement;
    // readout box with pointer; v0.30: hundreds + tens big, units on a rolling drum in a taller window (TMJ AFCS Figs. 30 / 33 / 36)
    // v1.34 (OY-NCJ / UHQ / video frames): no arrow tip - a plain box and a white index line from the drum window across the tape edge,
    // ~16 px past it; the drum digits as big as the others (window +-41 px, was +-34)
    poly(g, [[s.x0 - 2, CY - 24], [s.x1 - 37, CY - 24], [s.x1 - 37, CY - 41], [s.x1 - 14, CY - 41], [s.x1 - 14, CY + 41], [s.x1 - 37, CY + 41],
      [s.x1 - 37, CY + 24], [s.x0 - 2, CY + 24]], { fill: P.black, stroke: P.white, sw: 2 });
    this.idxL.push(line(g, s.x1 - 14, CY, s.x1 + 16, CY, P.white, 2.5));
    this.spdVal = TXC(g, s.x1 - 38, CY + 1, '', FSC, P.white, 'end');
    // v0.65 (the author, route test 2026-10-13: 199 -> 200 read '190' - 'the first and second digit should move as well'): the tens and
    // hundreds roll like an odometer during the last knot before they change (clipped to the big-digit window)
    { const idb = `spdbig${this.side}_${CLIP_N++}`; const cpb = el('clipPath', { id: idb }, el('defs', {}, g)); rect(cpb, s.x0 - 1, CY - 23, s.x1 - 37 - s.x0, 46, { fill: '#fff' });
      const rb = el('g', { 'clip-path': `url(#${idb})` }, g);
      for (let c = 0; c < 2; c++) { const cx = s.x1 - 38 - (c + 0.5) * DIGW; this.spdCol.push([TXC(rb, cx, 0, '', FSC, P.white), TXC(rb, cx, 0, '', FSC, P.white)]); } }
    { const idd = `spdroll${this.side}_${CLIP_N++}`; const cpd = el('clipPath', { id: idd }, el('defs', {}, g)); rect(cpd, s.x1 - 36, CY - 40, 21, 80, { fill: '#fff' });
      const rg = el('g', { 'clip-path': `url(#${idd})` }, g);
      for (let k = 0; k < 5; k++) { this.spdDrum.push(TXC(rg, s.x1 - 25.5, 0, '', FSC, P.white)); } }
    this.spdSel = T(g, (s.x0 + s.x1) / 2, s.y0 - 20, '', FSR, P.amber);
    this.fmsSel = T(g, (s.x0 + s.x1) / 2, s.y0 - 44, '', FS, P.magenta);     // v0.90: FMS speed target readout above the knob readout
    this.mach = T(g, s.x0 - 2, s.y1 + 23, '', FSM2, P.white, 'start');
    this.vspd = T(g, s.x0 + 2, s.y1 + 21, 'VSPD', FSS, P.amber, 'start');
  }

  private buildAlt(): void {
    const g = this.g, a = ALT;
    rect(g, a.x0, a.y0, a.x1 - a.x0, a.y1 - a.y0, { fill: P.slate });
    const id = `altclip${this.side}_${CLIP_N++}`; const cp = el('clipPath', { id }, el('defs', {}, g)); rect(cp, a.x0, a.y0, a.x1 - a.x0, a.y1 - a.y0, { fill: '#fff' });
    const cl = el('g', { 'clip-path': `url(#${id})` }, g);
    this.gndBand = rect(cl, a.x0, a.y1, a.x1 - a.x0, 0, { fill: P.ground });
    this.altTicks = path(cl, '', { stroke: P.white, sw: 2.5 });
    for (let k = 0; k < 8; k++) { this.altLabels.push({ e: T(cl, a.x1 - 6, 0, '', FS, P.white, 'end') }); }
    this.altTrend = line(cl, a.x0 + 4, CY, a.x0 + 4, CY, P.green, 4);
    line(g, a.x0, a.y0, a.x0, a.y1, P.white, 2.5);                    // v1.34: inner-edge line (as the speed tape)
    // readout box: pointer on the left, big digits (thousands + hundreds), rolling 20-ft tens in a tall window
    // v0.27a (the author: 'Above 10000 the first digit gets covered on the altitude tape'): three big digits (118 = 11,8xx ft) did not fit
    // the 40 px window - box widened to the tape edge, pointer moved out over the tape border (tip 6 px outside)
    // v1.26: 8 px wider to the right (bigger digits)
    // v1.34 (OY-NCJ / UHQ / video frames): no arrow tip - a plain box and a white index line from ~14 px outside the tape edge to the box
    poly(g, [[a.x0 + 3, CY - 24], [a.x1 - 22, CY - 24], [a.x1 - 22, CY - 36], [a.x1 + 11, CY - 36], [a.x1 + 11, CY + 36],
      [a.x1 - 22, CY + 36], [a.x1 - 22, CY + 24], [a.x0 + 3, CY + 24]], { fill: P.black, stroke: P.white, sw: 2 });
    this.idxL.push(line(g, a.x0 - 14, CY, a.x0 + 3, CY, P.white, 2.5));
    this.altBig = TXC(g, a.x1 - 23, CY + 1, '', FSC, P.white, 'end');
    // v0.65: hundreds / thousands / ten-thousands roll like an odometer during the last 20 ft before they change
    { const idb = `altbig${this.side}_${CLIP_N++}`; const cpb = el('clipPath', { id: idb }, el('defs', {}, g)); rect(cpb, a.x0 + 4, CY - 23, a.x1 - 26 - a.x0, 46, { fill: '#fff' });
      const rb = el('g', { 'clip-path': `url(#${idb})` }, g);
      for (let c = 0; c < 3; c++) { const cx = a.x1 - 23 - (c + 0.5) * DIGW; this.altCol.push([TXC(rb, cx, 0, '', FSC, P.white), TXC(rb, cx, 0, '', FSC, P.white)]); }
      // v1.32 (the author, sim 2026-10-26, 9,994 ft: 'text can use adjusting ... in the altitude window'): the cross-hatched ten-thousands
      // digit sat over the '1' rolling in at 9,98x - 9,999 ft.  It is now the drum face of that column: in the digits' clip, it rolls
      // out as the '1' rolls in (and back on the way down).
      this.altHatch = path(rb, hatchD(a.x1 - 23 - 3 * DIGW, CY - 11, 13, 22), { stroke: P.white, sw: 1.5 }); }
    const id2 = `altroll${this.side}_${CLIP_N++}`; const cp2 = el('clipPath', { id: id2 }, el('defs', {}, g)); rect(cp2, a.x1 - 22, CY - 35, 33, 70, { fill: '#fff' });
    const rg = el('g', { 'clip-path': `url(#${id2})` }, g); this.altSmallG = el('g', {}, rg);
    // v1.34 (OY-NCJ frame: the 20-ft drum digits ~15 px tall, ~70 % of the big ones): FSS -> FS (12.7 -> 15.7 px digits)
    for (let k = 0; k < 5; k++) { this.altSmall.push(TXC(this.altSmallG, a.x1 - 5, 0, '', FS, P.white)); }
    // v1.23 (the author 2026-10-25: 'alt selector bug is covered by altitude'): the bug was drawn under the readout box, so at the selected
    // altitude (box at the tape centre) it vanished.  It now sits over the box in its own copy of the tape clip: on altitude it shows
    // on the box's left edge, notch on the pointer.
    // v1.26 (the author 2026-10-25, PFD frames: 'Same with the altitude selector, during the climb it's pinned to the top until it comes into
    // view'): a right-pointing cyan triangle just outside the tape's left edge (VALT frame: left of the readout pointer), parked at the
    // tape's top / bottom end while the selected altitude is off the tape.  Over the readout box, not clipped.
    this.altBug = path(g, '', { fill: P.cyan });
    // selected altitude (box) above, baro + MDA / DH below
    this.altSelBox = rect(g, a.x0 + 2, a.y0 - 34, a.x1 - a.x0 - 4, 30, { stroke: P.cyan, sw: 2 });
    this.altSel = T(g, a.x1 + 4, a.y0 - 20, '', FSR, P.cyan, 'end');       // v0.30: right-aligned, hatch slot in front (Figs. 30 / 33 / 36)
    // v1.34b: the hatch sits in the first of five fixed-pitch cells (was 5 x 0.58 em, 13 px)
    this.selHatch = path(g, hatchD(a.x1 + 4 - 4.5 * CELL_B * FSR - 5.5, a.y0 - 31, 11, 21, 4.5), { stroke: P.cyan, sw: 1.3 });   // 11 px wide in the 17 px cell
    this.baro = T(g, a.x0 + 2, a.y1 + 23, '', FSN, P.cyan, 'start');
    // v1.26: on the baro row (frames: '570 MDA' level with '1013'), clear of the parked altitude bug
    this.dhLbl = T(g, a.x0 - 8, a.y1 + 23, 'MDA', FSNS, P.cyan, 'end');
    this.dhVal = T(g, a.x0 - 66, a.y1 + 23, '-----', FSNS, P.amber, 'end');
  }

  private vsY(v: number): number {
    const a = Math.min(Math.abs(v), 3200), h = VSI.half;
    const f = a <= 1000 ? a / 1000 * 0.48 : a <= 2000 ? 0.48 + (a - 1000) / 1000 * 0.30 : 0.78 + (a - 2000) / 1000 * 0.22;
    return VSI.cy - Math.sign(v) * Math.min(1.04, f) * h;
  }
  /** tick from the scale line towards the needle pivot (radial ticks, TMJ Fig. 53) */
  private vsTick(v: number, len: number): [number, number, number, number] {
    const y0 = this.vsY(v), dx = VSI.pivotX - VSI.x, dy = VSI.cy - y0, L = Math.hypot(dx, dy);
    return [VSI.x, y0, VSI.x + len * dx / L, y0 + len * dy / L];
  }
  private buildVsi(): void {
    // v0.24c (the author: 'the VSI looks slightly different on the real jet' + photo; TMJ Fig. 53): white frame open on the right (the
    // display edge), radial ticks at 0.5 / 1 / 2 / 3 (x 1000 fpm) towards the needle pivot off the screen, labels 1 2 3, readout box at
    // the right edge on the zero line (always drawn, digits from 200 fpm), needle from the scale line under the box
    const g = this.g, v = VSI, top = v.cy - v.frame, bot = v.cy + v.frame, xr = v.x + v.w;
    path(g, `M ${xr} ${top} L ${v.x} ${top} L ${v.x} ${bot} L ${xr} ${bot}`, { stroke: P.white, sw: 2.5 });
    let d = '';
    for (const x of [0, 500, 1000, 2000, 3000]) {
      for (const sg of x ? [1, -1] : [1]) {
        const len = x === 500 ? 10 : 18, [x0, y0, x1, y1] = this.vsTick(sg * x, len);
        d += `M ${x0} ${y0.toFixed(1)} L ${x1.toFixed(1)} ${y1.toFixed(1)} `;
        if (x >= 1000) { T(g, x1 + 10, y1, String(x / 1000), FSS, P.white); }
      }
    }
    path(g, d, { stroke: P.white, sw: 2.5 });
    // TCAS RA (TMJ 34 Fig. 60): red bands over the vertical speeds to avoid, green corrective ('fly-to') area, on the scale line
    this.raLo = rect(g, v.x + 2, v.cy, 11, 0, { fill: P.red }); this.raHi = rect(g, v.x + 2, v.cy, 11, 0, { fill: P.red });
    this.raGrn = rect(g, v.x + 2, v.cy, 11, 0, { fill: P.green });
    this.vsBug = poly(g, [[v.x - 1, v.cy], [v.x - 10, v.cy - 7], [v.x - 10, v.cy + 7]], { fill: P.cyan }) as SVGPolygonElement;
    const id = `vsclip${this.side}_${CLIP_N++}`; rect(el('clipPath', { id }, el('defs', {}, g)), v.x, top, v.w, bot - top, { fill: '#fff' });
    this.vsNeedle = line(el('g', { 'clip-path': `url(#${id})` }, g), xr, v.cy, v.x + 2, v.cy, P.white, 4);
    this.vsBox = rect(g, xr - 54, v.cy - 15, 54, 30, { fill: '#000', stroke: P.white, sw: 2 });
    this.vsVal = T(g, xr - 5, v.cy + 1, '', FSS, P.white, 'end');
    // VS target above the scale: 'VS', drawn arrow (no arrow glyph in the sim's font), value
    const ty = top - 18, tx = v.x + 24;   // v1.34b: 30 -> 24 - the fixed-pitch value stays inside the frame (photo: 'VN' starts left of it)
    this.vsTgtG = el('g', {}, g);
    this.vsTgtLbl = T(this.vsTgtG, tx - 2, ty, 'VS', FS, P.cyan, 'end');
    this.vsTgtDn = poly(this.vsTgtG, [[tx + 3, ty - 9], [tx + 7, ty - 9], [tx + 7, ty + 2], [tx + 11, ty + 2], [tx + 5, ty + 10], [tx - 1, ty + 2], [tx + 3, ty + 2]], { fill: P.cyan }) as SVGPolygonElement;
    this.vsTgtUp = poly(this.vsTgtG, [[tx + 3, ty + 9], [tx + 7, ty + 9], [tx + 7, ty - 2], [tx + 11, ty - 2], [tx + 5, ty - 10], [tx - 1, ty - 2], [tx + 3, ty - 2]], { fill: P.cyan }) as SVGPolygonElement;
    this.vsTgt = T(this.vsTgtG, tx + 14, ty, '', FS, P.cyan, 'start');
    // TCAS mode (Fig. 60 'RA ANNUN', Fig. 79 'TCAS FAIL'): TCAS OFF white (QRH 11-11), TA ONLY / TCAS TEST white, TCAS FAIL amber
    this.tcasTxt = T(g, v.x + 30, H - 14, '', FSS, P.white);
  }

  private buildHsi(): void {
    const g = this.g, h = HSI;
    // v0.24c (the author: 'The 360 compass arc cuts off at a certain point instead of looking like it doesn't fit on the screen' + photo;
    // TMJ Fig. 55): the rotating card and the heading bug show only between -128 and +128 deg from the lubber line - the rose ends
    // above the bottom of the screen instead of running off it.  The course pointer / CDI stay whole.
    // v1.89: no wedge clip-path (Coherent dropped the MFD's for single frames): ticks drawn per update within +-HSI_ARC (DuKit.cardTicks),
    // labels on the rotating card shown within +-(HSI_ARC - 2), the bug hidden in the gap
    this.roseG = el('g', {}, g); const rg = this.roseG;
    this.rTicks = path(rg, '', { stroke: P.white, sw: 2.5 });
    this.card = el('g', {}, rg);
    for (let a = 0; a < 360; a += 5) {
      const s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180);
      if (a % 30 === 0) {
        const lbl = a === 0 ? 'N' : a === 90 ? 'E' : a === 180 ? 'S' : a === 270 ? 'W' : String(a / 10);
        const x = h.cx + (h.r - 36) * s, y = h.cy - (h.r - 36) * c;
        const t = T(this.card, x, y, lbl, a % 90 === 0 ? FSL : FS, P.white); t.setAttribute('transform', `rotate(${a} ${x.toFixed(1)} ${y.toFixed(1)})`);
        this.rLbl.push({ e: t, k: a });
      }
    }
    // fixed 45-deg index marks + lubber triangle
    for (const a of [45, 90, 270, 315]) {                                             // v0.24c: 135 / 225 fell in the gap
      const s = Math.sin(a * Math.PI / 180), c = Math.cos(a * Math.PI / 180);
      line(rg, h.cx + (h.r + 4) * s, h.cy - (h.r + 4) * c, h.cx + (h.r + 16) * s, h.cy - (h.r + 16) * c, P.white, 2.5);
    }
    // heading bug (cyan notched), rotates about the centre; v1.34: the Primus block outside the card (DuKit hdgBugPts).  v1.54 (the author:
    // "heading bug covers the current heading indication"): drawn first - the track T and the lubber triangle go over it, so the lubber
    // shows in the bug's notch when the bug is on the heading
    this.hdgBug = hdgBug(el('g', {}, rg), h.cx, h.cy - h.r, P.cyan);                 // v1.89: no clip - hidden in the gap (update)
    // v0.27a (the author, TMJ Fig. 52 circled 'T': 'I believe that T actually shows the aircraft's track adjusted for winds ... in every other
    // diagram it's covered by the current heading because there is no wind'): track pointer - white T on the card rim at the ground
    // track, drawn under the lubber triangle (now filled black) so it hides there with no drift
    this.trkT = path(rg, `M ${h.cx} ${h.cy - h.r - 1} L ${h.cx} ${h.cy - h.r - 15} M ${h.cx - 6} ${h.cy - h.r - 15} L ${h.cx + 6} ${h.cy - h.r - 15}`,
      { stroke: P.white, sw: 2.5 });
    poly(rg, [[h.cx, h.cy - h.r + 2], [h.cx - 11, h.cy - h.r - 16], [h.cx + 11, h.cy - h.r - 16]], { stroke: P.white, sw: 2.5, fill: P.black });
    // v0.71 bearing pointers under the course pointer (FCOM Autoflight p. 7 PFD drawing: circle = single line with a circle on the head
    // side, diamond = double line with a diamond head and a closed double tail)
    this.brgR = [this.brgPtr(rg, h.cx, h.cy, h.r, 1), this.brgPtr(rg, h.cx, h.cy, h.r, 2)];
    // v0.72 preview course pointer (FCOM p. 7 drawing: hollow outline pointer, head / shaft, deviation bar, tail - 'dim white', p. 32);
    // under the active course pointer
    { const r = this.pvPtr(rg, h.cx, h.cy, h.r, 22, 46, 80, 74, 74, 80, h.r - 104); this.pvR = r.g; this.pvRCdi = r.cdi; }
    // course pointer (green) with CDI bar, dots and TO / FROM
    this.crsG = el('g', {}, rg);
    for (const dx of [-60, -30, 30, 60]) { el('circle', { cx: h.cx + dx, cy: h.cy, r: 5, fill: 'none', stroke: P.white, 'stroke-width': 2 }, this.crsG); }
    this.crsFill.push(poly(this.crsG, [[h.cx, h.cy - h.r + 22], [h.cx - 12, h.cy - h.r + 46], [h.cx - 3, h.cy - h.r + 46], [h.cx - 3, h.cy - 80], [h.cx + 3, h.cy - 80],
      [h.cx + 3, h.cy - h.r + 46], [h.cx + 12, h.cy - h.r + 46]], { fill: P.green }));
    this.crsFill.push(rect(this.crsG, h.cx - 3, h.cy + 80, 6, h.r - 104, { fill: P.green }));
    this.cdi = line(this.crsG, h.cx, h.cy - 74, h.cx, h.cy + 74, P.green, 6); this.crsStroke.push(this.cdi);
    this.toFrom = poly(this.crsG, [[h.cx + 34, h.cy - 40], [h.cx + 26, h.cy - 26], [h.cx + 42, h.cy - 26]], { fill: P.green }) as SVGPolygonElement;
    this.crsFill.push(this.toFrom);
    // aircraft symbol (white)
    path(rg, `M ${h.cx} ${h.cy - 22} L ${h.cx} ${h.cy + 20} M ${h.cx - 20} ${h.cy - 4} L ${h.cx + 20} ${h.cy - 4} M ${h.cx - 9} ${h.cy + 16} L ${h.cx + 9} ${h.cy + 16}`,
      { stroke: P.white, sw: 3.5 });
    this.buildArc();
    // data fields
    T(g, 52, 604, 'HDG', FSN, P.cyan, 'start'); this.hdgVal = T(g, 52, 634, '', FSN, P.cyan, 'start');
    this.crsLbl = T(g, 34, 816, 'CRS', FSN, P.green, 'start'); this.crsVal = T(g, 34, 846, '', FSN, P.green, 'start');
    this.navSrc = T(g, 232, 554, '', FSN, P.green);
    this.pvSrc = T(g, 232, 582, '', FSNS, P.dim);                       // v0.72 preview source below the NAV source (FCOM p. 7 'FMS / LOC1')
    // v1.29 (the author's PFD photo: '16.7NM' tight, 'ENUGA' below): value ends 2 px before 'NM' (D-DIN 'NM' = 1.366 em)
    this.dme = T(g, 550 - monoW('NM', FSN) - 1, 556, '', FSN, P.green, 'end');   // v1.34b: fixed-pitch 'NM' width (+ the cell's own margin)   // v0.30: value + 'NM' (amber dashes, green unit), ident below
    this.dmeU = T(g, 550, 556, 'NM', FSN, P.green, 'end');
    this.navId = T(g, 550, 582, '', FSNS, P.green, 'end');
    this.wpt = T(g, 550, 526, '', FSN, P.magenta, 'end');            // v0.27: FMS TO waypoint (above the distance); v1.29: unused (ident below)
    // v0.71 bearing source annunciators left of the HSI (FCOM p. 7: 'O VOR1' / '<> ADF2' between MSG / APP and DTK)
    for (const k of [1, 2] as const) {
      const y = 712 + (k - 1) * 34, sg = el('g', {}, g), c = k === 1 ? P.cyan : P.white;
      if (k === 1) { el('circle', { cx: 44, cy: y - 9, r: 10, fill: 'none', stroke: c, 'stroke-width': 2.5 }, sg); }
      else { poly(sg, [[44, y - 21], [55, y - 9], [44, y + 3], [33, y - 9]], { stroke: c, sw: 2.5, fill: 'none' }); }
      this.brgSym.push(sg); this.brgLbl.push(T(g, 62, y, '', FS, c, 'start'));
    }
  }
  /** v0.71: one bearing pointer about (cx, cy), radius r, pointing up (rotated by update): 1 circle (cyan, single line), 2 diamond (white,
   *  double line).  Colours INFERRED (the FCOM drawing is black and white). */
  /** headOnly (v1.89, the arc format): no tail half - the arc shows only the sector above the aircraft, which the removed wedge clip-path
   *  used to cut the tails away for */
  private brgPtr(p: Element, cx: number, cy: number, r: number, k: 1 | 2, headOnly = false): SVGGElement {
    const gg = el('g', {}, p), c = k === 1 ? P.cyan : P.white, i0 = 0.40 * r, sw = 2.5;
    if (k === 1) {
      const yc = cy - 0.68 * r, rc = 10;
      path(gg, `M ${cx} ${cy - r + 6} L ${cx} ${yc - rc} M ${cx} ${yc + rc} L ${cx} ${cy - i0}` + (headOnly ? '' : ` M ${cx} ${cy + i0} L ${cx} ${cy + r - 6}`), { stroke: c, sw });
      el('circle', { cx, cy: yc, r: rc, fill: 'none', stroke: c, 'stroke-width': sw }, gg);
    } else {
      const yd = cy - 0.70 * r, w = 5, dh = 17, dw = 11, yt = cy + 0.80 * r;
      path(gg, `M ${cx} ${cy - r + 6} L ${cx} ${yd - dh} M ${cx - w} ${yd + dh * (1 - w / dw)} L ${cx - w} ${cy - i0} M ${cx + w} ${yd + dh * (1 - w / dw)} L ${cx + w} ${cy - i0}` +
        (headOnly ? '' : ` M ${cx - w} ${cy + i0} L ${cx - w} ${yt} L ${cx + w} ${yt} L ${cx + w} ${cy + i0} M ${cx} ${yt} L ${cx} ${cy + r - 6}`), { stroke: c, sw });
      poly(gg, [[cx, yd - dh], [cx + dw, yd], [cx, yd + dh], [cx - dw, yd]], { stroke: c, sw, fill: 'none' });
    }
    return gg;
  }

  /** v0.72: the preview course pointer about (cx, cy), radius r, pointing up (rotated by update): hollow head + shaft from r - h0 to
   *  sh px from the centre, hollow tail (t0, length tl), hollow deviation bar (b0 above to b1 below the centre, translated by update) -
   *  FCOM p. 7 drawing; dim white. */
  private pvPtr(p: Element, cx: number, cy: number, r: number, h0: number, h1: number, sh: number, b0: number, b1: number, t0: number, tl: number): { g: SVGGElement; cdi: SVGRectElement } {
    const gg = el('g', {}, p), st = { fill: 'none', stroke: P.dim, sw: 2 };
    poly(gg, [[cx, cy - r + h0], [cx - 12, cy - r + h1], [cx - 4, cy - r + h1], [cx - 4, cy - sh], [cx + 4, cy - sh], [cx + 4, cy - r + h1], [cx + 12, cy - r + h1]], st);
    rect(gg, cx - 4, cy + t0, 8, tl, st);
    const cdi = rect(gg, cx - 4, cy - b0, 8, b0 + b1, st) as SVGRectElement;
    return { g: gg, cdi };
  }

  /** v0.24d (the author: 'hitting the FMT changes the rose to an arc and then to an arc with wx radar ... might as well put in the arc'):
   *  FCOM Autoflight p. 20 FMT button: compass rose (power-up) -> compass arc, no weather -> compass arc + weather.  Layout from TMJ 31
   *  Fig. 54 (PFD Arc Mode WX Overlay) and the author's arc artwork: aircraft symbol low in the HSI area, card +-62 deg about it, labels
   *  every 30 deg inside the ticks, long course pointer through the aircraft with the deviation bar, dots across it and a white TO / FROM
   *  triangle on the bar; weather format adds the range ring (half range, '50' = 100 NM - the radar is not modelled yet). */
  private buildArc(): void {
    const g = this.g, a = ARC;
    this.arcG = el('g', {}, g); const ag = this.arcG;
    // v1.89: no wedge clip-path (as the MFD arc): ticks per update within +-a.half (DuKit.cardTicks), labels shown by angle, bug hidden off
    this.aTicks = path(ag, '', { stroke: P.white, sw: 3.5 });
    this.aCard = el('g', {}, ag);
    const brgG = el('g', {}, ag);                                                     // v1.89: bearing pointers (heads only, hidden off the arc)
    for (let k = 0; k < 360; k += 5) {
      const s = Math.sin(k * Math.PI / 180), c = Math.cos(k * Math.PI / 180);
      if (k % 30 === 0) {
        const lbl = k === 0 ? 'N' : k === 90 ? 'E' : k === 180 ? 'S' : k === 270 ? 'W' : String(k / 10);
        const x = a.cx + (a.r - 50) * s, y = a.cy - (a.r - 50) * c;
        const t = T(this.aCard, x, y, lbl, k % 90 === 0 ? FSL : FS, P.white); t.setAttribute('transform', `rotate(${k} ${x.toFixed(1)} ${y.toFixed(1)})`);
        this.aLbl.push({ e: t, k });                                                   // shown only well inside the arc (no half-cut labels)
      }
    }
    // heading bug on the arc (hidden outside it - the off-scale arrows of Fig. 54 are not modelled)
    const bugCl = el('g', {}, ag);                                                    // v1.54: the bug under the track T and the lubber (v1.89: no clip)
    this.aTrkT = path(ag, `M ${a.cx} ${a.cy - a.r - 3} L ${a.cx} ${a.cy - a.r - 19} M ${a.cx - 6} ${a.cy - a.r - 19} L ${a.cx + 6} ${a.cy - a.r - 19}`,
      { stroke: P.white, sw: 2.5 });                                                  // v0.27a track pointer (under the lubber)
    poly(ag, [[a.cx, a.cy - a.r - 2], [a.cx - 12, a.cy - a.r - 21], [a.cx + 12, a.cy - a.r - 21]], { stroke: P.white, sw: 2.5, fill: P.black });   // lubber
    this.aBug = hdgBug(bugCl, a.cx, a.cy - a.r, P.cyan);                          // v1.34 Primus block
    // weather format: range ring at half range with its labels
    this.ringG = el('g', {}, ag);
    { const rr = a.r / 2, e = 85 * Math.PI / 180, xs = rr * Math.sin(e), ys = rr * Math.cos(e);
      path(this.ringG, `M ${(a.cx - xs).toFixed(1)} ${(a.cy - ys).toFixed(1)} A ${rr} ${rr} 0 0 1 ${(a.cx + xs).toFixed(1)} ${(a.cy - ys).toFixed(1)}`, { stroke: P.white, sw: 2 });
      this.ringL = [T(this.ringG, a.cx - xs, a.cy - ys + 18, '50', FSS, P.white), T(this.ringG, a.cx + xs, a.cy - ys + 18, '50', FSS, P.white)]; }
    // radar test pattern (INFERRED Primus test pattern: green / yellow / red / magenta bands across the sector) and the amber WX failure
    // annunciation (TMJ 34 16.8.1 Fig. 79)
    this.wxTest = el('g', {}, ag);
    { const cols = [P.green, P.yellow, P.red, P.magenta], r0 = a.r * 0.25, dr = a.r * 0.15, A2 = 60 * Math.PI / 180;
      cols.forEach((c, k) => {
        const ri = r0 + k * dr, ro = ri + dr * 0.7, pt = (r: number, s: number): string => `${(a.cx + s * r * Math.sin(A2)).toFixed(1)} ${(a.cy - r * Math.cos(A2)).toFixed(1)}`;
        path(this.wxTest, `M ${pt(ri, -1)} A ${ri} ${ri} 0 0 1 ${pt(ri, 1)} L ${pt(ro, 1)} A ${ro} ${ro} 0 0 0 ${pt(ro, -1)} Z`, { fill: c });
      }); }
    this.wxFail = T(ag, a.cx + 150, a.cy - a.r + 30, 'WX', FS, P.amber);
    this.brgA = [this.brgPtr(brgG, a.cx, a.cy, a.r, 1, true), this.brgPtr(brgG, a.cx, a.cy, a.r, 2, true)];   // v0.71 heads within the arc (v1.89: no tails, no clip)
    { const r = this.pvPtr(ag, a.cx, a.cy, a.r, 28, 52, 100, 94, 52, 58, 18); this.pvA = r.g; this.pvACdi = r.cdi; }   // v0.72 preview pointer (under the course pointer)
    // course pointer (rotates about the aircraft): head + shaft, deviation bar with the TO / FROM triangle, tail; dots across
    this.aCrs = el('g', {}, ag);
    for (const dx of [-84, -43, 43, 84]) { el('circle', { cx: a.cx + dx, cy: a.cy, r: 5, fill: 'none', stroke: P.white, 'stroke-width': 2 }, this.aCrs); }
    this.crsFill.push(poly(this.aCrs, [[a.cx, a.cy - a.r + 28], [a.cx - 12, a.cy - a.r + 52], [a.cx - 3, a.cy - a.r + 52], [a.cx - 3, a.cy - 100], [a.cx + 3, a.cy - 100],
      [a.cx + 3, a.cy - a.r + 52], [a.cx + 12, a.cy - a.r + 52]], { fill: P.green }));
    this.crsFill.push(rect(this.aCrs, a.cx - 3, a.cy + 58, 6, 18, { fill: P.green }));
    this.aCdi = el('g', {}, this.aCrs);
    this.crsStroke.push(line(this.aCdi, a.cx, a.cy - 94, a.cx, a.cy + 52, P.green, 6));
    this.aTo = poly(this.aCdi, [[a.cx, a.cy - 58], [a.cx - 9, a.cy - 42], [a.cx + 9, a.cy - 42]], { fill: P.white, stroke: P.black, sw: 1.5 }) as SVGPolygonElement;
    // aircraft symbol (white outline airplane, artwork)
    const hp: [number, number][] = [[0, -30], [3.5, -26], [3.5, -9], [29, 4], [29, 9], [3.5, 3], [3.5, 17], [12, 23], [12, 27], [2, 26], [0, 28]];
    const pts = hp.concat(hp.slice(1, -1).reverse().map(([x, y]) => [-x, y] as [number, number])).map(([x, y]) => [a.cx + x, a.cy + y] as [number, number]);
    poly(ag, pts, { fill: P.black, stroke: P.white, sw: 2.5 });
  }

  private buildFma(): void {
    const g = this.g;
    // v0.30: TMJ AFCS Figs. 30 / 33: 'LOC  HDG | ALT  GS' - lateral right-aligned, vertical left-aligned on the centre line
    // v1.27 (photo: 'LNAV' ends ~12 px left of the centre, 'VPTH' starts ~16 px right, over the coupling arrow's ends): columns CX -36 / +1
    // -> CX -14 / +14 with the bigger FMA font
    // v1.34 (frame: 'LNAV' ink ends at CX - 14, 'VPTH' starts at CX + 16, 'ASEL' at CX + 132 and ~3 px higher; baseline ~7 px above the
    // coupling arrow (was 11); 'AP' centred ~CX - 144, over the ADI's upper left corner - the 328JET video frame has it further right
    // still): condensed, tracked, 4 px lower
    const fy = FMA_Y1 + 4;
    // v1.44 (the author: "I like the thin text"): FMA in D-DIN Condensed regular (FONT_CR), Condensed Bold advances kept
    this.fLatArm = new Tracked(g, CX - 135, fy - 3, FSA, P.white, 'end', TRK_A, 6, FONT_CR);
    this.fLat = new Tracked(g, CX - 14, fy, FSF, P.green, 'end', TRK_F, 6, FONT_CR);
    this.fVert = new Tracked(g, CX + 16, fy, FSF, P.green, 'start', TRK_F, 6, FONT_CR);
    this.fVertArm = new Tracked(g, CX + 132, fy - 3, FSA, P.white, 'start', TRK_A, 10, FONT_CR);
    this.fVertArm2 = new Tracked(g, CX + 132, fy - 3 + Math.round(FSA * 0.95), FSA, P.white, 'start', TRK_A, 10, FONT_CR);
    this.fAp = T(g, CX - 144, FMA_Y2, '', FSAP, P.green);
    // FMS build 3: vertical track alert (spec_H VN-12); aural pass: moved to its TMJ 34 Fig. 86 place (right of the ADI, above the
    // glideslope scale, ~17 deg up) - was INFERRED under the FMA
    this.fVta = T(g, GSX - 18, CY - 118, '', FSA, P.white, 'middle');
    // aural pass: EGPWS annunciation (TMJ 34 17.5, Fig. 86): boxed two-line legend right of the aircraft symbol above the horizon,
    // 'GND PROX' amber, 'PULL UP' red, 'WIND SHEAR' amber (caution) / red (warning); black fill INFERRED (readable on the sky)
    this.gpwsG = el('g', {}, g) as SVGGElement;
    this.gpwsBox = rect(this.gpwsG, CX + 68, CY - 86, 106, 66, { stroke: P.amber, sw: 2.5, fill: P.black });
    this.gpwsT1 = T(this.gpwsG, CX + 121, CY - 59, '', S(0.029), P.amber, 'middle');
    this.gpwsT2 = T(this.gpwsG, CX + 121, CY - 29, '', S(0.029), P.amber, 'middle');
    show(this.gpwsG, false);
    // v0.41: reversion source annunciations (TMJ 31 Fig. 52)
    this.rAtt = T(g, CX - 84, FMA_Y1 + 46, '', FSL, P.amber, 'middle');
    this.rAdc = T(g, CX + 86, FMA_Y1 + 46, '', FSL, P.amber, 'middle');
    this.rHdg = T(g, HSI.cx - 70, HSI.cy - HSI.r - 14, '', FSL, P.amber, 'middle');
    this.rSgG = el('g', {}, g) as SVGGElement;
    rect(this.rSgG, CX - ADI_HW + 6, CY + 18, 24, 76, { stroke: P.amber, sw: 2, fill: P.black });
    T(this.rSgG, CX - ADI_HW + 18, CY + 41, 'S', FS, P.amber, 'middle'); T(this.rSgG, CX - ADI_HW + 18, CY + 64, 'G', FS, P.amber, 'middle');
    this.rSgN = T(this.rSgG, CX - ADI_HW + 18, CY + 87, '', FS, P.amber, 'middle');
    show(this.rSgG, false);
  }

  // ================================================================================================ update
  public update(now: number, flash: boolean): void {
    // v0.41: reversionary control panel - SG reversion draws the selected SG's side; source annunciations
    this.dataSide = revSrc(N(REV.SG), this.side);
    { const sg = revSrc(N(REV.SG), 0), at = revSrc(N(REV.ATT), 0), ad = revSrc(N(REV.ADC), 0);
      setT(this.rAtt, at ? `ATT${at}` : ''); setT(this.rHdg, at ? `HDG${at}` : ''); setT(this.rAdc, ad ? `ADC${ad}` : '');
      show(this.rSgG, sg > 0); setT(this.rSgN, sg ? String(sg) : ''); }
    const i = this.dataSide, dt = this.lastT ? Math.min(0.5, (now - this.lastT) / 1000) : 0; this.lastT = now;
    // v0.47 / v0.48: this side's sensors invalid (failed, unpowered, initializing - SensorPowerLogic)
    const attF = N(`L:DO328_AHRS_VALID_${revSrc(N(REV.ATT), this.side)}`) < 0.5, adcF = N(`L:DO328_ADC_VALID_${revSrc(N(REV.ADC), this.side)}`) < 0.5;
    show(this.fAtt, attF); show(this.fAttFill, attF); show(this.fSpd, adcF); show(this.vbG, !adcF); show(this.fAlt, adcF); show(this.fVs, adcF);
    for (const e of this.idxL) { show(e, !adcF); }
    // ---- attitude
    const pitch = -N('PLANE PITCH DEGREES', 'degree'), roll = -N('PLANE BANK DEGREES', 'degree');
    setA(this.ball, 'transform', `rotate(${(-roll).toFixed(2)} ${CX} ${CY})`);
    setA(this.ballPitch, 'transform', `translate(0 ${(clamp(pitch, -90, 90) * PPD).toFixed(1)})`);
    setA(this.rollPtr, 'transform', `rotate(${(-roll).toFixed(2)} ${CX} ${CY})`);
    let ball = N('TURN COORDINATOR BALL', 'number'); if (Math.abs(ball) > 1.5) { ball /= 127; }
    setA(this.slip, 'transform', `translate(${(clamp(ball, -1, 1) * 22).toFixed(1)} 0)`);
    // ---- FD command (single cue): offset from the aircraft symbol by the pitch / roll error
    const fdOn = N(FMA.FD) > 0.5 && N('AUTOPILOT FLIGHT DIRECTOR ACTIVE:1', 'bool') > 0.5;
    const vert = Math.round(N(FMA.VERT)), lat = Math.round(N(FMA.LAT));
    // traffic + weather build: MFD DISPLAY menu FD (cue shown / removed on this PFD) and SC / CP (single cue / cross pointers)
    const fdShown = fdOn && N(DSP.fdOff(i)) < 0.5, cp = N(DSP.cp(i)) > 0.5;
    show(this.fd, fdShown && !cp && !attF); show(this.cpG, fdShown && cp && !attF); show(this.symSC, !cp); show(this.symCP, cp);   // v0.48a: no FD while the attitude is invalid
    if (fdShown) {
      // v0.29: T/O / GA commands an attitude (8 deg nose up via the 0.1 g ramp, ApLogic L:DO328_FD_GA_PITCH; wings level) - drawn
      // here, also on the ground where the sim's FD is idle
      const fp = VERT_GA(vert) ? N('L:DO328_FD_GA_PITCH') : -N('AUTOPILOT FLIGHT DIRECTOR PITCH', 'degree'), fb = LAT_GA(lat) ? 0 : -N('AUTOPILOT FLIGHT DIRECTOR BANK', 'degree');
      if (!this.fdWas || isNaN(this.fdB) || isNaN(this.fdP)) { this.fdB = fb; this.fdP = fp; }
      else {
        const a = Math.min(1, dt / FD_TAU);
        this.fdB += clamp((fb - this.fdB) * a, -FD_BANK_RATE * dt, FD_BANK_RATE * dt);
        this.fdP += clamp((fp - this.fdP) * a, -FD_PITCH_RATE * dt, FD_PITCH_RATE * dt);
      }
      const dy = clamp((pitch - this.fdP) * PPD, -110, 110), da = clamp(this.fdB - roll, -45, 45);
      setA(this.fd, 'transform', `translate(0 ${dy.toFixed(1)}) rotate(${da.toFixed(2)} ${CX} ${CY})`);
      setA(this.cpH, 'transform', `translate(0 ${dy.toFixed(1)})`); setA(this.cpV, 'transform', `translate(${clamp(da * 2.5, -110, 110).toFixed(1)} 0)`);
    }
    this.fdWas = fdShown;
    // v0.25: localizer / glideslope deviation (127 = 2.5 dots = 75 px, pegged at 2.2 dots)
    // v0.70 (KDAB ILS 7L, 2026-10-14: 'FMS stopped showing magenta vdev and started showing green glideslope'): on the FMS-sourced side
    // the received localizer / glideslope show only once the approach is armed or captured (APP: LOC / GS armed, LOC / GS green) - until
    // then the magenta VNAV deviation stays.  INFERRED (the FMS side shows FMS data); the VOR / LOC-sourced side always shows them.
    const fmsSide = N(`L:DO328_NAVSRC_${i}`) > 0.5, lArm = Math.round(N(FMA.LAT_ARM)), vtArm = Math.round(N(FMA.VERT_ARM));
    const bcM = lArm === 8 || lat === 8;                                   // v1.75 back course armed / captured
    const apprUp = lArm === 4 || lat === 4 || bcM || (vtArm & 2) === 2 || vert === 6;
    const rawOk = !fmsSide || apprUp;
    const hasLoc = rawOk && N(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5, hasGs = rawOk && N(`NAV HAS GLIDE SLOPE:${i}`, 'bool') > 0.5;
    show(this.locPtr, hasLoc); show(this.gsG, hasLoc && hasGs);
    // v1.75: in BC the expanded localizer pointer is reversed so it reads fly-to on the back course (the sim's CDI reverse-senses there
    // as a real receiver does - msfs-sdk APBackCourseDirector; the FGC 'internally reverses the polarity ... of the localizer signals',
    // TMJ AFCS 4.2.7).  INFERRED for the display; the HSI is unchanged (the course pointer on the front course reads correctly).
    if (hasLoc) { setA(this.locPtr, 'transform', `translate(${clamp((bcM ? -1 : 1) * N(`NAV CDI:${i}`, 'number') / 127 * 75, -66, 66).toFixed(1)} 0)`); }
    // v0.26 (the author: 'Glideslope needle appears to be moving opposite of what it should'): the sim's NAV GSI is + with the aircraft ABOVE
    // the glideslope, so the fly-to pointer (the glideslope's position) moves DOWN for + (SVG y down) - v0.25 had the sign reversed
    if (hasLoc && hasGs) { setA(this.gsPtr, 'transform', `translate(0 ${clamp(N(`NAV GSI:${i}`, 'number') / 127 * 75, -66, 66).toFixed(1)})`); }
    // FMS build 3: VNAV vertical deviation (spec_H VN-13 / AF-6, INFERRED: the glideslope scale, magenta pointer, 2 dots = 500 ft) on
    // the FMS-sourced side when no glideslope is shown
    const vdevOn = !(hasLoc && hasGs) && N('L:DO328_FMS_VDEV_ON') > 0.5 && fmsSide;
    if (vdevOn) {
      show(this.gsG, true);
      setA(this.gsPtr, 'transform', `translate(0 ${clamp(N('L:DO328_FMS_VDEV') / 250 * 30, -66, 66).toFixed(1)})`);
    }
    setA(this.gsPtr, 'fill', vdevOn ? P.magenta : P.green);
    // v0.72 glideslope preview (FCOM p. 32: 'When a vertical source is selected, the vertical deviation preview scale is also displayed'):
    // the FMS-sourced side with the preview on and a glideslope received - hollow dim white pointer on the scale (with the VNAV
    // deviation, if any); not once the green glideslope shows (APP armed)
    const pvGs = fmsSide && N(PREV.ON(i)) > 0.5 && !(hasLoc && hasGs) && N(`NAV HAS GLIDE SLOPE:${i}`, 'bool') > 0.5;
    if (pvGs) { show(this.gsG, true); setA(this.gsPv, 'transform', `translate(0 ${clamp(N(`NAV GSI:${i}`, 'number') / 127 * 75, -66, 66).toFixed(1)})`); }
    show(this.gsPv, pvGs); show(this.gsPtr, (hasLoc && hasGs) || vdevOn);
    const apState = Math.round(N(FMA.AP));
    show(this.coupleArrow, fdOn || apState === 1);
    const ra = N('RADIO HEIGHT', 'feet') - RA_ZERO_FT;   // v1.13: 0 at main-gear touchdown (shared/Radalt.ts)
    setT(this.ra, ra < 2500 ? String(Math.max(0, Math.round(ra / (ra < 200 ? 5 : 10)) * (ra < 200 ? 5 : 10))) : '');
    // ---- speed tape
    const ias = Math.max(0, N('AIRSPEED INDICATED', 'knots'));
    if (dt > 0) { const r = (ias - this.ias) / dt; this.iasRate += (r - this.iasRate) * Math.min(1, dt / 1.5); }
    this.ias = ias;
    this.drawSpeed(ias, flash);
    // ---- altitude
    const alt = N(`INDICATED ALTITUDE:${i}`, 'feet');
    if (dt > 0) { const r = (alt - this.alt) / dt; this.altRate += (r - this.altRate) * Math.min(1, dt / 1.5); }
    this.alt = alt;
    this.aaFlashOff = (now % 1000) >= 600;
    this.drawAlt(alt, ra);
    // ---- VSI
    const vs = N('VERTICAL SPEED', 'feet per minute');
    { const ys = this.vsY(vs), xr = VSI.x + VSI.w;                                   // needle: scale line -> frame edge, aimed at the pivot
      setA(this.vsNeedle, 'y2', ys.toFixed(1)); setA(this.vsNeedle, 'y1', (ys + (VSI.cy - ys) * VSI.w / (VSI.pivotX - VSI.x)).toFixed(1)); setA(this.vsNeedle, 'x1', xr); }
    const showVs = Math.abs(vs) >= 200; show(this.vsVal, showVs);
    if (showVs) { setT(this.vsVal, String(Math.round(Math.abs(vs) / 50) * 50)); }
    // TCAS RA bands (L:DO328_TCAS_*, fms/tcas/TcasComputer.ts) + mode annunciation
    { const raOn = N(TC.RA) > 0.5, lo = N(TC.RED_LO), hi = N(TC.RED_HI), gl = N(TC.GRN_LO), gh = N(TC.GRN_HI);
      const band = (e: SVGRectElement, a: number, b: number, on: boolean): void => {
        show(e, on); if (!on) { return; }
        const y0 = this.vsY(Math.max(a, b)), y1 = this.vsY(Math.min(a, b)); setA(e, 'y', y0.toFixed(1)); setA(e, 'height', Math.max(2, y1 - y0).toFixed(1));
      };
      band(this.raLo, -9999, lo, raOn && lo > NO_RED_LO); band(this.raHi, hi, 9999, raOn && hi < NO_RED_HI); band(this.raGrn, gl, gh, raOn && gh > gl);
      const m = Math.round(N(TC.MODE));
      const txt = m === TMODE.NOPWR ? 'TCAS FAIL' : m === TMODE.STBY ? 'TCAS OFF' : m === TMODE.TAONLY ? 'TA ONLY' : m === TMODE.TEST ? 'TCAS TEST' : '';
      setT(this.tcasTxt, txt); setA(this.tcasTxt, 'fill', m === TMODE.NOPWR ? P.amber : P.white); }
    const vsTarget = N('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute');
    // v1.29 (the author's PFD photo, VPTH: 'VN\u21931800' magenta above the VSI): in VASL / VPTH the FMS vertical speed command
    // (L:DO328_FMS_VN_VS) as 'VN' + arrow + value and the VSI bug, magenta; VS mode keeps the cyan 'VS' target
    const vnVs = N('L:DO328_FMS_VN_VS'), vnOn = (vert === 10 || vert === VPTH_CODE) && Math.abs(vnVs) >= 50;
    const tgtOn = vert === 2 || vnOn, tv = vert === 2 ? vsTarget : vnVs, tcol = vert === 2 ? P.cyan : P.magenta;
    show(this.vsBug, tgtOn); show(this.vsTgtG, tgtOn);
    if (tgtOn) {
      setA(this.vsBug, 'transform', `translate(0 ${(this.vsY(tv) - VSI.cy).toFixed(1)})`);
      setT(this.vsTgt, String(Math.abs(Math.round(tv / 100) * 100))); show(this.vsTgtDn, tv < 0); show(this.vsTgtUp, tv >= 0);
      setT(this.vsTgtLbl, vert === 2 ? 'VS' : 'VN');
      for (const e of [this.vsTgtLbl, this.vsTgt, this.vsTgtDn, this.vsTgtUp, this.vsBug]) { setA(e, 'fill', tcol); }
    }
    // ---- HSI (v0.24d: FMT format 0 rose / 1 arc / 2 arc + WX, L:DO328_PFD_FMT_<side> from the DCP FMT button)
    const fmt = Math.round(N(`L:DO328_PFD_FMT_${i}`)), arcOn = fmt >= 1;
    show(this.roseG, !arcOn); show(this.arcG, arcOn); show(this.ringG, fmt === 2);
    show(this.fHdgRose, attF && !arcOn); show(this.fHdgArc, attF && arcOn);
    this.radar(now, fmt === 2);
    if (!attF) { this.hdgHeld = N('PLANE HEADING DEGREES MAGNETIC', 'degree'); }
    const hdg = this.hdgHeld;                                               // v0.48: frozen while the AHRS heading is invalid
    setA(this.card, 'transform', `rotate(${(-hdg).toFixed(2)} ${HSI.cx} ${HSI.cy})`);
    setA(this.rTicks, 'd', cardTicks(HSI.cx, HSI.cy, HSI.r, hdg, HSI_ARC, 18, 10));                     // v1.89: no clip-path
    for (const l of this.rLbl) { show(l.e, Math.abs(wrap180(l.k - hdg)) <= HSI_ARC - 2); }
    // v0.27a track pointer: ground track (magnetic) relative to heading; at taxi speeds the track is noise -> parked under the lubber
    const gs = N('GROUND VELOCITY', 'knots'), drift = gs > 30 ? wrap180(N('GPS GROUND MAGNETIC TRACK', 'degree') - hdg) : 0;
    setA(this.trkT, 'transform', `rotate(${drift.toFixed(2)} ${HSI.cx} ${HSI.cy})`); show(this.trkT, !attF);
    setA(this.aTrkT, 'transform', `rotate(${drift.toFixed(2)} ${ARC.cx} ${ARC.cy})`); show(this.aTrkT, Math.abs(drift) <= ARC.half && !attF);
    const bug = N('AUTOPILOT HEADING LOCK DIR:1', 'degree');
    setA(this.hdgBug, 'transform', `rotate(${wrap180(bug - hdg).toFixed(2)} ${HSI.cx} ${HSI.cy})`); show(this.hdgBug, !attF && Math.abs(wrap180(bug - hdg)) <= HSI_ARC);
    setT(this.hdgVal, pad3(bug));
    // v0.27: nav source - VOR / LOC (NAV i, green) or FMS (L:DO328_NAVSRC_<i> = 1 from the DCP FMS button, magenta: desired track,
    // cross-track deviation with 2.5 dots = the FMS full-scale (5 NM enroute, 1 NM terminal, 0.3 NM approach), TO waypoint + distance)
    const fms = N(`L:DO328_NAVSRC_${i}`) > 0.5, fmsOk = fms && N('L:DO328_FMS_VALID') > 0.5;
    const crs = fms ? N('L:DO328_FMS_DTK') : N(`NAV OBS:${i}`, 'degree');
    // v0.48a (the author: 'I don't believe the CDI needles will show up during the alignment process'): heading invalid -> course
    // pointer, CDI bar and TO / FROM removed, the deviation dots stay (level); also the heading bug and the track pointer
    setA(this.crsG, 'transform', attF ? '' : `rotate(${wrap180(crs - hdg).toFixed(2)} ${HSI.cx} ${HSI.cy})`);
    for (const e of this.crsFill) { if (e !== this.toFrom) { show(e, !attF); } }
    setT(this.crsVal, fms && !fmsOk ? '---' : pad3(crs)); setT(this.crsLbl, fms ? 'DTK' : 'CRS');
    const col = fms ? P.magenta : P.green;
    if (col !== this.crsCol) {
      this.crsCol = col; for (const e of this.crsFill) { setA(e, 'fill', col); } for (const e of this.crsStroke) { setA(e, 'stroke', col); }
      // v0.85 (the author's 328 video frames 2026-10-19: the ground-track 'T' is magenta with FMS selected on the PFD and the MFD): HSI + arc
      setA(this.trkT, 'stroke', fms ? P.magenta : P.white); setA(this.aTrkT, 'stroke', fms ? P.magenta : P.white);
      setA(this.crsLbl, 'fill', col); setA(this.crsVal, 'fill', col); setA(this.dmeU, 'fill', col); setA(this.navId, 'fill', col);
    }
    const hasNav = fms ? fmsOk : N(`NAV HAS NAV:${i}`, 'bool') > 0.5, loc = !fms && N(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5;
    const fsd = Math.max(0.1, N('L:DO328_FMS_FSD') || 5);
    const cdiN = fms ? -N('L:DO328_FMS_XTK') / fsd * 127 : N(`NAV CDI:${i}`, 'number');   // -127 .. 127 (full scale = 2.5 dots)
    setA(this.cdi, 'transform', `translate(${hasNav ? (clamp(cdiN / 127, -1, 1) * 75).toFixed(1) : '0'} 0)`);
    show(this.cdi, hasNav && !attF);
    const tf = fms ? (fmsOk ? 1 : 0) : Math.round(N(`NAV TOFROM:${i}`, 'enum'));   // 0 off, 1 to, 2 from
    show(this.toFrom, hasNav && !loc && tf > 0 && !attF);
    setA(this.toFrom, 'transform', tf === 2 ? `rotate(180 ${HSI.cx + 34} ${HSI.cy - 31})` : '');
    if (fms) {
      setT(this.navSrc, 'FMS'); setA(this.navSrc, 'fill', fmsOk ? P.magenta : P.red);
      const id = unpackIdent(N('L:DO328_FMS_TO_ID')), d = N('L:DO328_FMS_TO_DIST');
      setT(this.wpt, ''); setT(this.navId, fmsOk ? id : '');        // v1.29 (photo 'FMS / LOC1 ... 16.7NM / ENUGA'): ident below the distance
      const ok = fmsOk && !!id; setT(this.dme, ok ? `${d < 100 ? d.toFixed(1) : Math.round(d)}` : '--.-'); setA(this.dme, 'fill', ok ? col : P.amber);
    } else {
      setT(this.navSrc, `${loc ? 'LOC' : 'VOR'}${i}`); setA(this.navSrc, 'fill', hasNav ? P.green : P.red); setT(this.wpt, '');
      const hasDme = N(`NAV HAS DME:${i}`, 'bool') > 0.5;
      const dd = N(`NAV DME:${i}`, 'nautical miles');
      setT(this.dme, hasDme ? (dd < 100 ? dd.toFixed(1) : String(Math.round(dd))) : '--.-'); setA(this.dme, 'fill', hasDme ? col : P.amber);
      const idv = SimVar.GetSimVarValue(`NAV IDENT:${i}`, 'string') as unknown;
      setT(this.navId, hasNav && typeof idv === 'string' ? idv : '');
    }
    // v0.72 preview - 'ghost needles' (FCOM Autoflight p. 32; p. 7 drawing): with the FMS as the source and V/L pushed, the onside VOR /
    // LOC course (the CRS knob, NAV OBS) as a hollow dim white pointer with its deviation bar once a station is received; the preview
    // source (VOR1 / LOC1) below the NAV source; the distance readout shows the preview station (DME, ident); the CRS knob turned: the
    // DTK readout shows the preview course for 15 s.  The FMS course pointer, deviation and TO waypoint stay on the MFD.
    { const pv = fms && N(PREV.ON(i)) > 0.5, pvNav = pv && N(`NAV HAS NAV:${i}`, 'bool') > 0.5, pvLoc = N(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5;
      const obs = N(`NAV OBS:${i}`, 'degree');
      if (isFinite(this.pvObs) && Math.abs(wrap180(obs - this.pvObs)) > 0.5) { this.pvObsT = now; }
      this.pvObs = obs;
      show(this.pvR, pv && !attF && !arcOn); show(this.pvA, pv && !attF && arcOn);
      if (pv) {
        const rel = wrap180(obs - hdg).toFixed(2), dv = clamp(N(`NAV CDI:${i}`, 'number') / 127, -1, 1);
        setA(this.pvR, 'transform', `rotate(${rel} ${HSI.cx} ${HSI.cy})`); setA(this.pvA, 'transform', `rotate(${rel} ${ARC.cx} ${ARC.cy})`);
        show(this.pvRCdi, pvNav); show(this.pvACdi, pvNav);
        setA(this.pvRCdi, 'transform', `translate(${(dv * 75).toFixed(1)} 0)`); setA(this.pvACdi, 'transform', `translate(${(dv * 105).toFixed(1)} 0)`);
        // v1.29 (the author's photo: 'FMS / LOC1' with '16.7NM / ENUGA' - the FMS waypoint stays until the preview station is received)
        if (pvNav) {
          const hasDme = N(`NAV HAS DME:${i}`, 'bool') > 0.5, dd = N(`NAV DME:${i}`, 'nautical miles');
          setT(this.wpt, ''); setT(this.dme, hasDme ? (dd < 100 ? dd.toFixed(1) : String(Math.round(dd))) : '--.-'); setA(this.dme, 'fill', hasDme ? P.dim : P.amber);
          const idv = SimVar.GetSimVarValue(`NAV IDENT:${i}`, 'string') as unknown; setT(this.navId, typeof idv === 'string' ? idv : '');
        }
      }
      setT(this.pvSrc, pv ? `${pvLoc ? 'LOC' : 'VOR'}${i}` : '');
      setA(this.dmeU, 'fill', pv && pvNav ? P.dim : col); setA(this.navId, 'fill', pv && pvNav ? P.dim : col);
      const crsPv = pv && now - this.pvObsT < 15000;
      if (crsPv) { setT(this.crsLbl, 'CRS'); setT(this.crsVal, pad3(obs)); }
      setA(this.crsLbl, 'fill', crsPv ? P.dim : col); setA(this.crsVal, 'fill', crsPv ? P.dim : col); }
    // v0.71 bearing pointers: source per DCP side (BRG), relative bearing to the station / TO waypoint; removed while the source has
    // no bearing (VOR: no signal or a localizer, ADF: no signal, FMS: invalid) or the heading is invalid - the annunciator stays
    for (const k of [1, 2] as const) {
      const src = Math.round(N(BRG.SRC(k, i))) % BRG.N, n = k;           // circle: VOR 1 / ADF 1, diamond: VOR 2 / ADF 2
      let rel: number | null = null, lbl = '';
      if (src === BRG.VOR) {
        lbl = `VOR${n}`;
        if (N(`NAV HAS NAV:${n}`, 'bool') > 0.5 && N(`NAV HAS LOCALIZER:${n}`, 'bool') < 0.5) { rel = wrap180(N(`NAV RADIAL:${n}`, 'degree') + 180 - hdg); }
      } else if (src === BRG.ADF) {
        lbl = `ADF${n}`;
        if (N(`ADF SIGNAL:${n}`, 'number') > 0 && N(`ADF ACTIVE FREQUENCY:${n}`, 'KHz') >= 100) { rel = wrap180(N(`ADF RADIAL:${n}`, 'degree')); }
      } else if (src === BRG.FMS) {
        lbl = 'FMS';
        if (N('L:DO328_FMS_VALID') > 0.5 && N('L:DO328_FMS_TO_ID') > 0) { rel = wrap180(N('L:DO328_FMS_TO_BRG') - hdg); }
      }
      setT(this.brgLbl[k - 1], lbl); show(this.brgSym[k - 1], src !== BRG.OFF);
      const on = rel !== null && !attF;
      show(this.brgR[k - 1], on && !arcOn); show(this.brgA[k - 1], on && arcOn && Math.abs(rel as number) <= ARC.half);   // v1.89: off the arc = hidden (was clipped)
      if (on) {
        setA(this.brgR[k - 1], 'transform', `rotate(${(rel as number).toFixed(1)} ${HSI.cx} ${HSI.cy})`);
        setA(this.brgA[k - 1], 'transform', `rotate(${(rel as number).toFixed(1)} ${ARC.cx} ${ARC.cy})`);
      }
    }
    if (arcOn) {
      const A = ARC;
      setA(this.aCard, 'transform', `rotate(${(-hdg).toFixed(2)} ${A.cx} ${A.cy})`);
      setA(this.aTicks, 'd', cardTicks(A.cx, A.cy, A.r, hdg, A.half, 26, 16));                     // v1.89: no clip-path
      for (const l of this.aLbl) { show(l.e, Math.abs(wrap180(l.k - hdg)) <= A.half - 6); }
      const db = wrap180(bug - hdg); setA(this.aBug, 'transform', `rotate(${db.toFixed(2)} ${A.cx} ${A.cy})`); show(this.aBug, Math.abs(db) <= A.half && !attF);
      show(this.aCrs, !attF);
      setA(this.aCrs, 'transform', `rotate(${wrap180(crs - hdg).toFixed(2)} ${A.cx} ${A.cy})`);
      setA(this.aCdi, 'transform', `translate(${hasNav ? (clamp(cdiN / 127, -1, 1) * 105).toFixed(1) : '0'} 0)`);
      show(this.aCdi, hasNav); show(this.aTo, hasNav && !loc && tf > 0);
      setA(this.aTo, 'transform', tf === 2 ? `rotate(180 ${A.cx} ${A.cy - 50})` : '');
    }
    // ---- FMA
    const latArm = Math.round(N(FMA.LAT_ARM)), vArm = Math.round(N(FMA.VERT_ARM));
    const gaBoth = LAT_GA(lat) && VERT_GA(vert);                    // v0.30: both axes in T/O / GA -> 'GA' in the vertical slot only (Fig. 36)
    this.fLat.set(gaBoth || (N(FMA.LAT_FL) > 0.5 && !flash) ? '' : (LAT_TXT[lat] || '')); this.fVert.set(VERT_TXT[vert] || '');   // capture flash 5 s
    this.fLatArm.set(latArm ? (LAT_TXT[latArm] || '') : '');
    // v0.65 (the author, route test 2026-10-13: FMA read 'VFLCHVPTH VASL' running into the altitude preselect): the armed field starts
    // after the active vertical mode, and two armed modes that do not fit before the altitude tape stack in two lines
    // v1.34: widths from the condensed font's advances + tracking (was 0.58 em a character)
    { const act = VERT_TXT[vert] || '', arm = vertArmText(vArm);
      const x = Math.max(CX + 132, CX + 16 + this.fVert.width(act) + 14), room = ALT.x0 - 12 - x, words = arm.split(' ');
      const two = words.length > 1 && this.fVertArm.width(arm) > room;
      const lines = two ? words : [arm];
      const fit = Math.min(...lines.map(t => t ? (room - TRK_A * (t.length - 1)) / advC(t, 1) : FSA)), fs = Math.max(FSA * 0.7, Math.min(FSA, fit));
      this.fVertArm.set(lines[0] || '', x, fs); this.fVertArm2.set(two ? lines[1] : '', x, fs); }
    setT(this.fVta, N('L:DO328_FMS_VTA') > 0.5 ? 'VTA' : '');
    // aural pass: EGPWS box - flashes 1.0 s on / 0.5 s off for 5 s, then steady (TMJ 34 17.5.2)
    { const ann = Math.round(N('L:DO328_GPWS_ANN'));
      if (ann !== this.gpwsAnn) { this.gpwsAnn = ann; this.gpwsOn = now; }
      const t = now - this.gpwsOn, lit = ann > 0 && (t >= 5000 || (t % 1500) < 1000);
      show(this.gpwsG, lit);
      if (ann > 0) {
        const L = ann === 2 ? ['PULL', 'UP'] : ann === 1 ? ['GND', 'PROX'] : ['WIND', 'SHEAR'], col = ann === 1 || ann === 3 ? P.amber : P.red;
        setT(this.gpwsT1, L[0]); setT(this.gpwsT2, L[1]);
        setA(this.gpwsT1, 'fill', col); setA(this.gpwsT2, 'fill', col); setA(this.gpwsBox, 'stroke', col);
      } }
    setT(this.fAp, apState === 3 ? 'TCS' : apState === 1 || (apState === 2 && flash) ? 'AP' : '');   // v0.36: 'TCS annunciation replaces AP' (green INFERRED)
    setA(this.fAp, 'fill', apState === 2 ? P.red : P.green);
  }

  /** traffic + weather build: arc + WX format (FCOM FMT button; TMJ 31 Fig. 54) - the on-side weather radar (its MFD's RADAR menu
   *  mode, gain and sector) at the on-side MFD range (radar ranges up to 300 NM; INFERRED), half-range ring labelled; amber WX when
   *  the radar fails (TMJ 34 16.8.1) */
  private radar(now: number, wxFmt: boolean): void {
    const i = this.dataSide, o = 3 - i, A = ARC;
    const st = wxState(Math.round(N(WX.mode(i))), Math.round(N(WX.mode(o))), N('SIM ON GROUND', 'bool') > 0.5, N(WX.PWR) > 0.5, N(WX.WARM) > 0.5);
    const rng = Math.min(WX_MAX_RANGE, MFD_RANGES[Math.max(0, Math.min(MFD_RANGES.length - 1, Math.round(N(`L:DO328_MFD${i}_RNG`))))] || 100);
    if (wxFmt) { const h = String(rng / 2); setT(this.ringL[0], h); setT(this.ringL[1], h); }
    show(this.wxTest, wxFmt && st === 'TEST'); show(this.wxFail, wxFmt && st === 'FAIL');
    const pic = wxFmt && (st === 'WX' || st === 'GMAP') ? st : 'OFF';
    const sect = N(WX.sect(i)) > 0.5 ? 60 : 120;
    // ground map: the terrain is masked outside the sector (the sim draws the weather only in its cone)
    if (pic === 'GMAP') {
      const r = A.r + 2, h = sect / 2 * Math.PI / 180;
      setA(this.wxMask, 'd', `M ${A.cx - r} ${A.cy - r} L ${A.cx + r} ${A.cy - r} L ${A.cx + r} ${A.cy + r} L ${A.cx - r} ${A.cy + r} Z ` +
        `M ${A.cx} ${A.cy} L ${(A.cx - r * Math.sin(h)).toFixed(1)} ${(A.cy - r * Math.cos(h)).toFixed(1)} A ${r} ${r} 0 0 1 ${(A.cx + r * Math.sin(h)).toFixed(1)} ${(A.cy - r * Math.cos(h)).toFixed(1)} Z`);
    } else { setA(this.wxMask, 'd', ''); }
    if (this.wx) {
      this.wx.update(now, { pic, cx: A.cx, cy: A.cy, r: A.r, rangeNm: rng, lat: N('PLANE LATITUDE', 'degree latitude'), lon: N('PLANE LONGITUDE', 'degree longitude'),
        hdgTrue: N('PLANE HEADING DEGREES TRUE', 'degree'), sectorDeg: sect, gain: Math.round(N(WX.gain(i))), gearDown: N('GEAR HANDLE POSITION', 'bool') > 0.5, terrAlert: 0, tilt: N(WX.tilt(i)) });
    }
  }

  private drawSpeed(ias: number, flash: boolean): void {
    const s = SPD, v = Math.max(ias, 30);
    // ticks every 10 kt, labels every 10 kt (photo), window +-52 kt
    // v1.34 (UHQ: 40 / 50 / 60; 328JET video: 180 / 190 / 200 / 240; OY-NCJ: 220 / 260): labels every 10 kt below 200 kt, every 20 kt from
    // 200 kt; ticks every 10 kt only (no 5-kt ticks in any frame); window +-39 kt at 5.2 px/kt
    const base = Math.floor((v - 45) / 10) * 10;
    let d = '';
    for (let k = 0; k < 14; k++) {
      const kt = base + k * 10, y = CY - (kt - v) * s.ppk, lb = this.spdLabels[k];
      if (kt < 30) { setT(lb.e, ''); continue; }
      d += `M ${s.x1} ${y.toFixed(1)} L ${s.x1 - 12} ${y.toFixed(1)} `;
      setT(lb.e, kt < 200 || kt % 20 === 0 ? String(kt) : ''); setA(lb.e, 'y', (y + 1).toFixed(1));
    }
    setA(this.spdTicks, 'd', d);
    // v0.30: tens + hundreds big, the units roll (digit j at CY + (frac - j) x 26 px)
    if (ias < 30) { setT(this.spdVal, '---'); for (const e of this.spdDrum) { setT(e, ''); } for (const c of this.spdCol) { rollCol(c, '', '', 0); } }
    else {
      const tens = Math.floor(ias / 10), u = ias - tens * 10, base = Math.floor(u), frac = u - base;
      setT(this.spdVal, '');
      const t1 = tens % 10, h = Math.floor(tens / 10), r1 = base === 9 ? frac : 0, r2 = t1 === 9 ? r1 : 0;
      rollCol(this.spdCol[0], String(t1), String((t1 + 1) % 10), r1);
      rollCol(this.spdCol[1], h > 0 ? String(h % 10) : '', String((h + 1) % 10), r2);
      // v1.34: drum digits at the big-digit size, 36 px apart (was 26)
      for (let k = 0; k < 5; k++) { const j = k - 2; setT(this.spdDrum[k], String(((base + j) % 10 + 10) % 10)); setA(this.spdDrum[k], 'y', (CY + 1 + (frac - j) * 36).toFixed(1)); }
    }
    // VMO (placard: 270 KIAS to FL080, 300 KIAS above FL100, MMO 0.66) - red bar above it
    const alt = this.alt, vmoK = alt < 8000 ? 270 : alt > 10000 ? 300 : 270 + (alt - 8000) / 2000 * 30;
    const mach = N('AIRSPEED MACH', 'mach'), mmoK = mach > 0.1 ? ias * 0.66 / mach : 999, vmo = Math.min(vmoK, mmoK);
    const yv = CY - (vmo - v) * s.ppk;
    setA(this.vmo, 'd', yv > s.y0 ? `M ${s.x1 - 5} ${s.y0} L ${s.x1 - 5} ${Math.min(yv, s.y1).toFixed(1)}` : '');
    // v0.29 low speed awareness (QRH: red band, per side; TMJ Nav: 'Low speed awareness Stick Shaker speed'): solid red from the
    // shaker speed down, in flight only (SpsLogic VSW_<side>, 0 = none)
    const vsw = N(`L:DO328_SPS_VSW_${this.dataSide}`), yl = CY - (vsw - v) * s.ppk;
    setA(this.lsb, 'd', vsw > 0 && yl < s.y1 ? `M ${s.x1 - 5} ${Math.max(yl, s.y0).toFixed(1)} L ${s.x1 - 5} ${s.y1}` : '');
    // trend vector (10 s)
    // v1.99R (the author 2026-11-24, on the runway: "the airspeed trend vector moves on the ground with wind gusts"): no trend while the
    //   speed is below the 30-kt bottom of the tape (readout dashes) - INFERRED, the PFD pages in hand do not give the cut-off
    const tr = clamp(this.iasRate * 10, -60, 60);
    show(this.trend, ias >= 30 && Math.abs(tr) > 2); setA(this.trend, 'y2', (CY - tr * s.ppk).toFixed(1));
    // selected speed (IAS knob) and its bug; amber dashes until the knob has been turned (FCOM)
    // FMS build 3: in VFLCH the FMS speed reference (magenta, AF-6 'the FMS speed bug reference on the coupled-side PFD')
    // v0.85b (the author 2026-10-19 in the descent, VPTH: 'not showing VNAV speed bug' - the FMS box showed 280, the PFD the knob's 270): in
    // every VNAV vertical mode (VFLCH / VASL / VALT / VPTH) the bug and the readout show the FMS speed target, not only in VFLCH
    const vm = Math.round(N(FMA.VERT)), fmsV = N('L:DO328_FMS_SPD');
    const fmsSpd = vm >= VFLCH_CODE && vm <= VPTH_CODE && fmsV > 0;
    // v0.85 (the author 2026-10-19: 'I believe the VNAV speed bug is cyan'; OY-NCJ photo): the FMS speed target (VFLCH) moves the bug and the
    // readout in cyan, as a pilot-set speed (was magenta)
    // v0.85b (the author 2026-10-19: 'I actually believe VNAV speed bug should be magenta not cyan. The normal bug is cyan'): FMS speed target
    // magenta, the pilot's IAS knob cyan, amber dashes until the knob has been set
    // v0.90 (option A): the knob bug and readout stay cyan at the knob speed in every mode (amber dashes until set); in VNAV the FMS
    // target adds its own magenta bug and readout (was: the FMS target replaced the knob speed)
    const set = N(FMA.IAS_SET) > 0.5, sel = N('AUTOPILOT AIRSPEED HOLD VAR', 'knots');
    const bugY = (k: number): string => `translate(0 ${clamp(-(k - v) * s.ppk, s.y0 - CY, s.y1 - CY).toFixed(1)})`;   // v1.26: parks at the tape end
    setT(this.spdSel, set ? String(Math.round(sel)) : '- - -'); setA(this.spdSel, 'fill', set ? P.cyan : P.amber);
    show(this.spdBug, set); if (set) { setA(this.spdBug, 'transform', bugY(sel)); }
    // v1.25 (the author 2026-10-25, OY-NCJ PFD frames: 'When vnav is engaged it'll show the hollow magenta bug with whatever speed is
    // programmed. But it's up to the pilot to match it with the normal cyan bug'): the FMS speed is advisory - the hollow magenta bug
    // only; the frames show no magenta readout (v0.90's readout above the knob readout is off).  The autopilot flies the cyan bug.
    show(this.fmsSel, false); show(this.fmsBug, fmsSpd);
    if (fmsSpd) { setA(this.fmsBug, 'transform', bugY(fmsV)); }
    // V-speed bugs (EICAS REF DATA); 'VSPD' amber until V1 is set; Mach above 0.40.  v0.55 (INFERRED): take-off set 1 / R / 2 / S on the
    // ground, 2 / S after lift-off until 200 kt or flaps 20+; approach set RF / AP in the air after that (or with flaps 20+)
    const v1 = N('L:DO328_REF_V1'), gnd = N('SIM ON GROUND', 'bool') > 0.5, flapIdx = Math.round(N('FLAPS HANDLE INDEX', 'number'));
    if (gnd) { this.toDone = false; } else if (v > 200 || flapIdx >= 2) { this.toDone = true; }
    // v0.85: labels at least 22 px apart (V1 / VR a few knots apart overlapped at the numeral size) - the lower speed's label stays, the
    // next one up moves up; the bug itself stays at its speed (INFERRED declutter)
    const on_: { b: { g: SVGGElement; key: string }; y: number }[] = [];
    for (const b of this.vBugs) {
      const k = b.key, appr = k === 'VFLO' || k === 'VAPP';
      const show_ = appr ? !gnd && this.toDone : gnd || (!this.toDone && (k === 'V2' || k === 'VSEC'));
      const vb = N(`L:DO328_REF_${k}`), on = vb > 0 && show_;
      show(b.g, on); if (on) { const y = CY - (vb - v) * s.ppk; setA(b.g, 'transform', `translate(0 ${y.toFixed(1)})`); on_.push({ b, y }); }
    }
    on_.sort((a, b) => b.y - a.y);
    let ly = Infinity;
    for (const o of on_) { const yl = Math.min(o.y, ly - 22); setA(o.b.g.childNodes[1] as Element, 'transform', `translate(0 ${(yl - o.y).toFixed(1)})`); ly = yl; }
    show(this.vspd, v1 <= 0 && mach < 0.4);
    setT(this.mach, mach >= 0.4 ? `${mach.toFixed(2)}M` : '');
    void flash;
  }

  private drawAlt(alt: number, ra: number): void {
    const a = ALT;
    // ticks every 100 ft, labels every 200 ft, window +-560 ft
    // v1.34: all ticks one length (12 px; every frame); labels every 500 ft at and above 10,000 ft (OY-NCJ frame at 29,900 ft, 328JET video
    // at 27,000 ft), every 200 ft below (UHQ frame on the ground) - the 10,000 ft switch-over is INFERRED
    const step = Math.abs(alt) >= 10000 ? 500 : 200, base = Math.floor((alt - 600) / 100) * 100;
    let d = '', n = 0;
    for (let k = 0; k < 13; k++) {
      const ft = base + k * 100, y = CY - (ft - alt) * a.ppf;
      d += `M ${a.x0} ${y.toFixed(1)} L ${a.x0 + 12} ${y.toFixed(1)} `;
      if (ft % step === 0 && n < this.altLabels.length) { const lb = this.altLabels[n++]; setT(lb.e, String(Math.abs(ft))); setA(lb.e, 'y', (y + 1).toFixed(1)); }
    }
    for (; n < this.altLabels.length; n++) { setT(this.altLabels[n].e, ''); }
    setA(this.altTicks, 'd', d);
    // ground band (brown) below the radio-altitude ground level when low
    const gy = ra < 1500 ? CY + ra * a.ppf : a.y1 + 10;
    setA(this.gndBand, 'y', Math.min(gy, a.y1 + 10).toFixed(1)); setA(this.gndBand, 'height', Math.max(0, a.y1 - gy).toFixed(1));
    // readout: thousands + hundreds big, tens rolling in 20-ft steps
    const neg = alt < 0, aa = Math.abs(alt), hund = Math.floor(aa / 100);
    show(this.altHatch, !neg && aa < 10000);                         // v0.30: cross-hatched ten-thousands digit below 10,000 ft
    const rem = aa - hund * 100, base20 = Math.floor(rem / 20) * 20, frac = (rem - base20) / 20;
    if (neg) {                                                       // below sea level: static digits as before
      setT(this.altBig, '-' + (hund >= 10 ? `${Math.floor(hund / 10)}${hund % 10}` : String(hund % 10)));
      for (const c of this.altCol) { rollCol(c, '', '', 0); }
    } else {
      // v0.65 odometer: the hundreds roll through the last 20 ft step, the thousands with them at x9xx, the ten-thousands at x99xx
      setT(this.altBig, '');
      const h0 = hund % 10, th = Math.floor(hund / 10), t0 = th % 10, tt = Math.floor(th / 10);
      const r0 = base20 === 80 ? frac : 0, r1 = h0 === 9 ? r0 : 0, r2 = t0 === 9 ? r1 : 0;
      rollCol(this.altCol[0], String(h0), String((h0 + 1) % 10), r0);
      rollCol(this.altCol[1], th > 0 ? String(t0) : '', String((t0 + 1) % 10), r1);
      rollCol(this.altCol[2], tt > 0 ? String(tt % 10) : '', String((tt + 1) % 10), r2);
      setA(this.altHatch, 'transform', tt === 0 && r2 > 0 ? `translate(0 ${(r2 * 38).toFixed(1)})` : '');   // v1.32: rolls out with the '1'
    }
    for (let k = 0; k < 5; k++) {
      const v = base20 + (k - 2) * 20, y = CY + (frac - (k - 2)) * 24;
      setT(this.altSmall[k], String(((v % 100) + 100) % 100).padStart(2, '0')); setA(this.altSmall[k], 'y', (y + 1).toFixed(1));
    }
    // trend (6 s), selected altitude + bug, baro, MDA / DH
    const tr = clamp(this.altRate * 6, -560, 560);
    show(this.altTrend, Math.abs(tr) > 20); setA(this.altTrend, 'y2', (CY - tr * a.ppf).toFixed(1));
    const set = N(FMA.ALT_SET) > 0.5, sel = N('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet');
    // v1.26: no box round the selected altitude (all of the author's PFD frames)
    setT(this.altSel, set ? String(Math.round(sel)) : '- - - - -'); setA(this.altSel, 'fill', set ? P.cyan : P.amber); show(this.altSelBox, false);
    // aural pass: FWC altitude alert (AuralLogic, INFERRED Primus display): approaching - the preselect flashes 5 s; deviation - amber, flashing
    { const aa = Math.round(N('L:DO328_ALT_ALERT'));
      if (set && aa > 0) {
        const col = aa === 2 ? P.amber : P.cyan, off = this.aaFlashOff;
        setA(this.altSel, 'fill', col); setA(this.altSelBox, 'stroke', col);
        show(this.altSel, !off);
      } else { setA(this.altSelBox, 'stroke', P.cyan); show(this.altSel, true); } }
    show(this.selHatch, set && sel < 9999.5);
    if (set) {
      const y = clamp(CY - (sel - alt) * a.ppf, a.y0, a.y1);
      setA(this.altBug, 'd', `M ${a.x0 - 1} ${y.toFixed(1)} L ${a.x0 - 18} ${(y - 10).toFixed(1)} L ${a.x0 - 18} ${(y + 10).toFixed(1)} Z`);
    } else { setA(this.altBug, 'd', ''); }
    const hpa = N(FMA.BARO_HPA + this.dataSide) > 0.5;
    const std = N(`L:DO328_BARO_STD_${this.dataSide}`) > 0.5 || N(`KOHLSMAN SETTING STD:${this.dataSide}`, 'bool') > 0.5;
    const mb = N(`KOHLSMAN SETTING MB:${this.dataSide}`, 'millibars'), inhg = N(`KOHLSMAN SETTING HG:${this.dataSide}`, 'inches of mercury');
    // v1.34 (OY-NCJ + video frames '1013', UHQ frame '29.92'): the setting without a unit
    setT(this.baro, std ? 'STD' : hpa ? String(Math.round(mb)) : inhg.toFixed(2));
    const dh = N(FMA.DH + this.dataSide);
    const mdaL = N(`L:DO328_MDA_${this.dataSide}`) > 0.5;
    setT(this.dhLbl, mdaL ? 'MDA' : 'DH');
    // v1.34 (OY-NCJ frame '570 MDA', one space): the value 8 px before the label (D-DIN Bold 'MDA' 1.938 em, 'DH' 1.209 em; was fixed 66 px)
    setA(this.dhVal, 'x', (ALT.x0 - 8 - monoW(mdaL ? 'MDA' : 'DH', FSNS) - 8).toFixed(1));
    setT(this.dhVal, dh > 0 ? String(Math.round(dh)) : '-----'); setA(this.dhVal, 'fill', dh > 0 ? P.cyan : P.amber);
  }
}

export const PFD_W = W, PFD_H = H, PFD_C = C;
