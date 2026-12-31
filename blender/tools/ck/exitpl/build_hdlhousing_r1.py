"""DO328JET Type III exit handle housing - hdl r1 (2026-10-30, drafted while the author is away; NOT run yet, NOT deployed).
the author approved the fuller exit-placard pass ("1 and 2 yes"); exitpl r1 (v1.51) did the placards as a texture.  This adds the housing.
Reference (photos are reference only): pano 19 'left' (LH exit) and the author's p64 (RH forward exit):
  - a raised cream housing at the top of the hatch: rectangular top / sides, lower edge stepped in to a shallow chevron, lower lip sloping
    back to the panel;
  - a clear lid fills its front; the REMOVE COVER AND PULL HANDLE placard sits on the lid's lower part;
  - behind the lid: a cream / pale-yellow round handle bar across the housing, a slanted red PULL label on the back wall behind it.
Ours (cpm5 trim + exitpl r1): a raised white cover plate (front face = M_ExitPlacards, atlas region D: placard in the lower two thirds)
with a RED handle bar in front of its top third, no housing.
r1, per side (HATCH_TypeIII_<s>_Trim, frame 0; everything measured at run time in the cover plate's frame u = along the fuselage,
v = up in the plate, d = towards the cabin):
  1. the handle bar (red faces in front of the plate's top part) is measured to size the housing.  It STAYS RED (the author 2026-10-30:
     "I think the handle should stay red"); RECOLOUR = True would turn it M_HdlCream as in the photos.
  2. HATCH_TypeIII_<s>_HdlHousing (child of the trim -> merged into the hatch node at export, like the old CoverText):
     - frame: outer outline = opening + 14 mm sides / 12 mm top, sides down to 4 mm below the opening, then in to a flat bottom 24 mm
       below it (the chevron); front plane 6 mm in front of the bar; the lower lip slopes 10 mm back; outer walls buried 6 mm into the
       trim surface behind (ray-cast); material = the trim surface hit behind the frame (fallback M_PlacardWhite)
     - opening = plate + bar + 4 / 6 mm; reveal walls from the front plane back to the plate; back panel 3 mm behind the plate face
       (fills the gap between the plate and the opening, same material as the frame)
     - lid: one quad 2 mm inside the front plane, M_HdlLid (clear: diffuse alpha 0.12 -> the exporter's BLENDED path, like M_LensClear)
     - top / sides clamped to stay 8 mm inside the trim's own outline (the hatch must still come out of its cut-out)
  3. optional r2 atlas (mk_exitpl_r2.py: red PULL label behind the bar): M_ExitPlacards' image is pointed at <png> for the renders.
     Not used with the red handle (a red label behind a red bar) - _hdl_r1.bat passes no png, the v1.51 atlas stays.
Checks (report): bar faces found per side, sizes, frame / lid materials, overlaps of the housing with everything near it at hatch
frames 0-100 step 5 (the hatch family itself excluded), and the RH clearance to the new bin forward section (binfwd r2) if present.
Usage: blender -b <in.blend> --factory-startup --python build_hdlhousing_r1.py -- <check|save> [out.blend] <report.json> [r2 atlas png]
"""
import bpy, bmesh, sys, json, math, hashlib, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]
if MODE == 'save': OUT, REP, PNG = argv[1], argv[2], (argv[3] if len(argv) > 3 else None)
else: OUT, REP, PNG = None, argv[1], (argv[2] if len(argv) > 2 else None)
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
SM, ST, CH, LIP = 0.014, 0.012, 0.024, 0.010           # side / top margin, chevron depth, lower-lip slope (m)
FRONT_GAP, LID_IN, BACK_IN, BURY, CLAMP = 0.006, 0.002, 0.003, 0.006, 0.008
RECOLOUR = False                                       # the author 2026-10-30: "the handle should stay red" -> bar used only to size the housing
def matnew(name, col, rough, alpha=1.0):
    m = D.materials.get(name) or D.materials.new(name)
    m.diffuse_color = (col[0], col[1], col[2], alpha); m.roughness = rough; m.metallic = 0.0
    m.use_nodes = True; bs = m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1.0); bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = 0.0; bs.inputs['Alpha'].default_value = alpha
    if alpha < 0.999:
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m
M_CREAM = matnew('M_HdlCream', (0.84, 0.80, 0.62), 0.45)
M_LID = matnew('M_HdlLid', (0.90, 0.93, 0.96), 0.08, alpha=0.12)
if PNG:
    mx = D.materials.get('M_ExitPlacards'); tx = [n for n in mx.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'] if mx else []
    if tx:
        im = D.images.load(PNG, check_existing=False); tx[0].image = im; R['atlas'] = PNG
    else: R['warn'].append('M_ExitPlacards has no image node (exitpl r1 not applied?) - atlas r2 not used')
dg = bpy.context.evaluated_depsgraph_get()
def faces_of(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); W = o.matrix_world; N = W.inverted().transposed().to_3x3(); out = []
    for p in me.polygons:
        mt = me.materials[p.material_index] if p.material_index < len(me.materials) else None
        out.append((p.index, [W @ me.vertices[i].co for i in p.vertices], (N @ p.normal).normalized(), mt))
    n = len(me.polygons); oe.to_mesh_clear(); return out, n
def tree_of(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); W = o.matrix_world
    t = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
def family(o):
    out = [o]
    for c in o.children: out += family(c)
    return out
def isred(m):
    if m is None: return False
    c = m.diffuse_color; return c[0] > 0.45 and c[1] < 0.28 and c[2] < 0.28
def slot(o, m):
    names = [s.material.name if s.material else None for s in o.material_slots]
    if m.name not in names: o.data.materials.append(m); names.append(m.name)
    return names.index(m.name)
HOUS = {}
for side, sg in (('R', 1.0), ('L', -1.0)):
    rs = R.setdefault(side, {})
    cd = Vector((sg, 0, 0))                                 # towards the cabin centre
    hatch = D.objects.get('HATCH_TypeIII_' + side); tr = D.objects.get('HATCH_TypeIII_%s_Trim' % side)
    if hatch is None or tr is None: R['warn'].append(side + ': hatch / trim missing'); continue
    old = D.objects.get('HATCH_TypeIII_%s_HdlHousing' % side)
    if old is not None: R['warn'].append(side + ': housing already there - replaced'); D.objects.remove(old)
    F, nT = faces_of(tr)
    mats = [f[3].name if f[3] else None for f in F]
    cand = [f for f, mn in zip(F, mats) if mn == 'M_ExitPlacards'] or [f for f, mn in zip(F, mats) if mn == 'M_PlacardWhite']
    if not cand: R['warn'].append(side + ': no cover plate face'); continue
    fr = max(cand, key=lambda f: f[2].dot(cd))
    n = fr[2]
    if n.dot(cd) < 0.7: R['warn'].append(side + ': cover plate face not cabin-facing (%.2f)' % n.dot(cd)); continue
    vax = (Vector((0, 0, 1)) - n * n.z).normalized(); uax = vax.cross(n).normalized()
    O = sum(fr[1], Vector()) / len(fr[1])
    def loc(p, O=O, uax=uax, vax=vax, n=n): q = p - O; return (q.dot(uax), q.dot(vax), q.dot(n))
    def wld(u, v, d, O=O, uax=uax, vax=vax, n=n): return O + uax * u + vax * v + n * d
    PL = [loc(p) for p in fr[1]]
    u0, u1 = min(p[0] for p in PL), max(p[0] for p in PL); v0, v1 = min(p[1] for p in PL), max(p[1] for p in PL)
    rs['plate'] = {'size_mm': (round((u1 - u0) * 1000, 1), round((v1 - v0) * 1000, 1)), 'centre': [round(c, 4) for c in O], 'n': [round(c, 3) for c in n]}
    # 1. handle bar = red faces in front of the plate's upper part (trim + its children)
    bar = []; bar_by = {}
    for o in family(tr):
        if o.type != 'MESH': continue
        FF, nn = (F, nT) if o is tr else faces_of(o)
        for idx, P, nrm, mt in FF:
            if not isred(mt): continue
            L_ = [loc(p) for p in P]; cu = sum(q[0] for q in L_) / len(L_); cv = sum(q[1] for q in L_) / len(L_); cdp = sum(q[2] for q in L_) / len(L_)
            if u0 - 0.03 < cu < u1 + 0.03 and v0 + 0.3 * (v1 - v0) < cv < v1 + 0.06 and -0.003 < cdp < 0.08:
                bar += L_; bar_by.setdefault(o.name, []).append(idx)
    if bar:
        bu0, bu1 = min(q[0] for q in bar), max(q[0] for q in bar); bv0, bv1 = min(q[1] for q in bar), max(q[1] for q in bar); bd1 = max(q[2] for q in bar)
        rs['bar'] = {'faces': {k: len(v) for k, v in bar_by.items()}, 'u_mm': (round(bu0 * 1000, 1), round(bu1 * 1000, 1)),
                     'v_mm': (round(bv0 * 1000, 1), round(bv1 * 1000, 1)), 'front_mm': round(bd1 * 1000, 1)}
        for on, idxs in (bar_by.items() if RECOLOUR else ()):
            o = D.objects[on]
            if len(o.data.polygons) != (nT if o is tr else faces_of(o)[1]): R['warn'].append(side + ': %s has modifiers changing faces - bar not recoloured' % on); continue
            if o.data.users > 1: o.data = o.data.copy()
            mi = slot(o, M_CREAM)
            for i in idxs: o.data.polygons[i].material_index = mi
    else:
        R['warn'].append(side + ': no red handle bar found - housing sized on the plate (bar box assumed)')
        w, h = u1 - u0, v1 - v0; bu0, bu1, bv0, bv1, bd1 = u0 + 0.2 * w, u1 - 0.2 * w, v1 - h / 3, v1, 0.012
    # 2. housing outline (u, v) and depths
    iu0, iu1 = min(u0, bu0) - 0.004, max(u1, bu1) + 0.004; iv0, iv1 = v0 - 0.004, max(v1, bv1) + 0.006
    ou0, ou1, ov1 = iu0 - SM, iu1 + SM, iv1 + ST
    # clamp inside the trim's own outline (its verts near the plate plane)
    TV = [loc(p) for f in F for p in f[1]]
    top = [q[1] for q in TV if ou0 - 0.02 < q[0] < ou1 + 0.02 and abs(q[2]) < 0.06]
    if top and ov1 > max(top) - CLAMP:
        R['warn'].append(side + ': housing top clamped by %.1f mm to stay inside the trim outline' % ((ov1 - (max(top) - CLAMP)) * 1000))
        ov1 = max(top) - CLAMP; iv1 = min(iv1, ov1 - 0.006)
    ovs, ovb = iv0 - 0.004, iv0 - CH; k = 0.28 * (ou1 - ou0)
    dF = max(FRONT_GAP, bd1 + FRONT_GAP); dL = dF - LID_IN
    OUTL = [(ou0, ov1, dF), (ou1, ov1, dF), (ou1, ovs, dF), (ou1 - k, ovb, dF - LIP), (ou0 + k, ovb, dF - LIP), (ou0, ovs, dF)]
    INNR = [(iu0, iv1), (iu1, iv1), (iu1, iv0), (iu0, iv0)]
    # back depth: ray-cast the trim surface behind the outline (dense samples), bury the walls BURY behind the deepest hit
    _vs, _ps = [], []
    for f in F: _ps.append(list(range(len(_vs), len(_vs) + len(f[1])))); _vs += f[1]
    TT = BVHTree.FromPolygons(_vs, _ps)                    # polygon index = index into F
    hits = []; hmat = {}
    for a_, b_ in zip(OUTL, OUTL[1:] + OUTL[:1]):
        for t in [i / 8 for i in range(8)]:
            u = a_[0] + t * (b_[0] - a_[0]); v = a_[1] + t * (b_[1] - a_[1])
            h = TT.ray_cast(wld(u, v, dF + 0.05), -n, 0.25)
            if h[0] is not None:
                hits.append(loc(h[0])[2]); mn = mats[h[2]]; hmat[mn] = hmat.get(mn, 0) + 1
    if hits: dB = min(hits) - BURY
    else: dB = -0.03; R['warn'].append(side + ': no trim surface behind the frame - back plane at -30 mm')
    if dB < -0.06: R['warn'].append(side + ': trim surface %.0f mm behind the plate - walls long' % (-dB * 1000))
    fm = max(hmat, key=hmat.get) if hmat else None
    M_FRAME = D.materials.get(fm) if fm and fm not in ('M_ExitPlacards',) and not isred(D.materials.get(fm)) else D.materials.get('M_PlacardWhite')
    if M_FRAME is None: M_FRAME = M_CREAM
    rs['frame'] = {'outer_mm': (round((ou1 - ou0) * 1000, 1), round((ov1 - ovb) * 1000, 1)), 'opening_mm': (round((iu1 - iu0) * 1000, 1), round((iv1 - iv0) * 1000, 1)),
                   'front_mm': round(dF * 1000, 1), 'back_mm': round(dB * 1000, 1), 'surface_hits': hmat, 'material': M_FRAME.name if M_FRAME else None}
    # 3. mesh (world coordinates first, then into the trim's local space)
    bm = bmesh.new(); ml = [M_FRAME, M_LID]
    def mk(pts, m, want=None, cen=None):
        f = bm.faces.new([bm.verts.new(wld(*p)) for p in pts]); f.normal_update()
        if want is not None and f.normal.dot(want) < 0: f.normal_flip()
        if cen is not None:
            c = sum((v.co for v in f.verts), Vector()) / len(f.verts)
            if f.normal.dot(c - cen) < 0: f.normal_flip()
        f.material_index = ml.index(m); return f
    # front ring (normal +n)
    Of = OUTL; I = [(u, v, dF) for u, v in INNR]
    for q in ((Of[0], I[0], I[1], Of[1]), (Of[1], I[1], I[2], Of[2]), (Of[2], I[2], I[3], Of[5]), (Of[5], Of[4], Of[3], Of[2]), (Of[5], I[3], I[0], Of[0])):
        mk(q, M_FRAME, want=n)
    # outer walls (normal away from the housing centre)
    cen = wld((ou0 + ou1) / 2, (ov1 + ovb) / 2, dB)
    for a_, b_ in zip(OUTL, OUTL[1:] + OUTL[:1]):
        mk([a_, (a_[0], a_[1], dB), (b_[0], b_[1], dB), b_], M_FRAME, cen=cen)
    # reveal walls (normal towards the opening centre) + back panel + lid
    ic = wld((iu0 + iu1) / 2, (iv0 + iv1) / 2, 0.0)
    for a_, b_ in zip(INNR, INNR[1:] + INNR[:1]):
        f = mk([(a_[0], a_[1], dF), (a_[0], a_[1], -BACK_IN - 0.001), (b_[0], b_[1], -BACK_IN - 0.001), (b_[0], b_[1], dF)], M_FRAME, cen=ic)
        f.normal_flip()                                    # cen= pointed it away from the opening centre; reveal faces look in
    mk([(iu0, iv0, -BACK_IN), (iu1, iv0, -BACK_IN), (iu1, iv1, -BACK_IN), (iu0, iv1, -BACK_IN)], M_FRAME, want=n)
    mk([(iu0, iv0, dL), (iu1, iv0, dL), (iu1, iv1, dL), (iu0, iv1, dL)], M_LID, want=n)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = D.meshes.new('HATCH_TypeIII_%s_HdlHousing' % side)
    for m in ml: me.materials.append(m)
    Mi = tr.matrix_world.inverted()
    for v in bm.verts: v.co = Mi @ v.co
    if Mi.to_3x3().determinant() < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); R['warn'].append(side + ': trim matrix mirrored - faces reversed')
    bm.to_mesh(me); bm.free()
    ho = D.objects.new(me.name, me)
    for c in tr.users_collection: c.objects.link(ho)
    ho.parent = tr; ho.matrix_parent_inverse.identity(); ho.matrix_basis.identity()
    vl.update(); HOUS[side] = ho
    rs['housing'] = {'name': ho.name, 'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'materials': [m.name for m in ml]}
# 4. clash checks over the hatch motion
def near(o, pad=0.03):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); Q = [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
    lo = [min(q[i] for q in Q) - pad for i in range(3)]; hi = [max(q[i] for q in Q) + pad for i in range(3)]; out = []
    for x in D.objects:
        if x.type != 'MESH' or x.hide_render or x is o: continue
        bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
        if all(max(p[i] for p in bb) >= lo[i] and min(p[i] for p in bb) <= hi[i] for i in range(3)): out.append(x)
    return out
for side, ho in HOUS.items():
    fam = set(x.name for x in family(D.objects['HATCH_TypeIII_' + side])) | {'GLASS_TypeIII_' + side}
    ck = {}
    for fno in range(0, 101, 5):
        sc.frame_set(fno); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
        th = tree_of(ho)
        for x in near(ho):
            if x.name in fam: continue
            a = len(th.overlap(tree_of(x)))
            if a: ck.setdefault(fno, {})[x.name] = a
    sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    R[side]['clash_by_frame'] = ck
    R[side]['clash_free'] = not ck
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:4000])
