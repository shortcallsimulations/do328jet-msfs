# v1.46.1: wall SDF without the side panel's top flange.  The wall clip parked the moulding 1.5 mm above the flange top and wrapped it
# round the flange's front end (STA 3.605), which left a thin fin that shows as a bright sliver above the stow door's outboard corner.
# The flange (top, lip, underside: faces in the top band WL > 2.745 not parallel to the panel's main face) is dropped from the wall;
# the main face stays (it is what stops the skirt z-fighting the side panel).  Recomputed only in a box round the flange; the active-
# region offset of wsdf_r2 is kept.   wsdf_patch.py <final dump> <adds npz> <wsdf_r raw> <wsdf_r2> <out>
import sys, json, time, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/tmp/claude-0/sim146']
from dumpedit import Dump
from sdist import closest_pt_tri
from scipy.spatial import cKDTree
dump, addf, wr, wr2, out = sys.argv[1:6]; t0 = time.time(); FAR = 0.05
D = Dump(dump); L, _ = D.tris('CKPT_Liner'); A = np.load(addf)['T']; S, _ = D.tris('CKPT_SidePanel_L')
c = S.mean(1); n = np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]); ar = np.linalg.norm(n, axis=1); n /= ar[:, None] + 1e-30
k = (c[:, 2] > 2.60) & (c[:, 2] < 2.73) & (c[:, 1] > 3.6) & (c[:, 1] < 3.9); nm = (n[k] * ar[k, None]).sum(0); nm /= np.linalg.norm(nm)
flange = (c[:, 2] > 2.745) & (n @ nm < 0.5); S2 = S[~flange]
T = np.concatenate([L, A, S2]); T = T[T.mean(1)[:, 0] > 0]
N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-30
Z = np.load(wr); G = Z['G'].copy(); lo = Z['lo']; h = float(Z['h']); G2 = np.load(wr2)['G']
bx0 = np.array([0.80, 3.55, 2.70]); bx1 = np.array([1.06, 4.10, 2.82])
i0 = np.maximum(np.floor((bx0 - lo) / h).astype(int), 0); i1 = np.minimum(np.ceil((bx1 - lo) / h).astype(int) + 1, np.array(G.shape))
sub = G[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]; idx = np.argwhere(sub < FAR - 1e-6)
P = lo + h * (idx + i0); kdT = cKDTree(T.mean(1)); new = np.full(len(P), FAR, np.float32)
for c0 in range(0, len(P), 200000):
    p = P[c0:c0 + 200000]; _, J = kdT.query(p, k=16); best = np.full(len(p), np.inf); sd = np.full(len(p), FAR)
    for j in range(J.shape[1]):
        t = J[:, j]; Q = closest_pt_tri(p, T[t, 0], T[t, 1], T[t, 2]); dd = np.linalg.norm(p - Q, axis=1); s_ = ((p - Q) * N[t]).sum(1)
        lt = np.sqrt(np.maximum(dd ** 2 - s_ ** 2, 0)); m = (lt < 0.002) & (dd < best); best[m] = dd[m]; sd[m] = s_[m]
    new[c0:c0 + 200000] = np.clip(sd, -FAR, FAR)
old = sub[tuple(idx.T)]; dif = np.abs(new - old)
dfl = cKDTree(S[flange].reshape(-1, 3)).query(P)[0]
far = dfl > 0.03
G3 = G2.copy(); gi = tuple((idx + i0).T); G3[gi] = new + (G2[gi] - G[gi])
np.savez(out, G=G3, lo=lo, h=h)
print(json.dumps({'flange_faces': int(flange.sum()), 'pts': len(P), 'changed>0.5mm': int((dif > 5e-4).sum()), 'far_from_flange_maxdiff_mm': round(float(dif[far].max()) * 1000, 3) if far.any() else None,
                  'near_maxdiff_mm': round(float(dif[~far].max()) * 1000, 2), 's': round(time.time() - t0)}))
