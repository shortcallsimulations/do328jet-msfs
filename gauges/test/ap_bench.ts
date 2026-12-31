// Offline test of ApLogic NAV / APP / FLCH (v0.25): mock SimVar with a toy sim autopilot + 2D flight path.
// Run: esbuild --bundle --platform=node test/ap_bench.ts --outfile=test/ap_bench.js && node test/ap_bench.js
import { ApLogic, AP_LV } from '../ts/src/systems/ApLogic';
import { CB } from '../ts/src/shared/Cb';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const K: string[] = [];
const ap = { hdg: 0, nav: 0, apr: 0, gsArm: 0, gsAct: 0, flc: 0, vs: 0, alt: 0, master: 0 };
let altLinger = 0;
let aprLinger = 0;                                                      // v0.71: AP_APR_HOLD_OFF events the toy sim ignores (GS stays active)
let snapAlt = false;
let armCopy = false;                                                    // v0.85c: with its arm on the sim copies a new preselect into the hold slot (capture in progress) and re-captures from pitch hold within 400 ft (KCVG-KCLE 2026-10-19)
let capOnVar = false;                                                   // v0.71b: the sim's VS mode captures at once when its reference moves with the arm on (KDAB 10-16 second flight)                                                    // v0.70: the sim snaps a slot-3 ALT hold target up to the next 100 ft
const sync = (): void => {
  V['AUTOPILOT HEADING LOCK'] = ap.hdg; V['AUTOPILOT NAV1 LOCK'] = ap.nav; V['AUTOPILOT APPROACH HOLD'] = ap.apr;
  V['AUTOPILOT GLIDESLOPE ARM'] = ap.gsArm; V['AUTOPILOT GLIDESLOPE ACTIVE'] = ap.gsAct; V['AUTOPILOT FLIGHT LEVEL CHANGE'] = ap.flc;
  V['AUTOPILOT VERTICAL HOLD'] = ap.vs; V['AUTOPILOT ALTITUDE LOCK'] = ap.alt; V['AUTOPILOT MASTER'] = ap.master;
};
// v0.58: the real sim turns FLC into ALT hold (on the active slot) the moment its altitude ARM is set (recordings 2026-10-09: FLC -> ALT
// lock + arm within 0.5 s, 5,000 ft from the preselect; VNAV's VFLCH ping-ponged FLC <-> ALT whenever the arm was set)
const ALT_ARM = 1 << 5;
const BANK_HOLD = 1 << 23;                                               // v0.70: the sim's bank hold (ROL / LNAV / our HDG)
const simCapFlc = (): void => { ap.flc = 0; ap.alt = 1; };
const keyEv = (k: string, v: number): void => {
  K.push(k);
  switch (k) {
    case 'AP_HDG_HOLD_ON': ap.hdg = 1; ap.nav = 0; ap.apr = 0; ap.gsArm = 0; V['AUTOPILOT BANK HOLD'] = 0; break;
    case 'AP_HDG_HOLD_OFF': ap.hdg = 0; break;
    case 'AP_NAV1_HOLD_ON': ap.nav = 1; ap.hdg = 0; V['AUTOPILOT BANK HOLD'] = 0; break;   // toy sim: captures at once
    case 'AP_NAV1_HOLD_OFF': ap.nav = 0; break;
    case 'AP_APR_HOLD_ON': ap.apr = 1; ap.hdg = 0; ap.gsArm = 1; V['AUTOPILOT BANK HOLD'] = 0; break;
    case 'AP_APR_HOLD_OFF': if (aprLinger > 0) { aprLinger--; } else { ap.apr = 0; ap.gsArm = 0; ap.gsAct = 0; } break;
    case 'FLIGHT_LEVEL_CHANGE_ON': ap.flc = 1; ap.vs = 0; ap.alt = V[AP_LV.ALT_SET] ? 1 : 0; V['AUTOPILOT AIRSPEED HOLD VAR'] = V['AIRSPEED INDICATED'];   // syncs like the sim may; lock reads on while the preselect is armed (v0.25c)
      if (V['AUTOPILOT ALTITUDE ARM']) { simCapFlc(); } break;                // v0.58: engaged with the arm on -> captures at once
    case 'ALTITUDE_SLOT_INDEX_SET': V['AUTOPILOT ALTITUDE SLOT INDEX'] = v; break;
    case 'FLIGHT_LEVEL_CHANGE_OFF': ap.flc = 0; break;
    case 'AP_SPD_VAR_SET': V['AUTOPILOT AIRSPEED HOLD VAR'] = v; break;
    case 'AP_VS_ON': ap.vs = 1; ap.alt = V[AP_LV.ALT_SET] ? 1 : 0; ap.flc = 0; break;   // v0.25c: the real sim reports ALTITUDE LOCK while armed
    case 'AP_VS_OFF': ap.vs = 0; break;
    case 'AP_ALT_HOLD_ON': ap.alt = 1; ap.vs = 0; ap.flc = 0;
      if (snapAlt && (V['AUTOPILOT ALTITUDE SLOT INDEX'] || 0) === 3) { V['AUTOPILOT ALTITUDE LOCK VAR:3'] = Math.ceil(V['AUTOPILOT ALTITUDE LOCK VAR:3'] / 100) * 100; }   // v0.70: KDAB 2,820 -> 2,900
      break;
    case 'AP_ALT_HOLD_OFF': if (altLinger > 0) { altLinger--; } else { ap.alt = 0; } break;   // v0.65: altLinger = OFF events the toy sim ignores
    case 'AUTOPILOT_ON': ap.master = 1; break;
    case 'AUTOPILOT_OFF': ap.master = 0; break;
    case 'YAW_DAMPER_ON': V['AUTOPILOT YAW DAMPER'] = 1; break;
    case 'YAW_DAMPER_OFF': V['AUTOPILOT YAW DAMPER'] = 0; break;
    case 'TOGGLE_FLIGHT_DIRECTOR': V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] = V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] ? 0 : 1; break;
    case 'HEADING_BUG_SET': V['AUTOPILOT HEADING LOCK DIR:1'] = v; break;
    case 'AP_VS_VAR_SET_ENGLISH': V['AUTOPILOT VERTICAL HOLD VAR:1'] = v; if (capOnVar && ap.vs && V['AUTOPILOT ALTITUDE ARM']) { ap.vs = 0; ap.alt = 1; } break;
  }
  sync();
};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n.indexOf('K:') === 0) { keyEv(n.substring(2), v); } else { V[n] = v; }
    if (armCopy && n === 'AUTOPILOT ALTITUDE LOCK VAR:1' && ap.alt && V['AUTOPILOT ALTITUDE ARM']) { V['AUTOPILOT ALTITUDE LOCK VAR:3'] = v; }   // v0.85c
    return Promise.resolve();
  },
};
// v0.48: AHRS / MADC valid (SensorPowerLogic publishes these in the sim)
for (const k of ['L:DO328_AHRS_VALID_1', 'L:DO328_AHRS_VALID_2', 'L:DO328_ADC_VALID_1', 'L:DO328_ADC_VALID_2']) { V[k] = 1; }

const CC: (string | number)[][] = [];                                   // v0.33c: Coherent.call spy (apSetAutopilotMode)
(globalThis as any).Coherent = { call: (...a: (string | number)[]) => {
  CC.push(a);
  if (a[0] === 'apSetAutopilotMode' && a[1] === BANK_HOLD) { V['AUTOPILOT BANK HOLD'] = a[2] ? 1 : 0; }   // v0.70
  if (a[0] === 'apSetAutopilotMode' && a[1] === ALT_ARM) { V['AUTOPILOT ALTITUDE ARM'] = a[2] ? 1 : 0; if (a[2] && ap.flc) { simCapFlc(); sync(); } }   // v0.58
  return Promise.resolve();
} };
(globalThis as any).RegisterViewListener = (n: string, cb?: () => void) => { if (n === 'JS_LISTENER_AUTOPILOT' && cb) { cb(); } return {}; };   // v0.58: the AP listener comes up (apMode active, as in the sim)
// ---- toy flight: station at the origin, inbound course CRS, 180 kt; HDG mode turns to the bug at 3 deg/s, NAV tracks the course
const pos = { x: -30, y: -4 }; let hdg = 60; const CRS = 90; let fullScale = 10;
const d2r = Math.PI / 180, w180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
const devDeg = (): number => { const brg = Math.atan2(-pos.x, -pos.y) / d2r; return w180(brg - (V['NAV OBS:1'] || CRS)); };
let bankS = 0, bankRate = 0;                                            // v0.70: the sim's bank hold as fitted (BankLead.ts: wn 0.45, zeta 0.6)
const fly = (dt: number): void => {
  let cmd = hdg;
  const bh = V['AUTOPILOT BANK HOLD'] && !ap.nav && !ap.apr && !ap.hdg;   // v0.27 LNAV / v0.70 HDG / ROL: the sim's bank hold (positive = left)
  if (bh) {
    const ref = V['AUTOPILOT BANK HOLD REF'] || 0, n = 10, hh = dt / n;
    for (let k = 0; k < n; k++) { const acc = 0.45 * 0.45 * (ref - bankS) - 2 * 0.6 * 0.45 * bankRate; bankRate += acc * hh; bankS += bankRate * hh; }
    hdg -= 9.80665 * Math.tan(bankS * d2r) / (180 * 0.5144) / d2r * dt;
  } else {
    bankS = 0; bankRate = 0;
    if (ap.nav || ap.apr) { cmd = CRS + Math.max(-30, Math.min(30, devDeg() * 6)); } else if (ap.hdg) { cmd = V['AUTOPILOT HEADING LOCK DIR:1']; }
    const e = w180(cmd - hdg); hdg += Math.max(-3 * dt, Math.min(3 * dt, e));
  }
  pos.x += 0.05 * dt * Math.sin(hdg * d2r); pos.y += 0.05 * dt * Math.cos(hdg * d2r);
  V['PLANE HEADING DEGREES MAGNETIC'] = (hdg + 360) % 360;
  V['NAV CDI:1'] = Math.max(-127, Math.min(127, devDeg() / fullScale * 127));
  // toy FMS: desired track 090 along y = 0 (NM), xtk + = right of track (south); roll steering to a 30 deg/NM intercept, bank + = left
  const xtk = -pos.y, want = 90 - Math.max(-45, Math.min(45, xtk * 30));
  V['L:DO328_FMS_XTK'] = xtk; V['L:DO328_FMS_DTK'] = 90; V['GPS GROUND MAGNETIC TRACK'] = (hdg + 360) % 360; V['GPS GROUND TRUE TRACK'] = V['GPS GROUND MAGNETIC TRACK'];
  V['L:DO328_FMS_BANK_CMD'] = Math.max(-25, Math.min(25, w180(hdg - want) * 1.2)); V['PLANE BANK DEGREES'] = bankS;
};
const lg = new ApLogic(); const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string, info = ''): void => { log.push((c ? 'ok   ' : 'FAIL ') + m + (info ? ' - ' + info : '')); if (!c) { fails++; } };
const armCap = (): void => {                                            // v0.85c toy: the sim's capture from pitch hold with the arm on
  if (!armCopy || !V['AUTOPILOT ALTITUDE ARM'] || ap.alt || ap.vs || ap.flc) { return; }
  const sel = V['AUTOPILOT ALTITUDE LOCK VAR:1'] || 0;
  if (Math.abs(sel - (V['INDICATED ALTITUDE:1'] || 0)) < 400) { ap.alt = 1; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = sel; sync(); }
};
const run = (s: number, each?: () => void): void => { for (let i = 0; i < s * 10; i++) { T += 100; fly(0.1); armCap(); lg.update(T); if (each) { each(); } } };
const press = (id: string): void => { V[`L:DO328_FGP_N_${id}`] = (V[`L:DO328_FGP_N_${id}`] || 0) + 1; };
Object.assign(V, { 'ELECTRICAL BUS VOLTAGE:8': 28, 'ELECTRICAL BUS VOLTAGE:10': 28, 'NAV HAS NAV:1': 1, 'NAV HAS LOCALIZER:1': 0, 'NAV ACTIVE FREQUENCY:1': 113.9, 'NAV OBS:1': CRS,
  'AIRSPEED INDICATED': 200, 'INDICATED ALTITUDE:1': 5000, 'VERTICAL SPEED': 0, 'AUTOPILOT HEADING LOCK DIR:1': 60, 'AUTOPILOT AIRSPEED HOLD VAR': 0 });
sync(); run(1);
// ---- 1. VOR: HDG 060 intercept, NAV armed white, capture before the needle centres, then tracking
press('AP'); run(1); press('HDG'); run(1);
check(V[AP_LV.LAT] === 2, 'HDG active');
press('NAV'); run(0.5);
check(V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 3 && V[AP_LV.LT + 'NAV'] === 1, 'NAV: HDG green + VOR white, NAV bar lit');
let capDev = NaN, capT = 0;
run(400, () => { if (isNaN(capDev) && K[K.length - 1] === 'AP_NAV1_HOLD_ON') { capDev = Math.abs(V['NAV CDI:1'] / 127); capT = T; } });
log.push(`     VOR capture at ${(capDev * 2.5).toFixed(2)} dots (deviation ${(capDev * fullScale).toFixed(2)} deg), now ${devDeg().toFixed(2)} deg off, heading ${hdg.toFixed(0)}`);
check(!isNaN(capDev) && capDev > 0.03 && capDev < 0.95, 'VOR captured with the needle still off centre (lead)');
check(V[AP_LV.LAT] === 3 && V[AP_LV.LAT_ARM] === 0, 'VOR green, nothing armed');
check(Math.abs(devDeg()) < 0.5 && Math.abs(w180(hdg - CRS)) < 5, 'tracking the radial');
T = capT; void T;
// flash: LAT_FL set for 5 s after capture
// ---- 2. NAV again cancels -> ROL
press('NAV'); run(0.5);
check(V[AP_LV.LAT] === 1 && V['AUTOPILOT NAV1 LOCK'] === 0 && V[AP_LV.LT + 'NAV'] === 0 && V[AP_LV.LT + 'STBY'] === 1, 'NAV again: VOR off -> ROL, STBY lit');
// ---- 3. retune cancels an armed NAV
press('HDG'); run(0.5); V['NAV OBS:1'] = 180; press('NAV'); run(0.5); check(V[AP_LV.LAT_ARM] === 3, 'NAV armed again (course 180, far off)');
V['NAV ACTIVE FREQUENCY:1'] = 114.5; run(0.5); V['NAV OBS:1'] = CRS; check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'NAV'] === 0 && V[AP_LV.LAT] === 2, 'retuning NAV 1 cancels the armed VOR (HDG stays)');
// ---- 4. ILS: APP arms LOC, capture -> sim approach hold, GS white, GS capture green, VS then cancels the approach
// v0.90: the localizer / glideslope are our laws now (IlsLaw.ts, test/ils_bench.ts); this bench keeps the sim's approach hold - the
// L:DO328_APP_SIM fallback - for sections 4 onwards
V['L:DO328_APP_SIM'] = 1;
pos.x = -15; pos.y = -1.2; hdg = 60; V['AUTOPILOT HEADING LOCK DIR:1'] = 60; fullScale = 2.5;
V['NAV ACTIVE FREQUENCY:1'] = 110.3; V['NAV HAS LOCALIZER:1'] = 1; run(0.3);
press('ALTSEL'); run(0.5); log.push('     dbg ' + JSON.stringify({ vert: V[AP_LV.VERT], lat: V[AP_LV.LAT], ap, k: K.slice(-6) })); check(V[AP_LV.VERT] === 3, 'ALT hold');
press('APP'); run(0.5); check(V[AP_LV.LAT_ARM] === 4 && V[AP_LV.LT + 'APP'] === 1, 'APP: LOC armed white, APP bar lit');
let locDev = NaN; run(300, () => { if (isNaN(locDev) && K[K.length - 1] === 'AP_APR_HOLD_ON') { locDev = Math.abs(V['NAV CDI:1'] / 127); } });
log.push(`     LOC capture at ${(locDev * 2.5).toFixed(2)} dots`);
check(!isNaN(locDev), 'LOC captured through the sim approach hold');
log.push('     dbg ' + JSON.stringify({ vert: V[AP_LV.VERT], lat: V[AP_LV.LAT], va: V[AP_LV.VERT_ARM], ap })); check(V[AP_LV.LAT] === 4 && V[AP_LV.VERT] === 3 && V[AP_LV.VERT_ARM] === 2, 'LOC green, ALT green, GS white');
ap.gsArm = 0; ap.gsAct = 1; ap.alt = 0; sync(); run(0.5);
check(V[AP_LV.VERT] === 6 && V[AP_LV.VERT_ARM] === 0, 'GS captured green');
press('PITCH'); V['L:DO328_FGP_K_PITCH'] = 1; run(0.5); check(V[AP_LV.VERT] === 6 && !K.slice(-5).some(k => k.indexOf('PITCH_REF') >= 0 || k === 'AP_VS_ON'), 'pitch wheel: no effect on GS');
press('VS'); run(0.5);
check(V['AUTOPILOT APPROACH HOLD'] === 0 && V[AP_LV.VERT] === 2 && V[AP_LV.LT + 'APP'] === 0, 'VS after GS capture cancels the approach -> VS');
// v0.71: sections 5 - 12 test FLCH / VFLCH on the sim's FLC - now the fallback (L:DO328_FLCH_SIM = 1); our law (FLCH_LAW) is section 16
V['L:DO328_FLCH_SIM'] = 1;
// ---- 5. FLCH: no preselect -> nothing; preselect 9000 -> FLCH at the bug, ASEL armed, IAS re-sent over the sim sync
press('STBY'); run(0.5);
press('FLCH'); run(0.5); check(V['AUTOPILOT FLIGHT LEVEL CHANGE'] === 0, 'FLCH without a preselected altitude: nothing');
V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 9000; V[AP_LV.ALT_SET] = 1; V[AP_LV.IAS_SET] = 1; V['AUTOPILOT AIRSPEED HOLD VAR'] = 170;
V['VERTICAL SPEED'] = 1200; press('FLCH'); run(0.2);
check(V['AUTOPILOT FLIGHT LEVEL CHANGE'] === 1 && V[AP_LV.VERT] === 5 && V[AP_LV.LT + 'FLCH'] === 1, 'FLCH green, FLCH bar lit');
run(2); check(V['AUTOPILOT AIRSPEED HOLD VAR'] === 200, 'v0.58: FLCH syncs the IAS bug to the present airspeed (200, the bug was 170) and keeps it after the sim sync (TMJ AFCS ch. 22)');
V['L:DO328_FGP_K_IAS'] = (V['L:DO328_FGP_K_IAS'] || 0) - 1; run(1); check(V['AUTOPILOT AIRSPEED HOLD VAR'] === 199, 'IAS knob in FLCH: the new bug is the target (TMJ AFCS 4.3.3)', `${V['AUTOPILOT AIRSPEED HOLD VAR']}`);
check(V[AP_LV.VERT_ARM] === 1, 'ASEL armed white in FLCH');
press('PITCH'); V['L:DO328_FGP_K_PITCH'] = 2; run(0.5); check(V[AP_LV.VERT] === 5, 'pitch wheel: no effect on FLCH');
press('VS'); run(0.5); check(V['AUTOPILOT FLIGHT LEVEL CHANGE'] === 0 && V[AP_LV.VERT] === 2, 'VS replaces FLCH');
press('FLCH'); run(0.5); press('FLCH'); run(0.5); check(V['AUTOPILOT FLIGHT LEVEL CHANGE'] === 0 && V[AP_LV.VERT] === 1, 'FLCH twice: back to PIT');
// ---- 6. STBY clears an armed APP
press('HDG'); run(0.3); press('APP'); run(0.3); press('STBY'); run(0.5);
check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'APP'] === 0 && V[AP_LV.LAT] === 1, 'STBY clears APP -> ROL');
// ---- 7. v0.25c: VS / FLCH with the preselect armed - the sim's ALTITUDE LOCK reads on too; FMA must stay VS / FLCH, then ASEL at capture, ALT
press('STBY'); run(0.5); V['INDICATED ALTITUDE:1'] = 5000; V['VERTICAL SPEED'] = 1500; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 9000; V[AP_LV.ALT_SET] = 1;
press('VS'); run(0.5);
check(V[AP_LV.VERT] === 2 && V[AP_LV.VERT_ARM] === 1 && V['AUTOPILOT ALTITUDE LOCK'] === 1 && V[AP_LV.LT + 'ALT'] === 0, 'VS with armed preselect: VS green + ASEL white (lock reads on underneath)');
K.length = 0; V['L:DO328_FGP_K_PITCH'] = (V['L:DO328_FGP_K_PITCH'] || 0) + 1; run(0.5);
check(K.indexOf('AP_VS_VAR_INC') >= 0 && K.indexOf('AP_VS_ON') < 0, 'pitch wheel in VS steps the target (does not restart VS)');
ap.vs = 0; sync(); V['INDICATED ALTITUDE:1'] = 8990; V['VERTICAL SPEED'] = 300; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 9000; run(0.5);
check(V[AP_LV.VERT] === 4, 'sim capture: ASEL green');
V['INDICATED ALTITUDE:1'] = 9000; V['VERTICAL SPEED'] = 0; run(3); check(V[AP_LV.VERT] === 3, 'settled: ALT');
V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 14000; press('FLCH'); run(0.5);
check(V[AP_LV.VERT] === 5 && V[AP_LV.LT + 'FLCH'] === 1 && V[AP_LV.LT + 'ALT'] === 0, 'FLCH from ALT with the lock still reading on: FLCH green');
// ---- 8. v0.27 LNAV: FMS source, NAV arms LNAV white, captures with lead, tracks via bank hold; source change / invalid -> ROL
press('STBY'); run(0.5); V['L:DO328_FMS_VALID'] = 1; pos.x = -40; pos.y = 5; hdg = 120;
press('FMS_L'); run(0.2); check(V['L:DO328_NAVSRC_1'] === 1, 'FMS button: nav source 1 = FMS');
V['AUTOPILOT HEADING LOCK DIR:1'] = 120; press('HDG'); run(0.5); press('NAV'); run(0.5);
check(V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 5 && V[AP_LV.LT + 'NAV'] === 1, 'NAV with FMS source: HDG green + LNAV white');
let lnCap = NaN; run(300, () => { if (isNaN(lnCap) && V[AP_LV.LAT] === 5) { lnCap = -pos.y; } });
log.push(`     LNAV capture at xtk ${lnCap.toFixed(2)} NM, now xtk ${(-pos.y).toFixed(3)} NM, heading ${hdg.toFixed(1)}`);
check(!isNaN(lnCap) && Math.abs(lnCap) > 0.05 && Math.abs(lnCap) < 2.5, 'LNAV captured before the track (lead)');
check(V[AP_LV.LAT] === 5 && V[AP_LV.LAT_ARM] === 0 && ap.hdg === 0, 'LNAV green, HDG hold off');
check(Math.abs(pos.y) < 0.1 && Math.abs(w180(hdg - 90)) < 3, 'tracking the FMS course');
V['L:DO328_FMS_VALID'] = 0; run(2); check(V[AP_LV.LAT] === 5, 'invalid < 3 s: LNAV kept');
run(2); check(V[AP_LV.LAT] === 1 && V[AP_LV.LT + 'NAV'] === 0, 'FMS invalid 3 s: LNAV drops -> ROL');
V['L:DO328_FMS_VALID'] = 1; press('NAV'); run(30); check(V[AP_LV.LAT] === 5, 'NAV again: LNAV (already on track)');
press('FMS_L'); run(0.5); check(V[AP_LV.LAT] === 1 && V['L:DO328_NAVSRC_1'] === 0, 'FMS button back to VOR: LNAV cancelled -> ROL');
// v0.72 preview (FCOM p. 21 / 32): V/L with the FMS source previews (source stays FMS, LNAV stays); V/L again -> VOR / LOC source; FMS removes
// the preview (source stays FMS); a source change to VOR / LOC by any path ends it
{ press('FMS_L'); run(0.3); press('NAV'); run(30); const ln0 = V[AP_LV.LAT];
  press('VL_L'); run(0.3); const a1 = V['L:DO328_NAV_PREV_1'] === 1 && V['L:DO328_NAVSRC_1'] === 1 && V[AP_LV.LAT] === ln0;
  press('FMS_L'); run(0.3); const a2 = V['L:DO328_NAV_PREV_1'] === 0 && V['L:DO328_NAVSRC_1'] === 1 && V[AP_LV.LAT] === ln0;
  press('VL_L'); run(0.3); press('VL_L'); run(0.5); const a3 = V['L:DO328_NAV_PREV_1'] === 0 && V['L:DO328_NAVSRC_1'] === 0 && V[AP_LV.LAT] === 1;
  press('VL_L'); run(0.3); const a4 = V['L:DO328_NAV_PREV_1'] === 0 && V['L:DO328_NAVSRC_1'] === 0;   // VOR / LOC source: V/L changes nothing
  press('FMS_L'); run(0.3); press('VL_R'); run(0.3); const a5 = (V['L:DO328_NAV_PREV_2'] || 0) === 0;    // RH side source is VOR / LOC: nothing
  press('VL_L'); run(0.3); V['L:DO328_NAVSRC_1'] = 0; run(0.3); const a6 = V['L:DO328_NAV_PREV_1'] === 0;
  check(ln0 === 5 && a1 && a2 && a3 && a4 && a5 && a6, 'v0.72 V/L preview: on with the FMS source (LNAV kept), FMS removes it, V/L twice -> VOR / LOC source, nothing with VOR / LOC, ends with the source',
    [ln0, a1, a2, a3, a4, a5, a6].join(' '));
  press('STBY'); run(0.5); }
// ---- 9. v0.29 TO / GA (FCOM Autoflight p38): all modes off, AP + YD off, GA / GA at 8 deg nose up + wings level; TO on the ground
press('STBY'); run(0.5); if (!ap.master) { press('AP'); run(0.5); } press('HDG'); run(0.5); press('ALTSEL'); run(0.5);
check(ap.master === 1 && V['AUTOPILOT YAW DAMPER'] === 1 && V[AP_LV.LAT] === 2 && V[AP_LV.VERT] === 3, 'before GA: AP + YD, HDG, ALT');
V['L:DO328_TOGA_N'] = (V['L:DO328_TOGA_N'] || 0) + 1; run(0.5);
check(ap.master === 0 && V['AUTOPILOT YAW DAMPER'] === 1 && ap.hdg === 0 && ap.alt === 0 && ap.vs === 0 && ap.flc === 0 && ap.nav === 0, 'GA click: AP off, YD stays (TMJ AFCS 3.8), every mode cancelled');
check(V[AP_LV.LAT] === 7 && V[AP_LV.VERT] === 8, 'FMA GA / GA');
run(2.5); check(V['AUTOPILOT PITCH HOLD REF'] === -8 && V['AUTOPILOT BANK HOLD REF'] === 0, 'sim pitch hold 8 deg nose up (-8; v0.70 reached at 3 deg/s), bank hold 0');
check(V[AP_LV.AP] === 2, 'AP disconnect: red AP flashing');
run(2); check(V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] === 1 && V[AP_LV.FD] === 1, 'FD on');
press('HDG'); run(0.5); check(V[AP_LV.LAT] === 2 && V[AP_LV.VERT] === 8, 'HDG in GA: HDG / GA (vertical stays)');
V['PLANE PITCH DEGREES'] = -6; press('AP'); run(0.5);
check(ap.master === 1 && V[AP_LV.VERT] === 1 && V[AP_LV.LAT] === 2 && V['AUTOPILOT PITCH HOLD REF'] === -6, 'engaging the AP resets GA -> HDG / PIT at the present attitude (TMJ AFCS 4.3.8.2)');
V['PLANE PITCH DEGREES'] = 0; lg.requestToga(); run(0.5); check(V[AP_LV.VERT] === 8 && ap.master === 0, 'GA again: AP off');
press('VS'); run(0.5); check(V[AP_LV.VERT] === 2 && V[AP_LV.LAT] === 7, 'VS cancels the vertical GA only - wings-level GA stays (TMJ AFCS 4.3)');
press('HDG'); run(0.5); lg.requestToga(); run(0.5); check(V[AP_LV.LAT] === 7 && V[AP_LV.VERT] === 8 && ap.master === 0 && ap.vs === 0, 'AUTO_THROTTLE_TO_GA hook: GA');
K.length = 0; V['L:DO328_FGP_K_PITCH'] = (V['L:DO328_FGP_K_PITCH'] || 0) + 1; run(0.5);
check(V[AP_LV.VERT] === 1 && V[AP_LV.LAT] === 7 && K.indexOf('AP_PITCH_REF_INC_UP') >= 0, 'pitch wheel: vertical GA -> PIT from the GA reference, lateral GA stays');
lg.requestToga(); run(0.5); V['INDICATED ALTITUDE:1'] = 8000; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 9000; V['VERTICAL SPEED'] = 1500; run(0.5);
check(V[AP_LV.VERT] === 8 && V[AP_LV.VERT_ARM] === 1, 'GA climbing to the preselect: ASEL armed white');
ap.alt = 1; sync(); run(0.5); check(V[AP_LV.VERT] === 4 && V[AP_LV.LAT] === 7, 'ASEL capture ends the vertical GA -> GA / ASEL');
// v0.65 (route test 2026-10-13: GA pushed in VALT stayed level - the sim's ALT lock still read on after the push): the toy sim keeps the
// ALT hold for 0.3 s after the OFF event; the vertical GA must stay and the hold must be switched off
{ press('HDG'); run(0.5); ap.alt = 1; sync(); run(0.5); altLinger = 1; lg.requestToga(); run(1);
  check(V[AP_LV.VERT] === 8 && ap.alt === 0, 'GA from ALT hold with the sim lock lingering 0.3 s: GA stays (v0.65), ALT hold off'); }
// v0.71 (KDAB 2026-10-16 19:26:22, GA at 142 ft RA from the coupled ILS 7L: FMA GA / PIT at once, the bars never rose): the sim still
// reported GLIDESLOPE ACTIVE / APPROACH HOLD on the tick after the push - read as a GS capture, which ends the vertical GA.  Toy sim: the
// first AP_APR_HOLD_OFF is ignored (GS stays active); the vertical GA must stay and the approach hold must be switched off
{ press('STBY'); run(0.5); ap.alt = 0; ap.vs = 0; ap.flc = 0; ap.master = 1; ap.apr = 1; ap.gsArm = 0; ap.gsAct = 1; sync(); run(0.5);
  aprLinger = 1; K.length = 0; V['PLANE PITCH DEGREES'] = 0; lg.requestToga(); run(0.3);
  check(V[AP_LV.VERT] === 8 && V[AP_LV.LAT] === 7, 'v0.71 GA from a coupled ILS with the sim GS lingering: GA / GA (KDAB: GA / PIT)', `lat ${V[AP_LV.LAT]} vert ${V[AP_LV.VERT]}`);
  run(1.5); check(V[AP_LV.VERT] === 8 && ap.apr === 0 && ap.gsAct === 0 && K.filter(k => k === 'AP_APR_HOLD_OFF').length >= 2, 'v0.71: approach hold switched off again, vertical GA stays',
    `apr ${ap.apr} gs ${ap.gsAct} offs ${K.filter(k => k === 'AP_APR_HOLD_OFF').length}`);
  run(1); check(Math.abs(V['AUTOPILOT PITCH HOLD REF'] + 8) < 0.01, 'v0.71: command reaches 8 deg nose up', `${V['AUTOPILOT PITCH HOLD REF']}`);
  ap.gsAct = 1; sync(); run(0.5); check(V[AP_LV.VERT] !== 8, 'a real GS capture after the grace still ends GA'); ap.gsAct = 0; ap.apr = 0; sync(); }
ap.alt = 0; sync(); lg.requestToga(); run(0.5); press('STBY'); run(2); check(V[AP_LV.LAT] === 0 && V[AP_LV.VERT] === 0 && V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] === 0, 'STBY cancels GA (AP off: FD off, as STBY always does)');
V['SIM ON GROUND'] = 1; lg.requestToga(); run(0.5); check(V[AP_LV.LAT] === 6 && V[AP_LV.VERT] === 7, 'on the ground: TO / TO');
check(V['AUTOPILOT PITCH HOLD REF'] === -8, 'TO: same 8 deg reference');
// v0.33c (flight test 2026-10-09: 'GA ASEL on the ground ... FDs commanding a nose down attitude'): no capture arming on the ground; a sim
// ALT hold that comes on there anyway is switched off and leaves T/O alone
V[AP_LV.ALT_SET] = 1; V['INDICATED ALTITUDE:1'] = 40; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 16000; V['VERTICAL SPEED'] = 0; CC.length = 0; K.length = 0; run(3);
check(V[AP_LV.VERT] === 7 && V[AP_LV.LAT] === 6 && V[AP_LV.VERT_ARM] === 1, 'ground, preselect 16000: T/O / T/O, ASEL armed white');
check(!CC.some(c => c[0] === 'apSetAutopilotMode' && c[1] === ALT_ARM && c[2] === 1), 'ground: the sim altitude capture is not armed');
ap.alt = 1; sync(); run(1.5);
check(K.indexOf('AP_ALT_HOLD_OFF') >= 0 && ap.alt === 0, 'ground: a sim ALT hold we did not ask for is switched off');
check(V[AP_LV.VERT] === 7 && V[AP_LV.LAT] === 6 && V['AUTOPILOT PITCH HOLD REF'] === -8, 'ground: T/O / T/O and the 8 deg reference stay (no GA / ASEL)');
V['SIM ON GROUND'] = 0; run(1); check(V[AP_LV.LAT] === 6 && V[AP_LV.VERT] === 7, 'TO stays after lift-off');
V['INDICATED ALTITUDE:1'] = 3000; V['VERTICAL SPEED'] = 2000; CC.length = 0; K.length = 0; run(3);
check(V[AP_LV.VERT] === 7 && V[AP_LV.VERT_ARM] === 1 && K.indexOf('AP_VS_ON') < 0, 'T/O climb far below the preselect: T/O, ASEL white, the sim not switched');
check(!CC.some(c => c[0] === 'apSetAutopilotMode' && c[1] === ALT_ARM && c[2] === 1), 'T/O climb: no sim capture arm in pitch hold');
V['INDICATED ALTITUDE:1'] = 15750; run(0.5);
check(K.indexOf('AP_VS_ON') >= 0 && V[AP_LV.VERT] === 4 && V[AP_LV.LAT] === 6, 'inside the capture lead (250 ft at 2000 fpm): VS + arm handed to the sim, FMA T/O / ASEL green');
run(1); check(V[AP_LV.VERT] === 4, 'ASEL stays green while the sim flies the VS capture');
ap.vs = 0; ap.alt = 1; sync(); V['INDICATED ALTITUDE:1'] = 15950; V['VERTICAL SPEED'] = 400; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 16000; run(0.5);
check(V[AP_LV.VERT] === 4, 'the sim captured: ASEL until settled');
V['INDICATED ALTITUDE:1'] = 16000; V['VERTICAL SPEED'] = 0; run(0.5); check(V[AP_LV.VERT] === 3, 'settled: ALT');
ap.alt = 0; sync(); V['INDICATED ALTITUDE:1'] = 0; V['VERTICAL SPEED'] = 0; V[AP_LV.ALT_SET] = 0; lg.requestToga(); run(0.5); V['SIM ON GROUND'] = 0;
V['ELECTRICAL BUS VOLTAGE:8'] = 0; run(0.5); check(V[AP_LV.VERT] !== 7 && V[AP_LV.LAT] !== 6, 'FGC unpowered: TO dropped');
V['ELECTRICAL BUS VOLTAGE:8'] = 28; lg.requestToga(); V['ELECTRICAL BUS VOLTAGE:8'] = 0; run(0.3); V['ELECTRICAL BUS VOLTAGE:8'] = 28; run(0.5);
check(V[AP_LV.VERT] !== 8, 'GA request without FGC power: ignored');
// v0.29b: TMJ AFCS 4.3.8.1 / 4.3.8.3 - FD system (CB A16) and coupled-side MADC (ADC 1, CB A15) valid to engage; GA drops when they fail
lg.requestToga(); run(0.5); check(V[AP_LV.VERT] === 8, 'GA engaged');
V['L:DO328_OH_CB_A15'] = 1; CB.refresh(); run(0.5); check(V[AP_LV.VERT] !== 8 && V[AP_LV.LAT] !== 7, 'ADC 1 breaker pulled: GA disengages');
lg.requestToga(); run(0.5); check(V[AP_LV.VERT] !== 8, 'GA cannot engage without ADC 1');
V['L:DO328_OH_CB_A15'] = 0; V['L:DO328_OH_CB_A16'] = 1; CB.refresh(); lg.requestToga(); run(0.5); check(V[AP_LV.VERT] !== 8, 'GA cannot engage with FD/AP & DISP CTL 1 (A16) pulled');
V['L:DO328_OH_CB_A16'] = 0; CB.refresh(); press('STBY'); run(0.5);
// the sim drops the AP a moment after the push: no false reset; an AP engaged later by any means (sim key binding) resets GA
lg.requestToga(); run(0.1); ap.master = 1; sync(); run(1); check(V[AP_LV.VERT] === 8, 'AP still reading on 1 s after the push (sim lag): GA stays');
ap.master = 0; sync(); run(2); ap.master = 1; sync(); run(0.5); check(V[AP_LV.VERT] !== 8, 'AP engaged by the sim binding later: GA resets');
ap.master = 0; sync(); press('STBY'); run(0.5);
// v0.29a: TM 22 Table 13 - pitch command ramps to 8 deg from the attitude and catches up with a faster rotation.  v0.70 (KDAB GA: 'the
// FD bars stayed level'): at GA_RATE 3 deg/s (was 0.1 g = 0.91 deg/s at 120 kt - slower than any rotation, the bars sat on the symbol)
press('STBY'); run(0.5); V['AIRSPEED TRUE'] = 120; V['PLANE PITCH DEGREES'] = -1; lg.requestToga(); run(0.1);
const gc = (): number => V['L:DO328_FD_GA_PITCH'];
check(V[AP_LV.VERT] === 8 && Math.abs(gc() - 1) < 0.35, 'GA from 1 deg nose up: command starts at the attitude', `${gc()}`);
run(0.9); check(Math.abs(gc() - 4) < 0.35 && Math.abs(V['AUTOPILOT PITCH HOLD REF'] + gc()) < 0.15, 'v0.70: 1 s later ~4 deg (3 deg/s ramp), sim pitch hold follows', `${gc()} / ref ${V['AUTOPILOT PITCH HOLD REF']}`);
V['PLANE PITCH DEGREES'] = -6.5; run(0.2); check(gc() >= 6.5 && gc() < 7.2, 'pilot ahead at 6.5 deg: command catches up', `${gc()}`);
run(3); check(gc() === 8 && V['AUTOPILOT PITCH HOLD REF'] === -8, 'command settles at 8 deg', `${gc()}`);
{ V['PLANE PITCH DEGREES'] = 0; press('STBY'); run(0.5); lg.requestToga(); let lead = 0;
  for (let i = 0; i < 20; i++) { V['PLANE PITCH DEGREES'] = -(i * 0.1); run(0.1); lead = Math.max(lead, gc() - i * 0.1); }   // slow rotation, 1 deg/s
  check(lead > 3, 'v0.70: pilot rotating at 1 deg/s - the bars lead him nose up (the KDAB GA showed them level)', `lead ${lead.toFixed(1)} deg`); }
V['PLANE PITCH DEGREES'] = 0; V['AIRSPEED TRUE'] = 0;
// ---- 10. v0.29c TMJ AFCS: NAV engages HDG for the intercept, capture only after 3 s armed; APP on an ILS arms LOC + GS at once;
// ASEL -> ALT at 25 ft / 5 ft/s; a preselect change during the capture -> ASEL armed again
press('STBY'); run(0.5); if (!ap.master) { press('AP'); run(0.5); }
V['NAV ACTIVE FREQUENCY:1'] = 113.9; V['NAV HAS LOCALIZER:1'] = 0; V['NAV OBS:1'] = CRS; fullScale = 10; pos.x = -20; pos.y = -0.3; hdg = 88; V['AUTOPILOT HEADING LOCK DIR:1'] = 90; run(0.2);
K.length = 0; press('NAV'); run(0.5);
check(K.indexOf('AP_HDG_HOLD_ON') < 0 && V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 3, 'NAV from ROL: HDG green + VOR white (TMJ AFCS 4.2.2) - v0.70 our HDG, not the sim HDG hold');
check(K.indexOf('AP_NAV1_HOLD_ON') < 0, 'on the radial already: no capture before 3 s armed');
run(3); check(K.indexOf('AP_NAV1_HOLD_ON') >= 0, 'captured after 3 s');
press('STBY'); run(0.5); V['NAV ACTIVE FREQUENCY:1'] = 110.3; V['NAV HAS LOCALIZER:1'] = 1; fullScale = 2.5; pos.x = -15; pos.y = -1.2; hdg = 60; run(0.2);
press('APP'); run(0.5); check(V[AP_LV.LAT_ARM] === 4 && (V[AP_LV.VERT_ARM] & 2) === 2, 'APP on an ILS: LOC and GS armed white at once (Fig. 33)');
press('STBY'); run(0.5); V['INDICATED ALTITUDE:1'] = 7000; V['VERTICAL SPEED'] = 1500; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 9000; press('VS'); run(0.5);
ap.vs = 0; ap.alt = 1; sync(); V['INDICATED ALTITUDE:1'] = 8900; V['VERTICAL SPEED'] = 600; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 9000; run(0.5);
check(V[AP_LV.VERT] === 4, 'ASEL capture (green)');
V['INDICATED ALTITUDE:1'] = 8970; V['VERTICAL SPEED'] = 250; run(0.3); check(V[AP_LV.VERT] === 4, '30 ft out at 250 fpm: still ASEL');
V['INDICATED ALTITUDE:1'] = 8980; V['VERTICAL SPEED'] = 250; run(0.3); check(V[AP_LV.VERT] === 3, '20 ft out, under 5 ft/s: ALT (TMJ AFCS 4.3.4)');
ap.alt = 0; sync(); press('STBY'); run(0.5); press('VS'); run(0.3); ap.vs = 0; ap.alt = 1; sync(); V['INDICATED ALTITUDE:1'] = 8900; V['VERTICAL SPEED'] = 600; run(0.5);
check(V[AP_LV.VERT] === 4, 'ASEL capture again');
V['L:DO328_FGP_K_ALT'] = (V['L:DO328_FGP_K_ALT'] || 0) + 5; run(0.5);
check(ap.alt === 0 && V[AP_LV.VERT] === 1 && V[AP_LV.VERT_ARM] === 1, 'preselect changed during the capture: PIT + ASEL armed again (TMJ AFCS 4.3.4 NOTE)');
// ---- 10b. v0.85c (KCVG-KCLE 2026-10-19 t 3765): the real sim keeps its altitude arm on during the capture and copies a new preselect into
// the hold slot (then flies to it under an ALT FMA); from pitch hold it re-captures within ~400 ft while armed.  Cancel must stick.
{
  const capAt = (): void => {                                            // ASEL capture of 3,000 from VS, arm left on (apbits 1920)
    ap.alt = 0; ap.vs = 0; sync(); press('STBY'); run(0.5);
    V['INDICATED ALTITUDE:1'] = 3300; V['VERTICAL SPEED'] = -800; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 3000; V[AP_LV.ALT_SET] = 1; press('VS'); run(0.5);
    ap.vs = 0; ap.alt = 1; V['AUTOPILOT ALTITUDE ARM'] = 1; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 3000; sync();
    V['INDICATED ALTITUDE:1'] = 3060; V['VERTICAL SPEED'] = -200; run(0.5);
  };
  armCopy = true;
  capAt(); check(V[AP_LV.VERT] === 4, '10b: slow ASEL capture of 3,000 (green)');
  SimVar.SetSimVarValue('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet', 2800); run(0.3);       // hardware binding: slot 1 written directly
  check(ap.alt === 0 && V[AP_LV.VERT] === 1 && V[AP_LV.VERT_ARM] === 1 && !V['AUTOPILOT ALTITUDE ARM'], '10b: preselect 2,800 from a binding: PIT + ASEL white, sim arm off');
  let held = 0; run(3, () => { if (ap.alt) { held++; } });
  check(held === 0 && V[AP_LV.VERT] === 1, '10b: no re-capture of 2,800 in the next 3 s (the sim does not fly to it)', `alt-hold ticks ${held}`);
  capAt(); check(V[AP_LV.VERT] === 4, '10b: capture again');
  V['L:DO328_FGP_K_ALT'] = (V['L:DO328_FGP_K_ALT'] || 0) - 2; run(0.3);                 // our ALT knob, two detents down
  held = 0; run(3, () => { if (ap.alt) { held++; } });
  check(ap.alt === 0 && V[AP_LV.VERT] === 1 && V[AP_LV.VERT_ARM] === 1 && held === 0, '10b: preselect from the FGP knob: PIT + ASEL white, no re-capture', `alt-hold ticks ${held}, sel ${V['AUTOPILOT ALTITUDE LOCK VAR:1']}`);
  V['INDICATED ALTITUDE:1'] = 2900; V['VERTICAL SPEED'] = -900; run(1);                  // descending towards the new preselect: capture through the lead
  check(V[AP_LV.VERT] === 4 || V[AP_LV.VERT] === 2 || V[AP_LV.VERT] === 1, '10b: descending to the new preselect, FMA PIT / ASEL', `vert ${V[AP_LV.VERT]}`);
  // settled ALT with the arm left on: the arm goes off, ALT stays
  capAt(); V['INDICATED ALTITUDE:1'] = 3005; V['VERTICAL SPEED'] = 0; run(0.5); check(V[AP_LV.VERT] === 3, '10b: settled - ALT');
  run(2.5); check(!V['AUTOPILOT ALTITUDE ARM'] && ap.alt === 1 && V[AP_LV.VERT] === 3, '10b: settled ALT: the sim arm switched off, ALT kept');
  SimVar.SetSimVarValue('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet', 2000); run(0.5);
  check(ap.alt === 1 && V['AUTOPILOT ALTITUDE LOCK VAR:3'] === 3000 && V[AP_LV.VERT] === 3, '10b: preselect changed in a settled ALT: ALT 3,000 kept (no copy)');
  armCopy = false; ap.alt = 0; sync();
}
// ---- 11. FMS build 3 VNAV: the FGC executes the FMS submode (Vnav.ts) on the sim autopilot
press('STBY'); run(0.5); ap.alt = 0; ap.vs = 0; ap.flc = 0; sync();
V['L:DO328_NAVSRC_1'] = 1; V[AP_LV.ALT_SET] = 1; V[AP_LV.IAS_SET] = 1; V['AUTOPILOT AIRSPEED HOLD VAR'] = 200;
V['INDICATED ALTITUDE:1'] = 15000; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 15000; V['VERTICAL SPEED'] = 0;
V['L:DO328_FMS_VN_AVAIL'] = 0; const u0 = V['L:DO328_VNAV_UNAVAIL_N'] || 0; press('VNAV'); run(0.5);
check(!V['L:DO328_VNAV_ON'] && (V['L:DO328_VNAV_UNAVAIL_N'] || 0) === u0 + 1, 'VNAV without PERF: not engaged, the FMS shows PERF-VNAV UNAVAILABLE');
V['L:DO328_FMS_VN_AVAIL'] = 1; V['L:DO328_FMS_VN_MODE'] = 1; V['L:DO328_FMS_VN_ARM'] = 16; press('VNAV'); run(0.5);
check(V['L:DO328_VNAV_ON'] === 1 && V['L:DO328_FGP_LT_VNAV'] === 1 && (V[AP_LV.VERT_ARM] & 16) === 16, 'VNAV engaged: VNAV bar, VNAV armed (white) while the FMS decides');
V['L:DO328_FMS_VN_MODE'] = 4; V['L:DO328_FMS_VN_TGT'] = 15000; V['L:DO328_FMS_VN_ARM'] = 0; K.length = 0; run(1);
check(K.indexOf('AP_ALT_HOLD_ON') < 0 && ap.vs === 1 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === 0 && V[AP_LV.VERT] === 11, 'v0.70 VALT: the sim VS mode at 0 fpm on the FMS target (no sim ALT hold), FMA VALT', `${V['AUTOPILOT VERTICAL HOLD VAR:1']} ${K.join(',')}`);
check(V['L:DO328_FGP_LT_ALT'] === 0, 'VALT: ALT bar stays dark (VNAV bar lit)');
V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 3000; V['L:DO328_FMS_VN_MODE'] = 5; V['L:DO328_FMS_VN_VS'] = -1330; V['L:DO328_FMS_VN_TGT'] = 6000; V['L:DO328_FMS_VN_ARM'] = 4; K.length = 0; run(1);
check(ap.vs === 1 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === -1330 && V[AP_LV.VERT] === 12 && (V[AP_LV.VERT_ARM] & 4) === 4, 'VPTH: sim VS at the FMS vertical speed, FMA VPTH, VASL armed', `${V['AUTOPILOT VERTICAL HOLD VAR:1']} ${V[AP_LV.VERT]}`);
V['L:DO328_FMS_VN_VS'] = -1500; run(0.5); check(V['AUTOPILOT VERTICAL HOLD VAR:1'] === -1500, 'VPTH: the VS command follows the FMS');
const f0 = V['L:DO328_VNAV_FLCH_N'] || 0; K.length = 0; press('FLCH'); run(0.3);
check((V['L:DO328_VNAV_FLCH_N'] || 0) === f0 + 1 && V['L:DO328_VNAV_ON'] === 1 && K.indexOf('FLIGHT_LEVEL_CHANGE_ON') < 0, 'FLCH with VNAV: a VFLCH request to the FMS, no plain FLCH (AF-5)');
V['L:DO328_FMS_VN_MODE'] = 2; V['L:DO328_FMS_SPD'] = 270; K.length = 0; run(1.5);
check(ap.flc === 1 && V['AUTOPILOT AIRSPEED HOLD VAR'] === 270 && V[AP_LV.VERT] === 9, 'VFLCH: sim FLC at the FMS speed, FMA VFLCH', `${V['AUTOPILOT AIRSPEED HOLD VAR']}`);
V['L:DO328_FGP_K_PITCH'] = (V['L:DO328_FGP_K_PITCH'] || 0) + 2; K.length = 0; run(0.5);
check(V['L:DO328_VNAV_ON'] === 1 && ap.flc === 1 && K.length === 0 || K.every(k => k === 'AP_SPD_VAR_SET'), 'pitch wheel in VFLCH: no effect (Autoflight)');
press('VS'); run(0.5);
check(!V['L:DO328_VNAV_ON'] && V['AUTOPILOT AIRSPEED HOLD VAR'] === 200 && V[AP_LV.VERT] === 2, 'VS cancels VNAV; the pilot IAS bug comes back', `${V['AUTOPILOT AIRSPEED HOLD VAR']} ${V[AP_LV.VERT]}`);
press('VNAV'); run(0.3); V['L:DO328_FMS_VN_MODE'] = 4; run(0.5); press('FMS_L'); run(0.5);
check(!V['L:DO328_VNAV_ON'] && V[AP_LV.VERT] === 1, 'nav source FMS -> VOR: VNAV off, PIT (VN-3 / VN-17)');
V['L:DO328_NAVSRC_1'] = 1; press('VNAV'); run(0.3); const g0 = V['L:DO328_FMS_GA_N'] || 0; lg.requestToga(); run(0.5);
check(!V['L:DO328_VNAV_ON'] && (V['L:DO328_FMS_GA_N'] || 0) === g0 + 1 && V[AP_LV.VERT] === 8, 'GA in flight: VNAV off, FMS asked for the missed approach (AP-8)');
press('STBY'); run(0.5);
// v0.48: the pilot's coupled AHRS goes invalid (failure / initialization) -> autopilot disengages; reverted to AHRS 2 it engages again
press('AP'); run(0.5); const apWas = ap.master;
V['L:DO328_AHRS_VALID_1'] = 0; run(1.5);
check(apWas === 1 && ap.master === 0, 'AHRS 1 invalid: the autopilot disengages (TMJ AFCS 4.3.8.3)');
V['L:DO328_REV_ATTHDG'] = 1; press('AP'); run(0.5);
check(ap.master === 1, 'ATT/HDG reverted to AHRS 2: the autopilot engages again');
V['L:DO328_REV_ATTHDG'] = 0; V['L:DO328_AHRS_VALID_1'] = 1;
// ---- v0.53a (the author: 'LNAV engaging on the takeoff roll instead of getting wings level to 400'): LNAV armed on the ground captures only
// above 400 ft radio altitude; T/O resets an LNAV selected before it (FCOM / TMJ), so T/O first, then NAV
press('STBY'); run(0.5); ap.master = 0; ap.hdg = 0; ap.vs = 0; ap.alt = 0; ap.flc = 0; sync(); run(0.5);
V['SIM ON GROUND'] = 1; V['RADIO HEIGHT'] = 0; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_VALID'] = 1; V['L:DO328_FMS_HDG_LEG'] = 0;
pos.x = -40; pos.y = 0; hdg = 90; V['AUTOPILOT BANK HOLD REF'] = 0; run(0.5);
press('NAV'); run(0.5); check(V[AP_LV.LAT_ARM] === 5 && V[AP_LV.LAT] !== 5, 'ground, on the runway centreline = the FMS track: NAV arms LNAV, no capture');
lg.requestToga(); run(0.5); check(V[AP_LV.LAT] === 6 && V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'NAV'] === 0, 'T/O pushed after NAV: LNAV reset (FCOM Autoflight p27, TMJ 4.2.4.2) - T/O wings level');
press('NAV'); run(0.5); check(V[AP_LV.LAT] === 6 && V[AP_LV.VERT] === 7 && V[AP_LV.LAT_ARM] === 5, 'T/O then NAV: T/O / T/O with LNAV armed white');
run(20); check(V[AP_LV.LAT] === 6 && V[AP_LV.LAT_ARM] === 5, 'take-off roll (20 s on the track): still T/O wings level, LNAV armed');
V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 150; run(3); V['RADIO HEIGHT'] = 390; run(3);
check(V[AP_LV.LAT] === 6 && V[AP_LV.LAT_ARM] === 5 && Math.abs(V['AUTOPILOT BANK HOLD REF'] || 0) < 0.01, 'airborne below 400 ft RA: wings level, LNAV still armed');
V['RADIO HEIGHT'] = 420; run(1); check(V[AP_LV.LAT] === 5 && V[AP_LV.VERT] === 7 && V[AP_LV.LAT_ARM] === 0, 'above 400 ft: LNAV captures (green), the T/O pitch part stays');
V['RADIO HEIGHT'] = 300; run(2); check(V[AP_LV.LAT] === 5, 'below 400 ft again in flight: LNAV stays (inhibit only after a ground phase)');
V['SIM ON GROUND'] = 1; V['RADIO HEIGHT'] = 0; run(1); check(V[AP_LV.LAT] !== 5 && V[AP_LV.LAT_ARM] === 5, 'LNAV engaged on the ground (after landing): back to armed, no steering');
V['SIM ON GROUND'] = 0; V['L:DO328_FMS_VALID'] = 0; press('STBY'); run(0.5);
// v0.69 (the author: 'HDG mode immediately captures on the ground in TO mode ... wings level until 400'): HDG pressed in the ground phase arms
V['SIM ON GROUND'] = 1; V['RADIO HEIGHT'] = 0; ap.hdg = 0; sync(); run(1); lg.requestToga(); run(0.5);
press('HDG'); run(0.5); check(V[AP_LV.LAT] === 6 && V[AP_LV.LAT_ARM] === 2 && ap.hdg === 0, 'ground, T/O then HDG: T/O wings level, HDG armed (white), the sim heading hold off');
V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 250; run(3); check(V[AP_LV.LAT] === 6 && V[AP_LV.LAT_ARM] === 2 && ap.hdg === 0, 'airborne below 400 ft RA: still wings level, HDG armed');
V['RADIO HEIGHT'] = 420; run(1); check(ap.hdg === 0 && V['AUTOPILOT BANK HOLD'] === 1 && V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 0 && V[AP_LV.VERT] === 7, 'above 400 ft: HDG engages (green), the T/O pitch part stays');
press('HDG'); run(0.5); check(V[AP_LV.LAT] !== 2, 'HDG pressed again in flight: off as before');
press('HDG'); run(0.5); check(V[AP_LV.LAT] === 2 && ap.hdg === 0, 'in flight above 400 ft: HDG engages at once (v0.70 our law)');
V['SIM ON GROUND'] = 1; V['RADIO HEIGHT'] = 0; press('STBY'); run(0.5); press('HDG'); run(0.3); press('HDG'); run(0.3);
check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LAT] !== 2, 'ground: HDG pressed twice disarms');
V['SIM ON GROUND'] = 0; press('STBY'); run(0.5);
// ---- 12. v0.58 (the author: FLCH from the FGP 'wrong FMA / won't engage'; recordings 2026-10-09): the sim's altitude arm stays off in FLCH /
// VFLCH until the capture lead; an arm left from VS is cleared before FLC engages; an early sim capture is undone; ASEL settles on slot 1
press('STBY'); run(0.5); ap.master = 0; ap.hdg = 0; ap.vs = 0; ap.alt = 0; ap.flc = 0; V['AUTOPILOT ALTITUDE ARM'] = 0; sync();
V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 5000; V['L:DO328_NAVSRC_1'] = 0; V[AP_LV.ALT_SET] = 1; V[AP_LV.IAS_SET] = 1; V['AUTOPILOT AIRSPEED HOLD VAR'] = 210;
V['AIRSPEED INDICATED'] = 250; let h = 15000; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = 0; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 15000;
const step = (vs: number): void => { T += 100; if (ap.flc) { h += vs / 600; V['VERTICAL SPEED'] = vs; } fly(0.1); V['INDICATED ALTITUDE:1'] = h; lg.update(T); };
press('AP'); run(0.5); press('ALTSEL'); run(0.5);
check(V[AP_LV.VERT] === 3 && V['AUTOPILOT ALTITUDE LOCK VAR:3'] === 15000, 'v0.58: ALT hold at 15,000 (slot 3)');
V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 10000; run(0.5); CC.length = 0; press('FLCH'); run(0.5);
check(ap.flc === 1 && V[AP_LV.VERT] === 5 && V[AP_LV.VERT_ARM] === 1 && V[AP_LV.LT + 'FLCH'] === 1, 'FLCH from ALT 15,000 with 10,000 preselected: FLCH green + ASEL white (was: ALT lock / ASEL within 0.5 s)');
check(V['AUTOPILOT AIRSPEED HOLD VAR'] === 250 && V[AP_LV.IAS_SET] === 1, 'FLCH: the IAS bug synced to the present airspeed (250; it was 210)');
for (let i = 0; i < 600; i++) { step(-2000); }
check(ap.flc === 1 && V[AP_LV.VERT] === 5 && !V['AUTOPILOT ALTITUDE ARM'], '1 min of FLCH descent: still FLCH, the sim capture not armed far from the preselect', `${h.toFixed(0)} ft`);
for (let i = 0; i < 3000 && ap.flc; i++) { step(-2000); }
check(ap.alt === 1 && ap.flc === 0 && h - 10000 > 300 && h - 10000 < 520, 'inside the capture lead (500 ft at 2,000 fpm): the sim armed and captured', `${h.toFixed(0)} ft`);
run(0.3); check(V[AP_LV.VERT] === 4, 'ASEL green during the capture');
V['INDICATED ALTITUDE:1'] = 10010; V['VERTICAL SPEED'] = -100; run(0.5);
check(V[AP_LV.VERT] === 3, 'settled on the active slot (slot 1 = 10,000; slot 3 still holds 15,000): ALT, not ASEL for 60 s', `vert ${V[AP_LV.VERT]}`);
h = 10010; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 14000; V['VERTICAL SPEED'] = 1500; press('VS'); run(2.5);
check(ap.vs === 1 && V['AUTOPILOT ALTITUDE ARM'] === 1 && V[AP_LV.VERT] === 2, 'VS climbing to 14,000: the sim capture armed (VS keeps it)');
press('FLCH'); run(0.5);
check(ap.flc === 1 && V[AP_LV.VERT] === 5 && !V['AUTOPILOT ALTITUDE ARM'], 'FLCH from VS: the arm cleared first, then FLC - no instant capture');
const r0 = V['L:DO328_FLC_REENG_N'] || 0; ap.flc = 0; ap.alt = 1; V['AUTOPILOT ALTITUDE ARM'] = 1; sync(); run(0.5);
check(ap.flc === 1 && V[AP_LV.VERT] === 5 && (V['L:DO328_FLC_REENG_N'] || 0) === r0 + 1, 'the sim dropped FLC into ALT 4,000 ft from the preselect right after the push: FLC engaged again, FMA stays FLCH');
run(5); ap.flc = 0; ap.alt = 1; sync(); run(0.5);
check(ap.flc === 0 && V[AP_LV.VERT] === 4, 'more than 4 s after the push a sim capture is left alone (ASEL)');
// VNAV VFLCH to the preselector: FLC engaged once and kept (no FLC <-> ALT ping-pong); inside the lead the sim captures -> VALT
press('STBY'); run(0.5); ap.alt = 0; ap.vs = 0; ap.flc = 0; V['AUTOPILOT ALTITUDE ARM'] = 0; sync();
h = 12000; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = 0; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 6000;
V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_VN_AVAIL'] = 1; V['L:DO328_FMS_VN_MODE'] = 1; V['L:DO328_FMS_VN_ARM'] = 0; press('VNAV'); run(0.5);
V['L:DO328_FMS_VN_MODE'] = 2; V['L:DO328_FMS_VN_TGT'] = 6000; V['L:DO328_FMS_SPD'] = 250; K.length = 0;
for (let i = 0; i < 1200; i++) { step(-2000); }
const flcOn = K.filter(k => k === 'FLIGHT_LEVEL_CHANGE_ON').length;
check(V['L:DO328_VNAV_ON'] === 1 && ap.flc === 1 && V[AP_LV.VERT] === 9 && flcOn === 1, 'VFLCH to the preselector 6,000: FLC engaged once and kept for 2 min (was FLC <-> ALT every 1-5 s)', `${flcOn} x FLC_ON, ${h.toFixed(0)} ft`);
for (let i = 0; i < 3000 && ap.flc; i++) { step(-2000); }
run(0.5); check(ap.alt === 1 && V[AP_LV.VERT] === 10 && h - 6000 > 300 && h - 6000 < 520, 'VFLCH inside the capture lead: the sim captures, FMA VASL (v0.71: VALT only at the target; KDAB 695 ft for 500)', `${h.toFixed(0)} ft, vert ${V[AP_LV.VERT]}`);
for (let i = 0; i < 600 && Math.abs(h - 6000) > 20; i++) { T += 100; h += Math.max(-1500, Math.min(1500, (6000 - h) * 4)) / 600; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = (6000 - h) * 4; fly(0.1); lg.update(T); }
run(0.5); check(V[AP_LV.VERT] === 11, 'v0.71: ... VALT once within 25 ft of the selector', `${h.toFixed(0)} ft, vert ${V[AP_LV.VERT]}`);
press('VNAV'); run(0.3); press('STBY'); run(0.5); V['L:DO328_NAVSRC_1'] = 0;
// ---- 13. v0.70 HDG on the sim's bank hold (HDG_LAW): the sim's HDG hold reset its pitch actuator in 6 of 9 engagements (recordings
// 2026-10-09 / 10-14; KDAB 19:57:23 LNAV -> HDG: 0.5 g, 4,300 fpm dive) - it is never engaged now
{
  press('STBY'); run(0.5); ap.master = 1; ap.hdg = 0; ap.nav = 0; ap.apr = 0; ap.vs = 0; ap.alt = 0; ap.flc = 0; sync();
  V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 5000; V['AIRSPEED TRUE'] = 180; V['L:DO328_NAVSRC_1'] = 0; V['L:DO328_FMS_VALID'] = 0; V[AP_LV.BANK_LO] = 0;
  const w = (a: number): number => ((a % 360) + 540) % 360 - 180;
  hdg = 60; V['AUTOPILOT HEADING LOCK DIR:1'] = 150; V['AUTOPILOT BANK HOLD REF'] = 0; run(0.5);
  K.length = 0; let maxB = 0, over = 0, maxRoll = 0, pb = V['AUTOPILOT BANK HOLD REF'] || 0;
  press('HDG');
  for (let i = 0; i < 600; i++) { run(0.1); const b = bankS; maxB = Math.max(maxB, Math.abs(b)); maxRoll = Math.max(maxRoll, Math.abs(b - pb) / 0.1); pb = b; over = Math.max(over, w(hdg - 150)); }
  check(K.indexOf('AP_HDG_HOLD_ON') < 0 && V[AP_LV.LAT] === 2 && V['AUTOPILOT BANK HOLD'] === 1 && V[AP_LV.LT + 'HDG'] === 1, 'v0.70 HDG: our law on the sim bank hold, FMA HDG, HDG bar lit - the sim HDG hold never engaged');
  check(maxB > 24 && maxB <= 28.5 && Math.abs(w(hdg - 150)) < 1.5 && over < 2 && Math.abs(bankS) < 1, 'HDG 060 -> 150: right turn at about 27 deg, rolls out on 150 without overshoot', `max bank ${maxB.toFixed(1)}, heading ${hdg.toFixed(1)}, overshoot ${over.toFixed(1)}`);
  check(maxRoll < 5, 'HDG: smooth roll (3 deg/s through the bank-hold lead)', `${maxRoll.toFixed(1)} deg/s`);
  press('BANK'); run(0.3); V['AUTOPILOT HEADING LOCK DIR:1'] = 240; maxB = 0;
  for (let i = 0; i < 300; i++) { run(0.1); maxB = Math.max(maxB, Math.abs(bankS)); }
  check(maxB <= 18.5 && maxB > 15, 'HDG with the BANK button: 17 deg (FCOM Autoflight; the fitted sim bank hold overshoots ~1 deg)', `max bank ${maxB.toFixed(1)}`);
  press('BANK'); run(0.3);
  hdg = 0; V['AUTOPILOT HEADING LOCK DIR:1'] = 179; run(6); const h1 = hdg;
  V['AUTOPILOT HEADING LOCK DIR:1'] = 200; let minH = 1e9, rightOnly = true; const h0 = hdg;
  for (let i = 0; i < 900; i++) { run(0.1); if (bankS > 3) { rightOnly = false; } minH = Math.min(minH, ((hdg - h0) % 360 + 360) % 360); }
  check(h1 > 5 && rightOnly && Math.abs(w(hdg - 200)) < 2, 'bug moved across the tail mid-turn (179 -> 200): keeps turning right onto 200', `${h1.toFixed(0)} -> ${hdg.toFixed(0)}`);
  void minH;
  // LNAV in a turn, then HDG (the KDAB 19:57 case): the bank carries on from where it is - no jump, no sim HDG hold
  V['L:DO328_FMS_VALID'] = 1; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_HDG_LEG'] = 0; pos.x = -40; pos.y = 3; hdg = 150; V['AUTOPILOT HEADING LOCK DIR:1'] = 150; run(0.5);
  press('NAV'); let tCap = -1; for (let i = 0; i < 3000 && tCap < 0; i++) { run(0.1); if (V[AP_LV.LAT] === 5) { tCap = i; } }
  let bb = 0; for (let i = 0; i < 300 && Math.abs(bb) < 10; i++) { run(0.1); bb = V['AUTOPILOT BANK HOLD REF'] || 0; }
  const bs = bankS;
  K.length = 0; V['AUTOPILOT HEADING LOCK DIR:1'] = Math.round((hdg + (bb > 0 ? -60 : 60) + 360) % 360); press('HDG'); run(0.1);
  const b2 = V['AUTOPILOT BANK HOLD REF'] || 0;
  check(tCap >= 0 && Math.abs(bb) >= 10 && Math.abs(b2 - bs) < 2 && V[AP_LV.LAT] === 2 && K.indexOf('AP_HDG_HOLD_ON') < 0, 'LNAV rolling into a turn -> HDG: the bank hold takes the present bank (no roll jerk), our HDG, no sim HDG hold', `LNAV ref ${bb.toFixed(1)}, bank ${bs.toFixed(1)} -> ref ${b2.toFixed(1)}`);
  V['L:DO328_FMS_VALID'] = 0; V['L:DO328_NAVSRC_1'] = 0;
  // the sim's HDG hold engaged from outside (a key binding): taken over by our HDG
  press('STBY'); run(0.5); K.length = 0; SimVar.SetSimVarValue('K:AP_HDG_HOLD_ON', 'number', 0); run(0.5);
  check(ap.hdg === 0 && K.indexOf('AP_HDG_HOLD_OFF') >= 0 && V[AP_LV.LAT] === 2 && V['AUTOPILOT BANK HOLD'] === 1, 'sim HDG hold engaged by a key binding: switched off, our HDG takes over (FMA HDG)');
  press('STBY'); run(0.5); V['AIRSPEED TRUE'] = 0;
}
// ---- 14. v0.70 LNAV after a direct-to (KDAB 18:38: armed 12 s at 0.39 -> 0.10 NM): near the DIR path LNAV captures at once
{
  press('STBY'); run(0.5); ap.master = 1; sync(); V['AIRSPEED TRUE'] = 180; V['L:DO328_FMS_VALID'] = 1; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_HDG_LEG'] = 0;
  const setup = (dir: number): void => { pos.x = -40; pos.y = -0.39; hdg = 80; V['AUTOPILOT HEADING LOCK DIR:1'] = 80; V['L:DO328_FMS_DIR_LEG'] = dir; };
  setup(0); press('HDG'); run(0.5); press('NAV'); run(0.5);
  check(V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 5, 'ordinary leg, 0.39 NM off, converging slowly: LNAV armed, HDG flies on (lead law)');
  press('STBY'); run(0.5); setup(1); press('HDG'); run(0.5); const re0 = V['L:DO328_FMS_DIR_RE_N'] || 0; press('NAV'); run(0.5);
  check(V[AP_LV.LAT] === 5, 'v0.70: direct-to leg, 0.39 NM off its path: LNAV captures at once');
  check((V['L:DO328_FMS_DIR_RE_N'] || 0) === re0 + 1, 'v0.71: LNAV engaged on a direct-to: the FMS is asked to re-anchor it once (Fms.reanchorDirect)');
  V['L:DO328_FMS_DIR_LEG'] = 0; V['L:DO328_FMS_VALID'] = 0; V['L:DO328_NAVSRC_1'] = 0; press('STBY'); run(0.5); V['AIRSPEED TRUE'] = 0;
}
// ---- 15. v0.70 APP pushed in LNAV with a localizer on NAV 1 (KDAB 19:43 'very rough transition from magenta to green needles'): LOC / GS
// armed white, LNAV + VNAV fly on; at the LOC capture the source goes to LOC 1, the sim approach hold takes over from the bank hold and
// VNAV ends with the sim's VS left running (FMA VS)
{
  press('STBY'); run(0.5); ap.master = 1; ap.vs = 0; ap.alt = 0; ap.flc = 0; ap.apr = 0; ap.nav = 0; sync();
  V['AIRSPEED TRUE'] = 180; V['L:DO328_FMS_VALID'] = 1; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_HDG_LEG'] = 0; V['L:DO328_FMS_DIR_LEG'] = 0;
  V['NAV ACTIVE FREQUENCY:1'] = 110.3; V['NAV HAS NAV:1'] = 1; V['NAV HAS LOCALIZER:1'] = 1; V['NAV OBS:1'] = 90; fullScale = 2.5;
  pos.x = -25; pos.y = 0.6; hdg = 110; V['AUTOPILOT HEADING LOCK DIR:1'] = 110; V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 3000;
  press('HDG'); run(0.5); press('NAV'); let cap = -1; for (let i = 0; i < 1200 && cap < 0; i++) { run(0.1); if (V[AP_LV.LAT] === 5) { cap = i; } }
  V['INDICATED ALTITUDE:1'] = 4000; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 1600; V[AP_LV.ALT_SET] = 1; V['L:DO328_FMS_VN_AVAIL'] = 1; V['L:DO328_FMS_VN_MODE'] = 1;
  press('VNAV'); run(0.3); V['L:DO328_FMS_VN_MODE'] = 5; V['L:DO328_FMS_VN_VS'] = -800; V['L:DO328_FMS_VN_TGT'] = 1600; run(1);
  const vnOn = V['L:DO328_VNAV_ON'] === 1 && ap.vs === 1;
  pos.y = 1.2; run(0.2);                                                  // LNAV 1.2 NM north of the localizer course (CDI pegged)
  K.length = 0; press('APP'); run(0.5);
  check(cap >= 0 && vnOn && V[AP_LV.LAT] === 5 && V[AP_LV.LAT_ARM] === 4 && (V[AP_LV.VERT_ARM] & 2) === 2 && V['L:DO328_NAVSRC_1'] === 1 && V['L:DO328_VNAV_ON'] === 1 && K.indexOf('AP_HDG_HOLD_ON') < 0,
    'v0.70 APP in LNAV, ILS on NAV 1: LNAV green + LOC / GS white, FMS source and VNAV stay, no sim HDG hold', `lat ${V[AP_LV.LAT]} arm ${V[AP_LV.LAT_ARM]} varm ${V[AP_LV.VERT_ARM]}`);
  pos.y = 0.05; run(4);
  check(V['L:DO328_NAVSRC_1'] === 0 && ap.apr === 1 && V[AP_LV.LAT] === 4 && K.indexOf('AP_HDG_HOLD_ON') < 0, 'LOC captured: nav source LOC 1, the sim approach hold, FMA LOC', `src ${V['L:DO328_NAVSRC_1']} apr ${ap.apr} lat ${V[AP_LV.LAT]}`);
  check(!V['L:DO328_VNAV_ON'] && ap.vs === 1 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === -800 && V[AP_LV.VERT] === 2 && (V[AP_LV.VERT_ARM] & 2) === 2, 'VNAV ends at the capture with the sim VS running at the path V/S (FMA VS, GS armed) - no vertical mode change', `vert ${V[AP_LV.VERT]} vs ${V['AUTOPILOT VERTICAL HOLD VAR:1']}`);
  press('STBY'); run(0.5); ap.apr = 0; ap.gsArm = 0; ap.vs = 0; sync(); V['L:DO328_FMS_VALID'] = 0; V['L:DO328_NAVSRC_1'] = 0; V['NAV HAS LOCALIZER:1'] = 0; V['AIRSPEED TRUE'] = 0;
}
// toy sim for the VNAV altitude tests: VS mode follows its reference with a 2.5 s lag, the sim's ALT hold flies 4 fpm/ft to its slot's
// target (the selector on slot 1 / 2, else slot 3); kick() = a vertical gust the VS hold then works off
let vsNow = 0;
const kick = (fpm: number): void => { vsNow += fpm; };
const stepS = (): void => {
  T += 100;
  if (ap.vs) { vsNow += (V['AUTOPILOT VERTICAL HOLD VAR:1'] - vsNow) * 0.1 / 2.5; }
  else if (ap.alt && !ap.flc) { const sl = V['AUTOPILOT ALTITUDE SLOT INDEX'] || 1; const e = V[`AUTOPILOT ALTITUDE LOCK VAR:${sl === 1 || sl === 2 ? sl : 3}`] - h; vsNow += (Math.max(-1000, Math.min(1000, e * 4)) - vsNow) * 0.1 / 2.5; }
  h += vsNow / 600; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = vsNow; fly(0.1); lg.update(T);
};
// v0.69 selector guard, v0.70: VNAV descending (VPTH, the sim in VS) with the slot index left at 3 and a sim that never captures -> the
// guard arms the capture on slot 1 inside the lead and, once more than 100 ft through the selector, flies the sim's VS back up to it
// (our altitude law, the arm on slot 1 - no sim ALT hold); the FMS then levels there (VALT at the selector)
ap.alt = 0; ap.vs = 0; ap.flc = 0; V['AUTOPILOT ALTITUDE ARM'] = 0; sync();
h = 12800; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = 0; vsNow = 0; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 10100; V[AP_LV.ALT_SET] = 1; V['SIM ON GROUND'] = 0;
V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_VN_AVAIL'] = 1; V['L:DO328_FMS_VN_MODE'] = 1; V['L:DO328_FMS_VN_ARM'] = 0; press('VNAV'); run(0.5);
V['L:DO328_FMS_VN_MODE'] = 5; V['L:DO328_FMS_VN_TGT'] = 10100; V['L:DO328_FMS_VN_VS'] = -1000; run(0.5);
V['AUTOPILOT ALTITUDE SLOT INDEX'] = 3; K.length = 0; CC.length = 0;
{
  const sg0 = V['L:DO328_VNAV_SELGUARD_N'] || 0; let armedAt = NaN, bustAt = NaN, low = 1e9, slot1 = false;
  for (let i = 0; i < 3000; i++) {
    stepS();
    if (V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1 && h > 10300) { slot1 = true; }
    if (isNaN(armedAt) && V['AUTOPILOT ALTITUDE ARM'] && V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1 && Math.abs(h - 10100) < 400) { armedAt = h; V['AUTOPILOT ALTITUDE ARM'] = 0; }   // toy: arm set, but this sim never captures
    if (isNaN(bustAt) && (V['L:DO328_VNAV_SELGUARD_N'] || 0) > sg0) { bustAt = h; }
    if (!isNaN(bustAt)) { low = Math.min(low, h); if (V['L:DO328_FMS_VN_MODE'] === 5 && Math.abs(h - 10100) < 110) { V['L:DO328_FMS_VN_MODE'] = 4; } }   // toy FMS: VASL / VALT at its target
  }
  check(slot1, 'VNAV VPTH: the altitude slot index goes back to the selector (was left at 3 after VALT)');
  check(!isNaN(armedAt) && armedAt > 10100, 'VPTH to the selector: the capture is armed on slot 1 before it (VNAV backup arm / guard)', `armed at ${armedAt.toFixed(0)} ft`);
  check(!isNaN(bustAt) && bustAt < 10000 && bustAt > 9950 && (V['L:DO328_VNAV_SELGUARD_N'] || 0) === sg0 + 1, 'selector guard: triggers once, 100 ft through the selector', `at ${bustAt.toFixed(0)} ft`);
  check(10100 - low < 300 && K.indexOf('AP_ALT_HOLD_ON') < 0, 'v0.70 selector guard: the sim VS back up to the selector, no sim ALT hold', `lowest ${low.toFixed(0)} ft`);
  check(Math.abs(h - 10100) < 30 && Math.abs(vsNow) < 100 && V[AP_LV.VERT] === 11 && ap.vs === 1, 'back on 10,100 and level, VALT (our law on the sim VS)', `${h.toFixed(0)} ft ${vsNow.toFixed(0)} fpm vert ${V[AP_LV.VERT]}`);
}
press('VNAV'); run(0.3); press('STBY'); run(0.5);
// v0.70 KDAB 2026-10-14 19:59:51 - 20:05: VNAV engaged level at 2,823 ft in VS (+300, the capture armed) with the selector BELOW at 1,700
// (later 100): FMS VALT 2,820.  The sim snaps a slot-3 ALT hold target up to the next 100 ft (2,820 -> 2,900); v0.69 re-engaged the hold
// every ~600 ms (hunting +-80 ft, up to +-800 fpm) and the guard read a +337 fpm climb as a bust and took the aircraft down towards the
// selector.  Now: VALT on the sim's VS mode, no sim ALT hold, the guard quiet (the aircraft never crossed the selector), gusts worked off.
{
  snapAlt = true; ap.alt = 0; ap.vs = 1; ap.flc = 0; V['AUTOPILOT ALTITUDE ARM'] = 1; V['AUTOPILOT ALTITUDE SLOT INDEX'] = 1; sync();
  h = 2823; vsNow = 89; V['INDICATED ALTITUDE:1'] = h; V['VERTICAL SPEED'] = vsNow; V['AUTOPILOT VERTICAL HOLD VAR:1'] = 300; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 1700;
  V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 3000; V[AP_LV.ALT_SET] = 1; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_VN_AVAIL'] = 1;
  V['L:DO328_FMS_VN_MODE'] = 1; V['L:DO328_FMS_VN_ARM'] = 0; press('VNAV'); stepS(); V['L:DO328_FMS_VN_MODE'] = 4; V['L:DO328_FMS_VN_TGT'] = 2820;
  K.length = 0; const sg0 = V['L:DO328_VNAV_SELGUARD_N'] || 0; let hi = -1e9, lo = 1e9, maxVs = 0, notValt = 0, armOn = 0;
  for (let i = 0; i < 2400; i++) {                                         // 4 minutes
    if (i === 300) { kick(400); } if (i === 600) { kick(-400); } if (i === 900) { kick(350); }
    if (i === 1200) { V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 1500; } if (i === 1210) { V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 1700; }
    if (i === 1330) { V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 500; } if (i === 1370) { V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 100; }
    stepS();
    if (i > 50) { hi = Math.max(hi, h); lo = Math.min(lo, h); maxVs = Math.max(maxVs, Math.abs(vsNow)); }
    if (V[AP_LV.VERT] !== 11) { notValt++; } if (i > 50 && V['AUTOPILOT ALTITUDE ARM']) { armOn++; }
  }
  const altOn = K.filter(k => k === 'AP_ALT_HOLD_ON').length;
  check(altOn === 0 && ap.vs === 1 && !ap.alt, 'KDAB VALT 2,820: the sim VS mode holds it - no sim ALT hold (v0.69: re-engaged ~every 600 ms)', `${altOn} x AP_ALT_HOLD_ON`);
  check((V['L:DO328_VNAV_SELGUARD_N'] || 0) === sg0, 'KDAB: selector 1,100 - 2,700 ft below, never crossed: no selector guard (v0.69: triggered at +337 fpm)');
  check(hi - 2820 < 50 && 2820 - lo < 50, 'KDAB: within 50 ft of 2,820 through three 350-400 fpm gusts and the selector being turned', `${lo.toFixed(0)} - ${hi.toFixed(0)} ft, max ${maxVs.toFixed(0)} fpm`);
  check(Math.abs(h - 2820) < 15 && Math.abs(vsNow) < 60, 'KDAB: settled on 2,820', `${h.toFixed(0)} ft ${vsNow.toFixed(0)} fpm`);
  check(notValt === 0 && armOn < 25, 'KDAB: FMA VALT throughout; the capture arm (selector far below) cleared within 2 s', `${notValt} ticks not VALT, arm on ${armOn} ticks`);
  snapAlt = false;
}
press('VNAV'); run(0.3); press('STBY'); run(0.5); V['L:DO328_NAVSRC_1'] = 0;
// v0.70 VALT at the selector: the sim's own capture (ALT hold on the selector) is left alone; a sim ALT hold on another target is replaced
{
  ap.alt = 0; ap.vs = 1; ap.flc = 0; V['AUTOPILOT ALTITUDE ARM'] = 0; V['AUTOPILOT ALTITUDE SLOT INDEX'] = 1; sync();
  h = 7990; vsNow = -150; V['INDICATED ALTITUDE:1'] = h; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 8000; V['L:DO328_NAVSRC_1'] = 1;
  V['L:DO328_FMS_VN_MODE'] = 1; press('VNAV'); stepS(); V['L:DO328_FMS_VN_MODE'] = 4; V['L:DO328_FMS_VN_TGT'] = 8000;
  for (let i = 0; i < 30; i++) { stepS(); }
  check(V['AUTOPILOT ALTITUDE ARM'] === 1 && V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1, 'VALT at the selector: the sim capture armed on slot 1');
  ap.vs = 0; ap.alt = 1; sync(); K.length = 0; for (let i = 0; i < 300; i++) { stepS(); }
  check(K.indexOf('AP_VS_ON') < 0 && ap.alt === 1 && Math.abs(h - 8000) < 10 && V[AP_LV.VERT] === 11, 'the sim captured the selector (ALT hold on slot 1): left alone, VALT', `${h.toFixed(0)} ft ${K.join(',')}`);
  V['AUTOPILOT ALTITUDE SLOT INDEX'] = 3; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = 8400; K.length = 0; for (let i = 0; i < 300; i++) { stepS(); }
  check(K.indexOf('AP_VS_ON') >= 0 && ap.vs === 1 && Math.abs(h - 8000) < 40, 'a sim ALT hold on another target (8,400): replaced by our law on the VS mode, still on 8,000', `${h.toFixed(0)} ft`);
}
press('VNAV'); run(0.3); press('STBY'); run(0.5); V['L:DO328_NAVSRC_1'] = 0;
// v0.70 FL350 option: the preselector goes to 35,000 ft and no higher
{ V[AP_LV.ALT_SET] = 1; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 34500; run(1);
  for (let i = 0; i < 12; i++) { V['L:DO328_FGP_K_ALT'] = (V['L:DO328_FGP_K_ALT'] || 0) + 1; run(0.5); }
  check(V['AUTOPILOT ALTITUDE LOCK VAR:1'] === 35000, 'v0.70 FL350 option: ALT knob up to 35,000 and no higher', `${V['AUTOPILOT ALTITUDE LOCK VAR:1']}`); }
// ---- 16. v0.71 FLCH / VFLCH as our law on the sim's VS mode (FLCH_LAW).  KDAB 2026-10-16 18:12:43: FLCH pushed at 470 ft (FD only, bug
// synced to 162 kt, climbing 3,160 fpm and accelerating ~1.7 kt/s), AP engaged 1 s later - the sim's FLC pitched 12.6 -> 6.7 deg (0.72 g)
// with the IAS above the bug, hunted 2,400 - 4,500 fpm and peaked at 180 kt.  Toy energy model: specific excess power P (fpm) = V/S +
// KE dIAS/dt; the sim's VS mode follows its reference with a first-order lag (2.5 s; 4 s + 0.5 s dead time for the robustness run); the
// pilot holds the V/S with the AP off; with its arm on (slot 1) the toy sim captures the selector from the VS mode.
{
  V['L:DO328_FLCH_SIM'] = 0; capOnVar = true;
  press('STBY'); run(0.5);
  Object.assign(ap, { master: 0, hdg: 0, nav: 0, apr: 0, gsArm: 0, gsAct: 0, vs: 0, alt: 0, flc: 0 }); V['AUTOPILOT ALTITUDE ARM'] = 0; sync();
  V['L:DO328_NAVSRC_1'] = 0; V['L:DO328_FMS_VALID'] = 0; V['SIM ON GROUND'] = 0; V['RADIO HEIGHT'] = 3000; V['L:DO328_VNAV_ON'] = 0;
  const E = { P: 0, ias: 160, vs: 0, h: 0, lag: 2.5, dead: 0, lagDn: 0 };   // v1.92k: lagDn > 0 - a lower reference followed with this lag
  const ke = (ias: number, hh: number): number => ias * (1 + hh / 1000 * 0.018) * 1.68781 / 32.174 * 1.68781 * 60;
  const refQ: number[] = [];
  let nzMax = 0, varJump = 0, prevVar = NaN, prevVs = NaN;
  const stepE = (): void => {
    T += 100;
    refQ.push(V['AUTOPILOT VERTICAL HOLD VAR:1'] || 0); const ref = refQ.length > E.dead * 10 ? refQ[refQ.length - 1 - E.dead * 10] : refQ[0];
    if (refQ.length > 50) { refQ.shift(); }
    if (ap.master && ap.vs) { E.vs += (ref - E.vs) * 0.1 / (E.lagDn > 0 && ref < E.vs ? E.lagDn : E.lag); }
    else if (ap.master && ap.alt) { const sl = V['AUTOPILOT ALTITUDE SLOT INDEX'] || 1; const e = V[`AUTOPILOT ALTITUDE LOCK VAR:${sl === 1 || sl === 2 ? sl : 3}`] - E.h; E.vs += (Math.max(-1500, Math.min(1500, e * 4)) - E.vs) * 0.1 / 2.5; }
    E.ias += (E.P - E.vs) / ke(E.ias, E.h) * 0.1; E.h += E.vs / 600;
    if (ap.vs && V['AUTOPILOT ALTITUDE ARM'] && (V['AUTOPILOT ALTITUDE SLOT INDEX'] || 1) === 1) {   // the toy sim's capture from VS
      const sel = V['AUTOPILOT ALTITUDE LOCK VAR:1'];
      if ((sel - E.h) * E.vs > 0 && Math.abs(sel - E.h) < Math.max(100, Math.abs(E.vs) * 0.1)) { ap.vs = 0; ap.alt = 1; V['AUTOPILOT ALTITUDE SLOT INDEX'] = 1; sync(); }
    }
    V['INDICATED ALTITUDE:1'] = E.h; V['VERTICAL SPEED'] = E.vs; V['AIRSPEED INDICATED'] = E.ias; V['AIRSPEED TRUE'] = E.ias * (1 + E.h / 1000 * 0.018);
    fly(0.1); lg.update(T);
    if (!isNaN(prevVs)) { nzMax = Math.max(nzMax, Math.abs((E.vs - prevVs) / 0.1 / 60 / 32.174)); } prevVs = E.vs;
    const vv = V['AUTOPILOT VERTICAL HOLD VAR:1'] || 0; if (!isNaN(prevVar) && ap.vs) { varJump = Math.max(varJump, Math.abs(vv - prevVar)); } prevVar = vv;
  };
  const runE = (sec: number, each?: () => void): void => { for (let i = 0; i < sec * 10; i++) { stepE(); if (each) { each(); } } };
  const resetM = (): void => { nzMax = 0; varJump = 0; prevVar = NaN; };
  // A. the KDAB take-off case
  E.P = 3163 + ke(162, 470) * 1.7; E.ias = 162.3; E.vs = 3163; E.h = 470; V['RADIO HEIGHT'] = 470;
  V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 30000; V[AP_LV.ALT_SET] = 1; V[AP_LV.IAS_SET] = 1; V['AUTOPILOT AIRSPEED HOLD VAR'] = 137;
  stepE(); K.length = 0; const iasA = E.ias; press('FLCH'); runE(0.3); resetM(); const bugA = V['AUTOPILOT AIRSPEED HOLD VAR'];
  check(V[AP_LV.VERT] === 5 && V[AP_LV.LT + 'FLCH'] === 1 && V[AP_LV.LT + 'VS'] === 0 && ap.vs === 1 && ap.flc === 0 && K.indexOf('FLIGHT_LEVEL_CHANGE_ON') < 0,
    'v0.71 FLCH: our law on the sim VS mode - FMA FLCH, FLCH bar lit (VS dark), the sim FLC never engaged', `vert ${V[AP_LV.VERT]} vs ${ap.vs} flc ${ap.flc}`);
  check(Math.abs(bugA - iasA) <= 1 && Math.abs(V['AUTOPILOT VERTICAL HOLD VAR:1'] - 3200) <= 100, 'FLCH: bug synced to the present 162 kt, V/S reference starts at the present 3,160 fpm', `${bugA} / ${V['AUTOPILOT VERTICAL HOLD VAR:1']}`);
  runE(0.7); press('AP'); let vsMin5 = 1e9, iasPk = 0;
  runE(5, () => { vsMin5 = Math.min(vsMin5, E.vs); iasPk = Math.max(iasPk, E.ias); });
  check(ap.master === 1 && ap.vs === 1 && V[AP_LV.VERT] === 5 && vsMin5 > 3163 - 150, 'KDAB: AP engaged in FLCH 1 s later - no pitch-down (V/S never drops; the sim FLC: 0.72 g, 12.6 -> 6.7 deg)', `min V/S ${vsMin5.toFixed(0)} fpm`);
  runE(34, () => { iasPk = Math.max(iasPk, E.ias); }); const ias40 = E.ias;
  runE(20); const ias60 = E.ias;
  check(iasPk - bugA < 10 && Math.abs(ias40 - bugA) < 3 && Math.abs(ias60 - bugA) < 1.5, 'KDAB: the speed settles on the bug (peak < 10 kt over; the sim FLC: 18 kt over, 7 kt fast for 30 s)', `peak ${iasPk.toFixed(1)}, 40 s ${ias40.toFixed(1)}, 60 s ${ias60.toFixed(1)} kt, V/S ${E.vs.toFixed(0)}`);
  check(nzMax < 0.15 && varJump <= 200, 'KDAB: |nz - 1| < 0.15 g throughout, V/S reference in small steps', `${nzMax.toFixed(3)} g, largest step ${varJump} fpm`);
  // B. bug 162 -> 200 (KDAB 18:13:12): accelerates at about AMAX, V/S excursion ~KE x AMAX, no overshoot, still climbing
  const vsB = E.vs; let vsMinB = 1e9, iasMaxB = 0, tB = -1; V['AUTOPILOT AIRSPEED HOLD VAR'] = 200; resetM();
  for (let i = 0; i < 900; i++) { stepE(); vsMinB = Math.min(vsMinB, E.vs); iasMaxB = Math.max(iasMaxB, E.ias); if (tB < 0 && E.ias > 198) { tB = i / 10; } }
  check(tB > 30 && tB < 75 && iasMaxB < 203 && Math.abs(E.ias - 200) < 1.5, 'bug 162 -> 200: reached in 30 - 75 s (about 1 kt/s), < 3 kt overshoot', `198 kt after ${tB} s, max ${iasMaxB.toFixed(1)}, now ${E.ias.toFixed(1)}`);
  check(vsMinB > 0 && vsB - vsMinB < 1400 && nzMax < 0.15, 'bug 162 -> 200: V/S traded moderately (short-term emphasis on V/S, FCOM), still climbing', `V/S ${vsB.toFixed(0)} -> min ${vsMinB.toFixed(0)} fpm, ${nzMax.toFixed(3)} g`);
  // C. thrust reduced below level flight in the climb: V/S to zero, not below - deceleration rather than descent (FCOM)
  const pC = E.P; E.P = -400; let vsMinC = 1e9; const iasC0 = E.ias; resetM();
  runE(40, () => { vsMinC = Math.min(vsMinC, E.vs); });
  check(vsMinC > -60 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === 0 && E.ias < iasC0 - 5 && V[AP_LV.VERT] === 5, 'thrust back in the FLCH climb: V/S goes to 0 and no lower, the speed decays, FLCH stays (FCOM)', `min V/S ${vsMinC.toFixed(0)}, IAS ${iasC0.toFixed(0)} -> ${E.ias.toFixed(0)}`);
  E.P = pC; runE(90); check(Math.abs(E.ias - 200) < 2 && E.vs > 500, 'thrust restored: back to 200 kt and climbing', `${E.ias.toFixed(1)} kt ${E.vs.toFixed(0)} fpm`);
  // D. the capture: ASEL armed white, the sim's arm on slot 1 (VS mode: no early capture), captured at the selector -> ASEL -> ALT
  check(V[AP_LV.VERT_ARM] === 1 && !V['AUTOPILOT ALTITUDE ARM'] && V[AP_LV.VERT] === 5, 'v0.71b FLCH climb far from the selector: ASEL white, the sim capture NOT armed (the sim captured at once when armed far - 10-16 second flight)');
  const selD = Math.round((E.h + 3000) / 100) * 100; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = selD;
  let capH = NaN; for (let i = 0; i < 9000 && isNaN(capH); i++) { stepE(); if (ap.alt && !ap.vs) { capH = E.h; } }
  K.length = 0; runE(0.5);
  check(!isNaN(capH) && selD - capH < 1600 && V[AP_LV.VERT] === 4 && K.indexOf('AP_VS_VAR_SET_ENGLISH') < 0 && K.indexOf('AP_VS_ON') < 0, 'armed inside the capture lead, the sim captured the selector: ASEL green, our law stopped', `${selD}: at ${capH.toFixed(0)} ft, vert ${V[AP_LV.VERT]}`);
  runE(90); check(V[AP_LV.VERT] === 3 && Math.abs(E.h - selD) < 25, 'settled: ALT', `${E.h.toFixed(0)} ft`);
  // v0.71b KDAB 2026-10-16 second flight ('goes right for ASEL ... even when the target altitude is 30000 ft above me'): FLCH pushed in a
  // VS climb with the sim's arm on (VS keeps it), selector 30,000 ft above; the toy sim captures whenever its reference moves while armed
  { V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 35000; E.h = 5000; E.vs = 2000; E.ias = 200; E.P = 4000; ap.alt = 0; ap.vs = 0; sync(); V['AUTOPILOT AIRSPEED HOLD VAR'] = 200;
    press('STBY'); runE(0.3); press('VS'); runE(3);
    const armedVs = V['AUTOPILOT ALTITUDE ARM'] === 1;
    K.length = 0; press('FLCH'); let asel = 0, minV = 9; runE(30, () => { if (V[AP_LV.VERT] === 4) { asel++; } minV = Math.min(minV, ap.vs); });
    check(armedVs && asel === 0 && minV === 1 && V[AP_LV.VERT] === 5 && !V['AUTOPILOT ALTITUDE ARM'],
      'v0.71b FLCH from a VS climb with the arm on, selector 30,000 ft above: the arm cleared first, no ASEL, FLCH flies on', `armed in VS ${armedVs}, ${asel} ticks ASEL, vert ${V[AP_LV.VERT]}`);
    // a capture far from the selector right after the push anyway (an arm the sim kept): undone, FLCH again
    const r0 = V['L:DO328_FLC_REENG_N'] || 0; press('STBY'); runE(0.3); press('FLCH'); runE(0.5); ap.vs = 0; ap.alt = 1; sync(); runE(2);
    check(ap.vs === 1 && V[AP_LV.VERT] === 5 && (V['L:DO328_FLC_REENG_N'] || 0) === r0 + 1, 'v0.71b a sim capture 30,000 ft from the selector within 4 s of the push: undone, our FLCH again', `vs ${ap.vs} alt ${ap.alt} vert ${V[AP_LV.VERT]}`);
    press('STBY'); runE(0.3); ap.vs = 0; ap.alt = 0; sync(); }
  // E. FLCH from VS in the descent (KDAB 19:09:41, FL334, -800 fpm, 202 kt: the sim FLC went to -2,700 fpm in 7 s, 0.81 g); idle P -2,200
  E.h = 33436; E.vs = -800; E.ias = 202; E.P = -2200; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 10000; V['AUTOPILOT VERTICAL HOLD VAR:1'] = -800;
  ap.alt = 0; ap.vs = 0; sync(); press('STBY'); runE(0.3); press('VS'); runE(2); check(V[AP_LV.VERT] === 2 && Math.abs(E.vs + 800) < 60, 'descent: VS -800', `${E.vs.toFixed(0)}`);
  let vsMinE = 1e9, iasDev = 0; press('FLCH'); stepE(); resetM(); const bugE = V['AUTOPILOT AIRSPEED HOLD VAR'];
  runE(60, () => { vsMinE = Math.min(vsMinE, E.vs); iasDev = Math.max(iasDev, Math.abs(E.ias - bugE)); });
  check(V[AP_LV.VERT] === 5 && vsMinE > -3100 && nzMax < 0.15 && iasDev < 6 && Math.abs(E.ias - bugE) < 1.5 && Math.abs(E.vs + 2200) < 150,
    `KDAB FL334: FLCH from VS -800 - eases to the idle descent (no dive), holds the bug (${bugE} kt)`, `min V/S ${vsMinE.toFixed(0)}, ${nzMax.toFixed(3)} g, max dev ${iasDev.toFixed(1)} kt, now ${E.ias.toFixed(1)} kt ${E.vs.toFixed(0)} fpm`);
  // F. the buttons with our FLCH engaged
  K.length = 0; V['L:DO328_FGP_K_PITCH'] = (V['L:DO328_FGP_K_PITCH'] || 0) + 2; runE(0.5);
  check(V[AP_LV.VERT] === 5 && K.indexOf('AP_VS_VAR_INC') < 0 && K.indexOf('AP_VS_VAR_DEC') < 0 && !K.some(k => k.indexOf('PITCH_REF') >= 0), 'pitch wheel: no effect in FLCH (FCOM)');
  press('VS'); runE(0.5);
  check(V[AP_LV.VERT] === 2 && V[AP_LV.LT + 'VS'] === 1 && V[AP_LV.LT + 'FLCH'] === 0 && ap.vs === 1 && Math.abs(V['AUTOPILOT VERTICAL HOLD VAR:1'] - E.vs) < 120, 'VS replaces our FLCH: VS at the present V/S', `${V['AUTOPILOT VERTICAL HOLD VAR:1']} / ${E.vs.toFixed(0)}`);
  K.length = 0; runE(5); check(K.indexOf('AP_VS_VAR_SET_ENGLISH') < 0, 'in VS our law no longer moves the reference');
  press('FLCH'); runE(0.5); press('FLCH'); runE(0.5);
  check(V[AP_LV.VERT] === 1 && ap.vs === 0 && ap.flc === 0, 'FLCH twice: PIT, the sim VS mode off');
  press('FLCH'); runE(0.5); check(V[AP_LV.VERT] === 5 && ap.vs === 1, 'FLCH from PIT: FLCH (VS mode engaged)');
  press('ALTSEL'); runE(0.5); check(V[AP_LV.VERT] === 3 && ap.alt === 1 && ap.vs === 0, 'ALT from our FLCH: ALT hold');
  press('FLCH'); runE(0.5); press('STBY'); runE(0.5); check(V[AP_LV.VERT] === 1 && ap.vs === 0, 'STBY from our FLCH: PIT');
  press('FLCH'); runE(0.5); K.length = 0; lg.requestToga(); runE(3);
  check(V[AP_LV.VERT] === 8 && ap.vs === 0 && K.indexOf('AP_VS_VAR_SET_ENGLISH') < 0 && K.indexOf('AP_VS_ON') < 0, 'GA from our FLCH: GA, the VS mode off and left off');
  press('STBY'); runE(0.5); if (!ap.master) { press('AP'); runE(0.5); }
  // G. TCS in FLCH: the servos released while held; at the release the bug = the present IAS and the law restarts at the present V/S
  press('FLCH'); runE(10); V['L:DO328_YK_TCS_L'] = 1; runE(0.3); const apHeld = ap.master;
  for (let i = 0; i < 50; i++) { E.vs += (-1200 - E.vs) * 0.05; stepE(); }   // the pilot steepens the descent with TCS held
  V['L:DO328_YK_TCS_L'] = 0; runE(0.2); const iasRel = Math.round(E.ias);
  runE(1);
  check(apHeld === 0 && ap.master === 1 && V[AP_LV.VERT] === 5 && Math.abs(V['AUTOPILOT AIRSPEED HOLD VAR'] - iasRel) <= 1 && Math.abs(V['AUTOPILOT VERTICAL HOLD VAR:1'] - E.vs) < 250,
    'TCS in FLCH: AP servos off while held; at the release the bug = the present IAS, the reference starts at the present V/S (FCOM)', `bug ${V['AUTOPILOT AIRSPEED HOLD VAR']} / ${iasRel}, ref ${V['AUTOPILOT VERTICAL HOLD VAR:1']} / ${E.vs.toFixed(0)}`);
  // H. the selector moved to the other side in the FLCH climb: the reference slews to 0 (no step) - FLCH never flies away from it
  E.h = 8000; E.vs = 2200; E.ias = 200; E.P = 2200; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 15000; V['AUTOPILOT AIRSPEED HOLD VAR'] = 200;
  press('STBY'); runE(0.3); press('FLCH'); runE(20); resetM();
  V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 6000; let maxDrop = 0, pv = V['AUTOPILOT VERTICAL HOLD VAR:1'], vsMinH = 1e9;
  runE(20, () => { const v = V['AUTOPILOT VERTICAL HOLD VAR:1']; maxDrop = Math.max(maxDrop, pv - v); pv = v; vsMinH = Math.min(vsMinH, E.vs); });
  // (v1.92k: the overdrive moves the reference up to twice the command's rate while the V/S lags - 200 fpm steps at the 250 ms send interval)
  check(V[AP_LV.VERT] === 5 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === 0 && maxDrop <= 200 && vsMinH > -60 && nzMax < 0.15, 'selector set below in the FLCH climb: levels off smoothly (no step), does not descend',
    `ref ${V['AUTOPILOT VERTICAL HOLD VAR:1']}, largest step ${maxDrop}, min V/S ${vsMinH.toFixed(0)}, ${nzMax.toFixed(3)} g`);
  // robustness: a slower sim VS mode (4 s lag + 0.5 s dead time) - the KDAB take-off case again
  press('STBY'); runE(0.5); ap.master = 0; sync(); E.lag = 4; E.dead = 0.5;
  E.P = 3163 + ke(162, 470) * 1.7; E.ias = 162.3; E.vs = 3163; E.h = 470; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 16000; V['AUTOPILOT AIRSPEED HOLD VAR'] = 137;
  stepE(); press('FLCH'); stepE(); resetM(); const bugR = V['AUTOPILOT AIRSPEED HOLD VAR']; runE(1); press('AP'); let iasPkR = 0, iasMinR = 1e9;
  runE(25, () => { iasPkR = Math.max(iasPkR, E.ias); }); runE(55, () => { iasMinR = Math.min(iasMinR, E.ias); });
  check(iasPkR - bugR < 13 && iasMinR > bugR - 3.5 && Math.abs(E.ias - bugR) < 1.5 && nzMax < 0.15, 'slower sim VS mode (4 s lag + 0.5 s dead time): still settles without hunting', `peak ${iasPkR.toFixed(1)}, min after ${iasMinR.toFixed(1)}, now ${E.ias.toFixed(1)} kt, ${nzMax.toFixed(3)} g`);
  E.lag = 2.5; E.dead = 0; refQ.length = 0;
  // v1.92k s5 (2026-11-18, FLCH at lift-off with take-off power: 12 kt over the bug, then 8 kt under it as the command came back down):
  // the sim's VS mode as fitted to the s5 recording - a higher reference in 0.3 s, a lower one with a 6 s lag, 0.9 s dead time.  The
  // overdrive (FLCH_LAW OV: a lower reference sent further down) against the law alone (L:DO328_FLCH_OV_OFF = 1).
  const s5 = (ovOff: number): number[] => {
    press('STBY'); runE(0.5); ap.master = 0; sync(); E.lag = 0.3; E.lagDn = 6; E.dead = 0.9; refQ.length = 0; V['L:DO328_FLCH_OV_OFF'] = ovOff;
    E.P = 5200; E.ias = 154.5; E.vs = 3457; E.h = 500; V['RADIO HEIGHT'] = 500; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 16000; V['AUTOPILOT AIRSPEED HOLD VAR'] = 137;
    stepE(); press('FLCH'); stepE(); const bug = V['AUTOPILOT AIRSPEED HOLD VAR']; runE(1.3); press('AP'); resetM();
    let pk = 0, mn = 1e9;
    runE(10, () => { pk = Math.max(pk, E.ias); }); E.P = 4300;                // climb power 11 s after the push (s5: ~10 s)
    runE(15, () => { pk = Math.max(pk, E.ias); }); runE(45, () => { mn = Math.min(mn, E.ias); });
    return [bug, pk - bug, mn - bug, E.ias - bug, nzMax];
  };
  const s5off = s5(1), s5on = s5(0);
  check(s5on[2] > -6 && s5on[2] > s5off[2] + 2.5 && Math.abs(s5on[3]) < 1.5 && s5on[1] < 14 && s5on[4] < 0.3,
    'v1.92k s5 take-off case on the fitted sim VS mode (up 0.3 s, down 6 s, 0.9 s dead): the overdrive cuts the undershoot after the peak, settles',
    `bug ${s5on[0]}: peak +${s5on[1].toFixed(1)} / +${s5off[1].toFixed(1)}, then ${s5on[2].toFixed(1)} / ${s5off[2].toFixed(1)} kt (overdrive / law alone), end ${s5on[3].toFixed(1)}, ${s5on[4].toFixed(3)} / ${s5off[4].toFixed(3)} g`);
  press('STBY'); runE(0.5); E.lag = 2.5; E.lagDn = 0; E.dead = 0; refQ.length = 0; V['L:DO328_FLCH_OV_OFF'] = 0;
  // I. VFLCH on our law: VNAV descending to the selector 6,000 at the FMS speed 250; then VPTH - all on the VS mode, no mode change
  press('STBY'); runE(0.5); if (!ap.master) { press('AP'); runE(0.5); }
  E.h = 12000; E.vs = 0; E.ias = 250; E.P = 0; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 6000; V['AUTOPILOT AIRSPEED HOLD VAR'] = 210;
  V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_VN_AVAIL'] = 1; V['L:DO328_FMS_VN_MODE'] = 1; V['L:DO328_FMS_VN_ARM'] = 0; press('VNAV'); runE(0.5);
  E.P = 0; V['L:DO328_FMS_VN_MODE'] = 2; V['L:DO328_FMS_VN_TGT'] = 6000; V['L:DO328_FMS_SPD'] = 250; K.length = 0; resetM(); let iasDevI = 0, vsMinI = 1e9;
  runE(60, () => { E.P = Math.max(-2600, E.P - 2600 / 60); iasDevI = Math.max(iasDevI, Math.abs(E.ias - 250)); vsMinI = Math.min(vsMinI, E.vs); });   // thrust to idle over 6 s
  check(V['L:DO328_VNAV_ON'] === 1 && ap.vs === 1 && ap.flc === 0 && K.indexOf('FLIGHT_LEVEL_CHANGE_ON') < 0 && V[AP_LV.VERT] === 9 && V['AUTOPILOT AIRSPEED HOLD VAR'] === 250,
    'v0.71 VFLCH: our law on the sim VS mode at the FMS speed - FMA VFLCH, the sim FLC never engaged', `vert ${V[AP_LV.VERT]} spd ${V['AUTOPILOT AIRSPEED HOLD VAR']}`);
  check(iasDevI < 12 && vsMinI > -4000 && Math.abs(E.ias - 250) < 2 && Math.abs(E.vs + 2600) < 150 && nzMax < 0.15, 'VFLCH: level -> idle (thrust back over 6 s): into the descent at <= 0.13 g, the V/S overshoot bounded, back on 250 kt',
    `max dev ${iasDevI.toFixed(1)} kt, min V/S ${vsMinI.toFixed(0)}, now ${E.ias.toFixed(1)} kt ${E.vs.toFixed(0)} fpm, ${nzMax.toFixed(3)} g`);
  check(!V['AUTOPILOT ALTITUDE ARM'], 'v0.71b VFLCH to the selector, far from it: the sim capture not armed (armed inside the lead)');
  V['L:DO328_FMS_VN_MODE'] = 5; V['L:DO328_FMS_VN_VS'] = -1800; K.length = 0; runE(3);
  check(V[AP_LV.VERT] === 12 && ap.vs === 1 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === -1800 && K.indexOf('AP_VS_OFF') < 0 && K.indexOf('AP_VS_ON') < 0, 'VFLCH -> VPTH: the reference goes to the path V/S, the VS mode carries on');
  // v0.71b (KDAB 10-16 19:36:36: VPTH captured 1,135 ft early as its reference stepped -1,100 -> -1,700): the arm left on far from the
  // selector is cleared, path V/S steps capture nothing
  { V['AUTOPILOT ALTITUDE ARM'] = 1; let early = false;
    runE(1.5, () => { if (ap.alt && !ap.vs) { early = true; } }); V['L:DO328_FMS_VN_VS'] = -1500; runE(2, () => { if (ap.alt && !ap.vs) { early = true; } });
    V['L:DO328_FMS_VN_VS'] = -1900; runE(2, () => { if (ap.alt && !ap.vs) { early = true; } });
    check(!early && !V['AUTOPILOT ALTITUDE ARM'] && ap.vs === 1 && V['AUTOPILOT VERTICAL HOLD VAR:1'] === -1900, 'v0.71b VPTH far from the selector: a left-over arm is cleared, path V/S steps do not capture early', `h ${E.h.toFixed(0)}`); }
  V['L:DO328_FMS_VN_MODE'] = 2; let capI = NaN; for (let i = 0; i < 6000 && isNaN(capI); i++) { stepE(); if (ap.alt && !ap.vs) { capI = E.h; } }
  runE(0.5); check(!isNaN(capI) && V[AP_LV.VERT] === 10, 'VFLCH: the sim captures the selector from the VS mode -> VASL (VALT at the target)', `at ${capI.toFixed(0)} ft vert ${V[AP_LV.VERT]}`);
  runE(30); check(V[AP_LV.VERT] === 11 && Math.abs(E.h - 6000) < 25, 'VALT at 6,000');
  press('VNAV'); runE(0.3); press('STBY'); runE(0.5);
  // J. LOC captured from VFLCH (APP armed over LNAV): VNAV ends, our FLCH carries on at the pilot's bug (FMA FLCH)
  V['AIRSPEED TRUE'] = 180; V['L:DO328_FMS_VALID'] = 1; V['L:DO328_NAVSRC_1'] = 1; V['L:DO328_FMS_HDG_LEG'] = 0; V['L:DO328_FMS_DIR_LEG'] = 0;
  V['NAV ACTIVE FREQUENCY:1'] = 110.3; V['NAV HAS NAV:1'] = 1; V['NAV HAS LOCALIZER:1'] = 1; V['NAV OBS:1'] = 90; fullScale = 2.5;
  pos.x = -25; pos.y = 0.6; hdg = 110; V['AUTOPILOT HEADING LOCK DIR:1'] = 110;
  E.h = 5000; E.vs = -1000; E.ias = 210; E.P = -1500; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = 2000; V['AUTOPILOT AIRSPEED HOLD VAR'] = 180; V[AP_LV.IAS_SET] = 1;
  press('HDG'); runE(0.5); press('NAV'); for (let i = 0; i < 1200 && V[AP_LV.LAT] !== 5; i++) { stepE(); }
  V['L:DO328_FMS_VN_MODE'] = 1; press('VNAV'); runE(0.3); V['L:DO328_FMS_VN_MODE'] = 2; V['L:DO328_FMS_VN_TGT'] = 2000; V['L:DO328_FMS_SPD'] = 210; runE(3);
  const vfl = V[AP_LV.VERT] === 9 && ap.vs === 1;
  pos.y = 1.2; press('APP'); runE(0.5); pos.y = 0.05; runE(4); K.length = 0; runE(10);
  check(vfl && V[AP_LV.LAT] === 4 && !V['L:DO328_VNAV_ON'] && V[AP_LV.VERT] === 5 && ap.vs === 1 && V['AUTOPILOT AIRSPEED HOLD VAR'] === 180 && K.indexOf('AP_VS_VAR_SET_ENGLISH') >= 0,
    'LOC captured from VFLCH: VNAV off, FMA FLCH - our law carries on at the pilot bug (180)', `vfl ${vfl} lat ${V[AP_LV.LAT]} vert ${V[AP_LV.VERT]} spd ${V['AUTOPILOT AIRSPEED HOLD VAR']}`);
  press('STBY'); runE(0.5); Object.assign(ap, { apr: 0, gsArm: 0, vs: 0, alt: 0 }); sync();
  V['L:DO328_FMS_VALID'] = 0; V['L:DO328_NAVSRC_1'] = 0; V['NAV HAS LOCALIZER:1'] = 0; V['AIRSPEED TRUE'] = 0;
}
console.log(log.join('\n')); console.log(fails ? `${fails} FAILED` : 'all passed');
