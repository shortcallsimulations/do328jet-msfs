import bpy, math, numpy as np
from mathutils import Vector
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
SK = Skin(["FUS_BellyFairing"], base_only=True)
prof = []
for sta in (11.2, 11.5, 11.8):
    row = []
    for k in range(0, 90):
        wl = 1.10+0.01*k; h = SK.proj('L', sta, wl)
        if h: row.append((round(wl, 3), round(h[0].x, 4), round(math.degrees(math.atan2(h[1].z, h[1].x)), 1)))
    prof.append((sta, row))
# also the fairing's mesh resolution near there: edge lengths of faces hit
fl = []
for wl in (1.3, 1.6, 1.8):
    hh = SK.bvh.ray_cast(Vector((3, 11.5, wl)), Vector((-1, 0, 0)))
    if hh[0] is not None:
        f = SK.P[hh[2]]; vs = [SK.V[i] for i in f]; fl.append([round((vs[i]-vs[(i+1) % len(vs)]).length, 4) for i in range(len(vs))])
result = {"prof": prof, "facet_edges": fl}
