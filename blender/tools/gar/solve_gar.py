# camera for "gear almost retracted.jpg" (D-BGAL, from below RH, 1200x812)
import numpy as np, json
from scipy.optimize import least_squares
W, H = 1200, 812; PP = (W/2, H/2); X = -1.172; Z = 2.757
L = [("hatch", 781.7, 210.0, X, 5.450, Z, 1.0), ("W1", 736.0, 249.0, X, 6.608, Z, 1.0), ("W2", 708.3, 272.3, X, 7.399, Z, 1.0),
     ("W3", 680.7, 296.0, X, 8.188, Z, 1.0), ("W4", 653.3, 320.0, X, 8.979, Z, 1.0), ("W5", 625.0, 344.0, X, 9.796, Z, 1.0),
     ("W6", 605.0, 361.0, X, 10.321, Z, 1.0), ("W7", 575.0, 388.3, X, 11.218, Z, 1.0), ("W8", 546.0, 411.7, X, 12.040, Z, 1.0),
     ("W9", 517.3, 436.7, X, 12.861, Z, 1.0),
     ("inR", 592.0, 228.0, -3.556, 7.146, 2.90, 0.7), ("inL", 938.0, 314.0, 3.556, 7.146, 2.90, 0.7),
     ("tipR", 108.0, 210.0, -10.488, 11.12, 3.80, 0.8), ("tipL", 1121.0, 449.0, 10.488, 11.12, 3.80, 0.8),
     ("nose", 993.0, 160.0, 0.0, 1.498, 1.824, 0.5), ("cone", 248.0, 703.0, 0.0, 22.415, 3.165, 0.4)]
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
for C0 in [(-60, 0, -60), (-40, 20, -80), (-80, -20, -40), (-30, 10, -100), (-100, 0, -100), (-20, -30, -60)]:
    for up in [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)]:
        try: R0 = look(np.array(C0, float), (0, 11, 3), np.array(up, float))
        except Exception: continue
        for f0 in (2000, 5000, 10000):
            s = least_squares(lambda p: ((proj(p, P3, R0)-P2)*WT[:, None]).ravel(), np.r_[0, 0, 0, C0, f0], loss='soft_l1', f_scale=2, max_nfev=400)
            if best is None or s.cost < best[0].cost: best = (s, R0.copy())
s, R0 = best; p = s.x; q = proj(p, P3, R0); e = np.linalg.norm(q-P2, axis=1)
print("cam C", np.round(p[3:6], 2), "f", round(p[6], 1), "rms", round(float(np.sqrt(np.mean(e**2))), 2))
for l, ei in zip(L, e): print(f"  {l[0]:6s} {ei:5.1f}")
R = rotm(p[0:3])@R0
json.dump(dict(R=R.tolist(), C=p[3:6].tolist(), f=float(p[6]), pp=PP, W=W, H=H), open('/home/claude/do328/tools/gar/cam_gar.json', 'w'))
