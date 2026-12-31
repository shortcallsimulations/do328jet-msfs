// DO328JET FMS - PROGRESS 1/3..3/3 and AIR DATA (FMZ-2000 POM sec. 8; spec_D figs 8-1..8-5).  PROGRESS 2/3 needs the performance
// function (alpha): its predictions show dashes, fuel quantity and gross weight are live.  Nav mode: the FMS uses the sim's GPS
// position (FMZ priority GPS > DME/DME > VOR/DME > IRS), so 'GPS' with LRN=1.  PROGRESS 3/3 1R: lateral offset (build 3).
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { fmtAlt, fmtEte, norm360 } from '../../core/Format';
import { GuidanceOut } from '../../core/Guidance';
import type { NavRx } from '../../core/PosSensors';
import { prompt, StubPage } from './Common';

export interface SimData {
  nav(i: 1 | 2): { id: string; mhz: number; auto: boolean };
  fuelLb(): number; grossLb(): number; windDirTrue(): number; windSpd(): number; hdgMag(): number; trkMag(): number; gs(): number;
  cas(): number; tas(): number; mach(): number; palt(): number; balt(): number; vs(): number; sat(): number; isa(): number; tat(): number;
  ffLbh(): number;
  /** v0.90i r5 TAKEOFF / LANDING: the captain's BARO ring in hPa (default B SET units) */
  baroHpa?(): boolean;
  /** v1.34 POS SENSORS: NAV / DME receiver n as received (VOR/DME pages, radio navigation modes) */
  rx?(n: 1 | 2): NavRx;
  /** v1.34 GPS STATUS: altitude above MSL (ft; the WGS-84 geoid height is not modelled) */
  gpsAltFt?(): number;
  /** v1.34 TAKEOFF 3/3: height above the ground (ft) for the VSPEED cancel */
  aglFt?(): number;
  /** v1.34 MAINTENANCE 2/3: sensors the FMS senses as failed ('ADC 1', 'AHRS 2' ...) */
  failed?(): string[];
}
export interface ProgLinks { fltSum(): Page; navList(n: 1 | 2, back: Page): Page }

export class ProgressPage implements Page {
  public readonly id = 'PROG';
  private toId = ''; private destId = '';
  constructor(private readonly sim: SimData, private readonly links: ProgLinks, private pg = 0, private readonly guid: () => GuidanceOut | null = () => null) { }
  public next(): void { this.pg = (this.pg + 1) % 3; }
  public prev(): void { this.pg = (this.pg + 2) % 3; }
  public render(g: Grid, c: Cdu): void {
    g.title('PROGRESS', `${this.pg + 1}/3`, 9);
    if (this.pg === 0) { this.p1(g, c); } else if (this.pg === 1) { this.p2(g, c); } else { this.p3(g, c); }
  }
  private fuelAt(c: Cdu, nm: number | null): string {
    // v0.90: the FMS fuel weight and the fuel flow FUEL MGT shows (pilot entry or sensed) - CURRENT GS/FF (POM 5-10)
    const fm = c.fms.fuelMgt, fq = fm.fuelLb(), on = fq !== null;
    const gs = Math.max(c.fms.host.gs(), 60), ff = on ? fm.ffLbh() : this.sim.ffLbh(), q = on ? fq : this.sim.fuelLb();
    const k = c.fms.ext.kg ? 0.45359237 : 1;                              // v0.59: thousands of lb or kg (aircraft weight units)
    if (nm === null || ff <= 0) { return (q * k / 1000).toFixed(1); }
    return Math.max(0, (q - ff * nm / gs) * k / 1000).toFixed(1);
  }
  private p1(g: Grid, c: Cdu): void {
    const f = c.fms, rows = f.rows(), gs = Math.max(f.host.gs(), 60);
    g.put(2, 2, 'TO'); g.put(2, 8, 'DIST'); g.put(2, 15, 'ETE'); g.put(2, 20, 'FUEL');
    const to = (this.toId && rows.find(r => r.ident === this.toId && r.index >= f.plan.activeLateralLeg)) || rows.find(r => r.isTo);
    const line = (L: number, id: string, d: number | null, col: 'm' | 'g'): void => {
      g.put(L, 1, id, { big: true, col });
      if (d !== null) {
        const ds = d < 100 ? d.toFixed(1) : String(Math.round(d)); g.put(L, 12 - ds.length, ds, { big: true, col: 'g' });
        g.put(L, 14, fmtEte(d / gs * 60), { big: true, col: 'g' }); g.put(L, 20, this.fuelAt(c, d), { big: true, col: 'g' });
      }
    };
    if (to) { line(3, to.ident, f.distTo(to.index), to.isTo ? 'm' : 'g'); }
    g.put(4, 2, 'DEST');
    const dr = this.destId ? rows.find(r => r.ident === this.destId) : null;
    if (dr) { line(5, dr.ident, f.distTo(dr.index), 'g'); }
    else if (f.dest) { line(5, f.dest.icaoStruct.ident, f.destDist(), 'g'); }
    // v1.34: the navigation mode and the long range sensors in use from POS SENSORS (GPS LRN=1 normally; DME/DME, VOR/DME or DR with the
    // GPS deselected - POM 8-1 / 6-82)
    const sn = c.fms.sensors;
    g.put(6, 6, sn.mode, { col: 'g' }); g.put(6, 14, `LRN=${sn.lrn()}`); g.put(6, 20, 'USED');
    navLines(g, 7, c, this.sim);
    g.put(8, 1, '◀NAV 1<--SELECT-->NAV 2▶');
  }
  /** PROGRESS 2/3 (fig 8-2, spec_H 6.10): the speed / altitude commands sent to the FGC, VS at the TOD (path descents), TOC / TOD */
  private p2(g: Grid, c: Cdu): void {
    const f = c.fms, v = f.vnav, ok = !!v && f.perf.ok(), gs = Math.max(f.host.gs(), 60), trans = f.perf.transAlt;
    g.put(2, 3, 'SPD/ALT CMD');
    if (ok) {
      const sp = v!.spdIsMach && !v!.spdBoth ? '.' + String(Math.round(v!.spdMach * 100)).padStart(2, '0') + 'M' : String(v!.spd);
      const tgt = v!.mode ? v!.tgt : v!.target();
      g.put(3, 2, `${sp}/${fmtAlt(Math.round(tgt / 10) * 10, trans)}`, { big: true, col: 'c' });
      if (v!.pathAhead && !v!.spdDescent) { g.put(2, 18, 'VS@TOD'); g.putR(3, `${Math.round(Math.abs(v!.vsPath) / 100) * 100}↓`, { big: true, col: 'c' }, 23); }
    } else { g.put(3, 2, '---/-----', { big: true, col: 'c' }); }
    const dist = (L: number, s: number | null, past: boolean): void => {
      if (past) { g.put(L, 2, 'PAST', { big: true, col: 'c' }); return; }
      if (s === null || !ok) { g.put(L, 2, '----NM/--+--', { col: 'c' }); return; }
      const d = s < 1000 ? s.toFixed(1) : String(Math.round(s));
      g.put(L, 2, d, { big: true, col: 'c' }); g.put(L, 2 + d.length, 'NM/', { col: 'c' }); g.put(L, 5 + d.length, fmtEte(s / gs * 60), { big: true, col: 'c' });
    };
    g.put(4, 3, 'TOC'); g.put(4, 16, 'FUEL QTY');
    dist(5, v && v.tocS !== null ? v.tocS : null, false);
    const kq = f.ext.kg ? 0.45359237 : 1;                                  // v0.59: aircraft weight units
    const fq = f.fuelMgt.fuelLb() ?? this.sim.fuelLb();                  // v0.90: FMS fuel weight
    g.putR(5, String(Math.round(fq * kq / 10) * 10), { big: true, col: 'c' }, 23);
    g.put(6, 3, 'TOD'); g.put(6, 16, 'GROSS WT');
    const tod = v ? v.todS : null;
    dist(7, tod !== null && tod > 0 ? tod : null, ok && tod !== null && tod <= 0);
    const gw = f.perf.grossLb(f.fuelMgt.calcLb ?? this.sim.fuelLb()) ?? this.sim.grossLb();
    g.putR(7, String(Math.round(gw * kq / 10) * 10), { big: true, col: 'c' }, 23);
    prompt(g, 8, 'L', 'AIR DATA'); prompt(g, 8, 'R', 'FLT SUM');
  }
  private p3(g: Grid, c: Cdu): void {
    const o = this.guid(), s = this.sim;
    g.put(2, 3, 'XTK ERROR'); g.put(2, 18, 'OFFSET');
    if (o && o.valid) {
      const x = Math.abs(o.xtk), v = x < 1 ? x.toFixed(2) : x.toFixed(1);
      g.put(3, 2, o.xtk >= 0 ? 'R' : 'L', { big: true, col: 'g' }); g.put(3, 9 - v.length, v, { big: true, col: 'g' }); g.put(3, 9, 'NM', { col: 'g' });
    } else { g.put(3, 2, '-.--', { big: true }); }
    const off = c.fms.offset;                                             // spec_F OF-1: lateral offset, 1R
    if (off) { g.putR(3, `${off.side} ${off.nm.toFixed(1)}`, { big: true, col: 'g' }, 22); g.put(3, 23, 'NM', { col: 'g' }); }
    else { g.putR(3, '- --.-', { big: true }, 22); g.put(3, 23, 'NM'); }
    g.put(4, 3, 'TRACK'); g.put(4, 11, 'DRIFT'); g.put(4, 20, 'HDG');
    const trk = Math.round(norm360(s.trkMag())) || 360, hdg = Math.round(norm360(s.hdgMag())) || 360;
    let drift = trk - hdg; if (drift > 180) { drift -= 360; } if (drift < -180) { drift += 360; }
    g.put(5, 2, String(trk).padStart(3, '0') + '°', { big: true, col: 'g' });
    g.put(5, 15 - String(Math.abs(drift)).length - 1, `${Math.abs(drift)}°`, { big: true, col: 'g' });
    g.put(5, 20, String(hdg).padStart(3, '0') + '°', { big: true, col: 'g' });
    g.put(6, 3, 'WIND'); g.put(6, 15, '-->'); g.put(6, 21, 'GS');
    const wd = Math.round(norm360(s.windDirTrue())) || 360, ws = Math.round(s.windSpd());
    g.put(7, 2, String(wd).padStart(3, '0'), { big: true, col: 'c' }); g.put(7, 5, 'T', { col: 'c' }); g.put(7, 6, `/${ws}`, { big: true, col: 'c' });
    const rel = (wd - norm360(s.trkMag() + 0)) * Math.PI / 180, head = Math.round(ws * Math.cos(rel)), cross = Math.round(Math.abs(ws * Math.sin(rel)));
    g.put(7, 11, `${head >= 0 ? '↓' : '↑'}${Math.abs(head)} ${cross}`, { big: true, col: 'c' });
    g.putR(7, String(Math.round(s.gs())), { big: true, col: 'g' }, 23);
    prompt(g, 8, 'L', 'AIR DATA'); prompt(g, 8, 'R', 'FLT SUM');
  }
  public lsk(c: Cdu, side: Side, n: number): void | Promise<void> {
    const e = c.entry();
    if (n === 4) {
      if (this.pg === 0) { c.show(this.links.navList(side === 'L' ? 1 : 2, this)); return; }
      if (side === 'L') { c.show(new AirDataPage(this.sim, this)); } else { c.show(this.links.fltSum()); }
      return;
    }
    if (this.pg === 0 && n === 3) { return navLsk(c, side === 'L' ? 1 : 2); }
    if (this.pg === 2 && side === 'R' && n === 1) {                     // OF-1 / OF-3
      if (!e) { return; }
      if (e === 'DELETE') { if (!c.fms.offset) { c.msg('INVALID DELETE'); return; } c.fms.cancelOffset(false); c.consume(); return; }
      const m = /^([LR])(\d{1,2}(?:\.\d)?)$/.exec(e); const v = m ? parseFloat(m[2]) : 0;
      if (!m || v < 0.1 || v > 30) { c.msg('INVALID ENTRY'); return; }
      const r = c.fms.setOffset(m[1] as 'L' | 'R', v); if (r) { c.msg(r); } else { c.consume(); } return;
    }
    if (this.pg === 0 && side === 'L' && (n === 1 || n === 2)) {
      if (!e) { return; }
      if (e === 'DELETE') { if (n === 1) { this.toId = ''; } else { this.destId = ''; } c.consume(); return; }
      if (!c.fms.rows().some(r => r.ident === e)) { c.msg('WAYPOINT NOT FOUND'); return; }
      if (n === 1) { this.toId = e; } else { this.destId = e; } c.consume(); return;
    }
    if (e) { c.msg('NO INPUT ALLOWED'); }
  }
}

/** NAV 1 / NAV 2 line (figs 6-137 / 8-1): tune-mode letter A / V / R / M small, ident and frequency large */
export function navLines(g: Grid, line: number, c: Cdu, sim: SimData): void {
  const t = c.fms.tune;
  for (const i of [1, 2] as const) {
    const n = sim.nav(i); if (n.mhz < 100) { continue; }
    const id = t ? t.ident(i) : n.id, mode = t ? t.mode(i) : '';
    const fr = n.mhz.toFixed(2);
    if (i === 1) { if (mode) { g.put(line, 1, mode); } g.put(line, 2, id, { big: true, col: 'g' }); g.put(line, 2 + Math.max(3, id.length) + 1, fr, { big: true, col: 'g' }); }
    else { g.putR(line, fr, { big: true, col: 'g' }); const x = 24 - fr.length - Math.max(3, id.length); g.put(line, x, id, { big: true, col: 'g' }); if (mode) { g.put(line, x - 1, mode); } }
  }
}
/** 3L / 3R on RADIO TUNING and PROGRESS 1: ident / frequency (R), *DELETE* = autotune (RT-3 / RT-8) */
export function navLsk(c: Cdu, n: 1 | 2): void | Promise<void> {
  const e = c.entry(), t = c.fms.tune; if (!e) { return; }
  if (!t) { c.msg('NO INPUT ALLOWED'); return; }
  if (e === 'DELETE') { const m = t.setAuto(n); if (m) { c.msg(m); } else { c.consume(); } return; }
  return t.tuneNav(n, e).then(m => { if (m) { c.msg(m); } else { c.consume(); } });
}

export class AirDataPage implements Page {
  public readonly id = 'AIRDATA';
  constructor(private readonly s: SimData, private readonly back: Page) { }
  public render(g: Grid): void {
    const s = this.s;
    g.title('AIR DATA 1', '1/1', 8);
    g.put(2, 3, 'CAS'); g.put(2, 12, 'TAS'); g.put(2, 21, 'MACH');
    g.put(3, 3, String(Math.round(s.cas())), { big: true, col: 'c' }); g.put(3, 12, String(Math.round(s.tas())), { big: true, col: 'c' });
    g.put(3, 21, s.mach().toFixed(2).substring(1), { big: true, col: 'c' }); g.put(3, 24, 'M', { col: 'c' });
    g.put(4, 2, 'PRES<-ALT->BARO'); g.put(4, 21, 'VS');
    g.put(5, 2, String(Math.round(s.palt())), { big: true, col: 'c' }); g.put(5, 12, String(Math.round(s.balt())), { big: true, col: 'c' });
    const vs = Math.round(s.vs() / 10) * 10; g.putR(5, `${Math.abs(vs)}${vs >= 0 ? '↑' : '↓'}`, { big: true, col: 'c' }, 23);
    g.put(6, 3, 'SAT'); g.put(6, 10, 'ISA DEV'); g.put(6, 21, 'TAT');
    const t = (v: number): string => `${v >= 0 ? '+' : '-'}${Math.abs(Math.round(v))}°C`;
    g.put(7, 2, t(s.sat()), { big: true, col: 'c' }); g.put(7, 11, t(s.isa()), { big: true, col: 'c' }); g.put(7, 19, t(s.tat()), { big: true, col: 'c' });
    prompt(g, 8, 'R', 'PROGRESS 3');
  }
  public lsk(c: Cdu, side: Side, n: number): void { if (n === 4 && side === 'R') { c.show(this.back); } else if (c.entry()) { c.msg('NO INPUT ALLOWED'); } }
}
