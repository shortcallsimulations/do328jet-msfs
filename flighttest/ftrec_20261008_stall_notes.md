# Flight test 2026-10-08 (b): approach / stall, build v0.26 (lift_coef_flaps 1.3)

Recording: ftrec_20261008_stall.json (1,814 rows, 2 Hz, SystemsHost window.__ftRec).
Analysis: `python3 an_polar.py <rec.json> <out.json>` (CL = n W / q S with n from flight-path rate, CD from energy balance).

## Result
- Weight 24,370 lb, flaps 32 + gear, idle. CL peaked at 1.12 at AoA 12-13 deg (~122 KIAS), departure at 110 KIAS / AoA 17 deg,
  left wing drop to 57 deg bank, spiral, ground contact at t 703 s.
- Previous build (lift_coef_flaps 0.5, ftrec_20261008.json): CLmax 1.40 at AoA 12.3 deg, stall ~105 KIAS at 24,030 lb.
- Real aircraft (FlightGlobal 1998 flight test, ~24,700 lb): pusher 80.5 kt flaps 32 -> CL ~2.6; flaps up pusher 103 kt -> CL ~1.6.

| flaps 32 + gear, AoA (deg) | 1-2 | 4 | 6-7 | 10 | 12 |
|---|---|---|---|---|---|
| CL, lift_coef_flaps 0.5 | 0.73 | 0.92 | 1.10 | 1.30 | 1.40 |
| CL, lift_coef_flaps 1.3 | ~0.8 | 0.77 | 0.90 | 1.00 | 1.12 |
| clean (measured to 4.6 deg) | 0.31 | 0.58 | ~0.82 (extrap.) | | |

Raising lift_coef_flaps lowered the flaps-32 lift above AoA ~2 deg and lowered CLmax by 0.28. In the modern flight model the
flap bonus is applied through the normalised wing sections (stage "add incidence" 1.5 puts 150 % of it in at 0 deg AoA), so a
large bonus drives the flapped inboard sections past the lift table's stall (peak 1.45 at 12 deg, 0.375 at 18 deg): the inboard
wing is partly stalled through the whole approach (lift slope 0.04/deg vs 0.096 clean, CD 0.19 at CL 0.9 -> 2,000+ fpm at idle),
and the outboard wing stalls last (wing drop / spin).

flaps-position columns (SDK): angle, VFE, drag scalar, lift scalar, area scalar, add camber (rad, raises CLmax), add aft (ft),
add incidence (share of the bonus at 0 deg AoA, min 0.5). total_flap_lift = lift_coef_flaps x lift_scalar x deflection(rad).

## Next
Use the sim's own polars instead of stall flights: DevMode "Debug Aircraft Flight Performance" export
(CL_table_by_Mach_and_AoA / CD table / stall AoA per configuration) -> tune camber / incidence / area per stage and the lift
table until clean CLmax ~1.6 and flaps-32 CLmax ~2.6 with CL ~1.7 at AoA ~2.5 deg (Vref ~100 kt, slight nose-down on a 3 deg path).
