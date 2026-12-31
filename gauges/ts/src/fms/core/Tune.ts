// DO328JET FMS - radio tuning and VOR/DME autotune (FMS build 3, 2026-10-09; the author: 'Autotune + RNAV approaches').
// FMZ-2000 POM 6-102..6-108 'Radio Tuning' (spec_G RT-1..RT-16, MI-2..MI-5) and the PRIMUS II / TMJ 34 RMU behaviour (AF-7 / AF-8):
//   modes per NAV radio: A auto (the FMS picks, tunes and checks the station), V (autotune selected but suspended while that VOR / LOC
//   is the navigation source on either PFD), R remote (the pilot tuned it - through the CDU or the RMU; the FMS leaves it), M manual
//   (RMU NAV memory page FMS DISABLED: no FMS tuning of any radio, both systems).  *DELETE* on the NAV line returns to autotune; a
//   frequency change the FMS did not command (RMU transfer / knob, sim UI) makes the radio R (RT-10).
//   v1.83 (the author 2026-11-16, KCAE go-around: 'it retuned my nav radios' - NAV 1, his ILS radio): a pilot tune of a radio the FMS had not
//   commanded since the instrument started (cmd 0, e.g. NAV 1 sitting in V as the PFD's source) was never seen as an override, the radio
//   stayed AUTO and the next plan change (the GA) autotuned it away.  Now any frequency change the FMS did not command makes it R (after a
//   10 s start-up settle), and an autotune radio on a localizer frequency is not retuned while the AP has LOC / BC / GS armed or engaged
//   or is in GA (host.apLocBusy - INFERRED protection; the POM is silent).
//   station choice (INFERRED, spec_G MI-3 - the POM only says 'the VOR the pilot would most likely tune ... or the most optimum
//   VOR/DME position'): the TO waypoint if it is a VOR, then the next VOR waypoints of the plan, then the nearest co-located VOR/DMEs;
//   only stations usable by class and altitude (Table 6-3: terminal <= 12 000 ft / 40 NM, low <= 18 000 ft / 70 NM, high 130 NM,
//   line of sight); NAV 1 the first, NAV 2 the second; a radio is retuned at once when its station becomes unusable or the plan
//   changed, otherwise only after the choice has differed for 30 s.  The FMS never autotunes ADF / COM / transponder - those only
//   from the RADIO TUNING page.  The scanning-DME 'blind' channels are not modelled (the sim's DME follows its NAV).
import { SEG, gcNm } from './Fms';
import type { Fms } from './Fms';
import { VorLike } from './NavData';
import { facType } from './NavData';
import { ApproachProcedure, AirportFacility, BitFlags, FacilityType, ICAO, LegDefinitionFlags, RunwayUtils } from '@microsoft/msfs-sdk';

export type TuneMode = 'A' | 'V' | 'R' | 'M';
export interface TuneHost {
  navMhz(n: 1 | 2): number; navIdent(n: 1 | 2): string;
  setNav(n: 1 | 2, mhz: number): void;
  setAdf(n: 1 | 2, khz: number): void; setCom(n: 1 | 2, mhz: number): void; setXpdr(code: number): void;
  /** VOR / LOC n is the navigation (or preview) source on either PFD */
  vorSrc(n: 1 | 2): boolean;
  /** RMU NAV memory page FMS ENABLED (not AUX ON) */
  fmsEnabled(): boolean;
  /** v0.70: course pointer n (OBS, deg magnetic) */
  setCrs?(n: 1 | 2, deg: number): void;
  /** v1.83: the AP has LOC / BC / GS armed or engaged, or is in GA (an autotune radio on a localizer frequency is then left alone) */
  apLocBusy?(): boolean;
}
/** v0.70: localizer-based approach types (msfs-sdk ApproachType 4 ILS, 5 LOC, 6 SDF, 7 LDA, 11 BC) */
export const LOC_APPR = [4, 5, 6, 7, 11];
/** v1.83: a localizer frequency (108.10 - 111.95 MHz, odd tenths) */
export const isLocMhz = (f: number): boolean => f >= 108.05 && f < 112 && Math.floor(f * 10 + 1e-6) % 2 === 1;
interface NavTune { base: 'AUTO' | 'REMOTE'; cmd: number; cmdT: number; fmsChanged: boolean; ident: string; station: VorLike | null; diffT: number; seen: number }

export class Tuner {
  public readonly nav: Record<1 | 2, NavTune> = {
    1: { base: 'AUTO', cmd: 0, cmdT: -1e9, fmsChanged: false, ident: '', station: null, diffT: -1, seen: -1 },
    2: { base: 'AUTO', cmd: 0, cmdT: -1e9, fmsChanged: false, ident: '', station: null, diffT: -1, seen: -1 },
  };
  public cands: VorLike[] = [];
  private searchT = -1e9; private busy = false; private planRev = -1; private lastRun = -1e9;
  private t0 = -1;                                                   // v1.83: first update (start-up settle)
  /** RADIO TUNING ADF / COM / XPDR: last entry and when (SEL PRV FRQ display, RT-13) */
  public last: Record<string, { v: number; t: number; prev: number }> = {};

  constructor(private readonly fms: Fms, private readonly host: TuneHost) { }

  public mode(n: 1 | 2): TuneMode {
    if (!this.host.fmsEnabled()) { return 'M'; }
    if (this.nav[n].base === 'REMOTE') { return 'R'; }
    return this.host.vorSrc(n) ? 'V' : 'A';
  }
  /** RMU: the active frequency magenta (FMS changed it, autotune selected) - AF-7 */
  public magenta(n: 1 | 2): boolean { const m = this.mode(n); return (m === 'A' || m === 'V') && this.nav[n].fmsChanged; }
  /** the ident shown on RADIO TUNING / PROGRESS 1 */
  public ident(n: 1 | 2): string {
    const t = this.nav[n], f = this.host.navMhz(n);
    if (t.ident && Math.abs(t.cmd - f) < 0.005) { return t.ident; }
    const sid = this.host.navIdent(n); if (sid) { return sid; }
    const c = this.cands.find(v => Math.abs(v.mhz - f) < 0.005);
    return c ? c.ident : '';
  }

  public update(now: number): void {
    const h = this.host, f = this.fms;
    this.ilsUpdate(now);
    // overrides: the active frequency changed without our command -> R (RT-10).  v1.83: also before the FMS ever commanded the radio
    // (cmd 0) - the change from the last frequency seen counts; the first 10 s after start-up only learn the frequencies (the sim
    // restores the flight's radios after the instruments start).
    if (this.t0 < 0) { this.t0 = now; }
    for (const n of [1, 2] as const) {
      const t = this.nav[n], fr = h.navMhz(n);
      if (t.seen < 0 || now - this.t0 < 10000) { t.seen = fr; continue; }
      const moved = Math.abs(fr - t.seen) > 0.004; t.seen = fr;
      if ((t.cmd > 0 && Math.abs(fr - t.cmd) > 0.004 && now - t.cmdT > 2500) || (t.cmd === 0 && moved)) {
        t.base = 'REMOTE'; t.fmsChanged = false; t.cmd = fr; t.ident = ''; t.station = null;
      }
    }
    // nearest VHF navaids every 20 s (or when the list is empty) - background
    const pos = f.host.pos();
    if (!this.busy && isFinite(pos.lat) && (now - this.searchT > 20000 || (!this.cands.length && now - this.searchT > 3000))) {
      this.searchT = now; this.busy = true;
      f.nav.nearestVors(pos.lat, pos.lon, 200, 40).then(v => { this.cands = v; this.busy = false; }, () => { this.busy = false; });
    }
    if (now - this.lastRun < 1000) { return; }
    this.lastRun = now;
    const auto = ([1, 2] as const).filter(n => this.mode(n) === 'A');
    if (!auto.length) { return; }
    const list = this.priority();
    const planChanged = f.rev !== this.planRev; this.planRev = f.rev;
    const locBusy = !!(h.apLocBusy && h.apLocBusy());
    for (const n of auto) {
      const other = n === 1 ? 2 : 1, t = this.nav[n];
      if (locBusy && isLocMhz(h.navMhz(n))) { t.diffT = -1; continue; }            // v1.83: never take a localizer away from an approach / GA
      const otherSt = this.nav[other].station ? this.nav[other].station!.ident : this.ident(other);
      const want = auto.length === 2 ? list[n - 1] : list.find(v => v.ident !== otherSt);
      if (!want) { continue; }
      const cur = t.station && this.usable(t.station) ? t.station : null;
      const same = cur && cur.ident === want.ident && Math.abs(cur.mhz - want.mhz) < 0.005;
      if (same) { t.diffT = -1; continue; }
      if (!cur || planChanged || t.cmd === 0) { this.tune(n, want, now); continue; }
      if (t.diffT < 0) { t.diffT = now; } else if (now - t.diffT > 30000) { this.tune(n, want, now); }
    }
  }
  private tune(n: 1 | 2, v: VorLike, now: number): void {
    const t = this.nav[n];
    t.station = v; t.ident = v.ident; t.diffT = -1; t.cmdT = now;
    if (Math.abs(this.host.navMhz(n) - v.mhz) > 0.004) { this.host.setNav(n, v.mhz); t.fmsChanged = true; }
    t.cmd = v.mhz;
  }
  /** Table 6-3 usability by class / altitude / distance / line of sight */
  public usable(v: VorLike): boolean {
    const p = this.fms.host.pos(), h = this.fms.host.altFt(), d = gcNm(p.lat, p.lon, v.lat, v.lon);
    const los = 1.23 * Math.sqrt(Math.max(h - v.elevFt, 0)) + 10;
    switch (v.cls) {
      case 'T': return h <= 12000 && d <= 40;
      case 'H': return d <= Math.min(130, los);
      default: return h <= 18000 && d <= Math.min(70, los + 30);
    }
  }
  /** station priority (INFERRED, MI-3): TO waypoint VOR, next VOR waypoints, nearest usable VOR/DMEs */
  private priority(): VorLike[] {
    const f = this.fms, out: VorLike[] = [], seen = new Set<string>();
    // v1.34: NOTAM'd navaids (POS SENSORS > VOR/DME > NOTAM) are not autotuned (INFERRED - the POM: not used for position computations)
    const push = (v: VorLike | undefined): void => { if (v && v.vor && !seen.has(v.ident) && this.usable(v) && !f.sensors.isNotam(v.ident)) { seen.add(v.ident); out.push(v); } };
    const rows = f.rows();
    for (const r of rows.filter(x => !x.isFrom).slice(0, 4)) {
      const fx = r.leg.leg.fixIcaoStruct;
      if (fx && ICAO.isValueFacility(fx) && ICAO.getFacilityTypeFromValue(fx) === FacilityType.VOR) { push(this.cands.find(v => v.ident === fx.ident && Math.abs(v.lat - (r.leg.calculated?.endLat ?? v.lat)) < 0.05)); }
    }
    for (const v of this.cands.filter(x => x.vor && x.dme)) { push(v); }
    for (const v of this.cands.filter(x => x.vor)) { push(v); }
    void facType;
    return out;
  }
  // ---------------------------------------------------------------------------------------------- v0.70 ILS / LOC approach
  /** the approach selection the localizer was set up for ('' none) - and its selection object (each activation is a new one) */
  public ilsDone = ''; private ilsSel: object | null = null;
  /** v0.70 (the author 2026-10-14: 'if we're doing an LNAV transition to an ILS it should auto tune and select the correct front course. If
   *  it's just a vector it stays manual'): with an ILS / LOC / LDA / SDF / BC approach in the plan and the aircraft flying its
   *  transition in LNAV (LNAV engaged - fms.ext.lnav - and the TO leg in the approach segment, not the missed approach), both NAV radios
   *  are tuned to the localizer and both course pointers set to its front course, once per approach selection.  A radio on FMS
   *  DISABLED (M) or in use as a navigation source (V) is left alone; the tuned radios become R (the VOR autotune leaves them, *DELETE*
   *  gives them back).  On vectors (HDG) nothing is changed.  Frequency: the runway's ILS (else the airport frequency named after the
   *  runway - as ApproachUtils); course: the localizer course, else the runway course (magnetic).  INFERRED trigger. */
  private ilsUpdate(now: number): void {
    const f = this.fms, ap = f.dest as AirportFacility | null, sel = f.arr;
    const a: ApproachProcedure | undefined = ap && sel && sel.appr >= 0 && ap.approaches ? ap.approaches[sel.appr] : undefined;
    if (!a || !ap || LOC_APPR.indexOf(a.approachType as number) < 0) { this.ilsDone = ''; this.ilsSel = null; return; }
    const key = `${ap.icaoStruct.ident}/${sel!.appr}/${sel!.apprTrans}/${sel!.rwy || ''}`;
    if ((this.ilsDone === key && this.ilsSel === sel) || !f.ext['lnav'] || f.missedActive) { return; }
    const p = f.plan, act = p.activeLateralLeg, s = p.getSegment(SEG.APPR);
    const l = p.tryGetLeg(act);
    if (!l || !s.legs.length || act < s.offset || act >= s.offset + s.legs.length || BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { return; }
    // (ApproachUtils.getFrequencyFromAirport needs the sim's global ApproachType enum - the RunwayUtils lookups it makes, directly)
    const fq = (a.approachType === 11 ? RunwayUtils.getBcFrequency(ap, a.runwayNumber, a.runwayDesignator)
      : RunwayUtils.getLocFrequency(ap, a.runwayNumber, a.runwayDesignator)) as unknown as { freqMHz: number; localizerCourse?: number } | undefined;
    this.ilsDone = key; this.ilsSel = sel;
    if (!fq || !(fq.freqMHz >= 108 && fq.freqMHz < 112.0)) { return; }      // no localizer in the data base: stays manual
    let crs = fq.localizerCourse;
    if (!(typeof crs === 'number' && isFinite(crs) && crs > 0)) {
      const rw = RunwayUtils.matchOneWayRunway(ap, a.runwayNumber, a.runwayDesignator);
      crs = rw ? rw.course - f.host.magvar() : NaN;
    }
    for (const n of [1, 2] as const) {
      const m = this.mode(n); if (m === 'M' || m === 'V') { continue; }
      const t = this.nav[n];
      if (Math.abs(this.host.navMhz(n) - fq.freqMHz) > 0.004) { this.host.setNav(n, fq.freqMHz); }
      Object.assign(t, { base: 'REMOTE', cmd: fq.freqMHz, cmdT: now, fmsChanged: true, ident: '', station: null, diffT: -1 });
      if (crs !== undefined && isFinite(crs) && this.host.setCrs) { const c = Math.round(((crs % 360) + 360) % 360); this.host.setCrs(n, c === 0 ? 360 : c); }
    }
  }
  // ---------------------------------------------------------------------------------------------- CDU tuning
  /** NAV n by ident (RT-3.2) or frequency (RT-3.3) - mode R; M -> UNABLE TUNE REQUEST */
  public async tuneNav(n: 1 | 2, e: string): Promise<string | null> {
    if (this.mode(n) === 'M') { return 'UNABLE TUNE REQUEST'; }
    const t = this.nav[n], now = Date.now();
    if (/^1?\d{2}(\.\d{1,2})?$/.test(e) || /^\d{2,3}$/.test(e)) {
      let v = parseFloat(e); if (v < 100) { v += 100; }
      const ok = (v >= 108 && v <= 117.95) || (v >= 133.3 && v <= 135.95);
      if (!ok || Math.abs(Math.round(v * 20) - v * 20) > 1e-6) { return 'INVALID ENTRY'; }
      const isLoc = v < 112 && Math.floor(v * 10 + 1e-6) % 2 === 1;
      const c = isLoc ? undefined : this.cands.find(x => Math.abs(x.mhz - v) < 0.005);
      this.host.setNav(n, v); Object.assign(t, { base: 'REMOTE', cmd: v, cmdT: now, fmsChanged: false, ident: c ? c.ident : '', station: c || null });
      return null;
    }
    if (!/^[A-Z0-9]{1,4}$/.test(e)) { return 'INVALID ENTRY'; }
    let v: VorLike | undefined = this.cands.find(x => x.ident === e);
    if (!v) {
      const fs = await this.fms.nav.search(e);
      const vf = fs.find(x => facType(x) === FacilityType.VOR) as unknown as { freqMHz: number; lat: number; lon: number } | undefined;
      if (!vf) { return fs.length ? 'NOT A NAVAID' : 'NOT IN DATA BASE'; }
      v = { ident: e, mhz: vf.freqMHz, lat: vf.lat, lon: vf.lon, elevFt: 0, cls: 'U', vor: true, dme: false, icao: (vf as unknown as { icaoStruct: never }).icaoStruct };
    }
    this.host.setNav(n, v.mhz); Object.assign(t, { base: 'REMOTE', cmd: v.mhz, cmdT: now, fmsChanged: false, ident: e, station: v });
    return null;
  }
  /** *DELETE* on the NAV line: back to autotune (RT-8) */
  public setAuto(n: 1 | 2): string | null {
    if (this.mode(n) === 'M') { return 'UNABLE TUNE REQUEST'; }
    const t = this.nav[n]; t.base = 'AUTO'; t.station = null; t.diffT = -1; t.cmd = this.host.navMhz(n); t.cmdT = Date.now(); this.planRev = -1; this.lastRun = -1e9;
    return null;
  }
  public tuneOther(kind: 'ADF1' | 'ADF2' | 'COM1' | 'COM2' | 'XPDR', e: string): string | null {
    if (!this.host.fmsEnabled()) { return 'UNABLE TUNE REQUEST'; }
    const v = parseFloat(e);
    if (kind === 'XPDR') {
      if (!/^[0-7]{4}$/.test(e)) { return 'INVALID ENTRY'; }
      this.host.setXpdr(parseInt(e, 10));
    } else if (kind[0] === 'A') {
      if (!/^\d{3,4}(\.[05])?$/.test(e) || !((v >= 100 && v <= 1799.5) || (v >= 2179 && v <= 2185))) { return 'INVALID ENTRY'; }
      this.host.setAdf(kind === 'ADF1' ? 1 : 2, v);
    } else {
      let m = v; if (!/^\d{2,3}(\.\d{1,3})?$/.test(e)) { return 'INVALID ENTRY'; } if (m < 100) { m += 100; }
      if (m < 118 || m > 151.975) { return 'INVALID ENTRY'; }
      this.host.setCom(kind === 'COM1' ? 1 : 2, m);
    }
    const o = this.last[kind]; this.last[kind] = { v: kind === 'XPDR' ? parseInt(e, 10) : kind[0] === 'C' && v < 100 ? v + 100 : v, t: Date.now(), prev: o ? o.v : 0 };
    return null;
  }
  /** the six closest VHF navaids (NAV 1 / NAV 2 page, fig 6-138) */
  public closest6(): VorLike[] { return this.cands.slice(0, 6); }
}
