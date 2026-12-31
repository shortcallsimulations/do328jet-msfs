# v1.40 check: device dump of the built .blend vs the cloud expectation (changed objects) and vs the v1.39 main dump (everything else)
import sys, json, numpy as np
from scipy.spatial import cKDTree
DEV = sys.argv[1]; EXP = '/tmp/claude-0/cc/ck_v140b.npz'; BASE = '/tmp/claude-0/v140/ck_main_v139.npz'
A = np.load(DEV); MA = json.load(open(DEV + '.json')); E = np.load(EXP); ME = json.load(open(EXP + '.json')); Bz = np.load(BASE); MB = json.load(open(BASE + '.json'))
CH = ['CKPT_Liner', 'CKPT_HatchLining', 'CKPT_DomeLt', 'CKPT_DomeLt_Lit', 'CKPT_OH_SideTrim_L', 'CKPT_OH_SideTrim_R', 'CKPT_VisorRail_L', 'CKPT_VisorRail_R'] + \
     ['CKPT_ReadLt_%s%s' % (s, k) for s in 'LR' for k in ('', '_Knob', '_Lit', '_Click')] + ['CKPT_Visor_%s%s' % (s, k) for s in 'LR' for k in ('', '_Car', '_Click', '_Mount')]
def pts(Z, n): return Z[n + '__T'].reshape(-1, 3).astype(float)
res = {}
for n in CH:
    if n + '__T' not in A.files: res[n] = 'MISSING in device'; continue
    a, e = pts(A, n), pts(E, n)
    da, _ = cKDTree(e).query(a); de, _ = cKDTree(a).query(e)
    ta, te = len(A[n + '__T']), len(E[n + '__T'])
    res[n] = {'tris dev/exp': (ta, te), 'max dev->exp mm': round(da.max() * 1000, 3), 'max exp->dev mm': round(de.max() * 1000, 3), 'mats': MA[n]['mats'] == ME[n]['mats']}
other = []
for n in MB:
    if n in CH: continue
    if n not in MA: other.append((n, 'missing')); continue
    a, b = A[n + '__T'], Bz[n + '__T']
    if a.shape != b.shape: other.append((n, 'shape', a.shape, b.shape)); continue
    d = np.abs(a.astype(float) - b.astype(float)).max()
    if d > 1e-6: other.append((n, round(float(d) * 1000, 3)))
extra = [n for n in MA if n not in MB]
json.dump({'changed': res, 'other_diff': other, 'extra': extra}, open('/home/claude/do328/v140/cmp140.json', 'w'), indent=1)
for k, v in res.items(): print(k, v)
print('other objects differing from v1.39:', other[:20]); print('extra:', extra)
