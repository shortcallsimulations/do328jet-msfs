# v2: each detail triangle is MERGED into the high copy of the low part it lies on (nearest part to its centroid; > 10 mm from every part
# = dropped), so Painter can match BY MESH NAME ('FUS_<name>' <-> 'FUS_<name>_high'): v1 (separate meshes, Match Always) also changed the
# normals at hard edges and part boundaries all over the set.
# High-poly scene for the FUSELAGE panel-detail bake (2026-10-23): the 56 FUSELAGE parts exactly as the low-poly Painter FBX writes them
# (frame 0, world positions, loop triangles, the model's corner normals as custom normals; named 'FUS_<name>_high'), plus the BAKE_Panels
# detail meshes that sit on them (MLG-fairing seams + fasteners, fairing access panels P1/P2, top-fairing seams, tail-cone seams, rad-alt
# plates).  Detail faces lying along the skin (|n . N_skin| >= 0.6) get custom normals = the low part's interpolated corner normal at the
# nearest point, so the baked normal stays flat on them and only the steps (groove walls, plate edges, fastener rims) show.  Nothing saved.
#   usage: blender -b <main.blend> --python _fus_detail_fbx.py -- <out.fbx>
import bpy, sys, os, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
OUTF = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; bpy.context.scene.frame_set(0)
SET = [n for n in json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects'] if n != 'DOOR_MainRails_L']
DETAIL = ['BAKE_FairingSeams', 'BAKE_FairingPanels', 'BAKE_TopFairingSeams', 'BAKE_TailCone', 'BAKE_RadAlt']
MIN_DOT = 0.6
sc = D.scenes.new('_FUS_DETAIL'); mat = D.materials.new('HP'); rep = {'parts': [], 'detail': []}
# ---- low parts as high copies + one BVH of their triangles with world corner normals
TV = []; TF = []; TN = []; TPART = []; PARTS = {}
for n in SET:
    o = D.objects.get(n)
    if o is None or o.type != 'MESH': continue
    src = o.data; Mw = o.matrix_world.copy(); Mn = Mw.to_3x3().inverted().transposed(); flip = Mw.to_3x3().determinant() < 0
    src.calc_loop_triangles(); cn = src.corner_normals
    order = (lambda s: tuple(s)[::-1]) if flip else (lambda s: tuple(s))
    vs = [Mw @ v.co for v in src.vertices]
    nl = [tuple((Mn @ cn[li].vector).normalized()) for t in src.loop_triangles for li in order(t.loops)]
    PARTS[n] = {'vs': list(vs), 'tris': [order(t.vertices) for t in src.loop_triangles], 'nl': nl, 'ndet': 0}
    for t in src.loop_triangles:
        TPART.append(n)
        tv = order(t.vertices); tl = order(t.loops)
        TF.append(tuple(len(TV) + k for k in range(3))); TV.extend(vs[i] for i in tv)
        TN.append([(Mn @ cn[li].vector).normalized() for li in tl])
    rep['parts'].append(n)
bvh = BVHTree.FromPolygons(TV, TF, all_triangles=True)
def low_normal(p):
    loc, nrm, fi, dist = bvh.find_nearest(p)
    a, b, c = (TV[i] for i in TF[fi]); na, nb, nc = TN[fi]
    w = barycentric_transform(loc, a, b, c, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    return (na * w.x + nb * w.y + nc * w.z).normalized(), dist
# ---- detail meshes
for n in DETAIL:
    o = D.objects[n]; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    Mw = o.matrix_world.copy(); M3 = Mw.to_3x3(); flip = M3.determinant() < 0
    me.calc_loop_triangles(); cn = me.corner_normals
    order = (lambda s: tuple(s)[::-1]) if flip else (lambda s: tuple(s))
    vs = [Mw @ v.co for v in me.vertices]
    tris = [order(t.vertices) for t in me.loop_triangles]; loops = [order(t.loops) for t in me.loop_triangles]
    Mn = M3.inverted().transposed(); cache = {}; nset = nkeep = 0; facet = 0.0; far = 0
    nl = []
    for tv, tl in zip(tris, loops):
        a, b, c = (vs[i] for i in tv); fw = (b - a).cross(c - a)
        fw = fw.normalized() if fw.length > 1e-14 else Vector((0, 0, 1))
        for vi, li in zip(tv, tl):
            if vi not in cache: cache[vi] = low_normal(vs[vi])
            N, dist = cache[vi]; d = N.dot(fw)
            if dist > 0.01: far += 1
            if abs(d) >= MIN_DOT and dist <= 0.01:
                if d < 0: N = -N
                own = (Mn @ cn[li].vector).normalized(); facet = max(facet, own.angle(N)); nl.append(tuple(N)); nset += 1
            else:
                nl.append(tuple((Mn @ cn[li].vector).normalized())); nkeep += 1
    oe.to_mesh_clear()
    dropped = 0; per = {}
    for k, tv in enumerate(tris):
        cen = (vs[tv[0]] + vs[tv[1]] + vs[tv[2]]) / 3.0
        loc, nrm, fi, dist = bvh.find_nearest(cen)
        if dist > 0.01: dropped += 1; continue
        Nn, _ = low_normal(cen)                                   # v2b: the OUTERMOST part along the skin normal (the visible one)
        hl, hn, hf, hd = bvh.ray_cast(cen + Nn * 0.006, -Nn, 0.012)
        if hl is not None: fi = hf
        pn = TPART[fi]; P = PARTS[pn]; base = len(P['vs'])
        P['vs'].extend(vs[i] for i in tv); P['tris'].append((base, base + 1, base + 2)); P['nl'].extend(nl[3 * k:3 * k + 3]); P['ndet'] += 1
        per[pn] = per.get(pn, 0) + 1
    rep['detail'].append({'obj': n, 'tris': len(tris), 'corners_set': nset, 'corners_kept': nkeep, 'far_corners_gt10mm': far, 'tris_dropped': dropped,
                          'to_parts': per, 'max_own_vs_skin_deg': round(facet * 57.2958, 2)})
for n, P in PARTS.items():
    tm = D.meshes.new('FUS_%s_high' % n); tm.from_pydata(P['vs'], [], P['tris']); tm.update()
    if len(tm.polygons) != len(P['tris']): raise RuntimeError('faces merged / dropped in ' + n)
    for p in tm.polygons: p.use_smooth = True
    tm.normals_split_custom_set(P['nl']); tm.materials.append(mat)
    ob = D.objects.new(tm.name, tm); sc.collection.objects.link(ob)
for x in D.objects: x.select_set(False)
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=OUTF, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=False, bake_anim=False, path_mode='STRIP')
rep['file'] = OUTF; rep['size'] = os.path.getsize(OUTF); rep['parts_with_detail'] = {n: P['ndet'] for n, P in PARTS.items() if P['ndet']}
json.dump(rep, open(OUTF + '.json', 'w'), indent=1); print('FUS_DETAIL_DONE', OUTF)
