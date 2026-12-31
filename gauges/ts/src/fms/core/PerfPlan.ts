// DO328JET FMS - PERF PLAN predictions and the WIND/TEMP model (FMZ-2000 POM A28-1146-133 p. 5-30..5-34, figs 5-25..5-27; p. 5-10 /
// 5-11 / 5-25 / 5-26 performance methods).  the author 2026-11-18: "After the modeling you can work on the perf plan page".
//
// PERF PLAN shows, for every waypoint of the active flight plan from the FROM waypoint to the destination, the predicted fuel remaining
// and the ETE (cumulative from present position; on the ground from the origin).  No flight plan changes from these pages.
//   CURRENT GS/FF (POM 5-10, 5-26): "time and fuel calculations are based on current conditions only" - the current groundspeed (on the
//     ground the FMS default groundspeed, PLAN_KT 300 - the same INFERRED value the flight plan ETEs use) and the fuel flow FUEL MGT
//     shows (pilot entry or sensed).  Winds / temperatures are not used.
//   PILOT SPD/FF (POM 5-10, 5-25): the PERF INIT speed schedules (climb / cruise / descent CAS-Mach, the speed limit below its altitude)
//     at the VNAV predicted altitudes, the entered + sensed winds and temperatures (WIND/TEMP model below), and the pilot cruise fuel
//     flow with "automatic adjustments for the higher fuel flow in climb".  The adjustment is not given in the POM: [impl] climb FF =
//     CRZ FF x 2.6 at sea level falling to x 1.4 at FL300 and descent FF = CRZ FF x 0.70 - measured on our own flight model
//     (KCMH-KDCA 2026-11-17 recorder: cruise FL310 1,730 lb/h; climb 4,370 / 3,390 / 2,570 lb/h in 3-10 / 10-20 / 20-32 kft;
//     descent ~1,200 lb/h).  INFERRED.
// Fuel: the FMS fuel weight now (FUEL MGT 1L) counted down; the FROM line shows the present fuel and no ETE (fig 5-25).
//
// WIND/TEMP model (POM 5-33 / 5-34):
//   - no entry: zero wind, ISA (+ the sensed blend);
//   - average entry (PERF INIT 4/5 CRZ WINDS / ISA DEV): every waypoint; the wind is ramped down below the entered altitude
//     ([impl] linearly to zero at sea level), constant above it;
//   - entry at a waypoint (WIND/TEMP page): applies to that waypoint and every later one until the next entry; it replaces the average;
//     an entered temperature is kept as its ISA deviation at the entered altitude ([impl]);
//   - sensed (airborne): blended by the distance from the aircraft - 100 % at present position, 50 % at 200 NM, 20 % at 400 NM
//     ([impl] w = 1 / (1 + (d / 200)^2), which gives exactly those three points).
import { LegDefinition } from '@microsoft/msfs-sdk';
import { Perf, Sched, casToMach, schedCas, vmoMmoCas } from './Perf';

export const PP = { PLAN_KT: 300, STEP_NM: 10, MIN_GS: 60, CLB_K0: 2.6, CLB_K30: 1.4, DES_K: 0.70, TROP_FT: 36089 } as const;

/** one waypoint entry on the WIND/TEMP page */
export interface WtEntry { altFt: number; dir: number | null; spd: number | null; tempC: number | null }
/** the wind / temperature at a point: wind direction (deg true, FROM), speed kt, static air temperature deg C, ISA deviation */
export interface Wt { dir: number; spd: number; sat: number; isaDev: number }
/** standard atmosphere temperature (deg C) at pressure altitude h ft */
export function isaC(h: number): number { return h <= PP.TROP_FT ? 15 - 1.98120 * h / 1000 : -56.5; }
/** speed of sound (kt) at static temperature t deg C */
export function aKt(tC: number): number { return 38.967854 * Math.sqrt(Math.max(1, tC + 273.15)); }
/** TAS (kt) from CAS at pressure altitude h and ISA deviation dev */
export function tasOf(cas: number, h: number, dev: number): number { return casToMach(cas, h) * aKt(isaC(h) + dev); }
/** sensed-wind weight at d NM from the aircraft (POM 5-34: 100 % / 50 % at 200 NM / 20 % at 400 NM) */
export function sensedW(dNm: number): number { const x = Math.max(0, dNm) / 200; return 1 / (1 + x * x); }
/** climb fuel flow factor over the cruise fuel flow at altitude h (our flight model, see the header) */
export function clbK(h: number): number { return Math.max(PP.CLB_K30, Math.min(PP.CLB_K0, PP.CLB_K0 - (PP.CLB_K0 - PP.CLB_K30) * h / 30000)); }
const PP_D2R = Math.PI / 180;
function ppWindVec(dir: number, spd: number): [number, number] { return [spd * Math.sin(dir * PP_D2R), spd * Math.cos(dir * PP_D2R)]; }
function ppWindUnvec(x: number, y: number): [number, number] {
  const s = Math.hypot(x, y); if (s < 0.05) { return [0, 0]; }
  return [((Math.atan2(x, y) / PP_D2R) + 360) % 360, s];
}

/** the per-waypoint WIND/TEMP entries, keyed by the leg definition (they follow the leg through plan edits; a deleted leg drops its entry) */
export class WindTemp {
  private readonly map = new WeakMap<LegDefinition, WtEntry>();
  /** a counter for the pages / caches */
  public rev = 0;
  public get(l: LegDefinition): WtEntry | null { return this.map.get(l) || null; }
  public set(l: LegDefinition, e: WtEntry | null): void { if (e) { this.map.set(l, e); } else { this.map.delete(l); } this.rev++; }
  /** the entry in force at plan position k: the entry at k or the last one before it (POM 5-33 'applied forward') */
  public inForce(legs: LegDefinition[], k: number): WtEntry | null {
    for (let i = Math.min(k, legs.length - 1); i >= 0; i--) { const e = this.map.get(legs[i]); if (e) { return e; } }
    return null;
  }
}

export interface WtEnv {
  perf: Perf; wt: WindTemp;
  /** plan legs in order (for 'applied forward') */
  legs: LegDefinition[];
  airborne: boolean; acAltFt: number;
  /** sensed wind (deg true / kt) and static air temperature (deg C) at the aircraft */
  sensed: { dir: number; spd: number; sat: number } | null;
}
/** the blended wind / temperature at plan position k, altitude h, d NM ahead of the aircraft */
export function blendWt(env: WtEnv, k: number, h: number, dNm: number): Wt {
  const pf = env.perf, e = env.wt.inForce(env.legs, k);
  let wx = 0, wy = 0, dev = pf.isa || 0;
  if (e) {
    if (e.dir !== null && e.spd !== null) { [wx, wy] = ppWindVec(e.dir, e.spd); }
    if (e.tempC !== null) { dev = e.tempC - isaC(e.altFt); }
  } else if (pf.wind && pf.wind.spd > 0) {
    const ramp = pf.wind.alt > 0 ? Math.max(0, Math.min(1, h / pf.wind.alt)) : 1;
    [wx, wy] = ppWindVec(pf.wind.dir, pf.wind.spd * ramp);
  }
  if (env.airborne && env.sensed) {
    const w = sensedW(dNm), [sx, sy] = ppWindVec(env.sensed.dir, env.sensed.spd), sdev = env.sensed.sat - isaC(env.acAltFt);
    wx = (1 - w) * wx + w * sx; wy = (1 - w) * wy + w * sy; dev = (1 - w) * dev + w * sdev;
  }
  const [dir, spd] = ppWindUnvec(wx, wy);
  return { dir, spd, sat: isaC(h) + dev, isaDev: dev };
}

/** one PERF PLAN point */
export interface PlanPt {
  index: number; ident: string; leg: LegDefinition; isFrom: boolean; isTo: boolean; isDest: boolean;
  /** distance from present position (from the origin on the ground), NM; null for FROM / unknown */
  cumNm: number | null;
  /** predicted altitude at the waypoint (VNAV), ft; null unknown */
  altFt: number | null;
  /** cumulative ETE, min (null: FROM / not computable) */
  eteMin: number | null;
  /** predicted fuel remaining, lb (null: not computable) */
  fuelLb: number | null;
}
export interface PlanIn {
  mode: 'GSFF' | 'SPDFF';
  pts: { index: number; ident: string; leg: LegDefinition; isFrom: boolean; isTo: boolean; isDest: boolean; cumNm: number | null; crsTrue: number | null; altFt: number | null }[];
  fuelLb: number | null;
  /** FUEL MGT fuel flow (lb/h) - CURRENT GS/FF */
  ffLbh: number;
  gs: number; airborne: boolean; acAltFt: number;
  /** origin / start altitude when the first point has no prediction (ft) */
  startAltFt: number;
  /** cruise altitude for points without a prediction (ft) */
  crzAltFt: number | null;
  env: WtEnv;
}
/** the PERF PLAN predictions */
export function perfPlan(x: PlanIn): PlanPt[] {
  const out: PlanPt[] = [];
  const pf = x.env.perf;
  let t = 0, fuel = x.fuelLb, prevNm = 0, prevAlt = x.airborne ? x.acAltFt : x.startAltFt;
  for (const p of x.pts) {
    const base: PlanPt = { index: p.index, ident: p.ident, leg: p.leg, isFrom: p.isFrom, isTo: p.isTo, isDest: p.isDest, cumNm: p.cumNm, altFt: p.altFt, eteMin: null, fuelLb: null };
    if (p.isFrom) { base.fuelLb = fuel; out.push(base); continue; }
    if (p.cumNm === null || fuel === null) { out.push(base); continue; }
    const legNm = Math.max(0, p.cumNm - prevNm);
    const alt1 = p.altFt !== null ? p.altFt : x.crzAltFt !== null ? x.crzAltFt : prevAlt;
    if (x.mode === 'GSFF') {
      const gs = x.airborne ? Math.max(x.gs, PP.MIN_GS) : PP.PLAN_KT;
      const dt = legNm / gs;                                                   // h
      t += dt; fuel = Math.max(0, fuel - Math.max(0, x.ffLbh) * dt);
    } else {
      const n = Math.max(1, Math.ceil(legNm / PP.STEP_NM)), ds = legNm / n;
      const phase = alt1 > prevAlt + 200 ? 'CLB' : alt1 < prevAlt - 200 ? 'DES' : 'CRZ';
      const sch: Sched = phase === 'CLB' ? pf.climb : phase === 'DES' ? pf.descent : pf.cruise;
      for (let k = 0; k < n; k++) {
        const fr = (k + 0.5) / n, h = Math.max(0, prevAlt + (alt1 - prevAlt) * fr), dAhead = prevNm + ds * (k + 0.5);
        let cas = schedCas(sch, h);
        if (pf.spdLim && h < pf.spdLim.alt) { cas = Math.min(cas, pf.spdLim.cas); }
        cas = Math.min(cas, vmoMmoCas(h));
        const w = blendWt(x.env, p.index, h, dAhead);
        const tas = tasOf(cas, h, w.isaDev);
        const crs = p.crsTrue !== null ? p.crsTrue : 0;
        const hw = p.crsTrue !== null ? w.spd * Math.cos((w.dir - crs) * PP_D2R) : 0;   // headwind component (+ = against)
        const gs = Math.max(PP.MIN_GS, tas - hw);
        const ff = pf.crzFf * (phase === 'CLB' ? clbK(h) : phase === 'DES' ? PP.DES_K : 1);
        const dt = ds / gs; t += dt; fuel = Math.max(0, fuel - ff * dt);
      }
    }
    base.eteMin = t * 60; base.fuelLb = fuel; out.push(base);
    prevNm = p.cumNm; prevAlt = alt1;
  }
  return out;
}
