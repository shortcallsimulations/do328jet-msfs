import sys, math, json, numpy as np
sys.path.insert(0, '/home/claude/do328/cabin')
from camsolve import solve, cam_json
STA_R = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.040, 12.861, 99, 99]
STA_L = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.861, 13.982, 14.729, 99]
W, H = 1440, 1080; TOP = 2.944; BLT = 1.03
obsL = {'a': (1350, 600), 'b': (1089, 433), 'c': (978, 378), 'd': (933, 357), 'e': (892, 338)}
obsR = {'b': (258, 433), 'c': (416, 377), 'd': (476, 355), 'e': (535, 335), 'f': (569, 323), 'g': (595, 315)}
for k in (0, 1, 2, 3):
    obs = []
    for i, ch in enumerate('abcdefg'):
        if ch in obsL and STA_L[k + i] < 90: obs.append(((BLT, STA_L[k + i], TOP), obsL[ch]))
        if ch in obsR and STA_R[k + i] < 90: obs.append(((-BLT, STA_R[k + i], TOP), obsR[ch]))
    x0s = [[0.0, s, 3.3, math.pi, -0.3, 0.0, f, 0.0] for s in (4.8, 5.6, 6.4, 7.2, 8.0) for f in (500, 650, 800)]
    for kk in (False, True):
        x, rms, e = solve(obs, W, H, x0s=x0s, k1=kk)
        print('k', k, 'k1' if kk else 'k1=0', 'n', len(obs), 'rms %.2f' % rms, 'C', np.round(x[:3], 3), 'yaw %.1f pitch %.1f roll %.1f' % tuple(np.degrees(x[3:6])), 'f %.0f k1 %.3f' % (x[6], x[7]))
