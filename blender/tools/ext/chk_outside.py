# Interior parts that reach OUT of the fuselage (visible from outside when the sim draws the interior with the exterior).
# For every mesh in an INT_* collection overlapping STA Y_RANGE: each vertex p is joined to the fuselage axis point (0, p.y, Z_AXIS); the
# segment's crossings with FUS_Body are counted (the skin is a closed shell: 1 = inside the skin wall, 2+ = outside the aircraft).
# Window openings give 0 crossings (missed, not false alarms).  Writes _chk_outside.json: name -> [n_out, n_wall, max mm beyond the
# outer surface (nearest-point distance)].
import bpy, json, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); Y0, Y1 = globals().get('Y_RANGE', (2.0, 5.2)); ZA = globals().get('Z_AXIS', 2.45)
OUT = r"C:\dev\do328jet\blender\_chk_outside.json"
dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
SK = tree(bpy.data.objects['FUS_Body'])
def crossings(a, b):
    d = b-a; L = d.length
    if L < 1e-9: return 0
    d /= L; n = 0; q = a.copy(); left = L
    for _ in range(12):
        h = SK.ray_cast(q, d, left)
        if h[0] is None: break
        n += 1; step = (h[0]-q).length+1e-5; left -= step; q = h[0]+d*1e-5
        if left <= 0: break
    return n
rows = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not any(c.name.startswith('INT_') for c in o.users_collection): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(p.y for p in bb) < Y0 or min(p.y for p in bb) > Y1: continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
    P = [M @ v.co for v in me.vertices]; oe.to_mesh_clear()
    nout = nwall = 0; dmax = 0.0
    for p in P:
        if not (Y0 < p.y < Y1): continue
        c = crossings(Vector((0.0, p.y, ZA)), p)
        if c >= 2:
            nout += 1; dmax = max(dmax, SK.find_nearest(p)[3])
        elif c == 1: nwall += 1
    if nout or nwall: rows[o.name] = [nout, nwall, round(dmax*1000, 1)]
json.dump(dict(rows=rows, t=round(time.time()-T0, 1)), open(OUT, 'w'), indent=1)
result = dict(n=len(rows), out=sorted([k for k, v in rows.items() if v[0]], key=lambda k: -rows[k][2])[:30], t=round(time.time()-T0, 1))
