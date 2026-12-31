/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - Honeywell CD-850 clearance-delivery control display head ('standby radio') on the centre panel (v0.22, 2026-10-07).
// the author: "Standby radio is ready for glass and coding".  Source: PRIMUS II pilot's guide A28-1146-121 ch. 13 (figs 13-2..13-4, 8.33 /
// 25 kHz version in 25 kHz operation): 'can be used before engine start for initial communications with low power drain ... a
// stand-alone control unit or a back-up third control'; LCD (white segments on black) with the system annunciator 123, COM / NAV
// labels, tuning cursor (lighted triangle, moved by the transfer key), COM frequency (last digit removed in 25 kHz operation: 127.025
// shows 127.02), AUDIO / TX / SQ / EMRG annunciators, NAV frequency; keys: transfer, EMRG (normal / emergency mode), NAV AUDIO
// (alternate action), SQ (alternate action); concentric TUNE knob.  Power: ESSENTIAL bus, CB B19 'CLR DLY HEAD' (handout CB panel).
// Installation (INFERRED): connected to system 1 (COM 1 / NAV 1) - it tunes the sim's COM 1 / NAV 1 ACTIVE frequencies directly in both
// modes (the RMU lock-out in EMRG mode is not modelled); outer knob 1 MHz (COM 118-136, NAV 108-117, wrap), inner knob 25 kHz (COM) /
// 50 kHz (NAV); NAV AUDIO = the sim's NAV 1 ident audio; SQ = annunciator only (no squelch in the sim); TX = COM 1 selected and the
// pilot transmitting.  Raster 640 x 324 px over the 50.7 x 25.7 mm LCD (build_mainpanel.py v2.3 UV 0-1); layout from fig. 13-4.
// Inputs (model clicks, make_cfg cdh_components): L:DO328_CDH_XFER_P / _EMRG_P / _NAVAUD_P / _SQ_P = 1 (momentary, dropped here after
// 0.2 s, also the push animations), L:DO328_CDH_TUNE_O / _TUNE_I = detent counters (+1 CW, -1 CCW; the knob animations use them
// modulo 24).  State: L:DO328_CDH_CURSOR (0 COM, 1 NAV), L:DO328_CDH_EMRG, L:DO328_CDH_SQ.
// v0.78 (RM-855 / 8.33 kHz pass): the 8.33 / 25 kHz version follows COM 1's spacing (L:DO328_COM1_833, set on the RMU SYSTEM SELECT
// page): NARROW = fig. 13-3, a sixth COM digit ('An additional digit is added to the COM frequency display') and the RMU's 8.33 kHz
// channel steps (RmuTune.stepCom: .005 with .020 / .045 / .070 / .095 skipped, fast .050); WIDE = fig. 13-4 as before.
import { comNarrow, KnobRate, stepCom } from '../rmu/RmuTune';
const W = 640, H = 324;
const NS = 'http://www.w3.org/2000/svg';
const FX = (x: number): number => (x - 562) / 333 * W;          // fig. 13-4 LCD pixels -> page
const FY = (y: number): number => (y - 494) / 164 * H;
const SEG: Record<string, string> = { '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
  '8': 'abcdefg', '9': 'abcdfg', '-': 'g', ' ': '' };
const LV = { XFER: 'L:DO328_CDH_XFER_P', EMRG_P: 'L:DO328_CDH_EMRG_P', NAVAUD: 'L:DO328_CDH_NAVAUD_P', SQ_P: 'L:DO328_CDH_SQ_P',
  TO: 'L:DO328_CDH_TUNE_O', TI: 'L:DO328_CDH_TUNE_I', CURSOR: 'L:DO328_CDH_CURSOR', EMRG: 'L:DO328_CDH_EMRG', SQ: 'L:DO328_CDH_SQ', CB: 'L:DO328_OH_CB_B19' };
const BUS_ESS = 10;                                             // ElecTopology BUS.ESS_BUS
const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
function el<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag); for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); } return e;
}

class Do328Cdh extends BaseInstrument {
  private built = false; private last = 0; private shown = '';
  private root!: SVGGElement;
  private com: SVGPolygonElement[][] = []; private nav: SVGPolygonElement[][] = []; private dots: SVGCircleElement[] = [];
  private curC!: SVGPolygonElement; private curN!: SVGPolygonElement;
  private txt: Record<string, SVGTextElement> = {};
  private btn: Record<string, { prev: boolean; t: number }> = {};
  private cnt: Record<string, number> = {};
  private poweredAt = -1;
  private brt = '';
  private kr = new KnobRate();

  get templateID(): string { return 'Do328Cdh'; }
  get isInteractive(): boolean { return false; }
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const host = ((this as unknown as HTMLElement).querySelector('#InstrumentContent') || this) as HTMLElement;
    const svg = el('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` }); svg.style.position = 'absolute'; svg.style.left = '0'; svg.style.top = '0';
    host.appendChild(svg as unknown as Node);
    el('rect', { x: 0, y: 0, width: W, height: H, fill: '#000' }, svg);
    this.root = el('g', {}, svg);
  }

  /** a row of 7-segment digits; returns the segment polygons per digit (a..g) */
  private digits(x0: number, y0: number, dw: number, dh: number, n: number, dp: number): SVGPolygonElement[][] {
    const out: SVGPolygonElement[][] = []; const t = dh * 0.12, sk = dh * 0.10;     // stroke, italic skew
    for (let i = 0; i < n; i++) {
      const x = x0 + i * dw * 1.28 + (i >= dp ? dw * 0.35 : 0); const ym = y0 + dh / 2;
      const P = (pts: number[][]): SVGPolygonElement => el('polygon', { points: pts.map(p => [p[0] + sk * (1 - (p[1] - y0) / dh), p[1]].map(v => v.toFixed(1)).join(',')).join(' '), fill: '#fff' }, this.root);
      const hs = (yy: number): SVGPolygonElement => P([[x + t * 0.6, yy], [x + t * 1.1, yy - t / 2], [x + dw - t * 1.1, yy - t / 2], [x + dw - t * 0.6, yy], [x + dw - t * 1.1, yy + t / 2], [x + t * 1.1, yy + t / 2]]);
      const vs = (xx: number, ya: number, yb: number): SVGPolygonElement => P([[xx, ya + t * 0.6], [xx + t / 2, ya + t * 1.1], [xx + t / 2, yb - t * 1.1], [xx, yb - t * 0.6], [xx - t / 2, yb - t * 1.1], [xx - t / 2, ya + t * 1.1]]);
      out.push([hs(y0), vs(x + dw, y0, ym), vs(x + dw, ym, y0 + dh), hs(y0 + dh), vs(x, ym, y0 + dh), vs(x, y0, ym), hs(ym)]);
    }
    return out;
  }

  private build(): void {
    const lab = (k: string, s: string, x: number, y: number, size: number, anchor = 'start'): void => {
      const t = el('text', { x, y, fill: '#fff', 'font-family': 'Arial, sans-serif', 'font-weight': 'bold', 'font-size': size, 'text-anchor': anchor,
        'dominant-baseline': 'central' }, this.root);
      t.textContent = s; this.txt[k] = t;
    };
    lab('sys', '1', FX(577), FY(514), 30); lab('COM', 'COM', FX(577), FY(540), 27); lab('NAV', 'NAV', FX(577), FY(638), 27);
    lab('AUDIO', 'AUDIO', FX(640), FY(588), 27); lab('TX', 'TX', FX(723), FY(588), 27); lab('SQ', 'SQ', FX(759), FY(588), 27);
    lab('EMRG', 'EMRG', FX(815), FY(588), 27);
    const tri = (y: number): SVGPolygonElement => el('polygon', { points: `${FX(645)},${FY(y - 12)} ${FX(664)},${FY(y)} ${FX(645)},${FY(y + 12)}`, fill: '#fff' }, this.root);
    this.curC = tri(549); this.curN = tri(627);
    // v0.78: digit width so the NARROW sixth COM digit (fig. 13-3) ends 12 px inside the LCD (was the fig. 13-4 five-digit span, -3 %)
    const dh0 = FY(572) - FY(528), dw = Math.min((FX(855) - FX(690)) / (5 * 1.28 + 0.35 - 0.28), (W - 12 - FX(690) - dh0 * 0.16) / (5 * 1.28 + 0.35 + 1));
    this.com = this.digits(FX(690), FY(528), dw, FY(572) - FY(528), 6, 3);            // v0.78: sixth digit = NARROW only (fig. 13-3)
    this.nav = this.digits(FX(690), FY(607), dw, FY(650) - FY(607), 5, 3);
    for (const [y, h] of [[FY(572), 0], [FY(650), 1]]) {
      this.dots.push(el('circle', { cx: FX(690) + 3 * dw * 1.28 - dw * 0.05, cy: y - 2, r: dw * 0.11, fill: '#fff' }, this.root)); void h;
    }
    this.built = true;
  }

  /** rising edge of a momentary model-click L:var (dropped after 0.2 s) */
  private pressed(name: string, now: number): boolean {
    const b = this.btn[name] || (this.btn[name] = { prev: false, t: 0 });
    const on = num(name) > 0.5; let edge = false;
    if (on && !b.prev) { edge = true; b.t = now; }
    if (on && now - b.t > 200) { setL(name, 0); }
    b.prev = on; return edge;
  }
  /** detent steps since the last update from a knob counter */
  private steps(name: string): number {
    const v = Math.round(num(name)); if (this.cnt[name] === undefined) { this.cnt[name] = v; return 0; }
    const d = v - this.cnt[name]; this.cnt[name] = v; return Math.max(-12, Math.min(12, d));
  }

  private tune(nav: boolean, dMHz: number, dStep: number, now: number): void {
    const cur = num(nav ? 'NAV ACTIVE FREQUENCY:1' : 'COM ACTIVE FREQUENCY:1', 'MHz');
    if (!(cur > 100)) { return; }
    const fast = this.kr.fast(now, dStep);
    if (!nav) { SimVar.SetSimVarValue('K:COM_RADIO_SET_HZ', 'Hz', Math.round(stepCom(cur, dMHz, dStep, comNarrow(1), fast) * 1e6)); return; }
    const lo = nav ? 108 : 118, hi = nav ? 117 : 136, step = nav ? 0.05 : 0.025, nSteps = Math.round(1 / step);
    let mhz = Math.floor(cur + 1e-6), k = Math.round((cur - mhz) / step) % nSteps;
    mhz = lo + ((mhz - lo + dMHz) % (hi - lo + 1) + (hi - lo + 1)) % (hi - lo + 1);
    k = ((k + dStep) % nSteps + nSteps) % nSteps;
    const hz = Math.round((mhz + k * step) * 1e6);
    SimVar.SetSimVarValue(nav ? 'K:NAV1_RADIO_SET_HZ' : 'K:COM_RADIO_SET_HZ', 'Hz', hz);
  }

  private show(dig: SVGPolygonElement[][], s: string, on: boolean): void {
    for (let i = 0; i < dig.length; i++) {
      const segs = on ? (SEG[s[i]] || '') : '';
      'abcdefg'.split('').forEach((c, j) => { dig[i][j].setAttribute('fill-opacity', segs.indexOf(c) >= 0 ? '1' : '0'); });
    }
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 50) { return; }
    this.last = now;
    if (!this.built) { this.build(); }
    const pwr = num(`ELECTRICAL BUS VOLTAGE:${BUS_ESS}`, 'volts') > 18 && num(LV.CB) < 0.5;
    // keys / knobs act only with power (the momentary L:vars are dropped either way: the push animation returns)
    const xfer = this.pressed(LV.XFER, now), emrg = this.pressed(LV.EMRG_P, now), aud = this.pressed(LV.NAVAUD, now), sq = this.pressed(LV.SQ_P, now);
    const dO = this.steps(LV.TO), dI = this.steps(LV.TI);
    if (pwr) {
      if (this.poweredAt < 0) { this.poweredAt = now; }
      const navCur = num(LV.CURSOR) > 0.5;
      if (xfer) { setL(LV.CURSOR, navCur ? 0 : 1); }
      if (emrg) { setL(LV.EMRG, num(LV.EMRG) > 0.5 ? 0 : 1); }
      if (sq) { setL(LV.SQ, num(LV.SQ) > 0.5 ? 0 : 1); }
      if (aud) { SimVar.SetSimVarValue('K:RADIO_VOR1_IDENT_TOGGLE', 'number', 0); }
      if (dO || dI) { this.tune(navCur, dO, dI, now); }
    } else { this.poweredAt = -1; }
    // ---- draw
    const test = pwr && now - this.poweredAt < 2000;                 // power-up: all segments for 2 s (ESTIMATED)
    const com = num('COM ACTIVE FREQUENCY:1', 'MHz'), nav = num('NAV ACTIVE FREQUENCY:1', 'MHz');
    const nar = comNarrow(1);
    const comS = nar ? com.toFixed(3).replace('.', '') : (Math.floor(com * 100 + 1e-6) / 100).toFixed(2).replace('.', '') + ' ';   // 127.025 -> 12702 (WIDE: last digit removed)
    const navS = nav.toFixed(2).replace('.', '');
    const navCur = num(LV.CURSOR) > 0.5;
    const ann = {
      sys: pwr, COM: pwr, NAV: pwr, AUDIO: pwr && (test || num('NAV SOUND:1', 'bool') > 0.5),
      TX: pwr && (test || (num('PILOT TRANSMITTING', 'bool') > 0.5 && num('COM TRANSMIT:1', 'bool') > 0.5)),
      SQ: pwr && (test || num(LV.SQ) > 0.5), EMRG: pwr && (test || num(LV.EMRG) > 0.5),
    } as Record<string, boolean>;
    // LCD backlight = INSTRUMENTS dimmer (as the chronometers); v0.33c no photocell (material: night level x the sim's day multiplier)
    const brt = (0.45 + 0.55 * Math.max(0, Math.min(100, num('L:DO328_OH_DIM_INSTR_1_INNER'))) / 100).toFixed(3);
    if (brt !== this.brt) { this.brt = brt; this.root.setAttribute('opacity', brt); }
    const key = [pwr, test, comS, navS, navCur, Object.keys(ann).map(k => ann[k] ? 1 : 0).join('')].join('|');
    if (key === this.shown) { return; }
    this.shown = key;
    this.show(this.com, test ? '888888' : comS, pwr && comS.length === 6);
    this.show(this.nav, test ? '88888' : navS, pwr && navS.length === 5);
    this.dots.forEach(d => d.setAttribute('fill-opacity', pwr ? '1' : '0'));
    this.curC.setAttribute('fill-opacity', pwr && (test || !navCur) ? '1' : '0');
    this.curN.setAttribute('fill-opacity', pwr && (test || navCur) ? '1' : '0');
    for (const k of Object.keys(this.txt)) { this.txt[k].setAttribute('fill-opacity', ann[k] ? '1' : '0'); }
    if (this.txt.sys) { this.txt.sys.textContent = test ? '123' : '1'; }
  }
}

registerInstrument('do328-cdh', Do328Cdh as unknown as CustomElementConstructor);

export {};   // module scope (tsc: the gauges are separate bundles)
