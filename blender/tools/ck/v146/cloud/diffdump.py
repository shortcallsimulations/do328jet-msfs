# diffdump.py <base dump> <new dump>: which objects differ (deleted / new / triangles / materials only)
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
def load(p):
    Z = np.load(p); M = json.load(open(p + '.json')); return Z, M
def diff(a, b):
    ZA, MA = load(a); ZB, MB = load(b); na = set(MA); nb = set(MB); out = {'deleted': sorted(na - nb), 'new': sorted(nb - na), 'changed': {}}
    for n in sorted(na & nb):
        if n + '__T' not in ZA.files or n + '__T' not in ZB.files:
            if (n + '__T' in ZA.files) != (n + '__T' in ZB.files): out['changed'][n] = 'tris presence'
            continue
        TA = ZA[n + '__T']; TB = ZB[n + '__T']; mA = ZA[n + '__mi']; mB = ZB[n + '__mi']
        same_t = TA.shape == TB.shape and np.array_equal(TA, TB)
        matsA = MA[n].get('mats'); matsB = MB[n].get('mats')
        if same_t and np.array_equal(mA, mB) and matsA == matsB: continue
        if same_t: out['changed'][n] = 'materials only'
        else: out['changed'][n] = 'tris %d -> %d' % (len(TA.reshape(-1, 9)), len(TB.reshape(-1, 9)))
    return out
if __name__ == '__main__':
    print(json.dumps(diff(sys.argv[1], sys.argv[2]), indent=1))
