/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET parked-spawn state (v0.90, the author 2026-10-20: 'I'd like to start flights with the gust lock and parking brake engaged if able').
// v1.22 (the author 2026-10-25, first MSFS 2024 load of the build: 'parking brake and gust lock didn't set on load in'): the v0.90 one-shot
// decision 3 s after the host's first tick fell inside the 2024 loading phase (the host already ticks while the aircraft is being
// placed: not on the ground yet / moving) and gave up for good.  Now every outcome needs its evidence to HOLD for SETTLE_MS without a
// break, and an 'air' outcome needs real airspeed, so loading transients only delay the decision:
//   parked   on the ground, stationary (< 1 kt), not on a runway, for SETTLE_MS ->
//              - EMERG / PARK BRAKE lever to PARK (through BrakeLogic, as the sim's PARKING_BRAKE_SET key) - it holds only while the E/P
//                accumulator has its charge (> 800 psi, BrakeLogic; kept across flights) = 'if able'
//              - gust lock ON, only with both engines stopped (N2 < 20 %, no combustion) and both levers at IDLE / CUT OFF (the T-bar
//                can only engage there, make_cfg quad_components)
//   runway   on the ground on a runway for SETTLE_MS          -> leave everything as the sim set it
//   air      airborne with IAS > 40 kt for SETTLE_MS            -> leave
//   moving   on the ground at > 3 kt for SETTLE_MS              -> leave (a saved flight while taxiing)
//   no outcome within GIVE_UP_MS of the first tick -> leave.
//   watch    WATCH_MS after a 'parked' decision:
//              - late evidence of a running / runway / airborne spawn undoes what this logic set, if still as it was left
//              - the spawn itself undoing it (MSFS 2024 can apply the flight's own brake state after the aircraft settles) is put back
//                ONCE within REASSERT_MS, while the aircraft is still parked and cold (a pilot is not expected to release either
//                within the first seconds; if they do, the second release stays)
//   v1.99R: nothing is decided while the sim reports loading / briefing (game state != 3).
import { BRK, ENG } from '../shared/LVars';
import { num, setL } from '../shared/SimUtil';

export const SPAWN = {
  SETTLE_MS: 3000, WATCH_MS: 20000, REASSERT_MS: 12000, GIVE_UP_MS: 300000,
  N2_RUN: 20, GS_STILL: 1, GS_MOVING: 3, IAS_AIR: 40,
} as const;

type Kind = 'parked' | 'runway' | 'air' | 'moving' | 'wait';

export class SpawnLogic {
  private t0 = -1;
  private stage: 0 | 1 | 2 = 0;                 // 0 deciding, 1 watch, 2 done
  private kind: Kind = 'wait'; private kindT = -1;
  private tDecide = -1;
  private didGust = false; private didPark = false;
  private reParked = false; private reGusted = false;
  public result = '';                            // for the bench / debugger

  /** park(on): the PARKING_BRAKE_SET path into BrakeLogic (onParkKey) */
  constructor(private readonly park: (on: boolean) => void) {}

  private running(): boolean {
    return num('TURB ENG N2:1', 'percent') > SPAWN.N2_RUN || num('TURB ENG N2:2', 'percent') > SPAWN.N2_RUN ||
      num('GENERAL ENG COMBUSTION:1', 'bool') > 0.5 || num('GENERAL ENG COMBUSTION:2', 'bool') > 0.5;
  }

  private idle(): boolean { return num('L:DO328_TLA_1') < 1 && num('L:DO328_TLA_2') < 1; }

  private classify(gnd: boolean, rwy: boolean, gs: number): Kind {
    if (gnd) {
      if (gs > SPAWN.GS_MOVING) { return 'moving'; }
      if (gs < SPAWN.GS_STILL) { return rwy ? 'runway' : 'parked'; }
      return 'wait';
    }
    return num('AIRSPEED INDICATED', 'knots') > SPAWN.IAS_AIR ? 'air' : 'wait';
  }

  /** gameState = BaseInstrument.getGameState() (3 = in game) */
  public update(now: number, gameState = 3): void {
    if (this.stage === 2) { return; }
    if (this.t0 < 0) { this.t0 = now; }
    // v1.99R (the author 2026-11-24, runway restart held in the sim's briefing stage: the decision fell on the temporary spot the sim holds
    //   the aircraft at - 'parked' -> PARK BRAKE set on the runway; other restarts that evening decided 'moving' there): no decision while
    //   the sim still reports loading / briefing; the settle time and the give-up time start when it is in game
    if (this.stage === 0 && gameState !== 3) { this.t0 = now; this.kind = 'wait'; this.kindT = now; return; }
    const gnd = num('SIM ON GROUND', 'bool') > 0.5, rwy = num('ON ANY RUNWAY', 'bool') > 0.5;
    const gs = Math.abs(num('GROUND VELOCITY', 'knots'));
    if (this.stage === 0) {
      const k = this.classify(gnd, rwy, gs);
      if (k !== this.kind) { this.kind = k; this.kindT = now; }
      if (k === 'wait' || now - this.kindT < SPAWN.SETTLE_MS) {
        if (now - this.t0 > SPAWN.GIVE_UP_MS) { this.stage = 2; this.result = 'no decision'; }
        return;
      }
      if (k !== 'parked') { this.stage = 2; this.result = k; return; }
      if (num(BRK.PBRK) < 1.5) { this.park(true); this.didPark = true; }
      if (!this.running() && this.idle() && num(ENG.GUST_LOCK) < 0.5) { setL(ENG.GUST_LOCK, 1); this.didGust = true; }
      this.stage = 1; this.tDecide = now;
      this.result = 'parked' + (this.didPark ? ' +park' : '') + (this.didGust ? ' +gust' : '');
      return;
    }
    const t = now - this.tDecide;
    if (t > SPAWN.WATCH_MS) { this.stage = 2; return; }
    if (this.didGust && this.running() && num(ENG.GUST_LOCK) > 0.5) { setL(ENG.GUST_LOCK, 0); this.didGust = false; this.result += ' -gust'; }
    if (this.didPark && (rwy || !gnd) && num(BRK.PBRK) > 1.5) { this.park(false); this.didPark = false; this.result += ' -park'; }
    // the spawn undoing it: put back once, early, while still parked and cold
    const parkedNow = gnd && !rwy && gs < SPAWN.GS_STILL;
    if (t <= SPAWN.REASSERT_MS && parkedNow) {
      if (this.didPark && !this.reParked && num(BRK.PBRK) < 1.5) { this.park(true); this.reParked = true; this.result += ' +park again'; }
      if (this.didGust && !this.reGusted && num(ENG.GUST_LOCK) < 0.5 && !this.running() && this.idle()) {
        setL(ENG.GUST_LOCK, 1); this.reGusted = true; this.result += ' +gust again';
      }
    }
  }
}
