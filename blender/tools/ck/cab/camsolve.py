# Cabin photo cameras: pinhole + one radial term (k1, normalised by the half-diagonal), principal point at the image centre.
# Model frame = Blender main file: x = BL (left +), y = STA (aft +), z = WL (up).
# Camera: yaw about z (0 = looking forward, i.e. toward -y), pitch (+ = up), roll; x = [Cx, Cy, Cz, yaw, pitch, roll, f, k1].
import numpy as np, math, json, itertools
from scipy.optimize import least_squares
WIN_L = [6.609, 7.403, 8.195, 8.988, 9.800, 10.319, 11.216, 12.861, 13.981, 14.730]          # LH (x +1.149) glass centres, WL 2.76
WIN_R = [6.609, 7.403, 8.195, 8.988, 9.800, 10.319, 11.216, 12.038, 12.861]                 # RH (x -1.149)
EXIT_L = 11.962                                                                               # LH Type III exit window (approx centre)
def R_of(yaw, pitch, roll):
    # camera axes in world: forward f, right r, down d
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    f = np.array([-sy * cp, -cy * cp, sp])                      # yaw 0 -> (0, -1, 0) (forward along -STA)
    r0 = np.array([-cy, sy, 0.0])                               # right of forward-looking camera = -x (RH)
    u0 = np.cross(r0, f)                                        # up
    cr, sr = math.cos(roll), math.sin(roll)
    r = cr * r0 + sr * u0; u = -sr * r0 + cr * u0
    return np.array([r, -u, f])                                 # rows: x right, y down, z forward
def project(P, x, W, H):
    C = x[:3]; R = R_of(*x[3:6]); f = x[6]; k1 = x[7]
    q = (np.atleast_2d(P) - C) @ R.T
    u = q[:, :2] / q[:, 2:3]
    rr = (u ** 2).sum(1, keepdims=True) * (f / (0.5 * math.hypot(W, H))) ** 2
    u = u * (1 + k1 * rr)
    return np.c_[W / 2 + f * u[:, 0], H / 2 + f * u[:, 1]], q[:, 2]
def solve(obs, W, H, x0s=None, k1=True, bounds=None):
    P = np.array([o[0] for o in obs], float); I = np.array([o[1] for o in obs], float)
    def res(x):
        p, zf = project(P, x, W, H); r = (p - I).ravel()
        return np.r_[r, 50 * np.minimum(zf, 0.05)]
    lb = [-1.2, 4.5, 1.2, -math.pi, -1.2, -0.6, 150, -0.6 if k1 else -1e-6]; ub = [1.2, 16.5, 3.6, math.pi, 1.2, 0.6, 6000, 0.6 if k1 else 1e-6]
    if bounds: lb, ub = bounds
    best = None
    for x0 in (x0s or []):
        x0 = np.clip(np.array(x0, float), np.array(lb) + 1e-6, np.array(ub) - 1e-6)
        r = least_squares(res, x0, bounds=(lb, ub), method='trf', max_nfev=4000)
        if best is None or r.cost < best.cost: best = r
    x = best.x; p, _ = project(P, x, W, H); e = np.linalg.norm(p - I, axis=1)
    return x, float(np.sqrt((e ** 2).mean())), e
def win_pt(side, sta, wl=2.76, bl=1.149): return np.array([bl if side == 'L' else -bl, sta, wl])
def cam_json(x, W, H):
    R = R_of(*x[3:6]); return {'C': list(map(float, x[:3])), 'R': R.tolist(), 'f': float(x[6]), 'k1': float(x[7]), 'W': W, 'H': H,
                               'yaw_deg': math.degrees(x[3]), 'pitch_deg': math.degrees(x[4]), 'roll_deg': math.degrees(x[5])}
def blender_matrix(x):
    """4x4 camera matrix (Blender camera looks down its -Z, +Y up)"""
    R = R_of(*x[3:6]); M = np.eye(4); M[:3, 0] = R[0]; M[:3, 1] = -R[1]; M[:3, 2] = -R[2]; M[:3, 3] = x[:3]; return M.tolist()
