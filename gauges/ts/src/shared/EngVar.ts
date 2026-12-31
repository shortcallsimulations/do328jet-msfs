/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - engine-to-engine variation of the indications (v0.21, 2026-10-07, the author: "random variation between engine values to
// simulate two individual engines instead of exact duplicates of each other").  The sim runs both engines from one engines.cfg, so
// every reading was identical.  Each engine gets a "personality" (fixed offsets, drawn once per flight) plus a slow, small wander;
// the EICAS, the MFD ENGINE / FUEL pages and the vibration model all apply the same numbers (deterministic from a per-flight seed in
// L:DO328_ENG_SEED, written by the systems host; a fixed seed until it appears).  Bands ESTIMATED from typical twin-engine
// spreads - displayed values only: thrust, fuel burn and the sim's engine model are unchanged.
//   N1 +-0.3 %, N2 +-0.4 %, ITT +-8 C (idle) growing to +-20 C at full power, FF +-2.5 %, oil temp +-5 C, oil press +-4 psi,
//   vibration base 0.10-0.22 in/s and slope 0.25-0.45 in/s per 100 % N1; wander: ITT +-1.5 C, FF +-0.6 %, N1 / N2 +-0.05 %
//   (periods 17-41 s).  Offsets fade in with N2 from 20 % to 60 % (no offsets on a stopped engine).
export const ENG_SEED = 'L:DO328_ENG_SEED';

export interface EngPersonality { n1: number; n2: number; itt0: number; itt1: number; ff: number; oilT: number; oilP: number; vib0: number; vib1: number; ph: number[] }
export interface EngRaw { n1: number; n2: number; itt: number; ff: number; oilT: number; oilP: number }

/** mulberry32 */
function rng(seed: number): () => number {
  let a = Math.floor(seed * 4294967296) >>> 0;
  return (): number => {
    a = (a + 0x6D2B79F5) >>> 0; let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

let cache: { seed: number; p: [EngPersonality, EngPersonality] } | null = null;

/** the two engines' personalities for the current flight */
export function personalities(): [EngPersonality, EngPersonality] {
  let seed = SimVar.GetSimVarValue(ENG_SEED, 'number') as number;
  if (!(seed > 0 && seed < 1)) { seed = 0.6180339; }
  if (cache && cache.seed === seed) { return cache.p; }
  const r = rng(seed), u = (b: number): number => (r() * 2 - 1) * b;
  const mk = (): EngPersonality => ({
    n1: u(0.3), n2: u(0.4), itt0: u(8), itt1: u(12), ff: u(0.025), oilT: u(5), oilP: u(4),
    vib0: 0.10 + r() * 0.12, vib1: 0.25 + r() * 0.20, ph: [r() * 6.283, r() * 6.283, r() * 6.283],
  });
  const p: [EngPersonality, EngPersonality] = [mk(), mk()];
  cache = { seed, p };
  return p;
}

/** displayed values of engine i (0 LH, 1 RH) from the raw sim values */
export function engAdjust(i: number, raw: EngRaw): EngRaw {
  const p = personalities()[i];
  const t = SimVar.GetSimVarValue('E:ABSOLUTE TIME', 'seconds') as number || 0;
  const run = Math.max(0, Math.min(1, (raw.n2 - 20) / 40));
  if (run <= 0) { return raw; }
  const pw = Math.max(0, Math.min(1, (raw.n2 - 57) / 43));             // 0 at ground idle .. 1 at 100 % N2
  const w = (k: number, per: number): number => Math.sin(6.2832 * t / per + p.ph[k]);
  const per = i === 0 ? [17, 29, 41] : [19, 31, 37];
  return {
    n1: raw.n1 + run * (p.n1 + 0.05 * w(0, per[0])),
    n2: raw.n2 + run * (p.n2 + 0.05 * w(1, per[1])),
    itt: raw.itt + run * (p.itt0 + p.itt1 * pw + 1.5 * w(2, per[2])),
    ff: raw.ff * (1 + run * (p.ff + 0.006 * w(0, per[2]))),
    oilT: raw.oilT + run * p.oilT,
    oilP: raw.oilP + run * p.oilP,
  };
}
