# v1.46.1 moulding: remove the small fin the wall clip left where the moulding wraps the front end of the side-panel top flange
# (BL 0.87-0.92, STA 3.585-3.672, WL 2.755-2.7735, both sides; it showed as a bright sliver above the stow door's outboard corner -
# without it the side panel's own face shows there, as in v1.46), and drop tiny disconnected moulding islands (< 200 tris).
#   finfix.py <in dump> <out dump> [STA0=3.585 | none (islands only)]
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = Dump(sys.argv[1]); S0 = sys.argv[3] if len(sys.argv) > 3 else '3.585'; ZONE = S0 != 'none'; S0 = float(S0) if ZONE else 0.0
T, mi = D.tris('CKPT_WinMould'); c = T.mean(1); bl = np.abs(c[:, 0])
fin = ZONE & (bl > 0.87) & (bl < 0.92) & (c[:, 1] > S0) & (c[:, 1] < 3.672) & (c[:, 2] > 2.755) & (c[:, 2] < 2.7735)
V = T.reshape(-1, 3); k = np.round(V / 1e-6).astype(np.int64); _, inv = np.unique(k, axis=0, return_inverse=True); F = inv.reshape(-1, 3); nv = F.max() + 1
r = np.r_[F[:, 0], F[:, 1], F[:, 2]]; cc = np.r_[F[:, 1], F[:, 2], F[:, 0]]
_, lab = connected_components(coo_matrix((np.ones(len(r)), (r, cc)), shape=(nv, nv)), directed=False); fl = lab[F[:, 0]]; cnt = np.bincount(fl)
isl = cnt[fl] < 200; keep = ~(fin | isl)
D.set('CKPT_WinMould', T[keep], mi[keep], D.mats('CKPT_WinMould')); D.save(sys.argv[2])
print(json.dumps({'fin': int(fin.sum()), 'island_tris': int(isl.sum()), 'kept': int(keep.sum())}))
