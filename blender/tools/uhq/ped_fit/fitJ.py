import json, math, numpy as np
from scipy.optimize import least_squares
exec(open('fitA.py').read().split('p = json.load')[0])
# structural features (fixed handout y): photo B and photo A
SB = [(868, 205, None, 862), (868, 258, None, 876), (868, 300, None, 901), (868, 490, None, 966), (868, 523, None, 977),
      (868, 690, None, 1045), (870, 818, None, 1088), (868, 1550, None, 1378), (868, 1817, None, 1522), (868, 1897, None, 1562),
      (725, 1940, 957, 1587), (790, 1940, 1007, 1587)]
SA = [(868, 205, None, 1047), (868, 258, None, 1062), (868, 300, None, 1085), (868, 490, None, 1150), (868, 523, None, 1162),
      (868, 690, None, 1233), (870, 760, None, 1255), (870, 818, None, 1281), (868, 1550, None, 1595)]
# quadrant items: name, handout x, handout y (initial), photo B (u, v) or None, photo A (u, v) or None
QI = [('MAXCLIMB_L', 599, 1130, (925, 1125), (1295, 1329)), ('MAXCRUISE_L', 599, 1197, (925, 1139), (1292, 1342)),
      ('IDLE_L', 590, 1322, (911, 1215), (1267, 1422)), ('IDLE_R', 842, 1322, (1047, 1215), (1410, 1426)),
      ('CUTOFF_L', 580, 1380, (902, 1252), (1265, 1460)), ('NWS', 960, 1375, (1121, 1217), (1486, 1430)),
      ('GNDSP', 958, 1490, (1122, 1317), (1486, 1537)), ('FLAP32_L', 1075, 1480, (1190, 1337), (1551, 1560)),
      ('FLAPS_LBL', 1145, 1503, (1230, 1364), (1594, 1584)), ('ACTIVATED', 1040, 1152, (1152, 1128), (1530, 1334)),
      ('MAX_L', 1083, 1189, (1187, 1142), (1557, 1354)), ('PARK_L', 1080, 1223, (1187, 1156), (1555, 1370))]
nq = len(QI)
def unpack(q):
    return [3.190, 2.410]+list(q[:5]), q[5:5+nq]
def resJ(q, verbose=False):
    p, ys = unpack(q); prof, inf = make2(p); r = []
    for x, y, u, v in SB:
        m = proj(P3(prof, x, y)); r.append(m[1]-v)
        if u is not None: r.append((m[0]-u)*0.5)
    for x, y, u, v in SA:
        m = projA(P3(prof, x, y)); r.append(m[1]-v)
    for (nm, x, y0, b, a), y in zip(QI, ys):
        P = P3(prof, x, y)
        if b: m = proj(P); r += [m[1]-b[1], (m[0]-b[0])*0.5]
        if a: m = projA(P); r += [m[1]-a[1], (m[0]-a[0])*0.5]
        if verbose: print('  %-12s y %6.0f (handout %4d)  B %s -> (%.0f,%.0f)  A %s -> (%.0f,%.0f)' % (nm, y, y0, b, *proj(P), a, *projA(P)))
    r.append(min(0, inf['plane_len'])*1000)
    return np.array(r)
best = None
for th0 in (-60, -40, -20, 0):
    for aq in (40, 60, 75):
        q0 = [40.0, 0.10, th0, aq, 20.0]+[y for _, _, y, _, _ in QI]
        lb = [20, 0.03, -85, 10, -10]+[900]*nq; ub = [70, 0.6, 40, 89, 60]+[1560]*nq
        sol = least_squares(resJ, q0, bounds=(lb, ub))
        if best is None or sol.cost < best.cost: best = sol
q = best.x; p, ys = unpack(q); prof, info = make2(p); r = resJ(q)
print('joint fit', np.round(p, 3), 'rms %.1f px' % np.sqrt((r**2).mean()))
print('  ', {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else v) for k, v in info.items()}, 'end', np.round(prof((2085-YT)/HPX), 3))
resJ(q, True)
pB = make2(p)[0]
print('structural B:'); [print('   ', x, y, (u, v), np.round(proj(P3(pB, x, y)), 0)) for x, y, u, v in SB]
print('structural A:'); [print('   ', x, y, (u, v), np.round(projA(P3(pB, x, y)), 0)) for x, y, u, v in SA]
json.dump({'p': p, 'ys': {nm: y for (nm, *_), y in zip(QI, ys)}}, open('fitJ.json', 'w'))
