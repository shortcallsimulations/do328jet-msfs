import numpy as np, json, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import sec
R = sys.argv[2]
Z = np.load('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.npz'); J = json.load(open('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.json'))
fd = np.load(R + '/foot_L.npz'); sd = np.load(R + '/sweep_L.npz')
def tris(V, F):
    out = []
    for f in F:
        f = list(dict.fromkeys(int(i) for i in f if int(i) >= 0))
        for j in range(1, len(f) - 1): out.append([V[f[0]], V[f[j]], V[f[j + 1]]])
    return np.array(out)
FT = tris(fd['V'], fd['F']); ST = tris(sd['V'], sd['F'])
names = list(J['objects']); T = Z['tris'].astype(float); OID = Z['oid']
keepn = ['GLASS_Cockpit', 'CKPT_APost_L', 'CKPT_Liner']
k = np.isin(OID, [names.index(n) for n in keepn]); T = T[k]; OID = OID[k]
names += ['FOOT', 'SWEEP']; T = np.concatenate([T, FT, ST]); OID = np.concatenate([OID, np.full(len(FT), len(names) - 2), np.full(len(ST), len(names) - 1)])
sec.T = T; sec.OID = OID; sec.NAMES = names
cols = {'GLASS_Cockpit': 'g', 'CKPT_APost_L': 'k', 'CKPT_Liner': '0.6', 'FOOT': 'y', 'SWEEP': 'b'}
ys = [float(v) for v in sys.argv[3].split(',')]
fig, axs = plt.subplots(2, 3, figsize=(20, 13))
for ax, y in zip(axs.ravel(), ys):
    segs = sec.section(1, y, 1)
    for n, ss in segs.items():
        for p in ss: p = np.array(p); ax.plot(p[:, 0], p[:, 2], '-', color=cols[n], lw=2 if n in ('FOOT', 'SWEEP') else 1)
    ax.set_xlim(0.74, 1.0); ax.set_ylim(2.72, 2.98); ax.set_aspect('equal'); ax.grid(True, lw=0.3); ax.set_title('y=%.3f yellow foot, blue sweep, black APost, green glass, grey liner' % y, fontsize=9)
fig.savefig(sys.argv[1], dpi=70, bbox_inches='tight')
