// DO328JET FMS - page factory: one object implements every 'links' interface the pages use, so each page reaches the others without
// importing them (no import cycles).  Functions not built open a StubPage (NOT AVAILABLE IN THIS DO328JET BUILD) with a return
// prompt to the page they came from.
// Build 3 (2026-10-09): PERF INIT / PERF MODE / DEP-APP SPD, PATTERNS / HOLDING PATTERN / PROCEDURE TURN / INTERCEPT, FLIGHT PLAN LIST /
// stored plans / FLT PLAN SELECT / PILOT WPT LIST / PILOT WAYPOINT, RADIO TUNING / NAV 1 / NAV 2.  Still stubs: POS SENSORS, CONVERSION,
// MAINTENANCE, CROSS PTS, DATA LOAD, FLIGHT SUMMARY, and the FULL PERF pages (PERF DATA, CLIMB / CRUISE / DESCENT, TAKEOFF, LANDING,
// WHAT-IF, THRUST MGT).  v0.90: FUEL MGT 1/2, 2/2.  v0.90i r5 (2026-10-21): CONVERSION 1/4..4/4, FLIGHT SUMMARY, CROSSING POINTS (PPOS
// DIRECT / CROSS LAT/LON / CROSS RADIAL / POINT ABEAM), TAKEOFF 1/2, 2/2 and LANDING 1/2, 2/2.  v1.34 (2026-10-26): POS SENSORS (+ FMS
// UPDATE, GPS STATUS, PREDICTIVE RAIM, VOR/DME, NOTAM), MAINTENANCE (+ OPERATING MODE, SENSOR HISTORY, RETURN TO SERVICE, FMS SETUP,
// RADIO / FLIGHT CONFIG, VSPEED LABELS, ENGINEER DATA), TAKEOFF / LANDING 3/3 (VSPEEDS), DATALINK WINDS / WINDS ALOFT, TEXT WX.
import { Cdu, Page, PageFactory } from './Cdu';
import { GuidanceOut } from '../core/Guidance';
import { StubPage } from './pages/Common';
import { ActiveFplPage, FplLinks } from './pages/Fpl';
import { IndexLinks, NavIndexPage, PerfIndexPage } from './pages/Index';
import { InitLinks, NavIdentPage, PosInitPage } from './pages/Init';
import { ProgLinks, ProgressPage, SimData } from './pages/Prog';
import { ArrivalPage, DepRunwaysPage, ProcLinks } from './pages/Proc';
import { DatalinkIndexPage, DlLinks } from './pages/Datalink';
import { PerfInitPage, PerfLinks } from './pages/Perf';
import { FuelLinks, FuelMgtPage } from './pages/Fuel';
import { HoldPage, InterceptPage, PatLinks, PatternsPage, ProcTurnPage } from './pages/Patterns';
import { FplListPage, FplSelectPage, PilotWptListPage, PilotWptPage, StoredLinks, StoredPlanPage } from './pages/Stored';
import { NavListPage, RadioLinks, RadioTuningPage } from './pages/Radio';
import { ConvState, ConversionPage } from './pages/Conv';
import { FltSumLinks, FltSumPage } from './pages/FltSum';
import { CrossIndexPage, CrossLinks } from './pages/Cross';
import { ToLdgEnt, ToLdgLinks, ToLdgPage } from './pages/ToLdg';
import { PosLinks, PosSensorsPage } from './pages/PosSens';
import { MaintLinks, MaintPage } from './pages/Maint';
import { DatalinkWindsPage, DlWxLinks, OfpSrc, TextWxPage, WxSrc } from './pages/DlWx';
import { fetchOfp } from '../../shared/Ofp';
import { PerfPlanLinks, PerfPlanPage, WindTempPage } from './pages/PerfPlan';
import { WindTemp } from '../core/PerfPlan';

export interface PagesEnv {
  sim: SimData;
  guid(): GuidanceOut | null;
  dateMs(): number;
  lastPos(): { lat: number; lon: number } | null;
  /** nearest airport ident within 3 NM (POS INIT: becomes the origin) */
  nearAirport(lat: number, lon: number): Promise<string | null>;
  /** v1.34 TEXT WX: the sim's METAR / TAF for a station (none: no reports) */
  wx?: WxSrc;
  /** v1.34 DATALINK WINDS: the OFP request (default: the SimBrief fetch DATALINK FLT PLAN uses) */
  ofp?: OfpSrc;
}

export class Pages implements PageFactory, FplLinks, IndexLinks, InitLinks, ProgLinks, ProcLinks, DlLinks, PerfLinks, PatLinks, StoredLinks, RadioLinks, FuelLinks,
  FltSumLinks, CrossLinks, ToLdgLinks, PosLinks, MaintLinks, DlWxLinks, PerfPlanLinks {
  public cdu: Cdu | null = null;
  constructor(private readonly env: PagesEnv) { }
  private stub(title: string, back: () => Page, label = 'RETURN'): Page { return new StubPage(title, back, label); }
  private cur(): Page { const c = this.cdu; return c ? c.page : this.navIndex(); }
  private backTo(): () => Page { const p = this.cur(); return () => p; }

  // ---- function keys / main pages
  public navIndex(pg = 0): Page { return new NavIndexPage(this, pg); }
  public perfIndex(): Page { return new PerfIndexPage(this); }
  public activeFpl(page = 1): Page { return new ActiveFplPage(page, this); }
  public progress(): Page { return new ProgressPage(this.env.sim, this, 0, () => this.env.guid()); }
  public navIdent(): Page { return new NavIdentPage(this, () => this.env.dateMs()); }
  public ident(): Page { return this.navIdent(); }
  public posInit(): Page {
    const p = new PosInitPage(this, () => this.env.lastPos());
    p.near = (lat, lon) => this.env.nearAirport(lat, lon);
    return p;
  }
  public departure(): Page { return new DepRunwaysPage(this); }
  public arrival(): Page { return new ArrivalPage(this); }
  public datalink(): Page { return new DatalinkIndexPage(this); }
  // ---- build 3
  public perfInit(): Page { return new PerfInitPage(this, 1); }
  public patterns(back: Page | null = null): Page { return new PatternsPage(this, back); }
  public intercept(toIdx: number): Page { return new InterceptPage(this, toIdx); }
  public hold(fixIdx: number, ppos: boolean): Page { return new HoldPage(this, fixIdx, ppos, this.cur()); }
  public procTurn(): Page { const c = this.cdu; return new ProcTurnPage(this, c ? c.fms.ptIndex() : -1, this.cur()); }
  public storedPlan(name: string): Page { return new StoredPlanPage(name, this); }
  public fplList(): Page { return new FplListPage(this); }
  public fplSel(): Page { return new FplSelectPage(this); }
  public wptList(): Page { return new PilotWptListPage(this); }
  public pilotWpt(id: string, back: Page | null, done?: (w: { ident: string; lat: number; lon: number }) => void | Promise<void>): Page { return new PilotWptPage(id, back, this, done); }
  public tune(): Page { return new RadioTuningPage(this.env.sim, this); }
  public navList(n: 1 | 2, back: Page): Page { return new NavListPage(n, back, this); }
  // ---- v0.90 missing pages (2026-10-20)
  public fuelMgt(): Page { return new FuelMgtPage(this, 1); }
  // ---- v0.90i r5 (2026-10-21): entries kept while the FMS runs
  private readonly conv = new ConvState();
  private readonly toEnt = new ToLdgEnt();
  private readonly ldgEnt = new ToLdgEnt();
  public conversion(): Page { return new ConversionPage(this.conv, 1); }
  public crossPts(): Page { return new CrossIndexPage(this.env.sim, this); }
  public fltSum(): Page { return new FltSumPage(this); }
  public progress3(): Page { return new ProgressPage(this.env.sim, this, 2, () => this.env.guid()); }
  public takeoff(): Page { return new ToLdgPage('TO', this.toEnt, this.env.sim, this, 1); }
  // ---- v1.94 (2026-11-18): PERF PLAN + WIND/TEMP; the waypoint wind / temperature entries are kept while the FMS runs
  public readonly windTempEnt = new WindTemp();
  public perfPlan(pg = 1): Page { return new PerfPlanPage(this, this.windTempEnt, this.env.sim, pg); }
  public windTemp(k: number, back: Page): Page { return new WindTempPage(this, this.windTempEnt, this.env.sim, k, back); }
  public landing(): Page { return new ToLdgPage('LDG', this.ldgEnt, this.env.sim, this, 1); }

  // ---- v1.34 (2026-10-26)
  public posSensors(): Page { return new PosSensorsPage(this); }
  public posEnv(): { sim: SimData; dateMs(): number } { return { sim: this.env.sim, dateMs: () => this.env.dateMs() }; }
  public maintenance(): Page { return new MaintPage(this, 1); }
  public dateMs(): number { return this.env.dateMs(); }
  public dlWinds(): Page { return new DatalinkWindsPage(this, this.env.ofp || fetchOfp); }
  public textWx(): Page { return new TextWxPage(this, this.env.wx || null); }

  // ---- not built
  public dataLoad(): Page { return this.stub('DATA LOAD', () => this.navIndex(1), 'NAV INDEX'); }
}
