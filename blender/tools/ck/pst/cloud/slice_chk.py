import numpy as np, sys, json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ys_chk = [float(v) for v in sys.argv[1].split(',')]; out = sys.argv[2]
sys.argv = [sys.argv[0], '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/r7c/r7d_tmp']
src = open('/home/claude/do328/pst/pst_sdf3.py').read().split('# ------------------------------------------------ 1. coarse field')[0]
g = {'__name__': 'chk'}; exec(compile(src, 'h', 'exec'), g)
H = g['PRM']['HF']; xs = np.arange(0.70, 0.985, H); zs = np.arange(2.70, 2.985, H)
fig, axs = plt.subplots(1, len(ys_chk), figsize=(7 * len(ys_chk), 8))
for ax, y in zip(np.atleast_1d(axs), ys_chk):
    g['H'] = H
    SD, SRC, XGg = g['field'](xs, np.array([y]), zs)
    S = SD[:, 0, :].T; Sr = SRC[:, 0, :].T
    ax.set_xlim(0.80, 0.98); ax.set_ylim(2.74, 2.96); ax.imshow(np.where(S < 0, Sr + 1, 0), origin='lower', extent=(xs[0], xs[-1], zs[0], zs[-1]), cmap='Set1', vmin=0, vmax=8, alpha=0.6)
    ax.contour(xs, zs, S, [0], colors='k')
    P, inf = g['sill_profile'](y); P = np.vstack([P, P[:1]]); ax.plot(P[:, 0], P[:, 1], 'b-', lw=1)
    xg = XGg[0]; ax.plot(xg, zs, 'g-')
    ax.set_title('y=%.3f  colours: 1 sill 2 column 3 clip' % y); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
fig.savefig(out, dpi=70, bbox_inches='tight')
