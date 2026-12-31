# Independent check of vis_conv.json: new seed, same viewer rule; which visible bay triangles fall outside the set grown by k face rings
# (rings by shared vertices, positions rounded to 1e-5 m).
import pickle, numpy as np, json, collections, sys, time
exec(open('vis_conv.py').read().split("out = {}")[0].replace("rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)", "rng = np.random.default_rng(999)"))
V0 = json.load(open('vis_conv.json')); NP = int(sys.argv[1]) if len(sys.argv) > 1 else 150
def rings(bt, ids, kmax):
    key = np.round(bt.reshape(-1, 3) / 1e-5).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    v2f = collections.defaultdict(list)
    for f, vs in enumerate(vid):
        for v in vs: v2f[v].append(f)
    sets = [set(ids)]; cur = set(ids)
    for k in range(kmax):
        vs = {v for f in cur for v in vid[f]}; cur = cur | {f for v in vs for f in v2f[v]}; sets.append(set(cur))
    return sets
res = {}; SEEN = {}
for tag, (bay, lo, hi) in BAYS.items():
    lo, hi = np.array(lo), np.array(hi); bt = tris[bay].astype(np.float64); s0 = start[bay]; nb = len(bt)
    P = rng.uniform(lo, hi, (40000, 3)); ok = np.zeros(len(P), bool)
    for i in range(0, len(P), 2000): ok[i:i + 2000] = outside(P[i:i + 2000])
    Vw = P[ok]; seen = collections.Counter()
    for p in range(NP):
        n = 1_000_000; vi = rng.integers(0, len(Vw), n); ti = rng.integers(0, nb, n)
        u = rng.random((n, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]
        tg = bt[ti, 0] + u[:, :1] * (bt[ti, 1] - bt[ti, 0]) + u[:, 1:] * (bt[ti, 2] - bt[ti, 0])
        D = tg - Vw[vi]; D /= np.linalg.norm(D, axis=1, keepdims=True)
        idx = R.intersects_first(Vw[vi], D); b = idx[(idx >= s0) & (idx < s0 + nb)] - s0
        for f in b: seen[int(f)] += 1
    S = rings(bt, V0[tag]['ids'], 5)
    ids = sorted(seen); C = bt[ids].mean(1)
    SEEN[tag] = {'bay': bay, 'ids': ids, 'counts': [seen[i] for i in ids], 'centroids_gltf': np.round(C, 5).tolist(),
                 'centroids_blender': np.round(np.stack([C[:, 0], 9.887 - C[:, 2], C[:, 1] + 2.5], 1), 5).tolist()}
    res[tag] = {'seen': len(seen), 'outside_k': [int(sum(1 for f in seen if f not in S[k])) for k in range(6)], 'set_k_sizes': [len(s) for s in S],
                'hits_outside_k': [int(sum(c for f, c in seen.items() if f not in S[k])) for k in range(6)], 'hits': int(sum(seen.values()))}
    print(tag, res[tag], flush=True)
json.dump(res, open("vis_valid.json", "w"), indent=1)
json.dump(SEEN, open('vis_valid_seen.json', 'w'))
print('VALID_DONE')
