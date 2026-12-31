import sys, json, pickle, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
from collections import Counter
g = Geo('wtn_geo.npz'); d = np.load('wtn_uv_r5.npz'); UV = d['UV'].astype(np.float64); N = 4096
O = pickle.load(open('t_all.pkl', 'rb')); cls = {}
for k, o in O.items():
    for p in o['inplace']: cls[int(p)] = k
s = sys.argv[1]
objs = [i for i, m in enumerate(g.meta) if m['set'] == s]; P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
sel = np.isin(g.TP, P); TT = g.TL[sel]; tp = g.TP[sel]; U = UV[TT] * N
Xs = U[:, :, 0] - 0.5; Ys = U[:, :, 1] - 0.5
x0 = np.clip(np.ceil(Xs.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.floor(Xs.max(1)), 0, N - 1).astype(np.int64)
y0 = np.clip(np.ceil(Ys.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.floor(Ys.max(1)), 0, N - 1).astype(np.int64)
nx = np.maximum(x1 - x0 + 1, 0); ny = np.maximum(y1 - y0 + 1, 0); c = nx * ny
idx = np.nonzero(c > 0)[0]; st = 0; LIM = 5_000_000; owner = np.full((N, N), -1, np.int64); pairs = Counter()
while st < len(idx):
    cc = np.cumsum(c[idx[st:]]); en = st + max(1, int(np.searchsorted(cc, LIM))); s_ = idx[st:en]; st = en
    cs = c[s_]; t = np.repeat(np.arange(len(s_)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
    ix = x0[s_][t] + off % nx[s_][t]; iy = y0[s_][t] + off // nx[s_][t]
    ax, ay = Xs[s_, 0][t], Ys[s_, 0][t]; bx, by = Xs[s_, 1][t], Ys[s_, 1][t]; cx, cy = Xs[s_, 2][t], Ys[s_, 2][t]
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
    ins = (w0 > 1e-7) & (w1 > 1e-7) & (w2 > 1e-7); ix, iy, tt = ix[ins], iy[ins], s_[t[ins]]
    # process sequentially in chunks so pairs are found against earlier owners
    prev = owner[iy, ix]; diff = (prev >= 0) & (tp[np.maximum(prev, 0)] != tp[tt])
    for a_, b_ in zip(tp[prev[diff]], tp[tt[diff]]):
        ka = (g.names[g.POBJ[a_]], cls.get(int(a_), 'other')); kb = (g.names[g.POBJ[b_]], cls.get(int(b_), 'other'))
        pairs[tuple(sorted([ka, kb]))] += 1
    owner[iy, ix] = tt
for k, v in pairs.most_common(25): print(v, k)
