/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - Astrotech LC-60 chronometers 1MT (captain, ?Index=1) and 11MT (F/O, ?Index=2) on the glareshield (v0.19, 2026-10-07).
// Sources: LC-60 data sheet (AvtechTyee): LT (12/24 h) and UTC clock, 100 h stopwatch (SW, stop / restart / reset), 100 h flight timer
// started and stopped by an external input, resets on power-up, presettable down counter (DC) with alarm output, date; negative-image
// LCD (white digits on black), lit from the panel dimming circuit.  TMJ Ind. & Rec. 4: dichroic LCD, 6 digits (h m s; month day year
// in DATE), annunciators LT UTC FLIGHT SW DC DATE; flight time starts at take-off (landing-gear proximity relays 33GA / 34GA);
// lighting = INSTRUMENTS 15LF lower milled knob; power 28 VDC (CB 2MT 'CLOCK 1' on the overhead, A4 / 12MT), keep-alive battery.
// Raster 640 x 241 px over the 45.1 x 17.0 mm LCD (build_glare.py v5 UV 0-1); digit / annunciator positions from the data-sheet face
// drawing.  Button operation is not in the sources - INFERRED and kept simple:
//   MODE        UTC -> LT -> DATE -> FLIGHT -> SW -> DC -> UTC.  In the DC set mode: next field (h -> m -> s -> done).
//   START/STOP  SW: run / stop.  DC: run / stop; in the set mode: + 1 on the flashing field.
//   RESET       SW: zero (and stop).  DC: running -> stop and reload the preset; stopped -> enter the set mode (hours flash).
//               Any key silences a down-counter alarm.  UTC / LT / DATE / FLIGHT: no effect (time and date come from the sim).
// Buttons: L:DO328_CHR<n>_RESET / _MODE / _SS = 1 from the model click spots (make_cfg chrono_components, also the push animation);
// the gauge acts on the rising edge and drops the L:var after 0.2 s.  Outputs: L:DO328_CHR<n>_ALARM (down counter at 0), _DISP_MODE.
const W = 640, H = 241;
const NS = 'http://www.w3.org/2000/svg';
const MODES = ['UTC', 'LT', 'DATE', 'FLIGHT', 'SW', 'DC'] as const;
type Mode = typeof MODES[number];
/** annunciator label centres on the LCD (face drawing), order as printed: LT UTC FLIGHT SW DC DATE */
const ANN: [Mode, number][] = [['LT', 0.060], ['UTC', 0.185], ['FLIGHT', 0.345], ['SW', 0.515], ['DC', 0.683], ['DATE', 0.865]];
/** digit left edges (x / W) and colon centres from the face drawing (LCD 472 px wide, x0 = 112) */
const DIG_X = [0.049, 0.197, 0.364, 0.511, 0.682, 0.831], COLON_X = [0.325, 0.646];
const SEG: Record<string, string> = { '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
  '8': 'abcdefg', '9': 'abcdfg', '-': 'g', ' ': '' };
const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const pad2 = (v: number): string => (v < 10 ? '0' : '') + Math.floor(v);
function el<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag); for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); } return e;
}
/** hh:mm:ss of a duration in seconds, capped at 99:59:59 (100 h capacity) */
function hms(s: number): [number, number, number] { s = Math.max(0, Math.min(359999, Math.floor(s))); return [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60]; }

class Do328Chrono extends BaseInstrument {
  private idx = 1; private idxKnown = false;
  private last = 0;
  private segs: SVGPolygonElement[][] = []; private colons: SVGCircleElement[] = []; private anns: SVGTextElement[] = [];
  private root!: SVGGElement;
  private cache = '';
  // state
  private mode: Mode = 'UTC';
  private powered = false; private poweredAt = 0;
  private flightT = 0; private flightRun = false;
  private swT = 0; private swRun = false;
  private dcPreset = 0; private dcT = 0; private dcRun = false; private alarm = false;
  private setField = -1;                                  // DC set mode: 0 hours, 1 minutes, 2 seconds; -1 off
  private lastAbs = -1;
  private btn: Record<string, { prev: boolean; t: number }> = { RESET: { prev: false, t: 0 }, MODE: { prev: false, t: 0 }, SS: { prev: false, t: 0 } };

  get templateID(): string { return 'Do328Chrono'; }
  get isInteractive(): boolean { return false; }
  /** the clock decides itself from its bus (keep-alive battery: time keeps running unpowered) */
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const host = ((this as unknown as HTMLElement).querySelector('#InstrumentContent') || this) as HTMLElement;
    const svg = el('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` }); svg.style.position = 'absolute'; svg.style.left = '0'; svg.style.top = '0';
    host.appendChild(svg as unknown as Node);
    el('rect', { x: 0, y: 0, width: W, height: H, fill: '#000' }, svg);
    this.root = el('g', { transform: 'skewX(-7)' }, svg);         // italic 7-segment digits (face drawing)
    const dh = 0.47 * H, dw = 0.104 * W, t = 0.085 * dw + 4, y0 = 0.17 * H;
    for (const xn of DIG_X) {
      const x = xn * W + 18, S: SVGPolygonElement[] = [];
      const hseg = (yy: number): SVGPolygonElement => el('polygon', { points: [[x + t * 0.6, yy], [x + t * 1.1, yy - t / 2], [x + dw - t * 1.1, yy - t / 2], [x + dw - t * 0.6, yy], [x + dw - t * 1.1, yy + t / 2], [x + t * 1.1, yy + t / 2]].map(p => p.join(',')).join(' '), fill: '#fff' }, this.root);
      const vseg = (xx: number, ya: number, yb: number): SVGPolygonElement => el('polygon', { points: [[xx, ya + t * 0.6], [xx + t / 2, ya + t * 1.1], [xx + t / 2, yb - t * 1.1], [xx, yb - t * 0.6], [xx - t / 2, yb - t * 1.1], [xx - t / 2, ya + t * 1.1]].map(p => p.join(',')).join(' '), fill: '#fff' }, this.root);
      const ym = y0 + dh / 2, yb = y0 + dh;
      S.push(hseg(y0), vseg(x + dw - t / 2, y0, ym), vseg(x + dw - t / 2, ym, yb), hseg(yb), vseg(x + t / 2, ym, yb), vseg(x + t / 2, y0, ym), hseg(ym));   // a b c d e f g
      this.segs.push(S);
    }
    for (const cx of COLON_X) {
      for (const yy of [0.33, 0.52]) { this.colons.push(el('circle', { cx: cx * W + 18, cy: y0 + dh * yy * 1.55 - 0.05 * H, r: t * 0.55, fill: '#fff' }, this.root)); }
    }
    for (const [label, xn] of ANN) {
      const tx = el('text', { x: xn * W, y: 0.86 * H, fill: '#fff', 'font-family': 'Arial Narrow, Arial, sans-serif', 'font-size': 0.13 * H,
        'font-weight': 'bold', 'text-anchor': 'middle', 'dominant-baseline': 'central' }, svg);
      tx.textContent = label; this.anns.push(tx);
    }
  }

  private resolveIdx(): void {
    let idx = 1;
    try { idx = this.instrumentIndex; } catch (e) { /* 1 */ }
    const m = /[?&]Index=(\d+)/i.exec((this as unknown as HTMLElement).getAttribute('Url') || '');
    if (m) { idx = parseInt(m[1], 10); }
    this.idx = idx === 2 ? 2 : 1; this.idxKnown = true;
  }
  private lv(k: string): string { return `L:DO328_CHR${this.idx}_${k}`; }

  /** rising edge of a momentary L:var; drops it after 0.2 s so the cap springs back */
  private pressed(k: 'RESET' | 'MODE' | 'SS', now: number): boolean {
    const b = this.btn[k], on = num(this.lv(k)) > 0.5;
    let edge = false;
    if (on && !b.prev) { edge = true; b.t = now; }
    b.prev = on;
    if (on && now - b.t > 200) { setL(this.lv(k), 0); b.prev = false; }
    return edge;
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 100) { return; }
    this.last = now;
    if (!this.idxKnown) { this.resolveIdx(); }
    // ---- time base: sim absolute time (stops with the pause, follows the sim rate)
    const abs = num('E:ABSOLUTE TIME', 'seconds'); let dt = this.lastAbs < 0 ? 0 : abs - this.lastAbs; this.lastAbs = abs;
    if (dt < 0 || dt > 60) { dt = 0; }                    // slew / time change (sim rates up to x128 at 10 Hz pass)
    // ---- power: DC BUS 1 + CB A4 'CLOCK 1' (captain), DC BUS 2 (F/O, CB 12MT not on the overhead panel)
    const bus = num(`ELECTRICAL BUS VOLTAGE:${this.idx === 1 ? 8 : 9}`, 'volts');
    const cbIn = this.idx !== 1 || num('L:DO328_OH_CB_A4') < 0.5;
    const pw = bus > 18 && cbIn;
    if (pw && !this.powered) { this.poweredAt = now; this.flightT = 0; this.flightRun = false; }   // flight timer resets on power-up
    this.powered = pw;
    // ---- counters run on the keep-alive battery too
    const air = num('SIM ON GROUND', 'bool') < 0.5;
    if (pw) { this.flightRun = air; }                     // started at take-off, stopped at touchdown (gear relays need power)
    if (this.flightRun) { this.flightT += dt; }
    if (this.swRun) { this.swT += dt; }
    if (this.dcRun) {
      this.dcT -= dt;
      if (this.dcT <= 0) { this.dcT = 0; this.dcRun = false; this.alarm = true; }
    }
    // ---- buttons (only with power - the keys work through the display processor)
    const r = this.pressed('RESET', now), md = this.pressed('MODE', now), ss = this.pressed('SS', now);
    if (pw && (r || md || ss)) {
      if (this.alarm) { this.alarm = false; }
      else if (this.setField >= 0) {
        if (md) { this.setField++; if (this.setField > 2) { this.setField = -1; this.dcT = this.dcPreset; } }
        if (ss) {
          const [h, m, s] = hms(this.dcPreset);
          const v = [h, m, s]; v[this.setField] = (v[this.setField] + 1) % (this.setField === 0 ? 100 : 60);
          this.dcPreset = v[0] * 3600 + v[1] * 60 + v[2];
        }
        if (r) { this.dcPreset = 0; }
      } else {
        if (md) { this.mode = MODES[(MODES.indexOf(this.mode) + 1) % MODES.length]; }
        if (this.mode === 'SW') {
          if (ss) { this.swRun = !this.swRun; }
          if (r) { this.swRun = false; this.swT = 0; }
        } else if (this.mode === 'DC') {
          if (ss && (this.dcT > 0 || this.dcPreset > 0)) { if (this.dcT <= 0) { this.dcT = this.dcPreset; } this.dcRun = !this.dcRun; }
          if (r) { if (this.dcRun) { this.dcRun = false; this.dcT = this.dcPreset; } else { this.setField = 0; } }
        }
      }
    }
    setL(this.lv('ALARM'), this.alarm ? 1 : 0); setL(this.lv('DISP_MODE'), MODES.indexOf(this.mode));
    // ---- display
    const flash = Math.floor(now / 400) % 2 === 0;
    let txt = '      ', colons = false, ann = '', bright = 1;
    if (pw) {
      const dim = num('L:DO328_OH_DIM_INSTR_1_INNER');
      bright = 0.45 + 0.55 * Math.max(0, Math.min(100, dim)) / 100;   // backlight (negative LCD: some light always needed); v0.33c no photocell
      if (now - this.poweredAt < 1500) { txt = '888888'; colons = true; ann = 'ALL'; }
      else {
        ann = this.mode; colons = true;
        let v: [number, number, number] = [0, 0, 0];
        if (this.mode === 'UTC') { v = hms(num('E:ZULU TIME', 'seconds') % 86400); }
        else if (this.mode === 'LT') { v = hms(num('E:LOCAL TIME', 'seconds') % 86400); }
        else if (this.mode === 'DATE') {
          v = [num('E:ZULU MONTH OF YEAR', 'number'), num('E:ZULU DAY OF MONTH', 'number'), num('E:ZULU YEAR', 'number') % 100]; colons = false;
        } else if (this.mode === 'FLIGHT') { v = hms(this.flightT); }
        else if (this.mode === 'SW') { v = hms(this.swT); }
        else { v = hms(this.setField >= 0 ? this.dcPreset : this.dcT); }
        let s = v.map(pad2).join('');
        if (this.mode === 'DC' && this.setField >= 0 && !flash) { s = s.split('').map((c, i) => (Math.floor(i / 2) === this.setField ? ' ' : c)).join(''); }
        if (this.alarm && !flash) { s = '      '; }
        txt = s;
      }
    }
    const key = `${txt}|${colons}|${ann}|${bright.toFixed(2)}`;
    if (key === this.cache) { return; }
    this.cache = key;
    for (let i = 0; i < 6; i++) {
      const on = SEG[txt.charAt(i)] || '';
      'abcdefg'.split('').forEach((k, j) => { this.segs[i][j].setAttribute('fill-opacity', on.indexOf(k) >= 0 ? String(bright) : '0'); });
    }
    this.colons.forEach(c => c.setAttribute('fill-opacity', colons ? String(bright) : '0'));
    this.anns.forEach((a, i) => a.setAttribute('fill-opacity', ann === 'ALL' || ann === ANN[i][0] ? String(bright) : '0'));
  }
}

registerInstrument('do328-chrono', Do328Chrono as unknown as CustomElementConstructor);

export {};   // module scope (tsc: the gauges are separate bundles)
