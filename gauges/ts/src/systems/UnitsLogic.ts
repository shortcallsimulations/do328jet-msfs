/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET v0.59 - weight units (shared/Units.ts): keeps L:DO328_UNITS_KG equal to the stored EFB setting, so the displays and the
// FUEL placard come up in the operator's units after a restart and follow a change made on either iPad.
import { storeGet } from '../shared/MapBus';
import { num, setL } from '../shared/SimUtil';
import { UNITS_KG, UNITS_STORE } from '../shared/Units';

export class UnitsLogic {
  private t = 0; private t0 = -1;
  public update(): void {
    const now = Date.now();
    if (now - this.t < 1000) { return; }
    this.t = now;
    // v0.60: the EFB writes L:DO328_UNITS_KG directly; the stored option only restores it during the first 5 s after start-up (v0.59
    // forced the L:var to the store every second - if a store write did not take, the option snapped back to LBS)
    if (this.t0 < 0) { this.t0 = now; }
    if (now - this.t0 < 5000 && storeGet(UNITS_STORE) === 'kg' && Math.round(num(UNITS_KG)) !== 1) { setL(UNITS_KG, 1); }
  }
}
