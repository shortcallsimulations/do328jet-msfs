# r14 (audit item 4, the author: "Tilt about middle"): tilt the windshield head's visible glass-top edge about the middle of the window.
#   outboard corner ~2 cm lower (0 at foot-BL 0.47, +0.15 m per m outboard, clamped at the corner), BL 0.26-0.40 ~1 cm higher (fading out
#   toward the post by BL 0.20 and toward the middle by 0.47).  In-plane motion on the LH windshield plane (mirrored for RH):
#   along -UP at mid-span, blending to the A-post side-edge direction near the corner so the side edge stays on its line.
import json, numpy as np, sys
D = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'dumpb.json'))
cen = np.array([0.3751, 3.394, 3.1353]); N = np.array([-0.5088, 0.5853, -0.6313]); N /= np.linalg.norm(N)
UP = np.array([0, 0.733, 0.680]); UP -= N*(UP@N); UP /= np.linalg.norm(UP); SD = np.cross(N, UP); SD /= np.linalg.norm(SD)
def ss(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def foot(P):
    d = (P-cen)@N; F = P - d[:, None]*N; return (F-cen)@SD, (F-cen)@UP, d, F[:, 0]
# rim curve (WFWindshield_L lip, d > 0.02): min h per s bin, smoothed
co = np.array(D['CKPT_WFWindshield_L']['co']); s, h, d, bf = foot(co)
sb = np.arange(-0.34, 0.24, 0.01); rs, rh = [], []
for b in sb:
    m = (s >= b) & (s < b+0.01) & (d > 0.02)
    if m.sum() > 2: i = np.argmin(np.where(m, h, 9)); rs.append(s[i]); rh.append(h[i])
rs = np.array(rs); rh = np.array(rh)
k = np.ones(3)/3; rh_s = np.convolve(np.r_[rh[0], rh, rh[-1]], k, 'valid')
LINE = np.polyfit(rs[rs > 0.0], rh[rs > 0.0], 1)          # outboard rim line (for the corner extension)
SMAX = rs.max()
def h_rim(s):
    out = np.interp(s, rs, rh_s); m = s > SMAX - 0.02
    out[m] = np.polyval(LINE, s[m]); return out
SIDE = np.array([-0.4527, 0.4022])                          # side edge: s = -0.4527 h + 0.4022
DS = np.array([0.4127, -0.9109])                             # down the side edge in (s, h)
# rail / ceiling pad lowest t per s (field must die out below them)
rail = []
for n in ('CKPT_VisorRail_L', 'CKPT_CeilPad_L'):
    c = np.array(D[n]['co']); c = c[c[:, 0] > 0]; s2, h2, d2, b2 = foot(c); rail.append(np.c_[s2, h2 - h_rim(s2)])
rail = np.vstack(rail)
def t_rail(s):
    out = np.full(len(s), 0.08)
    for i, si in enumerate(s):
        m = np.abs(rail[:, 0]-si) < 0.02
        if m.any(): out[i] = rail[m, 1].min()
    return out
def delta(bfc):
    w = 0.01; low = 0.15*w*np.log1p(np.exp((bfc-0.47)/w))
    up = -0.010*(1-ss(0.40, 0.47, bfc))*ss(0.20, 0.26, bfc)
    return low + up
BF_C = 0.606
def field(P, name):
    s, h, d, bf = foot(P); t = h - h_rim(s)
    tau1 = np.clip(t_rail(s) - 0.008, 0.025, 0.065)
    phi = np.where(t >= 0, 1 - ss(0.008, tau1, t), 1 - ss(0.004, 0.10, -t))
    e = (s - (SIDE[0]*h + SIDE[1]))*0.91
    lam = 1 - ss(0.012, 0.045, e)
    dfac = (d >= -0.002) * (1 - ss(0.060, 0.075, d))
    if name == 'CKPT_CentrePost': dfac = dfac * (d > 0.0)
    bfc = np.minimum(bf, BF_C); Dl = delta(bfc)
    beta = ss(0.53, 0.58, bf)
    Dv_s = beta*DS[0]; Dv_h = (1-beta)*(-1.0) + beta*DS[1]; nrm = np.hypot(Dv_s, Dv_h); Dv_s /= nrm; Dv_h /= nrm
    rate = -Dv_h + LINE[0]*Dv_s                               # change of t per unit move along D (rim-relative)
    mag = Dl*phi*lam*dfac/rate
    disp = (mag*Dv_s)[:, None]*SD + (mag*Dv_h)[:, None]*UP
    return disp, dict(t=t, phi=phi, lam=lam, bf=bf, d=d)
OBJ = ['CKPT_WFWindshield_L', 'CKPT_WFWindshield_R', 'CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R', 'CKPT_APost_L', 'CKPT_APost_R', 'CKPT_Liner', 'CKPT_CentrePost']
OUT = {'verts': {}, 'rails': {}, 'rail_md5': {}}; REP = {}
for n in OBJ:
    e = D[n]; idx = np.array(e['idx']); P = np.array(e['co'])
    if not len(P): continue
    sgn = np.where(P[:, 0] >= 0, 1.0, -1.0); PL = P*np.c_[sgn, np.ones(len(P)), np.ones(len(P))]
    disp, info = field(PL, n)
    disp[:, 0] *= sgn
    mv = np.linalg.norm(disp, axis=1) > 2e-5
    if n == 'CKPT_Liner' or n == 'CKPT_CentrePost': mv &= np.abs(P[:, 0]) > 0.10
    if not mv.any(): continue
    newco = P[mv] + disp[mv]
    OUT['verts'][n] = {'nv': e['nv'], 'md5': e['md5'], 'idx': idx[mv].tolist(), 'co': newco.round(7).tolist(), 'tag': 'r14_item4_tilt'}
    REP[n] = (int(mv.sum()), round(float(np.linalg.norm(disp[mv], axis=1).max())*1000, 1))
json.dump(OUT, open('r14_data.json', 'w'))
print(REP)
for b in (0.20, 0.26, 0.30, 0.36, 0.40, 0.44, 0.47, 0.50, 0.55, 0.60, 0.62): print('  delta(%.2f) = %+.1f mm' % (b, delta(np.array([min(b, BF_C)]))[0]*1000))
