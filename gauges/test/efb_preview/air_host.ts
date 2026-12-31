// EFB preview only (v0.50 / v0.51): runs the systems host's AirLogic, TankLogic and RefuelLogic in the browser harness against the stubbed
// SimVar / DataStorage, so the Ground app's Air & Oxygen and Refuel pages show live values.  Loaded with ?air=1 (on the ground, buses up,
// APU bleed + packs, 1,500 lb of fuel).
import { AirLogic } from '../../ts/src/systems/AirLogic';
import { RefuelLogic } from '../../ts/src/systems/RefuelLogic';
import { TankLogic } from '../../ts/src/systems/TankLogic';
import { FqLogic } from '../../ts/src/systems/FqLogic';
import { MxLogic } from '../../ts/src/systems/MxLogic';                   // v0.56: maintenance panels (Ground > Maintenance)
const set = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const V = new Proxy({} as Record<string, number>, { set: (_t, k, v) => { set(String(k), v as number); return true; } });
for (const i of [6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 27; }
V['SIM ON GROUND'] = 1; V['AMBIENT PRESSURE'] = 29.92; V['AMBIENT TEMPERATURE'] = 22; V['L:DO328_OH_ELV_SET'] = 1;
V['L:DO328_ADC_VALID_1'] = 1; V['L:DO328_ADC_VALID_2'] = 1; V['L:DO328_APU_AVAIL'] = 1;
for (const k of ['BLEED_APU', 'PACK_LH', 'PACK_RH', 'XBLEED', 'FAN_RECIRC', 'FAN_EFIS', 'FAN_AVIONIC']) { V[`L:DO328_OH_${k}`] = 1; }
V['FUEL WEIGHT PER GALLON'] = 6.7; V['FUEL TANK LEFT MAIN QUANTITY'] = 112; V['FUEL TANK RIGHT MAIN QUANTITY'] = 112;
const air = new AirLogic(), tanks = new TankLogic(), refuel = new RefuelLogic(), fq = new FqLogic();   // v0.54: gauging (panel displays)
const mx = new MxLogic(); (window as unknown as { __mx: MxLogic }).__mx = mx;
(window as unknown as { __air: AirLogic; __refuel: RefuelLogic; __tanks: TankLogic }).__air = air;
(window as unknown as { __refuel: RefuelLogic }).__refuel = refuel; (window as unknown as { __tanks: TankLogic }).__tanks = tanks;
let last = Date.now();
setInterval(() => {
  const now = Date.now(), dt = Math.min(0.5, (now - last) / 1000); last = now;
  try { air.update(); tanks.update(dt); fq.update(now, tanks); refuel.update(now, dt, tanks, fq); mx.update(now); } catch (e) { console.error(e); }
}, 100);
