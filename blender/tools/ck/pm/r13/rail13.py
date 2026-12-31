# r13 visor rail: same section as the v0.91 C2 rail (18 x 10 mm channel, slot on the cabin face), path moved to match the UHQ photo:
# offset up the ceiling from the old path (photo lower edge = the rail's lower top edge), straight run, ends at the photo end cap.
import json, pickle, numpy as np
from scipy import ndimage
D = pickle.load(open('dumpb.pkl', 'rb')); J = json.load(open('_dump_r13.json'))
O2 = json.load(open('item2_out.json')); O3 = json.load(open('item3_out.json'))
C = np.array([-0.0271762433, 4.30856011, 2.93684135])
RR = json.load(open('_rc_rail_out.json'))
SUPPORT = ['CKPT_Liner', 'CKPT_CeilPad_L', 'CKPT_APost_L', 'CKPT_WFWindshield_L', 'CKPT_WFSideWin_L', 'CKPT_WFSideWinSeal_L', 'CKPT_WFWindshieldSeal_L', 'CKPT_WFAPost_L', 'CKPT_CentrePost']
def tris(names, overs):
    T = []
    for n in names:
        v = J[n]; pos = {i: j for j, i in enumerate(v['idx'])}; V = np.array(v['v'])
        for ov in overs:
            if n in ov:
                for i, co in zip(ov[n]['idx'], ov[n]['co']):
                    if i in pos: V[pos[i]] = co
        for f in v['f']:
            if not all(i in pos for i in f): continue
            P = V[[pos[i] for i in f]]
            for a in range(1, len(P)-1): T.append([P[0], P[a], P[a+1]])
    return np.array(T)
SUP = tris(SUPPORT, [O2, O3]); SUP = SUP[SUP[:, :, 0].min(1) > 0.05]          # LH half
OHC = tris(['OH_Console'], [])
def ray_hits(O, Dv, TR, eps=1e-12):
    v0, e1, e2 = TR[:, 0], TR[:, 1]-TR[:, 0], TR[:, 2]-TR[:, 0]; U = np.full(len(O), np.inf); I = np.full(len(O), -1)
    for k in range(len(O)):
        p = np.cross(Dv[k], e2); det = np.einsum('ij,ij->i', e1, p); ok = np.abs(det) > eps; inv = np.where(ok, 1/np.where(ok, det, 1), 0)
        tv = O[k]-v0; u = np.einsum('ij,ij->i', tv, p)*inv; q = np.cross(tv, e1); v = (q@Dv[k])*inv; t = np.einsum('ij,ij->i', e2, q)*inv
        m = ok & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > 0)
        if m.any(): j = np.argmin(np.where(m, t, np.inf)); U[k] = t[j]; I[k] = j
    return U, I
# ---- old rail stations / frames
RV = np.array(D['CKPT_VisorRail_L']['v']).reshape(110, 20, 3)
B0 = RV[:, 0]*0+(RV[:, 3]-RV[:, 0]); B0 /= np.linalg.norm(B0, axis=1)[:, None]          # toward the windshield / down
BASE0 = (RV[:, 1]+RV[:, 2])/2; N0 = (RV[:, 9]+RV[:, 14])/2-BASE0; N0 /= np.linalg.norm(N0, axis=1)[:, None]
L0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(BASE0, axis=0), axis=1))]
# ---- photo targets: rail lower top edge on the ray, 10 mm off the support; centre base = 8.5 mm up the ceiling from its foot
tg = []
for xs, (y, h) in sorted(RR['L'].items(), key=lambda kv: int(kv[0])):
    if not h or int(xs) > 1700: continue
    P = np.array(h[1]); n = np.array(h[2]); n /= np.linalg.norm(n)
    d = P-C; d /= np.linalg.norm(d)
    if n@d > 0: n = -n                                          # normal toward the camera / cabin
    Q = P-d*(0.0095/abs(n@d))                                    # point on the ray 9.5 mm off the surface (lower top edge, rounded corner)
    j = np.argmin(np.linalg.norm(BASE0-Q, axis=1))
    foot = Q-n*0.0095
    cen = foot-B0[j]*0.0085                                      # up the ceiling to the section centre
    a = (cen-BASE0[j])@(-B0[j]); tg.append([int(xs), L0[j], a, *cen])
tg = np.array(tg); order = np.argsort(tg[:, 1]); tg = tg[order]
print('target offsets up-ceiling (mm) vs old arc length (m):')
for r in tg[::8]: print('  x %4d  s %.3f  a %+.1f' % (r[0], r[1], r[2]*1000))
# smooth offset field a(s); hold the outboard value beyond the data; inboard end = photo end cap (x ~1737)
s_d, a_d = tg[:, 1], tg[:, 2]
ss = np.linspace(s_d.min(), s_d.max(), 200); aa = np.interp(ss, s_d, a_d); aa = ndimage.gaussian_filter1d(aa, 6)
def a_of(s): return np.interp(s, ss, aa)                             # constant beyond both ends
# end of rail: photo end cap ~x 1737 -> extrapolate the station of x=1737 from the target table
s_end = float(np.interp(1737, tg[np.argsort(tg[:, 0]), 0], tg[np.argsort(tg[:, 0]), 1]))
print('old rail inboard end s=0, photo end cap at old-path s=%.3f (rail shortened by %.0f mm)' % (s_end, s_end*1000))
# ---- new path stations
st = np.r_[np.arange(s_end, L0[-1], 0.010), L0[-1]]
BA = np.stack([np.interp(st, L0, BASE0[:, k]) for k in range(3)], 1); Bv = np.stack([np.interp(st, L0, B0[:, k]) for k in range(3)], 1); Nv = np.stack([np.interp(st, L0, N0[:, k]) for k in range(3)], 1)
Bv /= np.linalg.norm(Bv, axis=1)[:, None]; Nv /= np.linalg.norm(Nv, axis=1)[:, None]
P1 = BA-Bv*a_of(st)[:, None]
# seat on the (modified) support: rays from 30 mm above along -N
Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P1, axis=0), axis=1))]
def smooth_along(X, sig):
    lg = np.arange(0, Ls[-1]+1e-9, 0.001); Xg = np.stack([np.interp(lg, Ls, X[:, k]) for k in range(X.shape[1])], 1)
    p = int(3*sig/0.001); Xp = np.r_[np.repeat(Xg[:1], p, 0), Xg, np.repeat(Xg[-1:], p, 0)]
    Xs = ndimage.gaussian_filter1d(Xp, sig/0.001, axis=0)[p:-p]; return np.stack([np.interp(Ls, lg, Xs[:, k]) for k in range(X.shape[1])], 1)
T = np.gradient(P1, Ls, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
# support normal under the new path (cross-slope from hits 8 mm either side)
uP, _ = ray_hits(P1+Nv*0.03-Bv*0.008, -Nv, SUP); uM, _ = ray_hits(P1+Nv*0.03+Bv*0.008, -Nv, SUP); uC, _ = ray_hits(P1+Nv*0.03, -Nv, SUP)
assert np.isfinite(uC).all(), 'support missing under %d stations' % (~np.isfinite(uC)).sum()
Hp = P1+Nv*0.03-Bv*0.008-Nv*uP[:, None]; Hm = P1+Nv*0.03+Bv*0.008-Nv*uM[:, None]
Dx = np.where(np.isfinite(Hp-Hm), Hm-Hp, Bv*0.016)
Nn = np.cross(T, Dx); Nn /= np.linalg.norm(Nn, axis=1)[:, None]; Nn *= np.sign(np.einsum('ij,ij->i', Nn, Nv))[:, None]
Nn = ndimage.median_filter(Nn, size=(5, 1), mode='nearest'); Nn = smooth_along(Nn, 0.04); Nn /= np.linalg.norm(Nn, axis=1)[:, None]
Pc = smooth_along(P1+Nv*(0.03-uC[:, None]), 0.03)
T = np.gradient(Pc, Ls, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
Nn = Nn-np.einsum('ij,ij->i', Nn, T)[:, None]*T; Nn /= np.linalg.norm(Nn, axis=1)[:, None]; Bn = np.cross(Nn, T)
if np.einsum('ij,ij->i', Bn, Bv).mean() < 0: Bn = -Bn
bs = np.linspace(-0.0085, 0.0085, 9); H = np.full((len(st), len(bs)), -np.inf)
for j, b in enumerate(bs):
    u, _ = ray_hits(Pc+Bn*b+Nn*0.03, -Nn, SUP); H[:, j] = 0.03-u
TOL = 0.0006+0.0024*(bs/0.0085)**2
hreq = np.max(np.where(np.isfinite(H), H-TOL[None], -0.01), 1); hmax = np.max(np.where(np.isfinite(H), H, -0.01), 1)
hs = hreq.copy()
for _ in range(12): hs = np.maximum(smooth_along(hs[:, None], 0.025)[:, 0], hreq)
hseat = np.maximum(smooth_along(hs[:, None], 0.004)[:, 0], hreq)
BASE = Pc+Nn*hseat[:, None]
# ---- section (identical to the C2 rail)
def arc(cx, cy, r, a0, a1, n): return [(cx+r*np.cos(a), cy+r*np.sin(a)) for a in np.linspace(np.radians(a0), np.radians(a1), n)]
PROF = np.array([(-9.0, -0.0), (-2.5, 0.0), (2.5, 0.0), (9.0, -0.0)]+arc(6.5, 7.5, 2.5, 0, 90, 5)+[(3.1, 10.0), (2.5, 9.4), (2.5, 6.0), (-2.5, 6.0), (-2.5, 9.4), (-3.1, 10.0)]
                + arc(-6.5, 7.5, 2.5, 90, 180, 5))/1000.0
NP = len(PROF)
V = (BASE[:, None, :]+PROF[None, :, 0:1]*Bn[:, None, :]+PROF[None, :, 1:2]*Nn[:, None, :]).reshape(-1, 3)
F = []
for i in range(len(st)-1):
    for k in range(NP):
        a_, b_ = i*NP+k, i*NP+(k+1) % NP; F.append([a_, b_, b_+NP, a_+NP])
_P = [tuple(np.round(p*1000, 3)) for p in PROF]; ix = {p: i for i, p in enumerate(_P)}
_L = [ix[(-9.0, 0.0)], ix[(-2.5, 0.0)]]+list(range(ix[(-2.5, 6.0)], NP))
_M = [ix[(-2.5, 0.0)], ix[(2.5, 0.0)], ix[(2.5, 6.0)], ix[(-2.5, 6.0)]]
_R = [ix[(9.0, 0.0)]]+list(range(ix[(9.0, 0.0)]+1, ix[(2.5, 6.0)]+1))+[ix[(2.5, 0.0)]]
cap = [(poly[0], poly[k], poly[k+1]) for poly in (_L, _M, _R) for k in range(1, len(poly)-1)]
last = (len(st)-1)*NP
for a_, b_, c_ in cap: F.append([a_, b_, c_]); F.append([last+c_, last+b_, last+a_])
cen_ring = np.repeat(BASE+Nn*0.005, NP, 0); nflip = 0
for i, f in enumerate(F):
    p = V[f]; n = np.cross(p[1]-p[0], p[2]-p[0]); c = p.mean(0)
    out = c-cen_ring[f[0]] if len(f) == 4 else (-T[0] if f[0] < NP else T[-1])
    if n@out < 0: F[i] = f[::-1]; nflip += 1
# clearance to the overhead console
uo, _ = ray_hits(BASE+Nn*0.005, Bn*0+(-Bn), OHC[:1]) if False else (None, None)
rep = {'stations': len(st), 'verts': len(V), 'faces': len(F), 'length_m': round(float(Ls[-1]), 3), 'old_length_m': round(float(L0[-1]), 3),
       'seat_max_mm': round(float(hseat.max()*1000), 1), 'seat_min_mm': round(float(hseat.min()*1000), 1), 'support_above_base_max_mm': round(float((hmax-hseat).max()*1000), 2),
       'inboard_end': BASE[0].round(4).tolist(), 'outboard_end': BASE[-1].round(4).tolist()}
print(rep)
VR = (V*[-1, 1, 1]); FR = [f[::-1] for f in F]                     # mirrored RH (winding flipped)
json.dump({'L': {'verts': V.round(6).tolist(), 'faces': F}, 'R': {'verts': VR.round(6).tolist(), 'faces': FR}, 'materials': ['M_VisorRail'], 'report': rep,
           'version': 'rail r13 2026-10-22 (photo UHQ, raised + shortened)'}, open('rail13.json', 'w'))
np.savez('rail13_path.npz', BASE=BASE, Nn=Nn, Bn=Bn, st=st, a=a_of(st))
