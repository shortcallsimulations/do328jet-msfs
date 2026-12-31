/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET - GSX Pro ground services, systems host side (v0.49).  Uses only GSX's documented L:vars (manual pp. 106-110), so it works
// whether or not an iPad is open.  Settings and the loadsheet come from the EFB through DataStorage (shared/Gsx.ts GSX_KEYS).
//   Payload   GSX boards the W&B passenger count (L:FSDT_GSX_NUMPASSENGERS; on arrival: the passengers on board).  While boarding runs
//             the payload stations fill with the passengers GSX has boarded (front rows first) and the aft hold with GSX's cargo
//             percentage; deboarding empties them the same way (crew stays).  Completed = the exact loadsheet / empty cabin and hold.
//             2 pilots and 1 flight attendant (none when the loadsheet has no FA).
//   Fuel      The aircraft has its own refuel panel (TMJ Fuel 5.2: pressure refuelling to a preselected quantity), so GSX runs its
//             'custom fuel system' branch: our gsx.cfg sets refueling = 0, and the host asks GSX to detect custom refuelling and not to
//             fill the tanks itself (L:FSDT_GSX_SET_DETECT_CUST_REFUEL 1 / SET_PROGRESS_REFUEL -1, re-sent - GSX resets them on a
//             restart).  v0.51: when the GSX truck has its hose on (or 30 s into the service) the refuel panel (RefuelLogic) fills the
//             tanks to the preselect (the W&B / SimBrief block fuel or a manual value - EFB setting).  The EFB can start / stop it
//             (L:DO328_GSX_FUEL_REQ).
//   Doors     GSX sets L:FSDT_GSX_AIRCRAFT_EXIT_1 / SERVICE_1 / CARGO_1_TOGGLE while it waits for the main, service or baggage door; the
//             host opens or closes that door once per request (K:OPEN / CLOSE_AIRCRAFT_DOORS, the interactive point's own animation),
//             with one retry after 15 s if nothing moved.
import { FUEL_KEYS, REFUEL_DOOR, RF, readFuelCfg } from '../shared/Fuel';
import { GS, GSXL, GSXV, GSX_DOORS, GSX_KEYS, GsxCfg, GsxPlan, ST, boardStations, deboardStations, readGsxCfg } from '../shared/Gsx';
import { FUEL } from '../shared/LVars';
import { STATIONS } from '../shared/Wb';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', v); };
const sget = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };

export class GsxLogic {
  public cfg: GsxCfg = readGsxCfg('');
  public plan: GsxPlan | null = null;
  private cfgRaw = ''; private planN = -1; private pollT = 0; private setT = 0; private setOwned = false;
  private bPrev = 0; private dPrev = 0;
  private deb0: number[] | null = null; private debN = 0;
  public fuelPhase = 0; private rT5 = 0; private fuelT = 0;
  private dPrevT = [false, false, false]; private dT = [0, 0, 0]; private dPct0 = [0, 0, 0]; private dRetry = [false, false, false];

  public update(now: number): void {
    if (now - this.pollT > 1000) { this.pollT = now; this.poll(); }
    const bs = Math.round(num(GSXV.BOARD)), ds = Math.round(num(GSXV.DEBOARD));
    if (this.cfg.payload) { this.payload(bs, ds); }
    this.bPrev = bs; this.dPrev = ds;
    this.fuel(now);
    if (this.cfg.doors) { this.doors(now); }
  }

  private poll(): void {
    const c = sget(GSX_KEYS.CFG); if (c !== this.cfgRaw) { this.cfgRaw = c; this.cfg = readGsxCfg(c); }
    const raw = sget(GSX_KEYS.PLAN), m = /^\{"n":(\d+)/.exec(raw);
    if (m && +m[1] !== this.planN) { try { this.plan = JSON.parse(raw) as GsxPlan; this.planN = +m[1]; } catch (e) { /* keep the last one */ } }
  }

  // ------------------------------------------------------------------------------------------------ payload
  private stations(): number[] { return STATIONS.map((_, i) => num(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds')); }
  private writeStations(st: number[]): void {
    const cur = this.stations();
    st.forEach((lb, i) => { if (Math.abs(lb - cur[i]) > 0.5) { SimVar.SetSimVarValue(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds', lb); } });
  }
  private paxOnBoard(st: number[]): number {
    const lb = st[ST.Z1] + st[ST.Z1 + 1] + st[ST.Z1 + 2] + st[ST.Z1 + 3];
    return Math.round(lb / (this.plan && this.plan.paxWt > 0 ? this.plan.paxWt : 190));
  }
  private payload(bs: number, ds: number): void {
    const p = this.plan;
    // what GSX should board / deboard: the passengers on board (arrival), else the loadsheet - never while it is counting
    if (bs !== GS.PERFORMING && ds !== GS.PERFORMING) {
      const onb = this.paxOnBoard(this.stations()), want = onb > 0 ? onb : (p ? p.pax : 0);
      if (want > 0 && Math.round(num(GSXV.NUMPAX)) !== want) { setL(GSXV.NUMPAX, want); }
      if (Math.round(num(GSXV.NUMPILOTS)) !== 2) { setL(GSXV.NUMPILOTS, 2); }
      const fa = !p || p.crew[2] > 0;
      if (fa) { if (Math.round(num(GSXV.NUMCREW)) !== 1) { setL(GSXV.NUMCREW, 1); } }
      const nb = fa ? 0 : 1;
      if (Math.round(num(GSXV.CREW_NOT_BOARDING)) !== nb) { setL(GSXV.CREW_NOT_BOARDING, nb); setL(GSXV.CREW_NOT_DEBOARDING, nb); }
    }
    if (!p) { return; }
    // boarding: GSX's count against the count it was given, applied to the loadsheet
    if (bs === GS.PERFORMING) {
      const tot = Math.max(1, Math.round(num(GSXV.NUMPAX)) || p.pax);
      const k = Math.max(num(GSXV.PAX_B), num(GSXV.PAX_B_TOT));
      this.writeStations(boardStations(p, Math.round(p.pax * Math.min(1, k / tot)), num(GSXV.CARGO_B_PCT)));
    } else if (bs === GS.COMPLETED && this.bPrev === GS.PERFORMING) {
      this.writeStations(boardStations(p, p.pax, 100));
    }
    // deboarding: from what was on board when it started
    if (ds === GS.PERFORMING) {
      if (this.dPrev !== GS.PERFORMING || !this.deb0) {
        this.deb0 = this.stations(); this.debN = Math.max(1, Math.round(num(GSXV.NUMPAX)) || this.paxOnBoard(this.deb0));
      }
      const k = Math.max(num(GSXV.PAX_D), num(GSXV.PAX_D_TOT));
      this.writeStations(deboardStations(this.deb0, k / this.debN, num(GSXV.CARGO_D_PCT)));
    } else if (ds === GS.COMPLETED && this.dPrev === GS.PERFORMING) {
      this.writeStations(deboardStations(this.deb0 || this.stations(), 1, 100)); this.deb0 = null;
    }
  }

  // ------------------------------------------------------------------------------------------------ fuel
  /** v0.51: the GSX truck refuels through the aircraft's own panel (RefuelLogic): the 'ground crew' opens the refuel access panel,
   *  switches MASTER ON (preselect: the W&B / SimBrief block fuel if none is set and the EFB fuel source is SimBrief) and connects
   *  the hose (L:DO328_REFUEL_GSX_TRUCK); when the panel reports the preselect reached / nothing to load / a valve fault, MASTER OFF,
   *  hose off, access panel closed. */
  private fuel(now: number): void {
    const rs = Math.round(num(GSXV.REFUEL)), req = Math.round(num(GSXL.FUEL_REQ));
    // GSX settings: detect our refuelling, do not fill the tanks itself (re-sent every 5 s while ours; released when switched off)
    if (now - this.setT > 5000) {
      this.setT = now;
      if (this.cfg.fuel) {
        if (num(GSXV.SET_DETECT_CUST_REFUEL) !== 1) { setL(GSXV.SET_DETECT_CUST_REFUEL, 1); }
        if (num(GSXV.SET_PROGRESS_REFUEL) !== -1) { setL(GSXV.SET_PROGRESS_REFUEL, -1); }
        this.setOwned = true;
      } else if (this.setOwned) { setL(GSXV.SET_DETECT_CUST_REFUEL, 0); setL(GSXV.SET_PROGRESS_REFUEL, 0); this.setOwned = false; }
    }
    if (!this.cfg.fuel) { if (req) { setL(GSXL.FUEL_REQ, 0); } if (this.fuelPhase === 2) { this.finish(3); } this.setPhase(0); return; }
    setL(GSXL.FUEL_TGT, Math.round(num(FUEL.PRESEL)));
    const active = rs === GS.REQUESTED || rs === GS.PERFORMING;
    if (rs === GS.PERFORMING && !this.rT5) { this.rT5 = now; }
    if (rs !== GS.PERFORMING) { this.rT5 = 0; }
    const start = (): void => {
      const fc = readFuelCfg(sget(FUEL_KEYS.CFG));
      if (num(FUEL.PRESEL) < 1 && fc.src === 'simbrief') { setL(RF.SET_SRC, 1); }
      setL(REFUEL_DOOR, 100); setL(RF.MASTER, 1); setL(RF.SW_L, 0); setL(RF.SW_R, 0); setL(RF.GSX_TRUCK, 1);
      this.setPhase(2); this.fuelT = now;
    };
    if (req === 2) { setL(GSXL.FUEL_REQ, 0); if (this.fuelPhase === 2) { this.finish(3); } }
    if (req === 1) { setL(GSXL.FUEL_REQ, 0); if (rs === GS.PERFORMING && this.fuelPhase !== 2) { start(); } }
    switch (this.fuelPhase) {
      case 0: if (active) { this.setPhase(1); } break;
      case 1:
        if (!active) { this.setPhase(0); break; }
        if (rs === GS.PERFORMING && this.cfg.autoFuel && (num(GSXV.FUELHOSE) > 0.5 || now - this.rT5 > 30000)) { start(); }
        break;
      case 2: {
        if (rs !== GS.PERFORMING) { this.finish(3); break; }
        if (now - this.fuelT < 3000) { break; }                       // give the panel a moment to power up and start
        const st = Math.round(num(RF.STATE));
        if (st === 6) { this.finish(3); } else if (st === 9) { this.finish(4); } else if (st === 7 || st === 10) { this.finish(5); }
        break;
      }
      default:
        if (rs === GS.AVAILABLE || rs === GS.NOT_AVAILABLE) { this.setPhase(0); }      // new parking / new turnaround
    }
  }
  /** ground crew done: hose off, MASTER OFF, access panel closed */
  private finish(ph: number): void { setL(RF.GSX_TRUCK, 0); setL(RF.MASTER, 0); setL(REFUEL_DOOR, 0); this.setPhase(ph); }
  private setPhase(ph: number): void { if (ph !== this.fuelPhase) { this.fuelPhase = ph; } setL(GSXL.FUELING, ph); }

  // ------------------------------------------------------------------------------------------------ doors
  private doorPct(i: number): number {
    const d = GSX_DOORS[i]; return Math.max(num(`INTERACTIVE POINT OPEN:${d.ip}`, 'percent'), num(d.lvar));
  }
  public toggleDoor(i: number): void {
    const d = GSX_DOORS[i], open = this.doorPct(i) > 50;
    SimVar.SetSimVarValue(open ? 'K:CLOSE_AIRCRAFT_DOORS' : 'K:OPEN_AIRCRAFT_DOORS', 'number', d.ip + 1);   // 1-based, animated
    if (open && num(d.lvar) > 50) { setL(d.lvar, 0); }                                                       // DevMode override
  }
  private doors(now: number): void {
    GSX_DOORS.forEach((d, i) => {
      const t = num(d.v) > 0.5;
      if (t && !this.dPrevT[i]) { this.dT[i] = now; this.dPct0[i] = this.doorPct(i); this.dRetry[i] = false; this.toggleDoor(i); }
      else if (t && !this.dRetry[i] && now - this.dT[i] > 15000 && Math.abs(this.doorPct(i) - this.dPct0[i]) < 1) { this.dRetry[i] = true; this.toggleDoor(i); }
      this.dPrevT[i] = t;
    });
  }
}
