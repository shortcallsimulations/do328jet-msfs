import json, sys, numpy as np, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S = json.load(open('/mnt/user-data/uploads/do328jet/blender/tools/ck/cr/_cr_surveyL_ns4b.json'))
MC = {'M_GS_Top': '#000000', 'M_GS_Under': '#555555', 'M_CkGlare': '#2b3a8f', 'M_CkLiner': '#9fb3c8', 'M_CkPanel': '#5560c0', 'M_Glass': '#33bbcc',
      'M_Blockout': '#999999', 'M_CkReveal': '#c08040', 'M_SealRubber': '#803030', 'M_DU_Face': '#202060', 'M_DU_Mask': '#202020'}
SKIP = ('CKPT_Yoke', 'CKPT_YK', 'CKPT_Column', 'CKPT_EFB', 'CKPT_MicCord', 'CKPT_HandMic', 'CKPT_MicHolder', 'FUS_Barrel', 'FUS_Body', 'CKPT_PanelPlacards', 'CKPT_Tiller', 'GS_Chrono', 'CKPT_Doc', 'CKPT_SlipInd', 'CKPT_ConsKnob', 'INT_Env', 'CKPT_StowDoor', 'CKPT_DU_MFD')
def cut(T, ax, v):
    d = T[:, :, ax]-v; o = [i for i in range(3) if i != ax]; segs = []
    s = np.sign(d); m = ~((s[:, 0] == s[:, 1]) & (s[:, 1] == s[:, 2]))
    for tr, dd in zip(T[m], d[m]):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (dd[a] <= 0) != (dd[b] <= 0):
                t = dd[a]/(dd[a]-dd[b]); p = tr[a]+t*(tr[b]-tr[a]); pts.append((p[o[0]], p[o[1]]))
        if len(pts) == 2: segs.append(pts)
    return segs
def plot(ax, x0, xl=(2.95, 3.75), yl=(2.62, 3.12), names=None, legend=False):
    used = set()
    for n, v in S.items():
        if n.startswith(SKIP) or v['hide_render']: continue
        if names and n not in names: continue
        T = np.array(v['tris']); mi = np.array(v['mi'])
        for k in set(mi.tolist()):
            mat = v['mats'][k] if k < len(v['mats']) else ''
            col = MC.get(mat, '#e07000' if n.startswith('CKPT_GS') else '#aaaaaa' if n.startswith('FUS') else '#88aa44')
            lw = 2.2 if n.startswith('FUS_Fuselage') else 1.1
            for (a, b) in cut(T[mi == k], 0, x0):
                ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, solid_capstyle='round')
            used.add((n, mat, col))
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect('equal'); ax.grid(alpha=0.25); ax.set_title('BL %.3f (LH)' % x0, fontsize=9)
    return used
if __name__ == '__main__':
    xs = [float(v) for v in sys.argv[1].split(',')]
    fig, axs = plt.subplots(len(xs), 1, figsize=(9, 4.0*len(xs)), dpi=110)
    allu = set()
    for ax, x0 in zip(np.atleast_1d(axs), xs): allu |= plot(ax, x0)
    fig.tight_layout(); fig.savefig(sys.argv[2])
    for u in sorted(allu): print(u)
