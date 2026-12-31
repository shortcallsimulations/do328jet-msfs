import numpy as np, json, math
from scipy.optimize import least_squares
S = json.load(open('/tmp/claude-0/uhq/screens.json'))
P0 = np.array([0.0, 3.167, 2.540]); t = math.radians(8.0)
UP = np.array([0.0, -math.sin(t), math.cos(t)]); N = np.array([0.0, math.cos(t), math.sin(t)]); EX = np.array([1.0, 0, 0])
SW, SH, DS = 0.1778, 0.2032, 0.010            # 7 x 8 in screen, 10 mm in front of the panel face
W, H = 5820, 3825; pp = np.array([W/2, H/2])
def pt(u, v, d=DS): return P0+u*EX+v*UP+d*N
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    R0 = np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
    Ry = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]); Rz = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ R0
def proj(p, cam):
    C = cam[:3]; R = rot(*cam[3:6]); f = cam[6]; k1 = cam[7]
    q = R @ (p-C); x, y = q[0]/q[2], q[1]/q[2]; r2 = x*x+y*y; s = 1+k1*r2
    return pp+f*np.array([x*s, y*s])
names = ['MFD_L', 'EICAS', 'MFD_R', 'PFD_L', 'PFD_R']
def corners(u, v):     # image tl/tr/bl/br <-> panel (u+, v+) etc. (u positive = image left)
    return {'tl': pt(u+SW/2, v+SH/2), 'tr': pt(u-SW/2, v+SH/2), 'bl': pt(u+SW/2, v-SH/2), 'br': pt(u-SW/2, v-SH/2)}
def unpack(x):
    cam = x[:8]; uv = {'EICAS': (0.0, 0.016)}
    for i, n in enumerate(['MFD_L', 'MFD_R', 'PFD_L', 'PFD_R']): uv[n] = (x[8+2*i], x[9+2*i])
    return cam, uv
def res(x, use_k=True):
    cam, uv = unpack(x)
    if not use_k: cam = cam.copy(); cam[7] = 0
    r = []
    for n in names:
        C = corners(*uv[n])
        for cn in ('tl', 'tr', 'bl', 'br'):
            if cn in S[n]: r.append(proj(C[cn], cam)-np.array(S[n][cn]))
    return np.concatenate(r)
best = None
for y0 in (4.3, 4.8, 5.3):
    for f0 in (2500, 3500, 5000):
        x0 = np.array([0.0, y0, 2.8, 0.0, -0.15, 0.0, f0, 0.0, 0.31, 0.016, -0.31, 0.016, 0.534, 0.016, -0.534, 0.016])
        lb = [-0.5, 3.6, 2.2, -0.6, -0.9, -0.3, 800, -0.5]+[-1, -0.1]*4; ub = [0.5, 7.0, 3.6, 0.6, 0.6, 0.3, 12000, 0.5]+[1, 0.2]*4
        r = least_squares(res, x0, bounds=(lb, ub))
        if best is None or r.cost < best.cost: best = r
x = best.x; cam, uv = unpack(x)
n = len(best.fun)//2
print('C', np.round(cam[:3], 4), 'angles', np.round(np.degrees(cam[3:6]), 2), 'f', round(cam[6], 1), 'k1', round(cam[7], 4), 'rms px', round(math.sqrt(np.mean(best.fun**2)*2), 2), 'n pts', n)
for k, v in uv.items(): print(k, np.round(v, 4))
json.dump(dict(cam=cam.tolist(), uv={k: list(v) for k, v in uv.items()}, W=W, H=H), open('/tmp/claude-0/uhq/cam.json', 'w'))
# residuals per point
r = best.fun.reshape(-1, 2); print('max resid', np.round(np.abs(r).max(), 2))
