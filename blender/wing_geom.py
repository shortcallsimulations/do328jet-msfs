# DO328JET wing geometry (pure python; exec'd by build_parts.py inside Blender and used for offline checks)
# Sources: TMJ Flight Controls p27-4 vector top/side views (planform, control surfaces), Airframe Dimensions
# front view (thickness / anhedral), TCDS (span 20.976, MAC 2.037 @ STA 9.378, S 40.0 m2).
import math
# ---------------- planform (BL = |X|, STA = Y) ----------------
LE_ROOT = 9.170          # main LE, BL 1.66 .. 4.08 (unswept)
TE_ROOT = 11.488         # TE, BL 0 .. 3.559 (unswept)
BL_LEK  = 4.079          # LE kink (just outboard of the nacelle)
BL_TIPS = 9.200          # start of the raked tip curve
LE_TIPS = 9.822          # LE STA at BL 9.20  (sweep 7.36 deg)
BL_TEK  = 3.559          # TE kink
BL_TIP  = 10.488         # half span (TCDS 20.976)
TE_TIP  = 11.166         # TE STA at the tip
G_BL0, G_BL1, G_LE0 = 0.981, 1.664, 8.908   # root LE glove: LE 8.908 at BL 0.98 -> main LE at BL 1.66
# raked tip LE (BL, STA) from the drawing
TIP_LE = [(9.200,9.822),(9.223,9.822),(9.261,9.827),(9.312,9.839),(9.374,9.863),(9.442,9.901),(9.539,9.985),
          (9.669,10.108),(9.806,10.242),(9.955,10.392),(10.116,10.564),(10.293,10.761),(10.410,10.898),
          (10.444,10.945),(10.466,10.988),(10.480,11.031),(10.487,11.078),(10.488,11.130)]
def _interp(xs, ys, x):
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x-xs[i-1])/(xs[i]-xs[i-1]); return ys[i-1]+t*(ys[i]-ys[i-1])
    return ys[-1]
def le_sta(bl, glove=True):
    bl = abs(bl)
    if bl <= BL_LEK:
        if glove and bl < G_BL1:
            if bl <= G_BL0: return G_LE0
            return G_LE0+(LE_ROOT-G_LE0)*(bl-G_BL0)/(G_BL1-G_BL0)
        return LE_ROOT
    if bl <= BL_TIPS:
        return LE_ROOT+(bl-BL_LEK)*(LE_TIPS-LE_ROOT)/(BL_TIPS-BL_LEK)
    return _interp([p[0] for p in TIP_LE], [p[1] for p in TIP_LE], bl)
def te_sta(bl):
    bl = abs(bl)
    if bl <= BL_TEK: return TE_ROOT
    return TE_ROOT+(bl-BL_TEK)*(TE_TIP-TE_ROOT)/(BL_TIP-BL_TEK)
def chord(bl, glove=True): return te_sta(bl)-le_sta(bl, glove)
# ---------------- thickness, twist, dihedral ----------------
T_ROOT, T_TIP = 0.173, 0.130          # DoA-5 scaled; constant to the LE kink, linear to the tip (front view)
def t_c(bl):
    bl = abs(bl)
    if bl <= BL_LEK: return T_ROOT
    return T_ROOT+(T_TIP-T_ROOT)*min((bl-BL_LEK)/(BL_TIP-BL_LEK), 1.0)
INC_ROOT, INC_TIP = 1.5, -0.5          # deg, nose up (2 deg washout, linear outboard of the kink)
def inc(bl):
    bl = abs(bl)
    if bl <= BL_LEK: return INC_ROOT
    return INC_ROOT+(INC_TIP-INC_ROOT)*min((bl-BL_LEK)/(BL_TIP-BL_LEK), 1.0)
Z_QC = 3.865            # WL of the main-chord quarter-chord line inboard (root LE WL 3.88; side view 3.89, envelope 4.10/3.68)
GAMMA = -0.60           # deg dihedral outboard of the LE kink (negative = anhedral; best fit to the official front view)
BL_DK = BL_LEK
def z_ref(bl):
    bl = abs(bl)
    if bl <= BL_DK: return Z_QC
    return Z_QC+(bl-BL_DK)*math.tan(math.radians(GAMMA))
# ---------------- airfoil ----------------
def load_dat(lines):
    pts = []
    for l in lines[1:]:
        s = l.split()
        if len(s) >= 2:
            try: pts.append((float(s[0]), float(s[1])))
            except ValueError: pass
    i0 = min(range(len(pts)), key=lambda i: pts[i][0])
    up = list(reversed(pts[:i0+1])); lo = pts[i0:]
    return up, lo       # both LE -> TE
def _lin(pts, x):
    for i in range(1, len(pts)):
        if x <= pts[i][0] or i == len(pts)-1:
            x0, y0 = pts[i-1]; x1, y1 = pts[i]
            return y0+(y1-y0)*(x-x0)/((x1-x0) or 1e-9)
def foil_fns(up, lo):
    """camber and half-thickness (fraction of chord) of the base section"""
    def yc(x): return 0.5*(_lin(up, x)+_lin(lo, x))
    def yt(x): return 0.5*(_lin(up, x)-_lin(lo, x))
    tmax = max(yt(i/400.0) for i in range(401))*2
    return yc, yt, tmax
def cos_u(n): return [0.5*(1-math.cos(math.pi*i/n)) for i in range(n+1)]

# ---------------- section evaluation (numpy, vectorised) ----------------
import numpy as _np
FOIL = None
def init_foil(lines):
    """base DoA-5: camber and half-thickness tabulated on a fine cosine grid"""
    global FOIL
    up, lo = load_dat(lines); yc, yt, tmax = foil_fns(up, lo)
    U = _np.array(cos_u(1200)); YC = _np.array([yc(u) for u in U]); YT = _np.array([yt(u) for u in U])
    YT[0] = 0.0; YT[-1] = 0.0
    FOIL = (U, YC, YT, tmax)
TIP_T_BOOST = 3.0     # raked tip: t/c grows as sqrt(c(9.20)/c) (max x3) -> rounded tip in front view (official drawing)
def sec(bl):
    b = abs(bl); te = te_sta(b); le = le_sta(b, True); lem = le_sta(b, False)
    c = max(te-le, 1e-4); cm = max(te-lem, 1e-4)
    t = t_c(b)
    if b > BL_TIPS: t *= min((chord(BL_TIPS, False)/cm)**0.5, TIP_T_BOOST)
    return dict(b=b, le=le, te=te, c=c, cm=cm, ts=t*cm/c/FOIL[3], cs=cm/c, a=math.radians(inc(b)),
                qx=te-0.75*cm, qz=z_ref(b))
def sec_pts(S, u, side):
    """u: array of chord fractions (of the full chord incl. glove); side +1 upper / -1 lower -> (sta, z) arrays"""
    U, YC, YT, _ = FOIL; u = _np.asarray(u, float)
    v = S['cs']*_np.interp(u, U, YC)+side*S['ts']*_np.interp(u, U, YT)
    du = S['le']+u*S['c']-S['qx']; dv = v*S['c']; ca = math.cos(S['a']); sa = math.sin(S['a'])
    return S['qx']+du*ca+dv*sa, S['qz']-du*sa+dv*ca
def sec_loop(S, n):
    us = _np.array(cos_u(n))
    xu, zu = sec_pts(S, us[::-1], 1); xl, zl = sec_pts(S, us[1:-1], -1)
    return list(zip(xu, zu))+list(zip(xl, zl))
_UQ = _np.array(cos_u(600))
def z_surf(S, sta, side):
    """surface WL at a given STA (aft of ~5% chord)"""
    x, z = sec_pts(S, _UQ[30:], side)
    return float(_np.interp(sta, x, z))
def slope_surf(S, sta, side, h=0.004):
    return (z_surf(S, sta+h, side)-z_surf(S, sta-h, side))/(2*h)
def z_cam(S, sta): return 0.5*(z_surf(S, sta, 1)+z_surf(S, sta, -1))
def le_point(S):
    x, z = sec_pts(S, [0.0], 1); return float(x[0]), float(z[0])
def te_point(S):
    x, z = sec_pts(S, [1.0], 1); return float(x[0]), float(z[0])
