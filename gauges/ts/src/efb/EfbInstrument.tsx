/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET EFB (iPad mini on the side window).  v0.45: iPad-style shell (Shell.ts) with apps - 328 Systems (the check / debug pages
// below), SimBrief, W&B, QRH, Charts, Settings.  The "328 SYSTEMS" pages: ELEC first.
// Shows the electrical network like the EICAS ELECTR synoptic, mirrors the overhead ELECTRIC panel as touch buttons (so the
// logic can be flown before the overhead click spots exist), injects failures and lists every contactor, bus and source.
// Reads sim variables only; the logic lives in the systems host.
import { BATT, BUS, CIRC, CONTACTORS, EXT, GEN, LINE, LINE_NOTES } from '../shared/ElecTopology';
import { HACC, HLINE, HPUMP, HRES, HVALVE } from '../shared/HydTopology';
import { AIR, APU, BRK, EFB, ELEC, ENG, FAIL, FailKey, FIRE, FUEL, GEARX, HYD, ICE, LEVER, LT, LTS, MISC, NWS, OH, OhKey } from '../shared/LVars';
import { CBS, LTX, OHX } from '../shared/OhGen';
import { CAS_TABLE, CAS_WORDS } from '../shared/CasTable';
import { DOOR_LIST, readDoors } from '../shared/Doors';
import { AUR, CAS as CASV, DOORFAIL, OXY } from '../shared/LVars';
import { AURAL } from '../shared/AuralTable';
import { TC, TEST_SCEN } from '../shared/TcasDefs';
import { AppDef, Shell } from './Shell';
import { Scroller, el, onTap } from './ui';
import { ElecSchematic } from './ElecSchematic';
import { FuelSchematic } from './FuelSchematic';
import { HydSchematic } from './HydSchematic';
import { AirSchematic } from './AirSchematic';
import { IceSchematic } from './IceSchematic';
import { ApuSchematic, EngSchematic } from './EngSchematic';
import { STATE } from './state';
import { simbriefApp } from './apps/SimBriefApp';
import { wbApp } from './apps/WbApp';
import { settingsApp } from './apps/SettingsApp';
import { chartsApp, clockWidget, flightWidget, loadWidget } from './apps/Misc';
import { qrhApp } from './apps/QrhApp';
import { failuresApp } from './apps/FailuresApp';
import { gsxApp } from './apps/GsxApp';
import { perfApp } from './apps/PerfApp';
import { cabinApp } from './apps/CabinApp';
import { extDcAvail } from '../shared/Gse';

const num = (name: string, unit = 'number'): number => SimVar.GetSimVarValue(name, unit) as number;
const setL = (name: string, v: number): void => { SimVar.SetSimVarValue(name, 'number', v); };
const dcOk = (v: number): boolean => v > 18 && v < 32;
const acOk = (v: number): boolean => v > 98 && v < 132;

interface PbDef { key: OhKey; label: string; up?: [keyof typeof LT, string, string]; lo?: [keyof typeof LT, string, string]; mom?: boolean; ann?: boolean; }
// legend: [lamp, text, colour class]
const DC_PBS: PbDef[][] = [
  [{ key: 'NONESS_1', label: 'NON-ESS 1', up: ['NONESS_1_BAR', '|', 'w'], lo: ['NONESS_1_OFF', 'OFF', 'w'] },
    { key: 'DC_TIE', label: 'TIE', up: ['DC_TIE_CLOSED', '—', 'w'], lo: ['DC_TIE_OPEN', '|', 'w'] },
    { key: 'NONESS_2', label: 'NON-ESS 2', up: ['NONESS_2_BAR', '|', 'w'], lo: ['NONESS_2_OFF', 'OFF', 'w'] }],
  [{ key: 'GEN_LH', label: 'GEN LH', up: ['GEN_LH_FAIL', 'FAIL', 'a'], lo: ['GEN_LH_OFF', 'OFF', 'w'] },
    { key: 'BAT_1', label: 'BAT 1', up: ['BAT_1_FAIL', 'FAIL', 'a'], lo: ['BAT_1_OFF', 'OFF', 'w'] },
    { key: 'EXT_DC', label: 'EXT', up: ['EXT_DC_AVAIL', 'AVAIL', 'g'], lo: ['EXT_DC_ON', 'ON', 'w'] },
    { key: 'GEN_APU', label: 'GEN APU', up: ['GEN_APU_FAIL', 'FAIL', 'a'], lo: ['GEN_APU_ON', 'ON', 'w'] },
    { key: 'BAT_2', label: 'BAT 2', up: ['BAT_2_FAIL', 'FAIL', 'a'], lo: ['BAT_2_OFF', 'OFF', 'w'] },
    { key: 'GEN_RH', label: 'GEN RH', up: ['GEN_RH_FAIL', 'FAIL', 'a'], lo: ['GEN_RH_OFF', 'OFF', 'w'] }],
];
const AC_PBS: PbDef[][] = [
  [{ key: 'ALT_LH', label: 'ALT LH', up: ['ALT_LH_FAIL', 'FAIL', 'a'], lo: ['ALT_LH_OFF', 'OFF', 'w'] },
    { key: 'AC_TIE', label: 'AC TIE', up: ['AC_TIE_CLOSED', '—', 'w'], lo: ['AC_TIE_OPEN', '|', 'w'] },
    { key: 'ALT_RH', label: 'ALT RH', up: ['ALT_RH_FAIL', 'FAIL', 'a'], lo: ['ALT_RH_OFF', 'OFF', 'w'] }],
  [{ key: 'EXT_AC', label: 'EXT AC', up: ['EXT_AC_AVAIL', 'AVAIL', 'g'], lo: ['EXT_AC_ON', 'ON', 'b'] },
    { key: 'INV_1', label: 'INV 1', up: ['INV_1_FAIL', 'FAIL', 'a'], lo: ['INV_1_OFF', 'OFF', 'w'] },
    { key: 'INV_2', label: 'INV 2', up: ['INV_2_FAIL', 'FAIL', 'a'], lo: ['INV_2_OFF', 'OFF', 'w'] }],
];
const FAILS: [FailKey, string][] = [['GEN_LH', 'GEN LH'], ['GEN_APU', 'GEN APU'], ['GEN_RH', 'GEN RH'], ['BAT_1', 'BAT 1'], ['BAT_2', 'BAT 2'],
  ['ALT_LH', 'ALT LH'], ['ALT_RH', 'ALT RH'], ['INV_1', 'INV 1'], ['INV_2', 'INV 2'], ['TRU', 'TRU'], ['APU', 'APU'],
  ['AOA_L', 'AOA L'], ['AOA_R', 'AOA R']];   // v0.29: stall warning sides (SpsLogic)

type Upd = () => void;

class Do328Efb extends BaseInstrument {
  private upd: Upd[] = [];
  private last = 0;
  private lastAlive = -1;
  private aliveSeen = 0;
  // brightness (slider position 0..1; the black overlay dims the page, the material's emissive scale sets the maximum)
  private brt = 1;
  private brtInit = false;
  private brtSide: 'L' | 'R' = 'L';
  private brtWritten = -1;
  private brtWriteT = 0;
  private dim: HTMLElement | null = null;

  get templateID(): string { return 'Do328Efb'; }
  get isInteractive(): boolean { return true; }

  /** Always powered: the sim's BaseInstrument blanks the screen and stops updating when it thinks the panel has no power
   *  (cold & dark). The iPad has its own battery; the systems host is the BPCU and must run on the hot buses. */
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const root = ((this as unknown as HTMLElement).querySelector('#InstrumentContent') || document.getElementById('InstrumentContent')) as HTMLElement | null;
    const boot = document.getElementById('Do328Boot');
    try {
      if (!root) { throw new Error('#InstrumentContent not found'); }
      this.build(root);
      if (boot) { boot.style.display = 'none'; }
    } catch (e) {
      // show the failure on the iPad itself - no debugger needed
      if (boot) { boot.textContent = '328 SYSTEMS - page build failed: ' + String(e && (e as Error).stack || e); }
    }
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 200) { return; }               // 5 Hz page refresh
    this.last = now;
    try { this.brtUpdate(); } catch (e) { /* keep the page alive */ }
    for (const u of this.upd) { try { u(); } catch (e) { /* keep the page alive */ } }
  }

  // ======================================================================== page
  /** v0.45: the iPad shell; the 328 SYSTEMS pages become the '328 Systems' app */
  private build(root: HTMLElement): void {
    STATE.init();
    const shell = new Shell(root, num);
    shell.brightness = { get: () => this.brt, set: (v: number) => this.setBrt(v) };
    const sys: AppDef = { id: 'systems', name: '328 Systems', icon: 'systems', tile: 't-sys', dark: true, build: (r: HTMLElement) => this.buildSystems(r) };
    shell.buildHome([sys, simbriefApp(), wbApp(), perfApp(), qrhApp(), failuresApp(() => (this.brtSide === 'R' ? 2 : 1)), gsxApp(), cabinApp(), chartsApp(), settingsApp()], ['simbrief', 'wb', 'qrh', 'charts'],
      [flightWidget(shell), clockWidget(), loadWidget(shell)]);
    this.dim = el('div', 'dim', shell.root);                         // last child: dims everything, never takes clicks
    this.upd.push(() => { STATE.poll(); shell.update(); });
    (window as unknown as Record<string, unknown>).__do328Efb = { shell, state: STATE };   // preview harness / debugging
  }

  private buildSystems(appv: HTMLElement): void {
    const app = el('div', 'sys', appv);
    const head = el('div', 'sys-head', app);
    el('div', 'sys-title', head, '328 Systems');
    const host = el('span', 'sb-host', head, 'HOST');
    this.upd.push(() => {
      const a = num(ELEC.HOST_ALIVE);
      if (a !== this.lastAlive) { this.lastAlive = a; this.aliveSeen = Date.now(); }
      const ok = Date.now() - this.aliveSeen < 1500;
      host.textContent = ok ? 'SYSTEMS HOST \u25cf' : 'SYSTEMS HOST OFFLINE';
      host.className = 'sb-host ' + (ok ? 'ok' : 'bad');
    });
    const tabs = el('div', 'tabs', app);
    const sc = new Scroller(el('div', 'sys-body', app)); const pgs = sc.inner;
    const p1 = el('div', 'page', pgs), p2 = el('div', 'page', pgs), p3 = el('div', 'page', pgs);
    const p4 = el('div', 'page', pgs), p5 = el('div', 'page', pgs), p6 = el('div', 'page', pgs);
    // v1.93e (the author 2026-11-18, design r2 + D-DIN approved, "You can deploy"): the ELEC page is the live pilot's-guide schematic; the old
    // synoptic + overhead replica (buildSynoptic / buildPanel) are no longer shown
    p1.classList.add('esc-page'); new ElecSchematic(p1, this.upd, num, setL);
    this.buildFails(el('div', 'card', p2));
    this.buildTables(el('div', 'card', p2));
    // v1.93k: the APU page is the live APU cut-away + start sequence; the overhead APU panel (MASTER / STOP / START) stays below it
    p3.classList.add('esc-page'); new ApuSchematic(p3, this.upd, num, setL);
    const apuCtl = el('div', '', p3); apuCtl.style.padding = '14px 12px 0'; this.buildApu(el('div', 'card', apuCtl), true);
    // v1.93f (the author 2026-11-18, fuel design r2: "Looks much better deploy"): the FUEL page is the live fuel schematic (buildFuel no longer shown)
    // v1.93h (the author 2026-11-18, hydraulics design r2 with brake temps: "Looks great. Deploy"): the HYD page is the live hydraulics schematic
    // (buildHyd no longer shown)
    // v1.93j (the author 2026-11-18, ice design r1: "Deploy"): the ICE page is the live ice & rain protection plan view (buildIce no longer shown)
    p4.classList.add('esc-page'); new IceSchematic(p4, this.upd, num, setL); p5.classList.add('esc-page'); new FuelSchematic(p5, this.upd, num, setL); p6.classList.add('esc-page'); new HydSchematic(p6, this.upd, num, setL);
    // v3 overhead completion: FIRE / ENG / AIR / LIGHTS / CB pages
    const p7 = el('div', 'page', pgs), p8 = el('div', 'page', pgs), p9 = el('div', 'page', pgs), p10 = el('div', 'page', pgs), p11 = el('div', 'page', pgs);
    // v1.93i (the author 2026-11-18, bleed / air design r2 with the fuselage overlay: "Incredible. Deploy"): the AIR page is the live bleed /
    // packs / zones / pressurisation schematic (buildAir no longer shown)
    // v1.93k: the ENG page is the live engine cut-aways; the start panel and the thrust lever CUT OFF / IDLE chips stay below them
    p8.classList.add('esc-page'); new EngSchematic(p8, this.upd, num, setL);
    const engCtl = el('div', '', p8); engCtl.style.padding = '14px 12px 0'; this.buildEng(engCtl, true);
    this.buildFire(p7); p9.classList.add('esc-page'); new AirSchematic(p9, this.upd, num, setL); this.buildLights(p10); this.buildCb(p11);
    const p12 = el('div', 'page', pgs); this.buildCas(p12);
    const p13 = el('div', 'page', pgs); this.buildAural(p13);
    const pages: [string, HTMLElement | null][] = [['ELEC', p1], ['ELEC DATA', p2], ['APU', p3], ['ICE', p4], ['FUEL', p5], ['HYD', p6],
      ['FIRE', p7], ['ENG', p8], ['AIR', p9], ['LIGHTS', p10], ['CB', p11], ['CAS', p12], ['AURAL', p13]];
    const tabEls: HTMLElement[] = [];
    const show = (i: number): void => {
      pages.forEach(([, pg], j) => { if (pg) { pg.style.display = i === j ? 'block' : 'none'; } });
      tabEls.forEach((t, j) => { t.className = 'tab' + (j === i ? ' on' : (pages[j][1] ? '' : ' off')); });
      sc.top();
    };
    pages.forEach(([t, pg], i) => { const d = el('div', 'tab', tabs, t); tabEls.push(d); if (pg) { onTap(d, () => show(i)); } });
    show(0);
  }

  // ------------------------------------------------------------------------ screen brightness
  /** Slider position -> luminance factor: square law (roughly perceptual), never fully dark (min 2 %). */
  private static lum(s: number): number { return 0.02 + 0.98 * s * s; }

  private setBrt(v: number): void {
    this.brt = Math.min(1, Math.max(0, Math.round(v * 100) / 100));
    this.applyBrt();
    this.brtWritten = Math.round(this.brt * 100); this.brtWriteT = Date.now();
    SimVar.SetSimVarValue(this.brtSide === 'L' ? EFB.BRT_L : EFB.BRT_R, 'number', this.brtWritten);
    try { SetStoredData('DO328_EFB_BRT_' + this.brtSide, String(this.brt)); } catch (e) { /* storage not ready - session only */ }
  }

  private applyBrt(): void {
    if (this.dim) { this.dim.style.opacity = String(1 - Do328Efb.lum(this.brt)); }   // v0.33c: slider only (no auto-brightness)
  }

  /** First tick: which iPad (panel.cfg '?Index=1' = left / captain, '?Index=2' = right / first officer), restore the saved level.
   *  Later ticks: follow L:DO328_EFB_BRT_L/R if something else (a binding, the debugger) changes it. */
  private brtUpdate(): void {
    if (!this.brtInit) {
      let idx = 1;
      try { idx = this.instrumentIndex; } catch (e) { /* default left */ }
      const url = (this as unknown as HTMLElement).getAttribute('Url') || '';
      const m = /[?&]Index=(\d+)/i.exec(url); if (m) { idx = parseInt(m[1], 10); }
      this.brtSide = idx === 2 ? 'R' : 'L';
      let saved = NaN;
      try { saved = parseFloat(GetStoredData('DO328_EFB_BRT_' + this.brtSide)); } catch (e) { /* none */ }
      this.brtInit = true;
      // v1.99R (the author 2026-11-24: "the efb starts extremely dim every reset"): a flight restart clears every L:var while the old gauges
      //   still run - the old iPad adopted that 0 as a new level and saved it, so the restarted one came up at the 2 % minimum.  A saved 0
      //   now restores full brightness, and a 0 read back from the L:var is never adopted (it is put back instead).
      this.setBrt(isFinite(saved) && saved > 0 ? saved : 1);
      return;
    }
    const lv = Math.round(num(this.brtSide === 'L' ? EFB.BRT_L : EFB.BRT_R));
    if (lv <= 0 && this.brtWritten > 0) {                              // v1.99R: L:var cleared (flight restart / reset) - put ours back
      if (Date.now() - this.brtWriteT > 600) { this.brtWriteT = Date.now(); SimVar.SetSimVarValue(this.brtSide === 'L' ? EFB.BRT_L : EFB.BRT_R, 'number', this.brtWritten); }
      return;
    }
    // adopt only a change made by someone else (not our own write still in flight)
    if (lv !== this.brtWritten && Date.now() - this.brtWriteT > 600) { this.setBrt(lv / 100); }
  }

  // ------------------------------------------------------------------------ DC / AC synoptic (after EICAS ELECTR, TMJ Fig. 50-52)
  private buildSynoptic(card: HTMLElement): void {
    el('div', 'card-title', card, 'DC POWER');
    const g = el('div', 'syn', card);
    const bar = (name: string, b: keyof typeof BUS, x: number, y: number, w: number): void => {
      const d = el('div', 'bus', g); d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px';
      const t = el('div', 'bus-t', g, name); t.style.left = x + 'px'; t.style.top = (y - 17) + 'px'; t.style.width = w + 'px';
      this.upd.push(() => { const ok = dcOk(num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts')); d.className = 'bus ' + (ok ? 'ok' : 'bad'); t.className = 'bus-t ' + (ok ? 'okt' : 'badt'); });
    };
    const val = (x: number, y: number, fn: () => [string, string]): void => {
      const d = el('div', 'val', g); d.style.left = x + 'px'; d.style.top = y + 'px';
      this.upd.push(() => { const [s, c] = fn(); d.textContent = s; d.className = 'val ' + c; });
    };
    const busVal = (b: keyof typeof BUS): [string, string] => { const v = num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts'); return [v.toFixed(1) + ' V', dcOk(v) ? 'w' : 'a']; };
    const line = (x: number, y: number, w: number, h: number, ln?: string): void => {
      const d = el('div', 'wire', g); d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px';
      if (ln) { this.upd.push(() => { d.className = 'wire ' + (num(`LINE CONNECTION ON:${(LINE as Record<string, number>)[ln]}`, 'bool') > 0.5 ? 'on' : 'off'); }); }
    };
    // top row: NON-ESS 1 | BUS 1 | ESSENTIAL | BUS 2 | NON-ESS 2
    bar('NON-ESS 1', 'NON_ESS_1', 10, 26, 100); bar('BUS 1', 'DC_BUS_1', 130, 26, 90); bar('ESSENTIAL', 'ESS_BUS', 250, 26, 180);
    bar('BUS 2', 'DC_BUS_2', 460, 26, 90); bar('NON-ESS 2', 'NON_ESS_2', 570, 26, 100);
    val(255, 34, () => busVal('ESS_BUS'));
    // main buses
    bar('MAIN 1', 'MAIN_BUS_1', 10, 120, 300); bar('MAIN 2', 'MAIN_BUS_2', 370, 120, 300);
    val(200, 128, () => busVal('MAIN_BUS_1')); val(560, 128, () => busVal('MAIN_BUS_2'));
    line(59, 32, 4, 88, 'L_NEBR_1'); line(173, 32, 4, 88); line(290, 32, 4, 88, 'L_CHOR_A'); line(390, 32, 4, 88, 'L_CHOR_B');
    line(503, 32, 4, 88); line(618, 32, 4, 88, 'L_NEBR_2'); line(310, 121, 60, 4, 'L_BTR');
    const tie = el('div', 'tie', g); tie.style.left = '322px'; tie.style.top = '100px';
    this.upd.push(() => { const c = num(`LINE CONNECTION ON:${LINE.L_BTR}`, 'bool') > 0.5; tie.textContent = c ? 'TIE —' : 'TIE |'; tie.className = 'tie ' + (c ? 'w' : 'g'); });
    // sources row
    const src = (label: string, x: number, ln: string, fn: () => [string, string]): void => {
      line(x + 38, 124, 4, 46, ln);
      const box = el('div', 'src', g); box.style.left = x + 'px'; box.style.top = '170px';
      const v = el('div', 'src-v', box); el('div', 'src-l', box, label);
      this.upd.push(() => { const [s, c] = fn(); v.textContent = s; v.className = 'src-v ' + c; });
    };
    const genA = (i: number, ln: string): [string, string] => {
      const on = num(`LINE CONNECTION ON:${(LINE as Record<string, number>)[ln]}`, 'bool') > 0.5;
      const a = num(`ELECTRICAL GENERATOR AMPS:${i}`, 'amperes');
      return on ? [Math.round(a) + ' A', a > 400 ? 'a' : 'w'] : ['OFF', 'c'];
    };
    const batA = (i: number, ln: string): [string, string] => {
      const on = num(`LINE CONNECTION ON:${(LINE as Record<string, number>)[ln]}`, 'bool') > 0.5;
      const a = num(`ELECTRICAL BATTERY LOAD:${i}`, 'amperes');
      return on ? [(a >= 0 ? '' : '+') + Math.round(Math.abs(a)) + ' A', 'w'] : ['OFF', 'c'];
    };
    src('GEN LH', 10, 'L_GLR_L', () => genA(GEN.GEN_L, 'L_GLR_L'));
    src('BATT 1', 120, 'L_BATRLY_1', () => batA(BATT.BATT_1, 'L_BATRLY_1'));
    src('EXT', 230, 'L_EPR', () => { const on = num(`LINE CONNECTION ON:${LINE.L_EPR}`, 'bool') > 0.5; return on ? ['ON', 'b'] : [extDcAvail() ? 'AVAIL' : 'OFF', on ? 'b' : 'c']; });   // v1.99G2: + our GPU
    src('APU', 380, 'L_GLR_APU', () => genA(GEN.GEN_APU, 'L_GLR_APU'));
    src('BATT 2', 490, 'L_BATRLY_2', () => batA(BATT.BATT_2, 'L_BATRLY_2'));
    src('GEN RH', 600, 'L_GLR_R', () => genA(GEN.GEN_R, 'L_GLR_R'));

    el('div', 'card-title gap', card, 'AC POWER');
    const a = el('div', 'syn ac', card);
    const acBar = (name: string, b: keyof typeof BUS, x: number, y: number, w: number): void => {
      const d = el('div', 'bus', a); d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px';
      const t = el('div', 'bus-t', a, name); t.style.left = x + 'px'; t.style.top = (y - 17) + 'px'; t.style.width = w + 'px';
      const v = el('div', 'val', a); v.style.left = (x + w - 66) + 'px'; v.style.top = (y + 8) + 'px';
      this.upd.push(() => {
        const vv = num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts'); const ok = b.indexOf('26') >= 0 ? vv > 16 && vv < 30 : acOk(vv);
        d.className = 'bus ' + (ok ? 'ok' : 'bad'); t.className = 'bus-t ' + (ok ? 'okt' : 'badt'); v.textContent = Math.round(vv) + ' V'; v.className = 'val ' + (ok ? 'w' : 'a');
      });
    };
    acBar('AC BUS 1', 'AC_BUS_1', 10, 22, 250); acBar('AC BUS 2', 'AC_BUS_2', 420, 22, 250);
    const st = (label: string, x: number, y: number, fn: () => [string, string]): void => {
      const box = el('div', 'src small', a); box.style.left = x + 'px'; box.style.top = y + 'px';
      const v = el('div', 'src-v', box); el('div', 'src-l', box, label);
      this.upd.push(() => { const [s, c] = fn(); v.textContent = s; v.className = 'src-v ' + c; });
    };
    const lineOn = (n: string): boolean => num(`LINE CONNECTION ON:${(LINE as Record<string, number>)[n]}`, 'bool') > 0.5;
    st('ALT LH', 10, 60, () => lineOn('L_ALR_L') ? [Math.round(num(`ELECTRICAL GENERATOR AMPS:${GEN.ALT_L}`, 'amperes')) + ' A', 'w'] : ['OFF', 'c']);
    st('EXT AC', 140, 60, () => lineOn('L_EXT_AC') ? ['ON', 'b'] : ['OFF', 'c']);
    st('AC TIE', 290, 60, () => lineOn('L_AC_TIE') ? ['CLOSED', 'w'] : ['OPEN', 'g']);
    st('TRU', 420, 60, () => { const s = Math.round(num(OH.TRU)); return lineOn('L_TRU') ? ['ON ' + s, 'a'] : (s > 0 ? ['FAIL', 'a'] : ['OFF', 'c']); });
    st('ALT RH', 560, 60, () => lineOn('L_ALR_R') ? [Math.round(num(`ELECTRICAL GENERATOR AMPS:${GEN.ALT_R}`, 'amperes')) + ' A', 'w'] : ['OFF', 'c']);
    acBar('115V INV 1 (3XP)', 'AC115_BUS_1', 10, 140, 150); acBar('26V (4XP)', 'AC26_BUS_1', 175, 140, 140);
    acBar('26V (6XP)', 'AC26_BUS_2', 365, 140, 140); acBar('115V INV 2 (5XP)', 'AC115_BUS_2', 520, 140, 150);
  }

  // ------------------------------------------------------------------------ overhead ELECTRIC panel replica
  private buildPanel(card: HTMLElement): void {
    el('div', 'card-title', card, 'ELECTRIC PANEL  —  tap to operate (same switches as the overhead)');
    const grid = el('div', 'ohp', card);
    const half = (title: string, rows: PbDef[][], extra?: (h: HTMLElement) => void): void => {
      const h = el('div', 'ohp-half', grid); el('div', 'ohp-t', h, title);
      for (const r of rows) {
        const row = el('div', 'ohp-row', h);
        for (const p of r) { this.pb(row, p); }
      }
      if (extra) { extra(h); }
    };
    half('DC', DC_PBS, h => {
      const vrow = el('div', 'ohp-row', h);
      [ELEC.DCV_1, ELEC.DCV_2].forEach(n => {
        const d = el('div', 'seg', vrow, '--.-');
        this.upd.push(() => { const v = num(n); d.textContent = v > 0.5 ? v.toFixed(1) : ''; });
      });
    });
    half('AC', AC_PBS, h => {
      const row = el('div', 'ohp-row', h);
      const tru = el('div', 'tru', row);
      el('div', 'pb-l', tru, 'TRU (guarded)');
      const sel = el('div', 'tru-sel', tru);
      ['OFF', '1', '2'].forEach((s, i) => {
        const b = el('div', 'tru-o', sel, s);
        onTap(b, () => { setL(OH.TRU, i); if (i > 0) { setL(OH.TRU_GUARD, 1); } });   // selecting 1 / 2 lifts the overhead guard
        this.upd.push(() => { b.className = 'tru-o' + (Math.round(num(OH.TRU)) === i ? ' on' : ''); });
      });
      const ess = el('div', 'essdot', row, 'ESS ● TRU');
      this.upd.push(() => { ess.className = 'essdot' + (num(LT.ESS_TRU) > 0.5 ? ' lit' : ''); });
    });
  }

  private pb(row: HTMLElement, p: PbDef): void {
    const w = el('div', 'pbw', row);
    const cap = el('div', 'pb', w);
    const u = el('div', 'leg', cap, p.up ? p.up[1] : ''); const l = el('div', 'leg', cap, p.lo ? p.lo[1] : '');
    el('div', 'pb-l', w, p.label);
    if (!p.ann) { onTap(cap, () => setL(OH[p.key], p.mom ? 1 : (num(OH[p.key]) > 0.5 ? 0 : 1))); }
    this.upd.push(() => {
      const inn = !p.ann && num(OH[p.key]) > 0.5;
      cap.className = 'pb' + (inn ? ' in' : '') + (p.ann ? ' ann' : '');
      if (p.up) { u.className = 'leg ' + p.up[2] + (num(LT[p.up[0]]) > 0.5 ? ' lit' : ''); }
      if (p.lo) { l.className = 'leg ' + p.lo[2] + (num(LT[p.lo[0]]) > 0.5 ? ' lit' : ''); }
    });
  }

  // ------------------------------------------------------------------------ APU page (ApuLogic.ts): gauges + overhead APU panel replica
  private buildApu(card: HTMLElement, panelOnly = false): void {
    if (!panelOnly) {
    el('div', 'card-title', card, 'APU  -  GTCP36-150');
    const gauges = el('div', 'apu-g', card);
    const gauge = (label: string, unit: string, max: number, amber: number, red: number, fn: () => number): void => {
      const g = el('div', 'apu-gauge', gauges); el('div', 'apu-gl', g, label);
      const v = el('div', 'apu-gv', g, '--'); const bar = el('div', 'apu-bar', g); const fill = el('div', 'apu-fill', bar);
      this.upd.push(() => {
        const x = fn(); v.textContent = Math.round(x) + ' ' + unit;
        fill.style.width = Math.max(0, Math.min(100, x / max * 100)) + '%';
        const c = x >= red ? 'r' : (x >= amber ? 'a' : 'w'); v.className = 'apu-gv ' + c; fill.className = 'apu-fill ' + c;
      });
    };
    gauge('RPM', '%', 110, 103, 108, () => num(APU.N));                 // F-APU p3: white to 102, amber 103-107, red >= 108
    gauge('EGT', 'C', 1000, 680, 974, () => num(APU.EGT));               // white below 680 C (amber / red bands depend on phase)
    const st = el('div', 'kvs', card);
    const kv = (k: string, fn: () => [string, string]): void => {
      const r = el('div', 'kv', st); el('span', 'k', r, k); const v = el('span', 'v', r);
      this.upd.push(() => { const [t, c] = fn(); v.textContent = t; v.className = 'v ' + c; });
    };
    const STATES = ['OFF', 'STARTING', 'RUNNING', 'SHUTTING DOWN'];
    kv('STATE', () => { const x = Math.round(num(APU.STATE)); return [STATES[x] || '?', x === 2 ? 'g' : (x === 0 ? 'c' : 'b')]; });
    kv('FUEL SOV', () => num(APU.FUEL_SOV) > 0.5 ? ['OPEN', 'g'] : ['CLOSED', 'c']);
    kv('STARTER (DC BUS 2)', () => num(APU.STARTER) > 0.5 ? ['ENGAGED', 'b'] : ['OFF', 'c']);
    kv('READY / AVAIL', () => num(APU.AVAIL) > 0.5 ? ['READY TO LOAD', 'g'] : ['-', 'c']);
    kv('FAULT', () => { const f = Math.round(num(APU.FAULT)); return f === 1 ? ['NO LIGHT-OFF - START ABORTED', 'a'] : (f === 2 ? ['APU FAIL - AUTO SHUTDOWN', 'a'] : ['NONE', 'c']); });
    }
    el('div', panelOnly ? 'card-title' : 'card-title gap', card, 'APU PANEL  -  tap to operate (same as the overhead)');
    const row = el('div', 'ohp-row apu-row', card);
    // MASTER: latching, legend ON
    const mw = el('div', 'pbw', row); const mc = el('div', 'pb', mw); el('div', 'leg', mc, ''); const mOn = el('div', 'leg', mc, 'ON'); el('div', 'pb-l', mw, 'MASTER');
    onTap(mc, () => setL(OH.APU_MASTER, num(OH.APU_MASTER) > 0.5 ? 0 : 1));
    this.upd.push(() => { mc.className = 'pb' + (num(OH.APU_MASTER) > 0.5 ? ' in' : ''); mOn.className = 'leg w' + (num(LT.APU_MASTER_ON) > 0.5 ? ' lit' : ''); });
    // STOP: round momentary
    const sw = el('div', 'pbw', row); const sb = el('div', 'rbtn', sw); el('div', 'pb-l', sw, 'STOP');
    onTap(sb, () => setL(OH.APU_STOP, 1));
    this.upd.push(() => { sb.className = 'rbtn' + (num(OH.APU_STOP) > 0.5 ? ' in' : ''); });
    // START: momentary, legends READY / START
    const tw = el('div', 'pbw', row); const tc = el('div', 'pb', tw); const rdy = el('div', 'leg', tc, 'READY'); const sta = el('div', 'leg', tc, 'START'); el('div', 'pb-l', tw, 'START');
    onTap(tc, () => setL(OH.APU_START, 1));
    this.upd.push(() => {
      tc.className = 'pb' + (num(OH.APU_START) > 0.5 ? ' in' : '');
      rdy.className = 'leg g' + (num(LT.APU_START_READY) > 0.5 ? ' lit' : ''); sta.className = 'leg w' + (num(LT.APU_START_START) > 0.5 ? ' lit' : '');
    });
    el('div', 'apu-note', card, 'MASTER in, then START: starter to 50 %, light-off at 10 %, READY at 94.5 % + 4 s; the APU generator comes on line ' +
       'with GEN APU pushed in. STOP (or MASTER out) shuts down; wait for complete roll-down before a restart.');
  }

  // ======================================================================== systems pass 3: ICE / FUEL / HYD pages
  /** kv rows in a card: [label, () => [text, colour class]] */
  private kvList(card: HTMLElement, rows: [string, () => [string, string]][], cols = false): void {
    const st = el('div', cols ? 'cols' : 'kvs', card);
    for (const [k, fn] of rows) {
      const r = el('div', 'kv', st); el('span', 'k', r, k); const v = el('span', 'v', r);
      this.upd.push(() => { const [t, c] = fn(); v.textContent = t; v.className = 'v ' + c; });
    }
  }

  /** rotary selector replica: options -1 / 0 / +1 */
  private selector(row: HTMLElement, key: OhKey, label: string, opts: [string, string, string]): void {
    const w = el('div', 'tru', row); el('div', 'pb-l', w, label);
    const sel = el('div', 'tru-sel', w);
    opts.forEach((t, i) => {
      const b = el('div', 'tru-o sel', sel, t); const v = i - 1;
      onTap(b, () => setL(OH[key], v));
      this.upd.push(() => { b.className = 'tru-o sel' + (Math.round(num(OH[key])) === v ? ' on' : ''); });
    });
  }

  private failChips(card: HTMLElement, list: [FailKey, string][]): void {
    el('div', 'card-title gap', card, 'FAILURES (debug)');
    const row = el('div', 'chips', card);
    for (const [k, label] of list) {
      const c = el('div', 'chip', row, label);
      onTap(c, () => setL(FAIL[k], num(FAIL[k]) > 0.5 ? 0 : 1));
      this.upd.push(() => { c.className = 'chip' + (num(FAIL[k]) > 0.5 ? ' on' : ''); });
    }
  }

  private buildIce(page: HTMLElement): void {
    const yn = (v: boolean, a = 'ON', b = 'OFF'): [string, string] => (v ? [a, 'g'] : [b, 'c']);
    const lv = (n: string): boolean => num(n) > 0.5;
    const sb = (n: string): boolean => num(n, 'bool') > 0.5;
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'ICE-PROTECTION PANEL  -  tap to operate (same as the overhead)');
    const ohp = el('div', 'ohp-half', c1);
    let r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'DETECTOR_TEST', label: 'DETECTOR', up: ['DETECTOR_TEST_FAIL', 'FAIL', 'a'], lo: ['DETECTOR_TEST_ICE', 'ICE', 'a'], mom: true });
    this.pb(r, { key: 'ENG_AI_LH', label: 'ENGINE LH', lo: ['ENG_AI_LH_ON', 'ON', 'w'] });
    this.pb(r, { key: 'ENG_AI_RH', label: 'ENGINE RH', lo: ['ENG_AI_RH_ON', 'ON', 'w'] });
    this.pb(r, { key: 'WSHLD_1', label: 'WSHLD 1', up: ['WSHLD_1_FAIL', 'FAIL', 'a'], lo: ['WSHLD_1_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'WSHLD_2', label: 'WSHLD 2', up: ['WSHLD_2_FAIL', 'FAIL', 'a'], lo: ['WSHLD_2_OFF', 'OFF', 'w'] });
    r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'AIRFOIL_LH', label: 'BLEED LH', up: ['AIRFOIL_LH_BAR', '—', 'w'], lo: ['AIRFOIL_LH_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'AIRFOIL_RH', label: 'BLEED RH', up: ['AIRFOIL_RH_BAR', '—', 'w'], lo: ['AIRFOIL_RH_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'PROBES_1', label: 'PROBES 1', up: ['PROBES_1_FAIL', 'FAIL', 'a'], lo: ['PROBES_1_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'PROBES_2', label: 'PROBES 2', up: ['PROBES_2_FAIL', 'FAIL', 'a'], lo: ['PROBES_2_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'PROBES_STBY', label: 'STBY', up: ['PROBES_STBY_FAIL', 'FAIL', 'a'], lo: ['PROBES_STBY_OFF', 'OFF', 'w'] });
    r = el('div', 'ohp-row', ohp);
    this.selector(r, 'DEICE_CYCLE', 'CYCLE', ['S', 'OFF', 'F']);
    this.pb(r, { key: 'DEICE_SINGLE', label: 'SINGLE', lo: ['DEICE_SINGLE_ON', 'ON', 'w'], mom: true });
    this.pb(r, { key: 'HORN_LH', label: 'HORNS LH', up: ['HORN_LH_FAIL', 'FAIL', 'a'], lo: ['HORN_LH_ON', 'ON', 'w'] });
    this.pb(r, { key: 'HORN_RH', label: 'HORNS RH', up: ['HORN_RH_FAIL', 'FAIL', 'a'], lo: ['HORN_RH_ON', 'ON', 'w'] });
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'ICE PROTECTION  -  SYSTEM STATE');
    const MODES = ['OFF', 'SLOW (S)', 'FAST (F)', 'SINGLE'];
    const GROUPS = ['-', 'OUTER WING', 'STAB LH OUT / RH IN + FIN TIP', 'STAB RH OUT / LH IN + FIN LOWER', 'MID WING + PYLON', 'INNER WING + PYLON'];
    this.kvList(c2, [
      ['ICING CONDITIONS (probe)', () => yn(lv(ICE.CONDITIONS), 'YES', 'NO')],
      ['ICE signal / ICE DETECTED', () => [(lv(ICE.SIGNAL) ? 'ICE' : '-') + ' / ' + (lv(ICE.DETECTED) ? 'ICE DETECTED' : '-'), lv(ICE.DETECTED) ? 'b' : 'c']],
      // v0.22 (the author: icing conditions shown but no ICE DETECTED): why the detector does not see it - it needs 115 VAC BUS 1, the ESS BUS
      // and CB E19 ICE DET; CAS ICE DETECTED is inhibited on the ground with both engines stopped and during take-off
      ['ICE DETECTOR power', () => {
        const pw = SimVar.GetSimVarValue('ELECTRICAL BUS VOLTAGE:' + BUS.AC_BUS_1, 'volts') > 90 && SimVar.GetSimVarValue('ELECTRICAL BUS VOLTAGE:' + BUS.ESS_BUS, 'volts') > 18
          && !lv('L:DO328_OH_CB_E19');
        return [pw ? 'ON (AC 1 + ESS, CB E19 in)' : 'OFF - needs AC BUS 1 + ESS BUS + CB E19', pw ? 'g' : 'a'];
      }],
      ['STRUCTURAL ICE (sim)', () => [num('STRUCTURAL ICE PCT', 'percent over 100').toFixed(2), 'c']],
      ['ENG ANTI-ICE valves L / R', () => [(lv(ICE.ENG_AI_L) ? 'OPEN' : 'SHUT') + ' / ' + (lv(ICE.ENG_AI_R) ? 'OPEN' : 'SHUT') + '   sim ' + num('ENG ANTI ICE:1', 'bool') + num('ENG ANTI ICE:2', 'bool'), 'w']],
      ['WSHLD heat 1 / 2', () => [(lv(ICE.WSHLD_1) ? 'HEAT' : '-') + ' / ' + (lv(ICE.WSHLD_2) ? 'HEAT' : '-') + '   sim ' + (sb('WINDSHIELD DEICE SWITCH') ? 'ON' : 'off'), 'w']],
      ['PROBES 1 / 2 / STBY', () => [(lv(ICE.PROBE_1) ? 'HEAT' : '-') + ' / ' + (lv(ICE.PROBE_2) ? 'HEAT' : '-') + ' / ' + (lv(ICE.PROBE_S) ? 'HEAT' : '-') + '   sim pitot ' + (sb('PITOT HEAT') ? 'ON' : 'off'), 'w']],
      ['HORNS LH / RH', () => [(lv(ICE.HORN_L) ? 'HEAT' : '-') + ' / ' + (lv(ICE.HORN_R) ? 'HEAT' : '-'), 'w']],
      ['DE-ICE BLEED SOV L / R', () => [(lv(ICE.BLEED_L) ? 'OPEN' : 'CLOSED') + ' / ' + (lv(ICE.BLEED_R) ? 'OPEN' : 'CLOSED') + '   press ' + ['NONE', 'LH', 'RH', 'BOTH'][Math.round(num(ICE.BLEED_P))], num(ICE.BLEED_P) > 0 ? 'g' : 'c']],
      ['AIRFOIL DE-ICER', () => [MODES[Math.round(num(ICE.MODE))] + '   t ' + Math.round(num(ICE.CYCLE_T)) + ' s', num(ICE.MODE) > 0 ? 'b' : 'c']],
      ['BOOTS INFLATING', () => [GROUPS[Math.round(num(ICE.STEP))] || '?', num(ICE.STEP) > 0 ? 'g' : 'c']],
      ['AIRFOIL DEICE FAIL', () => (lv(ICE.BOOTS_FAIL) ? ['FAIL', 'a'] : ['-', 'c'])],
      ['STRUCTURAL DEICE (sim)', () => yn(sb('STRUCTURAL DEICE SWITCH'))],
    ]);
    el('div', 'apu-note', c2, 'Pushed in: ENGINE / HORNS show ON, WSHLD / PROBES go dark, DE-ICE BLEED shows the bar (valve open). ' +
       'CYCLE S = every 3 min, F = every minute; SINGLE = one cycle (42 s, five boot groups 10 s apart). Boots need engine bleed (N2 above 57 %).');
    this.failChips(c2, [['ICE_DET', 'ICE DETECTOR'], ['WSHLD_1', 'WSHLD 1'], ['WSHLD_2', 'WSHLD 2'], ['PROBE_1', 'PROBE 1'], ['PROBE_2', 'PROBE 2'],
      ['PROBE_STBY', 'PROBE STBY'], ['HORN_LH', 'HORN LH'], ['HORN_RH', 'HORN RH'], ['DEICE', 'BOOTS']]);
  }

  private buildFuel(page: HTMLElement): void {
    const lv = (n: string): boolean => num(n) > 0.5;
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'FUEL PANEL  -  tap to operate (same as the overhead)');
    const ohp = el('div', 'ohp-half', c1);
    let r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'FUEL_AUTO_LH', label: 'LH SOV', up: ['FUEL_SOV_LH_OPEN', '|', 'g'], lo: ['FUEL_SOV_LH_CLOSED', '—', 'g'], ann: true });
    this.pb(r, { key: 'FUEL_AUTO_LH', label: 'X-FEED', up: ['FUEL_XFEED_OPEN', '—', 'g'], lo: ['FUEL_XFEED_CLOSED', '|', 'g'], ann: true });
    this.pb(r, { key: 'FUEL_AUTO_RH', label: 'RH SOV', up: ['FUEL_SOV_RH_OPEN', '|', 'g'], lo: ['FUEL_SOV_RH_CLOSED', '—', 'g'], ann: true });
    r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'FUEL_AUTO_LH', label: 'AUTO LH', up: ['FUEL_AUTO_LH_FAIL', 'FAIL', 'a'], lo: ['FUEL_AUTO_LH_OFF', 'OFF', 'w'] });
    this.selector(r, 'FUEL_XFEED_SEL', 'X-FEED', ['LH', 'OFF', 'RH']);
    this.pb(r, { key: 'FUEL_AUTO_RH', label: 'AUTO RH', up: ['FUEL_AUTO_RH_FAIL', 'FAIL', 'a'], lo: ['FUEL_AUTO_RH_OFF', 'OFF', 'w'] });
    r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'ELPMP_LH', label: 'ELPMP LH', up: ['ELPMP_LH_FAIL', 'FAIL', 'a'], lo: ['ELPMP_LH_ON', 'ON', 'w'] });
    this.pb(r, { key: 'JETPMP_LH', label: 'JETPMP LH', up: ['JETPMP_LH_FAIL', 'FAIL', 'a'], lo: ['JETPMP_LH_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'JETPMP_RH', label: 'JETPMP RH', up: ['JETPMP_RH_FAIL', 'FAIL', 'a'], lo: ['JETPMP_RH_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'ELPMP_RH', label: 'ELPMP RH', up: ['ELPMP_RH_FAIL', 'FAIL', 'a'], lo: ['ELPMP_RH_ON', 'ON', 'w'] });
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'FUEL  -  SYSTEM STATE');
    const lbg = (): number => num('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    const SEL = ['OFF', 'ALL', 'LEFT', 'RIGHT'];
    this.kvList(c2, [
      ['WING TANKS LH / RH', () => [Math.round(num('FUEL TANK LEFT MAIN QUANTITY', 'gallons') * lbg()) + ' / ' + Math.round(num('FUEL TANK RIGHT MAIN QUANTITY', 'gallons') * lbg()) + ' lb', (lv(FUEL.LOW_L) || lv(FUEL.LOW_R)) ? 'a' : 'w']],
      ['ELPMP LH / RH', () => [(lv(FUEL.ELPMP_L) ? 'RUN' : '-') + ' / ' + (lv(FUEL.ELPMP_R) ? 'RUN' : '-'), 'w']],
      ['JET PUMP outlet LH / RH', () => [num(FUEL.JET_P_L).toFixed(1) + ' / ' + num(FUEL.JET_P_R).toFixed(1) + ' psi', 'w']],
      ['X-FEED valve', () => [Math.round(num(FUEL.XFEED_POS) * 100) + ' % open' + (lv(FUEL.XFEED_FAIL) ? '  XFEED FAIL' : ''), lv(FUEL.XFEED_FAIL) ? 'a' : 'w']],
      ['ENGINE SOV LH / RH (sim)', () => [(num('GENERAL ENG FUEL VALVE:1', 'bool') > 0.5 ? 'OPEN' : 'CLOSED') + ' / ' + (num('GENERAL ENG FUEL VALVE:2', 'bool') > 0.5 ? 'OPEN' : 'CLOSED'), 'w']],
      ['TANK SELECTOR eng 1 / 2', () => [SEL[Math.round(num(FUEL.SEL_1))] + ' / ' + SEL[Math.round(num(FUEL.SEL_2))] + '   sim ' + num('FUEL TANK SELECTOR:1') + ' / ' + num('FUEL TANK SELECTOR:2'), 'w']],
      ['FUEL FLOW 1 / 2 (sim)', () => [Math.round(num('TURB ENG FUEL FLOW PPH:1', 'pounds per hour')) + ' / ' + Math.round(num('TURB ENG FUEL FLOW PPH:2', 'pounds per hour')) + ' pph', 'w']],
      ['N2 1 / 2', () => [num('TURB ENG N2:1', 'percent').toFixed(1) + ' / ' + num('TURB ENG N2:2', 'percent').toFixed(1) + ' %', 'w']],
    ]);
    el('div', 'apu-note', c2, 'AUTO pushed in = dark: the booster pump runs for engine start, X-feed (feed-from side), low level or a jet pump ' +
       'failure, and stops at 15.2 psi from the jet pump. X-FEED LH = LH engine fed from the RH tanks. The SOVs follow the thrust levers / fire handles.');
    this.failChips(c2, [['ELPMP_LH', 'ELPMP LH'], ['ELPMP_RH', 'ELPMP RH'], ['JETPMP_LH', 'JETPMP LH'], ['JETPMP_RH', 'JETPMP RH'], ['XFEED', 'X-FEED VALVE']]);
  }

  private buildHyd(page: HTMLElement): void {
    const lv = (n: string): boolean => num(n) > 0.5;
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'HYD PWR PANEL  -  tap to operate (same as the overhead)');
    const ohp = el('div', 'ohp-half', c1);
    const r = el('div', 'ohp-row', ohp);
    this.pb(r, { key: 'HYD_SYS_A', label: 'SYSTEM A', lo: ['HYD_SYS_A_OFF', 'OFF', 'w'] });
    this.pb(r, { key: 'HYD_ALT_BRK', label: 'BRK COV', up: ['HYD_ALT_BRK', 'ALT BRK', 'w'] });
    this.selector(r, 'HYD_STBY', 'STBY', ['OFF', 'AUTO', 'CONT']);
    this.pb(r, { key: 'HYD_SYS_B', label: 'SYSTEM B', lo: ['HYD_SYS_B_OFF', 'OFF', 'w'] });
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'HYDRAULICS  -  SYSTEM STATE');
    const g = el('div', 'apu-g', c2);
    const gauge = (label: string, n: string): void => {
      const d = el('div', 'apu-gauge', g); el('div', 'apu-gl', d, label);
      const v = el('div', 'apu-gv', d, '--'); const bar = el('div', 'apu-bar', d); const fill = el('div', 'apu-fill', bar);
      this.upd.push(() => {
        const x = num(n); v.textContent = Math.round(x) + ' psi';
        fill.style.width = Math.max(0, Math.min(100, x / 3500 * 100)) + '%';
        const c = x > 3189 || x < 1813 ? 'a' : 'w'; v.className = 'apu-gv ' + c; fill.className = 'apu-fill ' + c;
      });
    };
    gauge('SYSTEM A', HYD.P_A); gauge('SYSTEM B', HYD.P_B); gauge('E/P BRAKE ACCUMULATOR', HYD.P_BRK);
    const SRC = ['-', 'AC BUS 1', 'AC BUS 2'];
    this.kvList(c2, [
      ['AC PUMP A', () => [(lv(HYD.PMP_A) ? 'RUN from ' + SRC[Math.round(num(HYD.PMP_A_SRC))] : 'OFF / INOP') + (lv(HYD.PMP_A_FAIL) ? '  PMP FAIL' : ''), lv(HYD.PMP_A_FAIL) ? 'a' : (lv(HYD.PMP_A) ? 'g' : 'c')]],
      ['AC PUMP B', () => [(lv(HYD.PMP_B) ? 'RUN from ' + SRC[Math.round(num(HYD.PMP_B_SRC))] : 'OFF / INOP') + (lv(HYD.PMP_B_FAIL) ? '  PMP FAIL' : ''), lv(HYD.PMP_B_FAIL) ? 'a' : (lv(HYD.PMP_B) ? 'g' : 'c')]],
      ['DC STBY PUMP', () => [(['OFF', 'AUTO', 'CONT'][Math.round(num(OH.HYD_STBY)) + 1] || '?') + '  ' + (lv(HYD.STBY) ? 'RUNNING' : 'stopped') + (lv(HYD.STBY_FAIL) ? '  FAIL' : ''), lv(HYD.STBY_FAIL) ? 'a' : (lv(HYD.STBY) ? 'b' : 'c')]],
      ['BRAKES', () => { const x = Math.round(num(HYD.ALT_BRK)); return [['NORMAL (B)', 'ALTERNATE (A) - BRK COV', 'AUTO CHANGE-OVER (B low)'][x] || '?', x ? 'a' : 'g']; }],
      ['GEAR / FLAPS (sim)', () => [Math.round(num('GEAR TOTAL PCT EXTENDED', 'percent')) + ' % down / flaps ' + Math.round(num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees')) + ' deg', 'w']],
      // v0.53 gear / hydraulics pass
      ['RESERVOIRS (sight glass)', () => [`A ${num(HYD.QTY_A).toFixed(1)} l   B ${num(HYD.QTY_B).toFixed(1)} l   (normal 5.6, LOW 2.4)`, (num(HYD.RES_A) + num(HYD.RES_B)) > 0 ? 'a' : 'w']],
      ['FLUID TEMPERATURE', () => [`A ${Math.round(num(HYD.T_A))} C   B ${Math.round(num(HYD.T_B))} C` + (num(HYD.PMP_OVHT) > 0 ? '   PMP OVHT' : ''), num(HYD.TEMP_HIGH) > 0 ? 'a' : 'w']],
    ]);
    // ------------------------------------------------------------------ v0.53: gear, brakes and nosewheel steering
    const c3 = el('div', 'card', page);
    el('div', 'card-title', c3, 'GEAR, BRAKES & STEERING  -  tap to operate (same as the cockpit controls)');
    const ar = el('div', 'chips', c3);
    const act = (label: () => string, tap: () => void, isOn: () => boolean): void => {
      const c = el('div', 'chip', ar, label()); onTap(c, tap);
      this.upd.push(() => { const t = label(); if (c.textContent !== t) { c.textContent = t; } c.className = 'chip' + (isOn() ? ' on' : ''); });
    };
    act(() => 'GEAR LEVER ' + (lv(LEVER.GEAR) ? 'DN' : 'UP'), () => setL(GEARX.REQ, 1), () => !lv(LEVER.GEAR));
    act(() => 'DN LCK REL', () => setL('L:DO328_GEAR_DNLCKREL', 1), () => lv('L:DO328_GEAR_DNLCKREL'));
    act(() => 'LDG EMG ' + (lv(GEARX.EMG) ? 'PULLED' : 'STOWED'), () => setL(GEARX.EMG, lv(GEARX.EMG) ? 0 : 1), () => lv(GEARX.EMG));
    act(() => 'PARK BRAKE', () => setL(BRK.PBRK_REQ, 1), () => Math.round(num(BRK.PBRK)) === 2);
    act(() => 'EMER BRAKE +', () => setL(BRK.PBRK_REQ, 2), () => false);
    act(() => 'EMER BRAKE -', () => setL(BRK.PBRK_REQ, 3), () => false);
    act(() => 'NWS ' + (lv(NWS.OFF) ? 'OFF' : 'ON'), () => setL(NWS.OFF, lv(NWS.OFF) ? 0 : 1), () => !lv(NWS.OFF));
    act(() => 'NWS HIGH', () => setL(NWS.HIGH, lv(NWS.HIGH) ? 0 : 1), () => lv(NWS.HIGH));
    const SEL = ['neutral', 'UP solenoid', 'DN solenoid', 'EMERGENCY (system B)'];
    const AS = ['ok', 'DEGR', 'FAIL', 'power-up test'];
    this.kvList(c3, [
      ['GEAR', () => [`lever ${lv(LEVER.GEAR) ? 'DN' : 'UP'}${lv(GEARX.LOCKED) ? ' (locked)' : ''}  -  selector ${SEL[Math.round(num(GEARX.SEL))] || '?'}  -  sim handle ${num('GEAR HANDLE POSITION', 'bool') > 0.5 ? 'DN' : 'UP'}`, 'w']],
      ['LEGS L / N / R', () => [['GEAR LEFT POSITION', 'GEAR CENTER POSITION', 'GEAR RIGHT POSITION'].map(v => Math.round(num(v, 'percent over 100') * 100) + ' %').join('  /  '), 'w']],
      ['LDG EMG', () => { const t = num(GEARX.EMG_T); return [lv(GEARX.EMG) ? `PULLED - uplocks ${t >= 12 ? 'released' : 'releasing ' + Math.max(0, Math.round(t)) + ' / 12 s'} (needs system B)` : 'stowed', lv(GEARX.EMG) ? 'a' : 'c']; }],
      ['BRAKE SUPPLY', () => [`${Math.round(num(HYD.COV)) === 1 ? 'ALTERNATE (A)' : 'NORMAL (B)'}  ${Math.round(Math.max(num(HYD.SUP_NORM), num(HYD.SUP_ALT)))} psi  -  pedal effect ${Math.round(num(BRK.K) * 100)} %`, num(BRK.K) < 0.5 ? 'a' : 'g']],
      ['E/P BRAKE', () => { const l = num(BRK.PBRK); return [`lever ${l >= 1.5 ? 'PARK' : l > 0 ? Math.round(l * 100) + ' %' : 'OFF'}  -  accumulator ${Math.round(num(HYD.P_BRK))} psi  -  E/P-BRK ${lv(BRK.EP_ON) ? 'ON' : 'OFF'}`, num(HYD.P_BRK) < 1958 ? 'a' : 'w']; }],
      ['ANTI-SKID', () => [`NORM ${AS[Math.round(num(BRK.ASKID_NORM))] || '?'}  ALT ${AS[Math.round(num(BRK.ASKID_ALT))] || '?'}  -  sim anti-skid ${num('ANTISKID BRAKES ACTIVE', 'bool') > 0.5 ? 'ON' : 'OFF'}`, lv(BRK.ASKID_ACT) ? 'g' : 'a']],
      ['BRAKE TEMPS LOB/LIB/RIB/ROB', () => [['LOB', 'LIB', 'RIB', 'ROB'].map(k => Math.round(num('L:DO328_BRK_T_' + k)) + ' C').join('  '), 'w']],
      ['NWS', () => [`${lv(NWS.OFF) ? 'OFF' : 'ON'}${lv(NWS.HIGH) ? ' + HIGH' : ''}  -  ${lv(NWS.ACTIVE) ? 'steering' : 'not steering'}  -  authority ${Math.round(num(NWS.MAX))} deg  (setting: ${(() => { try { return GetStoredData(NWS.CFG) === 'full' ? 'pedals 60 deg' : 'real'; } catch (e) { return 'real'; } })()})`, lv(NWS.ACTIVE) ? 'g' : 'c']],
    ]);
    el('div', 'card-title gap', c2, 'SIM MODULAR HYDRAULICS (raw, for checking the systems.cfg)');
    const raw: [string, () => [string, string]][] = [];
    for (const [n, i] of Object.entries(HPUMP)) {
      raw.push(['PUMP ' + n, () => [`${Math.round(num(`HYDRAULIC PUMP PRESSURE:${i}`, 'psi'))} psi  sw ${num(`HYDRAULIC SWITCH:${i}`, 'bool')}  active ${num(`HYDRAULIC PUMP ACTIVE:${i}`, 'bool')}`, 'w']]);
    }
    for (const [n, i] of Object.entries(HACC)) { raw.push(['ACC ' + n, () => [`${Math.round(num(`HYDRAULIC ACCUMULATOR PRESSURE:${i}`, 'psi'))} psi`, 'w']]); }
    for (const [n, i] of Object.entries(HRES)) { raw.push(['RES ' + n, () => [`${num(`HYDRAULIC RESERVOIR QUANTITY:${i}`, 'liters').toFixed(2)} l  ${Math.round(num(`HYDRAULIC RESERVOIR PERCENT:${i}`, 'percent'))} %`, 'w']]); }
    for (const [n, i] of Object.entries(HLINE)) { raw.push(['LINE ' + n, () => [`${Math.round(num(`HYDRAULIC LINE OUTPUT SIDE PRESSURE:${i}`, 'psi'))} psi`, 'c']]); }
    for (const [n, i] of Object.entries(HVALVE)) { raw.push(['VALVE ' + n, () => [`pos ${num(`HYDRAULIC VALVE POS:${i}`, 'percent over 100').toFixed(2)}  target ${num(`HYDRAULIC VALVE TARGET POS:${i}`, 'percent over 100').toFixed(2)}`, 'c']]); }
    raw.push(['NOSEWHEEL MAX STEERING ANGLE', () => [`${Math.round(num('NOSEWHEEL MAX STEERING ANGLE', 'degrees'))} deg  -  tiller ${Math.round(num('STEER INPUT CONTROL', 'percent over 100') * 100)} %`, 'c']]);
    raw.push(['BRAKE TEMPERATURE (sim)', () => [`L ${Math.round(num('BRAKE LEFT TEMPERATURE', 'celsius'))} C  R ${Math.round(num('BRAKE RIGHT TEMPERATURE', 'celsius'))} C`, 'c']]);
    raw.push(['HYDRAULIC PRESSURE:1 / :2 (legacy)', () => [`${Math.round(num('HYDRAULIC PRESSURE:1', 'psi'))} / ${Math.round(num('HYDRAULIC PRESSURE:2', 'psi'))} psi`, 'c']]);
    this.kvList(c2, raw, true);
    this.failChips(c2, [['HYD_A', 'AC PUMP A'], ['HYD_B', 'AC PUMP B'], ['HYD_STBY', 'STBY PUMP'], ['HYD_LEAK_A', 'LEAK A'], ['HYD_LEAK_B', 'LEAK B'],
      ['HYD_OVHT_A', 'OVHT A'], ['HYD_OVHT_B', 'OVHT B'], ['HYD_HIGH_A', 'HIGH A'], ['HYD_HIGH_B', 'HIGH B'], ['BRK_COV', 'COV STUCK'], ['BRK_XDCR', 'BRK XDCR'],
      ['EP_ACCU', 'E/P ACCU'], ['NWS', 'NWS'], ['GEAR_EXT', 'GEAR EXT'], ['GEAR_RET', 'GEAR RET']]);
  }

  // ======================================================================== v3: overhead completion pages
  /** switch-light replica on the generated overhead L:vars (OHX / LTX) */
  private pbX(row: HTMLElement, key: keyof typeof OHX, label: string, up?: [string, string, string], lo?: [string, string, string], mom = false): void {
    const w = el('div', 'pbw', row); const cap = el('div', 'pb', w);
    const u = el('div', 'leg', cap, up ? up[1] : ''); const l = el('div', 'leg', cap, lo ? lo[1] : '');
    el('div', 'pb-l', w, label);
    onTap(cap, () => setL(OHX[key], mom ? 1 : (num(OHX[key]) > 0.5 ? 0 : 1)));
    const lit = (k: string): boolean => num((LTX as Record<string, string>)[k] || 'L:DO328_NONE') > 0.5;
    this.upd.push(() => {
      cap.className = 'pb' + (num(OHX[key]) > 0.5 ? ' in' : '');
      if (up) { u.className = 'leg ' + up[2] + (lit(up[0]) ? ' lit' : ''); }
      if (lo) { l.className = 'leg ' + lo[2] + (lit(lo[0]) ? ' lit' : ''); }
    });
  }

  /** multi-position control replica: options [label, L:var value]; spring = return to `spring` 2 s after a tap */
  private posSel(row: HTMLElement, key: keyof typeof OHX, label: string, opts: [string, number][], spring?: number): void {
    const w = el('div', 'tru', row); el('div', 'pb-l', w, label);
    const sel = el('div', 'tru-sel', w);
    for (const [t, v] of opts) {
      const b = el('div', 'tru-o sel', sel, t);
      onTap(b, () => { setL(OHX[key], v); if (spring !== undefined && v !== spring) { setTimeout(() => setL(OHX[key], spring), 2000); } });
      this.upd.push(() => { b.className = 'tru-o sel' + (Math.abs(num(OHX[key]) - v) < 0.5 ? ' on' : ''); });
    }
  }

  private failList(card: HTMLElement, list: [string, string][]): void {
    el('div', 'card-title gap', card, 'FAILURES (debug)');
    const row = el('div', 'chips', card);
    for (const [k, label] of list) {
      const lv = (FAIL as Record<string, string>)[k];
      const c = el('div', 'chip', row, label);
      onTap(c, () => setL(lv, num(lv) > 0.5 ? 0 : 1));
      this.upd.push(() => { c.className = 'chip' + (num(lv) > 0.5 ? ' on' : ''); });
    }
  }

  private buildFire(page: HTMLElement): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'FIRE PANEL  -  tap to operate (cover + button, TEST toggles spring back after 2 s)');
    const ohp = el('div', 'ohp-half', c1);
    for (const z of ['LH', 'APU', 'CARGO', 'RH'] as const) {
      const r = el('div', 'ohp-row', ohp);
      const cov = el('div', 'chip', r, z + ' COVER');
      const ck = ('FIRE_' + z + '_COVER') as keyof typeof OHX, bk = ('FIRE_' + z) as keyof typeof OHX;
      onTap(cov, () => { if (num(OHX[ck]) < 0.5) { setL(OHX[ck], 1); } else if (num(OHX[bk]) < 0.5) { setL(OHX[ck], 0); } });
      this.upd.push(() => { cov.className = 'chip' + (num(OHX[ck]) > 0.5 ? ' on' : ''); cov.textContent = z + (num(OHX[ck]) > 0.5 ? ' COVER OPEN' : ' COVER'); });
      const w = el('div', 'pbw', r); const cap = el('div', 'pb', w); const f = el('div', 'leg', cap, z + ' FIRE'); el('div', 'pb-l', w, 'FIRE PUSH');
      onTap(cap, () => { if (num(OHX[ck]) > 0.5) { setL(OHX[bk], num(OHX[bk]) > 0.5 ? 0 : 1); } });
      this.upd.push(() => { cap.className = 'pb' + (num(OHX[bk]) > 0.5 ? ' in' : ''); f.className = 'leg r' + (num(LTX['FIRE_' + z + '_FIRE' as keyof typeof LTX]) > 0.5 ? ' lit' : ''); });
      this.posSel(r, ('TEST_' + z) as keyof typeof OHX, 'TEST', [['SQUIB', 2], ['-', 1], ['AGN', 0]], 1);
      const btls = z === 'LH' || z === 'RH' ? ['BTL1', 'BTL2'] : [''];
      for (const b of btls) {
        const sq = ('SQUIB_' + z + (b ? '_' + b : '')) as keyof typeof OHX;
        this.pbX(r, sq, 'SQUIB ' + (b || z), [sq + '_SQUIB', 'SQUIB', 'g'], [sq + '_DIS', 'DIS', 'w'], true);
      }
      const lw = el('div', 'pbw', r); const lc = el('div', 'pb ann', lw); const ll = el('div', 'leg', lc, 'LOOP FAIL'); el('div', 'pb-l', lw, z === 'CARGO' ? 'DET' : 'LOOP');
      this.upd.push(() => { ll.className = 'leg a' + (num(LTX['LOOP_' + z + '_FAIL' as keyof typeof LTX]) > 0.5 ? ' lit' : ''); });
    }
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'FIRE PROTECTION  -  STATE');
    const btl = (bit: number): string => (num(FIRE.BTL) & bit ? 'DISCHARGED' : 'full');
    this.kvList(c2, [
      ['WARNING LH / APU / CARGO / RH', () => [[FIRE.WARN_LH, FIRE.WARN_APU, FIRE.WARN_CARGO, FIRE.WARN_RH].map(x => num(x) > 0.5 ? 'FIRE' : '-').join(' / '), num(FIRE.MASTER_WARN) > 0.5 ? 'a' : 'c']],
      ['ARMED (button out)', () => [[FIRE.ARM_LH, FIRE.ARM_APU, FIRE.ARM_CARGO, FIRE.ARM_RH].map(x => num(x) > 0.5 ? 'ARM' : '-').join(' / '), 'w']],
      ['ENG SHUT-OFF LATCH LH / RH', () => [(num(FIRE.LATCH_LH) > 0.5 ? 'LATCHED' : '-') + ' / ' + (num(FIRE.LATCH_RH) > 0.5 ? 'LATCHED' : '-'), 'w']],
      ['SIM ENG ON FIRE 1 / 2', () => [num('ENG ON FIRE:1', 'bool') + ' / ' + num('ENG ON FIRE:2', 'bool'), 'c']],
      ['SIM FUEL VALVE 1 / 2', () => [num('GENERAL ENG FUEL VALVE:1', 'bool') + ' / ' + num('GENERAL ENG FUEL VALVE:2', 'bool'), 'c']],
      ['BOTTLES LH 1 / LH 2', () => [btl(1) + ' / ' + btl(2), 'w']], ['BOTTLES RH 1 / RH 2', () => [btl(4) + ' / ' + btl(8), 'w']],
      ['BOTTLE APU / CARGO HR / METERED', () => [btl(16) + ' / ' + btl(32) + ' / ' + btl(64), 'w']],
      ['MASTER WARNING / FIRE BELL (no sound yet)', () => [num(FIRE.BELL) > 0.5 ? 'ON' : '-', num(FIRE.BELL) > 0.5 ? 'a' : 'c']],
    ]);
    const rc = el('div', 'chips', c2); const rb = el('div', 'chip', rc, 'REFILL ALL BOTTLES'); onTap(rb, () => setL(FIRE.RECHARGE, 1));
    el('div', 'apu-note', c2, 'Fire: lift the cover, push the button (it stays OUT: fuel SOV, jet pump, bleed, GEN + ALT off, squibs armed), ' +
       'then push SQUIB (BTL 1 first). Push the button again to reset; the fuel SOV / GEN / ALT come back once the engine has stopped.');
    this.failList(c2, [['FIRE_LH', 'FIRE LH'], ['FIRE_APU', 'FIRE APU'], ['FIRE_CARGO', 'CARGO SMOKE'], ['FIRE_RH', 'FIRE RH'],
      ['LOOP_LH', 'LOOP LH'], ['LOOP_APU', 'LOOP APU'], ['LOOP_CARGO', 'DET CARGO'], ['LOOP_RH', 'LOOP RH']]);
  }

  private buildEng(page: HTMLElement, panelOnly = false): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'ENGINE START PANEL  -  tap to operate');
    const ohp = el('div', 'ohp-half', c1);
    const r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'ENG_CONT_LH', 'IGN LH', ['ENG_CONT_LH_CONT', 'CONT', 'a'], ['ENG_CONT_LH_IG1', 'IG1 IG2', 'w']);
    this.pbX(r, 'ENG_START_LH', 'START LH', ['ENG_START_LH_START', 'START', 'w'], undefined, true);
    this.posSel(r, 'ENG_MODE_LH', 'MODE LH', [['RUN', -1], ['OFF', 0], ['VENT', 1]]);
    this.posSel(r, 'ENG_MODE_RH', 'MODE RH', [['VENT', -1], ['OFF', 0], ['RUN', 1]]);
    this.pbX(r, 'ENG_START_RH', 'START RH', ['ENG_START_RH_START', 'START', 'w'], undefined, true);
    this.pbX(r, 'ENG_CONT_RH', 'IGN RH', ['ENG_CONT_RH_CONT', 'CONT', 'a'], ['ENG_CONT_RH_IG1', 'IG1 IG2', 'w']);
    const c2 = el('div', 'card', page);
    if (!panelOnly) {
    el('div', 'card-title', c2, 'START / IGNITION  -  STATE');
    const ST = ['-', 'CRANKING (ATS open)', 'LIGHT-UP (fuel + ign)', 'VENT (motoring)'];
    const IG = ['-', 'IG1', 'IG2', 'IG1 + IG2'];
    const side = (n: 1 | 2): [string, () => [string, string]][] => [
      [`${n === 1 ? 'LH' : 'RH'} sequence`, () => [ST[Math.round(num(n === 1 ? ENG.START_L : ENG.START_R))] || '?', num(n === 1 ? ENG.START_L : ENG.START_R) > 0 ? 'b' : 'c']],
      [`${n === 1 ? 'LH' : 'RH'} ATS valve / igniters`, () => [(num(n === 1 ? ENG.ATS_L : ENG.ATS_R) > 0.5 ? 'OPEN' : 'closed') + ' / ' + IG[Math.round(num(n === 1 ? ENG.IGN_L : ENG.IGN_R))], 'w']],
      [`${n === 1 ? 'LH' : 'RH'} N2 (corrected) / combustion`, () => [num(`TURB ENG N2:${n}`, 'percent').toFixed(1) + ' % (' + num(`TURB ENG CORRECTED N2:${n}`, 'percent').toFixed(1) + ' %)  ' + (num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5 ? 'RUNNING' : 'stopped'), 'w']],
      [`${n === 1 ? 'LH' : 'RH'} sim starter / ignition sw`, () => [num(`GENERAL ENG STARTER:${n}`, 'bool') + ' / ' + num(`TURB ENG IGNITION SWITCH EX1:${n}`, 'enum'), 'c']],
      [`${n === 1 ? 'LH' : 'RH'} duct pressure`, () => [num(n === 1 ? AIR.DUCT_L : AIR.DUCT_R).toFixed(1) + ' psig', num(n === 1 ? AIR.DUCT_L : AIR.DUCT_R) >= 7 ? 'g' : 'c']],
      // EICAS-pass sim test (2026-10-07): the sim's electric starter needs its CIRCUIT_STARTER:n powered; the thrust-lever CUT OFF is the
      // sim mixture lever (no fuel below 50 %)
      [`${n === 1 ? 'LH' : 'RH'} start control circuit / sim starter active`, () => {
        const ci = n === 1 ? CIRC.STARTER_1 : CIRC.STARTER_2;
        const on = num(`CIRCUIT ON:${ci}`, 'bool') > 0.5, act = num(`GENERAL ENG STARTER ACTIVE:${n}`, 'bool') > 0.5;
        return [(on ? 'on' : 'off') + ' / ' + (act ? 'ACTIVE' : '-'), 'c'];
      }],
      [`${n === 1 ? 'LH' : 'RH'} wing tank fuel`, () => {
        const g = num(n === 1 ? 'FUEL LEFT QUANTITY' : 'FUEL RIGHT QUANTITY', 'gallons'), lb = g * num('FUEL WEIGHT PER GALLON', 'pounds');
        return [lb.toFixed(0) + ' lb', lb < 200 ? 'a' : 'g'];
      }],
      [`${n === 1 ? 'LH' : 'RH'} thrust lever / fuel`, () => {
        const mx = num(`GENERAL ENG MIXTURE LEVER POSITION:${n}`, 'percent'), sov = num(`GENERAL ENG FUEL VALVE:${n}`, 'bool') > 0.5;
        const pmp = num(`GENERAL ENG FUEL PUMP ON:${n}`, 'bool') > 0.5, fp = num(`GENERAL ENG FUEL PRESSURE:${n}`, 'psi');
        return [(mx >= 50 ? 'IDLE' : 'CUT OFF') + ` (mixture ${mx.toFixed(0)} %) / SOV ` + (sov ? 'open' : 'CLOSED') + ' / sim pump ' + (pmp ? 'on' : 'OFF') +
          ` ${fp.toFixed(1)} psi / ` + num(`TURB ENG FUEL FLOW PPH:${n}`, 'pounds per hour').toFixed(0) + ' pph', mx >= 50 && sov && pmp ? 'g' : 'a'];
      }],
    ];
    this.kvList(c2, [...side(1), ...side(2)]);
    el('div', 'apu-note', c2, 'Ground start: starting air first (APU running, APU BLEED on, both engine BLEEDs off; X-BLEED opens itself for the LH start), ' +
       'ENG MODE RUN, push START: ATS valve opens, fuel + one igniter at 5.2 % N2, ATS closes at 40 %. VENT + START = dry motoring. ' +
       'Thrust lever IDLE (not CUT OFF) for fuel; shut down with CUT OFF (QRH).');
    // thrust levers CUT OFF / IDLE (QRH: thrust lever IDLE before the start, CUT OFF to shut down) - the pedestal levers are not
    // clickable yet, so the sim mixture (= cut-off) is set from here or with the sim's mixture controls
    }
    el('div', panelOnly ? 'card-title' : 'card-title gap', c2, 'THRUST LEVERS  -  CUT OFF / IDLE (sim mixture: IDLE before the start, CUT OFF to shut down)');
    const tl = el('div', 'chips', c2);
    ([[1, 'LH'], [2, 'RH']] as [number, string][]).forEach(([n, sd]) => {
      ([['CUT OFF', 0], ['IDLE', 16383]] as [string, number][]).forEach(([t, v]) => {
        const ch = el('div', 'chip', tl, `${sd} ${t}`);
        onTap(ch, () => SimVar.SetSimVarValue(`K:MIXTURE${n}_SET`, 'number', v));
        this.upd.push(() => { const rich = num(`GENERAL ENG MIXTURE LEVER POSITION:${n}`, 'percent') >= 50; ch.className = 'chip' + ((v > 0) === rich ? ' on' : ''); });
      });
    });
    this.failList(c2, [['START_LH', 'START VALVE LH'], ['START_RH', 'START VALVE RH']]);
  }

  private buildAir(page: HTMLElement): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'ECS / PRESSURIZATION / OXYGEN  -  tap to operate');
    const ohp = el('div', 'ohp-half', c1);
    let r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'FAN_RECIRC', 'RECIRC', undefined, ['FAN_RECIRC_OFF', 'OFF', 'w']);
    this.pbX(r, 'FAN_EFIS', 'EFIS FAN', ['FAN_EFIS_FAIL', 'FAIL', 'a'], ['FAN_EFIS_OFF', 'OFF', 'w']);
    this.pbX(r, 'FAN_AVIONIC', 'AVIONIC', ['FAN_AVIONIC_FAIL', 'FAIL', 'a'], ['FAN_AVIONIC_OFF', 'OFF', 'w']);
    this.pbX(r, 'TEMP_CABIN_MAN', 'CABIN', undefined, ['TEMP_CABIN_MAN_MAN', 'MAN', 'w']);
    this.pbX(r, 'FLOW_MODE', 'FLOW', undefined, ['FLOW_MODE_HIGH', 'HIGH', 'b']);
    this.pbX(r, 'TEMP_COCKPIT_MAN', 'COCKPIT', undefined, ['TEMP_COCKPIT_MAN_MAN', 'MAN', 'w']);
    r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'PACK_LH', 'PACK LH', ['PACK_LH_BAR', '|', 'w'], ['PACK_LH_OFF', 'OFF', 'w']);
    this.pbX(r, 'XBLEED', 'X-BLEED', ['XBLEED_OPEN', '—', 'w'], ['XBLEED_CLOSED', '|', 'w']);
    this.pbX(r, 'PACK_RH', 'PACK RH', ['PACK_RH_BAR', '|', 'w'], ['PACK_RH_OFF', 'OFF', 'w']);
    r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'BLEED_LH', 'BLEED LH', ['BLEED_LH_BAR', '|', 'w'], ['BLEED_LH_OFF', 'OFF', 'w']);
    this.pbX(r, 'BLEED_APU', 'APU BLEED', ['BLEED_APU_AVAIL', 'AVAIL', 'g'], ['BLEED_APU_ON', 'ON', 'w']);
    this.pbX(r, 'BLEED_RH', 'BLEED RH', ['BLEED_RH_BAR', '|', 'w'], ['BLEED_RH_OFF', 'OFF', 'w']);
    r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'PRESS_AUTO_MAN', 'AUTO/MAN', undefined, ['PRESS_AUTO_MAN_MAN', 'MAN', 'w']);
    this.posSel(r, 'ELV_SET', 'ELV SET', [['+', 2], ['-', 1], ['−', 0]], 1);
    const cd = el('div', 'chip', r, 'CAB DUMP');
    onTap(cd, () => { setL(OHX.CAB_DUMP_GUARD, 1); setL(OHX.CAB_DUMP, num(OHX.CAB_DUMP) > 0.5 ? 0 : 1); });
    this.upd.push(() => { cd.className = 'chip' + (num(OHX.CAB_DUMP) > 0.5 ? ' on' : ''); });
    const ox = el('div', 'chip', r, 'PAX SUPPLY OFF');
    onTap(ox, () => { setL(OHX.OXY_PAX_SUPPLY_GUARD, 1); setL(OHX.OXY_PAX_SUPPLY, num(OHX.OXY_PAX_SUPPLY) > 0.5 ? 0 : 1); });
    this.upd.push(() => { ox.className = 'chip' + (num(OHX.OXY_PAX_SUPPLY) > 0.5 ? ' on' : ''); });
    const dr = el('div', 'chip', r, 'DROP-OUT MAN');
    onTap(dr, () => { setL(OHX.OXY_DROPOUT_GUARD, 1); setL(OHX.OXY_DROPOUT, num(OHX.OXY_DROPOUT) > 0.5 ? 0 : 1); });
    this.upd.push(() => { dr.className = 'chip' + (num(OHX.OXY_DROPOUT) > 0.5 ? ' on' : ''); });
    r = el('div', 'ohp-row', ohp);
    for (const [k, lab] of [['TEMP_SEL_CABIN', 'CABIN TEMP SEL'], ['TEMP_SEL_COCKPIT', 'COCKPIT TEMP SEL'], ['MAN_CAB_ALT', 'MAN CAB ALT']] as [keyof typeof OHX, string][]) {
      const w = el('div', 'tru', r); el('div', 'pb-l', w, lab); const s2 = el('div', 'tru-sel', w);
      const m = el('div', 'tru-o sel', s2, '−'); const vv = el('div', 'tru-o sel', s2, '--'); const pl = el('div', 'tru-o sel', s2, '+');
      onTap(m, () => setL(OHX[k], Math.max(0, num(OHX[k]) - 10))); onTap(pl, () => setL(OHX[k], Math.min(100, num(OHX[k]) + 10)));
      this.upd.push(() => { vv.textContent = String(Math.round(num(OHX[k]))); });
    }
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'AIR SYSTEMS  -  STATE');
    const ELV = ['blank', 'value', '-----', '88888', 'fault code'];
    const PH = ['ground (open)', 'pre-pressurization', 'takeoff sequence', 'climb / cruise / descent', 'depressurizing', 'MAN', 'no controller'];
    this.kvList(c2, [
      ['DUCT PRESSURE LH / RH', () => [num(AIR.DUCT_L).toFixed(0) + ' / ' + num(AIR.DUCT_R).toFixed(0) + ' psig', 'w']],
      ['DUCT TEMP LH / RH, HP PRSOV LH / RH', () => [`${Math.round(num(AIR.DUCT_T_L))} / ${Math.round(num(AIR.DUCT_T_R))} C, HP ${[AIR.HP_L, AIR.HP_R].map(x => num(x) > 0.5 ? 'OPEN' : 'shut').join(' / ')}`, 'w']],
      ['PACK CDT LH / RH, HX FANS', () => [`${Math.round(num(AIR.CDT_L))} / ${Math.round(num(AIR.CDT_R))} C, ${[AIR.HX_FAN_L, AIR.HX_FAN_R].map(x => num(x) > 0.5 ? 'RUN' : '-').join(' / ')}`, num(AIR.PACK_OVHT_L) + num(AIR.PACK_OVHT_R) > 0 ? 'a' : 'w']],
      ['SUPPLY CKPT / CABIN, TCV', () => [`${Math.round(num(AIR.SUPPLY_CKP))} / ${Math.round(num(AIR.SUPPLY_CAB))} C, ${Math.round(num(AIR.TCV_CKP))} / ${Math.round(num(AIR.TCV_CAB))} mA`, 'w']],
      ['CPCS MODE / TARGET', () => [`${PH[Math.round(num(AIR.CPCS_PHASE))] || '?'}, ${Math.round(num(AIR.CAB_TARGET))} ft`, 'w']],
      ['OUTFLOW AFT / FWD, SIM CABIN', () => [`${Math.round(num(AIR.OUTFLOW_AFT) * 100)} / ${Math.round(num(AIR.OUTFLOW_FWD) * 100)} %, sim ${Math.round(num(AIR.SIMCAB))} ft`, Math.abs(num(AIR.SIMCAB) - num(AIR.CAB_ALT)) > 500 ? 'a' : 'w']],
      ['OXYGEN QTY / BOTTLE / CREW LINE', () => [`${Math.round(num(OXY.QTY_1))} / ${Math.round(num(OXY.QTY_2))} %, ${Math.round(num(OXY.BOTTLE_PSI))} psi, ${Math.round(num(OXY.CREW_PSI))} psi`, num(OXY.CREW_LOW) > 0.5 ? 'a' : 'w']],
      ['BLEED PRSOV LH / RH, APU LCV, X-BLEED', () => [[AIR.BLEED_L, AIR.BLEED_R, AIR.APU_LCV, AIR.XBLEED].map(x => num(x) > 0.5 ? 'OPEN' : 'shut').join(' / '), 'w']],
      ['PACK FLOW LH / RH', () => [num(AIR.PACK_L).toFixed(2) + ' / ' + num(AIR.PACK_R).toFixed(2), num(AIR.PACK_L) + num(AIR.PACK_R) > 0 ? 'g' : 'c']],
      ['CABIN / COCKPIT TEMP (sel)', () => [`${num(AIR.T_CAB).toFixed(1)} (${num(AIR.T_CAB_SEL).toFixed(1)}) / ${num(AIR.T_CKP).toFixed(1)} (${num(AIR.T_CKP_SEL).toFixed(1)}) C`, 'w']],
      ['CABIN ALT / RATE / DIFF P', () => [`${Math.round(num(AIR.CAB_ALT))} ft  ${Math.round(num(AIR.CAB_RATE))} fpm  ${num(AIR.DP).toFixed(2)} psi`, num(AIR.CAB_ALT) > 9500 ? 'a' : 'w']],
      ['LAND ELEV / window', () => [(num(AIR.LAND_ELEV) < -90000 ? 'not set' : Math.round(num(AIR.LAND_ELEV)) + ' ft') + ' / ' + ELV[Math.round(num(AIR.ELEV_DISP))], 'w']],
      ['PAX OXYGEN', () => [(['OFF', 'AUTO', 'ON (solenoids open)'][Math.round(num(AIR.OXY_PAX))] || 'no power') + (num(AIR.OXY_MASKS) > 0.5 ? ', masks dropped' : ''), num(AIR.OXY_PAX) > 1.5 ? 'a' : 'w']],
      ['FANS RECIRC / EFIS / AVIONIC', () => [[AIR.FAN_REC, AIR.FAN_EFIS, AIR.FAN_AVI].map(x => num(x) > 0.5 ? 'RUN' : '-').join(' / '), 'w']],
    ]);
    this.failList(c2, [['PACK_LH', 'PACK LH'], ['PACK_RH', 'PACK RH'], ['FAN_EFIS', 'EFIS FAN'], ['FAN_AVIONIC', 'AVIONIC FAN']]);
  }

  private buildLights(page: HTMLElement): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'LIGHTS / SIGNS / CALLS  -  tap to operate');
    const ohp = el('div', 'ohp-half', c1);
    let r = el('div', 'ohp-row', ohp);
    for (const [k, lab] of [['LT_ANTICOLL', 'ANTI-COLL'], ['LT_NAV', 'NAV'], ['LT_STROBE', 'STROBE'], ['LT_LOGO', 'LOGO'], ['LT_TAXI', 'TAXI'], ['LT_WING', 'WING']] as [keyof typeof OHX, string][]) {
      this.posSel(r, k, lab, [['ON', 1], ['OFF', 0]]);
    }
    r = el('div', 'ohp-row', ohp);
    this.posSel(r, 'LT_LAND_LH', 'LAND LH', [['ON', 2], ['OFF', 1], ['RCG', 0]]);
    this.posSel(r, 'LT_LAND_RH', 'LAND RH', [['ON', 2], ['OFF', 1], ['RCG', 0]]);
    this.posSel(r, 'LT_CKP', 'CKP', [['ON', 2], ['OFF', 1], ['TMR', 0]]);
    this.posSel(r, 'LT_ANNUN', 'ANNUN', [['DAY', 1], ['NGT', 0]]);
    r = el('div', 'ohp-row', ohp);
    this.posSel(r, 'SIGN_SEATBELT', 'SEAT BELT', [['ON', 2], ['AUTO', 1], ['OFF', 0]]);
    this.posSel(r, 'SIGN_NOSMOKING', 'NO SMOKING', [['ON', 2], ['AUTO', 1], ['OFF', 0]]);
    this.posSel(r, 'EMG_LIGHTS', 'EMG LIGHTS', [['ON', 2], ['ARM', 1], ['OFF', 0]]);
    r = el('div', 'ohp-row', ohp);
    this.pbX(r, 'CALL_EMG', 'EMG', ['CALL_EMG_CALL', 'CALL', 'a'], undefined, true);
    this.pbX(r, 'CALL_CABIN', 'CABIN', ['CALL_CABIN_CALL', 'CALL', 'w'], undefined, true);
    this.pbX(r, 'CALL_GND', 'GND', ['CALL_GND_CALL', 'CALL', 'w'], undefined, true);
    this.pbX(r, 'SELCAL', 'SELCAL', ['SELCAL_HF', 'HF', 'w'], ['SELCAL_VHF2', 'VHF2', 'w'], true);
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'LIGHTS  -  STATE');
    const sb = (n: string): string => (num(n, 'bool') > 0.5 ? 'ON' : '-');
    this.kvList(c2, [
      ['SIM BEACON / NAV / STROBE / LOGO', () => [['LIGHT BEACON', 'LIGHT NAV', 'LIGHT STROBE', 'LIGHT LOGO'].map(sb).join(' / '), 'w']],
      ['SIM WING / TAXI / LANDING', () => [['LIGHT WING', 'LIGHT TAXI', 'LIGHT LANDING'].map(sb).join(' / '), 'w']],
      ['SEAT BELT / NO SMOKING signs', () => [(num(LTS.SEATBELT) > 0.5 ? 'ON' : '-') + ' / ' + (num(LTS.NOSMOKING) > 0.5 ? 'ON' : '-'), 'w']],
      ['EMERGENCY LIGHTS', () => [(num(LTS.EMG) > 0.5 ? 'ON' : '-') + '  battery used ' + Math.round(num(LTS.EMG_T)) + ' s / 600', num(LTS.EMG) > 0.5 ? 'a' : 'c']],
      ['COCKPIT DOME TIMER', () => [Math.round(num(LTS.CKP_TIMER)) + ' s', 'w']],
      ['ANNUNCIATORS', () => [num(LTS.NIGHT) > 0.5 ? 'NIGHT (dim)' : 'DAY', 'w']],
      ['WIPERS LH / RH (arm 0..1)', () => [num(LTS.WIPER_L).toFixed(2) + ' / ' + num(LTS.WIPER_R).toFixed(2), 'w']],
      ['CALLS out / in, SELCAL', () => [Math.round(num(MISC.CALL)) + ' / ' + Math.round(num(MISC.CALL_IN)) + ', ' + Math.round(num(MISC.SELCAL)), 'w']],
    ]);
    const ch = el('div', 'chips', c2);
    for (const [t, lv, bit] of [['INCOMING CABIN CALL', MISC.CALL_IN, 2], ['INCOMING GND CALL', MISC.CALL_IN, 4], ['INCOMING EMG CALL', MISC.CALL_IN, 1], ['SELCAL HF', MISC.SELCAL, 1], ['SELCAL VHF2', MISC.SELCAL, 2]] as [string, string, number][]) {
      const c = el('div', 'chip', ch, t); onTap(c, () => setL(lv, Math.round(num(lv)) | bit));
    }
  }

  private buildCb(page: HTMLElement): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'OVERHEAD CIRCUIT BREAKERS  -  tap to pull / push (red = pulled)');
    const grid = el('div', 'cbgrid', c1);
    for (const r of ['A', 'B', 'C', 'D', 'E']) {
      const row = el('div', 'cbrow', grid);
      el('div', 'cbl', row, r);
      for (let c = 1; c <= 28; c++) {
        const cb = CBS.find(x => x.id === r + c);
        const d = el('div', 'cb', row, cb ? String(cb.amps) : '');
        if (!cb) { d.className = 'cb none'; continue; }
        d.title = cb.label;
        onTap(d, () => setL(cb.lvar, num(cb.lvar) > 0.5 ? 0 : 1));
        this.upd.push(() => { d.className = 'cb' + (num(cb.lvar) > 0.5 ? ' out' : ''); });
      }
    }
    const info = el('div', 'kvs', c1); const pulled = el('div', 'kv', info); el('span', 'k', pulled, 'PULLED'); const pv = el('span', 'v', pulled);
    this.upd.push(() => { const l = CBS.filter(x => num(x.lvar) > 0.5).map(x => x.id + ' ' + x.label); pv.textContent = l.length ? l.join(', ') : 'none'; pv.className = 'v ' + (l.length ? 'a' : 'c'); });
    const ch = el('div', 'chips', c1); const all = el('div', 'chip', ch, 'PUSH ALL IN'); onTap(all, () => { for (const x of CBS) { setL(x.lvar, 0); } });
    el('div', 'apu-note', c1, 'Breakers with a modelled consumer cut it when pulled (displays, radios, autopilot, fuel pumps, fire detection / squibs, ' +
       'ignition / start, landing / nav lights, hydraulic STBY pump control, ice protection, CPCS, oxygen ...). The others only move.');
  }

  // ------------------------------------------------------------------------ aural pass (2026-10-09): EGPWS settings / test + sound check
  private buildAural(page: HTMLElement): void {
    const ids = Object.keys(AURAL);
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'EGPWS  -  settings that sit on the aircraft\'s GPWS panel / MFD TEST menu');
    const TERR = ['OFF', 'CLEAR', 'CAUTION TERRAIN', 'TERRAIN PULL UP']; const ANNS = ['-', 'GND PROX', 'PULL UP', 'WIND SHEAR (caution)', 'WIND SHEAR'];
    const MODES: Record<number, string> = { 0: '-', 1: 'MODE 1 SINK RATE', 2: 'MODE 2 TERRAIN', 3: "MODE 3 DON'T SINK", 4: 'MODE 4 TOO LOW', 5: 'MODE 5 GLIDESLOPE',
      7: 'MODE 7 WINDSHEAR', 8: 'TERRAIN CLEARANCE FLOOR', 9: 'LOOK-AHEAD TERRAIN', 10: 'SELF TEST' };
    this.kvList(c1, [
      ['POWER (115 V AC BUS 1)', () => acOk(num(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 'volts')) ? ['ON', 'c'] : ['OFF', 'a']],
      ['ALERTING', () => { const m = Math.round(num(AUR.MODE)); return [MODES[m] || String(m), m ? 'a' : 'c']; }],
      ['PFD BOX', () => { const a = Math.round(num(AUR.GPWS_ANN)); return [ANNS[a] || '-', a ? 'a' : 'c']; }],
      ['LOOK-AHEAD', () => { const t = Math.round(num(AUR.TERR)); return t < 0 ? ['NO TERRAIN DATA', 'a'] : [TERR[t] || '-', t >= 2 ? 'a' : 'c']; }],
      ['RUNWAY DATA (from the FMS)', () => {
        try { const j = JSON.parse(GetStoredData('DO328_GPWS_APTS') || '{}') as { apts?: { id: string }[] }; const a = j.apts || [];
          return [a.length ? a.map(x => x.id).join(' ') : 'none within 20 NM', a.length ? 'c' : 'w']; } catch (e) { return ['-', 'w']; } }],
      // v0.69b: what the EGPWS itself sees (the systems host had none before the v0.68b html: nuisance terrain alerts on every take-off / landing)
      ['RUNWAY DATA (in the EGPWS)', () => { const n = Math.round(num(AUR.NAPTS)); return [n ? `${n} airport${n > 1 ? 's' : ''}` : 'NONE', n ? 'c' : 'a']; }],
    ]);
    const ch = el('div', 'chips', c1);
    const CO = ['CALLOUTS: STANDARD (1000 500 100 50 ... 10)', "CALLOUTS: '500' ONLY", 'CALLOUTS: FULL (1000 ... 10)', 'CALLOUTS: BASIC (500 + MINIMUMS)'];
    const co = el('div', 'chip', ch); onTap(co, () => setL(AUR.CALLOUTS, (Math.round(num(AUR.CALLOUTS)) + 1) % CO.length));
    this.upd.push(() => { co.textContent = CO[Math.round(num(AUR.CALLOUTS))] || CO[0]; });
    const ti = el('div', 'chip', ch, 'TERR INHIB'); onTap(ti, () => setL(AUR.TERR_INHIB, num(AUR.TERR_INHIB) > 0.5 ? 0 : 1));
    this.upd.push(() => { ti.className = 'chip' + (num(AUR.TERR_INHIB) > 0.5 ? ' on' : ''); });
    const te = el('div', 'chip test', ch, 'EGPWS SELF TEST (ground)'); onTap(te, () => setL(AUR.TEST, 1));
    el('div', 'apu-note', c1, 'Self test: GND PROX + GLIDESLOPE, PULL UP, WINDSHEAR, TERRAIN TERRAIN PULL UP (Honeywell sequence). Callout sets: ' +
       'TMJ Fig. 81 shows ...FIVE HUNDRED...; STANDARD, FULL and BASIC add APPROACHING MINIMUMS / MINIMUMS at the PFD DH / MDA. TERR INHIB stops the look-ahead ' +
       'and the terrain clearance floor only.');
    // traffic + weather build: TCAS status, self test and the test intruders (a sim aid: real traffic is needed for a TA / RA otherwise)
    const ct = el('div', 'card', page);
    el('div', 'card-title', ct, 'TCAS  -  RT-910 (mode on the RMU ATC / TCAS window; traffic on the MFD: DISPLAY > TCAS)');
    const TM = ['NO POWER (TCAS FAIL)', 'STANDBY (TCAS OFF)', 'TA ONLY', 'TA/RA', 'SELF TEST', 'FAIL'];
    this.kvList(ct, [
      ['POWER (115 V AC BUS 1)', () => acOk(num(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 'volts')) ? ['ON', 'c'] : ['OFF', 'a']],
      ['MODE', () => { const m = Math.round(num(TC.MODE)); return [TM[m] || String(m), m >= 3 && m <= 4 ? 'c' : 'a']; }],
      ['ADVISORIES', () => { const ta = Math.round(num(TC.TA_N)), ra = Math.round(num(TC.RA_N)); return [`TA ${ta}  RA ${ra}`, ta + ra ? 'a' : 'c']; }],
      ['RA ON THE VSI', () => {
        if (num(TC.RA) < 0.5) { return ['-', 'c']; }
        const lo = num(TC.RED_LO), hi = num(TC.RED_HI), gl = num(TC.GRN_LO), gh = num(TC.GRN_HI);
        const t = [lo > -99999 ? `red below ${lo}` : '', hi < 99999 ? `red above ${hi}` : '', gh > gl ? `green ${gl}..${gh}` : ''].filter(x => x).join(', ');
        return [t + ' fpm', 'a'];
      }],
      ['TEST INTRUDER', () => { const n = Math.round(num(TC.SIM)); return [n ? TEST_SCEN[n - 1].name : 'none', n ? 'a' : 'c']; }],
    ]);
    const tch = el('div', 'chips', ct);
    onTap(el('div', 'chip test', tch, 'TCAS SELF TEST'), () => setL(TC.TEST_N, num(TC.TEST_N) + 1));
    TEST_SCEN.forEach((sc, k) => {
      const c = el('div', 'chip', tch, sc.name); onTap(c, () => setL(TC.SIM, k + 1));
      this.upd.push(() => { c.className = 'chip' + (Math.round(num(TC.SIM)) === k + 1 ? ' on' : ''); });
    });
    onTap(el('div', 'chip', tch, 'REMOVE INTRUDER'), () => setL(TC.SIM, 0));
    el('div', 'apu-note', ct, 'Test intruders are a simulator aid, not a TCAS function: one target is spawned relative to the aircraft when tapped ' +
       '(HEAD-ON LEVEL: 7 NM ahead, same altitude, 250 kt - a TA about 40 s and an RA about 25 s before it would hit) and flies straight until ' +
       'it is 30 NM away or 150 s have passed. The RMU must be in TA/RA (TA ONLY: no RAs); RAs are inhibited below 1000 ft radio altitude.');
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'SOUND CHECK  -  tap to play once (loops play 2.5 s); every sound has its own sound.xml slot');
    const now = el('div', 'kvs', c2); const nr = el('div', 'kv', now); el('span', 'k', nr, 'PLAYING'); const nv = el('span', 'v', nr);
    this.upd.push(() => {
      const t = Math.round(num(AUR.NOW_TONE)), v = Math.round(num(AUR.NOW_VOICE));
      const l = [t ? ids[t - 1] : '', v ? ids[v - 1] : ''].filter(x => x); nv.textContent = l.length ? l.join(' + ') : '-'; nv.className = 'v ' + (l.length ? 'a' : 'c');
    });
    const all = el('div', 'chips', c2);
    const pa = el('div', 'chip test', all, 'PLAY ALL'); onTap(pa, () => setL(AUR.PLAYALL, 1));
    this.upd.push(() => { pa.className = 'chip test' + (Math.round(num(AUR.PLAYALL)) === 1 ? ' on' : ''); });
    const sp = el('div', 'chip', all, 'STOP'); onTap(sp, () => setL(AUR.PLAYALL, 2));
    const grid = el('div', 'chips', c2);
    ids.forEach((id, n) => { const b = el('div', 'chip', grid, id.replace(/^(T|V|C|S)_/, '')); b.title = id; onTap(b, () => setL(AUR.PLAY, n + 1)); });
  }

  // ------------------------------------------------------------------------ EICAS pass: CAS / MW-MC / door + APU fault injection
  private buildCas(page: HTMLElement): void {
    const c1 = el('div', 'card', page);
    el('div', 'card-title', c1, 'CREW ALERTING  -  same list as the EICAS CAS field (red = Red Warning Panel)');
    const PH = ['NONE', '1  GROUND, ENGINES OFF', '2  TAKE-OFF', '3  LANDING'];
    this.kvList(c1, [
      ['MASTER WARNING', () => num(CASV.MW) > 0.5 ? ['ON', 'a'] : ['off', 'c']],
      ['MASTER CAUTION', () => num(CASV.MC) > 0.5 ? ['ON', 'a'] : ['off', 'c']],
      ['INHIBIT PHASE', () => [PH[Math.round(num(CASV.PHASE))] || '?', 'w']],
    ]);
    const rr = el('div', 'chips', c1); const rb = el('div', 'chip', rr, 'RESET MASTER WARNING / CAUTION'); onTap(rb, () => setL(CASV.RESET, 1));
    const list = el('div', 'kvs', c1);
    const rows: HTMLElement[] = [];
    for (let i = 0; i < 18; i++) { rows.push(el('div', 'kv', list)); }
    this.upd.push(() => {
      const act: number[] = [];
      for (let n = 0; n < CAS_TABLE.length; n++) { if ((num(CASV.word(Math.floor(n / 30))) & (1 << (n % 30))) !== 0) { act.push(n); } }
      act.sort((a, b) => 'WCS'.indexOf(CAS_TABLE[a].l) - 'WCS'.indexOf(CAS_TABLE[b].l));
      rows.forEach((r, i) => {
        const n = act[i]; r.textContent = n === undefined ? (i === 0 ? 'no messages' : '') : CAS_TABLE[n].t + '   (' + CAS_TABLE[n].s + ')';
        r.className = 'kv ' + (n === undefined ? 'c' : (CAS_TABLE[n].l === 'W' ? 'a' : (CAS_TABLE[n].l === 'C' ? 'a' : 'b')));
        r.style.color = n === undefined ? '' : (CAS_TABLE[n].l === 'W' ? '#ff5050' : (CAS_TABLE[n].l === 'C' ? '#f5ca00' : '#00a8ec'));
      });
    });
    void CAS_WORDS;
    const c2 = el('div', 'card', page);
    el('div', 'card-title', c2, 'DOORS  -  tap: open / close (the model door moves too)  -  sensor fault: 1 sensor / both');
    const st = readDoors();
    DOOR_LIST.forEach((d, i) => {
      const row = el('div', 'chips', c2);
      const lab = d.id === 'EMERG_L' ? 'EMERG LH' : (d.id === 'EMERG_R' ? 'EMERG RH' : d.label);
      const o = el('div', 'chip', row, lab + (st[i] ? '' : ''));
      onTap(o, () => setL(d.lvar, num(d.lvar) > 0.5 ? 0 : 100));
      const f1 = el('div', 'chip', row, 'SENSOR'); onTap(f1, () => setL(DOORFAIL.SENS, Math.round(num(DOORFAIL.SENS)) ^ (1 << i)));
      const f2 = el('div', 'chip', row, 'BOTH'); onTap(f2, () => setL(DOORFAIL.SENS2, Math.round(num(DOORFAIL.SENS2)) ^ (1 << i)));
      this.upd.push(() => {
        const s = readDoors()[i];
        o.className = 'chip' + (s.open ? ' on' : ''); o.textContent = lab + (s.open ? '  OPEN' : '  closed');
        f1.className = 'chip' + (s.sens1 ? ' on' : ''); f2.className = 'chip' + (s.sens2 ? ' on' : '');
      });
    });
    const c3 = el('div', 'card', page);
    el('div', 'card-title', c3, 'APU FAULT  -  on the ground every cause shuts the APU down (APU FAIL); in flight only OVERSPEED, the rest give APU LIMIT EXCEED');
    const row = el('div', 'chips', c3);
    [['NONE', 0], ['OVERTEMP EGT', 1], ['OVERSPEED', 2], ['OVERCURRENT ECU', 3], ['OIL PRESS LOW', 4], ['OIL TEMP HIGH', 5]].forEach(([t, v]) => {
      const ch = el('div', 'chip', row, String(t)); onTap(ch, () => setL(FAIL.APU, Number(v)));
      this.upd.push(() => { ch.className = 'chip' + (Math.round(num(FAIL.APU)) === v && v ? ' on' : ''); });
    });
  }

  // ------------------------------------------------------------------------ failure injection
  private buildFails(card: HTMLElement): void {
    el('div', 'card-title', card, 'FAILURES (debug)');
    const row = el('div', 'chips', card);
    for (const [k, label] of FAILS) {
      const c = el('div', 'chip', row, label);
      onTap(c, () => setL(FAIL[k], num(FAIL[k]) > 0.5 ? 0 : 1));
      this.upd.push(() => { c.className = 'chip' + (num(FAIL[k]) > 0.5 ? ' on' : ''); });
    }
    const t = el('div', 'chip test', row, 'LAMP TEST');
    onTap(t, () => setL(ELEC.LAMP_TEST_EFB, num(ELEC.LAMP_TEST_EFB) > 0.5 ? 0 : 1));   // v3: the overhead LAMP TEST owns LAMP_TEST
    this.upd.push(() => { t.className = 'chip test' + (num(ELEC.LAMP_TEST) > 0.5 ? ' on' : ''); });
  }

  // ------------------------------------------------------------------------ raw tables
  private buildTables(card: HTMLElement): void {
    el('div', 'card-title', card, 'CONTACTORS');
    const ct = el('div', 'cols', card);
    for (const n of CONTACTORS) {
      const r = el('div', 'kv', ct);
      const dot = el('span', 'dot', r); el('span', 'k', r, n.replace(/^L_/, '')); el('span', 'n', r, (LINE_NOTES[n] || '').split(' (')[0]);
      this.upd.push(() => { dot.className = 'dot ' + (num(`LINE CONNECTION ON:${(LINE as Record<string, number>)[n]}`, 'bool') > 0.5 ? 'on' : 'off'); });
    }
    el('div', 'card-title gap', card, 'BUSES');
    const bt = el('div', 'cols', card);
    for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) {
      const r = el('div', 'kv', bt); el('span', 'k', r, b); const v = el('span', 'v', r);
      this.upd.push(() => { const vv = num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts'), aa = num(`ELECTRICAL BUS AMPS:${BUS[b]}`, 'amperes'); v.textContent = `${vv.toFixed(1)} V  ${aa.toFixed(1)} A`; });
    }
    el('div', 'card-title gap', card, 'SOURCES');
    const st = el('div', 'cols', card);
    for (const b of Object.keys(BATT) as (keyof typeof BATT)[]) {
      const r = el('div', 'kv', st); el('span', 'k', r, b); const v = el('span', 'v', r); const i = BATT[b];
      this.upd.push(() => { v.textContent = `${num(`ELECTRICAL BATTERY VOLTAGE:${i}`, 'volts').toFixed(1)} V  ${num(`ELECTRICAL BATTERY LOAD:${i}`, 'amperes').toFixed(1)} A  ${num(`ELECTRICAL BATTERY ESTIMATED CAPACITY PCT:${i}`, 'percent').toFixed(0)} %`; });
    }
    for (const g of Object.keys(GEN) as (keyof typeof GEN)[]) {
      const r = el('div', 'kv', st); el('span', 'k', r, g); const v = el('span', 'v', r); const i = GEN[g];
      this.upd.push(() => { v.textContent = `${num(`ELECTRICAL GENERATOR VOLTAGE:${i}`, 'volts').toFixed(1)} V  ${num(`ELECTRICAL GENERATOR AMPS:${i}`, 'amperes').toFixed(1)} A  sw ${num(`ELECTRICAL GENERATOR SWITCH:${i}`, 'bool')}`; });
    }
    for (const x of Object.keys(EXT) as (keyof typeof EXT)[]) {
      const r = el('div', 'kv', st); el('span', 'k', r, x); const v = el('span', 'v', r); const i = EXT[x];
      this.upd.push(() => { v.textContent = `avail ${num(`EXTERNAL POWER AVAILABLE:${i}`, 'bool')}  sw ${num(`EXTERNAL POWER ON:${i}`, 'bool')}  ${num(`ELECTRICAL EXTERNAL POWER VOLTAGE:${i}`, 'volts').toFixed(1)} V`; });
    }
    const r = el('div', 'kv', st); el('span', 'k', r, 'SIM'); const v = el('span', 'v', r);
    this.upd.push(() => { v.textContent = `N2 ${num('TURB ENG N2:1', 'percent').toFixed(1)} / ${num('TURB ENG N2:2', 'percent').toFixed(1)} %  APU ${num('APU PCT RPM', 'percent').toFixed(1)} %  ${num('SIM ON GROUND', 'bool') > 0.5 ? 'GND' : 'AIR'}  ESS src ${num(ELEC.ESS_SRC)}`; });
  }
}

registerInstrument('do328-efb', Do328Efb as unknown as CustomElementConstructor);   // cast: msfs-types vs TS 6 DOM lib
