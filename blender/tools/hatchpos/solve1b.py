import numpy as np, cv2, json
P3 = {  # Blender frame: x = BL (+left), y = STA, z = WL
 'WS_IB': (0.06, 2.77, 2.836), 'WS_IT': (0.06, 3.2033, 3.2378), 'WS_OT': (0.6216, 3.7199, 3.2641), 'WS_OB': (0.8243, 3.4682, 2.8674),
 'SW_ft': (0.6835, 3.7791, 3.2687), 'SW_at': (0.8607, 4.2844, 3.3033), 'SW_ab': (1.1449, 4.36, 2.7768), 'SW_fb': (0.8833, 3.5277, 2.8745),
 'DR_tf': (0.775, 5.129, 3.421), 'DR_ta': (0.766, 5.831, 3.421), 'W1': (1.1614, 6.608, 2.757), 'W2': (1.1615, 7.399, 2.757)}
P2 = {'WS_IB': (189.5, 182.5), 'WS_IT': (243.8, 167), 'WS_OT': (276.3, 243.8), 'WS_OB': (228.8, 291.3),
 'SW_ft': (282.5, 252.5), 'SW_at': (335, 288.75), 'SW_ab': (330, 372.5), 'SW_fb': (234.5, 300),
 'DR_tf': (456.7, 298.3), 'DR_ta': (560, 316.7), 'W1': (645, 482), 'W2': (758.5, 519.5)}
W, H = 1029, 683
keys = [k for k in P3 if not k.startswith('DR_')]
X = np.array([P3[k] for k in keys], float); x = np.array([P2[k] for k in keys], float)
best = None
for f in np.geomspace(600, 60000, 400):
    K = np.array([[f, 0, W/2], [0, f, H/2], [0, 0, 1]])
    ok, rv, tv = cv2.solvePnP(X, x, K, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok: continue
    ok, rv, tv = cv2.solvePnP(X, x, K, None, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
    pr, _ = cv2.projectPoints(X, rv, tv, K, None); e = np.linalg.norm(pr.reshape(-1, 2)-x, axis=1)
    rms = float(np.sqrt((e**2).mean()))
    if best is None or rms < best[0]: best = (rms, f, rv, tv, e)
rms, f, rv, tv, e = best
R, _ = cv2.Rodrigues(rv); C = (-R.T @ tv).ravel()
print('rms %.2f px  f %.0f  cam %s' % (rms, f, np.round(C, 3)))
for k, ei in zip(keys, e): print('  %-6s %5.1f' % (k, ei))
json.dump({'f': f, 'rv': rv.ravel().tolist(), 'tv': tv.ravel().tolist(), 'W': W, 'H': H}, open('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/hatchpos/cam1b.json', 'w'))
