import numpy as np, cv2, json
from scipy.optimize import least_squares
W, H = 1920, 751
P3 = {'win_L07': (1.1617, 11.218, 2.757), 'hatch_win': (1.16, 11.962, 2.757), 'win_L08': (1.1617, 12.861, 2.757), 'win_L09': (1.1617, 13.982, 2.757), 'win_L10': (1.1626, 14.729, 2.757),
      'main_left': (1.1961, 5.10, 2.59), 'main_right': (1.1964, 5.85, 2.59), 'main_top': (0.7914, 5.48, 3.40), 'main_bot': (0.9589, 5.48, 1.78),
      'bag_left': (1.1862, 15.33, 2.675), 'bag_right': (1.1148, 16.26, 2.675), 'bag_top': (0.708, 15.80, 3.44), 'bag_bot': (0.9587, 15.80, 1.91),
      'nlg_hub': (0.163, 3.2586, 0.7877), 'mlg_hub': (1.818, 10.73, 0.85), 'pitot_main': (0.946, 3.154, 1.871), 'pitot_stby': (1.0787, 3.357, 2.2419), 'sw_AB': (1.145, 4.36, 2.7768)}
P2 = {'win_L07': (847.5, 466.0), 'hatch_win': (908.5, 471.0), 'win_L08': (985.5, 474.4), 'win_L09': (1081.4, 477.3), 'win_L10': (1144.9, 480.1),
      'main_left': (327.5, 459.5), 'main_right': (393.0, 459.5), 'main_top': (361.0, 390.0), 'main_bot': (358.0, 529.0),
      'bag_left': (1195.0, 495.5), 'bag_right': (1281.0, 497.0), 'bag_top': (1238.0, 432.5), 'bag_bot': (1238.0, 558.5),
      'nlg_hub': (177.5, 598.8), 'mlg_hub': (791.3, 627.5), 'pitot_main': (164.0, 516.0), 'pitot_stby': (180.0, 484.8), 'sw_AB': (263.0, 440.0)}
keys = list(P3); X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.arange(1500, 12000, 250):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok: continue
    rv, tv = cv2.solvePnPRefineLM(X, x, K, None, rv, tv)
    pr, _ = cv2.projectPoints(X, rv, tv, K, None); e = np.sqrt(((pr.reshape(-1, 2)-x)**2).sum(1)).mean()
    if best is None or e < best[0]: best = (e, f, rv, tv)
e, f, rv, tv = best
def res(p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1]]); pr, _ = cv2.projectPoints(X, p[:3], p[3:6], K, None); return (pr.reshape(-1, 2)-x).ravel()
r = least_squares(res, np.r_[rv.ravel(), tv.ravel(), f], loss='soft_l1', f_scale=2.0)
p = r.x; rr = res(p).reshape(-1, 2); err = np.hypot(*rr.T)
R, _ = cv2.Rodrigues(p[:3]); C = -R.T @ p[3:6]
print('f %.0f  rms %.2f px  max %.2f (%s)  camera STA %.2f BL %.2f WL %.2f' % (p[6], np.sqrt((err**2).mean()), err.max(), keys[int(err.argmax())], C[1], C[0], C[2]))
for k, e_ in zip(keys, err): print('  %-11s %.2f' % (k, e_))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_bada.json', 'w'))
