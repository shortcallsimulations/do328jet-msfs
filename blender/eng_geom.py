# DO328JET  -  PW306B engine + nacelle geometry data (pure python, no bpy).
# Sources:
#   * TMJ Engine (ATA 72) Fig. 5 "Station & Flanges" section, digitised at 0.709 mm/px (spinner tip -> plug tip
#     = 75.7 in / 1.923 m, max case diameter 36.5 in / 0.927 m), engine axis y = 1039 px, flange A at x = 290 px.
#   * TMJ Powerplant (ATA 71): cowling breakdown, fire-zone section, cowl/door/vent/drain layout figures.
#   * Flight Controls p27-4 vector side view: nacelle outline (inlet face STA 7.146, nozzle exit 10.099),
#     pylon leading edge and aft fairing.  Head-on photo (Front Image.jpg): nacelle 1.10 m wide, inlet ~0.77 m.
# Frame: X = BL (+ = aircraft left), Y = STA (aft), Z = WL.  Engine local: x aft from flange A, phi from top
# toward +X (LH side when looking forward), r radial.
import math

BLE, ZE = 3.556, 2.90           # engine axis (left engine), BL / WL
STA_A = 7.70                    # fan-case front flange A
STA_HL = 7.146                  # inlet highlight
STA_EXIT = 10.300               # nozzle exit (v11.2: photos - was 10.099 from the FC p27-4 side view, see below)
STA_J1 = 7.660                  # inlet cowl / access-cowl joint
STA_J2 = 9.420                  # access cowl / afterbody joint (afterbody front bulkhead = aft firewall)
PX = 0.000709                   # station drawing scale (m/px)

def ex(xpx): return (xpx-290)*PX          # engine-local x from drawing px
def er(ypx): return (1039-ypx)*PX         # radius from drawing px (top half)

def lin(tbl, x):
    if x <= tbl[0][0]: return tbl[0][1]
    for i in range(1, len(tbl)):
        if x <= tbl[i][0]:
            x0, y0 = tbl[i-1]; x1, y1 = tbl[i]
            t = (x-x0)/(x1-x0); return y0+t*(y1-y0)
    return tbl[-1][1]

def pchip(xs, ys):
    """monotone cubic (Fritsch-Carlson) -> callable"""
    n = len(xs); h = [xs[i+1]-xs[i] for i in range(n-1)]; d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [0.0]*n
    for k in range(1, n-1):
        if d[k-1]*d[k] <= 0: m[k] = 0.0
        else:
            w1 = 2*h[k]+h[k-1]; w2 = h[k]+2*h[k-1]; m[k] = (w1+w2)/(w1/d[k-1]+w2/d[k])
    m[0] = d[0]; m[-1] = d[-1]
    def f(x):
        if x <= xs[0]: return ys[0]+m[0]*(x-xs[0])
        if x >= xs[-1]: return ys[-1]+m[-1]*(x-xs[-1])
        i = 0
        while xs[i+1] < x: i += 1
        t = (x-xs[i])/h[i]; t2 = t*t; t3 = t2*t
        return ((2*t3-3*t2+1)*ys[i]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*ys[i+1]+(t3-t2)*h[i]*m[i+1])
    return f

def sstep(a, b, x):
    t = min(max((x-a)/(b-a), 0.0), 1.0); return t*t*(3-2*t)

# ------------------------------------------------------------------ nacelle outer mould line
# top / bottom distance from the engine axis (WL 2.90), from the Flight Controls side view
_TOP = pchip([7.338, 7.595, 7.872, 8.161, 8.455, 8.745, 9.022, 9.279, 9.508, 9.700, 9.847, 9.974, 10.099],
             [0.506, 0.548, 0.568, 0.569, 0.555, 0.529, 0.496, 0.457, 0.418, 0.382, 0.351, 0.323, 0.282])
_BOT = pchip([7.345, 7.560, 7.815, 7.968, 8.133, 8.308, 8.490, 8.676, 8.864, 9.20, 9.50, 9.80, 10.099],
             [0.614, 0.637, 0.653, 0.658, 0.658, 0.654, 0.642, 0.623, 0.595, 0.509, 0.432, 0.355, 0.282])
W_MAX = 0.555                   # half width (head-on photo 1.10-1.13 m)
R_HL = 0.415                    # highlight radius
R_TH = 0.383                    # throat radius (head-on photo: inlet ~0.77 m)
R_FAN = 0.395                   # fan-case inner / blade tip radius (station drawing)
L_LIP = 0.20                    # lip run from the highlight to the outer contour
X_LIPEND = STA_HL+L_LIP

# v11.2/11.3 (the author: "match the photos and remove that pinch from the back of the nacelle"): the afterbody is longer than
# the FC p27-4 side view gives.  Camera solves with the exit station left free put the nozzle exit at STA 10.29-10.33 (LH
# ground side-on photo, both LH in-flight cabin photos; the RH wingtip close-up also showed it ~0.2 m aft), while the
# side view - whose cabin windows sit ~0.17 m forward of the SRM stations in this area - gave 10.099.  v11.3 cross-check
# on the side-on photo scaled by the wing chord right above it (LE u 810 = STA 9.170, TE u 1617 = 11.488, 341 px/m):
# exit 10.27-10.29, joint ~9.47.  The cowl/afterbody joint stays at the engine case end (STA_J2 9.42), so only the
# afterbody grows (0.70 -> 0.88 m).  The old profile also necked in over its last ~0.15 m (top slope -0.33/m at the exit
# = the "pinch"); the photo shows even tapers into a round exit (R 0.284, ~200 px tall at the exit).  Measured against
# the photo (offset-free total height): top line = this model within 1-2 cm; the bottom is fuller - +5..9 cm at STA
# 9.4-9.9 (+2..7 cm already over the drawing part at 8.6-9.1), converging at the exit - so v11.3 runs the bottom as a
# convex boat-tail (+4..5 cm at 9.4-9.8, taking the lower end of the photo reading) with a slope that only steepens
# towards the exit.  Tools: Model/scripts/tools/p3fit/.
_TOPA = pchip([9.022, 9.279, 9.42, 9.60, 9.85, 10.08, STA_EXIT], [0.496, 0.457, 0.434, 0.403, 0.361, 0.322, 0.284])
def _top(x): return _TOP(max(x, 7.338)) if x <= 9.279 else _TOPA(x)
def _bot(x):
    # +25 mm over the drawing line between ~8.9 and 9.6 (under 2 px on the side-view overlay): clearance for
    # the bleed ducts / precooler the open-cowl photos show along the bottom of the outer bypass duct
    if x > _BA_X0: return _bot_aft(x)
    return _bot_fwd(x)
def _bot_fwd(x): return _BOT(max(x, 7.345))+0.025*sstep(8.75, 9.1, x)*(1.0-sstep(9.45, 10.0, x))
def _herm(x, x0, y0, m0, x1, y1, m1):
    L = x1-x0; t = (x-x0)/L
    return (2*t**3-3*t*t+1)*y0+(t**3-2*t*t+t)*L*m0+(-2*t**3+3*t*t)*y1+(t**3-t*t)*L*m1
# v11.3 afterbody bottom: C1 from the drawing line at 9.00, two Hermite spans through (9.75, 0.448) to the round exit;
# slopes -0.18 -> -0.27 -> -0.31 /m (only steepening = convex, no pinch).  Side-on photo (wing-chord scale): r_bot
# 0.52-0.56 @9.43, 0.44-0.48 @9.72, 0.41-0.44 @9.86, 0.33 @10.15, 0.30 @10.26
_BA_X0, _BA_XM, _BA_RM, _BA_MM, _BA_ME = 9.00, 9.75, 0.448, -0.27, -0.31
def _bot_aft(x):
    if x <= _BA_XM:
        y0 = _bot_fwd(_BA_X0); m0 = (_bot_fwd(_BA_X0)-_bot_fwd(_BA_X0-0.005))/0.005
        return _herm(x, _BA_X0, y0, m0, _BA_XM, _BA_RM, _BA_MM)
    return _herm(min(x, STA_EXIT), _BA_XM, _BA_RM, _BA_MM, STA_EXIT, R_EXIT_O, _BA_ME)
def _smin(a, b, k=0.02):
    h = max(k-abs(a-b), 0.0)/k; return min(a, b)-h*h*k/4
def _side(x):
    """half width: head-on photo 1.10-1.13 m at the fullest section (W_MAX). Forward of ~8.35 the sides
    follow the top line; aft of ~8.95 the section rounds out about the mean of top/bottom (round exit),
    which gives the bypass duct + its ducting the same side clearance the open-cowl photos show"""
    k = 0.976+0.024*sstep(8.2, 8.7, x)
    s_old = min(W_MAX, _top(x)*k)
    # +28 mm fuller between ~8.8 and 9.6: the planform aft of the wing LE is not on any drawing, and the
    # PW306B outer bypass duct (dia ~0.94-0.97 m) plus the ducting the open-cowl photos show along its sides
    # need this much room under the doors
    extra = 0.018*sstep(8.55, 9.0, x)*(1.0-sstep(9.25, 10.10, x))
    s_new = _smin(W_MAX, 0.5*(_top(x)+_bot(x))+extra, 0.06)
    w = sstep(8.35, 8.95, x)
    return s_old+(max(s_new, s_old)-s_old)*w
def r_oml_body(x, phi):
    """outer radius of the nacelle body (no lip rounding)"""
    c = math.cos(phi); s = math.sin(phi)
    a = _top(x) if c >= 0 else _bot(x); b = _side(x)
    return 1.0/math.sqrt((c*c)/(a*a)+(s*s)/(b*b))
def r_oml(x, phi):
    """outer radius including the elliptical lip run-in from the highlight"""
    if x >= X_LIPEND:
        return r_oml_body(x, phi)
    # linear extrapolation of the body forward of X_LIPEND, blended to the highlight with a quarter ellipse
    r1 = r_oml_body(X_LIPEND, phi); r2 = r_oml_body(X_LIPEND+0.02, phi)
    rb = r1+(r2-r1)/0.02*(x-X_LIPEND)
    t = max((x-STA_HL)/L_LIP, 0.0); e = math.sqrt(max(1.0-(1.0-t)**2, 0.0))
    return R_HL+(rb-R_HL)*e
def r_inlet(x):
    """inlet duct radius, highlight -> throat (quarter ellipse) -> diffuser to the fan case"""
    if x <= STA_HL: return R_HL
    xt = STA_HL+0.095
    if x <= xt:
        t = (x-STA_HL)/0.095; return R_HL-(R_HL-R_TH)*math.sqrt(max(1-(1-t)**2, 0.0))
    t = min((x-xt)/(STA_A-xt), 1.0)
    return R_TH+(R_FAN-R_TH)*(3*t*t-2*t**3)
# afterbody / exhaust nozzle inner wall (mixing duct). The afterbody starts at STA_J2 with a clearance bore
# (R_NOZ_BORE) around the end of the engine's outer bypass duct (STA_CE, r 0.374); at STA_CE the nozzle
# attach ring steps down to the flow-path wall (R_NOZ0, just outside the duct's inner wall 0.362), which then
# converges to the exit.
R_EXIT_O, R_EXIT_I = 0.284, 0.278
STA_CE = STA_A+(2750-290)*PX
R_NOZ_BORE, R_NOZ0 = 0.392, 0.366
def r_nozzle(x):
    """flow-path wall radius aft of the attach ring (x >= STA_CE+0.006)"""
    x0 = STA_CE+0.006
    t = min(max((x-x0)/(STA_EXIT-x0), 0.0), 1.0)
    return R_NOZ0+(R_EXIT_I-R_NOZ0)*(t**1.15)

# ------------------------------------------------------------------ PW306B casing profile (engine-local x)
# outer case radius (top half of the station drawing), flange A..G
CASE = [(ex(290), er(457)), (ex(330), er(457)), (ex(700), er(463)), (ex(790), er(473)), (ex(805), er(442)),
        (ex(1040), er(439)), (ex(1080), er(447)), (ex(1220), er(432)), (ex(1360), er(416)), (ex(1500), er(401)),
        (ex(1650), er(396)), (ex(1720), er(376)), (ex(2120), er(376)), (ex(2240), er(381)), (ex(2340), er(390)),
        (ex(2400), er(419)), (ex(2480), er(441)), (ex(2560), er(447)), (ex(2640), er(469)), (ex(2700), er(501)),
        (ex(2750), er(512))]
FLANGES = {  # name: (x, r_outer, width)
    'A': (ex(292), er(436), 0.010), 'B': (ex(805), er(428), 0.012), 'C': (ex(1050), er(424), 0.012),
    'D': (ex(1665), er(381), 0.012), 'E2': (ex(2350), er(386), 0.010), 'G': (ex(2490), er(430), 0.010)}
X_B, X_C, X_D = ex(805), ex(1050), ex(1665)
X_CASE_END = ex(2750)
# fan / rotor
X_SPIN_TIP = ex(184)
FAN = dict(n=22, x_le_tip=ex(400), x_te_tip=ex(495), x_le_root=ex(365), x_te_root=ex(535),
           r_tip=R_FAN-0.003, r_root_le=er(840), r_root_te=er(790),
           stagger_tip=60.0, stagger_root=28.0, t_tip=0.035, t_root=0.085, camber_tip=0.03, camber_root=0.09)
OGV = dict(n=48, x_le=ex(650), x_te=ex(725), r_in=er(690), r_out=R_FAN)
X_SPLIT, R_SPLIT = ex(590), er(695)
# exhaust: forced mixer (12 scalloped lobes) + plug
MIXER = dict(n=12, x0=ex(2470), x_te=ex(2760), r0=er(608), r_crest=er(635), r_trough=er(850), r_notch=er(710), x_notch=ex(2685))
PLUG = [(ex(2470), er(800)), (ex(2560), er(820)), (ex(2650), er(856)), (ex(2750), er(905)), (ex(2820), er(950)),
        (ex(2860), er(985)), (ex(2880), er(1010)), (ex(2889), er(1039))]

def eng_world(x, phi, r):
    """engine-local (x aft of flange A, phi from top toward +X, r) -> world (BL, STA, WL), left engine"""
    return (BLE+r*math.sin(phi), STA_A+x, ZE+r*math.cos(phi))
