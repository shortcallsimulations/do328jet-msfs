# merge several LTX dumps into one (one atlas for a whole panel group).  python3 ltx_merge.py <out.npz> <in1.npz> <in2.npz> ...
import sys, json, numpy as np
out = sys.argv[1]; V, F, FO, FM = [], [], [], []; J = {'objects': [], 'materials': {}}; vo = 0; oo = 0
for p in sys.argv[2:]:
    d = np.load(p); j = json.load(open(p + '.json'))
    V.append(d['V']); f = d['F'].copy(); f[f >= 0] += vo; F.append(f); FO.append(d['FO'] + oo); FM.append(d['FM'])
    J['objects'] += j['objects']; J['materials'].update(j['materials']); vo += len(d['V']); oo += len(j['objects'])
np.savez_compressed(out, V=np.vstack(V), F=np.vstack(F), FO=np.concatenate(FO), FM=np.concatenate(FM)); json.dump(J, open(out + '.json', 'w'), indent=1)
print('merged', len(J['objects']), 'objects', sum(len(x) for x in FO), 'faces')
