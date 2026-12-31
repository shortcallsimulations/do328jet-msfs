# DO328JET - camera solve for the TMJ Furnishing p25 photo (LH console, seat removed); crop coords of tmj_photo.png
# (refphotos/tiller/tmj_furnishing_p25_console.png crop (0,1000)-(1150,1760)).  Anchors: document alcove opening (behind the exterior
# hatch - airframe), AIRFLOW face corners, yoke trim switch.  Usage: python3 solve_tmj.py -> cam_tmj.json
import numpy as np, json, math
from scipy.optimize import least_squares
OBS = [  # (world point, image px, weight)
    ((1.0967, 3.8560, 2.3762), (627.0, 259.0), 1.0),   # alcove opening aft-bottom corner
    ((1.0471, 3.6018, 2.3762), (803.0, 246.0), 1.0),   # fwd-bottom (outer edge of the forward reveal)
    ((1.0222, 3.7391, 2.6683), (722.0, 85.0), 0.7),    # arch top
    ((1.0685, 3.8618, 2.5418), (630.0, 172.0), 0.7),   # aft edge at the springline
    ((0.820, 3.1854, 2.523), (1020.0, 243.0), 1.0),    # AIRFLOW face top-inboard
    ((0.820, 3.2020, 2.405), (982.0, 322.0), 1.0),     # face bottom-inboard (console top front-inboard corner)
    ((0.918, 3.1854, 2.523), (945.0, 207.0), 0.7),     # face top-outboard
    ((0.5514, 3.4505, 2.7434), (1077.0, 178.0), 0.6),  # yoke LH trim switch
]
W, H = 1150, 760; pp = np.array([578.0, 385.0])
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    R0 = np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
    Ry = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]); Rz = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ R0
def proj(p, x):
    C = x[:3]; R = rot(*x[3:6]); f = x[6]; q = R @ (np.array(p)-C); return pp+f*q[:2]/q[2], q[2]
def res(x):
    r = []
    for p, o, w in OBS:
        u, z = proj(p, x); r += list(w*(u-np.array(o)))
        if z < 0.05: r += [1e3]
        else: r += [0.0]
    return np.array(r)
best = None
for cx in (0.0, 0.3, 0.6):
    for cy in (4.2, 4.6, 5.0):
        for yaw in (-1.0, -0.6, -0.2):
            for f0 in (600, 900, 1300):
                x0 = np.array([cx, cy, 3.2, yaw, -0.6, 0.0, f0])
                r = least_squares(res, x0, method='trf', bounds=([-0.6, 3.6, 2.5, -2.5, -1.5, -0.6, 250], [1.0, 6.0, 4.2, 1.0, 0.5, 0.6, 4000]))
                if best is None or r.cost < best.cost: best = r
x = best.x; R = rot(*x[3:6])
print('C', np.round(x[:3], 3), 'f', round(x[6]), 'ang', np.round(np.degrees(x[3:6]), 1), 'rms', round(math.sqrt(2*best.cost/len(OBS)), 2))
for p, o, w in OBS:
    u, z = proj(p, x); print('  ', o, '->', np.round(u, 1))
json.dump(dict(R=R.tolist(), C=x[:3].tolist(), f=float(x[6]), pp=pp.tolist(), W=W, H=H), open('cam_tmj.json', 'w'))
# projections of candidate features for the comparison
for nm, p in (('tiller axis @console top (model)', (0.885, 3.47, 2.405)), ('console aft end inboard top (model)', (0.82, 4.54, 2.405)),
              ('CB panel centre (model)', (1.08, 4.46, 2.70)), ('cup holder (model)', (1.08, 4.24, 2.465))):
    u, z = proj(p, x); print(nm, np.round(u, 1))
