import numpy as np, math, json
from scipy.optimize import least_squares
def ws_y(x, z): return 2.770+0.869262*(x-0.06)+1.07846*(z-2.836)
def ws(x, z, s): return (s*x, ws_y(x, z), z)
P3 = [ws(0.8243, 2.8674, -1), ws(0.06, 2.836, -1), ws(0.06, 3.2378, -1), ws(0.6216, 3.2641, -1),
      ws(0.06, 2.836, 1), ws(0.8243, 2.8674, 1), ws(0.6216, 3.2641, 1), ws(0.06, 3.2378, 1),
      (-3.556, 7.146, 2.855), (3.556, 7.146, 2.855),
      (-1.81, 10.73, 0.85), (-1.43, 10.73, 0.85), (1.43, 10.73, 0.85), (1.81, 10.73, 0.85),
      (-0.155, 3.26, 0.787), (0.155, 3.26, 0.787)]
UV = [(524, 501), (604, 509), (604, 468.5), (543.5, 465), (616, 509), (697.5, 502.5), (677.5, 465), (616, 468.5),
      (231.5, 502.5), (982.5, 502.5), (415, 714), (457.5, 714), (752.5, 714), (795, 714), (590, 722.5), (627.5, 722.5)]
W, H = 1200, 812
def axes(yaw, pitch, roll):
    F = np.array([math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)])   # looking +Y (aft)
    R0 = np.cross(F, [0, 0, 1.0]); R0 /= np.linalg.norm(R0); U0 = np.cross(R0, F)
    return F, math.cos(roll)*R0+math.sin(roll)*U0, -math.sin(roll)*R0+math.cos(roll)*U0
def proj(X, p):
    C = p[0:3]; F, R, U = axes(*p[3:6]); f = p[6]; d = np.asarray(X)-C; z = d@F
    return np.array([W/2+p[7]+f*(d@R)/z, H/2+p[8]-f*(d@U)/z])
def res(p): return np.concatenate([proj(X, p)-np.array(u) for X, u in zip(P3, UV)])
best = None
for D in (-60, -120, -250):
    r = least_squares(res, [0, D, 2.5, 0, 0, 0, 8000, 0, 0], bounds=([-20, -1000, -5, -0.3, -0.3, -0.3, 500, -0.5, -0.5], [20, 0, 20, 0.3, 0.3, 0.3, 100000, 0.5, 0.5]))
    if best is None or r.cost < best.cost: best = r
p = best.x; e = res(p).reshape(-1, 2)
print("cam", np.round(p[:3], 2), "ypr", np.round(np.degrees(p[3:6]), 2), "f", round(p[6]), "rms", round(float(np.sqrt((e**2).mean())), 2))
print(np.round(e, 1)); json.dump(list(map(float, p)), open('cam_fff.json', 'w'))
