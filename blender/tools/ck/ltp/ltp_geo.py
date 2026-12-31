# DO328JET console-light pocket (ltp) - geometry core, shared by the live analysis and the background builder.
# the author 2026-10-22 (sketch): the console light sits in a POCKET set into the side-wall panel: a sharp square lip on top with the lamp
# tucked under it, a straight back wall, a short flat floor, then a gentle slope back out into the wall face ("That sounds perfect").
# Mouth = the r7c scoop outline (TMJ p25 camera) minus the cup-holder opening where the two overlap.  Depth D along the wall normal.
import math, json
import numpy as np
SC_ZT = 2.704
SCOOP = [(3.852, SC_ZT), (3.870, SC_ZT), (3.890, SC_ZT), (3.906, SC_ZT), (3.915, 2.7015), (3.918, 2.696), (3.916, 2.688), (3.910, 2.679),
         (3.898, 2.670), (3.880, 2.661), (3.860, 2.653), (3.840, 2.646), (3.822, 2.640), (3.814, 2.638)]
SCOOP = SCOOP + [(3.814 + (3.852 - 3.814) * t, 2.638 + (SC_ZT - 2.638) * t) for t in (0.2, 0.4, 0.6, 0.8)]
BOT = sorted(SCOOP[7:14])                                   # bottom edge (3.814 .. 3.910), tangent run-out
def rrect(y0, y1, z0, z1, rt, rb, seg=6):
    pts = []
    for (cy, cz, r, a0) in ((y1 - rb, z0 + rb, rb, -90), (y1 - rt, z1 - rt, rt, 0), (y0 + rt, z1 - rt, rt, 90), (y0 + rb, z0 + rb, rb, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts
CUP = rrect(3.886, 4.105, 2.491, 2.695, 0.058, 0.022, 8)
CUP_C, CUP_R = (3.886 + 0.058, 2.695 - 0.058), 0.058          # the cup opening's top-forward corner arc
def cup_arc_z(y): return CUP_C[1] + math.sqrt(max(CUP_R ** 2 - (y - CUP_C[0]) ** 2, 0.0))
def segd(p, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]; t = max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ez) / (ex * ex + ez * ez)))
    return math.hypot(p[0] - a[0] - t * ex, p[1] - a[1] - t * ez)
def seg_near(p, poly):
    best = (1e9, -1)
    for i in range(len(poly)):
        d = segd(p, poly[i], poly[(i + 1) % len(poly)])
        if d < best[0]: best = (d, i)
    return best
def dpoly(p, poly): return seg_near(p, poly)[0]
def inpoly(p, poly):
    c = False; n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]): c = not c
    return c
# ---------------------------------------------------------------- the wall face (exactly what swd_build_r7 built the panel from)
class Face:
    def __init__(self, grid_json):
        GR = json.load(open(grid_json)); self.GX = np.array(GR['X']); self.GXF = np.array(GR['XF']); self.Y0, self.Z0, self.H = GR['Y0'], GR['Z0'], GR['H']
    def _bil(self, G, y, z):
        fy = (y - self.Y0) / self.H; fz = (z - self.Z0) / self.H
        i = min(max(int(math.floor(fy)), 0), G.shape[0] - 2); j = min(max(int(math.floor(fz)), 0), G.shape[1] - 2)
        ty = min(max(fy - i, 0.0), 1.0); tz = min(max(fz - j, 0.0), 1.0)
        return float(G[i, j] * (1 - ty) * (1 - tz) + G[i + 1, j] * ty * (1 - tz) + G[i, j + 1] * (1 - ty) * tz + G[i + 1, j + 1] * ty * tz)
    def FX(self, y, z): return min(self._bil(self.GXF, y, z) - 0.040, self._bil(self.GX, y, z) - 0.001)     # y > 3.47: panel 40 mm proud
    def N(self, y, z):                              # unit normal INTO the wall (+x side for LH coords)
        e = 0.004; gy = (self.FX(y + e, z) - self.FX(y - e, z)) / (2 * e); gz = (self.FX(y, z + e) - self.FX(y, z - e)) / (2 * e)
        n = np.array([1.0, -gy, -gz]); return n / np.linalg.norm(n)
# ---------------------------------------------------------------- the pocket section (the author's sketch, proportions measured off it)
PRM = dict(D=0.025, TB=0.54, FF=0.55, PEXP=2.0)
def zbot(y):
    """effective bottom of the mouth at station y: the scoop's bottom edge, or the cup opening's arc where that runs higher"""
    y = min(max(y, BOT[0][0]), 3.9155)
    zb = float(np.interp(y, [p[0] for p in BOT], [p[1] for p in BOT])) if y <= BOT[-1][0] else None
    if y >= 3.8955: zc = cup_arc_z(y); zb = zc if zb is None else max(zb, zc)
    if zb is None: zb = cup_arc_z(y)
    return zb
def depth(y, z, upper):
    """depth into the wall of the pocket surface at (y, z); upper=True -> back wall (above the floor step)"""
    D, TB, FF, PE = PRM['D'], PRM['TB'], PRM['FF'], PRM['PEXP']
    H = SC_ZT - zbot(y); t = (SC_ZT - z) / max(H, 1e-4)
    if upper: return D
    u = min(max((t - TB) / (1 - TB), 0.0), 1.0); return FF * D * (1 - u) ** PE
def zstep(y): return SC_ZT - PRM['TB'] * (SC_ZT - zbot(y))
