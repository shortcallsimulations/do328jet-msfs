# Exterior pass step 1 check: which parts poke into the skin (between its outer and inner surface) with today's FUS_Body vs FUSQ_Barrel.
# Vertex inside the skin solid = behind the nearest skin face (within 5 cm).  Only vertices in the barrel range.  Writes _chk_barrel.json.
import bpy, json, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); Y0, Y1 = 4.90, 16.43
dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
TN = tree(bpy.data.objects['FUSQ_Barrel']); TO = tree(bpy.data.objects['FUS_Body'])
def depth(T, p):
    loc, n, i, d = T.find_nearest(p, 0.05)
    return d if (loc is not None and (p-loc).dot(n) < -2e-4) else 0.0
COLLS = ('EXT_Doors', 'EXT_Glass', 'EXT_Fuselage', 'EXT_Details', 'INT_Sidewall', 'INT_Cabin', 'INT_Baggage', 'INT_Overhead', 'INT_Furnishing',
         'INT_Galley', 'INT_Lav', 'INT_Seats', 'EXT_MLG_L', 'EXT_MLG_R', 'EXT_Bays', 'BAKE_Panels', 'EXT_Wing', 'INT_FCDoor')
rows = {}
for cn in COLLS:
    c = bpy.data.collections.get(cn)
    if not c: continue
    for o in c.all_objects:
        if o.type != 'MESH' or o.name in ('FUS_Body',) or o.name.startswith('FUSQ'): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
        P = [M @ v.co for v in me.vertices]; oe.to_mesh_clear()
        P = [p for p in P if Y0+0.002 < p.y < Y1-0.002]
        if not P: continue
        do = [depth(TO, p) for p in P]; dn = [depth(TN, p) for p in P]
        no = sum(1 for d in do if d > 0); nn = sum(1 for d in dn if d > 0)
        if no or nn: rows[o.name] = (no, nn, len(P), round(max(do)*1000, 1), round(max(dn)*1000, 1))
worse = {k: v for k, v in rows.items() if v[1] > v[0]}
better = {k: v for k, v in rows.items() if v[1] < v[0]}
same = {k: v for k, v in rows.items() if v[1] == v[0]}
json.dump(dict(worse=worse, better=better, same=same, t=round(time.time()-T0, 1)), open(r"C:\dev\do328jet\blender\_chk_barrel.json", 'w'), indent=1)
result = dict(n_worse=len(worse), n_better=len(better), n_same=len(same), t=round(time.time()-T0, 1))
