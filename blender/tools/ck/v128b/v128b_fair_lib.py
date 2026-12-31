# DO328JET v1.28b: constrained Taubin fairing of the lower A-post + post foot (CKPT_APost + the post-foot part of CKPT_WinSill, welded
# into one surface).  Lips / seals within 3-8 mm of the window glass, open boundaries, the post above WL 3.08 and the sill aft of
# STA 3.575 / below WL 2.765 / outboard of BL 0.885 stay put (smooth fades).  numpy + (scipy | mathutils) KD tree.
import numpy as np
try:
    from scipy.spatial import cKDTree as _KD
    def kd_nearest_dist(pts, q): return _KD(pts).query(q)[0]
    def kd_pairs(pts, r): return _KD(pts).query_pairs(r, output_type='ndarray')
except ImportError:
    import mathutils.kdtree as _mk
    def _tree(pts):
        t = _mk.KDTree(len(pts))
        for i, p in enumerate(pts): t.insert(p, i)
        t.balance(); return t
    def kd_nearest_dist(pts, q):
        t = _tree(pts); return np.array([t.find(p)[2] for p in q])
    def kd_pairs(pts, r):
        t = _tree(pts); out = []
        for i, p in enumerate(pts):
            for _, j, _ in t.find_range(p, r):
                if j > i: out.append((i, j))
        return np.array(out, np.int64).reshape(-1, 2)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def side_edges(ps, pv):
    E = []; o = 0
    for n in ps:
        p = pv[o:o + n]; o += n
        for i in range(n): E.append((p[i], p[(i + 1) % n]))
    E = np.array(E); E.sort(1); return E
def weights(co, kind, glass_pts, mirror=False):
    d = kd_nearest_dist(glass_pts, co)
    q = co.copy()
    if mirror: q[:, 0] = -q[:, 0]
    if kind == 'post': w = smooth(3.08, 3.00, q[:, 2])
    else: w = smooth(3.575, 3.53, q[:, 1]) * smooth(2.765, 2.79, q[:, 2]) * smooth(0.885, 0.86, q[:, 0])
    return w * smooth(0.003, 0.008, d)
def fair(parts, glass_pts, iters=60, lam=0.5, mu=-0.53, mirror=False):
    """parts: [(co, ps, pv, kind)].  Returns (new co per part, welded Y, W, inv, offs)."""
    allco = np.concatenate([p[0] for p in parts]); offs = np.cumsum([0] + [len(p[0]) for p in parts])
    rep = np.arange(len(allco))
    for a, b in kd_pairs(allco, 1e-4): rep[max(a, b)] = min(rep[max(a, b)], rep[min(a, b)])
    for _ in range(4): rep = rep[rep]
    uniq, inv = np.unique(rep, return_inverse=True); X = allco[uniq].copy()
    Em = np.concatenate([inv[side_edges(p[1], p[2]) + offs[i]] for i, p in enumerate(parts)]); Em.sort(1); Em = Em[Em[:, 0] != Em[:, 1]]
    E, ec = np.unique(Em, axis=0, return_counts=True)
    W = np.zeros(len(X))
    for i, p in enumerate(parts): np.maximum.at(W, inv[offs[i]:offs[i + 1]], weights(p[0], p[3], glass_pts, mirror))
    W[np.unique(E[ec == 1].ravel())] = 0.0
    deg = np.bincount(E.ravel(), minlength=len(X)); W[deg == 0] = 0.0
    def lap(Y):
        S = np.zeros_like(Y); np.add.at(S, E[:, 0], Y[E[:, 1]]); np.add.at(S, E[:, 1], Y[E[:, 0]])
        return S / np.maximum(deg, 1)[:, None] - Y
    Y = X.copy()
    for _ in range(iters): Y += lam * W[:, None] * lap(Y); Y += mu * W[:, None] * lap(Y)
    return [Y[inv[offs[i]:offs[i + 1]]] for i in range(len(parts))], Y, W, inv, offs
def surface_normals(Y, parts, inv, offs, face_masks):
    """area-weighted vertex normals of the welded surface over the masked faces of all parts"""
    N = np.zeros_like(Y)
    for i, p in enumerate(parts):
        ps, pv = p[1], p[2]; vi = inv[offs[i]:offs[i + 1]]; o = 0
        for k, n in enumerate(ps):
            idx = vi[pv[o:o + n]]; o += n
            if not face_masks[i][k]: continue
            P = Y[idx]; c = np.zeros(3)
            for j in range(1, n - 1): c += np.cross(P[j] - P[0], P[j + 1] - P[0])
            N[idx] += c
    L = np.linalg.norm(N, axis=1); N[L > 0] /= L[L > 0][:, None]
    return N
