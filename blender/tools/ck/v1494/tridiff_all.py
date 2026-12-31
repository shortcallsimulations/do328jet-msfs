import json, sys, numpy as np
from collections import Counter
exec(open('builtcmp.py').read().split("gs, As =")[0])
ga, Aa = loader(sys.argv[1]); gb, Ab = loader(sys.argv[2])
def alltris(g, A):
    C = Counter()
    for m in g['meshes']:
        for p in m['primitives']:
            mat = g['materials'][p['material']]['name']
            P = A(p['attributes']['POSITION']); I = A(p['indices']).ravel().astype(np.int64).reshape(-1, 3)
            T = np.round(P[I], 4)
            for t in T: C[(tuple(sorted(map(tuple, t))), mat)] += 1
    return C
a = alltris(ga, Aa); b = alltris(gb, Ab)
oa = a - b; ob = b - a
def summ(D):
    S = {}
    for (t, mat), n in D.items():
        c = np.mean(np.array(t), 0); key = mat
        s = S.setdefault(key, [0, [], []]); s[0] += n; s[1].append(c)
    for k, (n, cs, _) in S.items():
        cs = np.array(cs); print('   ', k, n, 'BL %.2f..%.2f WL %.2f..%.2f STA %.2f..%.2f' % (cs[:,0].min(), cs[:,0].max(), cs[:,1].min()+2.5, cs[:,1].max()+2.5, 9.887-cs[:,2].max(), 9.887-cs[:,2].min()))
print('only in A (v1.49.1):'); summ(oa)
print('only in B (new):'); summ(ob)
