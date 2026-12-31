// DO328JET EFB - iPad-style shell (v0.45, the author: 'Want it to look as close to an apple ipad as possible'): status bar, home screen with
// wallpaper / widgets / app grid / dock, apps opening full screen, home indicator, Control Center (brightness + appearance), sheets,
// alerts, banners and an on-screen keyboard.  The look follows the iPad's conventions (layout, type sizes, system colours, rounded
// tiles); the icons, wallpaper and widgets are drawn for this add-on (no Apple artwork or logos).  Font: Inter (SIL OFL), bundled.
import { ICON } from './icons';
import { Keyboard } from './Keyboard';
import { el, markDrag, onTap, pad2, sget, sset, svg } from './ui';

export interface AppDef {
  id: string; name: string; icon: keyof typeof ICON; tile: string;          // tile = CSS class with the icon gradient
  dark?: boolean;                                                            // always dark (the 328 Systems pages)
  build(root: HTMLElement, shell: Shell): void;
  onOpen?(): void;
}
export interface Widget { root: HTMLElement; update(): void }
/** v1.99CB (the author 2026-11-30: a faint grey bar stayed over every page of both iPads until a flight restart): the sim's web view lets a
 *  mouse drag select page text or start a native drag (the page drag-scrolls by mouse, so every scroll is such a drag); a selection
 *  highlight or drag image can then stay on screen over whatever app is open.  Nothing on the iPad is selectable or draggable: no
 *  selection / drag styles, selectstart / dragstart cancelled, the browser's mouse-down default (start a selection / drag) cancelled in
 *  the capture phase - our own handlers still get every mousedown / move / up - and any selection that exists anyway is cleared. */
function noSelect(root: HTMLElement): void {
  const st = root.style as unknown as Record<string, string>;
  st.userSelect = 'none'; st.webkitUserSelect = 'none'; st.webkitUserDrag = 'none';
  const clear = (): void => { try { const s = window.getSelection ? window.getSelection() : null; if (s && s.rangeCount) { s.removeAllRanges(); } } catch (e) { /* no selection API */ } };
  const stop = (ev: Event): void => { ev.preventDefault(); clear(); };
  root.addEventListener('selectstart', stop, true); root.addEventListener('dragstart', stop, true);
  root.addEventListener('mousedown', (ev) => { ev.preventDefault(); clear(); }, true);
  root.addEventListener('mouseup', clear, true);
}
export type Appearance = 'auto' | 'light' | 'dark';
const KEY_APP = 'DO328_EFB_APPEARANCE';

export class Shell {
  public readonly root: HTMLElement;
  public readonly kb: Keyboard;
  public appearance: Appearance = 'auto';
  private home: HTMLElement; private appsLayer: HTMLElement; private sbar: HTMLElement; private hind: HTMLElement;
  private views = new Map<string, { def: AppDef; root: HTMLElement }>();
  private open: string | null = null;
  private dark = false;
  private cc: HTMLElement; private banner: HTMLElement; private bannerT = 0;
  private sbTime: HTMLElement; private sbDate: HTMLElement; private sbBatt: HTMLElement; private sbBattFill: HTMLElement;
  private widgets: Widget[] = [];
  private ticks: (() => void)[] = [];
  private battery = 87; private battT = 0;
  private overlay: HTMLElement;
  /** brightness hooks (owned by the instrument: slider 0..1 and its setter) */
  public brightness: { get(): number; set(v: number): void } = { get: () => 1, set: () => { /* */ } };

  constructor(parent: HTMLElement, private readonly simNum: (n: string, u?: string) => number) {
    this.root = el('div', 'ipad light', parent);
    noSelect(this.root);
    el('div', 'wall', this.root); el('div', 'wall-dim', this.root);
    this.home = el('div', 'home', this.root);
    this.appsLayer = el('div', 'apps', this.root);
    // status bar
    this.sbar = el('div', 'sbar', this.root);
    const l = el('div', 'sb-l', this.sbar); this.sbTime = el('span', 'sb-time', l, '9:41'); this.sbDate = el('span', 'sb-date', l, '');
    const r = el('div', 'sb-r', this.sbar);
    r.appendChild(svg(ICON.wifi, 'ico sb-wifi'));
    this.sbBatt = el('span', 'sb-pct', r, '87%');
    const bat = el('span', 'sb-bat', r); this.sbBattFill = el('span', 'sb-bat-fill', bat); el('span', 'sb-bat-cap', r);
    onTap(r, () => this.toggleCc(true));
    // home indicator (tap or swipe up = home)
    this.hind = el('div', 'hind', this.root); el('div', 'hind-bar', this.hind);
    let y0 = -1;
    this.hind.addEventListener('mousedown', (ev) => { y0 = ev.clientY; });
    this.hind.addEventListener('mouseup', (ev) => { if (y0 >= 0 && y0 - ev.clientY > 20) { markDrag(); this.goHome(); } y0 = -1; });
    onTap(this.hind, () => this.goHome());
    this.cc = this.buildCc();
    this.banner = el('div', 'banner', this.root);
    onTap(this.banner, () => { this.banner.classList.remove('on'); this.bannerT = 0; const f = this.bannerTap; this.bannerTap = null; if (f) { f(); } });
    this.overlay = el('div', 'modal-layer', this.root);
    this.kb = new Keyboard(this.root);
    this.appearance = (sget(KEY_APP) as Appearance) || 'auto';
  }

  // ------------------------------------------------------------------------------------------------ home screen
  public buildHome(apps: AppDef[], dock: string[], widgets: ((parent: HTMLElement) => Widget)[]): void {
    const wz = el('div', 'widgets', this.home);
    for (const w of widgets) { this.widgets.push(w(wz)); }
    const grid = el('div', 'grid', this.home);
    for (const a of apps) { this.views.set(a.id, { def: a, root: this.mkView(a) }); grid.appendChild(this.iconTile(a, true)); }
    const d = el('div', 'dock', this.home);
    for (const id of dock) { const a = this.views.get(id); if (a) { d.appendChild(this.iconTile(a.def, false)); } }
  }
  private iconTile(a: AppDef, label: boolean): HTMLElement {
    const t = el('div', 'icon');
    const sq = el('div', 'icon-sq ' + a.tile, t); sq.appendChild(svg(ICON[a.icon], 'ico icon-g'));
    if (label) { el('div', 'icon-l', t, a.name); }
    onTap(t, () => this.openApp(a.id));
    return t;
  }
  private mkView(a: AppDef): HTMLElement {
    const v = el('div', 'appv' + (a.dark ? ' force-dark' : ''), this.appsLayer);
    a.build(v, this); return v;
  }
  public openApp(id: string): void {
    const v = this.views.get(id); if (!v) { return; }
    if (this.open && this.open !== id) { const o = this.views.get(this.open); if (o) { o.root.classList.remove('on'); } }
    this.open = id; v.root.classList.add('on'); this.root.classList.add('in-app');
    this.root.classList.toggle('app-dark', !!v.def.dark);
    if (v.def.onOpen) { try { v.def.onOpen(); } catch (e) { /* keep going */ } }
    this.toggleCc(false);
  }
  public goHome(): void {
    if (this.kb.visible()) { this.kb.hide(); return; }
    if (this.overlay.childElementCount) { this.closeModal(); return; }
    if (this.open) { const o = this.views.get(this.open); if (o) { o.root.classList.remove('on'); } }
    this.open = null; this.root.classList.remove('in-app', 'app-dark'); this.toggleCc(false);
  }
  public isOpen(id: string): boolean { return this.open === id; }
  /** v0.47: other apps open a QRH procedure through this (set by the QRH app) */
  public qrhOpen: ((id: string) => void) | null = null;
  public openQrh(id: string): void { if (this.qrhOpen) { this.qrhOpen(id); } this.openApp('qrh'); }
  public openId(): string | null { return this.open; }
  /** 5 Hz callback (apps gate their own work on isOpen) */
  public tick(fn: () => void): void { this.ticks.push(fn); }

  // ------------------------------------------------------------------------------------------------ control center
  private buildCc(): HTMLElement {
    const cc = el('div', 'cc', this.root);
    const shade = el('div', 'cc-shade', cc); onTap(shade, () => this.toggleCc(false));
    const p = el('div', 'cc-panel', cc);
    // brightness: tall rounded slider (drag or tap)
    const bt = el('div', 'cc-tile cc-brt', p); const fill = el('div', 'cc-brt-fill', bt); bt.appendChild(svg(ICON.sun, 'ico cc-brt-ico'));
    const at = (ev: MouseEvent): void => {
      const r = bt.getBoundingClientRect(); const h = r.height > 0 ? r.height : 230;
      this.brightness.set(Math.min(1, Math.max(0, (r.bottom - ev.clientY) / h))); show();
    };
    let drag = false;
    bt.addEventListener('mousedown', (ev) => { drag = true; at(ev); });
    bt.addEventListener('mousemove', (ev) => { if (drag) { at(ev); } });
    bt.addEventListener('mouseup', () => { drag = false; }); bt.addEventListener('mouseleave', () => { drag = false; });
    const show = (): void => { fill.style.height = Math.round(this.brightness.get() * 100) + '%'; };
    // appearance tiles
    const col = el('div', 'cc-col', p);
    const mk = (mode: Appearance, label: string, icon: keyof typeof ICON): HTMLElement => {
      const t = el('div', 'cc-tile cc-btn', col); const c = el('div', 'cc-round', t); c.appendChild(svg(ICON[icon]));
      el('div', 'cc-lbl', t, label); onTap(t, () => { this.setAppearance(mode); paint(); }); return t;
    };
    const tiles: [Appearance, HTMLElement][] = [['dark', mk('dark', 'Dark Mode', 'moon')], ['light', mk('light', 'Light Mode', 'sun')], ['auto', mk('auto', 'Automatic', 'refresh')]];
    const paint = (): void => { tiles.forEach(([m, t]) => t.classList.toggle('on', m === this.appearance)); show(); };
    (cc as unknown as { paint: () => void }).paint = paint;
    return cc;
  }
  public toggleCc(on: boolean): void {
    this.cc.classList.toggle('on', on);
    if (on) { (this.cc as unknown as { paint: () => void }).paint(); }
  }
  public setAppearance(m: Appearance): void { this.appearance = m; sset(KEY_APP, m); this.applyTheme(); }
  private applyTheme(): void {
    let dark = this.appearance === 'dark';
    if (this.appearance === 'auto') { dark = Math.round(this.simNum('E:TIME OF DAY', 'enum')) !== 1; }   // 0 dawn, 1 day, 2 dusk, 3 night
    if (dark !== this.dark) { this.dark = dark; this.root.classList.toggle('dark', dark); this.root.classList.toggle('light', !dark); }
  }
  public isDark(): boolean { return this.dark; }

  // ------------------------------------------------------------------------------------------------ banner / sheets / alerts
  /** notification banner (top centre); tap = optional action, then it slides away */
  public toast(title: string, msg = '', kind: 'ok' | 'warn' | 'info' | 'alert' = 'info', o: { tap?: () => void; icon?: keyof typeof ICON; app?: string; ms?: number } = {}): void {
    this.banner.innerHTML = '';
    const ic = el('div', 'bn-ico ' + kind, this.banner);
    ic.appendChild(svg(o.icon ? ICON[o.icon] : kind === 'warn' || kind === 'alert' ? ICON.warn : kind === 'ok' ? ICON.check : ICON.info));
    const t = el('div', 'bn-t', this.banner);
    if (o.app) { el('div', 'bn-app', t, o.app); }
    el('div', 'bn-h', t, title); if (msg) { el('div', 'bn-m', t, msg); }
    this.banner.classList.add('on'); this.bannerT = Date.now() + (o.ms || 3500);
    this.bannerTap = o.tap || null;
  }
  private bannerTap: (() => void) | null = null;
  /** centred form sheet with a single text field and the keyboard */
  public prompt(o: { title: string; label: string; value: string; hint?: string; save?: string; filter?: RegExp; max?: number; onSave(v: string): void; onCancel?(): void }): void {
    this.closeModal();
    const dim = el('div', 'modal-dim', this.overlay); onTap(dim, () => { this.closeModal(); this.kb.hide(); if (o.onCancel) { o.onCancel(); } });
    const sh = el('div', 'sheet', this.overlay);
    const nav = el('div', 'sheet-nav', sh);
    const cancel = el('div', 'nav-btn', nav, 'Cancel'); el('div', 'sheet-title', nav, o.title); const save = el('div', 'nav-btn bold', nav, o.save || 'Save');
    const grp = el('div', 'list sheet-list', sh); const row = el('div', 'row field', grp);
    el('div', 'row-l', row, o.label); const f = el('div', 'tf', row); const txt = el('span', 'tf-t', f); el('span', 'caret', f);
    if (o.hint) { el('div', 'list-foot', sh, o.hint); }
    let v = o.value;
    const draw = (): void => { txt.textContent = v; };
    draw();
    const done = (): void => { this.kb.hide(); this.closeModal(); };
    onTap(cancel, () => { done(); if (o.onCancel) { o.onCancel(); } }); onTap(save, () => { o.onSave(v.trim()); done(); });
    this.kb.show({
      key: (k) => { if ((!o.filter || o.filter.test(k)) && (!o.max || v.length < o.max)) { v += k; draw(); } },
      back: () => { v = v.slice(0, -1); draw(); }, enter: () => { o.onSave(v.trim()); done(); }, hide: () => { /* keep the sheet */ },
    });
  }
  public alert(title: string, msg: string, actions: { label: string; bold?: boolean; red?: boolean; run?: () => void }[]): void {
    this.closeModal();
    el('div', 'modal-dim', this.overlay);
    const a = el('div', 'alert', this.overlay); el('div', 'al-t', a, title); el('div', 'al-m', a, msg);
    const b = el('div', 'al-btns' + (actions.length > 2 ? ' col' : ''), a);
    for (const ac of actions) {
      const x = el('div', 'al-btn' + (ac.bold ? ' bold' : '') + (ac.red ? ' red' : ''), b, ac.label);
      onTap(x, () => { this.closeModal(); if (ac.run) { ac.run(); } });
    }
  }
  /** v0.47: form sheet with Cancel / action in its bar and a body the caller fills */
  public sheet(o: { title: string; action?: string; build(body: HTMLElement): void; onAction?(): void }): void {
    this.closeModal();
    const dim = el('div', 'modal-dim', this.overlay); onTap(dim, () => this.closeModal());
    const sh = el('div', 'sheet', this.overlay);
    const nav = el('div', 'sheet-nav', sh);
    const cancel = el('div', 'nav-btn', nav, 'Cancel'); el('div', 'sheet-title', nav, o.title); const act = el('div', 'nav-btn bold', nav, o.action || 'Done');
    onTap(cancel, () => this.closeModal()); onTap(act, () => { this.closeModal(); if (o.onAction) { o.onAction(); } });
    o.build(el('div', 'sheet-body', sh));
  }
  public closeModal(): void { this.overlay.innerHTML = ''; }
  public modalOpen(): boolean { return this.overlay.childElementCount > 0; }

  // ------------------------------------------------------------------------------------------------ 5 Hz
  public update(): void {
    this.applyTheme();
    const t = this.simNum('E:LOCAL TIME', 'seconds'), h = Math.floor(t / 3600) % 24, m = Math.floor(t / 60) % 60;
    this.sbTime.textContent = `${h}:${pad2(m)}`;
    const d = Math.round(this.simNum('E:LOCAL DAY OF MONTH')), mo = Math.round(this.simNum('E:LOCAL MONTH OF YEAR')), y = Math.round(this.simNum('E:LOCAL YEAR'));
    if (d > 0 && mo > 0 && y > 1900) {
      const wd = new Date(Date.UTC(y, mo - 1, d)).getUTCDay();
      this.sbDate.textContent = `${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][wd]} ${d} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][mo - 1]}`;
    }
    // battery: ~5 %/h from 87 %, never below 12 % (no charging cable modelled)
    const now = Date.now(); if (!this.battT) { this.battT = now; }
    if (now - this.battT > 60000) { this.battery = Math.max(12, this.battery - 5 * (now - this.battT) / 3600000); this.battT = now; }
    const bp = Math.round(this.battery); this.sbBatt.textContent = bp + '%'; this.sbBattFill.style.width = Math.max(8, bp) + '%';
    this.sbBattFill.classList.toggle('low', bp <= 20);
    if (this.bannerT && now > this.bannerT) { this.banner.classList.remove('on'); this.bannerT = 0; }
    if (!this.open) { for (const w of this.widgets) { try { w.update(); } catch (e) { /* keep */ } } }
    for (const f of this.ticks) { try { f(); } catch (e) { /* keep */ } }
  }
}
