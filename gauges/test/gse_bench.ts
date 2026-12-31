// Offline test of the v1.99G ground equipment carts (shared/Gse.ts + systems/GseLogic.ts): a cart stays while the aircraft is on the
// ground and stopped, is taken away when it moves or is airborne; the A/C cart's GND AIR door is left as it is.
// Run: esbuild --bundle --platform=node test/gse_bench.ts --outfile=test/gse_bench.js && node test/gse_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string) => V[n] || 0, SetSimVarValue: (n: string, u: string, v: number) => { V[n] = v; return Promise.resolve(); } };
import { GSE, gseBlock, acuOn, gpuOn, lpDoorOpen } from '../ts/src/shared/Gse';
import { GseLogic } from '../ts/src/systems/GseLogic';
let fails = 0;
const check = (ok: boolean, m: string): void => { console.log((ok ? 'ok   ' : 'FAIL ') + m); if (!ok) { fails++; } };
const g = new GseLogic();
V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = 0;
check(gseBlock() === '', 'on the ground, stopped: allowed');
V[GSE.GPU] = 1; V[GSE.ACU] = 1; V[GSE.DOOR_LP] = 100; g.update();
check(gpuOn() && acuOn() && lpDoorOpen(), 'stopped: both carts stay');
V['GROUND VELOCITY'] = 1.5; g.update(); check(gpuOn() && acuOn(), 'creeping 1.5 kt (brakes settling / pushback jolt): carts stay');
V['GROUND VELOCITY'] = 3; check(gseBlock() === 'taxi', 'moving 3 kt: blocked (taxi)'); g.update();
check(!gpuOn() && !acuOn(), 'moving: both carts taken away');
check(lpDoorOpen(), 'moving: the GND AIR door is left open (DOORS page warns)');
V['GROUND VELOCITY'] = 0; g.update(); check(!gpuOn() && !acuOn(), 'stopped again: no cart comes back');
V[GSE.GPU] = 1; V['SIM ON GROUND'] = 0; check(gseBlock() === 'air', 'airborne: blocked (air)'); g.update(); check(!gpuOn(), 'airborne: GPU taken away');
V['SIM ON GROUND'] = 1; V['GROUND VELOCITY'] = -4; check(gseBlock() === 'taxi', 'pushback (negative ground velocity): blocked');
V['GROUND VELOCITY'] = 0; V[GSE.GSX_GPU] = 1; g.update(); check(V[GSE.GSX_GPU] === 1, 'v1.99GA: GSX GPU connected and stopped: stays');
V['GROUND VELOCITY'] = 5; g.update(); check(V[GSE.GSX_GPU] === 0, 'v1.99GA: GSX GPU cleared when the aircraft moves');
V['GROUND VELOCITY'] = 0; V[GSE.ASU] = 1; V[GSE.DOOR_EXT] = 100; g.update(); check(V[GSE.ASU] === 1, 'v1.99GH: air-start cart parked and stopped: stays');
V['GROUND VELOCITY'] = 3; g.update(); check(V[GSE.ASU] === 0 && V[GSE.DOOR_EXT] === 100, 'v1.99GH: air-start cart taken away when moving, HP door left open');
console.log(fails ? `${fails} FAIL` : 'ALL PASS');
