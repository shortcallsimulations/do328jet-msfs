import json, sys, numpy as np
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
d = json.load(open(sys.argv[1])); Y = np.array(d['Y']); X = np.array(d['X']); Z = np.array(d['Z'])
C = g.SW_C
for s in (3.70, 3.85, 3.95, 4.10, 4.25):
    i = int(np.argmin(abs(Y-s))); x = X[i]; z = Z[i]
    sel = (z > 2.45) & (z < 3.45) & (x > 0.3)
    xs, zs = x[sel], z[sel]; o = np.argsort(-zs); xs, zs = xs[o], zs[o]
    d1 = np.diff(np.c_[xs, zs], axis=0); ang = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0])); turn = np.degrees(np.diff(ang))
    wb = C[0][1]+(s-C[0][0])*(C[3][1]-C[0][1])/(C[3][0]-C[0][0]); wt = C[1][1]+(s-C[1][0])*(C[2][1]-C[1][1])/(C[2][0]-C[1][0])
    zm = 0.5*(zs[1:-1]+zs[2:])
    inwin = (zm > wb) & (zm < wt)
    xb = np.interp(-wb, -zs, xs); xt = np.interp(-wt, -zs, xs); ww = np.linspace(wb, wt, 21); xx = np.interp(-ww, -zs, xs); ch = xb+(xt-xb)*(ww-wb)/(wt-wb)
    print('STA %.2f  turn in window min/max %+.2f/%+.2f deg  concave segs %d | sag %+.1f mm | turn just above top %s' % (Y[i], turn[inwin].min(), turn[inwin].max(), int((turn[inwin] > 0.05).sum()), (xx-ch).max()*1000 if abs((xx-ch).max()) > abs((xx-ch).min()) else (xx-ch).min()*1000, np.round(turn[(zm > wt) & (zm < wt+0.12)], 1)))
