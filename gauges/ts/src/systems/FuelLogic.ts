/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET fuel feed (systems pass 3): electrical booster pumps (AUTO / manual), jet booster pumps (motive flow from the engine HP
// pump), cross-feed valve and selector, engine SOV indication - overhead FUEL panel lamps and the sim coupling.
// Sources: FCOM 'Fuel' (F-FUEL) and Training Manual ATA 28 (T-FUEL, Issue 9.00).  INFERRED / ESTIMATED where marked.
// Sim coupling (legacy [FUEL], until the modular fuel pass): the engine fuel tank selectors follow the cross-feed (LEFT / RIGHT /
// ALL); the engine SOV (fire cock, thrust lever cut-off / fire handle) is the sim's GENERAL ENG FUEL VALVE.  Pump pressures and
// engine fuel starvation are not fed back into the sim yet.
import { FAIL, FIRE, FUEL, LT, OH, ELEC } from '../shared/LVars';
import { CB } from '../shared/Cb';
import { Pacer, clamp, dc, lampPower, num, setCircuit, setL } from '../shared/SimUtil';

const AUTO_OFF_PSI = 15.2;    // pressure switch: ELPMP off when the engine-driven supply reaches 105 kPa (T-FUEL 4.2.1.1)
const JET_FAIL_PSI = 8.5;     // JETPMP FAIL below 8.5 psi outlet pressure (F-FUEL CAS table)
const LOW_LB = 530;           // fuel low level per wing (F-FUEL)
const XFEED_S = 3;            // cross-feed valve travel time, s - ESTIMATED (XFEED FAIL after 5 s)

export class FuelLogic {
  private pace = new Pacer(500);
  private simPace = new Pacer(1500);
  private xpos = 0;
  private xTarget = 0;
  private xSince = 0;

  /** ~10 Hz from the systems host. */
  public update(): void {
    const now = Date.now();
    const dt = 0.1;
    const on = (k: keyof typeof OH): boolean => num(OH[k]) > 0.5;
    const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;
    const ess = dc('ESS_BUS');
    const lbGal = num('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    const qL = num('FUEL TANK LEFT MAIN QUANTITY', 'gallons') * lbGal, qR = num('FUEL TANK RIGHT MAIN QUANTITY', 'gallons') * lbGal;

    // ------------------------------------------------------------------ cross-feed valve (28 VDC ESS BUS, CB XFEED LH/RH - T-FUEL 4.2.2.1)
    const sel = Math.round(num(OH.FUEL_XFEED_SEL));                  // -1 LH engine fed from RH tanks, 0 OFF, +1 RH from LH tanks
    const tgt = sel !== 0 ? 1 : 0;
    if (tgt !== this.xTarget) { this.xTarget = tgt; this.xSince = now; }
    // v3: valve motor via CB C13 FUEL XFEED LH or C26 FUEL XFEED RH (overhead CB panel, ESSENTIAL section)
    if (ess && (CB.ok('C13') || CB.ok('C26')) && !failed('XFEED')) { this.xpos = clamp(this.xpos + Math.sign(tgt - this.xpos) * dt / XFEED_S, 0, 1); }
    if (Math.abs(this.xpos - tgt) < 0.02) { this.xpos = tgt; }
    const xOpen = this.xpos > 0.98, xClosed = this.xpos < 0.02;
    const xFail = (tgt ? !xOpen : !xClosed) && now - this.xSince > 5000;
    // "feed to" side: its JETPMP and the AUTO function of its ELPMP are switched off; "feed from" side: ELPMP on in AUTO (F-FUEL note 1)
    const feedTo = (s: number): boolean => sel === s;                  // s = -1 LH, +1 RH
    const feedFrom = (s: number): boolean => sel === -s;

    const side = (s: -1 | 1): { run: boolean; jetP: number; lamps: Record<string, boolean>; low: boolean } => {
      const L = s < 0, sfx = L ? 'LH' : 'RH';
      const n2 = num(`TURB ENG N2:${L ? 1 : 2}`, 'percent');
      // v0.54: the outer-tank low-level sensor can fail (FUEL LOW FAIL): no LEVEL LOW, no ELPMP low-level start (QRH: ELPMP ON)
      const q = L ? qL : qR, low = q < LOW_LB && !failed(L ? 'FUEL_LOWSNS_L' : 'FUEL_LOWSNS_R'), hasFuel = q > 5;
      // jet pumps: motive flow from the engine HP pump through the motive flow valve (JETPMP pushed in); outlet pressure ESTIMATED
      // ~25 psi from 50 % N2, 15.2 psi at ~38 % (engine start: ELPMP switches off around starter cut-out)
      // v3: motive flow valve needs its CB (C15 / C24) and closes on the engine fire push (FCOM Fire)
      const fireArm = num(L ? FIRE.ARM_LH : FIRE.ARM_RH) > 0.5 || num(L ? FIRE.LATCH_LH : FIRE.LATCH_RH) > 0.5;
      const jetCmd = on(`JETPMP_${sfx}` as keyof typeof OH) && !feedTo(s) && CB.ok(L ? 'C15' : 'C24') && !fireArm;
      const jetP = jetCmd && hasFuel && !failed(`JETPMP_${sfx}` as keyof typeof FAIL) ? 25 * clamp((n2 - 20) / 30, 0, 1) : 0;
      // electrical booster pump: AUTO during engine start, X-feed (feed from), low level and jet pump failure (F-FUEL 'ENGINE FUEL FEED')
      const autoArmed = on(`FUEL_AUTO_${sfx}` as keyof typeof OH) && !feedTo(s);
      const demand = jetP < AUTO_OFF_PSI || feedFrom(s) || low;
      const man = on(`ELPMP_${sfx}` as keyof typeof OH);
      const cmd = man || (autoArmed && demand);
      const pfail = failed(`ELPMP_${sfx}` as keyof typeof FAIL);
      const run = cmd && !pfail && dc(L ? 'DC_BUS_1' : 'DC_BUS_2') && CB.ok(L ? 'C14' : 'C25');   // bus INFERRED; v3: CB C14 / C25 ELPMP 25 A
      setCircuit(this.pace, L ? 'ELPMP_L' : 'ELPMP_R', cmd && !pfail && CB.ok(L ? 'C14' : 'C25'), now);
      const sovOpen = num(`GENERAL ENG FUEL VALVE:${L ? 1 : 2}`, 'bool') > 0.5;
      return {
        run, jetP, low,
        lamps: {
          [`FUEL_SOV_${sfx}_OPEN`]: sovOpen, [`FUEL_SOV_${sfx}_CLOSED`]: !sovOpen,
          [`FUEL_AUTO_${sfx}_OFF`]: !on(`FUEL_AUTO_${sfx}` as keyof typeof OH), [`FUEL_AUTO_${sfx}_FAIL`]: autoArmed && demand && !run,
          [`ELPMP_${sfx}_ON`]: man, [`ELPMP_${sfx}_FAIL`]: man && !run,
          [`JETPMP_${sfx}_OFF`]: !on(`JETPMP_${sfx}` as keyof typeof OH), [`JETPMP_${sfx}_FAIL`]: jetCmd && jetP < JET_FAIL_PSI,
        },
      };
    };
    const l = side(-1), r = side(1);

    // ------------------------------------------------------------------ sim: engine fuel tank selectors (1 ALL, 2 LEFT, 3 RIGHT)
    // the feed-to engine draws from the other wing; from both if its own side still delivers (ELPMP manually on / jet pump > 8.5 psi)
    const own = (x: { run: boolean; jetP: number }): boolean => x.run || x.jetP > JET_FAIL_PSI;
    const sel1 = sel === -1 && xOpen ? (own(l) ? 1 : 3) : 2;
    const sel2 = sel === 1 && xOpen ? (own(r) ? 1 : 2) : 3;
    this.selector(1, 'K:FUEL_SELECTOR_SET', sel1, now);
    this.selector(2, 'K:FUEL_SELECTOR_2_SET', sel2, now);

    // ------------------------------------------------------------------ lamps
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const all: Record<string, boolean> = { ...l.lamps, ...r.lamps, FUEL_XFEED_OPEN: xOpen, FUEL_XFEED_CLOSED: xClosed };   // in transit: neither (limit switches)
    for (const k of Object.keys(all)) { setL((LT as Record<string, string>)[k], lp && (all[k] || lt) ? 1 : 0); }

    // ------------------------------------------------------------------ state
    setL(FUEL.ELPMP_L, l.run ? 1 : 0); setL(FUEL.ELPMP_R, r.run ? 1 : 0);
    setL(FUEL.JET_P_L, Math.round(l.jetP * 10) / 10); setL(FUEL.JET_P_R, Math.round(r.jetP * 10) / 10);
    setL(FUEL.XFEED_POS, Math.round(this.xpos * 100) / 100); setL(FUEL.XFEED_FAIL, xFail ? 1 : 0);
    setL(FUEL.SEL_1, sel1); setL(FUEL.SEL_2, sel2); setL(FUEL.LOW_L, l.low ? 1 : 0); setL(FUEL.LOW_R, r.low ? 1 : 0);
  }

  private selector(eng: number, ev: string, want: number, now: number): void {
    const cur = Math.round(num(`FUEL TANK SELECTOR:${eng}`, 'number'));
    if (cur !== want && this.simPace.ready(ev, now)) { SimVar.SetSimVarValue(ev, 'number', want); }
  }
}
