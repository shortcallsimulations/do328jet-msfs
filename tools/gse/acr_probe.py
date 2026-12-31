# probe the AC receptacle candidate (background, read only):  blender -b <acr.blend> --python acr_probe.py -- <out json>
import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = sys.argv[sys.argv.index('--') + 1]
O = bpy.data.objects; R = {}
sk = O['FUS_BellyQuad']; M = sk.matrix_world; me = sk.data
bvh = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
for n in ('FUS_AcPwrRecess', 'FUS_AcPwrDoor'):
    o = O[n]; m = o.data; Mw = o.matrix_world
    mats = [x.name for x in m.materials]; cnt = {}
    for p in m.polygons: cnt[mats[p.material_index]] = cnt.get(mats[p.material_index], 0) + 1
    sd = []; nd = []
    for p in m.polygons:
        if p.material_index != 0: continue
        c = Mw @ p.center; loc, nrm, idx, d = bvh.find_nearest(c); sd.append((c - loc).dot(nrm))
        nd.append((Mw.to_3x3() @ p.normal).normalized().dot(nrm))
    R[n] = dict(mats=cnt, hide_render=o.hide_render, cols=[c.name for c in o.users_collection], sd_min=min(sd), sd_max=max(sd),
                n_dot_min=min(nd), n_dot_max=max(nd), npos=sum(1 for x in nd if x > 0), nneg=sum(1 for x in nd if x < 0),
                props={k: str(v)[:80] for k, v in o.items()})
json.dump(R, open(out, 'w'), indent=1); print('ACR_PROBE_DONE')
