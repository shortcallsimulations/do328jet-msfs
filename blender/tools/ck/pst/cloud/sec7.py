import numpy as np, json, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import sec
DUMP = sys.argv[4] if len(sys.argv) > 4 else '/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c'
Z = np.load(DUMP + '.npz'); J = json.load(open(DUMP + '.json'))
sec.T = Z['tris'].astype(float); sec.OID = Z['oid']; sec.NAMES = J['objects']
O = sys.argv[1]; lim = json.loads(sys.argv[3]) if len(sys.argv) > 3 else [[0.70, 1.05], [2.60, 2.98]]
SKIP = ('CKPT_Seat', 'CKPT_EFB', 'INT_Env', 'FUS_', 'YK_', 'CKPT_Yoke', 'CKPT_MicCord', 'CKPT_HandMic')
fig, axs = plt.subplots(2, 2, figsize=(16, 15)); cm = plt.get_cmap('tab20')
allnames = sorted(set(J['objects'])); col = {n: cm(i % 20) for i, n in enumerate(allnames)}
for ax, y in zip(axs.ravel(), [float(v) for v in sys.argv[2].split(',')]):
    segs = sec.section(1, y, 1); seen = []
    for n, ss in sorted(segs.items()):
        if n.startswith(SKIP): continue
        ss = np.array(ss); inwin = ((ss[..., 0] > lim[0][0]) & (ss[..., 0] < lim[0][1]) & (ss[..., 2] > lim[1][0]) & (ss[..., 2] < lim[1][1])).any()
        if not inwin: continue
        lw = 2.4 if n.startswith('CKPT_WinSill') else 1.2
        for p in ss: ax.plot(p[:, 0], p[:, 2], '-', color=col[n], lw=lw)
        seen.append(n)
    for n in seen: ax.plot([], [], '-', color=col[n], label=n.replace('CKPT_', ''))
    ax.legend(fontsize=7, loc='lower left'); ax.set_aspect('equal'); ax.grid(True, lw=0.3); ax.set_xlim(lim[0]); ax.set_ylim(lim[1]); ax.set_title('y = %.3f' % y)
fig.savefig(O, dpi=80, bbox_inches='tight')
