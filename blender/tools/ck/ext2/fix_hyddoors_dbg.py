"""DO328JET ext2 r1 (2026-10-29): hydraulic / oxygen pod-front doors vs the VH-PPF walkaround photos (reference only).
Photos 'hydraulic compartment decal' (LH, DOOR_HydA_L) and 'oxygen panel decal' (RH pod front, our DOOR_HydB_R): no NACA vent triangle
on either door.  LH door: five round sight windows (black glass, light rim) + two quick-release pins at the lower corners; RH: the two pins.
Camera of the LH photo fitted to the door outline (rms 3.7 px of 2000), window / pin centres back-projected onto the door (hydA_features.json).
  1. vent removal (both doors): the M_InletDark NACA ramp (330 faces, up to 43 mm deep) is deleted, each hole loop is refilled, refined to
     ~13 mm edges and projected onto a quadratic fit of the surrounding skin; UV_TEX of the fill from an affine fit to the neighbouring faces.
  2. sight windows (LH): exact boolean with 2.4 mm deep cylinders (shell is 2.8 mm) -> floor M_SightGlass (new, near-black gloss,
     tex_keep), wall M_DoorEdge.  r 22 / 22 / 22 / 23.5 / 23.5 mm.
  3. pins: 8 mm stud, 16 mm out of the skin, 12 mm cap, M_PinChrome (new, tex_keep).
Usage: blender -b <in.blend> --factory-startup --python fix_hyddoors.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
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
    # quadratic height field w(u,v) about C0 with normal N0
    t1 = N0.orthogonal().normalized(); t2 = N0.cross(t1)
    A = []; b = []
    for p in P:
        d = p - C0; u, v, w = d.dot(t1), d.dot(t2), d.dot(N0); A.append([1, u, v, u * u, u * v, v * v]); b.append(w)
    c = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
    def proj(p):
        d = p - C0; u, v = d.dot(t1), d.dot(t2); w = c @ np.array([1, u, v, u * u, u * v, v * v]); return C0 + t1 * u + t2 * v + N0 * w
    res = np.abs(np.array(A) @ c - np.array(b))
    return proj, float(res.max())
def remove_vent(o):
    me = o.data; mw = o.matrix_world.copy(); iw = mw.inverted(); n3 = mw.to_3x3()
    mats = [s.material.name if s.material else None for s in o.material_slots]
    if 'M_InletDark' not in mats: return {'skipped': 'no vent'}
    vi = mats.index('M_InletDark'); bi = mats.index('M_Blockout')
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    uvl = bm.loops.layers.uv.get('UV_TEX'); other_uv = [l for l in bm.loops.layers.uv.values() if l != uvl]
    vent = [f for f in bm.faces if f.material_index == vi]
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
    rep = {'vent_faces': nvent, 'loops': []}
    for L in loops:
        nb = [e.link_faces[0] for e in L]; m_fill = max(set(f.material_index for f in nb), key=[f.material_index for f in nb].count)
        lv = list({v for e in L for v in e.verts})
        C0 = sum((mw @ v.co for v in lv), Vector()) / len(lv)
        N0 = sum((n3 @ f.normal for f in nb), Vector()).normalized()
        # fit surface from same-material faces within 0.12 m of C0 (not the loop itself)
        ring = [v for v in bm.verts if (mw @ v.co - C0).length < 0.12 and any(f.material_index == m_fill and (n3 @ f.normal).dot(N0) > 0.7 for f in v.link_faces)]
        proj, fit_err = qfit([mw @ v.co for v in ring], N0, C0)
        print('LOOP', len(L), 'lv', len(lv), 'm', m_fill, flush=True)
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=L)
        print('after fill valid', all(v.is_valid for v in lv), len(res['geom']), flush=True)
        newf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        for f in newf: f.material_index = m_fill; f.smooth = nb[0].smooth
        # collect fill faces = faces inside the loop region: flood from new faces not crossing loop edges
        Ls = set(L); nbs = set(nb); seed = [f for f in newf if f.is_valid]
        fill = set(); st = list(seed)
        while st:
            f = st.pop()
            if f in fill: continue
            fill.add(f)
            for e in f.edges:
                if e in Ls: continue
                for f2 in e.link_faces:
                    if f2 not in fill: st.append(f2)
        # refine fill faces properly now (fill is bounded by the loop)
        for _ in range(5):
            fe = {e for f in fill for e in f.edges if e not in Ls}
            long_e = [e for e in fe if (mw.to_3x3() @ (e.verts[0].co - e.verts[1].co)).length > 0.015]
            if not long_e: break
            r2 = bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
            fill = {f for f in fill if f.is_valid} | {g for g in r2['geom_inner'] + r2['geom'] if isinstance(g, bmesh.types.BMFace)}
            tri = bmesh.ops.triangulate(bm, faces=[f for f in fill if len(f.verts) > 3])
            fill = {f for f in fill if f.is_valid} | set(tri['faces'])
        print('after refine valid', all(v.is_valid for v in lv), len(fill), flush=True)
        inner_v = {v for f in fill for v in f.verts} - set(lv)
        for v in inner_v: v.co = iw @ proj(mw @ v.co)
        # orientation: match neighbours
        bm.normal_update()
        flip = [f for f in fill if (n3 @ f.normal).dot(N0) < 0]
        if len(flip) > len(fill) / 2: bmesh.ops.reverse_faces(bm, faces=list(fill))
        else:
            if flip: bmesh.ops.reverse_faces(bm, faces=flip)
        print('after flip valid', all(v.is_valid for v in lv), flush=True)
        # UVs: affine 3D(tangent) -> UV fitted on neighbouring faces' loops
        t1 = N0.orthogonal().normalized(); t2 = N0.cross(t1)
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
        rep['loops'].append({'edges': len(L), 'fill_mat': o.material_slots[m_fill].material.name, 'fill_faces': len(fill), 'fit_err_mm': round(fit_err * 1e3, 2),
                             'ring_verts': len(ring), 'flipped': len(flip)})
    bm.normal_update()
    rep['nonmanifold_after'] = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.to_mesh(me); bm.free(); me.update()
    return rep
def add_holes(o, holes):
    if not holes: return {}
    mw = o.matrix_world.copy()
    mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout')
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    outer = [f for f in bm.faces if f.material_index == bi]
    T = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in outer]); bm.free()
    G = mat('M_SightGlass', (0.015, 0.016, 0.02, 1.0), 0.08, 0.0); E = bpy.data.materials['M_DoorEdge']
    cm = bpy.data.meshes.new('CUT_SightWin'); cb = bmesh.new()
    rep = []
    for p, r in holes:
        loc, n, i, d = T.find_nearest(Vector(p)); n = n.normalized()
        Mx = Matrix.Translation(loc + n * (0.008 - 0.0104 / 2 - 0.0)) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        # cylinder from -2.4 mm to +8 mm along n: centre at (8 - 2.4)/2 = 2.8 mm out
        Mx = Matrix.Translation(loc + n * 0.0028) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        g = bmesh.ops.create_cone(cb, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r, depth=0.0104, matrix=Mx)
        rep.append({'p': [round(c, 4) for c in loc], 'snap_mm': round(d * 1e3, 1), 'r_mm': r * 1e3})
    cb.to_mesh(cm); cb.free()
    cut = bpy.data.objects.new('CUT_SightWin', cm); sc.collection.objects.link(cut)
    cm.materials.append(G); cm.materials.append(E)
    for pz in cm.polygons:
        pz.material_index = 0 if len(pz.vertices) > 4 else 1        # caps (40-gons) glass, sides wall
    md = o.modifiers.new('SIGHT', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.view_layer.objects: ob.select_set(ob == o)
    n0 = len(o.data.polygons)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cut); bpy.data.meshes.remove(cm)
    # floor faces must use the glass, walls the edge paint
    mats = [s.material.name if s.material else None for s in o.material_slots]
    nm = {k: sum(1 for p in o.data.polygons if mats[p.material_index] == k) for k in ('M_SightGlass', 'M_DoorEdge')}
    bmx = bmesh.new(); bmx.from_mesh(o.data); nonman = sum(1 for e in bmx.edges if len(e.link_faces) != 2); bmx.free()
    return {'holes': rep, 'faces_before': n0, 'faces_after': len(o.data.polygons), 'mat_faces': nm, 'nonmanifold_after': nonman}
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
for name, sgn in (('DOOR_HydA_L', 1), ('DOOR_HydB_R', -1)):
    o = bpy.data.objects[name]; r = {}
    if MODE == 'save':
        r['vent'] = remove_vent(o)
        r['sight'] = add_holes(o, HOLES_A if name == 'DOOR_HydA_L' else [])
        r['pins'] = add_pins(o, [(sgn * p[0], p[1], p[2]) for p in PINS_A])
    R['doors'][name] = r
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
