/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - maintenance access panels (v0.56, EFB Ground app > Maintenance).  The iPad writes a command L:var (0 shut / 1 open); the
// systems host (systems/MxLogic.ts) ramps the panel's position L:var 0..100, which drives the model animation (msfs/positions.py) and,
// for the engines, shows the under-cowl hardware (make_cfg.py cowl_components).  Rules (ESTIMATED - normal maintenance practice, not
// from a Dornier document):
//   - everything only on the ground with the aircraft stopped; a panel left open closes by itself on taxi / take-off;
//   - cowls and oil access doors only with that engine shut down (no starter, no combustion, N2 < 5 %); an engine start closes them.
// Geometry: cowl_anim.py (TMJ 71 Fig. 1/2/5 - gull-wing access cowls on two hold-open rods each, oil access door on the LH cowl), bays
// build_bays.py (hydraulic bays A / B, oxygen bottle compartment and service panel in the belly fairing).
const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };

export interface MxDef {
  id: string; label: string; sub: string;
  cmd: string;            // command L:var written by the iPad (0 / 1)
  pos: string;            // position L:var 0..100 (animation driver)
  secs: number;           // full travel time
  eng: 0 | 1 | 2;         // engine it belongs to (0 = airframe)
  group: 'eng' | 'bay';
}
export const MX_LIST: MxDef[] = [
  { id: 'COWL_L', label: 'LH engine cowl', sub: 'Both access doors up on their hold-open rods', cmd: 'L:DO328_MX_COWL_L', pos: 'L:DO328_COWL_POS_L', secs: 12, eng: 1, group: 'eng' },
  { id: 'COWL_R', label: 'RH engine cowl', sub: 'Both access doors up on their hold-open rods', cmd: 'L:DO328_MX_COWL_R', pos: 'L:DO328_COWL_POS_R', secs: 12, eng: 2, group: 'eng' },
  { id: 'OIL_L', label: 'LH oil access door', sub: 'Oil tank filler cap', cmd: 'L:DO328_MX_OIL_L', pos: 'L:DO328_OIL_POS_L', secs: 1.5, eng: 1, group: 'eng' },
  { id: 'OIL_R', label: 'RH oil access door', sub: 'Oil tank filler cap', cmd: 'L:DO328_MX_OIL_R', pos: 'L:DO328_OIL_POS_R', secs: 1.5, eng: 2, group: 'eng' },
  { id: 'HYD_A', label: 'Hydraulic bay A', sub: 'LH belly fairing - reservoir sight glass, AC pump, filters, accumulator gauge', cmd: 'L:DO328_MX_HYD_A', pos: 'L:DO328_DOOR_HYD_A', secs: 2, eng: 0, group: 'bay' },
  { id: 'HYD_B', label: 'Hydraulic bay B', sub: 'RH belly fairing - reservoir sight glass, AC / DC pumps, accumulator and E/P brake gauges', cmd: 'L:DO328_MX_HYD_B', pos: 'L:DO328_DOOR_HYD_B', secs: 2, eng: 0, group: 'bay' },
  { id: 'O2_BOTTLE', label: 'Oxygen bottle compartment', sub: 'RH belly fairing - the two 77 cu ft bottles and their shut-off valves', cmd: 'L:DO328_MX_O2_BOTTLE', pos: 'L:DO328_DOOR_O2_BOTTLE', secs: 2, eng: 0, group: 'bay' },
  { id: 'O2_SERVICE', label: 'Oxygen service panel', sub: 'RH belly fairing - filling valve and the two bottle pressure gauges', cmd: 'L:DO328_MX_O2_SERVICE', pos: 'L:DO328_DOOR_O2_SERVICE', secs: 1.5, eng: 0, group: 'bay' },
];
export const MXV = { ENG_N2_MAX: 5, TAXI_KT: 2 } as const;

/** why a panel may not be open now: '' = allowed */
export type MxBlock = '' | 'air' | 'taxi' | 'eng';
export const MX_BLOCK_TEXT: Record<Exclude<MxBlock, ''>, string> = {
  air: 'Only on the ground', taxi: 'Stop the aircraft first', eng: 'Shut the engine down first',
};
/** short form for the row value */
export const MX_BLOCK_SHORT: Record<Exclude<MxBlock, ''>, string> = { air: 'In flight', taxi: 'Moving', eng: 'Engine running' };
export function engRunning(n: number): boolean {
  if (num(`GENERAL ENG STARTER:${n}`, 'bool') > 0.5 || num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5) { return true; }
  return Math.max(num(`TURB ENG N2:${n}`, 'percent'), num(`TURB ENG CORRECTED N2:${n}`, 'percent')) >= MXV.ENG_N2_MAX;
}
export function mxBlock(d: MxDef): MxBlock {
  if (num('SIM ON GROUND', 'bool') < 0.5) { return 'air'; }
  if (Math.abs(num('GROUND VELOCITY', 'knots')) > MXV.TAXI_KT) { return 'taxi'; }
  if (d.eng && engRunning(d.eng)) { return 'eng'; }
  return '';
}
/** 'Closed' / 'Open' / 'Opening 40 %' / 'Closing 60 %' from the command and the position */
export function mxState(d: MxDef): { text: string; open: boolean; moving: boolean; pct: number } {
  const pct = Math.max(0, Math.min(100, num(d.pos))), cmd = num(d.cmd) > 0.5;
  if (pct <= 0.5 && !cmd) { return { text: 'Closed', open: false, moving: false, pct }; }
  if (pct >= 99.5 && cmd) { return { text: 'Open', open: true, moving: false, pct }; }
  return { text: `${cmd ? 'Opening' : 'Closing'} ${Math.round(pct)} %`, open: pct > 0.5, moving: true, pct };
}
