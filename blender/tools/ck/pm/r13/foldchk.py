import json, pickle, numpy as np, sys
D = pickle.load(open('dumpb.pkl', 'rb'))
OV = {}
for fn in sys.argv[1:]: OV.update(json.load(open(fn)))
for n, o in OV.items():
    if not o['idx']: continue
    V0 = np.array(D[n]['v']); V1 = V0.copy(); V1[o['idx']] = o['co']
    moved = np.zeros(len(V0), bool); moved[o['idx']] = True
    flips = 0; big = 0; tot = 0; thin = 0
    for f in D[n]['f']:
        if not moved[f].any(): continue
        tot += 1
        a0 = np.zeros(3); a1 = np.zeros(3)
        for k in range(1, len(f)-1):
            a0 += np.cross(V0[f[k]]-V0[f[0]], V0[f[k+1]]-V0[f[0]]); a1 += np.cross(V1[f[k]]-V1[f[0]], V1[f[k+1]]-V1[f[0]])
        if np.linalg.norm(a0) < 2e-7: continue
        if np.linalg.norm(a1) < 1e-14: thin += 1; continue
        c = a0@a1/np.linalg.norm(a0)/np.linalg.norm(a1)
        if c < 0: flips += 1
        elif c < 0.5: big += 1
        if np.linalg.norm(a1) < 0.05*np.linalg.norm(a0): thin += 1
    print('%-26s faces touched %5d  flipped %4d  turned>60deg %4d  area<5%% %4d' % (n, tot, flips, big, thin))
