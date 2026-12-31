import json, numpy as np
J = json.load(open('_dump_r13.json'))
C = np.array([-0.0271762433, 4.30856011, 2.93684135])
def V(n): return np.array(J[n]['v'])
S = V('CKPT_WFSideWinSeal_L'); P = V('CKPT_APost_L')
# seal forward-inner edge: per WL band, the point with min STA among seal verts
bands = np.arange(2.88, 3.27, 0.02); E = []
for w in bands:
    m = np.abs(S[:, 2]-w) < 0.01
    if m.sum() < 3: continue
    Q = S[m]; E.append(Q[np.argmin(Q[:, 1])])
E = np.array(E); print('seal fwd edge pts', len(E)); print(E[::3].round(4))
# plane through C and seal edge line (least squares): normal n = argmin |(E-C)·n|
A = E-C; U, s, Vt = np.linalg.svd(A); n = Vt[-1]
# orient: window side (aft/outboard) positive -> a point clearly aft-outboard e.g. (0.9,3.9,3.0)
if (np.array([0.9, 3.9, 3.0])-C)@n < 0: n = -n
print('plane normal', n.round(4), 'resid mm', (np.abs(A@n).max()*1000).round(2))
d = (P-C)@n
# restrict: post region near the window (BL>0.6), below WL 3.30
for thr in (0, 0.002, 0.005, 0.01, 0.02, 0.03):
    print('post verts on window side >', thr, (d > thr).sum())
m = d > 0
print('violators BL range', P[m, 0].min().round(3), P[m, 0].max().round(3), 'STA', P[m, 1].min().round(3), P[m, 1].max().round(3), 'WL', P[m, 2].min().round(3), P[m, 2].max().round(3))
for w0 in np.arange(2.88, 3.30, 0.04):
    mm = m & (P[:, 2] >= w0) & (P[:, 2] < w0+0.04)
    if mm.any(): print('WL %.2f n %4d dmax %.1f mm' % (w0, mm.sum(), d[mm].max()*1000))
np.save('apost_plane.npy', np.r_[C, n])
