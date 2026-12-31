import json, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
S = json.load(open(sys.argv[3] if len(sys.argv) > 3 else '/mnt/user-data/uploads/do328jet/_stage/ext3/slices_doors_out.json'))
Z = json.loads(sys.argv[1]); out = sys.argv[2]
fig, axs = plt.subplots(1, len(Z), figsize=(9 * len(Z), 9))
if len(Z) == 1: axs = [axs]
cols = plt.cm.tab20.colors
for ax, (sn, (ia, ib, a0, a1, b0, b1)) in zip(axs, Z.items()):
    k = 0
    for on, segs in sorted(S[sn].items()):
        inw = [s for s in segs if (a0 <= s[ia] <= a1 or a0 <= s[3 + ia] <= a1) and (b0 <= s[ib] <= b1 or b0 <= s[3 + ib] <= b1)]
        if not inw: continue
        c = cols[k % 20]; k += 1
        for s in segs: ax.plot([s[ia], s[3 + ia]], [s[ib], s[3 + ib]], color=c, lw=1.5)
        ax.plot([], [], color=c, label=on + ' ' + ','.join(sorted({s[6] for s in inw})))
    ax.set_xlim(a0, a1); ax.set_ylim(b0, b1); ax.set_aspect('equal'); ax.set_title(sn); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.minorticks_on(); ax.grid(which='minor', alpha=0.1)
plt.tight_layout(); plt.savefig(out, dpi=70)
