# Template flattening for the WINGS / TAIL / NACELLES UV layouts (cloud).
# A template = a view of a set of objects: param p -> (a, b, h) (a right, b up, h toward the viewer; right-handed so nothing is
# mirrored). Planar: (a, b, h) = B @ p. Polar (nacelles): a = sa * y, b = R0 * theta, h = r about the nacelle axis.
# 1) z-buffer every triangle (set + occluders) in (a, b) with depth h -> owner poly per pixel
# 2) in-place polys = candidate polys (listed objects, facing the viewer) that own pixels or whose centroid is within tol of the front
# 3) flatten the height field of the in-place pixels: least squares phi (2 per pixel) with links between same-object neighbours:
#    phi(q2) - phi(q1) = J_mid[:, k] * res, J = sqrtm(metric) (3D tangent lengths, so the LE nose / cylinder unrolls), plus a weak
#    anchor phi ~ (a, b) that keeps each part in place.
# 4) per in-place loop: phi at the nearest same-object pixel + local Jacobian x offset.
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
from wtn_lib import zbuffer, fragments
class Planar:
    def __init__(self, B): self.B = np.asarray(B, float); assert abs(np.linalg.det(self.B) - 1) < 1e-9, 'mirrored frame'
    def fwd(self, P): return P @ self.B.T
    def inv(self, A): return A @ self.B
    def facing(self, N, C): return N @ self.B[2]
    def anchor(self, A): return A[:, :2]
class Polar:
    """about an axis parallel to y through (xc, zc); theta measured from direction (sx, 0) in the x-z plane toward up (+z);
    a = sa * y; b = R0 * theta; h = r."""
    def __init__(self, xc, zc, sx, sa, R0=2.0, rref=0.55): self.xc, self.zc, self.sx, self.sa, self.R0, self.rref = xc, zc, sx, sa, R0, rref
    def anchor(self, A): return np.stack([A[:, 0], A[:, 1] * A[:, 2] / self.R0], 1)   # local arc r * theta
    def fwd(self, P):
        dx = (P[..., 0] - self.xc) * self.sx; dz = P[..., 2] - self.zc
        return np.stack([self.sa * P[..., 1], self.R0 * np.arctan2(dz, dx), np.hypot(dx, dz)], -1)
    def inv(self, A):
        th = A[..., 1] / self.R0; r = A[..., 2]
        return np.stack([self.xc + self.sx * r * np.cos(th), A[..., 0] / self.sa, self.zc + r * np.sin(th)], -1)
    def facing(self, N, C):
        d = np.stack([(C[:, 0] - self.xc), np.zeros(len(C)), C[:, 2] - self.zc], 1); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        return (N * d).sum(1)
def sqrtm2(g, cap):
    w, V = np.linalg.eigh(g); w = np.clip(w, 1e-8, cap * cap); return (V * np.sqrt(w)[..., None, :]) @ np.swapaxes(V, -1, -2)
def build(g, TALL, IDS, prm, cand_polys, res=0.01, tol=0.004, ndot=0.2, lam=1e-3, cap=5.0, step=8, region=None, wrap_cut=None, occ=None, minfrac=0.9, minpx=30.0, xlink=0.4, vtol=0.0015, lam_flat=0.05):
    """g: Geo; TALL/IDS: all triangles + ids (set poly id >= 0, occluders < 0); cand_polys: polys allowed in place.
    region: (amin, bmin, amax, bmax) in param units; default = candidates' extent + 5 cm."""
    C = g.PC[cand_polys]; fac = prm.facing(g.PN[cand_polys], C); cand = cand_polys[fac > ndot]
    Ac = prm.fwd(g.V[np.unique(g.TV[np.isin(g.TP, cand)])])
    if region is None: region = (Ac[:, 0].min() - 0.05, Ac[:, 1].min() - 0.05, Ac[:, 0].max() + 0.05, Ac[:, 1].max() + 0.05)
    Tr = prm.fwd(TALL)
    keep = (Tr[:, :, 0].max(1) >= region[0]) & (Tr[:, :, 0].min(1) <= region[2]) & (Tr[:, :, 1].max(1) >= region[1]) & (Tr[:, :, 1].min(1) <= region[3])
    if wrap_cut is not None: keep &= (Tr[:, :, 1].max(1) - Tr[:, :, 1].min(1)) < wrap_cut
    if occ is not None:
        isc0 = np.zeros(len(g.PLS) + 1, bool); isc0[cand_polys] = True
        keep &= occ | isc0[np.where(IDS >= 0, IDS, len(g.PLS))]
    D, I = zbuffer(Tr[keep], 2, 1, region[:2], region[2:], res, ids=IDS[keep])
    isc = np.zeros(len(g.PLS), bool); isc[cand] = True
    # visible fraction per candidate poly: its own fragments within vtol of the front depth (flush parts / z-fighting count as visible,
    # a surface 2 mm under a boot does not); in place if >= minfrac (polys under minpx projected pixels: centroid rule)
    selt = np.nonzero(isc[g.TP])[0]; Tt = prm.fwd(g.V[g.TV[selt]])
    fp, fz, ft, _ = fragments(Tt, region[:2], region[2:], res)
    fpoly = g.TP[selt][ft]; fvis = fz >= D.ravel()[fp] - vtol
    tot = np.bincount(fpoly, minlength=len(g.PLS)); vis_ = np.bincount(fpoly, fvis.astype(float), minlength=len(g.PLS))
    big = tot >= minpx
    own = np.nonzero(isc & big & (vis_ >= minfrac * np.maximum(tot, 1)))[0]
    Ccr = prm.fwd(g.PC[cand]); ix = np.clip(((Ccr[:, 0] - region[0]) / res).astype(int), 0, D.shape[1] - 1)
    iy = np.clip(((Ccr[:, 1] - region[1]) / res).astype(int), 0, D.shape[0] - 1)
    pix_owner_obj = np.where(I[iy, ix] >= 0, g.POBJ[np.maximum(I[iy, ix], 0)], -1)
    ok = (Ccr[:, 2] >= D[iy, ix] - tol) & (pix_owner_obj == g.POBJ[cand]) & ~big[cand]     # small polys: centroid on the front, same object
    inplace = np.union1d(own, cand[ok])
    # a poly whose hidden part lies under another in-place object's front pixels would share texels with it -> out (to the charts)
    ipm = np.zeros(len(g.PLS), bool); ipm[inplace] = True
    fo = I.ravel()[fp]; hid_ = (~fvis) & (fo >= 0)
    bad = hid_ & ipm[fpoly] & ipm[np.maximum(fo, 0)] & (g.POBJ[np.maximum(fo, 0)] != g.POBJ[fpoly])
    under = np.unique(fpoly[bad]); inplace = np.setdiff1d(inplace, under)
    ip = np.zeros(len(g.PLS), bool); ip[inplace] = True
    M = (I >= 0) & ip[np.maximum(I, 0)]
    OBJ = np.where(M, g.POBJ[np.maximum(I, 0)], -1)
    ny, nx = D.shape; idx = -np.ones((ny, nx), np.int64); idx[M] = np.arange(M.sum()); n = int(M.sum())
    ys, xs = np.nonzero(M)
    A = np.stack([region[0] + (xs + 0.5) * res, region[1] + (ys + 0.5) * res, D[ys, xs]], 1); P3 = prm.inv(A)
    P3g = np.zeros((ny, nx, 3)); P3g[ys, xs] = P3
    # links
    def links(dy, dx):
        q1 = idx[:ny - dy, :nx - dx]; q2 = idx[dy:, dx:]; o1 = OBJ[:ny - dy, :nx - dx]; o2 = OBJ[dy:, dx:]
        with np.errstate(invalid='ignore'): dh = np.abs(D[:ny - dy, :nx - dx] - D[dy:, dx:])
        v = (q1 >= 0) & (q2 >= 0) & (((o1 == o2) & (dh <= step * res)) | (dh <= xlink * res))   # other objects: only flush neighbours (boot edges)
        return q1[v], q2[v]
    la1, la2 = links(0, 1); lb1, lb2 = links(1, 0)
    # tangents per pixel from linked neighbours
    Pa = np.zeros((n, 3)); ca = np.zeros(n); Pb = np.zeros((n, 3)); cb = np.zeros(n)
    da = (P3[la2] - P3[la1]) / res; np.add.at(Pa, la1, da); np.add.at(Pa, la2, da); np.add.at(ca, la1, 1); np.add.at(ca, la2, 1)
    db = (P3[lb2] - P3[lb1]) / res; np.add.at(Pb, lb1, db); np.add.at(Pb, lb2, db); np.add.at(cb, lb1, 1); np.add.at(cb, lb2, 1)
    # default tangent where no neighbour: the param's own unit directions at that point
    eps = 1e-4
    Ta = (prm.inv(A + [eps, 0, 0]) - P3) / eps; Tb = (prm.inv(A + [0, eps, 0]) - P3) / eps
    Pa = np.where(ca[:, None] > 0, Pa / np.maximum(ca, 1)[:, None], Ta); Pb = np.where(cb[:, None] > 0, Pb / np.maximum(cb, 1)[:, None], Tb)
    G = np.stack([np.stack([(Pa * Pa).sum(1), (Pa * Pb).sum(1)], 1), np.stack([(Pa * Pb).sum(1), (Pb * Pb).sum(1)], 1)], 1)
    J = sqrtm2(G, cap)
    # least squares
    rows = []; cols = []; vals = []; rhs = []; r = 0
    def add(q1, q2, k):
        nonlocal r
        m = len(q1); rr = np.arange(r, r + m)
        rows.extend([rr, rr]); cols.extend([q2, q1]); vals.extend([np.ones(m), -np.ones(m)])
        rhs.append(0.5 * (J[q1][:, :, k] + J[q2][:, :, k]) * res); r += m
    add(la1, la2, 0); add(lb1, lb2, 1)
    # anchors: strong where the surface faces the view (J ~ I: nothing to unroll -> parts stay exactly in place, no drift into their
    # neighbours), weak where it is steep (LE noses, cylinder flanks) so those unroll freely
    ev = np.linalg.eigvalsh(J).max(1); wa = np.where(ev < 1.03, lam_flat, lam)
    sl = np.sqrt(wa); rr = np.arange(r, r + n); rows.append(rr); cols.append(np.arange(n)); vals.append(sl); rhs.append(sl[:, None] * prm.anchor(A)); r += n
    Ms = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(r, n)); R = np.concatenate(rhs)
    N_ = (Ms.T @ Ms).tocsc(); lu = spl.splu(N_); phi = np.stack([lu.solve(Ms.T @ R[:, 0]), lu.solve(Ms.T @ R[:, 1])], 1)
    # local Jacobian of phi per pixel (from solved differences)
    Ga = np.zeros((n, 2)); Gb = np.zeros((n, 2))
    d1 = (phi[la2] - phi[la1]) / res; np.add.at(Ga, la1, d1); np.add.at(Ga, la2, d1)
    d2 = (phi[lb2] - phi[lb1]) / res; np.add.at(Gb, lb1, d2); np.add.at(Gb, lb2, d2)
    Ga = np.where(ca[:, None] > 0, Ga / np.maximum(ca, 1)[:, None], J[:, :, 0]); Gb = np.where(cb[:, None] > 0, Gb / np.maximum(cb, 1)[:, None], J[:, :, 1])
    pixobj = OBJ[ys, xs]
    has = np.zeros(len(g.names), bool); has[np.unique(pixobj)] = True
    dropped = inplace[~has[g.POBJ[inplace]]]; inplace = inplace[has[g.POBJ[inplace]]]
    vf = np.full(len(cand), np.nan); bigc = big[cand]; vf[bigc] = (vis_[cand] / np.maximum(tot[cand], 1))[bigc]
    return dict(vfrac_polys=cand, vfrac=vf, dropped=dropped, prm=prm, region=region, res=res, D=D, I=I, M=M, inplace=inplace, phi=phi, Ga=Ga, Gb=Gb, A=A, pixobj=pixobj, J=J, cand=cand)
def loop_uv(g, T, polys):
    """phi for every loop of the given in-place polys: nearest same-object pixel + local Jacobian x offset."""
    prm = T['prm']; res = T['res']; region = T['region']
    L = np.concatenate([np.arange(g.PLS[p], g.PLS[p] + g.PLT[p]) for p in polys]) if len(polys) else np.zeros(0, np.int64)
    out = np.zeros((len(L), 2)); Av = prm.fwd(g.V[g.LV[L]]); obj = g.POBJ[g.LP[L]]
    for o in np.unique(obj):
        pm = np.nonzero(T['pixobj'] == o)[0]; lm = obj == o
        if len(pm) == 0: out[lm] = np.nan; continue
        tree = cKDTree(T['A'][pm, :2]); _, k = tree.query(Av[lm, :2]); q = pm[k]
        off = Av[lm, :2] - T['A'][q, :2]
        out[lm] = T['phi'][q] + T['Ga'][q] * off[:, :1] + T['Gb'][q] * off[:, 1:2]
    return L, out
