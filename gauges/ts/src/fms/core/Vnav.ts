// DO328JET FMS - vertical navigation and the FMS speed command (FMS build 3, 2026-10-09; the author: 'VNAV + basic perf').
// FMZ-2000 POM sec. 7 'Vertical Navigation' / 'Speed Command', sec. 5, 9 (spec_H VN / PATH / SPD rules) and the 328JET Autoflight /
// TMJ AFCS VNAV submodes (spec_H AF-n): VFLCH, VASL, VALT, VPTH - the FMS decides the submode and its targets, the FGC (ApLogic) flies
// them on the sim autopilot (VFLCH = FLC at the FMS speed, VASL / VPTH = VS at the FMS vertical speed, VALT = ALT hold at the target) and
// reports back what it is flying (FMA VERT 9..12).  This module is pure: the instrument feeds it (VnavIn) and writes its outputs.
//   path (PATH-5): the not-yet-sequenced DES altitude constraints form ONE geometric path from the last (the BOD) backwards at each
//     segment's angle (pilot > procedure > PERF default); an AT / AT OR BELOW that the path would pass above becomes a breakpoint
//     with level flight before the next descent (intermediate TOD); one the path would pass below steepens the segment (max 6 deg,
//     FLT PATH ANGLE TOO STEEP).  The TOD is where the path meets the cruise altitude (climbing) or the present level.  Without any
//     descent constraint the TOD puts the aircraft 1500 ft above the destination 10 NM before it (PATH-3) and the descent is VFLCH.
//   targets: climb = the lower of the selector and the next CLB AT / AT OR BELOW constraint above the aircraft (VN-19), descent = the
//     higher of the selector and the next DES AT / AT OR ABOVE floor or the segment BOD (VN-23 / VN-37).  VNAV never passes the selector.
//   speed (SPD-n): schedules DEP / CLB / CRZ / DES / APP / GA from PERF INIT, SPD/ALT LIM (with descent anticipation), waypoint speed
//     constraints (climb: before the waypoint; cruise / descent: at and after it), holding speed, Vmo / Mmo; SPD INTV (1R) and LATCHED.
// INFERRED / [impl] (spec_H): capture band max(50 ft, |VS| / 10); VASL -> VALT at < 25 ft and < 300 fpm (TMJ); VPTH command
// VS_path - 2 x VDEV (fpm per ft) clamped +-1000 fpm; path capture when VDEV changes sign or |VDEV| <= max(50, |VS - VS_path| / 10);
// late descent window 500 ft; VTA 10 s; 2.5 s FLCH delay from VALT; deceleration 0.75 kt/s for the limit anticipation.
import { AltitudeRestrictionType, BitFlags, LegDefinition, LegDefinitionFlags, LegType } from '@microsoft/msfs-sdk';
import { FT, Fms, SEG } from './Fms';
import { Perf, casToMach, machToCas, schedCas, schedIsMach, vmoMmoCas } from './Perf';
import { isAirport } from './NavData';

export const VM = { OFF: 0, ARM: 1, VFLCH: 2, VASL: 3, VALT: 4, VPTH: 5 } as const;
/** FMA armed bits (ApLogic L:DO328_FMA_VERT_ARM): 1 ASEL, 2 GS (AFCS), 4 VASL, 8 VPTH, 16 VNAV */
export const VARM = { VASL: 4, VPTH: 8, VNAV: 16 } as const;
/** FMA VERT codes of the VNAV submodes (ApLogic / PfdPage) */
export const FMA_VN = { VFLCH: 9, VASL: 10, VALT: 11, VPTH: 12 } as const;
const FPN = 6076.12, D2R = Math.PI / 180;
/** v0.65: VPTH vertical speed command rate limit, fpm per second (INFERRED, ~0.03 g at 250 kt) */
const VS_RATE = 300;
/** v1.54: a path loss shorter than this keeps VPTH (the segment is rebuilt for a moment when a waypoint is sequenced) */
const PATH_GONE_MS = 2000;
const tanD = (d: number): number => Math.tan(d * D2R);

export interface VnavIn {
  alt(): number; vs(): number; cas(): number; mach(): number; gs(): number;
  /** altitude preselector (ft) and whether it has been set */
  sel(): number; selSet(): boolean;
  /** FMA vertical code flown now (ApLogic) */
  apVert(): number;
  /** the FGC reports that the sim captured the preselector on its own (backup capture) */
  simCap(): boolean;
  /** LNAV engaged (FMA lateral 5) */
  lnav(): boolean;
  /** VNAV engaged on the guidance panel */
  vnavOn(): boolean;
  /** FLCH presses while VNAV is engaged (counter) */
  flchN(): number;
  /** the FMS is the coupled side's navigation source */
  fmsSrc(): boolean;
  gearDown(): boolean; flapIdx(): number; onGround(): boolean; ga(): boolean;
  /** both power levers at flight idle */
  idle(): boolean;
}
export type SpdPhase = 'DEP' | 'CLB' | 'CRZ' | 'DES' | 'APP' | 'GA';
export interface Cons { idx: number; s: number; lo: number; hi: number; anchor: number; ang: number; src: 'P' | 'D' | 'C'; spd: number }
/** one descending piece of the profile: from (s0, h0) down to (s1, h1); s = NM along the plan from the aircraft */
export interface Seg { s0: number; h0: number; s1: number; h1: number; ang: number; bodIdx: number }
export interface WptPred { alt: number; spd: number; mach: boolean; vs: number; ang: number; angSrc: '' | 'P' | 'D' | 'C'; type: '' | 'CLB' | 'DES' }

export class Vnav {
  // ---------------------------------------------------------------------------- computed profile (1 Hz + on every edit)
  public segs: Seg[] = [];
  public dcons: Cons[] = [];
  public ccons: Cons[] = [];
  /** distance to the next top of descent (NM ahead; < 0 = past, null = none) and its altitude */
  public todS: number | null = null;
  private ceil = Infinity;                                  // v0.35: path ceiling = the level the descent starts from (see compute)
  public todH = 0;
  public tocS: number | null = null;
  /** speed descent (no constraints): TOD by PATH-3, descent in VFLCH */
  public spdDescent = false;
  public pathAhead = false;
  public vdev = 0;
  public vsPath = 0;
  public inSeg: Seg | null = null;
  public pred = new Map<number, WptPred>();
  // ---------------------------------------------------------------------------- state machine
  public mode: number = VM.OFF;
  public arm = 0;
  public tgt = 0;
  public vsCmd = 0;
  private vsRaw = 0; private vsT = 0;                       // v0.65: VPTH command before rounding, its last update
  private lastBod = NaN;                                    // v0.65: bottom of the path piece VPTH was flying (path-end capture)
  private wasOn = false;
  private flchN = -1;
  private flchT = -1;
  private vaslEntry = { err: 0, vs: 0 };
  private selPrev = NaN;
  private lastSeqCap = -1;
  private capPassedT = -1;
  private vtaT = -1e9;
  private resetT = -1e9;
  private lastCalc = -1e9;
  private calcRev = -1;
  private inHold = false;
  // ---------------------------------------------------------------------------- speed command
  public phase: SpdPhase = 'DEP';
  public spd = 0;                         // CAS command (kt)
  public spdMach = 0;                     // Mach equivalent
  public spdIsMach = false;
  public spdBoth = false;                 // climb / descent: CAS and Mach both shown
  public intv: { cas: number; mach: number } | null = null;
  public latched: number | null = null;
  private pathGoneT = -1;                 // v1.54: when VPTH first saw no path segment (-1 = on the path)
  private cfgKey = '';                    // v1.54: gear / flap state the latch was taken in (APP)
  public spdLabel: 'SPD CMD' | 'SPD INTV' | 'LATCHED' = 'SPD CMD';
  public cannot = false;                  // INV: the FMS cannot comply (Vmo / Mmo)
  private gaRev = -1;
  private gaDest = '';
  private posted = new Set<string>();
  public onMessage: (m: string, alert: boolean) => void = () => { /* */ };
  public onClearMessage: (m: string) => void = () => { /* */ };
  private unIdx = -1;                                       // UNABLE NEXT ALT: the waypoint it was posted for (-1 none)
  private unOkT = -1e9;
  private unCand = -1;
  private unSince = 0;

  constructor(private readonly fms: Fms, public readonly perf: Perf, private readonly inp: VnavIn) { }

  /** VNAV may be engaged: PERF complete + confirmed, FMS source, a plan */
  public available(): boolean { return this.perf.ok() && this.inp.fmsSrc() && this.fms.hasPlan() && this.fms.posInit; }
  public crz(): number { return this.perf.crzAlt ?? this.perf.initCrz ?? 0; }

  // =========================================================================== geometry
  /** altitude window of a leg (row semantics; Between: altitude1 upper, altitude2 lower) */
  private window(l: LegDefinition): { lo: number; hi: number; anchor: number } | null {
    if (l.userData && l.userData.noAlt) { return null; }
    const vd = l.verticalData, useV = vd.altDesc !== AltitudeRestrictionType.Unused;
    const d = useV ? vd.altDesc : l.leg.altDesc;
    const a1 = FT(useV ? vd.altitude1 : l.leg.altitude1), a2 = FT(useV ? vd.altitude2 : l.leg.altitude2);
    switch (d) {
      case AltitudeRestrictionType.At: return { lo: a1, hi: a1, anchor: a1 };
      case AltitudeRestrictionType.AtOrAbove: return { lo: a1, hi: Infinity, anchor: a1 };
      case AltitudeRestrictionType.AtOrBelow: return { lo: -Infinity, hi: a1, anchor: a1 };
      case AltitudeRestrictionType.Between: return { lo: a2, hi: a1, anchor: a2 };
      default: return null;
    }
  }
  /** CLB / DES type: pilot entry, the missed approach climbs, else first / second half of the plan by distance (VN-45) */
  public vtype(i: number, cum: number[], half: number): 'C' | 'D' {
    const l = this.fms.plan.tryGetLeg(i); if (!l) { return 'D'; }
    if (l.userData && (l.userData.vtype === 'C' || l.userData.vtype === 'D')) { return l.userData.vtype; }
    if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { return 'C'; }
    return (cum[i] ?? 0) <= half ? 'C' : 'D';
  }
  /** angle for the segment ending at leg i: pilot, procedure (verticalAngle 357 = 3.0), or computed (PERF default) */
  private angleOf(l: LegDefinition): { ang: number; src: 'P' | 'D' | 'C' } {
    const p = l.userData && typeof l.userData.angle === 'number' ? l.userData.angle as number : 0;
    if (p >= 1 && p <= 6) { return { ang: p, src: 'P' }; }
    let v = l.leg.verticalAngle || 0; if (v > 180) { v = 360 - v; } v = Math.abs(v);
    if (v >= 1 && v <= 6) { return { ang: v, src: 'D' }; }
    return { ang: this.perf.angle, src: 'C' };
  }
  private speedOf(l: LegDefinition): number { return l.verticalData.speed || l.leg.speedRestriction || 0; }

  /** rebuild the constraints, the descent path, TOD / TOC and the waypoint predictions */
  public compute(): void {
    const f = this.fms, p = f.plan, h = this.inp.alt(), gs = Math.max(this.inp.gs(), 120);
    this.segs = []; this.dcons = []; this.ccons = []; this.todS = null; this.tocS = null; this.spdDescent = false; this.pathAhead = false; this.pred.clear();
    const act = p.activeLateralLeg;
    if (p.length < 2 || act < 1) { return; }
    // cumulative distance from the plan start (CLB / DES halves) and along-track distance from the aircraft
    const cum: number[] = []; let c = 0;
    const last = f.lastPrimaryIndex(), end = f.missedActive ? p.length - 1 : last;
    for (let i = 0; i < p.length; i++) { const lc = p.getLeg(i).calculated; c += lc ? lc.distanceWithTransitions / 1852 : 0; cum.push(c); }
    const half = (cum[last] ?? 0) / 2;
    const sOf: number[] = [];
    for (let i = act; i <= end; i++) { const d = f.distTo(i); sOf[i] = d === null ? NaN : d; }
    // the FROM waypoint (just sequenced) keeps anchoring the path segment the aircraft is on - without it the path would be rebuilt from
    // the present position at the default angle after every constrained waypoint (a step in the deviation)
    const from = act - 1, al = p.tryGetLeg(act);
    if (from >= 1 && al && al.calculated && isFinite(sOf[act])) { sOf[from] = sOf[act] - al.calculated.distanceWithTransitions / 1852; }
    for (let i = Math.max(1, from); i <= end; i++) {
      if (!isFinite(sOf[i] ?? NaN)) { continue; }
      const l = p.getLeg(i); if (Fms.isDisc(l) || !isFinite(sOf[i])) { continue; }
      const w = this.window(l); const a = this.angleOf(l);
      const k: Cons = { idx: i, s: sOf[i], lo: w ? w.lo : -Infinity, hi: w ? w.hi : Infinity, anchor: w ? w.anchor : NaN, ang: a.ang, src: a.src, spd: this.speedOf(l) };
      if (!w) { continue; }
      if (this.vtype(i, cum, half) === 'C') { this.ccons.push(k); } else { this.dcons.push(k); }
    }
    // ---- descent path (PATH-5)
    const crz = this.crz(), climbing = this.climbing();
    const hTop = climbing ? Math.max(crz, h) : h;
    const dc = this.dcons, n = dc.length;
    if (n) {
      const P: number[] = new Array(n), ang: number[] = dc.map(x => x.ang);
      P[n - 1] = dc[n - 1].anchor;
      for (let k = n - 2; k >= 0; k--) {
        const d = Math.max(0, dc[k + 1].s - dc[k].s), C = P[k + 1] + d * FPN * tanD(ang[k + 1]);
        if (C >= dc[k].lo && C <= dc[k].hi) { P[k] = C; }
        else if (C > dc[k].hi) {
          P[k] = dc[k].hi;
          // v0.65 (the author, route test 2026-10-13 TBARR4: 'VNAV is aiming for the top of every altitude window vs a continuous
          // descent'): was level at the top, then the default angle (an [impl] reading of PATH-5).  The manual: VNAV 'will fly a single
          // path that meets all constraints' (VN-25) - an FMS-computed segment now joins the top to the next point at the shallower
          // angle it needs (>= 1 deg; flatter than that stays level-then-descend).  Pilot / procedure angles keep the level segment.
          const flat = d > 0.05 ? Math.atan((P[k] - P[k + 1]) / (d * FPN)) / D2R : 0;
          if (dc[k + 1].src === 'C' && flat >= 1 && flat < ang[k + 1]) { ang[k + 1] = flat; }
        }
        else {
          P[k] = dc[k].lo;
          const need = d > 0.05 ? Math.atan((P[k] - P[k + 1]) / (d * FPN)) / D2R : 6.1;
          if (need > 6 || dc[k + 1].src !== 'C') { this.post('FLT PATH ANGLE TOO STEEP', true); }
          ang[k + 1] = Math.min(6, Math.max(ang[k + 1], need));
        }
      }
      // v0.35 (hold test 2026-10-09, the author: 'might've confused the vertical path'): the path never lies above the present level /
      // cruise altitude (hTop).  An AT OR ABOVE whose back-computed altitude is above hTop is met at hTop (or at its floor, if that
      // is higher) - the TOD is then where the path leaves hTop (PATH-5).  Was: holding at 13000 before KGUC RNAV 24 (WADDU / METVY
      // 13000A, 3 deg back from JAMSS 9500) put WADDU at 18259 ft - TOD 'at WADDU from 18259 ft', VDEV -12 800 ft.
      // The ceiling is taken while level / climbing and then kept through the descent, so a path being flown is never pulled down
      // to the aircraft (below the path = VDEV below, as before).
      const vsNow = this.inp.vs();
      if (climbing || (Math.abs(vsNow) < 300 && this.mode !== VM.VPTH)) { this.ceil = hTop; }
      else if (vsNow >= 300 && isFinite(this.ceil)) { this.ceil = Math.max(this.ceil, h); }
      const cap = this.ceil;
      for (let k = 0; k < n; k++) { if (P[k] > cap) { P[k] = Math.max(dc[k].lo, cap); } }
      // pieces: before W0 from the top down to P0, then W(k) -> W(k+1)
      let prevS = -1e9, prevH = hTop;
      for (let k = 0; k < n; k++) {
        const top = k === 0 ? Math.min(hTop, cap) : P[k - 1];
        const s1 = dc[k].s, h1 = P[k];
        if (top <= h1 + 1) { prevS = s1; prevH = h1; continue; }            // level (or a climb constraint in the descent list)
        const len = (top - h1) / (FPN * tanD(ang[k]));
        const s0 = k === 0 ? s1 - len : Math.max(dc[k - 1].s, s1 - len);
        const h0 = k === 0 ? top : h1 + (s1 - s0) * FPN * tanD(ang[k]);
        this.segs.push({ s0, h0, s1, h1, ang: ang[k], bodIdx: dc[k].idx });
        prevS = s1; prevH = h1;
      }
      void prevS; void prevH;
      dc.forEach((x, k) => { x.ang = ang[k]; });
    } else if (f.dest && !f.missedActive) {
      // PATH-3: 1500 ft above the destination 10 NM before it, default angle, speed-limit deceleration allowance; flown in VFLCH
      const dd = f.destDist();
      if (dd !== null) {
        const elev = isAirport(f.dest) ? f.dest.altitude / 0.3048 : 0, hE = elev + 1500, sE = dd - 10;
        if (hTop > hE + 100) {
          let s = (hTop - hE) / (FPN * tanD(this.perf.angle));
          const lim = this.perf.spdLim, vd = schedCas(this.perf.descent, Math.min(hTop, lim ? lim.alt : hTop));
          if (lim && lim.alt > hE && lim.alt < hTop && vd > lim.cas) {
            const tas = (v: number): number => v * (1 + lim.alt / 1000 * 0.017);
            s += (tas(vd) ** 2 - tas(lim.cas) ** 2) / (2 * 0.75 * 3600);
          }
          this.todS = sE - s; this.todH = hTop; this.spdDescent = true;
        }
      }
    }
    // ---- where the aircraft is on the path; the next TOD ahead
    this.inSeg = null; this.vdev = 0; this.vsPath = 0;
    if (this.segs.length) {
      this.pathAhead = true;
      // v0.65: same 0.1 NM tolerance as chainBod - a gap of 0.05-0.1 NM between two pieces of one descent left the aircraft 'between
      // segments' (VPTH -> path-end -> VFLCH) while the target was already the chain's bottom
      // and the TOD is anticipated by half the VS_RATE ramp to the segment's V/S (the descent starts that much early, as an FMS pushover)
      const lead = (sg: Seg): number => Math.max(0.1, gs / 3600 * (101.27 * gs * tanD(sg.ang) / VS_RATE) / 2);
      const cur = this.segs.find(sg => sg.s0 <= lead(sg) && sg.s1 > 0) || null;
      const first = this.segs[0];
      if (cur) {
        this.inSeg = cur;
        const hp = cur.h1 + cur.s1 * FPN * tanD(cur.ang);
        this.vdev = h - hp; this.vsPath = -101.27 * gs * tanD(cur.ang);
      } else if (first.s0 > 0) {
        const hp = first.h1 + first.s1 * FPN * tanD(first.ang);       // extended back: (negative) deviation before the TOD
        this.vdev = h - hp; this.vsPath = -101.27 * gs * tanD(first.ang);
      }
      // v0.68c (the author: 'TOD marker even though descent has already started'): a TOD is only where the path leaves level flight - the
      // first segment, or one with a level stretch (> 0.1 NM, the chainBod tolerance) before it.  A segment that carries straight on
      // from the previous one at a constraint (angle change, no level-off) is not a TOD; the map / VSD drew one at every such fix.
      const tops = this.segs.filter((sg, k) => k === 0 || sg.s0 > this.segs[k - 1].s1 + 0.1);
      const next = tops.find(sg => sg.s0 > 0.05);
      if (next) { this.todS = next.s0; this.todH = next.h0; }
      else if (cur) { const p = tops.filter(sg => sg.s0 <= cur.s0).pop() || cur; this.todS = p.s0; this.todH = p.h0; }   // past (descending)
    }
    // ---- TOC (PATH-13)
    if (climbing && h < crz - 250) {
      const vs = this.inp.vs() > 300 ? this.inp.vs() : 1500;
      this.tocS = gs * (crz - h) / vs / 60;
    }
    this.predict(cum, half, sOf, act, end);
  }
  /** climbing towards the cruise altitude (FMS vertical phase CLIMB) */
  public climbing(): boolean {
    const h = this.inp.alt();
    if (this.phase === 'DES' || this.phase === 'APP') { return false; }
    return h < this.crz() - 250 || (this.inp.selSet() && this.inp.sel() > h + 250 && this.phase !== 'CRZ');
  }
  /** path altitude at s (NM ahead): +Infinity where no path applies */
  public hPath(s: number): number {
    for (const sg of this.segs) {
      if (s <= sg.s1) { if (s < sg.s0) { return s < sg.s0 && sg === this.segs[0] ? sg.h1 + (sg.s1 - s) * FPN * tanD(sg.ang) : sg.h0; } return sg.h1 + (sg.s1 - s) * FPN * tanD(sg.ang); }
    }
    return this.segs.length ? this.segs[this.segs.length - 1].h1 : Infinity;
  }
  /** predictions for the flight plan page (PATH-12): altitude / speed / VS / angle at each leg end ahead */
  private predict(cum: number[], half: number, sOf: number[], act: number, end: number): void {
    const f = this.fms, p = f.plan, h = this.inp.alt(), gs = Math.max(this.inp.gs(), 120);
    const crz = this.crz(), climbing = this.climbing();
    const rate = this.inp.vs() > 300 ? this.inp.vs() : 1500;
    let hc = h, sPrev = 0;
    const capS = this.ccons.filter(x => isFinite(x.hi)).map(x => ({ s: x.s, hi: x.hi }));
    for (let i = act; i <= end; i++) {
      const l = p.getLeg(i); const s = sOf[i]; if (!isFinite(s) || Fms.isDisc(l)) { continue; }
      // climb profile: climb at the rate, capped by CLB constraints and the cruise altitude
      let up = climbing ? Math.min(crz, hc + rate * Math.max(0, s - sPrev) / gs * 60) : hc;
      for (const cp of capS) { if (cp.s >= s - 0.01 && cp.hi < up && cp.hi >= hc) { up = Math.max(hc, cp.hi); } }
      hc = up; sPrev = s;
      let alt = climbing ? up : h;
      let ang = 0, angSrc: WptPred['angSrc'] = '';
      const dp = this.segs.length ? this.hPath(s) : Infinity;
      if (dp < alt) {
        alt = dp;
        const sg = this.segs.find(x => s > x.s0 + 0.01 && s <= x.s1 + 0.01);
        if (sg) { ang = sg.ang; const k = this.dcons.find(x => x.idx === sg.bodIdx); angSrc = k ? k.src : 'C'; }
      } else if (this.spdDescent && this.todS !== null && s > this.todS) {
        alt = Math.max(0, this.todH - (s - this.todS) * FPN * tanD(this.perf.angle));
      }
      const w = this.window(l);
      const type: WptPred['type'] = w ? (this.vtype(i, cum, half) === 'C' ? 'CLB' : 'DES') : '';
      const phase: SpdPhase = alt < crz - 250 && (s < (this.todS ?? Infinity) || !this.pathAhead && !this.spdDescent) && climbing ? 'CLB' : s >= (this.todS ?? Infinity) ? 'DES' : 'CRZ';
      const sp = this.schedFor(phase === 'CRZ' && !climbing && this.phase === 'DES' ? 'DES' : phase, alt);
      const vs = ang > 0 ? -101.27 * gs * tanD(ang) : (climbing && alt < crz - 10 && alt > h + 10 ? rate : 0);
      this.pred.set(i, { alt, spd: sp.cas, mach: sp.isMach, vs, ang, angSrc, type });
    }
    void half;
  }

  // =========================================================================== speed command
  private schedFor(ph: SpdPhase, h: number): { cas: number; isMach: boolean } {
    const pf = this.perf;
    const s = ph === 'CLB' ? pf.climb : ph === 'DES' ? pf.descent : pf.cruise;
    let cas = schedCas(s, h), isMach = schedIsMach(s, h);
    if ((ph === 'CLB' || ph === 'DES') && pf.spdLim && h < pf.spdLim.alt + 1 && cas > pf.spdLim.cas) { cas = pf.spdLim.cas; isMach = false; }
    return { cas, isMach };
  }
  private updatePhase(): void {
    const f = this.fms, i = this.inp, h = i.alt(), vs = i.vs(), crz = this.crz();
    if (i.onGround()) { this.phase = 'DEP'; this.intv = null; this.latched = null; return; }
    const prev = this.phase;
    if (i.ga()) { if (this.phase !== 'GA') { this.phase = 'GA'; this.gaRev = f.rev; this.gaDest = f.dest ? f.dest.icaoStruct.ident : ''; } }
    if (this.phase === 'GA') {
      const dId = f.dest ? f.dest.icaoStruct.ident : '';
      if (dId !== this.gaDest) { this.phase = 'CLB'; }
      else if (f.rev !== this.gaRev && !i.ga()) { this.phase = 'APP'; }
    }
    if (this.phase === 'DEP') {
      const o = f.origin, pos = f.host.pos();
      const far = !o || gcNmLocal(pos.lat, pos.lon, o.lat, o.lon) > this.perf.dep.nm;
      const elev = o && isAirport(o) ? o.altitude / 0.3048 : 0;
      if (far || h > elev + this.perf.dep.agl) { this.phase = 'CLB'; }
    }
    if (this.phase === 'CLB' && crz > 0 && Math.abs(h - crz) <= 100 && Math.abs(vs) < 300) { this.phase = 'CRZ'; }
    if (this.phase === 'CRZ' && i.selSet() && i.sel() > h + 5000) { this.phase = 'CLB'; }       // SPD-9: step climbs > 5000 ft
    if ((this.phase === 'CRZ' || this.phase === 'CLB') && ((h < crz - 250 && vs < -300 && !(i.selSet() && i.sel() > h + 250)) || this.mode === VM.VPTH)) { this.phase = 'DES'; }
    if (this.phase === 'DES' && i.selSet() && i.sel() > h + 250 && vs > 300) { this.phase = 'CLB'; }
    if (this.phase !== 'GA' && this.phase !== 'DEP') {
      // SPD-12 (FMZ 7-36: 'Nearing the destination ... 15 flight-plan miles from the destination or 5 miles from the first approach
      // waypoint. Lowering the landing gear or flaps can also change the speed command to the approach speed schedule').  v0.71 (KDAB
      // 2026-10-16: holding at OMN, ~7 NM from KDAB, then climbing in the hold to FL350 and descending - the approach speed 200 stayed
      // all the way): the conditions are re-checked every cycle instead of latching APP; with 2 NM hysteresis it is left again (to CRZ /
      // CLB / DES by the vertical state) once none holds - gear / flaps keep it.  INFERRED (the book only names the way in).
      const dd = f.destDist(), pa = this.perf.app, cfg = i.gearDown() || i.flapIdx() > 0;
      const inDist = (lim: number): boolean => dd !== null && dd <= lim && f.closed;
      // the first approach waypoint = the first fix leg of the approach segment (a direct-to puts a PPOS leg in front of it)
      let firstIdx = -1;
      if (f.arr && f.arr.appr >= 0) {
        const s = f.plan.getSegment(SEG.APPR);
        for (let k = s.offset; k < s.offset + s.legs.length; k++) { const l = f.plan.getLeg(k); if (l.name && l.name !== 'PPOS') { firstIdx = k; break; } }
      }
      const act = f.plan.activeLateralLeg;
      const firstWithin = (lim: number): boolean => {
        if (!pa.first || firstIdx < 0 || act > firstIdx) { return false; }
        const d0 = f.distTo(firstIdx); return d0 !== null && d0 >= 0 && d0 <= lim;
      };
      const inAppSeg = (): boolean => firstIdx >= 0 && act > firstIdx;   // past the first approach waypoint
      // v1.32 (KCAE-KMYR 2026-10-25: the climb passed 11 NM from KMYR at FL335 -> APP, then 56 min of test-card airwork 25-60 NM away
      // kept it, because the approach legs had been sequenced on the way past - inAppSeg - and the 200 / 180 / 160 schedule stayed):
      // - the distance / first-approach-fix entry only applies on the way down (vertical phase DES, or already APP) - the book's 'nearing
      //   the destination'; a climb or the cruise passing close to the destination keeps CLB / CRZ.  Gear / flaps enter APP as before.
      // - past the first approach waypoint APP holds only while the aircraft is still on the approach: within the active leg's length
      //   + 5 NM of its fix (not flying away from it).
      // - a climb away (selector above, V/S > +300) with gear and flaps up leaves APP for CLB, as DES -> CLB.  INFERRED (the book only
      //   names the way in and the go-around).
      const onAppr = (): boolean => {
        if (!inAppSeg()) { return false; }
        const l = f.plan.tryGetLeg(act), c = l && l.calculated, d = f.distToActive();
        if (!c || d === null) { return true; }
        return d <= c.distanceWithTransitions / 1852 + 5;
      };
      const sel2 = i.selSet() ? i.sel() : h;
      const climbAway = sel2 > h + 250 && vs > 300;
      const down = this.phase === 'DES' || this.phase === 'APP';
      const vert = (): SpdPhase => crz > 0 && Math.abs(h - crz) <= 100 && Math.abs(vs) < 300 ? 'CRZ' : (climbAway ? 'CLB' : 'DES');
      if (cfg || (down && !climbAway && (inDist(pa.dist) || firstWithin(5)))) { this.phase = 'APP'; }
      else if (this.phase === 'APP' && (climbAway || (!inDist(pa.dist + 2) && !firstWithin(7) && !onAppr()))) { this.phase = vert(); }
    }
    if (this.phase !== prev) { this.latched = null; if (prev === 'DES' && this.phase === 'CLB') { this.intv = null; } }
    // v1.54 (KABE RNAV 2026-11-12: the FMS speed stayed latched at 247 kt from 8 NM out to touchdown, flaps 32): in APP a gear / flap
    // change clears a latched speed - the command goes to the approach schedule (FMZ 7-36: 'Lowering the landing gear or flaps can also
    // change the speed command to the approach speed schedule')
    const ck = `${i.gearDown() ? 1 : 0}|${i.flapIdx()}`;
    if (ck !== this.cfgKey) { if (this.phase === 'APP' && this.cfgKey !== '') { this.latched = null; } this.cfgKey = ck; }
  }
  private updateSpeed(): void {
    const f = this.fms, i = this.inp, h = i.alt(), pf = this.perf, ph = this.phase;
    let cas: number, isMach = false, both = false;
    if (ph === 'DEP') { cas = pf.dep.spd; }
    else if (ph === 'APP' || ph === 'GA') { cas = pf.appSpd(i.flapIdx(), ph === 'GA'); }
    else {
      const s = this.schedFor(ph, h); cas = s.cas; isMach = s.isMach; both = ph !== 'CRZ';
      // SPD-7: descent anticipation of the speed limit
      const lim = pf.spdLim;
      if (ph === 'DES' && lim && cas > lim.cas && h > lim.alt) {
        const dh = Math.max(1000, Math.abs(i.vs()) * (cas - lim.cas) / (0.75 * 60));
        if (h <= lim.alt + dh) { cas = lim.cas; isMach = false; both = false; }
      }
    }
    // waypoint speed constraints (SPD-16 / 17): climb - the next CLB constraint caps the legs before it; cruise / descent - the last
    // DES constraint passed applies after it, the next one is anticipated
    if (ph === 'CLB' || ph === 'DEP') {
      const k = this.ccons.find(x => x.spd > 0 && x.s > 0); if (k && k.spd < cas) { cas = k.spd; isMach = false; both = false; }
    } else if (ph === 'CRZ' || ph === 'DES') {
      const passed = this.lastDesSpd(); if (passed > 0 && passed < cas) { cas = passed; isMach = false; both = false; }
      const k = this.dcons.find(x => x.spd > 0 && x.s > 0);
      if (k && k.spd < cas) {
        const tas = (v: number): number => v * (1 + h / 1000 * 0.017), a = this.mode === VM.VPTH ? 0.5 : 0.75;
        const d = (tas(cas) ** 2 - tas(k.spd) ** 2) / (2 * a * 3600);
        if (k.s <= d + 0.5) { cas = k.spd; isMach = false; both = false; }
      }
    }
    // holding speed (SPD-13, spec_F PT-25)
    const hs = f.holdSpeed(); if (hs > 0 && hs < cas) { cas = hs; isMach = false; both = false; }
    let label: Vnav['spdLabel'] = 'SPD CMD';
    if (this.intv) { cas = this.intv.cas; isMach = false; both = false; label = 'SPD INTV'; }
    if (this.latched !== null) { cas = this.latched; isMach = false; both = false; label = 'LATCHED'; }
    const lim = vmoMmoCas(h);
    this.cannot = cas > lim + 0.5;
    if (this.cannot) { cas = lim; }
    this.spd = Math.round(cas); this.spdMach = Math.round(casToMach(cas, h) * 100) / 100; this.spdIsMach = isMach; this.spdBoth = both; this.spdLabel = label;
    if (ph === 'CLB' || ph === 'DES') {
      const sch = ph === 'CLB' ? pf.climb : pf.descent;
      if (!this.intv && this.latched === null && label === 'SPD CMD') { this.spdMach = sch.mach; }
    }
  }
  private lastDesSpd(): number {
    const p = this.fms.plan, act = p.activeLateralLeg;
    for (let i = act - 1; i >= 1; i--) {
      const l = p.getLeg(i); const sp = this.speedOf(l);
      if (sp > 0 && l.userData && l.userData.vtype !== 'C') { const w = this.window(l); void w; return sp; }
      if (sp > 0) { return sp; }
    }
    return 0;
  }
  /** SPD INTV entry (SPD-19a): 'cas', 'cas/.mm', '.mm', '/.mm'; DELETE cancels INTV / LATCHED */
  public setIntv(e: string): string | null {
    if (!this.perf.ok()) { return 'PERF-VNAV UNAVAILABLE'; }
    if (e === 'DELETE') { if (!this.intv && this.latched === null) { return 'INVALID DELETE'; } this.intv = null; this.latched = null; return null; }
    const m = /^(\d{2,3})?(?:\/?(\.\d{1,2}))?$/.exec(e); if (!m || (!m[1] && !m[2])) { return 'INVALID ENTRY'; }
    const h = this.inp.alt();
    let cas = m[1] ? +m[1] : 0; const mach = m[2] ? +('0' + m[2]) : 0;
    if ((m[1] && (cas < 75 || cas > 450)) || (m[2] && (mach < 0.3 || mach > 0.95))) { return 'INVALID ENTRY'; }
    if (!cas) { cas = machToCas(mach, h); }
    if (mach && cas > machToCas(mach, h)) { cas = machToCas(mach, h); }
    this.intv = { cas: Math.min(Math.round(cas), Math.round(vmoMmoCas(h))), mach: mach || casToMach(cas, h) }; this.latched = null; return null;
  }

  // =========================================================================== state machine (spec_H 7.1, AF-2 / AF-3)
  /** current altitude target for the direction of flight (VN-37) */
  public target(): number {
    const i = this.inp, h = i.alt(), sel = i.selSet() ? i.sel() : h;
    if (sel > h + 25) {
      const cap = this.ccons.find(x => isFinite(x.hi) && x.hi > h + 25 && x.s > 0);
      return cap ? Math.min(sel, cap.hi) : sel;
    }
    if (sel < h - 25) {
      let floor = -Infinity;
      if (this.inSeg) { floor = this.chainBod(this.inSeg); }
      else { const k = this.dcons.find(x => x.s > 0 && isFinite(x.lo) && x.lo < h - 25); if (k) { floor = k.lo; } }
      return Math.max(sel, floor);
    }
    return sel;
  }
  /** the bottom of the descent the segment belongs to: contiguous segments (no level flight between) form one descent (VN-42) */
  public chainBod(sg: Seg): number {
    let k = this.segs.indexOf(sg); if (k < 0) { return sg.h1; }
    while (k + 1 < this.segs.length && this.segs[k + 1].s0 <= this.segs[k].s1 + 0.1) { k++; }
    return this.segs[k].h1;
  }
  private capBand(): number { return Math.max(50, Math.abs(this.inp.vs()) / 10); }
  private go(m: number, now: number, why = ''): void {
    if (m === this.mode) { return; }
    const was = this.mode, i = this.inp;
    // latched speed (SPD-23): out of VPTH / VALT capture into a speed descent with the command more than 5 kt away
    if ((was === VM.VPTH || was === VM.VASL) && m === VM.VFLCH && Math.abs(i.cas() - this.spd) > 5) { this.latched = Math.round(i.cas()); }
    if (m === VM.VASL) { this.vaslEntry = { err: this.tgt - i.alt(), vs: i.vs() }; }
    if (m === VM.VPTH) { this.vsRaw = Math.min(0, i.vs()); this.vsT = 0; }                  // v0.65: the rate-limited command starts at the present V/S
    if (m === VM.VPTH) { this.latched = null; this.pathGoneT = -1; }   // v1.54: back on the path - the scheduled speed again (SPD-23 latch is for the speed descent)
    this.mode = m; void now; void why;
  }
  public update(now: number): void {
    const i = this.inp, f = this.fms;
    if (now - this.lastCalc > 1000 || f.rev !== this.calcRev) { this.lastCalc = now; this.calcRev = f.rev; this.compute(); }
    this.updatePhase(); this.updateSpeed();
    this.inHold = f.inHold();
    const on = i.vnavOn() && this.available();
    const h = i.alt(), vs = i.vs(), sel = i.selSet() ? i.sel() : h;
    // messages tied to the profile (independent of engagement)
    this.messages(now, on);
    if (!on) { this.mode = VM.OFF; this.arm = 0; this.wasOn = false; this.flchN = i.flchN(); this.selPrev = sel; return; }
    const flch = i.flchN() !== this.flchN && this.flchN >= 0; this.flchN = i.flchN();
    const selMoved = isFinite(this.selPrev) && Math.abs(sel - this.selPrev) > 1; this.selPrev = sel;
    void FMA_VN;
    if (!this.wasOn) { this.wasOn = true; this.engage(now); }
    // the FGC captured / holds on its own (e.g. the sim captured the selector): follow it
    // v0.71b (KDAB 2026-10-16 22:14:14: the sim began its capture of the 9,000 ft selector 431 ft above it at -1,380 fpm; VALT took the
    // present altitude, 9,450, as its target and climbed back to it): the FGC reports a capture only near the selector (its window
    // max(300, lead + 150) ft) - that capture is of the selector; FMA VASL until within 25 ft (ApLogic valtSet)
    if (i.simCap() && this.mode !== VM.VALT) { this.tgt = Math.abs(h - sel) < Math.max(300, Math.abs(vs) * 0.25 + 250) ? sel : Math.round(h / 10) * 10; this.go(VM.VALT, now, 'fgc'); }
    const tgt = this.target();
    switch (this.mode) {
      case VM.ARM: this.engage(now); break;
      case VM.VFLCH: {
        this.tgt = tgt;
        const climb = vs >= 0 ? this.tgt >= h - 25 : false;
        // path capture from a speed descent (VN-41)
        if (!climb && this.inSeg && i.lnav() && !this.inHold && !this.spdDescent) {
          if (Math.abs(this.vdev) <= Math.max(50, Math.abs(vs - this.vsPath) / 10) || this.vdev < 0) { this.go(VM.VPTH, now, 'capture'); break; }
        }
        if (Math.abs(h - this.tgt) <= this.capBand() || (climb ? h > this.tgt : h < this.tgt)) { this.go(VM.VASL, now, 'band'); break; }
        if (Math.abs(sel - h) <= 25 && Math.abs(this.tgt - h) <= 25) { this.go(VM.VALT, now); }
        break;
      }
      case VM.VASL: {
        if (selMoved) { this.tgt = tgt; if (Math.abs(this.tgt - h) > this.capBand() + 50) { this.go(this.inSeg && i.lnav() ? VM.VPTH : VM.VFLCH, now, 'sel'); break; } }
        const err = this.tgt - h;
        // capture law: from the entry V/S down to zero at the target, at least 150 fpm until 20 ft
        const k = Math.abs(this.vaslEntry.err) > 1 ? Math.abs(this.vaslEntry.vs / this.vaslEntry.err) : 4;
        let v = err * Math.max(2, Math.min(8, k));
        if (Math.abs(err) > 20) { v = Math.sign(err) * Math.max(150, Math.abs(v)); }
        this.vsCmd = Math.max(-4000, Math.min(4000, Math.round(v / 10) * 10));
        if (Math.abs(err) < 25 && Math.abs(vs) < 300) { this.go(VM.VALT, now); }
        break;
      }
      case VM.VALT: {
        if (flch && Math.abs(sel - h) > 250) { this.flchT = now; }
        if (this.flchT >= 0 && now - this.flchT > 2500) { this.flchT = -1; this.tgt = tgt; this.go(VM.VFLCH, now, 'flch'); break; }
        // v0.71b: still capturing its target (a capture of the selector taken over from the FGC) - the TOD / resume rules wait for it
        if (Math.abs(this.tgt - h) > 100) { break; }
        // climb resume after a cap waypoint (VN-38a)
        if (this.capPassedT > 0 && now - this.capPassedT < 5000 && sel > h + 250 && tgt > h + 250) { this.capPassedT = -1; this.tgt = tgt; this.go(VM.VFLCH, now, 'resume'); break; }
        // TOD (VN-21 / 39): path descent, or speed descent without constraints; late descent within 500 ft of the path (VN-40)
        const lower = sel < h - 250;
        if (lower && i.fmsSrc() && i.lnav()) {
          if (this.inSeg && !this.inHold && this.vdev <= 500 && this.vdev > -300) { this.tgt = tgt; this.go(VM.VPTH, now, 'tod'); break; }
          if (this.spdDescent && this.todS !== null && this.todS <= 0) { this.tgt = tgt; this.go(VM.VFLCH, now, 'tod-spd'); break; }
          // after the last BOD: speed descent to the selector (VN-25 / VN-42)
          if (!this.pathAhead && !this.spdDescent && this.lastBodPassed()) { this.tgt = tgt; this.go(VM.VFLCH, now, 'after-bod'); break; }
        }
        break;
      }
      case VM.VPTH: {
        // reversions (VN-43): Vmo + 10 (latch Vmo), hold / orbit, LNAV lost, path gone
        const vmo = vmoMmoCas(h);
        if (i.cas() > vmo + 10) { this.latched = Math.round(vmo); this.go(VM.VFLCH, now, 'vmo'); break; }
        // v1.54 (KABE RNAV 2026-11-12, legs 13 / 14 / 15: at each sequence the path segment vanished for one cycle while it was rebuilt ->
        // VPTH -> VFLCH -> VPTH, and SPD-23 latched the IAS): with LNAV and no hold, a path loss is acted on only after PATH_GONE_MS; the
        // last V/S command is held meanwhile
        // (not for the v0.71 'TOD moved ahead while level at its top' case below - that one goes to VALT at once)
        const todAhead = !this.inSeg && !this.inHold && i.lnav() && this.pathAhead && this.todS !== null && this.todS > 0.15 && Math.abs(h - this.todH) <= 200 && Math.abs(vs) < 500;
        if (!this.inHold && i.lnav() && !this.inSeg && !todAhead) {
          if (this.pathGoneT < 0) { this.pathGoneT = now; }
          if (now - this.pathGoneT < PATH_GONE_MS) { break; }
        } else { this.pathGoneT = -1; }
        if (this.inHold || !i.lnav() || !this.inSeg) {
          // v0.65 (route test 2026-10-13, 12,500 ft before CLFFF: VPTH -> VFLCH at -2,100 fpm to the next constraint): at the end of a
          // path piece the aircraft levels at that piece's bottom (PATH-6 BOD, VN-42) - VASL to it, VALT, the next TOD resumes VPTH
          if (!this.inSeg && !this.inHold && i.lnav() && isFinite(this.lastBod) && this.lastBod >= sel - 25 && Math.abs(h - this.lastBod) <= 600) {
            this.tgt = this.lastBod; this.go(VM.VASL, now, 'path-end-bod'); break;
          }
          // v0.71 (KDAB RNAV 34 2026-10-16 19:34:43: VALT 2,000 -> VPTH at the TOD, 1.3 s later -> VFLCH to EYORE 1,600A and 80 s of VFLCH
          // while level; the path was picked up again at 19:36:04): the TOD moved ahead (a constraint sequenced / the path rebuilt) while
          // the aircraft was still at its top - hold the level (VALT, VPTH armed) until the new TOD instead of a speed descent below the
          // path.  'As high as possible for as long as possible' (FMZ 7-22).
          if (!this.inSeg && !this.inHold && i.lnav() && this.pathAhead && this.todS !== null && this.todS > 0.15 && Math.abs(h - this.todH) <= 200 && Math.abs(vs) < 500) {
            this.tgt = Math.round(h / 10) * 10; this.go(VM.VALT, now, 'tod-ahead'); break;
          }
          if (!this.inSeg && !this.inHold && i.lnav()) { this.tgt = tgt; this.go(Math.abs(this.tgt - h) <= this.capBand() + 100 ? VM.VASL : (sel < h - 250 ? VM.VFLCH : VM.VASL), now, 'path-end'); break; }
          this.tgt = tgt; this.go(sel < h - 250 ? VM.VFLCH : VM.VASL, now, 'revert'); break;
        }
        this.tgt = tgt; this.lastBod = this.chainBod(this.inSeg);
        const v = this.vsPath - 2 * this.vdev;
        // v0.65 (the author: 'VNAV sometimes makes fairly aggressive jumps'): the command moves at most VS_RATE fpm/s (segment angle changes,
        // path capture, deviation corrections) - was a step
        const want = Math.max(this.vsPath - 1000, Math.min(this.vsPath + 1000, Math.min(0, v)));
        const dts = this.vsT > 0 ? Math.min(1, Math.max(0, (now - this.vsT) / 1000)) : 0; this.vsT = now;
        // above the path (late descent / re-capture) the pushover may be up to twice as brisk
        const rate = VS_RATE * (want < this.vsRaw && this.vdev > 100 ? 1 + Math.min(1, (this.vdev - 100) / 200) : 1);
        this.vsRaw += Math.max(-rate * dts, Math.min(rate * dts, want - this.vsRaw));
        this.vsCmd = Math.round(this.vsRaw / 10) * 10;
        if (Math.abs(h - this.tgt) <= this.capBand()) { this.go(VM.VASL, now, 'bod'); }
        break;
      }
    }
    // FLCH with VNAV engaged (AF-5): VFLCH towards the closer of the selector and the next constraint (2-3 s from VALT, VN-20)
    if (flch && this.mode !== VM.VALT && Math.abs(sel - h) > 250) { this.tgt = this.target(); this.go(VM.VFLCH, now, 'flch'); }
    // armed annunciations
    let arm = 0;
    if (this.mode === VM.ARM) { arm |= VARM.VNAV; }
    if ((this.mode === VM.VFLCH || this.mode === VM.VPTH) && Math.abs(this.tgt - h) > this.capBand()) { arm |= VARM.VASL; }
    if (this.pathAhead && !this.spdDescent && (this.mode === VM.VFLCH && vs < 0 || this.mode === VM.VALT && this.todS !== null && sel < h - 250)) { arm |= VARM.VPTH; }
    this.arm = arm;
  }
  /** AF-2: submode at VNAV engagement */
  private engage(now: number): void {
    const i = this.inp, h = i.alt(), vs = i.vs(), sel = i.selSet() ? i.sel() : h, tgt = this.target();
    this.tgt = tgt;
    if (Math.abs(sel - h) <= 250) { this.tgt = Math.abs(sel - h) <= 50 ? Math.round(h / 10) * 10 : sel; this.go(Math.abs(this.tgt - h) <= 25 ? VM.VALT : VM.VASL, now); return; }
    if (sel > h + 250) {
      // ambiguous (VN-14): selector above, next constraint a descent below the aircraft
      const nd = this.dcons.find(x => x.s > 0); const nc = this.ccons.find(x => x.s > 0);
      if (nd && (!nc || nd.s < nc.s) && nd.anchor < h - 250 && !(this.phase === 'CLB' || this.phase === 'DEP')) { this.go(VM.ARM, now); return; }
      if (tgt > h + 250) { this.go(VM.VFLCH, now); return; }
      this.tgt = Math.round(h / 10) * 10; this.go(VM.VALT, now); return;
    }
    // selector below
    if (this.inSeg && i.lnav() && Math.abs(this.vdev) <= 500) { this.go(VM.VPTH, now); return; }
    if (vs < -300 || (this.spdDescent && this.todS !== null && this.todS <= 0)) { this.go(VM.VFLCH, now); return; }
    this.tgt = Math.round(h / 10) * 10; this.go(VM.VALT, now);            // level before the TOD: VALT, VPTH armed (S3)
  }
  private lastBodPassed(): boolean {
    const p = this.fms.plan, act = p.activeLateralLeg;
    for (let i = act - 1; i >= 1; i--) { const l = p.getLeg(i); if (this.window(l)) { return true; } }
    return false;
  }
  /** a CLB cap waypoint was sequenced (FmsInstrument on leg change) */
  public noteSequenced(idx: number, now = Date.now()): void {
    const l = this.fms.plan.tryGetLeg(idx); if (!l) { return; }
    const w = this.window(l);
    if (w && isFinite(w.hi) && Math.abs(this.inp.alt() - w.hi) < 300 && idx !== this.lastSeqCap) { this.lastSeqCap = idx; this.capPassedT = now; }
  }
  /** vertical direct-to (VN-30 / DIR-4): constraints before leg idx removed, angle from present position (+10 s) */
  public vertDirect(idx: number): string | null {
    const f = this.fms, p = f.plan, act = p.activeLateralLeg, l = p.tryGetLeg(idx);
    if (!l || idx < act) { return 'INVALID DIRECT TO'; }
    const w = this.window(l); if (!w) { return 'INVALID DIRECT TO'; }
    for (let i = act; i < idx; i++) { const x = p.getLeg(i); if (this.window(x)) { p.setLegUserData(i, 'noAlt', true); } }
    const h = this.inp.alt(), s = f.distTo(idx), gs = Math.max(this.inp.gs(), 120);
    let msg: string | null = null;
    if (s !== null && w.anchor < h - 100) {
      const d = Math.max(0.5, s - gs * 10 / 3600);
      let a = Math.atan((h - w.anchor) / (d * FPN)) / D2R;
      if (a > 6) { a = 6; msg = 'VERT DIR OVER MAX ANG'; } else if (a < 1) { a = 1; msg = 'VERT DIR UNDER MIN ANG'; }
      p.setLegUserData(idx, 'angle', Math.round(a * 10) / 10);
      p.setLegUserData(idx, 'vtype', 'D');
    }
    f.touch(); this.lastCalc = -1e9;
    return msg;
  }
  // =========================================================================== messages (spec_H 5)
  private post(m: string, alert: boolean): void { if (!this.posted.has(m)) { this.posted.add(m); this.onMessage(m, alert); } }
  private messages(now: number, on: boolean): void {
    const i = this.inp, h = i.alt(), sel = i.selSet() ? i.sel() : h, gs = Math.max(i.gs(), 60);
    if (this.posted.has('FLT PATH ANGLE TOO STEEP') && this.lastCalc === now) { /* re-posted by compute only when it recurs */ }
    // TOD - 60 s: VTA, deviation scale, RESET ALT SEL? (VN-12 / VN-39)
    const tod = this.todS;
    if (on && tod !== null && tod > 0 && tod / gs * 3600 <= 60 && now - this.vtaT > 90000) {
      this.vtaT = now;
      if (sel >= h - 250 && now - this.resetT > 90000) { this.resetT = now; this.posted.delete('RESET ALT SEL?'); this.post('RESET ALT SEL?', true); }
    }
    // 1000 ft before a level-off at a constraint (not the selector): VTA
    if (on && (this.mode === VM.VFLCH || this.mode === VM.VPTH) && Math.abs(this.tgt - sel) > 50 && Math.abs(this.tgt - h) < 1000 && Math.abs(this.tgt - h) > 900 && now - this.vtaT > 30000) { this.vtaT = now; }
    // INCREASED DRAG REQUIRED (MSG-6)
    if (on && this.mode === VM.VPTH && i.idle() && i.cas() > this.spd + 5) {
      if (!this.posted.has('INCREASED DRAG REQUIRED')) { this.post('INCREASED DRAG REQUIRED', true); }
    } else { this.posted.delete('INCREASED DRAG REQUIRED'); }
    // CHECK ALT CONSTRAINT (MSG-3)
    const nc = [...this.ccons, ...this.dcons].filter(x => x.s > 0).sort((a, b) => a.s - b.s)[0];
    if (nc && nc.s < 30 && ((this.phase === 'DES' && this.ccons.indexOf(nc) >= 0 && !this.fms.missedActive && nc.anchor < h - 500) || (this.phase === 'CLB' && this.dcons.indexOf(nc) >= 0 && nc.anchor > h + 500))) {
      this.post('CHECK ALT CONSTRAINT', true);
    } else { this.posted.delete('CHECK ALT CONSTRAINT'); }
    // UNABLE NEXT ALT (MSG-9 'The aircraft is unable to meet the altitude constraint', ALERTING; thresholds INFERRED, OQ-16).
    // v0.36 (RNP test 2026-10-09: KAILE AT 11000 unreachable after a direct-to, VFLCH with VPTH armed - no message).
    //   climb constraint ahead: the altitude predicted at the waypoint (present VS and GS; 2500 fpm when not climbing yet) is more
    //     than 100 ft below its floor;
    //   descent constraint ahead: more than 6 deg (VNAV's maximum path angle) needed from the present position down to its ceiling,
    //     or - off the path, descending - the present VS reaches the waypoint more than 300 ft high within 3 minutes of it.
    // Posted once per waypoint and withdrawn from the CDU message list after 10 s with the constraint reachable again (or sequenced).
    // Altitude-terminated legs (CA / FA / VA: the leg ends where the altitude is reached) are not constraints at a point; the VS
    // prediction is used only in a speed descent (VFLCH, or VNAV off) - not while capturing / holding the preselector (VASL / VALT),
    // where the level-off is intended.  The condition must hold for 3 s (lift-off and mode-change transients).
    let un = -1;
    const lt = nc ? this.fms.plan.tryGetLeg(nc.idx) : null, altTerm = !!lt && (lt.leg.type === LegType.CA || lt.leg.type === LegType.FA || lt.leg.type === LegType.VA);
    if (nc && nc.s > 0.3 && !i.onGround() && !altTerm) {
      const tMin = nc.s / gs * 60, vs = i.vs();
      if (this.ccons.indexOf(nc) >= 0 && isFinite(nc.lo) && nc.lo > h + 100) {
        if (h + (vs > 300 ? vs : 2500) * tMin < nc.lo - 100) { un = nc.idx; }
      } else if (this.dcons.indexOf(nc) >= 0 && isFinite(nc.hi) && h > nc.hi + 100) {
        const need = Math.atan((h - nc.hi - 100) / (nc.s * FPN)) / D2R;     // 6 deg from here still more than 100 ft high
        const spdDes = this.mode === VM.VFLCH || this.mode === VM.OFF;
        if (need > 6 || (spdDes && vs < -300 && tMin < 3 && h + vs * tMin > nc.hi + 300)) { un = nc.idx; }
      }
    }
    if (un >= 0) {
      if (un !== this.unCand) { this.unCand = un; this.unSince = now; }
      this.unOkT = now;
      if (un !== this.unIdx && now - this.unSince >= 3000) { this.unIdx = un; this.posted.delete('UNABLE NEXT ALT'); this.post('UNABLE NEXT ALT', true); }
    } else {
      this.unCand = -1;
      if (this.unIdx >= 0 && now - this.unOkT > 10000) { this.unIdx = -1; this.posted.delete('UNABLE NEXT ALT'); this.onClearMessage('UNABLE NEXT ALT'); }
    }
  }
  /** VTA lit (VN-12, INFERRED 10 s) */
  public vta(now: number): boolean { return now - this.vtaT < 10000; }
  /** vertical deviation scale shown (VN-13): within 60 s of the TOD, in a path segment, or VPTH armed */
  public vdevShown(): boolean {
    if (!this.pathAhead || this.spdDescent) { return false; }
    const gs = Math.max(this.inp.gs(), 60);
    return !!this.inSeg || (this.todS !== null && this.todS > 0 && this.todS / gs * 3600 <= 60) || (this.arm & VARM.VPTH) !== 0;
  }
}

function gcNmLocal(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = Math.PI / 180, dLat = (lat2 - lat1) * r, dLon = (lon2 - lon1) * r;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(a))) * 3440.065;
}
void LegType;
