// DO328JET FMS - fuel management (FMZ-2000 POM A28-1146-133 p. 5-56 / 5-57, figs 5-48 / 5-49; message table: COMPARE FUEL QUANTITY).
// the author 2026-10-20: 'Tonight after this flight I'd like to work on the missing FMS pages' (FUEL MGT first in the agreed order).
// The FMS fuel weight (FUEL MGT 1L = PERFORMANCE INIT fuel):
//   - on the ground with no engine or one engine running it equals the gauge (FUEL TOTAL QUANTITY WEIGHT);
//   - once both engines are running it is set to the gauge, then decremented by the fuel flow (the pilot's FUEL MGT 1R entry when
//     there is one, otherwise the sensed flow) - in the air it keeps counting down whatever the engines do;
//   - a pilot entry (PERF INIT / FUEL MGT 1L, Perf.fuel) replaces it and is counted down the same way.
// COMPARE FUEL QUANTITY: the FMS fuel and the gauge differ by more than 2 % of the BOW (inhibited after a manual fuel entry).
//   [impl] re-armed below 1.5 % of the BOW, and cleared from the message list then; no BOW entered -> no comparison.
// Fuel used per engine (FUEL MGT 2/2, FLIGHT SUMMARY 2L): the sensed flow integrated from the last power-up on the ground.
// Times: simulation seconds (stops in pause, follows the sim rate); a step over MAX_DT s (flight load, time change, replay) is not
// integrated and the computed fuel restarts from the gauge.
import { Perf } from './Perf';

export interface FuelIn {
  /** simulation time, s */
  simSec: number;
  /** gauge total, lb */
  gaugeLb: number;
  /** sensed fuel flow per engine, lb/h */
  ff: [number, number];
  /** engines running (N2 above starter cut-out, fuel on) */
  run: [boolean, boolean];
  onGround: boolean;
}
export const FUEL = { CMP_PCT: 0.02, CMP_REARM: 0.015, MAX_DT: 60 } as const;
export const MSG_CMP = 'COMPARE FUEL QUANTITY';

export class FuelMgt {
  /** FMS fuel weight without a pilot entry (lb); null before the first update */
  public calcLb: number | null = null;
  /** pilot fuel flow, FUEL MGT 1R (lb/h total); null = sensed */
  public ffPilot: number | null = null;
  /** fuel used per engine since the last power-up on the ground (lb) */
  public used: [number, number] = [0, 0];
  /** the last sensed values (pages) */
  public ffSensed: [number, number] = [0, 0];
  public gaugeLb = 0;
  /** counting down (both engines started, or airborne) */
  public counting = false;
  private t = -1;
  private cmpOn = false;
  constructor(private readonly perf: Perf) { }

  /** FMS fuel weight (lb): the pilot's entry (counted down) or the computed value; null before the first update */
  public fuelLb(): number | null { return this.perf.fuel !== null ? this.perf.fuel : this.calcLb; }
  /** total sensed fuel flow (lb/h) */
  public ffSensedTot(): number { return this.ffSensed[0] + this.ffSensed[1]; }
  /** the fuel flow the FMS uses (lb/h): the pilot's 1R entry or the sensed total */
  public ffLbh(): number { return this.ffPilot !== null ? this.ffPilot : this.ffSensedTot(); }
  public usedTot(): number { return this.used[0] + this.used[1]; }
  /** FMS power-up: fuel used restarts on the ground (POM 5-57 'cumulative from the last powerup on the ground') */
  public powerUp(onGround: boolean): void { if (onGround) { this.resetUsed(); } else { this.airStart = true; } this.t = -1; }
  /** FLIGHT SUMMARY reset (POM 5-57 / 6-184) */
  public resetUsed(): void { this.used = [0, 0]; this.airStart = false; }
  /** v0.90i r5 FLIGHT SUMMARY 2L: 'If a cold start is performed while airborne, the value is displayed in inverse video' (POM 6-185) -
   *  set by a power-up in the air, cleared by the next reset of the fuel used */
  public airStart = false;

  /** one update; returns +1 when COMPARE FUEL QUANTITY is to be shown, -1 when it is to be cleared, 0 otherwise */
  public update(x: FuelIn): number {
    const dt = this.t < 0 ? 0 : x.simSec - this.t;
    this.t = x.simSec;
    const step = dt > 0 && dt <= FUEL.MAX_DT ? dt / 3600 : 0;                // h
    if (dt < 0 || dt > FUEL.MAX_DT) { this.counting = false; }              // jump: restart from the gauge
    this.gaugeLb = Math.max(0, x.gaugeLb);
    this.ffSensed = [Math.max(0, x.ff[0]), Math.max(0, x.ff[1])];
    for (let i = 0; i < 2; i++) { this.used[i] += this.ffSensed[i] * step; }
    const both = x.run[0] && x.run[1];
    if (x.onGround && !both) { this.counting = false; this.calcLb = this.gaugeLb; }
    else if (!this.counting) { this.counting = true; this.calcLb = this.gaugeLb; }   // engine start complete / first update in the air
    else { this.calcLb = Math.max(0, (this.calcLb ?? this.gaugeLb) - this.ffLbh() * step); }
    if (this.perf.fuel !== null && step > 0) { this.perf.fuel = Math.max(0, this.perf.fuel - this.ffLbh() * step); }
    return this.compare();
  }
  /** COMPARE FUEL QUANTITY state machine */
  private compare(): number {
    const bow = this.perf.bow, f = this.calcLb;
    const off = (): number => { if (this.cmpOn) { this.cmpOn = false; return -1; } return 0; };
    if (this.perf.fuel !== null || bow === null || bow <= 0 || f === null || !this.counting) { return off(); }
    const d = Math.abs(f - this.gaugeLb);
    if (!this.cmpOn && d > FUEL.CMP_PCT * bow) { this.cmpOn = true; return 1; }
    if (this.cmpOn && d < FUEL.CMP_REARM * bow) { return off(); }
    return 0;
  }
}
