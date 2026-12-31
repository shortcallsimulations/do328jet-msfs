// v1.99T take-off trim law (shared/ToTrim.ts): units / format, inside the green band over the CG limits.
// v1.99R: calibrated on 6 test take-offs 2026-11-24 (claude/to_trim_cal_20261124.md) - the flown cases as checks.
import { TO_TRIM, fmtTrim, ladderToSim, toTrim } from '../ts/src/shared/ToTrim';
import { LIMITS } from '../ts/src/shared/Wb';
let fails = 0; const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
check(TO_TRIM.calibrated, 'calibrated (no PROVISIONAL note)');
check(toTrim(TO_TRIM.cgRef, 12).set === TO_TRIM.ref[12] && toTrim(TO_TRIM.cgRef, 20).set === TO_TRIM.ref[20], `anchors CG ${TO_TRIM.cgRef}: F12 NU ${TO_TRIM.ref[12]}, F20 NU ${TO_TRIM.ref[20]}`);
check(toTrim(LIMITS.fwd).set >= toTrim(25).set && toTrim(25).set >= toTrim(LIMITS.aft).set, 'forward CG needs at least as much nose-up');
for (const f of [12, 20] as const) check(toTrim(LIMITS.fwd, f).inBand && toTrim(LIMITS.aft, f).inBand, `flaps ${f}: inside the green band over ${LIMITS.fwd}-${LIMITS.aft} % MAC: ${fmtTrim(toTrim(LIMITS.fwd, f).set)} .. ${fmtTrim(toTrim(LIMITS.aft, f).set)}`);
// flown: hands-off at V2 + 10 needed ~NU 38-40 (13-24 %) / ~NU 35 (33.6 %); NU 40 (23.9 %) and NU 36 (33.6 %) lifted the nose by itself at VR
check(toTrim(23.9).set <= 36 && toTrim(23.9).set >= 30, `CG 23.9 flaps 12: ${fmtTrim(toTrim(23.9).set)} - below the self-rotating NU 40, within ~8 of the hands-off ~NU 39`);
check(toTrim(33.6).set <= 33 && toTrim(33.6).set >= 27, `CG 33.6 flaps 12: ${fmtTrim(toTrim(33.6).set)} - below the self-rotating NU 36, within ~8 of the hands-off ~NU 35`);
check(Math.abs(toTrim(13.4).set - 32) <= 3, `CG 13.4 flaps 12: ${fmtTrim(toTrim(13.4).set)} - near the NU 32 the author called "exactly where I set it"`);
check(toTrim(33.6, 20).set < toTrim(33.6, 12).set, `flaps 20 less nose-up than flaps 12 (${fmtTrim(toTrim(33.6, 20).set)})`);
check(Math.abs(ladderToSim(40) - 0.4) < 1e-9 && Math.abs(ladderToSim(-26) + 0.4) < 1e-9, 'band ND 26 / NU 40 = ELEVATOR TRIM PCT -0.4 / +0.4');
check(fmtTrim(22.4) === 'NU 22' && fmtTrim(-6.6) === 'ND 7' && fmtTrim(0.2) === '0', 'format NU / ND');
for (const cg of [10, 15, 20, 25, 30, 36]) console.log(`   CG ${cg} % MAC -> F12 ${fmtTrim(toTrim(cg, 12).set)}  F20 ${fmtTrim(toTrim(cg, 20).set)}`);
console.log(fails ? `${fails} FAIL` : 'ALL PASS'); if (fails) process.exit(1);
