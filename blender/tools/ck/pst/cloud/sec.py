# section plots of the dump (r6) - plane y = STA (or x = BL / z = WL)
import numpy as np, json, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
Z = np.load('/home/claude/do328/pst/r6_dump.npz'); J = json.load(open('/home/claude/do328/pst/r6_dump.json'))
T = Z['tris'].astype(float); OID = Z['oid']; NAMES = J['objects']
def section(axis, val, side=1, sel=None):
    P = T.copy(); P[..., 0] *= side
    d = P[..., axis] - val; s = np.sign(d)
    k = ~((s > 0).all(1) | (s < 0).all(1)); k &= (P[..., 0] > 0).any(1)
    if sel is not None: k &= sel
    segs = {}
    for t, dd, o in zip(P[k], d[k], OID[k]):
        pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = dd[i], dd[(i + 1) % 3]
            if (da < 0) != (db < 0) and da != db: pts.append(a + (b - a) * (da / (da - db)))
        if len(pts) == 2: segs.setdefault(NAMES[o], []).append(pts)
    return segs
def plot(axis, val, out, side=1, lim=None, skip=(), title=''):
    segs = section(axis, val, side); ax2 = [i for i in range(3) if i != axis]
    fig, ax = plt.subplots(figsize=(11, 9)); cm = plt.get_cmap('tab20')
    for i, (n, ss) in enumerate(sorted(segs.items())):
        if any(n.startswith(s) for s in skip): continue
        ss = np.array(ss); c = cm(i % 20)
        for p in ss: ax.plot(p[:, ax2[0]], p[:, ax2[1]], '-', color=c, lw=1.2)
        m = ss.reshape(-1, 3).mean(0); ax.text(ss[0, 0, ax2[0]], ss[0, 0, ax2[1]], n.replace('CKPT_', ''), fontsize=6, color=c)
    ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    if lim: ax.set_xlim(lim[0]); ax.set_ylim(lim[1])
    ax.set_title(title or 'section %s=%.3f' % ('xyz'[axis], val)); fig.savefig(out, dpi=110, bbox_inches='tight'); plt.close(fig)
if __name__ == '__main__':
    axis = 'xyz'.index(sys.argv[1]); val = float(sys.argv[2]); out = sys.argv[3]
    lim = None
    if len(sys.argv) > 4: v = [float(x) for x in sys.argv[4].split(',')]; lim = ((v[0], v[1]), (v[2], v[3]))
    plot(axis, val, out, 1, lim, skip=('FUS_WinScrews', 'INT_EnvOccluder'))
