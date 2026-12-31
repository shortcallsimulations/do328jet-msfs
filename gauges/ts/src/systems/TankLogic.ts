/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET fuel tanks (v0.51 fuel pass): the sim keeps one tank per wing (legacy [FUEL] LEFT / RIGHT MAIN); this module splits each wing
// into its feeder / outer / inner tanks (F-FU p20 capacities) and keeps that split as state, so the FUEL page, FEED TANK LOW and the
// refuel panel see real tank levels.  Spec sys/ref/fuel_spec.md §2.
//   fill       fuel enters the inner tank and runs outboard through the flapper valves (inner -> outer -> feeder), so a fill tops up the
//              feeder first, then the outer, then the inner tank (anhedral: outboard is lower) - INFERRED order (§9).
//   burn       the engine (and the APU, by suction) draws from its feeder; the jet transfer pumps refill it from the inner tank first,
//              then the outer (F-FU p16 sequence) while a booster pump of that side runs (jet booster on motive flow or the ELPMP) -
//              TRANSFER_LB_H INFERRED.  With no booster pump running (engine off, ELPMP off) the feeder is not refilled: a long APU run
//              with the ELPMPs off empties the feeders (T-FU p29).
//   sync       the sim's wing quantity is the truth for the total: any change we did not make (burn, the sim fuel dialog, W&B Apply) is
//              taken from the feeder (burn) or added by the fill rule.  add() / take() change our split and write the sim tank.
//   calc       v0.54: the calculated quantity moved to FqLogic (fuel quantity gauging) - this module is the fuel itself, not its gauging.
import { FUEL } from '../shared/LVars';
import { TANK_GAL, TRANSFER_LB_H, WING_GAL } from '../shared/Fuel';

const num = (n: string, u = 'number'): number => (SimVar.GetSimVarValue(n, u) as number) || 0;
export type SideKey = 'L' | 'R';
export interface Wing { feed: number; outer: number; inner: number }   // lb
const SIM = { L: 'FUEL TANK LEFT MAIN QUANTITY', R: 'FUEL TANK RIGHT MAIN QUANTITY' } as const;

export class TankLogic {
  public readonly w: Record<SideKey, Wing> = { L: { feed: 0, outer: 0, inner: 0 }, R: { feed: 0, outer: 0, inner: 0 } };
  private exp: Record<SideKey, number> = { L: NaN, R: NaN };   // sim wing quantity (gal) we expect after our own writes
  public lbGal = 6.7;

  public cap(): Wing { const g = this.lbGal; return { feed: TANK_GAL.feed * g, outer: TANK_GAL.outer * g, inner: TANK_GAL.inner * g }; }
  public total(s: SideKey): number { const w = this.w[s]; return w.feed + w.outer + w.inner; }
  public wingCap(): number { return WING_GAL * this.lbGal; }

  /** fill rule: feeder, then outer, then inner */
  private fill(s: SideKey, lb: number): number {
    const w = this.w[s], c = this.cap(); let left = lb;
    for (const k of ['feed', 'outer', 'inner'] as (keyof Wing)[]) { const a = Math.min(left, c[k] - w[k]); if (a > 0) { w[k] += a; left -= a; } }
    return lb - left;
  }
  /** drain in the given order */
  private drain(s: SideKey, lb: number, order: (keyof Wing)[]): number {
    const w = this.w[s]; let left = lb;
    for (const k of order) { const a = Math.min(left, w[k]); if (a > 0) { w[k] -= a; left -= a; } }
    return lb - left;
  }
  private write(s: SideKey): void {
    const g = this.total(s) / this.lbGal; this.exp[s] = g;
    SimVar.SetSimVarValue(SIM[s], 'gallons', g);
  }
  /** refuel into a wing (fill rule); returns lb actually added */
  public add(s: SideKey, lb: number): number { const a = this.fill(s, lb); if (a > 0) { this.write(s); } return a; }
  /** take fuel out of a wing: 'defuel' = inner, outer, feeder (F-FU p16); 'feed' = feeder first (ELPMP / engine side) */
  public take(s: SideKey, lb: number, how: 'defuel' | 'feed'): number {
    const a = this.drain(s, lb, how === 'defuel' ? ['inner', 'outer', 'feed'] : ['feed', 'outer', 'inner']);
    if (a > 0) { this.write(s); } return a;
  }

  /** ~10 Hz: absorb the sim's own changes, run the transfer pumps, publish the tank quantities */
  public update(dt: number): void {
    const v = num('FUEL WEIGHT PER GALLON', 'pounds'); this.lbGal = v > 5 ? v : 6.7;
    for (const s of ['L', 'R'] as SideKey[]) {
      const g = num(SIM[s], 'gallons');
      if (isNaN(this.exp[s])) { this.w[s] = { feed: 0, outer: 0, inner: 0 }; this.fill(s, g * this.lbGal); this.exp[s] = g; }
      const d = (g - this.exp[s]) * this.lbGal;
      if (d > 0.05) { this.fill(s, d); } else if (d < -0.0005) { this.drain(s, -d, ['feed', 'outer', 'inner']); }
      this.exp[s] = g;
      // jet transfer pumps refill the feeder while a booster pump of this side runs (motive flow)
      const boost = num(s === 'L' ? FUEL.JET_P_L : FUEL.JET_P_R) > 8.5 || num(s === 'L' ? FUEL.ELPMP_L : FUEL.ELPMP_R) > 0.5;
      const w = this.w[s], c = this.cap();
      if (boost && w.feed < c.feed) {
        const want = Math.min(c.feed - w.feed, TRANSFER_LB_H / 3600 * dt);
        const got = this.drain(s, want, ['inner', 'outer']); w.feed += got;
      }
    }
    const L = this.w.L, R = this.w.R;
    setL(FUEL.Q_FEED_L, L.feed); setL(FUEL.Q_OUTER_L, L.outer); setL(FUEL.Q_INNER_L, L.inner);
    setL(FUEL.Q_FEED_R, R.feed); setL(FUEL.Q_OUTER_R, R.outer); setL(FUEL.Q_INNER_R, R.inner);
  }
}
const setL = (n: string, v: number): void => { SimVar.SetSimVarValue(n, 'number', Math.round(v * 10) / 10); };
