# multi-direction visibility of the set faces (rest pose) with all exterior occluders: z-buffer per direction (1 cm),
# a face is visible from a direction if it faces it (n.d > 0.05) and (it owns a pixel, or its centroid is within tol of the depth there).
import sys, time, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo, zbuffer
g = Geo('wtn_geo.npz'); oc = np.load('wtn_occ.npz'); TO = oc['T'].astype(np.float64)
TS = g.V[g.TV]; NS = len(TS)
TALL = np.concatenate([TS, TO]); IDS = np.concatenate([g.TP, -2 - np.arange(len(TO))])   # set tris -> poly id, occluders negative
def fib(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
def basis(d):
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(d, a); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); return np.stack([e1, e2, d], 0)   # rows: x', y', z' (= d)
def run(region_polys, ndir=64, res=0.01, tol=0.0015, pad=3.0, tag=""):
    t0 = time.time(); P = region_polys; C = g.PC[P]; N = g.PN[P]
    lo3 = C.min(0) - 0.05; hi3 = C.max(0) + 0.05
    cen = TALL.mean(1); keep = np.all((cen > lo3 - pad) & (cen < hi3 + pad), 1)
    T = TALL[keep]; ids = IDS[keep]
    vis = np.zeros(len(P), bool); nvis = np.zeros(len(P), np.int32); pos = {p: i for i, p in enumerate(P)}
    pidx = np.full(len(g.PLS), -1, np.int64); pidx[P] = np.arange(len(P))
    corners = np.array([[x, y, z] for x in (lo3[0], hi3[0]) for y in (lo3[1], hi3[1]) for z in (lo3[2], hi3[2])])
    for d in fib(ndir):
        B = basis(d); Tr = T @ B.T; cc = corners @ B.T
        lo = (cc[:, 0].min(), cc[:, 1].min()); hi = (cc[:, 0].max(), cc[:, 1].max())
        D, I = zbuffer(Tr, 2, 1, lo, hi, res, ids=ids)
        own = np.unique(I[I >= 0]); own = own[pidx[own] >= 0]
        facing = (N @ d) > 0.05
        hit = np.zeros(len(P), bool); hit[pidx[own]] = True
        Cr = C @ B.T; ix = np.clip(((Cr[:, 0] - lo[0]) / res).astype(int), 0, D.shape[1] - 1); iy = np.clip(((Cr[:, 1] - lo[1]) / res).astype(int), 0, D.shape[0] - 1)
        ok = Cr[:, 2] >= D[iy, ix] - tol
        v = facing & (hit | ok); vis |= v; nvis += v
    print(tag, 'visible %d / %d polys, area %.2f / %.2f m2, %.0f s' % (vis.sum(), len(P), g.PA[P][vis].sum(), g.PA[P].sum(), time.time() - t0))
    return vis, nvis
if __name__ == '__main__':
    out = {}
    for s in ('WINGS', 'TAIL', 'NACELLES'):
        objs = [i for i, m in enumerate(g.meta) if m['set'] == s]
        P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
        vis, nvis = run(P, ndir=int(sys.argv[1]) if len(sys.argv) > 1 else 64, tag=s)
        out[s + '_P'] = P; out[s + '_vis'] = vis; out[s + '_nvis'] = nvis
    np.savez_compressed('vis_rest2.npz', **out)
