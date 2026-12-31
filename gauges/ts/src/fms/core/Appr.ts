// DO328JET FMS - FMS approach / terminal / enroute mode (FMS build 3, 2026-10-09; the author: 'Autotune + RNAV approaches').
// FMZ-2000 POM 3-12 (APRCH annunciator), 6-77..6-82 (FMS approaches), 7-20 (LNAV dynamics); spec_G AP-1..AP-11, MI-7:
//   APRCH (white, CDU cap) lights when the FMS is the coupled navigation source, a NON-PRECISION approach from the data base is
//   active (GPS / RNAV / VOR / VOR-DME / NDB / NDB-DME ...; never ILS / LOC / LDA / SDF / BC - 'the FMS is not authorized to be coupled
//   during localizer approaches'), the aircraft is within 2 NM of the FAF or past it, DGRAD is off and the sensors are approved (v1.34:
//   PosSensors.approvedFor - GPS unless deselected on POS SENSORS).  It stays lit for the rest of the approach (6-77) until MISSED APPR
//   (-> terminal) or landing.
//   328JET (Autoflight / TMJ AFCS): APP arms ILS / VOR only - an FMS approach is flown in NAV (LNAV) + VNAV VPTH (or VS / ALT) down
//   to the altitude preselector set to the MDA.  The PFD has no APRCH legend; the change shows as the CDI sensitivity.
//   INFERRED (TSO-C129 convention, no 328JET figure): CDI full scale 5.0 NM enroute, 1.0 NM terminal (30 NM of the origin after
//   take-off or of the destination, and after MISSED APPR), approach 1.0 -> 0.3 NM over the last 2 NM to the FAF, then 0.3; 5 -> 1
//   over 60 s.  LNAV roll rate 3 deg/s, 5.5 deg/s in approach (POM 7-20); bank 30 deg in holds, procedure turns and arcs.
import { BitFlags, LegDefinitionFlags, LegType } from '@microsoft/msfs-sdk';
import { Fms, SEG, gcNm } from './Fms';

/** msfs-sdk ApproachType: 1 GPS 2 VOR 3 NDB 4 ILS 5 LOC 6 SDF 7 LDA 8 VORDME 9 NDBDME 10 RNAV 11 BACKCOURSE */
const PRECISION_LIKE = [4, 5, 6, 7, 11];

export class ApprMode {
  public state: 'ENR' | 'TERM' | 'APPR' = 'ENR';
  /** v1.34: the approach phase by geometry alone (FMS coupled, non-precision approach, 2 NM to the FAF ... MAP) - before the sensor check;
   *  PosSensors.update lights DGRAD from it when the sensors are not approved (POM 3-10..3-13, Table 3-4) */
  public geom = false;
  public fsd = 5;
  public rollRate = 3;
  public maxBank = 25;
  private lastT = 0;

  constructor(private readonly fms: Fms) { }

  /** the active plan's approach is a non-precision data base approach */
  public npa(): boolean {
    const f = this.fms; if (!f.arr || f.arr.appr < 0 || !f.dest) { return false; }
    const ap = f.dest as unknown as { approaches?: { approachType: number }[] };
    const a = ap.approaches && ap.approaches[f.arr.appr];
    return !!a && PRECISION_LIKE.indexOf(a.approachType) < 0;
  }
  /** v1.34: msfs-sdk ApproachType of the active plan's approach (-1 none) */
  public apprType(): number {
    const f = this.fms; if (!f.arr || f.arr.appr < 0 || !f.dest) { return -1; }
    const ap = f.dest as unknown as { approaches?: { approachType: number }[] };
    const a = ap.approaches && ap.approaches[f.arr.appr];
    return a ? a.approachType : -1;
  }
  public fafIndex(): number {
    const p = this.fms.plan, s = p.getSegment(SEG.APPR);
    for (let i = s.offset; i < s.offset + s.legs.length; i++) {
      const l = p.getLeg(i); if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { break; }
      if (BitFlags.isAll(l.leg.fixTypeFlags, 8)) { return i; }
    }
    return -1;
  }
  public update(now: number, fmsSrc: boolean): void {
    const f = this.fms, p = f.plan, act = p.activeLateralLeg, dt = this.lastT ? Math.min(1, (now - this.lastT) / 1000) : 0; this.lastT = now;
    if (f.host.onGround() && !f.airborne()) { this.state = 'ENR'; }
    const pos = f.host.pos();
    const near = (a: { lat: number; lon: number } | null): boolean => !!a && isFinite(pos.lat) && gcNm(pos.lat, pos.lon, a.lat, a.lon) < 30;
    const term = near(f.dest) || (f.airborne() && near(f.origin)) || f.missedActive;
    let appr = false, dFaf = 99;
    if (fmsSrc && this.npa() && !f.missedActive && f.airborne()) {
      const faf = this.fafIndex();
      if (faf >= 0) {
        if (act === faf) { const d = f.distToActive(); dFaf = d === null ? 99 : d; appr = dFaf <= 2; }
        else if (act > faf) { appr = true; dFaf = 0; }
      }
    }
    // v1.34: APRCH also needs the sensors approved for the approach and DGRAD off (POM 3-12, Table 3-4) - GPS in normal operation
    this.geom = appr;
    if (appr && !f.sensors.approvedFor(this.apprType())) { appr = false; dFaf = 99; }
    this.state = appr ? 'APPR' : term ? 'TERM' : 'ENR';
    const want = appr ? 0.3 + 0.7 * Math.min(1, Math.max(0, dFaf / 2)) : term ? 1 : 5;
    if (want < this.fsd) { this.fsd = dt > 0 && this.fsd > 1 && want >= 1 ? Math.max(want, this.fsd - 4 / 60 * dt) : want; }
    else { this.fsd = want; }
    this.rollRate = appr ? 5.5 : 3;
    const l = p.tryGetLeg(act);
    const bank30 = !!l && (Fms.isHoldLeg(l) || l.leg.type === LegType.PI || l.leg.type === LegType.AF || l.leg.type === LegType.RF);
    this.maxBank = bank30 ? 30 : 25;
  }
}
