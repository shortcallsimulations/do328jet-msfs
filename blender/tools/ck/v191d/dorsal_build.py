# DO328JET dorsal fin "wrinkle" candidates (the author 2026-11-17: night screenshot, the logo light shows streaks / a crease ahead of the
# fin root).  The main is never saved; the result is a review copy.
#   blender -b <main> --python dorsal_build.py -- <npz> <out.blend> <report.json> <MODE>      MODE = C1 | C2 | C3 | C4 | C5 | C6
# C1: geometry and UVs unchanged - EMP_DorsalFin gets new custom (corner) normals in the fin-root transition (STA 17.6-19.27, side walls
#     and lower shoulder, |n_x| > 0.5) from a thin-plate smoothing fit of the half-width x = F(STA, WL) per side (cloud protoC.py,
#     smoothing 1.0; blended in over STA 17.6-17.9, out over 19.13-19.27 and over |n_x| 0.5-0.7 at the crest; split-normal vertices keep
#     theirs).  Normals precomputed (dorsal_c1_normals.npz: loop vertex indices L, corner normals NC, vertex positions V of main
#     2a640e99), checked against this mesh before use.
# C2: C1 + the fin junction: (a) the dorsal's top-aft corner (STA >= 18.95, WL >= 5.0) moved out sideways onto the fin's leading-edge
#     skin, which stands 3-4 mm proud of it above the fin's cut (WL 5.2527) - the 'notch' at the top of the junction; (b) the dorsal's
#     normals over its last 0.15 m (and that corner) blended to the fin skin's own normals at the same height just aft of the cut
#     (STA 19.28) / at the same point - no shading seam along the junction.  EMP_Fin itself unchanged.  (C2 left a saw-tooth at the top.)
# C3: C1 + the junction as two smooth gap fields along the edges of the fin's cut box (top WL 5.2527 from the fin LE, aft STA
#     19.267): the dorsal's side moved out / in by the measured, smoothed gap to the fin skin, faded away from each edge; normals near
#     the edges blended to the fin skin's normal across the edge (end-cap corners untouched).  EMP_Fin unchanged.
# C4: C3 with the moves and normal blends faded out on the ridge (|n_x| 0.6 -> 0.85; bottom / ridge faces skipped).
# C5: C4 + no move above the cut (those vertices are inside the fin - C3 / C4 poked a nub through it) or at the LE corner (STA < 19.13),
#     and normal blends only towards fin normals within 30 deg of the corner's own (the fin LE faces forward: C3 / C4 dark pinch).
# C6 (after the author's OK on C5, 2026-11-18: 'fix the trace of the notch's top edge and the bulge'): npz dorsal_c6_shape.npz (protoD.py) =
#     the lower wall straightened between STA 17.9 and 19.2 (the GA flare bulge to 247 mm and the waist after it gone; base line
#     monotone 205 -> 229 mm, shoulder joint kept) + its thin-plate normals; then the C5 junction with the top-edge move run up to the LE
#     corner (STA 19.085 -> 19.10).  Built from the pre-C5 main (backup 2a640e99): only EMP_DorsalFin differs from the C5 main.
import bpy, bmesh, sys, os, json, hashlib, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
a = sys.argv[sys.argv.index('--') + 1:]; NPZ, OUT, REP = a[0], a[1], a[2]; MODE = a[3] if len(a) > 3 else 'C1'
R = {'main': bpy.data.filepath, 'mode': MODE, 'npz_md5': hashlib.md5(open(NPZ, 'rb').read()).hexdigest()}
z = np.load(NPZ); Lz, NC, Vz = z['L'], z['NC'].astype(np.float64), z['V']
o = bpy.data.objects['EMP_DorsalFin']; me = o.data
assert np.allclose(np.array(o.matrix_world), np.eye(4)), 'EMP_DorsalFin matrix_world is not identity'
L = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L)
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
assert len(L) == len(Lz) and np.array_equal(L, Lz), 'loop order differs from the npz'
dv = np.abs(co - Vz).max(); assert dv < 2e-6, 'vertex positions differ from the npz: %g' % dv
cn0 = np.array([tuple(n.vector) for n in me.corner_normals])
NC /= np.linalg.norm(NC, axis=1, keepdims=True)
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    return hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes()).hexdigest()[:12]
before = {ob.name: fp(ob) for ob in bpy.data.objects}
uvh = lambda: {l.name: hashlib.md5(np.array([d.uv[:] for d in l.data], np.float32).tobytes()).hexdigest()[:12] for l in me.uv_layers}
uv0 = uvh()
if MODE == 'C6':
    # C6: the npz (protoD.py) also carries new positions P - the lower wall between STA 17.9 and 19.2 straightened (no GA flare bulge /
    # waist; base line monotone, shoulder joint WL 4.25 kept) - and the corner normals NC of that shape; then the C5 junction on top
    Pz = z['P'].astype(np.float64); assert Pz.shape == co.shape
    R['bulge_moved'] = int((np.abs(Pz - co).max(1) > 1e-5).sum()); R['bulge_shift_mm_min_max'] = [float(((Pz[:, 0] - co[:, 0]) * np.sign(co[:, 0])).min() * 1000), float(((Pz[:, 0] - co[:, 0]) * np.sign(co[:, 0])).max() * 1000)]
    co = Pz; me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
ramp = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0.0, 1.0)
if MODE == 'C2':
    fin = bpy.data.objects['EMP_Fin']; assert np.allclose(np.array(fin.matrix_world), np.eye(4)), 'EMP_Fin matrix_world is not identity'
    fm = fin.data; fcn = [tuple(n.vector) for n in fm.corner_normals]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in fm.vertices], [tuple(p.vertices) for p in fm.polygons])
    def fin_hit(y, zz, side):
        """outer fin skin on one side (side +1 = +X) at (y, z): (half-width, smooth normal) or None"""
        loc, nrm, fi, dist = bvh.ray_cast(Vector((side * 1.0, y, zz)), Vector((-side, 0, 0)), 1.0)
        if loc is None or side * nrm.x <= 0.2: return None
        p = fm.polygons[fi]; w = poly_3d_calc([fm.vertices[i].co for i in p.vertices], loc)
        n = Vector((0, 0, 0))
        for k, li in enumerate(p.loop_indices): n += Vector(fcn[li]) * w[k]
        return side * loc.x, n.normalized()
    side = np.sign(co[:, 0]); side[side == 0] = 1
    # (a) the notch: gap to the fin skin, measured where the fin exists (WL >= 5.26) at the vertex's STA, faded down to WL 5.0 / STA 18.95
    move = np.zeros(len(co)); R['notch'] = []
    for i in np.where((co[:, 1] >= 18.95) & (co[:, 2] >= 5.0) & (np.abs(co[:, 0]) > 0.003))[0]:
        y, zz, s = co[i, 1], co[i, 2], side[i]
        h = fin_hit(y, max(zz, 5.27), s)
        if h is None: continue
        if zz >= 5.27: g = h[0] - abs(co[i, 0])
        else:   # below the cut: the dorsal's own half-width at 5.27 on this column vs the fin there
            col = np.where((np.abs(co[:, 1] - y) < 0.004) & (side == s) & (np.abs(co[:, 2] - 5.27) < 0.03))[0]
            if not len(col): continue
            j = col[np.argmin(np.abs(co[col, 2] - 5.27))]; g = h[0] - abs(co[j, 0])
        if not (0 < g < 0.010): continue
        f = ramp(zz, 5.0, 5.27) * ramp(y, 18.95, 19.10)
        move[i] = g * f
    R['notch_moved'] = int((move > 1e-5).sum()); R['notch_max_mm'] = float(move.max() * 1000)
    co2 = co.copy(); co2[:, 0] += side * move
    me.vertices.foreach_set('co', co2.astype(np.float32).ravel()); me.update()
    # (b) normals: blend to the fin skin's normal - last 0.15 m of the dorsal (sampled at STA 19.28 at the same height, just aft of the
    # cut) and the notch corner (sampled at the point itself)
    vw = np.zeros(len(co)); vn = np.zeros((len(co), 3))
    for i in np.where((co2[:, 1] >= 18.95) & (np.abs(co2[:, 0]) > 0.003))[0]:
        y, zz, s = co2[i, 1], co2[i, 2], side[i]
        w1 = ramp(y, 19.12, 19.25); w2 = ramp(y, 18.95, 19.10) if zz >= 5.27 else 0.0
        w = max(w1, w2)
        if w <= 0: continue
        h = fin_hit(y, zz, s) if zz >= 5.27 else fin_hit(19.28, zz, s)
        if h is None: continue
        vw[i] = w; vn[i] = h[1]
    for li in range(len(L)):
        w = vw[L[li]]
        if w > 0:
            m = (1 - w) * NC[li] + w * vn[L[li]]; NC[li] = m / np.linalg.norm(m)
    R['junction_normals_vertices'] = int((vw > 0).sum())
if MODE in ('C3', 'C4', 'C5', 'C6'):
    SW = MODE in ('C4', 'C5', 'C6'); C5 = MODE in ('C5', 'C6')     # C4: moves / normal blends only on side-facing parts (C3 pinched the ridge where it meets the fin LE)
    # the fin junction, done as two smooth gap fields along the edges of the fin's cut box (CUT_DorsalV3: up to WL 5.2527, aft edge
    # STA 19.267): the dorsal sits a few mm inside the fin skin along both edges -> a step outline ('notch' + vertical line)
    fin = bpy.data.objects['EMP_Fin']; assert np.allclose(np.array(fin.matrix_world), np.eye(4)), 'EMP_Fin matrix_world is not identity'
    fm = fin.data; fcn = [tuple(n.vector) for n in fm.corner_normals]
    fbvh = BVHTree.FromPolygons([v.co.copy() for v in fm.vertices], [tuple(p.vertices) for p in fm.polygons])
    dbvh = BVHTree.FromPolygons([Vector(c) for c in co], [tuple(p.vertices) for p in me.polygons])
    ZC, YC = 5.2527, 19.267
    def hit(bvh, mesh, cns, y, zz, s, want_n=False):
        loc, nrm, fi, dist = bvh.ray_cast(Vector((s * 1.0, y, zz)), Vector((-s, 0, 0)), 1.0)
        if loc is None or s * nrm.x <= 0.2: return None
        if not want_n: return s * loc.x
        p = mesh.polygons[fi]; w = poly_3d_calc([mesh.vertices[i].co for i in p.vertices], loc)
        n = Vector((0, 0, 0))
        for k, li in enumerate(p.loop_indices): n += Vector(cns[li]) * w[k]
        return s * loc.x, n.normalized()
    def smooth(a, k=5):
        b = a.copy(); ok = ~np.isnan(a)
        for i in range(len(a)):
            sl = slice(max(0, i - k), i + k + 1); m = ok[sl]
            if m.any(): b[i] = np.mean(a[sl][m])
        return b
    side = np.sign(co[:, 0]); side[side == 0] = 1
    ys = np.arange(19.06, YC + 1e-9, 0.004); zs = np.arange(3.40, ZC + 1e-9, 0.01)
    G = {}
    for s in (1, -1):
        gt = np.array([np.nan if (hit(fbvh, fm, fcn, y, ZC + 0.009, s) is None or hit(dbvh, me, None, y, ZC + 0.009, s) is None)
                       else hit(fbvh, fm, fcn, y, ZC + 0.009, s) - hit(dbvh, me, None, y, ZC + 0.009, s) for y in ys])
        ga = np.array([np.nan if (hit(fbvh, fm, fcn, YC + 0.003, zz, s) is None or hit(dbvh, me, None, YC - 0.001, zz, s) is None)
                       else hit(fbvh, fm, fcn, YC + 0.003, zz, s) - hit(dbvh, me, None, YC - 0.001, zz, s) for zz in zs])
        G[s] = (np.clip(smooth(gt), -0.006, 0.010), np.clip(smooth(ga), -0.006, 0.010))
        R['gap_top_mm_%+d' % s] = [round(float(v) * 1000, 2) for v in gt[::5] if not np.isnan(v)]
        R['gap_aft_mm_%+d' % s] = [round(float(v) * 1000, 2) for v in ga[::10] if not np.isnan(v)]
    # move: per vertex the larger of the two edge fields, faded away from the edge; only side-facing vertices (|n_x| > 0.3)
    vno = np.zeros_like(co)
    for li, vi in enumerate(L): vno[vi] += cn0[li]
    vno /= np.linalg.norm(vno, axis=1, keepdims=True) + 1e-12
    off = np.zeros(len(co))
    for i in np.where((co[:, 1] >= 18.95) & (np.abs(vno[:, 0]) > 0.3))[0]:
        y, zz, s = co[i, 1], co[i, 2], side[i]
        gt, ga = G[s]
        a1 = np.interp(y, ys, np.nan_to_num(gt)) * ramp(zz, 4.95, ZC) * ramp(y, 18.95, 19.09)
        a2 = np.interp(min(zz, ZC), zs, np.nan_to_num(ga)) * ramp(y, 19.0, YC - 0.005)
        if C5: a1 *= (1 - ramp(zz, ZC + 0.005, ZC + 0.03)) * (ramp(y, 19.085, 19.10) if MODE == 'C6' else ramp(y, 19.09, 19.13))   # C5: not above the cut (inside the fin), not at the LE corner; C6: up to the LE corner (the trace)
        off[i] = (a1 if abs(a1) > abs(a2) else a2) * (ramp(abs(vno[i, 0]), 0.6, 0.85) if SW else 1.0)
    co3 = co.copy(); co3[:, 0] += side * off
    me.vertices.foreach_set('co', co3.astype(np.float32).ravel()); me.update()
    R['junction_moved'] = int((np.abs(off) > 1e-5).sum()); R['junction_move_mm_min_max'] = [float(off.min() * 1000), float(off.max() * 1000)]
    # normals: blend the side corners near the edges to the fin skin's own normal across the edge
    lp = np.zeros(len(L), np.int32)
    for p in me.polygons:
        for li in p.loop_indices: lp[li] = p.index
    fny = np.array([abs(p.normal.y) for p in me.polygons]); fnx = np.array([abs(p.normal.x) for p in me.polygons])
    nn = 0
    for i in np.where((co3[:, 1] >= 18.95) & (np.abs(co3[:, 0]) > 0.002))[0]:
        y, zz, s = co3[i, 1], co3[i, 2], side[i]
        wa = ramp(y, 19.12, YC - 0.005) if zz <= ZC else 0.0
        wt = ramp(zz, 5.10, ZC) * ramp(y, 18.95, 19.09)
        if max(wa, wt) <= 0: continue
        ha = hit(fbvh, fm, fcn, YC + 0.003, zz, s, True) if wa > 0 else None
        ht = hit(fbvh, fm, fcn, y, max(zz, ZC + 0.009), s, True) if wt > 0 else None
        tgt = None
        if ha and ht: tgt = (ha[1] * wa + ht[1] * wt).normalized(); w = max(wa, wt)
        elif ha: tgt = ha[1]; w = wa
        elif ht: tgt = ht[1]; w = wt
        if tgt is None: continue
        for li in np.where(L == i)[0]:
            if fny[lp[li]] > 0.9: continue            # the end cap (inside the fin)
            if SW and fnx[lp[li]] < 0.3: continue     # C4: bottom / ridge faces
            wl = w * (ramp(abs(NC[li][0]), 0.6, 0.85) if SW else 1.0)
            if C5:   # only towards a fin normal within 30 deg of the corner's own (the fin LE faces forward - C3 / C4 pinch)
                dang = np.degrees(np.arccos(np.clip(float(np.dot(NC[li], np.array(tgt))), -1, 1)))
                wl *= max(0.0, 1 - dang / 30.0)
            if wl <= 0: continue
            m = (1 - wl) * NC[li] + wl * np.array(tgt); NC[li] = m / np.linalg.norm(m); nn += 1
    R['junction_normal_corners'] = nn
ang = np.degrees(np.arccos(np.clip(np.sum(NC * cn0, 1), -1, 1)))
R['corners'] = len(L); R['changed_gt_0.05deg'] = int((ang > 0.05).sum()); R['max_change_deg'] = float(ang.max())
me.normals_split_custom_set([tuple(n) for n in NC]); me.update()
cn1 = np.array([tuple(n.vector) for n in me.corner_normals])
res = np.degrees(np.arccos(np.clip(np.sum(cn1 * NC, 1), -1, 1)))
R['applied_residual_deg_max'] = float(res.max())
after = {ob.name: fp(ob) for ob in bpy.data.objects}
R['objects_changed'] = [k for k in before if before[k] != after[k]]
R['uv_unchanged'] = uv0 == uvh()
o['dorsal_' + MODE.lower()] = ('v1.91d candidate %s 2026-11-18: custom normals in the fin-root transition from a thin-plate smoothing fit%s '
                               '(UVs unchanged; dorsal_build.py, npz %s)') % (MODE, ' + the fin junction notch / normals' if MODE in ('C2', 'C3', 'C4', 'C5', 'C6') else ' (geometry unchanged)', R['npz_md5'][:8])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out'] = OUT; R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1)
print('DORSAL_BUILD_DONE', json.dumps(R))
