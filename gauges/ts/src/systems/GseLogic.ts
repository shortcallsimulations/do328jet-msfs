/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - ground equipment carts (v1.99G, shared/Gse.ts): a cart left at the aircraft is taken away when the aircraft moves (airborne
// or faster than GSEV.MOVE_KT on the ground), so it is not drawn again at the next stop.  The A/C cart's access door is left as it is,
// and so is the air-start cart's HP door (v1.99GH).
import { GSE, gseBlock } from '../shared/Gse';
import { num, setL } from '../shared/SimUtil';

export class GseLogic {
  public update(): void {
    if (!gseBlock()) { return; }
    if (num(GSE.GPU) > 0.5) { setL(GSE.GPU, 0); }
    if (num(GSE.ACU) > 0.5) { setL(GSE.ACU, 0); }
    if (num(GSE.ASU) > 0.5) { setL(GSE.ASU, 0); }                    // v1.99GH: air-start cart
    if (num(GSE.GSX_GPU) > 0.5) { setL(GSE.GSX_GPU, 0); }            // v1.99GA: GSX's GPU / jetway power too (GSX takes its truck away)
  }
}
