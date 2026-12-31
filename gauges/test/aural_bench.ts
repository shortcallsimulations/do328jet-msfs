// Aural alerts + EGPWS bench (2026-10-09).  Run from sys/test:
//   node fms_build.mjs aural_bench.ts /tmp/claude-0/b/aural_bench.js && node /tmp/claude-0/b/aural_bench.js
// Part 1: sound channels (priority, preemption, one-shot timing, gaps).  Part 2: Egpws modes 1-7, callouts, terrain clearance floor,
// look-ahead (fixture terrain), self-test.  Part 3: AuralLogic on the sim shim (FWC tones, altitude alert, power).
import { SV } from './sim_shim';
import { AURAL } from '../ts/src/shared/AuralTable';
import { Channel, GAP } from '../ts/src/systems/Aural';
import { Apt, Egpws, Flta, GpwsIn, VPRI, INTERRUPT_PRI, m1Pull, m1Sink, m2a, tcfFloor, destPoint } from '../ts/src/systems/Egpws';
import { AuralLogic } from '../ts/src/systems/AuralLogic';
import { BUS } from '../ts/src/shared/ElecTopology';
import KDAB_FINALS from './kdab_finals.json';

let fails = 0;
const check = (name: string, ok: boolean, info = ''): void => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${info ? ' - ' + info : ''}`); if (!ok) { fails++; } };
const store: Record<string, string> = {};
(globalThis as any).GetStoredData = (k: string) => store[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string) => { store[k] = v; };

(async () => {
  // =================================================================================== 1. channels
  {
    const lv: Record<string, number> = {}; const log: string[] = [];
    const set = (k: string, v: number): void => { lv[k] = v; log.push(`${k.replace('L:DO328_SND_', '')}=${v}`); };
    const ch = new Channel(set, INTERRUPT_PRI);
    let t = 0;
    ch.say('C_500', VPRI.C_500, t); ch.update(t);
    check('one-shot starts', lv[AURAL.C_500.lvar] === 1);
    t += 300; ch.say('V_PULLUP', VPRI.V_PULLUP, t); ch.update(t);
    check('PULL UP (warning) interrupts a callout', lv[AURAL.C_500.lvar] === 0 && lv[AURAL.V_PULLUP.lvar] === 1, log.join(' '));
    t += AURAL.V_PULLUP.ms + 200; ch.update(t);
    check('one-shot ends after its length + 150 ms', lv[AURAL.V_PULLUP.lvar] === 0);
    ch.say('V_PULLUP', VPRI.V_PULLUP, t); ch.update(t);
    check('same clip waits the gap before restarting', lv[AURAL.V_PULLUP.lvar] === 0);
    t += GAP; ch.update(t);
    check('...then restarts (new rising edge)', lv[AURAL.V_PULLUP.lvar] === 1);
    t += 3000; ch.update(t);
    ch.say('V_GLIDESLOPE', VPRI.V_GLIDESLOPE, t); ch.update(t); t += 100; ch.say('V_SINKRATE', VPRI.V_SINKRATE, t); ch.update(t);
    check('a caution does not interrupt another caution', lv[AURAL.V_GLIDESLOPE.lvar] === 1 && lv[AURAL.V_SINKRATE.lvar] !== 1);
    t += AURAL.V_GLIDESLOPE.ms + 200; ch.update(t); t += 50; ch.update(t);
    check('queued SINK RATE plays next', lv[AURAL.V_SINKRATE.lvar] === 1);
    // tones: loops preempted by a chime and resumed
    const tl: Record<string, number> = {}; const tc = new Channel((k, v) => { tl[k] = v; });
    t = 0; tc.hold('T_HILO', 9, true); tc.update(t);
    check('gear hi/lo loop starts', tl[AURAL.T_HILO.lvar] === 1);
    t += 500; tc.say('T_SINGLE', 3, t); tc.update(t);
    check('single chime preempts the loop', tl[AURAL.T_HILO.lvar] === 0 && tl[AURAL.T_SINGLE.lvar] === 1);
    t += AURAL.T_SINGLE.ms + 200; tc.update(t); tc.update(t + 200);
    check('loop resumes after the chime', tl[AURAL.T_HILO.lvar] === 1);
    tc.hold('T_HILO', 9, false); tc.update(t + 300);
    check('loop stops when no longer wanted', tl[AURAL.T_HILO.lvar] === 0);
    tc.say('T_CCHORD', 7, t + 400); tc.update(t + 400 + 3000);
    check('stale request (> 2.5 s) dropped', tl[AURAL.T_CCHORD.lvar] !== 1);
  }

  // =================================================================================== 2. EGPWS
  const said: { t: number; id: string }[] = [];
  let T = 0;
  const base = (): GpwsIn => ({ now: T, powered: true, onGround: false, ra: 2500, baroAlt: 5000, mslAlt: 5000, vs: 0, ias: 200, tas: 220, gs: 220,
    trk: 90, lat: 45, lon: -93, bank: 0, gearDown: false, flapsLanding: false, flapOvrd: false, ils: false, gsDev: 0, locDev: 0,
    frontCourse: true, dh: 0, mda: false, callouts: 2, terrInhib: false, tailwind: 0, upwind: 0 });
  const mk = (flta: Flta | null = null): Egpws => new Egpws(id => said.push({ t: T, id }), flta);
  const run = (g: Egpws, secs: number, f: (i: GpwsIn, s: number) => void, apts: Apt[] = []): void => {
    for (let k = 0; k < secs * 10; k++) { T += 100; const i = base(); f(i, k / 10); i.now = T; g.update(i, apts); }
  };
  const got = (id: string, since: number): boolean => said.some(s => s.id === id && s.t > since);
  const anns = (g: Egpws): number => g.out.ann;

  check('Mode 1 envelope points', Math.abs(m1Sink(1000) - 2604) < 5 && Math.abs(m1Pull(1000) - 3907) < 5, `${m1Sink(1000).toFixed(0)} / ${m1Pull(1000).toFixed(0)}`);
  { // Mode 1
    const g = mk(); const t0 = T;
    run(g, 1, i => { i.ra = 1000; });
    run(g, 2, i => { i.ra = 1000; i.vs = -3000; });
    check('Mode 1: 3000 fpm at 1000 ft -> SINK RATE + GND PROX', got('V_SINKRATE', t0) && anns(g) === 1);
    const t1 = T; run(g, 2, i => { i.ra = 900; i.vs = -4500; });
    check('Mode 1: 4500 fpm at 900 ft -> PULL UP + PULL UP box', got('V_PULLUP', t1) && anns(g) === 2);
  }
  { // Mode 2A: level, terrain rising 3500 fpm from 1200 ft RA
    const g = mk(); const t0 = T; let ra = 1200;
    run(g, 2, i => { i.ra = ra; });
    run(g, 8, i => { ra -= 3500 / 600; i.ra = ra; });
    const tt = said.find(s => s.id === 'V_TERRAIN2' && s.t > t0), pu = said.find(s => s.id === 'V_PULLUP' && s.t > t0);
    check('Mode 2A: TERRAIN TERRAIN then PULL UP (after the first clip)', !!tt && !!pu && pu!.t - tt!.t >= AURAL.V_TERRAIN2.ms, `${tt?.t} ${pu?.t} thr ${m2a(800).toFixed(0)}`);
  }
  { // Mode 3: take-off, climb to 400 ft, sink 60 ft
    const g = mk(); let t0 = T;
    run(g, 1, i => { i.onGround = true; i.ra = 0; i.baroAlt = 1000; });
    let h = 1000;
    run(g, 16, i => { h += 1500 / 600; i.ra = h - 1000; i.baroAlt = h; i.vs = 1500; i.gearDown = true; i.ias = 140; });
    t0 = T;
    run(g, 6, i => { h -= 600 / 600; i.ra = h - 1000; i.baroAlt = h; i.vs = -600; i.gearDown = false; i.ias = 150; });
    check("Mode 3: altitude loss after take-off -> DON'T SINK", got('V_DONTSINK', t0), `h ${h.toFixed(0)}`);
  }
  { // Mode 4A / 4B
    const g = mk(); const t0 = T;
    run(g, 1, i => { i.ra = 1500; });
    run(g, 2, i => { i.ra = 450; i.ias = 150; i.vs = -500; });
    check('Mode 4A: gear up 450 ft 150 kt -> TOO LOW GEAR', got('V_TOOLOW_GEAR', t0));
    const g2 = mk(); const t1 = T;
    run(g2, 1, i => { i.ra = 1500; });
    run(g2, 2, i => { i.ra = 450; i.ias = 220; i.vs = -500; });
    check('Mode 4A: gear up 450 ft 220 kt -> TOO LOW TERRAIN', got('V_TOOLOW_TERRAIN', t1));
    const g3 = mk(); const t2 = T;
    run(g3, 1, i => { i.ra = 1500; });
    run(g3, 2, i => { i.ra = 200; i.ias = 140; i.vs = -500; i.gearDown = true; });
    check('Mode 4B: gear down, flaps up, 200 ft 140 kt -> TOO LOW FLAPS', got('V_TOOLOW_FLAPS', t2));
    const g4 = mk(); const t3 = T;
    run(g4, 1, i => { i.ra = 1500; });
    run(g4, 2, i => { i.ra = 200; i.ias = 140; i.vs = -500; i.gearDown = true; i.flapOvrd = true; });
    check('Mode 4B: FLAPS OVR selected -> no TOO LOW FLAPS', !got('V_TOOLOW_FLAPS', t3));
  }
  { // Mode 5
    const g = mk(); const t0 = T;
    run(g, 1, i => { i.ra = 1500; });
    run(g, 4, i => { i.ra = 600; i.vs = -700; i.gearDown = true; i.flapsLanding = true; i.ils = true; i.gsDev = 1.6; i.locDev = 0.2; });
    check('Mode 5 soft: 1.6 dots below at 600 ft -> GLIDESLOPE (soft) + BELOW G/S', got('V_GLIDESLOPE_SOFT', t0) && g.out.belowGs);
    const t1 = T;
    run(g, 4, i => { i.ra = 250; i.vs = -700; i.gearDown = true; i.flapsLanding = true; i.ils = true; i.gsDev = 2.5; i.locDev = 0.2; });
    check('Mode 5 hard: 2.5 dots below at 250 ft -> GLIDESLOPE GLIDESLOPE', got('V_GLIDESLOPE', t1));
    const g2 = mk(); const t2 = T;
    run(g2, 1, i => { i.ra = 1500; });
    run(g2, 4, i => { i.ra = 600; i.vs = -700; i.gearDown = true; i.flapsLanding = true; i.ils = true; i.gsDev = 1.6; i.locDev = 2.5; });
    check('Mode 5: localizer beyond 2 dots -> no alert', !got('V_GLIDESLOPE_SOFT', t2) && !got('V_GLIDESLOPE', t2));
  }
  { // Mode 6 callouts FULL + minimums (DH 200)
    const g = mk(); const t0 = T; let ra = 1300;
    run(g, 1, i => { i.ra = ra; });
    run(g, 120, i => { ra = Math.max(0, ra - 750 / 600); i.ra = ra; i.vs = -750; i.gearDown = true; i.flapsLanding = true; i.dh = 200; i.callouts = 2; });
    const seq = said.filter(s => s.t >= t0 && s.id.startsWith('C_')).map(s => s.id.slice(2));
    check('Mode 6 FULL: 1000 500 400 300 APPRMIN 200 MIN 100 50 40 30 20 10', seq.join(' ') === '1000 500 400 300 APPRMIN 200 MIN 100 50 40 30 20 10', seq.join(' '));
    const g2 = mk(); const t1 = T; ra = 1300;
    run(g2, 1, i => { i.ra = ra; });
    run(g2, 120, i => { ra = Math.max(0, ra - 750 / 600); i.ra = ra; i.vs = -750; i.gearDown = true; i.flapsLanding = true; i.dh = 200; i.callouts = 0; });
    const seq2 = said.filter(s => s.t >= t1 && s.id.startsWith('C_')).map(s => s.id.slice(2));
    check('Mode 6 STANDARD (default): 1000 500 APPRMIN MIN 100 50 40 30 20 10', seq2.join(' ') === '1000 500 APPRMIN MIN 100 50 40 30 20 10', seq2.join(' '));
    const g4 = mk(); const t4 = T; ra = 1300;
    run(g4, 1, i => { i.ra = ra; });
    run(g4, 120, i => { ra = Math.max(0, ra - 750 / 600); i.ra = ra; i.vs = -750; i.gearDown = true; i.flapsLanding = true; i.dh = 200; i.callouts = 3; });
    const seq4 = said.filter(s => s.t >= t4 && s.id.startsWith('C_')).map(s => s.id.slice(2));
    check('Mode 6 BASIC: 500 APPRMIN MIN', seq4.join(' ') === '500 APPRMIN MIN', seq4.join(' '));
    // v1.13: rough terrain under the final (RA +-50 ft jumps, flight log 2026-10-20) -> FIVE HUNDRED once; a go-around re-arms it
    const g5 = mk(); const t5 = T; let rt = 760, k = 0;
    run(g5, 1, i => { i.ra = rt; });
    run(g5, 70, i => { rt -= 300 / 600; k++; i.ra = rt + 50 * Math.sign(Math.sin(k * 1.37)) * Math.abs(Math.sin(k * 0.71)); i.vs = -300; i.gearDown = true; i.flapsLanding = true; i.callouts = 0; });
    const n5 = said.filter(s => s.t >= t5 && s.id === 'C_500').length;
    check('Mode 6: FIVE HUNDRED once over rough terrain (RA +-50 ft)', n5 === 1, String(n5));
    const t6 = T;
    run(g5, 40, i => { rt += 1200 / 600; i.ra = rt; i.vs = 1200; i.gearDown = true; i.flapsLanding = true; i.callouts = 0; });
    run(g5, 80, i => { rt -= 700 / 600; i.ra = rt; i.vs = -700; i.gearDown = true; i.flapsLanding = true; i.callouts = 0; });
    const n6 = said.filter(s => s.t >= t6 && s.id === 'C_500').length;
    check('Mode 6: go-around re-arms FIVE HUNDRED', n6 === 1, String(n6));
    const g3 = mk(); const t2 = T; let h = 2000;
    run(g3, 1, i => { i.ra = 1500; i.baroAlt = h; });
    run(g3, 120, i => { h -= 750 / 600; i.ra = 1500; i.baroAlt = h; i.vs = -750; i.gearDown = true; i.dh = 1200; i.mda = true; i.callouts = 1; });
    const seq3 = said.filter(s => s.t >= t2 && s.id.startsWith('C_')).map(s => s.id.slice(2));
    check("Mode 6 '500' set: no minimums callouts (MDA 1200)", seq3.length === 0, seq3.join(' '));
  }
  { // bank angle
    const g = mk(); const t0 = T;
    run(g, 2, i => { i.ra = 2500; i.bank = 45; });
    check('Mode 6: 45 deg bank -> BANK ANGLE', got('V_BANKANGLE', t0));
    const g2 = mk(); const t1 = T;
    run(g2, 2, i => { i.ra = 2500; i.bank = 30; });
    check('Mode 6: 30 deg bank -> nothing', !got('V_BANKANGLE', t1));
  }
  { // Mode 7 windshear on approach: tailwind +20 kt over 4 s + 1500 fpm downdraft
    const g = mk(); const t0 = T; let tw = 0;
    run(g, 2, i => { i.ra = 800; i.gearDown = true; i.tas = 140; });
    run(g, 6, i => { tw = Math.min(20, tw + 0.5); i.ra = 800; i.gearDown = true; i.tas = 140; i.tailwind = tw; i.upwind = -1500; });
    check('Mode 7: windshear -> siren + WINDSHEAR x3 + red WIND SHEAR', got('V_WINDSHEAR', t0) && anns(g) === 4, `ann ${anns(g)}`);
    const g2 = mk(); const t1 = T;
    run(g2, 6, i => { i.ra = 800; i.gearDown = true; i.tas = 140; i.upwind = -200; });
    check('Mode 7: light downdraft (200 fpm) -> nothing', !got('V_WINDSHEAR', t1));
  }
  { // TCF: gear up, 250 ft, 3 NM from a threshold
    const rw = destPoint(45, -93, 90, 3);
    const apts: Apt[] = [{ id: 'KAAA', lat: rw.lat, lon: rw.lon, elevFt: 900, rwys: [{ lat: rw.lat, lon: rw.lon }] }];
    check('TCF floor 3 NM = 286 ft, 8 NM = 550 ft', Math.abs(tcfFloor(3) - 285.7) < 1 && Math.abs(tcfFloor(8) - 550) < 1);
    const g = mk(); const t0 = T;
    run(g, 1, i => { i.ra = 1500; }, apts);
    run(g, 2, i => { i.ra = 250; i.ias = 200; i.vs = -300; i.gearDown = true; i.flapsLanding = true; }, apts);
    check('TCF: 250 ft 3 NM out -> TOO LOW TERRAIN', got('V_TOOLOW_TERRAIN', t0));
    const g2 = mk(); const t1 = T;
    run(g2, 1, i => { i.ra = 1500; }, apts);
    run(g2, 2, i => { i.ra = 250; i.ias = 200; i.vs = -300; i.gearDown = true; i.flapsLanding = true; i.terrInhib = true; }, apts);
    check('TCF: TERR INHIB -> nothing', !got('V_TOOLOW_TERRAIN', t1));
  }
  { // look-ahead: level at 5000 ft MSL, 250 kt, ridge 5200 ft MSL 3 NM ahead (fixture terrain)
    const ridge = (dNm: number): number => (dNm > 2.6 && dNm < 3.4 ? 5200 : 1500) * 0.3048;
    let acLat = 45, acLon = -93;
    const terr = async (pts: { lat: number; lon: number }[], n: number): Promise<number[]> => {
      const out: number[] = []; const R = 3440.065;
      const [a, b] = pts; const dTot = Math.hypot((b.lat - a.lat) * 60, (b.lon - a.lon) * 60 * Math.cos(a.lat * Math.PI / 180)); void R;
      for (let k = 0; k < n; k++) {
        const f = k / (n - 1), lat = a.lat + (b.lat - a.lat) * f, lon = a.lon + (b.lon - a.lon) * f;
        const d = Math.hypot((lat - 45) * 60, (lon + 93) * 60 * Math.cos(45 * Math.PI / 180)) - Math.hypot((acLat - 45) * 60, (acLon + 93) * 60 * Math.cos(45 * Math.PI / 180));
        void dTot; out.push(ridge(Math.max(0, d) + Math.hypot((acLat - 45) * 60, (acLon + 93) * 60 * Math.cos(45 * Math.PI / 180))));
      }
      return out;
    };
    const fl = new Flta(terr); const g = mk(fl); const t0 = T;
    let states: number[] = [];
    let after3 = 0;
    for (let k = 0; k < 400 && after3 < 5; k++) {
      if (states.includes(3)) { after3++; }
      T += 100; const i = base(); i.now = T; i.ra = 2500; i.mslAlt = 5000; i.baroAlt = 5000; i.gs = 250; i.trk = 90;
      const dist = 250 * (T - t0) / 3600000; const p = destPoint(45, -93, 90, dist); acLat = p.lat; acLon = p.lon; i.lat = p.lat; i.lon = p.lon;
      g.update(i, []); await new Promise(r => setImmediate(r));
      if (states[states.length - 1] !== fl.state) { states.push(fl.state); }
    }
    const cs = said.find(s => s.id === 'V_CAUTION_TERRAIN' && s.t > t0), ws = said.find(s => s.id === 'V_TERRAIN_PULLUP' && s.t > t0);
    check('look-ahead: CAUTION TERRAIN, then TERRAIN TERRAIN PULL UP approaching a ridge 200 ft above', !!cs && !!ws && ws.t > cs.t,
      `${states.join(',')} caution at ${cs ? ((cs.t - t0) / 1000).toFixed(1) : '-'} s, warning at ${ws ? ((ws.t - t0) / 1000).toFixed(1) : '-'} s (ridge 2.6 NM = ${(2.6 / 250 * 3600).toFixed(0)} s)`);
  }
  { // v0.69b (the author, KTEX -> KDEN: 'ground prox was still going crazy on that last landing, and it always gives a warning just after
    // takeoff'): flat field at 9,070 ft, take-off climb and a 3 deg ILS to the same field, with and without the FMS runway data (the
    // systems host had none in the flight: GetStoredData undefined in its page -> readApts [] -> enroute RTC + no runway inhibit).
    const FIELD = 9070, flat = async (_p: { lat: number; lon: number }[], n: number): Promise<number[]> => new Array(n).fill(FIELD * 0.3048);
    const rwy = { lat: 45, lon: -93 }, apts: Apt[] = [{ id: 'KTEX', lat: 45, lon: -93, elevFt: FIELD, rwys: [rwy, destPoint(45, -93, 90, 1.2)] }];
    const step = async (g: Egpws, f: (i: GpwsIn) => void, a: Apt[]): Promise<void> => {
      T += 100; const i = base(); i.now = T; f(i); g.update(i, a); await new Promise(r => setImmediate(r));
    };
    const terrIds = ['V_CAUTION_TERRAIN', 'V_TERRAIN_PULLUP', 'V_PULLUP', 'V_TOOLOW_TERRAIN', 'V_TERRAIN', 'V_TERRAIN2', 'V_DONTSINK'];
    for (const withData of [false, true]) {
      // take-off: 3 s roll, lift-off at 120 kt from the threshold eastbound, climb 2,000 fpm to 1,600 ft RA, gear up at 20 ft
      const g = mk(new Flta(flat)); const t0 = T; let ra = 0, d = 0;
      for (let k = 0; k < 30; k++) { await step(g, i => { i.onGround = true; i.ra = 0; i.mslAlt = i.baroAlt = FIELD; i.ias = i.tas = i.gs = 110; i.gearDown = true; i.lat = rwy.lat; i.lon = rwy.lon; }, withData ? apts : []); }
      for (let k = 0; k < 520; k++) {
        ra += 2000 / 600; d += 140 / 36000; const p = destPoint(45, -93, 90, d);
        await step(g, i => { i.ra = ra; i.mslAlt = i.baroAlt = FIELD + ra; i.vs = 2000; i.ias = 140; i.tas = 160; i.gs = 160; i.trk = 90; i.lat = p.lat; i.lon = p.lon; i.gearDown = ra < 20; }, withData ? apts : []);
      }
      const bad = said.filter(s => s.t > t0 && terrIds.includes(s.id)).map(s => `${s.id}@${((s.t - t0) / 1000).toFixed(0)}s`);
      check(`9,070 ft field take-off, flat terrain, runway data ${withData ? 'yes' : 'NO'}: no terrain alert`, bad.length === 0, bad.slice(0, 4).join(' '));
      // 3 deg ILS from 1,800 ft RA to touchdown at the threshold (westbound to it), gear down, flaps 32, 130 kt GS
      const g2 = mk(new Flta(flat)); const t1 = T; let dist = 1800 / 318;
      while (dist > 0) {
        dist -= 130 / 36000; const h = Math.max(0, dist * 318 + 50); const p = destPoint(45, -93, 90, Math.max(0, dist));
        await step(g2, i => { i.ra = h; i.mslAlt = i.baroAlt = FIELD + h; i.vs = -690; i.ias = 115; i.tas = i.gs = 130; i.trk = 270; i.lat = p.lat; i.lon = p.lon;
          i.gearDown = true; i.flapsLanding = true; i.ils = true; i.gsDev = 0; i.locDev = 0; i.dh = 200; i.callouts = 0; }, withData ? apts : []);
      }
      const bad2 = said.filter(s => s.t > t1 && terrIds.includes(s.id)).map(s => `${s.id}@${((s.t - t1) / 1000).toFixed(0)}s`);
      check(`9,070 ft field ILS to touchdown, runway data ${withData ? 'yes' : 'NO'}: no terrain alert`, bad2.length === 0, bad2.join(' '));
      if (!withData) { // a real threat still alerts in take-off mode: ridge 1,500 ft above the field 1.5-2.0 NM past lift-off
        const ridgeT = async (pts: { lat: number; lon: number }[], n: number): Promise<number[]> => {
          const out: number[] = [];
          for (let k = 0; k < n; k++) { const f = k / (n - 1), lat = pts[0].lat + (pts[1].lat - pts[0].lat) * f, lon = pts[0].lon + (pts[1].lon - pts[0].lon) * f;
            const dx = Math.hypot((lat - 45) * 60, (lon + 93) * 60 * Math.cos(45 * Math.PI / 180)); out.push((dx > 1.5 && dx < 2.0 ? FIELD + 1500 : FIELD) * 0.3048); }
          return out;
        };
        const g3 = mk(new Flta(ridgeT)); const t3 = T; let r3 = 0, d3 = 0;
        for (let k = 0; k < 10; k++) { await step(g3, i => { i.onGround = true; i.ra = 0; i.mslAlt = i.baroAlt = FIELD; i.gearDown = true; i.lat = 45; i.lon = -93; }, []); }
        for (let k = 0; k < 300; k++) {
          r3 += 2000 / 600; d3 += 160 / 36000; const p = destPoint(45, -93, 90, d3);
          await step(g3, i => { i.ra = r3; i.mslAlt = i.baroAlt = FIELD + r3; i.vs = 2000; i.ias = 140; i.tas = i.gs = 160; i.trk = 90; i.lat = p.lat; i.lon = p.lon; }, []);
        }
        check('take-off mode, no runway data: a ridge 1,500 ft above the field 1.5 NM out still gives TERRAIN TERRAIN PULL UP',
          got('V_TERRAIN_PULLUP', t3), said.filter(s => s.t > t3 && terrIds.includes(s.id)).slice(0, 3).map(s => `${s.id}@${((s.t - t3) / 1000).toFixed(0)}s`).join(' '));
      }
    }
  }
  { // v0.70 (KDAB flight 2026-10-14: 'still getting ground prox ... fully configured'): the recorded ILS 7L (AP) and RNAV 34 (hand-flown)
    // finals replayed - baro altitude, RADIO HEIGHT (trees / buildings: +-40 ft jumps between the 2 Hz rows) and V/S, gear down, flaps 32,
    // KDAB runway data.  The flight said TERRAIN (Mode 2B) every 1-4 s from ~600 ft to touchdown; none may sound now.
    const kdab: Apt[] = [{ id: 'KDAB', lat: 29.1799, lon: -81.0580, elevFt: 33, rwys: [{ lat: 29.1734, lon: -81.0758 }, { lat: 29.1761, lon: -81.0568 },
      { lat: 29.1909, lon: -81.0563 }, { lat: 29.1797, lon: -81.0478 }, { lat: 29.1846, lon: -81.0479 }, { lat: 29.1757, lon: -81.0491 }] }];
    // position on the final from the height (3 deg, threshold crossing ~50 ft): ILS 7L threshold, course 072; RW34 threshold, course 338
    const thr: Record<string, { lat: number; lon: number; crs: number }> = { ils7l: { lat: 29.1734, lon: -81.0758, crs: 72 }, rnav34: { lat: 29.1757, lon: -81.0491, crs: 338 } };
    const terrIds = ['V_CAUTION_TERRAIN', 'V_TERRAIN_PULLUP', 'V_PULLUP', 'V_TOOLOW_TERRAIN', 'V_TERRAIN', 'V_TERRAIN2', 'V_DONTSINK', 'V_SINKRATE'];
    for (const [name, rows] of Object.entries(KDAB_FINALS as Record<string, number[][]>)) {
      const g = mk(); const t0 = T; let k = 0;
      // 10 Hz updates: hold each 2 Hz recorder row (the sim's RA steps as coarsely between its own updates)
      for (let tt = 0; tt < rows[rows.length - 1][0]; tt += 0.1) {
        while (k < rows.length - 1 && rows[k + 1][0] <= tt) { k++; }
        const [, palt, ra, vs] = rows[k];
        T += 100; const i = base(); i.now = T; i.ra = ra; i.baroAlt = i.mslAlt = palt; i.vs = vs; i.ias = 112; i.tas = i.gs = 112; i.trk = 72;
        const th = thr[name], pos = destPoint(th.lat, th.lon, (th.crs + 180) % 360, Math.max(0, (palt - 33 - 50) / 318)); i.trk = th.crs;
        i.lat = pos.lat; i.lon = pos.lon; i.gearDown = true; i.flapsLanding = true; i.ils = name === 'ils7l'; i.dh = 200; i.callouts = 0;
        g.update(i, kdab);
      }
      const bad = said.filter(s => s.t > t0 && terrIds.includes(s.id)).map(s => `${s.id}@${((s.t - t0) / 1000).toFixed(0)}s`);
      check(`recorded KDAB ${name} final (trees / buildings under the approach): no terrain alert`, bad.length === 0, bad.slice(0, 6).join(' ') + (bad.length > 6 ? ` ... (${bad.length})` : ''));
    }
  }
  { // self-test
    const g = mk(); const t0 = T;
    run(g, 1, i => { i.onGround = true; i.ra = 0; });
    g.test(T);
    run(g, 17, i => { i.onGround = true; i.ra = 0; });
    const seq = said.filter(s => s.t >= t0).map(s => s.id);
    check('self test: GLIDESLOPE, PULL UP, WINDSHEAR, TERRAIN TERRAIN PULL UP', seq.join(' ') === 'V_GLIDESLOPE V_PULLUP V_WINDSHEAR V_TERRAIN_PULLUP', seq.join(' '));
    const g2 = mk(); const t1 = T;
    run(g2, 2, i => { i.onGround = true; i.ra = 0; i.vs = -3000; i.bank = 50; });
    check('on the ground: silent', !said.some(s => s.t >= t1));
  }

  // =================================================================================== 3. AuralLogic (sim shim)
  {
    const set = (k: string, v: number): void => { SV[k] = v; };
    set(`ELECTRICAL BUS VOLTAGE:${BUS.ESS_BUS}`, 28); set(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 115);
    set('SIM ON GROUND', 0); set('RADIO HEIGHT', 3000); set('INDICATED ALTITUDE:1', 10000); set('AIRSPEED INDICATED', 250);
    set('L:DO328_AP_ALT_SET', 1); set('AUTOPILOT ALTITUDE LOCK VAR:1', 10000);
    const a = new AuralLogic(async () => null);
    let t = 1000; const step = (n = 1): void => { for (let k = 0; k < n; k++) { t += 100; a.update(t); } };
    step(3);
    set('L:DO328_CAS_NEWW', 1); step(1);
    check('FWC: new red message -> triple chime', SV[AURAL.T_TRIPLE.lvar] === 1);
    step(20);
    check('triple chime ends', SV[AURAL.T_TRIPLE.lvar] === 0);
    set('L:DO328_FIRE_WARN_LH', 1); set('L:DO328_CAS_MW', 1); step(2);
    check('engine fire -> fire bell', SV[AURAL.T_FIREBELL.lvar] === 1);
    set('L:DO328_CAS_MW', 0); step(2);
    check('MASTER WARNING reset silences the bell', SV[AURAL.T_FIREBELL.lvar] === 0);
    set('L:DO328_FIRE_WARN_LH', 0); step(2);
    set('AIRSPEED INDICATED', 305); step(2);
    check('overspeed (305 kt at 10,000 ft) -> continuous horn', SV[AURAL.T_CONTHORN.lvar] === 1);
    set('AIRSPEED INDICATED', 280); step(2);
    check('horn off below Vmo', SV[AURAL.T_CONTHORN.lvar] === 0);
    set('L:DO328_FMA_AP', 1); step(1); set('L:DO328_FMA_AP', 2); step(1);
    check('AP disconnect -> cavalry charge', SV[AURAL.T_CAVALRY.lvar] === 1);
    step(20);
    // altitude alert: preselect 12,000, climbing from 10,000
    set('AUTOPILOT ALTITUDE LOCK VAR:1', 12000); step(2);
    set('INDICATED ALTITUDE:1', 11050); step(2);
    check('altitude alert: within 1000 ft -> C chord + approaching', SV[AURAL.T_CCHORD.lvar] === 1 && SV['L:DO328_ALT_ALERT'] === 1);
    step(20); set('INDICATED ALTITUDE:1', 12000); step(60);
    check('approaching flag clears after 5 s', SV['L:DO328_ALT_ALERT'] === 0);
    set('INDICATED ALTITUDE:1', 12260); step(2);
    check('altitude alert: 260 ft off after capture -> C chord + deviation', SV[AURAL.T_CCHORD.lvar] === 1 && SV['L:DO328_ALT_ALERT'] === 2);
    set('INDICATED ALTITUDE:1', 12050); step(2);
    check('deviation clears back within 200 ft', SV['L:DO328_ALT_ALERT'] === 0);
    set('L:DO328_GEAR_WARN_ACT', 1); step(25);
    check('gear warning -> alternating hi/lo', SV[AURAL.T_HILO.lvar] === 1);
    set(`ELECTRICAL BUS VOLTAGE:${BUS.ESS_BUS}`, 0); step(2);
    check('ESS BUS off -> tone generator silent', SV[AURAL.T_HILO.lvar] === 0);
    set(`ELECTRICAL BUS VOLTAGE:${BUS.ESS_BUS}`, 28); set('L:DO328_GEAR_WARN_ACT', 0); step(2);
    set('L:DO328_SPS_SHAKER_L', 1); step(2);
    check('stick shaker noise while the shaker runs', SV[AURAL.S_SHAKER.lvar] === 1);
    set('L:DO328_SPS_SHAKER_L', 0); step(2);
    check('...and stops', SV[AURAL.S_SHAKER.lvar] === 0);
    // EFB play-all
    set('L:DO328_AURAL_PLAYALL', 1); const seen = new Set<string>();
    for (let k = 0; k < 2000 && SV['L:DO328_AURAL_PLAYALL'] !== 0; k++) { step(1); for (const id of Object.keys(AURAL)) { if (SV[AURAL[id].lvar] === 1) { seen.add(id); } } }
    check('EFB PLAY ALL plays every sound', seen.size === Object.keys(AURAL).length, `${seen.size}/${Object.keys(AURAL).length}`);
    // GPWS through the sim: sink rate
    set('RADIO HEIGHT', 1000); step(5); set('VERTICAL SPEED', -3200); step(5);
    check('sim: Mode 1 SINK RATE through AuralLogic + PFD L:var', SV[AURAL.V_SINKRATE.lvar] === 1 && SV['L:DO328_GPWS_ANN'] === 1, `ann ${SV['L:DO328_GPWS_ANN']}`);
    set(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 0); step(2);
    check('115 V AC BUS 1 off -> EGPWS silent, no PFD box', SV[AURAL.V_SINKRATE.lvar] === 0 && SV['L:DO328_GPWS_ANN'] === 0);
    // traffic + weather build: TCAS voice requests (L:DO328_TCAS_VOICE / _VSEQ) on the voice channel, with their own power
    set('VERTICAL SPEED', 0); set(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 115); set('L:DO328_TCAS_MODE', 3); step(10);
    set('L:DO328_TCAS_VOICE', 2); set('L:DO328_TCAS_VSEQ', 1); step(2);
    check('TCAS: CLIMB, CLIMB plays', SV[AURAL.R_CLIMB.lvar] === 1);
    step(Math.ceil(AURAL.R_CLIMB.ms / 100) + 4);
    check('...and ends', SV[AURAL.R_CLIMB.lvar] === 0);
    set('L:DO328_TCAS_VOICE', 1); set('L:DO328_TCAS_VSEQ', 2); step(2);
    set('RADIO HEIGHT', 800); set('VERTICAL SPEED', -4500); step(3);
    check('EGPWS warning cuts TRAFFIC short', SV[AURAL.R_TRAFFIC.lvar] === 0 && (SV[AURAL.V_PULLUP.lvar] === 1 || SV[AURAL.V_SINKRATE.lvar] === 1),
      `pull ${SV[AURAL.V_PULLUP.lvar]} sink ${SV[AURAL.V_SINKRATE.lvar]}`);
    set('VERTICAL SPEED', 0); set('RADIO HEIGHT', 5000); step(40);
    set(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 0); set('L:DO328_TCAS_MODE', 3); set('L:DO328_TCAS_VOICE', 14); set('L:DO328_TCAS_VSEQ', 3); step(2);
    check('TCAS voice independent of the EGPWS power', SV[AURAL.R_CLEAR.lvar] === 1);
    set('L:DO328_TCAS_MODE', 0); step(2);
    check('TCAS power off -> TCAS voice silent', SV[AURAL.R_CLEAR.lvar] === 0);
    // v0.34: gear down as the sim reports it (GEAR TOTAL PCT EXTENDED 0.01 in 'percent over 100', each leg 1.0) - no TOO LOW GEAR on final
    set(`ELECTRICAL BUS VOLTAGE:${BUS.AC115_BUS_1}`, 115); set('GEAR TOTAL PCT EXTENDED', 0.01);
    set('GEAR CENTER POSITION', 1); set('GEAR LEFT POSITION', 1); set('GEAR RIGHT POSITION', 1); set('TRAILING EDGE FLAPS LEFT ANGLE', 32);
    set('AIRSPEED INDICATED', 115); set('VERTICAL SPEED', -700); set('RADIO HEIGHT', 600); step(20);
    let tlg = false; for (let h = 600; h > 60; h -= 6) { set('RADIO HEIGHT', h); step(1); if (SV[AURAL.V_TOOLOW_GEAR.lvar] === 1) { tlg = true; } }
    check('final approach gear down + flaps 32: no TOO LOW GEAR (v0.34)', !tlg);
    set('GEAR CENTER POSITION', 0); set('GEAR LEFT POSITION', 0); set('GEAR RIGHT POSITION', 0); set('RADIO HEIGHT', 450);
    let tlg2 = false; for (let k = 0; k < 80; k++) { step(1); if (SV[AURAL.V_TOOLOW_GEAR.lvar] === 1) { tlg2 = true; } }
    check('gear up at 450 ft 115 kt: TOO LOW GEAR (v0.34)', tlg2);
  }
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
})().catch(e => { console.error(e); process.exit(1); });
