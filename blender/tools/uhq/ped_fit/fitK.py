exec(open('fitJ.py').read().split('best = None')[0])
RIM = json.load(open('rim.json'))
RB = [(y, a, b) for y, a, b in RIM['B'] if a and b and 880 <= y <= 1605]
RIMA = [(y, a, b) for y, a, b in RIM["A"] if a and b and 1100 <= y <= 1655]
def hw(y):
    if y <= 470: return 0.225
    if y >= 1250: return 0.152
    return 0.225+(0.152-0.225)*(y-470)/(1250-470)
nB, nA = len(RB), len(RIMA)
def unpackK(q):
    p = [3.190, 2.410]+list(q[:5]); e = q[5]; ys = q[6:6+nq]; yb = q[6+nq:6+nq+nB]; ya = q[6+nq+nB:]
    return p, e, ys, yb, ya
def resK(q, wrim=1.0, verbose=False):
    p, e, ys, yb, ya = unpackK(q); prof, inf = make2(p); r = []
    for x, y, u, v in SB:
        m = proj(P3(prof, x, y)); r.append(m[1]-v)
        if u is not None: r.append((m[0]-u)*0.5)
    for x, y, u, v in SA:
        m = projA(P3(prof, x, y)); r.append(m[1]-v)
    for (nm, x, y0, b, a), y in zip(QI, ys):
        P = P3(prof, x, y)
        if b: m = proj(P); r += [m[1]-b[1], (m[0]-b[0])*0.5]
        if a: m = projA(P); r += [m[1]-a[1], (m[0]-a[0])*0.5]
    for (v, uL, uR), y in zip(RB, yb):
        yz = prof((y-YT)/HPX); h = hw(y)+e
        mL = proj((h, yz[0], yz[1])); mR = proj((-h, yz[0], yz[1]))
        r += [wrim*(mL[0]-uL), wrim*(mR[0]-uR), wrim*(mL[1]-v), wrim*(mR[1]-v)]
    for (v, uL, uR), y in zip(RIMA, ya):
        yz = prof((y-YT)/HPX); h = hw(y)+e
        mL = projA((h, yz[0], yz[1])); mR = projA((-h, yz[0], yz[1]))
        r += [wrim*(mL[0]-uL), wrim*(mR[0]-uR), wrim*(mL[1]-v), wrim*(mR[1]-v)]
    r.append(min(0, inf['plane_len'])*1000)
    return np.array(r)
if __name__ == '__main__':
    best = None
    for th0 in (-60, -40, -20, 0):
        for aq in (30, 50, 70):
            yb0 = list(np.interp([v for v, _, _ in RB], [862, 1100, 1380, 1600], [205, 905, 1550, 1950]))
            ya0 = list(np.interp([v for v, _, _ in RIMA], [1047, 1300, 1595, 1700], [205, 905, 1550, 1800]))
            q0 = [40.0, 0.10, th0, aq, 15.0, 0.005]+[y for _, _, y, _, _ in QI]+yb0+ya0
            lb = [20, 0.03, -85, 0, -10, -0.02]+[900]*nq+[150]*(nB+nA); ub = [70, 0.6, 40, 89, 60, 0.03]+[1560]*nq+[2200]*(nB+nA)
            sol = least_squares(resK, q0, bounds=(lb, ub))
            if best is None or sol.cost < best.cost: best = sol
    q = best.x; p, e, ys, yb, ya = unpackK(q); prof, info = make2(p); r = resK(q)
    print('fitK', np.round(p, 3), 'e %.4f' % e, 'rms %.1f' % np.sqrt((r**2).mean()), 'max %.1f' % np.abs(r).max())
    print('  ', {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else v) for k, v in info.items()}, 'end', np.round(prof((2085-YT)/HPX), 3))
    print('   items', {nm: int(y) for (nm, *_), y in zip(QI, ys)})
    print('   rimB y', [int(y) for y in yb]); print('   rimA y', [int(y) for y in ya])
    json.dump({'p': p, 'e': e, 'ys': {nm: y for (nm, *_), y in zip(QI, ys)}}, open('fitK.json', 'w'))
    # residual breakdown
    n0 = 0
    def seg(nm, n):
        global n0; s = r[n0:n0+n]; n0 += n; print('   %-8s rms %.1f max %.1f' % (nm, np.sqrt((s**2).mean()), np.abs(s).max()))
    seg('SB', len(SB)+2); seg('SA', len(SA)); seg('QI', 4*nq); seg('rimB', 4*nB); seg('rimA', 4*nA)
    print([tuple(np.round(prof(s), 3)) for s in np.arange(0, 0.80, 0.05)])
