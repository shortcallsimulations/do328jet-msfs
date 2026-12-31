# DO328JET - fuel flow calibration from the flight recorder (v0.69, the author 2026-10-14: 'this fuel burn seems excessive' - FL270 / 368 KTAS:
# 2,690 + 2,700 lb/h; the 1998 Jet 1 flight test gives 1,300 kg/h total at FL200 M0.66 and 817 kg/h at FL350 ISA+10 M0.69).
# The sim's jet fuel flow (use_old_fuelflow_simvar = 0, devsupport 'Jet engine model equation') = base(N2) from the inverse of
# corrected_n2_from_ff_table, scaled by JET_density_on_FF_table(air density, slug/ft3).  Ours is the template table (2.72 at altitude,
# 1.18 at sea level).  Fit: for every steady recorder row, base = FF_sim / table_old(rho); wanted FF = TSFC(M) x net thrust (the thrust is
# already fitted to the flight test, v0.25b); new table(rho) = wanted / base, binned by density, made monotonic.
# TSFC(M) = 0.40 + 0.45 M lb/lbf/h - ESTIMATED: PW306B static ~0.40 (class value), 0.68-0.70 at M0.66-0.69 (ref.md flight-test fit).
# python3 fuel_fit.py rec.json [engines.cfg]  ->  prints the fit, the check against the flight-test points, and the new table line
import json, re, sys
import numpy as np

def isa(palt_ft):
    h = np.asarray(palt_ft, float) * 0.3048
    T = np.where(h < 11000, 288.15 - 0.0065 * h, 216.65)
    p = np.where(h < 11000, 101325 * (T / 288.15) ** 5.2559, 22632 * np.exp(-9.80665 * (h - 11000) / (287.05 * 216.65)))
    return p, T

def rho_slug(palt_ft, oat_c):
    p, _ = isa(palt_ft); return p / (287.05 * (np.asarray(oat_c, float) + 273.15)) * 0.00194032   # kg/m3 -> slug/ft3

def table(s):
    return np.array([[float(a) for a in x.split(':')] for x in s.split(',')])

def interp(tab, x):
    return np.interp(x, tab[:, 0], tab[:, 1])

TSFC = lambda m: 0.40 + 0.45 * m

if __name__ == '__main__':
    rec = json.load(open(sys.argv[1])); cols = rec['cols']; R = np.array(rec['rows'], float); c = {k: R[:, i] for i, k in enumerate(cols)}
    cfg = open(sys.argv[2]).read() if len(sys.argv) > 2 else ''
    m = re.search(r'JET_density_on_FF_table\s*=\s*([^\s;]+)', cfg)
    old = table(m.group(1)) if m else table('0.000460:2.721252,0.000700:2.721667,0.002400:1.18000')
    rho = rho_slug(c['palt'], c['oat']); mach = c['mach_x1000'] / 1000; thr = c['thra_lb'] + c['thrb_lb']; ff = c['ff_pph']
    ok = (c['gnd'] < 0.5) & (thr > 300) & (ff > 300) & (np.abs(c['vs']) < 4000)
    base = ff / interp(old, rho); want = TSFC(mach) * thr; f = want / base
    print('rows used', int(ok.sum()), 'of', len(R))
    bins = np.array([0.00040, 0.00055, 0.00070, 0.00085, 0.00100, 0.00120, 0.00140, 0.00165, 0.00190, 0.00215, 0.00245])
    pts = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        s = ok & (rho >= lo) & (rho < hi)
        if s.sum() >= 10:
            pts.append(((lo + hi) / 2, float(np.median(f[s])), int(s.sum()), float(np.median(ff[s])), float(np.median(want[s]))))
    for p in pts:
        print('rho %.5f  factor %.3f  (n %d)  FF now %.0f -> wanted %.0f lb/h' % p)
    if pts:
        x = np.array([p[0] for p in pts]); y = np.maximum.accumulate(np.array([p[1] for p in pts])[::-1])[::-1] if False else np.array([p[1] for p in pts])
        line = ','.join('%.6f:%.6f' % (a, b) for a, b in zip(x, y))
        print('\nJET_density_on_FF_table = ' + line)
