// v1.83 LOC course frame bench (the author 2026-11-16: 'LOC still hugs the left side'; s2 approaches 38-48 ft left in calm air at KCAE IVYK).
// Kinematic replay of a coupled localizer approach: localizer true course 284.73 (NAV LOCALIZER 291.70 by the station's NAV MAGVAR 6.97 W),
// aircraft MAGVAR 7.63 W (-7.63), 120 kt TAS, bank hold first-order 1.2 s, wind none / 15 kt crosswind; distance to the antenna from
// NAV DME.  Old law (v1.82: station-magnetic course vs aircraft-magnetic track) against the new one (true course vs true track).
// Run: esbuild --bundle --platform=node test/loc_magvar_bench.ts --outfile=/tmp/lmb.js && node /tmp/lmb.js
import * as NEW from '../ts/src/systems/IlsLaw';
import * as OLD from './_IlsLaw_pre';
const V: Record<string, number> = {};
(globalThis as any).SimVar = { GetSimVarValue: (n: string) => (n in V ? V[n] : 0), SetSimVarValue: () => Promise.resolve() };
const D2R = Math.PI / 180;
let fails = 0; const check = (c: boolean, m: string): void => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) { fails++; } };
function run(law: typeof NEW, locMag: number, navMv: number, mv: number, wind: number, x0: number): number[] {
  const crsT = 284.73; let x = x0, along = 60000, trk = crsT, hdg = crsT, bank = 0;      // x ft right of the course, along ft to the antenna
  const tas = 120, dt = 0.1; const out: number[] = [];
  for (let t = 0; t < 400; t += dt) {
    V['NAV LOCALIZER:1'] = locMag; V['NAV MAGVAR:1'] = navMv; V['MAGVAR'] = mv; V['NAV OBS:1'] = 292;
    V['NAV HAS DME:1'] = 1; V['NAV DME:1'] = Math.hypot(along, x) / 6076.12; V['NAV RADIAL ERROR:1'] = -Math.asin(x / Math.hypot(along, x)) / D2R;
    V['GPS GROUND TRUE TRACK'] = (trk + 360) % 360; V['GPS GROUND MAGNETIC TRACK'] = (trk - mv + 360) % 360; V['AIRSPEED TRUE'] = tas;
    const cmd = law.locBank(law.locInputs(), 25);
    bank += (cmd - bank) * dt / 1.2;
    const v = tas * 0.514444, rate = -Math.tan(bank * D2R) * 9.80665 / v / D2R;   // deg/s, + = right
    hdg += rate * dt; const hdgT = hdg;
    // ground velocity = air velocity along the heading + crosswind from the left (wind kt pushing right = +x)
    const gx = v * Math.sin((hdgT - crsT) * D2R) + wind * 0.514444, gy = v * Math.cos((hdgT - crsT) * D2R);
    trk = crsT + Math.atan2(gx, gy) / D2R; x += gx * dt / 0.3048; along -= gy * dt / 0.3048;
    if (t > 200) { out.push(x); }
  }
  return out;
}
const mean = (a: number[]): number => a.reduce((s, v) => s + v, 0) / a.length;
for (const wind of [0, 15]) {
  const o = mean(run(OLD as any, 291.70, 6.97, -7.63, wind, 300)), n = mean(run(NEW, 291.70, 6.97, -7.63, wind, 300));
  console.log(`wind ${wind} kt: steady cross-track old ${o.toFixed(1)} ft, new ${n.toFixed(1)} ft`);
  check(Math.abs(o) > 30, `old law reproduces the s2 offset (wind ${wind}): ${o.toFixed(1)} ft`);
  check(Math.abs(n) < 3, `new law on the centreline (wind ${wind}): ${n.toFixed(1)} ft`);
}
// up-to-date station (declination = present magvar): both laws agree
const o2 = mean(run(OLD as any, 292.36, 7.63, -7.63, 0, 300)), n2 = mean(run(NEW, 292.36, 7.63, -7.63, 0, 300));
check(Math.abs(o2) < 3 && Math.abs(n2) < 3, `station declination = magvar: old ${o2.toFixed(1)} / new ${n2.toFixed(1)} ft`);
// no localizer course -> course pointer (aircraft magnetic 292.36) + MAGVAR
const n3 = mean(run(NEW, 0, 0, -7.63, 0, 300));
console.log(`fallback (course pointer 292, no LOC course): ${n3.toFixed(1)} ft (0.36 deg pointer rounding -> ~21 ft expected)`);
check(Math.abs(n3) < 30, 'fallback course pointer within the rounding of a whole-degree pointer');
console.log(fails ? `${fails} FAIL` : 'ALL PASS');
