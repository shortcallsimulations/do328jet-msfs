# charts for the 'other' faces (not on a template): faces grouped by the nearest of 26 directions, connected within an object
# (shared edges), projected along that direction, rotated to the minimum-area box.  Units: metres.
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D26 = np.array([[x, y, z] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
D26 /= np.linalg.norm(D26, axis=1)[:, None]
def frame(d):
    a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = np.cross(a, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); return e1, e2
def make(g, polys):
    polys = np.asarray(polys); lab = np.argmax(g.PN[polys] @ D26.T, 1)
    pos = np.full(len(g.PLS), -1, np.int64); pos[polys] = np.arange(len(polys))
    L = np.concatenate([np.arange(g.PLS[p], g.PLS[p] + g.PLT[p]) for p in polys])
    E = g.LE[L]; Pp = pos[g.LP[L]]
    o = np.argsort(E, kind='stable'); E, Pp = E[o], Pp[o]
    same = E[1:] == E[:-1]; a = Pp[:-1][same]; b = Pp[1:][same]
    keep = lab[a] == lab[b]; a, b = a[keep], b[keep]
    n = len(polys); G = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    nc, cid = connected_components(G, directed=False)
    out = []   # list of dicts: polys, loops, uv (metres, min corner at 0), w, h
    order = np.argsort(cid, kind='stable'); bounds = np.searchsorted(cid[order], np.arange(nc + 1))
    for c in range(nc):
        ps = polys[order[bounds[c]:bounds[c + 1]]]; d = D26[lab[order[bounds[c]]]]
        e1, e2 = frame(d)
        Lc = np.concatenate([np.arange(g.PLS[p], g.PLS[p] + g.PLT[p]) for p in ps]); X = g.V[g.LV[Lc]]
        U = np.stack([X @ e1, X @ e2], 1)
        # min-area box rotation (PCA, then 0/45 deg tries)
        C = U - U.mean(0); w, V = np.linalg.eigh(C.T @ C); R = V[:, ::-1]
        if np.linalg.det(R) < 0: R[:, 1] *= -1
        U = C @ R; U -= U.min(0); wh = U.max(0)
        if wh[1] > wh[0]: U = np.stack([U[:, 1], wh[1] - U[:, 0]], 1)[:, [0, 1]]; U -= U.min(0); wh = U.max(0)   # landscape (rotation, not mirror)
        out.append(dict(polys=ps, loops=Lc, uv=U, w=float(wh[0]), h=float(wh[1]), area=float(g.PA[ps].sum())))
    return out
