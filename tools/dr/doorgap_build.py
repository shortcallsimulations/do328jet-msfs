# DO328JET main door, hinge end (the author 2026-11-21 on the r3 photo match: "the skin under the stairs ... in the pic it doesn't go all
# the way up to the opening like ours does"; picked the LOOK FIX).  BACKGROUND, on the main (read only) -> candidate copy.
# TMJ Doors: the stairs hang from the main hinge, the plug door hangs separately on swinging links, so open, the real door sits lower at
# the hinge end and you see the fuselage below the doorway.  Ours swings stairs + door as one piece about the sill line (frozen), so:
#   1. DOOR_MainStairs_L: both side plates trimmed level with the top step (open pose: plane z = top tread top + 12 mm, the top edge
#      that runs 14 mm above the nosings carries on level); the cut is capped.  Nothing else in the stairs changes.
#   2. + DOOR_MainGapDecal_L (child of DOOR_Main_L, own node msfs_node, single-sided, 1.5 mm proud), material M_GapShadow = dark neutral
#      (the shaded gap in the photo: sRGB ~36/38/44, rough; plain export material, not in a texture set):
#      a. over the white panel above the top step (open: vertical, facing out, top tread -> sill)
#      b. over the door's inner side at the hinge end (lining, edge webs, edge rim: closed z < 2.025, 55 mm corners at both door edges,
#         from the photo back-projection), across the whole width
#      UV_TEX = the fuselage skin straight behind each point (open pose, ray along -X; z clamped to 1.69 below the cut-out), kept so it
#      can take the livery's own paint instead (M_Blockout + FUSELAGE set) if wanted.  Exterior.xml shows it only while the door is open.
#   blender -b <MAIN> --python doorgap_build.py -- <out.blend> <log.json>
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
D = bpy.data; sc = bpy.context.scene
TAG = 'doorgap r1 2026-11-21'
ZCUT, RC, YF, YA = 2.025, 0.055, 5.095, 5.865          # closed-pose boundary of the decal on the door's inner side (photo r3 back-projection)
OFS = 0.0015
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r), o.parent.name if o.parent else '')
try:
    R['src_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    STAIRS = 'DOOR_MainStairs_L'; DEC = 'DOOR_MainGapDecal_L'
    if DEC in D.objects: raise RuntimeError('decal already in the source')
    FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name != STAIRS}
    door = D.objects['DOOR_Main_L']; st = D.objects[STAIRS]; stc = D.objects['DOOR_MainStructure_L']; fus = D.objects['FUS_Fuselage']
    M0 = door.matrix_world.copy(); Ms0 = st.matrix_world.copy(); Mc0 = stc.matrix_world.copy()
    sc.frame_set(100); M1 = door.matrix_world.copy(); Ms1 = st.matrix_world.copy(); sc.frame_set(0)
    T = M1 @ M0.inverted(); Ti = T.inverted(); T3 = T.to_3x3()
    R['rigid_check'] = round(max(abs(a_ - b_) for ra, rb in zip(Ms1, T @ Ms0) for a_, b_ in zip(ra, rb)), 7)
    if R['rigid_check'] > 1e-5: raise RuntimeError('stairs not rigid with the door')
    # ------------------------------------------------------------------ 1. stairs: trim the side plates
    me = st.data; mats = [s.material.name if s.material else '' for s in st.material_slots]
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.get('UV_TEX'); R['stairs_uv_layers'] = [l.name for l in me.uv_layers]
    Wc = lambda co: Ms0 @ co                      # mesh -> closed world
    Wo = lambda co: T @ (Ms0 @ co)                # mesh -> open world
    ztread = max(Wo(f.calc_center_median()).z for f in bm.faces if mats[f.material_index] == 'M_Tread' and (T3 @ (Ms0.to_3x3() @ f.normal)).normalized().z > 0.95
                 and Wo(f.calc_center_median()).z < 1.65)
    ZC = ztread + 0.012; R['top_tread_z_open'] = round(ztread, 4); R['plate_cut_z_open'] = round(ZC, 4)
    def plate_face(f):
        ys = [Wc(v.co).y for v in f.verts]; n = (Ms0.to_3x3() @ f.normal).normalized(); cy = sum(ys) / len(ys)
        if all(5.2455 <= y <= 5.2605 for y in ys): return not (n.y < -0.9 and cy > 5.255)       # fwd plate (not the step end caps)
        if all(5.6995 <= y <= 5.7145 for y in ys): return not (n.y > 0.9 and cy < 5.705)        # aft plate
        return False
    PF = [f for f in bm.faces if plate_face(f)]
    R['plate_faces_before'] = len(PF); R['plate_mats'] = sorted({mats[f.material_index] for f in PF})
    pv = {v for f in PF for v in f.verts}; R['plate_verts_shared_with_other_faces'] = sum(1 for v in pv if any(not plate_face(g) for g in v.link_faces))
    R['plate_boundary_edges_before'] = sum(1 for f in PF for e in f.edges if e.is_boundary)
    A_ = (T @ Ms0).inverted(); co_m = A_ @ Vector((1.2, 5.48, ZC)); no_m = (A_.to_3x3() @ Vector((0, 0, 1))).normalized()
    pe = {e for f in PF for e in f.edges}
    nf0 = len(bm.faces)
    res = bmesh.ops.bisect_plane(bm, geom=list(pv) + list(pe) + PF, dist=1e-6, plane_co=co_m, plane_no=no_m, clear_outer=True, clear_inner=False)
    cut_e = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    R['cut_boundary_edges'] = len(cut_e)
    cap = bmesh.ops.holes_fill(bm, edges=cut_e, sides=0)['faces']
    R['cap_faces'] = len(cap); wi = PF[0].material_index if PF and PF[0].is_valid else mats.index('M_StairWhite')
    nflip = 0
    for f in cap:
        f.material_index = mats.index('M_StairWhite')
        if (T3 @ (Ms0.to_3x3() @ f.normal)).z < 0: f.normal_flip(); nflip += 1
        if uvl is not None:
            for l in f.loops:
                src = next((l2 for l2 in l.vert.link_loops if l2.face is not f and l2.face.is_valid), None)
                if src is not None: l[uvl].uv = src[uvl].uv.copy()
    R['cap_flipped'] = nflip; R['cap_normals_up'] = sum(1 for f in cap if (T3 @ (Ms0.to_3x3() @ f.normal)).normalized().z > 0.9)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    zmax = max((Wo(v.co).z for f in bm.faces if plate_face(f) for v in f.verts), default=0)
    R['plate_max_z_open_after'] = round(zmax, 4); R['stairs_faces'] = [nf0, len(bm.faces)]
    if zmax > ZC + 1e-4: R['problems'].append('plate above the cut %.4f' % zmax)
    bm.to_mesh(me); me.update(); bm.free()
    st['doorgap_trim'] = 'side plates trimmed level with the top step (open z %.3f), capped - %s' % (ZC, TAG)
    # ------------------------------------------------------------------ 2. decal
    dg = bpy.context.evaluated_depsgraph_get()
    def faces_of(o, M, pick):
        """copy faces of o (pick(face, closed-world verts, closed normal)) into a new bmesh in closed world coords"""
        b = bmesh.new(); src = bmesh.new(); src.from_mesh(o.data); src.faces.ensure_lookup_table(); m3 = M.to_3x3(); vm = {}
        for f in src.faces:
            P = [M @ v.co for v in f.verts]; n = (m3 @ f.normal).normalized()
            if not pick(f, P, n): continue
            vs = []
            for v, p in zip(f.verts, P):
                if v.index not in vm: vm[v.index] = b.verts.new(p)
                vs.append(vm[v.index])
            try: b.faces.new(vs)
            except ValueError: pass
        src.free(); return b
    # b. the door's inner side at the hinge end (DOOR_Main_L edges / rim + DOOR_MainStructure_L), not the outer skin
    ZTOP = ZCUT + RC + 0.02
    pickB = lambda f, P, n: n.x <= 0.3 and min(p.z for p in P) <= ZTOP
    parts = {}
    for nm, ob, M in (('door', door, M0), ('struct', stc, Mc0)):
        b = faces_of(ob, M, pickB); n0 = len(b.faces)
        g = list(b.verts) + list(b.edges) + list(b.faces)
        bmesh.ops.bisect_plane(b, geom=g, dist=1e-6, plane_co=Vector((0, 0, ZTOP)), plane_no=Vector((0, 0, 1)), clear_outer=True)
        cf = Vector((0, YF + RC, ZCUT + RC)); ca = Vector((0, YA - RC, ZCUT + RC))
        DIRS = [(cf, math.radians(t)) for t in range(180, 271, 15)] + [(ca, math.radians(t)) for t in range(270, 361, 15)]
        for c, th in DIRS:
            d = Vector((0, math.cos(th), math.sin(th))); g = list(b.verts) + list(b.edges) + list(b.faces)
            bmesh.ops.bisect_plane(b, geom=g, dist=1e-6, plane_co=c + d * RC, plane_no=d, clear_outer=False, clear_inner=False)
        def white(p):
            if p.z < ZCUT - 1e-6: return False
            for c, th in DIRS:
                if (p.y - c.y) * math.cos(th) + (p.z - c.z) * math.sin(th) > RC * (1 + 1e-5) + 1e-6: return False
            return True
        kill = [f for f in b.faces if white(f.calc_center_median())]
        bmesh.ops.delete(b, geom=kill, context='FACES')
        loose = [v for v in b.verts if not v.link_faces]; bmesh.ops.delete(b, geom=loose, context='VERTS')
        parts[nm] = b; R['decal_%s_faces' % nm] = [n0, len(b.faces)]
    # a. the white panel above the top step (stairs faces facing out in the open pose)
    stm = st.data
    def pickA(f, P, n):
        no = (T3 @ n).normalized(); c = T @ (sum(P, Vector()) / len(P))
        return f.material_index == mats.index('M_StairWhite') and no.x > 0.95 and 1.11 < c.x < 1.14 and 1.55 < c.z < 1.725
    bA = faces_of(st, Ms0, pickA); parts['riser'] = bA; R['decal_riser_faces'] = len(bA.faces)
    if not 20 <= len(bA.faces) <= 200: R['problems'].append('riser faces %d' % len(bA.faces))
    # merge parts, offset along vertex normals
    dm = bmesh.new()
    for nm, b in parts.items():
        tmp = bpy.data.meshes.new('_dg_tmp'); b.to_mesh(tmp); dm.from_mesh(tmp); bpy.data.meshes.remove(tmp); b.free()
    dm.normal_update()
    for v in dm.verts: v.co = v.co + v.normal * OFS
    dm.normal_update()
    # UVs from the fuselage skin behind each point (open pose)
    fe = fus.evaluated_get(dg); fme = fe.to_mesh(); FM = fus.matrix_world
    FV = [FM @ v.co for v in fme.vertices]; FP = [tuple(p.vertices) for p in fme.polygons]
    bvh = BVHTree.FromPolygons(FV, FP); fuv = fme.uv_layers['UV_TEX'].data
    dm.verts.ensure_lookup_table(); dm.verts.index_update()
    vuv = {}; miss = 0; hitx = []
    for v in dm.verts:
        P = T @ v.co; s = Vector((P.x + 0.02, min(max(P.y, 5.10), 5.86), min(P.z, 1.69)))
        loc, nor, idx, dist = bvh.ray_cast(s, Vector((-1, 0, 0)))
        if idx is None:
            miss += 1; loc, nor, idx, dist = bvh.find_nearest(s)
        poly = fme.polygons[idx]; w = poly_3d_calc([FV[i] for i in poly.vertices], loc)
        uv = Vector((0, 0))
        for wk, li in zip(w, poly.loop_indices): uv += fuv[li].uv * wk
        vuv[v.index] = uv; hitx.append(loc.x)
    R['uv_ray_miss'] = miss; R['uv_hit_x'] = [round(min(hitx), 3), round(max(hitx), 3)]
    fmat = [fus.material_slots[p.material_index].material.name for p in fme.polygons[:1]]
    fe.to_mesh_clear()
    dme = bpy.data.meshes.new(DEC); dm.to_mesh(dme); dm.free()
    uvd = dme.uv_layers.new(name='UV_TEX').data
    for p in dme.polygons:
        for li in p.loop_indices: uvd[li].uv = vuv[dme.loops[li].vertex_index]
    ext = []
    for p in dme.polygons:
        us = [uvd[li].uv for li in p.loop_indices]; ext.append(max(max(u.x for u in us) - min(u.x for u in us), max(u.y for u in us) - min(u.y for u in us)))
    R['decal_uv_face_extent_px4096_max'] = round(max(ext) * 4096, 1); R['decal_faces'] = len(dme.polygons); R['decal_verts'] = len(dme.vertices)
    gm = D.materials.get('M_GapShadow') or D.materials.new('M_GapShadow')
    gm.diffuse_color = (0.018, 0.019, 0.024, 1.0); gm.metallic = 0.0; gm.roughness = 0.85; gm.use_nodes = True
    _p = next((x for x in gm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if _p is not None: _p.inputs['Base Color'].default_value = (0.018, 0.019, 0.024, 1.0); _p.inputs['Roughness'].default_value = 0.85; _p.inputs['Metallic'].default_value = 0.0
    gm['detail'] = 'main-door hinge-end gap (doorgap r1): dark neutral, plain export material'
    dme.materials.append(gm)
    for p in dme.polygons: p.material_index = 0; p.use_smooth = False
    dec = D.objects.new(DEC, dme); D.collections['EXT_Doors'].objects.link(dec)
    dec.parent = door; dec.matrix_parent_inverse = M0.inverted(); dec.matrix_basis = Matrix.Identity(4)
    sc.frame_set(0)
    R['decal_world_at_0_identity'] = max(abs(a_ - b_) for ra, rb in zip(dec.matrix_world, Matrix.Identity(4)) for a_, b_ in zip(ra, rb)) < 1e-6
    dec['tag'] = TAG; dec['msfs_node'] = True; dec['single_sided'] = True
    dec['detail'] = ('Main door hinge end, OPEN only (Exterior.xml visibility): dark gap colour (M_GapShadow) over the white panel above the top step and the door\'s inner side '
                     'below closed WL %.3f (55 mm corners), 1.5 mm proud; UV_TEX = the skin straight behind (open pose, -X), unused by M_GapShadow. The real plug door hangs lower on '
                     'swinging links (TMJ Doors), so the fuselage below the doorway shows there (the author\'s open-airstair photo).' % ZCUT)
    # normals of the decal in the open pose: riser part faces out
    sc.frame_set(100); MW = dec.matrix_world.copy(); sc.frame_set(0)
    up = [((MW.to_3x3() @ p.normal).normalized(), MW @ p.center) for p in dme.polygons]
    R['decal_open_normals_out_x'] = sum(1 for n, c in up if n.x > 0.5); R['decal_open_normals_down'] = sum(1 for n, c in up if n.z < -0.5)
    zz = [c.z for n, c in up]; R['decal_open_z'] = [round(min(zz), 3), round(max(zz), 3)]
    # ------------------------------------------------------------------ checks + save
    FP1 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in (STAIRS, DEC)}
    R['others_unchanged'] = FP0 == FP1
    if not R['others_unchanged']: R['problems'].append('changed: %r' % [k for k in FP0 if FP0.get(k) != FP1.get(k)][:10])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_md5_after'] = md5f(D.filepath); R['src_unchanged'] = R['src_md5_after'] == R['src_md5']
    R['out'] = OUT; R['ok'] = not R['problems'] and R['src_unchanged']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(LOG, 'w'), indent=1, default=str); print('DOORGAP_BUILD', R.get('ok'))
