/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET - runway data for the EGPWS (aural pass, 2026-10-09).  The real EGPWS carries its own airport / runway data base; here the
// FMS gauge (which has the sim's facility data) publishes the airports within 20 NM with their runway thresholds (runways >= 900 m)
// every 10 s to the DataStore key 'DO328_GPWS_APTS' ({ t, apts: [{ id, lat, lon, elevFt, rwys: [{ lat, lon }] }] }, nearest 6), read by
// the systems host (AuralLogic -> Egpws terrain clearance floor and the look-ahead's runway exclusion).  Runs whether or not the
// FMS is powered (it stands in for the EGPWS data base, not for the FMS).
import { AirportFacility, FacilityLoader, FacilitySearchType, FacilityType, ICAO, NearestIcaoSearchSession, RunwayUtils } from '@microsoft/msfs-sdk';
import { gcNm } from './Fms';

interface Apt { id: string; lat: number; lon: number; elevFt: number; rwys: { lat: number; lon: number }[] }
export const GPWS_APTS_KEY = 'DO328_GPWS_APTS';

export class GpwsApts {
  private sess: NearestIcaoSearchSession<never> | null = null;
  private apts = new Map<string, Apt>();
  private busy = false; private lastT = -1e9;
  constructor(private readonly loader: FacilityLoader) { }

  public update(now: number, lat: number, lon: number): void {
    if (this.busy || now - this.lastT < 10000 || !isFinite(lat) || (lat === 0 && lon === 0)) { return; }
    this.lastT = now; this.busy = true;
    this.refresh(lat, lon).catch(e => console.warn('[DO328 FMS] GPWS airports', e)).then(() => { this.busy = false; });
  }

  private async refresh(lat: number, lon: number): Promise<void> {
    if (!this.sess) {
      const L = this.loader as unknown as { startNearestSearchSessionWithIcaoStructs(t: FacilitySearchType): Promise<NearestIcaoSearchSession<never>> };
      this.sess = await L.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Airport);
    }
    const r = await this.sess.searchNearest(lat, lon, 20 * 1852, 12) as unknown as { added: never[]; removed: never[] };
    for (const i of r.removed) { this.apts.delete(ICAO.getUid(i)); }
    for (const i of r.added) {
      try {
        const f = await this.loader.tryGetFacility(FacilityType.Airport, i) as AirportFacility | null;
        if (!f) { continue; }
        const rwys = RunwayUtils.getOneWayRunwaysFromAirport(f).filter(w => w.length >= 900).map(w => ({ lat: w.latitude, lon: w.longitude }));
        if (rwys.length) { this.apts.set(ICAO.getUid(i), { id: f.icaoStruct.ident, lat: f.lat, lon: f.lon, elevFt: Math.round(f.altitude / 0.3048), rwys }); }
      } catch (e) { /* skip */ }
    }
    const list = [...this.apts.values()].sort((a, b) => gcNm(lat, lon, a.lat, a.lon) - gcNm(lat, lon, b.lat, b.lon)).slice(0, 6);
    if (typeof SetStoredData === 'function') { SetStoredData(GPWS_APTS_KEY, JSON.stringify({ t: Date.now(), apts: list })); }
  }
}
