// DO328JET - LNAV bank reference lead for the sim's bank hold (v0.35, 2026-10-09).
// The FGC (ApLogic) flies LNAV through the sim's bank hold: AUTOPILOT BANK HOLD REF = the FMS roll command, rate limited (3 / 5.5
// deg/s, POM 7-20).  RNP test log (flighttest/rnplog_20261009.json, 460 s on the KGUC RNAV 24 RF legs): the sim's bank follows the
// reference like a 2nd-order lag, wn 0.45 rad/s, zeta 0.6 (fit rms 0.8 deg) - about 3 s behind on a 3 deg/s ramp, then a 3 deg
// overshoot - so the roll steering oscillated (+-2 deg, ~22 s) and the RF entries ran wide.  The real FGC's servo loop tracks its
// roll command closely; the sim's bank hold is the stand-in, so the reference sent to it leads the wanted bank:
//   ref = bank + clamp(TFF x d(bank)/dt + K x (bank - simBank), +-LEAD_CAP), then clamped to the bank limit + 3 deg.
// On the fitted model the bank tracking error drops from 4.2 to 1.7 deg rms (max 10.5 -> 6.6), max roll rate 4.5 deg/s.
// TFF / K: ESTIMATED from that fit - L:DO328_AP_BANK_FF / L:DO328_AP_BANK_K override them when non-zero (negative = 0) for sim tuning.
export const BANK_LEAD = { TFF: 2.5, K: 0.5, CAP: 8 } as const;

export function bankLead(bank: number, prevBank: number, dt: number, simBank: number, lim: number, tff: number = BANK_LEAD.TFF, k: number = BANK_LEAD.K): number {
  const rate = dt > 1e-3 ? (bank - prevBank) / dt : 0;
  const lead = Math.max(-BANK_LEAD.CAP, Math.min(BANK_LEAD.CAP, tff * rate + k * (bank - simBank)));
  return Math.max(-lim - 3, Math.min(lim + 3, bank + lead));
}
/** override from an L:var value: 0 = the default, < 0 = off, > 0 = that value */
export function leadParam(v: number, def: number): number { return v > 0 ? v : v < 0 ? 0 : def; }
