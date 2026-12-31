/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET landing gear (v0.22 indication; v2 = v0.53 gear / hydraulics pass, 2026-10-11, the author: 'Drive the sim').  Spec
// sys/ref/gear_spec.md (TMJ Landing Gear = T-LG, FCOM 12-32 = F-LG, QRH), sim side sys/ref/msfs_gear.md.
//   lever      the cockpit lever is ours (L:DO328_GEAR_LEVER, 1 DN / 0 UP).  Model click, EFB and hardware gear keys (GEAR_TOGGLE / UP /
//              DOWN / SET, intercepted) are requests.  The lever-lock solenoid holds it DOWN until all six WOW sensors report the legs
//              unloaded (PSEU DO_31A, 28 VDC ESS, CB C11 side - T-LG p38); DN LCK REL (held 2.5 s here) overrides it mechanically.
//   selector   PSEU: UP solenoid = lever UP, ESS + CB C11 GEAR RETRACT, every leg airborne, not all three up-locked; DN solenoid = lever
//              DN, ESS + CB C12 GEAR EXTEND, not all six down-locked (T-LG p37-44; handout CB ids).  Both off = neutral.
//   sim        the sim's gear handle is a slave: it follows the selector only while system A can move the gear (>= 1000 psi, INFERRED;
//              the EX1 gear actuator itself slows below 1500 psi and stops below 500).  Otherwise it holds where it is, so the gear
//              stays up (or down) with the lever moved - the UNLK lights then tell the crew.  On the ground the handle is always DOWN
//              (the PSEU retract logic needs every leg airborne).  Failures GEAR_EXT / GEAR_RET block the normal extend / retract path.
//   emergency  LDG EMG handle (L:DO328_LDG_EMG, pulled into the detent): bypass valve = normal circuit off (lever UP does nothing);
//              extension valve = restricted system B pressure to the uplock emergency pistons and the MLG down-lock assist actuators
//              (T-LG p46).  Here: with B >= 1000 psi the uplocks release after 12 s (INFERRED split of the documented ~25 s to three
//              greens, F-LG p22), then the sim handle goes DOWN and the EX1 valve LdgAltExt opens (system B feeds the gear actuator,
//              sys/hyd_model.py v2).  No B pressure = no extension (QRH p168).  Stowing the handle restores the normal circuit.
//              v0.53 review: the valve has no circuit (#RestPosition:-1 = holds), so its position is read back (HYDRAULIC VALVE POS)
//              and the command repeated every 2 s, alternating K:HYDRAULIC_VALVE_OPEN / CLOSE and a HYDRAULIC VALVE TARGET POS write
//              (msfs_gear.md T10 - which one the sim honours is UNCONFIRMED).
//   external   a sim handle change this logic did not command (a WASM / SimConnect tool, which bypasses the JS key intercepts) is taken
//              as a lever request, not undone (v0.53 review).
//   lights     DOWN (green) = leg down-locked; UNLK (red) = lever DN and the leg not down-locked, or lever UP and not up-locked (F-LG p4).
//              PSEU powered from the ESS BUS or DC BUS 2 (QRH bus list).  LAMP TEST lights all six.
//   warning    flashing red light in the lever + HI-LO tone: gear not down-locked AND both thrust levers below 40 deg TLA AND radio
//              altitude < 400 ft in the air (T-LG p6, T-EC p7); TEST button (3 s).  Flash 1 Hz (ESTIMATED).
import { CB } from '../shared/Cb';
import { HVALVE } from '../shared/HydTopology';
import { ELEC, ENG, FAIL, GEARX, LEVER, tlaPct } from '../shared/LVars';
import { dc, num, setL } from '../shared/SimUtil';

export const GEAR = {
  DN: 'L:DO328_GEAR_DN_', UNLK: 'L:DO328_GEAR_UNLK_', WARN: 'L:DO328_GEAR_WARN', WARN_ACT: 'L:DO328_GEAR_WARN_ACT', TEST: 'L:DO328_GEAR_TEST', DNLCKREL: 'L:DO328_GEAR_DNLCKREL',
} as const;
// leg: [letter, sim position simvar, contact point index]
const LEGS: [string, string, number][] = [['L', 'GEAR LEFT POSITION', 1], ['N', 'GEAR CENTER POSITION', 0], ['R', 'GEAR RIGHT POSITION', 2]];
export const GEARV = { P_NORM: 1000, P_EMG: 1000, EMG_RELEASE_S: 12 } as const;

export interface HydPressures { pA: number; pB: number }

export class GearLogic {
  private testT = -1;
  private relT = -1;
  private last: Record<string, number> = {};
  public lever = -1;                                     // 1 DN, 0 UP (-1 = not read yet)
  private keyReq = 0;                                    // pending hardware request: 1 toggle, 2 UP, 3 DN
  private lastCmd = 0;
  private emgS = -1;                                     // emergency extension: seconds of B pressure on the uplocks (-1 = handle stowed)
  private valveWant: boolean | null = null; private valveT = 0; private valveTry = 0;
  private seenHandle: boolean | null = null;             // sim handle last tick / the position last commanded (null = acknowledged)
  private cmdHandle: boolean | null = null;
  private lastNow = 0;
  public retracting = false;                             // UP solenoid energised and the gear in transit (BrakeLogic: wheel de-spin)
  public allDown = true;

  constructor(private readonly hyd: HydPressures = { pA: 3000, pB: 3000 },
              private readonly trigger: (key: string, v0: number) => void = (k, v) => { SimVar.SetSimVarValue('K:' + k, 'number', v); }) {}

  private set(name: string, v: number): void {
    if (this.last[name] !== v) { this.last[name] = v; setL(name, v); }
  }

  /** v0.53: hardware gear keys, intercepted (not passed to the sim) - the lever logic decides */
  public onGearKey(key: string, v: number): void {
    if (key === 'GEAR_TOGGLE') { this.keyReq = 1; } else if (key === 'GEAR_UP') { this.keyReq = 2; }
    else if (key === 'GEAR_DOWN') { this.keyReq = 3; } else if (key === 'GEAR_SET') { this.keyReq = v > 0.5 ? 3 : 2; }
  }

  public update(): void {
    const now = Date.now();
    const dt = this.lastNow ? Math.min(1, (now - this.lastNow) / 1000) : 0.1; this.lastNow = now;
    const ess = dc('ESS_BUS'), pwr = ess || dc('DC_BUS_2');
    const lampTest = num(ELEC.LAMP_TEST) > 0.5;
    const handle = num('GEAR HANDLE POSITION', 'bool') > 0.5;
    // ---------------------------------------------------------------- legs
    const pos = LEGS.map(([, sv]) => num(sv, 'percent over 100'));
    const down = pos.map(p => p > 0.99), up = pos.map(p => p < 0.01);
    const wow = LEGS.map(([, , i]) => num(`CONTACT POINT IS ON GROUND:${i}`, 'bool') > 0.5);
    const anyWow = wow.some(w => w) || num('SIM ON GROUND', 'bool') > 0.5;
    if (this.lever < 0) { this.lever = handle || anyWow ? 1 : 0; }      // on the ground always DOWN (a binding may load the handle up)
    // a handle change nobody here commanded = a request from outside the intercepts (WASM / SimConnect hardware tools)
    if (this.seenHandle !== null && handle !== this.seenHandle && handle !== this.cmdHandle && !this.keyReq) { this.keyReq = handle ? 3 : 2; }
    if (handle === this.cmdHandle) { this.cmdHandle = null; }
    this.seenHandle = handle;
    const allUp = up.every(u => u), allDown = down.every(d => d);
    this.allDown = allDown;
    // ---------------------------------------------------------------- momentary model clicks
    if (num(GEAR.TEST) > 0.5) { if (this.testT < 0) { this.testT = now; } else if (now - this.testT > 3000) { setL(GEAR.TEST, 0); this.testT = -1; } }
    else { this.testT = -1; }
    const rel = num(GEAR.DNLCKREL) > 0.5;
    if (rel) { if (this.relT < 0) { this.relT = now; } else if (now - this.relT > 2500) { setL(GEAR.DNLCKREL, 0); this.relT = -1; } }
    else { this.relT = -1; }
    // ---------------------------------------------------------------- lever (requests from the model / EFB / hardware keys)
    const locked = this.lever === 1 && !(ess && CB.ok('C11') && !anyWow);      // lock solenoid released only with every leg unloaded
    let req = Math.round(num(GEARX.REQ));
    if (req) { setL(GEARX.REQ, 0); }
    if (!req && this.keyReq) { req = this.keyReq; }
    this.keyReq = 0;
    if (req) {
      const wantUp = req === 2 || (req === 1 && this.lever === 1);
      if (wantUp) { if (!locked || rel) { this.lever = 0; } }
      else { this.lever = 1; }
    }
    // ---------------------------------------------------------------- PSEU selector valve and the sim handle
    const emg = num(GEARX.EMG) > 0.5;
    const failExt = num(FAIL.GEAR_EXT) > 0.5, failRet = num(FAIL.GEAR_RET) > 0.5;
    const upSol = !emg && this.lever === 0 && ess && CB.ok('C11') && !anyWow && !allUp;
    const dnSol = !emg && this.lever === 1 && ess && CB.ok('C12') && !allDown;
    const aOk = this.hyd.pA >= GEARV.P_NORM;
    let target = handle;                                 // hold by default
    if (emg) {
      if (this.emgS < 0) { this.emgS = 0; }
      if (this.hyd.pB >= GEARV.P_EMG && this.emgS < GEARV.EMG_RELEASE_S) { this.emgS += dt; }   // restricted B flow on the uplocks
      if (this.emgS >= GEARV.EMG_RELEASE_S || handle) { target = true; }                          // free fall + B assist
    } else {
      this.emgS = -1;
      if (anyWow) { target = true; }
      else if (upSol && aOk && !failRet) { target = false; }
      else if (dnSol && aOk && !failExt) { target = true; }
    }
    if (target !== handle && now - this.lastCmd > 500) { this.lastCmd = now; this.cmdHandle = target; this.trigger(target ? 'GEAR_DOWN' : 'GEAR_UP', 0); }
    this.retracting = upSol && !handle && !allUp;
    // EX1 emergency valve: system B to the gear actuator while the uplocks are released.  Read back; until the valve is where it
    // should be, repeat every 2 s alternating the key event and the settable target position (v0.53 review, T10)
    const vOpen = emg && this.emgS >= GEARV.EMG_RELEASE_S;
    const vPos = num(`HYDRAULIC VALVE POS:${HVALVE.LdgAltExt}`, 'percent over 100') || 0;
    const vOk = vOpen ? vPos > 0.9 : vPos < 0.1;
    if (vOpen !== this.valveWant) { this.valveWant = vOpen; this.valveTry = 0; this.valveT = -1e9; }
    if (!vOk && now - this.valveT >= 2000) {
      this.valveT = now;
      try {
        if (this.valveTry++ % 2 === 0) { SimVar.SetSimVarValue(vOpen ? 'K:HYDRAULIC_VALVE_OPEN' : 'K:HYDRAULIC_VALVE_CLOSE', 'number', HVALVE.LdgAltExt); }
        else { SimVar.SetSimVarValue(`HYDRAULIC VALVE TARGET POS:${HVALVE.LdgAltExt}`, 'percent over 100', vOpen ? 1 : 0); }
      } catch (e) { /* bench */ }
    }
    // ---------------------------------------------------------------- lights (F-LG p4) and warning
    for (let k = 0; k < 3; k++) {
      const s = LEGS[k][0];
      this.set(GEAR.DN + s, pwr && (down[k] || lampTest) ? 1 : 0);
      const unlk = (this.lever === 1 && !down[k]) || (this.lever === 0 && !up[k]);
      this.set(GEAR.UNLK + s, pwr && (unlk || lampTest) ? 1 : 0);
    }
    const air = !anyWow;
    const idle = num(ENG.TLA_1) < tlaPct(40) && num(ENG.TLA_2) < tlaPct(40);    // v0.26b: gear warning cam switches 40 deg TLA (TMJ 76)
    const low = num('RADIO HEIGHT', 'feet') < 400;
    const warn = pwr && ((air && !allDown && idle && low) || this.testT >= 0 || lampTest);
    const flash = Math.floor(now / 500) % 2 === 0;
    this.set(GEAR.WARN, warn && (flash || lampTest) ? 1 : 0);
    // aural pass: the alternating hi / lo tone (AuralLogic) runs while the warning condition holds (or TEST is held) - not on lamp test
    this.set(GEAR.WARN_ACT, pwr && ((air && !allDown && idle && low) || this.testT >= 0) ? 1 : 0);
    // ---------------------------------------------------------------- state
    this.set(LEVER.GEAR, this.lever);
    this.set(GEARX.SEL, emg ? (this.emgS >= GEARV.EMG_RELEASE_S || this.hyd.pB >= GEARV.P_EMG ? 3 : 0) : upSol ? 1 : dnSol ? 2 : 0);
    this.set(GEARX.LOCKED, locked ? 1 : 0);
    this.set(GEARX.EMG_T, this.emgS < 0 ? -1 : Math.round(this.emgS));
  }
}
