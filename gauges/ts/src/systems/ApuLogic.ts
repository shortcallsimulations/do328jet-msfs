/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET APU (Garrett GTCP36-150(DD)) - ECU start / run / shutdown model and the overhead APU panel lamps (systems pass 2).
// The sim's built-in APU is NOT used: in this aircraft it sits at 100 % and ignores APU_OFF_SWITCH / APU SWITCH (tested in the sim
// 2026-10-07), so the RPM, EGT and state live here; the APU generator (systems.cfg GEN_APU, constant 28.5 V) only reaches MAIN BUS 2
// through its line relay, which ElecLogic closes from this model's RPM.
// Sources: FCOM 49 'APU' (F-APU) and Training Manual ATA 49 (T-APU), section refs in the comments.  Timings ESTIMATED (no start
// time is published): ~30 s to 100 %, ~35 s roll-down.
import { BUS, CIRC, GEN } from '../shared/ElecTopology';
import { APU, ELEC, FAIL, LT, OH, FIRE } from '../shared/LVars';

const num = (name: string, unit = 'number'): number => SimVar.GetSimVarValue(name, unit) as number;
const setL = (name: string, value: number): void => { SimVar.SetSimVarValue(name, 'number', value); };
const dcOk = (v: number): boolean => v > 18 && v < 32;
const clamp = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v));

export const ApuState = { Off: 0, Starting: 1, Running: 2, Stopping: 3 } as const;
export interface ApuOut { n: number; avail: boolean; }

export class ApuLogic {
  private n = 0;
  private egt = NaN;
  private state: number = ApuState.Off;
  private lit = false;                 // light-off happened (fuel + ignition at 10 %)
  private startLamp = false;
  private tStart = 0;
  private t945 = 0;                    // time RPM first reached 94.5 %
  private fault = 0;
  private cause = 0;                   // EICAS pass: APU page fault box (APU.CAUSE)
  private limit = false;
  private last = Date.now();
  private pulse: Record<string, number> = {};
  private lastToggle = 0;

  /** ~10 Hz from the systems host. */
  public update(): ApuOut {
    const now = Date.now(); const dt = clamp((now - this.last) / 1000, 0, 0.5); this.last = now;
    const busV = (b: keyof typeof BUS): number => num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts');
    const master = num(OH.APU_MASTER) > 0.5;
    const startCmd = this.momentary(OH.APU_START, now), stopCmd = this.momentary(OH.APU_STOP, now);
    // EICAS pass: FAIL.APU 1..5 = OVERTEMP EGT / OVERSPEED / OVERCURRENT ECU / OIL PRESS LOW / OIL TEMP HIGH (APU.CAUSE 2 / 1 / 3 / 4 / 5)
    const failV = Math.round(num(FAIL.APU)), failed = failV > 0;
    const failCause = failV === 1 ? 2 : (failV === 2 ? 1 : Math.min(5, failV));
    const wow = num('SIM ON GROUND', 'bool') > 0.5;
    // MASTER in: the starting system (ECU) is powered from 28 V DC BUS 2 (T-APU 3.1 "Electrical power is supplied from the 28 V
    // DC BUS2").  v2.1 fix (the author 2026-10-06: with the aircraft dead, MASTER + START still showed STARTING / starter on): it was
    // keyed to HOT BUS 2, which stays live on the batteries with the BAT switches off.
    const ecu = master && dcOk(busV('DC_BUS_2'));
    // v3: APU fire push -> APU fire shutoff relay: fuel SOVs closed, APU shut down (FCOM Fire p.14-15)
    const fireArm = num(FIRE.ARM_APU) > 0.5;
    const fuelSov = ecu && !fireArm;                                    // MASTER in -> APU fuel SOV open (T-APU Fig. 15)
    const fuel = num('FUEL TOTAL QUANTITY', 'gallons') > 1;             // INFERRED: feeder-tank levels come with the fuel pass
    const vSt = busV('DC_BUS_2');                                       // starter from 28 V DC BUS 2 (T-APU 3.1)
    const amb = num('AMBIENT TEMPERATURE', 'celsius');
    if (isNaN(this.egt)) { this.egt = amb; }

    // ---------------------------------------------------------------- commands
    if (startCmd && ecu && this.state === ApuState.Off && this.n < 1) {   // START: automatic sequence if MASTER is ON (F-APU p1)
      this.state = ApuState.Starting; this.lit = false; this.startLamp = true; this.tStart = now; this.t945 = 0; this.fault = 0; this.cause = 0;
    }
    const shutdown = (f: number): void => { this.state = ApuState.Stopping; this.startLamp = false; this.t945 = 0; if (f) { this.fault = f; } };
    if (this.state === ApuState.Starting || this.state === ApuState.Running) {
      if (!master || !ecu || !fuelSov) { shutdown(0); }                  // MASTER out: LCV closed, then APU shutdown (F-APU p15)
      else if (stopCmd) { shutdown(0); }                                 // STOP: simulated overspeed -> automatic shutdown (F-APU p1)
      // F-APU p2: on the ground every limit exceedance shuts the APU down (APU FAIL); in flight only an overspeed does, the others
      // give APU LIMIT EXCEED and the APU keeps running
      else if (failed && (this.lit || this.state === ApuState.Running) && (wow || failCause === 1)) { this.cause = failCause; shutdown(2); }
    }

    // ---------------------------------------------------------------- RPM
    let starter = false;
    if (this.state === ApuState.Starting) {
      const k = clamp((vSt - 16) / 10, 0, 1.2);                           // weak battery = slow crank
      starter = this.n < 50;                                              // starter de-energised at 50 % (F-APU p13)
      if (this.n >= 10 && !this.lit && fuel && fuelSov && !failed) { this.lit = true; }   // FCU fuel + ignition at 10 % (F-APU p13)
      let dn: number;
      if (!this.lit) { dn = this.n < 10 ? 3.0 * k : (this.n < 30 ? 1.2 * k : 0); }        // no light-off: hangs on the starter
      else if (this.n < 50) { dn = 2.4 * k + 1.0; }
      else if (this.n < 94.5) { dn = 4.0; }
      else { dn = 2.0; }
      this.n = Math.min(100, this.n + dn * dt);
      if (this.n >= 94.5 && !this.t945) { this.t945 = now; }
      if (this.n >= 50) { this.startLamp = false; }
      if (this.n >= 100) { this.state = ApuState.Running; }
      if (!this.lit && now - this.tStart > 30000) { shutdown(1); }        // no light-off: ECU aborts (INFERRED timeout)
    } else if (this.state === ApuState.Running) {
      this.n = 100;
    } else if (this.state === ApuState.Stopping) {
      this.n = Math.max(0, this.n - (0.09 * this.n + 0.3) * dt);
      if (this.n <= 0.05) { this.n = 0; this.state = ApuState.Off; this.lit = false; }
    }
    const avail = (this.state === ApuState.Starting || this.state === ApuState.Running) && this.t945 > 0 && now - this.t945 >= 4000;
    // ready: >= 94.5 % and the 3-5 s ignition-off delay (F-APU p13)

    // ---------------------------------------------------------------- EGT (ESTIMATED shape: peak ~680 C during the start, ~430 C idle)
    let tgt = amb, tau = 40;
    const burning = this.lit && (this.state === ApuState.Starting || this.state === ApuState.Running);
    if (burning) {
      const amps = num(`ELECTRICAL GENERATOR AMPS:${GEN.GEN_APU}`, 'amperes');
      tgt = this.n < 50 ? 680 : (this.n < 95 ? 680 - (this.n - 50) / 45 * 230 : 430 + clamp(amps, 0, 500) * 0.25);
      tau = tgt > this.egt ? 3 : 6;
    }
    this.egt += (tgt - this.egt) * clamp(dt / tau, 0, 1);

    // ---------------------------------------------------------------- starter circuit (APU_STARTER, DC BUS 2) follows the start mode
    const circ = CIRC.APU_STARTER;
    const swOn = num(`CIRCUIT SWITCH ON:${circ}`, 'bool') > 0.5;
    if (swOn !== starter && now - this.lastToggle > 500) { this.lastToggle = now; SimVar.SetSimVarValue('K:ELECTRICAL_CIRCUIT_TOGGLE', 'number', circ); }

    // ---------------------------------------------------------------- lamps + state
    const lampPwr = dcOk(busV('DC_BUS_1')) || dcOk(busV('DC_BUS_2')) || dcOk(busV('ESS_BUS'));
    const test = num(ELEC.LAMP_TEST) > 0.5;
    const lamp = (v: boolean): number => (lampPwr && (v || test) ? 1 : 0);
    setL(LT.APU_MASTER_ON, lamp(master));
    setL(LT.APU_START_START, lamp(this.startLamp && ecu));
    setL(LT.APU_START_READY, lamp(avail && ecu));
    setL(APU.N, Math.round(this.n * 10) / 10); setL(APU.EGT, Math.round(this.egt)); setL(APU.STATE, this.state);
    setL(APU.AVAIL, avail ? 1 : 0); setL(APU.FUEL_SOV, fuelSov ? 1 : 0); setL(APU.STARTER, starter ? 1 : 0); setL(APU.FAULT, this.fault);
    this.limit = failed && !wow && failCause !== 1 && (this.state === ApuState.Starting || this.state === ApuState.Running);
    setL(APU.CAUSE, this.limit ? failCause : this.cause); setL(APU.LIMIT, this.limit ? 1 : 0);
    return { n: this.n, avail };
  }

  /** Momentary push-button: true once per push; the L:var is reset to 0 after 0.3 s so the cap springs back out. */
  private momentary(lvar: string, now: number): boolean {
    const v = num(lvar) > 0.5; const t = this.pulse[lvar] || 0;
    if (!v) { this.pulse[lvar] = 0; return false; }
    if (!t) { this.pulse[lvar] = now; return true; }
    if (now - t > 300) { setL(lvar, 0); }
    return false;
  }
}
