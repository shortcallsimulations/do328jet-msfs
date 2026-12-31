# DO328JET  -  EMPENNAGE (v8, 2026-10-05; v12 rudder/horn/junction pass): fin + fin cap, ONE-PIECE rudder + spring / trim tabs,
# horizontal tail + elevators (horn balances) + trim tabs, dorsal fin, ventral strakes.
# Replaces the v6 blockout tail of build_parts.py.  Run as pipeline step 2 (after build_fus.py).
#   Geometry: tail_geom.py (all data, from the TMJ Flight Controls GA VECTOR side/top views, TMJ Dimensions & Area,
#   FCOM Flight Controls) + emp_mesh.py (closed lofts and cutters).  Moving surfaces are BAKED from the same closed
#   fin / HT lofts with MANIFOLD booleans (like the wing), so fixed and moving parts match exactly.
#   Hinge frames: rudder & rudder tabs - origin on the hinge line, local Z = hinge axis pointing up, local X = +BL:
#   + rotation about local Z swings the trailing edge to the aircraft's RIGHT.  Elevators & elevator tabs - local X along
#   the hinge pointing to +X (aircraft left) on BOTH sides: + rotation = trailing edge UP (same as the ailerons).
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
NS = {}
exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS)
NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
E = NS
SOLVER = 'MANIFOLD'
scn = bpy.context.scene; vl = bpy.context.view_layer

def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
def clear(c):
    for o in list(c.objects): kill(o)
C_EMP = get_coll("EXT_Empennage")
C_EMPC = coll("EXT_EmpControls", C_EMP)
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUT_EMP = coll("CUT_Emp", C_CUTTERS)
C_CUT_GAP = coll("CUT_EmpGap", C_CUT_EMP)
C_CUT_EX = coll("CUT_EmpExact", C_CUT_EMP)
for c in (C_EMPC, C_CUT_GAP, C_CUT_EX): clear(c)
for n in ("EMP_HT", "EMP_Fin", "EMP_FinCap", "EMP_DorsalFillet", "EMP_VentralStrake", "EMP_DorsalFin",
          "EMP_VentralStrake_L", "EMP_VentralStrake_R", "EMP_RudderFootBracket"):
    o = bpy.data.objects.get(n)
    if o: kill(o)

def mat(name, rgba):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color = rgba; return m
M_GREY = mat("M_Blockout", (0.82, 0.83, 0.86, 1))
M_CTRL = mat("M_Control", (0.72, 0.75, 0.80, 1))
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))

def mesh(name, V, F, sharp=35):
    old = bpy.data.meshes.get(name)
    if old and old.users == 0: bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    return me
def obj(name, me, colls, material=None, cutter=False):
    if material is not None: me.materials.clear(); me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    for c in colls: c.objects.link(o)
    if cutter: o.display_type = 'WIRE'; o.hide_render = True
    return o
def cutter(name, VF, colls):
    me = mesh(name, *VF, sharp=40); return obj(name, me, colls, M_CUT, cutter=True)

# ------------------------------------------------------------------ base solids
FIN_ME = mesh("FIN_Base", *E['fin_base']())
HT_ME = mesh("HT_Base", *E['ht_base']())

# ------------------------------------------------------------------ cutters
GAP = E['GAP']
CUT = {}
CUT['R'] = cutter("CUTE_Rudder", E['rudder_cutter'](), [C_CUT_EX])
CUT['RG'] = cutter("CUTEG_Rudder", E['rudder_cutter'](GAP), [C_CUT_GAP])
# v12: no fixed band round the HT root any more - the whole rudder moves; the HT centre section and the elevator inboard
# ends are cut by the rudder's swept volume instead (+-26 deg + 10 mm).  Rudder foot cut-out from the photos.
CUT['SWEEP'] = cutter("CUTE_RudderSweep", E['rudder_sweep_cutter'](), [C_CUT_EX])
CUT['FOOT'] = cutter("CUTE_RudderFoot", E['rudder_foot_cut'](), [C_CUT_EX])
CUT['ST'] = cutter("CUTE_SpringTab", E['spring_tab_cutter'](), [C_CUT_EX])
CUT['STG'] = cutter("CUTEG_SpringTab", E['spring_tab_cutter'](GAP), [C_CUT_EX])
CUT['TT'] = cutter("CUTE_TrimTab", E['trim_tab_cutter'](), [C_CUT_EX])
CUT['TTG'] = cutter("CUTEG_TrimTab", E['trim_tab_cutter'](GAP), [C_CUT_EX])
SIDES = (('L', 1), ('R', -1))
for sd, sg in SIDES:
    CUT['EL_'+sd] = cutter(f"CUTE_Elevator_{sd}", E['elevator_cutter'](sg), [C_CUT_EX])
    CUT['ELG_'+sd] = cutter(f"CUTEG_Elevator_{sd}", E['elevator_cutter'](sg, GAP), [C_CUT_GAP])
    CUT['ET_'+sd] = cutter(f"CUTE_ElevTab_{sd}", E['etab_cutter'](sg), [C_CUT_EX])
    CUT['ETG_'+sd] = cutter(f"CUTEG_ElevTab_{sd}", E['etab_cutter'](sg, GAP), [C_CUT_EX])
lc_root = vl.layer_collection
def find_lc(name, root=lc_root):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
lc = find_lc("CUT_Emp")
if lc: lc.hide_viewport = True

# ------------------------------------------------------------------ bake helpers (as build_wing.py)
def isect(o):
    def f(t):
        m = t.modifiers.new("Isect", 'BOOLEAN'); m.operation = 'INTERSECT'; m.solver = SOLVER; m.operand_type = 'OBJECT'; m.object = o
    return f
def diff(o):
    def f(t):
        m = t.modifiers.new("Diff", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = SOLVER; m.operand_type = 'OBJECT'; m.object = o
    return f
def bake_mesh(base_me, steps, name):
    tmp = bpy.data.objects.new("__tmp_"+name, base_me); scn.collection.objects.link(tmp)
    for fn in steps: fn(tmp)
    vl.update()
    ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(tmp, do_unlink=True)
    return me
def join_meshes(mes, name):
    V = []; F = []
    for me in mes:
        o = len(V); V += [tuple(v.co) for v in me.vertices]; F += [tuple(o+i for i in p.vertices) for p in me.polygons]
        bpy.data.meshes.remove(me)
    return mesh(name, V, F)
def finish(me, name, coll, material, frame=None):
    old = bpy.data.meshes.get(name)
    if old and old.users == 0 and old != me: bpy.data.meshes.remove(old)
    me.name = name
    if frame is not None: me.transform(frame.inverted())
    me.set_sharp_from_angle(angle=math.radians(35))
    o = obj(name, me, [coll], material)
    if frame is not None: o.matrix_world = frame
    return o
def axis_frame(p0, p1, up_axis=True):
    """origin p0; local Z along p0->p1 (rudder), local X = +BL, Y = Z x X (aft)"""
    p0 = Vector(p0); ez = (Vector(p1)-p0).normalized(); ex = Vector((1, 0, 0))
    ex = (ex-ez*ex.dot(ez)).normalized(); ey = ez.cross(ex)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = p0
    return M
def hinge_frame(p_in, p_out):
    p_in = Vector(p_in); p_out = Vector(p_out)
    ex = (p_out-p_in).normalized(); up = Vector((0, 0, 1))
    if ex.x < 0: ex = -ex
    ez = (up-ex*up.dot(ex)).normalized(); ey = ez.cross(ex)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = p_in
    return M
def parent_keep(child, parent):
    child.parent = parent; child.matrix_parent_inverse = parent.matrix_world.inverted()

MOTION = {
    'rudder': "Rudder, ONE piece (photos): from the tail cone to the fin top, moving as a whole through the HT junction (the HT "
              "centre section and the elevator inboard TE corners are cut to its +-24 deg sweep); horn balance above WL 7.51 "
              "(front gap 21.80 -> 21.89, photos). Nose and horn faces are arcs round the hinge axis. Manual, spring-tab "
              "augmented; spring tab locked above 160 kt (aero loads then limit the travel). Max deflection 24 deg left / 24 deg "
              "right (TMJ Flight Controls; D&A lists +20/-24). Origin on the hinge line, local Z = hinge axis (up): + rotation "
              "about local Z = trailing edge to the RIGHT.",
    'spring': "Rudder spring tab (Flettner) on the lower trailing edge; stops +-21 deg (D&A); locked above 160 kt, unlocked below 155 kt. Origin/local Z "
              "on the tab hinge line: + = tab trailing edge to the right.",
    'trim': "Rudder trim tab on the middle trailing edge (single electric actuator). Origin/local Z on the tab hinge line.",
    'elev': "Elevator: 30 deg up / 25 deg down (TMJ Flight Controls, D&A); stick pusher drives it to 10 deg down. Horn balance "
            "at the tip (de-iced). Origin/local X on the hinge line, pointing to +X on both sides: + rotation = trailing edge UP.",
    'etab': "Elevator trim tab (inboard trailing edge, one per elevator, own actuator, the two synchronised by a flexible "
            "shaft). Tab deflection -6.5 to +10 deg (EICAS trim scale, TMJ Flight Controls). Origin/local X on the tab hinge "
            "line: + = trailing edge up.",
}
made = []
# ---- fin (fixed) and rudder
fin = finish(bake_mesh(FIN_ME, [diff(CUT['RG'])], "fin_fix"), "EMP_Fin", C_EMP, M_GREY); made.append(fin.name)
fr_r = axis_frame((0.0,)+E['HINGE0'], (0.0,)+E['HINGE1'])
m_r = bake_mesh(FIN_ME, [isect(CUT['R']), diff(CUT['STG']), diff(CUT['TTG']), diff(CUT['FOOT'])], "rud")
rud = finish(m_r, "EMP_Rudder", C_EMPC, M_CTRL, fr_r); rud["open_motion"] = MOTION['rudder']; made.append(rud.name)
# v12: Euler order ZYX so the Z channel is a rotation about the LOCAL hinge axis (the rest pose has a 26.7 deg tilt about X;
# with XYZ order a key on Z would turn about the parent Z instead)
rud.rotation_mode = 'ZYX' 
fr_t = axis_frame((0.0,)+E['TAB0'], (0.0,)+E['TAB1'])
st = finish(bake_mesh(FIN_ME, [isect(CUT['ST']), isect(CUT['R'])], "st"), "EMP_RudderSpringTab", C_EMPC, M_CTRL, fr_t)
st["open_motion"] = MOTION['spring']; parent_keep(st, rud); made.append(st.name)
st.rotation_mode = 'ZYX'
tt = finish(bake_mesh(FIN_ME, [isect(CUT['TT']), isect(CUT['R'])], "tt"), "EMP_RudderTrimTab", C_EMPC, M_CTRL, fr_t)
tt["open_motion"] = MOTION['trim']; parent_keep(tt, rud); made.append(tt.name)
tt.rotation_mode = 'ZYX'
# ---- v12: tab drive fairings on the LH rudder skin (photos D-BADC / D-BADA), children of the rudder
fV = []; fF = []
for fd in E['RUD_FAIRINGS']:
    nu, nv = 24, 10; ym = 0.5*(fd['y0']+fd['y1']); ay = 0.5*(fd['y1']-fd['y0']); bz = 0.5*fd['h']
    base = len(fV)
    for i in range(nv+1):                                   # i: 0 = rim on the skin .. nv = crest
        e = math.sin(0.5*math.pi*i/nv); k = math.cos(0.5*math.pi*i/nv)
        for j in range(nu):
            t = 2*math.pi*j/nu; y = ym+ay*k*math.cos(t)*(1.0+0.25*math.cos(t)*0.0); z = fd['z']+bz*k*math.sin(t)
            x = E['fin_half'](z, y)-0.003+(fd['c']+0.003)*e
            fV.append((x, y, z))
    for i in range(nv):
        for j in range(nu):
            a0 = base+i*nu+j; a1 = base+i*nu+(j+1) % nu; fF.append((a0, a1, a1+nu, a0+nu))
    fF.append(tuple(base+j for j in reversed(range(nu))))   # closing face under the skin (rim ring)
    # crest ring is degenerate (k=0) -> collapse handled by the mesh cleanup below
fme = mesh("EMP_RudderFairings", fV, fF, sharp=60)
bm = bmesh.new(); bm.from_mesh(fme); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(fme); bm.free()
fo = obj("EMP_RudderFairings", fme, [C_EMPC], M_CTRL); parent_keep(fo, rud)
fo["detail"] = ("tab drive fairings on the LH rudder skin: spring-tab linkage (20.78-20.98 / WL 3.50) and trim-tab actuator "
                "(21.54-21.72 / WL 5.41) - positions from two LH photos (+-2 cm); 3 cm height and RH side ESTIMATED / not seen")
made.append(fo.name)
# ---- v12: lowest rudder hinge fitting, visible in the foot cut-out (IMG_7437: a bracket on the fin's rear face) - INFERRED size
B = E['RUD_FOOT_BRACKET']; hx = E['hinge_x'](B['z'])
def box(cx, cy, cz, dx, dy, dz):
    V = [(cx+sx*dx, cy+sy*dy, cz+sz*dz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return V, F
V1, F1 = box(0.0, hx-0.02, B['z'], 0.035, 0.05, B['h']/2)                 # base on the rear spar
V2, F2 = box(0.0, hx+0.012, B['z'], 0.010, 0.022, B['h']/2-0.01)          # lug reaching just past the hinge pin (inside the notch)
F2 = [tuple(i+len(V1) for i in f) for f in F2]
br = obj("EMP_RudderFootBracket", mesh("EMP_RudderFootBracket", V1+V2, F1+F2, sharp=30), [C_EMP], mat("M_Fitting", (0.35, 0.35, 0.37, 1)))
br["detail"] = "lowest rudder hinge fitting on the fin rear spar, seen in the rudder foot cut-out (IMG_7437) - size INFERRED"
made.append(br.name)
# ---- horizontal tail (fixed) and elevators
ht = finish(bake_mesh(HT_ME, [diff(CUT['ELG_L']), diff(CUT['ELG_R']), diff(CUT['SWEEP'])], "EMP_HT"), "EMP_HT", C_EMP, M_GREY); made.append(ht.name)
for sd, sg in SIDES:
    zc = E['ht_zc'](E['ELEV_X'])
    fr = hinge_frame((sg*E['ELEV_B0'], E['ELEV_X'], zc), (sg*E['ELEV_B1'], E['ELEV_X'], zc))
    el = finish(bake_mesh(HT_ME, [isect(CUT['EL_'+sd]), diff(CUT['ETG_'+sd]), diff(CUT['SWEEP'])], "el"), f"EMP_Elevator_{sd}", C_EMPC, M_CTRL, fr)
    el["open_motion"] = MOTION['elev']; made.append(el.name)
    b0, b1 = E['ETAB_B']
    fr = hinge_frame((sg*b0, E['etab_x'](b0), E['ht_zc'](E['etab_x'](b0))), (sg*b1, E['etab_x'](b1), E['ht_zc'](E['etab_x'](b1))))
    et = finish(bake_mesh(HT_ME, [isect(CUT['ET_'+sd]), diff(CUT['SWEEP'])], "et"), f"EMP_ElevTab_{sd}", C_EMPC, M_CTRL, fr)
    et["open_motion"] = MOTION['etab']; parent_keep(et, el); made.append(et.name)
# ---- dorsal fin and ventral strakes (plain solids)
df = obj("EMP_DorsalFin", mesh("EMP_DorsalFin", *E['dorsal_fin']()), [C_EMP], M_GREY); made.append(df.name)
for sd, sg in SIDES:
    (V, F), s_tip = E['strake'](sg)
    o = obj(f"EMP_VentralStrake_{sd}", mesh(f"EMP_VentralStrake_{sd}", V, F), [C_EMP], M_GREY); made.append(o.name)
for n in ("FIN_Base", "HT_Base"):
    me = bpy.data.meshes.get(n)
    if me and me.users == 0: bpy.data.meshes.remove(me)
bpy.ops.wm.save_mainfile()
result = {"made": made, "faces": {n: len(bpy.data.objects[n].data.polygons) for n in made},
          "rudder_faces": len(rud.data.polygons), "strake_span": round(s_tip, 3)}
