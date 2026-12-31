/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET wing flex (v1.10, 2026-10-23, exterior plan step 2b).  the author: 'small amount of wing flex' - 'You'd probably know better than
// me on what it should look like, probably only noticeable in turbulence'.  The exterior model's clips wing_flex_l / wing_flex_r
// (msfs_export.py FLEX: frame 50 = the wing as modelled = on the ground with half fuel, 0 / 100 = tip -/+ 0.40 m; the static wing,
// nacelles, flaps and spoilers are skinned to spanwise joints, ailerons / cowl doors / fans ride on follower nodes) are driven from
// here rather than by the sim's WING FLEX PCT (MSFS 2024 developer reports: left and right uneven, index 2 broken).
//   target tip deflection  d* = K g (lift - nz W_wm + W_wm_ref)                                          [m]
//     lift      in flight nz W;  on the ground lambda W, lambda = (IAS / 120 kt)^2 clamped 0..1 (lift builds on the take-off roll)
//     W_wm      wing-carried mass: structure 1500 kg + engines with nacelles 1200 kg + all the fuel (wing tanks)      (ESTIMATED)
//     W_wm_ref  the same with 1700 kg of fuel (= the modelled shape)
//     K         0.15 m / 13200 kg: tip +15 cm from the ground shape to 1 g cruise at 13.5 t with 2 t of fuel - ESTIMATED (root strain
//               of an aluminium wing at 1 g ~80 MPa over a ~0.35 m deep box; tip = root curvature x L^2 / 4)
//     g         L:DO328_WFLEX_GAIN (default 1 when unset / 0; dev / EFB tuning)
//   dynamics  first bending mode 2.5 Hz, 12 % damping (ESTIMATED): bumps make the tips ring briefly; sub-stepped at <= 4 ms; a gap
//             of more than 0.5 s (pause, slew, load) snaps to the target
//   output    L:DO328_WFLEX_L / _R = clip frame 50 + 50 d / 0.40, 0.01..100 (both wings the same for now); L:DO328_WFLEX_D_MM = d (mm)
//   reference model blender/tools/wtn/cloud/flex/flex_model.py (same constants)
// v1.99F (the author 2026-11-19: 'make that animation as smooth and fluid as possible'): it ran inside the systems host's 10 Hz block, so the
//   clip frame moved in 10 Hz steps while the sim draws 30-60+ fps (stair-stepped tips, most visible when they ring).  Now:
//   - runs every gauge frame (SystemsHost fast path, as the pusher / NWS);
//   - writes the clip rate L:DO328_WFLEX_V (frames / s) and the sim time of the write L:DO328_WFLEX_T; the Exterior.xml flex code
//     extrapolates frame + rate x (sim time - T) (capped 0.15 s) so the wing moves every rendered frame even when the glass-cockpit refresh
//     setting slows the gauges down;
//   - G FORCE through a 60 ms low-pass (single-frame spikes no longer kick the bending mode) and the air / ground lift terms cross-faded
//     over 0.3 s at touchdown / lift-off (no instantaneous target step), the airborne nz held on the ground (touchdown bends the tips down).  Dynamics (2.5 Hz, 12 %) and the static targets unchanged.
import { WFLEX } from '../shared/LVars';
import { clamp, num, setL } from '../shared/SimUtil';

const K_M_PER_KG = 0.15 / 13200, W_STRUCT = 1500, W_ENG = 1200, FUEL_REF = 1700, V_LIFT = 120;
const F_HZ = 2.5, ZETA = 0.12, D_MAX = 0.40, KG_PER_LB = 0.45359237;
const NZ_TAU = 0.06, GND_FADE = 0.3, X_CAP = 0.15;                     // v1.99F: s

export const WFLEX_X_CAP = X_CAP;

export class WingFlexLogic {
  private d = 0;
  private v = 0;
  private last = 0;
  private nzF = 1;
  private gb = -1;                                  // v1.99F: ground blend 0 air .. 1 ground (-1 = not started)
  private nzAir = 1;                                // v1.99F: load factor carried by lift - held at its airborne value on the ground

  /** target tip deflection (m) - same formula as flex_model.target */
  public static target(nz: number, wKg: number, fuelKg: number, onGround: boolean, iasKt: number, gain = 1): number {
    const wm = W_STRUCT + W_ENG + fuelKg, wmRef = W_STRUCT + W_ENG + FUEL_REF;
    const lift = onGround ? Math.min(1, Math.pow(Math.max(0, iasKt) / V_LIFT, 2)) * wKg : nz * wKg;
    return gain * K_M_PER_KG * (lift - nz * wm + wmRef);
  }

  public update(now: number): void {
    const gRaw = num(WFLEX.GAIN); const gain = gRaw > 0 ? gRaw : 1;
    const nz = num('A:G FORCE', 'GForce');
    const wKg = num('A:TOTAL WEIGHT', 'pounds') * KG_PER_LB;
    const fuelKg = num('A:FUEL TOTAL QUANTITY WEIGHT', 'pounds') * KG_PER_LB;
    const gnd = num('A:SIM ON GROUND', 'bool') > 0.5;
    const ias = num('A:AIRSPEED INDICATED', 'knots');
    const dt = this.last ? (now - this.last) / 1000 : 1; this.last = now;
    if (!(dt > 0)) { return; }
    const nzIn = isFinite(nz) ? clamp(nz, -2, 5) : 1, snap = dt > 0.5 || !isFinite(this.d) || this.gb < 0;
    if (snap) { this.nzF = nzIn; this.nzAir = nzIn; this.gb = gnd ? 1 : 0; } else {
      this.nzF += (nzIn - this.nzF) * (1 - Math.exp(-dt / NZ_TAU));
      this.gb = clamp(this.gb + (gnd ? 1 : -1) * dt / GND_FADE, 0, 1);
    }
    // lift: in the air nz W, on the ground lambda W (target()); across touchdown / lift-off the two are cross-faded, and the airborne nz is
    // held while on the ground - the touchdown load comes through the gear, so it bends the wing DOWN through the wing-mass term only
    if (!gnd) { this.nzAir = this.nzF; }
    const wm = W_STRUCT + W_ENG + fuelKg, wmRef = W_STRUCT + W_ENG + FUEL_REF, lam = Math.min(1, Math.pow(Math.max(0, ias) / V_LIFT, 2));
    const lift = (1 - this.gb) * this.nzAir * wKg + this.gb * lam * wKg;
    const dStar = gain * K_M_PER_KG * (lift - this.nzF * wm + wmRef);
    if (snap) { this.d = dStar; this.v = 0; } else {
      const w = 2 * Math.PI * F_HZ, n = Math.max(1, Math.ceil(dt / 0.004)), h = dt / n;
      for (let i = 0; i < n; i++) { const a = w * w * (dStar - this.d) - 2 * ZETA * w * this.v; this.v += a * h; this.d += this.v * h; }
    }
    const f = clamp(50 + 50 * this.d / D_MAX, 0.01, 100);          // >= 0.01: the XML reads 0 as 'not written yet' (straight wing)
    const fv = f > 0.01 && f < 100 ? 50 * this.v / D_MAX : 0;     // clip frames / s (0 at the clamps)
    setL(WFLEX.L, f); setL(WFLEX.R, f); setL(WFLEX.D_MM, Math.round(this.d * 1000));
    setL(WFLEX.V, fv); setL(WFLEX.T, num('E:SIMULATION TIME', 'seconds'));
  }
}
