/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET nosewheel steering (v0.53 gear / hydraulics pass, 2026-10-11).  Spec sys/ref/gear_spec.md section 5 (TMJ Landing Gear =
// T-LG p75-86, FCOM 12-32 = F-LG p26-27, FCOM 12-29 = F-HYD p30), sim side sys/ref/msfs_gear.md section 4.
//   system     electrically controlled (ECU on DC BUS 1, CB C4, via the NWS switch-light), hydraulically powered by system B (either
//              pump).  NWS switch-light (main panel): out = ON, pushed in = OFF (OFF caption, bypass: the wheel castors).
//   enable     ECU powered and its self-test passed, NLG down and locked, NLG on the ground for 0.5 s (bounce resets it), B pressure
//              (T-LG p80-83).  Gear unlocked / NLG airborne: bypass, centred by the strut cams.
//   authority  rudder pedals +-10 deg; the tiller +-60 deg with NWS HIGH (pedestal switch-light) pushed in; the tiller knob held =
//              pedal steering disconnected (T-LG p81-84).  EFB setting 'full' (no tiller hardware): the pedals stand in for the tiller.
//   v1.23      (the author 2026-10-25: 'when NWS HIGH is not turned on the nose wheel steering is extremely sensitive it makes takeoffs and
//              landings a bit difficult'): in 'full' the pedals had +-60 deg at every speed and whatever NWS HIGH said (flight_model has no
//              speed schedule: min_available_steering_angle_pct 1.0).  Now 'full' gives the pedals the tiller's +-60 deg only with NWS
//              HIGH pushed in, as the tiller (QRH: NWS HIGH ON for taxi, OFF before take-off and in the final checks), and fades that to
//              the pedals' +-10 deg between FULL_KT and PEDAL_KT ground speed (INFERRED convenience - the real tiller has no schedule, but
//              the pedals are also the rudder).  NWS HIGH off: +-10 deg as in 'real'.
//   v1.79      (the author 2026-11-16: 'rudder/nws is very sensitive at high speeds on the ground ... during the T/O roll as well'): the pedal
//              authority fades with ground speed, +-10 deg up to SCHED_KT, down to +-PEDAL_HI deg at HI_KT and above (ESTIMATED / INFERRED
//              convenience: the TMJ gives +-10 deg with no schedule, but at take-off and landing speeds the rudder does the steering and the
//              sim's nose tyre at +-10 deg makes desktop pedals twitchy).  The tiller (+-60 deg with NWS HIGH) and towing are not scheduled.
//   v1.83      (the author 2026-11-16, live session 2: 'Steering still felt excessive' with the v1.79 schedule + the nose tyre's high-speed grip
//              10 -> 3): yaw per 1 % pedal on the runway was 1.35 / 0.73 / 0.42 deg/s at 40-60 / 60-80 / 80-100 kt (v1.79), 0.62 / 0.33 at
//              60-80 / 80-100 with the grip at 3.  The pedal authority now fades from +-10 deg at SCHED_KT (20 kt) to +-PEDAL_HI = 1 deg at
//              HI_KT = 60 kt (v1.79: 3 deg at 80 kt) - about half the nosewheel at 40-50 kt and a third above 60 kt; the rudder steers at
//              take-off and landing speeds.  Taxi (<= 20 kt) unchanged.  ESTIMATED / INFERRED convenience as v1.79.
//   v1.91      (live session 4, 2026-11-17, s3 squawk 10 'rudder / NWS still very sensitive at high speed'): a 10 Hz log of the real
//              nosewheel angle (GEAR STEER ANGLE:0) showed the sim steers it at 60 deg x pedal (the contact point's angle) and only CLIPS
//              it at NOSEWHEEL MAX STEERING ANGLE - with the 1 deg authority above 60 kt every tap beyond ~2 % pedal put the wheel at the
//              full 1 deg (~7.5 deg/s of yaw at 100 kt, matching the log).  The limit written is now the authority times the pedal
//              (prop()): the pedal steers the nosewheel in proportion over its whole travel (TMJ: pedals +-10 deg) from PROP_HI_KT up,
//              blended from the sim's own 60 deg-per-pedal at PROP_LO_KT and below (taxi unchanged).  The tiller, towing and an
//              authority above the pedal range ('pedals 60' with NWS HIGH) are passed through as before.  Written every frame (fast()).
//              Live A/B (page injection, same law): yaw per 1 % pedal at 45-110 kt 0.40 -> 0.15 deg/s; main-gear grip 10 -> 40 and rudder
//              elasticity 5 -> 1 gave nothing measurable on top (flight_model unchanged).  the author: 'I think that felt better'.
//   sim        the sim cannot separate pedal and tiller steering or castor at run time (msfs_gear.md 4.3-4.4): the authority is set with
//              NOSEWHEEL MAX STEERING ANGLE (degrees, written as a plain number - v0.64c) - 10 deg for the pedals, 60 deg while the tiller axis is in use (STEER INPUT CONTROL) with
//              NWS HIGH; 0 (held straight - the real wheel castors) with NWS off / failed / no pressure; towing (sim pushback, GSX
//              pushback or the GSX bypass pin) frees it to 60 deg (towing allowed with NWS off, F-LG p26).  Low B pressure (DC pump
//              only) reduces it below 1500 psi (QRH p163: 'avoid abrupt inputs' - INFERRED mapping).
//   alerts     NWS FAIL (ECU fault, or switched on without power), NWS BYPASS FAIL (failure), NWS INOP (blue: NLG down-locked and the
//              switch OFF), NWS HIGH (blue on the ground, amber with T/O power or in flight) (F-LG p10-11, T-LG p103).
import { CB } from '../shared/Cb';
import { ELEC, ENG, FAIL, NWS, tlaPct } from '../shared/LVars';
import { storeGet } from '../shared/MapBus';
import { dc, lampPower, num, setL } from '../shared/SimUtil';
import { GSXV as GSX } from '../shared/Gsx';

export const NWSV = { PEDAL: 10, TILLER: 60, P_MIN: 800, P_FULL: 1500, WOW_S: 0.5, TEST_S: 1.0, FULL_KT: 12, PEDAL_KT: 30,
  SCHED_KT: 20, HI_KT: 60, PEDAL_HI: 1,     // v1.83: pedal authority +-10 deg to 20 kt ground speed, fading to +-1 deg at 60 kt (v1.79: 3 deg at 80 kt)
  SIM_DEG: 60, PROP_LO_KT: 20, PROP_HI_KT: 40 } as const;   // v1.91: the sim's nosewheel per full pedal (contact point 0), proportional blend
export interface NwsHyd { pB: number }

/** v1.91: the limit to write for a pedal-steering authority 'auth' (deg), |pedal| 0..1 and ground speed - the sim steers min(SIM_DEG x
 *  pedal, limit), so a limit of auth x pedal makes the wheel follow the pedal in proportion; below PROP_LO_KT the sim's own gain (taxi as
 *  before), blended to auth per full pedal by PROP_HI_KT.  pass = tiller / towing / above the pedal range: the authority itself. */
export const nwsProp = (auth: number, pedal: number, gsKt: number, pass: boolean): number => {
  if (pass || auth <= 0) { return Math.max(0, auth); }
  const f = Math.max(0, Math.min(1, (gsKt - NWSV.PROP_LO_KT) / (NWSV.PROP_HI_KT - NWSV.PROP_LO_KT)));
  const k = NWSV.SIM_DEG + (auth - NWSV.SIM_DEG) * f;                        // deg per full pedal
  return Math.min(auth, k * Math.min(1, Math.abs(pedal)));
};

export class NwsLogic {
  private wowT = -1; private pwrT = -1;
  private cfg = 'real'; private t0 = -1;
  private sentDeg = -1; private sentT = 0;
  public maxDeg = 0;                        // the authority (deg) - L:DO328_NWS_MAX_DEG
  private pass = false;                     // v1.91: tiller / towing - the authority is written as is
  public limitDeg = 0;                      // v1.91: the limit last computed (authority x pedal)

  constructor(private readonly hyd: NwsHyd = { pB: 3000 }) {}

  /** v1.91: every frame (SystemsHost.Update) - the proportional pedal limit follows the pedal without the 10 Hz lag */
  public fast(now: number): void { if (this.sentDeg >= 0) { this.drive(now); } }

  private drive(now: number): void {
    const lim = nwsProp(this.maxDeg, num('RUDDER POSITION', 'percent over 100'), Math.abs(num('GROUND VELOCITY', 'knots')), this.pass);
    this.limitDeg = lim;
    if (Math.abs(lim - this.sentDeg) > 0.004 || now - this.sentT > 5000) {
      this.sentDeg = lim; this.sentT = now;
      // v0.64c (the author, route test 2026-10-13: 'I have no nosewheel steering still'): the sim stores the number written here WITHOUT unit
      // conversion and reads it back as DEGREES - 60 deg sent as 1.047 'radians' became a 1.05 deg limit (read live through the debugger:
      // 'radians' 60 -> 60 deg, 'number' 45 -> 45 deg, 'degrees' 60 -> 1.047 deg).  Write the degrees as a plain number.
      SimVar.SetSimVarValue('NOSEWHEEL MAX STEERING ANGLE', 'number', lim);
    }
  }

  public update(now: number): void {
    // v0.60 (the author: 'When I change the setting in the EFB it seems to automatically change back to real'): the mode lives in
    // L:DO328_NWS_FULL, written by the EFB.  The stored setting (DataStorage) only restores it during the first 5 s after start-up -
    // v0.53 re-read the store every second, so a store write that did not take put the mode straight back to 'real'.
    if (this.t0 < 0) { this.t0 = now; }
    if (now - this.t0 < 5000 && storeGet(NWS.CFG) === 'full' && num(NWS.FULL) < 0.5) { setL(NWS.FULL, 1); }
    this.cfg = num(NWS.FULL) > 0.5 ? 'full' : 'real';
    const off = num(NWS.OFF) > 0.5, high = num(NWS.HIGH) > 0.5, disc = num(NWS.DISC) > 0.5;
    const ecu = dc('DC_BUS_1') && CB.ok('C4') && !off;
    if (ecu) { if (this.pwrT < 0) { this.pwrT = now; } } else { this.pwrT = -1; }
    const fail = num(FAIL.NWS) > 0.5, bypassFail = num(FAIL.NWS_BYPASS) > 0.5;
    const tested = ecu && now - this.pwrT >= NWSV.TEST_S * 1000;
    const nlgDown = num('GEAR CENTER POSITION', 'percent over 100') > 0.99;
    const nlgWow = num('CONTACT POINT IS ON GROUND:0', 'bool') > 0.5;
    if (nlgWow && nlgDown) { if (this.wowT < 0) { this.wowT = now; } } else { this.wowT = -1; }
    const pB = this.hyd.pB;
    const active = tested && !fail && nlgDown && nlgWow && now - this.wowT >= NWSV.WOW_S * 1000 && pB >= NWSV.P_MIN;
    // ---------------------------------------------------------------- authority
    const tiller = Math.abs(num('STEER INPUT CONTROL', 'percent over 100')) > 0.03;
    const full = this.cfg === 'full';
    // v1.23: 'full' = the pedals act as the tiller only with NWS HIGH in, faded to the pedal authority by PEDAL_KT ground speed
    const gs = Math.abs(num('GROUND VELOCITY', 'knots'));
    const fade = Math.max(0, Math.min(1, (NWSV.PEDAL_KT - gs) / (NWSV.PEDAL_KT - NWSV.FULL_KT)));
    const pedalDeg = NWSV.PEDAL + (NWSV.PEDAL_HI - NWSV.PEDAL) * Math.max(0, Math.min(1, (gs - NWSV.SCHED_KT) / (NWSV.HI_KT - NWSV.SCHED_KT)));   // v1.79
    const pedals = disc && high ? 0 : (full && high ? pedalDeg + (NWSV.TILLER - NWSV.PEDAL) * fade : pedalDeg);
    const tillerOk = high;                                      // v1.23: the tiller axis needs NWS HIGH in either setting (T-LG p80)
    let deg = tiller && tillerOk ? NWSV.TILLER : pedals;
    deg *= Math.max(0, Math.min(1, (pB - NWSV.P_MIN) / (NWSV.P_FULL - NWSV.P_MIN)));
    if (!active) { deg = 0; }
    // towing: sim pushback (state 1 / 2 = turning, or a tug attached), GSX pushback running (departure state 5) or its bypass pin
    const pushState = Math.round(num('PUSHBACK STATE', 'enum')), pushAtt = num('PUSHBACK ATTACHED', 'bool') > 0.5;
    const towing = pushState === 1 || pushState === 2 || pushAtt || Math.round(num(GSX.DEPART)) === 5 || num(GSX.BYPASS_PIN) > 0.5;
    if (towing && nlgWow) { deg = NWSV.TILLER; }
    this.maxDeg = deg;
    this.pass = (tiller && tillerOk) || (towing && nlgWow);
    this.drive(now);
    // ---------------------------------------------------------------- captions and state
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    setL(NWS.LT_NWS, lp ? 1 : 0);                                         // 'NWS' legend lit whenever powered (F-LG p8)
    setL(NWS.LT_OFF, lp && (off || lt) ? 1 : 0);
    setL(NWS.LT_HIGH, lp && (high || lt) ? 1 : 0);
    const nfail = fail || (!off && !(dc('DC_BUS_1') && CB.ok('C4')) && nlgDown);
    setL(NWS.ON, ecu ? 1 : 0);
    setL(NWS.FAIL, (nfail ? 1 : 0) | (bypassFail ? 2 : 0));
    setL(NWS.ACTIVE, active ? 1 : 0);
    setL(NWS.MAX, Math.round(deg));
  }

  /** CAS helpers (CasLogic) */
  public static highAmber(): boolean {
    const high = num(NWS.HIGH) > 0.5, wow = num('CONTACT POINT IS ON GROUND:0', 'bool') > 0.5;
    const to = Math.max(num(ENG.TLA_1), num(ENG.TLA_2)) >= tlaPct(36);
    return high && (!wow || to);
  }
}
