(() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropSymbols = Object.getOwnPropertySymbols;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __propIsEnum = Object.prototype.propertyIsEnumerable;
  var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
  var __spreadValues = (a, b) => {
    for (var prop in b || (b = {}))
      if (__hasOwnProp.call(b, prop))
        __defNormalProp(a, prop, b[prop]);
    if (__getOwnPropSymbols)
      for (var prop of __getOwnPropSymbols(b)) {
        if (__propIsEnum.call(b, prop))
          __defNormalProp(a, prop, b[prop]);
      }
    return a;
  };

  // ../../ts/src/shared/Fuel.ts
  var TANK_GAL = { feed: 28.3, outer: 217.9, inner: 353.7 };
  var WING_GAL = TANK_GAL.feed + TANK_GAL.outer + TANK_GAL.inner;
  var AUTO_MAX_GAL = 1174;
  var REFUEL_LPM = 500;
  var TOPOFF_LPM = 100;
  var DEFUEL_LPM = 300;
  var DEFUEL_STOP_LB = 1250;
  var XFER_LB_MIN = 60;
  var TRANSFER_LB_H = 4e3;
  var L_PER_GAL = 3.785411784;
  var PRESEL_STEP = 10;
  var PRESEL_FAST = 100;
  var PRESEL_FAST_S = 2;
  var FUEL_KEYS = { CFG: "DO328_FUEL_CFG", WB: "DO328_WB" };
  var defaultFuelCfg = () => ({ src: "simbrief", wbInstant: true, fast: false });
  function readFuelCfg(raw) {
    const d = defaultFuelCfg();
    if (!raw) {
      return d;
    }
    try {
      const j = JSON.parse(raw);
      return __spreadValues(__spreadValues({}, d), j);
    } catch (e) {
      return d;
    }
  }
  function readWbFuel(raw) {
    const m = /^\{"n":(\d+)/.exec(raw);
    if (!m) {
      return null;
    }
    try {
      const j = JSON.parse(raw);
      return j.load && typeof j.load.fuel === "number" ? { n: j.n, fuel: j.load.fuel } : null;
    } catch (e) {
      return null;
    }
  }
  var RF = {
    MASTER: "L:DO328_REFUEL_MASTER",
    // MASTER toggle 0 / 1 (forced OFF when the access panel L:DO328_DOOR_REFUEL is closed, F-FU p3)
    SW_L: "L:DO328_REFUEL_SW_L",
    SW_R: "L:DO328_REFUEL_SW_R",
    // REFUEL (+1) / AUTO (0) / DEFUEL (-1)
    XFER: "L:DO328_REFUEL_XFER",
    // INTERTANK XFER: -1 TO LH, 0 OFF, +1 TO RH
    INC: "L:DO328_REFUEL_INC",
    // panel INC / DEC toggle held: +1 / -1, 0 released
    QTY_SW: "L:DO328_REFUEL_QTY_SW",
    // cockpit REFUEL QTY toggle (pedestal) held: +1 / -1, 0 released
    QTY_STEP: "L:DO328_REFUEL_QTY_STEP",
    // v0.52: pending single steps from the pedestal toggle (+1 / -1 per press or wheel notch); host clears
    SET: "L:DO328_REFUEL_SET",
    // EFB: preselect request = value lb + 1 (0 = none); the host takes it and clears it
    SET_SRC: "L:DO328_REFUEL_SET_SRC",
    // EFB: 1 = re-apply the W&B / SimBrief block fuel as the preselect now
    TRUCK: "L:DO328_REFUEL_TRUCK",
    // EFB: fuel truck hose on the coupling (pressure / suction available)
    GSX_TRUCK: "L:DO328_REFUEL_GSX_TRUCK",
    // GsxLogic: the GSX truck is refuelling through our panel
    VALVE_L: "L:DO328_REFUEL_VALVE_L",
    VALVE_R: "L:DO328_REFUEL_VALVE_R",
    // refuel valve open (OPEN light) 0 / 1
    HI_L: "L:DO328_REFUEL_HI_L",
    HI_R: "L:DO328_REFUEL_HI_R",
    // HI LEVEL light: 0 off, 1 steady (sensor wet), 2 flashing (valve fault)
    POWER: "L:DO328_REFUEL_POWER",
    // panel live: bit 1 LH processor (DC BUS 2), bit 2 RH processor (DC BUS 1 + CB C1), 0 = dark
    STATE: "L:DO328_REFUEL_STATE",
    // 0 panel off, 1 ready, 2 auto refuel, 3 manual refuel, 4 defuel, 5 intertank, 6 preselect reached,
    // 7 stopped (valve fault), 8 no truck, 9 nothing to load (tanks hold the preselect / none set),
    // 10 stopped: a fuel quantity processor has failed (v0.54, 'HELP')
    FLOW: "L:DO328_REFUEL_FLOW",
    // lb/min going in (+) or out (-)
    UPLIFT: "L:DO328_REFUEL_UPLIFT",
    // lb loaded since MASTER ON (negative = defuelled)
    CONN: "L:DO328_REFUEL_CONN"
    // connect valve open (INTERTANK XFER not OFF)
  };
  var REFUEL_DOOR = "L:DO328_DOOR_REFUEL";

  // ../../ts/src/shared/Wb.ts
  var EMPTY = { lb: 20090, sta: 9.887 + 0.2 * 0.3048 };
  var HOLD_STA = 16.6;
  var BINS_STA = 9.53;
  var L_STA = [6.714, 7.476, 8.238, 9, 9.762, 10.524, 11.286, 12.594, 13.383, 14.173, 14.969];
  var R_STA = [5.897, 6.693, 7.496, 8.279, 9.075, 9.871, 10.66, 11.45, 12.253, 13.049];
  var zoneOf = (row) => row <= 3 ? 0 : row <= 6 ? 1 : row <= 9 ? 2 : 3;
  var SEATS = [].concat(
    L_STA.map((sta, i) => ({ id: `L${String(i + 1).padStart(2, "0")}`, sta, zone: zoneOf(i + 1), side: "L" })),
    ...R_STA.map((sta, i) => [`R${String(i + 1).padStart(2, "0")}A`, `R${String(i + 1).padStart(2, "0")}B`].map((id) => ({ id, sta, zone: zoneOf(i + 1), side: "R" })))
  );
  var STATIONS = [
    { key: "CA", name: "Captain", sta: 3.84 },
    { key: "FO", name: "First officer", sta: 3.84 },
    { key: "FA", name: "Flight attendant", sta: 5.1 },
    { key: "Z1", name: "Passengers rows 1-3 (9 seats)", sta: zoneSta(0) },
    { key: "Z2", name: "Passengers rows 4-6 (9 seats)", sta: zoneSta(1) },
    { key: "Z3", name: "Passengers rows 7-9 (9 seats)", sta: zoneSta(2) },
    { key: "Z4", name: "Passengers rows 10-11 (4 seats)", sta: zoneSta(3) },
    { key: "HOLD", name: "Aft baggage (max 1653 lb)", sta: HOLD_STA },
    { key: "BINS", name: "Overhead bins (max 347 lb)", sta: BINS_STA },
    { key: "OBS", name: "Observer", sta: 4.72 }
  ];
  function zoneSta(z) {
    const s = SEATS.filter((x) => x.zone === z);
    return Math.round(s.reduce((a, x) => a + x.sta, 0) / s.length * 1e3) / 1e3;
  }

  // ../../ts/src/shared/Gsx.ts
  var GSXV = {
    COUATL: "L:FSDT_GSX_COUATL_STARTED",
    DEBOARD: "L:FSDT_GSX_DEBOARDING_STATE",
    CATER: "L:FSDT_GSX_CATERING_STATE",
    REFUEL: "L:FSDT_GSX_REFUELING_STATE",
    BOARD: "L:FSDT_GSX_BOARDING_STATE",
    DEPART: "L:FSDT_GSX_DEPARTURE_STATE",
    DEICE: "L:FSDT_GSX_DEICE_STATE",
    NUMPAX: "L:FSDT_GSX_NUMPASSENGERS",
    // write: the passenger count GSX boards / deboards
    PAX_B: "L:FSDT_GSX_NUMPASSENGERS_BOARDING",
    PAX_D: "L:FSDT_GSX_NUMPASSENGERS_DEBOARDING",
    PAX_B_TOT: "L:FSDT_GSX_NUMPASSENGERS_BOARDING_TOTAL",
    PAX_D_TOT: "L:FSDT_GSX_NUMPASSENGERS_DEBOARDING_TOTAL",
    // across several buses
    CARGO_B_PCT: "L:FSDT_GSX_BOARDING_CARGO_PERCENT",
    CARGO_D_PCT: "L:FSDT_GSX_DEBOARDING_CARGO_PERCENT",
    NUMPILOTS: "L:FSDT_GSX_NUMPILOTS",
    NUMCREW: "L:FSDT_GSX_NUMCREW",
    CREW_NOT_BOARDING: "L:FSDT_GSX_CREW_NOT_BOARDING",
    CREW_NOT_DEBOARDING: "L:FSDT_GSX_CREW_NOT_DEBOARDING",
    PILOTS_ON: "L:FSDT_GSX_PILOTS_ON_BOARD",
    CREW_ON: "L:FSDT_GSX_CREW_ON_BOARD",
    FUELHOSE: "L:FSDT_GSX_FUELHOSE_CONNECTED",
    FUEL_COUNTER: "L:FSDT_GSX_FUEL_COUNTER",
    EXIT1: "L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE",
    SERVICE1: "L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE",
    CARGO1: "L:FSDT_GSX_AIRCRAFT_CARGO_1_TOGGLE",
    FROZEN: "L:FSDT_VAR_Frozen",
    BYPASS_PIN: "L:FSDT_GSX_BYPASS_PIN",
    SET_DETECT_CUST_REFUEL: "L:FSDT_GSX_SET_DETECT_CUST_REFUEL",
    SET_PROGRESS_REFUEL: "L:FSDT_GSX_SET_PROGRESS_REFUEL"
  };
  var GS = { AVAILABLE: 1, NOT_AVAILABLE: 2, BYPASSED: 3, REQUESTED: 4, PERFORMING: 5, COMPLETED: 6, COMPLETING: 7 };
  var GSX_KEYS = { CFG: "DO328_GSX_CFG", PLAN: "DO328_GSX_PLAN" };
  var GSXL = {
    FUELING: "L:DO328_GSX_FUELING",
    // host: 0 idle, 1 waiting for the truck, 2 pumping, 3 complete / stopped, 4 nothing to load, 5 valve fault
    FUEL_TGT: "L:DO328_GSX_FUEL_TGT",
    // host: target = the refuel preselect (lb)
    FUEL_REQ: "L:DO328_GSX_FUEL_REQ"
    // EFB: 1 start now, 2 stop (the host clears it)
  };
  var GSX_DOORS = [
    { v: GSXV.EXIT1, ip: 0, lvar: "L:DO328_DOOR_MAIN", label: "Main entrance door" },
    { v: GSXV.SERVICE1, ip: 1, lvar: "L:DO328_DOOR_SERVICE", label: "Service door" },
    { v: GSXV.CARGO1, ip: 2, lvar: "L:DO328_DOOR_BAGGAGE", label: "Baggage door" }
  ];
  var defaultGsxCfg = () => ({ on: true, port: 8744, payload: true, fuel: true, autoFuel: true, doors: true, banners: true, follow: true });
  function readGsxCfg(raw) {
    const d = defaultGsxCfg();
    if (!raw) {
      return d;
    }
    try {
      const j = JSON.parse(raw);
      return __spreadValues(__spreadValues({}, d), j);
    } catch (e) {
      return d;
    }
  }
  var ST = { CA: 0, FO: 1, FA: 2, Z1: 3, HOLD: 7, BINS: 8, OBS: 9 };
  function boardStations(p, k, pct) {
    const st = STATIONS.map(() => 0);
    st[ST.CA] = p.crew[0];
    st[ST.FO] = p.crew[1];
    st[ST.FA] = p.crew[2];
    st[ST.OBS] = p.crew[3];
    const n = Math.max(0, Math.min(p.pax, Math.round(k)));
    for (let i = 0; i < n; i++) {
      st[ST.Z1 + p.zones[i]] += p.paxWt;
    }
    st[ST.HOLD] = p.hold * Math.max(0, Math.min(100, pct)) / 100;
    st[ST.BINS] = p.pax ? p.bins * n / p.pax : 0;
    return st.map((x) => Math.round(x));
  }
  function deboardStations(st0, f, pct) {
    const st = st0.slice(), keep = 1 - Math.max(0, Math.min(1, f));
    for (let z = 0; z < 4; z++) {
      st[ST.Z1 + z] = st0[ST.Z1 + z] * keep;
    }
    st[ST.HOLD] = st0[ST.HOLD] * (1 - Math.max(0, Math.min(100, pct)) / 100);
    st[ST.BINS] = st0[ST.BINS] * keep;
    return st.map((x) => Math.round(x));
  }

  // ../../ts/src/shared/LVars.ts
  var FAIL = {
    GEN_LH: "L:DO328_FAIL_GEN_LH",
    GEN_RH: "L:DO328_FAIL_GEN_RH",
    GEN_APU: "L:DO328_FAIL_GEN_APU",
    ALT_LH: "L:DO328_FAIL_ALT_LH",
    ALT_RH: "L:DO328_FAIL_ALT_RH",
    INV_1: "L:DO328_FAIL_INV_1",
    INV_2: "L:DO328_FAIL_INV_2",
    BAT_1: "L:DO328_FAIL_BAT_1",
    BAT_2: "L:DO328_FAIL_BAT_2",
    TRU: "L:DO328_FAIL_TRU",
    APU: "L:DO328_FAIL_APU",
    // no light-off on start / automatic shutdown when running
    // systems pass 3
    ICE_DET: "L:DO328_FAIL_ICE_DET",
    WSHLD_1: "L:DO328_FAIL_WSHLD_1",
    WSHLD_2: "L:DO328_FAIL_WSHLD_2",
    PROBE_1: "L:DO328_FAIL_PROBE_1",
    PROBE_2: "L:DO328_FAIL_PROBE_2",
    PROBE_STBY: "L:DO328_FAIL_PROBE_STBY",
    HORN_LH: "L:DO328_FAIL_HORN_LH",
    HORN_RH: "L:DO328_FAIL_HORN_RH",
    DEICE: "L:DO328_FAIL_DEICE",
    // DEICE: boots do not inflate
    ELPMP_LH: "L:DO328_FAIL_ELPMP_LH",
    ELPMP_RH: "L:DO328_FAIL_ELPMP_RH",
    JETPMP_LH: "L:DO328_FAIL_JETPMP_LH",
    JETPMP_RH: "L:DO328_FAIL_JETPMP_RH",
    XFEED: "L:DO328_FAIL_XFEED",
    // cross-feed valve stuck
    REFUEL_VLV_L: "L:DO328_FAIL_REFUEL_VLV_L",
    REFUEL_VLV_R: "L:DO328_FAIL_REFUEL_VLV_R",
    // v0.51: refuel valve fails its test (HI LEVEL flashes)
    // v0.54 fuel quantity gauging: signal processor, one capacitance unit, water contamination, outer-tank low-level sensor
    FQ_PROC_L: "L:DO328_FAIL_FQ_PROC_L",
    FQ_PROC_R: "L:DO328_FAIL_FQ_PROC_R",
    FQ_UNIT_L: "L:DO328_FAIL_FQ_UNIT_L",
    FQ_UNIT_R: "L:DO328_FAIL_FQ_UNIT_R",
    FUEL_CONTAM_L: "L:DO328_FAIL_FUEL_CONTAM_L",
    FUEL_CONTAM_R: "L:DO328_FAIL_FUEL_CONTAM_R",
    FUEL_LOWSNS_L: "L:DO328_FAIL_FUEL_LOWSNS_L",
    FUEL_LOWSNS_R: "L:DO328_FAIL_FUEL_LOWSNS_R",
    HYD_A: "L:DO328_FAIL_HYD_A",
    HYD_B: "L:DO328_FAIL_HYD_B",
    HYD_STBY: "L:DO328_FAIL_HYD_STBY",
    // pump failures
    // v3 overhead completion: fire / overheat (in addition to the sim's own ENG ON FIRE), detector loop faults, fans, packs
    FIRE_LH: "L:DO328_FAIL_FIRE_LH",
    FIRE_RH: "L:DO328_FAIL_FIRE_RH",
    FIRE_APU: "L:DO328_FAIL_FIRE_APU",
    FIRE_CARGO: "L:DO328_FAIL_FIRE_CARGO",
    LOOP_LH: "L:DO328_FAIL_LOOP_LH",
    LOOP_RH: "L:DO328_FAIL_LOOP_RH",
    LOOP_APU: "L:DO328_FAIL_LOOP_APU",
    LOOP_CARGO: "L:DO328_FAIL_LOOP_CARGO",
    FAN_EFIS: "L:DO328_FAIL_FAN_EFIS",
    FAN_AVIONIC: "L:DO328_FAIL_FAN_AVIONIC",
    PACK_LH: "L:DO328_FAIL_PACK_LH",
    PACK_RH: "L:DO328_FAIL_PACK_RH",
    START_LH: "L:DO328_FAIL_START_LH",
    START_RH: "L:DO328_FAIL_START_RH",
    // start (ATS) valve stuck closed
    AOA_L: "L:DO328_FAIL_AOA_L",
    AOA_R: "L:DO328_FAIL_AOA_R",
    // v0.29: AOA probe failed (data invalid)
    // v0.47 Failures app (shared/Failures.ts catalogue, systems/FailLogic.ts scheduler)
    FLAMEOUT_LH: "L:DO328_FAIL_FLAMEOUT_LH",
    FLAMEOUT_RH: "L:DO328_FAIL_FLAMEOUT_RH",
    // fuel interruption: fuel SOV held shut until the lever reaches CUT OFF (airstart)
    ENG_LH: "L:DO328_FAIL_ENG_LH",
    ENG_RH: "L:DO328_FAIL_ENG_RH",
    // engine failure (no relight): the sim's own engine failure
    ADC_1: "L:DO328_FAIL_ADC_1",
    ADC_2: "L:DO328_FAIL_ADC_2",
    // MADC: speed / altitude / VS flagged on the PFDs it feeds
    AHRS_1: "L:DO328_FAIL_AHRS_1",
    AHRS_2: "L:DO328_FAIL_AHRS_2",
    // AHRS: attitude / heading flagged on the PFDs it feeds
    CPCS: "L:DO328_FAIL_CPCS",
    // pressurization controller AUTO channel
    CAB_LEAK: "L:DO328_FAIL_CAB_LEAK",
    // 1 slow decompression, 2 rapid
    BLEED_LEAK_LH: "L:DO328_FAIL_BLEED_LEAK_LH",
    BLEED_LEAK_RH: "L:DO328_FAIL_BLEED_LEAK_RH",
    FLAPS: "L:DO328_FAIL_FLAPS",
    // flap control unit: flaps stay where they are
    GEAR_EXT: "L:DO328_FAIL_GEAR_EXT",
    GEAR_RET: "L:DO328_FAIL_GEAR_RET",
    // gear will not extend (normal) / retract
    // v0.50 air systems pass 2
    PRECOOL_LH: "L:DO328_FAIL_PRECOOL_LH",
    PRECOOL_RH: "L:DO328_FAIL_PRECOOL_RH",
    // precooler / temperature control: duct overheats at power
    REG_LH: "L:DO328_FAIL_REG_LH",
    REG_RH: "L:DO328_FAIL_REG_RH",
    // PRSOV pressure regulation lost: duct overpressure
    MDSOV_LH: "L:DO328_FAIL_MDSOV_LH",
    MDSOV_RH: "L:DO328_FAIL_MDSOV_RH",
    // main-duct PRSOV stuck closed
    XBLEED_STUCK: "L:DO328_FAIL_XBLEED_STUCK",
    // X-BLEED valve stuck where it is
    APU_BLEED_LEAK: "L:DO328_FAIL_APU_BLEED_LEAK",
    HX_FAN_LH: "L:DO328_FAIL_HX_FAN_LH",
    HX_FAN_RH: "L:DO328_FAIL_HX_FAN_RH",
    REC_FAN_FWD: "L:DO328_FAIL_REC_FAN_FWD",
    REC_FAN_AFT: "L:DO328_FAIL_REC_FAN_AFT",
    TCV_CAB: "L:DO328_FAIL_TCV_CAB",
    TCV_CKP: "L:DO328_FAIL_TCV_CKP",
    // temperature control valve stuck open (hot)
    CPCS_BACKUP: "L:DO328_FAIL_CPCS_BACKUP",
    // backup cabin pressure module drifts
    OXY_VALVE: "L:DO328_FAIL_OXY_VALVE",
    // oxygen bottle shut-off valve closed
    OXY_SENS_1: "L:DO328_FAIL_OXY_SENS_1",
    OXY_SENS_2: "L:DO328_FAIL_OXY_SENS_2",
    // quantity transducer
    OXY_LEAK: "L:DO328_FAIL_OXY_LEAK",
    // crew line leak (crew pressure low, bottles drain)
    OXY_ALT_SW: "L:DO328_FAIL_OXY_ALT_SW",
    // altitude switch: no automatic mask drop
    // v0.53 gear / hydraulics pass (shared/Failures.ts 'Hydraulics' / 'Landing Gear')
    HYD_LEAK_A: "L:DO328_FAIL_HYD_LEAK_A",
    HYD_LEAK_B: "L:DO328_FAIL_HYD_LEAK_B",
    // external leak: reservoir drains while pressurised (1 slow, 2 fast)
    HYD_OVHT_A: "L:DO328_FAIL_HYD_OVHT_A",
    HYD_OVHT_B: "L:DO328_FAIL_HYD_OVHT_B",
    // AC pump motor overheats (PMP OVHT, TEMP HIGH)
    HYD_HIGH_A: "L:DO328_FAIL_HYD_HIGH_A",
    HYD_HIGH_B: "L:DO328_FAIL_HYD_HIGH_B",
    // pump compensator: pressure rises to the relief valve
    HYD_QTY_A: "L:DO328_FAIL_HYD_QTY_A",
    HYD_QTY_B: "L:DO328_FAIL_HYD_QTY_B",
    // reservoir level sensor (QTY FAIL)
    BRK_COV: "L:DO328_FAIL_BRK_COV",
    // brake change-over valve stuck where it is
    BRK_XDCR: "L:DO328_FAIL_BRK_XDCR",
    // brake supply pressure transducer (BRK COV FAIL)
    ASKID_NORM: "L:DO328_FAIL_ASKID_NORM",
    ASKID_ALT: "L:DO328_FAIL_ASKID_ALT",
    // anti-skid control unit (1 = one wheel DEGR, 2 = FAIL)
    EP_ACCU: "L:DO328_FAIL_EP_ACCU",
    // emergency / park brake accumulator loses its charge
    BRK_TEMP: "L:DO328_FAIL_BRK_TEMP",
    // brake temperature monitoring (BTMS) - all four invalid
    NWS: "L:DO328_FAIL_NWS",
    NWS_BYPASS: "L:DO328_FAIL_NWS_BYPASS"
    // NWS control unit (castors) / bypass valve stuck in steering
  };
  var FUEL = {
    ELPMP_L: "L:DO328_FUEL_ELPMP_L",
    ELPMP_R: "L:DO328_FUEL_ELPMP_R",
    // electrical booster pump running
    JET_P_L: "L:DO328_FUEL_JET_P_L",
    JET_P_R: "L:DO328_FUEL_JET_P_R",
    // jet pump outlet pressure, psi
    XFEED_POS: "L:DO328_FUEL_XFEED_POS",
    // cross-feed valve 0 closed .. 1 open
    XFEED_FAIL: "L:DO328_FUEL_XFEED_FAIL",
    // valve not at the selected position 5 s after selection
    SEL_1: "L:DO328_FUEL_SEL_1",
    SEL_2: "L:DO328_FUEL_SEL_2",
    // sim fuel tank selector sent (1 all, 2 left, 3 right)
    LOW_L: "L:DO328_FUEL_LOW_L",
    LOW_R: "L:DO328_FUEL_LOW_R",
    // low level (< 530 lb per wing)
    // v0.51 fuel pass (TankLogic / RefuelLogic): tank split per wing (lb) and the refuel preselect
    Q_FEED_L: "L:DO328_FUEL_Q_FEED_L",
    Q_OUTER_L: "L:DO328_FUEL_Q_OUTER_L",
    Q_INNER_L: "L:DO328_FUEL_Q_INNER_L",
    Q_FEED_R: "L:DO328_FUEL_Q_FEED_R",
    Q_OUTER_R: "L:DO328_FUEL_Q_OUTER_R",
    Q_INNER_R: "L:DO328_FUEL_Q_INNER_R",
    PRESEL: "L:DO328_FUEL_PRESEL",
    // refuel preselect, total lb on board (0 = none: FUEL page dashes)
    CALC_L: "L:DO328_FUEL_CALC_L",
    CALC_R: "L:DO328_FUEL_CALC_R",
    // calculated wing quantity: gauged at engine start minus fuel used (F-FU p23)
    USED_REF_1: "L:DO328_FUEL_USED_REF_1",
    USED_REF_2: "L:DO328_FUEL_USED_REF_2",
    // FUEL SET > RESET USED: sim fuel used at the reset, lb
    SHOW_CALC: "L:DO328_FUEL_SHOW_CALC",
    // FUEL SET > ACTUAL / CALC: 1 = the FUEL page shows the calculated quantities (amber 'C')
    // v0.54 fuel quantity gauging (FqLogic): bits 1 = LH wing, 2 = RH wing
    QTY_FAIL: "L:DO328_FUEL_QTY_FAIL",
    // gauging failed (processor fault or no ARINC data for 5 s) -> L / R FUEL QTY FAIL
    QTY_ACCUR: "L:DO328_FUEL_QTY_ACCUR",
    // a quantity unit failed / contamination: accuracy attitude-sensitive -> L / R FUEL QTY ACCUR
    CONTAM: "L:DO328_FUEL_CONTAM",
    // water contamination -> L / R FUEL CONTAMIN
    LOW_FAIL: "L:DO328_FUEL_LOW_FAIL",
    // outer-tank low-level sensor failed -> L / R FUEL LOW FAIL (LEVEL LOW and the ELPMP low-level start lost)
    FQ_L: "L:DO328_FUEL_FQ_L",
    FQ_R: "L:DO328_FUEL_FQ_R",
    // wing quantity as the EICAS shows it, lb (gauged or calculated)
    FQ_MODE_L: "L:DO328_FUEL_FQ_MODE_L",
    FQ_MODE_R: "L:DO328_FUEL_FQ_MODE_R",
    // 0 gauged (white), 1 amber dashes, 2 calculated (amber 'C')
    FQ_GAUGE_L: "L:DO328_FUEL_FQ_GAUGE_L",
    FQ_GAUGE_R: "L:DO328_FUEL_FQ_GAUGE_R",
    // the processor's own reading, lb (-1 = processor failed / no data)
    MAN_L: "L:DO328_FUEL_MAN_L",
    MAN_R: "L:DO328_FUEL_MAN_R",
    // FUEL SET LMAN / RMAN entry: lb + 1 (0 = none)
    MAN_OK: "L:DO328_FUEL_MAN_OK"
    // LMAN / RMAN available (gauging failed before that engine's start)
  };

  // ../../ts/src/systems/GsxLogic.ts
  var num = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var setL = (n, v) => {
    SimVar.SetSimVarValue(n, "number", v);
  };
  var sget = (k) => {
    try {
      return typeof GetStoredData === "function" ? GetStoredData(k) || "" : "";
    } catch (e) {
      return "";
    }
  };
  var GsxLogic = class {
    constructor() {
      this.cfg = readGsxCfg("");
      this.plan = null;
      this.cfgRaw = "";
      this.planN = -1;
      this.pollT = 0;
      this.setT = 0;
      this.setOwned = false;
      this.bPrev = 0;
      this.dPrev = 0;
      this.deb0 = null;
      this.debN = 0;
      this.fuelPhase = 0;
      this.rT5 = 0;
      this.fuelT = 0;
      this.dPrevT = [false, false, false];
      this.dT = [0, 0, 0];
      this.dPct0 = [0, 0, 0];
      this.dRetry = [false, false, false];
    }
    update(now) {
      if (now - this.pollT > 1e3) {
        this.pollT = now;
        this.poll();
      }
      const bs = Math.round(num(GSXV.BOARD)), ds = Math.round(num(GSXV.DEBOARD));
      if (this.cfg.payload) {
        this.payload(bs, ds);
      }
      this.bPrev = bs;
      this.dPrev = ds;
      this.fuel(now);
      if (this.cfg.doors) {
        this.doors(now);
      }
    }
    poll() {
      const c = sget(GSX_KEYS.CFG);
      if (c !== this.cfgRaw) {
        this.cfgRaw = c;
        this.cfg = readGsxCfg(c);
      }
      const raw = sget(GSX_KEYS.PLAN), m = /^\{"n":(\d+)/.exec(raw);
      if (m && +m[1] !== this.planN) {
        try {
          this.plan = JSON.parse(raw);
          this.planN = +m[1];
        } catch (e) {
        }
      }
    }
    // ------------------------------------------------------------------------------------------------ payload
    stations() {
      return STATIONS.map((_, i) => num(`PAYLOAD STATION WEIGHT:${i + 1}`, "pounds"));
    }
    writeStations(st) {
      const cur = this.stations();
      st.forEach((lb, i) => {
        if (Math.abs(lb - cur[i]) > 0.5) {
          SimVar.SetSimVarValue(`PAYLOAD STATION WEIGHT:${i + 1}`, "pounds", lb);
        }
      });
    }
    paxOnBoard(st) {
      const lb = st[ST.Z1] + st[ST.Z1 + 1] + st[ST.Z1 + 2] + st[ST.Z1 + 3];
      return Math.round(lb / (this.plan && this.plan.paxWt > 0 ? this.plan.paxWt : 190));
    }
    payload(bs, ds) {
      const p = this.plan;
      if (bs !== GS.PERFORMING && ds !== GS.PERFORMING) {
        const onb = this.paxOnBoard(this.stations()), want = onb > 0 ? onb : p ? p.pax : 0;
        if (want > 0 && Math.round(num(GSXV.NUMPAX)) !== want) {
          setL(GSXV.NUMPAX, want);
        }
        if (Math.round(num(GSXV.NUMPILOTS)) !== 2) {
          setL(GSXV.NUMPILOTS, 2);
        }
        const fa = !p || p.crew[2] > 0;
        if (fa) {
          if (Math.round(num(GSXV.NUMCREW)) !== 1) {
            setL(GSXV.NUMCREW, 1);
          }
        }
        const nb = fa ? 0 : 1;
        if (Math.round(num(GSXV.CREW_NOT_BOARDING)) !== nb) {
          setL(GSXV.CREW_NOT_BOARDING, nb);
          setL(GSXV.CREW_NOT_DEBOARDING, nb);
        }
      }
      if (!p) {
        return;
      }
      if (bs === GS.PERFORMING) {
        const tot = Math.max(1, Math.round(num(GSXV.NUMPAX)) || p.pax);
        const k = Math.max(num(GSXV.PAX_B), num(GSXV.PAX_B_TOT));
        this.writeStations(boardStations(p, Math.round(p.pax * Math.min(1, k / tot)), num(GSXV.CARGO_B_PCT)));
      } else if (bs === GS.COMPLETED && this.bPrev === GS.PERFORMING) {
        this.writeStations(boardStations(p, p.pax, 100));
      }
      if (ds === GS.PERFORMING) {
        if (this.dPrev !== GS.PERFORMING || !this.deb0) {
          this.deb0 = this.stations();
          this.debN = Math.max(1, Math.round(num(GSXV.NUMPAX)) || this.paxOnBoard(this.deb0));
        }
        const k = Math.max(num(GSXV.PAX_D), num(GSXV.PAX_D_TOT));
        this.writeStations(deboardStations(this.deb0, k / this.debN, num(GSXV.CARGO_D_PCT)));
      } else if (ds === GS.COMPLETED && this.dPrev === GS.PERFORMING) {
        this.writeStations(deboardStations(this.deb0 || this.stations(), 1, 100));
        this.deb0 = null;
      }
    }
    // ------------------------------------------------------------------------------------------------ fuel
    /** v0.51: the GSX truck refuels through the aircraft's own panel (RefuelLogic): the 'ground crew' opens the refuel access panel,
     *  switches MASTER ON (preselect: the W&B / SimBrief block fuel if none is set and the EFB fuel source is SimBrief) and connects
     *  the hose (L:DO328_REFUEL_GSX_TRUCK); when the panel reports the preselect reached / nothing to load / a valve fault, MASTER OFF,
     *  hose off, access panel closed. */
    fuel(now) {
      const rs = Math.round(num(GSXV.REFUEL)), req = Math.round(num(GSXL.FUEL_REQ));
      if (now - this.setT > 5e3) {
        this.setT = now;
        if (this.cfg.fuel) {
          if (num(GSXV.SET_DETECT_CUST_REFUEL) !== 1) {
            setL(GSXV.SET_DETECT_CUST_REFUEL, 1);
          }
          if (num(GSXV.SET_PROGRESS_REFUEL) !== -1) {
            setL(GSXV.SET_PROGRESS_REFUEL, -1);
          }
          this.setOwned = true;
        } else if (this.setOwned) {
          setL(GSXV.SET_DETECT_CUST_REFUEL, 0);
          setL(GSXV.SET_PROGRESS_REFUEL, 0);
          this.setOwned = false;
        }
      }
      if (!this.cfg.fuel) {
        if (req) {
          setL(GSXL.FUEL_REQ, 0);
        }
        if (this.fuelPhase === 2) {
          this.finish(3);
        }
        this.setPhase(0);
        return;
      }
      setL(GSXL.FUEL_TGT, Math.round(num(FUEL.PRESEL)));
      const active = rs === GS.REQUESTED || rs === GS.PERFORMING;
      if (rs === GS.PERFORMING && !this.rT5) {
        this.rT5 = now;
      }
      if (rs !== GS.PERFORMING) {
        this.rT5 = 0;
      }
      const start = () => {
        const fc = readFuelCfg(sget(FUEL_KEYS.CFG));
        if (num(FUEL.PRESEL) < 1 && fc.src === "simbrief") {
          setL(RF.SET_SRC, 1);
        }
        setL(REFUEL_DOOR, 100);
        setL(RF.MASTER, 1);
        setL(RF.SW_L, 0);
        setL(RF.SW_R, 0);
        setL(RF.GSX_TRUCK, 1);
        this.setPhase(2);
        this.fuelT = now;
      };
      if (req === 2) {
        setL(GSXL.FUEL_REQ, 0);
        if (this.fuelPhase === 2) {
          this.finish(3);
        }
      }
      if (req === 1) {
        setL(GSXL.FUEL_REQ, 0);
        if (rs === GS.PERFORMING && this.fuelPhase !== 2) {
          start();
        }
      }
      switch (this.fuelPhase) {
        case 0:
          if (active) {
            this.setPhase(1);
          }
          break;
        case 1:
          if (!active) {
            this.setPhase(0);
            break;
          }
          if (rs === GS.PERFORMING && this.cfg.autoFuel && (num(GSXV.FUELHOSE) > 0.5 || now - this.rT5 > 3e4)) {
            start();
          }
          break;
        case 2: {
          if (rs !== GS.PERFORMING) {
            this.finish(3);
            break;
          }
          if (now - this.fuelT < 3e3) {
            break;
          }
          const st = Math.round(num(RF.STATE));
          if (st === 6) {
            this.finish(3);
          } else if (st === 9) {
            this.finish(4);
          } else if (st === 7 || st === 10) {
            this.finish(5);
          }
          break;
        }
        default:
          if (rs === GS.AVAILABLE || rs === GS.NOT_AVAILABLE) {
            this.setPhase(0);
          }
      }
    }
    /** ground crew done: hose off, MASTER OFF, access panel closed */
    finish(ph) {
      setL(RF.GSX_TRUCK, 0);
      setL(RF.MASTER, 0);
      setL(REFUEL_DOOR, 0);
      this.setPhase(ph);
    }
    setPhase(ph) {
      if (ph !== this.fuelPhase) {
        this.fuelPhase = ph;
      }
      setL(GSXL.FUELING, ph);
    }
    // ------------------------------------------------------------------------------------------------ doors
    doorPct(i) {
      const d = GSX_DOORS[i];
      return Math.max(num(`INTERACTIVE POINT OPEN:${d.ip}`, "percent"), num(d.lvar));
    }
    toggleDoor(i) {
      const d = GSX_DOORS[i], open = this.doorPct(i) > 50;
      SimVar.SetSimVarValue(open ? "K:CLOSE_AIRCRAFT_DOORS" : "K:OPEN_AIRCRAFT_DOORS", "number", d.ip + 1);
      if (open && num(d.lvar) > 50) {
        setL(d.lvar, 0);
      }
    }
    doors(now) {
      GSX_DOORS.forEach((d, i) => {
        const t = num(d.v) > 0.5;
        if (t && !this.dPrevT[i]) {
          this.dT[i] = now;
          this.dPct0[i] = this.doorPct(i);
          this.dRetry[i] = false;
          this.toggleDoor(i);
        } else if (t && !this.dRetry[i] && now - this.dT[i] > 15e3 && Math.abs(this.doorPct(i) - this.dPct0[i]) < 1) {
          this.dRetry[i] = true;
          this.toggleDoor(i);
        }
        this.dPrevT[i] = t;
      });
    }
  };

  // ../../ts/src/shared/OhGen.ts
  var CBS = [
    {
      "id": "A1",
      "lvar": "L:DO328_OH_CB_A1",
      "label": "STBY ATT",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "A2",
      "lvar": "L:DO328_OH_CB_A2",
      "label": "STBY ALT/ASI",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "A3",
      "lvar": "L:DO328_OH_CB_A3",
      "label": "STBY INST LTS",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "A4",
      "lvar": "L:DO328_OH_CB_A4",
      "label": "CLOCK 1",
      "amps": "1",
      "sect": "BUS 1"
    },
    {
      "id": "A5",
      "lvar": "L:DO328_OH_CB_A5",
      "label": "EM PWR",
      "amps": "15",
      "sect": "BUS 1"
    },
    {
      "id": "A6",
      "lvar": "L:DO328_OH_CB_A6",
      "label": "GCU 2",
      "amps": "10",
      "sect": "BUS 1"
    },
    {
      "id": "A7",
      "lvar": "L:DO328_OH_CB_A7",
      "label": "RMU1 PRI(A23)",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "A8",
      "lvar": "L:DO328_OH_CB_A8",
      "label": "DAU CH 1B",
      "amps": "1",
      "sect": "BUS 1"
    },
    {
      "id": "A9",
      "lvar": "L:DO328_OH_CB_A9",
      "label": "DAU CH 1A",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A10",
      "lvar": "L:DO328_OH_CB_A10",
      "label": "DAU CH 2A",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A11",
      "lvar": "L:DO328_OH_CB_A11",
      "label": "PFD 1",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A12",
      "lvar": "L:DO328_OH_CB_A12",
      "label": "MFD 1",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A13",
      "lvar": "L:DO328_OH_CB_A13",
      "label": "EICAS",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A14",
      "lvar": "L:DO328_OH_CB_A14",
      "label": "IAC 1",
      "amps": "10",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A15",
      "lvar": "L:DO328_OH_CB_A15",
      "label": "ADC 1",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A16",
      "lvar": "L:DO328_OH_CB_A16",
      "label": "FD/AP& DISP CTL1",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A17",
      "lvar": "L:DO328_OH_CB_A17",
      "label": "TONE GEN1",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A18",
      "lvar": "L:DO328_OH_CB_A18",
      "label": "BACK-UP BATT",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A19",
      "lvar": "L:DO328_OH_CB_A19",
      "label": "AOA/STALL WARN LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A20",
      "lvar": "L:DO328_OH_CB_A20",
      "label": "DC TIE IND",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A21",
      "lvar": "L:DO328_OH_CB_A21",
      "label": "TRU",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A22",
      "lvar": "L:DO328_OH_CB_A22",
      "label": "INV 1",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A23",
      "lvar": "L:DO328_OH_CB_A23",
      "label": "RMU1 AUX(A7)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A24",
      "lvar": "L:DO328_OH_CB_A24",
      "label": "RMU2 AUX(U1)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A25",
      "lvar": "L:DO328_OH_CB_A25",
      "label": "AHRS 1 AUX(F1)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A26",
      "lvar": "L:DO328_OH_CB_A26",
      "label": "AHS2 AUX(C28)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "A27",
      "lvar": "L:DO328_OH_CB_A27",
      "label": "PFD 2",
      "amps": "15",
      "sect": "BUS 2"
    },
    {
      "id": "A28",
      "lvar": "L:DO328_OH_CB_A28",
      "label": "MFD 2",
      "amps": "15",
      "sect": "BUS 2"
    },
    {
      "id": "B1",
      "lvar": "L:DO328_OH_CB_B1",
      "label": "COM 2",
      "amps": "10",
      "sect": "BUS 1"
    },
    {
      "id": "B2",
      "lvar": "L:DO328_OH_CB_B2",
      "label": "ADF 1",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "B3",
      "lvar": "L:DO328_OH_CB_B3",
      "label": "AUDIO 3",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "B4",
      "lvar": "L:DO328_OH_CB_B4",
      "label": "FMS CDU",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "B5",
      "lvar": "L:DO328_OH_CB_B5",
      "label": "STBY RUD LIMIT(B11)",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "B6",
      "lvar": "L:DO328_OH_CB_B6",
      "label": "STBY AIL TRIM(B9)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "B7",
      "lvar": "L:DO328_OH_CB_B7",
      "label": "STBY ELEV TRIM(B8)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "B8",
      "lvar": "L:DO328_OH_CB_B8",
      "label": "ELEV TRIM(B7)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "B9",
      "lvar": "L:DO328_OH_CB_B9",
      "label": "AIL TRIM(B6)",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B10",
      "lvar": "L:DO328_OH_CB_B10",
      "label": "RUDDER TRIM",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B11",
      "lvar": "L:DO328_OH_CB_B11",
      "label": "RUDDER LIMIT(B5)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B12",
      "lvar": "L:DO328_OH_CB_B12",
      "label": "GND SPOIL A",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B13",
      "lvar": "L:DO328_OH_CB_B13",
      "label": "GND SPOIL B",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B14",
      "lvar": "L:DO328_OH_CB_B14",
      "label": "FLAPS",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B15",
      "lvar": "L:DO328_OH_CB_B15",
      "label": "HGS OHU",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B16",
      "lvar": "L:DO328_OH_CB_B16",
      "label": "HGS HCP",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B17",
      "lvar": "L:DO328_OH_CB_B17",
      "label": "HGS COMP",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B18",
      "lvar": "L:DO328_OH_CB_B18",
      "label": "RAD ALT 1",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B19",
      "lvar": "L:DO328_OH_CB_B19",
      "label": "CLR DLY HEAD",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B20",
      "lvar": "L:DO328_OH_CB_B20",
      "label": "NAV 1",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B21",
      "lvar": "L:DO328_OH_CB_B21",
      "label": "DME 1",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B22",
      "lvar": "L:DO328_OH_CB_B22",
      "label": "ATC 1",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B23",
      "lvar": "L:DO328_OH_CB_B23",
      "label": "COM 1",
      "amps": "10",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B24",
      "lvar": "L:DO328_OH_CB_B24",
      "label": "PAX BRIEF",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B25",
      "lvar": "L:DO328_OH_CB_B25",
      "label": "PAX ADDRESS",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B26",
      "lvar": "L:DO328_OH_CB_B26",
      "label": "AUDIO 1",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "B27",
      "lvar": "L:DO328_OH_CB_B27",
      "label": "IAC 2",
      "amps": "10",
      "sect": "BUS 2"
    },
    {
      "id": "B28",
      "lvar": "L:DO328_OH_CB_B28",
      "label": "ADC 2",
      "amps": "1",
      "sect": "BUS 2"
    },
    {
      "id": "C1",
      "lvar": "L:DO328_OH_CB_C1",
      "label": "REFUEL RH",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "C3",
      "lvar": "L:DO328_OH_CB_C3",
      "label": "NRM A-SKID PRIM(C9)",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "C4",
      "lvar": "L:DO328_OH_CB_C4",
      "label": "NWS",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "C5",
      "lvar": "L:DO328_OH_CB_C5",
      "label": "AP SERVO",
      "amps": "7.5",
      "sect": "BUS 1"
    },
    {
      "id": "C6",
      "lvar": "L:DO328_OH_CB_C6",
      "label": "YD SERVO",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "C7",
      "lvar": "L:DO328_OH_CB_C7",
      "label": "WARN PANEL PRI(C8)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "C8",
      "lvar": "L:DO328_OH_CB_C8",
      "label": "WARN PANEL AUX(C7)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "C9",
      "lvar": "L:DO328_OH_CB_C9",
      "label": "NRM A-SKID PRIM(C3)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C10",
      "lvar": "L:DO328_OH_CB_C10",
      "label": "ALTA-SKID SEC(X8)",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C11",
      "lvar": "L:DO328_OH_CB_C11",
      "label": "GEAR RETRACT",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C12",
      "lvar": "L:DO328_OH_CB_C12",
      "label": "GEAR EXTEND",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C13",
      "lvar": "L:DO328_OH_CB_C13",
      "label": "FUEL XFEED LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C14",
      "lvar": "L:DO328_OH_CB_C14",
      "label": "ELPMP LH",
      "amps": "25",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C15",
      "lvar": "L:DO328_OH_CB_C15",
      "label": "JETPMP LH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C16",
      "lvar": "L:DO328_OH_CB_C16",
      "label": "FUEL SOV LH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C17",
      "lvar": "L:DO328_OH_CB_C17",
      "label": "FIRE DET LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C18",
      "lvar": "L:DO328_OH_CB_C18",
      "label": "FIRE BOT LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C19",
      "lvar": "L:DO328_OH_CB_C19",
      "label": "APU FIRE DET",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C20",
      "lvar": "L:DO328_OH_CB_C20",
      "label": "APU FIRE BOT",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C21",
      "lvar": "L:DO328_OH_CB_C21",
      "label": "FIRE DET RH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C22",
      "lvar": "L:DO328_OH_CB_C22",
      "label": "FIRE BOT RH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C23",
      "lvar": "L:DO328_OH_CB_C23",
      "label": "FUEL SOV RH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C24",
      "lvar": "L:DO328_OH_CB_C24",
      "label": "JET PMP RH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C25",
      "lvar": "L:DO328_OH_CB_C25",
      "label": "EL PMP RH",
      "amps": "25",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C26",
      "lvar": "L:DO328_OH_CB_C26",
      "label": "FUEL XFEED RH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "C27",
      "lvar": "L:DO328_OH_CB_C27",
      "label": "DAU CH 2B",
      "amps": "1",
      "sect": "BUS 2"
    },
    {
      "id": "C28",
      "lvar": "L:DO328_OH_CB_C28",
      "label": "AHRS 2 PRI(A26)",
      "amps": "5",
      "sect": "BUS 2"
    },
    {
      "id": "D1",
      "lvar": "L:DO328_OH_CB_D1",
      "label": "LDG LTS LH1",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "D2",
      "lvar": "L:DO328_OH_CB_D2",
      "label": "LDG LTS LH2",
      "amps": "20",
      "sect": "BUS 1"
    },
    {
      "id": "D3",
      "lvar": "L:DO328_OH_CB_D3",
      "label": "DIMMER AUX(V5)",
      "amps": "15",
      "sect": "BUS 1"
    },
    {
      "id": "D4",
      "lvar": "L:DO328_OH_CB_D4",
      "label": "NAV LIGHTS",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "D5",
      "lvar": "L:DO328_OH_CB_D5",
      "label": "CAB PRSS PRI(X7)",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "D6",
      "lvar": "L:DO328_OH_CB_D6",
      "label": "TTO 1 LH",
      "amps": "10",
      "sect": "BUS 1"
    },
    {
      "id": "D7",
      "lvar": "L:DO328_OH_CB_D7",
      "label": "TTO 1 RH",
      "amps": "10",
      "sect": "BUS 1"
    },
    {
      "id": "D8",
      "lvar": "L:DO328_OH_CB_D8",
      "label": "FADEC B LH",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "D9",
      "lvar": "L:DO328_OH_CB_D9",
      "label": "HYD STBY PMP AUTO",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D10",
      "lvar": "L:DO328_OH_CB_D10",
      "label": "HYD SUB PMP MAN",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D11",
      "lvar": "L:DO328_OH_CB_D11",
      "label": "HYD PRSS IND A",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D12",
      "lvar": "L:DO328_OH_CB_D12",
      "label": "BRK COV",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D13",
      "lvar": "L:DO328_OH_CB_D13",
      "label": "HYD PRSS IND B",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D14",
      "lvar": "L:DO328_OH_CB_D14",
      "label": "OIL PRSS LH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D15",
      "lvar": "L:DO328_OH_CB_D15",
      "label": "FADEC A LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D16",
      "lvar": "L:DO328_OH_CB_D16",
      "label": "CONT IGN IND LH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D17",
      "lvar": "L:DO328_OH_CB_D17",
      "label": "IGN LH",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D18",
      "lvar": "L:DO328_OH_CB_D18",
      "label": "START B LH",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D19",
      "lvar": "L:DO328_OH_CB_D19",
      "label": "START A LH",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D20",
      "lvar": "L:DO328_OH_CB_D20",
      "label": "START A RH",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D21",
      "lvar": "L:DO328_OH_CB_D21",
      "label": "START B RH",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D22",
      "lvar": "L:DO328_OH_CB_D22",
      "label": "ING RH",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D23",
      "lvar": "L:DO328_OH_CB_D23",
      "label": "CONT IGN IND RH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D24",
      "lvar": "L:DO328_OH_CB_D24",
      "label": "FADEC A RH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D25",
      "lvar": "L:DO328_OH_CB_D25",
      "label": "OIL PRSS RH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D26",
      "lvar": "L:DO328_OH_CB_D26",
      "label": "CAB PRSS DUMP",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "D27",
      "lvar": "L:DO328_OH_CB_D27",
      "label": "CAB PRESS BACKUP",
      "amps": "3",
      "sect": "BUS 2"
    },
    {
      "id": "D28",
      "lvar": "L:DO328_OH_CB_D28",
      "label": "FADEC B RH",
      "amps": "1",
      "sect": "BUS 2"
    },
    {
      "id": "E1",
      "lvar": "L:DO328_OH_CB_E1",
      "label": "ENG BLEED LH",
      "amps": "5",
      "sect": "BUS 1"
    },
    {
      "id": "E2",
      "lvar": "L:DO328_OH_CB_E2",
      "label": "ECS PACK LH",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "E3",
      "lvar": "L:DO328_OH_CB_E3",
      "label": "FLOW MODE PRI(X2)",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "E4",
      "lvar": "L:DO328_OH_CB_E4",
      "label": "CAB TEMP CTL",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "E5",
      "lvar": "L:DO328_OH_CB_E5",
      "label": "OXYGEN",
      "amps": "3",
      "sect": "BUS 1"
    },
    {
      "id": "E6",
      "lvar": "L:DO328_OH_CB_E6",
      "label": "ICE PROT AIRF CYCLE",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "E7",
      "lvar": "L:DO328_OH_CB_E7",
      "label": "WIPER LH",
      "amps": "10",
      "sect": "BUS 1"
    },
    {
      "id": "E8",
      "lvar": "L:DO328_OH_CB_E8",
      "label": "WS HEAT SIDE LH",
      "amps": "2",
      "sect": "BUS 1"
    },
    {
      "id": "E9",
      "lvar": "L:DO328_OH_CB_E9",
      "label": "VIB MTR LH",
      "amps": "3",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E10",
      "lvar": "L:DO328_OH_CB_E10",
      "label": "MLS 1",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E11",
      "lvar": "L:DO328_OH_CB_E11",
      "label": "AOA HEAT LH",
      "amps": "10",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E12",
      "lvar": "L:DO328_OH_CB_E12",
      "label": "EL-HORN LH RUD-HORN",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E13",
      "lvar": "L:DO328_OH_CB_E13",
      "label": "PITOT HEAT LH",
      "amps": "10",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E14",
      "lvar": "L:DO328_OH_CB_E14",
      "label": "DE ICE PRSS LH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E15",
      "lvar": "L:DO328_OH_CB_E15",
      "label": "BLEED LEAK DET LH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E16",
      "lvar": "L:DO328_OH_CB_E16",
      "label": "XBLEED AUX(X3)",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E17",
      "lvar": "L:DO328_OH_CB_E17",
      "label": "BLEED LEAK DET RH",
      "amps": "1",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E18",
      "lvar": "L:DO328_OH_CB_E18",
      "label": "DE ICE PRSS RH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E19",
      "lvar": "L:DO328_OH_CB_E19",
      "label": "ICE DET",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E20",
      "lvar": "L:DO328_OH_CB_E20",
      "label": "ICE PROT AIRF SGL",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E21",
      "lvar": "L:DO328_OH_CB_E21",
      "label": "TAT HEAT",
      "amps": "15",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E22",
      "lvar": "L:DO328_OH_CB_E22",
      "label": "WS HEAT SIDE LH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E23",
      "lvar": "L:DO328_OH_CB_E23",
      "label": "WS HEAT SIDE RH",
      "amps": "2",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E24",
      "lvar": "L:DO328_OH_CB_E24",
      "label": "ENG A-ICE LH",
      "amps": "7.5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E25",
      "lvar": "L:DO328_OH_CB_E25",
      "label": "PROXI A/1",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E26",
      "lvar": "L:DO328_OH_CB_E26",
      "label": "PROXI B/1",
      "amps": "5",
      "sect": "ESSENTIAL"
    },
    {
      "id": "E27",
      "lvar": "L:DO328_OH_CB_E27",
      "label": "LDG LTS RH 1",
      "amps": "3",
      "sect": "BUS 2"
    },
    {
      "id": "E28",
      "lvar": "L:DO328_OH_CB_E28",
      "label": "LDG LTS RH 2",
      "amps": "20",
      "sect": "BUS 2"
    }
  ];

  // ../../ts/src/shared/Cb.ts
  var pulled = /* @__PURE__ */ new Set();
  var CB = {
    /** breaker in (not pulled) */
    ok: (id) => !pulled.has(id),
    pulled: () => Array.from(pulled),
    refresh() {
      pulled.clear();
      for (const c of CBS) {
        if (SimVar.GetSimVarValue(c.lvar, "number") > 0.5) {
          pulled.add(c.id);
        }
      }
    }
  };

  // ../../ts/src/shared/MapBus.ts
  function storeGet(k) {
    try {
      return typeof GetStoredData === "function" ? GetStoredData(k) || "" : "";
    } catch (e) {
      return "";
    }
  }

  // ../../ts/src/shared/ElecTopology.ts
  var BUS = {
    "HOT_BUS_1": 1,
    "HOT_BUS_2": 2,
    "HOT_BUS_DISP": 3,
    "MAIN_BUS_1": 4,
    "MAIN_BUS_2": 5,
    "NON_ESS_1": 6,
    "NON_ESS_2": 7,
    "DC_BUS_1": 8,
    "DC_BUS_2": 9,
    "ESS_BUS": 10,
    "EM_PWR_BUS": 11,
    "HYD_SUB_BUS": 12,
    "BACKUP_BUS": 13,
    "AC_BUS_1": 14,
    "AC_BUS_2": 15,
    "TRU_IN": 16,
    "INV_1_OUT": 17,
    "INV_2_OUT": 18,
    "AC115_BUS_1": 19,
    "AC26_BUS_1": 20,
    "AC115_BUS_2": 21,
    "AC26_BUS_2": 22,
    "HYD_A_PWR": 23,
    "HYD_B_PWR": 24
  };

  // ../../ts/src/shared/SimUtil.ts
  var num2 = (name, unit = "number") => SimVar.GetSimVarValue(name, unit);
  var dcOk = (v) => v > 18 && v < 32;
  var busV = (b) => num2(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, "volts");
  var dc = (b) => dcOk(busV(b));

  // ../../ts/src/systems/RefuelLogic.ts
  var num3 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var setL2 = (n, v) => {
    SimVar.SetSimVarValue(n, "number", v);
  };
  var SIDES = ["L", "R"];
  var Slew = class {
    /** first: give the first step on the press (false = the press step comes from elsewhere - the pedestal toggle's step queue) */
    constructor(first = true) {
      this.first = first;
      this.t = 0;
      this.acc = 0;
      this.was = 0;
    }
    /** held toggle -> preselect change (lb): one step on the press, then every 0.2 s, 100 lb steps after 2 s */
    step(dir, dt) {
      if (dir === 0) {
        this.t = 0;
        this.acc = 0;
        this.was = 0;
        return 0;
      }
      let d = 0;
      if (this.was !== dir) {
        this.was = dir;
        this.t = 0;
        this.acc = 0;
        d = this.first ? PRESEL_STEP : 0;
      } else {
        this.t += dt;
        this.acc += dt;
        while (this.acc >= 0.2) {
          this.acc -= 0.2;
          d += this.t > PRESEL_FAST_S ? PRESEL_FAST : PRESEL_STEP;
        }
      }
      return dir * d;
    }
  };
  var RefuelLogic = class {
    constructor() {
      this.presel = 0;
      this.cockpit = false;
      // preselect (lb) and whether it came from the cockpit / EFB
      this.state = 0;
      this.flow = 0;
      this.uplift = 0;
      this.valve = { L: false, R: false };
      this.hi = { L: 0, R: 0 };
      this.conn = false;
      this.live = false;
      this.masterOn = false;
      this.cfg = defaultFuelCfg();
      this.cfgT = -1e9;
      this.wbN = -1;
      this.planFuel = -1;
      this.qty = new Slew(false);
      this.inc = new Slew();
      this.incWas = 0;
      this.sw = { L: 0, R: 0 };
      this.fault = { L: false, R: false };
      this.added = { L: 0, R: 0 };
      this.test = { L: 0, R: 0 };
      // 0 not yet, >0 test running since (ms), -1 passed
      this.wasOn = false;
      this.offT = 0;
      this.first = true;
      this.prevOn = false;
    }
    update(now, dt, tanks2, fq2) {
      const g = tanks2.lbGal, autoMax = Math.round(AUTO_MAX_GAL * g / 10) * 10, wingCap = tanks2.wingCap();
      const clampP = (v) => Math.max(0, Math.min(autoMax, Math.round(v)));
      if (now - this.cfgT > 1e3) {
        this.cfgT = now;
        this.cfg = readFuelCfg(storeGet(FUEL_KEYS.CFG));
        const wb = readWbFuel(storeGet(FUEL_KEYS.WB));
        if (wb) {
          this.planFuel = wb.fuel;
          if (wb.n !== this.wbN) {
            if (this.cfg.src === "simbrief") {
              this.presel = clampP(wb.fuel);
              this.cockpit = true;
            }
            this.wbN = wb.n;
          }
        } else if (this.first) {
          this.wbN = 0;
        }
      }
      if (num3(RF.SET_SRC) > 0.5) {
        setL2(RF.SET_SRC, 0);
        if (this.planFuel >= 0) {
          this.presel = clampP(this.planFuel);
          this.cockpit = true;
        }
      }
      const setReq = num3(RF.SET);
      if (setReq > 0.5) {
        setL2(RF.SET, 0);
        this.presel = clampP(setReq - 1);
        this.cockpit = true;
      }
      const ess = dc("ESS_BUS"), qs = Math.round(num3(RF.QTY_STEP));
      if (qs !== 0) {
        setL2(RF.QTY_STEP, 0);
      }
      const q = ess ? Math.round(num3(RF.QTY_SW)) : 0;
      const dq = this.qty.step(Math.sign(q), dt) + (ess ? Math.max(-10, Math.min(10, qs)) * PRESEL_STEP : 0);
      if (dq !== 0) {
        this.presel = clampP(this.presel + dq);
        this.cockpit = true;
      }
      const ground = num3("SIM ON GROUND", "bool") > 0.5, door = num3(REFUEL_DOOR) > 50;
      if (num3(RF.MASTER) > 0.5 && (!door || !ground)) {
        setL2(RF.MASTER, 0);
      }
      this.masterOn = num3(RF.MASTER) > 0.5 && door && ground;
      const proc = { L: dc("DC_BUS_2"), R: dc("DC_BUS_1") && CB.ok("C1") };
      this.live = this.masterOn && (proc.L || proc.R);
      if (this.masterOn && !this.prevOn) {
        this.uplift = 0;
        this.fault = { L: false, R: false };
        this.added = { L: 0, R: 0 };
        this.test = { L: 0, R: 0 };
      }
      this.prevOn = this.masterOn;
      if (this.masterOn) {
        this.wasOn = true;
        this.offT = now;
      } else if (this.wasOn && now - this.offT > 5e3) {
        this.wasOn = false;
        if (this.cockpit || this.presel > 0) {
          this.presel = 0;
          this.cockpit = false;
        }
      }
      const i = this.live ? Math.round(num3(RF.INC)) : 0;
      if (i !== 0 && this.incWas === 0 && this.cockpit) {
        this.presel = 0;
        this.cockpit = false;
      }
      this.incWas = i;
      const di = this.inc.step(Math.sign(i), dt);
      if (di !== 0) {
        this.presel = clampP(this.presel + di);
        this.cockpit = false;
      }
      for (const s of SIDES) {
        const v = this.live ? Math.round(num3(s === "L" ? RF.SW_L : RF.SW_R)) : 0;
        if (v !== 0 && this.sw[s] === 0 && this.cockpit) {
          this.presel = 0;
          this.cockpit = false;
        }
        this.sw[s] = v;
      }
      const truck = num3(RF.TRUCK) > 0.5 || num3(RF.GSX_TRUCK) > 0.5;
      const lpm = REFUEL_LPM / L_PER_GAL * g * (this.cfg.fast ? 4 : 1);
      const gq = (s) => fq2 ? fq2.gauge[s] : tanks2.total(s);
      const gOk = { L: !isNaN(gq("L")), R: !isNaN(gq("R")) };
      const P = this.presel, wL = gOk.L ? gq("L") : tanks2.total("L"), wR = gOk.R ? gq("R") : tanks2.total("R");
      const half = Math.min(P / 2, autoMax / 2);
      const tgt = { L: half, R: half };
      if (wL > half) {
        tgt.R = Math.min(autoMax / 2, P - wL);
      } else if (wR > half) {
        tgt.L = Math.min(autoMax / 2, P - wR);
      }
      const mode = { L: "", R: "" };
      for (const s of SIDES) {
        const w = tanks2.total(s), sw = this.sw[s], ok = this.live && proc[s] && truck, wg = gOk[s] ? gq(s) : w;
        let open = false;
        if (ok && sw === 0 && P > 0 && !this.fault[s] && gOk[s] && wg < tgt[s] - 0.5) {
          open = true;
          mode[s] = "auto";
        } else if (ok && sw === 1 && w < wingCap - 0.5) {
          open = true;
          mode[s] = "man";
        } else if (ok && sw === -1 && w > DEFUEL_STOP_LB) {
          open = true;
          mode[s] = "def";
        }
        if (open && mode[s] === "auto" && this.test[s] >= 0) {
          const o = s === "L" ? "R" : "L";
          if (this.test[s] === 0 && this.added[s] >= 22 && !(this.test[o] > 0)) {
            this.test[s] = now;
          }
          if (this.test[s] > 0) {
            open = false;
            if (now - this.test[s] > 1500) {
              if (num3(s === "L" ? FAIL.REFUEL_VLV_L : FAIL.REFUEL_VLV_R) > 0.5) {
                this.fault[s] = true;
              } else {
                this.test[s] = -1;
              }
            }
          }
        }
        this.valve[s] = open;
      }
      const nIn = SIDES.filter((s) => this.valve[s] && mode[s] !== "def").length;
      let net = 0;
      for (const s of SIDES) {
        if (!this.valve[s]) {
          continue;
        }
        const w = tanks2.total(s);
        if (mode[s] === "def") {
          const out = tanks2.take(s, Math.min(w - DEFUEL_STOP_LB, DEFUEL_LPM / L_PER_GAL * g * dt / 60), "defuel");
          net -= out;
        } else {
          const r = (mode[s] === "man" && w > autoMax / 2 ? TOPOFF_LPM / L_PER_GAL * g : lpm / nIn) * dt / 60;
          const lim = mode[s] === "auto" ? Math.min(tgt[s] - gq(s), wingCap - w) : wingCap - w;
          const a = tanks2.add(s, Math.max(0, Math.min(r, lim)));
          this.added[s] += a;
          net += a;
        }
      }
      const x = this.live ? Math.round(num3(RF.XFER)) : 0;
      this.conn = x !== 0;
      let xfer = false;
      if (x !== 0) {
        const from = x < 0 ? "R" : "L", to = x < 0 ? "L" : "R";
        const pump = num3(from === "L" ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5 && (to === "L" || num3(FUEL.XFEED_POS) > 0.98);
        if (pump && tanks2.total(from) > 100 && tanks2.total(to) < wingCap - 0.5) {
          const m = tanks2.take(from, Math.min(XFER_LB_MIN * dt / 60, wingCap - tanks2.total(to)), "feed");
          tanks2.add(to, m);
          this.valve[to] = true;
          xfer = true;
        }
      }
      for (const s of SIDES) {
        this.hi[s] = !this.live || !proc[s] ? 0 : this.fault[s] ? 2 : tanks2.total(s) >= wingCap - 1 && (this.sw[s] === 1 || mode[s] !== "") ? 1 : 0;
      }
      this.flow += ((dt > 0 ? net / dt * 60 : 0) - this.flow) * Math.min(1, dt / 0.5);
      if (!this.live) {
        this.flow = 0;
      }
      this.uplift += net;
      const cur = wL + wR;
      const help = this.live && SIDES.some((s) => proc[s] && !gOk[s]);
      this.state = !this.live ? 0 : this.fault.L || this.fault.R ? 7 : help && P > 0 && SIDES.some((s) => !gOk[s] && this.sw[s] === 0) ? 10 : SIDES.some((s) => this.valve[s] && mode[s] === "def") ? 4 : SIDES.some((s) => this.valve[s] && mode[s] === "man") ? 3 : SIDES.some((s) => mode[s] === "auto") ? 2 : xfer ? 5 : !truck && (P > cur + 5 || this.sw.L !== 0 || this.sw.R !== 0) ? 8 : P > 0 && this.uplift > 1 && cur >= Math.min(P, autoMax) - 5 ? 6 : P === 0 || cur >= P - 5 ? 9 : 1;
      setL2(RF.VALVE_L, this.valve.L ? 1 : 0);
      setL2(RF.VALVE_R, this.valve.R ? 1 : 0);
      setL2(RF.HI_L, this.hi.L);
      setL2(RF.HI_R, this.hi.R);
      setL2(RF.POWER, this.masterOn ? (proc.L ? 1 : 0) | (proc.R ? 2 : 0) : 0);
      setL2(RF.STATE, this.state);
      setL2(RF.FLOW, Math.round(this.flow));
      setL2(RF.UPLIFT, Math.round(this.uplift));
      setL2(RF.CONN, this.conn ? 1 : 0);
      setL2(FUEL.PRESEL, this.presel);
      this.first = false;
    }
  };

  // ../../ts/src/systems/TankLogic.ts
  var num4 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var SIM = { L: "FUEL TANK LEFT MAIN QUANTITY", R: "FUEL TANK RIGHT MAIN QUANTITY" };
  var TankLogic = class {
    constructor() {
      this.w = { L: { feed: 0, outer: 0, inner: 0 }, R: { feed: 0, outer: 0, inner: 0 } };
      this.exp = { L: NaN, R: NaN };
      // sim wing quantity (gal) we expect after our own writes
      this.lbGal = 6.7;
    }
    cap() {
      const g = this.lbGal;
      return { feed: TANK_GAL.feed * g, outer: TANK_GAL.outer * g, inner: TANK_GAL.inner * g };
    }
    total(s) {
      const w = this.w[s];
      return w.feed + w.outer + w.inner;
    }
    wingCap() {
      return WING_GAL * this.lbGal;
    }
    /** fill rule: feeder, then outer, then inner */
    fill(s, lb) {
      const w = this.w[s], c = this.cap();
      let left = lb;
      for (const k of ["feed", "outer", "inner"]) {
        const a = Math.min(left, c[k] - w[k]);
        if (a > 0) {
          w[k] += a;
          left -= a;
        }
      }
      return lb - left;
    }
    /** drain in the given order */
    drain(s, lb, order) {
      const w = this.w[s];
      let left = lb;
      for (const k of order) {
        const a = Math.min(left, w[k]);
        if (a > 0) {
          w[k] -= a;
          left -= a;
        }
      }
      return lb - left;
    }
    write(s) {
      const g = this.total(s) / this.lbGal;
      this.exp[s] = g;
      SimVar.SetSimVarValue(SIM[s], "gallons", g);
    }
    /** refuel into a wing (fill rule); returns lb actually added */
    add(s, lb) {
      const a = this.fill(s, lb);
      if (a > 0) {
        this.write(s);
      }
      return a;
    }
    /** take fuel out of a wing: 'defuel' = inner, outer, feeder (F-FU p16); 'feed' = feeder first (ELPMP / engine side) */
    take(s, lb, how) {
      const a = this.drain(s, lb, how === "defuel" ? ["inner", "outer", "feed"] : ["feed", "outer", "inner"]);
      if (a > 0) {
        this.write(s);
      }
      return a;
    }
    /** ~10 Hz: absorb the sim's own changes, run the transfer pumps, publish the tank quantities */
    update(dt) {
      const v = num4("FUEL WEIGHT PER GALLON", "pounds");
      this.lbGal = v > 5 ? v : 6.7;
      for (const s of ["L", "R"]) {
        const g = num4(SIM[s], "gallons");
        if (isNaN(this.exp[s])) {
          this.w[s] = { feed: 0, outer: 0, inner: 0 };
          this.fill(s, g * this.lbGal);
          this.exp[s] = g;
        }
        const d = (g - this.exp[s]) * this.lbGal;
        if (d > 0.05) {
          this.fill(s, d);
        } else if (d < -5e-4) {
          this.drain(s, -d, ["feed", "outer", "inner"]);
        }
        this.exp[s] = g;
        const boost = num4(s === "L" ? FUEL.JET_P_L : FUEL.JET_P_R) > 8.5 || num4(s === "L" ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5;
        const w = this.w[s], c = this.cap();
        if (boost && w.feed < c.feed) {
          const want = Math.min(c.feed - w.feed, TRANSFER_LB_H / 3600 * dt);
          const got = this.drain(s, want, ["inner", "outer"]);
          w.feed += got;
        }
      }
      const L = this.w.L, R = this.w.R;
      setL3(FUEL.Q_FEED_L, L.feed);
      setL3(FUEL.Q_OUTER_L, L.outer);
      setL3(FUEL.Q_INNER_L, L.inner);
      setL3(FUEL.Q_FEED_R, R.feed);
      setL3(FUEL.Q_OUTER_R, R.outer);
      setL3(FUEL.Q_INNER_R, R.inner);
    }
  };
  var setL3 = (n, v) => {
    SimVar.SetSimVarValue(n, "number", Math.round(v * 10) / 10);
  };

  // ../../ts/src/systems/FqLogic.ts
  var FQV = {
    ARINC_S: 5,
    // no data for 5 s = processor failed (T-FU p36)
    ACC_PITCH: 5e-3,
    ACC_BANK: 2e-3,
    ACC_MAX: 0.06,
    ACC_TAU_S: 20,
    // ACCUR reading error (ESTIMATED)
    CONTAM: 0.03
    // water contamination reads high (ESTIMATED)
  };
  var SIDES2 = ["L", "R"];
  var K = {
    L: { proc: FAIL.FQ_PROC_L, unit: FAIL.FQ_UNIT_L, contam: FAIL.FUEL_CONTAM_L, low: FAIL.FUEL_LOWSNS_L, fq: FUEL.FQ_L, mode: FUEL.FQ_MODE_L, gauge: FUEL.FQ_GAUGE_L, calc: FUEL.CALC_L, man: FUEL.MAN_L, eng: 1, bit: 1 },
    R: { proc: FAIL.FQ_PROC_R, unit: FAIL.FQ_UNIT_R, contam: FAIL.FUEL_CONTAM_R, low: FAIL.FUEL_LOWSNS_R, fq: FUEL.FQ_R, mode: FUEL.FQ_MODE_R, gauge: FUEL.FQ_GAUGE_R, calc: FUEL.CALC_R, man: FUEL.MAN_R, eng: 2, bit: 2 }
  };
  var setL4 = (n, v) => {
    SimVar.SetSimVarValue(n, "number", v);
  };
  var FqLogic = class {
    constructor() {
      this.st = {
        L: { offT: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false },
        R: { offT: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false }
      };
      this.last = 0;
      this.init = false;
      /** the processor's reading (lb) per wing, NaN when that processor has failed or is unpowered - RefuelLogic */
      this.gauge = { L: NaN, R: NaN };
      /** gauging valid per wing (the EICAS has data) */
      this.valid = { L: true, R: true };
      /** wing quantity as indicated (gauged or calculated; NaN = dashes) - CasLogic imbalance */
      this.ind = { L: NaN, R: NaN };
    }
    update(now, tanks2) {
      const dt = this.last ? Math.min(1, (now - this.last) / 1e3) : 0.1;
      this.last = now;
      if (!this.init) {
        this.init = true;
        for (const s of SIDES2) {
          setL4(K[s].man, 0);
        }
      }
      const pitchUp = -num2("PLANE PITCH DEGREES", "degrees"), bank = num2("PLANE BANK DEGREES", "degrees");
      let qFail = 0, accur = 0, contamM = 0, lowFail = 0, manOk = 0;
      for (const s of SIDES2) {
        const k = K[s], st = this.st[s];
        const pwr = s === "L" ? dc("DC_BUS_2") : dc("DC_BUS_1") && CB.ok("C1");
        const procFail = num2(k.proc) > 0.5;
        if (pwr) {
          st.offT = -1;
        } else if (st.offT < 0) {
          st.offT = now;
        }
        const noData = !pwr && now - st.offT >= FQV.ARINC_S * 1e3;
        const ok = pwr && !procFail;
        const fail = procFail || noData;
        const unit = num2(k.unit) > 0.5, contam = num2(k.contam) > 0.5;
        const toward = s === "L" ? bank : -bank;
        const eTgt = unit || contam ? Math.max(-FQV.ACC_MAX, Math.min(FQV.ACC_MAX, FQV.ACC_PITCH * pitchUp + FQV.ACC_BANK * toward)) : 0;
        st.err += (eTgt - st.err) * Math.min(1, dt / FQV.ACC_TAU_S);
        if (!unit && !contam) {
          st.err = 0;
        }
        const truth = tanks2.total(s);
        const g = Math.max(0, truth * (1 + st.err + (contam ? FQV.CONTAM : 0)));
        this.gauge[s] = ok ? g : NaN;
        this.valid[s] = !fail;
        const comb = num2(`GENERAL ENG COMBUSTION:${k.eng}`, "bool") > 0.5, used = num2(`GENERAL ENG FUEL USED SINCE START:${k.eng}`, "pounds");
        if (fail && !st.wasFail && !comb && isNaN(st.latch)) {
          st.failBefore = true;
        }
        if (!fail) {
          st.failBefore = false;
        }
        if (!fail && st.wasFail) {
          setL4(k.man, 0);
          st.manSeen = 0;
        }
        st.wasFail = fail;
        const man = Math.round(num2(k.man));
        if (fail && st.failBefore && man > 0 && man !== st.manSeen) {
          st.latch = man - 1;
          st.usedRef = used;
        }
        st.manSeen = man;
        if (comb && isNaN(st.latch) && !fail) {
          st.latch = g;
          st.usedRef = used;
        }
        if (!comb && !fail && st.failBefore === false && !isNaN(st.latch) && man === 0) {
          st.latch = NaN;
        }
        if (used + 0.5 < st.usedRef) {
          st.usedRef = used;
        }
        const calc = isNaN(st.latch) ? NaN : Math.max(0, st.latch - Math.max(0, used - st.usedRef));
        const mode = !fail ? 0 : isNaN(calc) ? 1 : 2;
        this.ind[s] = mode === 0 ? g : mode === 2 ? calc : NaN;
        setL4(k.fq, Math.round(mode === 1 ? 0 : this.ind[s]));
        setL4(k.mode, mode);
        setL4(k.gauge, ok ? Math.round(g) : -1);
        setL4(k.calc, Math.round((isNaN(calc) ? ok ? g : 0 : calc) * 10) / 10);
        if (fail) {
          qFail |= k.bit;
        }
        if (!fail && (unit || contam)) {
          accur |= k.bit;
        }
        if (contam) {
          contamM |= k.bit;
        }
        if (num2(k.low) > 0.5) {
          lowFail |= k.bit;
        }
        if (fail && st.failBefore) {
          manOk |= k.bit;
        }
      }
      setL4(FUEL.QTY_FAIL, qFail);
      setL4(FUEL.QTY_ACCUR, accur);
      setL4(FUEL.CONTAM, contamM);
      setL4(FUEL.LOW_FAIL, lowFail);
      setL4(FUEL.MAN_OK, manOk);
    }
  };

  // gsx_host.ts
  var set = (n, v) => {
    SimVar.SetSimVarValue(n, "number", v);
  };
  for (const i of [8, 9, 10]) {
    set(`ELECTRICAL BUS VOLTAGE:${i}`, 27);
  }
  set("SIM ON GROUND", 1);
  var h = new GsxLogic();
  var tanks = new TankLogic();
  var refuel = new RefuelLogic();
  var fq = new FqLogic();
  window.__gsxHost = h;
  var last = Date.now();
  setInterval(() => {
    const now = Date.now(), dt = Math.min(0.5, (now - last) / 1e3);
    last = now;
    try {
      h.update(now);
      tanks.update(dt);
      fq.update(now, tanks);
      refuel.update(now, dt, tanks, fq);
    } catch (e) {
      console.error(e);
    }
  }, 100);
})();
