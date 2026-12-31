/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET oxygen (v0.50 air systems pass 2): two 77 cu ft bottles on a common manifold shared by crew and passengers, crew LP line,
// passenger solenoids / altitude switch / drop-out, consumption, quantity indication with sensor faults, persistence.
// Spec sys/ref/ecs_oxygen.md (F-OX / T-OX / QRH pages there); the INFERRED choices follow its §6.3.
//   quantity    one gas mass (% of full, 100 % = 1850 psig at 21 C) for both bottles; the DAU readouts are temperature-corrected so they
//               show the mass with small sensor offsets (QTY 1 / QTY 2); bottle pressure follows the bottle temperature (lags OAT, 1.5 h).
//               Saved in the sim's data store between flights; the EFB Ground app services it back to 100 % on the ground.
//   crew        reducer 70 psi while the bottle valve is open (falls off near empty); < 33 psi = CREW PRSS LOW + RWP OXYGEN.  Pilots use
//               oxygen when on the masks: EFB OXY CREW (1 NORM, 2 100 %), or automatically at 100 % above 10,000 ft cabin (QRH CAB ALT
//               step 1).  Burn = QRH Table 2 per pilot.
//   passengers  PAX-SUPPLY out (dark) = AUTO, in = OFF; altitude switch 7MO closes > 13,800 ft cabin (+-700, drawn once per session),
//               opens < 10,000 ft; DROP-OUT MAN bypasses it.  Solenoids (BUS 1 + CB E5) -> masks drop (latched until serviced, or on the
//               ground with the supply OFF) and PAX ON (follows the solenoids - NO SMOKING signs on).  Burn while flowing = QRH Table 1
//               slope (crew included).  PAX PRSS LOW: activated 3 s, manifold < 1.5 psi, aircraft above 14,000 ft (MADC).
//   failures    OXY_VALVE bottle valve closed, OXY_LEAK line leak (1.5 %/min), OXY_SENS_1/2 sensor fail, OXY_ALT_SW altitude switch fail.
import { CB } from '../shared/Cb';
import { CREW_LOW, CREW_LP, MASK_RESET, MASK_TRIP, OXY_BOTTLES, OXY_FULL_PSI, OXY_REF_K, PAX_BURN, PAX_LOW, PAX_REG, clamp, crewBurn, interp } from '../shared/AirModel';
import { FAIL, OXY } from '../shared/LVars';
import { storeGet, storeSet } from '../shared/MapBus';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;
const STORE = 'DO328_OXY_MASS';

export interface OxyIn {
  now: number; dt: number; ground: boolean; cab: number; alt: number; oat: number;
  dc1: boolean; supplyOff: boolean; dropMan: boolean; le: number;   // le: selected LAND ELEV or NaN
}

export class OxyLogic {
  public mass = 100; public psi = OXY_FULL_PSI; public crewPsi = 0; public paxPsi = 0;
  public altSw = false; public solenoid = false; public dropped = false; public crewLow = false; public paxLow = false;
  public qty: [number, number] = [100, 100]; public qtyFail: [boolean, boolean] = [false, false]; public dropOutAuto = false;
  public crewOn = 0; public powered = false;
  private tK = NaN; private trip = MASK_TRIP + (Math.random() * 2 - 1) * 700; private solT = 0; private saveT = 0; private saved = NaN;
  private loaded = false;

  public update(i: OxyIn): void {
    if (!this.loaded) {
      const s = parseFloat(storeGet(STORE)); if (isFinite(s)) { this.mass = clamp(s, 0, 100); }
      this.saved = this.mass; this.loaded = true;
    }
    // ---------------------------------------------------------------- servicing (EFB): refill + restow the masks, on the ground
    if (num(OXY.SERVICE) > 0.5) {
      if (i.ground) { this.mass = 100; this.dropped = false; }
      SimVar.SetSimVarValue(OXY.SERVICE, 'number', 0);
    }
    // ---------------------------------------------------------------- bottle, crew line
    if (isNaN(this.tK)) { this.tK = i.oat + 273.15; this.crewPsi = failed('OXY_VALVE') ? 0 : CREW_LP; }
    this.tK += (i.oat + 273.15 - this.tK) * Math.min(1, i.dt / 5400);
    this.psi = this.mass / 100 * OXY_FULL_PSI * this.tK / OXY_REF_K;
    const valve = !failed('OXY_VALVE') && this.mass > 0;
    const lpTgt = valve ? clamp(this.psi - 20, 0, CREW_LP) : 0;
    this.crewPsi += (lpTgt - this.crewPsi) * Math.min(1, i.dt / (valve ? 1 : 2.5));   // closed valve: line vents (T-OX 35-8)
    this.crewLow = this.crewPsi < CREW_LOW;
    // ---------------------------------------------------------------- passenger system (T-OX 35-20 / 35-21)
    this.powered = i.dc1 && CB.ok('E5');
    if (!failed('OXY_ALT_SW')) { if (i.cab > this.trip) { this.altSw = true; } else if (i.cab < MASK_RESET) { this.altSw = false; } }
    else { this.altSw = false; }
    this.solenoid = this.powered && !i.supplyOff && (i.dropMan || this.altSw);
    this.paxPsi = this.solenoid && valve ? Math.min(this.crewPsi, interp(PAX_REG, i.cab)) : Math.max(0, this.paxPsi - i.dt * 5);
    if (this.solenoid && this.paxPsi > 1) { this.dropped = true; }
    if (i.ground && !this.solenoid && i.supplyOff) { this.dropped = false; }
    this.solT = this.solenoid ? this.solT + i.dt : 0;
    this.paxLow = this.solT > 3 && this.paxPsi < PAX_LOW && i.alt >= 14000;
    // ---------------------------------------------------------------- consumption (% of total = % of one bottle / OXY_BOTTLES)
    const crewMode = Math.round(num(OXY.CREW_ON));
    this.crewOn = crewMode > 0 ? crewMode : (i.cab > 10000 ? 2 : 0);
    let burnH = 0;                                                     // % of one bottle per hour
    if (this.solenoid && this.dropped && this.paxPsi > 1) { burnH = interp(PAX_BURN, i.cab) * 60; }   // Table 1 slope: crew + pax
    else if (this.crewOn > 0 && this.crewPsi > 5) { burnH = 2 * crewBurn(i.cab, this.crewOn === 2); }
    if (failed('OXY_LEAK') && this.crewPsi > 5) { burnH += 1.5 * 60 * OXY_BOTTLES; }   // line leak 1.5 %/min of the total
    this.mass = Math.max(0, this.mass - burnH / OXY_BOTTLES * i.dt / 3600);
    // ---------------------------------------------------------------- indication (DAU 1 / DAU 2, temperature-corrected)
    this.qtyFail = [failed('OXY_SENS_1'), failed('OXY_SENS_2')];
    this.qty = [Math.round(this.mass + 0.3), Math.round(Math.max(0, this.mass - 0.7))];
    this.dropOutAuto = !isNaN(i.le) && i.le > 13000 && i.alt < 15000 && i.cab > 9000;
    // ---------------------------------------------------------------- persistence (every 20 s when changed)
    if (i.now - this.saveT > 20000 && Math.abs(this.mass - this.saved) > 0.05) { storeSet(STORE, this.mass.toFixed(2)); this.saved = this.mass; this.saveT = i.now; }
  }
  /** OXY QTY LOW: either valid readout < 80 % (F-OX p24) */
  public qtyLow(): boolean { return (!this.qtyFail[0] && this.qty[0] < 80) || (!this.qtyFail[1] && this.qty[1] < 80); }
}
