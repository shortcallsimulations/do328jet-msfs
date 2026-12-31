// DO328JET FMS - hold racetrack resized to the speed it is flown at (v0.70, KDAB flight 2026-10-14).
// The SDK builds a hold's racetrack once and then never recalculates the ACTIVE hold leg (HoldLegCalculator is 'canSkipWhenActive':
// an active leg with vectors keeps them).  the author entered the OMN hold at 4,000 ft / ~210 kt TAS and climbed in it to FL310 (~320 kt
// TAS): the turns stayed sized for 210 kt (r 1.4 NM; 3.2 NM needed at 25 deg), LNAV saturated at 30 deg bank, ran ~26 deg past the
// legs and S-turned back onto them every turn ('something weird happened on this most recent turn in holding').
// Fix: while the aircraft is on the inbound leg (that great circle does not depend on the turn size, so nothing it is tracking moves)
// and the built turn radius is more than 15 % too small - or 40 % too large - for the present TAS + wind speed at the 25 deg hold bank,
// the hold leg is calculated once more with that radius (TAS + wind: the highest ground speed around the pattern, so the downwind turn
// fits; the SDK itself sizes from the present ground speed).  On the outbound leg only when more than 40 % too small (climbing in the
// hold: the outbound path moves out by twice the radius change and LNAV intercepts it, instead of running through the inbound course).
// Bench (fms_hold_bench): climb 212 -> 325 kt in the hold - worst leg error 3.11 NM / ~2 bank reversals per leg (SDK) -> 0.02 NM once
// resized, 1.56 NM at worst while the speed is still rising.  Implemented by wrapping the SDK's HoldLegCalculator: shouldSkipWhenActive
// reads false and the plane state's desired hold radius reads the requested one for that leg only.  HOLD_PATCH.on = false restores the
// SDK behaviour (bench comparison).
import { FlightPathUtils, FlightPathVector, HoldLegCalculator, LegDefinition } from '@microsoft/msfs-sdk';

export const HOLD_PATCH = { on: true, applied: false, rebuilds: 0, pending: new Map<LegDefinition, number>() };
/** hold bank (deg) - Fms holdBankAngle */
export const HOLD_BANK = 25;
/** resize on the inbound leg when the needed radius is above HI x or below LO x the built one; on the outbound leg when above HI_OUT x
 *  (the outbound path then moves out by twice the radius change - an intercept instead of running through the inbound course) */
export const HOLD_RESIZE = { HI: 1.15, LO: 0.6, HI_OUT: 1.4 };

/** turn radius (m) at kt (TAS + wind) and the hold bank (NavMath.turnRadius) */
export function holdRadiusFor(kt: number): number { return kt * kt / (11.26 * Math.tan(HOLD_BANK * Math.PI / 180)) / 3.2808399; }
/** the built racetrack's turn radius (m), NaN without one */
export function holdBuiltRadius(l: LegDefinition): number {
  const v = l.calculated ? l.calculated.flightPath.find(x => !FlightPathUtils.isVectorGreatCircle(x)) as FlightPathVector | undefined : undefined;
  return v ? Math.min(v.radius, Math.PI - v.radius) * 6378100 : NaN;           // GA radians -> m (the SDK's GA radian)
}

type Fn = (this: unknown, legs: LegDefinition[], i: number, active: number, state: Record<string, unknown>, ...rest: unknown[]) => unknown;

export function applyHoldPatch(): void {
  if (HOLD_PATCH.applied) { return; }
  const proto = (HoldLegCalculator as unknown as { prototype: Record<string, unknown> }).prototype;
  const skip = proto['shouldSkipWhenActive'] as Fn | undefined, vec = proto['calculateVectors'] as Fn | undefined;
  if (typeof skip !== 'function' || typeof vec !== 'function') { return; }   // SDK changed - leave it alone
  HOLD_PATCH.applied = true;
  proto['shouldSkipWhenActive'] = function (this: unknown, legs: LegDefinition[], i: number, active: number, state: Record<string, unknown>, ...rest: unknown[]): unknown {
    if (HOLD_PATCH.on && legs[i] && HOLD_PATCH.pending.has(legs[i])) { return false; }
    return skip.call(this, legs, i, active, state, ...rest);
  } as Fn;
  proto['calculateVectors'] = function (this: unknown, legs: LegDefinition[], i: number, active: number, state: Record<string, unknown>, ...rest: unknown[]): unknown {
    const r = HOLD_PATCH.on && legs[i] ? HOLD_PATCH.pending.get(legs[i]) : undefined;
    if (r === undefined) { return vec.call(this, legs, i, active, state, ...rest); }
    HOLD_PATCH.pending.delete(legs[i]); HOLD_PATCH.rebuilds++;
    const own = Object.prototype.hasOwnProperty.call(state, 'getDesiredHoldTurnRadius'), prev = state['getDesiredHoldTurnRadius'];
    state['getDesiredHoldTurnRadius'] = (): number => r;
    try { return vec.call(this, legs, i, active, state, ...rest); }
    finally { if (own) { state['getDesiredHoldTurnRadius'] = prev; } else { delete state['getDesiredHoldTurnRadius']; } }
  } as Fn;
}
