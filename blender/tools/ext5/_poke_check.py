# DO328JET - interior-through-skin check (read-only, background, 2026-10-21): which render-enabled interior objects (INT_ / CKPT_ / CAB_
# names or collections, incl. viewport-hidden ones such as INT_EnvOccluder) show through or sit inside the FUS_Fuselage skin.
#   samples = outer-skin faces of FUS_Fuselage (face normal ray does not hit the fuselage again within 12 m)
#   per sample: ray from 30 mm outside along -n into the interior objects:   proud  = hit before the outer skin surface (visible outside)
#                                                                              in_skin = hit within the 20 mm skin (between outer and inner face)
#   usage: blender -b <main.blend> --python _poke_check.py -- <out.json>
import bpy, json, sys, time, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--')+1]; t0 = time.time()
dg = bpy.context.evaluated_depsgraph_get()
def is_int(o):
    if o.name.startswith(('INT_', 'CKPT_', 'CAB_')): return True
    return any(c.name.startswith(('INT_', 'CKPT', 'CAB_')) for c in o.users_collection)
cands = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and is_int(o)]
V = []; P = []; owner = []
for k, o in enumerate(cands):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world; b = len(V)
    V += [M @ v.co for v in me.vertices]
    for p in me.polygons: P.append([b+i for i in p.vertices]); owner.append(k)
    ev.to_mesh_clear()
TI = BVHTree.FromPolygons(V, P, all_triangles=False)
fu = bpy.data.objects['FUS_Fuselage']; ev = fu.evaluated_get(dg); me = ev.to_mesh(); M = fu.matrix_world; R3 = M.to_3x3()
FV = [M @ v.co for v in me.vertices]; FP = [list(p.vertices) for p in me.polygons]
TF = BVHTree.FromPolygons(FV, FP, all_triangles=False)
stats = {}; nout = 0
for p in me.polygons:
    c = M @ p.center; n = (R3 @ p.normal).normalized()
    if TF.ray_cast(c + n*0.0005, n, 12.0)[0] is not None: continue          # inner face (or a self-shadowed concavity)
    nout += 1
    loc, nrm, fi, d = TI.ray_cast(c + n*0.030, -n, 0.050)
    if loc is None: continue
    k = owner[fi]; depth = 0.030 - d                                       # > 0: in front of the outer skin surface
    kind = 'proud' if depth > 0.0002 else 'in_skin'
    s = stats.setdefault(cands[k].name, {'proud': 0, 'in_skin': 0, 'max_proud_mm': 0.0, 'pts': []})
    s[kind] += 1
    if kind == 'proud':
        s['max_proud_mm'] = max(s['max_proud_mm'], round(depth*1000, 1))
        if len(s['pts']) < 4000: s['pts'].append((c.x, c.y, c.z, depth*1000))
ev.to_mesh_clear()
# cluster proud points (0.25 m grid) -> centroid, count, max depth
for nm, s in stats.items():
    cl = {}
    for x, y, z, d in s['pts']:
        key = (round(x/0.25), round(y/0.25), round(z/0.25)); c = cl.setdefault(key, [0, 0, 0, 0, 0.0])
        c[0] += x; c[1] += y; c[2] += z; c[3] += 1; c[4] = max(c[4], d)
    s['clusters'] = sorted([[round(c[0]/c[3], 2), round(c[1]/c[3], 2), round(c[2]/c[3], 2), c[3], round(c[4], 1)] for c in cl.values()], key=lambda r: -r[3])[:20]
    del s['pts']
json.dump({'candidates': len(cands), 'outer_samples': nout, 'faces': len(FP),
           'hidden_render_enabled': [o.name for o in cands if not o.visible_get()],
           'stats': stats, 'sec': round(time.time()-t0, 1)}, open(OUT, 'w'), indent=1)
print('POKE done', round(time.time()-t0, 1))
