/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - maintenance access panels (v0.56): engine cowls, oil access doors, belly service bays (shared/Mx.ts).  The EFB writes the
// command L:var; this ramps the position L:var (the model's animation driver) at the panel's travel time.  A panel that may not be
// open (airborne, taxiing, its engine running) has its command cleared, so it closes by itself.  It only moves a panel after its
// command changed (or to close a blocked one), so a position set by hand in DevMode stays where it was put.
// v1.99Q (the author 2026-11-24: "cowl opening animation is extremely choppy"): the ramp ran inside the systems host's 10 Hz block, so the
//   panels moved in 10 Hz steps (a cowl door ~1.2 deg a step).  Now update() (10 Hz) only reads the commands / blocks, fast() ramps the
//   moving panels every gauge frame and writes each panel's rate (clip frames / s, 0 when it stops) to <pos>_V and the sim time of the
//   write to L:DO328_MX_T; the Exterior.xml animation code extrapolates pos + rate x (sim time - T) (capped 0.3 s) so the panels move
//   every rendered frame even with a low glass-cockpit refresh (the v1.99F wing-flex method).
import { MX_LIST, mxBlock } from '../shared/Mx';
import { num, setL } from '../shared/SimUtil';

export const MX_T = 'L:DO328_MX_T';
export const mxRateVar = (pos: string): string => pos + '_V';

export class MxLogic {
  private last: number[] = MX_LIST.map(() => -1);
  private moving: boolean[] = MX_LIST.map(() => false);
  private tgt: number[] = MX_LIST.map(() => 0);
  private rate: number[] = MX_LIST.map(() => 0);
  private prevT = -1;
  /** blocked reasons last frame (bench / EFB toast) */
  public block: string[] = MX_LIST.map(() => '');

  /** 10 Hz: commands and blocks (which panels move, and where to) */
  public update(_now: number): void {
    MX_LIST.forEach((d, i) => {
      let cmd = num(d.cmd) > 0.5 ? 1 : 0;
      const why = mxBlock(d); this.block[i] = why;
      const pos = Math.max(0, Math.min(100, num(d.pos) || 0));
      if (why && cmd) { setL(d.cmd, 0); cmd = 0; }
      if (this.last[i] < 0) { this.last[i] = cmd; if (pos > 0.5 && !cmd && why) { this.moving[i] = true; } }
      if (cmd !== this.last[i]) { this.last[i] = cmd; this.moving[i] = true; }
      if (why && pos > 0) { this.moving[i] = true; }
      this.tgt[i] = cmd * 100;
    });
  }

  /** v1.99Q: every gauge frame - ramps the moving panels and publishes their rates for the model's extrapolation */
  public fast(now: number): void {
    const dt = this.prevT < 0 ? 0 : Math.min(0.5, Math.max(0, (now - this.prevT) / 1000)); this.prevT = now;
    let wrote = false;
    MX_LIST.forEach((d, i) => {
      if (!this.moving[i]) {
        if (this.rate[i] !== 0) { this.rate[i] = 0; setL(mxRateVar(d.pos), 0); wrote = true; }
        return;
      }
      const pos = Math.max(0, Math.min(100, num(d.pos) || 0));
      const tgt = this.tgt[i], step = 100 * dt / d.secs;
      const np = pos < tgt ? Math.min(tgt, pos + step) : Math.max(tgt, pos - step);
      if (np !== pos) { setL(d.pos, Math.round(np * 1000) / 1000); }
      const r = np === tgt ? 0 : (tgt > np ? 100 : -100) / d.secs;
      if (np === tgt) { this.moving[i] = false; }
      if (r !== this.rate[i]) { this.rate[i] = r; setL(mxRateVar(d.pos), r); }
      wrote = true;
    });
    if (wrote) { setL(MX_T, num('E:SIMULATION TIME', 'seconds')); }
  }
}
