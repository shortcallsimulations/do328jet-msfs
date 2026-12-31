// Offline test of the v0.50 air systems (AirLogic -> BleedLogic / EcsLogic / CpcsLogic / SimCabin / OxyLogic): mock SimVar + clock,
// a whole flight (APU bleed, packs, start, pre-pressurization, takeoff sequence, climb to FL350, descent to LAND ELEV, depressurization)
// and the faults.  Run: esbuild --bundle --platform=node test/air_bench.ts --outfile=test/air_bench.js && node test/air_bench.js
import { AirLogic } from '../ts/src/systems/AirLogic';
import { AIR, APU, CPCS, ENG, FAIL, ICE, OXY, tlaPct } from '../ts/src/shared/LVars';
import { OHX, LTX } from '../ts/src/shared/OhGen';
import { altOf, pOf, schedule } from '../ts/src/shared/AirModel';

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
declare const require: (m: string) => any; declare const process: any;
const SNAP = process.env.AIR_SNAP as string | undefined;
const snap = (name: string): void => { if (SNAP) { require('fs').writeFileSync(`${SNAP}/${name}.json`, JSON.stringify(V)); } };
const check = (c: boolean, m: string): void => { log.push((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const note = (m: string): void => { log.push('     ' + m); };
const step = (): void => { T += 100; V['VERTICAL SPEED'] = vs; V['AIRSPEED INDICATED'] = ias; if (vs) { setAlt(alt + vs / 600); } air.update(); };
const run = (s: number, each?: () => void): void => { for (let i = 0; i < s * 10; i++) { step(); if (each) { each(); } } };
const on = (k: keyof typeof OHX, v = 1): void => { V[OHX[k]] = v; };
const cab = (): number => air.cpcs.cab;
const n2 = (a: number, b = a): void => { V['TURB ENG N2:1'] = a; V['TURB ENG N2:2'] = b; };
const tla = (p: number): void => { V[ENG.TLA_1] = p; V[ENG.TLA_2] = p; };

// ---------------------------------------------------------------- cold and dark
run(2);
check(V[AIR.ELEV_DISP] === 0 && Math.abs(cab() - alt) < 5, 'cold & dark: LAND ELEV blank, cabin = field');
check(V[AIR.OXY_PAX] === -1 && V[OXY.QTY_1] === 100 && V[OXY.QTY_2] === 99, 'oxygen: PAX slot blank without BUS 1, quantity 100 % (sensor offsets)');
check(V[OXY.CREW_LOW] === 0 && V[OXY.CREW_PSI] >= 69, 'crew line 70 psi (pneumatic, no power needed)');
// ---------------------------------------------------------------- power, power-up test, LAND ELEV
allBuses(27); on('FAN_RECIRC'); on('FAN_EFIS'); on('FAN_AVIONIC'); V[ICE.BLEED_P] = 0;
run(1); check(V[AIR.ELEV_DISP] === 3, 'power-up: 88888'); run(10); check(V[AIR.ELEV_DISP] === 2, '... then dashes (NO VALID LAND ELEV)');
check(V[AIR.OXY_PAX] === 1, 'PAX AUTO');
on('ELV_SET', 2); run(2.5); on('ELV_SET', 1); run(0.2);
check(V[AIR.ELEV_DISP] === 1 && V[AIR.LAND_ELEV] === 500, `ELV SET + for 2.5 s: 200 ft/s -> ${V[AIR.LAND_ELEV]} ft`);
on('ELV_SET', 2); run(7); on('ELV_SET', 1); run(0.2); const le7 = V[AIR.LAND_ELEV];
check(le7 === 500 + 1000 + 2000, `7 s more: 200 ft/s for 5 s then 1,000 ft/s -> ${le7} ft`);
on('ELV_SET', 0); run(5.5); on('ELV_SET', 1); run(0.2); check(V[AIR.LAND_ELEV] === 2000, `ELV SET - 5.5 s: ${V[AIR.LAND_ELEV]} ft`);
on('ELV_SET', 0); run(5); on('ELV_SET', 1); run(0.2); on('ELV_SET', 0); run(0.5); on('ELV_SET', 1); run(0.2); check(V[AIR.LAND_ELEV] === 900, `LAND ELEV ${V[AIR.LAND_ELEV]} ft`);
// ---------------------------------------------------------------- APU bleed, X-BLEED, packs
V[APU.AVAIL] = 1; on('BLEED_APU'); run(5);
check(V[AIR.APU_LCV] === 1 && V[AIR.DUCT_R] > 30 && V[AIR.DUCT_L] < 1, `APU LCV open (both engine bleeds out): RH ${V[AIR.DUCT_R]} psi, LH ${V[AIR.DUCT_L]}`);
on('XBLEED'); run(5); check(V[AIR.XBLEED] === 1 && V[AIR.DUCT_L] > 30, `X-BLEED open: LH ${V[AIR.DUCT_L]} psi`);
on('PACK_LH'); on('PACK_RH'); run(5);
note(`packs ${V[AIR.PACK_L]} / ${V[AIR.PACK_R]}, HX ${V[AIR.HX_FAN_L]} / ${V[AIR.HX_FAN_R]}, ducts ${V[AIR.DUCT_L]} / ${V[AIR.DUCT_R]}`);
check(air.ecs.L.flow > 0.9 && air.ecs.R.flow > 0.9 && V[AIR.HX_FAN_L] === 1 && V[AIR.HX_FAN_R] === 1, 'packs flowing (HIGH), ground cooling fans running');
check(V[LTX.FLOW_MODE_HIGH] === 1, 'FLOW MODE out: HIGH lit');
snap('ground_apu');
on('FLOW_MODE'); run(3); note(`econ ${V[AIR.PACK_L]} HIGH lamp ${V[LTX.FLOW_MODE_HIGH]} fast ${V[AIR.REC_FAST]}`); check(air.ecs.L.flow > 0.74 && air.ecs.L.flow < 0.8 && V[LTX.FLOW_MODE_HIGH] === 0 && V[AIR.REC_FAST] === 1, 'ECONOMY: 75 % flow, recirc fans fast');
on('FLOW_MODE', 0);
V[OHX.TEMP_SEL_CABIN] = 50; V[OHX.TEMP_SEL_COCKPIT] = 50; run(1500);
note(`after 25 min: cabin ${V[AIR.T_CAB]} C (sel ${V[AIR.T_CAB_SEL]}), cockpit ${V[AIR.T_CKP]} C, supply ${V[AIR.SUPPLY_CAB]} / ${V[AIR.SUPPLY_CKP]} C, TCV ${V[AIR.TCV_CAB]} / ${V[AIR.TCV_CKP]} mA, CDT ${V[AIR.CDT_L]} C`);
check(Math.abs(V[AIR.T_CAB] - 24) < 1.5 && Math.abs(V[AIR.T_CKP] - 24) < 1.5, 'AUTO holds 24 C in both zones');
on('TEMP_CABIN_MAN'); V[OHX.TEMP_SEL_CABIN] = 0; run(600); note(`MAN full cold 10 min: cabin ${V[AIR.T_CAB]} C, supply ${V[AIR.SUPPLY_CAB]} C`);
check(V[AIR.T_CAB] < 16 && V[AIR.TCV_CAB] === 0, 'MAN COLD: TCV closed, cabin cools');
V[OHX.TEMP_SEL_CABIN] = 100; run(300); check(V[AIR.SUPPLY_CAB] <= 82 && V[AIR.TCV_CAB] === 100, `MAN HOT: TCV 100 mA, duct limiter holds ${V[AIR.SUPPLY_CAB]} C`);
on('TEMP_CABIN_MAN', 0); V[OHX.TEMP_SEL_CABIN] = 50; run(900);
// HX fan failure on the ground -> pack overheat latch
V[FAIL.HX_FAN_LH] = 1; let tOv = 0; for (let i = 1; i <= 6000 && !tOv; i++) { step(); if (V[AIR.PACK_OVHT_L]) { tOv = i / 10; } }
run(6);
check(V[AIR.HX_FAN_FAIL_L] === 1 && tOv > 30 && V[AIR.PACK_FAIL_L] === 1 && V[AIR.PACK_L] < 0.3, `LH HX fan failed on the ground: HX FAN FAIL, pack overheat after ${tOv} s -> L PACK FAIL`);
snap('hx_fail');
V[FAIL.HX_FAN_LH] = 0; run(2); on('PACK_LH', 1); run(1); check(V[AIR.PACK_OVHT_L] === 1, 'repaired fan: the latch holds');
on('PACK_LH', 0); run(120); on('PACK_LH', 1); run(5); check(V[AIR.PACK_OVHT_L] === 0 && V[AIR.PACK_L] > 0.5, `PACK pb out 2 min (CDT ${V[AIR.CDT_L]} C) -> in: pack back`);
// ---------------------------------------------------------------- engine start, engine bleeds
n2(62); on('BLEED_LH'); on('BLEED_RH'); on('XBLEED', 0); on('BLEED_APU', 0); run(6);
check(V[AIR.APU_LCV] === 0 && V[AIR.BLEED_L] === 1 && V[AIR.BLEED_R] === 1 && V[AIR.HP_L] === 1, 'engine bleeds: MD PRSOVs open, HP port feeding at idle, APU LCV shut');
check(Math.abs(V[AIR.DUCT_L] - 32) < 1.5 && V[AIR.DUCT_T_L] < 210, `duct ${V[AIR.DUCT_L]} psi / ${V[AIR.DUCT_T_L]} C`);
check(V[AIR.SOV_FAIL] === 0, 'no valve disagree');
V[APU.AVAIL] = 0; V[ICE.BLEED_P] = 3; run(1);
// ---------------------------------------------------------------- pre-pressurization, takeoff sequence
tla(tlaPct(40)); run(1); check(V[AIR.CPCS_PHASE] === 1, 'both levers beyond 36 deg, doors closed: pre-pressurization');
run(70); note(`cabin ${cab().toFixed(0)} ft (field ${alt.toFixed(0)}), rate ${V[AIR.CAB_RATE]} fpm, dp ${V[AIR.DP]}`);
check(Math.abs(cab() - (alt - 300)) < 25 && V[AIR.DP] > 0.1 && V[AIR.DP] < 0.725, 'cabin at field - 300 ft (no CAB DIFF PRSS)');
check(V[CPCS.DIFF] === 0, 'CAB DIFF PRSS off');
tla(100); n2(97); ias = 140; run(25); V['SIM ON GROUND'] = 0; vs = 2000; ias = 200;
const hold = cab(); let holdEnd = 0, rmax = 0, dpMax = 0, rmin = 0;
run(300, () => { if (!holdEnd && V[AIR.CPCS_PHASE] === 3) { holdEnd = alt; } rmax = Math.max(rmax, V[AIR.CAB_RATE]); });
check(V[AIR.HP_L] === 0, 'climb power: HP PRSOV closed, LP port');
check(Math.abs(schedule(holdEnd) - hold) < 120, `takeoff sequence held ${hold.toFixed(0)} ft until ${holdEnd.toFixed(0)} ft PA (schedule ${schedule(holdEnd).toFixed(0)})`);
tla(85); vs = 2000;
while (alt < 35000) { step(); rmax = Math.max(rmax, V[AIR.CAB_RATE]); dpMax = Math.max(dpMax, V[AIR.DP]); }
vs = 0; setAlt(35000); run(240);
note(`FL350: cabin ${cab().toFixed(0)} ft, dp ${V[AIR.DP]} psi, max climb rate ${rmax} fpm, max dp ${dpMax.toFixed(2)}`);
check(Math.abs(cab() - 8000) < 100 && Math.abs(V[AIR.DP] - 7.46) < 0.08, 'FL350: 8,000 ft cabin, 7.46 psi'); snap('cruise');
check(rmax <= 1200 && rmax > 500, 'cabin climb within +550 .. +1,190 ft/min');
check(V[AIR.HX_FAN_L] === 0, 'HX fans off above 120 kt');
check(V['PRESSURIZATION CABIN ALTITUDE GOAL'] > 7900 && V[GOAL] < 8100 && incs > 100, `sim cabin goal steered to ${V[GOAL].toFixed(0)} ft (${incs} INC/DEC events)`);
note(`zones in cruise: cabin ${V[AIR.T_CAB]} C, cockpit ${V[AIR.T_CKP]} C, TAT ${V['TOTAL AIR TEMPERATURE'].toFixed(0)} C`);
// FL250 schedule point
vs = -1000; while (alt > 25000) { step(); } vs = 0; setAlt(25000); run(600);
check(Math.abs(cab() - 5300) < 150, `FL250: cabin ${cab().toFixed(0)} ft (schedule 5,300)`);
// ---------------------------------------------------------------- descent to LAND ELEV 900 ft
vs = -2000; rmin = 0; let cabAtTd = 0;
while (alt > 3000) { step(); rmin = Math.min(rmin, V[AIR.CAB_RATE]); }
note(`at ${alt.toFixed(0)} ft: cabin ${cab().toFixed(0)}, rate min ${rmin}`);
vs = -700; while (alt > 900) { step(); rmin = Math.min(rmin, V[AIR.CAB_RATE]); }
setAlt(900); vs = 0; V['SIM ON GROUND'] = 1; ias = 120; cabAtTd = cab();
check(Math.abs(cabAtTd - 600) < 200, `touchdown at 900 ft: cabin ${cabAtTd.toFixed(0)} ft (LAND ELEV - 300)`);
check(rmin >= -1260 && rmin < -300, `descent rate ${rmin} fpm (-300 .. -1,250)`);
run(10); check(V[AIR.CPCS_PHASE] === 3 && Math.abs(cab() - 600) < 60, 'levers still up: cabin held at LAND ELEV - 300');
tla(0); n2(62); ias = 30; run(60); check(V[AIR.CPCS_PHASE] === 0 && Math.abs(cab() - 900) < 30, `lever at GI: depressurized at +550 (${V[AIR.CPCS_PHASE]}, ${cab().toFixed(0)} ft)`);
check(V[CPCS.AUTO_FAIL] === 0 && V[CPCS.MISCOMPARE] === 0, 'no CPCS cautions in a normal flight');
// ---------------------------------------------------------------- in-flight faults (spawned at FL250 cruise)
const cruise = (a = 25000): void => { V['SIM ON GROUND'] = 0; ias = 250; vs = 0; setAlt(a); tla(80); n2(90); };
cruise(); run(600); const c0 = cab();
check(Math.abs(c0 - 5300) < 150, `cruise FL250 cabin ${c0.toFixed(0)}`);
V[FAIL.CPCS] = 1; run(5); check(V[CPCS.AUTO_FAIL] === 1 && V[AIR.ELEV_DISP] === 4 && V[AIR.ELEV_CODE] === 22, 'A022: CPCS AUTO FAIL, A022 in the LAND ELEV window');
run(180); note(`aft valve shut: cabin ${cab().toFixed(0)} ft, dp ${V[AIR.DP]}`);
check(V[AIR.DP] > 7.5 && V[CPCS.DIFF] === 1, 'aft valve closed in flight: the cabin pressurizes to the relief valve (CAB DIFF PRSS)'); snap('a022');
on('PRESS_AUTO_MAN'); V[OHX.MAN_CAB_ALT] = 100; run(30); note(`MAN full UP: rate ${V[AIR.CAB_RATE]} fpm`);
check(V[AIR.CAB_RATE] > 2000 && V[AIR.CPCS_PHASE] === 5 && V[AIR.ELEV_DISP] === 0, 'MAN full UP ~+2,500 ft/min, LAND ELEV blank');
V[OHX.MAN_CAB_ALT] = 8 + 92 * 1500 / 4000; run(20); check(Math.abs(V[AIR.CAB_RATE]) < 60, `knob at the zero-rate point: ${V[AIR.CAB_RATE]} fpm`);
V[OHX.MAN_CAB_ALT] = 0; run(30); check(V[AIR.CAB_RATE] < -1000, `MAN DN: ${V[AIR.CAB_RATE]} fpm`);
V[FAIL.CPCS] = 0; on('PRESS_AUTO_MAN', 0); run(600);
check(V[AIR.ELEV_DISP] === 2 && Math.abs(cab() - 7700) < 150, `back to AUTO: LAND ELEV lost (dashes) -> controlled with the 8,000 ft default: cabin ${cab().toFixed(0)}`);
on('ELV_SET', 2); run(4.5); on('ELV_SET', 1); run(600); check(V[AIR.LAND_ELEV] === 900 && Math.abs(cab() - 5300) < 150, `LAND ELEV 900 again: schedule ${cab().toFixed(0)}`);
// dump
on('CAB_DUMP'); run(5); check(V[CPCS.AUTO_FAIL] === 1 && V['PRESSURIZATION DUMP SWITCH'] === 1, 'CAB DUMP: CPCS AUTO FAIL, sim dump mirrored');
run(300); check(cab() > 14000 && cab() < 14600, `dump at FL250 stops at the limiter: ${cab().toFixed(0)} ft`);
check(V[AIR.CAB_WARN] === 1 && V[AIR.OXY_PAX] === 2 && V[AIR.OXY_MASKS] === 1, 'CAB ALT warning, masks dropped (PAX ON)'); snap('dump');
const q0 = air.oxy.mass; run(60); note(`oxygen 60 s at ${cab().toFixed(0)} ft cabin: ${(q0 - air.oxy.mass).toFixed(2)} % of total`);
check(q0 - air.oxy.mass > 0.5 && q0 - air.oxy.mass < 3, 'passenger oxygen burn (QRH Table 1 slope)');
on('CAB_DUMP', 0); run(1200); check(cab() < 10000 && V[AIR.OXY_PAX] === 1 && V[AIR.OXY_MASKS] === 1, `dump off: cabin back down ${cab().toFixed(0)}, solenoids shut < 10,000 ft, masks hang`);
// rapid decompression
V[FAIL.CAB_LEAK] = 2; run(15); note(`rapid decompression: cabin ${cab().toFixed(0)} ft in 15 s`);
check(cab() > 22000 && V[AIR.CAB_WARN] === 1 && V['PRESSURIZATION DUMP SWITCH'] === 1, 'rapid: cabin near ambient within seconds, sim dumped');
check(V[OXY.CREW_MODE] === 2, 'pilots on 100 % above 10,000 ft cabin');
V[FAIL.CAB_LEAK] = 0; vs = -4000; while (alt > 10000) { step(); } vs = 0; run(60); note(`emergency descent to 10,000 ft: cabin ${cab().toFixed(0)}`); vs = 2000; while (alt < 25000) { step(); } vs = 0; run(300); note(`back at FL250: cabin ${cab().toFixed(0)}`);
// backup module drift
V[FAIL.CPCS_BACKUP] = 1; let tMis = 0; for (let i = 1; i <= 1200 && !tMis; i++) { step(); if (V[CPCS.MISCOMPARE]) { tMis = i / 10; } }
check(tMis > 20 && tMis < 90, `backup drift: CPCS MISCOMPARE after ${tMis} s`); snap('miscompare');
on('PRESS_AUTO_MAN'); run(1); check(V[AIR.CAB_ALT] - cab() > 600 && V[CPCS.MISCOMPARE] === 0, `MAN: indications from the (wrong) backup module (+${(V[AIR.CAB_ALT] - cab()).toFixed(0)} ft)`);
on('PRESS_AUTO_MAN', 0); V[FAIL.CPCS_BACKUP] = 0; run(120);
// controller power loss
bus(8, 0); bus(9, 0); run(5); check(V[AIR.CPCS_PHASE] === 6 && (V[CPCS.M_CPCS] & 1) === 1, 'BUS 1 + BUS 2 lost: no controller (CTRL MODE MAN), BACKUP INSTRUMENTS');
allBuses(27); run(300);
// no ejector vacuum
note(`before the vacuum test: cabin ${cab().toFixed(0)}, dp ${V[AIR.DP]}, packs ${V[AIR.PACK_L]} / ${V[AIR.PACK_R]}`);
V[ICE.BLEED_P] = 0; run(200); check(V[AIR.DP] > 7.5, `no de-ice bleed (ejector vacuum) in flight: valves shut, dp ${V[AIR.DP]}`);
V[ICE.BLEED_P] = 3; run(300);
// ---------------------------------------------------------------- bleed faults
setAlt(5000); n2(97); run(30); V[FAIL.REG_LH] = 1; run(10); snap('ovprss'); check((V[AIR.BLEED_FAULT_L] & 1) === 1 && V[AIR.PACK_FAIL_L] === 1 && V[AIR.BLEED_L] === 0, 'LH regulation lost: OVPRSS lockout, L PACK FAIL, MD PRSOV shut');
V[FAIL.REG_LH] = 0; on('BLEED_LH', 0); run(3); on('BLEED_LH'); run(5);
check(V[AIR.BLEED_L] === 1 && V[AIR.PACK_FAIL_L] === 1, 'BLEED pb cycled: valves back, pack still latched');
on('PACK_LH', 0); run(2); on('PACK_LH'); run(5); check(V[AIR.PACK_FAIL_L] === 0 && V[AIR.PACK_L] > 0.5, 'PACK pb cycled: L PACK FAIL clears');
V[FAIL.BLEED_LEAK_RH] = 1; run(2); check((V[AIR.BLEED_FAULT_R] & 4) === 4, 'RH leak loop'); V[FAIL.BLEED_LEAK_RH] = 0;
V[FAIL.MDSOV_RH] = 1; V[FAIL.BLEED_LEAK_RH] = 1; V[FAIL.OXY_SENS_2] = 1; run(5); snap('sovfail'); V[FAIL.BLEED_LEAK_RH] = 0; V[FAIL.OXY_SENS_2] = 0; check((V[AIR.SOV_FAIL] & 2) === 2, 'RH MD PRSOV stuck: BLEED SOV FAIL after 3 s'); V[FAIL.MDSOV_RH] = 0; run(3);
// ---------------------------------------------------------------- oxygen faults, service, persistence
V[FAIL.OXY_VALVE] = 1; run(10); check(V[OXY.CREW_LOW] === 1, 'bottle valve closed: CREW PRSS LOW (RWP OXYGEN)'); V[FAIL.OXY_VALVE] = 0; run(5);
check(V[OXY.CREW_LOW] === 0, 'valve open again');
V[FAIL.OXY_SENS_1] = 1; run(1); check(V[OXY.QTY_FAIL_1] === 1, 'QTY 1 sensor fail'); V[FAIL.OXY_SENS_1] = 0;
check(store['DO328_OXY_MASS'] !== undefined && Math.abs(parseFloat(store['DO328_OXY_MASS']) - air.oxy.mass) < 0.5, `quantity stored between flights (${store['DO328_OXY_MASS']} %)`);
V['SIM ON GROUND'] = 1; setAlt(900); ias = 0; tla(0); run(30); V[OXY.SERVICE] = 1; run(1);
check(air.oxy.mass === 100 && V[OXY.SERVICE] === 0, 'EFB service on the ground: 100 %');
on('OXY_PAX_SUPPLY'); run(1); check(V[AIR.OXY_MASKS] === 0 && V[AIR.OXY_PAX] === 0, 'PAX-SUPPLY OFF on the ground: masks restowed, PAX OFF');

console.log(log.join('\n')); console.log(fails ? `${fails} FAILED` : 'ALL PASSED'); process.exit(fails ? 1 : 0);
void altOf; void schedule;
