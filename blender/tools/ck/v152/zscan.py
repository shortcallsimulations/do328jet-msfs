"""zscan.py (BACKGROUND, read-only): coincident-surface (z-fight) scan of the render-visible meshes in two cockpit regions.
blender -b <main.blend> --factory-startup --python zscan.py -- <out.json>
For each object's faces in a region, nearest faces of every OTHER object (and of itself, non-adjacent) within 2 mm with |n.n'| > 0.9.
Reports overlap area per pair, distance buckets, same-facing vs back-to-back, location clusters (2 cm), materials."""
import bpy, bmesh, sys, json, time, math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]
t0 = time.time()
REG = {'sidewin': ((0.60, 3.40, 2.78), (1.05, 4.55, 3.55)), 'fwd': ((0.42, 3.05, 2.40), (0.98, 3.80, 3.12))}
SKIP = ('REF_', 'CUT', 'SF_CUT', 'INT_EnvOccluder')
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def col_ok(o): return all(not c.hide_render for c in o.users_collection)
def inbox(lo, hi, p): return all(lo[i] <= abs(p[0]) if i == 0 else lo[i] <= p[i] for i in range(3)) and abs(p[0]) <= hi[0] and p[1] <= hi[1] and p[2] <= hi[2]
objs = {}
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or not col_ok(o) or o.name.startswith(SKIP): continue
    mw = o.matrix_world
    bb = [mw @ Vector(c) for c in o.bound_box]
    lo = Vector((min(abs(v.x) for v in bb) if min(v.x for v in bb) * max(v.x for v in bb) > 0 else 0.0, min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(abs(v.x) for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    hit = [k for k, (a, b) in REG.items() if not (hi.x < a[0] or lo.x > b[0] or hi.y < a[1] or lo.y > b[1] or hi.z < a[2] or lo.z > b[2])]
    if not hit: continue
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    if me is None or not len(me.polygons): oe.to_mesh_clear(); continue
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    mats = [s.material.name if s.material else '-' for s in o.material_slots]
    F = []
    for f in bm.faces:
        c = f.calc_center_median()
        reg = [k for k, (a, b) in REG.items() if inbox(a, b, c)]
        F.append((c.copy(), f.normal.copy(), f.calc_area(), f.material_index, reg[0] if reg else None, frozenset(v.index for v in f.verts)))
    objs[o.name] = {'bvh': BVHTree.FromBMesh(bm), 'F': F, 'mats': mats, 'bfc': [bool(s.material.use_backface_culling) if s.material else True for s in o.material_slots]}
    bm.free(); oe.to_mesh_clear()
R = {'n_objs': len(objs), 'objs': sorted(objs), 'pairs': {}}
names = sorted(objs)
for an in names:
    A = objs[an]
    for (c, n, area, mi, reg, vs) in A['F']:
        if reg is None or area < 1e-8: continue
        for bn in names:
            B = objs[bn]
            if bn == an:
                hits = B['bvh'].find_nearest_range(c, 0.002)
                best = None
                for (loc, nb, idx, d) in hits:
                    if B['F'][idx][5] & vs: continue
                    if abs(n.dot(nb)) < 0.9: continue
                    if best is None or d < best[3]: best = (loc, nb, idx, d)
            else:
                loc, nb, idx, d = B['bvh'].find_nearest(c, 0.002)
                if loc is None or abs(n.dot(nb)) < 0.9: continue
                best = (loc, nb, idx, d)
            if best is None: continue
            loc, nb, idx, d = best
            key = '%s :: %s' % (an, bn)
            P = R['pairs'].setdefault(key, {'region': reg, 'area_cm2': 0.0, 'b': [0, 0, 0, 0], 'same': 0.0, 'opp': 0.0, 'cl': {}, 'mats': set()})
            P['area_cm2'] += area * 1e4
            P['b'][0 if d < 0.0002 else 1 if d < 0.0005 else 2 if d < 0.001 else 3] += 1
            if n.dot(nb) > 0: P['same'] += area * 1e4
            else: P['opp'] += area * 1e4
            k = '%+.2f %.2f %.2f' % (round(c.x / 0.02) * 0.02, round(c.y / 0.02) * 0.02, round(c.z / 0.02) * 0.02)
            P['cl'][k] = P['cl'].get(k, 0) + area * 1e4
            P['mats'].add('%s / %s' % (A['mats'][mi] if mi < len(A['mats']) else '-', B['mats'][B['F'][idx][3]] if B['F'][idx][3] < len(B['mats']) else '-'))
for k, P in R['pairs'].items():
    P['area_cm2'] = round(P['area_cm2'], 2); P['same'] = round(P['same'], 2); P['opp'] = round(P['opp'], 2); P['mats'] = sorted(P['mats'])[:6]
    P['cl'] = dict(sorted(((a, round(b, 2)) for a, b in P['cl'].items()), key=lambda x: -x[1])[:12])
R['pairs'] = dict(sorted(R['pairs'].items(), key=lambda x: -x[1]['area_cm2']))
R['secs'] = round(time.time() - t0, 1)
json.dump(R, open(OUT, 'w'), indent=1); print('ZSCAN', R['n_objs'], len(R['pairs']), R['secs'])
