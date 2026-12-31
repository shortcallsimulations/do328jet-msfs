# DO328JET - CREW ROOF HATCH MOVE (v0.65d candidate, 2026-10-14).  Moves the crew hatch to centre STA HATCH_Y (default 4.575) in the
# built scene, without re-running build_cuts.py / build_cockpit.py (whose sources are updated to the same value):
#   1. cutters CUT_HATCH_Roof (fuselage + dorsal), CUTP_HATCH_Roof (bake), CUTK_RoofHatch (lining): shifted dy along STA (prisms along Z)
#   2. HATCH_Roof re-baked exactly as build_cuts.bake() (FUS_Dorsal base mesh + Mirror + 20 mm skin, intersected with CUTP_HATCH_Roof),
#      origin (0, HATCH_Y, 3.75); the hatch_crew action's location Y keys shifted dy (same motion, new place)
#   3. CKPT_Reveal_RoofHatch shifted dy, each vertex lifted by the skin's height change (the reveal hangs from the skin, axis Z)
#   4. lining: the new opening cut into CKPT_Liner and its source meshes (CKPT_Liner__src, CKPT_Liner__src_prerelief - liner_earcut /
#      liner_relief restore from them); the part of the old opening outside the new one closed by CKPT_RoofHatchFill (on the lining's
#      inner surface, fitted from the lining round the opening)
# Then run build_roofhatch_ext.py (handle window) and build_ckptlights.py (dome light).  Idempotent: HATCH_Roof['hatch_y'] holds the
# current centre.  SAVE only with g['SAVE'] = True.
# Source: the author's AMSA photos solved on the cockpit glazing (tools/hatchpos; seal band STA 4.26-4.33 / 4.81-4.90 -> centre ~4.575),
# TMJ Doors 'between STA4488/FR10 and STA4850/FR11', TCDS 0.494 x 0.522.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
HATCH_Y = globals().get('HATCH_Y', 4.575)
OLD_Y_DEFAULT = 4.520
W_, L_, R_ = 0.522, 0.494, 0.05                       # TCDS 0.522 (BL) x 0.494 (STA), corner r 0.05 (build_cuts.ROOF_HATCH)
SKIN = 0.020
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
R = {}
hatch = bpy.data.objects["HATCH_Roof"]
cur = float(hatch.get('hatch_y', OLD_Y_DEFAULT)); dy = HATCH_Y-cur; R['from'] = cur; R['to'] = HATCH_Y; R['dy'] = round(dy, 4)
def outline_hr(cy):
    """the lining opening exactly as build_cockpit._hr (4 segments per corner)"""
    P = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx_ = sx*(W_/2-R_); cy_ = cy+sz*(L_/2-R_)
        for k in range(5):
            a = math.radians(a0+90*k/4); P.append((cx_+R_*math.cos(a), cy_+R_*math.sin(a)))
    return P
def rebake():
    """build_cuts.bake() for HATCH_Roof at the current CUTP_HATCH_Roof; keeps only the top-skin piece (v0.65d: the dorsal hood's
    bottom now follows the fuselage contour ~0.1 m under the skin and falls inside the 3.62-4.40 bake prism - a second slab)"""
    dors = bpy.data.objects["FUS_Dorsal"]; cutp = bpy.data.objects["CUTP_HATCH_Roof"]
    R['dorsal_matrix_identity'] = dors.matrix_world == Matrix.Identity(4)
    tmp = bpy.data.objects.new("__tmp_HATCH_Roof", dors.data); scn.collection.objects.link(tmp)           # identity, as build_cuts.bake()
    mm = tmp.modifiers.new("Mirror", 'MIRROR'); mm.use_axis[0] = True; mm.use_clip = True; mm.use_mirror_merge = True; mm.merge_threshold = 0.0005
    so = tmp.modifiers.new("Skin", 'SOLIDIFY'); so.thickness = SKIN; so.offset = -1.0; so.use_even_offset = True; so.use_rim = True
    b = tmp.modifiers.new("Isect", 'BOOLEAN'); b.operation = 'INTERSECT'; b.solver = 'MANIFOLD'; b.operand_type = 'OBJECT'; b.object = cutp
    vl.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bmc = bmesh.new(); bmc.from_mesh(me); bmc.verts.ensure_lookup_table(); seen = set(); comps = []
    for v0 in bmc.verts:
        if v0.index in seen: continue
        st = [v0]; comp = []; seen.add(v0.index)
        while st:
            v = st.pop(); comp.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        comps.append(comp)
    top = max(comps, key=lambda c: max(v.co.z for v in c)); kill = [v for c in comps if c is not top for v in c]
    R['bake_components'] = len(comps); R['bake_removed_verts'] = len(kill)
    if kill: bmesh.ops.delete(bmc, geom=kill, context='VERTS')
    bmc.to_mesh(me); bmc.free()
    org = Vector((0.0, HATCH_Y, 3.75)); me.transform(Matrix.Translation(-org))
    md = bpy.data.materials.get("M_Door"); me.materials.clear(); me.materials.append(md)
    old = hatch.data; nm_ = old.name; hatch.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.name = nm_
    scn.frame_set(1); scn.frame_set(0)
    R['hatch_loc'] = [round(c, 4) for c in hatch.matrix_world.translation]; R['hatch_faces'] = len(me.polygons)

def fit_and_fill(cur, new_y):
    """ceiling patch CKPT_RoofHatchFill = the old opening minus the new one, on the lining's inner surface (fitted from the lining round
    the openings); CDT with a 10 mm interior grid so it follows the crowned ceiling (v0.65d2: a bare ear-clipped strip spanned the
    width in long chords and hung 25 mm under the lining)"""
    import numpy as np
    from mathutils.geometry import delaunay_2d_cdt
    lin = bpy.data.objects["CKPT_Liner"]
    LB = BVHTree.FromPolygons([lin.matrix_world @ v.co for v in lin.data.vertices], [tuple(p.vertices) for p in lin.data.polygons])
    oldP = outline_hr(cur); newP = outline_hr(new_y); samp = []
    lo, hi = min(cur, new_y)-L_/2-0.012, max(cur, new_y)+L_/2+0.012
    for gx in [i*0.02 for i in range(-16, 17)]:
        for gy in [cur-0.33+j*0.02 for j in range(38)]:
            if (abs(gx) < W_/2+0.012 and lo < gy < hi) or abs(gx) > 0.30: continue
            h = LB.ray_cast(Vector((gx, gy, 3.20)), Vector((0, 0, 1)), 1.0)
            if h[0] is not None and h[0].z < 3.75: samp.append((gx, gy, h[0].z))
    A = np.array([[1, y-cur, (y-cur)**2, x*x, x*x*(y-cur), x**4] for x, y, z in samp]); Z = np.array([z for x, y, z in samp])
    coef, *_ = np.linalg.lstsq(A, Z, rcond=None); res = Z-A @ coef
    R['lining_fit'] = dict(n=len(samp), rms_mm=round(float(np.sqrt((res**2).mean()))*1000, 2), max_mm=round(float(abs(res).max())*1000, 2))
    def lz(x, y): return float(np.dot(coef, [1, y-cur, (y-cur)**2, x*x, x*x*(y-cur), x**4]))
    o_ = bpy.data.objects.get("CKPT_RoofHatchFill")
    if o_:
        me_ = o_.data; bpy.data.objects.remove(o_, do_unlink=True)
        if me_.users == 0: bpy.data.meshes.remove(me_)
    if new_y <= cur: return
    ys_ = new_y-L_/2+R_                                                          # new opening: straight sides start here
    def resample(seq, step=0.01):
        out = []
        for a, b in zip(seq[:-1], seq[1:]):
            n = max(1, int(math.hypot(b[0]-a[0], b[1]-a[1])/step+0.5))
            out += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n) for k in range(n)]
        return out+[seq[-1]]
    fr = [p for p in oldP if p[1] <= ys_+1e-9]; fr.sort(key=lambda p: math.atan2(p[1]-cur, p[0]))
    front_old = [(-W_/2, ys_)]+fr+[(W_/2, ys_)]
    frn = [p for p in newP if p[1] <= ys_+1e-9]; frn.sort(key=lambda p: math.atan2(p[1]-new_y, p[0]))
    front_new = [(-W_/2, ys_)]+frn+[(W_/2, ys_)]
    poly = resample(front_old)[:-1]+resample(list(reversed(front_new)))[:-1]
    clean = []
    for p in poly:
        if not clean or math.hypot(p[0]-clean[-1][0], p[1]-clean[-1][1]) > 1e-5: clean.append(p)
    while len(clean) > 3 and math.hypot(clean[0][0]-clean[-1][0], clean[0][1]-clean[-1][1]) < 1e-5: clean.pop()
    def inside(q, poly):
        x, y = q; c = False; m_ = len(poly)
        for i in range(m_):
            x1, y1 = poly[i]; x2, y2 = poly[(i+1) % m_]
            if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c = not c
        return c
    pts = list(clean); nb = len(clean); g = 0.010
    for i in range(-27, 28):
        for j in range(0, 14):
            q = (i*g, cur-L_/2+0.004+j*g)
            if inside(q, clean) and min(math.hypot(q[0]-a[0], q[1]-a[1]) for a in clean) > 0.5*g: pts.append(q)
    vo, eo, fo, ov, oe, of_ = delaunay_2d_cdt([Vector(p) for p in pts], [(i, (i+1) % nb) for i in range(nb)], [], 2, 1e-9)
    F = [tuple(f) for f in fo]
    V = [(p.x, p.y, lz(p.x, p.y)-0.0002) for p in vo]
    mf = bpy.data.meshes.new("CKPT_RoofHatchFill"); mf.from_pydata(V, [], F); mf.validate(); mf.update()
    bmx = bmesh.new(); bmx.from_mesh(mf)
    loose = [v for v in bmx.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bmx, geom=loose, context='VERTS')
    for f in bmx.faces:
        if f.normal.z > 0: f.normal_flip()                                        # face the cabin
    bmx.to_mesh(mf); bmx.free()
    for p_ in mf.polygons: p_.use_smooth = True
    mcl = bpy.data.materials.get("M_CkLiner")
    if mcl: mf.materials.append(mcl)
    of = bpy.data.objects.new("CKPT_RoofHatchFill", mf)
    for c in lin.users_collection: c.objects.link(of)
    of["detail"] = ("v0.65d: ceiling lining where the crew-hatch opening was before it moved %.0f mm aft (STA %.3f -> %.3f); on the lining's "
                    "inner surface (fit rms %.1f mm), CDT 10 mm" % ((new_y-cur)*1000, cur, new_y, R['lining_fit']['rms_mm']))
    R['fill'] = dict(verts=len(mf.vertices), tris=len(mf.polygons), y=[round(min(p[1] for p in clean), 3), round(max(p[1] for p in clean), 3)])

if abs(dy) > 1e-6:
    # ---- 0. the outside-handle parts are rebuilt by build_roofhatch_ext.py afterwards
    for m in [m for m in hatch.modifiers if m.name == "ExtRecess"]: hatch.modifiers.remove(m)
    for n in ("CUT_RoofHatchRecess", "HATCH_Roof_ExtHandle", "HATCH_Roof_ExtPane"):
        o = bpy.data.objects.get(n)
        if o:
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
    # ---- 1. cutters
    T = Matrix.Translation((0.0, dy, 0.0))
    for n in ("CUT_HATCH_Roof", "CUTP_HATCH_Roof", "CUTK_RoofHatch"):
        o = bpy.data.objects[n]
        o.data.transform(o.matrix_world.inverted() @ T @ o.matrix_world); o.data.update()
    vl.update()
    # ---- 2. action keys + re-bake
    ad = hatch.animation_data; nk = 0
    if ad and ad.action:
        fcs = []
        try: fcs = list(ad.action.fcurves)
        except AttributeError:
            for lay in ad.action.layers:
                for st in lay.strips:
                    for cb in st.channelbags: fcs += list(cb.fcurves)
        for fc in fcs:
            if fc.data_path == 'location' and fc.array_index == 1:
                for kp in fc.keyframe_points:
                    kp.co[1] += dy; kp.handle_left[1] += dy; kp.handle_right[1] += dy; nk += 1
                fc.update()
    R['keys_shifted'] = nk
    rebake()
    # ---- 3. reveal
    fb = bpy.data.objects["FUS_Body"]; fm = fb.data; Mf = fb.matrix_world
    SB = BVHTree.FromPolygons([Mf @ v.co for v in fm.vertices], [tuple(p.vertices) for p in fm.polygons])
    def skz(x, y):
        for xx in (x, -x, abs(x)):
            h = SB.ray_cast(Vector((xx, y, 6.0)), Vector((0, 0, -1)), 4.0)
            if h[0] is not None: return h[0].z
        return None
    rv = bpy.data.objects["CKPT_Reveal_RoofHatch"]; Mr = rv.matrix_world; Mri = Mr.inverted(); bad = 0
    for v in rv.data.vertices:
        p = Mr @ v.co; z0 = skz(p.x, p.y); z1 = skz(p.x, p.y+dy)
        dz = (z1-z0) if (z0 is not None and z1 is not None) else 0.0
        if z0 is None or z1 is None: bad += 1
        v.co = Mri @ Vector((p.x, p.y+dy, p.z+dz))
    rv.data.update(); R['reveal_skin_misses'] = bad
    # ---- 4. lining: cut the new opening into the lining and its sources
    lin = bpy.data.objects["CKPT_Liner"]; ck = bpy.data.objects["CUTK_RoofHatch"]
    def cut_mesh(mesh, mw):
        t = bpy.data.objects.new("__tmp_lincut", mesh); scn.collection.objects.link(t); t.matrix_world = mw
        bm_ = t.modifiers.new("HatchCut", 'BOOLEAN'); bm_.operation = 'DIFFERENCE'; bm_.solver = 'EXACT'; bm_.object = ck
        vl.update(); nv0 = len(mesh.vertices)
        new = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(t, do_unlink=True)
        nm = mesh.name; fake = mesh.use_fake_user
        mats = [m for m in mesh.materials]
        new.materials.clear()
        for m in mats: new.materials.append(m)
        return new, nv0, nm, fake
    cuts = {}
    # object mesh
    new, nv0, nm, fake = cut_mesh(lin.data, lin.matrix_world)
    old = lin.data; lin.data = new
    if old.users == 0: bpy.data.meshes.remove(old)
    new.name = nm; new.shade_smooth(); new.set_sharp_from_angle(angle=math.radians(40)); cuts[nm] = (nv0, len(new.vertices))
    # source meshes (fake users)
    for sn in ('CKPT_Liner__src', 'CKPT_Liner__src_prerelief'):
        sm = bpy.data.meshes.get(sn)
        if sm is None: continue
        new, nv0, nm, fake = cut_mesh(sm, lin.matrix_world)
        sm.name = nm+'__old'; sm.use_fake_user = False
        new.name = nm; new.use_fake_user = True
        for k in sm.keys(): new[k] = sm[k]
        if sm.users == 0: bpy.data.meshes.remove(sm)
        cuts[nm] = (nv0, len(new.vertices))
    R['lining_cuts'] = cuts
    fit_and_fill(cur, HATCH_Y); hatch['hatch_y_from'] = cur
    hatch['hatch_y'] = HATCH_Y
else:
    R['skipped'] = 'already at %.3f' % HATCH_Y
    if globals().get('REBAKE', False):
        for m in [m for m in hatch.modifiers if m.name == "ExtRecess"]: hatch.modifiers.remove(m)
        for n in ("CUT_RoofHatchRecess", "HATCH_Roof_ExtHandle", "HATCH_Roof_ExtPane"):
            o = bpy.data.objects.get(n)
            if o:
                me_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
                if me_ and me_.users == 0: bpy.data.meshes.remove(me_)
        rebake(); R['rebaked'] = True
    if globals().get('REFILL', False):
        fit_and_fill(float(hatch.get('hatch_y_from', OLD_Y_DEFAULT)), HATCH_Y); R['refilled'] = True
# ---- checks: closed hatch in its opening; open hatch vs the cockpit
dg = bpy.context.evaluated_depsgraph_get()
def bvh(n):
    o = bpy.data.objects.get(n)
    if o is None: return None
    oe = o.evaluated_get(dg); m = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); oe.to_mesh_clear(); return t
chk = {}
TH = bvh("HATCH_Roof")
for n in ("FUS_Body", "FUS_Dorsal", "CKPT_Liner", "CKPT_Reveal_RoofHatch", "CKPT_RoofHatchFill"):
    t = bvh(n)
    if t: chk['closed|'+n] = len(TH.overlap(t))
ck_names = [o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.name.startswith(('CKPT_', 'CAB_', 'OH_'))
            and (lambda bb: max(p.z for p in bb) > 3.3 and max(p.y for p in bb) > 4.1 and min(p.y for p in bb) < 5.3)([o.matrix_world @ Vector(c) for c in o.bound_box])]
for fr in (50, 100):
    scn.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); TH = bvh("HATCH_Roof"); hits = {}
    for n in ck_names:
        t = bvh(n); k = len(TH.overlap(t)) if t else 0
        if k: hits[n] = k
    chk['open%d' % fr] = hits
scn.frame_set(0)
R['checks'] = chk
if globals().get('SAVE', False): bpy.ops.wm.save_mainfile()
result = R
