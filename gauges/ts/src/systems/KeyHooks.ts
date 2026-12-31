/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET systems host - sim key events the systems need to see (v0.29, 2026-10-08).
// The msfs-sdk KeyEventManager is a singleton bound to the EventBus of its first caller, so every user in the systems host shares
// HOST_BUS (FadecLogic's ThrottleLeverManager too).  Hooks:
//   AUTO_THROTTLE_TO_GA   blocked (no autothrottle) -> ApLogic.requestToga(): the TO / GA button for hardware bindings
//   AXIS_ELEVATOR_SET     (v1.34) LAZY: not intercepted at load.  SpsLogic intercepts it (blocked) when the pusher first drives the
//                         elevator, re-issues the intercept with pass-through after the hand-back and re-injects the pilot's value
//                         (forward = triggerKey bypass) until the pass-through is seen to work -> SpsLogic.pilotElevator(): the pilot's
//                         stick for the pusher override / hand-back.  (v0.29 - v1.33: intercepted at load, passed through: a hardware
//                         yoke re-asserted its position every frame over the push - flight test 2026-10-25c.)  ELEVATOR_SET, which the
//                         pusher itself writes, is not hooked.
//   AUTOPILOT_OFF         (v0.33) passed through and observed -> YokeLogic.hwApDisc(): a hardware AP disconnect button works as the
//                         wheel's AP DISC (second push >= 1 s after the disengage cancels the red AP)
//   flap / gear keys      (v0.47) passed through and observed -> FailLogic: the lever the pilot commands while a failure holds the
//                         flaps or the gear (FLAPS_*, AXIS_FLAPS_SET, GEAR_TOGGLE / UP / DOWN / SET)
//   ENGINE_AUTO_START / ENGINE_AUTO_SHUTDOWN (v1.89) blocked -> AutoStartGuard: the 328 has no auto-start (a headset re-enumerated as
//                         a controller fired the sim's sequence, KCMH 2026-11-17); counted, L:DO328_AUTOSTART_ALLOW = 1 passes them on
// The logic classes stay SDK-free (offline benches); SystemsHost wires the callbacks.
import { EventBus, KeyEventManager, KeyEvents } from '@microsoft/msfs-sdk';

export const HOST_BUS = new EventBus(() => ({ sendSyncedEvent: (): void => { /* local only */ } }), false);

/** lazy: not intercepted at load - the owner calls intercept() when it needs the key (v1.34) */
export type KeyHook = { pass: boolean; cb: (v0: number) => void; lazy?: boolean };

export class KeyHooks {
  private ready = false;
  private mgr: KeyEventManager | null = null;
  constructor(private readonly hooks: Record<string, KeyHook>) {
    HOST_BUS.getSubscriber<KeyEvents>().on('key_intercept').handle(d => {
      const h = this.hooks[d.key];
      if (h) { try { h.cb(d.value0 ?? 0); } catch (e) { console.error('[DO328 keys]', d.key, e); } }
    });
    KeyEventManager.getManager(HOST_BUS).then(m => {
      this.mgr = m;
      for (const k of Object.keys(this.hooks)) { if (!this.hooks[k].lazy) { m.interceptKey(k, this.hooks[k].pass); } }
      this.ready = true;
    }).catch(e => console.error('[DO328 keys] key manager', e));
  }
  public get isReady(): boolean { return this.ready; }
  /** v1.34: (re-)issue a hooked key's intercept at run time (Coherent INTERCEPT_KEY_EVENT; its events keep arriving at the hook).
   *  false = the key manager is not ready (nothing issued) */
  public intercept(key: string, pass: boolean): boolean {
    if (!this.mgr || !this.hooks[key]) { return false; }
    try { this.mgr.interceptKey(key, pass); return true; } catch (e) { console.error('[DO328 keys] intercept', key, e); return false; }
  }
  /** v1.34: re-inject a key event past the intercepts (bypass) - only through the key manager: a SimVar 'K:' write of an intercepted
   *  key would come back to the hook (and be blocked) */
  public forward(key: string, v0: number): void {
    if (this.mgr) { this.mgr.triggerKey(key, true, v0).catch(e => console.error('[DO328 keys] forward', key, e)); }
  }
  /** v0.47: fire a key event that bypasses the intercepts (FailLogic's corrections are not seen as pilot commands) */
  public trigger(key: string, v0 = 0): void {
    if (this.mgr) { this.mgr.triggerKey(key, true, v0).catch(e => console.error('[DO328 keys] trigger', key, e)); }
    else { SimVar.SetSimVarValue('K:' + key, 'number', v0); }
  }
}
