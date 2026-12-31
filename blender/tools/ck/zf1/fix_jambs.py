"""DO328JET - belly bay jamb rims that lie on their closed doors' skins (z-fight / flicker, the author 2026-10-29: "flickering on bottom of
main gear housing").  Found with zf3.py on the v1.48c exterior: BAY_O2_Jamb under DOOR_O2Bottle_R (531 same-facing jamb faces within
0.3 mm, 273 within 0.05 mm), DOOR_O2Service_R, BAY_HydA/HydB_Jamb under DOOR_HydA_L / DOOR_HydB_R (0.3-0.6 mm), LPAir, Brake.
Fix: every jamb face that the closed door covers (a ray along the face normal from its centre or a corner hits the door within TOL) and that faces the same way as
the door skin is pushed PUSH mm into the bay (its vertices move against the face normal; vertices shared with the jamb walls move too,
so the walls just get 2 mm shorter).  r3: faces standing up to TOL in FRONT of the door skin are pushed by PUSH + that height.  Nothing else changes; the doors, their animation and the bays stay as they are.
Usage (background Blender on a copy of main):
  blender -b <base.blend> --factory-startup --python fix_jambs.py -- <mode> [out.blend] <report.json>
  mode = check (report only) | save (apply + save out.blend)
"""
import bpy, bmesh, sys, json, math, hashlib, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
TOL, PUSH = 0.0015, 0.0020
PAIRS = [('BAY_O2_Jamb', ['DOOR_O2Bottle_R', 'DOOR_O2Service_R']), ('BAY_HydA_Jamb', ['DOOR_HydA_L']), ('BAY_HydB_Jamb', ['DOOR_HydB_R']),
         ('BAY_LPAir_Jamb', ['DOOR_LPAir_R']), ('BAY_Brake_Jamb', ['PANEL_BrakeBay'])]
dg = bpy.context.evaluated_depsgraph_get()
def bvh_world(names):
    bm = bmesh.new()
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); tmp = bmesh.new(); tmp.from_mesh(me); tmp.transform(o.matrix_world)
        m2 = bpy.data.meshes.new('_tmp'); tmp.to_mesh(m2); bm.from_mesh(m2); bpy.data.meshes.remove(m2); tmp.free(); ev.to_mesh_clear()
    bm.normal_update(); return BVHTree.FromBMesh(bm), bm
def scan(jo, tree):
    mw = jo.matrix_world; nm = mw.to_3x3().inverted().transposed()
    hits = []; stats = {'lt005': 0, 'lt03': 0, 'lt1': 0, 'lt15': 0}
    vs = jo.data.vertices
    for p in jo.data.polygons:
        c = mw @ p.center; n = (nm @ p.normal).normalized()
        pts = [c] + [c.lerp(mw @ vs[vi].co, 0.8) for vi in p.vertices]      # centre + corners pulled 20 % in
        best = None
        for q in pts:
            for sgn in (1, -1):
                h = tree.ray_cast(q - sgn * n * 1e-5, sgn * n, TOL + 1e-5)
                if h[0] is not None and (best is None or abs((h[0] - q).dot(h[1])) < abs((best[0] - q).dot(best[1]))): best = h; bq = q
        if best is None: continue
        c = bq
        if n.dot(best[1]) < 0.98: continue                       # same-facing only
        d = (best[0] - c).dot(best[1])                             # door surface height over the jamb face along the door normal
        ad = abs(d); hits.append((p.index, max(0.0, -d)))           # d < 0: the jamb face stands IN FRONT of the door skin -> push further
        for k, lim in (('lt005', 5e-5), ('lt03', 3e-4), ('lt1', 1e-3), ('lt15', TOL)):
            if ad <= lim: stats[k] += 1
    return hits, stats
R = {'mode': MODE, 'tol_mm': TOL * 1e3, 'push_mm': PUSH * 1e3, 'pairs': {}}
for jn, dn in PAIRS:
    jo = bpy.data.objects.get(jn)
    if jo is None or not all(bpy.data.objects.get(d) for d in dn): R['pairs'][jn] = 'missing'; continue
    tree, bmd = bvh_world(dn)
    hits, st = scan(jo, tree)
    ent = {'doors': dn, 'faces': len(jo.data.polygons), 'covered_same_facing': len(hits), 'before': st}
    if MODE == 'save' and hits:
        me = jo.data; mw = jo.matrix_world; inv = mw.inverted(); nm = mw.to_3x3().inverted().transposed()
        acc = {}
        for fi, extra in hits:
            p = me.polygons[fi]; n = (nm @ p.normal).normalized()
            for vi in p.vertices: acc.setdefault(vi, []).append((n, extra))
        for vi, ns in acc.items():
            n = sum((x[0] for x in ns), Vector()).normalized(); e = max(x[1] for x in ns); w = mw @ me.vertices[vi].co
            me.vertices[vi].co = inv @ (w - n * (PUSH + e))
        me.update(); dg.update()
        ent['moved_verts'] = len(acc)
        hits2, st2 = scan(jo, tree); ent['after'] = st2
    bmd.free(); R['pairs'][jn] = ent
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
    R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
