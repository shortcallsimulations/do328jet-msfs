import json, numpy as np, sys
D = json.load(open('dumpb.json')); O = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'r14_data.json'))['verts']
for n, o in O.items():
    e = D[n]; pos = {i: np.array(c) for i, c in zip(e['idx'], e['co'])}; pos.update({i: np.array(c) for i, c in zip(e['xidx'], e['xco'])})
    new = dict(pos); new.update({i: np.array(c) for i, c in zip(o['idx'], o['co'])}); moved = set(o['idx'])
    flips = turned = thin = tot = 0; worst = 1.0
    for f in e['faces']:
        if not moved.intersection(f): continue
        tot += 1; a0 = np.zeros(3); a1 = np.zeros(3)
        for k in range(1, len(f)-1):
            a0 += np.cross(pos[f[k]]-pos[f[0]], pos[f[k+1]]-pos[f[0]]); a1 += np.cross(new[f[k]]-new[f[0]], new[f[k+1]]-new[f[0]])
        n0, n1 = np.linalg.norm(a0), np.linalg.norm(a1)
        if n0 < 2e-7: continue
        if n1 < 1e-14: thin += 1; continue
        c = a0@a1/n0/n1; worst = min(worst, c)
        if c < 0: flips += 1
        elif c < 0.5: turned += 1
        if n1 < 0.2*n0: thin += 1
    print('%-26s faces %5d flipped %3d turned>60 %3d area<20%% %3d  worst cos %.3f' % (n, tot, flips, turned, thin, worst))
