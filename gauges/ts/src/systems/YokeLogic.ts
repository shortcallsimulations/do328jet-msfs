/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - control wheel switches (v0.33 yoke pass, 2026-10-09; model build_simaids.py v3, behaviours make_cfg.py yoke_components).
// Sources: TMJ 27 Fig. 21 'Elevator Main Trim Switches' + 5.4 (elevator trim), Dornier_328Jet-Autoflight 'EXTERNAL SWITCHES' /
// 'Autopilot Disengage', TMJ AFCS 3.8 / 3.9.4.
//   PITCH TRIM   double rocker on each wheel; both rockers move together in the sim (one click).  While held: elevator trim runs at the
//                fast rate below 200 KCAS, slow above (MADC 1 relay 55CC; L:DO328_FCTL_TRIM_SPD_FAIL 1 = stuck fast, 2 = stuck slow as on
//                the FLT CTL page).  Captain and F/O in opposite directions -> nothing ('no priority circuit ... the actuators will stop').
//                Power: ESS BUS, CB B8 ELEV TRIM (v0.41, was B7); locked out while STBY ELEV is latched (PedTrimLogic).  Rates ESTIMATED (no data): 8 % / 2.5 % of the trim range per second.
//                Mouse: hold the upper half (ND) / lower half (NU); wheel up = ND, down = NU (0.25 s pulse per notch).
//                'With the autopilot engaged, anytime the pilot commands manual electric trim to run the autopilot will disengage'
//                (TMJ AFCS 3.8, Autoflight 'Activating the normal or STBY elevator trim switches').
//                Fail-safe: a hold longer than 20 s is dropped (a lost mouse release must not make a runaway).
//   AP DISC      disengages the autopilot (the click itself sends AUTOPILOT_OFF; the yaw damper stays - TMJ AFCS 3.8); pushed again at
//                least 1 s after any disengage it cancels the flashing red AP on both PFDs (ApLogic.apDiscPressed).  A hardware
//                'autopilot off' binding (K:AUTOPILOT_OFF, observed and passed through by KeyHooks) does the same.
//   TCS          L:DO328_YK_TCS_<L|R> = 1 while held (mouse hold; animated) - v0.36 function in ApLogic.tcs (servos released while held,
//                references synchronized and the AP re-engaged at the release, speed bug to the present IAS).
//   AUTO-TRIM    v1.83 (the author 2026-11-16: 'for a second there was a big difference between FD and actual pitch').  The sim's autopilot
//                flies pitch with the elevator TRIM unless systems.cfg [AUTOPILOT] pitch_use_elevator_only = 1 (SDK: 'the autopilot will
//                not use trim for pitch inputs'), so the nose can only move as fast as the trim runs: on every s2 approach the pitch rose
//                at ~0.15 deg/s while the FD asked for 3-5.6 deg more (ELEVATOR POSITION 0 throughout, ai.cfg pitchPID x0.75 / x1 made no
//                difference).  The 328's FGC drives an elevator servo and trims behind it ('auto trim', TMJ AFCS - the pitch trim servo
//                offloads the elevator servo).  With pitch_use_elevator_only = 1 + autopilot_resets_trim_when_not_used = 0 the sim AP
//                moves the elevator; this auto-trim then runs the main trim towards the elevator (nose-up elevator -> nose-up trim) while
//                the AP is engaged and the elevator stays beyond AT.DB_ON for AT.ON_MS, at min(AT.RATE, AT.K x |elevator|) per second,
//                until it is inside AT.DB_OFF.  Same power / lock-outs as the manual trim; a manual trim command wins (and disengages the
//                AP as before).  With the cfg's default trim-driven AP the elevator stays at 0 and this never runs.  Rates ESTIMATED.
//                L:DO328_AP_AUTOTRIM = 1 while running (+-1 = direction), L:DO328_AP_AUTOTRIM_OFF = 1 disables it (flight test).
//   v1.90        (KCMH take-off 2026-11-17, s3 squawk 9 - 'A/P seemed to give up on FLCH'): the AP engaged at 750 ft with the trim at 0 %
//                and ~14 % elevator held; the auto-trim then ran nose-up WITHOUT A BREAK for 38 s (0 -> 45 %), also through the 8-10 deg
//                pitch overshoot above the AP's reference (pitch 22.6 deg, V/S 5,300 vs 3,700 commanded, IAS 167 -> 126 kt) - the sim AP's
//                elevator stayed +1..+4 % (never nose-down), so a trim that follows the elevator SIGN kept adding nose-up.  FCOM
//                Autoflight p17 / TMJ 22: the auto pitch trim is a follow-up of the elevator servo - it senses the servo load (current)
//                and runs above a calibrated threshold until the load is gone.  Now (all ESTIMATED / INFERRED, flight test):
//                  - slower: rate min(AT.RATE, AT.K x |elevator|), K 0.25 -> 0.15 /s, cap 2.5 -> 1.5 %/s.  Recorder fit (cruise, 9,800
//                    samples, rms 0.1 deg): AoA = 0.15 + 0.151 x elevator % + 0.183 x trim % - a trim % is worth ~0.6-1.2 elevator %, so
//                    the old law offloaded the elevator in ~3-6 s, as fast as the sim AP's own pitch loop moves it: in the KCMH sag
//                    (1796-1803) the trim ran 0 -> 20 % at the cap while the AP's elevator was still 18-25 % -> the overshoot.  The
//                    follow-up now has a ~8-15 s time constant.  The servo 'load' stays the elevator deflection: in the sim the pilot
//                    takes over a deflection, not a force, so a dynamic-pressure scaled threshold would leave a bigger disconnect bump
//                    at approach speeds (estimate: ~6 % elevator left untrimmed at 110 kt);
//                  - never trims the attitude further from the AP's pitch reference (AUTOPILOT PITCH HOLD REF): no nose-up trim while
//                    the pitch is more than P_GATE above it, no nose-down while more than P_GATE below (ignored beyond P_GATE_MAX - a
//                    reference the sim does not keep up in some mode); L:DO328_AP_AUTOTRIM_GATE = 1 while it holds.  The replay of the
//                    KCMH take-off (atrim_bench) stops the trim at ~23 % at the start of the overshoot instead of 45 %.
//                  - EL MISTRIM NOSE UP / NOSE DN (CAS, CasTable 'airplane mistrimmed in pitch with the autopilot engaged'): the
//                    elevator beyond MIS_ON for MIS_MS, until below MIS_OFF.  NOSE UP = the airplane would pitch up at a disconnect (servo
//                    holding nose-down), NOSE DN the opposite - INFERRED reading of the message.  L:DO328_AP_MISTRIM +1 / -1.
//                  - EL TRIM FAIL (CAS 'electrical trim inoperative ... does not support the autopilot pitch actuator'): AP engaged with
//                    the main trim unpowered / locked out (ESS BUS, CB B8, STBY ELEV latched).  L:DO328_AP_TRIM_FAIL.
//                L:DO328_AP_SERVO_LOAD = the servo load used (= elevator, recorder 'at_load_x1000').
import { CB } from '../shared/Cb';
import { dc, num, setL } from '../shared/SimUtil';

export const YK_LV = {
  TRIM: (s: string): string => `L:DO328_YK_TRIM_${s}`,          // mouse hold: -1 ND, +1 NU (make_cfg)
  PE: (s: string): string => `L:DO328_YK_TRIMPE_${s}`,          // wheel pulse end, sim time s
  PD: (s: string): string => `L:DO328_YK_TRIMPD_${s}`,          // wheel pulse direction
  APD_N: (s: string): string => `L:DO328_YK_APD_N_${s}`,        // AP DISC click counter
  CMD: 'L:DO328_YK_TRIM_CMD',                                    // resulting command (-1 / 0 / +1) - debug
  SPD_FAIL: 'L:DO328_FCTL_TRIM_SPD_FAIL',
} as const;
export const TRIM_RATE = { fast: 0.08, slow: 0.025 };            // ELEVATOR TRIM PCT (-1..1) per second - ESTIMATED
/** v1.83 AP auto-trim: elevator (ELEVATOR POSITION, -1..1) dead bands on / off, time beyond DB_ON before it runs, gain (trim per s per
 *  unit of elevator) and the rate cap; v1.90: K 0.25 -> 0.15, cap 2.5 -> 1.5 %/s, pitch gate (deg) and the mistrim thresholds - all
 *  ESTIMATED */
export const AT = { DB_ON: 0.03, DB_OFF: 0.01, ON_MS: 1000, K: 0.15, RATE: 0.015, P_GATE: 2, P_GATE_MAX: 15,
  MIS_ON: 0.15, MIS_OFF: 0.08, MIS_MS: 12000 } as const;
export const AT_LV = { RUN: 'L:DO328_AP_AUTOTRIM', OFF: 'L:DO328_AP_AUTOTRIM_OFF', GATE: 'L:DO328_AP_AUTOTRIM_GATE',
  LOAD: 'L:DO328_AP_SERVO_LOAD', MIS: 'L:DO328_AP_MISTRIM', FAIL: 'L:DO328_AP_TRIM_FAIL' } as const;
/** v1.90: may the trim run in direction `dir` (+1 nose-up) with the pitch `err` deg above the AP's reference? */
export const trimGate = (dir: number, err: number): boolean =>
  !(dir > 0 && err > AT.P_GATE && err < AT.P_GATE_MAX) && !(dir < 0 && err < -AT.P_GATE && err > -AT.P_GATE_MAX);
/** v1.90 mistrim: +1 EL MISTRIM NOSE UP (servo holding nose-down), -1 NOSE DN, 0 none - latched with on / off thresholds and a delay */
export class Mistrim {
  public state = 0; private t = -1;
  public update(now: number, ap: boolean, load: number): number {
    const a = Math.abs(load), dir = -Math.sign(load);
    if (!ap) { this.state = 0; this.t = -1; return 0; }
    if (this.state !== 0 && (a < AT.MIS_OFF || dir !== this.state)) { this.state = 0; }
    if (this.state === 0) {
      if (a > AT.MIS_ON) { if (this.t < 0) { this.t = now; } if (now - this.t >= AT.MIS_MS) { this.state = dir; } } else { this.t = -1; }
    }
    return this.state;
  }
}
const HOLD_MAX = 20000;

export interface ApDisc { apDiscPressed(now: number): void; apTrimDisc?(now: number): void }

export class YokeLogic {
  private n: Record<string, number> | null = null;
  private holdT: Record<string, number> = { L: -1, R: -1 };
  private tgt: number | null = null;
  private lastT = 0;
  private apCut = false;
  private atOn = false; private atT = -1; private atTgt: number | null = null;     // v1.83 auto-trim
  private readonly mis = new Mistrim();                                             // v1.90

  constructor(private readonly ap: ApDisc) { }

  /** hardware AUTOPILOT_OFF (KeyHooks, outside update) */
  public hwApDisc(now: number): void { this.ap.apDiscPressed(now); }

  private side(s: string, now: number, simT: number): number {
    const h = Math.round(num(YK_LV.TRIM(s)));
    if (h !== 0) {
      if (this.holdT[s] < 0) { this.holdT[s] = now; }
      if (now - this.holdT[s] > HOLD_MAX) { setL(YK_LV.TRIM(s), 0); this.holdT[s] = -1; return 0; }
      return Math.sign(h);
    }
    this.holdT[s] = -1;
    return simT < num(YK_LV.PE(s)) ? Math.sign(num(YK_LV.PD(s))) : 0;
  }

  public update(now: number): void {
    const dt = Math.min(0.5, Math.max(0, (now - this.lastT) / 1000)); this.lastT = now;
    // ---- AP DISC click counters
    const first = this.n === null; if (first) { this.n = {}; }
    const n = this.n as Record<string, number>;
    for (const s of ['L', 'R']) {
      const v = num(YK_LV.APD_N(s));
      if (!first && v !== n[s]) { this.ap.apDiscPressed(now); }
      n[s] = v;
    }
    // ---- pitch trim
    const simT = num('E:SIMULATION TIME', 'seconds');
    const l = this.side('L', now, simT), r = this.side('R', now, simT);
    const cmd = l !== 0 && r !== 0 && l !== r ? 0 : (l || r);
    // v0.41: CB B8 = ELEV TRIM on the overhead panel (B7 is STBY ELEV TRIM - the handout label 'ELEV TRIM (B7)' is a cross-reference);
    // locked out while the standby elevator circuit is latched (PedTrimLogic, TMJ 27 5.4.1)
    const pwr = dc('ESS_BUS') && CB.ok('B8') && num('L:DO328_TRIM_STBY_ELEV') < 0.5;
    setL(YK_LV.CMD, pwr ? cmd : 0);
    if (cmd === 0 || !pwr) { this.tgt = null; this.apCut = false; this.autoTrim(now, dt, pwr); return; }
    this.atReset(); this.servo(now, pwr);
    if (!this.apCut && num('AUTOPILOT MASTER', 'bool') > 0.5) { SimVar.SetSimVarValue('K:AUTOPILOT_OFF', 'number', 0); }
    if (!this.apCut && this.ap.apTrimDisc) { this.ap.apTrimDisc(now); }      // v0.36: also with the servos released by TCS
    this.apCut = true;
    const tsf = Math.round(num(YK_LV.SPD_FAIL)), ias = num('AIRSPEED INDICATED', 'knots');
    const fast = tsf === 1 ? true : tsf === 2 ? false : ias < 200;
    if (this.tgt === null) { this.tgt = num('ELEVATOR TRIM PCT', 'percent over 100'); }
    this.tgt = Math.max(-1, Math.min(1, this.tgt + cmd * (fast ? TRIM_RATE.fast : TRIM_RATE.slow) * dt));
    SimVar.SetSimVarValue('K:ELEVATOR_TRIM_SET', 'number', Math.round(this.tgt * 16383));
  }

  private atReset(): void { this.atOn = false; this.atT = -1; this.atTgt = null; setL(AT_LV.RUN, 0); setL(AT_LV.GATE, 0); }
  /** v1.90: servo load, EL MISTRIM and EL TRIM FAIL (every update, also while the manual trim runs) */
  private servo(now: number, pwr: boolean): { load: number; ap: boolean } {
    const ap = num('AUTOPILOT MASTER', 'bool') > 0.5;
    const load = num('ELEVATOR POSITION', 'position');                              // the servo load (+ = holding nose-up)
    setL(AT_LV.LOAD, Math.round(load * 1000) / 1000);
    setL(AT_LV.MIS, this.mis.update(now, ap, load));
    setL(AT_LV.FAIL, ap && !pwr ? 1 : 0);
    return { load, ap };
  }
  /** v1.83: AP auto-trim (see the header) - runs the main trim behind the AP's elevator; v1.90 on the servo load, gated by the pitch */
  private autoTrim(now: number, dt: number, pwr: boolean): void {
    const { load, ap } = this.servo(now, pwr);
    if (!pwr || !ap || num(AT_LV.OFF) > 0.5) { this.atReset(); return; }
    const a = Math.abs(load);
    if (!this.atOn) {
      if (a > AT.DB_ON) { if (this.atT < 0) { this.atT = now; } if (now - this.atT >= AT.ON_MS) { this.atOn = true; } } else { this.atT = -1; }
    } else if (a < AT.DB_OFF) { this.atReset(); return; }
    if (!this.atOn) { setL(AT_LV.RUN, 0); return; }
    // v1.90 pitch gate: the sim's sign - PLANE PITCH DEGREES / AUTOPILOT PITCH HOLD REF negative = nose up
    const err = num('AUTOPILOT PITCH HOLD REF', 'degrees') - num('PLANE PITCH DEGREES', 'degrees');
    const dir = Math.sign(load);
    if (!trimGate(dir, err)) { this.atTgt = null; setL(AT_LV.RUN, 0); setL(AT_LV.GATE, 1); return; }
    setL(AT_LV.GATE, 0);
    const trim = num('ELEVATOR TRIM PCT', 'percent over 100');
    if (this.atTgt === null || Math.abs(this.atTgt - trim) > 0.02) { this.atTgt = trim; }       // moved by someone else: follow it
    this.atTgt = Math.max(-1, Math.min(1, this.atTgt + dir * Math.min(AT.RATE, AT.K * a) * dt));
    SimVar.SetSimVarValue('K:ELEVATOR_TRIM_SET', 'number', Math.round(this.atTgt * 16383));
    setL(AT_LV.RUN, dir);
  }
}
