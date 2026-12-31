# DO328JET nose 'dip' check (the author 10-21, Painter screenshot: "can you check out that dip right in front of the windshield? Is that
# accurate?").  READ-ONLY scan of the current outer skin (FUS_Fuselage + FUS_Radome, evaluated, world) and the cockpit glass:
#   top[BL]   : first hit of a ray straight down at (BL, STA) -> (WL, n_z, which)   which: 'skin' | 'glass'
#   rad[deg]  : first hit of a ray from outside towards the section axis at polar angle deg (0 = crown, 90 = LH side) -> (r, n_r)
#   axis      : zc(STA) = mid of the crown / keel hits at BL 0
# Run in the live Blender (exec, ~1-2 s, no writes except OUT):  g = {}; exec(open(p, encoding='utf-8').read(), g)
import bpy, bmesh, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_nd_scan.json"
dg = bpy.context.evaluated_depsgraph_get()
def bvh_of(names):
    bm = bmesh.new()
    for n in names:
        o = bpy.data.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh()
        t = bmesh.new(); t.from_mesh(me); t.transform(o.matrix_world)
        tmp = bpy.data.meshes.new('_nd_tmp'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp); oe.to_mesh_clear()
    return BVHTree.FromBMesh(bm), bm
SK, bms = bvh_of(['FUS_Fuselage', 'FUS_Radome'])
GL, bmg = bvh_of(['GLASS_Cockpit'])
ys = [round(1.45 + 0.0025 * i, 5) for i in range(int((3.70 - 1.45) / 0.0025) + 1)]
def first(origin, d):
    a = SK.ray_cast(origin, d); b = GL.ray_cast(origin, d)
    if a[0] is None and b[0] is None: return None
    if b[0] is not None and (a[0] is None or b[3] < a[3]): return (b[0], b[1], 'glass')
    return (a[0], a[1], 'skin')
top = {}
for i in range(0, 21):
    x = round(0.05 * i, 3); row = []
    for y in ys:
        h = first(Vector((x, y, 6.0)), Vector((0, 0, -1)))
        row.append(None if h is None else [round(h[0].z, 5), round(h[1].z, 4), h[2]])
    top['%.2f' % x] = row
axis = []
for y in ys:
    a = SK.ray_cast(Vector((0, y, 6.0)), Vector((0, 0, -1))); b = SK.ray_cast(Vector((0, y, -3.0)), Vector((0, 0, 1)))
    axis.append(None if (a[0] is None or b[0] is None) else round(0.5 * (a[0].z + b[0].z), 5))
rad = {}
for deg in range(0, 95, 5):
    th = math.radians(deg); row = []
    for y, zc in zip(ys, axis):
        if zc is None: row.append(None); continue
        d = Vector((math.sin(th), 0, math.cos(th))); c = Vector((0, y, zc))
        h = first(c + 4.0 * d, -d)
        row.append(None if h is None else [round((h[0] - c).dot(d), 5), round(h[1].dot(d), 4), h[2]])
    rad[str(deg)] = row
bms.free(); bmg.free()
json.dump({'ys': [ys[0], 0.0025, len(ys)], 'top': top, 'axis': axis, 'rad': rad, 'file': bpy.data.filepath,
           'dirty': bpy.data.is_dirty}, open(OUT, 'w'))
RESULT = {'ok': True, 'n': len(ys)}
