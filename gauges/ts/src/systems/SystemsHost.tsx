/// <reference types="@microsoft/msfs-types/pages/vcockpit/core/vcockpit" />
/// <reference types="@microsoft/msfs-types/pages/vcockpit/instruments/shared/baseinstrument" />
/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET systems host: an invisible VCockpit instrument (panel.cfg texture = NO_TEXTURE) that runs the aircraft system logic.
// Systems talk to everything else only through L:vars / sim variables, so this module can move to WASM later without touching
// the displays.
import { ApuLogic } from './ApuLogic';
import { ElecLogic } from './ElecLogic';
import { FuelLogic } from './FuelLogic';
import { RefuelLogic } from './RefuelLogic';
import { TankLogic } from './TankLogic';
import { FqLogic } from './FqLogic';
import { HydLogic } from './HydLogic';
import { IceLogic } from './IceLogic';
import { AirLogic } from './AirLogic';
import { CbLogic } from './CbLogic';
import { EngLogic } from './EngLogic';
import { FireLogic } from './FireLogic';
import { LightLogic } from './LightLogic';
import { GearLogic } from './GearLogic';
import { MiscLogic } from './MiscLogic';
import { GseLogic } from './GseLogic';
import { CabinLogic } from './CabinLogic';
import { CasLogic } from './CasLogic';
import { SensorLogic } from './SensorLogic';
import { ApLogic } from './ApLogic';
import { FtRecorder } from './FtRecorder';
import { FadecLogic } from './FadecLogic';
import { GndSpoilerLogic } from './GndSpoilerLogic';
import { SpsLogic } from './SpsLogic';
import { KeyHook, KeyHooks } from './KeyHooks';
import { FailLogic } from './FailLogic';
import { SensorPowerLogic } from './SensorPowerLogic';
import { GsxLogic } from './GsxLogic';

/** v0.47: observe (pass through) a set of key events with one handler */
function hookAll(keys: string[], cb: (key: string, v0: number) => void, pass = true): Record<string, KeyHook> {
  const o: Record<string, KeyHook> = {};
  for (const k of keys) { o[k] = { pass, cb: (v) => cb(k, v) }; }
  return o;
}
import { BrakeLogic } from './BrakeLogic';
import { SpawnLogic } from './SpawnLogic';
import { NwsLogic } from './NwsLogic';
import { MxLogic } from './MxLogic';
import { YokeLogic } from './YokeLogic';
import { PedTrimLogic } from './PedTrimLogic';
import { AuralLogic } from './AuralLogic';
import { WxrLogic } from './WxrLogic';
import { AudioLogic } from './AudioLogic';
import { UnitsLogic } from './UnitsLogic';
import { WingFlexLogic } from './WingFlexLogic';
import { AutoStartGuard, ASG_KEYS } from './AutoStartGuard';
import { OH_DEFAULTS } from '../shared/OhGen';

class Do328SystemsHost extends BaseInstrument {
  private elec = new ElecLogic();
  private apu = new ApuLogic();
  private ice = new IceLogic();
  private fuel = new FuelLogic();
  private tanks = new TankLogic();                     // v0.51: feeder / outer / inner split of the sim's wing tanks
  private refuel = new RefuelLogic();                 // v0.51: REFUEL / DEFUEL panel, preselect (EFB Ground app > Refuel)
  private fq = new FqLogic();                         // v0.54: fuel quantity gauging (processors, QTY FAIL / ACCUR, calculated fuel)
  private fuelT = 0;
  private hyd = new HydLogic();
  private cb = new CbLogic();                         // v3: overhead circuit breakers (first: the others read CB.ok)
  private fire = new FireLogic();
  private eng = new EngLogic();
  private fadec = new FadecLogic();                   // v0.26b: virtual thrust levers, flight idle
  private gsp = new GndSpoilerLogic(this.hyd);                // v0.26b: ground spoilers (TMJ 27 8.4)
  private air = new AirLogic();
  private light = new LightLogic();
  // v0.22: gear panel lights / warning (PSEU); v0.53: the gear lever, selector valve and the sim's gear handle, emergency extension
  private gear = new GearLogic(this.hyd, (k, v) => this.keys.trigger(k, v));
  private brakes = new BrakeLogic(this.hyd, this.gear, (k, v) => this.keys.trigger(k, v));   // v0.53: brakes, E/P brake, anti-skid, BTMS
  // v0.90 (the author 2026-10-20): a parked spawn starts with the PARK brake set and the gust lock ON (SpawnLogic; the park request goes in as
  // the sim's PARKING_BRAKE_SET key, so BrakeLogic moves its lever)
  private spawn = new SpawnLogic(on => this.brakes.onParkKey('PARKING_BRAKE_SET', on ? 1 : 0));
  private nws = new NwsLogic(this.hyd);               // v0.53: nosewheel steering
  private misc = new MiscLogic();
  private units = new UnitsLogic();                   // v0.59: LBS / KG operator option (EFB) -> L:DO328_UNITS_KG
  private cabin = new CabinLogic();                   // v0.42a: attendant panel 19VE, PSUs, lavatory, boarding lights (after misc)
  private sensors = new SensorLogic();                // v0.19: slow sensor values for the MFD synoptic pages
  private cas = new CasLogic();                       // EICAS pass: FWC crew alerting (last: reads the others' state)
  private ap = new ApLogic();                         // v0.23: GP-300 guidance panel -> sim autopilot, FMA L:vars for the PFDs
  private ftr = new FtRecorder();                     // v0.25a: flight-test recorder for the flight-model tuning (read-only)
  // v0.29: stick shaker / pusher, low speed awareness; v1.34: blocks the pilot's AXIS_ELEVATOR_SET while the pusher drives (KeyHooks)
  private sps = new SpsLogic({
    intercept: pass => this.keys.intercept('AXIS_ELEVATOR_SET', pass),
    forward: raw => this.keys.forward('AXIS_ELEVATOR_SET', raw),
  });
  private yoke = new YokeLogic(this.ap);              // v0.33: control wheel pitch trim, AP DISC; v0.36 TCS (ApLogic)
  private pedTrim = new PedTrimLogic();               // v0.41: pedestal TRIM panel (aileron main / standby, rudder, standby elevator)
  private wxr = new WxrLogic();                       // traffic + weather build: weather radar RTA power / warm-up
  private acp = new AudioLogic();                     // v0.36: AV-850A audio control panels -> the sim's radio audio
  private aural = new AuralLogic();                   // aural pass: FWC tones, altitude alert, shaker noise, EGPWS (last: reads CAS / AP)
  private fails = new FailLogic((k, v) => this.keys.trigger(k, v), this.hyd);   // v0.47: EFB Failures app - scheduler, engine / flap / gear failures
  private sensPwr = new SensorPowerLogic();           // v0.48: AHRS / MADC power, initialization and validity (before CAS / AP)
  private gsx = new GsxLogic();                       // v0.49: GSX Pro - payload / fuel / doors from GSX's L:vars (EFB Ground app)
  private mx = new MxLogic();                         // v0.56: maintenance panels - cowls, oil doors, belly bays (EFB Ground > Maintenance)
  private wflex = new WingFlexLogic();               // v1.10: wing flex -> exterior clips wing_flex_l / _r
  private gse = new GseLogic();                      // v1.99G: ground equipment carts leave when the aircraft moves (EFB Ground map)
  private asg = new AutoStartGuard((k, v) => this.keys.forward(k, v));   // v1.89: the sim's ENGINE AUTO START / SHUTDOWN blocked
  // v0.29: sim key events - the TO / GA button binding and the pilot's elevator axis for the pusher (v1.34: lazy - SpsLogic intercepts it
  // only when the pusher drives: blocked, then pass-through / re-injected)
  public readonly keys = new KeyHooks({
    AUTO_THROTTLE_TO_GA: { pass: false, cb: () => this.ap.requestToga() },
    AXIS_ELEVATOR_SET: { pass: true, lazy: true, cb: v => this.sps.pilotElevator(v) },
    AUTOPILOT_OFF: { pass: true, cb: () => this.yoke.hwApDisc(Date.now()) },      // v0.33: hardware AP disconnect = AP DISC
    ...hookAll(['FLAPS_INCR', 'FLAPS_DECR', 'FLAPS_UP', 'FLAPS_DOWN', 'FLAPS_1', 'FLAPS_2', 'FLAPS_3', 'FLAPS_4', 'FLAPS_SET', 'AXIS_FLAPS_SET'],
      (k, v) => this.fails.onFlapKey(k, v)),                                       // v0.47: the lever the pilot commands (FailLogic)
    // v0.53: gear and brake inputs are blocked and decided by the 328 logic (lever lock, hydraulics, change-over valve, E/P brake)
    ...hookAll(['GEAR_TOGGLE', 'GEAR_UP', 'GEAR_DOWN', 'GEAR_SET'], (k, v) => this.gear.onGearKey(k, v), false),
    ...hookAll(['AXIS_LEFT_BRAKE_SET', 'AXIS_RIGHT_BRAKE_SET', 'AXIS_LEFT_BRAKE_LINEAR_SET', 'AXIS_RIGHT_BRAKE_LINEAR_SET',
      'BRAKES', 'BRAKES_LEFT', 'BRAKES_RIGHT'], (k, v) => this.brakes.onBrakeKey(k.replace('_LINEAR', ''), v), false),
    ...hookAll(['PARKING_BRAKES', 'PARKING_BRAKE_SET'], (k, v) => this.brakes.onParkKey(k, v), false),
    ...hookAll([...ASG_KEYS], (k, v) => { this.asg.onKey(k, v); }, false),   // v1.89: no auto-start on the 328 (headset re-enumeration)
  });
  private last = 0;
  private errors = 0;

  get templateID(): string { return 'Do328SystemsHost'; }
  get isInteractive(): boolean { return true; }      // v0.23: receives the FGP H:events (same path as the DU bezels)

  /** Always powered: the sim's BaseInstrument blanks the screen and stops updating when it thinks the panel has no power
   *  (cold & dark). The iPad has its own battery; the systems host is the BPCU and must run on the hot buses. */
  protected isElectricityAvailable(): boolean { return true; }

  public connectedCallback(): void {
    super.connectedCallback();
  }

  /** v0.23a: diagnostics only - counts the H events that reach this NO_TEXTURE gauge (L:DO328_DBG_HEVT).  The FGP itself is read from
   *  its click counters (ApLogic.poll), so it works whether or not H events are delivered here. */
  private hevt = 0;
  public onInteractionEvent(args: string[]): void {
    const ev = args && args.length ? String(args[0]) : '';
    if (ev.indexOf('DO328_') >= 0) { this.hevt++; SimVar.SetSimVarValue('L:DO328_DBG_HEVT', 'number', this.hevt); }
  }

  /** v1.99R: BaseInstrument.getGameState() (3 = ingame; 0 menu / 1 loading / 2 briefing), 3 if not available */
  private gameState(): number {
    try { const f = (this as unknown as { getGameState?: () => number }).getGameState; return typeof f === 'function' ? Number(f.call(this)) : 3; } catch (e) { return 3; }
  }

  public Update(): void {
    super.Update();
    const now = Date.now();
    try { this.sps.fast(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] pusher drive failed', e); } }   // v0.29: every frame
    try { this.nws.fast(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] nws drive failed', e); } }      // v1.91: every frame
    try { this.wflex.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] wing flex failed', e); } }   // v1.99F: every frame (was 10 Hz)
    try { this.mx.fast(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] maintenance panel ramp failed', e); } }   // v1.99Q: every frame (was 10 Hz - choppy cowls)
    if (now - this.last < 100) { return; }            // 10 Hz
    this.last = now;
    // v3: overhead start positions that are not 0 (3-position toggles at their middle, dimmers, TEMP SEL ...), once per flight
    if (SimVar.GetSimVarValue('L:DO328_INIT_OH', 'number') < 0.5) {
      for (const k of Object.keys(OH_DEFAULTS)) { SimVar.SetSimVarValue(k, 'number', OH_DEFAULTS[k]); }
      SimVar.SetSimVarValue('L:DO328_INIT_OH', 'number', 1);
    }
    try { this.cb.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] cb update failed', e); } }
    let apuN = 0;
    try { apuN = this.apu.update().n; } catch (e) { if (this.errors++ < 5) { console.error('[DO328 systems] apu update failed', e); } }
    try {
      this.elec.update(apuN, this.gameState());                // v1.99R: + game state
    } catch (e) {
      if (this.errors++ < 5) { console.error('[DO328 systems] elec update failed', e); }
    }
    // each system isolated: a fault in one must not stop the others
    try { this.ice.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] ice update failed', e); } }
    try { this.fuel.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] fuel update failed', e); } }
    try {
      const fdt = this.fuelT ? Math.min(0.5, (now - this.fuelT) / 1000) : 0.1; this.fuelT = now;
      this.tanks.update(fdt); this.fq.update(now, this.tanks); this.refuel.update(now, fdt, this.tanks, this.fq);
    } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] tank / refuel update failed', e); } }
    try { this.hyd.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] hyd update failed', e); } }
    try { this.fire.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] fire update failed', e); } }
    try { this.eng.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] eng update failed', e); } }
    try { this.fadec.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] fadec update failed', e); } }
    try { this.gsp.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] gnd spoiler update failed', e); } }
    try { this.air.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] air update failed', e); } }
    try { this.light.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] light update failed', e); } }
    try { this.gear.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] gear update failed', e); } }
    try { this.spawn.update(now, this.gameState()); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] spawn state failed', e); } }   // v1.99R: + game state
    try { this.brakes.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] brake update failed', e); } }
    try { this.nws.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] nws update failed', e); } }
    try { this.misc.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] misc update failed', e); } }
    try { this.units.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] units update failed', e); } }
    try { this.cabin.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] cabin update failed', e); } }
    try { this.sensors.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] sensor update failed', e); } }
    try { this.sensPwr.update(now, this.gameState()); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] sensor power update failed', e); } }   // v1.99R: + game state (loading)
    try { this.sps.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] sps update failed', e); } }
    try { this.yoke.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] yoke update failed', e); } }
    try { this.pedTrim.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] pedestal trim update failed', e); } }
    try { this.ap.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] ap update failed', e); } }
    try { this.cas.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] cas update failed', e); } }
    try { this.wxr.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] wxr update failed', e); } }
    try { this.acp.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] audio panel update failed', e); } }
    try { this.aural.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] aural update failed', e); } }
    try { this.ftr.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] recorder failed', e); } }
    try { this.fails.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] failures failed', e); } }
    try { this.gsx.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] gsx failed', e); } }
    try { this.mx.update(now); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] maintenance panels failed', e); } }
    try { this.gse.update(); } catch (e) { if (this.errors++ < 10) { console.error('[DO328 systems] ground carts failed', e); } }
  }
}

registerInstrument('do328-systems-host', Do328SystemsHost as unknown as CustomElementConstructor);   // cast: msfs-types vs TS 6 DOM lib
