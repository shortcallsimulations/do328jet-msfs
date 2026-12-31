/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET pressure refuelling (v0.51 fuel pass): the REFUEL / DEFUEL panel in the RH wing leading edge and the cockpit REFUEL QTY
// preselect.  Spec sys/ref/fuel_spec.md §1 (T-FU p13, p19-27; F-FU p3-4, p19-23).  The panel itself is drawn on the EFB (Ground app >
// Refuel) - the 3D wing has the access door (L:DO328_DOOR_REFUEL) but no panel art.
//   preselect  total fuel on board wanted (lb).  Set from the cockpit REFUEL QTY toggle (EICAS powered), from the EFB (manual entry or
//              the SimBrief / W&B block fuel - EFB setting), or on the panel INC / DEC.  The panel INC / DEC, a switch moved to manual
//              REFUEL / DEFUEL, or MASTER OFF for > 5 s cancel a cockpit preselection (T-FU p23).  Steps INFERRED (Fuel.ts).
//   panel      live with MASTER ON and the access panel open (closing it switches MASTER off, F-FU p3), on the ground; LH processor DC
//              BUS 2, RH processor DC BUS 1 + CB C1 (QRH p89).  Fuel needs a truck on the coupling (EFB, or the GSX truck via GsxLogic).
//   automatic  both switches AUTO: the valves open until each wing holds its share of the preselect (half each; a wing already above
//              half gives the other the rest - INFERRED split), 500 l/min shared (F-FU p19), limit 7,800 lb (auto).  After ~10 kg into a
//              wing the valve is tested closed / open for 1.5 s, one side at a time (T-FU p22; timing INFERRED); a failed test flashes
//              HI LEVEL and stops that side.
//   manual     REFUEL: that valve opens until the switch goes back to AUTO or the high-level sensor (wing full); above the auto limit
//              100 l/min top-off (F-FU p21).  DEFUEL: suction through the coupling until the wing is down to ~1,250 lb (inner <= 80 kg,
//              T-FU p24; rate INFERRED).  Pump defuel to empty is not modelled.
//   intertank  INTERTANK XFER TO LH with the RH ELPMP running / TO RH with the LH ELPMP running and the X-FEED valve open: the connect
//              valve opens and fuel moves wing to wing (T-FU p17-19, rate INFERRED).  Connect valve open or MASTER ON = FUEL CONN VLV OPEN.
//   gauging    v0.54: the panel's processors are the fuel gauging (FqLogic): AUTO stops on their reading (a contaminated / ACCUR wing
//              stops on its error), and a powered processor with a fault ('HELP' on PRESELECTED QTY, T-FU p35) cannot refuel its wing
//              automatically - state 10 (the GSX crew stops).  Manual REFUEL still runs to the high-level sensor.
import { CB } from '../shared/Cb';
import {
  AUTO_MAX_GAL, DEFUEL_LPM, DEFUEL_STOP_LB, FUEL_KEYS, FuelCfg, L_PER_GAL, PRESEL_FAST, PRESEL_FAST_S, PRESEL_STEP, REFUEL_DOOR,
  REFUEL_LPM, RF, TOPOFF_LPM, XFER_LB_MIN, defaultFuelCfg, readFuelCfg, readWbFuel,
} from '../shared/Fuel';
import { FAIL, FUEL } from '../shared/LVars';
import { storeGet } from '../shared/MapBus';
import { dc } from '../shared/SimUtil';
import { SideKey, TankLogic } from './TankLogic';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const SIDES: SideKey[] = ['L', 'R'];

class Slew {
  private t = 0; private acc = 0; private was = 0;
  /** first: give the first step on the press (false = the press step comes from elsewhere - the pedestal toggle's step queue) */
  constructor(private first = true) {}
  /** held toggle -> preselect change (lb): one step on the press, then every 0.2 s, 100 lb steps after 2 s */
  public step(dir: number, dt: number): number {
    if (dir === 0) { this.t = 0; this.acc = 0; this.was = 0; return 0; }
    let d = 0;
    if (this.was !== dir) { this.was = dir; this.t = 0; this.acc = 0; d = this.first ? PRESEL_STEP : 0; }
    else { this.t += dt; this.acc += dt; while (this.acc >= 0.2) { this.acc -= 0.2; d += this.t > PRESEL_FAST_S ? PRESEL_FAST : PRESEL_STEP; } }
    return dir * d;
  }
}

export class RefuelLogic {
  public presel = 0; public cockpit = false;          // preselect (lb) and whether it came from the cockpit / EFB
  public state = 0; public flow = 0; public uplift = 0;
  public valve: Record<SideKey, boolean> = { L: false, R: false };
  public hi: Record<SideKey, number> = { L: 0, R: 0 };
  public conn = false; public live = false; public masterOn = false;
  private cfg: FuelCfg = defaultFuelCfg(); private cfgT = -1e9; private wbN = -1; private planFuel = -1;
  private qty = new Slew(false); private inc = new Slew(); private incWas = 0;
  private sw: Record<SideKey, number> = { L: 0, R: 0 };
  private fault: Record<SideKey, boolean> = { L: false, R: false };
  private added: Record<SideKey, number> = { L: 0, R: 0 };
  private test: Record<SideKey, number> = { L: 0, R: 0 };          // 0 not yet, >0 test running since (ms), -1 passed
  private wasOn = false; private offT = 0; private first = true; private prevOn = false;

  public update(now: number, dt: number, tanks: TankLogic, fq?: { gauge: Record<SideKey, number> }): void {
    const g = tanks.lbGal, autoMax = Math.round(AUTO_MAX_GAL * g / 10) * 10, wingCap = tanks.wingCap();
    const clampP = (v: number): number => Math.max(0, Math.min(autoMax, Math.round(v)));
    // ---------------------------------------------------------------- settings and the W&B / SimBrief block fuel (polled 1 Hz)
    if (now - this.cfgT > 1000) {
      this.cfgT = now; this.cfg = readFuelCfg(storeGet(FUEL_KEYS.CFG));
      const wb = readWbFuel(storeGet(FUEL_KEYS.WB));
      if (wb) {
        this.planFuel = wb.fuel;
        if (wb.n !== this.wbN) {                                       // a new loadsheet (OFP loaded / block fuel changed)
          if (this.cfg.src === 'simbrief') { this.presel = clampP(wb.fuel); this.cockpit = true; }
          this.wbN = wb.n;
        }
      } else if (this.first) { this.wbN = 0; }
    }
    if (num(RF.SET_SRC) > 0.5) { setL(RF.SET_SRC, 0); if (this.planFuel >= 0) { this.presel = clampP(this.planFuel); this.cockpit = true; } }
    const setReq = num(RF.SET);
    if (setReq > 0.5) { setL(RF.SET, 0); this.presel = clampP(setReq - 1); this.cockpit = true; }
    // cockpit REFUEL QTY toggle (pedestal): needs the EICAS (T-FU p23).  v0.52: the model's click writes the press as a queued step
    // (L:DO328_REFUEL_QTY_STEP, also the mouse wheel) so a click shorter than one host frame still counts; holding repeats from here.
    const ess = dc('ESS_BUS'), qs = Math.round(num(RF.QTY_STEP));
    if (qs !== 0) { setL(RF.QTY_STEP, 0); }
    const q = ess ? Math.round(num(RF.QTY_SW)) : 0;
    const dq = this.qty.step(Math.sign(q), dt) + (ess ? Math.max(-10, Math.min(10, qs)) * PRESEL_STEP : 0);
    if (dq !== 0) { this.presel = clampP(this.presel + dq); this.cockpit = true; }
    // ---------------------------------------------------------------- panel power and MASTER
    const ground = num('SIM ON GROUND', 'bool') > 0.5, door = num(REFUEL_DOOR) > 50;
    if (num(RF.MASTER) > 0.5 && (!door || !ground)) { setL(RF.MASTER, 0); }                // the closed access panel switches it off
    this.masterOn = num(RF.MASTER) > 0.5 && door && ground;
    const proc: Record<SideKey, boolean> = { L: dc('DC_BUS_2'), R: dc('DC_BUS_1') && CB.ok('C1') };
    this.live = this.masterOn && (proc.L || proc.R);
    if (this.masterOn && !this.prevOn) { this.uplift = 0; this.fault = { L: false, R: false }; this.added = { L: 0, R: 0 }; this.test = { L: 0, R: 0 }; }
    this.prevOn = this.masterOn;
    if (this.masterOn) { this.wasOn = true; this.offT = now; }
    else if (this.wasOn && now - this.offT > 5000) { this.wasOn = false; if (this.cockpit || this.presel > 0) { this.presel = 0; this.cockpit = false; } }
    // panel INC / DEC: cancels a cockpit preselection, then counts from zero
    const i = this.live ? Math.round(num(RF.INC)) : 0;
    if (i !== 0 && this.incWas === 0 && this.cockpit) { this.presel = 0; this.cockpit = false; }
    this.incWas = i;
    const di = this.inc.step(Math.sign(i), dt);
    if (di !== 0) { this.presel = clampP(this.presel + di); this.cockpit = false; }
    // a switch moved out of AUTO cancels the cockpit preselection too
    for (const s of SIDES) {
      const v = this.live ? Math.round(num(s === 'L' ? RF.SW_L : RF.SW_R)) : 0;
      if (v !== 0 && this.sw[s] === 0 && this.cockpit) { this.presel = 0; this.cockpit = false; }
      this.sw[s] = v;
    }
    // ---------------------------------------------------------------- valves
    const truck = num(RF.TRUCK) > 0.5 || num(RF.GSX_TRUCK) > 0.5;
    const lpm = (REFUEL_LPM / L_PER_GAL) * g * (this.cfg.fast ? 4 : 1);          // lb/min
    // v0.54: the processors' reading (FqLogic); NaN = processor failed (no automatic refuel on that wing)
    const gq = (s: SideKey): number => (fq ? fq.gauge[s] : tanks.total(s));
    const gOk: Record<SideKey, boolean> = { L: !isNaN(gq('L')), R: !isNaN(gq('R')) };
    const P = this.presel, wL = gOk.L ? gq('L') : tanks.total('L'), wR = gOk.R ? gq('R') : tanks.total('R');
    const half = Math.min(P / 2, autoMax / 2);
    const tgt: Record<SideKey, number> = { L: half, R: half };
    if (wL > half) { tgt.R = Math.min(autoMax / 2, P - wL); } else if (wR > half) { tgt.L = Math.min(autoMax / 2, P - wR); }
    const mode: Record<SideKey, string> = { L: '', R: '' };
    for (const s of SIDES) {
      const w = tanks.total(s), sw = this.sw[s], ok = this.live && proc[s] && truck, wg = gOk[s] ? gq(s) : w;
      let open = false;
      if (ok && sw === 0 && P > 0 && !this.fault[s] && gOk[s] && wg < tgt[s] - 0.5) { open = true; mode[s] = 'auto'; }
      else if (ok && sw === 1 && w < wingCap - 0.5) { open = true; mode[s] = 'man'; }
      else if (ok && sw === -1 && w > DEFUEL_STOP_LB) { open = true; mode[s] = 'def'; }
      // automatic valve / high-level test after ~10 kg into the wing (T-FU p22): CLSD for 2 s, then OPEN or HI LEVEL flashing
      if (open && mode[s] === 'auto' && this.test[s] >= 0) {
        const o: SideKey = s === 'L' ? 'R' : 'L';                      // one side at a time, so the truck never sees the flow stop
        if (this.test[s] === 0 && this.added[s] >= 22 && !(this.test[o] > 0)) { this.test[s] = now; }
        if (this.test[s] > 0) {
          open = false;
          if (now - this.test[s] > 1500) {
            if (num(s === 'L' ? FAIL.REFUEL_VLV_L : FAIL.REFUEL_VLV_R) > 0.5) { this.fault[s] = true; } else { this.test[s] = -1; }
          }
        }
      }
      this.valve[s] = open;
    }
    // flows: refuel shares the truck's rate between the open refuel valves; defuel per side
    const nIn = SIDES.filter(s => this.valve[s] && mode[s] !== 'def').length;
    let net = 0;
    for (const s of SIDES) {
      if (!this.valve[s]) { continue; }
      const w = tanks.total(s);
      if (mode[s] === 'def') {
        const out = tanks.take(s, Math.min(w - DEFUEL_STOP_LB, (DEFUEL_LPM / L_PER_GAL) * g * dt / 60), 'defuel');
        net -= out;
      } else {
        const r = (mode[s] === 'man' && w > autoMax / 2 ? (TOPOFF_LPM / L_PER_GAL) * g : lpm / nIn) * dt / 60;
        const lim = mode[s] === 'auto' ? Math.min(tgt[s] - gq(s), wingCap - w) : wingCap - w;
        const a = tanks.add(s, Math.max(0, Math.min(r, lim)));
        this.added[s] += a; net += a;
      }
    }
    // ---------------------------------------------------------------- intertank transfer (connect valve)
    const x = this.live ? Math.round(num(RF.XFER)) : 0;
    this.conn = x !== 0;
    let xfer = false;
    if (x !== 0) {
      const from: SideKey = x < 0 ? 'R' : 'L', to: SideKey = x < 0 ? 'L' : 'R';
      const pump = num(from === 'L' ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5 && (to === 'L' || num(FUEL.XFEED_POS) > 0.98);
      if (pump && tanks.total(from) > 100 && tanks.total(to) < wingCap - 0.5) {
        const m = tanks.take(from, Math.min(XFER_LB_MIN * dt / 60, wingCap - tanks.total(to)), 'feed');
        tanks.add(to, m); this.valve[to] = true; xfer = true;
      }
    }
    // ---------------------------------------------------------------- HI LEVEL lights, state
    for (const s of SIDES) {
      this.hi[s] = !this.live || !proc[s] ? 0 : (this.fault[s] ? 2 : (tanks.total(s) >= wingCap - 1 && (this.sw[s] === 1 || mode[s] !== '') ? 1 : 0));
    }
    this.flow += ((dt > 0 ? net / dt * 60 : 0) - this.flow) * Math.min(1, dt / 0.5);
    if (!this.live) { this.flow = 0; }
    this.uplift += net;
    const cur = wL + wR;
    const help = this.live && SIDES.some(s => proc[s] && !gOk[s]);                 // v0.54: processor fault -> 'HELP'
    this.state = !this.live ? 0 : (this.fault.L || this.fault.R) ? 7
      : help && P > 0 && SIDES.some(s => !gOk[s] && this.sw[s] === 0) ? 10
      : SIDES.some(s => this.valve[s] && mode[s] === 'def') ? 4 : SIDES.some(s => this.valve[s] && mode[s] === 'man') ? 3
      : SIDES.some(s => mode[s] === 'auto') ? 2 : xfer ? 5
      : !truck && (P > cur + 5 || this.sw.L !== 0 || this.sw.R !== 0) ? 8
      : P > 0 && this.uplift > 1 && cur >= Math.min(P, autoMax) - 5 ? 6
      : (P === 0 || cur >= P - 5) ? 9 : 1;
    // ---------------------------------------------------------------- publish
    setL(RF.VALVE_L, this.valve.L ? 1 : 0); setL(RF.VALVE_R, this.valve.R ? 1 : 0);
    setL(RF.HI_L, this.hi.L); setL(RF.HI_R, this.hi.R);
    setL(RF.POWER, this.masterOn ? (proc.L ? 1 : 0) | (proc.R ? 2 : 0) : 0);
    setL(RF.STATE, this.state); setL(RF.FLOW, Math.round(this.flow)); setL(RF.UPLIFT, Math.round(this.uplift)); setL(RF.CONN, this.conn ? 1 : 0);
    setL(FUEL.PRESEL, this.presel);
    this.first = false;
  }
}
