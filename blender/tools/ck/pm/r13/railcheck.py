import json, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/ns'); from geo import Cam
p = np.array([-0.0271762433, 4.30856011, 2.93684135, 3.12009388, -0.241151434, -0.00252402446, 2361.97971, 0.0, 0.0, -0.0661736784]); c = Cam(p, 5820, 3825)
R = json.load(open('rail13.json')); E = json.load(open('photo_rail_edges.json'))['L']
old = np.array(json.load(open('_dump_r13.json'))['CKPT_VisorRail_L']['v'])
sys.path.insert(0, '/home/claude/do328/ns'); from geo import axes
F_, R_, U_ = axes(*p[3:6])
def edge_profile(V):
    d = V-p[:3]; z = d@F_; xn = (d@R_)/z; yn = -(d@U_)/z; ok = (z > 0.05) & (xn*xn+yn*yn < 2.6)
    P = c.proj(V); P[~ok] = np.nan; return P
for nm, V in (('old', old), ('new', np.array(R['L']['verts']))):
    P = edge_profile(V); out = []
    for x in range(200, 1760, 100):
        m = np.abs(P[:, 0]-x) < 12
        m &= np.isfinite(P[:, 1])
        if not m.any(): out.append('%d:--' % x); continue
        ylow = P[m, 1].max(); yup = P[m, 1].min()
        lo = E.get(str(x), [None])[0] if str(x) in E else None
        if lo is None:
            k = min(E, key=lambda s: abs(int(s)-x)); lo = E[k][0]
        out.append('%d:%+.0f/%.0f' % (x, ylow-lo, ylow-yup))
    print(nm, 'lowest-rail-px minus photo-lower-edge / band px:', ' '.join(out))
