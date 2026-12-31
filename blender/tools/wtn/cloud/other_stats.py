import sys, pickle, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
from scipy.spatial import cKDTree
from collections import defaultdict
import layout
g = Geo('wtn_geo.npz'); O = pickle.load(open('t_all.pkl', 'rb')); vis = dict(np.load('vis_rest.npz'))
s = sys.argv[1]
P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i, mm in enumerate(g.meta) if mm['set'] == s])
ip = np.concatenate([O[k]['inplace'] for k in layout.ARR[s]]); oth = np.setdiff1d(P, ip)
mov_obj = np.array([any(n.startswith(p) for p in layout.MOVING) or (g.meta[i]['parent'] or '').startswith(layout.MOVING) for i, n in enumerate(g.names)])
MV = np.concatenate([g.V[g.OV[i]:g.OV[i + 1]] for i in np.nonzero(mov_obj)[0]]); tree = cKDTree(MV)
dist, _ = tree.query(g.PC[oth], distance_upper_bound=0.2)
vmap = np.zeros(len(g.PLS), bool); vmap[vis[s + '_P'][vis[s + '_vis']]] = True
cat = np.where(vmap[oth], 'visible', np.where(mov_obj[g.POBJ[oth]], 'moving', np.where(dist < 0.15, 'near_moving', 'hidden')))
T = defaultdict(float)
for p, c in zip(oth, cat): T[(g.names[g.POBJ[p]], c)] += g.PA[p]
tot = defaultdict(float)
for (n, c), a in T.items(): tot[c] += a
print({k: round(v, 2) for k, v in tot.items()})
for (n, c), a in sorted(T.items(), key=lambda x: -x[1])[:25]: print('%-28s %-12s %.2f' % (n, c, a))
