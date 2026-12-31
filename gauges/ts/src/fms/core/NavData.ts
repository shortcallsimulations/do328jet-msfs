// DO328JET FMS - navigation data base access.  The FMS core talks to this interface only, so the benches can run it on a fixture
// data base (test/fms_fixture.ts); in the sim it is the msfs-sdk FacilityLoader (the sim's data base: Navigraph when installed).
import {
  AirportFacility, Facility, FacilityLoader, FacilitySearchType, FacilityType, ICAO, IcaoValue, IntersectionFacility, VorClass, VorFacility, VorType,
} from '@microsoft/msfs-sdk';

export interface NavData {
  /** every facility (airport, VOR, NDB, intersection) whose ident is exactly `ident` */
  search(ident: string): Promise<Facility[]>;
  /** an airport with its runways and procedures */
  airport(ident: string): Promise<AirportFacility | null>;
  facility(icao: IcaoValue): Promise<Facility | null>;
  /** the waypoints of airway `awy` from `from` (exclusive) to the first fix named `toIdent` (inclusive); null = `from` is not on it,
   *  'end' = the end fix is not on it */
  airwayLeg(awy: string, from: Facility, toIdent: string): Promise<Facility[] | null | 'end'>;
  /** the sim's FacilityClient for the flight path calculator */
  readonly client: unknown;
  /** build 3 (autotune, NAV 1 / NAV 2 pages): VHF navaids (VOR / DME / TACAN, no ILS) within nm, nearest first */
  nearestVors(lat: number, lon: number, nm: number, max: number): Promise<VorLike[]>;
}
export interface VorLike {
  ident: string; mhz: number; lat: number; lon: number; elevFt: number;
  /** data base class: T terminal, L low, H high, U unknown (treated as low, spec_G MI-3) */
  cls: 'T' | 'L' | 'H' | 'U';
  vor: boolean; dme: boolean; icao: IcaoValue;
}

/** VOR facility -> VorLike (null for ILS / VOT / unknown types) */
export function vorLike(f: VorFacility): VorLike | null {
  const t = f.type;
  if (t !== VorType.VOR && t !== VorType.VORDME && t !== VorType.VORTAC && t !== VorType.DME && t !== VorType.TACAN) { return null; }
  const c = f.vorClass;
  return { ident: f.icaoStruct.ident, mhz: f.freqMHz, lat: f.lat, lon: f.lon, elevFt: ((f as unknown as { alt?: number }).alt || 0) / 0.3048,
    cls: c === VorClass.Terminal ? 'T' : c === VorClass.LowAlt ? 'L' : c === VorClass.HighAlt ? 'H' : 'U',
    vor: t === VorType.VOR || t === VorType.VORDME || t === VorType.VORTAC, dme: t !== VorType.VOR, icao: f.icaoStruct };
}
/** v0.70 (KDAB flight 2026-10-14: the MAP and the missed approach drawn at the last approach fix, VNAV path collapsed there).  MSFS 2024
 *  procedure legs name the runway fix with a region (R / K7 / KDAB / RW34) while the SDK FacilityLoader builds runway facilities with an
 *  empty region (RunwayUtils.getRunwayFacilityIcaoValue).  The flight path calculator caches the loaded facilities under the LOADED
 *  facility's ICAO and looks them up under the leg's, so the runway leg found nothing and was never calculated.  This wrapper hands every
 *  facility back under the ICAO it was asked for (only when the two differ; the facility is otherwise unchanged). */
export function calcFacilityClient<T extends object>(c: T): T {
  const fix = <F>(f: F, want: unknown): F => {
    const fa = f as unknown as { icaoStruct?: IcaoValue } | null, w = want as IcaoValue | undefined;
    if (!fa || !fa.icaoStruct || !w || typeof w !== 'object' || ICAO.valueEquals(fa.icaoStruct, w)) { return f; }
    return { ...(fa as object), icaoStruct: w, icao: ICAO.tryValueToStringV1(w) } as unknown as F;
  };
  type Fn = (...a: unknown[]) => Promise<unknown>;
  return new Proxy(c, {
    get(t, p) {
      const v = Reflect.get(t, p, t) as unknown;
      if (typeof v !== 'function') { return v; }
      const fn = (v as Fn).bind(t);
      if (p === 'getFacilities') {
        return async (icaos: unknown[], ...rest: unknown[]) => ((await fn(icaos, ...rest)) as unknown[]).map((f, k) => fix(f, icaos[k]));
      }
      if (p === 'tryGetFacility' || p === 'getFacility') {
        return async (type: unknown, icao: unknown, ...rest: unknown[]) => fix(await fn(type, icao, ...rest), icao);
      }
      return fn;
    },
  });
}
export const facType = (f: Facility): FacilityType => ICAO.getFacilityTypeFromValue(f.icaoStruct);
export const isAirport = (f: Facility): f is AirportFacility => facType(f) === FacilityType.Airport;

export class SimNavData implements NavData {
  constructor(public readonly client: FacilityLoader) { }
  public async search(ident: string): Promise<Facility[]> {
    const icaos = await this.client.searchByIdentWithIcaoStructs(FacilitySearchType.AllExceptVisual, ident, 40);
    const exact = icaos.filter(i => i.ident === ident);
    const out: Facility[] = [];
    for (const i of exact) {
      const t = ICAO.getFacilityTypeFromValue(i);
      try { const f = await this.client.tryGetFacility(t, i); if (f) { out.push(f); } } catch (e) { /* skip */ }
    }
    return out;
  }
  public async airport(ident: string): Promise<AirportFacility | null> {
    const icaos = await this.client.searchByIdentWithIcaoStructs(FacilitySearchType.Airport, ident, 10);
    const i = icaos.find(x => x.ident === ident);
    return i ? this.client.tryGetFacility(FacilityType.Airport, i) : null;
  }
  public async facility(icao: IcaoValue): Promise<Facility | null> {
    try { return await this.client.tryGetFacility(ICAO.getFacilityTypeFromValue(icao), icao); } catch (e) { return null; }
  }
  private vorSess: { searchNearest(lat: number, lon: number, r: number, n: number): Promise<{ added: readonly IcaoValue[]; removed: readonly IcaoValue[] }> } | null = null;
  private vors = new Map<string, VorLike>();
  public async nearestVors(lat: number, lon: number, nm: number, max: number): Promise<VorLike[]> {
    const L = this.client as unknown as { startNearestSearchSessionWithIcaoStructs(t: FacilitySearchType): Promise<SimNavData['vorSess']> };
    if (!this.vorSess) { this.vorSess = await L.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Vor); }
    const res = await this.vorSess!.searchNearest(lat, lon, nm * 1852, Math.max(max, 60));
    for (const i of res.removed) { this.vors.delete(ICAO.getUid(i)); }
    for (const i of res.added) {
      try { const f = await this.client.tryGetFacility(FacilityType.VOR, i); const v = f ? vorLike(f) : null; if (v) { this.vors.set(ICAO.getUid(i), v); } } catch (e) { /* skip */ }
    }
    const d = (v: VorLike): number => { const r = Math.PI / 180, a = Math.sin((v.lat - lat) * r / 2) ** 2 + Math.cos(lat * r) * Math.cos(v.lat * r) * Math.sin((v.lon - lon) * r / 2) ** 2; return 2 * Math.asin(Math.sqrt(a)) * 3440.065; };
    return [...this.vors.values()].filter(v => d(v) <= nm).sort((a, b) => d(a) - d(b)).slice(0, max);
  }
  public async airwayLeg(awy: string, from: Facility, toIdent: string): Promise<Facility[] | null | 'end'> {
    let inter: IntersectionFacility | null = null;
    try { inter = await this.client.tryGetFacility(FacilityType.Intersection, from.icaoStruct); } catch (e) { inter = null; }
    const seg = inter ? inter.routes.find(r => r.name === awy) : undefined;
    if (!inter || !seg) { return null; }
    const data = await this.client.tryGetAirway(awy, seg.type, inter.icaoStruct);
    if (!data) { return null; }
    return sliceAirway(data.waypoints, from, toIdent);
  }
}

/** shared by the sim and fixture data bases: the part of an ordered airway after `from` up to the first `toIdent` (either direction) */
export function sliceAirway(wps: readonly Facility[], from: Facility, toIdent: string): Facility[] | null | 'end' {
  const i0 = wps.findIndex(w => w.icaoStruct.ident === from.icaoStruct.ident && Math.abs(w.lat - from.lat) < 0.02 && Math.abs(w.lon - from.lon) < 0.02);
  if (i0 < 0) { return null; }
  const fwd = wps.findIndex((w, i) => i > i0 && w.icaoStruct.ident === toIdent);
  let bwd = -1; for (let i = i0 - 1; i >= 0; i--) { if (wps[i].icaoStruct.ident === toIdent) { bwd = i; break; } }
  if (fwd < 0 && bwd < 0) { return 'end'; }
  if (fwd >= 0 && (bwd < 0 || fwd - i0 <= i0 - bwd)) { return wps.slice(i0 + 1, fwd + 1); }
  return wps.slice(bwd, i0).reverse();
}
