# cloud ray caster over dumped triangles (with optional vertex overrides) for UHQ photo pixels
import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
J = json.load(open('_dump_r13.json'))
p = np.array([-0.0271762433, 4.30856011, 2.93684135, 3.12009388, -0.241151434, -0.00252402446, 2361.97971, 0.0, 0.0, -0.0661736784]); CAM = Cam(p, 5820, 3825)
def tris(names, over=None):
    T = []; O = []
    for k, n in enumerate(names):
        v = J[n]; pos = {i: j for j, i in enumerate(v['idx'])}; V = np.array(v['v'])
        if over and n in over:
            for i, co in zip(over[n]['idx'], over[n]['co']):
                if i in pos: V[pos[i]] = co
        for f in v['f']:
            if not all(i in pos for i in f): continue
            P = V[[pos[i] for i in f]]
            for a in range(1, len(P)-1): T.append([P[0], P[a], P[a+1]]); O.append(k)
    return np.array(T), np.array(O)
def cast(T, O, u, v):
    o, d = CAM.ray(u, v)
    v0 = T[:, 0]; e1 = T[:, 1]-v0; e2 = T[:, 2]-v0
    pv = np.cross(d, e2); det = e1@pv if e1.ndim == 1 else np.einsum('ij,ij->i', e1, pv)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1/np.where(ok, det, 1), 0)
    tv = o-v0; uu = np.einsum('ij,ij->i', tv, pv)*inv; q = np.cross(tv, e1); vv = (q@d)*inv; t = np.einsum('ij,ij->i', e2, q)*inv
    m = ok & (uu >= 0) & (vv >= 0) & (uu+vv <= 1) & (t > 1e-6)
    if not m.any(): return None, None
    j = np.argmin(np.where(m, t, np.inf)); return O[j], o+d*t[j]
