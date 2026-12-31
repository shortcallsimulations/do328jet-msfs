/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - PFD 1 / PFD 2 (DU 1 / DU 5), PFD pass 2026-10-07.  The page itself is PfdPage.ts; this shell gives it the DU-870 power /
// dimming / bezel handling of DuBase.  ?Index=1 / 2 (panel.cfg).  Power: PFD 1 = ESS BUS, PFD 2 = DC BUS 2 (sys/elec_model.py);
// dimmer = overhead EFIS 1 / 2 OUTER knob (the inner one is the MFD).  Bezel keys: no PFD menus modelled yet (keys do nothing).
import { BUS } from '../shared/ElecTopology';
import { OHX } from '../shared/OhGen';
import { DuBase } from './DuBase';
import { MenuItem } from './DuKit';
import { PfdPage } from './PfdPage';

class Do328Pfd extends DuBase {
  private idx = 1;
  private idxKnown = false;
  private pfd: PfdPage | null = null;
  private host!: SVGGElement;
  get templateID(): string { return 'Do328Pfd'; }
  protected duId(): string { return this.idx === 2 ? 'PFD2' : 'PFD1'; }
  protected busIndex(): number { return this.idx === 2 ? BUS.DC_BUS_2 : BUS.ESS_BUS; }
  protected cbId(): string { return this.idx === 2 ? 'A27' : 'A11'; }        // v0.28: CB PFD 2 / PFD 1 (overhead)
  protected dimVar(): string { return this.idx === 2 ? OHX.DIM_EFIS2 : OHX.DIM_EFIS1; }
  protected build(page: SVGGElement): void { this.host = page; this.frameMs = 33; }
  /** panel.cfg ?Index=1 / 2, read on the first tick (the Url attribute is not set yet in connectedCallback) */
  protected preUpdate(): void {
    if (this.idxKnown) { return; }
    let idx = 1;
    try { idx = this.instrumentIndex; } catch (e) { /* default 1 */ }
    const m = /[?&]Index=(\d+)/i.exec((this as unknown as HTMLElement).getAttribute('Url') || '');
    if (m) { idx = parseInt(m[1], 10); }
    this.idx = idx === 2 ? 2 : 1; this.idxKnown = true;
  }
  protected refresh(now: number): void {
    if (!this.pfd) { this.pfd = new PfdPage(this.host, this.idx, this.underlay); }
    this.pfd.update(now, this.flash);
  }
  protected knobNormal(_d: number): void { }
  protected selected(_it: MenuItem): boolean { return false; }
  protected onSelect(_it: MenuItem): void { }
}

registerInstrument('do328-pfd', Do328Pfd as unknown as CustomElementConstructor);
