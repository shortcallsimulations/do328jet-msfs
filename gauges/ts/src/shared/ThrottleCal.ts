// DO328JET v1.32 - hardware throttle calibration and detent snap (backlog 2026-10-25 'throttle detent snap (EFB throttle calibration)').
// The thrust levers have detents at IDLE / MAX CRUISE / MAX CLIMB / TAKE OFF (TLA 8 / 44 / 52 / 70 deg, TMJ 76 3.3 Fig. 6); the FADEC
// holds a rated N1 exactly at each detent and interpolates between them (FadecLogic leverN1), so a hardware lever a little off a
// detent gives a little off-rating N1.  Here:
//   calibration  per lever, the hardware axis position (0..1) the pilot uses for each detent (EFB Settings > Throttles, 'Set' with
//                the lever in the detent); the axis is mapped piecewise-linearly onto the detents (below IDLE = IDLE, above TAKE OFF =
//                TAKE OFF).  Default: linear (axis 0..1 = IDLE..TAKE OFF, as before v1.32).
//   snap         an axis position within +-snap of a detent (lever travel fraction) is put exactly on it.  Default 2 %.
// Only the hardware axis events go through this (FadecLogic keyEventHandler); the cockpit click spots, the wheel and the increment
// keys keep moving the lever as before.  Stored in DataStorage (KEY, JSON); the EFB bumps SEQ after a change and the systems host
// re-reads it.  The host publishes the last raw axis position per lever (RAW_n, %, -1 = no axis event yet) for the EFB page.
export const THR_TLA = { IDLE: 8, MCR: 44, MCL: 52, TO: 70 } as const;          // = FadecLogic DETENT
const P = (tla: number): number => (tla - THR_TLA.IDLE) / (THR_TLA.TO - THR_TLA.IDLE);
/** lever travel fraction of each detent: IDLE, MAX CRUISE, MAX CLIMB, TAKE OFF */
export const DET_P: readonly number[] = [0, P(THR_TLA.MCR), P(THR_TLA.MCL), 1];
export const DET_NAMES = ['IDLE', 'MAX CRUISE', 'MAX CLIMB', 'TAKE OFF'] as const;
export const THR_CAL = { KEY: 'DO328_THR_CAL', SEQ: 'L:DO328_THR_CAL_SEQ', RAW_1: 'L:DO328_THR_RAW_1', RAW_2: 'L:DO328_THR_RAW_2' } as const;
export const SNAP_STEPS = [0, 0.01, 0.02, 0.04];
export const MIN_GAP = 0.03;                                                     // calibration points at least 3 % of axis travel apart
export interface ThrCal { snap: number; l: number[][] }                         // l[0] / l[1]: axis positions of the 4 detents
export const calDefault = (): ThrCal => ({ snap: 0.02, l: [DET_P.slice(), DET_P.slice()] });
/** a lever's 4 points in order, each at least MIN_GAP apart, inside 0..1 */
export function calValid(c: number[] | undefined): boolean {
  if (!c || c.length !== 4 || c.some(x => typeof x !== 'number' || !isFinite(x) || x < 0 || x > 1)) { return false; }
  for (let i = 1; i < 4; i++) { if (c[i] - c[i - 1] < MIN_GAP) { return false; } }
  return true;
}
export function parseCal(s: string | null | undefined): ThrCal {
  const d = calDefault();
  if (!s) { return d; }
  try {
    const o = JSON.parse(s) as Partial<ThrCal>;
    const snap = typeof o.snap === 'number' && isFinite(o.snap) ? Math.max(0, Math.min(0.1, o.snap)) : d.snap;
    const l = [0, 1].map(i => (o.l && calValid(o.l[i]) ? (o.l[i] as number[]).slice() : d.l[i]));
    return { snap, l };
  } catch (e) { return d; }
}
export const calString = (c: ThrCal): string => JSON.stringify({ snap: c.snap, l: c.l.map(a => a.map(x => Math.round(x * 10000) / 10000)) });
/** hardware axis position h (0..1) -> lever travel (0 IDLE .. 1 TAKE OFF) through the lever's calibration points */
export function calMap(h: number, c: number[]): number {
  if (!calValid(c)) { c = DET_P.slice(); }
  if (h <= c[0]) { return 0; }
  if (h >= c[3]) { return 1; }
  for (let i = 1; i < 4; i++) {
    if (h <= c[i]) { return DET_P[i - 1] + (h - c[i - 1]) / (c[i] - c[i - 1]) * (DET_P[i] - DET_P[i - 1]); }
  }
  return 1;
}
/** a lever travel within +-w of a detent -> the detent */
export function snapDet(p: number, w: number): number {
  if (w <= 0) { return p; }
  let best = p, bd = w;
  for (const d of DET_P) { const e = Math.abs(p - d); if (e <= bd) { bd = e; best = d; } }
  return best;
}
export const axisToLever = (h: number, cal: ThrCal, i: number): number => snapDet(calMap(h, cal.l[i] || DET_P.slice()), cal.snap);
/** the detent a lever travel sits on (exactly, within 0.002), else '' */
export function detentAt(p: number): string { const k = DET_P.findIndex(d => Math.abs(p - d) < 0.002); return k >= 0 ? DET_NAMES[k] : ''; }
