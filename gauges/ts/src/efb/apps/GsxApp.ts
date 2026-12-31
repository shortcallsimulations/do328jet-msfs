/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - Ground app (v0.49): GSX Pro ground services in the iPad's own look.  Split view: Services (GSX's service board as tiles,
// tap a blue one to request it), GSX Menu (the live GSX menu - questions, operators, gates - tap an option to pick it; text prompts
// and the gate search type through the iPad keyboard), Loading & Doors (what the systems host does with the W&B loadsheet, the fuel
// truck and the doors), Options.  Talks to GSX through its Couatl Remote API v2 (efb/gsx/GsxClient.ts); the loading / fuel / door
// automation is the systems host's (systems/GsxLogic.ts, GSX L:vars only).  All drawing is ours; the only GSX artwork shown is the
// menu-option icons GSX itself sends with each menu (manual §8.2, §14).
import { GS, GSXL, GSXV, GSX_DOORS, GSX_KEYS, GsxCfg, GsxMenu, GsxPrompt, GsxService, GsxStartup, REFUEL_GPM, makePlan, planKey, readGsxCfg, svcClass, svcLabel } from '../../shared/Gsx';
import { seatCount } from '../../shared/Wb';
import { GsxClient, gsxError } from '../gsx/GsxClient';
import { ICON } from '../icons';
import { AppDef, Shell } from '../Shell';
import { button, row, section, segmented, stepper, toggle } from '../kit';
import { FUEL_KEYS, FuelCfg, REFUEL_DOOR, REFUEL_STATE_TEXT, RF, readFuelCfg } from '../../shared/Fuel';
import { refuelPanel } from './RefuelPanel';
import { AIR, FUEL, OXY } from '../../shared/LVars';
import { GSE, GSE_BLOCK_TEXT, extAcAvail, extAcInUse, extDcAvail, extDcInUse, gseBlock } from '../../shared/Gse';
import { MX_BLOCK_SHORT, MX_BLOCK_TEXT, MX_LIST, MxDef, mxBlock, mxState } from '../../shared/Mx';
import { STATE } from '../state';
import { Scroller, el, onTap, onTapStop, sget, sset, svg } from '../ui';
import { AcPlan, planLegend } from '../acplan';
import { GItem, GLOCS, GLoc, doorMarks, doorPct, doorText, locState, locSvcs, mapped, mxTints } from './GroundMap';

const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };
const setL = (n: string, v: number): void => { try { SimVar.SetSimVarValue(n, 'number', v); } catch (e) { /* preview */ } };
const SVC_ICON: Record<string, keyof typeof ICON> = {
  boarding: 'svcBoard', deboarding: 'svcDeboard', catering: 'svcCater', refueling: 'fuel', refuel: 'fuel', departure: 'svcPush', pushback: 'svcPush',
  operatejetways: 'svcJetway', jetway: 'svcJetway', jetways: 'svcJetway', operatestairs: 'svcStairs', stairs: 'svcStairs', gpu: 'svcGpu',
  deice: 'svcDeice', water: 'svcWater', lavatory: 'svcLav', cleaning: 'svcClean',
};
const svcIcon = (s: GsxService): keyof typeof ICON => SVC_ICON[(s.icon || s.id || '').toLowerCase()] || 'ground';
const DOOR_EXT = 'L:DO328_DOOR_EXT_AIR', DOOR_LP = 'L:DO328_DOOR_LP_AIR';   // shared/Doors.ts (HP / LP ground air access panels)
const PAGE_ICO: Record<string, [keyof typeof ICON, string]> = { loading: ['door', 't-orange'], refuel: ['fuel', 't-green'], air: ['oxygen', 't-teal'], maint: ['wrench', 't-indigo'] };
const FUEL_TEXT = ['Waiting for a refuelling request', 'Waiting for the fuel truck', 'Refuelling through the aircraft panel', 'Refuelling complete',
  'Nothing to load (no preselect, or the tanks already hold it)', 'Stopped - refuel valve fault'];

export function gsxApp(): AppDef {
  let api: GsxApp | null = null;
  return { id: 'ground', name: 'Ground', icon: 'ground', tile: 't-gnd', build: (root, shell) => { api = new GsxApp(root, shell); }, onOpen: () => { if (api) { api.opened(); } } };
}

type Page = 'services' | 'menu' | 'loading' | 'refuel' | 'air' | 'maint' | 'options';

class GsxApp {
  private cfg: GsxCfg; private cfgRaw = '';
  private readonly client: GsxClient;
  private page: Page = 'services';
  private sideRows = new Map<Page, ReturnType<typeof row>>();
  private stRow: ReturnType<typeof row>; private stIco: HTMLElement;
  private dTitle: HTMLElement; private dRight: HTMLElement; private dsc: Scroller;
  private painted = -1; private live: (() => void)[] = [];
  private lastMsg = ''; private menuWas = false; private promptGen = -1; private promptOpen = -1;
  private searchSession = -1; private searchText = ''; private searchEl: HTMLElement | null = null;
  private lastPlan = ''; private handlerFixed = false;
  private mxCmd: number[] = MX_LIST.map(() => -1);                 // v0.56: last seen maintenance commands (auto-close notice)
  private gsel = 'main';                                            // v1.84: selected point on the servicing map

  constructor(root: HTMLElement, private readonly shell: Shell) {
    this.cfg = this.readCfg();
    this.client = new GsxClient(() => this.cfg.port, () => this.cfg.on, () => num(GSXV.COUATL) > 0.5 || shell.isOpen('ground'));
    const split = el('div', 'split gsx', root);
    const sideEl = el('div', 'side', split); const sideSc = new Scroller(sideEl);
    el('div', 'ltitle side-t', sideSc.inner, 'Ground');
    const s0 = section(sideSc.inner);
    this.stRow = row(s0, { label: 'GSX', sub: 'Not connected' }); this.stRow.sub.style.display = 'block';
    this.stIco = el('div', 'row-ico t-gray', this.stRow.root); this.stRow.root.insertBefore(this.stIco, this.stRow.root.firstChild);
    this.stIco.appendChild(svg(ICON.ground));
    const s1 = section(sideSc.inner);
    const mk = (l: HTMLElement, p: Page, label: string, icon: keyof typeof ICON, tile: string): void => {
      this.sideRows.set(p, row(l, { label, icon, tile, value: '', tap: () => this.show(p) }));
    };
    mk(s1, 'services', 'Services', 'ground', 't-gnd'); mk(s1, 'menu', 'GSX Menu', 'list', 't-blue');
    mk(s1, 'loading', 'Loading & Doors', 'door', 't-orange'); mk(s1, 'refuel', 'Refuel', 'fuel', 't-green');
    mk(s1, 'air', 'Air & Oxygen', 'oxygen', 't-teal');
    mk(s1, 'maint', 'Maintenance', 'wrench', 't-indigo');
    mk(s1, 'options', 'Options', 'settings', 't-gray');
    const s2 = section(sideSc.inner, 'GSX');
    row(s2, { label: 'Reload SimBrief', icon: 'refresh', tile: 't-sb', tap: () => this.run('command.run', { command: 'RELOAD_SIMBRIEF' }, 'SimBrief flight plan reloaded in GSX') });
    row(s2, { label: 'Restart GSX', icon: 'power', tile: 't-red', tap: () => this.shell.alert('Restart GSX?', 'Restarts the GSX engine (Couatl). Services in progress stop and GSX reloads the airport.', [
      { label: 'Cancel' }, { label: 'Restart', bold: true, red: true, run: () => this.run('command.run', { command: 'RESTART_COUATL' }, 'GSX is restarting') }]) });
    const detail = el('div', 'detail', split);
    const nav = el('div', 'navbar', detail); el('div', 'nav-l', nav); this.dTitle = el('div', 'nav-title', nav); this.dRight = el('div', 'nav-r', nav);
    this.dsc = new Scroller(el('div', 'pg-body', detail));
    this.client.on((k) => this.changed(k));
    STATE.on(() => this.writePlan()); this.writePlan();
    shell.tick(() => this.tick());
    this.show('services');
  }

  // ------------------------------------------------------------------------------------------------ settings / plan
  private readCfg(): GsxCfg { this.cfgRaw = sget(GSX_KEYS.CFG); return readGsxCfg(this.cfgRaw); }
  private saveCfg(p: Partial<GsxCfg>): void {
    this.cfg = { ...this.cfg, ...p }; this.cfgRaw = JSON.stringify(this.cfg); sset(GSX_KEYS.CFG, this.cfgRaw);
    if (p.port !== undefined || p.on !== undefined) { this.client.close(); this.client.kick(); }
  }
  /** the W&B loadsheet as the host's boarding plan (written only when it changes; both iPads write the same content) */
  private writePlan(): void {
    const p = makePlan(STATE.load), k = planKey(p);
    if (k !== this.lastPlan) { this.lastPlan = k; sset(GSX_KEYS.PLAN, JSON.stringify(p)); }
  }
  public opened(): void { this.client.kick(); this.painted = -1; this.show(this.page, true); }

  // ------------------------------------------------------------------------------------------------ 5 Hz
  private tick(): void {
    const raw = sget(GSX_KEYS.CFG); if (raw !== this.cfgRaw) { this.cfg = readGsxCfg(raw); this.cfgRaw = raw; }
    this.client.tick();
    this.paintSide(); this.mxWatch();
    const open = this.shell.isOpen('ground');
    if (open && this.painted !== this.client.rev && this.page !== 'loading' && this.page !== 'refuel' && this.page !== 'air' && this.page !== 'maint' && this.page !== 'options') { this.show(this.page, true); }
    if (open) { for (const f of this.live) { try { f(); } catch (e) { /* keep */ } } }
  }
  /** store changes: banners, following GSX's menu and prompts, the aircraft refuelling flag */
  private changed(k: string): void {
    const st = this.client.state, open = this.shell.isOpen('ground');
    if (k === 'message' || k === '*') {
      const m = st.message; const t = m && m.visible ? m.text : '';
      if (t && t !== this.lastMsg && this.cfg.banners && (!open || this.page !== 'services')) {
        this.shell.toast('GSX', t, 'info', { app: 'Ground', icon: 'ground', ms: 5000, tap: () => { this.shell.openApp('ground'); this.show('services'); } });
      }
      this.lastMsg = t;
    }
    if (k === 'menuShown' || k === 'menu' || k === '*') {
      const shown = this.menuShown();
      if (shown && !this.menuWas && this.cfg.follow) {
        if (open) { if (this.page !== 'menu') { this.show('menu'); } }
        else if (this.cfg.banners) {
          const m = st.menu as GsxMenu | undefined;
          this.shell.toast('GSX is asking', m && m.title ? m.title : 'Open the GSX menu', 'info', { app: 'Ground', icon: 'list', ms: 6000, tap: () => { this.shell.openApp('ground'); this.show('menu'); } });
        }
      }
      this.menuWas = shown;
    }
    if (k === 'prompt' || k === '*') { this.promptChanged(); }
    if (k === 'handlerData' || k === '*') { this.fixRefuelHandler(); }
    if (k === 'conn' && this.client.conn !== 'open') { this.menuWas = false; this.handlerFixed = false; }
  }
  /** our fuel comes through the aircraft's own refuel panel: make GSX skip the sim's fuel dialog even with an old user gsx.cfg */
  private fixRefuelHandler(): void {
    const hd = this.client.state.handlerData, ac = hd && hd.aircraft ? hd.aircraft : null;
    if (!ac) { this.handlerFixed = false; return; }
    if (this.cfg.fuel && ac.refueling === true && !this.handlerFixed) {
      this.handlerFixed = true;
      void this.client.cmd('handler.set', { target: 'aircraft', name: 'refueling', value: false });
    }
  }
  private menuShown(): boolean { const m = this.client.state.menu as GsxMenu | undefined; return !!this.client.state.menuShown && !!m && Array.isArray(m.entries) && m.entries.length > 0; }
  private online(): boolean { return this.client.conn === 'open'; }
  private run(verb: string, args: Record<string, unknown>, okText = ''): void {
    void this.client.cmd(verb, args).then((r) => {
      if (!r.ok) { this.shell.toast('GSX', gsxError(r.error ? r.error.code : 'internal'), 'warn', { app: 'Ground', icon: 'ground' }); }
      else if (okText) { this.shell.toast('GSX', okText, 'ok', { app: 'Ground', icon: 'ground' }); }
    });
  }

  // ------------------------------------------------------------------------------------------------ sidebar
  private paintSide(): void {
    const c = this.client, st = c.state;
    let tile = 't-gray', sub = 'Not connected';
    if (!this.cfg.on) { sub = 'Off (Options)'; }
    else if (c.conn === 'connecting') { sub = 'Connecting…'; }
    else if (c.conn === 'open' && (c.restarting || (st.startup && st.startup.active))) { tile = 't-orange'; sub = c.restarting ? 'Restarting…' : 'Starting…'; }
    else if (c.conn === 'open' && !c.gsxRunning) { tile = 't-orange'; sub = 'Connected · GSX not running'; }
    else if (c.conn === 'open') { tile = 't-green'; sub = this.where() || 'Connected'; }
    this.stIco.className = 'row-ico ' + tile; this.stRow.sub.textContent = sub;
    const setV = (p: Page, v: string, cls = ''): void => { const r = this.sideRows.get(p); if (r) { r.set(v, v ? cls : ''); } };
    const svcs = (st.services || []) as GsxService[];
    const act = svcs.filter(s => svcClass(s) === 'active' || svcClass(s) === 'waiting').length;
    setV('services', this.online() && act ? String(act) : '', 'badge orange');
    setV('menu', this.online() && this.menuShown() ? '1' : '', 'badge red');
    const fp = Math.round(num(GSXL.FUELING)), wait = GSX_DOORS.some(d => num(d.v) > 0.5);
    setV('loading', fp === 2 || wait ? '!' : '', 'badge orange');
    const nMx = MX_LIST.filter(d => mxState(d).open).length; setV('maint', nMx ? String(nMx) : '', 'badge orange');
    this.sideRows.forEach((r, p) => r.root.classList.toggle('sel', p === this.page));
  }
  private where(): string {
    const st = this.client.state; const ap = st.airport as { icao?: string; name?: string } | string | undefined;
    const icao = typeof ap === 'string' ? ap : ap && ap.icao ? ap.icao : '';
    const pk = typeof st.parking === 'string' ? st.parking : '';
    return [icao, pk].filter(x => x).join(' · ');
  }

  // ------------------------------------------------------------------------------------------------ pages
  private show(p: Page, keep = false): void {
    if (p !== this.page) { keep = false; }
    this.page = p; this.paintSide(); this.painted = this.client.rev; this.live = []; this.searchEl = null;
    const y = this.dsc.pos(); const B = this.dsc.inner; B.innerHTML = ''; this.dRight.innerHTML = '';
    const title = p === 'services' ? 'Ground Services' : p === 'menu' ? 'GSX Menu' : p === 'loading' ? 'Loading & Doors' : p === 'refuel' ? 'Refuel' : p === 'air' ? 'Air & Oxygen' : p === 'maint' ? 'Maintenance' : 'Options';
    this.dTitle.textContent = title; el('div', 'ltitle', B, title);
    if (p === 'services') { this.pageServices(B); } else if (p === 'menu') { this.pageMenu(B); } else if (p === 'loading') { this.pageLoading(B); }
    else if (p === 'refuel') { this.pageRefuel(B); } else if (p === 'air') { this.pageAir(B); } else if (p === 'maint') { this.pageMaint(B); } else { this.pageOptions(B); }
    if (keep) { this.dsc.set(-y); } else { this.dsc.top(); }
  }

  /** not connected / GSX not up / booting: an explanation instead of dead controls */
  private offline(B: HTMLElement, compact = false): boolean {
    const c = this.client, st = c.state;
    const su = st.startup as GsxStartup | undefined;
    if (c.conn === 'open' && (c.restarting || (su && su.active))) {
      const card = el('div', 'gs-boot', B); el('div', 'gs-boot-t', card, c.restarting ? 'Restarting GSX…' : 'Starting GSX…');
      for (const b of (su && su.bars) || []) {
        const r = el('div', 'gs-bar-row', card); el('div', 'gs-bar-l', r, b.label);
        const tr = el('div', 'gs-bar', r); const f = el('div', 'gs-bar-f', tr); f.style.width = Math.max(0, Math.min(100, b.progress)) + '%';
      }
      return true;
    }
    if (c.conn === 'open' && c.gsxRunning) { return false; }
    if (compact) {                                                   // v1.84 map page: one strip, the aircraft's own points still work
      const e = el('div', 'gs-off', B); const ic = el('div', 'row-ico t-gnd', e); ic.appendChild(svg(ICON.ground));
      const tc = el('div', 'gs-off-tc', e);
      const t = !this.cfg.on ? ['GSX is switched off', 'Doors, carts and panels below work without it.']
        : c.conn === 'open' ? ['GSX isn’t running yet', 'It starts once the aircraft is loaded at an airport.']
        : [c.conn === 'connecting' ? 'Connecting to GSX…' : 'GSX isn’t connected', `Start GSX Pro with its Remote control server on (port ${this.cfg.port}).`];
      el('div', 'gs-off-t', tc, t[0]); el('div', 'gs-off-m', tc, t[1]);
      if (!this.cfg.on) { const b = el('div', 'btn tinted small', e); el('span', '', b, 'Options'); onTap(b, () => this.show('options')); }
      else if (c.conn !== 'open') { const b = el('div', 'btn tinted small', e); el('span', '', b, 'Try Again'); onTap(b, () => { this.client.kick(); this.shell.toast('GSX', 'Connecting…', 'info', { app: 'Ground', icon: 'ground', ms: 1500 }); }); }
      return true;
    }
    const e = el('div', 'empty small', B); const ic = el('div', 'empty-ico t-gnd', e); ic.appendChild(svg(ICON.ground));
    if (!this.cfg.on) {
      el('div', 'empty-t', e, 'GSX is switched off'); el('div', 'empty-m', e, 'Turn on “Connect to GSX” in Options to request ground services from this iPad.');
      button(e, 'Options', { filled: true, icon: 'settings' }, () => this.show('options'));
    } else if (c.conn === 'open') {
      el('div', 'empty-t', e, 'GSX isn’t running'); el('div', 'empty-m', e, 'GSX is connected but not active in this flight yet. It starts once the aircraft is loaded at an airport.');
    } else {
      el('div', 'empty-t', e, c.conn === 'connecting' ? 'Connecting to GSX…' : 'GSX isn’t connected');
      el('div', 'empty-m', e, `Start GSX Pro (Couatl). In the GSX settings, the Remote control server must be on; this iPad looks for it on port ${this.cfg.port}.`);
      button(e, 'Try Again', { filled: true, icon: 'refresh' }, () => { this.client.kick(); this.shell.toast('GSX', 'Connecting…', 'info', { app: 'Ground', icon: 'ground', ms: 1500 }); });
    }
    return true;
  }

  // ---- v1.84 servicing map (the author: "less like settings and more like a graphic"): our aircraft from above with its service points; tap
  // a point for its services, doors, carts and panels.  GSX services that have no place on the drawing are listed below it.
  private pageServices(B: HTMLElement): void {
    this.dRight.innerHTML = '';
    const c = this.client, st = c.state, up = this.online() && c.gsxRunning;
    if (!this.offline(B, true)) {
      const w = this.where(); if (w) { el('div', 'gs-where', B, w); }
      const m = st.message; if (m && m.visible && m.text) { const mc = el('div', 'gs-msg', B); mc.appendChild(svg(ICON.info)); el('div', 'gs-msg-t', mc, m.text); }
    }
    const svcs = up ? ((st.services || []) as GsxService[]).filter(s => s.state !== 'unknown') : [];
    const card = el('div', 'acp-card', B);
    const plan = new AcPlan(card, GLOCS, () => this.shell.isDark(), (id) => { this.gsel = id; this.show('services', true); });
    plan.select(this.gsel);
    planLegend(card, [['blue', 'Request'], ['orange', 'Busy · open'], ['yellow', 'Needs you'], ['green', 'Done · on']]);
    const loc = GLOCS.find(l => l.id === this.gsel) || GLOCS[2];
    this.locCard(B, loc, svcs, up);
    const other = svcs.filter(s => !mapped(s));
    if (other.length) { const l = section(B, 'More GSX services'); other.forEach(s => this.svcRow(l, s)); }
    const paint = (): void => { for (const l of GLOCS) { const r = locState(l, svcs, up); plan.setPin(l.id, r.st, r.sub); } plan.setTints(mxTints()); plan.setMarks(doorMarks()); plan.paint(); };
    this.live.push(paint); paint();
  }
  /** the selected point: header in its state colour, then one row per service / door / cart / panel */
  private locCard(B: HTMLElement, loc: GLoc, svcs: GsxService[], up: boolean): void {
    const hd = el('div', 'gs-loc p-idle', B); const ic = el('div', 'gs-loc-ic', hd); ic.appendChild(svg(ICON[loc.icon]));
    const tc = el('div', 'gs-loc-tc', hd); el('div', 'gs-loc-t', tc, loc.label); const ts = el('div', 'gs-loc-s', tc);
    const l = section(B, '', loc.foot);
    const gnd = (): boolean => num('SIM ON GROUND', 'bool') > 0.5;
    let gsxRow = false;
    const ups: (() => void)[] = [];
    for (const it of loc.items) { const u = this.locItem(l, loc, it, svcs, up, gnd, gsxRow); if (it.k === 'svc') { gsxRow = true; } if (u) { ups.push(u); } }
    const WORD: Record<string, string> = { blue: 'Ready to request', orange: 'In progress', yellow: 'Waiting for you', green: 'Done', idle: 'Nothing going on', off: up ? 'Not offered here' : 'Needs GSX' };
    const upd = (): void => {
      const r = locState(loc, svcs, up), cls = 'gs-loc p-' + r.st;
      if (hd.className !== cls) { hd.className = cls; }
      const t = r.sub || WORD[r.st] || ''; if (ts.textContent !== t) { ts.textContent = t; }
      for (const f of ups) { f(); }
    };
    this.live.push(upd); upd();
  }
  private locItem(l: HTMLElement, loc: GLoc, it: GItem, svcs: GsxService[], up: boolean, gnd: () => boolean, gsxShown: boolean): (() => void) | null {
    if (it.k === 'svc') {
      const ss = locSvcs({ ...loc, items: [it] }, svcs);
      if (!up) {
        const why = !this.cfg.on ? 'GSX is switched off (Options)' : this.client.conn === 'open' ? 'GSX isn’t running yet' : 'GSX isn’t connected';
        if (!gsxShown) { row(l, { label: 'GSX services', sub: why, icon: 'ground', tile: 't-gray', cls: 'gs-dim' }); } return null;
      }
      if (!ss.length) { if (!gsxShown) { row(l, { label: 'GSX', sub: 'Not offered at this parking', icon: 'ground', tile: 't-gray', cls: 'gs-dim' }); } return null; }
      ss.forEach(s => this.svcRow(l, s)); return null;
    }
    if (it.k === 'door') {
      const d = GSX_DOORS[it.i], r = row(l, { label: d.label, sub: '', icon: 'door', tile: 't-orange' });
      const paint = toggle(r, () => doorPct(it.i) > 50, () => this.toggleDoor(it.i));
      return () => {
        const p = doorPct(it.i), w = num(d.v) > 0.5; r.set(doorText(p), p > 2 ? 'orange' : '');
        r.sub.textContent = w ? 'GSX is waiting for this door' : ''; r.sub.style.display = w ? 'block' : 'none'; paint();
      };
    }
    if (it.k === 'air' && it.cart) {                                // v1.99G / GH: a ground-air cart (model) with its access panel
      const cart = it.cart, lv = it.lv;
      const r = row(l, { label: it.label, sub: it.sub, icon: 'air', tile: 't-teal' });
      const paint = toggle(r, () => this.cartShown(cart, lv), (v) => this.cartSet(v, it.label, cart, lv));
      return () => {
        const open = num(lv) > 50, c = num(cart) > 0.5 && open;
        r.set(c ? 'Connected' : open ? 'Panel open' : '', c ? 'green' : 'orange'); paint();
      };
    }
    if (it.k === 'air') {
      const r = row(l, { label: it.label, sub: it.sub, icon: 'air', tile: 't-teal' });
      const paint = toggle(r, () => num(it.lv) > 50, (v) => {
        if (gnd() || !v) { setL(it.lv, v ? 100 : 0); } else { this.shell.toast(it.label, 'On the ground only', 'warn', { app: 'Ground', icon: 'ground', ms: 2000 }); }
      });
      return () => { r.set(num(it.lv) > 50 ? 'Connected' : '', 'green'); paint(); };
    }
    if (it.k === 'cart') {                                            // v1.99G: our GPU model (shared/Gse.ts)
      const r = row(l, { label: it.label, sub: it.sub, icon: 'svcGpu', tile: 't-indigo' });
      const paint = toggle(r, () => num(it.lv) > 0.5, (v) => {
        const why = gseBlock();
        if (v && why) { this.shell.toast(it.label, GSE_BLOCK_TEXT[why], 'warn', { app: 'Ground', icon: 'ground', ms: 2000 }); return; }
        setL(it.lv, v ? 1 : 0);
      });
      return () => { r.set(num(it.lv) > 0.5 ? 'Parked' : '', 'green'); paint(); };
    }
    if (it.k === 'mx') {
      const d = MX_LIST.find(m => m.id === it.id); if (!d) { return null; }
      const ico: [keyof typeof ICON, string] = d.id.indexOf('COWL') === 0 ? ['wrench', 't-indigo'] : d.id.indexOf('OIL') === 0 ? ['wrench', 't-brown'] : d.id.indexOf('O2') === 0 ? ['oxygen', 't-teal'] : ['door', 't-gray'];
      const r = row(l, { label: d.label, sub: d.sub, icon: ico[0], tile: ico[1] });
      const paint = toggle(r, () => num(d.cmd) > 0.5, (v) => this.mxSet(d, v));
      return () => { const s = mxState(d), why = mxBlock(d); r.set(s.open || s.moving ? s.text : why ? MX_BLOCK_SHORT[why] : '', s.open || s.moving ? 'orange' : ''); paint(); };
    }
    if (it.k === 'ext') {
      const r = row(l, { label: 'External power', sub: 'GPU on the LH nose receptacle - EXT PWR on the overhead', icon: 'svcGpu', tile: 't-indigo' });
      return () => {
        const on = extDcInUse(), av = extDcAvail();                    // v1.99G2: either source (our GPU or the sim's / GSX's)
        r.set(on ? 'In use' : av ? 'Connected' : 'Not connected', on || av ? 'green' : '');
      };
    }
    if (it.k === 'extac') {                                            // v1.99GA: AC external power (plug 1XD) - only after EXT DC (TMJ 11.2)
      const r = row(l, { label: 'AC external power', sub: '115 V 400 Hz from the GPU - EXT AC on the overhead, after EXT DC', icon: 'svcGpu', tile: 't-indigo' });
      return () => {
        const on = extAcInUse(), av = extAcAvail(), dc = extDcInUse();
        r.set(on ? 'In use' : av && dc ? 'Available' : av ? 'After EXT DC' : 'Not connected', on || (av && dc) ? 'green' : '');
      };
    }
    if (it.k === 'fuel') {
      const r = row(l, { label: 'Fuel on board', sub: '', icon: 'fuel', tile: 't-green' }); r.sub.style.display = 'block';
      return () => {
        const ob = ['FEED_L', 'OUTER_L', 'INNER_L', 'FEED_R', 'OUTER_R', 'INNER_R'].reduce((a, k) => a + num('L:DO328_FUEL_Q_' + k), 0), ps = num(FUEL.PRESEL);
        const rs = Math.round(num(RF.STATE)), t = `Preselect ${ps > 0 ? STATE.w(ps) : 'none'} · ${REFUEL_STATE_TEXT[rs] || '—'}`;
        r.set(STATE.w(ob), rs >= 2 && rs <= 5 ? 'orange' : rs === 6 ? 'green' : rs === 7 || rs === 10 ? 'red' : '');
        if (r.sub.textContent !== t) { r.sub.textContent = t; }
      };
    }
    if (it.k === 'oxy') {
      const r = row(l, { label: 'Oxygen bottles', icon: 'oxygen', tile: 't-teal' });
      const b = el('div', 'btn tinted small', r.root); el('span', '', b, 'Service');
      onTapStop(b, () => { setL(OXY.SERVICE, 1); this.shell.toast('Oxygen', 'Bottles serviced to 100 %, passenger masks restowed', 'info', { app: 'Ground', icon: 'oxygen', ms: 3000 }); });
      return () => {
        const q1 = Math.round(num(OXY.QTY_1)), q2 = Math.round(num(OXY.QTY_2));
        r.set(`${q1} % · ${q2} %`, q1 < 80 || q2 < 80 ? 'orange' : ''); b.style.display = gnd() ? '' : 'none';
      };
    }
    if (it.k === 'page') {
      const ic = PAGE_ICO[it.p] || ['list', 't-gray'];
      row(l, { label: it.label, icon: ic[0], tile: ic[1], chevron: true, tap: () => this.show(it.p as Page) });
    }
    return null;
  }
  /** one GSX service: state colour, progress, tap = request (or its details) */
  private svcRow(list: HTMLElement, s: GsxService): void {
    const cls = svcClass(s), r = el('div', 'row tap gs-svc ' + cls, list);
    const ic = el('div', 'row-ico gs-sic', r); ic.appendChild(svg(ICON[svcIcon(s)]));
    const lc = el('div', 'row-lc', r); el('div', 'row-l', lc, s.displayName || s.id);
    const active = cls === 'active' || cls === 'waiting';
    const sub = active ? (s.progressText || s.stateText || '') : (s.operator || (cls === 'avail' ? 'Tap to request' : ''));
    if (sub) { el('div', 'row-sub show', lc, sub); }
    if (active && s.progress && s.progress.total > 0) {
      const tr = el('div', 'gs-bar wide', lc); const f = el('div', 'gs-bar-f', tr); f.style.width = Math.min(100, 100 * s.progress.current / s.progress.total) + '%';
    }
    el('div', 'gs-chip', r, svcLabel(s));
    onTap(r, () => {
      if (s.canTrigger) {
        this.shell.toast(s.displayName, 'Requested from GSX', 'ok', { app: 'Ground', icon: svcIcon(s), ms: 2000 });
        this.run('service.trigger', { service: s.id });
      } else { this.svcSheet(s); }
    });
  }
  private svcSheet(s: GsxService): void {
    this.shell.sheet({ title: s.displayName || s.id, action: 'Done', build: (b) => {
      const l = section(b);
      row(l, { label: 'State', value: svcLabel(s) + (s.stateText && s.stateText !== svcLabel(s) ? ` · ${s.stateText}` : '') });
      if (s.operator) { row(l, { label: 'Operator', value: s.operator }); }
      if (s.progressText) { row(l, { label: 'Progress', value: s.progressText }); }
      if (s.statusText) { const sl = section(b, 'GSX status'); for (const ln of s.statusText.split('\n').filter(x => x.trim())) { row(sl, { label: ln }); } }
      el('div', 'list-foot fs-detail', b, s.canTrigger ? '' : 'GSX can’t start this service right now (it may need another service first, or it isn’t offered at this parking).');
    } });
  }

  // ---- GSX menu mirror
  private pageMenu(B: HTMLElement): void {
    const st = this.client.state, shown = this.menuShown();
    if (this.online() && this.client.gsxRunning) {
      const nb = el('div', 'nav-btn bold', this.dRight, shown ? 'Close' : 'Open');
      onTap(nb, () => this.run(shown ? 'menu.close' : 'menu.open', {}));
    }
    if (this.offline(B)) { return; }
    const m = st.menu as GsxMenu | undefined;
    if (!shown || !m) {
      const e = el('div', 'empty small', B); const ic = el('div', 'empty-ico t-blue', e); ic.appendChild(svg(ICON.list));
      el('div', 'empty-t', e, 'No GSX menu open'); el('div', 'empty-m', e, 'GSX asks its questions here - operators, gates, pushback directions. Open the GSX menu to see every option.');
      button(e, 'Open GSX Menu', { filled: true, icon: 'list' }, () => this.run('menu.open', {}));
      return;
    }
    const hd = el('div', 'gs-mh', B); el('div', 'gs-mh-t', hd, m.title || 'GSX'); if (m.subtitle) { el('div', 'gs-mh-s', hd, m.subtitle); }
    const search = st.search;
    if (search && search.active) {
      if (search.session !== this.searchSession) { this.searchSession = search.session; this.searchText = ''; }
      const sr = el('div', 'gs-search', B); const f = el('div', 'sfield', sr); f.appendChild(svg(ICON.search, 'ico s-ico'));
      this.searchEl = el('div', 's-txt' + (this.searchText ? '' : ' ph'), f, this.searchText || 'Search parking');
      onTap(sr, () => this.searchKb());
    }
    if (m.document) { el('div', 'list-foot gs-foot', B, 'This GSX page carries a document (invoice or price list) - open it in the GSX panel to read it.'); }
    const l = el('div', 'list gs-menu', B);
    m.entries.forEach((t, i) => {
      const dis = !!(m.disabled && m.disabled[i]);
      const r = el('div', 'row tap gs-opt' + (dis ? ' dis' : ''), l);
      el('div', 'gs-key', r, i < 9 ? String(i + 1) : i === 9 ? '0' : String.fromCharCode(65 + i - 10));
      const src = (m.icons && m.icons[i]) || (m.iconsSvg && m.iconsSvg[i]) || '';
      if (src) { const im = el('img', 'gs-oi' + (m.iconWide && m.iconWide[i] ? ' wide' : ''), r); im.src = src; }
      el('div', 'row-l', el('div', 'row-lc', r), t);
      onTap(r, () => { if (dis) { this.shell.toast('GSX', 'That option is greyed out', 'warn', { app: 'Ground', icon: 'list', ms: 1800 }); return; } this.run('menu.pick', { index: i }); });
    });
    el('div', 'list-foot gs-foot', B, 'Your choice goes to GSX exactly as if you picked it in the GSX panel.');
  }
  private searchKb(): void {
    const send = (): void => { if (this.searchEl) { this.searchEl.textContent = this.searchText || 'Search parking'; this.searchEl.className = 's-txt' + (this.searchText ? '' : ' ph'); } void this.client.cmd('menu.search', { text: this.searchText }); };
    this.shell.kb.show({ key: (k) => { this.searchText += k; send(); }, back: () => { this.searchText = this.searchText.slice(0, -1); send(); }, enter: () => this.shell.kb.hide(), hide: () => { /* keep */ } });
  }
  /** GSX free-text questions (name a saved position ...) -> the iPad's prompt sheet */
  private promptChanged(): void {
    const p = this.client.state.prompt as GsxPrompt | null | undefined;
    if (!p) { if (this.promptOpen >= 0) { this.promptOpen = -1; this.shell.kb.hide(); this.shell.closeModal(); } return; }
    if (p.gen === this.promptGen) { return; }
    this.promptGen = p.gen;
    const ask = (): void => {
      this.promptOpen = p.gen;
      this.shell.prompt({ title: p.title || 'GSX', label: p.description || 'Text', value: p.default || '', save: 'OK', max: p.maxLength || 64,
        onSave: (v) => { this.promptOpen = -1; void this.client.cmd('input.submit', { gen: p.gen, text: v }); },
        onCancel: () => { this.promptOpen = -1; void this.client.cmd('input.cancel', { gen: p.gen }); } });
    };
    if (this.shell.isOpen('ground')) { ask(); }
    else { this.shell.toast('GSX needs an answer', p.title || p.description || 'Tap to answer', 'info', { app: 'Ground', icon: 'ground', ms: 8000, tap: () => { this.shell.openApp('ground'); ask(); } }); }
  }

  // ---- loading, fuel and doors (systems host)
  private pageLoading(B: HTMLElement): void {
    const plan = makePlan(STATE.load), pw = plan.paxWt || 190;
    const stLb = (i: number): number => num(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds');
    // passengers
    const lp = section(B, 'Passengers', this.cfg.payload ? 'From the W&B loadsheet. While GSX boards or deboards, the cabin payload follows its passenger count.' : 'Payload sync is off - GSX boards its own count and the payload stations stay as set.');
    row(lp, { label: 'Loadsheet', value: `${plan.pax} / ${seatCount(STATE.load.layout)}` });
    const rOn = row(lp, { label: 'On board' });
    const rG = row(lp, { label: 'GSX', sub: '' });
    const bar = el('div', 'gs-bar wide', rG.sub.parentElement as HTMLElement); const barF = el('div', 'gs-bar-f', bar);
    // hold
    const lh = section(B, 'Baggage and cargo');
    row(lh, { label: 'Loadsheet hold', value: STATE.w(plan.hold) });
    const rHold = row(lh, { label: 'In the hold' }); const rCargo = row(lh, { label: 'GSX loading' });
    // fuel
    const lf = section(B, 'Fuel', this.cfg.fuel ? `The GSX truck refuels through the aircraft's refuel panel to the preselect at about ${REFUEL_GPM} US gal/min (500 l/min). Preselect and panel: Refuel page.` : 'Refuelling sync is off - GSX uses the simulator’s fuel dialog.');
    const rFuel = row(lf, { label: 'On board' });
    const rTgt = row(lf, { label: 'Preselect', value: '', tap: () => this.show('refuel'), chevron: true });
    const rFs = row(lf, { label: 'Status' });
    const fa = el('div', 'actions', B);
    const bStart = button(fa, 'Start refuelling', { filled: true, icon: 'fuel' }, () => { setL(GSXL.FUEL_REQ, 1); });
    const bStop = button(fa, 'Stop', { red: true }, () => { setL(GSXL.FUEL_REQ, 2); });
    // doors
    const ld = section(B, 'Doors', this.cfg.doors ? 'GSX waits for these doors; the iPad opens and closes them for it. Tap a door to open or close it yourself.' : 'Tap a door to open or close it.');
    const dRows = GSX_DOORS.map((d, i) => {
      const r = row(ld, { label: d.label, sub: '', icon: 'door', tile: 't-gray', cls: 'tap' });
      onTap(r.root, () => this.toggleDoor(i)); return r;
    });
    // automation switches (shared with the other iPad and the systems host)
    const la = section(B, 'Automation');
    toggle(row(la, { label: 'Sync payload with GSX', sub: 'Boarding and deboarding fill or empty the cabin and hold' }), () => this.cfg.payload, (v) => this.saveCfg({ payload: v }));
    toggle(row(la, { label: 'Refuel through the aircraft panel', sub: 'To the refuel preselect, instead of the sim’s fuel dialog' }), () => this.cfg.fuel, (v) => this.saveCfg({ fuel: v }));
    toggle(row(la, { label: 'Start refuelling automatically', sub: 'When the truck’s hose is connected' }), () => this.cfg.autoFuel, (v) => this.saveCfg({ autoFuel: v }));
    toggle(row(la, { label: 'Operate doors for GSX' }), () => this.cfg.doors, (v) => this.saveCfg({ doors: v }));
    const ab = el('div', 'actions', B); button(ab, 'Open W&B', { icon: 'wb' }, () => this.shell.openApp('wb'));
    const gsxTxt = (v: string): string => { const s = Math.round(num(v)); return ['—', 'Available', 'Not available', 'Bypassed', 'Requested', 'In progress', 'Completed', 'Finishing'][s] || '—'; };
    this.live.push(() => {
      const zones = stLb(3) + stLb(4) + stLb(5) + stLb(6), onb = Math.round(zones / pw);
      rOn.set(String(onb));
      const bs = Math.round(num(GSXV.BOARD)), ds = Math.round(num(GSXV.DEBOARD)), tot = Math.round(num(GSXV.NUMPAX));
      let g = `Boarding ${gsxTxt(GSXV.BOARD).toLowerCase()} · deboarding ${gsxTxt(GSXV.DEBOARD).toLowerCase()}`, f = 0;
      if (bs === GS.PERFORMING) { const k = Math.round(Math.max(num(GSXV.PAX_B), num(GSXV.PAX_B_TOT))); g = `Boarding ${k} / ${tot}`; f = tot ? k / tot : 0; }
      else if (ds === GS.PERFORMING) { const k = Math.round(Math.max(num(GSXV.PAX_D), num(GSXV.PAX_D_TOT))); g = `Deboarding ${k} / ${tot}`; f = tot ? k / tot : 0; }
      else if (bs === GS.COMPLETED) { f = 1; }
      rG.set(''); rG.sub.textContent = g; rG.sub.style.display = 'block';
      barF.style.width = Math.round(Math.min(1, f) * 100) + '%';
      rHold.set(STATE.w(stLb(7)));
      const cp = bs === GS.PERFORMING ? num(GSXV.CARGO_B_PCT) : ds === GS.PERFORMING ? num(GSXV.CARGO_D_PCT) : -1;
      rCargo.set(cp >= 0 ? `${Math.round(cp)} %` : '—');
      const gpp = num('FUEL WEIGHT PER GALLON', 'pounds') > 5 ? num('FUEL WEIGHT PER GALLON', 'pounds') : 6.7;
      rFuel.set(STATE.w((num('FUEL TANK LEFT MAIN QUANTITY', 'gallons') + num('FUEL TANK RIGHT MAIN QUANTITY', 'gallons')) * gpp));
      const psl = num(FUEL.PRESEL); rTgt.set(psl > 0 ? STATE.w(psl) : 'none', psl > 0 ? '' : 'orange');
      const ph = Math.round(num(GSXL.FUELING)), rs = Math.round(num(GSXV.REFUEL));
      rFs.set(this.cfg.fuel ? (FUEL_TEXT[ph] || '—') : 'Sim fuel dialog', ph === 2 ? 'orange' : ph === 3 ? 'green' : '');
      bStart.style.display = this.cfg.fuel && rs === GS.PERFORMING && ph !== 2 ? '' : 'none';
      bStop.style.display = this.cfg.fuel && ph === 2 ? '' : 'none';
      fa.style.display = bStart.style.display === 'none' && bStop.style.display === 'none' ? 'none' : 'flex';
      GSX_DOORS.forEach((d, i) => {
        const pct = Math.max(num(`INTERACTIVE POINT OPEN:${d.ip}`, 'percent'), num(d.lvar)), w = num(d.v) > 0.5;
        dRows[i].set(pct > 98 ? 'Open' : pct < 2 ? 'Closed' : (pct > 50 ? 'Opening…' : 'Moving…'), pct > 2 ? 'orange' : '');
        dRows[i].sub.textContent = w ? 'GSX is waiting for this door' : ''; dRows[i].sub.style.display = w ? 'block' : 'none';
      });
    });
    this.live[0]();
  }
  private toggleDoor(i: number): void {
    const d = GSX_DOORS[i], open = Math.max(num(`INTERACTIVE POINT OPEN:${d.ip}`, 'percent'), num(d.lvar)) > 50;
    try { SimVar.SetSimVarValue(open ? 'K:CLOSE_AIRCRAFT_DOORS' : 'K:OPEN_AIRCRAFT_DOORS', 'number', d.ip + 1); } catch (e) { /* preview */ }
    if (open && num(d.lvar) > 50) { setL(d.lvar, 0); }
  }

  // ---- v0.51 refuel: preselect source (SimBrief / manual), the REFUEL / DEFUEL panel, the fuel truck, options
  private fuelCfg(): FuelCfg { return readFuelCfg(sget(FUEL_KEYS.CFG)); }
  private saveFuelCfg(p: Partial<FuelCfg>): void { sset(FUEL_KEYS.CFG, JSON.stringify({ ...this.fuelCfg(), ...p })); }
  private pageRefuel(B: HTMLElement): void {
    const fc = this.fuelCfg();
    const onboard = (): number => ['L:DO328_FUEL_Q_FEED_L', 'L:DO328_FUEL_Q_OUTER_L', 'L:DO328_FUEL_Q_INNER_L', 'L:DO328_FUEL_Q_FEED_R', 'L:DO328_FUEL_Q_OUTER_R',
      'L:DO328_FUEL_Q_INNER_R'].reduce((a, k) => a + num(k), 0);
    const pre = section(B, 'Preselect', fc.src === 'simbrief'
      ? 'The preselect (total fuel on board after refuelling) follows the W&B block fuel - the SimBrief OFP when one is loaded. Changing it on the pedestal REFUEL QTY switch or on the panel overrides it until the next loadsheet.'
      : 'Set the preselect (total fuel on board after refuelling) here, with the pedestal REFUEL QTY switch or on the panel INC / DEC.');
    const seg = segmented(el('div', 'row', pre), ['SimBrief / W&B', 'Manual'], fc.src === 'simbrief' ? 0 : 1, (i) => {
      this.saveFuelCfg({ src: i === 0 ? 'simbrief' : 'manual' }); if (i === 0) { setL(RF.SET, Math.max(0, STATE.load.fuel) + 1); } this.show('refuel', true);
    }); seg.root.style.flex = '1';
    const rP = row(pre, { label: 'Preselect', sub: '' });
    if (fc.src === 'manual') {
      stepper(rP, (d) => { const st = STATE.units === 'kg' ? 50 / 0.45359237 : 100; setL(RF.SET, Math.max(0, num(FUEL.PRESEL) + d * st) + 1); });
      onTap(rP.val, () => this.shell.prompt({ title: 'Refuel preselect', label: `Total (${STATE.units})`, value: String(Math.round(STATE.units === 'kg' ? num(FUEL.PRESEL) * 0.45359237 : num(FUEL.PRESEL))),
        filter: /[0-9]/, max: 5, hint: 'Total fuel on board after refuelling (automatic refuelling stops at 7,800 lb / 3,538 kg).', onSave: (v) => { const n = parseFloat(v); if (isFinite(n)) { setL(RF.SET, STATE.toLb(n) + 1); } } }));
    }
    const rW = row(pre, { label: 'W&B block fuel', sub: '' });
    const bUse = el('div', 'btn tinted small', rW.root); el('span', '', bUse, 'Use'); onTap(bUse, () => setL(RF.SET, Math.max(0, STATE.load.fuel) + 1));
    const rOn = row(pre, { label: 'On board' }); const rTo = row(pre, { label: 'To load' });
    // the panel
    const pl = section(B, 'Refuel / defuel panel', 'RH wing leading edge. Open the access panel, MASTER ON; with both switches at AUTO the valves close at the preselect. REFUEL / DEFUEL = manual, INTERTANK XFER moves fuel wing to wing with an ELPMP running (TO RH also needs the X-FEED open).');
    void pl; const panel = refuelPanel(B);
    const ab = el('div', 'actions', B);
    const bDoor = button(ab, 'Close access panel', { icon: 'door' }, () => {
      if (num(REFUEL_DOOR) > 50) { setL(RF.MASTER, 0); setL(REFUEL_DOOR, 0); } else { setL(REFUEL_DOOR, 100); }
    });
    // the truck
    const lt = section(B, 'Fuel truck', this.cfg.fuel ? 'With GSX, its truck connects through this panel by itself when you order refuelling (Services).' : '');
    const rT = row(lt, { label: 'Fuel truck connected', sub: 'Hose on the pressure coupling' });
    toggle(rT, () => num(RF.TRUCK) > 0.5, (v) => { if (num('SIM ON GROUND', 'bool') > 0.5 || !v) { setL(RF.TRUCK, v ? 1 : 0); } });
    const rS = row(lt, { label: 'Status' }); const rF = row(lt, { label: 'Flow' }); const rU = row(lt, { label: 'Loaded' });
    // v0.54: the ground crew's magna-stick reading (T-FU p41, F-FU p23) - for FUEL SET LMAN / RMAN after a gauging failure
    const ms = section(B, 'Magna-stick reading', 'The ground crew reads the four magna-sticks under the wings (no power needed). After a fuel gauging failure before engine start, enter these on the MFD: FUEL SET > LMAN / RMAN, knob.');
    const rML = row(ms, { label: 'LH wing' }), rMR = row(ms, { label: 'RH wing' });
    // options
    const lo = section(B, 'Options');
    toggle(row(lo, { label: 'W&B Apply also loads the fuel', sub: 'Off: Apply sets the payload only - the fuel goes in through the refuel panel' }), () => this.fuelCfg().wbInstant, (v) => this.saveFuelCfg({ wbInstant: v }));
    toggle(row(lo, { label: 'Fast refuelling', sub: '4 x the 500 l/min of the real truck' }), () => this.fuelCfg().fast, (v) => this.saveFuelCfg({ fast: v }));
    this.live.push(() => {
      const ps = num(FUEL.PRESEL), ob = onboard(), plan = STATE.load.fuel, simb = this.fuelCfg().src === 'simbrief';
      rP.set(ps > 0 ? STATE.w(ps) : 'none', ps > 0 ? '' : 'orange');
      rP.sub.textContent = simb ? 'From the W&B block fuel' : 'Tap the value to type it'; rP.sub.style.display = 'block';
      rW.set(STATE.w(plan)); rW.sub.textContent = STATE.ofp ? 'SimBrief OFP loaded' : 'W&B app (no OFP loaded)'; rW.sub.style.display = 'block';
      bUse.style.display = Math.abs(Math.min(plan, 7866) - ps) > 15 ? '' : 'none';
      rOn.set(STATE.w(ob)); rTo.set(ps > ob + 5 ? STATE.w(ps - ob) : '—');
      const st = Math.round(num(RF.STATE)), fl = num(RF.FLOW);
      rS.set(REFUEL_STATE_TEXT[st] || '—', st === 2 || st === 3 || st === 4 || st === 5 ? 'orange' : st === 6 ? 'green' : st === 7 || st === 10 ? 'red' : '');
      rF.set(Math.abs(fl) > 1 ? `${STATE.w(Math.abs(fl))}/min${fl < 0 ? ' out' : ''}` + (fl > 1 && ps > ob ? ` · ${Math.ceil((ps - ob) / fl)} min left` : '') : '—');
      rU.set(STATE.w(num(RF.UPLIFT)));
      const gndNow = num('SIM ON GROUND', 'bool') > 0.5, stick = (k: string[]): string => STATE.w(Math.round(k.reduce((a, x) => a + num(x), 0) / 20) * 20);
      rML.set(gndNow ? stick([FUEL.Q_FEED_L, FUEL.Q_OUTER_L, FUEL.Q_INNER_L]) : 'on the ground only', gndNow ? '' : 'orange');
      rMR.set(gndNow ? stick([FUEL.Q_FEED_R, FUEL.Q_OUTER_R, FUEL.Q_INNER_R]) : 'on the ground only', gndNow ? '' : 'orange');
      panel.update(Date.now());
      const dl = num(REFUEL_DOOR) > 50 ? 'Close access panel' : 'Open access panel', sp = bDoor.querySelector('span');
      if (sp && sp.textContent !== dl) { sp.textContent = dl; }
    });
    this.live[0]();
  }

  // ---- v1.99G ground-air carts (shared/Gse.ts): connecting opens the access door and brings the cart model - conditioned air: GND AIR
  // door + A/C cart; v1.99GH HP air: HP connection door (EXT) + air-start cart; disconnecting takes both away.  The switch shows on while
  // either is there (cart gone after a move, panel still open -> switch off closes it).
  private cartShown(cart: string, door: string): boolean { return num(cart) > 0.5 || num(door) > 50; }
  private cartSet(v: boolean, label: string, cart: string, door: string): void {
    if (!v) { setL(cart, 0); setL(door, 0); return; }
    const why = gseBlock();
    if (why) { this.shell.toast(label, GSE_BLOCK_TEXT[why], 'warn', { app: 'Ground', icon: 'ground', ms: 2000 }); return; }
    setL(door, 100); setL(cart, 1);
  }

  // ---- v0.50 ground air carts and oxygen servicing (systems host: BleedLogic / EcsLogic / OxyLogic)
  private pageAir(B: HTMLElement): void {
    const gnd = (): boolean => num('SIM ON GROUND', 'bool') > 0.5;
    const ga = section(B, 'Ground air', 'Connecting a cart opens its access panel on the aircraft (EXT on the overhead, GND AIR on the DOORS page). Disconnect before taxi.');
    const hp = row(ga, { label: 'HP air cart', sub: 'Air-start cart behind the tail, hose to the HP connection under the tail cone (EXT): starting air into the RH duct (about 45 psi) - engine starts or the packs without the APU' });
    toggle(hp, () => this.cartShown(GSE.ASU, DOOR_EXT), (v) => this.cartSet(v, 'HP air cart', GSE.ASU, DOOR_EXT));      // v1.99GH: + the cart model
    const lp = row(ga, { label: 'Conditioned air cart', sub: 'Cool air straight into the cabin ducts through the GND AIR connector - no packs needed' });
    toggle(lp, () => this.cartShown(GSE.ACU, DOOR_LP), (v) => this.cartSet(v, 'Conditioned air cart', GSE.ACU, DOOR_LP));    // v1.99G: + the cart model
    const ox = section(B, 'Oxygen', 'Two 77 cu ft bottles shared by the crew and the passengers. The quantity is kept between flights.');
    const rQ = row(ox, { label: 'Quantity' });
    const rP = row(ox, { label: 'Crew line' });
    const rM = row(ox, { label: 'Passenger masks' });
    const cm = section(B, 'Pilots on oxygen', 'Off: the pilots put their masks on at 100 % by themselves above 10,000 ft cabin altitude (QRH CAB ALT). NORM / 100 %: on the masks now - the bottles drain at the QRH rates.');
    const seg = segmented(el('div', 'row', cm), ['Off', 'NORM', '100 %'], Math.round(num(OXY.CREW_ON)), (i) => setL(OXY.CREW_ON, i)); seg.root.style.flex = '1';
    const ab = el('div', 'actions', B);
    const bSvc = button(ab, 'Service oxygen to 100 %', { filled: true, icon: 'oxygen' }, () => {
      setL(OXY.SERVICE, 1); this.shell.toast('Oxygen', 'Bottles serviced to 100 %, passenger masks restowed', 'info', { app: 'Ground', icon: 'oxygen', ms: 3000 });
    });
    const nOn = el('div', 'list-foot', B, 'Servicing is only possible on the ground.');
    this.live.push(() => {
      const q1 = Math.round(num(OXY.QTY_1)), q2 = Math.round(num(OXY.QTY_2));
      rQ.set(`${q1} % · ${q2} %   (${Math.round(num(OXY.BOTTLE_PSI))} psi)`, q1 < 80 || q2 < 80 ? 'orange' : '');
      const cp = Math.round(num(OXY.CREW_PSI)); rP.set(`${cp} psi`, cp < 33 ? 'red' : '');
      rM.set(num(AIR.OXY_MASKS) > 0.5 ? 'Dropped' : 'Stowed', num(AIR.OXY_MASKS) > 0.5 ? 'orange' : '');
      seg.set(Math.round(num(OXY.CREW_ON)));
      const g = gnd(); bSvc.style.display = g ? '' : 'none'; ab.style.display = g ? 'flex' : 'none'; nOn.style.display = g ? 'none' : '';
    });
    this.live[0]();
  }

  // ---- options
  // ------------------------------------------------------------------------------------------------ v0.56 maintenance panels
  /** engine cowls, oil access doors and the belly service bays (shared/Mx.ts; the systems host MxLogic moves them) */
  private pageMaint(B: HTMLElement): void {
    const le = section(B, 'Engines', 'A cowl or oil access door only opens with its engine shut down. It closes by itself when that engine is started or the aircraft moves.');
    const lb = section(B, 'Service bays', 'Belly fairing access panels. They close by themselves when the aircraft moves.');
    const ICO: Record<string, [keyof typeof ICON, string]> = { COWL: ['wrench', 't-indigo'], OIL: ['wrench', 't-brown'], HYD: ['door', 't-gray'], O2: ['oxygen', 't-teal'] };
    const rows = MX_LIST.map((d) => {
      const ic = ICO[d.id.split('_')[0]] || ['door', 't-gray'];
      const r = row(d.group === 'eng' ? le : lb, { label: d.label, sub: d.sub, icon: ic[0], tile: ic[1] });
      return { r, paint: toggle(r, () => num(d.cmd) > 0.5, (v) => this.mxSet(d, v)) };
    });
    const ab = el('div', 'actions', B);
    const bAll = button(ab, 'Close everything', { icon: 'xcirc' }, () => { MX_LIST.forEach(d => setL(d.cmd, 0)); });
    this.live.push(() => {
      let any = false;
      MX_LIST.forEach((d, i) => {
        const st = mxState(d), why = mxBlock(d);
        if (st.open || st.moving) { any = true; rows[i].r.set(st.text, 'orange'); }
        else { rows[i].r.set(why ? MX_BLOCK_SHORT[why] : 'Closed'); }
        rows[i].paint();
      });
      ab.style.display = any ? 'flex' : 'none'; bAll.style.display = any ? '' : 'none';
    });
    this.live[0]();
  }
  private mxSet(d: MxDef, v: boolean): void {
    if (v) {
      const why = mxBlock(d);
      if (why) { this.shell.toast(d.label, MX_BLOCK_TEXT[why], 'warn', { app: 'Ground', icon: 'wrench', ms: 2500 }); return; }
    }
    setL(d.cmd, v ? 1 : 0);
  }
  /** a panel the systems host closed by itself (engine start, taxi): tell the crew once */
  private mxWatch(): void {
    MX_LIST.forEach((d, i) => {
      const c = num(d.cmd) > 0.5 ? 1 : 0, was = this.mxCmd[i]; this.mxCmd[i] = c;
      if (was === 1 && c === 0) {
        const why = mxBlock(d);
        if (why) { this.shell.toast(d.label, `Closing - ${why === 'eng' ? 'engine start' : why === 'taxi' ? 'the aircraft is moving' : 'airborne'}`, 'warn', { app: 'Ground', icon: 'wrench', ms: 4000 }); }
      }
    });
  }

  private pageOptions(B: HTMLElement): void {
    const l = section(B, 'GSX Remote', 'Needs GSX Pro 4 with its Remote control server on (GSX settings). The port is 8744 unless you changed it there.');
    toggle(row(l, { label: 'Connect to GSX' }), () => this.cfg.on, (v) => { this.saveCfg({ on: v }); });
    const rp = row(l, { label: 'Port', value: String(this.cfg.port), chevron: true, tap: () => this.shell.prompt({
      title: 'GSX Port', label: 'Port', value: String(this.cfg.port), filter: /[0-9]/, max: 5,
      onSave: (v) => { const n = parseInt(v, 10); if (n > 0 && n < 65536) { this.saveCfg({ port: n }); rp.set(String(n)); } },
    }) });
    const rs = row(l, { label: 'Status' });
    const l2 = section(B, 'Notifications');
    toggle(row(l2, { label: 'GSX messages as banners', sub: 'When the Ground app isn’t open' }), () => this.cfg.banners, (v) => this.saveCfg({ banners: v }));
    toggle(row(l2, { label: 'Show GSX questions', sub: 'Switch to the GSX Menu page when GSX asks something' }), () => this.cfg.follow, (v) => this.saveCfg({ follow: v }));
    const l3 = section(B, 'Aircraft profile', 'The 328JET ships a GSX profile (gsx.cfg): the main door with its airstair, the galley service door, the baggage door with a belt loader, the RH wing pressure-refuel point, the nose-gear position. A profile you saved in GSX’s aircraft customization takes priority - use Reset there to go back to this one.');
    row(l3, { label: 'Doors', value: 'Main · Service · Baggage' }); row(l3, { label: 'Refuelling', value: 'Aircraft panel' });
    this.live.push(() => {
      const c = this.client;
      rs.set(!this.cfg.on ? 'Off' : c.conn === 'open' ? (c.gsxRunning ? 'Connected' : 'GSX not running') : c.conn === 'connecting' ? 'Connecting…' : 'Not connected', c.conn === 'open' && c.gsxRunning ? 'green' : '');
    });
    this.live[0]();
  }
}
