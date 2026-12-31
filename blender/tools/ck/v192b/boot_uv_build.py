# DO328JET wing de-icer boots - UV fix for the root extension (v1.79, |BL| 0.96-1.36) and the pylon bridge (v1.81, |BL| 3.39-3.72)
# (s3 squawk 1, "boot stripes still there": white spanwise lines at the root and over the pylon, Short Call livery front shot).  r1c.
# CAUSE (2026-11-18, cloud segcheck.py on DO328_WNG_ALBD e78d19b1): the faces of both add-ons got UVs copied PER VERTEX from the boot's
# end ring.  Where an end-ring vertex sits on a UV seam the copy took one side, so ~100 root and ~80-90 bridge faces per side carry a UV
# line / sliver 100-4,400 px long straight across the WNG map (white wing paint) -> white spanwise lines at those chord positions, even
# at full resolution (the v1.85 'no band' check sampled the loop UVs only, never along the lines).  The rest sample the island's end-edge
# texels only (bleed at the mips).
# FIX: every face of the two add-ons gets real UVs from the boot surface next to it.  Its corners are moved along the boot's centre line
# (ring centroids - the root is swept) INTO the boot: root +0.50 m -> |BL| 1.46-1.86; bridge inner half -0.265 m -> 3.125-3.29, outer
# half +0.265 m -> 3.82-3.985 (0.10 m clear of the old end rings), projected onto the original boot faces (BVH), and take the UV there
# (barycentric).  All corners of a face must come from ONE UV island and sample boot colour (checked on the shipped map, full res + mip 2),
# else the shift is nudged in 2 cm steps; failing that (end caps, a few rim faces) the face is collapsed onto one point in the middle of a
# boot crown (dark at every mip).  Same orientation (a translation, not a mirror).  Geometry, the other faces, the other objects:
# unchanged.  The boot's UV islands / the paint kit template: unchanged (the fixed faces only overlap the boot interior).
# Background, the main is never saved:  blender -b <main.blend> --python boot_uv_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri, barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'r1d'}
TEX = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_WNG_ALBD.PNG"
LUM_MAX = 0.45            # validation only (shipped Short Call map): boot ~0.17, wing paint ~0.9
REGIONS = [('root', 0.95, 1.365, lambda c: +0.50),
           ('bridge', 3.385, 3.725, lambda c: -0.265 if c < 3.555 else +0.265)]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(ob):
    if ob.type != 'MESH': return None
    m = ob.data; c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c)
    h = hashlib.md5(c.tobytes() + np.array(ob.matrix_world, np.float32).tobytes())
    for l in m.uv_layers:
        u = np.zeros(len(m.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    return h.hexdigest()[:12]
try:
    R['main_md5'] = md5(bpy.data.filepath); R['tex_md5'] = md5(TEX)
    im = bpy.data.images.load(TEX); _n = len(im.pixels); Wt, Ht = im.size
    assert _n == Wt * Ht * 4 and Wt == 4096, (Wt, Ht, _n)
    px = np.zeros(Wt * Ht * 4, np.float32); im.pixels.foreach_get(px)
    lum0 = px.reshape(Ht, Wt, 4)[:, :, :3].mean(-1)                       # row 0 = bottom (v = 0)
    del px
    mip = [lum0]
    for _ in range(5): m_ = mip[-1]; mip.append(0.25 * (m_[0::2, 0::2] + m_[1::2, 0::2] + m_[0::2, 1::2] + m_[1::2, 1::2]))
    def lum(uv, k=0):
        m_ = mip[k]; h, w = m_.shape
        return float(m_[min(h - 1, max(0, int(uv.y * h))), min(w - 1, max(0, int(uv.x * w)))])
    before = {ob.name: fp(ob) for ob in bpy.data.objects}
    for nm in ('WING_DeiceBoot_L', 'WING_DeiceBoot_R'):
        o = bpy.data.objects[nm]; me = o.data; Mw = o.matrix_world.copy()
        sg = 1.0 if nm.endswith('_L') else -1.0
        mi = [i for i, m in enumerate(me.materials) if m and m.name == 'M_DeiceBoot'][0]
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        uvl = bm.loops.layers.uv['UV_TEX']
        W = [Mw @ v.co for v in bm.verts]
        span = lambda p: p.x * sg
        def uv_area(f):
            p = [l[uvl].uv for l in f.loops]; s = 0.0
            for i in range(len(p)): s += p[i].x * p[(i + 1) % len(p)].y - p[(i + 1) % len(p)].x * p[i].y
            return abs(s) / 2
        def uv_ext(f):
            u = [l[uvl].uv for l in f.loops]; return max((x - y).length for x in u for y in u) * 4096
        fix, boot = [], []
        for f in bm.faces:
            if f.material_index != mi: continue
            c = span(Mw @ f.calc_center_median())
            reg = [r for r in REGIONS if r[1] <= c <= r[2]]
            if reg: fix.append((f, reg[0], c)); continue                 # every face of the root extension / bridge (their UVs are copies)
            if uv_area(f) > 1e-10 and uv_ext(f) < 200: boot.append(f)    # reference: the real boot faces
        old_ext = sorted(uv_ext(f) for f, r, c in fix)
        # UV islands of the reference faces (edge-connected with matching UVs at both ends)
        par = {f.index: f.index for f in boot}
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for f in boot:
            for l in f.loops:
                e = l.edge
                for g in e.link_faces:
                    if g is f or g.index not in par: continue
                    if all(([x for x in f.loops if x.vert == v][0][uvl].uv - [x for x in g.loops if x.vert == v][0][uvl].uv).length < 1e-6 for v in e.verts):
                        par[find(f.index)] = find(g.index)
        isl = {f.index: find(f.index) for f in boot}
        bvh = BVHTree.FromPolygons(W, [[v.index for v in f.verts] for f in boot])
        tris = {}
        for f in boot:
            ls = list(f.loops); tris[f.index] = [(ls[0], ls[i], ls[i + 1]) for i in range(1, len(ls) - 1)]
        def uv_at(f, p):
            best = None
            for t in tris[f.index]:
                A, B, Cc = (W[l.vert.index] for l in t)
                cp = closest_point_on_tri(p, A, B, Cc); d = (cp - p).length
                if best is None or d < best[0]: best = (d, cp, t, A, B, Cc)
            d, cp, t, A, B, Cc = best
            u3 = [Vector((l[uvl].uv.x, l[uvl].uv.y, 0.0)) for l in t]
            q = barycentric_transform(cp, A, B, Cc, u3[0], u3[1], u3[2])
            return Vector((q.x, q.y)), d
        # the boot's centre line C(span) from the ring centroids (root boot swept: LE Y 9.05 at |BL| 1.36 -> 9.17 at 1.664, straight outboard)
        sv = sorted(((span(W[v.index]), v.index) for v in bm.verts if v.link_faces and all(f.material_index == mi for f in v.link_faces)))
        groups = [[sv[0]]]
        for x in sv[1:]:
            if x[0] - groups[-1][-1][0] > 0.003: groups.append([x])
            else: groups[-1].append(x)
        groups = [g for g in groups if len(g) >= 30 and g[-1][0] - g[0][0] < 0.004]
        CS = np.array([np.mean([x[0] for x in g]) for g in groups]); CC = np.array([np.mean([list(W[x[1]]) for x in g], axis=0) for g in groups])
        def Cl(s): return Vector([float(np.interp(s, CS, CC[:, i])) for i in range(3)])
        def dark(uvs):
            cen = sum(uvs, Vector((0, 0))) / len(uvs)
            pts = [cen] + [cen.lerp(u, 0.7) for u in uvs]
            return max(lum(p) for p in pts) <= LUM_MAX and lum(cen, 2) <= LUM_MAX
        def map_face(f, dspan):
            tg = {l.vert.index: W[l.vert.index] + (Cl(span(W[l.vert.index]) + dspan) - Cl(span(W[l.vert.index]))) for l in f.loops}
            cen = sum(tg.values(), Vector()) / len(tg)
            loc, nrm, idx, dist = bvh.find_nearest(cen)
            if idx is None or dist > 0.03: return None
            I = isl[boot[idx].index]; out = []
            for l in f.loops:
                p = tg[l.vert.index]
                hit = [c for c in sorted(bvh.find_nearest_range(p, 0.02), key=lambda r: r[3]) if isl[boot[c[2]].index] == I]
                if not hit: return None
                uv, d = uv_at(boot[hit[0][2]], p)
                if d > 0.03: return None
                out.append((l, uv, d))
            if not dark([x[1] for x in out]): return None
            return out
        # fallback points: per target band, the UV centroid of the darkest outer boot face (3x3 texel window at mip 4 = 48 px)
        dens0 = float(np.median([uv_area(f) / f.calc_area() for f in boot if f.calc_area() > 1e-6]))
        def fb_point(lo, hi):
            best = None
            for f in boot:
                c = span(Mw @ f.calc_center_median())
                if not (lo <= c <= hi) or f.calc_area() < 1e-5 or uv_area(f) / f.calc_area() < 0.5 * dens0: continue
                u = sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
                m4 = mip[4]; h, w = m4.shape; iy, ix = int(u.y * h), int(u.x * w)
                v = float(m4[max(0, iy - 1):iy + 2, max(0, ix - 1):ix + 2].max())
                if best is None or v < best[0]: best = (v, u.copy(), round(c, 3))
            return best
        FB = {'root': fb_point(1.50, 1.85), 'bridge_in': fb_point(3.00, 3.30), 'bridge_out': fb_point(3.80, 4.10)}
        rep = {'faces': len(fix), 'boot_faces': len(boot), 'islands': len(set(isl.values())), 'mapped': 0, 'nudged': 0, 'fallback': 0,
               'fallback_caps': 0, 'proj_max_mm': 0.0,
               'fb_points': {k: (None if v is None else [round(v[0], 3), [round(v[1].x, 5), round(v[1].y, 5)], v[2]]) for k, v in FB.items()},
               'old_uv_extent_px': {'median': round(old_ext[len(old_ext) // 2], 1), 'n_over_100': sum(1 for x in old_ext if x > 100), 'max': round(old_ext[-1], 1)}}
        plan = []
        for f, reg, c in fix:
            d0 = reg[3](c); res = None
            sp = [span(W[v.index]) for v in f.verts]
            if max(sp) - min(sp) > 0.002:                                     # not an end cap
                for k in [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5]:
                    res = map_face(f, d0 + (0.02 * k if d0 > 0 else -0.02 * k))
                    if res:
                        if k: rep['nudged'] += 1
                        break
            else: rep['fallback_caps'] += 1
            if res: rep['mapped'] += 1; plan.append(res); continue
            key = 'root' if reg[0] == 'root' else ('bridge_in' if d0 < 0 else 'bridge_out')
            plan.append([(l, FB[key][1].copy(), 0.0) for l in f.loops]); rep['fallback'] += 1
        for res in plan:
            for l, uv, d in res:
                l[uvl].uv = uv; rep['proj_max_mm'] = max(rep['proj_max_mm'], round(d * 1000, 2))
        # r1d (the author 2026-11-18, r1c sheet: "still a little tearing where the boot meets the fuse"): at the very root the wing's leading
        # edge pokes through the boot between its facets (up to 0.46 mm, |BL| 0.96-1.12, upper LE) -> the white jagged sliver.  The boot's
        # shell is pushed out along its normals (see below).  Everything outboard of |BL| 1.25 stays.
        wm = bpy.data.objects['WING_Main'].data; Mwing = bpy.data.objects['WING_Main'].matrix_world
        wpoly = [list(p.vertices) for p in wm.polygons if all(abs((Mwing @ wm.vertices[i].co).x) < 1.6 and 8.6 < (Mwing @ wm.vertices[i].co).y < 9.7 for i in p.vertices)]
        wbv = BVHTree.FromPolygons([Mwing @ v.co for v in wm.vertices], wpoly)
        def pen_scan():
            mx = 0.0; n_ = 0; mn_clear = 9.0
            for f in bm.faces:
                if f.material_index != mi: continue
                c = Mw @ f.calc_center_median()
                if span(c) > 1.40: continue
                nn = (Mw.to_3x3() @ f.normal).normalized()
                if abs(nn.x) > 0.7 or wbv.ray_cast(c + nn * 0.0002, -nn, 0.02)[0] is None: continue
                vs = [Mw @ v.co for v in f.verts]
                for a_ in (0.2, 0.5, 0.8):
                    for b_ in (0.2, 0.5, 0.8):
                        if len(vs) == 3:
                            if a_ + b_ > 1: continue
                            p = vs[0] * (1 - a_ - b_) + vs[1] * a_ + vs[2] * b_
                        else: p = vs[0] * (1 - a_) * (1 - b_) + vs[1] * a_ * (1 - b_) + vs[2] * a_ * b_ + vs[3] * (1 - a_) * b_
                        h = wbv.ray_cast(p - nn * 0.0002, nn, 0.012)
                        if h[0] is not None: n_ += 1; mx = max(mx, h[3] - 0.0002)
                        hb = wbv.ray_cast(p + nn * 0.0002, -nn, 0.02)
                        if hb[0] is not None and span(p) < 1.10: mn_clear = min(mn_clear, hb[3] - 0.0002)
            return n_, round(mx * 1000, 2), round(mn_clear * 1000, 2)
        rep['root_pen_before'] = pen_scan()
        # r1d build 2: every boot vertex of the root zone moves along its shell normal (area-weighted face normals; the inner surface goes
        # deeper into the wing, hidden): 2.0 mm at |BL| <= 1.00 rising to 2.5 mm at the end (0.96), smoothstep to 0 at 1.25.  (build 1 moved
        # only faces classed 'outer' and left specks at |BL| ~0.98 on the upper LE.)
        vn = {}
        for f in bm.faces:
            if f.material_index != mi: continue
            for v in f.verts: vn.setdefault(v.index, Vector()); vn[v.index] += f.normal * f.calc_area()
        moved = 0; Mi3 = Mw.to_3x3().inverted(); outer_f = []
        for vi, nsum in vn.items():
            v = bm.verts[vi]; s_ = span(Mw @ v.co)
            if s_ > 1.25 or nsum.length == 0: continue
            if s_ <= 1.0: off = 0.0020 + 0.0005 * min(1.0, max(0.0, (1.0 - s_) / 0.04))
            else:
                t = (1.25 - s_) / 0.25; t = t * t * (3 - 2 * t); off = 0.0020 * t
            if off <= 0: continue
            nw = (Mw.to_3x3() @ nsum).normalized()
            v.co += Mi3 @ (nw * off); moved += 1
        bm.normal_update()
        rep['root_push'] = {'verts_moved': moved, 'mm': '2.0 (2.5 at the end) -> 0 at |BL| 1.25'}
        rep['root_pen_after'] = pen_scan()
        # checks after: extents, brightness (full res and mip 2-4 at the centroid), density vs the boot
        ext = [uv_ext(f) for f, r, c in fix]; br0 = []; br4 = []; dens = []
        for f, r, c in fix:
            uvs = [l[uvl].uv for l in f.loops]; cen = sum(uvs, Vector((0, 0))) / len(uvs)
            br0.append(max(lum(p) for p in [cen] + [cen.lerp(u, 0.7) for u in uvs])); br4.append(max(lum(cen, k) for k in (2, 3, 4)))
            dens.append(uv_area(f) / max(f.calc_area(), 1e-9) / dens0)
        rep['new_uv_extent_px'] = {'median': round(float(np.median(ext)), 1), 'max': round(float(np.max(ext)), 1), 'n_over_100': int(sum(1 for x in ext if x > 100))}
        rep['new_lum'] = {'full_max': round(float(np.max(br0)), 3), 'n_full_over': int(sum(1 for x in br0 if x > LUM_MAX)),
                          'mip2_4_max': round(float(np.max(br4)), 3), 'n_mip_over': int(sum(1 for x in br4 if x > LUM_MAX))}
        rep['density_ratio'] = {'p5': round(float(np.percentile(dens, 5)), 3), 'median': round(float(np.median(dens)), 3), 'max': round(float(np.max(dens)), 3)}
        dump = []; cidx = {g.index for g, r, c in fix}
        for f in bm.faces:
            cw = Mw @ f.calc_center_median()
            dump.append({'uv': [[round(l[uvl].uv.x, 6), round(l[uvl].uv.y, 6)] for l in f.loops], 'uva': uv_area(f), 'area': f.calc_area(),
                         'span': round(cw.x * sg, 4), 'z': round(cw.z, 4), 'y': round(cw.y, 4), 'mat': f.material_index, 'fixed': f.index in cidx})
        R.setdefault('_dump', {})[nm] = dump
        bm.to_mesh(me); me.update(); bm.free()
        o['boot_uv_r1'] = ('v1.92 2026-11-18 (r1d): root / pylon-bridge face UVs re-pointed into the boot (%d mapped, %d onto a crown point) + root shell '
                           '2-2.5 mm off the wing LE (|BL| < 1.25); s3 squawk 1 boot stripes' % (rep['mapped'], rep['fallback']))
        R[nm] = rep
    bpy.data.images.remove(im)
    after = {ob.name: fp(ob) for ob in bpy.data.objects}
    R['objects_changed'] = sorted(k for k in before if before[k] != after[k])
    if R['objects_changed'] != ['WING_DeiceBoot_L', 'WING_DeiceBoot_R']: R['problems'].append('unexpected objects changed')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
    R['out'] = OUT; R['out_md5'] = md5(OUT)
except Exception:
    R['problems'].append(traceback.format_exc())
R['t1'] = time.strftime('%Y-%m-%d %H:%M:%S')
if '_dump' in R: json.dump(R.pop('_dump'), open(REP.replace('.json', '_faces.json'), 'w'))
json.dump(R, open(REP, 'w'), indent=1); print('BOOT_UV_DONE', json.dumps(R)[:3000])
