// v0.90 ILS laws bench (IlsLaw.ts in ApLogic): the author 2026-10-20 KCLE ILS 6L 'issues in the last few hundred feet of the ILS, went
// missed' + the 10-19 KCLE ILS 24R.  Closed loop: the real ApLogic + a toy sim autopilot fitted to the recordings + approach geometry.
//   sim VS mode   two 1.5 s lags to AUTOPILOT VERTICAL HOLD VAR (fit to 22 recorded VS segments, 6,800 s, rms 133 fpm)
//   sim bank hold wn 0.45, zeta 0.6 (shared/BankLead.ts fit); ALT hold 4 fpm / ft; pitch hold = the V/S at its engagement
//   disturbances  flap extension +350 fpm, retraction -500 fpm, power 15 fpm per % N1 change (residuals of the same VS fit around
//                 the recorded flap / thrust changes: +150..+410 / -570 / +-250 fpm)
//   geometry      GS antenna at the origin, 3.0 deg; localizer antenna 9,000 ft beyond it, full scale 2.5 deg; flat ground
// Replays: the five recorded coupled ILS approaches (test/ils_approaches.json, from ftrec_20261016 .. 20261020): recorded ground speed,
// TAS, wind, flap and N1 histories, LOC capture geometry (cdi, heading) - the recorded GS / LOC deviation under the sim's approach hold
// is printed beside ours.  Then targeted cases (capture from below / above, speed change, shear, loss of signal, mode logic).
// Run (from sys/): esbuild --bundle --platform=node test/ils_bench.ts --outfile=test/ils_bench.js && node test/ils_bench.js
import { ApLogic, AP_LV } from '../ts/src/systems/ApLogic';
import { GSL, ILS_LV } from '../ts/src/systems/IlsLaw';
import * as fs from 'fs';
import * as path from 'path';

if (process.env.GS_T) { (GSL as any).T = +process.env.GS_T; } if (process.env.CAP_T) { (GSL as any).CAP_T = +process.env.CAP_T; }
let T = 1_000_000; (Date as any).now = () => T;
let V: Record<string, any> = {};
let K: string[] = [];
const ap = { vs: 0, alt: 0, flc: 0, pitch: 0, nav: 0, apr: 0, master: 0 };
const BANK_HOLD = 1 << 23, ALT_ARM = 1 << 5, PITCH = 1 << 8;
const sync = (): void => {
  V['AUTOPILOT VERTICAL HOLD'] = ap.vs; V['AUTOPILOT ALTITUDE LOCK'] = ap.alt; V['AUTOPILOT FLIGHT LEVEL CHANGE'] = ap.flc;
  V['AUTOPILOT NAV1 LOCK'] = ap.nav; V['AUTOPILOT APPROACH HOLD'] = ap.apr; V['AUTOPILOT MASTER'] = ap.master; V['AUTOPILOT PITCH HOLD'] = ap.pitch;
};
let pitchVs = 0;                                                         // the V/S the toy pitch hold keeps
const keyEv = (k: string, v: number): void => {
  K.push(k);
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
  }
  sync();
};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string, u?: string) => {
    if (u === 'latlonalt') { return n in V ? V[n] : null; }
    return n in V ? V[n] : 0;
  },
  SetSimVarValue: (n: string, _u: string, v: number) => { if (n.indexOf('K:') === 0) { keyEv(n.substring(2), v); } else { V[n] = v; } return Promise.resolve(); },
};
(globalThis as any).Coherent = { call: (...a: (string | number)[]) => {
  if (a[0] === 'apSetAutopilotMode' && a[1] === BANK_HOLD) { V['AUTOPILOT BANK HOLD'] = a[2] ? 1 : 0; }
  if (a[0] === 'apSetAutopilotMode' && a[1] === ALT_ARM) { V['AUTOPILOT ALTITUDE ARM'] = a[2] ? 1 : 0; }
  if (a[0] === 'apSetAutopilotMode' && a[1] === PITCH && a[2]) { ap.pitch = 1; ap.vs = 0; ap.alt = 0; ap.flc = 0; pitchVs = acf.vs; sync(); }
  if (a[0] === 'AP_VS_VAR_SET_ENGLISH') { V['AUTOPILOT VERTICAL HOLD VAR:1'] = a[2]; }
  return Promise.resolve();
} };
(globalThis as any).RegisterViewListener = (_n: string, cb?: () => void) => { if (cb) { cb(); } return {}; };

// ---- aircraft + approach geometry (runway frame: x along the course towards the runway, GS antenna at x = 0; y + = right of the course)
const D2R = Math.PI / 180, GS_DEG = 3.0, LOC_X = 9000, LOC_FS = 2.5, GS_FS = 0.7, FIELD = 800;
const LAT0 = 41.40, LON0 = -81.85, RFT = 20902231;
const acf = { x: -40000, y: 0, h: 2000, psi: 0, bank: 0, bankRate: 0, vs: 0, vs1: 0, tas: 180, crs: 60, windFrom: 0, windKt: 0, sig: true, gsSig: true };
const w180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
const ll = (x: number, y: number): { lat: number; long: number } => {
  const c = acf.crs * D2R, e = x * Math.sin(c) + y * Math.cos(c), n = x * Math.cos(c) - y * Math.sin(c);
  return { lat: LAT0 + n / RFT / D2R, long: LON0 + e / (RFT * Math.cos(LAT0 * D2R)) / D2R };
};
let kick = 0;                                                            // V/S disturbance (fpm) to inject
let simCaps = 0;                                                         // v1.23c: ALT captures by the toy sim's VS mode
const MODEL = { lag: 1.5, dead: 0, wn: 0.45 };                           // sim VS mode lag per pole (s), its dead time (s), bank hold wn
let tgtQ: number[] = [];
function physics(dt: number): void {
  // vertical: the sim's modes -> V/S target -> two 1.5 s lags; disturbances on the output
  let tgt = acf.vs;
  // v1.23c: the sim's VS mode captures the ACTIVE slot's altitude by itself once its V/S reference points at it inside a capture band,
  // ALTITUDE ARM or not (KMYR 2026-10-25, ftrec_ils.json t 7271: VS reference -> toward the 2,000 ft preselect 50 ft below -> ALT hold on
  // slot 3 at 2,000, re-captured at once after every VS re-engagement).  Band: 100 ft or 0.2 x |V/S|.
  if (ap.vs) {
    const sl = V['AUTOPILOT ALTITUDE SLOT INDEX'] || 1, sa = V[`AUTOPILOT ALTITUDE LOCK VAR:${sl}`], ref = V['AUTOPILOT VERTICAL HOLD VAR:1'] || 0;
    if (typeof sa === 'number' && ref * (sa - (acf.h + FIELD)) > 0 && Math.abs(sa - (acf.h + FIELD)) < Math.max(100, Math.abs(acf.vs) * 0.2)) {
      ap.vs = 0; ap.alt = 1; V['AUTOPILOT ALTITUDE LOCK VAR:3'] = sa; V['AUTOPILOT ALTITUDE SLOT INDEX'] = 3; simCaps++; sync();
    }
  }
  if (ap.vs) { tgt = V['AUTOPILOT VERTICAL HOLD VAR:1'] || 0; }
  else if (ap.alt) { tgt = Math.max(-1500, Math.min(1500, 4 * ((V['AUTOPILOT ALTITUDE LOCK VAR:3'] ?? acf.h + FIELD) - (acf.h + FIELD)))); }
  else if (ap.pitch) { tgt = pitchVs; }
  tgtQ.push(tgt); const nd = Math.round(MODEL.dead / dt); while (tgtQ.length > nd + 1) { tgtQ.shift(); } tgt = tgtQ[0];
  acf.vs1 += (tgt - acf.vs1) * Math.min(1, dt / MODEL.lag); acf.vs += (acf.vs1 - acf.vs) * Math.min(1, dt / MODEL.lag);
  if (kick) { acf.vs += kick; acf.vs1 += kick * 0.3; kick = 0; }
  acf.h += acf.vs / 60 * dt;
  // lateral: bank hold (wn 0.45, zeta 0.6) on the reference, + = left (sim sign); turn at TAS
  const bh = V['AUTOPILOT BANK HOLD'] ? (V['AUTOPILOT BANK HOLD REF'] || 0) : 0;
  const n = 10, hh = dt / n;
  for (let k = 0; k < n; k++) { const acc = MODEL.wn * MODEL.wn * (bh - acf.bank) - 2 * 0.6 * MODEL.wn * acf.bankRate; acf.bankRate += acc * hh; acf.bank += acf.bankRate * hh; }
  acf.psi = (acf.psi - 9.80665 * Math.tan(acf.bank * D2R) / (acf.tas * 0.514444) / D2R * dt + 360) % 360;
  // ground velocity = air + wind (wind FROM windFrom); course frame
  const ha = (acf.psi - acf.crs) * D2R, wa = (acf.windFrom + 180 - acf.crs) * D2R;   // wind blows TO windFrom + 180
  const vx = acf.tas * Math.cos(ha) + acf.windKt * Math.cos(wa), vy = acf.tas * Math.sin(ha) + acf.windKt * Math.sin(wa);
  acf.x += vx * 1.68781 * dt; acf.y += vy * 1.68781 * dt;
  const gsKt = Math.hypot(vx, vy), trk = (acf.crs + Math.atan2(vy, vx) / D2R + 360) % 360;
  // sim vars
  const dGs = Math.hypot(acf.x, acf.y), err = Math.atan2(acf.h, -acf.x) / D2R - GS_DEG;
  const dLoc = Math.hypot(LOC_X - acf.x, acf.y), angR = Math.atan2(acf.y, LOC_X - acf.x) / D2R;
  const p = ll(acf.x, acf.y), g = ll(0, 0), lo = ll(LOC_X, 0);
  Object.assign(V, {
    'PLANE LATITUDE': p.lat, 'PLANE LONGITUDE': p.long, 'NAV GS LATLONALT:1': { lat: g.lat, long: g.long, alt: FIELD }, 'NAV VOR LATLONALT:1': { lat: lo.lat, long: lo.long, alt: FIELD },
    'NAV GLIDE SLOPE ERROR:1': acf.gsSig ? err : 0, 'NAV RAW GLIDE SLOPE:1': GS_DEG, 'NAV GSI:1': Math.max(-119, Math.min(119, err / GS_FS * 119)),
    'NAV HAS GLIDE SLOPE:1': acf.gsSig ? 1 : 0, 'NAV HAS NAV:1': acf.sig ? 1 : 0, 'NAV HAS LOCALIZER:1': acf.sig ? 1 : 0,
    'NAV RADIAL ERROR:1': acf.sig ? -Math.asin(acf.y / dLoc) / D2R : 0, 'NAV CDI:1': Math.max(-127, Math.min(127, -angR / LOC_FS * 127)),
    'NAV LOCALIZER:1': acf.crs, 'NAV OBS:1': acf.crs, 'GPS GROUND MAGNETIC TRACK': trk, 'GPS GROUND TRUE TRACK': trk, 'PLANE HEADING DEGREES MAGNETIC': acf.psi,
    'GPS GROUND SPEED': gsKt, 'GROUND VELOCITY': gsKt, 'AIRSPEED TRUE': acf.tas, 'VERTICAL SPEED': acf.vs, 'RADIO HEIGHT': acf.h,
    'INDICATED ALTITUDE:1': acf.h + FIELD, 'PLANE ALTITUDE': acf.h + FIELD, 'PLANE BANK DEGREES': acf.bank,
    'PLANE PITCH DEGREES': -Math.atan2(acf.vs / 60, acf.tas * 1.68781) / D2R - 2,
  });
  void dGs;
}
const dots = { gs: (): number => (V['NAV GLIDE SLOPE ERROR:1'] as number) / GS_FS * 2, loc: (): number => (V['NAV CDI:1'] as number) / 127 * 2 };

let lg = new ApLogic();
const tick = (dt = 0.1): void => { T += dt * 1000; physics(dt); lg.update(T); };
const press = (id: string): void => { V[`L:DO328_FGP_N_${id}`] = (V[`L:DO328_FGP_N_${id}`] || 0) + 1; };
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };

/** fresh logic + sim in HDG / ALT with APP armed; returns after the press */
function setup(o: { x: number; y: number; h: number; psi: number; crs: number; tas: number; windFrom?: number; windKt?: number; vs?: number }): void {
  V = {}; K = []; Object.assign(ap, { vs: 0, alt: 0, flc: 0, pitch: 0, nav: 0, apr: 0, master: 0 });
  Object.assign(acf, { x: o.x, y: o.y, h: o.h, psi: o.psi, crs: o.crs, tas: o.tas, windFrom: o.windFrom ?? 0, windKt: o.windKt ?? 0, bank: 0, bankRate: 0,
    vs: o.vs ?? 0, vs1: o.vs ?? 0, sig: true, gsSig: true }); tgtQ = [];
  Object.assign(V, { 'ELECTRICAL BUS VOLTAGE:8': 28, 'ELECTRICAL BUS VOLTAGE:10': 28, 'NAV ACTIVE FREQUENCY:1': 110.3, 'AIRSPEED INDICATED': o.tas,
    'AUTOPILOT HEADING LOCK DIR:1': Math.round(o.psi), 'L:DO328_AP_ALT_SET': 1, 'AUTOPILOT ALTITUDE LOCK VAR:1': 3000 + FIELD });
  for (const k of ['L:DO328_AHRS_VALID_1', 'L:DO328_AHRS_VALID_2', 'L:DO328_ADC_VALID_1', 'L:DO328_ADC_VALID_2']) { V[k] = 1; }
  lg = new ApLogic(); sync(); physics(0.1);
  for (let i = 0; i < 5; i++) { tick(); }
  press('AP'); tick(); tick(); press('HDG'); tick(); tick();
  if (!o.vs) { press('ALTSEL'); } else { press('VS'); }
  tick(); tick(); press('APP'); tick(); tick();
}
interface Stats { gsMax: Record<string, number>; locMax: number; locOver: number; locSide: number; locSettled: number; bankMax: number; capGsT: number; capLocT: number; endRa: number; vsCmd: [number, number] }
const BANDS: [string, number, number][] = [['1000-3000', 1000, 3000], ['500-1000', 500, 1000], ['200-500', 200, 500], ['100-200', 100, 200]];
function runTo(raEnd: number, maxS: number, each?: (t: number) => void): Stats {
  const st: Stats = { gsMax: {}, locMax: 0, locOver: 0, locSide: 0, locSettled: 0, bankMax: 0, capGsT: -1, capLocT: -1, endRa: 0, vsCmd: [1e9, -1e9] };
  for (const b of BANDS) { st.gsMax[b[0]] = 0; }
  const t0 = T;
  for (let i = 0; i < maxS * 10; i++) {
    const ts = (T - t0) / 1000;
    if (each) { each(ts); }
    tick();
    if (st.capLocT < 0 && V[AP_LV.LAT] === 4) { st.capLocT = ts; st.locSide = Math.sign(dots.loc()); }
    if (st.capGsT < 0 && V[AP_LV.VERT] === 6) { st.capGsT = ts; }
    if (st.capGsT >= 0 && ts - st.capGsT > 5) {
      for (const b of BANDS) { if (acf.h >= b[1] && acf.h < b[2]) { st.gsMax[b[0]] = Math.max(st.gsMax[b[0]], Math.abs(dots.gs())); } }
      const c = V[ILS_LV.GS_CMD] as number; st.vsCmd = [Math.min(st.vsCmd[0], c), Math.max(st.vsCmd[1], c)];
    }
    if (st.capLocT >= 0) { st.locMax = Math.max(st.locMax, Math.abs(dots.loc())); if (st.locSide && Math.sign(dots.loc()) === -st.locSide) { st.locOver = Math.max(st.locOver, Math.abs(dots.loc())); } st.bankMax = Math.max(st.bankMax, Math.abs(acf.bank)); }
    if (st.capLocT >= 0 && ts - st.capLocT > 40) { st.locSettled = Math.max(st.locSettled, Math.abs(dots.loc())); }
    if (acf.h <= raEnd && st.capGsT >= 0) { break; }
  }
  st.endRa = acf.h; return st;
}
const f2 = (v: number): string => v.toFixed(2);
const fmt = (s: Stats): string => BANDS.map(b => `${b[0]} ${f2(s.gsMax[b[0]])}`).join(' | ');

// =============================================================================================== replays of the recorded approaches
interface Rec { name: string; t: number[]; gs: (number | null)[]; tas: (number | null)[]; wdir: (number | null)[]; wspd: (number | null)[]; hdg: number[]; trk: number[];
  ra: number[]; gsi: (number | null)[]; cdi: (number | null)[]; flaps: number[]; n1a: number[]; fma_vert: number[]; fma_lat: number[]; t_loc: number; t_gs: number; crs: number }
const RECF = [path.join(__dirname, 'ils_approaches.json'), path.join(process.cwd(), 'test', 'ils_approaches.json')].find(f => fs.existsSync(f)) as string;   // run from sys/
const RECS: Record<string, Rec> = JSON.parse(fs.readFileSync(RECF, 'utf8'));
const at = (r: Rec, k: keyof Rec, t: number): number => {
  const arr = r[k] as (number | null)[]; let i = 0; while (i < r.t.length - 1 && r.t[i + 1] <= t) { i++; }
  let v = arr[i]; let j = i; while ((v === null || v === undefined) && j > 0) { j--; v = arr[j]; } return v ?? 0;
};
function replays(tag: string, gsLim: number, gsLow: number, locLim: number, overLim: number): void {
console.log(`---- replays (${tag}): recorded (sim approach hold) vs ours; GS max |dots| per RA band after capture + 5 s; LOC after capture`);
for (const key of Object.keys(RECS)) {
  const r = RECS[key];
  // recorded stats
  const rs: Record<string, number> = {}; for (const b of BANDS) { rs[b[0]] = 0; }
  let rLoc = 0, rOver = 0, rSide = 0;
  for (let i = 0; i < r.t.length; i++) {
    if (r.fma_lat[i] === 4 && r.cdi[i] !== null) { const c = r.cdi[i] as number; if (!rSide) { rSide = Math.sign(c) || 1; } else if (Math.sign(c) === -rSide) { rOver = Math.max(rOver, Math.abs(c) / 63.5); } }
    const g = r.gsi[i], ra = r.ra[i];
    if (r.fma_vert[i] === 6 && r.t[i] > r.t_gs + 5 && g !== null) { for (const b of BANDS) { if (ra >= b[1] && ra < b[2]) { rs[b[0]] = Math.max(rs[b[0]], Math.abs(g) / 59.5); } } }
    if (r.fma_lat[i] === 4 && r.cdi[i] !== null) { rLoc = Math.max(rLoc, Math.abs(r.cdi[i] as number) / 63.5); }
  }
  // geometry at the LOC capture: x from the ground speed integrated back from the GS capture point (on the beam at the recorded RA)
  const raGs = at(r, 'ra', r.t_gs); let xGs = -raGs / Math.tan(GS_DEG * D2R), x = xGs;
  for (let t = r.t_gs; t > r.t_loc - 15; t -= 0.1) { x -= at(r, 'gs', t) * 1.68781 * 0.1; }
  const t0 = r.t_loc - 15, cdi0 = at(r, 'cdi', t0), dLoc = LOC_X - x;
  const y = -Math.tan(cdi0 / 127 * LOC_FS * D2R) * dLoc;                   // cdi + = aircraft left of the course
  const hBeam = -xGs * Math.tan(GS_DEG * D2R);
  setup({ x, y, h: hBeam - 40, psi: at(r, 'hdg', t0), crs: r.crs, tas: at(r, 'tas', t0), windFrom: at(r, 'wdir', t0), windKt: at(r, 'wspd', t0) });
  let fl = at(r, 'flaps', t0), n1p = at(r, 'n1a', t0);
  const s = runTo(60, 400, ts => {
    const tr = t0 + ts;
    acf.tas = at(r, 'tas', tr) || acf.tas; acf.windFrom = at(r, 'wdir', tr); acf.windKt = at(r, 'wspd', tr); V['AIRSPEED INDICATED'] = at(r, 'ias', tr) || acf.tas;
    const f = at(r, 'flaps', tr); if (f !== fl) { kick += f > fl ? 350 : -500; fl = f; }
    if (Math.round(ts * 10) % 10 === 0) { const n1 = at(r, 'n1a', tr); kick += (n1 - n1p) * 15; n1p = n1; }
  });
  console.log(`${r.name.padEnd(16)} recorded: GS ${BANDS.map(b => f2(rs[b[0]])).join(' / ')}  LOC capture ${f2(rLoc)} overshoot ${f2(rOver)}`);
  console.log(`${''.padEnd(16)} ours    : GS ${BANDS.map(b => f2(s.gsMax[b[0]])).join(' / ')}  LOC capture ${f2(s.locMax)} overshoot ${f2(s.locOver)} (after 40 s ${f2(s.locSettled)}), bank max ${s.bankMax.toFixed(0)}, ` +
    `GS cmd ${s.vsCmd[0].toFixed(0)}..${s.vsCmd[1].toFixed(0)} fpm, LOC cap ${s.capLocT.toFixed(0)} s, GS cap ${s.capGsT.toFixed(0)} s`);
  check(s.capGsT > 0 && s.capLocT > 0, `${r.name}: LOC and GS captured`);
  check(s.gsMax['500-1000'] < gsLim && s.gsMax['200-500'] < gsLim && s.gsMax['100-200'] < gsLow, `${r.name}: GS within ${gsLim} dot from 1,000 to 200 ft RA, ${gsLow} below`);
  check(s.locSettled < locLim, `${r.name}: LOC within ${locLim} dot 40 s after capture`);
  check(s.bankMax <= 27, `${r.name}: bank within 27 deg (FCOM limit)`);
  check(s.locOver < overLim && s.locOver <= Math.max(0.1, rOver), `${r.name}: LOC overshoot under ${overLim} dot and not more than the sim's (${f2(rOver)})`);
}
}
replays('fitted sim model', 0.25, 0.3, 0.15, 0.5);
// robustness: a slower sim than fitted - VS mode 2 x 2.5 s + 0.5 s dead time, bank hold wn 0.35
Object.assign(MODEL, { lag: 2.5, dead: 0.5, wn: 0.35 });
replays('slower sim: VS 2 x 2.5 s + 0.5 s, bank wn 0.35', 0.3, 0.6, 0.2, 0.7);
Object.assign(MODEL, { lag: 1.5, dead: 0, wn: 0.45 });
// =============================================================================================== targeted cases
console.log('---- targeted cases');
// 1. GS capture from below in ALT hold, 1 dot low at 8 NM, 160 kt, no wind
{
  const x = -8 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 0.35 * D2R * 8 * 6076, psi: 60, crs: 60, tas: 160 });
  check(V[AP_LV.VERT_ARM] === 2 && V[AP_LV.LAT_ARM] === 4 && V[AP_LV.VERT] === 3, 'APP on the ILS: LOC + GS armed white, ALT green');
  let capDots = NaN, minVs = 0;
  const s = runTo(100, 600, () => { if (isNaN(capDots) && V[AP_LV.VERT] === 6) { capDots = dots.gs(); } minVs = Math.min(minVs, acf.vs); });
  console.log(`     from below: captured at ${f2(capDots)} dot, max below 1000 ${f2(Math.max(s.gsMax['500-1000'], s.gsMax['200-500']))}, ${fmt(s)}`);
  check(V[AP_LV.VERT_ARM] === 0 && s.capGsT > 0, 'GS captured: GS green, nothing armed');
  check(capDots < 0 && capDots > -0.6, 'captured from below before the needle centres (lead)');
  check(Math.max(...Object.values(s.gsMax)) < 0.15, 'tracks within 0.15 dot after the capture');
  check(K.indexOf('AP_APR_HOLD_ON') < 0 && K.indexOf('AP_NAV1_HOLD_ON') < 0, 'the sim approach / NAV holds never engaged');
  check(V['AUTOPILOT VERTICAL HOLD'] === 1 && V['AUTOPILOT BANK HOLD'] === 1, 'flown on the sim VS mode + bank hold');
}
// 2. capture from above: VS -1,500 fpm 1 dot high (descending onto it)
{
  const x = -7 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb + 0.35 * D2R * 7 * 6076, psi: 60, crs: 60, tas: 160, vs: -1500 });
  V['AUTOPILOT VERTICAL HOLD VAR:1'] = -1500;
  let worst = 0; const s = runTo(100, 600, () => { if (V[AP_LV.VERT] === 6) { worst = Math.max(worst, -dots.gs()); } });
  console.log(`     from above: undershoot below the beam ${f2(worst)} dot, ${fmt(s)}`);
  check(s.capGsT > 0 && worst < 0.35, 'from above at -1,500 fpm: captured, undershoot under 0.35 dot');
}
// 3. speed change on the beam: 190 -> 115 kt TAS over 60 s with a flap kick, 15 kt headwind
{
  const x = -9 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 150, psi: 60, crs: 60, tas: 190, windFrom: 60, windKt: 15 });
  const s = runTo(100, 600, ts => { if (ts > 20 && ts < 80) { acf.tas = 190 - (ts - 20) * 75 / 60; } if (Math.abs(ts - 40) < 0.05 || Math.abs(ts - 60) < 0.05) { kick += 350; } });
  console.log(`     speed 190 -> 115 kt + 2 flap kicks: ${fmt(s)} (LOC cap ${s.capLocT.toFixed(0)} s, GS cap ${s.capGsT.toFixed(0)} s, end RA ${s.endRa.toFixed(0)})`);
  check(Math.max(...Object.values(s.gsMax)) < 0.2, 'speed change + flap kicks: within 0.2 dot');
}
// 4. power surge at 700 ft (the 10-20 case): +500 fpm kick, then -400 fpm 5 s later
{
  const x = -5 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 120, psi: 60, crs: 60, tas: 125 });
  let done = 0; const s = runTo(100, 600, () => { if (!done && acf.h < 700 && V[AP_LV.VERT] === 6) { kick += 500; done = 1; } else if (done === 1 && acf.h < 640) { kick -= 400; done = 2; } });
  console.log(`     power kicks at 700 ft: ${fmt(s)} (LOC cap ${s.capLocT.toFixed(0)} s, GS cap ${s.capGsT.toFixed(0)} s, end RA ${s.endRa.toFixed(0)})`);
  check(s.gsMax['500-1000'] < 0.2 && s.gsMax['200-500'] < 0.2, 'power kicks: within 0.2 dot, no hang-up above the beam');
}
// 5. LOC: 45 deg intercept at 180 kt, 15 kt crosswind from the right
{
  const x = -12 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: -1.6 * 6076, h: hb - 1200, psi: 105, crs: 60, tas: 180, windFrom: 150, windKt: 15 });
  let over = 0; const s = runTo(100, 900, () => { if (V[AP_LV.LAT] === 4 && dots.loc() < 0) { over = Math.max(over, -dots.loc()); } });
  console.log(`     LOC 45 deg cut, 15 kt crosswind: overshoot ${f2(over)} dot, after 40 s ${f2(s.locSettled)}, bank max ${s.bankMax.toFixed(0)}`);
  check(s.capLocT > 0 && over < 0.3, 'LOC 45 deg intercept: captured, overshoot under 0.3 dot');
  check(s.locSettled < 0.1, 'LOC with 15 kt crosswind: within 0.1 dot (no standing offset)');
}
// 6. mode logic: VNAV / FLCH end at the GS capture; the altitude arm goes; VS after GS cancels the approach; STBY -> ROL / PIT
{
  const x = -6 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 60, psi: 60, crs: 60, tas: 150 });
  V['AUTOPILOT ALTITUDE ARM'] = 1; runTo(1e9, 20);
  check(V[AP_LV.VERT] === 6 && V['AUTOPILOT ALTITUDE ARM'] === 0, 'GS: the sim altitude arm off (missed approach preselect not captured)');
  check(V[AP_LV.LT + 'VS'] === 0 && V[AP_LV.LT + 'APP'] === 1, 'GS: VS bar dark, APP bar lit');
  press('PITCH_UP'); V['L:DO328_FGP_K_PITCH'] = (V['L:DO328_FGP_K_PITCH'] || 0) + 1; tick(); tick();
  check(V[AP_LV.VERT] === 6, 'pitch wheel: no effect in GS');
  press('VS'); tick(); tick(); tick();
  check(V[AP_LV.VERT] === 2 && V[AP_LV.LAT] !== 4 && V[AP_LV.LT + 'APP'] === 0 && V['AUTOPILOT VERTICAL HOLD'] === 1, 'VS after the GS capture: approach cancelled, VS green at the present V/S');
}
{
  const x = -6 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 60, psi: 60, crs: 60, tas: 150 }); runTo(1e9, 20);
  press('ALTSEL'); tick(); tick(); tick();
  check(V[AP_LV.VERT] === 3 && V['AUTOPILOT ALTITUDE LOCK'] === 1 && V['AUTOPILOT VERTICAL HOLD'] === 0, 'ALT after the GS capture: ALT hold');
}
{
  const x = -6 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 60, psi: 60, crs: 60, tas: 150 }); runTo(1e9, 20);
  press('STBY'); tick(); tick(); tick();
  check(V[AP_LV.VERT] === 1 && V[AP_LV.LAT] === 1 && V['AUTOPILOT VERTICAL HOLD'] === 0, 'STBY: ROL / PIT');
}
// 7. GO AROUND from the coupled ILS: GA / GA, AP off, our GS / LOC gone
{
  const x = -4 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 30, psi: 60, crs: 60, tas: 130 }); runTo(1e9, 20);
  lg.requestToga(); tick(); tick(); tick();
  check(V[AP_LV.VERT] === 8 && V[AP_LV.LAT] === 7 && ap.master === 0 && V['AUTOPILOT VERTICAL HOLD'] === 0, 'GA from the ILS: GA / GA, AP off, VS mode off');
  for (let i = 0; i < 30; i++) { tick(); }
  check(V[AP_LV.VERT] === 8, 'GA stays (no stale GS capture)');
}
// 8. signal loss: GS lost 3 s -> PIT (LOC stays); LOC lost 3 s -> ROL
{
  const x = -6 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 60, psi: 60, crs: 60, tas: 150 }); runTo(1e9, 20);
  acf.gsSig = false; for (let i = 0; i < 20; i++) { tick(); }
  check(V[AP_LV.VERT] === 6, 'GS lost 2 s: still GS');
  for (let i = 0; i < 15; i++) { tick(); }
  check(V[AP_LV.VERT] === 1 && V[AP_LV.LAT] === 4, 'GS lost > 3 s: PIT, LOC stays');
  acf.sig = false; for (let i = 0; i < 35; i++) { tick(); }
  check(V[AP_LV.LAT] === 1 && V[AP_LV.LT + 'APP'] === 0, 'LOC lost > 3 s: approach cancelled, ROL');
}
// 9. fallback L:DO328_APP_SIM = 1: the sim's approach hold as before
{
  const x = -8 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: -0.3 * 6076, h: hb - 200, psi: 80, crs: 60, tas: 160 });
  V['L:DO328_APP_SIM'] = 1; press('APP'); tick(); press('APP'); tick();
  for (let i = 0; i < 600 && K.indexOf('AP_APR_HOLD_ON') < 0; i++) { tick(); }
  check(K.indexOf('AP_APR_HOLD_ON') >= 0, 'APP_SIM = 1: LOC capture engages the sim approach hold');
}
// 10. v1.23c KMYR ILS 36 (2026-10-25, ftrec_ils.json t 7150-7470): level in VS 0 below the beam with the 2,000 ft intercept altitude still
// preselected; a flap / gear balloon puts the aircraft 50 ft ABOVE the preselect when the GS captures.  The law's V/S turns towards the
// preselect -> the sim's VS mode must not capture it (v1.23a: ALT hold at 2,000 for 31 s under a GS FMA, the beam left 1 dot below).
{
  const x = -6.6 * 6076, hb = -x * Math.tan(GS_DEG * D2R), h0 = hb - 0.25 * D2R * 6.6 * 6076;
  setup({ x, y: 0, h: h0, psi: 60, crs: 60, tas: 160, vs: 1 });
  V['AUTOPILOT VERTICAL HOLD VAR:1'] = 0; V['AUTOPILOT ALTITUDE LOCK VAR:1'] = Math.round(h0 + FIELD - 50);   // preselect 50 ft below
  simCaps = 0; let altAfter = 0, slotAfter = 0, sel = V['AUTOPILOT ALTITUDE LOCK VAR:1'];
  const s = runTo(200, 400, () => { if (V[AP_LV.VERT] === 6) { if (ap.alt) { altAfter++; } if (V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1) { slotAfter++; } } });
  console.log(`     GS capture 50 ft above the preselect: sim ALT captures ${simCaps}, ALT-hold ticks under GS ${altAfter}, end RA ${s.endRa.toFixed(0)}, ${fmt(s)}`);
  check(s.capGsT > 0 && simCaps === 0 && altAfter === 0, 'GS above the preselect: the sim VS mode never captures the preselect');
  check(s.endRa <= 200 && Math.max(...Object.values(s.gsMax)) < 0.2, 'GS above the preselect: tracks the beam within 0.2 dot down to 200 ft');
  check(V['AUTOPILOT ALTITUDE LOCK VAR:1'] === sel && V['AUTOPILOT ALTITUDE SLOT INDEX'] === 2 && V['AUTOPILOT ALTITUDE LOCK VAR:2'] === 50000,
    'under GS: preselect untouched in slot 1, the sim watches slot 2 parked at 50,000 ft');
  void slotAfter;
  press('VS'); tick(); tick(); tick(); for (let i = 0; i < 8; i++) { tick(); }
  check(V[AP_LV.VERT] === 2 && V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1, 'VS after the GS: back on slot 1 (the preselect is captured again)');
}
{
  const x = -4 * 6076, hb = -x * Math.tan(GS_DEG * D2R);
  setup({ x, y: 0, h: hb - 30, psi: 60, crs: 60, tas: 130 }); runTo(1e9, 20);
  check(V['AUTOPILOT ALTITUDE SLOT INDEX'] === 2, 'GS: slot 2');
  lg.requestToga(); for (let i = 0; i < 12; i++) { tick(); }
  check(V[AP_LV.VERT] === 8 && V['AUTOPILOT ALTITUDE SLOT INDEX'] === 1, 'GA from the GS: slot back to 1 (missed approach preselect)');
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }
