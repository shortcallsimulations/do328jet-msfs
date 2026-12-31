/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET attitude / air data sensors - power, initialization, validity (v0.48; the author: 'when the screens first turn on they all display
// red x's for a bit and then the PFDs display red x's while the AHRS aligns' + his night start-up photo: ADI and compass flagged with red
// 'ATT FAIL' / 'HDG FAIL' while the AHRS initializes).
//   AHRS     Honeywell AH-800 (TMJ 34 Navigation 3.4.4): on power-up self test + alignment to the local vertical and magnetic heading -
//            2 min on the ground, 15 s in the air; interruptions up to 200 ms are bridged, longer ones need a reinitialization (data
//            flagged invalid meanwhile).  Power (QRH bus equipment list / overhead handout): AHRS 1 PRI = NON ESS 1 (CB F1), AUX = ESS BUS
//            (A25); AHRS 2 PRI = DC BUS 2 (C28), AUX = ESS BUS (A26).  CAS (FCOM NAV table): AHRS n ON AUX = running on the AUX supply
//            only, AHRS n NO AUX = AUX supply lost with PRI up, AHRS n FAIL = failed or no power.  No caution during initialization
//            (INFERRED - the PFD flags show it).
//   MADC     ADC 1 = ESS BUS (CB A15), ADC 2 = DC BUS 2 (B28); power-up self test 5 s (INFERRED, no source).
//   Spawned ready (systems host starting with the sensors already powered - a flight loaded on the runway or in the air): treated as
//   aligned at once.
//   v1.99Q (the author 2026-11-24: "when we start on the runway is it possible to have the ahrs already aligned"): first try - a unit's FIRST
//   power-up within 60 s of the host start was instant with an engine running.  Did not work in the sim (the author's runway start, same day).
//   v1.99R - what the live debugger showed on that runway start (MSFS 2024): the systems host starts ~20 s BEFORE the aircraft is on the
//   runway.  Meanwhile the sim holds it at a temporary spot ~100 m away: engines at idle, then the buses drop for ~4 s (t 4.3 - 8.6 s),
//   then the engines read stopped for ~6 s (t 13.9 - 20 s), and only at t 20 s is it placed on the runway with the engines running.  The
//   AHRS power-up at 8.6 s was its SECOND, so v1.99Q ran the 2-min alignment (valid at t 128 s).
//   Now: the 'loading' period = LOAD_MS after the host start, or after the last update the sim still reported loading (game state not
//   'ingame').  Once the aircraft is ready to go - an engine running (combustion + N2 > 50 %) or airborne above 40 kt - continuously for
//   READY_HOLD_MS, and that run began inside the loading period, every alignment that started inside the loading period completes at
//   once.  A cold & dark start is unchanged: no engine is running, so the AHRS aligns for 2 min (15 s in the air) and the air data 5 s
//   from the pilot's battery ON; engines started by the pilot come too late to count.  (A power cycle within the loading period of a
//   ready-to-go flight is also instant - not something a pilot does in the first minute.)  Power edges and completions are kept in
//   .log for the debugger.
//   Failure injection (Failures app): FAIL.AHRS_n / FAIL.ADC_n.
//   Publishes L:DO328_AHRS_VALID_n / L:DO328_ADC_VALID_n (1 = data valid), L:DO328_AHRS_INIT_n (seconds of initialization left),
//   L:DO328_AHRS_PWR_n / L:DO328_ADC_PWR_n (0 off, 1 PRI, 2 AUX only).
import { CB } from '../shared/Cb';
import { FAIL } from '../shared/LVars';
import { dc, num, setL } from '../shared/SimUtil';

export const SENS = {
  AHRS_VALID: 'L:DO328_AHRS_VALID_', AHRS_INIT: 'L:DO328_AHRS_INIT_', AHRS_PWR: 'L:DO328_AHRS_PWR_',
  ADC_VALID: 'L:DO328_ADC_VALID_', ADC_PWR: 'L:DO328_ADC_PWR_',
} as const;
export const AHRS_INIT_GND_MS = 120000, AHRS_INIT_AIR_MS = 15000, AHRS_HOLDUP_MS = 200, ADC_INIT_MS = 5000;
export const LOAD_MS = 60000;                 // v1.99R: loading period after the host start / the sim's last 'loading' update
export const READY_HOLD_MS = 2000;            // v1.99R: 'ready to go' must hold this long (one-tick loading garbage)
export const RUN_N2 = 50, AIR_IAS = 40;       // v1.99R: engine running = combustion and N2 above ground-idle start cut-out; airborne above 40 kt

type Src = { bus: Parameters<typeof dc>[0]; cb: string };
const AHRS_SRC: Record<number, { pri: Src; aux: Src }> = {
  1: { pri: { bus: 'NON_ESS_1', cb: 'F1' }, aux: { bus: 'ESS_BUS', cb: 'A25' } },
  2: { pri: { bus: 'DC_BUS_2', cb: 'C28' }, aux: { bus: 'ESS_BUS', cb: 'A26' } },
};
const ADC_SRC: Record<number, Src> = { 1: { bus: 'ESS_BUS', cb: 'A15' }, 2: { bus: 'DC_BUS_2', cb: 'B28' } };
const up = (s: Src): boolean => dc(s.bus) && CB.ok(s.cb);

interface Unit { on: boolean; offT: number; readyT: number; upT: number }

export class SensorPowerLogic {
  private ahrs: Record<number, Unit> = { 1: { on: false, offT: 0, readyT: 0, upT: 0 }, 2: { on: false, offT: 0, readyT: 0, upT: 0 } };
  private adc: Record<number, Unit> = { 1: { on: false, offT: 0, readyT: 0, upT: 0 }, 2: { on: false, offT: 0, readyT: 0, upT: 0 } };
  private first = true;
  private t0 = 0;
  private loadT = 0;                             // v1.99R: start of the loading period (moves on while the sim reports loading)
  private runT = -1;                             // v1.99R: start of the current ready-to-go run, -1 = none
  private gs = -1;
  /** v1.99R diagnostics for the debugger: [s since host start, event, unit, game state], last 60 */
  public log: (string | number)[][] = [];

  /** now = ms clock; gameState = BaseInstrument.getGameState() (3 = ingame; anything else = the sim is still loading) */
  public update(now: number, gameState = 3): void {
    const air = num('SIM ON GROUND', 'bool') < 0.5;
    if (!this.t0) { this.t0 = now; }
    if (!this.loadT || gameState !== 3) { this.loadT = now; }
    if (gameState !== this.gs) { this.gs = gameState; this.note(now, 'game state', gameState); }
    const run = (air && num('AIRSPEED INDICATED', 'knots') > AIR_IAS) ||
      [1, 2].some(n => num(`GENERAL ENG COMBUSTION:${n}`, 'bool') > 0.5 && num(`TURB ENG N2:${n}`, 'percent') > RUN_N2);
    if (!run) { if (this.runT >= 0) { this.note(now, 'run end', 0); } this.runT = -1; }
    else if (this.runT < 0) { this.runT = now; this.note(now, 'run start', 0); }
    const loadedReady = this.runT >= 0 && now - this.runT >= READY_HOLD_MS && this.runT - this.loadT <= LOAD_MS;
    const finish = (u: Unit, tag: string): void => {                // v1.99R: loaded ready to go -> a loading-period alignment completes
      if (loadedReady && u.on && u.readyT > now && u.upT - this.loadT <= LOAD_MS) { u.readyT = now; this.note(now, 'loaded ready', tag); }
    };
    for (const n of [1, 2]) {
      const src = AHRS_SRC[n], pri = up(src.pri), aux = up(src.aux), on = pri || aux;
      const u = this.ahrs[n];
      this.power(u, on, now, this.first ? 0 : (air ? AHRS_INIT_AIR_MS : AHRS_INIT_GND_MS), 'AHRS' + n);
      finish(u, 'AHRS' + n);
      const failed = num(n === 1 ? FAIL.AHRS_1 : FAIL.AHRS_2) > 0.5;
      setL(SENS.AHRS_VALID + n, on && now >= u.readyT && !failed ? 1 : 0);
      setL(SENS.AHRS_INIT + n, on && now < u.readyT ? Math.ceil((u.readyT - now) / 1000) : 0);
      setL(SENS.AHRS_PWR + n, pri ? 1 : (aux ? 2 : 0));
      setL(`L:DO328_AHRS_AUX_${n}`, aux ? 1 : 0);
      const a = this.adc[n], aon = up(ADC_SRC[n]);
      this.power(a, aon, now, this.first ? 0 : ADC_INIT_MS, 'ADC' + n);
      finish(a, 'ADC' + n);
      const afail = num(n === 1 ? FAIL.ADC_1 : FAIL.ADC_2) > 0.5;
      setL(SENS.ADC_VALID + n, aon && now >= a.readyT && !afail ? 1 : 0);
      setL(SENS.ADC_PWR + n, aon ? 1 : 0);
    }
    this.first = false;
  }

  private note(now: number, ev: string, unit: string | number): void {
    this.log.push([Math.round((now - this.t0) / 100) / 10, ev, unit, this.gs]);
    if (this.log.length > 60) { this.log.shift(); }
  }

  /** power edge handling: a new power-up after more than the hold-up time restarts the initialization */
  private power(u: Unit, on: boolean, now: number, initMs: number, tag: string): void {
    if (on && !u.on) {
      if (u.offT === 0 || now - u.offT > AHRS_HOLDUP_MS || this.first) { u.readyT = now + initMs; u.upT = now; this.note(now, 'power up', tag); }
    }
    if (!on && u.on) { u.offT = now; this.note(now, 'power off', tag); }
    if (!on && !u.on && u.offT === 0) { u.offT = now - 10000; }        // never powered yet
    u.on = on;
  }
}
