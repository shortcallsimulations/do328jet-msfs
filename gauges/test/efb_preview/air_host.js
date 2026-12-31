(() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropSymbols = Object.getOwnPropertySymbols;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __propIsEnum = Object.prototype.propertyIsEnumerable;
  var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
  var __spreadValues = (a, b2) => {
    for (var prop in b2 || (b2 = {}))
      if (__hasOwnProp.call(b2, prop))
        __defNormalProp(a, prop, b2[prop]);
    if (__getOwnPropSymbols)
      for (var prop of __getOwnPropSymbols(b2)) {
        if (__propIsEnum.call(b2, prop))
          __defNormalProp(a, prop, b2[prop]);
      }
    return a;
  };

  // ../../ts/src/shared/OhGen.ts
  var OHX = {
    "NONESS_1": "L:DO328_OH_NONESS_1",
    "NONESS_2": "L:DO328_OH_NONESS_2",
    "DC_TIE": "L:DO328_OH_DC_TIE",
    "GEN_LH": "L:DO328_OH_GEN_LH",
    "BAT_1": "L:DO328_OH_BAT_1",
    "EXT_DC": "L:DO328_OH_EXT_DC",
    "GEN_APU": "L:DO328_OH_GEN_APU",
    "BAT_2": "L:DO328_OH_BAT_2",
    "GEN_RH": "L:DO328_OH_GEN_RH",
    "ALT_LH": "L:DO328_OH_ALT_LH",
    "TRU": "L:DO328_OH_TRU",
    "TRU_GUARD": "L:DO328_OH_TRU_GUARD",
    "ALT_RH": "L:DO328_OH_ALT_RH",
    "AC_TIE": "L:DO328_OH_AC_TIE",
    "EXT_AC": "L:DO328_OH_EXT_AC",
    "INV_1": "L:DO328_OH_INV_1",
    "INV_2": "L:DO328_OH_INV_2",
    "APU_MASTER": "L:DO328_OH_APU_MASTER",
    "APU_STOP": "L:DO328_OH_APU_STOP",
    "APU_START": "L:DO328_OH_APU_START",
    "DETECTOR_TEST": "L:DO328_OH_DETECTOR_TEST",
    "ENG_AI_LH": "L:DO328_OH_ENG_AI_LH",
    "ENG_AI_RH": "L:DO328_OH_ENG_AI_RH",
    "WSHLD_1": "L:DO328_OH_WSHLD_1",
    "WSHLD_2": "L:DO328_OH_WSHLD_2",
    "AIRFOIL_LH": "L:DO328_OH_AIRFOIL_LH",
    "AIRFOIL_RH": "L:DO328_OH_AIRFOIL_RH",
    "PROBES_1": "L:DO328_OH_PROBES_1",
    "PROBES_2": "L:DO328_OH_PROBES_2",
    "PROBES_STBY": "L:DO328_OH_PROBES_STBY",
    "DEICE_CYCLE": "L:DO328_OH_DEICE_CYCLE",
    "DEICE_SINGLE": "L:DO328_OH_DEICE_SINGLE",
    "HORN_LH": "L:DO328_OH_HORN_LH",
    "HORN_RH": "L:DO328_OH_HORN_RH",
    "FUEL_XFEED_SEL": "L:DO328_OH_FUEL_XFEED_SEL",
    "FUEL_AUTO_LH": "L:DO328_OH_FUEL_AUTO_LH",
    "FUEL_AUTO_RH": "L:DO328_OH_FUEL_AUTO_RH",
    "ELPMP_LH": "L:DO328_OH_ELPMP_LH",
    "JETPMP_LH": "L:DO328_OH_JETPMP_LH",
    "JETPMP_RH": "L:DO328_OH_JETPMP_RH",
    "ELPMP_RH": "L:DO328_OH_ELPMP_RH",
    "HYD_SYS_A": "L:DO328_OH_HYD_SYS_A",
    "HYD_ALT_BRK": "L:DO328_OH_HYD_ALT_BRK",
    "HYD_STBY": "L:DO328_OH_HYD_STBY",
    "HYD_SYS_B": "L:DO328_OH_HYD_SYS_B",
    "FIRE_LH": "L:DO328_OH_FIRE_LH",
    "FIRE_LH_COVER": "L:DO328_OH_FIRE_LH_COVER",
    "FIRE_APU": "L:DO328_OH_FIRE_APU",
    "FIRE_APU_COVER": "L:DO328_OH_FIRE_APU_COVER",
    "FIRE_CARGO": "L:DO328_OH_FIRE_CARGO",
    "FIRE_CARGO_COVER": "L:DO328_OH_FIRE_CARGO_COVER",
    "FIRE_RH": "L:DO328_OH_FIRE_RH",
    "FIRE_RH_COVER": "L:DO328_OH_FIRE_RH_COVER",
    "TEST_LH": "L:DO328_OH_TEST_LH",
    "TEST_APU": "L:DO328_OH_TEST_APU",
    "TEST_CARGO": "L:DO328_OH_TEST_CARGO",
    "TEST_RH": "L:DO328_OH_TEST_RH",
    "SQUIB_LH_BTL1": "L:DO328_OH_SQUIB_LH_BTL1",
    "SQUIB_LH_BTL2": "L:DO328_OH_SQUIB_LH_BTL2",
    "SQUIB_APU": "L:DO328_OH_SQUIB_APU",
    "SQUIB_CARGO": "L:DO328_OH_SQUIB_CARGO",
    "SQUIB_RH_BTL1": "L:DO328_OH_SQUIB_RH_BTL1",
    "SQUIB_RH_BTL2": "L:DO328_OH_SQUIB_RH_BTL2",
    "SELCAL": "L:DO328_OH_SELCAL",
    "SELCAL_RESET": "L:DO328_OH_SELCAL_RESET",
    "CALL_EMG": "L:DO328_OH_CALL_EMG",
    "CALL_CABIN": "L:DO328_OH_CALL_CABIN",
    "CALL_GND": "L:DO328_OH_CALL_GND",
    "ELV_SET": "L:DO328_OH_ELV_SET",
    "PRESS_AUTO_MAN": "L:DO328_OH_PRESS_AUTO_MAN",
    "MAN_CAB_ALT": "L:DO328_OH_MAN_CAB_ALT",
    "CAB_DUMP": "L:DO328_OH_CAB_DUMP",
    "CAB_DUMP_GUARD": "L:DO328_OH_CAB_DUMP_GUARD",
    "PED_FLOOD_DIM": "L:DO328_OH_PED_FLOOD_DIM",
    "CVR_TEST": "L:DO328_OH_CVR_TEST",
    "CVR_ERASE": "L:DO328_OH_CVR_ERASE",
    "OXY_PAX_SUPPLY": "L:DO328_OH_OXY_PAX_SUPPLY",
    "OXY_PAX_SUPPLY_GUARD": "L:DO328_OH_OXY_PAX_SUPPLY_GUARD",
    "OXY_DROPOUT": "L:DO328_OH_OXY_DROPOUT",
    "OXY_DROPOUT_GUARD": "L:DO328_OH_OXY_DROPOUT_GUARD",
    "FAN_RECIRC": "L:DO328_OH_FAN_RECIRC",
    "FAN_EFIS": "L:DO328_OH_FAN_EFIS",
    "FAN_AVIONIC": "L:DO328_OH_FAN_AVIONIC",
    "TEMP_CABIN_MAN": "L:DO328_OH_TEMP_CABIN_MAN",
    "FLOW_MODE": "L:DO328_OH_FLOW_MODE",
    "TEMP_COCKPIT_MAN": "L:DO328_OH_TEMP_COCKPIT_MAN",
    "TEMP_SEL_CABIN": "L:DO328_OH_TEMP_SEL_CABIN",
    "TEMP_SEL_COCKPIT": "L:DO328_OH_TEMP_SEL_COCKPIT",
    "PACK_LH": "L:DO328_OH_PACK_LH",
    "PACK_RH": "L:DO328_OH_PACK_RH",
    "XBLEED": "L:DO328_OH_XBLEED",
    "BLEED_LH": "L:DO328_OH_BLEED_LH",
    "BLEED_EXT": "L:DO328_OH_BLEED_EXT",
    "BLEED_APU": "L:DO328_OH_BLEED_APU",
    "BLEED_RH": "L:DO328_OH_BLEED_RH",
    "DIM_EFIS1": "L:DO328_OH_DIM_EFIS1",
    "DIM_EFIS1_INNER": "L:DO328_OH_DIM_EFIS1_INNER",
    "DIM_EICAS": "L:DO328_OH_DIM_EICAS",
    "DIM_STBY": "L:DO328_OH_DIM_STBY",
    "DIM_FLOOD": "L:DO328_OH_DIM_FLOOD",
    "EFIS1_PFD_MFD": "L:DO328_OH_EFIS1_PFD_MFD",
    "WIPER_L": "L:DO328_OH_WIPER_L",
    "ENG_CONT_LH": "L:DO328_OH_ENG_CONT_LH",
    "ENG_START_LH": "L:DO328_OH_ENG_START_LH",
    "ENG_START_RH": "L:DO328_OH_ENG_START_RH",
    "ENG_CONT_RH": "L:DO328_OH_ENG_CONT_RH",
    "ENG_MODE_LH": "L:DO328_OH_ENG_MODE_LH",
    "ENG_MODE_RH": "L:DO328_OH_ENG_MODE_RH",
    "LT_ANTICOLL": "L:DO328_OH_LT_ANTICOLL",
    "LT_NAV": "L:DO328_OH_LT_NAV",
    "LT_STROBE": "L:DO328_OH_LT_STROBE",
    "LT_LOGO": "L:DO328_OH_LT_LOGO",
    "LT_LAND_LH": "L:DO328_OH_LT_LAND_LH",
    "LT_LAND_RH": "L:DO328_OH_LT_LAND_RH",
    "LT_TAXI": "L:DO328_OH_LT_TAXI",
    "LT_WING": "L:DO328_OH_LT_WING",
    "LT_CKP": "L:DO328_OH_LT_CKP",
    "LT_LAMPTEST": "L:DO328_OH_LT_LAMPTEST",
    "LT_ANNUN": "L:DO328_OH_LT_ANNUN",
    "SIGN_SEATBELT": "L:DO328_OH_SIGN_SEATBELT",
    "SIGN_NOSMOKING": "L:DO328_OH_SIGN_NOSMOKING",
    "EMG_LIGHTS": "L:DO328_OH_EMG_LIGHTS",
    "DIM_INSTR_1": "L:DO328_OH_DIM_INSTR_1",
    "DIM_INSTR_1_INNER": "L:DO328_OH_DIM_INSTR_1_INNER",
    "DIM_INSTR_2": "L:DO328_OH_DIM_INSTR_2",
    "DIM_OVERH": "L:DO328_OH_DIM_OVERH",
    "DIM_EFIS2": "L:DO328_OH_DIM_EFIS2",
    "DIM_EFIS2_INNER": "L:DO328_OH_DIM_EFIS2_INNER",
    "EFIS2_PFD_MFD": "L:DO328_OH_EFIS2_PFD_MFD",
    "WIPER_R": "L:DO328_OH_WIPER_R"
  };
  var LTX = {
    "NONESS_1_BAR": "L:DO328_LT_NONESS_1_BAR",
    "NONESS_1_OFF": "L:DO328_LT_NONESS_1_OFF",
    "NONESS_2_BAR": "L:DO328_LT_NONESS_2_BAR",
    "NONESS_2_OFF": "L:DO328_LT_NONESS_2_OFF",
    "ESS_TRU": "L:DO328_LT_ESS_TRU",
    "DC_TIE_CLOSED": "L:DO328_LT_DC_TIE_CLOSED",
    "DC_TIE_OPEN": "L:DO328_LT_DC_TIE_OPEN",
    "GEN_LH_FAIL": "L:DO328_LT_GEN_LH_FAIL",
    "GEN_LH_OFF": "L:DO328_LT_GEN_LH_OFF",
    "BAT_1_FAIL": "L:DO328_LT_BAT_1_FAIL",
    "BAT_1_OFF": "L:DO328_LT_BAT_1_OFF",
    "EXT_DC_AVAIL": "L:DO328_LT_EXT_DC_AVAIL",
    "EXT_DC_ON": "L:DO328_LT_EXT_DC_ON",
    "GEN_APU_FAIL": "L:DO328_LT_GEN_APU_FAIL",
    "GEN_APU_ON": "L:DO328_LT_GEN_APU_ON",
    "BAT_2_FAIL": "L:DO328_LT_BAT_2_FAIL",
    "BAT_2_OFF": "L:DO328_LT_BAT_2_OFF",
    "GEN_RH_FAIL": "L:DO328_LT_GEN_RH_FAIL",
    "GEN_RH_OFF": "L:DO328_LT_GEN_RH_OFF",
    "ALT_LH_FAIL": "L:DO328_LT_ALT_LH_FAIL",
    "ALT_LH_OFF": "L:DO328_LT_ALT_LH_OFF",
    "ALT_RH_FAIL": "L:DO328_LT_ALT_RH_FAIL",
    "ALT_RH_OFF": "L:DO328_LT_ALT_RH_OFF",
    "AC_TIE_CLOSED": "L:DO328_LT_AC_TIE_CLOSED",
    "AC_TIE_OPEN": "L:DO328_LT_AC_TIE_OPEN",
    "EXT_AC_AVAIL": "L:DO328_LT_EXT_AC_AVAIL",
    "EXT_AC_ON": "L:DO328_LT_EXT_AC_ON",
    "INV_1_FAIL": "L:DO328_LT_INV_1_FAIL",
    "INV_1_OFF": "L:DO328_LT_INV_1_OFF",
    "INV_2_FAIL": "L:DO328_LT_INV_2_FAIL",
    "INV_2_OFF": "L:DO328_LT_INV_2_OFF",
    "APU_MASTER_ON": "L:DO328_LT_APU_MASTER_ON",
    "APU_START_READY": "L:DO328_LT_APU_START_READY",
    "APU_START_START": "L:DO328_LT_APU_START_START",
    "DETECTOR_TEST_FAIL": "L:DO328_LT_DETECTOR_TEST_FAIL",
    "DETECTOR_TEST_ICE": "L:DO328_LT_DETECTOR_TEST_ICE",
    "ENG_AI_LH_ON": "L:DO328_LT_ENG_AI_LH_ON",
    "ENG_AI_RH_ON": "L:DO328_LT_ENG_AI_RH_ON",
    "WSHLD_1_FAIL": "L:DO328_LT_WSHLD_1_FAIL",
    "WSHLD_1_OFF": "L:DO328_LT_WSHLD_1_OFF",
    "WSHLD_2_FAIL": "L:DO328_LT_WSHLD_2_FAIL",
    "WSHLD_2_OFF": "L:DO328_LT_WSHLD_2_OFF",
    "AIRFOIL_LH_BAR": "L:DO328_LT_AIRFOIL_LH_BAR",
    "AIRFOIL_LH_OFF": "L:DO328_LT_AIRFOIL_LH_OFF",
    "AIRFOIL_RH_BAR": "L:DO328_LT_AIRFOIL_RH_BAR",
    "AIRFOIL_RH_OFF": "L:DO328_LT_AIRFOIL_RH_OFF",
    "PROBES_1_FAIL": "L:DO328_LT_PROBES_1_FAIL",
    "PROBES_1_OFF": "L:DO328_LT_PROBES_1_OFF",
    "PROBES_2_FAIL": "L:DO328_LT_PROBES_2_FAIL",
    "PROBES_2_OFF": "L:DO328_LT_PROBES_2_OFF",
    "PROBES_STBY_FAIL": "L:DO328_LT_PROBES_STBY_FAIL",
    "PROBES_STBY_OFF": "L:DO328_LT_PROBES_STBY_OFF",
    "DEICE_SINGLE_ON": "L:DO328_LT_DEICE_SINGLE_ON",
    "HORN_LH_FAIL": "L:DO328_LT_HORN_LH_FAIL",
    "HORN_LH_ON": "L:DO328_LT_HORN_LH_ON",
    "HORN_RH_FAIL": "L:DO328_LT_HORN_RH_FAIL",
    "HORN_RH_ON": "L:DO328_LT_HORN_RH_ON",
    "FUEL_SOV_LH_OPEN": "L:DO328_LT_FUEL_SOV_LH_OPEN",
    "FUEL_SOV_LH_CLOSED": "L:DO328_LT_FUEL_SOV_LH_CLOSED",
    "FUEL_XFEED_OPEN": "L:DO328_LT_FUEL_XFEED_OPEN",
    "FUEL_XFEED_CLOSED": "L:DO328_LT_FUEL_XFEED_CLOSED",
    "FUEL_SOV_RH_OPEN": "L:DO328_LT_FUEL_SOV_RH_OPEN",
    "FUEL_SOV_RH_CLOSED": "L:DO328_LT_FUEL_SOV_RH_CLOSED",
    "FUEL_AUTO_LH_FAIL": "L:DO328_LT_FUEL_AUTO_LH_FAIL",
    "FUEL_AUTO_LH_OFF": "L:DO328_LT_FUEL_AUTO_LH_OFF",
    "FUEL_AUTO_RH_FAIL": "L:DO328_LT_FUEL_AUTO_RH_FAIL",
    "FUEL_AUTO_RH_OFF": "L:DO328_LT_FUEL_AUTO_RH_OFF",
    "ELPMP_LH_FAIL": "L:DO328_LT_ELPMP_LH_FAIL",
    "ELPMP_LH_ON": "L:DO328_LT_ELPMP_LH_ON",
    "JETPMP_LH_FAIL": "L:DO328_LT_JETPMP_LH_FAIL",
    "JETPMP_LH_OFF": "L:DO328_LT_JETPMP_LH_OFF",
    "JETPMP_RH_FAIL": "L:DO328_LT_JETPMP_RH_FAIL",
    "JETPMP_RH_OFF": "L:DO328_LT_JETPMP_RH_OFF",
    "ELPMP_RH_FAIL": "L:DO328_LT_ELPMP_RH_FAIL",
    "ELPMP_RH_ON": "L:DO328_LT_ELPMP_RH_ON",
    "HYD_SYS_A_OFF": "L:DO328_LT_HYD_SYS_A_OFF",
    "HYD_ALT_BRK_ALT_BRK": "L:DO328_LT_HYD_ALT_BRK_ALT_BRK",
    "HYD_SYS_B_OFF": "L:DO328_LT_HYD_SYS_B_OFF",
    "FIRE_LH_FIRE": "L:DO328_LT_FIRE_LH_FIRE",
    "FIRE_APU_FIRE": "L:DO328_LT_FIRE_APU_FIRE",
    "FIRE_CARGO_FIRE": "L:DO328_LT_FIRE_CARGO_FIRE",
    "FIRE_RH_FIRE": "L:DO328_LT_FIRE_RH_FIRE",
    "SQUIB_LH_BTL1_SQUIB": "L:DO328_LT_SQUIB_LH_BTL1_SQUIB",
    "SQUIB_LH_BTL1_DIS": "L:DO328_LT_SQUIB_LH_BTL1_DIS",
    "SQUIB_LH_BTL1_AGN": "L:DO328_LT_SQUIB_LH_BTL1_AGN",
    "SQUIB_LH_BTL2_SQUIB": "L:DO328_LT_SQUIB_LH_BTL2_SQUIB",
    "SQUIB_LH_BTL2_DIS": "L:DO328_LT_SQUIB_LH_BTL2_DIS",
    "SQUIB_LH_BTL2_AGN": "L:DO328_LT_SQUIB_LH_BTL2_AGN",
    "LOOP_LH_FAIL": "L:DO328_LT_LOOP_LH_FAIL",
    "SQUIB_APU_SQUIB": "L:DO328_LT_SQUIB_APU_SQUIB",
    "SQUIB_APU_DIS": "L:DO328_LT_SQUIB_APU_DIS",
    "SQUIB_APU_AGN": "L:DO328_LT_SQUIB_APU_AGN",
    "LOOP_APU_FAIL": "L:DO328_LT_LOOP_APU_FAIL",
    "LOOP_CARGO_FAIL": "L:DO328_LT_LOOP_CARGO_FAIL",
    "SQUIB_CARGO_SQUIB": "L:DO328_LT_SQUIB_CARGO_SQUIB",
    "SQUIB_CARGO_DIS": "L:DO328_LT_SQUIB_CARGO_DIS",
    "SQUIB_CARGO_AGN": "L:DO328_LT_SQUIB_CARGO_AGN",
    "LOOP_RH_FAIL": "L:DO328_LT_LOOP_RH_FAIL",
    "SQUIB_RH_BTL1_SQUIB": "L:DO328_LT_SQUIB_RH_BTL1_SQUIB",
    "SQUIB_RH_BTL1_DIS": "L:DO328_LT_SQUIB_RH_BTL1_DIS",
    "SQUIB_RH_BTL1_AGN": "L:DO328_LT_SQUIB_RH_BTL1_AGN",
    "SQUIB_RH_BTL2_SQUIB": "L:DO328_LT_SQUIB_RH_BTL2_SQUIB",
    "SQUIB_RH_BTL2_DIS": "L:DO328_LT_SQUIB_RH_BTL2_DIS",
    "SQUIB_RH_BTL2_AGN": "L:DO328_LT_SQUIB_RH_BTL2_AGN",
    "SELCAL_HF": "L:DO328_LT_SELCAL_HF",
    "SELCAL_VHF2": "L:DO328_LT_SELCAL_VHF2",
    "CALL_EMG_CALL": "L:DO328_LT_CALL_EMG_CALL",
    "CALL_CABIN_CALL": "L:DO328_LT_CALL_CABIN_CALL",
    "CALL_GND_CALL": "L:DO328_LT_CALL_GND_CALL",
    "PRESS_AUTO_MAN_MAN": "L:DO328_LT_PRESS_AUTO_MAN_MAN",
    "CAB_DUMP_DUMP": "L:DO328_LT_CAB_DUMP_DUMP",
    "CVR_TEST_TEST": "L:DO328_LT_CVR_TEST_TEST",
    "CVR_HOLD": "L:DO328_LT_CVR_HOLD",
    "OXY_PAX_SUPPLY_OFF": "L:DO328_LT_OXY_PAX_SUPPLY_OFF",
    "FAN_RECIRC_OFF": "L:DO328_LT_FAN_RECIRC_OFF",
    "FAN_EFIS_FAIL": "L:DO328_LT_FAN_EFIS_FAIL",
    "FAN_EFIS_OFF": "L:DO328_LT_FAN_EFIS_OFF",
    "FAN_AVIONIC_FAIL": "L:DO328_LT_FAN_AVIONIC_FAIL",
    "FAN_AVIONIC_OFF": "L:DO328_LT_FAN_AVIONIC_OFF",
    "TEMP_CABIN_MAN_MAN": "L:DO328_LT_TEMP_CABIN_MAN_MAN",
    "FLOW_MODE_HIGH": "L:DO328_LT_FLOW_MODE_HIGH",
    "TEMP_COCKPIT_MAN_MAN": "L:DO328_LT_TEMP_COCKPIT_MAN_MAN",
    "PACK_LH_BAR": "L:DO328_LT_PACK_LH_BAR",
    "PACK_LH_OFF": "L:DO328_LT_PACK_LH_OFF",
    "PACK_RH_BAR": "L:DO328_LT_PACK_RH_BAR",
    "PACK_RH_OFF": "L:DO328_LT_PACK_RH_OFF",
    "XBLEED_OPEN": "L:DO328_LT_XBLEED_OPEN",
    "XBLEED_CLOSED": "L:DO328_LT_XBLEED_CLOSED",
    "BLEED_LH_BAR": "L:DO328_LT_BLEED_LH_BAR",
    "BLEED_LH_OFF": "L:DO328_LT_BLEED_LH_OFF",
    "BLEED_EXT_EXT": "L:DO328_LT_BLEED_EXT_EXT",
    "BLEED_APU_AVAIL": "L:DO328_LT_BLEED_APU_AVAIL",
    "BLEED_APU_ON": "L:DO328_LT_BLEED_APU_ON",
    "BLEED_RH_BAR": "L:DO328_LT_BLEED_RH_BAR",
    "BLEED_RH_OFF": "L:DO328_LT_BLEED_RH_OFF",
    "ENG_CONT_LH_CONT": "L:DO328_LT_ENG_CONT_LH_CONT",
    "ENG_CONT_LH_IG1": "L:DO328_LT_ENG_CONT_LH_IG1",
    "ENG_CONT_LH_IG2": "L:DO328_LT_ENG_CONT_LH_IG2",
    "ENG_START_LH_START": "L:DO328_LT_ENG_START_LH_START",
    "ENG_START_RH_START": "L:DO328_LT_ENG_START_RH_START",
    "ENG_CONT_RH_CONT": "L:DO328_LT_ENG_CONT_RH_CONT",
    "ENG_CONT_RH_IG1": "L:DO328_LT_ENG_CONT_RH_IG1",
    "ENG_CONT_RH_IG2": "L:DO328_LT_ENG_CONT_RH_IG2",
    "EMG_NOT_ARM_NOT_ARM": "L:DO328_LT_EMG_NOT_ARM_NOT_ARM"
  };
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
    STALL_LH: "L:DO328_FAIL_STALL_LH",
    STALL_RH: "L:DO328_FAIL_STALL_RH",
    // v1.83 compressor stall (FadecLogic: surges above ~MAX CRUISE)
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
  var ELEC = {
    DCV_1: "L:DO328_ELEC_DCV_1",
    DCV_2: "L:DO328_ELEC_DCV_2",
    // overhead DC voltmeters 21PX / 20PX (MAIN BUS 1 / 2), 0 when unpowered
    HOST_ALIVE: "L:DO328_ELEC_HOST_ALIVE",
    // systems host heartbeat (seconds since load)
    TIE_AUTO: "L:DO328_ELEC_TIE_AUTO",
    // BPCU closed the tie automatically
    ESS_SRC: "L:DO328_ELEC_ESS_SRC",
    // 0 none, 1 MAIN 1 (10PP-A), 2 MAIN 2 (10PP-B), 3 TRU
    LAMP_TEST: "L:DO328_LAMP_TEST",
    // annunciator test: overhead LAMP TEST held (LightLogic) or the EFB chip
    LAMP_TEST_EFB: "L:DO328_LAMP_TEST_EFB"
    // EFB lamp-test chip (LightLogic ORs it in)
  };
  var APU = {
    N: "L:DO328_APU_N",
    // % RPM
    EGT: "L:DO328_APU_EGT",
    // deg C
    STATE: "L:DO328_APU_STATE",
    // 0 off, 1 starting, 2 running, 3 shutting down
    AVAIL: "L:DO328_APU_AVAIL",
    // ECU 'ready' (>= 94.5 % + ignition-off delay): READY light, APU BLEED AVAIL, generator
    FUEL_SOV: "L:DO328_APU_FUEL_SOV",
    // APU fuel shut-off valve open (MASTER, HOT BUS 7PP)
    STARTER: "L:DO328_APU_STARTER",
    // starter/generator in start mode (0-50 %)
    FAULT: "L:DO328_APU_FAULT",
    // 0 none, 1 no light-off (start aborted), 2 automatic shutdown (failure)
    /** EICAS pass: ECU fault cause for the APU page boxes: 0 none, 1 OVERSPEED, 2 OVERTEMP EGT, 3 OVERCURRENT ECU, 4 OIL PRESS LOW,
     *  5 OIL TEMP HIGH (FAIL.APU value 1..5 picks the cause; 1 = OVERTEMP EGT for the old on/off injection) */
    CAUSE: "L:DO328_APU_CAUSE",
    /** limit exceeded in flight without shutdown (APU LIMIT EXCEED): F-APU p2 - only an overspeed shuts the APU down in flight */
    LIMIT: "L:DO328_APU_LIMIT"
  };
  var ICE = {
    SIGNAL: "L:DO328_ICE_SIGNAL",
    // ICE light signal (detector: 60 s per detection)
    DETECTED: "L:DO328_ICE_DETECTED",
    // blue ICE DETECTED message (held 5 min after the last detection)
    DET_UNPWR: "L:DO328_ICE_DET_UNPWR",
    // v0.22: detector without its 115 VAC BUS 1 supply / CB E19 while the ESS BUS is up (-> ICE DETECTOR FAIL)
    CONDITIONS: "L:DO328_ICE_CONDITIONS",
    // icing conditions at the detector probe (debug)
    TEST: "L:DO328_ICE_TEST",
    // detector test running
    ENG_AI_L: "L:DO328_ICE_ENG_AI_L",
    ENG_AI_R: "L:DO328_ICE_ENG_AI_R",
    // nacelle / intake anti-ice valves open
    WSHLD_1: "L:DO328_ICE_WSHLD_1",
    WSHLD_2: "L:DO328_ICE_WSHLD_2",
    // heating
    PROBE_1: "L:DO328_ICE_PROBE_1",
    PROBE_2: "L:DO328_ICE_PROBE_2",
    PROBE_S: "L:DO328_ICE_PROBE_S",
    HORN_L: "L:DO328_ICE_HORN_L",
    HORN_R: "L:DO328_ICE_HORN_R",
    BLEED_L: "L:DO328_ICE_BLEED_L",
    BLEED_R: "L:DO328_ICE_BLEED_R",
    // de-ice bleed SOV open
    BLEED_P: "L:DO328_ICE_BLEED_P",
    // de-ice bleed pressure available (0 none, 1 LH, 2 RH, 3 both)
    MODE: "L:DO328_ICE_MODE",
    // airfoil de-icer: 0 OFF, 1 SLOW, 2 FAST, 3 SINGLE
    STEP: "L:DO328_ICE_STEP",
    // boot group inflating 1..5 (0 none): OSW, stab 1, stab 2, MSW + pylon, ISW + pylon
    CYCLE_T: "L:DO328_ICE_CYCLE_T",
    // seconds into the current de-icing period
    BOOTS_FAIL: "L:DO328_ICE_BOOTS_FAIL"
    // AIRFOIL DEICE FAIL (a group did not inflate)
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
  var FIRE = {
    WARN_LH: "L:DO328_FIRE_WARN_LH",
    WARN_RH: "L:DO328_FIRE_WARN_RH",
    WARN_APU: "L:DO328_FIRE_WARN_APU",
    WARN_CARGO: "L:DO328_FIRE_WARN_CARGO",
    ARM_LH: "L:DO328_FIRE_ARM_LH",
    ARM_RH: "L:DO328_FIRE_ARM_RH",
    ARM_APU: "L:DO328_FIRE_ARM_APU",
    ARM_CARGO: "L:DO328_FIRE_ARM_CARGO",
    // fire button OUT
    LATCH_LH: "L:DO328_FIRE_LATCH_LH",
    LATCH_RH: "L:DO328_FIRE_LATCH_RH",
    // fuel SOV / GEN / ALT / bleed held off until the engine has stopped
    BTL: "L:DO328_FIRE_BTL",
    // discharged bottles bit mask: 1 LH1, 2 LH2, 4 RH1, 8 RH2, 16 APU, 32 CARGO HR, 64 CARGO metered
    MASTER_WARN: "L:DO328_FIRE_MASTER_WARN",
    BELL: "L:DO328_FIRE_BELL",
    // fire warning active / fire bell sounding (no sound yet)
    RECHARGE: "L:DO328_FIRE_RECHARGE"
    // EFB command: refill all bottles
  };
  var ENG = {
    START_L: "L:DO328_ENG_START_L",
    START_R: "L:DO328_ENG_START_R",
    // 0 idle, 1 cranking (ATS valve open), 2 light-up (fuel + ign), 3 vent
    IGN_L: "L:DO328_ENG_IGN_L",
    IGN_R: "L:DO328_ENG_IGN_R",
    // igniters: bit 1 IG1, bit 2 IG2
    ATS_L: "L:DO328_ENG_ATS_L",
    ATS_R: "L:DO328_ENG_ATS_R",
    // start valve open
    START_P: "L:DO328_ENG_START_P",
    // starting air pressure, psig (APU / external / cross-bleed duct)
    // v0.26b FADEC (FadecLogic.ts): the thrust lever is virtual (throttle key events intercepted); GENERAL ENG THROTTLE LEVER POSITION
    // is now the FADEC's command to the sim engine, NOT the lever - lever-angle logic reads these
    TLA_1: "L:DO328_TLA_1",
    TLA_2: "L:DO328_TLA_2",
    // thrust lever, % of travel IDLE (0) .. TAKE OFF (100)
    FLOOR_1: "L:DO328_FADEC_FLOOR_1",
    FLOOR_2: "L:DO328_FADEC_FLOOR_2",
    // flight-idle throttle floor, % (diagnostic)
    N1TGT_1: "L:DO328_FADEC_N1TGT_1",
    N1TGT_2: "L:DO328_FADEC_N1TGT_2",
    // v0.85c FADEC N1 target in flight, % (rating schedule; diagnostic)
    ITT_ADD_1: "L:DO328_ENG_ITT_ADD_1",
    ITT_ADD_2: "L:DO328_ENG_ITT_ADD_2",
    // v1.83 compressor stall: deg C added to the sim's ITT on the EICAS
    STALL_1: "L:DO328_ENG_STALL_1",
    STALL_2: "L:DO328_ENG_STALL_2",
    // v1.83 compressor stall state: 0 none, 1 stall-prone (failed), 2 surging
    SND_STALL_1: "L:DO328_SND_ENG_STALL_1",
    SND_STALL_2: "L:DO328_SND_ENG_STALL_2",
    // v1.83 surge bang (sound.xml one-shot, ~0.6 s)
    GUST_LOCK: "L:DO328_GUST_LOCK"
    // v0.40 gust lock lever (make_cfg quad_components): 1 = ON, holds both thrust levers at IDLE
  };
  var tlaPct = (deg) => (deg - 8) / 0.62;
  var CAB = {
    /** FA panel toggles: L:var 0/1(/2), lever position = (L + default) % positions, 0 = lever up (shared/FaPanel FA_SW) */
    FA: (id) => `L:DO328_FA_${id}`,
    FA_TEMP: "L:DO328_FA_TEMP",
    // TEMP ADJUST knob -1 COLD .. +1 HOT = -5 .. +5 deg C on the cabin target (AUTO only)
    FA_LAMPTEST: "L:DO328_FA_LAMPTEST",
    // LAMP TEST (held)
    FA_LT: (id) => `L:DO328_FA_LT_${id}`,
    // panel lamps ON NOTARM CALL_L CALL_R TOILET CAPT WATER WASTE
    CAB_LH: "L:DO328_LTS_CAB_LH",
    CAB_RH: "L:DO328_LTS_CAB_RH",
    CAB_CENT: "L:DO328_LTS_CAB_CENT",
    // fluorescent strips (x CAB DIM)
    DOME_A: "L:DO328_LTS_DOME_A",
    DOME_B: "L:DO328_LTS_DOME_B",
    // boarding domes 5LJ / 7LJ and 4LJ / 6LJ / 8LJ (+ emergency lamps)
    LAV: "L:DO328_LTS_LAV",
    LAV_MIRROR: "L:DO328_LTS_LAV_MIRROR",
    // toilet light 13LJ (boarding) / 17LJ above the basin (door locked)
    PSU_PWR_L: "L:DO328_PSU_PWR_L",
    PSU_PWR_R: "L:DO328_PSU_PWR_R",
    // PSU channel relays 13LR / 33LR (READING LH / RH ON)
    RDG_TEST_L: "L:DO328_PSU_RDG_TEST_L",
    RDG_TEST_R: "L:DO328_PSU_RDG_TEST_R",
    NS_L: "L:DO328_PSU_NS_L",
    NS_R: "L:DO328_PSU_NS_R",
    FSB_L: "L:DO328_PSU_FSB_L",
    FSB_R: "L:DO328_PSU_FSB_R",
    RDG: (seat) => `L:DO328_RDG_${seat}`,
    // reading light (membrane switch on the PSU, toggled by the click)
    CALL: (row) => `L:DO328_PAXCALL_${row}`,
    // attendant call (one per PSU / row)
    // v1.17 cabin layout (EFB Settings > Aircraft / W&B): 0 = 31 seats (default), 1 = 30, 2 = 32; model groups CAB_LayA-D + LH row placards
    // follow it (Interior XML).  Kept in DataStorage LAYOUT_KEY (same code) - CabinLogic restores the L:var at start.
    LAYOUT: "L:DO328_CABIN_LAYOUT",
    LAYOUT_KEY: "DO328_EFB_CABIN_LAYOUT",
    LAV_CALL: "L:DO328_LAV_CALL",
    LAV_LOCK: "L:DO328_LAV_LOCK",
    LAV_DOOR: "L:DO328_LAV_DOOR",
    OCC: "L:DO328_LTS_OCC",
    // TOILET OCCUPIED (door light + attendant information panel)
    RTS: "L:DO328_LTS_RTS",
    // RETURN TO SEAT (lavatory)
    STAIR: "L:DO328_LTS_STAIR",
    // airstair lights (STAIR ON / AUTO with the entrance door open)
    CHIME: "L:DO328_CAB_CHIME",
    // count of cabin chimes (passenger / toilet / cockpit call, signs on) - the aural pass plays it
    // flight compartment door (v0.44, CabinLogic): command 0 close / 1 open from the cockpit (latch knob) / 2 open from the cabin (key)
    FCD: "L:DO328_FCD",
    FCD_POS: "L:DO328_FCD_POS",
    // door position 0 closed .. 100 open (model clip fcd_door)
    FCD_LOCK: "L:DO328_FCD_LOCK",
    // 1 = shoot bolt engaged (closed and locked - the lock engages automatically on closing)
    FCD_KEY: "L:DO328_FCD_KEY",
    FCD_KNOB: "L:DO328_FCD_KNOB",
    // key cylinder (cabin) / latch knob (cockpit) turn 0..100
    FCD_FLAP: "L:DO328_FCD_FLAP",
    FCD_FLAP_RST: "L:DO328_FCD_FLAP_RST",
    // decompression flap 0 / 100; reset click (on ground)
    FCD_SND: "L:DO328_FCD_SND"
    // event counter (slide start, door stop, latch) for the aural pass
  };
  var AIR = {
    DUCT_L: "L:DO328_AIR_DUCT_L",
    DUCT_R: "L:DO328_AIR_DUCT_R",
    // bleed duct pressure LH / RH side, psig
    BLEED_L: "L:DO328_AIR_BLEED_L",
    BLEED_R: "L:DO328_AIR_BLEED_R",
    // engine HP/MD PRSOVs open
    APU_LCV: "L:DO328_AIR_APU_LCV",
    XBLEED: "L:DO328_AIR_XBLEED",
    // APU load control valve / X-BLEED valve open
    PACK_L: "L:DO328_AIR_PACK_L",
    PACK_R: "L:DO328_AIR_PACK_R",
    // pack flow (0..1)
    T_CAB: "L:DO328_AIR_T_CAB",
    T_CKP: "L:DO328_AIR_T_CKP",
    // cabin / cockpit temperature, deg C
    T_CAB_SEL: "L:DO328_AIR_T_CAB_SEL",
    T_CKP_SEL: "L:DO328_AIR_T_CKP_SEL",
    // selected (auto) temperatures, deg C
    CAB_ALT: "L:DO328_AIR_CAB_ALT",
    CAB_RATE: "L:DO328_AIR_CAB_RATE",
    DP: "L:DO328_AIR_DP",
    // cabin altitude ft, ft/min, diff pressure psi
    LAND_ELEV: "L:DO328_AIR_LAND_ELEV",
    // selected landing elevation, ft (-99999 = not set: dashes)
    ELEV_DISP: "L:DO328_AIR_ELEV_DISP",
    // LAND ELEV window: 0 blank, 1 value, 2 dashes, 3 88888 (power-up test)
    OUTFLOW: "L:DO328_AIR_OUTFLOW",
    // outflow valve opening 0..1 (aft valve in AUTO, forward valve in MAN)
    OXY_PAX: "L:DO328_AIR_OXY_PAX",
    // 0 OFF (PAX-SUPPLY off), 1 AUTO armed, 2 ON (masks dropped)
    FAN_REC: "L:DO328_AIR_FAN_REC",
    FAN_EFIS: "L:DO328_AIR_FAN_EFIS",
    FAN_AVI: "L:DO328_AIR_FAN_AVI",
    // v0.50 air systems pass 2 (BleedLogic / EcsLogic / CpcsLogic / OxyLogic) - the ECS / CPCS / SYS MAINT page placeholders now live
    HP_L: "L:DO328_AIR_HP_L",
    HP_R: "L:DO328_AIR_HP_R",
    // HP PRSOV open (LP port feeding when closed)
    BLEED_FAULT_L: "L:DO328_AIR_BLEED_FAULT_L",
    BLEED_FAULT_R: "L:DO328_AIR_BLEED_FAULT_R",
    // bits 1 OVPRSS, 2 OVHT, 4 LEAK
    APU_LEAK: "L:DO328_AIR_APU_LEAK",
    // APU bleed duct leak loop alarm
    DUCT_T_L: "L:DO328_AIR_DUCT_T_L",
    DUCT_T_R: "L:DO328_AIR_DUCT_T_R",
    // main duct temperature downstream of the precooler, deg C
    SOV_FAIL: "L:DO328_AIR_SOV_FAIL",
    // valve disagree bits 1 LH MD, 2 RH MD, 4 LH HP, 8 RH HP, 16 APU LCV, 32 X-BLEED
    EXT_AIR: "L:DO328_AIR_EXT_AIR",
    // HP ground cart connected (EXT AIR door open on the ground)
    PACK_OVHT_L: "L:DO328_AIR_PACK_OVHT_L",
    PACK_OVHT_R: "L:DO328_AIR_PACK_OVHT_R",
    // pack overheat relay latched (compressor discharge)
    PACK_FAIL_L: "L:DO328_AIR_PACK_FAIL_L",
    PACK_FAIL_R: "L:DO328_AIR_PACK_FAIL_R",
    // L / R PACK FAIL (bleed OVHT/OVPRSS lockout or pack OVHT)
    CDT_L: "L:DO328_AIR_CDT_L",
    CDT_R: "L:DO328_AIR_CDT_R",
    // compressor discharge temperature, deg C
    SUPPLY_CKP: "L:DO328_AIR_SUPPLY_CKP",
    SUPPLY_CAB: "L:DO328_AIR_SUPPLY_CAB",
    // zone supply (duct) temperature, deg C
    TCV_CKP: "L:DO328_AIR_TCV_CKP",
    TCV_CAB: "L:DO328_AIR_TCV_CAB",
    // temperature control valve torque motor 0..100 mA
    HX_FAN_L: "L:DO328_AIR_HX_FAN_L",
    HX_FAN_R: "L:DO328_AIR_HX_FAN_R",
    // ground cooling fans running
    HX_FAN_FAIL_L: "L:DO328_AIR_HX_FAN_FAIL_L",
    HX_FAN_FAIL_R: "L:DO328_AIR_HX_FAN_FAIL_R",
    REC_FAN_FAIL: "L:DO328_AIR_REC_FAN_FAIL",
    // bits 1 FWD, 2 AFT
    REC_FAST: "L:DO328_AIR_REC_FAST",
    // recirculation fans at high speed (ECONOMY)
    OUTFLOW_FWD: "L:DO328_AIR_OUTFLOW_FWD",
    OUTFLOW_AFT: "L:DO328_AIR_OUTFLOW_AFT",
    // valve opening 0..1
    CPCS_PHASE: "L:DO328_AIR_CPCS_PHASE",
    // 0 ground (open), 1 pre-press, 2 takeoff hold, 3 climb / cruise / descent, 4 depressurizing, 5 MAN, 6 no controller
    ELEV_CODE: "L:DO328_AIR_ELEV_CODE",
    // LAND ELEV window fault code (A0nn -> nn) while ELEV_DISP = 4
    CAB_ALT_BKUP: "L:DO328_AIR_CAB_ALT_BKUP",
    CAB_RATE_BKUP: "L:DO328_AIR_CAB_RATE_BKUP",
    // backup indication module
    CAB_TARGET: "L:DO328_AIR_CAB_TARGET",
    // controller's cabin altitude target, ft
    SIMCAB: "L:DO328_AIR_SIMCAB",
    // the sim's own cabin altitude (steered to follow ours), ft
    OXY_MASKS: "L:DO328_AIR_OXY_MASKS",
    // passenger masks have dropped (latched until on the ground with the supply off)
    CAB_WARN: "L:DO328_AIR_CAB_WARN"
    // excessive cabin altitude discrete (> 9,500 ft from the controller or the backup module) -> RWP CAB ALT
  };
  var CPCS = {
    AUTO_FAIL: "L:DO328_CPCS_AUTO_FAIL",
    MISCOMPARE: "L:DO328_CPCS_MISCOMPARE",
    DIFF: "L:DO328_CPCS_DIFF_PRSS",
    M_CPCS: "L:DO328_MAINT_CPCS",
    // SYS MAINT bits 1 BACKUP INSTRUMENTS, 2 AUTO CTRL MAINT
    M_ECS: "L:DO328_MAINT_ECS",
    // SYS MAINT bits 1 L HP OVERHEAT, 2 R HP OVERHEAT
    M_OXY: "L:DO328_MAINT_OXY"
    // SYS MAINT bit 1 QTY ACCURACY
  };
  var OXY = {
    QTY_1: "L:DO328_OXY_QTY_1",
    QTY_2: "L:DO328_OXY_QTY_2",
    QTY_FAIL_1: "L:DO328_OXY_QTY_FAIL_1",
    QTY_FAIL_2: "L:DO328_OXY_QTY_FAIL_2",
    CREW_LOW: "L:DO328_OXY_CREW_PRSS_LOW",
    PAX_LOW: "L:DO328_OXY_PAX_PRSS_LOW",
    CREW_PSI: "L:DO328_OXY_CREW_PSI",
    PAX_PSI: "L:DO328_OXY_PAX_PSI",
    BOTTLE_PSI: "L:DO328_OXY_BOTTLE_PSI",
    DROP_OUT_AUTO: "L:DO328_OXY_DROP_OUT_AUTO",
    CREW_ON: "L:DO328_OXY_CREW_ON",
    // EFB: pilots on the masks 0 no (auto 100 % above 10,000 ft cabin), 1 NORM, 2 100 %
    CREW_MODE: "L:DO328_OXY_CREW_MODE",
    // crew mask use now: 0 none, 1 NORM, 2 100 %
    QTY_LOW: "L:DO328_OXY_QTY_LOW",
    // OXY QTY LOW (either valid readout < 80 %)
    SERVICE: "L:DO328_OXY_SERVICE"
    // EFB: 1 = refill the bottles to 100 % (host clears it)
  };
  var DOORFAIL = { SENS: "L:DO328_FAIL_DOOR_SENS", SENS2: "L:DO328_FAIL_DOOR_SENS2" };

  // ../../ts/src/shared/AirModel.ts
  var P0 = 14.696;
  var altOf = (p) => 145442.16 * (1 - Math.pow(Math.max(0.3, p) / P0, 0.190263));
  var pOf = (a) => P0 * Math.pow(Math.max(0.01, 1 - a / 145442.16), 5.25588);
  var clamp = (v, a, b2) => Math.min(b2, Math.max(a, v));
  function interp(t, x) {
    if (x <= t[0][0]) {
      return t[0][1];
    }
    for (let i = 1; i < t.length; i++) {
      if (x <= t[i][0]) {
        const [x0, y0] = t[i - 1], [x1, y1] = t[i];
        return y0 + (x - x0) / (x1 - x0) * (y1 - y0);
      }
    }
    return t[t.length - 1][1];
  }
  var CPCS_FL350 = true;
  var RELIEF_POS = CPCS_FL350 ? 7.7 : 7;
  var RELIEF_NEG = -0.3;
  var CAB_LIMIT = 14500;
  var DP_MAX_SCHED = CPCS_FL350 ? 7.46 : 6.75;
  var SCHED = [[-1e4, -3e3], [5e3, 0], [1e4, 1e3], [15e3, 2100], [2e4, 3400], [25e3, 5300], [3e4, 7600], [31e3, 8e3]];
  function schedule(pa) {
    const s = interp(SCHED, pa);
    if (pa <= 31e3) {
      return s;
    }
    return Math.max(8e3, altOf(pOf(pa) + DP_MAX_SCHED));
  }
  var CPCS_EJECTOR = true;
  var RATE_CLIMB = 550;
  var RATE_CLIMB_MAX = 1190;
  var RATE_DESC = -300;
  var RATE_DESC_MAX = -1250;
  var PREPRESS = -300;
  var DEPRESS_RATE = 550;
  var TO_HOLD_MS = 10 * 6e4;
  var MAN_UP = 2500;
  var MAN_DN = -1500;
  var DUMP_RATE = 2500;
  var MISCOMPARE_FT = 600;
  var MISCOMPARE_FPM = 600;
  var MISCOMPARE_S = 20;
  var ELEV_MIN = -1500;
  var ELEV_MAX = 14e3;
  var ELEV_DEFAULT = 8e3;
  var manRate = (k) => k < 8 ? MAN_DN : MAN_DN + (k - 8) / 92 * (MAN_UP - MAN_DN);
  var BLEED_REG = 32;
  var BLEED_OVPRSS = 41;
  var BLEED_OVHT = 265;
  var BLEED_OVHT3 = 350;
  var HP_T3 = 315;
  var PACK_OVHT = 220;
  var PACK_RESET = 205;
  var TEMP_LIMIT = 80;
  var SUPPLY_MIN = 1.5;
  var SUPPLY_MAX = 62.5;
  var HX_FAN_KCAS = 120;
  var VALVE_FAIL_S = { md: 3, hp: 3, xbleed: 10, apu: 15 };
  var t3Of = (n2, oat) => n2 < 20 ? oat : 200 + Math.pow(clamp((n2 - 55) / 45, 0, 1), 1.3) * 280 + 0.4 * (oat - 15);
  var lpTOf = (n2, oat) => n2 < 20 ? oat : 110 + clamp((n2 - 55) / 45, 0, 1) * 135 + 0.5 * (oat - 15);
  var lpPOf = (n2, pAmb) => n2 < 20 ? 0 : Math.max(0, pAmb / P0 * 78 * Math.pow(clamp((n2 - 45) / 55, 0, 1), 1.6));
  var hpPOf = (n2, pAmb) => n2 < 20 ? 0 : Math.max(0, pAmb / P0 * 280 * Math.pow(clamp((n2 - 30) / 70, 0, 1), 1.5));
  var PRECOOL_T = 210;
  var OXY_FULL_PSI = 1850;
  var OXY_REF_K = 294.15;
  var OXY_BOTTLES = 2;
  var CREW_LP = 70;
  var CREW_LOW = 33;
  var PAX_LOW = 1.5;
  var MASK_TRIP = 13800;
  var MASK_RESET = 1e4;
  var CREW_NORM = [[0, 6], [15e3, 6], [2e4, 7], [25e3, 8.5], [28e3, 10.5], [31e3, 11], [4e4, 12]];
  var CREW_100 = [[15e3, 26], [2e4, 21], [25e3, 15.5], [28e3, 12.5], [31e3, 11.5], [4e4, 11]];
  var crewBurn = (cab, full) => !full ? interp(CREW_NORM, cab) : cab >= 15e3 ? interp(CREW_100, cab) : 26 * pOf(cab) / pOf(15e3);
  var PAX_BURN = [[1e4, 0.3], [15e3, 1.2], [2e4, 2.1], [25e3, 2.8], [28e3, 3.3], [31e3, 3], [4e4, 3.5]];
  var PAX_REG = [[1e4, 2], [15e3, 11], [2e4, 20], [3e4, 33], [4e4, 42]];

  // ../../ts/src/systems/BleedLogic.ts
  var num = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var failed = (k) => num(FAIL[k]) > 0.5;
  var Engine = class {
    constructor(n) {
      this.n = n;
      this.hp = false;
      this.md = 0;
      this.lock = false;
      this.fireLock = false;
      this.ovht3 = false;
      this.p = 0;
      this.t = 15;
      this.leak = false;
      this.cmd = false;
      this.cause = 0;
      this.pbWasOut = false;
      this.disT = 0;
      this.disagree = false;
    }
    update(i, sel, power) {
      const n = this.n;
      const n2 = num(`TURB ENG N2:${n}`, "percent"), t3 = t3Of(n2, i.oat), hpP = hpPOf(n2, i.pAmb), lpP = lpPOf(n2, i.pAmb), lpT = lpTOf(n2, i.oat);
      const fire = num(n === 1 ? FIRE.ARM_LH : FIRE.ARM_RH) > 0.5 || num(n === 1 ? FIRE.LATCH_LH : FIRE.LATCH_RH) > 0.5;
      if (fire) {
        this.fireLock = true;
      }
      if (!sel) {
        this.pbWasOut = true;
      }
      if (this.fireLock && !fire && this.pbWasOut && sel) {
        this.fireLock = false;
      }
      if (this.lock && !sel && this.t < BLEED_OVHT - 10 && this.p < BLEED_OVPRSS - 3) {
        this.lock = false;
        this.cause = 0;
      }
      if (sel) {
        this.pbWasOut = false;
      }
      const chain = sel && power && !this.fireLock && !this.lock;
      this.cmd = chain;
      const srcHp = chain && t3 < HP_T3 && lpP < BLEED_REG + 2;
      this.ovht3 = srcHp && t3 > BLEED_OVHT3;
      this.hp = srcHp && !this.ovht3;
      const stuck = failed(n === 1 ? "MDSOV_LH" : "MDSOV_RH");
      const want = chain && !stuck;
      this.md = want ? Math.min(1, this.md + i.dt) : this.md > 0 ? Math.max(0, this.md - i.dt / 2) : 0;
      const open = this.md > 0.5;
      this.disT = chain !== open ? this.disT + i.dt : 0;
      this.disagree = this.disT > VALVE_FAIL_S.md;
      const srcP = this.hp ? hpP : lpP, srcT = this.hp ? t3 : lpT;
      const regLost = failed(n === 1 ? "REG_LH" : "REG_RH"), precoolFail = failed(n === 1 ? "PRECOOL_LH" : "PRECOOL_RH");
      const leakF = failed(n === 1 ? "BLEED_LEAK_LH" : "BLEED_LEAK_RH");
      const pTgt = open ? (regLost ? srcP : Math.min(srcP, BLEED_REG)) - (leakF ? 3 : 0) : 0;
      const tTgt = open ? precoolFail ? srcT - 5 : Math.min(srcT - 0.35 * Math.max(0, srcT - 50), PRECOOL_T) : i.oat;
      this.p += (Math.max(0, pTgt) - this.p) * Math.min(1, i.dt / (open ? 0.8 : 3));
      this.t += (tTgt - this.t) * Math.min(1, i.dt / (open ? 8 : 25));
      if (open && (this.t > BLEED_OVHT || this.p > BLEED_OVPRSS)) {
        this.lock = true;
        this.cause |= (this.p > BLEED_OVPRSS ? 1 : 0) | (this.t > BLEED_OVHT ? 2 : 0);
      }
      this.leak = leakF && this.p > 5 && i.ess && CB.ok(n === 1 ? "E15" : "E17");
    }
  };
  var BleedLogic = class {
    constructor() {
      this.L = new Engine(1);
      this.R = new Engine(2);
      this.lcv = 0;
      this.lcvCmd = false;
      this.apuLeak = false;
      this.apuP = 0;
      this.xpos = 0;
      this.xCmd = false;
      this.ext = false;
      this.sideL = { p: 0, t: 15 };
      this.sideR = { p: 0, t: 15 };
      this.sovFail = 0;
      this.lcvDisT = 0;
      this.xDisT = 0;
      this.apuFireLock = false;
      this.apuPbOut = false;
    }
    update(i) {
      this.L.update(i, i.sel.L, i.dc1 && CB.ok("E1"));
      this.R.update(i, i.sel.R, i.dc2);
      const apuAvail = num(APU.AVAIL) > 0.5, apuFire = num(FIRE.ARM_APU) > 0.5;
      if (apuFire) {
        this.apuFireLock = true;
      }
      if (!i.sel.apu) {
        this.apuPbOut = true;
      }
      if (this.apuFireLock && !apuFire && this.apuPbOut && i.sel.apu) {
        this.apuFireLock = false;
      }
      if (i.sel.apu) {
        this.apuPbOut = false;
      }
      this.lcvCmd = i.sel.apu && apuAvail && !i.sel.L && !i.sel.R && !this.apuFireLock && i.dc2;
      this.lcv = this.lcvCmd ? Math.min(1, this.lcv + i.dt / 2) : Math.max(0, this.lcv - i.dt / 2);
      const lcvOpen = this.lcv > 0.5;
      this.lcvDisT = this.lcvCmd !== lcvOpen ? this.lcvDisT + i.dt : 0;
      this.apuP += ((lcvOpen ? 38 : 0) - this.apuP) * Math.min(1, i.dt / 0.5);
      this.ext = i.extDoor && i.ground;
      const extP = this.ext ? 45 : 0;
      this.apuLeak = num(FAIL.APU_BLEED_LEAK) > 0.5 && (this.apuP > 5 || extP > 5) && i.dc2;
      const lP = this.L.p, rP = Math.max(this.R.p, this.apuP, extP);
      const startL = num(ENG.START_L) > 0, startR = num(ENG.START_R) > 0;
      const xAuto = startL && lP < 7 && rP >= 7 || startR && rP < 7 && lP >= 7;
      this.xCmd = i.sel.x || xAuto;
      const xPwr = i.dc2 || i.ess && CB.ok("E16");
      if (xPwr && num(FAIL.XBLEED_STUCK) < 0.5) {
        this.xpos = clamp(this.xpos + (this.xCmd ? 1 : -1) * i.dt / 3, 0, 1);
      }
      const xOpen = this.xpos > 0.5;
      this.xDisT = this.xCmd !== xOpen && xPwr ? this.xDisT + i.dt : 0;
      const rT = this.R.p >= Math.max(this.apuP, extP) ? this.R.t : this.apuP >= extP ? 200 : 150;
      this.sideL = { p: lP, t: this.L.t };
      this.sideR = { p: rP, t: rP > 1 ? rT : i.oat };
      if (xOpen) {
        const s = lP >= rP ? this.sideL : this.sideR;
        this.sideL = __spreadValues({}, s);
        this.sideR = __spreadValues({}, s);
      }
      this.sovFail = (this.L.disagree ? 1 : 0) | (this.R.disagree ? 2 : 0) | (this.lcvDisT > VALVE_FAIL_S.apu ? 16 : 0) | (this.xDisT > VALVE_FAIL_S.xbleed ? 32 : 0);
    }
    /** bits 1 OVPRSS, 2 OVHT (the cause that tripped the lockout, shown while it holds), 4 LEAK (ECS page stack) */
    faultBits(e) {
      return (e.lock ? e.cause : 0) | (e.leak ? 4 : 0);
    }
  };

  // ../../ts/src/systems/CpcsLogic.ts
  var num2 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var CpcsLogic = class {
    constructor() {
      /** true cabin pressure altitude, ft / its rate ft/min */
      this.cab = NaN;
      this.rate = 0;
      this.dp = 0;
      this.phase = 0 /* GROUND */;
      this.target = 0;
      this.elev = -99999;
      this.disp = 0;
      this.code = 0;
      this.autoFail = false;
      this.miscompare = false;
      this.maint = 0;
      this.ctlOn = false;
      this.dump = false;
      this.cabB = 0;
      this.rateB = 0;
      this.bkupOn = false;
      this.warn = false;
      this.aft = 1;
      this.fwd = 0;
      /** indicated (controller in AUTO, backup module otherwise) */
      this.ind = { cab: 0, rate: 0, dp: 0 };
      this.cmd = 0;
      this.lastZa = 0;
      this.wasCtl = false;
      this.offT = 0;
      this.testUntil = 0;
      this.elvT = 0;
      this.elvAcc = 0;
      this.wasGround = true;
      this.depField = 0;
      this.holdT0 = 0;
      this.landed = false;
      this.misT = 0;
      this.bOff = 0;
      this.first = true;
      this.useDep = false;
      this.noZaT = 0;
    }
    update(i) {
      const dt = Math.max(1e-3, i.dt);
      if (isNaN(this.cab)) {
        this.cab = i.ground ? i.alt : schedule(i.alt);
        this.phase = i.ground ? 0 /* GROUND */ : 3 /* FLIGHT */;
        this.wasGround = i.ground;
        this.depField = i.alt;
        this.lastZa = i.alt;
        this.cabB = this.cab;
      }
      const ctlPwr = i.dc1 && CB.ok("D5") || i.dc2;
      this.ctlOn = ctlPwr && !i.man;
      if (this.ctlOn && !this.wasCtl && (this.first || i.now - this.offT > 2e3)) {
        this.elev = -99999;
        this.testUntil = i.now + 1e4;
      }
      if (!this.ctlOn && this.wasCtl) {
        this.offT = i.now;
      }
      if (!this.ctlOn && this.first) {
        this.offT = i.now - 1e4;
      }
      this.wasCtl = this.ctlOn;
      this.first = false;
      const adcOk = i.adc1 || i.adc2;
      if (adcOk || i.ground) {
        this.lastZa = i.alt;
      }
      this.noZaT = adcOk || i.ground ? 0 : this.noZaT + dt;
      const za = this.lastZa;
      this.dump = i.dumpPb && i.ess && CB.ok("D26");
      const a022 = num2(FAIL.CPCS) > 0.5, a013 = this.noZaT > 5;
      this.code = !this.ctlOn ? 0 : a022 ? 22 : a013 ? 13 : 0;
      const fault = this.ctlOn && this.code !== 0;
      this.autoFail = fault || this.dump && !i.man;
      this.maint = (!i.man && !ctlPwr ? 1 : 0) | (this.ctlOn && !fault && i.ground && i.kias < 60 && i.adc1 !== i.adc2 ? 2 : 0);
      if (this.ctlOn && !fault && Math.round(i.elvSet) !== 1) {
        if (this.elev < -9e4) {
          this.elev = 0;
        }
        this.testUntil = 0;
        this.elvT += dt;
        this.elvAcc += dt * (this.elvT < 5 ? 200 : 1e3);
        const steps = Math.floor(this.elvAcc / 100);
        this.elvAcc -= steps * 100;
        this.elev = clamp(this.elev + (Math.round(i.elvSet) === 2 ? 1 : -1) * steps * 100, ELEV_MIN, ELEV_MAX);
      } else {
        this.elvT = 0;
        this.elvAcc = 0;
      }
      const leSet = this.elev > -9e4;
      this.disp = !this.ctlOn ? 0 : fault ? 4 : i.now < this.testUntil ? 3 : leSet ? 1 : 2;
      const lePa = (leSet ? this.elev : ELEV_DEFAULT) + 27 * (1013.25 - (i.qnh > 900 ? i.qnh : 1013.25));
      const airborne = !i.ground;
      if (airborne && this.wasGround) {
        if (this.phase === 1 /* PREPRESS */ || this.phase === 0 /* GROUND */ || this.phase === 4 /* DEPRESS */) {
          if (this.phase !== 1 /* PREPRESS */) {
            this.depField = za;
          }
          this.phase = 2 /* TO_HOLD */;
          this.holdT0 = i.now;
          this.useDep = true;
        }
        this.landed = false;
      }
      if (i.ground && !this.wasGround) {
        this.landed = true;
      }
      this.wasGround = i.ground;
      let aft = "ctl", rAuto = 0, tgt = this.cab;
      if (this.ctlOn && !fault) {
        if (i.ground) {
          if (this.landed && !i.anyGi) {
            this.phase = 3 /* FLIGHT */;
          } else if (i.anyGi || !i.doorsClosed) {
            this.landed = false;
            this.useDep = false;
            this.phase = this.cab < i.alt - 30 ? 4 /* DEPRESS */ : 0 /* GROUND */;
          } else if (i.bothAdv) {
            if (this.phase !== 1 /* PREPRESS */) {
              this.depField = za;
            }
            this.phase = 1 /* PREPRESS */;
          }
        } else if (this.phase === 2 /* TO_HOLD */) {
          if (!(this.cab > schedule(za) + 1) || i.now - this.holdT0 > TO_HOLD_MS) {
            this.phase = 3 /* FLIGHT */;
            this.useDep = false;
          }
        } else if (this.phase !== 3 /* FLIGHT */) {
          this.phase = 3 /* FLIGHT */;
        }
        switch (this.phase) {
          case 0 /* GROUND */:
            aft = "open";
            tgt = i.alt;
            break;
          case 4 /* DEPRESS */:
            tgt = i.alt;
            rAuto = Math.min(DEPRESS_RATE, Math.max(0, i.alt - this.cab) * 4);
            break;
          case 1 /* PREPRESS */:
            tgt = this.depField + PREPRESS;
            if (i.inflow < 0.05) {
              aft = "closed";
            } else {
              rAuto = clamp((tgt - this.cab) * 5, PREPRESS, DEPRESS_RATE);
            }
            break;
          case 2 /* TO_HOLD */:
            tgt = this.depField + PREPRESS;
            rAuto = clamp((tgt - this.cab) * 5, RATE_DESC, RATE_CLIMB);
            break;
          default: {
            const fieldPa = this.useDep ? this.depField : lePa;
            tgt = Math.min(Math.max(schedule(za), fieldPa - 300), Math.max(za, fieldPa - 300));
            const sched = schedule(za);
            const up = clamp(RATE_CLIMB + (sched - this.cab - 100) * 3, RATE_CLIMB, RATE_CLIMB_MAX);
            let dn = RATE_DESC;
            const vs = adcOk ? i.vs : 0;
            if (vs < -300 && za > fieldPa) {
              dn = -clamp((this.cab - (fieldPa - 300)) / Math.max(0.5, (za - fieldPa) / -vs), -RATE_DESC, -RATE_DESC_MAX);
            }
            if (za - this.cab < 1e3 && vs < 0) {
              dn = Math.min(dn, -clamp(-vs, -RATE_DESC, -RATE_DESC_MAX));
            }
            rAuto = clamp((tgt - this.cab) * 5, dn, up);
          }
        }
      } else if (this.ctlOn && fault) {
        aft = i.ground ? "open" : "closed";
        this.phase = i.ground ? 0 /* GROUND */ : 3 /* FLIGHT */;
      } else {
        aft = "closed";
        this.phase = i.man && ctlPwr ? 5 /* MAN */ : 6 /* NO_CTL */;
      }
      if (this.dump) {
        aft = "open";
      }
      this.target = Math.round(tgt);
      const knobOpen = i.knob >= 8;
      const gndSol = ctlPwr && i.ground && (i.anyGi || !i.doorsClosed);
      const vac = !CPCS_EJECTOR || i.vacuum || i.ground;
      let fwd = gndSol ? "open" : knobOpen || i.man ? "ctl" : "closed";
      if (!vac) {
        if (fwd !== "open") {
          fwd = "closed";
        }
        if (aft !== "closed") {
          aft = "closed";
        }
      }
      const toAmb = Math.max(0, i.alt - this.cab) * 4;
      const rClosed = -clamp(i.inflow, 0, 2) * 1e3;
      const rFwd = manRate(i.knob);
      let r;
      if (aft === "open" || fwd === "open") {
        r = Math.min(this.dump && aft === "open" ? DUMP_RATE : 2500, toAmb);
      } else if (aft === "ctl") {
        r = fwd === "ctl" ? Math.max(rAuto, rFwd) : rAuto;
      } else {
        r = fwd === "ctl" ? rFwd : rClosed;
      }
      r = Math.max(r, rClosed);
      if (r > 0) {
        r = Math.min(r, toAmb);
      }
      if (this.cab > CAB_LIMIT - 200 && r > 0 && i.inflow > 0.05) {
        r = Math.min(r, (CAB_LIMIT - this.cab) * 4);
      }
      const pc = pOf(this.cab), d = pc - i.pAmb;
      const leakRate = (tau) => (altOf(pc - d * Math.min(1, dt / tau)) - this.cab) / dt * 60;
      if (i.inflow < 0.05) {
        r = d > 0 ? Math.max(r, leakRate(120)) : Math.min(r, leakRate(120));
      }
      const leak = Math.round(num2(FAIL.CAB_LEAK));
      if (leak > 0 && d > 0) {
        r = Math.max(r, leakRate(leak === 2 ? 3 : 600));
      }
      this.cmd += (r - this.cmd) * Math.min(1, dt / (leak === 2 ? 0.2 : 2.5));
      let cab = this.cab + this.cmd * dt / 60;
      if (i.ground && !i.doorsClosed) {
        cab += (i.alt - cab) * Math.min(1, dt / 2);
        this.cmd = 0;
      }
      cab = clamp(cab, altOf(i.pAmb + RELIEF_POS), altOf(Math.max(0.3, i.pAmb + RELIEF_NEG)));
      this.rate += ((cab - this.cab) / dt * 60 - this.rate) * Math.min(1, dt / 2);
      this.cab = cab;
      this.dp = pOf(cab) - i.pAmb;
      const pos = (v, rr) => v === "open" ? 1 : v === "closed" ? 0 : clamp((0.3 * i.inflow + rr / 3e3) / Math.sqrt(Math.max(0.3, this.dp)), 0.02, 1);
      this.aft += (pos(aft, rAuto) - this.aft) * Math.min(1, dt / 2);
      this.fwd += (pos(fwd, rFwd) - this.fwd) * Math.min(1, dt / 2);
      this.bkupOn = i.ess && CB.ok("D27");
      this.bOff += ((num2(FAIL.CPCS_BACKUP) > 0.5 ? 1100 : 0) - this.bOff) * Math.min(1, dt / 40);
      this.cabB = this.cab + this.bOff;
      this.rateB = this.rate;
      const mis = this.ctlOn && this.bkupOn && (Math.abs(this.cabB - this.cab) > MISCOMPARE_FT || Math.abs(this.rateB - this.rate) > MISCOMPARE_FPM);
      this.misT = mis ? this.misT + dt : 0;
      this.miscompare = this.misT > MISCOMPARE_S;
      if (this.ctlOn) {
        this.ind = { cab: this.cab, rate: this.rate, dp: this.dp };
      } else if (this.bkupOn) {
        this.ind = { cab: this.cabB, rate: this.rateB, dp: pOf(this.cabB) - i.pAmb };
      }
      this.warn = this.ctlOn && this.cab > 9500 || this.bkupOn && this.cabB > 9500;
    }
    /** CAB DIFF PRSS (F-AC p5) on the indicated differential */
    diffAlert(ground) {
      const d = this.ind.dp;
      return ground ? d > 0.725 : d > 7.6 || d < -0.2;
    }
  };
  var SimCabin = class {
    constructor() {
      this.step = 50;
      this.lastGoal = NaN;
      this.lastN = 0;
      this.ex1 = NaN;
      this.dumpT = 0;
      this.simCab = 0;
    }
    update(now, cab, dump) {
      const goal = num2("PRESSURIZATION CABIN ALTITUDE GOAL", "feet");
      this.simCab = num2("PRESSURIZATION CABIN ALTITUDE", "feet");
      if (this.lastN !== 0 && !isNaN(this.lastGoal)) {
        const dg = Math.abs(goal - this.lastGoal);
        if (dg > 0.2) {
          this.step = clamp(0.7 * this.step + 0.3 * dg / Math.abs(this.lastN), 1, 100);
        }
      }
      const err = cab - goal;
      const n = Math.abs(err) < this.step ? 0 : clamp(Math.trunc(err / this.step), -40, 40);
      for (let k = 0; k < Math.abs(n); k++) {
        SimVar.SetSimVarValue(n > 0 ? "K:PRESSURIZATION_PRESSURE_ALT_INC" : "K:PRESSURIZATION_PRESSURE_ALT_DEC", "number", 0);
      }
      this.lastGoal = goal;
      this.lastN = n;
      const t = Math.round(clamp(cab, 0, 1e4));
      if (isNaN(this.ex1) || Math.abs(t - this.ex1) >= 10) {
        SimVar.SetSimVarValue("K:PNEUMATICS_TARGET_CABIN_ALTITUDE_SET", "number", t);
        this.ex1 = t;
      }
      const simDump = num2("PRESSURIZATION DUMP SWITCH", "bool") > 0.5;
      if (simDump !== dump && now - this.dumpT > 1e3) {
        SimVar.SetSimVarValue("K:PRESSURIZATION_PRESSURE_DUMP_SWITCH", "number", 0);
        this.dumpT = now;
      }
    }
  };

  // ../../ts/src/systems/EcsLogic.ts
  var num3 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var failed2 = (k) => num3(FAIL[k]) > 0.5;
  var Pack = class {
    constructor(lh) {
      this.lh = lh;
      this.open = false;
      this.flow = 0;
      this.cdt = 15;
      this.ovht = false;
      this.bleedLatch = false;
      this.fail = false;
      this.hx = false;
      this.hxFail = false;
      this.solenoid = false;
      this.pbOut = false;
      this.hxT = 0;
    }
    update(i, high) {
      const lh = this.lh, pb = lh ? i.pb.packL : i.pb.packR, s = lh ? i.side.L : i.side.R, lock = lh ? i.lock.L : i.lock.R;
      const power = lh ? i.dc1 && CB.ok("E2") : i.dc2;
      if (lock) {
        this.bleedLatch = true;
      }
      if (!pb) {
        this.pbOut = true;
      }
      if (pb && this.pbOut) {
        if (this.cdt <= PACK_RESET) {
          this.ovht = false;
        }
        if (!lock) {
          this.bleedLatch = false;
        }
        this.pbOut = false;
      }
      this.solenoid = pb && power && !this.ovht && !this.bleedLatch;
      this.open = this.solenoid;
      const avail = clamp((s.p - 8) / 12, 0, 1);
      const tgt = this.open ? (high ? 1 : 0.75) * avail : 0;
      this.flow += (tgt - this.flow) * Math.min(1, i.dt / 2);
      const cmd = pb && i.kcas < HX_FAN_KCAS && (lh ? i.ne1 : i.ne2);
      this.hx = cmd && !failed2(lh ? "HX_FAN_LH" : "HX_FAN_RH");
      this.hxT = cmd && !this.hx ? this.hxT + i.dt : 0;
      this.hxFail = this.hxT > 5;
      const ramOk = !i.ground || i.kcas > 60 || this.hx;
      const cdtTgt = this.flow > 0.05 ? 0.62 * s.t + 35 + 0.5 * (i.oat - 15) + (high ? 8 : 0) + (ramOk ? 0 : 75) + (failed2(lh ? "PACK_LH" : "PACK_RH") ? 110 : 0) : i.oat;
      this.cdt += (cdtTgt - this.cdt) * Math.min(1, i.dt / (this.flow > 0.05 ? 40 : 45));
      if (this.open && this.cdt > PACK_OVHT) {
        this.ovht = true;
      }
      this.fail = this.ovht || this.bleedLatch;
    }
    /** turbine outlet (pack discharge before the TCV mix), deg C - INFERRED */
    tot(i) {
      return clamp(2 + 0.25 * Math.max(0, i.oat - 20), 2, 14) + (this.cdt > 180 ? (this.cdt - 180) * 0.3 : 0);
    }
  };
  var Zone = class {
    constructor(g, u, q) {
      this.g = g;
      this.u = u;
      this.q = q;
      this.t = NaN;
      this.sup = 15;
      this.tcv = 0;
      this.sel = 22;
      this.iTerm = 0;
    }
    /** TCV torque-motor control; `hot` = the TCV's bleed source temperature, `tot` = its pack's turbine outlet */
    control(dt, powered, man, sel, adj, hot, tot, stuckOpen) {
      this.sel = man ? 5 + 30 * sel / 100 : 18 + 12 * sel / 100 + adj;
      let want;
      if (!powered) {
        want = 0;
      } else if (man) {
        want = sel;
      } else {
        const err = isNaN(this.t) ? 0 : this.sel - this.t;
        this.iTerm = clamp(this.iTerm + 0.01 * err * dt, -25, 25);
        const ref = clamp(this.sel + 4 * err + this.iTerm, SUPPLY_MIN, SUPPLY_MAX);
        want = clamp((ref - tot) / Math.max(1, 0.85 * (hot - tot)) * 100, 0, 100);
      }
      if (stuckOpen) {
        want = 100;
      }
      this.tcv += clamp(want - this.tcv, -10 * dt, 10 * dt);
    }
    /** zone supply temperature with the duct limiter (80 C) */
    supply(dt, hot, tot, flowing) {
      const raw = flowing ? Math.min(tot + this.tcv / 100 * 0.85 * Math.max(0, hot - tot), TEMP_LIMIT + 2) : isNaN(this.t) ? 15 : this.t;
      this.sup += (raw - this.sup) * Math.min(1, dt / 4);
      return this.sup;
    }
    /** first-order heat balance: inflow at the mixed supply temperature, skin exchange, internal load */
    relax(dt, flow, sup, skin) {
      if (isNaN(this.t)) {
        this.t = skin;
      }
      const d = flow * this.g * (sup - this.t) + this.u * (skin - this.t) + this.q;
      this.t += d * Math.min(dt, 1);
    }
  };
  var EcsLogic = class {
    constructor() {
      this.L = new Pack(true);
      this.R = new Pack(false);
      this.cab = new Zone(1 / 240, 1 / 1500, 4 / 240);
      this.ckp = new Zone(1 / 90, 1 / 900, 2.5 / 240);
      this.high = true;
      this.recFast = false;
      this.recRun = { fwd: false, aft: false };
      this.recFail = 0;
      this.efis = false;
      this.efisFail = false;
      this.avi = false;
      this.aviFail = false;
      this.flow = 0;
      this.ckpFlow = 0;
      this.cabFlow = 0;
      this.lp = false;
      this.fanT = {};
    }
    update(i) {
      const flowPwr = i.dc1 && CB.ok("E3") || i.dc2;
      this.high = !(i.pb.econ && flowPwr);
      this.L.update(i, this.high);
      this.R.update(i, this.high);
      const tL = this.L.tot(i), tR = this.R.tot(i);
      this.cab.control(i.dt, i.dc1 && CB.ok("E4"), i.pb.cabMan, i.selCab, i.pb.cabMan ? 0 : 5 * clamp(i.faAdj, -1, 1), i.side.L.t, tL, failed2("TCV_CAB"));
      this.ckp.control(i.dt, i.dc2, i.pb.ckpMan, i.selCkp, 0, i.side.R.t, tR, failed2("TCV_CKP"));
      const supCab = this.cab.supply(i.dt, i.side.L.t, tL, this.L.flow > 0.05);
      const supCkp = this.ckp.supply(i.dt, i.side.R.t, tR, this.R.flow > 0.05);
      this.lp = i.lpCart && i.ground;
      const fL = this.L.flow, fR = this.R.flow, fG = this.lp ? 0.8 : 0;
      const share = fR > 0.3 ? 0 : 0.25 * (1 - fR / 0.3);
      const cR = 0.4 * fR, cL = share * fL, cG = share * fG;
      this.ckpFlow = cR + cL + cG;
      this.cabFlow = fL + fR + fG - this.ckpFlow;
      this.flow = fL + fR;
      const mix = (w) => {
        const s = w.reduce((a, [f]) => a + f, 0);
        return s > 1e-3 ? w.reduce((a, [f, t]) => a + f * t, 0) / s : 15;
      };
      const ckpSup = mix([[cR, supCkp], [cL, supCab], [cG, 18]]);
      const cabSup = mix([[fL - cL, supCab], [fR - cR, supCkp], [fG - cG, 18]]);
      const skin = i.ground ? i.oat + 3 : i.tat;
      this.cab.relax(i.dt, this.cabFlow, cabSup, skin);
      this.ckp.relax(i.dt, this.ckpFlow, ckpSup, skin);
      this.recFast = i.pb.econ || !flowPwr;
      const fan = (k, sel, pw, f) => {
        this.fanT[k] = sel ? (this.fanT[k] || 0) + i.dt : 0;
        const run = sel && pw && !f;
        return [run, sel && !run && this.fanT[k] > 5];
      };
      const [fwd, fwdF] = fan("fwd", i.pb.recirc, i.ne2, failed2("REC_FAN_FWD"));
      const [aft, aftF] = fan("aft", i.pb.recirc, i.ne1, failed2("REC_FAN_AFT"));
      this.recRun = { fwd, aft };
      this.recFail = (fwdF ? 1 : 0) | (aftF ? 2 : 0);
      [this.efis, this.efisFail] = fan("efis", i.pb.efis, i.ne1, failed2("FAN_EFIS"));
      [this.avi, this.aviFail] = fan("avi", i.pb.avionic, i.ne2, failed2("FAN_AVIONIC"));
    }
  };

  // ../../ts/src/shared/MapBus.ts
  function storeSet(k, v) {
    try {
      if (typeof SetStoredData === "function") {
        SetStoredData(k, v);
      }
    } catch (e) {
    }
  }
  function storeGet(k) {
    try {
      return typeof GetStoredData === "function" ? GetStoredData(k) || "" : "";
    } catch (e) {
      return "";
    }
  }

  // ../../ts/src/systems/OxyLogic.ts
  var num4 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  var failed3 = (k) => num4(FAIL[k]) > 0.5;
  var STORE = "DO328_OXY_MASS";
  var OxyLogic = class {
    constructor() {
      this.mass = 100;
      this.psi = OXY_FULL_PSI;
      this.crewPsi = 0;
      this.paxPsi = 0;
      this.altSw = false;
      this.solenoid = false;
      this.dropped = false;
      this.crewLow = false;
      this.paxLow = false;
      this.qty = [100, 100];
      this.qtyFail = [false, false];
      this.dropOutAuto = false;
      this.crewOn = 0;
      this.powered = false;
      this.tK = NaN;
      this.trip = MASK_TRIP + (Math.random() * 2 - 1) * 700;
      this.solT = 0;
      this.saveT = 0;
      this.saved = NaN;
      this.loaded = false;
    }
    update(i) {
      if (!this.loaded) {
        const s = parseFloat(storeGet(STORE));
        if (isFinite(s)) {
          this.mass = clamp(s, 0, 100);
        }
        this.saved = this.mass;
        this.loaded = true;
      }
      if (num4(OXY.SERVICE) > 0.5) {
        if (i.ground) {
          this.mass = 100;
          this.dropped = false;
        }
        SimVar.SetSimVarValue(OXY.SERVICE, "number", 0);
      }
      if (isNaN(this.tK)) {
        this.tK = i.oat + 273.15;
        this.crewPsi = failed3("OXY_VALVE") ? 0 : CREW_LP;
      }
      this.tK += (i.oat + 273.15 - this.tK) * Math.min(1, i.dt / 5400);
      this.psi = this.mass / 100 * OXY_FULL_PSI * this.tK / OXY_REF_K;
      const valve = !failed3("OXY_VALVE") && this.mass > 0;
      const lpTgt = valve ? clamp(this.psi - 20, 0, CREW_LP) : 0;
      this.crewPsi += (lpTgt - this.crewPsi) * Math.min(1, i.dt / (valve ? 1 : 2.5));
      this.crewLow = this.crewPsi < CREW_LOW;
      this.powered = i.dc1 && CB.ok("E5");
      if (!failed3("OXY_ALT_SW")) {
        if (i.cab > this.trip) {
          this.altSw = true;
        } else if (i.cab < MASK_RESET) {
          this.altSw = false;
        }
      } else {
        this.altSw = false;
      }
      this.solenoid = this.powered && !i.supplyOff && (i.dropMan || this.altSw);
      this.paxPsi = this.solenoid && valve ? Math.min(this.crewPsi, interp(PAX_REG, i.cab)) : Math.max(0, this.paxPsi - i.dt * 5);
      if (this.solenoid && this.paxPsi > 1) {
        this.dropped = true;
      }
      if (i.ground && !this.solenoid && i.supplyOff) {
        this.dropped = false;
      }
      this.solT = this.solenoid ? this.solT + i.dt : 0;
      this.paxLow = this.solT > 3 && this.paxPsi < PAX_LOW && i.alt >= 14e3;
      const crewMode = Math.round(num4(OXY.CREW_ON));
      this.crewOn = crewMode > 0 ? crewMode : i.cab > 1e4 ? 2 : 0;
      let burnH = 0;
      if (this.solenoid && this.dropped && this.paxPsi > 1) {
        burnH = interp(PAX_BURN, i.cab) * 60;
      } else if (this.crewOn > 0 && this.crewPsi > 5) {
        burnH = 2 * crewBurn(i.cab, this.crewOn === 2);
      }
      if (failed3("OXY_LEAK") && this.crewPsi > 5) {
        burnH += 1.5 * 60 * OXY_BOTTLES;
      }
      this.mass = Math.max(0, this.mass - burnH / OXY_BOTTLES * i.dt / 3600);
      this.qtyFail = [failed3("OXY_SENS_1"), failed3("OXY_SENS_2")];
      this.qty = [Math.round(this.mass + 0.3), Math.round(Math.max(0, this.mass - 0.7))];
      this.dropOutAuto = !isNaN(i.le) && i.le > 13e3 && i.alt < 15e3 && i.cab > 9e3;
      if (i.now - this.saveT > 2e4 && Math.abs(this.mass - this.saved) > 0.05) {
        storeSet(STORE, this.mass.toFixed(2));
        this.saved = this.mass;
        this.saveT = i.now;
      }
    }
    /** OXY QTY LOW: either valid readout < 80 % (F-OX p24) */
    qtyLow() {
      return !this.qtyFail[0] && this.qty[0] < 80 || !this.qtyFail[1] && this.qty[1] < 80;
    }
  };

  // ../../ts/src/shared/Doors.ts
  var DOOR_LIST = [
    { id: "PAX", label: "PAX", exit: 0, lvar: "L:DO328_DOOR_MAIN", chime: true },
    // passenger / crew door (fwd LH)
    { id: "SERVICE", label: "SERVICE", exit: 1, lvar: "L:DO328_DOOR_SERVICE", chime: true },
    // galley service door (aft RH)
    { id: "BAGGAGE", label: "BAGGAGE", exit: 2, lvar: "L:DO328_DOOR_BAGGAGE", chime: true },
    // baggage door (aft LH)
    { id: "EMERG_L", label: "EMERG", exit: 3, lvar: "L:DO328_EXIT_L", chime: true },
    // LH Type III exit (aft)
    { id: "EMERG_R", label: "EMERG", exit: 4, lvar: "L:DO328_EXIT_R", chime: true },
    // RH Type III exit (fwd)
    { id: "HATCH", label: "HATCH", exit: 5, lvar: "L:DO328_ROOF_HATCH", chime: true },
    // cockpit (crew escape) hatch
    { id: "GND_AIR", label: "GND AIR", exit: -1, lvar: "L:DO328_DOOR_LP_AIR", chime: true },
    // LP ground air connector door (belly)
    { id: "EXT_AIR", label: "EXT AIR", exit: -1, lvar: "L:DO328_DOOR_EXT_AIR", chime: false }
    // external (HP) bleed air panel, tail cone: no
  ];
  var num5 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
  function readDoors() {
    const m1 = Math.round(num5(DOORFAIL.SENS)), m2 = Math.round(num5(DOORFAIL.SENS2));
    return DOOR_LIST.map((d, i) => {
      let pct = num5(d.lvar);
      if (d.exit >= 0) {
        pct = Math.max(pct, num5(`INTERACTIVE POINT OPEN:${d.exit}`, "percent"));
      }
      return { open: pct > 0.5, pct, sens1: (m1 & 1 << i) !== 0, sens2: (m2 & 1 << i) !== 0 };
    });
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
  var num6 = (name, unit = "number") => SimVar.GetSimVarValue(name, unit);
  var setL = (name, value) => {
    SimVar.SetSimVarValue(name, "number", value);
  };
  var dcOk = (v) => v > 18 && v < 32;
  var busV = (b2) => num6(`ELECTRICAL BUS VOLTAGE:${BUS[b2]}`, "volts");
  var dc = (b2) => dcOk(busV(b2));
  var lampPower = () => dc("DC_BUS_1") || dc("DC_BUS_2") || dc("ESS_BUS");

  // ../../ts/src/systems/AirLogic.ts
  var r1 = (v) => Math.round(v * 10) / 10;
  var b = (v) => v ? 1 : 0;
  var AirLogic = class {
    constructor() {
      this.bleed = new BleedLogic();
      this.ecs = new EcsLogic();
      this.cpcs = new CpcsLogic();
      this.oxy = new OxyLogic();
      this.sim = new SimCabin();
      this.last = Date.now();
      this.simT = 0;
    }
    update() {
      const now = Date.now(), dt = Math.min(0.5, (now - this.last) / 1e3);
      this.last = now;
      const v = (k) => num6(OHX[k]) || 0;
      const on = (k) => v(k) > 0.5;
      const ess = dc("ESS_BUS"), dc1 = dc("DC_BUS_1"), dc2 = dc("DC_BUS_2"), ne1 = dc("NON_ESS_1"), ne2 = dc("NON_ESS_2");
      const ground = num6("SIM ON GROUND", "bool") > 0.5;
      const oat = num6("AMBIENT TEMPERATURE", "celsius"), tat = num6("TOTAL AIR TEMPERATURE", "celsius");
      const pAmb = num6("AMBIENT PRESSURE", "inHg") * 0.491154, alt = altOf(pAmb);
      const kias = num6("AIRSPEED INDICATED", "knots");
      const doors = readDoors();
      const bl = this.bleed;
      bl.update({
        now,
        dt,
        ground,
        oat,
        pAmb,
        dc1,
        dc2,
        ess,
        extDoor: doors[7] ? doors[7].open : false,
        sel: { L: on("BLEED_LH"), R: on("BLEED_RH"), apu: on("BLEED_APU"), x: on("XBLEED") }
      });
      const ec = this.ecs;
      ec.update({
        now,
        dt,
        ground,
        oat,
        tat,
        kcas: kias,
        dc1,
        dc2,
        ne1,
        ne2,
        side: { L: bl.sideL, R: bl.sideR },
        lock: { L: bl.L.lock, R: bl.R.lock },
        pb: {
          packL: on("PACK_LH"),
          packR: on("PACK_RH"),
          econ: on("FLOW_MODE"),
          cabMan: on("TEMP_CABIN_MAN"),
          ckpMan: on("TEMP_COCKPIT_MAN"),
          recirc: on("FAN_RECIRC"),
          efis: on("FAN_EFIS"),
          avionic: on("FAN_AVIONIC")
        },
        selCab: v("TEMP_SEL_CABIN"),
        selCkp: v("TEMP_SEL_COCKPIT"),
        faAdj: num6(CAB.FA_TEMP) || 0,
        lpCart: doors[6] ? doors[6].open : false
      });
      const cp = this.cpcs;
      const t1 = num6(ENG.TLA_1), t2 = num6(ENG.TLA_2), cam = tlaPct(36);
      cp.update({
        now,
        dt,
        ground,
        pAmb,
        alt,
        vs: num6("VERTICAL SPEED", "feet per minute"),
        kias,
        qnh: num6("KOHLSMAN SETTING MB:1", "millibars"),
        dc1,
        dc2,
        ess,
        man: on("PRESS_AUTO_MAN"),
        dumpPb: on("CAB_DUMP"),
        knob: v("MAN_CAB_ALT"),
        elvSet: v("ELV_SET"),
        bothAdv: t1 > cam && t2 > cam,
        anyGi: t1 <= cam || t2 <= cam,
        doorsClosed: doors.slice(0, 3).every((d) => !d.open),
        inflow: ec.flow + (ec.lp ? 0.8 : 0),
        vacuum: num6(ICE.BLEED_P) > 0,
        adc1: num6("L:DO328_ADC_VALID_1") > 0.5,
        adc2: num6("L:DO328_ADC_VALID_2") > 0.5
      });
      if (now - this.simT > 200) {
        this.sim.update(now, cp.cab, cp.dump && cp.aft > 0.5 || Math.round(num6(FAIL.CAB_LEAK)) === 2);
        this.simT = now;
      }
      const ox = this.oxy;
      ox.update({
        now,
        dt,
        ground,
        cab: cp.cab,
        alt,
        oat,
        dc1,
        supplyOff: on("OXY_PAX_SUPPLY"),
        dropMan: v("OXY_DROPOUT") > 0.5,
        le: cp.disp === 1 ? cp.elev : NaN
      });
      const lp = lampPower(), lt = num6(ELEC.LAMP_TEST) > 0.5;
      const lamps = [
        ["BLEED_LH_BAR", on("BLEED_LH")],
        ["BLEED_LH_OFF", !on("BLEED_LH")],
        ["BLEED_RH_BAR", on("BLEED_RH")],
        ["BLEED_RH_OFF", !on("BLEED_RH")],
        ["BLEED_APU_ON", on("BLEED_APU")],
        ["BLEED_APU_AVAIL", num6(APU.AVAIL) > 0.5 && !on("BLEED_APU")],
        ["BLEED_EXT_EXT", !!doors[7] && doors[7].open],
        ["XBLEED_OPEN", on("XBLEED")],
        ["XBLEED_CLOSED", !on("XBLEED")],
        ["PACK_LH_BAR", on("PACK_LH")],
        ["PACK_LH_OFF", !on("PACK_LH")],
        ["PACK_RH_BAR", on("PACK_RH")],
        ["PACK_RH_OFF", !on("PACK_RH")],
        ["FLOW_MODE_HIGH", ec.high],
        ["TEMP_CABIN_MAN_MAN", on("TEMP_CABIN_MAN")],
        ["TEMP_COCKPIT_MAN_MAN", on("TEMP_COCKPIT_MAN")],
        ["FAN_RECIRC_OFF", !on("FAN_RECIRC")],
        ["FAN_EFIS_OFF", !on("FAN_EFIS")],
        ["FAN_EFIS_FAIL", ec.efisFail],
        ["FAN_AVIONIC_OFF", !on("FAN_AVIONIC")],
        ["FAN_AVIONIC_FAIL", ec.aviFail],
        ["PRESS_AUTO_MAN_MAN", on("PRESS_AUTO_MAN")],
        ["CAB_DUMP_DUMP", on("CAB_DUMP")],
        ["OXY_PAX_SUPPLY_OFF", on("OXY_PAX_SUPPLY")]
      ];
      for (const [k, x] of lamps) {
        const lv = LTX[k];
        if (lv) {
          setL(lv, lp && (x || lt) ? 1 : 0);
        }
      }
      const sL = bl.sideL, sR = bl.sideR;
      setL(AIR.DUCT_L, r1(sL.p));
      setL(AIR.DUCT_R, r1(sR.p));
      setL(ENG.START_P, Math.round(Math.max(sL.p, sR.p)));
      setL(AIR.DUCT_T_L, Math.round(sL.t));
      setL(AIR.DUCT_T_R, Math.round(sR.t));
      setL(AIR.BLEED_L, b(bl.L.md > 0.5));
      setL(AIR.BLEED_R, b(bl.R.md > 0.5));
      setL(AIR.HP_L, b(bl.L.hp));
      setL(AIR.HP_R, b(bl.R.hp));
      setL(AIR.APU_LCV, b(bl.lcv > 0.5));
      setL(AIR.XBLEED, b(bl.xpos > 0.5));
      setL(AIR.EXT_AIR, b(bl.ext));
      setL(AIR.BLEED_FAULT_L, bl.faultBits(bl.L));
      setL(AIR.BLEED_FAULT_R, bl.faultBits(bl.R));
      setL(AIR.APU_LEAK, b(bl.apuLeak));
      setL(AIR.SOV_FAIL, bl.sovFail);
      setL(CPCS.M_ECS, (bl.L.ovht3 ? 1 : 0) | (bl.R.ovht3 ? 2 : 0));
      setL(AIR.PACK_L, r1(ec.L.flow));
      setL(AIR.PACK_R, r1(ec.R.flow));
      setL(AIR.PACK_OVHT_L, b(ec.L.ovht));
      setL(AIR.PACK_OVHT_R, b(ec.R.ovht));
      setL(AIR.PACK_FAIL_L, b(ec.L.fail));
      setL(AIR.PACK_FAIL_R, b(ec.R.fail));
      setL(AIR.CDT_L, Math.round(ec.L.cdt));
      setL(AIR.CDT_R, Math.round(ec.R.cdt));
      setL(AIR.HX_FAN_L, b(ec.L.hx));
      setL(AIR.HX_FAN_R, b(ec.R.hx));
      setL(AIR.HX_FAN_FAIL_L, b(ec.L.hxFail));
      setL(AIR.HX_FAN_FAIL_R, b(ec.R.hxFail));
      setL(AIR.T_CAB, r1(ec.cab.t));
      setL(AIR.T_CKP, r1(ec.ckp.t));
      setL(AIR.T_CAB_SEL, r1(ec.cab.sel));
      setL(AIR.T_CKP_SEL, r1(ec.ckp.sel));
      setL(AIR.SUPPLY_CAB, Math.round(ec.cab.sup));
      setL(AIR.SUPPLY_CKP, Math.round(ec.ckp.sup));
      setL(AIR.TCV_CAB, Math.round(ec.cab.tcv));
      setL(AIR.TCV_CKP, Math.round(ec.ckp.tcv));
      setL(AIR.FAN_REC, b(ec.recRun.fwd || ec.recRun.aft));
      setL(AIR.REC_FAN_FAIL, ec.recFail);
      setL(AIR.REC_FAST, b(ec.recFast));
      setL(AIR.FAN_EFIS, b(ec.efis));
      setL(AIR.FAN_AVI, b(ec.avi));
      setL(AIR.CAB_ALT, Math.round(cp.ind.cab));
      setL(AIR.CAB_RATE, Math.round(cp.ind.rate));
      setL(AIR.DP, Math.round(cp.ind.dp * 100) / 100);
      setL(AIR.LAND_ELEV, cp.elev);
      setL(AIR.ELEV_DISP, cp.disp);
      setL(AIR.ELEV_CODE, cp.code);
      setL(AIR.OUTFLOW, Math.round(Math.max(cp.aft, cp.fwd) * 100) / 100);
      setL(AIR.OUTFLOW_AFT, Math.round(cp.aft * 100) / 100);
      setL(AIR.OUTFLOW_FWD, Math.round(cp.fwd * 100) / 100);
      setL(AIR.CPCS_PHASE, cp.phase);
      setL(AIR.CAB_TARGET, cp.target);
      setL(AIR.CAB_ALT_BKUP, Math.round(cp.cabB));
      setL(AIR.CAB_RATE_BKUP, Math.round(cp.rateB));
      setL(AIR.CAB_WARN, b(cp.warn));
      setL(AIR.SIMCAB, Math.round(this.sim.simCab));
      setL(CPCS.AUTO_FAIL, b(cp.autoFail));
      setL(CPCS.MISCOMPARE, b(cp.miscompare));
      setL(CPCS.DIFF, b(cp.diffAlert(ground)));
      setL(CPCS.M_CPCS, cp.maint);
      setL(AIR.OXY_PAX, !ox.powered ? -1 : on("OXY_PAX_SUPPLY") ? 0 : ox.solenoid ? 2 : 1);
      setL(AIR.OXY_MASKS, b(ox.dropped));
      setL(OXY.QTY_1, ox.qty[0]);
      setL(OXY.QTY_2, ox.qty[1]);
      setL(OXY.QTY_FAIL_1, b(ox.qtyFail[0]));
      setL(OXY.QTY_FAIL_2, b(ox.qtyFail[1]));
      setL(OXY.CREW_LOW, b(ox.crewLow));
      setL(OXY.PAX_LOW, b(ox.paxLow));
      setL(OXY.DROP_OUT_AUTO, b(ox.dropOutAuto));
      setL(OXY.CREW_PSI, Math.round(ox.crewPsi));
      setL(OXY.PAX_PSI, r1(ox.paxPsi));
      setL(OXY.BOTTLE_PSI, Math.round(ox.psi));
      setL(OXY.QTY_LOW, b(ox.qtyLow()));
      setL(OXY.CREW_MODE, ox.crewOn);
      setL(CPCS.M_OXY, 0);
    }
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

  // ../../ts/src/systems/RefuelLogic.ts
  var num7 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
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
      if (num7(RF.SET_SRC) > 0.5) {
        setL2(RF.SET_SRC, 0);
        if (this.planFuel >= 0) {
          this.presel = clampP(this.planFuel);
          this.cockpit = true;
        }
      }
      const setReq = num7(RF.SET);
      if (setReq > 0.5) {
        setL2(RF.SET, 0);
        this.presel = clampP(setReq - 1);
        this.cockpit = true;
      }
      const ess = dc("ESS_BUS"), qs = Math.round(num7(RF.QTY_STEP));
      if (qs !== 0) {
        setL2(RF.QTY_STEP, 0);
      }
      const q = ess ? Math.round(num7(RF.QTY_SW)) : 0;
      const dq = this.qty.step(Math.sign(q), dt) + (ess ? Math.max(-10, Math.min(10, qs)) * PRESEL_STEP : 0);
      if (dq !== 0) {
        this.presel = clampP(this.presel + dq);
        this.cockpit = true;
      }
      const ground = num7("SIM ON GROUND", "bool") > 0.5, door = num7(REFUEL_DOOR) > 50;
      if (num7(RF.MASTER) > 0.5 && (!door || !ground)) {
        setL2(RF.MASTER, 0);
      }
      this.masterOn = num7(RF.MASTER) > 0.5 && door && ground;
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
      const i = this.live ? Math.round(num7(RF.INC)) : 0;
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
        const v = this.live ? Math.round(num7(s === "L" ? RF.SW_L : RF.SW_R)) : 0;
        if (v !== 0 && this.sw[s] === 0 && this.cockpit) {
          this.presel = 0;
          this.cockpit = false;
        }
        this.sw[s] = v;
      }
      const truck = num7(RF.TRUCK) > 0.5 || num7(RF.GSX_TRUCK) > 0.5;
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
              if (num7(s === "L" ? FAIL.REFUEL_VLV_L : FAIL.REFUEL_VLV_R) > 0.5) {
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
      const x = this.live ? Math.round(num7(RF.XFER)) : 0;
      this.conn = x !== 0;
      let xfer = false;
      if (x !== 0) {
        const from = x < 0 ? "R" : "L", to = x < 0 ? "L" : "R";
        const pump = num7(from === "L" ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5 && (to === "L" || num7(FUEL.XFEED_POS) > 0.98);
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
  var num8 = (n, u = "number") => SimVar.GetSimVarValue(n, u) || 0;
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
      const v = num8("FUEL WEIGHT PER GALLON", "pounds");
      this.lbGal = v > 5 ? v : 6.7;
      for (const s of ["L", "R"]) {
        const g = num8(SIM[s], "gallons");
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
        const boost = num8(s === "L" ? FUEL.JET_P_L : FUEL.JET_P_R) > 8.5 || num8(s === "L" ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5;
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
        L: { offS: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false },
        R: { offS: -1, err: 0, latch: NaN, usedRef: 0, failBefore: false, manSeen: 0, wasFail: false }
      };
      this.last = 0;
      this.lastSim = 0;
      this.init = false;
      /** the processor's reading (lb) per wing, NaN when that processor has failed or is unpowered - RefuelLogic */
      this.gauge = { L: NaN, R: NaN };
      /** gauging valid per wing (the EICAS has data) */
      this.valid = { L: true, R: true };
      /** wing quantity as indicated (gauged or calculated; NaN = dashes) - CasLogic imbalance */
      this.ind = { L: NaN, R: NaN };
    }
    update(now, tanks2) {
      const dtW = this.last ? Math.min(1, (now - this.last) / 1e3) : 0.1;
      this.last = now;
      const simT = num6("E:SIMULATION TIME", "seconds");
      const dt = simT > 0 && this.lastSim > 0 ? Math.max(0, Math.min(1, simT - this.lastSim)) : dtW;
      this.lastSim = simT;
      if (!this.init) {
        this.init = true;
        for (const s of SIDES2) {
          setL4(K[s].man, 0);
        }
      }
      const pitchUp = -num6("PLANE PITCH DEGREES", "degrees"), bank = num6("PLANE BANK DEGREES", "degrees");
      let qFail = 0, accur = 0, contamM = 0, lowFail = 0, manOk = 0;
      for (const s of SIDES2) {
        const k = K[s], st = this.st[s];
        const pwr = s === "L" ? dc("DC_BUS_2") : dc("DC_BUS_1") && CB.ok("C1");
        const procFail = num6(k.proc) > 0.5;
        if (pwr) {
          st.offS = -1;
        } else {
          st.offS = st.offS < 0 ? 0 : st.offS + dt;
        }
        const noData = !pwr && st.offS >= FQV.ARINC_S - 1e-6;
        const ok = pwr && !procFail;
        const fail = procFail || noData;
        const unit = num6(k.unit) > 0.5, contam = num6(k.contam) > 0.5;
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
        const comb = num6(`GENERAL ENG COMBUSTION:${k.eng}`, "bool") > 0.5, used = num6(`GENERAL ENG FUEL USED SINCE START:${k.eng}`, "pounds");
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
        const man = Math.round(num6(k.man));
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
        if (num6(k.low) > 0.5) {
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

  // ../../ts/src/shared/Mx.ts
  var num9 = (n, u = "number") => {
    try {
      return SimVar.GetSimVarValue(n, u) || 0;
    } catch (e) {
      return 0;
    }
  };
  var MX_LIST = [
    { id: "COWL_L", label: "LH engine cowl", sub: "Both access doors up on their hold-open rods", cmd: "L:DO328_MX_COWL_L", pos: "L:DO328_COWL_POS_L", secs: 12, eng: 1, group: "eng" },
    { id: "COWL_R", label: "RH engine cowl", sub: "Both access doors up on their hold-open rods", cmd: "L:DO328_MX_COWL_R", pos: "L:DO328_COWL_POS_R", secs: 12, eng: 2, group: "eng" },
    { id: "OIL_L", label: "LH oil access door", sub: "Oil tank filler cap", cmd: "L:DO328_MX_OIL_L", pos: "L:DO328_OIL_POS_L", secs: 1.5, eng: 1, group: "eng" },
    { id: "OIL_R", label: "RH oil access door", sub: "Oil tank filler cap", cmd: "L:DO328_MX_OIL_R", pos: "L:DO328_OIL_POS_R", secs: 1.5, eng: 2, group: "eng" },
    { id: "HYD_A", label: "Hydraulic bay A", sub: "LH belly fairing - reservoir sight glass, AC pump, filters, accumulator gauge", cmd: "L:DO328_MX_HYD_A", pos: "L:DO328_DOOR_HYD_A", secs: 2, eng: 0, group: "bay" },
    { id: "HYD_B", label: "Hydraulic bay B", sub: "RH belly fairing - reservoir sight glass, AC / DC pumps, accumulator and E/P brake gauges", cmd: "L:DO328_MX_HYD_B", pos: "L:DO328_DOOR_HYD_B", secs: 2, eng: 0, group: "bay" },
    { id: "O2_BOTTLE", label: "Oxygen bottle compartment", sub: "RH belly fairing - the two 77 cu ft bottles and their shut-off valves", cmd: "L:DO328_MX_O2_BOTTLE", pos: "L:DO328_DOOR_O2_BOTTLE", secs: 2, eng: 0, group: "bay" },
    { id: "O2_SERVICE", label: "Oxygen service panel", sub: "RH belly fairing - filling valve and the two bottle pressure gauges", cmd: "L:DO328_MX_O2_SERVICE", pos: "L:DO328_DOOR_O2_SERVICE", secs: 1.5, eng: 0, group: "bay" }
  ];
  var MXV = { ENG_N2_MAX: 5, TAXI_KT: 2 };
  function engRunning(n) {
    if (num9(`GENERAL ENG STARTER:${n}`, "bool") > 0.5 || num9(`GENERAL ENG COMBUSTION:${n}`, "bool") > 0.5) {
      return true;
    }
    return Math.max(num9(`TURB ENG N2:${n}`, "percent"), num9(`TURB ENG CORRECTED N2:${n}`, "percent")) >= MXV.ENG_N2_MAX;
  }
  function mxBlock(d) {
    if (num9("SIM ON GROUND", "bool") < 0.5) {
      return "air";
    }
    if (Math.abs(num9("GROUND VELOCITY", "knots")) > MXV.TAXI_KT) {
      return "taxi";
    }
    if (d.eng && engRunning(d.eng)) {
      return "eng";
    }
    return "";
  }

  // ../../ts/src/systems/MxLogic.ts
  var MxLogic = class {
    constructor() {
      this.last = MX_LIST.map(() => -1);
      this.moving = MX_LIST.map(() => false);
      this.prevT = -1;
      /** blocked reasons last frame (bench / EFB toast) */
      this.block = MX_LIST.map(() => "");
    }
    update(now) {
      const dt = this.prevT < 0 ? 0 : Math.min(0.5, Math.max(0, (now - this.prevT) / 1e3));
      this.prevT = now;
      MX_LIST.forEach((d, i) => {
        let cmd = num6(d.cmd) > 0.5 ? 1 : 0;
        const why = mxBlock(d);
        this.block[i] = why;
        const pos = Math.max(0, Math.min(100, num6(d.pos) || 0));
        if (why && cmd) {
          setL(d.cmd, 0);
          cmd = 0;
        }
        if (this.last[i] < 0) {
          this.last[i] = cmd;
          if (pos > 0.5 && !cmd && why) {
            this.moving[i] = true;
          }
        }
        if (cmd !== this.last[i]) {
          this.last[i] = cmd;
          this.moving[i] = true;
        }
        if (why && pos > 0) {
          this.moving[i] = true;
        }
        if (!this.moving[i]) {
          return;
        }
        const tgt = cmd * 100, step = 100 * dt / d.secs;
        const np = pos < tgt ? Math.min(tgt, pos + step) : Math.max(tgt, pos - step);
        if (np !== pos) {
          setL(d.pos, Math.round(np * 1e3) / 1e3);
        }
        if (np === tgt) {
          this.moving[i] = false;
        }
      });
    }
  };

  // air_host.ts
  var set = (n, v) => {
    SimVar.SetSimVarValue(n, "number", v);
  };
  var V = new Proxy({}, { set: (_t, k, v) => {
    set(String(k), v);
    return true;
  } });
  for (const i of [6, 7, 8, 9, 10]) {
    V[`ELECTRICAL BUS VOLTAGE:${i}`] = 27;
  }
  V["SIM ON GROUND"] = 1;
  V["AMBIENT PRESSURE"] = 29.92;
  V["AMBIENT TEMPERATURE"] = 22;
  V["L:DO328_OH_ELV_SET"] = 1;
  V["L:DO328_ADC_VALID_1"] = 1;
  V["L:DO328_ADC_VALID_2"] = 1;
  V["L:DO328_APU_AVAIL"] = 1;
  for (const k of ["BLEED_APU", "PACK_LH", "PACK_RH", "XBLEED", "FAN_RECIRC", "FAN_EFIS", "FAN_AVIONIC"]) {
    V[`L:DO328_OH_${k}`] = 1;
  }
  V["FUEL WEIGHT PER GALLON"] = 6.7;
  V["FUEL TANK LEFT MAIN QUANTITY"] = 112;
  V["FUEL TANK RIGHT MAIN QUANTITY"] = 112;
  var air = new AirLogic();
  var tanks = new TankLogic();
  var refuel = new RefuelLogic();
  var fq = new FqLogic();
  var mx = new MxLogic();
  window.__mx = mx;
  window.__air = air;
  window.__refuel = refuel;
  window.__tanks = tanks;
  var last = Date.now();
  setInterval(() => {
    const now = Date.now(), dt = Math.min(0.5, (now - last) / 1e3);
    last = now;
    try {
      air.update();
      tanks.update(dt);
      fq.update(now, tanks);
      refuel.update(now, dt, tanks, fq);
      mx.update(now);
    } catch (e) {
      console.error(e);
    }
  }, 100);
})();
