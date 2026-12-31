import numpy as np
def load(nm):
    A = np.load(nm + '.npz'); co = A['co']; ls = A['loops']; pst = A['pst']; pn = A['pn']; cn = A['cn']
    vn = np.zeros_like(co); np.add.at(vn, ls, cn); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    tris = []; tp = []
    for p, (s, n) in enumerate(zip(pst, pn)):
        v = ls[s:s + n]
        for k in range(1, n - 1): tris.append((v[0], v[k], v[k + 1])); tp.append(p)
    return dict(co=co, vn=vn, tris=np.array(tris), tp=np.array(tp), A=A)
def outer_mask(D, zc=2.25):
    co, vn = D['co'], D['vn']; d = co - np.array([0, 0, zc]); d[:, 1] = 0
    return (vn * d).sum(1) > 0
def section(D, y, vmask, axis=1):
    co = D['co']; T = D['tris']; ok = vmask[T].all(1); T = T[ok]
    P = co[T]; s = P[:, :, axis] - y
    segs = []
    for i in range(3):
        a, b = P[:, i], P[:, (i + 1) % 3]; sa, sb = s[:, i], s[:, (i + 1) % 3]
        m = (sa * sb < 0); t = sa[m] / (sa[m] - sb[m]); segs.append((np.nonzero(m)[0], a[m] + (b[m] - a[m]) * t[:, None]))
    pts = {}
    for idx, X in segs:
        for i, x in zip(idx, X): pts.setdefault(i, []).append(x)
    S = np.array([v[:2] for v in pts.values() if len(v) >= 2])
    return S   # (n, 2, 3) segments
def upper_z(S, xs):
    # max z of the section at lateral x
    out = np.full(len(xs), np.nan)
    a, b = S[:, 0], S[:, 1]
    for j, x in enumerate(xs):
        m = (np.minimum(a[:, 0], b[:, 0]) <= x) & (np.maximum(a[:, 0], b[:, 0]) >= x) & (np.abs(a[:, 0] - b[:, 0]) > 1e-9)
        if not m.any(): continue
        t = (x - a[m, 0]) / (b[m, 0] - a[m, 0]); z = a[m, 2] + t * (b[m, 2] - a[m, 2]); out[j] = z.max()
    return out
