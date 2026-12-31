/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET cabin (v0.42a, 2026-10-10): flight attendant panel 19VE, passenger service units (PSU), lavatory door lock / lights,
// boarding (dome) lights and the shared 3-minute time relay 3LJ.  Sources: TMJ Lights (ATA 33, 328-300) 6 passenger lights, 7 boarding
// lights, 8 reading lights, 9 toilet light, 10 call system, 11 information lights, 12 TOILET OCCUPIED, 24 emergency lighting; FCOM
// Lights p.12-18; FCOM Equipment & Furnishing p.14-16, 20 (lavatory door).  INFERRED / ESTIMATED where marked.
//   CABIN LH/RH, CENT  fluorescent strips: CENT and LH sidewall NON-ESS 1, RH sidewall NON-ESS 2; CAB DIM 100 / 50 / 10 %; each tube
//                      pre-heats then ignites, start phase ~3 s (TMJ 6.2) - modelled as 2.4 s dark + 0.6 s flicker (ESTIMATED)
//   BOARDING ON        DC BUS 2: all five domes 4LJ-8LJ + toilet light 13LJ.  TIMER: HOT BUS 1 time relay 3LJ, 3 min, domes 4LJ / 6LJ /
//                      8LJ (+ cockpit dome 12LJ) - the same relay as the overhead CKP switch's TIMER position (moved here from LightLogic)
//   READING LH / RH    NON-ESS 1 / 2 relays 13LR / 33LR power the PSU channel: reading lights (membrane switches), attendant call and
//                      the PSU NO SMOKING / FASTEN BELT symbols (INFERRED from the channel diagram).  OFF: every reading light / call on
//                      that side is cleared.  READING TEST: all reading lights on.
//   CALL               one call button per PSU (a second push cancels); FA lamps CALL L H / R H, TOILET (lavatory PSU, RH channel -
//                      INFERRED), CAPT (cockpit CABIN or EMG CALL, MiscLogic).  Each new call / sign activation counts a cabin chime.
//   EMG                FA switch ON / ARM: see LightLogic (either switch ON, or both ARM + power loss).  Lamp ON (white) = emergency
//                      lights on, NOT ARM (amber) = cockpit EMG LIGHTS switch OFF (INFERRED)
//   STAIR              HOT BUS 1: ON, or AUTO with the passenger door open (L:DO328_LTS_STAIR; no stair-light geometry yet)
//   LAMP TEST          every lamp on the FA panel; WATER LEVEL LOW / WASTE TANK FULL have no water system yet (test only)
//   lavatory           slide lock (inside, door closed only): TOILET OCCUPIED (door + FA information panel) and the light above the
//                      basin 17LJ via microswitch 16LJ, NON-ESS 1 (LAVAT SIGNS); RETURN TO SEAT with the seat-belt sign
//   TEMP ADJUST        read by AirLogic: +-5 deg C on the cabin target in AUTO (L:DO328_FA_TEMP -1..+1)
// v0.44 flight compartment door (TMJ Doors 8.1 / Fig. 13, FCOM Doors p.2; model build_fcdoor.py):
//   sliding door, slides into the RH forward partition; closed it is held by a lockable latch with a shoot bolt that engages
//   automatically on closing; from the passenger compartment a key is always required (L:DO328_FCD = 2: key click on the lock plate),
//   from the flight compartment the latch knob opens it (1).  Open it runs onto two spring-damped door stops and the door locking
//   device holds it until its release is pushed (0 = close, either side).  Timing ESTIMATED: unlatch 0.4 s, slide 1.6 s (eased), release
//   0.2 s, latch 0.15 s; reversing while sliding is allowed.  Decompression flap: blows open (aft) when the cabin climbs faster than
//   7000 ft/min for 1 s (only a failure can do that - hook for later), reset by a click on the ground.
import { AIR, CAB, LTS, MISC } from '../shared/LVars';
import { OHX } from '../shared/OhGen';
import { readDoors } from '../shared/Doors';
import { dc, lampPower, num, setL } from '../shared/SimUtil';

/** FA panel 19VE toggles: [positions, default lever position]; lever position 0 = up.  L:var 0 at a new flight = the default. */
export const FA_SW = {
  CAB_LHRH: [2, 0], CAB_CENT: [2, 0],    // 0 ON, 1 OFF (default ON so a powered cabin is lit - TMJ basic setting is OFF)
  BOARDING: [3, 1],                      // 0 ON, 1 OFF, 2 TIMER
  CAB_DIM: [3, 0],                       // 0 100 %, 1 50 %, 2 10 %
  READ_LH: [2, 0], READ_RH: [2, 0],      // 0 ON, 1 OFF
  READ_TEST: [2, 1],                     // 0 TEST, 1 OFF
  EMG: [2, 1],                           // 0 ON, 1 ARM
  STAIR: [3, 2],                         // 0 ON, 1 OFF, 2 AUTO
} as const;
export type FaSw = keyof typeof FA_SW;
export const faPos = (id: FaSw): number => {
  const [n, d] = FA_SW[id]; const l = Math.round(num(CAB.FA(id)) || 0);
  return (((l + d) % n) + n) % n;
};
export const ROWS_R = Array.from({ length: 10 }, (_, k) => `R${String(k + 1).padStart(2, '0')}`);
export const ROWS_L = Array.from({ length: 11 }, (_, k) => `L${String(k + 1).padStart(2, '0')}`);
export const SEATS_R: string[] = ([] as string[]).concat(...ROWS_R.map((r: string) => [r + 'A', r + 'W']));
export const SEATS_L = ROWS_L;
// v1.17 cabin layouts (L:DO328_CABIN_LAYOUT 0 = 31 seats, 1 = 30, 2 = 32; shared/Wb.ts): the LH PSU units of each layout (model nodes
// CAB_PSU_*_<id>).  30: rows 2-5 are the units L02B-L05B; 32: the aft double's unit L11D (reading L11A aisle / L11W window, call L11D).
export const LAY_ROWS_L: string[][] = [ROWS_L, ['L01', 'L02B', 'L03B', 'L04B', 'L05B', 'L07', 'L08', 'L09', 'L10', 'L11'], [...ROWS_L.slice(0, 10), 'L11D']];
export const LAY_SEATS_L: string[][] = [ROWS_L, LAY_ROWS_L[1], [...ROWS_L.slice(0, 10), 'L11A', 'L11W']];
const ALL_ROWS_L = Array.from(new Set(([] as string[]).concat(...LAY_ROWS_L)));
const ALL_SEATS_L = Array.from(new Set(([] as string[]).concat(...LAY_SEATS_L)));
const sgetCab = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
export const FA_LAMPS = ['ON', 'NOTARM', 'CALL_L', 'CALL_R', 'TOILET', 'CAPT', 'WATER', 'WASTE'] as const;
const DIM = [1, 0.5, 0.1];

export class CabinLogic {
  private strip: Record<string, number> = { LH: 0, RH: 0, CENT: 0 };     // switch-on time (0 = off)
  private relayUntil = 0;
  private ckpPrev = 1;
  private brdPrev = 1;
  private prevCalls = 0;
  private prevSigns = 0;
  private prevCapt = 0;
  private chimes = 0;
  private fcd = { st: 0, u: 0, t: 0, src: 0, key: 0, knob: 0, snd: 0, last: 0 };   // flight compartment door (v0.44)
  private flap = false;
  private flapT = 0;
  private layInit = false;
  private layPrev = -1;

  public update(): void {
    const now = Date.now();
    const ne1 = dc('NON_ESS_1'), ne2 = dc('NON_ESS_2'), dc2 = dc('DC_BUS_2'), hot1 = dc('HOT_BUS_1'), lp = lampPower();
    // ---------------------------------------------------------------- fluorescent strips
    const dim = DIM[faPos('CAB_DIM')] ?? 1;
    const lhrh = faPos('CAB_LHRH') === 0, cent = faPos('CAB_CENT') === 0;
    const lvl = (k: string, on: boolean): number => {
      if (!on) { this.strip[k] = 0; return 0; }
      if (!this.strip[k]) { this.strip[k] = now; }
      const age = (now - this.strip[k]) / 1000;
      if (age < 2.4) { return 0; }                                                   // filament pre-heat
      if (age < 3.0) { return ((Math.floor(now / 100) * 2654435761) >>> 0) % 3 === 0 ? 0 : dim; }   // ignition flicker
      return dim;
    };
    const cabLH = lvl('LH', lhrh && ne1), cabRH = lvl('RH', lhrh && ne2), cabC = lvl('CENT', cent && ne1);
    setL(CAB.CAB_LH, cabLH); setL(CAB.CAB_RH, cabRH); setL(CAB.CAB_CENT, cabC);
    // ---------------------------------------------------------------- boarding lights + time relay 3LJ (shared with CKP TIMER)
    const ckp = Math.round(num(OHX.LT_CKP)), brd = faPos('BOARDING');                // CKP 2 ON / 1 OFF / 0 TIMER
    if ((ckp === 0 && this.ckpPrev !== 0) || (brd === 2 && this.brdPrev !== 2)) { this.relayUntil = now + 180000; }
    this.ckpPrev = ckp; this.brdPrev = brd;
    const relay = (ckp === 0 || brd === 2) && hot1 && now < this.relayUntil;
    setL(LTS.CKP_TIMER, relay ? Math.round((this.relayUntil - now) / 1000) : 0);
    const board = brd === 0 && dc2;
    const emg = num(LTS.EMG) > 0.5, emgL = emg ? 0.35 : 0;                            // integrated emergency lamps (6 V, dimmer)
    setL(CAB.DOME_A, Math.max(board ? 1 : 0, emgL));
    setL(CAB.DOME_B, Math.max(board || relay ? 1 : 0, emgL));
    setL(CAB.LAV, Math.max(board ? 1 : 0, emgL));                                     // 13LJ + emergency toilet light 21LK
    // ---------------------------------------------------------------- PSU channels: reading lights, calls, signs
    const pwrL = ne1 && faPos('READ_LH') === 0, pwrR = ne2 && faPos('READ_RH') === 0;
    const test = faPos('READ_TEST') === 0;
    setL(CAB.PSU_PWR_L, pwrL ? 1 : 0); setL(CAB.PSU_PWR_R, pwrR ? 1 : 0);
    setL(CAB.RDG_TEST_L, test && pwrL ? 1 : 0); setL(CAB.RDG_TEST_R, test && pwrR ? 1 : 0);
    const ns = num(LTS.NOSMOKING) > 0.5, sb = num(LTS.SEATBELT) > 0.5;
    setL(CAB.NS_L, ns && pwrL ? 1 : 0); setL(CAB.NS_R, ns && pwrR ? 1 : 0);
    setL(CAB.FSB_L, sb && pwrL ? 1 : 0); setL(CAB.FSB_R, sb && pwrR ? 1 : 0);
    // v1.17 cabin layout: restored from the EFB's DataStorage at start; a change clears the calls / reading lights of the units it hides
    if (!this.layInit) {
      this.layInit = true; const st = parseInt(sgetCab(CAB.LAYOUT_KEY), 10);
      setL(CAB.LAYOUT, st >= 0 && st <= 2 ? st : 0);
    }
    const lay = Math.min(2, Math.max(0, Math.round(num(CAB.LAYOUT)) || 0));
    if (lay !== this.layPrev) {
      for (const r of ALL_ROWS_L) { if (LAY_ROWS_L[lay].indexOf(r) < 0 && num(CAB.CALL(r)) > 0.5) { setL(CAB.CALL(r), 0); } }
      for (const s of ALL_SEATS_L) { if (LAY_SEATS_L[lay].indexOf(s) < 0 && num(CAB.RDG(s)) > 0.5) { setL(CAB.RDG(s), 0); } }
      this.layPrev = lay;
    }
    const side = (rows: string[], seats: string[], pwr: boolean): number => {   // clears the side when its relay drops; counts calls
      let n = 0;
      for (const r of rows) {
        if (num(CAB.CALL(r)) > 0.5) { if (pwr) { n++; } else { setL(CAB.CALL(r), 0); } }
      }
      if (!pwr) { for (const s of seats) { if (num(CAB.RDG(s)) > 0.5) { setL(CAB.RDG(s), 0); } } }
      return n;
    };
    const callsL = side(LAY_ROWS_L[lay], LAY_SEATS_L[lay], pwrL), callsR = side(ROWS_R, SEATS_R, pwrR);
    let lavCall = num(CAB.LAV_CALL) > 0.5;
    if (lavCall && !pwrR) { setL(CAB.LAV_CALL, 0); lavCall = false; }
    // ---------------------------------------------------------------- lavatory door lock
    let lock = num(CAB.LAV_LOCK) > 0.5;
    if (lock && num(CAB.LAV_DOOR) > 1) { setL(CAB.LAV_LOCK, 0); lock = false; }       // an open door cannot stay locked
    const occ = lock && ne1;
    setL(CAB.OCC, occ ? 1 : 0); setL(CAB.LAV_MIRROR, occ ? 1 : 0);
    setL(CAB.RTS, sb && pwrR ? 1 : 0);
    // ---------------------------------------------------------------- stair lights
    const st = faPos('STAIR');
    let doorOpen = false;
    try { doorOpen = readDoors()[0].open; } catch (e) { doorOpen = num('L:DO328_DOOR_MAIN') > 0.5; }
    setL(CAB.STAIR, hot1 && (st === 0 || (st === 2 && doorOpen)) ? 1 : 0);
    // ---------------------------------------------------------------- FA panel lamps
    const lt = num(CAB.FA_LAMPTEST) > 0.5 && lp;
    const capt = (Math.round(num(MISC.CALL)) & 3) !== 0;
    const state: Record<string, boolean> = {
      ON: emg, NOTARM: Math.round(num(OHX.EMG_LIGHTS)) === 0, CALL_L: callsL > 0, CALL_R: callsR > 0, TOILET: lavCall, CAPT: capt,
      WATER: false, WASTE: false,
    };
    for (const k of FA_LAMPS) { setL(CAB.FA_LT(k), lp && (state[k] || lt) ? 1 : 0); }
    // ---------------------------------------------------------------- chime (one per new call / sign activation)
    const calls = callsL + callsR + (lavCall ? 1 : 0);
    if (calls > this.prevCalls) { this.chimes++; }
    const signs = (ns ? 1 : 0) + (sb ? 1 : 0);
    if (signs > this.prevSigns) { this.chimes++; }
    if (capt && !this.prevCapt) { this.chimes++; }
    this.prevCalls = calls; this.prevSigns = signs; this.prevCapt = capt ? 1 : 0;
    setL(CAB.CHIME, this.chimes);
    // ---------------------------------------------------------------- flight compartment door (v0.44)
    this.updateFcd(now);
  }

  /** Flight compartment door: 0 closed + latched, 1 unlatching, 2 sliding open, 3 open (locking device), 4 release, 5 sliding closed,
   *  6 shoot bolt engaging.  L:DO328_FCD = 0 close / 1 open from the cockpit / 2 open from the cabin with the key. */
  private updateFcd(now: number): void {
    const F = this.fcd;
    const dt = F.last ? Math.min(0.5, Math.max(0, (now - F.last) / 1000)) : 0; F.last = now;
    const cmd = Math.round(num(CAB.FCD)) || 0;
    const SLIDE = 1.6, UNLATCH = 0.4, RELEASE = 0.2, LATCH = 0.15;
    switch (F.st) {
      case 0: F.u = 0; if (cmd >= 1) { F.st = 1; F.t = 0; F.src = cmd; } break;
      case 1: F.t += dt; if (cmd === 0) { F.st = 6; F.t = 0; } else if (F.t >= UNLATCH) { F.st = 2; F.snd++; } break;
      case 2: F.u = Math.min(1, F.u + dt / SLIDE);
        if (cmd === 0) { F.st = 5; F.snd++; } else if (F.u >= 1) { F.st = 3; F.snd++; } break;
      case 3: if (cmd === 0) { F.st = 4; F.t = 0; } break;
      case 4: F.t += dt; if (cmd >= 1) { F.st = 3; } else if (F.t >= RELEASE) { F.st = 5; F.snd++; } break;
      case 5: F.u = Math.max(0, F.u - dt / SLIDE);
        if (cmd >= 1) { F.st = 2; F.src = cmd; F.snd++; } else if (F.u <= 0) { F.st = 6; F.t = 0; F.snd++; } break;
      default: F.t += dt; if (F.t >= LATCH) { F.st = 0; F.src = 0; } break;
    }
    const turn = F.st === 1, r = dt / 0.3;                                          // key / knob turned while unlatching
    F.key = F.src === 2 && turn ? Math.min(1, F.key + r) : Math.max(0, F.key - r);
    F.knob = F.src === 1 && turn ? Math.min(1, F.knob + r) : Math.max(0, F.knob - r);
    const e = F.u * F.u * (3 - 2 * F.u);
    setL(CAB.FCD_POS, Math.round(e * 1000) / 10); setL(CAB.FCD_LOCK, F.st === 0 ? 1 : 0);
    setL(CAB.FCD_KEY, Math.round(F.key * 100)); setL(CAB.FCD_KNOB, Math.round(F.knob * 100)); setL(CAB.FCD_SND, F.snd);
    // decompression flap
    this.flapT = num(AIR.CAB_RATE) > 7000 ? this.flapT + dt : 0;
    if (this.flapT >= 1) { this.flap = true; }
    if (num(CAB.FCD_FLAP_RST) > 0.5) { if (num('SIM ON GROUND', 'bool') > 0.5) { this.flap = false; } setL(CAB.FCD_FLAP_RST, 0); }
    setL(CAB.FCD_FLAP, this.flap ? 100 : 0);
  }
}
