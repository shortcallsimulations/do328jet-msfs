// TCAS bench (traffic + weather build): the RT-910 model on the msfs-sdk TCAS II logic with the EFB test intruders.  Run from sys/test:
//   node fms_build.mjs tcas_bench.ts /tmp/claude-0/b/tcas_bench.js && node /tmp/claude-0/b/tcas_bench.js
import './sim_shim';
import { SV } from './sim_shim';
import { GROUND_BAND_FT, TcasComputer, onGround } from '../ts/src/fms/tcas/TcasComputer';
import { NO_RED_HI, NO_RED_LO, TC, TCAS_VOICE, TMODE, TcasPub, raAural, raBands, tagText } from '../ts/src/shared/TcasDefs';

// the msfs-sdk (data/SimVars.ts) replaces SimVar.GetSimVarValue / SetSimVarValue with versions on the sim's 'simvar' object: back to the shim
{ const g = globalThis as unknown as { SimVar: Record<string, unknown> };
  const fast = g.SimVar.GetSimVarValueFastReg as (id: number) => number;
  (globalThis as unknown as { simvar: unknown }).simvar = { getValueReg: (id: number) => fast(id), getValueReg_String: () => '' };
  g.SimVar.GetSimVarValue = (n: string) => SV[n] ?? 0; g.SimVar.SetSimVarValue = (n: string, _u: string, v: number) => { SV[n] = v; return Promise.resolve(); }; }
let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
let T = 1_700_000_000_000;
(Date as unknown as { now: () => number }).now = () => T;
const sleep0 = (): Promise<void> => new Promise(r => setImmediate(r));

// ---------------------------------------------------------------- pure functions
{
  const b = raBands('Climb', null);
  check('bands climb', b.redLo === 1500 && b.redHi === NO_RED_HI && b.grnLo === 1500 && b.grnHi === 2000, JSON.stringify(b));
  const d = raBands('DoNotDescend500', null);
  check('bands preventive', d.redLo === -500 && d.grnLo === d.grnHi, JSON.stringify(d));
  const m = raBands('Climb', 'DoNotClimb2000');
  check('bands multi-threat', m.redLo === 1500 && m.redHi === 2000, JSON.stringify(m));
  const r = raBands('ReduceClimb', null);
  check('bands reduce climb', r.redHi === 0 && r.grnLo === -500 && r.grnHi === 0 && r.redLo === NO_RED_LO, JSON.stringify(r));
  check('aural initial climb', raAural(null, 'Climb') === 'R_CLIMB');
  check('aural crossing', raAural(null, 'CrossingDescend') === 'R_DESCEND_X');
  check('aural strengthen', raAural('Climb', 'IncreaseClimb') === 'R_INC_CLIMB');
  check('aural reversal', raAural('Descend', 'ReversalClimb') === 'R_CLIMB_NOW');
  check('aural weaken', raAural('Climb', 'DoNotDescend0') === 'R_ADJUST');
  check('aural preventive', raAural(null, 'DoNotClimb500') === 'R_MONITOR');
  check('aural clear', raAural('Climb', 'Clear') === 'R_CLEAR' && raAural(null, null) === null && raAural('Climb', 'Climb') === null);
  check('tags', tagText(240, 0, false) === '+02' && tagText(-1100, 0, false) === '-11' && tagText(0, 22480, true) === '225');
}

// ---------------------------------------------------------------- own aircraft
const own = { lat: 45, lon: -93, alt: 10000, vs: 0, gs: 250, trk: 0, ra: 9000 };
function simvars(): void {
  SV['PLANE LATITUDE'] = own.lat; SV['PLANE LONGITUDE'] = own.lon; SV['PLANE ALTITUDE'] = own.alt; SV['PRESSURE ALTITUDE'] = own.alt;
  SV['INDICATED ALTITUDE'] = own.alt; SV['RADIO HEIGHT'] = own.ra; SV['VERTICAL SPEED'] = own.vs; SV['GROUND VELOCITY'] = own.gs;
  SV['GPS GROUND TRUE TRACK'] = own.trk; SV['PLANE HEADING DEGREES TRUE'] = own.trk; SV['SIM ON GROUND'] = 0;
  SV['VELOCITY WORLD X'] = own.gs * Math.sin(own.trk * Math.PI / 180); SV['VELOCITY WORLD Z'] = own.gs * Math.cos(own.trk * Math.PI / 180);
  SV['E:ABSOLUTE TIME'] = T / 1000;
}
function fly(dt: number, tgtVs: number | null): void {
  if (tgtVs !== null) { const acc = 0.25 * 32.2 * 60 * dt; own.vs += Math.max(-acc, Math.min(acc, tgtVs - own.vs)); }   // 0.25 g pull
  own.lat += own.gs * Math.cos(own.trk * Math.PI / 180) * dt / 3600 / 60;
  own.alt += own.vs * dt / 60; own.ra += own.vs * dt / 60;
}
SV['ELECTRICAL BUS VOLTAGE:19'] = 115; SV['L:DO328_XPDR_MODE'] = 4;
const pubs: TcasPub[] = [];
const tc = new TcasComputer(async () => [], p => pubs.push(p));
const voices: string[] = []; let vseq: number | undefined;
async function run(sec: number, follow = true, log = false): Promise<void> {
  for (let k = 0; k < sec * 20; k++) {
    T += 50; simvars();
    tc.update(T);
    await sleep0();
    if (SV[TC.VSEQ] !== undefined && SV[TC.VSEQ] !== vseq) { vseq = SV[TC.VSEQ]; voices.push(TCAS_VOICE[SV[TC.VOICE] - 1] + '@' + ((T % 1e6) / 1000).toFixed(1)); }
    // pilot follows the RA (5 s reaction, 0.25 g) to the middle of the green band / out of the red
    let tgt: number | null = null;
    if (follow && SV[TC.RA] > 0.5 && tc.mode !== TMODE.TEST) {
      const lo = SV[TC.GRN_LO], hi = SV[TC.GRN_HI];
      if (hi > lo) { tgt = (lo + hi) / 2; } else if (own.vs < SV[TC.RED_LO]) { tgt = SV[TC.RED_LO]; } else if (own.vs > SV[TC.RED_HI]) { tgt = SV[TC.RED_HI]; }
    }
    fly(0.05, tgt);
    if (log && k % 20 === 0) { console.log(`  t=${((T % 1e6) / 1000).toFixed(0)} RA=${tc.primaryType} TA=${SV[TC.TA_N]} RAn=${SV[TC.RA_N]} vs=${own.vs.toFixed(0)} alt=${own.alt.toFixed(0)}`); }
  }
}

(async () => {
  // power-on self test: 'TCAS TEST' after 2 s, 'TCAS PASS' after 8 s, PFD bands, no MFD pattern
  await run(1.5);
  check('POST: mode TEST', SV[TC.MODE] === TMODE.TEST || SV[TC.MODE] === TMODE.TARA, String(SV[TC.MODE]));
  await run(1.5);
  check('POST: TEST mode + PFD bands', SV[TC.MODE] === TMODE.TEST && SV[TC.RA] === 1 && SV[TC.RED_HI] === 2000, `${SV[TC.MODE]} ${SV[TC.RA]}`);
  check('POST: no MFD pattern', SV[TC.TEST_MFD] === 0);
  await run(8);
  check('POST: aurals', voices.join(' ').replace(/@[\d.]+/g, '') === 'R_TEST R_PASS', voices.join(' '));
  check('POST: back to TA/RA', SV[TC.MODE] === TMODE.TARA && SV[TC.RA] === 0);
  // commanded test (RMU TST)
  voices.length = 0; SV[TC.TEST_N] = 1; await run(1);
  check('PAST: MFD pattern', SV[TC.TEST_MFD] === 1 && SV[TC.MODE] === TMODE.TEST);
  await run(8);
  check('PAST: aurals', voices.join(' ').replace(/@[\d.]+/g, '') === 'R_TEST R_PASS', voices.join(' '));

  // head-on co-altitude intruder 7 NM ahead, 250 kt each way: TA ~35-48 s before CPA, RA ~25-35 s, clear of conflict after
  voices.length = 0; pubs.length = 0;
  SV[TC.SIM] = 1;
  let taT = -1, raT = -1, raType = '', maxLvl = 0;
  for (let s = 0; s < 120; s++) {
    await run(1);
    const p = pubs[pubs.length - 1];
    const lvl = p && p.tgts.length ? p.tgts[0].lvl : -1; maxLvl = Math.max(maxLvl, lvl);
    if (taT < 0 && SV[TC.TA_N] > 0) { taT = s; }
    if (raT < 0 && tc.primaryType) { raT = s; raType = tc.primaryType; console.log(`  RA ${raType} at ${s}s, bands ${SV[TC.RED_LO]}/${SV[TC.RED_HI]} green ${SV[TC.GRN_LO]}..${SV[TC.GRN_HI]}`); }
  }
  const cpa = 7 / 500 * 3600;                        // ~50 s
  console.log(`  TA at ${taT}s, RA at ${raT}s (CPA ~${cpa.toFixed(0)}s); voices ${voices.join(' ')}`);
  check('head-on: TA first', taT >= 0 && taT <= cpa - 30, `TA ${taT}s`);
  check('head-on: RA after TA', raT > taT && raT <= cpa - 15, `RA ${raT}s ${raType}`);
  check('head-on: aurals TRAFFIC, RA, CLEAR', voices[0].startsWith('R_TRAFFIC') && voices.some(v => /R_(CLIMB|DESCEND)/.test(v)) && voices[voices.length - 1].startsWith('R_CLEAR'), voices.join(' '));
  check('head-on: RA symbol published', maxLvl === 3);
  check('head-on: lamps off after', SV[TC.ALRT] === 0 && SV[TC.RA] === 0);
  check('intruder passed: other traffic', pubs[pubs.length - 1].tgts.length === 1 && pubs[pubs.length - 1].tgts[0].lvl === 0, JSON.stringify(pubs[pubs.length - 1].tgts));
  await run(35);
  check('test intruder removed after 150 s', pubs[pubs.length - 1].tgts.length === 0 && SV[TC.SIM] === 0, String(pubs[pubs.length - 1].tgts.length));

  // TA ONLY selected: same geometry - TA only, no RA, 'TRAFFIC' only
  voices.length = 0; SV[TC.SIM] = 0; await run(1); SV['L:DO328_XPDR_MODE'] = 3; SV[TC.SIM] = 1;
  let anyRa = false;
  for (let s = 0; s < 70; s++) { await run(1); if (tc.primaryType) { anyRa = true; } }
  check('TA ONLY: no RA', !anyRa && SV[TC.MODE] === TMODE.TAONLY);
  check('TA ONLY: TRAFFIC only', voices.join(' ').replace(/@[\d.]+/g, '') === 'R_TRAFFIC', voices.join(' '));

  // low altitude (900 ft RA): automatic TA ONLY with TA/RA selected
  voices.length = 0; SV[TC.SIM] = 0; await run(1); SV['L:DO328_XPDR_MODE'] = 4; own.alt = 1900; own.ra = 900; SV[TC.SIM] = 1;
  anyRa = false;
  for (let s = 0; s < 70; s++) { await run(1, false); own.alt = 1900; own.ra = 900; own.vs = 0; if (tc.primaryType) { anyRa = true; } }
  check('below 1000 ft: no RA', !anyRa, voices.join(' '));
  check('below 1000 ft: TRAFFIC heard (above 500 ft)', voices.some(v => v.startsWith('R_TRAFFIC')), voices.join(' '));

  // standby: nothing tracked, mode 1
  SV[TC.SIM] = 0; SV['L:DO328_XPDR_MODE'] = 2; await run(2);
  check('standby: TCAS OFF + no traffic', SV[TC.MODE] === TMODE.STBY && pubs[pubs.length - 1].tgts.length === 0);
  // no power
  SV['ELECTRICAL BUS VOLTAGE:19'] = 0; await run(1);
  check('no power', SV[TC.MODE] === TMODE.NOPWR && SV[TC.ALRT] === 0);
  // on-ground band (v1.18: 360 ft, FAA TCAS II v7.1 booklet): own 2,000 ft baro at 1,500 ft radio altitude -> ground estimate 500 ft
  check('ground band is 360 ft', GROUND_BAND_FT === 360);
  check('intruder 359 ft above the ground: on-ground', onGround({ ra: 1500, alt: 2000 }, 500 + 359));
  check('intruder 361 ft above the ground: tracked', !onGround({ ra: 1500, alt: 2000 }, 500 + 361));
  check('intruder 370 ft above the ground: tracked (was on-ground at 380)', !onGround({ ra: 1500, alt: 2000 }, 500 + 370));
  check('own radio altitude 1,750 ft or more: nothing filtered', !onGround({ ra: 1750, alt: 2250 }, 500 + 100));
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
  process.exit(fails ? 1 : 0);
})();
