// DO328JET FMS - roll-in anticipation where a hold entry joins the racetrack (v1.93n, KCMH-KDCA 2026-11-17).
// ALWYZ hold at 10,000 ft, ~285 kt TAS, direct entry along the inbound course: the entry turn and every racetrack turn were flown at
// the planned ~22-25 deg, but the first turn from the entry's outbound leg into the racetrack started with NO roll lead - the command
// jumped 0 -> 30 deg at the tangent point and stayed at the 30 deg hold limit for ~20 s while the aircraft caught up (recorder: bank
// 29-33 deg, track 6 deg behind the path).  Cause: the SDK's vector anticipation (LNavComputer.updateVectorAnticipation) asks
// advanceToNextVector for the vector after the last ENTRY (ingress) vector and gets the racetrack vector the entry joins at
// (ingressJoinIndex) - here the racetrack's own outbound leg, collinear with the entry's outbound leg and ending at the same point -
// so it anticipates a straight line (0 deg) instead of the turn after it.  The real sequencing skips past that joined vector (the
// 'past the ingress join' check), the anticipation does not.
// Fix: while the anticipation is being worked out from an entry vector, a joined straight vector that ends where the present entry
// vector ends is stepped over, so the turn after it is anticipated like any other vector-to-vector turn (lnav_hold_kdca study: peak
// command 30 -> ~25 deg, peak bank 28 -> ~25 deg with the fitted sim bank chain).  HOLD_ANT.on = false restores the SDK behaviour.
import { FlightPathUtils, FlightPathVector, FlightPlan, LNavComputer, LNavTransitionMode, LNavUtils } from '@microsoft/msfs-sdk';

export const HOLD_ANT = { on: true, applied: false, steps: 0 };

interface St { globalLegIndex: number; vectorIndex: number; transitionMode: LNavTransitionMode; isSuspended: boolean }
type Self = { currentVector?: FlightPathVector; advanceToNextVector?: unknown };
type AdvFn = (this: Self, plan: FlightPlan, state: St, awaitCalc: boolean, out: St) => St;
type UpdFn = (this: Self, ...a: unknown[]) => unknown;

/** NM between two points (short distances) */
function nm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const dLat = lat2 - lat1, dLon = (lon2 - lon1) * Math.cos((lat1 + lat2) / 2 * Math.PI / 180);
  return Math.hypot(dLat, dLon) * 60;
}

export function applyHoldAntPatch(): void {
  if (HOLD_ANT.applied) { return; }
  const proto = (LNavComputer as unknown as { prototype: Record<string, unknown> }).prototype;
  const upd = proto['updateVectorAnticipation'] as UpdFn | undefined, adv = proto['advanceToNextVector'] as AdvFn | undefined;
  if (typeof upd !== 'function' || typeof adv !== 'function') { return; }   // SDK changed - leave it alone
  HOLD_ANT.applied = true;
  proto['updateVectorAnticipation'] = function (this: Self, ...a: unknown[]): unknown {
    if (!HOLD_ANT.on) { return upd.apply(this, a); }
    const self = this;
    self.advanceToNextVector = function (this: Self, plan: FlightPlan, state: St, awaitCalc: boolean, out: St): St {
      const r = adv.call(self, plan, state, awaitCalc, out);
      const cur = self.currentVector;
      if (cur && state.transitionMode === LNavTransitionMode.Ingress && r.transitionMode === LNavTransitionMode.None) {
        const calcs = plan.tryGetLeg(r.globalLegIndex)?.calculated;
        const vecs = calcs ? LNavUtils.getVectorsForTransitionMode(calcs, r.transitionMode, r.isSuspended) : undefined;
        const v = vecs ? vecs[r.vectorIndex] : undefined;
        if (vecs && v && r.vectorIndex + 1 < vecs.length && FlightPathUtils.isVectorGreatCircle(v) && nm(v.endLat, v.endLon, cur.endLat, cur.endLon) < 0.05) {
          r.vectorIndex++; HOLD_ANT.steps++;
        }
      }
      return r;
    };
    try { return upd.apply(this, a); } finally { delete self.advanceToNextVector; }
  };
}
