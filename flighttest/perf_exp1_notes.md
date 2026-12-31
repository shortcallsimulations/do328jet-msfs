# v0.26a flight model - flap tuning on the sim's own polars (2026-10-08)

Exports: DevMode 'Debug Aircraft Flight Performance', 3000 ft, M 0.18, AoA -4..24 deg, throttle 0. Summaries: `python3 an_perf.py <export>`.

## perf_v026_lcf13.cfg (v0.26 as flown)
| config | CL(0) | CL(2.5) | CLmax |
|---|---|---|---|
| clean | 0.22 | 0.55 | 1.48 at 13 |
| flaps 12 | 0.74 | 1.07 | 1.89 |
| flaps 20 + gear | 0.61 | 0.93 | 1.75 |
| flaps 32 + gear | 0.65 | 0.89 | **1.47** (bonus +0.43 at 0 deg -> 0 at 12 deg, CD 0.18) |

## perf_exp1.cfg (flight_model_exp1.cfg: nine stages, all 32 deg, gear up; clean lift-table CLmax point 1.45 -> 1.57)
| stage | change from v0.26 flaps 32 | flap bonus (AoA 0 / 6 / 12) | CL(2.5) | CLmax | CD(0) |
|---|---|---|---|---|---|
| 0 | clean | - | 0.58 | **1.60** | 0.029 |
| 1 | none (incidence 1.5) | +0.56 / +0.35 / +0.13 | 1.05 | 1.70 | 0.249 |
| 2 | incidence 1.0 | +0.84 / +0.91 / +0.84 | 1.47 | 2.41 | 0.160 |
| 3 | incidence 0.5 | +0.42 / +0.71 / +0.84 | 1.13 | 2.44 | 0.110 |
| 4 | incidence 1.0, camber 0.1 | = stage 2 | 1.47 | 2.41 | 0.145 |
| 5 | incidence 1.0, camber 1.0 | = stage 2 | 1.47 | 2.41 | 0.138 |
| 6 | incidence 1.0, lift scalar 1.45 | +0.49 / +0.54 / +0.48 (sections stall) | 1.10 | 2.06 | 0.240 |
| 7 | incidence 1.0, area scalar 1.15 | +0.97 / +1.05 / +0.97 | 1.60 | 2.54 | 0.135 |
| 8 | incidence 1.0, lift scalar 0 | +1.14 / +1.23 / +1.14 | **1.77** | **2.71** | 0.142 |

Findings: 'add incidence' > 1 drives the flapped sections into stall (lift falls with AoA, drag soars); camber does not change lift;
raising the stage lift scalar can LOWER lift (sections stall); stage lift scalar 0 (as the template's first flap stage) gives the
largest clean bonus.  (The v0.26 flaps-32-gear-down vs stage-1-gear-up gap of ~0.12 was NOT the gear - perf_v026a shows gear down = gear up.)

## v0.26a (make_cfg.py)
- lift table CLmax point 1.45 -> 1.57: clean CLmax 1.60 (pusher 103 kt flaps up, FlightGlobal 1998).
- flaps 32: `32, -1, 0.5, 0, 0, 0, -1.6, 1.0`.
- flaps 20: `20, -1, 0.35, 0, 0, 0, -1.2, 1.0` (same stage law, bonus ~0.8 ESTIMATED); flaps 12 unchanged.

## Check export perf_v026a.cfg (v0.26a as deployed)
| config | CL(0) | CL(2.5) | CLmax | CD at CL ~1.7 |
|---|---|---|---|---|
| clean | 0.22 | 0.58 | **1.60** at 13 (target 1.6) | - |
| flaps 12 | 0.74 | 1.11 | 2.02 at 13 | - |
| flaps 20 + gear | 0.95 | 1.34 | 2.30 at 13 | - |
| flaps 32 + gear | 1.36 | 1.78 | **2.71** at 12 (target ~2.6) | 0.178 (L/D 9.6) |

Flaps 32 is ~4 % over the target CLmax: pusher ~79 kt instead of 80.5 at the article's weight; CL 1.7 at AoA ~2.0 -> about -1 deg
pitch on a 3 deg approach at Vref.  Accepted pending a flight; if the approach looks too nose-down, the next knob is the flaps-32 stage
lift scalar between 0.725 (CLmax 2.41) and 0 (2.71) - not linear, export each try.
