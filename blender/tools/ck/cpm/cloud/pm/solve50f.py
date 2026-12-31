import sys, math, json, numpy as np
sys.path.insert(0, '/home/claude/do328/cabin')
from camsolve import solve, cam_json, project
exec(open('solve50.py').read().split('res = []')[0])
FX = 648.0
res = []
for kL in range(0, 4):
    for kR in range(0, 3):
        obs = [((BLT, LH[kL + i], TOP), o) for i, o in enumerate(obsL) if kL + i < len(LH)] + [((-BLT, RH[kR + i], TOP), o) for i, o in enumerate(obsR) if kR + i < len(RH)]
        lb = [-1.2, 4.5, 1.2, -math.pi, -1.2, -0.6, FX - 0.5, -1e-6]; ub = [1.2, 16.5, 3.6, math.pi, 1.2, 0.6, FX + 0.5, 1e-6]
        x0s = [[0.0, s, 3.3, 0.0, -0.3, 0.0, FX, 0.0] for s in (12.0, 13.0, 14.0, 15.0)]
        x, rms, e = solve(obs, W, H, x0s=x0s, bounds=(lb, ub))
        res.append((rms, kL, kR, x, e))
for rms, kL, kR, x, e in sorted(res, key=lambda r: r[0])[:4]:
    print('kL', kL, 'kR', kR, 'rms %.2f' % rms, 'C', np.round(x[:3], 3), 'yaw %.1f pitch %.1f roll %.1f' % tuple(np.degrees(x[3:6])), np.round(e, 0))
rms, kL, kR, x, e = sorted(res, key=lambda r: r[0])[0]; json.dump(cam_json(x, W, H), open('cam50f.json', 'w'))
