# DO328JET cockpit junction (2026-10-18) - closeout panel + ledge under each glareshield end (REVIEW geometry, cloud side).
# Upper edge: under the glareshield face bead (BL 0.545 -> tip 0.645), then the rail bottom on the windshield (zb + H2, 6 mm into the
# cabin) out to the post.  Lower edge: the ledge lip = photo navy/grey boundary (gsf / blue / lg / p14 back-projected on the panel-wing
# plane) moved along the camera ray toward the camera by DY(x).  Surface lofted, sagged where needed to keep >= MARGIN inside the
# (approximate) inner skin wall of NS4b + thin zone (v6: NS4c corner bump dropped).  Writes jn/closeout_L.json (verts / faces / material slots).
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/cr/jn'); from cams import CAMS
F = json.load(open('/home/claude/do328/ns/_ns4b_field.json')); Yf = np.array(F['Y']); THf = np.array(F['TH']); ZC = np.array(F['ZC']); R1 = np.array(F['R1'])
E0 = np.array([0.834, 3.479, 2.847]); nW = np.array([-0.5057, 0.5831, -0.6358]); nW /= np.linalg.norm(nW)
PW_C = np.array([0.7668, 3.1754, 2.6534]); PW_N = np.array([0.0081, 0.9861, 0.1661])
H2 = 0.062; MARGIN = 0.006; LIP = 0.012
def zb(x): return 2.836+0.0142*(abs(x)-0.06)
def glass_pt(x, z): y = E0[1]-(nW[0]*(x-E0[0])+nW[2]*(z-E0[2]))/nW[1]; return np.array([x, y, z])
def face_y(x, z): return PW_C[1]-(PW_N[0]*(x-PW_C[0])+PW_N[2]*(z-PW_C[2]))/PW_N[1]
def polar(P):
    y = P[1]; zc = np.interp(y, Yf, ZC); return math.atan2(abs(P[0]), P[2]-zc), math.hypot(P[0], P[2]-zc), zc
def r_outer(y, th):
    i = int(np.clip(np.searchsorted(Yf, y)-1, 0, len(Yf)-2)); t = (y-Yf[i])/(Yf[i+1]-Yf[i])
    j = int(np.clip(np.searchsorted(THf, th)-1, 0, len(THf)-2)); u = (th-THf[j])/(THf[j+1]-THf[j])
    return (R1[i, j]*(1-u)+R1[i, j+1]*u)*(1-t)+(R1[i+1, j]*(1-u)+R1[i+1, j+1]*u)*t
def wall(y, thd):
    def ramp(v, a, b, r): return min(max(min(v-(a-r), (b+r)-v)/r, 0.0), 1.0)
    w = ramp(y, 3.00, 3.32, 0.06)*ramp(thd, 34, 56, 6); w = w*w*(3-2*w)
    return 1.3*(0.020-(0.020-0.006)*w)                 # radial wall thickness (normal 6..20 mm, x1.3 for the slant)
def cabin_margin(P):
    th, r, zc = polar(P); return r_outer(P[1], th)-wall(P[1], math.degrees(th))-r      # >0: inside the cabin by this much
def push_in(P, m=MARGIN):
    th, r, zc = polar(P); lim = r_outer(P[1], th)-wall(P[1], math.degrees(th))-m
    if r <= lim: return P
    s = np.sign(P[0]) if P[0] != 0 else 1.0
    return np.array([s*lim*math.sin(th), P[1], zc+lim*math.cos(th)])
# --- v3 (2026-10-18): wedge under the face inboard to the hockey-stick tip; shelf edge outboard on the lining (1.5 cm inside the wall,
#     WL 2.80 -> 2.83, = blue/uhq photo pairs); rail-bottom edge out to the post (BL 0.82); lip under the whole lower edge.
from scipy.optimize import brentq
def bead_z(x): return 2.870+(x-0.52)*0.04
SHX = [0.66, 0.70, 0.74, 0.78, 0.82, 0.86, 0.90]; SHZ = [2.785, 2.790, 2.800, 2.810, 2.815, 2.820, 2.820]
def lining_y(x, z, m=0.015): return brentq(lambda y: cabin_margin(np.array([x, y, z]))-m, 2.9, 3.95)
def shelf_pt(x, dz=0.0):
    z = np.interp(x, SHX, SHZ)+dz; return np.array([x, lining_y(x, z), z])
XS = np.r_[np.linspace(0.465, 0.640, 8), [0.652], np.linspace(0.668, 0.820, 10), [0.845, 0.870, 0.895]]
# v6 (2026-10-18, the author: 'the panel below the glareshield needs to have a flat bottom'): the navy face ends on ONE straight line = the
# black bead on top of the grey closeout, from the face tip to the wedge tip (photos gsf / lg / uhq / p14 / blue: straight in 3D,
# A -> TIP).  Face bottom edge levelled at ZFB; navy chin from it down to the bead; grey closeout from the bead down to the ledge.
TIP = np.array([0.465, 3.240, 2.848]); A = np.array([0.645, 3.376, 2.880]); ZFB = 2.889; BEAD_H = 0.010; BEAD_D = 0.006
def bead_pt(x):
    s = (A[0]-x)/(A[0]-TIP[0]); return A*(1-s)+TIP*s
U = []
for x in XS:
    if x <= 0.641: U.append(bead_pt(x)+np.array([0, 0, -0.002]))
    elif x < 0.66: U.append(np.array([0.652, 3.372, 2.886]))
    elif x <= 0.821: U.append(glass_pt(x, zb(x)+H2)+0.006*nW)
    else: U.append(shelf_pt(x, 0.06))
U = np.array(U)
xb = np.array([0.57, 0.60, 0.62, 0.65, 0.70]); zbnd = np.array([2.815, 2.799, 2.789, 2.772, 2.742]); q = np.polyfit(xb, zbnd, 2)
C = np.mean([np.array(CAMS[k]['C']) for k in ('gsf', 'blue', 'lg', 'p14')], 0)
def ledge_pt(x, dy):
    z = np.polyval(q, x); B = np.array([x, face_y(x, z), z]); d = (C-B)/np.linalg.norm(C-B); return B+d*(dy/d[1]), B
def ledge_auto(x):
    for dy in np.arange(0.0, 0.10, 0.005):
        P, B = ledge_pt(x, dy)
        if cabin_margin(P+np.array([0, 0, LIP])) >= MARGIN and cabin_margin(P) >= MARGIN: return P, B
    return ledge_pt(x, 0.10)
XL = np.r_[[0.465, 0.51], np.linspace(0.556, 0.64, 6), np.linspace(0.668, 0.82, 11), [0.845, 0.870, 0.895]]
L = []; LB = []
for x in XL:
    if x < 0.55:
        P0, B0 = ledge_auto(0.556); t = (x-0.465)/(0.556-0.465); P = TIP*(1-t)+P0*t; B = P.copy(); B[2] -= 0.004
    elif x <= 0.64:
        P, B = ledge_auto(x)
    else:
        w = np.clip((x-0.64)/0.06, 0, 1); w = w*w*(3-2*w)
        Pa, Ba = ledge_auto(min(x, 0.70)); Ps = shelf_pt(max(x, 0.66))
        P = Pa*(1-w)+Ps*w; B = P.copy(); B[2] -= 0.004
    L.append(P); LB.append(B)
L = np.array(L); LB = np.array(LB)
assert len(L) == len(U), (len(L), len(U))
NR = 9
def _ss(a): a = min(max(a, 0.0), 1.0); return a*a*(3-2*a)
LIPX = np.array([(0.012*_ss((x-0.465)/(0.556-0.465)) if x < 0.556 else 0.012) if x <= 0.64 else (0.025 if x >= 0.70 else 0.012+(x-0.64)/0.06*0.013) for x in XL])   # v6: no lip at the wedge tip
WOUT = np.array([0.0 if x <= 0.64 else (1.0 if x >= 0.70 else (x-0.64)/0.06) for x in XL]); WOUT = WOUT*WOUT*(3-2*WOUT)
M_FACE, M_LIP, M_SIDE = 0.008, 0.025, 0.015
Ltop = []; Lbot = []; Rlow = []
for j, x in enumerate(XL):
    Pi_bot = L[j]; Pi_top = L[j]+np.array([0, 0, LIPX[j]])                # inboard ledge (panel-wing lip)
    zt = L[j][2]+LIPX[j]
    Po_bot = np.array([x, lining_y(x, L[j][2], M_LIP), L[j][2]]) if WOUT[j] > 0 else Pi_bot
    Po_top = np.array([x, lining_y(x, zt, M_LIP), zt]) if WOUT[j] > 0 else Pi_top
    w = WOUT[j]
    Lbot.append(Pi_bot*(1-w)+Po_bot*w); Ltop.append(Pi_top*(1-w)+Po_top*w)
    Ro = np.array([x, lining_y(x, zt+0.004, M_FACE), zt+0.004]) if w > 0 else Pi_top+np.array([0, 0, 0.004])
    Rlow.append((Pi_top+np.array([0, 0, 0.004]))*(1-w)+Ro*w)
Ltop = np.array(Ltop); Lbot = np.array(Lbot); Rlow = np.array(Rlow)
# v6c: under the face the grey is a concave cove (straight down from the bead, then forward onto the ledge) so it faces the cabin
# like the photos' lit grey; outboard of the face tip it stays the straight loft along the lining.
CORNER = np.array([U[j]*0+np.array([U[j][0], U[j][1], Rlow[j][2]]) for j in range(len(U))])
WC = np.array([1.0 if x <= 0.62 else (0.0 if x >= 0.66 else 1.0-_ss((x-0.62)/0.04)) for x in XS])*0.85
rows = []
for k in range(NR):
    t = k/(NR-1); lin = (1-t)*U+t*Rlow; bez = ((1-t)**2)*U+(2*t*(1-t))*CORNER+(t**2)*Rlow
    rows.append(lin*(1-WC[:, None])+bez*WC[:, None])
rows = np.array(rows)
for k in range(1, NR-1):
    for j in range(rows.shape[1]): rows[k, j] = push_in(rows[k, j], M_FACE)
for _ in range(20):                                      # smooth along the span only (keeps the cove profile)
    for k in range(1, NR-1):
        for j in range(1, rows.shape[1]-1):
            P = 0.5*rows[k, j]+0.25*(rows[k, j-1]+rows[k, j+1]); rows[k, j] = push_in(P, M_FACE)
lip_top = Ltop; lip_bot = Lbot
ret = []; fill = []
for j, x in enumerate(XL):
    B = LB[j]; Pf = push_in(np.array([B[0], face_y(B[0], B[2]-0.004), B[2]-0.004]), 0.004)   # v6: return to the panel for every column, kept inside the wall
    w = WOUT[j]
    if w > 0:
        zb_ = Lbot[j][2]; z1 = zb_-0.004; z2 = 2.70
        Q1 = np.array([x, lining_y(x, z1, M_SIDE), z1]); Q2 = np.array([x, lining_y(x, z2, M_SIDE), z2])
        P1 = Pf*(1-w)+Q1*w; P2 = Pf*(1-w)+Q2*w
    else: P1 = Pf; P2 = Pf
    ret.append(P1); fill.append(P2)
ret = np.array(ret); fill = np.array(fill)
G = np.array(list(rows)+[lip_top, lip_bot, ret, fill])
nr, nc = G.shape[:2]
V = G.reshape(-1, 3).tolist(); Fc = []; mats = []
for k in range(nr-1):
    for j in range(nc-1):
        a = k*nc+j; Fc.append([a, a+1, a+nc+1, a+nc])
        mats.append(3 if (k == NR+1 and XL[j+1] <= 0.645) else 0)        # return band under the inboard lip = navy panel wing
# --- v6 navy chin: face bottom (levelled to ZFB on the face plane) -> top of the bead, BL TIP .. A
def gs_face_y(z): return 3.378-(0.259/0.966)*(z-2.894)-0.001
# v6c: convex chin - the face plane continues down CHIN_D (lit like the face, photos lg / p14), then rounds forward onto the bead
CHIN_D = 0.011
XC = np.linspace(TIP[0], A[0], 13); NRC = 7
CH = []
for k in range(NRC):
    row = []
    for x in XC:
        top = np.array([x, gs_face_y(ZFB), ZFB]); bot = bead_pt(x)+np.array([0, 0, BEAD_H/2-0.002])
        d = min(CHIN_D, 0.6*(ZFB-bot[2])); mid = np.array([x, gs_face_y(ZFB-d), ZFB-d])
        cor = np.array([x, gs_face_y(bot[2]), bot[2]])
        if k <= 2: P = top+(mid-top)*(k/2)
        else:
            t = (k-2)/(NRC-3); P = ((1-t)**2)*mid+(2*t*(1-t))*(0.5*(mid+cor)*0+cor*0.6+mid*0.4)+(t**2)*bot
        row.append(P)
    CH.append(row)
CH = np.array(CH); base = len(V); V += CH.reshape(-1, 3).tolist(); ncc = len(XC)
for k in range(NRC-1):
    for j in range(ncc-1):
        a = base+k*ncc+j; Fc.append([a, a+1, a+ncc+1, a+ncc]); mats.append(1)
# --- v6 bead: black rubber strip along A -> TIP (straight) + curl up the face end; elliptic section BEAD_H x BEAD_D
path = [TIP*(1-s)+A*s for s in np.linspace(0, 1, 16)]
path += [np.array(p) for p in [(0.6485, 3.3795, 2.8835), (0.6505, 3.3830, 2.8890), (0.6512, 3.3860, 2.8950), (0.6510, 3.3880, 2.9000)]]
path = np.array(path); NS = 12; Z = np.array([0, 0, 1.0]); Yv = np.array([0, 1.0, 0])
ring0 = len(V); rings = []
for i, P in enumerate(path):
    t = path[min(i+1, len(path)-1)]-path[max(i-1, 0)]; t /= np.linalg.norm(t)
    w = np.cross(t, Z) if abs(t@Z) < 0.8 else np.cross(t, Yv); w /= np.linalg.norm(w); u = np.cross(w, t)
    sc = 1.0 if i > 0 else 0.35                                   # taper to a point-ish end at the wedge tip
    ring = [P+sc*(BEAD_H/2*math.cos(th)*u+BEAD_D/2*math.sin(th)*w) for th in np.linspace(0, 2*math.pi, NS, endpoint=False)]
    rings.append(len(V)); V += [list(p) for p in ring]
for i in range(len(path)-1):
    a0 = rings[i]; a1 = rings[i+1]
    for q in range(NS):
        Fc.append([a0+q, a0+(q+1) % NS, a1+(q+1) % NS, a1+q]); mats.append(2)
for i, P in ((0, path[0]), (len(path)-1, path[-1])):                 # end caps
    c = len(V); V.append(list(P)); a0 = rings[i]
    for q in range(NS):
        Fc.append([a0+q, c, a0+(q+1) % NS] if i == 0 else [a0+(q+1) % NS, c, a0+q]); mats.append(2)
# orientation: closeout + chin toward the cabin eye; bead outward from its axis
EYE = np.array([0.0, 4.60, 2.92]); Va = np.array(V)
def nrm(f):
    P = Va[f]; n = np.zeros(3)
    for i in range(len(f)): n += np.cross(P[i], P[(i+1) % len(f)])
    return n
nflip = 0
for i, f in enumerate(Fc):
    n = nrm(f); c = Va[f].mean(0)
    if mats[i] == 2:
        k = int(np.argmin(np.linalg.norm(path-c, axis=1))); ref = c-path[k]
    else:
        ref = EYE-c
    if n@ref < 0: Fc[i] = list(reversed(f)); nflip += 1
out = {'verts': V, 'faces': Fc, 'mats': mats, 'matnames': ['M_CkLiner', 'M_CkGlare', 'M_GS_Top', 'M_CkPanel'], 'oriented': True, 'nr': nr, 'nc': nc,
       'zfb': ZFB, 'face_x': [float(TIP[0]), float(A[0])], 'bead_path': path.round(4).tolist(),
       'margin_min_mm': round(min(cabin_margin(np.array(p)) for p in G[1:NR].reshape(-1, 3))*1000, 1),
       'L': L.round(4).tolist(), 'U': U.round(4).tolist()}
json.dump(out, open('/home/claude/do328/cr/jn/closeout_L6.json', 'w'))
print('grid', nr, nc, 'verts', len(V), 'faces', len(Fc), 'flipped', nflip, 'min margin', out['margin_min_mm'])
for x, P in zip(XL, L): print('  L x %.3f -> %s  margin %.1f' % (x, P.round(3), cabin_margin(P)*1000))
for x, P in zip(XS, U): print('  U x %.3f -> %s  margin %.1f' % (x, P.round(3), cabin_margin(P)*1000))
