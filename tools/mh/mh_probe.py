# Mesh health sweep - probe (BACKGROUND, read only, nothing saved): for each probe point (Blender world coords, from the glTF findings)
# list every evaluated mesh object (frame 0) with a face within the probe's tolerance: object, material, face, face normal, distance,
# whether that object exports single-sided (closed with outward normals, or o['single_sided'] - as msfs_export SIDED), hidden state.
#   blender -b <main> --python mh_probe.py -- <probes.json> <out.json>
import bpy, sys, json, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; PJ, OUT = a[:2]
R = {'t0': time.strftime('%H:%M:%S'), 'main': bpy.data.filepath, 'probes': []}
try:
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    PR = json.load(open(PJ))
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    BB = {}
    for o in objs:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        BB[o.name] = (np.array([min(p[i] for p in pts) for i in range(3)]), np.array([max(p[i] for p in pts) for i in range(3)]))
    CACHE = {}
    def bvh(o):
        if o.name in CACHE: return CACHE[o.name]
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
        V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        mats = [me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else None for p in me.polygons]
        # closed + outward (msfs_export closed_outward) on the evaluated mesh
        le = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('edge_index', le)
        closed = len(me.edges) > 0 and bool(np.all(np.bincount(le, minlength=len(me.edges)) == 2))
        vol = 0.0
        if closed:
            me.calc_loop_triangles()
            for t in me.loop_triangles:
                a_, b_, c_ = (me.vertices[i].co for i in t.vertices); vol += a_.dot(b_.cross(c_)) / 6.0
        ss = bool(o.get('single_sided')) or (closed and vol > 0)
        t = (BVHTree.FromPolygons(V, F), mats, ss, closed, vol); ev.to_mesh_clear(); CACHE[o.name] = t; return t
    for p in PR:
        out = {'id': p['id'], 'kind': p['kind'], 'src': p['src'], 'info': p['info'], 'hits': []}
        for q in p['pts_b']:
            q_ = np.array(q); hits = []
            for o in objs:
                lo, hi = BB[o.name]
                if np.any(q_ < lo - p['tol']) or np.any(q_ > hi + p['tol']): continue
                tr, mats, ss, closed, vol = bvh(o)
                for (loc, nrm, fi, d) in tr.find_nearest_range(Vector(q), p['tol']):
                    hits.append({'obj': o.name, 'mat': mats[fi], 'face': fi, 'n': [round(x, 3) for x in nrm], 'd_mm': round(d * 1000, 3),
                                 'single_sided': ss, 'closed': closed, 'hidden': o.hide_render, 'parent': o.parent.name if o.parent else None})
            # one hit per (obj, face)
            seen = set(); hh = []
            for h in sorted(hits, key=lambda h: h['d_mm']):
                if (h['obj'], h['face']) in seen: continue
                seen.add((h['obj'], h['face'])); hh.append(h)
            out['hits'].append({'pt': q, 'near': hh[:8]})
        R['probes'].append(out)
    R['bvh_objects'] = len(CACHE); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT, 'w'), indent=0); print('MH_PROBE', R.get('ok'))
