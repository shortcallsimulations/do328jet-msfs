import json, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
S = json.load(open('/mnt/user-data/uploads/do328jet/_stage/ext3/slices_doors_out.json'))
SL = json.load(open('slices_doors.json'))
names = list(S.keys())
fig, axs = plt.subplots(4, 3, figsize=(24, 30)); axs = axs.ravel()
cols = plt.cm.tab20.colors
for ax, sn in zip(axs, names):
    no = SL[sn]['no']
    # horizontal slice: x=STA(y) horizontal, BL(x) vertical ; vertical y-plane slice: BL horizontal, WL vertical
    if no[2] == 1: ia, ib, la, lb = 1, 0, 'STA', 'BL'
    else: ia, ib, la, lb = 0, 2, 'BL', 'WL'
    for k, (on, segs) in enumerate(sorted(S[sn].items())):
        c = cols[k % 20]
        for s in segs:
            p = s[:3]; q = s[3:6]
            ax.plot([p[ia], q[ia]], [p[ib], q[ib]], color=c, lw=1.2)
        ax.plot([], [], color=c, label=on)
    lo, hi = SL[sn]['lo'], SL[sn]['hi']
    ax.set_xlim(lo[ia], hi[ia]); ax.set_ylim(lo[ib], hi[ib]); ax.set_aspect('equal'); ax.set_title(sn); ax.set_xlabel(la); ax.set_ylabel(lb)
    ax.grid(alpha=0.3); ax.legend(fontsize=7, loc='best')
plt.tight_layout(); plt.savefig('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/slices.png', dpi=60)
