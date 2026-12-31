# v0.90 batch B survey (background, main file, nothing saved): PFD bezel top-outboard corners clipped by cr/jn_clip.py in v0.81 vs the
# pre_cr mesh; for the restored corner: how far it stands outside the nose skin (FUS_Fuselage) / into the glareshield end piece.
import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; R = {}
with D.libraries.load(r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend", link=False) as (s, d):
    d.meshes = [D.objects['CKPT_DU_PFD_L_Bezel'].data.name, D.objects['CKPT_DU_PFD_R_Bezel'].data.name]
pre = {'L': d.meshes[0], 'R': d.meshes[1]}
dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    t = BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False)
    oe.to_mesh_clear(); return t
SK = tree(D.objects['FUS_Fuselage'])
for s in 'LR':
    o = D.objects['CKPT_DU_PFD_%s_Bezel' % s]; me = o.data; pm = pre[s]; mw = o.matrix_world
    r = {'nv': (len(me.vertices), len(pm.vertices))}
    if len(me.vertices) != len(pm.vertices): R[s] = r; continue
    mv = []
    for i, (a, b) in enumerate(zip(me.vertices, pm.vertices)):
        dd = (a.co - b.co).length
        if dd > 1e-5: mv.append((i, dd))
    r['moved'] = len(mv); r['max_mm'] = round(max(d for _, d in mv) * 1000, 2) if mv else 0
    # restored (pre) positions in the current frame: outside the skin?
    pen = []
    for i, _ in mv:
        p = mw @ pm.vertices[i].co
        loc, n, fi, dist = SK.find_nearest(p, 0.05)
        if loc is None: continue
        # outward = away from the cabin centre line at this point (approx): skin normal oriented with +|x| / +z
        c = Vector((0.0, p.y, 2.55)); outn = n if n.dot(loc - c) > 0 else -n
        pen.append(round((p - loc).dot(outn) * 1000, 2))
    r['restored_outside_skin_mm'] = [min(pen), max(pen)] if pen else None
    r['restored_pts'] = [[round(c, 4) for c in (mw @ pm.vertices[i].co)] for i, _ in sorted(mv, key=lambda t: -t[1])[:6]]
    r['current_pts'] = [[round(c, 4) for c in (mw @ me.vertices[i].co)] for i, _ in sorted(mv, key=lambda t: -t[1])[:6]]
    R[s] = r
json.dump(R, open(out, 'w'), indent=1)
print('PFDCORNER_DONE')
