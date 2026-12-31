/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET - runway data for the EFB Performance app (v0.55).  The EFB has no facility access of its own; the FMS gauge (the sim's
// facility data, as for the EGPWS airports) answers requests in the DataStore: the EFB writes 'seq|IDENT' to DO328_PERF_RWYREQ ('seq|*'
// = the airport nearest the aircraft), this writes a PerfApt JSON to DO328_PERF_RWYS.  Runs whether or not the FMS is powered (it stands
// in for the EFB's own airport data base).  Lengths: TORA = full length; LDA = length minus the displaced threshold at the landing end.
import { AirportFacility, RunwayUtils } from '@microsoft/msfs-sdk';
import { PerfApt, PerfRwy, PerfWx, RWY_ANS, RWY_REQ } from '../../shared/Told';

const get = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
const put = (k: string, v: string): void => { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } };

export class PerfRwys {
  private seen = ''; private busy = false; private lastT = 0;
  constructor(private readonly airport: (ident: string) => Promise<AirportFacility | null>,
              private readonly nearest: () => Promise<string | null>,
              private readonly metar?: (ident: string, lat: number, lon: number) => Promise<PerfWx | null>) { }   // v0.84: sim weather at the airport

  public update(now: number): void {
    if (this.busy || now - this.lastT < 500) { return; }
    this.lastT = now;
    const r = get(RWY_REQ); if (!r || r === this.seen) { return; }
    this.seen = r;
    const k = r.indexOf('|'), seq = parseFloat(r.substring(0, k)), ident = r.substring(k + 1).trim().toUpperCase();
    if (!isFinite(seq) || !ident) { return; }
    this.busy = true;
    this.answer(seq, ident).catch(e => { put(RWY_ANS, JSON.stringify({ seq, ident, name: '', elevFt: 0, rwys: [], err: String(e) } as PerfApt)); })
      .then(() => { this.busy = false; });
  }

  private async answer(seq: number, ident0: string): Promise<void> {
    const ident = ident0 === '*' ? await this.nearest() : ident0;
    const f = ident ? await this.airport(ident) : null;
    if (!f) { put(RWY_ANS, JSON.stringify({ seq, ident: ident || ident0, name: '', elevFt: 0, rwys: [], err: ident0 === '*' ? 'NO AIRPORT NEARBY' : 'NOT FOUND' } as PerfApt)); return; }
    const rwys: PerfRwy[] = RunwayUtils.getOneWayRunwaysFromAirport(f).filter(w => w.length > 300).map(w => ({
      id: w.designation, crsT: Math.round(w.course * 10) / 10, lenM: Math.round(w.length), ldaM: Math.round(w.length - (w.startThresholdLength || 0)),
      elevFt: Math.round(w.elevation / 0.3048), slope: Math.round((w.gradient || 0) * 100) / 100,
      ils: w.ilsFrequency ? (w.ilsFrequency.freqMHz || 0).toFixed(2) : undefined,
    }));
    rwys.sort((a, b) => a.id.localeCompare(b.id, undefined, { numeric: true }));
    // v0.84 (the author 2026-10-19 in flight: 'refreshing EFB sim weather for performance loads current weather at the planes position not at
    // the airport'): the answer also carries the sim's METAR for the airport and its position (the EFB uses the aircraft's own weather
    // only when it is at that airport)
    let wx: PerfWx | null = null;
    try { wx = this.metar ? await this.metar(f.icaoStruct.ident, f.lat, f.lon) : null; } catch (e) { wx = null; }
    put(RWY_ANS, JSON.stringify({ seq, ident: f.icaoStruct.ident, name: f.name, elevFt: Math.round(f.altitude / 0.3048), rwys, lat: f.lat, lon: f.lon,
      wx: wx || undefined } as PerfApt));
  }
}
