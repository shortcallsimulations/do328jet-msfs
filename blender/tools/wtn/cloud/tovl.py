import sys, pickle, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo, fragments
from collections import Counter
g = Geo('wtn_geo.npz'); O = pickle.load(open('t_all.pkl', 'rb')); res = float(sys.argv[2]) if len(sys.argv) > 2 else 1 / 377.0
for k in (sys.argv[1].split(',') if len(sys.argv) > 1 else O):
    o = O[k]; L = o['L']; srt = np.argsort(L); Ls = L[srt]; uv = o['uv'][srt]
    sel = np.isin(g.TP, o['inplace']); TT = g.TL[sel]; tp = g.TP[sel]; li = np.searchsorted(Ls, TT)
    T3 = np.concatenate([uv[li], np.zeros(li.shape + (1,))], 2)
    lo = uv.min(0); hi = uv.max(0)
    fp, fz, ft, sh = fragments(T3, lo, hi, res)
    # interior-only: shrink by requiring strict inside -> fragments uses >= -1e-6; count pixels covered by >1 poly of different objects
    o_ = np.argsort(fp, kind='stable'); fp, ft = fp[o_], ft[o_]
    same = fp[1:] == fp[:-1]; a = tp[ft[:-1][same]]; b = tp[ft[1:][same]]
    diffobj = g.POBJ[a] != g.POBJ[b]; diffpoly = a != b
    c = Counter(tuple(sorted((g.names[g.POBJ[x]], g.names[g.POBJ[y]]))) for x, y in zip(a[diffobj], b[diffobj]))
    print('%-10s overlap px (diff poly) %d, (diff object) %d' % (k, int(diffpoly.sum()), int(diffobj.sum())), c.most_common(4))
