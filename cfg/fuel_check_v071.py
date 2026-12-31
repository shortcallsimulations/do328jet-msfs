# DO328JET - v0.71 fuel flow check against the 328JET standard / long range cruise table (operator cruise data the author found 2026-10-16:
# ISA, no wind, 15,500 kg; standard cruise FL350 TAS 369 kt 740 kg/h, FL300 377 / 870, FL250 385 / 1,030, FL200 362 / 1,040; corrections
# per -1,000 ft +30 kg/h, per -500 kg -10 / -7 / -4 / -3 kg/h (FL350 / 300 / 250 / 200), per +-5 C ISA +-15 kg/h; long range cruise
# 15,000 kg 710 kg/h at all altitudes, -20 kg/h per -500 kg, FL350 TAS 344).  Level points of the KDAB flight 2026-10-16 (v0.70 tables).
# The table's mass is 'TOW 15.500' - taken here as the cruise mass (conservative: a take-off mass would make the targets ~1-2 % lower).
#   python fuel_check_v071.py      (reads flighttest/ftrec_20261016.json, run in the repo root)
import json, numpy as np
d = json.load(open('flighttest/ftrec_20261016.json')); C = d['cols']; R = np.array(d['rows'], float); col = lambda k: R[:, C.index(k)]
t, palt, vs, bank, ias = col('t'), col('palt'), col('vs'), col('bank'), col('ias')
m, ff, wt, oat, gnd, tas = col('mach_x1000') / 1000, col('ff_pph'), col('wt_lb') * 0.45359, col('oat'), col('gnd'), col('tas')
lvl = (np.abs(vs) < 150) & (np.abs(bank) < 3) & (gnd < 0.5) & (np.abs(np.gradient(ias, t)) < 0.05)
isa = lambda h: 15 - 1.98 * h / 1000 if h < 36089 else -56.5
STD = {35000: (369, 740, -10), 30000: (377, 870, -7), 25000: (385, 1030, -4), 20000: (362, 1040, -3)}
def point(lo, hi, mlo, mhi):
    q = lvl & (palt > lo) & (palt < hi) & (m >= mlo) & (m < mhi)
    return q.sum(), np.median(m[q]), np.median(tas[q]), np.median(ff[q]) * 0.45359, np.median(wt[q]), np.median(oat[q]) - isa(np.median(palt[q]))
n, M, TAS, FF, W, dT = point(34800, 35200, 0.62, 0.70)
tas0, ff0, dw = STD[35000]
tgt = ff0 + dw * (15500 - W) / 500 + 15 * dT / 5
print('FL350 standard cruise: flight M%.3f TAS %.0f, %.0f kg, ISA%+.1f: %.0f kg/h; table %.0f kg/h at that mass -> model/table %.3f' % (M, TAS, W, dT, FF, tgt, FF / tgt))
n, M, TAS, FF, W, dT = point(34800, 35200, 0.55, 0.62)
tgt = 710 - 20 * (15000 - W) / 500 + 10 * dT / 5
print('FL350 long range cruise (table TAS 344, M0.60): flight M%.3f TAS %.0f, %.0f kg: %.0f kg/h; table %.0f kg/h -> model/table %.3f' % (M, TAS, W, FF, tgt, FF / tgt))
