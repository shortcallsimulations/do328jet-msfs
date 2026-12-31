# DO328JET v1.23 step 3 (v2) - cockpit lining double layers (the "blotchy" white under both glareshield ends).
# the author 2026-10-25 (screenshots from both seats): "we are very close but not quite there yet on the window frame to glareshield transition"
# - the white lining under each glareshield end shows dark camouflage blotches in the sim.  _gs_probe.py: most visible CKPT_Liner points
# there have a SECOND CKPT_Liner surface 0-0.6 mm behind them (median 0.1 mm: the lining folds over itself - v0.82 junction fix), and the
# side stowage doors have the same (0.03 mm).  The sim z-fights the layers (the folded-back layer shows its dark back face).
# v1 (delete faces wholly behind another layer) removed only 37 faces: the layers cross.  v2 PUSHES instead: every vertex of the object that
# lies behind another layer of the same object (a ray from the vertex towards the pilot eye on its side meets another of its faces within
# REACH) moves PUSH further away from that eye.  Front-most vertices do not move.  Repeated until nothing is behind within REACH or ITER.
# Verification: ray fans from both seats' head boxes before / after - first object hit unchanged, hits no deeper than PUSH + 1 mm, no new
# skin / glass hits; and the layer probe (visible points with a second layer of the same object within 0.6 mm) before / after.
#   blender -b <in.blend> --factory-startup --python _v123_liner.py -- <report.json> [<out.blend>]
import bpy, json, sys, math, itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OBJS = ['CKPT_Liner', 'CKPT_StowDoor_L', 'CKPT_StowDoor_R']
REACH, PUSH, ITER, ZF = 0.0012, 0.0020, 4, 0.0006
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
REPORT = argv[0] if argv else None
OUT = argv[1] if len(argv) > 1 else None
D = bpy.data; sc = bpy.context.scene
EYE = {1: Vector((0.43, 4.10, 2.97)), -1: Vector((-0.43, 4.10, 2.97))}
rep = {'objects': {}}


def heads(sgn):
    out = []
    for b in (Vector((0.43 * sgn, 4.10, 2.97)), Vector((0.50 * sgn, 3.95, 2.86)), Vector((0.40 * sgn, 4.05, 2.98))):
        for dx, dy, dz in itertools.product((-0.08, 0, 0.08), (-0.08, 0, 0.08), (-0.06, 0, 0.06)):
            out.append(b + Vector((dx, dy, dz)))
    return out


def fans(dg, objs):
    """first hit per ray from both seats' head boxes towards both glareshield ends / side walls + same-object layer within ZF there"""
    hits, layered = [], 0
    for sgn in (1, -1):
        for e in heads(sgn)[::3]:
            for tgt in (Vector((0.70 * sgn, 3.32, 2.82)), Vector((0.80 * sgn, 3.30, 2.70)), Vector((0.62 * sgn, 3.25, 2.78))):
                f = (tgt - e).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f)
                for i in range(-14, 15):
                    for j in range(-10, 11):
                        d = (f + r * math.tan(math.radians(i * 1.0)) + u * math.tan(math.radians(j * 1.0))).normalized()
                        h, loc, n, idx, ob, _m = sc.ray_cast(dg, e, d, distance=3.0)
                        hits.append((ob.name if h else None, (loc - e).length if h else None))
                        if h and ob.name in objs:
                            b = objs[ob.name]
                            h2 = b.ray_cast(loc + d * 1e-6, d, ZF)
                            if h2[0] is not None and h2[2] != idx: layered += 1
    return hits, layered


def world_bvh(o):
    mw = o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


dg = bpy.context.evaluated_depsgraph_get()
before, lay0 = fans(dg, {n: world_bvh(D.objects[n]) for n in OBJS})
rep['layered_visible_before'] = lay0
for name in OBJS:
    o = D.objects[name]; me = o.data; mw = o.matrix_world; mi = mw.inverted()
    vf = [[] for _ in me.vertices]
    for p in me.polygons:
        for i in p.vertices: vf[i].append(p.index)
    moved = {}
    for it in range(ITER):
        bvh = world_bvh(o); n_it = 0
        for v in me.vertices:
            w = mw @ v.co
            if w.y > 4.7: continue                           # cockpit only
            e = EYE[1 if w.x >= 0 else -1]; d = (e - w).normalized()
            h = bvh.ray_cast(w + d * 1e-6, d, REACH)
            if h[0] is None or h[2] in vf[v.index]: continue
            v.co = mi @ (w - d * PUSH); moved[v.index] = moved.get(v.index, 0) + 1; n_it += 1
        me.update()
        if not n_it: break
    rep['objects'][name] = {'verts_moved': len(moved), 'iterations': it + 1, 'max_pushes': max(moved.values()) if moved else 0}
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
after, lay1 = fans(dg, {n: world_bvh(D.objects[n]) for n in OBJS})
rep['layered_visible_after'] = lay1
chg = [(a, b) for a, b in zip(before, after) if a[0] != b[0]]
rep['fan_rays'] = len(before); rep['fan_first_hit_changed'] = len(chg)
cnt = {}
for a, b in chg:
    k = '%s -> %s' % (a[0], b[0]); cnt[k] = cnt.get(k, 0) + 1
rep['fan_changed_to'] = dict(sorted(cnt.items(), key=lambda t: -t[1])[:20])
deep = [b[1] - a[1] for a, b in zip(before, after) if a[1] is not None and b[1] is not None]
rep['max_hit_deeper_mm'] = round(max(deep) * 1000, 2) if deep else 0
rep['rays_deeper_than_push_plus_1mm'] = sum(1 for x in deep if x > PUSH + 0.001)
rep['new_skin_or_glass_hits'] = sum(1 for a, b in chg if b[0] and b[0].startswith(('FUS_', 'GLASS', 'EXT', 'INT_EnvOccluder')))
rep['ok'] = rep['new_skin_or_glass_hits'] == 0 and rep['rays_deeper_than_push_plus_1mm'] == 0
if REPORT:
    json.dump(rep, open(REPORT, 'w'), indent=1)
if OUT and rep['ok']:
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
print('V123LINER', json.dumps({k: rep[k] for k in ('layered_visible_before', 'layered_visible_after', 'fan_first_hit_changed', 'ok')}))
