/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET CVR, crew calls and SELCAL (v3, 2026-10-06): overhead CVR and CALLS panels.  Sources: FCOM 'Communications' p.1, 28-31,
// 39-40, Training Manual Communication (T-COMM 5, 6).  INFERRED / ESTIMATED where marked.
//   CVR    TEST held: the 620-660 Hz tone goes through all four channels; v0.21 (the author): the small green lamp NEXT TO the TEST button
//          (panel art 'HOLD 5 SEC' between them, 'TEST' bracket under both) lights when the test has passed after 5 s held; the
//          TEST button itself is not lit.  ERASE held on the ground (WOW) with the parking brake set: bulk erase (no light - FCOM:
//          the monitor meter shows a passed self-test).  CVR power INV BUS 2 115 VAC.
//   CALLS  EMG (amber) / CABIN / GND (white): one push starts a call (lamp on), a second push cancels it; an incoming call (EFB
//          debug inject MISC.CALL_IN) flashes the lamp, pushing it answers.  ESS BUS (PA, INFERRED).
//   SELCAL HF / VHF2 (white) light on a SELCAL call (EFB inject MISC.SELCAL); pushing the button resets them.  The round TEST button
//          (held) lights both.  NON-ESS BUS 1 (CB SELCAL not on the overhead panel).
import { ELEC, MISC } from '../shared/LVars';
import { LTX, OHX } from '../shared/OhGen';
import { Momentary, ac, dc, lampPower, num, setL } from '../shared/SimUtil';

export class MiscLogic {
  private mom = new Momentary();
  private testT = 0;
  private eraseT = 0;
  private erased = 0;
  private calls = 0;
  private last = Date.now();

  public update(): void {
    const now = Date.now(), dt = Math.min(0.5, (now - this.last) / 1000); this.last = now;
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const flash = Math.floor(now / 400) % 2 === 0;
    const lamp = (k: string, x: boolean): void => { const lv = (LTX as Record<string, string>)[k]; if (lv) { setL(lv, lp && (x || lt) ? 1 : 0); } };
    // ---------------------------------------------------------------- CVR
    const cvr = ac('AC115_BUS_2');
    const test = num(OHX.CVR_TEST) > 0.5 && cvr;
    this.testT = test ? this.testT + dt : 0;
    const passed = this.testT > 5;
    const erase = num(OHX.CVR_ERASE) > 0.5 && cvr && num('SIM ON GROUND', 'bool') > 0.5 && num('BRAKE PARKING POSITION', 'bool') > 0.5;
    this.eraseT = erase ? this.eraseT + dt : 0;
    if (this.eraseT > 5) { this.erased = now; }
    lamp('CVR_TEST_TEST', false);                                 // the button has no light of its own (the author)
    const hold = (LTX as Record<string, string>).CVR_HOLD;        // green test lamp next to the button
    if (hold) { setL(hold, lp && (passed || lt) ? 1 : 0); }
    setL(MISC.CVR_TEST, passed ? 2 : (test ? 1 : 0));
    // ---------------------------------------------------------------- crew calls
    const ess = dc('ESS_BUS');
    const callIn = Math.round(num(MISC.CALL_IN));
    const keys: [string, number][] = [['CALL_EMG', 1], ['CALL_CABIN', 2], ['CALL_GND', 4]];
    let inc = callIn;
    for (const [k, bit] of keys) {
      if (this.mom.pressed((OHX as Record<string, string>)[k], now) && ess) {
        if (inc & bit) { inc &= ~bit; } else { this.calls ^= bit; }            // answer an incoming call, else start / cancel
      }
      lamp(`${k}_CALL`, ess && (((this.calls & bit) !== 0) || ((inc & bit) !== 0 && flash)));
    }
    if (inc !== callIn) { setL(MISC.CALL_IN, inc); }
    setL(MISC.CALL, this.calls);
    // ---------------------------------------------------------------- SELCAL
    const ne = dc('NON_ESS_1');
    let sel = Math.round(num(MISC.SELCAL));
    if (this.mom.pressed(OHX.SELCAL, now)) { sel = 0; setL(MISC.SELCAL, 0); }
    const stest = num(OHX.SELCAL_RESET) > 0.5 && ne;
    lamp('SELCAL_HF', ne && ((sel & 1) !== 0 || stest));
    lamp('SELCAL_VHF2', ne && ((sel & 2) !== 0 || stest));
  }
}
