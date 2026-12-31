import bpy, math, numpy as np
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
BG = {}; exec(open(SCR+r"\bays_geom.py", encoding="utf-8").read(), BG)
SK = Skin(["FUS_BellyFairing"], base_only=True)
def inside2d(p, poly):
    x, y = p; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c = not c
    return c
out = {}
sh = BG['HYD_OUTLINE']; pts = shape_pts(sh, 64)
for bmax in (1.80, 1.815, 1.825):
    A = [p[0] for p in pts]; B = [p[1] for p in pts]; mg = 0.03; step = 0.006
    a0, a1, b0, b1 = min(A)-mg, max(A)+mg, min(B)-mg, bmax
    U = []; V = []; H = []; ins = []
    for i in range(int((a1-a0)/step)+1):
        for j in range(int((b1-b0)/step)+1):
            a = a0+i*step; b = b0+j*step
            h = SK.proj('L', a, b)
            if h: U.append(a); V.append(b); H.append(h[0].x); ins.append(inside2d((a, b), pts))
    U = np.array(U); V = np.array(V); H = np.array(H); ins = np.array(ins)
    ac, bc = (a0+a1)/2, (b0+b1)/2; sa, sb = (a1-a0)/2, (b1-b0)/2; u = (U-ac)/sa; v = (V-bc)/sb
    res = {}
    for deg in (8, 10, 12):
        ij = [(i, j) for i in range(deg+1) for j in range(deg+1-i)]
        M = np.stack([u**i*v**j for (i, j) in ij], 1); c, *_ = np.linalg.lstsq(M, H, rcond=None); r = M @ c-H
        res[deg] = (round(float(np.sqrt(np.mean(r[ins]**2)))*1000, 3), round(float(np.abs(r[ins]).max())*1000, 3))
    out[str(bmax)] = res
result = out
