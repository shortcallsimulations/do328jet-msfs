// EFB preview only: runs the systems host's GSX logic (GsxLogic: payload / fuel / doors from GSX's L:vars) in the browser harness,
// against the stubbed SimVar / DataStorage and the GSX stand-in (gsx_mock.js).  Loaded with ?gsx=...
// v0.51: the refuelling goes through the aircraft's refuel panel, so TankLogic + RefuelLogic run here too (buses up, on the ground).
import { GsxLogic } from '../../ts/src/systems/GsxLogic';
import { RefuelLogic } from '../../ts/src/systems/RefuelLogic';
import { TankLogic } from '../../ts/src/systems/TankLogic';
import { FqLogic } from '../../ts/src/systems/FqLogic';
const set = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
for (const i of [8, 9, 10]) { set(`ELECTRICAL BUS VOLTAGE:${i}`, 27); }
set('SIM ON GROUND', 1);
const h = new GsxLogic(), tanks = new TankLogic(), refuel = new RefuelLogic(), fq = new FqLogic();   // v0.54: gauging
(window as unknown as { __gsxHost: GsxLogic }).__gsxHost = h;
let last = Date.now();
setInterval(() => {
  const now = Date.now(), dt = Math.min(0.5, (now - last) / 1000); last = now;
  try { h.update(now); tanks.update(dt); fq.update(now, tanks); refuel.update(now, dt, tanks, fq); } catch (e) { console.error(e); }
}, 100);
