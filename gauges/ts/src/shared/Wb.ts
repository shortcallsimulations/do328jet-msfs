// DO328JET - weight & balance model (v0.45, EFB 'W&B' app; the FMS PERF INIT uplink).  All weights in lb, arms in Dornier STA metres.
// Sources: TCDS EASA.A.096 (328-300 'Basic': max ramp 15 350 / MTOW 15 200 / MLW 14 090 / MZFW 12 610 kg; aft hold 750 kg, overhead bins
// 157 kg; 33 seats max); datum STA 0 / LEMAC STA 9.378 / MAC 2.037 m (Airframe Dimensions + W&B manual extract 'Shoring Weighing.pdf');
// empty weight / CG, fuel and crew as msfs/make_cfg.py (empty CG and the CG limits ESTIMATED - the AFM envelope page 02-03-00 p.4 is not
// in hand); seat arms measured on the cabin model (seat front + 0.40 m, ESTIMATED occupant CG).
// Payload stations = msfs/positions.py P['stations'] order (index = PAYLOAD STATION WEIGHT:<idx>, 1-based); the bench checks the match.

export const LEMAC = 9.378, MAC = 2.037, LB_KG = 0.45359237;
export const pctMac = (sta: number): number => (sta - LEMAC) / MAC * 100;
export const EMPTY = { lb: 20090, sta: 9.887 + 0.20 * 0.3048 };            // make_cfg empty_weight / empty_weight_cg_position z -0.20 ft
export const LIMITS = {
  mrw: 33841, mtow: 33510, mlw: 31063, mzfw: 27800,                       // TCDS 'Basic' (lb)
  fuelGal: 1199.8, hold: 1653, bins: 347, seats: 31,
  fwd: 10, aft: 36,                                                       // % MAC - ESTIMATED (make_cfg cg_forward_limit / cg_aft_limit)
};
export const FUEL_STA = 10.15;                                             // wing tank group centroid (positions.py, ESTIMATED)
export const HOLD_STA = 16.60, BINS_STA = 9.53;

/** v1.17 cabin layouts (the author 2026-10-24: 30 / 31 / 32 seats, default today's 31).  EFB option (Settings > Aircraft, W&B app);
 *  L:DO328_CABIN_LAYOUT 0 = 31, 1 = 30, 2 = 32 (CabinLogic restores it from DataStorage at start; the model shows the layout's LH seats,
 *  PSUs and row placards).  RH: 10 doubles in every layout.
 *    31  LH 11 singles: rows 1-7 at 30 in, rows 8-11 aft of the Type III exit at 31 in
 *    30  LH 10 singles: rows 1-6 at 36 in (row 6 = the 31-layout row 7 seat unit), rows 7-10 = the 31-layout rows 8-11
 *    32  LH rows 1-10 as the 31 layout + an aft LH DOUBLE (row 11) beside the lavatory (FCOM 32-seat plan)
 *  Seat ids name the model's seat units: L02B-L05B = the 30-layout rows 2-5, L11A / L11B = the double (A window, B aisle, as the RH
 *  doubles here; the PSU reading lights of the double are L11W / L11A - window / aisle - like the RH PSUs). */
export type Layout = 30 | 31 | 32;
export const LAYOUTS: Layout[] = [30, 31, 32];
export const layoutCode = (lay: Layout): number => (lay === 30 ? 1 : lay === 32 ? 2 : 0);
export const layoutOf = (code: number): Layout => { const c = Math.round(code || 0); return c === 1 ? 30 : c === 2 ? 32 : 31; };
export const isLayout = (v: unknown): v is Layout => v === 30 || v === 31 || v === 32;
/** cabin seat: STA of the occupant CG (seat front + 0.42 m, ESTIMATED), payload zone 0..3, display row, window seat */
export interface Seat { id: string; sta: number; zone: number; side: 'L' | 'R'; row: number; win: boolean }
const L_STA = [6.714, 7.476, 8.238, 9.000, 9.762, 10.524, 11.286, 12.594, 13.383, 14.173, 14.969];
const R_STA = [5.897, 6.693, 7.496, 8.279, 9.075, 9.871, 10.660, 11.450, 12.253, 13.049];
const B_STA = [7.628, 8.543, 9.457, 10.372];                                // 30 layout rows 2-5: fronts 7.208 ... 9.952 (36 in from row 1)
const zoneOf = (row: number): number => (row <= 3 ? 0 : row <= 6 ? 1 : row <= 9 ? 2 : 3);
const pad = (k: number): string => String(k).padStart(2, '0');
function buildSeats(lay: Layout): Seat[] {
  const L = (id: string, sta: number, row: number, win = true): Seat => ({ id, sta, zone: zoneOf(row), side: 'L', row, win });
  const l31 = L_STA.map((sta, i) => L(`L${pad(i + 1)}`, sta, i + 1));
  const lh = lay === 30 ? [l31[0], ...B_STA.map((sta, k) => L(`L${pad(k + 2)}B`, sta, k + 2)), ...L_STA.slice(6).map((sta, k) => L(`L${pad(k + 7)}`, sta, k + 6))]
    : lay === 32 ? [...l31.slice(0, 10), L('L11A', L_STA[10], 11, true), L('L11B', L_STA[10], 11, false)] : l31;
  return ([] as Seat[]).concat(lh, ...R_STA.map((sta, i) => (['A', 'B'] as const).map(w => ({
    id: `R${pad(i + 1)}${w}`, sta, zone: zoneOf(i + 1), side: 'R' as const, row: i + 1, win: w === 'A' }))));
}
const SEAT_SETS: Record<Layout, Seat[]> = { 30: buildSeats(30), 31: buildSeats(31), 32: buildSeats(32) };
/** the seats of a layout (LH first, then RH aisle / window pairs) */
export const seatsFor = (lay?: Layout): Seat[] => SEAT_SETS[isLayout(lay) ? lay : 31];
export const seatCount = (lay?: Layout): number => seatsFor(lay).length;
/** the default (31) layout - the payload zone arms (STATIONS, aircraft.cfg) are this layout's zone centroids in every layout */
export const SEATS: Seat[] = SEAT_SETS[31];

/** payload stations, in the cfg order */
export interface Station { key: string; name: string; sta: number }
export const STATIONS: Station[] = [
  { key: 'CA', name: 'Captain', sta: 3.84 }, { key: 'FO', name: 'First officer', sta: 3.84 }, { key: 'FA', name: 'Flight attendant', sta: 5.10 },
  { key: 'Z1', name: 'Passengers rows 1-3 (9 seats)', sta: zoneSta(0) }, { key: 'Z2', name: 'Passengers rows 4-6 (9 seats)', sta: zoneSta(1) },
  { key: 'Z3', name: 'Passengers rows 7-9 (9 seats)', sta: zoneSta(2) }, { key: 'Z4', name: 'Passengers rows 10-11 (4 seats)', sta: zoneSta(3) },
  { key: 'HOLD', name: 'Aft baggage (max 1653 lb)', sta: HOLD_STA }, { key: 'BINS', name: 'Overhead bins (max 347 lb)', sta: BINS_STA },
  { key: 'OBS', name: 'Observer', sta: 4.72 },
];
export function zoneSta(z: number): number {
  const s = SEATS.filter(x => x.zone === z); return Math.round(s.reduce((a, x) => a + x.sta, 0) / s.length * 1000) / 1000;
}

export interface Load {
  layout?: Layout;                       // v1.17 cabin layout (missing = 31)
  seats: boolean[];                      // seatsFor(layout) order
  paxWt: number; bagWt: number; bags: number; cargo: number; bins: number;
  crew: { ca: number; fo: number; fa: number; obs: number };
  fuel: number;                          // lb in the tanks (ramp)
  taxi: number; trip: number | null;     // from the OFP (trip null = no landing weight)
}
export const defaultLoad = (lay: Layout = 31): Load => ({
  layout: lay, seats: seatsFor(lay).map(() => false), paxWt: 190, bagWt: 30, bags: 0, cargo: 0, bins: 0, crew: { ca: 190, fo: 190, fa: 190, obs: 0 },
  fuel: 3000, taxi: 200, trip: null,
});

/** v1.17: passenger weight on the four zone stations (Z1-Z4, arms = the 31-layout zone centroids in aircraft.cfg) carrying the passengers'
 *  exact moment in every layout: the zone sums, then weight shifted between two stations (neighbours first) until the moment matches;
 *  integer lb with the total kept (largest remainder).  Before v1.17 each passenger sat on its zone's arm - exact only for a full cabin. */
export function paxStations(S: Seat[], seats: boolean[], wt: number): number[] {
  const arm = [0, 1, 2, 3].map(z => STATIONS[3 + z].sta), w = [0, 0, 0, 0]; let m = 0;
  S.forEach((s, i) => { if (seats[i]) { w[s.zone] += wt; m += wt * s.sta; } });
  let dM = m - w.reduce((a, x, k) => a + x * arm[k], 0);
  for (const [i, j] of [[1, 2], [0, 1], [2, 3], [0, 2], [1, 3], [0, 3]]) {
    if (Math.abs(dM) < 1e-6) { break; }
    const span = arm[j] - arm[i];
    if (dM > 0) { const d = Math.min(w[i], dM / span); w[i] -= d; w[j] += d; dM -= d * span; } else { const d = Math.min(w[j], -dM / span); w[j] -= d; w[i] += d; dM += d * span; }
  }
  const tot = Math.round(w.reduce((a, x) => a + x, 0)), fl = w.map(Math.floor);
  let rest = tot - fl.reduce((a, x) => a + x, 0);
  w.map((x, k) => [x - Math.floor(x), k]).sort((a, b) => b[0] - a[0]).forEach(([, k]) => { if (rest > 0) { fl[k]++; rest--; } });
  return fl;
}

export interface Check { key: string; label: string; ok: boolean; value: number; limit: number }
export interface Point { lb: number; mac: number }
export interface WbResult {
  pax: number; paxLb: number; holdLb: number; payload: number;
  dow: Point; zfw: Point; ramp: Point; tow: Point; lw: Point | null;
  stationLb: number[];                   // per STATIONS entry, for PAYLOAD STATION WEIGHT
  checks: Check[]; ok: boolean;
}

export function compute(l: Load): WbResult {
  let m = EMPTY.lb * EMPTY.sta, w = EMPTY.lb;
  const add = (lb: number, sta: number): void => { w += lb; m += lb * sta; };
  const st = STATIONS.map(() => 0);
  const crew = [l.crew.ca, l.crew.fo, l.crew.fa];
  crew.forEach((lb, i) => { add(lb, STATIONS[i].sta); st[i] = lb; });
  add(l.crew.obs, STATIONS[9].sta); st[9] = l.crew.obs;
  const dow: Point = { lb: w, mac: pctMac(m / w) };
  let pax = 0;
  const S = seatsFor(l.layout);
  S.forEach((s, i) => { if (l.seats[i]) { pax++; add(l.paxWt, s.sta); } });
  paxStations(S, l.seats, l.paxWt).forEach((lb, z) => { st[3 + z] = lb; });          // v1.17: zone stations carry the exact moment
  const holdLb = l.bags * l.bagWt + l.cargo;
  add(holdLb, HOLD_STA); st[7] = holdLb;
  add(l.bins, BINS_STA); st[8] = l.bins;
  const zfw: Point = { lb: w, mac: pctMac(m / w) };
  const at = (fuel: number): Point => ({ lb: zfw.lb + fuel, mac: pctMac((m + fuel * FUEL_STA) / (zfw.lb + fuel)) });
  const ramp = at(l.fuel), towFuel = Math.max(0, l.fuel - l.taxi), tow = at(towFuel);
  const lw = l.trip !== null ? at(Math.max(0, towFuel - l.trip)) : null;
  const L = LIMITS, cg = (p: Point): boolean => p.mac >= L.fwd - 1e-9 && p.mac <= L.aft + 1e-9;
  const checks: Check[] = [
    { key: 'zfw', label: 'Zero fuel weight', ok: zfw.lb <= L.mzfw, value: zfw.lb, limit: L.mzfw },
    { key: 'tow', label: 'Takeoff weight', ok: tow.lb <= L.mtow, value: tow.lb, limit: L.mtow },
    { key: 'ramp', label: 'Ramp weight', ok: ramp.lb <= L.mrw, value: ramp.lb, limit: L.mrw },
    { key: 'hold', label: 'Aft hold', ok: holdLb <= L.hold, value: holdLb, limit: L.hold },
    { key: 'bins', label: 'Overhead bins', ok: l.bins <= L.bins, value: l.bins, limit: L.bins },
    { key: 'cgz', label: 'CG at ZFW', ok: cg(zfw), value: zfw.mac, limit: zfw.mac < L.fwd ? L.fwd : L.aft },
    { key: 'cgt', label: 'CG at takeoff', ok: cg(tow), value: tow.mac, limit: tow.mac < L.fwd ? L.fwd : L.aft },
  ];
  if (lw) {
    checks.splice(2, 0, { key: 'lw', label: 'Landing weight', ok: lw.lb <= L.mlw, value: lw.lb, limit: L.mlw });
    checks.push({ key: 'cgl', label: 'CG at landing', ok: cg(lw), value: lw.mac, limit: lw.mac < L.fwd ? L.fwd : L.aft });
  }
  return { pax, paxLb: pax * l.paxWt, holdLb, payload: zfw.lb - dow.lb, dow, zfw, ramp, tow, lw, stationLb: st.map(x => Math.round(x)), checks, ok: checks.every(c => c.ok) };
}

/** seat n passengers, keeping the passenger centroid on the full-cabin centroid (greedy, deterministic) */
export function autoSeat(nPax: number, lay?: Layout): boolean[] {
  const S = seatsFor(lay);
  return seatToward(nPax, S.reduce((a, s) => a + s.sta, 0) / S.length, S);
}

/** seat n passengers with their centroid as near the target STA as the greedy pick gets (a target outside the cabin fills from that end) */
function seatToward(nPax: number, target: number, S: Seat[]): boolean[] {
  const nn = Math.max(0, Math.min(S.length, Math.round(nPax)));
  const on = S.map(() => false); let sum = 0;
  for (let k = 0; k < nn; k++) {
    let best = -1, bestErr = Infinity;
    S.forEach((s, i) => {
      if (on[i]) { return; }
      const err = Math.abs((sum + s.sta) / (k + 1) - target) + i * 1e-6;          // tie-break: forward seats first
      if (err < bestErr) { bestErr = err; best = i; }
    });
    on[best] = true; sum += S[best].sta;
  }
  return on;
}

/** smallest distance (% MAC) of the ZFW, takeoff and landing CG to the CG limits (negative = outside) */
export function cgMargin(r: WbResult): number {
  const pts = r.lw ? [r.zfw, r.tow, r.lw] : [r.zfw, r.tow];
  return Math.min(...pts.map(p => Math.min(p.mac - LIMITS.fwd, LIMITS.aft - p.mac)));
}

/** v0.84 (the author 2026-10-19, KCVG-KCLE test: 20 passengers + 20 bags came out aft of the limit, 'Re-seat option should do this
 *  automatically'): seat n passengers for the whole load.  The even spread (autoSeat) stays when every CG point - ZFW, takeoff and,
 *  with a trip fuel, landing - is at least CG_MARGIN % MAC inside the limits.  Otherwise the passengers move forward (or aft) only as
 *  far as that margin needs; when the cabin cannot give the margin, the seating with the most margin is used. */
export const CG_MARGIN = 5;
export function seatForCg(l: Load, nPax: number): boolean[] {
  const S = seatsFor(l.layout);
  const even = autoSeat(nPax, l.layout), nn = even.filter(v => v).length;
  const marginOf = (seats: boolean[]): number => cgMargin(compute({ ...l, seats }));
  const m0 = marginOf(even);
  if (nn === 0 || m0 >= CG_MARGIN) { return even; }
  const cen = (seats: boolean[]): number => S.reduce((a, s, i) => a + (seats[i] ? s.sta : 0), 0) / nn;
  const c0 = cen(even), sta = S.map(s => s.sta).sort((a, b) => a - b);
  const lo = sta[0] - 1, hi = sta[sta.length - 1] + 1;                       // past both ends: the greedy fills from that end
  let fit: boolean[] | null = null, fitD = Infinity, best = even, bestM = m0;
  for (let k = 0; k <= 240; k++) {
    const s = seatToward(nn, lo + (hi - lo) * k / 240, S), m = marginOf(s), d = Math.abs(cen(s) - c0);
    if (m >= CG_MARGIN && d < fitD) { fit = s; fitD = d; }
    if (m > bestM + 1e-9) { best = s; bestM = m; }
  }
  return fit || best;
}

/** v1.17: the load moved to another cabin layout - the same number of passengers (up to the new seat count) seated for the CG */
export function withLayout(l: Load, lay: Layout): Load {
  const n = l.seats.filter(v => v).length, out: Load = { ...l, layout: lay, seats: seatsFor(lay).map(() => false) };
  out.seats = seatForCg(out, Math.min(n, seatCount(lay)));
  return out;
}

/** live load from the sim's payload stations (lb) + fuel (lb) */
export function fromStations(stationLb: number[], fuelLb: number): Point & { zfw: Point } {
  let m = EMPTY.lb * EMPTY.sta, w = EMPTY.lb;
  STATIONS.forEach((s, i) => { const lb = stationLb[i] || 0; w += lb; m += lb * s.sta; });
  const zfw = { lb: w, mac: pctMac(m / w) };
  return { lb: w + fuelLb, mac: pctMac((m + fuelLb * FUEL_STA) / (w + fuelLb)), zfw };
}
