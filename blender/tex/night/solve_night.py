# DO328JET - camera solve for the author's night photo of the glareshield underside (refphotos/glareshield/gs_underside_night.jpg,
# 1534 x 1282, N328MM).  Model points are the CURRENT (registered) scene; photo points read on gridded crops.
import numpy as np, cv2, json, math
from scipy.optimize import least_squares
W, H = 1534, 1282
PTS = [  # name, model xyz (m; +X left, +Y aft, +Z up), photo px, weight
    ('compass',      (0.0, 3.2934, 3.2077),      (735.0, 767.0), 1.0),
    ('slip_L',       (0.464, 3.1542, 2.7806),    (347.5, 1002.5), 0.0),
    ('slip_R',       (-0.464, 3.1542, 2.7806),   (1102.5, 1015.0), 0.0),
    ('flood_in_L',   (0.152, 3.2215, 2.8088),    (642.5, 1004.0), 1.0),
    ('flood_in_R',   (-0.152, 3.2215, 2.8088),   (822.5, 1006.0), 1.0),
    ('ws_top_out_L', (0.59, 3.735, 3.22),        (232.0, 572.0), 0.15),
    ('ws_top_out_R', (-0.59, 3.735, 3.22),       (1220.0, 610.0), 0.15),
    ('ws_bot_out_L', (0.80, 3.475, 2.86),        (152.0, 865.0), 0.15),
    ('ws_bot_out_R', (-0.80, 3.475, 2.86),       (1282.0, 885.0), 0.15),
    ('ohp_low_L',    (0.148, 3.381, 3.205),      (623.0, 720.0), 1.0),
    ('ohp_low_R',    (-0.156, 3.381, 3.205),     (847.0, 728.0), 1.0),
    ('du_MFD_L_c',   (0.2725, 3.150, 2.666),     (545.0, 1125.0), 0.5),
    ('du_EICAS_c',   (0.0, 3.150, 2.666),        (732.0, 1125.0), 0.8),
    ('du_MFD_R_c',   (-0.2725, 3.150, 2.666),    (915.0, 1125.0), 0.5),
]
X = np.array([p[1] for p in PTS], float); U = np.array([p[2] for p in PTS], float); Wt = np.array([p[3] for p in PTS])
def rmat(r): return cv2.Rodrigues(np.asarray(r, float))[0]
def proj(x, P):
    R = rmat(x[:3]); C = x[3:6]; f = x[6]; k1 = x[7]
    q = (R @ (P-C).T).T; uv = q[:, :2]/q[:, 2:3]
    r2 = (uv**2).sum(1, keepdims=True); uv = uv*(1+k1*r2)
    return np.array([W/2, H/2])+f*uv, q[:, 2]
def res(x):
    u, z = proj(x, X); return ((u-U)*Wt[:, None]).ravel()
best = None
import itertools
for (Yc, Zc, pd, f0) in itertools.product((4.4, 4.7, 5.0), (1.7, 1.9, 2.1, 2.3), (40, 50, 58), (900, 1200, 1500)):
    p = math.radians(pd); Rr = np.array([[-1, 0, 0], [0, -math.sin(p), -math.cos(p)], [0, -math.cos(p), math.sin(p)]], float)
    x0 = np.r_[cv2.Rodrigues(Rr)[0].ravel(), 0.0, Yc, Zc, f0, 0.0]
    r = least_squares(res, x0, bounds=([-np.pi]*3+[-0.4, 3.6, 1.5, 350, -0.35], [np.pi]*3+[0.4, 5.3, 3.0, 2500, 0.35]))
    if best is None or r.cost < best.cost: best = r
for f0 in ():
    K = np.array([[f0, 0, W/2], [0, f0, H/2], [0, 0, 1]], float)
    ok, rv, tv = cv2.solvePnP(X, U, K, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok: continue
    R = rmat(rv.ravel()); C = -R.T @ tv.ravel()
    x0 = np.r_[rv.ravel(), C, f0, 0.0]
    x0[3:6] = np.clip(x0[3:6], [-0.4, 3.65, 1.65], [0.4, 5.2, 2.95]); x0[6] = f0
    r = least_squares(res, x0, bounds=([-np.pi]*3+[-0.4, 3.6, 1.5, 350, -0.35], [np.pi]*3+[0.4, 5.3, 3.0, 2500, 0.35]))
    if best is None or r.cost < best.cost: best = r
x = best.x; u, z = proj(x, X); R = rmat(x[:3])
e = np.linalg.norm(u-U, axis=1)
print('C', np.round(x[3:6], 3), 'f', round(x[6], 1), 'k1', round(x[7], 4), 'rms px', round(float(np.sqrt((e**2).mean())), 1))
fwd = R[2]; print('view dir (world)', np.round(fwd, 3), 'pitch up deg', round(math.degrees(math.asin(fwd[2])), 1))
for p, uu, ee in zip(PTS, u, e): print('%-14s %7.1f %7.1f  err %5.1f' % (p[0], uu[0], uu[1], ee))
# camera rows (x right, y down, z fwd) for _camrend: pinhole only; k1 handled by undistorting the photo
json.dump(dict(name='night_us', R=R.tolist(), C=x[3:6].tolist(), f=float(x[6]), W=W, H=H, k1=float(x[7])), open('cam_night.json', 'w'), indent=1)
