// DO328JET FMS - MAINTENANCE / FMS SETUP configuration and the TAKEOFF / LANDING VSPEED data (v1.34, 2026-10-26).
// FMZ-2000 POM A28-1146-133 p. 6-145..6-168 (MAINTENANCE 1/3..3/3, OPERATING MODE, FMS SETUP, RADIO CONFIG, FLIGHT CONFIG 1/3..3/3,
// FLIGHT SUMMARY OUTPUT, T.O. / LDG VSPEED LABELS), p. 5-37 / 5-47 (TAKEOFF 3/3, LANDING 3/3), Table 12-2 (OP MODE PROBLEMS).
//   Operating mode: the 328JET here has ONE NZ-2000 (single CDU on the pedestal), so the ACTIVE mode is always SINGLE ('The FMS defaults
//   to the SINGLE mode if the requirements for the DUAL, INITIATED TRANSFER or INDEPENDENT modes cannot be met').  Another SELECTED mode
//   is kept (data store) and shows the PROBLEMS prompt with 'FMS2 INOP' (Table 12-2: no FMS 2 transmissions on the ASCB).  INFERRED.
//   FLIGHT CONFIG: the settings whose effect this FMS models can be changed - FUNCTION KEY PAGING (Cdu.key) and FLIGHT SUMMARY OUTPUT
//   CDU (FLIGHT SUMMARY shown 15 s after landing, FmsInstrument).  RADIO CONFIG: SEL / DE-SEL PRV FRQ (Radio.ts).  The others are shown
//   at the value this simulation behaves as and take no entry (INFERRED - installation-fixed here): BANK FACTOR 7 (LNAV uses its own
//   25 / 30 deg limits), FPL AUTO PAGE OFF, ORG/DEST DISPLAY OFF, SPECIAL MISSIONS OFF (no ORBIT / RADIAL), GEN BUS #2 STANDARD, DISK /
//   PRINTER OFF (no data loader, no printer); SMARTPERF LEARNING is not displayed (no aircraft performance data base - 6-164).
//   VSPEED LABELS: up to six T.O. and six LDG titles (1-8 characters) per slot 1L 1R 2L 2R 3L 3R, slot bug colours AMBER BLUE GREEN WHITE
//   YELLOW MAGENTA (fig 6-203).  The 328JET default here: none configured (its V-speeds are set on the EICAS REF DATA menu and drive the
//   PFD bugs from there - INFERRED), so TAKEOFF / LANDING are 1/2, 2/2 until titles are entered and SAVEd; SAVE keeps them for all later
//   flights, unsaved titles last until the FMS is powered down (INFERRED, as RADIO CONFIG SAVE 6-159).
//   VSPEEDS (TAKEOFF 3/3 / LANDING 3/3 entries): take-off speeds cancelled at 1500 ft AGL and 10 kt above the highest VSPEED, landing
//   speeds cancelled on landing (5-37 / 5-47).  CDU display only - not sent to the PFD (INFERRED: the 328JET EFIS takes REF DATA speeds).
import { Store } from './Store';

export type OpMode = 'INITIATED XFER' | 'DUAL' | 'SINGLE' | 'INDEPENDENT';
export const SETUP_KEY = 'DO328_FMS_SETUP', VSPD_KEY = 'DO328_FMS_VSPDLBL';
/** bug colour of each VSPEED slot (1L 1R 2L 2R 3L 3R, fig 6-203) */
export const VSPD_COL_NAME = ['AMBER', 'BLUE', 'GREEN', 'WHITE', 'YELLOW', 'MAGENTA'] as const;
const six = <T>(v: T): T[] => [v, v, v, v, v, v];

export class FmsSetup {
  /** OPERATING MODE selection (MAINTENANCE 1/3 2R) */
  public opSel: OpMode = 'SINGLE';
  /** FLIGHT CONFIG 3/3 1R */
  public fnPaging = false;
  /** FLIGHT SUMMARY OUTPUT CDU (FLIGHT CONFIG 3/3 2R) */
  public fsCdu = false;
  /** RADIO CONFIG 4R: SEL PRV FRQ (default, as the RADIO TUNING page always behaved) / DE-SEL PRV FRQ */
  public prvFrq: 'SEL' | 'DESEL' = 'SEL';
  /** VSPEED titles (working copy; SAVE writes them to the data store) and the colour-name display */
  public toLbl: string[] = six(''); public ldgLbl: string[] = six(''); public colorNames = true;
  /** entered VSPEEDS (kt, null = none) - per flight, never saved */
  public toSpd: (number | null)[] = six(null); public ldgSpd: (number | null)[] = six(null);

  constructor(private readonly persist = true) { this.load(); }

  /** single NZ-2000 installation */
  public activeOp(): OpMode { return 'SINGLE'; }
  /** OP MODE PROBLEMS (Table 12-2) keeping the active mode from the selected one */
  public problems(): string[] { return this.opSel === this.activeOp() ? [] : ['FMS2 INOP']; }
  public toConfigured(): boolean { return this.toLbl.some(l => !!l); }
  public ldgConfigured(): boolean { return this.ldgLbl.some(l => !!l); }
  public setOp(m: OpMode): void { this.opSel = m; this.save(); }
  public setFnPaging(on: boolean): void { this.fnPaging = on; this.save(); }
  public setFsCdu(on: boolean): void { this.fsCdu = on; this.save(); }
  public setPrvFrq(m: 'SEL' | 'DESEL'): void { this.prvFrq = m; this.save(); }
  /** VSPEED LABELS 4L SAVE */
  public saveLabels(): void { if (this.persist) { Store.setJson(VSPD_KEY, { to: this.toLbl, ldg: this.ldgLbl, colorNames: this.colorNames }); } }
  /** FMS power-up: unsaved titles and the flight's VSPEEDS are gone */
  public powerUp(): void { this.loadLabels(); this.toSpd = six(null); this.ldgSpd = six(null); }

  /** VSPEED cancel rules: take-off at 1500 ft AGL and 10 kt above the highest VSPEED (5-37), landing ones on landing (5-47) */
  public vspdUpdate(x: { air: boolean; aglFt: number; ias: number; landed: boolean }): void {
    const hi = Math.max(0, ...this.toSpd.map(v => v || 0));
    if (hi > 0 && x.air && x.aglFt >= 1500 && x.ias > hi + 10) { this.toSpd = six(null); }
    if (x.landed) { this.ldgSpd = six(null); }
  }

  private save(): void {
    if (this.persist) { Store.setJson(SETUP_KEY, { opSel: this.opSel, fnPaging: this.fnPaging, fsCdu: this.fsCdu, prvFrq: this.prvFrq }); }
  }
  private load(): void {
    if (this.persist) {
      const j = Store.json<Record<string, unknown>>(SETUP_KEY, {});
      if (['INITIATED XFER', 'DUAL', 'SINGLE', 'INDEPENDENT'].indexOf(j.opSel as string) >= 0) { this.opSel = j.opSel as OpMode; }
      this.fnPaging = j.fnPaging === true; this.fsCdu = j.fsCdu === true; this.prvFrq = j.prvFrq === 'DESEL' ? 'DESEL' : 'SEL';
    }
    this.loadLabels();
  }
  private loadLabels(): void {
    const j = this.persist ? Store.json<{ to?: unknown; ldg?: unknown; colorNames?: unknown }>(VSPD_KEY, {}) : {};
    const lbl = (a: unknown): string[] => six('').map((_, k) => (Array.isArray(a) && typeof a[k] === 'string' ? (a[k] as string).substring(0, 8) : ''));
    this.toLbl = lbl(j.to); this.ldgLbl = lbl(j.ldg); this.colorNames = j.colorNames !== false;
  }
}
