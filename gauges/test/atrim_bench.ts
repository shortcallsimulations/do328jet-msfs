// v1.90 AP auto-trim replay (s3 squawk 9): the recorded elevator / pitch / AP pitch reference / IAS of the KCMH take-off, a VFLCH climb
// and the KDCA coupled approach (flighttest/ftrec_20261117.json, extracted to test/atrim_replay.json) fed OPEN LOOP into the v1.89
// YokeLogic (test/_YokeLogic_pre.ts) and the v1.90 one.  The old law must reproduce the recorded trim (harness check); the new one
// shows what the trim would have done with the same elevator - it cannot show the AP's reaction (the sim's pitch loop is not modelled),
// so the approach numbers are a lower bound for the new trim (in the sim the elevator grows until the follow-up catches up).
import { YokeLogic as YokeNew, AT, AT_LV } from '../ts/src/systems/YokeLogic';
import { YokeLogic as YokeOld } from './_YokeLogic_pre';
import { CB } from '../ts/src/shared/Cb';
import REC from './atrim_replay.json';

let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (n === 'K:ELEVATOR_TRIM_SET') { V['ELEVATOR TRIM PCT'] = v / 16383; } else if (!n.startsWith('K:')) { V[n] = v; }
    return Promise.resolve();
  },
};
(globalThis as any).Coherent = { call: () => Promise.resolve(), on: () => ({ clear() { /* */ } }) };
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const ap = { apDiscPressed(): void { /* */ } };
type Row = [number, number, number, number, number, number, number, number];   // t elev% trim% pitch ref ias ap atrim
interface Out { t: number[]; trim: number[]; gate: number[]; mis: number[] }

function replay(rows: Row[], useNew: boolean): Out {
  const yk = useNew ? new YokeNew(ap) : new YokeOld(ap);
  V['ELEVATOR TRIM PCT'] = rows[0][2] / 100; V['AUTOPILOT MASTER'] = 0;
  const o: Out = { t: [], trim: [], gate: [], mis: [] };
  for (let k = 0; k + 1 < rows.length; k++) {
    const [t0, e, , p, ref, ias, apOn] = rows[k], t1 = rows[k + 1][0];
    V['ELEVATOR POSITION'] = e / 100; V['PLANE PITCH DEGREES'] = -p; V['AUTOPILOT PITCH HOLD REF'] = -ref;
    V['AIRSPEED INDICATED'] = ias; V['AUTOPILOT MASTER'] = apOn;
    for (let s = t0; s < t1 - 1e-6; s += 0.1) { T += 100; V['E:SIMULATION TIME'] = T / 1000; CB.refresh(); yk.update(T); }
    o.t.push(t1); o.trim.push(V['ELEVATOR TRIM PCT'] * 100); o.gate.push(V[AT_LV.GATE] || 0); o.mis.push(V[AT_LV.MIS] || 0);
  }
  return o;
}
const at = (o: Out, t: number): number => { let k = 0; while (k + 1 < o.t.length && o.t[k + 1] <= t) { k++; } return o.trim[k]; };
const recAt = (rows: Row[], t: number): number => { let k = 0; while (k + 1 < rows.length && rows[k + 1][0] <= t) { k++; } return rows[k][2]; };
const segs = (REC as unknown as { segs: Record<string, Row[]> }).segs;

// ---- KCMH take-off: AP engaged 1794.2 at 750 ft out of trim (trim 0 %, elevator ~14 %), FLCH; overshoot 1804-1833
{
  const rows = segs.kcmh_takeoff, o = replay(rows, false), n = replay(rows, true);
  const pts = [1796, 1800, 1803, 1806, 1810, 1820, 1833, 1845];
  console.log('  t      rec   v1.89  v1.90  (trim %)');
  for (const t of pts) { console.log(`  ${t}  ${recAt(rows, t).toFixed(0).padStart(4)}  ${at(o, t).toFixed(1).padStart(5)}  ${at(n, t).toFixed(1).padStart(5)}`); }
  // the recorder rounds the elevator to whole percent and samples every 0.3 s, so the dead-band switching at 1-3 % elevator is not
  // reproducible open loop (the old law stays on in the sim at a recorded 1-2 %); with the elevator well outside the dead bands
  // (engagement and sag, to 1810) the v1.89 replay must match the recording
  const harness = pts.filter(t => t <= 1810).every(t => Math.abs(at(o, t) - recAt(rows, t)) <= 3);
  check(harness, 'harness: the v1.89 law replayed reproduces the recorded trim within 3 % to 1810 (elevator outside the dead bands)');
  check(at(n, 1803) <= 12, `v1.90 slower follow-up: ${at(n, 1803).toFixed(1)} % at 1803 (recorded 20 %, the trim ran at the cap while the AP elevator was 18-25 %)`);
  // the overshoot: pitch > ref + 2 deg from ~1804 to ~1831 with a nose-up elevator - no nose-up trim there
  let upInGate = 0;
  for (let k = 1; k < n.t.length; k++) {
    const r = rows[k]; const err = r[3] - r[4];
    if (err > AT.P_GATE + 0.3 && err < AT.P_GATE_MAX && n.trim[k] > n.trim[k - 1] + 1e-6) { upInGate++; }
  }
  check(upInGate === 0, `v1.90 no nose-up trim while the pitch is > ${AT.P_GATE} deg above the AP reference (${upInGate} samples)`);
  check(at(n, 1833) < 15 && recAt(rows, 1833) > 40, `v1.90 trim at the end of the overshoot ${at(n, 1833).toFixed(1)} % (recorded ${recAt(rows, 1833)} %)`);
  check(n.gate.some(g => g === 1), 'v1.90 gate held during the overshoot');
  check(n.mis.every(m => m === 0), 'v1.90 no EL MISTRIM on the take-off replay (the elevator came down within 12 s)');
}
// ---- VFLCH climb (1905-2060): pitch on the reference, small elevator - the gate must not hold, trim as before (+-)
{
  const rows = segs.climb_vflch, o = replay(rows, false), n = replay(rows, true);
  const dOld = at(o, 2059) - at(o, 1906), dNew = at(n, 2059) - at(n, 1906), dRec = recAt(rows, 2059) - recAt(rows, 1906);
  console.log(`  climb: trim change rec ${dRec.toFixed(1)}  v1.89 ${dOld.toFixed(1)}  v1.90 ${dNew.toFixed(1)}`);
  check(n.gate.filter(g => g === 1).length <= 3, `v1.90 climb: gate held on ${n.gate.filter(g => g === 1).length} samples (pitch on the reference)`);
  check(Math.sign(dNew) === Math.sign(dOld) && Math.abs(dNew) >= 0.5 * Math.abs(dOld), 'v1.90 climb: trims the same way, at least half as far (open loop)');
}
// ---- KDCA coupled approach (GS 5826 -> AP off 6064.7): slowdown 173 -> 111 kt, flaps 12-20-32 + gear, recorded trim 13 -> 56 %
{
  const rows = segs.kdca_approach, o = replay(rows, false), n = replay(rows, true);
  const pts = [5860, 5900, 5920, 5940, 5960, 5990, 6020, 6064];
  console.log('  t      rec   v1.89  v1.90  (trim %)');
  for (const t of pts) { console.log(`  ${t}  ${recAt(rows, t).toFixed(0).padStart(4)}  ${at(o, t).toFixed(1).padStart(5)}  ${at(n, t).toFixed(1).padStart(5)}`); }
  // elevator mostly 1-4 % here (the old trim kept it small): compare with the v1.89 law on the same open-loop input, not the recording
  const dRec = recAt(rows, 6064) - recAt(rows, 5860), dOld = at(o, 6064) - at(o, 5860), dNew = at(n, 6064) - at(n, 5860);
  check(dNew >= 0.5 * dOld, `v1.90 approach: follows the slowdown, +${dNew.toFixed(1)} % vs v1.89 +${dOld.toFixed(1)} % on the same elevator (recorded +${dRec.toFixed(0)}: in the sim the elevator grows until the follow-up catches up)`);
  check(n.gate.filter(g => g === 1).length <= 5, `v1.90 approach: gate held on ${n.gate.filter(g => g === 1).length} samples`);
  check(n.mis.every(m => m === 0), 'v1.90 approach: no EL MISTRIM');
}
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
