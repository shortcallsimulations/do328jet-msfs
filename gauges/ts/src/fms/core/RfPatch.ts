// DO328JET FMS - RF leg junctions (v0.35, 2026-10-09; RNP test KGUC RNAV 24).
// ARINC 424 / RNP AR design: an RF leg is tangent to the legs before and after it, so the path is flown straight through the junction
// with no turn anticipation.  The sim's procedure data are only nearly tangent (HELUP RF r 6.72 NM -> ROMLY RF r 4.50 NM, both left:
// the circles cross ~0.6 NM before HELUP at ~4 deg), and the SDK's leg-to-leg calculator then builds an anticipated turn sized from
// the ground speed (2.5 NM at 280 kt) between the two arcs - a 4 deg turn the OTHER way (left arc -> right turn -> left arc).  In the
// sim (rnplog_20261009) LNAV commanded 30 deg right, then 30 deg left; the aircraft went 0.34 NM off the ROMLY arc (RNP 0.3).  Same
// shape on WADDU (TF) -> METVY (RF).
// Fix: for any junction with an RF leg on either side the anticipated-turn radius is 0, so the SDK only 'connects' the two vectors
// (as it already does for parallel / tangent vectors) - the arcs are flown as published.  Implemented by wrapping the SDK's
// (private) FlightPathLegToLegCalculator.calculateTurnXTransition: the plane state's desired turn-anticipation radius reads 0 for
// that call only.  RF_PATCH.on = false restores the SDK behaviour (bench comparison).
import { FlightPathLegToLegCalculator, LegDefinition, LegType } from '@microsoft/msfs-sdk';

export const RF_PATCH = { on: true, applied: false, hits: 0 };

type TurnState = { getDesiredTurnAnticipationTurnRadius(i: number): number };
type XFn = (this: unknown, legs: LegDefinition[], from: number, to: number, end: number, state: TurnState, ...rest: unknown[]) => number;

export function applyRfPatch(): void {
  if (RF_PATCH.applied) { return; }
  const proto = (FlightPathLegToLegCalculator as unknown as { prototype: Record<string, unknown> }).prototype;
  const orig = proto['calculateTurnXTransition'] as XFn | undefined;
  if (typeof orig !== 'function') { return; }                         // SDK changed - leave it alone
  RF_PATCH.applied = true;
  proto['calculateTurnXTransition'] = function (this: unknown, legs: LegDefinition[], from: number, to: number, end: number, state: TurnState, ...rest: unknown[]): number {
    const a = legs[from], b = legs[to];
    if (!RF_PATCH.on || !a || !b || (a.leg.type !== LegType.RF && b.leg.type !== LegType.RF)) {
      return orig.call(this, legs, from, to, end, state, ...rest);
    }
    RF_PATCH.hits++;
    const st = state as unknown as Record<string, unknown>;
    const own = Object.prototype.hasOwnProperty.call(st, 'getDesiredTurnAnticipationTurnRadius');
    const prev = st['getDesiredTurnAnticipationTurnRadius'];
    st['getDesiredTurnAnticipationTurnRadius'] = (): number => 0;
    try { return orig.call(this, legs, from, to, end, state, ...rest); }
    finally { if (own) { st['getDesiredTurnAnticipationTurnRadius'] = prev; } else { delete st['getDesiredTurnAnticipationTurnRadius']; } }
  } as XFn;
}
