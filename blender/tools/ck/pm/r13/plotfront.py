import json, numpy as np, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
J = json.load(open('_dump_r13.json'))
def faces(n):
    v = J[n]; pos = {i: k for k, i in enumerate(v['idx'])}; V = np.array(v['v'])
    return [V[[pos[i] for i in f]] for f in v['f'] if all(i in pos for i in f)], v['fm']
cols = {'CKPT_WFWindshield_L': 'tab:blue', 'CKPT_CentrePost': 'tab:orange', 'CKPT_Liner': 'tab:green', 'CKPT_WFWindshieldSeal_L': 'k', 'OH_Console': 'tab:purple', 'CKPT_VisorRail_L': 'tab:red', 'CKPT_CeilPad_L': 'tab:olive'}
fig, ax = plt.subplots(1, 2, figsize=(22, 10))
bl0, bl1, wl0, wl1 = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
for a, (proj, lab) in zip(ax, (((0, 2), 'front BL-WL'), ((1, 2), 'side STA-WL'))):
    for n, c in cols.items():
        F, fm = faces(n)
        P = [f[:, proj] for f in F if (bl0 <= f[:, 0].mean() <= bl1) and (wl0 <= f[:, 2].mean() <= wl1)]
        a.add_collection(PolyCollection(P, facecolors=c, edgecolors='none', alpha=0.25)); a.add_collection(PolyCollection(P, facecolors='none', edgecolors=c, linewidths=0.3))
    G, _ = faces('GLASS_Cockpit'); P = [f[:, proj] for f in G if (bl0 <= f[:, 0].mean() <= bl1) and (wl0 <= f[:, 2].mean() <= wl1)]
    a.add_collection(PolyCollection(P, facecolors='none', edgecolors='c', linewidths=0.2))
    a.autoscale(); a.set_aspect('equal'); a.set_title(lab); a.grid(True, lw=0.3)
    if proj == (0, 2): a.invert_xaxis()
ax[0].legend(handles=[plt.Line2D([], [], color=c, label=n) for n, c in cols.items()], loc='lower left', fontsize=8)
plt.tight_layout(); plt.savefig(sys.argv[5], dpi=70)
