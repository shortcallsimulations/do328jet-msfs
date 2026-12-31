// Offline test of the v0.42a cabin (CabinLogic + LightLogic): attendant panel 19VE strips / DIM / boarding + time relay 3LJ, PSU channels
// (reading lights, calls, signs), lavatory lock, stair lights, FA panel lamps + LAMP TEST, emergency lights with the FA EMG switch, chime count.
// Run: esbuild --bundle --platform=node test/cabin_bench.ts --outfile=test/cabin_bench.js && node test/cabin_bench.js
import { LightLogic } from '../ts/src/systems/LightLogic';
import { CabinLogic } from '../ts/src/systems/CabinLogic';
import { BUS } from '../ts/src/shared/ElecTopology';
import { CAB, LTS, MISC } from '../ts/src/shared/LVars';
import { OH_DEFAULTS, OHX } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:TOGGLE_CABIN_LIGHTS') { V['LIGHT CABIN'] = V['LIGHT CABIN'] ? 0 : 1; }
    else if (n.startsWith('K:LIGHT_POTENTIOMETER_')) { V['POT' + n.split('_')[2]] = v; }
    else if (!n.startsWith('K:')) { V[n] = v; }
    return Promise.resolve();
  },
};
for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; }
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const L = new LightLogic(), C = new CabinLogic();
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; L.update(); C.update(); } };
const bus = (b: keyof typeof BUS, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = v; };
const fa = (id: string, l: number): void => { V[CAB.FA(id)] = l; };
const lamps = (): string => ['ON', 'NOTARM', 'CALL_L', 'CALL_R', 'TOILET', 'CAPT', 'WATER', 'WASTE'].map(k => V[CAB.FA_LT(k)] ? 1 : 0).join('');
run(2);
check(!V[CAB.CAB_LH] && !V[CAB.CAB_CENT] && !V[CAB.PSU_PWR_L] && !V['LIGHT CABIN'] && lamps() === '00000000', 'cold & dark: strips, PSU channels, FA lamps off');
for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { bus(b, 28); }
run(1.5);
check(!V[CAB.CAB_LH] && !V[CAB.CAB_CENT], 'power on: tubes pre-heating (dark for ~2.4 s)');
run(2);
check(V[CAB.CAB_LH] === 1 && V[CAB.CAB_RH] === 1 && V[CAB.CAB_CENT] === 1 && V['POT28'] === 100 && V['LIGHT CABIN'] === 1,
  'default LH/RH + CENT ON, DIM 100 % -> strips 1.0, pot 28 = 100, sim cabin light on');
check(V[CAB.PSU_PWR_L] === 1 && V[CAB.PSU_PWR_R] === 1 && lamps() === '01000000', 'READING LH / RH ON by default -> PSU channels powered; NOT ARM lit (cockpit EMG OFF)');
fa('CAB_DIM', 1); run(1);
check(V[CAB.CAB_LH] === 0.5 && V[CAB.CAB_CENT] === 0.5, 'CAB DIM 50 %');
fa('CAB_DIM', 2); run(1);
check(V[CAB.CAB_RH] === 0.1, 'CAB DIM 10 %');
fa('CAB_DIM', 0); fa('CAB_LHRH', 1); run(1);
check(!V[CAB.CAB_LH] && !V[CAB.CAB_RH] && V[CAB.CAB_CENT] === 1, 'CABIN LH/RH OFF: sidewall strips off, CENT stays');
fa('CAB_LHRH', 0); bus('NON_ESS_2', 0); run(4);
check(V[CAB.CAB_LH] === 1 && !V[CAB.CAB_RH] && !V[CAB.PSU_PWR_R], 'NON-ESS 2 lost: RH strip + RH PSU channel dark, LH lit');
bus('NON_ESS_2', 28); run(4);
fa('BOARDING', 2); run(1);
check(V[CAB.DOME_A] === 1 && V[CAB.DOME_B] === 1 && V[CAB.LAV] === 1, 'BOARDING ON: all five domes + toilet light 13LJ');
fa('BOARDING', 1); run(1);
check(!V[CAB.DOME_A] && V[CAB.DOME_B] === 1 && V[LTS.CKP_TIMER] > 170, 'BOARDING TIMER: domes 4 / 6 / 8LJ, relay 3LJ running');
run(181);
check(!V[CAB.DOME_B] && V[LTS.CKP_TIMER] === 0, 'TIMER: off after 3 min');
fa('BOARDING', 0); V[OHX.LT_CKP] = 0; run(1);
check(V[CAB.DOME_B] === 1 && !V[CAB.DOME_A], 'cockpit CKP TIMER starts the same relay (cabin domes 4 / 6 / 8LJ)');
V[OHX.LT_CKP] = 1; run(1);
check(!V[CAB.DOME_B], 'CKP OFF: relay released');
V[CAB.RDG('L01')] = 1; V[CAB.RDG('R03W')] = 1; run(1);
check(V[CAB.RDG('L01')] === 1 && V[CAB.RDG('R03W')] === 1, 'reading lights on at the PSU');
fa('READ_LH', 1); run(1);
check(!V[CAB.RDG('L01')] && V[CAB.RDG('R03W')] === 1 && !V[CAB.PSU_PWR_L], 'READING LH OFF clears the LH reading lights');
fa('READ_LH', 0); fa('READ_TEST', 1); run(1);
check(V[CAB.RDG_TEST_L] === 1 && V[CAB.RDG_TEST_R] === 1, 'READING TEST: all reading lights');
fa('READ_TEST', 0);
const c0 = V[CAB.CHIME] || 0;
V[CAB.CALL('R03')] = 1; run(1);
check(lamps() === '01010000' && V[CAB.CHIME] === c0 + 1, 'call at row R03 -> CALL R H lamp + one chime');
V[CAB.LAV_CALL] = 1; V[CAB.CALL('L05')] = 1; run(1);
check(lamps() === '01111000', 'lavatory + L05 calls -> CALL L H, TOILET');
V[CAB.CALL('R03')] = 0; V[CAB.CALL('L05')] = 0; V[CAB.LAV_CALL] = 0; V[MISC.CALL] = 2; run(1);
check(lamps() === '01000100', 'cockpit CABIN CALL -> CAPT lamp');
V[MISC.CALL] = 0; V[CAB.FA_LAMPTEST] = 1; run(0.5);
check(lamps() === '11111111', 'LAMP TEST: every FA panel lamp');
V[CAB.FA_LAMPTEST] = 0;
V[CAB.LAV_LOCK] = 1; run(1);
check(V[CAB.OCC] === 1 && V[CAB.LAV_MIRROR] === 1, 'lavatory locked: OCCUPIED + light above the basin (17LJ)');
V[CAB.LAV_DOOR] = 100; run(1);
check(!V[CAB.LAV_LOCK] && !V[CAB.OCC], 'door open: lock released');
V[CAB.LAV_DOOR] = 0;
V[OHX.SIGN_SEATBELT] = 2; const c1 = V[CAB.CHIME]; run(1);
check(V[CAB.FSB_L] === 1 && V[CAB.FSB_R] === 1 && V[CAB.RTS] === 1 && V[CAB.CHIME] === c1 + 1, 'SEAT BELT ON: PSU symbols, RETURN TO SEAT, chime');
fa('EMG', 1); run(1);
check(V[LTS.EMG] === 1 && V[CAB.DOME_A] === 0.35 && V[CAB.FA_LT('ON')] === 1, 'FA EMG ON: emergency lights (dome emergency lamps), ON lamp');
fa('EMG', 0); run(1); V[LTS.EMG_T] = 0;
check(!V[LTS.EMG], 'FA EMG back to ARM, cockpit OFF: lights off');
V[OHX.EMG_LIGHTS] = 1; run(1);
check(!V[LTS.EMG] && !V[CAB.FA_LT('NOTARM')], 'cockpit ARM + FA ARM: armed (NOT ARM out)');
bus('NON_ESS_2', 0); run(1);
check(V[LTS.EMG] === 1, 'both ARM + NON-ESS 2 lost: emergency lights on automatically');
bus('NON_ESS_2', 28); run(1);
V[CAB.FA('STAIR')] = 0; V['L:DO328_DOOR_MAIN'] = 100; run(1);
check(V[CAB.STAIR] === 1, 'STAIR AUTO + passenger door open: stair lights');
V['L:DO328_DOOR_MAIN'] = 0; run(1);
check(!V[CAB.STAIR], 'STAIR AUTO, door closed: off');
// ---- v1.17 cabin layouts (L:DO328_CABIN_LAYOUT 0 = 31, 1 = 30, 2 = 32): restored from DataStorage, hidden units' calls / lights cleared
{ for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { bus(b, 28); }
  fa('READ_LH', 0); fa('READ_RH', 0); fa('READ_TEST', 0); V[MISC.CALL] = 0; run(1);
  const C2 = new CabinLogic(); (globalThis as any).GetStoredData = (k: string): string => (k === CAB.LAYOUT_KEY ? '1' : '');
  V[CAB.LAYOUT] = 0; C2.update();
  check(V[CAB.LAYOUT] === 1, 'layout restored from DataStorage at start (30 seats)');
  V[CAB.CALL('L02B')] = 1; V[CAB.RDG('L03B')] = 1; run(0.5); C2.update();
  check(V[CAB.FA_LT('CALL_L')] === 1, '30 seats: a call on unit L02B lights CALL L H');
  V[CAB.LAYOUT] = 2; C2.update(); C.update();
  check(!V[CAB.CALL('L02B')] && !V[CAB.RDG('L03B')], 'switch to 32 seats: the 30-layout units\' call / reading light cleared');
  V[CAB.CALL('L11D')] = 1; V[CAB.RDG('L11W')] = 1; C2.update();
  check(V[CAB.FA_LT('CALL_L')] === 1 && V[CAB.RDG('L11W')] === 1, '32 seats: the aft double\'s call (L11D) counts, its window light stays on');
  V[CAB.CALL('L11D')] = 0; V[CAB.CALL('L05')] = 1; V[CAB.LAYOUT] = 1; C2.update();
  check(!V[CAB.CALL('L05')] && !V[CAB.RDG('L11W')], 'switch to 30 seats: L05 call (hidden in 30) and the double\'s light cleared');
  delete (globalThis as any).GetStoredData; }
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
