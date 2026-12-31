# live debug of ltp_build2's patch polygon (no changes to the scene)
import bpy, bmesh, math, json
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, intersect_line_line_2d
T = r"C:\dev\do328jet\blender\tools\ck\ltp\\"
g = {'bmesh': bmesh, 'np': np, 'math': math}
for f in ('ltp_geo.py', 'ltp_cut.py', 'ltp_geo2.py'): exec(open(T + f, encoding='utf-8').read(), g)
globals().update(g)
F = Face(r"C:\dev\do328jet\blender\tools\ck\swd\swd_grid.json")
def area2(poly): return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly)))
s = 1; o = bpy.data.objects['CKPT_SidePanel_L']
bm = bmesh.new(); bm.from_mesh(o.data)
dele, sv, be = cut_scoop(bm, s, F)
def in_u(v):
    p = (v.co.y, v.co.z)
    if not (3.74 < p[0] < 3.95 and 2.60 < p[1] < 2.74): return False
    return inpoly(p, OLD) or dpoly(p, OLD) < 0.001 or inpoly(p, NEW) or dpoly(p, NEW) < 0.010
def keep_v(v):                                     # vertices that pin a face: off the face (strips / ledges), on the cup or alcove ring
    p = (v.co.y, v.co.z)
    return abs(s * v.co.x - F.FX(p[0], p[1])) > 0.001 or dpoly(p, CUP) < 0.0003 or dpoly(p, ALC) < 0.0005
dele2 = [f for f in bm.faces if any(in_u(v) for v in f.verts) and not any(keep_v(v) for v in f.verts)]
bmesh.ops.delete(bm, geom=dele2, context='FACES')
loose = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
def region_v(v): return 3.70 < v.co.y < 4.20 and 2.45 < v.co.z < 2.75
bnd = [e for e in bm.edges if len(e.link_faces) == 1 and all(region_v(v) for v in e.verts)]
jv = {v for e in bnd for v in e.verts if dpoly((v.co.y, v.co.z), OLD) < 0.00005 and dpoly((v.co.y, v.co.z), CUP) < 0.00005}
J1v = min(jv, key=lambda v: v.co.y); J2v = max(jv, key=lambda v: v.co.y)
loop, closed, adj = loop_from(bm, [e for e in bnd if J1v in e.verts], region_v)
n = len(loop); j1, j2 = loop.index(J1v), loop.index(J2v)
arcA = [loop[(j1 + k) % n] for k in range((j2 - j1) % n + 1)]; arcB = [loop[(j1 - k) % n] for k in range((j1 - j2) % n + 1)]
def cupfrac(ch): return sum(1 for v in ch[1:-1] if dpoly((v.co.y, v.co.z), CUP) < 0.0004) / max(1, len(ch) - 2)
CV = arcA if cupfrac(arcA) < cupfrac(arcB) else arcB
yA, yB = J2v.co.y, J1v.co.y; na = max(2, int(abs(yA - yB) / 0.004))
arc = [(yA + (yB - yA) * k / na, cup_arc_z(yA + (yB - yA) * k / na) - 0.0008) for k in range(1, na)]
O2 = [(v.co.y, v.co.z) for v in CV] + arc
MOUTH = resample(NEW, 0.004)
def segs(P): return [(P[i], P[(i + 1) % len(P)], i) for i in range(len(P))]
X = []
SO = segs(O2); SM = segs(MOUTH)
for i, (a, b, ia) in enumerate(SO):
    for (c, d, ic) in SO[i + 2:]:
        if ia == 0 and ic == len(O2) - 1: continue
        r = intersect_line_line_2d(Vector(a), Vector(b), Vector(c), Vector(d))
        if r: X.append(('OO', ia, ic, [round(r[0], 4), round(r[1], 4)]))
    for (c, d, ic) in SM:
        r = intersect_line_line_2d(Vector(a), Vector(b), Vector(c), Vector(d))
        if r: X.append(('OM', ia, ic, [round(r[0], 4), round(r[1], 4)]))
dup = []
for i in range(len(O2)):
    for j in range(i + 1, len(O2)):
        if abs(O2[i][0] - O2[j][0]) < 1e-6 and abs(O2[i][1] - O2[j][1]) < 1e-6: dup.append((i, j))
result = {'n_dele2': len(dele2), 'loop': n, 'closed': closed, 'chain': len(CV), 'cupfracs': [round(cupfrac(arcA), 3), round(cupfrac(arcB), 3)], 'arc': len(arc), 'O2_area': area2(O2),
          'X': X[:20], 'dup': dup[:10], 'O2_sample': [[round(c, 4) for c in p] for p in O2[:: max(1, len(O2) // 40)]], 'deg': {k: sum(1 for w in adj.values() if len(w) == k) for k in (1, 2, 3, 4)}}
bm.free()
