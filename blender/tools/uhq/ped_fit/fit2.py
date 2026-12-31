import json, math, numpy as np
from scipy.optimize import least_squares
exec(open('fitprof.py').read().split('# features')[0])
YQ = 905.0
FEAT = [  # handout x, y, photo u (or None), photo v, weight
    (868, 205, None, 862, 1), (868, 258, None, 876, 1), (868, 300, None, 901, 1), (868, 490, None, 966, 1), (868, 523, None, 977, 1),
    (868, 690, None, 1045, 1), (870, 818, None, 1088, 1),
    (603, 1322, 920, 1215, 1), (580, 1380, 902, 1252, 1), (842, 1322, 1047, 1215, 1),
    (599, 1130, 925, 1125, 1), (599, 1197, 925, 1139, 1),
    (868, 1550, None, 1378, 1), (868, 1817, None, 1522, 1), (868, 1897, None, 1562, 1), (725, 1940, 957, 1587, 1), (790, 1940, 1007, 1587, 1),
    (1075, 1480, 1190, 1337, 0.5), (1145, 1503, 1230, 1364, 0.5)]
def res(p, feat=FEAT):
    prof, _ = make(p, Yq=YQ); r = []
    for x, y, u, v, w in feat:
        q = proj(P3(prof, x, y)); r.append((q[1]-v)*w)
        if u is not None: r.append((q[0]-u)*0.5*w)
    return np.array(r)
p0 = [3.190, 2.410, 45.0, 0.16, -34.0, 22.0]
fn = lambda q: res([3.190, 2.410]+list(q)); sol = least_squares(fn, p0[2:], bounds=([20, 0.06, -80, -10], [70, 0.6, 30, 60]))
p = [3.190, 2.410]+list(sol.x); prof, info = make(p, Yq=YQ); r = res(p)
print('fix_top', np.round(p, 3), 'rms %.1f' % np.sqrt((r**2).mean()))
print('  ', {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else round(v, 1)) for k, v in info.items()}, 'end', np.round(prof((2085-YT)/HPX), 3))
i = 0
for x, y, u, v, w in FEAT:
    q = proj(P3(prof, x, y)); print('   (%4d,%4d) photo (%s, %d) model (%.0f, %.0f)' % (x, y, u, v, q[0], q[1]))
