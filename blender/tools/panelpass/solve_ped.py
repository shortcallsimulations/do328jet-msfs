# camera solve with panel DU corners + pedestal screen corners (off-plane) - glareshield / RWP excluded (they are what we test)
import numpy as np, json, math
from scipy.optimize import least_squares
from camlib import *
hw, hh = 0.0867, 0.1147
PANEL = [
    (P(0.2725+hw, hh), (1003, 783)), (P(0.2725-hw, hh), (1141, 783)), (P(0.2725+hw, -hh), (1003, 968)), (P(0.2725-hw, -hh), (1143, 968)),
    (P(hw, hh), (1227, 783)), (P(-hw, hh), (1361, 784)), (P(hw, -hh), (1228, 968)), (P(-hw, -hh), (1359, 968)),
    (P(-0.2725+hw, hh), (1448, 787)), (P(-0.2725+hw, -hh), (1447, 968)),
    (P(-0.464+hw, hh), (1605, 790)), (P(-0.464-hw, hh), (1746, 790)),
]
PED = [
    ((0.0564, 3.2225, 2.3877), (1252, 1009)), ((-0.0527, 3.2225, 2.3877), (1330, 1009)),
    ((0.0564, 3.2864, 2.3416), (1252, 1066)), ((-0.0527, 3.2864, 2.3416), (1330, 1066)),          # CDU
    ((0.1652, 3.2882, 2.3405), (1154, 1072)), ((0.0953, 3.2882, 2.3405), (1205, 1072)),
    ((0.1652, 3.3539, 2.2932), (1151, 1138)), ((0.0953, 3.3539, 2.2932), (1201, 1138)),           # RMU L
    ((-0.0953, 3.2882, 2.3405), (1381, 1073)), ((-0.1652, 3.2882, 2.3405), (1432, 1073)),
    ((-0.0953, 3.3539, 2.2932), (1383, 1139)), ((-0.1652, 3.3539, 2.2932), (1430, 1139)),         # RMU R
]
GS = [((0.1949, 3.2545, 2.8263), (1089, 643), 'FGP TL'), ((-0.1949, 3.2545, 2.8263), (1509, 643), 'FGP TR'),
      ((0.1949, 3.2659, 2.7615), (1090, 733), 'FGP BL'), ((-0.1949, 3.2659, 2.7615), (1508, 733), 'FGP BR'),
      ((0.304, 3.2609, 2.786), (999.5, 694.5), 'chr L'), ((-0.304, 3.2609, 2.786), (1597.5, 695), 'chr R'),
      ((0.1219, 3.1479, 2.6903), (1197, 757), 'RWP TL'), ((-0.1219, 3.1479, 2.6903), (1404, 757), 'RWP TR'),
      ((0.1219, 3.1474, 2.6648), (1197, 780), 'RWP BL'), ((-0.1219, 3.1474, 2.6648), (1404, 780), 'RWP BR'),
      (P(0.1391, 0.075), (1184, 817), 'ADI')]
OBS = PANEL+PED
def res(x): return np.concatenate([proj(p, x)-np.array(o) for p, o in OBS])
best = None
for y0 in (3.9, 4.2, 4.6):
    for z0 in (2.8, 3.1):
        for f0 in (600, 800, 1100):
            x0 = np.array([0.0, y0, z0, 0.0, -0.4, 0.0, f0, -2.8e-7])
            r = least_squares(res, x0, bounds=([-0.5, 3.4, 2.3, -0.6, -1.2, -0.3, 300, -1e-6], [0.5, 6.5, 4.0, 0.6, 0.6, 0.3, 4000, 1e-6]))
            if best is None or r.cost < best.cost: best = r
x = best.x
print('C', np.round(x[:3], 4), 'ang', np.round(np.degrees(x[3:6]), 2), 'f', round(x[6], 1), 'k1', x[7], 'rms', round(math.sqrt(2*best.cost/len(OBS)), 2))
for p, o in OBS: print('  ', np.round(proj(p, x), 1), o, np.round(proj(p, x)-np.array(o), 1))
for p, o, n in GS: print(' TEST', n, np.round(proj(p, x), 1), o, 'model-photo', np.round(proj(p, x)-np.array(o), 1))
json.dump(dict(R=rot(*x[3:6]).tolist(), C=x[:3].tolist(), f=float(x[6]), k1=float(x[7]), ang=x[3:6].tolist(), pp=pp.tolist(), W=W, H=H), open('cam_wide_ped.json', 'w'))
