// v1.75 back course (BC), BANK (HDG only) and YD / AP engage limit bench: the real ApLogic + IlsLaw on a toy sim (the bank hold fitted
// in shared/BankLead.ts: wn 0.45, zeta 0.6) flying a localizer from its back side.
//   geometry  course frame: u along the FRONT course (+ = the front course's direction), v + = right of it; localizer antenna at u = 0.
//             The back course is flown from u > 0 towards the antenna (track = front course + 180); its threshold at u = -1,000 ft.
//   signals   NAV RADIAL ERROR = -asin(v / d) on both sides (msfs-sdk: front xtk = d sin(-re) APNavDirector, back xtk = d sin(+re)
//             APBackCourseDirector, + = right of the flown track), or (variant 'unfolded') the bearing from the antenna less the
//             front course reciprocal, which reads near +-180 on the back side - the same sine either way.  NAV CDI = -asin(v / d) / 2.5
//             x 127: position only, so it reverse-senses on the back course as a real receiver does.  A glideslope signal is present
//             throughout (BC must never arm or capture it).
// Run (from gauges/): esbuild --bundle --platform=node test/bc_bench.ts --outfile=<tmp>/bc_bench.js && node <tmp>/bc_bench.js
import { ApLogic, AP_LV } from '../ts/src/systems/ApLogic';
import { ILS_LV } from '../ts/src/systems/IlsLaw';

let T = 1_000_000; (Date as any).now = () => T;
let V: Record<string, any> = {};
let K: [string, number][] = [];
const ap = { vs: 0, alt: 0, flc: 0, pitch: 0, nav: 0, apr: 0, master: 0 };
const BANK_HOLD = 1 << 23, ALT_ARM = 1 << 5, PITCH = 1 << 8;
const sync = (): void => {
  V['AUTOPILOT VERTICAL HOLD'] = ap.vs; V['AUTOPILOT ALTITUDE LOCK'] = ap.alt; V['AUTOPILOT FLIGHT LEVEL CHANGE'] = ap.flc;
  V['AUTOPILOT NAV1 LOCK'] = ap.nav; V['AUTOPILOT APPROACH HOLD'] = ap.apr; V['AUTOPILOT MASTER'] = ap.master; V['AUTOPILOT PITCH HOLD'] = ap.pitch;
};
const keyEv = (k: string, v: number): void => {
  K.push([k, v]);
  switch (k) {
    case 'AP_VS_ON': ap.vs = 1; ap.alt = 0; ap.flc = 0; ap.pitch = 0; break;
    case 'AP_VS_OFF': ap.vs = 0; break;
    case 'AP_VS_VAR_SET_ENGLISH': V['AUTOPILOT VERTICAL HOLD VAR:1'] = v; break;
    case 'AP_ALT_HOLD_ON': ap.alt = 1; ap.vs = 0; ap.flc = 0; ap.pitch = 0; break;
    case 'AP_ALT_HOLD_OFF': ap.alt = 0; break;
    case 'FLIGHT_LEVEL_CHANGE_ON': ap.flc = 1; ap.vs = 0; ap.alt = 0; break;
    case 'FLIGHT_LEVEL_CHANGE_OFF': ap.flc = 0; break;
    case 'AP_NAV1_HOLD_ON': ap.nav = 1; break; case 'AP_NAV1_HOLD_OFF': ap.nav = 0; break;
    case 'AP_APR_HOLD_ON': ap.apr = 1; break; case 'AP_APR_HOLD_OFF': ap.apr = 0; break;
    case 'AUTOPILOT_ON': ap.master = 1; break; case 'AUTOPILOT_OFF': ap.master = 0; break;
    case 'YAW_DAMPER_ON': V['AUTOPILOT YAW DAMPER'] = 1; break; case 'YAW_DAMPER_OFF': V['AUTOPILOT YAW DAMPER'] = 0; break;
    case 'TOGGLE_FLIGHT_DIRECTOR': V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] = V['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1'] ? 0 : 1; break;
    case 'HEADING_BUG_SET': V['AUTOPILOT HEADING LOCK DIR:1'] = v; break;
    case 'ALTITUDE_SLOT_INDEX_SET': V['AUTOPILOT ALTITUDE SLOT INDEX'] = v; break;
    case 'AP_SPD_VAR_SET': V['AUTOPILOT AIRSPEED HOLD VAR'] = v; break;
    case 'AP_MAX_BANK_SET': V['AUTOPILOT MAX BANK ID'] = v; break;
  }
  sync();
};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string, u?: string) => { if (u === 'latlonalt') { return n in V ? V[n] : null; } return n in V ? V[n] : 0; },
  SetSimVarValue: (n: string, _u: string, v: number) => { if (n.indexOf('K:') === 0) { keyEv(n.substring(2), v); } else { V[n] = v; } return Promise.resolve(); },
};
(globalThis as any).Coherent = { call: (...a: (string | number)[]) => {
  if (a[0] === 'apSetAutopilotMode' && a[1] === BANK_HOLD) { V['AUTOPILOT BANK HOLD'] = a[2] ? 1 : 0; }
  if (a[0] === 'apSetAutopilotMode' && a[1] === ALT_ARM) { V['AUTOPILOT ALTITUDE ARM'] = a[2] ? 1 : 0; }
  if (a[0] === 'apSetAutopilotMode' && a[1] === PITCH && a[2]) { ap.pitch = 1; ap.vs = 0; ap.alt = 0; ap.flc = 0; sync(); }
  if (a[0] === 'AP_VS_VAR_SET_ENGLISH') { V['AUTOPILOT VERTICAL HOLD VAR:1'] = a[2]; }
  return Promise.resolve();
} };
(globalThis as any).RegisterViewListener = (_n: string, cb?: () => void) => { if (cb) { cb(); } return {}; };

const D2R = Math.PI / 180, FS = 2.5, FIELD = 600, LAT0 = 30.20, LON0 = -91.99, RFT = 20902231;
const w180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
const acf = { u: 60000, v: 4000, psi: 300, bank: 0, bankRate: 0, tas: 160, crs: 90, windFrom: 0, windKt: 0, sig: true, h: 2000, unfolded: false, freq: 109.9 };
const ll = (u: number, v: number): { lat: number; long: number } => {
  const c = acf.crs * D2R, e = u * Math.sin(c) + v * Math.cos(c), n = u * Math.cos(c) - v * Math.sin(c);
  return { lat: LAT0 + n / RFT / D2R, long: LON0 + e / (RFT * Math.cos(LAT0 * D2R)) / D2R };
};
function physics(dt: number): void {
  const bh = V['AUTOPILOT BANK HOLD'] ? (V['AUTOPILOT BANK HOLD REF'] || 0) : 0;
  const n = 10, hh = dt / n;
  for (let k = 0; k < n; k++) { const acc = 0.45 * 0.45 * (bh - acf.bank) - 2 * 0.6 * 0.45 * acf.bankRate; acf.bankRate += acc * hh; acf.bank += acf.bankRate * hh; }
  acf.psi = (acf.psi - 9.80665 * Math.tan(acf.bank * D2R) / (acf.tas * 0.514444) / D2R * dt + 360) % 360;
  const ha = (acf.psi - acf.crs) * D2R, wa = (acf.windFrom + 180 - acf.crs) * D2R;
  const vu = acf.tas * Math.cos(ha) + acf.windKt * Math.cos(wa), vv = acf.tas * Math.sin(ha) + acf.windKt * Math.sin(wa);
  acf.u += vu * 1.68781 * dt; acf.v += vv * 1.68781 * dt;
  const gsKt = Math.hypot(vu, vv), trk = (acf.crs + Math.atan2(vv, vu) / D2R + 360) % 360;
  const d = Math.hypot(acf.u, acf.v), off = Math.asin(acf.v / d) / D2R;      // + = right of the front course line, either side
  const re = acf.unfolded ? w180(Math.atan2(acf.v, acf.u) / D2R - 180) : -off;
  const p = ll(acf.u, acf.v), lo = ll(0, 0), g = ll(-9000, 0);
  Object.assign(V, {
    'PLANE LATITUDE': p.lat, 'PLANE LONGITUDE': p.long, 'NAV VOR LATLONALT:1': { lat: lo.lat, long: lo.long, alt: FIELD }, 'NAV GS LATLONALT:1': { lat: g.lat, long: g.long, alt: FIELD },
    'NAV HAS NAV:1': acf.sig ? 1 : 0, 'NAV HAS LOCALIZER:1': acf.sig ? 1 : 0, 'NAV RADIAL ERROR:1': acf.sig ? re : 0,
    'NAV CDI:1': acf.sig ? Math.max(-127, Math.min(127, -off / FS * 127)) : 0, 'NAV LOCALIZER:1': acf.crs, 'NAV OBS:1': acf.crs,
    'NAV HAS GLIDE SLOPE:1': 1, 'NAV GLIDE SLOPE ERROR:1': 0.05, 'NAV RAW GLIDE SLOPE:1': 3, 'NAV GSI:1': 10, 'NAV ACTIVE FREQUENCY:1': acf.freq,
    'GPS GROUND MAGNETIC TRACK': trk, 'GPS GROUND TRUE TRACK': trk, 'PLANE HEADING DEGREES MAGNETIC': acf.psi, 'GPS GROUND SPEED': gsKt, 'GROUND VELOCITY': gsKt,
    'AIRSPEED TRUE': acf.tas, 'AIRSPEED INDICATED': acf.tas - 10, 'VERTICAL SPEED': 0, 'RADIO HEIGHT': acf.h, 'INDICATED ALTITUDE:1': acf.h + FIELD,
    'PLANE ALTITUDE': acf.h + FIELD, 'PLANE BANK DEGREES': acf.bank, 'PLANE PITCH DEGREES': 2,
  });
}
let lg = new ApLogic();
const tick = (dt = 0.1): void => { T += dt * 1000; physics(dt); lg.update(T); };
const run = (s: number, each?: (ts: number) => void): void => { const t0 = T; for (let i = 0; i < s * 10; i++) { tick(); if (each) { each((T - t0) / 1000); } } };
const press = (id: string): void => { V[`L:DO328_FGP_N_${id}`] = (V[`L:DO328_FGP_N_${id}`] || 0) + 1; tick(); tick(); };
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const dotsBc = (): number => -(V['NAV CDI:1'] as number) / 127 * 2.5;  // BC fly-to sense: + = the course is to the right of the BC track
const xBc = (): number => -acf.v;                                        // ft right of the back course track

interface Set { u: number; v: number; psi: number; tas?: number; windFrom?: number; windKt?: number; unfolded?: boolean; bank?: number }
/** fresh logic: airborne, AP + HDG on the bug at the present heading, ALT hold */
function setup(o: Set): void {
  V = {}; K = []; Object.assign(ap, { vs: 0, alt: 0, flc: 0, pitch: 0, nav: 0, apr: 0, master: 0 });
  Object.assign(acf, { u: o.u, v: o.v, psi: o.psi, tas: o.tas ?? 160, windFrom: o.windFrom ?? 0, windKt: o.windKt ?? 0, unfolded: !!o.unfolded,
    bank: o.bank ?? 0, bankRate: 0, sig: true, h: 2000, freq: 109.9 });
  Object.assign(V, { 'ELECTRICAL BUS VOLTAGE:8': 28, 'ELECTRICAL BUS VOLTAGE:10': 28, 'AUTOPILOT HEADING LOCK DIR:1': Math.round(o.psi),
    'L:DO328_AP_ALT_SET': 1, 'AUTOPILOT ALTITUDE LOCK VAR:1': 2600 + FIELD, 'L:DO328_NAVSRC_1': 0 });
  for (const k of ['L:DO328_AHRS_VALID_1', 'L:DO328_AHRS_VALID_2', 'L:DO328_ADC_VALID_1', 'L:DO328_ADC_VALID_2']) { V[k] = 1; }
  lg = new ApLogic(); sync(); physics(0.1);
  for (let i = 0; i < 5; i++) { tick(); }
  press('AP'); press('HDG'); press('ALTSEL');
}
interface Res { capT: number; capDots: number; maxBank: number; over: number; settledFt: number; endFt: number; gsSeen: boolean; vert: number; flash: boolean }
function fly(maxS: number): Res {
  const r: Res = { capT: -1, capDots: 0, maxBank: 0, over: 0, settledFt: 0, endFt: 0, gsSeen: false, vert: 0, flash: false };
  let side = 0;
  run(maxS, ts => {
    if (r.capT < 0 && V[AP_LV.LAT] === 8) { r.capT = ts; r.capDots = dotsBc(); side = Math.sign(xBc()); }
    if (r.capT >= 0 && ts - r.capT < 4.5 && V[AP_LV.LAT_FL] === 1) { r.flash = true; }
    if (r.capT >= 0) { r.maxBank = Math.max(r.maxBank, Math.abs(acf.bank)); if (Math.sign(xBc()) === -side) { r.over = Math.max(r.over, Math.abs(xBc())); } }
    if (r.capT >= 0 && ts - r.capT > 45) { r.settledFt = Math.max(r.settledFt, Math.abs(xBc())); }
    if ((V[AP_LV.VERT_ARM] & 2) || V[AP_LV.VERT] === 6) { r.gsSeen = true; }
  });
  r.endFt = Math.abs(xBc()); r.vert = V[AP_LV.VERT]; return r;
}
const f = (v: number, n = 0): string => v.toFixed(n);

// ===================================================================================== 1. intercepts (front course 090, BC 270)
console.log('---- BC intercepts: capture point (dots, fly-to), overshoot / settled cross-track (ft), max bank');
const CASES: [string, Set, number][] = [
  ['30 deg from the left of the BC track, 160 kt, 10 NM', { u: 60000, v: 4000, psi: 300 }, 300],
  ['30 deg from the right, 160 kt', { u: 60000, v: -4000, psi: 240 }, 300],
  ['45 deg from the left, 180 kt, 8 NM', { u: 48000, v: 5000, psi: 315, tas: 180 }, 300],
  ['45 deg, 180 kt, 20 kt crosswind from the north', { u: 48000, v: 5000, psi: 315, tas: 180, windFrom: 0, windKt: 20 }, 300],
  ['85 deg from 2 NM off, 160 kt', { u: 50000, v: 12000, psi: 355 }, 300],
  ['30 deg from the left, radial error read unfolded (near +-180)', { u: 60000, v: 4000, psi: 300, unfolded: true }, 300],
  ['30 deg, close in: 3 NM from the antenna', { u: 18000, v: 2500, psi: 300, tas: 140 }, 200],
];
for (const [name, o, s] of CASES) {
  setup(o); press('BC');
  const armOk = V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 8 && V[AP_LV.LT + 'BC'] === 1 && V[AP_LV.LT + 'NAV'] === 0 && V[AP_LV.LT + 'APP'] === 0;
  const r = fly(s);
  console.log(`     ${name}: capture ${r.capT >= 0 ? f(r.capT) + ' s at ' + r.capDots.toFixed(2) + ' dot' : 'NONE'}, overshoot ${f(r.over)} ft, settled ${f(r.settledFt)} ft, end ${f(r.endFt)} ft, max bank ${f(r.maxBank, 1)}`);
  check(armOk, name + ': BC white + HDG green, BC bar lit');
  check(r.capT >= 0 && V[AP_LV.LAT] === 8 && V[AP_LV.LAT_ARM] === 0 && r.flash, name + ': captured, FMA BC green (flash), nothing armed');
  check(r.over <= 300 && r.settledFt <= 100 && r.endFt <= 30, name + ': onto the back course (overshoot <= 300 ft, within 100 ft after 45 s, 30 ft at the end)');
  check(r.maxBank <= 26.5, name + ': bank within 25 deg (+ the toy bank hold overshoot)');
  check(!r.gsSeen && r.vert === 3, name + ': glideslope never armed / captured (ALT stays)');
}

// ===================================================================================== 2. mode logic
console.log('---- BC mode logic');
setup({ u: 60000, v: 4000, psi: 300 }); V['L:DO328_NAVSRC_1'] = 1; press('BC');
check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'BC'] === 0, 'FMS the coupled source: BC has no effect');
V['L:DO328_NAVSRC_1'] = 0; acf.freq = 113.9; acf.sig = false; tick(); press('BC');
check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'BC'] === 0, 'a VOR frequency tuned (no localizer): BC has no effect');
acf.freq = 109.9; acf.sig = true; tick(); press('BC');
check(V[AP_LV.LAT_ARM] === 8, 'localizer tuned: BC armed');
press('BC'); check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LAT] === 2 && V[AP_LV.LT + 'BC'] === 0, 'BC again while armed: cancelled, HDG stays');
press('BC'); press('NAV'); check(V[AP_LV.LAT_ARM] === 4 && V[AP_LV.LT + 'BC'] === 0 && V[AP_LV.LT + 'NAV'] === 1, 'NAV over BC: BC cancelled, LOC armed (NAV)');
press('BC'); check(V[AP_LV.LAT_ARM] === 8 && V[AP_LV.LT + 'NAV'] === 0 && V[AP_LV.LT + 'BC'] === 1, 'BC over NAV: NAV cancelled, BC armed');
press('APP'); check(V[AP_LV.LAT_ARM] === 4 && (V[AP_LV.VERT_ARM] & 2) === 2 && V[AP_LV.LT + 'APP'] === 1 && V[AP_LV.LT + 'BC'] === 0, 'APP over BC: BC cancelled, LOC + GS armed');
press('BC'); check(V[AP_LV.LAT_ARM] === 8 && (V[AP_LV.VERT_ARM] & 2) === 0, 'BC over APP: GS arm cleared');
press('HDG'); check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LAT] === 2, 'HDG: BC cancelled');
press('BC'); acf.freq = 110.3; run(1); check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'BC'] === 0, 'retune: BC cancelled'); acf.freq = 109.9; run(0.5);
press('BC'); press('FMS_L'); check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LT + 'BC'] === 0, 'nav source to FMS (DCP 1): BC cancelled');
press('FMS_L'); press('BC'); press('STBY'); check(V[AP_LV.LAT_ARM] === 0 && V[AP_LV.LAT] === 1, 'STBY: BC cancelled -> ROL');
// captured, then the cancels
const capture = (): void => { setup({ u: 60000, v: 4000, psi: 300 }); press('BC'); fly(150); };
capture(); check(V[AP_LV.LAT] === 8, '(captured)');
press('BC'); check(V[AP_LV.LAT] === 1 && V[AP_LV.LT + 'BC'] === 0 && Math.abs(V['AUTOPILOT BANK HOLD REF']) < 6.01, 'BC again after capture: -> ROL');
capture(); press('HDG'); check(V[AP_LV.LAT] === 2, 'HDG after capture: HDG select');
capture(); press('NAV'); check(V[AP_LV.LAT] === 2 && V[AP_LV.LAT_ARM] === 4, 'NAV after capture: LOC (front course) armed, HDG flies');
capture(); acf.sig = false; run(4); check(V[AP_LV.LAT] === 1 && V[AP_LV.LT + 'BC'] === 0, 'localizer lost > 3 s: BC cancelled -> ROL');
capture(); const kn = K.length; run(30); check(!K.slice(kn).some(k => k[0] === 'AP_NAV1_HOLD_ON' || k[0] === 'AP_APR_HOLD_ON'), 'tracking on our law: the sim NAV / APR holds never engaged');
check(V[ILS_LV.LOC_XTK] !== undefined && Math.abs(V[ILS_LV.LOC_XTK] - xBc()) < 30, 'recorder LOC_XTK = the back course cross-track (' + f(V[ILS_LV.LOC_XTK]) + ' / ' + f(xBc()) + ' ft)');

// ===================================================================================== 3. BANK: HDG only
console.log('---- BANK (17 deg in HDG select only)');
const lastMb = (): number => { for (let i = K.length - 1; i >= 0; i--) { if (K[i][0] === 'AP_MAX_BANK_SET') { return K[i][1]; } } return -1; };
setup({ u: 60000, v: 4000, psi: 300 }); press('BANK');
check(V[AP_LV.BANK_LO] === 1 && V[AP_LV.LT + 'BANK'] === 1 && lastMb() === 1, 'BANK in HDG: low bank stored, bar lit, the sim max bank index 1 (17)');
V['AUTOPILOT HEADING LOCK DIR:1'] = 120; let mb = 0; run(40, () => { mb = Math.max(mb, Math.abs(acf.bank)); });
check(mb <= 18.5 && mb > 15, 'HDG turn with BANK: max bank ' + f(mb, 1) + ' deg (17 + the toy bank hold overshoot)');
setup({ u: 50000, v: 12000, psi: 355 }); press('BANK'); press('BC');
let mbc = 0; run(200, () => { if (V[AP_LV.LAT] === 8) { mbc = Math.max(mbc, Math.abs(acf.bank)); } });
check(V[AP_LV.LAT] === 8 && mbc > 18.5 && mbc <= 26.5 && lastMb() === 0, 'BC 85 deg intercept with BANK set: up to 25 deg (' + f(mbc, 1) + '), the sim index back to 0 once HDG ends');
check(V[AP_LV.BANK_LO] === 1, 'BANK stays stored outside HDG (TMJ: retained for the flight)');
press('HDG'); check(lastMb() === 1, 'back in HDG: the low limit applies again');
V['ELECTRICAL BUS VOLTAGE:8'] = 0; run(1); V['ELECTRICAL BUS VOLTAGE:8'] = 28; run(1);
check(V[AP_LV.BANK_LO] === 0, 'FGC power lost: BANK back to the power-up default (high)');

// ===================================================================================== 4. AP / YD engage limit (+-45 deg)
console.log('---- AP / YD engage bank limit');
setup({ u: 60000, v: 4000, psi: 300 }); press('AP'); press('YD'); run(0.5);
check(V['AUTOPILOT MASTER'] === 0 && V['AUTOPILOT YAW DAMPER'] === 0, '(AP and YD off)');
acf.bank = 50; tick(); press('YD'); check(V['AUTOPILOT YAW DAMPER'] === 0, 'YD at 50 deg bank: not engaged');
press('AP'); check(V['AUTOPILOT MASTER'] === 0, 'AP at 50 deg bank: not engaged');
acf.bank = 40; tick(); press('YD'); check(V['AUTOPILOT YAW DAMPER'] === 1, 'YD at 40 deg bank: engaged');
press('YD'); acf.bank = 40; press('AP'); check(V['AUTOPILOT MASTER'] === 1 && V['AUTOPILOT YAW DAMPER'] === 1, 'AP at 40 deg bank: AP + YD engaged');
acf.bank = 50; tick(); press('AP'); check(V['AUTOPILOT MASTER'] === 0 && V['AUTOPILOT YAW DAMPER'] === 1, 'AP off at 50 deg: YD stays (disengaging is never limited)');
press('AP'); check(V['AUTOPILOT MASTER'] === 1, 'AP at 50 deg with the YD already on: engages (the limit is the YD engage)');

console.log(fails ? `${fails} FAIL` : 'ALL PASS');
process.exitCode = fails ? 1 : 0;
