import numpy as np, sys
sys.path.insert(0, 'ear'); from cams import *
def epi_match(pf, upoly, smin=0.5, smax=2.2):
    """front pixel -> 3D point where its ray, seen in the UHQ photo, crosses the UHQ polyline; also the crossing angle (deg)"""
    a, u = ray('F', pf); up = np.array(upoly, float); best = None; prev = None
    for s in np.arange(smin, smax, 0.0005):
        q = to_px('U', a+s*u)
        if q[0] < up[0, 0] or q[0] > up[-1, 0]: prev = None; continue
        d = q[1]-np.interp(q[0], up[:, 0], up[:, 1])
        if prev is not None and np.sign(d) != np.sign(prev[1]):
            s0 = prev[0]+(s-prev[0])*prev[1]/(prev[1]-d); P = a+s0*u
            q0 = to_px('U', a+(s0-0.05)*u); q1 = to_px('U', a+(s0+0.05)*u); e = (q1-q0)/np.linalg.norm(q1-q0)
            xi = to_px('U', P)[0]; t = np.array([1.0, (np.interp(xi+5, up[:, 0], up[:, 1])-np.interp(xi-5, up[:, 0], up[:, 1]))/10]); t /= np.linalg.norm(t)
            best = (P, float(np.degrees(np.arccos(min(1, abs(e@t))))))
        prev = (s, d)
    return best
if __name__ == '__main__':
    F = [(2300, 763), (2350, 773), (2400, 783), (2450, 793), (2500, 804)]
    U = [(2280, 831), (2330, 841), (2380, 852), (2430, 863), (2480, 874), (2505, 880)]
    for p in F:
        b = epi_match(p, U)
        if b: P, ang = b; print(p, 'BL %.3f STA %.3f WL %.3f  ang %.1f' % (-P[0], P[1], P[2], ang))
        else: print(p, None)
