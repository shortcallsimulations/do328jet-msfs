// DO328JET - Primus 660 weather radar receiver / transmitter / antenna (RTA) power state (traffic + weather build, 2026-10-09).  The
// radar picture itself is the sim's (du/WxView.tsx); this module gives the displays the RTA state: powered (QRH bus equipment list:
// weather radar 'F5' on DC NON ESS BUS 1 - the side-panel breaker is not modelled) and the magnetron warm-up ('When power is first
// applied, the radar is in WAIT for 45 seconds', TMJ 34 16.6.4).  At power-up both sides' radar controls go to the power-up defaults
// (16.6.2: STANDBY, sector 120, TGT off; P-660 gain preset; RCT off; tilt 0 - INFERRED, the P-660 has no auto tilt).
import { dc, setL } from '../shared/SimUtil';
import { WX } from '../shared/WxDefs';

export class WxrLogic {
  private on = false; private onAt = 0; private lv: Record<string, number> = {};
  private set(k: string, v: number): void { if (this.lv[k] !== v) { this.lv[k] = v; setL(k, v); } }
  public update(now: number): void {
    const p = dc('NON_ESS_1');
    if (p && !this.on) {
      this.onAt = now;
      for (const n of [1, 2]) { setL(WX.mode(n), 0); setL(WX.sect(n), 0); setL(WX.tgt(n), 0); setL(WX.gain(n), 0); setL(WX.rct(n), 0); setL(WX.tilt(n), 0); }
    }
    this.on = p;
    this.set(WX.PWR, p ? 1 : 0);
    this.set(WX.WARM, p && now - this.onAt >= 45000 ? 1 : 0);
  }
}
