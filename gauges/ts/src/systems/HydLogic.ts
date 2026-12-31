/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET hydraulic power (systems pass 3; v2 = v0.53 gear / hydraulics pass, 2026-10-11): AC motor pumps A / B (SYSTEM A / B), DC
// standby pump (STBY OFF / AUTO / CONT), brake change-over valve (BRK COV / ALT BRK), and v2 the parts the sim's modular hydraulics
// does not do: reservoir level and leaks, fluid temperature and pump overheat, relief-valve / compensator over-pressure, the brake
// supply monitors.  The fluid side (pressures, actuators) stays the sim's [HYDRAULICS_SYSTEM_EX1] (sys/hyd_model.py); this class sets
// the pump switches and reads the pressures back.
// v1.1 (the author 2026-10-06: "no hyd pressure at all"): the sim's electric pumps run only with their pump switch (HYDRAULIC SWITCH:i)
// on - the sim keeps the CIRCUIT_HYDRAULIC_PUMP switch in step with it and undoes a circuit toggle; v1 toggled the circuits.
// Sources: sys/ref/hyd_spec.md (TMJ ATA 29 = T-HYD, FCOM 12-29 = F-HYD, QRH), gear_spec.md (T-LG p72 change-over valve).
//   pumps      relay = SYSTEM pushbutton in + AC on AC BUS 1 or 2 (power-seeking relays in ElecLogic).  PMP FAIL: relay ON and pressure
//              below 2610 psi (180 bar) for 10 s, or the failure (T-HYD p38 - FCOM's "2160 PSI (180 bar)" is a digit swap).
//   STBY       pressure switch 9DA closes at 1958 psi and opens at 2886 psi (T-HYD p32) in AUTO (control DC BUS 1, CB D9); CONT = ESS,
//              CB D10, switch bypassed.  Motor on the HYD SUB BUS.  EICAS monitor at 1850 / 2990 psi (T-HYD p41, F-HYD p4).
//   reservoir  6.8 l, 5.6 l normal, low-level float switch at 2.4 l -> QTY LOW (T-HYD p45); no quantity gauge in the cockpit.  A leak
//              (failure) drains it while the system is pressurised; below ~0.8 l the pump cavitates (INFERRED) - the sim pump is
//              switched off, so the pressure falls and PRSS LOW / PMP FAIL follow (hyd_spec 7.1).  v0.53 review: the sim's accumulator
//              has no consumer to bleed it, so while starved the pressure the add-on uses (gauges, monitors, gear / brakes / NWS /
//              ground spoilers / flap hold) is capped by a JS bleed-down: the accumulator's ~0.3 l leaves through the leak (fast leak
//              ~12 s, slow ~150 s; no leak 60 s).  Serviced on the ground once the failure is cleared and the SYSTEM pushbutton is out
//              (relay off), whatever the residual pressure.
//   temperature  case-drain sensor, first order toward ambient + 30 C while the pump runs (tau 6 min heating / 20 min cooling,
//              ESTIMATED); relief flow (CONT) and a dry-running pump add heat.  Pump overheat failure: the motor winding reaches the
//              200 C thermal switch (PMP OVHT) and the fluid heats up -> TEMP HIGH (> 102 C 1 s, clears < 98 C) (T-HYD p38-40).
//   pressure   indicated = sim pressure + what the sim cannot make: in CONT the fixed-displacement DC pump's flow can only leave through
//              the 3480 psi relief valve, so system B climbs above 3189 psi -> HYD B PRSS HIGH (QRH p151: expected in CONT); a pump
//              compensator failure does the same on either system.  Transducer CB D11 / D13 pulled -> INOP.
//   COV        alternate (A) when A > 2300 psi and (B < 2300 psi or BRK COV pushed in, CB D12) (T-LG p72); 50 psi hysteresis INFERRED.
//              Supply transducers read the selected side (the other vents to return).  Monitors ALT BRK ON / ALT BRK FAIL / NORM BRK
//              FAIL / BRK COV FAIL (T-LG p100).  Failures: valve stuck, transducer (supplies agree).
import { HACC, HLINE, HPUMP } from '../shared/HydTopology';
import { FAIL, HYD, LT, OH, ELEC } from '../shared/LVars';
import { Pacer, ac, dc, lampPower, num, setL } from '../shared/SimUtil';
import { CB } from '../shared/Cb';

export const HYDV = {
  RELAY_ON: 1958, RELAY_OFF: 2886,       // STBY pressure switch 9DA (T-HYD p32)
  MON_LO: 1850, MON_HI: 2990,            // EICAS STBY monitor (F-HYD p4, T-HYD p41)
  COV: 2300,                             // brake change-over (T-LG p72)
  PMP_FAIL: 2610,                        // T-HYD p38
  P_LO: 1813, P_HI: 3189,                // PRSS LOW / HIGH (F-HYD p2-3)
  RELIEF: 3480,                          // first-stage relief valve (T-HYD p19)
  RES_NORMAL: 5.6, RES_LOW: 2.4, RES_STARVE: 0.8,     // litres (T-HYD p45; starvation INFERRED)
  LEAK: [0, 0.12, 1.5],                  // l/min while pressurised: failure value 1 slow, 2 fast (ESTIMATED)
} as const;

class Deb {
  private t0 = -1;
  public on(cond: boolean, now: number, ms: number): boolean { if (!cond) { this.t0 = -1; return false; } if (this.t0 < 0) { this.t0 = now; } return now - this.t0 >= ms; }
}

type S2 = [number, number];

export class HydLogic {
  private pace = new Pacer(1000);
  private sw9 = false;                                  // STBY pressure switch 9DA closed
  private dPmp = [new Deb(), new Deb()];                 // PMP FAIL debounce
  private last = 0;
  private init = false;
  // public state for GearLogic / BrakeLogic / NwsLogic (the real system pressures as the consumers feel them)
  public pA = 0; public pB = 0;
  public cov = 0;                                        // 0 normal (B), 1 alternate (A)
  public level: S2 = [HYDV.RES_NORMAL, HYDV.RES_NORMAL];
  public temp: S2 = [15, 15];
  private wind: S2 = [15, 15];                           // AC pump motor winding temperature
  private extra: S2 = [0, 0];                            // indicated over-pressure above the sim pressure
  private starved = [false, false];
  /** reservoir B run dry (FailLogic holds the flap handle: the sim's flap actuator still sees its accumulator) */
  public get starvedB(): boolean { return this.starved[1]; }
  private cap: S2 = [1e9, 1e9];                          // starved: bled-down pressure cap (1e9 = none)
  private tempHigh = [false, false];
  private dTemp = [new Deb(), new Deb()];
  private dStbyA = new Deb(); private dStbyB = new Deb(); private dStbyC = new Deb(); private dStbyD = new Deb(); private dStbyE = new Deb();

  /** ~10 Hz from the systems host. */
  public update(): void {
    const now = Date.now();
    const dt = this.last ? Math.min(1, (now - this.last) / 1000) : 0.1; this.last = now;
    const on = (k: keyof typeof OH): boolean => num(OH[k]) > 0.5;
    const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;
    const ess = dc('ESS_BUS'), dc1 = dc('DC_BUS_1');
    const ac1 = ac('AC_BUS_1'), ac2 = ac('AC_BUS_2');
    const oat = num('AMBIENT TEMPERATURE', 'celsius');
    if (!this.init) { this.init = true; this.temp = [oat, oat]; this.wind = [oat, oat]; }
    // system pressure (transducer next to the accumulator): while the accumulator holds fluid the real system pressure IS its gas
    // pressure; the sim fills accumulators behind the line (line at 2990 psi in ~20 s on the DC pump, accumulator still charging for
    // another ~40 s - recorded 2026-10-06), so the accumulator is the better gauge; empty (below its 1000 psi precharge) -> line pressure
    const lineP = (i: number): number => num(`HYDRAULIC LINE OUTPUT SIDE PRESSURE:${i}`, 'psi') || 0;
    const sysP = (line: number, acc: number): number =>
      ((num(`HYDRAULIC ACCUMULATOR QUANTITY:${acc}`, 'liters') || 0) > 0.001 ? num(`HYDRAULIC ACCUMULATOR PRESSURE:${acc}`, 'psi') || 0 : lineP(line));
    const raw: S2 = [sysP(HLINE.PumpAToSysA, HACC.AccA), sysP(HLINE.PumpsToSysB, HACC.AccB)];
    const lk = [Math.round(num(FAIL.HYD_LEAK_A)), Math.round(num(FAIL.HYD_LEAK_B))];
    for (let s = 0; s < 2; s++) {                                       // starved: the accumulator bleeds through the leak (v0.53 review)
      if (!this.starved[s]) { this.cap[s] = 1e9; continue; }
      if (this.cap[s] > raw[s]) { this.cap[s] = raw[s]; }
      const tau = lk[s] > 0 ? 0.3 / ((HYDV.LEAK[Math.min(2, lk[s])] || 0.12) / 60) : 60;
      this.cap[s] = Math.max(0, this.cap[s] * (1 - Math.min(1, dt / tau)) - (this.cap[s] < 150 ? 50 * dt : 0));
    }
    const pA = Math.min(raw[0], this.cap[0]), pB = Math.min(raw[1], this.cap[1]);
    this.pA = pA; this.pB = pB;
    const P: S2 = [pA, pB];

    // ------------------------------------------------------------------ AC motor pumps (power-seeking relays in ElecLogic)
    const srcA = ac1 ? 1 : (ac2 ? 2 : 0), srcB = ac2 ? 2 : (ac1 ? 1 : 0);
    const relay: [boolean, boolean] = [on('HYD_SYS_A') && srcA > 0, on('HYD_SYS_B') && srcB > 0];
    const pumpFail = [failed('HYD_A'), failed('HYD_B')];
    this.pumpSwitch(HPUMP.PumpA, on('HYD_SYS_A') && !pumpFail[0] && !this.starved[0], now);
    this.pumpSwitch(HPUMP.PumpB, on('HYD_SYS_B') && !pumpFail[1] && !this.starved[1], now);
    const active = (i: number): boolean => num(`HYDRAULIC PUMP ACTIVE:${i}`, 'bool') > 0.5;   // the sim's own pump state
    const run: [boolean, boolean] = [active(HPUMP.PumpA), active(HPUMP.PumpB)];
    const fail = [false, false];
    for (let s = 0; s < 2; s++) {                                       // < 2610 psi with the relay on, debounced 10 s (T-HYD p38)
      fail[s] = relay[s] && (pumpFail[s] || this.dPmp[s].on(P[s] < HYDV.PMP_FAIL, now, 10000));
      if (!relay[s]) { this.dPmp[s].on(false, now, 0); }
    }

    // ------------------------------------------------------------------ DC standby pump 17DA (system B)
    const sel = Math.round(num(OH.HYD_STBY));                           // -1 OFF, 0 AUTO, +1 CONT
    if (pB <= HYDV.RELAY_ON) { this.sw9 = true; } else if (pB >= HYDV.RELAY_OFF) { this.sw9 = false; }
    const stbyRelay = (sel === 0 && dc1 && CB.ok('D9') && this.sw9) || (sel === 1 && ess && CB.ok('D10'));
    this.pumpSwitch(HPUMP.PumpStby, stbyRelay && !failed('HYD_STBY') && !this.starved[1], now);
    const stbyRun = active(HPUMP.PumpStby);

    // ------------------------------------------------------------------ reservoirs, leaks, starvation
    for (let s = 0; s < 2; s++) {
      if (lk[s] > 0 && P[s] > 500) { this.level[s] = Math.max(0, this.level[s] - (HYDV.LEAK[Math.min(2, lk[s])] || 0) / 60 * dt); }
      if (lk[s] === 0 && num('SIM ON GROUND', 'bool') > 0.5 && this.level[s] < HYDV.RES_NORMAL && !relay[s]) {
        this.level[s] = HYDV.RES_NORMAL;                                // repaired on the ground, SYSTEM out: serviced (INFERRED convenience)
      }
      this.starved[s] = this.level[s] <= HYDV.RES_STARVE;
    }

    // ------------------------------------------------------------------ temperature: fluid (case drain) and AC pump winding
    const ovht = [false, false];
    for (let s = 0; s < 2; s++) {
      const ovFail = num(s ? FAIL.HYD_OVHT_B : FAIL.HYD_OVHT_A) > 0.5;
      const wTgt = run[s] ? (ovFail ? 260 : oat + 45) : oat;
      this.wind[s] += (wTgt - this.wind[s]) * Math.min(1, dt / (ovFail && run[s] ? 90 : 300));
      ovht[s] = this.wind[s] > 200;                                    // motor winding thermal switch (T-HYD p14)
      const relief = s === 1 && this.extra[1] > 150 ? 20 : (this.extra[s] > 150 ? 15 : 0);
      const dry = (run[s] || (s === 1 && stbyRun)) && this.level[s] < 1.5 ? 70 : 0;
      const hot = ovFail && run[s] ? 85 : 0;
      const tgt = oat + (run[s] ? 30 : (s === 1 && stbyRun ? 12 : 0)) + relief + dry + hot;
      this.temp[s] += (tgt - this.temp[s]) * Math.min(1, dt / (tgt > this.temp[s] ? 360 : 1200));
      if (this.dTemp[s].on(this.temp[s] > 102, now, 1000) || ovht[s]) { this.tempHigh[s] = true; }   // > 102 C for 1 s (F-HYD p3)
      else if (this.temp[s] < 98) { this.tempHigh[s] = false; }
    }

    // ------------------------------------------------------------------ indicated pressure: relief valve / compensator
    for (let s = 0; s < 2; s++) {
      let tgt = 0;
      if (num(s ? FAIL.HYD_HIGH_B : FAIL.HYD_HIGH_A) > 0.5 && run[s] && P[s] > 2700) { tgt = 3560 - P[s]; }
      else if (s === 1 && sel === 1 && stbyRun && P[1] > 2850) { tgt = HYDV.RELIEF - P[1]; }   // CONT: DC pump flow over the relief valve
      this.extra[s] += (Math.max(0, tgt) - this.extra[s]) * Math.min(1, dt / (tgt > this.extra[s] ? 4 : 2));
    }
    const ind: S2 = [pA + this.extra[0], pB + this.extra[1]];
    const xdcr = [CB.ok('D11') && ess, CB.ok('D13') && ess];

    // STBY monitor (T-HYD p41; the 'relay ON, pressure < 1850' charge-up allowance 60 s is INFERRED)
    const pBi = ind[1];
    const stbyFail =
      this.dStbyA.on(sel === -1 && stbyRun, now, 1000) ||
      this.dStbyB.on(sel === 0 && pBi < HYDV.MON_LO && !stbyRelay, now, 1000) ||
      this.dStbyC.on(sel === 1 && !stbyRelay, now, 1000) ||
      this.dStbyD.on(stbyRelay && !stbyRun && (failed('HYD_STBY') || !dc('HYD_SUB_BUS') || this.starved[1]), now, 1000) ||
      this.dStbyE.on(stbyRelay && pBi < HYDV.MON_LO, now, 60000);
    const stbySt = sel === -1 ? 0 : stbyFail ? 4 : sel === 1 ? 3 : stbyRun ? 2 : 1;

    // ------------------------------------------------------------------ brake change-over valve (BRK COV)
    const man = on('HYD_ALT_BRK') && CB.ok('D12') && ess;               // v3: CB D12 BRK COV
    if (num(FAIL.BRK_COV) < 0.5) {
      if (this.cov === 0) { if (pA > HYDV.COV && (pB < HYDV.COV || man)) { this.cov = 1; } }
      else if (!(pA > HYDV.COV - 50 && (pB < HYDV.COV + 50 || man))) { this.cov = 0; }
    }
    // the selection the monitor expects (auto or manual), with the valve's own hysteresis (v0.53 review: without it NORM BRK FAIL
    // flashed while B climbed through 2300-2350 psi on the DC pump)
    const altSel = man || (this.cov === 1 ? pB < HYDV.COV + 50 : pB < HYDV.COV);
    let supN = ess ? (this.cov === 0 ? pB : 0) : 0, supA = ess ? (this.cov === 1 ? pA : 0) : 0;
    if (num(FAIL.BRK_XDCR) > 0.5) { supA = supN = Math.max(supN, supA); }   // a transducer reads like the other one
    const covFail = ess && Math.abs(supN - supA) < 100 && Math.max(supN, supA) > 1000;
    const altOn = !covFail && altSel && pA >= HYDV.COV && supA >= HYDV.P_LO;
    const altFail = !covFail && altSel && pA >= HYDV.COV && supA < HYDV.P_LO;
    const normFail = !covFail && !altSel && pB >= HYDV.COV && supN < HYDV.P_LO;
    const mon = (altOn ? 1 : 0) | (altFail ? 2 : 0) | (normFail ? 4 : 0) | (covFail ? 8 : 0);

    // ------------------------------------------------------------------ lamps: SYSTEM A / B OFF (pushed out; ESS BUS), ALT BRK (pushed in)
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const lamp = (k: keyof typeof LT, v: boolean): void => setL(LT[k], lp && (v || lt) ? 1 : 0);
    lamp('HYD_SYS_A_OFF', !on('HYD_SYS_A')); lamp('HYD_SYS_B_OFF', !on('HYD_SYS_B')); lamp('HYD_ALT_BRK', man);

    // ------------------------------------------------------------------ state
    setL(HYD.P_A, xdcr[0] ? Math.round(ind[0]) : 0); setL(HYD.P_B, xdcr[1] ? Math.round(ind[1]) : 0);
    setL(HYD.P_A_INOP, xdcr[0] ? 0 : 1); setL(HYD.P_B_INOP, xdcr[1] ? 0 : 1);
    setL(HYD.P_A_SYS, Math.round(pA)); setL(HYD.P_B_SYS, Math.round(pB));
    setL(HYD.PMP_A, run[0] ? 1 : 0); setL(HYD.PMP_B, run[1] ? 1 : 0); setL(HYD.PMP_A_SRC, relay[0] ? srcA : 0); setL(HYD.PMP_B_SRC, relay[1] ? srcB : 0);
    setL(HYD.STBY, stbyRun ? 1 : 0); setL(HYD.STBY_ST, stbySt);
    setL(HYD.ALT_BRK, this.cov === 1 ? (man ? 1 : 2) : 0); setL(HYD.COV, this.cov);
    setL(HYD.PMP_A_FAIL, fail[0] ? 1 : 0); setL(HYD.PMP_B_FAIL, fail[1] ? 1 : 0); setL(HYD.STBY_FAIL, stbyFail ? 1 : 0);
    setL(HYD.T_A, Math.round(this.temp[0])); setL(HYD.T_B, Math.round(this.temp[1]));
    setL(HYD.QTY_A, Math.round(this.level[0] * 10) / 10); setL(HYD.QTY_B, Math.round(this.level[1] * 10) / 10);
    const res = (s: number): number => (num(s ? FAIL.HYD_QTY_B : FAIL.HYD_QTY_A) > 0.5 ? 2 : (this.level[s] <= HYDV.RES_LOW ? 1 : 0));
    setL(HYD.RES_A, res(0)); setL(HYD.RES_B, res(1));
    setL(HYD.PMP_OVHT, (ovht[0] ? 1 : 0) | (ovht[1] ? 2 : 0));
    setL(HYD.TEMP_HIGH, (this.tempHigh[0] ? 1 : 0) | (this.tempHigh[1] ? 2 : 0));
    setL(HYD.SUP_NORM, Math.round(supN)); setL(HYD.SUP_ALT, Math.round(supA));
    setL(HYD.COV_FAIL, covFail ? 1 : 0); setL(HYD.BRK_MON, mon);
  }

  /** Pump switch HYDRAULIC SWITCH:i (index = Pump.N in systems.cfg); one toggle per second at most (the simvar follows a frame later). */
  private pumpSwitch(i: number, want: boolean, now: number): void {
    const isOn = num(`HYDRAULIC SWITCH:${i}`, 'bool') > 0.5;
    if (isOn !== want && this.pace.ready('hsw' + i, now)) { SimVar.SetSimVarValue('K:HYDRAULIC_SWITCH_TOGGLE', 'number', i); }
  }
}
