import sys, math, json, itertools, numpy as np
sys.path.insert(0, '/home/claude/do328/cabin')
from camsolve import solve, cam_json
LH = [14.729, 13.982, 12.861, 11.962, 11.218, 10.321, 9.796, 8.979, 8.188]   # from aft (11.962 = Type III hatch window)
RH = [12.861, 12.040, 11.218, 10.321, 9.796, 8.979, 8.188, 7.399]
W, H = 1440, 1080; TOP = 2.944; BLT = 1.03
obsL = [(150, 547), (352, 438), (454, 380), (508, 352), (542, 334), (563, 325)]
obsR = [(1400, 543), (1152, 445), (1002, 386), (927, 360), (876, 342), (844, 330)]
res = []
for kL in range(0, 3):
    for kR in range(0, 3):
        obs = [((BLT, LH[kL + i], TOP), o) for i, o in enumerate(obsL)] + [((-BLT, RH[kR + i], TOP), o) for i, o in enumerate(obsR)]
        x0s = [[0.0, s, 3.3, 0.0, -0.3, 0.0, f, 0.0] for s in (13.0, 14.0, 15.0) for f in (500, 650, 800)]
        x, rms, e = solve(obs, W, H, x0s=x0s, k1=False)
        res.append((rms, kL, kR, x))
for rms, kL, kR, x in sorted(res, key=lambda r: r[0])[:5]:
    print('kL', kL, 'kR', kR, 'rms %.2f' % rms, 'C', np.round(x[:3], 3), 'yaw %.1f pitch %.1f roll %.1f' % tuple(np.degrees(x[3:6])), 'f %.0f' % x[6])
rms, kL, kR, x = sorted(res, key=lambda r: r[0])[0]
json.dump(cam_json(x, W, H), open('cam50.json', 'w'))
from camsolve import project
obs = [((BLT, LH[kL + i], TOP), o) for i, o in enumerate(obsL)] + [((-BLT, RH[kR + i], TOP), o) for i, o in enumerate(obsR)]
P = np.array([o[0] for o in obs]); I = np.array([o[1] for o in obs]); p, _ = project(P, x, W, H)
for (pt, o), pp in zip(obs, p): print(pt, o, np.round(pp, 1), np.round(pp - o, 1))
