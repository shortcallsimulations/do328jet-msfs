# DO328JET - cockpit glazing geometry + nose surface (shared by build_fus.py, build_cuts.py, build_nose.py)
# v10 (2026-10-05, the author: "windows and overall nose shape as accurate as possible", dent behind the side windows)
#  * Glazing corners re-measured by a 5-photo bundle adjustment (head-on telephoto 'front front front', ACA N424 side,
#    Great Lakes RH side, D-BCAS 3/4, United N452 3/4; cameras solved on cabin windows, NLG hub, engines, MLG, HT tips;
#    corners free; rms 1.8 px).  Windshield apex IB kept at FR4 (TMJ Windows: windshields between STA 2770/FR4 and
#    3491/FR7) - the solved A-post base then sits on FR7 (3.49) as the TMJ says.
#  * WINDSHIELD: flat glass (TMJ Windows 3.1.1 "flat-glass windshield panels"); the four solved corners are coplanar to
#    0.5 mm.  Plane STA = 2.770 + 0.86926 (BL-0.06) + 1.07846 (WL-2.836)  (v7: KZ 1.188 -> top edge 4-5 cm further fwd).
#  * SIDE WINDOW: CURVED glass (TMJ Windows 3.1.2 "The curved side windows ...").  The v7 flat side pane was the cause
#    of the dent behind the side window (its aft-top corner sat 9 cm inside the tube).  The solved forward glass edge lies
#    ON the windshield plane (A-post strip flat, continuous with the windshield frame); the aft corners match the
#    official front view (BL 0.862 / 1.146).  The side glass now follows the skin.
#  * NOSE SURFACE STA 1.5-5.6: offline fair-surface solve (tools/nose_fair.py -> nose_surface.json): thin-plate on the
#    radius about each section centre, with the windshield + frame + A-post fixed flat, the side-glass corners pinned,
#    the crown held to the GA side view and the breadth to the GA top view (soft), the radome / lower half unchanged.
import math, json, os

# ---------------------------------------------------------------- windshield (flat), LH side, x = BL > 0
WS_Y0, WS_KX, WS_KZ = 2.770, 0.869262, 1.078460            # STA = Y0 + KX (x-0.06) + KZ (z-2.836)
WS = [(0.06, 2.836), (0.8243, 2.8674), (0.6216, 3.2641), (0.06, 3.2378)]   # glass corners IB OB OT IT (BL, WL)
WS_N = (WS_KX, -1.0, WS_KZ)                               # outward normal (LH)
def ws_y(x, z): return WS_Y0+WS_KX*(x-0.06)+WS_KZ*(z-2.836)
def ws_x(y, z): return 0.06+(y-WS_Y0-WS_KZ*(z-2.836))/WS_KX
def ws_pt(x, z): return (x, ws_y(x, z), z)
# flat region on the windshield plane (BL, WL): glass + 15 mm sill land + 45 mm top land + the A-post strip out to the
# side-glass forward edge; ridge (centre post) at BL 0
WS_FLAT = [(0.0, 2.8185), (0.8937, 2.8552), (0.6626, 3.3110), (0.0, 3.2800)]
FRAME_W, FRAME_S, FRAME_WS_SILL = 0.045, 0.040, 0.015    # frame land widths (windshield top/outer, side window, sill)

# ---------------------------------------------------------------- side window (curved, on the skin): outline (STA, WL)
def _fillet_poly(C, R, n=6):
    out = []
    N = len(C)
    for i in range(N):
        p0, p1, p2 = C[i-1], C[i], C[(i+1) % N]; r = R[i]
        if r <= 0: out.append(p1); continue
        a = (p0[0]-p1[0], p0[1]-p1[1]); b = (p2[0]-p1[0], p2[1]-p1[1])
        la = math.hypot(*a); lb = math.hypot(*b); a = (a[0]/la, a[1]/la); b = (b[0]/lb, b[1]/lb)
        cosg = max(-1.0, min(1.0, a[0]*b[0]+a[1]*b[1])); g = math.acos(cosg)
        t = r/math.tan(g/2)
        s0 = (p1[0]+a[0]*t, p1[1]+a[1]*t); s1 = (p1[0]+b[0]*t, p1[1]+b[1]*t)
        bis = (a[0]+b[0], a[1]+b[1]); lbis = math.hypot(*bis); bis = (bis[0]/lbis, bis[1]/lbis)
        c = (p1[0]+bis[0]*r/math.sin(g/2), p1[1]+bis[1]*r/math.sin(g/2))
        a0 = math.atan2(s0[1]-c[1], s0[0]-c[0]); a1 = math.atan2(s1[1]-c[1], s1[0]-c[0])
        da = (a1-a0+math.pi) % (2*math.pi)-math.pi
        for k in range(n+1):
            ang = a0+da*k/n; out.append((c[0]+r*math.cos(ang), c[1]+r*math.sin(ang)))
    return out
# v10 corners (bundle): FB, FT, AT, AB.  Shape as approved by the author in v7.2: sharp corners, ONE straight bottom edge,
# near-upright aft edge.  Front edge FB-FT = the A-post line (on the windshield plane).
SW_C = [(3.5277, 2.8745), (3.7791, 3.2687), (4.2844, 3.3033), (4.3600, 2.7768)]
SW_R = [0.020, 0.020, 0.035, 0.030]
SW = _fillet_poly(SW_C, SW_R)

# ---------------------------------------------------------------- nose surface data
_NS_PATH = os.path.join(r"C:\dev\do328jet\blender", "nose_surface.json")
if not os.path.exists(_NS_PATH):
    _NS_PATH = "/home/claude/do328/nose_surface.json"          # offline (tools/)
_NS = json.load(open(_NS_PATH))
NOSE_Y = _NS['Y']; NOSE_TH = _NS['TH']; NOSE_X = _NS['X']; NOSE_Z = _NS['Z']
NOSE_Y1 = NOSE_Y[-1]
def _bracket(y):
    Y = NOSE_Y
    if y <= Y[0]: return 0, 0, 0.0
    if y >= Y[-1]: return len(Y)-1, len(Y)-1, 0.0
    lo, hi = 0, len(Y)-1
    while hi-lo > 1:
        m = (lo+hi)//2
        if Y[m] <= y: lo = m
        else: hi = m
    return lo, hi, (y-Y[lo])/(Y[hi]-Y[lo])
def nose_ring(y):
    """section at STA y (y <= NOSE_Y1): list of (x, z) from the crown (k=0) to the keel (k=NSEG)"""
    i, j, t = _bracket(y)
    return [((1-t)*NOSE_X[i][k]+t*NOSE_X[j][k], (1-t)*NOSE_Z[i][k]+t*NOSE_Z[j][k]) for k in range(len(NOSE_TH))]
def nose_upper_z(y, x):
    """upper skin height at (STA y, BL x) from the nose data (used by the dorsal hood)"""
    P = nose_ring(y); xq = max(x, 0.0)
    for (x0, z0), (x1, z1) in zip(P[:-1], P[1:]):
        if z1 < z0 and x0 <= xq <= x1 and x1 > x0: return z0+(z1-z0)*(xq-x0)/(x1-x0)
        if x1 < x0: break
    return P[0][1] if xq <= 0 else max(P, key=lambda p: p[0])[1]
def skin_x(y, z):
    """outer skin BL at (STA y, WL z) on the upper/side part of the nose (y <= NOSE_Y1), LH (x > 0)"""
    P = nose_ring(y)
    best = None
    for (x0, z0), (x1, z1) in zip(P[:-1], P[1:]):
        if (z0-z)*(z1-z) <= 0 and z0 != z1:
            u = (z-z0)/(z1-z0); xx = x0+u*(x1-x0)
            if best is None or xx > best: best = xx
    return best if best is not None else 0.0
def skin_pt(y, z): return (skin_x(y, z), y, z)
