/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - state shared by the apps (and by both iPads through the sim's DataStorage): settings, the loaded OFP, the W&B load.
// Each write carries a counter so the other iPad picks it up on its next poll.
import { OfpJson, OfpSummary, Uplink, ofpText, parseOfp, summarize } from '../shared/Ofp';
import { Layout, Load, LB_KG, defaultLoad, isLayout, layoutCode, layoutOf, withLayout } from '../shared/Wb';
import { CAB } from '../shared/LVars';
import { grp, sget, sgetJson, sset } from './ui';
import { UNITS_KG } from '../shared/Units';

export const K = {
  SB_ID: 'DO328_SIMBRIEF_ID', UNITS: 'DO328_EFB_UNITS', STDW: 'DO328_EFB_STDW', OFP: 'DO328_OFP', OFP_TEXT: 'DO328_OFP_TEXT', WB: 'DO328_WB',
  UPLINK: 'DO328_EFB_UPLINK', PERF: 'DO328_EFB_PERF',
  QRH_BANNER: 'DO328_EFB_QRH_BANNER', QRH_AUTO: 'DO328_EFB_QRH_AUTO',     // v0.46 QRH: alert banners (default on), open automatically (off)
};
export interface StdW { pax: number; bag: number; crew: number }
export interface OfpState { sum: OfpSummary; up: Uplink; at: number }

class EfbState {
  public units: 'lb' | 'kg' = 'lb';
  public stdw: StdW = { pax: 190, bag: 30, crew: 190 };
  public ofp: OfpState | null = null;
  public ofpTxt = '';
  public load: Load = defaultLoad();
  private nOfp = -1; private nWb = -1;
  private t0 = 0;                        // v1.17: init time (the systems restore the layout L:var in the first frames)
  private listeners: (() => void)[] = [];

  public init(): void {
    this.t0 = Date.now();
    this.units = sget(K.UNITS) === 'kg' ? 'kg' : 'lb';
    this.stdw = { ...this.stdw, ...sgetJson<Partial<StdW>>(K.STDW, {}) };
    this.load.paxWt = this.stdw.pax; this.load.bagWt = this.stdw.bag;
    this.load.crew = { ca: this.stdw.crew, fo: this.stdw.crew, fa: this.stdw.crew, obs: 0 };
    this.poll(true);
  }
  public on(fn: () => void): void { this.listeners.push(fn); }
  private emit(): void { for (const f of this.listeners) { try { f(); } catch (e) { /* keep */ } } }

  // ---- settings
  public simbriefId(): string { return sget(K.SB_ID); }
  public setSimbriefId(v: string): void { sset(K.SB_ID, v); this.emit(); }
  /** v0.59: the aircraft's weight units (operator option): displays, FMS, refuel panel and the FUEL placard follow L:DO328_UNITS_KG */
  public setUnits(u: 'lb' | 'kg'): void {
    this.units = u; sset(K.UNITS, u);
    try { SimVar.SetSimVarValue(UNITS_KG, 'number', u === 'kg' ? 1 : 0); } catch (e) { /* outside the sim (preview) */ }
    this.emit();
  }
  public setStdw(p: Partial<StdW>): void {
    this.stdw = { ...this.stdw, ...p }; sset(K.STDW, JSON.stringify(this.stdw));
    if (p.pax !== undefined) { this.load.paxWt = p.pax; } if (p.bag !== undefined) { this.load.bagWt = p.bag; }
    if (p.crew !== undefined) { this.load.crew.ca = this.load.crew.fo = this.load.crew.fa = p.crew; }
    this.saveLoad();
  }
  /** weight in the display units */
  public w(lb: number, unit = true): string { const v = this.units === 'kg' ? lb * LB_KG : lb; return grp(v) + (unit ? ' ' + this.units : ''); }
  public toLb(v: number): number { return this.units === 'kg' ? v / LB_KG : v; }

  // ---- OFP
  public setOfp(j: OfpJson): void {
    const st: OfpState = { sum: summarize(j), up: parseOfp(j), at: Date.now() };
    this.ofp = st; this.ofpTxt = ofpText(j).substring(0, 30000);
    this.nOfp = Date.now(); sset(K.OFP, JSON.stringify({ n: this.nOfp, ...st })); sset(K.OFP_TEXT, this.ofpTxt);
    this.emit();
  }
  // ---- W&B load
  public saveLoad(): void { this.nWb = Date.now(); sset(K.WB, JSON.stringify({ n: this.nWb, load: this.load })); this.emit(); }
  // ---- v1.17 cabin layout: the L:var is the aircraft's (CabinLogic restores it from DataStorage at start); the load follows it
  public layout(): Layout {
    let c = -1; try { c = SimVar.GetSimVarValue(CAB.LAYOUT, 'number'); } catch (e) { /* preview */ }
    if (c >= 0) { return layoutOf(c); }
    const s = parseInt(sget(CAB.LAYOUT_KEY), 10); return isFinite(s) ? layoutOf(s) : (this.load.layout || 31);
  }
  public setLayout(lay: Layout): void {
    sset(CAB.LAYOUT_KEY, String(layoutCode(lay)));
    try { SimVar.SetSimVarValue(CAB.LAYOUT, 'number', layoutCode(lay)); } catch (e) { /* preview */ }
    if ((this.load.layout || 31) !== lay) { this.load = withLayout(this.load, lay); }
    this.saveLoad();
  }

  /** pick up the other iPad's writes */
  public poll(first = false): void {
    // cheap check first: the counter is the first key of each record (no JSON parse at 5 Hz unless it changed)
    const no = /^\{"n":(\d+)/.exec(sget(K.OFP)), nw = /^\{"n":(\d+)/.exec(sget(K.WB));
    if (no && +no[1] !== this.nOfp) {
      const o = sgetJson<{ n?: number } & Partial<OfpState>>(K.OFP, {});
      if (o.n && o.sum && o.up) { this.nOfp = o.n; this.ofp = { sum: o.sum, up: o.up, at: o.at || 0 }; this.ofpTxt = sget(K.OFP_TEXT); if (!first) { this.emit(); } }
    }
    if (nw && +nw[1] !== this.nWb) {
      const w = sgetJson<{ n?: number; load?: Load }>(K.WB, {});
      if (w.n && w.load && Array.isArray(w.load.seats)) {
        this.nWb = w.n; const lay = isLayout(w.load.layout) ? w.load.layout : 31;
        this.load = { ...defaultLoad(lay), ...w.load, layout: lay }; if (!first) { this.emit(); }
      }
    }
    // v1.17: the aircraft's layout changed (other iPad, or restored at start) - the load follows in memory; the writer saves it
    const lay = this.layout();
    if (Date.now() - this.t0 > 5000 && (this.load.layout || 31) !== lay) { this.load = withLayout(this.load, lay); if (!first) { this.emit(); } }
    let kgL = -1; try { kgL = SimVar.GetSimVarValue(UNITS_KG, 'number'); } catch (e) { /* preview */ }
    const u = kgL >= 0 ? (kgL > 0.5 ? 'kg' : 'lb') : (sget(K.UNITS) === 'kg' ? 'kg' : 'lb');   // v0.60: the L:var (v0.59: the store)
    if (u !== this.units) { this.units = u; if (!first) { this.emit(); } }
    if (first) { this.emit(); }
  }
}
export const STATE = new EfbState();
