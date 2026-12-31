# DO328JET - interior-outside-the-skin check R2 (read-only, background, 2026-10-21). R1 (ray from 30 mm outside each outer face) gave
# false hits through window / door openings. R2: signed distance of every interior vertex to the OUTER skin surface only
# (FUS_Fuselage faces whose normal ray leaves the aircraft = outer faces): nearest outer face, s = (p - q) . n  ->  s > 0.5 mm = outside.
#   candidates: render-enabled meshes named / collected INT_ / CKPT_ / CAB_ (incl. viewport-hidden ones such as INT_EnvOccluder)
#   usage: blender -b <main.blend> --python _poke_check2.py -- <out.json>
import bpy, json, sys, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--')+1]; t0 = time.time()
dg = bpy.context.evaluated_depsgraph_get()
def is_int(o):
    if o.name.startswith(('INT_', 'CKPT_', 'CAB_')): return True
    return any(c.name.startswith(('INT_', 'CKPT', 'CAB_')) for c in o.users_collection)
fu = bpy.data.objects['FUS_Fuselage']; ev = fu.evaluated_get(dg); me = ev.to_mesh(); M = fu.matrix_world; R3 = M.to_3x3()
FV = [M @ v.co for v in me.vertices]; FP = [list(p.vertices) for p in me.polygons]
TF = BVHTree.FromPolygons(FV, FP, all_triangles=False)
OP = []
for p in me.polygons:
    c = M @ p.center; n = (R3 @ p.normal).normalized()
    if TF.ray_cast(c + n*0.0005, n, 12.0)[0] is None: OP.append(list(p.vertices))
ev.to_mesh_clear()
TO = BVHTree.FromPolygons(FV, OP, all_triangles=False)
res = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not is_int(o): continue
    e = o.evaluated_get(dg); m = e.to_mesh(); Mo = o.matrix_world; n_out = 0; worst = 0.0; pts = []
    for v in m.vertices:
        p = Mo @ v.co
        q, nn, fi, d = TO.find_nearest(p, 0.25)
        if q is None: continue
        s = (p - q).dot(nn)
        if s > 0.0005:
            n_out += 1; worst = max(worst, s)
            if len(pts) < 5000: pts.append((p.x, p.y, p.z, s))
    nv = len(m.vertices); e.to_mesh_clear()
    if n_out == 0: continue
    cl = {}
    for x, y, z, s in pts:
        k = (round(x/0.25), round(y/0.25), round(z/0.25)); c = cl.setdefault(k, [0, 0, 0, 0, 0.0])
        c[0] += x; c[1] += y; c[2] += z; c[3] += 1; c[4] = max(c[4], s)
    res[o.name] = {'verts': nv, 'outside': n_out, 'max_mm': round(worst*1000, 1), 'hidden_vp': not o.visible_get(),
                   'clusters': sorted([[round(c[0]/c[3], 2), round(c[1]/c[3], 2), round(c[2]/c[3], 2), c[3], round(c[4]*1000, 1)] for c in cl.values()], key=lambda r: -r[3])[:15]}
json.dump({'outer_faces': len(OP), 'faces': len(FP), 'objects': res, 'sec': round(time.time()-t0, 1)}, open(OUT, 'w'), indent=1)
print('POKE2 done', round(time.time()-t0, 1))
