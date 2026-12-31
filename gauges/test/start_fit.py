# v1.99ST start timing check: every engine start in a flight recording (FtRecorder ftrec_*.json, columns n2a_x10 / n2b_x10, n1a / n1b,
# ff1 / ff2) against the target from the author's two 328JET start recordings (2026-11-25, engsnd/rec1: N2 from the N2-geared start tone,
# normalised to idle; start air -> 50 % of idle ~13.3 s, 90 % ~28.5 s, 98 % ~34 s - two starts averaged).
# Times are counted from the first N2 movement; the target assumes the real N2 starts moving ~1.5 s after the start air is heard (INFERRED).
#   python start_fit.py <ftrec.json> [more.json ...]
import json, sys
IDLE = 57.3                                      # sim ground idle N2 (engines.cfg low_idle_n2 57.5, settles 57.3)
TARGET = {0.5: 11.8, 0.6: 15.7, 0.7: 19.1, 0.8: 22.7, 0.9: 27.0, 0.95: 30.0, 0.98: 32.5}
def rows(j):
    if 'rows' in j: return j['cols'], j['rows']
    cols = j['cols']; out = []
    for s in j.get('segments', []): out += s.get('rows', [])
    return cols, out
def slope(tr, a, b):
    p = [(t, n) for t, n in tr if a <= n <= b]
    if len(p) < 3: return None
    return (p[-1][1] - p[0][1]) / max(1e-6, p[-1][0] - p[0][0])
for path in sys.argv[1:]:
    cols, rs = rows(json.load(open(path)))
    for e, n2c, n1c, ffc in (('LH', 'n2a_x10', 'n1a', 'ff1'), ('RH', 'n2b_x10', 'n1b', 'ff2')):
        if n2c not in cols: continue
        i2, it = cols.index(n2c), cols.index('t'); iff = cols.index(ffc) if ffc in cols else None
        k = 1
        while k < len(rs):
            if (rs[k - 1][i2] or 0) < 5 and (rs[k][i2] or 0) >= 5:                 # N2 through 0.5 % rising = a start
                t0 = rs[k][it]; tr = []; ff_on = None; j = k
                while j < len(rs) and rs[j][it] - t0 < 90:
                    n2 = (rs[j][i2] or 0) / 10; tr.append((rs[j][it] - t0, n2))
                    if ff_on is None and iff is not None and (rs[j][iff] or 0) > 50: ff_on = (round(rs[j][it] - t0, 1), n2)
                    j += 1
                res = {}
                for fr, tt in TARGET.items():
                    hit = next((t for t, n in tr if n >= fr * IDLE), None)
                    res[fr] = (None if hit is None else round(hit, 1), tt)
                print('%s %s start at t=%.1f s: fuel flow from %s; N2 slope 5-20 %% %.2f, 30-50 %% %.2f %%/s' %
                      (path.split('\\')[-1].split('/')[-1], e, t0, ff_on, slope(tr, 5, 20) or 0, slope(tr, 30, 50) or 0))
                for fr, (got, tt) in res.items():
                    print('   %3d %% of idle (%4.1f %% N2): %6s s   target %5.1f s   %s' % (fr * 100, fr * IDLE, got, tt,
                          '' if got is None else ('%+.1f s' % (got - tt))))
                k = j
            k += 1
