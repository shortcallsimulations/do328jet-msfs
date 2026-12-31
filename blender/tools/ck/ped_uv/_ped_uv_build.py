# DO328JET texture set 'PED' (pedestal avionics units: CDU, RMU L/R, audio panels L/R, reversionary panel) - UV unwrap, review build r3
# (2026-10-22; the author: "You texture and do the same with the cdu, rtu, audio panel, and reversionary panel", "Yes I meant the RMU",
# then "You can open painter and close it when you're done").  Same method as sets DU / AVX (tools/ck/avx_uv/_avx_uv_build.py):
# Smart UV 30 deg islands re-projected along their dominant plane, average island scale, back faces (pointing into the pedestal) at 1/4
# density, axis-aligned concave pack; here 4096 with an 8 px margin (the author: "Max realism").  Background, on the REVIEW COPY (pedestal
# lettering already converted to texture quads); saves it.  UV map 'UV_TEX'.
#   * groups found automatically: parts whose PAINT / PLASTIC (TEX) faces have the same topology and the same face areas (within 2 %)
#     share one layout (24 RMU line keys, the audio knobs, the reversionary knobs, RMU R = RMU L, ...);
#   * only TEX faces are unwrapped; every other face (lettering quads, lamps, lenses, screens, lit legends) KEEPS its UV_TEX (the
#     lettering atlas) or gets (0, 0) where the layer is new.
# No os.remove / no sleeps.   Outputs: _ped_uv_build.json (log), _ped_uv_dump.json (masters' TEX polygons for the base maps),
# _ped_uv_uvs.json (every part: topology signature + full UV_TEX, for the later apply on the main file).
import bpy, bmesh, math, json, os, hashlib
from mathutils import Vector
D = bpy.data; T = r"C:\dev\do328jet\blender\tools\ck\ped_uv"; UVN = 'UV_TEX'; RES = 4096; ANG = 30.0; SET = 'PED'; MARGIN_PX = 8
PRE = ('CKPT_PED_CDU', 'CKPT_PED_RMU', 'CKPT_PED_AUDIO', 'CKPT_PED_SELECT')
TEX = {'M_PedKnob', 'M_PedKey', 'M_PedUnit', 'M_PedUnitFace', 'M_PedSlot', 'M_PedDzus', 'M_PedGrey', 'M_PedKeyBar', 'M_PedKnobLine', 'M_PedRecess'}
UNITS = ['CKPT_PED_CDU', 'CKPT_PED_RMU_L', 'CKPT_PED_RMU_R', 'CKPT_PED_AUDIO_L', 'CKPT_PED_AUDIO_R', 'CKPT_PED_SELECT']
LOG = {'groups': {}, 'errors': [], 'res': RES}
def names(me): return [x.name if x else '' for x in me.materials]
def unit_of(o):
    u = o
    while u.parent is not None and u.name not in UNITS: u = u.parent
    if u.name in UNITS: return u.name
    for k in sorted(UNITS, key=len, reverse=True):
        if o.name.startswith(k): return k
    return None
PARTS = [o for o in D.objects if o.type == 'MESH' and o.name.startswith(PRE) and not o.name.endswith('_Lit') and '_Lit_' not in o.name
         and any(n in TEX for n in names(o.data))]
PARTS.sort(key=lambda o: o.name)
# front normal per unit (area-weighted TEX normal of the unit body, world space)
FRONT = {}
for u in UNITS:
    o = D.objects[u]; R3 = o.matrix_world.to_3x3(); nm = names(o.data)
    s = sum(((R3 @ p.normal) * p.area for p in o.data.polygons if nm[p.material_index] in TEX), Vector())
    FRONT[u] = s.normalized()
LOG['front_measured'] = {k: [round(x, 3) for x in v] for k, v in FRONT.items()}
# r2: all six units sit on the same pedestal slope; the CDU's TEX area is dominated by its rear housing (measured normal points aft), so
# use the slope normal of the five other units for every unit
FRONT = {k: Vector((0.0, 0.584, 0.812)).normalized() for k in FRONT}
def tex_polys(o):
    nm = names(o.data); return [p for p in o.data.polygons if nm[p.material_index] in TEX]
def tex_sig(o):
    tp = tex_polys(o); remap = {}; s = []
    for p in tp:
        q = []
        for i in p.vertices:
            if i not in remap: remap[i] = len(remap)
            q.append(remap[i])
        s.append(tuple(q))
    sc = o.matrix_world.to_scale(); k = abs(sc.x * sc.y * sc.z) ** (2.0 / 3.0)
    return hashlib.md5(repr(s).encode()).hexdigest(), [p.area * k for p in tp]
def full_sig(me):
    h = hashlib.md5(); h.update(str([len(p.vertices) for p in me.polygons]).encode()); h.update(str([l.vertex_index for l in me.loops]).encode()); return h.hexdigest()
# ---- groups
groups = []   # [master, [copies]]
SIG = {o.name: tex_sig(o) for o in PARTS}
for o in PARTS:
    h, a = SIG[o.name]
    for g in groups:
        hm, am = SIG[g[0].name]
        if hm == h and len(am) == len(a) and all(abs(x - y) <= 0.02 * max(x, y, 1e-9) for x, y in zip(am, a)): g[1].append(o); break
    else: groups.append([o, []])
LOG['n_parts'] = len(PARTS); LOG['n_groups'] = len(groups)
def hidden(o):
    u = unit_of(o); n = FRONT.get(u)
    if n is None: return set()
    R3 = o.matrix_world.to_3x3(); return {p.index for p in tex_polys(o) if (R3 @ p.normal).normalized().dot(n) < -0.5}
# ---- combined mesh of the masters' TEX faces (object scale applied, groups 0.5 m apart)
V = []; F = []; HID = []; MAP = []
for gi, (m, _) in enumerate(groups):
    me = m.data; hf = hidden(m); vmap = {}; S = m.matrix_world.to_scale()
    for p in tex_polys(m):
        f = []; hk = p.index in hf             # r3: hidden and visible faces never share vertices -> never one island
        for i in p.vertices:
            if (i, hk) not in vmap:
                c = me.vertices[i].co; vmap[(i, hk)] = len(V); V.append((c.x * S.x + gi * 0.5, c.y * S.y, c.z * S.z))
            f.append(vmap[(i, hk)])
        F.append(f); HID.append(p.index in hf); MAP.append((gi, p.index))
tm = D.meshes.new('_PEDUV_tmp'); tm.from_pydata(V, [], F); tm.update()
to = D.objects.new('_PEDUV_tmp', tm); bpy.context.scene.collection.objects.link(to)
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
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=float(MARGIN_PX) / RES, shape_method='CONCAVE'); LOG['pack'] = 'AXIS_ALIGNED'
except Exception as ex:
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=float(MARGIN_PX) / RES, shape_method='CONCAVE'); LOG['pack'] = 'ANY (%s)' % ex
bpy.ops.object.mode_set(mode='OBJECT')
LOG['islands'] = n_isl; LOG['hidden_islands'] = n_hid
# ---- write back: masters' TEX faces from the packed layout, other faces keep their UV_TEX (lettering atlas) or (0, 0) if new
uvt = tm.uv_layers[UVN].data; back = {(gi, pi): ti for ti, (gi, pi) in enumerate(MAP)}
def put(o, src_uv):          # src_uv: {polygon index: [uv per loop]} for the TEX faces
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    new = me.uv_layers.get(UVN) is None
    lay = me.uv_layers.get(UVN) or me.uv_layers.new(name=UVN)
    for p in me.polygons:
        if p.index in src_uv:
            for k, uv in enumerate(src_uv[p.index]): lay.data[p.loop_start + k].uv = uv
        elif new:
            for k in range(p.loop_total): lay.data[p.loop_start + k].uv = (0.0, 0.0)
    me.uv_layers.active = lay
    return lay
for gi, (m, copies) in enumerate(groups):
    src = {}
    for p in tex_polys(m):
        tp = tm.polygons[back[(gi, p.index)]]; assert tp.loop_total == p.loop_total
        src[p.index] = [tuple(uvt[tp.loop_start + k].uv) for k in range(p.loop_total)]
    put(m, src); m['tex_set'] = SET; m['tex_master'] = m.name
    order = [p.index for p in tex_polys(m)]
    for c in copies:
        cord = [p.index for p in tex_polys(c)]
        put(c, {ci: src[mi] for ci, mi in zip(cord, order)}); c['tex_set'] = SET; c['tex_master'] = m.name
    me = m.data; lay = me.uv_layers[UVN]; hf = hidden(m); a3 = au = h3 = hu = 0.0; dev = []; S = m.matrix_world.to_scale(); k3 = abs(S.x * S.y * S.z) ** (2.0 / 3.0)
    for p in tex_polys(m):
        uv = [lay.data[p.loop_start + k].uv for k in range(p.loop_total)]; A = 0.0
        for k in range(1, len(uv) - 1): A += abs((uv[k] - uv[0]).cross(uv[k + 1] - uv[0])) / 2
        pa = p.area * k3
        if p.index in hf: h3 += pa; hu += A
        else:
            a3 += pa; au += A
            if pa > 1e-8: dev.append(A / pa)
    dev.sort(); med = dev[len(dev) // 2] if dev else 1; dv = sorted(abs(x / med - 1) for x in dev)
    LOG['groups'][m.name] = {'copies': [c.name for c in copies], 'tex_faces': len(order), 'hidden_faces': len(hf),
                             'px_per_mm': round(math.sqrt(au / a3) * RES / 1000, 2) if a3 else None, 'px_per_mm_hidden': round(math.sqrt(hu / h3) * RES / 1000, 2) if h3 else None,
                             'uv_fill_pct': round((au + hu) * 100, 3), 'area_dev_p95_pct': round(dv[int(len(dv) * 0.95)] * 100, 1) if dv else None}
LOG['uv_fill_total_pct'] = round(sum(g['uv_fill_pct'] for g in LOG['groups'].values()), 1)
DUMP = {}; UVS = {}
for gi, (m, copies) in enumerate(groups):
    me = m.data; lay = me.uv_layers[UVN]; hf = hidden(m); nm = names(me)
    DUMP[m.name] = [[[round(lay.data[p.loop_start + k].uv[0], 6), round(lay.data[p.loop_start + k].uv[1], 6)] for k in range(p.loop_total)] + [1 if p.index in hf else 0, nm[p.material_index]]
                    for p in tex_polys(m)]
    for o in [m] + copies:
        me = o.data; lay = me.uv_layers[UVN]; fl = [0.0] * (2 * len(me.loops)); lay.data.foreach_get('uv', fl)
        UVS[o.name] = {'sig': full_sig(me), 'loops': len(me.loops), 'uv': [round(x, 6) for x in fl], 'master': m.name}
MATS = {}
for o in PARTS:
    for n in names(o.data):
        mt = D.materials.get(n)
        if mt and n not in MATS: MATS[n] = {'diffuse': [round(x, 4) for x in mt.diffuse_color], 'tex': n in TEX}
LOG['materials'] = MATS
os.makedirs(T, exist_ok=True)
json.dump(DUMP, open(os.path.join(T, '_ped_uv_dump.json'), 'w'))
json.dump(UVS, open(os.path.join(T, '_ped_uv_uvs.json'), 'w'))
D.objects.remove(to); D.meshes.remove(tm)
D.objects['CKPT_PED_CDU']['ped_uv_review'] = 1
json.dump(LOG, open(os.path.join(T, '_ped_uv_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('PEDUV_BUILD_DONE', LOG['n_parts'], LOG['n_groups'], LOG['islands'], LOG['hidden_islands'], LOG['uv_fill_total_pct'], len(LOG['errors']))
