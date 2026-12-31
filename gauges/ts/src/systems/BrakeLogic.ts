/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET wheel brakes (v0.53 gear / hydraulics pass, 2026-10-11).  Spec sys/ref/gear_spec.md section 4 (TMJ Landing Gear = T-LG
// p51-74, FCOM 12-32 = F-LG, FCOM 12-29 = F-HYD, QRH), sim side sys/ref/msfs_gear.md section 3.
//   pedals     the pilot's brake inputs (AXIS_LEFT / RIGHT_BRAKE_SET, BRAKES, BRAKES_LEFT / RIGHT) are intercepted and re-sent scaled by
//              k = the supply pressure of the brake system the change-over valve selects (normal = B, alternate = A; HydLogic):
//              full at 1500 psi, none below 300 psi (INFERRED - the BMU meters pressure in proportion to the pedal).  The axis curve is
//              the sim's non-linear one (-16383 = 0 %, 0 = 27 %, +16383 = 100 %, SDK), so the scaling is done in brake-fraction space.
//              Keyboard brake keys pass while k > 0.5.  With k = 1 the pilot's value goes through untouched.
//   touchdown  anti-skid touchdown protection: with the selected anti-skid working the brakes are dumped while the main gear is in the
//              air and until the wheels spin up (35 kt) or 3 s after main-gear WOW (T-LG p69 / F-LG p24).  De-spin: while the gear
//              retracts about 20 % brake on all four wheels (T-LG p66).
//   E/P brake  emergency / park brake lever (pedestal, L:DO328_PBRK_LEVER): forward = OFF, pulled aft = braking in proportion up to the
//              MAX stop, then lifted into the PARK detent (F-LG p7, p25).  It works from its own accumulator only, no anti-skid, no
//              differential (T-LG p73-74).  The accumulator is modelled here: piston type, nitrogen precharge 1000 psi / 400 ml gas
//              (ESTIMATED), charged from system B through a check valve to ~3000 psi (T-LG p73), ACCU PRSS LOW below 1958 psi (T-HYD
//              p43); one full application ~11 ml -> about 6 applications from full to LOW (F-HYD p26).  Kept across flights.  PARK sets the
//              sim's parking brake while the accumulator holds > 800 psi; E/P-BRK ON = brake pressure switch made (> 1000 psi).
//              v0.53 review: a sim park-brake change this logic did not command (a WASM / SimConnect tool bypasses the intercepts) moves
//              the lever (set = PARK, released = OFF) instead of being undone.
//   anti-skid  two ASCUs, the selected brake system's one works (QRH p214): NORM on DC BUS 1 (CB C3) or ESS (C9); ALT on DC BUS 2 or ESS
//              (C10).  2 s FAIL at power-up (T-LG p66).  The sim's own anti-skid flag follows the selected unit.  Failures: DEGR / FAIL.
//   temperature  brake temperature (BTMS, HYDR page): 0.35 C per metre rolled at full brake (a maximum-energy stop from 125 kt ~ +375 C,
//              ESTIMATED - moved here from SensorLogic), cooling to ambient faster with speed and with the gear down in the air (QRH
//              BRK TEMP HIGH: gear down to cool); maxima for SYS MAINT, BRK MAINT latch > 415 C (F-LG p9).
import { CB } from '../shared/Cb';
import { BRK, FAIL, HYD } from '../shared/LVars';
import { dc, num, setL } from '../shared/SimUtil';

const sget = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
const sset = (k: string, v: string): void => { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } };

export const BRKV = {
  P_FULL: 1500, P_NONE: 300,            // pedal effectiveness vs supply pressure (INFERRED)
  EP_P0: 1000, EP_V0: 400,              // E/P accumulator precharge psi / gas volume ml (ESTIMATED)
  EP_FULL: 3000, EP_LOW: 1958,          // psi (T-LG p73, T-HYD p43)
  EP_APP: 11,                           // ml per full application (fits >= 6 applications full -> LOW)
  EP_PARK: 800, EP_SW: 1000,            // psi: the park brake holds / pressure switch (INFERRED)
  STORE: 'DO328_EP_ACCU',
} as const;
/** sim brake axis value (-16383..16383, non-linear) <-> brake fraction 0..1 (SDK: -16383 0 %, -8191 8 %, 0 27 %, 8191 53 %, 16383 100 %) */
const AX = [-16383, -8191, 0, 8191, 16383], FR = [0, 0.08, 0.27, 0.53, 1.0];
const interp = (x: number, xs: readonly number[], ys: readonly number[]): number => {
  if (x <= xs[0]) { return ys[0]; }
  for (let i = 1; i < xs.length; i++) { if (x <= xs[i]) { return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]); } }
  return ys[ys.length - 1];
};
export const axisToFrac = (v: number): number => interp(v, AX, FR);
export const fracToAxis = (f: number): number => Math.round(interp(Math.max(0, Math.min(1, f)), FR, AX));
const epPsi = (vf: number): number => (vf <= 0.5 ? 0 : BRKV.EP_P0 * BRKV.EP_V0 / Math.max(1, BRKV.EP_V0 - vf));
const epVol = (p: number): number => (p <= BRKV.EP_P0 ? 0 : BRKV.EP_V0 * (1 - BRKV.EP_P0 / p));
const BRKN = ['LOB', 'LIB', 'RIB', 'ROB'] as const;                  // HYDR page names
const BRK_MAX = ['LOUT', 'LINB', 'RINB', 'ROUT'] as const;           // SYS MAINT names (same order)
const BRK_OFS = [0.98, 1.04, 1.04, 0.98];                             // inboard brakes run a little hotter (ESTIMATED)

export interface BrakeHyd { pA: number; pB: number; cov: number }
export interface BrakeGear { retracting: boolean }

export class BrakeLogic {
  public k = 1;                                          // pedal effectiveness now
  private pedal = [0, 0];                                // pilot's brake fractions (last axis values)
  private axisSeen = [false, false];
  private sent = [-1, -1];                               // last brake fraction sent per side
  private lever = -1;                                    // E/P lever 0..1, 2 = PARK (-1 = not read yet)
  private vf = epVol(BRKV.EP_FULL);                      // E/P accumulator fluid ml
  private applied = 0;                                   // E/P fraction applied (consumption on increase)
  private stored = 0; private storeT = 0;
  private wowT = -1; private lastNow = 0;
  private pwrT = [-1, -1];                               // ASCU power-up time
  private simPrkT = 0; private askT = 0;
  private brkT = [0, 0, 0, 0]; private brkMax = [0, 0, 0, 0]; private init = false;
  private keyPark = -1;                                  // pending hardware park brake request: 0 OFF, 1 toggle, 2 PARK
  private emerg = 0; private desp = 0;
  private seenPark: boolean | null = null; private cmdPark: boolean | null = null;   // sim park brake last tick / last commanded

  constructor(private readonly hyd: BrakeHyd = { pA: 3000, pB: 3000, cov: 0 }, private readonly gear: BrakeGear = { retracting: false },
              private readonly trigger: (key: string, v0: number) => void = (k, v) => { SimVar.SetSimVarValue('K:' + k, 'number', v); }) {
    const s = parseFloat(sget(BRKV.STORE));
    if (isFinite(s) && s >= 0) { this.vf = Math.min(epVol(BRKV.EP_FULL), s); }
    this.stored = this.vf;
  }

  // ---------------------------------------------------------------------------------------------- intercepted key events
  /** brake axes / keys: called from the key intercept (synchronous - the scaled value goes out at once) */
  public onBrakeKey(key: string, v: number): void {
    if (key === 'BRAKES' || key === 'BRAKES_LEFT' || key === 'BRAKES_RIGHT') {
      if (this.k > 0.5) { this.trigger(key, 0); }
      return;
    }
    const side = key.indexOf('LEFT') >= 0 ? 0 : 1;
    this.pedal[side] = axisToFrac(v); this.axisSeen[side] = true;
    if (this.k >= 0.999 && this.emerg <= 0 && this.desp <= 0) { this.sent[side] = this.pedal[side]; this.trigger(side ? 'AXIS_RIGHT_BRAKE_SET' : 'AXIS_LEFT_BRAKE_SET', v); return; }
    this.push(side, true);
  }
  /** PARKING_BRAKES (toggle) / PARKING_BRAKE_SET (0 / 1), intercepted */
  public onParkKey(key: string, v: number): void { this.keyPark = key === 'PARKING_BRAKE_SET' ? (v > 0.5 ? 2 : 0) : 1; }

  private out(side: number): number { return Math.max(this.pedal[side] * this.k, this.emerg, this.desp); }
  private push(side: number, force = false): void {
    const f = this.out(side);
    if (!force && Math.abs(f - this.sent[side]) < 0.01) { return; }
    if (!force && !this.axisSeen[side] && f <= 0 && this.sent[side] <= 0) { return; }   // keyboard pilots: leave the sim's own brake alone
    this.sent[side] = f;
    this.trigger(side ? 'AXIS_RIGHT_BRAKE_SET' : 'AXIS_LEFT_BRAKE_SET', fracToAxis(f));
  }

  // ---------------------------------------------------------------------------------------------- 10 Hz
  public update(now: number): void {
    const dt = this.lastNow ? Math.min(1, (now - this.lastNow) / 1000) : 0.1; this.lastNow = now;
    const ess = dc('ESS_BUS');
    const mainWow = num('CONTACT POINT IS ON GROUND:1', 'bool') > 0.5 || num('CONTACT POINT IS ON GROUND:2', 'bool') > 0.5 ||
      num('SIM ON GROUND', 'bool') > 0.5;
    const gs = Math.abs(num('GROUND VELOCITY', 'knots'));
    // ---------------------------------------------------------------- anti-skid control units
    const pw = [(dc('DC_BUS_1') && CB.ok('C3')) || (ess && CB.ok('C9')), dc('DC_BUS_2') || (ess && CB.ok('C10'))];
    const st = [0, 0];
    for (let u = 0; u < 2; u++) {
      if (!pw[u]) { this.pwrT[u] = -1; st[u] = 2; continue; }
      if (this.pwrT[u] < 0) { this.pwrT[u] = now; }
      const f = Math.round(num(u ? FAIL.ASKID_ALT : FAIL.ASKID_NORM));
      st[u] = now - this.pwrT[u] < 2000 ? 3 : Math.max(0, Math.min(2, f));    // 3 = power-up test (page FAIL for 2 s)
    }
    const sel = this.hyd.cov === 1 ? 1 : 0;
    const askid = st[sel] === 0 || st[sel] === 1;                              // DEGR still protects the other wheels
    const simAsk = num('ANTISKID BRAKES ACTIVE', 'bool') > 0.5;
    if (simAsk !== askid && now - this.askT > 1000) { this.askT = now; this.trigger('ANTISKID_BRAKES_TOGGLE', 0); }
    // ---------------------------------------------------------------- pedal effectiveness
    if (mainWow) { if (this.wowT < 0) { this.wowT = now; } } else { this.wowT = -1; }
    const P = sel ? this.hyd.pA : this.hyd.pB;
    let k = Math.max(0, Math.min(1, (P - BRKV.P_NONE) / (BRKV.P_FULL - BRKV.P_NONE)));
    const tdProt = askid && !this.gear.retracting && (!mainWow || (gs < 35 && now - this.wowT < 3000 && this.wowWasAir));
    if (tdProt) { k = 0; }
    if (mainWow && now - this.wowT > 3000) { this.wowWasAir = false; }
    if (!mainWow) { this.wowWasAir = true; }
    this.k = k;
    // ---------------------------------------------------------------- E/P brake lever and accumulator
    const simPark0 = num('BRAKE PARKING POSITION', 'bool') > 0.5;
    if (this.lever < 0) { this.lever = simPark0 ? 2 : 0; }
    if (this.seenPark !== null && simPark0 !== this.seenPark && simPark0 !== this.cmdPark && this.keyPark < 0) { this.keyPark = simPark0 ? 2 : 0; }
    if (simPark0 === this.cmdPark) { this.cmdPark = null; }
    this.seenPark = simPark0;
    const req = Math.round(num(BRK.PBRK_REQ));
    if (req) { setL(BRK.PBRK_REQ, 0); }
    if (req === 1 || this.keyPark === 1) { this.lever = this.lever === 2 ? 0 : 2; }
    else if (this.keyPark === 2) { this.lever = 2; } else if (this.keyPark === 0) { this.lever = 0; }
    else if (req === 2) { this.lever = this.lever === 2 ? 2 : Math.min(1, Math.round((this.lever + 0.1) * 10) / 10); }
    else if (req === 3) { this.lever = this.lever === 2 ? 1 : Math.max(0, Math.round((this.lever - 0.1) * 10) / 10); }
    else if (req === 4) { this.lever = 0; }
    this.keyPark = -1;
    const frac = this.lever === 2 ? 1 : this.lever;
    if (frac > this.applied) { this.vf = Math.max(0, this.vf - BRKV.EP_APP * (frac - this.applied)); }
    this.applied = frac;
    if (num(FAIL.EP_ACCU) > 0.5) { this.vf = Math.max(0, this.vf - 2 * dt); }              // charge leaking away (ESTIMATED 2 ml/s)
    const pAcc = epPsi(this.vf);
    if (this.hyd.pB > pAcc + 20) {                                                       // check valve: B recharges it
      const rate = num('HYDRAULIC PUMP ACTIVE:2', 'bool') > 0.5 ? 60 : 10;               // ml/s, AC pump B / DC pump (ESTIMATED)
      this.vf = Math.min(epVol(Math.min(BRKV.EP_FULL + 2, this.hyd.pB)), this.vf + rate * dt);
    }
    const pAcc2 = epPsi(this.vf);
    const kEp = Math.max(0, Math.min(1, (pAcc2 - BRKV.P_NONE) / (BRKV.P_FULL - BRKV.P_NONE)));
    this.emerg = this.lever > 0 && this.lever <= 1 ? this.lever * kEp : 0;
    this.desp = this.gear.retracting ? 0.2 : 0;
    const park = this.lever === 2 && pAcc2 > BRKV.EP_PARK;
    const simPark = num('BRAKE PARKING POSITION', 'bool') > 0.5;
    if (simPark !== park && now - this.simPrkT > 1000) { this.simPrkT = now; this.cmdPark = park; this.trigger('PARKING_BRAKE_SET', park ? 1 : 0); }
    if (Math.abs(this.vf - this.stored) > 2 && now - this.storeT > 10000) { this.stored = this.vf; this.storeT = now; sset(BRKV.STORE, this.vf.toFixed(1)); }
    for (const s of [0, 1]) { this.push(s); }
    // ---------------------------------------------------------------- brake temperatures
    this.temps(dt, mainWow, gs);
    // ---------------------------------------------------------------- state
    setL(BRK.PBRK, this.lever);
    setL(HYD.P_BRK, Math.round(pAcc2));
    setL(BRK.EP_ON, (frac * pAcc2 > BRKV.EP_SW) ? 1 : 0);
    setL(BRK.ASKID_NORM, st[0]); setL(BRK.ASKID_ALT, st[1]); setL(BRK.ASKID_ACT, askid ? 1 : 0);
    setL(BRK.K, Math.round(k * 100) / 100);
  }
  private wowWasAir = false;

  private temps(dt: number, wow: boolean, gs: number): void {
    const oat = num('AMBIENT TEMPERATURE', 'celsius');
    if (!this.init) {
      this.init = true; this.brkT = [oat, oat, oat, oat];
      this.brkMax = BRK_MAX.map(k => { const v = num(`L:DO328_BRK_MAX_${k}`); return v > 0 ? v : Math.max(oat, 0); });
    }
    const v = wow ? gs * 0.5144 : 0;                                   // m/s rolling
    const bl = num('BRAKE LEFT POSITION', 'position'), br = num('BRAKE RIGHT POSITION', 'position');   // 0..1, as applied
    const park = num('BRAKE PARKING POSITION', 'bool') > 0.5 ? 1 : 0;
    const b = [Math.max(bl, park), Math.max(bl, park), Math.max(br, park), Math.max(br, park)];
    const gearDn = num('GEAR TOTAL PCT EXTENDED', 'percent over 100') > 0.9;
    const k0 = 1 / 1500, kv = wow ? k0 * (1 + 4 * Math.min(1, v / 51.4)) : (gearDn ? k0 * 6 : k0 * 0.6);   // ESTIMATED
    let maint = num(BRK.MAINT) > 0.5;
    const fail = num(FAIL.BRK_TEMP) > 0.5;
    for (let i = 0; i < 4; i++) {
      this.brkT[i] += 0.35 * BRK_OFS[i] * b[i] * v * dt - (this.brkT[i] - oat) * Math.min(1, dt * kv);
      setL(`L:DO328_BRK_T_${BRKN[i]}`, Math.round(this.brkT[i]));
      if (this.brkT[i] > this.brkMax[i]) { this.brkMax[i] = this.brkT[i]; }
      setL(`L:DO328_BRK_MAX_${BRK_MAX[i]}`, Math.round(this.brkMax[i]));
      if (this.brkT[i] > 415) { maint = true; }
    }
    setL(BRK.MAINT, maint ? 1 : 0);
    setL(BRK.T_FAIL, fail ? 15 : 0);
  }
}
