# DO328JET cockpit junction (2026-10-18) - closeout panel + ledge under each glareshield end (REVIEW geometry, cloud side).
# Upper edge: under the glareshield face bead (BL 0.545 -> tip 0.645), then the rail bottom on the windshield (zb + H2, 6 mm into the
# cabin) out to the post.  Lower edge: the ledge lip = photo navy/grey boundary (gsf / blue / lg / p14 back-projected on the panel-wing
# plane) moved along the camera ray toward the camera by DY(x).  Surface lofted, sagged where needed to keep >= MARGIN inside the
# (approximate) inner skin wall of NS4c + thin zone.  Writes jn/closeout_L.json (verts / faces / material slots).
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/cr/jn'); from cams import CAMS
F = json.load(open('/home/claude/do328/ns/_ns4c_field.json')); Yf = np.array(F['Y']); THf = np.array(F['TH']); ZC = np.array(F['ZC']); R1 = np.array(F['R1'])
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
XS = np.r_[np.linspace(0.500, 0.640, 8), [0.652], np.linspace(0.668, 0.820, 10), [0.845, 0.870, 0.895]]
U = []
for x in XS:
    if x <= 0.641: U.append(np.array([x, 3.376, np.interp(x, [0.50, 0.52, 0.56, 0.60, 0.64], [2.883, 2.867, 2.868, 2.870, 2.874])]))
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
TIP = np.array([0.465, 3.240, 2.848])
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
LIPX = np.array([0.012 if x <= 0.64 else (0.025 if x >= 0.70 else 0.012+(x-0.64)/0.06*0.013) for x in XL])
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
rows = []
for k in range(NR):
    t = k/(NR-1); rows.append((1-t)*U+t*Rlow)
rows = np.array(rows)
for k in range(1, NR-1):
    for j in range(rows.shape[1]): rows[k, j] = push_in(rows[k, j], M_FACE)
for _ in range(20):
    for k in range(1, NR-1):
        for j in range(1, rows.shape[1]-1):
            P = 0.5*rows[k, j]+0.125*(rows[k-1, j]+rows[k+1, j]+rows[k, j-1]+rows[k, j+1]); rows[k, j] = push_in(P, M_FACE)
lip_top = Ltop; lip_bot = Lbot
ret = []; fill = []
for j, x in enumerate(XL):
    B = LB[j]; Pf = np.array([B[0], face_y(B[0], B[2]-0.004), B[2]-0.004]) if 0.55 <= x else B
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
        a = k*nc+j; Fc.append([a, a+1, a+nc+1, a+nc]); mats.append(0)
out = {'verts': V, 'faces': Fc, 'mats': mats, 'nr': nr, 'nc': nc,
       'margin_min_mm': round(min(cabin_margin(np.array(p)) for p in G[1:NR].reshape(-1, 3))*1000, 1),
       'L': L.round(4).tolist(), 'U': U.round(4).tolist()}
json.dump(out, open('/home/claude/do328/cr/jn/closeout_L.json', 'w'))
print('grid', nr, nc, 'min margin', out['margin_min_mm'])
for x, P in zip(XL, L): print('  L x %.3f -> %s  margin %.1f' % (x, P.round(3), cabin_margin(P)*1000))
