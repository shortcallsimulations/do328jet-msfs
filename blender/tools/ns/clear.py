import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); from bump import *
ref = np.load('/tmp/claude-0/nd/fair_ref.npz'); ZC = ref['ZC']
def margin(P, X, Z, skin=0.020):
    """radial margin (m) of point P inside the INNER skin surface of surface (X,Z); negative = pokes out"""
    x, y, z = abs(P[0]), P[1], P[2]
    i = int(np.searchsorted(Y, y))-1; t = (y-Y[i])/(Y[i+1]-Y[i])
    Xr = X[i]*(1-t)+X[i+1]*t; Zr = Z[i]*(1-t)+Z[i+1]*t; zc = ZC[i]*(1-t)+ZC[i+1]*t
    th = np.arctan2(Xr, Zr-zc); rr = np.hypot(Xr, Zr-zc); thp = math.atan2(x, z-zc); rp = math.hypot(x, z-zc)
    o = np.argsort(th); r_out = np.interp(thp, th[o], rr[o])
    # normal-vs-radial factor
    k = int(np.argmin(abs(th-thp))); k0, k1 = max(k-1, 0), min(k+1, len(th)-1)
    tx, tz = Xr[k1]-Xr[k0], Zr[k1]-Zr[k0]; nx, nz = -tz, tx; L = math.hypot(nx, nz); nx /= L; nz /= L
    cosg = abs(nx*math.sin(thp)+nz*math.cos(thp))
    return r_out - skin/max(cosg, 0.3) - rp, math.degrees(thp)
PTS = {
 'PFD bezel top-outbd, lifted':        (0.548, 3.112, 2.810),
 'PFD bezel top-outbd, v0.80':          (0.548, 3.112, 2.762),
 'DU case fwd-top-outbd, lifted':       (0.548, 2.783, 2.764),
 'DU case fwd-top-outbd, v0.80':        (0.548, 2.783, 2.716),
 'DU case fwd-top-inbd PFD, lifted':    (0.383, 2.783, 2.764),
 'DU case mid-top-outbd, lifted':       (0.548, 2.95, 2.787),
 'DU case mid-top-outbd, v0.80':        (0.548, 2.95, 2.739),
 'MFD case fwd-top-outbd, lifted':      (0.356, 2.783, 2.764),
 'panel top corner, lifted':            (0.574, 3.150, 2.822),
 'GSEnd worst, lifted':                 (0.722, 3.268, 2.810),
 'GSEar worst, lifted':                 (0.704, 3.239, 2.796),
}
def report(X, Z, label):
    print(label)
    for k, P in PTS.items():
        m, th = margin(P, X, Z); print('  %-34s theta %4.0f  margin %+6.1f cm' % (k, th, m*100))
if __name__ == '__main__':
    report(X0, Z0, 'v0.80 nose')
    F = json.load(open('/home/claude/do328/ns/bump_fit.json')); Xn, Zn, A = apply(F['KY'], F['A'], s=F['s'], thb_deg=F['thb'])
    report(Xn, Zn, 'bump fit (photos only)')
