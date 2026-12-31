/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET ECS (v0.50 air systems pass 2): two packs with their flow-control / shut-off valves, FLOW MODE, pack overheat latch, ground
// cooling (HX) fans, per-zone temperature control (AUTO / MAN, TCV, duct limiter), zone mixing, recirculation and equipment fans, LP
// ground air.  Spec sys/ref/ecs_airpath.md §2-4 (T-AC / F-AC pages there).  Flows, the pack thermal shapes and the cabin heat balance
// are INFERRED (§8 G1-G3: no flow or temperature figures exist in the documents).
//   FCSOV       solenoid energized = open: PACK pb in + power (LH BUS 1 + CB E2, RH BUS 2) and not de-energized by the pack OVHT relay
//               or that side's bleed lockout (T-AC p23-25).  The bleed lockout also latches the pack: it reopens only after the BLEED
//               pb has reset the lockout and the PACK pb has been cycled (T-PN p17-18, P1 / P2).  Flow needs >= 12 psig in the duct.
//   FLOW MODE   pb in = ECONOMY (solenoid energized: BUS 1 + CB E3, auto changeover to BUS 2), out or unpowered = HIGH.  ECONOMY = 75 %
//               of the HIGH flow (INFERRED).  HIGH puts the recirculation fans to low speed (relay 26HB, T-AC p22, p40).
//   pack OVHT   compressor discharge > 220 C latches relay 3HB (FCSOV closed); reopen only with the PACK pb out -> in at <= 205 C
//               (T-AC p25, p47).  CDT model: hot side duct air through the primary HX; on the ground the ram air comes only from the HX
//               fan - with the fan failed a pack overheats in a few minutes (that is why HX FAN FAIL calls for PACK OFF).  INFERRED.
//   HX fans     run with the PACK pb in below 120 KCAS (MADC switch); NON ESS 1 / 2; FAIL only while commanded (T-AC p26).
//   zones       the RH pack feeds the cockpit (its TCV = cockpit temperature), the LH pack the cabin; RH excess supplements the cabin
//               (F-AC p16).  No trim air.  AUTO: the controller sets a duct reference (1.5 .. 62.5 C) from the zone error and drives
//               the TCV torque motor (0 .. 100 mA); MAN: the TEMP SEL drives the torque motor directly; the pneumatic duct limiter
//               keeps the supply <= 80 C in both modes (T-AC p44-46).  Controllers: cabin BUS 1 + CB E4, cockpit BUS 2 (QRH X4).
//               TEMP SEL AUTO scale 18 .. 30 C (INFERRED, §8 G3); attendant TEMP ADJUST +-5 C on the cabin, AUTO only.
//   fans        RECIRC: fwd NON ESS 2, aft NON ESS 1, two-speed; EFIS NON ESS 1; AVIONIC NON ESS 2; FAIL after 5 s (start blanking).
//   LP air      GND AIR connector door open on the ground = conditioned-air cart connected: 18 C into the main plenum (INFERRED).
import { CB } from '../shared/Cb';
import { FAIL } from '../shared/LVars';
import { HX_FAN_KCAS, PACK_OVHT, PACK_RESET, SUPPLY_MAX, SUPPLY_MIN, TEMP_LIMIT, clamp } from '../shared/AirModel';
import { Side } from './BleedLogic';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;

export interface EcsIn {
  now: number; dt: number; ground: boolean; oat: number; tat: number; kcas: number;
  dc1: boolean; dc2: boolean; ne1: boolean; ne2: boolean;
  side: { L: Side; R: Side }; lock: { L: boolean; R: boolean };   // duct conditions / bleed OVHT-OVPRSS lockout per side
  pb: { packL: boolean; packR: boolean; econ: boolean; cabMan: boolean; ckpMan: boolean; recirc: boolean; efis: boolean; avionic: boolean };
  selCab: number; selCkp: number; faAdj: number;                 // TEMP SEL 0..100, attendant adjust -1..1
  lpCart: boolean;
}

class Pack {
  public open = false; public flow = 0; public cdt = 15; public ovht = false; public bleedLatch = false; public fail = false;
  public hx = false; public hxFail = false; public solenoid = false;
  private pbOut = false; private hxT = 0;
  constructor(private readonly lh: boolean) {}
  public update(i: EcsIn, high: boolean): void {
    const lh = this.lh, pb = lh ? i.pb.packL : i.pb.packR, s = lh ? i.side.L : i.side.R, lock = lh ? i.lock.L : i.lock.R;
    const power = lh ? i.dc1 && CB.ok('E2') : i.dc2;
    // latches: pack OVHT relay (reset PACK pb out -> in with CDT <= 205 C); bleed lockout (reset by PACK pb cycle once the lockout cleared)
    if (lock) { this.bleedLatch = true; }
    if (!pb) { this.pbOut = true; }
    if (pb && this.pbOut) {
      if (this.cdt <= PACK_RESET) { this.ovht = false; }
      if (!lock) { this.bleedLatch = false; }
      this.pbOut = false;
    }
    this.solenoid = pb && power && !this.ovht && !this.bleedLatch;
    this.open = this.solenoid;
    const avail = clamp((s.p - 8) / 12, 0, 1);                       // FCSOV regulates once the duct has ~20 psig, none below 8
    const tgt = this.open ? (high ? 1 : 0.75) * avail : 0;
    this.flow += (tgt - this.flow) * Math.min(1, i.dt / 2);
    // HX (ground cooling) fan: PACK pb in and < 120 KCAS; control + motor on NON ESS 1 (LH) / NON ESS 2 (RH)
    const cmd = pb && i.kcas < HX_FAN_KCAS && (lh ? i.ne1 : i.ne2);
    this.hx = cmd && !failed(lh ? 'HX_FAN_LH' : 'HX_FAN_RH');
    this.hxT = cmd && !this.hx ? this.hxT + i.dt : 0;
    this.hxFail = this.hxT > 5;
    // compressor discharge temperature (INFERRED): duct air cooled by the primary HX; the ram / fan air sets the sink
    const ramOk = !i.ground || i.kcas > 60 || this.hx;
    const cdtTgt = this.flow > 0.05
      ? 0.62 * s.t + 35 + 0.5 * (i.oat - 15) + (high ? 8 : 0) + (ramOk ? 0 : 75) + (failed(lh ? 'PACK_LH' : 'PACK_RH') ? 110 : 0)
      : i.oat;
    this.cdt += (cdtTgt - this.cdt) * Math.min(1, i.dt / (this.flow > 0.05 ? 40 : 45));
    if (this.open && this.cdt > PACK_OVHT) { this.ovht = true; }
    this.fail = this.ovht || this.bleedLatch;
  }
  /** turbine outlet (pack discharge before the TCV mix), deg C - INFERRED */
  public tot(i: EcsIn): number { return clamp(2 + 0.25 * Math.max(0, i.oat - 20), 2, 14) + (this.cdt > 180 ? (this.cdt - 180) * 0.3 : 0); }
}

class Zone {
  public t = NaN; public sup = 15; public tcv = 0; public sel = 22; private iTerm = 0;
  constructor(private readonly g: number, private readonly u: number, private readonly q: number) {}
  /** TCV torque-motor control; `hot` = the TCV's bleed source temperature, `tot` = its pack's turbine outlet */
  public control(dt: number, powered: boolean, man: boolean, sel: number, adj: number, hot: number, tot: number, stuckOpen: boolean): void {
    this.sel = man ? 5 + 30 * sel / 100 : 18 + 12 * sel / 100 + adj;
    let want: number;
    if (!powered) { want = 0; }                                       // spring-closed: no hot air
    else if (man) { want = sel; }                                     // MAN: HOT -> 100 mA, COLD -> 0 mA (T-AC p45)
    else {
      const err = isNaN(this.t) ? 0 : this.sel - this.t;
      this.iTerm = clamp(this.iTerm + 0.01 * err * dt, -25, 25);
      const ref = clamp(this.sel + 4 * err + this.iTerm, SUPPLY_MIN, SUPPLY_MAX);
      want = clamp((ref - tot) / Math.max(1, 0.85 * (hot - tot)) * 100, 0, 100);
    }
    if (stuckOpen) { want = 100; }
    this.tcv += clamp(want - this.tcv, -10 * dt, 10 * dt);
  }
  /** zone supply temperature with the duct limiter (80 C) */
  public supply(dt: number, hot: number, tot: number, flowing: boolean): number {
    const raw = flowing ? Math.min(tot + this.tcv / 100 * 0.85 * Math.max(0, hot - tot), TEMP_LIMIT + 2) : (isNaN(this.t) ? 15 : this.t);
    this.sup += (raw - this.sup) * Math.min(1, dt / 4);
    return this.sup;
  }
  /** first-order heat balance: inflow at the mixed supply temperature, skin exchange, internal load */
  public relax(dt: number, flow: number, sup: number, skin: number): void {
    if (isNaN(this.t)) { this.t = skin; }
    const d = flow * this.g * (sup - this.t) + this.u * (skin - this.t) + this.q;
    this.t += d * Math.min(dt, 1);
  }
}

export class EcsLogic {
  public readonly L = new Pack(true); public readonly R = new Pack(false);
  public readonly cab = new Zone(1 / 240, 1 / 1500, 4 / 240); public readonly ckp = new Zone(1 / 90, 1 / 900, 2.5 / 240);
  public high = true; public recFast = false; public recRun = { fwd: false, aft: false }; public recFail = 0;
  public efis = false; public efisFail = false; public avi = false; public aviFail = false;
  public flow = 0; public ckpFlow = 0; public cabFlow = 0; public lp = false;
  private fanT: Record<string, number> = {};

  public update(i: EcsIn): void {
    const flowPwr = (i.dc1 && CB.ok('E3')) || i.dc2;
    this.high = !(i.pb.econ && flowPwr);
    this.L.update(i, this.high); this.R.update(i, this.high);
    // ---------------------------------------------------------------- zone temperature control
    const tL = this.L.tot(i), tR = this.R.tot(i);
    this.cab.control(i.dt, i.dc1 && CB.ok('E4'), i.pb.cabMan, i.selCab, i.pb.cabMan ? 0 : 5 * clamp(i.faAdj, -1, 1), i.side.L.t, tL, failed('TCV_CAB'));
    this.ckp.control(i.dt, i.dc2, i.pb.ckpMan, i.selCkp, 0, i.side.R.t, tR, failed('TCV_CKP'));
    const supCab = this.cab.supply(i.dt, i.side.L.t, tL, this.L.flow > 0.05);   // cabin TCV on the LH pack
    const supCkp = this.ckp.supply(i.dt, i.side.R.t, tR, this.R.flow > 0.05);   // cockpit TCV on the RH pack
    // ---------------------------------------------------------------- mixing / zone feed (F-AC p16; T-AC p34)
    this.lp = i.lpCart && i.ground;
    const fL = this.L.flow, fR = this.R.flow, fG = this.lp ? 0.8 : 0;
    const share = fR > 0.3 ? 0 : 0.25 * (1 - fR / 0.3);               // cockpit falls back on the main plenum without the RH pack
    const cR = 0.4 * fR, cL = share * fL, cG = share * fG;
    this.ckpFlow = cR + cL + cG; this.cabFlow = fL + fR + fG - this.ckpFlow; this.flow = fL + fR;
    const mix = (w: [number, number][]): number => { const s = w.reduce((a, [f]) => a + f, 0); return s > 1e-3 ? w.reduce((a, [f, t]) => a + f * t, 0) / s : 15; };
    const ckpSup = mix([[cR, supCkp], [cL, supCab], [cG, 18]]);
    const cabSup = mix([[fL - cL, supCab], [fR - cR, supCkp], [fG - cG, 18]]);
    const skin = i.ground ? i.oat + 3 : i.tat;
    this.cab.relax(i.dt, this.cabFlow, cabSup, skin); this.ckp.relax(i.dt, this.ckpFlow, ckpSup, skin);
    // ---------------------------------------------------------------- recirculation and equipment fans
    this.recFast = i.pb.econ || !flowPwr;                             // relay 26HB energized by the HIGH pole -> low speed
    const fan = (k: string, sel: boolean, pw: boolean, f: boolean): [boolean, boolean] => {
      this.fanT[k] = sel ? (this.fanT[k] || 0) + i.dt : 0;
      const run = sel && pw && !f;
      return [run, sel && !run && this.fanT[k] > 5];
    };
    const [fwd, fwdF] = fan('fwd', i.pb.recirc, i.ne2, failed('REC_FAN_FWD'));
    const [aft, aftF] = fan('aft', i.pb.recirc, i.ne1, failed('REC_FAN_AFT'));
    this.recRun = { fwd, aft }; this.recFail = (fwdF ? 1 : 0) | (aftF ? 2 : 0);
    [this.efis, this.efisFail] = fan('efis', i.pb.efis, i.ne1, failed('FAN_EFIS'));
    [this.avi, this.aviFail] = fan('avi', i.pb.avionic, i.ne2, failed('FAN_AVIONIC'));
  }
}
