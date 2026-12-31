// FtRecorder bench (v1.19 columns + 4 Hz): every row has one value per column, 4 rows per second, oldest rows dropped at MAX.
//   node fms_build.mjs ftrec_bench.ts /tmp/claude-0/b/ftrec_bench.js && node /tmp/claude-0/b/ftrec_bench.js
import './sim_shim';
import { FtRecorder } from '../ts/src/systems/FtRecorder';
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
(globalThis as unknown as { window: unknown }).window = globalThis;
const rec = new FtRecorder();
const ft = (globalThis as unknown as { __ftRec: { cols: string[]; rows: number[][] } }).__ftRec;
for (let t = 0; t <= 10000; t += 50) { rec.update(1_000_000 + t); }
check('one value per column', ft.rows.every(r => r.length === ft.cols.length), `${ft.cols.length} cols, row ${ft.rows[0].length}`);
check('4 rows per second', ft.rows.length === 41, String(ft.rows.length));
check('new columns present', ['rud', 'beta_x10', 'r_x10', 'yd', 'yokex', 'yokey', 'rped'].every(c => ft.cols.includes(c)));
check('all values finite', ft.rows.every(r => r.every(v => typeof v === 'number' && isFinite(v))));
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); process.exit(fails ? 1 : 0);
