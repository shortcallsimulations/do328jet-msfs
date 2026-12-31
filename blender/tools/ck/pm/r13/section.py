import json, numpy as np, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
J = json.load(open('_dump_r13.json'))
cols = {'CKPT_WFWindshield_L': 'tab:blue', 'CKPT_CentrePost': 'tab:orange', 'CKPT_Liner': 'tab:green', 'CKPT_WFWindshieldSeal_L': 'k', 'OH_Console': 'tab:purple',
        'CKPT_VisorRail_L': 'tab:red', 'CKPT_CeilPad_L': 'tab:olive', 'GLASS_Cockpit': 'c', 'CKPT_APost_L': 'tab:brown', 'CKPT_WFSideWinSeal_L': 'gray', 'CKPT_WFSideWin_L': 'pink', 'CKPT_StbyCompass': 'y'}
def cut(n, axis, val):
    v = J[n]; pos = {i: k for k, i in enumerate(v['idx'])}; V = np.array(v['v']); segs = []
    for f in v['f']:
        if not all(i in pos for i in f): continue
        P = V[[pos[i] for i in f]]; s = P[:, axis]-val; pts = []
        for a in range(len(P)):
            b = (a+1) % len(P)
            if (s[a] <= 0) != (s[b] <= 0): t = s[a]/(s[a]-s[b]); pts.append(P[a]+(P[b]-P[a])*t)
        if len(pts) >= 2: segs.append(pts[:2])
    return segs
axis = int(sys.argv[1]); vals = [float(x) for x in sys.argv[2].split(',')]; out = sys.argv[3]
lim = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
fig, axs = plt.subplots(1, len(vals), figsize=(8*len(vals), 8))
axs = np.atleast_1d(axs)
oth = [k for k in (0, 1, 2) if k != axis]
for a, val in zip(axs, vals):
    for n, c in cols.items():
        for s in cut(n, axis, val):
            s = np.array(s); a.plot(s[:, oth[0]], s[:, oth[1]], color=c, lw=1.2)
    a.set_aspect('equal'); a.grid(True, lw=0.3); a.set_title('%s = %.3f' % ('BL STA WL'.split()[axis], val))
    if lim: a.set_xlim(lim[0], lim[1]); a.set_ylim(lim[2], lim[3])
axs[0].legend(handles=[plt.Line2D([], [], color=c, label=n.replace('CKPT_', '')) for n, c in cols.items()], fontsize=8, loc='lower right')
plt.tight_layout(); plt.savefig(out, dpi=70)
