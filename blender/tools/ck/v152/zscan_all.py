"""zscan_all.py (BACKGROUND, read-only): whole-aircraft coincident-surface scan (z-fighting candidates), exterior + interior.
blender -b <main.blend> --factory-startup --python zscan_all.py -- <out.json>
Every render-visible mesh triangle centroid -> nearest face of each OTHER object whose bbox overlaps (within 1 mm, |n.n'| > 0.95);
plus same-object non-adjacent overlaps (within 0.3 mm, same-facing).  'same' = same-facing area (z-fights from that side);
'opp' = back-to-back area (z-fights only when a material is double-sided).  Clusters 5 cm."""
import bpy, sys, json, time
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]
t0 = time.time()
SKIP = ('REF_', 'CUT', 'SF_CUT')
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def col_ok(o): return all(not c.hide_render for c in o.users_collection)
O = {}
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or not col_ok(o) or o.name.startswith(SKIP): continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or not len(me.polygons): oe.to_mesh_clear(); continue
    me.calc_loop_triangles()
    nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    mw = np.array(o.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
    nt = len(me.loop_triangles); tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    mi = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', mi)
    oe.to_mesh_clear()
    P = co[tri]; c = P.mean(1); nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(nrm, axis=1); ok = ar > 1e-12
    nrm[ok] /= ar[ok, None]; ar = ar / 2
    bvh = BVHTree.FromPolygons([tuple(v) for v in co], [tuple(t) for t in tri], all_triangles=True)
    mats = [s.material.name if s.material else '-' for s in o.material_slots] or ['-']
    ds = [(not s.material.use_backface_culling) if s.material else False for s in o.material_slots] or [False]
    O[o.name] = dict(bvh=bvh, c=c, n=nrm, a=ar, tri=tri, mi=np.clip(mi, 0, len(mats) - 1), mats=mats, ds=ds, lo=co.min(0) - 0.002, hi=co.max(0) + 0.002,
                     col=o.users_collection[0].name if o.users_collection else '-')
R = {'n_objs': len(O), 'prep_s': round(time.time() - t0, 1), 'pairs': {}}
names = sorted(O); los = np.array([O[n]['lo'] for n in names]); his = np.array([O[n]['hi'] for n in names])
def add(key, an, i, bn, j, d, dot):
    A = O[an]; B = O[bn]
    P = R['pairs'].setdefault(key, {'cols': '%s / %s' % (A['col'], B['col']), 'same': 0.0, 'opp': 0.0, 'n': 0, 'd': [0, 0, 0], 'cl': {}, 'mats': {}})
    a = float(A['a'][i]) * 1e4
    if dot > 0: P['same'] += a
    else: P['opp'] += a
    P['n'] += 1; P['d'][0 if d < 0.0002 else 1 if d < 0.0005 else 2] += 1
    c = A['c'][i]; k = '%+.2f %.2f %.2f' % tuple(np.round(c / 0.05) * 0.05); P['cl'][k] = P['cl'].get(k, 0) + a
    mk = '%s%s / %s%s' % (A['mats'][A['mi'][i]], '(2s)' if A['ds'][A['mi'][i]] else '', B['mats'][B['mi'][j]], '(2s)' if B['ds'][B['mi'][j]] else '')
    P['mats'][mk] = P['mats'].get(mk, 0) + a
for ia, an in enumerate(names):
    A = O[an]
    cand = [names[k] for k in np.nonzero(((his >= A['lo']) & (los <= A['hi'])).all(1))[0] if names[k] != an]
    for bn in cand:
        B = O[bn]
        inb = np.nonzero(((A['c'] >= B['lo']) & (A['c'] <= B['hi'])).all(1))[0]
        bv = B['bvh']; key = '%s :: %s' % (an, bn)
        for i in inb.tolist():
            loc, nb, j, d = bv.find_nearest(Vector(A['c'][i]), 0.001)
            if loc is None: continue
            dot = float(np.dot(A['n'][i], nb))
            if abs(dot) < 0.95: continue
            add(key, an, i, bn, j, d, dot)
    if len(A['c']) <= 60000:
        bv = A['bvh']; tri = A['tri']; key = '%s :: (self)' % an
        for i in range(len(A['c'])):
            for (loc, nb, j, d) in bv.find_nearest_range(Vector(A['c'][i]), 0.0003):
                if j == i or set(tri[i].tolist()) & set(tri[j].tolist()): continue
                dot = float(np.dot(A['n'][i], nb))
                if dot < 0.95: continue
                add(key, an, i, an, j, d, dot); break
for k, P in R['pairs'].items():
    P['same'] = round(P['same'], 2); P['opp'] = round(P['opp'], 2)
    P['cl'] = dict(sorted(((a, round(b, 1)) for a, b in P['cl'].items()), key=lambda x: -x[1])[:8])
    P['mats'] = dict(sorted(((a, round(b, 1)) for a, b in P['mats'].items()), key=lambda x: -x[1])[:5])
R['pairs'] = dict(sorted(R['pairs'].items(), key=lambda x: -(x[1]['same'] + 0.5 * x[1]['opp'])))
R['secs'] = round(time.time() - t0, 1)
json.dump(R, open(OUT, 'w'), indent=1); print('ZSCAN_ALL', R['n_objs'], len(R['pairs']), R['secs'])
