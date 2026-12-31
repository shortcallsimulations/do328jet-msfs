/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD 1 / MFD 2 (DU 2 / DU 4): bezel menus and the system synoptic pages.  EICAS pass, 2026-10-07.
// Menu tree: TMJ 31 Fig. 49 (MFD Menu Organization): MAIN 1/2 (DISPLAY, RADAR, SYSTEM, FMS, MFD FORMAT) <-> MAIN 2/2 (TEST, GND MAINT,
// FWC MSG, INHIBIT CANCEL) with '<'; SYSTEM 1/3 (FLIGHT CONTROL, HYDR, ENGINE, FUEL, NEXT), 2/3 (ELECTR, ECS, ICE PROTECT, APU,
// NEXT), 3/3 (CPCS/OXYGEN, DOORS, SYS MAINT, SENSOR DATA, NEXT).  Menu items are white, the selected page is boxed (TMJ 31 12.3.1).
// All twelve system pages are built (v0.19: pages/*.ts - ELECTR, ECS, ICE PROTECT, HYDR, FUEL, ENGINE, FLIGHT CONTROL, CPCS/OXYGEN,
// SYS MAINT, SENSOR DATA, from sys/ref/pages_sys1.md / pages_sys23.md).  ?Index=1 / 2 (panel.cfg).
// FMS build 2 (2026-10-08, the author: MAP and PLAN 'both as one build'): with no system page selected the MFD shows the navigation format
// (MapPage.ts) - MAP (heading-up arc) or PLAN (north-up round the designator).  Menus per TMJ 31 Fig. 49: MAIN 1/2 MFD FORMAT toggles
// MAP <-> PLAN (TMJ 34 'Navigation Format between MAP and PLAN'; from a system page it returns to the navigation format - INFERRED;
// v0.85: MAP -> PLAN -> COMPASS, TMJ 31 Fig. 58 - INFERRED);
// DISPLAY (FD, SC CP, RADAR, TCAS - not modelled yet); FMS: WAYPNT IDENT and NAVAID AIRPRT toggles (boxed while on), SCROLL FORE /
// BACK step the designator along the flight plan, CURSOR -> CURSOR menu: XFER (designator ident or lat / lon -> CDU scratchpad),
// CLEAR (designator back to the TO waypoint), SCROLL FORE / BACK, CURSOR BRG / DIS (what the knob moves the free designator by);
// knob RNG = range 5 .. 1000 NM (TMJ 34 flight plan ranges), CW = longer.  State per MFD in L:DO328_MFD<n>_FMT / _RNG / _WPTID / _NAVAPT.
// Power: MFD 1 = DC BUS 1, MFD 2 = DC BUS 2 (sys/elec_model.py); dimmer = overhead EFIS 1 / 2 inner knob.
// Traffic + weather build (2026-10-09; the author: 'Traffic + weather'): DISPLAY menu per TMJ 34 Fig. 90 (FD, SC / CP for the on-side PFD,
// TERR INHIBIT, TCAS, TERR / RADAR toggle Fig. 89), RADAR / RADAR SUB menus (Primus 660, TMJ 31 Fig. 49: STBY / TEST, WX / GMAP, GAIN
// PRE / VAR, TILT, SECTOR 120 / 60, TGT, RCT; knob RNG / GAIN / TILT), MAIN 2/2 TEST menu (Fig. 91: TCAS and EGPWS self tests);
// TCAS traffic (du/TcasLayer.ts, TMJ 34 13.5), weather radar / ground map / EGPWS terrain picture (du/WxView.tsx) with the WX field and
// the EGPWS mode field (MapPage); terrain pop-up on a new look-ahead caution / warning and the TCAS ALRT pop-up (10 NM, MAP).
// INFERRED: pop-up on both sides (the FD-coupled-side logic of 17.8.2 is not modelled); GAIN pressed again with the knob on GAIN returns
// to preset; TILT pressed again returns the knob to RNG.
// v0.41 (the author: 'animate and code the screen switching panel under the FMS'; TMJ 31 12.2.2 / Fig. 46 reversionary control panel): the
// MFD 1 knob (PFD 1 / NORM / EICAS) and MFD 2 knob (EICAS / NORM / PFD 2) select the format on this DU - the PFD format is the PFD page
// of this side (SG reversion and the source annunciations as on the PFDs), the EICAS format the primary EICAS page.  In those formats
// the MFD menu block is off and the bezel keys do nothing; the knob scrolls the CAS messages in the EICAS format - INFERRED (the
// manuals only name the selection).  The PFD format runs at the PFD rate (30 Hz) and has no weather picture.
import { BUS } from '../shared/ElecTopology';
import { OHX } from '../shared/OhGen';
import { DuBase } from './DuBase';
import { BOX, C, H, MENU_STYLE_MFD, MenuDef, MenuItem, MenuView, W, setL, num, svg, show, setA } from './DuKit';
import { MapFacs } from './MapFacs';
import { CLIP, MAPG, MapPage, MapState, RANGES, brgDist, destPoint } from './MapPage';
import { TcasLayer } from './TcasLayer';
import { WxPic, WxView } from './WxView';
import { TerrState, TerrainView } from './TerrainView';
import { MAP_TCAS, STORE_TCAS, TC, TMODE, TcasPub, tcAlrtPush, tcAlt, tcBand, tcDsp } from '../shared/TcasDefs';
import { DSP, WX, WX_MAX_RANGE, terrField, terrRadarNext, wxState } from '../shared/WxDefs';
import { AUR, FUEL } from '../shared/LVars';
import { EventBus } from '@microsoft/msfs-sdk';
import { DispPlan, LF, MAP_FPL, MAP_XFER, MapEvents, STORE_FPL, STORE_XFER, fmtLatLonEntry, storeGet, storeSet } from '../shared/MapBus';
import { ApuPage, DoorsPage, SysPage } from './SysPages';
import { CpcsPage } from './pages/CpcsPage';
import { EcsPage } from './pages/EcsPage';
import { ElecPage } from './pages/ElecPage';
import { EnginePage } from './pages/EnginePage';
import { FltCtlPage } from './pages/FltCtlPage';
import { FuelPage } from './pages/FuelPage';
import { HydPage } from './pages/HydPage';
import { IcePage } from './pages/IcePage';
import { SensorPage } from './pages/SensorPage';
import { PfdPage } from './PfdPage';
import { EicasMain } from './EicasPage';
import { REV } from '../shared/LVars';
import { SysMaintPage } from './pages/SysMaintPage';

const sel = (label: string[], page: string): MenuItem => ({ label, kind: 'sel', target: page });
const inert = (label: string[]): MenuItem => ({ label, kind: 'mom' });
/** v0.54 FUEL SET: the LMAN / RMAN value (L:var = lb + 1, 0 = none) */
const manTxt = (k: string, none: string): string => { const v = Math.round(num(k)); return v > 0 ? String(v - 1) : none; };

class Do328Mfd extends DuBase {
  private idx = 1;
  private pages: Record<string, SysPage> = {};
  private page = '';                                   // selected system page ('' = map format, not modelled)
  private map!: MapPage;
  private facs: MapFacs | null = null;
  private mapBus: EventBus | null = null;
  private fpl: DispPlan | null = null; private fplAt = 0; private xferN = 0;
  private des: MapState['des'] = { gi: -1, free: null, follow: true };
  private curMode: 'BRG' | 'DIS' = 'BRG';
  private area!: SVGGElement;
  private shown = '?';                                 // page whose group is attached to the SVG ('?' = none yet)
  /** v1.25 (the author 2026-10-25, video of OY-NCW's MFD: 'the slow refresh rate on the MFD'): a bezel key that changes the menu blanks the
   *  whole display, the menu comes back REDRAW_MENU ms later (the video: blank 0.45 s, line then labels by ~0.65 s); a key that changes
   *  the system page boxes its label at once and draws the page REDRAW_PAGE ms later (FUEL: ~0.25 s).  kind 0 = none. */
  private redraw = { t: 0, kind: 0 };
  public static REDRAW_MENU = 500; public static REDRAW_PAGE = 250;
  private engine!: EnginePage;
  // traffic + weather build
  private tcasL: TcasLayer | null = null; private wx: WxView | null = null; private wxMask!: SVGPathElement; private wxTest!: SVGGElement;
  private tcasPub: TcasPub | null = null; private tcasAt = 0; private tcasStoreAt = 0; private tcasRaw = '';
  private fman = 0; private fmanT = 0;                 // v0.54 FUEL SET LMAN (1) / RMAN (2) entry active; last knob click (acceleration)
  private knobMode = 0;                                // RADAR menu knob: 0 RNG, 1 GAIN, 2 TILT (16.6.2: RNG each time the menu is entered)
  private terrWas = 0; private alrtN = NaN;
  // v1.99TD: own EGPWS terrain picture (swept), runway data for it (DataStore DO328_GPWS_APTS from the FMS gauge)
  private terr: TerrainView | null = null; private aptsAt = -1e9; private apts: TerrState['apts'] = [];
  // v0.41 reversionary formats
  private mfdG!: SVGGElement; private revG!: SVGGElement; private revPfd: PfdPage | null = null; private revEic: EicasMain | null = null;
  private revShown = 'MFD';
  /** format selected for this DU by the reversionary control panel: MFD (NORM), PFD or EICAS */
  private revFormat(): 'MFD' | 'PFD' | 'EICAS' {
    const v = Math.round(num(this.idx === 2 ? REV.MFD2 : REV.MFD1));
    if (v === 0) { return 'MFD'; }
    return (this.idx === 2 ? v > 0 : v < 0) ? 'PFD' : 'EICAS';
  }
  get templateID(): string { return 'Do328Mfd'; }
  protected duId(): string { return this.idx === 2 ? 'MFD2' : 'MFD1'; }
  /** v1.44: page squeezed from row 12 to the visible top (DuBase.VIS_TOP) */
  protected topContentY(): number { return 12; }
  protected busIndex(): number { return this.idx === 2 ? BUS.DC_BUS_2 : BUS.DC_BUS_1; }
  protected cbId(): string { return this.idx === 2 ? 'A28' : 'A12'; }        // v0.28: CB MFD 2 / MFD 1 (overhead)
  protected dimVar(): string { return this.idx === 2 ? OHX.DIM_EFIS2_INNER : OHX.DIM_EFIS1_INNER; }

  private idxKnown = false;
  /** panel.cfg ?Index=1 / 2 - read on the first tick like the EFB (the Url attribute is not set yet in connectedCallback) */
  private resolveIdx(): void {
    let idx = 1;
    try { idx = this.instrumentIndex; } catch (e) { /* default 1 */ }
    const m = /[?&]Index=(\d+)/i.exec((this as unknown as HTMLElement).getAttribute('Url') || '');
    if (m) { idx = parseInt(m[1], 10); }
    this.idx = idx === 2 ? 2 : 1; this.idxKnown = true;
    this.map = new MapPage(this.mapHost, this.idx);
    // navigation format state survives a power cycle (L:vars); first load: MAP, 25 NM, idents and navaids on (photo)
    const p = `L:DO328_MFD${this.idx}_`;
    if (num(p + 'INIT') < 0.5) { setL(p + 'INIT', 1); setL(p + 'FMT', 0); setL(p + 'RNG', 2); setL(p + 'WPTID', 1); setL(p + 'NAVAPT', 1); }
    // traffic + weather build: TERR / RADAR power-up default (Fig. 89: GPWS map off, radar display on; the map enable is kept in battery-
    // backed RAM - an L:var here), TCAS traffic layer, radar / terrain picture
    if (num(p + 'INIT2') < 0.5) { setL(p + 'INIT2', 1); setL(DSP.radar(this.idx), 1); setL(DSP.terr(this.idx), 0); }
    try { this.tcasL = new TcasLayer(this.map.overlay, this.mapHost); } catch (e) { console.error('[DO328 MFD] tcas layer', e); }
    try { this.wx = new WxView(this.underlay, `do328_mfd${this.idx}_wx`); } catch (e) { console.error('[DO328 MFD] wx', e); }
    try { this.terr = new TerrainView(this.underlay, { cx: MAPG.cx, cy: MAPG.cy, r: MAPG.r, yMin: CLIP.y0, yMax: CLIP.y1 }); } catch (e) { console.error('[DO328 MFD] terrain', e); }
    // last page survives a power cycle within the flight (L:var per MFD)
    const saved = Math.round(num(`L:DO328_MFD${this.idx}_PAGE`)), names = Object.keys(this.pages);
    if (saved > 0 && saved <= names.length) { this.page = names[saved - 1]; this.menu = this.menuOf(this.page); }
  }

  protected build(page: SVGGElement): void {
    // traffic + weather build: radar / terrain picture under the SVG (WxView) and its mask (first: under everything else)
    this.mfdG = svg('g', {}, page);                                    // v0.41: the MFD formats (hidden in a reversionary format)
    this.wxMask = svg('path', { d: '', fill: C.black, 'fill-rule': 'evenodd' }, this.mfdG);
    const area = svg('g', {}, this.mfdG); this.area = area;
    this.mapHost = svg('g', {}, this.mfdG);
    this.revG = svg('g', {}, page); show(this.revG, false);
    try {
      this.mapBus = new EventBus(true);                                  // flow-event sync (shared/MapBus.ts)
      this.mapBus.getSubscriber<MapEvents>().on(MAP_FPL as 'do328_map_fpl').handle(p => { this.fpl = p; this.fplAt = Date.now(); });
      this.mapBus.getSubscriber<{ do328_tcas: TcasPub }>().on(MAP_TCAS as 'do328_tcas').handle(p => { this.tcasPub = p; this.tcasAt = Date.now(); });
    } catch (e) { console.error('[DO328 MFD] map bus', e); }
    try { this.facs = new MapFacs(); } catch (e) { console.error('[DO328 MFD] facilities', e); }
    // key order = the saved L:DO328_MFD<n>_PAGE index (1-based) - keep DOORS, APU first as before
    this.engine = new EnginePage(area);
    this.pages = {
      DOORS: new DoorsPage(area), APU: new ApuPage(area),
      'FLIGHT CONTROL': new FltCtlPage(area), HYDR: new HydPage(area), ENGINE: this.engine, FUEL: new FuelPage(area),
      ELECTR: new ElecPage(area), ECS: new EcsPage(area), 'ICE PROTECT': new IcePage(area),
      'CPCS/OXYGEN': new CpcsPage(area), 'SYS MAINT': new SysMaintPage(area), 'SENSOR DATA': new SensorPage(area),
    };
    Object.keys(this.pages).forEach(k => { show(this.pages[k].g, false); area.removeChild(this.pages[k].g); });   // attached when selected
    this.menuView = new MenuView(page, 0.882, 0.902, 0.937, C.cyan, 0.056, 0.934, MENU_STYLE_MFD);   // v1.34: taller condensed labels
    const M: Record<string, MenuDef> = {
      MAIN1: { title: 'MAIN 1/2', knob: 'RNG', items: [{ label: ['DISPLAY'], kind: 'sub', target: 'DISPLAY' }, { label: ['RADAR'], kind: 'sub', target: 'RADAR' }, { label: ['SYSTEM'], kind: 'sub', target: 'SYS1' },
        { label: ['FMS'], kind: 'sub', target: 'FMS' }, sel(['MFD', 'FORMAT'], '#FMT')] },
      // traffic + weather build: DISPLAY per TMJ 34 Fig. 90 (EGPWS 'enhanced configuration': TERR INHIBIT on key 3, TERR / RADAR on key 5)
      DISPLAY: { title: 'DISPLAY', knob: 'RNG', parent: 'MAIN1', groups: [{ label: 'PFD', k0: 1, k1: 2 }, { label: 'MFD', k0: 4, k1: 5 }], items: [
        { label: ['FD'], kind: 'sel', target: '#FD', box: () => num(DSP.fdOff(this.idx)) < 0.5 ? BOX.L0 : -1 },
        { label: ['SC CP'], kind: 'sel', target: '#SCCP', box: () => num(DSP.cp(this.idx)) > 0.5 ? BOX.W0R : BOX.W0L },
        { label: ['TERR', 'INHIBIT'], kind: 'sel', target: '#TINH', box: () => num(AUR.TERR_INHIB) > 0.5 ? BOX.BOTH : -1 },
        { label: ['TCAS'], kind: 'sel', target: '#TCAS', box: () => num(tcDsp(this.idx)) > 0.5 ? BOX.L0 : -1 },
        { label: ['TERR', 'RADAR'], kind: 'sel', target: '#TR', box: () => num(DSP.terr(this.idx)) > 0.5 ? BOX.L0 : num(DSP.radar(this.idx)) > 0.5 ? BOX.L1 : -1 }] },
      // RADAR / RADAR SUB (Primus 660) per TMJ 31 Fig. 49; knob '*' = RNG / GAIN / TILT
      RADAR: { title: 'RADAR', knob: 'RNG', parent: 'MAIN1', items: [
        { label: ['STBY', 'TEST'], kind: 'sel', target: '#STBY', box: () => { const m = this.wxSel(); return m === 0 ? BOX.L0 : m === 1 ? BOX.L1 : -1; } },
        { label: ['WX', 'GMAP'], kind: 'sel', target: '#WX', box: () => { const m = this.wxSel(); return m === 2 ? BOX.L0 : m === 3 ? BOX.L1 : -1; } },
        { label: ['GAIN', 'PRE VAR'], kind: 'sel', target: '#GAIN', box: () => num(WX.gain(this.idx)) > 0 ? BOX.W1R : BOX.W1L },
        { label: ['TILT'], kind: 'sel', target: '#TILT', box: () => this.knobMode === 2 ? BOX.L0 : -1 },
        { label: ['RADAR', 'SUB'], kind: 'sub', target: 'RSUB' }] },
      RSUB: { title: 'RADAR SUB', knob: 'RNG', parent: 'RADAR', items: [
        { label: ['SECTOR'], kind: 'sel', target: '#SECT', box: () => -1, dyn: () => ['SECTOR', num(WX.sect(this.idx)) > 0.5 ? '60' : '120'] },
        { label: ['TGT'], kind: 'sel', target: '#TGT', box: () => num(WX.tgt(this.idx)) > 0.5 ? BOX.L0 : -1 }, null,
        { label: ['RCT'], kind: 'sel', target: '#RCT', box: () => num(WX.rct(this.idx)) > 0.5 ? BOX.L0 : -1 }, null] },
      // MAIN 2/2 TEST (TMJ 34 Fig. 91): TCAS self test, EGPWS self test (boxed while it runs); the other tests are not modelled
      TEST: { title: 'TEST', knob: 'RNG', parent: 'MAIN2', items: [inert(['RADALT']), inert(['ADC/', 'AHRS']),
        { label: ['TCAS'], kind: 'sel', target: '#TTCAS', box: () => Math.round(num(TC.MODE)) === TMODE.TEST ? BOX.L0 : -1 }, inert(['EFIS/', 'EICAS']),
        { label: ['EGPWS'], kind: 'sel', target: '#TEGPWS', box: () => Math.round(num(AUR.MODE)) === 10 ? BOX.L0 : -1 }] },
      FMS: { title: 'FMS', knob: 'RNG', parent: 'MAIN1', items: [sel(['WAYPNT', 'IDENT'], '#WPTID'), sel(['NAVAID', 'AIR PRT'], '#NAVAPT'), sel(['SCROLL', 'FORE'], '#FORE'),
        sel(['SCROLL', 'BACK'], '#BACK'), { label: ['CURSOR'], kind: 'sub', target: 'CURSOR' }] },
      CURSOR: { title: 'CURSOR', knob: 'BRG', parent: 'FMS', items: [sel(['XFER'], '#XFER'), sel(['CLEAR'], '#CLEAR'), sel(['SCROLL', 'FORE'], '#FORE'),
        sel(['SCROLL', 'BACK'], '#BACK'), sel(['CURSOR', 'BRG'], '#CUR')] },
      MAIN2: { title: 'MAIN 2/2', knob: 'RNG', items: [{ label: ['TEST'], kind: 'sub', target: 'TEST' }, inert(['GND', 'MAINT']), inert(['FWC', 'MSG']), inert(['INHIBIT', 'CANCEL']), null] },
      SYS1: { title: 'SYSTEM 1/3', knob: 'RNG', parent: 'MAIN1', items: [sel(['FLIGHT', 'CONTROL'], 'FLIGHT CONTROL'), sel(['HYDR'], 'HYDR'), sel(['ENGINE'], 'ENGINE'), sel(['FUEL'], 'FUEL'), { label: ['NEXT'], kind: 'sub', target: 'SYS2' }] },
      // v0.51 FUEL SET (TMJ 31 Fig. 49: FUEL pushed again): LMAN / RMAN = magna-stick entry after a gauging failure before engine start
      // (v0.54: live - selectable only then (FqLogic MAN_OK); the knob becomes SET, 10 lb a click, 100 lb turned fast (INFERRED); the value
      // shows under the key and is counted down by the fuel used), RESET USED, ACTUAL / CALC (gauged or calculated quantities on the FUEL page)
      FSET: { title: 'FUEL SET', knob: 'RNG', parent: 'SYS1', items: [
        { label: ['LMAN', '-'], kind: 'sel', target: '#LMAN', box: () => this.fman === 1 ? BOX.L0 : -1, dyn: () => ['LMAN', manTxt(FUEL.MAN_L, '-')] },
        sel(['RESET', 'USED'], '#FRESET'), null,
        { label: ['ACTUAL', 'CALC'], kind: 'sel', target: '#FCALC', box: () => num(FUEL.SHOW_CALC) > 0.5 ? BOX.L1 : BOX.L0 },
        { label: ['RMAN', '----'], kind: 'sel', target: '#RMAN', box: () => this.fman === 2 ? BOX.L0 : -1, dyn: () => ['RMAN', manTxt(FUEL.MAN_R, '----')] }] },
      SYS2: { title: 'SYSTEM 2/3', knob: 'RNG', parent: 'MAIN1', items: [sel(['ELECTR'], 'ELECTR'), sel(['ECS'], 'ECS'), sel(['ICE', 'PROTECT'], 'ICE PROTECT'), sel(['APU'], 'APU'), { label: ['NEXT'], kind: 'sub', target: 'SYS3' }] },
      SYS3: { title: 'SYSTEM 3/3', knob: 'RNG', parent: 'MAIN1', items: [sel(['CPCS/', 'OXYGEN'], 'CPCS/OXYGEN'), sel(['DOORS'], 'DOORS'), sel(['SYS', 'MAINT'], 'SYS MAINT'), sel(['SENSOR', 'DATA'], 'SENSOR DATA'), { label: ['NEXT'], kind: 'sub', target: 'SYS1' }] },
    };
    this.menus = M; this.menu = 'MAIN1';
    // radar test pattern (INFERRED Primus pattern: green / yellow / red / magenta bands across the 120 deg sector)
    this.wxTest = svg('g', {}, this.mapHost);
    { const cols = [C.green, C.amber, C.red, C.magenta], r0 = MAPG.r * 0.25, dr = MAPG.r * 0.15, A2 = 60 * Math.PI / 180, cx = MAPG.cx, cy = MAPG.cy;
      cols.forEach((c, k) => {
        const ri = r0 + k * dr, ro = ri + dr * 0.7, pt = (r: number, sg: number): string => `${(cx + sg * r * Math.sin(A2)).toFixed(1)} ${(cy - r * Math.cos(A2)).toFixed(1)}`;
        svg('path', { d: `M ${pt(ri, -1)} A ${ri} ${ri} 0 0 1 ${pt(ri, 1)} L ${pt(ro, 1)} A ${ro} ${ro} 0 0 0 ${pt(ro, -1)} Z`, fill: c }, this.wxTest);
      }); }
  }
  private wxSel(): number { return Math.round(num(WX.mode(this.idx))); }
  private mapHost!: SVGGElement;
  private lv(k: string): string { return `L:DO328_MFD${this.idx}_${k}`; }
  private state(): MapState {
    return { fmt: Math.max(0, Math.min(2, Math.round(num(this.lv('FMT'))))), rng: Math.round(num(this.lv('RNG'))), wptId: num(this.lv('WPTID')) > 0.5,
      navApt: num(this.lv('NAVAPT')) > 0.5, des: this.des, cursor: this.menu === 'CURSOR' };
  }
  /** the plan if the FMS published within 15 s (unpowered FMS: no plan on the map) */
  private plan(now: number): DispPlan | null {
    // bus silent for 5 s: the data store copy (fallback transport); the FMS re-stores at least every 10 s (new seq), so an
    // unpowered FMS still ages out after 15 s
    if (now - this.fplAt > 5000 && now - this.storeAt > 2000) {
      this.storeAt = now;
      try {
        const v = storeGet(STORE_FPL);
        if (v && v !== this.storeRaw) { this.storeRaw = v; const p = JSON.parse(v) as DispPlan; if (p && p.legs) { this.fpl = p; this.fplAt = now; } }
      } catch (e) { /* bad JSON */ }
    }
    return this.fpl && now - this.fplAt < 15000 ? this.fpl : null;
  }
  private storeAt = 0; private storeRaw = '';
  private menuOf(p: string): string {
    for (const k of ['SYS1', 'SYS2', 'SYS3']) { if (this.menus[k].items.some(it => it && it.target === p)) { return k; } }
    return 'MAIN1';
  }
  protected preUpdate(): void { if (!this.idxKnown) { this.resolveIdx(); } }
  protected refresh(now: number): void {
    // v0.41: reversionary format (PFD / EICAS) from the pedestal panel
    const fmt = this.revFormat();
    if (fmt !== this.revShown) {
      this.revShown = fmt; const mfd = fmt === 'MFD';
      show(this.mfdG, mfd); show(this.revG, !mfd); this.menuView.setVisible(mfd);
      this.underlay.style.visibility = mfd ? 'visible' : 'hidden';
      this.frameMs = fmt === 'PFD' ? 33 : 66; this.knobSel = null;
      if (this.revPfd) { show(this.revPfd.g, fmt === 'PFD'); }
      if (this.revEic) { show(this.revEic.g, fmt === 'EICAS'); }
    }
    if (fmt === 'PFD') {
      if (!this.revPfd) { this.revPfd = new PfdPage(this.revG, this.idx); }
      this.revPfd.update(now, this.flash); return;
    }
    if (fmt === 'EICAS') {
      if (!this.revEic) { this.revEic = new EicasMain(this.revG); }
      this.revEic.update(now, this.flash); return;
    }
    // v1.25: redraw after a key (see redraw) - menu change: everything blank, then the menu and the format; page change: the page late
    const rt = now - this.redraw.t, menuBlank = this.redraw.kind === 1 && rt < Do328Mfd.REDRAW_MENU, pageBlank = this.redraw.kind === 2 && rt < Do328Mfd.REDRAW_PAGE,
      textBlank = this.redraw.kind === 3 && rt < Do328Mfd.REDRAW_MENU;          // v1.44: submenu key - the menu text only
    if (this.redraw.kind && !menuBlank && !pageBlank && !textBlank) { this.redraw.kind = 0; }
    this.menuView.setVisible(!menuBlank); this.menuView.setBodyVisible(!textBlank);
    show(this.area, !menuBlank && !pageBlank);
    this.menus.RADAR.knob = ['RNG', 'GAIN', 'TILT'][this.knobMode] || 'RNG';
    // v0.54: LMAN / RMAN entry ends when the menu is left or the entry is no longer possible (gauging back)
    if (this.fman && (this.menu !== 'FSET' || (Math.round(num(FUEL.MAN_OK)) & this.fman) === 0)) { this.fman = 0; }
    this.menus.FSET.knob = this.fman ? 'SET' : 'RNG';
    // only the selected page's group is in the SVG at all (detached groups cannot leak symbols onto another page)
    if (this.shown !== this.page) {
      const old = this.pages[this.shown], nu = this.pages[this.page];
      if (old && old.g.parentNode === this.area) { this.area.removeChild(old.g); }
      if (nu) { this.area.appendChild(nu.g); show(nu.g, true); }
      this.shown = this.page;
    }
    const p = this.pages[this.page];
    if (p) { p.update(now, this.flash); }
    // navigation format; v1.25 (the same video: 'the screen goes blank when you hit systems until you select a system to view'): in the
    // SYSTEM 1/3 - 3/3 menus with no page selected the display is blank (menu only) - no map, profile band, radar or traffic
    const sysBlank = !this.page && /^SYS[123]$/.test(this.menu);
    show(this.mapHost, !this.page && !sysBlank && !menuBlank && !pageBlank);
    if (!this.page && !sysBlank && this.map) {
      const st = this.state(), fpl = this.plan(now);
      this.menus.CURSOR.knob = this.curMode;
      this.menus.CURSOR.items[4] = sel(['CURSOR', this.curMode], '#CUR');
      if (st.navApt && this.facs) {
        const d = st.fmt === 1 ? MapPage.desPos(fpl, st) : null;
        this.facs.update(now, d ? d.lat : num('PLANE LATITUDE', 'degree latitude'), d ? d.lon : num('PLANE LONGITUDE', 'degree longitude'), RANGES[st.rng] || 25);
      }
      this.map.update(now, fpl, this.facs ? this.facs.list : [], st);
    }
    this.trafficWeather(now);
  }

  // ------------------------------------------------------------------------------------------------ traffic + weather build
  private gpwsOk(): boolean { const v = num('ELECTRICAL BUS VOLTAGE:19', 'volts'); return v > 98 && v < 132; }   // 115 V AC BUS 1 (AuralLogic)
  /** EGPWS terrain map on (17.8.1: the PFD leaves ARC / WX, the radar display goes off, MAP format) */
  private terrOn(on: boolean): void {
    const i = this.idx;
    setL(DSP.terr(i), on ? 1 : 0);
    if (on) {
      setL(DSP.radar(i), 0); setL(this.lv('FMT'), 0);
      if (Math.round(num(`L:DO328_PFD_FMT_${i}`)) === 2) { setL(`L:DO328_PFD_FMT_${i}`, 1); }
    }
  }
  /** pop-up: map format, 10 NM, no system page (17.8.2 / 17.8.3 terrain; 13.5.5.1 a TCAS ALRT) */
  private popUp(): void {
    if (this.page) { this.page = ''; setL(`L:DO328_MFD${this.idx}_PAGE`, 0); }
    setL(this.lv('FMT'), 0); setL(this.lv('RNG'), 1);
  }
  private trafficWeather(now: number): void {
    const i = this.idx, o = 3 - i;
    const sysBlank = !this.page && /^SYS[123]$/.test(this.menu), blank = this.redraw.kind === 1 || this.redraw.kind === 2;   // v1.25 (v1.44: not for a menu-text redraw)
    const st = this.state(), onMap = !this.page && !sysBlank && !blank && !!this.map, mapFmt = st.fmt === 0, range = RANGES[st.rng] || 25;
    // ---- EGPWS terrain map (TMJ 34 17.6 - 17.8): pop-up on a new look-ahead caution / warning
    const gpwsOk = this.gpwsOk(), inhib = num(AUR.TERR_INHIB) > 0.5, gTest = Math.round(num(AUR.MODE)) === 10, alert = Math.round(num(AUR.TERR));
    if (alert >= 2 && this.terrWas < 2 && gpwsOk && !inhib) { this.terrOn(true); this.popUp(); }
    this.terrWas = alert;
    const pfdWx = Math.round(num(`L:DO328_PFD_FMT_${i}`)) === 2;
    const terrSel = num(DSP.terr(i)) > 0.5, radarSel = num(DSP.radar(i)) > 0.5;
    const terrShown = onMap && mapFmt && terrSel && !radarSel && !pfdWx && gpwsOk && !inhib && !gTest;
    const tf = terrField(gTest, gpwsOk, inhib, terrShown);
    if (this.map) { this.map.setTerr(tf ? 'TERR' : '', tf ? tf.l2 : '', tf ? (tf.col === 'red' ? C.red : tf.col === 'amber' ? C.amber : C.cyan) : C.cyan); }
    // ---- weather radar (TMJ 34 ch. 16)
    const ws = wxState(this.wxSel(), Math.round(num(WX.mode(o))), num('SIM ON GROUND', 'bool') > 0.5, num(WX.PWR) > 0.5, num(WX.WARM) > 0.5);
    const radarOk = onMap && mapFmt && radarSel && !terrSel && range <= WX_MAX_RANGE;
    if (this.map) {
      const fail = ws === 'FAIL', g = Math.round(num(WX.gain(i)));
      const l2 = [num(WX.rct(i)) > 0.5 ? 'RCT' : '', num(WX.tgt(i)) > 0.5 ? 'TGT' : ''].filter(x => x).join(' ');
      // v1.34 (OY-NCJ + UHQ frames): STBY cyan (was white)
      this.map.setWx(fail ? 'WX' : ws, fail ? C.amber : ws === 'WX' || ws === 'GMAP' || ws === 'TEST' ? C.green : ws === 'STBY' ? C.cyan : C.white, fail ? '' : l2,
        fail ? null : Math.round(num(WX.tilt(i)) * 2) / 2, !fail && g > 0 ? `G ${g}%` : '');
    }
    show(this.wxTest, radarOk && ws === 'TEST');
    const pic: WxPic = terrShown ? 'TERR' : radarOk && (ws === 'WX' || ws === 'GMAP') ? ws : 'OFF';
    const sect = num(WX.sect(i)) > 0.5 ? 60 : 120;
    this.mask(pic, sect);
    // v1.99TD (the author: the terrain 'smoothly grows on screen' - the real picture is swept, TMJ 34 17.7): TERR is our own swept picture
    // (du/TerrainView.ts); the v0.34 Bing TERR picture only when the terrain service does not answer
    const terrOwn = this.terrain(now, terrShown, range, alert);
    if (this.wx) {
      this.wx.update(now, { pic: pic === 'TERR' && terrOwn ? 'OFF' : pic, cx: MAPG.cx, cy: MAPG.cy, r: MAPG.r, rangeNm: range, lat: num('PLANE LATITUDE', 'degree latitude'), lon: num('PLANE LONGITUDE', 'degree longitude'),
        hdgTrue: num('PLANE HEADING DEGREES TRUE', 'degree'), sectorDeg: sect, gain: Math.round(num(WX.gain(i))), gearDown: num('GEAR HANDLE POSITION', 'bool') > 0.5,
        terrAlert: alert, tilt: num(WX.tilt(i)) });
    }
    // ---- TCAS (TMJ 34 13.5): TCAS ALRT push pops the display up at 10 NM in MAP when it is off (13.5.5.1 a)
    const an = num(tcAlrtPush(i));
    if (isNaN(this.alrtN)) { this.alrtN = an; }
    if (an !== this.alrtN) { this.alrtN = an; if (num(tcDsp(i)) < 0.5) { setL(tcDsp(i), 1); this.popUp(); } }
    if (this.tcasL) {
      if (now - this.tcasAt > 3000 && now - this.tcasStoreAt > 1000) {                    // bus silent: data store copy
        this.tcasStoreAt = now;
        try { const v = storeGet(STORE_TCAS); if (v && v !== this.tcasRaw) { this.tcasRaw = v; const p = JSON.parse(v) as TcasPub; if (p && p.tgts) { this.tcasPub = p; } } } catch (e) { /* */ }
      }
      const mode = Math.round(num(TC.MODE)), sel = num(tcDsp(i)) > 0.5, test = num(TC.TEST_MFD) > 0.5;
      const pub = this.tcasPub && Math.abs(now - this.tcasPub.t) < 5000 ? this.tcasPub : null;
      const ann = onMap && mapFmt && sel;
      const on = ann && range <= 25 && (test || mode === TMODE.TAONLY || mode === TMODE.TARA);    // 50 NM and more: no TCAS display (13.5.7)
      const ppn = MAPG.r / range;
      this.tcasL.update({ on, ann, test, cx: MAPG.cx, cy: MAPG.cy, ppn, rMax: MAPG.r, y0: CLIP.y0, y1: CLIP.y1,
        lat: num('PLANE LATITUDE', 'degree latitude'), lon: num('PLANE LONGITUDE', 'degree longitude'), hdgTrue: num('PLANE HEADING DEGREES TRUE', 'degree'),
        band: Math.round(num(tcBand(i))), fl: num(tcAlt(i)) > 0.5, mode, tgts: pub ? pub.tgts : [], age: pub ? now - pub.t : 0 });
    }
  }
  /** v1.99TD: the swept EGPWS terrain picture; false = cannot draw it (Bing fallback) */
  private terrain(now: number, on: boolean, range: number, alert: number): boolean {
    if (!this.terr) { return false; }
    if (on && now - this.aptsAt > 2000) {
      this.aptsAt = now;
      try {
        const v = storeGet('DO328_GPWS_APTS'), j = v ? JSON.parse(v) as { t: number; apts: TerrState['apts'] } : null;
        this.apts = j && Array.isArray(j.apts) && Math.abs(Date.now() - j.t) < 120000 ? j.apts : [];
      } catch (e) { this.apts = []; }
    }
    const gear = Math.min(num('GEAR CENTER POSITION', 'percent over 100'), num('GEAR LEFT POSITION', 'percent over 100'), num('GEAR RIGHT POSITION', 'percent over 100'));
    try {
      return this.terr.update(now, on, { rangeNm: range, lat: num('PLANE LATITUDE', 'degree latitude'), lon: num('PLANE LONGITUDE', 'degree longitude'),
        hdgTrue: num('PLANE HEADING DEGREES TRUE', 'degree'), trkTrue: num('GPS GROUND TRUE TRACK', 'degrees'), altFt: num('PLANE ALTITUDE', 'feet'),
        vsFpm: num('VERTICAL SPEED', 'feet per minute'), gsKt: num('GROUND VELOCITY', 'knots'), gearDown: gear > 0.99, alert, apts: this.apts });
    } catch (e) { console.error('[DO328 MFD] terrain', e); return false; }
  }
  /** black over the picture outside the map area (circle + map rows) - and outside the sector for the ground map */
  private mask(pic: WxPic, sect: number): void {
    if (pic === 'OFF' || pic === 'WX') { setA(this.wxMask, 'd', ''); return; }
    const { cx, cy, r } = MAPG, pts: string[] = [];
    const add = (a: number): void => { const y = Math.max(CLIP.y0, Math.min(CLIP.y1, cy - r * Math.cos(a))); pts.push(`${(cx + r * Math.sin(a)).toFixed(1)} ${y.toFixed(1)}`); };
    if (pic === 'TERR') { for (let d = 0; d < 360; d += 3) { add(d * Math.PI / 180); } }
    else { pts.push(`${cx} ${cy}`); for (let d = -sect / 2; d <= sect / 2 + 0.01; d += 2) { add(d * Math.PI / 180); } }
    // v0.34 (route test, the author: the terrain picture 'exceeds the area it should be in'): the heading-up terrain image is a ROTATED square,
    // so its corners reached past the old mask square (r + 4) - into the corners and the vertical profile band.  The mask now covers the
    // whole display except the picture area.
    setA(this.wxMask, 'd', `M 0 0 L ${W} 0 L ${W} ${H} L 0 ${H} Z M ${pts.join(' L ')} Z`);
  }
  protected onPowerUp(): void { if (this.idxKnown) { setL(tcDsp(this.idx), 0); } }                // 13.5.9.2: power-up = TCAS display off
  /** knob: RNG (CW = longer range); in the CURSOR menu it moves the free designator by bearing (1 deg) or distance (range / 25) */
  protected knobNormal(d: number): void {
    const rf = this.revFormat();                                       // v0.41: EICAS format = CAS scrolling, PFD format = nothing
    if (rf !== 'MFD') { if (rf === 'EICAS' && this.revEic) { this.revEic.scrollBy(d); } return; }
    if (this.menu === 'CURSOR') { this.moveCursor(d); return; }
    if (this.menu === 'FSET' && this.fman) {                          // v0.54: magna-stick quantity for the failed wing
      const k = this.fman === 1 ? FUEL.MAN_L : FUEL.MAN_R, cur = Math.max(0, Math.round(num(k)) - 1), t = Date.now();
      const step = t - this.fmanT < 150 ? 100 : 10; this.fmanT = t;
      setL(k, Math.max(0, Math.min(4100, Math.round((cur + d * step) / 10) * 10)) + 1); return;
    }
    if (this.menu === 'RADAR' && this.knobMode === 1) { const v = WX.gain(this.idx); setL(v, Math.max(5, Math.min(100, Math.round(num(v)) + 5 * d))); return; }
    if (this.menu === 'RADAR' && this.knobMode === 2) { const v = WX.tilt(this.idx); setL(v, Math.max(-15, Math.min(15, Math.round(num(v) * 2) / 2 + 0.5 * d))); return; }
    setL(this.lv('RNG'), Math.max(0, Math.min(RANGES.length - 1, Math.round(num(this.lv('RNG'))) + d)));
  }
  protected selected(it: MenuItem): boolean {
    if (it.kind !== 'sel') { return false; }
    if (it.target === '#WPTID') { return num(this.lv('WPTID')) > 0.5; }
    if (it.target === '#NAVAPT') { return num(this.lv('NAVAPT')) > 0.5; }
    if (it.target === '#CUR') { return true; }
    return it.target === this.page;
  }
  private aircraft(): { lat: number; lon: number } { return { lat: num('PLANE LATITUDE', 'degree latitude'), lon: num('PLANE LONGITUDE', 'degree longitude') }; }
  /** CURSOR: the designator becomes a free point (bearing / distance from the aircraft) */
  private freeCursor(): { lat: number; lon: number } {
    if (!this.des.free) {
      const p = MapPage.desPos(this.plan(Date.now()), this.state()), a = this.aircraft();
      const rng = RANGES[Math.round(num(this.lv('RNG')))] || 25;
      this.des = { gi: -1, follow: false, free: p ? { lat: p.lat, lon: p.lon } : destPoint(a.lat, a.lon, num('PLANE HEADING DEGREES TRUE', 'degree'), rng / 4) };
    }
    return this.des.free as { lat: number; lon: number };
  }
  private moveCursor(d: number): void {
    const f = this.freeCursor(), a = this.aircraft(), rng = RANGES[Math.round(num(this.lv('RNG')))] || 25;
    let [b, dist] = brgDist(a.lat, a.lon, f.lat, f.lon);
    if (this.curMode === 'BRG') { b += d; } else { dist = Math.max(0, dist + d * Math.max(0.5, rng / 25)); }
    this.des = { gi: -1, follow: false, free: destPoint(a.lat, a.lon, b, dist) };
  }
  /** SCROLL FORE / BACK: designator to the next / previous flight plan waypoint (from the TO waypoint on) */
  private scrollDes(d: number): void {
    const fpl = this.plan(Date.now()); if (!fpl || !fpl.valid || fpl.act < 0) { return; }
    const cands = fpl.legs.filter((l, k) => k >= fpl.act && !(l.f & (LF.DISC | LF.NOSYM)) && isFinite(l.lat));
    if (!cands.length) { return; }
    const cur = MapPage.desPos(fpl, this.state());
    let k = cur && cur.gi >= 0 ? cands.findIndex(l => l.gi === cur.gi) : -1;
    if (k < 0) { k = d > 0 ? -1 : 0; }
    k = Math.max(0, Math.min(cands.length - 1, k + d));
    this.des = { gi: cands[k].gi, free: null, follow: false };
  }
  /** pressing a page selects it; pressing the selected page again returns to the map format - except the 'PUSH TWICE' keys of TMJ 31
   *  Fig. 49: ENGINE again = RESET EXCEEDANCES (direct, the RESET sub-menu is not modelled), FUEL again = FUEL SET and SYS MAINT again
   *  = MAX BRAKE TEMP RESET (sub-menus not modelled yet: the page stays) */
  protected onSelect(it: MenuItem): void {
    const t = it.target || '';
    if (t.charAt(0) === '#') {
      const i = this.idx, tog = (v: string): void => setL(v, num(v) > 0.5 ? 0 : 1);
      // traffic + weather build: DISPLAY / RADAR / RADAR SUB / TEST
      if (t === '#FD') { tog(DSP.fdOff(i)); return; }
      if (t === '#SCCP') { tog(DSP.cp(i)); return; }
      if (t === '#TINH') { tog(AUR.TERR_INHIB); return; }
      if (t === '#TCAS') { tog(tcDsp(i)); return; }
      if (t === '#TR') { const [r, m] = terrRadarNext(num(DSP.radar(i)) > 0.5, num(DSP.terr(i)) > 0.5); if (m) { this.terrOn(true); } else { setL(DSP.terr(i), 0); setL(DSP.radar(i), r ? 1 : 0); } return; }
      if (t === '#STBY') { setL(WX.mode(i), this.wxSel() === 0 ? 1 : 0); return; }
      if (t === '#WX') { setL(WX.mode(i), this.wxSel() === 2 ? 3 : 2); return; }
      if (t === '#GAIN') {
        const g = Math.round(num(WX.gain(i)));
        if (g <= 0) { setL(WX.gain(i), 100); this.knobMode = 1; }                                  // PRE -> VAR, knob = GAIN
        else if (this.knobMode !== 1) { this.knobMode = 1; }                                        // VAR, knob on RNG / TILT -> GAIN
        else { setL(WX.gain(i), 0); this.knobMode = 0; }                                            // INFERRED: again -> PRE, knob RNG
        return;
      }
      if (t === '#TILT') { this.knobMode = this.knobMode === 2 ? 0 : 2; return; }
      if (t === '#SECT') { tog(WX.sect(i)); return; }
      if (t === '#TGT') { tog(WX.tgt(i)); return; }
      if (t === '#RCT') { tog(WX.rct(i)); return; }
      if (t === '#TTCAS') { setL(TC.TEST_N, num(TC.TEST_N) + 1); return; }
      if (t === '#TEGPWS') { setL(AUR.TEST, 1); return; }
      if (t === '#FRESET') { for (const n of [1, 2]) { setL(n === 1 ? FUEL.USED_REF_1 : FUEL.USED_REF_2, num(`GENERAL ENG FUEL USED SINCE START:${n}`, 'pounds')); } return; }
      if (t === '#FCALC') { tog(FUEL.SHOW_CALC); return; }
      if (t === '#LMAN' || t === '#RMAN') {                            // v0.54: only after a gauging failure before that engine's start
        const side = t === '#LMAN' ? 1 : 2;
        if ((Math.round(num(FUEL.MAN_OK)) & side) !== 0) { this.fman = this.fman === side ? 0 : side; }
        return;
      }
      if (t === '#FMT') {
        // v0.85: MAP -> PLAN -> COMPASS -> MAP (TMJ 31 Fig. 58 compass display; INFERRED order)
        if (this.page) { this.page = ''; setL(`L:DO328_MFD${this.idx}_PAGE`, 0); } else { setL(this.lv('FMT'), (Math.max(0, Math.min(2, Math.round(num(this.lv('FMT'))))) + 1) % 3); }
      } else if (t === '#WPTID' || t === '#NAVAPT') { const k = t.substring(1); setL(this.lv(k), num(this.lv(k)) > 0.5 ? 0 : 1); }
      else if (t === '#FORE' || t === '#BACK') { this.scrollDes(t === '#FORE' ? 1 : -1); }
      else if (t === '#CLEAR') { this.des = { gi: -1, free: null, follow: true }; }
      else if (t === '#CUR') { this.freeCursor(); this.curMode = this.curMode === 'BRG' ? 'DIS' : 'BRG'; }
      else if (t === '#XFER') {
        const p = MapPage.desPos(this.plan(Date.now()), this.state());
        if (p && this.mapBus) {
          const text_ = p.id && !this.des.free ? p.id : fmtLatLonEntry(p.lat, p.lon);
          const n = Date.now() * 10 + this.idx + (++this.xferN % 10) / 10;
          this.mapBus.pub(MAP_XFER as 'do328_map_xfer', { n, text: text_ }, true, false);
          storeSet(STORE_XFER, `${n}|${text_}`);
        }
      }
      return;
    }
    if (this.page === it.target && it.target === 'ENGINE') { this.engine.resetExceedances(); return; }
    if (this.page === it.target && it.target === 'FUEL') { this.menu = 'FSET'; return; }               // v0.51: FUEL again = FUEL SET
    if (this.page === it.target && it.target === 'SYS MAINT') { return; }
    this.page = this.page === it.target ? '' : (it.target || '');
    const names = Object.keys(this.pages);
    setL(`L:DO328_MFD${this.idx}_PAGE`, this.page ? names.indexOf(this.page) + 1 : 0);
  }
  protected backAtTop(): void { this.menu = this.menu === 'MAIN1' ? 'MAIN2' : 'MAIN1'; }
  /** entering the CURSOR menu frees the designator (the knob then moves it) */
  protected key(k: number): void {
    if (this.revFormat() !== 'MFD') { return; }                        // v0.41: no MFD menu in a reversionary format
    const before = this.menu, pageBefore = this.page, fmtOf = (m: string): string => (!this.page && /^SYS[123]$/.test(m) ? 'blank' : this.page || 'nav');
    super.key(k);
    // v1.25: redraw lag (see redraw); v1.44: the full blank only when the format changes, else the menu text only (kind 3)
    if (this.menu !== before) { this.redraw = { t: Date.now(), kind: fmtOf(this.menu) !== fmtOf(before) ? 1 : 3 }; }
    else if (this.page !== pageBefore) { this.redraw = { t: Date.now(), kind: 2 }; }
    if (this.menu === 'CURSOR' && before !== 'CURSOR') { this.freeCursor(); }
    if (this.menu === 'RADAR' && before !== 'RADAR' && before !== 'RSUB') { this.knobMode = 0; }   // 16.6.2: knob = RNG when the menu is entered
    if (this.menu !== 'RADAR') { this.knobMode = this.menu === 'RSUB' ? this.knobMode : 0; }
  }
}

registerInstrument('do328-mfd', Do328Mfd as unknown as CustomElementConstructor);
