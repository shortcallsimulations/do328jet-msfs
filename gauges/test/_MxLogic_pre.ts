/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - maintenance access panels (v0.56): engine cowls, oil access doors, belly service bays (shared/Mx.ts).  The EFB writes the
// command L:var; this ramps the position L:var (the model's animation driver) at the panel's travel time.  A panel that may not be
// open (airborne, taxiing, its engine running) has its command cleared, so it closes by itself.  It only moves a panel after its
// command changed (or to close a blocked one), so a position set by hand in DevMode stays where it was put.
import { MX_LIST, mxBlock } from '../ts/src/shared/Mx';
import { num, setL } from '../ts/src/shared/SimUtil';

export class MxLogicPre {
  private last: number[] = MX_LIST.map(() => -1);
  private moving: boolean[] = MX_LIST.map(() => false);
  private prevT = -1;
  /** blocked reasons last frame (bench / EFB toast) */
  public block: string[] = MX_LIST.map(() => '');

  public update(now: number): void {
    const dt = this.prevT < 0 ? 0 : Math.min(0.5, Math.max(0, (now - this.prevT) / 1000)); this.prevT = now;
    MX_LIST.forEach((d, i) => {
      let cmd = num(d.cmd) > 0.5 ? 1 : 0;
      const why = mxBlock(d); this.block[i] = why;
      const pos = Math.max(0, Math.min(100, num(d.pos) || 0));
      if (why && cmd) { setL(d.cmd, 0); cmd = 0; }
      if (this.last[i] < 0) { this.last[i] = cmd; if (pos > 0.5 && !cmd && why) { this.moving[i] = true; } }
      if (cmd !== this.last[i]) { this.last[i] = cmd; this.moving[i] = true; }
      if (why && pos > 0) { this.moving[i] = true; }
      if (!this.moving[i]) { return; }
      const tgt = cmd * 100, step = 100 * dt / d.secs;
      const np = pos < tgt ? Math.min(tgt, pos + step) : Math.max(tgt, pos - step);
      if (np !== pos) { setL(d.pos, Math.round(np * 1000) / 1000); }
      if (np === tgt) { this.moving[i] = false; }
    });
  }
}
