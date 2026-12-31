# FUSELAGE texture set - stretched wall UVs fix r1c (2026-11-13; r1b: one UV island per stretched polygon; r1c: non-skin faces -> one UV point; the author: paint kit "Fix first" - the door / hatch edge faces whose UV_TEX
# spans the sheet would draw as stray lines on the paint-kit template and sample random colours when the doors are open).
# Background on the main file, saves a REVIEW COPY (+ .json with base / new md5 for tools\ck\v112\_v112_swap.py). Main never saved.
#   blender -b <main.blend> --python fus_uvfix_r1.py -- <out.blend>
# Per target object (the 8 objects with stretched FUSELAGE-set polygons):
#   stretched = polygon on a set-material slot (not tex_keep) whose UV_TEX extent > 300 px at 8K - wall faces bridging the outer-skin island
#   and an inner island (556 of the 672 exported tris have every corner UV equal to a neighbour's: the seam runs through them)
#   each loop of a stretched polygon gets the UV of the NEAREST POINT on the object's own non-stretched set polygons (barycentric on that
#   triangle); for the door / hatch skins (M_Door objects) only the OUTWARD-facing ones (frame 0 = closed, normal . radial > 0.3) so the edge
#   takes the outer skin's (livery) colour, like paint wrapping the edge.  The wall then lies along the island edge in UV (no area, no stretch).
# Nothing else changes (positions, topology, other UVs, materials) - checked: loop count, other loops' UVs byte-identical.
import bpy, sys, os, json, re, ast, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'objects': {}}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = md5(D.filepath)
SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
def lit(name):
    m = re.search(r'^' + name + r'\s*=\s*', SRC, re.M); i = m.end(); op = SRC[i]; cl = {'{': '}', '[': ']', '(': ')'}[op]; dep = 0; j = i; ins = None
    while True:
        c = SRC[j]
        if ins:
            if c == '\\': j += 1
            elif c == ins: ins = None
        elif c in '\'"': ins = c
        elif c == '#': j = SRC.index('\n', j); continue
        elif c == op: dep += 1
        elif c == cl:
            dep -= 1
            if dep == 0: break
        j += 1
    return ast.literal_eval(SRC[i:j + 1])
KEEP = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'): KEEP |= set(lit(nm))
KEEP |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP or m.diffuse_color[3] < 0.999 or any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
T = ['DOOR_Main_L', 'HATCH_TypeIII_L', 'HATCH_TypeIII_R', 'DOOR_MainRailsStowed_L', 'FUS_DoorFrameMain_L', 'FUS_FR1Bulkhead', 'DOOR_MainStructure_L', 'DOOR_MainStairs_L']
OUTWARD = {'DOOR_Main_L', 'HATCH_TypeIII_L', 'HATCH_TypeIII_R', 'DOOR_MainStructure_L'}
NPX = 8192; LIM = 300
try:
    bpy.context.scene.frame_set(0)
    TS = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
    fus = set(TS['FUSELAGE']['objects'])
    for n in T:
        o = D.objects[n]; me = o.data; rep = {}
        if n not in fus: raise RuntimeError(n + ' not in the FUSELAGE set')
        if me.users > 1: raise RuntimeError(n + ' mesh shared')
        uv = me.uv_layers.get('UV_TEX')
        L = np.empty(len(me.loops) * 2, np.float32); uv.data.foreach_get('uv', L); L = L.reshape(-1, 2); L0 = L.copy()
        npl = len(me.polygons)
        ls = np.empty(npl, np.int64); me.polygons.foreach_get('loop_start', ls); lt = np.empty(npl, np.int64); me.polygons.foreach_get('loop_total', lt)
        mi = np.empty(npl, np.int64); me.polygons.foreach_get('material_index', mi)
        setslot = np.array([not tex_keep(me.materials[i]) if i < len(me.materials) else True for i in mi])
        ext = np.array([float(np.ptp(L[s:s + t], axis=0).max()) for s, t in zip(ls, lt)]) * NPX
        st = setslot & (ext > LIM)
        rep['stretched_polys'] = int(st.sum()); rep['ext_max_before_px'] = round(float(ext[st].max()), 1) if st.any() else 0
        if not st.any(): R['objects'][n] = rep; continue
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
        cand = setslot & ~st
        if n in OUTWARD:
            Mw = np.array(o.matrix_world); pc = np.empty(npl * 3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
            pn = np.empty(npl * 3); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
            cw = pc @ Mw[:3, :3].T + Mw[:3, 3]; nw = pn @ np.linalg.inv(Mw[:3, :3]); nw /= np.maximum(np.linalg.norm(nw, axis=1), 1e-12)[:, None]
            rad = np.stack([cw[:, 0], np.zeros(npl), cw[:, 2] - 2.45], 1); rad /= np.maximum(np.linalg.norm(rad, axis=1), 1e-12)[:, None]
            cand &= (nw * rad).sum(1) > 0.3
        rep['candidate_polys'] = int(cand.sum())
        # r1b: UV islands of the candidate polygons (shared edge with the same UV at both ends); every stretched polygon picks ONE island
        # among the islands touching its corners (door / hatch skins: the island with the most outward-facing area; others: the biggest),
        # then each corner snaps to the nearest point of THAT island (the first r1 run snapped every corner to its own island = no change)
        par = np.arange(npl)
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        ekey = {}
        for p in np.nonzero(cand)[0]:
            s0, t0 = ls[p], lt[p]
            for k in range(t0):
                la, lb = s0 + k, s0 + (k + 1) % t0; va, vb = lv[la], lv[lb]
                key = (va, vb) if va < vb else (vb, va); ua, ub = (L0[la], L0[lb]) if va < vb else (L0[lb], L0[la])
                tag = (key, round(float(ua[0]), 6), round(float(ua[1]), 6), round(float(ub[0]), 6), round(float(ub[1]), 6))
                if tag in ekey:
                    ra, rb = find(p), find(ekey[tag])
                    if ra != rb: par[ra] = rb
                else: ekey[tag] = p
        isl = np.array([find(p) for p in range(npl)])
        pa = np.empty(npl); me.polygons.foreach_get('area', pa)
        if n in OUTWARD: score_poly = np.where(cand, pa, 0.0)                     # cand is already outward-only here
        else: score_poly = np.where(cand, pa, 0.0)
        iscore = {}
        for p in np.nonzero(cand)[0]: iscore[isl[p]] = iscore.get(isl[p], 0.0) + score_poly[p]
        vpolys = {}
        for p in np.nonzero(cand)[0]:
            for li in range(ls[p], ls[p] + lt[p]): vpolys.setdefault(int(lv[li]), set()).add(int(p))
        me.calc_loop_triangles()
        ntri = len(me.loop_triangles)
        tl = np.empty(ntri * 3, np.int64); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
        tp = np.empty(ntri, np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
        BV = {}
        def island_bvh(ii):
            if ii not in BV:
                ct = np.nonzero(cand[tp] & (isl[tp] == ii))[0]; tv = lv[tl[ct]]
                BV[ii] = (BVHTree.FromPolygons([Vector(v) for v in co], [tuple(map(int, t)) for t in tv], all_triangles=True), ct)
            return BV[ii]
        dists = []; nch = 0; nopick = 0; ndeg = [0]
        # neighbours through shared vertices; a wall strip can be a chain of stretched polygons (no candidate at a corner): grow 2 rings
        for p in np.nonzero(st)[0]:
            verts = {int(lv[li]) for li in range(ls[p], ls[p] + lt[p])}
            cands = set()
            for v in verts: cands |= vpolys.get(v, set())
            if not cands:
                # nearest candidate polygon centre in 3D
                pc0 = co[list(verts)].mean(0); pcs = np.empty(npl * 3); me.polygons.foreach_get('center', pcs); pcs = pcs.reshape(-1, 3)
                ci = np.nonzero(cand)[0]; cands = {int(ci[np.argmin(np.linalg.norm(pcs[ci] - pc0, axis=1))])}; nopick += 1
            ii = max({isl[q] for q in cands}, key=lambda x: iscore.get(x, 0.0))
            bvh, ct = island_bvh(ii)
            pts = [Vector(co[lv[li]]) for li in range(ls[p], ls[p] + lt[p])]
            if n not in OUTWARD:      # r1c: big interior faces (jamb walls, stair sides, rails): ONE UV point = constant colour (r1b spread
                cen = sum(pts, Vector()) / len(pts); pts = [cen] * len(pts)   # them over a patch -> livery stripes on the Memphis airstair)
            for li, X in zip(range(ls[p], ls[p] + lt[p]), pts):
                hit = bvh.find_nearest(X)
                if hit[0] is None: raise RuntimeError(n + ': nearest failed')
                loc, _, k, dist = hit; t3 = tl[ct[k]]
                A, B, C = (Vector(co[lv[j]]) for j in t3)
                uA, uB, uC = (Vector((float(L0[j, 0]), float(L0[j, 1]), 0.0)) for j in t3)
                u = barycentric_transform(loc, A, B, C, uA, uB, uC)
                if not all(map(np.isfinite, (u.x, u.y))):        # degenerate (zero-area) island triangle -> UV of its nearest corner
                    j = min(range(3), key=lambda q: ((A, B, C)[q] - loc).length); u = (uA, uB, uC)[j]; ndeg[0] += 1
                L[li] = (u.x, u.y); dists.append(dist); nch += 1
        rep['degenerate_fallback'] = ndeg[0]
        rep['islands'] = int(len(set(isl[cand]))); rep['no_neighbour_polys'] = nopick
        uv.data.foreach_set('uv', L.ravel())
        me.update()
        ext2 = np.array([float(np.ptp(L[s:s + t], axis=0).max()) for s, t in zip(ls, lt)]) * NPX
        e3 = np.array([float(np.ptp(co[lv[s:s + t]], axis=0).max()) for s, t in zip(ls, lt)])     # 3D extent (m)
        lim2 = np.maximum(LIM, e3 * 800.0)                                                       # template scale ~150-700 px/m
        other = np.ones(len(L), bool)
        for p in np.nonzero(st)[0]: other[ls[p]:ls[p] + lt[p]] = False
        # loops shared with non-stretched polygons keep their UV (loops are per polygon in Blender, so 'other' loops are untouched by design)
        rep.update({'loops_changed': nch, 'snap_dist_mm_p50_p95_max': [round(float(x) * 1000, 1) for x in np.percentile(dists, [50, 95, 100])],
                    'ext_max_after_px': round(float(ext2[st].max()), 1), 'still_stretched': int((st & (ext2 > lim2)).sum()), 'e3_max_m': round(float(e3[st].max()), 3),
                    'other_loops_identical': bool(np.array_equal(L[other], L0[other])), 'uv_in_range': bool((L[~other] >= -1e-6).all() and (L[~other] <= 1 + 1e-6).all())})
        o['uv_fix'] = 'fusuv r1 2026-11-13: %d stretched FUSELAGE wall polygons snapped to the nearest %s UV (fus_uvfix_r1.py)' % (int(st.sum()), 'outer-skin' if n in OUTWARD else 'own-surface')
        R['objects'][n] = rep
    bad = [n for n, r_ in R['objects'].items() if r_.get('still_stretched') or not r_.get('other_loops_identical', True) or not r_.get('uv_in_range', True)]
    if bad: raise RuntimeError('checks failed: %s' % bad)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['new_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('FUSUV_DONE', R.get('ok'))
