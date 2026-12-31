// DO328JET FMS - FLIGHT SUMMARY data (FMZ-2000 POM A28-1146-133 p. 6-184 / 6-185, fig 6-223): take-off and landing times (UTC), enroute
// time, average TAS / GS and the air / ground distance of the flight.  FUEL USED is the FUEL MGT fuel used (FuelMgt.used).
//   - 'The contents of the page are saved following power down of the FMS' -> the FMS data store (Store, kept between sessions).
//   - 'For quickturns, the parameters are retained until takeoff following the quickturn. The page is then reset to reflect the new
//     flight.' -> everything restarts at the next lift-off.
// Lift-off = the FMS airborne condition (Fms.airborne).  Landing = touchdown time, confirmed once the ground speed is below 40 kt (the
// CLEAR FPL logic's taxi speed); airborne again before that (bounce / touch-and-go) continues the same flight.  [impl]
// ENROUTE: landing - take-off; while airborne the time since the take-off.  [INFERRED: the POM only says 'enroute time']
// Distances / averages: TAS and GS integrated over the airborne simulation time (stops in pause, follows the sim rate); a step over
// MAX_DT s (flight load, time change, replay) is not integrated.  Averages = distance / airborne time.
export interface FltSumIn { simSec: number; utcSec: number; air: boolean; onGround: boolean; tas: number; gs: number }
export interface FltSumData { phase: 'GND' | 'AIR' | 'ROLL'; toUtc: number | null; ldgUtc: number | null; tdUtc: number | null; airSec: number; airNm: number; gndNm: number }
export const FLTSUM = { KEY: 'DO328_FMS_FLTSUM', TAXI_KT: 40, MAX_DT: 60, AVG_MIN_S: 60 } as const;

export class FltSum {
  public d: FltSumData = { phase: 'GND', toUtc: null, ldgUtc: null, tdUtc: null, airSec: 0, airNm: 0, gndNm: 0 };
  private t = -1;

  /** restore the saved summary (FMS power-up); on the ground a flight left open (the sim closed in flight) is closed without a landing */
  public load(j: Partial<FltSumData> | null, onGround: boolean): void {
    if (j && typeof j === 'object') {
      const n = (v: unknown): number | null => (typeof v === 'number' && isFinite(v) ? v : null);
      this.d = { phase: j.phase === 'AIR' || j.phase === 'ROLL' ? j.phase : 'GND', toUtc: n(j.toUtc), ldgUtc: n(j.ldgUtc), tdUtc: n(j.tdUtc),
        airSec: n(j.airSec) || 0, airNm: n(j.airNm) || 0, gndNm: n(j.gndNm) || 0 };
    }
    if (onGround && this.d.phase !== 'GND') { this.d.phase = 'GND'; this.d.tdUtc = null; }
    this.t = -1;
  }
  public save(): FltSumData { return { ...this.d }; }

  /** one update; returns true on a take-off / landing (the caller saves) */
  public update(x: FltSumIn): boolean {
    const dt = this.t < 0 ? 0 : x.simSec - this.t;
    this.t = x.simSec;
    const step = dt > 0 && dt <= FLTSUM.MAX_DT ? dt : 0;
    const d = this.d;
    if (d.phase === 'GND') {
      if (x.air) {                                                         // lift-off: a new flight
        this.d = { phase: 'AIR', toUtc: x.utcSec, ldgUtc: null, tdUtc: null, airSec: 0, airNm: 0, gndNm: 0 };
        return true;
      }
      return false;
    }
    if (d.phase === 'AIR') {
      if (x.onGround) { d.phase = 'ROLL'; d.tdUtc = x.utcSec; return false; }
      d.airSec += step; d.airNm += Math.max(0, x.tas) * step / 3600; d.gndNm += Math.max(0, x.gs) * step / 3600;
      return false;
    }
    // ROLL: touched down
    if (!x.onGround && x.air) { d.phase = 'AIR'; d.tdUtc = null; return false; }
    if (x.gs < FLTSUM.TAXI_KT) { d.phase = 'GND'; d.ldgUtc = d.tdUtc; d.tdUtc = null; return true; }
    return false;
  }
  /** enroute minutes (null before the first take-off) */
  public enrouteMin(utcSec: number): number | null {
    const d = this.d; if (d.toUtc === null) { return null; }
    const end = d.ldgUtc !== null ? d.ldgUtc : d.phase === 'GND' ? null : utcSec;
    if (end === null) { return null; }
    return (((end - d.toUtc) % 86400) + 86400) % 86400 / 60;
  }
  public avgTas(): number | null { return this.d.airSec >= FLTSUM.AVG_MIN_S ? this.d.airNm / (this.d.airSec / 3600) : null; }
  public avgGs(): number | null { return this.d.airSec >= FLTSUM.AVG_MIN_S ? this.d.gndNm / (this.d.airSec / 3600) : null; }
}
