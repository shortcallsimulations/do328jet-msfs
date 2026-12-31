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
p0 = np.array(json.load(open('/home/claude/do328/photosolve_gs2/cam.json'))['par']); p0[7] += -0.015; p0[8] += 0.045
sol = least_squares(res, p0, loss='soft_l1', f_scale=3.0); par = sol.x
for nm, X, (x, y), w in OBS:
    p = proj(par, X)[0]; print('%-14s obs (%7.1f %7.1f) model (%7.1f %7.1f) d (%5.1f %5.1f)' % (nm, x, y, p[0], p[1], p[0] - x, p[1] - y))
R = Rot.from_rotvec(par[3:6]).as_matrix()
print('f %.1f k1 %.4f k2 %.4f C %s fwd %s rms %.2f px' % (par[0], par[1], par[2], par[6:9].round(4), R[2].round(3), np.sqrt(np.mean(sol.fun[:-1] ** 2))))
json.dump({'par': list(map(float, par)), 'W': W, 'H': H, 'model': 'exp123 interior (v1.23)'}, open('cam_wide_v123.json', 'w'))
