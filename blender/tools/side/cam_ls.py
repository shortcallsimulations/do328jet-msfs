# D-BADA "Side Spoilers.jpg" full pinhole camera from fuselage features (3D) -> back-projection onto the centre plane BL 0
import numpy as np, json, math
from scipy.optimize import least_squares
P3 = [(1.1961,5.1,2.59),(1.1964,5.86,2.59),(0.7304,5.48,3.45),(0.9191,5.48,1.73),(1.184,11.682,2.694),(1.184,12.242,2.694),
      (0.9891,11.962,3.179),(1.1639,11.962,2.209),(1.1719,11.218,2.757),(1.1719,12.861,2.757),(1.1719,13.982,2.757),(1.1728,14.729,2.757),
      (1.1862,15.33,2.675),(1.1136,16.27,2.675),(0.6651,15.8,3.47),(0.9361,15.8,1.88),
      (0.0,1.500,1.824),(0.0,22.415,3.165),(0.0,22.761,7.806)]
UV = [(216,351),(252,351),(234,304.3),(234,397.7),(580.7,340.5),(608,340.5),(594.3,316),(594.3,365),
      (553.3,336.7),(644,336.7),(706,336.7),(747.7,336.7),(779,347.5),(834.3,347.5),(806.7,303.3),(806.7,391.7),
      (11.7,388.3),(1172.7,306.7),(1184,57.3)]
W, H = 1200, 687
def R_from(a):
    yaw, pitch, roll = a
    # camera looking toward -X (at the LH side) by default: forward = (-1,0,0), right = (0,-1,0)?? image right = +STA -> right = (0,1,0)
    F0 = np.array([-1.0, 0, 0]); R0 = np.array([0, 1.0, 0]); U0 = np.array([0, 0, 1.0])
    def rot(v, k, t):
        k = k/np.linalg.norm(k); return v*math.cos(t)+np.cross(k, v)*math.sin(t)+k*np.dot(k, v)*(1-math.cos(t))
    F, Rr, U = F0, R0, U0
    F, Rr, U = rot(F, U0, yaw), rot(Rr, U0, yaw), rot(U, U0, yaw)
    F, Rr, U = rot(F, Rr, pitch), rot(Rr, Rr, pitch), rot(U, Rr, pitch)
    F, Rr, U = rot(F, F, roll), rot(Rr, F, roll), rot(U, F, roll)
    return F, Rr, U
def proj(X, p):
    C = p[0:3]; F, Rr, U = R_from(p[3:6]); f = p[6]; cx, cy = W/2+p[7], H/2+p[8]
    d = np.asarray(X)-C; z = d@F
    return np.array([cx+f*(d@Rr)/z, cy-f*(d@U)/z])
def res(p): return np.concatenate([proj(X, p)-np.array(u) for X, u in zip(P3, UV)])
best = None
for dist in (60, 120, 250):
    for f in (2000, 4000, 8000):
        p0 = [dist, 12.0, 2.8, 0, 0, 0, f, 0, 0]
        r = least_squares(res, p0, bounds=([5, -20, -10, -0.8, -0.5, -0.3, 300, -1, -1], [500, 40, 20, 0.8, 0.5, 0.3, 60000, 1, 1]), max_nfev=20000)
        if best is None or r.cost < best.cost: best = r
p = best.x; e = res(p).reshape(-1, 2)
print("cam", np.round(p[:3], 2), "yaw/pitch/roll deg", np.round(np.degrees(p[3:6]), 2), "f", round(p[6]), "rms px", round(float(np.sqrt((e**2).mean())), 2))
print(np.round(e, 1))
json.dump(list(map(float, p)), open('cam_ls.json', 'w'))
def ray(u, v):
    C = p[0:3]; F, Rr, U = R_from(p[3:6]); f = p[6]; cx, cy = W/2+p[7], H/2+p[8]
    d = F+(u-cx)/f*Rr-(v-cy)/f*U; return C, d/np.linalg.norm(d)
def on_plane_x(u, v, x0=0.0):
    C, d = ray(u, v); t = (x0-C[0])/d[0]; return C+t*d
