# v7: as v5 but the console top-inboard edge may slope: z = 2.405 + s (y - 3.202); + floor bottom edge (z 2.04); door = hatch centre
import numpy as np, json, math, sys
from scipy.optimize import least_squares
exec(open('solve_tmj3.py').read().split('XI, ZT, ZF')[0])
WD = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
FIX = [((0.820, 3.1854, 2.523), (1020.0, 243.0), 1.0), ((0.820, 3.2020, 2.405), (982.0, 322.0), 1.0), ((0.918, 3.1854, 2.523), (945.0, 207.0), 0.6),
       ((0.5514, 3.4505, 2.7434), (1077.0, 178.0), 0.8), ((1.10, 3.719, 2.576), (705.0, 155.0), WD)]
TOP = [(625.0, 456.0), (700.0, 428.0), (800.0, 393.0), (900.0, 353.0), (950.0, 333.0)]
BOT = [(625.0, 668.0), (700.0, 635.0), (775.0, 600.0), (900.0, 545.0)]
NT, NB = len(TOP), len(BOT)
def res(x):
    r = []; s = x[7]
    for p, o, w in FIX: u, z = proj(p, x[:7]); r += list(w*(u-np.array(o)))
    for k, o in enumerate(TOP): y = x[8+k]; u, z = proj((0.82, y, 2.405+s*(y-3.202)), x[:7]); r += list(u-np.array(o))
    for k, o in enumerate(BOT): u, z = proj((0.82, x[8+NT+k], 2.04), x[:7]); r += list(0.7*(u-np.array(o)))
    return np.array(r)
best = None
for cx in (-0.5, 0.0, 0.4):
    for cy in (4.0, 4.4, 4.8):
        for yaw in (-1.2, -0.8, -0.4):
            for f0 in (600, 900):
                x0 = np.concatenate([[cx, cy, 3.1, yaw, -0.5, -0.1, f0, 0.0], np.linspace(3.9, 3.3, NT), np.linspace(3.9, 3.3, NB)])
                r = least_squares(res, x0, method='trf', bounds=([-0.9, 3.6, 2.6, -2.5, -1.5, -0.6, 300, -0.6]+[2.9]*(NT+NB), [0.9, 5.2, 3.7, 1.0, 0.5, 0.6, 2500, 0.6]+[5.5]*(NT+NB)))
                if best is None or r.cost < best.cost: best = r
x = best.x; R = rot(*x[3:6]); C = x[:3]; f = x[6]; s = x[7]
fr = best.fun.reshape(-1, 2); e = np.sqrt((fr**2).sum(1))
print('WD', WD, 'C', np.round(C, 3), 'f', round(f), 'ang', np.round(np.degrees(x[3:6]), 1), 'slope', round(s, 3), 'rms px', round(float(np.sqrt((e**2).mean())), 1), 'fix err', np.round(e[:5]))
print('top STA', np.round(x[8:8+NT], 3), '-> z', np.round(2.405+s*(x[8:8+NT]-3.202), 3), 'bot STA', np.round(x[8+NT:], 3))
def ray(px, plane):
    d = R.T @ np.array([(px[0]-pp[0])/f, (px[1]-pp[1])/f, 1.0])
    t = ((plane[1]-C[2])/d[2]) if plane[0] == 'z' else ((plane[1]-C[0])/d[0]); return np.round(C+t*d, 3)
def ray_top(px):   # on the sloping console top plane z = 2.405 + s (y - 3.202)
    d = R.T @ np.array([(px[0]-pp[0])/f, (px[1]-pp[1])/f, 1.0]); n = np.array([0, -s, 1.0]); p0 = np.array([0, 3.202, 2.405])
    t = (p0-C).dot(n)/d.dot(n); return np.round(C+t*d, 3)
for nm, px in (('tiller base centre', (740.0, 380.0)), ('round hole', (657.0, 380.0)), ('top seam @inboard', (735.0, 418.0)),
               ('console aft-top-inboard', (612.0, 458.0)), ('console aft-top @wall', (515.0, 342.0)), ('placard?', (800.0, 345.0))):
    print('%-28s' % nm, ray_top(px))
for nm, px, pl in (('alcove aft-bottom', (627.0, 259.0), ('x', 1.09)), ('alcove fwd-bottom', (803.0, 246.0), ('x', 1.05)), ('alcove arch top', (722.0, 85.0), ('x', 1.06)),
                   ('knob plate', (612.0, 110.0), ('x', 1.10)), ('cup holder round cup', (510.0, 285.0), ('x', 1.06)), ('CB panel centre', (230.0, 320.0), ('x', 1.10)),
                   ('big door panel centre', (915.0, 140.0), ('x', 1.0)), ('console/wall junction @alcove', (627.0, 318.0), ('x', 1.09))):
    print('%-28s' % nm, ray(px, pl))
json.dump(dict(R=R.tolist(), C=C.tolist(), f=float(f), pp=pp.tolist(), W=W, H=H, slope=float(s)), open('cam_tmj7_%s.json' % WD, 'w'))
