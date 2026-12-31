// DO328JET take-off and landing data (v0.55, 2026-10-11; the author: 'V-speeds would be good. I wish I had better performance data' + the
// Eurocontrol J328 performance-database page, screenshots).  No AFM speed or field-length charts are available, so this is a model built
// from the few documented numbers, every one cross-checked against another source.  Pure functions (EFB Performance app, bench).
//
//   stall      VSR = sqrt(2 W g / (rho0 S CLmax)) with S = 430.5 ft2 (TCDS) and CLmax per flap:
//              32: 2.62  TMJ AFCS Table 14 (FWC stall reference) - FlightGlobal flight test flaps 32 + gear pusher 80.5 kt at ~11,200 kg
//                        gives 80.4 kt with it.
//              20: 2.21  Table 14, and the QRH's minimum approach speed for a flaps-20 landing, VREF(32) + 10 kt, gives 2.20.
//              12: 1.88  from the QRH's VREF(32) + 20 kt for flaps 12 (INFERRED: VREF(f) = 1.23 VSR(f), QRH p.4197).
//               0: 1.62  from the QRH's flapless VREF(32) + 30 kt (INFERRED) - FlightGlobal clean pusher 103 kt at ~11,200 kg (1.60).
//   take-off   V2 = 1.20 VSR(T/O flaps): calibrated on Eurocontrol V2 135 kt (MTOW 15,660 kg, flaps 12 - 133.6 here) and FlightGlobal
//              VR 117 kt at 12,500 kg (117.5 here); VR = V2 - 4 kt (FlightGlobal).  V2 >= 1.1 VMCA, VR >= 1.05 VMCA, V1 >= VMCG with
//              VMCA 96 / VMCG 90 kt ESTIMATED (no source).  V1 = VR dry, VR - 6 wet (ESTIMATED).  VSEC = 1.25 VSR clean (final-segment /
//              flaps-up climb speed - INFERRED meaning of the EICAS REF DATA 'VSEC', ESTIMATED factor), at least V2 + 10.
//   landing    VREF = 1.23 VSR(landing flaps) (QRH 'Determine VREF = 1.23 VSR for the FLAP condition').  APP = VREF + half the steady
//              headwind + the gust, 5 to 20 kt (ESTIMATED - the QRH only says 'APPR/LDG SPEED').  Eurocontrol Vat 115 kt = VREF(32) at
//              ~14,600 kg here (typical landing weights 13-14 t give 107-111 kt): within the sources' rounding.
//   distances  ESTIMATED scaling of the Eurocontrol figures (take-off 1,300 m at MTOW, landing 1,200 m - taken as the factored dry
//              landing distance at MLW 14,090 kg, sea level ISA): take-off ~ W^2 / (sigma x thrust ratio), landing ~ W / sigma; wind 50 %
//              headwind / 150 % tailwind credit on the ground speed, slope, wet x1.12 / x1.15, flaps 20 x0.88 (T/O) / x1.19 (landing).
//   N1         take-off N1 = (97.0 + 0.75 % per 1,000 ft pressure altitude) x sqrt(theta) up to the flat-rate corner ISA+15 (ESTIMATED),
//              then -0.1 % per C: the sim gives 97.0 % at sea level ISA and 98.8 % at 2,040 ft ISA+4 with the levers in the T/O detent
//              (ftrec 2026-10-08, 98.7 here); FlightGlobal 'T/O power 102.8 % N1' at 15,000 ft (102.5 here).
export const TOLD = {
  S_M2: 430.5 * 0.09290304, RHO0: 1.225, G: 9.80665, KT: 1.943844, LB_KG: 0.45359237,
  CL: { 0: 1.62, 12: 1.88, 20: 2.21, 32: 2.62 } as Record<number, number>,
  K_V2: 1.20, DV_R: 4, K_REF: 1.23, K_SEC: 1.25, WET_V1: 6,
  VMCG: 90, VMCA: 96,
  MTOW_REF_KG: 15660, TOFL_REF_M: 1300, MLW_REF_KG: 14090, LDR_REF_M: 1200,
  N1_SL: 97.0, N1_PER_KFT: 0.75, N1_CORNER_ISA: 15, N1_HOT: 0.1, N1_MAX: 105,
  TAILWIND_MAX: 10,                    // kt - usual transport-category limit (ESTIMATED, no AFM)
} as const;

export interface Atmos { paFt: number; isaC: number; isaDev: number; delta: number; theta: number; sigma: number }
/** pressure altitude, ISA deviation and the density ratio at a field (elevation ft, QNH hPa, OAT C) */
export function atmos(elevFt: number, qnhHpa: number, oatC: number): Atmos {
  const paFt = elevFt + (1013.25 - qnhHpa) * 27.3;
  const isaC = 15 - 1.98 * paFt / 1000;
  const delta = Math.pow(Math.max(0.2, 1 - 6.8756e-6 * paFt), 5.2559);
  const theta = (oatC + 273.15) / 288.15;
  return { paFt, isaC, isaDev: oatC - isaC, delta, theta, sigma: delta / theta };
}
/** VSR (KCAS) for a weight (kg) and flap setting */
export function vsr(wKg: number, flaps: number): number {
  const cl = TOLD.CL[flaps] || TOLD.CL[0];
  return Math.sqrt(2 * wKg * TOLD.G / (TOLD.RHO0 * TOLD.S_M2 * cl)) * TOLD.KT;
}
/** wind components on a runway (true wind from, true runway course): head + / tail -, cross (+ from the right) */
export function windComp(windFromT: number, kt: number, crsT: number): { head: number; cross: number } {
  const a = (windFromT - crsT) * Math.PI / 180;
  return { head: kt * Math.cos(a), cross: kt * Math.sin(a) };
}
/** take-off N1 for the field (pressure altitude ft, OAT C) */
export function toN1(paFt: number, oatC: number): number {
  const isa = 15 - 1.98 * paFt / 1000, corner = isa + TOLD.N1_CORNER_ISA, t = Math.min(oatC, corner);
  let n = (TOLD.N1_SL + TOLD.N1_PER_KFT * Math.max(0, paFt) / 1000) * Math.sqrt((t + 273.15) / 288.15);
  if (oatC > corner) { n -= TOLD.N1_HOT * (oatC - corner); }
  return Math.min(TOLD.N1_MAX, Math.round(n * 10) / 10);
}
const groundWind = (v: number, head: number): number => { const h = head >= 0 ? 0.5 * head : 1.5 * head; return Math.pow(Math.max(0.3, (v - h) / v), 2); };

export interface Field { elevFt: number; qnhHpa: number; oatC: number; windFromT: number; windKt: number; gustKt?: number; crsT: number; lenM: number; slopePct: number; wet: boolean }
export interface ToResult {
  v1: number; vr: number; v2: number; vsec: number; n1: number; flaps: number;
  head: number; cross: number; atm: Atmos;
  reqM: number; availM: number; rwyLimit: boolean; maxWLb: number; vmcLimited: boolean; tailLimit: boolean;
}
export interface LdgResult {
  vref: number; vapp: number; n1: number; flaps: number; head: number; cross: number; atm: Atmos;
  reqM: number; availM: number; rwyLimit: boolean; maxWLb: number; tailLimit: boolean;
}

/** take-off speeds, N1 and field length (weight lb, flaps 12 / 20) */
export function takeoff(wLb: number, flaps: number, f: Field): ToResult {
  const T = TOLD, wKg = wLb * T.LB_KG, fl = flaps === 20 ? 20 : 12;
  const v2s = Math.round(T.K_V2 * vsr(wKg, fl)), v2min = Math.ceil(1.1 * T.VMCA);
  const v2 = Math.max(v2s, v2min);
  const vr = Math.max(v2 - T.DV_R, Math.ceil(1.05 * T.VMCA));
  const v1 = Math.max(T.VMCG, Math.min(vr, f.wet ? vr - T.WET_V1 : vr));
  const vsec = Math.max(Math.round(T.K_SEC * vsr(wKg, 0)), v2 + 10);
  const atm = atmos(f.elevFt, f.qnhHpa, f.oatC);
  const { head, cross } = windComp(f.windFromT, f.windKt, f.crsT);
  const thrust = Math.pow(atm.delta, 0.8) * (atm.isaDev > T.N1_CORNER_ISA ? Math.max(0.6, 1 - 0.012 * (atm.isaDev - T.N1_CORNER_ISA)) : 1);
  const base = T.TOFL_REF_M * Math.pow(wKg / T.MTOW_REF_KG, 2) / (atm.sigma * thrust);
  const reqM = Math.round(base * (fl === 20 ? 0.88 : 1) * groundWind(v2, head) * (1 + 0.06 * f.slopePct) * (f.wet ? 1.12 : 1));
  const maxWLb = Math.round(wLb * Math.sqrt(f.lenM / Math.max(1, reqM)));
  return { v1, vr, v2, vsec, n1: toN1(atm.paFt, f.oatC), flaps: fl, head, cross, atm, reqM, availM: Math.round(f.lenM), rwyLimit: reqM > f.lenM,
    maxWLb, vmcLimited: v2s < v2min, tailLimit: head < -T.TAILWIND_MAX };
}
/** landing speeds, go-around N1 and landing distance required (weight lb, flaps 20 / 32) */
export function landing(wLb: number, flaps: number, f: Field): LdgResult {
  const T = TOLD, wKg = wLb * T.LB_KG, fl = flaps === 20 ? 20 : 32;
  const vref = Math.round(T.K_REF * vsr(wKg, fl));
  const atm = atmos(f.elevFt, f.qnhHpa, f.oatC);
  const { head, cross } = windComp(f.windFromT, f.windKt, f.crsT);
  const add = Math.max(5, Math.min(20, Math.round(Math.max(0, head) / 2 + (f.gustKt || 0))));
  const vapp = vref + add;
  const reqM = Math.round(T.LDR_REF_M * (wKg / T.MLW_REF_KG) / atm.sigma * (fl === 20 ? 1.19 : 1) * groundWind(vapp, head)
    * Math.pow(vapp / (vref + 5), 2) * (1 - 0.04 * f.slopePct) * (f.wet ? 1.15 : 1));
  const maxWLb = Math.round(wLb * f.lenM / Math.max(1, reqM));
  return { vref, vapp, n1: toN1(atm.paFt, f.oatC), flaps: fl, head, cross, atm, reqM, availM: Math.round(f.lenM), rwyLimit: reqM > f.lenM, maxWLb,
    tailLimit: head < -T.TAILWIND_MAX };
}

/** METAR wind / temperature / QNH (dddssGggKT or VRB, TT/DD with M for minus, Qnnnn hPa or Annnn inHg x100) */
export function parseMetar(m: string): { windFromT?: number; windKt?: number; gustKt?: number; oatC?: number; qnhHpa?: number } {
  const o: { windFromT?: number; windKt?: number; gustKt?: number; oatC?: number; qnhHpa?: number } = {};
  const w = /\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS)\b/.exec(m);
  if (w) { const k = w[4] === 'MPS' ? 1.943844 : 1; o.windFromT = w[1] === 'VRB' ? 0 : +w[1]; o.windKt = Math.round(+w[2] * k); if (w[3]) { o.gustKt = Math.max(0, Math.round(+w[3] * k) - o.windKt); } }
  const t = /\s(M?\d{2})\/(M?\d{2})?\s/.exec(m + ' ');
  if (t) { o.oatC = parseInt(t[1].replace('M', '-'), 10); }
  const q = /\bQ(\d{4})\b/.exec(m), a = /\bA(\d{4})\b/.exec(m);
  if (q) { o.qnhHpa = +q[1]; } else if (a) { o.qnhHpa = Math.round(+a[1] / 100 * 33.8639); }
  return o;
}

// ------------------------------------------------------------------------------------------------ runway data (FMS gauge -> EFB)
/** the EFB asks the FMS gauge (which has the sim's facility data) for an airport's runways: request 'seq|IDENT' ('seq|*' = nearest) */
export const RWY_REQ = 'DO328_PERF_RWYREQ', RWY_ANS = 'DO328_PERF_RWYS';
export interface PerfRwy { id: string; crsT: number; lenM: number; ldaM: number; elevFt: number; slope: number; ils?: string }
/** v0.84: the sim's weather at an airport = its METAR from the sim (FMS gauge FacilityLoader.getMetar), wind TRUE, gust = increment */
export interface PerfWx { windFromT?: number; windKt?: number; gustKt?: number; oatC?: number; qnhHpa?: number; metar: string; t: number }
export interface PerfApt { seq: number; ident: string; name: string; elevFt: number; rwys: PerfRwy[]; err?: string; lat?: number; lon?: number; wx?: PerfWx }
/** v0.84: the sim's METAR object (msfs-sdk Metar, structural) -> PerfWx.  windSpeedUnits 0 kt / 1 m/s / 2 km/h; missing fields fall back to
 *  the METAR text */
export function metarToWx(m: { windDir?: number; windSpeed?: number; gust?: number; windSpeedUnits?: number; vrb?: boolean; temp?: number;
  altimeterQ?: number; altimeterA?: number; metarString?: string }, t: number): PerfWx {
  const txt = (m.metarString || '').trim(), k = m.windSpeedUnits === 1 ? 1.943844 : m.windSpeedUnits === 2 ? 0.539957 : 1;
  const o: PerfWx = { metar: txt, t }, p = parseMetar(txt);
  if (m.windSpeed !== undefined) { o.windKt = Math.round(m.windSpeed * k); o.windFromT = m.windDir !== undefined && !m.vrb ? Math.round(m.windDir) % 360 : 0;
    o.gustKt = m.gust !== undefined ? Math.max(0, Math.round(m.gust * k) - o.windKt) : 0; }
  else if (p.windKt !== undefined) { o.windKt = p.windKt; o.windFromT = p.windFromT; o.gustKt = p.gustKt || 0; }
  o.oatC = m.temp !== undefined ? Math.round(m.temp) : p.oatC;
  o.qnhHpa = m.altimeterQ !== undefined ? Math.round(m.altimeterQ) : m.altimeterA !== undefined ? Math.round(m.altimeterA * 33.8639) : p.qnhHpa;
  return o;
}
