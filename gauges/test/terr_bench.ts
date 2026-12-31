// v1.99TD EGPWS terrain picture bench (shared/TerrDefs.ts + du/TerrainView.ts without a canvas).  Run from test/:
//   node fms_build.mjs terr_bench.ts /tmp/claude-0/b/terr_bench.js && node /tmp/claude-0/b/terr_bench.js [out dir for raw frames]
// Synthetic terrain (metres) around 39.5 N 106.0 W: a 2,400 m ridge 6 NM north running east-west, a 3,000 m peak 4 NM north-east, an
// airport plateau at 1,650 m 3 NM south with a runway threshold, everything else 1,500 m, a 'no data' patch 7 NM west.
import * as fs from 'fs';
import { TB, TB_DENS, TB_NAME, TerrPainter, TerrSweep, gridElev, gridRowPath, lookNm, refAlt, rowToFt, terrBand, threatAt } from '../ts/src/shared/TerrDefs';
import { TerrState, TerrainView } from '../ts/src/du/TerrainView';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const OUT = process.argv[2] || '';
const LAT = 39.5, LON = -106.0, CL = Math.cos(LAT * Math.PI / 180);
const nmN = (lat: number): number => (lat - LAT) * 60, nmE = (lon: number): number => (lon - LON) * 60 * CL;
function terrM(lat: number, lon: number): number {
  const n = nmN(lat), e = nmE(lon);
  if (Math.hypot(e + 7, n) < 1.2) { return NaN; }                                   // no data
  let h = 1500;
  h += 900 * Math.exp(-((n - 6) * (n - 6)) / 1.2) * (Math.abs(e) < 9 ? 1 : Math.exp(-((Math.abs(e) - 9) ** 2) / 4));   // ridge 2,400 m
  h += 1500 * Math.exp(-((n - 4) ** 2 + (e - 4) ** 2) / 1.5);                     // peak 3,000 m
  if (Math.hypot(e, n + 3) < 1.5) { h = 1650; }                                    // airport plateau
  return h;
}
let calls = 0;
const profile = async (pts: { lat: number; lon: number }[], n: number): Promise<number[] | null> => {
  calls++;
  const a = pts[0], b = pts[pts.length - 1], o: number[] = [];
  for (let i = 0; i < n; i++) { const f = i / (n - 1); const v = terrM(a.lat + (b.lat - a.lat) * f, a.lon + (b.lon - a.lon) * f); o.push(isNaN(v) ? -9999 : v); }
  return o;
};
const flush = (): Promise<void> => new Promise(r => setImmediate(r));
const G = { cx: 384, cy: 403, r: 285, yMin: 86, yMax: 498 };                     // MAPG / CLIP of the MFD (W 768, H 876)
const APT = { lat: LAT - 3 / 60, lon: LON, elevFt: Math.round(1650 / 0.3048), rwys: [{ lat: LAT - 3.5 / 60, lon: LON }] };
const base = (o: Partial<TerrState> = {}): TerrState => ({ rangeNm: 10, lat: LAT, lon: LON, hdgTrue: 0, trkTrue: 0, altFt: 9000, vsFpm: 0, gsKt: 200,
  gearDown: false, alert: 1, apts: [], ...o });
/** display px for a ground point east / north NM from the aircraft, heading north */
const pxAt = (e: number, n: number, rng = 10): [number, number] => [Math.round(G.cx + e * G.r / rng), Math.round(G.cy - n * G.r / rng)];
const save = (v: TerrainView, name: string): void => {
  if (!OUT) { return; }
  fs.writeFileSync(`${OUT}/${name}.rgba`, Buffer.from(v.painter.px.buffer));
  fs.writeFileSync(`${OUT}/${name}.json`, JSON.stringify({ w: v.painter.w, h: v.painter.h, x0: v.painter.x0, y0: v.painter.y0 }));
};
/** band read back from a painted 6 x 6 px patch: the colour of the lit dots (black if none) */
function patch(v: TerrainView, x: number, y: number, s = 8): { col: string; lit: number } {
  let lit = 0, col = 'black';
  for (let yy = y - s; yy < y + s; yy += 2) { for (let xx = x - s; xx < x + s; xx += 2) {
    const c = v.painter.at(xx, yy); if (c[0] + c[1] + c[2] > 0) { lit++; col = c.join(','); } } }
  return { col, lit: lit / ((2 * s / 2) ** 2) };
}

async function main(): Promise<void> {
  // ---------------------------------------------------------------- pure
  check('bands: Fig. 83 / Honeywell limits', terrBand(2001, false) === TB.R50 && terrBand(1500, false) === TB.Y50 && terrBand(0, false) === TB.Y25 &&
    terrBand(-400, false) === TB.Y25 && terrBand(-600, false) === TB.G50 && terrBand(-1500, false) === TB.G16 && terrBand(-2500, false) === TB.BLACK);
  check('bands: gear down moves the 25 % yellow floor to -250 ft', terrBand(-400, true) === TB.G50 && terrBand(-200, true) === TB.Y25);
  check('densities 50 / 50 / 25 / 50 / 16 %, solid 100 %', TB_DENS[TB.R50] === 0.5 && TB_DENS[TB.Y50] === 0.5 && TB_DENS[TB.Y25] === 0.25 &&
    TB_DENS[TB.G50] === 0.5 && TB_DENS[TB.G16] === 0.16 && TB_DENS[TB.CAUT] === 1 && TB_DENS[TB.WARN] === 1);
  check('reference altitude: no bias at -1,000 fpm, 30 s ahead at -2,000 fpm', refAlt(9000, -1000) === 9000 && refAlt(9000, -2000) === 8000);
  {
    const t = { altFt: 9000, vsFpm: 0, gsKt: 240, rtc: 700, alert: 2 };
    check('threat: caution where terrain + clearance is above the path inside 60 s', threatAt(3, 0, 8500, t) === TB.CAUT && threatAt(3, 0, 8200, t) === -1 &&
      threatAt(5, 0, 8500, t) === -1 && threatAt(3, 2, 8500, t) === -1, `look ${lookNm(240)} NM`);
    check('threat: warning only with the warning level, inside 30 s, terrain + 100 ft', threatAt(1.5, 0, 8950, { ...t, alert: 3 }) === TB.WARN &&
      threatAt(1.5, 0, 8950, t) === TB.CAUT && threatAt(1.5, 0, 9500, { ...t, alert: 1 }) === -1);
  }
  {
    const g = { lat0: 0, lon0: 0, ext: 10, n: 3, ft: Float32Array.from([0, 100, 200, 0, 100, 200, NaN, 0, 0]), rangeNm: 8, t: 0 };
    check('grid: bilinear, NaN corner = no data, outside = -Infinity', gridElev(g, 5, -10) === 150 && isNaN(gridElev(g, -5, 5)) && gridElev(g, 11, 0) === -Infinity);
    const p = gridRowPath(LAT, LON, 10, 3, 0);
    check('grid: row 0 runs west -> east along the south edge', Math.abs(nmN(p[0].lat) + 10) < 1e-6 && Math.abs(nmE(p[0].lon) + 10) < 1e-6 && Math.abs(nmE(p[1].lon) - 10) < 1e-6);
    const r = rowToFt([0, 304.8, -9999, 3000], 4);
    check('row: m -> ft, implausible = NaN', !!r && r[1] === 1000 && isNaN(r[2]) && Math.abs(r[3] - 9842.5) < 0.1);
  }
  {
    const s = new TerrSweep(); s.start(0);
    const a = s.advance(1000), b = s.advance(4000), c = s.advance(4001), d = s.advance(4400);
    check('sweep: 45 deg/s from the nose, restart at the nose after the tail', a[0] === 0 && a[1] === 46 && b[1] === 180 && c[0] === 0 && d[1] >= 18 && s.sweeps === 1, `${a} ${b} ${c} ${d}`);
  }
  // ---------------------------------------------------------------- view
  let T = 1_000_000;
  const v = new TerrainView(null, G, profile);
  check('painter: cells inside the circle and the map rows', v.painter.cells > 40000 && v.painter.w === 572 && v.painter.h === 380, `${v.painter.cells} cells ${v.painter.w} x ${v.painter.h}`);
  v.update(T, true, base()); await flush(); for (let k = 0; k < 10; k++) { await flush(); }
  check('grid fetched: one profile per row (80)', !!v.grid && calls === 80 && v.stats.grids === 1, `calls ${calls}`);
  // first frame after the grid: sweep starts from the nose
  T += 70; v.update(T, true, base());
  T += 1000; v.update(T, true, base());
  const nose = patch(v, ...pxAt(0, 6)), side = patch(v, ...pxAt(6, -1)), behind = patch(v, ...pxAt(0, -3));
  check('1 s into the first sweep: the ridge ahead is painted, the sides / tail not yet', nose.lit > 0.05 && side.lit === 0 && behind.lit === 0, JSON.stringify([nose, side, behind]));
  save(v, 'a_1s');
  for (let k = 0; k < 40; k++) { T += 70; v.update(T, true, base()); }
  save(v, 'b_full');
  // bands at 9,000 ft: ridge top 2,400 m = 7,874 ft (-1,126 -> 16 % green), peak 3,000 m = 9,843 ft (+843 -> 25 % yellow), plain 4,921 ft (black)
  const ridge = patch(v, ...pxAt(0, 6), 6), peak = patch(v, ...pxAt(4, 4), 4), plain = patch(v, ...pxAt(-4, -1));
  check('9,000 ft: ridge 16 % green, peak 25 % yellow, plain black', ridge.col === '0,230,30' && peak.col === '242,236,0' && plain.lit === 0,
    JSON.stringify([ridge, peak, plain]));
  const nod = patch(v, ...pxAt(-7, 0), 6);
  check('no-data patch: magenta', nod.col === '240,0,240' && nod.lit > 0.25, JSON.stringify(nod));
  // densities measured over many cells of one band
  {
    const P = new TerrPainter(G, 7), n0 = P.cells; let lit = 0;
    const p = { ppn: 28.5, hdgTrue: 0, trkTrue: 0, elev: () => 9000 - 1500, ref: 9000, altFt: 9000, vsFpm: 0, gsKt: 200, gearDown: false, alert: 1, rtc: 700, rwyElev: NaN, rwys: [] };
    P.paint(0, 180, p);
    for (let k = 0; k < P.px.length; k += 4 * 2) { if (P.px[k + 1] > 0) { lit++; } }
    const f = lit / (n0 * 2);       // 2 px per cell row sampled
    check('16 % green measures ~16 %', Math.abs(f - 0.16) < 0.02, (f * 100).toFixed(1) + ' %');
  }
  // ---------------------------------------------------------------- the reported fault: no smooth growth in a descent
  {
    // descend from 9,000 ft at 900 fpm (no bias): a pixel on the ridge flank changes only when the sweep passes it
    const pts = [6.6, 6.7, 6.8, 6.9, 7.0].map(n => ({ p: pxAt(3, n), brg: Math.atan2(3, n) * 180 / Math.PI }));
    const key = (q: { p: [number, number] }): string => { const r = patch(v, q.p[0], q.p[1], 6); return r.col + r.lit; };
    const last = pts.map(key), seen: string[] = []; let changes = 0, changesAway = 0, alt = 9000;
    for (let k = 0; k < 400; k++) {
      T += 70; alt -= 900 / 60 * 0.07; v.update(T, true, base({ altFt: alt, vsFpm: -900 }));
      pts.forEach((q, i) => { const kk = key(q); if (kk !== last[i]) { changes++; last[i] = kk; const a = v.sweep.angle; if (Math.abs(a - q.brg) > 8) { changesAway++; } seen.push(`${alt | 0}ft@${a}deg`); } });
    }
    check('descent 900 fpm: the ridge flank changes band only while the sweep passes it (no smooth growth)', changes >= 2 && changesAway === 0, `changes ${changes}: ${seen.join(' ')}`);
    // whole picture, descending 2,500 fpm for 12 s: every pixel that changes in a frame lies in the wedge the sweep painted in that frame
    let outside = 0, changed = 0, frames = 0; const W_ = v.painter.w;
    for (let k = 0; k < 170; k++) {
      const before = v.painter.px.slice(), a0 = v.sweep.angle;
      T += 70; alt -= 2500 / 60 * 0.07; v.update(T, true, base({ altFt: alt, vsFpm: -2500 }));
      const a1 = v.sweep.angle, lo = a1 >= a0 ? a0 : 0, hi = a1;
      for (let o = 0; o < before.length; o += 4 * 2) {
        if (before[o] === v.painter.px[o] && before[o + 1] === v.painter.px[o + 1] && before[o + 2] === v.painter.px[o + 2]) { continue; }
        changed++;
        const q = o / 4, x = (q % W_ - (q % W_) % 2) + v.painter.x0 + 1, y = (Math.floor(q / W_) - Math.floor(q / W_) % 2) + v.painter.y0 + 1;
        const ang = Math.abs(Math.atan2(x - G.cx, G.cy - y) * 180 / Math.PI);
        if (ang < lo - 1.5 || ang > hi + 1.5) { outside++; }
      }
      frames++;
    }
    check('descent 2,500 fpm: no pixel changes outside the wedge being swept', changed > 1000 && outside === 0, `${changed} changed px samples in ${frames} frames, ${outside} outside`);
  }
  // ---------------------------------------------------------------- range change: erase, repaint from the nose
  {
    const c0 = calls;
    T += 70; v.update(T, true, base({ rangeNm: 25, altFt: 7000 }));
    const blank = patch(v, ...pxAt(0, 6, 25), 6).lit === 0 && patch(v, ...pxAt(4, 4, 25), 4).lit === 0;
    for (let k = 0; k < 12; k++) { await flush(); }
    check('range change: picture erased at once, new grid fetched', blank && calls === c0 + 80 && v.grid!.rangeNm === 25);
    for (let k = 0; k < 70; k++) { T += 70; v.update(T, true, base({ rangeNm: 25, altFt: 7000 })); }
    const r2 = patch(v, ...pxAt(0, 6, 25), 3);
    check('range 25: repainted (ridge at 7,000 ft = 25 % yellow)', r2.col === '242,236,0', JSON.stringify(r2));
    save(v, 'c_25nm_7000');
  }
  // ---------------------------------------------------------------- runway elevation black, gear down
  {
    const st = base({ rangeNm: 10, altFt: 6400, gearDown: true, apts: [APT] });
    T += 70; v.update(T, true, st); for (let k = 0; k < 12; k++) { await flush(); }
    for (let k = 0; k < 70; k++) { T += 70; v.update(T, true, st); }
    // plateau 1,650 m = 5,413 ft (field) and plain 1,500 m = 4,921 ft are within 400 ft of the field -> black; peak still shown
    const pl = patch(v, ...pxAt(0, -3), 4), pk = patch(v, ...pxAt(4, 4), 3), rg = patch(v, ...pxAt(0, 6), 3);
    check('near the airport: terrain within 400 ft of the field black, ridge / peak shown', pl.lit === 0 && pk.col === '255,28,16' && rg.col === '242,236,0',
      JSON.stringify([pl, pk, rg]));
    save(v, 'd_apt_6400');
  }
  // ---------------------------------------------------------------- caution: solid yellow only in the corridor ahead
  {
    const st = base({ rangeNm: 10, altFt: 7600, vsFpm: 0, gsKt: 400, alert: 2 });
    T += 70; v.update(T, true, st);                // alert change -> sweep restarts at the nose
    for (let k = 0; k < 20; k++) { T += 70; v.update(T, true, st); }
    const ahead = patch(v, ...pxAt(0, 6), 3), wide = patch(v, ...pxAt(-3.5, 6), 3);
    check('caution: ridge ahead in the look-ahead corridor solid yellow, the same ridge off the corridor dotted',
      ahead.col === '230,210,0' && ahead.lit === 1 && wide.lit < 0.9, JSON.stringify([ahead, wide]));
    save(v, 'e_caution');
  }
  // ---------------------------------------------------------------- TERR off / on again: erased
  {
    T += 70; v.update(T, false, base());
    T += 70; v.update(T, true, base());
    check('TERR off -> on: erased, painted from the nose again', patch(v, ...pxAt(0, -3)).lit === 0 && v.sweep.angle <= 6);
  }
  // ---------------------------------------------------------------- no terrain service: fallback after 15 s
  {
    let T2 = 5_000_000; const v2 = new TerrainView(null, G, async () => null);
    let ok = true; for (let k = 0; k < 300 && ok; k++) { T2 += 70; ok = v2.update(T2, true, base()); await flush(); }
    check('no terrain service: falls back to the Bing picture', !ok && v2.fallback, `${((T2 - 5_000_000) / 1000).toFixed(1)} s`);
  }
  console.log(fails ? `${fails} FAIL` : 'ALL PASS');
  void TB_NAME;
}
main().catch(e => { console.error(e); process.exit(1); });
