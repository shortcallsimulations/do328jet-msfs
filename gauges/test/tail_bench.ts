// v1.54 TAIL # / FLT ID: sim default, pilot override, packing for the MFD (node, no sim)
import { Perf } from '../ts/src/fms/core/Perf';
import { cleanTail, packTail, unpackTail, packTail2, unpackTail2 } from '../ts/src/fms/core/Format';
let fail = 0; const ok = (c: boolean, m: string): void => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) { fail++; } };
const p = new Perf(false);
ok(p.tailId() === '', 'no sim tail, no entry -> blank');
p.simTail = cleanTail('n123az'); ok(p.tailId() === 'N123AZ', 'sim ATC ID is the default (upper case)');
p.tail = 'D-CSCS'; ok(p.tailId() === 'D-CSCS', 'pilot entry overrides');
p.tail = ''; ok(p.tailId() === 'N123AZ', 'DELETE -> back to the sim tail');
ok(cleanTail('ASX GS 1234') === 'ASXGS12', 'clean: spaces dropped, 7 chars');
for (const t of ['D-CSCS', 'N123AZ', 'ABCDEFG', '9-Z', '']) { const v = packTail(t); ok(unpackTail(v) === t && Number.isSafeInteger(v), `pack/unpack '${t}' (${v})`); }
// v1.89: the sim drops L:var writes >= 2^32 - 1 (live test 2026-11-17) - the single-variable pack failed for every tail starting with a letter
const simL = (v: number): number => (v >= 4294967295 ? 0 : v);
ok(simL(packTail('N328SC')) === 0, 'v1.89 the old single L:var for N328SC is lost by the sim (the KDCA flight: MFD showed the ATC ID)');
for (const t of ['N328SC', 'D-CSCS', 'N123AZ', 'ABCDEFG', 'ZZZZZZZ', '---9-Z', '9-Z', 'N1', '']) {
  const [a, b] = packTail2(t); ok(a < 4294967295 && b < 4294967295 && unpackTail2(simL(a), simL(b)) === t, `v1.89 two L:vars survive the sim: '${t}' (${a}, ${b})`);
}
ok(unpackTail2(0, 0) === '', 'v1.89 both 0 (FMS off) -> blank, the MFD falls back to the sim ATC ID');
p.bow = 20000; p.cargo = 0; p.pax = 0; p.initCrz = 25000; p.tail = ''; p.simTail = '';
ok(!p.complete(), 'PERF INIT incomplete without any tail'); p.simTail = 'N123AZ'; ok(p.complete(), 'complete with the sim tail only');
console.log(fail ? `${fail} FAIL` : 'ALL PASS');
