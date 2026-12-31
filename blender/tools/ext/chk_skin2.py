# Exterior pass check (step 2+): every mesh with vertices within 30 mm of the skin in STA range Y_RANGE - how many of its vertices lie
# inside the skin solid (between outer and inner surface; ray parity, two directions must agree) with today's FUS_Body vs FUSQ_Barrel,
# and the deepest one in the new skin (mm).  Writes _chk_skin2.json: rows name -> (n_near, inside_now, inside_new, max depth new mm),
# only objects where something is inside either skin.
import bpy, json, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); Y0, Y1 = globals().get('Y_RANGE', (2.06, 4.88)); OUT = r"C:\dev\do328jet\blender\_chk_skin2.json"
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
SKIP = ('CUT', 'BAKE_', 'REF_', 'BP_', 'FUSQ', 'CUTN', 'CUTA')
rows = {}; nobj = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name == 'FUS_Body' or o.name.startswith(SKIP): continue
    if any(c.name.startswith(('CUT', 'QUAD_', 'REF', 'BP')) for c in o.users_collection): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(p.y for p in bb) < Y0 or min(p.y for p in bb) > Y1: continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    P = [M @ v.co for v in me.vertices]; oe.to_mesh_clear()
    P = [p for p in P if Y0 < p.y < Y1]
    near = [p for p in P if TN.find_nearest(p, 0.03)[0] is not None or TO.find_nearest(p, 0.03)[0] is not None]
    if not near: continue
    nobj += 1
    io = [p for p in near if inside(TO, p)]; ins = [p for p in near if inside(TN, p)]
    if io or ins:
        dn = max((TN.find_nearest(p)[3] for p in ins), default=0.0)
        rows[o.name] = (len(near), len(io), len(ins), round(dn*1000, 2))
json.dump(dict(rows=rows, nobj=nobj, t=round(time.time()-T0, 1)), open(OUT, 'w'), indent=1)
result = dict(n=len(rows), nobj=nobj, t=round(time.time()-T0, 1))
