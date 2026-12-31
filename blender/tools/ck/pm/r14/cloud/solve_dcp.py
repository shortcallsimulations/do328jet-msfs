import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam, axes
from scipy.optimize import least_squares
W, H = 2576, 1717
OBS = [  # name, photo (u,v), model xyz, weight
 ('MFDL_TL', (930, 906), (0.3475, 3.138, 2.7983), 1), ('MFDL_TR', (1083, 906), (0.1975, 3.138, 2.7983), 1),
 ('MFDL_BL', (935, 1079), (0.3475, 3.1618, 2.629), 1), ('MFDL_BR', (1088, 1080), (0.1975, 3.1618, 2.629), 1),
 ('MFDR_TL', (1479, 911), (-0.1975, 3.138, 2.7983), 1), ('MFDR_TR', (1634, 911.5), (-0.3475, 3.138, 2.7983), 1),
 ('MFDR_BL', (1475, 1083), (-0.1975, 3.1618, 2.629), 1),
 ('PFDL_TL', (740, 905), (0.5389, 3.138, 2.7982), 1), ('PFDL_TR', (891, 905), (0.389, 3.138, 2.7983), 1),
 ('PFDR_TL', (1676, 912), (-0.389, 3.138, 2.7983), 1), ('PFDR_TR', (1832, 912), (-0.5389, 3.138, 2.7982), 1),
 ('EICAS_TR', (1358, 909), (-0.075, 3.138, 2.7983), 1),
 ('CHR_L', (780, 815), (0.3025, 3.3505, 2.9345), 1), ('CHR_R', (1767.5, 822), (-0.3025, 3.3505, 2.9345), 1),
 ('COMPASS', (1266.7, 446.7), (0.0, 3.2925, 3.2155), 0.5),
 ('OH_CABIN', (1690, 182), (-0.1829, 3.6272, 3.2921), 0.5), ('OH_COCKPIT', (1882, 180), (-0.2691, 3.6272, 3.2921), 0.5),
 ('CDU_TL', (1221, 1165), (0.0554, 3.2255, 2.5482), 1), ('CDU_TR', (1327, 1165), (-0.0554, 3.2255, 2.5482), 1),
 ('CDU_BL', (1221, 1237), (0.0554, 3.2835, 2.5065), 1), ('CDU_BR', (1327, 1237), (-0.0554, 3.2835, 2.5065), 1),
 ('RMUL_TL', (1094, 1236), (0.1632, 3.2866, 2.5046), 1), ('RMUL_TR', (1174, 1236), (0.0972, 3.2866, 2.5046), 1),
 ('RMUL_BL', (1096, 1327), (0.1632, 3.3541, 2.456), 1), ('RMUL_BR', (1172, 1327), (0.0972, 3.3541, 2.456), 1),
 ('RMUR_TL', (1379, 1240), (-0.0972, 3.2866, 2.5046), 1), ('RMUR_TR', (1455, 1240), (-0.1632, 3.2866, 2.5046), 1),
 ('RMUR_BL', (1379, 1334), (-0.0972, 3.3541, 2.456), 1), ('RMUR_BR', (1455, 1334), (-0.1632, 3.3541, 2.456), 1)]
def run(obs, use_k1=True, verbose=True):
    UV = np.array([o[1] for o in obs], float); X = np.array([o[2] for o in obs], float); w = np.array([o[3] for o in obs], float)
    def res(q):
        p = np.r_[q[:9], q[9] if use_k1 else 0.0]
        return np.r_[((Cam(p, W, H).proj(X)-UV)*w[:, None]).ravel(), q[7]/200, q[8]/200]
    best = None
    for y0 in (4.6, 4.9, 5.2, 5.6):
        for z0 in (2.9, 3.05, 3.2):
            for f0 in (1100, 1400, 1800):
                for pt in (-0.25, -0.12, 0.0):
                    q0 = np.r_[0.0, y0, z0, np.pi, pt, 0.0, f0, 0, 0, 0.0]
                    if not use_k1: q0 = q0[:9]
                    try: r = least_squares(res, q0, x_scale='jac', max_nfev=3000)
                    except Exception: continue
                    if best is None or r.cost < best.cost: best = r
    q = best.x; p = np.r_[q[:9], q[9] if use_k1 else 0.0]; c = Cam(p, W, H); e = c.proj(X)-UV
    if verbose:
        print('C', np.round(p[:3], 3), 'ypr deg', np.round(np.degrees(p[3:6]), 2), 'f %.0f pp (%.0f %.0f) k1 %.4f' % (p[6], p[7], p[8], p[9]), 'rms %.2f' % np.sqrt((e**2).sum(1).mean()))
        for o, ee in zip(obs, e): print('   %-10s %6.1f %6.1f' % (o[0], *ee))
    return c, e
if __name__ == '__main__':
    c0, e0 = run(OBS, use_k1=False)
    c1, e1 = run(OBS, use_k1=True)
    json.dump({'p': c1.p.tolist(), 'W': W, 'H': H, 'p_k0': c0.p.tolist()}, open('cam_dcp.json', 'w'))
