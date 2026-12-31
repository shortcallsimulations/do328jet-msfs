// v1.99Q maintenance-panel smoothness bench (the author 2026-11-24: "cowl opening animation is extremely choppy"): the LH cowl clip frame as the
// sim draws it at 60 fps.  OLD = v0.56 ramp inside the systems host's 10 Hz block, frame held between writes.  NEW = update() at 10 Hz +
// fast() at 60 / 30 / 20 Hz gauge rates (glass-cockpit refresh high / medium / low, ESTIMATED) + the Exterior.xml extrapolation
// pos + V x clamp(simtime - T, 0, 0.3).  Checks: frozen render frames while moving, biggest one-frame step, end positions, P2 bay
// visibility (pos > 0) agrees with the drawn door at the ends, close-on-block still works.
const store: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string, _u: string) => store[n] ?? 0, SetSimVarValue: (n: string, _u: string, v: number) => { store[n] = v; } };
import { MxLogic, MX_T, mxRateVar } from '../ts/src/systems/MxLogic';
import { MxLogicPre } from './_MxLogic_pre';
const POS = 'L:DO328_COWL_POS_L', CMD = 'L:DO328_MX_COWL_L', FPS = 60, CAP = 0.3;
let fails = 0; const check = (n: string, ok: boolean, info = '') => { console.log(`${ok ? 'PASS' : 'FAIL'} ${n}${info ? ' - ' + info : ''}`); if (!ok) fails++; };
function ground(): void { store['SIM ON GROUND'] = 1; store['A:SIM ON GROUND'] = 1; store['GROUND VELOCITY'] = 0; }
function run(kind: string, gHz: number): number[] {
  for (const k of Object.keys(store)) delete store[k]; ground();
  const L: any = kind === 'old' ? new MxLogicPre() : new MxLogic(); const fr: number[] = [];
  let lastU = -1, lastF = -1;
  for (let i = 0; i <= 32 * FPS; i++) {
    const t = i / FPS; store['E:SIMULATION TIME'] = 500 + t;
    if (i === FPS) store[CMD] = 1;                    // open at 1 s
    if (i === 16 * FPS) store[CMD] = 0;               // close at 16 s
    if (t - lastU >= 0.1 - 1e-9) { lastU = t; L.update(1000 + t * 1000); }
    if (kind === 'new' && t - lastF >= 1 / gHz - 1e-9) { lastF = t; L.fast(1000 + t * 1000); }
    const p = store[POS] || 0;
    if (kind === 'old') { fr.push(p); continue; }
    const v = store[mxRateVar(POS)] || 0, T = store[MX_T] || 0, x = Math.min(CAP, Math.max(0, store['E:SIMULATION TIME'] - T));
    fr.push(Math.min(100, Math.max(0, p + v * x)));
  }
  return fr;
}
function stats(fr: number[]): { frozen: number; maxStep: number; moving: number; big: number } {
  let frozen = 0, moving = 0, maxStep = 0, big = 0;
  for (let i = 1; i < fr.length; i++) {
    const d = Math.abs(fr[i] - fr[i - 1]); const inMove = (fr[i] > 0 && fr[i] < 100) || (fr[i - 1] > 0 && fr[i - 1] < 100);
    if (!inMove) continue; moving++; if (d < 1e-6) frozen++; maxStep = Math.max(maxStep, d); if (d > 0.2) big++;
  }
  return { frozen: frozen / Math.max(1, moving), maxStep, moving, big };
}
const R: any = {};
const o = stats(run('old', 10)); R.old = o; console.log('OLD 10 Hz block:', JSON.stringify(o));
for (const g of [60, 30, 20]) { const fr = run('new', g); const s = stats(fr); R['new' + g] = s; console.log(`NEW gauge ${g} Hz:`, JSON.stringify(s), 'end open', fr[15 * FPS].toFixed(2), 'end shut', fr[31 * FPS].toFixed(2));
  check(`gauge ${g} Hz: open reaches 100`, Math.abs(fr[15 * FPS] - 100) < 1e-6); check(`gauge ${g} Hz: shuts to 0`, Math.abs(fr[31 * FPS]) < 1e-6);
  check(`gauge ${g} Hz: frozen frames while moving < 5 %`, s.frozen < 0.05, (100 * s.frozen).toFixed(1) + ' %');
  check(`gauge ${g} Hz: steady one-frame step <= 0.2 clip frames (cowl 0.2 deg / frame at 60 fps); bigger only at the 2 starts (one gauge interval)`, s.big <= 2, `${s.big} frames > 0.2, max ${s.maxStep.toFixed(3)}`); }
check('old law reproduced as choppy (> 50 % frozen frames)', o.frozen > 0.5, (100 * o.frozen).toFixed(0) + ' %');
// rate goes to 0 when stopped (the XML adds nothing at rest) + a DevMode position set by hand stays
{ for (const k of Object.keys(store)) delete store[k]; ground(); const L = new MxLogic(); store['E:SIMULATION TIME'] = 10;
  L.update(0); L.fast(0); store[POS] = 37; for (let i = 1; i < 30; i++) { store['E:SIMULATION TIME'] = 10 + i / 60; if (i % 6 === 0) L.update(i * 16.7); L.fast(i * 16.7); }
  check('hand-set position stays (no command change)', store[POS] === 37, String(store[POS])); check('rate 0 at rest', (store[mxRateVar(POS)] || 0) === 0); }
// blocked: engine starter on with the cowl open -> command cleared, cowl closes
{ for (const k of Object.keys(store)) delete store[k]; ground(); const L = new MxLogic(); L.update(0); L.fast(0); store[CMD] = 1;
  for (let i = 1; i < 15 * 60; i++) { store['E:SIMULATION TIME'] = i / 60; if (i % 6 === 0) L.update(i * 16.7); L.fast(i * 16.7); }
  const open = store[POS]; store['GENERAL ENG STARTER:1'] = 1;
  for (let i = 15 * 60; i < 30 * 60; i++) { store['E:SIMULATION TIME'] = i / 60; if (i % 6 === 0) L.update(i * 16.7); L.fast(i * 16.7); }
  check('engine start closes an open cowl', open === 100 && store[POS] === 0 && store[CMD] === 0, `open ${open} -> ${store[POS]}, cmd ${store[CMD]}`); }
console.log(fails ? `${fails} FAIL` : 'ALL PASS'); console.log('JSON ' + JSON.stringify(R));
