// DO328JET - TCAS II shared definitions (traffic + weather build, 2026-10-09; the author: 'Traffic + weather').  No msfs-sdk import here: the
// PFD / MFD / RMU / systems gauges and the benches use it.  The TCAS computer itself (RT-910, msfs-sdk Tcas) runs in the FMS gauge
// (fms/tcas/TcasComputer.ts).
// Sources: TMJ 34 Navigation ch. 13 (TCAS: 13.4 RMU operation, 13.5 indications - Table 6 symbols, data tags, TA / RA logic, Figs. 59
// / 60 / 61, 13.5.9 test), QRH 11-11 (TCAS OFF white on PFD and MFD, TCAS FAIL), FAA 'Introduction to TCAS II Version 7' (RA types,
// aural messages, inhibits).  INFERRED / ESTIMATED items are marked where they are used.

/** L:vars written by the TCAS computer (FMS gauge) and the controls that feed it */
export const TC = {
  /** 0 no power, 1 standby (RMU STANDBY / ATC ON / ATC ALT: 'TCAS OFF'), 2 TA ONLY, 3 TA/RA, 4 TEST, 5 FAIL */
  MODE: 'L:DO328_TCAS_MODE',
  /** RA guidance on the PFD VSI (Fig. 60), fpm: red below RED_LO, red above RED_HI, green GRN_LO..GRN_HI (equal = none) */
  RA: 'L:DO328_TCAS_RA', RED_LO: 'L:DO328_TCAS_RED_LO', RED_HI: 'L:DO328_TCAS_RED_HI', GRN_LO: 'L:DO328_TCAS_GRN_LO', GRN_HI: 'L:DO328_TCAS_GRN_HI',
  /** number of TA / RA intruders (TCAS ALRT lamps, MFD) */
  TA_N: 'L:DO328_TCAS_TA_N', RA_N: 'L:DO328_TCAS_RA_N',
  /** aural request: clip index (TCAS_VOICE order, 1-based) + a sequence number that changes with every request (AuralLogic plays it) */
  VOICE: 'L:DO328_TCAS_VOICE', VSEQ: 'L:DO328_TCAS_VSEQ',
  /** counter: + 1 starts the self test (RMU TST with the cursor in the ATC / TCAS windows, MFD TEST menu TCAS) */
  TEST_N: 'L:DO328_TCAS_TEST_N',
  /** 1 = the MFDs show the self-test pattern (Fig. 61; not during the power-on self test) */
  TEST_MFD: 'L:DO328_TCAS_TEST_MFD',
  /** EFB test intruder: write a scenario number (TEST_SCEN), 0 = remove */
  SIM: 'L:DO328_TCAS_SIM',
  /** TCAS ALRT switch-light lamps (main panel, both sides) */
  ALRT: 'L:DO328_LT_TCAS_ALRT',
} as const;
/** per display side (1 = LH: RMU 1 / MFD 1, 2 = RH): RMU TCAS DSPY window ALT REL / FL and the surveillance window; MFD DISPLAY TCAS */
export const tcAlt = (s: number): string => `L:DO328_TCAS_ALT_${s}`;          // 0 REL, 1 FL
export const tcBand = (s: number): string => `L:DO328_TCAS_BAND_${s}`;        // 0 NORMAL, 1 ABOVE, 2 BELOW
export const tcDsp = (s: number): string => `L:DO328_MFD${s}_TCAS`;           // 1 = TA TCAS display on (power-up default off, 13.5.9.2)
/** TCAS ALRT switch-light pushed (counter per side; the MFD pops TCAS up at 10 NM in MAP when its display is off, 13.5.5.1 a) */
export const tcAlrtPush = (s: number): string => `L:DO328_TCAS_ALRT_N_${s}`;

export const TMODE = { NOPWR: 0, STBY: 1, TAONLY: 2, TARA: 3, TEST: 4, FAIL: 5 } as const;
/** surveillance windows (13.4.3.5): NORMAL +-2700 ft, ABOVE +7000 / -2700, BELOW +2700 / -7000 */
export const BAND_WIN: [number, number][] = [[2700, -2700], [7000, -2700], [2700, -7000]];
export const BAND_TXT = ['NORMAL', 'ABOVE', 'BELOW'];

/** traffic message to the MFDs (map bus 'do328_tcas' + data store fallback) */
export interface TcasTgt {
  /** position (deg), true altitude (ft), pressure altitude (ft, for ALT FL tags) */
  lat: number; lon: number; alt: number; palt: number;
  /** ft relative to own aircraft (+ above), fpm, kt, deg true */
  rel: number; vs: number; gs: number; trk: number;
  /** 0 other traffic, 1 proximate, 2 TA, 3 RA */
  lvl: number;
}
export interface TcasPub { seq: number; t: number; mode: number; tgts: TcasTgt[] }
export const MAP_TCAS = 'do328_tcas', STORE_TCAS = 'DO328_TCAS_TGTS';
export const LVL = { OT: 0, PA: 1, TA: 2, RA: 3 } as const;

/** TCAS self test (13.5.9.1): 'TCAS TEST', test pattern 8 s, 'TCAS PASS'; RA 3 o'clock 2 NM +200 ft level, TA 9 o'clock 2 NM -300 ft
 *  climbing, PA 33 deg right 3.6 NM -1100 ft descending (the TMJ prints '3. nm' - 3.6 INFERRED), non-threat 33.75 deg left 3.25 NM
 *  +2000 ft level */
export const TEST_MS = 8000;
export const TEST_PATTERN: { brg: number; nm: number; rel: number; vs: number; lvl: number }[] = [
  { brg: 90, nm: 2, rel: 200, vs: 0, lvl: 3 }, { brg: 270, nm: 2, rel: -300, vs: 1000, lvl: 2 },
  { brg: 33, nm: 3.6, rel: -1100, vs: -1000, lvl: 1 }, { brg: -33.75, nm: 3.25, rel: 2000, vs: 0, lvl: 0 },
];
/** test pattern RA bands (13.5.9.1 d: 'don't descend, and don't climb > 2000 ft/min'; the green 0..2000 band is INFERRED from 'red and
 *  green resolution advisory') */
export const TEST_BANDS = { redLo: 0, redHi: 2000, grnLo: 0, grnHi: 2000 };

// ------------------------------------------------------------------------------------------------ resolution advisories
/** msfs-sdk TcasResolutionAdvisoryType values (strings) with sense, corrective flag and the vertical-speed limits (fpm) of each type */
interface RaDef { up: boolean; corr: boolean; min: number; max: number; cross?: boolean }
export const RA_DEFS: Record<string, RaDef> = {
  Climb: { up: true, corr: true, min: 1500, max: 2000 },
  CrossingClimb: { up: true, corr: true, min: 1500, max: 2000, cross: true },
  MaintainClimb: { up: true, corr: true, min: 1500, max: 4400 },
  CrossingMaintainClimb: { up: true, corr: true, min: 1500, max: 4400, cross: true },
  IncreaseClimb: { up: true, corr: true, min: 2500, max: 3000 },
  ReversalClimb: { up: true, corr: true, min: 1500, max: 2000 },
  ReduceDescent: { up: true, corr: true, min: 0, max: Infinity },
  DoNotDescend0: { up: true, corr: false, min: 0, max: Infinity },
  DoNotDescend500: { up: true, corr: false, min: -500, max: Infinity },
  DoNotDescend1000: { up: true, corr: false, min: -1000, max: Infinity },
  DoNotDescend1500: { up: true, corr: false, min: -1500, max: Infinity },
  DoNotDescend2000: { up: true, corr: false, min: -2000, max: Infinity },
  Descend: { up: false, corr: true, min: -2000, max: -1500 },
  CrossingDescend: { up: false, corr: true, min: -2000, max: -1500, cross: true },
  MaintainDescend: { up: false, corr: true, min: -4400, max: -1500 },
  CrossingMaintainDescend: { up: false, corr: true, min: -4400, max: -1500, cross: true },
  IncreaseDescend: { up: false, corr: true, min: -3000, max: -2500 },
  ReversalDescend: { up: false, corr: true, min: -2000, max: -1500 },
  ReduceClimb: { up: false, corr: true, min: -Infinity, max: 0 },
  DoNotClimb0: { up: false, corr: false, min: -Infinity, max: 0 },
  DoNotClimb500: { up: false, corr: false, min: -Infinity, max: 500 },
  DoNotClimb1000: { up: false, corr: false, min: -Infinity, max: 1000 },
  DoNotClimb1500: { up: false, corr: false, min: -Infinity, max: 1500 },
  DoNotClimb2000: { up: false, corr: false, min: -Infinity, max: 2000 },
};
export const NO_RED_LO = -99999, NO_RED_HI = 99999;
export interface RaBands { redLo: number; redHi: number; grnLo: number; grnHi: number }
/** VSI bands for the primary (+ secondary) RA (Fig. 60): red over the vertical speeds to avoid on the opposite side of the sense, green
 *  'fly-to' band for a corrective RA.  An open-ended corrective band (REDUCE DESCENT / REDUCE CLIMB: 'vs >= 0') is drawn 500 fpm wide
 *  (INFERRED). */
export function raBands(primary: string | null, secondary: string | null): RaBands {
  const b: RaBands = { redLo: NO_RED_LO, redHi: NO_RED_HI, grnLo: 0, grnHi: 0 };
  for (const t of [primary, secondary]) {
    const d = t ? RA_DEFS[t] : undefined; if (!d) { continue; }
    if (d.up) { b.redLo = Math.max(b.redLo, d.min); } else { b.redHi = Math.min(b.redHi, d.max); }
    if (d.corr && t === primary) {
      if (d.up) { b.grnLo = d.min; b.grnHi = isFinite(d.max) ? d.max : d.min + 500; }
      else { b.grnHi = d.max; b.grnLo = isFinite(d.min) ? d.min : d.max - 500; }
    }
  }
  return b;
}

/** TCAS voice clips (shared/AuralTable ids) in request-index order (TC.VOICE = index + 1) */
export const TCAS_VOICE = ['R_TRAFFIC', 'R_CLIMB', 'R_DESCEND', 'R_CLIMB_X', 'R_DESCEND_X', 'R_CLIMB_NOW', 'R_DESCEND_NOW', 'R_INC_CLIMB',
  'R_INC_DESCENT', 'R_MAINTAIN', 'R_MAINTAIN_X', 'R_ADJUST', 'R_MONITOR', 'R_CLEAR', 'R_TEST', 'R_PASS', 'R_FAIL'];
/** aural message for a change of the primary RA (TCAS II v7.0): initial / strengthening / reversal messages by type; a corrective RA
 *  weakening to a preventive one = 'ADJUST VERTICAL SPEED, ADJUST'; RA removed = 'CLEAR OF CONFLICT'.  Null = no new message. */
export function raAural(prev: string | null, next: string | null): string | null {
  const p = prev && prev !== 'Clear' ? prev : null, n = next && next !== 'Clear' ? next : null;
  if (p === n) { return null; }
  if (!n) { return p ? 'R_CLEAR' : null; }
  const pd = p ? RA_DEFS[p] : undefined, nd = RA_DEFS[n];
  if (!nd) { return null; }
  if (pd && pd.corr && !nd.corr) { return 'R_ADJUST'; }
  const M: Record<string, string> = {
    Climb: 'R_CLIMB', CrossingClimb: 'R_CLIMB_X', MaintainClimb: 'R_MAINTAIN', CrossingMaintainClimb: 'R_MAINTAIN_X', IncreaseClimb: 'R_INC_CLIMB',
    ReversalClimb: 'R_CLIMB_NOW', ReduceDescent: 'R_ADJUST',
    Descend: 'R_DESCEND', CrossingDescend: 'R_DESCEND_X', MaintainDescend: 'R_MAINTAIN', CrossingMaintainDescend: 'R_MAINTAIN_X',
    IncreaseDescend: 'R_INC_DESCENT', ReversalDescend: 'R_DESCEND_NOW', ReduceClimb: 'R_ADJUST',
  };
  return M[n] || (nd.corr ? null : 'R_MONITOR');
}

/** data tag text (13.5.4): ALT REL '+03' / '-11' (hundreds of feet, two digits, sign), ALT FL three digits (hundreds of feet) */
export function tagText(rel: number, palt: number, fl: boolean): string {
  if (fl) { return String(Math.max(0, Math.round(palt / 100))).padStart(3, '0'); }
  const h = Math.round(Math.abs(rel) / 100); return (rel >= 0 ? '+' : '-') + String(Math.min(99, h)).padStart(2, '0');
}
/** vertical trend arrow: climbing / descending faster than 500 fpm */
export const trendOf = (vs: number): number => vs > 500 ? 1 : vs < -500 ? -1 : 0;

/** EFB test intruders (sim aid, not a TCAS function): spawned relative to the own aircraft when selected */
export interface TestScen { name: string; brg: number; nm: number; rel: number; trkRel: number; gs: number; vs: number }
export const TEST_SCEN: TestScen[] = [
  { name: 'HEAD-ON LEVEL', brg: 0, nm: 7, rel: 0, trkRel: 180, gs: 250, vs: 0 },
  { name: 'CROSSING 600 BELOW CLIMBING', brg: 50, nm: 6, rel: -600, trkRel: -90, gs: 280, vs: 800 },
  { name: 'DESCENDING ONTO US', brg: -20, nm: 6, rel: 1500, trkRel: 160, gs: 230, vs: -1500 },
  { name: 'PROXIMATE PARALLEL', brg: 60, nm: 3, rel: 800, trkRel: 0, gs: -1, vs: 0 },
];
