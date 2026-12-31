exec(open('fitJ.py').read().split('best = None')[0])
import sys
def resJ2(q, th0_fix=None, wdepth=0.5):
    r = list(resJ(q))
    p, ys = unpack(q); prof, inf = make2(p)
    for y, P in ((350, (3.229, 2.374)), (600, (3.307, 2.297))):
        m = prof((y-YT)/HPX); r += [(m[0]-P[0])*1000*wdepth, (m[1]-P[1])*1000*wdepth]
    if th0_fix is not None: r.append((p[4]-th0_fix)*5)
    return np.array(r)
for th0_fix in (None, -60, -45, -30, -15):
    best = None
    for th0 in (-60, -40, -20, 0):
        for aq in (40, 60, 75):
            q0 = [40.0, 0.10, th0, aq, 20.0]+[y for _, _, y, _, _ in QI]
            lb = [20, 0.03, -85, 10, -10]+[900]*nq; ub = [70, 0.6, 40, 89, 60]+[1560]*nq
            sol = least_squares(lambda q: resJ2(q, th0_fix), q0, bounds=(lb, ub))
            if best is None or sol.cost < best.cost: best = sol
    q = best.x; p, ys = unpack(q); prof, info = make2(p); r = resJ(q)
    print('th0_fix', th0_fix, np.round(p[2:], 3), 'photo rms %.1f' % np.sqrt((r**2).mean()), {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else v) for k, v in info.items()},
          'end', np.round(prof((2085-YT)/HPX), 3), 'ys', [int(y) for y in ys])
    json.dump({'p': p, 'ys': {nm: y for (nm, *_), y in zip(QI, ys)}}, open('fitJ2_%s.json' % th0_fix, 'w'))
