# DO328JET gear-bay split (the author 2026-11-24: "You can start 1 2 and 3 now", item 3): with the gear up only a small part of each bay can be
# seen - through the round wheel cut-out of the main gear doors (the ~1.4 cm ring round the lower tyre) and through the nose-door seams at
# shallow angles.  r1 used a 346k-ray grid test (vis_dense.py) - too sparse: a 1.4M-ray leak check of the r1 candidate still hit hidden
# faces.  r2 input (bay_vis_r2.json, cloud tyre/vis_union.py): viewers = random points OUTSIDE the aircraft round each bay, rays aimed at
# random points of every bay triangle, repeated to convergence (vis_conv.py seed 2026, 400 passes) + an independent run (vis_valid.py
# seed 999, 150 passes), union grown by 2 triangle rings in glTF space -> mlg_l_00 34,952 / mlg_r_00 34,658 of 75,710, nlg_00 19,503 of
# 28,436 stay drawn (run with rings 0: the set is pre-grown).  r3 (bay_vis_r3.json, tyre/vis_union_r3.py): the r2 render check still showed
# single-pixel leaks along the fairing door seams to viewers beside / across the fuselage -> + vis_conv2 (viewers +-4.5 m) + three
# seam_hunt passes (504 jittered 600-px views per bay on the emulated split, every pixel that hits a hidden face) -> mlg_l_00 37,131 /
# mlg_r_00 36,281 / nlg_00 20,850 drawn, 85,594 triangles hidden with the gear up.  r4 (bay_vis_r4.json): + 3 single faces from two more
# independent checks (render_under 27 views: 1 px; seam_hunt_b 1,700 views, cameras outside the aircraft only: 2 px) -> 85,529 hidden.
# r5 (bay_vis_r5.json = the r4 set + each triangle's vertices): faces matched by their vertices (see below).  Those faces (+ N face
# rings) move to their own objects <name>_Vis with msfs_group mlg_l_vis / mlg_r_vis / nlg_vis (always drawn); the rest stays in the old
# groups, which the Exterior.xml P2 block hides again with the gear up.  Both pieces carry the original corner normals as custom normals
# (the exporter's P5 path keeps them), so the cut does not show in the shading.  Background; main never saved.
#   blender -b <in.blend> --python bay_split.py -- <in.blend> <out.blend> <vis_json> [rings]
import bpy, bmesh, sys, os, json, hashlib, time, traceback, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; INF, OUT, VIS = a[:3]; RINGS = int(a[3]) if len(a) > 3 else 3
D = bpy.data; R_ = {'t0': time.strftime('%H:%M:%S'), 'problems': [], 'groups': {}, 'rings': RINGS}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(m.name if m else '' for m in me.materials))
GROUPS = {'MLG_L': (['MLG_Bay_L', 'MLG_WellLiner_L'], 'mlg_l_vis'), 'MLG_R': (['MLG_Bay_R', 'MLG_WellLiner_R'], 'mlg_r_vis'),
          'NLG': (['NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing'], 'nlg_vis')}
try:
    R_['in_md5'] = md5f(INF)
    V = json.load(open(VIS)); bpy.context.scene.frame_set(0)
    ALL = [n for g in GROUPS.values() for n in g[0]]
    FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in ALL}
    newnames = {}
    for tag, (names, grp) in GROUPS.items():
        G = {}; trees = {}
        for n in names:
            o = D.objects[n]
            if o.data.users != 1: R_['problems'].append(n + ' mesh shared')
            M = o.matrix_world; vs = [M @ v.co for v in o.data.vertices]; ps = [list(p.vertices) for p in o.data.polygons]
            trees[n] = BVHTree.FromPolygons(vs, ps)
        hit = {n: set() for n in names}; far = 0
        if 'tris_blender' in V[tag]:
            # r5: exact match by vertices - a face is visible when it holds a vertex at each of a visible triangle's 3 corners (every
            # coincident face too).  r3 / r4 matched centroids to the nearest face: for non-planar faces the export's triangulation differs
            # from the BVH's, so ~1.3 % of the visible triangles went to the hidden part (real-export audit, cloud tyre/split_audit.py).
            from mathutils.kdtree import KDTree
            KD = {}; V2F = {}
            for n in names:
                o = D.objects[n]; M = o.matrix_world; kd = KDTree(len(o.data.vertices))
                for v in o.data.vertices: kd.insert(M @ v.co, v.index)
                kd.balance(); KD[n] = kd; vf = {}
                for p in o.data.polygons:
                    for vi in p.vertices: vf.setdefault(vi, []).append(p.index)
                V2F[n] = vf
            for tri in V[tag]['tris_blender']:
                ok = False
                for n in names:
                    sets = [{i for (_, i, _) in KD[n].find_range(Vector(c), 1e-4)} for c in tri]
                    if not all(sets): continue
                    cand = set(f for vi in sets[0] for f in V2F[n].get(vi, []))
                    for k in (1, 2): cand &= set(f for vi in sets[k] for f in V2F[n].get(vi, []))
                    if cand: hit[n] |= cand; ok = True
                if not ok: far += 1
            S = {'triangles': len(V[tag]['tris_blender']), 'not_matched': far, 'match': 'vertices', 'objects': {}}
        else:
            for c in V[tag]['centroids_blender']:
                best = None
                for n, t in trees.items():
                    r = t.find_nearest(Vector(c))
                    if r[0] is not None and (best is None or r[3] < best[2]): best = (n, r[2], r[3])
                if best is None or best[2] > 0.003: far += 1; continue
                hit[best[0]].add(best[1])
            S = {'centroids': len(V[tag]['centroids_blender']), 'not_matched': far, 'objects': {}}
        if far: R_['problems'].append('%s: %d visible triangles not matched to a face' % (tag, far))
        for n in names:
            o = D.objects[n]; me = o.data
            S.setdefault('modifiers', {})[n] = [m.type for m in o.modifiers]
            if not hit[n]: S['objects'][n] = {'faces_hit': 0}; continue
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
            sel = set(hit[n]); n0 = len(sel)
            for _ in range(RINGS):                                   # grow by face rings (shared vertices)
                vs = {v.index for i in sel for v in bm.faces[i].verts}
                sel |= {f.index for vi in vs for f in bm.verts[vi].link_faces}
            # original corner normals (object space) -> loop layer, so both pieces keep the uncut shading
            cn = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
            lay = bm.loops.layers.float_vector.new('p5_nrm')
            # bmesh loop order = mesh loop order per face when built by from_mesh
            for p in me.polygons:
                f = bm.faces[p.index]
                for l, mli in zip(f.loops, p.loop_indices): l[lay] = Vector(cn[mli])
            # vis piece
            b2 = bm.copy(); b2.faces.ensure_lookup_table()
            bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in sel], context='FACES')
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in sel], context='FACES')
            def to_mesh_custom(b, mesh):
                L = b.loops.layers.float_vector.get('p5_nrm'); nr = []
                for f in b.faces:
                    for l in f.loops: nr.append(tuple(l[L]))
                b.to_mesh(mesh); mesh.update()
                # loop order of to_mesh follows the bmesh face / loop order
                mesh.normals_split_custom_set([Vector(x).normalized() if Vector(x).length > 1e-9 else Vector((0, 0, 1)) for x in nr])
                if 'p5_nrm' in mesh.attributes: mesh.attributes.remove(mesh.attributes['p5_nrm'])
            me2 = me.copy(); me2.name = me.name + '_Vis'
            to_mesh_custom(b2, me2); to_mesh_custom(bm, me); b2.free(); bm.free()
            o2 = o.copy(); o2.data = me2; o2.name = o.name + '_Vis'
            for c in o.users_collection: c.objects.link(o2)
            o2['msfs_group'] = grp; o2['bay_vis_of'] = o.name
            o2.parent = o.parent; o2.matrix_world = o.matrix_world.copy()
            newnames[o2.name] = o.name
            S['objects'][n] = {'faces_hit': n0, 'faces_vis_after_rings': len(sel), 'faces_left': len(me.polygons), 'vis_obj': o2.name, 'vis_faces': len(me2.polygons),
                               'tris_vis': int(sum(len(p.vertices) - 2 for p in me2.polygons)), 'tris_left': int(sum(len(p.vertices) - 2 for p in me.polygons))}
        R_['groups'][tag] = S
    R_['new_objects'] = newnames
    bpy.context.view_layer.update()
    FP1 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in ALL and o.name not in newnames}
    R_['others_changed'] = [n for n in FP0 if FP0[n] != FP1.get(n)]
    if R_['others_changed']: R_['problems'].append('other objects changed: %d' % len(R_['others_changed']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False)
    R_['out'] = OUT; R_['out_md5'] = md5f(OUT)
except Exception:
    R_['problems'].append(traceback.format_exc())
R_['t1'] = time.strftime('%H:%M:%S')
json.dump(R_, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1, default=str)
