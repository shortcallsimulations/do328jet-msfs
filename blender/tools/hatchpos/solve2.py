import numpy as np, cv2, json
P3 = {'WS_IB': (0.06, 2.77, 2.836), 'WS_IT': (0.06, 3.2033, 3.2378), 'WS_OT': (0.6216, 3.7199, 3.2641), 'WS_OB': (0.8243, 3.4682, 2.8674),
 'WR_IB': (-0.06, 2.77, 2.836), 'WR_IT': (-0.06, 3.2033, 3.2378), 'WR_OT': (-0.6216, 3.7199, 3.2641), 'WR_OB': (-0.8243, 3.4682, 2.8674),
 'SW_ft': (0.6835, 3.7791, 3.2687), 'SW_at': (0.8607, 4.2844, 3.3033), 'SW_ab': (1.1449, 4.36, 2.7768), 'SW_fb': (0.8833, 3.5277, 2.8745)}
P2 = {'WS_IB': (343.3, 736.7), 'WS_IT': (368.3, 643.3), 'WS_OT': (481.7, 620), 'WS_OB': (490, 695),
 'WR_IB': (328.3, 731.7), 'WR_IT': (355, 643.3), 'WR_OT': (335, 571.7), 'WR_OB': (300, 625),
 'SW_ft': (491.7, 610), 'SW_at': (551.7, 570), 'SW_ab': (608.3, 626.7), 'SW_fb': (508.3, 690)}
W, H = 683, 1029
keys = list(P3)
X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.geomspace(400, 40000, 400):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    try:
        ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    except cv2.error:
        ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_EPNP)
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    pr, _ = cv2.projectPoints(X, rv, tv, K, None); e = np.linalg.norm(pr.reshape(-1, 2)-x, axis=1)
    rms = float(np.sqrt((e**2).mean()))
    if best is None or rms < best[0]: best = (rms, f, rv, tv, e)
rms, f, rv, tv, e = best
R, _ = cv2.Rodrigues(rv); C = (-R.T @ tv).ravel()
print('rms %.2f px  f %.0f  cam %s' % (rms, f, np.round(C, 3)))
for k, ei in zip(keys, e): print('  %-6s %5.1f' % (k, ei))
json.dump({'f': f, 'rv': rv.ravel().tolist(), 'tv': tv.ravel().tolist(), 'W': W, 'H': H}, open('cam2.json', 'w'))
