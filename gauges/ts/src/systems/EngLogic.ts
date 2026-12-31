/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET engine start / ignition (v3, 2026-10-06): overhead ENGINE panel - ENG MODE selectors (RUN / OFF / VENT), START buttons,
// IGN buttons (CONT / IG1 / IG2).  Sources: Training Manual 'Starting' (T-START 4.1-4.9, Fig. 9), FCOM 'Ignition' p.5-6,
// FCOM 'Pneumatic' p.3.  INFERRED / ESTIMATED where marked.
//   ground start  ENG MODE RUN, START pushed: FADEC opens the air-turbine-starter (ATS) valve (starting air from the APU, the HP ground
//                 connector or the other engine via X-BLEED - AirLogic, which also opens X-BLEED for the start); at 5.2 % N2 fuel and
//                 ONE igniter (IG1 / IG2 alternating per start); self-sustaining ~20 %; at 40 % N2 ignition off + ATS valve closed.
//                 Start abort: ENG MODE to OFF (INFERRED: FCOM does not describe OFF), fire push, or no N2 rise within 30 s.
//   VENT          START pushed with ENG MODE VENT: motoring on the ATS, ignition suppressed (continuous ignition overrides), max
//                 300 s (FADEC limit), ends with the selector out of VENT.
//   ignition      CONT (pushed in): both igniters continuous; auto-relight (both) in flight when N2 falls below flight idle with the
//                 engine running before, or on flame-out (FCOM Ignition; arming rules conflict between FCOM / TMJ - INFERRED).
//   sim           the sim starter (electric in engines.cfg) runs only while the ATS valve is open with >= 7 psig starting air; the
//                 sim ignition switch is ON (2) for CONT / start / relight, OFF (0) during VENT, AUTO (1) otherwise.  Fuel: the sim's
//                 engine fuel valve stays open (FireLogic closes it); fuel cut-off = the sim's condition lever / mixture (shutdown).
//   power         FADEC: LH CB D8 (BUS 1) or D15 (ESS), RH D24 (ESS) or D28 (BUS 2); ATS valve: ESS via START A / B (LH D19 / D18,
//                 RH D20 / D21); igniters IGN LH D17 / RH D22 (ESS); IGN lamps CONT IGN IND D16 / D23.
//   v1.99ST       (the author 2026-11-25: start timing 'as accurate as possible'; his recordings: start air -> idle ~37 s, ours ~23 s)
//                 ATS valve travel (TMJ 80 3.2 Starter valve: 'Open time 3.5 to 4.5 seconds', 'Maximum close time less then 2 seconds'):
//                 position ramps open in VALVE_OPEN_S / shut in VALVE_CLOSE_S; START AIR (ATS) shows while the valve is off its seat with
//                 >= 7 psig; the sim starter (binary) turns the engine once the valve is ATS_ENGAGE open - the ATS torque builds with the
//                 downstream pressure (INFERRED).  The N2 rates themselves are engines.cfg (make_cfg.py v1.99ST).
import { CB } from '../shared/Cb';
import { AIR, ELEC, ENG, FAIL, FIRE } from '../shared/LVars';
import { LTX, OHX } from '../shared/OhGen';
import { Momentary, Pacer, dc, lampPower, num, setL } from '../shared/SimUtil';

const LIGHT_N2 = 5.2, CUT_N2 = 40, IDLE_N2 = 54;   // %: fuel + ignition on / ATS + ignition off / ground idle (ESTIMATED)
/** v1.99ST ATS valve: full travel open / shut (s), position at which the sim starter turns the engine (INFERRED) */
export const VALVE_OPEN_S = 4.0, VALVE_CLOSE_S = 1.5, ATS_ENGAGE = 0.35;

interface Side { st: number; t0: number; ig: number; relight: boolean; ran: boolean; snd?: boolean; n2p?: number; moveT?: number }
/** v1.99ST start sound (sound.xml START layer, LocalVar curves): L:DO328_ENG_START_N2_n = N2 from the START push until the engine is at idle
 *  (N2 >= SND_END, or burning above 50 % with N2 steady for 2 s), the start ends otherwise, or 120 s; VENT motoring too.  0 otherwise, so
 *  the in-flight idle (52-56 % at altitude) never plays the start tone. */
export const SND_END = 56.8;
export const startSndVar = (n: number): string => `L:DO328_ENG_START_N2_${n}`;

export class EngLogic {
  private mom = new Momentary();
  private pace = new Pacer(800);
  /** v0.84: last uncommanded-starter cut per engine (ms) */
  private stCut: Record<number, number> = { 1: 0, 2: 0 };
  /** v1.99ST: last starter-engage request per engine (ms) */
  private stOn: Record<number, number> = { 1: 0, 2: 0 };
  private s: Record<1 | 2, Side> = { 1: { st: 0, t0: 0, ig: 1, relight: false, ran: false }, 2: { st: 0, t0: 0, ig: 2, relight: false, ran: false } };
  /** v1.99ST ATS valve position 0 (shut) .. 1 (open) per engine */
  public readonly valve: Record<1 | 2, number> = { 1: 0, 2: 0 };
  private lastT = 0;

  public update(): void {
    const now = Date.now();
    const dtS = this.lastT ? Math.min(0.5, Math.max(0, (now - this.lastT) / 1000)) : 0; this.lastT = now;
    const ess = dc('ESS_BUS'), dc1 = dc('DC_BUS_1'), dc2 = dc('DC_BUS_2');
    const air = num('SIM ON GROUND', 'bool') < 0.5;
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    for (const n of [1, 2] as const) {
      const L = n === 1, sfx = L ? 'LH' : 'RH', S = this.s[n];
      const raw = Math.round(num(L ? OHX.ENG_MODE_LH : OHX.ENG_MODE_RH));     // knob -1 / 0 / +1
      const mode = L ? (raw < 0 ? 'RUN' : raw > 0 ? 'VENT' : 'OFF') : (raw > 0 ? 'RUN' : raw < 0 ? 'VENT' : 'OFF');
      // sim test 2026-10-07: while motoring the sim only moved TURB ENG CORRECTED N2 (TURB ENG N2 stayed 0) - use it until the actual
      // value comes alive (at sea level the two are within a few %)
      // (only while the sim starter is engaged - at rest the corrected value is meaningless)
      const motoring = num(`GENERAL ENG STARTER:${n}`, 'bool') > 0.5;
      const n2a = num(`TURB ENG N2:${n}`, 'percent'), n2 = n2a > 0.5 || !motoring ? n2a : num(`TURB ENG CORRECTED N2:${n}`, 'percent');
      const fadec = L ? (dc1 && CB.ok('D8')) || (ess && CB.ok('D15')) : (ess && CB.ok('D24')) || (dc2 && CB.ok('D28'));
      const atsPw = ess && (L ? (CB.ok('D19') || CB.ok('D18')) : (CB.ok('D20') || CB.ok('D21')));
      const ignPw = ess && CB.ok(L ? 'D17' : 'D22');
      const fire = num(L ? FIRE.ARM_LH : FIRE.ARM_RH) > 0.5;
      const cont = num(L ? OHX.ENG_CONT_LH : OHX.ENG_CONT_RH) > 0.5;
      const ductP = num(L ? AIR.DUCT_L : AIR.DUCT_R);
      const comb = num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5;
      // ---------------------------------------------------------------- START push
      if (this.mom.pressed(L ? OHX.ENG_START_LH : OHX.ENG_START_RH, now) && fadec && !fire) {
        if (mode === 'RUN' && n2 < IDLE_N2 - 10 && S.st === 0) { S.st = 1; S.t0 = now; S.ig = S.ig === 1 ? 2 : 1; S.snd = true; S.moveT = now; }
        else if (mode === 'VENT' && S.st === 0) { S.st = 3; S.t0 = now; S.snd = true; S.moveT = now; }
      }
      // ---------------------------------------------------------------- sequence
      const dt = (now - S.t0) / 1000;
      if (S.st === 1 && n2 >= LIGHT_N2) { S.st = 2; }
      if (S.st === 2 && n2 >= CUT_N2) { S.st = 0; }
      if ((S.st === 1 || S.st === 2) && (mode !== 'RUN' || !fadec || fire || (S.st === 1 && dt > 30))) { S.st = 0; }
      if (S.st === 3 && (mode !== 'VENT' || !fadec || fire || dt > 300)) { S.st = 0; }
      const atsCmd = S.st > 0 && atsPw && !num((FAIL as Record<string, string>)[`START_${sfx}`]);
      // v1.99ST: the valve travels (pressure-operated: opens only with >= 7 psig, T-START 'cracking 7 psig'); START AIR while it is off
      // its seat with air; the sim starter once it is ATS_ENGAGE open
      const drive = atsCmd && ductP >= 7;
      this.valve[n] = Math.min(1, Math.max(0, this.valve[n] + (drive ? dtS / VALVE_OPEN_S : -dtS / VALVE_CLOSE_S)));
      const atsOpen = this.valve[n] > 0.02 && ductP >= 7;
      const atsTurn = this.valve[n] >= ATS_ENGAGE && ductP >= 7;
      // ---------------------------------------------------------------- ignition
      if (n2 > IDLE_N2 && comb) { S.ran = true; }
      if (!air) { S.relight = false; }
      // v0.26: relight on flame-out (no combustion) or a run-down below 42 % N2 - was 'below 62 %', which the sim's in-flight idle (falls
      // with altitude, ~52-55 %) met in every idle descent (both igniters on)
      else if (S.ran && (n2 < 42 || !comb) && n2 > 15) { S.relight = true; }
      else if (n2 > 46 && comb) { S.relight = false; }
      if (n2 < 5) { S.ran = false; }
      const both = ignPw && !fire && (cont || S.relight);
      const one = ignPw && !fire && S.st === 2;
      const ig = both ? 3 : (one ? S.ig : 0);
      // ---------------------------------------------------------------- sim coupling
      // sim test 2026-10-07: the sim's legacy fuel feed needs its electric fuel pump on (CIRCUIT_FUEL_PUMP:n SIM_FUELPMP_n) - kept on;
      // the real booster pumps are FuelLogic's ELPMPs
      if (num(`GENERAL ENG FUEL PUMP SWITCH:${n}`, 'bool') < 0.5 && this.pace.ready('fp' + n, now)) { SimVar.SetSimVarValue(`K:ELECT_FUEL_PUMP${n}_SET`, 'number', 1); }
      const starterOn = num(`GENERAL ENG STARTER:${n}`, 'bool') > 0.5;
      // set, not toggle (sim test: a toggle racing the simvar left the LH starter engaged)
      // v0.84 (the author, sim 2026-10-19: unpowered at the gate, 'engines somehow started motoring' after a headset was switched on - an
      // outside input engaging the sim starter; with the levers at IDLE the sim lit them): a starter we did not command is cut within
      // 200 ms instead of the 800 ms pace
      const stray = starterOn && !atsTurn && now - this.stCut[n] > 200;
      // v1.99ST: engage at once when the valve reaches ATS_ENGAGE (was the 800 ms pace - up to 0.8 s late)
      const engage = atsTurn && now - this.stOn[n] > 250;
      if (starterOn !== atsTurn && (stray || engage || this.pace.ready('st' + n, now))) {
        if (stray) { this.stCut[n] = now; }
        if (atsTurn) { this.stOn[n] = now; }
        SimVar.SetSimVarValue(`K:SET_STARTER${n}_HELD`, 'number', atsTurn ? 1 : 0);
      }
      const ignWant = S.st === 3 && !cont ? 0 : (ig ? 2 : 1);
      const ignIs = Math.round(num(`TURB ENG IGNITION SWITCH EX1:${n}`, 'enum'));
      if (ignIs !== ignWant && this.pace.ready('ig' + n, now)) { SimVar.SetSimVarValue(`K:TURBINE_IGNITION_SWITCH_SET${n}`, 'number', ignWant); }
      // ---------------------------------------------------------------- lamps (INFERRED: START lit while the start / vent runs)
      const indPw = lp && CB.ok(L ? 'D16' : 'D23');
      const lamp = (k: string, v: boolean): void => { const lv = (LTX as Record<string, string>)[k]; if (lv) { setL(lv, v ? 1 : 0); } };
      lamp(`ENG_START_${sfx}_START`, lp && (S.st > 0 || lt));
      lamp(`ENG_CONT_${sfx}_CONT`, indPw && (cont || lt));
      lamp(`ENG_CONT_${sfx}_IG1`, indPw && ((ig & 1) !== 0 || lt));
      lamp(`ENG_CONT_${sfx}_IG2`, indPw && ((ig & 2) !== 0 || lt));
      setL(L ? ENG.START_L : ENG.START_R, S.st); setL(L ? ENG.IGN_L : ENG.IGN_R, ig); setL(L ? ENG.ATS_L : ENG.ATS_R, atsOpen ? 1 : 0);
      // ---------------------------------------------------------------- v1.99ST start sound variable
      if (S.snd) {
        if (S.n2p === undefined || Math.abs(n2 - S.n2p) > 0.15) { S.n2p = n2; S.moveT = now; }
        const steady = comb && n2 > 50 && now - (S.moveT || now) > 2000;
        const spunDown = S.st === 0 && !comb && n2 < 2 && now - S.t0 > 5000;
        if (n2 >= SND_END || steady || spunDown || mode === 'OFF' || fire || now - S.t0 > 120000) { S.snd = false; S.n2p = undefined; }
      }
      setL(startSndVar(n), S.snd ? Math.round(n2 * 10) / 10 : 0);
    }
  }
}
