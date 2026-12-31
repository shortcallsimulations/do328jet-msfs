# StowWall_L/R inboard lip trimmed on the photo's lining edge (UHQ, F/O end: (BL 0.564, WL 2.781) -> (0.632, 2.743) on the panel
# plane): the tip above WL 2.743 is dropped where |BL| < 0.564 + 1.8 (2.781 - WL); exact split.   stow_trim.py <in dump> <out dump>
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq147']
from dumpedit import Dump
from edits_v3 import split, area
src, out = sys.argv[1:3]; D = Dump(src); rep = {}
g = lambda P: np.maximum(np.abs(P[:, 0]) - (0.564 + 1.8 * (2.781 - P[:, 2])), 2.743 - P[:, 2])     # only the tip above WL 2.743
for s in 'LR':
    n = 'CKPT_StowWall_' + s; T, mi = D.tris(n); T2, m2, side = split(T, mi, g); k = side & (area(T2) > 1e-11)
    rep[n] = {'before': len(T), 'dropped_cm2': round(float(area(T2[~side]).sum() * 1e4), 1), 'after': int(k.sum())}
    D.set(n, T2[k], m2[k], D.mats(n))
D.save(out); print(json.dumps(rep))
