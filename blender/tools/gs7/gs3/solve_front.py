# DO328JET glareshield pass (2026-10-11): camera solve for the author's straight-on cockpit photo (gs_front.jpg, 2576 x 1932, no EXIF):
# DU bezel outer corners (panel plane, bezel 173.4 x 229.4 mm, MFD +-0.2725, PFD +-0.464) + CDU / RMU screen-window corners (off-plane).
# The glareshield is not used - it is what we test.
import numpy as np, json, math, sys
from scipy.optimize import least_squares
sys.path.insert(0, '../wide')
import camlib
camlib.W, camlib.H = 2576, 1932; camlib.pp = np.array([2576/2, 1932/2])
from camlib import rot, P
def proj(p, x):
    C = x[:3]; R = rot(*x[3:6]); f = x[6]; k1 = x[7]
    q = R @ (np.array(p)-C); u = f*q[:2]/q[2]; r2 = (u**2).sum()
    return camlib.pp + u*(1+k1*r2)
hw, hh, d = 0.0867, 0.1147, 0.0022
def du(u, pts):   # pts: dict corner -> pixel
    m = {'TL': (u+hw, hh), 'TR': (u-hw, hh), 'BL': (u+hw, -hh), 'BR': (u-hw, -hh)}
    return [(P(*m[k], d), v) for k, v in pts.items()]
PANEL = (du(0.464, {'TL': (571.7, 719.0), 'TR': (791.7, 719.0)}) +
         du(0.2725, {'TL': (821.7, 718.3), 'TR': (1042.7, 718.3), 'BL': (821.7, 1008.3), 'BR': (1042.7, 1008.3)}) +
         du(0.0, {'TL': (1170.0, 716.7), 'TR': (1390.7, 716.7), 'BL': (1170.0, 1009.3), 'BR': (1390.7, 1009.3)}) +
         du(-0.2725, {'TL': (1520.0, 718.3), 'TR': (1740.0, 718.3), 'BL': (1520.0, 1008.3), 'BR': (1740.0, 1008.3)}) +
         du(-0.464, {'TL': (1768.3, 718.3), 'TR': (1987.3, 718.3)}))
PED = [((0.0564, 3.2225, 2.3877), (1209, 1071)), ((-0.0527, 3.2225, 2.3877), (1351, 1071)),
       ((0.0564, 3.2864, 2.3416), (1209, 1149)), ((-0.0527, 3.2864, 2.3416), (1351, 1149)),        # CDU
       ((0.1652, 3.2882, 2.3405), (1057.5, 1155)), ((0.0953, 3.2882, 2.3405), (1152.5, 1155)),     # RMU L top
       ((-0.1652, 3.2882, 2.3405), (1510, 1155))]                                                   # RMU R top right
OBS = PANEL+PED
def res(x): return np.concatenate([proj(p, x)-np.array(o) for p, o in OBS])
best = None
for y0 in (4.2, 4.6, 5.0):
    for z0 in (2.8, 3.1):
        for f0 in (1200, 1800, 2500):
            x0 = np.array([0.0, y0, z0, 0.0, -0.3, 0.0, f0, 0.0])
            r = least_squares(res, x0, bounds=([-0.5, 3.4, 2.3, -0.6, -1.2, -0.3, 300, -1e-7], [0.5, 7.0, 4.0, 0.6, 0.6, 0.3, 6000, 1e-7]))
            if best is None or r.cost < best.cost: best = r
x = best.x
print('C', np.round(x[:3], 4), 'ang', np.round(np.degrees(x[3:6]), 2), 'f', round(x[6], 1), 'k1', x[7], 'rms', round(math.sqrt(2*best.cost/len(OBS)), 2))
for p, o in OBS: print('  ', np.round(proj(p, x), 1), o, np.round(proj(p, x)-np.array(o), 1))
json.dump(dict(R=rot(*x[3:6]).tolist(), C=x[:3].tolist(), f=float(x[6]), k1=float(x[7]), W=2576, H=1932), open('cam_front.json', 'w'))
# sensitivity: f and C.y with the pedestal points dropped
