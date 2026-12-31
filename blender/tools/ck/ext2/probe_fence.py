import bpy, bmesh, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
bpy.context.scene.frame_set(0)
o = bpy.data.objects['DOOR_HydA_L']; mw = o.matrix_world.copy(); mats = [s.material.name if s.material else None for s in o.material_slots]
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
vi = mats.index('M_InletDark'); ei = mats.index('M_DoorEdge'); bi = mats.index('M_Blockout')
vent = [f for f in bm.faces if f.material_index == vi]
vw = [v.co for f in vent for v in f.verts]
lo = Vector((min(p.x for p in vw), min(p.y for p in vw), min(p.z for p in vw))) - Vector((0.008,) * 3)
hi = Vector((max(p.x for p in vw), max(p.y for p in vw), max(p.z for p in vw))) + Vector((0.008,) * 3)
fence = [f for f in bm.faces if f.material_index == ei and all(lo[i] <= f.calc_center_median()[i] <= hi[i] for i in range(3))]
acc = Vector()
for f in bm.faces:
    if f.material_index == bi: acc += f.normal * f.calc_area()
ax = acc.normalized()
outer = [f for f in bm.faces if f.material_index == bi and f.normal.dot(ax) >= 0.5]
T = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in outer])
fv = {v for f in fence for v in f.verts}
H = []
for v in fv:
    loc, n, i, d = T.find_nearest(v.co); s = (v.co - loc).dot(n); H.append(round(s * 1000, 2))
nb = {}
for f in fence:
    for e in f.edges:
        for g in e.link_faces:
            if g not in fence: nb[mats[g.material_index]] = nb.get(mats[g.material_index], 0) + 1
fset = set(fence)
shared_vent = sum(1 for f in fence for e in f.edges for g in e.link_faces if g.material_index == vi)
json.dump({'n_fence': len(fence), 'n_verts': len(fv), 'height_mm_minmax': [min(H), max(H)], 'heights_sorted': sorted(H)[:10] + sorted(H)[-10:],
           'neighbour_mats': nb, 'shared_with_vent_edges': shared_vent,
           'fence_normals': sorted({tuple(round(c, 1) for c in f.normal) for f in fence})[:12],
           'fence_sta': [round(min(v.co.y for v in fv), 3), round(max(v.co.y for v in fv), 3)], 'fence_wl': [round(min(v.co.z for v in fv), 3), round(max(v.co.z for v in fv), 3)]},
          open(REP, 'w'), indent=1)
