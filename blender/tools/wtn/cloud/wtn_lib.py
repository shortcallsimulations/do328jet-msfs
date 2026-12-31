# Cloud helpers for the WINGS / TAIL / NACELLES UV design (step 2): load the dump, fan-triangulate, orthographic z-buffer.
import numpy as np, json
class Geo:
    def __init__(self, path):
        d = np.load(path)
        for k in d.files: setattr(self, k, d[k])
        self.meta = json.loads(str(self.META)); self.names = [m['name'] for m in self.meta]; self.mats = [str(m) for m in self.MATS]
        self.idx = {n: i for i, n in enumerate(self.names)}
        # fan triangulation of every polygon: tri -> (poly, loop a, loop b, loop c)
        P = np.repeat(np.arange(len(self.PLS)), self.PLT - 2)
        k = np.arange(len(P)) - np.repeat(np.cumsum(self.PLT - 2) - (self.PLT - 2), self.PLT - 2)
        s = self.PLS[P]; self.TP = P; self.TL = np.stack([s, s + 1 + k, s + 2 + k], 1)
        self.TV = self.LV[self.TL]
        self.POBJ = np.repeat(np.arange(len(self.names)), np.diff(self.OP))
        # polygon centroids + areas
        k2 = np.arange(self.PLT.sum()) - np.repeat(np.cumsum(self.PLT) - self.PLT, self.PLT); li = np.repeat(self.PLS, self.PLT) + k2
        self.LP = np.empty(len(self.LV), np.int64); self.LP[li] = np.repeat(np.arange(len(self.PLS)), self.PLT)
        cs = np.zeros((len(self.PLS), 3)); np.add.at(cs, self.LP, self.V[self.LV]); self.PC = cs / self.PLT[:, None]
        T = self.V[self.TV]; a = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        self.PA = np.bincount(self.TP, a, len(self.PLS))
    def polys(self, name):
        i = self.idx[name]; return np.arange(self.OP[i], self.OP[i + 1])
def zbuffer(T, axis, sign, lo, hi, res, ids=None):
    """Orthographic z-buffer of triangles T (n,3,3) looking along -sign*axis (sign=+1: from +axis side, keeps max coordinate).
    Image plane = the two other axes (a0, a1) in order; lo/hi = (a0min, a1min), (a0max, a1max); res = m per px.
    Returns depth (sign * coord, -inf empty), id image (-1 empty)."""
    ax = [i for i in range(3) if i != axis]; nx = int(np.ceil((hi[0] - lo[0]) / res)); ny = int(np.ceil((hi[1] - lo[1]) / res))
    D = np.full((ny, nx), -np.inf); I = np.full((ny, nx), -1, np.int64)
    X = (T[:, :, ax[0]] - lo[0]) / res - 0.5; Y = (T[:, :, ax[1]] - lo[1]) / res - 0.5; Z = sign * T[:, :, axis]
    x0 = np.clip(np.floor(X.min(1)), 0, nx - 1).astype(np.int64); x1 = np.clip(np.ceil(X.max(1)), 0, nx - 1).astype(np.int64)
    y0 = np.clip(np.floor(Y.min(1)), 0, ny - 1).astype(np.int64); y1 = np.clip(np.ceil(Y.max(1)), 0, ny - 1).astype(np.int64)
    ok = (X.max(1) >= -0.5) & (X.min(1) <= nx) & (Y.max(1) >= -0.5) & (Y.min(1) <= ny)
    cnt = np.where(ok, (x1 - x0 + 1) * (y1 - y0 + 1), 0); order = np.argsort(cnt); order = order[cnt[order] > 0]; start = 0; LIM = 4_000_000
    if ids is None: ids = np.arange(len(T))
    while start < len(order):
        c = np.cumsum(cnt[order[start:]]); end = start + max(1, int(np.searchsorted(c, LIM))); s = order[start:end]; start = end
        cs = cnt[s]; tri = np.repeat(np.arange(len(s)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        nxs = (x1 - x0 + 1)[s][tri]; ix = x0[s][tri] + off % nxs; iy = y0[s][tri] + off // nxs
        ax_, ay = X[s, 0][tri], Y[s, 0][tri]; bx, by = X[s, 1][tri], Y[s, 1][tri]; cx, cy = X[s, 2][tri], Y[s, 2][tri]
        den = (by - cy) * (ax_ - cx) + (cx - bx) * (ay - cy); bad = np.abs(den) < 1e-12; den = np.where(bad, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax_ - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        e = -1e-6; ins = (w0 >= e) & (w1 >= e) & (w2 >= e) & ~bad
        if not ins.any(): continue
        tt = s[tri[ins]]; z = Z[tt, 0] * w0[ins] + Z[tt, 1] * w1[ins] + Z[tt, 2] * w2[ins]; yy = iy[ins]; xx = ix[ins]
        o = np.lexsort((z, yy * nx + xx)); yy, xx, z, tt = yy[o], xx[o], z[o], tt[o]
        last = np.r_[(yy * nx + xx)[1:] != (yy * nx + xx)[:-1], True]; yy, xx, z, tt = yy[last], xx[last], z[last], tt[last]
        upd = z > D[yy, xx]; D[yy[upd], xx[upd]] = z[upd]; I[yy[upd], xx[upd]] = ids[tt[upd]]
    return D, I
def fragments(T, lo, hi, res):
    """all pixel fragments of triangles T (n,3,3) already in (a, b, depth): returns (flat pixel index, depth, triangle index), grid shape"""
    nx = int(np.ceil((hi[0] - lo[0]) / res)); ny = int(np.ceil((hi[1] - lo[1]) / res))
    X = (T[:, :, 0] - lo[0]) / res - 0.5; Y = (T[:, :, 1] - lo[1]) / res - 0.5; Z = T[:, :, 2]
    x0 = np.clip(np.floor(X.min(1)), 0, nx - 1).astype(np.int64); x1 = np.clip(np.ceil(X.max(1)), 0, nx - 1).astype(np.int64)
    y0 = np.clip(np.floor(Y.min(1)), 0, ny - 1).astype(np.int64); y1 = np.clip(np.ceil(Y.max(1)), 0, ny - 1).astype(np.int64)
    ok = (X.max(1) >= -0.5) & (X.min(1) <= nx) & (Y.max(1) >= -0.5) & (Y.min(1) <= ny)
    cnt = np.where(ok, (x1 - x0 + 1) * (y1 - y0 + 1), 0); idx = np.nonzero(cnt)[0]; out_p, out_z, out_t = [], [], []; st = 0; LIM = 4_000_000
    while st < len(idx):
        c = np.cumsum(cnt[idx[st:]]); en = st + max(1, int(np.searchsorted(c, LIM))); s = idx[st:en]; st = en
        cs = cnt[s]; tri = np.repeat(np.arange(len(s)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        nxs = (x1 - x0 + 1)[s][tri]; ix = x0[s][tri] + off % nxs; iy = y0[s][tri] + off // nxs
        ax_, ay = X[s, 0][tri], Y[s, 0][tri]; bx, by = X[s, 1][tri], Y[s, 1][tri]; cx, cy = X[s, 2][tri], Y[s, 2][tri]
        den = (by - cy) * (ax_ - cx) + (cx - bx) * (ay - cy); bad = np.abs(den) < 1e-12; den = np.where(bad, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax_ - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & ~bad
        tt = s[tri[ins]]; z = Z[tt, 0] * w0[ins] + Z[tt, 1] * w1[ins] + Z[tt, 2] * w2[ins]
        out_p.append(iy[ins] * nx + ix[ins]); out_z.append(z); out_t.append(tt)
    if not out_p: return np.zeros(0, np.int64), np.zeros(0), np.zeros(0, np.int64), (ny, nx)
    return np.concatenate(out_p), np.concatenate(out_z), np.concatenate(out_t), (ny, nx)
