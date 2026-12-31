# camera A from the windshield edges only, then the panel / glareshield offset that best fits the DU features
import numpy as np, json, math, sys
from scipy.optimize import least_squares
exec(open('/tmp/claude-0/uhq/solveA4.py').read().split("best = None")[0].replace("USE_WS = '--ws' in sys.argv", "USE_WS = True"))
def res_ws(c):
    r = []
    for k in ('Lout', 'Ltop', 'Rtop'):
        mp = proj(wmod[k], c); d = np.sqrt(((wobs[k][:, None, :]-mp[None, :, :])**2).sum(2)).min(1); r.append(d/np.sqrt(len(d)/30.0))
    return np.concatenate(r)
best = None
for y0 in (4.2, 4.6, 5.0):
    for f0 in (1500, 2200, 3000):
        for k0 in (-0.05, 0.05):
            c0 = np.array([0.0, y0, 3.0, 0.0, -0.3, 0.0, f0, k0])
            r = least_squares(res_ws, c0, bounds=([-0.4, 3.6, 2.2, -0.6, -0.9, -0.3, 600, -0.6], [0.4, 7, 3.8, 0.6, 0.6, 0.3, 9000, 0.6]))
            if best is None or r.cost < best.cost: best = r
cw = best.x; print('WS-only cam', np.round(cw[:3], 4), np.round(np.degrees(cw[3:6]), 2), 'f', round(cw[6], 1), 'k1', round(cw[7], 4), 'rms', round(float(np.sqrt(np.mean(best.fun**2))), 2))
# fix that camera; solve panel offset (dsta, dwl) + scale-free DU u positions
def res_p(p):
    dS, dW = p[:2]; x = np.concatenate([cw, [p[2], 0.0, -p[2], 0.0, p[3], 0.0, -p[3], 0.0], [0.0, 0.0, 0.306]])
    cam, M = model(x); r = []
    for n in names:
        for cn in ('tl', 'tr', 'bl', 'br'):
            if cn in S[n]: r.append(proj(M['ap_'+n][cn]+np.array([0, dS, dW]), cam)[0]-np.array(S[n][cn]))
    return np.concatenate(r)
rp = least_squares(res_p, np.array([0.0, 0.0, 0.27, 0.46]))
print('panel offset needed: dSTA %+.4f dWL %+.4f  MFD %.4f PFD %.4f  rms %.2f px' % (*rp.x, float(np.sqrt(np.mean(rp.fun**2)*2))))
