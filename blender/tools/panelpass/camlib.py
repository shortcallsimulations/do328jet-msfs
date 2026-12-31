import numpy as np, math
W, H = 2576, 1717; pp = np.array([W/2, H/2])
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    R0 = np.array([[-1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
    Ry = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]); Rz = np.array([[cc, sc, 0], [-sc, cc, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry @ R0
def proj(p, x):
    C = x[:3]; R = rot(*x[3:6]); f = x[6]; k1 = x[7]
    q = R @ (np.array(p)-C); u = f*q[:2]/q[2]; r2 = (u**2).sum()
    return pp + u*(1+k1*r2)
t8 = math.radians(8)
def P(u, v, d=0.0015):
    return tuple(np.array([0.0, 3.167, 2.540]) + u*np.array([1.0, 0, 0]) + v*np.array([0, -math.sin(t8), math.cos(t8)]) + d*np.array([0, math.cos(t8), math.sin(t8)]))
