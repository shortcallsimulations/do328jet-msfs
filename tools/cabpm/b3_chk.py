# B3 check (background, read only): are the moved placards in front of the new exit panel?  For each face of CAB_ExitTrimL /
# CAB_ExitPlacard_L, sample points on the face and ray-cast inboard->outboard against HATCH_TypeIII_L_InnerPanel.
import bpy, json, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
dg = bpy.context.evaluated_depsgraph_get(); ip = bpy.data.objects['HATCH_TypeIII_L_InnerPanel']
bvh = BVHTree.FromObject(ip, dg); M = ip.matrix_world; Mi = M.inverted()
R = {}
for n in ('CAB_ExitTrimL', 'CAB_ExitPlacard_L'):
    o = bpy.data.objects[n]; mw = o.matrix_world; me = o.data; behind = []; tot = 0; mats = [m.name if m else None for m in me.materials]
    nm = mw.to_3x3().inverted().transposed(); R[n + '_faces'] = {}
    for p in me.polygons:
        vs = [mw @ me.vertices[i].co for i in p.vertices]; c = sum(vs, Vector()) / len(vs)
        nw = (nm @ p.normal).normalized(); k = 'front' if nw.x < -0.5 else ('back' if nw.x > 0.5 else 'side')
        R[n + '_faces'][k] = R[n + '_faces'].get(k, 0) + 1
        if k != 'front': continue
        for q in [c] + [c.lerp(v, 0.9) for v in vs]:
            tot += 1
            o_ = Mi @ (q + Vector((-0.05, 0, 0))); d = (Mi.to_3x3() @ Vector((1, 0, 0))).normalized()
            hit = bvh.ray_cast(o_, d, 0.2)
            if hit[0] is not None:
                hw = M @ hit[0]
                if hw.x < q.x - 1e-5: behind.append((round(q.y, 4), round(q.z, 4), round((q.x - hw.x) * 1000, 2), mats[p.material_index]))
    R[n] = {'samples': tot, 'behind': len(behind), 'worst': sorted(behind, key=lambda t: -t[2])[:12]}
json.dump(R, open(OUT, 'w'), indent=1); print('B3CHK')
