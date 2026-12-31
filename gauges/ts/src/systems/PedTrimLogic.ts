/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - pedestal TRIM panel (v0.41, 2026-10-10; model build_pedestal.py v4.1, behaviours make_cfg.py trim_components).
// the author: 'Go ahead and animate the other trim switches'.  Sources: TMJ 27 Flight Controls Fig. 20 (Trim Control Panel), 5.2 (aileron trim),
// 5.3 (rudder trim), 5.4 (elevator trim); colour handout (layout, legends); overhead CB panel (handout ids).
//   AIL (main)     double rocker LH / RH -> the main motor of the LH aileron tab actuator.  ESS BUS + CB B9 AIL TRIM.  Locked out while the
//                  standby circuit is active ('A lockout circuit disables the main trim motor when the standby motor is in use').
//   STBY AIL TRIM  double rocker LH / RH -> the standby motor (BUS 1 = DC BUS 1 + CB B6 STBY AIL TRIM); using it latches the standby
//                  circuit: white STBY AIL in the guarded RESET STBY AIL switch-light, main motor locked out until it is pushed.
//   RUD            rudder trim selector L / R (spring centred) -> the single DC motor (ESS BUS + CB B10 RUDDER TRIM).  RUD switch-light
//                  24CC: pushed in = actuator disabled (power lines interrupted), white OFF in the button; out = enabled.  The sim's
//                  rudder trim is disabled too (K:RUDDER_TRIM_DISABLED_SET), so hardware rudder-trim bindings stop as well.
//   STBY ELEV TRIM split rocker DN (forward) / UP (aft) -> both tab actuators through the standby circuit (DC BUS 1 + CB B7 STBY ELEV
//                  TRIM); using it latches the standby circuit (white STBY ELEV) which locks out the normal trim (control-wheel switches,
//                  YokeLogic) 'and auto-trim' until RESET STBY ELEV is pushed; like the wheel switches it disengages the autopilot
//                  (Autoflight 'Activating the normal or STBY elevator trim switches').
//   Mouse (make_cfg): hold left button = LH / L / DN, right button = RH / R / UP; wheel = 0.25 s pulses (up = RH / R / DN).
//   INFERRED / ESTIMATED: all trim rates (no data); the lamps on the bus of their circuit; the lock-out of the sim autopilot's own pitch
//   trim is not modelled (the AP is disengaged when STBY ELEV TRIM is used; engaging it again is not prevented); a hold over 20 s is
//   dropped (a lost mouse release must not make a runaway).
import { CB } from '../shared/Cb';
import { dc, num, setL } from '../shared/SimUtil';

export const PT_LV = {
  HOLD: (c: string): string => `L:DO328_PT_${c}`,          // -1 / 0 / +1 while the mouse button is held (AIL, SAIL, RUD, SELEV)
  PE: (c: string): string => `L:DO328_PT_${c}_PE`,          // wheel pulse end, sim time s
  PD: (c: string): string => `L:DO328_PT_${c}_PD`,          // wheel pulse direction
  CMD: (c: string): string => `L:DO328_PT_${c}_CMD`,        // resulting command after power / lock-outs (debug, bench)
  STBY_AIL: 'L:DO328_TRIM_STBY_AIL',                        // 1 = standby aileron circuit active (main motor locked out)
  STBY_ELEV: 'L:DO328_TRIM_STBY_ELEV',                      // 1 = standby elevator circuit active (normal + auto trim locked out)
  RUD_OFF: 'L:DO328_TRIM_RUD_OFF',                          // 1 = RUD switch-light pushed in (actuator disabled)
  LT_STBY_AIL: 'L:DO328_LT_STBY_AIL', LT_STBY_ELEV: 'L:DO328_LT_STBY_ELEV', LT_RUD_OFF: 'L:DO328_LT_RUD_OFF',
} as const;
/** trim rates, fraction of the -1..1 range per second - ESTIMATED (the manuals give no rates) */
export const PT_RATE = { AIL: 0.10, SAIL: 0.05, RUD: 0.10, SELEV: 0.03 };
const HOLD_MAX = 20000;
const CTL = ['AIL', 'SAIL', 'RUD', 'SELEV'] as const;
type Ctl = typeof CTL[number];

export class PedTrimLogic {
  private holdT: Record<string, number> = {};
  private tgt: Record<string, number | null> = { AIL: null, RUD: null, ELEV: null };
  private lastT = 0;
  private apCut = false;
  private rudDis = -1;
  private last: Record<string, number> = {};
  private set(name: string, v: number): void { if (this.last[name] !== v) { this.last[name] = v; setL(name, v); } }

  private cmd(c: Ctl, now: number, simT: number): number {
    const h = Math.round(num(PT_LV.HOLD(c)));
    if (h !== 0) {
      if (this.holdT[c] === undefined || this.holdT[c] < 0) { this.holdT[c] = now; }
      if (now - this.holdT[c] > HOLD_MAX) { setL(PT_LV.HOLD(c), 0); this.holdT[c] = -1; return 0; }
      return Math.sign(h);
    }
    this.holdT[c] = -1;
    return simT < num(PT_LV.PE(c)) ? Math.sign(num(PT_LV.PD(c))) : 0;
  }

  /** integrate one sim trim axis (AILERON / RUDDER / ELEVATOR TRIM PCT, -1..1) and send it */
  private drive(axis: 'AIL' | 'RUD' | 'ELEV', rate: number, dt: number): void {
    const v = axis === 'AIL' ? 'AILERON TRIM PCT' : axis === 'RUD' ? 'RUDDER TRIM PCT' : 'ELEVATOR TRIM PCT';
    if (rate === 0) { this.tgt[axis] = null; return; }
    let t = this.tgt[axis];
    if (t === null) { t = num(v, 'percent over 100'); }
    t = Math.max(-1, Math.min(1, t + rate * dt)); this.tgt[axis] = t;
    const k = axis === 'AIL' ? 'K:AILERON_TRIM_SET_EX1' : axis === 'RUD' ? 'K:RUDDER_TRIM_SET_EX1' : 'K:ELEVATOR_TRIM_SET';
    SimVar.SetSimVarValue(k, 'number', Math.round(t * (axis === 'ELEV' ? 16383 : 16384)));
  }

  public update(now: number): void {
    const dt = this.lastT ? Math.min(0.5, Math.max(0, (now - this.lastT) / 1000)) : 0; this.lastT = now;
    const simT = num('E:SIMULATION TIME', 'seconds');
    const c: Record<Ctl, number> = { AIL: 0, SAIL: 0, RUD: 0, SELEV: 0 };
    for (const k of CTL) { c[k] = this.cmd(k, now, simT); }
    const ess = dc('ESS_BUS'), bus1 = dc('DC_BUS_1');
    // ---- standby latches (set by using the standby switch with its circuit powered; reset by the guarded buttons, make_cfg)
    const sailPwr = bus1 && CB.ok('B6'), selevPwr = bus1 && CB.ok('B7');
    if (c.SAIL !== 0 && sailPwr && num(PT_LV.STBY_AIL) < 0.5) { setL(PT_LV.STBY_AIL, 1); }
    if (c.SELEV !== 0 && selevPwr && num(PT_LV.STBY_ELEV) < 0.5) { setL(PT_LV.STBY_ELEV, 1); }
    const stbyAil = num(PT_LV.STBY_AIL) > 0.5, stbyElev = num(PT_LV.STBY_ELEV) > 0.5, rudOff = num(PT_LV.RUD_OFF) > 0.5;
    // ---- aileron: main motor (locked out while STBY AIL is latched) + standby motor on the same tab
    const ailMain = c.AIL !== 0 && ess && CB.ok('B9') && !stbyAil ? c.AIL : 0;
    const ailStby = c.SAIL !== 0 && sailPwr ? c.SAIL : 0;
    this.set(PT_LV.CMD('AIL'), ailMain); this.set(PT_LV.CMD('SAIL'), ailStby);
    this.drive('AIL', ailMain * PT_RATE.AIL + ailStby * PT_RATE.SAIL, dt);
    // ---- rudder
    const rud = c.RUD !== 0 && ess && CB.ok('B10') && !rudOff ? c.RUD : 0;
    this.set(PT_LV.CMD('RUD'), rud);
    this.drive('RUD', rud * PT_RATE.RUD, dt);
    const dis = rudOff ? 1 : 0;
    if (dis !== this.rudDis) { this.rudDis = dis; SimVar.SetSimVarValue('K:RUDDER_TRIM_DISABLED_SET', 'number', dis); }
    // ---- standby elevator (both actuators through the standby circuit); using it disengages the autopilot
    const elev = c.SELEV !== 0 && selevPwr ? c.SELEV : 0;
    this.set(PT_LV.CMD('SELEV'), elev);
    if (elev !== 0) {
      if (!this.apCut && num('AUTOPILOT MASTER', 'bool') > 0.5) { SimVar.SetSimVarValue('K:AUTOPILOT_OFF', 'number', 0); }
      this.apCut = true;
    } else { this.apCut = false; }
    this.drive('ELEV', elev * PT_RATE.SELEV, dt);
    // ---- switch-light lamps (white legends): STBY on the standby circuit's bus, RUD OFF on the ESS BUS - INFERRED supplies
    this.set(PT_LV.LT_STBY_AIL, stbyAil && bus1 ? 1 : 0);
    this.set(PT_LV.LT_STBY_ELEV, stbyElev && bus1 ? 1 : 0);
    this.set(PT_LV.LT_RUD_OFF, rudOff && ess ? 1 : 0);
  }
}
