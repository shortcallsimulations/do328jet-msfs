/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET fuel quantity gauging (v0.54, 2026-10-11; the author: 'When you're done with the gear fuel gauge failures sound good').  Spec
// sys/ref/fuel_spec.md section 3 (TMJ Fuel = T-FU p33-43, FCOM Fuel = F-FU p7 / p9-11 / p23, QRH p137).
//   processors  the LH and RH signal processors (inside the refuel / defuel panel) gauge their wing and each sends it to the EICAS on its
//              own ARINC 429 bus (T-FU p33-34).  Power: LH DC BUS 2, RH DC BUS 1 + CB C1 (as the refuel panel, QRH p89).  The EICAS
//              treats a processor as failed after 5 s without data (T-FU p36) -> L / R FUEL QTY FAIL.  Failure FQ_PROC_x = processor
//              fault (immediate).
//   ACCUR      one failed capacitance unit is tolerated 'with lower accuracy on attitude changes' (T-FU p36) -> L / R FUEL QTY ACCUR
//              (blue, F-FU p7); modelled as a reading error that follows pitch and bank (0.5 % per deg nose up, 0.2 % per deg of bank
//              towards the wing, at most 6 %, filtered over 20 s - ESTIMATED).  Water contamination (FUEL_CONTAM_x): L / R FUEL CONTAMIN,
//              with QTY ACCUR, the probes read 3 % high (ESTIMATED; F-FU p6 'may come with QTY FAIL or QTY ACCUR').
//   calculated the quantity gauged at engine start minus that engine's fuel used is kept in the background (F-FU p23).  Gauging failed
//              after the start: the EICAS / FUEL page show it in amber with a 'C' (automatic reversion, QRH p137).  Failed before the
//              start: amber dashes; the magna-stick reading can be entered with FUEL SET LMAN / RMAN (F-FU p23) and is then counted down
//              by the fuel used.  The latch is kept through a shutdown while the gauging stays failed (INFERRED); repaired = gauged
//              again, the manual entry dropped.
//   low level  the outer-tank low-level sensor is separate (T-FU p40): its failure (FUEL_LOWSNS_x) gives L / R FUEL LOW FAIL and takes away
//              L / R FUEL LEVEL LOW and the ELPMP low-level start (FuelLogic; QRH: ELPMP ON).
//   out        FUEL.FQ_x / FQ_MODE_x (EICAS, RMU, FUEL page), FQ_GAUGE_x (refuel panel: the processor's own reading), CALC_x, QTY_FAIL /
//              QTY_ACCUR / CONTAM / LOW_FAIL / MAN_OK bit masks.  Inputs MAN_x (lb + 1) from the MFD FUEL SET menu.
import { CB } from '../shared/Cb';
import { FAIL, FUEL } from '../shared/LVars';
import { dc, num } from '../shared/SimUtil';
import type { SideKey, TankLogic } from './TankLogic';

export const FQV = {
  ARINC_S: 5,                          // no data for 5 s = processor failed (T-FU p36)
  ACC_PITCH: 0.005, ACC_BANK: 0.002, ACC_MAX: 0.06, ACC_TAU_S: 20,    // ACCUR reading error (ESTIMATED)
  CONTAM: 0.03,                        // water contamination reads high (ESTIMATED)
} as const;

const SIDES: SideKey[] = ['L', 'R'];
const K = {
  L: { proc: FAIL.FQ_PROC_L, unit: FAIL.FQ_UNIT_L, contam: FAIL.FUEL_CONTAM_L, low: FAIL.FUEL_LOWSNS_L, fq: FUEL.FQ_L, mode: FUEL.FQ_MODE_L, gauge: FUEL.FQ_GAUGE_L, calc: FUEL.CALC_L, man: FUEL.MAN_L, eng: 1, bit: 1 },
  R: { proc: FAIL.FQ_PROC_R, unit: FAIL.FQ_UNIT_R, contam: FAIL.FUEL_CONTAM_R, low: FAIL.FUEL_LOWSNS_R, fq: FUEL.FQ_R, mode: FUEL.FQ_MODE_R, gauge: FUEL.FQ_GAUGE_R, calc: FUEL.CALC_R, man: FUEL.MAN_R, eng: 2, bit: 2 },
} as const;
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };

interface SideState { offS: number; err: number; latch: number; usedRef: number; failBefore: boolean; manSeen: number; wasFail: boolean }

export class FqLogic {
  private st: Record<SideKey, SideState> = {
    L: { offS: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false },
    R: { offS: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false },
  };
  private last = 0; private lastSim = 0; private init = false;
  /** the processor's reading (lb) per wing, NaN when that processor has failed or is unpowered - RefuelLogic */
  public gauge: Record<SideKey, number> = { L: NaN, R: NaN };
  /** gauging valid per wing (the EICAS has data) */
  public valid: Record<SideKey, boolean> = { L: true, R: true };
  /** wing quantity as indicated (gauged or calculated; NaN = dashes) - CasLogic imbalance */
  public ind: Record<SideKey, number> = { L: NaN, R: NaN };

  public update(now: number, tanks: TankLogic): void {
    // v1.86: step from the sim's own clock when it runs (stops in a pause, never more than 1 s per step); wall clock as a fallback
    const dtW = this.last ? Math.min(1, (now - this.last) / 1000) : 0.1; this.last = now;
    const simT = num('E:SIMULATION TIME', 'seconds');
    const dt = simT > 0 && this.lastSim > 0 ? Math.max(0, Math.min(1, simT - this.lastSim)) : dtW; this.lastSim = simT;
    if (!this.init) { this.init = true; for (const s of SIDES) { setL(K[s].man, 0); } }
    const pitchUp = -num('PLANE PITCH DEGREES', 'degrees'), bank = num('PLANE BANK DEGREES', 'degrees');   // bank: + = left wing down
    let qFail = 0, accur = 0, contamM = 0, lowFail = 0, manOk = 0;
    for (const s of SIDES) {
      const k = K[s], st = this.st[s];
      const pwr = s === 'L' ? dc('DC_BUS_2') : dc('DC_BUS_1') && CB.ok('C1');
      const procFail = num(k.proc) > 0.5;
      // ARINC data: a processor fault is flagged at once (BIT); lost power is noticed after 5 s of silence
      // v1.86: counted in update steps (dt = sim-time step, at most 1 s) instead of wall-clock time - a sim freeze (modal dialog, file
      // reload) no longer adds its whole length at once and trips QTY FAIL when the bus reads unpowered across it, and a pause does not
      // count (fm_live_tuning squawk: "FqLogic should use sim time")
      if (pwr) { st.offS = -1; } else { st.offS = st.offS < 0 ? 0 : st.offS + dt; }
      const noData = !pwr && st.offS >= FQV.ARINC_S - 1e-6;
      const ok = pwr && !procFail;
      const fail = procFail || noData;
      // reading: true wing quantity, plus the ACCUR / contamination errors
      const unit = num(k.unit) > 0.5, contam = num(k.contam) > 0.5;
      const toward = s === 'L' ? bank : -bank;
      const eTgt = unit || contam ? Math.max(-FQV.ACC_MAX, Math.min(FQV.ACC_MAX, FQV.ACC_PITCH * pitchUp + FQV.ACC_BANK * toward)) : 0;
      st.err += (eTgt - st.err) * Math.min(1, dt / FQV.ACC_TAU_S);
      if (!unit && !contam) { st.err = 0; }
      const truth = tanks.total(s);
      const g = Math.max(0, truth * (1 + st.err + (contam ? FQV.CONTAM : 0)));
      this.gauge[s] = ok ? g : NaN;
      this.valid[s] = !fail;
      // calculated quantity (F-FU p23): latched at engine start, counted down by that engine's fuel used
      const comb = num(`GENERAL ENG COMBUSTION:${k.eng}`, 'bool') > 0.5, used = num(`GENERAL ENG FUEL USED SINCE START:${k.eng}`, 'pounds');
      if (fail && !st.wasFail && !comb && isNaN(st.latch)) { st.failBefore = true; }       // gauging lost before this engine's start
      if (!fail) { st.failBefore = false; }
      if (!fail && st.wasFail) { setL(k.man, 0); st.manSeen = 0; }                          // repaired: the manual entry is dropped
      st.wasFail = fail;
      const man = Math.round(num(k.man));
      if (fail && st.failBefore && man > 0 && man !== st.manSeen) { st.latch = man - 1; st.usedRef = used; }   // LMAN / RMAN entry
      st.manSeen = man;
      if (comb && isNaN(st.latch) && !fail) { st.latch = g; st.usedRef = used; }
      if (!comb && !fail && st.failBefore === false && !isNaN(st.latch) && man === 0) { st.latch = NaN; }   // shut down, gauging fine
      if (used + 0.5 < st.usedRef) { st.usedRef = used; }                                   // the sim restarted the engine's counter
      const calc = isNaN(st.latch) ? NaN : Math.max(0, st.latch - Math.max(0, used - st.usedRef));
      const mode = !fail ? 0 : isNaN(calc) ? 1 : 2;
      this.ind[s] = mode === 0 ? g : mode === 2 ? calc : NaN;
      setL(k.fq, Math.round(mode === 1 ? 0 : this.ind[s])); setL(k.mode, mode);
      setL(k.gauge, ok ? Math.round(g) : -1);
      setL(k.calc, Math.round((isNaN(calc) ? (ok ? g : 0) : calc) * 10) / 10);
      if (fail) { qFail |= k.bit; }
      if (!fail && (unit || contam)) { accur |= k.bit; }
      if (contam) { contamM |= k.bit; }
      if (num(k.low) > 0.5) { lowFail |= k.bit; }
      if (fail && st.failBefore) { manOk |= k.bit; }
    }
    setL(FUEL.QTY_FAIL, qFail); setL(FUEL.QTY_ACCUR, accur); setL(FUEL.CONTAM, contamM); setL(FUEL.LOW_FAIL, lowFail); setL(FUEL.MAN_OK, manOk);
  }
}
