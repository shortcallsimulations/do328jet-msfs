// v1.99F wing flex smoothness bench: the clip frame as the sim would draw it at 60 fps.
//   OLD = v1.10 law in the 10 Hz block, frame held between writes.  NEW = v1.99F law every gauge frame (60 / 30 / 20 Hz gauge rates =
//   glass-cockpit refresh high / medium / low, ESTIMATED) + the Exterior.xml extrapolation frame + V x (simtime - T), capped.
// Reference = the same 2nd-order model integrated finely at 1 kHz with the raw input.  Scenarios: light turbulence (nz noise + 1.7 Hz),
// a 1.3 g pull-up, and a touchdown (1.4 g spike, SIM ON GROUND 0 -> 1).
const store: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string, _u: string) => store[n] ?? 0, SetSimVarValue: (n: string, _u: string, v: number) => { store[n] = v; } };
import { WingFlexLogic, WFLEX_X_CAP } from '../ts/src/systems/WingFlexLogic';
import { WingFlexLogicPre } from './_WingFlexLogic_pre';
const KG = 0.45359237;
let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 - 0.5; };
type Sc = { name: string; nz: (t: number) => number; gnd: (t: number) => boolean; ias: (t: number) => number };
const noise: number[] = []; for (let i = 0; i < 6000; i++) noise.push(rnd());
const SC: Sc[] = [
  { name: 'turbulence', nz: t => 1 + 0.12 * Math.sin(2 * Math.PI * 1.7 * t) + 0.10 * noise[Math.floor(t * 60) % 6000], gnd: () => false, ias: () => 220 },
  { name: 'pull-up 1.3 g', nz: t => (t > 0.5 && t < 2.5 ? 1.3 : 1.0), gnd: () => false, ias: () => 200 },
  { name: 'touchdown', nz: t => (t > 1.0 && t < 1.25 ? 1.45 : 1.0), gnd: t => t > 1.0, ias: t => 115 - 3 * t } ];
function setIn(s: Sc, t: number): void {
  store['A:G FORCE'] = s.nz(t); store['A:TOTAL WEIGHT'] = 14000 / KG; store['A:FUEL TOTAL QUANTITY WEIGHT'] = 2000 / KG;
  store['A:SIM ON GROUND'] = s.gnd(t) ? 1 : 0; store['A:AIRSPEED INDICATED'] = s.ias(t); store['E:SIMULATION TIME'] = 100 + t;
}
const T_END = 4, FPS = 60, out: any = {};
for (const s of SC) {
  const res: any = { };
  // reference: v1.10 law integrated at 1 kHz on the raw input (what a perfectly smooth renderer of the OLD physics would show)
  { const L = new WingFlexLogicPre(); const ref: number[] = []; setIn(s, 0); L.update(1000);
    for (let k = 1; k <= T_END * 1000; k++) { setIn(s, k / 1000); L.update(1000 + k); if (k % (1000 / FPS) < 1) ref.push(store['L:DO328_WFLEX_L']); } res.ref = ref; }
  // OLD: 10 Hz writes, held
  { const L = new WingFlexLogicPre(); const fr: number[] = []; setIn(s, 0); L.update(1000); let lastW = 0;
    for (let i = 1; i <= T_END * FPS; i++) { const t = i / FPS; setIn(s, t); if (t - lastW >= 0.1 - 1e-9) { lastW = t; L.update(1000 + t * 1000); } fr.push(store['L:DO328_WFLEX_L']); } res.old = fr; }
  // NEW at gauge rates 60 / 30 / 20 Hz with the XML extrapolation
  for (const gHz of [60, 30, 20]) {
    const L = new WingFlexLogic(); const fr: number[] = []; setIn(s, 0); L.update(1000); let lastW = 0;
    for (let i = 1; i <= T_END * FPS; i++) {
      const t = i / FPS; setIn(s, t); if (t - lastW >= 1 / gHz - 1e-9) { lastW = t; L.update(1000 + t * 1000); }
      const f = store['L:DO328_WFLEX_L'], v = store['L:DO328_WFLEX_V'], T = store['L:DO328_WFLEX_T'];
      const x = Math.min(WFLEX_X_CAP, Math.max(0, store['E:SIMULATION TIME'] - T));      // = the Exterior.xml ANIM_CODE
      fr.push(f < 0.001 ? 50 : Math.min(100, Math.max(0.01, f + v * x)));
    }
    res['new' + gHz] = fr;
  }
  // metrics: frames per rendered frame with no motion, biggest single-frame jump (mm of tip travel), rms vs the reference (mm)
  const mm = (fr: number) => (fr - 50) / 50 * 400;
  const met = (fr: number[]) => { let still = 0, jump = 0; for (let i = 1; i < fr.length; i++) { const d = Math.abs(mm(fr[i]) - mm(fr[i - 1])); if (d < 0.05) still++; jump = Math.max(jump, d); }
    const rms = Math.sqrt(fr.reduce((a, f, i) => a + Math.pow(mm(f) - mm(res.ref[i] ?? f), 2), 0) / fr.length); return { still_pct: Math.round(still / (fr.length - 1) * 100), max_jump_mm: Math.round(jump * 10) / 10, rms_mm: Math.round(rms * 10) / 10 }; };
  out[s.name] = { old: met(res.old), new60: met(res.new60), new30: met(res.new30), new20: met(res.new20) };
  out[s.name + '_series'] = { old: res.old.map(mm), new30: res.new30.map(mm), ref: res.ref.map(mm) };
}
require('fs').writeFileSync('/tmp/claude-0/wflex_smooth.json', JSON.stringify(out));
for (const s of SC) console.log(s.name, JSON.stringify(out[s.name]));
