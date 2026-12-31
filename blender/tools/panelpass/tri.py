import numpy as np, json, sys
from ucam import cam as UC, rot, pp as UPP
cb = json.load(open('/mnt/user-data/uploads/DO328 Jet/Model/scripts/tools/uhq/camB_half.json'))
RB = np.array(cb['R']); CB_ = np.array(cb['C']); fB = cb['f']; ppB = np.array(cb['pp'])
RU = rot(*UC[3:6]); CU = UC[:3]; fU = UC[6]; k1 = UC[7]
def rayB(px):
    q = np.array([(px[0]/2-ppB[0])/fB, (px[1]/2-ppB[1])/fB, 1.0]); d = RB.T @ q; return CB_, d/np.linalg.norm(d)
def rayU(px):
    t = (np.array(px)-UPP)/fU; xn = t.copy()
    for _ in range(30): xn = t/(1+k1*(xn**2).sum())
    q = np.array([xn[0], xn[1], 1.0]); d = RU.T @ q; return CU, d/np.linalg.norm(d)
def tri(a, b):
    (p1, d1), (p2, d2) = a, b; w = p1-p2; A = np.array([[d1@d1, -d1@d2], [d1@d2, -d2@d2]]); r = np.array([-w@d1, -w@d2])
    s, t = np.linalg.solve(A, r); q1 = p1+s*d1; q2 = p2+t*d2; return (q1+q2)/2, np.linalg.norm(q1-q2)
if __name__ == '__main__':
    P = [('AIRFLOW label L', (640, 1793), (1270, 2167)), ('slider top L', (655, 1840), (1270, 2225)), ('slider bot L', (655, 1960), (1270, 2300)),
         ('face bottom inb L', (745, 2003), (1330, 2330)), ('wing bot edge at inb L', (745, 1720), (1330, 2088)),
         ('NO STORAGE L', (215, 2095), (1170, 2450)), ('mic head L', (305, 1868), (1185, 2240))]
    for n, b, u in P:
        p, e = tri(rayB(b), rayU(u)); print('%-24s BL %.3f STA %.3f WL %.3f  (miss %.3f)' % (n, p[0], p[1], p[2], e))
