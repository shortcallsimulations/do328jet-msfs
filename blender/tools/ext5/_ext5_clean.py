# DO328JET ext5 - exterior TEXTURE-PREP FREEZE + CLEAN (quad step 5, generic part). Shared by the review build and the apply job.
# Shape-preserving: no vertex is moved (except merges inside 1 um degenerate edges), only faces are restructured.
#   1. live BOOLEAN modifiers applied (evaluated mesh; cutter materials kept as the export sees them); the pre-boolean mesh is kept as
#      '<mesh>_pre_ext5' (fake user) and the modifier settings in the object prop 'ext5_bools' (JSON) -> reversible;
#   2. degenerate edges / zero-area faces dissolved (1 um), loose vertices deleted;
#   3. every n-gon (> 4 sides) -> BEAUTY triangulation + join_triangles inside that n-gon's triangles (same material / sharp / seam / UV)
#      -> quad-dominant fills (airfoil caps become ladders); the rest of the mesh is untouched.
# Targets: every visible exterior mesh (not interior, not BAKE_ / CUT / REF_ / review helpers).
import bpy, bmesh, math, json
from mathutils.kdtree import KDTree
TAG = 'R2'
INT_PREFIX = ('CKPT_', 'OH_', 'CAB_', 'INT_', 'PED_', 'MP_', 'GS_', 'EFB', 'LIGHT_Int', 'BAG_')
SKIP = ('BAKE_', 'CUT', 'REF_', 'x5', 'QUAD_', 'FUSQ_')
def is_interior(o):
    cs = [c.name for c in o.users_collection]
    return any(c.startswith(('INT_', 'CAB_', 'CKPT')) for c in cs) or o.name.startswith(INT_PREFIX)
def targets():
    return [o for o in bpy.data.objects if o.type == 'MESH' and not is_interior(o) and not o.hide_render and not o.name.startswith(SKIP)]
def _bool_spec(m):
    return dict(name=m.name, operation=m.operation, solver=m.solver, operand_type=m.operand_type,
                object=m.object.name if getattr(m, 'object', None) else None, collection=m.collection.name if getattr(m, 'collection', None) else None,
                show_viewport=m.show_viewport, show_render=m.show_render)
def apply_booleans(ob):
    mods = list(ob.modifiers)
    if not any(m.type == 'BOOLEAN' for m in mods): return None
    if any(m.type != 'BOOLEAN' for m in mods): return {'skip': 'non-boolean modifiers present'}
    if any(s.link == 'OBJECT' for s in ob.material_slots): return {'skip': 'object-linked material slots'}
    dg = bpy.context.evaluated_depsgraph_get()
    old = ob.data; nm = old.name
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    spec = [_bool_spec(m) for m in mods]
    ob['ext5_bools'] = json.dumps(spec)
    for m in list(ob.modifiers): ob.modifiers.remove(m)
    ob.data = me
    old.name = nm+'_pre_ext5'; old.use_fake_user = True; me.name = nm
    # drop trailing material slots nothing uses (cutter materials the TRANSFER booleans appended; no face kept them)
    used = set(p.material_index for p in me.polygons); dropped = []
    while len(me.materials) > 1 and (len(me.materials)-1) not in used:
        m = me.materials.pop(index=len(me.materials)-1); dropped.append(m.name if m else None)
    return {'applied': [s['name'] for s in spec], 'mats': [m.name if m else None for m in me.materials], 'dropped_slots': dropped}
def _stats(bm):
    return {'v': len(bm.verts), 'f': len(bm.faces), 'tris': sum(len(f.verts)-2 for f in bm.faces), 'ngons': sum(1 for f in bm.faces if len(f.verts) > 4),
            'max_ngon': max([len(f.verts) for f in bm.faces] + [0]), 'tri_faces': sum(1 for f in bm.faces if len(f.verts) == 3),
            'quads': sum(1 for f in bm.faces if len(f.verts) == 4), 'sharp': sum(1 for e in bm.edges if not e.smooth),
            'area': round(sum(f.calc_area() for f in bm.faces), 6), 'zero_area': sum(1 for f in bm.faces if f.calc_area() < 1e-10),
            'loose_v': sum(1 for v in bm.verts if not v.link_edges)}
def clean_mesh(me, ang_face=3.0, ang_shape=60.0):
    bm = bmesh.new(); bm.from_mesh(me)
    s0 = _stats(bm)
    kd = KDTree(len(bm.verts))
    for i, v in enumerate(bm.verts): kd.insert(v.co, i)
    kd.balance()
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    loose = [v for v in bm.verts if not v.link_edges]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        r = bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
        tris = [f for f in r['faces'] if f.is_valid]
        bmesh.ops.join_triangles(bm, faces=tris, cmp_seam=True, cmp_sharp=True, cmp_uvs=True, cmp_vcols=True, cmp_materials=True,
                                 angle_face_threshold=math.radians(ang_face), angle_shape_threshold=math.radians(ang_shape))
        # n-gons with collinear boundary vertices can leave zero-area triangles: rotate their longest edge (two real triangles result)
        for _ in range(4):
            bad = [f for f in bm.faces if len(f.verts) == 3 and f.calc_area() < 1e-10]
            if not bad: break
            es = []
            for f in bad:
                e = max(f.edges, key=lambda e: e.calc_length())
                if len(e.link_faces) == 2 and e not in es: es.append(e)
            if not es: break
            bmesh.ops.rotate_edges(bm, edges=es, use_ccw=False)
    s1 = _stats(bm)
    dmax = 0.0
    for v in bm.verts:
        co, i, d = kd.find(v.co); dmax = max(dmax, d)
    s1['vmove_max_mm'] = round(dmax*1000, 4)
    bm.to_mesh(me); bm.free(); me.update()
    return s0, s1
def run(args=None):
    args = args or {}
    only = set(args.get('only', [])) or None
    rep = {'tag': TAG, 'bools': {}, 'objects': {}, 'skipped': {}}
    tg = [o for o in targets() if (only is None or o.name in only)]
    for o in tg:
        if o.get('ext5_freeze'): rep['skipped'][o.name] = 'already frozen'; continue
        if o.data.shape_keys: rep['skipped'][o.name] = 'shape keys'; continue
        b = apply_booleans(o)
        if b: rep['bools'][o.name] = b
    done = set()
    for o in tg:
        if o.name in rep['skipped']: continue
        me = o.data
        if me.name in done: o['ext5_freeze'] = TAG; continue
        s0, s1 = clean_mesh(me, args.get('ang_face', 3.0), args.get('ang_shape', 60.0))
        done.add(me.name); o['ext5_freeze'] = TAG
        if s0 != {k: v for k, v in s1.items() if k != 'vmove_max_mm'}:
            rep['objects'][o.name] = {'before': s0, 'after': s1, 'users': me.users}
    tot = lambda k, w: sum(r[w][k] for r in rep['objects'].values())
    rep['summary'] = {'targets': len(tg), 'changed': len(rep['objects']), 'bool_objects': len(rep['bools']),
                      'ngons_before': tot('ngons', 'before'), 'ngons_after': tot('ngons', 'after'),
                      'tris_before': tot('tris', 'before'), 'tris_after': tot('tris', 'after'),
                      'zero_area_before': tot('zero_area', 'before'), 'zero_area_after': tot('zero_area', 'after'),
                      'loose_before': tot('loose_v', 'before'), 'loose_after': tot('loose_v', 'after'),
                      'vmove_max_mm': max([r['after']['vmove_max_mm'] for r in rep['objects'].values()] + [0]),
                      'area_change_max': max([abs(r['after']['area']-r['before']['area']) for r in rep['objects'].values()] + [0])}
    return rep
def restore(ob):
    """undo the boolean freeze on one object (cleaned geometry of non-boolean objects comes back only from the backup file)"""
    spec = json.loads(ob['ext5_bools']); pre = bpy.data.meshes.get(ob.data.name+'_pre_ext5')
    cur = ob.data; nm = cur.name; ob.data = pre; pre.name = nm; pre.use_fake_user = False; bpy.data.meshes.remove(cur)
    for s in spec:
        m = ob.modifiers.new(s['name'], 'BOOLEAN'); m.operation = s['operation']; m.solver = s['solver']; m.operand_type = s['operand_type']
        if s['object']: m.object = bpy.data.objects[s['object']]
        if s['collection']: m.collection = bpy.data.collections[s['collection']]
        m.show_viewport = s['show_viewport']; m.show_render = s['show_render']
    del ob['ext5_bools']; del ob['ext5_freeze']
