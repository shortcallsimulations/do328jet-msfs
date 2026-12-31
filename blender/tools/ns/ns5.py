# NS5 (2026-10-21) - final fill used for nose_surface_ns5.json:  XMIN=0.05 LAM=10 python3 ns5.py 35 3 25 0.55 ns5   (was ns5e.py in the cloud)
# NS5c (2026-10-21): trough fill as a small QP per buttock line (height field z(BL, STA) of the upper nose, NS4b), RAISE ONLY:
#   minimise sum (d'')^2 + eps sum d^2   s.t.  d >= 0,  d = d' = 0 at the window start (C1 into the untouched nose ahead),
#   d = 0 in the land band (KEEP round the windshield land / side-window band: retainers, screws),  and the new profile z0 + d CONCAVE
#   (slope never increases) from the window start to NK nodes before the band - the frame knuckle lives in those last NK nodes + band.
#   Lines are independent -> the change field is then smoothed across BL (SX) and mapped back onto the NS4b ring nodes.
# usage: python3 ns5c.py [KEEP_MM] [NK] [SX_MM] [WIN_M] [TAG]
import sys, json, math, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from scipy.optimize import minimize
D0 = '/home/claude/do328/ns/'
a = sys.argv[1:]
KEEP = float(a[0])/1000 if len(a) > 0 else 0.035
NKN = int(a[1]) if len(a) > 1 else 3
SXm = float(a[2])/1000 if len(a) > 2 else 0.025
WINm = float(a[3]) if len(a) > 3 else 0.55
TAG = a[4] if len(a) > 4 else 'ns5c'
EPS = 1e-4
Y0Z, Y1Z, THMAX, XMAX = 2.10, 3.66, math.radians(78), 0.95
F = json.load(open(D0+'_ns4b_field.json')); Y = np.array(F['Y']); TH = np.array(F['TH']); ZC = np.array(F['ZC'])
S = json.load(open(D0+'nose_surface_ns4b.json')); X4 = np.array(S['X']); Z4 = np.array(S['Z'])
R4 = np.hypot(X4, Z4-ZC[:, None]); NI, NK = R4.shape
GL = json.load(open('/home/claude/do328/tools/glazing_v10.json')); KX, KZ = GL['WS_KX'], GL['WS_KZ']
FLAT = [tuple(p) for p in GL['FLAT_BLWL']]; SWC = {k: np.array(v) for k, v in GL['SW_CORNERS'].items()}
def ws_dist(x, y, z): return y-(2.770+KX*(x-0.06)+KZ*(z-2.836))
def inside(poly, p):
    n = len(poly); c = False
    for i in range(n):
        a_ = poly[i]; b_ = poly[(i+1) % n]
        if (a_[1] > p[1]) != (b_[1] > p[1]):
            if p[0] < a_[0]+(p[1]-a_[1])*(b_[0]-a_[0])/(b_[1]-a_[1]): c = not c
    return c
PROT = np.zeros((NI, NK), bool)
for i in range(NI):
    for k in range(1, NK):
        x, z = X4[i, k], Z4[i, k]
        if abs(ws_dist(x, Y[i], z)) < 0.004 and inside(FLAT, (x, z)): PROT[i, k] = True
    y = Y[i]
    if SWC['FB'][1]-0.06 <= y <= SWC['AB'][1]+0.06:
        t = np.clip((y-SWC['FB'][1])/(SWC['AB'][1]-SWC['FB'][1]), 0, 1); zb = SWC['FB'][2]+t*(SWC['AB'][2]-SWC['FB'][2])-0.035
        PROT[i, 1:] |= (Z4[i, 1:] >= zb) & (X4[i, 1:] > 0.3)
# densify protected points along the rings (nodes are ~3 cm apart in polar at r ~ 0.8 m) so the band distance is not over-estimated
P4 = np.stack([X4, np.repeat(Y[:, None], NK, 1), Z4], -1)
pp = []
for i in range(NI):
    ks = np.where(PROT[i])[0]
    for k in ks:
        pp.append(P4[i, k])
        for kk in (k-1, k+1):
            if 0 <= kk < NK and PROT[i, kk]:
                for t in (0.25, 0.5, 0.75): pp.append(P4[i, k]*(1-t)+P4[i, kk]*t)
tree = cKDTree(np.array(pp))
XS = np.round(np.arange(0.0, XMAX+1e-9, 0.005), 4); NX = len(XS)
H = np.full((NI, NX), np.nan); THH = np.full((NI, NX), np.nan)
for i in range(NI):
    k = int(np.argmax(X4[i])); xu = X4[i, :k+1]; zu = Z4[i, :k+1]; o = np.argsort(xu); xu = xu[o]; zu = zu[o]
    m = XS <= xu[-1]; H[i, m] = np.interp(XS[m], xu, zu); THH[i, m] = np.arctan2(XS[m], H[i, m]-ZC[i])
PH = np.stack([np.repeat(XS[None, :], NI, 0), np.repeat(Y[:, None], NX, 1), np.nan_to_num(H)], -1)
DM, _ = tree.query(PH.reshape(-1, 3)); DM = DM.reshape(NI, NX)
FREE = (~np.isnan(H)) & (Y[:, None] >= Y0Z) & (Y[:, None] <= Y1Z) & (XS[None, :] >= float(__import__("os").environ.get("XMIN", "0.08"))) & (THH <= THMAX) & (DM >= KEEP)
BAND = (~np.isnan(H)) & (DM < KEEP)
WIN = int(round(WINm/0.0125))
import os
LAM = float(os.environ.get('LAM', '10')); LOWCAP = float(os.environ.get('LOWCAP', '0.008')); CLR = float(os.environ.get('CLR', '0.003'))
_c = json.load(open('/home/claude/do328/nd/_nd_clear.json')); _f = lambda k: np.array([[np.nan if v is None else v for v in r] for r in _c[k]])
_CX = np.array(_c['XS']); _CY = np.array(_c['YS']); _GAP = _f('inn')-_f('imax')
from scipy.interpolate import RegularGridInterpolator
_gi = RegularGridInterpolator((_CY, _CX), np.nan_to_num(_GAP, nan=9.0), method='nearest', bounds_error=False, fill_value=9.0)
QX, QY = np.meshgrid(XS, Y); LOW = np.clip(_gi(np.c_[QY.ravel(), QX.ravel()]).reshape(QY.shape)-CLR, 0.0, LOWCAP)
# cells whose clearance neighbourhood is tight: take the min over +-1 cell
from scipy.ndimage import minimum_filter
LOW = minimum_filter(LOW, size=(3, 5), mode='nearest')
def solve_line(z0, nk, low):
    """z0: profile over the window; last two nodes = band (fixed). returns d = z - z0"""
    n = len(z0); idx = np.arange(2, n-2); m = len(idx)
    if m < 4: return np.zeros(n), True, 0.0
    D2 = np.zeros((n-2, n))
    for r in range(n-2): D2[r, r:r+3] = [1, -2, 1]
    def full(v): d = np.zeros(n); d[idx] = v; return d
    def obj(v): d = full(v); z = z0+d; dd = D2 @ z; return float(d @ d + LAM*(dd @ dd))
    def jac(v): d = full(v); z = z0+d; g = 2*d + 2*LAM*(D2.T @ (D2 @ z)); return g[idx]
    rows = np.arange(0, max(n-3-nk, 0))              # concave up to the knuckle start (centre nodes 1 .. n-3-nk)
    A = -D2[rows][:, idx]; b = D2[rows] @ z0
    cons = [{'type': 'ineq', 'fun': lambda v, A=A, b=b: A @ v - b, 'jac': lambda v, A=A: A}]
    bnds = [(-float(low[t]), 0.06) for t in idx]
    r = minimize(obj, np.zeros(m), jac=jac, bounds=bnds, constraints=cons, method='SLSQP', options={'maxiter': 600, 'ftol': 1e-14})
    return full(r.x), r.success, float((A @ r.x - b).min())
D = np.zeros((NI, NX)); stats = []
for j in range(NX):
    col = FREE[:, j]; i = 0
    while i < NI:
        if not col[i]: i += 1; continue
        e = i
        while e+1 < NI and col[e+1]: e += 1
        if e+1 < NI and BAND[e+1, j]:
            s0 = max(i, e-WIN); ids = np.arange(s0, min(e+3, NI))
            d, ok, slack = solve_line(H[ids, j], NKN, LOW[ids, j]); D[ids, j] = d
            stats.append((round(float(XS[j]), 3), bool(ok), round(float(slack)*1e6, 2), round(float(d.max())*1000, 1)))
        i = e+1
# smooth across BL (masked), keep zero in the band
W = FREE.astype(float)
num = gaussian_filter1d(D*W, SXm/0.005, axis=1, mode='nearest'); den = gaussian_filter1d(W, SXm/0.005, axis=1, mode='nearest')
Ds = np.where(den > 1e-6, num/np.maximum(den, 1e-6), 0.0)*W
Ds = np.maximum(Ds, -LOW)
Hc = H+Ds
# map back to ring nodes (radial): ZC + r cos(th) = Hc(r sin(th))
R5 = R4.copy()
for i in range(NI):
    if np.abs(Ds[i]).max() <= 0: continue
    hc = np.nan_to_num(Hc[i]); xm = XS[~np.isnan(H[i])].max()
    for k in range(1, NK):
        if TH[k] > THMAX+math.radians(4): break
        s_, c_ = math.sin(TH[k]), math.cos(TH[k]); r0 = R4[i, k]
        if r0*s_ > xm or abs(np.interp(r0*s_, XS, Ds[i])) <= 1e-7: continue
        f = lambda r: ZC[i]+r*c_-np.interp(min(r*s_, xm), XS, hc)
        lo, hi = r0-0.05, r0+0.12
        if f(hi) < 0 or f(lo) > 0: continue
        for _ in range(40):
            mm = 0.5*(lo+hi)
            if f(mm) < 0: lo = mm
            else: hi = mm
        R5[i, k] = 0.5*(lo+hi)
R5[PROT] = R4[PROT]; R5[:, 0] = R4[:, 0]
X5 = R5*np.sin(TH)[None, :]; Z5 = ZC[:, None]+R5*np.cos(TH)[None, :]; X5[:, 0] = 0
same = np.abs(R5-R4) < 1e-7; X5[same] = X4[same]; Z5[same] = Z4[same]
Dr = R5-R4; im = np.unravel_index(Dr.argmax(), Dr.shape)
rep = {'tag': TAG, 'keep_mm': KEEP*1000, 'knuckle_nodes': NKN, 'sx_mm': SXm*1000, 'win_m': WINm, 'lines': len(stats),
       'lines_failed': [s for s in stats if not s[1]][:10], 'max_dz_mm': round(float(Ds.max())*1000, 1), 'min_dz_mm': round(float(Ds.min())*1000, 1),
       'max_dr_mm': round(float(Dr.max())*1000, 1), 'min_dr_mm': round(float(Dr.min())*1000, 1), 'at': [round(float(Y[im[0]]), 3), round(math.degrees(TH[im[1]]), 1)], 'nodes': int((Dr > 1e-4).sum())}
print(rep)
json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), X=X5.round(5).tolist(), Z=Z5.round(5).tolist(),
               note='NS5 (2026-10-21, %s): NS4b + raise-only fill of the trough ahead of both windshields: per buttock line the smallest smooth '
                    'raise that makes the profile concave (slope never increases) up to the frame knuckle (last %d nodes = %.0f mm before a %.0f mm '
                    'band round the windshield land / side-window band), C1 into the nose ahead, window %.2f m, smoothed across BL %.0f mm; crown '
                    'line = GA (photo-checked), glazing + retainer band unchanged; max raise %.1f mm' % (TAG, NKN, NKN*12.5, KEEP*1000, WINm, SXm*1000, Ds.max()*1000)),
          open(D0+'nose_surface_%s.json' % TAG, 'w'), separators=(',', ':'))
json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), ZC=ZC.tolist(), R0=R4.round(6).tolist(), R1=R5.round(6).tolist()),
          open(D0+'_%s_field.json' % TAG, 'w'), separators=(',', ':'))
np.savez(D0+'_%s_hf.npz' % TAG, XS=XS, Y=Y, H=H, Ds=Ds, FREE=FREE, BAND=BAND, DM=DM)
json.dump(rep, open(D0+'_%s_report.json' % TAG, 'w'), indent=1)
