// DO328JET - failure catalogue, triggers and the arming scheduler (v0.47 Failures app, the author: 'I guess we also need a failures app' -
// fail now + reset, triggered (altitude / speed / time), random, new failure types).  Shared by the EFB app (efb/apps/FailuresApp.ts),
// the systems host (systems/FailLogic.ts) and the offline bench (test/fail_bench.ts) - no SimVar access in here.
//   catalogue  every failure the systems model can take: the L:var it sets (value or bit), the crew alerts it is expected to raise
//              (CAS keys, shared/CasTable.ts) and whether it only makes sense in the air.
//   triggers   now / after N minutes (sim time, so pauses and sim rate count) / passing an altitude (climbing or descending) / passing
//              an indicated airspeed (accelerating or decelerating); 'in flight only' holds a due failure until the wheels are off.
//   random     n failures from the chosen groups at random times inside a window, hidden until they happen.
//   protocol   (DataStorage, shared by both iPads and the host): each iPad writes commands to DO328_FAIL_CMD_<1|2> as 'lastSeq|[{s, c}]'; the
//              host applies them and publishes DO328_FAIL_PLAN {n, armed, log} (counter first).  Immediate failures and repairs are
//              plain L:var writes from the iPad.
import { DOORFAIL, FAIL } from './LVars';

export type FailGroup = 'Electrical' | 'Engines' | 'Fire' | 'Fuel' | 'Hydraulics' | 'Air & Pressurization' | 'Oxygen' | 'Ice & Rain' | 'Flight Instruments' |
  'Flight Controls' | 'Landing Gear' | 'APU' | 'Doors';
export const FAIL_GROUPS: FailGroup[] = ['Engines', 'Fire', 'Electrical', 'Fuel', 'Hydraulics', 'Air & Pressurization', 'Oxygen', 'Ice & Rain',
  'Flight Instruments', 'Flight Controls', 'Landing Gear', 'APU', 'Doors'];

export interface FailDef {
  id: string; group: FailGroup; label: string; detail?: string;
  lv: string; val?: number; bit?: number;          // set lv = val (default 1), or set bit `bit` of a mask L:var
  cas?: string[];                                  // CasTable keys the crew should see
  air?: boolean;                                   // only meaningful in flight (random picks wait for the air)
  noRandom?: boolean;
}
const F = FAIL;
const D: FailDef[] = [
  // ---------------------------------------------------------------- engines
  { id: 'FLAMEOUT_LH', group: 'Engines', label: 'LH engine flameout', detail: 'Fuel interruption. Relights with the airstart procedure (lever to CUT OFF first).', lv: F.FLAMEOUT_LH, cas: ['L_ENG_FAIL'], air: true },
  { id: 'FLAMEOUT_RH', group: 'Engines', label: 'RH engine flameout', detail: 'Fuel interruption. Relights with the airstart procedure (lever to CUT OFF first).', lv: F.FLAMEOUT_RH, cas: ['R_ENG_FAIL'], air: true },
  { id: 'ENG_LH', group: 'Engines', label: 'LH engine failure', detail: 'Mechanical failure - the engine will not relight.', lv: F.ENG_LH, cas: ['L_ENG_FAIL'], air: true },
  { id: 'ENG_RH', group: 'Engines', label: 'RH engine failure', detail: 'Mechanical failure - the engine will not relight.', lv: F.ENG_RH, cas: ['R_ENG_FAIL'], air: true },
  // v1.83 (the author 2026-11-16: 'can we add compressor stall to the failures'): FadecLogic - see there for the behaviour
  { id: 'STALL_LH', group: 'Engines', label: 'LH compressor stall', detail: 'Surges above mid power: bangs, N1 / N2 roll back, ITT climbs. Pull the thrust lever back to about mid travel to clear it; it comes back if the lever is advanced again. Sustained surging flames the engine out.', lv: F.STALL_LH },
  { id: 'STALL_RH', group: 'Engines', label: 'RH compressor stall', detail: 'Surges above mid power: bangs, N1 / N2 roll back, ITT climbs. Pull the thrust lever back to about mid travel to clear it; it comes back if the lever is advanced again. Sustained surging flames the engine out.', lv: F.STALL_RH },
  { id: 'START_LH', group: 'Engines', label: 'LH start valve stuck closed', detail: 'No air to the starter: no N2 rise on a start.', lv: F.START_LH, noRandom: true },
  { id: 'START_RH', group: 'Engines', label: 'RH start valve stuck closed', detail: 'No air to the starter: no N2 rise on a start.', lv: F.START_RH, noRandom: true },
  // ---------------------------------------------------------------- fire
  { id: 'FIRE_LH', group: 'Fire', label: 'LH engine fire', lv: F.FIRE_LH, cas: ['RWP_LH_ENG_FIRE'] },
  { id: 'FIRE_RH', group: 'Fire', label: 'RH engine fire', lv: F.FIRE_RH, cas: ['RWP_RH_ENG_FIRE'] },
  { id: 'FIRE_APU', group: 'Fire', label: 'APU fire', lv: F.FIRE_APU, cas: ['RWP_APU_FIRE'] },
  { id: 'FIRE_CARGO', group: 'Fire', label: 'Cargo compartment smoke', lv: F.FIRE_CARGO, cas: ['RWP_CARG_FIRE'] },
  { id: 'LOOP_LH', group: 'Fire', label: 'LH engine detector loop fault', detail: 'LOOP FAIL light on the fire panel; no fire detection on that loop.', lv: F.LOOP_LH },
  { id: 'LOOP_RH', group: 'Fire', label: 'RH engine detector loop fault', detail: 'LOOP FAIL light on the fire panel; no fire detection on that loop.', lv: F.LOOP_RH },
  { id: 'LOOP_APU', group: 'Fire', label: 'APU detector loop fault', lv: F.LOOP_APU },
  { id: 'LOOP_CARGO', group: 'Fire', label: 'Cargo smoke detector fault', lv: F.LOOP_CARGO },
  // ---------------------------------------------------------------- electrical
  { id: 'GEN_LH', group: 'Electrical', label: 'LH DC generator', lv: F.GEN_LH, cas: ['L_DC_GEN_FAIL'] },
  { id: 'GEN_RH', group: 'Electrical', label: 'RH DC generator', lv: F.GEN_RH, cas: ['R_DC_GEN_FAIL'] },
  { id: 'GEN_APU', group: 'Electrical', label: 'APU generator', lv: F.GEN_APU, cas: ['APU_GEN_FAIL'] },
  { id: 'ALT_LH', group: 'Electrical', label: 'LH alternator (AC)', lv: F.ALT_LH, cas: ['L_ALT_FAIL'] },
  { id: 'ALT_RH', group: 'Electrical', label: 'RH alternator (AC)', lv: F.ALT_RH, cas: ['R_ALT_FAIL'] },
  { id: 'BAT_1', group: 'Electrical', label: 'Battery 1', lv: F.BAT_1, cas: ['BATT_1_FAIL'] },
  { id: 'BAT_2', group: 'Electrical', label: 'Battery 2', lv: F.BAT_2, cas: ['BATT_2_FAIL'] },
  { id: 'INV_1', group: 'Electrical', label: 'Inverter 1', lv: F.INV_1, cas: ['INV_1_FAIL'] },
  { id: 'INV_2', group: 'Electrical', label: 'Inverter 2', lv: F.INV_2, cas: ['INV_2_FAIL'] },
  { id: 'TRU', group: 'Electrical', label: 'Transformer rectifier unit', lv: F.TRU, cas: ['TRU_FAIL'] },
  // ---------------------------------------------------------------- fuel
  { id: 'ELPMP_LH', group: 'Fuel', label: 'LH electric fuel pump', lv: F.ELPMP_LH, cas: ['FUEL_ELPMP_FAIL'] },
  { id: 'ELPMP_RH', group: 'Fuel', label: 'RH electric fuel pump', lv: F.ELPMP_RH, cas: ['FUEL_ELPMP_FAIL'] },
  { id: 'JETPMP_LH', group: 'Fuel', label: 'LH jet pump', lv: F.JETPMP_LH, cas: ['FUEL_JETPMP_FAIL'] },
  { id: 'JETPMP_RH', group: 'Fuel', label: 'RH jet pump', lv: F.JETPMP_RH, cas: ['FUEL_JETPMP_FAIL'] },
  { id: 'XFEED', group: 'Fuel', label: 'Cross-feed valve stuck', lv: F.XFEED, cas: ['FUEL_XFEED_FAIL'] },
  { id: 'REFUEL_VLV_L', group: 'Fuel', label: 'LH refuel valve', detail: 'Fails its test at the start of automatic refuelling: HI LEVEL flashes on the refuel panel and the LH wing stops filling.', lv: F.REFUEL_VLV_L, noRandom: true },
  { id: 'REFUEL_VLV_R', group: 'Fuel', label: 'RH refuel valve', detail: 'Fails its test at the start of automatic refuelling: HI LEVEL flashes on the refuel panel and the RH wing stops filling.', lv: F.REFUEL_VLV_R, noRandom: true },
  // v0.54 fuel quantity gauging (FqLogic)
  { id: 'FQ_PROC_L', group: 'Fuel', label: 'LH fuel quantity processor', detail: 'No LH gauging: QTY FAIL. Calculated fuel (amber C) if it fails after engine start; amber dashes before the start (enter the magna-stick reading with FUEL SET > LMAN). The refuel panel shows HELP.', lv: F.FQ_PROC_L, cas: ['L_FUEL_QTY_FAIL'] },
  { id: 'FQ_PROC_R', group: 'Fuel', label: 'RH fuel quantity processor', detail: 'No RH gauging: QTY FAIL. Calculated fuel (amber C) if it fails after engine start; amber dashes before the start (enter the magna-stick reading with FUEL SET > RMAN). The refuel panel shows HELP.', lv: F.FQ_PROC_R, cas: ['R_FUEL_QTY_FAIL'] },
  { id: 'FQ_UNIT_L', group: 'Fuel', label: 'LH fuel quantity probe', detail: 'One capacitance unit failed: QTY ACCUR. The LH reading drifts with pitch and bank (a few per cent in a climb or turn).', lv: F.FQ_UNIT_L, cas: ['L_FUEL_QTY_ACCUR'] },
  { id: 'FQ_UNIT_R', group: 'Fuel', label: 'RH fuel quantity probe', detail: 'One capacitance unit failed: QTY ACCUR. The RH reading drifts with pitch and bank (a few per cent in a climb or turn).', lv: F.FQ_UNIT_R, cas: ['R_FUEL_QTY_ACCUR'] },
  { id: 'FUEL_CONTAM_L', group: 'Fuel', label: 'Water in LH fuel', detail: 'FUEL CONTAMIN + QTY ACCUR: the LH probes read about 3 % high.', lv: F.FUEL_CONTAM_L, cas: ['L_FUEL_CONTAMIN', 'L_FUEL_QTY_ACCUR'] },
  { id: 'FUEL_CONTAM_R', group: 'Fuel', label: 'Water in RH fuel', detail: 'FUEL CONTAMIN + QTY ACCUR: the RH probes read about 3 % high.', lv: F.FUEL_CONTAM_R, cas: ['R_FUEL_CONTAMIN', 'R_FUEL_QTY_ACCUR'] },
  { id: 'FUEL_LOWSNS_L', group: 'Fuel', label: 'LH low-level sensor', detail: 'FUEL LOW FAIL: no LEVEL LOW warning and no automatic ELPMP start at low level on the LH side (QRH: ELPMP ON).', lv: F.FUEL_LOWSNS_L, cas: ['L_FUEL_LOW_FAIL'] },
  { id: 'FUEL_LOWSNS_R', group: 'Fuel', label: 'RH low-level sensor', detail: 'FUEL LOW FAIL: no LEVEL LOW warning and no automatic ELPMP start at low level on the RH side (QRH: ELPMP ON).', lv: F.FUEL_LOWSNS_R, cas: ['R_FUEL_LOW_FAIL'] },
  // ---------------------------------------------------------------- hydraulics
  { id: 'HYD_A', group: 'Hydraulics', label: 'System A pump', lv: F.HYD_A, cas: ['HYD_A_PMP_FAIL'] },
  { id: 'HYD_B', group: 'Hydraulics', label: 'System B pump', lv: F.HYD_B, cas: ['HYD_B_PMP_FAIL'] },
  { id: 'HYD_STBY', group: 'Hydraulics', label: 'Standby (DC) pump', detail: 'Shows when the pump is called for.', lv: F.HYD_STBY, cas: ['HYD_STBY_PMP_FAIL'] },
  // v0.53 gear / hydraulics pass
  { id: 'HYD_LEAK_A', group: 'Hydraulics', label: 'System A leak (slow)', detail: 'Fluid lost while A is pressurized: QTY LOW after about 25 minutes, then the pump runs dry (PRSS LOW, PMP FAIL).', lv: F.HYD_LEAK_A, val: 1, cas: ['HYD_A_QTY_LOW'] },
  { id: 'HYD_LEAK_B', group: 'Hydraulics', label: 'System B leak (slow)', detail: 'Fluid lost while B is pressurized: QTY LOW after about 25 minutes, then the pumps run dry.', lv: F.HYD_LEAK_B, val: 1, cas: ['HYD_B_QTY_LOW'] },
  { id: 'HYD_BURST_A', group: 'Hydraulics', label: 'System A line burst', detail: 'Large leak: QTY LOW within two minutes, then A is lost.', lv: F.HYD_LEAK_A, val: 2, cas: ['HYD_A_QTY_LOW', 'HYD_A_PRSS_LOW'] },
  { id: 'HYD_BURST_B', group: 'Hydraulics', label: 'System B line burst', detail: 'Large leak: QTY LOW within two minutes, then B is lost (flaps, NWS, normal brakes, inboard spoilers).', lv: F.HYD_LEAK_B, val: 2, cas: ['HYD_B_QTY_LOW', 'HYD_B_PRSS_LOW'] },
  { id: 'HYD_OVHT_A', group: 'Hydraulics', label: 'System A pump overheat', detail: 'The AC pump motor overheats: PMP OVHT on the HYDR page and TEMP HIGH a few minutes later.', lv: F.HYD_OVHT_A, cas: ['HYD_A_TEMP_HIGH'] },
  { id: 'HYD_OVHT_B', group: 'Hydraulics', label: 'System B pump overheat', detail: 'The AC pump motor overheats: PMP OVHT on the HYDR page and TEMP HIGH a few minutes later.', lv: F.HYD_OVHT_B, cas: ['HYD_B_TEMP_HIGH'] },
  { id: 'HYD_HIGH_A', group: 'Hydraulics', label: 'System A over-pressure', detail: 'Pump compensator fault: pressure climbs to about 3,550 psi (PRSS HIGH).', lv: F.HYD_HIGH_A, cas: ['HYD_A_PRSS_HIGH'] },
  { id: 'HYD_HIGH_B', group: 'Hydraulics', label: 'System B over-pressure', detail: 'Pump compensator fault: pressure climbs to about 3,550 psi (PRSS HIGH).', lv: F.HYD_HIGH_B, cas: ['HYD_B_PRSS_HIGH'] },
  { id: 'HYD_QTY_A', group: 'Hydraulics', label: 'System A reservoir sensor', lv: F.HYD_QTY_A, cas: ['HYD_A_QTY_FAIL'] },
  { id: 'HYD_QTY_B', group: 'Hydraulics', label: 'System B reservoir sensor', lv: F.HYD_QTY_B, cas: ['HYD_B_QTY_FAIL'] },
  // ---------------------------------------------------------------- air
  { id: 'PACK_LH', group: 'Air & Pressurization', label: 'LH pack overheat', detail: 'Compressor discharge overheats and the pack trips (PACK OVHT, L PACK FAIL). It trips again after a reset.', lv: F.PACK_LH, cas: ['L_PACK_FAIL'] },
  { id: 'PACK_RH', group: 'Air & Pressurization', label: 'RH pack overheat', detail: 'Compressor discharge overheats and the pack trips (PACK OVHT, R PACK FAIL). It trips again after a reset.', lv: F.PACK_RH, cas: ['R_PACK_FAIL'] },
  { id: 'PRECOOL_LH', group: 'Air & Pressurization', label: 'LH precooler', detail: 'Duct air too hot at take-off / climb power: bleed OVHT, the valves lock out (L PACK FAIL). BLEED pb off, then on.', lv: F.PRECOOL_LH, cas: ['L_PACK_FAIL'] },
  { id: 'PRECOOL_RH', group: 'Air & Pressurization', label: 'RH precooler', detail: 'Duct air too hot at take-off / climb power: bleed OVHT, the valves lock out (R PACK FAIL). BLEED pb off, then on.', lv: F.PRECOOL_RH, cas: ['R_PACK_FAIL'] },
  { id: 'REG_LH', group: 'Air & Pressurization', label: 'LH bleed pressure regulation', detail: 'The PRSOV stops regulating: duct overpressure, the valves lock out (OVPRSS, L PACK FAIL).', lv: F.REG_LH, cas: ['L_PACK_FAIL'] },
  { id: 'REG_RH', group: 'Air & Pressurization', label: 'RH bleed pressure regulation', detail: 'The PRSOV stops regulating: duct overpressure, the valves lock out (OVPRSS, R PACK FAIL).', lv: F.REG_RH, cas: ['R_PACK_FAIL'] },
  { id: 'MDSOV_LH', group: 'Air & Pressurization', label: 'LH main-duct PRSOV stuck closed', detail: 'BLEED SOV FAIL while the LH bleed is selected; no LH engine air.', lv: F.MDSOV_LH, cas: ['BLEED_SOV_FAIL'] },
  { id: 'MDSOV_RH', group: 'Air & Pressurization', label: 'RH main-duct PRSOV stuck closed', detail: 'BLEED SOV FAIL while the RH bleed is selected; no RH engine air.', lv: F.MDSOV_RH, cas: ['BLEED_SOV_FAIL'] },
  { id: 'XBLEED_STUCK', group: 'Air & Pressurization', label: 'X-BLEED valve stuck', detail: 'The valve stays where it is: X-BLEED FAIL 10 s after the next selection.', lv: F.XBLEED_STUCK, cas: ['X_BLEED_FAIL'], noRandom: true },
  { id: 'BLEED_LEAK_LH', group: 'Air & Pressurization', label: 'LH bleed duct leak', detail: 'Leak loop alarm while the LH duct is pressurized (indication only).', lv: F.BLEED_LEAK_LH, cas: ['L_BLEED_LEAK'] },
  { id: 'BLEED_LEAK_RH', group: 'Air & Pressurization', label: 'RH bleed duct leak', detail: 'Leak loop alarm while the RH duct is pressurized (indication only).', lv: F.BLEED_LEAK_RH, cas: ['R_BLEED_LEAK'] },
  { id: 'APU_BLEED_LEAK', group: 'Air & Pressurization', label: 'APU bleed duct leak', detail: 'Shows while APU bleed (or an HP ground cart) pressurizes the APU duct.', lv: F.APU_BLEED_LEAK, cas: ['APU_BLEED_LEAK'], noRandom: true },
  { id: 'HX_FAN_LH', group: 'Air & Pressurization', label: 'LH ground cooling fan', detail: 'HX FAN FAIL below 120 kt with the pack on; on the ground the LH pack then overheats.', lv: F.HX_FAN_LH, cas: ['HX_FAN_FAIL'] },
  { id: 'HX_FAN_RH', group: 'Air & Pressurization', label: 'RH ground cooling fan', detail: 'HX FAN FAIL below 120 kt with the pack on; on the ground the RH pack then overheats.', lv: F.HX_FAN_RH, cas: ['HX_FAN_FAIL'] },
  { id: 'REC_FAN_FWD', group: 'Air & Pressurization', label: 'Forward recirculation fan', lv: F.REC_FAN_FWD, cas: ['REC_FAN_FAIL'] },
  { id: 'REC_FAN_AFT', group: 'Air & Pressurization', label: 'Aft recirculation fan', lv: F.REC_FAN_AFT, cas: ['REC_FAN_FAIL'] },
  { id: 'TCV_CAB', group: 'Air & Pressurization', label: 'Cabin temperature valve stuck open', detail: 'Full hot air into the cabin duct (limited to 80 C): the cabin warms up in AUTO and MAN.', lv: F.TCV_CAB },
  { id: 'TCV_CKP', group: 'Air & Pressurization', label: 'Cockpit temperature valve stuck open', detail: 'Full hot air into the cockpit duct (limited to 80 C): the cockpit warms up in AUTO and MAN.', lv: F.TCV_CKP },
  { id: 'CPCS', group: 'Air & Pressurization', label: 'Pressurization controller (AUTO)', detail: 'Pressure control fault A022: the aft outflow valve closes in flight. Fly the cabin in MAN with the QRH schedule.', lv: F.CPCS, cas: ['CPCS_AUTO_FAIL'], air: true },
  { id: 'CPCS_BACKUP', group: 'Air & Pressurization', label: 'Backup cabin pressure sensor', detail: 'The backup module drifts about 1,100 ft high: CPCS MISCOMPARE (and wrong MAN-mode readings).', lv: F.CPCS_BACKUP, cas: ['CPCS_MISCOMPARE'] },
  { id: 'CAB_LEAK_SLOW', group: 'Air & Pressurization', label: 'Slow decompression', detail: 'Cabin leak: the cabin climbs at roughly 1,500 ft/min at first.', lv: F.CAB_LEAK, val: 1, cas: ['RWP_CAB_ALT'], air: true },
  { id: 'CAB_LEAK_RAPID', group: 'Air & Pressurization', label: 'Rapid decompression', detail: 'The cabin reaches the outside pressure within seconds.', lv: F.CAB_LEAK, val: 2, cas: ['RWP_CAB_ALT'], air: true },
  { id: 'FAN_EFIS', group: 'Air & Pressurization', label: 'EFIS cooling fan', lv: F.FAN_EFIS, cas: ['EFIS_FAN_FAIL'] },
  { id: 'FAN_AVIONIC', group: 'Air & Pressurization', label: 'Avionics cooling fan', lv: F.FAN_AVIONIC, cas: ['AVIONIC_FAN_FAIL'] },
  // ---------------------------------------------------------------- oxygen
  { id: 'OXY_VALVE', group: 'Oxygen', label: 'Bottle valve closed', detail: 'The crew line vents: CREW PRSS LOW and the red OXYGEN light, on the ground too.', lv: F.OXY_VALVE, cas: ['RWP_OXYGEN'] },
  { id: 'OXY_LEAK', group: 'Oxygen', label: 'Oxygen line leak', detail: 'The bottles drain about 1.5 % a minute: OXY QTY LOW after a while.', lv: F.OXY_LEAK, cas: ['OXY_QTY_LOW'] },
  { id: 'OXY_SENS_1', group: 'Oxygen', label: 'Quantity sensor 1', lv: F.OXY_SENS_1, cas: ['OXY_QTY_FAIL'] },
  { id: 'OXY_SENS_2', group: 'Oxygen', label: 'Quantity sensor 2', lv: F.OXY_SENS_2, cas: ['OXY_QTY_FAIL'] },
  { id: 'OXY_ALT_SW', group: 'Oxygen', label: 'Mask altitude switch', detail: 'The passenger masks do not drop by themselves: DROP-OUT MAN is needed.', lv: F.OXY_ALT_SW, noRandom: true },
  // ---------------------------------------------------------------- ice and rain
  { id: 'ICE_DET', group: 'Ice & Rain', label: 'Ice detector', lv: F.ICE_DET, cas: ['ICE_DETECTOR_FAIL'] },
  { id: 'WSHLD_1', group: 'Ice & Rain', label: 'Windshield heat 1', lv: F.WSHLD_1, cas: ['WSHLD_HEAT_FAIL'] },
  { id: 'WSHLD_2', group: 'Ice & Rain', label: 'Windshield heat 2', lv: F.WSHLD_2, cas: ['WSHLD_HEAT_FAIL'] },
  { id: 'PROBE_1', group: 'Ice & Rain', label: 'Probe heat 1', lv: F.PROBE_1, cas: ['PITOT_1_HEAT_FAIL'] },
  { id: 'PROBE_2', group: 'Ice & Rain', label: 'Probe heat 2', lv: F.PROBE_2, cas: ['PITOT_2_HEAT_FAIL'] },
  { id: 'PROBE_STBY', group: 'Ice & Rain', label: 'Standby probe heat', lv: F.PROBE_STBY, cas: ['PITOT_S_HEAT_FAIL'] },
  { id: 'HORN_LH', group: 'Ice & Rain', label: 'LH elevator horn heat', lv: F.HORN_LH, cas: ['L_ELEV_HEAT_FAIL'] },
  { id: 'HORN_RH', group: 'Ice & Rain', label: 'RH elevator horn heat', lv: F.HORN_RH, cas: ['R_ELEV_HEAT_FAIL'] },
  { id: 'DEICE', group: 'Ice & Rain', label: 'Airfoil de-ice boots', detail: 'Boots do not inflate when cycled.', lv: F.DEICE, cas: ['AIRFOIL_DEICE_FAIL'] },
  // ---------------------------------------------------------------- flight instruments
  { id: 'ADC_1', group: 'Flight Instruments', label: 'Air data computer 1', detail: 'Speed, altitude and VS flagged on PFD 1 (reversion: ADC 2).', lv: F.ADC_1, cas: ['ADC_1_FAIL'] },
  { id: 'ADC_2', group: 'Flight Instruments', label: 'Air data computer 2', detail: 'Speed, altitude and VS flagged on PFD 2 (reversion: ADC 1).', lv: F.ADC_2, cas: ['ADC_2_FAIL'] },
  { id: 'AHRS_1', group: 'Flight Instruments', label: 'AHRS 1', detail: 'Attitude and heading flagged on PFD 1, autopilot disengages (reversion: ATT/HDG 2).', lv: F.AHRS_1, cas: ['AHRS_1_FAIL'] },
  { id: 'AHRS_2', group: 'Flight Instruments', label: 'AHRS 2', detail: 'Attitude and heading flagged on PFD 2 (reversion: ATT/HDG 1).', lv: F.AHRS_2, cas: ['AHRS_2_FAIL'] },
  { id: 'AOA_L', group: 'Flight Instruments', label: 'LH AOA probe', detail: 'LH stick shaker and the pusher lost.', lv: F.AOA_L, cas: ['L_AOA_FAIL', 'L_SHAKER_FAIL', 'PUSHER_FAIL'] },
  { id: 'AOA_R', group: 'Flight Instruments', label: 'RH AOA probe', detail: 'RH stick shaker and the pusher lost.', lv: F.AOA_R, cas: ['R_AOA_FAIL', 'R_SHAKER_FAIL', 'PUSHER_FAIL'] },
  // ---------------------------------------------------------------- flight controls, gear
  { id: 'FLAPS', group: 'Flight Controls', label: 'Flaps jammed', detail: 'Flap control unit failure: the flaps stay where they are, the lever still moves.', lv: F.FLAPS, cas: ['FLAP_CTRL_FAIL'] },
  { id: 'GEAR_EXT', group: 'Landing Gear', label: 'Gear will not extend', detail: 'Normal extension fails - use the LDG EMG handle (emergency extension).', lv: F.GEAR_EXT, air: true },
  { id: 'GEAR_RET', group: 'Landing Gear', label: 'Gear will not retract', lv: F.GEAR_RET, noRandom: true },
  // v0.53 gear / hydraulics pass
  { id: 'BRK_COV', group: 'Landing Gear', label: 'Brake change-over valve stuck', detail: 'The valve stays where it is: if system B fails the brakes do not change over to A (ALT BRK FAIL) - use BRK COV or the park brake.', lv: F.BRK_COV, noRandom: true },
  { id: 'BRK_XDCR', group: 'Landing Gear', label: 'Brake supply pressure transducer', detail: 'Both brake supply readings agree: BRK COV FAIL. The brakes themselves work.', lv: F.BRK_XDCR, cas: ['BRK_COV_FAIL'] },
  { id: 'ASKID_NORM_D', group: 'Landing Gear', label: 'Normal anti-skid, one wheel', lv: F.ASKID_NORM, val: 1, cas: ['NORM_ANTISKID_DEGR'] },
  { id: 'ASKID_NORM', group: 'Landing Gear', label: 'Normal anti-skid', detail: 'No skid protection on the normal brakes and no automatic inboard ground spoilers - BRK COV to the alternate system.', lv: F.ASKID_NORM, val: 2, cas: ['NORM_ANTISKID_FAIL'] },
  { id: 'ASKID_ALT', group: 'Landing Gear', label: 'Alternate anti-skid', detail: 'No automatic outboard ground spoilers; alternate brakes without skid protection.', lv: F.ASKID_ALT, val: 2, cas: ['ALT_ANTISKID_FAIL'] },
  { id: 'EP_ACCU', group: 'Landing Gear', label: 'Emergency / park brake accumulator', detail: 'Loses its charge when system B is not running: E/P-BRK ACCU PRSS, the park brake may not hold.', lv: F.EP_ACCU, cas: ['E_P_BRK_ACCU_PRSS'] },
  { id: 'BRK_TEMP', group: 'Landing Gear', label: 'Brake temperature monitoring', lv: F.BRK_TEMP, cas: ['BRK_TEMP_FAIL'] },
  { id: 'NWS', group: 'Landing Gear', label: 'Nosewheel steering', detail: 'Steering control unit fault: the nosewheel castors - steer with differential braking and rudder.', lv: F.NWS, cas: ['NWS_FAIL'] },
  { id: 'NWS_BYPASS', group: 'Landing Gear', label: 'NWS bypass valve', detail: 'The bypass valve stays in the steering position (no free castoring when NWS is off).', lv: F.NWS_BYPASS, cas: ['NWS_BYPASS_FAIL'], noRandom: true },
  // ---------------------------------------------------------------- APU (value = cause, ApuLogic)
  { id: 'APU_EGT', group: 'APU', label: 'APU overtemperature (EGT)', detail: 'Automatic shutdown on the ground; APU LIMIT EXCEED in flight.', lv: F.APU, val: 1, cas: ['APU_FAIL', 'APU_LIMIT_EXCEED'] },
  { id: 'APU_OVSPD', group: 'APU', label: 'APU overspeed', detail: 'Automatic shutdown, on the ground and in flight.', lv: F.APU, val: 2, cas: ['APU_FAIL'] },
  { id: 'APU_ECU', group: 'APU', label: 'APU ECU overcurrent', lv: F.APU, val: 3, cas: ['APU_FAIL', 'APU_LIMIT_EXCEED'] },
  { id: 'APU_OILP', group: 'APU', label: 'APU low oil pressure', lv: F.APU, val: 4, cas: ['APU_FAIL', 'APU_LIMIT_EXCEED'] },
  { id: 'APU_OILT', group: 'APU', label: 'APU high oil temperature', lv: F.APU, val: 5, cas: ['APU_FAIL', 'APU_LIMIT_EXCEED'] },
];
// ---------------------------------------------------------------- door proximity sensors (bit per door, shared/Doors.ts order)
const DOORS: [string, string][] = [['PAX', 'Passenger door'], ['SERVICE', 'Service door'], ['BAGGAGE', 'Baggage door'], ['EMERG_L', 'LH emergency exit'],
  ['EMERG_R', 'RH emergency exit'], ['HATCH', 'Cockpit escape hatch']];
DOORS.forEach(([k, l], i) => D.push({ id: 'DOORSENS_' + k, group: 'Doors', label: l + ' sensor', detail: 'One of the two proximity sensors failed.', lv: DOORFAIL.SENS, bit: i, cas: ['DOOR_SWITCH_FAIL'] }));

export const FAILURES: FailDef[] = D;
const BY_ID = new Map(D.map(d => [d.id, d]));
export const failDef = (id: string): FailDef | undefined => BY_ID.get(id);

/** is this failure active, given the L:var value */
export function isActive(d: FailDef, v: number): boolean {
  if (d.bit !== undefined) { return (Math.round(v) & (1 << d.bit)) !== 0; }
  return Math.round(v) === (d.val ?? 1);
}
/** the L:var value that activates (on) / clears (off) it, given the present value */
export function valueFor(d: FailDef, v: number, on: boolean): number {
  if (d.bit !== undefined) { const m = Math.round(v); return on ? m | (1 << d.bit) : m & ~(1 << d.bit); }
  if (on) { return d.val ?? 1; }
  return isActive(d, v) ? 0 : Math.round(v);           // clearing APU_EGT must not clear an active APU_OVSPD on the same L:var
}

// ------------------------------------------------------------------------------------------------ triggers
export type Trig = { k: 'time'; min: number } | { k: 'alt'; ft: number; up: boolean } | { k: 'ias'; kt: number; up: boolean };
export interface Armed { uid: number; id: string; trig: Trig; hidden?: boolean; air?: boolean; t0: number }
export interface FailLog { id: string; t: number; how: string }
export interface FailPlan { n: number; armed: Armed[]; log: FailLog[] }
export interface RandomCfg { count: number; fromMin: number; toMin: number; groups: FailGroup[]; air: boolean }
export type FailCmd = { op: 'arm'; id: string; trig: Trig; air?: boolean } | { op: 'disarm'; uid: number } | { op: 'random'; cfg: RandomCfg } |
  { op: 'disarmAll' } | { op: 'disarmRandom' };
export const FAIL_KEYS = { CMD: 'DO328_FAIL_CMD_', PLAN: 'DO328_FAIL_PLAN' } as const;

export function describe(t: Trig): string {
  if (t.k === 'time') { return `in ${t.min} min`; }
  if (t.k === 'alt') { return `${t.up ? 'climbing' : 'descending'} through ${t.ft.toLocaleString('en-US')} ft`; }
  return `${t.up ? 'accelerating' : 'decelerating'} through ${t.kt} kt`;
}

export interface Env { t: number; alt: number; ias: number; air: boolean }   // t = sim time, seconds
/** the arming scheduler (host side): crossing detection keeps the previous altitude / speed per item */
export class Scheduler {
  public armed: Armed[] = [];
  private prev: Env | null = null;
  private uid = 1;
  constructor(private readonly rnd: () => number = Math.random) { }

  public arm(id: string, trig: Trig, t: number, o: { hidden?: boolean; air?: boolean } = {}): Armed | null {
    if (!failDef(id)) { return null; }
    const a: Armed = { uid: this.uid++, id, trig, t0: t, ...(o.hidden ? { hidden: true } : {}), ...(o.air ? { air: true } : {}) };
    this.armed.push(a); return a;
  }
  public disarm(uid: number): void { this.armed = this.armed.filter(a => a.uid !== uid); }
  /** n distinct failures from the groups (one per L:var), each at a random time in [fromMin, toMin] minutes from now; hidden */
  public random(cfg: RandomCfg, t: number): Armed[] {
    const pool = FAILURES.filter(d => !d.noRandom && cfg.groups.indexOf(d.group) >= 0 && !this.armed.some(a => a.id === d.id));
    const out: Armed[] = []; const usedLv = new Set<string>();
    const lo = Math.max(0, Math.min(cfg.fromMin, cfg.toMin)), hi = Math.max(cfg.fromMin, cfg.toMin);
    while (out.length < cfg.count && pool.length) {
      const d = pool.splice(Math.floor(this.rnd() * pool.length), 1)[0];
      const key = d.lv + (d.bit !== undefined ? '#' + d.bit : '');
      if (usedLv.has(key) || (d.bit === undefined && usedLv.has(d.lv))) { continue; }
      usedLv.add(key); if (d.bit === undefined) { usedLv.add(d.lv); }
      const min = Math.round((lo + this.rnd() * (hi - lo)) * 10) / 10;
      const a = this.arm(d.id, { k: 'time', min }, t, { hidden: true, air: cfg.air || !!d.air }); if (a) { out.push(a); }
    }
    return out;
  }
  /** advance to `e`; returns the items that fired (removed from the armed list) */
  public step(e: Env): Armed[] {
    const p = this.prev; this.prev = e;
    const fired: Armed[] = [];
    this.armed = this.armed.filter(a => {
      let due = false;
      if (a.trig.k === 'time') { due = e.t - a.t0 >= a.trig.min * 60; }
      else if (p) {
        if (a.trig.k === 'alt') { const x = a.trig.ft; due = a.trig.up ? (p.alt < x && e.alt >= x) : (p.alt > x && e.alt <= x); }
        else { const x = a.trig.kt; due = a.trig.up ? (p.ias < x && e.ias >= x) : (p.ias > x && e.ias <= x); }
      }
      if (due && a.air && !e.air) {
        if (a.trig.k === 'time') { return true; }                          // wait for the air
        due = false;
      }
      if (due) { fired.push(a); return false; }
      return true;
    });
    return fired;
  }
  public reset(): void { this.armed = []; }
}
