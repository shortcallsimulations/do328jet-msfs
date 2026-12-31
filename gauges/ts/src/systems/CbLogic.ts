/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET overhead circuit breakers (v3, 2026-10-06).  Reads the 139 CB L:vars (L:DO328_OH_CB_<id>, 1 = pulled, written by the
// overhead click spots) into shared/Cb.ts once per tick.  The logic modules check their own CBs (CB.ok('C14') ...); this class
// switches the sim circuits that no logic module owns (displays, avionics, radios) off while their breaker is pulled.
// Mapping: handout CB labels (sys/cb_labels.json) -> elec_model.py circuits.  Breakers without a modelled consumer only show.
import { CB } from '../shared/Cb';
import { CIRC } from '../shared/ElecTopology';
import { Pacer, setCircuit } from '../shared/SimUtil';

/** CB id -> sim circuits it feeds (circuits switched by no other module) */
const CB_CIRCUITS: Record<string, (keyof typeof CIRC)[]> = {
  A1: ['STBY_ATT'], A11: ['PFD_L'], A12: ['MFD_L'], A13: ['EICAS'], A14: ['AVIONICS_1'], A15: ['ADC_AHRS'], A19: ['STALL_WARN'],
  A27: ['PFD_R'], A28: ['MFD_R'], B1: ['COM_2'], B2: ['ADF_DME'], B20: ['NAV_1'], B22: ['XPNDR'], B23: ['COM_1'], B26: ['AUDIO'],
  B27: ['AVIONICS_2'], C5: ['AUTOPILOT'],
};

export class CbLogic {
  private pace = new Pacer(800);
  private seen = new Set<string>();

  public update(): void {
    const now = Date.now();
    CB.refresh();
    for (const id of Object.keys(CB_CIRCUITS)) {
      const ok = CB.ok(id);
      // only touch a circuit after its breaker has been pulled once, so the sim's own default circuit states are left alone
      if (!ok) { this.seen.add(id); }
      if (!this.seen.has(id)) { continue; }
      for (const c of CB_CIRCUITS[id]) { setCircuit(this.pace, c, ok, now); }
    }
  }
}
