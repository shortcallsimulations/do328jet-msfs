/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET fire protection (v3, 2026-10-06): engine LH / RH, APU and CARGO zones - overhead FIRE panel (4-button layout with the
// CARGO button, FCOM 'Fire Protection Panel' sheet).  Sources: FCOM 'Fire Protection' (F-FIRE) p.8-23, Training Manual ATA 26
// (T-FIRE 10.03).  INFERRED / ESTIMATED where marked.
//   detection   Firewire loops per zone (fire = both loop parameters change); a loop fault (EFB failure LOOP_x) lights LOOP FAIL
//               and inhibits the fire warning of that zone.  Fire: the sim's ENG ON FIRE:1/2 or the EFB failures FIRE_x.
//   warning     red fire button light (+ MASTER WARNING / FIRE BELL - L:vars only, no sound yet); cargo button flashes.
//   fire push   (cover lifted) button released OUT: arms the squibs (SQUIB green) and shuts off - engine: fuel SOV (sim fuel valve),
//               jet-pump motive flow valve, bleed PRSOVs, DC generator, AC alternator (FuelLogic / AirLogic / ElecLogic read
//               FIRE.ARM_x / LATCH_x); APU: fire shutoff relay (ApuLogic).  The fuel SOV / generators / bleed stay off after the
//               button is reset until the engine has stopped (latch; FCOM: until the thrust lever is at CUT OFF - INFERRED).
//   squibs      SQUIB push discharges that bottle into its own zone only (no cross-feed, F-FIRE p.14): SQUIB out, DIS (white) on.
//               Cargo: one push fires the high-rate and the metered bottle.  The first bottle into an armed zone extinguishes the
//               fire (INFERRED - the sim's own engine fire flag may stay set; the warning is then suppressed).
//   test        TEST toggle (spring-loaded): FIRE SQUIB (up, L 2) = fire light + SQUIB lights (+ cargo DET FAIL); FAIL AGN (down,
//               L 0) = LOOP FAIL + AGN (green, bottle pressure ok); a discharged bottle shows DIS and no AGN (T-FIRE 3.3.1-3.3.2).
//   power       detection ESS BUS via CBs C17 FIRE DET LH, C21 FIRE DET RH, C19 APU FIRE DET; squibs / bottle test C18 / C22 /
//               C20 FIRE BOT LH / RH / APU; cargo ESS BUS (no CB on the overhead panel - INFERRED).
import { CB } from '../shared/Cb';
import { ELEC, FAIL, FIRE } from '../shared/LVars';
import { LTX, OHX } from '../shared/OhGen';
import { Momentary, Pacer, dc, lampPower, num, setL } from '../shared/SimUtil';

type Zone = 'LH' | 'RH' | 'APU' | 'CARGO';
const ZONES: Zone[] = ['LH', 'RH', 'APU', 'CARGO'];
/** bottles: id, zone, squib button, bit in FIRE.BTL */
const BOTTLES = [
  { b: 'LH1', z: 'LH', sq: 'SQUIB_LH_BTL1', bit: 1 }, { b: 'LH2', z: 'LH', sq: 'SQUIB_LH_BTL2', bit: 2 },
  { b: 'RH1', z: 'RH', sq: 'SQUIB_RH_BTL1', bit: 4 }, { b: 'RH2', z: 'RH', sq: 'SQUIB_RH_BTL2', bit: 8 },
  { b: 'APU', z: 'APU', sq: 'SQUIB_APU', bit: 16 }, { b: 'CHR', z: 'CARGO', sq: 'SQUIB_CARGO', bit: 32 },
  { b: 'CMT', z: 'CARGO', sq: 'SQUIB_CARGO', bit: 64 },
] as const;
const DET_CB: Record<Zone, string | null> = { LH: 'C17', RH: 'C21', APU: 'C19', CARGO: null };
const BOT_CB: Record<Zone, string | null> = { LH: 'C18', RH: 'C22', APU: 'C20', CARGO: null };
const ENG_IDX: Partial<Record<Zone, number>> = { LH: 1, RH: 2 };

export class FireLogic {
  private mom = new Momentary();
  private pace = new Pacer(1000);
  private disch = 0;                                   // discharged bottles (bit mask)
  private out: Record<Zone, boolean> = { LH: false, RH: false, APU: false, CARGO: false };   // extinguished
  private latch: Record<'LH' | 'RH', boolean> = { LH: false, RH: false };

  public update(): void {
    const now = Date.now();
    const ess = dc('ESS_BUS');
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const flash = Math.floor(now / 500) % 2 === 0;
    if (num(FIRE.RECHARGE) > 0.5) { this.disch = 0; setL(FIRE.RECHARGE, 0); }        // EFB maintenance: bottles refilled
    const lamps: Record<string, boolean> = {};
    let anyWarn = false, anyTest = false;
    for (const z of ZONES) {
      const det = ess && (DET_CB[z] === null || CB.ok(DET_CB[z] as string));
      const bot = ess && (BOT_CB[z] === null || CB.ok(BOT_CB[z] as string));
      const eng = ENG_IDX[z];
      const simFire = eng ? num(`ENG ON FIRE:${eng}`, 'bool') > 0.5 : false;
      const injFire = num((FAIL as Record<string, string>)[`FIRE_${z}`]) > 0.5;
      if (!simFire && !injFire) { this.out[z] = false; }                 // fire gone -> re-arm the zone's warning
      const loopFault = num((FAIL as Record<string, string>)[`LOOP_${z}`]) > 0.5;
      const fire = (simFire || injFire) && !this.out[z];
      const warn = det && fire && !loopFault;
      const test = Math.round(num((OHX as Record<string, string>)[`TEST_${z}`]));   // 0 FAIL AGN, 1 centre, 2 FIRE SQUIB
      const tSquib = test === 2 && det, tAgn = test === 0 && bot;
      const armed = num((OHX as Record<string, string>)[`FIRE_${z}`]) > 0.5;     // fire button released OUT
      anyWarn = anyWarn || warn; anyTest = anyTest || (tSquib && !loopFault);
      // squib pushes: discharge into this zone if the squibs are armed and powered
      for (const bt of BOTTLES.filter(x => x.z === z)) {
        const pushed = this.mom.pressed((OHX as Record<string, string>)[bt.sq], now);
        if (pushed && armed && bot && !(this.disch & bt.bit)) {
          this.disch |= bt.bit;
          if (bt.sq === 'SQUIB_CARGO') { this.disch |= 32 | 64; }
          if (fire) {                                                    // agent into the armed zone puts the fire out (INFERRED)
            this.out[z] = true;
            if (injFire) { setL((FAIL as Record<string, string>)[`FIRE_${z}`], 0); }
            if (simFire && eng) { try { SimVar.SetSimVarValue(`ENG ON FIRE:${eng}`, 'bool', 0); } catch (e) { /* not settable */ } }
          }
        }
      }
      // lamps (lamp test lights everything)
      const fireLamp = z === 'CARGO' ? ((warn && !armed && flash) || (tSquib && !loopFault && flash)) : (warn || (tSquib && !loopFault));
      lamps[`FIRE_${z}_FIRE`] = lp && (fireLamp || lt);
      lamps[`LOOP_${z}_FAIL`] = lp && ((det && (loopFault || test === 0 || (z === 'CARGO' && test === 2))) || lt);
      for (const bt of BOTTLES.filter(x => x.z === z && x.b !== 'CMT')) {
        const d = (this.disch & bt.bit) !== 0;
        lamps[`${bt.sq}_SQUIB`] = lp && ((bot && !d && (armed || tSquib)) || lt);
        lamps[`${bt.sq}_DIS`] = lp && (d || lt);
        lamps[`${bt.sq}_AGN`] = lp && ((tAgn && !d) || lt);
      }
      setL((FIRE as Record<string, string>)[`WARN_${z}`], warn ? 1 : 0);
      setL((FIRE as Record<string, string>)[`ARM_${z}`], armed ? 1 : 0);
      // engine shut-offs: fuel SOV (sim fuel valve) closed while armed or latched
      if (z === 'LH' || z === 'RH') {
        const n2 = num(`TURB ENG N2:${eng}`, 'percent');
        if (armed) { this.latch[z] = true; } else if (n2 < 5) { this.latch[z] = false; }
        setL(z === 'LH' ? FIRE.LATCH_LH : FIRE.LATCH_RH, this.latch[z] ? 1 : 0);
        const valveOpen = num(`GENERAL ENG FUEL VALVE:${eng}`, 'bool') > 0.5;
        const wantOpen = !this.latch[z] && num(z === 'LH' ? FAIL.FLAMEOUT_LH : FAIL.FLAMEOUT_RH) < 0.5;   // v0.47: flameout (FailLogic)
        if (valveOpen !== wantOpen && (CB.ok(z === 'LH' ? 'C16' : 'C23') || !wantOpen) && this.pace.ready('sov' + eng, now)) {
          SimVar.SetSimVarValue(`K:TOGGLE_FUEL_VALVE_ENG${eng}`, 'number', 0);      // CB C16 / C23 FUEL SOV LH / RH
        }
      }
    }
    for (const k of Object.keys(lamps)) {
      const lv = (LTX as Record<string, string>)[k];
      if (lv) { setL(lv, lamps[k] ? 1 : 0); }
    }
    setL(FIRE.BTL, this.disch);
    setL(FIRE.MASTER_WARN, anyWarn || anyTest ? 1 : 0);
    setL(FIRE.BELL, anyWarn || anyTest ? 1 : 0);
  }

}
