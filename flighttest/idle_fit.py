# v0.26b: flight idle (FADEC N2 65 %) - refit the low-N1 rows of the thrust table so the in-flight idle thrust at descent / deceleration
# Mach stays what v0.25b fitted (article idle deceleration 2:20), check against the 2026-10-08c recording.
import json, math, re, sys
sys.path.insert(0, '.')
from model import atm, eas2tas, mach, S, g
ST = 6050 * 4.44822
# v0.26a table (as flown 2026-10-08c)
TAB = ('0:0:0.38:0.64,10:0.005:0:0,19.9366:0.031479:0:0,25:0.047394:0.005:0,30:0.06344:0.015:0,35:0.08748:0.03:0.01,40:0.122863:0.055:0.03,'
       '45:0.155589:0.085:0.06,50:0.20083:0.13:0.11,55:0.231506:0.1968:0.1528,60:0.260552:0.2215:0.172,65:0.302601:0.2572:0.1997,'
       '70:0.346433:0.2945:0.2286,75:0.407153:0.3461:0.2687,80:0.476186:0.4048:0.3143,85:0.58171:0.4945:0.3839,90:0.7:0.595:0.462,'
       '95:0.824625:0.7009:0.5168,100:1:0.85:0.5933,102:1.09572:0.9314:0.6355,105:1.15981:0.9858:0.6495')
def parse(t):
    rows = [list(map(float, r.split(':'))) for r in t.split(',')]
    return rows[0][1:], rows[1:]
MC, CUR = parse(TAB)
def tab(T, n1, M):
    n = [r[0] for r in T]; n1 = min(max(n1, 0), n[-1])
    j = 0
    while j < len(n) - 2 and n1 > n[j + 1]: j += 1
    f = (n1 - n[j]) / (n[j + 1] - n[j]); row = [T[j][c + 1] * (1 - f) + T[j + 1][c + 1] * f for c in range(3)]
    M = min(max(M, 0), 0.64)
    if M <= 0.38: return row[0] + (row[1] - row[0]) * M / 0.38
    return row[1] + (row[2] - row[1]) * (M - 0.38) / 0.26
def thr1(T, N1, h, M):        # one engine, N
    p, Tk, rho = atm(h); th = Tk / 288.15 * (1 + 0.2 * M * M); dt2 = p / 101325 * (1 + 0.2 * M * M) ** 3.5
    return ST * tab(T, N1 / math.sqrt(th), M) * dt2
# ---- validate the model on the recording (one engine, in flight, steady N1)
d = json.load(open('ftrec_20261008c.json')); C = d['cols']; ix = {c: i for i, c in enumerate(C)}
err = []
for r in d['rows']:
    if r[ix['gnd']] or r[ix['ias']] < 90: continue
    pr = thr1(CUR, r[ix['n1a']], r[ix['palt']], r[ix['mach_x1000']] / 1000) / 4.44822
    err.append((r[ix['n1a']], r[ix['thra_lb']], pr))
import statistics
for lo, hi in ((20, 30), (30, 40), (40, 60), (60, 80), (80, 101)):
    e = [(a, b, c) for a, b, c in err if lo <= a < hi]
    if e: print(f'N1 {lo}-{hi}: n {len(e)}  rec {statistics.mean(x[1] for x in e):7.0f} lb  model {statistics.mean(x[2] for x in e):7.0f} lb')
# ---- flight-idle N1 from N2 65 % (recording: N2 bins)
bins = {}
for r in d['rows']:
    if r[ix['gnd']]: continue
    n2 = r[ix['n2a_x10']] / 10
    if 64 <= n2 < 66.5: bins.setdefault('fi', []).append(r[ix['n1a']])
    if 55 <= n2 < 57: bins.setdefault('old', []).append(r[ix['n1a']])
N1_FI = statistics.mean(bins['fi']); N1_OLD = statistics.mean(bins['old'])
print(f'flight idle N1 {N1_FI:.1f} (N2 65), old sim idle N1 {N1_OLD:.1f} (N2 55-57)')
def with_rows(newrows):
    T = [list(r) for r in CUR]
    for r in T:
        if r[0] in newrows: r[2], r[3] = newrows[r[0]]
    return T
NEW = with_rows({30: (0.002, 0.0), 35: (0.003, 0.0), 40: (0.006, 0.0), 45: (0.04, 0.015), 50: (0.11, 0.08)})
print('\nidle thrust per engine (lb): Mach / alt : v0.26a (old idle N1) | flight idle N1, v0.26a table | flight idle N1, v0.26b table')
for h, M in ((15000, 0.25), (15000, 0.35), (15000, 0.45), (15000, 0.55), (25000, 0.6), (3000, 0.17), (1500, 0.165)):
    print(f'  M {M:.2f} {h:6d} ft: {thr1(CUR, N1_OLD, h, M) / 4.448:6.0f} | {thr1(CUR, N1_FI, h, M) / 4.448:6.0f} | {thr1(NEW, N1_FI, h, M) / 4.448:6.0f}')
# ---- idle deceleration 300 -> 135 KIAS at 15,000 ft, 23,800 lb (CD0 0.028, k 0.036 = v0.25b)
CD0, K = 0.028, 0.036; m = 23800 * 0.4536
def decel(T, N1, h=15000, v0=300, v1=135, dt=0.25):
    p, Tk, rho = atm(h); v = eas2tas(v0 * 0.514444, rho); vend = eas2tas(v1 * 0.514444, rho); t = 0
    while v > vend:
        M = mach(v, Tk); q = 0.5 * rho * v * v; CL = m * g / (q * S); D = q * S * (CD0 + K * CL * CL)
        v += (2 * thr1(T, N1, h, M) - D) / m * dt; t += dt
    return t
for nm, T, N1 in (('v0.26a, sim idle', CUR, N1_OLD), ('flight idle, old table', CUR, N1_FI), ('flight idle, v0.26b table', NEW, N1_FI)):
    t = decel(T, N1); print(f'decel 300->135 KIAS 15,000 ft, {nm}: {int(t // 60)}:{int(t % 60):02d} (article 2:20)')
print('\nTHRUST_TAB v0.26b:')
print(','.join(['0:0:0.38:0.64'] + [':'.join(('%g' % x) for x in r) for r in NEW]))
