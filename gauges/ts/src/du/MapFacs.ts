// DO328JET - MFD map: nearby navaids and airports for the FMS menu NAVAID AIRPRT selection (FMS build 2, 2026-10-08).
// msfs-sdk nearest search sessions (VOR, NDB, airport) on the sim's data base around the map centre, re-run when the centre has moved a
// quarter of the search radius or the range changed (at most every 2 s).  Airports: hard surface, a runway of 4000 ft or more
// (INFERRED filter - the Primus data base selection is not documented); VOR class from the facility (VOR / VOR-DME / VORTAC / DME;
// ILS and VOT left out).  Limits 40 VOR, 25 NDB, 40 airports, nearest first.
import {
  AirportClassMask, EventBus, FacilityLoader, FacilityRepository, FacilitySearchType, FacilityType, VorFacility, VorType,
} from '@microsoft/msfs-sdk';
import { FacKind, MapFac, brgDist } from './MapPage';

type Sess = { searchNearest(lat: number, lon: number, r: number, n: number): Promise<{ added: readonly unknown[]; removed: readonly unknown[] }> };
const uid = (i: unknown): string => { const v = i as { type?: string; region?: string; airport?: string; ident?: string }; return `${v.type}|${v.region}|${v.airport}|${v.ident}`; };

export class MapFacs {
  private loader: FacilityLoader;
  private sess: { vor?: Sess; ndb?: Sess; apt?: Sess } = {};
  private items = new Map<string, MapFac>();
  private busy = false; private last = 0; private cLat = NaN; private cLon = NaN; private cR = 0;
  public list: MapFac[] = [];

  constructor() {
    const bus = new EventBus(() => ({ sendSyncedEvent: (): void => { /* local only */ } }), false);
    this.loader = new FacilityLoader(FacilityRepository.getRepository(bus));
  }

  /** call every frame; searches run in the background */
  public update(now: number, lat: number, lon: number, rangeNm: number): void {
    if (this.busy || now - this.last < 2000 || !isFinite(lat)) { return; }
    const r = Math.min(1200, Math.max(30, rangeNm * 1.5));
    const moved = isFinite(this.cLat) ? brgDist(this.cLat, this.cLon, lat, lon)[1] : 1e9;
    if (moved < r / 4 && Math.abs(r - this.cR) < 1) { return; }
    this.last = now; this.busy = true; this.cLat = lat; this.cLon = lon; this.cR = r;
    this.search(lat, lon, r).then(() => { this.busy = false; }, e => { this.busy = false; console.warn('[DO328 MFD] nearest', e); });
  }

  private async search(lat: number, lon: number, r: number): Promise<void> {
    const L = this.loader as unknown as { startNearestSearchSessionWithIcaoStructs(t: FacilitySearchType): Promise<Sess> };
    if (!this.sess.vor) {
      this.sess.vor = await L.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Vor);
      this.sess.ndb = await L.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Ndb);
      const a = await L.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Airport) as unknown as Sess & {
        setAirportFilter?(c: boolean, m: number): void; setExtendedAirportFilters?(s: number, a: number, t: number, l: number): void };
      try { a.setAirportFilter && a.setAirportFilter(false, AirportClassMask.HardSurface); } catch (e) { /* older sim */ }
      try { a.setExtendedAirportFilters && a.setExtendedAirportFilters(~0, ~0, 3, 1219); } catch (e) { /* older sim */ }
      this.sess.apt = a;
    }
    const m = r * 1852;
    const jobs: [Sess, number, FacilityType, string][] = [[this.sess.vor!, 40, FacilityType.VOR, 'V'], [this.sess.ndb!, 25, FacilityType.NDB, 'N'],
      [this.sess.apt!, 40, FacilityType.Airport, 'A']];
    for (const [s, n, ft, pre] of jobs) {
      const res = await s.searchNearest(lat, lon, m, n);
      for (const i of res.removed) { this.items.delete(pre + uid(i)); }
      for (const i of res.added) {
        const f = await this.loader.tryGetFacility(ft as never, i as never) as unknown as { lat: number; lon: number; icaoStruct?: { ident: string } } | null;
        if (!f) { continue; }
        const id = (i as { ident?: string }).ident || (f.icaoStruct ? f.icaoStruct.ident : '');
        let k: FacKind | null = pre === 'A' ? 'A' : pre === 'N' ? 'N' : null;
        if (pre === 'V') {
          const t = (f as unknown as VorFacility).type;
          k = t === VorType.VORTAC || t === VorType.TACAN ? 'VT' : t === VorType.VORDME ? 'VD' : t === VorType.DME ? 'D' : t === VorType.VOR ? 'V' : null;
        }
        if (k) { this.items.set(pre + uid(i), { id, lat: f.lat, lon: f.lon, k }); }
      }
    }
    this.list = Array.from(this.items.values());
  }
}
