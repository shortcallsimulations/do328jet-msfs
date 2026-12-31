# extra landmarks for the stripped-fuselage photos (LH side), model frame X=BL(+LH) Y=STA Z=WL
import sys, math, json; sys.path.insert(0, '/home/claude/do328/ns')
from geo import LM, solve, Cam, axes, to_rend
import numpy as np
L = json.load(open('/home/claude/do328/ns/_ns_landmarks.json'))
def skin_x(z, r=1.2, zc=2.5): return math.sqrt(max(r*r-(z-zc)**2, 0))
for k, v in L.items():
    if k.startswith('CUT_Win_L'):
        n = int(k[-2:]); LM['CL%02d' % n] = (skin_x(2.757), v['c'][1], 2.757)
d = L['CUTC_Door_L1']; y0, y1, z0, z1 = d['lo'][1], d['hi'][1], d['lo'][2], d['hi'][2]; zm = 0.5*(z0+z1); ym = 0.5*(y0+y1)
LM['DL1_F'] = (skin_x(zm), y0, zm); LM['DL1_A'] = (skin_x(zm), y1, zm); LM['DL1_T'] = (skin_x(z1), ym, z1); LM['DL1_B'] = (skin_x(z0), ym, z0)
d = L['CUTC_Door_L2']; y0, y1, z0, z1 = d['lo'][1], d['hi'][1], d['lo'][2], d['hi'][2]; zm = 0.5*(z0+z1); ym = 0.5*(y0+y1)
LM['DL2_F'] = (skin_x(zm), y0, zm); LM['DL2_A'] = (skin_x(zm), y1, zm); LM['DL2_T'] = (skin_x(z1), ym, z1); LM['DL2_B'] = (skin_x(z0), ym, z0)
# skin-accurate door / hatch edge landmarks (fsurf sections)
import fsurf as _F
def skin_at_z(y, z, side=1):
    """skin point at STA y on the LH (side=1) side at height z"""
    best = None
    for thd in np.arange(10, 170, 0.25):
        p = _F.at(y, thd)
        if p is None: continue
        if best is None or abs(p[2] - z) < abs(best[2] - z): best = p
    return (side * best[0], best[1], best[2])
for nm, (ya, yb, za, zb) in {'DL1': (5.13, 5.83, 1.74, 3.44), 'DL2': (11.681, 12.243, 2.208, 3.18), 'DBG': (15.33, 16.27, 1.88, 3.47)}.items():
    zm = 0.5 * (za + zb); ym = 0.5 * (ya + yb)
    LM[nm + 'S_F'] = skin_at_z(ya, zm); LM[nm + 'S_A'] = skin_at_z(yb, zm); LM[nm + 'S_T'] = skin_at_z(ym, zb); LM[nm + 'S_B'] = skin_at_z(ym, za)
for k in range(1, 11):
    if 'CL%02d' % k in LM: LM['CS%02d' % k] = skin_at_z(LM['CL%02d' % k][1], 2.757)
