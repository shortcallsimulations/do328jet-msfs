# dump a door's outer-face triangles + outer boundary edges at frame 0 (world coords) -> npz
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; NAME, OUT = argv[0], argv[1]
sc = bpy.context.scene; sc.frame_set(0)
o = bpy.data.objects[NAME]; mw = o.matrix_world.copy()
mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout')
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
acc = Vector()
for f in bm.faces:
    if f.material_index == bi: acc += f.normal * f.calc_area()
ax = acc.normalized()
outer = set(f for f in bm.faces if f.material_index == bi and f.normal.dot(ax) >= 0.5)
tris = []
for f in outer:
    vs = [v.co for v in f.verts]
    for i in range(1, len(vs) - 1): tris.append([vs[0][:], vs[i][:], vs[i + 1][:]])
edges = []
for e in bm.edges:
    k = sum(1 for f in e.link_faces if f in outer)
    if k == 1: edges.append([e.verts[0].co[:], e.verts[1].co[:]])
np.savez_compressed(OUT, tris=np.array(tris), edges=np.array(edges), axis=np.array(ax[:]))
print('DUMP', len(tris), len(edges))
