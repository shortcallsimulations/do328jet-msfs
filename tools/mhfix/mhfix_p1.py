# DO328JET mesh-health fixes P1 (2026-11-24; the author: "You can go for P1-P4 for now").  Background on MAIN (or a previous candidate),
# saves a REVIEW COPY (+ <out>.json for _v112_swap.py: base_md5 = the main).  The main is never saved.
#   blender -b <src.blend> --python mhfix_p1.py -- <main.blend> <out.blend>
# A  coincident faces (renders confirmed striping): same-direction coplanar faces of two different islands of one object (plane < 0.1 mm,
#    normals within 2.6 deg, centroid of one on the other) -> the island with the smaller area moves out along the shared normal
#    (GSE ACU / GPU / ASU 1.5 mm; logo-light lens, wing-inspection lens, O2-bay fitting 0.5 mm).
# B  inside-out closed parts: FUS_Wiper_L / _R rubber strip, the 8 NAC_CowlRod end fittings -> closed islands with negative volume reversed.
# C  folded / zero-area triangles (the glTF "bad normals" and "degenerate triangles": a non-planar quad or concave n-gon split along the
#    wrong diagonal gives a triangle facing against its polygon, so the shading normal points the wrong way): each such polygon is
#    re-triangulated with the best of Blender's methods (no fold, fewest zero-area triangles, largest smallest angle); where the polygon
#    itself is folded the back-facing triangle gets sharp edges (flat shaded, normals match it).  Triangle count unchanged.  Skipped: objects with modifiers / shape keys / custom normals, GSE (done in A), the signed-off door + hatch rigs (DOOR_ /
#    HATCH_, frozen), hidden / cutter / bake objects.
import bpy, bmesh, sys, json, time, hashlib, traceback, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]
D = bpy.data; sc = bpy.context.scene
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
COINC = {'GSE_ACU': 0.0015, 'GSE_GPU': 0.0015, 'GSE_ASU': 0.0015, 'LIGHT_Logo_L': 0.0005, 'LIGHT_Logo_R': 0.0005,
         'LIGHT_WingInsp_L': 0.0005, 'LIGHT_WingInsp_R': 0.0005, 'BAY_O2_ServiceArea': 0.0005}
FLIP_SIZES = {'Wiper': (152,), 'CowlRod': (26,)}   # only the islands the sweep confirmed (rubber strip 296 tris, rod end fittings 44 tris)
FLIP = ['FUS_Wiper_L', 'FUS_Wiper_R'] + ['NAC_CowlRod%s%s_%s' % (p, s, e) for p in 'AF' for s in 'LR' for e in 'LR']
FROZEN = ('DOOR_', 'HATCH_')
COCKPIT = ('CKPT_', 'OH_', 'GS_', 'PED_')          # cockpit: only the confirmed seat items (the rest waits for the artist's model)
CK_CONFIRMED = {'CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatArm_R_In', 'CKPT_SeatArm_R_Out', 'CKPT_Seat_L', 'CKPT_Seat_R'}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp():
    out = {}
    for o in D.objects:
        if o.type != 'MESH': continue
        me = o.data; arr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', arr)
        out[o.name] = (len(me.vertices), len(me.polygons), round(float(arr.sum()), 6), tuple(round(x, 5) for x in o.matrix_world.translation))
    return out
def islands(bm):
    bm.faces.ensure_lookup_table(); isl = [-1] * len(bm.faces); k = 0
    for f in bm.faces:
        if isl[f.index] >= 0: continue
        st = [f]; isl[f.index] = k
        while st:
            g = st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if isl[h.index] < 0: isl[h.index] = k; st.append(h)
        k += 1
    return isl, k
def coinc_pairs(o, bm):
    mw = o.matrix_world; m3 = mw.to_3x3(); nmat = m3.inverted().transposed()
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); isl, k = islands(bm)
    W = [mw @ v.co for v in bm.verts]
    bvh = BVHTree.FromPolygons(W, [[v.index for v in f.verts] for f in bm.faces])
    N = [(nmat @ f.normal).normalized() for f in bm.faces]
    A = []
    for f in bm.faces:
        p = [W[v.index] for v in f.verts]; A.append(sum(((p[i] - p[0]).cross(p[i + 1] - p[0])).length / 2 for i in range(1, len(p) - 1)))
    iarea = [0.0] * k
    for i, f in enumerate(bm.faces): iarea[isl[i]] += A[i]
    pairs = {}
    for i, f in enumerate(bm.faces):
        if A[i] < 1e-7: continue
        c = sum((W[v.index] for v in f.verts), Vector()) / len(f.verts)
        for (loc, nrm, j, d) in bvh.find_nearest_range(c, 1e-4):
            if j is None or j == i or isl[j] == isl[i] or N[i].dot(N[j]) < 0.999: continue
            key = tuple(sorted((isl[i], isl[j]))); p = pairs.setdefault(key, {'area': 0.0, 'n': 0, 'nrm': {}})
            p['area'] += A[i]; p['n'] += 1; p['nrm'].setdefault(isl[i], Vector()); p['nrm'][isl[i]] += N[i] * A[i]
    return pairs, isl, iarea
def signed_vol(o, faces):
    mw = o.matrix_world; v = 0.0
    for f in faces:
        p = [mw @ l.vert.co for l in f.loops]
        for i in range(1, len(p) - 1): v += p[0].dot(p[i].cross(p[i + 1])) / 6.0
    return v
def eval_face_tris(tris, pn):
    nf = nz = 0; amin = 180.0
    for (a_, b_, c_) in tris:
        cr = (b_ - a_).cross(c_ - a_); ar = cr.length / 2
        if ar < 1e-10: nz += 1; continue
        if cr.normalized().dot(pn) < -0.3: nf += 1
        for p_, q_, r_ in ((a_, b_, c_), (b_, c_, a_), (c_, a_, b_)):
            u, w = q_ - p_, r_ - p_
            if u.length > 0 and w.length > 0: amin = min(amin, math.degrees(u.angle(w)))
    return nf, nz, amin
QM = ['BEAUTY', 'FIXED', 'ALTERNATE', 'SHORT_EDGE', 'LONG_EDGE']; NM = ['BEAUTY', 'EAR_CLIP']
def best_method(f):
    pn = f.normal.copy(); cos = [l.vert.co.copy() for l in f.loops]; best = None
    combos = [(q, 'BEAUTY') for q in QM] if len(cos) == 4 else [('BEAUTY', n) for n in NM]
    for q, n in combos:
        t = bmesh.new(); vs = [t.verts.new(c) for c in cos]; tf = t.faces.new(vs); tf.normal_update()
        bmesh.ops.triangulate(t, faces=[tf], quad_method=q, ngon_method=n)
        tris = [tuple(v.co.copy() for v in g.verts) for g in t.faces]; t.free()
        nf, nz, amin = eval_face_tris(tris, pn); sco = (nf, nz, -amin)
        if best is None or sco < best[0]: best = (sco, q, n)
    return best
try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF)
    if R['src_md5'] != R['base_md5']: R['note'] = 'built on a candidate, not the main'
    sc.frame_set(0); F0 = fp(); allowed = set()
    # ---------------------------------------------------------------- A coincident islands
    R['A'] = {}
    for n, off in COINC.items():
        o = D.objects.get(n)
        if o is None: R['A'][n] = 'missing'; continue
        me = o.data; moved = []; npairs = []
        for rnd in range(8):                     # a moved island can still sit flush with a third one -> repeat (max 8 rounds)
            bm = bmesh.new(); bm.from_mesh(me)
            pairs, isl, iarea = coinc_pairs(o, bm); live = {k_: p for k_, p in pairs.items() if p['area'] >= 1e-6}; npairs.append(len(live))
            if not live: bm.free(); break
            movers = {}; busy = set()      # greedy: per round never move both islands of a pair (they would stay flush)
            for (i, j), p in sorted(live.items(), key=lambda kv: -kv[1]['area']):
                if i in busy or j in busy: continue
                mv = i if iarea[i] <= iarea[j] else j
                nv = p['nrm'].get(mv) or p['nrm'].get(i if mv == j else j)
                if nv is None or nv.length == 0: continue
                movers.setdefault(mv, []).append((p['area'], nv.normalized())); busy.update((i, j))
            mwi3 = o.matrix_world.to_3x3().inverted(); bm.faces.ensure_lookup_table()
            for mv, lst in movers.items():
                nv = max(lst, key=lambda t: t[0])[1]; dl = mwi3 @ (nv * off)
                for v in {v for i, f in enumerate(bm.faces) if isl[i] == mv for v in f.verts}: v.co += dl
                moved.append({'round': rnd, 'island': mv, 'faces': sum(1 for x in isl if x == mv), 'area_cm2': round(iarea[mv] * 1e4, 2),
                              'dir': [round(x, 3) for x in nv], 'overlap_cm2': round(sum(a_ for a_, _ in lst) * 1e4, 2)})
            bm.to_mesh(me); me.update(); bm.free()
        R['A'][n] = {'moved': moved, 'pairs_per_round': npairs, 'pairs_after': npairs[-1] if npairs and npairs[-1] == 0 else None, 'offset_mm': off * 1000}
        if R['A'][n]['pairs_after'] is None:
            bm = bmesh.new(); bm.from_mesh(me); left, _, _ = coinc_pairs(o, bm); bm.free()
            R['A'][n]['pairs_after'] = len([p for p in left.values() if p['area'] >= 1e-6])
        if moved: allowed.add(n); o['mhfix_p1'] = 'coincident islands moved out in %.1f mm steps (mesh-health sweep r1)' % (off * 1000)
    # ---------------------------------------------------------------- B inside-out closed islands
    R['B'] = {}
    for n in FLIP:
        o = D.objects.get(n)
        if o is None: R['B'][n] = 'missing'; continue
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); isl, k = islands(bm); bm.faces.ensure_lookup_table(); fl = []
        for g in range(k):
            fs = [f for i, f in enumerate(bm.faces) if isl[i] == g]
            closed = all(len(e.link_faces) == 2 for f in fs for e in f.edges)
            if closed and signed_vol(o, fs) < 0 and len(fs) in FLIP_SIZES[n.split('_')[1][:7]]:
                bmesh.ops.reverse_faces(bm, faces=fs); fl.append(len(fs))
        bm.to_mesh(me); me.update(); bm.free(); R['B'][n] = fl
        if fl: allowed.add(n); o['mhfix_p1'] = 'inside-out closed island(s) reversed (mesh-health sweep r1)'
    # ---------------------------------------------------------------- C folded / zero-area triangles
    R['C'] = {}; done = set(); tot = {'faces': 0, 'fixed': 0, 'fold_before': 0, 'fold_after': 0, 'zero_before': 0, 'zero_after': 0, 'unfixed': 0, 'sharp_tris': 0}
    for o in sorted(D.objects, key=lambda x: x.name):
        if o.type != 'MESH' or o.hide_render or o.name.startswith(('BAKE_', 'CUT', 'GSE_') + FROZEN): continue
        if o.name.startswith(COCKPIT) and o.name not in CK_CONFIRMED: continue      # cockpit left for the artist's model (the author 2026-11-24)
        me = o.data
        if me.name in done or o.modifiers or me.shape_keys or me.has_custom_normals: continue
        users = [x.name for x in D.objects if x.data == me]
        if any(u.startswith(FROZEN) or (u.startswith(COCKPIT) and u not in CK_CONFIRMED) for u in users): continue
        done.add(me.name)
        bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); bm.faces.ensure_lookup_table()
        lt = bm.calc_loop_triangles(); per = {}
        for tri in lt: per.setdefault(tri[0].face.index, []).append(tuple(l.vert.co for l in tri))
        bad = []
        for fi, tris in per.items():
            f = bm.faces[fi]
            if len(f.verts) < 4 or f.calc_area() < 1e-8: continue
            nf, nz, amin = eval_face_tris(tris, f.normal)
            if nf or nz: bad.append((f, (nf, nz, -amin)))
        if not bad: bm.free(); continue
        st = {'faces': len(bad), 'fixed': 0, 'fold_before': sum(s[0] for _, s in bad), 'zero_before': sum(s[1] for _, s in bad), 'fold_after': 0, 'zero_after': 0, 'unfixed': 0}
        st['sharp_tris'] = 0
        for f, cur in bad:
            b = best_method(f); pn = f.normal.copy()
            if b is None: st['unfixed'] += 1; st['fold_after'] += cur[0]; st['zero_after'] += cur[1]; continue
            res = bmesh.ops.triangulate(bm, faces=[f], quad_method=b[1], ngon_method=b[2]); st['fixed'] += 1
            st['fold_after'] += b[0][0]; st['zero_after'] += b[0][1]
            if b[0][0]:          # the polygon itself is folded: flat-shade the triangle(s) facing back (sharp edges) so its normals match it
                for t_ in res['faces']:
                    t_.normal_update()
                    if t_.calc_area() > 1e-10 and t_.normal.dot(pn) < -0.3:
                        for e in t_.edges: e.smooth = False
                        st['sharp_tris'] += 1
        if st['fixed']:
            bm.to_mesh(me); me.update(); allowed.update(users)
            for u in users: D.objects[u]['mhfix_p1_tri'] = '%d polygon(s) re-triangulated (folded / zero-area triangles), mesh-health sweep r1' % st['fixed']
        bm.free(); R['C'][me.name] = dict(st, users=users[:4], n_users=len(users))
        for k_ in tot: tot[k_] += st[k_]
    R['C_total'] = tot
    # ---------------------------------------------------------------- checks
    F1 = fp(); ch = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k)); R['changed'] = ch
    if set(ch) - allowed: R['problems'].append('unexpected changes: %s' % sorted(set(ch) - allowed)[:10])
    for n, v in R['A'].items():
        if isinstance(v, dict) and v['pairs_after']: R.setdefault('warn', []).append('%s still has %d coincident pairs' % (n, v['pairs_after']))
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('MHFIX_P1_DONE', R.get('ok'))
