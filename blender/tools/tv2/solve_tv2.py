# camera for "top view 2.jpg" (B-3987 Hainan, drone, 1600x916) - pinhole, principal point at centre
import numpy as np, json
from scipy.optimize import least_squares
W, H = 1600, 916; PP = (W/2, H/2)
L = [("tipL", 1200.6, 246.3, 10.488, 11.12, 3.80, 1.0), ("tipR", 319.4, 730.0, -10.488, 11.12, 3.80, 1.0),
     ("htR", 377.0, 113.0, -3.33, 21.53, 7.09, 0.7), ("htL", 661.3, 27.5, 3.33, 21.53, 7.09, 0.7),
     ("tail", 534.5, 207.0, 0.0, 22.415, 3.165, 0.4),
     ("R01", 941.3, 658.3, -1.172, 6.608, 2.757, 1.0), ("R02", 911.3, 630.0, -1.172, 7.399, 2.757, 1.0),
     ("R03", 882.5, 603.0, -1.172, 8.188, 2.757, 1.0), ("R04", 855.0, 577.5, -1.172, 8.979, 2.757, 1.0),
     ("hatchR", 990.0, 705.0, -1.172, 5.450, 2.757, 1.0), ("R09", 732.5, 461.0, -1.172, 12.861, 2.757, 0.8),
     ("svcR", 698.0, 432.0, -1.20, 14.105, 2.515, 0.5),
     ("roofH", 1077.5, 664.5, 0.0, 4.52, 3.763, 1.0), ("tcas", 1052.5, 636.0, 0.0, 4.98, 3.86, 0.8)]
P3 = np.array([l[3:6] for l in L], float); P2 = np.array([l[1:3] for l in L], float); WT = np.array([l[6] for l in L])
def rotm(r):
    th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r/th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*K@K
def look(cam, tgt, up):
    f = np.array(tgt, float)-cam; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); return np.array([r, -u, f])
def proj(p, X, R0):
    R = rotm(p[0:3])@R0; Xc = (np.atleast_2d(X)-p[3:6])@R.T
    return np.c_[PP[0]+p[6]*Xc[:, 0]/Xc[:, 2], PP[1]+p[6]*Xc[:, 1]/Xc[:, 2]]
best = None
for C0 in [(-15, 0, 60), (-30, -10, 80), (-20, 10, 50), (-40, 5, 100), (-10, -5, 40)]:
    for up in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (1, 1, 0), (-1, -1, 0), (1, -1, 0), (-1, 1, 0)]:
        try: R0 = look(np.array(C0, float), (0, 11, 3), np.array(up, float))
        except Exception: continue
        for f0 in (1500, 3000, 6000):
            s = least_squares(lambda p: ((proj(p, P3, R0)-P2)*WT[:, None]).ravel(), np.r_[0, 0, 0, C0, f0], loss='soft_l1', f_scale=2)
            if best is None or s.cost < best[0].cost: best = (s, R0.copy())
s, R0 = best; p = s.x; q = proj(p, P3, R0); e = np.linalg.norm(q-P2, axis=1)
print("cam C", np.round(p[3:6], 2), "f", round(p[6], 1), "rms", round(float(np.sqrt(np.mean(e**2))), 2))
for l, ei, qi in zip(L, e, q): print(f"  {l[0]:8s} {ei:5.1f}  {np.round(qi,1)}")
R = rotm(p[0:3])@R0
json.dump(dict(R=R.tolist(), C=p[3:6].tolist(), f=float(p[6]), pp=PP, W=W, H=H), open('/home/claude/do328/tools/tv2/cam_tv2.json', 'w'))
