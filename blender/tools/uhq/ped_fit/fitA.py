import json, math, numpy as np
from scipy.optimize import least_squares
exec(open('fit3.py').read().split('best = None')[0])
JA = json.load(open('/mnt/user-data/outputs/mp3/camA4_half.json'))
RA = np.array(JA['R']); CA = np.array(JA['C']); fA = JA['f']; ppA = JA['pp']
def projA(P):
    d = RA @ (np.array(P)-CA); return np.array([ppA[0]+fA*d[0]/d[2], ppA[1]+fA*d[1]/d[2]])
FEATA = [(868, 205, None, 1047, 1), (868, 258, None, 1062, 1), (868, 300, None, 1085, 1), (868, 490, None, 1150, 1), (868, 523, None, 1162, 1),
         (868, 690, None, 1233, 1), (870, 760, None, 1255, 1), (870, 818, None, 1281, 1),
         (599, 1130, 1295, 1329, 1), (599, 1197, 1292, 1342, 1), (1083, 1189, 1557, 1354, 1), (1080, 1223, 1555, 1370, 1),
         (577, 1322, 1267, 1422, 1), (842, 1322, 1410, 1426, 1), (580, 1380, 1265, 1460, 1), (860, 1380, 1422, 1462, 1),
         (1075, 1480, 1551, 1560, 0.5), (1225, 1480, 1637, 1561, 0.5), (1145, 1503, 1594, 1584, 0.5), (868, 1550, None, 1595, 1)]
p = json.load(open('fit3.json')); prof, info = make2(p)
for x, y, u, v, w in FEATA:
    q = projA(P3(prof, x, y)); print('   A (%4d,%4d) photo (%s, %d) model (%.0f, %.0f)' % (x, y, u, v, q[0], q[1]))
