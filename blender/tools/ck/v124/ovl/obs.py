# Re-solve the author's wide between-the-seats photo (dadcd695, 2576 x 1717) against the CURRENT model (v1.23 interior export exp123):
# pixel observations = photosolve_gs2/solve.py PTS (measured on the photo); 3D = screen-material corners / centres from the glTF.
import json, numpy as np, sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
W, H = 2576, 1717; CX, CY = W / 2, H / 2
g = Gltf('/tmp/claude-0/lod/exp123/DO328JET_Interior.gltf'); mats = [m['name'] for m in g.j['materials']]
box = {}
for ni, pi, mi, P, N, idx, uv, LP, LN in g.prims():
    mn = mats[mi]
    if mn.startswith('$'):
        T = P[idx].reshape(-1, 3); B = np.c_[T[:, 0], 9.887 - T[:, 2], T[:, 1] + 2.5]      # Blender (BL, STA, WL)
        box.setdefault(mn, []).append(B)
box = {k: np.concatenate(v) for k, v in box.items()}
def top_corners(mn):
    B = box[mn]; top = B[B[:, 2] > B[:, 2].max() - 0.002]
    L = top[top[:, 0].argmax()]; R = top[top[:, 0].argmin()]; return L, R
def corners4(mn):
    B = box[mn]; zt, zb = B[:, 2].max(), B[:, 2].min()
    top = B[B[:, 2] > zt - 0.002]; bot = B[B[:, 2] < zb + 0.002]
    return top[top[:, 0].argmax()], top[top[:, 0].argmin()], bot[bot[:, 0].argmax()], bot[bot[:, 0].argmin()]
def centre(mn): B = box[mn]; return 0.5 * (B.min(0) + B.max(0))
OBS = []
for mn, (pl, pr) in (('$DU_PFD1', ((737.5, 904.5), (890, 906))), ('$DU_MFD1', ((930.5, 906.5), (1085.5, 908))), ('$DU_EICAS', ((1202.7, 905.5), (1358, 909))),
                     ('$DU_MFD2', ((1479.3, 910.8), (1635, 911.5))), ('$DU_PFD2', ((1675.5, 912.8), (1834.5, 913)))):
    L, R = top_corners(mn); OBS += [(mn + '_TL', L, pl, 1.0), (mn + '_TR', R, pr, 1.0)]
OBS += [('ADI', centre('$STBY_ADI'), (1143.3, 935), 0.7), ('ALT', centre('$STBY_ALT'), (1143.3, 1022.5), 0.7)]
for mn, px in (('$CDU', ((1218, 1164), (1344, 1164), (1218, 1238), (1344, 1238))), ('$RMU1', ((1094, 1236), (1176, 1236), (1094, 1328), (1176, 1328))),
               ('$RMU2', ((1380, 1242), (1456, 1242), (1380, 1332), (1456, 1332)))):
    c = corners4(mn)
    for k, nm in enumerate(('TL', 'TR', 'BL', 'BR')): OBS.append((mn + '_' + nm, c[k], px[k], 0.5))
def proj(par, X):
    f, k1, k2 = par[:3]; R = Rot.from_rotvec(par[3:6]).as_matrix(); C = par[6:9]
    Xc = (np.atleast_2d(X) - C) @ R.T; x = Xc[:, 0] / Xc[:, 2]; y = Xc[:, 1] / Xc[:, 2]
    r2 = x * x + y * y; s = 1 + k1 * r2 + k2 * r2 * r2
    return np.c_[f * x * s + CX, f * y * s + CY]
def res(par):
    r = []
    for nm, X, (x, y), w in OBS:
        p = proj(par, X)[0]; r += [w * (p[0] - x), w * (p[1] - y)]
    return np.r_[r, 5 * par[2]]
# FGP knob caps (picked on the photo at 3x zoom, +-1.5 px) - model: GS_FGP_*_Push face centres, IAS / ALT knob fronts
FGP = [('CRS_L', (0.1741, 3.3864, 2.9603), (1036.7, 786.7)), ('IAS', (0.1279, 3.3868, 2.9566), (1097.3, 787.7)), ('HDG_L', (0.0817, 3.3864, 2.9603), (1159.0, 786.7)),
       ('DH_L', (0.1741, 3.3956, 2.9286), (1039.3, 830.0)), ('BARO_L', (0.0817, 3.3956, 2.9286), (1160.0, 830.0)),
       ('CRS_R', (-0.0817, 3.3864, 2.9603), (1374.3, 788.3)), ('ALT', (-0.1279, 3.3868, 2.9566), (1436.7, 788.3)), ('HDG_R', (-0.1741, 3.3864, 2.9603), (1496.7, 787.7)),
       ('DH_R', (-0.0817, 3.3956, 2.9286), (1374.3, 831.7)), ('BARO_R', (-0.1741, 3.3956, 2.9286), (1496.7, 831.7))]
OBS += [(nm, np.array(X), px, 1.0) for nm, X, px in FGP]
OBS = [o for o in OBS if not o[0].startswith(('$CDU', '$RMU'))]
