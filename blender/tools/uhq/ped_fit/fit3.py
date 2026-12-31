import json, math, numpy as np
from scipy.optimize import least_squares
J = json.load(open('/mnt/user-data/outputs/mp3/camB_half.json'))
R = np.array(J['R']); C = np.array(J['C']); f = J['f']; pp = J['pp']
def proj(P):
    d = R @ (np.array(P)-C); return np.array([pp[0]+f*d[0]/d[2], pp[1]+f*d[1]/d[2]])
HPX, HX0, YT = 2411.0, 868.0, 205.0
def P3(prof, x, y, d=0.0):
    yz = prof((y-YT)/HPX); return ((HX0-x)/HPX, yz[0], yz[1]+d)
FEAT = [  # handout x, y, photo u (or None), photo v, weight
    (868, 205, None, 862, 1), (868, 258, None, 876, 1), (868, 300, None, 901, 1), (868, 490, None, 966, 1), (868, 523, None, 977, 1),
    (868, 690, None, 1045, 1), (870, 818, None, 1088, 1),
    (603, 1322, 920, 1215, 1), (580, 1380, 902, 1252, 1), (842, 1322, 1047, 1215, 1),
    (599, 1130, 925, 1125, 1), (599, 1197, 925, 1139, 1),
    (868, 1550, None, 1378, 1), (868, 1817, None, 1522, 1), (868, 1897, None, 1562, 1), (725, 1940, 957, 1587, 1), (790, 1940, 1007, 1587, 1),
    (1075, 1480, 1190, 1337, 0.5), (1145, 1503, 1230, 1364, 0.5)]
def make2(p, Yq=905.0, Ya=1550.0):
    top_y, top_z, af, Rr, th0, aq, aa = p
    A_F, TH0, AQ, A_A = map(math.radians, (af, th0, aq, aa))
    Sq = (Yq-YT)/HPX; Sa = (Ya-YT)/HPX
    TOP = np.array([top_y, top_z]); dF = np.array([math.cos(A_F), -math.sin(A_F)]); FE = TOP+Sq*dF
    QC = FE-Rr*np.array([math.sin(TH0), math.cos(TH0)]); Sarc = Sq+Rr*(AQ-TH0)
    QE = QC+Rr*np.array([math.sin(AQ), math.cos(AQ)]); dQ = np.array([math.cos(AQ), -math.sin(AQ)])
    AE = QE+max(0, Sa-Sarc)*dQ; dA = np.array([math.cos(A_A), -math.sin(A_A)])
    def prof(s):
        if s < Sq: return TOP+s*dF
        if s < Sarc: th = TH0+(s-Sq)/Rr; return QC+Rr*np.array([math.sin(th), math.cos(th)])
        if s < Sa: return QE+(s-Sarc)*dQ
        return AE+(s-Sa)*dA
    return prof, dict(FE=FE, QC=QC, QE=QE, AE=AE, arc_len=round(Rr*(AQ-TH0), 3), plane_len=round(Sa-Sarc, 3))
def res(p, feat=FEAT):
    prof, _ = make2(p); r = []
    for x, y, u, v, w in feat:
        q = proj(P3(prof, x, y)); r.append((q[1]-v)*w)
        if u is not None: r.append((q[0]-u)*0.5*w)
    pen = []
    _, inf = make2(p); pen.append(min(0, inf['plane_len'])*1000)
    return np.array(r+pen)
best = None
for th0 in (-60, -40, -20, 0):
    for aq in (40, 60, 75):
        q0 = [40.0, 0.10, th0, aq, 20.0]
        fn = lambda q: res([3.190, 2.410]+list(q))
        sol = least_squares(fn, q0, bounds=([20, 0.03, -85, 10, -10], [70, 0.6, 40, 89, 60]))
        if best is None or sol.cost < best.cost: best = sol
p = [3.190, 2.410]+list(best.x); prof, info = make2(p); r = res(p)
print('fit', np.round(p, 3), 'rms %.1f' % np.sqrt((r**2).mean()))
print('  ', {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else v) for k, v in info.items()}, 'end', np.round(prof((2085-YT)/HPX), 3))
for x, y, u, v, w in FEAT:
    q = proj(P3(prof, x, y)); print('   (%4d,%4d) photo (%s, %d) model (%.0f, %.0f)' % (x, y, u, v, q[0], q[1]))
# sample the profile
print([tuple(np.round(prof(s), 3)) for s in np.arange(0, 0.78, 0.05)])
json.dump(p, open('fit3.json', 'w'))
