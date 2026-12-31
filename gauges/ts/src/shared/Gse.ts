/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - ground equipment carts (v1.99G, the author 2026-11-20 / 21: a generic GPU and a conditioned-air cart, shown / hidden from the EFB).
// The carts are exterior model parts (tools\gse\gse_build.py, nodes gse_gpu_* / gse_acu_*), drawn while their L:var is set and the aircraft
// is on the ground and stopped (Exterior.xml).  The EFB Ground map sets them; the systems host (systems/GseLogic.ts) takes them away as soon
// as the aircraft moves, so a cart never reappears at the next stop.
//   GPU      model + cable into the external power receptacle (the receptacle door opens with it, Exterior.xml).  v1.99G2 (the author
//            2026-11-21: "it should show avail for ours"): it is a 28 V DC source of its own in the electrical network (systems.cfg
//            GPU_DC -> L_GPU -> EXT_BUS -> EPR), so EXT DC AVAIL / ON work with it whether or not the sim offers external power at this
//            spot; without it the sim's / GSX's external power works as before (EXT_DC -> L_EXT_IN -> EXT_BUS).  v1.99GA: its 115 V AC
//            output too (GPU_AC -> L_GPU_AC -> EXT_AC_BUS -> AC EPR 2XD; EXT AC switches in only with EXT DC on, TMJ 11.2).
//   GSX GPU  v1.99GA: GSX's own GPU (or jetway power) reports through our gsx_handler.py (operateGpu / setExtPowerAvail ->
//            L:DO328_GSX_GPU): GSX's truck is the model, our GPU source the power - EXT AVAIL works with it the same way.
//   A/C cart goes with the GND AIR connection: connecting opens the LP ground-air access door (L:DO328_DOOR_LP_AIR, DOORS page) and brings
//            the cart; the conditioned air flows only while the cart is there (AirLogic -> EcsLogic lpCart).  If the aircraft moves with it
//            connected, the cart is gone but the access door stays open (GND AIR on the DOORS page) until it is disconnected.
//   air-start cart  v1.99GH (the author 2026-11-21: "Sure" to the HP air-start cart): goes with the HP ground connection the same way -
//            connecting opens the HP ground-connection door under the tail cone (L:DO328_DOOR_EXT_AIR = EXT on the ECS panel, the door
//            model hangs open) and brings the cart behind the tail; HP air flows only while the cart is there (AirLogic -> BleedLogic
//            ext).  The door alone (walkaround click) shows EXT but gives no air.
import { EXT, LINE } from './ElecTopology';
const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };

export const GSE = { GPU: 'L:DO328_GSE_GPU', ACU: 'L:DO328_GSE_ACU', DOOR_LP: 'L:DO328_DOOR_LP_AIR', GSX_GPU: 'L:DO328_GSX_GPU',
  ASU: 'L:DO328_GSE_ASU', DOOR_EXT: 'L:DO328_DOOR_EXT_AIR' } as const;                    // v1.99GH: air-start cart + HP connection door
export const GSEV = { MOVE_KT: 2 } as const;                  // = MXV.TAXI_KT (maintenance panels) and the Exterior.xml visibility
export type GseBlock = '' | 'air' | 'taxi';
export const GSE_BLOCK_TEXT: Record<Exclude<GseBlock, ''>, string> = { air: 'On the ground only', taxi: 'Stop the aircraft first' };
/** why a cart may not be there now: '' = allowed */
export function gseBlock(): GseBlock {
  if (num('SIM ON GROUND', 'bool') < 0.5) { return 'air'; }
  if (Math.abs(num('GROUND VELOCITY', 'knots')) > GSEV.MOVE_KT) { return 'taxi'; }
  return '';
}
export const gpuOn = (): boolean => num(GSE.GPU) > 0.5;
/** v1.99GA: GSX's GPU / jetway power connected (set by our gsx_handler.py) */
export const gsxGpuOn = (): boolean => num(GSE.GSX_GPU) > 0.5;
/** our GPU source is powered: our GPU parked or GSX's GPU connected, on the ground (ElecLogic uses the same rule) */
export const gpuSource = (): boolean => (gpuOn() || gsxGpuOn()) && num('SIM ON GROUND', 'bool') > 0.5;
export const acuOn = (): boolean => num(GSE.ACU) > 0.5;
export const lpDoorOpen = (): boolean => num(GSE.DOOR_LP) > 50;
/** v1.99GH: the air-start cart parked behind the tail / the HP ground-connection door open (EXT) */
export const asuOn = (): boolean => num(GSE.ASU) > 0.5;
export const extDoorOpen = (): boolean => num(GSE.DOOR_EXT) > 50;
/** v1.99G2: DC external power at the receptacle - the sim's / GSX's source, or our GPU parked (ElecLogic uses the same rule) */
export const extDcAvail = (): boolean => num(`EXTERNAL POWER AVAILABLE:${EXT.EXT_DC}`, 'bool') > 0.5 || gpuSource();
/** external power relay 5PD closed = the aircraft runs on external DC (either source) */
export const extDcInUse = (): boolean => num(`LINE CONNECTION ON:${LINE.L_EPR}`, 'bool') > 0.5;
/** v1.99GA: AC external power at plug 1XD (the sim's AC source or our GPU) and the AC EPR 2XD */
export const extAcAvail = (): boolean => num(`EXTERNAL POWER AVAILABLE:${EXT.EXT_AC}`, 'bool') > 0.5 || gpuSource();
export const extAcInUse = (): boolean => num(`LINE CONNECTION ON:${LINE.L_EXT_AC}`, 'bool') > 0.5;
