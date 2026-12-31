import json, sys, numpy as np
def load(fn):
    d = json.load(open(fn)); return np.array(d['Y']), np.array(d['X']), np.array(d['Z'])
def turns_sec(x, z):
    d1 = np.diff(np.c_[x, z], axis=0); ang = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0])); return np.degrees(np.diff(ang))
Y, X0, Z0 = load('nose_ref_rings.json')
for fn in sys.argv[1:]:
    _, X, Z = load(fn)
    worst = []; nc = 0; nc0 = 0
    for i in range(len(Y)):
        if not (3.2 <= Y[i] <= 4.7): continue
        for (XX, ZZ, tag) in ((X0, Z0, 0), (X, Z, 1)):
            x, z = XX[i], ZZ[i]; sel = (z > 1.9) & (z < 3.6) & (x > 0.2)
            # ring order is by TH (top->bottom), keep it
            t = turns_sec(x[sel], z[sel]); zz = z[sel][1:-1]
            m = t > 0.1
            if tag: nc += m.sum(); worst += [(round(float(a), 2), round(float(Y[i]), 3), round(float(b), 3)) for a, b in zip(t[m], zz[m])]
            else: nc0 += m.sum()
    # longitudinal: along y for each k, second difference of X in region
    dX = X - X0
    lw = []
    for k in range(X.shape[1]):
        for i in range(1, len(Y)-1):
            if not (3.2 <= Y[i] <= 4.7) or not (1.9 < Z[i, k] < 3.6): continue
            h = Y[i+1]-Y[i]; c = (X[i+1, k]-2*X[i, k]+X[i-1, k])/h/h; c0 = (X0[i+1, k]-2*X0[i, k]+X0[i-1, k])/h/h
            lw.append((c-c0, Y[i], Z[i, k]))
    lw = np.array(lw); j = np.argmax(np.abs(lw[:, 0]))
    print(fn, 'section concave(>0.1deg) new %d (ref %d) worst %s | long. curvature change max %.2f /m at STA %.3f WL %.3f; |dX| max %.1f mm' % (nc, nc0, sorted(worst)[-4:], lw[j, 0], lw[j, 1], lw[j, 2], np.abs(dX).max()*1000))
