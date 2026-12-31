/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - Ground app servicing map (v1.84): the service points on our top view (efb/acplan.ts) and what each one does.  Airframe
// points are the exterior model's own doors and panels (glTF position -> planPt), the pins sit where the vehicle / cart / crew would be.
// Each point groups GSX services (by GSX service id / icon), the aircraft's doors, ground air carts, maintenance panels and info.
import { GSE, extDcAvail, extDcInUse } from '../../shared/Gse';
import { RF } from '../../shared/Fuel';
import { GSXL, GSX_DOORS, GsxService, svcClass } from '../../shared/Gsx';
import { MX_LIST, mxState } from '../../shared/Mx';
import { Mark, PinDef, PinState, Tint, planPt } from '../acplan';
import { PlanPart } from '../acplanData';

export type GItem =
  | { k: 'svc'; ids: string[] }                              // GSX services at this point
  | { k: 'door'; i: number }                                 // GSX_DOORS index
  | { k: 'air'; lv: string; label: string; sub: string; cart?: string }   // ground air cart (opens its access panel; cart = model L:var, v1.99G)
  | { k: 'cart'; lv: string; label: string; sub: string }    // v1.99G: our own ground equipment model (shared/Gse.ts)
  | { k: 'mx'; id: string }                                  // shared/Mx.ts panel
  | { k: 'ext' } | { k: 'extac' } | { k: 'fuel' } | { k: 'oxy' }
  | { k: 'page'; p: string; label: string };
export interface GLoc extends PinDef { items: GItem[]; foot: string }

export const DOOR_EXT_AIR = 'L:DO328_DOOR_EXT_AIR', DOOR_LP_AIR = 'L:DO328_DOOR_LP_AIR';   // shared/Doors.ts (HP / LP ground air panels)

const NLG = planPt(0, 6.63), GPU = planPt(1.05, 5.85), MAIN = planPt(1.0, 4.41), BAG = planPt(1.0, -5.92), SVC = planPt(-1.07, -4.22);
const HYD_A = planPt(1.23, -1.62), HYD_B = planPt(-1.23, -1.62), LP = planPt(-0.7, 0.53), O2 = planPt(-1.04, -3.0), O2B = planPt(-1.2, -2.38);
const REFUEL = planPt(-6.6, 0.27), COWL_L = planPt(3.56, 1.35), COWL_R = planPt(-3.56, 1.35), LAV = planPt(-1.0, -5.1);
const HP = planPt(0, -9.6), LE_L = planPt(5.6, 0.9);

export const GLOCS: GLoc[] = [
  { id: 'push', label: 'Pushback', icon: 'svcPush', at: [NLG], pin: [1200, 150], lab: 'r', items: [{ k: 'svc', ids: ['departure', 'pushback'] }],
    foot: 'The tug connects at the nose gear. GSX asks for the direction in the GSX Menu.' },
  { id: 'gpu', label: 'Ground power', icon: 'svcGpu', at: [GPU], pin: [640, 450], lab: 'l',
    items: [{ k: 'cart', lv: GSE.GPU, label: 'GPU', sub: '28 V DC + 115 V AC ground power unit beside the nose, its cable in the receptacle' }, { k: 'ext' }, { k: 'extac' }, { k: 'svc', ids: ['gpu'] }],
    foot: 'External power receptacle, LH nose. With external power available, press EXT PWR on the overhead. The GPU leaves when the aircraft moves.' },
  { id: 'main', label: 'Main door', icon: 'svcBoard', at: [MAIN], pin: [640, 700], lab: 'l',
    items: [{ k: 'door', i: 0 }, { k: 'svc', ids: ['boarding', 'deboarding', 'operatestairs', 'stairs', 'operatejetways', 'jetway', 'jetways', 'cleaning'] },
      { k: 'page', p: 'loading', label: 'Loading & Doors' }],
    foot: 'Passenger door with its built-in airstair. Boarding and deboarding follow the W&B loadsheet.' },
  { id: 'deice', label: 'De-ice', icon: 'svcDeice', at: [LE_L], pin: [640, 950], lab: 'l', items: [{ k: 'svc', ids: ['deice'] }],
    foot: 'GSX de-icing (when the airport offers it).' },
  { id: 'engL', label: 'LH engine', icon: 'engine', at: [COWL_L], pin: [844, 1030], items: [{ k: 'mx', id: 'COWL_L' }, { k: 'mx', id: 'OIL_L' }],
    foot: 'Cowl and oil access door: engine shut down only. They close by themselves at engine start or when the aircraft moves.' },
  { id: 'hydA', label: 'Hyd bay A', icon: 'hyd', at: [HYD_A], pin: [640, 1430], lab: 'l', items: [{ k: 'mx', id: 'HYD_A' }],
    foot: 'LH belly fairing: reservoir sight glass, AC pump, filters, accumulator gauge.' },
  { id: 'bag', label: 'Baggage', icon: 'bag', at: [BAG], pin: [640, 1700], lab: 'l', items: [{ k: 'door', i: 2 }, { k: 'page', p: 'loading', label: 'Loading & Doors' }],
    foot: 'Aft baggage compartment. GSX loads and unloads the bags with boarding and deboarding.' },
  { id: 'hp', label: 'HP air', icon: 'air', at: [HP], pin: [640, 2150], lab: 'l',
    items: [{ k: 'air', lv: DOOR_EXT_AIR, cart: GSE.ASU, label: 'HP air cart', sub: 'Air-start cart behind the tail: starting air into the RH duct (about 45 psi) - engine starts or packs without the APU' }],   // v1.99GH: + the cart
    foot: 'HP ground connection under the tail cone (EXT on the overhead). The cart goes away when the aircraft moves - disconnect before taxi.' },
  { id: 'lp', label: 'Cond. air', icon: 'air', at: [LP], pin: [1740, 560], lab: 'r',
    items: [{ k: 'air', lv: DOOR_LP_AIR, cart: GSE.ACU, label: 'Conditioned air cart', sub: 'Cool air straight into the cabin ducts - no packs needed' }],
    foot: 'GND AIR connector, RH belly fairing; the cart parks outboard of the RH engine. Disconnect before taxi - the cart leaves when the aircraft moves.' },
  { id: 'fuel', label: 'Refuel', icon: 'fuel', at: [REFUEL], pin: [1740, 800], lab: 'r', items: [{ k: 'fuel' }, { k: 'svc', ids: ['refueling', 'refuel'] }, { k: 'page', p: 'refuel', label: 'Refuel page' }],
    foot: 'Pressure refuelling point and panel, RH wing leading edge.' },
  { id: 'engR', label: 'RH engine', icon: 'engine', at: [COWL_R], pin: [1556, 1030], items: [{ k: 'mx', id: 'COWL_R' }, { k: 'mx', id: 'OIL_R' }],
    foot: 'Cowl and oil access door: engine shut down only. They close by themselves at engine start or when the aircraft moves.' },
  { id: 'hydB', label: 'Hyd bay B', icon: 'hyd', at: [HYD_B], pin: [1740, 1430], lab: 'r', items: [{ k: 'mx', id: 'HYD_B' }],
    foot: 'RH belly fairing: reservoir sight glass, AC / DC pumps, accumulator and E/P brake gauges.' },
  { id: 'oxy', label: 'Oxygen', icon: 'oxygen', at: [O2, O2B], pin: [1740, 1660], lab: 'r', items: [{ k: 'oxy' }, { k: 'mx', id: 'O2_SERVICE' }, { k: 'mx', id: 'O2_BOTTLE' }, { k: 'page', p: 'air', label: 'Air & Oxygen' }],
    foot: 'RH belly fairing: the service panel (filling valve, bottle gauges) and the bottle compartment.' },
  { id: 'svc', label: 'Service door', icon: 'svcCater', at: [SVC], pin: [1740, 1890], lab: 'r', items: [{ k: 'door', i: 1 }, { k: 'svc', ids: ['catering'] }],
    foot: 'Galley service door, aft RH: catering.' },
  { id: 'lav', label: 'Lav & water', icon: 'svcLav', at: [LAV], pin: [1740, 2120], lab: 'r', items: [{ k: 'svc', ids: ['lavatory', 'water'] }],
    foot: 'Toilet and potable water servicing, aft RH.' },
];

const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };
export const svcKeys = (s: GsxService): string[] => [(s.id || '').toLowerCase(), (s.icon || '').toLowerCase()];
export const locSvcs = (l: GLoc, svcs: GsxService[]): GsxService[] => {
  const ids: string[] = []; for (const it of l.items) { if (it.k === 'svc') { ids.push(...it.ids); } }
  return ids.length ? svcs.filter(s => svcKeys(s).some(k => ids.indexOf(k) >= 0)) : [];
};
export const mapped = (s: GsxService): boolean => GLOCS.some(l => locSvcs(l, [s]).length > 0);
export const doorPct = (i: number): number => { const d = GSX_DOORS[i]; return Math.max(num(`INTERACTIVE POINT OPEN:${d.ip}`, 'percent'), num(d.lvar)); };
export const doorText = (p: number): string => p > 98 ? 'Open' : p < 2 ? 'Closed' : (p > 50 ? 'Opening…' : 'Moving…');

/** open doors drawn on the plan (render px): the main door's airstair out to the left, the service door swung out, the baggage door up */
const DOOR_MARK: Mark[] = [{ x: 905, y: 612, w: 180, h: 78, t: '' }, { x: 1318, y: 1474, w: 70, h: 76, t: '' }, { x: 1018, y: 1642, w: 64, h: 80, t: '' }];
export function doorMarks(): Mark[] {
  return DOOR_MARK.map((m, i) => ({ ...m, t: (doorPct(i) > 2 ? 'orange' : '') as Tint }));
}
/** cowls / oil doors open: the nacelle in orange */
export function mxTints(): Partial<Record<PlanPart, Tint>> {
  const open = (ids: string[]): boolean => ids.some(id => { const d = MX_LIST.find(m => m.id === id); if (!d) { return false; } const s = mxState(d); return s.open || s.moving; });
  return { nacL: open(['COWL_L', 'OIL_L']) ? 'orange' : '', nacR: open(['COWL_R', 'OIL_R']) ? 'orange' : '' };
}

const RANK: Record<PinState, number> = { yellow: 6, red: 5, orange: 4, blue: 3, green: 2, idle: 1, off: 0 };
const SVC_PIN: Record<string, PinState> = { waiting: 'yellow', active: 'orange', avail: 'blue', done: 'green', off: 'off' };

/** pin colour + short status for one point (svcs = GSX's list, [] when GSX is not up) */
export function locState(l: GLoc, svcs: GsxService[], gsxUp: boolean): { st: PinState; sub: string } {
  let st: PinState = 'idle', sub = '', allSvc = true;
  const put = (s: PinState, t: string): void => { if (RANK[s] > RANK[st]) { st = s; sub = t; } };
  const rk = (k: string): number => k === 'svc' ? 0 : k === 'ext' ? 1 : 2;                       // v1.99G: then external power, then the GPU model
  const items = [...l.items].sort((a, b) => rk(a.k) - rk(b.k));   // a GSX service's text wins a tie
  for (const it of items) {
    if (it.k !== 'svc' && it.k !== 'page') { allSvc = false; }
    if (it.k === 'svc') {
      for (const s of locSvcs({ ...l, items: [it] }, svcs)) {
        const c = svcClass(s), name = s.displayName || s.id;
        put(SVC_PIN[c] || 'off', c === 'active' ? (s.progressText ? `${name} ${s.progressText}` : name) : c === 'waiting' ? 'Waiting' : c === 'done' ? `${name} done` : '');
      }
    } else if (it.k === 'door') {
      const p = doorPct(it.i);
      if (num(GSX_DOORS[it.i].v) > 0.5) { put('yellow', 'Open the door'); } else if (p > 2) { put('orange', p > 98 ? 'Door open' : 'Door moving'); }
    } else if (it.k === 'air') {
      if (it.cart) { if (num(it.cart) > 0.5 && num(it.lv) > 50) { put('green', 'Connected'); } else if (num(it.lv) > 50) { put('orange', 'Panel open'); } }
      else if (num(it.lv) > 50) { put('green', 'Connected'); }
    } else if (it.k === 'cart') {
      if (num(it.lv) > 0.5) { put('green', `${it.label} parked`); }
    } else if (it.k === 'mx') {
      const d = MX_LIST.find(m => m.id === it.id); if (d) { const s = mxState(d); if (s.open || s.moving) { put('orange', s.open ? 'Open' : 'Moving'); } }
    } else if (it.k === 'ext') {
      if (extDcInUse()) { put('green', 'In use'); } else if (extDcAvail()) { put('green', 'Connected'); }   // v1.99G2: + our GPU
    } else if (it.k === 'fuel') {
      const ph = Math.round(num(GSXL.FUELING)), rs = Math.round(num(RF.STATE));
      if (ph === 2 || rs === 2 || rs === 3 || rs === 4 || rs === 5) { put('orange', 'Refuelling'); }
    }
  }
  if (allSvc && !gsxUp) { st = 'off'; sub = ''; }
  else if (allSvc && st === 'idle') { st = 'off'; }
  return { st, sub };
}
