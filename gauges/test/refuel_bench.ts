// Offline test of the v0.51 fuel pass: TankLogic (feeder / outer / inner split, transfer) and RefuelLogic (preselect sources, REFUEL /
// DEFUEL panel, automatic / manual refuel, valve test, defuel, intertank transfer).  Mock SimVar / DataStorage + clock.
// Run: esbuild --bundle --platform=node test/refuel_bench.ts --outfile=test/refuel_bench.js && node test/refuel_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {}; const DS: Record<string, string> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string): number => V[n] || 0,
  SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => { V[n] = v; return Promise.resolve(); },
};
(globalThis as any).GetStoredData = (k: string): string => DS[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string): void => { DS[k] = v; };
import { RF, TANK_GAL, readFuelCfg } from '../ts/src/shared/Fuel';
import { FAIL, FUEL } from '../ts/src/shared/LVars';
import { RefuelLogic } from '../ts/src/systems/RefuelLogic';
import { TankLogic } from '../ts/src/systems/TankLogic';
import { CBS } from '../ts/src/shared/OhGen';
import { CB } from '../ts/src/shared/Cb';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const tanks = new TankLogic(), rf = new RefuelLogic(); let now = 1e6;
const tick = (n = 1): void => { for (let i = 0; i < n; i++) { now += 100; tanks.update(0.1); rf.update(now, 0.1, tanks); } };
const sec = (s: number): void => tick(Math.round(s * 10));
const G = 6.7, L = 'FUEL TANK LEFT MAIN QUANTITY', R = 'FUEL TANK RIGHT MAIN QUANTITY';
const lb = (k: string): number => V[k] * G;
const wing = (s: 'L' | 'R'): number => tanks.total(s);
for (const b of [6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${b}`] = 27; }
V['SIM ON GROUND'] = 1; V['FUEL WEIGHT PER GALLON'] = G;

// ---------------------------------------------------------------- tank split
V[L] = 300; V[R] = 100; tick(2);
const c = tanks.cap(), wl = tanks.w.L, wr = tanks.w.R;
check(Math.abs(wl.feed - c.feed) < 0.1 && Math.abs(wl.outer - c.outer) < 0.1 && Math.abs(wl.inner - (300 * G - c.feed - c.outer)) < 0.2, `300 gal: feeder + outer full, inner ${wl.inner.toFixed(0)} lb`);
check(Math.abs(wr.feed - c.feed) < 0.1 && Math.abs(wr.outer - (100 - TANK_GAL.feed) * G) < 0.2 && wr.inner === 0, 'low wing: feeder full, outer partly, inner empty (inner burns first)');
check(V[FUEL.Q_FEED_L] === Math.round(c.feed * 10) / 10, 'tank quantities published');
// burn with the jet pumps running: the feeder is refilled from the inner tank
V[FUEL.JET_P_L] = 25; const in0 = wl.inner;
for (let i = 0; i < 600; i++) { V[L] -= 600 / G / 3600 * 0.1; tick(1); }               // 600 lb/h for 60 s
check(Math.abs(wl.feed - c.feed) < 0.5 && Math.abs(in0 - wl.inner - 10) < 0.5, `engine burn 10 lb: feeder kept full, inner -${(in0 - wl.inner).toFixed(1)} lb`);
// no booster pump (engine off, ELPMP off): the feeder is not refilled
V[FUEL.JET_P_L] = 0; const f0 = wl.feed;
for (let i = 0; i < 600; i++) { V[L] -= 600 / G / 3600 * 0.1; tick(1); }
check(Math.abs(f0 - wl.feed - 10) < 0.5, 'no booster pump: the feeder drains (APU / suction feed)');
V[FUEL.ELPMP_L] = 1; sec(30); check(Math.abs(wl.feed - c.feed) < 0.5, 'ELPMP on: the transfer pumps refill the feeder');
V[FUEL.ELPMP_L] = 0;
// an outside change (sim fuel dialog): added by the fill rule
V[R] = 150; tick(2); check(Math.abs(tanks.total('R') - 150 * G) < 0.5 && tanks.w.R.inner === 0, 'sim dialog +50 gal: outer filled first');

// ---------------------------------------------------------------- preselect sources
check(readFuelCfg('').src === 'simbrief' && readFuelCfg('{"src":"manual"}').src === 'manual' && readFuelCfg('x').wbInstant, 'fuel settings: defaults, partial, garbage');
DS['DO328_WB'] = JSON.stringify({ n: 5, load: { fuel: 4100 } }); sec(1.2);
check(V[FUEL.PRESEL] === 4100, 'SimBrief source: preselect = W&B block fuel 4100');
DS['DO328_WB'] = JSON.stringify({ n: 6, load: { fuel: 9000 } }); sec(1.2);
const AMAX = Math.round(1174 * G / 10) * 10;
check(V[FUEL.PRESEL] === AMAX, `block fuel above the automatic limit: preselect clamped to ${V[FUEL.PRESEL]} (1174 US gal)`);
DS['DO328_FUEL_CFG'] = JSON.stringify({ src: 'manual' }); DS['DO328_WB'] = JSON.stringify({ n: 7, load: { fuel: 3000 } }); sec(1.2);
check(V[FUEL.PRESEL] === AMAX, 'manual source: a new loadsheet leaves the preselect alone');
V[RF.SET] = 5001; tick(1); check(V[FUEL.PRESEL] === 5000 && V[RF.SET] === 0, 'EFB entry 5000 (request cleared)');
V[RF.QTY_SW] = 1; tick(1); check(V[FUEL.PRESEL] === 5000, 'REFUEL QTY + seen held without its queued press step: no step yet');
V[RF.QTY_SW] = 0; tick(1); V[RF.QTY_SW] = 1; V[RF.QTY_STEP] = 1; tick(1);
check(V[FUEL.PRESEL] === 5010 && V[RF.QTY_STEP] === 0, 'REFUEL QTY + pressed (model click: held + one queued step): one 10 lb step, queue cleared');
sec(1.9); const p2 = V[FUEL.PRESEL]; sec(1); V[RF.QTY_SW] = 0; tick(1);
check(p2 === 5100 && V[FUEL.PRESEL] - p2 >= 400, `held: 10 lb per 0.2 s, then 100 lb steps after 2 s (${p2} -> ${V[FUEL.PRESEL]})`);
V['ELECTRICAL BUS VOLTAGE:10'] = 0; V[RF.QTY_SW] = -1; sec(1); V[RF.QTY_SW] = 0; V['ELECTRICAL BUS VOLTAGE:10'] = 27;
check(V[FUEL.PRESEL] === p2 + 500 || V[FUEL.PRESEL] > p2, 'REFUEL QTY needs the EICAS (ESS BUS) powered');
{ const p3 = V[FUEL.PRESEL];
  V[RF.QTY_STEP] = 1; V[RF.QTY_SW] = 0; tick(1); check(V[FUEL.PRESEL] === p3 + 10, 'quick click (released before the host saw it held): still one step');
  V[RF.QTY_STEP] = -3; tick(1); check(V[FUEL.PRESEL] === p3 - 20 && V[RF.QTY_STEP] === 0, 'wheel: 3 notches down = -30 lb');
  V['ELECTRICAL BUS VOLTAGE:10'] = 0; V[RF.QTY_STEP] = 2; tick(1); V['ELECTRICAL BUS VOLTAGE:10'] = 27; tick(1);
  check(V[FUEL.PRESEL] === p3 - 20 && V[RF.QTY_STEP] === 0, 'steps queued with the EICAS unpowered are dropped'); }
V[RF.SET] = 4401; tick(1);

// ---------------------------------------------------------------- panel
V[RF.MASTER] = 1; tick(2); check(V[RF.MASTER] === 0 && V[RF.POWER] === 0, 'MASTER with the access panel closed: switched off at once (F-FU p3)');
V['L:DO328_DOOR_REFUEL'] = 100; V[RF.MASTER] = 1; tick(2);
check(V[RF.POWER] === 3 && V[RF.STATE] === 8, 'access panel open, MASTER ON: both processors live, waiting for the truck');
V[RF.INC] = 1; tick(1); check(V[FUEL.PRESEL] === 10, 'panel INC: the cockpit preselection is cancelled, counting from 0');
sec(3); V[RF.INC] = 0; tick(1); V[RF.SET] = 3601; tick(1);
// automatic refuel with the valve test
V[RF.TRUCK] = 1; const l0 = wing('L'), r0 = wing('R');
tick(3); check(V[RF.VALVE_L] === 0 && V[RF.VALVE_R] === 1 && V[RF.STATE] === 2, `L wing above its half (${l0.toFixed(0)} > 1800): only the RH valve opens`);
let tTest = 0; for (let i = 1; i < 100 && !tTest; i++) { tick(1); if (V[RF.VALVE_R] === 0) { tTest = i; } }
check(tTest > 0 && wing('R') - r0 >= 22, `valve test after ~10 kg into the wing (${(wing('R') - r0).toFixed(0)} lb): valve shown CLSD`);
sec(1.7); check(V[RF.VALVE_R] === 1, '... OPEN again after the test');
sec(240); check(Math.abs(wing('L') + wing('R') - 3600) < 2 && V[RF.STATE] === 6 && V[RF.VALVE_R] === 0, `preselect reached: ${(wing('L') + wing('R')).toFixed(0)} lb, valves closed`);
check(Math.abs(wing('L') - l0) < 0.5, 'LH wing untouched (it already held more than half)');
check(V[RF.UPLIFT] > 0 && Math.abs(V[RF.UPLIFT] - (3600 - l0 - r0)) < 2, `uplift ${V[RF.UPLIFT]} lb`);
// valve fault
V[RF.SET] = 7001; V[FAIL.REFUEL_VLV_L] = 1; V[RF.MASTER] = 0; sec(1); V[RF.MASTER] = 1; sec(10);
check(V[RF.HI_L] === 2 && V[RF.STATE] === 7 && V[RF.VALVE_L] === 0, 'LH valve fails its test: HI LEVEL flashing, LH stops');
check(V[RF.VALVE_R] === 1, 'RH continues');
V[FAIL.REFUEL_VLV_L] = 0; V[RF.MASTER] = 0; sec(1); V[RF.MASTER] = 1; sec(300);
check(Math.abs(wing('L') + wing('R') - 7000) < 2 && Math.abs(wing('L') - wing('R')) < 1, 'MASTER cycled after the repair: refuel completes, wings even at 3500');
// manual refuel to full: high-level stop, top-off rate
V[RF.SW_L] = 1; tick(2);
check(V[FUEL.PRESEL] === 0 && V[RF.STATE] === 3, 'REFUEL switch: manual refuel (cockpit preselect cancelled)');
sec(40); const wl1 = wing('L'); sec(10); const top = (wing('L') - wl1) / 10 * 60;
check(Math.abs(top - 100 / 3.785411784 * G) < 3 && wl1 > AMAX / 2, `above the automatic limit: top-off ${top.toFixed(0)} lb/min (100 l/min)`);
sec(400); check(Math.abs(wing('L') - tanks.wingCap()) < 1 && V[RF.HI_L] === 1 && V[RF.VALVE_L] === 0, 'wing full: high-level sensor stops it, HI LEVEL steady');
V[RF.SW_L] = 0; tick(2);
// defuel
V[RF.SW_R] = -1; tick(2); check(V[RF.STATE] === 4 && V[RF.VALVE_R] === 1 && V[RF.FLOW] < 0, 'DEFUEL: suction through the coupling');
sec(900); check(Math.abs(wing('R') - 1250) < 1 && V[RF.VALVE_R] === 0, `suction defuel ends at ~1250 lb (inner <= 80 kg): ${wing('R').toFixed(0)}`);
check(tanks.w.R.inner === 0, 'defuel takes the inner tank first');
V[RF.SW_R] = 0; tick(2);
// intertank transfer TO RH needs the LH ELPMP and the X-FEED open
V[RF.XFER] = 1; tick(2); check(V[RF.CONN] === 1 && V[RF.VALVE_R] === 0, 'XFER TO RH without the LH ELPMP: connect valve open, nothing moves');
V[FUEL.ELPMP_L] = 1; V[FUEL.XFEED_POS] = 1; const xl = wing('L'), xr = wing('R'); sec(60);
check(Math.abs(xl - wing('L') - 60) < 1 && Math.abs(wing('R') - xr - 60) < 1 && V[RF.VALVE_R] === 1 && V[RF.STATE] === 5, 'TO RH with the LH ELPMP + X-FEED: 60 lb/min LH -> RH');
V[RF.XFER] = 0; V[FUEL.ELPMP_L] = 0; V[FUEL.XFEED_POS] = 0; tick(2); check(V[RF.CONN] === 0, 'XFER OFF: connect valve closed');
// processor power: RH needs DC BUS 1 + CB C1
const c1 = (CBS.find(x => x.id === 'C1') || { lvar: '' }).lvar; V[c1] = 1; CB.refresh(); tick(2);
check(V[RF.POWER] === 1, 'CB C1 REFUEL RH pulled: RH processor dark (POWER bits = LH only)');
V[c1] = 0; CB.refresh(); tick(2);
// access panel closed -> MASTER off -> preselect cancelled after 5 s
V[RF.SET] = 3001; tick(1); V['L:DO328_DOOR_REFUEL'] = 0; tick(2);
check(V[RF.MASTER] === 0 && V[RF.STATE] === 0, 'access panel closed: MASTER off, panel dark');
sec(4); check(V[FUEL.PRESEL] === 3000, 'preselect kept for 5 s');
sec(2); check(V[FUEL.PRESEL] === 0, 'MASTER OFF > 5 s: preselect cancelled');
// airborne: panel inoperative
V['L:DO328_DOOR_REFUEL'] = 100; V['SIM ON GROUND'] = 0; V[RF.MASTER] = 1; tick(2); check(V[RF.MASTER] === 0, 'airborne: panel inoperative');

console.log(fails ? `${fails} FAILED` : 'ALL PASS'); process.exit(fails ? 1 : 0);
