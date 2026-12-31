import numpy as np, math
def look_view(name, C, T, fov_deg, W=1600, H=1000, roll_deg=0.0, **kw):
    C = np.array(C, float); T = np.array(T, float); F = T - C; F /= np.linalg.norm(F)
    R0 = np.cross(F, [0, 0, 1.0]); R0 /= np.linalg.norm(R0); U0 = np.cross(R0, F)
    r = math.radians(roll_deg); Rt = math.cos(r) * R0 + math.sin(r) * U0; U = -math.sin(r) * R0 + math.cos(r) * U0
    M = np.eye(4); M[:3, 0] = Rt; M[:3, 1] = U; M[:3, 2] = -F; M[:3, 3] = C
    lens = 18.0 / math.tan(math.radians(fov_deg) / 2)            # horizontal fov, 36 mm sensor
    v = dict(name=name, M=M.tolist(), lens=lens, shift=[0.0, 0.0], fit='HORIZONTAL', W=W, H=H, scale=1.0, regions=[])
    v.update(kw); return v
