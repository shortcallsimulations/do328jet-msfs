import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/pm'); sys.path.insert(0, '/home/claude/do328/ns')
from cams import load
exec(open('/home/claude/do328/r13/glasstop_res.py').read())
L = np.array([v[4] for k, v in sorted(R.items(), key=lambda t: int(t[0])) if v[4] and int(k) <= 1700])
Rr = L * [-1, 1, 1]
C = load()
for n, (cam, f) in C.items():
    for side, P in (('L', L), ('R', Rr)):
        uv = cam.proj(P); inn = (uv[:, 0] > 0) & (uv[:, 0] < cam.W) & (uv[:, 1] > 0) & (uv[:, 1] < cam.H)
        print(n, side, cam.W, cam.H, 'in %d/%d' % (inn.sum(), len(P)), np.round(uv[[0, len(P)//2, -1]]).astype(int).tolist())
