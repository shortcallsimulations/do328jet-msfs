# r8c hinge arm + stair lugs (OPEN-pose world x, z).
#   arm  = r7 fin (photo shape) above the joint line + a round end about J, in the fin planes YARM (r7's, so r7's floor slots / pin heads
#          / strut stud stay).  The arm turns SW_ARM (137 deg) instead of r7's 130, so its top edge between the floor pin and the crown
#          comes down by up to ~6 deg (stowed it must stay 5 mm above the floor, or inside r7's slot within 4.5 cm of the pin).
#   lugs = the fin leg below the joint line + a round end about J, as two thin plates either side of the arm (clevis), on the stairs.
#          The lightening hole moves from the old leg into the lugs, 2.5 cm lower (the pin J sits where its top was).
import numpy as np
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from arm7 import TOP, LOW, LEG_IN, LEG_OUT, HP, YARM
from mot8c import JO, SW_ARM, A0
FLOOR_TOP = 1.707; CLR = 0.005
SWA = -np.degrees(SW_ARM)                       # 137.1 (positive, CCW)
def pol(r, a): return (HP[0] + r * np.cos(np.radians(a)), HP[1] + r * np.sin(np.radians(a)))
R_NOSE = 0.065                                   # inside this radius the nose keeps r7's shape and dips into the floor slot when stowed
def top_limit(r):
    if r <= R_NOSE: return None
    s = (FLOOR_TOP + CLR - HP[1]) / r
    return 180.0 - SWA - np.degrees(np.arcsin(min(s, 1.0)))
NOSE_TRIM = {0.026: 31.5, 0.045: 26.5}             # r7 nose top edge, lowered 2.5 / 1.5 deg: stowed it stays inside r7's floor pocket
def top8c():
    out = []
    for r, a in TOP:
        if r in NOSE_TRIM: out.append((r, NOSE_TRIM[r])); continue
        lim = top_limit(r)
        a2 = a if lim is None else min(a, lim)
        out.append((r, a2))
    return out
def fin_open8c():
    top = [pol(r, a) for r, a in top8c()]
    tip = [pol(0.012, a) for a in (60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 0)]
    low = [pol(r, a) for r, a in LOW]
    return Polygon(LEG_OUT + top[::-1] + tip + low + LEG_IN)
R_ARM_END = 0.025; R_LUG_END = 0.032
HOLE = (1.050, 1.625, 0.024)              # r7's lightening hole place, 2 mm smaller
def arm_poly():
    F = fin_open8c()
    up = F.intersection(box(0.0, JO[1], 3.0, 3.0))
    end = Point(JO).buffer(R_ARM_END, 48).intersection(F.buffer(0.004))
    p = unary_union([up, end]).buffer(0.001).buffer(-0.001)
    return p
def lug_poly():
    F7 = fin_open8c()
    dn = F7.intersection(box(0.0, 0.0, 3.0, JO[1]))
    end = Point(JO).buffer(R_LUG_END, 48)
    p = unary_union([dn, end]).buffer(0.001).buffer(-0.001)
    return p.difference(Point(HOLE[:2]).buffer(HOLE[2], 32))
# planes (y): arm = YARM (r7 fin planes); clevis lugs 6 mm, 1 mm clear of the arm on both sides
LUGY = [((5.239, 5.245), (5.261, 5.267)), ((5.693, 5.699), (5.715, 5.721))]
if __name__ == '__main__':
    a = arm_poly(); l = lug_poly()
    print('arm', a.geom_type, a.is_valid, np.round(a.bounds, 4), 'area cm2 %.1f' % (a.area * 1e4))
    print('lug', l.geom_type, l.is_valid, np.round(l.bounds, 4), 'area cm2 %.1f' % (l.area * 1e4))
    print('TOP r7 -> r8c:', [(r, a, round(b, 1)) for (r, a), (_, b) in zip(TOP, top8c())])
