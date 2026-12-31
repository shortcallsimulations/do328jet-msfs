# emulate a bay split on the deployed gear-up pose: bay node -> <bay>_VIS (grown set, glTF tri ids) + <bay> (rest)  -> tris_emu_<tag>.pkl
import pickle, json, numpy as np, collections, sys
K = 2; SRC = sys.argv[1]; OUT = sys.argv[2]; SETS = sys.argv[3:]
tris = pickle.load(open('tris_T0.00.pkl', 'rb')); S = [json.load(open(f)) for f in SETS]
for tag in ('MLG_L', 'MLG_R', 'NLG'):
    bay = S[0][tag]['bay']; bt = tris[bay]
    key = np.round(bt.reshape(-1, 3).astype(np.float64) / 1e-5).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    v2f = collections.defaultdict(list)
    for f, vs in enumerate(vid):
        for v in vs: v2f[v].append(f)
    cur = set().union(*[set(s[tag]['ids']) for s in S])
    for _ in range(K):
        vs = {v for f in cur for v in vid[f]}; cur |= {f for v in vs for f in v2f[v]}
    m = np.zeros(len(bt), bool); m[sorted(cur)] = True
    tris[bay + '_VIS'] = bt[m]; tris[bay] = bt[~m]; print(tag, m.sum(), (~m).sum())
pickle.dump(tris, open(OUT, 'wb'))
