// DO328JET FMS - performance pages, basic perf (FMS build 3, 2026-10-09; spec_H 6.1-6.10): PERFORMANCE INIT 1/4..4/4 (CURRENT GS/FF
// and PILOT SPD/FF methods - FULL PERF is shown on PERF MODE but cannot be selected: INSUFFICIENT LEARNED DATA), PERF MODE, the
// DEP/APP SPD sub-pages DEPARTURE SPEED 1/4, APPROACH SPEED 2/4, APPROACH SPEEDS 3/4, GO-AROUND SPEEDS 4/4 (328JET flap detents 12 / 20
// / 32), CONFIRM INIT.  Pilot entries large, defaults / system values small (PERF-6).  Layouts measured from POM figs 5-7..5-20 (spec_H).
import { Cdu, Page, Side } from '../Cdu';
import { Grid } from '../Grid';
import { CEILING, Perf, Sched } from '../../core/Perf';
import { fmtAlt, parseAlt } from '../../core/Format';
import { prompt, R_ARROW } from './Common';

export interface PerfLinks { activeFpl(page?: number): Page; perfIndex(): Page; perfPlan?(pg?: number): Page }   // v1.94 perfPlan (PERF INIT 3/4 4L)
// v0.59 (the author: LBS / KG operator option): the FMS keeps pounds; with L:DO328_UNITS_KG the weight page shows and takes kilograms
// (FMZ-2000 PERFORMANCE INIT-KG), CRZ FF kg/h
const LBKG = 0.45359237;
const isKgC = (c: Cdu): boolean => !!c.fms.ext.kg;
const shw = (lb: number, kg: boolean): number => Math.round(kg ? lb * LBKG : lb);
const inLb = (v: number, kg: boolean): number => (kg ? v / LBKG : v);
const INV = 'INVALID ENTRY';
const fM = (m: number): string => '.' + String(Math.round(m * 100)).padStart(2, '0');
/** 'ccc/.mmM' with the M small; big = pilot entry */
function sched(g: Grid, line: number, col: number, s: Sched, big: boolean, ang?: number): void {
  const a = `${Math.round(s.cas)}/${fM(s.mach)}`; g.put(line, col, a, { big, col: 'c' }); g.put(line, col + a.length, 'M', { col: 'c' });
  if (ang !== undefined) { g.put(line, col + a.length + 1, `/${ang.toFixed(1)}°`, { big, col: 'c' }); }
}
/** speed schedule entry: 'cas', 'cas/.mm', '.mm', '/.mm' (PERF INIT 2/5 1L); single values keep the other part */
export function parseSched(e: string, cur: Sched): Sched | null {
  const m = /^(\d{2,3})?(?:\/?(\.\d{1,2}))?$/.exec(e); if (!m || (!m[1] && !m[2])) { return null; }
  const cas = m[1] ? +m[1] : cur.cas, mach = m[2] ? +('0' + m[2]) : cur.mach;
  if (cas < 75 || cas > 450 || mach < 0.3 || mach > 0.95) { return null; }
  return { cas, mach };
}

export class PerfInitPage implements Page {
  public readonly id = 'PERFINIT';
  constructor(private readonly links: PerfLinks, private pg = 1) { }
  public next(): void { if (this.pg < 4) { this.pg++; } }
  public prev(): void { if (this.pg > 1) { this.pg--; } }
  public render(g: Grid, c: Cdu): void {
    const pf = c.fms.perf, E = (k: string): boolean => pf.entered.has(k);
    if (this.pg === 1) {
      g.title('PERFORMANCE INIT', '1/4', 1);
      g.put(2, 2, 'ACFT TYPE'); g.put(2, 18, 'TAIL #');
      g.put(3, 1, 'D328JET', { big: true, col: 'c' });
      const tl = pf.tailId(); g.putR(3, tl || '-----', { big: !!pf.tail, col: tl ? 'c' : 'w' });          // v1.54: sim ATC ID small, entry large
      g.put(4, 2, 'PERF MODE');
      g.put(5, 1, pf.mode === 'GSFF' ? 'CURRENT GS/FF' : 'PILOT SPD/FF', { big: true, col: 'c' }); g.putR(5, 'OR' + R_ARROW);
    } else if (this.pg === 2) {
      g.title('PERFORMANCE INIT', '2/4', 1);
      g.put(2, 2, 'CLIMB'); sched(g, 3, 1, pf.climb, E('climb'));
      g.put(4, 2, 'CRUISE'); sched(g, 5, 1, pf.cruise, E('cruise'));
      if (pf.mode === 'SPDFF') { g.put(4, 18, 'CRZ FF'); g.putR(5, String(shw(pf.crzFf, isKgC(c))), { big: E('crzFf'), col: 'c' }); }
      g.put(6, 2, 'DESCENT'); sched(g, 7, 1, pf.descent, E('descent'), pf.angle);
      prompt(g, 8, 'L', 'DEP/APP SPD');
    } else if (this.pg === 3) {
      g.title('PERFORMANCE INIT', '3/4', 2);
      g.put(2, 2, 'TRANS ALT'); g.put(2, 13, 'SPD/ALT LIM');
      g.put(3, 1, String(pf.transAlt), { big: E('transAlt'), col: 'c' });
      if (pf.spdLim) { g.putR(3, `${pf.spdLim.cas}/${pf.spdLim.alt}`, { big: E('spdLim'), col: 'c' }); } else { g.putR(3, '---/-----', { col: 'c' }); }
      g.put(4, 2, 'INIT CRZ ALT'); g.put(4, 17, 'ISA DEV');
      if (pf.initCrz !== null) { g.put(5, 1, fmtAlt(pf.initCrz, pf.transAlt), { big: true, col: 'c' }); } else { g.put(5, 1, '-----'); }
      const isa = `${pf.isa >= 0 ? '+' : '-'}${Math.abs(pf.isa)}°C`; g.putR(5, isa, { big: E('isa'), col: 'c' });
      g.put(6, 2, 'CRZ WINDS'); g.put(6, 13, 'AT ALTITUDE');
      if (pf.wind) {
        const w = String(Math.round(pf.wind.dir)).padStart(3, '0'); g.put(7, 1, w, { big: true, col: 'c' }); g.put(7, 4, 'T', { col: 'c' }); g.put(7, 5, `/${Math.round(pf.wind.spd)}`, { big: true, col: 'c' });
        g.putR(7, fmtAlt(pf.wind.alt, pf.transAlt), { big: true, col: 'c' });
      } else if (pf.windPend) {                                  // wind first: box prompts for its altitude (FMZ POM)
        const w = String(Math.round(pf.windPend.dir)).padStart(3, '0'); g.put(7, 1, w, { big: true, col: 'c' }); g.put(7, 4, 'T', { col: 'c' }); g.put(7, 5, `/${Math.round(pf.windPend.spd)}`, { big: true, col: 'c' });
        g.putR(7, '□□□□□', { big: true, col: 'c' });              // [impl] glyph: the POM only says 'prompts are displayed at 3R'
      } else { g.put(7, 1, '---T/---', { col: 'c' }); g.putR(7, '-----', { col: 'c' }); }
      if (this.links.perfPlan) { prompt(g, 8, 'L', 'PERF PLAN'); }                // v1.94: POM fig 5-19 4L (p. 5-24)
    } else {
      const kg = isKgC(c), u = kg ? 'KG' : 'LB';
      g.title('PERFORMANCE INIT-' + u, '4/4', 2);
      const fuelG = c.fms.ext.fuelLb as number || 0, fuelF = c.fms.fuelMgt.calcLb ?? fuelG;   // v0.90: FMS fuel (FuelMgt) / gauge
      g.put(2, 2, 'BOW'); g.put(2, 15, 'PASS/@ ' + u);
      g.put(3, 1, pf.bow !== null ? String(shw(pf.bow, kg)) : '-----', { big: pf.bow !== null, col: pf.bow !== null ? 'c' : 'w' });
      g.putR(3, `${pf.pax !== null ? pf.pax : '--'}/${shw(pf.paxWt, kg)}`, { big: pf.pax !== null, col: 'c' });
      g.put(4, 2, 'FUEL (GAUGE)'); g.put(4, 17, 'PASS WT');
      const f = pf.fuel !== null ? String(shw(pf.fuel, kg)) : String(shw(fuelF, kg));
      g.put(5, 1, f, { big: pf.fuel !== null, col: 'c' }); g.put(5, f.length + 2, `(${shw(fuelG, kg)})`, { col: 'c' });
      g.putR(5, pf.pax !== null ? String(shw(pf.pax * pf.paxWt, kg)) : '---', { big: true, col: 'c' }, 23);
      g.put(6, 2, 'CARGO'); g.put(6, 16, 'GROSS WT');
      g.put(7, 1, pf.cargo !== null ? String(shw(pf.cargo, kg)) : '-----', { big: pf.cargo !== null, col: pf.cargo !== null ? 'c' : 'w' });
      const gw = pf.grossLb(fuelF); g.putR(7, gw !== null ? String(shw(gw, kg)) : '---', { big: true, col: 'c' }, 23);
      if (pf.complete() && !pf.confirmed) { prompt(g, 8, 'R', 'CONFIRM INIT', 'w', true); }
    }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const pf = c.fms.perf, e = c.entry();
    const done = (k?: string): void => { if (k) { pf.entered.add(k); } pf.changed(); c.consume(); };
    const bad = (m = INV): void => { c.msg(m); };
    if (this.pg === 1) {
      if (side === 'R' && n === 1) { if (!e) { return; } if (e === 'DELETE') { pf.tail = ''; pf.entered.delete('tail'); pf.changed(); c.consume(); return; }   // v1.54: back to the sim tail
        if (!/^[A-Z0-9-]{1,7}$/.test(e)) { bad(); return; } pf.tail = e; done('tail'); return; }
      if (side === 'R' && n === 2) { c.show(new PerfModePage(this)); return; }
      if (e) { bad('NO INPUT ALLOWED'); }
      return;
    }
    if (this.pg === 2) {
      if (side === 'L' && n === 4) { c.show(new DepAppPage(this, 1)); return; }
      if (!e) { return; }
      if (side === 'L' && (n === 1 || n === 2)) {
        const k = n === 1 ? 'climb' : 'cruise', def = n === 1 ? new Perf(false).climb : new Perf(false).cruise;
        if (e === 'DELETE') { (pf as unknown as Record<string, Sched>)[k] = def; pf.entered.delete(k); pf.changed(); c.consume(); return; }
        const s = parseSched(e, (pf as unknown as Record<string, Sched>)[k]); if (!s) { bad(); return; }
        (pf as unknown as Record<string, Sched>)[k] = s; done(k); return;
      }
      if (side === 'L' && n === 3) {
        if (e === 'DELETE') { const d = new Perf(false); pf.descent = d.descent; pf.angle = d.angle; pf.entered.delete('descent'); pf.changed(); c.consume(); return; }
        const m = /^(.*?)(?:\/\/?(\d(?:\.\d)?))?$/.exec(e);
        let spd = m ? m[1] : '', ang = m && m[2] ? +m[2] : NaN;
        if (/^\d\.\d$/.test(e)) { spd = ''; ang = +e; }
        if (/^\/\/\d(\.\d)?$/.test(e)) { spd = ''; ang = +e.substring(2); }
        if (spd.endsWith('/')) { spd = spd.substring(0, spd.length - 1); }
        if (!isNaN(ang) && (ang < 1 || ang > 6)) { bad(); return; }
        if (spd) { const s = parseSched(spd, pf.descent); if (!s) { bad(); return; } pf.descent = s; }
        if (!isNaN(ang)) { pf.angle = ang; }
        if (!spd && isNaN(ang)) { bad(); return; }
        done('descent'); return;
      }
      if (side === 'R' && n === 2 && pf.mode === 'SPDFF') {
        const v = parseInt(e, 10); if (!/^\d{1,5}$/.test(e) || v <= 0) { bad(); return; } pf.crzFf = Math.round(inLb(v, isKgC(c))); done('crzFf'); return;
      }
      bad('NO INPUT ALLOWED'); return;
    }
    if (this.pg === 3) {
      if (side === 'L' && n === 4 && this.links.perfPlan) { c.show(this.links.perfPlan()); return; }   // v1.94 PERF PLAN
      if (!e) { return; }
      if (side === 'L' && n === 1) {
        if (e === 'DELETE') { pf.transAlt = 18000; pf.entered.delete('transAlt'); pf.changed(); c.consume(); return; }
        const a = parseAlt(e); if (a === null || a < 1000) { bad(); return; } pf.transAlt = a; done('transAlt'); return;
      }
      if (side === 'R' && n === 1) {
        if (e === 'DELETE') { pf.spdLim = null; pf.changed(); c.consume(); return; }
        const m = /^(\d{2,3})\/((?:FL)?\d{1,5})$/.exec(e); const a = m ? parseAlt(m[2]) : null;
        if (!m || a === null || +m[1] < 75 || +m[1] > 450) { bad(); return; } pf.spdLim = { cas: +m[1], alt: a }; done('spdLim'); return;
      }
      if (side === 'L' && n === 2) {
        if (e === 'DELETE') { pf.initCrz = null; pf.crzAlt = null; pf.confirmed = false; pf.changed(); c.consume(); return; }
        const a = parseAlt(e); if (a === null) { bad(); return; }
        if (a > CEILING) { bad('EXCEEDS CERT CEILING'); return; }
        const sel = c.fms.ext.selAlt as number | undefined;
        if (sel !== undefined && sel > a + 50) { bad('RESET ALT SEL?'); return; }
        pf.initCrz = a; pf.crzAlt = a; done('initCrz'); return;
      }
      if (side === 'R' && n === 2) {
        if (e === 'DELETE') { pf.isa = 0; pf.entered.delete('isa'); pf.changed(); c.consume(); return; }
        const m = /^([+-]?)(\d{1,2})$/.exec(e); if (!m) { bad(); return; } const v = (m[1] === '-' ? -1 : 1) * +m[2];
        if (v < -59 || v > 20) { bad(); return; } pf.isa = v; done('isa'); return;
      }
      if (side === 'L' && n === 3) {
        if (e === 'DELETE') { pf.wind = null; pf.windPend = null; pf.changed(); c.consume(); return; }
        const m = /^(\d{1,3})T?\/(\d{1,3})$/.exec(e); if (!m || +m[1] > 360 || +m[2] > 250) { bad(); return; }
        // v0.84: either order - a wind before its altitude waits at 3L with box prompts at 3R
        if (!pf.wind) { pf.windPend = { dir: +m[1], spd: +m[2] }; done(); return; }
        pf.wind = { ...pf.wind, dir: +m[1], spd: +m[2] }; done(); return;
      }
      if (side === 'R' && n === 3) {
        if (e === 'DELETE') { pf.wind = null; pf.windPend = null; pf.changed(); c.consume(); return; }
        const a = parseAlt(e); if (a === null) { bad(); return; }
        const src = pf.windPend || pf.wind;
        pf.wind = { dir: src ? src.dir : 0, spd: src ? src.spd : 0, alt: a }; pf.windPend = null; done(); return;
      }
      bad('NO INPUT ALLOWED'); return;
    }
    // 4/4
    if (side === 'R' && n === 4) {
      if (pf.complete() && !pf.confirmed) { pf.confirmed = true; pf.crzAlt = pf.initCrz; pf.changed(); c.show(this.links.activeFpl(1)); }
      return;
    }
    if (!e) { return; }
    if (side === 'L' && n === 1) {
      if (e === 'DELETE') { pf.bow = null; pf.changed(); c.consume(); return; }
      if (!/^\d{4,5}$/.test(e)) { bad(); return; } pf.bow = inLb(+e, isKgC(c)); done('bow'); return;
    }
    if (side === 'L' && n === 2) {
      if (e === 'DELETE') { pf.fuel = null; pf.changed(); c.consume(); return; }
      if (!/^\d{1,5}$/.test(e)) { bad(); return; } pf.fuel = inLb(+e, isKgC(c)); done('fuel'); return;
    }
    if (side === 'L' && n === 3) {
      if (e === 'DELETE') { pf.cargo = null; pf.changed(); c.consume(); return; }
      if (!/^\d{1,5}$/.test(e)) { bad(); return; } pf.cargo = inLb(+e, isKgC(c)); done('cargo'); return;
    }
    if (side === 'R' && n === 1) {
      const m = /^(\d{1,3})?(?:\/(\d{2,3}))?$/.exec(e); if (!m || (!m[1] && !m[2])) { bad(); return; }
      if (m[1]) { if (+m[1] > 99) { bad(); return; } pf.pax = +m[1]; }
      if (m[2]) { pf.paxWt = Math.round(inLb(+m[2], isKgC(c))); }
      done('pax'); return;
    }
    bad('NO INPUT ALLOWED');
  }
}

export class PerfModePage implements Page {
  public readonly id = 'PERFMODE';
  constructor(private readonly back: Page) { }
  public render(g: Grid, c: Cdu): void {
    const m = c.fms.perf.mode;
    g.title('PERF MODE', '1/1', 8);
    prompt(g, 2, 'R', 'RETURN');
    g.put(3, 1, '◀', {}); g.put(3, 2, m === 'GSFF' ? 'CURRENT GS/FF (ACT)' : 'CURRENT GS/FF', { big: m === 'GSFF' });
    g.put(5, 1, '◀', {}); g.put(5, 2, m === 'SPDFF' ? 'PILOT SPD/FF (ACT)' : 'PILOT SPD/FF', { big: m === 'SPDFF' });
    g.put(7, 1, '◀FULL PERF');
    g.putR(6, 'INSUFFICIENT'); g.putR(7, 'LEARNED DATA');
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const pf = c.fms.perf;
    if (side === 'R' && n === 1) { c.show(this.back); return; }
    if (side === 'L' && n === 1) { pf.mode = 'GSFF'; pf.changed(); c.show(this.back); return; }
    if (side === 'L' && n === 2) {
      pf.mode = 'SPDFF';
      if (c.fms.airborne()) { const ff = c.fms.ext.ffLbh as number; if (ff > 0) { pf.crzFf = Math.round(ff); } }   // 5-26
      pf.changed(); c.show(this.back); return;
    }
    if (side === 'L' && n === 3) { c.msg('AIRCRAFT DB REQD'); }
  }
}

const FL = ['12', '20', '32'];
export class DepAppPage implements Page {
  public readonly id = 'DEPAPP';
  constructor(private readonly back: Page, private pg = 1) { }
  public next(): void { if (this.pg < 4) { this.pg++; } }
  public prev(): void { if (this.pg > 1) { this.pg--; } }
  public render(g: Grid, c: Cdu): void {
    const pf = c.fms.perf, E = (k: string): boolean => pf.entered.has(k), C = { col: 'c' as const };
    if (this.pg === 1) {
      g.title('DEPARTURE SPEED', '1/4', 5); prompt(g, 2, 'R', 'RETURN'); g.put(2, 2, 'SPEED LIMIT');
      g.put(3, 1, String(pf.dep.spd), { big: E('dep.spd'), ...C });
      g.put(4, 2, 'AGL<-----LIMIT----->NM');
      g.put(5, 1, String(pf.dep.agl), { big: E('dep.agl'), ...C }); g.putR(5, pf.dep.nm.toFixed(1), { big: E('dep.nm'), ...C });
    } else if (this.pg === 2) {
      g.title('APPROACH SPEED', '2/4', 6); prompt(g, 2, 'R', 'RETURN'); g.put(2, 2, 'CLEAN');
      g.put(3, 1, String(pf.app.clean), { big: E('app.clean'), ...C });
      g.put(4, 2, 'DIST TO DESTINATION'); g.put(5, 1, pf.app.dist.toFixed(1) + 'NM', { big: E('app.dist'), ...C });
      g.put(6, 3, 'FIRST APP WPT');
      g.put(7, 2, pf.app.first ? 'YES' : 'NO', { big: true, ...C }); g.put(7, 18, 'OR', { big: true }); g.putR(7, (pf.app.first ? 'NO' : 'YES') + R_ARROW);
    } else if (this.pg === 3) {
      g.title('APPROACH SPEEDS', '3/4', 5); prompt(g, 2, 'R', 'RETURN');
      FL.forEach((f, k) => { g.put(2 + k * 2, 2, `FLAPS ${f}`); g.put(3 + k * 2, 1, String(pf.app.f[k]), { big: E('app.f' + k), ...C }); });
    } else {
      g.title('GO-AROUND SPEEDS', '4/4', 5); prompt(g, 2, 'R', 'RETURN'); g.put(2, 2, 'CLEAN');
      g.put(3, 1, String(pf.ga.clean), { big: E('ga.clean'), ...C });
      g.put(4, 2, `FLAPS ${FL[0]}`); g.put(4, 16, `FLAPS ${FL[2]}`);
      g.put(5, 1, String(pf.ga.f[0]), { big: E('ga.f0'), ...C }); g.putR(5, String(pf.ga.f[2]), { big: E('ga.f2'), ...C });
      g.put(6, 2, `FLAPS ${FL[1]}`); g.put(7, 1, String(pf.ga.f[1]), { big: E('ga.f1'), ...C });
    }
  }
  public lsk(c: Cdu, side: Side, n: number): void {
    const pf = c.fms.perf, e = c.entry(), d = new Perf(false);
    if (side === 'R' && n === 1) { c.show(this.back); return; }
    if (this.pg === 2 && side === 'R' && n === 3) { pf.app.first = !pf.app.first; pf.changed(); return; }
    if (!e) { return; }
    const spd = (v: string, vrefOk = false): number | null => { if (!/^\d{1,3}$/.test(v)) { return null; } const x = +v; return (x >= 75 && x <= 450) || (vrefOk && x >= 5 && x <= 74) ? x : null; };
    const set = (k: string, apply: () => boolean): void => { if (!apply()) { c.msg(INV); return; } pf.entered.add(k); pf.changed(); c.consume(); };
    const del = (k: string, reset: () => void): void => { reset(); pf.entered.delete(k); pf.changed(); c.consume(); };
    if (this.pg === 1) {
      if (side === 'L' && n === 1) { if (e === 'DELETE') { del('dep.spd', () => { pf.dep.spd = d.dep.spd; }); return; } set('dep.spd', () => { const v = spd(e); if (v === null) { return false; } pf.dep.spd = v; return true; }); return; }
      if (side === 'L' && n === 2) { if (e === 'DELETE') { del('dep.agl', () => { pf.dep.agl = d.dep.agl; }); return; } set('dep.agl', () => { if (!/^\d{1,4}$/.test(e)) { return false; } pf.dep.agl = +e; return true; }); return; }
      if (side === 'R' && n === 2) { if (e === 'DELETE') { del('dep.nm', () => { pf.dep.nm = d.dep.nm; }); return; } set('dep.nm', () => { const v = parseFloat(e); if (!/^\d{1,2}(\.\d)?$/.test(e) || v < 0.1) { return false; } pf.dep.nm = v; return true; }); return; }
    } else if (this.pg === 2) {
      if (side === 'L' && n === 1) { if (e === 'DELETE') { del('app.clean', () => { pf.app.clean = d.app.clean; }); return; } set('app.clean', () => { const v = spd(e); if (v === null) { return false; } pf.app.clean = v; return true; }); return; }
      if (side === 'L' && n === 2) { if (e === 'DELETE') { del('app.dist', () => { pf.app.dist = d.app.dist; }); return; } set('app.dist', () => { const v = parseFloat(e); if (!/^\d{1,2}(\.\d)?$/.test(e) || v < 0.1) { return false; } pf.app.dist = v; return true; }); return; }
    } else if (this.pg === 3) {
      if (side === 'L' && n <= 3) { const k = n - 1; if (e === 'DELETE') { del('app.f' + k, () => { pf.app.f[k] = d.app.f[k]; }); return; } set('app.f' + k, () => { const v = spd(e, true); if (v === null) { return false; } pf.app.f[k] = v; return true; }); return; }
    } else {
      const k = side === 'L' && n === 2 ? 0 : side === 'R' && n === 2 ? 2 : side === 'L' && n === 3 ? 1 : -1;
      if (side === 'L' && n === 1) { if (e === 'DELETE') { del('ga.clean', () => { pf.ga.clean = 200; }); return; } set('ga.clean', () => { const v = spd(e); if (v === null) { return false; } pf.ga.clean = v; return true; }); return; }
      if (k >= 0) { if (e === 'DELETE') { del('ga.f' + k, () => { pf.ga.f[k] = d.ga.f[k]; }); return; } set('ga.f' + k, () => { const v = spd(e, true); if (v === null) { return false; } pf.ga.f[k] = v; return true; }); return; }
    }
    c.msg('NO INPUT ALLOWED');
  }
}
