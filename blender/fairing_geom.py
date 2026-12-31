# DO328JET - belly / main-gear fairing section geometry (shared by build_v2.py and build_mlg.py)
# v6 (Flight Controls p27-4 vector side + top views, Structures fig. 'MLG fairing'):
#   keel 0.31 m below the fuselage bottom, flat from STA 10.04 to 11.09, S-shaped run-in from 7.87 and run-out to
#   13.70 (side view); in plan the sponson stays inside the fuselage width (BL 1.2) ahead of the wing LE, is BL 1.38
#   at the TE (11.49) and back to BL 1.20 by 12.52 (top view).  Keel depth and flank width follow separate laws.
# MLG pass: the section polyline is densified with a Catmull-Rom spline (smooth fairing, and the gear doors /
#   bay cut follow exactly the same curve).  Needs pchip (blender_lib.py) and math.
HALF0 = [(1.077, 1.97), (1.105, 1.90), (1.16, 1.84), (1.25, 1.78), (1.33, 1.71), (1.385, 1.63), (1.41, 1.54), (1.40, 1.44),
         (1.355, 1.33), (1.28, 1.24), (1.17, 1.16), (1.02, 1.10), (0.80, 1.06), (0.50, 1.045), (0.25, 1.04)]
KEEL_OLD, KEEL_NEW, Z_HINGE = 1.04, 0.99, 1.44
HALF = [(x, z if z >= Z_HINGE else Z_HINGE-(Z_HINGE-z)*(Z_HINGE-KEEL_NEW)/(Z_HINGE-KEEL_OLD)) for (x, z) in HALF0]
OUT = HALF+[(0.0, KEEL_NEW)]+[(-x, z) for (x, z) in reversed(HALF)]
INNER = [(-0.60, 1.82), (0.0, 1.76), (0.60, 1.82)]
F_START, F_END = 7.70, 13.75
_FD = pchip([7.70, 7.865, 8.20, 8.53, 8.867, 9.222, 9.608, 10.036, 11.085, 11.529, 11.982, 12.435, 12.878, 13.302, 13.697, 13.75],
            [0.0, 0.0, 0.074, 0.259, 0.502, 0.741, 0.926, 1.0, 1.0, 0.926, 0.741, 0.502, 0.259, 0.074, 0.0, 0.0])
_FW = pchip([7.70, 8.10, 8.50, 8.96, 9.30, 9.60, 10.0, 11.2, 11.49, 11.98, 12.42, 12.80, 13.10, 13.35, 13.55, 13.75],
            [0.0, 0.05, 0.18, 0.42, 0.65, 0.85, 1.0, 1.0, 0.93, 0.76, 0.55, 0.35, 0.18, 0.07, 0.02, 0.0])
def tube_pt(x, z):
    a = math.atan2(x, z-2.5); return (1.2*math.sin(a), 2.5+1.2*math.cos(a))
def _fss(a, b, v):
    t = min(max((v-a)/(b-a), 0.0), 1.0); return t*t*(3-2*t)
def fs(y, u=0.0):
    """fullness 0 (tube) .. 1 (full sponson); u = 0 keel .. 1 top attachment line"""
    if y <= F_START or y >= F_END: return 0.0
    m = _fss(0.15, 0.60, u)
    return max(0.0, (1-m)*float(_FD(y))+m*float(_FW(y)))
def _cr2(P, seg):
    """Catmull-Rom densify an open 2D polyline (end tangents mirrored)"""
    out = []
    n = len(P)
    for i in range(n-1):
        p0 = P[i-1] if i > 0 else (2*P[i][0]-P[i+1][0], 2*P[i][1]-P[i+1][1]); p1 = P[i]; p2 = P[i+1]
        p3 = P[i+2] if i+2 < n else (2*P[i+1][0]-P[i][0], 2*P[i+1][1]-P[i][1])
        for k in range(seg):
            t = k/seg; t2 = t*t; t3 = t2*t
            out.append(tuple(0.5*((2*p1[j])+(-p0[j]+p2[j])*t+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t2+(-p0[j]+3*p1[j]-3*p2[j]+p3[j])*t3) for j in (0, 1)))
    out.append(P[-1]); return out
SEG = 4
OUT_D = _cr2(OUT, SEG)                       # dense design section (full sponson)
def belly_out(y):
    """dense outer section at STA y, from the LH top attachment around the keel to the RH top attachment"""
    pts = []
    for (x, z) in OUT_D:
        tx, tz = tube_pt(x, z)
        u = min(max((tz-1.32)/(1.97-1.32), 0.0), 1.0)
        s = max(fs(y, u), 0.0)
        px, pz = (1-s)*tx+s*x, (1-s)*tz+s*z-0.004*(1-s)
        if tz > 1.95:   # top attachment line: tuck 8 mm under the skin so the fairing emerges cleanly
            r = math.hypot(px, pz-2.5); k = (r-0.008)/r; px, pz = px*k, 2.5+(pz-2.5)*k
        pts.append((px, pz))
    return pts
def belly_ring(y):
    return belly_out(y)+INNER
def belly_half(y):
    """LH (+BL) half from the keel centre (BL 0) up to the top attachment, dense"""
    pts = belly_out(y); n = len(pts); return list(reversed(pts[:n//2+1]))
