import sys, json, time, os, numpy as np
sys.path.insert(0, '/home/claude/do328/tools'); sys.path.insert(0, '/home/claude/do328')
import nose_fair as NF, cockpit_geom as g
M = json.load(open('da2_bl.json'))
C = {k: np.array(v) for k, v in json.load(open('/home/claude/do328/tools/glazing_v10.json'))['SW_CORNERS'].items()}
def smooth_edge(rows, c0, c1, deg=2):
    s = np.array([r['sta'] for r in rows]); x = np.array([r['bl'] for r in rows])
    S = np.r_[c0[1], s, c1[1]]; X = np.r_[c0[0], x, c1[0]]; W = np.r_[50, np.ones(len(s)), 50]
    q = np.polyfit(S, X, deg, w=W); return q
qb = smooth_edge(M['bottom'], C['FB'], C['AB']); qt = smooth_edge(M['top'], C['FT'], C['AT'])
import os
if os.environ.get('TOPKEEP'):
    ss = np.linspace(C['FT'][1], C['AT'][1], 30); xx = [g.skin_x(s_, C['FT'][2]+(s_-C['FT'][1])*(C['AT'][2]-C['FT'][2])/(C['AT'][1]-C['FT'][1])) for s_ in ss]
    qt = np.polyfit(ss, xx, 3)
def edge_pts(c0, c1, q, n=14):
    out = []
    for t in np.linspace(0.06, 0.94, n):
        s, w = c0[1]+(c1[1]-c0[1])*t, c0[2]+(c1[2]-c0[2])*t; out.append((float(np.polyval(q, s)), float(s), float(w)))
    return out
BOT = edge_pts(C['FB'], C['AB'], qb); TOP = edge_pts(C['FT'], C['AT'], qt)
W_E = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0; W_R = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
pts = [(x, s, w, W_E) for x, s, w in BOT+TOP]
# aft edge: keep today's BL (photo agrees)
for t in np.linspace(0.1, 0.9, 7):
    s, w = C['AT'][1]+(C['AB'][1]-C['AT'][1])*t, C['AT'][2]+(C['AB'][2]-C['AT'][2])*t; pts.append((g.skin_x(s, w), s, w, W_E))
# panel: straight (ruled) between the bottom and top edges at the same STA
rule = []
for s in np.arange(3.80, 4.27, 0.04):
    wb = C['FB'][2]+(s-C['FB'][1])*(C['AB'][2]-C['FB'][2])/(C['AB'][1]-C['FB'][1]); wt = C['FT'][2]+(s-C['FT'][1])*(C['AT'][2]-C['FT'][2])/(C['AT'][1]-C['FT'][1])
    xb = np.polyval(qb, s); xt = np.polyval(qt, s)
    for f in (0.2, 0.35, 0.5, 0.65, 0.8):
        SAG = float(os.environ.get('SAG', '0'))
        # outward normal of the chord in the (BL, WL) section plane
        dx_, dz_ = xt-xb, wt-wb; L_ = (dx_**2+dz_**2)**0.5; nx_, nz_ = dz_/L_, -dx_/L_
        if nx_ < 0: nx_, nz_ = -nx_, -nz_
        sg = 4*f*(1-f)*SAG
        rule.append((float(xb+(xt-xb)*f+nx_*sg), float(s), float(wb+(wt-wb)*f+nz_*sg), W_R))
pts += rule if W_R > 0 else []
kw = {"Y0": 1.8, "PHI_MAX": 179, "lam_c": 60.0, "lam_b": 3.0, "crease": False, "lam_low": 8.0, "convex_iters": 30, "kmin": float(os.environ.get("KMIN", "-100")), "w_cvx": float(os.environ.get("WCVX", "3")), "long_cvx": True, "w_lcv": 30.0, "band": 2, "soft_d": 0.02, "DY": 0.0125, "lcv_phi0": 10}
ref = np.load('/tmp/claude-0/nd/fair_ref.npz')
PIN = float(os.environ.get('PIN', '0'))
pin = None
if PIN > 0:
    ysr, THr, ZCr, rr = ref['ys'], ref['TH'], ref['ZC'], ref['r']
    Zr = ZCr[:, None]+rr*np.cos(THr)[None, :]; Yr = np.repeat(ysr[:, None], len(THr), 1)
    def ramp(v, a, b, d): return np.clip(np.minimum(v-a, b-v)/d, 0, 1)          # 1 inside [a,b], 0 outside, ramp width d
    inside = ramp(Yr, 3.40, 4.48, 0.08)*ramp(Zr, float(os.environ.get('ZLO', '2.42')), float(os.environ.get('ZTOP', '3.28')), float(os.environ.get('ZR', '0.06')))
    pin = (rr, PIN*(1-inside))
t0 = time.time(); S = NF.build(verbose=False, extra_pts=pts, pin=pin, **kw); X, Z = NF.ring_xyz(S); X[:, 0] = 0; X[:, -1] = 0
ref = np.load('/tmp/claude-0/nd/fair_ref.npz'); ys = S['ys']
dr = S['r']-ref['r']
print('solve %.0f s, W_E %.0f W_R %.0f; |dr| max %.1f mm' % (time.time()-t0, W_E, W_R, np.abs(dr).max()*1000))
# where: report change map coarse
TH = S['TH']
for y in (2.6, 3.0, 3.3, 3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4, 4.6, 4.9, 5.3):
    i = int(np.argmin(abs(ys-y))); row = dr[i]
    ks = [k for k in range(0, 45, 3)]
    print('STA %.2f ' % ys[i] + ' '.join('%+4.0f' % (row[k]*1000) for k in ks) + '   (deg %s)' % ','.join('%.0f' % np.degrees(TH[k]) for k in ks[::5]))
json.dump(dict(Y=[float(v) for v in ys], TH=[float(v) for v in TH], X=X.round(5).tolist(), Z=Z.round(5).tolist(), pts=pts, qb=qb.tolist(), qt=qt.tolist(),
               note="v0.66 candidate nose surface: v10 params + side-window edges from the DenverAir photo (W_E %.0f) + ruled panel (W_R %.0f)" % (W_E, W_R)),
          open(os.environ.get('OUTJ', 'nose_surface_v066_cand.json'), 'w'), separators=(',', ':'))
# new edge BL and sag at STA 3.95 / 4.10 vs old
def skx(X, Z, ys, s, w):
    i = int(np.searchsorted(ys, s))-1; t = (s-ys[i])/(ys[i+1]-ys[i]); xx = X[i]*(1-t)+X[i+1]*t; zz = Z[i]*(1-t)+Z[i+1]*t
    best = None
    for k in range(len(xx)-1):
        if (zz[k]-w)*(zz[k+1]-w) <= 0 and zz[k] != zz[k+1]:
            v = xx[k]+(w-zz[k])/(zz[k+1]-zz[k])*(xx[k+1]-xx[k]); best = v if best is None or v > best else best
    return best
for s in (3.70, 3.85, 3.95, 4.10, 4.25):
    wb = C['FB'][2]+(s-C['FB'][1])*(C['AB'][2]-C['FB'][2])/(C['AB'][1]-C['FB'][1]); wt = C['FT'][2]+(s-C['FT'][1])*(C['AT'][2]-C['FT'][2])/(C['AT'][1]-C['FT'][1]) if s >= C['FT'][1] else None
    xb_o = g.skin_x(s, wb); xb_n = skx(X, Z, ys, s, wb); line = 'STA %.2f bottom BL %.3f -> %.3f (photo %.3f)' % (s, xb_o, xb_n, np.polyval(qb, s))
    if wt:
        xt_o = g.skin_x(s, wt); xt_n = skx(X, Z, ys, s, wt)
        Wv = np.linspace(wb, wt, 21)
        for lab, f in (('old', lambda w: g.skin_x(s, w)), ('new', lambda w: skx(X, Z, ys, s, w))):
            xs = np.array([f(w) for w in Wv]); ch = xs[0]+(xs[-1]-xs[0])*(Wv-wb)/(wt-wb); line += ' | %s sag %4.1f mm' % (lab, (xs-ch).max()*1000)
        line += ' | top BL %.3f -> %.3f (photo %.3f)' % (xt_o, xt_n, np.polyval(qt, s))
    print(line)
# hatch region and A-post / windshield region change
for (s, w, nm) in ((3.665, 2.63, 'doc hatch'), (3.408, 2.50, 'AOA'), (3.36, 2.24, 'stby pitot'), (3.15, 1.87, 'main pitot'), (3.50, 2.95, 'A-post foot'), (4.6, 2.9, 'aft of window'), (4.0, 3.45, 'roof above window')):
    print('%-18s dBL %+5.1f mm' % (nm, (skx(X, Z, ys, s, w)-g.skin_x(s, w))*1000))
