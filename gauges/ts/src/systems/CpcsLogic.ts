/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET cabin pressure control (v0.50 air systems pass 2): one digital controller (AUTO) on the aft electro-pneumatic outflow valve,
// the pneumatic manual controller on the forward outflow valve, the safety devices, LAND ELEV / power-up test / fault codes, the backup
// indication module, and the coupling to the sim's own cabin.  Spec sys/ref/ecs_cpcs.md (T-AC / F-AC pages there), choices in its §7.
//   The cabin is a rate-command model (§7.2: no volume / valve area / mass-flow data exists): each valve state gives a commanded cabin
//   rate, bounded by what the inflow allows, then the relief valves (+7.7 / -0.3 psi), the 14,500 ft cabin altitude limiter and leaks.
//   AUTO        ground (door open or a thrust lever < 36 deg TLA): aft valve open; pre-pressurization (all doors closed, BOTH levers >= 36
//               deg): -300 ft/min to field - 300 ft (aft valve shut if the packs give no air); takeoff sequence: holds that value while
//               the cabin is above the schedule, max 10 min, departure field = landing reference; flight: max(schedule, LAND ELEV - 300)
//               with +550 ft/min (up to +1,190 when the cabin falls behind the schedule) and a descent rate that brings the cabin to
//               LAND ELEV - 300 ft as the aircraft arrives (min -300, max -1,250 ft/min - CH p6 chart, T-AC p68, INFERRED law); touchdown
//               with a lever at GI: +550 ft/min to open.  No LAND ELEV: dashes + NO VALID LAND ELEV, controlled with 8,000 ft (§7.1-5).
//   MAN         digital controller unpowered, aft valve closed; the forward valve follows MAN CAB ALT (DN -1,500 .. UP +2,500 ft/min, linear
//               - INFERRED) in ANY mode, so turning it up in AUTO also raises the cabin (cockpit dump, T-AC p75).
//   DUMP        guarded pb (ESS + CB D26): aft valve fully open, limited by the 14,500 ft limiter; the controller is off function (CPCS
//               AUTO FAIL shows, QRH).
//   power       BUS 1 + CB D5, automatic changeover to BUS 2 (seamless).  Both lost = controller dead: aft valve closed, indications from
//               the backup module (ESS + CB D27), CPCS CTRL MODE MAN (mode discrete open) and BACKUP INSTRUMENTS - INFERRED (§7.2).
//   vacuum      both valves are opened by ejector vacuum from the airfoil de-ice bleed (T-AC p61).  No de-ice bleed in flight = both valves
//               stay shut (relief / limiter only) - INFERRED (§7.2).  On the ground the forward valve has its electric vacuum pump.
//   faults      FAIL.CPCS = A022 pressure control: aft valve closed in flight / open on the ground, CPCS AUTO FAIL, code in the LAND ELEV
//               window, LAND ELEV locked.  Both ADCs lost = A013 (last valid altitude, CPCS AUTO FAIL); one = A011 / A012 (AUTO CTRL MAINT
//               on the ground < 60 KIAS).  FAIL.CPCS_BACKUP: the backup module drifts -> CPCS MISCOMPARE after 20 s (F-AC p6).
//   LAND ELEV   ELV SET 100 ft steps, 200 ft/s for 5 s then 1,000 ft/s, -1,500 .. 14,000 ft; 88888 for up to 10 s at power-up (cleared by
//               ELV SET), blank in MAN; RAM lost after > 2 s without power.  Used as field pressure altitude with the MADC baro (QNH).
import { CB } from '../shared/Cb';
import {
  CAB_LIMIT, CPCS_EJECTOR, DEPRESS_RATE, DUMP_RATE, ELEV_DEFAULT, ELEV_MAX, ELEV_MIN, MISCOMPARE_FPM, MISCOMPARE_FT, MISCOMPARE_S, PREPRESS, RATE_CLIMB,
  RATE_CLIMB_MAX, RATE_DESC, RATE_DESC_MAX, RELIEF_NEG, RELIEF_POS, TO_HOLD_MS, altOf, clamp, manRate, pOf, schedule,
} from '../shared/AirModel';
import { FAIL } from '../shared/LVars';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;

export interface CpcsIn {
  now: number; dt: number; ground: boolean; pAmb: number; alt: number; vs: number; kias: number; qnh: number;
  dc1: boolean; dc2: boolean; ess: boolean;
  man: boolean; dumpPb: boolean; knob: number; elvSet: number;     // ELV SET 0 '-', 1 centre, 2 '+'
  bothAdv: boolean; anyGi: boolean; doorsClosed: boolean;
  inflow: number; vacuum: boolean; adc1: boolean; adc2: boolean;
}
export const enum Phase { GROUND = 0, PREPRESS = 1, TO_HOLD = 2, FLIGHT = 3, DEPRESS = 4, MAN = 5, NO_CTL = 6 }
type Valve = 'open' | 'closed' | 'ctl';

export class CpcsLogic {
  /** true cabin pressure altitude, ft / its rate ft/min */
  public cab = NaN; public rate = 0; public dp = 0;
  public phase: Phase = Phase.GROUND; public target = 0;
  public elev = -99999; public disp = 0; public code = 0;
  public autoFail = false; public miscompare = false; public maint = 0; public ctlOn = false; public dump = false;
  public cabB = 0; public rateB = 0; public bkupOn = false; public warn = false;
  public aft = 1; public fwd = 0;
  /** indicated (controller in AUTO, backup module otherwise) */
  public ind = { cab: 0, rate: 0, dp: 0 };
  private cmd = 0; private lastZa = 0; private wasCtl = false; private offT = 0; private testUntil = 0;
  private elvT = 0; private elvAcc = 0; private wasGround = true; private depField = 0; private holdT0 = 0; private landed = false;
  private misT = 0; private bOff = 0; private first = true; private useDep = false; private noZaT = 0;

  public update(i: CpcsIn): void {
    const dt = Math.max(1e-3, i.dt);
    if (isNaN(this.cab)) {
      // first tick: on the ground the cabin is open; spawned airborne -> already on the schedule (no false CAB ALT / mask drop)
      this.cab = i.ground ? i.alt : schedule(i.alt); this.phase = i.ground ? Phase.GROUND : Phase.FLIGHT; this.wasGround = i.ground;
      this.depField = i.alt; this.lastZa = i.alt; this.cabB = this.cab;
    }
    // ---------------------------------------------------------------- controller power, power-up test, data
    const ctlPwr = (i.dc1 && CB.ok('D5')) || i.dc2;
    this.ctlOn = ctlPwr && !i.man;
    if (this.ctlOn && !this.wasCtl && (this.first || i.now - this.offT > 2000)) {
      this.elev = -99999; this.testUntil = i.now + 10000;              // RAM lost: LAND ELEV gone, 88888 test
    }
    if (!this.ctlOn && this.wasCtl) { this.offT = i.now; }
    if (!this.ctlOn && this.first) { this.offT = i.now - 10000; }
    this.wasCtl = this.ctlOn; this.first = false;
    const adcOk = i.adc1 || i.adc2;
    if (adcOk || i.ground) { this.lastZa = i.alt; }
    this.noZaT = adcOk || i.ground ? 0 : this.noZaT + dt;            // continuous monitoring runs in flight (T-AC p70)
    const za = this.lastZa;
    this.dump = i.dumpPb && i.ess && CB.ok('D26');
    const a022 = num(FAIL.CPCS) > 0.5, a013 = this.noZaT > 5;
    this.code = !this.ctlOn ? 0 : (a022 ? 22 : (a013 ? 13 : 0));
    const fault = this.ctlOn && this.code !== 0;
    this.autoFail = fault || (this.dump && !i.man);
    this.maint = (!i.man && !ctlPwr ? 1 : 0) | (this.ctlOn && !fault && i.ground && i.kias < 60 && i.adc1 !== i.adc2 ? 2 : 0);
    // ---------------------------------------------------------------- LAND ELEV (locked with CPCS AUTO FAIL)
    if (this.ctlOn && !fault && Math.round(i.elvSet) !== 1) {
      if (this.elev < -90000) { this.elev = 0; }
      this.testUntil = 0;
      this.elvT += dt; this.elvAcc += dt * (this.elvT < 5 ? 200 : 1000);
      const steps = Math.floor(this.elvAcc / 100); this.elvAcc -= steps * 100;
      this.elev = clamp(this.elev + (Math.round(i.elvSet) === 2 ? 1 : -1) * steps * 100, ELEV_MIN, ELEV_MAX);
    } else { this.elvT = 0; this.elvAcc = 0; }
    const leSet = this.elev > -90000;
    this.disp = !this.ctlOn ? 0 : (fault ? 4 : (i.now < this.testUntil ? 3 : (leSet ? 1 : 2)));
    const lePa = (leSet ? this.elev : ELEV_DEFAULT) + 27 * (1013.25 - (i.qnh > 900 ? i.qnh : 1013.25));
    // ---------------------------------------------------------------- AUTO sequence
    const airborne = !i.ground;
    if (airborne && this.wasGround) {                                 // lift-off: takeoff sequence from the pre-pressurized value
      if (this.phase === Phase.PREPRESS || this.phase === Phase.GROUND || this.phase === Phase.DEPRESS) {
        if (this.phase !== Phase.PREPRESS) { this.depField = za; }
        this.phase = Phase.TO_HOLD; this.holdT0 = i.now; this.useDep = true;
      }
      this.landed = false;
    }
    if (i.ground && !this.wasGround) { this.landed = true; }
    this.wasGround = i.ground;
    let aft: Valve = 'ctl', rAuto = 0, tgt = this.cab;
    if (this.ctlOn && !fault) {
      if (i.ground) {
        if (this.landed && !i.anyGi) { this.phase = Phase.FLIGHT; }    // touchdown: hold LAND ELEV - 300 until a lever reaches GI
        else if (i.anyGi || !i.doorsClosed) { this.landed = false; this.useDep = false; this.phase = this.cab < i.alt - 30 ? Phase.DEPRESS : Phase.GROUND; }
        else if (i.bothAdv) { if (this.phase !== Phase.PREPRESS) { this.depField = za; } this.phase = Phase.PREPRESS; }
      } else if (this.phase === Phase.TO_HOLD) {
        if (!(this.cab > schedule(za) + 1) || i.now - this.holdT0 > TO_HOLD_MS) { this.phase = Phase.FLIGHT; this.useDep = false; }
      } else if (this.phase !== Phase.FLIGHT) { this.phase = Phase.FLIGHT; }
      switch (this.phase) {
        case Phase.GROUND: aft = 'open'; tgt = i.alt; break;
        case Phase.DEPRESS: tgt = i.alt; rAuto = Math.min(DEPRESS_RATE, Math.max(0, i.alt - this.cab) * 4); break;
        case Phase.PREPRESS:
          tgt = this.depField + PREPRESS;
          if (i.inflow < 0.05) { aft = 'closed'; } else { rAuto = clamp((tgt - this.cab) * 5, PREPRESS, DEPRESS_RATE); }
          break;
        case Phase.TO_HOLD: tgt = this.depField + PREPRESS; rAuto = clamp((tgt - this.cab) * 5, RATE_DESC, RATE_CLIMB); break;
        default: {
          const fieldPa = this.useDep ? this.depField : lePa;      // return to the departure field during the takeoff sequence
          tgt = Math.min(Math.max(schedule(za), fieldPa - 300), Math.max(za, fieldPa - 300));
          const sched = schedule(za);
          const up = clamp(RATE_CLIMB + (sched - this.cab - 100) * 3, RATE_CLIMB, RATE_CLIMB_MAX);
          // descent: arrive at LAND ELEV - 300 with the aircraft (CH p6), min -300, max -1,250; near-ambient cabin follows the aircraft
          let dn = RATE_DESC;
          const vs = adcOk ? i.vs : 0;
          if (vs < -300 && za > fieldPa) { dn = -clamp((this.cab - (fieldPa - 300)) / Math.max(0.5, (za - fieldPa) / -vs), -RATE_DESC, -RATE_DESC_MAX); }
          if (za - this.cab < 1000 && vs < 0) { dn = Math.min(dn, -clamp(-vs, -RATE_DESC, -RATE_DESC_MAX)); }
          rAuto = clamp((tgt - this.cab) * 5, dn, up);
        }
      }
    } else if (this.ctlOn && fault) {
      aft = i.ground ? 'open' : 'closed'; this.phase = i.ground ? Phase.GROUND : Phase.FLIGHT;
    } else {
      aft = 'closed'; this.phase = i.man && ctlPwr ? Phase.MAN : Phase.NO_CTL;
    }
    if (this.dump) { aft = 'open'; }
    this.target = Math.round(tgt);
    // ---------------------------------------------------------------- forward (pneumatic) valve
    const knobOpen = i.knob >= 8;
    const gndSol = ctlPwr && i.ground && (i.anyGi || !i.doorsClosed);   // solenoid + electric vacuum pump (T-AC p65-66)
    const vac = !CPCS_EJECTOR || i.vacuum || i.ground;                // ejector vacuum (in flight) - INFERRED dependency
    let fwd: Valve = gndSol ? 'open' : (knobOpen || i.man ? 'ctl' : 'closed');
    if (!vac) { if (fwd !== 'open') { fwd = 'closed'; } if (aft !== 'closed') { aft = 'closed'; } }
    // ---------------------------------------------------------------- commanded cabin rate
    const toAmb = Math.max(0, i.alt - this.cab) * 4;                  // ft/min available toward ambient (slows near equalization)
    const rClosed = -clamp(i.inflow, 0, 2) * 1000;                    // all valves shut: inflow pressurizes the cabin - INFERRED
    const rFwd = manRate(i.knob);
    let r: number;
    if (aft === 'open' || fwd === 'open') { r = Math.min(this.dump && aft === 'open' ? DUMP_RATE : 2500, toAmb); }
    else if (aft === 'ctl') { r = fwd === 'ctl' ? Math.max(rAuto, rFwd) : rAuto; }
    else { r = fwd === 'ctl' ? rFwd : rClosed; }
    r = Math.max(r, rClosed);                                          // cannot pressurize faster than the inflow allows
    if (r > 0) { r = Math.min(r, toAmb); }
    if (this.cab > CAB_LIMIT - 200 && r > 0 && i.inflow > 0.05) { r = Math.min(r, (CAB_LIMIT - this.cab) * 4); }   // limiter poppet
    // leaks: no inflow -> the differential decays (tau 120 s); cabin leak failure slow (tau 600 s) / rapid (tau 3 s)
    const pc = pOf(this.cab), d = pc - i.pAmb;
    const leakRate = (tau: number): number => (altOf(pc - d * Math.min(1, dt / tau)) - this.cab) / dt * 60;
    if (i.inflow < 0.05) { r = d > 0 ? Math.max(r, leakRate(120)) : Math.min(r, leakRate(120)); }
    const leak = Math.round(num(FAIL.CAB_LEAK));
    if (leak > 0 && d > 0) { r = Math.max(r, leakRate(leak === 2 ? 3 : 600)); }
    // valve response (few seconds, INFERRED), then the hard bounds of the safety valves
    this.cmd += (r - this.cmd) * Math.min(1, dt / (leak === 2 ? 0.2 : 2.5));
    let cab = this.cab + this.cmd * dt / 60;
    if (i.ground && !i.doorsClosed) { cab += (i.alt - cab) * Math.min(1, dt / 2); this.cmd = 0; }   // a door open on the ground
    cab = clamp(cab, altOf(i.pAmb + RELIEF_POS), altOf(Math.max(0.3, i.pAmb + RELIEF_NEG)));
    this.rate += ((cab - this.cab) / dt * 60 - this.rate) * Math.min(1, dt / 2);
    this.cab = cab;
    this.dp = pOf(cab) - i.pAmb;
    // valve openings for the synoptic (heuristic)
    const pos = (v: Valve, rr: number): number => v === 'open' ? 1 : v === 'closed' ? 0 : clamp((0.3 * i.inflow + rr / 3000) / Math.sqrt(Math.max(0.3, this.dp)), 0.02, 1);
    this.aft += (pos(aft, rAuto) - this.aft) * Math.min(1, dt / 2);
    this.fwd += (pos(fwd, rFwd) - this.fwd) * Math.min(1, dt / 2);
    // ---------------------------------------------------------------- backup indication module, MISCOMPARE, indications
    this.bkupOn = i.ess && CB.ok('D27');
    this.bOff += ((num(FAIL.CPCS_BACKUP) > 0.5 ? 1100 : 0) - this.bOff) * Math.min(1, dt / 40);
    this.cabB = this.cab + this.bOff; this.rateB = this.rate;
    const mis = this.ctlOn && this.bkupOn && (Math.abs(this.cabB - this.cab) > MISCOMPARE_FT || Math.abs(this.rateB - this.rate) > MISCOMPARE_FPM);
    this.misT = mis ? this.misT + dt : 0; this.miscompare = this.misT > MISCOMPARE_S;
    if (this.ctlOn) { this.ind = { cab: this.cab, rate: this.rate, dp: this.dp }; }
    else if (this.bkupOn) { this.ind = { cab: this.cabB, rate: this.rateB, dp: pOf(this.cabB) - i.pAmb }; }
    this.warn = (this.ctlOn && this.cab > 9500) || (this.bkupOn && this.cabB > 9500);
  }
  /** CAB DIFF PRSS (F-AC p5) on the indicated differential */
  public diffAlert(ground: boolean): boolean { const d = this.ind.dp; return ground ? d > 0.725 : (d > 7.6 || d < -0.2); }
}

/** Steers the sim's legacy cabin (systems.cfg [PRESSURIZATION]) onto ours: PRESSURIZATION CABIN ALTITUDE GOAL is chased with the ALT_INC /
 *  _DEC events (step learned from the response - documented ~50 ft, reported ~3 ft), the 2024 modular target is set too (ignored by a
 *  legacy aircraft), and the dump switch mirrors our dump / rapid decompression (sys/ref/msfs_pressurization.md §5 D). */
export class SimCabin {
  private step = 50; private lastGoal = NaN; private lastN = 0; private ex1 = NaN; private dumpT = 0;
  public simCab = 0;
  public update(now: number, cab: number, dump: boolean): void {
    const goal = num('PRESSURIZATION CABIN ALTITUDE GOAL', 'feet');
    this.simCab = num('PRESSURIZATION CABIN ALTITUDE', 'feet');
    if (this.lastN !== 0 && !isNaN(this.lastGoal)) {
      const dg = Math.abs(goal - this.lastGoal);
      if (dg > 0.2) { this.step = clamp(0.7 * this.step + 0.3 * dg / Math.abs(this.lastN), 1, 100); }
    }
    const err = cab - goal;
    const n = Math.abs(err) < this.step ? 0 : clamp(Math.trunc(err / this.step), -40, 40);
    for (let k = 0; k < Math.abs(n); k++) { SimVar.SetSimVarValue(n > 0 ? 'K:PRESSURIZATION_PRESSURE_ALT_INC' : 'K:PRESSURIZATION_PRESSURE_ALT_DEC', 'number', 0); }
    this.lastGoal = goal; this.lastN = n;
    const t = Math.round(clamp(cab, 0, 10000));
    if (isNaN(this.ex1) || Math.abs(t - this.ex1) >= 10) { SimVar.SetSimVarValue('K:PNEUMATICS_TARGET_CABIN_ALTITUDE_SET', 'number', t); this.ex1 = t; }
    const simDump = num('PRESSURIZATION DUMP SWITCH', 'bool') > 0.5;
    if (simDump !== dump && now - this.dumpT > 1000) { SimVar.SetSimVarValue('K:PRESSURIZATION_PRESSURE_DUMP_SWITCH', 'number', 0); this.dumpT = now; }
  }
}
