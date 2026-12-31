// Offline test bench for ElecLogic: a mock SimVar + a simple voltage-propagation model of the same network (elec_graph.json).
// Not the sim's solver - it checks the switching logic and the topology together (which buses are live in each scenario).
import * as fs from 'fs';
const G = JSON.parse(fs.readFileSync(__dirname + '/elec_graph.json', 'utf8'));
const T = G.topo;

// ------------------------------------------------------------------ mock sim state
const L: Record<string, number> = {};
const sim = {
  n2: [0, 0], apu: 0, onGround: true, extDcAvail: false, extAcAvail: false,
  lineOn: {} as Record<number, boolean>, battMaster: {} as Record<number, boolean>, genSw: {} as Record<number, boolean>, extSw: {} as Record<number, boolean>,
  busV: {} as Record<string, number>, events: [] as string[],
};
for (const l of G.lines) { sim.lineOn[T.line[l.name]] = true; }       // all lines start connected (sim default)
const genCurve = (pts: [number, number][], x: number): number => {
  if (x <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) { if (x <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + (y1 - y0) * (x - x0) / (x1 - x0); } }
  return pts[pts.length - 1][1];
};
const GDC: [number, number][] = [[0, 0], [40, 0], [43, 22], [46, 28.5], [130, 28.5]];    // v0.26: elec_model.py GenDcV
const GAPU: [number, number][] = [[0, 0], [80, 0], [90, 26], [94.5, 28.5], [130, 28.5]];
function sourceV(name: string): number {
  switch (name) {
    case 'BATT_1': case 'BATT_2': return sim.battMaster[T.battery[name]] ? 25.2 : 0;
    case 'BATT_EMER': case 'BATT_BACKUP': return sim.battMaster[T.battery[name]] ? 24.5 : 0;
    case 'GEN_L': return sim.genSw[1] ? genCurve(GDC, sim.n2[0]) : 0;
    case 'GEN_R': return sim.genSw[2] ? genCurve(GDC, sim.n2[1]) : 0;
    case 'GEN_APU': return sim.genSw[3] ? genCurve(GAPU, sim.apu) : 0;
    case 'ALT_L': return sim.genSw[4] && sim.n2[0] >= 44 ? 115 : 0;      // v0.26: TensionDropRPM 44
    case 'ALT_R': return sim.genSw[5] && sim.n2[1] >= 44 ? 115 : 0;
    case 'EXT_DC': return sim.extDcAvail && sim.extSw[1] ? 28 : 0;
    case 'EXT_AC': return sim.extAcAvail && sim.extSw[2] ? 115 : 0;
    case 'GPU_DC': return sim.genSw[T.generator.GPU_DC] ? 28 : 0;      // v1.99G2: our GPU (constant 28 V, switched by its line L_GPU)
    case 'GPU_AC': return sim.genSw[T.generator.GPU_AC] ? 115 : 0;     // v1.99GA: its AC output
  }
  return 0;
}
function solve(): void {
  const V: Record<string, number> = {};
  const nodes = new Set<string>(); G.lines.forEach((l: any) => { nodes.add(l.a); nodes.add(l.b); });
  nodes.forEach(n => { V[n] = sourceV(n); });
  for (let it = 0; it < 40; it++) {
    let changed = false;
    for (const l of G.lines) {
      if (!sim.lineOn[T.line[l.name]]) continue;
      const comps: string[] = l.con ? G.connections[l.con].split(',') : [];
      const diode = comps.some(c => c.startsWith('Dio')); const xf = comps.find(c => c.startsWith('Xf'));
      const fwd = (vin: number): number => xf ? (vin > 10 ? G.transformers[xf] : 0) : Math.max(0, vin - (comps.includes('Dio') ? 0.7 : 0));
      const vb = fwd(V[l.a]); if (vb > V[l.b] + 1e-6 && !isSource(l.b)) { V[l.b] = vb; changed = true; }
      if (!diode && !xf && V[l.b] > V[l.a] + 1e-6 && !isSource(l.a)) { V[l.a] = V[l.b]; changed = true; }
    }
    if (!changed) break;
  }
  sim.busV = V;
}
const SRC = new Set(['BATT_1', 'BATT_2', 'BATT_EMER', 'BATT_BACKUP', 'GEN_L', 'GEN_R', 'GEN_APU', 'ALT_L', 'ALT_R', 'EXT_DC', 'EXT_AC', 'GPU_DC', 'GPU_AC']);
const isSource = (n: string): boolean => SRC.has(n);
const busName = (i: number): string => Object.keys(T.bus).find(k => T.bus[k] === i) as string;

(globalThis as any).SimVar = {
  GetSimVarValue(name: string, unit: string): number {
    if (name.startsWith('L:')) return L[name] ?? 0;
    const [v, idx] = name.split(':'); const i = Number(idx);
    switch (v) {
      case 'TURB ENG N2': return sim.n2[i - 1];
      case 'APU PCT RPM': return sim.apu;
      case 'SIM ON GROUND': return sim.onGround ? 1 : 0;
      case 'EXTERNAL POWER AVAILABLE': return (i === 1 ? sim.extDcAvail : sim.extAcAvail) ? 1 : 0;
      case 'EXTERNAL POWER ON': return sim.extSw[i] ? 1 : 0;
      case 'ELECTRICAL BUS VOLTAGE': return sim.busV[busName(i)] ?? 0;
      case 'LINE CONNECTION ON': return sim.lineOn[i] ? 1 : 0;
      case 'ELECTRICAL MASTER BATTERY': return sim.battMaster[i] ? 1 : 0;
      case 'ELECTRICAL GENERATOR SWITCH': return sim.genSw[i] ? 1 : 0;
    }
    throw new Error('unmocked simvar ' + name);
  },
  SetSimVarValue(name: string, unit: string, value: number): Promise<void> {
    if (name.startsWith('L:')) { L[name] = value; return Promise.resolve(); }
    sim.events.push(name + ' ' + value);
    if (name === 'K:ELECTRICAL_LINE_CONNECTION_TOGGLE') sim.lineOn[value] = !sim.lineOn[value];
    else if (name === 'K:MASTER_BATTERY_ON') sim.battMaster[value] = true;
    else if (name === 'K:TOGGLE_EXTERNAL_POWER') sim.extSw[value] = !sim.extSw[value];
    else if (name.startsWith('ELECTRICAL GENERATOR SWITCH:')) sim.genSw[Number(name.split(':')[1])] = !!value;
    else throw new Error('unmocked set ' + name);
    return Promise.resolve();
  },
};

import { ElecLogic } from '../ts/src/systems/ElecLogic';
const logic = new ElecLogic();
let clock = 1_000_000;
(Date as any).now = (): number => clock;
function run(sec: number): void { for (let t = 0; t < sec * 10; t++) { solve(); logic.update(sim.apu); clock += 100; } solve(); }
const lit = (): string => Object.keys(L).filter(k => k.startsWith('L:DO328_LT_') && L[k] > 0.5).map(k => k.replace('L:DO328_LT_', '')).join(' ');
const live = (): string => Object.keys(T.bus).map(b => `${b}=${(sim.busV[b] ?? 0).toFixed(0)}`).join(' ');
const on = (k: string, v = 1): void => { L['L:DO328_OH_' + k] = v; };
let fails = 0;
function check(label: string, cond: boolean): void { console.log((cond ? '  ok   ' : '  FAIL ') + label); if (!cond) fails++; }
const V = (b: string): number => sim.busV[b] ?? 0;
const dc = (b: string): boolean => V(b) > 18 && V(b) < 32, ac = (b: string): boolean => V(b) > 98;
function scene(t: string): void { console.log('\n== ' + t); }

scene('1. cold & dark, nothing pushed');
run(2);
check('hot buses live from the batteries', dc('HOT_BUS_1') && dc('HOT_BUS_2') && dc('HOT_BUS_DISP'));
check('main buses dead', !dc('MAIN_BUS_1') && !dc('MAIN_BUS_2'));
check('no lamps (no lamp power)', lit() === '');
check('EM PWR BUS dead cold & dark (v0.21: emergency battery armed by a battery switch - INFERRED)', !dc('EM_PWR_BUS'));
check('v1.23: GEN LH / RH pushbuttons start pushed in (QRH Cockpit Preparation: Generators ... ON)', L['L:DO328_OH_GEN_LH'] === 1 && L['L:DO328_OH_GEN_RH'] === 1);
check('v1.23: the other source pushbuttons start out (BAT, GEN APU, ALT)', !L['L:DO328_OH_BAT_1'] && !L['L:DO328_OH_GEN_APU'] && !L['L:DO328_OH_ALT_LH']);
check('v1.23: GLRs stay open with the engines stopped', !sim.lineOn[T.line.L_GLR_L] && !sim.lineOn[T.line.L_GLR_R]);

scene('2. BAT 1 + BAT 2 on');
on('BAT_1'); on('BAT_2'); run(2);
check('EM PWR BUS live with a battery on', dc('EM_PWR_BUS'));
check('main 1/2, DC bus 1/2, ESS live', dc('MAIN_BUS_1') && dc('MAIN_BUS_2') && dc('DC_BUS_1') && dc('DC_BUS_2') && dc('ESS_BUS'));
check('tie closed automatically (both gens off line)', L['L:DO328_LT_DC_TIE_CLOSED'] === 1);
check('non-ess dead (no generator)', !dc('NON_ESS_1') && !dc('NON_ESS_2'));
check('GEN LH/RH OFF lit, no FAIL', L['L:DO328_LT_GEN_LH_OFF'] === 1 && L['L:DO328_LT_GEN_LH_FAIL'] === 0);
check('NON-ESS OFF lit (pb out)', L['L:DO328_LT_NONESS_1_OFF'] === 1);
console.log('  lamps:', lit());

scene('3. DC GPU connected, EXT pushed');
sim.extDcAvail = true; run(1);
check('EXT AVAIL lit before pushing', L['L:DO328_LT_EXT_DC_AVAIL'] === 1);
on('EXT_DC'); on('NONESS_1'); on('NONESS_2'); run(2);
check('EXT ON lit, AVAIL out', L['L:DO328_LT_EXT_DC_ON'] === 1 && L['L:DO328_LT_EXT_DC_AVAIL'] === 0);
check('batteries disconnected from the main buses (TMJ 8.3)', !sim.lineOn[T.line.L_BATRLY_1] && !sim.lineOn[T.line.L_BATRLY_2]);
check('main buses at GPU voltage 28 V', Math.abs(V('MAIN_BUS_1') - 28) < 0.1 && Math.abs(V('MAIN_BUS_2') - 28) < 0.1);
check('non-ess buses live on GPU', dc('NON_ESS_1') && dc('NON_ESS_2'));

scene('4. AC GPU on');
sim.extAcAvail = true; run(1);
check('EXT AC AVAIL lit', L['L:DO328_LT_EXT_AC_AVAIL'] === 1);
on('EXT_AC'); on('INV_1'); on('INV_2'); run(2);
check('AC bus 1 and 2 live', ac('AC_BUS_1') && ac('AC_BUS_2'));
check('inverter buses 115/26 live', ac('AC115_BUS_1') && ac('AC115_BUS_2') && V('AC26_BUS_1') > 20 && V('AC26_BUS_2') > 20);

scene('5. APU start, GEN APU on, GPUs off');
on('EXT_AC', 0); on('EXT_DC', 0); sim.extDcAvail = false; sim.extAcAvail = false; sim.apu = 100; on('GEN_APU'); run(2);
check('APU gen on line (ON lit)', L['L:DO328_LT_GEN_APU_ON'] === 1 && sim.lineOn[T.line.L_GLR_APU]);
check('batteries back on the main buses', sim.lineOn[T.line.L_BATRLY_1] && sim.lineOn[T.line.L_BATRLY_2]);
check('tie auto-closed, main 1 fed from APU via tie (28.5 V)', V('MAIN_BUS_1') > 28.4);
check('non-ess live (generator source)', dc('NON_ESS_1') && dc('NON_ESS_2'));
check('AC buses dead (no alternators)', !ac('AC_BUS_1'));
// v1.23: QRH Cockpit Preparation 'Alternators ... FAIL' - ALT pushed in with the engines stopped shows FAIL (and OFF goes out)
on('ALT_LH'); on('ALT_RH'); run(1);
check('engines stopped, ALT LH/RH ON: FAIL lit, OFF out (QRH cockpit prep)', L['L:DO328_LT_ALT_LH_FAIL'] === 1 && L['L:DO328_LT_ALT_RH_FAIL'] === 1 &&
  L['L:DO328_LT_ALT_LH_OFF'] === 0);
on('ALT_LH', 0); on('ALT_RH', 0); run(1);
check('ALT LH/RH released: OFF lit, no FAIL', L['L:DO328_LT_ALT_LH_OFF'] === 1 && L['L:DO328_LT_ALT_LH_FAIL'] === 0);

scene('6. engines started, GEN LH/RH + ALT on');
sim.n2 = [70, 70]; on('GEN_LH'); on('GEN_RH'); on('ALT_LH'); on('ALT_RH'); run(2);
check('both GLRs closed, OFF lights out', sim.lineOn[T.line.L_GLR_L] && sim.lineOn[T.line.L_GLR_R] && L['L:DO328_LT_GEN_LH_OFF'] === 0);
check('tie opens (pb out, gens on line)', !sim.lineOn[T.line.L_BTR] && L['L:DO328_LT_DC_TIE_OPEN'] === 1);
check('AC buses live from the alternators', ac('AC_BUS_1') && ac('AC_BUS_2'));
check('APU gen still on line in parallel with GEN RH', sim.lineOn[T.line.L_GLR_APU]);
on('GEN_APU', 0); sim.apu = 0; run(1);

scene('6b. v0.26: idle descent at altitude (the sim idle N2 drops to ~52 %)');
sim.onGround = false; sim.n2 = [52, 52]; run(3);
check('N2 52 %: both GLRs / ALRs stay closed, no GEN / ALT FAIL', sim.lineOn[T.line.L_GLR_L] && sim.lineOn[T.line.L_GLR_R] &&
  sim.lineOn[T.line.L_ALR_L] && sim.lineOn[T.line.L_ALR_R] && L['L:DO328_LT_GEN_LH_FAIL'] === 0 && L['L:DO328_LT_ALT_RH_FAIL'] === 0);
check('N2 52 %: main buses on the generators', V('MAIN_BUS_1') > 27 && V('MAIN_BUS_2') > 27 && ac('AC_BUS_1'));
sim.n2 = [43, 70]; run(2);
check('LH run down to 43 %: GEN LH / ALT LH drop out, no GEN FAIL (below the band), ALT FAIL lit (v1.23: not on line)',
  !sim.lineOn[T.line.L_GLR_L] && !sim.lineOn[T.line.L_ALR_L] && L['L:DO328_LT_GEN_LH_FAIL'] === 0 && L['L:DO328_LT_ALT_LH_FAIL'] === 1);
sim.n2 = [47, 70]; run(2); check('47 %: still off (switch-in 50 %)', !sim.lineOn[T.line.L_GLR_L]);
sim.n2 = [51, 70]; run(2); check('51 %: back on line', sim.lineOn[T.line.L_GLR_L] && sim.lineOn[T.line.L_ALR_L]);
sim.n2 = [70, 70]; sim.onGround = true; run(1);

scene('7. GEN LH fails in flight');
sim.onGround = false; L['L:DO328_FAIL_GEN_LH'] = 1; run(2);
check('GEN LH FAIL + OFF lit', L['L:DO328_LT_GEN_LH_FAIL'] === 1 && L['L:DO328_LT_GEN_LH_OFF'] === 1);
check('NON-ESS 1 shed automatically', !dc('NON_ESS_1'));
check('main 1 on battery only (no tie yet)', dc('MAIN_BUS_1') && V('MAIN_BUS_1') < 26);
check('ESS changed over to MAIN 2', L['L:DO328_ELEC_ESS_SRC'] === 2);
on('DC_TIE'); run(2);
check('TIE pushed: main 1 restored from GEN RH, NON-ESS 1 back', V('MAIN_BUS_1') > 28 && dc('NON_ESS_1'));

scene('8. both generators fail');
L['L:DO328_FAIL_GEN_RH'] = 1; on('DC_TIE', 0); run(2);
check('tie closed automatically', sim.lineOn[T.line.L_BTR]);
check('both non-ess shed', !dc('NON_ESS_1') && !dc('NON_ESS_2'));
check('main buses on batteries', dc('MAIN_BUS_1') && V('MAIN_BUS_1') < 26);

scene('9. TRU to AC system 1');
on('TRU', 1); run(2);
check('ESS fed by TRU (amber ESSENTIAL lights)', L['L:DO328_LT_ESS_TRU'] === 1 && L['L:DO328_ELEC_ESS_SRC'] === 3);
check('change-over relays open', !sim.lineOn[T.line.L_CHOR_A] && !sim.lineOn[T.line.L_CHOR_B]);
check('ESS at TRU voltage (> battery)', V('ESS_BUS') > 26.5);

scene('10. ALT RH fails, AC TIE');
L['L:DO328_FAIL_ALT_RH'] = 1; run(2);
check('ALT RH FAIL lit, AC bus 2 dead', L['L:DO328_LT_ALT_RH_FAIL'] === 1 && !ac('AC_BUS_2'));
on('AC_TIE'); run(2);
check('AC TIE closed: AC bus 2 from ALT LH', ac('AC_BUS_2') && L['L:DO328_LT_AC_TIE_CLOSED'] === 1);

scene('11. INV 2 fails');
L['L:DO328_FAIL_INV_2'] = 1; run(2);
check('INV 2 FAIL lit', L['L:DO328_LT_INV_2_FAIL'] === 1);
check('5XP / 6XP switched to INV 1', ac('AC115_BUS_2') && sim.lineOn[T.line.L_5XP_B] && !sim.lineOn[T.line.L_5XP_A]);

scene('12. lamp test');
L['L:DO328_LAMP_TEST'] = 1; run(1);
check('all ELECTRIC lamps lit', Object.keys(L).filter(k => k.startsWith('L:DO328_LT_') && k !== 'L:DO328_LT_EXTPNL_NOT_USED').every(k => L[k] === 1));

scene('13. v1.99G2 our GPU, the sim offers NO external power (engines / APU off, BAT on)');
L['L:DO328_LAMP_TEST'] = 0; sim.onGround = true; sim.n2 = [0, 0]; sim.apu = 0; on('EXT_DC', 0); on('EXT_AC', 0); on('BAT_1'); on('BAT_2'); sim.extDcAvail = false; sim.extAcAvail = false; run(2);
check('no GPU: EXT AVAIL dark, L_GPU open, main buses on the batteries', L['L:DO328_LT_EXT_DC_AVAIL'] === 0 && !sim.lineOn[T.line.L_GPU] && dc('MAIN_BUS_1') && V('MAIN_BUS_1') < 26);
L['L:DO328_GSE_GPU'] = 1; run(1);
check('GPU parked: EXT AVAIL lit, cable line L_GPU closed, receptacle bus at 28 V', L['L:DO328_LT_EXT_DC_AVAIL'] === 1 && sim.lineOn[T.line.L_GPU] && Math.abs(V('EXT_BUS') - 28) < 0.1);
check('GPU parked: the outside GPU panel NOT USED lamp lit', L['L:DO328_LT_EXTPNL_NOT_USED'] === 1);
on('EXT_DC'); run(2);
check('EXT pushed: EXT ON lit, AVAIL out, EPR closed', L['L:DO328_LT_EXT_DC_ON'] === 1 && L['L:DO328_LT_EXT_DC_AVAIL'] === 0 && sim.lineOn[T.line.L_EPR]);
check('EXT pushed: both main buses at the GPU 28 V, batteries off the main buses, tie closed', Math.abs(V('MAIN_BUS_1') - 28) < 0.1 && Math.abs(V('MAIN_BUS_2') - 28) < 0.1 &&
      !sim.lineOn[T.line.L_BATRLY_1] && !sim.lineOn[T.line.L_BATRLY_2] && sim.lineOn[T.line.L_BTR]);
check('EXT pushed: the sim external power switch stays OFF (our GPU is the source)', !sim.extSw[1]);
sim.extDcAvail = true; run(2);
check('sim offers power too: still our GPU, sim switch off, buses 28 V', !sim.extSw[1] && sim.lineOn[T.line.L_GPU] && Math.abs(V('MAIN_BUS_1') - 28) < 0.1);
L['L:DO328_GSE_GPU'] = 0; run(2);
check('GPU gone, sim source available: switches over to the sim source (switch on, L_GPU open), buses stay at 28 V', sim.extSw[1] && !sim.lineOn[T.line.L_GPU] && Math.abs(V('MAIN_BUS_1') - 28) < 0.1);
sim.extDcAvail = false; run(2);
check('no source at all: EPR opens, EXT ON out, batteries back on the main buses', !sim.lineOn[T.line.L_EPR] && L['L:DO328_LT_EXT_DC_ON'] === 0 && sim.lineOn[T.line.L_BATRLY_1] && dc('MAIN_BUS_1'));
L['L:DO328_GSE_GPU'] = 1; sim.onGround = false; run(1);
check('airborne with the GPU L:var set: no EXT power (ground only)', !sim.lineOn[T.line.L_GPU] && !sim.lineOn[T.line.L_EPR] && L['L:DO328_LT_EXT_DC_AVAIL'] === 0);
sim.onGround = true; L['L:DO328_GSE_GPU'] = 0;

scene('14. v1.99GA our GPU AC output (the sim offers no AC power), then GSX\'s GPU through the handler L:var');
on('EXT_DC', 0); on('EXT_AC', 0); on('INV_1'); on('INV_2'); sim.extDcAvail = false; sim.extAcAvail = false; L['L:DO328_GSE_GPU'] = 1; run(2);
check('GPU parked, EXT DC not on: EXT AC AVAIL dark (AC only after the DC GPU is on, TMJ 11.2), AC cable line closed', L['L:DO328_LT_EXT_AC_AVAIL'] === 0 && sim.lineOn[T.line.L_GPU_AC] && V('EXT_AC_BUS') > 98);
on('EXT_DC'); run(2);
check('EXT DC on: EXT AC AVAIL lit', L['L:DO328_LT_EXT_DC_ON'] === 1 && L['L:DO328_LT_EXT_AC_AVAIL'] === 1);
on('EXT_AC'); run(2);
check('EXT AC on: AC BUS 1 + 2 at 115 V from our GPU (AC tie closed), EXT AC ON lit, AVAIL out', ac('AC_BUS_1') && ac('AC_BUS_2') && sim.lineOn[T.line.L_EXT_AC] && sim.lineOn[T.line.L_AC_TIE] &&
      L['L:DO328_LT_EXT_AC_ON'] === 1 && L['L:DO328_LT_EXT_AC_AVAIL'] === 0);
check('EXT AC on: the sim AC external power switch stays OFF', !sim.extSw[2]);
check('EXT AC on: TRU / HYD pump power from the AC buses', V('HYD_A_PWR') > 98 && V('HYD_B_PWR') > 98);
on('EXT_DC', 0); run(2);
check('EXT DC off: EXT AC drops too (AC GPU only with the DC GPU on)', !sim.lineOn[T.line.L_EXT_AC] && !ac('AC_BUS_1'));
on('EXT_AC', 0); L['L:DO328_GSE_GPU'] = 0; L['L:DO328_GSX_GPU'] = 1; run(1);
check('GSX GPU (handler L:var), our cart off: EXT DC AVAIL lit, both GPU lines closed', L['L:DO328_LT_EXT_DC_AVAIL'] === 1 && sim.lineOn[T.line.L_GPU] && sim.lineOn[T.line.L_GPU_AC]);
on('EXT_DC'); on('EXT_AC'); run(3);
check('GSX GPU: DC + AC external power in use, main buses 28 V, AC buses 115 V', Math.abs(V('MAIN_BUS_1') - 28) < 0.1 && ac('AC_BUS_1') && ac('AC_BUS_2'));
L['L:DO328_GSX_GPU'] = 0; run(2);
check('GSX GPU removed: EXT DC / AC drop, batteries back', !sim.lineOn[T.line.L_EPR] && !sim.lineOn[T.line.L_EXT_AC] && sim.lineOn[T.line.L_BATRLY_1]);
on('EXT_DC', 0); on('EXT_AC', 0);

scene('15. v1.99R spawn running-configuration window vs the sim\'s game state (the author 2026-11-24: "the overhead panel is in a cold and dark config but the engines are running")');
{
  const ohKeys = ['BAT_1', 'BAT_2', 'NONESS_1', 'NONESS_2', 'ALT_LH', 'ALT_RH', 'INV_1', 'INV_2'];
  const reset = (): void => { for (const k of ohKeys) { on(k, 0); } on('EXT_DC', 0); on('EXT_AC', 0); sim.extDcAvail = false; };
  const runOh = (lg: ElecLogic, secs: number, gs: number, n2: number): void => { sim.n2 = [n2, n2]; for (let t = 0; t < secs * 10; t++) { solve(); lg.update(0, gs); clock += 100; } };
  const set = (): boolean => ohKeys.every(k => L['L:DO328_OH_' + k] === 1), none = (): boolean => ohKeys.every(k => !L['L:DO328_OH_' + k]);
  reset(); let lg = new ElecLogic();
  runOh(lg, 30, 2, 11); const early = none(); runOh(lg, 3, 3, 58);
  check('briefing 30 s (engines stopped), then in game with the engines running: flight configuration set (was: window gone at 20 s)', early && set());
  reset(); lg = new ElecLogic();
  runOh(lg, 10, 2, 57); runOh(lg, 4, 2, 0); runOh(lg, 30, 3, 0);
  check('running-engine transient while the sim is still placing the aircraft, then cold & dark in game: stays cold & dark', none());
  runOh(lg, 30, 3, 58);
  check('... the pilot starts the engines later: the overhead is not touched (window closed 20 s after in game)', none());
  reset(); lg = new ElecLogic();
  runOh(lg, 25, 3, 0); runOh(lg, 3, 3, 58);
  check('no game state info (3 throughout), engines only after 25 s: window closed as before', none());
  reset(); sim.n2 = [0, 0];
}

console.log('\nbuses at end:', live());
console.log(fails ? `\n${fails} FAILED` : '\nALL PASSED');
process.exit(fails ? 1 : 0);
