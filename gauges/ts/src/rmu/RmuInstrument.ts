/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET - Honeywell RM-855 radio management units on the centre pedestal (RMU pass v0.24, 2026-10-07).  the author: "Go ahead and pick
// up the RMU now".  Sources: PRIMUS II pilot's guide A28-1146-121 ch. 3 (figs 3-1..3-7: main tuning page, page menu, memory pages,
// dimming insert), ch. 4 (COM: active / preset, TEMP-x / MEMORY-x, memory editing / appending, direct tuning by push-and-hold), ch. 5
// (NAV, same as COM), ch. 6 (DME hold: 'H' in the split NAV window), ch. 7 (ATC: code line key, mode line key toggles STANDBY <-> last
// mode, modes STANDBY / ATC ON / ATC ALT / TA ONLY / TA/RA, reply light = empty green box / filled yellow box, ID 18 s, STO / recall,
// SYS TEST -> SYS PASS; TCAS DSPY window NORMAL / ABOVE / BELOW), ch. 8 (ADF 100-1799.5 kHz, modes ANT / ADF /
// BFO / VOICE, one stored frequency); FCOM Communications (six windows COM NAV ATC ADF TCAS MLS; RMU 1 = LH systems, RMU 2 = RH; power
// RMU 1 = DC BUS 1 + ESS backup, RMU 2 = DC BUS 2 + ESS; photocell + DIM).
// Sim mapping: COM n = the sim's COM n active / standby (preset), NAV n likewise, ADF n = ADF n active, ATC = transponder 1 (the 1/2 key
// in the ATC window only switches the displayed active transponder 1 / 2 - the sim has one), TCAS display range / band = L:vars for
// later displays (MLS removed in v0.28: not in the sim), DME hold = annunciation + held channel only (the sim
// DME always follows its NAV).  Cross-side (1/2 elsewhere): this RMU tunes the other side's radios, legends magenta.
// Inputs (make_cfg.py rmu_components, model nodes build_pedestal.py v3.4): key presses = counters L:DO328_RMU<n>_N_<key> (left click),
// push-and-hold = right click on the key (counter L:DO328_RMU<n>_H_<key>: COM / NAV preset key = direct tuning on / off, ATC code / ADF
// frequency key = recall the stored code / frequency, TST = test), TUNE knobs = detent counters L:DO328_RMU<n>_K_O / _K_I.
// INFERRED: knob steps (COM 1 MHz / 25 kHz, NAV 1 MHz / 50 kHz, ADF 10 / 0.5 kHz, ATC outer = left two digits / inner = right two),
// 2 s power-up blank, reply-light rhythm, test durations, layout scaled from fig. 3-1 to the 70 x 81 mm display.
// v0.24a (the author: 'tuning something and changing it can cause it to disappear, the frequency swap for com 1 doesn't work most of the
// time'): the transfer keys use the sim's own swap events (COM_STBY / COM2 / NAV1 / NAV2 _RADIO_SWAP - one event instead of two
// SET_HZ writes); scrolling the memory label no longer replaces the preset when there is nothing to scroll to (no memories: it used
// to load 118.000), and the TEMP slot shows the unsaved preset that was there when the cursor went to the label (INFERRED - the guide
// shows 118.00 there for appending; 118.00 is still used when there was no unsaved preset).  Debug ring window.__rmuDiag (K events
// sent + every change of the sim's COM / NAV frequencies, read from the Coherent debugger).
// v0.28 (the author: 'MSFS doesn't simulate the MLS system. We can go ahead and remove that completely. There will just be a blank box where
// it was'; 'tackle those [pages] ... the backup engine gauges and the backup approach page'): MLS window, MLS keys (R5 / R6) and MLS
// L:vars removed - the lower right window is an empty box (its top line solid); page menu laid out as the 328JET's (TMJ 34 Fig. 57:
// RADIO PAGE / COM MEMORY / NAV MEMORY / RETURN on the left, NAVIGATION / ENGINE PG1 / ENGINE PG2 on the right - ATC/TCAS, SYS ON/OFF
// and MAINTENANCE not modelled, MLS gone); new pages: backup navigation display (RmuNav.ts) and backup engine instruments
// (RmuEngine.ts), shown automatically on RMU 2 when the EICAS and both MFDs are lost (bus or CB).
// Traffic + weather build (2026-10-09): TCAS DSPY window per TMJ 34 Fig. 56 / 13.4.3 - 'ALT: REL / FL' (intruder altitude tags) and
// NORMAL / ABOVE / BELOW (surveillance window) for the on-side MFD (cross side after the 1/2 key: title 'TCAS DSPY 2'), L:DO328_TCAS_ALT_<s>
// / _BAND_<s> (the PRIMUS II guide's RANGE line belongs to installations without an MFD range knob - the 328JET MFD sets the range);
// TST with the cursor in the ATC / TCAS or TCAS DSPY window also starts the TCAS self test; TA ONLY / TA/RA with the TCAS not
// answering (no power) = dashes (13.4.2).
// v0.78 (RM-855 model pass, the author: 'switch our RM850 on the pedestal to the RM855 ... the newer radio supports the new euro 3 digit
// spacing requirement'; default '25 kHz WIDE, remembered' with a NARROW toggle on the SYS SELECT page): PRIMUS II ch. 11 - COM n WIDE
// (25 kHz, five digits: 118.025 shows 118.02) / NARROW (8.33 kHz channel names, six digits, inner knob .005 with .020 / .045 / .070 /
// .095 skipped, fast .050) per COM = L:DO328_COM<n>_833, kept across flights (stored data DO328_COM833) and mirrored to the sim's COM
// SPACING MODE:n (K:COM_n_SPACING_MODE_SWITCH, each RMU for its own COM); page menu R5 SYS SELECT -> SYSTEM SELECT page (fig. 11-2:
// COM1 / COM2 BNDWD on R3 / R4, RETURN TO RADIOS on L6; no third COM, no data modes); NARROW -> WIDE puts active and preset onto
// their 25 kHz channel; COM memory page six digits in NARROW (fig. 11-3).  The new 66 x 83.2 mm display (radio855_v1.py): the page
// raster is moved / scaled (translate 0 8.9, scale 1 1.0074) so the line-select rows stay on the keys (worst 0.7 mm).
import { RmuEngine } from './RmuEngine';
import { TC, TMODE, tcAlt, tcBand } from '../shared/TcasDefs';
import { RmuNav } from './RmuNav';
import { comNarrow, fmtCom, H, KnobRate, primaryEngDisplaysLost, show, showT, snap25, stepAdf, stepAtc, stepCom, stepNav, W } from './RmuTune';
export { stepAdf, stepAtc, stepCom, stepNav } from './RmuTune';
const NS = 'http://www.w3.org/2000/svg';
const FONT = 'Arial, Helvetica, sans-serif';
const C = { white: '#FFFFFF', cyan: '#1EB4F0', green: '#3CE63C', yellow: '#F2E600', magenta: '#F048F0', black: '#000000' };
const FR = { x0: 53, x1: 526, xm: 292, y0: 37, y1: 623, ya: 295, yb: 453 };     // window frame (fig. 3-1 scaled)
const XL = 172, XR = 409;                                                        // column centres
const RY = { act: 109, pre: 196, mem: 246, code: 349, mode: 400, rng: 530, band: 582 };
const LSK_Y = [104, 189, 305, 392, 523, 600];
const KEYS = ['LSK_L1', 'LSK_L2', 'LSK_L3', 'LSK_L4', 'LSK_L5', 'LSK_L6', 'LSK_R1', 'LSK_R2', 'LSK_R3', 'LSK_R4', 'LSK_R5', 'LSK_R6',
  'SQ', 'DIM', '12', 'STO', 'ID', 'PGE', 'TST', 'DME'];
const ATC_MODES = ['STANDBY', 'ATC ON', 'ATC ALT', 'TA ONLY', 'TA/RA'];
const ADF_MODES = ['ADF', 'ANT', 'BFO', 'VOICE'];
const BANDS = ['NORMAL', 'ABOVE', 'BELOW'];
const BUS = { DC1: 8, DC2: 9, ESS: 10 };
const KEY_DEBOUNCE = 400;                                                       // ms, see poll()
type Field = 'comAct' | 'comPre' | 'comMem' | 'navAct' | 'navPre' | 'navMem' | 'atcCode' | 'atcMode' | 'adfFreq' | 'adfMode' | 'tcasAlt' |
  'tcasBand' | 'dim';

const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const DIAG: (string | number)[][] = [];
try { (window as unknown as { __rmuDiag: unknown }).__rmuDiag = DIAG; } catch (e) { /* no window */ }
const diag = (r: (string | number)[]): void => { DIAG.push([Date.now() % 1000000].concat(r as never[])); if (DIAG.length > 300) { DIAG.splice(0, 100); } };
const K = (ev: string, v = 0, unit = 'number'): void => { diag(['K', ev, v]); SimVar.SetSimVarValue(`K:${ev}`, unit, v); };
const wrap = (v: number, n: number): number => ((v % n) + n) % n;
function el<T extends keyof SVGElementTagNameMap>(tag: T, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[T] {
  const e = document.createElementNS(NS, tag); for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); } return e;
}
class Do328Rmu extends BaseInstrument {
  private idx = 1; private idxKnown = false; private built = false; private last = 0; private poweredAt = -1;
  private root!: SVGGElement; private pages: Record<string, SVGGElement> = {};
  private t: Record<string, SVGTextElement> = {}; private shown: Record<string, string> = {};
  private dimCover!: SVGRectElement; private cursor!: SVGRectElement; private replyG!: SVGGElement; private dimBar!: SVGRectElement; private autoBg!: SVGRectElement;
  private titleBg: Record<string, SVGRectElement> = {};
  private cnt: Record<string, number> | null = null;
  private cur: Field = 'comPre'; private lastTune = 0; private page = 'main'; private prevCur: Field = 'comPre';
  private xside = false; private comDirect = false; private navDirect = false;
  private mem: { com: number[]; nav: number[] } = { com: [], nav: [] };
  private memIdx = { com: 1, nav: 1 }; private memCur = 0; private memPage = 0; private cant = 0;
  private pend: Record<string, { v: number; t: number }> = {};
  private testWin = ''; private testT = 0; private brt = '';
  private tempF = { com: 0, nav: 0 }; private diagKey = '';
  private nav!: RmuNav; private eng!: RmuEngine;
  private engAuto = false; private engDismissed = -1e9;                    // RMU 2 automatic backup engine page
  private kr = new KnobRate(); private spT = 0; private spTry = 0; private spWant = -1;   // v0.78 8.33 kHz

  get templateID(): string { return 'Do328Rmu'; }
  get isInteractive(): boolean { return false; }
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const host = ((this as unknown as HTMLElement).querySelector('#InstrumentContent') || this) as HTMLElement;
    const svg = el('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` }); svg.style.position = 'absolute'; svg.style.left = '0'; svg.style.top = '0';
    host.appendChild(svg as unknown as Node);
    el('rect', { x: 0, y: 0, width: W, height: H, fill: '#000' }, svg);
    this.root = el('g', { transform: 'translate(0,8.9) scale(1,1.0074)' }, svg);   // v0.78: rows on the RM-855 line-select keys
    // v0.34: brightness = a black cover over the page (as the DUs' dim layer), NOT opacity on the page group - in the sim the texts of the
    // page menu (a group inside the dimmed group) never drew until the menu was moved out of it (live test with the author, 2026-10-09)
    this.dimCover = el('rect', { x: 0, y: 0, width: W, height: H, fill: '#000', 'fill-opacity': 1 }, svg);
  }
  private resolveIdx(): void {
    let idx = 1;
    try { idx = this.instrumentIndex; } catch (e) { /* 1 */ }
    const m = /[?&]Index=(\d+)/i.exec((this as unknown as HTMLElement).getAttribute('Url') || '');
    if (m) { idx = parseInt(m[1], 10); }
    this.idx = idx === 2 ? 2 : 1; this.idxKnown = true;
  }
  private get sys(): number { return this.xside ? 3 - this.idx : this.idx; }
  private lv(k: string): string { return `L:DO328_RMU${this.idx}_${k}`; }

  // ------------------------------------------------------------------ drawing helpers
  private T(id: string, g: SVGGElement, x: number, y: number, size: number, fill: string, anchor = 'middle', s = ''): SVGTextElement {
    const e = el('text', { x, y, fill, 'font-family': FONT, 'font-size': size, 'text-anchor': anchor, 'dominant-baseline': 'central' }, g);
    e.textContent = s; this.t[id] = e; return e;
  }
  private set(id: string, s: string, fill?: string): void {
    const e = this.t[id]; if (!e) { return; }
    const key = s + '|' + (fill || '');
    if (this.shown[id] === key) { return; }
    this.shown[id] = key; e.textContent = s; if (fill) { e.setAttribute('fill', fill); }
  }
  /** window title sitting on a frame line (black background breaks the line) */
  private ttl(id: string, g: SVGGElement, x: number, y: number, s: string): void {
    const bg = el('rect', { x: x - 4, y: y - 12, width: s.length * 12.5 + 8, height: 24, fill: '#000' }, g); this.titleBg[id] = bg;
    this.T(id, g, x, y, 21, C.white, 'start', s);
  }
  private build(): void {
    const g = this.pages.main = el('g', {}, this.root);
    const ln = (x1: number, y1: number, x2: number, y2: number, dash = ''): void => {
      const a: Record<string, string | number> = { x1, y1, x2, y2, stroke: C.green, 'stroke-width': 3 }; if (dash) { a['stroke-dasharray'] = dash; }
      el('line', a, g);
    };
    ln(FR.x0, FR.y0, FR.x1, FR.y0); ln(FR.x0, FR.y1, FR.x1, FR.y1); ln(FR.x0, FR.y0, FR.x0, FR.y1); ln(FR.x1, FR.y0, FR.x1, FR.y1);
    ln(FR.xm, FR.y0, FR.xm, FR.y1); ln(FR.x0, FR.ya, FR.x1, FR.ya); ln(FR.x0, FR.yb, FR.x1, FR.yb);
    this.ttl('tCom', g, 66, FR.y0, 'COM1'); this.ttl('tNav', g, 304, FR.y0, 'NAV1');
    // FMS build 3 (PRIMUS II 3-13 / 5-5, TMJ 34 Fig. 39): FMS autotune = magenta frequency + AUTO in the NAV window's top border
    this.autoBg = el('rect', { x: 360, y: FR.y0 - 12, width: 76, height: 24, fill: '#000' }, g); this.T('tAuto', g, 366, FR.y0, 21, C.magenta, 'start', '');
    this.ttl('tAtc', g, 66, FR.ya, 'ATC/TCAS'); this.ttl('tAdf', g, 304, FR.ya, 'ADF1');
    this.ttl('tTcas', g, 66, FR.yb, 'TCAS DSPY1');                          // v0.28: lower right window empty (MLS removed)
    this.replyG = el('g', {}, g);                                            // v0.33c: reply light only while replying (no empty box)
    el('rect', { x: 228, y: FR.ya - 12, width: 26, height: 24, fill: '#000' }, this.replyG);
    el('rect', { x: 234, y: FR.ya - 9, width: 14, height: 18, fill: C.yellow, stroke: C.yellow, 'stroke-width': 2.5 }, this.replyG);
    this.T('sq', g, 160, FR.y0, 21, C.green, 'start', '');
    this.T('comAct', g, XL, RY.act, 46, C.white); this.T('comPre', g, XL, RY.pre, 46, C.cyan); this.T('comMem', g, XL, RY.mem, 20, C.cyan);
    this.T('navAct', g, XR, RY.act, 46, C.white); this.T('navPre', g, XR, RY.pre, 46, C.cyan); this.T('navMem', g, XR, RY.mem, 20, C.cyan);
    this.T('atcCode', g, XL, RY.code, 46, C.white); this.T('atcMode', g, XL, RY.mode, 22, C.green);
    this.T('adfFreq', g, XR, RY.code, 46, C.white); this.T('adfMode', g, XR, RY.mode, 22, C.green);
    this.T('rngL', g, 78, RY.rng, 22, C.cyan, 'start', 'ALT:'); this.T('tcasAlt', g, 142, RY.rng, 36, C.green, 'start');
    this.T('tcasBand', g, XL, RY.band, 36, C.green);
    // DIM insert (fig. 3-7)
    const d = this.pages.dim = el('g', {}, g);
    el('rect', { x: FR.x0 + 6, y: FR.yb + 6, width: FR.x1 - FR.x0 - 12, height: FR.y1 - FR.yb - 12, fill: '#000', stroke: C.magenta, 'stroke-width': 3 }, d);
    this.T('dimT', d, (FR.x0 + FR.x1) / 2, FR.yb + 34, 22, C.green, 'middle', 'TUNE TO DIM DISPLAY');
    el('rect', { x: 110, y: FR.yb + 62, width: 356, height: 40, fill: 'none', stroke: C.white, 'stroke-width': 2.5 }, d);
    this.dimBar = el('rect', { x: 112, y: FR.yb + 64, width: 300, height: 36, fill: C.white }, d);
    this.T('dimR', d, (FR.x0 + FR.x1) / 2, FR.yb + 135, 22, C.green, 'middle', 'ANY KEY TO RETURN');
    this.cursor = el('rect', { x: 0, y: 0, width: 10, height: 10, fill: 'none', stroke: C.yellow, 'stroke-width': 3 }, g);
    // page menu (v0.28: the 328JET layout, TMJ 34 Fig. 57 - the implemented items; MLS removed)
    const m = this.pages.menu = el('g', {}, this.root);
    this.T('mTitle', m, W / 2, 40, 26, C.white, 'middle', 'PAGE MENU SYSTEM 1');
    el('line', { x1: 140, y1: 58, x2: 436, y2: 58, stroke: C.white, 'stroke-width': 2 }, m);
    this.T('m1', m, 40, LSK_Y[0], 26, C.green, 'start', 'RADIO PAGE'); this.T('m2', m, 40, LSK_Y[1], 26, C.green, 'start', 'COM MEMORY');
    this.T('m3', m, 40, LSK_Y[2], 26, C.green, 'start', 'NAV MEMORY'); this.T('m6', m, 40, LSK_Y[5], 26, C.green, 'start', 'RETURN');
    this.T('mr2', m, 536, LSK_Y[1], 26, C.green, 'end', 'NAVIGATION'); this.T('mr3', m, 536, LSK_Y[2], 26, C.green, 'end', 'ENGINE PG1');
    this.T('mr4', m, 536, LSK_Y[3], 26, C.green, 'end', 'ENGINE PG2'); this.T('mr5', m, 536, LSK_Y[4], 26, C.green, 'end', 'SYS SELECT');
    // v0.78 system select page (fig. 11-2: two COMs, no data modes - only the BNDWD lines)
    const q = this.pages.sys = el('g', {}, this.root);
    this.T('sTitle', q, W / 2, 40, 26, C.white, 'middle', 'SYSTEM SELECT');
    el('line', { x1: 196, y1: 58, x2: 380, y2: 58, stroke: C.white, 'stroke-width': 2 }, q);
    for (const n of [1, 2]) {
      const y = LSK_Y[1 + n];
      this.T('sc' + n, q, 318, y - 17, 26, C.cyan, 'start', `COM${n}`); this.T('sb' + n, q, 286, y + 17, 26, C.cyan, 'start', 'BNDWD:');
      this.T('sv' + n, q, 400, y + 17, 26, C.green, 'start', 'WIDE');
    }
    this.T('sRet1', q, 40, LSK_Y[5] - 15, 26, C.green, 'start', 'RETURN TO'); this.T('sRet2', q, 40, LSK_Y[5] + 15, 26, C.green, 'start', 'RADIOS');
    // v0.28 backup pages
    this.nav = new RmuNav(this.root, this.idx); this.eng = new RmuEngine(this.root);
    // memory page (fig. 3-4)
    const p = this.pages.mem = el('g', {}, this.root);
    el('line', { x1: 30, y1: 28, x2: 546, y2: 28, stroke: C.green, 'stroke-width': 3 }, p);
    el('rect', { x: 36, y: 16, width: 118, height: 24, fill: '#000' }, p); this.T('pTitle', p, 42, 28, 21, C.white, 'start', 'COM1');
    this.T('pAct', p, 46, LSK_Y[0], 44, C.white, 'start', '');
    el('line', { x1: 30, y1: 145, x2: 546, y2: 145, stroke: C.green, 'stroke-width': 2 }, p);
    el('rect', { x: 230, y: 133, width: 116, height: 24, fill: '#000' }, p); this.T('pHead', p, W / 2, 145, 21, C.white, 'middle', 'MEMORIES');
    for (let i = 0; i < 6; i++) {
      const x = i < 3 ? 40 : 300, y = LSK_Y[1 + (i % 3)];
      this.T('pn' + i, p, x, y, 22, C.white, 'start', ''); this.T('pf' + i, p, x + 34, y, 36, C.cyan, 'start', '');
    }
    this.T('pMore', p, 40, LSK_Y[4], 26, C.green, 'start', 'MORE'); this.T('pIns', p, 536, LSK_Y[4], 26, C.green, 'end', 'INSERT');
    this.T('pRet1', p, 40, LSK_Y[5] - 15, 26, C.green, 'start', 'RETURN TO'); this.T('pRet2', p, 40, LSK_Y[5] + 15, 26, C.green, 'start', 'RADIOS');
    this.T('pDel', p, 536, LSK_Y[5], 26, C.green, 'end', 'DELETE');
    // FMS build 3: NAV memory page upper right FMS ENABLED / DISABLED (PRIMUS II 3-12 / 5-5; upper right key toggles both RMUs)
    this.T('pFms', p, 430, LSK_Y[0], 24, C.magenta, 'end', ''); this.T('pFmsEn', p, 536, LSK_Y[0], 24, C.green, 'end', '');
    this.pages.memCursor = el('g', {}, p);
    this.T('blank', this.root, W / 2, H / 2, 1, '#000');
    try {
      const a = JSON.parse(GetStoredData(`DO328_RMU${this.idx}_MEM`) || '{}');
      if (Array.isArray(a.com)) { this.mem.com = a.com.filter((v: number) => v >= 118 && v < 137).slice(0, 12); }
      if (Array.isArray(a.nav)) { this.mem.nav = a.nav.filter((v: number) => v >= 108 && v < 118).slice(0, 12); }
    } catch (e) { /* first flight: no memories */ }
    if (num(this.lv('DIM')) < 0.05) { setL(this.lv('DIM'), 0.85); }
    try { const a = JSON.parse(GetStoredData('DO328_COM833') || '{}'); setL(`L:DO328_COM${this.idx}_833`, a[String(this.idx)] ? 1 : 0); }
    catch (e) { setL(`L:DO328_COM${this.idx}_833`, 0); }                         // v0.78: WIDE unless NARROW was left selected
    this.built = true;
  }
  private saveMem(): void { try { SetStoredData(`DO328_RMU${this.idx}_MEM`, JSON.stringify(this.mem)); } catch (e) { /* storage unavailable */ } }

  // ------------------------------------------------------------------ radio access
  private rd(k: string, now: number, f: () => number): number { const p = this.pend[k]; return p && now - p.t < 400 ? p.v : f(); }
  private wr(k: string, now: number, v: number): number { this.pend[k] = { v, t: now }; return v; }
  private comAct(now: number): number { return this.rd('ca' + this.sys, now, () => num(`COM ACTIVE FREQUENCY:${this.sys}`, 'MHz')); }
  private comPre(now: number): number { return this.rd('cs' + this.sys, now, () => num(`COM STANDBY FREQUENCY:${this.sys}`, 'MHz')); }
  private navAct(now: number): number { return this.rd('na' + this.sys, now, () => num(`NAV ACTIVE FREQUENCY:${this.sys}`, 'MHz')); }
  private navPre(now: number): number { return this.rd('ns' + this.sys, now, () => num(`NAV STANDBY FREQUENCY:${this.sys}`, 'MHz')); }
  /** v0.78: in WIDE the radio only takes 25 kHz channels (an 8.33 memory goes onto its 25 kHz channel) */
  private comV(v: number): number { return comNarrow(this.sys) ? v : snap25(v); }
  private setComAct(now: number, v0: number): void { const v = this.comV(v0); this.wr('ca' + this.sys, now, v); K(this.sys === 1 ? 'COM_RADIO_SET_HZ' : 'COM2_RADIO_SET_HZ', Math.round(v * 1e6), 'Hz'); }
  private setComPre(now: number, v0: number): void { const v = this.comV(v0); this.wr('cs' + this.sys, now, v); K(this.sys === 1 ? 'COM_STBY_RADIO_SET_HZ' : 'COM2_STBY_RADIO_SET_HZ', Math.round(v * 1e6), 'Hz'); }
  private setNavAct(now: number, v: number): void { this.wr('na' + this.sys, now, v); K(`NAV${this.sys}_RADIO_SET_HZ`, Math.round(v * 1e6), 'Hz'); }
  private setNavPre(now: number, v: number): void { this.wr('ns' + this.sys, now, v); K(`NAV${this.sys}_STBY_SET_HZ`, Math.round(v * 1e6), 'Hz'); }
  private adf(now: number): number { return this.rd('adf' + this.sys, now, () => num(`ADF ACTIVE FREQUENCY:${this.sys}`, 'KHz')); }
  private setAdf(now: number, khz: number): void {
    this.wr('adf' + this.sys, now, khz);
    K(this.sys === 1 ? 'ADF_ACTIVE_SET' : 'ADF2_ACTIVE_SET', parseInt(String(Math.round(khz * 1000)), 16), 'Frequency BCD32');
  }
  private code(now: number): number { return this.rd('atc', now, () => Math.round(num('TRANSPONDER CODE:1'))); }
  private setCode(now: number, c: number): void { this.wr('atc', now, c); SimVar.SetSimVarValue('K:1:XPNDR_SET', 'Frequency BCD16', parseInt(String(c), 16)); }
  private atcMode(): number { return Math.max(0, Math.min(4, Math.round(num('L:DO328_XPDR_MODE')))); }
  private setAtcMode(m: number): void {
    setL('L:DO328_XPDR_MODE', m); if (m > 0) { setL('L:DO328_XPDR_LASTMODE', m); }
    SimVar.SetSimVarValue('TRANSPONDER STATE:1', 'number', m === 0 ? 1 : m === 1 ? 3 : 4);      // 1 STBY, 3 ON, 4 ALT
  }

  // ------------------------------------------------------------------ controls
  private memLabelMatch(kind: 'com' | 'nav', f: number): boolean {
    const i = this.memIdx[kind] - 1; return i < this.mem[kind].length && Math.abs(this.mem[kind][i] - f) < 0.002;
  }
  private scrollMem(kind: 'com' | 'nav', d: number, now: number): void {
    const n = this.mem[kind].length, top = Math.min(n + 1, 12), old = this.memIdx[kind];
    this.memIdx[kind] = wrap(old - 1 + d, top) + 1;
    if (this.memIdx[kind] === old) { return; }                                      // v0.24a: nothing to scroll to - keep the preset
    const i = this.memIdx[kind] - 1, f = i < n ? this.mem[kind][i] : (this.tempF[kind] || (kind === 'com' ? 118 : 108));
    if (kind === 'com') { this.setComPre(now, f); } else { this.setNavPre(now, f); }
  }
  private store(now: number): void {
    const c = this.cur;
    if (c === 'atcCode') { setL(this.lv('ATC_STO'), this.code(now)); return; }
    if (c === 'adfFreq') { setL(this.lv('ADF_STO'), this.adf(now)); return; }
    const kind = c === 'comPre' || c === 'comMem' ? 'com' : c === 'navPre' || c === 'navMem' ? 'nav' : null;
    if (!kind) { return; }
    const f = kind === 'com' ? this.comPre(now) : this.navPre(now), m = this.mem[kind], i = this.memIdx[kind] - 1;
    if (i < m.length) { m[i] = f; } else if (m.length < 12) { m.push(f); this.memIdx[kind] = m.length; } else { m[0] = f; this.memIdx[kind] = 1; }
    this.tempF[kind] = 0; this.saveMem();
  }
  private onKey(k: string, now: number): void {
    if (this.cur === 'dim') { this.cur = this.prevCur; return; }                     // 'ANY KEY TO RETURN'
    if (this.page === 'menu') { this.menuKey(k, now); return; }
    if (this.page === 'nav') { if (k === 'PGE') { this.page = 'menu'; } else { this.nav.key(k, now); } return; }
    if (this.page === 'eng') {
      if (k === 'PGE') { this.page = 'menu'; if (this.engAuto) { this.engDismissed = now; } } else { this.eng.key(k, now); }
      return;
    }
    if (this.page === 'comMem' || this.page === 'navMem') { this.memKey(k, now); return; }
    if (this.page === 'sys') { this.sysKey(k, now); return; }
    const cyc = (f: Field): boolean => { const same = this.cur === f; this.cur = f; return same; };
    switch (k) {
      case 'LSK_L1':
        if (this.comDirect) { this.cur = 'comAct'; break; }
        { const a = this.comAct(now), p = this.comPre(now); this.wr('ca' + this.sys, now, p); this.wr('cs' + this.sys, now, a);
          K(this.sys === 1 ? 'COM_STBY_RADIO_SWAP' : 'COM2_RADIO_SWAP'); }                 // v0.24a: the sim's own swap
        break;
      case 'LSK_L2': if (this.comDirect) { break; } if (this.cur === 'comPre') { this.toLabel('com', now); } else { this.cur = 'comPre'; } break;
      case 'LSK_R1':
        if (this.navDirect) { this.cur = 'navAct'; break; }
        { const a = this.navAct(now), p = this.navPre(now); this.wr('na' + this.sys, now, p); this.wr('ns' + this.sys, now, a);
          K(`NAV${this.sys}_RADIO_SWAP`); }
        break;
      case 'LSK_R2': if (this.navDirect) { break; } if (this.cur === 'navPre') { this.toLabel('nav', now); } else { this.cur = 'navPre'; } break;
      case 'LSK_L3': this.cur = 'atcCode'; break;
      case 'LSK_L4': if (cyc('atcMode')) { const m = this.atcMode(); this.setAtcMode(m > 0 ? 0 : Math.max(1, Math.round(num('L:DO328_XPDR_LASTMODE')) || 4)); } break;
      case 'LSK_L5': if (cyc('tcasAlt')) { const v = tcAlt(this.tcSide()); setL(v, num(v) > 0.5 ? 0 : 1); } break;
      case 'LSK_L6': if (cyc('tcasBand')) { const v = tcBand(this.tcSide()); setL(v, wrap(Math.round(num(v)) + 1, BANDS.length)); } break;
      case 'LSK_R3': this.cur = 'adfFreq'; break;
      case 'LSK_R4': { const v = `L:DO328_ADF_MODE_${this.sys}`; if (cyc('adfMode')) { setL(v, wrap(Math.round(num(v)) + 1, ADF_MODES.length)); } break; }
      case 'SQ': { const v = `L:DO328_COM_SQ_${this.sys}`; setL(v, num(v) > 0.5 ? 0 : 1); break; }
      case 'DIM': this.prevCur = this.cur; this.cur = 'dim'; break;
      case '12':
        if (this.cur === 'atcCode' || this.cur === 'atcMode') { setL('L:DO328_XPDR_ACTIVE', num('L:DO328_XPDR_ACTIVE') > 1.5 ? 1 : 2); }
        else if (this.cur === 'tcasAlt' || this.cur === 'tcasBand') { setL(this.lv('TCAS_DSPY'), num(this.lv('TCAS_DSPY')) > 0.5 ? 0 : 1); }
        else { this.xside = !this.xside; this.comDirect = this.navDirect = false; if (this.cur === 'comAct' || this.cur === 'navAct') { this.cur = 'comPre'; } }
        break;
      case 'STO': this.store(now); break;
      case 'ID': if (this.atcMode() > 0) { SimVar.SetSimVarValue('K:1:XPNDR_IDENT_ON', 'number', 1); setL('L:DO328_XPDR_ID_T', Date.now() / 1000); } break;
      case 'PGE': this.page = 'menu'; break;
      case 'TST': this.startTest(now); break;
      case 'DME': {
        const v = `L:DO328_DME_HOLD_${this.sys}`;
        if (num(v) > 0.5) { setL(v, 0); } else { setL(v, 1); setL(`L:DO328_DME_HOLD_FREQ_${this.sys}`, this.navAct(now)); }
        break;
      }
    }
    if (k.indexOf('LSK') === 0) { this.lastTune = now; }
  }
  /** cursor preset -> memory label; an unsaved preset is kept as the TEMP slot's frequency (v0.24a) */
  private toLabel(kind: 'com' | 'nav', now: number): void {
    const f = kind === 'com' ? this.comPre(now) : this.navPre(now);
    if (!this.memLabelMatch(kind, f)) { this.tempF[kind] = f; }
    this.cur = kind === 'com' ? 'comMem' : 'navMem';
  }
  /** right click = push-and-hold */
  private onHold(k: string, now: number): void {
    if (this.page !== 'main' || this.cur === 'dim') { return; }
    if (k === 'LSK_L2') { this.comDirect = !this.comDirect; this.cur = this.comDirect ? 'comAct' : 'comPre'; }
    else if (k === 'LSK_R2') { this.navDirect = !this.navDirect; this.cur = this.navDirect ? 'navAct' : 'navPre'; }
    else if (k === 'LSK_L3') { this.cur = 'atcCode'; const s = num(this.lv('ATC_STO')); if (s > 0) { this.setCode(now, s); } }
    else if (k === 'LSK_R3') { this.cur = 'adfFreq'; const s = num(this.lv('ADF_STO')); if (s >= 100) { this.setAdf(now, s); } }
    else if (k === 'TST') { this.startTest(now); }
    this.lastTune = now;
  }
  private startTest(now: number): void {
    const c = this.cur;
    this.testWin = c.indexOf('com') === 0 ? 'com' : c.indexOf('nav') === 0 ? 'nav' : c.indexOf('atc') === 0 || c.indexOf('tcas') === 0 ? 'atc' :
      c.indexOf('adf') === 0 ? 'adf' : '';
    this.testT = now;
    // TMJ 34 13.5.9.1: TST with the cursor in a TCAS window (ATC / TCAS or TCAS DSPY) also tests the TCAS (via the transponder)
    if (this.testWin === 'atc') { setL(TC.TEST_N, num(TC.TEST_N) + 1); }
  }
  /** display side the TCAS DSPY window sets (13.4.3.5: RMU 1 -> LH display, the 1/2 key -> cross side) */
  private tcSide(): number { return num(this.lv('TCAS_DSPY')) > 0.5 ? 3 - this.idx : this.idx; }
  private menuKey(k: string, now: number): void {
    if (k === 'LSK_L2') { this.page = 'comMem'; this.memCur = 0; this.memPage = 0; }
    else if (k === 'LSK_L3') { this.page = 'navMem'; this.memCur = 0; this.memPage = 0; }
    else if (k === 'LSK_R2') { this.page = 'nav'; this.nav.open(now); }
    else if (k === 'LSK_R3' || k === 'LSK_R4') { this.page = 'eng'; this.eng.open(k === 'LSK_R3' ? 1 : 2, now); }
    else if (k === 'LSK_R5') { this.page = 'sys'; }
    else if (k === 'LSK_L1' || k === 'LSK_L6' || k === 'PGE') { this.page = 'main'; }
  }
  /** v0.78 SYSTEM SELECT: COMx BNDWD toggles NARROW <-> WIDE (11-3), RETURN TO RADIOS, PGE = page menu */
  private sysKey(k: string, now: number): void {
    if (k === 'LSK_R3' || k === 'LSK_R4') { this.toggleBw(k === 'LSK_R3' ? 1 : 2, now); }
    else if (k === 'LSK_L6') { this.page = 'main'; } else if (k === 'PGE') { this.page = 'menu'; }
  }
  private toggleBw(n: number, now: number): void {
    const nar = !comNarrow(n);
    if (!nar) {                                       // -> WIDE: active and preset onto their 25 kHz channel (valid in both modes)
      const a = num(`COM ACTIVE FREQUENCY:${n}`, 'MHz'), p = num(`COM STANDBY FREQUENCY:${n}`, 'MHz');
      if (a > 100 && Math.abs(snap25(a) - a) > 1e-4) { this.wr('ca' + n, now, snap25(a)); K(n === 1 ? 'COM_RADIO_SET_HZ' : 'COM2_RADIO_SET_HZ', Math.round(snap25(a) * 1e6), 'Hz'); }
      if (p > 100 && Math.abs(snap25(p) - p) > 1e-4) { this.wr('cs' + n, now, snap25(p)); K(n === 1 ? 'COM_STBY_RADIO_SET_HZ' : 'COM2_STBY_RADIO_SET_HZ', Math.round(snap25(p) * 1e6), 'Hz'); }
    }
    setL(`L:DO328_COM${n}_833`, nar ? 1 : 0);
    const f = (i: number): number => (i === n ? nar : comNarrow(i)) ? 1 : 0;
    try { SetStoredData('DO328_COM833', JSON.stringify({ 1: f(1), 2: f(2) })); } catch (e) { /* storage unavailable */ }
  }
  /** v0.78: the sim's COM SPACING MODE follows this RMU's own COM (5 tries per change, then left alone - a sim without the variable) */
  private syncSpacing(now: number): void {
    const n = this.idx, want = comNarrow(n) ? 1 : 0;
    if (want !== this.spWant) { this.spWant = want; this.spTry = 0; }
    if (Math.round(num(`COM SPACING MODE:${n}`, 'Enum')) !== want && this.spTry < 5 && now - this.spT > 1500) {
      this.spT = now; this.spTry++; K(`COM_${n}_SPACING_MODE_SWITCH`);
    }
  }
  private memKey(k: string, now: number): void {
    const kind = this.page === 'comMem' ? 'com' : 'nav', m = this.mem[kind];
    const row: Record<string, number> = { LSK_L2: 0, LSK_L3: 1, LSK_L4: 2, LSK_R2: 3, LSK_R3: 4, LSK_R4: 5 };
    if (k in row) { const i = this.memPage * 6 + row[k]; if (i < Math.max(1, m.length)) { this.memCur = i; } }
    else if (k === 'LSK_L1' && this.memCur < m.length) {                            // memory load key -> active
      if (kind === 'com') { this.setComAct(now, m[this.memCur]); } else { this.setNavAct(now, m[this.memCur]); }
    } else if (k === 'LSK_L5') {
      if (m.length > 6) { this.memPage = 1 - this.memPage; this.memCur = this.memPage * 6; } else { this.cant = now; }
    } else if (k === 'LSK_R5') {                                                    // INSERT: initial frequency at the cursor
      if (m.length >= 12) { this.cant = -now; } else { m.splice(Math.min(this.memCur, m.length), 0, kind === 'com' ? 118 : 108); this.saveMem(); }
    } else if (k === 'LSK_R6') {                                                    // DELETE the boxed frequency
      if (this.memCur < m.length) { m.splice(this.memCur, 1); this.memCur = Math.min(this.memCur, Math.max(0, m.length - 1)); this.saveMem(); }
    } else if (k === 'LSK_R1' && kind === 'nav') {                                  // FMS ENABLED <-> DISABLED (both systems)
      setL('L:DO328_RMU_FMS_DIS', num('L:DO328_RMU_FMS_DIS') > 0.5 ? 0 : 1);
    } else if (k === 'LSK_L6' || k === 'PGE') { this.page = 'main'; }
  }
  private onKnob(dO: number, dI: number, now: number): void {
    if (!dO && !dI) { return; }
    this.lastTune = now;
    const fast = this.kr.fast(now, dI), nar = comNarrow(this.sys);
    if (this.page === 'comMem' || this.page === 'navMem') {
      const kind = this.page === 'comMem' ? 'com' : 'nav', m = this.mem[kind];
      if (this.memCur < m.length) { m[this.memCur] = kind === 'com' ? stepCom(m[this.memCur], dO, dI, comNarrow(this.sys), fast) : stepNav(m[this.memCur], dO, dI); this.saveMem(); }
      return;
    }
    if (this.page === 'nav') { this.nav.knob(dO, dI, now); return; }
    if (this.page !== 'main') { return; }
    const d = dO + dI;
    switch (this.cur) {
      case 'comAct': this.setComAct(now, stepCom(this.comAct(now), dO, dI, nar, fast)); break;
      case 'comPre': this.setComPre(now, stepCom(this.comPre(now), dO, dI, nar, fast)); break;
      case 'comMem': this.scrollMem('com', d, now); break;
      case 'navAct': this.setNavAct(now, stepNav(this.navAct(now), dO, dI)); break;
      case 'navPre': this.setNavPre(now, stepNav(this.navPre(now), dO, dI)); break;
      case 'navMem': this.scrollMem('nav', d, now); break;
      case 'atcCode': this.setCode(now, stepAtc(this.code(now), dO, dI)); break;
      case 'atcMode': { const m = this.atcMode(); if (m > 0) { this.setAtcMode(1 + wrap(m - 1 + d, 4)); } break; }
      case 'adfFreq': this.setAdf(now, stepAdf(this.adf(now), dO, dI)); break;
      case 'adfMode': { const v = `L:DO328_ADF_MODE_${this.sys}`; setL(v, wrap(Math.round(num(v)) + d, ADF_MODES.length)); break; }
      case 'tcasAlt': { const v = tcAlt(this.tcSide()); setL(v, num(v) > 0.5 ? 0 : 1); break; }
      case 'tcasBand': { const v = tcBand(this.tcSide()); setL(v, wrap(Math.round(num(v)) + d, BANDS.length)); break; }
      case 'dim': setL(this.lv('DIM'), Math.max(0.1, Math.min(1, num(this.lv('DIM')) + d * 0.05))); break;
    }
  }
  /** model click counters -> events (first call only snapshots, so a reload never replays old clicks) */
  private poll(now: number, pwr: boolean): void {
    const first = this.cnt === null; if (first) { this.cnt = {}; }
    const c = this.cnt as Record<string, number>;
    for (const k of KEYS) {
      const n = num(this.lv('N_' + k)), h = num(this.lv('H_' + k));
      // v0.33c: one click raised these counters by 2 in the sim (MSFS 2024 runs the LeftSingle+RightSingle callback twice, the second
      // time a poll or two later) - PGE opened the menu and closed it again at once ('nothing showed up').  Same-key repeats within
      // 400 ms are dropped.
      if (!first && pwr && n !== c['n' + k] && now - (c['tn' + k] || 0) > KEY_DEBOUNCE) { c['tn' + k] = now; this.onKey(k, now); }
      if (!first && pwr && h !== c['h' + k] && now - (c['th' + k] || 0) > KEY_DEBOUNCE) { c['th' + k] = now; this.onHold(k, now); }
      c['n' + k] = n; c['h' + k] = h;
    }
    const o = Math.round(num(this.lv('K_O'))), i = Math.round(num(this.lv('K_I')));
    if (!first && pwr) { this.onKnob(Math.max(-20, Math.min(20, o - c.ko)), Math.max(-20, Math.min(20, i - c.ki)), now); }
    c.ko = o; c.ki = i;
  }

  // ------------------------------------------------------------------ update
  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 50) { return; }
    this.last = now;
    if (!this.idxKnown) { this.resolveIdx(); }
    if (!this.built) { this.build(); }
    const bv = (b: number): boolean => num(`ELECTRICAL BUS VOLTAGE:${b}`, 'volts') > 18;
    const pwr = bv(this.idx === 1 ? BUS.DC1 : BUS.DC2) || bv(BUS.ESS);
    if (pwr && this.poweredAt < 0) { this.poweredAt = now; } else if (!pwr) { this.poweredAt = -1; }
    this.poll(now, pwr && now - this.poweredAt > 2000);
    this.syncSpacing(now);
    { const g = (n: string): string => num(n, 'MHz').toFixed(3);                    // v0.24a debug ring: sim frequency changes
      const dk = [g('COM ACTIVE FREQUENCY:1'), g('COM STANDBY FREQUENCY:1'), g('COM ACTIVE FREQUENCY:2'), g('COM STANDBY FREQUENCY:2'),
        g('NAV ACTIVE FREQUENCY:1'), g('NAV STANDBY FREQUENCY:1'), g('NAV ACTIVE FREQUENCY:2'), g('NAV STANDBY FREQUENCY:2')].join(' ');
      if (dk !== this.diagKey) { this.diagKey = dk; diag(['SIM', dk]); } }
    if (num('L:DO328_XPDR_INIT') < 0.5) {                                          // first flight: take the sim's transponder state
      const s = num('TRANSPONDER STATE:1'); setL('L:DO328_XPDR_MODE', s >= 4 ? 4 : s === 3 ? 1 : 0); setL('L:DO328_XPDR_LASTMODE', 4); setL('L:DO328_XPDR_INIT', 1);
    }
    // cursor homes to the COM preset 20 s after the last tuning operation (guide 3-3)
    if (this.page === 'main' && this.cur !== 'dim' && !this.comDirect && now - this.lastTune > 20000 && this.cur !== 'comPre') { this.cur = 'comPre'; }
    const on = pwr && now - this.poweredAt > 2000;
    const brt = (on ? Math.max(0.12, num(this.lv('DIM'))) : 0).toFixed(3);          // v0.33c: DIM only (no automatic dimming - the author)
    if (brt !== this.brt) { this.brt = brt; this.dimCover.setAttribute('fill-opacity', (1 - parseFloat(brt)).toFixed(3)); }
    if (!on) { return; }
    // v0.28: RMU 2 shows the backup engine page by itself when the EICAS and both MFDs are lost (TMJ 77 1); PGE removes it, but it
    // returns 20 s later while the failure lasts, and it reverts to the radios when the displays are back (guide 15-1)
    if (this.idx === 2) {
      if (primaryEngDisplaysLost()) {
        if (this.page !== 'eng' && now - this.engDismissed > 20000) { this.page = 'eng'; this.eng.open(1, now); this.engAuto = true; this.cur = 'comPre'; }
      } else if (this.engAuto) { this.engAuto = false; this.engDismissed = -1e9; if (this.page === 'eng') { this.page = 'main'; } }
    }
    this.show(this.pages.main, this.page === 'main'); this.show(this.pages.menu, this.page === 'menu');
    this.show(this.pages.mem, this.page === 'comMem' || this.page === 'navMem');
    this.show(this.nav.g, this.page === 'nav'); this.show(this.eng.g, this.page === 'eng'); this.show(this.pages.sys, this.page === 'sys');
    if (this.page === 'main') { this.drawMain(now); } else if (this.page === 'menu') { this.set('mTitle', `PAGE MENU SYSTEM ${this.sys}`); }
    else if (this.page === 'sys') { for (const n of [1, 2]) { this.set('sv' + n, comNarrow(n) ? 'NARROW' : 'WIDE'); } }
    else if (this.page === 'nav') { this.nav.draw(now); } else if (this.page === 'eng') { this.eng.draw(now); } else { this.drawMem(now); }
  }
  /** v0.33c: 'display' AND 'visibility' (as DuKit.show) - with 'display' alone the sim did not paint the static text of a page shown later
   *  (page menu blank; backup engine page with only the moving N1 bars and digits - the author's screenshot) */
  /** v0.34 (live in the sim with the debugger, 2026-10-09): the PAGE MENU drew its title, underline and a test bar but none of its item
   *  texts - not after rewriting them, recolouring, re-anchoring or giving them their own visibility, and not for a new text added to the
   *  group either; the same text moved to the root drew at once, and new groups shown by display / translate / re-insertion all drew.
   *  So a page group that has been hidden with display / visibility can stop drawing its texts in the sim (the v0.33c backup engine page
   *  showed only its moving parts the same way).  Pages are now never hidden that way: an off-screen page is moved 20,000 px up. */
  private show(g: SVGGElement, on: boolean): void { showT(g, on); }
  private drawMain(now: number): void {
    const s = this.sys, leg = this.xside ? C.magenta : C.white;
    const test = (w: string): boolean => this.testWin === w && now - this.testT < 3000;
    this.set('tCom', `COM${s}` + (test('com') ? ' TEST' : ''), leg); this.set('tNav', `NAV${s}` + (test('nav') ? ' TEST' : ''), leg);
    this.set('tAtc', 'ATC/TCAS', leg); this.set('tAdf', `ADF${s}` + (test('adf') ? ' TEST' : ''), leg);
    this.set('tTcas', `TCAS DSPY${num(this.lv('TCAS_DSPY')) > 0.5 ? 3 - this.idx : this.idx}`, leg);
    this.set('sq', num(`L:DO328_COM_SQ_${s}`) > 0.5 ? 'SQ' : '');
    const ca = this.comAct(now), cp = this.comPre(now), na = this.navAct(now), np = this.navPre(now);
    const nar = comNarrow(s), f2 = (v: number): string => v > 100 ? v.toFixed(2) : '---.--';
    this.set('comAct', fmtCom(ca, nar)); this.set('comPre', this.comDirect ? '' : fmtCom(cp, nar));
    this.set('comMem', this.comDirect ? '' : `${this.memLabelMatch('com', cp) ? 'MEMORY' : 'TEMP'}-${this.memIdx.com}`);
    const mag = num(`L:DO328_NAV_FMS_MAG_${s}`) > 0.5, auto = num(`L:DO328_NAV_AUTO_${s}`) > 0.5;
    this.set('navAct', f2(na), mag ? C.magenta : C.white);
    this.set('tAuto', auto ? 'AUTO' : ''); this.autoBg.setAttribute('display', auto ? 'inline' : 'none');
    const hold = num(`L:DO328_DME_HOLD_${s}`) > 0.5;
    this.set('navPre', this.navDirect ? '' : f2(np));
    this.set('navMem', hold ? `DME-H- ${num(`L:DO328_DME_HOLD_FREQ_${s}`).toFixed(2)}` : this.navDirect ? '' : `${this.memLabelMatch('nav', np) ? 'MEMORY' : 'TEMP'}-${this.memIdx.nav}`,
      hold ? C.green : C.cyan);
    // ATC / TCAS
    const m = this.atcMode(), xp = num('L:DO328_XPDR_ACTIVE') > 1.5 ? 2 : 1;
    this.set('atcCode', String(this.code(now)).padStart(4, '0'));
    const idOn = num('TRANSPONDER IDENT:1', 'bool') > 0.5 || (m > 0 && Date.now() / 1000 - num('L:DO328_XPDR_ID_T') < 18);
    const tAtc = this.testWin === 'atc' ? now - this.testT : 1e9;
    if (tAtc < 5000) { this.set('atcMode', 'SYS TEST', C.yellow); }
    else if (tAtc < 8000) { this.set('atcMode', 'SYS PASS', C.green); }
    // TMJ 34 13.4.2: a TCAS that does not answer (no power) - its modes are replaced by dashes
    else if (m >= 3 && Math.round(num(TC.MODE)) === TMODE.NOPWR) { this.set('atcMode', `${xp} -----`, C.green); }
    else { this.set('atcMode', `${xp} ${ATC_MODES[m]}${idOn ? ' ID' : ''}`, C.green); }
    const replying = m > 0 && tAtc > 5000 && num('SIM ON GROUND', 'bool') < 0.5 && (now % (idOn ? 1200 : 4100)) < 160;   // INFERRED rhythm
    show(this.replyG, replying);                                             // v0.33c: no empty box (the author: 'stray box on the TCAS line')
    this.set('tcasAlt', num(tcAlt(this.tcSide())) > 0.5 ? 'FL' : 'REL');
    this.set('tcasBand', BANDS[wrap(Math.round(num(tcBand(this.tcSide()))), 3)]);
    // ADF
    const adf = this.adf(now);
    this.set('adfFreq', adf >= 100 ? adf.toFixed(1) : '---.-'); this.set('adfMode', ADF_MODES[wrap(Math.round(num(`L:DO328_ADF_MODE_${s}`)), 4)]);
    // DIM insert + cursor
    const dim = this.cur === 'dim';
    this.show(this.pages.dim, dim);
    if (dim) { this.dimBar.setAttribute('width', (352 * Math.max(0.1, Math.min(1, num(this.lv('DIM'))))).toFixed(1)); }
    const box: Record<string, [number, number, number, number]> = {
      comAct: [XL, RY.act, 196, 52], comPre: [XL, RY.pre, 196, 52], comMem: [XL, RY.mem, 130, 28],
      navAct: [XR, RY.act, 170, 52], navPre: [XR, RY.pre, 170, 52], navMem: [XR, RY.mem, 130, 28],
      atcCode: [XL, RY.code, 120, 52], atcMode: [XL, RY.mode, 150, 30], adfFreq: [XR, RY.code, 150, 52], adfMode: [XR, RY.mode, 110, 30],
      tcasAlt: [176, RY.rng, 80, 40], tcasBand: [XL, RY.band, 170, 42] };
    const b = box[this.cur];
    if (b && !dim) {
      this.cursor.setAttribute('x', (b[0] - b[2] / 2).toFixed(0)); this.cursor.setAttribute('y', (b[1] - b[3] / 2).toFixed(0));
      this.cursor.setAttribute('width', String(b[2])); this.cursor.setAttribute('height', String(b[3])); this.cursor.setAttribute('display', 'inline');
    } else { this.cursor.setAttribute('display', 'none'); }
  }
  private drawMem(now: number): void {
    const kind = this.page === 'comMem' ? 'com' : 'nav', m = this.mem[kind], s = this.sys;
    this.set('pTitle', `${kind === 'com' ? 'COM' : 'NAV'}${s}`, this.xside ? C.magenta : C.white);
    const nar = comNarrow(s);
    this.set('pAct', kind === 'com' ? fmtCom(this.comAct(now), nar) : this.navAct(now).toFixed(2));
    const dis = num('L:DO328_RMU_FMS_DIS') > 0.5;
    this.set('pFms', kind === 'nav' ? 'FMS' : ''); this.set('pFmsEn', kind === 'nav' ? (dis ? 'DISABLED' : 'ENABLED') : '', dis ? C.yellow : C.green);
    const g = this.pages.memCursor; while (g.firstChild) { g.removeChild(g.firstChild); }
    for (let r = 0; r < 6; r++) {
      const i = this.memPage * 6 + r, has = i < m.length;
      this.set('pn' + r, has ? String(i + 1) : ''); this.set('pf' + r, has ? (kind === 'com' ? fmtCom(m[i], nar) : m[i].toFixed(2)) : '');
      if (has && i === this.memCur) {
        const x = (r < 3 ? 40 : 300) + 30, y = LSK_Y[1 + (r % 3)];
        el('rect', { x: x - 2, y: y - 24, width: kind === 'com' ? 150 : 124, height: 48, fill: 'none', stroke: C.yellow, 'stroke-width': 3 }, g);
      }
    }
    const cant = Math.abs(now - Math.abs(this.cant)) < 2000;
    this.set('pIns', cant && this.cant < 0 ? 'MEMFULL' : cant && this.cant > 0 ? "CAN'T" : 'INSERT', cant ? C.yellow : C.green);
  }
}

registerInstrument('do328-rmu', Do328Rmu as unknown as CustomElementConstructor);
