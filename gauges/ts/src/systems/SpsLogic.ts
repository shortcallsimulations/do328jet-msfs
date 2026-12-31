/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET stall warning and prevention system (v0.29, 2026-10-08).  the author: TO / GA 'and the stick shaker / pusher' (so the stall speeds
// of the flight model become pusher speeds, as on the aircraft).
// Sources: TMJ 27 Flight Controls 6 (Figs. 30-36) + 4.3.1.2, TMJ 31 Ind. & Rec. 10.1, QRH (L / R SHAKER FAIL, PUSHER FAIL, PUSH RESET
// FAIL, PUSHER NO ICE, L / R AOA FAIL, AOA MISCOMPARE; bus equipment list), FlightGlobal flight test 1998 (16,000 ft, flight idle:
// clean shaker 107 / pusher 103 kt, flaps 32 + gear shaker 82 / pusher 80.5 kt).
//   sensing     LH / RH AOA probes -> both DAUs; averaged when both valid, single input otherwise.  The sim has one AoA (INCIDENCE ALPHA,
//               body AoA, no sideslip effect - the DAUs correct for that too), so both sides read it.
//   power       LH 'AOA and stall warning LH' ESS BUS CB A19; RH 'AOA and stall warning RH' NON ESS 2 (CB N5); stick pusher power /
//               control NON ESS 2 (CB N8 / N9, not on our overhead CB panel) - QRH bus equipment list.
//   shaker      each side above its threshold (flap position, elevator horn de-ice selection) in flight; off below it (hysteresis 0.3 deg
//               ESTIMATED); de-energised on the ground.  The autopilot disconnects on the shaker or pusher and stays off (TMJ 27 6.3.1.4).
//   pusher      threshold reached in both DAUs (flap position, AOA rate; TMJ 31: icing affects the shaker only, QRH PUSHER NO ICE says the
//               pusher has an icing threshold too - both lowered here); de-energised on the ground, 10 s after lift-off and 10 s after a
//               DAU power-up.  Drives the elevators to 10 deg down (TMJ 27 4.3.1.2) - the sim's ELEVATOR_SET at -10/25 of travel
//               (elevator_down_limit 25), ramped in; resets when the AoA is below the reset level (= shaker threshold, ESTIMATED) or the
//               load factor falls to 0.5 g (ESTIMATED); 'can be overridden by pulling on the control columns' - pilot stick >= 60 % aft
//               (INFERRED), read from AXIS_ELEVATOR_SET (KeyHooks.ts).  After the push the elevator is handed back to the pilot's stick.
//   PUSHER OFF  pedestal button (OFF white): disarms; selected OFF in flight it is locked out until reset on the ground (the real reset
//               button is in the nose gear bay: here pressing PUSHER back in on the ground re-arms).
//   test        pedestal STALL WARN TEST LH / RH on the ground with probe heat on: LH / RH shaker, both = pusher (TMJ 31 10.1.5).
//   PFD         red low speed awareness band up to the shaker speed, per side (QRH: lost with that side) - VSW_1 / _2.
//   CAS         FAULT bits -> L / R SHAKER FAIL, PUSHER FAIL, L / R AOA FAIL (CasLogic).  AOA MISCOMPARE, PUSH RESET FAIL, PUSHER NO ICE: not
//               modelled (one AoA source, no actuator faults).
//   FWC monitor (v0.29c, TMJ AFCS 5.1.3.6 'Stall Warning Monitor', 'to avoid inadvertent operation of the stick pusher'): pusher allowed
//               only while q < 1.05 x q_stall, q_stall = Nz x Wmax / (S x CLmax), S 430 ft2, CLmax by flap angle (Table 14: <= 2.5 deg
//               1.70, -10 1.94, -20 2.21, -30 2.46, > 30 2.62).  q from IAS (the ADC's impact pressure), Nz = G FORCE.
//   v1.23      (the author 2026-10-25, clean stall test at 31,041 lb, AP holding 14,950 ft at idle: 'Clean stall test put me in a deep stall and
//               cant recover'): the monitor used Wmax 29,542 lb, below the 328-300 MTOW (TCDS 15,200 kg / Mod 15,660 kg = 34,524 lb), and the
//               sim's realised CL at the pusher AoA is lower than Table 14 (that stall: CL 1.52 at 12.0 deg, 118.5 KIAS, 30.6 % MAC, 91 %
//               nose-up trim vs 1.70) - so it held the pusher off until 104 KIAS / 31 deg AoA, after the departure.  Now Wmax 34,524 lb and
//               the Table 14 CLmax x FWC_CL_SIM 0.88 (sim calibration): at 1 g no push above ~129 KIAS clean / ~104 KIAS flaps 32.
//               The monitor only gates the START of a push; a running push resets on the AoA / 0.5 g / unavailability as before (it was
//               also cut by the monitor when the IAS rose in the dive).
//   v1.34      (flight test 2026-10-25c, flaps-32 + clean stalls with a hardware yoke: 'the pusher had no effect'): the push wrote
//               K:ELEVATOR_SET every frame while the pilot's AXIS_ELEVATOR_SET was passed through, and the hardware re-asserted its
//               position every frame (71 airborne push samples: elevator at the -40 % command in none, = YOKE Y in all; AoA 11 -> 23 deg).
//               Now the hardware axis is BLOCKED while the pusher drives (push + hand-back), through the SDK KeyEventManager:
//               - lazy intercept: AXIS_ELEVATOR_SET is not intercepted at all until the first push in flight, whose
//                 interceptKey(..., block) is therefore the key's first registration - the standard SDK call that already blocks the
//                 hardware gear / brake / throttle inputs in this aircraft.  The ground pusher test does not block (v1.33 behaviour:
//                 a yoke that sends events fights the test) - it must not use up the first registration, nor put every flight on
//                 re-injection if the sim keeps the key blocked.  Re-issuing it with pass-through after the push is NOT
//                 documented; so after the hand-back the pilot's events are re-injected (triggerKey bypass, as BrakeLogic re-sends the
//                 toe brakes) until a check shows the hardware reaching the elevator by itself (axis state PASS).  If the sim keeps the
//                 key blocked (state RELAY) every pilot event is re-injected for the rest of the session (flagged, L:DO328_SPS_AXIS 4).
//               - while blocked the pilot's axis events still arrive: override >= 60 % aft re-injects his stick (no pusher writes), the
//                 hand-back ramps to his stick at 2/s (at most 1.5 s), a stick further forward than the push is followed.
//               - fail-safe: a 0.5 s lease - fast() (every frame) and a completed update() (10 Hz) must both be recent, else the drive
//                 stops: a pilot axis event that finds the lease stale releases the block and re-injects his value at once (the key
//                 handler runs on Coherent events, not in Update), and fast() alone stops a push whose update() no longer completes;
//                 update() resumes a push that is still on.
//               - no key manager (not ready): the v1.33 behaviour (re-assert over the axis events).
// THRESHOLDS (deg INCIDENCE ALPHA) are ESTIMATED from the sim's own lift curves (DevMode performance export perf_v026a.cfg, corrected
// for the v0.26b lift-table / aero-centre change) so that the shaker / pusher fire at the flight-test speeds; the sim's own stall AoA is
// ~12.5-12.8 deg in every configuration.  Refit from the next recording (FtRecorder columns aoa_x10, sps, vsw).
import { CB } from '../shared/Cb';
import { ELEC, FAIL, OH, SPS } from '../shared/LVars';
import { clamp, dc, lampPower, num, setL } from '../shared/SimUtil';

const FLAP = [0, 12, 20, 32];
const SHAKER = [10.3, 10.2, 10.0, 9.8];      // CL ~1.48 clean (107 kt) .. ~2.52 flaps 32 (82 kt) at ~11,200 kg
const PUSHER = [12.0, 11.8, 11.6, 11.2];     // CL ~1.60 clean (103 kt) .. ~2.62 flaps 32 (80.5 kt)
const A0 = [-1.6, -5.3, -6.2, -8.5];         // zero-lift body AoA (export, linear part) - low speed band only
const ICE_D = 2.0;                           // both horn heats selected: thresholds lower, ESTIMATED
const HYST = 0.3;
const RATE_LEAD = 0.5, RATE_MAX = 1.5;       // pusher threshold lowered by 0.5 s of AoA rate, at most 1.5 deg - INFERRED
const PUSH_POS = -10 / 25;                   // elevator position (+ = up / aft)
const OVERRIDE = 0.6;
const RESET_G = 0.5;
const INHIBIT = 10000, PUSH_MIN = 300;
const RAMP_IN = 4, RAMP_OUT = 2;             // elevator position per second
const K16 = 16383;
const FWC_CLMAX: [number, number][] = [[2.5, 1.70], [10, 1.94], [20, 2.21], [30, 2.46], [999, 2.62]];   // TMJ AFCS Table 14
const W_MAX = 34524, S_FT2 = 430, RHO0 = 0.0023769;   // v1.23: 328-300 MTOW (TCDS, Mod) - was 29,542
const FWC_CL_SIM = 0.88;                                 // v1.23: Table 14 CLmax -> the sim's realised CL at the pusher AoA

/** v1.34: the pilot's elevator axis (SystemsHost -> KeyHooks / msfs-sdk KeyEventManager; benches: a toy sim) */
export interface ElevAxisPort {
  /** (re-)issue the AXIS_ELEVATOR_SET intercept: pass = true pass-through, false blocked.  false = the key manager is not ready */
  intercept(pass: boolean): boolean;
  /** AXIS_ELEVATOR_SET bypassing the intercepts (the pilot's own value re-injected) */
  forward(raw: number): void;
}
/** v1.34 diagnostics: axis state + 10 x flags (FtRecorder sps_ax) and the pilot's stick, % (sps_pil, -999 = not known) */
export const SPS_AXIS = { STATE: 'L:DO328_SPS_AXIS', PILOT: 'L:DO328_SPS_PILOT_ELEV' } as const;
/** OFF not intercepted (before the first push / no key manager), PASS pass-through verified, BLOCK blocked (pusher drives),
 *  VERIFY released, pilot re-injected until his events are seen applied by the sim, RELAY the sim kept it blocked: pilot re-injected for good */
export const AX = { OFF: 0, PASS: 1, BLOCK: 2, VERIFY: 3, RELAY: 4 } as const;
export const AXF = { BLOCK_FAIL: 1, STALL: 2 } as const;   // flags: the hardware still reached the elevator while blocked / lease fail-safe tripped
const LEASE_MS = 500;                        // fast() and a completed update() within this, or the pusher lets go of the blocked axis
const HANDBACK_MAX = 1500;                   // ms after the reset: the hand-back ends (pilot's value re-injected) even if the ramp lags his stick
const PROBE_SETTLE = 60, PROBE_MIN = 0.002;  // release check: wait for the intercept call; stick change worth a check (axis step 0.00006)
const PASS_N = 3, RELAY_N = 5;               // consecutive check results to accept the pass-through / to give up (RELAY)
/** TMJ AFCS 5.1.3.6: the FWC allows the pusher while q_act < 1.05 q_stall (q_stall at MTOW and the present load factor) */
export function fwcPusherAllowed(iasKt: number, nz: number, flapDeg: number): boolean {
  if (nz <= 0) { return false; }
  const clmax = FWC_CLMAX.find(([f]) => flapDeg <= f + 1e-6)![1] * FWC_CL_SIM;
  const q = 0.5 * RHO0 * Math.pow(iasKt * 1.68781, 2), qStall = nz * W_MAX / (S_FT2 * clmax);
  return q < 1.05 * qStall;
}

const interp = (ys: number[], x: number): number => {
  if (x <= FLAP[0]) { return ys[0]; }
  for (let i = 1; i < FLAP.length; i++) {
    if (x <= FLAP[i]) { const f = (x - FLAP[i - 1]) / (FLAP[i] - FLAP[i - 1]); return ys[i - 1] + f * (ys[i] - ys[i - 1]); }
  }
  return ys[ys.length - 1];
};
/** shaker / pusher threshold and zero-lift AoA (deg) for a flap angle; icing lowers both */
export function spsThresholds(flapDeg: number, ice: boolean): { shk: number; psh: number; a0: number } {
  const d = ice ? ICE_D : 0;
  return { shk: interp(SHAKER, flapDeg) - d, psh: interp(PUSHER, flapDeg) - d, a0: interp(A0, flapDeg) };
}

export class SpsLogic {
  private last: Record<string, number> = {};
  private aoaPrev = NaN; private aoaT = 0; private rate = 0;
  private shk = [false, false];
  private push = false; private pushT = 0; private pushTest = false;
  private lockout = false;
  private wasAir = false; private liftT = -1e9;
  private pwrWas = [false, false]; private pwrT = [-1e9, -1e9];
  private vsw = [0, 0]; private vswT = 0;
  private apOffT = 0;
  // pusher elevator drive (fast path)
  private pilot = { v: NaN, t: 0, raw: 0 };  // pilot's stick from AXIS_ELEVATOR_SET (v1.34: or the elevator at the push start), position units
  private prePos = 0;                         // elevator position when the push started (no stick event seen: hand back to it)
  private driving = false;
  private cmd = 0;
  private fastT = 0;
  private resetT = 0;                         // v1.34: push reset -> hand-back time limit
  private sign = 1;                           // ELEVATOR_SET sign self-check (+1: + = elevator up, as the sim's ELEV_UP)
  private signChecked = false;
  private wr = { raw: NaN, t: 0, pos: NaN };
  // v1.34 hardware axis block (see the header)
  private ax: number = AX.OFF; private axFlags = 0;
  private leaseT = -1e9; private updT = -1e9;                // last fast() / completed update(): the lease
  private blockT = 0; private releaseT = 0;
  private fwd = { v: NaN, raw: NaN, t: -1e9 };              // last re-injected pilot value
  private passN = 0; private relayN = 0; private bfN = 0;
  private ovrFwd = false;

  /** axis = null: no axis control (v1.33 behaviour; offline benches of the logic alone) */
  constructor(private readonly axis: ElevAxisPort | null = null) { }

  private set(name: string, v: number): void { if (this.last[name] !== v) { this.last[name] = v; setL(name, v); } }

  /** AXIS_ELEVATOR_SET seen (KeyHooks; v1.34: blocked while the pusher drives, else passed through or re-injected): the pilot's stick.
   *  Runs on the Coherent key event, independent of Update - the lease fail-safe lives here. */
  public pilotElevator(raw: number, now = Date.now()): void {
    if (Math.abs(raw - this.wr.raw) <= 2 && now - this.wr.t < 500) { return; }   // our own write (alias)
    if (raw === this.fwd.raw && now - this.fwd.t < 200) { return; }            // our own re-injection (bypassed - not expected back)
    const v = clamp(raw / K16, -1, 1), prev = { v: this.pilot.v, t: this.pilot.t };
    this.pilot = { v, t: now, raw };
    if (!this.axis || this.ax === AX.OFF) {                                    // v1.33: passed through; re-asserted over at once
      if (this.push && !this.overridden()) { this.cmd = Math.min(this.cmd, v); this.write(this.cmd, now); }   // out of an override: from the stick
      return;
    }
    if (this.driving && !this.alive(now)) { this.stall(now); return; }        // systems update stalled: the pilot gets the elevator
    if (this.driving && !(this.push && this.overridden())) {                   // the pusher holds the elevator, the stick is blocked
      if (this.push) { this.cmd = Math.min(this.cmd, v); this.write(this.cmd, now); }
      return;
    }
    const seen = this.ax === AX.PASS || this.ax === AX.VERIFY ? this.probe(v, prev, now) : 0;
    if (seen > 0 || (seen === 0 && this.ax === AX.PASS)) { return; }          // the sim applied it itself
    this.reinject(now);
  }
  /** the lease: fast() ran and update() completed within LEASE_MS */
  private alive(now: number): boolean { return now - this.leaseT <= LEASE_MS && now - this.updT <= LEASE_MS; }
  /** fail-safe: stop driving, release the axis (or keep re-injecting in RELAY) - update() resumes a push that is still on */
  private stall(now: number): void {
    this.driving = false; this.axFlags |= AXF.STALL;
    console.error('[DO328 SPS] systems update stalled - elevator axis released to the pilot');
    this.release(now);
  }
  /** pass-through check on a pilot event (VERIFY after a release, and kept up in PASS): the sim applies an axis event before it
   *  notifies the gauge, so the elevator shows this event if the pass-through works and the value before it if the key is still blocked
   *  (VERIFY: our last re-injection, sent >= 1 frame ago; PASS: his previous event).  1 applied, -1 blocked, 0 no result.
   *  A wrong PASS would leave a blocked pilot without elevator, a wrong RELAY only re-injects what the sim applies anyway - so PASS
   *  takes 3 clean results in a row, a single 'blocked' run of 5 sends PASS back to RELAY; no checks while the sim AP flies. */
  private probe(v: number, prev: { v: number; t: number }, now: number): number {
    const u = this.ax === AX.VERIFY ? this.fwd : prev;
    if (this.ax === AX.VERIFY && now - this.releaseT < PROBE_SETTLE) { return 0; }
    if (now - u.t < 10 || isNaN(u.v) || Math.abs(v - u.v) < PROBE_MIN || num('AUTOPILOT MASTER', 'bool') > 0.5) { return 0; }
    const f = (num('ELEVATOR POSITION', 'position') - u.v) / (v - u.v);       // 1 = applied, 0 = blocked
    if (f >= 0.7 && f <= 1.5) {
      this.relayN = 0;
      if (this.ax === AX.VERIFY && ++this.passN >= PASS_N) { this.ax = AX.PASS; console.log('[DO328 SPS] elevator axis pass-through verified'); }
      return 1;
    }
    if (Math.abs(f) < 0.2) {
      this.passN = 0;
      if (++this.relayN >= RELAY_N) {
        this.ax = AX.RELAY;
        console.error('[DO328 SPS] AXIS_ELEVATOR_SET still blocked after the push - the pilot\'s axis is re-injected from now on');
      }
      return -1;
    }
    return 0;
  }
  private overridden(): boolean { return this.pilot.t > 0 && this.pilot.v >= OVERRIDE; }
  private write(pos: number, now: number): void {
    const raw = Math.round(clamp(pos, -1, 1) * this.sign * K16);
    this.wr = { raw, t: now, pos: clamp(pos, -1, 1) };
    SimVar.SetSimVarValue('K:ELEVATOR_SET', 'number', raw);
  }
  private reinject(now: number): void {
    if (!this.axis || this.pilot.t <= 0) { return; }
    this.fwd = { v: this.pilot.v, raw: this.pilot.raw, t: now };
    this.axis.forward(this.pilot.raw);
  }
  private blocked(): boolean { return this.ax === AX.BLOCK || this.ax === AX.RELAY; }
  /** block the hardware axis for a push (the first call is the key's first intercept registration) */
  private block(now: number): void {
    if (!this.axis || this.blocked()) { return; }
    if (!this.axis.intercept(false)) { return; }                               // no key manager yet: v1.33 behaviour, retried each frame
    if (this.ax === AX.OFF) { console.log('[DO328 SPS] elevator axis intercepted (blocked for the push)'); }
    this.ax = AX.BLOCK; this.blockT = now; this.bfN = 0;
  }
  /** the push is over: back to pass-through, the pilot's value re-injected until the pass-through is seen to work */
  private release(now: number): void {
    if (this.ax === AX.RELAY) { this.reinject(now); return; }                  // the sim kept it blocked: stays re-injected
    if (this.ax !== AX.BLOCK || !this.axis) { return; }
    this.reinject(now);
    this.axis.intercept(true);
    this.ax = AX.VERIFY; this.releaseT = now; this.passN = 0; this.relayN = 0;
  }
  /** diagnostics: while blocked and holding the push, does the elevator show the pusher's command or the pilot's hardware? */
  private blockCheck(now: number, pos: number): void {
    if (!this.push || this.overridden() || now - this.blockT < 150 || !this.blocked() || Math.abs(this.cmd - PUSH_POS) > 0.01) { return; }
    if (Math.abs(this.pilot.v - this.wr.pos) < 0.15) { return; }
    if (Math.abs(pos - this.pilot.v) < 0.03 && Math.abs(pos - this.wr.pos) > 0.1) {
      if (++this.bfN === 5 && !(this.axFlags & AXF.BLOCK_FAIL)) { this.axFlags |= AXF.BLOCK_FAIL; console.error('[DO328 SPS] hardware elevator axis not blocked during the push'); }
    } else if (Math.abs(pos - this.wr.pos) < 0.03) { this.bfN = 0; }
  }

  /** every gauge frame: the pusher's elevator drive (ramp in, hold, hand back) - idle unless the pusher has run */
  public fast(now: number): void {
    this.leaseT = now;
    if (this.driving && now - this.updT > LEASE_MS) { this.stall(now); }      // update() not completing: no push without its resets
    if (!this.driving) { this.fastT = now; return; }
    const dt = clamp((now - this.fastT) / 1000, 0, 0.1); this.fastT = now;
    if (this.axis && !this.pushTest) { this.block(now); }                    // in flight only (ground test: see the header)
    const pos = num('ELEVATOR POSITION', 'position');
    if (this.axis) { this.blockCheck(now, pos); }
    if (this.push && this.overridden()) {                                      // the pilot pulls through it
      this.cmd = this.pilot.v;
      if (!this.ovrFwd && this.blocked()) { this.ovrFwd = true; this.reinject(now); }   // his stick at once, even if he holds it still
      return;
    }
    this.ovrFwd = false;
    const target = this.push ? PUSH_POS : (this.pilot.t > 0 ? this.pilot.v : this.prePos);
    const r = (this.push ? RAMP_IN : RAMP_OUT) * dt;
    this.cmd += clamp(target - this.cmd, -r, r);
    if (this.push && this.pilot.t > 0) { this.cmd = Math.min(this.cmd, this.pilot.v); }   // v1.34: a stick further forward is followed
    // self-check: commanded down but the elevator went up by the same amount -> ELEVATOR_SET sign is the other way round
    if (this.push && !this.signChecked && now - this.pushT > 250 && this.cmd < -0.25 && (this.pilot.t === 0 || this.pilot.v < 0.1)) {
      this.signChecked = true;
      if (pos > 0.2 && Math.abs(pos + this.cmd) < 0.1) { this.sign = -this.sign; console.error('[DO328 SPS] ELEVATOR_SET sign reversed'); }
    }
    this.write(this.cmd, now);
    if (!this.push && (Math.abs(target - this.cmd) < 0.005 || now - this.resetT > HANDBACK_MAX)) {
      this.driving = false;
      if (this.axis) { this.release(now); }
    }
  }

  public update(now: number): void {
    const air = num('SIM ON GROUND', 'bool') < 0.5;
    if (air && !this.wasAir) { this.liftT = now; }
    this.wasAir = air;
    // power (QRH bus equipment list) and AOA validity
    const pwr = [dc('ESS_BUS') && CB.ok('A19'), dc('NON_ESS_2')];
    for (const i of [0, 1]) { if (pwr[i] && !this.pwrWas[i]) { this.pwrT[i] = now; } this.pwrWas[i] = pwr[i]; }
    const aoaFail = [num(FAIL.AOA_L) > 0.5, num(FAIL.AOA_R) > 0.5];
    const ok = [pwr[0] && !aoaFail[0], pwr[1] && !aoaFail[1]];
    // AoA + rate (filtered 0.3 s)
    const aoa = num('INCIDENCE ALPHA', 'degrees');
    const dt = (now - this.aoaT) / 1000;
    if (!isNaN(this.aoaPrev) && dt > 0.02 && dt < 1) { this.rate += ((aoa - this.aoaPrev) / dt - this.rate) * Math.min(1, dt / 0.3); }
    if (isNaN(this.aoaPrev) || dt > 0.02) { this.aoaPrev = aoa; this.aoaT = now; }
    const ice = num(OH.HORN_LH) > 0.5 && num(OH.HORN_RH) > 0.5;
    const th = spsThresholds(num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees'), ice);
    const thP = th.psh - Math.min(RATE_MAX, RATE_LEAD * Math.max(0, this.rate));
    // ground test (WOW, AOA probes heated)
    const test = [num(SPS.TEST_L) > 0.5 && !air && num(OH.PROBES_1) > 0.5, num(SPS.TEST_R) > 0.5 && !air && num(OH.PROBES_2) > 0.5];
    // shakers
    for (const i of [0, 1]) {
      const above = this.shk[i] ? aoa > th.shk - HYST : aoa >= th.shk;
      this.shk[i] = ok[i] && ((air && above) || test[i]);
    }
    // pusher: armed, fire, reset
    const off = num(SPS.PUSHER_BTN) > 0.5;
    if (off && air) { this.lockout = true; }
    if (!off && !air) { this.lockout = false; }
    const avail = ok[0] && ok[1];
    const fwcOk = fwcPusherAllowed(num('AIRSPEED INDICATED', 'knots'), num('G FORCE', 'gforce'), num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees'));
    const base = avail && !off && !this.lockout && air && now - this.liftT >= INHIBIT && now - this.pwrT[0] >= INHIBIT && now - this.pwrT[1] >= INHIBIT;
    const armed = base && fwcOk;                       // v1.23: the FWC monitor gates the start of a push only
    const pTest = avail && !off && !this.lockout && test[0] && test[1];
    if (!this.push) {
      if ((armed && aoa >= thP) || pTest) {
        this.push = true; this.pushT = now; this.pushTest = pTest && !armed;
        this.prePos = num('ELEVATOR POSITION', 'position'); if (!this.driving) { this.cmd = this.prePos; } this.driving = true; this.fastT = now;
        // v1.34: the axis was not intercepted yet - the elevator is the pilot's stick until his first event arrives (override, hand-back)
        if (this.axis && this.ax === AX.OFF) { this.pilot = { v: this.prePos, t: now, raw: Math.round(this.prePos * K16) }; }
        if (!this.pushTest) { this.block(now); }
      }
    } else {
      const g = num('G FORCE', 'gforce');
      const reset = this.pushTest ? !pTest : (!base || (now - this.pushT >= PUSH_MIN && (aoa < th.shk || g <= RESET_G)));
      if (reset) { this.push = false; this.resetT = now; }
    }
    if (this.push && !this.driving) { this.cmd = num('ELEVATOR POSITION', 'position'); this.driving = true; this.fastT = now; }   // after a stall
    // autopilot off with the shaker / pusher (it does not re-engage by itself)
    if (air && (this.shk[0] || this.shk[1] || this.push) && num('AUTOPILOT MASTER', 'bool') > 0.5 && now - this.apOffT > 1000) {
      this.apOffT = now; SimVar.SetSimVarValue('K:AUTOPILOT_OFF', 'number', 0);
    }
    // low speed awareness band: the IAS at which the present lift needs the shaker AoA, CL ~ (AoA - a0)
    const ias = num('AIRSPEED INDICATED', 'knots'), da = aoa - th.a0, dShk = th.shk - th.a0;
    const fdt = clamp((now - this.vswT) / 1000, 0, 1); this.vswT = now;
    for (const i of [0, 1]) {
      if (!air || !ok[i] || ias < 50 || da < 0.5) { this.vsw[i] = 0; continue; }
      const v = Math.min(ias * 1.5, ias * Math.sqrt(da / dShk));
      this.vsw[i] = this.vsw[i] > 0 ? this.vsw[i] + (v - this.vsw[i]) * Math.min(1, fdt / 1.0) : v;
    }
    // outputs
    this.set(SPS.SHAKER_L, this.shk[0] ? 1 : 0); this.set(SPS.SHAKER_R, this.shk[1] ? 1 : 0);
    this.set(SPS.PUSHER, this.push ? 1 : 0); this.set(SPS.ARMED, armed ? 1 : 0);
    this.set(SPS.PUSHER_OFF_LT, lampPower() && (off || this.lockout || num(ELEC.LAMP_TEST) > 0.5) ? 1 : 0);   // v0.31: powered, lamp test
    this.set(SPS.FAULT, (ok[0] ? 0 : 1) | (ok[1] ? 0 : 2) | (avail ? 0 : 4) | (ok[0] ? 0 : 8) | (ok[1] ? 0 : 16));
    this.set(SPS.VSW_1, Math.round(this.vsw[0] * 10) / 10); this.set(SPS.VSW_2, Math.round(this.vsw[1] * 10) / 10);
    this.set(SPS.AOA_SHK, Math.round(th.shk * 10) / 10); this.set(SPS.AOA_PSH, Math.round(thP * 10) / 10);
    this.set(SPS_AXIS.STATE, this.ax + 10 * this.axFlags);
    this.set(SPS_AXIS.PILOT, this.pilot.t > 0 ? Math.round(this.pilot.v * 100) : -999);
    this.updT = now;                                                           // v1.34 lease: update() completed
  }
  /** v1.34 diagnostics (benches) */
  public get axisState(): { state: number; flags: number } { return { state: this.ax, flags: this.axFlags }; }
}
