// DO328JET FMS - lateral guidance: the msfs-sdk LNAV computer (leg sequencing, turn anticipation, every ARINC 424 leg type) and roll
// steering on the FMS's active flight plan.  The FMZ figures (spec_D LN-1..LN-11): planned bank <= 23-25 deg (30 in holds / procedure
// turns / arcs), fly-by turn anticipation, flyover legs on passage, the destination stays TO after sequencing.  Outputs go to L:vars
// (FmsInstrument) for the autopilot (ApLogic NAV with FMS source) and the PFDs.
import { EventBus, FlightPlanner, GeoPoint, LNavComputer, LNavRollSteerComputer, LNavSteerCommand, Subject, Value } from '@microsoft/msfs-sdk';
import { FmsHost } from './Fms';

export interface GuidanceOut {
  /** v0.85c: the tracked leg changed in this update (the SDK publishes the leg distance of the new leg from the old vector) */
  seq: boolean;
  valid: boolean; tracking: boolean; suspended: boolean; bank: number; dtkTrue: number; xtk: number; tae: number; legRemain: number;
  isHeading: boolean; courseToSteer: number;
  /** v0.70: the LNAV computer's tracked leg (global index), vector index and transition mode (holds: HoldPatch / Fms.holdResize) */
  legIdx: number; vecIdx: number; transMode: number;
}

export class Guidance {
  public readonly lnav: LNavComputer;
  private readonly roll: LNavRollSteerComputer;
  private readonly pos = Value.create(new GeoPoint(NaN, NaN));
  private readonly gs = Value.create<number | null>(null);
  private readonly trk = Value.create<number | null>(null);
  private readonly hdg = Value.create<number | null>(null);
  private readonly mv = Value.create<number | null>(null);
  private readonly tas = Value.create<number | null>(null);
  private prevLegIdx = -1;
  private legRemain = 0; private tracking = false; private suspended = false; private legIdx = -1; private vecIdx = 0; private transMode = 0;
  private readonly cmd: Subject<Readonly<LNavSteerCommand>>;
  public maxBank = 25;
  /** v0.65 vector anticipation bank rate, deg/s (2 x the autopilot roll rate - see the constructor) */
  public static ANT_RATE = 6;
  /** v0.84 (KCVG-KCLE 2026-10-19, the author: 'There was still a bit of hunting after that turn' / 'It is hunting a little bit on my direct to'):
   *  recorder: XTK 0.55 -> -0.32 -> +0.11 NM after the BONLE flyover (GS 320) and 0.41 -> -0.31 -> +0.11 on a direct-to (GS 395), ~70 s
   *  period.  The SDK's default intercept law (LNavComputer: 'tuned for slow GA aircraft') does not depend on speed, while the roll steer
   *  (bank = 1.25 x track error) turns more slowly the faster the aircraft goes -> under-damped at jet speeds (lnav_capture_bench: the
   *  fitted sim bank hold + bankLead chain reproduces the BONLE capture, 0.55 -> -0.31 -> +0.08).  Mode 2 (default): the angle is
   *  atan(XTK' / L) on the cross-track predicted TD_K x tau ahead (XTK' = XTK + GS x sin(track - DTK) x TD_K x tau), L = GS x tau,
   *  tau = max(TAU_MIN, TAU_K x the track loop's time constant V / 1.25 g), at most 45 deg - a lead on the closure rate, so the capture
   *  is damped at every speed (bench: overshoot <= 0.02 NM vs 0.3-1.3 NM, settles in about half the time; turn study 0.185 -> 0.19 NM
   *  max XTK, bank reversals on the legs 7 -> 4).  1 = without the lead (slower), 0 = the SDK default (A/B, benches). */
  public static INTERCEPT_MODE = 2;
  public static TAU_MIN = 12;
  public static TAU_K = 1.25;
  /** mode 2: lead on the cross-track rate - the angle is taken on the XTK predicted TD_K x the XTK time constant ahead (GS x sin TKE) */
  public static TD_K = 0.5;
  /** intercept angle, deg (the SDK applies the side; < 0 = steer away from the leg, mode 2's predicted overshoot); tkeDeg = track - DTK */
  public static interceptAngle(xtkNm: number, gsKt: number, cap = 45, tkeDeg = 0): number {
    const x = Math.abs(xtkNm);
    let ga = Math.min(Math.pow(x * 20, 1.35) + x * 50, cap); if (ga <= 2.5) { ga = Math.min(2.5, x * 150); }
    if (Guidance.INTERCEPT_MODE === 0) { return ga; }
    const kt = Math.max(100, gsKt || 0), v = kt * 0.514444;
    const tau = Math.max(Guidance.TAU_MIN, Guidance.TAU_K * v / (1.25 * 9.80665));
    const L = kt / 3600 * tau;
    if (Guidance.INTERCEPT_MODE === 1) { return Math.min(ga, Math.atan(x / L) * 180 / Math.PI, cap); }
    const tke = ((tkeDeg % 360) + 540) % 360 - 180;
    const xe = xtkNm + Guidance.TD_K * tau * (kt / 3600) * Math.sin(tke * Math.PI / 180);
    const a = Math.min(Math.atan(Math.abs(xe) / L) * 180 / Math.PI, cap);
    return (xe >= 0) === (xtkNm >= 0) ? a : -a;
  }
  /** build 3: lateral offset, NM (+ right of the track) - spec_F OF-7: the legs flown displaced, XTK measured from the offset path */
  public offsetNm = 0;
  public readonly out: GuidanceOut = { seq: false, valid: false, tracking: false, suspended: false, bank: 0, dtkTrue: 0, xtk: 0, tae: 0, legRemain: 0, isHeading: false, courseToSteer: 0, legIdx: -1, vecIdx: 0, transMode: 0 };

  constructor(bus: EventBus, private readonly planner: FlightPlanner, private readonly host: FmsHost) {
    this.lnav = new LNavComputer(0, bus, planner, undefined, {
      dataProvider: { planePos: this.pos, gs: this.gs, track: this.trk, heading: this.hdg, magVar: this.mv, tas: this.tas },
      // v0.65 (the author, route test 2026-10-13: 'Turns in LNAV seem to hold half bank for a few seconds then go to full bank'): the SDK
      // starts steering to the turn circle one full roll-in time (bank / rate) ahead of the tangent point; rolling in at a steady rate
      // turns the aircraft through only half of that, so its roll steering held ~10 deg there (arc-hold damping on the closing
      // cross-track) and needed 25 deg after the leg change (recording 7527 s / 7940 s; lnav_turn_study bench).  Twice the 3 deg/s
      // autopilot roll rate gives the half-time lead: one smooth roll-in to the turn bank, smaller tail after the roll-out.
      maxBankAngle: () => this.maxBank, hasVectorAnticipation: true, vectorAnticipationBankRate: Guidance.ANT_RATE,
      intercept: (dtk: number, xtk: number) => Guidance.interceptAngle(xtk, this.gs.get() || 0, 45, (this.trk.get() ?? dtk) - dtk),   // v0.84
    });
    const cmd = this.cmd = Subject.create<Readonly<LNavSteerCommand>>(this.lnav.steerCommand.get());
    this.roll = new LNavRollSteerComputer({ lnavSteerCommand: cmd, gs: this.gs, track: this.trk, heading: this.hdg }, { maxBankAngle: () => this.maxBank });
    const sub = bus.getSubscriber<Record<string, unknown>>();
    sub.on('lnav_leg_distance_remaining').handle(v => { this.legRemain = v as number; });
    sub.on('lnav_is_tracking').handle(v => { this.tracking = v as boolean; });
    sub.on('lnav_is_suspended').handle(v => { this.suspended = v as boolean; });
    sub.on('lnav_tracked_leg_index').handle(v => { this.legIdx = v as number; });
    sub.on('lnav_tracked_vector_index').handle(v => { this.vecIdx = v as number; });
    sub.on('lnav_transition_mode').handle(v => { this.transMode = v as number; });
  }

  /** v0.70 (Fms.HOLD_CARRY): put the LNAV computer back on a vector of the active leg after the plan was rebuilt around it (the SDK
   *  restarts an active-leg change from the entry - LNavComputer.resetVectors).  Returns false when the active leg is another one. */
  public restore(r: { legIdx: number; vecIdx: number; mode: number }): boolean {
    const st = (this.lnav as unknown as { currentState?: { globalLegIndex: number; vectorIndex: number; transitionMode: number; isSuspended: boolean } }).currentState;
    const p = this.planner.hasActiveFlightPlan() ? this.planner.getActiveFlightPlan() : null;
    if (!st || !p || p.activeLateralLeg !== r.legIdx) { return false; }
    st.globalLegIndex = r.legIdx; st.vectorIndex = r.vecIdx; st.transitionMode = r.mode; st.isSuspended = true;
    return true;
  }
  public update(timeMs: number): GuidanceOut {
    const h = this.host, p = h.pos();
    this.pos.set(this.pos.get().set(p.lat, p.lon));
    const gs = h.gs();
    this.gs.set(gs); this.trk.set(gs > 30 ? h.trkTrue() : h.hdgTrue()); this.hdg.set(h.hdgTrue()); this.mv.set(h.magvar()); this.tas.set(h.tas());
    this.lnav.update();
    {
      // lateral offset: the cross-track error and the course to steer (the SDK's intercept law, max 30 deg - OF-7) from the offset path
      const c = this.lnav.steerCommand.get();
      if (this.offsetNm && !c.isHeading && c.isValid) {
        const xo = c.xtk - this.offsetNm;
        const a = Guidance.interceptAngle(xo, this.gs.get() || 0, 30, (this.trk.get() ?? c.dtk) - c.dtk);  // v0.84 (was the SDK GA law)
        this.cmd.set({ ...c, xtk: xo, courseToSteer: ((c.dtk + (xo < 0 ? a : -a)) % 360 + 360) % 360 });
      } else { this.cmd.set({ ...c }); }
    }
    this.roll.update(timeMs);
    const c = this.roll.steerCommand.get(), o = this.out;
    o.valid = c.isValid; o.tracking = this.tracking; o.suspended = this.suspended; o.bank = c.desiredBankAngle;
    o.dtkTrue = c.dtk; o.xtk = c.xtk; o.tae = c.tae; o.isHeading = c.isHeading; o.courseToSteer = c.courseToSteer; o.legRemain = this.legRemain;
    o.legIdx = this.legIdx; o.vecIdx = this.vecIdx; o.transMode = this.transMode;
    o.seq = this.legIdx !== this.prevLegIdx; this.prevLegIdx = this.legIdx;
    return o;
  }
}

/** v0.85c (KCVG-KCLE 2026-10-19: at every leg sequence in the VPTH descent VDEV jumped +2,900..+6,700 ft for one sample, the path V/S
 *  command 500-600 fpm steeper, the FMS phase / speed flickered): on the update that sequences, the SDK LNavComputer publishes the new
 *  leg's remaining distance built from the OLD vector's remaining distance (~0) - the aircraft looked to be at the new TO fix.  The
 *  LNAV leg distance for Fms.lnavDist is used only when the tracked leg did not change in this update and it is not shorter than the
 *  great-circle distance to the fix by more than 3 NM (fly-by turn cut); otherwise null = Fms.distToActive's great-circle value. */
export function lnavDistOf(o: GuidanceOut, gc: number | null): number | null {
  if (!o.valid || o.seq) { return null; }
  if (gc !== null && o.legRemain < gc - 3) { return null; }
  return o.legRemain;
}
