/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - EICAS display (centre DU-870, DU 3).  EICAS pass, 2026-10-07.
// Primary EICAS page (EicasPage.ts) + the EICAS bezel menu (TMJ 31 Fig. 50, sys/ref/eicas_main.md 4): MAIN (REF DATA / COPY / AHRS,
// knob MSG = CAS scrolling), REF DATA -> T/O SPD / T/O PWR / CRUISE / LANDG with knob-set values (L:DO328_REF_*, for the PFD speed
// bugs and the N1 target later), COPY, AHRS 1 / 2 NORM-DG and DG SET.  Power: ESS BUS (sys/elec_model.py circuit EICAS).
import { BUS } from '../shared/ElecTopology';
import { OHX } from '../shared/OhGen';
import { DuBase } from './DuBase';
import { MENU_STYLE_MFD, MenuDef, MenuItem, MenuView } from './DuKit';
import { EicasMain } from './EicasPage';

const v = (label: string, key: string, lo = 80, hi = 250): MenuItem => ({ label: [label], kind: 'val', lv: `L:DO328_REF_${key}`, step: 1, min: lo, max: hi });
const n1 = (key: string): MenuItem => ({ label: [''], kind: 'val', lv: `L:DO328_REF_N1T_${key}`, step: 0.1, min: 50, max: 105,
  fmt: x => (x ? `L/R ${x.toFixed(1)}` : '---') });
const flaps = (key: string, opts: number[]): MenuItem => ({ label: ['FLAPS'], kind: 'tog', lv: `L:DO328_REF_${key}`, opts, fmt: x => String(x || opts[0]) });
const sub = (label: string[], target: string): MenuItem => ({ label, kind: 'sub', target });
const tog = (key: string): MenuItem => ({ label: ['NORM', 'DG'], kind: 'tog', lv: `L:DO328_${key}`, opts: [0, 1], fmt: x => (x ? 'DG' : 'NORM') });

class Do328Eicas extends DuBase {
  private main!: EicasMain;
  get templateID(): string { return 'Do328Eicas'; }
  protected duId(): string { return 'EICAS'; }
  protected busIndex(): number { return BUS.ESS_BUS; }
  protected cbId(): string { return 'A13'; }                                  // v0.28: CB EICAS (overhead A13)
  protected dimVar(): string { return OHX.DIM_EICAS; }

  protected build(page: SVGGElement): void {
    this.main = new EicasMain(page);
    this.menuView = new MenuView(page, 0.8943, 0.9145, 0.9495, '#3BBBEF', 0.0378, 0.9412, MENU_STYLE_MFD);   // v1.44: the MFD menu style
    const M: Record<string, MenuDef> = {
      MAIN: { title: 'MAIN', knob: 'MSG', items: [null, sub(['REF', 'DATA'], 'REF'), sub(['COPY'], 'COPY'), sub(['AHRS'], 'AHRS'), null] },
      REF: { title: 'REF DATA', knob: 'MSG', parent: 'MAIN', items: [sub(['T/O', 'SPD'], 'TOSPD'), sub(['T/O', 'PWR'], 'TOPWR'), null, sub(['CRUISE'], 'CRZ'), sub(['LANDG'], 'LDG')] },
      TOSPD: { title: 'T/O SPD', knob: 'MSG', parent: 'REF', items: [flaps('TO_FLAPS', [12, 20]), v('V1', 'V1'), v('VR', 'VR'), v('V2', 'V2'), v('VSEC', 'VSEC')] },
      TOPWR: { title: 'T/O PWR     PWR-N1-MAN', knob: 'MSG', parent: 'REF', items: [null, null, null, n1('TO'), null] },
      CRZ: { title: 'CRUISE     PWR-N1-MAN', knob: 'MSG', parent: 'REF', items: [v('VSTD', 'VSTD', 100, 300), v('VLRNG', 'VLRNG', 100, 300), v('VMRNG', 'VMRNG', 100, 300), n1('CRZ'), null] },
      LDG: { title: 'LANDG     PWR-N1-MAN', knob: 'MSG', parent: 'REF', items: [flaps('LDG_FLAPS', [20, 32]), v('VFLO', 'VFLO'), v('APP', 'VAPP'), n1('LDG'), null] },
      COPY: { title: 'COPY', knob: 'MSG', parent: 'MAIN', items: [{ label: ['<-----'], kind: 'mom' }, null, null, null, { label: ['----->'], kind: 'mom' }] },
      AHRS: { title: '-AHRS1-          -AHRS2-', knob: 'MSG', parent: 'MAIN', items: [tog('AHRS1_DG'), v('DG SET', 'AHRS1_DGSET', 0, 359), null, tog('AHRS2_DG'), v('DG SET', 'AHRS2_DGSET', 0, 359)] },
    };
    this.menus = M;
  }
  /** v1.44: page squeezed from row 12 to the visible top (DuBase.VIS_TOP) */
  protected topContentY(): number { return 12; }
  protected refresh(now: number): void { this.main.update(now, this.flash); }
  protected knobNormal(d: number): void { this.main.scrollBy(d); }
  protected selected(_it: MenuItem, _k: number): boolean { return false; }
  protected onSelect(_it: MenuItem): void { }
}

registerInstrument('do328-eicas', Do328Eicas as unknown as CustomElementConstructor);
