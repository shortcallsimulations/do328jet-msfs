# DO328JET  -  WING (main box + raked tips) and its control surfaces.
# Run after build_fus.py / build_parts.py, before build_v2.py / build_cuts.py.
#   Geometry: wing_geom.py (planform, DoA-5 sections, incidence, anhedral) + ctrl_geom.py (control-surface cutters).
#   WING_Main and every control surface are BAKED from one closed wing loft with MANIFOLD booleans, so they
#   match exactly; cutters stay in CUTTERS/CUT_Wing for reference. Moving surfaces get their origin on the
#   hinge line with local X along the hinge axis, pointing to +X (aircraft left) on BOTH sides, so a positive
#   rotation about local X lifts the trailing edge on either wing - ready for MSFS animation.
# Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL, metres.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\wing_geom.py", encoding="utf-8").read())
init_foil(open(SCR+r"\doa5.dat", encoding="utf-8").read().split('\n'))
exec(open(SCR+r"\ctrl_geom.py", encoding="utf-8").read())

SOLVER = 'MANIFOLD'
NF = 44                      # points per airfoil surface (cosine spaced)
scn = bpy.context.scene; vl = bpy.context.view_layer

def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def clear(c):
    for o in list(c.objects):
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
C_WING = get_coll("EXT_Wing")
C_CTRL = coll("EXT_WingControls", C_WING)
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUT_WING = coll("CUT_Wing", C_CUTTERS)
C_CUT_GAP = coll("CUT_WingGap", C_CUT_WING)
C_CUT_EX = coll("CUT_WingExact", C_CUT_WING)
for c in (C_CTRL, C_CUT_GAP, C_CUT_EX): clear(c)
for n in ("WING_Main",):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0: bpy.data.meshes.remove(me)

def mat(name, rgba):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color = rgba; return m
M_GREY = mat("M_Blockout", (0.82, 0.83, 0.86, 1))
M_CTRL = mat("M_Control", (0.72, 0.75, 0.80, 1))
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))

# ------------------------------------------------------------------ wing loft (both halves, closed)
ST = [0.0, 0.3, 0.6, 0.85, 0.95, 0.981, 1.05, 1.15, 1.25, 1.35, 1.45, 1.55, 1.664, 1.8, 2.0, 2.25, 2.5, 2.75, 3.0,
      3.25, 3.45, 3.559, 3.7, 3.85, 3.97, BL_LEK]
b = BL_LEK
while b+0.28 < BL_TIPS-0.05:
    b = round(b+0.28, 3); ST.append(b)
ST += [BL_TIPS, 9.26, 9.32, 9.39, 9.46, 9.54, 9.62, 9.70, 9.78, 9.86, 9.94, 10.02, 10.10, 10.17, 10.24, 10.30, 10.35,
       10.39, 10.42, 10.445, 10.462, 10.474, 10.482, 10.4865]
BLS = [-v for v in reversed(ST[1:])]+ST
V = []; F = []; rings = []
for bl in BLS:
    loop = sec_loop(sec(bl), NF); rings.append(len(V))
    V += [(bl, float(x), float(z)) for (x, z) in loop]
L = len(loop)
for r in range(len(rings)-1):
    a = rings[r]; c = rings[r+1]
    for k in range(L):
        k2 = (k+1) % L; F.append((a+k, a+k2, c+k2, c+k))
for ri, sgn in ((rings[0], -1), (rings[-1], 1)):          # rounded tip: fan to a pole on the tip line
    pts = V[ri:ri+L]; p = len(V)
    V.append((sgn*BL_TIP, sum(q[1] for q in pts)/L, sum(q[2] for q in pts)/L))
    for k in range(L): F.append((p, ri+k, ri+(k+1) % L))
base_me = bpy.data.meshes.get("WING_Base")
if base_me: bpy.data.meshes.remove(base_me)
base_me = bpy.data.meshes.new("WING_Base"); base_me.from_pydata(V, [], F); base_me.update()
bm = bmesh.new(); bm.from_mesh(base_me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(base_me); bm.free()
base_me.shade_smooth()

# ------------------------------------------------------------------ cutters
def stations(b0, b1, step=0.35):
    s = [b0]+[v for v in ST if b0+0.03 < v < b1-0.03]
    out = []
    for v in s+[b1]:
        while out and v-out[-1] > step: out.append(out[-1]+step)
        out.append(v)
    return sorted(set(round(v, 5) for v in out))
def loft_cutter(name, b0, b1, prof, side, colls, gap=0.0):
    if gap: b0, b1 = b0-gap, b1+gap
    sts = stations(b0, b1)
    Vc = []; Fc = []; rr = []
    for b in sts:
        P = prof(b)
        if gap: P = poly_offset(P, gap)
        rr.append(len(Vc)); Vc += [(side*b, x, z) for (x, z) in P]
    n = len(P)
    for r in range(len(rr)-1):
        a = rr[r]; c = rr[r+1]
        for k in range(n):
            k2 = (k+1) % n; Fc.append((a+k, a+k2, c+k2, c+k))
    Fc.append(tuple(range(rr[0], rr[0]+n))); Fc.append(tuple(range(rr[-1], rr[-1]+n)))
    me = bpy.data.meshes.new(name); me.from_pydata(Vc, [], Fc); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); me.materials.append(M_CUT)
    ob = bpy.data.objects.new(name, me)
    for c in colls: c.objects.link(ob)
    ob.display_type = 'WIRE'; ob.hide_render = True
    return ob

SIDES = (('L', 1), ('R', -1))
CUT = {}
for sd, sg in SIDES:
    CUT['FLAP_'+sd] = loft_cutter(f"CUTW_Flap_{sd}", *FLAP_SPAN, flap_prof, sg, [C_CUT_EX])
    CUT['FLAPG_'+sd] = loft_cutter(f"CUTWG_Flap_{sd}", *FLAP_SPAN, flap_prof, sg, [C_CUT_GAP], gap=GAP)
    CUT['AIL_'+sd] = loft_cutter(f"CUTW_Aileron_{sd}", *AIL_SPAN, ail_prof, sg, [C_CUT_EX])
    CUT['AILG_'+sd] = loft_cutter(f"CUTWG_Aileron_{sd}", *AIL_SPAN, ail_prof, sg, [C_CUT_GAP], gap=GAP)
    CUT['TAB_'+sd] = loft_cutter(f"CUTW_Tab_{sd}", *TAB_SPAN, tab_prof, sg, [C_CUT_EX])
    CUT['TABG_'+sd] = loft_cutter(f"CUTWG_Tab_{sd}", *TAB_SPAN, tab_prof, sg, [C_CUT_EX], gap=GAP)   # aileron-only, not in the wing gap set
    for (nm, b0, b1, xf) in SPOILERS:
        pf = (lambda xf: (lambda b: sp_prof(b, xf)))(xf)
        CUT[f'SP{nm}_{sd}'] = loft_cutter(f"CUTW_Spoiler{nm}_{sd}", b0, b1, pf, sg, [C_CUT_EX])
        CUT[f'SP{nm}G_{sd}'] = loft_cutter(f"CUTWG_Spoiler{nm}_{sd}", b0, b1, pf, sg, [C_CUT_GAP], gap=GAP)
lc_root = vl.layer_collection
def find_lc(name, root=lc_root):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
for n in ("CUT_Wing",):
    lc = find_lc(n)
    if lc: lc.hide_viewport = True

# ------------------------------------------------------------------ bake helpers
def isect(obj):
    def f(t):
        m = t.modifiers.new("Isect", 'BOOLEAN'); m.operation = 'INTERSECT'; m.solver = SOLVER; m.operand_type = 'OBJECT'; m.object = obj
    return f
def diff(obj):
    def f(t):
        m = t.modifiers.new("Diff", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = SOLVER; m.operand_type = 'OBJECT'; m.object = obj
    return f
def diff_coll(c):
    def f(t):
        m = t.modifiers.new("DiffC", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = SOLVER; m.operand_type = 'COLLECTION'; m.collection = c
    return f
def hinge_frame(p_in, p_out):
    p_in = Vector(p_in); p_out = Vector(p_out)
    ex = (p_out-p_in).normalized(); up = Vector((0, 0, 1))
    if ex.x < 0: ex = -ex          # local X always toward +X (aircraft left): +rotation = trailing edge UP on both sides
    ez = (up-ex*up.dot(ex)).normalized(); ey = ez.cross(ex)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = p_in
    return M
def bake(name, coll, steps, material, frame=None):
    tmp = bpy.data.objects.new("__tmp_"+name, base_me); scn.collection.objects.link(tmp)
    for fn in steps: fn(tmp)
    vl.update()
    ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(tmp, do_unlink=True)
    old = bpy.data.meshes.get(name)
    if old and old.users == 0: bpy.data.meshes.remove(old)
    me.name = name
    if frame is not None: me.transform(frame.inverted())
    me.set_sharp_from_angle(angle=math.radians(35))
    me.materials.clear(); me.materials.append(material)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if frame is not None: ob.matrix_world = frame
    return ob

MOTION = {
    'flap': "Single-slotted flap (TMJ FC 27-59) on hinges whose axis lies outside the profile (TMJ Structures 5.2.4.4) = "
            "pivoting (dropped-hinge) Fowler; one panel per side between rib 3 and rib 18 (BL 0.99-6.82); single hydraulic "
            "actuator per side, LH/RH joined by a torque shaft. Settings 0/12/20/32 deg. Origin/local X = straight hinge axis "
            "through the canoes (BL 1.64 / 5.60 / 6.77, ~0.30 m below the wing; pivot ESTIMATED from the slot geometry). "
            "Rotate about local X: flap DOWN = negative. Children: canoe aft parts + pylon flap fairing.",
    'aileron': "Aileron hinged at the nose (4 bearings on the rear spar). 30 deg up / 25 deg down. Rotate about local X (hinge line): + = trailing edge up.",
    'tab_L': "LH aileron tab: trimmable geared/servo (Flettner) tab. Rotate about local X (hinge line).",
    'tab_R': "RH aileron tab: geared servo (Flettner) tab, not trimmable. Rotate about local X (hinge line).",
    'gspoiler': "Ground spoiler, gooseneck hinges on the rear spar; deflects 69.6 deg up relative to the wing chord. "
                "Inboard panels hyd B, outboard hyd A. Origin/local X on the panel's front hinge line: + = panel up.",
    'rspoiler': "Roll spoiler (hyd B), gooseneck hinges on the rear spar; rises with the up-going aileron from 4 deg aileron, 68 deg at full aileron (TMJ FC 27-73). Origin/local X on the front hinge line: + = panel up.",
}
made = []
# main wing (fixed structure): everything minus the gap cutters
w = bake("WING_Main", C_WING, [diff_coll(C_CUT_GAP)], M_GREY); made.append(w.name)
for sd, sg in SIDES:
    P = lambda b, fn: Vector((sg*b, *fn(b)))
    # flap
    fr = hinge_frame(P(FLAP_SPAN[0], flap_pivot), P(FLAP_SPAN[1], flap_pivot))
    o = bake(f"WING_Flap_{sd}", C_CTRL, [isect(CUT['FLAP_'+sd])], M_CTRL, fr); o["open_motion"] = MOTION['flap']; made.append(o.name)
    o["positions_deg"] = [0, 12, 20, 32]
    # aileron (minus its tab) and tab
    fr = hinge_frame(P(AIL_SPAN[0], ail_hinge), P(AIL_SPAN[1], ail_hinge))
    o = bake(f"WING_Aileron_{sd}", C_CTRL, [isect(CUT['AIL_'+sd]), diff(CUT['TABG_'+sd])], M_CTRL, fr); o["open_motion"] = MOTION['aileron']; made.append(o.name)
    fr = hinge_frame(P(TAB_SPAN[0], tab_hinge), P(TAB_SPAN[1], tab_hinge))
    t = bake(f"WING_AileronTab_{sd}", C_CTRL, [isect(CUT['TAB_'+sd])], M_CTRL, fr); t["open_motion"] = MOTION['tab_'+sd]; made.append(t.name)
    t.parent = o; t.matrix_parent_inverse = o.matrix_world.inverted()
    # spoilers
    for (nm, b0, b1, xf) in SPOILERS:
        hf = (lambda xf: (lambda b: sp_hinge(b, xf)))(xf)
        fr = hinge_frame(P(b0, hf), P(b1, hf))
        o = bake(f"WING_Spoiler{nm}_{sd}", C_CTRL, [isect(CUT[f'SP{nm}_{sd}']), diff(CUT['FLAPG_'+sd])], M_CTRL, fr)
        o["open_motion"] = MOTION['rspoiler' if nm == 'Roll' else 'gspoiler']; made.append(o.name)
bpy.ops.wm.save_mainfile()
result = {"made": made, "wing_faces": len(w.data.polygons), "wing_verts": len(w.data.vertices),
          "ctrl_faces": {n: len(bpy.data.objects[n].data.polygons) for n in made}}
