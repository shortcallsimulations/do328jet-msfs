/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET FADEC thrust lever / idle logic (v0.26b, 2026-10-08).  the author: 'I'd like the full flight model including flight idle modeled'.
// Sources: TMJ 76 Engine Controls 3.3 / Fig. 6 ('There is only one IDLE position. Ground idle is selected by weight on wheels (WOW).
// Flight idle is selected by weight off wheels (WOFW)'; TLA: IDLE 8 deg, MAX CRUISE 44, MAX CLIMB 52, TAKE OFF 70), TMJ 77 Engine
// Indication p16-17 (amber idle tick: ground idle N2 57 % at sea level, flight idle N2 65 % below 15,000 ft).
//   lever      the throttle key events (axes, F1-F4, increments ...) are intercepted by the SDK ThrottleLeverManager and move a virtual
//              lever 0 (IDLE) .. 1 (TAKE OFF); no reverse (clamped at idle).  Published as ENG.TLA_n (%); every lever-angle cam switch
//              (ground spoilers 15 deg, T/O CONF 36 deg, gear warning 40 deg ...) reads it.
//   command    GENERAL ENG THROTTLE LEVER POSITION:n = the FADEC's command to the sim engine.  On the ground (or engine not running) it
//              is the lever (ground idle = the sim's low idle N2 57.5 %, engines.cfg).  In the air the lever range is laid over a
//              throttle FLOOR that holds flight idle N2 65 %: command = floor + lever x (1 - floor), so TAKE OFF stays 100 % and
//              the lever has no dead band above idle.  The floor is learned (integrator on the N2 error) while the lever sits at idle
//              and frozen above it.  (The sim's own in-flight idle is ~55-56 % N2 and falls with altitude.)
//   INFERRED   flight idle above 15,000 ft kept at 65 % (the manual gives the altitude dependence, not the values); the lever to
//              N1 law above idle = the sim's throttle law (the real FADEC schedules N1 between the rating detents).
//   v0.85c     RATING SCHEDULE (the author, KCVG-KCLE 2026-10-19: 'max cruise and climb not enough to maintain airspeed at FL250', 'check N1
//              settings for climb' - the MAX CLIMB detent gave 80 % N1 from 3,000 to 10,000 ft, MAX CRUISE could not hold 269 KIAS at FL246):
//              in the air each detent holds a rated N1 - MAX CRUISE / MAX CLIMB / TAKE OFF (ratingN1) - and the lever between the detents
//              interpolates the N1 target (leverN1; the idle end = the measured flight-idle N1).  The command = the old lever law
//              (feed-forward) + a PI trim on the N1 error (KP / KI, anti-windup at the throttle limits); the trim is kept while the
//              lever moves, cleared at idle.  Ratings ESTIMATED (no PW306B rating table): MAX CLIMB 94 % at sea level -> 98 % at FL250 and
//              above, MAX CRUISE 2 % below it (FL246 ~96 % = high-speed cruise towards Mmo .66; flight test FL350 ISA+10 97.6 % M0.683),
//              TAKE OFF = the TOLD law (toN1); flat-rated to ISA+15, -0.1 %/deg above.  On the ground the command stays the lever.
//   v0.40      gust lock (pedestal T-bar, L:DO328_GUST_LOCK = 1) - the click spot only engages it with both levers at IDLE
//              (make_cfg quad_components).
//   v1.23      (the author 2026-10-25: 'I believe i should be able to add some power with the gust lock engaged. Checklist doesn't have
//              removing it until before takeoff'): TMJ 27 Flight Controls 9.3.1.1 - 'The interlock also prevents the thrust levers
//              from being advanced above MAX CRUISE when the locks are engaged.'  While ON the levers move freely from IDLE up to
//              MAX CRUISE (TLA 44 deg = lever 0.581); a command beyond is held there and a lever found beyond is put back (was: held
//              at IDLE).  The T-bar's ON position moves to just ahead of the MAX CRUISE row (main .blend, clip ped_gust).
//   v1.32      hardware throttle axes go through the EFB calibration and the detent snap (shared/ThrottleCal.ts): the axis events
//              (AXIS_THROTTLE[n]_SET, THROTTLE[n]_AXIS_SET_EX1) are mapped per lever onto the detents before they reach the lever;
//              click spots, wheel and increment keys unchanged.  The last raw axis position is published per lever for the EFB page.
//   v1.77      COLD-DAY RATING (flight-model check of the 2026-11-12 recording, proposal B; the author picked it for overnight work 2026-11-15):
//              MAX CLIMB held the physical N1 schedule at every temperature below the ISA+15 corner, so a colder day got more corrected N1
//              and more thrust (FL225 ISA-6: N1 97.5 = corrected 107.3, ~11 % more thrust per engine than the ISA+9 day at the same N1,
//              2,226 fpm vs 1,592).  A FADEC flat-rates: below ISA+10 the MAX CLIMB / MAX CRUISE ratings now hold the CORRECTED N1
//              (N1 / sqrt(theta)) of the ISA+10 schedule, so the physical N1 falls ~0.2 % per deg C colder (FL225 ISA-6: 94.4 %).
//              ISA+10 and warmer unchanged (ISA+10 days matched the climb chart).  TAKE OFF (toN1, the TOLD law) unchanged.
//   v1.83      IDLE LEARNING (the author 2026-11-16: 'something seems weird with lh engine' - N1 split at idle): the flight-idle N1 at the
//              bottom of the lever law was learned per engine as an EMA of the N1 whenever the lever sat in the 2 % idle gate - also while
//              the engine was still spooling down, so the two engines learned different idles and the lever law split them by a few % N1.
//              Now it is learned only while the N1 is settled (|dN1/dt| < IDLE_SETTLED %/s), the gate is IDLE_GATE 3 %, and both engines
//              use the mean of the learned values (one FADEC schedule; a single engine running uses its own).  (The split at power in
//              live session 2 was the levers themselves - 65 / 68 %.)
//   v1.83      COMPRESSOR STALL (Failures app, FAIL.STALL_LH / RH; the author: 'can we add compressor stall to the failures'): with the failure
//              set and the engine running, the lever above STALL.P_ON (about MAX CRUISE - 8 deg TLA) makes the engine surge: every
//              PERIOD s (random) the FADEC's command collapses to DIP_U for DIP_S s (N1 / N2 roll back ~5-15 %), a bang (L:DO328_SND_
//              ENG_STALL_n, sound.xml one-shot) and +ITT_PER deg C on the EICAS ITT (ENG.ITT_ADD_n, decaying at ITT_DECAY deg/s, at most
//              ITT_MAX).  Pulling the lever below STALL.P_OFF for CLEAR_S s stops the surging; advancing it again brings it back (the
//              failure stays until repaired).  Surging for FLAMEOUT_S s in total without a clear flames the engine out (FAIL.FLAMEOUT_n -
//              the airstart procedure relights it).  Shape / numbers INFERRED (no PW306B surge data; QRH has no stall procedure).
import { KeyEventData, ThrottleKeyEventHandlerController, ThrottleLeverManager } from '@microsoft/msfs-sdk';
import { THR_CAL, ThrCal, axisToLever, calDefault, parseCal } from '../shared/ThrottleCal';
import { HOST_BUS } from './KeyHooks';
import { ENG, FAIL } from '../shared/LVars';
import { clamp, num, setL } from '../shared/SimUtil';
import { toN1 } from '../shared/Told';

const FI_N2 = 65;            // % flight idle (TMJ 77)
const KI = 0.003;            // floor integrator, per % N2 error per second (engine lag ~2.5 s, static gain ~64 % N2 per unit throttle)
const FLOOR0 = 0.13;         // starting guess (flight test 2026-10-08c: 65 % N2 at ~14 % throttle)
const FLOOR_MAX = 0.45;
const IDLE_GATE = 0.03;      // lever below this = in the idle gate (v1.83: was 0.02)
const IDLE_SETTLED = 0.3;    // v1.83: % N1 per second - learn the flight-idle N1 only when it has settled
/** v1.83 compressor stall (INFERRED) - lever fractions, seconds, throttle, deg C */
export const STALL = { P_ON: 0.45, P_OFF: 0.38, CLEAR_S: 4, PERIOD: [1.2, 2.6], DIP_S: [0.35, 0.6], DIP_U: 0.25, ITT_PER: 45, ITT_DECAY: 12,
  ITT_MAX: 260, FLAMEOUT_S: 45, SND_MS: 760, SND_GAP: 150 } as const;
// v0.85c rating schedule (ESTIMATED) - thrust lever angles of the detents (TMJ 76 3.3 Fig. 6) and the physical N1 ratings
export const DETENT = { IDLE: 8, MCR: 44, MCL: 52, TO: 70 } as const;
/** v1.23: the gust lock interlock stops the levers at MAX CRUISE (TMJ 27 9.3.1.1) - lever fraction 0 IDLE .. 1 TAKE OFF */
export const GUST_MAX = (DETENT.MCR - DETENT.IDLE) / (DETENT.TO - DETENT.IDLE);
export const RATING = { MCL_SL: 94.0, MCL_HI: 98.0, MCL_HI_FT: 25000, MCR_DELTA: 2.0, CORNER_ISA: 15, HOT: 0.1, COLD_ISA: 10 } as const;
const KP_N1 = 0.004;         // throttle per % N1 error (immediate part; the sim engine's N1 gain is ~75-85 % per unit throttle up high)
const KI_N1 = 0.0015;        // throttle per % N1 error per second (engine lag ~2.5-3 s -> loop time constant ~8 s)
const TRIM_MIN = -0.5, TRIM_MAX = 0.6;
/** rated physical N1 (%) for a detent at pressure altitude paFt / OAT oatC */
export function ratingN1(kind: 'MCR' | 'MCL' | 'TO', paFt: number, oatC: number): number {
  const to = toN1(paFt, oatC);
  if (kind === 'TO') { return to; }
  const isa = 15 - 1.98 * Math.max(0, paFt) / 1000, corner = isa + RATING.CORNER_ISA, cold = isa + RATING.COLD_ISA;
  let mcl = RATING.MCL_SL + (RATING.MCL_HI - RATING.MCL_SL) * clamp(paFt / RATING.MCL_HI_FT, 0, 1);
  if (oatC > corner) { mcl -= RATING.HOT * (oatC - corner); }
  else if (oatC < cold) { mcl *= Math.sqrt(Math.max(173, oatC + 273.15) / (cold + 273.15)); }   // v1.77: corrected N1 held below ISA+10
  mcl = Math.min(mcl, to);
  return kind === 'MCL' ? mcl : Math.min(mcl - RATING.MCR_DELTA, mcl);
}
/** v0.85c: the N1 target for lever position p (0 IDLE .. 1 TAKE OFF): linear between the detents; idleN1 = the flight-idle N1 */
export function leverN1(p: number, idleN1: number, mcr: number, mcl: number, to: number): number {
  const tla = DETENT.IDLE + clamp(p, 0, 1) * (DETENT.TO - DETENT.IDLE);
  if (tla <= DETENT.MCR) { return idleN1 + (tla - DETENT.IDLE) / (DETENT.MCR - DETENT.IDLE) * (mcr - idleN1); }
  if (tla <= DETENT.MCL) { return mcr + (tla - DETENT.MCR) / (DETENT.MCL - DETENT.MCR) * (mcl - mcr); }
  return mcl + (tla - DETENT.MCL) / (DETENT.TO - DETENT.MCL) * (Math.max(mcl, to) - mcl);
}

export class FadecLogic {
  private readonly bus = HOST_BUS;                    // v0.29: shared - the SDK key event manager is bound to one bus (KeyHooks.ts)
  private readonly tlm: ThrottleLeverManager;
  private ready = false;
  private floor = [FLOOR0, FLOOR0];
  private trim = [0, 0];                              // v0.85c N1 loop trim (throttle fraction)
  private idleN1 = [NaN, NaN];                        // v0.85c measured flight-idle N1
  private lastT = 0;
  private last: Record<string, number> = {};
  private cal: ThrCal = calDefault();                 // v1.32 hardware throttle calibration + detent snap
  private calSeq = -1;
  private raw = [-1, -1];                             // v1.32 last hardware axis position per lever (0..1, -1 = none yet)
  private n1Prev = [NaN, NaN];                        // v1.83 idle learning: last N1 (settled test)
  private settledS = [0, 0];                          // v1.83 idle learning: seconds the N1 has been settled in the idle gate
  // v1.83 compressor stall state per engine
  private st = [0, 1].map(() => ({ surging: false, next: 0, dipEnd: 0, below: 0, itt: 0, surgeS: 0, sndOff: 0, sndOn: false }));
  /** random source (bench override) */
  public rnd: () => number = Math.random;

  constructor() {
    // no reverse thrust: the lever stops at IDLE (cut-off is the sim mixture, EngLogic / CasLogic)
    this.tlm = new ThrottleLeverManager(this.bus, () => { this.ready = true; },
      { throttleLeverHandler: (_i, _cur, next) => Math.max(0, FadecLogic.gustLocked() ? Math.min(next, GUST_MAX) : next),
        keyEventHandler: (d, ctl) => this.onAxis(d, ctl) });
    this.loadCal();
  }

  private static readonly AXIS: Record<string, number> = {
    AXIS_THROTTLE_SET: 0, THROTTLE_AXIS_SET_EX1: 0, AXIS_THROTTLE1_SET: 1, THROTTLE1_AXIS_SET_EX1: 1, AXIS_THROTTLE2_SET: 2, THROTTLE2_AXIS_SET_EX1: 2,
  };
  /** v1.32: hardware axis -> calibrated, snapped lever position (both levers for the 'all throttles' axis) */
  private onAxis(d: Readonly<KeyEventData>, ctl: ThrottleKeyEventHandlerController): boolean {
    const which = FadecLogic.AXIS[d.key];
    if (which === undefined || d.value0 === undefined) { return false; }
    const h = clamp((d.value0 + 16384) / 32768, 0, 1);
    for (const n of which === 0 ? [1, 2] : [which]) {
      this.raw[n - 1] = h;
      ctl.setRawThrottleLeverPosition(axisToLever(h, this.cal, n - 1) * 16384, n, d.key);
    }
    return true;
  }
  private loadCal(): void {
    let s = '';
    try { if (typeof GetStoredData === 'function') { s = GetStoredData(THR_CAL.KEY) || ''; } } catch (e) { s = ''; }
    this.cal = parseCal(s);
  }

  private static gustLocked(): boolean {
    return num(ENG.GUST_LOCK) > 0.5;
  }

  private set(name: string, v: number): void {
    if (this.last[name] === undefined || Math.abs(this.last[name] - v) > 0.05) { this.last[name] = v; setL(name, v); }
  }

  public update(now: number): void {
    const dt = this.lastT ? clamp((now - this.lastT) / 1000, 0, 0.5) : 0;
    this.lastT = now;
    const air = num('SIM ON GROUND', 'bool') < 0.5;
    const seq = num(THR_CAL.SEQ);
    if (seq !== this.calSeq) { this.calSeq = seq; this.loadCal(); }                // v1.32: the EFB saved a new calibration
    this.set(THR_CAL.RAW_1, this.raw[0] < 0 ? -1 : this.raw[0] * 100); this.set(THR_CAL.RAW_2, this.raw[1] < 0 ? -1 : this.raw[1] * 100);
    for (const n of [1, 2] as const) {
      const tlaV = n === 1 ? ENG.TLA_1 : ENG.TLA_2, flV = n === 1 ? ENG.FLOOR_1 : ENG.FLOOR_2;
      const simThr = `GENERAL ENG THROTTLE LEVER POSITION:${n}`;
      if (!this.ready) {                                   // key interception not up yet: the sim's own throttle is the lever
        this.set(tlaV, clamp(num(simThr, 'percent'), 0, 100));
        continue;
      }
      if (FadecLogic.gustLocked() && this.tlm.getThrottleLeverPos(n) > GUST_MAX) { this.tlm.setThrottleLeverPos(n, GUST_MAX); }   // v1.23 gust lock: up to MAX CRUISE
      const p = clamp(this.tlm.getThrottleLeverPos(n), 0, 1);
      this.set(tlaV, p * 100);
      const running = num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5;
      const starting = num(n === 1 ? ENG.START_L : ENG.START_R) > 0;
      let u = p;
      const i = n - 1;
      if (air && running && !starting) {
        const n1 = num(`TURB ENG N1:${n}`, 'percent');
        if (p < IDLE_GATE) {
          if (dt > 0) {
            const n2 = num(`TURB ENG N2:${n}`, 'percent');
            this.floor[i] = clamp(this.floor[i] + KI * (FI_N2 - n2) * dt, 0, FLOOR_MAX);
            const still = !isNaN(this.n1Prev[i]) && Math.abs(n1 - this.n1Prev[i]) / dt < IDLE_SETTLED;     // v1.83: settled for 2 s
            this.settledS[i] = still ? this.settledS[i] + dt : 0;
            if (this.settledS[i] >= 2) { this.idleN1[i] = isNaN(this.idleN1[i]) ? n1 : this.idleN1[i] + (n1 - this.idleN1[i]) * Math.min(1, dt / 5); }
          }
          this.trim[i] = 0;
          u = this.floor[i] + p * (1 - this.floor[i]);
        } else {
          this.settledS[i] = 0;
          // v0.85c: rated N1 at the detents, PI trim over the old lever law
          const pa = num('PRESSURE ALTITUDE', 'feet'), oat = num('AMBIENT TEMPERATURE', 'celsius');
          const mcr = ratingN1('MCR', pa, oat), mcl = ratingN1('MCL', pa, oat), to = ratingN1('TO', pa, oat);
          const idle = this.idleFor(i, mcr);                                     // v1.83: shared flight-idle N1
          const tgt = leverN1(p, idle, mcr, mcl, to), err = tgt - n1;
          const ff = this.floor[i] + p * (1 - this.floor[i]);
          const raw = ff + this.trim[i] + KP_N1 * err;
          // anti-windup: no integration into a throttle limit
          if (dt > 0 && !(raw >= 1 && err > 0) && !(raw <= this.floor[i] && err < 0)) { this.trim[i] = clamp(this.trim[i] + KI_N1 * err * dt, TRIM_MIN, TRIM_MAX); }
          u = clamp(ff + this.trim[i] + KP_N1 * err, this.floor[i], 1);
          this.set(n === 1 ? ENG.N1TGT_1 : ENG.N1TGT_2, tgt);
        }
      } else { this.trim[i] = 0; }
      this.n1Prev[i] = num(`TURB ENG N1:${n}`, 'percent');
      u = this.stall(i, now, dt, p, running && !starting, u);                    // v1.83 compressor stall
      this.set(flV, this.floor[n - 1] * 100);
      const cmd = clamp(u * 100, 0, 100);
      if (Math.abs(num(simThr, 'percent') - cmd) > 0.05) { SimVar.SetSimVarValue(simThr, 'percent', cmd); }
    }
  }

  /** v1.83: the flight-idle N1 the lever law starts from - the mean of the engines' learned values (one schedule), else this engine's,
   *  else the old default */
  private idleFor(i: number, mcr: number): number {
    const a = this.idleN1[0], b = this.idleN1[1];
    const both = !isNaN(a) && !isNaN(b) && num(`GENERAL ENG COMBUSTION:${2 - i}`, 'bool') > 0.5 && Math.abs(a - b) < 8;
    if (both) { return (a + b) / 2; }
    return isNaN(this.idleN1[i]) ? Math.min(55, mcr) : this.idleN1[i];
  }

  /** v1.83 compressor stall (see the header): returns the (possibly collapsed) throttle command */
  private stall(i: number, now: number, dt: number, p: number, running: boolean, u: number): number {
    const s = this.st[i], n = i + 1;
    const failed = num(i === 0 ? FAIL.STALL_LH : FAIL.STALL_RH) > 0.5 && running;
    if (!failed) { s.surging = false; s.below = 0; s.surgeS = 0; }
    else if (!s.surging) {
      if (p >= STALL.P_ON) { s.surging = true; s.next = now + 300 + this.rnd() * 500; s.below = 0; }   // first surge almost at once
    } else {
      s.below = p <= STALL.P_OFF ? s.below + dt : 0;
      if (s.below >= STALL.CLEAR_S) { s.surging = false; s.surgeS = 0; s.dipEnd = 0; }
    }
    if (s.surging) {
      s.surgeS += dt;
      if (now >= s.next) {
        s.dipEnd = now + 1000 * (STALL.DIP_S[0] + this.rnd() * (STALL.DIP_S[1] - STALL.DIP_S[0]));
        s.next = now + 1000 * (STALL.PERIOD[0] + this.rnd() * (STALL.PERIOD[1] - STALL.PERIOD[0]));
        s.itt = Math.min(STALL.ITT_MAX, s.itt + STALL.ITT_PER);
        if (!s.sndOn && now >= s.sndOff + STALL.SND_GAP) { s.sndOn = true; s.sndOff = now + STALL.SND_MS; setL(n === 1 ? ENG.SND_STALL_1 : ENG.SND_STALL_2, 1); }
      }
      if (s.surgeS >= STALL.FLAMEOUT_S) {                                        // sustained surging: flameout (airstart relights)
        setL(i === 0 ? FAIL.FLAMEOUT_LH : FAIL.FLAMEOUT_RH, 1); s.surging = false; s.surgeS = 0;
      }
    }
    if (!s.surging || now >= s.dipEnd) { s.itt = Math.max(0, s.itt - STALL.ITT_DECAY * dt); }
    if (s.sndOn && now >= s.sndOff) { s.sndOn = false; s.sndOff = now; setL(n === 1 ? ENG.SND_STALL_1 : ENG.SND_STALL_2, 0); }
    this.set(n === 1 ? ENG.ITT_ADD_1 : ENG.ITT_ADD_2, Math.round(s.itt));
    this.set(n === 1 ? ENG.STALL_1 : ENG.STALL_2, !failed ? 0 : s.surging ? 2 : 1);
    return s.surging && now < s.dipEnd ? Math.min(u, STALL.DIP_U) : u;
  }
}
