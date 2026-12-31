# camera for "cowling and engine.webp" (LH engine close-up, 2560x1571)
import numpy as np, json, math
from scipy.optimize import least_squares
G = {}; exec(open('/home/claude/do328/eng_geom.py').read(), G)
W, H = 2560, 1571; PP = (W/2, H/2)
def nac(x, phi_deg, dr=0.0):
    ph = math.radians(phi_deg); r = G['r_oml'](x, ph)+dr; return (3.556+r*math.sin(ph), x, 2.90+r*math.cos(ph))
def skin_x(z): return math.sqrt(max(1.2**2-(z-2.5)**2, 0))
L = [("spinner", 1049, 811, (3.556, 7.6228, 2.90), 1.0),
     ("louv141", 1360, 1264, nac(7.50, 141), 0.7), ("louv150", 1245, 1372, nac(7.50, 150), 1.0), ("louv159", 1115, 1435, nac(7.50, 159), 1.0),
]
J1 = [(1480, 250), (1520, 400), (1560, 550), (1580, 700), (1590, 850)]
P3 = np.array([l[3] for l in L], float); P2 = np.array([l[1:3] for l in L], float); WT = np.array([l[4] for l in L])
RING = np.array([nac(7.66, a) for a in np.linspace(-10, 200, 211)])
TH = [(407, 893), (579, 364), (850, 286), (1107, 364), (1200, 693), (1193, 1007), (993, 1200), (679, 1200), (464, 1079)]
THR = np.array([(3.556+0.383*np.sin(a), 7.241, 2.90+0.383*np.cos(a)) for a in np.linspace(0, 2*np.pi, 361)])
def rotm(r):
    th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r/th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*K@K
def look(cam, tgt, up):
    f = np.array(tgt, float)-cam; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); return np.array([r, -u, f])
def proj(p, X, R0):
    R = rotm(p[0:3])@R0; Xc = (np.atleast_2d(X)-p[3:6])@R.T
    return np.c_[PP[0]+p[6]*Xc[:, 0]/Xc[:, 2], PP[1]+p[6]*Xc[:, 1]/Xc[:, 2]]
def res(p, R0):
    a = ((proj(p, P3, R0)-P2)*WT[:, None]).ravel()
    q = proj(p, RING, R0); b = [np.min(np.linalg.norm(q-np.array(j), axis=1))*0.7 for j in J1]
    q2 = proj(p, THR, R0); c = [np.min(np.linalg.norm(q2-np.array(j), axis=1))*0.7 for j in TH]
    return np.r_[a, b, c]
best = None
for C0 in [(4.0, 5.4, 2.3), (4.4, 5.8, 2.2), (3.8, 6.0, 2.6)]:
    R0 = look(np.array(C0, float), (3.556, 7.6, 2.9), np.array((0, 0, 1.0)))
    for f0 in (1500, 2500):
        s = least_squares(res, np.r_[0, 0, 0, C0, f0], args=(R0,), loss='soft_l1', f_scale=3, x_scale=[0.1,0.1,0.1,0.5,0.5,0.5,500], max_nfev=300)
        if best is None or s.cost < best[0].cost: best = (s, R0.copy())
s, R0 = best; p = s.x; e = res(p, R0)
print("cam C", np.round(p[3:6], 3), "f", round(p[6], 1), "res", np.round(e, 1))
R = rotm(p[0:3])@R0
json.dump(dict(R=R.tolist(), C=p[3:6].tolist(), f=float(p[6]), pp=PP, W=W, H=H), open('/home/claude/do328/tools/ce/cam_ce.json', 'w'))
