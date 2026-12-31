import numpy as np, cv2, json
from scipy.optimize import least_squares
W, H = 1000, 553
P3 = {'win_R09': (-1.1617, 12.861, 2.757), 'win_R08': (-1.1617, 12.04, 2.757), 'win_R07': (-1.1617, 11.218, 2.757), 'win_R02': (-1.1617, 7.399, 2.757), 'win_R01': (-1.1617, 6.608, 2.757),
      'hatchR': (-1.15, 5.45, 2.757), 'svc_aft': (-1.199, 14.425, 2.515), 'svc_fwd': (-1.199, 13.785, 2.515),
      'nlg_hub': (-0.163, 3.2586, 0.7877), 'mlg_hub': (-1.818, 10.73, 0.85), 'nose': (0.0, 1.5, 1.824),
      'beacon': (0.0, 21.65, 7.813), 'cone_tip': (0.0, 22.415, 3.165), 'ht_tipR': (-3.33, 21.56, 7.075)}
P2 = {'win_R09': (457.3, 338.3), 'win_R08': (489.0, 338.3), 'win_R07': (520.0, 338.3), 'win_R02': (671.7, 337.7), 'win_R01': (700.7, 337.7),
      'hatchR': (750.0, 338.0), 'svc_aft': (400.0, 353.0), 'svc_fwd': (423.3, 353.0),
      'nlg_hub': (835.0, 413.3), 'mlg_hub': (536.0, 411.0), 'nose': (908.0, 377.0),
      'beacon': (152.7, 161.3), 'cone_tip': (125.0, 322.5), 'ht_tipR': (86.7, 173.3)}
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
MASK = np.array([[0.0 if k.endswith(('_top', '_bot')) else 1.0, 0.0 if k.endswith(('_left', '_right')) or k.startswith('svc') or k == 'nose' else 1.0] for k in keys])
def res(p):
    K = np.array([[p[6], 0, W/2], [0, p[6], H/2], [0, 0, 1]]); dist = np.array([p[7], 0, 0, 0, 0]) if len(p) > 7 else None
    pr, _ = cv2.projectPoints(X, p[:3], p[3:6], K, dist); return ((pr.reshape(-1, 2)-x)*MASK).ravel()
r = least_squares(res, np.r_[rv.ravel(), tv.ravel(), f], loss='soft_l1', f_scale=2.0)
r = least_squares(res, np.r_[r.x, 0.0], loss='soft_l1', f_scale=2.0)
p = r.x; rr = res(p).reshape(-1, 2); err = np.hypot(*rr.T); R, _ = cv2.Rodrigues(p[:3]); C = -R.T @ p[3:6]
print('k1 %.3f' % p[7]); print('f %.0f  rms %.2f px  max %.2f (%s)  camera STA %.2f BL %.2f WL %.2f' % (p[6], np.sqrt((err**2).mean()), err.max(), keys[int(err.argmax())], C[1], C[0], C[2]))
for k, e_, d in zip(keys, err, rr): print('  %-11s %.2f  (%+.1f %+.1f)' % (k, e_, d[0], d[1]))
json.dump({'p': p.tolist(), 'W': W, 'H': H}, open('cam_taos_n192ts_rh.json', 'w'))
