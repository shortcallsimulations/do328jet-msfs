# DO328JET texture set 'DU' (display-unit bezels) - UV unwrap, review build r5 (2026-10-19; the author: screens are final, 'those could be first
# to texture' -> 'Perfect' to: own 2048 set, identical units share one layout, screens / glass / legends / logo / lit ticks stay geometry).
# Background, on the REVIEW COPY; saves it.  Masters (unique layouts): MFD_L bezel (MFD_R + EICAS share it), PFD_L bezel (PFD_R), MFD_L
# KEY0 ('<' key), KEY1 (KEY1-5 of all keyed units), KNOB.  Smart projection (55 deg), uniform density, faces hidden behind the panel
# (back plate, walls > 21 mm behind the front) at 1/4 density, packed into 0-1 (margin 4 px at 2048).  New UV map 'UV_TEX' (the meshes
# had none); materials unchanged.  Copies the layout to the identical meshes by loop index (topology checked).  No os.remove / no sleeps.
import bpy, bmesh, math, json, os
from mathutils import Vector
D = bpy.data; T = r"C:\dev\do328jet\blender\tools\ck\du_uv"; UVN = 'UV_TEX'; RES = 2048
ANG = 30.0   # r4: 55 -> 30 deg - the bezel fronts no longer carry the tapered outer walls / the bottom ledge (clean frame islands)
KEYED = ('MFD_L', 'MFD_R', 'EICAS')
GROUPS = [('CKPT_DU_MFD_L_Bezel', ['CKPT_DU_MFD_R_Bezel', 'CKPT_DU_EICAS_Bezel']),
          ('CKPT_DU_PFD_L_Bezel', ['CKPT_DU_PFD_R_Bezel']),
          ('CKPT_DU_MFD_L_Bezel_KEY0', ['CKPT_DU_%s_Bezel_KEY0' % u for u in KEYED[1:]]),
          ('CKPT_DU_MFD_L_Bezel_KEY1', ['CKPT_DU_%s_Bezel_KEY%d' % (u, k) for u in KEYED for k in range(1, 6) if (u, k) != ('MFD_L', 1)]),
          ('CKPT_DU_MFD_L_Bezel_KNOB', ['CKPT_DU_%s_Bezel_KNOB' % u for u in KEYED[1:]])]
LOG = {'groups': {}, 'errors': []}
# r5 (the author: 'What's up with the pfd bezel? It looks lopsided at the bottom'): the PFD bezels' top-outboard corners were pulled in up to
# 13.8 mm by tools/ck/cr/jn_clip.py in the v0.81 cockpit lift (they stood 5-9 mm outside the NS4b nose skin; hidden from both seats under
# the glareshield closeout) - L at its left, R at its right corner, so one layout copied L -> R would stretch R's corners.  The PFD layout
# is unwrapped from the PRE-CLIP mesh (Model\DO328JET_Exterior_pre_cr.blend, same topology) -> clean symmetric frame for both PFDs; the
# hidden clipped corners take a slight squeeze.
PRISTINE = {'CKPT_DU_PFD_L_Bezel': (r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend", 'CKPT_DU_PFD_L_Bezel')}
MATS0 = set(m.name for m in D.materials); LOADED = []
def src_obj(m):
    if m not in PRISTINE: return D.objects[m]
    f, n = PRISTINE[m]
    with bpy.data.libraries.load(f, link=False) as (sl, dl): dl.objects = [n]
    po = dl.objects[0]; po.name = '_DUUV_pristine_' + n; LOADED.append(po)
    if [len(q.vertices) for q in po.data.polygons] != [len(q.vertices) for q in D.objects[m].data.polygons] or \
       [l.vertex_index for l in po.data.loops] != [l.vertex_index for l in D.objects[m].data.loops]:
        LOG['errors'].append('pristine topology differs for ' + m); return D.objects[m]
    LOG['pristine'] = {m: f}
    return po
def sig(me):
    return [len(p.vertices) for p in me.polygons], [l.vertex_index for l in me.loops]
def hidden_faces(o):
    """bezels: back plate (local normal -Z) or entirely > 21 mm behind the front (inside the panel); keys / knob: none"""
    me = o.data
    if not (o.name.endswith('_Bezel') or o.name.startswith('_DUUV_pristine_')): return set()
    zmax = max(v.co.z for v in me.vertices)
    H = set()
    for p in me.polygons:
        zs = [me.vertices[i].co.z for i in p.vertices]
        if p.normal.z < -0.7 or max(zs) < zmax - 0.0245: H.add(p.index)
    return H
# ---- combined mesh of the masters
V = []; F = []; SRC = []; HID = []
for gi, (m, _) in enumerate(GROUPS):
    o = src_obj(m); me = o.data; off = len(V); hf = hidden_faces(o)
    V.extend([tuple(v.co + Vector((gi * 1.0, 0, 0))) for v in me.vertices])
    for p in me.polygons:
        F.append([off + i for i in p.vertices]); SRC.append(gi); HID.append(p.index in hf)
tm = D.meshes.new('_DUUV_tmp'); tm.from_pydata(V, [], F); tm.update()
to = D.objects.new('_DUUV_tmp', tm); bpy.context.scene.collection.objects.link(to)
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active = to; to.select_set(True)
tm.uv_layers.new(name=UVN)
ts = bpy.context.scene.tool_settings; ts.use_uv_select_sync = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(ANG), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
# r3 (the author: 'What's up with the pfd bezel? It looks lopsided at the bottom'): Smart UV projects each island on a normal that can be
# tilted (the PFD front frame + the sloped strip at its bottom came out skewed, uneven bevel strips).  r2 tried a minimum-stretch unwrap
# inside the same islands - heavy area distortion on the thin corner fans (p95 ~500 %) - dropped.  Now: same Smart UV islands, each
# re-projected orthographically along its DOMINANT plane (area-weighted normal of the faces within 8 deg of its largest face), so the
# flat faces keep their exact shape (the frames are true rectangles) and only the bevel strips are foreshortened (<= cos 55 deg).
bpy.ops.object.mode_set(mode='OBJECT')
bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]
def uv_islands(bm, uvl):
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
for isl in uv_islands(bm, uvl):
    f0 = max(isl, key=lambda f: f.calc_area()); n0 = f0.normal.copy()
    ns = Vector((0, 0, 0))
    for f in isl:
        if f.normal.length > 0.5 and f.normal.angle(n0, 1.0) < math.radians(8): ns += f.normal * f.calc_area()
    n = ns.normalized() if ns.length > 1e-12 else n0
    e1 = n.orthogonal().normalized(); e2 = n.cross(e1)
    for f in isl:
        for l in f.loops:
            q = l.vert.co; l[uvl].uv = (q.dot(e1), q.dot(e2))
bm.to_mesh(tm); bm.free(); tm.update()
LOG['unwrap'] = 'smart islands, dominant-plane projection'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
# hidden islands at 1/4 density (an island is hidden only if all its faces are)
bm = bmesh.new(); bm.from_mesh(tm); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[UVN]
seen = set(); n_hid = 0; n_isl = 0
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; seen.add(f.index); isl = []
    while st:
        g = st.pop(); isl.append(g)
        for l in g.loops:
            for e in (l.edge,):
                for h in e.link_faces:
                    if h.index in seen: continue
                    # same island = shares the edge in UV space too
                    la = [x for x in h.loops if x.edge == e][0]
                    if (la[uvl].uv - l.link_loop_next[uvl].uv).length < 1e-6 and (la.link_loop_next[uvl].uv - l[uvl].uv).length < 1e-6:
                        seen.add(h.index); st.append(h)
    n_isl += 1
    if all(HID[g.index] for g in isl):
        n_hid += 1
        ls = [l for g in isl for l in g.loops]; c = sum((l[uvl].uv for l in ls), Vector((0, 0))) / len(ls)
        for l in ls: l[uvl].uv = c + (l[uvl].uv - c) * 0.25
bm.to_mesh(tm); bm.free(); tm.update()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
try:
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='FRACTION', margin=4.0 / RES, shape_method='CONCAVE'); LOG['pack'] = 'AXIS_ALIGNED'
except Exception as ex:
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=4.0 / RES, shape_method='CONCAVE'); LOG['pack'] = 'ANY (%s)' % ex
bpy.ops.object.mode_set(mode='OBJECT')
LOG['islands'] = n_isl; LOG['hidden_islands'] = n_hid
# ---- back to the masters, then to the identical meshes
uvt = tm.uv_layers[UVN].data; li = 0; fi = 0
for gi, (m, copies) in enumerate(GROUPS):
    o = D.objects[m]; me = o.data
    lay = me.uv_layers.get(UVN) or me.uv_layers.new(name=UVN)
    for p in me.polygons:
        tp = tm.polygons[fi]; assert tp.loop_total == p.loop_total
        for k in range(p.loop_total): lay.data[p.loop_start + k].uv = uvt[tp.loop_start + k].uv
        fi += 1
    me.uv_layers.active = lay; o['tex_set'] = 'DU'; o['tex_master'] = m
    sm = sig(me); done = []
    for c in copies:
        co = D.objects.get(c)
        if co is None: LOG['errors'].append('missing ' + c); continue
        if sig(co.data) != sm: LOG['errors'].append('topology differs ' + c); continue
        cl = co.data.uv_layers.get(UVN) or co.data.uv_layers.new(name=UVN)
        for k in range(len(me.loops)): cl.data[k].uv = lay.data[k].uv
        co.data.uv_layers.active = cl; co['tex_set'] = 'DU'; co['tex_master'] = m; done.append(c)
    # density (visible faces) in px / m at RES
    hf = hidden_faces(o); a3 = au = 0.0; h3 = hu = 0.0
    for p in me.polygons:
        uv = [lay.data[p.loop_start + k].uv for k in range(p.loop_total)]
        A = 0.0
        for k in range(1, len(uv) - 1): A += abs((uv[k] - uv[0]).cross(uv[k + 1] - uv[0])) / 2
        if p.index in hf: h3 += p.area; hu += A
        else: a3 += p.area; au += A
    LOG['groups'][m] = {'copies': done, 'faces': len(me.polygons), 'px_per_m_visible': round(math.sqrt(au / a3) * RES, 0) if a3 else None,
                        'px_per_m_hidden': round(math.sqrt(hu / h3) * RES, 0) if h3 else None, 'uv_fill_pct': round((au + hu) * 100, 2)}
for m, _ in GROUPS:
    me = D.objects[m].data; lay = me.uv_layers[UVN]; hf = hidden_faces(D.objects[m]); r = []
    for p in me.polygons:
        if p.index in hf or p.area < 1e-7: continue
        uv = [lay.data[p.loop_start + k].uv for k in range(p.loop_total)]; A = 0.0
        for k in range(1, len(uv) - 1): A += abs((uv[k] - uv[0]).cross(uv[k + 1] - uv[0])) / 2
        r.append(A / p.area)
    r.sort(); med = r[len(r) // 2] if r else 1
    dev = sorted(abs(x / med - 1) for x in r)
    LOG['groups'][m]['area_dev_p95_pct'] = round(dev[int(len(dev) * 0.95)] * 100, 1) if dev else None
    LOG['groups'][m]['area_dev_max_pct'] = round(dev[-1] * 100, 1) if dev else None
LOG['uv_fill_total_pct'] = round(sum(g['uv_fill_pct'] for g in LOG['groups'].values()), 1)
# UV dump for the layout sheet (masters only)
DUMP = {}
for m, _ in GROUPS:
    me = D.objects[m].data; lay = me.uv_layers[UVN]; hf = hidden_faces(D.objects[m])
    DUMP[m] = [[[round(lay.data[p.loop_start + k].uv[0], 5), round(lay.data[p.loop_start + k].uv[1], 5)] for k in range(p.loop_total)] + [1 if p.index in hf else 0, me.materials[p.material_index].name] for p in me.polygons]
json.dump(DUMP, open(os.path.join(T, '_du_uv_dump.json'), 'w'))
D.objects.remove(to); D.meshes.remove(tm)
for po in LOADED:
    pm = po.data; D.objects.remove(po); D.meshes.remove(pm)
for mt in [mt for mt in D.materials if mt.name not in MATS0 and mt.users == 0]: D.materials.remove(mt)
LOG['extra_mats_left'] = [mt.name for mt in D.materials if mt.name not in MATS0]
bpy.data.objects['CKPT_DU_MFD_L_Bezel']['du_uv_review'] = 1
json.dump(LOG, open(os.path.join(T, '_du_uv_build.json'), 'w'), indent=1)
bpy.ops.wm.save_mainfile()
print('DUUV_BUILD_DONE', LOG['islands'], LOG['hidden_islands'], LOG['uv_fill_total_pct'], len(LOG['errors']))
