/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - doors and hatches monitored by the PSEU (EICAS DOORS page, DOORS red warning, DOOR SWITCH FAIL).  EICAS pass 2026-10-07.
// Positions come from the model's door animations (msfs/positions.py): open % = max(sim exit INTERACTIVE POINT OPEN:i, override
// L:var) - the same expression that drives the animation, so the page shows exactly what the doors do.  Any value > 0.5 % = not locked.
// Sources: FCOM Doors p.4-9 (CAS / DOORS page tables), TMJ Doors Fig. 16-17 (colour DOORS page).
import { DOORFAIL } from './LVars';

export interface DoorDef { id: string; label: string; exit: number; lvar: string; chime: boolean; }
/** order = bit order of the DOORFAIL masks */
export const DOOR_LIST: DoorDef[] = [
  { id: 'PAX', label: 'PAX', exit: 0, lvar: 'L:DO328_DOOR_MAIN', chime: true },             // passenger / crew door (fwd LH)
  { id: 'SERVICE', label: 'SERVICE', exit: 1, lvar: 'L:DO328_DOOR_SERVICE', chime: true },   // galley service door (aft RH)
  { id: 'BAGGAGE', label: 'BAGGAGE', exit: 2, lvar: 'L:DO328_DOOR_BAGGAGE', chime: true },   // baggage door (aft LH)
  { id: 'EMERG_L', label: 'EMERG', exit: 3, lvar: 'L:DO328_EXIT_L', chime: true },           // LH Type III exit (aft)
  { id: 'EMERG_R', label: 'EMERG', exit: 4, lvar: 'L:DO328_EXIT_R', chime: true },           // RH Type III exit (fwd)
  { id: 'HATCH', label: 'HATCH', exit: 5, lvar: 'L:DO328_ROOF_HATCH', chime: true },         // cockpit (crew escape) hatch
  { id: 'GND_AIR', label: 'GND AIR', exit: -1, lvar: 'L:DO328_DOOR_LP_AIR', chime: true },   // LP ground air connector door (belly)
  { id: 'EXT_AIR', label: 'EXT AIR', exit: -1, lvar: 'L:DO328_DOOR_EXT_AIR', chime: false }, // external (HP) bleed air panel, tail cone: no
];                                                                                           // animated door yet -> L:var only

export interface DoorState { open: boolean; pct: number; sens1: boolean; sens2: boolean; }
const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;

export function readDoors(): DoorState[] {
  const m1 = Math.round(num(DOORFAIL.SENS)), m2 = Math.round(num(DOORFAIL.SENS2));
  return DOOR_LIST.map((d, i) => {
    let pct = num(d.lvar);
    if (d.exit >= 0) { pct = Math.max(pct, num(`INTERACTIVE POINT OPEN:${d.exit}`, 'percent')); }
    return { open: pct > 0.5, pct, sens1: (m1 & (1 << i)) !== 0, sens2: (m2 & (1 << i)) !== 0 };
  });
}
