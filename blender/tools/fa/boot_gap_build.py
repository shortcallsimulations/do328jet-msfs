# De-ice boot r2: close the boot gap at the pylon (the author 2026-11-16, Bahamas photo with the pylon / wing junction circled: dark leading
# edge right over the junction; FCOM "wing and pylon leading edges").  WING_DeiceBoot_L / _R have identical end rings at |BL| 3.39 and
# 3.72 (the wing section is constant there: LE STA 9.17 / WL 3.88); the two end caps are removed and the rings bridged by 7 interpolated
# rings (straight across, the wing is straight there).  The pylon top fairing meets the wing LE just below it (WL 3.869 at STA 9.2), so the
# boot's lower aft lip wraps onto the pylon top at the junction; the pylon ramp ahead of it stays white (photo).  New faces: material of
# the end faces, UVs = the matching inner-end vertex (collapsed, like the v1.79 root extension; the boot reads its end colour).
# Background, nothing saved over main:  blender -b <main.blend> --python boot_gap_build.py -- <out.blend>
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
try:
    R['base_md5'] = md5(bpy.data.filepath)
    deps = bpy.context.evaluated_depsgraph_get()
    w = bpy.data.objects['WING_Main']; bmw = bmesh.new(); bmw.from_object(w, deps); bmw.transform(w.matrix_world); bvh_w = BVHTree.FromBMesh(bmw)
    X0, X1, NR = 3.39, 3.72, 7
    for nm, sg in (('WING_DeiceBoot_L', 1.0), ('WING_DeiceBoot_R', -1.0)):
        o = bpy.data.objects[nm]; me = o.data; Mw = o.matrix_world.copy(); Mi = Mw.inverted()
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        uvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.active
        ax = lambda v: (Mw @ v.co).x * sg
        caps = [f for f in bm.faces if all(abs(ax(v) - X0) < 0.0015 for v in f.verts) or all(abs(ax(v) - X1) < 0.0015 for v in f.verts)]
        mat_i = caps[0].material_index if caps else 0
        rep = {'caps': len(caps), 'faces0': len(bm.faces)}
        bmesh.ops.delete(bm, geom=caps, context='FACES_ONLY')
        wire = [e for e in bm.edges if not e.link_faces]
        if wire: bmesh.ops.delete(bm, geom=wire, context='EDGES')
        lv = [v for v in bm.verts if not v.link_edges]
        if lv: bmesh.ops.delete(bm, geom=lv, context='VERTS')
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        def ring(x):
            be = [e for e in bm.edges if e.is_boundary and all(abs(ax(v) - x) < 0.002 for v in e.verts)]
            adj = {}
            for e in be:
                a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
            if not adj or any(len(n) != 2 for n in adj.values()): raise RuntimeError('%s: end at %.2f is not one closed loop (%d edges)' % (nm, x, len(be)))
            start = next(iter(adj)); order = [start]; prev = None; cur = start
            while True:
                nx = [n for n in adj[cur] if n is not prev][0]
                if nx is start: break
                order.append(nx); prev, cur = cur, nx
            if len(order) != len(adj): raise RuntimeError('%s: end loop at %.2f has %d of %d verts' % (nm, x, len(order), len(adj)))
            return order
        r0, r1 = ring(X0), ring(X1)
        if len(r0) != len(r1): raise RuntimeError('%s: end rings differ (%d / %d)' % (nm, len(r0), len(r1)))
        # match r1 to r0 by section position (y, z)
        P0 = np.array([[(Mw @ v.co).y, (Mw @ v.co).z] for v in r0]); P1 = np.array([[(Mw @ v.co).y, (Mw @ v.co).z] for v in r1])
        idx = [int(np.argmin(np.linalg.norm(P1 - p, axis=1))) for p in P0]
        if len(set(idx)) != len(idx): raise RuntimeError('%s: ring match not one-to-one' % nm)
        rep['ring_match_max_mm'] = round(float(max(np.linalg.norm(P1[idx[i]] - P0[i]) for i in range(len(P0)))) * 1000, 2)
        r1m = [r1[i] for i in idx]
        # uv of each end vertex (any loop of it)
        def vuv(v):
            for l in v.link_loops: return l[uvl].uv.copy()
            return Vector((0, 0))
        uv0 = [vuv(v) for v in r0]
        rings = [r0]
        for k in range(1, NR + 1):
            t = k / (NR + 1); rk = []
            for a, b in zip(r0, r1m):
                wa, wb = Mw @ a.co, Mw @ b.co; p = wa.lerp(wb, t); rk.append(bm.verts.new(Mi @ p))
            rings.append(rk)
        rings.append(r1m)
        new_f = 0
        n = len(r0)
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try: f = bm.faces.new((A[i], A[j], B[j], B[i]))
                except ValueError: continue
                f.material_index = mat_i; new_f += 1
                for l in f.loops:
                    v = l.vert; ii = None
                    for kk in range(len(rings)):
                        if v in rings[kk]: ii = rings[kk].index(v); break
                    l[uvl].uv = uv0[ii] if ii is not None else uv0[0]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bnd = sum(1 for e in bm.edges if e.is_boundary); nmf = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        rep.update({'new_faces': new_f, 'faces1': len(bm.faces), 'boundary_edges': bnd, 'nonmanifold': nmf})
        # clearance of the bridge verts to the wing skin
        dd = []
        for rk in rings[1:-1]:
            for v in rk:
                p = Mw @ v.co; loc, nrm_, fi, dist = bvh_w.find_nearest(p); dd.append(dist)
        rep['bridge_wing_dist_mm'] = [round(min(dd) * 1000, 1), round(float(np.median(dd)) * 1000, 1), round(max(dd) * 1000, 1)]
        bm.to_mesh(me); me.update(); bm.free()
        o['boot_gap_r1'] = 'pylon gap |BL| 3.39-3.72 bridged (7 rings), 2026-11-16'
        if bnd: R['problems'].append('%s: %d boundary edges' % (nm, bnd))
        if nmf: R['problems'].append('%s: %d non-manifold edges' % (nm, nmf))
        R[nm] = rep
    bmw.free()
    R['changed'] = ['WING_DeiceBoot_L', 'WING_DeiceBoot_R']
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False)
    R['out'] = OUT; R['new_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str)
print('BOOT_GAP_DONE', R.get('ok'))
