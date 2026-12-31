# DO328JET - v0.40 quadrant lever check: poses every build_pedestal v4 lever at its clip keys (anim_pts, as msfs_export 2f RXP) and
# reports overlaps / clearance against the rest of the pedestal and the other levers.  Lever faces closer than MINR to the pivot axis
# (stem inside the slot / boot) are ignored.  exec() from _genrun.make; result = dict.
import bpy, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
LEV = ['CKPT_PED_PWR_L', 'CKPT_PED_PWR_R', 'CKPT_PED_GUST', 'CKPT_PED_PBRAKE', 'CKPT_PED_FLAP', 'CKPT_PED_LDGEMG']
dg = bpy.context.evaluated_depsgraph_get()
def fam(o):
    out = [o]
    for c in o.children: out += fam(c)
    return out
LSET = set()
for n in LEV: LSET |= {x.name for x in fam(bpy.data.objects[n])}
coll = bpy.data.collections['INT_Pedestal']
def all_objs(c):
    out = list(c.objects)
    for ch in c.children: out += all_objs(ch)
    return out
TGT = [o for o in all_objs(coll) if o.type == 'MESH' and o.name not in LSET and o.name != 'CKPT_PED_Markings']
def wmesh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return V, F
TT = {}
for o in TGT:
    V, F = wmesh(o)
    if F: TT[o.name] = (BVHTree.FromPolygons(V, F), Vector([min(v[i] for v in V) for i in range(3)]), Vector([max(v[i] for v in V) for i in range(3)]))
def pw(K, f, j):
    if f <= K[0][0]: return K[0][j]
    for a, b in zip(K[:-1], K[1:]):
        if f <= b[0]: return a[j]+(b[j]-a[j])*(f-a[0])/max(1e-9, b[0]-a[0])
    return K[-1][j]
def keys(o):
    q = list(o['anim_pts']); return [(q[i], q[i+1], q[i+2]) for i in range(0, len(q), 3)]
REST = {n: bpy.data.objects[n].matrix_world.copy() for n in LEV}
def pose(n, f):
    o = bpy.data.objects[n]; K = keys(o)
    o.matrix_world = REST[n] @ Matrix.Rotation(math.radians(pw(K, f, 1)), 4, 'X') @ Matrix.Translation((0.0, 0.0, pw(K, f, 2)))
MINR = {'CKPT_PED_FLAP': 0.1135}
def lever_tree(n):
    o = bpy.data.objects[n]; C = o.matrix_world.translation.copy(); ax = Vector((1, 0, 0)); mr = MINR.get(n, 0.1052+0.0062)
    V = []; F = []
    for x in fam(o):
        v_, f_ = wmesh(x); k = len(V); V += v_; F += [tuple(i+k for i in fc) for fc in f_]
    def r(p): d = p-C; d = d-d.dot(ax)*ax; return d.length
    keep = [r(v) > mr for v in V]
    F = [fc for fc in F if all(keep[i] for i in fc)]
    used = sorted({i for fc in F for i in fc})
    return BVHTree.FromPolygons(V, F), [V[i] for i in used]
def check(n, f, others=()):
    bpy.context.view_layer.update()
    t, pts = lever_tree(n)
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    hits = {}; clr = (9.0, None)
    for tn, (tt, a, b) in TT.items():
        if any(a[i] > hi[i]+0.03 or b[i] < lo[i]-0.03 for i in range(3)): continue
        k = len(t.overlap(tt))
        if k: hits[tn] = k
        for p in pts[::3]:
            r = tt.find_nearest(p, 0.03)
            if r[0] is not None and r[3] < clr[0]: clr = (r[3], tn)
    for m in others:
        tm, pm = lever_tree(m); k = len(t.overlap(tm))
        if k: hits[m] = k
        for p in pts[::3]:
            r = tm.find_nearest(p, 0.03)
            if r[0] is not None and r[3] < clr[0]: clr = (r[3], m)
    return {'f': round(f, 1), 'hits': hits, 'clear_mm': round(clr[0]*1000, 1) if clr[1] else None, 'nearest': clr[1]}
OUT = {}
try:
    for n in ('CKPT_PED_PWR_L', 'CKPT_PED_PWR_R'):
        OUT[n] = [check(n, f, ('CKPT_PED_GUST',)) for f in (0.0, 11.43, 30.0, 62.86, 74.29, 100.0)]
    pose('CKPT_PED_GUST', 100.0)
    OUT['GUST_ON_vs_PWR_IDLE'] = check('CKPT_PED_GUST', 100.0, ('CKPT_PED_PWR_L', 'CKPT_PED_PWR_R'))
    for f in (0.0, 50.0):
        pose('CKPT_PED_GUST', f); OUT.setdefault('CKPT_PED_GUST', []).append(check('CKPT_PED_GUST', f, ('CKPT_PED_PWR_L', 'CKPT_PED_PWR_R')))
    pose('CKPT_PED_GUST', 0.0)
    for f in (100.0,):
        pose('CKPT_PED_PWR_L', f); pose('CKPT_PED_PWR_R', f)
        OUT['GUST_OFF_vs_PWR_TO'] = check('CKPT_PED_GUST', 0.0, ('CKPT_PED_PWR_L', 'CKPT_PED_PWR_R'))
    pose('CKPT_PED_PWR_L', 11.43); pose('CKPT_PED_PWR_R', 11.43)
    for n, fs in (('CKPT_PED_PBRAKE', (0.0, 36.0, 72.0, 82.0, 94.0, 100.0)), ('CKPT_PED_FLAP', (0.0, 33.33, 66.67, 100.0)), ('CKPT_PED_LDGEMG', (0.0, 50.0, 100.0))):
        OUT[n] = []
        for f in fs:
            pose(n, f); OUT[n].append(check(n, f))
        pose(n, 0.0)
finally:
    for n in LEV: bpy.data.objects[n].matrix_world = REST[n]
    bpy.context.view_layer.update()
OUT['clips'] = {n: [list(map(lambda v: round(v, 3), k)) for k in keys(bpy.data.objects[n])] for n in LEV}
OUT['toga'] = {n: [bpy.data.objects[n].parent.name, list(bpy.data.objects[n]['anim_keys'])] for n in ('CKPT_PED_PWR_L_TOGA', 'CKPT_PED_PWR_R_TOGA')}
result = OUT
