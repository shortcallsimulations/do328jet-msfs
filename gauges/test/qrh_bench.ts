// Offline test of the v0.46 QRH data and checklist logic (efb/qrh/model.ts, data from qrh/src/*.qrh).
// Run: esbuild --bundle --platform=node test/qrh_bench.ts --outfile=test/qrh_bench.js && node test/qrh_bench.js
import { CAS_TABLE } from '../ts/src/shared/CasTable';
import { Run, analyse, procsForCas, proc, qrh, search } from '../ts/src/efb/qrh/model';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };

const d = qrh();
const all = d.chapters.flatMap(c => c.procs);
check(d.chapters.length === 17 && d.chapters[0].id === 'normal' && d.chapters[1].id === 'emer', `17 chapters in QRH order (${d.chapters.map(c => c.id).join(' ')})`);
check(all.length >= 225, `${all.length} procedures`);
check(new Set(all.map(p => p.id)).size === all.length, 'procedure ids unique');
const casT = new Set(CAS_TABLE.map(c => c.t));
const bad = all.flatMap(p => [...p.cas, ...(p.casAll || [])].filter(t => !casT.has(t)));
check(bad.length === 0, 'every CAS text in the QRH data exists in CAS_TABLE' + (bad.length ? ': ' + bad.join(', ') : ''));
const links = all.flatMap(p => p.lines.map(l => (l[0] === 's' ? l[5] : (l[0] === 'i' || l[0] === 'n' || l[0] === 'k' || l[0] === 'w') ? l[2] : '')).filter(x => x));
check(links.length > 40 && links.every(id => proc(id) !== null), `${links.length} cross references all resolve`);

// every checklist can be run to completion by taking the first alternative of every group (no dead ends, no endless cursor)
let stuck = '';
for (const p of all) {
  const r = new Run(p); let n = 0;
  for (let i = r.next(); i >= 0 && n < 2000; i = r.next(), n++) {
    if (p.lines[i][0] === 'c') { r.choose(i); } else { r.tick(i); }
  }
  if (r.next() >= 0) { stuck += p.id + ' '; }
}
check(!stuck, 'all checklists complete following the first branch' + (stuck ? ': ' + stuck : ''));
// ... and by answering "none applies" everywhere
stuck = '';
for (const p of all) {
  const r = new Run(p); let n = 0;
  for (let i = r.next(); i >= 0 && n < 2000; i = r.next(), n++) {
    if (p.lines[i][0] === 'c') { r.none(r.flow.group[i]); } else { r.tick(i); }
  }
  if (r.next() >= 0) { stuck += p.id + ' '; }
}
check(!stuck, 'all checklists complete answering "none" to every condition' + (stuck ? ': ' + stuck : ''));

// rejected takeoff / engine fire before V1: fire branch vs failure branch
const efv1 = proc('emer-eng-fire-before-v1');
check(!!efv1, 'ENG FIRE before V1 present');
if (efv1) {
  const r = new Run(efv1); const f = analyse(efv1);
  const conds = efv1.lines.map((l, i) => (l[0] === 'c' ? i : -1)).filter(i => i >= 0);
  const top = conds.filter(i => (efv1.lines[i] as ['c', number, string])[1] === 1);
  check(top.length === 2 && f.group[top[0]] === f.group[top[1]], 'fire / failure branches are one alternative group');
  // steps before the first branch first
  const n0 = r.next(); check(efv1.lines[n0][0] === 's' && f.owner[n0].length === 0, 'cursor starts at step 1 (outside the branches)');
  for (let i = r.next(); i >= 0 && efv1.lines[i][0] === 's'; i = r.next()) { r.tick(i); }
  check(r.next() === top[0], 'cursor stops at the branch question');
  r.choose(top[1]);   // ENGINE FAILURE or SEVERE DAMAGE
  const inFire = efv1.lines.map((_, i) => i).filter(i => f.owner[i].indexOf(top[0]) >= 0);
  check(inFire.length > 3 && inFire.every(i => r.inactive(i)), 'choosing the failure branch rules out the fire steps');
  const nx = r.next(); check(nx > top[1] && !r.inactive(nx), 'cursor moves into the chosen branch');
  r.choose(top[1]); check(!r.inactive(inFire[0]), 'tapping the chosen condition again un-chooses it');
}

// CAS lookup
const dbl = procsForCas(['L DC GEN FAIL', 'R DC GEN FAIL']);
check(dbl.length === 2 && dbl[0].id === 'emer-dc-gen-fail-both', `both DC GEN FAIL -> the emergency double-failure procedure first (${dbl.map(p => p.id).join(', ')})`);
const one = procsForCas(['L DC GEN FAIL']);
check(one.length === 1 && one[0].cas.indexOf('L DC GEN FAIL') >= 0, 'single DC GEN FAIL -> the abnormal procedure only');
const mix = procsForCas(['L PACK FAIL', 'LH ENG FIRE']);
check(mix.length >= 2 && mix[0].alert === 'W', 'red warnings sort before amber cautions');
check(search('pack fail').some(p => p.id === 'ecs-pack-fail') && search('xyzzy').length === 0, 'search');
const cas = new Set(all.flatMap(p => [...p.cas, ...(p.casAll || [])]));
console.log(`     ${cas.size} of ${CAS_TABLE.filter(c => c.l !== 'S').length} red/amber CAS messages have a QRH procedure`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
