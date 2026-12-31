# test: local-frame height-field fit of the fairing skin over the bay outlines (residuals only)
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
for name, view, sh in (("HydA", 'L', BG['HYD_OUTLINE']), ("O2Door", 'R', BG['O2_DOOR'])):
    pts = shape_pts(sh, 64); A = [p[0] for p in pts]; B = [p[1] for p in pts]; mg = 0.03; step = 0.006
    a0, a1, b0, b1 = min(A)-mg, max(A)+mg, min(B)-mg, max(B)+mg
    P = []; N = []; ins = []
    for i in range(int((a1-a0)/step)+1):
        for j in range(int((b1-b0)/step)+1):
            a = a0+i*step; b = b0+j*step; h = SK.proj(view, a, b)
            if h: P.append(h[0]); N.append(h[1]); ins.append(inside2d((a, b), pts))
    ins = np.array(ins); Pn = np.array([tuple(p) for p in P]); Nn = np.array([tuple(n) for n in N])
    n0 = Nn[ins].mean(0); n0 /= np.linalg.norm(n0); e1 = np.array([0, 1.0, 0]); e1 = e1-n0*e1.dot(n0); e1 /= np.linalg.norm(e1); e2 = np.cross(n0, e1)
    c0 = Pn[ins].mean(0); Q = Pn-c0; u = Q @ e1; v = Q @ e2; hh = Q @ n0
    su, sv = np.abs(u).max(), np.abs(v).max(); U = u/su; V = v/sv
    res = {}
    for deg in (4, 6, 8, 10):
        ij = [(i, j) for i in range(deg+1) for j in range(deg+1-i)]
        M = np.stack([U**i*V**j for (i, j) in ij], 1); c, *_ = np.linalg.lstsq(M, hh, rcond=None); r = M @ c-hh
        res[deg] = (round(float(np.sqrt(np.mean(r[ins]**2)))*1000, 3), round(float(np.abs(r[ins]).max())*1000, 3))
    # where are the big residuals (deg 8)?
    deg = 8; ij = [(i, j) for i in range(deg+1) for j in range(deg+1-i)]
    M = np.stack([U**i*V**j for (i, j) in ij], 1); c, *_ = np.linalg.lstsq(M, hh, rcond=None); r = M @ c-hh
    k = np.argsort(-np.abs(r*ins))[:6]
    out[name] = dict(n=int(ins.sum()), hrange=[round(float(hh.min()), 3), round(float(hh.max()), 3)], fits=res,
                     worst=[[round(float(x), 3) for x in Pn[i]]+[round(float(r[i])*1000, 2)] for i in k],
                     ndot_min=round(float((Nn[ins] @ n0).min()), 3))
result = out
