// DO328JET - air systems pass 2 (v0.50): shared numbers and pure helpers for the bleed / ECS / CPCS / oxygen models (systems host) and
// their benches.  Specs: sys/ref/ecs_cpcs.md, ecs_airpath.md, ecs_oxygen.md (every number there cites TMJ / FCOM / QRH pages; the
// INFERRED choices are listed in their §7 / §8 / §6 and repeated here where used).

// ------------------------------------------------------------------------------------------------ atmosphere
export const P0 = 14.696;                                   // psi
/** ISA pressure altitude (ft) of a static pressure (psi) */
export const altOf = (p: number): number => 145442.16 * (1 - Math.pow(Math.max(0.3, p) / P0, 0.190263));
/** ISA static pressure (psi) at a pressure altitude (ft) */
export const pOf = (a: number): number => P0 * Math.pow(Math.max(0.01, 1 - a / 145442.16), 5.25588);
export const clamp = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v));
/** piecewise-linear table lookup (x ascending), clamped at the ends */
export function interp(t: [number, number][], x: number): number {
  if (x <= t[0][0]) { return t[0][1]; }
  for (let i = 1; i < t.length; i++) { if (x <= t[i][0]) { const [x0, y0] = t[i - 1], [x1, y1] = t[i]; return y0 + (x - x0) / (x1 - x0) * (y1 - y0); } }
  return t[t.length - 1][1];
}

// ------------------------------------------------------------------------------------------------ CPCS (ecs_cpcs.md)
/** FL350 option (TCDS Note 5): schedule holds 8,000 ft cabin to 35,000 ft (7.46 psi), relief 7.70 psi (T-AC p.68 / p.74).  The basic
 *  aircraft (FL310, relief 7.0 psi, T-AC p.72) would be `false` - kept as a switch (ecs_cpcs.md §7.1 items 1-2, INFERRED choice). */
export const CPCS_FL350 = true;
export const RELIEF_POS = CPCS_FL350 ? 7.7 : 7.0, RELIEF_NEG = -0.3;          // psi (both outflow valves, both modes)
export const CAB_LIMIT = 14500;                                               // cabin altitude limitation poppet (T-AC p.72)
export const DP_MAX_SCHED = CPCS_FL350 ? 7.46 : 6.75;                         // controller's maximum differential
/** AUTO schedule: aircraft pressure altitude -> cabin altitude (Colour Handout p.6 chart table; matches T-AC 25,000 / 5,325 within 25 ft).
 *  Below 5,000 ft the 5,000-10,000 slope (0.2) is extended (INFERRED, ecs_cpcs.md §7.2) - the takeoff / landing logic floors it. */
export const SCHED: [number, number][] = [[-10000, -3000], [5000, 0], [10000, 1000], [15000, 2100], [20000, 3400], [25000, 5300], [30000, 7600], [31000, 8000]];
export function schedule(pa: number): number {
  const s = interp(SCHED, pa);
  if (pa <= 31000) { return s; }
  // FL310+: hold 8,000 ft while the differential stays within the controller maximum, then keep the maximum differential
  return Math.max(8000, altOf(pOf(pa) + DP_MAX_SCHED));
}
/** Both outflow valves open on ejector vacuum made from the airfoil de-ice bleed (T-AC p61, T-ICE 30-22): with no de-ice bleed in flight
 *  they stay shut (relief / limiter only) - INFERRED effect (ecs_cpcs.md §7.2); `false` removes the dependency. */
export const CPCS_EJECTOR = true;
/** QRH ECS 1-5 'PRESSURIZATION SCHEDULE' (crew target in MAN after CPCS AUTO FAIL) */
export const QRH_SCHED: [number, number][] = [[5000, 300], [10000, 1300], [15000, 2400], [20000, 3700], [25000, 5400], [30000, 7500], [31000, 8000]];
export const RATE_CLIMB = 550, RATE_CLIMB_MAX = 1190, RATE_DESC = -300, RATE_DESC_MAX = -1250;   // ft/min (T-AC p.62, p.68)
export const PREPRESS = -300, DEPRESS_RATE = 550;                             // ft below field / ft/min after touchdown (T-AC p.65-69)
export const TO_HOLD_MS = 10 * 60000;                                         // takeoff sequence max (T-AC p.68)
export const MAN_UP = 2500, MAN_DN = -1500;                                   // MAN CAB ALT full UP / DN (T-AC p.60)
export const DUMP_RATE = 2500;                                                // aft-valve dump, ft/min - INFERRED (= the documented fwd-valve fast rate)
export const MISCOMPARE_FT = 600, MISCOMPARE_FPM = 600, MISCOMPARE_S = 20;   // F-AC p.6
export const ELEV_MIN = -1500, ELEV_MAX = 14000, ELEV_DEFAULT = 8000;        // T-AC p.60, p.62 (8,000 ft default if not set)
/** MAN CAB ALT knob (overhead 0..100, < 8 = AUTO detent below DN) -> commanded cabin rate, linear over the 330 deg (INFERRED law) */
export const manRate = (k: number): number => (k < 8 ? MAN_DN : MAN_DN + (k - 8) / 92 * (MAN_UP - MAN_DN));

// ------------------------------------------------------------------------------------------------ bleed (ecs_airpath.md)
export const BLEED_REG = 32, BLEED_OVPRSS = 41, BLEED_OVHT = 265, BLEED_OVHT3 = 350, HP_T3 = 315, LEAK_T = 205;   // psig / deg C
export const PACK_OVHT = 220, PACK_RESET = 205, TEMP_LIMIT = 80, SUPPLY_MIN = 1.5, SUPPLY_MAX = 62.5;            // deg C
export const HX_FAN_KCAS = 120;                                               // HX (ground cooling) fans run below 120 KCAS
export const VALVE_FAIL_S = { md: 3, hp: 3, xbleed: 10, apu: 15 };          // valve-disagree timers (F-PN p.2-3)
/** synthetic HP (P3) port temperature, deg C: idle ~200, take-off 480 (T-PN p.40) - INFERRED shape over N2 % (MSFS has no T3) */
export const t3Of = (n2: number, oat: number): number => n2 < 20 ? oat : 200 + Math.pow(clamp((n2 - 55) / 45, 0, 1), 1.3) * 280 + 0.4 * (oat - 15);
/** LP (P2.5) port: 245 deg C / 92.6 psia at take-off (T-PN p.40) - INFERRED shape */
export const lpTOf = (n2: number, oat: number): number => n2 < 20 ? oat : 110 + clamp((n2 - 55) / 45, 0, 1) * 135 + 0.5 * (oat - 15);
export const lpPOf = (n2: number, pAmb: number): number => n2 < 20 ? 0 : Math.max(0, (pAmb / P0) * 78 * Math.pow(clamp((n2 - 45) / 55, 0, 1), 1.6));  // psig
export const hpPOf = (n2: number, pAmb: number): number => n2 < 20 ? 0 : Math.max(0, (pAmb / P0) * 280 * Math.pow(clamp((n2 - 30) / 70, 0, 1), 1.5));  // psig
/** precooler outlet: holds ~210 deg C when it can (INFERRED, ecs_airpath.md G4) */
export const PRECOOL_T = 210;

// ------------------------------------------------------------------------------------------------ oxygen (ecs_oxygen.md)
export const OXY_FULL_PSI = 1850, OXY_REF_K = 294.15;                        // 100 % = 1850 psig at 21 deg C (INFERRED, §6.3 A)
export const OXY_BOTTLES = 2;                                                 // FCOM stowage list (2 x 77 cu ft)
export const CREW_LP = 70, CREW_LOW = 33, PAX_LOW = 1.5;                      // psi (reducer, crew LP switch, pax LP switch - INFERRED level)
export const MASK_TRIP = 13800, MASK_RESET = 10000;                           // cabin altitude switch 7MO (+-700 ft)
/** QRH Table 2 halved: % of one 77 cu ft bottle per hour per pilot, NORM / 100 % mode, by cabin altitude */
export const CREW_NORM: [number, number][] = [[0, 6], [15000, 6], [20000, 7], [25000, 8.5], [28000, 10.5], [31000, 11], [40000, 12]];
export const CREW_100: [number, number][] = [[15000, 26], [20000, 21], [25000, 15.5], [28000, 12.5], [31000, 11.5], [40000, 11]];
/** one pilot's burn, % of one bottle per hour (100 % mode below 15,000 ft scales with cabin pressure - ecs_oxygen.md §6.3 C) */
export const crewBurn = (cab: number, full: boolean): number => !full ? interp(CREW_NORM, cab) : (cab >= 15000 ? interp(CREW_100, cab) : 26 * pOf(cab) / pOf(15000));
/** passenger + crew burn while the pax masks are in use, % of one bottle per minute (QRH Table 1 slope, ecs_oxygen.md §6.3 D) */
export const PAX_BURN: [number, number][] = [[10000, 0.3], [15000, 1.2], [20000, 2.1], [25000, 2.8], [28000, 3.3], [31000, 3.0], [40000, 3.5]];
/** pax regulator outlet psi by cabin altitude (T-OX 35-22 table) */
export const PAX_REG: [number, number][] = [[10000, 2], [15000, 11], [20000, 20], [30000, 33], [40000, 42]];
