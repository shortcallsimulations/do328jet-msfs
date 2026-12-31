// DO328JET EGPWS (2026-10-09, aural pass; the author: 'the do328 appears to use standard Boeing style aural alerts for the GPWS callouts').
// Host-independent core: inputs per tick in, voice requests / annunciations out (AuralLogic feeds it from the sim, aural_bench from a
// toy aircraft).  Sources:
//   TMJ 34 Navigation 17 (EGPWS on the 328JET: Fig. 81 modes 1-6 with their phrases, look-ahead caution 40-60 s / warning 20-30 s
//   before a conflict, Mode 7 windshear 10-1500 ft AGL on take-off and final approach, PFD 'GND PROX' amber / 'PULL UP' red /
//   'WIND SHEAR' amber-red boxes in the ADI, flashing 1.0 s on / 0.5 s off for 5 s, priority WS warning > PULL UP > GND PROX > WS
//   caution, Fig. 86 position).
//   Honeywell Mk V / VII EGPWS pilot's guide 060-4241-000 rev H and Mk VI / VIII guide 060-4314-000 rev C (skybrary.aero bookshelf
//   3364 / 3365): mode logic, phrases, repetition (each 20 % further penetration), Mode 2A upper limit 1250 ft with terrain awareness,
//   Mode 2B selection, Mode 4A / 4B / 4C limits (500 ft / 190 kt, 245 ft / 159 kt, 75 % of the 15 s RA), Mode 5 soft 1.3 dots below
//   1000 ft / hard 2 dots below 300 ft, desensitised below 150 ft, 'GLIDESLOPE GLIDESLOPE' every 3 s, Mode 6 callouts and bank angle
//   (air transport basic: 10 deg at 5-30 ft, 10 -> 40 deg at 30-150 ft, 40 deg above), look-ahead phrases (caution every 7 s), TCF
//   envelope labels (4 / 12 / 15 NM, 400 / 700 ft), alert priority list.
//   FAA TSO-C151c (skybrary 4189): required terrain clearance by phase (enroute 700 / 500, terminal 350 / 300, approach 150 / 100,
//   departure 100 ft), Class A aural priority list.
// APPROXIMATE (the envelope figures are graphs; break points read as the guides' figure labels / common published values):
//   Mode 1 SINK RATE 964 fpm at 10 ft -> 5007 fpm at 2450 ft, PULL UP 1710 fpm at 10 ft -> 7125 fpm at 2450 ft (straight lines);
//   Mode 2A 2038 fpm closure at 30 ft -> 3338 fpm at 1219 ft, cut at 1250 ft; Mode 2B 2253 fpm up to 220 ft -> 3000 fpm at 789 ft;
//   Mode 3 altitude loss 10 ft at 30 ft -> 143 ft at 1500 ft; TCF floor 0 at 0.5 NM from the nearest threshold -> 400 ft at 4 NM ->
//   700 ft at 12 NM, to 15 NM; windshear Bowles F factor 0.13 (warning: losing performance) for 2 s.
// INFERRED: Mode 2B lower limit 200 ft with gear and landing flaps (no PULL UP there anyway); callouts other than FIVE HUNDRED need the
//   gear down; look-ahead inhibited with gear down + landing flaps within 5 NM of a runway (TCF covers the final approach), terrain
//   within 1 NM of a runway at field elevation ignored; callout sets (TMJ Fig. 81 shows '... FIVE HUNDRED ...' only): STANDARD = 1000,
//   500, 100, 50, 40, 30, 20, 10 + APPROACHING MINIMUMS + MINIMUMS (default since v1.13 - the author: 'in the sim the plane was missing the 50
//   40 30 20 and 10 ft call out'; the usual Boeing / Honeywell air-transport set without 2500), '500' only, FULL (1000 ... 10 every 100 ft
//   below 500) and BASIC (500 + minimums, the default before v1.13) on the EFB.
// v1.13 (flight logs 2026-10-20: FIVE HUNDRED four times on one final over trees - RADIO HEIGHT jumps +-50 ft and every jump above 550 ft
//   re-armed the callout): a callout or minimums call re-arms only after climbing well clear (callouts: 25 % / at least 100 ft above,
//   minimums: 400 ft above the DH / MDA) - once per approach, a go-around re-arms them.
// Not modelled: obstacles, the terrain display / pop-up (MFD TERR), Mode 2 / 4 airspeed expansions (disabled with terrain awareness
//   anyway), the 'steep approach' and glideslope bias, windshear caution aural (pin-programmed option, off), RFCF.

import { AURAL } from '../shared/AuralTable';

/** voice clip ids (shared/AuralTable.ts) with the EGPWS priority (Honeywell / TSO-C151c lists; lower = more important) */
export const VPRI: Record<string, number> = {
  V_WINDSHEAR: 1, V_PULLUP: 2, V_TERRAIN2: 3, V_TERRAIN_PULLUP: 4, V_TERRAIN: 5, C_MIN: 6, V_CAUTION_TERRAIN: 7, V_TOOLOW_TERRAIN: 8,
  C_1000: 9, C_500: 9, C_400: 9, C_300: 9, C_200: 9, C_100: 9, C_50: 9, C_40: 9, C_30: 9, C_20: 9, C_10: 9, C_APPRMIN: 9,
  V_TOOLOW_GEAR: 10, V_TOOLOW_FLAPS: 11, V_SINKRATE: 12, V_DONTSINK: 13, V_GLIDESLOPE: 14, V_GLIDESLOPE_SOFT: 14, V_BANKANGLE: 15,
};
/** Mode 6 callout sets by L:DO328_GPWS_CALLOUTS (EFB): 0 STANDARD (default), 1 '500' only, 2 FULL, 3 BASIC (500 + minimums) */
export const CALLOUT_SETS: number[][] = [[1000, 500, 100, 50, 40, 30, 20, 10], [500], [1000, 500, 400, 300, 200, 100, 50, 40, 30, 20, 10], [500]];
/** warnings interrupt a lower-priority message in progress */
export const INTERRUPT_PRI = 5;
/** v0.70 Mode 2 closure: terrain-under-the-aircraft slew limit (fpm) and rate smoothing (s) - ESTIMATED */
export const TERR_SLEW = 4000, TERR_TAU = 2.0;

export interface Rwy { lat: number; lon: number }
export interface Apt { id: string; lat: number; lon: number; elevFt: number; rwys: Rwy[] }

export interface GpwsIn {
  now: number;
  powered: boolean;
  onGround: boolean;
  ra: number;               // radio altitude, ft (> 2500 or < -20 = no data)
  baroAlt: number;          // indicated altitude, ft
  mslAlt: number;           // geometric altitude, ft (look-ahead against the terrain heights)
  vs: number;               // barometric vertical speed, fpm
  ias: number; tas: number; gs: number;   // kt
  trk: number;              // ground track, deg true
  lat: number; lon: number;
  bank: number;             // deg
  gearDown: boolean;
  flapsLanding: boolean;    // flaps at a landing setting (20 / 32)
  flapOvrd: boolean;        // FLAPS OVR selected (treated as landing flaps)
  ils: boolean;             // NAV 1 receiving LOC + GS
  gsDev: number;            // dots, + = aircraft BELOW the glideslope
  locDev: number;           // dots, absolute
  frontCourse: boolean;     // track within 90 deg of the localizer course
  dh: number;               // DH / MDA setting, ft (0 = none)
  mda: boolean;             // the DH / MDA ring at MDA (baro)
  callouts: number;         // 0 BASIC, 1 '500', 2 FULL
  terrInhib: boolean;
  tailwind: number;         // kt (+ tailwind along the track)
  upwind: number;           // vertical wind, fpm (+ up)
}

/** PFD box (TMJ 34 17.5) */
export const ANN = { NONE: 0, GND_PROX: 1, PULL_UP: 2, WS_CAUT: 3, WS_WARN: 4 } as const;

export const lerp = (x: number, x0: number, x1: number, y0: number, y1: number): number => y0 + (y1 - y0) * Math.min(1, Math.max(0, (x - x0) / (x1 - x0)));
export const m1Sink = (ra: number): number => lerp(ra, 10, 2450, 964, 5007);
export const m1Pull = (ra: number): number => lerp(ra, 10, 2450, 1710, 7125);
export const m2a = (ra: number): number => ra <= 1219 ? lerp(ra, 30, 1219, 2038, 3338) : lerp(ra, 1219, 1250, 3338, 3500);
export const m2b = (ra: number): number => ra < 220 ? 2253 : lerp(ra, 220, 789, 2253, 3000);
export const m3Loss = (ra: number): number => lerp(ra, 30, 1500, 10, 143);
/** Mode 4C clearance cap: 500 ft below 190 kt (terrain awareness: no airspeed expansion) */
export const M4C_CAP = 500;
/** Mode 5 thresholds (dots below), desensitised below 150 ft */
export const m5Soft = (ra: number): number => ra >= 150 ? 1.3 : lerp(ra, 150, 30, 1.3, 3.0);
export const m5Hard = (ra: number): number => ra >= 150 ? 2.0 : lerp(ra, 150, 30, 2.0, 3.7);
/** bank angle limit (air transport basic) */
export const bankLimit = (ra: number): number => ra < 5 ? 999 : ra < 30 ? 10 : ra < 150 ? lerp(ra, 30, 150, 10, 40) : 40;
/** TCF floor vs distance to the nearest runway threshold, NM */
export const tcfFloor = (d: number): number => d < 0.5 ? 0 : d < 4 ? lerp(d, 0.5, 4, 0, 400) : d < 12 ? lerp(d, 4, 12, 400, 700) : d <= 15 ? 700 : -1;

const NM = 1852, FT = 0.3048, D2R = Math.PI / 180;
export function gcNm(la1: number, lo1: number, la2: number, lo2: number): number {
  const a = Math.sin((la2 - la1) * D2R / 2) ** 2 + Math.cos(la1 * D2R) * Math.cos(la2 * D2R) * Math.sin((lo2 - lo1) * D2R / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(a))) * 3440.065;
}
export function destPoint(lat: number, lon: number, crs: number, nm: number): { lat: number; lon: number } {
  const d = nm / 3440.065, c = crs * D2R, la = lat * D2R, lo = lon * D2R;
  const la2 = Math.asin(Math.sin(la) * Math.cos(d) + Math.cos(la) * Math.sin(d) * Math.cos(c));
  const lo2 = lo + Math.atan2(Math.sin(c) * Math.sin(d) * Math.cos(la), Math.cos(d) - Math.sin(la) * Math.sin(la2));
  return { lat: la2 / D2R, lon: ((lo2 / D2R + 540) % 360) - 180 };
}

/** terrain heights along a path: points -> n elevations (m MSL), evenly spaced; null = no data */
export type TerrainFn = (pts: { lat: number; lon: number }[], n: number) => Promise<number[] | null>;

// ---------------------------------------------------------------------------------------------------------------- look-ahead
export interface FltaResult { t: number; level: 0 | 2 | 3; minClr: number }
export type FltaPhase = '' | 'to' | 'land';
/** forward-looking terrain alerting (TMJ 34 17.2; TSO-C151c RTC table).  Runs every 2 s on its own (async terrain profile). */
export class Flta {
  public state: 0 | 1 | 2 | 3 | -1 = 0;      // 0 off, 1 clear, 2 caution, 3 warning, -1 no terrain data
  private busy = false; private lastT = -1e9; private fails = 0; private okT = -1e9;
  constructor(private readonly terrain: TerrainFn) { }
  public update(i: GpwsIn, apts: Apt[], active: boolean, phase: FltaPhase = ''): void {
    if (!active) { this.state = 0; return; }
    if (this.busy || i.now - this.lastT < 2000) { if (i.now - this.okT > 8000 && this.fails > 2) { this.state = -1; } return; }
    this.lastT = i.now; this.busy = true;
    const snap = { ...i };
    this.evaluate(snap, apts, phase).then(lv => {
      this.busy = false;
      if (lv === null) { this.fails++; if (this.fails > 2) { this.state = -1; } return; }
      this.fails = 0; this.okT = snap.now; this.state = lv;
    }).catch(() => { this.busy = false; this.fails++; if (this.fails > 2) { this.state = -1; } });
  }
  /** 1 clear, 2 caution (conflict within 60 s at the required clearance), 3 warning (within 30 s, 100 ft) - null on no data.
   *  phase (v0.69b): 'to' = the core's take-off mode (lift-off to 1,500 ft RA) -> departure clearance whether or not the runway data
   *  base has the airport; 'land' = landing configuration -> approach clearance (the runway data otherwise decides both). */
  public async evaluate(i: GpwsIn, apts: Apt[], phase: FltaPhase = ''): Promise<1 | 2 | 3 | null> {
    const gs = Math.max(i.gs, 80), look = Math.min(gs * 60 / 3600, 8);          // 60 s, at most 8 NM (Honeywell -210 and later)
    const n = 30;
    // phase -> required terrain clearance (TSO-C151c), level / descending
    let dApt = 99, aptElev = 0;
    for (const a of apts) { const d = gcNm(i.lat, i.lon, a.lat, a.lon); if (d < dApt) { dApt = d; aptElev = a.elevFt; } }
    const desc = i.vs < -500;
    let rtc = desc ? 500 : 700;                                                   // enroute
    if (dApt < 15) { rtc = desc ? 300 : 350; }                                    // terminal
    if ((dApt < 5 && i.gearDown) || phase === 'land') { rtc = desc ? 100 : 150; }  // approach
    if ((dApt < 5 && i.vs > 300 && i.mslAlt - aptElev < 1500) || phase === 'to') { rtc = 100; }   // departure
    const paths = [-3, 0, 3].map(o => [{ lat: i.lat, lon: i.lon }, destPoint(i.lat, i.lon, i.trk + o, look)]);
    let level: 1 | 2 | 3 = 1;
    for (const p of paths) {
      const el = await this.terrain(p, n);
      if (!el || el.length < 2) { return null; }
      for (let k = 1; k < el.length; k++) {
        const f = k / (el.length - 1), dist = look * f, t = dist / gs * 3600;
        const pt = destPoint(i.lat, i.lon, i.trk, dist);
        let terr = el[k] / FT;
        // runway surfaces are not terrain (INFERRED): within 1 NM of a threshold and no higher than the field + 100 ft
        if (apts.some(a => terr <= a.elevFt + 100 && a.rwys.some(r => gcNm(pt.lat, pt.lon, r.lat, r.lon) < 1))) { continue; }
        const h = i.mslAlt + i.vs / 60 * t;
        if (t <= 30 && terr + 100 > h) { return 3; }
        if (t <= 60 && terr + rtc > h) { level = 2; }
      }
    }
    return level;
  }
}

// ---------------------------------------------------------------------------------------------------------------- core
export interface GpwsOut { ann: number; belowGs: boolean; mode: string; terr: number }
type Say = (id: string) => void;

export class Egpws {
  public out: GpwsOut = { ann: 0, belowGs: false, mode: '', terr: 0 };
  // state
  private air = false; private toMode = false; private toT = -1e9;
  private lastNow = 0; private raPrev = NaN; private closure = 0; private raEst = 0;
  private peakBaro = -1e9; private ra15 = 0; private mtc = 0;
  private m1s = false; private m1sRa = 0; private m1p = false;
  private m2 = 0; private m2T = 0; private m2Exit = -1e9; private m2ExitBaro = 0; private m2Ra = 0;   // m2: 0 out, 1 TERRAIN TERRAIN said, 2 PULL UP
  private m3 = false; private m3Loss = 0;
  private m4 = ''; private m4Ra = 0;
  private m5T = -1e9; private m5Hard = false;
  private callArm: Record<number, boolean> = {};
  private callDone: Record<number, boolean> = {};
  private minArm = { appr: false, min: false };
  private minDone = { appr: false, min: false };
  private bankAl = 0; private bankT = -1e9;
  private wsF = 0; private wsT = -1; private wsLatched = false; private wsQuietT = -1e9; private wsCaut = false;
  private tcf = false; private tcfRa = 0;
  private ftaSaid = -1e9; private ftaWarn = false; private ftaWT = 0;
  private testT = -1; private testStep = -1;
  private prevTail = NaN;

  constructor(private readonly say: Say, public readonly flta: Flta | null = null) { }

  /** EGPWS self-test (MFD TEST menu on the aircraft; EFB here): on the ground only */
  public test(now: number): void { this.testT = now; this.testStep = -1; }

  public update(i: GpwsIn, apts: Apt[]): void {
    const dt = this.lastNow ? Math.min(1, (i.now - this.lastNow) / 1000) : 0.1; this.lastNow = i.now;
    const o: GpwsOut = { ann: 0, belowGs: false, mode: '', terr: this.flta ? this.flta.state : 0 };
    if (!i.powered) { this.out = o; this.reset(); return; }
    // ---- self-test sequence (Honeywell: GPWS lamps + GLIDESLOPE, PULL UP, WINDSHEAR, TERRAIN TERRAIN PULL UP)
    if (this.testT > 0) {
      const t = i.now - this.testT;
      if (!i.onGround || t > 16000) { this.testT = -1; }
      else {
        const step = t < 3000 ? 0 : t < 6000 ? 1 : t < 11000 ? 2 : 3;
        o.ann = [ANN.GND_PROX, ANN.PULL_UP, ANN.WS_WARN, ANN.PULL_UP][step];
        if (step !== this.testStep) { this.testStep = step; this.say(['V_GLIDESLOPE', 'V_PULLUP', 'V_WINDSHEAR', 'V_TERRAIN_PULLUP'][step]); }
        o.mode = 'TEST'; this.out = o; return;
      }
    }
    const raOk = i.ra > -20 && i.ra < 2500;
    const ra = Math.max(0, i.ra);
    // ---- air / ground, take-off mode (Mode 3 / 4C) from lift-off (and a go-around: gear selected up below 1500 ft) until 1500 ft RA
    if (!i.onGround && !this.air && ra < 100) { this.toMode = true; this.toT = i.now; this.peakBaro = i.baroAlt; this.mtc = 0; this.ra15 = ra; }
    this.air = !i.onGround;
    if (!this.air) { this.toMode = false; this.reset(); this.out = o; return; }
    if (this.toMode && (ra > 1500 || (i.gearDown && (i.flapsLanding || i.flapOvrd) && i.vs < -300))) { this.toMode = false; }
    // closure rate (fpm) from the radio altitude.  v0.70 (KDAB flight 2026-10-14: TERRAIN every 1-4 s from 600 ft to touchdown on both
    // finals): RADIO HEIGHT over trees and buildings jumps +-40 ft per half second, and the v0.25 closure (raw RA rate, 1 s) read that as
    // 2,000+ fpm.  Now the RA is tracked with its change per step limited to the baro change +-4,000 fpm (terrain can rise or fall that
    // fast at most), and the closure is that tracked RA's rate smoothed 2 s: an obstacle edge gives ~1,000 fpm for a moment while a real
    // slope (Mode 2A ridge, 3,500 fpm) still builds within a few seconds.  (Honeywell filters the RA rate and blends baro / inertial
    // rate - the constants here are ESTIMATED.)
    if (raOk && isFinite(this.raPrev) && dt > 0) {
      const pred = i.vs / 60 * dt, lim = TERR_SLEW / 60 * dt;
      const step = Math.max(pred - lim, Math.min(pred + lim, ra - this.raEst));
      this.raEst += step;
      this.closure += (-step / dt * 60 - this.closure) * Math.min(1, dt / TERR_TAU);
    } else { this.raEst = ra; this.closure = 0; }
    this.raPrev = raOk ? ra : NaN;
    const landingCfg = i.gearDown && (i.flapsLanding || i.flapOvrd);
    let caution = false, warning = false;
    const sink = -i.vs;

    // ---- Mode 1 excessive descent rate
    if (raOk && ra >= 10 && ra <= 2450) {
      if (sink > m1Pull(ra)) { this.m1p = true; warning = true; o.mode = '1'; this.say('V_PULLUP'); }
      else { this.m1p = false; }
      if (sink > m1Sink(ra)) {
        caution = true; o.mode = o.mode || '1';
        if (!this.m1s || ra < this.m1sRa * 0.8) { this.m1s = true; this.m1sRa = ra; if (!this.m1p) { this.say('V_SINKRATE'); } }
      } else { this.m1s = false; }
    } else { this.m1s = false; this.m1p = false; }

    // ---- Mode 2 excessive terrain closure (2B: landing flaps / ILS within 2 dots / first 60 s after take-off)
    const twoB = i.flapsLanding || i.flapOvrd || (i.ils && i.locDev < 2 && i.gsDev < 2) || (this.toMode && i.now - this.toT < 60000);
    const lo2 = twoB && landingCfg ? 200 : 30, hi2 = twoB ? 789 : 1250;
    const in2 = raOk && ra >= lo2 && ra <= hi2 && this.closure > (twoB ? m2b(ra) : m2a(ra));
    if (in2) {
      o.mode = o.mode || '2';
      if (twoB && landingCfg) { caution = true; this.say('V_TERRAIN'); this.m2 = 1; }
      else if (this.m2 === 0) { this.m2 = 1; this.m2T = i.now; caution = true; this.say('V_TERRAIN2'); this.m2Ra = ra; }
      else if (i.now - this.m2T >= AURAL.V_TERRAIN2.ms + 200) { warning = true; this.m2 = 2; this.say('V_PULLUP'); }   // then PULL UP
      else { caution = true; }
    } else if (this.m2 > 0) {
      this.m2 = 0; this.m2Exit = i.now; this.m2ExitBaro = i.baroAlt; this.m2Ra = ra;
    } else if (!landingCfg && i.now - this.m2Exit < 45000 && i.baroAlt - this.m2ExitBaro < 300 && raOk) {
      // after the exit: TERRAIN while the clearance keeps decreasing (each 20 %) - v0.70: not in landing configuration (Mode 2B with gear
      // and landing flaps has no altitude-gain phase; on final the clearance always decreases, so this repeated TERRAIN to touchdown)
      if (ra < this.m2Ra * 0.8) { this.m2Ra = ra; this.say('V_TERRAIN'); }
      caution = true;
    }

    // ---- Mode 3 altitude loss after take-off (loss from the highest altitude since lift-off; ceases on a positive climb)
    if (this.toMode) { this.peakBaro = Math.max(this.peakBaro, i.baroAlt); }
    const loss = this.peakBaro - i.baroAlt;
    if (this.toMode && raOk && ra >= 30 && ra <= 1500 && !landingCfg && i.vs <= 0 && loss > m3Loss(ra)) {
      caution = true; o.mode = o.mode || '3';
      if (!this.m3 || loss > this.m3Loss * 1.2) { this.m3 = true; this.m3Loss = loss; this.say('V_DONTSINK'); }
    } else {
      if (this.m3 && i.vs > 0) { this.peakBaro = i.baroAlt; }
      this.m3 = false;
    }

    // ---- Mode 4 unsafe terrain clearance
    let m4 = '';
    if (raOk && ra >= 30) {
      if (this.toMode && !landingCfg) {
        this.ra15 += (ra - this.ra15) * Math.min(1, dt / 15);
        this.mtc = Math.max(this.mtc, Math.min(0.75 * this.ra15, M4C_CAP));
        if (ra < this.mtc) { m4 = 'V_TOOLOW_TERRAIN'; }
      } else if (!this.toMode) {
        if (!i.gearDown && ra < 500) { m4 = i.ias < 190 ? 'V_TOOLOW_GEAR' : 'V_TOOLOW_TERRAIN'; }
        else if (i.gearDown && !(i.flapsLanding || i.flapOvrd) && ra < 245) { m4 = i.ias < 159 ? 'V_TOOLOW_FLAPS' : 'V_TOOLOW_TERRAIN'; }
      }
    }
    if (m4) {
      caution = true; o.mode = o.mode || '4';
      if (this.m4 !== m4 || ra < this.m4Ra * 0.8) { this.m4 = m4; this.m4Ra = ra; this.say(m4); }
    } else { this.m4 = ''; }

    // ---- Mode 5 below glideslope (front course ILS, gear down, LOC within 2 dots)
    const up5 = i.vs < -500 ? 1000 : 500;
    if (i.ils && i.frontCourse && i.gearDown && i.locDev < 2 && raOk && ra >= 30 && ra <= up5 && i.gsDev >= m5Soft(ra)) {
      caution = true; o.belowGs = true; o.mode = o.mode || '5';
      const hard = ra < 300 && i.gsDev >= m5Hard(ra);
      // soft: repeats faster as the deviation grows (each 20 %: 3 s at 1.3 dots .. ~1 s at 3 dots, INFERRED); hard: every 3 s
      const per = hard ? 3000 : Math.max(900, 3000 - (i.gsDev - 1.3) * 1200);
      if (i.now - this.m5T >= per || (hard && !this.m5Hard)) { this.m5T = i.now; this.say(hard ? 'V_GLIDESLOPE' : 'V_GLIDESLOPE_SOFT'); }
      this.m5Hard = hard;
    } else { this.m5Hard = false; }

    // ---- Mode 6 callouts (descending) and bank angle
    if (raOk) {
      const set = CALLOUT_SETS[i.callouts] || CALLOUT_SETS[0];
      for (const a of CALLOUT_SETS[2]) {
        if (ra > a + (this.callDone[a] ? Math.max(100, a * 0.25) : Math.max(20, a * 0.1))) { this.callArm[a] = true; this.callDone[a] = false; }
        if (this.callArm[a] && ra <= a && (i.vs < 0 || this.closure > 0)) {
          this.callArm[a] = false; this.callDone[a] = true;
          if (set.indexOf(a) >= 0 && (a === 500 || i.gearDown) && !this.toMode) { this.say('C_' + a); }
        }
      }
    }
    if (i.callouts !== 1 && i.dh > 0) {
      const h = i.mda ? i.baroAlt : ra, hOk = i.mda || raOk;
      if (hOk) {
        if (h > i.dh + (this.minDone.appr ? 400 : 120)) { this.minArm.appr = true; this.minDone.appr = false; }
        if (h > i.dh + (this.minDone.min ? 400 : 40)) { this.minArm.min = true; this.minDone.min = false; }
        if (this.minArm.appr && h <= i.dh + 80 && i.vs < 0) { this.minArm.appr = false; this.minDone.appr = true; if (i.gearDown) { this.say('C_APPRMIN'); } }
        if (this.minArm.min && h <= i.dh && i.vs < 0) { this.minArm.min = false; this.minDone.min = true; if (i.gearDown) { this.say('C_MIN'); } }
      }
    }
    const lim = raOk ? bankLimit(ra) : 40, bank = Math.abs(i.bank);
    if (bank > lim) {
      if (this.bankAl === 0 || bank > this.bankAl + 5 || i.now - this.bankT > 10000) { this.bankAl = bank; this.bankT = i.now; this.say('V_BANKANGLE'); }
    } else if (bank < lim - 3) { this.bankAl = 0; }

    // ---- Mode 7 windshear (F factor = tailwind gain / g - updraft / V; + = performance losing), 10-1500 ft, take-off or approach
    const wsActive = raOk && ra >= 10 && ra <= 1500 && (this.toMode || i.gearDown);
    if (isFinite(this.prevTail) && dt > 0) {
      const dW = (i.tailwind - this.prevTail) * 0.514444 / dt;                      // m/s^2
      const V = Math.max(30, i.tas * 0.514444), w = i.upwind * 0.00508;              // m/s
      const F = dW / 9.80665 - w / V;
      this.wsF += (F - this.wsF) * Math.min(1, dt / 2.5);
    }
    this.prevTail = i.tailwind;
    if (wsActive && this.wsF > 0.13) {
      if (this.wsT < 0) { this.wsT = i.now; }
      if (i.now - this.wsT >= 2000 && !this.wsLatched) { this.wsLatched = true; this.say('V_WINDSHEAR'); }
    } else { this.wsT = -1; }
    if (this.wsF < 0.05) { if (i.now - this.wsQuietT > 10000) { this.wsLatched = false; } } else { this.wsQuietT = i.now; }
    const wsWarn = wsActive && this.wsLatched && this.wsF > 0.05;
    this.wsCaut = wsActive && this.wsF < -0.13;

    // ---- terrain awareness: TCF and look-ahead
    const terrOn = !i.terrInhib;
    let dRwy = 99;
    for (const a of apts) { for (const r of a.rwys) { dRwy = Math.min(dRwy, gcNm(i.lat, i.lon, r.lat, r.lon)); } }
    const floor = tcfFloor(dRwy);
    if (terrOn && raOk && floor > 0 && ra < floor && !this.toMode) {
      caution = true; o.mode = o.mode || 'TCF';
      if (!this.tcf || ra < this.tcfRa * 0.8) { this.tcf = true; this.tcfRa = ra; this.say('V_TOOLOW_TERRAIN'); }
    } else { this.tcf = false; }
    if (this.flta) {
      // v0.69b (the author, KTEX -> KDEN: 'ground prox was still going crazy on that last landing, and it always gives a warning just after
      // takeoff'): the systems host never had the runway data (GetStoredData undefined in its page -> no airports), so the look-ahead ran
      // with the en-route clearance (700 / 500 ft) right after lift-off (CAUTION TERRAIN from 100 ft RA) and was never inhibited on final
      // (CAUTION TERRAIN from ~1,100 ft, then TERRAIN TERRAIN PULL UP + PULL UP to touchdown).  Now: take-off mode = departure clearance;
      // landing configuration = approach clearance; and without runway data a landing configuration below 2,000 ft RA counts as 'near a
      // runway' (inhibit - the TCF needs the runway data too, so there is no floor in that case).  The data path itself: v0.68b html.
      const noData = apts.length === 0;
      const nearRwy = landingCfg && (dRwy < 5 || (noData && (!raOk || ra < 2000)));
      this.flta.update(i, apts, terrOn && !nearRwy && (!raOk || ra > 100), this.toMode ? 'to' : landingCfg ? 'land' : '');
      const s = this.flta.state;
      if (s === 3) {
        warning = true; o.mode = 'TA';
        if (!this.ftaWarn) { this.ftaWarn = true; this.ftaWT = i.now; this.say('V_TERRAIN_PULLUP'); }
        else if (i.now - this.ftaWT >= AURAL.V_TERRAIN_PULLUP.ms + 200) { this.say('V_PULLUP'); }
      } else { this.ftaWarn = false; }
      if (s === 2) { caution = true; o.mode = o.mode || 'TA'; if (i.now - this.ftaSaid >= 7000) { this.ftaSaid = i.now; this.say('V_CAUTION_TERRAIN'); } }
      o.terr = s;
    }

    o.ann = wsWarn ? ANN.WS_WARN : warning ? ANN.PULL_UP : caution ? ANN.GND_PROX : this.wsCaut ? ANN.WS_CAUT : ANN.NONE;
    this.out = o;
  }

  private reset(): void {
    this.m1s = this.m1p = false; this.m2 = 0; this.m3 = false; this.m4 = ''; this.tcf = false; this.ftaWarn = false;
    this.closure = 0; this.raPrev = NaN; this.raEst = 0; this.wsF = 0; this.wsT = -1; this.wsLatched = false; this.prevTail = NaN;
    this.callArm = {}; this.callDone = {}; this.minArm = { appr: false, min: false }; this.minDone = { appr: false, min: false }; this.bankAl = 0;
  }
}
