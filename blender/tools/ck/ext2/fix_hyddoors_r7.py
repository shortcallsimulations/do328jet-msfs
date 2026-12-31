"""DO328JET ext2 r5 (2026-10-29): hydraulic / oxygen pod-front doors vs the VH-PPF walkaround photos (reference only).
Photos 'hydraulic compartment decal' (LH, DOOR_HydA_L) and 'oxygen panel decal' (RH pod front, our DOOR_HydB_R): no NACA vent triangle
on either door.  LH door: five round sight windows (black glass, light rim) + two quick-release pins at the lower corners; RH: the two pins.
Camera of the LH photo fitted to the door outline (rms 3.7 px of 2000), window / pin centres back-projected onto the door (hydA_features.json).
  1. vent removal (both doors): the M_InletDark NACA ramp (330 faces, up to 43 mm deep) is deleted, each hole loop is refilled, refined to
     ~13 mm edges and projected onto a quadratic fit of the surrounding skin; UV_TEX of the fill from an affine fit to the neighbouring faces.
  2. sight windows (LH): exact boolean with 2.4 mm deep cylinders (shell is 2.8 mm) -> floor M_SightGlass (new, near-black gloss,
     tex_keep), wall M_DoorEdge.  r 22 / 22 / 22 / 23.5 / 23.5 mm.
  3. pins: 8 mm stud, 16 mm out of the skin, 12 mm cap, M_PinChrome (new, tex_keep).
  r2: rim + fill verts get plain smooth custom normals and their sharp flags cleared (r1 left a dark line along the old vent's
     vertical leg: the rim loops kept custom normals that leaned into the vent walls).
  r4: the line was a 2.6 mm groove beside the vent's vertical leg (its faces M_DoorEdge since zf3): its floor verts are lifted onto the
     skin (groove flattened, degenerate walls dissolved), faces -> M_Blockout with affine UVs.  (r3 deleted + refilled it: non-manifold.)
  r5: groove floor verts interpolated between the rim verts across the groove (r4's surface fit was 2.4 mm off over the 5 mm strip ->
     the line stayed as a shading ridge); vent fill fitted with a cubic height field.
r6 (2026-10-29): the RH door (hyd B) gets the mirrored sight windows too (TAOS photo; the author: go for the sight windows);
  mode rhwin adds ONLY those to a file that already has r5.
r7 (2026-10-29, the author: "I like your idea on the see through windows. Let's go for it"; "Both doors"): the windows are SEE-THROUGH -
  the cutters go right through the 2.8 mm shell (-10 mm .. +8 mm along the skin normal; walls M_DoorEdge = the light rim), and each
  hole gets one flat clear glass disc (40-gon, same segments as the cutter, r - 0.1 mm, 0.8 mm below the outer skin) in the door mesh
  (moves with the door), material M_SightClear (new: smoky glass, base 0.03, alpha 0.45, rough 0.05, dielectric, tex_keep - the parts behind
  show at ~55 % brightness, so the windows still read as dark glass as in the photos).  One layer (the
  exporter draws alpha < 1 materials double-sided), so no stacked blended surfaces.  Behind the windows (probe, frame 0): accumulators,
  pumps, reservoir, bay structure and liner at 36 mm - 1.1 m, no ray escapes the bay.  M_SightGlass (r5/r6 black floor) is not made.
Usage: blender -b <in.blend> --factory-startup --python fix_hyddoors_r7.py -- <check|save|rhwin> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE in ('save', 'rhwin') else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0)
R = {'mode': MODE, 'doors': {}}
HOLES_A = [((1.3903, 11.2354, 1.6152), 0.022), ((1.4092, 11.2313, 1.5233), 0.022), ((1.3927, 11.3468, 1.5861), 0.022),
           ((1.3727, 11.5545, 1.5508), 0.0235), ((1.3584, 11.5491, 1.4597), 0.0235)]
PINS_A = [(1.3532, 11.1853, 1.3150), (1.2120, 11.8143, 1.3006)]
def mat(name, col, rough, metal):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = col; m.roughness = rough; m.metallic = metal; m['tex_keep'] = 1
    return m
def slot(o, m):
    for i, s in enumerate(o.material_slots):
        if s.material == m: return i
    o.data.materials.append(m); return len(o.material_slots) - 1
def qfit(P, N0, C0):
    # cubic height field w(u,v) about C0 with normal N0 (r5: cubic - the quadratic left up to 1.9 mm residual over the 12 cm ring)
    t1 = N0.orthogonal().normalized(); t2 = N0.cross(t1)
    def row(u, v): return [1, u, v, u * u, u * v, v * v, u ** 3, u * u * v, u * v * v, v ** 3]
    A = []; b = []
    for p in P:
        d = p - C0; u, v, w = d.dot(t1), d.dot(t2), d.dot(N0); A.append(row(u, v)); b.append(w)
    c = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
    def proj(p):
        d = p - C0; u, v = d.dot(t1), d.dot(t2); w = c @ np.array(row(u, v)); return C0 + t1 * u + t2 * v + N0 * w
    res = np.abs(np.array(A) @ c - np.array(b))
    return proj, float(res.max())
def remove_vent(o):
    me = o.data; mw = o.matrix_world.copy(); iw = mw.inverted(); n3 = mw.to_3x3()
    mats = [s.material.name if s.material else None for s in o.material_slots]
    if 'M_InletDark' not in mats: return {'skipped': 'no vent'}
    vi = mats.index('M_InletDark'); bi = mats.index('M_Blockout')
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    AX = sum(((n3 @ f.normal) * f.calc_area() for f in bm.faces if f.material_index == mats.index('M_Blockout')), Vector()).normalized()
    uvl = bm.loops.layers.uv.get('UV_TEX'); other_uv = [l for l in bm.loops.layers.uv.values() if l != uvl]
    vent = [f for f in bm.faces if f.material_index == vi]
    # the vent's side fence (M_Blockout side faces, M_DoorEdge since zf3) goes with it: M_DoorEdge faces inside the vent box + 8 mm
    vw = [mw @ v.co for f in vent for v in f.verts]
    lo = Vector((min(p.x for p in vw), min(p.y for p in vw), min(p.z for p in vw))) - Vector((0.008,) * 3)
    hi = Vector((max(p.x for p in vw), max(p.y for p in vw), max(p.z for p in vw))) + Vector((0.008,) * 3)
    ei = mats.index('M_DoorEdge') if 'M_DoorEdge' in mats else -1
    fence = [f for f in bm.faces if f.material_index == ei and all(lo[i] <= (mw @ f.calc_center_median())[i] <= hi[i] for i in range(3))]
    nvent = len(vent)
    bmesh.ops.delete(bm, geom=vent, context='FACES')
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    # loops
    left = set(bnd); loops = []
    while left:
        e0 = left.pop(); comp = {e0}; st = [e0]
        while st:
            e = st.pop()
            for v in e.verts:
                for e2 in v.link_edges:
                    if e2 in left: left.discard(e2); comp.add(e2); st.append(e2)
        loops.append(list(comp))
    rep = {'vent_faces': nvent, 'fence_faces': len(fence), 'loops': []}
    global RIMV, FILLF, NREF
    RIMV = []; FILLF = []; NREF = Vector()
    for L in loops:
        nb = [e.link_faces[0] for e in L]; m_fill = max(set(f.material_index for f in nb), key=[f.material_index for f in nb].count)
        lv = list({v for e in L for v in e.verts})
        C0 = sum((mw @ v.co for v in lv), Vector()) / len(lv)
        N0 = sum((n3 @ f.normal for f in nb), Vector()).normalized()
        # fit surface from same-material faces within 0.12 m of C0 (not the loop itself)
        ring = [v for v in bm.verts if (mw @ v.co - C0).length < 0.12 and any(f.material_index == m_fill and (n3 @ f.normal).dot(N0) > 0.7 for f in v.link_faces)]
        proj, fit_err = qfit([mw @ v.co for v in ring], N0, C0)
        # ordered loop
        adj = {}
        for e in L:
            a_, b_ = e.verts; adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
        cyc = [lv[0]]; prev = None
        while True:
            nx = [w for w in adj[cyc[-1]] if w != prev]
            if not nx or nx[0] == cyc[0]: break
            prev = cyc[-1]; cyc.append(nx[0])
        t1 = N0.orthogonal().normalized(); t2 = N0.cross(t1)
        P2 = [((mw @ v.co - C0).dot(t1), (mw @ v.co - C0).dot(t2)) for v in cyc]
        from mathutils.geometry import delaunay_2d_cdt
        # interior grid (13 mm), kept >= 6 mm away from the loop
        us = [p[0] for p in P2]; vs_ = [p[1] for p in P2]; pts = []
        poly = np.array(P2)
        def inside(x, y):
            c = False; n = len(poly)
            for i in range(n):
                x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1: c = not c
            return c
        def dseg(x, y):
            A = poly; Bp = np.roll(poly, -1, 0); ab = Bp - A; t = np.clip(((np.array([x, y]) - A) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
            return np.sqrt(((A + ab * t[:, None] - np.array([x, y])) ** 2).sum(1)).min()
        step = 0.013
        for x in np.arange(min(us), max(us), step):
            for y in np.arange(min(vs_), max(vs_), step * 0.866):
                xx = x + (step / 2 if int(round((y - min(vs_)) / (step * 0.866))) % 2 else 0)
                if inside(xx, y) and dseg(xx, y) > 0.006: pts.append((xx, y))
        from mathutils import Vector as V2
        vin = [V2((p[0], p[1])) for p in P2] + [V2(p) for p in pts]
        out = delaunay_2d_cdt(vin, [], [list(range(len(P2)))], 1, 1e-7)
        ov, oe, of, orig_v = out[0], out[1], out[2], out[3]
        vmap = {}
        for i, co in enumerate(ov):
            src = [j for j in orig_v[i] if j < len(P2)] if orig_v[i] else []
            if src: vmap[i] = cyc[src[0]]
            else:
                w = C0 + t1 * co[0] + t2 * co[1]; vmap[i] = bm.verts.new(iw @ proj(w))
        fill = set()
        for fz in of:
            try:
                f = bm.faces.new([vmap[i] for i in fz]); f.material_index = m_fill; f.smooth = nb[0].smooth; fill.add(f)
            except ValueError: pass
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        RIMV += cyc; FILLF += list(fill); NREF = (n3.inverted() @ N0).normalized()
        # orientation: match neighbours
        bm.normal_update()
        flip = [f for f in fill if (n3 @ f.normal).dot(N0) < 0]
        if len(flip) > len(fill) / 2: bmesh.ops.reverse_faces(bm, faces=list(fill))
        else:
            if flip: bmesh.ops.reverse_faces(bm, faces=flip)
        # UVs: affine 3D(tangent) -> UV fitted on neighbouring faces' loops
        nbf = {f for v in lv for f in v.link_faces if f not in fill and f.material_index == m_fill}
        for lay in [uvl] + other_uv:
            if lay is None: continue
            A = []; Bu = []
            for f in nbf:
                for l in f.loops:
                    d = mw @ l.vert.co - C0; A.append([1, d.dot(t1), d.dot(t2)]); Bu.append(l[lay].uv[:])
            if len(A) < 6: continue
            cf = np.linalg.lstsq(np.array(A), np.array(Bu), rcond=None)[0]
            for f in fill:
                for l in f.loops:
                    d = mw @ l.vert.co - C0; l[lay].uv = tuple(np.array([1, d.dot(t1), d.dot(t2)]) @ cf)
        rep['loops'].append({'edges': len(L), 'cycle': len(cyc), 'grid_pts': len(pts), 'fill_mat': o.material_slots[m_fill].material.name, 'fill_faces': len(fill), 'fit_err_mm': round(fit_err * 1e3, 2),
                             'ring_verts': len(ring), 'flipped': len(flip)})
    # groove beside the vent leg: lift its floor onto the skin
    fence = [f for f in fence if f.is_valid]
    if fence:
        bm.normal_update()
        outer = [f for f in bm.faces if f.material_index == bi and f not in set(fence) and (n3 @ f.normal).normalized().dot(AX) >= 0.5]
        bm.verts.index_update()
        Tw = BVHTree.FromPolygons([mw @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in outer])
        fv = {v for f in fence for v in f.verts}; lifted = 0
        # floor verts -> interpolated between the rim verts on either side (the groove is ~1 cm wide)
        rimv = []; low = []
        for v in fv:
            w = mw @ v.co; loc, n, i, d = Tw.find_nearest(w)
            (low if (loc is not None and (w - loc).dot(n) < -1e-4) else rimv).append(v)
        RW = [mw @ v.co for v in rimv]; errg = 0.0
        for v in low:
            w = mw @ v.co
            ds = sorted(((r - w).length, k) for k, r in enumerate(RW))
            # nearest rim vert, then the nearest one on the other side of the groove (opposite direction across)
            a = RW[ds[0][1]]; da = a - w
            other = [RW[k] for dd, k in ds[1:] if (RW[k] - w).dot(da) < 0]
            if other:
                b_ = other[0]; ta = (b_ - w).length / ((a - w).length + (b_ - w).length); p = a * ta + b_ * (1 - ta)
            else: p = a
            loc, n, i, d = Tw.find_nearest(p); errg = max(errg, abs((p - loc).dot(n)) if loc is not None else 0)
            v.co = iw @ p; lifted += 1
        ringg = rimv
        for f in fence: f.material_index = bi; f.smooth = True
        bmesh.ops.dissolve_degenerate(bm, dist=5e-5, edges=list({e for f in fence if f.is_valid for e in f.edges}))
        fence = [f for f in fence if f.is_valid]
        bm.normal_update()
        fl = [f for f in fence if (n3 @ f.normal).dot(AX) < 0]
        if fl: bmesh.ops.reverse_faces(bm, faces=fl)
        # UVs from the surrounding skin (affine on the tangent plane)
        C1 = sum((mw @ v.co for f in fence for v in f.verts), Vector()) / max(1, sum(len(f.verts) for f in fence))
        N1 = AX; t1 = N1.orthogonal().normalized(); t2 = N1.cross(t1)
        fs = set(fence); nbf = {g for f in fence for v in f.verts for g in v.link_faces if g not in fs and g.material_index == bi}
        for lay in [uvl] + other_uv:
            if lay is None: continue
            A = []; Bu = []
            for g in nbf:
                for l in g.loops:
                    d = mw @ l.vert.co - C1; A.append([1, d.dot(t1), d.dot(t2)]); Bu.append(l[lay].uv[:])
            if len(A) < 6: continue
            cf = np.linalg.lstsq(np.array(A), np.array(Bu), rcond=None)[0]
            for f in fence:
                for l in f.loops:
                    d = mw @ l.vert.co - C1; l[lay].uv = tuple(np.array([1, d.dot(t1), d.dot(t2)]) @ cf)
        FILLF += fence
        rep['groove'] = {'faces': len(fence), 'verts_lifted': lifted, 'flipped': len(fl), 'fit_err_mm': round(errg * 1e3, 2), 'ring': len(ringg)}
    bm.normal_update()
    rep['nonmanifold_after'] = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    # smooth the seam: rim + fill verts get plain smooth normals (the old custom normals at the rim still leaned into the vent walls)
    tgt = set()
    for f in bm.faces:
        if f.tag: pass
    bm.verts.index_update(); bm.edges.index_update()
    tgt = {v.index for v in RIMV if v.is_valid} | {v.index for f in FILLF if f.is_valid for v in f.verts}
    sharp_off = [e.index for e in bm.edges if all(v.index in tgt for v in e.verts)]
    bm.to_mesh(me); bm.free(); me.update()
    cn = [Vector(c.vector) for c in me.corner_normals]
    vn = {i: Vector() for i in tgt}
    for p in me.polygons:
        for v in p.vertices:
            if v in vn and p.normal.dot(NREF) > 0.3: vn[v] += p.normal * p.area
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.loops[li].vertex_index
            if v in vn and vn[v].length > 0 and p.normal.dot(NREF) > 0.3: cn[li] = vn[v].normalized()
    me.normals_split_custom_set(cn)
    if 'sharp_edge' in me.attributes:
        se = me.attributes['sharp_edge'].data
        for i in sharp_off: se[i].value = False
    rep['seam_verts'] = len(tgt); rep['sharp_cleared'] = len(sharp_off)
    me.update()
    return rep
def add_holes(o, holes):
    if not holes: return {}
    mw = o.matrix_world.copy(); iw = mw.inverted()
    mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout')
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    outer = [f for f in bm.faces if f.material_index == bi]
    T = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in outer]); bm.free()
    E = bpy.data.materials['M_DoorEdge']
    cm = bpy.data.meshes.new('CUT_SightWin'); cb = bmesh.new()
    rep = []; discs = []
    for p, r in holes:
        loc, n, i, d = T.find_nearest(Vector(p)); n = n.normalized()
        q = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        # r7: through-cut, -10 mm .. +8 mm along n (centre -1 mm, depth 18 mm); the shell is 2.8 mm
        Mx = Matrix.Translation(loc + n * (-0.001)) @ q
        bmesh.ops.create_cone(cb, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r, depth=0.018, matrix=Mx)
        discs.append((loc - n * 0.0008, q, r - 0.0001))
        rep.append({'p': [round(c, 4) for c in loc], 'snap_mm': round(d * 1e3, 1), 'r_mm': r * 1e3})
    cb.to_mesh(cm); cb.free()
    cut = bpy.data.objects.new('CUT_SightWin', cm); sc.collection.objects.link(cut)
    cm.materials.append(E)
    md = o.modifiers.new('SIGHT', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.view_layer.objects: ob.select_set(ob == o)
    n0 = len(o.data.polygons)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cut); bpy.data.meshes.remove(cm)
    bmx = bmesh.new(); bmx.from_mesh(o.data); nonman_cut = sum(1 for e in bmx.edges if len(e.link_faces) != 2); bmx.free()
    # through-check: a ray along -n from 5 mm outside each hole centre must not hit the door before 15 mm inside
    dgx = bpy.context.evaluated_depsgraph_get(); thru = []
    for (c, q, rr) in discs:
        nn = (q.to_3x3() @ Vector((0, 0, 1))).normalized()
        okh, hl, hn, fi = o.evaluated_get(dgx).ray_cast(iw @ (c + nn * 0.0058), (iw.to_3x3() @ -nn).normalized(), distance=0.02)
        thru.append(not okh)
    # glass discs (one 40-gon each, inside the door mesh, flat shaded, own UV patch)
    GC = mat('M_SightClear', (0.03, 0.035, 0.04, 0.45), 0.05, 0.0); gi = slot(o, GC)
    bm = bmesh.new(); bm.from_mesh(o.data)
    uvls = list(bm.loops.layers.uv.values()); nd = 0
    for (c, q, rr) in discs:
        vs = []
        for k in range(40):
            a = 2 * math.pi * k / 40
            vs.append(bm.verts.new(iw @ (c + q.to_3x3() @ Vector((rr * math.cos(a), rr * math.sin(a), 0.0)))))
        f = bm.faces.new(vs); f.material_index = gi; f.smooth = False; nd += 1
        for l in f.loops:
            lv = q.to_3x3().inverted() @ (mw @ l.vert.co - c)
            for lay in uvls: l[lay].uv = (0.5 + lv.x / rr * 0.004, 0.5 + lv.y / rr * 0.004)
    bm.normal_update()
    bm.to_mesh(o.data); bm.free(); o.data.update()
    mats = [s.material.name if s.material else None for s in o.material_slots]
    nm = {k: sum(1 for p in o.data.polygons if mats[p.material_index] == k) for k in ('M_SightClear', 'M_DoorEdge', 'M_SightGlass')}
    bmx = bmesh.new(); bmx.from_mesh(o.data); nonman = sum(1 for e in bmx.edges if len(e.link_faces) != 2); bmx.free()
    return {'holes': rep, 'faces_before': n0, 'faces_after': len(o.data.polygons), 'mat_faces': nm, 'nonmanifold_after_cut': nonman_cut,
            'nonmanifold_after_discs': nonman, 'discs': nd, 'through': thru}
def add_pins(o, pins):
    mw = o.matrix_world.copy(); iw = mw.inverted()
    mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout')
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    T = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces if f.material_index == bi]); bm.free()
    PC = mat('M_PinChrome', (0.74, 0.75, 0.77, 1.0), 0.25, 1.0); si = slot(o, PC)
    bm = bmesh.new(); bm.from_mesh(o.data); rep = []
    for p in pins:
        loc, n, i, d = T.find_nearest(Vector(p)); n = n.normalized(); q = n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for z0, z1, r in ((-0.002, 0.016, 0.004), (0.016, 0.019, 0.006)):
            Mx = iw @ Matrix.Translation(loc + n * ((z0 + z1) / 2)) @ q
            g = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=r, radius2=r, depth=z1 - z0, matrix=Mx)
            for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = si; f.smooth = True
        rep.append({'p': [round(c, 4) for c in loc], 'snap_mm': round(d * 1e3, 1)})
    bm.to_mesh(o.data); bm.free(); o.data.update(); return rep
HOLES_B = [((-p[0], p[1], p[2]), r) for p, r in HOLES_A]     # r6: RH door = mirror (TAOS photo: aft pair, single, fwd pair)
for name, sgn in (('DOOR_HydA_L', 1), ('DOOR_HydB_R', -1)):
    o = bpy.data.objects[name]; r = {}
    if MODE == 'save':
        r['vent'] = remove_vent(o)
        r['sight'] = add_holes(o, HOLES_A if name == 'DOOR_HydA_L' else HOLES_B)
        r['pins'] = add_pins(o, [(sgn * p[0], p[1], p[2]) for p in PINS_A])
    elif MODE == 'rhwin' and name == 'DOOR_HydB_R':
        r['sight'] = add_holes(o, HOLES_B)
    R['doors'][name] = r
if MODE in ('save', 'rhwin'):
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
