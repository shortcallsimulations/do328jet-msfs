/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - RT-910 TCAS II computer (traffic + weather build, 2026-10-09; the author: 'Traffic + weather').  Runs in the FMS gauge (its own
// power and update, before the FMS power check) on the msfs-sdk TCAS II logic (Tcas / TcasIISensitivity / DefaultTcasIntruder: TA / RA
// threat detection, sensitivity levels, RA sense / strength / reversal selection).  Outputs = L:vars (shared/TcasDefs.ts TC) for the PFDs,
// the aural logic and the TCAS ALRT lamps, and the traffic list for the MFDs on the flow-event map bus (+ data store fallback).
// TMJ 34 ch. 13:
//   * mode from the RMU ATC / TCAS window (L:DO328_XPDR_MODE: 0 STANDBY, 1 ATC ON, 2 ATC ALT, 3 TA ONLY, 4 TA/RA - only TA ONLY and
//     TA/RA operate the TCAS; 13.4.3.3); the TCAS reports TCAS OFF otherwise (QRH 11-11)
//   * TA 35-45 s / RA 20-30 s before the collision area (13.5.3) = the sdk TCAS II sensitivity levels (tau 20-48 s by altitude)
//   * aurals: 'TRAFFIC, TRAFFIC' for a new TA (13.5.5.1), RA messages by type (TCAS II v7.0, shared/TcasDefs raAural), 'CLEAR OF CONFLICT'
//   * self test (13.5.9.1): RMU TST with the cursor in an ATC / TCAS window (or MFD TEST menu TCAS): 'TCAS TEST', test pattern 8 s,
//     'TCAS PASS'; aborted by a real TA / RA.  Power-on self test (13.5.9.2) = the same without the MFD pattern.
// Standard TCAS II inhibits (FAA TCAS II v7 booklet; the 328JET values are not documented - INFERRED standard): RAs inhibited below
// 1000 ft radio altitude (1100 ft descending) = automatic TA ONLY; DESCEND below 1100 ft, INCREASE DESCENT below 1450 ft; 'TRAFFIC'
// aural inhibited below 500 ft; intruders less than 360 ft above the ground (own radio altitude below 1750 ft) are on-ground traffic and
// not tracked (360 ft: FAA 'Introduction to TCAS II v7.1', v1.18 - was 380).
// Power: 115 V AC BUS 1 (QRH bus equipment list: TCAS 'S7' in the same inverter 115 V column as the GPWS - inverter 1
// INFERRED; TMJ 24: '300 VA for TCAS' static inverter).
// Sim traffic: the sim's air-traffic list (Coherent JS_LISTENER_AIR_TRAFFIC GET_AIR_TRAFFIC, as the sdk TrafficInstrument) at 2 Hz, speeds
// from position differences (exponential smoothing, 2 s); plus the EFB test intruders (sim aid).
import {
  DefaultTcasIntruder, EventBus, GeoPoint, GeoPointInterface, NumberUnit, NumberUnitInterface, Subject, Tcas, TcasAlertLevel, TcasIISensitivity,
  TcasIntruder, TcasOperatingMode, TcasOwnAirplaneDataProvider, TrafficContact, TrafficInstrument, UnitFamily, UnitType,
} from '@microsoft/msfs-sdk';
import { LVL, NO_RED_HI, NO_RED_LO, TC, TCAS_VOICE, TEST_BANDS, TEST_MS, TEST_SCEN, TMODE, TcasPub, TcasTgt, raAural, raBands } from '../../shared/TcasDefs';
import { RA_ZERO_FT } from '../../shared/Radalt';

const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const NM_PER_RAD = 3440.065;
const BUS_AC115_1 = 19;                                         // shared/ElecTopology BUS.AC115_BUS_1

/** sim air-traffic entry (Coherent GET_AIR_TRAFFIC) */
export interface TrafficEntry { uId: number; name: string; lat: number; lon: number; alt: number; heading: number }
export type TrafficFetch = () => Promise<TrafficEntry[] | null>;

// ------------------------------------------------------------------------------------------------ traffic contacts
class Contact implements TrafficContact {
  public name = '';
  private readonly _pos = new GeoPoint(NaN, NaN); public readonly lastPosition = this._pos.readonly;
  private readonly _alt = UnitType.FOOT.createNumber(NaN); public readonly lastAltitude = this._alt.readonly;
  public lastHeading = NaN; public lastContactTime = NaN;
  private readonly _gs = UnitType.KNOT.createNumber(NaN); public readonly groundSpeed = this._gs.readonly;
  public groundTrack = NaN;
  private readonly _vs = UnitType.FPM.createNumber(NaN); public readonly verticalSpeed = this._vs.readonly;
  private vx = NaN; private vy = NaN;                          // smoothed kt east / north
  public synth = false;
  constructor(public readonly uid: number) { }

  public predict(simTime: number, posOut: GeoPoint, altOut: NumberUnit<UnitFamily.Distance>): void {
    if (this._gs.isNaN()) { posOut.set(NaN, NaN); altOut.set(NaN); return; }
    const dt = simTime - this.lastContactTime;
    this._pos.offset(this.groundTrack, this._gs.number * dt / 3600000 / NM_PER_RAD, posOut);
    this._alt.add(this._vs.number * dt / 60000, UnitType.FOOT, altOut);
  }
  /** sim traffic: speeds from the position / altitude change, smoothed (time constant 2 s, as the sdk) */
  public feed(simTime: number, lat: number, lon: number, altFt: number, hdg: number, name: string): void {
    const dt = (simTime - this.lastContactTime) / 1000;
    if (isFinite(dt) && dt > 0.05 && dt < 10) {
      const p = this._pos, dist = p.distance(lat, lon) * NM_PER_RAD, brg = p.bearingTo(lat, lon) * Math.PI / 180;
      const vx = dist / (dt / 3600) * Math.sin(brg), vy = dist / (dt / 3600) * Math.cos(brg), vs = (altFt - this._alt.number) / (dt / 60);
      const a = 1 - Math.exp(-dt / (2 / Math.LN2));
      if (isNaN(this.vx)) { this.vx = vx; this.vy = vy; this._vs.set(vs); }
      else { this.vx += (vx - this.vx) * a; this.vy += (vy - this.vy) * a; this._vs.set(this._vs.number + (vs - this._vs.number) * a); }
      const gs = Math.hypot(this.vx, this.vy);
      if (gs < 1500) { this._gs.set(gs); this.groundTrack = (Math.atan2(this.vx, this.vy) * 180 / Math.PI + 360) % 360; }
      else { this.reset(); }
    } else if (!(isFinite(dt) && dt >= 0 && dt <= 0.05)) { this.reset(); }
    this.name = name; this._pos.set(lat, lon); this._alt.set(altFt); this.lastHeading = hdg; this.lastContactTime = simTime;
  }
  /** test intruder: exact kinematics */
  public exact(simTime: number, lat: number, lon: number, altFt: number, gs: number, trk: number, vs: number): void {
    this.name = 'TEST'; this._pos.set(lat, lon); this._alt.set(altFt); this._gs.set(gs); this.groundTrack = trk; this._vs.set(vs);
    this.lastHeading = trk; this.lastContactTime = simTime;
  }
  private reset(): void { this.vx = this.vy = NaN; this._gs.set(NaN); this._vs.set(NaN); this.groundTrack = NaN; }
}

/** the part of the sdk TrafficInstrument the Tcas uses (contacts by uid + the added / removed events on its bus) */
class TrafficSource {
  public readonly contacts = new Map<number, Contact>();
  private busy = false; private lastFetch = -1e12;
  constructor(private readonly bus: EventBus, private readonly fetch: TrafficFetch) { }
  public getContact(uid: number): TrafficContact | undefined { return this.contacts.get(uid); }
  public forEachContact(fn: (c: TrafficContact) => void): void { this.contacts.forEach(fn); }
  private add(c: Contact): void { this.contacts.set(c.uid, c); this.bus.pub('traffic_contact_added', c.uid, false, false); }
  public remove(uid: number): void { if (this.contacts.delete(uid)) { this.bus.pub('traffic_contact_removed', uid, false, false); } }
  public clear(): void { Array.from(this.contacts.keys()).forEach(u => this.remove(u)); }
  /** sim traffic at 2 Hz; contacts not seen for 10 s are dropped */
  public poll(simTime: number): void {
    if (this.busy || Math.abs(simTime - this.lastFetch) < 500) { return; }
    this.busy = true; this.lastFetch = simTime;
    this.fetch().then(list => {
      this.busy = false;
      if (!list) { return; }
      for (const e of list) {
        if (!e || !isFinite(e.lat) || !isFinite(e.lon) || !isFinite(e.alt)) { continue; }
        let c = this.contacts.get(e.uId);
        if (!c) { c = new Contact(e.uId); c.feed(simTime, e.lat, e.lon, e.alt * 3.28084, e.heading, e.name || ''); this.add(c); }
        else { c.feed(simTime, e.lat, e.lon, e.alt * 3.28084, e.heading, e.name || ''); }
      }
      this.contacts.forEach(c => { if (!c.synth && Math.abs(simTime - c.lastContactTime) > 10000) { this.remove(c.uid); } });
    }, () => { this.busy = false; });
  }
  public synth(uid: number, simTime: number, s: { lat: number; lon: number; alt: number; gs: number; trk: number; vs: number }): void {
    let c = this.contacts.get(uid);
    const isNew = !c;
    if (!c) { c = new Contact(uid); c.synth = true; }
    c.exact(simTime, s.lat, s.lon, s.alt, s.gs, s.trk, s.vs);
    if (isNew) { this.add(c); }
  }
}

/** the sim's traffic list (Coherent view listener, as the sdk TrafficInstrument) */
declare const RegisterViewListener: ((name: string, cb?: () => void) => { call(fn: string, ...a: unknown[]): Promise<unknown> }) | undefined;
let trafficL: Promise<{ call(fn: string, ...a: unknown[]): Promise<unknown> }> | null = null;
export const simTraffic: TrafficFetch = async () => {
  if (typeof RegisterViewListener === 'undefined') { return null; }
  if (!trafficL) { trafficL = new Promise(res => { const l = RegisterViewListener!('JS_LISTENER_AIR_TRAFFIC', () => res(l)); }); }
  const l = await Promise.race([trafficL, new Promise<null>(r => setTimeout(() => r(null), 3000))]); if (!l) { return null; }
  const d = await Promise.race([l.call('GET_AIR_TRAFFIC'), new Promise<null>(r => setTimeout(() => r(null), 1000))]);
  return Array.isArray(d) ? d as TrafficEntry[] : null;
};

// ------------------------------------------------------------------------------------------------ own aircraft + the TCAS logic
class OwnData implements TcasOwnAirplaneDataProvider {
  public readonly gp = new GeoPoint(0, 0);
  public readonly position = Subject.create<GeoPointInterface>(this.gp);
  public readonly geoAlt = UnitType.FOOT.createNumber(0); public readonly geometricAltitude = Subject.create<NumberUnitInterface<UnitFamily.Distance>>(this.geoAlt);
  public readonly pAlt = UnitType.FOOT.createNumber(0); public readonly pressureAltitude = Subject.create<NumberUnitInterface<UnitFamily.Distance>>(this.pAlt);
  public readonly groundTrack = Subject.create(0);
  public readonly gsN = UnitType.KNOT.createNumber(0); public readonly groundSpeed = Subject.create<NumberUnitInterface<UnitFamily.Speed>>(this.gsN);
  public readonly vsN = UnitType.FPM.createNumber(0); public readonly verticalSpeed = Subject.create<NumberUnitInterface<UnitFamily.Speed>>(this.vsN);
  public readonly raN = UnitType.FOOT.createNumber(0); public readonly radarAltitude = Subject.create<NumberUnitInterface<UnitFamily.Distance>>(this.raN);
  public readonly isOnGround = Subject.create<boolean | undefined>(false);
  public ra = 0; public alt = 0; public vs = 0;
  public refresh(): void {
    this.gp.set(num('PLANE LATITUDE', 'degree latitude'), num('PLANE LONGITUDE', 'degree longitude'));
    this.alt = num('PLANE ALTITUDE', 'feet'); this.geoAlt.set(this.alt);
    this.pAlt.set(num('PRESSURE ALTITUDE', 'feet'));
    this.groundTrack.set(num('GPS GROUND TRUE TRACK', 'degrees')); this.gsN.set(num('GROUND VELOCITY', 'knots'));
    this.vs = num('VERTICAL SPEED', 'feet per minute'); this.vsN.set(this.vs);
    this.ra = num('RADIO HEIGHT', 'feet') - RA_ZERO_FT; this.raN.set(this.ra);   // v1.13: shared/Radalt.ts
    this.isOnGround.set(num('SIM ON GROUND', 'bool') > 0.5);
  }
}

class Do328Tcas extends Tcas<DefaultTcasIntruder, TcasIISensitivity> {
  constructor(bus: EventBus, src: TrafficSource, private readonly own: OwnData) {
    super(bus, src as unknown as TrafficInstrument, {
      maxIntruderCount: 30, realTimeUpdateFreq: 2, simTimeUpdateFreq: 2, hasActiveSurveillance: true, ownAirplaneDataProvider: own,
      raOptions: {
        allowClimb: () => true, allowIncreaseClimb: () => true,                 // no climb inhibit documented for the 328JET
        allowDescend: () => own.ra >= 1100, allowIncreaseDescent: () => own.ra >= 1450,
      },
    });
  }
  protected createSensitivity(): TcasIISensitivity { return new TcasIISensitivity(); }
  protected createIntruderEntry(c: TrafficContact): DefaultTcasIntruder { return new DefaultTcasIntruder(c); }
  protected updateSensitivity(): void { this.sensitivity.updateLevel(this.own.pAlt, this.own.raN); }
  /** on-ground traffic (own radio altitude below 1750 ft, intruder less than 360 ft above the ground) is not tracked */
  protected filterIntruder(i: DefaultTcasIntruder): boolean { return !onGround(this.own, i.altitude.asUnit(UnitType.FOOT)); }
}
/** FAA 'Introduction to TCAS II v7.1': an intruder within 360 ft of the ground estimate (own baro altitude - radio altitude) is on-ground */
export const GROUND_BAND_FT = 360;
export function onGround(own: { ra: number; alt: number }, intruderAlt: number): boolean {
  return own.ra < 1750 && intruderAlt < own.alt - own.ra + GROUND_BAND_FT;
}

// ------------------------------------------------------------------------------------------------ the computer
export interface TcasOut { mode: number; raType: string | null; voiceQ: string[] }

export class TcasComputer {
  private readonly bus = new EventBus(() => ({ sendSyncedEvent: (): void => { /* local */ } }), false);
  private readonly src: TrafficSource;
  private readonly own = new OwnData();
  private readonly tcas: Do328Tcas;
  private powered = false; private poweredAt = 0;
  private testN = NaN; private testT = -1e12; private testPost = false; private testEnd = 0;
  private primary: string | null = null;
  private taN = 0; private raN = 0;
  private voiceQ: string[] = []; private vseq = 0; private lastVoice = 0;
  private simN = 0; private scenT = 0; private scen0 = 0; private scen: { lat: number; lon: number; alt: number; gs: number; trk: number; vs: number } | null = null;
  private lastPub = 0; private pubSeq = 0; private lastStore = 0;
  private lv: Record<string, number> = {};
  public mode: number = TMODE.NOPWR;
  public lastPub_: TcasPub | null = null;

  constructor(fetch: TrafficFetch = simTraffic, private readonly publish: (p: TcasPub) => void = () => { /* none */ }) {
    this.src = new TrafficSource(this.bus, fetch);
    this.tcas = new Do328Tcas(this.bus, this.src, this.own);
    this.tcas.init();
    const sub = this.tcas.getEventSubscriber();
    sub.on('tcas_ta_intruder_count').handle(n => { this.taN = n; });
    sub.on('tcas_ra_intruder_count').handle(n => { this.raN = n; });
    sub.on('tcas_intruder_alert_changed').handle(i => this.onAlert(i));
  }
  private prevLvl = new Map<TcasIntruder, number>();
  private onAlert(i: TcasIntruder): void {
    const lv = i.alertLevel.get(), was = this.prevLvl.get(i) ?? TcasAlertLevel.None;
    this.prevLvl.set(i, lv);
    // 'TRAFFIC, TRAFFIC' for a new TA (not when it comes down from an RA, not while an RA is active, not below 500 ft)
    if (lv === TcasAlertLevel.TrafficAdvisory && was < TcasAlertLevel.TrafficAdvisory && !this.primary && !(this.own.ra < 500 && !this.own.isOnGround.get())) {
      this.say('R_TRAFFIC');
    }
  }
  private say(id: string): void { if (this.voiceQ.indexOf(id) < 0) { this.voiceQ.push(id); } }
  private set(k: string, v: number): void { if (this.lv[k] !== v) { this.lv[k] = v; setL(k, v); } }

  /** every gauge tick (20 Hz) */
  public update(now: number): void {
    const simTime = num('E:ABSOLUTE TIME', 'seconds') * 1000;
    const on = (v => v > 98 && v < 132)(num(`ELECTRICAL BUS VOLTAGE:${BUS_AC115_1}`, 'volts'));
    if (on && !this.powered) { this.poweredAt = now; this.testT = -1e12; this.testPost = true; }
    if (!on && this.powered) { this.src.clear(); this.voiceQ = []; }
    this.powered = on;
    this.own.refresh();
    const sel = Math.round(num('L:DO328_XPDR_MODE'));
    // self test: power-on (2 s after power, no MFD pattern) or commanded (RMU / MFD counter)
    const tn = num(TC.TEST_N);
    if (isNaN(this.testN)) { this.testN = tn; }
    if (tn !== this.testN) { this.testN = tn; if (on) { this.startTest(now, false); } }
    if (on && this.testPost && now - this.poweredAt > 2000) { this.testPost = false; this.startTest(now, true); }
    const testing = on && now - this.testT < TEST_MS;
    if (on && this.testEnd && now - this.testT >= TEST_MS) { this.testEnd = 0; this.say('R_PASS'); }
    // operating mode (TA/RA reverts to TA ONLY below 1000 ft, 1100 ft descending)
    const raInhibit = this.own.ra < 1000 || (this.own.ra < 1100 && this.own.vs < 0) || !!this.own.isOnGround.get();
    // (the self test only overlays the displays: the surveillance keeps running, so a real advisory can abort it)
    let om: TcasOperatingMode = TcasOperatingMode.Off;
    if (on) {
      if (sel === 4) { om = raInhibit ? TcasOperatingMode.TAOnly : TcasOperatingMode.TA_RA; }
      else if (sel === 3) { om = TcasOperatingMode.TAOnly; }
      else { om = TcasOperatingMode.Standby; }
    }
    if (this.tcas.getOperatingMode() !== om) { this.tcas.setOperatingMode(om); }
    this.mode = !on ? TMODE.NOPWR : testing ? TMODE.TEST : sel === 4 ? TMODE.TARA : sel === 3 ? TMODE.TAONLY : TMODE.STBY;
    // traffic: sim list + EFB test intruder, then the TCAS logic (it runs on the 'simTime' topic at 2 Hz)
    const active = on && (sel === 3 || sel === 4);
    if (active) { this.src.poll(simTime); this.testIntruder(now, simTime); } else if (this.src.contacts.size) { this.src.clear(); this.scen = null; }
    this.bus.pub('simTime', simTime, false, true);
    // a real advisory aborts the self test (13.5.9.1 note)
    if (testing && (this.taN > 0 || this.raN > 0)) { this.testT = -1e12; this.testEnd = 0; }
    // RA guidance + aurals
    const host = this.tcas.getResolutionAdvisoryHost();
    const p = active && host.primaryType !== 'Clear' ? host.primaryType as string : null;
    const s = p && host.secondaryType && host.secondaryType !== 'Clear' ? host.secondaryType as string : null;
    const au = p || om === TcasOperatingMode.TA_RA ? raAural(this.primary, p) : null;      // a mode change that drops the RA is silent
    if (au) { this.voiceQ = this.voiceQ.filter(v => v !== 'R_TRAFFIC'); this.say(au); }
    this.primary = p;
    const tst = on && now - this.testT < TEST_MS, b = tst ? TEST_BANDS : raBands(p, s);
    const raOn = !!p || tst;
    this.set(TC.MODE, this.mode); this.set(TC.RA, raOn ? 1 : 0);
    this.set(TC.RED_LO, raOn ? b.redLo : NO_RED_LO); this.set(TC.RED_HI, raOn ? b.redHi : NO_RED_HI);
    this.set(TC.GRN_LO, raOn ? b.grnLo : 0); this.set(TC.GRN_HI, raOn ? b.grnHi : 0);
    this.set(TC.TA_N, active ? this.taN : 0); this.set(TC.RA_N, active ? this.raN : 0);
    this.set(TC.ALRT, active && this.taN + this.raN > 0 ? 1 : 0);
    this.set(TC.TEST_MFD, tst && !this.testPostRun ? 1 : 0);
    // aural requests: one every 250 ms (AuralLogic polls at 10 Hz)
    if (!on) { this.voiceQ = []; }
    if (this.voiceQ.length && now - this.lastVoice > 250) {
      const id = this.voiceQ.shift() as string; this.lastVoice = now;
      this.set(TC.VOICE, TCAS_VOICE.indexOf(id) + 1); this.set(TC.VSEQ, ++this.vseq);
    }
    // traffic list for the MFDs at 2 Hz (data store copy at 1 Hz)
    if (now - this.lastPub >= 500) { this.lastPub = now; this.pubTraffic(now, active); }
  }
  private testPostRun = false;
  private startTest(now: number, post: boolean): void {
    this.testT = now; this.testEnd = 1; this.testPostRun = post; this.say('R_TEST');
  }

  /** EFB test intruder (sim aid): L:DO328_TCAS_SIM = scenario 1..n spawns it relative to the aircraft, 0 removes it; gone after 150 s */
  private testIntruder(now: number, simTime: number): void {
    const n = Math.round(num(TC.SIM));
    if (n !== this.simN) {
      this.simN = n; this.src.remove(990001); this.scen = null;
      const sc = TEST_SCEN[n - 1];
      if (sc) {
        const hdg = num('PLANE HEADING DEGREES TRUE', 'degrees'), gp = new GeoPoint(0, 0);
        this.own.gp.offset(hdg + sc.brg, sc.nm / NM_PER_RAD, gp);
        this.scen = { lat: gp.lat, lon: gp.lon, alt: this.own.alt + sc.rel, gs: sc.gs > 0 ? sc.gs : Math.max(120, this.own.gsN.number), trk: (hdg + sc.trkRel + 360) % 360, vs: sc.vs };
        this.scenT = now; this.scen0 = now;
      }
    }
    if (this.scen && now - this.scen0 > 150000) { this.scen = null; setL(TC.SIM, 0); this.simN = 0; this.src.remove(990001); return; }
    if (!this.scen) { return; }
    const dt = Math.min(1, Math.max(0, (now - this.scenT) / 1000)); this.scenT = now;
    const s = this.scen, gp = new GeoPoint(s.lat, s.lon);
    gp.offset(s.trk, s.gs * dt / 3600 / NM_PER_RAD, gp); s.lat = gp.lat; s.lon = gp.lon; s.alt += s.vs * dt / 60;
    if (this.own.gp.distance(s.lat, s.lon) * NM_PER_RAD > 30) { this.scen = null; setL(TC.SIM, 0); this.simN = 0; this.src.remove(990001); return; }
    this.src.synth(990001, simTime, s);
  }

  private pubTraffic(now: number, active: boolean): void {
    const tgts: TcasTgt[] = [];
    if (active) {
      const lv = new Map<number, number>();
      for (const i of this.tcas.getIntruders()) {
        const a = i.alertLevel.get();
        lv.set(i.contact.uid, a === TcasAlertLevel.ResolutionAdvisory ? LVL.RA : a === TcasAlertLevel.TrafficAdvisory ? LVL.TA : a === TcasAlertLevel.ProximityAdvisory ? LVL.PA : LVL.OT);
      }
      const dAlt = this.own.alt - this.own.pAlt.number;                   // true - pressure altitude here (intruder FL tags)
      this.src.forEachContact(c => {
        const alt = c.lastAltitude.number, gp = c.lastPosition;
        if (!isFinite(alt) || !isFinite(gp.lat)) { return; }
        if (onGround(this.own, alt)) { return; }
        const rel = alt - this.own.alt, d = this.own.gp.distance(gp) * NM_PER_RAD;
        if (d > 40 || Math.abs(rel) > 9900) { return; }
        const gs = c.groundSpeed.number;
        tgts.push({ lat: +gp.lat.toFixed(5), lon: +gp.lon.toFixed(5), alt: Math.round(alt), palt: Math.round(alt - dAlt), rel: Math.round(rel),
          vs: Math.round(isFinite(c.verticalSpeed.number) ? c.verticalSpeed.number : 0), gs: Math.round(isFinite(gs) ? gs : 0),
          trk: Math.round(isFinite(c.groundTrack) ? c.groundTrack : 0), lvl: lv.get(c.uid) ?? LVL.OT });
      });
      tgts.sort((a, b) => b.lvl - a.lvl);
    }
    const p: TcasPub = { seq: ++this.pubSeq, t: now, mode: this.mode, tgts };
    this.lastPub_ = p;
    this.publish(p);
    if (now - this.lastStore >= 1000) { this.lastStore = now; storeSet('DO328_TCAS_TGTS', JSON.stringify(p)); }
  }
  /** bench / EFB */
  public get primaryType(): string | null { return this.primary; }
  public intruders(): readonly TcasIntruder[] { return this.tcas.getIntruders(); }
}

declare function SetStoredData(k: string, v: string): void;
function storeSet(k: string, v: string): void { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } }
