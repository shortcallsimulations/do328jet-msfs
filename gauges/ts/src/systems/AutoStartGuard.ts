/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - the simulator's own ENGINE AUTO START / AUTO SHUTDOWN blocked (v1.89).
// KCMH 2026-11-17 (and earlier): turning on the author's headset started BOTH engines - the recorder showed the sim's auto-start sequence
// (throttles to idle, engine 1 then 2, fuel ~10 s after starter speed) fired by a key event while Windows re-enumerated the input devices
// (a binding on the headset as a controller device; Ctrl+E is the default key).  The 328 has no auto-start, and EngLogic's stray-starter
// cut (v0.84) could not stop the whole sequence, so the keys themselves are blocked (KeyHooks, pass = false):
//   ENGINE_AUTO_START, ENGINE_AUTO_SHUTDOWN  -> swallowed; L:DO328_AUTOSTART_BLOCKED_N counts them, L:DO328_AUTOSTART_BLOCKED_KEY = 1 start /
//                                               2 shutdown (the last one) - diagnostics for the recorder / debugger
//   L:DO328_AUTOSTART_ALLOW = 1               -> passed on to the sim instead (re-injected past the intercept) - an escape hatch for users
//                                               who want Ctrl+E; no EFB switch yet
import { num, setL } from '../shared/SimUtil';

export const ASG = { N: 'L:DO328_AUTOSTART_BLOCKED_N', KEY: 'L:DO328_AUTOSTART_BLOCKED_KEY', ALLOW: 'L:DO328_AUTOSTART_ALLOW' } as const;
export const ASG_KEYS = ['ENGINE_AUTO_START', 'ENGINE_AUTO_SHUTDOWN'] as const;

export class AutoStartGuard {
  constructor(private readonly forward: (key: string, v0: number) => void) { }
  /** a hooked key arrived (already blocked by the intercept); true = passed on to the sim */
  public onKey(key: string, v0: number): boolean {
    if (num(ASG.ALLOW) > 0.5) { this.forward(key, v0); return true; }
    setL(ASG.N, num(ASG.N) + 1); setL(ASG.KEY, key === 'ENGINE_AUTO_SHUTDOWN' ? 2 : 1);
    console.log('[DO328] blocked the simulator\'s ' + key + ' (the 328 has no auto-start; L:DO328_AUTOSTART_ALLOW = 1 lets it through)');
    return false;
  }
}
