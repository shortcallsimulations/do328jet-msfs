# v3: AIRFLOW face corners, yoke trim switch, console inboard face = plane x 0.82 between the floor (z 2.04) and the top (2.405):
# top-edge and bottom-edge image points with free STA, the console's aft-end vertical edge (one STA, top + bottom corner),
# door centre ~ hatch centre (weak).  -> cam_tmj.json + derived positions
import numpy as np, json, math, sys
from scipy.optimize import least_squares
W, H = 1150, 760; pp = np.array([578.0, 385.0])
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    R0 = np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
    Ry = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]); Rz = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ R0
def proj(p, x):
    C = x[:3]; R = rot(*x[3:6]); f = x[6]; q = R @ (np.array(p)-C); return pp+f*q[:2]/q[2], q[2]
XI, ZT, ZF = 0.82, 2.405, 2.04
FIX = [((0.820, 3.1854, 2.523), (1020.0, 243.0), 1.0), ((0.820, 3.2020, 2.405), (982.0, 322.0), 1.0), ((0.918, 3.1854, 2.523), (945.0, 207.0), 0.6),
       ((0.5514, 3.4505, 2.7434), (1077.0, 178.0), 0.6), ((1.10, 3.719, 2.576), (695.0, 150.0), float(sys.argv[1]) if len(sys.argv) > 1 else 0.3)]
TOP = [(700.0, 428.0), (800.0, 393.0), (900.0, 353.0), (950.0, 333.0)]
BOT = [(700.0, 635.0), (775.0, 600.0), (900.0, 545.0), (1000.0, 503.0)]
AFT = [((612.0, 458.0), ZT), ((625.0, 668.0), ZF)]
NT, NB = len(TOP), len(BOT)
def res(x):
    r = []
    for p, o, w in FIX:
        u, z = proj(p, x[:7]); r += list(w*(u-np.array(o)))
    k = 7
    for o in TOP: u, z = proj((XI, x[k], ZT), x[:7]); r += list(u-np.array(o)); k += 1
    for o in BOT: u, z = proj((XI, x[k], ZF), x[:7]); r += list(u-np.array(o)); k += 1
    for o, zz in AFT: u, z = proj((XI, x[k], zz), x[:7]); r += list(u-np.array(o))
    return np.array(r)
best = None
for cx in (-0.6, -0.2, 0.2):
    for cy in (4.3, 4.8, 5.4):
        for yaw in (-1.2, -0.8, -0.4):
            for f0 in (600, 900, 1400):
                x0 = np.concatenate([[cx, cy, 3.1, yaw, -0.5, -0.1, f0], np.linspace(3.9, 3.3, NT), np.linspace(3.9, 3.3, NB), [4.1]])
                lb = [-1.0, 3.6, 2.5, -2.5, -1.5, -0.6, 250]+[2.9]*(NT+NB+1); ub = [1.0, 7.0, 4.2, 1.0, 0.5, 0.6, 4000]+[5.5]*(NT+NB+1)
                r = least_squares(res, x0, method='trf', bounds=(lb, ub))
                if best is None or r.cost < best.cost: best = r
x = best.x; R = rot(*x[3:6]); C = x[:3]; f = x[6]
fr = best.fun.reshape(-1, 2); print('C', np.round(C, 3), 'f', round(f), 'ang', np.round(np.degrees(x[3:6]), 1), 'rms px', round(float(np.sqrt((fr**2).sum(1).mean())), 1))
print('top STA', np.round(x[7:7+NT], 3), 'bot STA', np.round(x[7+NT:7+NT+NB], 3), 'console aft end STA', round(x[-1], 3))
for p, o, w in FIX: u, z = proj(p, x[:7]); print('  ', o, '->', np.round(u, 1))
json.dump(dict(R=R.tolist(), C=C.tolist(), f=float(f), pp=pp.tolist(), W=W, H=H), open('cam_tmj.json', 'w'))
def ray(px, plane):
    d = R.T @ np.array([(px[0]-pp[0])/f, (px[1]-pp[1])/f, 1.0])
    if plane[0] == 'z': t = (plane[1]-C[2])/d[2]
    else: t = (plane[1]-C[0])/d[0]
    return np.round(C+t*d, 3)
for nm, px, pl in (('tiller base centre', (740.0, 380.0), ('z', 2.405)), ('round hole aft of tiller', (657.0, 380.0), ('z', 2.405)),
                   ('top seam at inboard edge', (735.0, 418.0), ('z', 2.405)), ('side seam top', (808.0, 395.0), ('x', 0.82)),
                   ('grille aft-top', (652.0, 517.0), ('x', 0.82)), ('grille fwd-bottom', (705.0, 640.0), ('x', 0.82))):
    print(nm, ray(px, pl))
u, z = proj((1.10, 3.719, 2.576), x[:7]); print('hatch centre (model) ->', np.round(u, 1))
print('photo door centre on wall x=1.10:', ray((695.0, 150.0), ('x', 1.10)))
print('photo alcove bottom corners on x=1.09/1.05:', ray((627.0, 259.0), ('x', 1.09)), ray((803.0, 246.0), ('x', 1.05)))
print('photo knob plate centre on x=1.10:', ray((612.0, 110.0), ('x', 1.10)))
print('console/wall junction under the alcove (627,318) on x=1.09:', ray((627.0, 318.0), ('x', 1.09)))
