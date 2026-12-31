# r8c explainer: side section (looking aft) through the forward arm plane - stairs side plate + lugs, arm, the two pins, three poses.
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from geo8 import lmesh, xf, slice_y, mesh
from mot8 import OPEN
from mot8c import ARM, M8c, A0, JO, J_at
from arm8c import arm_poly, lug_poly
from arm5 import poly_xf
V, T, _ = lmesh('DOOR_MainStairs_L')
A = coo_matrix((np.ones(len(T) * 3), (np.r_[T[:, 0], T[:, 1], T[:, 2]], np.r_[T[:, 1], T[:, 2], T[:, 0]])), shape=(len(V), len(V)))
k, lab = connected_components(A, directed=False); W = xf(OPEN, V)
drop = {i for i in range(k) if (lab == i).any() and W[lab == i][:, 2].max() < 1.83 and W[lab == i][:, 2].min() > 1.55 and W[lab == i][:, 0].max() < 1.15 and W[lab == i][:, 0].min() > 0.70}
Tk = T[[lab[t[0]] not in drop for t in T]]
fig, ax = plt.subplots(figsize=(9.5, 12))
FV, FT, _ = mesh('CAB_Floor'); 
for nm, col in (('CAB_Floor', '#2b3a7a'), ('CAB_MainDoorSill', '#777777'), ('FUS_DoorSillMain_L', '#777777')):
    try:
        Vv, Tt, _ = mesh(nm)
        for s in slice_y(Vv, Tt, 5.30):
            if s[:, 0].min() > 0.2 and s[:, 0].max() < 1.3 and s[:, 1].max() < 1.80: ax.plot(s[:, 0], s[:, 1], '-', color=col, lw=1.2)
    except KeyError: pass
cols = {100: '#1f77b4', 50: '#9467bd', 0: '#d62728'}
lab_ = {100: 'open (photo)', 50: 'half way', 0: 'folded (pano)'}
for f in (100, 50, 0):
    c = cols[f]
    Ws = xf(M8c(f), V)
    for s in slice_y(Ws, Tk, 5.253): ax.plot(s[:, 0], s[:, 1], '-', color=c, lw=0.7, alpha=0.55)
    ap = poly_xf(ARM(f), arm_poly()); x, z = ap.exterior.xy; ax.fill(x, z, color=c, alpha=0.30, lw=0); ax.plot(x, z, color=c, lw=1.6, label='hinge arm, ' + lab_[f])
    lp = poly_xf(M8c(f) @ np.linalg.inv(OPEN), lug_poly()); x, z = lp.exterior.xy; ax.plot(x, z, '--', color=c, lw=1.0)
    j = J_at(f); ax.plot(*j, 'o', color=c, ms=7, mec='k')
ts = np.linspace(0, 100, 60); P = np.array([J_at(t) for t in ts]); ax.plot(P[:, 0], P[:, 1], ':', color='k', lw=1.0, label='path of pin J (stairs on the arm end)')
ax.plot(*A0, 'ks', ms=8, label='floor pin A0 (r7 pin, short slot)')
ax.annotate('A0 floor pin', A0, (A0[0] - 0.20, A0[1] - 0.10), arrowprops=dict(arrowstyle='->'), fontsize=10)
ax.annotate('J (open)', JO, (JO[0] + 0.05, JO[1] + 0.12), arrowprops=dict(arrowstyle='->'), fontsize=10)
ax.text(0.30, 1.712, 'cabin floor', color='#2b3a7a', fontsize=9, va='bottom')
ax.set_xlim(0.05, 1.75); ax.set_ylim(1.05, 3.45); ax.set_aspect('equal'); ax.grid(alpha=0.25)
ax.set_xlabel('BL (m, + = outboard / door side)'); ax.set_ylabel('WL (m)')
ax.set_title('r8c two-pivot hinge (section through the forward arm, looking aft)\nthin = stairs side plate, filled = hinge arm, dashed = stair lugs', fontsize=11)
ax.legend(loc='lower left', fontsize=9)
plt.tight_layout(); plt.savefig('/tmp/claude-0/diag8c.png', dpi=110)
print('ok')
