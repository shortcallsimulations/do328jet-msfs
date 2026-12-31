// DO328JET fuel tanks and the pressure refuelling system (v0.51 fuel pass): shared numbers, the EFB fuel settings and the refuel panel
// L:vars - used by the systems host (TankLogic, RefuelLogic, GsxLogic), the EFB (Ground app 'Refuel' page, W&B) and the benches.
// Spec sys/ref/fuel_spec.md (TMJ Fuel / FCOM Fuel pages there); INFERRED values are marked.

// ------------------------------------------------------------------------------------------------ tanks (per wing, F-FU p20)
/** usable US gal per tank; the sim's single wing tank (legacy [FUEL] LEFT / RIGHT MAIN, 599.9 gal) is split into these three */
export const TANK_GAL = { feed: 28.3, outer: 217.9, inner: 353.7 } as const;
export const WING_GAL = TANK_GAL.feed + TANK_GAL.outer + TANK_GAL.inner;     // 599.9
export const AUTO_MAX_GAL = 1174;                                              // automatic pressure refuelling stops at 7,800 lb (F-FU p19)
export const REFUEL_LPM = 500, TOPOFF_LPM = 100;                               // l/min: normal / manual top-off above the auto limit (F-FU p19, p21)
export const DEFUEL_LPM = 300;                                                 // suction defuel rate - INFERRED (NOT IN DOCS)
export const DEFUEL_STOP_LB = 1250;                                            // suction defuel ends ~567 kg per wing (inner <= 80 kg, T-FU p24)
export const XFER_LB_MIN = 60;                                                 // intertank transfer with one ELPMP - INFERRED
export const TRANSFER_LB_H = 4000;                                             // jet transfer pumps' capacity into the feeder - INFERRED
export const L_PER_GAL = 3.785411784, KG_PER_LB = 0.45359237;
export const FEED_LOW_LB = 160, LEVEL_LOW_LB = 530, BALANCE_LB = 260, ASYM_LB = 310;   // CAS thresholds (F-FU p5-7)
/** preselect steps of the REFUEL QTY / INC-DEC toggles: 10 lb per 0.2 s, 100 lb per 0.2 s after 2 s held - INFERRED (NOT IN DOCS) */
export const PRESEL_STEP = 10, PRESEL_FAST = 100, PRESEL_FAST_S = 2;

// ------------------------------------------------------------------------------------------------ EFB settings (DataStorage)
export const FUEL_KEYS = { CFG: 'DO328_FUEL_CFG', WB: 'DO328_WB' } as const;
export interface FuelCfg {
  src: 'simbrief' | 'manual';        // where the refuel preselect comes from: the W&B block fuel (SimBrief OFP) or set by hand
  wbInstant: boolean;                // W&B 'Apply' also puts the fuel in at once (off: fuel only through the refuel panel)
  fast: boolean;                     // refuelling 4x the documented rate (sim convenience)
}
export const defaultFuelCfg = (): FuelCfg => ({ src: 'simbrief', wbInstant: true, fast: false });
export function readFuelCfg(raw: string): FuelCfg {
  const d = defaultFuelCfg(); if (!raw) { return d; }
  try { const j = JSON.parse(raw) as Partial<FuelCfg>; return { ...d, ...j }; } catch (e) { return d; }
}
/** the W&B loadsheet record written by the EFB ({n, load: {fuel, ...}}) -> its counter and block fuel (lb), or null */
export function readWbFuel(raw: string): { n: number; fuel: number } | null {
  const m = /^\{"n":(\d+)/.exec(raw); if (!m) { return null; }
  try { const j = JSON.parse(raw) as { n: number; load?: { fuel?: number } }; return j.load && typeof j.load.fuel === 'number' ? { n: j.n, fuel: j.load.fuel } : null; } catch (e) { return null; }
}

// ------------------------------------------------------------------------------------------------ REFUEL / DEFUEL panel (RH wing leading edge, T-FU p21)
export const RF = {
  MASTER: 'L:DO328_REFUEL_MASTER',     // MASTER toggle 0 / 1 (forced OFF when the access panel L:DO328_DOOR_REFUEL is closed, F-FU p3)
  SW_L: 'L:DO328_REFUEL_SW_L', SW_R: 'L:DO328_REFUEL_SW_R',   // REFUEL (+1) / AUTO (0) / DEFUEL (-1)
  XFER: 'L:DO328_REFUEL_XFER',         // INTERTANK XFER: -1 TO LH, 0 OFF, +1 TO RH
  INC: 'L:DO328_REFUEL_INC',           // panel INC / DEC toggle held: +1 / -1, 0 released
  QTY_SW: 'L:DO328_REFUEL_QTY_SW',     // cockpit REFUEL QTY toggle (pedestal) held: +1 / -1, 0 released
  QTY_STEP: 'L:DO328_REFUEL_QTY_STEP', // v0.52: pending single steps from the pedestal toggle (+1 / -1 per press or wheel notch); host clears
  SET: 'L:DO328_REFUEL_SET',           // EFB: preselect request = value lb + 1 (0 = none); the host takes it and clears it
  SET_SRC: 'L:DO328_REFUEL_SET_SRC',   // EFB: 1 = re-apply the W&B / SimBrief block fuel as the preselect now
  TRUCK: 'L:DO328_REFUEL_TRUCK',       // EFB: fuel truck hose on the coupling (pressure / suction available)
  GSX_TRUCK: 'L:DO328_REFUEL_GSX_TRUCK',   // GsxLogic: the GSX truck is refuelling through our panel
  VALVE_L: 'L:DO328_REFUEL_VALVE_L', VALVE_R: 'L:DO328_REFUEL_VALVE_R',   // refuel valve open (OPEN light) 0 / 1
  HI_L: 'L:DO328_REFUEL_HI_L', HI_R: 'L:DO328_REFUEL_HI_R',               // HI LEVEL light: 0 off, 1 steady (sensor wet), 2 flashing (valve fault)
  POWER: 'L:DO328_REFUEL_POWER',       // panel live: bit 1 LH processor (DC BUS 2), bit 2 RH processor (DC BUS 1 + CB C1), 0 = dark
  STATE: 'L:DO328_REFUEL_STATE',       // 0 panel off, 1 ready, 2 auto refuel, 3 manual refuel, 4 defuel, 5 intertank, 6 preselect reached,
                                       // 7 stopped (valve fault), 8 no truck, 9 nothing to load (tanks hold the preselect / none set),
                                       // 10 stopped: a fuel quantity processor has failed (v0.54, 'HELP')
  FLOW: 'L:DO328_REFUEL_FLOW',         // lb/min going in (+) or out (-)
  UPLIFT: 'L:DO328_REFUEL_UPLIFT',     // lb loaded since MASTER ON (negative = defuelled)
  CONN: 'L:DO328_REFUEL_CONN',         // connect valve open (INTERTANK XFER not OFF)
} as const;
export const REFUEL_DOOR = 'L:DO328_DOOR_REFUEL';
export const REFUEL_STATE_TEXT = ['Panel off', 'Ready', 'Refuelling to the preselect', 'Manual refuelling', 'Defuelling', 'Intertank transfer',
  'Preselect reached', 'Stopped - refuel valve fault (HI LEVEL flashing)', 'Waiting for the fuel truck', 'Nothing to load',
  'Stopped - fuel quantity processor fault (HELP)'];

// ------------------------------------------------------------------------------------------------ v0.54 fuel quantity gauging (FqLogic)
/** EICAS / RMU wing FQ: gauged (white, 10 lb), calculated (amber 'C') or amber dashes (gauging failed before the start, F-FU p7 / p23) */
export function fqDisplay(side: number, n: (k: string) => number, kg = false): { txt: string; amber: boolean } {
  const mode = Math.round(n(side ? 'L:DO328_FUEL_FQ_MODE_R' : 'L:DO328_FUEL_FQ_MODE_L'));
  const lb = n(side ? 'L:DO328_FUEL_FQ_R' : 'L:DO328_FUEL_FQ_L');            // v0.59: shown in the aircraft's units (10 lb / 5 kg steps)
  const v = kg ? Math.round(lb * 0.45359237 / 5) * 5 : Math.round(lb / 10) * 10;
  return mode === 1 ? { txt: '----', amber: true } : mode === 2 ? { txt: 'C' + v, amber: true } : { txt: String(v), amber: false };
}
