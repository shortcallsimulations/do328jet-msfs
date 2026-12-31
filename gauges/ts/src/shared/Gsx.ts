// DO328JET - GSX Pro ground services integration (v0.49; the author: 'Is GSX integration something you can do for ground services' / 'Yes, I
// own it').  Two interfaces, both documented by FSDreamTeam in the GSX Pro manual on the author's PC (GSX_manual_MSFS.pdf, v4.0.x):
//   * the GSX L:vars ('DEVELOPERS - Interfacing with GSX', pp. 106-110) - service states, passenger / cargo progress, the doors GSX
//     waits for, the refuelling hose.  The systems host (systems/GsxLogic.ts) uses only these, so loading and doors work without the EFB.
//   * the Couatl Remote API v2 (pp. 265-291): a WebSocket on 127.0.0.1:8744 with the service board, the live GSX menu, prompts and
//     commands.  The EFB 'Ground' app (efb/apps/GsxApp.ts, efb/gsx/GsxClient.ts) draws its own iPad-style UI from it.
// Everything here is built from the manual's tables; no GSX code is used or copied.
import { STATIONS, Load, paxStations, seatsFor } from './Wb';

/** GSX L:vars (manual pp. 106-110, 136) */
export const GSXV = {
  COUATL: 'L:FSDT_GSX_COUATL_STARTED',
  DEBOARD: 'L:FSDT_GSX_DEBOARDING_STATE', CATER: 'L:FSDT_GSX_CATERING_STATE', REFUEL: 'L:FSDT_GSX_REFUELING_STATE',
  BOARD: 'L:FSDT_GSX_BOARDING_STATE', DEPART: 'L:FSDT_GSX_DEPARTURE_STATE', DEICE: 'L:FSDT_GSX_DEICE_STATE',
  NUMPAX: 'L:FSDT_GSX_NUMPASSENGERS',                                       // write: the passenger count GSX boards / deboards
  PAX_B: 'L:FSDT_GSX_NUMPASSENGERS_BOARDING', PAX_D: 'L:FSDT_GSX_NUMPASSENGERS_DEBOARDING',
  PAX_B_TOT: 'L:FSDT_GSX_NUMPASSENGERS_BOARDING_TOTAL', PAX_D_TOT: 'L:FSDT_GSX_NUMPASSENGERS_DEBOARDING_TOTAL',   // across several buses
  CARGO_B_PCT: 'L:FSDT_GSX_BOARDING_CARGO_PERCENT', CARGO_D_PCT: 'L:FSDT_GSX_DEBOARDING_CARGO_PERCENT',
  NUMPILOTS: 'L:FSDT_GSX_NUMPILOTS', NUMCREW: 'L:FSDT_GSX_NUMCREW',
  CREW_NOT_BOARDING: 'L:FSDT_GSX_CREW_NOT_BOARDING', CREW_NOT_DEBOARDING: 'L:FSDT_GSX_CREW_NOT_DEBOARDING',
  PILOTS_ON: 'L:FSDT_GSX_PILOTS_ON_BOARD', CREW_ON: 'L:FSDT_GSX_CREW_ON_BOARD',
  FUELHOSE: 'L:FSDT_GSX_FUELHOSE_CONNECTED', FUEL_COUNTER: 'L:FSDT_GSX_FUEL_COUNTER',
  EXIT1: 'L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE', SERVICE1: 'L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE', CARGO1: 'L:FSDT_GSX_AIRCRAFT_CARGO_1_TOGGLE',
  FROZEN: 'L:FSDT_VAR_Frozen', BYPASS_PIN: 'L:FSDT_GSX_BYPASS_PIN',
  SET_DETECT_CUST_REFUEL: 'L:FSDT_GSX_SET_DETECT_CUST_REFUEL', SET_PROGRESS_REFUEL: 'L:FSDT_GSX_SET_PROGRESS_REFUEL',
} as const;

/** service state (manual p. 106; Remote API App. A adds 7 = completing) */
export const GS = { AVAILABLE: 1, NOT_AVAILABLE: 2, BYPASSED: 3, REQUESTED: 4, PERFORMING: 5, COMPLETED: 6, COMPLETING: 7 } as const;

/** our own keys: EFB <-> systems host */
export const GSX_KEYS = { CFG: 'DO328_GSX_CFG', PLAN: 'DO328_GSX_PLAN' } as const;
export const GSXL = {
  FUELING: 'L:DO328_GSX_FUELING',        // host: 0 idle, 1 waiting for the truck, 2 pumping, 3 complete / stopped, 4 nothing to load, 5 valve fault
  FUEL_TGT: 'L:DO328_GSX_FUEL_TGT',      // host: target = the refuel preselect (lb)
  FUEL_REQ: 'L:DO328_GSX_FUEL_REQ',      // EFB: 1 start now, 2 stop (the host clears it)
} as const;
export const REFUEL_GPM = 132;           // pressure refuelling rate, US gal/min = 500 l/min (F-FU p19; v0.51 - was 100 ESTIMATED)

/** the doors GSX can ask for, in our door / interactive point order (Doors.ts DOOR_LIST, flight_model.cfg interactive_point.n) */
export const GSX_DOORS = [
  { v: GSXV.EXIT1, ip: 0, lvar: 'L:DO328_DOOR_MAIN', label: 'Main entrance door' },
  { v: GSXV.SERVICE1, ip: 1, lvar: 'L:DO328_DOOR_SERVICE', label: 'Service door' },
  { v: GSXV.CARGO1, ip: 2, lvar: 'L:DO328_DOOR_BAGGAGE', label: 'Baggage door' },
];

export interface GsxCfg {
  on: boolean; port: number;             // EFB: connect to the Remote API
  payload: boolean;                      // host: boarding / deboarding fill the payload stations from the W&B loadsheet
  fuel: boolean; autoFuel: boolean;      // host: the GSX truck pumps to the W&B block fuel; start when the hose is on
  doors: boolean;                        // host: open / close the doors GSX waits for
  banners: boolean; follow: boolean;     // EFB: GSX messages as banners; show the GSX menu page when GSX asks something
}
export const defaultGsxCfg = (): GsxCfg => ({ on: true, port: 8744, payload: true, fuel: true, autoFuel: true, doors: true, banners: true, follow: true });
export function readGsxCfg(raw: string): GsxCfg {
  const d = defaultGsxCfg(); if (!raw) { return d; }
  try { const j = JSON.parse(raw) as Partial<GsxCfg>; return { ...d, ...j }; } catch (e) { return d; }
}

/** what GSX loads: the W&B loadsheet in boarding order */
export interface GsxPlan {
  n: number;
  pax: number; paxWt: number;
  zones: number[];                       // payload zone (0..3) of each passenger, boarding order (front rows first)
  paxSt?: number[];                      // v1.17: zone stations Z1-Z4 with everyone aboard (Wb paxStations: the exact moment in any layout)
  crew: number[];                        // CA, FO, FA, OBS (lb)
  hold: number; bins: number; fuel: number;
}
export function makePlan(l: Load, n = Date.now()): GsxPlan {
  const seated = seatsFor(l.layout).map((s, i) => ({ s, on: !!l.seats[i] })).filter(x => x.on).sort((a, b) => a.s.sta - b.s.sta);   // v1.17: the load's layout
  return {
    n, pax: seated.length, paxWt: l.paxWt, zones: seated.map(x => x.s.zone), paxSt: paxStations(seatsFor(l.layout), l.seats, l.paxWt),
    crew: [l.crew.ca, l.crew.fo, l.crew.fa, l.crew.obs], hold: l.bags * l.bagWt + l.cargo, bins: l.bins, fuel: l.fuel,
  };
}
/** plan content without its counter (to write only on a real change) */
export const planKey = (p: GsxPlan): string => JSON.stringify({ ...p, n: 0 });

// payload station indices (Wb.ts STATIONS order)
export const ST = { CA: 0, FO: 1, FA: 2, Z1: 3, HOLD: 7, BINS: 8, OBS: 9 } as const;

/** station weights with k of the planned passengers on board and pct % of the hold loaded (crew aboard from the start) */
export function boardStations(p: GsxPlan, k: number, pct: number): number[] {
  const st = STATIONS.map(() => 0);
  st[ST.CA] = p.crew[0]; st[ST.FO] = p.crew[1]; st[ST.FA] = p.crew[2]; st[ST.OBS] = p.crew[3];
  const n = Math.max(0, Math.min(p.pax, Math.round(k)));
  if (n === p.pax && p.paxSt && p.paxSt.length === 4) { p.paxSt.forEach((lb, z) => { st[ST.Z1 + z] = lb; }); }   // all aboard: the loadsheet
  else { for (let i = 0; i < n; i++) { st[ST.Z1 + p.zones[i]] += p.paxWt; } }
  st[ST.HOLD] = p.hold * Math.max(0, Math.min(100, pct)) / 100;
  st[ST.BINS] = p.pax ? p.bins * n / p.pax : 0;
  return st.map(x => Math.round(x));
}
/** deboarding from the stations at its start: fraction f of the passengers off, pct % of the hold unloaded; crew stays */
export function deboardStations(st0: number[], f: number, pct: number): number[] {
  const st = st0.slice(), keep = 1 - Math.max(0, Math.min(1, f));
  for (let z = 0; z < 4; z++) { st[ST.Z1 + z] = st0[ST.Z1 + z] * keep; }
  st[ST.HOLD] = st0[ST.HOLD] * (1 - Math.max(0, Math.min(100, pct)) / 100);
  st[ST.BINS] = st0[ST.BINS] * keep;
  return st.map(x => Math.round(x));
}

// ------------------------------------------------------------------------------------------------ Remote API v2 model (manual pp. 269-291)
export type SvcState = 'available' | 'unavailable' | 'bypassed' | 'requested' | 'performing' | 'completed' | 'completing' | 'unknown';
export interface GsxService {
  id: string; displayName: string; state: SvcState; stateRaw: number; stateText: string; icon: string;
  canTrigger: boolean; operator?: string; waiting?: boolean; statusText?: string;
  progress?: { current: number; total: number; unit: string }; progressText?: string;
}
export interface GsxMenu {
  title: string; subtitle: string; layout: string; entries: string[];
  icons?: string[]; iconsSvg?: string[]; iconWide?: boolean[]; disabled?: boolean[]; document?: string;
}
export interface GsxPrompt { kind: string; gen: number; title: string; description: string; default: string; maxLength: number }
export interface GsxStartup { active: boolean; sid?: number; bars: { i: number; label: string; progress: number }[] }
export interface GsxSnapshot {
  services?: GsxService[]; menuShown?: boolean; menu?: GsxMenu; message?: { text: string; visible: boolean };
  simbrief?: { status: string; error: string; gen: number }; prompt?: GsxPrompt | null; search?: { active: boolean; session: number };
  startup?: GsxStartup; handlerData?: { aircraft?: Record<string, unknown> | null } | null;
  airport?: unknown; parking?: unknown; aircraft?: unknown; airline?: unknown; operators?: unknown;
  [k: string]: unknown;
}
export interface GsxResult { ok: boolean; id?: string; payload?: unknown; error?: { code: string; message?: string } }

/** GSX's state colours (manual §15.1) -> our tile class */
export function svcClass(s: GsxService): 'waiting' | 'avail' | 'active' | 'done' | 'off' {
  if (s.waiting) { return 'waiting'; }
  switch (s.state) {
    case 'available': return 'avail';
    case 'requested': case 'performing': case 'completing': return 'active';
    case 'completed': return 'done';
    default: return 'off';
  }
}
/** our short state label (GSX's own stateText when it has one) */
export function svcLabel(s: GsxService): string {
  if (s.waiting) { return 'Waiting'; }
  const own: Record<string, string> = { available: 'Available', unavailable: 'Not available', bypassed: 'Bypassed', requested: 'Requested',
    performing: 'In progress', completed: 'Completed', completing: 'Finishing', unknown: '—' };
  return own[s.state] || s.state;
}
