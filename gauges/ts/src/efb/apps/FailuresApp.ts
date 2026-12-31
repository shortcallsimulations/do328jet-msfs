/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - Failures app (v0.47; the author: 'I guess we also need a failures app' - fail now + reset, triggered, random, new types).
// iPad split view: sidebar Active / Armed / Random / History and the system groups; detail lists the failures of a group with Fail /
// Repair and a sheet to arm one on a trigger (minutes, altitude, airspeed).  Catalogue + scheduler: shared/Failures.ts; the systems
// host runs the scheduler (systems/FailLogic.ts).  Immediate failures and repairs are direct L:var writes; arming goes through the
// host's command queue so both iPads see one plan.  The expected crew alerts link to their QRH procedure.
import { CAS_TABLE } from '../../shared/CasTable';
import { Armed, FAILURES, FAIL_GROUPS, FAIL_KEYS, FailCmd, FailDef, FailGroup, FailPlan, RandomCfg, Trig, describe, failDef, isActive, valueFor } from '../../shared/Failures';
import { DOORFAIL } from '../../shared/LVars';
import { ICON } from '../icons';
import { AppDef, Shell } from '../Shell';
import { button, row, section, segmented, stepper, toggle } from '../kit';
import { procsForCas } from '../qrh/model';
import { Scroller, el, onTap, onTapStop, sget, sset, svg } from '../ui';
import { AcPlan, Tint, planLegend } from '../acplan';
import { PlanPart } from '../acplanData';
import { FPINS, FailZone, inZone, partsFor, zoneTitle } from './FailMap';

const num = (n: string): number => { try { return SimVar.GetSimVarValue(n, 'number') as number || 0; } catch (e) { return 0; } };
const setL = (n: string, v: number): void => { try { SimVar.SetSimVarValue(n, 'number', v); } catch (e) { /* preview */ } };
const GROUP_ICON: Record<FailGroup, [keyof typeof ICON, string]> = {                // v1.84: the map's system glyphs
  'Engines': ['engine', 't-orange'], 'Fire': ['flame', 't-red'], 'Electrical': ['bolt', 't-indigo'], 'Fuel': ['fuel', 't-teal'],
  'Hydraulics': ['hyd', 't-blue'], 'Air & Pressurization': ['air', 't-green'], 'Oxygen': ['oxygen', 't-teal'], 'Ice & Rain': ['svcDeice', 't-blue'],
  'Flight Instruments': ['gauge', 't-indigo'], 'Flight Controls': ['yoke', 't-gray'], 'Landing Gear': ['wheel', 't-brown'], 'APU': ['apu', 't-gray'],
  'Doors': ['door', 't-gray'],
};
const ENG_SECT: Record<string, string> = { 'Engines': 'Engine', 'Fire': 'Fire detection', 'Electrical': 'Generator and alternator', 'Air & Pressurization': 'Bleed air' };
const casText = (k: string): string => { const d = CAS_TABLE.find(c => c.k === k); return d ? d.t : k; };
const casLvl = (k: string): string => { const d = CAS_TABLE.find(c => c.k === k); return d ? d.l : 'C'; };

export function failuresApp(side: () => number): AppDef {
  let api: FailApi | null = null;
  return { id: 'failures', name: 'Failures', icon: 'failures', tile: 't-fail', build: (root, shell) => { api = new FailApi(root, shell, side); }, onOpen: () => { if (api) { api.refresh(true); } } };
}

type Page = 'overview' | 'active' | 'armed' | 'random' | 'history' | FailZone;

class FailApi {
  private page: Page = 'overview';
  private back = false;                                             // v1.84: opened from the overview -> '‹ Overview'
  private plan: FailPlan = { n: 0, armed: [], log: [] };
  private planN = -1;
  private act = new Set<string>(); private actKey = '';
  private queue: { s: number; c: FailCmd }[] = [];
  private rnd: RandomCfg = { count: 2, fromMin: 5, toMin: 45, groups: FAIL_GROUPS.filter(g => g !== 'Doors' && g !== 'APU'), air: true };
  private sideRows = new Map<Page, ReturnType<typeof row>>();
  private dTitle: HTMLElement; private dsc: Scroller; private dRight: HTMLElement; private dLeft: HTMLElement;

  constructor(root: HTMLElement, private readonly shell: Shell, private readonly side: () => number) {
    const split = el('div', 'split fail', root);
    const sideEl = el('div', 'side', split); const sideSc = new Scroller(sideEl);
    el('div', 'ltitle side-t', sideSc.inner, 'Failures');
    const s1 = section(sideSc.inner);
    const mk = (l: HTMLElement, p: Page, label: string, icon: keyof typeof ICON, tile: string): void => {
      this.sideRows.set(p, row(l, { label, icon, tile, value: '', tap: () => this.show(p) }));
    };
    mk(s1, 'overview', 'Overview', 'plane', 't-blue'); mk(s1, 'active', 'Active', 'failures', 't-red'); mk(s1, 'armed', 'Armed', 'clock', 't-orange'); mk(s1, 'random', 'Random', 'dice', 't-indigo'); mk(s1, 'history', 'History', 'list', 't-gray');
    const s2 = section(sideSc.inner, 'Systems');
    for (const g of FAIL_GROUPS) { mk(s2, g, g, GROUP_ICON[g][0], GROUP_ICON[g][1]); }
    const s3 = section(sideSc.inner);
    const rr = el('div', 'row tap qs-reset', s3); el('div', 'row-l', rr, 'Reset all failures');
    onTap(rr, () => this.shell.alert('Reset all failures?', 'Repairs every failure and disarms everything armed, including hidden random failures.', [
      { label: 'Cancel' }, { label: 'Reset', bold: true, red: true, run: () => this.resetAll() }]));
    const detail = el('div', 'detail', split);
    const nav = el('div', 'navbar', detail); this.dLeft = el('div', 'nav-l', nav); this.dTitle = el('div', 'nav-title', nav); this.dRight = el('div', 'nav-r', nav);
    this.dsc = new Scroller(el('div', 'pg-body', detail));
    shell.tick(() => this.refresh(false));
    let dk = shell.isDark(); shell.tick(() => { if (dk !== shell.isDark()) { dk = shell.isDark(); if (this.page === 'overview' && shell.isOpen('failures')) { this.show('overview', true); } } });
    this.refresh(true);
    this.show('overview');
  }

  // ------------------------------------------------------------------------------------------------ state
  private active(d: FailDef): boolean { return isActive(d, num(d.lv)); }
  /** 5 Hz: active set (L:vars) and the host's plan (DataStorage, counter first) - redraw only on change */
  public refresh(force: boolean): void {
    const act = FAILURES.filter(d => this.active(d)).map(d => d.id); const key = act.join();
    let changed = key !== this.actKey; this.actKey = key; this.act = new Set(act);
    const raw = sget(FAIL_KEYS.PLAN); const m = /^\{"n":(\d+)/.exec(raw);
    if (m && +m[1] !== this.planN) { try { this.plan = JSON.parse(raw) as FailPlan; this.planN = +m[1]; changed = true; } catch (e) { /* keep */ } }
    if (changed || force) {
      this.paintSide();
      if (this.shell.isOpen('failures')) { const y = this.dsc.pos(); this.show(this.page, true, this.back); this.dsc.set(-y); }
    }
  }
  private paintSide(): void {
    const armedVis = this.plan.armed.filter(a => !a.hidden), hidden = this.plan.armed.filter(a => a.hidden);
    const setV = (p: Page, v: string, cls = ''): void => { const r = this.sideRows.get(p); if (r) { r.set(v, v ? cls : ''); } };
    setV('active', this.act.size ? String(this.act.size) : '', 'badge red');
    setV('armed', armedVis.length ? String(armedVis.length) : '', 'badge orange');
    setV('random', hidden.length ? `${hidden.length} hidden` : '', 'small');
    for (const g of FAIL_GROUPS) { const n = FAILURES.filter(d => d.group === g && this.act.has(d.id)).length; setV(g, n ? String(n) : '', 'badge red'); }
    const pg = this.page === 'eng:L' || this.page === 'eng:R' ? 'overview' : this.page;
    this.sideRows.forEach((r, p) => r.root.classList.toggle('sel', p === pg));
  }
  private send(c: FailCmd): void {
    const s = Math.max(Date.now(), (this.queue.length ? this.queue[this.queue.length - 1].s + 1 : 0));
    this.queue.push({ s, c }); this.queue = this.queue.slice(-8);
    sset(FAIL_KEYS.CMD + this.side(), `${s}|${JSON.stringify(this.queue)}`);
  }
  private fail(d: FailDef, on: boolean): void {
    setL(d.lv, valueFor(d, num(d.lv), on));
    if (on) { this.shell.toast(d.label, 'Failed now', 'warn', { app: 'Failures', icon: 'failures' }); }
    setTimeout(() => this.refresh(true), 120);
  }
  private resetAll(): void {
    const lvs = new Set(FAILURES.filter(d => d.bit === undefined).map(d => d.lv));
    lvs.forEach(lv => setL(lv, 0)); setL(DOORFAIL.SENS, 0); setL(DOORFAIL.SENS2, 0);
    this.send({ op: 'disarmAll' });
    this.shell.toast('All failures reset', 'Repaired and disarmed', 'ok', { app: 'Failures' });
    setTimeout(() => this.refresh(true), 200);
  }

  // ------------------------------------------------------------------------------------------------ pages
  private show(p: Page, keepScroll = false, back = false): void {
    this.page = p; this.back = back && p !== 'overview'; this.paintSide();
    const B = this.dsc.inner; B.innerHTML = ''; if (!keepScroll) { this.dsc.top(); }
    this.dRight.innerHTML = ''; this.dLeft.innerHTML = '';
    if (this.back) { const b = el('div', 'nav-btn back', this.dLeft); b.appendChild(svg(ICON.chevL)); el('span', '', b, 'Overview'); onTap(b, () => this.show('overview')); }
    const title = p === 'overview' ? 'Overview' : p === 'active' ? 'Active' : p === 'armed' ? 'Armed' : p === 'random' ? 'Random Failures' : p === 'history' ? 'History' : zoneTitle(p);
    this.dTitle.textContent = title;
    el('div', 'ltitle', B, title);
    if (p === 'overview') { this.pageOverview(B); } else if (p === 'active') { this.pageActive(B); } else if (p === 'armed') { this.pageArmed(B); } else if (p === 'random') { this.pageRandom(B); }
    else if (p === 'history') { this.pageHistory(B); } else if (p === 'eng:L' || p === 'eng:R') { this.pageEngine(B, p); } else { this.pageGroup(B, p); }
  }

  // ---- v1.84 overview: the aircraft from above, a pin per system (red = failed, orange = armed), the failed parts tinted
  private pageOverview(B: HTMLElement): void {
    const armed = this.plan.armed.filter(a => !a.hidden), hidden = this.plan.armed.length - armed.length;
    const card = el('div', 'acp-card', B);
    const plan = new AcPlan(card, FPINS, () => this.shell.isDark(), (id) => { const p = FPINS.find(x => x.id === id); if (p) { this.show(p.zone, false, true); } });
    const tints: Partial<Record<PlanPart, Tint>> = {};
    for (const a of armed) { const d = failDef(a.id); if (d) { for (const k of partsFor(d)) { tints[k] = 'orange'; } } }
    for (const d of FAILURES) { if (this.act.has(d.id)) { for (const k of partsFor(d)) { tints[k] = 'red'; } } }
    plan.setTints(tints);
    for (const p of FPINS) {
      const ds = FAILURES.filter(d => inZone(d, p.zone));
      const nAct = ds.filter(d => this.act.has(d.id)).length, nArm = armed.filter(a => ds.some(d => d.id === a.id)).length;
      plan.setPin(p.id, nAct ? 'red' : nArm ? 'orange' : 'idle', nAct ? `${nAct} failed` + (nArm ? ` · ${nArm} armed` : '') : nArm ? `${nArm} armed` : '', nAct ? String(nAct) : '');
    }
    plan.paint();
    planLegend(card, [['red', 'Failed'], ['orange', 'Armed'], ['idle', 'Normal']]);
    const st = el('div', 'fo-stats', B);
    const tile = (n: number, label: string, cls: string, p: Page): void => {
      const t = el('div', 'fo-stat ' + cls + (n ? ' on' : ''), st); el('div', 'fo-n', t, String(n)); el('div', 'fo-l', t, label); onTap(t, () => this.show(p));
    };
    tile(this.act.size, 'Failed', 'red', 'active'); tile(armed.length, 'Armed', 'orange', 'armed'); tile(hidden, 'Random', 'indigo', 'random');
    if (this.act.size) {
      const l = section(B, 'Failed now'); FAILURES.filter(d => this.act.has(d.id)).forEach(d => this.failRow(l, d));
    } else {
      el('div', 'list-foot fo-foot', B, 'Tap a system on the aircraft to fail something now or arm it on a trigger (time, altitude, airspeed). Random failures stay hidden until they happen.');
    }
  }
  /** everything mounted on one engine, by system */
  private pageEngine(B: HTMLElement, z: FailZone): void {
    const ds = FAILURES.filter(d => inZone(d, z));
    const gs = FAIL_GROUPS.filter(g => ds.some(d => d.group === g));
    gs.forEach((g, i) => {
      const l = section(B, ENG_SECT[g] || g, i === gs.length - 1 ? 'Fail = now. Tap a failure to arm it on a trigger or to open its QRH procedure.' : undefined);
      ds.filter(d => d.group === g).forEach(d => this.failRow(l, d));
    });
  }

  private failRow(list: HTMLElement, d: FailDef, o: { armed?: Armed } = {}): void {
    const on = this.act.has(d.id);
    const arm = o.armed || this.plan.armed.find(a => a.id === d.id && !a.hidden);
    const r = el('div', 'row tap frow' + (on ? ' on' : ''), list);
    el('div', 'fdot' + (on ? ' red' : arm ? ' orange' : ''), r);
    const lc = el('div', 'row-lc', r); el('div', 'row-l', lc, d.label);
    const sub = el('div', 'row-sub show', lc);
    if (on) { el('span', 'fst red', sub, 'FAILED'); } else if (arm) { el('span', 'fst orange', sub, 'ARMED · ' + describe(arm.trig) + (arm.air ? ' · in flight' : '')); }
    if (d.detail) { el('span', '', sub, d.detail); }
    if (d.cas && d.cas.length) {
      const cs = el('div', 'fcas', lc);
      for (const k of d.cas) { el('span', 'cas-chip l' + casLvl(k), cs, casText(k)); }
    }
    const b = el('div', 'btn small ' + (on ? 'tinted fix' : 'tinted red'), r); el('span', '', b, on ? 'Repair' : 'Fail');
    onTapStop(b, () => this.fail(d, !on));
    onTap(r, () => this.armSheet(d));
  }

  private pageGroup(B: HTMLElement, g: FailGroup): void {
    const l = section(B, '', 'Fail = now. Tap a failure to arm it on a trigger (time, altitude or airspeed) or to open its QRH procedure.');
    for (const d of FAILURES.filter(x => x.group === g)) { this.failRow(l, d); }
  }
  private pageActive(B: HTMLElement): void {
    const act = FAILURES.filter(d => this.act.has(d.id));
    if (!act.length) { this.empty(B, 'failures', 't-red', 'No active failures', 'Fail something from a system group, arm a failure on a trigger, or set up random failures.'); return; }
    const l = section(B); act.forEach(d => this.failRow(l, d));
    const a = el('div', 'actions', B);
    button(a, 'Repair all', { icon: 'wrench' }, () => { act.forEach(d => setL(d.lv, valueFor(d, num(d.lv), false))); setTimeout(() => this.refresh(true), 150); });
  }
  private pageArmed(B: HTMLElement): void {
    const vis = this.plan.armed.filter(a => !a.hidden), hid = this.plan.armed.filter(a => a.hidden);
    if (!vis.length && !hid.length) { this.empty(B, 'clock', 't-orange', 'Nothing armed', 'Open a system group and tap a failure to arm it on a trigger.'); return; }
    if (vis.length) {
      const l = section(B, 'Armed');
      for (const a of vis) {
        const d = failDef(a.id); if (!d) { continue; }
        const r = row(l, { label: d.label, sub: describe(a.trig) + (a.air ? ' · in flight only' : '') });
        const b = el('div', 'btn small tinted red', r.root); el('span', '', b, 'Disarm'); onTapStop(b, () => this.send({ op: 'disarm', uid: a.uid }));
      }
    }
    if (hid.length) {
      const l = section(B, 'Random', 'Hidden until they happen.');
      const r = row(l, { label: `${hid.length} random failure${hid.length > 1 ? 's' : ''}`, sub: 'Systems and times are not shown' });
      const b = el('div', 'btn small tinted red', r.root); el('span', '', b, 'Disarm'); onTapStop(b, () => this.send({ op: 'disarmRandom' }));
    }
    const a = el('div', 'actions', B); button(a, 'Disarm all', { red: true }, () => this.send({ op: 'disarmAll' }));
  }
  private pageRandom(B: HTMLElement): void {
    const c = this.rnd;
    const hid = this.plan.armed.filter(a => a.hidden).length;
    if (hid) {
      const l = section(B, 'Armed'); const r = row(l, { label: `${hid} hidden failure${hid > 1 ? 's' : ''} armed`, sub: 'They will happen at random times in the window you set.' });
      const b = el('div', 'btn small tinted red', r.root); el('span', '', b, 'Disarm'); onTapStop(b, () => this.send({ op: 'disarmRandom' }));
    }
    const l = section(B, 'New random failures', 'Times count from when you arm them, in sim time (pause and sim rate count).');
    const rc = row(l, { label: 'Number of failures', value: String(c.count) }); stepper(rc, (dv) => { c.count = Math.max(1, Math.min(5, c.count + dv)); rc.set(String(c.count)); });
    const rf = row(l, { label: 'Earliest', value: c.fromMin + ' min' }); stepper(rf, (dv) => { c.fromMin = Math.max(0, Math.min(c.toMin, c.fromMin + dv * 5)); rf.set(c.fromMin + ' min'); });
    const rt = row(l, { label: 'Latest', value: c.toMin + ' min' }); stepper(rt, (dv) => { c.toMin = Math.max(c.fromMin, Math.min(300, c.toMin + dv * 5)); rt.set(c.toMin + ' min'); });
    toggle(row(l, { label: 'In flight only', sub: 'A failure that comes due on the ground waits for the take-off' }), () => c.air, (v) => { c.air = v; });
    const l2 = section(B, 'Systems');
    const chips = el('div', 'fchips', l2);
    for (const g of FAIL_GROUPS) {
      const ch = el('div', 'fchip' + (c.groups.indexOf(g) >= 0 ? ' on' : ''), chips, g);
      onTap(ch, () => { const i = c.groups.indexOf(g); if (i >= 0) { c.groups.splice(i, 1); } else { c.groups.push(g); } ch.classList.toggle('on', i < 0); });
    }
    const a = el('div', 'actions', B);
    button(a, 'Arm random failures', { filled: true, icon: 'dice' }, () => {
      if (!c.groups.length) { this.shell.alert('No systems selected', 'Pick at least one system group.', [{ label: 'OK', bold: true }]); return; }
      this.send({ op: 'random', cfg: { ...c, groups: [...c.groups] } });
      this.shell.toast(`${c.count} random failure${c.count > 1 ? 's' : ''} armed`, `Between ${c.fromMin} and ${c.toMin} min`, 'ok', { app: 'Failures', icon: 'dice' });
    });
  }
  private pageHistory(B: HTMLElement): void {
    if (!this.plan.log.length) { this.empty(B, 'list', 't-gray', 'No failures yet', 'Armed and random failures appear here when they happen.'); return; }
    const l = section(B, 'Triggered this flight');
    for (const e of this.plan.log) {
      const d = failDef(e.id); const t = new Date(e.t);
      row(l, { label: d ? d.label : e.id, sub: (e.how === 'random' ? 'Random' : 'Armed') + ' · ' + t.toUTCString().slice(17, 22) + 'Z' });
    }
  }
  private empty(B: HTMLElement, icon: keyof typeof ICON, tile: string, t: string, m: string): void {
    const e = el('div', 'empty small', B); const ic = el('div', 'empty-ico ' + tile, e); ic.appendChild(svg(ICON[icon]));
    el('div', 'empty-t', e, t); el('div', 'empty-m', e, m);
  }

  // ------------------------------------------------------------------------------------------------ arm sheet
  private armSheet(d: FailDef): void {
    let kind: Trig['k'] = 'time'; let min = 10, ft = 10000, kt = 140, up = true, air = !!d.air;
    const qrhProcs = procsForCas((d.cas || []).map(casText));
    this.shell.sheet({
      title: d.label, action: 'Arm',
      build: (body) => {
        if (d.detail) { el('div', 'list-foot fs-detail', body, d.detail); }
        const segW = el('div', 'seg-wrap', body);
        const l = el('div', 'list sheet-list', body);
        const draw = (): void => {
          l.innerHTML = '';
          if (kind === 'time') { const r = row(l, { label: 'After', value: min + ' min' }); stepper(r, (v) => { min = Math.max(1, Math.min(300, min + v * (min >= 30 ? 5 : 1))); r.set(min + ' min'); }); }
          if (kind === 'alt') {
            const r = row(l, { label: 'Altitude', value: ft.toLocaleString('en-US') + ' ft' }); stepper(r, (v) => { ft = Math.max(500, Math.min(37000, ft + v * 500)); r.set(ft.toLocaleString('en-US') + ' ft'); });
            const r2 = el('div', 'row', l); el('div', 'row-l', r2, 'When'); segmented(el('div', 'row-v', r2), ['Climbing', 'Descending'], up ? 0 : 1, (i) => { up = i === 0; });
          }
          if (kind === 'ias') {
            const r = row(l, { label: 'Airspeed', value: kt + ' kt' }); stepper(r, (v) => { kt = Math.max(40, Math.min(330, kt + v * 5)); r.set(kt + ' kt'); });
            const r2 = el('div', 'row', l); el('div', 'row-l', r2, 'When'); segmented(el('div', 'row-v', r2), ['Accelerating', 'Decelerating'], up ? 0 : 1, (i) => { up = i === 0; });
          }
          toggle(row(l, { label: 'In flight only' }), () => air, (v) => { air = v; });
        };
        segmented(segW, ['Time', 'Altitude', 'Airspeed'], 0, (i) => { kind = (['time', 'alt', 'ias'] as Trig['k'][])[i]; draw(); });
        draw();
        if (qrhProcs.length) {
          const q = el('div', 'list sheet-list fs-qrh', body);
          for (const p of qrhProcs.slice(0, 3)) {
            const r = el('div', 'row tap', q); const ic = el('div', 'row-ico t-qrh', r); ic.appendChild(svg(ICON.qrh));
            const lc = el('div', 'row-lc', r); el('div', 'row-l', lc, p.title); el('div', 'row-sub show', lc, 'QRH ' + p.page);
            r.appendChild(svg(ICON.chevR, 'ico chev'));
            onTap(r, () => { this.shell.closeModal(); this.shell.openQrh(p.id); });
          }
        }
      },
      onAction: () => {
        const trig: Trig = kind === 'time' ? { k: 'time', min } : kind === 'alt' ? { k: 'alt', ft, up } : { k: 'ias', kt, up };
        this.send({ op: 'arm', id: d.id, trig, air });
        this.shell.toast(d.label + ' armed', describe(trig) + (air ? ' · in flight' : ''), 'ok', { app: 'Failures', icon: 'clock' });
      },
    });
  }
}
