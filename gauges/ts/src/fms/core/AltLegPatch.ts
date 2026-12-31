// DO328JET FMS - an altitude-terminated leg (CA / VA / FA) is frozen once it has been sequenced (v0.71b, KDAB flight 2026-10-16
// second flight, missed approach ILS 7L).
// The SDK sizes an altitude leg from the plane's altitude and climb rate every time it is calculated: while it is ACTIVE from the present
// position (LNAV sequences at that predicted end - here at 801 ft, climbing 4,300 fpm after the GA), and once it is BEHIND the active leg
// from its own start, with (leg altitude - plane altitude) left to climb and at least 0.1 NM (AltitudeLegCalculator
// buildDistanceToAltitudeVector).  The FMS recalculates from the leg before the active one every 3 s, so after the sequence the
// sequenced CA shrank back towards its start as the aircraft climbed, and snapped to 0.1 NM once above its altitude - moving the start
// of the active leg's turn under the aircraft.  At 22:25:46, 25 deg into the climbing right turn to SMYRA, LNAV's turn vector moved:
// DTK 154 -> 202, the roll command right 25 -> LEFT 25 for ~6 s (the author: 'LNAV got a bit confused at around 2226').
// Fix: an altitude leg before the active leg keeps the vectors it was flown with (the SDK's own skip path for active legs, applied to
// sequenced ones): the state carries on from its existing end.  ALT_LEG_PATCH.on = false restores the SDK behaviour (bench A/B).
import { AltitudeLegCalculator, FlightPathUtils, LegDefinition } from '@microsoft/msfs-sdk';

export const ALT_LEG_PATCH = { on: true, applied: false, frozen: 0 };

type Fn = (this: unknown, legs: LegDefinition[], i: number, active: number, state: Record<string, unknown>, ...rest: unknown[]) => unknown;

export function applyAltLegPatch(): void {
  if (ALT_LEG_PATCH.applied) { return; }
  const proto = (AltitudeLegCalculator as unknown as { prototype: Record<string, unknown> }).prototype;
  const calc = proto['calculate'] as Fn | undefined;
  if (typeof calc !== 'function') { return; }                               // SDK changed - leave it alone
  ALT_LEG_PATCH.applied = true;
  proto['calculate'] = function (this: unknown, legs: LegDefinition[], i: number, active: number, state: Record<string, unknown>, ...rest: unknown[]): unknown {
    const c = legs[i] ? legs[i].calculated : undefined;
    if (ALT_LEG_PATCH.on && c && i < active && c.flightPath.length > 0 && !c.endsInDiscontinuity) {
      const st = state as unknown as { currentPosition: { set(a: number, b: number): void }; currentCourse?: number; isDiscontinuity: boolean; isFallback: boolean };
      FlightPathUtils.getLegFinalPosition(c, st.currentPosition as never);
      st.currentCourse = FlightPathUtils.getLegFinalCourse(c) ?? st.currentCourse;
      st.isDiscontinuity = c.endsInDiscontinuity; st.isFallback = c.endsInFallback;
      ALT_LEG_PATCH.frozen++;
      return c;
    }
    return calc.call(this, legs, i, active, state, ...rest);
  } as Fn;
}
