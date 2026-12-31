// Offline test of the v0.43 cockpit lighting (LightLogic): integral-lighting circuit levels, floodlight / pedestal / reading / console /
// dome potentiometers and their indexed panel-light circuits, lit lens levels.
// Run: esbuild --bundle --platform=node test/ltg_bench.ts --outfile=test/ltg_bench.js && node test/ltg_bench.js
import { LightLogic } from '../ts/src/systems/LightLogic';
import { BUS, CIRC } from '../ts/src/shared/ElecTopology';
import { CAB, LTS } from '../ts/src/shared/LVars';
import { OH_DEFAULTS, OHX } from '../ts/src/shared/OhGen';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELECTRICAL_CIRCUIT_TOGGLE') { const k = `CIRCUIT SWITCH ON:${v}`; V[k] = V[k] ? 0 : 1; }
    else if (n === 'K:TOGGLE_CABIN_LIGHTS') { V['LIGHT CABIN'] = V['LIGHT CABIN'] ? 0 : 1; }
    else if (n.startsWith('K:LIGHT_POTENTIOMETER_')) { V['POT' + n.split('_')[2]] = v; }
    else if (!n.startsWith('K:')) { V[n] = v; }
    return Promise.resolve();
  },
};
for (const k of Object.keys(OH_DEFAULTS)) { V[k] = OH_DEFAULTS[k]; }
const STORE: Record<string, string> = {};
(globalThis as any).GetStoredData = (k: string): string => STORE[k] || '';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const near = (a: number, b: number): boolean => Math.abs(a - b) < 0.005;
const L = new LightLogic();
const run = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; L.update(); } };
const bus = (b: keyof typeof BUS, v: number): void => { V[`ELECTRICAL BUS VOLTAGE:${BUS[b]}`] = v; };
const circ = (n: keyof typeof CIRC): boolean => !!V[`CIRCUIT SWITCH ON:${CIRC[n]}`];
V[LTS.AIM_OLD] = 1;   // v1.92L: the checks below run on the old (v1.88L) potentiometers; the flipped set is checked at the end
run(2);
check(!V[LTS.ILT_OVERH] && !V[LTS.ILT_INSTR] && !V[LTS.ILT_STBY] && !V.POT5, 'cold & dark: no integral lighting, floods off');
for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { bus(b, 28); }
run(2);
check(near(V[LTS.ILT_OVERH], Math.pow(0.6, 1.5)) && near(V[LTS.ILT_PED], Math.pow(0.6, 1.5)) && near(V[LTS.ILT_STBY], Math.pow(0.8, 1.5)),
  'powered: integral lighting at the default knobs (OVERH / INSTR 60 %, STBY 80 %, law ^1.5)');
check(!V.POT5 && !circ('LT_CKP_FLOOD') && !V[LTS.FLOOD], 'FLOOD knob at 0: floodlight off, circuit open');
V[OHX.DIM_FLOOD] = 100; run(2);
check(V.POT12 === 5 && !V.POT5 && !V.POT13 && !V.POT14 && circ('LT_CKP_FLOOD') && V[LTS.FLOOD] === 1,
  'v1.88L FLOOD 100 %, variant 0 (GlareshieldShort): potentiometer 12 = 5 (full knob 0.05), the other variants 0, circuit on, lenses lit');
V[LTS.FLOOD_VAR] = 1; run(2);
check(V.POT5 === 2 && !V.POT12, 'v1.88L variant 1 (the old Glareshield lamps): potentiometer 5 = 2, variant 0 off');
V[LTS.FLOOD_MAX] = 0.5; run(2);
check(V.POT5 === 50, 'v1.88L L:DO328_LT_FLOOD_MAX 0.5 overrides the full-knob level');
V[LTS.FLOOD_VAR] = 2; V[LTS.FLOOD_MAX] = 0; run(2);
check(V.POT13 === 30 && !V.POT5, 'v1.88L variant 2 (Gauge): potentiometer 13 = 30');
V[LTS.FLOOD_VAR] = 9; run(2);
check(V.POT14 === 10 && !V.POT13, 'v1.88L variant out of range -> clamped to 3 (CockpitSpotWideShort, pot 14 = 10)');
V[LTS.FLOOD_VAR] = 0; V[OHX.DIM_FLOOD] = 50; run(2);
check(V.POT12 === Math.round(Math.pow(0.5, 1.5) * 0.05 * 1000) / 10, 'v1.88L knob 50 %: potentiometer 12 = ' + V.POT12 + ' (0.1 % steps)');
V[OHX.DIM_FLOOD] = 100; run(2);
V[OHX.DIM_INSTR_1] = 100; V[OHX.DIM_INSTR_2] = 0; run(1);
check(V[LTS.ILT_INSTR] === 1 && V[LTS.ILT_PED] === 0, 'INSTRUMENTS upper 100 / lower 0: panel + glareshield full, pedestal dark');
V[LTS.RDL_KNOB_L] = 50; run(2);
check(V.POT7 === 35.4 && !V.POT8 && circ('LT_CKP_READ'), 'reading light LH ring at 50 %: potentiometer 7 = 35.4 (0.1 % steps), circuit on, RH off');
V[LTS.CONS_KNOB_R] = 100; run(2);
check(V.POT10 === 100 && circ('LT_CKP_CONS'), 'console light RH 100 %');
bus('NON_ESS_2', 0); run(2);
check(!V.POT10 && !V[LTS.CONS_R], 'NON-ESS 2 lost: console lights out');
bus('NON_ESS_2', 28);
V[OHX.PED_FLOOD_DIM] = 80; run(2);
check(V.POT6 === Math.round(Math.pow(0.8, 1.5) * 1000) / 10 && circ('LT_CKP_PED'), 'PEDESTAL FLOOD 80 %: potentiometer 6');
V['L:DO328_LT_POT_SCALE_6'] = 0.5; run(2);
check(V.POT6 === Math.round(Math.pow(0.8, 1.5) * 500) / 10, 'v1.88L L:DO328_LT_POT_SCALE_6 0.5 halves potentiometer 6');
V['L:DO328_LT_POT_SCALE_6'] = 0; run(2);
V[OHX.LT_CKP] = 2; run(2);
check(V.POT11 === 100 && V[LTS.DOME_CKP] === 1 && circ('LT_CKP_DOME'), 'CKP ON: dome light 12LJ');
V[OHX.LT_CKP] = 1; run(2);
check(!V.POT11, 'CKP OFF: dome off');
V[LTS.CKP_TIMER] = 120; run(1);
check(V.POT11 === 100, 'time relay 3LJ running (BOARDING / CKP TIMER): dome on');
V[LTS.CKP_TIMER] = 0;
bus('DC_BUS_1', 0); run(2);
check(!V[LTS.ILT_OVERH] && !V.POT5 && !V.POT12 && near(V[LTS.ILT_STBY], Math.pow(0.8, 1.5)), 'DC BUS 1 lost: dimmer 2LF dark, standby lights on the emergency supply');
// ---- v0.91n night: the simulator's minimal cockpit fill (potentiometer 30) and the forward cabin lights (potentiometer 29)
check(V[LTS.AMB_FILL] === 0 && V.POT30 === 0, 'night fill: nothing stored -> Off (v1.31 default, AMB_DEFAULT 0) on potentiometer 30');
V[LTS.AMB_FILL] = 0; run(2);
check(V.POT30 === 0, 'EFB Off: potentiometer 30 = 0');
V[LTS.AMB_FILL] = 100; run(2);
check(V.POT30 === 100, 'EFB Sim: potentiometer 30 = 100 (the old always-full fill)');
const fresh = (): void => { const L2 = new LightLogic(); for (let i = 0; i < 20; i++) { T += 100; L2.update(); } };
STORE[LTS.AMB_FILL_KEY] = '50'; V[LTS.AMB_FILL] = 0; fresh();
check(V[LTS.AMB_FILL] === 50 && V.POT30 === 50, 'stored Medium (50) restored on the next flight');
STORE[LTS.AMB_FILL_KEY] = '0'; V[LTS.AMB_FILL] = 0; fresh();
check(V[LTS.AMB_FILL] === 0 && V.POT30 === 0, 'stored Off stays Off (0 is a choice, not "unset")');
for (const b of Object.keys(BUS) as (keyof typeof BUS)[]) { bus(b, 28); }
V[CAB.CAB_CENT] = 1; V[CAB.CAB_LH] = 1; V[CAB.CAB_RH] = 1; V[CAB.FCD_POS] = 0; run(2);
check(V.POT28 === 100 && V.POT29 === 40, 'cabin lights full, cockpit door closed: aft lights 100, forward pair 40 (potentiometer 29)');
V[CAB.FCD_POS] = 100; run(2);
check(V.POT28 === 100 && V.POT29 === 75, 'cockpit door open: forward pair 75');
V[CAB.FCD_POS] = 50; V[CAB.CAB_CENT] = 0; V[CAB.CAB_LH] = 0.5; V[CAB.CAB_RH] = 0.5; run(2);
check(V.POT28 === 27.5 && V.POT29 === Math.round(27.5 * 0.575 * 10) / 10, 'cabin dimmed (27.5 %), door half open: forward pair scaled 0.575');
V[CAB.CAB_LH] = 0; V[CAB.CAB_RH] = 0; run(2);
check(!V.POT28 && !V.POT29 && !circ('LT_CABIN_1'), 'cabin lights off: both potentiometers 0, circuit open');
// ---------------------------------------------------------------- v1.92L: flipped aims (default) + circuit 41 LT_PANEL
V[LTS.AIM_OLD] = 0; V[LTS.FLOOD_VAR] = 0; V[LTS.FLOOD_MAX] = 0; V[LTS.POT_SCALE + '6'] = 0;
V[OHX.DIM_FLOOD] = 100; V[OHX.PED_FLOOD_DIM] = 100; V[LTS.RDL_KNOB_L] = 100; V[LTS.RDL_KNOB_R] = 100; V[LTS.CONS_KNOB_L] = 100; V[LTS.CONS_KNOB_R] = 100;
V[OHX.LT_CKP] = 2; run(3);
check(V.POT12 === 5 && !V.POT15 && V.POT19 === 100 && !V.POT6 && V.POT20 === 100 && V.POT21 === 100 && !V.POT7 && !V.POT8 &&
  V.POT22 === 100 && V.POT23 === 100 && !V.POT9 && !V.POT10 && V.POT24 === 100 && !V.POT11,
  'v1.92f default: flood (variant 0) on its ORIGINAL pot 12 (flipped 15 at 0); pedestal 19, reading 20 / 21, console 22 / 23, dome 24 flipped; their old pots 0');
check(circ('LT_PANEL'), 'v1.92L circuit 41 LT_PANEL on while cockpit lights are on');
V[LTS.FLOOD_VAR] = 2; run(2);
check(V.POT13 === 30 && !V.POT17 && !V.POT12, 'v1.92f flood variant 2 (Gauge) on its original pot 13');
V[LTS.FLOOD_AIM_FLIP] = 1; run(2);
check(V.POT17 === 30 && !V.POT13 && V.POT19 === 100 && !V.POT6, 'v1.92f L:DO328_LT_FLOOD_AIM_FLIP 1: flood variant 2 on its flipped pot 17, pedestal unchanged (19)');
V[LTS.FLOOD_AIM_FLIP] = 0; run(2);
V[LTS.AIM_OLD] = 1; run(2);
check(V.POT13 === 30 && !V.POT17 && V.POT6 === 100 && !V.POT19 && V.POT11 === 100 && !V.POT24, 'v1.92L L:DO328_LT_AIM_OLD 1: back on the old pots, the flipped ones 0');
V[LTS.AIM_OLD] = 0; V[LTS.FLOOD_VAR] = 0;
V[OHX.DIM_FLOOD] = 0; V[OHX.PED_FLOOD_DIM] = 0; V[LTS.RDL_KNOB_L] = 0; V[LTS.RDL_KNOB_R] = 0; V[LTS.CONS_KNOB_L] = 0; V[LTS.CONS_KNOB_R] = 0;
V[OHX.LT_CKP] = 0; V[LTS.CKP_TIMER] = 0; run(3);
check(!circ('LT_PANEL') && !V.POT15 && !V.POT19 && !V.POT24, 'v1.92L all cockpit lights off: LT_PANEL open, pots 0');
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
