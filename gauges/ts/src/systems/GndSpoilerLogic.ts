/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET ground spoilers (v0.26b, 2026-10-08).  the author (flight test 2026-10-08c): 'Was able to keep the nose up almost indefinitely on
// landing ... We will need to code in the ground spoilers'.  Source: TMJ 27 Flight Controls 8.4 (ground spoiler operation 8.4.2.6-8.4.2.13)
// and TMJ 76 Engine Controls (thrust lever cam switches 3CS / 5CS / 16CS / 17CS at 15 deg TLA).
//   armed      GND SPOIL button (pedestal, 2CS) pushed in AND landing gear lever DOWN (relay 2GA) AND 28 VDC ESS (CB GND SPOIL A
//              inboard / B outboard).  Button pushed out (OFF caption) disarms and stows at once.
//   auto       armed + WOW (PSEU) + thrust levers below 15 deg TLA + wheel speed > 45 kt (ASCU) -> inboard pair, outboard pair 2 s later
//              (landing and rejected take-off alike).  Auto-stow when the wheel speed falls below 25 kt, a lever goes above 15 deg, WOW
//              is lost or the system is disarmed.  In flight: inhibited (no WOW).
//   MAN DEPLOY guarded button (53CS): overrides the lever switches and the ASCU - button on + WOW deploys.
//   sim        one spoiler handle for both pairs: 50 % = inboard out, 100 % = both (lift dump / drag: flight_model.cfg
//              lift_coef_spoilers / drag_coef_spoilers, v0.26b).  The sim's own auto-spoiler is off (auto_spoiler_available 0);
//              this module owns the handle and pulls back any other spoiler input (the 328JET has no speed brake lever).
//   INFERRED   wheel speed = ground speed; WOW = SIM ON GROUND; both levers below 15 deg (each pair has a LH and a RH cam switch).
//   v0.26b     the system starts armed (L:DO328_GSP_OFF = 0) - the normal setting.
//   v0.31      cockpit pass: the pedestal GND SPOIL button (L:DO328_GSP_OFF toggles) and the guarded MAN DEPLOY button (L:DO328_GSP_MAN)
//              are clickable; captions (TMJ 27 8.4.2.4 / 8.4.2.7): OFF while the button is out (ESS BUS), MAN DEPLOY when relay 33CS
//              energizes = button in + system on + WOW; both in the annunciator lamp test.
//   v0.53      gear / hydraulics pass: inboard pair = system B, outboard = system A (T-FC p84-91; the sim's spoiler actuator is fed by
//              either, sys/hyd_model.py v2): a pair deploys only with its system pressurised (>= 1500 psi, INFERRED); the automatic
//              enable comes from the anti-skid units - normal ASCU enables the inboard pair, alternate ASCU the outboard (F-HYD p21, p24),
//              so NORM / ALT ANTISKID FAIL loses that pair's auto deployment (QRH p214-215; MAN DEPLOY still works).  'Gear lever
//              down' (relay 2GA) is the 328 lever (GearLogic), not the sim handle.
import { CB } from '../shared/Cb';
import { ANN, BRK, ELEC, ENG, LEVER, tlaPct } from '../shared/LVars';
import { Pacer, dc, num, setL } from '../shared/SimUtil';

export const GSP = {
  OFF: 'L:DO328_GSP_OFF',          // 1 = GND SPOIL button pushed out (OFF caption)
  MAN: 'L:DO328_GSP_MAN',          // 1 = MAN DEPLOY pushed in
  STATE: 'L:DO328_GSP_STATE',      // 0 off / not armed, 1 armed, 2 inboard out, 3 both out
} as const;

const CAM = tlaPct(15);            // lever % at 15 deg TLA
const V_DEPLOY = 45, V_STOW = 25;  // kt, ASCU
const OB_DELAY = 2000;             // ms, outboard after inboard

export class GndSpoilerLogic {
  constructor(private readonly hyd: { pA: number; pB: number } = { pA: 3000, pB: 3000 }) {}
  private pace = new Pacer(400);
  private latched = false;         // ASCU: deployed above 45 kt, holds down to 25 kt
  private tDeploy = 0;
  private lastState = -1;
  private lt: Record<string, number> = {};

  public update(now: number): void {
    const ess = dc('ESS_BUS'), pwA = ess && CB.ok('B12'), pwB = ess && CB.ok('B13');
    const on = num(GSP.OFF) < 0.5, man = num(GSP.MAN) > 0.5;
    const gearDn = num(LEVER.GEAR) > 0.5;
    const wow = num('SIM ON GROUND', 'bool') > 0.5;
    const levers = num(ENG.TLA_1) < CAM && num(ENG.TLA_2) < CAM;
    const v = num('GROUND VELOCITY', 'knots');
    const armed = on && gearDn && (pwA || pwB);
    if (!armed || !wow || !levers) { this.latched = false; }
    else if (v > V_DEPLOY) { this.latched = true; }
    else if (v < V_STOW) { this.latched = false; }
    const deploy = armed && wow && (this.latched || man);
    if (deploy && !this.tDeploy) { this.tDeploy = now; }
    if (!deploy) { this.tDeploy = 0; }
    // inboard pair on CB A + system B + normal ASCU, outboard on CB B + system A + alternate ASCU; outboard 2 s after inboard
    const ascu = (k: string): boolean => { const v = Math.round(num(k)); return v === 0 || v === 1; };
    const ibAuto = man || ascu(BRK.ASKID_NORM), obAuto = man || ascu(BRK.ASKID_ALT);
    const ib = deploy && pwA && ibAuto && this.hyd.pB >= 1500, ob = deploy && pwB && obAuto && this.hyd.pA >= 1500 && now - this.tDeploy >= OB_DELAY;
    const want = ib && ob ? 100 : ib || ob ? 50 : 0;
    const state = want >= 100 ? 3 : want > 0 ? 2 : armed ? 1 : 0;
    if (state !== this.lastState) { this.lastState = state; setL(GSP.STATE, state); }
    // captions (v0.31)
    const test = num(ELEC.LAMP_TEST) > 0.5;
    this.lamp(ANN.GSP_OFF_LT, ess && (!on || test));
    this.lamp(ANN.GSP_MAN_LT, ess && ((man && on && wow) || test));
    const handle = num('SPOILERS HANDLE POSITION', 'percent');
    if (Math.abs(handle - want) > 2 && this.pace.ready('h', now)) { SimVar.SetSimVarValue('K:SPOILERS_SET', 'number', Math.round(want / 100 * 16383)); }
  }

  private lamp(lv: string, on: boolean): void {
    const v = on ? 1 : 0;
    if (this.lt[lv] !== v) { this.lt[lv] = v; setL(lv, v); }
  }
}
