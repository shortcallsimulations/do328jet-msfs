/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET failure host (v0.47, the EFB Failures app): arming scheduler, failures that act on the sim directly, the flap / gear jams.
//   commands   each iPad writes DO328_FAIL_CMD_<n> = 'lastSeq|[{s, c}]' (shared/Failures.ts FailCmd); the host applies new ones and publishes
//              DO328_FAIL_PLAN = {n, armed, log}.  On a new flight (host start) the plan is cleared and the commands already stored are
//              taken as read, so nothing armed in an earlier session fires.
//   triggers   1 Hz on sim time (E:ABSOLUTE TIME: pause and sim rate count), INDICATED ALTITUDE, AIRSPEED INDICATED, SIM ON GROUND.
//   engines    ENG_LH / RH = the sim's own engine failure (K:TOGGLE_ENGINEn_FAILURE until ENG FAILED:n matches).  FLAMEOUT_LH / RH:
//              FireLogic holds the fuel SOV shut; cleared here as soon as the thrust lever reaches CUT OFF (QRH ENGINE AIRSTART step 1),
//              so the airstart then relights the engine normally.
//   flaps      FLAPS: the flap control unit locks out - the flaps stay at the index they had, the lever (L:DO328_FLAP_LEVER, drawn by the
//              model) follows the pilot's commands (observed flap key events), and a sim handle that moves is put back at once (a
//              bypassing K:FLAPS_SET).  Cleared: the flaps run to the lever.  v0.53: also while hydraulic system B has run dry.
//   gear       (v0.53: GEAR_EXT / GEAR_RET moved to GearLogic, which now owns the gear lever and the sim handle)
//   The class stays SDK-free (offline bench): SystemsHost feeds the observed key events in and gives it a bypassing key trigger.
import { FAILURES, FAIL_KEYS, FailCmd, FailPlan, Scheduler, failDef, isActive, valueFor } from '../shared/Failures';
import { DOORFAIL, FAIL, LEVER } from '../shared/LVars';
import { num, setL } from '../shared/SimUtil';

const sget = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
const sset = (k: string, v: string): void => { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } };
const FLAP_N = 3;                                     // flap detents 0 / 12 / 20 / 32 deg = FLAPS HANDLE INDEX 0..3

export class FailLogic {
  private sch = new Scheduler();
  private seen: Record<number, string> = {};
  private plan: FailPlan = { n: Date.now(), armed: [], log: [] };
  private dirty = true;
  private lastStep = 0;
  private lastTog: Record<string, number> = {};
  private flapLever = -1; private flapJam = -1;      // virtual lever index / index held by the jam (-1 = not jammed)
  private wasFlapJam = false;

  constructor(private readonly trigger: (key: string, v0: number) => void = (k, v) => { SimVar.SetSimVarValue('K:' + k, 'number', v); },
              private readonly hyd?: { pB: number; starvedB: boolean }) {
    for (const n of [1, 2]) { this.seen[n] = sget(FAIL_KEYS.CMD + n).split('|')[0]; }   // earlier sessions' commands = read
    this.publish();
  }

  // ------------------------------------------------------------------------------------------------ key events (observed, passed through)
  public onFlapKey(key: string, v: number): void {
    let L = this.flapLever < 0 ? Math.round(num('FLAPS HANDLE INDEX', 'number')) : this.flapLever;
    switch (key) {
      case 'FLAPS_INCR': L++; break; case 'FLAPS_DECR': L--; break;
      case 'FLAPS_UP': L = 0; break; case 'FLAPS_DOWN': L = FLAP_N; break;
      case 'FLAPS_1': L = 1; break; case 'FLAPS_2': L = 2; break; case 'FLAPS_3': case 'FLAPS_4': L = 3; break;
      case 'FLAPS_SET': L = Math.round(v / 16383 * FLAP_N); break;
      case 'AXIS_FLAPS_SET': L = Math.round((v + 16383) / 32766 * FLAP_N); break;
      default: return;
    }
    this.flapLever = Math.max(0, Math.min(FLAP_N, L));
  }

  // ------------------------------------------------------------------------------------------------ 10 Hz
  public update(now: number): void {
    this.commands();
    if (now - this.lastStep >= 1000) {
      this.lastStep = now;
      const fired = this.sch.step({ t: num('E:ABSOLUTE TIME', 'seconds'), alt: num('INDICATED ALTITUDE', 'feet'), ias: num('AIRSPEED INDICATED', 'knots'),
        air: num('SIM ON GROUND', 'bool') < 0.5 });
      for (const a of fired) {
        const d = failDef(a.id); if (!d) { continue; }
        setL(d.lv, valueFor(d, num(d.lv), true));
        this.plan.log.unshift({ id: a.id, t: Date.now(), how: a.hidden ? 'random' : 'armed' }); this.plan.log = this.plan.log.slice(0, 30);
        this.dirty = true;
      }
      if (fired.length) { this.plan.armed = this.sch.armed; }
    }
    this.engines(now);
    this.flaps(now);
    if (this.dirty) { this.publish(); }
  }

  /** command queues: 'lastSeq|[{s, c}, ...]' (the last few, so two quick taps are both seen) */
  private commands(): void {
    for (const n of [1, 2]) {
      const raw = sget(FAIL_KEYS.CMD + n); const bar = raw.indexOf('|');
      const seq = bar > 0 ? raw.slice(0, bar) : raw;
      if (!seq || seq === this.seen[n]) { continue; }
      const last = parseFloat(this.seen[n]) || 0; this.seen[n] = seq;
      let q: { s: number; c: FailCmd }[] = [];
      try { q = JSON.parse(raw.slice(bar + 1)) as { s: number; c: FailCmd }[]; } catch (e) { q = []; }
      for (const e of q) { if (e && e.s > last && e.c) { this.apply(e.c); } }
    }
  }
  public apply(c: FailCmd): void {
    const t = num('E:ABSOLUTE TIME', 'seconds');
    if (c.op === 'arm') { this.sch.arm(c.id, c.trig, t, { air: c.air }); }
    else if (c.op === 'disarm') { this.sch.disarm(c.uid); }
    else if (c.op === 'random') { this.sch.random(c.cfg, t); }
    else if (c.op === 'disarmAll') { this.sch.reset(); }
    else if (c.op === 'disarmRandom') { this.sch.armed = this.sch.armed.filter(a => !a.hidden); }
    this.plan.armed = this.sch.armed; this.dirty = true;
  }
  private publish(): void {
    this.plan.n = Date.now(); this.plan.armed = this.sch.armed;
    sset(FAIL_KEYS.PLAN, JSON.stringify(this.plan)); this.dirty = false;
  }

  // ------------------------------------------------------------------------------------------------ engines
  private engines(now: number): void {
    for (const e of [1, 2]) {
      const side = e === 1 ? 'LH' : 'RH';
      const want = num((FAIL as Record<string, string>)['ENG_' + side]) > 0.5, simFailed = num(`ENG FAILED:${e}`, 'bool') > 0.5;
      if (want !== simFailed && now - (this.lastTog['eng' + e] || 0) > 1500) { this.lastTog['eng' + e] = now; this.trigger(`TOGGLE_ENGINE${e}_FAILURE`, 0); }
      const fo = (FAIL as Record<string, string>)['FLAMEOUT_' + side];
      if (num(fo) > 0.5 && num(`GENERAL ENG MIXTURE LEVER POSITION:${e}`, 'percent') < 50) { setL(fo, 0); }   // lever at CUT OFF: airstart
    }
  }

  // ------------------------------------------------------------------------------------------------ flaps
  private flaps(now: number): void {
    const h = Math.round(num('FLAPS HANDLE INDEX', 'number'));
    // v0.53: system B reservoir run dry - the sim's flap actuator still has its accumulator, so the flaps are held like a jam once the
    // add-on's B pressure is below the FCU gate (2600 psi); they run to the lever again after servicing
    const dry = !!this.hyd && this.hyd.starvedB && this.hyd.pB < 2600;
    const jam = num(FAIL.FLAPS) > 0.5 || dry;
    if (jam && !this.wasFlapJam) { this.flapJam = h; this.flapLever = h; }
    if (!jam && this.wasFlapJam) {                                          // repaired: the flaps run to the lever
      if (this.flapLever >= 0 && this.flapLever !== h) { this.trigger('FLAPS_SET', Math.round(this.flapLever / FLAP_N * 16383)); }
      this.flapJam = -1;
    }
    this.wasFlapJam = jam;
    if (jam && h !== this.flapJam && now - (this.lastTog.flap || 0) > 150) { this.lastTog.flap = now; this.trigger('FLAPS_SET', Math.round(this.flapJam / FLAP_N * 16383)); }
    if (!jam) { this.flapLever = h; }
    setL(LEVER.FLAP, jam ? this.flapLever : h);
  }



  /** every failure off, nothing armed (the EFB 'Reset all') */
  public static clearAll(): void {
    const lvs = new Set(FAILURES.filter(d => d.bit === undefined).map(d => d.lv));
    lvs.forEach(lv => setL(lv, 0)); setL(DOORFAIL.SENS, 0); setL(DOORFAIL.SENS2, 0);
  }
  /** active catalogue entries (for logs / tests) */
  public static active(): string[] { return FAILURES.filter(d => isActive(d, num(d.lv))).map(d => d.id); }
}
