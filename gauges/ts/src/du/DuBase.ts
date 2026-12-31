/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - common VCockpit instrument shell for the DU-870s (EICAS pass, 2026-10-07): builds the 768 x 876 SVG page, handles power
// (bus voltage), the overhead dimmer, a short power-up blank + the red X self test (v0.48), the bezel key / knob H events and the
// on-glass tap zones.
import { C, H, KEY_X, MenuDef, MenuItem, MenuView, W, addTapZones, busOk, dimOpacity, num, parseKey, setL, svg, text } from './DuKit';

export abstract class DuBase extends BaseInstrument {
  protected root!: SVGSVGElement;
  protected underlay!: HTMLDivElement;
  protected pageG!: SVGGElement;
  protected menuView!: MenuView;
  protected menus: Record<string, MenuDef> = {};
  protected menu = 'MAIN';
  protected knobSel: MenuItem | null = null;        // 'val' item the knob is setting (knob label SET)
  private dim!: HTMLDivElement;
  private last = 0;
  private powered = false;
  private poweredAt = 0;
  private selfTest!: SVGGElement;                   // v0.48: power-up self test (red X)
  private testUntil = 0;
  private ticked = false;
  private built = false;
  protected flash = false;
  /** refresh period (ms): 66 = ~15 Hz for the EICAS / MFD pages; the PFD runs at ~30 Hz */
  protected frameMs = 66;
  /** v1.44: rows 0..VIS_TOP of the 876 px texture sit under the bezel */
  public static readonly VIS_TOP = 30;
  /** v1.44: first raster row the page draws on; > 0 squeezes the page so that row lands on VIS_TOP (EICAS / MFD 12) */
  protected topContentY(): number { return 0; }

  /** event prefix (make_cfg du_components): EICAS, MFD1, MFD2 */
  protected abstract duId(): string;
  /** ELECTRICAL BUS VOLTAGE index that powers this DU */
  protected abstract busIndex(): number;
  /** v0.28: overhead circuit breaker of this DU (handout id, e.g. 'A13' EICAS) - pulled = DU off; '' = none */
  protected cbId(): string { return ''; }
  /** overhead dimmer L:var (0..100) */
  protected abstract dimVar(): string;
  protected abstract build(page: SVGGElement): void;
  protected abstract refresh(now: number): void;
  /** knob in its normal mode (MSG on the EICAS, RNG on the MFD) */
  protected abstract knobNormal(d: number): void;
  protected abstract selected(it: MenuItem, k: number): boolean;
  /** 'sel' item pressed */
  protected abstract onSelect(it: MenuItem): void;

  get isInteractive(): boolean { return true; }
  /** the DU decides itself from its bus (the sim's own panel power would blank it in cold & dark with the batteries on) */
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const self = this as unknown as HTMLElement;
    const host = (self.querySelector('#InstrumentContent') || self) as HTMLElement;
    const box = document.createElement('div');
    box.style.position = 'absolute'; box.style.left = '0'; box.style.top = '0'; box.style.width = `${W}px`; box.style.height = `${H}px`;
    box.style.backgroundColor = '#000'; box.style.overflow = 'hidden';
    host.appendChild(box);
    // traffic + weather build: a layer under the SVG for the Bing weather radar / terrain picture (du/WxView.tsx)
    this.underlay = document.createElement('div');
    this.underlay.style.position = 'absolute'; this.underlay.style.left = '0'; this.underlay.style.top = '0';
    this.underlay.style.width = `${W}px`; this.underlay.style.height = `${H}px`; this.underlay.style.overflow = 'hidden';
    box.appendChild(this.underlay);
    this.root = svg('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` });
    this.root.style.position = 'absolute'; this.root.style.left = '0'; this.root.style.top = '0';
    box.appendChild(this.root);
    this.pageG = svg('g', {}, this.root);
    { const top = this.topContentY();
      if (top > 0 && top < DuBase.VIS_TOP) {
        const k = (H - DuBase.VIS_TOP) / (H - top), dy = H * (1 - k);
        this.pageG.setAttribute('transform', `translate(0 ${dy.toFixed(3)}) scale(1 ${k.toFixed(5)})`);
        this.underlay.style.transformOrigin = '0px 0px'; this.underlay.style.transform = `translate(0px, ${dy.toFixed(3)}px) scale(1, ${k.toFixed(5)})`;
      } }
    // v0.48 (the author: 'when the screens first turn on they all display red x's for a bit' + his start-up photo of a 328JET DU): power-up
    // self test = thin red X corner to corner with a small white status block low in the middle ('B103 / A108' as photographed - the
    // meaning of the codes is not known).  Duration INFERRED (no source): from the end of the power-up blank to 10 s after power-on.
    this.selfTest = svg('g', { display: 'none' }, this.root);
    { const st = this.selfTest, r = '#E0102E';
      svg('line', { x1: 0, y1: 0, x2: W, y2: H, stroke: r, 'stroke-width': 3 }, st); svg('line', { x1: W, y1: 0, x2: 0, y2: H, stroke: r, 'stroke-width': 3 }, st);
      svg('rect', { x: W / 2 - 34, y: H * 0.70 - 24, width: 68, height: 50, fill: '#000' }, st);
      text(st, W / 2, H * 0.70 - 2, 'B103', { anchor: 'middle', fill: C.white, size: 21 }); text(st, W / 2, H * 0.70 + 20, 'A108', { anchor: 'middle', fill: C.white, size: 21 }); }
    this.dim = document.createElement('div');
    this.dim.style.position = 'absolute'; this.dim.style.left = '0'; this.dim.style.top = '0'; this.dim.style.width = `${W}px`;
    this.dim.style.height = `${H}px`; this.dim.style.backgroundColor = '#000'; this.dim.style.opacity = '1'; this.dim.style.zIndex = '4';
    this.dim.style.pointerEvents = 'none';
    box.appendChild(this.dim);
    try {
      this.build(this.pageG); this.built = true;
    } catch (e) {
      text(this.root, W / 2, H / 2, 'DU BUILD ERROR', { anchor: 'middle', fill: C.amber });
      console.error('[DO328 DU] build failed', e);
    }
    addTapZones(box, k => this.key(k), d => this.knob(d), H - 100);
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < this.frameMs) { return; }      // ~15 Hz (PFD ~30 Hz)
    this.last = now;
    this.preUpdate();
    const cb = this.cbId();
    const on = busOk(this.busIndex()) && (!cb || num(`L:DO328_OH_CB_${cb}`) < 0.5);
    if (on && !this.powered) {
      this.poweredAt = now; this.testUntil = this.ticked ? now + 10000 : 0;   // a flight loaded with power on: no self test
      try { this.onPowerUp(); } catch (e) { console.error('[DO328 DU] power-up', e); }
    }
    this.powered = on; this.ticked = true;
    this.flash = Math.floor(now / 500) % 2 === 0;
    const warm = on && now - this.poweredAt > 1500;       // power-up blank (INFERRED)
    const testing = warm && now < this.testUntil;         // v0.48: then the red X self test
    this.selfTest.setAttribute('display', testing ? 'inline' : 'none');
    this.pageG.setAttribute('display', testing ? 'none' : 'inline');
    this.underlay.style.visibility = testing ? 'hidden' : 'visible';
    // v0.33c: dimmer only - the automatic (photocell) brightness is gone (the author: 'remove whatever auto dim feature you have'); the screen
    // material carries the night level and the sim's own day multiplier (msfs_export GAUGE_EMIS / GAUGE_DAY)
    const page = 0.02 + 0.98 * Math.max(0, Math.min(100, num(this.dimVar()))) / 100;
    this.dim.style.opacity = warm ? (1 - page).toFixed(3) : '1';
    if (!warm || testing || !this.built) { return; }
    try {
      this.refresh(now);
      const m = this.menus[this.menu];
      if (m) {
        this.menuView.render(this.knobSel ? { ...m, knob: 'SET' } : m, (it, k) => it === this.knobSel || this.selected(it, k));
      }
    } catch (e) { console.error('[DO328 DU] refresh failed', e); }
  }

  public onInteractionEvent(args: string[]): void {
    const r = parseKey(args && args[0], this.duId());
    if (!r) { return; }
    if (r.key !== undefined) { this.key(r.key); }
    if (r.knob !== undefined) { this.knob(r.knob); }
  }

  /** bezel key: 0 = '<' (back one level / cancel SET), 1..5 = menu items */
  protected key(k: number): void {
    if (!this.powered) { return; }
    const m = this.menus[this.menu];
    if (!m) { return; }
    if (k === 0) {
      if (this.knobSel) { this.knobSel = null; return; }
      if (m.parent) { this.menu = m.parent; } else { this.backAtTop(); }
      return;
    }
    const it = m.items[k - 1];
    if (!it) { return; }
    this.knobSel = null;
    if (it.kind === 'sub' && it.target && this.menus[it.target]) { this.menu = it.target; }
    else if (it.kind === 'sel') { this.onSelect(it); }
    else if (it.kind === 'tog' && it.lv && it.opts) {
      const v = num(it.lv), i = it.opts.indexOf(v); setL(it.lv, it.opts[(i + 1) % it.opts.length]);
    } else if (it.kind === 'val') { this.knobSel = it; }
  }
  /** the DU just got power (traffic + weather build: MFD TCAS display off at power-up, TMJ 34 13.5.9.2) */
  protected onPowerUp(): void { }
  /** every tick, before the power check (MFD: resolves its index on the first tick) */
  protected preUpdate(): void { }
  /** '<' on the top menu (MFD: toggles MAIN 1/2 <-> 2/2) */
  protected backAtTop(): void { }
  protected knob(d: number): void {
    if (!this.powered) { return; }
    const it = this.knobSel;
    if (it && it.lv) {
      const v = num(it.lv), lo = it.min ?? 0, hi = it.max ?? 999, st = it.step ?? 1;
      setL(it.lv, Math.max(lo, Math.min(hi, (v || lo) + d * st)));
      return;
    }
    this.knobNormal(d);
  }
}
export { KEY_X };
