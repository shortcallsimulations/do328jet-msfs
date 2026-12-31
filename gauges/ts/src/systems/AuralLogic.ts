/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET aural alerts (2026-10-09; the author: sounds + GPWS next, 'standard Boeing style aural alerts for the GPWS callouts', voice by
// text-to-speech).  The FWC tone generator, the stick-shaker noise and the EGPWS (Egpws.ts) - all sounds are WAVs started by L:vars
// (Aural.ts, sound.xml from gauges/aural/make_aural.py).
//   tones (TMJ 31 Ind. & Rec. 8.2.11 + Fig. 31 'Tone Priority Scheme', priority order): TRIPLE CHIME red messages (CasLogic new-warning
//     counter), SINGLE CHIME amber messages, FIRE BELL engine fire (rings with the LH / RH ENG FIRE warning; silenced by MASTER WARNING
//     reset - INFERRED), PULSING HORN T/O warning (RWP T/O CONF), CONTINUOUS HORN overspeed (IAS above Vmo / Mmo - Perf.vmoMmoCas:
//     270 kt below 8,000 ft, 300 kt above 10,000 ft, M 0.66), C CHORD altitude alert, CAVALRY CHARGE autopilot disconnect (once per
//     disengage; TMJ AFCS 5.1.2 calls it 'a 1.0 second horn', Fig. 31 the cavalry charge - Fig. 31 kept), ALTERNATING HI / LO gear
//     warning (GearLogic condition).  Power: ESS BUS + CB A17 TONE GEN1 (TMJ 31 7.2.27: the audio driver needs 28 V via its own breaker).
//   altitude alert (TMJ 31 8.2.6 'pre-selected altitude and actual altitude are used to determine if an altitude alert condition exists';
//     thresholds INFERRED from the Primus convention): C chord once when the aircraft comes within 1000 ft of the preselected altitude,
//     again when it departs more than 200 ft from it after reaching it; inhibited on the ground, with GS captured and before the
//     preselector has been set.  PFD: L:DO328_ALT_ALERT (1 approaching 5 s, 2 deviation).
//   stick shaker: the motor noise while either shaker runs (SpsLogic), its own channel.
//   EGPWS: Egpws.ts - inputs from the sim here; power 115 V AC BUS 1 (QRH bus equipment list: GPWS 'S5' in the inverter 115 V column -
//     INFERRED inverter 1); terrain heights for the look-ahead from the sim's terrain profile service (JS_LISTENER_PROFILE_CUT
//     GET_WORLD_ELEVATIONS_PATH, as the msfs-sdk TerrainProfileLoader); nearby runways from the FMS (DataStore 'DO328_GPWS_APTS').
//   EFB AURAL page: play any sound / all sounds (slot check in the sim), EGPWS self-test, callout set, terrain inhibit.
//   TCAS voice (traffic + weather build): requested by the TCAS computer (FMS gauge) through L:DO328_TCAS_VOICE / _VSEQ, played on the
//     voice channel (TCAS_PRI).
import { AURAL } from '../shared/AuralTable';
import { CB } from '../shared/Cb';
import { CAS_INDEX } from '../shared/CasTable';
import { ANN, AUR, CAS, FIRE, SPS } from '../shared/LVars';
import { ac, dc, num, setL } from '../shared/SimUtil';
import { vmoMmoCas } from '../fms/core/Perf';
import { Channel } from './Aural';
import { Apt, Egpws, Flta, GpwsIn, INTERRUPT_PRI, TerrainFn, VPRI } from './Egpws';
import { GEAR } from './GearLogic';
import { TC, TCAS_VOICE } from '../shared/TcasDefs';
import { RA_ZERO_FT } from '../shared/Radalt';

/** TCAS voice priorities on the shared voice channel (INFERRED: Honeywell EGPWS / TCAS integration - EGPWS warnings first, the RA
 *  next, TA 'TRAFFIC' after the EGPWS terrain cautions, test messages last) */
export const TCAS_PRI = (id: string): number => id === 'R_TRAFFIC' ? 8.5 : id === 'R_TEST' || id === 'R_PASS' || id === 'R_FAIL' ? 16 : 5.5;
export const VOICE_INTERRUPT = 5.5;

/** Fig. 31 order (the double chime and the clacker are spares) */
export const TONE_PRI: Record<string, number> = { T_TRIPLE: 1, T_SINGLE: 3, T_FIREBELL: 4, T_PULSHORN: 5, T_CONTHORN: 6, T_CCHORD: 7, T_CAVALRY: 8, T_HILO: 9 };
export const AURAL_IDS = Object.keys(AURAL);
const MODE_NUM: Record<string, number> = { '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, TCF: 8, TA: 9, TEST: 10 };

// ------------------------------------------------------------------------------------------------ sim terrain profile service
declare const RegisterViewListener: ((name: string, cb?: () => void) => { call(fn: string, ...a: unknown[]): Promise<unknown> }) | undefined;
declare const LatLong: (new (lat: number, lon: number) => unknown) | undefined;
let listenerP: Promise<{ call(fn: string, ...a: unknown[]): Promise<unknown> }> | null = null;
const timeout = <T>(p: Promise<T>, ms: number): Promise<T | null> =>
  Promise.race([p, new Promise<null>(r => setTimeout(() => r(null), ms))]);
export const simTerrain: TerrainFn = async (pts, n) => {
  if (typeof RegisterViewListener === 'undefined' || typeof LatLong === 'undefined') { return null; }
  if (!listenerP) { listenerP = new Promise(res => { const l = RegisterViewListener!('JS_LISTENER_PROFILE_CUT', () => res(l)); }); }
  const l = await timeout(listenerP, 4000); if (!l) { return null; }
  const r = await timeout(l.call('GET_WORLD_ELEVATIONS_PATH', pts.map(p => new LatLong!(p.lat, p.lon)), n), 4000) as { elevations?: number[] } | null;
  return r && Array.isArray(r.elevations) && r.elevations.length ? r.elevations : null;
};

export class AuralLogic {
  public readonly tone: Channel;
  public readonly voice: Channel;
  public readonly mech: Channel;
  public readonly test: Channel;
  public readonly egpws: Egpws;
  private newW = -1; private newC = -1;
  private fireWas = false; private bellSilenced = false; private mwWas = false;
  private ovsp = false;
  private apWas = 0;
  private aaSel = NaN; private aaAppr = true; private aaCap = false; private aaDev = false; private aaT = -1e9;
  private apts: Apt[] = []; private aptT = -1e9;
  private playN = 0; private allIdx = -1; private allT = 0; private holdUntil = 0; private holdId = '';
  private lv: Record<string, number> = {};
  private tNow = 0;
  private tcSeq: number | null = null;

  constructor(terrain: TerrainFn = simTerrain) {
    const set = (k: string, v: number): void => { if (this.lv[k] !== v) { this.lv[k] = v; setL(k, v); } };
    this.tone = new Channel(set);
    this.voice = new Channel(set, Math.max(INTERRUPT_PRI, VOICE_INTERRUPT));
    this.mech = new Channel(set);
    this.test = new Channel(set);
    this.egpws = new Egpws((id) => this.voice.say(id, VPRI[id] ?? 20, this.tNow), new Flta(terrain));
  }

  private set(k: string, v: number): void { if (this.lv[k] !== v) { this.lv[k] = v; setL(k, v); } }

  public update(now: number): void {
    this.tNow = now;
    const toneP = dc('ESS_BUS') && CB.ok('A17');
    // ---------------------------------------------------------------- FWC tones
    const nw = num(CAS.NEW_W), nc = num(CAS.NEW_C);
    if (this.newW >= 0 && nw !== this.newW && toneP) { this.tone.say('T_TRIPLE', TONE_PRI.T_TRIPLE, now); }
    if (this.newC >= 0 && nc !== this.newC && toneP) { this.tone.say('T_SINGLE', TONE_PRI.T_SINGLE, now); }
    this.newW = nw; this.newC = nc;
    const fire = num(FIRE.WARN_LH) > 0.5 || num(FIRE.WARN_RH) > 0.5;
    const mw = num(CAS.MW) > 0.5;
    if (!fire) { this.bellSilenced = false; } else if (this.fireWas && this.mwWas && !mw) { this.bellSilenced = true; }
    this.fireWas = fire; this.mwWas = mw;
    this.tone.hold('T_FIREBELL', TONE_PRI.T_FIREBELL, toneP && fire && !this.bellSilenced);
    const toConf = this.casOn('RWP_T_O_CONF');
    this.tone.hold('T_PULSHORN', TONE_PRI.T_PULSHORN, toneP && toConf);
    const h = num('INDICATED ALTITUDE:1', 'feet'), ias = num('AIRSPEED INDICATED', 'knots'), vmo = vmoMmoCas(h);
    this.ovsp = this.ovsp ? ias > vmo : ias > vmo + 1;
    this.tone.hold('T_CONTHORN', TONE_PRI.T_CONTHORN, toneP && this.ovsp);
    const ap = Math.round(num('L:DO328_FMA_AP'));
    if ((this.apWas === 1 || this.apWas === 3) && ap === 2 && toneP) { this.tone.say('T_CAVALRY', TONE_PRI.T_CAVALRY, now); }
    this.apWas = ap;
    this.tone.hold('T_HILO', TONE_PRI.T_HILO, toneP && num(GEAR.WARN_ACT) > 0.5);
    this.altAlert(now, toneP, h);
    // ---------------------------------------------------------------- stick shaker noise
    this.mech.hold('S_SHAKER', 1, num(SPS.SHAKER_L) > 0.5 || num(SPS.SHAKER_R) > 0.5);
    // ---------------------------------------------------------------- EGPWS
    const gpwsP = ac('AC115_BUS_1');
    if (now - this.aptT > 3000) { this.aptT = now; this.apts = this.readApts(now); }
    if (num(AUR.TEST) > 0.5) { setL(AUR.TEST, 0); if (num('SIM ON GROUND', 'bool') > 0.5 && gpwsP) { this.egpws.test(now); } }
    this.egpws.update(this.gpwsIn(now, gpwsP), this.apts);
    const o = this.egpws.out;
    this.set(AUR.GPWS_ANN, o.ann); this.set(AUR.BELOW_GS, o.belowGs ? 1 : 0); this.set(AUR.TERR, o.terr);
    this.set(AUR.MODE, o.ann === 3 || o.ann === 4 ? 7 : MODE_NUM[o.mode] || 0);
    this.set(AUR.NAPTS, this.apts.length);
    if (!gpwsP) { this.voice.silenceWhere(now, id => id.charAt(0) !== 'R'); }
    // ---------------------------------------------------------------- TCAS voice (the TCAS computer in the FMS gauge requests a message:
    // TC.VOICE = clip, TC.VSEQ changes; the TCAS has its own power - silenced when it reports no power)
    const tseq = num(TC.VSEQ);
    if (this.tcSeq === null) { this.tcSeq = tseq; }
    else if (tseq !== this.tcSeq) { this.tcSeq = tseq; const id = TCAS_VOICE[Math.round(num(TC.VOICE)) - 1]; if (id) { this.voice.say(id, TCAS_PRI(id), now); } }
    if (Math.round(num(TC.MODE)) === 0) { this.voice.silenceWhere(now, id => id.charAt(0) === 'R'); }
    if (!toneP) { this.tone.silence(now); }
    // ---------------------------------------------------------------- EFB: play one / all
    this.efbPlay(now);
    this.tone.update(now); this.voice.update(now); this.mech.update(now); this.test.update(now);
    this.set(AUR.NOW_TONE, this.tone.cur ? AURAL_IDS.indexOf(this.tone.cur.id) + 1 : 0);
    this.set(AUR.NOW_VOICE, this.voice.cur ? AURAL_IDS.indexOf(this.voice.cur.id) + 1 : this.test.cur ? AURAL_IDS.indexOf(this.test.cur.id) + 1 : 0);
  }

  private casOn(key: string): boolean {
    const n = CAS_INDEX[key]; if (n === undefined) { return false; }
    return (num(CAS.word(Math.floor(n / 30))) & (1 << (n % 30))) !== 0;
  }

  private altAlert(now: number, pwr: boolean, alt: number): void {
    const sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), selSet = num('L:DO328_AP_ALT_SET') > 0.5;
    const d = Math.abs(alt - sel);
    if (sel !== this.aaSel) { this.aaSel = sel; this.aaCap = d < 200; this.aaAppr = d < 1000; this.aaDev = false; this.aaT = -1e9; }
    const inhibit = !pwr || !selSet || num('SIM ON GROUND', 'bool') > 0.5 || Math.round(num('L:DO328_FMA_VERT')) === 6;
    if (inhibit) { this.aaAppr = d < 1000; this.aaCap = d < 200; this.aaDev = false; }
    else {
      if (!this.aaAppr && d < 1000) { this.aaAppr = true; this.aaT = now; this.tone.say('T_CCHORD', TONE_PRI.T_CCHORD, now); }
      if (d >= 1000) { this.aaAppr = false; }
      if (d < 200) { this.aaCap = true; this.aaDev = false; }
      if (this.aaCap && d > 200 && !this.aaDev) { this.aaDev = true; this.tone.say('T_CCHORD', TONE_PRI.T_CCHORD, now); }
    }
    this.set(AUR.ALT_ALERT, this.aaDev ? 2 : now - this.aaT < 5000 ? 1 : 0);
  }

  private readApts(now: number): Apt[] {
    try {
      // v0.69b: GetStoredData exists in this page only with the v0.68b html import (/JS/dataStorage.js); L:DO328_GPWS_NAPTS shows the result
      if (typeof GetStoredData !== 'function') { return []; }
      const s = GetStoredData('DO328_GPWS_APTS'); if (!s) { return []; }
      const j = JSON.parse(s) as { t: number; apts: Apt[] };
      return j && Array.isArray(j.apts) && Math.abs(now - j.t) < 120000 ? j.apts : [];
    } catch (e) { return []; }
  }

  private gpwsIn(now: number, powered: boolean): GpwsIn {
    const i = 1;
    const trk = num('GPS GROUND TRUE TRACK', 'degrees'), locCrs = num(`NAV LOCALIZER:${i}`, 'degrees');
    const dTrk = Math.abs(((trk - locCrs) % 360 + 540) % 360 - 180);
    const ils = num(`NAV HAS LOCALIZER:${i}`, 'bool') > 0.5 && num(`NAV HAS GLIDE SLOPE:${i}`, 'bool') > 0.5;
    const tas = num('AIRSPEED TRUE', 'knots'), gs = num('GROUND VELOCITY', 'knots');
    return {
      now, powered,
      onGround: num('SIM ON GROUND', 'bool') > 0.5,
      ra: num('RADIO HEIGHT', 'feet') - RA_ZERO_FT, baroAlt: num('INDICATED ALTITUDE:1', 'feet'), mslAlt: num('PLANE ALTITUDE', 'feet'),
      vs: num('VERTICAL SPEED', 'feet per minute'), ias: num('AIRSPEED INDICATED', 'knots'), tas, gs, trk,
      lat: num('PLANE LATITUDE', 'degrees'), lon: num('PLANE LONGITUDE', 'degrees'), bank: num('PLANE BANK DEGREES', 'degrees'),
      // v0.34 (route test, the author: 'the ground proximity warning was going crazy in the last part of the approach, got the terrain warnings
      // and too low gear'): GEAR TOTAL PCT EXTENDED in 'percent over 100' reads 0.01 with the gear down in the sim (1 in 'percent') - so
      // the EGPWS never saw the gear down: TOO LOW GEAR below 500 ft, look-ahead not inhibited near the runway, gear-gated callouts and
      // Mode 5 off.  Now all three legs down and locked from their own positions (read live in the sim: 1.0 each)
      gearDown: Math.min(num('GEAR CENTER POSITION', 'percent over 100'), num('GEAR LEFT POSITION', 'percent over 100'), num('GEAR RIGHT POSITION', 'percent over 100')) > 0.99,
      flapsLanding: num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees') > 18, flapOvrd: num(ANN.FLAPS_OVRD) > 0.5,
      ils, gsDev: -num(`NAV GSI:${i}`, 'number') / 50.8, locDev: Math.abs(num(`NAV CDI:${i}`, 'number')) / 50.8, frontCourse: dTrk < 90,
      dh: num('L:DO328_DH_1'), mda: num('L:DO328_MDA_1') > 0.5,
      callouts: Math.round(num(AUR.CALLOUTS)), terrInhib: num(AUR.TERR_INHIB) > 0.5,
      tailwind: gs - tas, upwind: num('AMBIENT WIND Y', 'feet per minute'),
    };
  }

  private efbPlay(now: number): void {
    const p = Math.round(num(AUR.PLAY));
    if (p > 0) { setL(AUR.PLAY, 0); this.playOne(AURAL_IDS[p - 1], now); }
    const all = Math.round(num(AUR.PLAYALL));
    if (all === 1 && this.allIdx < 0) { this.allIdx = 0; this.allT = 0; }
    if (all === 2) { setL(AUR.PLAYALL, 0); this.allIdx = -1; this.test.silence(now); this.holdId = ''; }
    if (this.holdId && now >= this.holdUntil) { this.test.hold(this.holdId, 1, false); this.holdId = ''; this.allT = now; }
    if (this.allIdx >= 0 && !this.test.busy() && !this.holdId && now - this.allT > 600) {
      if (this.allIdx >= AURAL_IDS.length) { this.allIdx = -1; setL(AUR.PLAYALL, 0); }
      else { this.playOne(AURAL_IDS[this.allIdx++], now); this.allT = now; }
    }
  }
  private playOne(id: string | undefined, now: number): void {
    if (!id) { return; }
    if (AURAL[id].loop) { if (this.holdId) { this.test.hold(this.holdId, 1, false); } this.holdId = id; this.holdUntil = now + 2500; this.test.hold(id, 1, true); }
    else { this.test.say(id, 1, now); }
  }
}
