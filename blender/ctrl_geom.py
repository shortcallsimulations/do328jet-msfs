# DO328JET control-surface cutter profiles (exec'd after wing_geom.py + init_foil)
# Planform lines from the TMJ Flight Controls p27-4 vector top view (left wing, BL +):
#   flap BL 0.98-6.82, upper split (spoiler / shroud TE) STA 11.063 -> 11.027
#   aileron BL 6.83-9.99, hinge / upper split STA 10.885 (constant)
#   aileron tab BL 6.83-8.40, front STA 11.218 -> 11.155
#   ground spoilers BL 0.92(0.99)-3.62 and 3.62-5.77, front STA 10.788 (hinged at the rear spar, dashed STA 10.662)
#   roll spoiler BL 5.735-6.828, front STA 10.843
import math
GAP = 0.006           # visible gap between a moving surface and the wing
LIP = 0.010           # wing skin overhang (shroud / cove lip) over the nose of a flap or aileron
FLAP_CF = 0.30        # flap chord / local wing chord
SP_D = 0.035          # spoiler panel depth
FLAP_SPAN = (0.990, 6.822)
AIL_SPAN = (6.832, 9.988)
TAB_SPAN = (6.834, 8.397)
SPOILERS = [("GndIn", 0.990, 3.616, 10.788), ("GndOut", 3.628, 5.729, 10.788), ("Roll", 5.741, 6.822, 10.843)]
X_AIL = 10.885
def x_shroud(b): return 11.063+(11.027-11.063)*(b-0.981)/(6.822-0.981)
def x_tab(b): return 11.218+(11.155-11.218)*(b-6.827)/(8.397-6.827)
def _bez(p0, p1, p2, p3, t):
    m = 1-t
    return (m**3*p0[0]+3*m*m*t*p1[0]+3*m*t*t*p2[0]+t**3*p3[0], m**3*p0[1]+3*m*m*t*p1[1]+3*m*t*t*p2[1]+t**3*p3[1])
def flap_curves(b, NB=16):
    S = sec(b); te = S['te']; cf = FLAP_CF*S['cm']; xn = te-cf; xu = x_shroud(b)
    zN = z_cam(S, xn); zU = z_surf(S, xu, 1)-LIP; sU = slope_surf(S, xu, 1)
    h = zN-z_surf(S, xn, -1); xb = xn+0.6*h; zB = z_surf(S, xb, -1)
    k1 = 0.55*(zU-zN); k2 = 0.45*(xu-xn)
    up = [_bez((xn, zN), (xn, zN+k1), (xu-k2, zU-sU*k2), (xu, zU), i/NB) for i in range(NB+1)]
    k3 = 0.55*h; k4 = 0.5*h
    lo = [_bez((xn, zN), (xn, zN-k3), (xb-0.707*k4, zB+0.707*k4), (xb, zB), i/NB) for i in range(NB+1)]
    return S, te, xn, xu, xb, zN, zU, zB, up, lo
def flap_prof(b):
    S, te, xn, xu, xb, zN, zU, zB, up, lo = flap_curves(b)
    top = zU+0.30; bot = zB-0.30
    return [(xu, top), (te+0.30, top), (te+0.30, bot), (xb+0.25, zB-0.25)]+lo[::-1]+up[1:]
# ---- flap hinge axis (v11, 2026-10-05) ----------------------------------------------------------------------------
# TMJ Dimensions & Area 2.3: "pivoting Fowler", 30 % depth, max 32 deg.  TMJ Structures 5.2.4.4: hinges "outside of the
# longitudinal axis of the wing's profile", each of two milled aluminium parts.  The hinges sit inside the flap-track
# fairings ("canoes"): head-on telephoto (bundle camera) puts the two canoes per side at BL +-1.64 and +-5.60 (third hinge
# + the single actuator inside the pylon aft fairing, "flap canoe" photo), canoe bottoms at WL ~3.42 (Fairchild front
# view: 0.32 m below the wing).  Pivot rule: 0.107 m aft of the flap nose and 0.30 m below the wing lower surface - inside
# the canoe (5 cm above its bottom) and giving a Fowler slot of ~2 % c gap / ~2 % c overlap at 32 deg (offline check
# tools/flapkin.py, no new clash with the cove over 0-32 deg).  The exact pivot is still an ESTIMATE.
FLAP_HINGE_BL = (1.64, 5.60)
FLAP_PIV_DX, FLAP_PIV_DEPTH = 0.107, 0.30
def _flap_pivot_rule(b):
    S, te, xn, xu, xb, zN, zU, zB, up, lo = flap_curves(b)
    x = xn+FLAP_PIV_DX
    return (x, z_surf(S, x, -1)-FLAP_PIV_DEPTH)
_FPA = _flap_pivot_rule(FLAP_HINGE_BL[0]); _FPB = _flap_pivot_rule(FLAP_HINGE_BL[1])
def flap_pivot(b):
    """point (STA, WL) on the straight flap hinge axis at BL b (one rigid flap: one straight axis)"""
    t = (abs(b)-FLAP_HINGE_BL[0])/(FLAP_HINGE_BL[1]-FLAP_HINGE_BL[0])
    return (_FPA[0]+t*(_FPB[0]-_FPA[0]), _FPA[1]+t*(_FPB[1]-_FPA[1]))
def ail_prof(b, NC=24):
    S = sec(b); te = S['te']; xh = X_AIL
    zu = z_surf(S, xh, 1); zl = z_surf(S, xh, -1); zc = 0.5*(zu+zl); r = 0.5*(zu-zl)-LIP
    top = zu+0.30; bot = zl-0.30
    arc = [(xh-r*math.sin(math.pi*k/NC), zc+r*math.cos(math.pi*k/NC)) for k in range(NC+1)]   # top -> nose -> bottom
    return [(xh, top), (te+0.30, top), (te+0.30, bot), (xh, bot)]+arc[::-1]
def ail_hinge(b):
    S = sec(b); return (X_AIL, z_cam(S, X_AIL))
def tab_prof(b):
    S = sec(b); xt = x_tab(b); te = S['te']; zc = z_cam(S, xt)
    return [(xt, zc+0.30), (te+0.30, zc+0.30), (te+0.30, zc-0.30), (xt, zc-0.30)]
def tab_hinge(b):
    S = sec(b); xt = x_tab(b); return (xt, z_cam(S, xt))
def sp_prof(b, xf, NS=12):
    S = sec(b); xb = x_shroud(b)+0.06
    xs = [xf+(xb-xf)*i/NS for i in range(NS+1)]; zs = [z_surf(S, x, 1) for x in xs]
    top = max(zs)+0.30
    return [(xf, top)]+[(x, z-SP_D) for x, z in zip(xs, zs)]+[(xb, top)]
def sp_hinge(b, xf):
    """hinge line at the panel's upper leading edge: the leading edge stays put and the panel's lower front
    corner swings aft as it rises, so it never digs into the fixed wing skin ahead of it"""
    S = sec(b); return (xf, z_surf(S, xf, 1)-0.003)
def poly_offset(P, d):
    """offset a closed polygon outward by d (mitred, capped)"""
    n = len(P); A = sum(P[i][0]*P[(i+1) % n][1]-P[(i+1) % n][0]*P[i][1] for i in range(n))
    s = 1.0 if A > 0 else -1.0
    out = []
    for i in range(n):
        p0 = P[i-1]; p1 = P[i]; p2 = P[(i+1) % n]
        e1 = (p1[0]-p0[0], p1[1]-p0[1]); e2 = (p2[0]-p1[0], p2[1]-p1[1])
        l1 = math.hypot(*e1) or 1e-9; l2 = math.hypot(*e2) or 1e-9
        n1 = (s*e1[1]/l1, -s*e1[0]/l1); n2 = (s*e2[1]/l2, -s*e2[0]/l2)
        bx, by = n1[0]+n2[0], n1[1]+n2[1]; bl = math.hypot(bx, by)
        if bl < 1e-9: bx, by, bl = n1[0], n1[1], 1.0
        bx /= bl; by /= bl
        m = d/max(bx*n1[0]+by*n1[1], 0.35)
        out.append((p1[0]+bx*m, p1[1]+by*m))
    return out
