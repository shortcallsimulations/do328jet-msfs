// v0.84 LNAV capture bench (KCVG-KCLE 2026-10-19: 'a bit of hunting after that turn' / 'hunting a little bit on my direct to').
// Closed loop on a straight (great-circle) leg: Guidance.interceptAngle -> course to steer (LNavComputer) -> bank = 1.25 x track error
// capped at 25 deg (LNavRollSteerComputer) -> ApLogic 3 deg/s rate limit -> the sim's bank hold (first-order lag + transport delay)
// -> track -> cross-track.  Bank hold: 'real' (default) = ApLogic bankLead + the fitted sim bank hold (2nd order wn 0.45, zeta 0.6,
// BankLead.ts, max 27); lagS > 0 on the command line = a first-order lag + delay instead (robustness).  Recorder (mode 0 = the SDK GA law): #25 BONLE GS 320 XTK 0.55 -> -0.32 -> +0.11 NM, #29 direct-to GS 395
// 0.41 -> -0.31 -> +0.11 NM, ~70 s period.
//   node fms_build.mjs lnav_capture_bench.ts lnav_capture_bench.js && node lnav_capture_bench.js [mode] [tauMin] [tauK] [lagS] [delayS] [v]
import './sim_shim';
import { Guidance } from '../ts/src/fms/core/Guidance';
import { bankLead } from '../ts/src/shared/BankLead';

const argMode = process.argv[2], LAG = +(process.argv[5] || 0), DLY = +(process.argv[6] || 0.4), VERB = process.argv[7] === 'v';
if (process.argv[3]) { Guidance.TAU_MIN = +process.argv[3]; }
if (process.argv[4]) { Guidance.TAU_K = +process.argv[4]; }

interface Sc { name: string; gs: number; x0: number; psi0: number; t: number }
// x: NM right of the leg; psi: track - DTK, deg (+ right)
const SC: Sc[] = [
  { name: 'BONLE-like 0.55 NM parallel, GS 320', gs: 320, x0: 0.55, psi0: 0, t: 400 },
  { name: 'DTO turn 60 deg, GS 395', gs: 395, x0: 0, psi0: 60, t: 400 },
  { name: 'flyover 90 deg, GS 320', gs: 320, x0: 0, psi0: 90, t: 400 },
  { name: 'intercept 45 from 3 NM, GS 400', gs: 400, x0: -3, psi0: 45, t: 500 },
  { name: 'intercept 45 from 3 NM, GS 320', gs: 320, x0: -3, psi0: 45, t: 500 },
  { name: 'intercept 45 from 3 NM, GS 160', gs: 160, x0: -3, psi0: 45, t: 600 },
  { name: 'intercept 90 from 2 NM, GS 250', gs: 250, x0: -2, psi0: 90, t: 500 },
  { name: 'parallel 1.0 NM, GS 250', gs: 250, x0: 1.0, psi0: 0, t: 500 },
  { name: 'parallel 0.3 NM, GS 160', gs: 160, x0: 0.3, psi0: 0, t: 400 },
  { name: 'parallel 0.15 NM, GS 140', gs: 140, x0: 0.15, psi0: 0, t: 300 },
];

function run(sc: Sc): { over: number; zc: number; settle: number; t05: number; maxBank: number; peaks: number[] } {
  const dt = 0.05, V = sc.gs * 0.514444, vNm = sc.gs / 3600;
  let x = sc.x0, psi = sc.psi0, ref = 0, bank = 0, bRate = 0; const buf: number[] = []; const nd = Math.max(1, Math.round(DLY / dt));
  let zc = 0, lastSign = Math.sign(x), maxBank = 0, settle = 0, t05 = -1, over = 0; const peaks: number[] = []; let pk = 0, crossed = false;
  for (let t = 0; t < sc.t; t += dt) {
    // LNavComputer: course to steer = DTK -/+ intercept (xtk > 0 = right -> steer left)
    const a = Guidance.interceptAngle(x, sc.gs, 45, psi);
    const cts = x < 0 ? a : -a;                                   // relative to DTK
    let diff = cts - psi; diff = ((diff + 540) % 360) - 180;       // + = turn right
    const cmd = Math.max(-25, Math.min(25, 1.25 * diff));          // + = right bank here
    // ApLogic: 3 deg/s rate limit on the bank hold reference
    const prev = ref; ref += Math.max(-3 * dt, Math.min(3 * dt, cmd - ref));
    if (LAG > 0) { buf.push(ref); const refD = buf.length > nd ? buf.shift()! : 0; bank += (refD - bank) * Math.min(1, dt / LAG); }
    else {
      const r = Math.max(-27, Math.min(27, bankLead(ref, prev, dt, bank, 25)));
      const acc = 0.45 * 0.45 * (r - bank) - 2 * 0.6 * 0.45 * bRate; bRate += acc * dt; bank += bRate * dt;
    }
    maxBank = Math.max(maxBank, Math.abs(bank));
    psi += 9.80665 * Math.tan(bank * Math.PI / 180) / V * 180 / Math.PI * dt;
    x += vNm * Math.sin(psi * Math.PI / 180) * dt;
    const s = Math.sign(x);
    if (s !== 0 && s !== lastSign && lastSign !== 0) { zc++; if (crossed) { peaks.push(pk); } pk = 0; crossed = true; }
    if (s !== 0) { lastSign = s; }
    if (crossed && Math.abs(x) > Math.abs(pk)) { pk = x; }
    if (crossed) { over = Math.max(over, Math.abs(x)); }
    if (Math.abs(x) > 0.05) { settle = t; }
    if (t05 < 0 && Math.abs(x) < 0.05 && Math.abs(psi) < 3) { t05 = t; }
    if (VERB && Math.round(t / dt) % Math.round(5 / dt) === 0) { console.log(`  t=${t.toFixed(0)} x=${x.toFixed(3)} psi=${psi.toFixed(1)} a=${a.toFixed(1)} bank=${bank.toFixed(1)}`); }
  }
  if (crossed && pk) { peaks.push(pk); }
  return { over, zc, settle, t05, maxBank, peaks };
}

const modes = argMode === undefined ? [0, 1, 2] : [+argMode];
if (process.argv[8]) { Guidance.TD_K = +process.argv[8]; }
const res: Record<number, ReturnType<typeof run>[]> = {};
let worst = 0;
const def = Guidance.INTERCEPT_MODE;
for (const m of modes) {
  Guidance.INTERCEPT_MODE = m; res[m] = [];
  console.log(`== mode ${m}  TAU_MIN ${Guidance.TAU_MIN} TAU_K ${Guidance.TAU_K} TD_K ${Guidance.TD_K}  ${LAG > 0 ? `lag ${LAG}s delay ${DLY}s` : 'fitted sim bank hold + bankLead'}`);
  for (const sc of SC) {
    const r = run(sc); res[m].push(r);
    const ang = [0.1, 0.3, 1, 3].map(v => Guidance.interceptAngle(v, sc.gs).toFixed(1)).join('/');
    console.log(`${sc.name.padEnd(38)} overshoot ${r.over.toFixed(3)} NM  crossings ${r.zc}  settled(<0.05) ${r.settle.toFixed(0)} s  peaks ${r.peaks.slice(0, 4).map(p => p.toFixed(2)).join(' ')}  maxBank ${r.maxBank.toFixed(0)}  icpt(0.1/0.3/1/3 NM) ${ang}`);
    if (m === Math.max(...modes)) { worst = Math.max(worst, r.over); }
  }
}
Guidance.INTERCEPT_MODE = def;
if (modes.some(m => m > 0)) { console.log(`WORST mode-${Math.max(...modes)} overshoot ${worst.toFixed(3)} NM`); }
if (argMode === undefined && !process.argv[3] && LAG === 0) {
  let fails = 0;
  const check = (n: string, ok: boolean, d: string): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${n} - ${d}`); if (!ok) { fails++; } };
  const b0 = res[0][0];
  check('mode 0 (SDK law) reproduces the BONLE capture (recorder 0.55 -> -0.32 -> +0.11 NM)', b0.peaks.length >= 2 && b0.peaks[0] < -0.25 && b0.peaks[0] > -0.40 && b0.peaks[1] > 0.04 && b0.peaks[1] < 0.15, b0.peaks.slice(0, 3).map(p => p.toFixed(2)).join(' '));
  const geo = (k: number): boolean => SC[k].name.startsWith('intercept 90');
  const w2 = res[def].map((r, k) => geo(k) ? 0 : r.over);
  check(`mode ${def} (default): overshoot <= 0.05 NM on every capture (90 deg from 2 NM: geometry)`, Math.max(...w2) <= 0.05, Math.max(...w2).toFixed(3) + ' NM');
  check(`mode ${def}: settles no later than the SDK law (+15 s), every case`, res[def].every((r, k) => r.settle <= res[0][k].settle + 15), res[def].map((r, k) => `${r.settle.toFixed(0)}/${res[0][k].settle.toFixed(0)}`).join(' '));
  check(`mode ${def}: low-speed captures (<= 160 kt) as quick as before (+15 s)`, SC.every((s, k) => s.gs > 160 || res[def][k].settle <= res[0][k].settle + 15), SC.map((s, k) => s.gs <= 160 ? `${res[def][k].settle.toFixed(0)}/${res[0][k].settle.toFixed(0)}` : '').filter(Boolean).join(' '));
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
}
