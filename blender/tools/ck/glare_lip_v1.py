# DO328JET - glareshield outboard ends: the black overhang carried smoothly to the A-pillars (2026-10-16, the author: "We need the black
# glareshield to reach the window pillar ... It's a smooth diagonal line with an overhang").
# v0.75: the black top's overhanging lip (rings k2..k8, ~1.3 cm tall, 10 cm proud of the navy face at |BL| 0.4) shrinks and drops
# towards the tongue (|BL| 0.612: 1 cm proud, lip top 2.871) and outboard of it only a thin strip runs along the windshield base -
# in the rear views the black edge kinks down at the tongue and runs flat to the post.  Photos (blue front: black band ~3.5-4 cm
# tall, top edge a straight line to the pillar; UHQ + the author's line: the edge rises ~2-3 cm above our strip near the tongue): the lip
# keeps its height and depth out to the pillar.  For every ring with |BL| >= BL0 (both sides) the lip is rebuilt parametrically:
#   aft face at STA S(BL), top ZT(BL), bottom ZB(BL) = ZT - H(BL), 6 mm rounded corners (k2..k8); underside k1 forward at ZB;
#   k0 (face bottom / crest under the strip), k9, k10 (front, at the windshield) unchanged; blended in over BL0 .. BL1.
#   Strip rings (outboard of the tongue) get the main rings' materials: lip / top black (M_GS_Top), underside M_GS_Under.
# exec() with optional tables S_T, ZT_T, H_T ([(BL, value)]), BL0, BL1.  Result in GLIP.  Session only - nothing saved.
import bpy, math
from mathutils import Vector
G_ = globals()
BL0 = G_.get('BL0', 0.47); BL1 = G_.get('BL1', 0.53); R6 = G_.get('R6', 0.006)
S_T = G_.get('S_T', [(0.47, 3.480), (0.53, 3.443), (0.58, 3.430), (0.62, 3.425), (0.66, 3.425), (0.70, 3.430), (0.74, 3.445), (0.78, 3.475), (0.81, 3.499)])
ZT_T = G_.get('ZT_T', [(0.47, 2.902), (0.55, 2.896), (0.60, 2.893), (0.66, 2.888), (0.70, 2.884), (0.74, 2.878), (0.78, 2.871), (0.81, 2.869)])
H_T = G_.get('H_T', [(0.47, 0.013), (0.55, 0.030), (0.81, 0.030)])
def pchip(xs, ys):
    n = len(xs); h = [xs[i+1]-xs[i] for i in range(n-1)]; d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [d[0]]
    for i in range(1, n-1):
        if d[i-1]*d[i] <= 0: m.append(0.0)
        else:
            w1 = 2*h[i]+h[i-1]; w2 = h[i]+2*h[i-1]; m.append((w1+w2)/(w1/d[i-1]+w2/d[i]))
    m.append(d[-1])
    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = max(k for k in range(n-1) if xs[k] <= x); t = (x-xs[i])/h[i]
        h00 = 2*t**3-3*t**2+1; h10 = t**3-2*t**2+t; h01 = -2*t**3+3*t**2; h11 = t**3-t**2
        return h00*ys[i]+h10*h[i]*m[i]+h01*ys[i+1]+h11*h[i]*m[i+1]
    return f
fS = pchip([a for a, b in S_T], [b for a, b in S_T]); fZ = pchip([a for a, b in ZT_T], [b for a, b in ZT_T]); fH = pchip([a for a, b in H_T], [b for a, b in H_T])
def ss(a, b, x):
    q = max(0.0, min(1.0, (x-a)/(b-a))); return q*q*(3-2*q)
o = bpy.data.objects['CKPT_Glareshield']; me = o.data; M = o.matrix_world; Mi = M.inverted(); NR = 11; nr = len(me.vertices)//NR
W = [M @ v.co for v in me.vertices]
R = {'rings': []}
UT = 0.612
strip = set()
for ri in range(nr):
    bl = abs(W[ri*NR+4].x)
    if bl < BL0-1e-6: continue
    f = ss(BL0, BL1, bl); S = fS(bl); zt = fZ(bl); zb = zt-fH(bl)
    P = [W[ri*NR+k].copy() for k in range(NR)]; x = P[4].x
    q = {}
    q[2] = (S-R6, zb); q[3] = (S-R6*0.3, zb+R6*0.3); q[4] = (S, zb+R6); q[5] = (S, 0.5*(zt+zb)); q[6] = (S, zt-R6); q[7] = (S-R6*0.3, zt-R6*0.3); q[8] = (S-R6, zt)
    if bl > UT+1e-4:                                                         # strip ring: underside forward to just aft of the crest (k0)
        strip.add(ri); q[1] = (P[0].y+0.002, max(zb, P[0].z+0.001))
    else:
        q[1] = (min(P[1].y, S-0.010), zb)
    for k, (y, z) in q.items():
        tgt = Vector((x, y, z)); new = P[k].lerp(tgt, f); me.vertices[ri*NR+k].co = Mi @ new
    R['rings'].append((ri, round(bl, 3), round(S, 3), round(zt, 4), round(zb, 4), round(f, 2)))
# materials: strip rings like the main rings (k0, k1 underside dark, k2..k8 lip / top black, k9, k10 front underside)
mn = [m.name for m in me.materials]
for nm in ('M_GS_Top', 'M_GS_Under'):
    if nm not in mn: me.materials.append(bpy.data.materials[nm]); mn.append(nm)
iT = mn.index('M_GS_Top'); iU = mn.index('M_GS_Under'); nch = 0
for p in me.polygons:
    vs = list(p.vertices); ris = {v//NR for v in vs}; ri = min(ris)
    if not (ris & strip): continue
    ks = sorted({v % NR for v in vs})
    if len(ris) == 1: mi = iT                                                # end cap
    else:
        k = 10 if ks == [0, 10] else ks[0]
        mi = iT if 2 <= k <= 8 else iU
    if p.material_index != mi: p.material_index = mi; nch += 1
me.update()
R['strip_rings'] = sorted(strip); R['faces_rematerialled'] = nch
GLIP = R
