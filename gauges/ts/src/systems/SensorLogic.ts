/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET slow sensor values for the MFD synoptic pages (v0.19, 2026-10-07).  The pages built in the synoptic pass read several
// continuous quantities that no system model produced yet (they read 0 = red oxygen tapes, 0 C hydraulic fluid, ...).  This module
// gives them plausible, simple physics - all ESTIMATED unless a source is named:
//   (v0.50: OXY QTY 1 / 2 moved to OxyLogic)
//   (v0.53: HYD T A / B moved to HydLogic - pump overheat / relief / dry-running heat; BRK T x4 moved to BrakeLogic)
//   FUEL TANK T     first order toward the outside air temperature (tau 40 min)                       -> FUEL page
//   ENG VIB L / R   base + slope x N1 / 100 in/s while the engine runs, per engine (EngVar.ts: 0.10-0.22 + 0.25-0.45; ENGINE page scale 0 / 1.3 / 2.0)
//   TRANSFER MON    L / R fuel transfer monitoring last passed = the flight's start date (MMDDYY), as drawn on SYS MAINT
import { ENG_SEED, personalities } from '../shared/EngVar';
import { num, setL } from '../shared/SimUtil';

const L = {
  FUEL_T: 'L:DO328_FUEL_TANK_T',
  VIB_L: 'L:DO328_ENG_VIB_L', VIB_R: 'L:DO328_ENG_VIB_R',
  XFER_L: 'L:DO328_MAINT_XFER_MON_L', XFER_R: 'L:DO328_MAINT_XFER_MON_R',
} as const;

export class SensorLogic {
  private last = Date.now();
  private init = false;
  private fuelT = 0;

  public update(): void {
    const now = Date.now(), dt = Math.min(1, (now - this.last) / 1000); this.last = now;
    const oat = num('AMBIENT TEMPERATURE', 'celsius');
    if (!this.init) {
      this.init = true;
      this.fuelT = oat;
      const mm = num('E:ZULU MONTH OF YEAR', 'number'), dd = num('E:ZULU DAY OF MONTH', 'number'), yy = num('E:ZULU YEAR', 'number') % 100;
      const date = mm * 10000 + dd * 100 + yy;
      if (date > 0) { setL(L.XFER_L, date); setL(L.XFER_R, date); }
      // v0.21: per-flight seed of the engine-to-engine variation (shared/EngVar.ts) - kept if the host reloads within the flight
      const sd = num(ENG_SEED); if (!(sd > 0 && sd < 1)) { setL(ENG_SEED, 0.001 + Math.random() * 0.998); }
    }
    // v0.50: oxygen quantity moved to OxyLogic (gas mass, consumption, persistence)
    // fuel tank
    this.fuelT += (oat - this.fuelT) * Math.min(1, dt / 2400);
    setL(L.FUEL_T, Math.round(this.fuelT));
    // engine vibration - v0.21: per-engine base / slope (shared/EngVar.ts personalities, was 0.15 + 0.35 N1 on both)
    const pers = personalities();
    for (const n of [1, 2]) {
      const run = num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5;
      const n1 = num(`TURB ENG N1:${n}`, 'percent'), p = pers[n - 1];
      setL(n === 1 ? L.VIB_L : L.VIB_R, run ? Math.round((p.vib0 + p.vib1 * n1 / 100) * 100) / 100 : 0);
    }
  }
}
