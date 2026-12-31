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
import { CB } from '../ts/src/shared/Cb';
import { dc, num, setL } from '../ts/src/shared/SimUtil';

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
 *  unit of elevator) and the rate cap (the slow manual rate) - ESTIMATED */
export const AT = { DB_ON: 0.03, DB_OFF: 0.01, ON_MS: 1000, K: 0.25, RATE: TRIM_RATE.slow } as const;
export const AT_LV = { RUN: 'L:DO328_AP_AUTOTRIM', OFF: 'L:DO328_AP_AUTOTRIM_OFF' } as const;
const HOLD_MAX = 20000;

export interface ApDisc { apDiscPressed(now: number): void; apTrimDisc?(now: number): void }

export class YokeLogic {
  private n: Record<string, number> | null = null;
  private holdT: Record<string, number> = { L: -1, R: -1 };
  private tgt: number | null = null;
  private lastT = 0;
  private apCut = false;
  private atOn = false; private atT = -1; private atTgt: number | null = null;     // v1.83 auto-trim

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
    this.atReset();
    if (!this.apCut && num('AUTOPILOT MASTER', 'bool') > 0.5) { SimVar.SetSimVarValue('K:AUTOPILOT_OFF', 'number', 0); }
    if (!this.apCut && this.ap.apTrimDisc) { this.ap.apTrimDisc(now); }      // v0.36: also with the servos released by TCS
    this.apCut = true;
    const tsf = Math.round(num(YK_LV.SPD_FAIL)), ias = num('AIRSPEED INDICATED', 'knots');
    const fast = tsf === 1 ? true : tsf === 2 ? false : ias < 200;
    if (this.tgt === null) { this.tgt = num('ELEVATOR TRIM PCT', 'percent over 100'); }
    this.tgt = Math.max(-1, Math.min(1, this.tgt + cmd * (fast ? TRIM_RATE.fast : TRIM_RATE.slow) * dt));
    SimVar.SetSimVarValue('K:ELEVATOR_TRIM_SET', 'number', Math.round(this.tgt * 16383));
  }

  private atReset(): void { this.atOn = false; this.atT = -1; this.atTgt = null; setL(AT_LV.RUN, 0); }
  /** v1.83: AP auto-trim (see the header) - runs the main trim behind the AP's elevator */
  private autoTrim(now: number, dt: number, pwr: boolean): void {
    if (!pwr || num('AUTOPILOT MASTER', 'bool') < 0.5 || num(AT_LV.OFF) > 0.5) { this.atReset(); return; }
    const e = num('ELEVATOR POSITION', 'position'), a = Math.abs(e);
    if (!this.atOn) {
      if (a > AT.DB_ON) { if (this.atT < 0) { this.atT = now; } if (now - this.atT >= AT.ON_MS) { this.atOn = true; } } else { this.atT = -1; }
    } else if (a < AT.DB_OFF) { this.atReset(); return; }
    if (!this.atOn) { setL(AT_LV.RUN, 0); return; }
    const trim = num('ELEVATOR TRIM PCT', 'percent over 100');
    if (this.atTgt === null || Math.abs(this.atTgt - trim) > 0.02) { this.atTgt = trim; }       // moved by someone else: follow it
    this.atTgt = Math.max(-1, Math.min(1, this.atTgt + Math.sign(e) * Math.min(AT.RATE, AT.K * a) * dt));
    SimVar.SetSimVarValue('K:ELEVATOR_TRIM_SET', 'number', Math.round(this.atTgt * 16383));
    setL(AT_LV.RUN, Math.sign(e));
  }
}
