// DO328JET FMS - POS SENSORS and its sub-pages (v1.34, 2026-10-26).  FMZ-2000 POM A28-1146-133 p. 6-82..6-101, figs 6-113..6-136.
// Logic in core/PosSensors.ts (navigation mode, deselection, NOTAMs, U / T flags).  328JET sensors here: GPS 1 + NAV / DME 1 and 2 (no
// IRS - AHRS aircraft), so POS SENSORS is one page (the POM's 1/2 IRS + 2/2 GPS example has both groups).
//   POS SENSORS 1/1 (figs 6-113 / 6-114, NAV INDEX 1/2 4L, POSITION INIT 4L): 1L FMS POS (dashes until POSITION INIT), 1R UPDATE> ->
//     FMS UPDATE, 2L GPS 1 position with 'U' when in use (6-100) and DESEL after *DELETE* (Procedure 6-13, *DELETE* again reselects),
//     2R STATUS> -> GPS 1 STATUS (or UPDATE> while choosing the update sensor, fig 6-123), 4L VOR/DME, 4R POS INIT.
//   FMS UPDATE 1/1 (figs 6-115..6-124, Procedures 6-10 / 6-11): FMS POSITION, UPDATE SOURCE <MANUAL (freezes the FMS position; 2L REF
//     WPT entry: identifier - pilot waypoint first - or lat/lon; MILES FR FMS POS = the reference relative to the freeze position N/S,
//     E/W, TOTAL) / SENSOR> (POS SENSORS with UPDATE> prompts; the sensor position at the freeze time as REF SENSOR); 4L CLEAR, 4R ENTER
//     -> back to FMS UPDATE with the current FMS position.  NOT MODELLED: the correction itself - the FMS position here is the sim's GPS
//     position and GPS / radio updating supersedes a manual correction at once (6-82: 'the FMS position is equal to the GPS position').
//     NO PRESENT POSITION before POSITION INIT ('If the FMS position is invalid, this feature cannot be used').
//   GPS 1 STATUS 1/2 (fig 6-129): GPS POSITION, GRD SPD=, N/S and E/W ground speed components, GPS ALT (MSL - the geoid height is not
//     modelled, INFERRED), MILES FR FMS POS; 4L POS SENSORS, 4R PRED RAIM.  2/2 (fig 6-131): RAIM / FOM / HDOP / VDOP / UTC / DATE / MODE /
//     SATELLITES TRACKED - the sim has no satellite model: nominal values RAIM 0.10 NM, FOM 0.05 NM, HDOP 1, VDOP 2, NAVIGATION, 8
//     satellites (INFERRED); UTC / DATE from the sim clock (as NAV IDENT).
//   PREDICTIVE RAIM 1/1 (fig 6-132): FROM GPS 1, <DEST (destination, ETA, RAIM), PILOT SEL> (2R identifier, 3R time hhmm), 4L POS
//     SENSORS, 4R RETURN (GPS STATUS).  DESTINATION RAIM / PILOT SELECT RAIM 1/1 (figs 6-133 / 6-134): RAIM at the time and at -15 / -10 /
//     -5 / +5 / +10 / +15 min.  Every prediction is YES (no constellation model - INFERRED).  ETA: the active plan's destination at the
//     present ground speed (airborne) or 300 kt (ground, as the FPL pages), refreshed when it moves by more than 10 min (6-97).
//   VOR/DME 1 1/2, VOR/DME 2 2/2 (fig 6-135): the NAV receiver's station (ident, frequency, bearing TO it = radial + 180, DME distance -
//     the sim's radio) and the receiver's two FMS-tuned scanning DME channels (distance from the FMS position - INFERRED, PosSensors.ts);
//     U / T flags; *DELETE* on a left key DESELects the whole receiver (DESEL above all three stations, Procedure 6-14); 4L POS SENSORS,
//     4R NOTAM.
//   NOTAM NAVAIDS 1/1 (fig 6-136, Procedure 6-12): PERMANENT 1L-3L / TEMPORARY 1R-3R, VOR identifier 1-3 characters (sec. 10) with its
//     ICAO region code small (the figure's 'USA' - INFERRED), replace without delete, *DELETE* removes; 4L VOR/DME.  The 4R DATA BASE
//     WPT prompt is not shown (no DATA BASE page in this FMS).
// Colours: positions / navaid data green (lateral), GPS altitude cyan, labels white; sensor data small where the figures draw it so.
import { FacilityType } from '@microsoft/msfs-sdk';
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { MSG, fmtLat, fmtLon, fmtZulu, isIdent, parseLatLon, parseUtc } from '../../core/Format';
import { gcNm } from '../../core/Fms';
import { facType } from '../../core/NavData';
import { L_ARROW, PLAN_KT, R_ARROW, prompt, resolveIdent } from './Common';
import { SimData } from './Prog';

export interface PosLinks { posInit(): Page; posEnv(): { sim: SimData; dateMs(): number } }
type LL = { lat: number; lon: number };
const G = 'g' as const;
const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const NO_POS = '---°--.- ----°--.-';
export const ll = (p: LL): string => `${fmtLat(p.lat)} ${fmtLon(p.lon)}`;
const ok = (p: LL | null): p is LL => !!p && isFinite(p.lat) && isFinite(p.lon);

/** MILES FR FMS POS: where `s` lies from the FMS position `f` - N/S, E/W components and the total (NM); a zero component keeps the
 *  hemisphere letter (fig 6-127 'N0.0 W0.0') */
export function miles(f: LL, s: LL): { ns: string; ew: string; tot: string } {
  const dn = (s.lat - f.lat) * 60, de = ((((s.lon - f.lon) % 360) + 540) % 360 - 180) * 60 * Math.cos(f.lat * Math.PI / 180);
  const v = (x: number): string => (Math.abs(x) < 99.95 ? Math.abs(x).toFixed(1) : String(Math.round(Math.abs(x))));
  const ns = Math.abs(dn) < 0.05 ? (f.lat >= 0 ? 'N' : 'S') : dn > 0 ? 'N' : 'S', ew = Math.abs(de) < 0.05 ? (f.lon >= 0 ? 'E' : 'W') : de > 0 ? 'E' : 'W';
  return { ns: ns + v(dn), ew: ew + v(de), tot: v(gcNm(f.lat, f.lon, s.lat, s.lon)) };
}
function milesLine(g: Grid, line: number, d: { ns: string; ew: string; tot: string } | null): void {
  if (d) { g.put(line, 2, d.ns, { big: true, col: G }); g.put(line, 8, d.ew, { big: true, col: G }); }
  g.put(line, 14, 'TOTAL', { big: true });
  if (d) { g.putR(line, d.tot, { big: true, col: G }, 23); }
}

// ------------------------------------------------------------------------------------------------------------------- POS SENSORS
export class PosSensorsPage implements Page {
  public readonly id = 'POSSENS';
  /** upd: choosing the sensor for FMS UPDATE (fig 6-123) */
  constructor(private readonly links: PosLinks, private readonly upd = false) { }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, s = f.sensors, p = f.host.pos();
    g.title('POS SENSORS', '1/1');
    g.put(2, 2, 'FMS POS'); prompt(g, 2, 'R', 'UPDATE');
    if (f.posInit && ok(p)) { g.put(3, 4, ll(p), { big: true, col: G }); } else { g.put(3, 4, NO_POS); }
    g.put(4, 2, 'GPS 1'); if (s.gpsDesel) { g.put(4, 8, 'DESEL'); }
    prompt(g, 4, 'R', this.upd ? 'UPDATE' : 'STATUS');
    if (s.gpsValid() && ok(p)) { if (s.mode === 'GPS') { g.put(5, 3, 'U', { col: G }); } g.put(5, 4, ll(p), { big: true, col: G }); }
    else { g.put(5, 4, NO_POS); }
    prompt(g, 8, 'L', 'VOR/DME'); prompt(g, 8, 'R', 'POS INIT');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const f = c.fms, s = f.sensors, e = c.entry();
    if (side === 'R' && n === 1) { c.show(new FmsUpdatePage(this.links)); return; }
    if (side === 'R' && n === 2) {
      if (!this.upd) { c.show(new GpsStatusPage(this.links, 1)); return; }
      const p = f.host.pos(); if (!f.posInit || !ok(p)) { c.msg(MSG.NO_PPOS); return; }
      c.show(FmsUpdatePage.fromSensor(this.links, 'GPS 1', p, p)); return;
    }
    if (n === 4) { c.show(side === 'L' ? new VorDmePage(this.links, 1) : this.links.posInit()); return; }
    if (!e) { return; }
    if (side === 'L' && n === 2 && e === 'DELETE') { s.gpsDesel = !s.gpsDesel; c.consume(); return; }   // Procedure 6-13 (toggles)
    c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT);
  }
}

// ------------------------------------------------------------------------------------------------------------------- FMS UPDATE
export class FmsUpdatePage implements Page {
  public readonly id = 'FMSUPD';
  private src: 'BASE' | 'MANUAL' | 'SENSOR' = 'BASE';
  private freeze: LL | null = null;
  private ref: { ident: string; lat: number; lon: number } | null = null;
  constructor(private readonly links: PosLinks) { }
  public static fromSensor(links: PosLinks, name: string, fmsPos: LL, sensorPos: LL): FmsUpdatePage {
    const p = new FmsUpdatePage(links);
    p.src = 'SENSOR'; p.freeze = { lat: fmsPos.lat, lon: fmsPos.lon }; p.ref = { ident: name, lat: sensorPos.lat, lon: sensorPos.lon };
    return p;
  }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, p = f.host.pos();
    g.title('FMS UPDATE', '1/1');
    if (this.src === 'BASE') {
      g.put(2, 3, 'FMS POSITION');
      if (f.posInit && ok(p)) { g.put(3, 1, ll(p), { big: true, col: G }); } else { g.put(3, 1, NO_POS); }
      g.put(4, 7, 'UPDATE SOURCE');
      g.put(5, 1, L_ARROW + 'MANUAL', { big: true }); g.putR(5, 'SENSOR' + R_ARROW, { big: true });
      prompt(g, 8, 'L', 'POS SENSORS');
      return;
    }
    g.put(2, 3, 'FREEZE POSITION');
    if (this.freeze) { g.put(3, 1, ll(this.freeze), { big: true, col: G }); }
    if (this.ref) {
      g.put(4, 2, `${this.ref.ident} ${this.src === 'SENSOR' ? 'REF SENSOR' : 'REF WPT'}`);
      g.put(5, 1, ll(this.ref), { big: true, col: G });
    } else { g.put(4, 1, '----- REF WPT OR'); g.put(5, 1, NO_POS); }
    g.put(6, 6, 'MILES FR FMS POS');
    milesLine(g, 7, this.ref && this.freeze ? miles(this.freeze, this.ref) : null);
    prompt(g, 8, 'L', 'CLEAR');
    if (this.ref) { prompt(g, 8, 'R', 'ENTER'); }
  }
  private base(): void { this.src = 'BASE'; this.freeze = null; this.ref = null; }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const f = c.fms, e = c.entry(), p = f.host.pos();
    if (this.src === 'BASE') {
      if (n === 4 && side === 'L') { c.show(new PosSensorsPage(this.links)); return; }
      if (n === 2) {
        if (e) { c.msg(MSG.NO_INPUT); return; }
        if (!f.posInit || !ok(p)) { c.msg(MSG.NO_PPOS); return; }
        if (side === 'L') { this.src = 'MANUAL'; this.freeze = { lat: p.lat, lon: p.lon }; this.ref = null; }   // the FMS position frozen now
        else { c.show(new PosSensorsPage(this.links, true)); }
        return;
      }
      if (e) { c.msg(MSG.NO_INPUT); }
      return;
    }
    if (n === 4) {
      if (side === 'L' || this.ref) { this.base(); }       // CLEAR, or ENTER (the correction: see the header - not modelled)
      return;
    }
    if (this.src === 'MANUAL' && side === 'L' && n === 2 && e) {
      if (e === 'DELETE') { if (!this.ref) { c.msg(MSG.INVALID_DELETE); return; } this.ref = null; c.consume(); return; }
      const q = parseLatLon(e);
      if (q && q.alt === undefined) { this.ref = { ident: '', lat: q.lat, lon: q.lon }; c.consume(); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      const pw = f.custom ? f.custom.wpt(e) : null;
      if (pw) { this.ref = { ident: e, lat: pw.lat, lon: pw.lon }; c.consume(); return; }
      await resolveIdent(c, e, (fac) => { this.ref = { ident: fac.icaoStruct.ident, lat: fac.lat, lon: fac.lon }; c.consume(); });
      return;
    }
    if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); }
  }
}

// ------------------------------------------------------------------------------------------------------------------- GPS STATUS
export const GPS_NOMINAL = { raim: 0.10, fom: 0.05, hdop: 1, vdop: 2, mode: 'NAVIGATION', sats: 8 };
export class GpsStatusPage implements Page {
  public readonly id = 'GPSSTAT';
  constructor(private readonly links: PosLinks, private pg = 1) { }
  public next(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public prev(): void { this.pg = this.pg === 1 ? 2 : 1; }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, h = f.host, p = h.pos(), env = this.links.posEnv();
    g.title('GPS 1 STATUS', `${this.pg}/2`);
    if (this.pg === 1) {
      g.put(2, 7, 'GPS POSITION');
      if (ok(p)) { g.put(3, 4, ll(p), { big: true, col: G }); } else { g.put(3, 4, NO_POS); }
      const gs = Math.max(0, h.gs()), a = h.trkTrue() * Math.PI / 180, vn = Math.round(gs * Math.cos(a)), ve = Math.round(gs * Math.sin(a));
      g.put(4, 2, `GRD SPD=${Math.round(gs)}`); g.put(4, 17, 'GPS ALT');
      let x = 1;
      for (const [t, v] of [[vn >= 0 ? 'N' : 'S', vn], [ve >= 0 ? 'E' : 'W', ve]] as [string, number][]) {
        const s = t + Math.abs(v); g.put(5, x, s, { big: true, col: G }); g.put(5, x + s.length, 'KT', { col: G }); x += s.length + 3;
      }
      const alt = env.sim.gpsAltFt ? env.sim.gpsAltFt() : h.altFt();
      g.putR(5, String(Math.round(alt)), { big: true, col: 'c' }, 23);
      g.put(6, 5, 'MILES FR FMS POS');
      milesLine(g, 7, ok(p) ? miles(p, p) : null);                      // the FMS position is the GPS position (6-82)
    } else {
      const d = new Date(env.dateMs()), N = GPS_NOMINAL;
      const kv = (L: number, col: number, k: string, v: string): void => { g.put(L, col, k); g.put(L, col + k.length, v, { col: G }); };
      kv(2, 3, 'RAIM=', `${N.raim.toFixed(2)}NM`); kv(3, 3, 'FOM =', `${N.fom.toFixed(2)}NM`);
      kv(4, 3, 'HDOP=', String(N.hdop)); kv(4, 15, 'UTC ', fmtZulu(h.utcSec()).substring(0, 4));
      kv(5, 3, 'VDOP=', String(N.vdop));
      kv(5, 12, 'DATE ', `${String(d.getUTCDate()).padStart(2, '0')}${MON[d.getUTCMonth()]}${String(d.getUTCFullYear() % 100).padStart(2, '0')}`);
      kv(6, 3, 'MODE=', N.mode); kv(7, 3, 'SATELLITES TRACKED = ', String(N.sats));
    }
    prompt(g, 8, 'L', 'POS SENSORS'); prompt(g, 8, 'R', 'PRED RAIM');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? new PosSensorsPage(this.links) : new PredRaimPage(this.links, this)); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

// ------------------------------------------------------------------------------------------------------------------- RAIM
interface RaimSel { ident: string; time: number | null; eta: number | null }
function raim(c: Cdu): RaimSel {
  let s = c.ext.raim as RaimSel | undefined;
  if (!s) { s = { ident: '', time: null, eta: null }; c.ext.raim = s; }
  // destination ETA from the active flight plan, refreshed when it moves by more than 10 min (6-97)
  const f = c.fms, d = f.dest ? f.destDist() : null;
  if (d === null) { s.eta = null; } else {
    const gs = f.airborne() ? Math.max(f.host.gs(), 60) : PLAN_KT, eta = (f.host.utcSec() + d / gs * 3600) % 86400;
    if (s.eta === null || Math.abs(((eta - s.eta + 129600) % 86400) - 43200) > 600) { s.eta = eta; }
  }
  return s;
}
/** predicted RAIM at a time (INFERRED: the sim has no GPS constellation, the prediction is always within approach criteria) */
const predict = (t: number): 'YES' | 'NO' => { void t; return 'YES'; };

export class PredRaimPage implements Page {
  public readonly id = 'PREDRAIM';
  constructor(private readonly links: PosLinks, private readonly back: Page) { }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, s = raim(c);
    g.title('PREDICTIVE RAIM', '1/1');
    g.put(2, 7, 'FROM GPS 1');
    if (f.dest) { prompt(g, 3, 'L', 'DEST'); }
    prompt(g, 3, 'R', 'PILOT SEL');
    if (f.dest) { g.put(4, 2, f.dest.icaoStruct.ident, { col: G }); }
    g.putR(4, s.ident || '-----', s.ident ? { col: G } : {}, 23);
    g.put(5, 2, s.eta !== null ? fmtZulu(s.eta) : '----Z', s.eta !== null ? { col: G } : {}); g.put(5, 9, '<-TIME->');
    g.putR(5, s.time !== null ? fmtZulu(s.time) : '----Z', s.time !== null ? { col: G } : {}, 23);
    g.put(6, 2, s.eta !== null ? predict(s.eta) : '---', s.eta !== null ? { col: G } : {}); g.put(6, 9, '<-RAIM->');
    g.putR(6, s.ident && s.time !== null ? predict(s.time) : '---', s.ident && s.time !== null ? { col: G } : {}, 23);
    prompt(g, 8, 'L', 'POS SENSORS'); prompt(g, 8, 'R', 'RETURN');
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const f = c.fms, s = raim(c), e = c.entry();
    if (n === 4) { c.show(side === 'L' ? new PosSensorsPage(this.links) : this.back); return; }
    if (n === 1 && !e) {
      if (side === 'L' && f.dest) { c.show(new RaimTablePage(this.links, 'DEST', this)); }
      if (side === 'R') { c.show(new RaimTablePage(this.links, 'PILOT', this)); }
      return;
    }
    if (side === 'R' && n === 2 && e) {                                  // pilot selected identifier
      if (e === 'DELETE') { if (!s.ident) { c.msg(MSG.INVALID_DELETE); return; } s.ident = ''; c.consume(); return; }
      if (!isIdent(e)) { c.msg(MSG.INVALID_ENTRY); return; }
      if (!(f.custom && f.custom.wpt(e)) && !(await f.nav.search(e)).length) { c.msg(MSG.NOT_IN_DB); return; }
      s.ident = e; c.consume(); return;
    }
    if (side === 'R' && n === 3 && e) {                                  // pilot entered time (UTC hhmm, sec. 10)
      if (e === 'DELETE') { if (s.time === null) { c.msg(MSG.INVALID_DELETE); return; } s.time = null; c.consume(); return; }
      const t = parseUtc(e); if (t === null) { c.msg(MSG.INVALID_ENTRY); return; }
      s.time = t; c.consume(); return;
    }
    if (e) { c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT); }
  }
}
export class RaimTablePage implements Page {
  public readonly id: string;
  constructor(private readonly links: PosLinks, private readonly kind: 'DEST' | 'PILOT', private readonly back: Page) { this.id = kind === 'DEST' ? 'DESTRAIM' : 'PILOTRAIM'; }
  public render(g: Grid, c: Cdu): void {
    const s = raim(c), dest = this.kind === 'DEST', f = c.fms;
    const place = dest ? (f.dest ? f.dest.icaoStruct.ident : '') : s.ident, t = dest ? s.eta : s.time;
    g.title(dest ? 'DESTINATION RAIM' : 'PILOT SELECT RAIM', '1/1');
    g.put(2, 3, 'PLACE'); g.putR(2, 'RAIM@TIME', {}, 23);
    if (place) { g.put(3, 2, place, { big: !dest, col: G }); } else { g.put(3, 2, '-----'); }
    if (place && t !== null) { const z = fmtZulu(t); g.putR(3, z, { big: !dest, col: G }, 23); g.putR(3, predict(t), { col: G }, 23 - z.length - 1); }
    else { g.putR(3, '---  ----Z', {}, 23); }
    g.put(4, 4, 'RAIM@TIME'); g.put(4, 15, 'RAIM@TIME');
    const at = (L: number, col: number, dm: number): void => {
      if (!place || t === null) { g.put(L, col, '---  ----Z'); return; }
      const x = (t + dm * 60 + 86400) % 86400; g.put(L, col, predict(x).padEnd(4) + fmtZulu(x), { col: G });
    };
    [-15, -10, -5].forEach((m, k) => at(5 + k, 4, m)); [5, 10, 15].forEach((m, k) => at(5 + k, 15, m));
    prompt(g, 8, 'L', 'POS SENSORS'); prompt(g, 8, 'R', 'PRED RAIM');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    if (n === 4) { c.show(side === 'L' ? new PosSensorsPage(this.links) : this.back); return; }
    if (c.entry()) { c.msg(MSG.NO_INPUT); }
  }
}

// ------------------------------------------------------------------------------------------------------------------- VOR/DME
export class VorDmePage implements Page {
  public readonly id = 'VORDME';
  constructor(private readonly links: PosLinks, private n: 1 | 2) { }
  public next(): void { this.n = this.n === 1 ? 2 : 1; }
  public prev(): void { this.n = this.n === 1 ? 2 : 1; }
  public render(g: Grid, c: Cdu): void {
    const f = c.fms, s = f.sensors, n = this.n, sim = this.links.posEnv().sim, r = sim.rx ? sim.rx(n) : null;
    g.title(`VOR/DME ${n}`, `${n}/2`);
    g.put(2, 15, 'BRG'); g.put(2, 20, 'DIST');
    const flag = (L: number, id: string): void => {
      if (s.used(n, id)) { g.put(L, 1, 'U', { col: G }); } else if (id && s.verifying(n, id) && !s.radDesel[n]) { g.put(L, 1, 'T', { col: G }); }
    };
    const station = (L: number, id: string, mhz: number): number => {
      g.put(L, 2, id, { big: true, col: G }); const x = 2 + Math.max(3, id.length) + 1;
      g.put(L, x, mhz.toFixed(2), { big: true, col: G }); return x;
    };
    if (r && r.mhz >= 108) {
      const id = (f.tune ? f.tune.ident(n) : '') || r.ident;
      flag(3, id); station(3, id, r.mhz);
      const isLoc = r.mhz < 112 && Math.floor(r.mhz * 10 + 1e-6) % 2 === 1;
      if (r.hasNav && !isLoc) { g.putR(3, String(Math.round((r.radial + 180) % 360) || 360).padStart(3, '0'), { big: true, col: G }, 17); }
      if (r.hasDme) { g.putR(3, r.dmeNm.toFixed(1), { big: true, col: G }, 23); }
    }
    s.scan[n].forEach((ch, k) => {
      const L = 5 + 2 * k; flag(L, ch.st.ident); station(L, ch.st.ident, ch.st.mhz); g.putR(L, ch.nm.toFixed(1), { big: true, col: G }, 23);
    });
    if (s.radDesel[n]) { for (const L of [2, 4, 6]) { g.put(L, 2, 'DESEL'); } }
    prompt(g, 8, 'L', 'POS SENSORS'); prompt(g, 8, 'R', 'NOTAM');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const s = c.fms.sensors, e = c.entry();
    if (n === 4) { c.show(side === 'L' ? new PosSensorsPage(this.links) : new NotamPage(this.links)); return; }
    if (!e) { return; }
    if (side === 'L' && e === 'DELETE') { s.radDesel[this.n] = !s.radDesel[this.n]; c.consume(); return; }   // Procedure 6-14
    c.msg(e === 'DELETE' ? MSG.INVALID_DELETE : MSG.NO_INPUT);
  }
}

// ------------------------------------------------------------------------------------------------------------------- NOTAM
export class NotamPage implements Page {
  public readonly id = 'NOTAM';
  constructor(private readonly links: PosLinks) { }
  public render(g: Grid, c: Cdu): void {
    const s = c.fms.sensors;
    g.title('NOTAM NAVAIDS', '1/1');
    g.put(2, 3, 'PERMANENT'); g.putR(2, 'TEMPORARY', {}, 23);
    for (let k = 0; k < 3; k++) {
      const L = 3 + 2 * k, a = s.perm[k], b = s.temp[k];
      if (a) { g.put(L, 1, a.ident, { big: true, col: G }); g.put(L, a.ident.length + 2, a.region); } else { g.put(L, 1, '----'); }
      if (b) { g.putR(L, b.ident, { big: true, col: G }); g.putR(L, b.region, {}, 24 - b.ident.length - 1); } else { g.putR(L, '----'); }
    }
    prompt(g, 8, 'L', 'VOR/DME');
  }
  public async lsk(c: Cdu, side: Side, n: number): Promise<void> {
    const s = c.fms.sensors, e = c.entry();
    if (n === 4) { if (side === 'L') { c.show(new VorDmePage(this.links, 1)); } return; }
    if (!e) { return; }
    const perm = side === 'L', k = n - 1, cur = (perm ? s.perm : s.temp)[k];
    if (e === 'DELETE') { if (!cur) { c.msg(MSG.INVALID_DELETE); return; } s.setNotam(perm, k, null); c.consume(); return; }
    if (!/^[A-Z0-9]{1,3}$/.test(e)) { c.msg(MSG.INVALID_ENTRY); return; }      // VOR identifier: 1-3 characters (sec. 10)
    const list = await c.fms.nav.search(e), vors = list.filter(x => facType(x) === FacilityType.VOR);
    if (!vors.length) { c.msg(list.length ? MSG.NOT_NAVAID : MSG.NOT_IN_DB); return; }
    const p = c.fms.host.pos();
    if (isFinite(p.lat)) { vors.sort((a, b) => gcNm(p.lat, p.lon, a.lat, a.lon) - gcNm(p.lat, p.lon, b.lat, b.lon)); }
    s.setNotam(perm, k, { ident: e, region: vors[0].icaoStruct.region || '' }); c.consume();
  }
}
