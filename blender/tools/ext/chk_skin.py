# Exterior pass check: vertices of the listed objects that lie inside the skin solid (ray parity, two directions must agree), today's
# FUS_Body vs FUSQ_Barrel, in STA range Y_RANGE.  Writes _chk_skin.json: name -> (n_verts, inside_now, inside_new, max depth new mm).
import bpy, json, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); Y0, Y1 = globals().get('Y_RANGE', (2.06, 4.88))
NAMES = globals().get('NAMES')
dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
TN = tree(bpy.data.objects['FUSQ_Barrel']); TO = tree(bpy.data.objects['FUS_Body'])
D1 = Vector((0.0123, 0.0071, 1.0)).normalized(); D2 = Vector((0.7, -0.013, 0.71)).normalized()
def par(T, p, d):
    n = 0; q = p.copy()
    for _ in range(40):
        h = T.ray_cast(q, d, 10.0)
        if h[0] is None: break
        n += 1; q = h[0]+d*1e-5
    return n % 2 == 1
def inside(T, p): return par(T, p, D1) and par(T, p, D2)
out = {}
objs = [bpy.data.objects[n] for n in NAMES if bpy.data.objects.get(n)] if NAMES else []
for o in objs:
    if o.type != 'MESH': continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    P = [M @ v.co for v in me.vertices]; oe.to_mesh_clear()
    P = [p for p in P if Y0 < p.y < Y1]
    if not P: continue
    io = [p for p in P if inside(TO, p)]; ins = [p for p in P if inside(TN, p)]
    dn = max((TN.find_nearest(p)[3] for p in ins), default=0.0)
    out[o.name] = (len(P), len(io), len(ins), round(dn*1000, 2))
json.dump(dict(rows=out, t=round(time.time()-T0, 1)), open(r"C:\dev\do328jet\blender\_chk_skin.json", 'w'), indent=1)
result = dict(n=len(out), t=round(time.time()-T0, 1))
