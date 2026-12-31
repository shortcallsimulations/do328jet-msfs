# s3 squawk 3a - cargo (baggage) door opening "slight gap in the geometry".  Review copy from the main (never saved):
#   blender -b <main.blend> --python cargo_build.py -- <out.blend> <report.json>
# Found 2026-11-18 (ray scan cargo_gap_scan / sections, door open):
#  A. FORWARD EDGE SLOT: the skin's cut-out forward edge is at STA ~15.322 but the jamb tunnel's forward wall (BAG_Jamb, M_BagTrim) sits at
#     STA 15.3465 (it has to stay aft of the partition CAB_PartitionAft 15.316-15.345).  The ~2.5 cm strip of the opening forward of the
#     wall is open: from outside you look past the wall into the space between the partition and the skin, and on into the cabin (liner,
#     the last seat row).  Full height of the forward edge (WL ~1.7-3.3).
#     Fix: a trim flange on BAG_Jamb closing the strip at the skin's inner surface, from the skin cut face to the wall's outboard edge,
#     every 1 cm of WL (M_BagTrim; UVs = the wall's own, 2 cm inboard of its edge).
#  B. HEADER: two frames (CAB_Frames, STA ~15.61 and ~15.95) end 0.5-2 mm BELOW the jamb header surface -> frame colour flickering
#     through the header.  Fix: those frame vertices lifted to 3 mm above the header.
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri, barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r1b'}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes() + np.array([len(m.polygons)], np.int64).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
def slicer(me, box):
    """triangles of the mesh inside box (world = local: identity matrices checked)"""
    me.calc_loop_triangles()
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    tv = np.zeros(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tp = np.zeros(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
    T = co[tv]
    lo = np.array([b[0] for b in box]); hi = np.array([b[1] for b in box])
    keep = np.all((T.max(1) >= lo) & (T.min(1) <= hi), axis=1)
    return T[keep], tp[keep]
def section_z(T, z):
    segs = []
    d = T[:, :, 2] - z
    for t, dd in zip(T, d):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dd[i] > 0) != (dd[j] > 0):
                s = dd[i] / (dd[i] - dd[j]); pts.append(t[i] + s * (t[j] - t[i]))
        if len(pts) == 2: segs.append((pts[0], pts[1]))
    return segs
try:
    R['main_md5'] = md5(bpy.data.filepath)
    for n in ('FUS_Fuselage', 'BAG_Jamb', 'CAB_Frames'):
        o = bpy.data.objects[n]
        if o.matrix_world != o.matrix_world.Identity(4) or len(o.modifiers): R['problems'].append(n + ': not identity / has modifiers')
    before = {ob.name: fp(ob) for ob in bpy.data.objects}
    fus = bpy.data.objects['FUS_Fuselage'].data; jam = bpy.data.objects['BAG_Jamb'].data
    BOX = ((0.55, 1.30), (15.25, 15.40), (1.55, 3.50))
    TF, _ = slicer(fus, BOX); TJ, TJp = slicer(jam, BOX)
    # ---------------------------------------------------------------- A. forward slot flange
    lv = []
    for z in np.arange(1.600, 3.451, 0.010):
        sf = section_z(TF, z); sj = section_z(TJ, z)
        cut = [s for s in sf if all(15.29 <= p[1] <= 15.34 for p in s) and abs(s[0][0] - s[1][0]) > 3 * abs(s[0][1] - s[1][1])
               and 0.004 < np.linalg.norm(s[0] - s[1]) < 0.05 and min(s[0][0], s[1][0]) > 0.6]
        wall = [s for s in sj if all(15.340 <= p[1] <= 15.353 for p in s)]
        if not cut or not wall: continue
        c = max(cut, key=lambda s: s[0][1] + s[1][1])
        ps_in = c[0] if c[0][0] < c[1][0] else c[1]; ps_out = c[1] if c[0][0] < c[1][0] else c[0]
        wp = [p for s in wall for p in s]; pj = max(wp, key=lambda p: p[0]); pm = min(wp, key=lambda p: p[0])
        gap = pj[1] - ps_in[1]
        if gap > 0.003 and abs(pj[0] - ps_in[0]) < 0.03:
            lv.append({'z': float(z), 'ps_in': ps_in.tolist(), 'ps_out': ps_out.tolist(), 'pj': pj.tolist(), 'pm': pm.tolist(), 'gap_mm': round(gap * 1000, 1)})
    R['slot_levels'] = len(lv)
    if lv:
        R['slot'] = {'wl': [lv[0]['z'], lv[-1]['z']], 'gap_mm': [min(l['gap_mm'] for l in lv), max(l['gap_mm'] for l in lv)],
                     'sample': [{k: (round(v, 4) if isinstance(v, float) else [round(x, 4) for x in v]) for k, v in l.items()} for l in lv[::30]]}
        # continuous run only (levels 1 cm apart)
        runs = [[lv[0]]]
        for l in lv[1:]:
            if abs(l['z'] - runs[-1][-1]['z'] - 0.01) < 0.002: runs[-1].append(l)
            else: runs.append([l])
        R['slot_runs'] = [[r[0]['z'], r[-1]['z'], len(r)] for r in runs]
        # r1b: a smooth ribbon instead of per-level section points (r1 came out saw-toothed): for every 5 mm of WL in the slot run,
        # front edge STA 15.317 (under the skin, forward of its cut face) -> back edge STA 15.347 (0.5 mm past the wall), both 1 mm inside
        # the skin's inner surface (ray-cast at STA 15.28 / 15.30 just forward of the cut-out, extrapolated aft); one UV point inside the
        # wall's trim island (uniform trim colour, no island edge sampled).
        o = bpy.data.objects['BAG_Jamb']; me = o.data
        fb = BVHTree.FromPolygons([v.co.copy() for v in fus.vertices], [list(p.vertices) for p in fus.polygons if
              any(15.2 < fus.vertices[i].co.y < 15.4 and fus.vertices[i].co.x > 0.5 for i in p.vertices)])
        def x_in(y, z):
            h = fb.ray_cast(Vector((0.45, y, z)), Vector((1, 0, 0)), 1.2)
            return None if h[0] is None else h[0].x
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        uvl = bm.loops.layers.uv['UV_TEX']
        mi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_BagTrim'][0]
        wallf = [f for f in bm.faces if f.material_index == mi and all(15.340 <= v.co.y <= 15.353 for v in f.verts)]
        wv = []; wt = []; wl = []
        for f in wallf:
            ls = list(f.loops)
            for i in range(1, len(ls) - 1):
                tri = (ls[0], ls[i], ls[i + 1]); base = len(wv); wv += [l.vert.co.copy() for l in tri]; wt.append((base, base + 1, base + 2)); wl.append(tri)
        wb = BVHTree.FromPolygons(wv, wt, all_triangles=True)
        mid = [l for l in lv if abs(l['z'] - 2.45) < 0.006][0]
        q = Vector(mid['pj']) + (Vector(mid['pm']) - Vector(mid['pj'])).normalized() * 0.03
        loc, nrm, idx, dq = wb.find_nearest(q); tri = wl[idx]; A_, B_, C_ = (Vector(wv[wt[idx][k]]) for k in range(3))
        u3 = [Vector((l[uvl].uv.x, l[uvl].uv.y, 0)) for l in tri]; qq = barycentric_transform(loc, A_, B_, C_, *u3); UVP = Vector((qq.x, qq.y))
        z0 = min(r[0]['z'] for r in runs if len(r) > 1) - 0.005; z1 = max(r[-1]['z'] for r in runs if len(r) > 1) + 0.005
        prev = None; nf = 0; xs = []
        for z in np.arange(z0, z1 + 1e-6, 0.005):
            a1 = x_in(15.28, z); a2 = x_in(15.30, z)
            if a1 is None or a2 is None: prev = None; continue
            sl = (a2 - a1) / 0.02
            xf = a2 + sl * (15.317 - 15.30) - 0.001; xb = a2 + sl * (15.347 - 15.30) - 0.001; xs.append((round(z, 3), round(xf, 4), round(xb, 4)))
            A = bm.verts.new(Vector((xf, 15.317, z))); B = bm.verts.new(Vector((xb, 15.347, z)))
            if prev:
                f = bm.faces.new((prev[0], prev[1], B, A)); f.material_index = mi; f.normal_update()
                if f.normal.x < 0: f.normal_flip()
                for lo_ in f.loops: lo_[uvl].uv = UVP
                f.smooth = False; nf += 1
            prev = (A, B)
        bm.to_mesh(me); me.update(); bm.free()
        o['cargo_gap_r1'] = 'v1.92 2026-11-18 (r1b): forward slot flange, %d faces, STA 15.317 -> 15.347 just inside the skin, WL %.3f-%.3f; s3 squawk 3a' % (nf, z0, z1)
        R['flange'] = {'faces': nf, 'wl': [round(z0, 3), round(z1, 3)], 'uv_point': [round(UVP.x, 5), round(UVP.y, 5)], 'x_samples': xs[::25]}
    # ---------------------------------------------------------------- B. frames under the header
    jb = BVHTree.FromPolygons([v.co.copy() for v in jam.vertices], [list(p.vertices) for p in jam.polygons])   # jam already has the flange (outboard, below 1.17 m - not in the header area)
    fr = bpy.data.objects['CAB_Frames'].data
    lifted = []
    for v in fr.vertices:
        x, y, z = v.co
        if not (0.60 <= x <= 0.92 and 15.36 <= y <= 16.26 and 3.20 <= z <= 3.50): continue
        hit = jb.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, 1)), 0.6)
        if hit[0] is None: continue
        zj = hit[0].z
        if zj - 0.012 <= z <= zj + 0.0025:
            lifted.append((v.index, round((zj + 0.003 - z) * 1000, 2), round(y, 3))); v.co.z = zj + 0.003
    fr.update()
    R['frames_lifted'] = {'n': len(lifted), 'max_mm': max([l[1] for l in lifted], default=0), 'stas': sorted(set(round(l[2], 2) for l in lifted))}
    if lifted: bpy.data.objects['CAB_Frames']['cargo_gap_r1'] = 'v1.92 2026-11-18: %d vertices under the baggage door header lifted to header + 3 mm' % len(lifted)
    after = {ob.name: fp(ob) for ob in bpy.data.objects}
    R['objects_changed'] = sorted(k for k in before if before[k] != after[k])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
    R['out'] = OUT; R['out_md5'] = md5(OUT)
except Exception:
    R['problems'].append(traceback.format_exc())
R['t1'] = time.strftime('%Y-%m-%d %H:%M:%S')
json.dump(R, open(REP, 'w'), indent=1); print('CARGO_BUILD_DONE', json.dumps(R)[:2500], flush=True)
