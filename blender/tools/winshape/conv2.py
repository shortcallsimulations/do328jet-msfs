import json, sys, numpy as np
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
C = g.SW_C
def prof(fn, s):
    d = json.load(open(fn)); Y = np.array(d['Y']); X = np.array(d['X']); Z = np.array(d['Z'])
    i = int(np.argmin(abs(Y-s))); x = X[i]; z = Z[i]
    sel = (z > 2.30) & (z < 3.60) & (x > 0.3); xs, zs = x[sel], z[sel]; o = np.argsort(-zs); xs, zs = xs[o], zs[o]
    d1 = np.diff(np.c_[xs, zs], axis=0); L = np.hypot(*d1.T); ang = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0])); turn = np.degrees(np.diff(ang))
    zm = zs[1:-1]; k = turn/ (0.5*(L[1:]+L[:-1]))   # deg per m
    return zm, turn, xs[1:-1], 0.5*(L[1:]+L[:-1])
for s in [float(a) for a in sys.argv[2:]]:
    wb = C[0][1]+(s-C[0][0])*(C[3][1]-C[0][1])/(C[3][0]-C[0][0]); wt = C[1][1]+(s-C[1][0])*(C[2][1]-C[1][1])/(C[2][0]-C[1][0])
    print('STA %.2f window WL %.3f..%.3f' % (s, wb, wt))
    zo, to, xo, Lo = prof('ref', s) if False else (None,)*4
    zm, t, x, L = prof(sys.argv[1], s)
    for a, b, c, l in zip(zm, t, x, L): print('  WL %.3f BL %.3f turn %+6.2f seg %.0f mm %s' % (a, c, b, l*1000, '<win' if wb < a < wt else ''))
