# flap-track photo registration data (frame 0, world): RH window outlines on the skin, service door outline, canoe tris, wing lower tris
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def wtris(o):
    oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world; m.calc_loop_triangles()
    co = np.array([(mw @ v.co)[:] for v in m.vertices]); V = np.array([t.vertices[:] for t in m.loop_triangles]); oe.to_mesh_clear()
    return co[V]
fus = bpy.data.objects['FUS_Fuselage']; FT = wtris(fus)
Tf = BVHTree.FromPolygons([Vector(p) for t in FT for p in t], [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(FT))])
out = {}
for k in range(5, 10):
    o = bpy.data.objects['CUTC_Win_R%02d' % k]; mw = o.matrix_world
    vs = [mw @ v.co for v in o.data.vertices]; xm = min(v.x for v in vs)
    ring = sorted([v for v in vs if abs(v.x - xm) < 1e-4], key=lambda v: 0)
    # order ring by angle about its centre in the (y,z) plane
    cy = sum(v.y for v in ring) / len(ring); cz = sum(v.z for v in ring) / len(ring)
    import math
    ring.sort(key=lambda v: math.atan2(v.z - cz, v.y - cy))
    pts = []
    for v in ring:
        loc, n, i, d = Tf.ray_cast(Vector((-2.0, v.y, v.z)), Vector((1, 0, 0)), 3.0)
        if loc is not None: pts.append(loc[:])
    out['win_R%02d' % k] = np.array(pts)
# service door outer boundary
o = bpy.data.objects['DOOR_Service_R']; mw = o.matrix_world
mats = [s.material.name if s.material else None for s in o.material_slots]; di = mats.index('M_Door')
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
outer = {f for f in bm.faces if f.material_index == di and f.normal.x < -0.5}
E = [[e.verts[0].co[:], e.verts[1].co[:]] for e in bm.edges if sum(1 for f in e.link_faces if f in outer) == 1]
bm.free(); out['door_edges'] = np.array(E)
out['canoe'] = np.concatenate([wtris(bpy.data.objects[n]) for n in ('WING_FlapCanoeFwd_In_R', 'WING_FlapCanoeAft_In_R')])
for n in ('WING_Flap_R',):
    if n in bpy.data.objects: out['flap'] = wtris(bpy.data.objects[n])
# fuselage + wing for occlusion/silhouette context (only tris near the region)
W = [o for o in bpy.data.objects if o.type == 'MESH' and o.name in ('WING_Wing', 'WING_Main', 'FUS_TopFairing', 'FUS_DorsalQuad')]
out['ctx_names'] = np.array([o.name for o in W])
np.savez_compressed(OUT, **out)
print('FT', {k: (v.shape if hasattr(v, 'shape') else v) for k, v in out.items()})
