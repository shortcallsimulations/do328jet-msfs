# Exit-hatch window panes fitted to the opening (2026-10-23, the author: "yes I'd like the pane to fit the opening").
# GLASS_TypeIII_L / _R were closed 10 mm slabs (9-19 mm below the skin) larger than the hole (0.28 x 0.43 m against 0.25 x 0.40), so
# they cut through the 20-22 mm window wall and left a zig-zag line.  New pane, same object / mesh datablock / material / parent:
#   ring at depth d = each top-ring vertex of the wall moved d along its skin normal, snapped onto the wall and set 0.3 mm in from it;
#   front at 9 mm, back at 19 mm (as before); faces = constrained Delaunay of the ring + an inner 15 mm grid (x from a cubic fit of the
#   ring, in y / z); back = front offset 10 mm along the pane normal (ring points: their own 19 mm ring); sides = flat quads.
#   blender -b <main.blend> --python _pane_apply.py -- apply_bg <out.blend> <hw_apply.py>
#     (main md5 guard; runs the window-wall UV fix (_hw_apply.fix) and then the panes; writes <out.blend> + <out.blend>.json)
import bpy, bmesh, sys, json, hashlib, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
MAIN_MD5 = '56fcbb3cf6e93b8f38a18d63120c4bcc'
D1, D2, INSET, GRID, KEEP = 0.009, 0.019, 0.0003, 0.015, 0.007

def _wall_ring(h):
    Mw = h.matrix_world; M3 = Mw.to_3x3(); sg = 1 if h.name.endswith('_L') else -1
    bm = bmesh.new(); bm.from_mesh(h.data); bm.faces.ensure_lookup_table()
    wn = lambda f: (M3 @ f.normal).normalized()
    outer = lambda f: f.smooth and sg * wn(f).x > 0.5
    flat = set(f.index for f in bm.faces if not f.smooth); seen = set(); comps = []
    for fi in flat:
        if fi in seen: continue
        st = [bm.faces[fi]]; seen.add(fi); comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for k in e.link_faces:
                    if k.index in flat and k.index not in seen: seen.add(k.index); st.append(k)
        comps.append(comp)
    def ext(c):
        W = np.array([tuple(Mw @ v.co) for g in c for v in g.verts]); return float(np.linalg.norm((W.max(0) - W.min(0))[1:]))
    comps.sort(key=ext); wall = comps[0]
    if ext(wall) > 0.6: raise RuntimeError('window wall not found: ' + h.name)
    verts = {v for g in wall for v in g.verts}; top = [v for v in verts if any(outer(f) for f in v.link_faces)]; tset = set(top)
    nb = {v: set() for v in top}
    for g in wall:
        for e in g.edges:
            a, b = e.verts
            if a in tset and b in tset: nb[a].add(b); nb[b].add(a)
    if any(len(s) != 2 for s in nb.values()): raise RuntimeError('top loop is not a simple ring: ' + h.name)
    ring = [top[0]]; prev = None
    while True:
        nxt = [q for q in nb[ring[-1]] if q is not prev][0]
        if nxt is ring[0]: break
        prev = ring[-1]; ring.append(nxt)
    T = [Mw @ t.co for t in ring]
    N = [sum((wn(f) for f in t.link_faces if outer(f)), Vector()).normalized() for t in ring]
    wv = [Mw @ v.co for v in bm.verts]; wf = [[v.index for v in g.verts] for g in wall]
    bvh = BVHTree.FromPolygons(wv, wf, all_triangles=False)
    hv = [Mw @ v.co for v in bm.verts]; hf = [[v.index for v in f.verts] for f in bm.faces]
    bvh_all = BVHTree.FromPolygons(hv, hf, all_triangles=False)
    bm.free()
    return T, N, bvh, bvh_all, sg

def _ring_at(T, N, bvh, d):
    P0 = [t - n * d for t, n in zip(T, N)]
    c = sum(P0, Vector()) / len(P0); out = []; gap = []
    for p0, n in zip(P0, N):
        loc, nrm, idx, dist = bvh.find_nearest(p0)
        nrm = nrm.normalized()
        if nrm.dot(c - loc) < 0: nrm = -nrm
        nrm = (nrm - n * nrm.dot(n)).normalized()        # in the pane plane
        out.append(loc + nrm * INSET); gap.append(dist)
    return out, max(gap)

def _cubic(P):
    y, z = P[:, 1], P[:, 2]
    return np.stack([np.ones_like(y), y, z, y * y, y * z, z * z, z ** 3, y * z * z], 1)

def fit_pane(side):
    D = bpy.data; h = D.objects['HATCH_TypeIII_' + side]; g = D.objects['GLASS_TypeIII_' + side]
    T, N, bvh, bvh_hatch, sg = _wall_ring(h)
    keep = [i for i in range(len(T)) if (T[i] - T[i - 1]).length > 1e-4]     # drop coincident ring vertices (R has a 3D sliver)
    dropped = len(T) - len(keep); T = [T[i] for i in keep]; N = [N[i] for i in keep]
    F, snap1 = _ring_at(T, N, bvh, D1); Bk, snap2 = _ring_at(T, N, bvh, D2)
    Fa = np.array([tuple(p) for p in F]); yc, zc = Fa[:, 1].mean(), Fa[:, 2].mean()
    Fl = Fa - [0, yc, zc]; cf, *_ = np.linalg.lstsq(_cubic(Fl), Fl[:, 0], rcond=None); fit_res = float(np.abs(Fl[:, 0] - _cubic(Fl) @ cf).max())
    # v2: the front ring itself goes onto the fitted surface (moves <= fit_res along x), so the whole front is one smooth surface
    F = [Vector((float((_cubic(np.array([[0.0, p.y - yc, p.z - zc]])) @ cf)[0]), p.y, p.z)) for p in F]
    # inner grid (y, z), inside the ring and at least KEEP from it
    R2 = np.array([(p.y - yc, p.z - zc) for p in F]); n = len(R2)
    def inside(q):
        x, y = q; c = False
        for i in range(n):
            (x1, y1), (x2, y2) = R2[i], R2[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
        return c
    def dseg(q):
        a = R2; b = np.roll(R2, -1, 0); ab = b - a; t = np.clip(((q - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1)
        return float(np.min(np.linalg.norm(a + ab * t[:, None] - q, axis=1)))
    pts = []
    for yy in np.arange(R2[:, 0].min() + GRID / 2, R2[:, 0].max(), GRID):
        for zz in np.arange(R2[:, 1].min() + GRID / 2, R2[:, 1].max(), GRID):
            q = np.array([yy, zz])
            if inside(q) and dseg(q) > KEEP: pts.append(q)
    V2 = [Vector((float(p[0]), float(p[1]))) for p in R2] + [Vector((float(p[0]), float(p[1]))) for p in pts]
    out = delaunay_2d_cdt(V2, [], [list(range(n))], 1, 1e-9, True)
    ov, oe, of, orig_v = out[0], out[1], out[2], out[3]
    if len(ov) != len(V2): raise RuntimeError('CDT added vertices: %s %d -> %d' % (side, len(V2), len(ov)))
    vmap = [ids[0] for ids in orig_v]                      # output vertex -> input vertex
    # 3D front / back points
    def xfit(yy, zz):
        return float((_cubic(np.array([[0.0, yy, zz]])) @ cf)[0]) + 0.0
    def nfit(yy, zz, e=1e-4):
        dy = (xfit(yy + e, zz) - xfit(yy - e, zz)) / (2 * e); dz = (xfit(yy, zz + e) - xfit(yy, zz - e)) / (2 * e)
        v = Vector((1.0, -dy, -dz)) * sg; return v.normalized()
    front = []; back = []
    for i, p in enumerate(V2):
        if i < n: front.append(F[i]); back.append(Bk[i])
        else:
            pf = Vector((xfit(p.x, p.y), p.x + yc, p.y + zc)); front.append(pf); back.append(pf - nfit(p.x, p.y) * (D2 - D1))
    tris = [[vmap[k] for k in f] for f in of]
    # rebuild the glass mesh in place (object, mesh datablock, material, parent and custom props kept)
    Mi = g.matrix_world.inverted()
    bm = bmesh.new()
    vf = [bm.verts.new(Mi @ p) for p in front]; vb = [bm.verts.new(Mi @ p) for p in back]
    nf = len(vf); fronts = []; backs = []; sides = []
    for t in tris:
        a, b, c = t
        fronts.append(bm.faces.new((vf[a], vf[b], vf[c]))); backs.append(bm.faces.new((vb[c], vb[b], vb[a])))
    area = 0.5 * sum(R2[i][0] * R2[(i + 1) % n][1] - R2[(i + 1) % n][0] * R2[i][1] for i in range(n))
    for i in range(n):
        j = (i + 1) % n
        sides.append(bm.faces.new((vf[j], vf[i], vb[i], vb[j]) if area > 0 else (vf[i], vf[j], vb[j], vb[i])))
    bm.normal_update()
    M3 = g.matrix_world.to_3x3()
    out_dot = np.mean([sg * (M3 @ f.normal).normalized().x for f in fronts])
    if out_dot < 0:
        for f in fronts + backs + sides: f.normal_flip()
        bm.normal_update(); out_dot = np.mean([sg * (M3 @ f.normal).normalized().x for f in fronts])
    for f in fronts + backs: f.smooth = True; f.material_index = 0
    for f in sides: f.smooth = False; f.material_index = 0
    old_n = len(g.data.vertices)
    old_overlap = len(BVHTree.FromPolygons([g.matrix_world @ v.co for v in g.data.vertices], [list(p.vertices) for p in g.data.polygons], all_triangles=False).overlap(bvh_hatch))
    bm.to_mesh(g.data); g.data.update(); bm.free()
    gw = [g.matrix_world @ v.co for v in g.data.vertices]; gp = [list(p.vertices) for p in g.data.polygons]
    gb = BVHTree.FromPolygons(gw, gp, all_triangles=False)
    hits = {'hatch': len(gb.overlap(bvh_hatch))}
    for on in ('HATCH_TypeIII_%s_Trim' % side, 'HATCH_TypeIII_%s_ExtHandle' % side, 'FUS_Fuselage'):
        o = D.objects.get(on)
        if o is None: continue
        hits[on] = len(gb.overlap(BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons], all_triangles=False)))
    # closed / manifold check
    bm = bmesh.new(); bm.from_mesh(g.data); nonman = sum(1 for e in bm.edges if not e.is_manifold); noncont = sum(1 for e in bm.edges if not e.is_contiguous); bm.free()
    W = np.array([tuple(p) for p in gw])
    return {'obj': g.name, 'verts_before': old_n, 'verts': len(gw), 'faces': len(gp), 'ring': n, 'grid_pts': len(pts),
            'front_out_dot': round(float(out_dot), 3), 'snap_mm': [round(snap1 * 1000, 3), round(snap2 * 1000, 3)], 'ring_fit_resid_mm': round(fit_res * 1000, 3),
            'y': [round(float(W[:, 1].min()), 4), round(float(W[:, 1].max()), 4)], 'z': [round(float(W[:, 2].min()), 4), round(float(W[:, 2].max()), 4)],
            'overlap_tri_pairs_before_with_hatch': old_overlap, 'overlap_tri_pairs_after': hits, 'non_manifold_edges': nonman,
            'inconsistent_winding_edges': noncont, 'ring_dropped': dropped, 'ring_ccw': bool(area > 0)}

def fix():
    return [fit_pane(s) for s in ('L', 'R')]

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'apply_bg':
        OUT, HW = a[1], a[2]; R = {'base_md5': None, 'ok': False}
        try:
            bpy.context.scene.frame_set(0)
            md5 = hashlib.md5(open(bpy.data.filepath, 'rb').read()).hexdigest(); R['base_md5'] = md5
            if md5 != MAIN_MD5: raise RuntimeError('main md5 mismatch ' + md5)
            ns = {'__name__': 'hw'}; exec(open(HW, encoding='utf-8').read(), ns)
            R['walls'] = ns['fix']()
            badw = [r['obj'] for r in R['walls'] if r['overlap_px_with_other_faces'] or r['after']['neg'] or r['after']['zero'] or abs(r['top_edge_gap_px'][0] - 3.0) > 0.01 or abs(r['top_edge_gap_px'][1] - 3.0) > 0.01]
            R['panes'] = fix()
            badp = [r['obj'] for r in R['panes'] if any(r['overlap_tri_pairs_after'].values()) or r['non_manifold_edges'] or r['inconsistent_winding_edges'] or r['front_out_dot'] < 0.9]
            if badw or badp: raise RuntimeError('checks failed: %s %s' % (badw, badp))
            bpy.ops.wm.save_as_mainfile(filepath=OUT)
            R['new_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest(); R['ok'] = True
        except Exception:
            import traceback; R['err'] = traceback.format_exc()[-3000:]
        json.dump(R, open(OUT + '.json', 'w'), indent=1); print('PANE_APPLY_DONE', R['ok'])
