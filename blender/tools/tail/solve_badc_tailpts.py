import numpy as np, cv2, json
from scipy.optimize import least_squares
W, H = 1600, 1079
P3 = {'win_L01': (1.1617, 6.608, 2.757), 'win_L07': (1.1617, 11.218, 2.757), 'hatch_win': (1.16, 11.962, 2.757), 'win_L08': (1.1617, 12.861, 2.757), 'win_L09': (1.1617, 13.982, 2.757), 'win_L10': (1.1626, 14.729, 2.757),
      'main_left': (1.1961, 5.10, 2.59), 'main_right': (1.1964, 5.85, 2.59), 'main_top': (0.7914, 5.48, 3.40), 'main_bot': (0.9589, 5.48, 1.78),
      'bag_left': (1.1862, 15.33, 2.675), 'bag_right': (1.1148, 16.26, 2.675), 'bag_top': (0.708, 15.80, 3.44), 'bag_bot': (0.9587, 15.80, 1.91),
      'nlg_hub': (0.163, 3.2586, 0.7877), 'mlg_hub': (1.818, 10.73, 0.85), 'sw_AB': (1.145, 4.36, 2.7768),
      'beacon': (0.0, 21.65, 7.813), 'rudcorner': (0.0, 22.759, 7.801), 'cone_tip': (0.0, 22.415, 3.165), 'wtip_light': (10.485, 11.09, 3.798)}
P2 = {'win_L01': (402.5, 537.5), 'win_L07': (739.0, 536.0), 'hatch_win': (791.0, 536.0), 'win_L08': (856.0, 536.0), 'win_L09': (937.0, 536.0), 'win_L10': (991.5, 536.0),
      'main_left': (291.0, 549.0), 'main_right': (345.0, 549.0), 'main_top': (318.0, 486.0), 'main_bot': (317.0, 610.0),
      'bag_left': (1031.0, 552.0), 'bag_right': (1102.5, 552.0), 'bag_top': (1067.0, 496.0), 'bag_bot': (1067.0, 605.0),
      'nlg_hub': (156.0, 677.0), 'mlg_hub': (707.0, 674.5), 'sw_AB': (235.0, 535.0),
      'beacon': (1474.0, 184.5), 'rudcorner': (1557.2, 187.2), 'cone_tip': (1533.0, 510.0), 'wtip_light': (800.0, 441.7)}
keys = list(P3); X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.arange(800, 12000, 200):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok: continue
    rv, tv = cv2.solvePnPRefineLM(X, x, K, None, rv, tv)
    pr, _ = cv2.projectPoints(X, rv, tv, K, None); e = np.sqrt(((pr.reshape(-1, 2)-x)**2).sum(1)).mean()
    if best is None or e < best[0]: best = (e, f, rv, tv)
e, f, rv, tv = best
MASK = np.array([[0.0 if k.endswith(('_top', '_bot')) else 1.0, 0.0 if k.endswith(('_left', '_right')) else 1.0] for k in keys])
def res(p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1]]); pr, _ = cv2.projectPoints(X, p[:3], p[3:6], K, None); return ((pr.reshape(-1, 2)-x)*MASK).ravel()
r = least_squares(res, np.r_[rv.ravel(), tv.ravel(), f], loss='soft_l1', f_scale=2.0)
p = r.x; rr = res(p).reshape(-1, 2); err = np.hypot(*rr.T); R, _ = cv2.Rodrigues(p[:3]); C = -R.T @ p[3:6]
print('f %.0f  rms %.2f px  max %.2f (%s)  camera STA %.2f BL %.2f WL %.2f' % (p[6], np.sqrt((err**2).mean()), err.max(), keys[int(err.argmax())], C[1], C[0], C[2]))
for k, e_, d in zip(keys, err, rr): print('  %-11s %.2f  (%+.1f %+.1f)' % (k, e_, d[0], d[1]))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_badc_tailpts.json', 'w'))
