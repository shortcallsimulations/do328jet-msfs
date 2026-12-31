import numpy as np, cv2, json, sys
from scipy.optimize import least_squares
W, H = 1200, 687
P3 = {'win_L01': (1.1617, 6.608, 2.757), 'win_L07': (1.1617, 11.218, 2.757), 'hatch_win': (1.16, 11.962, 2.757), 'win_L08': (1.1617, 12.861, 2.757), 'win_L09': (1.1617, 13.982, 2.757), 'win_L10': (1.1626, 14.729, 2.757),
      'main_left': (1.1961, 5.10, 2.59), 'main_right': (1.1964, 5.85, 2.59), 'main_top': (0.7914, 5.48, 3.40), 'main_bot': (0.9589, 5.48, 1.78),
      'bag_left': (1.1862, 15.33, 2.675), 'bag_right': (1.1148, 16.26, 2.675), 'bag_top': (0.708, 15.80, 3.44), 'bag_bot': (0.9587, 15.80, 1.91),
      'nlg_hub': (0.163, 3.2586, 0.7877), 'mlg_hub': (1.818, 10.73, 0.85), 'sw_AB': (1.145, 4.36, 2.7768),
      'beacon': (0.0, 21.65, 7.813), 'rud_top': (0.0, 22.759, 7.801), 'cone_tip': (0.0, 22.415, 3.165)}
P2 = {'win_L01': (297.0, 340.6), 'win_L07': (553.0, 339.0), 'hatch_win': (592.5, 336.3), 'win_L08': (643.0, 336.0), 'win_L09': (705.6, 335.0), 'win_L10': (747.0, 334.0),
      'main_left': (212.5, 350.5), 'main_right': (255.0, 350.5), 'main_top': (234.0, 304.0), 'main_bot': (232.0, 397.0),
      'bag_left': (777.5, 344.7), 'bag_right': (835.0, 344.7), 'bag_top': (806.0, 303.6), 'bag_bot': (806.0, 386.4),
      'nlg_hub': (112.5, 452.5), 'mlg_hub': (527.5, 447.5), 'sw_AB': (167.5, 338.8),
      'beacon': (1123.0, 57.6), 'rud_top': (1184.4, 57.6), 'cone_tip': (1172.0, 306.0)}
keys = list(P3); X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.arange(800, 9000, 200):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok: continue
    rv, tv = cv2.solvePnPRefineLM(X, x, K, None, rv, tv)
    pr, _ = cv2.projectPoints(X, rv, tv, K, None); e = np.sqrt(((pr.reshape(-1, 2)-x)**2).sum(1)).mean()
    if best is None or e < best[0]: best = (e, f, rv, tv)
e, f, rv, tv = best
MASK = np.array([[0.0 if k.endswith(('_top', '_bot')) and not k.startswith('rud') else 1.0, 0.0 if k.endswith(('_left', '_right')) else 1.0] for k in keys])
def res(p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1]]); pr, _ = cv2.projectPoints(X, p[:3], p[3:6], K, None); return ((pr.reshape(-1, 2)-x)*MASK).ravel()
r = least_squares(res, np.r_[rv.ravel(), tv.ravel(), f], loss='soft_l1', f_scale=2.0)
p = r.x; rr = res(p).reshape(-1, 2); err = np.hypot(*rr.T); R, _ = cv2.Rodrigues(p[:3]); C = -R.T @ p[3:6]
print('f %.0f  rms %.2f px  max %.2f (%s)  camera STA %.2f BL %.2f WL %.2f' % (p[6], np.sqrt((err**2).mean()), err.max(), keys[int(err.argmax())], C[1], C[0], C[2]))
for k, e_, d in zip(keys, err, rr): print('  %-11s %.2f  (%+.1f %+.1f)' % (k, e_, d[0], d[1]))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_ljr_tailpts.json', 'w'))
