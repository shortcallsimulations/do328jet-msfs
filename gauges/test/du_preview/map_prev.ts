// DU preview only (Chromium): MapPage (MFD MAP format) with stubbed SimVars and a synthetic plan from ?plan=<name> - vertical profile checks.
import { MapFac, MapPage, destPoint } from '../../ts/src/du/MapPage';
import { DispPlan, DispLeg } from '../../ts/src/shared/MapBus';
const q = new URLSearchParams(location.search);
const g = document.getElementById('pg') as unknown as SVGGElement;
const page = new MapPage(g, 1);
const L = (id: string, d: number, o: Partial<DispLeg> = {}): DispLeg => ({ id, gi: 0, lat: 38.5, lon: -107.9, f: 0, alt: 0, alt2: 0, ad: 0, d, p: [], ...o });
const PLANS: Record<string, DispPlan> = {
  // the author 2026-10-13: climbing through 12,650 to 27,000, HBU 'at or above 12,500' predicted well above
  climb: { seq: 1, act: 1, valid: true, legs: [L('MTJ', 0), L('RIDGE', 0, { pa: 14200 }), L('HBU', 14, { ad: 2, alt: 12500, pa: 17300 }), L('KEANN', 12, { ad: 4, alt: 21000, alt2: 17000, pa: 20100 }),
    L('JNC', 10, { pa: 22800 }), L('LOWIN', 9, { ad: 3, alt: 24000, pa: 24000 })] },
  // the author's second screenshot (21,100 ft, HBU TO 11.1 NM, windows after the TOD)
  route: { seq: 1, act: 0, valid: true, tod: [0, 0, 47, 27000], legs: [L('HBU', 0, { ad: 2, alt: 12500, pa: 22600 }), L('BBRRO', 16, { pa: 27000 }), L('LIFTE', 18, { ad: 4, alt: 29000, alt2: 23000, pa: 27000 }),
    L('OLSNN', 4, { ad: 4, alt: 25000, alt2: 21000, pa: 25400 }), L('TBARR', 5, { ad: 4, alt: 22000, alt2: 19000, pa: 22000 })] },
  // the author 2026-10-13 10 NM range: level at 17,000, TOD 9.5 NM, next fix EPPIC 16.6 NM (15000/13000)
  close: { seq: 1, act: 0, valid: true, tod: [0, 0, 9.5, 17000], legs: [L('EPPIC', 0, { ad: 4, alt: 15000, alt2: 13000, pa: 15000 }), L('LOOOP', 6, { pa: 13500 })] },
  // constraint met on the path (AT and AT OR ABOVE close to the prediction)
  desc: { seq: 1, act: 1, valid: true, legs: [L('A', 0), L('TOD', 0, { pa: 17000 }), L('CEDAR', 12, { ad: 1, alt: 11000, pa: 11000 }), L('BENCH', 9, { ad: 2, alt: 9000, pa: 9100 }),
    L('FAF', 7, { ad: 1, alt: 7400, pa: 7400 })] },
};
// v0.85: lateral plan round the aircraft (38.5 N 108.0 W, track 095 T): FROM 8 NM behind, TO 18 NM ahead, then a turn to 140 and 120
{ const ac = { lat: 38.5, lon: -108.0 }, f = destPoint(ac.lat, ac.lon, 275, 8), t = destPoint(ac.lat, ac.lon, 95, 18), b2 = destPoint(t.lat, t.lon, 140, 15), k = destPoint(b2.lat, b2.lon, 120, 20);
  const P = (id: string, o: { lat: number; lon: number }, d: number): DispLeg => ({ ...L(id, d), lat: o.lat, lon: o.lon });
  PLANS.lat = { seq: 1, act: 1, valid: true, legs: [P('GOLDN', f, 0), P('TUSKA', t, 26), P('BRAVO', b2, 15), P('KILO', k, 20)].map((l, n) => ({ ...l, gi: n })) }; }
// v0.85: navaids / airports round the aircraft (?nav=1)
const FAC = ([['DOL', 'VT', 60, 20], ['KFT', 'VD', 300, 15], ['LBL', 'N', 200, 5], ['KPHX', 'A', 140, 12], ['LJCE', 'A', 330, 22]] as [string, MapFac['k'], number, number][])
  .map(([id, k, b, d]) => ({ id, k, ...destPoint(38.5, -108.0, b, d) }));
const plan = PLANS[q.get('plan') || 'climb'];
const st = { fmt: +(q.get('fmt') || 0), rng: +(q.get('rng') || 3), wptId: q.get('wid') === '1', navApt: q.get('nav') === '1', des: { gi: +(q.get('des') || -1), free: null, follow: !q.get('des') }, cursor: q.get('cur') === '1' };
setInterval(() => { try { page.update(Date.now(), plan, st.navApt ? FAC : [], st); } catch (e) { console.error(e); } }, 100);
(window as unknown as { __ready: boolean }).__ready = true;
