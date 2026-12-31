// v0.90 VSD altitude band bench (the author 2026-10-20 FL340: 'VSD sometimes jumps around ... look at the FO side MFD').
// MapPage.profBand: the band must not move with a few feet of altitude jitter at a whole-thousand level, and still follows climbs,
// descents and new constraints.  Run: esbuild --bundle --platform=node test/vsd_band_bench.ts --outfile=<out>.js && node <out>.js
import { MapPage } from '../ts/src/du/MapPage';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
type B = { lo: number; hi: number } | null;
/** the band before v0.90 (re-quantised every frame) */
function old(lo0: number, hi0: number): { lo: number; hi: number } {
  let lo = Math.floor((lo0 - 1000) / 1000) * 1000, hi = Math.ceil((hi0 + 1000) / 1000) * 1000;
  if (hi - lo < 4000) { const m = (hi + lo) / 2; lo = m - 2000; hi = m + 2000; }
  return { lo, hi };
}
/** run a sequence of [lo0, hi0] frames; count band changes (old / new) and check every value stays inside the new band */
function run(name: string, frames: [number, number][]): { o: number; n: number; inside: boolean } {
  let b: B = null, ob: B = null, n = 0, o = 0, inside = true;
  for (const [lo0, hi0] of frames) {
    const nb = MapPage.profBand(b, lo0, hi0); if (b && (nb.lo !== b.lo || nb.hi !== b.hi)) { n++; } b = nb;
    const q = old(lo0, hi0); if (ob && (q.lo !== ob.lo || q.hi !== ob.hi)) { o++; } ob = q;
    if (lo0 < b.lo + 200 || hi0 > b.hi - 200) { inside = false; }
  }
  console.log(`     ${name}: band changes old ${o}, new ${n}; final ${b!.lo}-${b!.hi}`);
  return { o, n, inside };
}
// 1. FL340 level at the preselector, altitude jitter +-25 ft (FO side, 25 NM range: only level fixes in range)
const lvl: [number, number][] = [];
for (let i = 0; i < 600; i++) { const a = 34000 + 25 * Math.sin(i * 0.37) + (i % 7 - 3) * 3; lvl.push([Math.min(a, 34000), Math.max(a, 34000)]); }
let b0: { lo: number; hi: number };
let r = run('FL340 jitter (FO)', lvl);
check(r.o > 50 && r.n === 0 && r.inside, 'level at a whole thousand: the old band jumped, the new one stays put');
b0 = MapPage.profBand(null, 33985, 34000);
check(b0.lo === 32000 && b0.hi === 36000, `level 15 ft low: centred band ${b0.lo}-${b0.hi}`);
// 2. captain side, long range: constraints down to 10000 in range
const cpt = lvl.map(([lo, hi]) => [Math.min(lo, 10000), hi] as [number, number]);
r = run('FL340 jitter (CPT, constraints to 10000)', cpt);
check(r.o > 50 && r.n === 0 && r.inside, 'long range: the top no longer flips 35000 / 36000');
// 3. climb 10000 -> 34000 at 2000 fpm, preselector 34000, 10 frames/s
const clb: [number, number][] = [];
for (let t = 0; t <= 720; t += 0.1) { const a = Math.min(34000, 10000 + 2000 * t / 60); clb.push([a, 34000]); }
r = run('climb FL100 -> FL340', clb);
check(r.inside && r.n < r.o && r.n <= 12, `climb: the aircraft stays inside, fewer rescales (${r.n} vs ${r.o})`);
// 4. descent 34000 -> 10000 at -2000 fpm, preselector 10000
const des: [number, number][] = [];
for (let t = 0; t <= 720; t += 0.1) { const a = Math.max(10000, 34000 - 2000 * t / 60); des.push([10000, a]); }
r = run('descent FL340 -> FL100', des);
check(r.inside && r.n < r.o && r.n <= 12, `descent: inside, fewer rescales (${r.n} vs ${r.o})`);
// 5. preselector reset 34000 -> 24000 while level: the band takes it in at once
let b = MapPage.profBand(null, 34000, 34000); b = MapPage.profBand(b, 24000, 34000);
check(b.lo <= 23000 && b.hi >= 35000, `new lower preselector: band ${b.lo}-${b.hi} covers it`);
// 6. then back to 34000: the band shrinks again (not left 3x too big)
for (let i = 0; i < 3; i++) { b = MapPage.profBand(b, 34000, 34000); }
check(b.hi - b.lo <= 5000, `preselector back to 34000: band ${b.lo}-${b.hi}`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }
