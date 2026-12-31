// v1.99GH HP air-start cart (shared/Gse.ts, AirLogic -> BleedLogic ext): HP air only with the HP connection door open AND the cart there;
// the door alone lights EXT (door open, FCOM) but gives no air; the cart goes when the aircraft moves (GseLogic), the door stays.
// Run: esbuild --bundle --platform=node test/asu_bench.ts --outfile=test/asu_bench.js && node test/asu_bench.js  (setup = air_bench.ts)
import { AirLogic } from '../ts/src/systems/AirLogic';
import { AIR } from '../ts/src/shared/LVars';
import { OHX, LTX } from '../ts/src/shared/OhGen';
import { pOf } from '../ts/src/shared/AirModel';
import { GSE, asuOn, extDoorOpen } from '../ts/src/shared/Gse';
import { GseLogic } from '../ts/src/systems/GseLogic';

let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const store: Record<string, string> = {};
(globalThis as any).SetStoredData = (k: string, v: string): void => { store[k] = v; };
(globalThis as any).GetStoredData = (k: string): string | null => (k in store ? store[k] : null);
const GOAL = 'PRESSURIZATION CABIN ALTITUDE GOAL';
let incs = 0;
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:PRESSURIZATION_PRESSURE_ALT_INC') { V[GOAL] = (V[GOAL] || 0) + 3.25; incs++; }
    else if (n === 'K:PRESSURIZATION_PRESSURE_ALT_DEC') { V[GOAL] = (V[GOAL] || 0) - 3.25; incs++; }
    else if (n === 'K:PRESSURIZATION_PRESSURE_DUMP_SWITCH') { V['PRESSURIZATION DUMP SWITCH'] = V['PRESSURIZATION DUMP SWITCH'] ? 0 : 1; }
    else if (n.startsWith('K:')) { V[n] = v; }
    else { V[n] = v; }
    return Promise.resolve();
  },
};
const bus = (i: number, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${i}`] = v; };
const allBuses = (v: number): void => { for (const i of [6, 7, 8, 9, 10]) { bus(i, v); } };
let alt = 500, vs = 0, ias = 0;
const setAlt = (a: number): void => { alt = a; V['AMBIENT PRESSURE'] = pOf(a) / 0.491154; V['AMBIENT TEMPERATURE'] = 15 - 1.98 * a / 1000; V['TOTAL AIR TEMPERATURE'] = V['AMBIENT TEMPERATURE'] + (ias > 150 ? 15 : 0); };
setAlt(500); V[OHX.ELV_SET] = 1; V['SIM ON GROUND'] = 1; V['KOHLSMAN SETTING MB:1'] = 1013.25; V['L:DO328_ADC_VALID_1'] = 1; V['L:DO328_ADC_VALID_2'] = 1;
const air = new AirLogic(); const log: string[] = []; let fails = 0;
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const step = (): void => { T += 100; V['VERTICAL SPEED'] = vs; V['AIRSPEED INDICATED'] = ias; if (vs) { setAlt(alt + vs / 600); } air.update(); };
const run = (s: number, each?: () => void): void => { for (let i = 0; i < s * 10; i++) { step(); if (each) { each(); } } };
const on = (k: keyof typeof OHX, v = 1): void => { V[OHX[k]] = v; };

const gse = new GseLogic();
const lit = (): boolean => V[LTX.BLEED_EXT_EXT] === 1;
const ductR = (): number => V[AIR.DUCT_R] || 0;
allBuses(28); V['ELECTRICAL MAIN BUS VOLTAGE'] = 28; run(3);
check(V[AIR.EXT_AIR] === 0 && !lit(), 'powered, nothing connected: no HP air, EXT dark');
V[GSE.DOOR_EXT] = 100; run(3);
check(extDoorOpen() && !asuOn() && V[AIR.EXT_AIR] === 0, `HP door opened by hand, no cart: no HP air (duct R ${ductR().toFixed(1)} psi)`);
check(lit(), 'HP door open: EXT legend lit (door open, FCOM) even without the cart');
V[GSE.ASU] = 1; run(5);
check(V[AIR.EXT_AIR] === 1, 'cart parked + door open: HP air connected');
check(ductR() > 30, `cart: RH duct pressurised (${ductR().toFixed(1)} psi)`);
V['GROUND VELOCITY'] = 4; gse.update(); run(1);
check(!asuOn() && extDoorOpen(), 'moving: the cart is taken away, the HP door stays open (DOORS page)');
check(V[AIR.EXT_AIR] === 0, 'moving: no HP air without the cart');
V['GROUND VELOCITY'] = 0; gse.update(); run(2); check(!asuOn() && V[AIR.EXT_AIR] === 0, 'stopped again: no cart comes back, no air');
V[GSE.DOOR_EXT] = 0; run(1); check(!lit(), 'door closed: EXT dark');
for (const l of log) { console.log(l); }
console.log(fails ? `${fails} FAIL` : 'ALL PASS');
