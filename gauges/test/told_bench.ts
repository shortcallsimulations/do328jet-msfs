// Offline test of the v0.55 take-off / landing data model (shared/Told.ts): the documented anchors it was built on, the rules, distances,
// N1 and the METAR parser.
// Run: esbuild --bundle --platform=node test/told_bench.ts --outfile=test/told_bench.js && node test/told_bench.js
import { TOLD, atmos, landing, metarToWx, parseMetar, takeoff, toN1, vsr, windComp } from '../ts/src/shared/Told';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const KG = 1 / 0.45359237;
const SL = { elevFt: 0, qnhHpa: 1013.25, oatC: 15, windFromT: 0, windKt: 0, crsT: 0, lenM: 3000, slopePct: 0, wet: false };

// ---------------------------------------------------------------- anchors
check(Math.abs(vsr(11200, 32) - 80.5) < 1.0, `flaps 32 VSR at 11,200 kg ${vsr(11200, 32).toFixed(1)} kt (FlightGlobal pusher 80.5 kt)`);
check(Math.abs(vsr(11200, 0) - 103) < 3, `clean VSR at 11,200 kg ${vsr(11200, 0).toFixed(1)} kt (FlightGlobal pusher 103 kt)`);
const tMtow = takeoff(15660 * KG, 12, SL);
check(Math.abs(tMtow.v2 - 135) <= 2, `V2 at MTOW 15,660 kg flaps 12: ${tMtow.v2} kt (Eurocontrol 135)`);
check(Math.abs(tMtow.reqM - 1300) <= 5, `field length at MTOW, sea level ISA: ${tMtow.reqM} m (Eurocontrol 1,300)`);
const t125 = takeoff(12500 * KG, 12, SL);
check(Math.abs(t125.vr - 117) <= 1, `VR at 12,500 kg flaps 12: ${t125.vr} kt (FlightGlobal 117)`);
const l = landing(14090 * KG, 32, SL);
check(l.vref >= 109 && l.vref <= 115 && Math.abs(l.reqM - 1200) <= 10, `VREF 32 at MLW ${l.vref} kt (Eurocontrol Vat 115 typical), landing distance ${l.reqM} m (1,200)`);
const l20 = landing(14090 * KG, 20, SL);
check(Math.abs(l20.vref - (l.vref + 10)) <= 1, `VREF 20 = VREF 32 + 10 (QRH minimum approach speed): ${l20.vref} / ${l.vref}`);
check(Math.abs(Math.round(TOLD.K_REF * vsr(14090, 12)) - (l.vref + 20)) <= 1, 'flaps 12 VREF = VREF 32 + 20 (QRH)');
check(Math.abs(toN1(46, 15) - 97.0) < 0.15 && Math.abs(toN1(2042, 15.7) - 98.8) < 0.3, `T/O N1 ${toN1(46, 15)} % at sea level ISA / ${toN1(2042, 15.7)} % at 2,040 ft ISA+4 (sim: 97.0 / 98.8)`);
check(Math.abs(toN1(15000, -14.7) - 102.8) < 0.5, `T/O N1 at 15,000 ft ${toN1(15000, -14.7)} % (FlightGlobal 102.8)`);
// ---------------------------------------------------------------- rules
for (const kg of [10000, 12000, 14000, 15660]) {
  for (const fl of [12, 20]) {
    const t = takeoff(kg * KG, fl, SL);
    check(t.vr === Math.max(t.v2 - 4, Math.ceil(1.05 * TOLD.VMCA)) && t.v1 <= t.vr && t.v1 >= TOLD.VMCG && t.v2 >= Math.ceil(1.1 * TOLD.VMCA) && t.vsec >= t.v2 + 10,
      `${kg} kg flaps ${fl}: V1 ${t.v1} <= VR ${t.vr} = V2 ${t.v2} - 4, VSEC ${t.vsec}`);
  }
}
const light = takeoff(9000 * KG, 20, SL);
check(light.vmcLimited && light.v2 === Math.ceil(1.1 * TOLD.VMCA), `9,000 kg flaps 20: V2 ${light.v2} set by 1.1 VMCA`);
const wet = takeoff(14000 * KG, 12, { ...SL, wet: true }), dry = takeoff(14000 * KG, 12, SL);
check(wet.v1 === dry.vr - TOLD.WET_V1 && wet.reqM > dry.reqM, `wet: V1 ${wet.v1} (dry ${dry.v1}), ${wet.reqM} m vs ${dry.reqM} m`);
check(takeoff(14000 * KG, 20, SL).reqM < dry.reqM && takeoff(14000 * KG, 20, SL).v2 < dry.v2, 'flaps 20: lower speeds, shorter field length');
// ---------------------------------------------------------------- wind / atmosphere
const wc = windComp(270, 20, 240);
check(Math.abs(wc.head - 17.3) < 0.1 && Math.abs(wc.cross - 10) < 0.1, `wind 270/20 on runway 240: head ${wc.head.toFixed(1)}, cross ${wc.cross.toFixed(1)} from the right`);
const hw = takeoff(14000 * KG, 12, { ...SL, windFromT: 0, windKt: 20 }), tw = takeoff(14000 * KG, 12, { ...SL, windFromT: 180, windKt: 10 });
check(hw.reqM < dry.reqM && tw.reqM > dry.reqM && !hw.tailLimit && !tw.tailLimit, `20 kt headwind ${hw.reqM} m, 10 kt tailwind ${tw.reqM} m (still at the limit)`);
check(takeoff(14000 * KG, 12, { ...SL, windFromT: 180, windKt: 12 }).tailLimit, '12 kt tailwind: above the 10 kt limit');
const den = atmos(5434, 1013.25, 32);
check(Math.abs(den.paFt - 5434) < 1 && den.sigma < 0.8 && Math.abs(den.isaDev - 27.8) < 0.5, `5,434 ft / 32 C: ISA +${den.isaDev.toFixed(1)}, sigma ${den.sigma.toFixed(3)}`);
const hot = takeoff(15000 * KG, 12, { ...SL, elevFt: 5434, oatC: 32, lenM: 2000 });
check(hot.rwyLimit && hot.maxWLb < 15000 * KG && hot.v2 === takeoff(15000 * KG, 12, SL).v2, `hot and high on 2,000 m: RWY LIMIT (${hot.reqM} m), max ${Math.round(hot.maxWLb / KG)} kg; V2 the same (KIAS)`);
check(toN1(5434, 32) < toN1(5434, 20) + 1.5 && toN1(0, 45) < toN1(0, 30) + 1, `above the flat-rate corner N1 stops climbing: ${toN1(0, 30)} / ${toN1(0, 45)} %`);
const ldWet = landing(13000 * KG, 32, { ...SL, wet: true }), ldDry = landing(13000 * KG, 32, SL);
check(Math.abs(ldWet.reqM / ldDry.reqM - 1.15) < 0.01, `landing wet x1.15: ${ldWet.reqM} / ${ldDry.reqM} m`);
const gust = landing(13000 * KG, 32, { ...SL, windFromT: 0, windKt: 20, gustKt: 10 });
check(gust.vapp === gust.vref + 20, `20 kt headwind gusting 30: APP = VREF + 20 (max) -> ${gust.vapp}`);
check(landing(13000 * KG, 32, SL).vapp === ldDry.vref + 5, 'calm: APP = VREF + 5');
// ---------------------------------------------------------------- METAR
const m1 = parseMetar('KDEN 111853Z 22012G20KT 10SM FEW040 32/M02 A3012 RMK AO2');
check(m1.windFromT === 220 && m1.windKt === 12 && m1.gustKt === 8 && m1.oatC === 32 && m1.qnhHpa === 1020, 'METAR KDEN: 220/12G20, 32 C, A3012 -> 1020 hPa');
const m2 = parseMetar('EDDM 111850Z VRB03KT CAVOK M02/M05 Q1023 NOSIG');
check(m2.windKt === 3 && m2.oatC === -2 && m2.qnhHpa === 1023, 'METAR EDDM: VRB03, M02, Q1023');

// v0.84: the sim's METAR object for the airport (EFB 'Sim weather' in flight) - structured fields first, METAR text as the fallback
{ const w1 = metarToWx({ windDir: 290, windSpeed: 15, gust: 24, windSpeedUnits: 0, temp: 3, altimeterA: 30.12, metarString: 'KCLE 191651Z 29015G24KT 10SM BKN045 03/M04 A3012' }, 5);
  check(w1.windFromT === 290 && w1.windKt === 15 && w1.gustKt === 9 && w1.oatC === 3 && w1.qnhHpa === 1020 && w1.t === 5 && w1.metar.startsWith('KCLE'),
    `sim METAR KCLE 29015G24KT 03 A3012 -> ${JSON.stringify(w1)}`);
  const w2 = metarToWx({ windDir: 240, windSpeed: 8, windSpeedUnits: 1, temp: -2, altimeterQ: 1008.6, metarString: 'EDDM 191650Z 24008MPS M02/M05 Q1009' }, 0);
  check(w2.windKt === 16 && w2.gustKt === 0 && w2.oatC === -2 && w2.qnhHpa === 1009, `sim METAR m/s + Q -> ${JSON.stringify(w2)}`);
  const w3 = metarToWx({ metarString: 'KXYZ 191650Z 18012KT M01/M03 A2992' }, 0);
  check(w3.windFromT === 180 && w3.windKt === 12 && w3.oatC === -1 && w3.qnhHpa === 1013, `sim METAR text only -> ${JSON.stringify(w3)}`);
  const w4 = metarToWx({ windSpeed: 3, windDir: 100, vrb: true, windSpeedUnits: 0, metarString: '' }, 0);
  check(w4.windFromT === 0 && w4.windKt === 3 && w4.oatC === undefined && w4.qnhHpa === undefined, `VRB, no temp / altimeter -> ${JSON.stringify(w4)}`); }
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
if (fails) { process.exitCode = 1; }
