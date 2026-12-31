# UV overlap census for the FUSELAGE texture set: per texel (N x N), how many triangles cover its centre; overlaps between different
# triangles = count >= 2.  Reports overlap texels with the parts / 3D positions involved.
import sys, numpy as np, json
NPZ, N = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2048
d = np.load(NPZ); P = d['P'].astype(np.float64); UV = d['UV'].astype(np.float64); PART = d['PART']; names = list(d['names'])
T = np.stack([UV[:, :, 0] * N - 0.5, (1.0 - UV[:, :, 1]) * N - 0.5], -1)
x0 = np.floor(T[:, :, 0].min(1)).astype(np.int64); x1 = np.ceil(T[:, :, 0].max(1)).astype(np.int64)
y0 = np.floor(T[:, :, 1].min(1)).astype(np.int64); y1 = np.ceil(T[:, :, 1].max(1)).astype(np.int64)
x0 = np.clip(x0, 0, N - 1); x1 = np.clip(x1, 0, N - 1); y0 = np.clip(y0, 0, N - 1); y1 = np.clip(y1, 0, N - 1)
cnt = np.zeros((N, N), np.int32); first = np.full((N, N), -1, np.int64); second = np.full((N, N), -1, np.int64)
w = (x1 - x0 + 1); h = (y1 - y0 + 1); area = w * h
order = np.argsort(area)
def edge(ax, ay, bx, by, px, py): return (bx - ax) * (py - ay) - (by - ay) * (px - ax)
for sz in np.unique(np.minimum(area, 4096)):
    pass
# bucket by (w, h) up to 64 x 64; larger triangles one by one
small = (w <= 64) & (h <= 64)
idx_all = np.nonzero(small)[0]
for bw in range(1, 65):
    for bh in range(1, 65):
        ids = idx_all[(w[idx_all] == bw) & (h[idx_all] == bh)]
        if len(ids) == 0: continue
        gx, gy = np.meshgrid(np.arange(bw), np.arange(bh), indexing='xy'); gx = gx.ravel(); gy = gy.ravel()
        for c0 in range(0, len(ids), max(1, 2000000 // (bw * bh))):
            ii = ids[c0:c0 + max(1, 2000000 // (bw * bh))]
            PX = x0[ii][:, None] + gx[None]; PY = y0[ii][:, None] + gy[None]
            A = T[ii]
            e0 = edge(A[:, 0, 0, None], A[:, 0, 1, None], A[:, 1, 0, None], A[:, 1, 1, None], PX, PY)
            e1 = edge(A[:, 1, 0, None], A[:, 1, 1, None], A[:, 2, 0, None], A[:, 2, 1, None], PX, PY)
            e2 = edge(A[:, 2, 0, None], A[:, 2, 1, None], A[:, 0, 0, None], A[:, 0, 1, None], PX, PY)
            inside = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
            area2 = edge(A[:, 0, 0], A[:, 0, 1], A[:, 1, 0], A[:, 1, 1], A[:, 2, 0], A[:, 2, 1])
            inside &= (np.abs(area2) > 1e-12)[:, None]
            r, c = np.nonzero(inside); tx = PX[r, c]; ty = PY[r, c]; tri = ii[r]
            np.add.at(cnt, (ty, tx), 1)
            f = first[ty, tx]; s0 = f < 0; first[ty[s0], tx[s0]] = tri[s0]
            s1 = (~s0) & (second[ty, tx] < 0); second[ty[s1], tx[s1]] = tri[s1]
big = np.nonzero(~small)[0]
for t in big:
    gx, gy = np.meshgrid(np.arange(x0[t], x1[t] + 1), np.arange(y0[t], y1[t] + 1)); A = T[t]
    e0 = edge(A[0, 0], A[0, 1], A[1, 0], A[1, 1], gx, gy); e1 = edge(A[1, 0], A[1, 1], A[2, 0], A[2, 1], gx, gy); e2 = edge(A[2, 0], A[2, 1], A[0, 0], A[0, 1], gx, gy)
    ins = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0)); ty, tx = gy[ins], gx[ins]
    np.add.at(cnt, (ty, tx), 1); f = first[ty, tx]; s0 = f < 0; first[ty[s0], tx[s0]] = t
    s1 = (~s0) & (second[ty, tx] < 0); second[ty[s1], tx[s1]] = t
ov = cnt >= 2
# ignore texels where both triangles share 2 vertices in 3D AND are coplanar-adjacent (edge texels): require 3D centroid distance > 2 cm
ty, tx = np.nonzero(ov); a = first[ty, tx]; b = second[ty, tx]
ca = P[a].mean(1); cb = P[b].mean(1); dd = np.linalg.norm(ca - cb, axis=1)
real = dd > 0.02
res = {'N': N, 'tris': int(len(P)), 'covered': int((cnt > 0).sum()), 'overlap_texels': int(real.sum())}
pairs = {}
for k in np.nonzero(real)[0]:
    key = tuple(sorted((names[PART[a[k]]], names[PART[b[k]]])))
    e = pairs.setdefault(key, {'n': 0, 'uv': [], 'p': []}); e['n'] += 1
    if len(e['uv']) < 3: e['uv'].append([round(tx[k] / N, 4), round(1 - ty[k] / N, 4)]); e['p'].append([[round(v, 3) for v in ca[k]], [round(v, 3) for v in cb[k]]])
res['pairs'] = sorted([{'parts': list(k), **v} for k, v in pairs.items()], key=lambda e: -e['n'])
np.save(sys.argv[3] if len(sys.argv) > 3 else 'ov.npy', np.stack([ty[real], tx[real]], 1))
print(json.dumps({k: v for k, v in res.items() if k != "pairs"})); [print(e["n"], e["parts"], e["uv"][0], e["p"][0]) for e in res["pairs"][:25]]; json.dump(res, open(sys.argv[3] + ".json", "w"))
