# camera solve for the author's in-flight cockpit photo (gs_flight.jpg, 2576 x 1761): DU screen-aperture corners (154.9 x 177.8 mm, centre
# 12.9 mm above the bezel centre, v0.37) of MFD L / EICAS / MFD R + the CDU window (off-plane).  Glareshield not used.
import numpy as np, json, math, sys
from scipy.optimize import least_squares
sys.path.insert(0, '../wide')
import camlib
camlib.W, camlib.H = 2576, 1761; camlib.pp = np.array([2576/2, 1761/2])
from camlib import rot, P
def proj(p, x):
    C = x[:3]; R = rot(*x[3:6]); f = x[6]; k1 = x[7]
    q = R @ (np.array(p)-C); u = f*q[:2]/q[2]; r2 = (u**2).sum()
    return camlib.pp + u*(1+k1*r2)
aw, at, ab, d = 0.07745, 0.0129+0.0889, 0.0129-0.0889, -0.004
def ap(u, pts):
    m = {'TL': (u+aw, at), 'TR': (u-aw, at), 'BL': (u+aw, ab), 'BR': (u-aw, ab)}
    return [(P(*m[k], d), v) for k, v in pts.items()]
PANEL = (ap(0.2725, {'TL': (892.7, 889.5), 'TR': (1071.7, 889.0), 'BL': (891.7, 1093.3), 'BR': (1071.7, 1093.3)}) +
         ap(0.0, {'TL': (1211.7, 893.3), 'TR': (1390.0, 893.3), 'BL': (1211.7, 1098.3), 'BR': (1390.0, 1098.3)}) +
         ap(-0.2725, {'TL': (1533.3, 895.0), 'TR': (1711.7, 895.0), 'BL': (1533.3, 1100.0), 'BR': (1711.7, 1100.0)}))
PED = [((0.0564, 3.2225, 2.3877), (1226, 1194)), ((-0.0527, 3.2225, 2.3877), (1360, 1194)),
       ((0.0564, 3.2864, 2.3416), (1226, 1270)), ((-0.0527, 3.2864, 2.3416), (1360, 1270))]
OBS = PANEL+PED
def res(x): return np.concatenate([proj(p, x)-np.array(o) for p, o in OBS])
best = None
for y0 in (4.0, 4.4, 4.8):
    for z0 in (2.8, 3.2):
        for f0 in (900, 1400, 2000):
            x0 = np.array([0.0, y0, z0, 0.0, -0.3, 0.0, f0, 0.0])
            r = least_squares(res, x0, bounds=([-0.5, 3.4, 2.3, -0.6, -1.2, -0.3, 300, -1e-7], [0.5, 7.0, 4.0, 0.6, 0.6, 0.3, 6000, 1e-7]))
            if best is None or r.cost < best.cost: best = r
x = best.x
print('C', np.round(x[:3], 4), 'ang', np.round(np.degrees(x[3:6]), 2), 'f', round(x[6], 1), 'k1', x[7], 'rms', round(math.sqrt(2*best.cost/len(OBS)), 2))
for p, o in OBS: print('  ', np.round(proj(p, x), 1), o, np.round(proj(p, x)-np.array(o), 1))
json.dump(dict(R=rot(*x[3:6]).tolist(), C=x[:3].tolist(), f=float(x[6]), k1=float(x[7]), W=2576, H=1761), open('cam_flight.json', 'w'))
