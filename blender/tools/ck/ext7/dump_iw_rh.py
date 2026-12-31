# ext7: RH registration data for 'inner wing.jpg' (frame 0, world): RH window outlines on the skin (CUTC_Win_Rxx ray-cast onto FUS_Fuselage),
# Type III R hatch outer outline + its window cutter, canoe + flap tris, wing lower tris near the root, wing-body fairing tris
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def wtris(o):
    oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world; m.calc_loop_triangles()
    co = np.array([(mw @ v.co)[:] for v in m.vertices]); V = np.array([t.vertices[:] for t in m.loop_triangles]); oe.to_mesh_clear()
    return co[V] if len(V) else np.zeros((0, 3, 3))
fus = bpy.data.objects['FUS_Fuselage']; FT = wtris(fus)
Tf = BVHTree.FromPolygons([Vector(p) for t in FT for p in t], [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(FT))])
out = {}
names = sorted(o.name for o in bpy.data.objects if o.name.startswith('CUTC_Win_R') or o.name.startswith('CUTC_Win_L'))
out['cutters'] = np.array(names)
for n in names:
    o = bpy.data.objects[n]; mw = o.matrix_world; vs = [mw @ v.co for v in o.data.vertices]
    sgn = 1 if sum(v.x for v in vs) > 0 else -1
    xm = max(v.x * sgn for v in vs); ring = [v for v in vs if abs(v.x * sgn - xm) < 1e-4]
    cy = sum(v.y for v in ring) / len(ring); cz = sum(v.z for v in ring) / len(ring)
    ring.sort(key=lambda v: math.atan2(v.z - cz, v.y - cy))
    pts = []
    for v in ring:
        loc, nn, i, d = Tf.ray_cast(Vector((2.0 * sgn, v.y, v.z)), Vector((-sgn, 0, 0)), 3.0)
        if loc is not None: pts.append(loc[:])
    out['win_' + n[9:]] = np.array(pts)
for hn in ('HATCH_TypeIII_R', 'HATCH_TypeIII_L'):
    o = bpy.data.objects[hn]; mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    sgn = 1 if hn.endswith('L') else -1
    outer = {f for f in bm.faces if f.normal.x * sgn > 0.5}
    E = [[e.verts[0].co[:], e.verts[1].co[:]] for e in bm.edges if sum(1 for f in e.link_faces if f in outer) == 1]
    bm.free(); out['hatch_' + hn[-1]] = np.array(E)
for n in ('WING_FlapCanoeFwd_In_R', 'WING_FlapCanoeAft_In_R', 'WING_Flap_R', 'FUS_DorsalQuad', 'FUS_BellyQuad'):
    if n in bpy.data.objects: out['tris_' + n] = wtris(bpy.data.objects[n])
wm = wtris(bpy.data.objects['WING_Main']); c = wm.mean(1)
out['tris_WING_Main_root'] = wm[(c[:, 0] < -0.9) & (c[:, 0] > -3.0)]
np.savez_compressed(OUT, **out)
print('DUMP_OK', {k: getattr(v, 'shape', None) for k, v in out.items()})
