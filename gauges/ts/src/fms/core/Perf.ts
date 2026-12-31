// DO328JET FMS - performance initialisation, 'basic perf' (FMS build 3, 2026-10-09; the author: 'VNAV + basic perf').
// FMZ-2000 POM sec. 5 (spec_H 6.0-6.9): methods CURRENT GS/FF (default) and PILOT SPD/FF - FULL PERF needs the aircraft data base and
// learned data the 328JET installation does not have here (PERF MODE shows INSUFFICIENT LEARNED DATA, PERF-1).  The speed schedules
// set the FMS speed command to the flight director (VNAV VFLCH, SPD CMD); they are not used for fuel / time predictions (5-26).
// PERF INIT is complete once TAIL #, INIT CRZ ALT, BOW, CARGO and PASS are in (and CRZ FF with PILOT SPD/FF); CONFIRM INIT then makes
// VNAV available (VN-4, PERF-2).  Values are retained between flights (PERF-3) except fuel / cargo / passengers.
// 328JET schedule defaults (no AFM speed tables here; OQ-7) from the profile the author sent (2026-10-09, 'the best I can do for
// performance right now'): initial climb 160 KIAS (-> DEPARTURE speed limit 160 kt / 2500 ft AGL / 4.0 NM), enroute climb 200-220 KIAS
// -> Mach 0.52-0.56 (CLIMB 210/.56), long-range cruise 370-375 KTAS at FL310 = M0.63, high-speed cruise M0.66 at FL280 (CRUISE 280/.63),
// cruise fuel flow 1800-2200 lb/h (PILOT SPD/FF default 2000).  ESTIMATED: DESCENT 270/.64/3.0 deg, APPROACH CLEAN 200, 15 NM, FLAPS
// 12 / 20 / 32 = 180 / 160 / 130, GO-AROUND CLEAN 200, FLAPS 12 / 20 / 32 = 130 (V2 122-128) / 130 / 130.  Limits: EASA TCDS A.096
// (Vmo 270 to 8000 ft, 300 from 10 000 ft; Mmo 0.66; ceiling 31 000 ft).
import { Store } from './Store';

export interface Sched { cas: number; mach: number }
export type PerfMode = 'GSFF' | 'SPDFF';
const KEY = 'DO328_FMS_PERF';
/** v0.70 (the author 2026-10-14, 'Use the FL350 option'): the TCDS 35,000 ft option - as the aircraft.cfg (ui_certified_ceiling) and the
 *  CPCS (AirModel CPCS_FL350) already have it; the basic aircraft is 31,000 ft */
export const CEILING = 35000;

/** standard atmosphere pressure ratio (h ft, troposphere + isothermal layer) */
export function delta(h: number): number {
  return h <= 36089 ? Math.pow(1 - 6.87559e-6 * h, 5.25588) : 0.22336 * Math.exp(-(h - 36089) / 20806);
}
/** CAS (kt) -> Mach at pressure altitude h */
export function casToMach(cas: number, h: number): number {
  const qc = Math.pow(1 + 0.2 * Math.pow(cas / 661.47, 2), 3.5) - 1;
  return Math.sqrt(5 * (Math.pow(qc / delta(h) + 1, 2 / 7) - 1));
}
/** Mach -> CAS (kt) at pressure altitude h */
export function machToCas(m: number, h: number): number {
  const qc = (Math.pow(1 + 0.2 * m * m, 3.5) - 1) * delta(h);
  return 661.47 * Math.sqrt(5 * (Math.pow(qc + 1, 2 / 7) - 1));
}
/** 328JET Vmo (KIAS) - TCDS A.096 */
export function vmo(h: number): number { return h <= 8000 ? 270 : h >= 10000 ? 300 : 270 + (h - 8000) / 2000 * 30; }
export const MMO = 0.66;
/** the lower of Vmo and Mmo, as CAS */
export function vmoMmoCas(h: number): number { return Math.min(vmo(h), machToCas(MMO, h)); }
/** the schedule's active value as CAS: the CAS or the Mach that gives the lower TAS (SPD-4) */
export function schedCas(s: Sched, h: number): number { return s.mach > 0 ? Math.min(s.cas, machToCas(s.mach, h)) : s.cas; }
/** Mach active (above the crossover altitude) */
export function schedIsMach(s: Sched, h: number): boolean { return s.mach > 0 && machToCas(s.mach, h) < s.cas; }

export class Perf {
  public mode: PerfMode = 'GSFF';
  /** pilot-entered TAIL # ('' = none); v1.54: the sim's ATC ID (simTail) is the default, the entry overrides it until the next aircraft
   *  load (no longer stored) */
  public tail = '';
  public simTail = '';
  public climb: Sched = { cas: 210, mach: 0.56 };
  public cruise: Sched = { cas: 280, mach: 0.63 };
  public descent: Sched = { cas: 270, mach: 0.64 };
  public angle = 3.0;
  public crzFf = 2000;
  public dep = { spd: 160, agl: 2500, nm: 4.0 };
  public app = { clean: 200, dist: 15, first: true, f: [180, 160, 130] };
  public ga = { clean: 200, f: [130, 130, 130] };
  public transAlt = 18000;
  public spdLim: { cas: number; alt: number } | null = { cas: 250, alt: 10000 };
  public initCrz: number | null = null;
  public isa = 0;
  public wind: { dir: number; spd: number; alt: number } | null = null;
  /** v0.84 (the author 2026-10-19: 'put in cruise winds and altitude in any order'): a cruise wind entered at 3L before its altitude -
   *  held here with box prompts at 3R (FMZ-2000 POM: 'When the cruise wind is entered at 3L, prompts are displayed at 3R'), and
   *  only becomes the cruise wind once the altitude is in */
  public windPend: { dir: number; spd: number } | null = null;
  public bow: number | null = null;
  public fuel: number | null = null;              // pilot fuel entry (null = gauge)
  public cargo: number | null = null;
  public pax: number | null = null;
  public paxWt = 170;
  public confirmed = false;
  /** active cruise altitude (PERF-9: follows the selector up) */
  public crzAlt: number | null = null;
  /** fields the pilot entered (large font) */
  public readonly entered = new Set<string>();
  public onChange: () => void = () => { /* */ };

  constructor(private readonly persist = true) { if (persist) { this.load(); } }

  public complete(): boolean {
    return !!this.tailId() && this.initCrz !== null && this.bow !== null && this.cargo !== null && this.pax !== null && (this.mode !== 'SPDFF' || this.crzFf > 0);
  }
  /** v1.54: TAIL # in use - the pilot's entry, else the sim's ATC ID */
  public tailId(): string { return this.tail || this.simTail; }
  /** VNAV / speed command available (VN-4) */
  public ok(): boolean { return this.confirmed && this.complete(); }
  /** a change that de-initialises (PERF-4) or any edit after CONFIRM INIT that leaves it incomplete */
  public changed(): void {
    if (!this.complete()) { this.confirmed = false; }
    if (this.initCrz !== null && (this.crzAlt === null || !this.confirmed)) { this.crzAlt = this.initCrz; }
    if (this.persist) { this.save(); }
    this.onChange();
  }
  public grossLb(fuelGauge: number): number | null {
    if (this.bow === null || this.cargo === null || this.pax === null) { return null; }
    return this.bow + (this.fuel ?? fuelGauge) + this.cargo + this.pax * this.paxWt;
  }
  /** approach / go-around speed for the flap handle index (0 clean, 1 = 12, 2 = 20, 3 = 32) - entries 5-74 are VREF + n (no VREF: + 120, ESTIMATED) */
  public appSpd(flapIdx: number, ga: boolean, vref = 0): number {
    const t = ga ? this.ga : this.app;
    const v = flapIdx <= 0 ? t.clean : t.f[Math.min(2, flapIdx - 1)];
    return v < 75 ? (vref > 0 ? vref : 120) + v : v;
  }
  // ------------------------------------------------------------------------------------------------------------- persistence
  private save(): void {
    Store.setJson(KEY, {
      mode: this.mode, climb: this.climb, cruise: this.cruise, descent: this.descent, angle: this.angle, crzFf: this.crzFf,
      dep: this.dep, app: this.app, ga: this.ga, transAlt: this.transAlt, spdLim: this.spdLim, initCrz: this.initCrz, isa: this.isa,
      bow: this.bow, paxWt: this.paxWt, entered: [...this.entered].filter(k => ['fuel', 'cargo', 'pax', 'tail'].indexOf(k) < 0),
    });
  }
  private load(): void {
    const j = Store.json<Record<string, unknown>>(KEY, {});
    const a = this as unknown as Record<string, unknown>;
    for (const k of ['mode', 'climb', 'cruise', 'descent', 'angle', 'crzFf', 'dep', 'app', 'ga', 'transAlt', 'spdLim', 'initCrz', 'isa', 'bow', 'paxWt']) {
      if (j[k] !== undefined) { a[k] = j[k]; }
    }
    if (Array.isArray(j.entered)) { for (const k of j.entered as string[]) { if (k !== 'tail') { this.entered.add(k); } } }
    this.crzAlt = this.initCrz;
  }
}
