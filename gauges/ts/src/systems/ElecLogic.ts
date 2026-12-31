/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET electrical control logic (systems pass 1): BPCU 20PC, GCUs 2PC / 12PC / 12MA, ACUs 2XA / 12XA, inverter fault monitors,
// TRU supply relays.  The power flow itself is the sim's modular electrical system (systems.cfg [ELECTRICAL] Major 2); this class only
// decides which contactor lines are closed and which annunciators are lit.
// Source: Fairchild Dornier 328-300 Training Manual, ATA 24 (Jun 02).  Paragraph numbers in the comments; INFERRED where the TMJ
// is silent.
import { OHX } from '../shared/OhGen';
import { BATT, BUS, CONTACTORS, EXT, GEN, LINE } from '../shared/ElecTopology';
import { ELEC, FAIL, FIRE, FailKey, LT, OH, OhKey } from '../shared/LVars';
import { CB } from '../shared/Cb';
import { gpuOn, gsxGpuOn } from '../shared/Gse';

type Contactor = typeof CONTACTORS[number];

const num = (name: string, unit = 'number'): number => SimVar.GetSimVarValue(name, unit) as number;
const setL = (name: string, value: number): void => { SimVar.SetSimVarValue(name, 'number', value); };

/** DC bus "available" band used by EICAS (TMJ 13.1): 18 < V < 32. */
const dcOk = (v: number): boolean => v > 18 && v < 32;
/** AC bus "available" band (TMJ 13.1): 98 < V < 132. */
const acOk = (v: number): boolean => v > 98 && v < 132;
/** ACU switch-in N2, % (v0.18: 62 -> 55, see the ACU line below; sys/elec_model.py TensionDropRPM matches) */
/** v0.26 (the author: 'Gen faults on last flight at high altitude after some time at idle'): the sim's idle N2 falls with altitude (ground
 *  idle 57.5 %, ~52-55 % at altitude, ~48 % on a cold day at FL350) while the real FADEC holds flight idle (~65 %) - the GCU (56 %) and
 *  ACU (55 %) dropped the generators off line in idle descents.  GCU / ACU now switch in at 50 % N2 (after the start, starter cut-out
 *  40 %) and drop out below 44 % (hysteresis); the sim generators (elec_model.py) hold their voltage down to 46 % / 44 %. */
const SRC_IN_N2 = 50, SRC_OUT_N2 = 44;

export class ElecLogic {
  private readonly t0 = Date.now();
  private lastToggle: Partial<Record<string, number>> = {};
  private essSel: 1 | 2 = 1;
  private initDone = false;
  private genDefaultDone = false;
  private n2Ok: [boolean, boolean] = [false, false];       // v0.26: GCU / ACU speed band with hysteresis (SRC_IN_N2 / SRC_OUT_N2)

  private loadT = 0;                                       // v1.99R: start of the 20-s window = the sim's last 'still loading' update
  /** Called at ~10 Hz by the systems host; apuN = APU RPM % from ApuLogic (the sim's own APU is not used); gameState =
   *  BaseInstrument.getGameState() (3 = in game; 1 loading / 2 briefing). */
  public update(apuN = 0, gameState = 3): void {
    const now = Date.now();
    if (!this.loadT || gameState !== 3) { this.loadT = now; }
    // spawned with the engines running: the N2 can still read 0 on the first ticks (runway spawn, sim test 2026-10-07), so keep looking
    // for 20 s after the host starts
    // v1.23 (the author 2026-10-25: 'the engine generator pushbuttons should start in the on position, I see nowhere in the QRH to turn them
    // off during a normal flight and just verifying that they're on in the cockpit prep'): QRH Cockpit Preparation 'Generators ... ON'
    // is a check, so every flight starts with GEN LH / RH pushed in.  Their white OFF light stays on until the GLR closes at 56 % N2
    // (TMJ 3.3), so the panel looks the same until the engines start.  GEN APU / ALT / BAT stay as the pilot sets them.
    if (!this.genDefaultDone) { setL(OH.GEN_LH, 1); setL(OH.GEN_RH, 1); this.genDefaultDone = true; }
    // v1.99R (the author 2026-11-24 after a runway restart: "the overhead panel is in a cold and dark config but the engines are running"):
    //   the sim held that restart in its briefing stage for more than 20 s, the engines came up after the window and the overhead stayed
    //   cold & dark.  The 20 s now count from the moment the sim reports 'in game' (debugger traces: game state 1 loading -> 2 briefing ->
    //   3; the engines reach N2 50 % about 1 s before 3), and the running check runs only in game - a running-engine transient while the
    //   sim is still placing the aircraft (seen in the first load that evening) no longer sets the flight configuration.
    if (!this.initDone && gameState === 3 && (this.init() || now - this.loadT > 20000)) { this.initDone = true; }
    this.keepSourcesEnabled(now);

    // ------------------------------------------------------------------ inputs
    const pb = {} as Record<OhKey, number>;
    (Object.keys(OH) as OhKey[]).forEach(k => { pb[k] = num(OH[k]); });
    const on = (k: OhKey): boolean => pb[k] > 0.5;
    const fail = {} as Record<FailKey, boolean>;
    (Object.keys(FAIL) as FailKey[]).forEach(k => { fail[k] = num(FAIL[k]) > 0.5; });
    const n2L = num('TURB ENG N2:1', 'percent'), n2R = num('TURB ENG N2:2', 'percent');
    [n2L, n2R].forEach((v, i) => { if (v >= SRC_IN_N2) { this.n2Ok[i] = true; } else if (v < SRC_OUT_N2) { this.n2Ok[i] = false; } });
    const spdL = this.n2Ok[0], spdR = this.n2Ok[1];
    const apu = apuN;
    const onGround = num('SIM ON GROUND', 'bool') > 0.5;
    const busV = (b: keyof typeof BUS): number => num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts');
    // v1.99G2 (the author 2026-11-21: "it should show avail for ours"): our GPU model (EFB Ground > GPU, shared/Gse.ts) is its own 28 V source
    // GPU_DC on the receptacle bus EXT_BUS (systems.cfg / elec_model.py) - its cable line L_GPU is closed while it is parked, and it is
    // the receptacle's source then (the sim's / GSX's external power switch stays off).  Without it: the sim's source, as before.
    const gpu = (gpuOn() || gsxGpuOn()) && onGround;                 // v1.99GA: or GSX's GPU (gsx_handler.py -> L:DO328_GSX_GPU)
    const extDcAvail = num(`EXTERNAL POWER AVAILABLE:${EXT.EXT_DC}`, 'bool') > 0.5 || gpu;
    const extAcAvail = num(`EXTERNAL POWER AVAILABLE:${EXT.EXT_AC}`, 'bool') > 0.5 || gpu;    // v1.99GA: + our GPU's AC output

    // ------------------------------------------------------------------ DC external power (TMJ 8.3): ground only (BPCU, 9.2.1)
    const epr = on('EXT_DC') && extDcAvail && onGround;

    // ------------------------------------------------------------------ generators (TMJ 3.3, 4.3).  EXT ON disconnects them (8.3).
    // v3: engine fire push (and its latch until the engine has stopped) trips the DC generator and the AC alternator (FCOM Fire);
    // overhead CB A6 GCU 2 = RH generator control unit
    const fireL = num(FIRE.ARM_LH) > 0.5 || num(FIRE.LATCH_LH) > 0.5, fireR = num(FIRE.ARM_RH) > 0.5 || num(FIRE.LATCH_RH) > 0.5;
    const gcuL = spdL && !fail.GEN_LH && !fireL, gcuR = spdR && !fail.GEN_RH && !fireR && CB.ok('A6'), gcuApu = apu >= 94.5 && !fail.GEN_APU;
    const glrL = on('GEN_LH') && gcuL && !epr;
    const glrR = on('GEN_RH') && gcuR && !epr;
    const glrApu = on('GEN_APU') && gcuApu && !epr;          // APU gen disconnected by EXT as well - INFERRED

    // ------------------------------------------------------------------ batteries (TMJ 5.3): relays 3PA / 13PA via BPCU (or TRU override)
    const batRly1 = on('BAT_1') && !epr && !fail.BAT_1;
    const batRly2 = on('BAT_2') && !epr && !fail.BAT_2;

    // ------------------------------------------------------------------ bus tie 9PP (TMJ 9.3.9, 8.3)
    const tieAuto = epr || (!glrL && !glrR);                 // EXT power, or both engine generators off line
    const btr = on('DC_TIE') || tieAuto;

    // ------------------------------------------------------------------ non-ess buses (TMJ 9.3.4): only with a generator / EXT source
    const src1 = glrL || epr, src2 = glrR || glrApu;
    const gen1 = src1 || (btr && src2), gen2 = src2 || (btr && src1);
    const nebr1 = on('NONESS_1') && gen1, nebr2 = on('NONESS_2') && gen2;

    // ------------------------------------------------------------------ AC alternators, AC tie, AC external (TMJ 10.2.3, 11.3, 12.3.1)
    const extAcCond = extAcAvail && epr;                     // AC GPU only with the DC GPU connected and on (11.2)
    const extAcOn = on('EXT_AC') && extAcCond && onGround;
    // v0.18 (sim test 2026-10-07): switch-in was 62 % N2 (INFERRED) - above ground idle (57.5 %), so the AC pumps had no power at
    // idle (HYD A / B PMP INOP after start).  TMJ 10.2.2.1 rates the ALT down to 289 Hz (10 kVA at sea level) = ground idle, so the
    // ACU now releases at 55 % (INFERRED; above the starter cut-out, below idle)
    const acuL = spdL && !fail.ALT_LH && !fireL, acuR = spdR && !fail.ALT_RH && !fireR;          // v0.26: 50 / 44 % band
    const alrL = on('ALT_LH') && acuL && !extAcOn;
    const alrR = on('ALT_RH') && acuR && !extAcOn;
    const acTie = extAcOn || (on('AC_TIE') && alrL !== alrR); // ALR coil B: dead bus to the remaining alternator (interlock)

    // ------------------------------------------------------------------ TRU / emergency DC (TMJ 6.3)
    const truSel = Math.round(pb.TRU);
    const acV1 = busV('AC_BUS_1'), acV2 = busV('AC_BUS_2');
    const truSupply = truSel === 1 ? acOk(acV1) : truSel === 2 ? acOk(acV2) : false;
    const truOn = truSel > 0 && truSupply && !fail.TRU && CB.ok('A21');                  // v3: CB A21 TRU

    // ------------------------------------------------------------------ ESS bus change-over 10PP-A / 10PP-B (TMJ 9.3.5)
    const vM1 = busV('MAIN_BUS_1'), vM2 = busV('MAIN_BUS_2');
    if (this.essSel === 1 && (!dcOk(vM1) || vM2 > vM1 + 1.0) && dcOk(vM2)) { this.essSel = 2; }
    else if (this.essSel === 2 && (!dcOk(vM2) || vM1 > vM2 + 1.0) && dcOk(vM1)) { this.essSel = 1; }
    const chorA = !truOn && this.essSel === 1, chorB = !truOn && this.essSel === 2;

    // ------------------------------------------------------------------ HYD SUB BUS relay 24DA (TMJ 9.3.8)
    const hydAlt = !dcOk(busV('ESS_BUS')) && dcOk(busV('DC_BUS_1'));

    // ------------------------------------------------------------------ inverters + 23XR / 28XR (TMJ 10.3.3)
    const inv1On = on('INV_1') && !fail.INV_1 && CB.ok('A22'), inv2On = on('INV_2') && !fail.INV_2;   // v3: CB A22 INV 1
    const inv1Ok = inv1On && acOk(busV('INV_1_OUT')), inv2Ok = inv2On && acOk(busV('INV_2_OUT'));

    const want: Record<Contactor, boolean> = {
      L_BATRLY_1: batRly1, L_BATRLY_2: batRly2, L_GLR_L: glrL, L_GLR_R: glrR, L_GLR_APU: glrApu, L_EPR: epr, L_GPU: gpu, L_GPU_AC: gpu, L_BTR: btr,
      L_NEBR_1: nebr1, L_NEBR_2: nebr2, L_CHOR_A: chorA, L_CHOR_B: chorB, L_TRU: truOn,
      L_TRU_SEL_1: truSel === 1, L_TRU_SEL_2: truSel === 2, L_HYD_NORM: !hydAlt, L_HYD_ALT: hydAlt,
      // v0.21 (the author: standby horizon erect with no flag cold & dark): the emergency power supply 2FM feeds the EM PWR BUS only
      // "during emergency operation (when the aircraft's DC voltage supply fails)" (TMJ 9.3.3) - armed while a battery is switched
      // on (INFERRED), so a cold & dark aircraft has a dead EM PWR BUS (standby horizon / altimeter vibrator / COM 1 / NAV 1 off)
      L_EMER_BATT: on('BAT_1') || on('BAT_2'),
      L_ALR_L: alrL, L_ALR_R: alrR, L_AC_TIE: acTie, L_EXT_AC: extAcOn,
      L_INV_1: inv1On, L_INV_2: inv2On,
      L_3XP_A: inv1Ok, L_3XP_B: !inv1Ok, L_4XP_A: inv1Ok, L_4XP_B: !inv1Ok,
      L_5XP_A: inv2Ok, L_5XP_B: !inv2Ok, L_6XP_A: inv2Ok, L_6XP_B: !inv2Ok,
      // hydraulic AC main pumps: power-seeking relays 19DA / 49DA (TMJ 29 3.2.2, 4.2.2) - normal bus, else the other AC bus
      L_HYDA_AC1: acOk(acV1), L_HYDA_AC2: !acOk(acV1) && acOk(acV2),
      L_HYDB_AC2: acOk(acV2), L_HYDB_AC1: !acOk(acV2) && acOk(acV1),
    };
    const actual = this.applyLines(want, now);
    this.setExtSwitch(EXT.EXT_DC, epr && !gpu, now);                 // v1.99G2: the sim's source only when our GPU is not there
    this.setExtSwitch(EXT.EXT_AC, extAcOn && !gpu, now);             // v1.99GA: the sim's AC source only when our GPU is not there

    // ------------------------------------------------------------------ annunciators (TMJ 3.3, 4.3, 5.3, 8.3, 9.3, 10.2.3, 10.3.3, 11.3)
    const lampPwr = dcOk(busV('DC_BUS_1')) || dcOk(busV('DC_BUS_2')) || dcOk(busV('ESS_BUS'));   // INFERRED lamp supply
    const test = num(ELEC.LAMP_TEST) > 0.5;
    const L: Record<string, boolean> = {
      GEN_LH_OFF: !glrL, GEN_LH_FAIL: on('GEN_LH') && !glrL && !epr && (spdL || fail.GEN_LH),
      GEN_RH_OFF: !glrR, GEN_RH_FAIL: on('GEN_RH') && !glrR && !epr && (spdR || fail.GEN_RH),
      GEN_APU_ON: glrApu, GEN_APU_FAIL: on('GEN_APU') && !glrApu && !epr && (apu >= 94.5 || fail.GEN_APU),
      BAT_1_OFF: !batRly1, BAT_1_FAIL: on('BAT_1') && !batRly1 && !epr,
      BAT_2_OFF: !batRly2, BAT_2_FAIL: on('BAT_2') && !batRly2 && !epr,
      EXT_DC_AVAIL: extDcAvail && !epr, EXT_DC_ON: epr,
      DC_TIE_OPEN: !btr, DC_TIE_CLOSED: btr,
      NONESS_1_OFF: !on('NONESS_1'), NONESS_1_BAR: nebr1, NONESS_2_OFF: !on('NONESS_2'), NONESS_2_BAR: nebr2,
      ESS_TRU: truOn,
      // v1.23 (the author 2026-10-25: 'QRH says alternators "fail" before engine start however pressing them in just goes from off to on'):
      // the QRH Cockpit Preparation reads 'Alternators ... FAIL' - an ALT selected ON and not on line shows FAIL with the engine
      // stopped too (was: only with the engine in the speed band).  Still dark while the AC GPU holds the ALRs open.
      ALT_LH_OFF: !on('ALT_LH'), ALT_LH_FAIL: on('ALT_LH') && !alrL && !extAcOn,
      ALT_RH_OFF: !on('ALT_RH'), ALT_RH_FAIL: on('ALT_RH') && !alrR && !extAcOn,
      AC_TIE_OPEN: !acTie, AC_TIE_CLOSED: acTie,
      EXT_AC_AVAIL: extAcCond && !extAcOn, EXT_AC_ON: extAcOn,
      INV_1_OFF: !on('INV_1'), INV_1_FAIL: on('INV_1') && !inv1Ok, INV_2_OFF: !on('INV_2'), INV_2_FAIL: on('INV_2') && !inv2Ok,
    };
    const lamps: Record<string, number> = {};
    for (const k of Object.keys(L)) {
      const v = lampPwr && (L[k] || test) ? 1 : 0;
      lamps[k] = v; setL((LT as Record<string, string>)[k], v);
    }
    // GPU panel 25VE (outside, own GPU supply): NOT USED = GPU connected and aircraft power not switched on
    lamps.EXT_PANEL_NOT_USED = extDcAvail && !epr ? 1 : 0; setL(LT.EXT_PANEL_NOT_USED, lamps.EXT_PANEL_NOT_USED);
    setL(ELEC.DCV_1, dcOk(vM1) || vM1 > 5 ? vM1 : 0);
    setL(ELEC.DCV_2, dcOk(vM2) || vM2 > 5 ? vM2 : 0);
    setL(ELEC.TIE_AUTO, tieAuto ? 1 : 0);
    const essSrc = truOn ? 3 : (chorA ? 1 : 2);
    setL(ELEC.ESS_SRC, essSrc);
    setL(ELEC.HOST_ALIVE, (now - this.t0) / 1000);

  }

  /** One-time: if the aircraft was spawned with the engines running, set the overhead to its flight configuration. */
  private init(): boolean {
    const running = num('TURB ENG N2:1', 'percent') > 50 || num('TURB ENG N2:2', 'percent') > 50;
    if (running) {
      (['BAT_1', 'BAT_2', 'GEN_LH', 'GEN_RH', 'NONESS_1', 'NONESS_2', 'ALT_LH', 'ALT_RH', 'INV_1', 'INV_2',
        // systems pass 3: ICE-PROTECTION / FUEL / HYD PWR flight configuration (FCOM normal procedures - windshield, probes and
        // de-ice bleed on, fuel AUTO + jet pumps, both hydraulic systems; STBY selector stays at AUTO = 0)
        'WSHLD_1', 'WSHLD_2', 'PROBES_1', 'PROBES_2', 'PROBES_STBY', 'AIRFOIL_LH', 'AIRFOIL_RH',
        'FUEL_AUTO_LH', 'FUEL_AUTO_RH', 'JETPMP_LH', 'JETPMP_RH', 'HYD_SYS_A', 'HYD_SYS_B'] as OhKey[])
        .forEach(k => setL(OH[k], 1));
      setL(OHX.ENG_MODE_LH, -1); setL(OHX.ENG_MODE_RH, 1);              // ENG MODE selectors to RUN (LH knob -1 = RUN, RH +1 = RUN)
    }
    return running;
  }

  /** Batteries stay on their hot buses and generators keep their sim switch on - the contactor lines do the switching. */
  private keepSourcesEnabled(now: number): void {
    for (const k of Object.keys(BATT) as (keyof typeof BATT)[]) {
      const i = BATT[k];
      if (num(`ELECTRICAL MASTER BATTERY:${i}`, 'bool') < 0.5 && this.ready(`bat${i}`, now)) { SimVar.SetSimVarValue('K:MASTER_BATTERY_ON', 'number', i); }
    }
    for (const k of Object.keys(GEN) as (keyof typeof GEN)[]) {
      const i = GEN[k];
      if (num(`ELECTRICAL GENERATOR SWITCH:${i}`, 'bool') < 0.5 && this.ready(`gen${i}`, now)) { SimVar.SetSimVarValue(`ELECTRICAL GENERATOR SWITCH:${i}`, 'bool', 1); }
    }
  }

  private setExtSwitch(i: number, wantOn: boolean, now: number): void {
    const isOn = num(`EXTERNAL POWER ON:${i}`, 'bool') > 0.5;
    if (isOn !== wantOn && this.ready(`ext${i}`, now)) { SimVar.SetSimVarValue('K:TOGGLE_EXTERNAL_POWER', 'number', i); }
  }

  private applyLines(want: Record<Contactor, boolean>, now: number): Record<string, boolean> {
    const actual: Record<string, boolean> = {};
    for (const name of CONTACTORS) {
      const i = LINE[name];
      const isOn = num(`LINE CONNECTION ON:${i}`, 'bool') > 0.5;
      actual[name] = isOn;
      if (isOn !== want[name] && this.ready(name, now)) { SimVar.SetSimVarValue('K:ELECTRICAL_LINE_CONNECTION_TOGGLE', 'number', i); }
    }
    return actual;
  }

  /** Toggle events are re-sent at most every 500 ms per item, so a slow simvar update cannot make us toggle twice. */
  private ready(key: string, now: number): boolean {
    const t = this.lastToggle[key];
    if (t !== undefined && now - t < 500) { return false; }
    this.lastToggle[key] = now; return true;
  }
}
