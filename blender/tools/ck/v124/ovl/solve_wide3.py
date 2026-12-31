exec(open('solve_wide.py').read().split('p0 = np.array')[0])
# FGP knob caps (picked on the photo at 3x zoom, +-1.5 px) - model: GS_FGP_*_Push face centres, IAS / ALT knob fronts
FGP = [('CRS_L', (0.1741, 3.3864, 2.9603), (1036.7, 786.7)), ('IAS', (0.1279, 3.3868, 2.9566), (1097.3, 787.7)), ('HDG_L', (0.0817, 3.3864, 2.9603), (1159.0, 786.7)),
       ('DH_L', (0.1741, 3.3956, 2.9286), (1039.3, 830.0)), ('BARO_L', (0.0817, 3.3956, 2.9286), (1160.0, 830.0)),
       ('CRS_R', (-0.0817, 3.3864, 2.9603), (1374.3, 788.3)), ('ALT', (-0.1279, 3.3868, 2.9566), (1436.7, 788.3)), ('HDG_R', (-0.1741, 3.3864, 2.9603), (1496.7, 787.7)),
       ('DH_R', (-0.0817, 3.3956, 2.9286), (1374.3, 831.7)), ('BARO_R', (-0.1741, 3.3956, 2.9286), (1496.7, 831.7))]
OBS += [(nm, np.array(X), px, 1.0) for nm, X, px in FGP]
best = None
for f0 in (600, 800, 1000, 1200, 1434):
    for C0 in ((0, 3.7, 3.0), (0, 3.9, 3.15), (0, 4.1, 3.3), (0, 4.4, 3.5)):
        C0 = np.array(C0); tgt = np.array([0, 3.15, 2.75]); fwd = (tgt - C0) / np.linalg.norm(tgt - C0)
        right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); down = np.cross(fwd, right); R0 = np.array([right, down, fwd])
        x0 = np.r_[f0, 0, 0, Rot.from_matrix(R0).as_rotvec(), C0]
        s = least_squares(res, x0, loss='soft_l1', f_scale=3.0)
        if best is None or s.cost < best.cost: best = s
        print('f0 %4d C0 %s -> f %.0f C %s cost %.1f' % (f0, C0, s.x[0], s.x[6:9].round(3), s.cost))
par = best.x
for nm, X, (x, y), w in OBS:
    p = proj(par, X)[0]; print('%-14s obs (%7.1f %7.1f) model (%7.1f %7.1f) d (%5.1f %5.1f)' % (nm, x, y, p[0], p[1], p[0] - x, p[1] - y))
R = Rot.from_rotvec(par[3:6]).as_matrix()
print('BEST f %.1f k1 %.4f k2 %.4f C %s fwd %s' % (par[0], par[1], par[2], par[6:9].round(4), R[2].round(3)))
json.dump({'par': list(map(float, par)), 'W': W, 'H': H, 'model': 'exp123 interior (v1.23)'}, open('cam_wide_v123.json', 'w'))
