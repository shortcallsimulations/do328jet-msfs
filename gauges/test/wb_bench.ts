// Offline test of the v0.45 weight & balance model (shared/Wb.ts) and the OFP summary (shared/Ofp.ts).
// Run: esbuild --bundle --platform=node test/wb_bench.ts --outfile=test/wb_bench.js && node test/wb_bench.js
import * as fs from 'fs';
import * as path from 'path';
import { CG_MARGIN, EMPTY, LAYOUTS, LIMITS, SEATS, STATIONS, autoSeat, cgMargin, compute, defaultLoad, fromStations, layoutCode, layoutOf, pctMac, seatCount, seatForCg, seatsFor, withLayout, zoneSta } from '../ts/src/shared/Wb';
import { makePlan } from '../ts/src/shared/Gsx';
import { ofpText, parseOfp, summarize } from '../ts/src/shared/Ofp';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const near = (a: number, b: number, t: number): boolean => Math.abs(a - b) <= t;
// ---- stations = msfs/positions.json (cfg payload stations)
const P = JSON.parse(fs.readFileSync(path.join(__dirname, '../../msfs/positions.json'), 'utf8')) as { stations: { name: string; p: number[] }[] };
check(P.stations.length === STATIONS.length && P.stations.every((s, i) => s.name === STATIONS[i].name && near(s.p[0], STATIONS[i].sta, 0.0015)),
  `payload stations match positions.json (${STATIONS.length}: names and arms)`);
check(SEATS.length === LIMITS.seats && SEATS.filter(s => s.side === 'L').length === 11, '31 seats: 11 LH singles + 10 RH doubles');
check(near(pctMac(9.887), 25, 0.02) && near(pctMac(EMPTY.sta), 27.99, 0.02), 'LEMAC 9.378 / MAC 2.037: STA 9.887 = 25 % MAC, empty CG 28.0 %');
// ---- empty aircraft + crew
const l0 = defaultLoad(); l0.fuel = 0; l0.taxi = 0;
const r0 = compute(l0);
check(r0.dow.lb === EMPTY.lb + 570 && r0.zfw.lb === r0.dow.lb && r0.pax === 0, 'crew only: DOW = empty + 3 x 190 lb');
check(r0.dow.mac < pctMac(EMPTY.sta), 'crew moves the CG forward');
// ---- full cabin
const l1 = defaultLoad(); l1.seats = autoSeat(31); l1.bags = 31; l1.fuel = 6000; l1.taxi = 200; l1.trip = 3600;
const r1 = compute(l1);
check(r1.pax === 31 && r1.zfw.lb === 20660 + 31 * 190 + 31 * 30, `full cabin: ZFW ${r1.zfw.lb} lb`);
check(r1.zfw.lb <= LIMITS.mzfw && r1.tow.lb === r1.zfw.lb + 5800 && r1.lw !== null && r1.lw.lb === r1.tow.lb - 3600, 'ZFW under MZFW, TOW = ZFW + fuel - taxi, LW = TOW - trip');
check(r1.zfw.mac > 30 && r1.zfw.mac < 35 && r1.ok, `full cabin + 6000 lb fuel inside the (estimated) envelope: ZFW ${r1.zfw.mac.toFixed(1)} / TOW ${r1.tow.mac.toFixed(1)} % MAC`);
const sumSt = r1.stationLb.reduce((a, b) => a + b, 0);
check(sumSt === r1.zfw.lb - EMPTY.lb, 'station weights add up to the payload + crew');
const live = fromStations(r1.stationLb, 6000);
check(near(live.zfw.lb, r1.zfw.lb, 0.5) && near(live.zfw.mac, r1.zfw.mac, 0.2), `live CG from the zone stations within 0.2 % MAC of the per-seat CG (${live.zfw.mac.toFixed(2)} / ${r1.zfw.mac.toFixed(2)})`);
// ---- limits
const l2 = defaultLoad(); l2.seats = autoSeat(31); l2.bags = 31; l2.cargo = 900; l2.fuel = 6000;
const r2 = compute(l2);
check(!r2.ok && r2.checks.some(c => c.key === 'zfw' && !c.ok) && r2.checks.some(c => c.key === 'hold' && !c.ok), 'over MZFW and the hold limit: flagged');
const l3 = defaultLoad(); l3.seats = SEATS.map(s => s.sta > 12.5); l3.cargo = 1600; l3.fuel = 1000;
const r3 = compute(l3);
check(r3.checks.some(c => c.key === 'cgz' && !c.ok), `tail-heavy load (rear seats + full hold): aft CG flagged (${r3.zfw.mac.toFixed(1)} %)`);
// ---- auto seating keeps the passenger centroid central
const tgt = SEATS.reduce((a, s) => a + s.sta, 0) / SEATS.length;
const worst = [1, 5, 10, 17, 24, 30].map(nn => { const on = autoSeat(nn); const ss = SEATS.filter((s, i) => on[i]); return Math.abs(ss.reduce((a, s) => a + s.sta, 0) / ss.length - tgt); });
check(Math.max(...worst) < 0.35 && autoSeat(31).every(x => x) && autoSeat(0).every(x => !x), `auto seating: passenger centroid within 0.35 m of the cabin centroid for 1..30 pax (worst ${Math.max(...worst).toFixed(2)})`);
// ---- OFP summary (fixture in kg)
const ofp = {
  params: { units: 'kgs', request_id: '123', time_generated: '1791660000' },
  general: { icao_airline: 'SUS', flight_number: '328', route: 'ROTAX Y102 ARSIN', initial_altitude: '27000', route_distance: '410', costindex: 'AUTO' },
  origin: { icao_code: 'EKCH', iata_code: 'CPH', name: 'KASTRUP', plan_rwy: '22R', metar: 'EKCH 101450Z 22012KT CAVOK' },
  destination: { icao_code: 'EDDH', iata_code: 'HAM', name: 'HAMBURG', plan_rwy: '23' }, alternate: { icao_code: 'EDDW' },
  aircraft: { icaocode: 'J328', reg: 'OY-NCO' }, times: { est_time_enroute: '3000', est_block: '3600' },
  weights: { pax_count: '24', bag_count: '20', pax_weight: '88', bag_weight: '15', cargo: '300', payload: '2412', est_zfw: '12000', max_zfw: '12610', est_tow: '14000', max_tow: '15200', est_ldw: '13200', max_ldw: '14090' },
  fuel: { taxi: '90', enroute_burn: '800', contingency: '40', alternate_burn: '400', reserve: '450', extra: '0', plan_takeoff: '1690', plan_ramp: '1780', plan_landing: '890' },
  navlog: { fix: [{ ident: 'ROTAX', type: 'wpt', via_airway: 'DCT', pos_lat: '55.4', pos_long: '12.4', is_sid_star: '0' }, { ident: 'ARSIN', type: 'wpt', via_airway: 'Y102', pos_lat: '54.2', pos_long: '10.9', is_sid_star: '0' }] },
  text: { plan_html: '<div><pre>OFP&nbsp;SUS328<br>EKCH-EDDH</pre></div><script>x()</script>' },
};
const sm = summarize(ofp);
check(sm.units === 'kgs' && sm.flight === 'SUS328' && sm.origin.icao === 'EKCH' && sm.dest.rwy === '23' && sm.altn.icao === 'EDDW', 'OFP summary: flight, airports, runways, alternate');
check(sm.pax === 24 && near(sm.paxWt, 194, 1) && near(sm.fuel.block, 3924, 1) && near(sm.zfw, 26455, 1) && sm.eteMin === 50, 'OFP kg -> lb (pax 88 kg = 194 lb, block 1780 kg = 3924 lb), ETE 50 min');
check(ofpText(ofp) === 'OFP SUS328\nEKCH-EDDH', 'OFP text: tags / scripts stripped, line breaks kept');
// v0.84 (KCVG 2026-10-19: CG 49 % - SimBrief's weights.cargo is bags + freight, the import added the bags again as cargo)
check(sm.freight === 0, `OFP freight: cargo 300 kg - 20 bags x 15 kg = 0 (got ${sm.freight})`);
const sm2 = summarize({ ...ofp, params: { units: 'lbs' }, weights: { ...ofp.weights, pax_count: '20', bag_count: '20', pax_weight: '175', bag_weight: '55', cargo: '1100', freight_added: '0' } } as typeof ofp);
check(sm2.freight === 0 && sm2.cargo === 1100, `OFP freight_added 0 with cargo 1,100 lb of bags: W&B cargo 0 (got ${sm2.freight})`);
const sm3 = summarize({ ...ofp, params: { units: 'lbs' }, weights: { ...ofp.weights, bag_count: '20', bag_weight: '55', cargo: '1600', freight_added: '500' } } as typeof ofp);
check(sm3.freight === 500, `OFP freight_added 500 lb: W&B cargo 500 (got ${sm3.freight})`);
const up = parseOfp(ofp);
check(up.origin === 'EKCH' && up.fixes.length === 2 && up.cruiseFt === 27000, 'uplink still parses from the shared module');
// v0.84 (the author, KCVG-KCLE 2026-10-19: 20 pax + 20 x 55 lb bags, 4,709 lb block, 1,941 lb trip - the even spread put the CG aft of the
// limit and he moved passengers forward by hand; 'Re-seat option should do this automatically')
{ const k = { ...defaultLoad(), paxWt: 175, bagWt: 55, bags: 20, cargo: 0, bins: 0, fuel: 4709, taxi: 300, trip: 1941 as number | null };
  const ev = compute({ ...k, seats: autoSeat(20) }), s = seatForCg(k, 20), r = compute({ ...k, seats: s });
  check(cgMargin(ev) < 0 && r.pax === 20 && r.ok && cgMargin(r) >= CG_MARGIN,
    `CG re-seat, the author's load: even spread ${ev.tow.mac.toFixed(1)} % (outside) -> ZFW/TO/LW ${r.zfw.mac.toFixed(1)}/${r.tow.mac.toFixed(1)}/${r.lw!.mac.toFixed(1)} %, margin ${cgMargin(r).toFixed(1)} >= ${CG_MARGIN}`);
  const lt = { ...k, bags: 4 }, e4 = autoSeat(4);
  check(seatForCg(lt, 4).every((v, i) => v === e4[i]), 'CG re-seat keeps the even spread when it already has the margin (4 pax)');
  const sweep = [0, 6, 12, 18, 22].every(n => { const l = { ...k, bags: n }; const q = compute({ ...l, seats: seatForCg(l, n) }); return q.pax === n && cgMargin(q) >= Math.min(CG_MARGIN, cgMargin(compute({ ...l, seats: autoSeat(n) }))); });
  check(sweep, 'CG re-seat: right passenger count, never less margin than the even spread (0-22 pax, 1 bag each)');
  const full = { ...k, bags: 31 }, f = compute({ ...full, seats: seatForCg(full, 31) });
  check(f.pax === 31 && cgMargin(f) < 0, `CG re-seat cannot fix a full cabin + 31 bags with the ESTIMATED CG data (TO ${f.tow.mac.toFixed(1)} % - the app warns)`); }
// ---- v1.17 cabin layouts 30 / 31 / 32 (the author 2026-10-24; model groups CAB_LayA-D)
{ check(LAYOUTS.every(n => seatCount(n) === n) && seatsFor(31) === SEATS && seatsFor(undefined) === SEATS, 'layouts: 30 / 31 / 32 seats, 31 = SEATS (default)');
  check(LAYOUTS.every(n => layoutOf(layoutCode(n)) === n) && layoutCode(31) === 0 && layoutCode(30) === 1 && layoutCode(32) === 2 && layoutOf(7) === 31, 'L:DO328_CABIN_LAYOUT codes 0 = 31, 1 = 30, 2 = 32');
  const ids = (n: 30 | 31 | 32): string => seatsFor(n).filter(s => s.side === 'L').map(s => s.id + '/' + s.row).join(' ');
  check(ids(30) === 'L01/1 L02B/2 L03B/3 L04B/4 L05B/5 L07/6 L08/7 L09/8 L10/9 L11/10', `30: LH ${ids(30)}`);
  check(ids(32) === 'L01/1 L02/2 L03/3 L04/4 L05/5 L06/6 L07/7 L08/8 L09/9 L10/10 L11A/11 L11B/11', `32: LH ${ids(32)}`);
  const lh30 = seatsFor(30).filter(s => s.side === 'L').map(s => s.sta), p30 = lh30.slice(1, 6).map((v, i) => v - lh30[i]);
  check(p30.every(d => near(d, 0.9144, 0.0012)), `30: rows 1-6 at 36 in (${p30.map(d => (d / 0.0254).toFixed(1)).join(' ')} in)`);
  check(seatsFor(32).filter(s => s.id.startsWith('L11')).map(s => s.win).join() === 'true,false' && seatsFor(30).every(s => s.side === 'R' || s.win), '32: double = window A + aisle B; 30 / 31 LH all window seats');
  check([30, 32].every(n => seatsFor(n as 30 | 32).filter(s => s.side === 'R').map(s => s.id + s.sta).join() === SEATS.filter(s => s.side === 'R').map(s => s.id + s.sta).join()), 'RH 10 doubles identical in every layout');
  check(STATIONS.slice(3, 7).every((st, z) => st.sta === zoneSta(z)), 'zone station arms stay the 31-layout centroids (aircraft.cfg unchanged)');
  for (const n of [30, 32] as const) {
    const l = { ...defaultLoad(n), bags: 10, fuel: 4000, taxi: 200, trip: 1500 as number | null }; l.seats = autoSeat(n, n);
    const r = compute(l), sumSt = r.stationLb.reduce((a, b) => a + b, 0), live = fromStations(r.stationLb, 4000);
    check(r.pax === n && l.seats.length === n && sumSt === r.zfw.lb - EMPTY.lb && near(live.zfw.mac, r.zfw.mac, 0.05),
      `${n}: full cabin ${r.pax} pax, stations add up, live CG from the zone stations within 0.05 % MAC (${live.zfw.mac.toFixed(2)} / ${r.zfw.mac.toFixed(2)})`);
    const k = { ...defaultLoad(n), paxWt: 175, bagWt: 55, bags: 20, fuel: 4709, taxi: 300, trip: 1941 as number | null }, s = seatForCg(k, 20), q = compute({ ...k, seats: s });
    check(s.length === n && q.pax === 20 && q.ok && cgMargin(q) >= CG_MARGIN, `${n}: CG re-seat of the author's KCVG load works (margin ${cgMargin(q).toFixed(1)})`);
    const p = makePlan({ ...l, seats: autoSeat(n, n) });
    check(p.pax === n && p.zones.length === n && p.zones.every(z => z >= 0 && z <= 3), `${n}: GSX plan boards ${p.pax} passengers by zone`);
  }
  const l31 = { ...defaultLoad(), seats: autoSeat(31) }, w30 = withLayout(l31, 30), w32 = withLayout({ ...defaultLoad(), seats: autoSeat(20) }, 32);
  check(w30.layout === 30 && w30.seats.length === 30 && w30.seats.filter(v => v).length === 30 && w32.layout === 32 && w32.seats.length === 32 && w32.seats.filter(v => v).length === 20,
    'layout change: 31 full -> 30 seats 30 pax (capped); 20 pax -> 32 layout keeps 20');
  const part = [3, 7, 13, 22].every(n => { const l = { ...defaultLoad(), seats: autoSeat(n) }; l.seats = l.seats.map((v, i) => v || (i % 5 === 0)); const r = compute(l);
    return near(fromStations(r.stationLb, 0).zfw.mac, r.zfw.mac, 0.05) && r.stationLb.reduce((a, b) => a + b, 0) === r.zfw.lb - EMPTY.lb; });
  check(part, 'uneven 31-layout loads: the zone stations carry the exact passenger moment (live CG within 0.05 % MAC), integer lb, total kept');
  const old = { ...defaultLoad(), layout: undefined, seats: autoSeat(12) }, ro = compute(old);
  check(ro.pax === 12, 'a saved load without a layout reads as 31 seats'); }
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
