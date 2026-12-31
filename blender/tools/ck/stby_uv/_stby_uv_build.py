# DO328JET texture set 'STBY' (standby attitude indicator, standby altimeter, standby compass) - UV unwrap, review build r1 (2026-10-20;
# the author: "You can also prep the standby instruments for texturing").  Same method as sets 'DU' / 'AVX' (tools/ck/avx_uv/_avx_uv_build.py):
# Smart UV 30 deg islands re-projected along their dominant plane, average island scale, hidden islands at 1/4 density, axis-aligned concave
# pack, 2048, margin 4 px.  Background, on the REVIEW COPY; saves it.  New UV map 'UV_TEX'.
#   * masters only, no copies (ADI knob and altimeter knob differ in topology);
#   * only the PAINT / METAL faces are unwrapped (TEX materials); glass, the gauge dials (CKPT_StbyADI_Dial / _Alt_Dial keep their gauge
#     'UVMap'), markings and lettering (M_STBY_Mark, M_PL_TxtDark, M_CMP_Engrave, M_CMP_CardInk, M_CMP_Lubber) and the compass mount pad
#     in the liner material (M_CkLiner) keep their own materials and get UV (0, 0);
#   * hidden faces: the instrument faces sit BEHIND the panel plane (dial recessed ~15 mm), so the mount-plane rule of AVX does not fit -
#     instead a ray test: a face is visible when its centre or a corner (lifted 0.1 mm along the normal) sees one of the crew eye points
#     (both seats, head moved +-0.12 m sideways, 3 heights, 2 fore/aft = 36) past the cockpit geometry within 0.6 m (glass and click boxes
#     ignored; the moving flag and compass card are not occluders).  Bodies only (ADI, altimeter, compass); knobs, flag and card all visible.
# No file deletion, no sleeps.
import bpy, bmesh, math, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data; T = r"C:\dev\do328jet\blender\tools\ck\stby_uv"; os.makedirs(T, exist_ok=True)
UVN = 'UV_TEX'; RES = 2048; ANG = 30.0; SET = 'STBY'
TEX = {'M_IN_Case', 'M_STBY_BezelA', 'M_STBY_BezelB', 'M_STBY_Ring', 'M_STBY_Mask', 'M_GP_Screw', 'M_STBY_Plane', 'M_STBY_PlaneK',
       'M_STBY_Flag', 'M_STBY_Knob', 'M_OH_KnobLine', 'M_CMP_Body', 'M_CMP_Interior', 'M_OH_Back', 'M_OH_Chrome', 'M_CMP_Plate',
       'M_CMP_Bayonet', 'M_CMP_CardBlk'}
GROUPS = [('CKPT_StbyADI', []), ('CKPT_StbyADI_Flag', []), ('CKPT_StbyADI_KNOB', []), ('CKPT_StbyAlt', []), ('CKPT_StbyAlt_KNOB', []),
          ('CKPT_StbyCompass', []), ('CKPT_StbyCompass_Card', [])]
BODIES = {'CKPT_StbyADI', 'CKPT_StbyAlt', 'CKPT_StbyCompass'}
NOOCC = {'CKPT_StbyADI_Flag', 'CKPT_StbyCompass_Card'}
LOG = {'groups': {}, 'errors': []}
dg = bpy.context.evaluated_depsgraph_get()
EYES = [Vector((sx * 0.466 + dx, y, z)) for sx in (1.0, -1.0) for dx in (-0.12, 0.0, 0.12) for y in (4.00, 4.25) for z in (3.08, 3.163, 3.25)]
def occluders(centre, rad=0.6):
    V = []; F = []
    for o in D.objects:
        if o.type != 'MESH' or o.hide_render or o.name in NOOCC: continue
        if o.name.endswith(('_Click', '_Glass', '_Lit')) or o.name.startswith(('CUT', 'GLASS_', 'LIVE_', 'BAKE_', 'REF_')): continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))); hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
        q = Vector((min(max(centre.x, lo.x), hi.x), min(max(centre.y, lo.y), hi.y), min(max(centre.z, lo.z), hi.z)))
        if (q - centre).length > rad: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(V)
        nm = [m.name if m else '' for m in me.materials]
        V.extend(tuple(mw @ v.co) for v in me.vertices)
        for p in me.polygons:
            mn = nm[p.material_index] if p.material_index < len(nm) else ''
            if 'Glass' in mn or mn in ('M_OH_Click',): continue
            F.append([b + i for i in p.vertices])
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, all_triangles=False), len(F)
def hidden_faces(o):
    if o.name not in BODIES: return set()
    mw = o.matrix_world; NM = mw.to_3x3().inverted().transposed(); me = o.data
    bv, nf = occluders(mw.translation); H = set(); W = [mw @ v.co for v in me.vertices]
    for p in me.polygons:
        n = (NM @ p.normal).normalized(); pts = [mw @ p.center] + [W[i] for i in p.vertices]
        vis = False
        for e in EYES:
            if n.dot(e - pts[0]) <= 0: continue
            for q in pts:
                q2 = q + n * 0.0001; d = e - q2; L = d.length
                hit = bv.ray_cast(q2, d / L, L)
                if hit[0] is None: vis = True; break
            if vis: break
        if not vis: H.add(p.index)
    LOG.setdefault('vis', {})[o.name] = {'occluder_faces': nf, 'hidden': len(H), 'faces': len(me.polygons)}
    return H
HCACHE = {}
def hidden(o):
    if o.name not in HCACHE: HCACHE[o.name] = hidden_faces(o)
    return HCACHE[o.name]
def sig(me):
    return [len(p.vertices) for p in me.polygons], [l.vertex_index for l in me.loops]
# ---- combined mesh of the masters' TEX faces
V = []; F = []; HID = []; MAP = []
for gi, (m, _) in enumerate(GROUPS):
    o = D.objects[m]; me = o.data; hf = hidden(o); names = [x.name if x else '' for x in me.materials]
    vmap = {}
    for p in me.polygons:
        if names[p.material_index] not in TEX: continue
        f = []
        for i in p.vertices:
            if i not in vmap: vmap[i] = len(V); V.append(tuple(me.vertices[i].co + Vector((gi * 1.0, 0, 0))))
            f.append(vmap[i])
        F.append(f); HID.append(p.index in hf); MAP.append((gi, p.index))
tm = D.meshes.new('_STBYUV_tmp'); tm.from_pydata(V, [], F); tm.update()
to = D.objects.new('_STBYUV_tmp', tm); bpy.context.scene.collection.objects.link(to)
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active = to; to.select_set(True)
tm.uv_layers.new(name=UVN)
bpy.context.scene.tool_settings.use_uv_select_sync = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(ANG), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
def islands(bm, uvl):
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); isl = []
        while st:
            g = st.pop(); isl.append(g)
            for l in g.loops:
                e = l.edge
                for h in e.link_faces:
                    if h.index in seen: continue
                    la = [x for x in h.loops if x.edge == e][0]
                    if (la[uvl].uv - l.link_loop_next[uvl].uv).length < 1e-6 and (la.link_loop_next[uvl].uv - l[uvl].uv).length < 1e-6:
                        seen.add(h.index); st.append(h)
        out.append(isl)
    return out
bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]
for isl in islands(bm, uvl):                          # dominant-plane re-projection (flat faces keep their exact shape)
    f0 = max(isl, key=lambda f: f.calc_area()); n0 = f0.normal.copy(); ns = Vector((0, 0, 0))
    for f in isl:
        if f.normal.length > 0.5 and f.normal.angle(n0, 1.0) < math.radians(8): ns += f.normal * f.calc_area()
    n = ns.normalized() if ns.length > 1e-12 else n0; e1 = n.orthogonal().normalized(); e2 = n.cross(e1)
    for f in isl:
        for l in f.loops: q = l.vert.co; l[uvl].uv = (q.dot(e1), q.dot(e2))
bm.to_mesh(tm); bm.free(); tm.update()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]; n_isl = n_hid = 0
for isl in islands(bm, uvl):
    n_isl += 1
    if all(HID[g.index] for g in isl):
        n_hid += 1; ls = [l for g in isl for l in g.loops]; c = sum((l[uvl].uv for l in ls), Vector((0, 0))) / len(ls)
        for l in ls: l[uvl].uv = c + (l[uvl].uv - c) * 0.25
bm.to_mesh(tm); bm.free(); tm.update()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=4.0 / RES, shape_method='CONCAVE'); LOG['pack'] = 'AXIS_ALIGNED'
except Exception as ex:
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=4.0 / RES, shape_method='CONCAVE'); LOG['pack'] = 'ANY (%s)' % ex
bpy.ops.object.mode_set(mode='OBJECT')
LOG['islands'] = n_isl; LOG['hidden_islands'] = n_hid
# ---- write back: masters (non-TEX faces -> (0, 0))
uvt = tm.uv_layers[UVN].data; back = {}
for ti, (gi, pi) in enumerate(MAP): back[(gi, pi)] = ti
for gi, (m, copies) in enumerate(GROUPS):
    o = D.objects[m]; me = o.data
    if me.users > 1: o.data = me = me.copy()
    lay = me.uv_layers.get(UVN) or me.uv_layers.new(name=UVN)
    for p in me.polygons:
        ti = back.get((gi, p.index))
        if ti is None:
            for k in range(p.loop_total): lay.data[p.loop_start + k].uv = (0.0, 0.0)
        else:
            tp = tm.polygons[ti]; assert tp.loop_total == p.loop_total
            for k in range(p.loop_total): lay.data[p.loop_start + k].uv = uvt[tp.loop_start + k].uv
    me.uv_layers.active = lay; o['tex_set'] = SET; o['tex_master'] = m
    hf = hidden(o); names = [x.name if x else '' for x in me.materials]; a3 = au = h3 = hu = 0.0; dev = []
    for p in me.polygons:
        if names[p.material_index] not in TEX: continue
        uv = [lay.data[p.loop_start + k].uv for k in range(p.loop_total)]; A = 0.0
        for k in range(1, len(uv) - 1): A += abs((uv[k] - uv[0]).cross(uv[k + 1] - uv[0])) / 2
        if p.index in hf: h3 += p.area; hu += A
        else:
            a3 += p.area; au += A
            if p.area > 1e-7: dev.append(A / p.area)
    dev.sort(); med = dev[len(dev) // 2] if dev else 1; dv = sorted(abs(x / med - 1) for x in dev)
    LOG['groups'][m] = {'faces': len(me.polygons), 'tex_faces': sum(1 for p in me.polygons if names[p.material_index] in TEX), 'hidden_faces': len(hf),
                        'px_per_m_visible': round(math.sqrt(au / a3) * RES) if a3 else None, 'px_per_m_hidden': round(math.sqrt(hu / h3) * RES) if h3 else None,
                        'uv_fill_pct': round((au + hu) * 100, 2), 'area_dev_p95_pct': round(dv[int(len(dv) * 0.95)] * 100, 1) if dv else None}
LOG['uv_fill_total_pct'] = round(sum(g['uv_fill_pct'] for g in LOG['groups'].values()), 1)
DUMP = {}
for m, _ in GROUPS:
    me = D.objects[m].data; lay = me.uv_layers[UVN]; hf = hidden(D.objects[m]); names = [x.name if x else '' for x in me.materials]
    DUMP[m] = [[[round(lay.data[p.loop_start + k].uv[0], 5), round(lay.data[p.loop_start + k].uv[1], 5)] for k in range(p.loop_total)] + [1 if p.index in hf else 0, names[p.material_index]]
               for p in me.polygons if names[p.material_index] in TEX]
json.dump(DUMP, open(os.path.join(T, '_stby_uv_dump.json'), 'w'))
D.objects.remove(to); D.meshes.remove(tm)
D.objects['CKPT_StbyADI']['stby_uv_review'] = 1
json.dump(LOG, open(os.path.join(T, '_stby_uv_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('STBYUV_BUILD_DONE', LOG['islands'], LOG['hidden_islands'], LOG['uv_fill_total_pct'], len(LOG['errors']))
