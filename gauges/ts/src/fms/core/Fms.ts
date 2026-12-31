// DO328JET FMS - flight plan core of the NZ-2000 navigation computer (FMZ-2000 POM A28-1146-133 sec. 4, 6, 7, 9; specs in the
// session scratchpad spec_A..E).  The active flight plan is an msfs-sdk FlightPlan (so the SDK LNAV computer and, later, the MFD map
// can use it) with six fixed segments:
//   0 ORIGIN   IF at the origin airport (or at the departure runway threshold once a runway is activated)
//   1 DEP      SID legs (runway transition + common + enroute transition)
//   2 ENR      pilot waypoints and airways (TF legs), discontinuities
//   3 ARR      STAR legs (enroute transition + common + runway transition)
//   4 APPR     approach legs (transition + final) and, flagged MissedApproach, the missed approach
//   5 DEST     TF to the destination airport (or runway) once the plan is 'closed' and no approach is loaded
// FMZ rules implemented here (spec_D FP-20..FP-29, spec_C): VIA.TO entries (waypoint, AWY.END, START.AWY.END), insertion with forward
// search (the plan closes up onto a later occurrence), single delete without discontinuity, origin delete clears the plan, procedures
// linked at a common point or followed / preceded by a discontinuity, direct-to (IF at present position + DF, earlier waypoints deleted),
// missed approach activated at the MAP.  INFERRED: discontinuity display, generated names (*ALTnn / *INTnn / *DMEnn / *MANnn odd counters),
// 'PPOS' as the FROM after a direct-to.
import {
  ActiveLegType, AirportFacility, GeoCircle, GeoPoint, AltitudeRestrictionType, BitFlags, EventBus, Facility, FacilityType, FlightPathAirplaneSpeedMode,
  FlightPathAirplaneWindMode, FlightPathCalculator, FlightPathUtils, FlightPathVectorFlags, LNavTransitionMode, FlightPlan, FlightPlanLeg, FlightPlanner, FlightPlanSegmentType, ICAO, LegDefinition,
  LegDefinitionFlags, LegTurnDirection, LegType, OneWayRunway, RunwayUtils, UnitType,
} from '@microsoft/msfs-sdk';
import { NavData, calcFacilityClient, facType, isAirport } from './NavData';
import { MSG } from './Format';
import { Perf } from './Perf';
import { FuelMgt } from './FuelMgt';
import { FltSum } from './FltSum';
import { PosSensors } from './PosSensors';
import { FmsSetup } from './Setup';
import type { Vnav } from './Vnav';
import type { Tuner } from './Tune';
import type { Custom } from './Custom';
import type { ApprMode } from './Appr';
import { applyRfPatch } from './RfPatch';
import { HOLD_PATCH, HOLD_RESIZE, applyHoldPatch, holdBuiltRadius, holdRadiusFor } from './HoldPatch';
import { applyHoldAntPatch } from './HoldAntPatch';
import { applyAltLegPatch } from './AltLegPatch';

export const SEG = { ORIGIN: 0, DEP: 1, ENR: 2, ARR: 3, APPR: 4, DEST: 5 } as const;
const SEG_TYPES = [FlightPlanSegmentType.Origin, FlightPlanSegmentType.Departure, FlightPlanSegmentType.Enroute, FlightPlanSegmentType.Arrival,
  FlightPlanSegmentType.Approach, FlightPlanSegmentType.Destination];
const M2NM = 1 / 1852;
export const FT = (m: number): number => m / 0.3048;

/** sim inputs (the instrument reads SimVars; the benches drive a toy aircraft) */
export interface FmsHost {
  utcSec(): number;                     // seconds since midnight UTC
  pos(): { lat: number; lon: number };
  gs(): number; trkTrue(): number; magvar(): number; altFt(): number; onGround(): boolean; ias(): number;
  tas(): number; vs(): number; hdgTrue(): number; windDir(): number; windSpd(): number;
  /** v0.71: bank, deg (+ left, PLANE BANK DEGREES) - the direct-to course lead in a turn (Fms.dirLead) */
  bank?(): number;
  /** v0.84: altitude preselector, ft (AUTOPILOT ALTITUDE LOCK VAR:1) - the end of a climb in a hold (Fms.holdResize) */
  selAltFt?(): number;
}
export interface DepSel { proc: number; rwyTrans: number; enrTrans: number }
export interface ArrSel { rwy: string | null; star: number; starTrans: number; appr: number; apprTrans: number }
export type Row = {
  kind: 'wpt' | 'disc'; index: number; leg: LegDefinition; ident: string; isFrom: boolean; isTo: boolean;
  crs: number | null; dist: number | null; turn: '' | 'L' | 'R'; flyover: boolean; pattern: '' | 'H' | 'P' | 'A';
  spd: number; alt1Ft: number; alt2Ft: number; altDesc: AltitudeRestrictionType; isRunway: boolean; isDest: boolean; ataSec: number | null;
  /** build 3: global index of the (hidden) hold leg flown at this fix, -1 none; heading-select intercept leg; hold leg row */
  holdIdx: number; hdgSel: boolean; isHold: boolean;
};
export interface HoldDef { inbound: number; turn: 'L' | 'R'; mode: 'TIME' | 'DIST'; time: number; dist: number; spd: number; entered: Record<string, boolean> }
export interface Offset { side: 'L' | 'R'; nm: number; cancelAt: number }

export class Fms {
  /** v0.70: hand runway facilities back under the procedure leg's ICAO (see NavData.calcFacilityClient); off only for the bench A/B */
  public static RWY_ICAO_FIX = true;
  /** v0.70 (KDAB 2026-10-14 19:55, the author: 'loading another approach while in the hold seemed to work on screen but really threw off the
   *  LNAV'): a new approach loaded in the missed-approach hold re-creates the kept legs (activateArrival) - the hold leg came back
   *  without its racetrack and LNAV restarted it from the entry (a 270 deg turn, 2.3 NM off).  Now the hold keeps its calculated path and
   *  the LNAV tracking state is put back (lnavRestore -> Guidance.restore).  false = the v0.65 behaviour (bench comparison). */
  public static HOLD_CARRY = true;
  /** v0.70: LNAV tracking state to put back after the plan was rebuilt around the active hold (taken by FmsInstrument / the benches) */
  public lnavRestore: { legIdx: number; vecIdx: number; mode: number } | null = null;
  /** v0.70: the LNAV computer's tracking state, set by FmsInstrument each update (Guidance out legIdx / vecIdx / transMode) */
  public lnavTrack = { legIdx: -1, vecIdx: 0, mode: 0 };
  public readonly planner: FlightPlanner;
  public readonly calc: FlightPathCalculator;
  // plan state the pages show
  public origin: Facility | null = null;
  public depRwy: OneWayRunway | null = null;
  public dep: DepSel | null = null;
  public dest: Facility | null = null;
  public closed = false;
  public arr: ArrSel | null = null;
  public missedActive = false;
  public etdSec: number | null = null;
  public posInit = false;
  /** sequenced waypoints' passage times (leg uid -> UTC s) */
  private ata = new Map<string, number>();
  private names: Record<string, number> = {};
  private revision = 0;
  public onMessage: (m: string) => void = () => { /* set by the CDU */ };
  /** state shared with the instrument (CLEAR FPL timer ...) */
  public ext: Record<string, unknown> = {};
  /** build 3: performance initialisation, VNAV / speed command, radio tuning, custom data base, approach mode (set by the instrument) */
  public readonly perf = new Perf();
  /** v0.90: FMS fuel weight, fuel flow, fuel used (FUEL MGT; updated by the instrument) */
  public readonly fuelMgt = new FuelMgt(this.perf);
  /** v0.90i r5: FLIGHT SUMMARY times / distances (updated and saved by the instrument) */
  public readonly fltSum = new FltSum();
  /** v1.34: position sensors / navigation mode / NOTAM'd navaids (POS SENSORS) and the MAINTENANCE / FMS SETUP configuration */
  public readonly sensors = new PosSensors();
  public readonly setup = new FmsSetup();
  public vnav: Vnav | null = null;
  public tune: Tuner | null = null;
  public custom: Custom | null = null;
  public appr: ApprMode | null = null;

  constructor(public readonly bus: EventBus, public readonly nav: NavData, public readonly host: FmsHost, id = 'do328') {
    applyRfPatch();                                                    // v0.35: RF legs flown as published (see RfPatch.ts)
    applyHoldPatch();                                                  // v0.70: the active hold resized to its speed (see HoldPatch.ts)
    applyHoldAntPatch();                                               // v1.93n: roll-in lead where a hold entry joins the racetrack
    applyAltLegPatch();                                                // v0.71b: a sequenced CA / VA / FA keeps its path (see AltLegPatch.ts)
    // v0.70: runway facilities handed back under the leg's ICAO (2024 procedure legs carry a region the SDK's runway facility lacks)
    this.calc = new FlightPathCalculator((Fms.RWY_ICAO_FIX ? calcFacilityClient(nav.client as object) : nav.client) as never, {
      id, defaultClimbRate: 2000, defaultSpeed: 180, bankAngle: [[15, 100], [23, 200], [25, 300]] as never, holdBankAngle: 25,
      courseReversalBankAngle: 25, turnAnticipationBankAngle: [[15, 100], [23, 200], [25, 300]] as never, maxBankAngle: 25,
      airplaneSpeedMode: FlightPathAirplaneSpeedMode.GroundSpeed, airplaneWindMode: FlightPathAirplaneWindMode.Automatic,
      dataProvider: {
        getPlanePosition: () => host.pos(), getPlaneTrueAirspeed: () => host.tas(), getPlaneGroundSpeed: () => host.gs(),
        getPlaneWindDirection: () => host.windDir(), getPlaneWindSpeed: () => host.windSpd(), getPlaneAltitude: () => host.altFt(),
        getPlaneVerticalSpeed: () => host.vs(), getPlaneTrueHeading: () => host.hdgTrue(),
      },
    }, bus);
    this.planner = FlightPlanner.getPlanner(id, bus, { calculator: this.calc, getLegName: (l) => this.legName(l) });
    this.newPlan();
  }
  get plan(): FlightPlan { return this.planner.getActiveFlightPlan(); }
  get rev(): number { return this.revision; }
  private bump(): void { this.revision++; void this.plan.calculate(Math.max(0, this.plan.activeLateralLeg - 1)); }

  private newPlan(): void {
    if (this.planner.hasFlightPlan(0)) { this.planner.deleteFlightPlan(0); }
    const p = this.planner.createFlightPlan(0);
    for (let i = 0; i < SEG_TYPES.length; i++) { p.addSegment(i, SEG_TYPES[i]); }
    this.planner.setActivePlanIndex(0);
  }
  /** FMZ: deleting the origin / CLEAR FPL / NDB change clears everything */
  public clear(): void {
    this.origin = null; this.depRwy = null; this.dep = null; this.dest = null; this.closed = false; this.arr = null; this.missedActive = false;
    this.etdSec = null; this.ata.clear(); this.names = {}; this.newPlan();
    this.offset = null; this.holdExiting = -1; this.holdExitDir = null; this.holdExitPend = false; this.altn = { dest: null, fixes: [], closed: false }; this.altRowsCache = [];
    this.bump();
  }

  // ------------------------------------------------------------------------------------------------------------------ names
  private next(prefix: string): string { const n = (this.names[prefix] || -1) + 2; this.names[prefix] = n; return prefix + String(n).padStart(2, '0'); }
  private pendingName = '';
  private legName(l: FlightPlanLeg): string | undefined {
    if (this.pendingName) { const n = this.pendingName; this.pendingName = ''; return n; }
    if (l.type === LegType.Discontinuity || l.type === LegType.ThruDiscontinuity) { return ''; }
    if (l.type === LegType.IF && l.lat !== undefined && !ICAO.isValueFacility(l.fixIcaoStruct)) { return 'PPOS'; }
    switch (l.type) {
      case LegType.CA: case LegType.VA: case LegType.FA: return this.next('*ALT');
      case LegType.CI: case LegType.VI: case LegType.CR: case LegType.VR: return this.next('*INT');
      case LegType.CD: case LegType.VD: case LegType.FD: return this.next('*DME');
      case LegType.FM: case LegType.VM: return this.next('*MAN');
      case LegType.FC: return this.next('*LL');
    }
    if (ICAO.isValueFacility(l.fixIcaoStruct)) {
      const id = l.fixIcaoStruct.ident;
      return l.fixIcaoStruct.type === 'R' && id.indexOf('RW') !== 0 ? 'RW' + id : id;
    }
    return l.lat !== undefined ? this.next('*LL') : '';
  }

  // ------------------------------------------------------------------------------------------------------------------ helpers
  private seg(i: number) { return this.plan.getSegment(i); }
  private static fixLeg(type: LegType, f: Facility): FlightPlanLeg { return FlightPlan.createLeg({ type, fixIcaoStruct: f.icaoStruct }); }
  private static disc(): FlightPlanLeg { return FlightPlan.createLeg({ type: LegType.Discontinuity }); }
  public static isDisc(l: LegDefinition): boolean { return l.leg.type === LegType.Discontinuity || l.leg.type === LegType.ThruDiscontinuity; }
  private static fixUid(l: Readonly<FlightPlanLeg>): string { return ICAO.isValueFacility(l.fixIcaoStruct) ? ICAO.getUid(l.fixIcaoStruct) : ''; }
  private setSeg(i: number, legs: FlightPlanLeg[], flags: number[] = []): void {
    const p = this.plan, s = this.seg(i);
    while (s.legs.length) { p.removeLeg(i, s.legs.length - 1); }
    legs.forEach((l, k) => p.addLeg(i, l, undefined, flags[k] || 0));
  }
  /** run a plan edit and keep the active leg on the same leg object (or its fix) */
  private keepActive(fn: () => void): void {
    const p = this.plan, act = p.activeLateralLeg, old = p.tryGetLeg(act);
    const uid = old ? Fms.fixUid(old.leg) : '';
    fn();
    if (p.length === 0) { return; }
    let idx = old ? p.getLegIndexFromLeg(old) : -1;
    if (idx < 0 && uid) { for (let i = 0; i < p.length; i++) { if (Fms.fixUid(p.getLeg(i).leg) === uid) { idx = i; break; } } }
    if (idx < 0) { idx = Math.min(act, p.length - 1); }
    if (idx === 0 && p.length > 1) { idx = 1; }
    if (idx !== p.activeLateralLeg) { p.setLateralLeg(idx); p.setCalculatingLeg(idx); }
  }
  /** global index of the first leg of segment i (or where it would start) */
  private segStart(i: number): number { return this.seg(i).offset; }
  public airborne(): boolean { return !this.host.onGround() && (this.host.gs() > 50 || this.host.ias() > 80); }

  // ------------------------------------------------------------------------------------------------------------------ origin / destination
  public async setOrigin(ident: string): Promise<string | null> {
    const ap = await this.nav.airport(ident);
    const f = ap || (await this.nav.search(ident))[0];
    if (!f) { return MSG.NOT_IN_DB; }
    // FP-29: an origin already in the plan deletes the waypoints before it, otherwise the whole plan
    const p = this.plan; let at = -1;
    for (let i = 1; i < p.length; i++) { if (Fms.fixUid(p.getLeg(i).leg) === ICAO.getUid(f.icaoStruct)) { at = i; break; } }
    if (this.origin && at < 0) { const d = this.dest; this.clear(); if (d) { this.dest = d; } }
    this.origin = f; this.depRwy = null; this.dep = null;
    this.setSeg(SEG.DEP, []);
    if (at > 0) { const enr = this.seg(SEG.ENR); const k = at - enr.offset; for (let i = 0; i <= k && enr.legs.length; i++) { p.removeLeg(SEG.ENR, 0); } }
    this.setSeg(SEG.ORIGIN, [Fms.fixLeg(LegType.IF, f)]);
    this.plan.setOriginAirport(f.icaoStruct);
    this.resetActive(); this.bump(); return null;
  }
  public async setDest(ident: string): Promise<string | null> {
    const ap = await this.nav.airport(ident);
    const f = ap || (await this.nav.search(ident))[0];
    if (!f) { return MSG.NOT_IN_DB; }
    this.altn = { dest: null, fixes: [], closed: false }; this.altRowsCache = [];      // AL-9: a new destination clears the alternate
    this.keepActive(() => {
      this.dest = f; this.closed = false; this.arr = null; this.missedActive = false;
      this.setSeg(SEG.ARR, []); this.setSeg(SEG.APPR, []); this.setSeg(SEG.DEST, []);
      this.plan.setDestinationAirport(f.icaoStruct);
    });
    this.bump(); return null;
  }
  /** FP-15: the destination moved to VIA.TO closes the plan */
  public closePlan(): void {
    if (!this.dest || this.closed) { return; }
    this.keepActive(() => { this.closed = true; this.rebuildDest(); });
    this.bump();
  }
  private rebuildDest(): void {
    if (this.arr && this.arr.appr >= 0) { this.setSeg(SEG.DEST, []); return; }
    if (!this.dest || !this.closed && !this.arr) { this.setSeg(SEG.DEST, []); return; }
    const ap = this.dest, rwy = this.arr && this.arr.rwy && isAirport(ap) ? RunwayUtils.matchOneWayRunwayFromDesignation(ap, this.arr.rwy) : undefined;
    if (rwy && isAirport(ap)) { this.setSeg(SEG.DEST, [FlightPlan.createLeg({ type: LegType.TF, fixIcaoStruct: RunwayUtils.getRunwayFacilityIcaoValue(ap, rwy) })]); }
    else { this.setSeg(SEG.DEST, [Fms.fixLeg(LegType.TF, ap)]); }
    this.closed = true;
  }
  private resetActive(): void {
    const p = this.plan;
    if (p.length > 1 && (p.activeLateralLeg < 1 || !this.airborne())) { p.setLateralLeg(1); p.setCalculatingLeg(1); }
  }

  // ------------------------------------------------------------------------------------------------------------------ enroute editing
  /** FP-20/21/22: insert `f` before global leg `at` (at = plan length / end of ENR = VIA.TO); forward search closes up the plan */
  public insertFix(f: Facility, at: number): string | null {
    const p = this.plan, uid = ICAO.getUid(f.icaoStruct);
    if (this.dest && this.closed === false && ICAO.getUid(this.dest.icaoStruct) === uid && at >= this.viaToIndex()) { this.closePlan(); return null; }
    if (p.length >= 100) { return MSG.FPL_FULL; }
    const target = p.tryGetLeg(at);
    // v0.84 (#28): never a fix right after the same fix (a zero-length leg - LNAV flew a circle on one).  Typed into a discontinuity
    // after that fix it closes the discontinuity; anywhere else there is nothing to insert.
    const before = at > 0 ? p.tryGetLeg(at - 1) : null;
    if (before && !Fms.isDisc(before) && Fms.fixUid(before.leg) === uid) {
      if (target && Fms.isDisc(target)) { this.keepActive(() => { p.removeLeg(p.getSegmentIndex(at), p.getSegmentLegIndex(at)); }); this.bump(); }
      return null;
    }
    // forward search inside the primary plan (missed approach excluded)
    let k = -1;
    if (target && Fms.isDisc(target)) {                                   // a waypoint moved into a discontinuity replaces it -
      for (let i = at + 1; i < p.length; i++) {                           // v0.84: unless it is further on (forward search: the DISC and
        const l = p.getLeg(i); if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { break; }   // what lies between go)
        if (Fms.fixUid(l.leg) === uid) { k = i; break; }
      }
      this.keepActive(() => {
        if (k >= 0) { for (let i = k - 1; i >= at; i--) { p.removeLeg(p.getSegmentIndex(i), p.getSegmentLegIndex(i)); } }
        else { const si = p.getSegmentIndex(at), sl = p.getSegmentLegIndex(at); p.removeLeg(si, sl); p.addLeg(si, Fms.fixLeg(LegType.TF, f), sl); }
      });
      this.bump(); return null;
    }
    for (let i = at; i < p.length; i++) { const l = p.getLeg(i); if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { break; } if (Fms.fixUid(l.leg) === uid) { k = i; break; } }
    this.keepActive(() => {
      if (k >= 0) { for (let i = k - 1; i >= at; i--) { p.removeLeg(p.getSegmentIndex(i), p.getSegmentLegIndex(i)); } }
      else {
        const viaTo = this.viaToIndex();
        if (at >= viaTo) { p.addLeg(SEG.ENR, Fms.fixLeg(LegType.TF, f)); }
        else { const si = Math.max(SEG.DEP, p.getSegmentIndex(at)), sl = at - this.segStart(si); p.addLeg(si, Fms.fixLeg(LegType.TF, f), Math.max(0, sl)); }
      }
    });
    this.bump(); return null;
  }
  /** FP-4 temporary waypoint (*LLxx lat/long, *PBDxx place/bearing/distance) inserted before global leg `at` */
  public insertPoint(lat: number, lon: number, at: number, prefix: '*LL' | '*PBD' | '*RR' | '*INT' | '*PD', name?: string, user?: Record<string, unknown>): string | null {
    const p = this.plan; if (p.length >= 100) { return MSG.FPL_FULL; }
    const leg = FlightPlan.createLeg({ type: LegType.TF, lat, lon });
    this.keepActive(() => {
      this.pendingName = name || this.next(prefix);
      const target = p.tryGetLeg(at);
      if (target && Fms.isDisc(target)) { const si = p.getSegmentIndex(at), sl = p.getSegmentLegIndex(at); p.removeLeg(si, sl); p.addLeg(si, leg, sl); }
      // v0.85c (the author 2026-10-19: an intercept on an ILS fix did not appear where expected): an INTERCEPT point (*RR / heading-select
      // leg) on an arrival / approach fix goes into that segment right before the fix - it belongs between FROM and TO (spec_D fig 9-7 /
      // 9-12); was appended to the en-route end, i.e. before the first arrival fix.  *LL / *PBD inserts keep the en-route rule.
      // v0.90: a *PD point (place//distance along the plan) goes exactly where the walk found it, inside an arrival / approach too
      else if (at >= p.length || (at >= this.viaToIndex() && (at === this.viaToIndex() || (prefix !== '*RR' && prefix !== '*INT' && prefix !== '*PD')))) { p.addLeg(SEG.ENR, leg); }
      else { const si = Math.max(SEG.DEP, p.getSegmentIndex(at)); p.addLeg(si, leg, Math.max(0, at - this.segStart(si))); }
      this.pendingName = '';
      if (user) { const k = this.findLatLon(lat, lon, Math.max(0, at - 1)); if (k >= 0) { for (const key of Object.keys(user)) { p.setLegUserData(k, key, user[key]); } } }
    });
    this.bump(); return null;
  }
  /** v0.90: constraint on a temporary point just inserted (P/B/D/ALT, P//D/ALT entries) */
  public constrainPoint(lat: number, lon: number, from: number, c: { spd?: number; alt?: number; desc?: 'AT' | 'A' | 'B' }): void {
    const k = this.findLatLon(lat, lon, Math.max(0, from)); if (k >= 0) { this.setConstraint(k, c); }
  }
  /** v0.90 place//distance (POM 7-18 Procedure 7-1 'VNAV offset' - "cross 20 NM before DRK at ..."): *PDxx on the flight plan `dist` NM
   *  BEFORE the place when the entry is line-selected on the place's line (or above it), AFTER it when selected on the line below,
   *  measured along the legs (great circle between the fixes).  The place must be in the plan (not in the missed approach); the walk
   *  may not cross a discontinuity, a hold or the ends of the plan -> UNABLE *PD PLACEMENT.  Optional constraint (P//D/ALT). */
  public insertPD(place: string, dist: number, at: number, c?: { spd?: number; alt?: number; desc?: 'AT' | 'A' | 'B' }): string | null {
    const p = this.plan; if (p.length >= 100) { return MSG.FPL_FULL; }
    const ident = (i: number): string => { const l = p.getLeg(i); return ICAO.isValueFacility(l.leg.fixIcaoStruct) ? l.leg.fixIcaoStruct.ident : (l.name || ''); };
    const usable = (i: number): boolean => { const l = p.tryGetLeg(i); return !!l && !Fms.isDisc(l) && !BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)
      && l.leg.type !== LegType.HM && l.leg.type !== LegType.HF && l.leg.type !== LegType.HA; };
    const pos = (i: number): { lat: number; lon: number } | null => {
      const l = p.tryGetLeg(i); if (!l) { return null; }
      const k = l.calculated; if (k && k.endLat !== undefined && k.endLon !== undefined) { return { lat: k.endLat, lon: k.endLon }; }
      return l.leg.lat !== undefined && l.leg.lon !== undefined ? { lat: l.leg.lat, lon: l.leg.lon } : null;
    };
    const occ: number[] = []; for (let i = 0; i < p.length; i++) { if (usable(i) && ident(i) === place) { occ.push(i); } }
    if (!occ.length) { return MSG.UNABLE_PD; }
    // the occurrence the entry was line-selected next to: on its line (before) or the line after it (after); else the nearest one
    let k = occ.find(i => i === at) ?? occ.find(i => i === at - 1) ?? occ.reduce((a, b) => (Math.abs(b - at) < Math.abs(a - at) ? b : a));
    const before = at <= k;
    let d = dist, j = before ? k : k + 1;
    for (let guard = 0; guard < 200; guard++) {
      if (!usable(j) || !usable(j - 1) || j - 1 < 0) { return MSG.UNABLE_PD; }
      const a = pos(j - 1), b = pos(j); if (!a || !b) { return MSG.UNABLE_PD; }
      const seg = gcNm(a.lat, a.lon, b.lat, b.lon);
      if (d <= seg + 1e-6) {
        const [lat, lon] = before ? offsetLL(b.lat, b.lon, bearingTrue(b.lat, b.lon, a.lat, a.lon), d) : offsetLL(a.lat, a.lon, bearingTrue(a.lat, a.lon, b.lat, b.lon), d);
        const act = p.activeLateralLeg, to = pos(act);
        const m = this.insertPoint(lat, lon, j, '*PD'); if (m) { return m; }
        if (c) { this.constrainPoint(lat, lon, j - 1, c); }
        // on the active leg (between FROM and TO) and still ahead of the aircraft: it becomes the TO waypoint (keepActive kept the old
        // TO, which would sequence the crossing point as already flown); behind the aircraft it stays a flown point -> CHECK *PD
        const k2 = this.findLatLon(lat, lon, Math.max(0, j - 1));
        if (k2 >= 0 && k2 < p.activeLateralLeg && j === act && to) {
          const pp = this.host.pos();
          if (!isFinite(pp.lat) || gcNm(lat, lon, to.lat, to.lon) < gcNm(pp.lat, pp.lon, to.lat, to.lon) - 0.1) {
            p.setLateralLeg(k2); p.setCalculatingLeg(k2); this.bump();
          } else { return MSG.CHECK_PD; }
        }
        return null;
      }
      d -= seg; j = before ? j - 1 : j + 1;
    }
    return MSG.UNABLE_PD;
  }
  private findLatLon(lat: number, lon: number, from: number): number {
    const p = this.plan;
    for (let i = from; i < p.length; i++) { const l = p.getLeg(i).leg; if (l.lat !== undefined && Math.abs(l.lat - lat) < 1e-7 && Math.abs((l.lon || 0) - lon) < 1e-7) { return i; } }
    return -1;
  }
  /** global index where VIA.TO appends (end of the enroute segment) */
  public viaToIndex(): number { const s = this.seg(SEG.ENR); return s.offset + s.legs.length; }
  /** R6 airway: AWY.END after the waypoint before `at` (or START.AWY.END) */
  public async insertAirway(awy: string, endId: string, at: number, startId?: string): Promise<string | null> {
    const p = this.plan;
    let from: Facility | null = null;
    if (startId) {
      const c = await this.nav.search(startId); if (!c.length) { return MSG.WPT_NOT_FOUND; }
      from = c[0]; const e = this.insertFix(from, at); if (e) { return e; } at = this.findFix(from, at);
      at = at < 0 ? this.viaToIndex() : at + 1;
    } else {
      const prev = p.tryGetLeg(at - 1);
      if (!prev || !ICAO.isValueFacility(prev.leg.fixIcaoStruct)) { return MSG.INVALID_ENTRY; }
      from = await this.nav.facility(prev.leg.fixIcaoStruct);
    }
    if (!from) { return MSG.WPT_NOT_FOUND; }
    const wps = await this.nav.airwayLeg(awy, from, endId);
    if (wps === null) { return MSG.WPT_NOT_FOUND; }
    if (wps === 'end') { return MSG.END_NOT_FOUND; }
    if (p.length + wps.length > 100) { return MSG.FPL_FULL; }
    for (const w of wps) { const e = this.insertFix(w, at); if (e) { return e; } at = this.findFix(w, at) + 1; }
    return null;
  }
  private findFix(f: Facility, from: number): number {
    const uid = ICAO.getUid(f.icaoStruct), p = this.plan;
    for (let i = Math.max(0, from); i < p.length; i++) { if (Fms.fixUid(p.getLeg(i).leg) === uid) { return i; } }
    return -1;
  }
  /** FP-23: delete a single waypoint / discontinuity (no discontinuity created); the origin clears the plan */
  public deleteAt(index: number): string | null {
    const p = this.plan, l = p.tryGetLeg(index);
    if (!l) { return MSG.INVALID_DELETE; }
    if (index === 0) { this.clear(); return null; }
    const si = p.getSegmentIndex(index);
    if (si === SEG.DEST) { this.closed = false; }
    this.keepActive(() => {
      p.removeLeg(si, p.getSegmentLegIndex(index));
      // collapse a duplicate fix left behind (A B A -> deleting B gives A A)
      const a = p.tryGetLeg(index - 1), b = p.tryGetLeg(index);
      if (a && b && Fms.fixUid(a.leg) && Fms.fixUid(a.leg) === Fms.fixUid(b.leg)) { p.removeLeg(p.getSegmentIndex(index), p.getSegmentLegIndex(index)); }
    });
    this.bump(); return null;
  }
  /** constraint entry at a waypoint (R8) */
  public setConstraint(index: number, c: { spd?: number; alt?: number; desc?: 'AT' | 'A' | 'B' } | null): void {
    const p = this.plan, l = p.tryGetLeg(index); if (!l) { return; }
    const v: Record<string, number | boolean> = {};
    if (c === null) { v.altDesc = AltitudeRestrictionType.Unused; v.speed = 0; }
    else {
      if (c.alt !== undefined) { v.altDesc = c.desc === 'A' ? AltitudeRestrictionType.AtOrAbove : c.desc === 'B' ? AltitudeRestrictionType.AtOrBelow : AltitudeRestrictionType.At; v.altitude1 = c.alt * 0.3048; v.altitude2 = 0; }
      if (c.spd !== undefined) { v.speed = c.spd; v.speedDesc = 1; }
    }
    p.setLegVerticalData(index, v as never); this.revision++;
  }

  // ------------------------------------------------------------------------------------------------------------------ direct-to
  /** DIR-2: direct to plan leg `index` (earlier waypoints deleted) or to a facility not in the plan (linked to the old TO) */
  public directTo(target: number | Facility): string | null {
    const p = this.plan, pos = this.host.pos();
    if (!isFinite(pos.lat)) { return MSG.NO_PPOS; }
    const act = Math.max(1, Math.min(p.activeLateralLeg, p.length));
    let idx = -1, fix: Readonly<FlightPlanLeg> | null = null;
    if (typeof target === 'number') {
      const l = p.tryGetLeg(target); if (!l || target < act || Fms.isDisc(l) || !ICAO.isValueFacility(l.leg.fixIcaoStruct)) { return MSG.INVALID_DIR; }
      idx = target; fix = l.leg;
    } else {
      idx = this.findFix(target, act);
      fix = idx >= 0 ? p.getLeg(idx).leg : Fms.fixLeg(LegType.TF, target);
    }
    const trk = this.host.gs() > 30 ? this.host.trkTrue() : 0;
    let crs = this.host.gs() > 30 ? Fms.directCourse(pos, trk, this.host.gs(), Fms.fixPos(target, p)) : trk;
    if (crs === trk && this.host.gs() > 30 && this.host.bank) { crs = Fms.dirLead(pos, trk, this.host.gs(), this.host.bank(), Fms.fixPos(target, p)); }
    const ppos = FlightPlan.createLeg({ type: LegType.IF, lat: pos.lat, lon: pos.lon });
    const df = FlightPlan.createLeg({ type: LegType.DF, fixIcaoStruct: fix.fixIcaoStruct, course: crs, trueDegrees: true,
      altDesc: fix.altDesc, altitude1: fix.altitude1, altitude2: fix.altitude2 });
    let si: number, at: number;
    if (idx >= 0) {
      // the target and everything from the old TO up to it are replaced by IF(ppos) + DF(target); sequenced legs stay as history
      si = p.getSegmentIndex(idx);
      const after = p.tryGetLeg(idx + 1);
      for (let i = idx; i >= act; i--) { p.removeLeg(p.getSegmentIndex(i), p.getSegmentLegIndex(i)); }
      if (after) { const ai = p.getLegIndexFromLeg(after); si = p.getSegmentIndex(ai); at = p.getSegmentLegIndex(ai); }
      else { at = this.seg(si).legs.length; }
    } else {
      // not in the plan: linked in front of the old TO (or appended to the enroute)
      if (act < p.length) { si = Math.max(SEG.DEP, p.getSegmentIndex(act)); at = act - this.seg(si).offset; } else { si = SEG.ENR; at = this.seg(si).legs.length; }
    }
    p.addLeg(si, ppos, at, LegDefinitionFlags.DirectTo);
    const dfl = p.addLeg(si, df, at + 1, LegDefinitionFlags.DirectTo);
    const di = p.getLegIndexFromLeg(dfl); p.setLateralLeg(di); p.setCalculatingLeg(di);
    this.dirUtc = this.host.utcSec();
    this.unsuspend(); this.bump(); return null;
  }
  /** v0.71 (KDAB 2026-10-16 18:14:24, the author: 'a bit of hesitation in the handoff' HDG -> LNAV): a direct-to made in HDG during a 27 deg
   *  turn was built from the position and track at the push with the planned turn (bank table: ~20 deg at 175 kt, 23.5 at 228); NAV
   *  pushed 3 s later found the aircraft turning tighter than its path - the roll steering (SDK ArcTurnController, 1.5 deg per m/s of
   *  radial drift) rolled out to 14 deg for 13 s and back in to 25 (fms_dto_bench TURN: 27 -> 9 deg at 175 kt).  When LNAV engages on a
   *  direct-to it has not flown yet (made within DIR_REANCHOR_S, the fix still more than 2 NM away) the FGC asks for it again
   *  (L:DO328_FMS_DIR_RE_N): the direct-to is made again from the present position and track - 'a direct course is computed from
   *  present position. The turn starts at once' (FMZ DIR-2).  INFERRED.  Returns true when rebuilt.  (Rebuilding the IF / DF pair in
   *  place left the DF calculated from the leg before the IF - fms_dto_bench; a second directTo chains correctly.) */
  public reanchorDirect(): boolean {
    const p = this.plan, act = p.activeLateralLeg, l = p.tryGetLeg(act), prev = p.tryGetLeg(act - 1);
    const age = this.host.utcSec() - this.dirUtc;
    if (!l || !prev || l.leg.type !== LegType.DF || prev.leg.type !== LegType.IF || !BitFlags.isAll(l.flags, LegDefinitionFlags.DirectTo) ||
        !BitFlags.isAll(prev.flags, LegDefinitionFlags.DirectTo) || !(age >= 0 && age <= Fms.DIR_REANCHOR_S) || this.host.gs() < 30) { return false; }
    const pos = this.host.pos(), c = l.calculated;
    const fix = c && c.endLat !== undefined && c.endLon !== undefined ? { lat: c.endLat, lon: c.endLon } : null;
    if (!isFinite(pos.lat) || !fix || new GeoPoint(pos.lat, pos.lon).distance(fix.lat, fix.lon) * 3440.065 < 2) { return false; }
    // the same direct-to again (a new IF / DF pair from here); the old IF stays behind as history, as after any direct-to
    if (this.directTo(act) !== null) { return false; }
    this.dirUtc = -1e9;                                                  // once per direct-to
    return true;
  }
  /** v0.71: the planned bank for the turn at the start of a direct-to (the flight path calculator's bankAngle table), deg */
  public static planBank(gsKt: number): number { return gsKt <= 200 ? 15 + 8 * Math.max(0, gsKt - 100) / 100 : Math.min(25, 23 + 2 * (gsKt - 200) / 100); }
  /** v0.71: a direct-to made while turning towards the fix at more than the planned bank (HDG at 27 deg): the DF's start course leads
   *  the track by the extra heading the aircraft gains while LNAV rolls it out to the planned bank at the FGC's 3 deg/s - so the path
   *  and the aircraft come out of the roll-out together (fms_dto_bench TURN, 175 kt: the bank dipped to 9 deg, re-anchored 15, with
   *  this lead 18 - 20).  Returns the course (true deg). */
  public static dirLead(pos: { lat: number; lon: number }, trk: number, gsKt: number, bank: number, fix: { lat: number; lon: number } | null): number {
    if (!fix || !isFinite(fix.lat) || Math.abs(bank) < 5) { return trk; }
    const brg = new GeoPoint(pos.lat, pos.lon).bearingTo(fix.lat, fix.lon), rel = ((brg - trk) % 360 + 540) % 360 - 180;
    const left = bank > 0, bn = Fms.planBank(gsKt), b = Math.min(35, Math.abs(bank));
    if (b <= bn || (left ? rel > 0 : rel < 0) || !isFinite(rel)) { return trk; }   // turning away from the fix or not steeper than planned
    const v = gsKt * 0.514444, g = 9.80665, d2r = Math.PI / 180;
    const lead = (g * Math.tan(b * d2r) / v - g * Math.tan(bn * d2r) / v) / d2r * ((b - bn) / 3) / 2;
    return ((trk + (left ? -lead : lead)) % 360 + 360) % 360;
  }
  /** v0.71: a direct-to is re-anchored at the LNAV engagement only within this many seconds of the push */
  public static DIR_REANCHOR_S = 30;
  private dirUtc = -1e9;
  /** v0.36 (route test 2026-10-09, ORAGE: a 1.3 NM direct-to at 245 kt was sequenced 0.6 NM past the fix and the next leg flown as a
   *  long-way-round turn).  The sdk DF path is a turn from the present track into a straight line to the fix; with the fix inside the
   *  turn circle on its side it shrinks the turn until the fix lies on it (r 1.0 NM where 25 deg of bank gives 2.0 NM at 245 kt) - not
   *  flyable: the LNAV lost the arc, followed the anticipated turn into the next leg from 2-5 NM away and looped.  The FMZ-2000 text
   *  (DIR-2: 'a direct course is computed from present position. The turn starts at once'; 7-4: off course, the sequence happens 'no
   *  later than a point abeam of the waypoint') is met by the great-circle course from the present position for such a fix: LNAV
   *  turns at its bank limit to intercept it and sequences abeam (fms_dto_bench).  Course offset 0.5 deg to the turn side - with the
   *  start course exactly on the fix the sdk builder picks the far tangent and draws a 270 deg loop (the same happens with the
   *  present track exactly on the fix, so that case gets the same small offset).
   *  The bank / turn radius are those of the flight path calculator (bankAngle table: 23 deg at 200 kt, 25 at 300 kt). */
  public static directCourse(pos: { lat: number; lon: number }, trk: number, gsKt: number, fix: { lat: number; lon: number } | null): number {
    if (!fix || !isFinite(fix.lat) || !isFinite(fix.lon)) { return trk; }
    const a = new GeoPoint(pos.lat, pos.lon), brg = a.bearingTo(fix.lat, fix.lon), dNm = a.distance(fix.lat, fix.lon) * 3440.065;
    if (!isFinite(brg) || dNm < 0.05) { return trk; }
    const rel = ((brg - trk) % 360 + 540) % 360 - 180;
    if (Math.abs(rel) < 0.5) { return (brg - 0.5 + 360) % 360; }
    const bank = Fms.planBank(gsKt);
    const v = gsKt * 0.514444, rNm = v * v / (9.80665 * Math.tan(bank * Math.PI / 180)) / 1852;
    const side = rel > 0 ? 1 : -1, x = dNm * Math.cos(rel * Math.PI / 180), y = dNm * Math.sin(rel * Math.PI / 180);
    const dc = Math.hypot(x, y - side * rNm);
    return dc < 1.1 * rNm ? (brg - side * 0.5 + 360) % 360 : trk;
  }
  /** position of a direct-to target: a plan leg's fix (its calculated end) or a facility */
  private static fixPos(target: number | Facility, p: FlightPlan): { lat: number; lon: number } | null {
    if (typeof target !== 'number') { return { lat: target.lat, lon: target.lon }; }
    const c = p.tryGetLeg(target)?.calculated;
    return c && c.endLat !== undefined && c.endLon !== undefined ? { lat: c.endLat, lon: c.endLon } : null;
  }
  /** v0.34 (route test, the author: direct to KAILE after the RNAV go-around 'seemed to miss the turn' - flown 5 NM past the fix): the sdk LNAV
   *  keeps a sequencing SUSPEND (auto-set at the missed approach point, or a hold) across active-leg changes; only an explicit
   *  suspend_sequencing false clears it.  Cleared on direct-to, missed approach activation and a new arrival / approach. */
  private unsuspend(): void {
    this.holdExiting = -1;
    this.bus.getPublisher<Record<string, boolean>>().pub('suspend_sequencing', false, false);
  }

  // ------------------------------------------------------------------------------------------------------------------ procedures
  /** departure legs (runway transition + common + enroute transition), consecutive duplicate fixes merged */
  public static depLegs(ap: AirportFacility, s: DepSel): FlightPlanLeg[] {
    const d = ap.departures[s.proc]; if (!d) { return []; }
    const parts = [s.rwyTrans >= 0 && d.runwayTransitions[s.rwyTrans] ? d.runwayTransitions[s.rwyTrans].legs : [], d.commonLegs,
      s.enrTrans >= 0 && d.enRouteTransitions[s.enrTrans] ? d.enRouteTransitions[s.enrTrans].legs : []];
    return Fms.join(parts);
  }
  public static arrLegs(ap: AirportFacility, s: ArrSel): FlightPlanLeg[] {
    const a = ap.arrivals[s.star]; if (!a) { return []; }
    let rt = -1;
    if (s.rwy) { rt = a.runwayTransitions.findIndex(t => RunwayUtils.getRunwayNameString(t.runwayNumber, t.runwayDesignation, true) === s.rwy); }
    return Fms.join([s.starTrans >= 0 && a.enRouteTransitions[s.starTrans] ? a.enRouteTransitions[s.starTrans].legs : [], a.commonLegs,
      rt >= 0 ? a.runwayTransitions[rt].legs : []]);
  }
  public static apprLegs(ap: AirportFacility, s: ArrSel): { legs: FlightPlanLeg[]; missed: FlightPlanLeg[] } {
    const a = ap.approaches[s.appr]; if (!a) { return { legs: [], missed: [] }; }
    const tr = s.apprTrans >= 0 && a.transitions[s.apprTrans] ? a.transitions[s.apprTrans].legs : [];
    return { legs: Fms.join([tr, a.finalLegs]), missed: a.missedLegs.map(l => FlightPlan.createLeg(l)) };
  }
  private static join(parts: readonly (readonly Readonly<FlightPlanLeg>[])[]): FlightPlanLeg[] {
    const out: FlightPlanLeg[] = [];
    for (const part of parts) {
      for (const l of part) {
        const last = out[out.length - 1];
        if (last && l.type === LegType.IF && Fms.fixUid(l) && Fms.fixUid(l) === Fms.fixUid(last)) { continue; }
        out.push(FlightPlan.createLeg(l));
      }
    }
    return out;
  }
  private static lastFix(legs: FlightPlanLeg[]): string { for (let i = legs.length - 1; i >= 0; i--) { const u = Fms.fixUid(legs[i]); if (u) { return u; } } return ''; }
  private static firstFix(legs: FlightPlanLeg[]): string { for (const l of legs) { const u = Fms.fixUid(l); if (u) { return u; } } return ''; }
  /** activate runway / SID / transition (spec_C rules 1-8); a SID linked to the enroute at its last fix, else a discontinuity */
  public activateDeparture(rwy: OneWayRunway | null, sel: DepSel | null): string | null {
    const ap = this.origin; if (!ap || !isAirport(ap)) { return MSG.NOT_AIRPORT; }
    const p = this.plan;
    // v0.84 (#28, KCVG 2026-10-19: SID / STAR re-entered after the SimBrief import -> DISC, closed with the link fix -> duplicate fix and
    // an LNAV circle): the previous SID's link fix counts as common (FMZ POM 7-4: linked at a common waypoint, no discontinuity) - the
    // same SID / transition selected again, or another runway / SID ending there, keeps the link.
    const prevLink = Fms.lastFix(this.seg(SEG.DEP).legs.map(l => l.leg));
    const enr0 = this.seg(SEG.ENR), prevLinked = !!prevLink && !(enr0.legs.length && Fms.isDisc(enr0.legs[0]));
    this.keepActive(() => {
      this.depRwy = rwy; this.dep = sel;
      this.setSeg(SEG.ORIGIN, [rwy ? FlightPlan.createLeg({ type: LegType.IF, fixIcaoStruct: RunwayUtils.getRunwayFacilityIcaoValue(ap, rwy) }) : Fms.fixLeg(LegType.IF, ap)]);
      p.setOriginRunway(rwy || undefined);
      // drop the previous SID's trailing discontinuity
      const enr = this.seg(SEG.ENR); if (enr.legs.length && Fms.isDisc(enr.legs[0])) { p.removeLeg(SEG.ENR, 0); }
      const legs = sel ? Fms.depLegs(ap, sel) : [];
      this.setSeg(SEG.DEP, legs);
      p.setDeparture(ap.icaoStruct, sel ? sel.proc : -1, sel ? sel.enrTrans : -1, sel ? sel.rwyTrans : -1);
      if (legs.length) {
        const last = Fms.lastFix(legs), e = this.seg(SEG.ENR);
        const k = e.legs.findIndex(l => Fms.fixUid(l.leg) === last);
        if (k >= 0) { for (let i = 0; i <= k; i++) { p.removeLeg(SEG.ENR, 0); } }
        else if (prevLinked && last === prevLink) { /* v0.84: still linked at the previous SID's link fix */ }
        else if (e.legs.length || this.closed || this.arr) { p.addLeg(SEG.ENR, Fms.disc(), 0); }
      }
    });
    this.resetActive(); this.bump(); return null;
  }
  /** activate the ARRIVAL selection (runway / STAR / transition / approach / transition) */
  public activateArrival(sel: ArrSel): string | null {
    const ap = this.dest; if (!ap || !isAirport(ap)) { return MSG.NOT_AIRPORT; }
    const p = this.plan;
    // v0.65 (the author, route test 2026-10-13: 'selecting a new approach during the missed approach dumped the current missed approach the
    // plane was flying. I believe it should add a discon after the hold and then the new approach after that'): while the missed
    // approach is flown, its legs from the FROM leg on (hold included) are kept - moved to the end of the enroute - followed by a
    // DISCONTINUITY and the new arrival / approach; the active leg stays the one being flown.
    const keep: FlightPlanLeg[] = [], keepOld: LegDefinition[] = []; let keepAct = -1;
    const track = { ...this.lnavTrack }, actWas = p.activeLateralLeg;
    if (this.missedActive) {
      const act = p.activeLateralLeg, ap0 = this.seg(SEG.APPR), end = ap0.offset + ap0.legs.length;
      if (act >= ap0.offset && act < end) {
        for (let i = Math.max(ap0.offset, act - 1); i < end; i++) {
          const l = p.getLeg(i); if (Fms.isDisc(l)) { continue; }
          if (i === act) { keepAct = keep.length; }
          keep.push(FlightPlan.createLeg({ ...l.leg })); keepOld.push(l);
        }
      }
    }
    let keepBase = -1;
    // v0.84 (#28): the previous arrival's link fix counts as common (see activateDeparture)
    const enrA = this.seg(SEG.ENR), arrOld = this.seg(SEG.ARR).legs.length ? this.seg(SEG.ARR) : this.seg(SEG.APPR);
    const prevFirst = Fms.firstFix(arrOld.legs.filter(l => !BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)).map(l => l.leg));
    const prevArrLinked = !!prevFirst && !(enrA.legs.length && Fms.isDisc(enrA.legs[enrA.legs.length - 1]));
    this.keepActive(() => {
      this.arr = sel; this.missedActive = false;
      // previous arrival discontinuity at the end of the enroute segment
      const enr = this.seg(SEG.ENR); if (enr.legs.length && Fms.isDisc(enr.legs[enr.legs.length - 1])) { p.removeLeg(SEG.ENR, enr.legs.length - 1); }
      const star = sel.star >= 0 ? Fms.arrLegs(ap, sel) : [];
      const ap2 = sel.appr >= 0 ? Fms.apprLegs(ap, sel) : { legs: [], missed: [] };
      let appr = ap2.legs;
      if (star.length && appr.length) {
        const sl = Fms.lastFix(star), af = Fms.firstFix(appr);
        if (sl && sl === af) { if (appr[0].type === LegType.IF) { appr = appr.slice(1); } }
        else { appr = [Fms.disc()].concat(appr); }
      }
      this.setSeg(SEG.ARR, star);
      this.setSeg(SEG.APPR, appr.concat(ap2.missed), appr.map(() => 0).concat(ap2.missed.map(() => LegDefinitionFlags.MissedApproach)));
      // link the first arrival fix into the enroute (delete what follows it) or a discontinuity before the arrival
      const first = star.length ? Fms.firstFix(star) : Fms.firstFix(appr);
      if (keep.length) {
        keepBase = this.seg(SEG.ENR).legs.length;
        for (const l of keep) { p.addLeg(SEG.ENR, l); }
        p.addLeg(SEG.ENR, Fms.disc());
      } else if (first) {
        const e = this.seg(SEG.ENR); const k = e.legs.findIndex(l => Fms.fixUid(l.leg) === first);
        if (k >= 0) { while (this.seg(SEG.ENR).legs.length > k) { p.removeLeg(SEG.ENR, this.seg(SEG.ENR).legs.length - 1); } }
        else if (prevArrLinked && first === prevFirst) { /* v0.84: still linked at the previous arrival's link fix */ }
        else if (e.legs.length || this.seg(SEG.DEP).legs.length) { p.addLeg(SEG.ENR, Fms.disc()); }
      }
      p.setArrival(ap.icaoStruct, sel.star, sel.starTrans, -1);
      p.setApproach(ap.icaoStruct, sel.appr, sel.apprTrans);
      const rwy = sel.rwy ? RunwayUtils.matchOneWayRunwayFromDesignation(ap, sel.rwy) : undefined; p.setDestinationRunway(rwy);
      this.closed = true; this.rebuildDest();
    });
    if (keep.length && keepBase >= 0 && keepAct >= 0) {                          // v0.65: stay on the missed approach leg being flown
      const idx = this.seg(SEG.ENR).offset + keepBase + keepAct;
      // v0.70: the kept legs keep their pilot data (hold definitions); the active hold keeps its racetrack and LNAV its place on it
      for (let k = 0; k < keepOld.length; k++) {
        const ni = this.seg(SEG.ENR).offset + keepBase + k, u = keepOld[k].userData as Record<string, unknown> | undefined;
        if (u && ni < p.length) { for (const key of Object.keys(u)) { p.setLegUserData(ni, key, u[key]); } }
      }
      const old = keepOld[keepAct], nl = p.tryGetLeg(idx);
      const carry = Fms.HOLD_CARRY && !!nl && Fms.isHoldLeg(old) && !!old.calculated && old.calculated.flightPath.length > 0 && track.legIdx === actWas;
      if (carry) { (nl as { calculated?: unknown }).calculated = old.calculated; }
      if (idx !== p.activeLateralLeg && idx < p.length) { p.setLateralLeg(idx); p.setCalculatingLeg(idx); }
      if (carry) { this.lnavRestore = { legIdx: idx, vecIdx: track.vecIdx, mode: track.mode }; }
    }
    if (!this.inHold()) { this.unsuspend(); }                                   // v0.34: a new approach after a go-around (see unsuspend)
    this.bump(); return null;
  }
  /** spec_C rule 19: MISSED APPR prompt window (2 NM before the FAF or 5 NM from the runway) */
  public missedApprAvailable(): boolean {
    if (!this.arr || this.arr.appr < 0 || this.missedActive) { return false; }
    const p = this.plan, act = p.activeLateralLeg;
    const appr = this.seg(SEG.APPR); if (!appr.legs.length || act < appr.offset) { return false; }
    const rows = this.rows();
    const to = rows.find(r => r.isTo); if (!to) { return false; }
    const d = this.distToActive();
    let fafIdx = -1; for (let i = appr.offset; i < appr.offset + appr.legs.length; i++) { const l = p.getLeg(i); if (BitFlags.isAll(l.leg.fixTypeFlags, 8 /* FAF */)) { fafIdx = i; break; } }
    if (fafIdx >= 0 && act > fafIdx) { return true; }
    if (fafIdx >= 0 && act === fafIdx && d !== null && d <= 2) { return true; }
    const mapIdx = this.mapIndex(); if (mapIdx >= 0 && act === mapIdx && d !== null && d <= 5) { return true; }
    return false;
  }
  public mapIndex(): number {
    const p = this.plan, appr = this.seg(SEG.APPR); let m = -1;
    for (let i = appr.offset; i < appr.offset + appr.legs.length; i++) { if (BitFlags.isAll(p.getLeg(i).flags, LegDefinitionFlags.MissedApproach)) { break; } m = i; }
    return m;
  }
  public activateMissed(): void {
    this.missedActive = true;
    this.bus.getPublisher<Record<string, boolean>>().pub('activate_missed_approach', true, true);
    const map = this.mapIndex(), p = this.plan;
    if (map >= 0 && p.activeLateralLeg >= map && map + 1 < p.length) { p.setLateralLeg(map + 1); p.setCalculatingLeg(map + 1); }
    this.unsuspend(); this.bump();
  }

  // ------------------------------------------------------------------------------------------------------------------ display rows
  /** distance to the active (TO) leg's fix along the path, NM (LNAV computer value when tracking; else great circle) */
  public lnavDist: number | null = null;
  public distToActive(): number | null {
    if (this.lnavDist !== null) { return this.lnavDist; }
    return this.gcToActive();
  }
  /** v0.85c: great-circle distance to the active leg's end fix, NM (the fallback of distToActive; the LNAV distance sanity check) */
  public gcToActive(): number | null {
    const l = this.plan.tryGetLeg(this.plan.activeLateralLeg); const c = l && l.calculated;
    if (!c || c.endLat === undefined || c.endLon === undefined) { return null; }
    const pos = this.host.pos(); if (!isFinite(pos.lat)) { return null; }
    return gcNm(pos.lat, pos.lon, c.endLat, c.endLon);
  }
  public noteSequenced(fromIdx: number): void { const l = this.plan.tryGetLeg(fromIdx); if (l) { this.ata.set(this.legUid(l), this.host.utcSec()); } }
  private legUid(l: LegDefinition): string { return (l.name || '') + ':' + Fms.fixUid(l.leg) + ':' + l.leg.type; }
  /** rows from the FROM leg on (sequenced legs hidden); missed approach legs only once activated */
  public rows(includeMissed = this.missedActive): Row[] {
    const p = this.plan, out: Row[] = [], act = p.activeLateralLeg;
    const start = Math.max(0, act - 1);
    for (let i = start; i < p.length; i++) {
      const l = p.getLeg(i);
      if (!includeMissed && BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { break; }
      out.push(this.row(l, i, act));
    }
    return this.mergeHolds(out, act);
  }
  /** build 3 (spec_F PT-7 / PT-20): a hold leg after its fix shows as the fix's INV 'H' - the hold's own row only while it is TO */
  private mergeHolds(rows: Row[], act: number): Row[] {
    const out: Row[] = [];
    for (let k = 0; k < rows.length; k++) {
      const r = rows[k], nx = rows[k + 1];
      if (r.isHold && r.index !== act && out.length && this.sameFix(out[out.length - 1].leg, r.leg)) { continue; }
      if (nx && nx.isHold && nx.index !== act && this.sameFix(r.leg, nx.leg)) { out.push({ ...r, pattern: 'H', holdIdx: nx.index }); continue; }
      if (r.isHold && r.index !== act) { out.push({ ...r, pattern: 'H', holdIdx: r.index }); continue; }
      out.push(r);
    }
    return out;
  }
  public static isHoldLeg(l: LegDefinition): boolean { return l.leg.type === LegType.HM || l.leg.type === LegType.HF || l.leg.type === LegType.HA; }
  public sameFix(a: LegDefinition, b: LegDefinition): boolean {
    const ua = Fms.fixUid(a.leg), ub = Fms.fixUid(b.leg);
    if (ua || ub) { return ua === ub; }
    return a.leg.lat !== undefined && b.leg.lat !== undefined && Math.abs(a.leg.lat - b.leg.lat) < 1e-6 && Math.abs((a.leg.lon || 0) - (b.leg.lon || 0)) < 1e-6;
  }
  public missedRows(): Row[] {
    const p = this.plan, out: Row[] = [], map = this.mapIndex();
    if (map < 0) { return out; }
    for (let i = map; i < p.length; i++) { const l = p.getLeg(i); if (i > map && !BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { break; } out.push(this.row(l, i, p.activeLateralLeg)); }
    return this.mergeHolds(out, p.activeLateralLeg);
  }
  /** rows of a procedure under review (SID / ARRIVAL REVIEW pages): built in the planner's scratch plan 1, same names as on activation */
  public async reviewRows(legs: FlightPlanLeg[], flags: number[] = []): Promise<Row[]> {
    const saved = { ...this.names };
    if (this.planner.hasFlightPlan(1)) { this.planner.deleteFlightPlan(1); }
    const pl = this.planner.createFlightPlan(1); pl.addSegment(0, FlightPlanSegmentType.Enroute);
    legs.forEach((l, k) => pl.addLeg(0, l, undefined, flags[k] || 0));
    this.names = saved;
    try { await pl.calculate(0); } catch (e) { /* rows without distances */ }
    const out: Row[] = [];
    for (let i = 0; i < pl.length; i++) { out.push(this.row(pl.getLeg(i), i, -5, -1)); }
    return out;
  }
  private row(l: LegDefinition, i: number, act: number, destIdxIn?: number): Row {
    const c = l.calculated, disc = Fms.isDisc(l);
    const t = l.leg.turnDirection, noAlt = !!(l.userData && l.userData.noAlt);
    const isRw = l.leg.fixIcaoStruct && l.leg.fixIcaoStruct.type === 'R';
    const destIdx = destIdxIn !== undefined ? destIdxIn : this.closed ? this.lastPrimaryIndex() : -1;
    return {
      kind: disc ? 'disc' : 'wpt', index: i, leg: l, ident: l.name || '', isFrom: i === act - 1, isTo: i === act,
      crs: c && c.initialDtk !== undefined && !disc ? c.initialDtk : null,
      dist: c && !disc ? c.distanceWithTransitions * M2NM : null,
      turn: t === LegTurnDirection.Left ? 'L' : t === LegTurnDirection.Right ? 'R' : '', flyover: l.leg.flyOver,
      pattern: [LegType.HA, LegType.HF, LegType.HM].indexOf(l.leg.type) >= 0 ? 'H' : l.leg.type === LegType.PI ? 'P' : l.leg.type === LegType.AF ? 'A' : '',
      spd: l.verticalData.speed || l.leg.speedRestriction || 0,
      alt1Ft: FT(l.verticalData.altDesc !== AltitudeRestrictionType.Unused ? l.verticalData.altitude1 : l.leg.altitude1),
      alt2Ft: FT(l.verticalData.altDesc !== AltitudeRestrictionType.Unused ? l.verticalData.altitude2 : l.leg.altitude2),
      altDesc: noAlt ? AltitudeRestrictionType.Unused : l.verticalData.altDesc !== AltitudeRestrictionType.Unused ? l.verticalData.altDesc : l.leg.altDesc,
      isRunway: !!isRw, isDest: i === destIdx, ataSec: this.ata.get(this.legUid(l)) ?? null,
      holdIdx: -1, hdgSel: !!(l.userData && l.userData.hdgSel), isHold: Fms.isHoldLeg(l),
    };
  }
  /** last leg of the primary plan (before the missed approach) */
  public lastPrimaryIndex(): number {
    const p = this.plan; let k = p.length - 1;
    while (k > 0 && BitFlags.isAll(p.getLeg(k).flags, LegDefinitionFlags.MissedApproach)) { k--; }
    return k;
  }
  /** flight-plan distance from the aircraft to leg `idx` end, NM */
  public distTo(idx: number): number | null {
    const p = this.plan, act = p.activeLateralLeg; if (idx < act) { return null; }
    const d0 = this.distToActive(); if (d0 === null) { return null; }
    let d = d0;
    for (let i = act + 1; i <= idx && i < p.length; i++) { const c = p.getLeg(i).calculated; d += c ? c.distanceWithTransitions * M2NM : 0; }
    return d;
  }
  public destDist(): number | null { return this.dest ? this.distTo(this.lastPrimaryIndex()) : null; }
  public hasPlan(): boolean { return this.plan.length > 1 || !!this.dest; }
  /** FMZ 'airborne' sequencing hook (LNAV computer moved the active leg) */
  public onActiveLegChanged(prev: number, now: number): void {
    if (now === prev + 1) { this.noteSequenced(prev); }
    if (this.holdExitDir && this.plan.tryGetLeg(now) !== this.holdExitDir.df) { this.holdExitDir = null; }   // v0.71b: the hold fix crossed
    this.revision++;
  }
  public facTypeOf(f: Facility): FacilityType { return facType(f); }
  // ================================================================================================================ build 3
  /** bump the revision after a leg / user-data edit (recalculates) */
  public touch(): void { this.bump(); }
  /** LNAV sequencing suspended (the instrument copies Guidance.out.suspended) */
  public lnavSuspended = false;
  /** hold leg (global index) the pilot pressed EXIT for while holding */
  public holdExiting = -1;
  /** v0.71b: EXIT pressed in a hold at a facility - the direct-to back to its fix that replaced it (the DF leg) and the hold, for RESUME HOLD */
  public holdExitDir: { df: LegDefinition; def: HoldDef } | null = null;
  /** v0.71b: EXIT in a hold at a lat/lon fix - the SDK's unsuspend is deferred to the inbound leg (holdExitTick) */
  private holdExitPend = false;
  /** replace leg i by a modified copy (name, flags, vertical and user data kept) */
  public replaceLeg(i: number, mod: Partial<FlightPlanLeg>): void {
    const p = this.plan, l = p.tryGetLeg(i); if (!l) { return; }
    const si = p.getSegmentIndex(i), sl = p.getSegmentLegIndex(i), name = l.name || '';
    const vd = { ...l.verticalData }, ud = { ...(l.userData || {}) }, flags = l.flags;
    const act = p.activeLateralLeg;
    const leg = FlightPlan.createLeg({ ...l.leg, ...mod });
    p.removeLeg(si, sl);
    this.pendingName = name; p.addLeg(si, leg, sl, flags); this.pendingName = '';
    p.setLegVerticalData(i, vd as never);
    for (const k of Object.keys(ud)) { p.setLegUserData(i, k, ud[k]); }
    if (act === i) { p.setLateralLeg(i); p.setCalculatingLeg(i); }
    this.bump();
  }
  // ---------------------------------------------------------------------------------------------- constraints (build 3)
  /** VNAV extras at a waypoint: path angle (1-6, 0 = computed), CLB / DES type */
  public setVert(index: number, v: { angle?: number | null; vtype?: 'C' | 'D' | null }): void {
    const p = this.plan; if (!p.tryGetLeg(index)) { return; }
    if (v.angle !== undefined) { if (v.angle === null) { p.deleteLegUserData(index, 'angle'); } else { p.setLegUserData(index, 'angle', v.angle); } }
    if (v.vtype !== undefined) { if (v.vtype === null) { p.deleteLegUserData(index, 'vtype'); } else { p.setLegUserData(index, 'vtype', v.vtype); } }
    p.deleteLegUserData(index, 'noAlt');
    this.revision++;
  }
  // ---------------------------------------------------------------------------------------------- holds (spec_F 2, PT-15..PT-28)
  public holdLeg(i: number): LegDefinition | null { const l = this.plan.tryGetLeg(i); return l && Fms.isHoldLeg(l) ? l : null; }
  /** the hold flown at fix row index i (a hold leg right after it), -1 none */
  public holdAfter(i: number): number { const p = this.plan, a = p.tryGetLeg(i), b = p.tryGetLeg(i + 1); return a && b && Fms.isHoldLeg(b) && this.sameFix(a, b) ? i + 1 : -1; }
  /** hold parameters for the HOLDING PATTERN page: pilot definition (user data) or the data base leg */
  public holdDef(h: number): HoldDef | null {
    const l = this.holdLeg(h); if (!l) { return null; }
    const u = (l.userData && l.userData.hold) as HoldDef | undefined; if (u) { return { ...u, entered: { ...u.entered } }; }
    const crs = l.leg.trueDegrees ? this.trueToMag(l.leg.course) : l.leg.course;
    const mins = l.leg.distanceMinutes, d = l.leg.distance || 0;
    const kt = this.holdKt(h);
    const time = mins ? (d || 1) : d / 1852 / kt * 60, dist = mins ? (d || 1) * kt / 60 : d / 1852;
    return { inbound: Math.round(crs) % 360, turn: l.leg.turnDirection === LegTurnDirection.Left ? 'L' : 'R', mode: mins ? 'TIME' : 'DIST', time: Math.round(time * 10) / 10,
      dist: Math.round(dist * 10) / 10, spd: l.leg.speedRestriction || 0, entered: {} };
  }
  /** PT-16: 250 kt below 14 000 ft, 350 above (time <-> distance) */
  public holdKt(h: number): number { void h; return this.host.altFt() >= 14000 ? 350 : 250; }
  /** default definition at fix leg i: inbound = the plan course into the fix, R turn, 1.0 / 1.5 min, 200 kt (PT-16) */
  public holdDefault(i: number, ppos: boolean): HoldDef {
    const l = this.plan.tryGetLeg(i), c = l && l.calculated;
    let crsT = this.host.trkTrue();
    if (!ppos && c && c.startLat !== undefined && c.endLat !== undefined && c.startLon !== undefined && c.endLon !== undefined
      && gcNm(c.startLat, c.startLon, c.endLat, c.endLon) > 0.5) { crsT = (bearingTrue(c.endLat, c.endLon, c.startLat, c.startLon) + 180) % 360; }
    else if (!ppos && c && c.initialDtk !== undefined) { crsT = c.initialDtk; }
    const time = this.host.altFt() >= 14000 ? 1.5 : 1.0, kt = this.host.altFt() >= 14000 ? 350 : 250;
    const sp = l ? (l.verticalData.speed || l.leg.speedRestriction || 0) : 0;
    // v1.93n: never above the maximum holding speed at the hold's altitude (KDCA 2026-11-17: the STAR's 250 kt at ALWYZ became the hold
    // speed at 10,000 ft, where the limit is 230)
    const spd = Math.min(sp > 0 ? sp : 200, Fms.maxHoldKt(this.holdAltFt(i)));
    return { inbound: Math.round(this.trueToMag(crsT)) % 360, turn: 'R', mode: 'TIME', time, dist: Math.round(time * kt / 6) / 10, spd, entered: {} };
  }
  /** insert (or redefine) the hold at fix leg i (spec_F PT-15 / PT-17): an HM leg after the fix; ppos = present-position hold */
  public setHold(i: number, d: HoldDef, ppos = false): string | null {
    const p = this.plan;
    if (p.length >= 100) { return MSG.FPL_FULL; }
    const pos = this.host.pos();
    const mk = (fix: Readonly<FlightPlanLeg> | null): FlightPlanLeg => FlightPlan.createLeg({
      type: LegType.HM, ...(fix && ICAO.isValueFacility(fix.fixIcaoStruct) ? { fixIcaoStruct: fix.fixIcaoStruct } : fix ? { lat: fix.lat, lon: fix.lon } : { lat: pos.lat, lon: pos.lon }),
      course: d.inbound === 0 ? 360 : d.inbound, trueDegrees: false, turnDirection: d.turn === 'L' ? LegTurnDirection.Left : LegTurnDirection.Right,
      distance: d.mode === 'TIME' ? d.time : d.dist * 1852, distanceMinutes: d.mode === 'TIME', speedRestriction: d.spd,
    });
    if (ppos) {
      // *PPOS hold: inserted as the TO waypoint in front of the old TO, flown at once
      const act = Math.max(1, p.activeLateralLeg);
      const si = Math.max(SEG.DEP, p.getSegmentIndex(Math.min(act, p.length - 1))), at = act - this.seg(si).offset;
      this.pendingName = '*PPOS'; const hl = p.addLeg(si, mk(null), Math.max(0, at)); this.pendingName = '';
      const hi = p.getLegIndexFromLeg(hl); p.setLegUserData(hi, 'hold', d); p.setLegUserData(hi, 'ppos', true);
      p.setLateralLeg(hi); p.setCalculatingLeg(hi); this.bump(); return null;
    }
    const fix = p.tryGetLeg(i); if (!fix || Fms.isDisc(fix)) { return MSG.INVALID_ENTRY; }
    const old = this.holdAfter(i);
    this.keepActive(() => {
      const si = p.getSegmentIndex(i), sl = p.getSegmentLegIndex(i);
      if (old >= 0) { p.removeLeg(p.getSegmentIndex(old), p.getSegmentLegIndex(old)); }
      // a hold on a flyover fix drops the flyover (PT-47)
      this.pendingName = fix.name || ''; p.addLeg(si, mk(fix.leg), sl + 1); this.pendingName = '';
      p.setLegUserData(i + 1, 'hold', d);
    });
    if (fix.leg.flyOver && fix.userData && fix.userData.pilotFlyover) { this.replaceLeg(i, { flyOver: false }); this.plan.deleteLegUserData(i, 'pilotFlyover'); }
    this.bump(); return null;
  }
  public deleteHold(h: number): string | null {
    const p = this.plan, l = this.holdLeg(h); if (!l) { return MSG.INVALID_DELETE; }
    if (h === p.activeLateralLeg && this.lnavSuspended) { return MSG.INVALID_DELETE; }    // in the hold: EXIT (PT-22)
    const ppos = !!(l.userData && l.userData.ppos);
    this.keepActive(() => { p.removeLeg(p.getSegmentIndex(h), p.getSegmentLegIndex(h)); });
    if (ppos && p.activeLateralLeg >= p.length) { p.setLateralLeg(Math.max(1, p.length - 1)); }
    if (this.holdExiting === h) { this.holdExiting = -1; }
    this.bump(); return null;
  }
  private holdResizeT = -1e9;
  /** v0.84 (KDAB 2026-10-16b, 21:53: 'one overshoot in the hold', climbing - the inbound turn flown at TAS 307 -> 320 kt went 0.49 NM
   *  wide at the 30 deg bank limit): the racetrack is sized on the inbound leg, but the two turns after the fix come 3-6 min later, by
   *  which time a climbing aircraft is faster.  Climbing (V/S > 300 fpm) with TAS rising, the size is now taken for the TAS expected at
   *  the end of the second turn: present trend x time to fly fix + outbound turn + outbound leg + inbound turn, but no further than the
   *  time to reach the preselector at the present V/S (the TAS stops rising there - without that cap the racetrack stayed ~40 % too big
   *  after the climb); trend clamped 0..1 kt/s, lead <= 60 kt.  Level (accelerating or not) or descending: as before.
   *  false = the v0.70 sizing (bench comparison). */
  public static HOLD_LEAD = true;
  /** v0.84: TAS trend (kt/s, ~30 s smoothing) for HOLD_LEAD */
  private tasTr = { t: -1, tas: 0, rate: 0 };
  /** v0.70 (HoldPatch.ts): LNAV tracking the hold's inbound leg (legIdx / vecIdx / mode from the LNAV computer) with a racetrack built
   *  for another speed - the hold leg is calculated again with the turn radius for the present TAS + wind.  Returns true if it asked. */
  public holdResize(legIdx: number, vecIdx: number, mode: number, now: number): boolean {
    { const tas = this.host.tas(), tr = this.tasTr, dt = (now - tr.t) / 1000;                // v0.84: TAS trend
      if (tr.t < 0 || dt >= 10) { tr.t = now; tr.tas = tas; tr.rate = 0; }
      else if (dt > 0.2) { tr.rate += ((tas - tr.tas) / dt - tr.rate) * Math.min(1, dt / 30); tr.t = now; tr.tas = tas; } }
    const p = this.plan;
    if (!HOLD_PATCH.on || legIdx !== p.activeLateralLeg || mode !== LNavTransitionMode.None || now - this.holdResizeT < 5000) { return false; }
    const l = p.tryGetLeg(legIdx), v = l && l.calculated ? l.calculated.flightPath[vecIdx] : undefined;
    const inb = !!v && BitFlags.isAll(v.flags, FlightPathVectorFlags.HoldInboundLeg);
    // v0.71 (KDAB 2026-10-16, OMN hold at FL350): (a) the outbound-leg resize moved the leg being flown - LNAV jogged towards the
    // outside of the hold before the turn; (b) a resize at the fix crossing with EXIT HOLD armed - FROM line EXITING HOLD, but 1.7 full
    // circles of constant radius at the fix (XTK 0.00: the rebuilt leg itself).  Now only on the inbound leg, never once EXIT HOLD is
    // armed, and not within 2 NM / 40 s of the fix; a larger turn still needed at the fix is flown as an overshoot of the next leg.
    if (!l || !Fms.isHoldLeg(l) || !inb || this.holdExiting === legIdx) { return false; }
    const pos = this.host.pos(), dLon = (v!.endLon - pos.lon) * Math.cos(pos.lat * Math.PI / 180);
    const dFix = Math.hypot(v!.endLat - pos.lat, dLon) * 60;                  // NM to the hold fix (end of the inbound vector)
    if (dFix < Math.max(2, Math.max(this.host.gs(), 60) * 40 / 3600)) { return false; }
    let kt = this.host.tas() + Math.max(0, this.host.windSpd());
    const vsNow = this.host.vs(), sel = this.host.selAltFt ? this.host.selAltFt() : NaN;
    if (Fms.HOLD_LEAD && this.tasTr.rate > 0.02 && vsNow > 300 && isFinite(sel) && sel > this.host.altFt()) {   // v0.84: climbing
      const rNm = holdRadiusFor(Math.max(180, kt)) / 1852, legNm = v!.distance > 0 ? v!.distance / 1852 : 0;
      const tTurns = (dFix + 2 * Math.PI * rNm + legNm) / Math.max(this.host.gs(), 120) * 3600;   // s to the end of the 2nd turn
      const tClimb = (sel - this.host.altFt()) / vsNow * 60;                    // s to the preselector
      kt += Math.min(60, Math.min(1, this.tasTr.rate) * Math.min(600, tTurns, tClimb));
    }
    const built = holdBuiltRadius(l), need = holdRadiusFor(Math.max(180, kt));
    if (!(built > 0) || (need <= built * HOLD_RESIZE.HI && need >= built * HOLD_RESIZE.LO)) { return false; }
    this.holdResizeT = now; HOLD_PATCH.pending.set(l, need);
    void p.calculate(Math.max(0, legIdx - 1));
    return true;
  }
  /** in a hold (the hold leg is TO) */
  public inHold(): boolean { const l = this.plan.tryGetLeg(this.plan.activeLateralLeg); return !!l && Fms.isHoldLeg(l); }
  /** the hold flown at / next after the TO fix: its global index, -1 none */
  public nextHold(): number {
    const p = this.plan, act = p.activeLateralLeg;
    if (this.inHold()) { return act; }
    return this.holdAfter(act);
  }
  /** EXIT / RESUME HOLD (PT-19..PT-23): before the fix EXIT deletes the hold; in the hold EXIT returns to the fix and continues.
   *  v0.71b (KDAB 2026-10-16 22:07:11: EXIT pressed 50 s after crossing OMN, 54 deg into the outbound turn - the SDK's unsuspend left
   *  LNAV on that turn vector (transition mode Unsuspend) for a full 4.3 NM circle; it left the hold only on passing OMN again 5.7 min
   *  later; 10-16 19:07 likewise 1.7 circles): FMZ p. 6-131 'After crossing the holding fix, if the EXIT prompt is selected, the
   *  aircraft turns back to the holding fix, crosses the fix, and continues with the flight plan' - a direct-to the hold fix in place
   *  of the hold leg (the turn back is the direct-to's turn, from the present track).  The hold is kept: RESUME HOLD puts it back
   *  after the direct-to ('continues to the holding fix and then resumes the holding pattern').  A hold at a lat/lon point (no
   *  facility to go direct to): the SDK's exit, released on the inbound leg (holdExitTick). */
  public exitHold(): void {
    const h = this.nextHold(); if (h < 0) { return; }
    if (h !== this.plan.activeLateralLeg) { this.deleteHold(h); return; }
    const l = this.plan.getLeg(h), def = (l.userData && l.userData['hold']) as HoldDef | undefined;
    if (ICAO.isValueFacility(l.leg.fixIcaoStruct) && this.host.gs() > 30 && this.directTo(h) === null) {
      const df = this.plan.tryGetLeg(this.plan.activeLateralLeg);
      this.holdExitDir = df && def ? { df, def } : null;
      this.holdExiting = -1; this.holdExitPend = false; this.revision++;
      return;
    }
    this.holdExiting = h; this.holdExitPend = true;
    this.revision++;
  }
  /** v0.71b: the deferred SDK exit (a hold at a lat/lon point) - released once LNAV tracks the hold's inbound leg (the unsuspend works
   *  there: fms_hold_bench x0 / x1 / x / y), never from the turns or the outbound leg.  FmsInstrument calls it each update. */
  public holdExitTick(legIdx: number, vecIdx: number, mode: number): void {
    if (!this.holdExitPend) { return; }
    const p = this.plan;
    if (this.holdExiting !== p.activeLateralLeg) { this.holdExitPend = false; return; }
    const l = p.tryGetLeg(legIdx), v = l && l.calculated ? l.calculated.flightPath[vecIdx] : undefined;
    if (legIdx !== p.activeLateralLeg || mode !== LNavTransitionMode.None || !v || !BitFlags.isAll(v.flags, FlightPathVectorFlags.HoldInboundLeg)) { return; }
    this.holdExitPend = false;
    this.bus.getPublisher<Record<string, boolean>>().pub('suspend_sequencing', false, false);
    this.revision++;
  }
  /** v0.71b: LNAV is flying a turn - a leg-to-leg transition (ingress / egress) or a turn vector of a leg (DF / CA initial turns, arcs,
   *  holds).  The periodic recalculation (FmsInstrument, every 3 s) waits meanwhile: it sizes the transition turns from the present
   *  ground speed, so each one rebuilt the turn being flown a little differently - KDAB 2026-10-16 22:16:23-22:17:02, the turn onto
   *  the DME arc decelerating 199 -> 191 kt: the roll command dipped 8 - 15 deg every 3.3 s (the author: 'LNAV hunts a little bit on the
   *  transition to the DME arc').  Plan edits still recalculate at once (bump). */
  public lnavTurning(suspended: boolean): boolean {
    const tr = this.lnavTrack; if (tr.legIdx < 0) { return false; }
    if (tr.mode === LNavTransitionMode.Ingress || tr.mode === LNavTransitionMode.Egress) { return true; }
    const c = this.plan.tryGetLeg(tr.legIdx)?.calculated; if (!c) { return false; }
    const vs = tr.mode === LNavTransitionMode.Unsuspend || suspended ? c.flightPath : c.ingressToEgress;
    const v = vs[tr.vecIdx];
    return !!v && !FlightPathUtils.isVectorGreatCircle(v);
  }
  /** v0.71b: flying the direct-to back to the fix of a hold left with EXIT (the CDU shows EXITING HOLD / RESUME HOLD) */
  public exitingHoldDir(): boolean { const x = this.holdExitDir; return !!x && this.plan.tryGetLeg(this.plan.activeLateralLeg) === x.df && this.airborne(); }
  public resumeHold(): void {
    const x = this.holdExitDir;
    if (x) {
      this.holdExitDir = null;
      const i = this.plan.getLegIndexFromLeg(x.df);
      if (i >= 0 && i === this.plan.activeLateralLeg) { this.setHold(i, { ...x.def, entered: {} }); }
      return;
    }
    const h = this.nextHold(); if (h < 0 || h !== this.plan.activeLateralLeg) { return; }
    this.holdExiting = -1; this.holdExitPend = false;
    this.bus.getPublisher<Record<string, boolean>>().pub('suspend_sequencing', true, false);
    this.revision++;
  }
  /** ACTIVE FLT PLAN 4L EXIT: one minute before the hold fix, or in the hold */
  public exitAvailable(): boolean {
    const h = this.nextHold(); if (h < 0) { return false; }
    if (h === this.plan.activeLateralLeg) { return true; }
    const d = this.distToActive(), gs = Math.max(this.host.gs(), 60);
    return this.airborne() && d !== null && d / gs * 3600 <= 60;
  }
  /** v1.93n (KCMH-KDCA 2026-11-17: ALWYZ hold at 10,000 ft flown at 247-256 KIAS - the FMS hold speed was the STAR's 250 kt speed
   *  restriction at the fix): maximum holding speed, KIAS, at an altitude - FAA (AIM 5-3-8): 200 kt to 6,000 ft MSL, 230 kt 6,001-14,000 ft,
   *  265 kt above (ICAO is 230 to 14,000 ft too).  The FMZ text gives no table for the basic perf modes - INFERRED. */
  public static maxHoldKt(altFt: number): number { return altFt <= 6000 ? 200 : altFt <= 14000 ? 230 : 265; }
  /** v1.93n: the altitude the hold at fix row i will be flown at: the VNAV prediction at the fix, else its altitude constraint, else the
   *  present altitude */
  public holdAltFt(i: number): number {
    const pr = this.vnav && this.perf.ok() ? this.vnav.pred.get(i) : undefined;
    if (pr && isFinite(pr.alt) && pr.alt > 0) { return pr.alt; }
    const l = this.plan.tryGetLeg(i);
    if (l) {
      const vd = l.verticalData.altDesc !== AltitudeRestrictionType.Unused, a = vd ? l.verticalData.altitude1 : l.leg.altitude1;
      if ((vd || l.leg.altDesc !== AltitudeRestrictionType.Unused) && a > 0) { return a / 0.3048; }
    }
    return this.host.altFt();
  }
  /** holding speed command (SPD-13 / PT-25): in the hold, and from the deceleration point before the fix.  v1.93n: a speed the pilot did
   *  not enter is capped at the maximum holding speed (present altitude in the hold, the hold's altitude before it) */
  public holdSpeed(): number {
    const h = this.nextHold(); if (h < 0) { return 0; }
    const d = this.holdDef(h); let v = d && d.spd > 0 ? d.spd : 200;
    if (!(d && d.entered && d.entered.spd)) { v = Math.min(v, Fms.maxHoldKt(h === this.plan.activeLateralLeg ? this.host.altFt() : this.holdAltFt(h - 1))); }
    if (h === this.plan.activeLateralLeg) { return v; }
    const dist = this.distToActive(), ias = this.host.ias(), gs = Math.max(this.host.gs(), 60);
    const decel = ias > v ? (ias - v) / 0.75 * gs / 3600 + 1 : 1;
    return dist !== null && dist <= decel ? v : 0;
  }
  /** IM-4 entry type at the fix: DIRECT / TEARDROP / PARALLEL from the course into the fix */
  public holdEntry(h: number): 'DIRECT' | 'TEARDROP' | 'PARALLEL' { const d = this.holdDef(h); return d ? this.entryFor(d, h - 1) : 'DIRECT'; }
  public entryFor(d: HoldDef, fixIdx: number): 'DIRECT' | 'TEARDROP' | 'PARALLEL' {
    const fl = this.plan.tryGetLeg(fixIdx), c = fl && fl.calculated;
    let toFix = this.trueToMag(this.host.trkTrue());
    if (fl && c && c.startLat !== undefined && c.endLat !== undefined && c.startLon !== undefined && c.endLon !== undefined && fixIdx >= this.plan.activeLateralLeg
      && gcNm(c.startLat, c.startLon, c.endLat, c.endLon) > 0.5) {
      toFix = this.trueToMag((bearingTrue(c.endLat, c.endLon, c.startLat, c.startLon) + 180) % 360);
    }
    let th = ((toFix - d.inbound) % 360 + 540) % 360 - 180; if (d.turn === 'L') { th = -th; }
    if (th >= -70 && th <= 110) { return 'DIRECT'; }
    return th > 110 ? 'TEARDROP' : 'PARALLEL';
  }
  // ---------------------------------------------------------------------------------------------- flyover (PT-38 / PT-39)
  public setFlyover(i: number, on: boolean): string | null {
    const l = this.plan.tryGetLeg(i); if (!l || Fms.isDisc(l) || Fms.isHoldLeg(l)) { return MSG.INVALID_ENTRY; }
    if (on && this.holdAfter(i) >= 0) { return MSG.INVALID_ENTRY; }               // Table 6-4: HOLD + FLYOVER not combined (hold drops it)
    this.replaceLeg(i, { flyOver: on });
    if (on) { this.plan.setLegUserData(i, 'pilotFlyover', true); } else { this.plan.deleteLegUserData(i, 'pilotFlyover'); }
    return null;
  }
  // ---------------------------------------------------------------------------------------------- procedure turn (PT-29..PT-36)
  public ptIndex(): number { const p = this.plan; for (let i = Math.max(1, p.activeLateralLeg - 1); i < p.length; i++) { if (p.getLeg(i).leg.type === LegType.PI) { return i; } } return -1; }
  public ptInfo(i: number): { ident: string; boundary: number; inbound: number; side: 'L' | 'R'; ang: number; turnOut: number; outNm: number; done: boolean } | null {
    const p = this.plan, l = p.tryGetLeg(i); if (!l || l.leg.type !== LegType.PI) { return null; }
    const nx = p.tryGetLeg(i + 1);
    let inbound = nx ? (nx.leg.trueDegrees ? this.trueToMag(nx.leg.course) : nx.leg.course) : 0;
    if (nx && nx.calculated && nx.calculated.initialDtk !== undefined && !inbound) { inbound = this.trueToMag(nx.calculated.initialDtk); }
    const out = (inbound + 180) % 360, turnOut = l.leg.trueDegrees ? this.trueToMag(l.leg.course) : l.leg.course;
    const dd = ((turnOut - out) % 360 + 540) % 360 - 180;
    const fv = l.calculated && l.calculated.flightPath[0];
    return { ident: l.name || '', boundary: (l.leg.distance || 0) / 1852 || 10, inbound: Math.round(inbound) % 360, side: dd < 0 ? 'L' : 'R', ang: Math.round(Math.abs(dd)),
      turnOut: Math.round((turnOut + 360) % 360), outNm: fv ? fv.distance / 1852 : 0, done: p.activeLateralLeg > i };
  }
  public setPtAngle(i: number, side: 'L' | 'R', ang: number): string | null {
    const t = this.ptInfo(i); if (!t) { return MSG.INVALID_ENTRY; }
    if (t.done || this.plan.activeLateralLeg === i && this.lnavDist !== null) { return 'UNABLE PCDR TURN CHANGE'; }
    const out = (t.inbound + 180) % 360, c = ((out + (side === 'L' ? -ang : ang)) % 360 + 360) % 360;
    this.replaceLeg(i, { course: c === 0 ? 360 : c, trueDegrees: false }); return null;
  }
  public deletePt(i: number): string | null {
    const p = this.plan, l = p.tryGetLeg(i); if (!l || l.leg.type !== LegType.PI) { return MSG.INVALID_DELETE; }
    const prev = p.tryGetLeg(i - 1);
    this.keepActive(() => {
      p.removeLeg(p.getSegmentIndex(i), p.getSegmentLegIndex(i));
      if (prev && this.sameFix(prev, l) && i - 1 > 0 && i - 1 !== p.activeLateralLeg - 1) { p.removeLeg(p.getSegmentIndex(i - 1), p.getSegmentLegIndex(i - 1)); }
    });
    this.bump(); return null;
  }
  // ---------------------------------------------------------------------------------------------- intercept (spec_D figs 9-3..9-12, DIR-6)
  /** radial / course intercept: *RRxx at the crossing of the FROM fix's outbound radial and the inbound course to TO (both magnetic) */
  public async interceptRadial(toIdx: number, radialOut: number, inbound: number): Promise<string | null> {
    const p = this.plan;
    if (!p.tryGetLeg(toIdx)?.calculated || !p.tryGetLeg(toIdx - 1)?.calculated) { try { await p.calculate(0); } catch (e) { /* */ } }
    const to = p.tryGetLeg(toIdx), from = p.tryGetLeg(toIdx - 1);
    const fc = from && from.calculated, tc = to && to.calculated;
    if (!to || !from || !fc || !tc || fc.endLat === undefined || fc.endLon === undefined || tc.endLat === undefined || tc.endLon === undefined) { return MSG.INVALID_ENTRY; }
    const mv = this.host.magvar();
    const a = new GeoCircle(new Float64Array(3), 0).setAsGreatCircle({ lat: fc.endLat, lon: fc.endLon }, (radialOut + mv + 360) % 360);
    const b = new GeoCircle(new Float64Array(3), 0).setAsGreatCircle({ lat: tc.endLat, lon: tc.endLon }, (inbound + mv + 360) % 360);
    const out = [new GeoPoint(0, 0), new GeoPoint(0, 0)];
    const n = a.intersectionGeoPoint(b, out); if (n < 1) { return 'NO INTERSECTION'; }
    // the crossing ahead on the outbound radial and before TO on the inbound course
    let best: GeoPoint | null = null, bd = 1e9;
    for (let k = 0; k < n; k++) {
      const q = out[k], d1 = gcNm(fc.endLat, fc.endLon, q.lat, q.lon), d2 = gcNm(q.lat, q.lon, tc.endLat, tc.endLon);
      const brOut = bearingTrue(fc.endLat, fc.endLon, q.lat, q.lon), brIn = bearingTrue(q.lat, q.lon, tc.endLat, tc.endLon);
      const okOut = Math.abs(((brOut - radialOut - mv) % 360 + 540) % 360 - 180) < 30, okIn = Math.abs(((brIn - inbound - mv) % 360 + 540) % 360 - 180) < 30 || d2 < 0.5;
      if (okOut && okIn && d1 + d2 < bd) { bd = d1 + d2; best = q; }
    }
    if (!best || bd > 2000) { return 'NO INTERSECTION'; }
    this.offset = null;
    const onAct = toIdx === p.activeLateralLeg && this.airborne();
    const m = this.insertPoint(best.lat, best.lon, toIdx, '*RR');
    if (!m && onAct) { this.activateInserted(best.lat, best.lon, toIdx); }
    return m;
  }
  /** v0.85c: an intercept defined on the ACTIVE leg (the FROM already passed - spec_D: DSPLY lit) starts at once: the inserted leg (to
   *  the *RR point / the heading-select leg) becomes the active leg.  The heading-select leg is then passed on by LN-8 (FmsInstrument):
   *  LNAV drops to heading select and the inbound course leg is armed. */
  private activateInserted(lat: number, lon: number, near: number): void {
    const p = this.plan, k = this.findLatLon(lat, lon, Math.max(0, near - 1));
    if (k >= 1 && k !== p.activeLateralLeg) { p.setLateralLeg(k); p.setCalculatingLeg(k); this.unsuspend(); this.bump(); }
  }
  /** LN-8: an ACTIVE FLY HDG SEL / TO INTERCEPT leg hands over at once to the inbound-course leg after it (LNAV drops to heading select,
   *  the inbound course is armed).  v1.89 (KCMH-KDCA 2026-11-17: the intercept to KATRN sat behind *MAN03 and a discontinuity; deleting the
   *  active *MAN03 slid the heading leg into the active slot WITHOUT changing the active index, the instrument only ran LN-8 on an index
   *  change, and the FMS stayed on the heading leg - anchored ~30 NM back on the inbound course - until a DIR): checked on every update by
   *  the instrument.  Returns true when it moved the active leg. */
  public hdgSelHandover(air: boolean): boolean {
    const p = this.plan, a = p.activeLateralLeg, al = p.tryGetLeg(a);
    if (!air || !al || !al.userData || !al.userData.hdgSel || a + 1 >= p.length) { return false; }
    p.setLateralLeg(a + 1); p.setCalculatingLeg(a + 1); this.revision++; return true;
  }
  /** heading-select intercept (fig 9-12): a FLY HDG SEL / TO INTERCEPT leg before TO; the inbound course is captured from LNAV ARM (LN-8) */
  public async interceptHdg(toIdx: number, inbound: number): Promise<string | null> {
    const p = this.plan;
    if (!p.tryGetLeg(toIdx)?.calculated) { try { await p.calculate(0); } catch (e) { /* */ } }
    const to = p.tryGetLeg(toIdx), tc = to && to.calculated;
    if (!to || !tc || tc.endLat === undefined || tc.endLon === undefined) { return MSG.INVALID_ENTRY; }
    const pos = this.host.pos();
    const back = Math.max(30, gcNm(pos.lat, pos.lon, tc.endLat, tc.endLon) + 20);
    const [lat, lon] = offsetLL(tc.endLat, tc.endLon, (inbound + this.host.magvar() + 180 + 360) % 360, back);
    this.offset = null;
    const onAct = toIdx === p.activeLateralLeg && this.airborne();
    const m = this.insertPoint(lat, lon, toIdx, '*INT', 'HDG SEL', { hdgSel: true });
    if (!m && onAct) { this.activateInserted(lat, lon, toIdx); }
    return m;
  }
  // ---------------------------------------------------------------------------------------------- lateral offset (spec_F OF-1..OF-7)
  public offset: Offset | null = null;
  /** OF-4: not on SIDs / STARs / approaches, in patterns or the terminal area (10 NM origin, 25 NM destination) */
  public setOffset(side: 'L' | 'R', nm: number): string | null {
    const p = this.plan, act = p.activeLateralLeg;
    if (p.length < 2 || act < 1) { return MSG.INVALID_ENTRY; }
    const si = p.getSegmentIndex(Math.min(act, p.length - 1));
    if (si === SEG.DEP || si === SEG.ARR || si === SEG.APPR || this.inHold() || this.nextHold() === act + 1) { return 'UNABLE OFFSET'; }
    const pos = this.host.pos(), dd = this.destDist();
    if ((this.origin && gcNm(pos.lat, pos.lon, this.origin.lat, this.origin.lon) < 10) || (dd !== null && dd < 25)) { return 'UNABLE OFFSET'; }
    this.offset = { side, nm, cancelAt: -1 }; this.revision++; return null;
  }
  public cancelOffset(auto: boolean): void { if (this.offset) { this.offset = null; this.revision++; if (auto) { this.onMessage('OFFSET CANCEL'); } } }
  /** signed offset NM (+ right) for guidance / map, 0 none */
  public offsetNm(): number { return this.offset ? (this.offset.side === 'R' ? this.offset.nm : -this.offset.nm) : 0; }
  /** OF-5 / OF-6: cancel at the next waypoint before a > 90 deg course change, a procedure, a pattern or an intercept */
  public offsetCheck(): void {
    const o = this.offset; if (!o) { return; }
    const p = this.plan, act = p.activeLateralLeg;
    if (o.cancelAt >= 0 && act > o.cancelAt) { this.cancelOffset(true); return; }
    if (o.cancelAt >= 0) { return; }
    const a = p.tryGetLeg(act), b = p.tryGetLeg(act + 1);
    if (!a || !b) { return; }
    const sb = p.getSegmentIndex(act + 1);
    const ca = a.calculated && a.calculated.initialDtk, cb = b.calculated && b.calculated.initialDtk;
    const turn = ca !== undefined && cb !== undefined ? Math.abs(((cb - ca) % 360 + 540) % 360 - 180) : 0;
    if (turn > 90 || sb === SEG.ARR || sb === SEG.APPR || Fms.isHoldLeg(b) || b.leg.type === LegType.PI || (b.userData && b.userData.hdgSel) || /^\*(RR|INT)/.test(b.name || '')) {
      o.cancelAt = act; this.onMessage('OFFSET CANCEL NEXT WPT');
    }
  }
  // ---------------------------------------------------------------------------------------------- alternate flight plan (spec_F AL-1..AL-9)
  public altn: { dest: Facility | null; fixes: Facility[]; closed: boolean } = { dest: null, fixes: [], closed: false };
  public altRowsCache: Row[] = [];
  public async setAltDest(ident: string | null): Promise<string | null> {
    if (ident === null) { this.altn = { dest: null, fixes: [], closed: false }; await this.altCalc(); return null; }
    if (!this.dest) { return MSG.INVALID_ENTRY; }
    const ap = await this.nav.airport(ident); const f = ap || (await this.nav.search(ident))[0];
    if (!f) { return MSG.NOT_IN_DB; }
    this.altn = { dest: f, fixes: [], closed: false }; await this.altCalc(); return null;
  }
  public async altInsert(f: Facility, at: number): Promise<string | null> {
    const a = this.altn; if (!a.dest) { return MSG.INVALID_ENTRY; }
    if (ICAO.getUid(f.icaoStruct) === ICAO.getUid(a.dest.icaoStruct) && at >= a.fixes.length) { a.closed = true; await this.altCalc(); return null; }
    if (this.plan.length + a.fixes.length + 2 > 100) { return MSG.FPL_FULL; }
    const k = a.fixes.findIndex((x, n) => n >= at && ICAO.getUid(x.icaoStruct) === ICAO.getUid(f.icaoStruct));   // forward search in the alternate only
    if (k >= 0) { a.fixes.splice(at, k - at); } else { a.fixes.splice(Math.min(at, a.fixes.length), 0, f); }
    await this.altCalc(); return null;
  }
  public async altDelete(k: number): Promise<string | null> {
    const a = this.altn;
    if (k === a.fixes.length && a.closed) { a.closed = false; await this.altCalc(); return null; }
    if (k < 0 || k >= a.fixes.length) { return MSG.INVALID_DELETE; }
    a.fixes.splice(k, 1); await this.altCalc(); return null;
  }
  /** alternate rows (computed in the planner's scratch plan 2): origin = primary destination, fixes, alternate destination if closed */
  public async altCalc(): Promise<void> {
    const a = this.altn;
    if (!a.dest || !this.dest) { this.altRowsCache = []; this.revision++; return; }
    const legs: FlightPlanLeg[] = [Fms.fixLeg(LegType.IF, this.dest), ...a.fixes.map(f => Fms.fixLeg(LegType.TF, f))];
    if (a.closed) { legs.push(Fms.fixLeg(LegType.TF, a.dest)); }
    const saved = { ...this.names };
    if (this.planner.hasFlightPlan(2)) { this.planner.deleteFlightPlan(2); }
    const pl = this.planner.createFlightPlan(2); pl.addSegment(0, FlightPlanSegmentType.Enroute);
    legs.forEach(l => pl.addLeg(0, l));
    this.names = saved;
    try { await pl.calculate(0); } catch (e) { /* rows without distances */ }
    const out: Row[] = [];
    for (let i = 0; i < pl.length; i++) { out.push(this.row(pl.getLeg(i), i, -5, a.closed ? pl.length - 1 : -1)); }
    this.altRowsCache = out; this.revision++;
  }
  /** AL-5: ALTERNATE prompt within 25 NM of the destination (with an approach: after MISSED APPR) */
  public alternateAvailable(): boolean {
    const a = this.altn; if (!a.dest || !this.dest || !this.airborne()) { return false; }
    if (this.arr && this.arr.appr >= 0 && !this.missedActive) { return false; }
    const d = this.destDist(); return d !== null && d <= 25;
  }
  /** AL-6: the alternate route appended after the primary (and the missed approach); both destinations flyover; the plan is
   *  rebuilt as one enroute route so later ARRIVAL selections for the alternate do not touch the legs being flown */
  public activateAlternate(): void {
    const a = this.altn, p = this.plan; if (!a.dest) { return; }
    const act = p.activeLateralLeg;
    const keep: { leg: FlightPlanLeg; name: string; flags: number; vd: unknown; ud: Record<string, unknown> }[] = [];
    for (const si of [SEG.ARR, SEG.APPR, SEG.DEST]) {
      for (const l of this.seg(si).legs) { keep.push({ leg: FlightPlan.createLeg(l.leg), name: l.name || '', flags: l.flags & ~LegDefinitionFlags.MissedApproach, vd: { ...l.verticalData }, ud: { ...(l.userData || {}) } }); }
    }
    const prim = keep.length && this.dest ? keep[keep.length - 1] : null;
    if (prim) { prim.leg = FlightPlan.createLeg({ ...prim.leg, flyOver: true }); }
    else if (this.dest) { keep.push({ leg: FlightPlan.createLeg({ type: LegType.TF, fixIcaoStruct: this.dest.icaoStruct, flyOver: true }), name: this.dest.icaoStruct.ident, flags: 0, vd: null, ud: {} }); }
    for (const f of a.fixes) { keep.push({ leg: Fms.fixLeg(LegType.TF, f), name: f.icaoStruct.ident, flags: 0, vd: null, ud: {} }); }
    for (const si of [SEG.DEST, SEG.APPR, SEG.ARR]) { const s = this.seg(si); while (s.legs.length) { p.removeLeg(si, s.legs.length - 1); } }
    for (const k of keep) {
      this.pendingName = k.name; p.addLeg(SEG.ENR, k.leg, undefined, k.flags); this.pendingName = '';
      const gi = this.seg(SEG.ENR).offset + this.seg(SEG.ENR).legs.length - 1;
      if (k.vd) { p.setLegVerticalData(gi, k.vd as never); }
      for (const key of Object.keys(k.ud)) { p.setLegUserData(gi, key, k.ud[key]); }
    }
    this.dest = a.dest; this.arr = null; this.missedActive = false; this.closed = true;
    this.plan.setDestinationAirport(a.dest.icaoStruct);
    this.setSeg(SEG.DEST, [FlightPlan.createLeg({ type: LegType.TF, fixIcaoStruct: a.dest.icaoStruct, flyOver: true })]);
    this.altn = { dest: null, fixes: [], closed: false }; this.altRowsCache = [];
    if (act < p.length) { p.setLateralLeg(act); p.setCalculatingLeg(act); }
    this.bump();
  }
  /** AL-7: direct to an alternate waypoint (k = index in the alternate fixes, fixes.length = the alternate destination) */
  public directToAlternate(k: number): string | null {
    const a = this.altn; if (!a.dest) { return MSG.INVALID_DIR; }
    const target = k < a.fixes.length ? a.fixes[k] : a.dest;
    this.activateAlternate();
    const idx = this.findFix(target, Math.max(1, this.plan.activeLateralLeg));
    return idx >= 0 ? this.directTo(idx) : this.directTo(target);
  }
  public trueToMag(deg: number): number { return ((deg - this.host.magvar()) % 360 + 360) % 360; }
}

export function gcNm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = Math.PI / 180, dLat = (lat2 - lat1) * r, dLon = (lon2 - lon1) * r;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(a))) * 3440.065;
}
export function bearingTrue(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = Math.PI / 180, y = Math.sin((lon2 - lon1) * r) * Math.cos(lat2 * r);
  const x = Math.cos(lat1 * r) * Math.sin(lat2 * r) - Math.sin(lat1 * r) * Math.cos(lat2 * r) * Math.cos((lon2 - lon1) * r);
  return ((Math.atan2(y, x) / r) + 360) % 360;
}
/** great-circle point at bearing (true) / distance (NM) */
export function offsetLL(lat: number, lon: number, brg: number, nm: number): [number, number] {
  const r = Math.PI / 180, d = nm / 3440.065, b = brg * r, la = lat * r, lo = lon * r;
  const la2 = Math.asin(Math.sin(la) * Math.cos(d) + Math.cos(la) * Math.sin(d) * Math.cos(b));
  const lo2 = lo + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(la), Math.cos(d) - Math.sin(la) * Math.sin(la2));
  return [la2 / r, ((lo2 / r + 540) % 360) - 180];
}
void UnitType; void ActiveLegType;
