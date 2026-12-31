/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET pneumatics (v0.50 air systems pass 2): engine bleed HP / LP ports with the HP and main-duct PRSOVs, precooler, bleed overheat /
// overpressure protection with lockout, leak detection loops, APU load control valve, X-BLEED, HP ground air, valve-disagree monitoring.
// Spec sys/ref/ecs_airpath.md (T-PN / F-PN / T-APU / QRH pages there).  Shapes of port pressure / temperature over N2 and the precooler
// effectiveness are INFERRED (AirModel.ts) - MSFS has no P3 / T3.
//   HP / LP     the HP PRSOV feeds the duct at low power; it closes when the FADEC's T3 reaches 315 C or the LP port alone holds the
//               regulated pressure, and the LP non-return valve takes over (T-PN p13-17).  Both PRSOVs regulate 32 psig.
//   protection  OVHT 1/2 (265 C, downstream of the precooler) and OVPRSS (41 psig) close the HP + main-duct PRSOVs and that side's pack
//               valve and LATCH (lockout) until the BLEED pb is cycled with the fault gone; OVHT 3 (350 C upstream of the MD PRSOV)
//               closes only the HP PRSOV (SYS MAINT L / R HP OVERHEAT, non-latching - INFERRED, §8 C9).  Engine FIRE push: both PRSOVs
//               close and stay closed until the push is reset and the BLEED pb cycled (T-PN p18-19).
//   leaks       3 loops (LH / RH engine duct, APU duct), alarm at 205 C, indication only, non-latching (T-PN p30).
//   APU         LCV opens only with APU BLEED in, APU available, BOTH engine BLEED pbs out and no APU fire arm; 1-3 s closing delay.
//   X-BLEED     motor valve, BUS 2 (PRI) with automatic changeover to ESS (AUX, CB E16 - QRH mapping); FADEC opens it for a start.
//   HP cart     EXT AIR access door open on the ground with the air-start cart parked (v1.99GH; AirLogic passes extDoor = door AND cart):
//               air into the APU line (RH side).
//   disagree    MD PRSOV 3 s, X-BLEED 10 s, APU LCV 15 s -> BLEED SOV FAIL / X-BLEED FAIL (F-PN p2-3).
import { CB } from '../shared/Cb';
import { APU, ENG, FAIL, FIRE } from '../shared/LVars';
import { BLEED_OVHT, BLEED_OVHT3, BLEED_OVPRSS, BLEED_REG, HP_T3, PRECOOL_T, VALVE_FAIL_S, clamp, hpPOf, lpPOf, lpTOf, t3Of } from '../shared/AirModel';

export interface BleedIn {
  now: number; dt: number; ground: boolean; oat: number; pAmb: number;
  dc1: boolean; dc2: boolean; ess: boolean;
  sel: { L: boolean; R: boolean; apu: boolean; x: boolean };
  extDoor: boolean;
}
export interface Side { p: number; t: number }

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
const failed = (k: keyof typeof FAIL): boolean => num(FAIL[k]) > 0.5;

class Engine {
  public hp = false; public md = 0; public lock = false; public fireLock = false; public ovht3 = false;
  public p = 0; public t = 15; public leak = false; public cmd = false; public cause = 0; private pbWasOut = false; private disT = 0; public disagree = false;
  constructor(private readonly n: 1 | 2) {}
  public update(i: BleedIn, sel: boolean, power: boolean): void {
    const n = this.n;
    const n2 = num(`TURB ENG N2:${n}`, 'percent'), t3 = t3Of(n2, i.oat), hpP = hpPOf(n2, i.pAmb), lpP = lpPOf(n2, i.pAmb), lpT = lpTOf(n2, i.oat);
    // engine fire push (armed or latched): valves shut; reset = push back to normal, then BLEED pb out -> in
    const fire = num(n === 1 ? FIRE.ARM_LH : FIRE.ARM_RH) > 0.5 || num(n === 1 ? FIRE.LATCH_LH : FIRE.LATCH_RH) > 0.5;
    if (fire) { this.fireLock = true; }
    if (!sel) { this.pbWasOut = true; }
    if (this.fireLock && !fire && this.pbWasOut && sel) { this.fireLock = false; }
    // overheat / overpressure lockout: cleared by the BLEED pb out with the fault gone (the duct cools once the valves shut)
    if (this.lock && !sel && this.t < BLEED_OVHT - 10 && this.p < BLEED_OVPRSS - 3) { this.lock = false; this.cause = 0; }
    if (sel) { this.pbWasOut = false; }
    const chain = sel && power && !this.fireLock && !this.lock;
    this.cmd = chain;
    // HP PRSOV: open at low power (FADEC T3 < 315 C, LP pressure below the regulated level), OVHT 3 back-up at 350 C
    const srcHp = chain && t3 < HP_T3 && lpP < BLEED_REG + 2;
    this.ovht3 = srcHp && t3 > BLEED_OVHT3;
    this.hp = srcHp && !this.ovht3;
    // main-duct PRSOV: actual position follows the command (opens ~1 s, closes after the 1-3 s slow-release relay: 2 s)
    const stuck = failed(n === 1 ? 'MDSOV_LH' : 'MDSOV_RH');
    const want = chain && !stuck;
    this.md = want ? Math.min(1, this.md + i.dt) : (this.md > 0 ? Math.max(0, this.md - i.dt / 2) : 0);
    const open = this.md > 0.5;
    // valve disagree: commanded open but closed (or the reverse) for 3 s
    this.disT = (chain !== open) ? this.disT + i.dt : 0; this.disagree = this.disT > VALVE_FAIL_S.md;
    // duct conditions downstream of the precooler
    const srcP = this.hp ? hpP : lpP, srcT = this.hp ? t3 : lpT;
    const regLost = failed(n === 1 ? 'REG_LH' : 'REG_RH'), precoolFail = failed(n === 1 ? 'PRECOOL_LH' : 'PRECOOL_RH');
    const leakF = failed(n === 1 ? 'BLEED_LEAK_LH' : 'BLEED_LEAK_RH');
    const pTgt = open ? (regLost ? srcP : Math.min(srcP, BLEED_REG)) - (leakF ? 3 : 0) : 0;
    const tTgt = open ? (precoolFail ? srcT - 5 : Math.min(srcT - 0.35 * Math.max(0, srcT - 50), PRECOOL_T)) : i.oat;
    this.p += (Math.max(0, pTgt) - this.p) * Math.min(1, i.dt / (open ? 0.8 : 3));
    this.t += (tTgt - this.t) * Math.min(1, i.dt / (open ? 8 : 25));
    if (open && (this.t > BLEED_OVHT || this.p > BLEED_OVPRSS)) { this.lock = true; this.cause |= (this.p > BLEED_OVPRSS ? 1 : 0) | (this.t > BLEED_OVHT ? 2 : 0); }
    // leak loop: hot air at the sensing element while the duct holds pressure (non-latching); detector ESS + CB E15 / E17
    this.leak = leakF && this.p > 5 && i.ess && CB.ok(n === 1 ? 'E15' : 'E17');
  }
}

export class BleedLogic {
  public readonly L = new Engine(1); public readonly R = new Engine(2);
  public lcv = 0; public lcvCmd = false; public apuLeak = false; public apuP = 0;
  public xpos = 0; public xCmd = false; public ext = false;
  public sideL: Side = { p: 0, t: 15 }; public sideR: Side = { p: 0, t: 15 };
  public sovFail = 0;
  private lcvDisT = 0; private xDisT = 0; private apuFireLock = false; private apuPbOut = false;

  public update(i: BleedIn): void {
    this.L.update(i, i.sel.L, i.dc1 && CB.ok('E1'));
    this.R.update(i, i.sel.R, i.dc2);
    // ---------------------------------------------------------------- APU load control valve (T-PN p22-23)
    const apuAvail = num(APU.AVAIL) > 0.5, apuFire = num(FIRE.ARM_APU) > 0.5;
    if (apuFire) { this.apuFireLock = true; }
    if (!i.sel.apu) { this.apuPbOut = true; }
    if (this.apuFireLock && !apuFire && this.apuPbOut && i.sel.apu) { this.apuFireLock = false; }
    if (i.sel.apu) { this.apuPbOut = false; }
    this.lcvCmd = i.sel.apu && apuAvail && !i.sel.L && !i.sel.R && !this.apuFireLock && i.dc2;
    this.lcv = this.lcvCmd ? Math.min(1, this.lcv + i.dt / 2) : Math.max(0, this.lcv - i.dt / 2);   // 2 s opening (INFERRED) / 1-3 s closing
    const lcvOpen = this.lcv > 0.5;
    this.lcvDisT = (this.lcvCmd !== lcvOpen) ? this.lcvDisT + i.dt : 0;
    this.apuP += ((lcvOpen ? 38 : 0) - this.apuP) * Math.min(1, i.dt / 0.5);                         // APU delivery ~38 psig (INFERRED)
    // HP ground cart through the EXT AIR access door (v1.99GH: door open AND our air-start cart there - AirLogic), 45 psig (INFERRED)
    this.ext = i.extDoor && i.ground;
    const extP = this.ext ? 45 : 0;
    this.apuLeak = num(FAIL.APU_BLEED_LEAK) > 0.5 && (this.apuP > 5 || extP > 5) && i.dc2;   // APU loop detector on BUS 2
    // ---------------------------------------------------------------- X-BLEED (FADEC opens it for a start whose side has no air)
    const lP = this.L.p, rP = Math.max(this.R.p, this.apuP, extP);
    const startL = num(ENG.START_L) > 0, startR = num(ENG.START_R) > 0;
    const xAuto = (startL && lP < 7 && rP >= 7) || (startR && rP < 7 && lP >= 7);
    this.xCmd = i.sel.x || xAuto;
    const xPwr = i.dc2 || (i.ess && CB.ok('E16'));
    if (xPwr && num(FAIL.XBLEED_STUCK) < 0.5) { this.xpos = clamp(this.xpos + (this.xCmd ? 1 : -1) * i.dt / 3, 0, 1); }
    const xOpen = this.xpos > 0.5;
    this.xDisT = (this.xCmd !== xOpen) && xPwr ? this.xDisT + i.dt : 0;
    // ---------------------------------------------------------------- duct sides (pressure / temperature of the stronger source)
    const rT = this.R.p >= Math.max(this.apuP, extP) ? this.R.t : (this.apuP >= extP ? 200 : 150);
    this.sideL = { p: lP, t: this.L.t }; this.sideR = { p: rP, t: rP > 1 ? rT : i.oat };
    if (xOpen) { const s = lP >= rP ? this.sideL : this.sideR; this.sideL = { ...s }; this.sideR = { ...s }; }
    // ---------------------------------------------------------------- disagree bits: 1 LH MD, 2 RH MD, 4 LH HP, 8 RH HP, 16 APU, 32 X-BLEED
    this.sovFail = (this.L.disagree ? 1 : 0) | (this.R.disagree ? 2 : 0) | (this.lcvDisT > VALVE_FAIL_S.apu ? 16 : 0) | (this.xDisT > VALVE_FAIL_S.xbleed ? 32 : 0);
  }
  /** bits 1 OVPRSS, 2 OVHT (the cause that tripped the lockout, shown while it holds), 4 LEAK (ECS page stack) */
  public faultBits(e: Engine): number { return (e.lock ? e.cause : 0) | (e.leak ? 4 : 0); }
}
