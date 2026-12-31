// DO328JET v0.59 - aircraft weight units (the author 2026-10-11: 'We need an efb option to change the units in the plane from LBS to KG for
// the European operators.  I'd like the FUEL IN LBS placard to be dynamic with that too').
// One setting for the whole aircraft, as an operator option: EICAS FF / FQ, the MFD ENGINE and FUEL pages, the RMU engine pages, the
// FMS PERFORMANCE INIT page, the EFB (W&B, Perf, Ground / Refuel) and the FUEL INDICATION placard (model nodes CKPT_FuelUnits_LBS / _KG).
//   stored    DataStorage 'DO328_EFB_UNITS' = 'lb' | 'kg' (the EFB's existing W&B units setting - now the aircraft's), survives restarts
//   live      L:DO328_UNITS_KG = 1 while kilograms: written by the EFB when it changes, and every second by the systems host (UnitsLogic)
//             from the stored value, so the gauges and the model placard follow even with the EFB closed
// Internally everything stays in pounds (sim variables, L:vars, FMS data); only what is shown or typed in is converted.
import { LB_KG } from './Wb';

export const UNITS_KG = 'L:DO328_UNITS_KG';
export const UNITS_STORE = 'DO328_EFB_UNITS';
export { LB_KG };

/** true while the aircraft is set to kilograms (n = SimVar reader) */
export function isKg(n: (k: string) => number): boolean { return n(UNITS_KG) > 0.5; }
/** pounds -> display units */
export function fromLb(lb: number, kg: boolean): number { return kg ? lb * LB_KG : lb; }
/** display units -> pounds */
export function toLb(v: number, kg: boolean): number { return kg ? v / LB_KG : v; }
/** pounds -> display units, rounded to `step` display units */
export function wRound(lb: number, kg: boolean, step = 10): number { return Math.round(fromLb(lb, kg) / step) * step; }
/** unit labels as the displays print them */
export function wUnit(kg: boolean): string { return kg ? 'KG' : 'LBS'; }
export function ffUnit(kg: boolean): string { return kg ? 'KG/HR' : 'LBS/HR'; }
