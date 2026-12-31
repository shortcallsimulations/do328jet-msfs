/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
import { daylight } from '../shared/Daylight';
// DO328JET - standby instruments on the centre panel.  One gauge, two faces (panel.cfg ?Index=):
//   1 = standby horizon 1FM ($STBY_ADI) = L3 AI-330K (P/N 501-1568-10, no inclinometer), 2 = standby altimeter / airspeed indicator 1FB
//   ($STBY_ALT) = Smiths WL101AMS1.  512 x 512 px.
// v0.89 (2026-10-20, the author: 'high detail pass on both instruments ... our standby attitude indicator is the one without the built
// inclinometer' + product photos of both units; ball choice 'Curved ball in a deep well'):
//   * ADI: the page is the BALL only - it is mapped (planar, u -> F/O side, v up) onto CKPT_StbyADI_Dial, now a spherical cap that
//     stands in a deep well (build_mainpanel stby v3); the mask, roll scale, fixed index, miniature airplane and the OFF flag are 3D
//     parts in front of it.  R = 256 px = the 24.5 mm ball aperture.  Pitch marks per the product photo: 10 deg = 0.306 R, 30 deg at the
//     aperture edge (0.0325 R / deg), long lines at 10s (half-width 0.31-0.33 R) with labels at 0.43 R, short at 5s; dark ink on the sky,
//     white on the ground, light horizon band.  Roll pointer on the roll gimbal (rotates, does not pitch).  No inclinometer.  The OFF
//     flag is the model's node CKPT_StbyADI_Flag (clip stby_adi_flag <- L:DO328_STBY_ADI_FLAG 0 hidden .. 100 in view, swing timed here).
//   * ALT/IAS face re-laid on the WL101 photo (R = 256 px = the 36 mm window): scale centre 0.385 R above the dial centre, ticks
//     0.46 / 0.51 - 0.548 R, numerals at 0.413 R, '100 FEET' and the 'MB' / 'IN HG' / 'KNOTS' legends blue, white pointer with a broad
//     arrow head on a dark hub (no tail), counter window [green 10 000 flag][1 000 (taller box)][100]00 in one white outline, MB / IN HG counters with the units
//     digit on a smaller rolling drum, IN HG index, divider 0.196 R below the centre, ONE airspeed window (-0.50 .. +0.54 R); the red /
//     white stripes at its left end are the END OF THE DRUM (the author 2026-10-20: 'not an unpowered flag. It's just the end of the drum') -
//     painted below 0 kt with the scale's top end (400) beyond them, they scroll out to the left with speed; drum '0' at the index at rest, 60 / 80 / 100 ... every 20 kt, 5 kt ticks (0 - 60 kt
//     compressed into 0.145 R as on the photo, 0.01725 R / kt above), fixed index under the window, 'IAS' white / 'KNOTS' blue.
// v0.89b (the author, sim 2026-10-20: 'standby gauges shouldn't be "off" they are analog so should always be showing something', 'flag takes a
// while to go away'): (1) the printed faces are lit by DAYLIGHT, not by power - face level = max(STBY lights, 0.8 x daylight(), 0.2);
// daylight() = sun elevation ramp at the aircraft (shared/Daylight.ts, -6 .. +8 deg, computed every frame - no cache, so the time
// slider shows no lag).  By day an unpowered / unlit dial now reads like the powered one with the STBY dimmer at its 80 default; at night
// nothing changes (lights, else the 0.2 floor).  (2) the OFF flag is a POWER monitor: in view without power, gone ~0.8 s after power
// returns (was: until the rotor reached 60 % speed, ~27 s); the ball still erects slowly (or PULL TO CAGE).
// Earlier sources (v0.20): TMJ Navigation 2.6 (stby ALT/IAS 1FB, Fig. 6) and Navigation 5 (stby horizon 1FM, Fig. 22); UHQ cockpit photo.
// ESTIMATED / INFERRED (no source): gyro spin-up 45 s / run-down 4 min, OFF flag = power monitor (v0.89b), erection 6 deg/min,
// caging to the case (0 / 0) while the knob is pulled; drum scale between 0 and 60 kt; without the vibrator the altitude mechanism sticks
// (moves in ~25 ft jumps) - there is no vibrator flag on the face (DO328_STBY_ALT_OFF is only a status output).
// v0.22: an unpowered horizon rests tumbled at a random attitude on load (the author: 'out of skew before batteries on').
// L:vars: DO328_STBY_CAGE (knob pulled, set by the model click, cleared here after 1.2 s), DO328_STBY_BARO (hPa, BARO knob +-1 hPa; v0.70 +-0.01 inHg while the PFD 1 baro shows inHg),
// outputs DO328_STBY_ADI_OFF (flag in view) / DO328_STBY_ALT_OFF (vibrator unpowered), DO328_STBY_ADI_FLAG (OFF flag swing 0..100), DO328_STBY_ALT_FT.
const W = 512, CX = 256, CY = 256, R = 256;
const NS = 'http://www.w3.org/2000/svg';
const FONT = 'Roboto, Arial, sans-serif';
const BUS_EM = 11;                                          // ElecTopology BUS.EM_PWR_BUS
const CB = { ATT: 'L:DO328_OH_CB_A1', ALT: 'L:DO328_OH_CB_A2', LTS: 'L:DO328_OH_CB_A3' };
const LV = { CAGE: 'L:DO328_STBY_CAGE', BARO: 'L:DO328_STBY_BARO', ADI_OFF: 'L:DO328_STBY_ADI_OFF', ALT_OFF: 'L:DO328_STBY_ALT_OFF',
  ALT_FT: 'L:DO328_STBY_ALT_FT', DIM: 'L:DO328_OH_DIM_STBY', FLAG: 'L:DO328_STBY_ADI_FLAG' };
const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
const rad = (d: number): number => d * Math.PI / 180;
const wrap180 = (d: number): number => { d = (d + 180) % 360; if (d < 0) { d += 360; } return d - 180; };
function el<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number>, p?: Element): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag); for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
  if (p) { p.appendChild(e); } return e;
}
// v1.32 (backlog: 'standby IAS / ALT legend letters dropping out'): the sim samples this 512 px face at ~120-150 px from the seats with
// no mipmaps, so strokes thinner than ~3 texels fall between the samples and letters drop out (FEET, KNOTS, MB, IN HG, '100'; the
// thinner parts of ALT / IAS and the scale digits).  Every text gets an outline in its own colour (paint-order stroke): ~7 % of the
// size for the small legends (with bold), ~4.5 % for the digits - the letter shapes stay, the strokes get wide enough to survive.
function txt(p: Element, x: number, y: number, s: string, size: number, o: Record<string, string | number> = {}): SVGTextElement {
  const a: Record<string, string | number> = Object.assign({ x, y, fill: '#f2f2ee', 'font-family': FONT, 'font-size': size, 'font-weight': 'bold', 'text-anchor': 'middle',
    'dominant-baseline': 'central' }, o);
  const small = size < 0.07 * R;
  if (small) { a['font-weight'] = 'bold'; }
  Object.assign(a, { stroke: a.fill, 'stroke-width': (size * (small ? 0.07 : 0.045)).toFixed(2), 'stroke-linejoin': 'round', 'paint-order': 'stroke' });
  const t = el('text', a, p);
  t.textContent = s; return t;
}
const pt = (r: number, a: number, cx = CX, cy = CY): [number, number] => [cx + r * Math.sin(rad(a)), cy - r * Math.cos(rad(a))];   // a from 12 o'clock, cw
const pts = (P: [number, number][]): string => P.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');

// ------------------------------------------------------------------ standby horizon ball (R = 24.5 mm aperture)
const KP = 0.0325 * R;                                      // px per degree of pitch (product photo: 10 deg = 0.306 R, 30 deg ~0.98 R)
const BALL = 1.45 * R;                                      // v1.32: half-size of the drawn ball (the 512 px face's corners are 1.414 R out)
const SKY = '#7fc4dc', GND = '#8a4232', INK_SKY = '#1c2a3a', INK_GND = '#f4f4f0', HOR = '#ecebe4';   // product photo samples
// ------------------------------------------------------------------ altimeter / airspeed (R = 36 mm window; WL101 product photo, y down)
const AC = [CX, CY - 0.385 * R] as const;                   // altitude scale centre
const WHITE = '#f2f2ee', BLUE = '#4a83c6', GREEN = '#3cce7e';
const KT = 0.01725 * R;                                     // drum px per knot above 60 kt
const DRUM = { x0: CX - 0.50 * R, x1: CX + 0.54 * R, y0: CY + 0.306 * R, y1: CY + 0.587 * R };
const DRUM_END = { x0: -0.467 * R, x1: -0.319 * R, top: 400 };   // photo: stripes -0.467 .. -0.319 R at rest    // drum-local (0 = the 0 kt mark): stripes + the scale top beyond them
const drumX = (v: number): number => (v <= 60 ? Math.max(v, 0) / 60 * 0.145 * R : 0.145 * R + (v - 60) * KT);   // 0 at the index

class Do328Stby extends BaseInstrument {
  private idx = 1; private idxKnown = false; private built = false;
  private svg!: SVGSVGElement; private face!: SVGGElement;
  private last = 0; private lastAbs = -1;
  // ADI
  private rollG!: SVGGElement; private pitchG!: SVGGElement;
  private sky!: SVGRectElement; private gnd!: SVGRectElement; private marks: { pm: number; g: SVGGElement; on: boolean }[] = []; private dimR!: SVGRectElement;
  private spin = 0; private born = -1; private spawned = false; private dp = -2.5; private dr = 3.5; private flagA = 30; private cageT = -1; private pwrOn = -1;
  // ALT
  private ptr!: SVGGElement; private drums: SVGGElement[] = []; private drumP: number[] = []; private mb!: [SVGTextElement, SVGGElement]; private inhg!: [SVGTextElement, SVGGElement];
  private ias!: SVGGElement; private tick = 0;
  private altD = NaN; private iasD = 0; private baroKey = '';
  private op = '';

  get templateID(): string { return 'Do328Stby'; }
  get isInteractive(): boolean { return false; }
  /** both faces decide power themselves (the instruments stay readable unpowered) */
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const host = ((this as unknown as HTMLElement).querySelector('#InstrumentContent') || this) as HTMLElement;
    this.svg = el('svg', { width: W, height: W, viewBox: `0 0 ${W} ${W}` }); this.svg.style.position = 'absolute'; this.svg.style.left = '0'; this.svg.style.top = '0';
    host.appendChild(this.svg as unknown as Node);
    el('rect', { x: 0, y: 0, width: W, height: W, fill: '#000' }, this.svg);
    this.face = el('g', {}, this.svg);
    // v1.32: brightness as a black overlay over the face (was the face group's opacity, which makes Coherent draw the face into an
    // off-screen layer every frame - see buildAdi)
    this.dimR = el('rect', { x: 0, y: 0, width: W, height: W, fill: '#000', 'fill-opacity': 0 }, this.svg);
  }
  private resolveIdx(): void {
    let idx = 1;
    try { idx = this.instrumentIndex; } catch (e) { /* 1 */ }
    const m = /[?&]Index=(\d+)/i.exec((this as unknown as HTMLElement).getAttribute('Url') || '');
    if (m) { idx = parseInt(m[1], 10); }
    this.idx = idx === 2 ? 2 : 1; this.idxKnown = true;
  }

  // ================================================================== standby horizon 1FM (ball only)
  private buildAdi(): void {
    const f = this.face;
    this.rollG = el('g', {}, f);
    this.pitchG = el('g', {}, this.rollG);
    // v1.32 (the author, sim 2026-10-26: 'the standby attitude indicator still flashes too mostly when turning'): the ball was sky / ground
    // rects 8 R x 4 R (2048 x 1024 px) and 34 ladder marks over +-85 deg, all rotated with the roll gimbal inside the dimmed face group.
    // Rotated, their box grows to ~2900 px (45 deg bank) - past what Coherent renders in one layer, so the texture dropped frames
    // while banked.  Now the sky / ground rects only cover the visible circle around the window centre (BALL px, resized with the
    // pitch every update) and the ladder marks more than BALL px from the centre are hidden: everything drawn stays within ~1.5 W.
    const p = this.pitchG;
    this.sky = el('rect', { x: CX - BALL, y: CY - BALL, width: 2 * BALL, height: BALL, fill: SKY }, p);
    this.gnd = el('rect', { x: CX - BALL, y: CY, width: 2 * BALL, height: BALL, fill: GND }, p);
    el('rect', { x: CX - BALL, y: CY - 0.0125 * R, width: 2 * BALL, height: 0.025 * R, fill: HOR }, p);
    for (let pm = -85; pm <= 85; pm += 5) {
      if (pm === 0) { continue; }
      const ten = pm % 10 === 0, a = Math.abs(pm), y = CY - pm * KP, ink = pm > 0 ? INK_SKY : INK_GND;
      const hw = ten ? (a === 10 ? 0.305 * R : 0.33 * R) : 0.115 * R;
      const mg = el('g', {}, p);
      el('rect', { x: CX - hw, y: y - 0.0135 * R, width: 2 * hw, height: 0.027 * R, rx: 0.008 * R, fill: ink }, mg);
      if (ten) {
        for (const s of [-1, 1]) { txt(mg, CX + s * 0.435 * R, y + 0.004 * R, String(a), 0.165 * R, { fill: ink, 'letter-spacing': -1 }); }
      }
      this.marks.push({ pm, g: mg, on: true });
    }
    // roll pointer (white triangle on the roll gimbal, under the fixed index of the mask)
    el('polygon', { points: pts([[CX, CY - 0.985 * R], [CX - 0.075 * R, CY - 0.80 * R], [CX + 0.075 * R, CY - 0.80 * R]]),
      fill: '#f4f4f0', stroke: '#30343a', 'stroke-width': 2 }, this.rollG);
  }

  private updateAdi(dt: number, now: number, pwr: boolean): void {
    const pitch = -num('PLANE PITCH DEGREES', 'degree'), roll = -num('PLANE BANK DEGREES', 'degree');     // nose up +, right wing down +
    // v0.21 (the author: erect with no flag cold & dark): the rotor starts spun down; only a spawn with the engines running (runway / air
    // start - power may take a few ticks to appear) starts erect and up to speed
    if (this.born < 0) {                                    // v0.22: the sphere rests wherever the run-down left it
      this.born = now; this.spin = 0;
      const sg = (): number => (Math.random() < 0.5 ? -1 : 1);
      this.dp = sg() * (4 + Math.random() * 10); this.dr = sg() * (12 + Math.random() * 28);   // ESTIMATED: pitch 4-14, bank 12-40 deg
    }
    // (window 20 s like ElecLogic's spawned-running detection: a runway spawn reads N2 0 on its first ticks)
    if (!this.spawned && pwr && now - this.born < 20000 && (num('TURB ENG N2:1', 'percent') > 50 || num('TURB ENG N2:2', 'percent') > 50)) {
      this.spin = 1; this.dp = pitch; this.dr = roll; this.flagA = -42; this.spawned = true; this.pwrOn = now - 1000;
    }
    this.spin = clamp(this.spin + (pwr ? dt / 45 : -dt / 240), 0, 1);
    // caging knob: pulled while L:DO328_STBY_CAGE = 1 (model click), released here after 1.2 s
    const cage = num(LV.CAGE) > 0.5;
    if (cage && this.cageT < 0) { this.cageT = now; }
    if (cage && now - this.cageT > 1200) { setL(LV.CAGE, 0); }
    if (!cage) { this.cageT = -1; }
    if (cage) {                                             // caged to the case: sphere driven to 0 / 0 at ~60 deg/s
      const k = Math.min(1, dt * 60 / Math.max(1, Math.hypot(this.dp, wrap180(this.dr))));
      this.dp -= this.dp * k; this.dr = wrap180(this.dr) * (1 - k);
    } else if (this.spin > 0.5) {
      // gyro rigid: the sphere stays level in space (display = true attitude + error); the error erects at 6 deg/min (30 on a
      // fresh spin-up below full speed); error = last display - last true attitude, carried over to the new true attitude
      const ep = isNaN(this.pp0) ? 0 : this.dp - this.pp0, er = isNaN(this.pr0) ? 0 : wrap180(this.dr - this.pr0);
      const rate = (this.spin < 0.95 ? 0.5 : 0.1) * dt, m = Math.hypot(ep, er), s = m > rate ? (m - rate) / m : 0;
      this.dp = clamp(pitch + ep * s, -85, 85); this.dr = wrap180(roll + er * s);
    }
    // (spin <= 0.5: no rigidity - the sphere rests where it is relative to the case)
    this.pp0 = pitch; this.pr0 = roll;
    // v0.89b: the flag monitors power (relay ~0.8 s after power returns), not the rotor speed
    if (!pwr) { this.pwrOn = -1; } else if (this.pwrOn < 0) { this.pwrOn = now; }
    const off = !pwr || now - this.pwrOn < 800;
    setL(LV.ADI_OFF, off ? 1 : 0);
    this.flagA += clamp((off ? 30 : -42) - this.flagA, -150 * dt, 150 * dt);
    setL(LV.FLAG, Math.round((this.flagA + 42) / 72 * 1000) / 10);            // 0 = behind the mask, 100 = in view (3D flag)
    // ---- draw every update (v0.90c, the author: 'standby attitude indicator still black with battery off'): the old 'skip when nothing
    // moved' left an unpowered, motionless ball with no DOM change after load, and the sim never repainted the $STBY_ADI texture (black)
    // while the altimeter (drums set every update) showed - now the transforms are written every update with an invisible 0.002 px
    // alternation so the page is always dirty
    this.tick = 1 - this.tick;
    this.rollG.setAttribute('transform', `rotate(${(-this.dr).toFixed(3)} ${CX} ${CY})`);
    const po = clamp(this.dp, -89, 89) * KP;
    this.pitchG.setAttribute('transform', `translate(0 ${(po + this.tick * 0.002).toFixed(3)})`);
    // v1.32: the visible circle's centre sits at pitch-group y = CY - po; sky / ground cover it, marks beyond it hidden
    const top = CY - po - BALL, bot = CY - po + BALL;
    this.sky.setAttribute('y', Math.min(top, CY).toFixed(1)); this.sky.setAttribute('height', Math.max(0, CY - top).toFixed(1));
    this.gnd.setAttribute('height', Math.max(0, bot - CY).toFixed(1));
    for (const m of this.marks) {
      const vis = Math.abs(CY - m.pm * KP - (CY - po)) < BALL;
      if (vis !== m.on) { m.on = vis; m.g.setAttribute('display', vis ? 'inline' : 'none'); }
    }
  }
  private pp0 = NaN; private pr0 = NaN;

  // ================================================================== standby altimeter / airspeed 1FB
  /** rolling digit column (0-9, wraps), clipped to its window; hatch0 = ten-thousands drum: green square at 0 (below 10 000 ft) */
  private drum(p: Element, id: string, x0: number, y0: number, w: number, h: number, size: number, hatch0: boolean): void {
    const defs = this.svg.querySelector('defs') || el('defs', {}, this.svg);
    const cp = el('clipPath', { id }, defs); el('rect', { x: x0, y: y0, width: w, height: h }, cp);
    el('rect', { x: x0, y: y0, width: w, height: h, fill: '#000000' }, p);
    const g = el('g', { 'clip-path': `url(#${id})` }, p), col = el('g', {}, g), pitch = size * 1.3;
    for (let i = -1; i <= 11; i++) {
      const d = ((i % 10) + 10) % 10, yy = y0 + h / 2 + i * pitch;
      if (hatch0 && d === 0) { const s = Math.min(w, h) * 0.78; el('rect', { x: x0 + (w - s) / 2, y: yy - s / 2, width: s, height: s, fill: GREEN }, col); }
      else { txt(col, x0 + w / 2, yy + 1, String(d), size, { 'font-weight': 500 }); }
    }
    this.drums.push(col); this.drumP.push(pitch);
  }
  /** pressure counter: three fixed-width digits + a smaller rolling units digit (WL101 photo) */
  private baroBox(p: Element, cx: number, id: string): [SVGTextElement, SVGGElement] {
    const defs = this.svg.querySelector('defs') || el('defs', {}, this.svg);
    const x0 = cx - 0.166 * R, y0 = CY - 0.071 * R, w = 0.332 * R, h = 0.142 * R;
    el('rect', { x: x0, y: y0, width: w, height: h, fill: '#000000', stroke: '#3a3a3c', 'stroke-width': 1.5, rx: 2 }, p);
    const big = txt(p, cx - 0.04 * R, CY + 0.004 * R, '101', 0.118 * R, { 'font-weight': 500, 'letter-spacing': 1 });
    const cpi = el('clipPath', { id }, defs); el('rect', { x: x0 + 0.228 * R, y: y0 + 0.02 * R, width: 0.075 * R, height: h - 0.03 * R }, cpi);
    const ug = el('g', { 'clip-path': `url(#${id})` }, p), col = el('g', {}, ug);
    for (let i = -1; i <= 11; i++) { txt(col, x0 + 0.266 * R, CY + 0.025 * R + i * 0.13 * R, String(((i % 10) + 10) % 10), 0.098 * R, { 'font-weight': 500 }); }
    return [big, col];
  }
  private buildAlt(): void {
    const f = this.face, defs = el('defs', {}, this.svg);
    // altitude scale: 0-9 (x 100 ft), 20 ft ticks
    for (let k = 0; k < 50; k++) {
      const a = k * 7.2, maj = k % 5 === 0, p0 = pt((maj ? 0.455 : 0.505) * R, a, AC[0], AC[1]), p1 = pt(0.548 * R, a, AC[0], AC[1]);
      el('line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], stroke: WHITE, 'stroke-width': maj ? 0.02 * R : 0.011 * R }, f);
    }
    for (let d = 0; d < 10; d++) { if (d === 8) { continue; } const p = pt(0.413 * R, d * 36, AC[0], AC[1]); txt(f, p[0], p[1] + 1, String(d), 0.118 * R, { 'font-weight': 500 }); }   // '8' lies under the counter cut-out (photo)
    const y0n = AC[1] - 0.413 * R;
    txt(f, CX - 0.135 * R, y0n + 0.012 * R, '100', 0.04 * R, { fill: BLUE, 'font-weight': 500 });
    txt(f, CX + 0.135 * R, y0n + 0.012 * R, 'FEET', 0.04 * R, { fill: BLUE, 'font-weight': 500 });
    txt(f, CX, CY - 0.166 * R, 'ALT', 0.085 * R, { 'font-weight': 500, 'letter-spacing': 1 });
    // counters: [green 10 000 flag][1 000][100]00 in one outline, the 1 000 window taller (photo)
    const yc = CY - 0.553 * R, hS = 0.13 * R, hB = 0.235 * R;
    const xa = CX - 0.43 * R, xb = CX - 0.29 * R, xc = CX - 0.155 * R, xd = CX + 0.16 * R, ya = yc - hS / 2, yb = yc + hS / 2, yt = yc - hB / 2, yu = yc + hB / 2;
    const outline = `M ${xa} ${ya} H ${xb} V ${yt} H ${xc} V ${ya} H ${xd} V ${yb} H ${xc} V ${yu} H ${xb} V ${yb} H ${xa} Z`;
    el('path', { d: outline, fill: '#000000' }, f);                                   // the counter cut-out hides the scale behind it
    this.drum(f, 'stbyD10k', CX - 0.405 * R, yc - hS / 2 + 0.01 * R, 0.085 * R, hS - 0.02 * R, 0.095 * R, true);
    this.drum(f, 'stbyD1k', CX - 0.278 * R, yc - hB / 2 + 0.012 * R, 0.112 * R, hB - 0.024 * R, 0.13 * R, false);
    this.drum(f, 'stbyD100', CX - 0.141 * R, yc - hS / 2 + 0.01 * R, 0.088 * R, hS - 0.02 * R, 0.105 * R, false);
    for (const xx of [0.003, 0.103]) { txt(f, CX + xx * R, yc + 1, '0', 0.105 * R, { 'font-weight': 500 }); }
    el('path', { d: outline, fill: 'none', stroke: WHITE, 'stroke-width': 0.011 * R, 'stroke-linejoin': 'round' }, f);
    el('polygon', { points: pts([[CX - 0.10 * R, yb + 0.005 * R], [CX - 0.115 * R, yb + 0.035 * R], [CX - 0.085 * R, yb + 0.035 * R]]), fill: WHITE }, f);
    // ground pressure counters
    txt(f, CX - 0.695 * R, CY - 0.14 * R, 'MB', 0.058 * R, { fill: BLUE, 'font-weight': 500 });
    txt(f, CX + 0.67 * R, CY - 0.14 * R, 'IN HG', 0.058 * R, { fill: BLUE, 'font-weight': 500 });
    this.mb = this.baroBox(f, CX - 0.669 * R, 'stbyMbU'); this.inhg = this.baroBox(f, CX + 0.65 * R, 'stbyHgU');
    el('polygon', { points: pts([[CX + 0.645 * R, CY + 0.072 * R], [CX + 0.628 * R, CY + 0.102 * R], [CX + 0.662 * R, CY + 0.102 * R]]), fill: WHITE }, f);
    // pointer (1000 ft / rev), WL101 photo: white shaft from the hub to a broad arrow head reaching the short ticks (0.485 R), no
    // tail, dark hub
    this.ptr = el('g', {}, f);
    const tip = AC[1] - 0.485 * R, hw = 0.009 * R, hl = 0.10 * R, hh = 0.032 * R;
    el('polygon', { points: pts([[AC[0] - hw, AC[1] + 0.03 * R], [AC[0] + hw, AC[1] + 0.03 * R], [AC[0] + hw, tip + hl], [AC[0] + hh, tip + hl],
      [AC[0], tip], [AC[0] - hh, tip + hl], [AC[0] - hw, tip + hl]]), fill: '#f6f6f2', stroke: '#111', 'stroke-width': 1 }, this.ptr);
    el('circle', { cx: AC[0], cy: AC[1], r: 0.048 * R, fill: '#151515', stroke: '#3a3a3c', 'stroke-width': 1.2 }, this.ptr);
    // divider and the airspeed window (one window; drum end stripes at its left end at rest)
    const yS = CY + 0.196 * R, hx = Math.sqrt(R * R - (0.196 * R) ** 2) - 0.07 * R;
    el('line', { x1: CX - hx, x2: CX + hx, y1: yS, y2: yS, stroke: WHITE, 'stroke-width': 0.012 * R }, f);
    const cp = el('clipPath', { id: 'stbyIas' }, defs); el('rect', { x: DRUM.x0, y: DRUM.y0, width: DRUM.x1 - DRUM.x0, height: DRUM.y1 - DRUM.y0 }, cp);
    el('rect', { x: DRUM.x0, y: DRUM.y0, width: DRUM.x1 - DRUM.x0, height: DRUM.y1 - DRUM.y0, fill: '#050505' }, f);
    const ig = el('g', { 'clip-path': 'url(#stbyIas)' }, f); this.ias = el('g', {}, ig);
    const yT = DRUM.y1 - 0.02 * R;
    el('rect', { x: drumX(0) - 0.009 * R, y: yT - 0.10 * R, width: 0.018 * R, height: 0.10 * R, fill: WHITE }, this.ias);
    txt(this.ias, drumX(0), DRUM.y0 + 0.105 * R, '0', 0.118 * R, { 'font-weight': 500 });
    for (let v = 60; v <= 400; v += 5) {
      const x = drumX(v), lab = v % 20 === 0;
      el('rect', { x: x - (lab ? 0.009 : 0.0055) * R, y: yT - (lab ? 0.10 : 0.05) * R, width: (lab ? 0.018 : 0.011) * R, height: (lab ? 0.10 : 0.05) * R, fill: WHITE }, this.ias);
      if (lab) { txt(this.ias, x, DRUM.y0 + 0.105 * R, String(v), 0.118 * R, { 'font-weight': 500, 'letter-spacing': -1 }); }
    }
    // end of the drum (photo + the author): red / white diagonal stripes painted below 0 kt, the top of the scale ('400', last digit in the
    // window at rest) beyond them - all on the drum, so they scroll out to the left as the speed rises
    const fw = DRUM_END.x1 - DRUM_END.x0, fy0 = DRUM.y0 + 0.02 * R, fh = DRUM.y1 - DRUM.y0 - 0.04 * R;
    const cpe = el('clipPath', { id: 'stbyDrumEnd' }, defs); el('rect', { x: DRUM_END.x0, y: fy0, width: fw, height: fh }, cpe);
    const eg = el('g', { 'clip-path': 'url(#stbyDrumEnd)' }, this.ias);
    el('rect', { x: DRUM_END.x0, y: fy0, width: fw, height: fh, fill: '#d8342a' }, eg);
    for (let k = -9; k < 5; k++) { el('line', { x1: DRUM_END.x0 + k * fw / 3, y1: fy0, x2: DRUM_END.x0 + k * fw / 3 + fh, y2: fy0 + fh, stroke: '#e8e6e0', 'stroke-width': fw / 7.5 }, eg); }   // '\\' as the photo
    // photo: the scale top's last '0' sits on a black patch over the upper-left corner of the stripes
    el('rect', { x: DRUM_END.x0 - 0.06 * R, y: fy0, width: 0.112 * R, height: fh * 0.58, fill: '#050505' }, this.ias);
    txt(this.ias, DRUM_END.x0 + 0.028 * R, DRUM.y0 + 0.105 * R, String(DRUM_END.top), 0.118 * R, { 'font-weight': 500, 'letter-spacing': -1, 'text-anchor': 'end' });
    el('rect', { x: DRUM.x0, y: DRUM.y0, width: DRUM.x1 - DRUM.x0, height: DRUM.y1 - DRUM.y0, fill: 'none', stroke: '#2c2c2e', 'stroke-width': 2.5, rx: 2 }, f);
    // fixed index + legends
    el('polygon', { points: pts([[CX, DRUM.y1 + 0.076 * R], [CX - 0.028 * R, DRUM.y1 + 0.178 * R], [CX + 0.028 * R, DRUM.y1 + 0.178 * R]]), fill: '#f4f4f0' }, f);
    txt(f, CX - 0.22 * R, CY + 0.655 * R, 'IAS', 0.088 * R, { 'font-weight': 500, 'letter-spacing': 2 });
    txt(f, CX + 0.205 * R, CY + 0.655 * R, 'KNOTS', 0.04 * R, { fill: BLUE, 'font-weight': 500, 'letter-spacing': 1 });
  }
  private updateAlt(dt: number, pwr: boolean): void {
    let baro = num(LV.BARO);
    if (baro < 800 || baro > 1100) { baro = 1013.25; setL(LV.BARO, baro); }    // unset (0) -> standard (v0.70: 29.92 exactly)
    const p = num('AMBIENT PRESSURE', 'millibars');
    const tgt = p > 1 ? 145366.45 * (1 - Math.pow(p / baro, 0.190284)) : 0;
    if (isNaN(this.altD)) { this.altD = tgt; }
    const e = tgt - this.altD;
    if (pwr) { this.altD += e * Math.min(1, dt / 0.25); }                         // vibrator on: smooth
    else if (Math.abs(e) > 25) { this.altD += e - Math.sign(e) * 8; }             // no vibrator: friction, jumps
    setL(LV.ALT_FT, Math.round(this.altD));
    const iasT = Math.max(num('AIRSPEED INDICATED', 'knots'), 0);
    this.iasD += (iasT - this.iasD) * Math.min(1, dt / 0.2);
    setL(LV.ALT_OFF, pwr ? 0 : 1);
    // ---- draw
    const a = this.altD, ac = Math.max(0, a);
    this.ptr.setAttribute('transform', `rotate(${((((a % 1000) + 1000) % 1000) * 0.36).toFixed(2)} ${AC[0]} ${AC[1].toFixed(1)})`);
    const h100 = (ac / 100) % 10;
    const roll = (x: number, mod: number): number => Math.max(0, (x % mod) - (mod - 100)) / 100;   // carry during the last 100 ft
    const v1k = (Math.floor(ac / 1000) % 10) + roll(ac, 1000);
    const v10k = (Math.floor(ac / 10000) % 10) + roll(ac, 10000);
    const vals = [v10k, v1k, h100];
    for (let i = 0; i < 3; i++) { this.drums[i].setAttribute('transform', `translate(0 ${(-vals[i] * this.drumP[i]).toFixed(1)})`); }
    // pressure counters: hundreds/tens/units of hPa resp. inHg x 100 - big digits fixed, last digit on the small rolling drum
    const hg = baro * 0.0295300 * 100, key = baro.toFixed(2);
    if (key !== this.baroKey) {
      this.baroKey = key;
      const set = (box: [SVGTextElement, SVGGElement], v: number): void => {
        box[0].textContent = String(Math.floor(v / 10)).padStart(3, '0');
        box[1].setAttribute('transform', `translate(0 ${(-(v % 10) * 0.13 * R).toFixed(1)})`);
      };
      set(this.mb, baro); set(this.inhg, hg);
    }
    const dv = clamp(this.iasD, 0, 400);
    this.ias.setAttribute('transform', `translate(${(CX - drumX(dv)).toFixed(1)} 0)`);
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 33) { return; }
    this.last = now;
    if (!this.idxKnown) { this.resolveIdx(); }
    if (!this.built) { if (this.idx === 2) { this.buildAlt(); } else { this.buildAdi(); } this.built = true; }
    const abs = num('E:ABSOLUTE TIME', 'seconds'); let dt = this.lastAbs < 0 ? 0 : abs - this.lastAbs; this.lastAbs = abs;
    if (dt < 0 || dt > 5) { dt = 0; }
    const bus = num(`ELECTRICAL BUS VOLTAGE:${BUS_EM}`, 'volts') > 18;
    const pwr = bus && num(this.idx === 2 ? CB.ALT : CB.ATT) < 0.5;
    if (this.idx === 2) { this.updateAlt(dt, pwr); } else { this.updateAdi(dt, now, pwr); }
    // brightness (v0.33c, the author: 'remove whatever auto dim feature you have'): no solar-elevation daylight any more.  The material carries
    // the night level with the STBY lights full (msfs_export: 13 = the old 0.065 x 200) and the sim's own day multiplier (GAUGE_DAY 75),
    // so the printed dial reads by day without the lights; the floor 0.2 (cockpit flood / moonlight, ESTIMATED) keeps it faintly
    // visible at night with the lights off and gives the day level (13 x 75 x 0.2 = 195, the old 200; v0.70 day multiplier 225: 585).
    // v0.89b: + daylight on the printed dial (see header) - by day the face reads whatever the power / lights state
    const lts = bus && num(CB.LTS) < 0.5 ? clamp(num(LV.DIM) / 100, 0, 1) : 0;
    const op = clamp(Math.max(lts, 0.8 * daylight(), 0.2), 0.2, 1).toFixed(2);
    if (op !== this.op) { this.op = op; this.dimR.setAttribute('fill-opacity', (1 - parseFloat(op)).toFixed(2)); }
  }
}

registerInstrument('do328-stby', Do328Stby as unknown as CustomElementConstructor);

export {};   // module scope (tsc: the gauges are separate bundles)
