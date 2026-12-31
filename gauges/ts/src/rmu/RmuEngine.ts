/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET RM-855 backup engine instruments (v0.28, 2026-10-08).  the author: 'You mentioned the RMU pages that aren't modeled yet. You can go
// ahead and tackle those ... the backup engine gauges and the backup approach page'.
// Sources: TMJ 77 Engine Indication 1 (RMU Backup Page 1 / 2 drawing; 'In case of a total loss of the EICAS and MFDs leading engine
// parameters automatically are displayed on the right RMU'), 3.1.3 Fig. 11 (N1 on the RMU: digital readouts, analogue bars with a red
// range above 105 %, pointers; > 105 % pointer and readout red, pointer parks at 110 %, readout max 115 %), 3.2.1 (N2 readout as the
// EICAS: red after 20 s above 105 % or above 106 %), 3.4 Fig. 17 (IGN above the N1 readouts), 3.7.3 / 3.8.3 (oil temperature / pressure
// digits as the MFD ENGINE page), 3.9.1 (vibration digits), 3.12 Fig. 30 (FF); PRIMUS II guide A28-1146-121 ch. 15 (PGE -> ENGINE PG1 /
// PG2; MORE toggles the pages; page 2 returns to page 1 after 20 s; only PGE leaves the backup display; automatic display returns 20 s
// after it was removed while the failure lasts and reverts when the displays are back).
// Page 1: N1 bars + digits, IGN, ITT, N2, VIB, FQ (lb or kg, v0.59), cabin ALT (ft) / DP (psi), MSG when page 2 holds a message, MORE (LSK L6).
// Page 2: FF (lb/h or kg/h), OIL TEMP (C), OIL PRS (psi), the RMU message list (amber; the messages the drawing shows: CPCS AUTO FAIL, PITOT S
// HEAT FAIL, L / R AOA FAIL, BATT 1 / 2 FAIL, RUDDER LIMITED - only the active ones, packed), RETURN (LSK L6).
// INFERRED: N1 bar scale 50-115 % (the drawing is not to scale: 85 % sits about mid-bar), bar range above 105 % orange until N1 passes
// 105 % (the drawing shows it orange, the table says it 'changes to red'), VIB digits amber above 0.9 in/s, MSG white, layout scaled
// from the drawing to the 576 x 666 display, values with the same engine-to-engine variation as the EICAS (shared/EngVar.ts).
import { CAS_INDEX } from '../shared/CasTable';
import { engAdjust } from '../shared/EngVar';
import { fqDisplay } from '../shared/Fuel';
import { isKg } from '../shared/Units';
import { AIR, CAS, ENG, tlaPct } from '../shared/LVars';
import { C, LSK_Y, Txt, W, el, num, show } from './RmuTune';

const BAR = { x: [62, 492], w: 22, top: 40, bot: 226, lo: 50, hi: 115 };
const ROW1 = { ign: 76, n1: 138, itt: 286, n2: 344, vib: 402, fq: 482, alt: 540, msg: 594 };
const ROW2 = { ff: 46, oilT: 104, oilP: 162, msg0: 226, dmsg: 50 };
const XL = 30, XR = W - 30, XM = W / 2;
const MSGS = ['CPCS_AUTO_FAIL', 'PITOT_S_HEAT_FAIL', 'L_AOA_FAIL', 'R_AOA_FAIL', 'BATT_1_FAIL', 'BATT_2_FAIL', 'RUDDER_LIMITED'];
const MSG_TXT: Record<string, string> = { CPCS_AUTO_FAIL: 'CPCS AUTO FAIL', PITOT_S_HEAT_FAIL: 'PITOT S HEAT FAIL', L_AOA_FAIL: 'L AOA FAIL',
  R_AOA_FAIL: 'R AOA FAIL', BATT_1_FAIL: 'BATT 1 FAIL', BATT_2_FAIL: 'BATT 2 FAIL', RUDDER_LIMITED: 'RUDDER LIMITED' };
const ORANGE = '#E8701A';

export class RmuEngine {
  public readonly g: SVGGElement;
  public page: 1 | 2 = 1;
  private p1: SVGGElement; private p2: SVGGElement;
  private p2At = 0;
  private t: Record<string, Txt> = {};
  private ptr: SVGPolygonElement[] = []; private red: SVGRectElement[] = [];
  private since: Record<string, number> = {};

  constructor(parent: SVGGElement) {
    this.g = el('g', {}, parent);
    const p1 = this.p1 = el('g', {}, this.g), p2 = this.p2 = el('g', {}, this.g);
    const T = (id: string, g: SVGGElement, x: number, y: number, size: number, fill: string, anchor = 'middle', s = ''): void => {
      this.t[id] = new Txt(g, x, y, size, fill, anchor, s);
    };
    // ---------------------------------------------------------------- page 1
    const yv = (v: number): number => BAR.bot - (v - BAR.lo) / (BAR.hi - BAR.lo) * (BAR.bot - BAR.top);
    for (let i = 0; i < 2; i++) {
      const x = BAR.x[i];
      el('rect', { x, y: yv(105), width: BAR.w, height: BAR.bot - yv(105), fill: C.grey }, p1);
      this.red.push(el('rect', { x, y: BAR.top, width: BAR.w, height: yv(105) - BAR.top, fill: ORANGE }, p1));
      const tip = i === 0 ? x - 3 : x + BAR.w + 3, base = i === 0 ? tip - 24 : tip + 24;
      this.ptr.push(el('polygon', { points: `${tip},0 ${base},-11 ${base},11`, fill: C.white }, p1));
    }
    T('ignL', p1, 180, ROW1.ign, 34, C.white, 'middle', 'IGN'); T('ignR', p1, 396, ROW1.ign, 34, C.white, 'middle', 'IGN');
    T('n1L', p1, 180, ROW1.n1, 40, C.white); T('n1', p1, XM, ROW1.n1, 36, C.white, 'middle', 'N1'); T('n1R', p1, 396, ROW1.n1, 40, C.white);
    for (const [id, y, lab] of [['itt', ROW1.itt, 'ITT'], ['n2', ROW1.n2, 'N2'], ['vib', ROW1.vib, 'VIB'], ['fq', ROW1.fq, 'FQ'], ['alt', ROW1.alt, 'ALT DP']] as [string, number, string][]) {
      T(id + 'L', p1, XL, y, 38, C.white, 'start'); T(id, p1, XM, y, 36, C.white, 'middle', lab); T(id + 'R', p1, XR, y, 38, C.white, 'end');
    }
    T('msg', p1, XM, ROW1.msg, 36, C.white, 'middle', 'MSG');
    T('more', p1, XL, LSK_Y[5] + 10, 28, C.green, 'start', 'MORE');
    // ---------------------------------------------------------------- page 2
    for (const [id, y, lab] of [['ff', ROW2.ff, 'FF'], ['oilT', ROW2.oilT, 'OIL TEMP'], ['oilP', ROW2.oilP, 'OIL PRS']] as [string, number, string][]) {
      T(id + 'L', p2, XL, y, 38, C.white, 'start'); T(id, p2, XM, y, 34, C.white, 'middle', lab); T(id + 'R', p2, XR, y, 38, C.white, 'end');
    }
    for (let k = 0; k < MSGS.length; k++) { T('m' + k, p2, XL, ROW2.msg0 + k * ROW2.dmsg, 36, C.amber, 'start'); }
    T('ret', p2, XL, LSK_Y[5] + 10, 28, C.green, 'start', 'RETURN');
  }

  /** ENGINE PG1 / PG2 from the page menu (or the automatic display) */
  public open(page: 1 | 2, now: number): void { this.page = page; this.p2At = now; }
  /** MORE (page 1) / RETURN (page 2) on LSK L6; true = handled */
  public key(k: string, now: number): boolean {
    if (k !== 'LSK_L6') { return false; }
    this.open(this.page === 1 ? 2 : 1, now);
    return true;
  }
  /** a condition held for how long (ms) - for the 20 s / 25 s / 90 s colour rules */
  private held(k: string, on: boolean, now: number): number {
    if (!on) { delete this.since[k]; return 0; }
    if (!this.since[k]) { this.since[k] = now; }
    return now - this.since[k];
  }

  public draw(now: number): void {
    if (this.page === 2 && now - this.p2At > 20000) { this.page = 1; }       // guide 15-1: page 2 returns to page 1 after 20 s
    show(this.p1, this.page === 1); show(this.p2, this.page === 2);
    const flash = Math.floor(now / 500) % 2 === 0;
    const wow = num('SIM ON GROUND', 'bool') > 0.5;
    const e = (v: string, i: number, u: string): number => num(`${v}:${i + 1}`, u);
    // RMU message list (CAS words written by CasLogic)
    const words: number[] = [];
    for (let w = 0; w < 12; w++) { words.push(num(CAS.word(w))); }
    const act = MSGS.filter(k => { const n = CAS_INDEX[k]; return n !== undefined && (words[Math.floor(n / 30)] & (1 << (n % 30))) !== 0; });
    const kg = isKg(k => num(k));                                        // v0.59: aircraft weight units (no unit label on the RMU)
    for (let i = 0; i < 2; i++) {
      const s = i === 0 ? 'L' : 'R';
      const motoring = e('GENERAL ENG STARTER', i, 'bool') > 0.5;
      const n1a = e('TURB ENG N1', i, 'percent'), n2a = e('TURB ENG N2', i, 'percent');
      const ev = engAdjust(i, {
        n1: n1a > 0.5 || !motoring ? n1a : e('TURB ENG CORRECTED N1', i, 'percent'), n2: n2a > 0.5 || !motoring ? n2a : e('TURB ENG CORRECTED N2', i, 'percent'),
        itt: e('TURB ENG ITT', i, 'celsius') + num(i === 0 ? ENG.ITT_ADD_1 : ENG.ITT_ADD_2),   // v1.83: + compressor-stall heat
        ff: e('TURB ENG FUEL FLOW PPH', i, 'pounds per hour'),
        oilT: e('GENERAL ENG OIL TEMPERATURE', i, 'celsius'), oilP: e('GENERAL ENG OIL PRESSURE', i, 'psi') });
      const starting = num(i === 0 ? ENG.START_L : ENG.START_R) > 0 || num(i === 0 ? ENG.ATS_L : ENG.ATS_R) > 0.5;
      const running = ev.n2 > 50 && !starting;
      const tla = num(i === 0 ? ENG.TLA_1 : ENG.TLA_2);
      if (this.page === 1) {
        // N1: bar + pointer + digits (Fig. 11)
        const n1 = Math.max(0, ev.n1), over = n1 > 105;
        const pv = Math.min(110, Math.max(BAR.lo, n1));
        const y = BAR.bot - (pv - BAR.lo) / (BAR.hi - BAR.lo) * (BAR.bot - BAR.top);
        this.ptr[i].setAttribute('transform', `translate(0,${y.toFixed(1)})`); this.ptr[i].setAttribute('fill', over ? C.red : C.white);
        this.red[i].setAttribute('fill', over ? C.red : ORANGE);
        this.t['n1' + s].set(Math.min(115, n1).toFixed(1), over ? C.red : C.white);
        this.t['ign' + s].set(num(i === 0 ? ENG.IGN_L : ENG.IGN_R) > 0 ? 'IGN' : '');
        // ITT (red above 920 C, 950 C during the start) / N2 (red after 20 s above 105 % or above 106 %, flashing)
        const ittLim = starting ? 950 : 920, itt = ev.itt;
        this.t['itt' + s].set(String(Math.round(Math.min(1100, itt))), itt > ittLim ? (flash ? C.red : C.black) : C.white);
        const n2 = ev.n2, n2Red = n2 > 106 || this.held('n2' + s, n2 > 105, now) > 20000;
        this.t['n2' + s].set(Math.max(0, Math.min(115, n2)).toFixed(1), n2Red ? (flash ? C.red : C.black) : C.white);
        const vib = num(i === 0 ? 'L:DO328_ENG_VIB_L' : 'L:DO328_ENG_VIB_R');
        this.t['vib' + s].set(vib > 0.01 ? Math.min(5, vib).toFixed(1) : '- - - -', vib > 0.9 ? C.amber : C.white);
        const fqd = fqDisplay(i, k => num(k), kg);                        // v0.54: gauged / calculated 'C' / dashes (FqLogic)
        this.t['fq' + s].set(fqd.txt, fqd.amber ? C.amber : C.white);
      } else {
        this.t['ff' + s].set(String(kg ? Math.round(ev.ff * 0.45359237 / 5) * 5 : Math.round(ev.ff / 10) * 10));
        // oil temperature / pressure digits: MFD ENGINE page rules (TMJ 77 3.7 / 3.8; colours only with the engine running or starting)
        const oT = ev.oilT, oP = ev.oilP;
        let tc = C.white;
        if (running) {
          const tHi = this.held('oTh' + s, oT > 135.5 && oT <= 143.5, now);
          if (oT < 16.5 && tla > tlaPct(31.5)) { tc = oT < -40.5 || wow ? C.red : C.amber; }
          else if (oT < -40.5 || oT > 143.5) { tc = C.red; } else if (oT > 135.5) { tc = tHi > 90000 ? C.red : C.amber; }
        } else { this.held('oTh' + s, false, now); }
        this.t['oilT' + s].set(String(Math.round(Math.max(-54, Math.min(150, oT)))), tc);
        let pc = C.white;
        const pLo = this.held('oPl' + s, running && oP < 10.5, now), pMid = this.held('oPm' + s, running && oP >= 10.5 && oP < 20.5, now);
        const pHi = this.held('oPh' + s, running && oP > 110 && oP <= 220, now);
        if (starting && oP < 36 && ev.n2 > 5) { pc = C.amber; }
        else if (running) {
          if (oP < 10.5) { pc = pLo > 25000 ? C.red : C.amber; } else if (oP < 20.5) { pc = pMid > 90000 ? C.red : C.amber; }
          else if (oP < 36) { pc = C.amber; } else if (oP > 220) { pc = C.red; } else if (oP > 110) { pc = pHi > 90000 && oT > 16 ? C.red : C.amber; }
        }
        this.t['oilP' + s].set(String(Math.round(Math.max(0, Math.min(120, oP)))), pc);
      }
    }
    if (this.page === 1) {
      const ca = num(AIR.CAB_ALT), ph = Math.round(num(AIR.CPCS_PHASE));
      if (ph === 5 || ph === 6) { this.t.altL.set('-----', C.white); this.t.altR.set('---'); }   // v0.50: dashes in manual mode (T-AC p82, F-AC p13)
      else { this.t.altL.set(String(Math.round(ca / 10) * 10), ca > 9500 ? C.red : C.white); this.t.altR.set(num(AIR.DP).toFixed(1)); }
      this.t.msg.set(act.length ? 'MSG' : '');
    } else {
      for (let k = 0; k < MSGS.length; k++) { this.t['m' + k].set(k < act.length ? MSG_TXT[act[k]] : ''); }
    }
  }
}
