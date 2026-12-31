/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET ice protection (systems pass 3): ice detector, engine (nacelle / intake) anti-ice, windshield heat, probe heat, elevator /
// rudder horn heat, airfoil de-ice bleed and the pneumatic boot timers - overhead ICE-PROTECTION panel lamps and the sim coupling.
// Sources: FCOM 'Ice & Rain Protection' (F-ICE) and Training Manual ATA 30 (T-ICE, Issue 11.00).  INFERRED / ESTIMATED where marked.
// Sim coupling: engine anti-ice (ANTI_ICE_SET_ENG1/2), windshield de-ice (WINDSHIELD_DEICE_SET), pitot heat (PITOT_HEAT_SET + the
// CIRCUIT_PITOT_HEAT circuit), structural de-ice (TOGGLE_STRUCTURAL_DEICE, on while a boot sequence runs with bleed pressure).
import { FAIL, ICE, LT, OH, ELEC } from '../shared/LVars';
import { Momentary, Pacer, ac, clamp, dc, lampPower, num, setCircuit, setL } from '../shared/SimUtil';
import { CB } from '../shared/Cb';

/** Boot sequence: five groups, each inflated 2 s, 10 s apart (cycle 42 s), repeated every 60 s (F) / 180 s (S)
 *  (T-ICE 3.2.2.2 "one time in every minute (F) or one time every three minutes (S)"; panel sheet "repeated every 18 / 138 s"). */
const STEP_DT = 10, INFLATE = 2, SEQ = 42;

export class IceLogic {
  private mom = new Momentary();
  private pace = new Pacer(500);
  private simPace = new Pacer(1500);
  private lastIce = -1e9;           // last ice detection (ms)
  private testUntil = 0;
  private mode = 0;                 // 0 off, 1 slow, 2 fast, 3 single
  private t0 = 0;                   // start of the current de-icing period (ms)
  private failMask = 0;             // v0.21: boot groups whose last inflation failed (bit g-1); cleared by the group's next good inflation

  /** ~10 Hz from the systems host. */
  public update(): void {
    const now = Date.now();
    const on = (k: keyof typeof OH): boolean => num(OH[k]) > 0.5;
    const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;
    const ess = dc('ESS_BUS'), dc1 = dc('DC_BUS_1'), dc2 = dc('DC_BUS_2'), ne2 = dc('NON_ESS_2');
    const ac1 = ac('AC_BUS_1'), ac2 = ac('AC_BUS_2');
    const n2L = num('TURB ENG N2:1', 'percent'), n2R = num('TURB ENG N2:2', 'percent');

    // ------------------------------------------------------------------ ice detector 6WE (115 VAC BUS 1; ICE signal via the ESS BUS)
    const detPwr = ac1 && ess && CB.ok('E19');                        // v3: CB E19 ICE DET
    const sat = num('AMBIENT TEMPERATURE', 'celsius');
    const inCloud = num('AMBIENT IN CLOUD', 'bool') > 0.5;
    const precip = num('AMBIENT PRECIP STATE', 'number');          // 2 none, 4 rain, 8 snow
    // INFERRED: the probe collects ice in visible moisture (cloud or rain) between -40 C and +2 C static air temperature
    const cond = sat <= 2 && sat >= -40 && (inCloud || (precip & 4) !== 0);
    const detOk = detPwr && !failed('ICE_DET');
    if (detOk && cond) { this.lastIce = now; }
    if (this.mom.pressed(OH.DETECTOR_TEST, now) && ess) { this.testUntil = now + 5000; }   // test duration ESTIMATED
    const test = now < this.testUntil;
    const iceSig = detOk && now - this.lastIce < 60000;              // ICE signal 60 s, re-triggered while ice keeps building up
    const iceMsg = detOk && now - this.lastIce < 300000;             // ICE DETECTED disappears 5 min after the last detection
    const detFail = ess && failed('ICE_DET');
    // v0.22 (the author: icing conditions on the debug page but no ICE DETECTED): an unpowered detector (no 115 VAC BUS 1 or CB E19 pulled)
    // gave no indication at all.  Its ESS-powered monitoring now flags it as ICE DETECTOR FAIL - INFERRED (the FCOM text only says
    // 'ice detector self test or ice detector failed')
    setL(ICE.DET_UNPWR, ess && !(ac1 && CB.ok('E19')) ? 1 : 0);

    // ------------------------------------------------------------------ engine anti-ice (nacelle + intake, LH: ESS BUS, RH: DC BUS 2)
    // the PRSOVs are de-energised OPEN: open with ENGINE pushed in (ON) and also when their control power is lost (T-ICE 30-13)
    const aiL = on('ENG_AI_LH') || !ess || !CB.ok('E24'), aiR = on('ENG_AI_RH') || !dc2;   // v3: CB E24 ENG A-ICE LH (pulled -> open)

    // ------------------------------------------------------------------ windshield heat (controllers 28 VDC, heating 115 VAC)
    const wsh1 = on('WSHLD_1') && ess && ac1 && !failed('WSHLD_1');                       // WSHLD 1: ESS BUS / AC BUS 1
    const wsh2 = on('WSHLD_2') && (dc('MAIN_BUS_1') || dc('MAIN_BUS_2')) && ac2 && !failed('WSHLD_2');   // WSHLD 2: MAIN 1/2 / AC BUS 2

    // ------------------------------------------------------------------ probe heat (28 VDC: 1 ESS, 2 NON-ESS 2, STBY DC BUS 2)
    const pr1 = on('PROBES_1') && ess && CB.ok('E13') && !failed('PROBE_1');   // v3: CB E13 PITOT HEAT LH
    const pr2 = on('PROBES_2') && ne2 && !failed('PROBE_2');
    const prS = on('PROBES_STBY') && dc2 && !failed('PROBE_STBY');

    // ------------------------------------------------------------------ elevator / rudder horn heat (LH: ESS + AC 1, RH: DC BUS 2 + AC 2)
    const hornL = on('HORN_LH') && ess && ac1 && CB.ok('E12') && !failed('HORN_LH');   // v3: CB E12 EL-HORN LH RUD-HORN
    const hornR = on('HORN_RH') && dc2 && ac2 && !failed('HORN_RH');

    // ------------------------------------------------------------------ airfoil de-ice bleed SOVs 4HP / 14HP (T-ICE 3.2.1.2)
    // pressed out: the solenoid is energised from the ESS BUS and holds the valve CLOSED; pressed in (or no power): open
    const sovL = on('AIRFOIL_LH') || !ess, sovR = on('AIRFOIL_RH') || !ess;
    const pL = sovL && n2L >= 48, pR = sovR && n2R >= 48;             // bleed pressure available above 57 % N2 (T-ICE 3.2.1.4); v0.26: 48 % - the sim's idle N2 falls with altitude
    const press = pL || pR;

    // ------------------------------------------------------------------ boot timers (T-ICE 3.2.2): cyclic on DC BUS 1, SINGLE on ESS
    const sel = Math.round(num(OH.DEICE_CYCLE));                     // -1 S, 0 OFF, +1 F
    const auto = sel !== 0 && dc1 && CB.ok('E6');                    // v3: CB E6 ICE PROT AIRF CYCLE
    const single = this.mom.pressed(OH.DEICE_SINGLE, now);
    if (auto) {
      const m = sel < 0 ? 1 : 2;
      if (this.mode !== m) { this.mode = m; this.t0 = now; }          // new / changed mode starts immediately
    } else {
      if (this.mode === 1 || this.mode === 2) { this.mode = 0; }      // OFF stops the cycle and allows SINGLE (F-ICE)
      if (single && ess && CB.ok('E20') && this.mode === 0) { this.mode = 3; this.t0 = now; }   // CB E20 AIRF SGL
      if (this.mode === 3 && !ess) { this.mode = 0; }
    }
    const period = this.mode === 1 ? 180 : (this.mode === 2 ? 60 : SEQ);
    let tc = this.mode ? (now - this.t0) / 1000 : 0;
    if (this.mode === 1 || this.mode === 2) { tc = tc % period; }
    if (this.mode === 3 && tc >= SEQ) { this.mode = 0; tc = 0; }       // single cycle complete: ON goes out
    let step = 0;
    if (this.mode && tc < SEQ) { const k = Math.floor(tc / STEP_DT); if (tc - k * STEP_DT < INFLATE) { step = k + 1; } }
    const inflating = step > 0 && press && !failed('DEICE');
    // v0.21 (the author: 'SLOW failed the first time'): the fail used to latch for the whole period (3 min in SLOW) - e.g. after selecting
    // SLOW with the AIRFOIL bleed valves still closed.  Now per group: a group whose inflation found no pressure (pressure switch not
    // made) is failed (amber on the ICE PROTECT page) until its next good inflation; AIRFOIL DEICE FAIL while any group is failed.
    if (step > 0) { if (inflating) { this.failMask &= ~(1 << (step - 1)); } else { this.failMask |= 1 << (step - 1); } }
    if (this.mode === 0) { this.failMask = 0; }
    const seqRunning = this.mode !== 0 && tc < SEQ && press && !failed('DEICE');

    // ------------------------------------------------------------------ electrical loads + sim coupling
    setCircuit(this.pace, 'PITOT_HEAT', on('PROBES_1') && CB.ok('E13'), now);
    setCircuit(this.pace, 'PROBE_HEAT_2', on('PROBES_2'), now);
    setCircuit(this.pace, 'PROBE_HEAT_STBY', on('PROBES_STBY'), now);
    setCircuit(this.pace, 'WSHLD_HEAT_1', on('WSHLD_1') && !failed('WSHLD_1'), now);
    setCircuit(this.pace, 'WSHLD_HEAT_2', on('WSHLD_2') && !failed('WSHLD_2'), now);
    setCircuit(this.pace, 'HORN_HEAT_L', on('HORN_LH') && ess && CB.ok('E12') && !failed('HORN_LH'), now);
    setCircuit(this.pace, 'HORN_HEAT_R', on('HORN_RH') && dc2 && !failed('HORN_RH'), now);
    this.simSet('ENG ANTI ICE:1', 'K:ANTI_ICE_SET_ENG1', aiL, now);
    this.simSet('ENG ANTI ICE:2', 'K:ANTI_ICE_SET_ENG2', aiR, now);
    this.simSet('WINDSHIELD DEICE SWITCH', 'K:WINDSHIELD_DEICE_SET', wsh1 || wsh2, now);
    this.simSet('PITOT HEAT', 'K:PITOT_HEAT_SET', pr1, now);           // the sim's pitot = captain's (PFD 1) - INFERRED
    const sd = num('STRUCTURAL DEICE SWITCH', 'bool') > 0.5;
    if (sd !== seqRunning && this.simPace.ready('sdeice', now)) { SimVar.SetSimVarValue('K:TOGGLE_STRUCTURAL_DEICE', 'number', 0); }

    // ------------------------------------------------------------------ lamps (F-ICE / T-ICE panel sheet 30-13)
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const lamp = (k: keyof typeof LT, v: boolean): void => setL(LT[k], lp && (v || lt) ? 1 : 0);
    lamp('DETECTOR_TEST_FAIL', detFail || test);                          // test: FAIL + ICE lit (T-ICE panel sheet)
    lamp('DETECTOR_TEST_ICE', iceSig || (test && detPwr && !failed('ICE_DET')));   // ICE only from a powered, healthy detector - INFERRED
    lamp('ENG_AI_LH_ON', on('ENG_AI_LH')); lamp('ENG_AI_RH_ON', on('ENG_AI_RH'));
    lamp('WSHLD_1_OFF', !on('WSHLD_1')); lamp('WSHLD_1_FAIL', on('WSHLD_1') && ess && failed('WSHLD_1'));
    lamp('WSHLD_2_OFF', !on('WSHLD_2')); lamp('WSHLD_2_FAIL', on('WSHLD_2') && failed('WSHLD_2'));
    lamp('AIRFOIL_LH_BAR', on('AIRFOIL_LH')); lamp('AIRFOIL_LH_OFF', !on('AIRFOIL_LH'));
    lamp('AIRFOIL_RH_BAR', on('AIRFOIL_RH')); lamp('AIRFOIL_RH_OFF', !on('AIRFOIL_RH'));
    // probes: FAIL = switched on but the heater is not powered / failed (current monitoring - INFERRED for the no-power case)
    lamp('PROBES_1_OFF', !on('PROBES_1')); lamp('PROBES_1_FAIL', on('PROBES_1') && !pr1);
    lamp('PROBES_2_OFF', !on('PROBES_2')); lamp('PROBES_2_FAIL', on('PROBES_2') && !pr2);
    lamp('PROBES_STBY_OFF', !on('PROBES_STBY')); lamp('PROBES_STBY_FAIL', on('PROBES_STBY') && !prS);
    lamp('DEICE_SINGLE_ON', this.mode === 3);
    lamp('HORN_LH_ON', on('HORN_LH')); lamp('HORN_LH_FAIL', on('HORN_LH') && ess && failed('HORN_LH'));
    lamp('HORN_RH_ON', on('HORN_RH')); lamp('HORN_RH_FAIL', on('HORN_RH') && dc2 && failed('HORN_RH'));

    // ------------------------------------------------------------------ state for the EFB / EICAS
    const b = (v: boolean): number => (v ? 1 : 0);
    setL(ICE.SIGNAL, b(iceSig)); setL(ICE.DETECTED, b(iceMsg || (test && detPwr))); setL(ICE.CONDITIONS, b(cond)); setL(ICE.TEST, b(test));
    setL(ICE.ENG_AI_L, b(aiL)); setL(ICE.ENG_AI_R, b(aiR)); setL(ICE.WSHLD_1, b(wsh1)); setL(ICE.WSHLD_2, b(wsh2));
    setL(ICE.PROBE_1, b(pr1)); setL(ICE.PROBE_2, b(pr2)); setL(ICE.PROBE_S, b(prS)); setL(ICE.HORN_L, b(hornL)); setL(ICE.HORN_R, b(hornR));
    setL(ICE.BLEED_L, b(sovL)); setL(ICE.BLEED_R, b(sovR)); setL(ICE.BLEED_P, (pL ? 1 : 0) + (pR ? 2 : 0));
    setL(ICE.MODE, this.mode); setL(ICE.STEP, inflating ? step : 0); setL(ICE.CYCLE_T, Math.round(clamp(tc, 0, 999)));
    setL(ICE.BOOTS_FAIL, b(this.failMask !== 0 && this.mode !== 0)); setL('L:DO328_ICE_BOOTS_FAIL_MASK', this.mode !== 0 ? this.failMask : 0);
  }

  /** Keeps a sim bool (A:var) at the wanted state with its _SET event (value 0 / 1). */
  private simSet(simvar: string, ev: string, want: boolean, now: number): void {
    const isOn = num(simvar, 'bool') > 0.5;
    if (isOn !== want && this.simPace.ready(ev, now)) { SimVar.SetSimVarValue(ev, 'number', want ? 1 : 0); }
  }
}
