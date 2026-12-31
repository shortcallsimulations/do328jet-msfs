# coverage mask (texel centres inside any UV triangle) of a set at 4096 -> npy
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/wtn')
from wtn_lib import Geo
S = sys.argv[1]; N = 4096
g = Geo('/home/claude/do328/wtn/wtn_geo.npz'); UV = np.load('/home/claude/do328/wtn/wtn_uv_r5.npz')['UV'].astype(np.float64)
objs = [i for i, m in enumerate(g.meta) if m['set'] == S]; P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
TL = g.TL[np.isin(g.TP, P)]; T = UV[TL]
tx = T[:, :, 0] * N - 0.5; ty = (1 - T[:, :, 1]) * N - 0.5
COV = np.zeros((N, N), bool)
x0 = np.clip(np.ceil(tx.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.floor(tx.max(1)), 0, N - 1).astype(np.int64)
y0 = np.clip(np.ceil(ty.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.floor(ty.max(1)), 0, N - 1).astype(np.int64)
nx = np.maximum(x1 - x0 + 1, 0); ny = np.maximum(y1 - y0 + 1, 0); c = nx * ny; idx = np.nonzero(c)[0]; st = 0
while st < len(idx):
    cc = np.cumsum(c[idx[st:]]); en = st + max(1, int(np.searchsorted(cc, 4_000_000))); s = idx[st:en]; st = en
    cs = c[s]; t = np.repeat(np.arange(len(s)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
    ix = x0[s][t] + off % nx[s][t]; iy = y0[s][t] + off // nx[s][t]
    ax, ay = tx[s, 0][t], ty[s, 0][t]; bx, by = tx[s, 1][t], ty[s, 1][t]; cx, cy = tx[s, 2][t], ty[s, 2][t]
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
    ins = (w0 > 0.02) & (w1 > 0.02) & (w2 > 0.02); COV[iy[ins], ix[ins]] = True
np.save('cov_%s.npy' % S, COV); print(S, COV.mean())
