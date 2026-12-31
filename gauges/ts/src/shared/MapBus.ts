// DO328JET - FMS -> MFD map link (FMS build 2, MFD MAP / PLAN formats, 2026-10-08).
// The FMS gauge owns the flight plan; the two MFDs are separate VCockpit instruments.  The FMS publishes a compact display model of
// the plan (legs from the FROM waypoint on, each with its fix, constraint, distance and its computed path sampled to lat / lon points)
// on an msfs-sdk EventBus with the flow-event sync (`new EventBus(true)`, EventBusFlowEventSync - LaunchFlowEvent between views), cached
// so an MFD that starts later gets the last plan on its resync request.  v0.27a had dropped the default (GenericDataListener) sync after
// its ready callback raced the listener registration in the sim; the flow-event sync registers nothing.
// The MFDs send one event back: CURSOR XFER (designator position or waypoint ident into the CDU scratchpad).
// (no msfs-sdk import here: the MFD page and its headless bench use the types without the SDK)

/** leg flags */
export const LF = { MISSED: 1, DISC: 2, RWY: 4, APT: 8, HOLD: 16, NOSYM: 32, HDGSEL: 64 } as const;   // v0.85c HDGSEL: FLY HDG SEL leg (no path / symbol)

export interface DispLeg {
  /** waypoint ident ('' = none) */
  id: string;
  /** global index in the active flight plan (designator scroll survives re-publishing) */
  gi: number;
  /** fix (leg termination), deg */
  lat: number; lon: number;
  /** LF bits */
  f: number;
  /** altitude constraint: ft (alt), sdk AltitudeRestrictionType (ad: 0 none, 1 AT, 2 AT OR ABOVE, 3 AT OR BELOW, 4 BETWEEN), upper (alt2) */
  alt: number; alt2: number; ad: number;
  /** leg length incl. turn transitions, NM */
  d: number;
  /** computed path, flat [lat, lon, lat, lon ...] (5 decimals); empty = no path */
  p: number[];
  /** FMS build 3: VNAV predicted altitude at the fix, ft (0 = none) */
  pa?: number;
}
export interface DispPlan {
  /** increments on every publish */
  seq: number;
  /** index (into legs) of the active TO leg, -1 = none */
  act: number;
  legs: DispLeg[];
  /** plan exists and the position is initialised */
  valid: boolean;
  /** FMS build 3: top of descent / climb [lat, lon, NM along the plan from the aircraft, altitude ft] */
  tod?: number[]; toc?: number[];
  /** lateral offset, NM (+ right); drawn up to legs[offEnd] (-1 = to the end) */
  off?: number; offEnd?: number;
  /** alternate route (not yet active), flat lat / lon */
  alt?: number[];
}
export interface MapXfer { n: number; text: string }
export interface MapEvents {
  do328_map_fpl: DispPlan;
  do328_map_xfer: MapXfer;
}
export const MAP_FPL = 'do328_map_fpl', MAP_XFER = 'do328_map_xfer';

// Fallback transport (first sim test of the flow-event bus): the same JSON in the sim's data store (SetStoredData / GetStoredData,
// shared by all gauges), written by the FMS with every publish and read by the MFDs when the bus has been silent for 5 s; XFER
// likewise ('n|text').
declare function GetStoredData(k: string): string | null;
declare function SetStoredData(k: string, v: string): void;
export const STORE_FPL = 'DO328_MAP_FPL', STORE_XFER = 'DO328_MAP_XFER';
export function storeSet(k: string, v: string): void { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } }
export function storeGet(k: string): string { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } }


/** CURSOR XFER text: FMZ lat / lon entry 'N4512.3W12230.4' (R4) */
export function fmtLatLonEntry(lat: number, lon: number): string {
  const part = (v: number, h: string, dd: number): string => {
    const a = Math.abs(v); let d = Math.floor(a), m = Math.round((a - d) * 600) / 10;
    if (m >= 60) { m = 0; d++; }
    return h + String(d).padStart(dd, '0') + (m < 10 ? '0' : '') + m.toFixed(1);
  };
  return part(lat, lat >= 0 ? 'N' : 'S', 2) + part(lon, lon >= 0 ? 'E' : 'W', 3);
}
