// DO328JET - SimBrief OFP: fetch + parse, shared by the FMS (datalink uplink, fms/core/SimBrief.ts) and the EFB (v0.45 SimBrief app,
// weight & balance).  No msfs-sdk imports here: the EFB bundle stays small.
// API: https://www.simbrief.com/api/xml.fetcher.php?username=<user>|userid=<id>&json=1 = the pilot's latest OFP (no key needed;
// Navigraph developer docs 'Fetching OFP data').  Numbers in the JSON are strings; weights in params.units ('kgs' | 'lbs').

export interface UplinkFix { ident: string; via: string; lat: number; lon: number; proc: boolean }
export interface Uplink {
  id: string; origin: string; dest: string; depRwy: string; arrRwy: string; sid: string; sidTrans: string; star: string; starTrans: string;
  cruiseFt: number; fixes: UplinkFix[];
}
type Dict = Record<string, unknown>;
export type OfpJson = Dict & {
  origin?: Dict; destination?: Dict; alternate?: Dict; general?: Dict; navlog?: { fix?: unknown }; fetch?: { status?: string };
  params?: Dict; weights?: Dict; fuel?: Dict; times?: Dict; aircraft?: Dict; text?: Dict; api_params?: Dict;
};

/** the OFP as the EFB shows it - weights / fuel always in POUNDS (converted from the OFP units) */
export interface OfpSummary {
  units: 'lbs' | 'kgs';
  flight: string; airline: string; callsign: string; reqId: string; created: number;      // created = unix s
  origin: { icao: string; iata: string; name: string; rwy: string; metar: string };
  dest: { icao: string; iata: string; name: string; rwy: string; metar: string };
  altn: { icao: string; name: string };
  aircraft: { icao: string; reg: string; name: string };
  route: string; cruiseFt: number; ci: string; distNm: number; airNm: number; eteMin: number; blockMin: number;
  schedOut: number; schedIn: number;                                                       // unix s (0 = unknown)
  wind: string; avgIsa: string;
  pax: number; bags: number; paxWt: number; bagWt: number; cargo: number; payload: number; oew: number;
  /** v0.84: freight only (lb) - SimBrief's weights.cargo is the bags PLUS the freight; the W&B 'Cargo' row is the freight */
  freight: number;
  zfw: number; zfwMax: number; tow: number; towMax: number; ldw: number; ldwMax: number; ramp: number;
  fuel: { taxi: number; trip: number; cont: number; altn: number; reserve: number; extra: number; minTo: number; takeoff: number; block: number; landing: number; ff: number };
}

const KG_LB = 2.2046226;
const s = (v: unknown): string => (v === undefined || v === null || typeof v === 'object') ? '' : String(v);
const n = (v: unknown): number => { const x = parseFloat(s(v)); return isFinite(x) ? x : 0; };

export async function fetchOfp(user: string): Promise<OfpJson> {
  const key = /^\d+$/.test(user) ? 'userid' : 'username';
  const url = `https://www.simbrief.com/api/xml.fetcher.php?${key}=${encodeURIComponent(user)}&json=1`;
  const { status, body } = await httpGet(url);
  let j: OfpJson = {};
  try { j = JSON.parse(body) as OfpJson; } catch (e) { /* not JSON: error page */ }
  if (status !== 200 || !j.origin || !j.destination) {
    // SimBrief answers an unknown user / no OFP with HTTP 400 and a short XML message (not JSON): show its <status> text
    const xs = /<status>([^<]*)<\/status>/i.exec(body);
    throw new Error((j.fetch && j.fetch.status) || (xs && xs[1]) || `HTTP ${status}`);
  }
  return j;
}
/** FMS datalink: the latest OFP as an uplink */
export async function fetchSimBrief(user: string): Promise<Uplink> { return parseOfp(await fetchOfp(user)); }

/** GET with fetch when the view has it, else XMLHttpRequest (Coherent GT).
 *  v0.65 (the author, route test 2026-10-13: 'simbrief integration wasn't working on the ipad, even when I put in my pilot id and hit enter
 *  it still wouldn't work'): 20 s timeout on the fetch path too (a request that never settles left the app 'Fetching' with no message),
 *  errors name the transport and the cause, and every attempt is logged ('[DO328 SB]') for the Coherent debugger. */
export function httpGet(url: string, ms = 20000): Promise<{ status: number; body: string }> {
  const log = (m: string): void => { try { console.log('[DO328 SB] ' + m); } catch (e) { /* */ } };
  const xhr = (): Promise<{ status: number; body: string }> => new Promise((ok, fail) => {
    const x = new XMLHttpRequest(); x.open('GET', url, true); x.timeout = ms;
    x.onload = () => { log(`xhr ${x.status} ${(x.responseText || '').length} B`); ok({ status: x.status, body: x.responseText || '' }); };
    x.onerror = () => { log('xhr network error'); fail(new Error('network error (XHR)')); };
    x.ontimeout = () => { log('xhr timeout'); fail(new Error(`no answer in ${Math.round(ms / 1000)} s (XHR)`)); };
    x.send();
  });
  log('GET ' + url.replace(/(userid|username)=[^&]*/, '$1=***'));
  if (typeof fetch !== 'function') { return xhr(); }
  let timer: ReturnType<typeof setTimeout> | undefined;
  const to = new Promise<never>((_ok, fail) => { timer = setTimeout(() => { log('fetch timeout'); fail(new Error(`no answer in ${Math.round(ms / 1000)} s (fetch)`)); }, ms); });
  const f = fetch(url).then(r => r.text().then(body => { log(`fetch ${r.status} ${body.length} B`); return { status: r.status, body }; }),
    (e: unknown) => { log('fetch failed: ' + String(e)); throw new Error(`fetch failed: ${String((e as Error) && (e as Error).message || e)}`); });
  return Promise.race([f, to]).then(v => { if (timer) { clearTimeout(timer); } return v; }, e => { if (timer) { clearTimeout(timer); } throw e; });
}

/** OFP JSON -> uplink (navlog fixes: is_sid_star '1' = SID / STAR fix with via_airway = procedure name) */
export function parseOfp(j: OfpJson): Uplink {
  const o = s(j.origin && j.origin.icao_code), d = s(j.destination && j.destination.icao_code);
  const raw = j.navlog && j.navlog.fix ? (Array.isArray(j.navlog.fix) ? j.navlog.fix : [j.navlog.fix]) : [];
  const fixes: UplinkFix[] = (raw as Record<string, string>[]).filter(f => f && f.ident && f.type !== 'apt' && f.ident !== 'TOC' && f.ident !== 'TOD')
    .map(f => ({ ident: String(f.ident).toUpperCase(), via: String(f.via_airway || 'DCT').toUpperCase(), lat: parseFloat(f.pos_lat), lon: parseFloat(f.pos_long), proc: f.is_sid_star === '1' }));
  // SID = leading procedure fixes, STAR = trailing procedure fixes
  let i0 = 0; while (i0 < fixes.length && fixes[i0].proc) { i0++; }
  let i1 = fixes.length; while (i1 > i0 && fixes[i1 - 1].proc) { i1--; }
  const sidFix = fixes.slice(0, i0), starFix = fixes.slice(i1);
  return {
    id: `${o}-${d}`, origin: o, dest: d, depRwy: s(j.origin && j.origin.plan_rwy), arrRwy: s(j.destination && j.destination.plan_rwy),
    sid: sidFix.length ? sidFix[0].via : '', sidTrans: sidFix.length ? sidFix[sidFix.length - 1].ident : '',
    star: starFix.length ? starFix[0].via : '', starTrans: starFix.length ? starFix[0].ident : '',
    cruiseFt: parseInt(s(j.general && j.general.initial_altitude) || '0', 10) || 0,
    // the enroute part keeps the SID's last fix (airway entry) and the STAR's first fix (airway exit)
    fixes: fixes.slice(Math.max(0, i0 - 1), Math.min(fixes.length, i1 + 1)).map((f, k, a) => ({ ...f, proc: (k === 0 && i0 > 0) || (k === a.length - 1 && i1 < fixes.length) })),
  };
}

/** review rows (DATALINK FPL REVIEW): descriptor + ident */
export function uplinkRows(u: Uplink): { label: string; ident: string }[] {
  const out: { label: string; ident: string }[] = [];
  if (u.sid) { out.push({ label: `SID ${u.sid}${u.sidTrans ? '.' + u.sidTrans : ''}`, ident: u.sidTrans || u.sid }); }
  let k = 0; const f = u.fixes;
  while (k < f.length) {
    const via = f[k].via;
    if (via !== 'DCT' && !f[k].proc && k > 0) {
      let e = k; while (e + 1 < f.length && f[e + 1].via === via) { e++; }
      out.push({ label: `AIRWAY ${via}`, ident: f[e].ident }); k = e + 1; continue;
    }
    if (!f[k].proc) { out.push({ label: '', ident: f[k].ident }); }
    k++;
  }
  if (u.star) { out.push({ label: `STAR ${u.starTrans ? u.starTrans + '.' : ''}${u.star}`, ident: u.starTrans || u.star }); }
  if (u.arrRwy) { out.push({ label: 'RUNWAY', ident: 'RW' + u.arrRwy }); }
  return out;
}

/** OFP JSON -> EFB summary (weights / fuel in lb) */
export function summarize(j: OfpJson): OfpSummary {
  const units: 'lbs' | 'kgs' = s(j.params && j.params.units).toLowerCase().indexOf('kg') === 0 ? 'kgs' : 'lbs';
  const k = units === 'kgs' ? KG_LB : 1, w = (v: unknown): number => Math.round(n(v) * k);
  const g = (j.general || {}) as Dict, wt = (j.weights || {}) as Dict, fu = (j.fuel || {}) as Dict, t = (j.times || {}) as Dict;
  const ap = (a: Dict | undefined): { icao: string; iata: string; name: string; rwy: string; metar: string } =>
    ({ icao: s(a && a.icao_code), iata: s(a && a.iata_code), name: s(a && a.name), rwy: s(a && a.plan_rwy), metar: s(a && a.metar) });
  const ac = (j.aircraft || {}) as Dict, pax = Math.round(n(wt.pax_count_actual) || n(wt.pax_count));
  const bags = Math.round(n(wt.bag_count_actual) || n(wt.bag_count));
  return {
    units, flight: `${s(g.icao_airline)}${s(g.flight_number)}`, airline: s(g.icao_airline), callsign: s(j.atc && (j.atc as Dict).callsign),
    reqId: s(j.params && j.params.request_id), created: n(j.params && j.params.time_generated),
    origin: ap(j.origin), dest: ap(j.destination), altn: { icao: s(j.alternate && j.alternate.icao_code), name: s(j.alternate && j.alternate.name) },
    aircraft: { icao: s(ac.icaocode || ac.icao_code), reg: s(ac.reg), name: s(ac.name) },
    route: s(g.route), cruiseFt: n(g.initial_altitude), ci: s(g.costindex), distNm: n(g.route_distance), airNm: n(g.air_distance),
    eteMin: Math.round(n(t.est_time_enroute) / 60), blockMin: Math.round(n(t.est_block) / 60),
    schedOut: n(t.sched_out), schedIn: n(t.sched_in), wind: s(g.avg_wind_comp), avgIsa: s(g.avg_temp_dev),
    pax, bags, paxWt: w(wt.pax_weight), bagWt: w(wt.bag_weight), cargo: w(wt.cargo), payload: w(wt.payload), oew: w(wt.oew),
    freight: 'freight_added' in wt ? w(wt.freight_added) : Math.max(0, Math.round((n(wt.cargo) - bags * n(wt.bag_weight)) * k)),   // v0.84 (bags were counted twice)
    zfw: w(wt.est_zfw), zfwMax: w(wt.max_zfw), tow: w(wt.est_tow), towMax: w(wt.max_tow), ldw: w(wt.est_ldw), ldwMax: w(wt.max_ldw), ramp: w(wt.est_ramp),
    fuel: { taxi: w(fu.taxi), trip: w(fu.enroute_burn), cont: w(fu.contingency), altn: w(fu.alternate_burn), reserve: w(fu.reserve), extra: w(fu.extra),
      minTo: w(fu.min_takeoff), takeoff: w(fu.plan_takeoff), block: w(fu.plan_ramp), landing: w(fu.plan_landing), ff: w(fu.avg_fuel_flow) },
  };
}

/** the OFP text (text.plan_html) as plain monospace text */
export function ofpText(j: OfpJson): string {
  let h = s(j.text && j.text.plan_html);
  if (!h) { return ''; }
  h = h.replace(/<script[\s\S]*?<\/script>/gi, '').replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<br\s*\/?>/gi, '\n').replace(/<\/(div|p|h\d|tr)>/gi, '\n').replace(/<[^>]+>/g, '');
  const ent: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: '\'', nbsp: ' ', '#39': '\'' };
  h = h.replace(/&(#?\w+);/g, (m, e: string) => ent[e] !== undefined ? ent[e] : (e[0] === '#' ? String.fromCharCode(parseInt(e.substring(1), 10) || 32) : m));
  return h.replace(/\n{3,}/g, '\n\n').trim();
}
