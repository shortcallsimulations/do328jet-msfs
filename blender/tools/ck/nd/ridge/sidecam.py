import numpy as np, json, math
def R_from(a):
    yaw, pitch, roll = a
    F0 = np.array([-1.0, 0, 0]); R0 = np.array([0, 1.0, 0]); U0 = np.array([0, 0, 1.0])
    def rot(v, k, t):
        k = k/np.linalg.norm(k); return v*math.cos(t)+np.cross(k, v)*math.sin(t)+k*np.dot(k, v)*(1-math.cos(t))
    F, Rr, U = F0, R0, U0
    F, Rr, U = rot(F, U0, yaw), rot(Rr, U0, yaw), rot(U, U0, yaw)
    F, Rr, U = rot(F, Rr, pitch), rot(Rr, Rr, pitch), rot(U, Rr, pitch)
    F, Rr, U = rot(F, F, roll), rot(Rr, F, roll), rot(U, F, roll)
    return F, Rr, U
class SideCam:
    def __init__(self, p, W, H): self.p = np.array(p); self.W = W; self.H = H
    def proj(self, X):
        p = self.p; C = p[0:3]; F, Rr, U = R_from(p[3:6]); f = p[6]; cx, cy = self.W/2+p[7], self.H/2+p[8]
        d = np.atleast_2d(X)-C; z = d@F
        return np.stack([cx+f*(d@Rr)/z, cy-f*(d@U)/z], 1)
LS = SideCam(json.load(open('/home/claude/do328/tools/side/cam_ls.json')), 1200, 687)
BADA = SideCam(json.load(open('/home/claude/do328/tools/side/cam_bada.json')), 1800, 1212)
