// DO328JET take-off pitch trim from the take-off CG (v1.99T, 2026-11-19; the author: take-off trim per CG, shown on the EFB loadsheet only).
// Units = the MFD FLIGHT CONTROL page ELEV ladder (tab deg x 10, + = NU; FltCtlPage etPct): ELEVATOR TRIM PCT +1 = ladder +100 (tab 10 deg
// NU), -1 = ladder -65 (6.5 deg ND).  The T/O green band = ELEVATOR TRIM PCT -0.4..+0.4 = ladder ND 26 .. NU 40 (CasLogic T/O CONF /
// FltCtlPage, INFERRED).
// v1.99R CALIBRATED (6 test take-offs with the author 2026-11-24, KCAE, ~28,300-29,100 lb, loads set live; claude/to_trim_cal_20261124.md):
//   - hands-off at V2 + 10 (yoke released, AP off): CG 13.4 % NU 32 held; 23.9 % NU 12 dropped, NU 40 held; 33.6 % ND 6 dropped hard,
//     NU 36 held (nose slowly up); flaps 20, 33.6 %, ND 6 dropped -> in this flight model the trim for a hands-off climb hardly depends on
//     the CG (~NU 38-40 forward / middle, ~NU 35 aft for flaps 12; ~5 less for flaps 20) - the provisional 2.0 per % MAC was far too steep;
//   - at VR: NU 40 (23.9 %) and NU 36 (33.6 %) lifted the nose by itself from ~116-121 kt with no back pressure (the author: "the nose started
//     to lift slightly by itself at vr"); NU 32 at 13.4 % needed an 18-22 % pull;
//   - so the value sits ~5 below the hands-off trim: a light pull at VR, a few % of pull left at V2 + 10 (as the 13.4 % / NU 32 take-off
//     the author called "exactly where I set it").  Flaps 12: NU 33 at 20 % MAC, 0.2 per % MAC (more NU forward); flaps 20: 5 less (one
//     take-off - check).  Units / band as before.
export type ToFlaps = 12 | 20;
export const TO_TRIM = { cgRef: 20, ref: { 12: 33, 20: 28 } as Record<ToFlaps, number>, slope: 0.2, band: [-26, 40] as [number, number], calibrated: true };

export interface ToTrim { ladder: number; set: number; inBand: boolean; simPct: number }

/** ladder % (tab deg x 10, + NU) -> ELEVATOR TRIM PCT (-1..1) */
export const ladderToSim = (l: number): number => (l >= 0 ? l / 100 : l / 65);

/** take-off trim for a take-off CG (% MAC): the raw value, the value to set (rounded, inside the green band) and whether it fits */
export function toTrim(cgMac: number, flaps: ToFlaps = 12): ToTrim {
  const T = TO_TRIM, ladder = T.ref[flaps] + T.slope * (T.cgRef - cgMac);
  const set = Math.round(Math.max(T.band[0], Math.min(T.band[1], ladder)));
  return { ladder, set, inBand: ladder >= T.band[0] - 0.5 && ladder <= T.band[1] + 0.5, simPct: ladderToSim(set) };
}

/** 'NU 22' / 'ND 6' / '0' */
export const fmtTrim = (l: number): string => { const r = Math.round(l); return r > 0 ? `NU ${r}` : r < 0 ? `ND ${-r}` : '0'; };
