# READ-ONLY probe of the r7 candidate: where do the stairs / strut body overlap the door frame?  blender -b <r7.blend> --python r7_probe.py -- <out.json>
import bpy, sys, json
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; O = bpy.data.objects
def tri(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return V, F, BVHTree.FromPolygons(V, F)
res = {}
for f in list(range(0, 41, 4)) + list(range(36, 52, 1)):
    sc.frame_set(f)
    Vf, Ff, Bf = tri(O['FUS_DoorFrameMain_L'])
    for n in ('DOOR_MainStairs_L', 'DOOR_MainStrutBody_L'):
        V, F, B = tri(O[n]); pr = B.overlap(Bf)
        if pr:
            pts = [[round(c, 3) for c in sum((V[i] for i in F[a]), V[0] * 0) / len(F[a])] for a, b in pr[:6]]
            fpts = [[round(c, 3) for c in sum((Vf[i] for i in Ff[b]), Vf[0] * 0) / len(Ff[b])] for a, b in pr[:6]]
            res['%s f%d' % (n, f)] = {'n': len(pr), 'obj_tris': pts, 'frame_tris': fpts}
json.dump(res, open(OUT, 'w'), indent=1); print('R7_PROBE_DONE')
