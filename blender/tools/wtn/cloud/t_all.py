import sys, time, numpy as np, pickle
sys.path.insert(0, '.')
from wtn_lib import Geo
from tmpl import build, loop_uv
from tdefs import templates
g = Geo('wtn_geo.npz'); oc = np.load('wtn_occ.npz'); TO = oc['T'].astype(np.float64)
TALL = np.concatenate([g.V[g.TV], TO]); IDS = np.concatenate([g.TP, -2 - np.arange(len(TO))])
from tdefs import tri_groups
names, tobj, tset = tri_groups(g, oc)
TD = templates(g, TALL, names, tobj, tset); OUT = {}
for k, (s, prm, cand, occ) in TD.items():
    t0 = time.time()
    kw = dict(wrap_cut=3.0) if prm.__class__.__name__ == 'Polar' else dict(ndot=0.45)
    T = build(g, TALL, IDS, prm, cand, occ=occ, **kw)
    L, uv = loop_uv(g, T, T['inplace'])
    # resolve UV overlaps inside the template: of two overlapping polys the one further from the viewer (lower h at its centroid) leaves
    # the template (-> charts); fine raster 1.2 mm
    from wtn_lib import fragments
    hC = prm.fwd(g.PC)[:, 2]; removed = 0
    for it in range(4):
        srt = np.argsort(L); Ls = L[srt]; uvs = uv[srt]
        ip_ = T['inplace']; sel = np.isin(g.TP, ip_); TT = g.TL[sel]; tp = g.TP[sel]; li = np.searchsorted(Ls, TT)
        U3 = np.concatenate([uvs[li], np.zeros(li.shape + (1,))], 2)
        fp, fz, ft, sh = fragments(U3, uvs.min(0), uvs.max(0), 0.0012)
        # strict interior only (avoid shared-edge hits): recompute with a tiny inward tolerance is costly -> count a pair only if >= 2 px
        o_ = np.argsort(fp, kind='stable'); fps, fts = fp[o_], ft[o_]; same = fps[1:] == fps[:-1]
        a_ = tp[fts[:-1][same]]; b_ = tp[fts[1:][same]]; m_ = a_ != b_; a_, b_ = a_[m_], b_[m_]
        if not len(a_): break
        key = np.minimum(a_, b_) * len(g.PLS) + np.maximum(a_, b_); uk, cnt = np.unique(key, return_counts=True); m2 = cnt >= 2; uk, cnt = uk[m2], cnt[m2]
        if not len(uk): break
        pa_, pb_ = uk // len(g.PLS), uk % len(g.PLS)
        behind = np.where(np.abs(hC[pa_] - hC[pb_]) > 0.001, np.where(hC[pa_] < hC[pb_], pa_, pb_), np.where(g.PA[pa_] < g.PA[pb_], pa_, pb_))
        # a big poly with a hair of overlap stays (a few texels shared, hidden side); otherwise the behind one goes
        sig = (cnt * 0.0012 ** 2 >= 0.02 * g.PA[behind]) | (g.PA[behind] < 0.002)
        out = np.unique(behind[sig])
        if not len(out): break
        T['inplace'] = np.setdiff1d(T['inplace'], out); removed += len(out)
        keepL = np.isin(g.LP[L], T['inplace']); L, uv = L[keepL], uv[keepL]
    print('   overlap fix: removed %d polys' % removed, flush=True)
    lo = uv.min(0) if len(uv) else np.zeros(2); hi = uv.max(0) if len(uv) else np.zeros(2)
    print('%-10s %-8s cand %6d inplace %6d (%.2f m2) dropped %d  uv %.2f..%.2f x %.2f..%.2f = %.2f x %.2f m  nan %d  %.1f s' % (
        k, s, len(cand), len(T['inplace']), g.PA[T['inplace']].sum(), len(T['dropped']), lo[0], hi[0], lo[1], hi[1], hi[0] - lo[0], hi[1] - lo[1],
        int(np.isnan(uv).sum()), time.time() - t0), flush=True)
    OUT[k] = dict(set=s, inplace=T['inplace'], L=L, uv=uv, vfrac_polys=T['vfrac_polys'], vfrac=T['vfrac'])
pickle.dump(OUT, open('t_all.pkl', 'wb'))
