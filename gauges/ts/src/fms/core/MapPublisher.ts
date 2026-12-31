// DO328JET FMS - display model of the active flight plan for the MFD MAP / PLAN formats (FMS build 2, 2026-10-08).
// Each leg's computed path (msfs-sdk flight path calculator, base vectors = the leg's own path without the fly-by turn transitions,
// as the Primus MFD draws the plan with sharp corners - TMJ 31 Figs. 56 / 57) is sampled to lat / lon points: arcs every ~1.5 deg of
// turn (at least 2 NM), great circles every 25 NM.  Legs from the FROM waypoint on (sequenced legs are not drawn), the missed approach
// always (flagged).  See shared/MapBus.ts for the transport.
import { AltitudeRestrictionType, BitFlags, FlightPathUtils, GeoCircle, GeoPoint, LegDefinition, LegDefinitionFlags, LegType, UnitType } from '@microsoft/msfs-sdk';
import { DispLeg, DispPlan, LF } from '../../shared/MapBus';
import { FT, Fms } from './Fms';

const circle = new GeoCircle(new Float64Array(3), 0);
const gp = new GeoPoint(0, 0);
const NM_RAD = UnitType.NMILE.convertTo(1, UnitType.GA_RADIAN);
const r5 = (v: number): number => Math.round(v * 1e5) / 1e5;

/** sample one leg's base flight path vectors */
export function samplePath(l: LegDefinition): number[] {
  const c = l.calculated, out: number[] = [];
  if (!c || !c.flightPath || c.flightPath.length === 0) { return out; }
  for (const v of c.flightPath) {
    if (!isFinite(v.startLat) || !isFinite(v.endLat)) { continue; }
    if (out.length === 0 || Math.abs(out[out.length - 2] - v.startLat) > 1e-5 || Math.abs(out[out.length - 1] - v.startLon) > 1e-5) {
      out.push(r5(v.startLat), r5(v.startLon));
    }
    const distNm = v.distance / 1852;
    try {
      FlightPathUtils.setGeoCircleFromVector(v, circle);
      const great = circle.isGreatCircle();
      // arcs: ~1.5 deg of turn per step, at least 0.3 NM (the SDK stores a turn circle as radius r or pi - r great-arc radians,
      // depending on the turn direction); great circles: 25 NM steps
      const rad = Math.min(v.radius, Math.PI - v.radius);
      const step = great ? 25 : Math.max(0.3, Math.min(2, (rad / NM_RAD) * 1.5 * Math.PI / 180));
      const n = Math.min(200, Math.floor(distNm / step));
      for (let k = 1; k < n; k++) {
        circle.offsetDistanceAlong({ lat: v.startLat, lon: v.startLon }, k * step * NM_RAD, gp, 1e-3);
        out.push(r5(gp.lat), r5(gp.lon));
      }
    } catch (e) { /* not on the circle (numerical): straight segment */ }
    out.push(r5(v.endLat), r5(v.endLon));
  }
  return out;
}

const HOLDS = [LegType.HA, LegType.HF, LegType.HM];

/** the display model of the active plan (rows from the FROM leg; with the missed approach) */
export function buildDispPlan(fms: Fms, seq: number): DispPlan {
  const p = fms.plan, act = p.activeLateralLeg, legs: DispLeg[] = [];
  let actIdx = -1;
  if (p.length > 0) {
    for (let i = Math.max(0, act - 1); i < p.length; i++) {
      const l = p.getLeg(i), c = l.calculated, disc = Fms.isDisc(l);
      let f = 0;
      if (BitFlags.isAll(l.flags, LegDefinitionFlags.MissedApproach)) { f |= LF.MISSED; }
      if (disc) { f |= LF.DISC; }
      const fx = l.leg.fixIcaoStruct;
      if (fx && fx.type === 'R') { f |= LF.RWY; }
      if (fx && fx.type === 'A') { f |= LF.APT; }
      if (HOLDS.indexOf(l.leg.type) >= 0) { f |= LF.HOLD; }
      const name = l.name || '';
      if (!name || name === 'PPOS') { f |= LF.NOSYM; }
      const hsel = !!(l.userData && l.userData.hdgSel);                // v0.85c: the heading leg has no course / distance (fig 9-12)
      if (hsel) { f |= LF.HDGSEL | LF.NOSYM; }
      const vd = l.verticalData, useV = vd.altDesc !== AltitudeRestrictionType.Unused;
      const ad = useV ? vd.altDesc : l.leg.altDesc;
      const a1 = FT(useV ? vd.altitude1 : l.leg.altitude1), a2 = FT(useV ? vd.altitude2 : l.leg.altitude2);
      const lat = c && c.endLat !== undefined ? c.endLat : (l.leg.lat !== undefined ? l.leg.lat : NaN);
      const lon = c && c.endLon !== undefined ? c.endLon : (l.leg.lon !== undefined ? l.leg.lon : NaN);
      if (i === act) { actIdx = legs.length; }
      legs.push({
        id: name, gi: i, lat: isFinite(lat) ? r5(lat) : NaN, lon: isFinite(lon) ? r5(lon) : NaN, f,
        alt: ad ? Math.round(a1) : 0, alt2: ad === AltitudeRestrictionType.Between ? Math.round(a2) : 0, ad: ad || 0,
        d: c && !disc && !hsel ? Math.round(c.distanceWithTransitions / 1852 * 10) / 10 : 0, p: disc || hsel ? [] : samplePath(l),
        pa: fms.vnav && fms.perf.ok() && fms.vnav.pred.has(i) ? Math.round(fms.vnav.pred.get(i)!.alt) : 0,
      });
    }
  }
  const out: DispPlan = { seq, act: actIdx, legs, valid: fms.posInit && fms.hasPlan() };
  // FMS build 3: TOD / TOC on the route, lateral offset, alternate route
  const v = fms.vnav;
  if (v && fms.perf.ok()) {
    if (v.todS !== null && v.todS > 0) { const q = pointAlong(fms, v.todS); if (q) { out.tod = [r5(q[0]), r5(q[1]), Math.round(v.todS * 10) / 10, Math.round(v.todH)]; } }
    if (v.tocS !== null && v.tocS > 0) { const q = pointAlong(fms, v.tocS); if (q) { out.toc = [r5(q[0]), r5(q[1]), Math.round(v.tocS * 10) / 10, Math.round(v.crz())]; } }
  }
  if (fms.offset) {
    out.off = fms.offsetNm();
    const ca = fms.offset.cancelAt; out.offEnd = ca >= 0 ? legs.findIndex(x => x.gi === ca) : -1;
  }
  if (fms.altn.dest && fms.altRowsCache.length > 1) {
    const a: number[] = [];
    for (const r of fms.altRowsCache) { const c = r.leg.calculated; if (c && c.endLat !== undefined && c.endLon !== undefined) { a.push(r5(c.endLat), r5(c.endLon)); } }
    if (a.length >= 4) { out.alt = a; }
  }
  return out;
}

/** the point s NM along the active plan from the aircraft (on the legs' computed paths) */
export function pointAlong(fms: Fms, s: number): [number, number] | null {
  const p = fms.plan, act = p.activeLateralLeg;
  for (let i = act; i < p.length; i++) {
    const d = fms.distTo(i); if (d === null) { return null; }
    if (d >= s) {
      const back = d - s, pts = samplePath(p.getLeg(i));
      if (pts.length < 4) { const c = p.getLeg(i).calculated; return c && c.endLat !== undefined && c.endLon !== undefined ? [c.endLat, c.endLon] : null; }
      let acc = 0;
      for (let j = pts.length - 2; j >= 2; j -= 2) {
        const seg = gcLocal(pts[j - 2], pts[j - 1], pts[j], pts[j + 1]);
        if (acc + seg >= back) { const f = seg > 0 ? (back - acc) / seg : 0; return [pts[j] + (pts[j - 2] - pts[j]) * f, pts[j + 1] + (pts[j - 1] - pts[j + 1]) * f]; }
        acc += seg;
      }
      return [pts[0], pts[1]];
    }
  }
  return null;
}
function gcLocal(a: number, b: number, c: number, d: number): number {
  const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(x))) * 3440.065;
}
