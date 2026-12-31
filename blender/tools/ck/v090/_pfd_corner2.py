# v0.90 batch B survey 2 (background, main file, nothing saved): per moved vertex of the clipped PFD corners - current / pre_cr position,
# distance outside the nose skin, and the largest restore fraction t (cur -> pre) that keeps the vertex >= 1.5 mm inside the skin.
import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; R = {}
with D.libraries.load(r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend", link=False) as (s, d):
    d.meshes = [D.objects['CKPT_DU_PFD_L_Bezel'].data.name]
pm = d.meshes[0]
dg = bpy.context.evaluated_depsgraph_get()
o = D.objects['FUS_Fuselage']; oe = o.evaluated_get(dg); me = oe.to_mesh()
SK = BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False); oe.to_mesh_clear()
def outside(p):
    loc, n, fi, dist = SK.find_nearest(p, 0.08)
    if loc is None: return -1.0
    c = Vector((0.0, p.y, 2.55)); outn = n if n.dot(loc - c) > 0 else -n
    return (p - loc).dot(outn)
b = D.objects['CKPT_DU_PFD_L_Bezel']; mw = b.matrix_world; rows = []
for i, (a, q) in enumerate(zip(b.data.vertices, pm.vertices)):
    if (a.co - q.co).length < 1e-5: continue
    pc, pp = mw @ a.co, mw @ q.co
    lo, hi = 0.0, 1.0
    if outside(pp) <= -0.0015: t = 1.0
    else:
        for _ in range(30):
            mid = (lo + hi) / 2
            if outside(pc.lerp(pp, mid)) <= -0.0015: lo = mid
            else: hi = mid
        t = lo
    rows.append(dict(i=i, cur=[round(c, 4) for c in pc], pre=[round(c, 4) for c in pp], out_pre_mm=round(outside(pp) * 1000, 2), out_cur_mm=round(outside(pc) * 1000, 2), t=round(t, 3)))
json.dump(rows, open(out, 'w'), indent=0)
print('PFDCORNER2_DONE', len(rows))
