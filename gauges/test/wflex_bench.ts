// v1.10 wing flex bench: WingFlexLogic.ts vs the Python reference model (flex_model.py) - static targets + a 60 Hz step response
const store: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string, _u: string) => store[n] ?? 0, SetSimVarValue: (n: string, _u: string, v: number) => { store[n] = v; } };
import { WingFlexLogic } from '../ts/src/systems/WingFlexLogic';
const KG = 0.45359237;
const out: any = { targets: {}, step: [] };
const cases: [string, number, number, number, boolean, number][] = [['ground full fuel', 1, 15000, 3400, true, 0], ['ground half', 1, 13500, 1700, true, 0],
  ['rotation 120kt', 1, 15000, 3400, true, 120], ['cruise', 1, 13500, 2000, false, 250], ['1.5g', 1.5, 13500, 2000, false, 250], ['2.5g', 2.5, 13500, 2000, false, 250]];
for (const [n, nz, w, f, g, ias] of cases) out.targets[n] = Math.round(WingFlexLogic.target(nz, w, f, g, ias) * 10000) / 10000;
const L = new WingFlexLogic();
const set = (nz: number) => { store['A:G FORCE'] = nz; store['A:TOTAL WEIGHT'] = 13500 / KG; store['A:FUEL TOTAL QUANTITY WEIGHT'] = 2000 / KG; store['A:SIM ON GROUND'] = 0; store['A:AIRSPEED INDICATED'] = 250; };
set(1.0); let t = 1000; L.update(t);
for (let i = 1; i <= 120; i++) { set(i >= 6 ? 1.5 : 1.0); t += 1000 / 60; L.update(t); if (i % 6 === 0) out.step.push([i, store['L:DO328_WFLEX_D_MM'], Math.round(store['L:DO328_WFLEX_L'] * 100) / 100]); }
store['L:DO328_WFLEX_GAIN'] = 2; t += 2000; L.update(t); out.gain2_snap_mm = store['L:DO328_WFLEX_D_MM'];
console.log(JSON.stringify(out));
