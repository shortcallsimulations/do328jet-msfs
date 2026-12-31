/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET v0.90 ILS coupling laws - the glideslope flown on the sim's VS mode, the localizer on the sim's bank hold (as VALT / FLCH and
// HDG / LNAV since v0.70 / v0.71).  the author 2026-10-20 (KCLE ILS 6L, 'issues in the last few hundred feet of the ILS, went missed'; the
// 10-19 KCLE ILS 24R the same): the sim's AP_APR_HOLD let the glideslope go 0.4 dot low while the power came up, then held the nose up
// once back on the beam (integral windup in glideSlopePID; trim reversing) until ~1 dot high at 530 ft RA.  Recordings 10-16 .. 10-20,
// five coupled ILS approaches: GS 0.5 - 1.2 dot between 200 and 1,000 ft RA (flap / speed changes), LOC up to 0.7 dot after capture.
//
// GLIDESLOPE (GSL, INFERRED law): the deviation as HEIGHT above the beam,
//     hdev = d (tan(gs + e) - tan(gs))          d = distance to the glideslope antenna (ft), gs = NAV RAW GLIDE SLOPE, e = NAV GLIDE SLOPE
//                                               ERROR (deg, + = above - msfs-sdk APGSDirector)
//   and a V/S command = the beam's own descent rate at the present ground speed + a correction on the height error, no integrator:
//     vs = -GS(kt) x 101.27 x tan(gs)  -  hdev x 60 / T         correction within +-CORR fpm, faded out from RA FADE0 to FADE1 ft
//   commanded at most RATE fpm/s from the present V/S, between VS_MIN and VS_MAX, to the sim's VS mode in STEP fpm steps (the sim's
//   V/S reference moves in 100 fpm steps).  Fitted sim VS mode (22 recorded VS segments, 6,800 s): ~3 s (two 1.5 s lags), so with
//   T = 6 s the height loop is  h'' 3 + h' + h / 6 = 0 : zeta ~0.7, ~15 s to settle; a speed change moves the feed-forward at once.
//   (ils_bench sweep T 6 / 8 / 10 / 12 over the five recorded approaches: 6 the best below 1,000 ft, 0.05 - 0.14 dot.)
//   Capture (GS armed, LOC captured): closing on the beam within CAP_T s at the present closure rate, or within CAP_DEG (either side,
//   as msfs-sdk APGSDirector) / CAP_FT of it; |e| < CAP_MAX.
// LOCALIZER (LOCL, INFERRED law): the deviation as CROSS-TRACK distance  xtk = d_loc sin(-NAV RADIAL ERROR)  (ft, + = right of the
//   course; msfs-sdk APNavDirector), d_loc = distance to the localizer antenna.  Desired track = course - atan(xtk / L) (at most CUT deg
//   off the course), bank for a turn rate (track error / TAU) at the true airspeed, within the bank limit, through the same rate
//   limit and bank-hold lead as HDG / LNAV (ApLogic.bankTo).  Ground track, not heading: the wind correction comes out by itself.
//   xtk loop  x'' TAU + x' + V x / L = 0 : L = 3,400 ft -> zeta ~0.9 at 125 kt, ~10 s time constant.
// Distances: the antennas' NAV GS / VOR LATLONALT and the aircraft position; without them NAV DME; without that from the radio
// height on the glide path (flat ground - the gain only, never the null).  328JET Autoflight (ILS / LOC): 'Gain programming is
// performed on the glideslope signal to compensate for the airplane closing on the glideslope antenna, and beam convergence'; the
// FGC's distance to the localizer from a co-located DME, else estimated from radio altitude, TAS, glideslope deviation and a 3 deg
// path; 'glideslope capture is inhibited, until localizer capture has occurred'; the optimum localizer intercept angle is 45 deg.
import { num } from '../shared/SimUtil';

export const GSL = { T: 6, CORR: 800, RATE: 300, VS_MIN: -2500, VS_MAX: 500, STEP: 100, FADE0: 100, FADE1: 50,
  CAP_T: 6, CAP_FT: 15, CAP_DEG: 0.1, CAP_MAX: 0.6, LOST_MS: 3000 } as const;
export const LOCL = { L: 3400, CUT: 30, TAU: 5, LIM: 25, ROLL: 3, LOST_MS: 3000 } as const;   // v1.75: no low-bank limit (BANK is HDG only)
/** L:var: 1 = the sim's approach hold as before v0.90 (fallback, like FLCH_SIM) */
export const APP_SIM_LV = 'L:DO328_APP_SIM';
/** recorder / debugger: GS law V/S command (fpm), height deviation (ft), LOC cross-track (ft) */
export const ILS_LV = { GS_CMD: 'L:DO328_GS_CMD', GS_HDEV: 'L:DO328_GS_HDEV', LOC_XTK: 'L:DO328_LOC_XTK' } as const;

const D2R = Math.PI / 180, R_FT = 20902231;
const FPM_PER_KT = 6076.12 / 60;                                          // 101.27 fpm per kt of ground speed per radian of path
const clamp = (v: number, a: number, b: number): number => Math.max(a, Math.min(b, v));
const w180 = (a: number): number => ((a % 360) + 540) % 360 - 180;

/** great-circle distance (ft) */
export function distFt(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const p1 = lat1 * D2R, p2 = lat2 * D2R, dp = p2 - p1, dl = (lon2 - lon1) * D2R;
  const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R_FT * Math.asin(Math.min(1, Math.sqrt(a)));
}
/** a LATLONALT sim var ({ lat, long }) or null when it does not read as a position */
function lla(name: string): { lat: number; long: number } | null {
  try {
    const v = SimVar.GetSimVarValue(name, 'latlonalt') as unknown as { lat?: number; long?: number } | null;
    if (!v || typeof v !== 'object') { return null; }
    const lat = Number(v.lat), lon = Number(v.long);
    if (!isFinite(lat) || !isFinite(lon) || (Math.abs(lat) < 1e-6 && Math.abs(lon) < 1e-6) || Math.abs(lat) > 90) { return null; }
    return { lat, long: lon };
  } catch (e) { return null; }
}
/** distance (ft) from the aircraft to NAV 1's glideslope (gs = true) or localizer antenna; null when no source gives one */
export function navDistFt(gs: boolean): number | null {
  const p = lla(gs ? 'NAV GS LATLONALT:1' : 'NAV VOR LATLONALT:1');
  if (p) {
    const d = distFt(num('PLANE LATITUDE', 'degrees'), num('PLANE LONGITUDE', 'degrees'), p.lat, p.long);
    if (d > 100 && d < 40 * 6076) { return d; }
  }
  if (num('NAV HAS DME:1', 'bool') > 0.5) { const d = num('NAV DME:1', 'nautical miles') * 6076.12; if (d > 100) { return d; } }
  return null;
}

export interface GsIn { errDeg: number; gsDeg: number; dFt: number; gsKt: number; vs: number; ra: number }
/** glideslope inputs from the sim (NAV 1) */
export function gsInputs(): GsIn {
  const gsDeg = num('NAV RAW GLIDE SLOPE:1', 'degrees') || 3, errDeg = num('NAV GLIDE SLOPE ERROR:1', 'degrees');
  const ra = num('RADIO HEIGHT', 'feet');
  const d = navDistFt(true) ?? Math.max(300, (ra + 40) / Math.tan(Math.max(1, gsDeg + errDeg) * D2R));   // fallback: on the path over flat ground
  return { errDeg, gsDeg, dFt: d, gsKt: Math.max(0, num('GPS GROUND SPEED', 'knots')), vs: num('VERTICAL SPEED', 'feet per minute'), ra };
}
/** height above the beam (ft, + = above) */
export const gsHdev = (x: GsIn): number => x.dFt * (Math.tan((x.gsDeg + x.errDeg) * D2R) - Math.tan(x.gsDeg * D2R));
/** the beam's descent rate at the present ground speed (fpm, negative) */
export const gsPathVs = (x: GsIn): number => -x.gsKt * FPM_PER_KT * Math.tan(x.gsDeg * D2R);

/** GS capture due: closing on the beam within CAP_T s (or within CAP_FT), |e| < CAP_MAX */
export function gsCaptureDue(x: GsIn): boolean {
  if (Math.abs(x.errDeg) > GSL.CAP_MAX) { return false; }
  const h = gsHdev(x), rate = x.vs - gsPathVs(x);                        // fpm, d(hdev)/dt
  if (Math.abs(h) <= GSL.CAP_FT || Math.abs(x.errDeg) <= GSL.CAP_DEG) { return true; }
  return h * rate < 0 && Math.abs(h) <= Math.abs(rate) * GSL.CAP_T / 60;
}

export class GsLaw {
  public cmd = 0; public t = -1; public hdev = 0;
  /** V/S command (fpm, unrounded); restarts at the present V/S when not called for 1 s (or t = -1) */
  public step(now: number, x: GsIn): number {
    const dt = this.t < 0 || now - this.t > 1000 ? -1 : (now - this.t) / 1000;
    this.t = now;
    if (dt < 0) { this.cmd = clamp(x.vs, GSL.VS_MIN, GSL.VS_MAX); }
    this.hdev = gsHdev(x);
    const fade = x.ra >= GSL.FADE0 ? 1 : x.ra <= GSL.FADE1 ? 0 : (x.ra - GSL.FADE1) / (GSL.FADE0 - GSL.FADE1);
    const want = clamp(gsPathVs(x) + clamp(-this.hdev * 60 / GSL.T, -GSL.CORR, GSL.CORR) * fade, GSL.VS_MIN, GSL.VS_MAX);
    if (dt > 0) { const s = GSL.RATE * dt; this.cmd += clamp(want - this.cmd, -s, s); }
    return this.cmd;
  }
}
/** the V/S reference the sim gets (STEP fpm) */
export const vsStep = (v: number): number => { const r = Math.round(Math.abs(v) / GSL.STEP) * GSL.STEP; return r === 0 ? 0 : Math.sign(v) * r; };

export interface LocIn { xtkFt: number; crsDeg: number; trkDeg: number; tasKt: number }
/** v1.83: the localizer's (front) course as a TRUE course, flown against the TRUE ground track.  NAV LOCALIZER is magnetic by the
 *  STATION's declination (NAV MAGVAR, + = west: true = course - NAV MAGVAR, as msfs-sdk APBackCourseDirector), but v0.90 - v1.82
 *  compared it with GPS GROUND MAGNETIC TRACK, i.e. magnetic by the aircraft's present MAGVAR.  The two differ wherever the station's
 *  declination is out of date (KCAE IVYK 6.97 vs 7.63 deg W = 0.66 deg) and the law then settled where atan(xtk / L) cancels it:
 *  L tan(0.66 deg) = 39 ft - the author 2026-11-16 'LOC still hugs the left side' (all four s2 approaches 38-48 ft left in calm air).
 *  Fallback without a localizer course: the course pointer (aircraft magnetic) + MAGVAR (+ = east). */
function locCrs(): number {
  const crs = num('NAV LOCALIZER:1', 'degrees');
  const t = crs > 0 && crs <= 360 ? crs - num('NAV MAGVAR:1', 'degrees') : num('NAV OBS:1', 'degrees') + num('MAGVAR', 'degrees');
  return ((t % 360) + 360) % 360;
}
/** localizer inputs from the sim (NAV 1): cross-track (ft, + right of the course), TRUE course and TRUE ground track (v1.83) */
export function locInputs(): LocIn {
  const re = num('NAV RADIAL ERROR:1', 'degrees'), crs = locCrs();
  const g = navDistFt(true), d = navDistFt(false) ?? (g !== null ? g + 8000 : Math.max(3000, num('RADIO HEIGHT', 'feet') / Math.tan(3 * D2R) + 9000));
  return { xtkFt: d * Math.sin(-re * D2R), crsDeg: crs, trkDeg: num('GPS GROUND TRUE TRACK', 'degrees'), tasKt: Math.max(60, num('AIRSPEED TRUE', 'knots')) };
}
/** v1.75 BC: the localizer flown from its back side (TMJ AFCS 4.2.7: the FGC 'internally reverses the polarity of the course error and
 *  localizer signals', and changes the gain 'since the aircraft now is closer to the localizer antenna by the length of the runway plus
 *  1000 feet').  Course = the front course + 180; cross-track d sin(+re), + = right of the back course (msfs-sdk APBackCourseDirector -
 *  the front course is d sin(-re), APNavDirector: the sim's radial error reads the same way on both sides, so the CDI reverse-senses on
 *  the back course as a real receiver does).  Distance to the antenna: LATLONALT / DME, else the radio height on a 3 deg path that
 *  ends 1,000 ft past the antenna (the back course threshold) - the gain only. */
export function bcInputs(): LocIn {
  const re = num('NAV RADIAL ERROR:1', 'degrees'), crs = locCrs();
  const d = navDistFt(false) ?? Math.max(3000, num('RADIO HEIGHT', 'feet') / Math.tan(3 * D2R) - 1000);
  return { xtkFt: d * Math.sin(re * D2R), crsDeg: (crs + 180) % 360, trkDeg: num('GPS GROUND TRUE TRACK', 'degrees'), tasKt: Math.max(60, num('AIRSPEED TRUE', 'knots')) };
}
/** bank (deg, the sim's sign: + = left) to fly the localizer */
export function locBank(x: LocIn, lim: number): number {
  const cut = Math.min(LOCL.CUT, Math.atan(Math.abs(x.xtkFt) / LOCL.L) / D2R) * Math.sign(x.xtkFt);
  const want = x.crsDeg - cut;                                            // right of the course -> track left of it
  const e = w180(want - x.trkDeg);                                        // + = turn right
  const rate = clamp(e / LOCL.TAU, -3, 3);                                // deg/s
  const v = x.tasKt * 0.514444;                                          // bank for the turn rate at the true airspeed
  return clamp(-Math.atan(rate * D2R * v / 9.80665) / D2R, -lim, lim);
}
