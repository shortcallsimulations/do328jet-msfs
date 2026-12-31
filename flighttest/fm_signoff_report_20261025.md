# DO328JET flight-model sign-off homework (2026-10-25)

Sources:
- Recordings: ftrec_20261008c ... ftrec_20261020, 12 files. The aero is unchanged since v0.36, so 10-13 to 10-20 all fly the same model. The FADEC climb ratings exist only since v0.85c, so only 10-20 is flown at the MAX CLIMB rating.
- Tool: `fm_signoff.py`.
- Full tables:
  - `out_recent.txt` (10-19 / 19b / 20)
  - `out_post_v036.txt` (10-13 to 10-20)
  - `out_all.txt` (all 12)
  - `csv_recent/`
- Vref = 1.23 VSR(flaps 32, Told.ts) at the recorded weight.
- Flight-test points: FlightGlobal 1998 ("Joining the jet set"), scaled by sqrt(weight) where noted.

## 1. Approach attitude: NOT nose-down at Vref

All four recent approaches were flown 8-10 kt above Vref. Stabilized medians, flaps 32 + gear:

| rec | weight | Vref kt | IAS - Vref | pitch | AoA | FPA (air) | N1 |
|---|---|---|---|---|---|---|---|
| 10-19 | 12,735 kg | 105.5 | +9.6 | -1.4 | 1.4 | -2.9 | 49 |
| 10-19b | 12,838 | 105.9 | +7.6 | -1.2 | 2.1 | -3.3 | 48 |
| 10-20 (GA 398 ft) | 13,405 | 108.2 | +9.8 | -1.3 | 1.5 | -2.8 | 50 |
| 10-20 | 13,195 | 107.4 | +8.6 | -1.4 | 1.8 | -2.8 | 49 |

At Vref the lift coefficient is CL = 2.62 / 1.23^2 = 1.732 at any weight. The model's own flaps-32 lift curve (AoA = -10.3 + 8.23 CL, fit on 89 blocks of 5 s) gives AoA 3.95 deg there. On a 3 deg path that means **pitch at Vref = +1.0 deg**:
- spread +0.7 to +1.1 deg
- a quadratic fit gives +1.3, and the upper-CL fit +1.5
- the fit reaches CL 1.61, so Vref is a short extrapolation

| speed | Vref | Vref+5 | Vref+10 | Vref+15 | Vref+20 |
|---|---|---|---|---|---|
| pitch (3 deg path) | +1.0 | -0.3 | -1.4 | -2.3 | -3.2 |

The expected value is -1 to -1.5 deg: the author's "slight nose-down like the CRJ200", and ref.md item 66 said "~-1 deg at Vref". The nose-down picture only appears at the Vref+9 kt actually flown. Getting -1.25 deg at Vref needs about 2.2 deg less AoA for the same lift.

Two levers point the same way:
- **More flap lift.** The flaps-32 stall also comes out about 3 kt high (section 5). Roughly 7 % more flap lift would cure the stall and take about 1 deg off the Vref AoA.
- **More wing incidence.** This lowers the body attitude everywhere, including cruise.

Not changed; the decision is the author's.

## 2. Flap balloon (v0.36 refit): no valid test since v0.36

- All 36 post-v0.36 flap extensions were AP-coupled; none was hand-flown.
- The AP trims nose-down after 0->12 at 184-200 kt even while slowing: median -20 % trim (-12..-31). Before v0.36 it was -31..-35 %.
- So the refit took about a third off the nose-up moment, but extension is not trim-neutral.
- Only hand-flown baseline: pre-v0.36 (10-09), 0->12 at 197 kt gave +182 ft and +1,303 fpm in 10 s.

## 3. Roll rate: no data

- No full-deflection roll in any recording since v0.36. The largest roll rate is 7.4 deg/s at 42 % aileron; AP turns run at 4-6 deg/s.
- Pre-v0.36 baseline: 53.6 deg/s at 100 % aileron, 190 kt. The article says "disappointing" with high forces; a 25-30 deg/s aim is an ESTIMATE.
- Anomaly: on 10-16 (t 5391-5418), right after the GA, the AP held 73-99 % aileron while the bank went the other way, with roll rate within +-7.6 deg/s. Rudder and sideslip aren't recorded, so I can't explain it.

## 4. Climb: no heavy / ISA+10 climb at the climb rating

- Heaviest climb sample: 14,100 kg (none above 14,500). Warmest at MAX CLIMB: ISA+8.
- 10-20 at MAX CLIMB (13,900 kg, ISA+6, 210 KIAS) at FL225: 2,491 fpm (2,776 energy-corrected). The chart (MTOW, ISA+10) says 1,470.
- Scaled to 15,660 kg that is about 2,340 fpm. This is a first-order estimate with no temperature correction.
- So the model may climb too well; it needs the heavy, warm climb.
- No climb-rating data above FL250, and no single-engine climb.

## 5. Stall protection: no data since v0.36

- No shaker or pusher event in any recording since v0.36.
- Pre-v0.36 (10-09, 10,820 kg), against the flight test scaled to that weight:
  - clean shaker / pusher 108.7 / 103.4 kt vs 105 / 101
  - flaps 32 + gear 84.1 / 83.4 vs 81 / 79
  - So both are 2-4 kt high, with only 0.7 kt between shaker and pusher on flaps 32, and both stalls departed after the push (AoA 27-30 deg).
- On the approaches the PFD low-speed band is consistent with the flight test (Vref / shaker speed 1.23 vs 1.21).

## 6. Mach drag and flap drag

- **Mach:** data only reach M0.652. The rise at M0.60-0.65 is +0.001..+0.003, confounded with induced drag (high Mach = low CL here). Nothing at the flight-test points (FL200 M0.66, FL350 ISA+10 M0.69).
- **Flap drag:** measured CD 0.066 at CL 0.60 (flaps 12), 0.132 at 0.83 (flaps 20 + gear), 0.172 at 1.46 (flaps 32 + gear). There is no flight-test number to sign these off against.

## What the sign-off flight must capture

Use calm sim weather. The recorder needs rudder / sideslip / yaw rate / YD columns and a higher rate for the roll and stall runs (it samples at about 1.7 Hz).

1. **Approach:** flaps 32 + gear, stabilized 3 deg path at Vref +-2 kt, AP off, >= 30 s between 1,500 and 500 ft RA. Repeat at Vref+5 and Vref+10.
2. **Balloon:** 10,000-16,000 ft, trimmed, AP off, hands off 20 s after each selection: 0->12 at 200 kt, 12->20 at 180, 20->32 at 145 (gear up and gear down). Then the same in AP ALT hold for the trim change. the author sets the pass size, because the article is qualitative.
3. **Roll:** 200 kt clean, AP off, full wheel held -30 -> +30 deg and back, then 50 %. Repeat at 145 kt flaps 20 and at Vref+10 flaps 32.
4. **Climb:** >= 15,000 kg, ISA+10, MAX CLIMB on a fixed schedule through FL225 / 275 / 325. Optional single-engine point: 15,000 ft, ~11,250 kg, 117 kt, flaps 12 (target 1,100 fpm).
5. **Stalls:** 16,000 ft, flight idle, ~1 kt/s deceleration. Clean from 135 kt (targets 107 / 103); flaps 32 + gear from 100 kt (82 / 80.5).
6. **Mach drag:** FL350 ISA+10, 97.6 % N1, 2 min (target M0.69); level points M0.55-0.69; FL200 at 92.4 % (M0.66); idle descent FL350 -> FL200 at M0.61.
7. **Flap drag:** 60 s stabilized in each configuration, once a target value is chosen.

Rerun on a new recording:

```
python3 -I fm_signoff.py <ftrec.json> [more ...] [--only approach,balloon,roll,climb,stall,drag] [--csv DIR]
```
