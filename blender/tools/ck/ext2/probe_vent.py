import bpy, bmesh, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
bpy.context.scene.frame_set(0)
o = bpy.data.objects['DOOR_HydA_L']; mw = o.matrix_world.copy()
mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout'); vi = mats.index('M_InletDark')
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
acc = Vector()
for f in bm.faces:
    if f.material_index == bi: acc += f.normal * f.calc_area()
ax = acc.normalized()
outer = [f for f in bm.faces if f.material_index == bi and f.normal.dot(ax) >= 0.5]
verts = [v.co.copy() for v in bm.verts]
To = BVHTree.FromPolygons(verts, [[v.index for v in f.verts] for f in outer])
H = {}
for f in bm.faces:
    if f.material_index != vi: continue
    dt = f.normal.dot(ax); cls = 'out' if dt >= 0.5 else ('in' if dt <= -0.5 else 'edge')
    d = To.find_nearest(f.calc_center_median())[3] * 1000
    b = '<2' if d < 2 else '<5' if d < 5 else '<10' if d < 10 else '<20' if d < 20 else '>=20'
    H.setdefault(cls, {}); H[cls][b] = H[cls].get(b, 0) + 1
# vent verts shared with outer faces (rim)
outer_set = set(outer); rim = sum(1 for v in bm.verts if any(f.material_index == vi for f in v.link_faces) and any(f in outer_set for f in v.link_faces))
# boundary of vent region: edges between vent and non-vent faces
bnd = sum(1 for e in bm.edges if len({f.material_index == vi for f in e.link_faces}) == 2)
nonman = sum(1 for e in bm.edges if len(e.link_faces) != 2)
json.dump({'hist': H, 'rim_verts': rim, 'vent_boundary_edges': bnd, 'nonmanifold_edges': nonman, 'axis': list(ax)}, open(REP, 'w'), indent=1)
