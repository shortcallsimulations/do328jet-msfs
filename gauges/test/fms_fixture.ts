// Fixture navigation data base for the FMS benches: a small fictional area (KAAA -> KBBB) with an airway, a SID, a STAR, an ILS
// with transition and missed approach.  Facility objects follow the msfs-sdk interfaces closely enough for the FMS core, the flight
// path calculator and the LNAV computer.
import {
  AirportFacility, Facility, FacilityType, FlightPlan, FlightPlanLeg, ICAO, IcaoValue, LegType, RunwayUtils, AltitudeRestrictionType,
  LegTurnDirection,
} from '@microsoft/msfs-sdk';
import { NavData, VorLike, sliceAirway } from '../ts/src/fms/core/NavData';

const V = (type: string, ident: string, region = 'K2', airport = ''): IcaoValue => ICAO.value(type, region, airport, ident);
const base = (icao: IcaoValue, lat: number, lon: number, name = ''): Facility => ({ icao: ICAO.tryValueToStringV1(icao) as string, icaoStruct: icao, name: name || icao.ident, lat, lon, region: icao.region, city: '' });
const FACS = new Map<string, Facility>();
const add = <T extends Facility>(f: T): T => { FACS.set(ICAO.getUid(f.icaoStruct), f); return f; };

export const W = {
  ABC: add({ ...base(V('V', 'ABC'), 45.30, -92.70, 'ABC VOR'), freqMHz: 113.9, magneticVariation: 0, magvar: 0, type: 1, vorClass: 0, dme: null, ils: null, tacan: null, trueReferenced: false, alt: 0, routes: [] } as unknown as Facility),
  XYZ: add({ ...base(V('V', 'XYZ'), 45.80, -91.40, 'XYZ VOR'), freqMHz: 116.3, magneticVariation: 0, magvar: 0, type: 1, vorClass: 0, dme: null, ils: null, tacan: null, trueReferenced: false, alt: 0, routes: [] } as unknown as Facility),
  ALPHA: add({ ...base(V('W', 'ALPHA'), 45.10, -92.85), routes: [] } as unknown as Facility),
  BRAVO: add({ ...base(V('W', 'BRAVO'), 45.50, -92.30), routes: [] } as unknown as Facility),
  CHARL: add({ ...base(V('W', 'CHARL'), 45.65, -91.90), routes: [] } as unknown as Facility),
  DELTA: add({ ...base(V('W', 'DELTA'), 45.90, -91.20), routes: [] } as unknown as Facility),
  FAFPT: add({ ...base(V('W', 'FAFPT', 'K2', 'KBBB'), 45.93, -91.08), routes: [] } as unknown as Facility),
  DUPE1: add({ ...base(V('W', 'DUPE', 'K2'), 45.20, -92.50), routes: [] } as unknown as Facility),
  DUPE2: add({ ...base(V('W', 'DUPE', 'K5'), 47.20, -88.50), routes: [] } as unknown as Facility),
  // v0.35 RF bench (KRFT, STAR RFS1): IAF -> TF RFA -> RF RFB (left, r 6.72 NM about RFC1) -> RF RFC (left, r 4.5 NM about RFC2, its
  // tangent at RFB 4 deg right of the first arc's - a near-tangent junction as KGUC RNAV 24 HELUP / ROMLY) -> TF RFD
  RFIAF: add({ ...base(V('W', 'RFIAF', 'K7'), 39.849152, -100.113552), routes: [] } as unknown as Facility),
  RFA: add({ ...base(V('W', 'RFA', 'K7'), 39.894754, -99.949995), routes: [] } as unknown as Facility),
  RFB: add({ ...base(V('W', 'RFB', 'K7'), 40.0, -99.853794), routes: [] } as unknown as Facility),
  RFC: add({ ...base(V('W', 'RFC', 'K7'), 40.06741, -99.896713), routes: [] } as unknown as Facility),
  RFD: add({ ...base(V('W', 'RFD', 'K7'), 40.114009, -99.986899), routes: [] } as unknown as Facility),
  RFC1: add({ ...base(V('W', 'RFC1', 'K7'), 40.0, -100.0), routes: [] } as unknown as Facility),
  RFC2: add({ ...base(V('W', 'RFC2', 'K7'), 40.005232, -99.951461), routes: [] } as unknown as Facility),
};
export const J1 = [W.ABC, W.BRAVO, W.CHARL, W.XYZ];

const leg = (p: Partial<FlightPlanLeg>): FlightPlanLeg => FlightPlan.createLeg(p);
const ft = (f: number): number => f * 0.3048;
function runway(lat: number, lon: number, dir: number, desig: string, len = 2500): unknown {
  return { latitude: lat, longitude: lon, elevation: 250, direction: dir, designation: desig, length: len, width: 45, surface: 0, lighting: 0,
    designatorCharPrimary: 0, designatorCharSecondary: 0,
    primaryILSFrequency: { freqMHz: 0 }, secondaryILSFrequency: { freqMHz: 0 }, primaryBlastpadLength: 0, primaryElevation: 250, primaryOverrunLength: 0,
    primaryThresholdLength: 0, secondaryBlastpadLength: 0, secondaryElevation: 250, secondaryOverrunLength: 0, secondaryThresholdLength: 0,
    primaryClosed: false, secondaryClosed: false };
}
const apBase = (ident: string, lat: number, lon: number, elevM: number): Record<string, unknown> => ({
  ...base(V('A', ident, ''), lat, lon, ident), loadedDataFlags: 0xff, airportPrivateType: 0, fuel1: '', fuel2: '', bestApproach: '', radarCoverage: 0,
  airspaceType: 0, airportClass: 1, towered: true, frequencies: [], holdingPatterns: [], magvar: 0, transitionAlt: 18000, transitionLevel: 18000,
  iata: '', altitude: elevM,
});
export const KAAA = add({
  ...apBase('KAAA', 45.00, -93.00, 76),
  runways: [runway(45.00, -93.00, 90, '9-27')],
  departures: [{
    name: 'ALPH1', rnpAr: false,
    runwayTransitions: [{ runwayNumber: 9, runwayDesignation: 0, legs: [
      leg({ type: LegType.CA, course: 90, altDesc: AltitudeRestrictionType.AtOrAbove, altitude1: ft(1500) }),
      leg({ type: LegType.DF, fixIcaoStruct: W.ALPHA.icaoStruct, altDesc: AltitudeRestrictionType.AtOrBelow, altitude1: ft(4000) })] }],
    commonLegs: [leg({ type: LegType.TF, fixIcaoStruct: W.ABC.icaoStruct })],
    enRouteTransitions: [{ name: 'BRAVO', legs: [leg({ type: LegType.TF, fixIcaoStruct: W.BRAVO.icaoStruct })] }],
  }],
  arrivals: [], approaches: [],
} as unknown as AirportFacility);
export const KBBB = add({
  ...apBase('KBBB', 46.00, -91.00, 300),
  runways: [runway(45.95, -91.00, 300, '30-12')],
  departures: [],
  arrivals: [{
    name: 'XYZ1', rnpAr: false,
    enRouteTransitions: [{ name: 'CHARL', legs: [leg({ type: LegType.IF, fixIcaoStruct: W.CHARL.icaoStruct }), leg({ type: LegType.TF, fixIcaoStruct: W.XYZ.icaoStruct })] }],
    commonLegs: [leg({ type: LegType.IF, fixIcaoStruct: W.XYZ.icaoStruct }), leg({ type: LegType.TF, fixIcaoStruct: W.DELTA.icaoStruct, altDesc: AltitudeRestrictionType.At, altitude1: ft(6000) })],
    runwayTransitions: [],
  }],
  approaches: [{
    name: 'ILS 30', runway: '30', icaos: [], approachType: 4, approachSuffix: '', runwayDesignator: 0, runwayNumber: 30, rnavTypeFlags: 0, rnpAr: false, missedApproachRnpAr: false,
    transitions: [{ name: 'DELTA', legs: [leg({ type: LegType.IF, fixIcaoStruct: W.DELTA.icaoStruct }), leg({ type: LegType.TF, fixIcaoStruct: W.FAFPT.icaoStruct, altDesc: AltitudeRestrictionType.AtOrAbove, altitude1: ft(3000) })] }],
    finalLegs: [leg({ type: LegType.IF, fixIcaoStruct: W.FAFPT.icaoStruct, fixTypeFlags: 8, altDesc: AltitudeRestrictionType.AtOrAbove, altitude1: ft(3000) }),
      leg({ type: LegType.TF, fixIcaoStruct: V('R', 'RW30', '', 'KBBB'), altDesc: AltitudeRestrictionType.At, altitude1: ft(1035) })],
    missedLegs: [leg({ type: LegType.CA, course: 300, altDesc: AltitudeRestrictionType.AtOrAbove, altitude1: ft(3000) }),
      leg({ type: LegType.DF, fixIcaoStruct: W.XYZ.icaoStruct, turnDirection: LegTurnDirection.Right }),
      leg({ type: LegType.HM, fixIcaoStruct: W.XYZ.icaoStruct, course: 300, distance: 1, distanceMinutes: true, turnDirection: LegTurnDirection.Right })],
  }],
} as unknown as AirportFacility);
export const KRFT = add({
  ...apBase('KRFT', 40.20, -100.10, 600),
  runways: [runway(40.20, -100.10, 300, '30-12')],
  departures: [],
  arrivals: [{
    name: 'RFS1', rnpAr: true, enRouteTransitions: [], runwayTransitions: [],
    commonLegs: [leg({ type: LegType.IF, fixIcaoStruct: W.RFIAF.icaoStruct }), leg({ type: LegType.TF, fixIcaoStruct: W.RFA.icaoStruct }),
      leg({ type: LegType.RF, fixIcaoStruct: W.RFB.icaoStruct, arcCenterFixIcaoStruct: W.RFC1.icaoStruct, turnDirection: LegTurnDirection.Left }),
      leg({ type: LegType.RF, fixIcaoStruct: W.RFC.icaoStruct, arcCenterFixIcaoStruct: W.RFC2.icaoStruct, turnDirection: LegTurnDirection.Left }),
      leg({ type: LegType.TF, fixIcaoStruct: W.RFD.icaoStruct })],
  }],
  approaches: [],
} as unknown as AirportFacility);
// airway routes on each fix (as the sim's intersection records)
J1.forEach((f, i) => {
  (f as unknown as { routes: unknown[] }).routes.push({ name: 'J1', type: 2, prevIcaoStruct: i > 0 ? J1[i - 1].icaoStruct : ICAO.emptyValue(),
    prevIcao: '', prevMinAlt: 0, nextIcaoStruct: i < J1.length - 1 ? J1[i + 1].icaoStruct : ICAO.emptyValue(), nextIcao: '', nextMinAlt: 0 });
});
for (const ap of [KAAA, KBBB, KRFT]) {
  for (const r of RunwayUtils.getOneWayRunwaysFromAirport(ap)) { add(RunwayUtils.createRunwayFacility(ap, r)); }
}

/** facility client for the flight path calculator */
export const client = {
  async getFacilities(icaos: readonly IcaoValue[]): Promise<(Facility | null)[]> { return icaos.map(i => FACS.get(ICAO.getUid(i)) || null); },
  async getFacility(_t: FacilityType, i: IcaoValue): Promise<Facility | null> { return FACS.get(ICAO.getUid(i)) || null; },
  async tryGetFacility(_t: FacilityType, i: IcaoValue): Promise<Facility | null> { return FACS.get(ICAO.getUid(i)) || null; },
};
export class FixtureNav implements NavData {
  public readonly client = client;
  public async search(ident: string): Promise<Facility[]> { return [...FACS.values()].filter(f => f.icaoStruct.ident === ident && f.icaoStruct.type !== 'R'); }
  public async airport(ident: string): Promise<AirportFacility | null> { return (FACS.get(ICAO.getUid(V('A', ident, ''))) as AirportFacility) || null; }
  public async facility(icao: IcaoValue): Promise<Facility | null> { return FACS.get(ICAO.getUid(icao)) || null; }
  public async nearestVors(lat: number, lon: number, nm: number, max: number): Promise<VorLike[]> {
    const d = (a: { lat: number; lon: number }): number => { const r = Math.PI / 180, x = Math.sin((a.lat - lat) * r / 2) ** 2 + Math.cos(lat * r) * Math.cos(a.lat * r) * Math.sin((a.lon - lon) * r / 2) ** 2; return 2 * Math.asin(Math.sqrt(x)) * 3440.065; };
    const v = [...FACS.values()].filter(f => f.icaoStruct.type === 'V').map(f => ({ ident: f.icaoStruct.ident, mhz: (f as unknown as { freqMHz: number }).freqMHz, lat: f.lat, lon: f.lon,
      elevFt: 0, cls: 'L' as const, vor: true, dme: true, icao: f.icaoStruct }));
    return v.filter(x => d(x) <= nm).sort((a, b) => d(a) - d(b)).slice(0, max);
  }
  public async airwayLeg(awy: string, from: Facility, toIdent: string): Promise<Facility[] | null | 'end'> {
    if (awy !== 'J1') { return null; }
    return sliceAirway(J1, from, toIdent);
  }
}
