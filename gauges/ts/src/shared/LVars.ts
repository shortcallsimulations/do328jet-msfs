// DO328JET - L:var interface between the overhead controls (model behaviours), the systems host and the EFB / displays.
// Naming:  L:DO328_OH_<control id>   pilot control position (control ids as in the model's oh_geom.py)
//          L:DO328_LT_<control id>_<legend>  lamp state 0/1 (computed by the systems host, already includes lamp power)
//          L:DO328_ELEC_<item>        electrical system state for the EFB / EICAS
//          L:DO328_FAIL_<item>        failure injection (EFB debug page)

/** Latching switch-lights and switches of the overhead ELECTRIC panel (value = position: pb 1 = pushed in / selected). */
export const OH = {
  BAT_1: 'L:DO328_OH_BAT_1', BAT_2: 'L:DO328_OH_BAT_2',
  GEN_LH: 'L:DO328_OH_GEN_LH', GEN_RH: 'L:DO328_OH_GEN_RH', GEN_APU: 'L:DO328_OH_GEN_APU',
  EXT_DC: 'L:DO328_OH_EXT_DC', DC_TIE: 'L:DO328_OH_DC_TIE',
  NONESS_1: 'L:DO328_OH_NONESS_1', NONESS_2: 'L:DO328_OH_NONESS_2',
  ALT_LH: 'L:DO328_OH_ALT_LH', ALT_RH: 'L:DO328_OH_ALT_RH', AC_TIE: 'L:DO328_OH_AC_TIE', EXT_AC: 'L:DO328_OH_EXT_AC',
  INV_1: 'L:DO328_OH_INV_1', INV_2: 'L:DO328_OH_INV_2',
  /** guarded TRU switch 5XB: 0 = OFF (guarded), 1 = AC system 1, 2 = AC system 2 (positions INFERRED) */
  TRU: 'L:DO328_OH_TRU',
  /** yellow / black guard over the TRU switch: 0 closed, 1 open (closing it returns the switch to OFF - overhead click spot) */
  TRU_GUARD: 'L:DO328_OH_TRU_GUARD',
  /** APU panel: MASTER latching pb (1 = in); START / STOP momentary (the click writes 1, the systems host resets it to 0) */
  APU_MASTER: 'L:DO328_OH_APU_MASTER', APU_START: 'L:DO328_OH_APU_START', APU_STOP: 'L:DO328_OH_APU_STOP',
  // ---- ICE-PROTECTION / FUEL / HYD PWR panel (systems pass 3).  pb: 1 = pushed in.  Selectors (knobs): -1 / 0 / +1 = left /
  //      centre / right label.  DETECTOR_TEST and DEICE_SINGLE are momentary (click writes 1, the host resets it).
  DETECTOR_TEST: 'L:DO328_OH_DETECTOR_TEST', ENG_AI_LH: 'L:DO328_OH_ENG_AI_LH', ENG_AI_RH: 'L:DO328_OH_ENG_AI_RH',
  WSHLD_1: 'L:DO328_OH_WSHLD_1', WSHLD_2: 'L:DO328_OH_WSHLD_2', AIRFOIL_LH: 'L:DO328_OH_AIRFOIL_LH', AIRFOIL_RH: 'L:DO328_OH_AIRFOIL_RH',
  PROBES_1: 'L:DO328_OH_PROBES_1', PROBES_2: 'L:DO328_OH_PROBES_2', PROBES_STBY: 'L:DO328_OH_PROBES_STBY',
  /** AIRFOIL CYCLE selector: -1 = S(low), 0 = OFF, +1 = F(ast) */
  DEICE_CYCLE: 'L:DO328_OH_DEICE_CYCLE', DEICE_SINGLE: 'L:DO328_OH_DEICE_SINGLE',
  HORN_LH: 'L:DO328_OH_HORN_LH', HORN_RH: 'L:DO328_OH_HORN_RH',
  /** X-FEED selector: -1 = LH (LH engine fed from the RH tank group), 0 = OFF, +1 = RH (RH engine fed from the LH group) */
  FUEL_XFEED_SEL: 'L:DO328_OH_FUEL_XFEED_SEL',
  FUEL_AUTO_LH: 'L:DO328_OH_FUEL_AUTO_LH', FUEL_AUTO_RH: 'L:DO328_OH_FUEL_AUTO_RH',
  ELPMP_LH: 'L:DO328_OH_ELPMP_LH', ELPMP_RH: 'L:DO328_OH_ELPMP_RH', JETPMP_LH: 'L:DO328_OH_JETPMP_LH', JETPMP_RH: 'L:DO328_OH_JETPMP_RH',
  HYD_SYS_A: 'L:DO328_OH_HYD_SYS_A', HYD_SYS_B: 'L:DO328_OH_HYD_SYS_B', HYD_ALT_BRK: 'L:DO328_OH_HYD_ALT_BRK',
  /** HYD STBY pump selector: -1 = OFF, 0 = AUTO, +1 = CONT */
  HYD_STBY: 'L:DO328_OH_HYD_STBY',
} as const;
export type OhKey = keyof typeof OH;

/** Lamps (legend nodes) of the ELECTRIC panel. */
export const LT = {
  GEN_LH_FAIL: 'L:DO328_LT_GEN_LH_FAIL', GEN_LH_OFF: 'L:DO328_LT_GEN_LH_OFF',
  GEN_RH_FAIL: 'L:DO328_LT_GEN_RH_FAIL', GEN_RH_OFF: 'L:DO328_LT_GEN_RH_OFF',
  GEN_APU_FAIL: 'L:DO328_LT_GEN_APU_FAIL', GEN_APU_ON: 'L:DO328_LT_GEN_APU_ON',
  BAT_1_FAIL: 'L:DO328_LT_BAT_1_FAIL', BAT_1_OFF: 'L:DO328_LT_BAT_1_OFF',
  BAT_2_FAIL: 'L:DO328_LT_BAT_2_FAIL', BAT_2_OFF: 'L:DO328_LT_BAT_2_OFF',
  EXT_DC_AVAIL: 'L:DO328_LT_EXT_DC_AVAIL', EXT_DC_ON: 'L:DO328_LT_EXT_DC_ON',
  DC_TIE_OPEN: 'L:DO328_LT_DC_TIE_OPEN', DC_TIE_CLOSED: 'L:DO328_LT_DC_TIE_CLOSED',
  NONESS_1_OFF: 'L:DO328_LT_NONESS_1_OFF', NONESS_1_BAR: 'L:DO328_LT_NONESS_1_BAR',
  NONESS_2_OFF: 'L:DO328_LT_NONESS_2_OFF', NONESS_2_BAR: 'L:DO328_LT_NONESS_2_BAR',
  ESS_TRU: 'L:DO328_LT_ESS_TRU',
  ALT_LH_FAIL: 'L:DO328_LT_ALT_LH_FAIL', ALT_LH_OFF: 'L:DO328_LT_ALT_LH_OFF',
  ALT_RH_FAIL: 'L:DO328_LT_ALT_RH_FAIL', ALT_RH_OFF: 'L:DO328_LT_ALT_RH_OFF',
  AC_TIE_OPEN: 'L:DO328_LT_AC_TIE_OPEN', AC_TIE_CLOSED: 'L:DO328_LT_AC_TIE_CLOSED',
  EXT_AC_AVAIL: 'L:DO328_LT_EXT_AC_AVAIL', EXT_AC_ON: 'L:DO328_LT_EXT_AC_ON',
  INV_1_FAIL: 'L:DO328_LT_INV_1_FAIL', INV_1_OFF: 'L:DO328_LT_INV_1_OFF',
  INV_2_FAIL: 'L:DO328_LT_INV_2_FAIL', INV_2_OFF: 'L:DO328_LT_INV_2_OFF',
  /** APU panel (FCOM 49 'APU Control Panel'): MASTER 'ON' white, START 'READY' green (>= 94.5 % + 3-5 s) / 'START' white (to 50 %) */
  APU_MASTER_ON: 'L:DO328_LT_APU_MASTER_ON', APU_START_READY: 'L:DO328_LT_APU_START_READY', APU_START_START: 'L:DO328_LT_APU_START_START',
  // ---- ICE-PROTECTION / FUEL / HYD PWR panel (legend words as oh_sys.legend_spec; spaces -> '_')
  DETECTOR_TEST_FAIL: 'L:DO328_LT_DETECTOR_TEST_FAIL', DETECTOR_TEST_ICE: 'L:DO328_LT_DETECTOR_TEST_ICE',
  ENG_AI_LH_ON: 'L:DO328_LT_ENG_AI_LH_ON', ENG_AI_RH_ON: 'L:DO328_LT_ENG_AI_RH_ON',
  WSHLD_1_FAIL: 'L:DO328_LT_WSHLD_1_FAIL', WSHLD_1_OFF: 'L:DO328_LT_WSHLD_1_OFF',
  WSHLD_2_FAIL: 'L:DO328_LT_WSHLD_2_FAIL', WSHLD_2_OFF: 'L:DO328_LT_WSHLD_2_OFF',
  AIRFOIL_LH_BAR: 'L:DO328_LT_AIRFOIL_LH_BAR', AIRFOIL_LH_OFF: 'L:DO328_LT_AIRFOIL_LH_OFF',
  AIRFOIL_RH_BAR: 'L:DO328_LT_AIRFOIL_RH_BAR', AIRFOIL_RH_OFF: 'L:DO328_LT_AIRFOIL_RH_OFF',
  PROBES_1_FAIL: 'L:DO328_LT_PROBES_1_FAIL', PROBES_1_OFF: 'L:DO328_LT_PROBES_1_OFF',
  PROBES_2_FAIL: 'L:DO328_LT_PROBES_2_FAIL', PROBES_2_OFF: 'L:DO328_LT_PROBES_2_OFF',
  PROBES_STBY_FAIL: 'L:DO328_LT_PROBES_STBY_FAIL', PROBES_STBY_OFF: 'L:DO328_LT_PROBES_STBY_OFF',
  DEICE_SINGLE_ON: 'L:DO328_LT_DEICE_SINGLE_ON',
  HORN_LH_FAIL: 'L:DO328_LT_HORN_LH_FAIL', HORN_LH_ON: 'L:DO328_LT_HORN_LH_ON',
  HORN_RH_FAIL: 'L:DO328_LT_HORN_RH_FAIL', HORN_RH_ON: 'L:DO328_LT_HORN_RH_ON',
  FUEL_SOV_LH_OPEN: 'L:DO328_LT_FUEL_SOV_LH_OPEN', FUEL_SOV_LH_CLOSED: 'L:DO328_LT_FUEL_SOV_LH_CLOSED',
  FUEL_SOV_RH_OPEN: 'L:DO328_LT_FUEL_SOV_RH_OPEN', FUEL_SOV_RH_CLOSED: 'L:DO328_LT_FUEL_SOV_RH_CLOSED',
  FUEL_XFEED_OPEN: 'L:DO328_LT_FUEL_XFEED_OPEN', FUEL_XFEED_CLOSED: 'L:DO328_LT_FUEL_XFEED_CLOSED',
  FUEL_AUTO_LH_FAIL: 'L:DO328_LT_FUEL_AUTO_LH_FAIL', FUEL_AUTO_LH_OFF: 'L:DO328_LT_FUEL_AUTO_LH_OFF',
  FUEL_AUTO_RH_FAIL: 'L:DO328_LT_FUEL_AUTO_RH_FAIL', FUEL_AUTO_RH_OFF: 'L:DO328_LT_FUEL_AUTO_RH_OFF',
  ELPMP_LH_FAIL: 'L:DO328_LT_ELPMP_LH_FAIL', ELPMP_LH_ON: 'L:DO328_LT_ELPMP_LH_ON',
  ELPMP_RH_FAIL: 'L:DO328_LT_ELPMP_RH_FAIL', ELPMP_RH_ON: 'L:DO328_LT_ELPMP_RH_ON',
  JETPMP_LH_FAIL: 'L:DO328_LT_JETPMP_LH_FAIL', JETPMP_LH_OFF: 'L:DO328_LT_JETPMP_LH_OFF',
  JETPMP_RH_FAIL: 'L:DO328_LT_JETPMP_RH_FAIL', JETPMP_RH_OFF: 'L:DO328_LT_JETPMP_RH_OFF',
  HYD_SYS_A_OFF: 'L:DO328_LT_HYD_SYS_A_OFF', HYD_SYS_B_OFF: 'L:DO328_LT_HYD_SYS_B_OFF', HYD_ALT_BRK: 'L:DO328_LT_HYD_ALT_BRK_ALT_BRK',
  /** DC GPU panel 25VE (outside, nose): NOT USED (aircraft power not on) */
  EXT_PANEL_NOT_USED: 'L:DO328_LT_EXTPNL_NOT_USED',
} as const;

/** Failure injection (EFB debug page). */
export const FAIL = {
  GEN_LH: 'L:DO328_FAIL_GEN_LH', GEN_RH: 'L:DO328_FAIL_GEN_RH', GEN_APU: 'L:DO328_FAIL_GEN_APU',
  ALT_LH: 'L:DO328_FAIL_ALT_LH', ALT_RH: 'L:DO328_FAIL_ALT_RH',
  INV_1: 'L:DO328_FAIL_INV_1', INV_2: 'L:DO328_FAIL_INV_2',
  BAT_1: 'L:DO328_FAIL_BAT_1', BAT_2: 'L:DO328_FAIL_BAT_2',
  TRU: 'L:DO328_FAIL_TRU',
  APU: 'L:DO328_FAIL_APU',                                     // no light-off on start / automatic shutdown when running
  // systems pass 3
  ICE_DET: 'L:DO328_FAIL_ICE_DET', WSHLD_1: 'L:DO328_FAIL_WSHLD_1', WSHLD_2: 'L:DO328_FAIL_WSHLD_2',
  PROBE_1: 'L:DO328_FAIL_PROBE_1', PROBE_2: 'L:DO328_FAIL_PROBE_2', PROBE_STBY: 'L:DO328_FAIL_PROBE_STBY',
  HORN_LH: 'L:DO328_FAIL_HORN_LH', HORN_RH: 'L:DO328_FAIL_HORN_RH', DEICE: 'L:DO328_FAIL_DEICE',   // DEICE: boots do not inflate
  ELPMP_LH: 'L:DO328_FAIL_ELPMP_LH', ELPMP_RH: 'L:DO328_FAIL_ELPMP_RH', JETPMP_LH: 'L:DO328_FAIL_JETPMP_LH', JETPMP_RH: 'L:DO328_FAIL_JETPMP_RH',
  XFEED: 'L:DO328_FAIL_XFEED',                                 // cross-feed valve stuck
  REFUEL_VLV_L: 'L:DO328_FAIL_REFUEL_VLV_L', REFUEL_VLV_R: 'L:DO328_FAIL_REFUEL_VLV_R',   // v0.51: refuel valve fails its test (HI LEVEL flashes)
  // v0.54 fuel quantity gauging: signal processor, one capacitance unit, water contamination, outer-tank low-level sensor
  FQ_PROC_L: 'L:DO328_FAIL_FQ_PROC_L', FQ_PROC_R: 'L:DO328_FAIL_FQ_PROC_R', FQ_UNIT_L: 'L:DO328_FAIL_FQ_UNIT_L', FQ_UNIT_R: 'L:DO328_FAIL_FQ_UNIT_R',
  FUEL_CONTAM_L: 'L:DO328_FAIL_FUEL_CONTAM_L', FUEL_CONTAM_R: 'L:DO328_FAIL_FUEL_CONTAM_R',
  FUEL_LOWSNS_L: 'L:DO328_FAIL_FUEL_LOWSNS_L', FUEL_LOWSNS_R: 'L:DO328_FAIL_FUEL_LOWSNS_R',
  HYD_A: 'L:DO328_FAIL_HYD_A', HYD_B: 'L:DO328_FAIL_HYD_B', HYD_STBY: 'L:DO328_FAIL_HYD_STBY',   // pump failures
  // v3 overhead completion: fire / overheat (in addition to the sim's own ENG ON FIRE), detector loop faults, fans, packs
  FIRE_LH: 'L:DO328_FAIL_FIRE_LH', FIRE_RH: 'L:DO328_FAIL_FIRE_RH', FIRE_APU: 'L:DO328_FAIL_FIRE_APU', FIRE_CARGO: 'L:DO328_FAIL_FIRE_CARGO',
  LOOP_LH: 'L:DO328_FAIL_LOOP_LH', LOOP_RH: 'L:DO328_FAIL_LOOP_RH', LOOP_APU: 'L:DO328_FAIL_LOOP_APU', LOOP_CARGO: 'L:DO328_FAIL_LOOP_CARGO',
  FAN_EFIS: 'L:DO328_FAIL_FAN_EFIS', FAN_AVIONIC: 'L:DO328_FAIL_FAN_AVIONIC', PACK_LH: 'L:DO328_FAIL_PACK_LH', PACK_RH: 'L:DO328_FAIL_PACK_RH',
  START_LH: 'L:DO328_FAIL_START_LH', START_RH: 'L:DO328_FAIL_START_RH',       // start (ATS) valve stuck closed
  AOA_L: 'L:DO328_FAIL_AOA_L', AOA_R: 'L:DO328_FAIL_AOA_R',                  // v0.29: AOA probe failed (data invalid)
  // v0.47 Failures app (shared/Failures.ts catalogue, systems/FailLogic.ts scheduler)
  FLAMEOUT_LH: 'L:DO328_FAIL_FLAMEOUT_LH', FLAMEOUT_RH: 'L:DO328_FAIL_FLAMEOUT_RH',   // fuel interruption: fuel SOV held shut until the lever reaches CUT OFF (airstart)
  ENG_LH: 'L:DO328_FAIL_ENG_LH', ENG_RH: 'L:DO328_FAIL_ENG_RH',                       // engine failure (no relight): the sim's own engine failure
  STALL_LH: 'L:DO328_FAIL_STALL_LH', STALL_RH: 'L:DO328_FAIL_STALL_RH',               // v1.83 compressor stall (FadecLogic: surges above ~MAX CRUISE)
  ADC_1: 'L:DO328_FAIL_ADC_1', ADC_2: 'L:DO328_FAIL_ADC_2',                           // MADC: speed / altitude / VS flagged on the PFDs it feeds
  AHRS_1: 'L:DO328_FAIL_AHRS_1', AHRS_2: 'L:DO328_FAIL_AHRS_2',                       // AHRS: attitude / heading flagged on the PFDs it feeds
  CPCS: 'L:DO328_FAIL_CPCS',                                                          // pressurization controller AUTO channel
  CAB_LEAK: 'L:DO328_FAIL_CAB_LEAK',                                                  // 1 slow decompression, 2 rapid
  BLEED_LEAK_LH: 'L:DO328_FAIL_BLEED_LEAK_LH', BLEED_LEAK_RH: 'L:DO328_FAIL_BLEED_LEAK_RH',
  FLAPS: 'L:DO328_FAIL_FLAPS',                                                        // flap control unit: flaps stay where they are
  GEAR_EXT: 'L:DO328_FAIL_GEAR_EXT', GEAR_RET: 'L:DO328_FAIL_GEAR_RET',               // gear will not extend (normal) / retract
  // v0.50 air systems pass 2
  PRECOOL_LH: 'L:DO328_FAIL_PRECOOL_LH', PRECOOL_RH: 'L:DO328_FAIL_PRECOOL_RH',       // precooler / temperature control: duct overheats at power
  REG_LH: 'L:DO328_FAIL_REG_LH', REG_RH: 'L:DO328_FAIL_REG_RH',                       // PRSOV pressure regulation lost: duct overpressure
  MDSOV_LH: 'L:DO328_FAIL_MDSOV_LH', MDSOV_RH: 'L:DO328_FAIL_MDSOV_RH',               // main-duct PRSOV stuck closed
  XBLEED_STUCK: 'L:DO328_FAIL_XBLEED_STUCK',                                          // X-BLEED valve stuck where it is
  APU_BLEED_LEAK: 'L:DO328_FAIL_APU_BLEED_LEAK',
  HX_FAN_LH: 'L:DO328_FAIL_HX_FAN_LH', HX_FAN_RH: 'L:DO328_FAIL_HX_FAN_RH',
  REC_FAN_FWD: 'L:DO328_FAIL_REC_FAN_FWD', REC_FAN_AFT: 'L:DO328_FAIL_REC_FAN_AFT',
  TCV_CAB: 'L:DO328_FAIL_TCV_CAB', TCV_CKP: 'L:DO328_FAIL_TCV_CKP',                   // temperature control valve stuck open (hot)
  CPCS_BACKUP: 'L:DO328_FAIL_CPCS_BACKUP',                                            // backup cabin pressure module drifts
  OXY_VALVE: 'L:DO328_FAIL_OXY_VALVE',                                                // oxygen bottle shut-off valve closed
  OXY_SENS_1: 'L:DO328_FAIL_OXY_SENS_1', OXY_SENS_2: 'L:DO328_FAIL_OXY_SENS_2',       // quantity transducer
  OXY_LEAK: 'L:DO328_FAIL_OXY_LEAK',                                                  // crew line leak (crew pressure low, bottles drain)
  OXY_ALT_SW: 'L:DO328_FAIL_OXY_ALT_SW',                                              // altitude switch: no automatic mask drop
  // v0.53 gear / hydraulics pass (shared/Failures.ts 'Hydraulics' / 'Landing Gear')
  HYD_LEAK_A: 'L:DO328_FAIL_HYD_LEAK_A', HYD_LEAK_B: 'L:DO328_FAIL_HYD_LEAK_B',       // external leak: reservoir drains while pressurised (1 slow, 2 fast)
  HYD_OVHT_A: 'L:DO328_FAIL_HYD_OVHT_A', HYD_OVHT_B: 'L:DO328_FAIL_HYD_OVHT_B',       // AC pump motor overheats (PMP OVHT, TEMP HIGH)
  HYD_HIGH_A: 'L:DO328_FAIL_HYD_HIGH_A', HYD_HIGH_B: 'L:DO328_FAIL_HYD_HIGH_B',       // pump compensator: pressure rises to the relief valve
  HYD_QTY_A: 'L:DO328_FAIL_HYD_QTY_A', HYD_QTY_B: 'L:DO328_FAIL_HYD_QTY_B',           // reservoir level sensor (QTY FAIL)
  BRK_COV: 'L:DO328_FAIL_BRK_COV',                                                    // brake change-over valve stuck where it is
  BRK_XDCR: 'L:DO328_FAIL_BRK_XDCR',                                                  // brake supply pressure transducer (BRK COV FAIL)
  ASKID_NORM: 'L:DO328_FAIL_ASKID_NORM', ASKID_ALT: 'L:DO328_FAIL_ASKID_ALT',         // anti-skid control unit (1 = one wheel DEGR, 2 = FAIL)
  EP_ACCU: 'L:DO328_FAIL_EP_ACCU',                                                    // emergency / park brake accumulator loses its charge
  BRK_TEMP: 'L:DO328_FAIL_BRK_TEMP',                                                  // brake temperature monitoring (BTMS) - all four invalid
  NWS: 'L:DO328_FAIL_NWS', NWS_BYPASS: 'L:DO328_FAIL_NWS_BYPASS',                     // NWS control unit (castors) / bypass valve stuck in steering
} as const;
export type FailKey = keyof typeof FAIL;
/** v0.47: lever positions drawn by the model (the sim's handle can lag behind the lever while a failure holds the surfaces) */
export const LEVER = { FLAP: 'L:DO328_FLAP_LEVER', GEAR: 'L:DO328_GEAR_LEVER' } as const;

/** Published state. */
export const ELEC = {
  DCV_1: 'L:DO328_ELEC_DCV_1', DCV_2: 'L:DO328_ELEC_DCV_2',   // overhead DC voltmeters 21PX / 20PX (MAIN BUS 1 / 2), 0 when unpowered
  HOST_ALIVE: 'L:DO328_ELEC_HOST_ALIVE',                       // systems host heartbeat (seconds since load)
  TIE_AUTO: 'L:DO328_ELEC_TIE_AUTO',                           // BPCU closed the tie automatically
  ESS_SRC: 'L:DO328_ELEC_ESS_SRC',                             // 0 none, 1 MAIN 1 (10PP-A), 2 MAIN 2 (10PP-B), 3 TRU
  LAMP_TEST: 'L:DO328_LAMP_TEST',                              // annunciator test: overhead LAMP TEST held (LightLogic) or the EFB chip
  LAMP_TEST_EFB: 'L:DO328_LAMP_TEST_EFB',                      // EFB lamp-test chip (LightLogic ORs it in)
} as const;

/** EFB (iPad) settings.  Brightness 0..100 = slider position; the page dims itself below the screen material's emissive scale. */
export const EFB = {
  BRT_L: 'L:DO328_EFB_BRT_L', BRT_R: 'L:DO328_EFB_BRT_R',
} as const;

/** APU model state (ApuLogic.ts) for the EFB / EICAS / other systems. */
export const APU = {
  N: 'L:DO328_APU_N',                // % RPM
  EGT: 'L:DO328_APU_EGT',            // deg C
  STATE: 'L:DO328_APU_STATE',        // 0 off, 1 starting, 2 running, 3 shutting down
  AVAIL: 'L:DO328_APU_AVAIL',        // ECU 'ready' (>= 94.5 % + ignition-off delay): READY light, APU BLEED AVAIL, generator
  FUEL_SOV: 'L:DO328_APU_FUEL_SOV',  // APU fuel shut-off valve open (MASTER, HOT BUS 7PP)
  STARTER: 'L:DO328_APU_STARTER',    // starter/generator in start mode (0-50 %)
  FAULT: 'L:DO328_APU_FAULT',        // 0 none, 1 no light-off (start aborted), 2 automatic shutdown (failure)
  /** EICAS pass: ECU fault cause for the APU page boxes: 0 none, 1 OVERSPEED, 2 OVERTEMP EGT, 3 OVERCURRENT ECU, 4 OIL PRESS LOW,
   *  5 OIL TEMP HIGH (FAIL.APU value 1..5 picks the cause; 1 = OVERTEMP EGT for the old on/off injection) */
  CAUSE: 'L:DO328_APU_CAUSE',
  /** limit exceeded in flight without shutdown (APU LIMIT EXCEED): F-APU p2 - only an overspeed shuts the APU down in flight */
  LIMIT: 'L:DO328_APU_LIMIT',
} as const;

/** Ice protection state (IceLogic.ts). */
export const ICE = {
  SIGNAL: 'L:DO328_ICE_SIGNAL',          // ICE light signal (detector: 60 s per detection)
  DETECTED: 'L:DO328_ICE_DETECTED',      // blue ICE DETECTED message (held 5 min after the last detection)
  DET_UNPWR: 'L:DO328_ICE_DET_UNPWR',    // v0.22: detector without its 115 VAC BUS 1 supply / CB E19 while the ESS BUS is up (-> ICE DETECTOR FAIL)
  CONDITIONS: 'L:DO328_ICE_CONDITIONS',  // icing conditions at the detector probe (debug)
  TEST: 'L:DO328_ICE_TEST',              // detector test running
  ENG_AI_L: 'L:DO328_ICE_ENG_AI_L', ENG_AI_R: 'L:DO328_ICE_ENG_AI_R',          // nacelle / intake anti-ice valves open
  WSHLD_1: 'L:DO328_ICE_WSHLD_1', WSHLD_2: 'L:DO328_ICE_WSHLD_2',              // heating
  PROBE_1: 'L:DO328_ICE_PROBE_1', PROBE_2: 'L:DO328_ICE_PROBE_2', PROBE_S: 'L:DO328_ICE_PROBE_S',
  HORN_L: 'L:DO328_ICE_HORN_L', HORN_R: 'L:DO328_ICE_HORN_R',
  BLEED_L: 'L:DO328_ICE_BLEED_L', BLEED_R: 'L:DO328_ICE_BLEED_R',              // de-ice bleed SOV open
  BLEED_P: 'L:DO328_ICE_BLEED_P',        // de-ice bleed pressure available (0 none, 1 LH, 2 RH, 3 both)
  MODE: 'L:DO328_ICE_MODE',              // airfoil de-icer: 0 OFF, 1 SLOW, 2 FAST, 3 SINGLE
  STEP: 'L:DO328_ICE_STEP',              // boot group inflating 1..5 (0 none): OSW, stab 1, stab 2, MSW + pylon, ISW + pylon
  CYCLE_T: 'L:DO328_ICE_CYCLE_T',        // seconds into the current de-icing period
  BOOTS_FAIL: 'L:DO328_ICE_BOOTS_FAIL',  // AIRFOIL DEICE FAIL (a group did not inflate)
} as const;

/** Fuel feed state (FuelLogic.ts). */
export const FUEL = {
  ELPMP_L: 'L:DO328_FUEL_ELPMP_L', ELPMP_R: 'L:DO328_FUEL_ELPMP_R',            // electrical booster pump running
  JET_P_L: 'L:DO328_FUEL_JET_P_L', JET_P_R: 'L:DO328_FUEL_JET_P_R',            // jet pump outlet pressure, psi
  XFEED_POS: 'L:DO328_FUEL_XFEED_POS',   // cross-feed valve 0 closed .. 1 open
  XFEED_FAIL: 'L:DO328_FUEL_XFEED_FAIL', // valve not at the selected position 5 s after selection
  SEL_1: 'L:DO328_FUEL_SEL_1', SEL_2: 'L:DO328_FUEL_SEL_2',                    // sim fuel tank selector sent (1 all, 2 left, 3 right)
  LOW_L: 'L:DO328_FUEL_LOW_L', LOW_R: 'L:DO328_FUEL_LOW_R',                    // low level (< 530 lb per wing)
  // v0.51 fuel pass (TankLogic / RefuelLogic): tank split per wing (lb) and the refuel preselect
  Q_FEED_L: 'L:DO328_FUEL_Q_FEED_L', Q_OUTER_L: 'L:DO328_FUEL_Q_OUTER_L', Q_INNER_L: 'L:DO328_FUEL_Q_INNER_L',
  Q_FEED_R: 'L:DO328_FUEL_Q_FEED_R', Q_OUTER_R: 'L:DO328_FUEL_Q_OUTER_R', Q_INNER_R: 'L:DO328_FUEL_Q_INNER_R',
  PRESEL: 'L:DO328_FUEL_PRESEL',         // refuel preselect, total lb on board (0 = none: FUEL page dashes)
  CALC_L: 'L:DO328_FUEL_CALC_L', CALC_R: 'L:DO328_FUEL_CALC_R',   // calculated wing quantity: gauged at engine start minus fuel used (F-FU p23)
  USED_REF_1: 'L:DO328_FUEL_USED_REF_1', USED_REF_2: 'L:DO328_FUEL_USED_REF_2',   // FUEL SET > RESET USED: sim fuel used at the reset, lb
  SHOW_CALC: 'L:DO328_FUEL_SHOW_CALC',   // FUEL SET > ACTUAL / CALC: 1 = the FUEL page shows the calculated quantities (amber 'C')
  // v0.54 fuel quantity gauging (FqLogic): bits 1 = LH wing, 2 = RH wing
  QTY_FAIL: 'L:DO328_FUEL_QTY_FAIL',     // gauging failed (processor fault or no ARINC data for 5 s) -> L / R FUEL QTY FAIL
  QTY_ACCUR: 'L:DO328_FUEL_QTY_ACCUR',   // a quantity unit failed / contamination: accuracy attitude-sensitive -> L / R FUEL QTY ACCUR
  CONTAM: 'L:DO328_FUEL_CONTAM',         // water contamination -> L / R FUEL CONTAMIN
  LOW_FAIL: 'L:DO328_FUEL_LOW_FAIL',     // outer-tank low-level sensor failed -> L / R FUEL LOW FAIL (LEVEL LOW and the ELPMP low-level start lost)
  FQ_L: 'L:DO328_FUEL_FQ_L', FQ_R: 'L:DO328_FUEL_FQ_R',                        // wing quantity as the EICAS shows it, lb (gauged or calculated)
  FQ_MODE_L: 'L:DO328_FUEL_FQ_MODE_L', FQ_MODE_R: 'L:DO328_FUEL_FQ_MODE_R',    // 0 gauged (white), 1 amber dashes, 2 calculated (amber 'C')
  FQ_GAUGE_L: 'L:DO328_FUEL_FQ_GAUGE_L', FQ_GAUGE_R: 'L:DO328_FUEL_FQ_GAUGE_R', // the processor's own reading, lb (-1 = processor failed / no data)
  MAN_L: 'L:DO328_FUEL_MAN_L', MAN_R: 'L:DO328_FUEL_MAN_R',                    // FUEL SET LMAN / RMAN entry: lb + 1 (0 = none)
  MAN_OK: 'L:DO328_FUEL_MAN_OK',         // LMAN / RMAN available (gauging failed before that engine's start)
} as const;

/** Hydraulic state (HydLogic.ts). */
export const HYD = {
  // v0.53: P_A / P_B = indicated system pressure (transducer: sim pressure + relief-valve / compensator effects the sim does not make);
  // P_BRK = the emergency / park brake accumulator (BrakeLogic's own model, charged from system B through its check valve)
  P_A: 'L:DO328_HYD_P_A', P_B: 'L:DO328_HYD_P_B', P_BRK: 'L:DO328_HYD_P_BRK',  // psi
  PMP_A: 'L:DO328_HYD_PMP_A', PMP_B: 'L:DO328_HYD_PMP_B',                      // AC pump commanded and powered
  PMP_A_SRC: 'L:DO328_HYD_PMP_A_SRC', PMP_B_SRC: 'L:DO328_HYD_PMP_B_SRC',      // supplying AC bus (0 none, 1, 2)
  STBY: 'L:DO328_HYD_STBY',              // DC standby pump running
  ALT_BRK: 'L:DO328_HYD_ALT_BRK',        // 0 normal (B), 1 alternate selected (BRK COV), 2 automatic change-over (B < 2300 psi)
  PMP_A_FAIL: 'L:DO328_HYD_PMP_A_FAIL', PMP_B_FAIL: 'L:DO328_HYD_PMP_B_FAIL', STBY_FAIL: 'L:DO328_HYD_STBY_FAIL',
  // v0.53 gear / hydraulics pass (HydLogic.ts)
  P_A_INOP: 'L:DO328_HYD_P_A_INOP', P_B_INOP: 'L:DO328_HYD_P_B_INOP',          // pressure transducer invalid (IND CB pulled / failed)
  P_A_SYS: 'L:DO328_HYD_P_A_SYS', P_B_SYS: 'L:DO328_HYD_P_B_SYS',              // v0.53: real system pressure (consumers' pressure switches, not the gauge)
  T_A: 'L:DO328_HYD_T_A', T_B: 'L:DO328_HYD_T_B',                              // fluid temperature (case drain), deg C
  RES_A: 'L:DO328_HYD_RES_A', RES_B: 'L:DO328_HYD_RES_B',                      // reservoir: 0 normal, 1 QTY LOW, 2 QTY FAIL
  QTY_A: 'L:DO328_HYD_QTY_A', QTY_B: 'L:DO328_HYD_QTY_B',                      // reservoir content, litres (no cockpit gauge - EFB / sight glass)
  PMP_OVHT: 'L:DO328_HYD_PMP_OVHT',                                            // AC pump motor thermal switch: bit 1 = A, bit 2 = B
  TEMP_HIGH: 'L:DO328_HYD_TEMP_HIGH',                                          // TEMP HIGH (CAS): bit 1 = A, bit 2 = B
  STBY_ST: 'L:DO328_HYD_STBY_ST',                                              // HYDR page STBY box: 0 OFF, 1 STBY, 2 ON, 3 CONT, 4 FAIL
  COV: 'L:DO328_HYD_COV',                                                      // brake change-over valve: 0 normal (B), 1 alternate (A)
  COV_FAIL: 'L:DO328_HYD_BRK_COV_FAIL',                                        // valve position unknown (supply pressures agree)
  SUP_NORM: 'L:DO328_HYD_SUP_NORM', SUP_ALT: 'L:DO328_HYD_SUP_ALT',            // brake supply transducers, psi
  BRK_MON: 'L:DO328_HYD_BRK_MON',                                              // bits: 1 ALT BRK ON, 2 ALT BRK FAIL, 4 NORM BRK FAIL, 8 BRK COV FAIL
} as const;

/** v0.53 landing gear, brakes and nosewheel steering (GearLogic.ts, BrakeLogic.ts, NwsLogic.ts; specs sys/ref/gear_spec.md, msfs_gear.md). */
export const GEARX = {
  REQ: 'L:DO328_GEAR_REQ',                 // model / EFB: 1 = lever toggle request, 2 = UP, 3 = DN (the host takes it and clears it)
  EMG: 'L:DO328_LDG_EMG',                  // LDG EMG handle: 0 stowed, 1 pulled into the detent (emergency extension)
  SEL: 'L:DO328_GEAR_SEL',                 // PSEU selector valve: 0 neutral, 1 UP solenoid, 2 DN solenoid, 3 emergency extension (B)
  LOCKED: 'L:DO328_GEAR_LEVER_LOCKED',     // lever lock solenoid holding the lever down (WOW)
  EMG_T: 'L:DO328_GEAR_EMG_T',             // emergency extension: seconds since the uplocks were released (-1 = not running)
} as const;
export const BRK = {
  PBRK: 'L:DO328_PBRK_LEVER',              // EMERG / PARK BRAKE lever: 0 OFF .. 1 MAX (proportional), 2 = PARK (detent)
  PBRK_REQ: 'L:DO328_PBRK_REQ',            // model / key: 1 = toggle PARK, 2 = lever aft one step, 3 = forward one step, 4 = OFF
  EP_ON: 'L:DO328_BRK_EP_ON',              // E/P-BRK ON: lever set and the park brake pressure switch made
  ASKID_NORM: 'L:DO328_BRK_ASKID_NORM', ASKID_ALT: 'L:DO328_BRK_ASKID_ALT',   // anti-skid: 0 ok, 1 DEGR, 2 FAIL (incl. 2 s power-up)
  ASKID_ACT: 'L:DO328_BRK_ASKID_ACT',      // anti-skid of the selected brake system available (the sim's anti-skid follows it)
  K: 'L:DO328_BRK_K',                      // pedal brake effectiveness 0..1 (selected supply pressure, touchdown protection)
  T_FAIL: 'L:DO328_BRK_T_FAIL', MAINT: 'L:DO328_BRK_MAINT',   // BTMS invalid bits (1 LOB 2 LIB 4 RIB 8 ROB); latched > 415 C
} as const;
export const NWS = {
  OFF: 'L:DO328_NWS_OFF',                  // NWS switch-light (main panel): 1 = pushed in = OFF (bypass, castors)
  HIGH: 'L:DO328_NWS_HIGH',                // NWS HIGH switch-light (pedestal): 1 = HIGH (tiller enabled)
  DISC: 'L:DO328_NWS_PEDAL_DISC',          // tiller knob held: pedal steering disconnected
  ON: 'L:DO328_GEAR_NWS_ON',               // NWS engaged (switch on and the ECU powered)
  FAIL: 'L:DO328_GEAR_NWS_FAIL',           // bit 1 = NWS FAIL, bit 2 = NWS BYPASS FAIL
  ACTIVE: 'L:DO328_NWS_ACTIVE',            // steering active (NLG on the ground 0.5 s, pressure, ...)
  MAX: 'L:DO328_NWS_MAX_DEG',              // nosewheel authority now, deg
  LT_NWS: 'L:DO328_LT_NWS', LT_OFF: 'L:DO328_LT_NWS_OFF', LT_HIGH: 'L:DO328_LT_NWS_HIGH',   // switch-light captions
  FULL: 'L:DO328_NWS_FULL',               // v0.60: 1 = EFB 'Pedals 60°' (runtime truth; the EFB writes it, NwsLogic reads it)
  CFG: 'DO328_NWS_CFG',                    // DataStorage: 'real' (pedals 10 deg, tiller 60 deg with NWS HIGH) | 'full' (pedals 60 deg)
} as const;

// ---------------------------------------------------------------------------------------------------- v3: overhead completion
/** Fire protection state (FireLogic.ts).  Zones: LH, RH (engines), APU, CARGO. */
export const FIRE = {
  WARN_LH: 'L:DO328_FIRE_WARN_LH', WARN_RH: 'L:DO328_FIRE_WARN_RH', WARN_APU: 'L:DO328_FIRE_WARN_APU', WARN_CARGO: 'L:DO328_FIRE_WARN_CARGO',
  ARM_LH: 'L:DO328_FIRE_ARM_LH', ARM_RH: 'L:DO328_FIRE_ARM_RH', ARM_APU: 'L:DO328_FIRE_ARM_APU', ARM_CARGO: 'L:DO328_FIRE_ARM_CARGO',   // fire button OUT
  LATCH_LH: 'L:DO328_FIRE_LATCH_LH', LATCH_RH: 'L:DO328_FIRE_LATCH_RH',    // fuel SOV / GEN / ALT / bleed held off until the engine has stopped
  BTL: 'L:DO328_FIRE_BTL',               // discharged bottles bit mask: 1 LH1, 2 LH2, 4 RH1, 8 RH2, 16 APU, 32 CARGO HR, 64 CARGO metered
  MASTER_WARN: 'L:DO328_FIRE_MASTER_WARN', BELL: 'L:DO328_FIRE_BELL',     // fire warning active / fire bell sounding (no sound yet)
  RECHARGE: 'L:DO328_FIRE_RECHARGE',     // EFB command: refill all bottles
} as const;

/** Engine start / ignition state (EngLogic.ts), index 1 = LH, 2 = RH. */
export const ENG = {
  START_L: 'L:DO328_ENG_START_L', START_R: 'L:DO328_ENG_START_R',          // 0 idle, 1 cranking (ATS valve open), 2 light-up (fuel + ign), 3 vent
  IGN_L: 'L:DO328_ENG_IGN_L', IGN_R: 'L:DO328_ENG_IGN_R',                  // igniters: bit 1 IG1, bit 2 IG2
  ATS_L: 'L:DO328_ENG_ATS_L', ATS_R: 'L:DO328_ENG_ATS_R',                  // start valve open
  START_P: 'L:DO328_ENG_START_P',        // starting air pressure, psig (APU / external / cross-bleed duct)
  // v0.26b FADEC (FadecLogic.ts): the thrust lever is virtual (throttle key events intercepted); GENERAL ENG THROTTLE LEVER POSITION
  // is now the FADEC's command to the sim engine, NOT the lever - lever-angle logic reads these
  TLA_1: 'L:DO328_TLA_1', TLA_2: 'L:DO328_TLA_2',                          // thrust lever, % of travel IDLE (0) .. TAKE OFF (100)
  FLOOR_1: 'L:DO328_FADEC_FLOOR_1', FLOOR_2: 'L:DO328_FADEC_FLOOR_2',      // flight-idle throttle floor, % (diagnostic)
  N1TGT_1: 'L:DO328_FADEC_N1TGT_1', N1TGT_2: 'L:DO328_FADEC_N1TGT_2',      // v0.85c FADEC N1 target in flight, % (rating schedule; diagnostic)
  ITT_ADD_1: 'L:DO328_ENG_ITT_ADD_1', ITT_ADD_2: 'L:DO328_ENG_ITT_ADD_2',  // v1.83 compressor stall: deg C added to the sim's ITT on the EICAS
  STALL_1: 'L:DO328_ENG_STALL_1', STALL_2: 'L:DO328_ENG_STALL_2',          // v1.83 compressor stall state: 0 none, 1 stall-prone (failed), 2 surging
  SND_STALL_1: 'L:DO328_SND_ENG_STALL_1', SND_STALL_2: 'L:DO328_SND_ENG_STALL_2',   // v1.83 surge bang (sound.xml one-shot, ~0.6 s)
  GUST_LOCK: 'L:DO328_GUST_LOCK',        // v0.40 gust lock lever (make_cfg quad_components): 1 = ON, holds both thrust levers at IDLE
} as const;

/** v0.29 stall warning and prevention (SpsLogic.ts; TMJ 27 6, TMJ 31 10.1, QRH). */
export const SPS = {
  SHAKER_L: 'L:DO328_SPS_SHAKER_L', SHAKER_R: 'L:DO328_SPS_SHAKER_R',    // stick shaker running (captain / F/O column)
  PUSHER: 'L:DO328_SPS_PUSHER', ARMED: 'L:DO328_SPS_PUSHER_ARMED',        // pusher driving the elevators / armed
  FAULT: 'L:DO328_SPS_FAULT',            // bits 1 L SHAKER FAIL, 2 R SHAKER FAIL, 4 PUSHER FAIL, 8 L AOA FAIL, 16 R AOA FAIL (CasLogic)
  VSW_1: 'L:DO328_SPS_VSW_1', VSW_2: 'L:DO328_SPS_VSW_2',                // low speed awareness: shaker speed, KIAS (PFD 1 / 2), 0 = no band
  PUSHER_BTN: 'L:DO328_PUSHER_OFF',      // pedestal PUSHER button: 1 = OFF (disarmed)
  PUSHER_OFF_LT: 'L:DO328_LT_PUSHER_OFF',  // its white OFF legend
  TEST_L: 'L:DO328_STALL_TEST_L', TEST_R: 'L:DO328_STALL_TEST_R',        // pedestal STALL WARN TEST LH / RH: 1 while pressed, 2 latched (right click)
  AOA_SHK: 'L:DO328_SPS_AOA_SHK', AOA_PSH: 'L:DO328_SPS_AOA_PSH',        // present thresholds, deg (diagnostic)
} as const;

/** v0.31 (cockpit pass): annunciator lamps for the model (lit twins) and their brightness. */
export const ANN = {
  BRT: 'L:DO328_ANN_BRT',                // lit-legend brightness for the model's EmissiveFactor (LightLogic): 0.08 NIGHT .. 0.15-1.0 DAY
  rwp: (key: string): string => `L:DO328_RWP_${key}`,   // red warning panel lamp (TMJ 31 Fig. 42), key = CasTable key without 'RWP_'
  MW: 'L:DO328_LT_MW', MC: 'L:DO328_LT_MC',              // glareshield WARN / CAUTN lamps (CAS MW / MC or lamp test, powered)
  FLAPS_OVRD: 'L:DO328_GPWS_FLAP_OVRD',  // FLAPS OVR switch-light selected (GPWS flap override, latching; Egpws: landing flaps)
  FLAPS_OVR_LT: 'L:DO328_LT_FLAPS_OVR',  // its legend lamp
  GSP_OFF_LT: 'L:DO328_LT_GSP_OFF',      // GND SPOIL button OFF caption (GndSpoilerLogic)
  GSP_MAN_LT: 'L:DO328_LT_GSP_MAN',      // MAN DEPLOY caption (relay 33CS: button in, system on, WOW)
} as const;

/** Thrust lever angle (TMJ 76 Fig. 6: IDLE 8 deg, MAX CRUISE 44, MAX CLIMB 52, TAKE OFF 70; cut-off gate ~0-2) <-> lever %. */
export const tlaDeg = (pct: number): number => 8 + 0.62 * pct;
export const tlaPct = (deg: number): number => (deg - 8) / 0.62;

/** Lights / signs state (LightLogic.ts). */
export const LTS = {
  CKP_TIMER: 'L:DO328_LTS_CKP_TIMER',    // seconds left on the cockpit dome timer
  EMG: 'L:DO328_LTS_EMG',                // emergency lights on
  EMG_T: 'L:DO328_LTS_EMG_T',            // emergency battery time used, s (10 min)
  SEATBELT: 'L:DO328_LTS_SEATBELT', NOSMOKING: 'L:DO328_LTS_NOSMOKING',
  NIGHT: 'L:DO328_LTS_NIGHT',            // annunciators dimmed (ANNUN NIGHT)
  WIPER_L: 'L:DO328_LTS_WIPER_L', WIPER_R: 'L:DO328_LTS_WIPER_R',          // wiper arm angle 0..1 (0 = parked)
  // v0.43 cockpit lighting: integral-lighting circuit levels 0..1 (EmissiveFactor of the lit lettering nodes, msfs_export ILT)
  ILT_OVERH: 'L:DO328_ILT_OVERH', ILT_INSTR: 'L:DO328_ILT_INSTR', ILT_PED: 'L:DO328_ILT_PED', ILT_STBY: 'L:DO328_ILT_STBY',
  // light-source levels 0..1 (lit lenses) and the fixture knobs 0..100 (reading-light ring, console-light potentiometer)
  FLOOD: 'L:DO328_LTS_FLOOD', PEDLT: 'L:DO328_LTS_PEDLT', RDL_L: 'L:DO328_LTS_RDL_L', RDL_R: 'L:DO328_LTS_RDL_R',
  CONS_L: 'L:DO328_LTS_CONS_L', CONS_R: 'L:DO328_LTS_CONS_R', DOME_CKP: 'L:DO328_LTS_DOME_CKP',
  RDL_KNOB_L: 'L:DO328_RDL_L', RDL_KNOB_R: 'L:DO328_RDL_R', CONS_KNOB_L: 'L:DO328_CONSLT_L', CONS_KNOB_R: 'L:DO328_CONSLT_R',
  // v0.91n night: the simulator's minimal cockpit fill (systems.cfg lightdef.23, Type 13 'Ambient' - not on a circuit, follows only its
  // potentiometer 30) in percent 0..100; EFB Settings > Aircraft > Night cockpit fill, kept in DataStorage AMB_FILL_KEY (LightLogic)
  TIP_SET: 'L:DO328_LT_TIP_SET',                         // v1.99TL: wingtip nav / strobe set 0 fixed, 1 Node + 0,0,0, 2 Node + datum position
  AMB_FILL: 'L:DO328_AMB_FILL', AMB_FILL_KEY: 'DO328_EFB_AMB_FILL',
  AMB_FILL_VER_KEY: 'DO328_EFB_AMB_FILL_V',   // v1.31: default Off - a stored choice from before is reset once (LightLogic)
  // v1.88L live lighting tuning: floodlight variant 0..3 (LightLogic FLOOD_POTS), full-knob flood level override 0..1 (0 = default),
  // per-potentiometer scale prefix (+ n; unset / 0 = 1)
  FLOOD_VAR: 'L:DO328_LT_FLOOD_VAR', FLOOD_MAX: 'L:DO328_LT_FLOOD_MAX', POT_SCALE: 'L:DO328_LT_POT_SCALE_',
  AIM_OLD: 'L:DO328_LT_AIM_OLD',            // v1.92L: 1 = the v1.88L cockpit light aims (pitch up - wrong), unset / 0 = the flipped set (lightdefs 41-62)
  FLOOD_AIM_FLIP: 'L:DO328_LT_FLOOD_AIM_FLIP', // v1.92f: 1 = the floods on their flipped twins too; unset / 0 = the floods on their original aim (the author: correct before)
} as const;

/** v0.42a cabin (CabinLogic.ts, build_cabin4): flight attendant panel 19VE, passenger service units, lavatory.  Sources: TMJ Lights
 *  (ATA 33) 6-12 + 24, FCOM Lights / Equipment & Furnishing.  Light levels are 0..1 (the lit lenses' emissive factor). */
export const CAB = {
  /** FA panel toggles: L:var 0/1(/2), lever position = (L + default) % positions, 0 = lever up (shared/FaPanel FA_SW) */
  FA: (id: string): string => `L:DO328_FA_${id}`,
  FA_TEMP: 'L:DO328_FA_TEMP',            // TEMP ADJUST knob -1 COLD .. +1 HOT = -5 .. +5 deg C on the cabin target (AUTO only)
  FA_LAMPTEST: 'L:DO328_FA_LAMPTEST',    // LAMP TEST (held)
  FA_LT: (id: string): string => `L:DO328_FA_LT_${id}`,     // panel lamps ON NOTARM CALL_L CALL_R TOILET CAPT WATER WASTE
  CAB_LH: 'L:DO328_LTS_CAB_LH', CAB_RH: 'L:DO328_LTS_CAB_RH', CAB_CENT: 'L:DO328_LTS_CAB_CENT',   // fluorescent strips (x CAB DIM)
  DOME_A: 'L:DO328_LTS_DOME_A', DOME_B: 'L:DO328_LTS_DOME_B',   // boarding domes 5LJ / 7LJ and 4LJ / 6LJ / 8LJ (+ emergency lamps)
  LAV: 'L:DO328_LTS_LAV', LAV_MIRROR: 'L:DO328_LTS_LAV_MIRROR', // toilet light 13LJ (boarding) / 17LJ above the basin (door locked)
  PSU_PWR_L: 'L:DO328_PSU_PWR_L', PSU_PWR_R: 'L:DO328_PSU_PWR_R',   // PSU channel relays 13LR / 33LR (READING LH / RH ON)
  RDG_TEST_L: 'L:DO328_PSU_RDG_TEST_L', RDG_TEST_R: 'L:DO328_PSU_RDG_TEST_R',
  NS_L: 'L:DO328_PSU_NS_L', NS_R: 'L:DO328_PSU_NS_R', FSB_L: 'L:DO328_PSU_FSB_L', FSB_R: 'L:DO328_PSU_FSB_R',
  RDG: (seat: string): string => `L:DO328_RDG_${seat}`,       // reading light (membrane switch on the PSU, toggled by the click)
  CALL: (row: string): string => `L:DO328_PAXCALL_${row}`,    // attendant call (one per PSU / row)
  // v1.17 cabin layout (EFB Settings > Aircraft / W&B): 0 = 31 seats (default), 1 = 30, 2 = 32; model groups CAB_LayA-D + LH row placards
  // follow it (Interior XML).  Kept in DataStorage LAYOUT_KEY (same code) - CabinLogic restores the L:var at start.
  LAYOUT: 'L:DO328_CABIN_LAYOUT', LAYOUT_KEY: 'DO328_EFB_CABIN_LAYOUT',
  LAV_CALL: 'L:DO328_LAV_CALL', LAV_LOCK: 'L:DO328_LAV_LOCK', LAV_DOOR: 'L:DO328_LAV_DOOR',
  OCC: 'L:DO328_LTS_OCC',                // TOILET OCCUPIED (door light + attendant information panel)
  RTS: 'L:DO328_LTS_RTS',                // RETURN TO SEAT (lavatory)
  STAIR: 'L:DO328_LTS_STAIR',            // airstair lights (STAIR ON / AUTO with the entrance door open)
  CHIME: 'L:DO328_CAB_CHIME',            // count of cabin chimes (passenger / toilet / cockpit call, signs on) - the aural pass plays it
  // flight compartment door (v0.44, CabinLogic): command 0 close / 1 open from the cockpit (latch knob) / 2 open from the cabin (key)
  FCD: 'L:DO328_FCD', FCD_POS: 'L:DO328_FCD_POS',          // door position 0 closed .. 100 open (model clip fcd_door)
  FCD_LOCK: 'L:DO328_FCD_LOCK',          // 1 = shoot bolt engaged (closed and locked - the lock engages automatically on closing)
  FCD_KEY: 'L:DO328_FCD_KEY', FCD_KNOB: 'L:DO328_FCD_KNOB',   // key cylinder (cabin) / latch knob (cockpit) turn 0..100
  FCD_FLAP: 'L:DO328_FCD_FLAP', FCD_FLAP_RST: 'L:DO328_FCD_FLAP_RST',   // decompression flap 0 / 100; reset click (on ground)
  FCD_SND: 'L:DO328_FCD_SND',            // event counter (slide start, door stop, latch) for the aural pass
} as const;

/** Air: pneumatics, ECS, pressurization, oxygen (AirLogic.ts). */
export const AIR = {
  DUCT_L: 'L:DO328_AIR_DUCT_L', DUCT_R: 'L:DO328_AIR_DUCT_R',              // bleed duct pressure LH / RH side, psig
  BLEED_L: 'L:DO328_AIR_BLEED_L', BLEED_R: 'L:DO328_AIR_BLEED_R',          // engine HP/MD PRSOVs open
  APU_LCV: 'L:DO328_AIR_APU_LCV', XBLEED: 'L:DO328_AIR_XBLEED',            // APU load control valve / X-BLEED valve open
  PACK_L: 'L:DO328_AIR_PACK_L', PACK_R: 'L:DO328_AIR_PACK_R',              // pack flow (0..1)
  T_CAB: 'L:DO328_AIR_T_CAB', T_CKP: 'L:DO328_AIR_T_CKP',                  // cabin / cockpit temperature, deg C
  T_CAB_SEL: 'L:DO328_AIR_T_CAB_SEL', T_CKP_SEL: 'L:DO328_AIR_T_CKP_SEL',  // selected (auto) temperatures, deg C
  CAB_ALT: 'L:DO328_AIR_CAB_ALT', CAB_RATE: 'L:DO328_AIR_CAB_RATE', DP: 'L:DO328_AIR_DP',   // cabin altitude ft, ft/min, diff pressure psi
  LAND_ELEV: 'L:DO328_AIR_LAND_ELEV',    // selected landing elevation, ft (-99999 = not set: dashes)
  ELEV_DISP: 'L:DO328_AIR_ELEV_DISP',    // LAND ELEV window: 0 blank, 1 value, 2 dashes, 3 88888 (power-up test)
  OUTFLOW: 'L:DO328_AIR_OUTFLOW',        // outflow valve opening 0..1 (aft valve in AUTO, forward valve in MAN)
  OXY_PAX: 'L:DO328_AIR_OXY_PAX',        // 0 OFF (PAX-SUPPLY off), 1 AUTO armed, 2 ON (masks dropped)
  FAN_REC: 'L:DO328_AIR_FAN_REC', FAN_EFIS: 'L:DO328_AIR_FAN_EFIS', FAN_AVI: 'L:DO328_AIR_FAN_AVI',
  // v0.50 air systems pass 2 (BleedLogic / EcsLogic / CpcsLogic / OxyLogic) - the ECS / CPCS / SYS MAINT page placeholders now live
  HP_L: 'L:DO328_AIR_HP_L', HP_R: 'L:DO328_AIR_HP_R',                      // HP PRSOV open (LP port feeding when closed)
  BLEED_FAULT_L: 'L:DO328_AIR_BLEED_FAULT_L', BLEED_FAULT_R: 'L:DO328_AIR_BLEED_FAULT_R',   // bits 1 OVPRSS, 2 OVHT, 4 LEAK
  APU_LEAK: 'L:DO328_AIR_APU_LEAK',                                        // APU bleed duct leak loop alarm
  DUCT_T_L: 'L:DO328_AIR_DUCT_T_L', DUCT_T_R: 'L:DO328_AIR_DUCT_T_R',      // main duct temperature downstream of the precooler, deg C
  SOV_FAIL: 'L:DO328_AIR_SOV_FAIL',                                        // valve disagree bits 1 LH MD, 2 RH MD, 4 LH HP, 8 RH HP, 16 APU LCV, 32 X-BLEED
  EXT_AIR: 'L:DO328_AIR_EXT_AIR',                                          // HP ground cart connected (EXT AIR door open on the ground)
  PACK_OVHT_L: 'L:DO328_AIR_PACK_OVHT_L', PACK_OVHT_R: 'L:DO328_AIR_PACK_OVHT_R',   // pack overheat relay latched (compressor discharge)
  PACK_FAIL_L: 'L:DO328_AIR_PACK_FAIL_L', PACK_FAIL_R: 'L:DO328_AIR_PACK_FAIL_R',   // L / R PACK FAIL (bleed OVHT/OVPRSS lockout or pack OVHT)
  CDT_L: 'L:DO328_AIR_CDT_L', CDT_R: 'L:DO328_AIR_CDT_R',                  // compressor discharge temperature, deg C
  SUPPLY_CKP: 'L:DO328_AIR_SUPPLY_CKP', SUPPLY_CAB: 'L:DO328_AIR_SUPPLY_CAB',   // zone supply (duct) temperature, deg C
  TCV_CKP: 'L:DO328_AIR_TCV_CKP', TCV_CAB: 'L:DO328_AIR_TCV_CAB',          // temperature control valve torque motor 0..100 mA
  HX_FAN_L: 'L:DO328_AIR_HX_FAN_L', HX_FAN_R: 'L:DO328_AIR_HX_FAN_R',      // ground cooling fans running
  HX_FAN_FAIL_L: 'L:DO328_AIR_HX_FAN_FAIL_L', HX_FAN_FAIL_R: 'L:DO328_AIR_HX_FAN_FAIL_R',
  REC_FAN_FAIL: 'L:DO328_AIR_REC_FAN_FAIL',                                // bits 1 FWD, 2 AFT
  REC_FAST: 'L:DO328_AIR_REC_FAST',                                        // recirculation fans at high speed (ECONOMY)
  OUTFLOW_FWD: 'L:DO328_AIR_OUTFLOW_FWD', OUTFLOW_AFT: 'L:DO328_AIR_OUTFLOW_AFT',   // valve opening 0..1
  CPCS_PHASE: 'L:DO328_AIR_CPCS_PHASE',  // 0 ground (open), 1 pre-press, 2 takeoff hold, 3 climb / cruise / descent, 4 depressurizing, 5 MAN, 6 no controller
  ELEV_CODE: 'L:DO328_AIR_ELEV_CODE',    // LAND ELEV window fault code (A0nn -> nn) while ELEV_DISP = 4
  CAB_ALT_BKUP: 'L:DO328_AIR_CAB_ALT_BKUP', CAB_RATE_BKUP: 'L:DO328_AIR_CAB_RATE_BKUP',   // backup indication module
  CAB_TARGET: 'L:DO328_AIR_CAB_TARGET',  // controller's cabin altitude target, ft
  SIMCAB: 'L:DO328_AIR_SIMCAB',          // the sim's own cabin altitude (steered to follow ours), ft
  OXY_MASKS: 'L:DO328_AIR_OXY_MASKS',    // passenger masks have dropped (latched until on the ground with the supply off)
  CAB_WARN: 'L:DO328_AIR_CAB_WARN',      // excessive cabin altitude discrete (> 9,500 ft from the controller or the backup module) -> RWP CAB ALT
} as const;
/** CPCS / oxygen / maintenance flags read by the MFD pages and the CAS (v0.50) */
export const CPCS = {
  AUTO_FAIL: 'L:DO328_CPCS_AUTO_FAIL', MISCOMPARE: 'L:DO328_CPCS_MISCOMPARE', DIFF: 'L:DO328_CPCS_DIFF_PRSS',
  M_CPCS: 'L:DO328_MAINT_CPCS',          // SYS MAINT bits 1 BACKUP INSTRUMENTS, 2 AUTO CTRL MAINT
  M_ECS: 'L:DO328_MAINT_ECS',            // SYS MAINT bits 1 L HP OVERHEAT, 2 R HP OVERHEAT
  M_OXY: 'L:DO328_MAINT_OXY',            // SYS MAINT bit 1 QTY ACCURACY
} as const;
export const OXY = {
  QTY_1: 'L:DO328_OXY_QTY_1', QTY_2: 'L:DO328_OXY_QTY_2', QTY_FAIL_1: 'L:DO328_OXY_QTY_FAIL_1', QTY_FAIL_2: 'L:DO328_OXY_QTY_FAIL_2',
  CREW_LOW: 'L:DO328_OXY_CREW_PRSS_LOW', PAX_LOW: 'L:DO328_OXY_PAX_PRSS_LOW',
  CREW_PSI: 'L:DO328_OXY_CREW_PSI', PAX_PSI: 'L:DO328_OXY_PAX_PSI', BOTTLE_PSI: 'L:DO328_OXY_BOTTLE_PSI',
  DROP_OUT_AUTO: 'L:DO328_OXY_DROP_OUT_AUTO',
  CREW_ON: 'L:DO328_OXY_CREW_ON',       // EFB: pilots on the masks 0 no (auto 100 % above 10,000 ft cabin), 1 NORM, 2 100 %
  CREW_MODE: 'L:DO328_OXY_CREW_MODE',   // crew mask use now: 0 none, 1 NORM, 2 100 %
  QTY_LOW: 'L:DO328_OXY_QTY_LOW',       // OXY QTY LOW (either valid readout < 80 %)
  SERVICE: 'L:DO328_OXY_SERVICE',        // EFB: 1 = refill the bottles to 100 % (host clears it)
} as const;

/** CVR / calls / SELCAL (MiscLogic.ts). */
export const MISC = {
  CVR_TEST: 'L:DO328_MISC_CVR_TEST',     // 0 idle, 1 testing, 2 passed
  CALL: 'L:DO328_MISC_CALL',             // active call bit mask: 1 EMG, 2 CABIN, 4 GND (outgoing)
  CALL_IN: 'L:DO328_MISC_CALL_IN',       // incoming call (EFB inject): 1 EMG, 2 CABIN, 4 GND
  SELCAL: 'L:DO328_MISC_SELCAL',         // SELCAL alert: 1 HF, 2 VHF2
} as const;

// ---------------------------------------------------------------------------------------------------- EICAS pass (2026-10-07)
/** Crew alerting (CasLogic.ts in the systems host -> EICAS).  Active messages = bits of L:DO328_CAS_0..CAS_WORDS-1 (bit n of word w =
 *  CAS_TABLE[30 w + n], shared/CasTable.ts), already filtered by the flight-phase inhibits. */
export const CAS = {
  word: (w: number): string => `L:DO328_CAS_${w}`,
  MC: 'L:DO328_CAS_MC',                  // MASTER CAUTION lit (new amber message since the last reset)
  MW: 'L:DO328_CAS_MW',                  // MASTER WARNING lit (new red warning since the last reset)
  RESET: 'L:DO328_CAS_MWC_RESET',        // write 1: reset MASTER WARNING / CAUTION (glareshield switch-lights, EFB)
  PHASE: 'L:DO328_CAS_PHASE',            // inhibit phase: 0 none, 1 ground + engines off, 2 take-off, 3 landing (INFERRED limits)
  SEQ: 'L:DO328_CAS_SEQ',                // counts up whenever the active set changes (the EICAS re-reads the words)
  NEW_W: 'L:DO328_CAS_NEWW', NEW_C: 'L:DO328_CAS_NEWC',   // aural pass: counters of new red / amber messages (triple / single chime)
} as const;

/** Aural alerts and EGPWS (AuralLogic.ts / Egpws.ts, 2026-10-09).  The sounds themselves: L:DO328_SND_<ID> (shared/AuralTable.ts). */
export const AUR = {
  GPWS_ANN: 'L:DO328_GPWS_ANN',          // PFD box in the ADI (TMJ 34 Fig. 86): 0 none, 1 GND PROX amber, 2 PULL UP red, 3 WIND SHEAR amber, 4 red
  BELOW_GS: 'L:DO328_GPWS_BELOW_GS',     // Mode 5 alert active (glareshield BELOW G/S - G/S CNCL lamp: not live in the model yet)
  TERR: 'L:DO328_GPWS_TERR',             // look-ahead: 0 off, 1 clear, 2 caution, 3 warning, -1 no terrain data
  MODE: 'L:DO328_GPWS_MODE',             // mode alerting now (EFB): 0 none, 1-7 modes, 8 TCF, 9 look-ahead, 10 test
  CALLOUTS: 'L:DO328_GPWS_CALLOUTS',     // EFB: 0 STANDARD (1000 500 100 50 40 30 20 10 + minimums, default), 1 '500' only, 2 FULL (1000 ... 10), 3 BASIC (500 + minimums)
  TERR_INHIB: 'L:DO328_GPWS_TERR_INHIB', // EFB: 1 = terrain alerting (look-ahead + TCF) inhibited (TERR INHIB on the aircraft)
  TEST: 'L:DO328_GPWS_TEST',             // EFB write 1: EGPWS self-test (on the ground; cleared by AuralLogic)
  NAPTS: 'L:DO328_GPWS_NAPTS',           // v0.69b: airports in the EGPWS runway data as the systems host reads it (EFB; 0 = no data reaching it)
  ALT_ALERT: 'L:DO328_ALT_ALERT',        // FWC altitude alert: 0 none, 1 approaching (1000 ft, 5 s), 2 deviation (> 200 ft)
  PLAY: 'L:DO328_AURAL_PLAY',            // EFB write n: play sound n (1-based, AURAL_IDS order) once; AuralLogic clears it
  PLAYALL: 'L:DO328_AURAL_PLAYALL',      // EFB write 1: play every sound in turn (2 = stop)
  NOW_VOICE: 'L:DO328_AURAL_NOW_V', NOW_TONE: 'L:DO328_AURAL_NOW_T',   // 1-based index of the sound playing on each channel (EFB)
} as const;

/** Door sensor failure injection (EFB / DevMode): bit mask per door (Doors.ts DOOR_LIST order).  SENS = one of the two proximity
 *  sensors failed (amber synoptic, SWITCH FAIL, DOOR SWITCH FAIL); SENS2 = both (amber cross). */
export const DOORFAIL = { SENS: 'L:DO328_FAIL_DOOR_SENS', SENS2: 'L:DO328_FAIL_DOOR_SENS2' } as const;

/** v0.41 reversionary control panel (pedestal 'screen switching' panel under the FMS, TMJ 31 Fig. 46 / 12.2.2; make_cfg rev_components):
 *  each knob -1 = left position, 0 = NORM, +1 = right position. */
export const REV = {
  MFD1: 'L:DO328_REV_MFD1',      // -1 PFD 1, +1 EICAS (format shown on MFD 1)
  SG: 'L:DO328_REV_SG',          // -1 SG 1, +1 SG 2 (symbol generator driving both sides)
  MFD2: 'L:DO328_REV_MFD2',      // -1 EICAS, +1 PFD 2
  ATT: 'L:DO328_REV_ATTHDG',     // -1 AHRS 1, +1 AHRS 2 for both sides
  DAU: 'L:DO328_REV_DAU',        // -1 DAU 1 channel B, +1 DAU 2 channel B
  ADC: 'L:DO328_REV_ADC',        // -1 ADC 1, +1 ADC 2 for both sides
} as const;
/** source number selected by a reversion knob (1 / 2), or `own` in NORM */
export const revSrc = (v: number, own: number): number => (v < -0.5 ? 1 : v > 0.5 ? 2 : own);
/** v0.68c (the author: 'an option to sync CA and FO or vise versa in the EFB for altimeter settings and minimums') - a sim option, not a
 *  328JET function.  L:var 0 off, 1 from the captain, 2 from the F/O (EFB Settings > Aircraft writes it, ApLogic acts on it); the
 *  choice is kept in DataStorage KEY for the next flight. */
export const BARO_SYNC = { LV: 'L:DO328_BARO_SYNC', KEY: 'DO328_EFB_BARO_SYNC' } as const;

/** v0.71 bearing pointers (FCOM Autoflight p. 21 'Bearing Pointer Selectors', DCP circle / diamond buttons): per DCP side (1 = LH ->
 *  PFD 1, 2 = RH -> PFD 2) the source of the circle pointer (BRG 1) and the diamond pointer (BRG 2): 0 VOR (power-up), 1 ADF, 2 FMS,
 *  3 OFF, then round again.  Circle: VOR 1 / ADF 1; diamond: VOR 2 / ADF 2 (installed - systems.cfg Adf.2).  ApLogic cycles them, the
 *  PFD draws them. */
export const BRG = {
  SRC: (ptr: 1 | 2, side: number): string => `L:DO328_BRG${ptr}_SRC_${side === 2 ? 2 : 1}`,
  VOR: 0, ADF: 1, FMS: 2, OFF: 3, N: 4,
};

/** v0.72 preview ('ghost needles', FCOM Autoflight p. 32 'Preview Navigation Source' / 'Preview Course Pointer'): per DCP side, 1 while the
 *  onside VOR / LOC is previewed on a side with the FMS as its navigation source.  V/L sets it (with the FMS source; a second V/L makes
 *  VOR / LOC the source - INFERRED, the Primus two-push), FMS clears it, a source change to VOR / LOC clears it.  ApLogic owns it, the
 *  PFD and the MFD draw the preview (dim white course pointer + deviation, glideslope preview scale, source / station / distance). */
export const PREV = { ON: (side: number): string => `L:DO328_NAV_PREV_${side === 2 ? 2 : 1}` };

/** v1.10 wing flex (WingFlexLogic.ts -> the exterior clips wing_flex_l / wing_flex_r, msfs_export.py FLEX): L / R = clip frame
 *  (50 = the wing as modelled, 0 / 100 = tip -/+ 0.40 m), D_MM = tip deflection in mm, GAIN = scale on the bending (unset / 0 = 1). */
export const WFLEX = { L: 'L:DO328_WFLEX_L', R: 'L:DO328_WFLEX_R', D_MM: 'L:DO328_WFLEX_D_MM', GAIN: 'L:DO328_WFLEX_GAIN',
  V: 'L:DO328_WFLEX_V', T: 'L:DO328_WFLEX_T' } as const;   // v1.99F: clip rate (frames / s) + sim time of the write (Exterior.xml extrapolates)
