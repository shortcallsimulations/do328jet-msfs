// Offline test of YokeLogic (v0.33 yoke pass): pitch trim hold / wheel pulses / rates / opposite inputs / power / fail-safe, AP
// disengage on trim, AP DISC flash cancel through the real ApLogic; v0.36 TCS (ApLogic.tcs).
// Run: esbuild --bundle --platform=node test/yoke_bench.ts --outfile=test/yoke_bench.js && node test/yoke_bench.js
import { YokeLogic, YK_LV, TRIM_RATE, AT, AT_LV } from '../ts/src/systems/YokeLogic';
import { ApLogic, AP_LV } from '../ts/src/systems/ApLogic';
import { CB } from '../ts/src/shared/Cb';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const K: string[] = [];
const KV: Array<[string, number]> = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n.startsWith('K:')) {
      K.push(n.slice(2)); KV.push([n.slice(2), v]);
      if (n === 'K:AUTOPILOT_ON') { V['AUTOPILOT MASTER'] = 1; }
      if (n === 'K:ELEVATOR_TRIM_SET') { V['ELEVATOR TRIM PCT'] = v / 16383; }
      if (n === 'K:AUTOPILOT_OFF') { V['AUTOPILOT MASTER'] = 0; }
    } else { V[n] = v; }
    return Promise.resolve();
  },
};
// v0.48: AHRS / MADC valid (SensorPowerLogic publishes these in the sim)
for (const k of ['L:DO328_AHRS_VALID_1', 'L:DO328_AHRS_VALID_2', 'L:DO328_ADC_VALID_1', 'L:DO328_ADC_VALID_2']) { V[k] = 1; }

(globalThis as any).Coherent = { call: () => Promise.resolve(), on: () => ({ clear() { /* */ } }) };
(globalThis as any).RegisterViewListener = () => ({ on() { /* */ }, call: () => Promise.resolve(), unregister() { /* */ } });
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const ap = new ApLogic();
const yk = new YokeLogic(ap);
const tick = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; V['E:SIMULATION TIME'] = T / 1000; CB.refresh(); yk.update(T); ap.update(T); } };
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
V['AIRSPEED INDICATED'] = 150; V['SIM ON GROUND'] = 0; V['ELEVATOR TRIM PCT'] = 0;
tick(1);
// ---- hold NU 2 s at 150 kt: fast rate
V[YK_LV.TRIM('L')] = 1; tick(2); V[YK_LV.TRIM('L')] = 0; tick(0.5);
check(Math.abs(V['ELEVATOR TRIM PCT'] - 2 * TRIM_RATE.fast) < 0.02, `NU 2 s fast: ${V['ELEVATOR TRIM PCT'].toFixed(3)} (want ${(2 * TRIM_RATE.fast).toFixed(3)})`);
// ---- hold ND 2 s at 250 kt: slow rate
const p0 = V['ELEVATOR TRIM PCT']; V['AIRSPEED INDICATED'] = 250;
V[YK_LV.TRIM('R')] = -1; tick(2); V[YK_LV.TRIM('R')] = 0; tick(0.5);
check(Math.abs((p0 - V['ELEVATOR TRIM PCT']) - 2 * TRIM_RATE.slow) < 0.01, `ND 2 s slow (F/O wheel): -${(p0 - V['ELEVATOR TRIM PCT']).toFixed(3)}`);
// ---- trim speed failure: stuck fast above 200 kt
V[YK_LV.SPD_FAIL] = 1; const p1 = V['ELEVATOR TRIM PCT'];
V[YK_LV.TRIM('L')] = 1; tick(1); V[YK_LV.TRIM('L')] = 0; tick(0.3); V[YK_LV.SPD_FAIL] = 0;
check(Math.abs((V['ELEVATOR TRIM PCT'] - p1) - TRIM_RATE.fast) < 0.012, `TRIM SPD FAIL fast at 250 kt: +${(V['ELEVATOR TRIM PCT'] - p1).toFixed(3)}`);
// ---- opposite inputs: nothing moves
const p2 = V['ELEVATOR TRIM PCT']; V[YK_LV.TRIM('L')] = 1; V[YK_LV.TRIM('R')] = -1; tick(1.5);
check(Math.abs(V['ELEVATOR TRIM PCT'] - p2) < 1e-9 && V[YK_LV.CMD] === 0, 'captain NU + F/O ND -> inhibited');
V[YK_LV.TRIM('L')] = 0; V[YK_LV.TRIM('R')] = 0; tick(0.3);
// ---- wheel pulses: 3 notches ND = 0.75 s
const p3 = V['ELEVATOR TRIM PCT']; V['AIRSPEED INDICATED'] = 150;
V[YK_LV.PD('L')] = -1; V[YK_LV.PE('L')] = V['E:SIMULATION TIME'] + 0.75; tick(1.5);
check(Math.abs((p3 - V['ELEVATOR TRIM PCT']) - 0.75 * TRIM_RATE.fast) < 0.012, `wheel 3 notches ND: -${(p3 - V['ELEVATOR TRIM PCT']).toFixed(3)} (want ${(0.75 * TRIM_RATE.fast).toFixed(3)})`);
// ---- no power: ESS BUS down
V['ELECTRICAL BUS VOLTAGE:10'] = 0; const p4 = V['ELEVATOR TRIM PCT'];
V[YK_LV.TRIM('L')] = 1; tick(1); V[YK_LV.TRIM('L')] = 0; tick(0.2);
check(V['ELEVATOR TRIM PCT'] === p4, 'ESS BUS off -> no trim'); V['ELECTRICAL BUS VOLTAGE:10'] = 28;
// ---- CB B8 pulled (v0.41: ELEV TRIM is B8)
const cb = 'L:DO328_OH_CB_B8'; V[cb] = 1; V[YK_LV.TRIM('L')] = 1; tick(1); V[YK_LV.TRIM('L')] = 0; tick(0.2);
check(V['ELEVATOR TRIM PCT'] === p4, 'CB B8 ELEV TRIM pulled -> no trim'); V[cb] = 0;
// v0.41: standby elevator circuit latched (PedTrimLogic) -> wheel trim locked out
V['L:DO328_TRIM_STBY_ELEV'] = 1; V[YK_LV.TRIM('L')] = 1; tick(1); V[YK_LV.TRIM('L')] = 0; tick(0.2);
check(V['ELEVATOR TRIM PCT'] === p4, 'STBY ELEV latched -> wheel trim locked out'); V['L:DO328_TRIM_STBY_ELEV'] = 0;
// ---- limits
V['ELEVATOR TRIM PCT'] = 0.99; V[YK_LV.TRIM('L')] = 1; tick(2); V[YK_LV.TRIM('L')] = 0; tick(0.2);
check(V['ELEVATOR TRIM PCT'] <= 1 && V['ELEVATOR TRIM PCT'] > 0.999, `stops at the NU limit (${V['ELEVATOR TRIM PCT'].toFixed(4)})`);
V['ELEVATOR TRIM PCT'] = 0.9;
// ---- fail-safe: hold for 25 s -> dropped after 20 s
V[YK_LV.TRIM('L')] = -1; tick(25);
check(V[YK_LV.TRIM('L')] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - (0.9 - 20 * TRIM_RATE.fast)) < 0.03, `held 25 s: released at 20 s (trim ${V['ELEVATOR TRIM PCT'].toFixed(3)}, want ${(0.9 - 20 * TRIM_RATE.fast).toFixed(2)})`);
V['ELEVATOR TRIM PCT'] = 0;
tick(0.5);
// ---- trimming with the AP engaged disengages it; the red AP flashes
V['AUTOPILOT MASTER'] = 1; tick(1); K.length = 0;
V[YK_LV.TRIM('L')] = 1; tick(0.5); V[YK_LV.TRIM('L')] = 0; tick(0.5);
check(K.filter(k => k === 'AUTOPILOT_OFF').length === 1 && V['AUTOPILOT MASTER'] === 0, `trim with AP on -> one AUTOPILOT_OFF (${K.filter(k => k === 'AUTOPILOT_OFF').length})`);
check(V[AP_LV.AP] === 2, 'red AP after the trim disengage');
tick(10);
check(V[AP_LV.AP] === 2, 'red AP still flashing 10 s later (no timer any more)');
// ---- AP DISC: first push (the click already sent AUTOPILOT_OFF) at < 1 s does not cancel; a push later does
V['AUTOPILOT MASTER'] = 1; tick(1);
V['AUTOPILOT MASTER'] = 0; tick(0.3);                                             // AP DISC click: K:AUTOPILOT_OFF from the model
V[YK_LV.APD_N('L')] = (V[YK_LV.APD_N('L')] || 0) + 1; tick(0.3);
check(V[AP_LV.AP] === 2, 'AP DISC disengage: red AP (same push does not cancel)');
tick(2); V[YK_LV.APD_N('R')] = (V[YK_LV.APD_N('R')] || 0) + 1; tick(0.3);
check(V[AP_LV.AP] === 0, 'second AP DISC push (F/O wheel) > 1 s later cancels the red AP');
// ---- hardware AUTOPILOT_OFF
V['AUTOPILOT MASTER'] = 1; tick(1); V['AUTOPILOT MASTER'] = 0; tick(1.5);
check(V[AP_LV.AP] === 2, 'AP off from the FGP: red AP');
yk.hwApDisc(T); tick(0.2);
check(V[AP_LV.AP] === 0, 'hardware AUTOPILOT_OFF binding cancels it');
// ---- v0.36 TCS: AP engaged in PIT at 3 deg nose up, 180 kt
const TCS = 'L:DO328_YK_TCS_L', last = (k: string): number => { for (let i = KV.length - 1; i >= 0; i--) { if (KV[i][0] === k) { return KV[i][1]; } } return NaN; };
V['AIRSPEED INDICATED'] = 180; V['PLANE PITCH DEGREES'] = -3; V['PLANE BANK DEGREES'] = 0; V['AUTOPILOT MASTER'] = 1; tick(1); K.length = 0; KV.length = 0;
V[TCS] = 1; tick(0.5);
check(K.includes('AUTOPILOT_OFF') && V['AUTOPILOT MASTER'] === 0, 'TCS pushed: servos released (AUTOPILOT_OFF)');
check(V[AP_LV.AP] === 3, `TCS replaces AP on the PFD (FMA_AP ${V[AP_LV.AP]})`);
check(last('AP_SPD_VAR_SET') === 180 && V[AP_LV.IAS_SET] === 1, `speed bug to the present IAS (${last('AP_SPD_VAR_SET')})`);
V['PLANE PITCH DEGREES'] = -7; V['PLANE BANK DEGREES'] = 20; tick(1.5);
check(V['AUTOPILOT PITCH HOLD REF'] === -7, `pitch memory follows while held (${V['AUTOPILOT PITCH HOLD REF']})`);
V[TCS] = 0; tick(1);
check(K.includes('AUTOPILOT_ON') && V['AUTOPILOT MASTER'] === 1 && V[AP_LV.AP] === 1, 'released: AP re-engaged, AP on the PFD, no disconnect');
check(V['AUTOPILOT PITCH HOLD REF'] === -7 && V['AUTOPILOT BANK HOLD REF'] === 20, `holds the new attitude: pitch ${V['AUTOPILOT PITCH HOLD REF']}, bank ${V['AUTOPILOT BANK HOLD REF']} (ROL > 6 deg)`);
// ---- released at 40 deg of bank in ROL -> 35
V[TCS] = 1; tick(0.5); V['PLANE BANK DEGREES'] = 40; V[TCS] = 0; tick(1);
check(V['AUTOPILOT BANK HOLD REF'] === 35, `released at 40 deg bank: rolls to 35 (${V['AUTOPILOT BANK HOLD REF']})`);
V['PLANE BANK DEGREES'] = 3; V[TCS] = 1; tick(0.5); V[TCS] = 0; tick(1);
check(V['AUTOPILOT BANK HOLD REF'] === 0, `released at 3 deg: wings level (${V['AUTOPILOT BANK HOLD REF']})`);
// ---- VS mode: the VS target becomes the present climb rate
V['AUTOPILOT VERTICAL HOLD'] = 1; V['VERTICAL SPEED'] = 1240; tick(0.5); KV.length = 0;
V[TCS] = 1; tick(0.5); V[TCS] = 0; tick(1);
check(last('AP_VS_VAR_SET_ENGLISH') === 1200, `VS: target synchronized to the present 1240 fpm (${last('AP_VS_VAR_SET_ENGLISH')})`);
V['AUTOPILOT VERTICAL HOLD'] = 0; V['VERTICAL SPEED'] = 0;
// ---- ALT hold: the reference becomes the present altitude
V['AUTOPILOT ALTITUDE LOCK'] = 1; V['INDICATED ALTITUDE:1'] = 8000; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 8000; tick(2);
V[TCS] = 1; tick(0.5); V['INDICATED ALTITUDE:1'] = 8343; V[TCS] = 0; tick(1);
check(V['AUTOPILOT ALTITUDE LOCK VAR:3'] === 8340, `ALT: new altitude reference ${V['AUTOPILOT ALTITUDE LOCK VAR:3']} (released at 8343)`);
V['AUTOPILOT ALTITUDE LOCK'] = 0;
// ---- AP DISC while TCS is held: stays off, red AP, cavalry state
K.length = 0; V[TCS] = 1; tick(0.5); V[YK_LV.APD_N('L')] = (V[YK_LV.APD_N('L')] || 0) + 1; tick(0.3);
check(V[AP_LV.AP] === 2, `AP DISC while TCS held: red AP (${V[AP_LV.AP]})`);
V[TCS] = 0; tick(1);
check(!K.includes('AUTOPILOT_ON') && V['AUTOPILOT MASTER'] === 0, 'released after AP DISC: AP stays off');
tick(2); V[YK_LV.APD_N('L')] += 1; tick(0.3);
// ---- trim while TCS is held: the AP disengages (not re-engaged at the release)
V['AUTOPILOT MASTER'] = 1; tick(1); K.length = 0;
V[TCS] = 1; tick(0.5); V[YK_LV.TRIM('L')] = 1; tick(0.5); V[YK_LV.TRIM('L')] = 0; tick(0.3); V[TCS] = 0; tick(1);
check(!K.includes('AUTOPILOT_ON') && V[AP_LV.AP] === 2, `trim while TCS held: AP disengaged (FMA_AP ${V[AP_LV.AP]})`);
tick(2); V[YK_LV.APD_N('L')] += 1; tick(0.3);
// ---- TCS with the AP off: references only, no engage
K.length = 0; V[TCS] = 1; tick(0.5); V[TCS] = 0; tick(1);
check(!K.includes('AUTOPILOT_ON') && !K.includes('AUTOPILOT_OFF') && V[AP_LV.AP] === 0, 'TCS with the AP off: no engage / disengage');
// ---- fail-safe: a lost release after 60 s
V['AUTOPILOT MASTER'] = 1; tick(1); K.length = 0;
V[TCS] = 1; tick(61);
check(K.includes('AUTOPILOT_ON') && V['AUTOPILOT MASTER'] === 1, 'TCS held 61 s (lost release): AP re-engaged at 60 s');
V[TCS] = 0; tick(0.5);
// ---- v1.83 AP auto-trim (elevator-servo AP: systems.cfg pitch_use_elevator_only = 1)
V[TCS] = 0; tick(0.5); V['AUTOPILOT MASTER'] = 1; V['AIRSPEED INDICATED'] = 150; V['ELEVATOR TRIM PCT'] = 0.40; V['ELEVATOR POSITION'] = 0; tick(2);
check(V[AT_LV.RUN] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - 0.40) < 1e-6, 'auto-trim: AP on, elevator 0 (trim-driven AP) -> no trim motion');
V['ELEVATOR POSITION'] = 0.02; tick(3);
check(V[AT_LV.RUN] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - 0.40) < 1e-6, 'auto-trim: elevator inside the dead band -> nothing');
V['ELEVATOR POSITION'] = 0.08; tick(0.8);
check(V[AT_LV.RUN] === 0, 'auto-trim: not before ON_MS');
tick(2.2); const tA = V['ELEVATOR TRIM PCT'];
check(V[AT_LV.RUN] === 1 && tA > 0.40 && Math.abs((tA - 0.40) - 2.0 * Math.min(AT.RATE, AT.K * 0.08)) < 0.01, `auto-trim: nose-up elevator 0.08 -> nose-up trim at ${(Math.min(AT.RATE, AT.K * 0.08) * 100).toFixed(1)} %/s (+${((tA - 0.40) * 100).toFixed(1)} % in ~2 s)`);
V['ELEVATOR POSITION'] = -0.5; tick(2); const tB = V['ELEVATOR TRIM PCT'];
check(V[AT_LV.RUN] === -1 && tA - tB > 1.9 * AT.RATE * 0.95 && tA - tB < 2.1 * AT.RATE * 1.05, `auto-trim: large nose-down elevator -> nose-down at the rate cap ${(AT.RATE * 100).toFixed(1)} %/s (${((tB - tA) * 100).toFixed(1)} % in 2 s)`);
V['ELEVATOR POSITION'] = 0.005; tick(1); const tC = V['ELEVATOR TRIM PCT']; tick(1);
check(V[AT_LV.RUN] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - tC) < 1e-6, 'auto-trim: stops inside DB_OFF');
V['ELEVATOR POSITION'] = 0.2; tick(1.5); V[AT_LV.OFF] = 1; const tD = V['ELEVATOR TRIM PCT']; tick(1);
check(V[AT_LV.RUN] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - tD) < 1e-6, 'auto-trim: L:DO328_AP_AUTOTRIM_OFF disables it'); V[AT_LV.OFF] = 0;
V['AUTOPILOT MASTER'] = 0; const tE = V['ELEVATOR TRIM PCT']; tick(2);
check(V[AT_LV.RUN] === 0 && Math.abs(V['ELEVATOR TRIM PCT'] - tE) < 1e-6, 'auto-trim: AP off -> nothing');
V['AUTOPILOT MASTER'] = 1; tick(2); for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 0; } const tF = V['ELEVATOR TRIM PCT']; tick(2);
check(Math.abs(V['ELEVATOR TRIM PCT'] - tF) < 1e-6, 'auto-trim: no trim power -> nothing'); for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; } tick(0.5);
V['AUTOPILOT MASTER'] = 1; V['ELEVATOR POSITION'] = 0.2; tick(1.5); K.length = 0; V[YK_LV.TRIM('L')] = -1; tick(0.5); V[YK_LV.TRIM('L')] = 0; tick(0.5);
check(K.includes('AUTOPILOT_OFF'), 'auto-trim: a manual trim command still disengages the AP');
V['ELEVATOR POSITION'] = 0;
// ---- v1.90 servo load, pitch gate, EL MISTRIM, EL TRIM FAIL (s3 squawk 9, KCMH take-off)
V[YK_LV.APD_N('L')] = (V[YK_LV.APD_N('L')] || 0) + 1; tick(2.5); V[YK_LV.APD_N('L')] += 1; tick(0.5);   // clear the red AP
V['AUTOPILOT MASTER'] = 1; V['PLANE PITCH DEGREES'] = -5; V['AUTOPILOT PITCH HOLD REF'] = -5; V['ELEVATOR TRIM PCT'] = 0; tick(1);
V['ELEVATOR POSITION'] = 0.05; tick(3);
check(V[AT_LV.RUN] === 1 && V['ELEVATOR TRIM PCT'] > 0 && Math.abs(V[AT_LV.LOAD] - 0.05) < 1e-6, `v1.90 servo load = elevator (${V[AT_LV.LOAD]}), trims nose-up`);
V['ELEVATOR POSITION'] = 0.25; const r0 = V['ELEVATOR TRIM PCT']; tick(2);
check(Math.abs((V['ELEVATOR TRIM PCT'] - r0) - 2 * AT.RATE) < 0.004, `v1.90 rate cap ${(AT.RATE * 100).toFixed(1)} %/s (v1.83: 2.5): +${((V['ELEVATOR TRIM PCT'] - r0) * 100).toFixed(1)} % in 2 s at 25 % elevator`);
V['ELEVATOR POSITION'] = 0.05;
// pitch 8 deg above the AP's reference (the KCMH overshoot): no nose-up trim; nose-down still allowed
V['PLANE PITCH DEGREES'] = -21; V['AUTOPILOT PITCH HOLD REF'] = -13; V['ELEVATOR POSITION'] = 0.05; tick(1); const g0 = V['ELEVATOR TRIM PCT']; tick(3);
check(V[AT_LV.GATE] === 1 && V[AT_LV.RUN] === 0 && V['ELEVATOR TRIM PCT'] === g0, `v1.90 gate: pitch 8 deg above the reference, nose-up elevator -> trim held at ${(g0 * 100).toFixed(1)} %`);
V['ELEVATOR POSITION'] = -0.10; tick(3);
check(V[AT_LV.GATE] === 0 && V[AT_LV.RUN] === -1 && V['ELEVATOR TRIM PCT'] < g0, 'v1.90 gate: nose-down elevator above the reference -> trims nose-down');
V['PLANE PITCH DEGREES'] = 5; V['AUTOPILOT PITCH HOLD REF'] = -3; tick(1); const g1 = V['ELEVATOR TRIM PCT']; tick(2);
check(V[AT_LV.GATE] === 1 && V['ELEVATOR TRIM PCT'] === g1, 'v1.90 gate: pitch 8 deg BELOW the reference, nose-down elevator -> held');
V['PLANE PITCH DEGREES'] = -25; V['AUTOPILOT PITCH HOLD REF'] = 0; V['ELEVATOR POSITION'] = 0.10; tick(1); const g2 = V['ELEVATOR TRIM PCT']; tick(2);
check(V[AT_LV.GATE] === 0 && V['ELEVATOR TRIM PCT'] > g2, 'v1.90 gate ignored beyond P_GATE_MAX (a reference the sim does not keep)');
V['PLANE PITCH DEGREES'] = -5; V['AUTOPILOT PITCH HOLD REF'] = -4; tick(1);
check(V[AT_LV.GATE] === 0 && V[AT_LV.RUN] === 1, 'v1.90 gate: within 2 deg -> runs');
// mistrim: load 0.2 (servo holding nose-up) for 10 s -> EL MISTRIM NOSE DN; the trim held by the gate so the load stays
V['PLANE PITCH DEGREES'] = -21; V['AUTOPILOT PITCH HOLD REF'] = -13; V['ELEVATOR POSITION'] = 0.2; tick(AT.MIS_MS / 1000 - 1);
check(V[AT_LV.MIS] === 0, 'v1.90 mistrim: not before MIS_MS');
tick(1.5);
check(V[AT_LV.MIS] === -1, `v1.90 servo holding nose-up ${AT.MIS_MS / 1000} s -> EL MISTRIM NOSE DN (${V[AT_LV.MIS]})`);
V['ELEVATOR POSITION'] = 0.10; tick(2);
check(V[AT_LV.MIS] === -1, 'v1.90 mistrim latched between MIS_OFF and MIS_ON');
V['ELEVATOR POSITION'] = 0.03; tick(0.5);
check(V[AT_LV.MIS] === 0, 'v1.90 mistrim clears below MIS_OFF');
V['PLANE PITCH DEGREES'] = 5; V['AUTOPILOT PITCH HOLD REF'] = -3; V['ELEVATOR POSITION'] = -0.25; tick(AT.MIS_MS / 1000 + 0.5);
check(V[AT_LV.MIS] === 1, `v1.90 servo holding nose-down ${AT.MIS_MS / 1000} s -> EL MISTRIM NOSE UP (${V[AT_LV.MIS]})`);
V['AUTOPILOT MASTER'] = 0; tick(0.3);
check(V[AT_LV.MIS] === 0, 'v1.90 AP off -> no mistrim');
V['ELEVATOR POSITION'] = 0; V['PLANE PITCH DEGREES'] = -5; V['AUTOPILOT PITCH HOLD REF'] = -5;
// EL TRIM FAIL: AP engaged with the trim locked out
V['AUTOPILOT MASTER'] = 1; tick(0.5);
check(V[AT_LV.FAIL] === 0, 'v1.90 EL TRIM FAIL off with trim power');
V['L:DO328_OH_CB_B8'] = 1; tick(0.5);
check(V[AT_LV.FAIL] === 1, 'v1.90 CB B8 pulled with the AP engaged -> EL TRIM FAIL');
V['AUTOPILOT MASTER'] = 0; tick(0.3);
check(V[AT_LV.FAIL] === 0, 'v1.90 AP off -> no EL TRIM FAIL'); V['L:DO328_OH_CB_B8'] = 0; tick(0.3);
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
