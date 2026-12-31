import json, sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, '/home/claude/do328'); import cockpit_geom as g
M = json.load(open('da2_bl.json')); C = {k: np.array(v) for k, v in json.load(open('/home/claude/do328/tools/glazing_v10.json'))['SW_CORNERS'].items()}
def load(fn):
    d = json.load(open(fn)); return np.array(d['Y']), np.array(d['X']), np.array(d['Z'])
def skx(X, Z, ys, s, w):
    i = int(np.searchsorted(ys, s))-1; t = (s-ys[i])/(ys[i+1]-ys[i]); xx = X[i]*(1-t)+X[i+1]*t; zz = Z[i]*(1-t)+Z[i+1]*t
    best = None
    for k in range(len(xx)-1):
        if (zz[k]-w)*(zz[k+1]-w) <= 0 and zz[k] != zz[k+1]:
            v = xx[k]+(w-zz[k])/(zz[k+1]-zz[k])*(xx[k+1]-xx[k]); best = v if best is None or v > best else best
    return best
Y0, X0, Z0 = load('nose_ref_rings.json'); Y1, X1, Z1 = load(sys.argv[1])
GREY, BLUE, ORG = '#8a8d94', '#2f6fd6', '#d9730d'
plt.rcParams.update({'font.size': 10.5, 'axes.edgecolor': '#c8c8c8', 'axes.grid': True, 'grid.color': '#e6e6e6'})
fig = plt.figure(figsize=(17, 5.6)); gs = fig.add_gridspec(1, 4, width_ratios=[1.25, 1.25, 0.62, 0.62], wspace=0.32)
for j, (key, c0, c1, title) in enumerate((('bottom', 'FB', 'AB', 'Bottom edge (sill): distance out from the centreline'), ('top', 'FT', 'AT', 'Top edge: distance out from the centreline'))):
    ax = fig.add_subplot(gs[0, j]); A, B = C[c0], C[c1]; ss = np.linspace(A[1], B[1], 80); ww = A[2]+(ss-A[1])*(B[2]-A[2])/(B[1]-A[1])
    ax.plot(ss, [g.skin_x(s, w)*1000 for s, w in zip(ss, ww)], color=GREY, lw=2.2, label='model today')
    ax.plot(ss, [skx(X1, Z1, Y1, s, w)*1000 for s, w in zip(ss, ww)], color=BLUE, lw=2.2, ls='-' if key == 'bottom' else '--', label='proposed' if key == 'bottom' else 'proposed (within 5 mm of today)')
    ax.plot([r['sta'] for r in M[key]], [r['bl']*1000 for r in M[key]], 'o', color=ORG, ms=5, label='measured on the DenverAir photo' + (' (less certain)' if key == 'top' else ''))
    ax.plot([A[1], B[1]], [A[0]*1000, B[0]*1000], ':', color='#555', lw=1, label='straight line corner to corner')
    ax.set_title(title, loc='left', fontsize=12); ax.set_xlabel('STA (m)'); ax.set_ylabel('BL (mm)'); ax.legend(loc='lower right', frameon=False, fontsize=9.5)
for j, s in enumerate((3.85, 4.10)):
    ax = fig.add_subplot(gs[0, 2+j])
    wb = C['FB'][2]+(s-C['FB'][1])*(C['AB'][2]-C['FB'][2])/(C['AB'][1]-C['FB'][1]); wt = C['FT'][2]+(s-C['FT'][1])*(C['AT'][2]-C['FT'][2])/(C['AT'][1]-C['FT'][1])
    for (Y, X, Z, col, lab) in ((Y0, X0, Z0, GREY, 'model today'), (Y1, X1, Z1, BLUE, 'proposed')):
        i = int(np.argmin(abs(Y-s))); x, z = X[i], Z[i]; m = (z > 2.35) & (z < 3.45); ax.plot(x[m]*1000, z[m]*1000, color=col, lw=2.2, label=lab)
    xb = skx(X0, Z0, Y0, s, wb); xt = skx(X0, Z0, Y0, s, wt); ax.plot([xb*1000, xt*1000], [wb*1000, wt*1000], ':', color='#555', lw=1)
    for w, t in ((wb, 'sill'), (wt, 'window top')): ax.axhline(w*1000, color='#bbb', lw=0.8, ls='--'); ax.text(ax.get_xlim()[0] if False else 640, w*1000+12, t, fontsize=8.5, color='#666')
    ax.set_xlim(620, 1220); ax.set_ylim(2380, 3460); ax.set_aspect('equal'); ax.set_title('Section at STA %.2f' % s, loc='left', fontsize=12); ax.set_xlabel('BL (mm)')
    if j == 0: ax.set_ylabel('WL (mm)'); ax.legend(loc='lower left', frameon=False, fontsize=9.5)
fig.savefig(sys.argv[2], dpi=110, bbox_inches='tight'); print('ok')
