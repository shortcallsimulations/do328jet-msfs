// DO328JET FMS - display formats and CDU entry parsing (FMZ-2000 POM A28-1146-133 sec. 7 / 10 / figures).  Pure functions, no sim access.
export const MSG = {
  INVALID_ENTRY: 'INVALID ENTRY', INVALID_DELETE: 'INVALID DELETE', NOT_IN_DB: 'NOT IN DATA BASE', NOT_AIRPORT: 'NOT AN AIRPORT',
  WPT_NOT_FOUND: 'WAYPOINT NOT FOUND', END_NOT_FOUND: 'ENDING WPT NOT FOUND', FPL_FULL: 'FLIGHT PLAN FULL', NO_INPUT: 'NO INPUT ALLOWED',
  INVALID_DIR: 'INVALID DIRECT TO', NO_PPOS: 'NO PRESENT POSITION', RWY_NOT_FOUND: 'RUNWAY NOT FOUND', PREV_NA: 'PREV NOT ALLOWED',
  LAST_LEG: 'LAST LEG', END_OF_FPL: 'END OF FLIGHT PLAN', ALREADY: 'ALREADY EXISTS', DB_OOD: 'DATA BASE OUT-OF-DATE',
  CERT_CEIL: 'EXCEEDS CERT CEILING', NOT_NAVAID: 'NOT A NAVAID',
  UNABLE_PD: 'UNABLE *PD PLACEMENT', CHECK_PD: 'CHECK *PD PLACEMENT',      // v0.90 place//distance (POM 11-4 / 11-14)
} as const;

const pad = (n: number, w: number): string => { const s = String(Math.abs(Math.round(n))); return (n < 0 ? '-' : '') + '0'.repeat(Math.max(0, w - s.length)) + s; };
export const norm360 = (d: number): number => ((d % 360) + 360) % 360;
/** course 'NNN°' (0 shown as 360 only for runway / track conventions -> here 000 is shown as 360 like the figures' '360°'?  The figures
 *  show 356° and 004°; a course of exactly 0 is printed 360) */
export function fmtCrs(deg: number): string { let d = Math.round(norm360(deg)); if (d === 0) { d = 360; } return pad(d, 3) + '°'; }
/** leg distance: one decimal below 100 NM, integer above (fig 4-13 '33.5NM', '169NM') */
export function fmtDist(nm: number): string { return nm < 99.95 ? nm.toFixed(1) : String(Math.round(nm)); }
/** ETE hh+mm from minutes */
export function fmtEte(min: number): string {
  if (!isFinite(min) || min < 0) { return '--+--'; }
  const m = Math.round(min), h = Math.floor(m / 60);
  return h > 99 ? '99+59' : pad(h, 2) + '+' + pad(m % 60, 2);
}
/** ETA / actual time hhmmZ from seconds since midnight UTC */
export function fmtZulu(sec: number): string {
  if (!isFinite(sec)) { return '----Z'; }
  const m = Math.floor(((sec % 86400) + 86400) % 86400 / 60);
  return pad(Math.floor(m / 60), 2) + pad(m % 60, 2) + 'Z';
}
/** altitude: below 10000 4 digits with leading zero, then 5 digits, FLnnn at / above the transition altitude */
export function fmtAlt(ft: number, transAlt = 18000): string {
  if (!isFinite(ft)) { return '-----'; }
  if (ft >= transAlt) { return 'FL' + pad(Math.round(ft / 100), 3); }
  return ft < 10000 ? pad(ft, 4) : String(Math.round(ft));
}
export function fmtLat(lat: number): string {
  const a = Math.abs(lat), d = Math.floor(a), m = (a - d) * 60;
  let mm = m.toFixed(1); let dd = d; if (parseFloat(mm) >= 60) { mm = '0.0'; dd++; }
  return (lat >= 0 ? 'N' : 'S') + pad(dd, 2) + '°' + (parseFloat(mm) < 10 ? '0' : '') + mm;
}
export function fmtLon(lon: number): string {
  const a = Math.abs(lon), d = Math.floor(a), m = (a - d) * 60;
  let mm = m.toFixed(1); let dd = d; if (parseFloat(mm) >= 60) { mm = '0.0'; dd++; }
  return (lon >= 0 ? 'E' : 'W') + pad(dd, 3) + '°' + (parseFloat(mm) < 10 ? '0' : '') + mm;
}
export function fmtFreqNav(mhz: number): string { return mhz.toFixed(2); }

// ------------------------------------------------------------------------------------------------------------------- parsing
export const isIdent = (s: string): boolean => /^[A-Z0-9]{1,5}$/.test(s);
/** R2 latitude: N / S + 1-2 digits (deg) | 3 digits (DD + tens of minutes) | 4 digits DDMM[.mm] */
export function parseLat(s: string): number | null {
  const m = /^([NS])(\d{1,4})(?:\.(\d{1,2}))?$/.exec(s); if (!m) { return null; }
  const g = m[2]; let d: number, mi: number;
  if (g.length <= 2) { if (m[3]) { return null; } d = +g; mi = 0; }
  else if (g.length === 3) { if (m[3]) { return null; } d = +g.substring(0, 2); mi = +g[2] * 10; }
  else { d = +g.substring(0, 2); mi = +(g.substring(2) + (m[3] ? '.' + m[3] : '')); }
  if (d > 90 || mi >= 60 || (d === 90 && mi > 0)) { return null; }
  return (d + mi / 60) * (m[1] === 'S' ? -1 : 1);
}
/** R3 longitude: E / W + 1-3 digits (deg) | 4 digits (DDD + tens of minutes) | 5 digits DDDMM[.mm] */
export function parseLon(s: string): number | null {
  const m = /^([EW])(\d{1,5})(?:\.(\d{1,2}))?$/.exec(s); if (!m) { return null; }
  const g = m[2]; let d: number, mi: number;
  if (g.length <= 3) { if (m[3]) { return null; } d = +g; mi = 0; }
  else if (g.length === 4) { if (m[3]) { return null; } d = +g.substring(0, 3); mi = +g[3] * 10; }
  else { d = +g.substring(0, 3); mi = +(g.substring(3) + (m[3] ? '.' + m[3] : '')); }
  if (d > 180 || mi >= 60 || (d === 180 && mi > 0)) { return null; }
  return (d + mi / 60) * (m[1] === 'W' ? -1 : 1);
}
/** R4 lat/lon 'N4512.3W12230.4' (optional '/ALT') */
export function parseLatLon(s: string): { lat: number; lon: number; alt?: Cons } | null {
  const [a, alt] = s.split('/');
  const m = /^([NS][\d.]+)([EW][\d.]+)$/.exec(a); if (!m) { return null; }
  const lat = parseLat(m[1]), lon = parseLon(m[2]);
  if (lat === null || lon === null) { return null; }
  if (alt !== undefined) { const c = parseConstraint(alt); if (!c || c.alt === undefined) { return null; } return { lat, lon, alt: c }; }
  return { lat, lon };
}
/** R5 place/bearing/distance 'ABC/090/20' (bearing magnetic unless T), optional '/ALT' */
export function parsePBD(s: string): { place: string; brg: number; isTrue: boolean; dist: number; alt?: Cons } | null {
  const m = /^([A-Z0-9]{1,5})\/(\d{1,3}(?:\.\d)?)(T?)\/(\d{1,4}(?:\.\d)?)(?:\/(.+))?$/.exec(s); if (!m) { return null; }
  const brg = +m[2], dist = +m[4]; if (brg > 360 || dist <= 0 || dist > 9999.9) { return null; }
  let alt: Cons | undefined;
  if (m[5]) { const c = parseConstraint(m[5]); if (!c || c.alt === undefined) { return null; } alt = c; }
  return { place: m[1], brg, isTrue: m[3] === 'T', dist, alt };
}
/** v0.90 place//distance 'DRK//20' (POM 7-18 Procedure 7-1 'VNAV offset', sec. 10 P//D: 0-9999.9 NM, tenths need the decimal), optional
 *  '/ALT' constraint (P//D/ALT) - the *PDxx goes on the flight plan before or after the place depending on where it is line-selected */
export function parsePD(s: string): { place: string; dist: number; alt?: Cons } | null {
  const m = /^([A-Z0-9]{1,5})\/\/(\d{1,4}(?:\.\d)?)(?:\/(.+))?$/.exec(s); if (!m) { return null; }
  const dist = +m[2]; if (dist <= 0 || dist > 9999.9) { return null; }
  let alt: Cons | undefined;
  if (m[3]) { const c = parseConstraint(m[3]); if (!c || c.alt === undefined) { return null; } alt = c; }
  return { place: m[1], dist, alt };
}
/** R7 altitude feet or FLnnn */
export function parseAlt(s: string): number | null {
  let m = /^FL(\d{1,3})$/.exec(s); if (m) { const v = +m[1] * 100; return v <= 60000 ? v : null; }
  m = /^(-?\d{1,5})$/.exec(s); if (m) { const v = +m[1]; return v >= -1300 && v <= 60000 ? v : null; }
  return null;
}
/** constraint at a waypoint (R8): speed 'spd/' and / or altitude with suffix A / B; at least one */
export interface Cons { spd?: number; mach?: number; alt?: number; desc?: 'AT' | 'A' | 'B' }
export function parseConstraint(s: string): Cons | null {
  // v0.71b (the author, 10-16: '/10000' at OMN gave INVALID ENTRY): the speed before the slash is optional ('/10000' = altitude only)
  const m = /^(?:(\d{2,3}|\.\d{1,2})?\/)?((?:FL)?-?\d{1,5}|)([AB]?)$/.exec(s);
  if (!m || (!m[1] && !m[2])) { return null; }
  if (m[3] && !m[2]) { return null; }
  const c: Cons = {};
  if (m[1]) {
    if (m[1][0] === '.') { const v = +('0' + m[1]); if (v < 0.30 || v > 0.95) { return null; } c.mach = v; }
    else { const v = +m[1]; if (v < 75 || v > 450) { return null; } c.spd = v; }
  }
  if (m[2]) { const a = parseAlt(m[2]); if (a === null) { return null; } c.alt = a; c.desc = (m[3] || 'AT') as Cons['desc']; }
  return c;
}
/** R6 airway entries: 'AWY.END', 'START.AWY.END' (single entry), 'AWY.' */
export function parseAirway(s: string): { start?: string; awy: string; end?: string } | null {
  let m = /^([A-Z0-9]{1,5})\.([A-Z0-9]{1,5})\.([A-Z0-9]{1,5})$/.exec(s); if (m) { return { start: m[1], awy: m[2], end: m[3] }; }
  m = /^([A-Z0-9]{1,5})\.([A-Z0-9]{1,5})$/.exec(s); if (m) { return { awy: m[1], end: m[2] }; }
  m = /^([A-Z0-9]{1,5})\.$/.exec(s); if (m) { return { awy: m[1] }; }
  return null;
}
/** R14 UTC 'HHMM' right-aligned */
export function parseUtc(s: string): number | null {
  if (!/^\d{1,4}$/.test(s)) { return null; }
  const v = +s, h = Math.floor(v / 100), m = v % 100; if (h > 23 || m > 59) { return null; }
  return h * 3600 + m * 60;
}
/** 6-character packed ident <-> number for L:vars (base 38: ' ' 0-9 A-Z *) */
const B37 = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ*';
export function packIdent(s: string): number {
  let v = 0; const t = s.toUpperCase().replace(/[^0-9A-Z*]/g, '').substring(0, 6);
  for (let i = 0; i < 6; i++) { v = v * 38 + Math.max(0, B37.indexOf(t[i] || ' ')); } return v;
}
/** v1.54 (the author: "the perf init should pull the tail number from the sim but whatever I type in should be able to change it" + the MFD
 *  FLT ID should match the FMS): tail number for PERF INIT and the MFD FLT ID - up to 7 of ' 0-9A-Z-', packed base 38 (v1.89: into TWO L:vars -
 *  packTail2; the single-variable packTail exceeded the sim's 2^32 L:var write limit) */
const TAIL_CH = ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-';
export function cleanTail(s: string): string { return s.toUpperCase().replace(/[^0-9A-Z-]/g, '').substring(0, 7); }
export function packTail(s: string): number {
  const t = cleanTail(s); let v = 0;
  for (let i = 0; i < 7; i++) { v = v * 38 + Math.max(0, TAIL_CH.indexOf(t[i] || ' ')); } return v;
}
export function unpackTail(v: number): string {
  let s = ''; let n = Math.round(v);
  for (let i = 0; i < 7; i++) { s = TAIL_CH[n % 38] + s; n = Math.floor(n / 38); } return s.trim();
}
/** v1.89 (KCMH-KDCA 2026-11-17: MFD FLT ID N123AZ vs FMS TAIL # N328SC - "I thought this one got fixed"): the sim drops L:var writes of
 *  2^32 - 1 and above (live test: 4,294,967,168 kept, 4,294,967,295 / 5e9 / 2^53 - 1 -> 0), so the one-variable packTail (up to 1.1e11)
 *  never reached the MFD for any tail starting with a letter.  Two variables instead: characters 1-4 (base 38, < 2,085,136) and 5-7
 *  (< 54,872), both far under the limit. */
export const TAIL_SPLIT = 4;
export function packTail2(s: string): [number, number] {
  const t = cleanTail(s);
  const part = (a: number, b: number): number => { let v = 0; for (let i = a; i < b; i++) { v = v * 38 + Math.max(0, TAIL_CH.indexOf(t[i] || ' ')); } return v; };
  return [part(0, TAIL_SPLIT), part(TAIL_SPLIT, 7)];
}
export function unpackTail2(a: number, b: number): string {
  const part = (v: number, k: number): string => { let s = ''; let n = Math.max(0, Math.round(v)); for (let i = 0; i < k; i++) { s = TAIL_CH[n % 38] + s; n = Math.floor(n / 38); } return s; };
  return (part(a, TAIL_SPLIT) + part(b, 7 - TAIL_SPLIT)).replace(/ +/g, ' ').trim();
}
export function unpackIdent(v: number): string {
  let s = ''; let n = Math.round(v);
  for (let i = 0; i < 6; i++) { s = B37[n % 38] + s; n = Math.floor(n / 38); } return s.trim();
}
