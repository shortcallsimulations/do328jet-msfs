# DO328JET texture set 'AVX' (GP-300 flight guidance panel, LC-60 chronometers, CD-850 clearance-delivery head) - UV unwrap, review build
# r1 (2026-10-20; the author: "once that is fixed this radio can be unwrapped and primed for painter", "You can also prepare the autopilot panel,
# the chrono, and the ctu for texturing" - ctu = the CD-850).  Same method as set 'DU' (tools/ck/du_uv/_du_uv_build.py r5): Smart UV 30 deg
# islands re-projected along their dominant plane, average island scale, hidden islands at 1/4 density, axis-aligned concave pack, 2048,
# margin 4 px.  Background, on the REVIEW COPY; saves it.  New UV map 'UV_TEX'.
#   * one layout per unique mesh: masters below, identical meshes (same topology) get the master's UVs by loop index (all 25 FGP buttons share
#     one, CRS / HDG knobs one, IAS / ALT one, DH / BARO rings + inner knobs, the R chronometer + its buttons = the L ones);
#   * only the PAINT / PLASTIC faces are unwrapped (TEX materials); legends (FGP / LC-60 / CD-850 lettering), lit parts, glass, LCDs and the
#     CD-850 display window keep their own materials and get UV (0, 0);
#   * hidden faces = behind the mounting surface (glareshield face at the unit, main panel for the CD-850) or facing into it -> 1/4 density.
# No os.remove / no sleeps.
import bpy, bmesh, math, json, os, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data; T = r"C:\dev\do328jet\blender\tools\ck\avx_uv"; UVN = 'UV_TEX'; RES = 2048; ANG = 30.0; SET = 'AVX'
TEX = {'M_FGP_Body', 'M_FGP_Bezel', 'M_OH_Back', 'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow',
       'M_LC60_Body', 'M_LC60_Face', 'M_LC60_Btn', 'M_CDH_Body', 'M_CDH_Frame', 'M_CDH_Btn'}
FGPB = ['YD', 'VS', 'VNAV', 'VL_R', 'VL_L', 'STBY', 'NAV', 'MLS_R', 'MLS_L', 'FMT_R', 'FMT_L', 'FMS_R', 'FMS_L', 'FLCH', 'CPL', 'BRG2_R',
        'BRG2_L', 'BRG1_R', 'BRG1_L', 'BC', 'BANK', 'APP', 'AP', 'ALTSEL']
GROUPS = [('GS_FGP', []),
          ('GS_FGP_HDG', ['GS_FGP_' + b for b in FGPB]),
          ('GS_FGP_CRS_L', ['GS_FGP_CRS_R', 'GS_FGP_HDG_L', 'GS_FGP_HDG_R']),
          ('GS_FGP_IAS', ['GS_FGP_ALT']),
          ('GS_FGP_DH_L_Ring', ['GS_FGP_DH_R_Ring', 'GS_FGP_BARO_L_Ring', 'GS_FGP_BARO_R_Ring']),
          ('GS_FGP_DH_L', ['GS_FGP_DH_R', 'GS_FGP_BARO_L', 'GS_FGP_BARO_R']),
          ('GS_FGP_HDG_L_Push', ['GS_FGP_HDG_R_Push']), ('GS_FGP_CRS_L_Push', ['GS_FGP_CRS_R_Push']),
          ('GS_FGP_DH_L_Push', ['GS_FGP_DH_R_Push']), ('GS_FGP_BARO_L_Push', ['GS_FGP_BARO_R_Push']),
          ('GS_FGP_PITCH_WHEEL', []),
          ('GS_Chrono_L', ['GS_Chrono_R']), ('GS_Chrono_L_STARTSTOP', ['GS_Chrono_R_STARTSTOP']),
          ('GS_Chrono_L_RESET', ['GS_Chrono_R_RESET']), ('GS_Chrono_L_MODE', ['GS_Chrono_R_MODE']),
          ('CKPT_CDH', []), ('CKPT_CDH_XFER', []), ('CKPT_CDH_SQ', []), ('CKPT_CDH_NAVAUD', []), ('CKPT_CDH_EMRG', []),
          ('CKPT_CDH_TUNE_O', []), ('CKPT_CDH_TUNE_I', [])]
MOUNT = {'GS_FGP': 'glare', 'GS_Chrono_L': 'glare', 'CKPT_CDH': 'panel'}   # bodies with hidden faces; knobs / buttons: all visible
LOG = {'groups': {}, 'errors': []}
dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    t = BVHTree.FromPolygons([tuple(o.matrix_world @ v.co) for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False)
    oe.to_mesh_clear(); return t
GL = bvh(D.objects['CKPT_Glareshield'])
def mount_plane(o, kind):
    c = o.matrix_world.translation.copy()
    if kind == 'panel':
        n = Vector((0.0, 1.0, 0.140535)).normalized(); p0 = Vector((c.x, 3.167 - 0.140535 * (c.z - 2.703), c.z)); return p0, n
    loc, n, i, d = GL.find_nearest(c, 0.3)
    n = n.normalized()
    if n.y < 0: n = -n
    return loc, n
def hidden_faces(o):
    k = MOUNT.get(o.name)
    if not k: return set()
    p0, n = mount_plane(o, k); mw = o.matrix_world; R3 = mw.to_3x3(); me = o.data; H = set()
    W = [mw @ v.co for v in me.vertices]
    for p in me.polygons:
        dmax = max((W[i] - p0).dot(n) for i in p.vertices)
        if dmax < 0.0002 or (R3 @ p.normal).normalized().dot(n) < -0.7: H.add(p.index)
    LOG.setdefault('mount', {})[o.name] = [round(x, 4) for x in tuple(p0) + tuple(n)]
    return H
def sig(me):
    return [len(p.vertices) for p in me.polygons], [l.vertex_index for l in me.loops]
# ---- combined mesh of the masters' TEX faces
V = []; F = []; HID = []; MAP = []   # MAP: (group, polygon index)
for gi, (m, _) in enumerate(GROUPS):
    o = D.objects[m]; me = o.data; hf = hidden_faces(o); names = [x.name if x else '' for x in me.materials]
    vmap = {}
    for p in me.polygons:
        if names[p.material_index] not in TEX: continue
        f = []
        for i in p.vertices:
            if i not in vmap: vmap[i] = len(V); V.append(tuple(me.vertices[i].co + Vector((gi * 1.0, 0, 0))))
            f.append(vmap[i])
        F.append(f); HID.append(p.index in hf); MAP.append((gi, p.index))
tm = D.meshes.new('_AVXUV_tmp'); tm.from_pydata(V, [], F); tm.update()
to = D.objects.new('_AVXUV_tmp', tm); bpy.context.scene.collection.objects.link(to)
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
# ---- write back: masters (non-TEX faces -> (0, 0)), then the identical meshes by loop index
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
    sm = sig(me); done = []
    for c in copies:
        co = D.objects.get(c)
        if co is None: LOG['errors'].append('missing ' + c); continue
        if co.data.users > 1: co.data = co.data.copy()
        if sig(co.data) != sm: LOG['errors'].append('topology differs ' + c); continue
        cl = co.data.uv_layers.get(UVN) or co.data.uv_layers.new(name=UVN)
        for k in range(len(me.loops)): cl.data[k].uv = lay.data[k].uv
        co.data.uv_layers.active = cl; co['tex_set'] = SET; co['tex_master'] = m; done.append(c)
    hf = hidden_faces(o); names = [x.name if x else '' for x in me.materials]; a3 = au = h3 = hu = 0.0; dev = []
    for p in me.polygons:
        if names[p.material_index] not in TEX: continue
        uv = [lay.data[p.loop_start + k].uv for k in range(p.loop_total)]; A = 0.0
        for k in range(1, len(uv) - 1): A += abs((uv[k] - uv[0]).cross(uv[k + 1] - uv[0])) / 2
        if p.index in hf: h3 += p.area; hu += A
        else:
            a3 += p.area; au += A
            if p.area > 1e-7: dev.append(A / p.area)
    dev.sort(); med = dev[len(dev) // 2] if dev else 1; dv = sorted(abs(x / med - 1) for x in dev)
    LOG['groups'][m] = {'copies': done, 'faces': len(me.polygons), 'hidden_faces': len(hf),
                        'px_per_m_visible': round(math.sqrt(au / a3) * RES) if a3 else None, 'px_per_m_hidden': round(math.sqrt(hu / h3) * RES) if h3 else None,
                        'uv_fill_pct': round((au + hu) * 100, 2), 'area_dev_p95_pct': round(dv[int(len(dv) * 0.95)] * 100, 1) if dv else None}
LOG['uv_fill_total_pct'] = round(sum(g['uv_fill_pct'] for g in LOG['groups'].values()), 1)
DUMP = {}
for m, _ in GROUPS:
    me = D.objects[m].data; lay = me.uv_layers[UVN]; hf = hidden_faces(D.objects[m]); names = [x.name if x else '' for x in me.materials]
    DUMP[m] = [[[round(lay.data[p.loop_start + k].uv[0], 5), round(lay.data[p.loop_start + k].uv[1], 5)] for k in range(p.loop_total)] + [1 if p.index in hf else 0, names[p.material_index]]
               for p in me.polygons if names[p.material_index] in TEX]
json.dump(DUMP, open(os.path.join(T, '_avx_uv_dump.json'), 'w'))
D.objects.remove(to); D.meshes.remove(tm)
D.objects['GS_FGP']['avx_uv_review'] = 1
json.dump(LOG, open(os.path.join(T, '_avx_uv_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('AVXUV_BUILD_DONE', LOG['islands'], LOG['hidden_islands'], LOG['uv_fill_total_pct'], len(LOG['errors']))
