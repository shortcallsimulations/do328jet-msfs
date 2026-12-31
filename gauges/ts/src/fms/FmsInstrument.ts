/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - Honeywell FMZ-2000 FMS (single NZ-2000 + CD-810 CDU on the pedestal), first build v0.27 (2026-10-08).
// the author: 'start work on the FMS' - single FMS, SimBrief import or manual entry, CDU + LNAV first (MFD map next build).
// This gauge owns the flight plan (msfs-sdk FlightPlanner on the sim's nav data base), the CDU pages and lateral guidance (msfs-sdk
// LNAV computer + roll steering).  Outputs for the autopilot (ApLogic NAV with FMS source) and the PFDs are L:vars (LV below).
// Inputs (make_cfg cdu_components, as the RMUs): each key node CKPT_PED_CDU_<id> bumps the click counter L:DO328_CDU_N_<id> (+ press time
// L:DO328_CDU_T_<id> for its push animation); this gauge polls the counters at 20 Hz.  Ids: LSK_L1..4 / LSK_R1..4, PERF NAV PREV NEXT FPL
// PROG DIR, KA..KZ, D0..D9, DOT, DASH, SLASH, DEL, CLR.  BRT knob = detent counter L:DO328_CDU_K_BRT (5 % per detent) ->
// L:DO328_CDU_BRT (0..100) x photocell.  Power: DC BUS 1 through CB B4 'FMS CDU' (handout CB panel).  Not in this build: PC keyboard typing (the author:
// 'Keyboard capture doesn't have to be a priority'), performance (PERF pages are stubs), VNAV.
// FMS build 2 (2026-10-08): the display model of the plan goes to the MFD MAP / PLAN formats on a flow-event synced bus (shared/
// MapBus.ts, core/MapPublisher.ts) - rebuilt every second, published when it changed and at least every 10 s; MFD CURSOR XFER
// (designator ident or lat / lon) arrives on the same bus and goes to the scratchpad.
// Traffic + weather build (2026-10-09): the RT-910 TCAS computer (tcas/TcasComputer.ts) also lives here - own power (115 V AC BUS 1),
// updated every tick before the FMS power check; its traffic list goes to the MFDs on the same map bus.
// v1.34 (2026-10-26): position sensors each tick (core/PosSensors.ts: navigation mode, DR / DGRAD annunciators, failed sensors from
// L:DO328_FAIL_ADC_n / _AHRS_n, NAV receivers from the sim's NAV / DME vars), TEXT WX from the sim's METAR / TAF (FacilityLoader), the
// FLIGHT SUMMARY shown 15 s after landing with FLIGHT SUMMARY OUTPUT CDU ON, TAKEOFF / LANDING VSPEED cancel (core/Setup.ts).
import { BitFlags, EventBus, FacilityLoader, FacilityRepository, FacilitySearchType, LegDefinitionFlags, MagVar } from '@microsoft/msfs-sdk';
import { Fms, FmsHost, SEG, gcNm } from './core/Fms';
import { buildDispPlan } from './core/MapPublisher';
import { MAP_FPL, MAP_XFER, MapEvents, STORE_FPL, STORE_XFER, storeGet, storeSet } from '../shared/MapBus';
import { Guidance, GuidanceOut, lnavDistOf } from './core/Guidance';
import { SimNavData } from './core/NavData';
import { cleanTail, norm360, packIdent, packTail2 } from './core/Format';
import { Cdu } from './cdu/Cdu';
import { CDU_H, CDU_W, CduRenderer } from './cdu/CduRenderer';
import { Pages } from './cdu/Pages';
import { SimData } from './cdu/pages/Prog';
import { FMA_VN, VM, Vnav, VnavIn } from './core/Vnav';
import { TuneHost, Tuner } from './core/Tune';
import { Custom } from './core/Custom';
import { ApprMode } from './core/Appr';
import { GpwsApts } from './core/GpwsApts';
import { PerfRwys } from './core/PerfRwys';
import { metarToWx } from '../shared/Told';
import { TcasComputer, simTraffic } from './tcas/TcasComputer';
import { MAP_TCAS } from '../shared/TcasDefs';
import type { Uplink } from '../shared/Ofp';
import { dl } from './cdu/pages/Datalink';
import { MSG_CMP } from './core/FuelMgt';
import { FLTSUM, FltSumData } from './core/FltSum';
import { Store } from './core/Store';
import type { WxRep } from './cdu/pages/DlWx';

const BUS_DC1 = 8;                                                       // ElecTopology BUS.DC_BUS_1
export const LV = {
  CB: 'L:DO328_OH_CB_B4', BRT: 'L:DO328_CDU_BRT',
  // guidance outputs (FMS = navigation source for the AP / PFD)
  VALID: 'L:DO328_FMS_VALID',              // 1 = LNAV steering valid (active leg, powered, position initialised)
  BANK: 'L:DO328_FMS_BANK_CMD',            // deg, + = LEFT (AUTOPILOT BANK HOLD REF convention)
  XTK: 'L:DO328_FMS_XTK',                  // NM, + = aircraft right of the desired track
  DTK: 'L:DO328_FMS_DTK',                  // deg magnetic
  FSD: 'L:DO328_FMS_FSD',                  // NM lateral full-scale deflection (5 enroute, 1 terminal, 0.3 approach)
  TO_ID: 'L:DO328_FMS_TO_ID',              // packed ident (Format.packIdent)
  TAIL_A: 'L:DO328_FMS_TAIL_A', TAIL_B: 'L:DO328_FMS_TAIL_B',   // v1.89: PERF INIT TAIL # in use (Format.packTail2: chars 1-4 / 5-7) - the MFD FLT ID
  TO_DIST: 'L:DO328_FMS_TO_DIST',          // NM
  TO_BRG: 'L:DO328_FMS_TO_BRG',            // deg magnetic
  TO_ETE: 'L:DO328_FMS_TO_ETE',            // min
  HDG_LEG: 'L:DO328_FMS_HDG_LEG',          // 1 = active leg is a heading / vector leg
  DIR_LEG: 'L:DO328_FMS_DIR_LEG',          // v0.70: 1 = active leg is a direct-to (ApLogic: LNAV captures at once near its path)
  // CDU annunciators (lit twins on the model)
  A_DSPLY: 'L:DO328_CDU_ANN_DSPLY', A_DR: 'L:DO328_CDU_ANN_DR', A_DGRAD: 'L:DO328_CDU_ANN_DGRAD', A_MSG: 'L:DO328_CDU_ANN_MSG',
  A_OFFSET: 'L:DO328_CDU_ANN_OFFSET', A_APRCH: 'L:DO328_CDU_ANN_APRCH',
  // build 3: VNAV (FMS -> FGC / PFD; ApLogic executes the submode), approach mode, lateral limits
  VN_AVAIL: 'L:DO328_FMS_VN_AVAIL',        // 1 = VNAV may be engaged (PERF confirmed, FMS source, plan)
  VN_MODE: 'L:DO328_FMS_VN_MODE',          // Vnav VM: 0 off, 1 ARM, 2 VFLCH, 3 VASL, 4 VALT, 5 VPTH
  VN_ARM: 'L:DO328_FMS_VN_ARM',            // armed bits 4 VASL, 8 VPTH, 16 VNAV
  VN_TGT: 'L:DO328_FMS_VN_TGT',            // ft, altitude target of the submode
  VN_VS: 'L:DO328_FMS_VN_VS',              // fpm, VASL / VPTH vertical speed command
  VN_SPD: 'L:DO328_FMS_SPD',               // kt CAS, FMS speed command (VFLCH; PFD FMS speed bug)
  VN_VDEV: 'L:DO328_FMS_VDEV',             // ft, + = above the path
  VN_VDEV_ON: 'L:DO328_FMS_VDEV_ON',       // 1 = vertical deviation scale shown
  VN_VTA: 'L:DO328_FMS_VTA',               // 1 = vertical track alert
  ROLL_RATE: 'L:DO328_FMS_ROLL_RATE',      // deg/s LNAV roll rate (3 enroute, 5.5 approach)
  MAX_BANK: 'L:DO328_FMS_MAX_BANK',        // deg LNAV bank limit (25, 30 in holds / procedure turns / arcs)
  HDGSEL_N: 'L:DO328_FMS_HDGSEL_N',        // counter: a FLY HDG SEL intercept leg became active -> LNAV drops to HDG (LN-8)
};
/** inputs from the FGC (ApLogic) / RMU */
const IN = {
  VNAV_ON: 'L:DO328_VNAV_ON', VNAV_FLCH_N: 'L:DO328_VNAV_FLCH_N', VNAV_UNAVAIL_N: 'L:DO328_VNAV_UNAVAIL_N', FMA_VERT: 'L:DO328_FMA_VERT',
  FMA_LAT: 'L:DO328_FMA_LAT', NAVSRC1: 'L:DO328_NAVSRC_1', NAVSRC2: 'L:DO328_NAVSRC_2', ALT_SET: 'L:DO328_AP_ALT_SET', GA_N: 'L:DO328_FMS_GA_N',
  RMU_FMS_DIS: 'L:DO328_RMU_FMS_DIS', TLA1: 'L:DO328_TLA_1', TLA2: 'L:DO328_TLA_2',
  DIR_RE_N: 'L:DO328_FMS_DIR_RE_N',        // v0.71 counter (ApLogic): LNAV engaged on a direct-to - rebuild it from the present position
};
const KEY_IDS: string[] = ['LSK_L1', 'LSK_L2', 'LSK_L3', 'LSK_L4', 'LSK_R1', 'LSK_R2', 'LSK_R3', 'LSK_R4', 'PERF', 'NAV', 'PREV', 'NEXT', 'FPL',
  'PROG', 'DIR', 'DEL', 'CLR', 'DOT', 'DASH', 'SLASH'];
for (let i = 0; i < 26; i++) { KEY_IDS.push('K' + String.fromCharCode(65 + i)); }
for (let i = 0; i < 10; i++) { KEY_IDS.push('D' + i); }
/** counter id -> Cdu.key() name */
function keyName(id: string): string {
  if (id.indexOf('LSK_') === 0) { return id.substring(4); }
  if (/^K[A-Z]$/.test(id) || /^D\d$/.test(id)) { return id.substring(1); }
  return ({ DOT: '.', SLASH: '/', DASH: '-' } as Record<string, string>)[id] || id;
}
const num = (n: string, u = 'number'): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };
const str = (n: string): string => { const v = SimVar.GetSimVarValue(n, 'string') as unknown; return typeof v === 'string' ? v : ''; };
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
declare function GetStoredData(k: string): string | null;
declare function SetStoredData(k: string, v: string): void;

/** sim state read once per tick (the pages call the host many times per render) */
class SimHost implements FmsHost {
  public lat = NaN; public lon = NaN; private s: Record<string, number> = {};
  private mv = 0; private mvAt = -1e9;
  public refresh(now: number): void {
    this.lat = num('PLANE LATITUDE', 'degree latitude'); this.lon = num('PLANE LONGITUDE', 'degree longitude');
    const s = this.s;
    s.utc = num('E:ZULU TIME', 'seconds'); s.gs = num('GROUND VELOCITY', 'knots'); s.trk = num('GPS GROUND TRUE TRACK', 'degrees');
    s.alt = num('INDICATED ALTITUDE', 'feet'); s.gnd = num('SIM ON GROUND', 'bool'); s.ias = num('AIRSPEED INDICATED', 'knots');
    s.tas = num('AIRSPEED TRUE', 'knots'); s.vs = num('VERTICAL SPEED', 'feet per minute'); s.hdg = num('PLANE HEADING DEGREES TRUE', 'degrees');
    s.wd = num('AMBIENT WIND DIRECTION', 'degrees'); s.ws = num('AMBIENT WIND VELOCITY', 'knots');
    if (now - this.mvAt > 5000) { this.mvAt = now; try { this.mv = MagVar.get(this.lat, this.lon); } catch (e) { this.mv = -num('MAGVAR', 'degrees'); } }
  }
  public utcSec(): number { return this.s.utc || 0; }
  public pos(): { lat: number; lon: number } { return { lat: this.lat, lon: this.lon }; }
  public gs(): number { return this.s.gs || 0; }
  public trkTrue(): number { return this.s.trk || 0; }
  public magvar(): number { return this.mv; }
  public altFt(): number { return this.s.alt || 0; }
  public onGround(): boolean { return (this.s.gnd || 0) > 0.5; }
  public ias(): number { return this.s.ias || 0; }
  public tas(): number { return this.s.tas || 0; }
  public vs(): number { return this.s.vs || 0; }
  public hdgTrue(): number { return this.s.hdg || 0; }
  public windDir(): number { return this.s.wd || 0; }
  public windSpd(): number { return this.s.ws || 0; }
  public bank(): number { return num('PLANE BANK DEGREES', 'degrees'); }   // v0.71 (Fms.dirLead)
  public selAltFt(): number { return num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'); }   // v0.84 (Fms.holdResize climb lead)
}

const SIMDATA: SimData = {
  nav: (i) => ({ id: str(`NAV IDENT:${i}`), mhz: num(`NAV ACTIVE FREQUENCY:${i}`, 'MHz'), auto: false }),
  fuelLb: () => num('FUEL TOTAL QUANTITY WEIGHT', 'pounds'), grossLb: () => num('TOTAL WEIGHT', 'pounds'),
  windDirTrue: () => num('AMBIENT WIND DIRECTION', 'degrees'), windSpd: () => num('AMBIENT WIND VELOCITY', 'knots'),
  hdgMag: () => num('PLANE HEADING DEGREES MAGNETIC', 'degrees'), trkMag: () => num('GPS GROUND MAGNETIC TRACK', 'degrees'),
  gs: () => num('GROUND VELOCITY', 'knots'), cas: () => num('AIRSPEED INDICATED', 'knots'), tas: () => num('AIRSPEED TRUE', 'knots'),
  mach: () => num('AIRSPEED MACH', 'mach'), palt: () => num('PRESSURE ALTITUDE', 'feet'), balt: () => num('INDICATED ALTITUDE', 'feet'),
  vs: () => num('VERTICAL SPEED', 'feet per minute'), sat: () => num('AMBIENT TEMPERATURE', 'celsius'),
  isa: () => num('AMBIENT TEMPERATURE', 'celsius') - (15 - 1.98 * Math.max(0, num('PRESSURE ALTITUDE', 'feet')) / 1000),
  tat: () => num('TOTAL AIR TEMPERATURE', 'celsius'),
  ffLbh: () => num('ENG FUEL FLOW PPH:1', 'pounds per hour') + num('ENG FUEL FLOW PPH:2', 'pounds per hour'),
  baroHpa: () => num('L:DO328_BARO_HPA_1') > 0.5,
  // v1.34 POS SENSORS / MAINTENANCE / TAKEOFF 3/3
  rx: (n) => ({ mhz: num(`NAV ACTIVE FREQUENCY:${n}`, 'MHz'), ident: str(`NAV IDENT:${n}`), hasNav: num(`NAV HAS NAV:${n}`, 'bool') > 0.5,
    hasDme: num(`NAV HAS DME:${n}`, 'bool') > 0.5, dmeNm: num(`NAV DME:${n}`, 'nautical miles'), radial: num(`NAV RADIAL:${n}`, 'degrees') }),
  gpsAltFt: () => num('PLANE ALTITUDE', 'feet'),
  aglFt: () => num('PLANE ALT ABOVE GROUND', 'feet'),
  failed: () => {
    const out: string[] = [];
    for (const k of ['ADC', 'AHRS']) { for (const n of [1, 2]) { if (num(`L:DO328_FAIL_${k}_${n}`) > 0.5) { out.push(`${k} ${n}`); } } }
    return out;
  },
};

class Do328Fms extends BaseInstrument {
  // v0.27a: local bus, no cross-view sync - the default sync (GenericDataListener) threw 'this.listener.onDataReceived' in the sim
  // (the listener's ready callback ran before RegisterGenericDataListener returned); nothing outside this gauge listens to it yet
  private readonly bus = new EventBus(() => ({ sendSyncedEvent: (): void => { /* local only */ } }), false);
  private readonly host = new SimHost();
  private loader!: FacilityLoader;
  private gpwsApts!: GpwsApts;                                  // aural pass: runway data for the EGPWS
  private perfRwys!: PerfRwys;                                  // v0.55: runway data for the EFB Performance app
  private tcas: TcasComputer | null = null;                     // traffic + weather build: RT-910 TCAS (own power, runs before the FMS power check)
  private fms!: Fms;
  private guid!: Guidance;
  private cdu!: Cdu;
  private view!: CduRenderer;
  private dim!: HTMLDivElement;
  private ready = false;
  private last = 0; private lastCalc = 0; private lastStore = 0; private lastDraw = 0;
  private powered = false; private poweredAt = 0;
  private act = -1; private wasAir = false;
  private gout: GuidanceOut | null = null;
  private outKey = '';
  private mapBus: EventBus | null = null;
  private vnav!: Vnav;
  private tuner!: Tuner;
  private appr!: ApprMode;
  private cnt3: Record<string, number> = {};
  private hdgSelN = 0;
  private mapSeq = 0; private mapKey = ''; private lastMap = 0; private lastMapPub = 0;
  private xferN = -1;
  private efbUpN = -1; private efbPerfN = -1;          // v0.45 EFB -> FMS (data store 'n|json'; -1 = not read yet)
  private tcasErr = 0;
  private pagesRef: Pages | null = null;
  private landedEv = false; private fsShowAt = 0;                       // v1.34 landing this tick / FLIGHT SUMMARY display time

  get templateID(): string { return 'Do328Fms'; }
  get isInteractive(): boolean { return true; }
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
    const self = this as unknown as HTMLElement;
    const host = (self.querySelector('#InstrumentContent') || self) as HTMLElement;
    const box = document.createElement('div');
    box.style.position = 'absolute'; box.style.left = '0'; box.style.top = '0'; box.style.width = `${CDU_W}px`; box.style.height = `${CDU_H}px`;
    box.style.backgroundColor = '#000'; box.style.overflow = 'hidden';
    host.appendChild(box);
    this.view = new CduRenderer(box);
    this.dim = document.createElement('div');
    const d = this.dim.style; d.position = 'absolute'; d.left = '0'; d.top = '0'; d.width = `${CDU_W}px`; d.height = `${CDU_H}px`;
    d.backgroundColor = '#000'; d.opacity = '1'; d.pointerEvents = 'none';
    box.appendChild(this.dim);
    try { this.init(); } catch (e) { console.error('[DO328 FMS] init failed', e); }
  }

  private init(): void {
    this.loader = new FacilityLoader(FacilityRepository.getRepository(this.bus));
    this.gpwsApts = new GpwsApts(this.loader);
    { const nd = new SimNavData(this.loader);
      this.perfRwys = new PerfRwys(id => nd.airport(id), () => this.nearAirport(num('PLANE LATITUDE', 'degrees'), num('PLANE LONGITUDE', 'degrees')),
        // v0.84: the sim's weather at the airport - its own METAR, else the nearest METAR station's (airports without one)
        async (id, lat, lon) => { const m = (await this.loader.getMetar(id)) || (await this.loader.searchMetar(lat, lon)); return m ? metarToWx(m, Date.now()) : null; }); }
    this.fms = new Fms(this.bus, new SimNavData(this.loader), this.host, 'do328');
    this.guid = new Guidance(this.bus, this.fms.planner, this.host);
    const pages = new Pages({
      sim: SIMDATA, guid: () => this.gout, dateMs: () => Date.UTC(num('E:ZULU YEAR'), num('E:ZULU MONTH OF YEAR') - 1, num('E:ZULU DAY OF MONTH')) + this.host.utcSec() * 1000,
      lastPos: () => this.lastPos(), nearAirport: (lat, lon) => this.nearAirport(lat, lon),
      wx: (id) => this.wxReport(id),
    });
    this.cdu = new Cdu(this.fms, pages); pages.cdu = this.cdu; this.pagesRef = pages;
    // build 3: VNAV / speed command, autotune, custom data base, approach mode
    const vin: VnavIn = {
      alt: () => num('INDICATED ALTITUDE:1', 'feet'), vs: () => num('VERTICAL SPEED', 'feet per minute'), cas: () => num('AIRSPEED INDICATED', 'knots'),
      mach: () => num('AIRSPEED MACH', 'mach'), gs: () => num('GROUND VELOCITY', 'knots'),
      sel: () => num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), selSet: () => num(IN.ALT_SET) > 0.5,
      apVert: () => Math.round(num(IN.FMA_VERT)), simCap: () => num('L:DO328_VNAV_SIMCAP') > 0.5, lnav: () => Math.round(num(IN.FMA_LAT)) === 5, vnavOn: () => num(IN.VNAV_ON) > 0.5,
      flchN: () => num(IN.VNAV_FLCH_N), fmsSrc: () => num(IN.NAVSRC1) > 0.5,
      gearDown: () => num('GEAR HANDLE POSITION', 'bool') > 0.5, flapIdx: () => Math.round(num('FLAPS HANDLE INDEX', 'number')),
      onGround: () => num('SIM ON GROUND', 'bool') > 0.5, ga: () => Math.round(num(IN.FMA_VERT)) === 8,
      idle: () => num(IN.TLA1) < 3 && num(IN.TLA2) < 3,
    };
    this.vnav = new Vnav(this.fms, this.fms.perf, vin); this.fms.vnav = this.vnav;
    this.vnav.onMessage = (m, a) => this.cdu.msg(m, a);
    this.vnav.onClearMessage = (m) => this.cdu.clearMsg(m);
    const th: TuneHost = {
      navMhz: (n) => num(`NAV ACTIVE FREQUENCY:${n}`, 'MHz'), navIdent: (n) => str(`NAV IDENT:${n}`),
      setNav: (n, mhz) => { SimVar.SetSimVarValue(`K:NAV${n}_RADIO_SET_HZ`, 'Hz', Math.round(mhz * 1e6)); },
      setAdf: (n, khz) => { SimVar.SetSimVarValue(n === 1 ? 'K:ADF_ACTIVE_SET' : 'K:ADF2_ACTIVE_SET', 'Frequency BCD32', parseInt(String(Math.round(khz * 1000)), 16)); },   // as the RMU
      setCom: (n, mhz) => { SimVar.SetSimVarValue(n === 1 ? 'K:COM_RADIO_SET_HZ' : 'K:COM2_RADIO_SET_HZ', 'Hz', Math.round(mhz * 1e6)); },
      setXpdr: (code) => { SimVar.SetSimVarValue('K:1:XPNDR_SET', 'Frequency BCD16', parseInt(String(code).padStart(4, '0'), 16)); },
      vorSrc: (n) => num(n === 1 ? IN.NAVSRC1 : IN.NAVSRC2) < 0.5,
      fmsEnabled: () => num(IN.RMU_FMS_DIS) < 0.5,
      setCrs: (n, deg) => { SimVar.SetSimVarValue(`K:VOR${n}_SET`, 'number', deg); },   // v0.70: ILS front course preset
      apLocBusy: () => {                                                  // v1.83: FMA LAT 4 LOC / 7 GA / 8 BC, LOC armed, VERT 6 GS / 8 GA
        const lat = Math.round(num('L:DO328_FMA_LAT')), vert = Math.round(num('L:DO328_FMA_VERT'));
        return lat === 4 || lat === 7 || lat === 8 || Math.round(num('L:DO328_FMA_LAT_ARM')) === 4 || vert === 6 || vert === 8;
      },
    };
    this.tuner = new Tuner(this.fms, th); this.fms.tune = this.tuner;
    this.fms.custom = new Custom();
    this.appr = new ApprMode(this.fms); this.fms.appr = this.appr;
    try {
      this.mapBus = new EventBus(true);                                  // flow-event sync (shared/MapBus.ts)
      this.mapBus.getSubscriber<MapEvents>().on(MAP_XFER as 'do328_map_xfer').handle(x => {
        if (!x || x.n === this.xferN || !this.powered) { return; }
        this.xferN = x.n; if (x.text) { this.cdu.setSp(x.text); }
      });
    } catch (e) { console.error('[DO328 FMS] map bus', e); this.mapBus = null; }
    try {
      this.tcas = new TcasComputer(simTraffic, p => { if (this.mapBus) { this.mapBus.pub(MAP_TCAS as never, p as never, true, false); } });
    } catch (e) { console.error('[DO328 FMS] TCAS', e); this.tcas = null; }
    if (num(LV.BRT) <= 0) { setL(LV.BRT, 80); }                          // first load: 80 % (a 0 left by the pilot also comes back at 80)
    this.ready = true;
  }

  // ------------------------------------------------------------------------------------------------ LAST POS (POS INIT)
  private lastPos(): { lat: number; lon: number } | null {
    try {
      const v = typeof GetStoredData === 'function' ? GetStoredData('DO328_FMS_LASTPOS') : null; if (!v) { return null; }
      const [a, b] = v.split(',').map(parseFloat); return isFinite(a) && isFinite(b) ? { lat: a, lon: b } : null;
    } catch (e) { return null; }
  }
  private storePos(): void {
    try { if (typeof SetStoredData === 'function' && isFinite(this.host.lat)) { SetStoredData('DO328_FMS_LASTPOS', `${this.host.lat.toFixed(5)},${this.host.lon.toFixed(5)}`); } } catch (e) { /* */ }
  }
  /** v1.34 TEXT WX: the sim's own METAR / TAF for a station (no network); a Coherent call that never answers is given up after a few s */
  private async wxReport(id: string): Promise<WxRep | null> {
    const lim = <T>(p: Promise<T>, ms: number): Promise<T | undefined> =>
      Promise.race([p.catch(() => undefined), new Promise<undefined>(r => setTimeout(() => r(undefined), ms))]);
    const m = await lim(this.loader.getMetar(id), 5000);
    const t = await lim(this.loader.getTaf(id), 3000);
    if (!m && !t) { return null; }
    return { ident: id, metar: (m && m.metarString) || '', taf: (t && t.tafString) || '', day: m ? m.day : t ? t.observationTime.day : 0,
      hour: m ? m.hour : 0, min: m ? m.min : 0 };
  }
  private async nearAirport(lat: number, lon: number): Promise<string | null> {
    try {
      const s = await this.loader.startNearestSearchSessionWithIcaoStructs(FacilitySearchType.Airport);
      const r = await s.searchNearest(lat, lon, 3 * 1852, 5);
      let best: string | null = null, bd = 1e9;
      for (const icao of r.added) {
        const f = await this.loader.tryGetFacility(FacilitySearchType.Airport as never, icao as never) as { lat: number; lon: number } | null;
        if (!f) { continue; }
        const d = gcNm(lat, lon, f.lat, f.lon); if (d < bd) { bd = d; best = (icao as { ident: string }).ident; }
      }
      return best;
    } catch (e) { console.warn('[DO328 FMS] nearest', e); return null; }
  }

  // ------------------------------------------------------------------------------------------------ keys (click counters)
  private cnt: Record<string, number> | null = null;
  /** counter changes -> key presses (first call takes the snapshot, so a reload never replays old clicks) */
  private poll(): void {
    const first = this.cnt === null; if (first) { this.cnt = {}; }
    const c = this.cnt as Record<string, number>;
    for (const id of KEY_IDS) {
      const v = num(`L:DO328_CDU_N_${id}`), d = first ? 0 : Math.max(0, Math.min(5, Math.round(v - (c[id] || 0))));
      c[id] = v;
      for (let k = 0; k < d; k++) { if (this.powered) { this.cdu.key(keyName(id)); } }
    }
    const b = num('L:DO328_CDU_K_BRT');
    if (!first && b !== c._brt) { setL(LV.BRT, Math.max(0, Math.min(100, num(LV.BRT) + 5 * Math.round(b - (c._brt || 0))))); }
    c._brt = b;
  }

  // ------------------------------------------------------------------------------------------------ loop
  public Update(): void {
    super.Update();
    const now = Date.now();
    if (now - this.last < 50) { return; }                                // 20 Hz
    this.last = now;
    if (!this.ready) { return; }
    try { this.gpwsApts.update(now, num('PLANE LATITUDE', 'degrees'), num('PLANE LONGITUDE', 'degrees')); } catch (e) { /* EGPWS runway data: best effort */ }
    try { this.perfRwys.update(now); } catch (e) { /* EFB runway data: best effort */ }
    if (this.tcas) { try { this.tcas.update(now); } catch (e) { if (this.tcasErr++ < 5) { console.error('[DO328 TCAS]', e); } } }
    this.poll();
    const on = num(`ELECTRICAL BUS VOLTAGE:${BUS_DC1}`, 'volts') > 18 && num(LV.CB) < 0.5;
    if (on && !this.powered) { this.poweredAt = now; this.onPowerUp(); }
    if (!on && this.powered) { this.storePos(); this.outputs(null); try { Store.setJson(FLTSUM.KEY, this.fms.fltSum.save()); } catch (e) { /* */ } }
    this.powered = on;
    const warm = on && now - this.poweredAt > 1500;                       // power-up blank (ESTIMATED)
    const brt = 0.06 + 0.94 * Math.max(0, Math.min(100, num(LV.BRT))) / 100;   // v0.33c: BRT knob only (no photocell)
    this.dim.style.opacity = warm ? (1 - brt).toFixed(3) : '1';
    if (!on) { return; }
    try { this.tick(now); } catch (e) { console.error('[DO328 FMS] tick', e); }
    if (warm && (this.cdu.isDirty() || now - this.lastDraw > 500)) {      // live values (times, distances) at 2 Hz
      this.lastDraw = now; this.view.draw(this.cdu.render());
    }
  }

  private onPowerUp(): void {
    this.cdu.show(this.cdu.pages.navIdent());
    this.fms.fuelMgt.powerUp(num('SIM ON GROUND', 'bool') > 0.5);         // v0.90: fuel used restarts at a power-up on the ground
    // v0.90i r5 FLIGHT SUMMARY: the saved summary (POM 6-184 'saved following power down of the FMS')
    this.fms.fltSum.load(Store.json<Partial<FltSumData> | null>(FLTSUM.KEY, null), num('SIM ON GROUND', 'bool') > 0.5);
    this.lastSum = 0;
    this.fms.sensors.powerUp(); this.fms.setup.powerUp(); this.fsShowAt = 0;   // v1.34: temporary NOTAMs, deselections, VSPEEDS
  }
  /** v0.90i r5 FLIGHT SUMMARY: take-off / landing times and the air / ground distance; saved at take-off, landing and every 30 s airborne */
  private lastSum = 0;
  private fltSum(now: number): void {
    const h = this.host, fs = this.fms.fltSum;
    const ev = fs.update({ simSec: num('E:SIMULATION TIME', 'seconds'), utcSec: h.utcSec(), air: this.fms.airborne(), onGround: h.onGround(), tas: h.tas(), gs: h.gs() });
    if (ev || (fs.d.phase !== 'GND' && now - this.lastSum > 30000)) { this.lastSum = now; Store.setJson(FLTSUM.KEY, fs.save()); }
    // v1.34: the landing (touchdown confirmed below 40 kt) - FLIGHT SUMMARY OUTPUT CDU: the page 15 s later (POM 6-165)
    this.landedEv = ev && fs.d.phase === 'GND';
    if (this.landedEv && this.fms.setup.fsCdu) { this.fsShowAt = now + 15000; }
  }
  /** v0.90 FUEL MGT: FMS fuel weight, fuel used, COMPARE FUEL QUANTITY.  Engine start complete (POM 5-56): combustion and N2 at or above
   *  50 % (ESTIMATED: PW306B starter cut-out ~50 % N2) */
  private fuel(): void {
    const run = (n: number): boolean => num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5 && num(`TURB ENG N2:${n}`, 'percent') >= 50;
    const r = this.fms.fuelMgt.update({
      simSec: num('E:SIMULATION TIME', 'seconds'), gaugeLb: SIMDATA.fuelLb(),
      ff: [num('ENG FUEL FLOW PPH:1', 'pounds per hour'), num('ENG FUEL FLOW PPH:2', 'pounds per hour')], run: [run(1), run(2)], onGround: this.host.onGround(),
    });
    if (r > 0) { this.cdu.msg(MSG_CMP, true); } else if (r < 0) { this.cdu.clearMsg(MSG_CMP); }
  }

  private tick(now: number): void {
    const h = this.host; h.refresh(now);
    const f = this.fms, p = f.plan, air = f.airborne();
    // landing / takeoff: CLEAR FPL prompt after landing (FMZ: plan kept until cleared or the next origin entry)
    if (air && !this.wasAir) { f.ext.clearFplT = 0; }
    if (!air && this.wasAir && h.gs() < 40) { f.ext.clearFplT = h.utcSec() || 1; }
    if (!air && h.gs() >= 40) { /* take-off roll: keep wasAir false */ } else { this.wasAir = air; }
    // guidance: the LNAV computer sequences legs; on the ground below 30 kt it is held (no sequencing at the gate)
    let g: GuidanceOut | null = null;
    if (f.lnavRestore) { if (this.guid.restore(f.lnavRestore) || p.activeLateralLeg !== f.lnavRestore.legIdx) { f.lnavRestore = null; } }   // v0.70
    if (f.posInit && p.length > 1 && (air || h.gs() > 30)) { g = this.guid.update(now); f.lnavDist = lnavDistOf(g, f.gcToActive()); }   // v0.85c
    if (g) { f.lnavTrack = { legIdx: g.legIdx, vecIdx: g.vecIdx, mode: g.transMode }; }
    else { f.lnavDist = null; }
    this.gout = g;
    if (p.activeLateralLeg !== this.act) {
      if (this.act >= 0) {
        f.onActiveLegChanged(this.act, p.activeLateralLeg); this.cdu.touch();
        if (p.activeLateralLeg === this.act + 1) { this.vnav.noteSequenced(this.act, now); }
        if (f.holdExiting >= 0 && p.activeLateralLeg !== f.holdExiting) { f.holdExiting = -1; }
      }
      this.act = p.activeLateralLeg;
      f.offsetCheck();
    }
    // LN-8: a FLY HDG SEL / TO INTERCEPT leg is active - the inbound course leg is made active and LNAV drops to heading select.
    // v1.89: every update (a delete can put the heading leg into the active slot without an index change - Fms.hdgSelHandover)
    if (f.hdgSelHandover(air)) { this.act = p.activeLateralLeg; setL(LV.HDGSEL_N, ++this.hdgSelN); }
    // build 3: VNAV, autotune, approach mode, lateral limits / offset
    f.ext.selAlt = num(IN.ALT_SET) > 0.5 ? num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet') : undefined;
    f.ext.kg = num('L:DO328_UNITS_KG') > 0.5;                              // v0.59: aircraft weight units (EFB operator option)
    f.ext.fuelLb = SIMDATA.fuelLb(); f.ext.ffLbh = SIMDATA.ffLbh(); this.fuel(); this.fltSum(now); f.ext.lnav = Math.round(num(IN.FMA_LAT)) === 5; f.ext.xtk = g ? g.xtk : 0;
    f.lnavSuspended = !!g && g.suspended;
    this.appr.update(now, num(IN.NAVSRC1) > 0.5);
    this.guid.maxBank = this.appr.maxBank; this.guid.offsetNm = f.offsetNm();
    this.vnav.update(now);
    this.tuner.update(now);
    // v1.34: position sensors (after the approach mode: DGRAD uses its approach phase), VSPEED cancel, FLIGHT SUMMARY after landing
    for (const m of f.sensors.update(f, { now, rx: SIMDATA.rx!, fmsSrc: num(IN.NAVSRC1) > 0.5, failed: SIMDATA.failed!() })) { this.cdu.msg(m.text, m.alert); }
    f.setup.vspdUpdate({ air, aglFt: SIMDATA.aglFt!(), ias: h.ias(), landed: this.landedEv });
    if (this.fsShowAt && now >= this.fsShowAt) { this.fsShowAt = 0; if (this.pagesRef) { this.cdu.show(this.pagesRef.fltSum()); } }
    this.inputs3();
    if (air && g && f.holdResize(g.legIdx, g.vecIdx, g.transMode, now)) { this.lastCalc = now; }   // v0.70: the hold resized to its speed
    if (g) { f.holdExitTick(g.legIdx, g.vecIdx, g.transMode); }                // v0.71b: EXIT in a lat/lon hold, released on the inbound leg
    if (now - this.lastCalc > (air ? 3000 : 10000) && !(air && f.lnavTurning(!!g && g.suspended))) { this.lastCalc = now; void p.calculate(Math.max(0, p.activeLateralLeg - 1)); }   // v0.71b: not in a turn
    if (!air && h.gs() < 1 && now - this.lastStore > 30000) { this.lastStore = now; this.storePos(); }
    this.outputs(g);
    if (now - this.lastMap > 1000) { this.lastMap = now; this.publishMap(now); this.pollXfer(); this.pollEfb(); }
  }

  private outputs(g: GuidanceOut | null): void {
    const f = this.fms, c = this.cdu, on = !!g;
    const rows = on ? f.rows() : [], to = rows.find(r => r.isTo);
    const valid = on && g!.valid && !!to;
    const pos = this.host.pos();
    let brg = 0, dist = 0;
    if (to && valid) {
      const leg = f.plan.tryGetLeg(to.index), cl = leg && leg.calculated;
      dist = f.distToActive() || 0;
      if (cl && cl.endLat !== undefined && cl.endLon !== undefined) {
        const y = Math.sin((cl.endLon - pos.lon) * Math.PI / 180) * Math.cos(cl.endLat * Math.PI / 180);
        const x = Math.cos(pos.lat * Math.PI / 180) * Math.sin(cl.endLat * Math.PI / 180) - Math.sin(pos.lat * Math.PI / 180) * Math.cos(cl.endLat * Math.PI / 180) * Math.cos((cl.endLon - pos.lon) * Math.PI / 180);
        brg = f.trueToMag(norm360(Math.atan2(y, x) * 180 / Math.PI));
      }
    }
    const aprch = on && this.appr.state === 'APPR';
    const fsd = Math.round(this.appr.fsd * 100) / 100;
    f.perf.simTail = cleanTail(str('ATC ID'));                                     // v1.54: default TAIL # = the sim's ATC ID
    const vals: [string, number][] = [
      // v1.89: the TAIL # in two L:vars under the sim's 2^32 write limit (Format.packTail2); the old single L:var is no longer written
      ...((): [string, number][] => { const t = this.powered ? packTail2(f.perf.tailId()) : [0, 0]; return [[LV.TAIL_A, t[0]], [LV.TAIL_B, t[1]]]; })(),
      [LV.VALID, valid ? 1 : 0], [LV.BANK, valid ? Math.round(g!.bank * 100) / 100 : 0], [LV.XTK, valid ? Math.round(g!.xtk * 1000) / 1000 : 0],
      [LV.DTK, valid ? Math.round(f.trueToMag(g!.dtkTrue) * 10) / 10 : 0], [LV.FSD, fsd],
      [LV.TO_ID, to ? packIdent(to.ident) : 0], [LV.TO_DIST, Math.round(dist * 10) / 10], [LV.TO_BRG, Math.round(brg)],
      [LV.TO_ETE, valid && this.host.gs() > 30 ? Math.round(dist / this.host.gs() * 600) / 10 : 0], [LV.HDG_LEG, valid && g!.isHeading ? 1 : 0],
      [LV.DIR_LEG, valid && (() => { const l = f.plan.tryGetLeg(f.plan.activeLateralLeg); return !!l && BitFlags.isAll(l.flags, LegDefinitionFlags.DirectTo); })() ? 1 : 0],
      [LV.A_DSPLY, this.powered && f.airborne() && !!c.page.dsply && c.page.dsply(c) ? 1 : 0], [LV.A_MSG, this.powered && c.msgs.length ? 1 : 0],
      [LV.A_APRCH, aprch ? 1 : 0], [LV.A_DR, this.powered && f.sensors.dr ? 1 : 0], [LV.A_DGRAD, this.powered && f.sensors.dgrad ? 1 : 0],
      [LV.A_OFFSET, this.powered && f.offset ? 1 : 0],
      ...this.vnavOut(), [LV.ROLL_RATE, this.appr.rollRate], [LV.MAX_BANK, this.appr.maxBank],
      ['L:DO328_NAV_FMS_MAG_1', this.powered && this.tuner.magenta(1) ? 1 : 0], ['L:DO328_NAV_FMS_MAG_2', this.powered && this.tuner.magenta(2) ? 1 : 0],
      ['L:DO328_NAV_AUTO_1', this.powered && 'AV'.indexOf(this.tuner.mode(1)) >= 0 ? 1 : 0], ['L:DO328_NAV_AUTO_2', this.powered && 'AV'.indexOf(this.tuner.mode(2)) >= 0 ? 1 : 0],
      // v0.71 recorder (FtRecorder): active leg, LNAV vector / transition, VNAV speed phase and flags (1 in a path segment, 2 in a hold,
      // 4 speed descent, 8 hold exit pending, 16 sequencing suspended)
      ['L:DO328_FMS_DBG_LEG', f.plan.activeLateralLeg], ['L:DO328_FMS_DBG_VEC', g ? g.vecIdx + 100 * g.transMode : -1],
      ['L:DO328_FMS_DBG_PHASE', this.vnav ? ['DEP', 'CLB', 'CRZ', 'DES', 'APP', 'GA'].indexOf(this.vnav.phase) : -1],
      ['L:DO328_FMS_DBG_VNF', (this.vnav && this.vnav.inSeg ? 1 : 0) + (f.inHold() ? 2 : 0) + (this.vnav && this.vnav.spdDescent ? 4 : 0) +
        (f.holdExiting >= 0 || f.exitingHoldDir() ? 8 : 0) + (g && g.suspended ? 16 : 0)],
    ];
    const key = vals.map(v => v[1]).join('|');
    if (key === this.outKey) { return; }
    this.outKey = key;
    for (const [n, v] of vals) { setL(n, v); }
  }
  /** VNAV outputs (spec_H 7.3) */
  private vnavOut(): [string, number][] {
    const v = this.vnav, on = this.powered && !!v, now = Date.now();
    if (!on) { return [[LV.VN_AVAIL, 0], [LV.VN_MODE, 0], [LV.VN_ARM, 0], [LV.VN_VDEV_ON, 0], [LV.VN_VTA, 0]]; }
    return [
      [LV.VN_AVAIL, v.available() ? 1 : 0], [LV.VN_MODE, v.mode], [LV.VN_ARM, v.arm], [LV.VN_TGT, Math.round(v.tgt)], [LV.VN_VS, Math.round(v.vsCmd)],
      [LV.VN_SPD, this.fms.perf.ok() ? v.spd : 0], [LV.VN_VDEV, Math.round(v.vdev)], [LV.VN_VDEV_ON, v.vdevShown() ? 1 : 0], [LV.VN_VTA, v.vta(now) ? 1 : 0],
    ];
  }
  /** FGC / RMU events for the FMS: VNAV pressed without PERF, go-around (missed approach while the prompt shows, spec_G AP-8) */
  private inputs3(): void {
    const c = this.cnt3, ev = (k: string): boolean => { const v = num(k), was = c[k]; c[k] = v; return was !== undefined && v !== was; };
    if (ev(IN.VNAV_UNAVAIL_N)) { this.cdu.msg('PERF-VNAV UNAVAILABLE', true); }
    if (ev(IN.GA_N) && this.fms.missedApprAvailable()) { this.fms.activateMissed(); }
    if (ev(IN.DIR_RE_N)) { this.fms.reanchorDirect(); }                  // v0.71
    void VM; void FMA_VN;
  }
  /** MFD map display model: rebuilt every second, published when it changed or every 10 s (late MFDs, lost events) */
  private publishMap(now: number): void {
    if (!this.mapBus) { return; }
    const d = buildDispPlan(this.fms, 0), key = JSON.stringify(d);
    if (key === this.mapKey && now - this.lastMapPub < 10000) { return; }
    this.mapKey = key; this.lastMapPub = now; d.seq = ++this.mapSeq;
    this.mapBus.pub(MAP_FPL as 'do328_map_fpl', d, true, true);
    storeSet(STORE_FPL, JSON.stringify(d));
  }
  /** XFER from the MFD through the data store (fallback transport, see shared/MapBus.ts) */
  private pollXfer(): void {
    const v = storeGet(STORE_XFER), k = v.indexOf('|'); if (k < 0) { return; }
    const n = parseFloat(v.substring(0, k)); if (!isFinite(n) || n === this.xferN) { return; }
    const first = this.xferN === -1; this.xferN = n;
    if (!first && this.powered) { const t = v.substring(k + 1); if (t) { this.cdu.setSp(t); } }
  }
  /** v0.45 EFB: SimBrief route (arrives as a datalink uplink: FLIGHT PLAN RECEIVED -> DATALINK FPL REVIEW -> ACTIVATE) and the W&B
   *  PERF INIT data (BOW, pax / pax weight, cargo).  What was stored before this flight loaded is ignored; an unpowered FMS gets it
   *  when it comes up. */
  private pollEfb(): void {
    const rd = (key: string): { n: number; body: string } | null => {
      const v = storeGet(key), k = v.indexOf('|'); if (k < 0) { return null; }
      const n = parseFloat(v.substring(0, k)); return isFinite(n) ? { n, body: v.substring(k + 1) } : null;
    };
    const up = rd('DO328_EFB_UPLINK'), pf = rd('DO328_EFB_PERF');
    if (this.efbUpN === -1) { this.efbUpN = up ? up.n : 0; this.efbPerfN = pf ? pf.n : 0; return; }
    if (!this.powered) { return; }
    if (up && up.n !== this.efbUpN) {
      this.efbUpN = up.n;
      try {
        const u = JSON.parse(up.body) as Uplink; const s = dl(this.cdu);
        s.up = u; s.state = 'received'; this.cdu.msg('FLIGHT PLAN RECEIVED'); this.cdu.touch();
      } catch (e) { console.warn('[DO328 FMS] EFB uplink', e); }
    }
    if (pf && pf.n !== this.efbPerfN) {
      this.efbPerfN = pf.n;
      try {
        const d = JSON.parse(pf.body) as { bow: number; pax: number; paxWt: number; cargo: number }; const p = this.fms.perf;
        p.bow = Math.round(d.bow); p.pax = Math.max(0, Math.min(99, Math.round(d.pax))); p.paxWt = Math.round(d.paxWt) || p.paxWt; p.cargo = Math.round(d.cargo);
        for (const k of ['bow', 'pax', 'cargo']) { p.entered.add(k); }
        p.changed(); this.cdu.msg('PERF INIT UPLINK'); this.cdu.touch();
      } catch (e) { console.warn('[DO328 FMS] EFB perf', e); }
    }
  }
  /** within nm of the origin (segment ORIGIN) or the destination */
  private nearEnd(seg: number, nm: number): boolean {
    const f = this.fms, a = seg === SEG.ORIGIN ? f.origin : f.dest, p = this.host.pos();
    return !!a && isFinite(p.lat) && gcNm(p.lat, p.lon, a.lat, a.lon) < nm;
  }
}

registerInstrument('do328-fms', Do328Fms as unknown as CustomElementConstructor);
export {};
