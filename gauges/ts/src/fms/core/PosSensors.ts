// DO328JET FMS - position sensors (v1.34, 2026-10-26): navigation mode, sensor / radio deselection, NOTAM'd navaids, failed sensors,
// DR and DGRAD.  FMZ-2000 POM A28-1146-133 p. 6-82..6-101 (Position Sensors: Navigation Modes, FMS Position Update, Sensor Status
// Pages, Notices To Airmen, Sensors Being Used, Table 6-3, Procedures 6-13 / 6-14), p. 3-10..3-13 (DR / DGRAD / APRCH, Tables 3-3 /
// 3-4), p. 6-152 (MAINTENANCE 2/3 failed sensors, SENSOR HISTORY), sec. 11 messages.
// 328JET installation (INFERRED, as PROGRESS 1 'GPS LRN=1' and POSITION INIT 'GPS 1 POS' already assume): one GPS (GPS 1), no IRS (the
// 328JET has AHRS), the two NAV / DME receivers.
//   Priority GPS > DME/DME > VOR/DME (> IRS: none) > DR (6-82).  GPS selected and valid -> GPS ('weighted at 100 %: the FMS position is
//   equal to the GPS position').  GPS deselected (POS SENSORS *DELETE*, Procedure 6-13) -> radio updating: DME/DME with two or more
//   usable DME stations (Table 6-3 class / altitude / distance limits - Tuner.usable - and not NOTAM'd) on a DME receiver that is not
//   deselected; else VOR/DME on a NAV receiver (not deselected) receiving a usable co-located VOR/DME it is tuned to; else DR.
//   DR annunciator after 2 min in DR (3-10) with NO POSITION SENSORS; DGRAD (3-10 / 3-11) when the FMS is the EFIS navigation source
//   and the sensors are not approved for the phase (Table 3-3: any radio mode enroute / terminal; Table 3-4 approaches: GPS - GPS only,
//   NDB - GPS or DME/DME, VOR / VORDME - any; DR - none) with NO REQUIRED SENSORS; DGRAD goes out when DR lights.  APRCH needs the
//   approved sensors too (Appr.ts).
//   NOT MODELLED: the position solutions - the sim gives the FMS the true aircraft position in every mode (no DME/DME or VOR/DME error,
//   no DR drift); the GPS has no failure source (always valid, NAVIGATION).  The mode, annunciators, approach gating and the sensor
//   pages follow the logic above.
//   Scanning DME (INFERRED): besides the station its NAV is tuned to, each DME receiver is given two FMS-tuned channels = the nearest
//   usable DME stations not tuned on NAV 1 / 2 (receiver 1 the first two, receiver 2 the next two); their distances are computed from
//   the FMS position (slant range) - the sim's DME has no scanning channels.  A station is 'T' (tuned, being verified) for its first
//   10 s on a receiver, then 'U' when the radio mode uses it (6-100).
//   NOTAM NAVAIDS (6-99): 3 PERMANENT (data store, until removed) + 3 TEMPORARY (cleared at FMS power-up) stations, not used for
//   position updating and not autotuned (Tune.ts).  Deselections reset at FMS power-up (INFERRED).
//   Failed sensors (as the FMS senses them): ADC 1 / 2 and AHRS 1 / 2 from the failure system (L:DO328_FAIL_ADC_n / _AHRS_n); ADC n
//   FAILED (alerting) when one fails.  SENSOR HISTORY = failed since this flight's take-off and not failed now.
import type { Fms } from './Fms';
import type { VorLike } from './NavData';
import { Store } from './Store';

export type NavMode = 'GPS' | 'DME/DME' | 'VOR/DME' | 'DR';
/** what the FMS receives from NAV / DME receiver n */
export interface NavRx { mhz: number; ident: string; hasNav: boolean; hasDme: boolean; dmeNm: number; radial: number }
export interface SensIn { now: number; rx(n: 1 | 2): NavRx; fmsSrc: boolean; failed: string[] }
export interface Notam { ident: string; region: string }
export interface DmeCh { st: VorLike; nm: number }
export const NOTAM_KEY = 'DO328_FMS_NOTAM';
export const DR_DELAY_MS = 120000, VERIFY_MS = 10000;
export const MSG_NO_POS = 'NO POSITION SENSORS', MSG_NO_REQ = 'NO REQUIRED SENSORS';
const RX: (1 | 2)[] = [1, 2];

function distNm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = Math.PI / 180, a = Math.sin((lat2 - lat1) * r / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin((lon2 - lon1) * r / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(a))) * 3440.065;
}

export class PosSensors {
  public gpsDesel = false;
  public readonly radDesel: Record<1 | 2, boolean> = { 1: false, 2: false };
  public perm: (Notam | null)[] = [null, null, null];
  public temp: (Notam | null)[] = [null, null, null];
  public mode: NavMode = 'GPS';
  public dr = false; public dgrad = false;
  /** sensors failed now / failed since take-off and recovered */
  public failed: string[] = []; public history: string[] = [];
  /** per receiver: the station its NAV is tuned to (when received) and its FMS-tuned scanning channels */
  public readonly tuned: Record<1 | 2, VorLike | null> = { 1: null, 2: null };
  public readonly scan: Record<1 | 2, DmeCh[]> = { 1: [], 2: [] };
  /** receiver giving the VOR/DME position (0 none) */
  public vorRx: 0 | 1 | 2 = 0;
  private flightFailed: string[] = [];
  private seen = new Map<string, number>();
  private drSince = -1; private wasAir = false; private now = 0;

  constructor(private readonly persist = true) { this.loadPerm(); }

  /** no GPS failure source in the sim */
  public gpsValid(): boolean { return true; }
  /** long range navigation sensors in use (PROGRESS 1 'LRN=') */
  public lrn(): number { return this.gpsValid() && !this.gpsDesel ? 1 : 0; }
  public isNotam(ident: string): boolean { return [...this.perm, ...this.temp].some(n => !!n && n.ident === ident); }
  public setNotam(perm: boolean, k: number, n: Notam | null): void {
    (perm ? this.perm : this.temp)[k] = n;
    if (perm && this.persist) { Store.setJson(NOTAM_KEY, this.perm); }
  }
  /** FMS power-up: temporary NOTAMs gone (6-99), deselections back to normal */
  public powerUp(): void {
    this.temp = [null, null, null]; this.gpsDesel = false; this.radDesel[1] = false; this.radDesel[2] = false;
    this.drSince = -1; this.dr = false; this.dgrad = false; this.seen.clear(); this.loadPerm();
  }
  /** station on receiver n: T while being verified */
  public verifying(n: 1 | 2, ident: string): boolean { const t = this.seen.get(`${n}:${ident}`); return t !== undefined && this.now - t < VERIFY_MS; }
  /** station on receiver n used for the radio position (U) */
  public used(n: 1 | 2, ident: string): boolean {
    if (this.radDesel[n] || this.verifying(n, ident)) { return false; }
    const tu = this.tuned[n];
    if (this.mode === 'DME/DME') { return (!!tu && tu.dme && tu.ident === ident) || this.scan[n].some(s => s.st.ident === ident); }
    if (this.mode === 'VOR/DME') { return this.vorRx === n && !!tu && tu.ident === ident; }
    return false;
  }
  /** sensors approved for an approach (Table 3-4; msfs-sdk ApproachType 1 GPS 2 VOR 3 NDB 8 VORDME 9 NDBDME 10 RNAV) */
  public approvedFor(type: number): boolean {
    const m = this.mode;
    if (m === 'DR') { return false; }
    if (type === 1 || type === 10) { return m === 'GPS'; }
    if (type === 3 || type === 9) { return m === 'GPS' || m === 'DME/DME'; }
    return true;
  }

  /** one update (instrument tick, after the approach mode); returns the messages to show */
  public update(fms: Fms, x: SensIn): { text: string; alert: boolean }[] {
    const out: { text: string; alert: boolean }[] = [];
    this.now = x.now;
    const t = fms.tune, cands = t ? t.cands : [], p = fms.host.pos(), alt = fms.host.altFt();
    const ok = (v: VorLike): boolean => !this.isNotam(v.ident) && !!t && t.usable(v);
    // stations the NAV receivers are tuned to and receive
    for (const n of RX) {
      const r = x.rx(n);
      this.tuned[n] = (r.hasNav || r.hasDme) && r.mhz >= 108 ? cands.find(v => Math.abs(v.mhz - r.mhz) < 0.005 && (!r.ident || v.ident === r.ident)) || null : null;
    }
    const onNav = new Set<string>(RX.map(n => this.tuned[n]).filter((v): v is VorLike => !!v).map(v => v.ident));
    const pool = cands.filter(v => v.dme && ok(v) && !onNav.has(v.ident));
    const slant = (v: VorLike): number => { const d = distNm(p.lat, p.lon, v.lat, v.lon), h = Math.max(0, alt - v.elevFt) / 6076.12; return Math.sqrt(d * d + h * h); };
    this.scan[1] = this.radDesel[1] ? [] : pool.slice(0, 2).map(st => ({ st, nm: slant(st) }));
    this.scan[2] = this.radDesel[2] ? [] : (pool.length >= 4 ? pool.slice(2, 4) : pool.slice(0, 2)).map(st => ({ st, nm: slant(st) }));
    // first-seen times (T) per receiver
    const keys = new Set<string>();
    for (const n of RX) {
      const ids = [...(this.tuned[n] ? [this.tuned[n]!.ident] : []), ...this.scan[n].map(s => s.st.ident)];
      for (const id of ids) { const k = `${n}:${id}`; keys.add(k); if (!this.seen.has(k)) { this.seen.set(k, x.now); } }
    }
    for (const k of [...this.seen.keys()]) { if (!keys.has(k)) { this.seen.delete(k); } }
    // navigation mode
    const dmeIds = new Set<string>(); let vorRx: 0 | 1 | 2 = 0;
    for (const n of RX) {
      if (this.radDesel[n]) { continue; }
      const v = this.tuned[n], r = x.rx(n);
      if (v && v.dme && r.hasDme && ok(v)) { dmeIds.add(v.ident); }
      for (const s of this.scan[n]) { dmeIds.add(s.st.ident); }
      if (!vorRx && v && v.vor && v.dme && r.hasNav && r.hasDme && ok(v)) { vorRx = n; }
    }
    this.vorRx = vorRx;
    this.mode = !this.gpsDesel && this.gpsValid() ? 'GPS' : dmeIds.size >= 2 ? 'DME/DME' : vorRx ? 'VOR/DME' : 'DR';
    // DR (after 2 min) and DGRAD
    if (this.mode === 'DR') { if (this.drSince < 0) { this.drSince = x.now; } } else { this.drSince = -1; }
    const dr = this.drSince >= 0 && x.now - this.drSince >= DR_DELAY_MS;
    if (dr && !this.dr) { out.push({ text: MSG_NO_POS, alert: true }); }
    this.dr = dr;
    const ap = fms.appr;
    const dg = !dr && x.fmsSrc && (this.mode === 'DR' || (!!ap && ap.geom && !this.approvedFor(ap.apprType())));
    if (dg && !this.dgrad) { out.push({ text: MSG_NO_REQ, alert: true }); }
    this.dgrad = dg;
    // failed sensors, history for this flight
    const air = fms.airborne();
    if (air && !this.wasAir) { this.flightFailed = []; }
    this.wasAir = air;
    for (const f of x.failed) {
      if (this.failed.indexOf(f) < 0 && /^ADC [12]$/.test(f)) { out.push({ text: `${f} FAILED`, alert: true }); }
      if (air && this.flightFailed.indexOf(f) < 0) { this.flightFailed.push(f); }
    }
    this.failed = [...x.failed];
    this.history = this.flightFailed.filter(f => this.failed.indexOf(f) < 0);
    return out;
  }

  private loadPerm(): void {
    if (!this.persist) { return; }
    const a = Store.json<unknown>(NOTAM_KEY, []);
    this.perm = [0, 1, 2].map(k => {
      const v = Array.isArray(a) ? a[k] as Notam | null : null;
      return v && typeof v.ident === 'string' && /^[A-Z0-9]{1,3}$/.test(v.ident) ? { ident: v.ident, region: typeof v.region === 'string' ? v.region : '' } : null;
    });
  }
}
