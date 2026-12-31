# DO328JET  -  CABIN DETAIL PASS (v1, 2026-10-07).  Pipeline step 20b (after build_cabin2.py).  Sections (SECTIONS global):
#   'harness'  seat 1A (CAB_Seat_L01) three-point belt: inertia reel on the top of the backrest at the outboard shoulder, the
#              shoulder strap hanging down the front of the back (retracted) with its tongue, as the author described ("the 1A seat has
#              a slightly different seatbelt setup (shoulder harness included)").  Layout INFERRED (no photo of the seat yet):
#              reel on the outboard (wall) side, strap crossing to the inboard buckle when worn.
#   'exitrow'  LH Type III exit row from the author's photos 'exit_row_L_side' / 'exit_row_L_aft' (Denver Air Connection, 2026-10-06):
#              instruction placard on the hatch trim above the window (forward side), EXIT sign on the side wall under the hatch
#              (forward), two louvred dado grilles under the exit, and the box-type aisle armrest of seat L08 (tray stowed in it;
#              L08 gets its own seat mesh without the standard aisle armrest).  Positions read from the photos (perspective) -
#              ESTIMATED; placard / sign faces are plain colours until texturing.
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
TAG = "cabin3"; made = []
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
G = {}; exec(open(SCR+r"\cabin2_geom.py", encoding="utf-8").read(), G)
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
SECTIONS = globals().get('SECTIONS', ['harness'])
scn = bpy.context.scene; vl = bpy.context.view_layer
checks = {}
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
M_BELT = mat("M_SeatBelt", (0.12, 0.12, 0.14, 1), 0.0, 0.8)
M_REEL = mat("M_HarnessReel", (0.18, 0.18, 0.19, 1), 0.0, 0.5)
M_CHR = mat("M_Chrome", (0.8, 0.8, 0.82, 1), 1.0, 0.2)
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V

# ================================================================== 1. SEAT 1A SHOULDER HARNESS
if 'harness' in SECTIONS:
    seat = bpy.data.objects["CAB_Seat_L01"]
    old = bpy.data.objects.get("CAB_Seat_L01_Harness")
    if old: kill(old)
    S = G['SEAT']; REC = math.radians(S['back_recline']); sR, cR = math.sin(REC), math.cos(REC)
    bv, bw = S['back_base']; uc = 0.28                                     # single seat: place centre u = (0.05 + 0.51)/2
    tb = lambda b: 0.095-0.025*min(max(b/0.715, 0.0), 1.0)                 # back thickness law (build_cabin2)
    def bp(a, b, c):
        """seat-local point on the backrest frame: a outboard, b up the back, c aft through the back (0 = front face)"""
        return Vector((uc+a, bv+b*sR+c*cR, bw+b*cR-c*sR))
    EB = Vector((0, sR, cR)); EC = Vector((0, cR, -sR)); EA = Vector((1, 0, 0))
    mb = MB()
    A_ = 0.165                                                             # outboard shoulder (outline top corner rounds from a 0.13)
    btop = 0.645+math.sqrt(max(0.0, 0.07**2-(A_-0.13)**2))                 # top edge of the back at A_
    # inertia-reel housing straddling the top edge of the back at the outboard shoulder
    hc = bp(A_, btop+0.005, tb(btop)/2)
    mb.add(box(hc, EA, EB, EC, 0.036, 0.028, tb(btop)/2+0.004), M_REEL)
    mb.add(cyl(hc+EA*0.036, hc+EA*0.040, 0.022, 16), M_REEL)              # reel cover boss (outboard face)
    # strap guide where the strap leaves the housing (front face, just under the top)
    gc = bp(A_, btop-0.030, -0.006)
    mb.add(box(gc, EA, EB, EC, 0.030, 0.006, 0.004), M_CHR)
    # retracted shoulder strap down the front face of the back
    b0s, b1s = 0.10, btop-0.024; n = 10
    for k in range(n):
        ba = b0s+(b1s-b0s)*k/n; bb = b0s+(b1s-b0s)*(k+1)/n
        p0 = bp(A_, ba, -0.0035); p1 = bp(A_, bb, -0.0035)
        mb.add(box((p0+p1)/2, EA, EB, EC, 0.0225, (bb-ba)/2+0.001, 0.0008), M_BELT)
    # tongue fitting at the strap end
    tc = bp(A_, 0.085, -0.0055)
    mb.add(box(tc, EA, EB, EC, 0.016, 0.028, 0.0015), M_CHR)
    mb.add(box(bp(A_, 0.115, -0.0050), EA, EB, EC, 0.024, 0.008, 0.0022), M_REEL)   # strap loop moulding
    me = mb.mesh("CAB_Seat_L01_Harness", sharp=40)
    me.transform(seat.matrix_world)
    o = obj("CAB_Seat_L01_Harness", me, list(seat.users_collection))
    parent_keep(o, seat)
    o["detail"] = ("Seat 1A three-point belt (the author: 'the 1A seat has a slightly different seatbelt setup (shoulder harness "
                   "included)'): inertia-reel housing on the top of the backrest at the outboard shoulder, strap guide, the retracted "
                   "shoulder strap down the front of the back with its tongue. Reel side and housing INFERRED - no photo yet")
    vl.update()
    # checks: the harness against the other seats, the bulkhead, the lining and bins (contact with its own seat is expected)
    th, VH = wtree(o); ov = {}
    for n_ in ("CAB_Seat_L02", "CAB_BulkheadEntranceL", "CAB_Liner", "CAB_Bin_L", "CAB_Frames"):
        ob = bpy.data.objects.get(n_)
        if ob:
            t2, _ = wtree(ob); k = len(th.overlap(t2))
            if k: ov[n_] = k
    checks['harness_overlaps'] = ov
    checks['harness_top_above_carpet'] = round(max((seat.matrix_world.inverted() @ v).z for v in VH), 3)
    checks['reel_centre_world'] = [round(c, 3) for c in (seat.matrix_world @ hc)]
# ================================================================== 2. LH EXIT ROW
if 'exitrow' in SECTIONS:
    FW = CG['FLOOR_WL']; HC = 11.962                                       # LH Type III hatch centre STA (door_anim)
    for n_ in ("CAB_ExitPlacard_L", "CAB_ExitSign_L", "CAB_DadoGrille_L", "CAB_Seat_L08_ArmBox"):
        o_ = bpy.data.objects.get(n_)
        if o_: kill(o_)
    M_PLW = mat("M_PlacardWhite", (0.92, 0.91, 0.86, 1)); M_SIGN = mat("M_ExitSignFace", (0.85, 0.83, 0.78, 1))
    M_SRED = mat("M_ExitSignRed", (0.80, 0.06, 0.05, 1)); M_DADO = mat("M_DadoGrey", (0.22, 0.23, 0.25, 1))
    M_ARM = mat("M_SeatArmrest", (0.06, 0.06, 0.07, 1)); M_SHELL = mat("M_SeatShellGrey", (0.62, 0.63, 0.64, 1))
    def surf(name, y, z, side=1):
        """point + inward normal on a mesh along +x (LH wall) at STA y / WL z"""
        t, _ = wtree(bpy.data.objects[name])
        h = t.ray_cast(Vector((0.3*side, y, z)), Vector((side, 0, 0)), 1.5)
        if h[0] is None: return None, None
        n = h[1].normalized()
        if n.x*side > 0: n = -n
        return h[0], n
    def plate(mb, p, n, hw_y, hh_z, t, m, proud=0.0):
        ey = Vector((0, 1, 0)); ez = n.cross(ey).normalized()
        if ez.z < 0: ez = -ez
        ey = ez.cross(n).normalized()
        mb.add(box(p+n*(proud+t/2), n, ey, ez, t/2, hw_y, hh_z), m)
        return ey, ez
    info = {}
    # placard: hatch trim, above the window on the forward side (3 instruction icons stacked)
    p, n = surf("HATCH_TypeIII_L_Trim", HC-0.205, 3.000)
    if p is not None:
        mb = MB(); plate(mb, p, n, 0.0375, 0.085, 0.0012, M_PLW, proud=0.0002)
        o = obj("CAB_ExitPlacard_L", mb.mesh("CAB_ExitPlacard_L"), list(bpy.data.objects["HATCH_TypeIII_L_Trim"].users_collection))
        parent_keep(o, bpy.data.objects["HATCH_TypeIII_L_Trim"])
        o["detail"] = ("Exit operating instructions placard (icons) on the hatch trim above the window, forward side (photos "
                       "'exit_row_L_side' / '_aft'); 75 x 170 mm ESTIMATED; moves with the hatch")
        info['placard'] = [round(c, 3) for c in p]
    # EXIT sign on the side wall under the hatch, forward
    p, n = surf("CAB_Liner", HC-0.190, FW+0.285)
    if p is not None:
        mb = MB(); ey, ez = plate(mb, p, n, 0.060, 0.019, 0.010, M_SIGN)
        mb.add(box(p+n*0.0102, n, ey, ez, 0.0004, 0.050, 0.012), M_SRED)
        o = obj("CAB_ExitSign_L", mb.mesh("CAB_ExitSign_L"), [bpy.data.collections["INT_Cabin"]])
        o["detail"] = "EXIT sign box on the side wall below the LH Type III exit, forward side (photo 'exit_row_L_side'); ESTIMATED"
        info['sign'] = [round(c, 3) for c in p]
    # two louvred dado grilles under the exit
    mb = MB(); gi = []
    # v1.1: the grilles sit just above the visible floor edge at the wall (the floor / its edge trim run up to WL ~2.0 there)
    _fl = [bpy.data.objects[n_] for n_ in ("CAB_Floor", "CAB_FloorEdge", "CAB_Dado") if bpy.data.objects.get(n_)]
    def floor_top(y, x):
        best = None
        for o_ in _fl:
            t_, _ = wtree(o_); h_ = t_.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, -1)), 2.0)
            if h_[0] is not None and (best is None or h_[0].z > best): best = h_[0].z
        return best
    for yc in (HC+0.020, HC-0.320):
        p0, n0 = surf("CAB_Liner", yc, FW+0.140)
        zf = floor_top(yc, (p0.x-0.025) if p0 is not None else 0.95) if _fl else None
        zc = max(FW+0.140, (zf or 0.0)+0.075); info.setdefault('grille_z', []).append([round(zf or -1, 3), round(zc, 3)])
        p, n = surf("CAB_Liner", yc, zc)
        if p is None: continue
        ey, ez = plate(mb, p, n, 0.135, 0.036, 0.004, M_DADO)
        for k in range(-4, 5):
            mb.add(box(p+n*0.0045+ez*(k*0.0072), n, ey, ez, 0.0012, 0.126, 0.0016), M_ARM)
        gi.append([round(c, 3) for c in p])
    if gi:
        o = obj("CAB_DadoGrille_L", mb.mesh("CAB_DadoGrille_L"), [bpy.data.collections["INT_Cabin"]])
        o["detail"] = ("Two louvred air grilles in the dado under the LH Type III exit (the author's photos; only seen there so far); "
                       "270 x 72 mm each, positions ESTIMATED")
        info['grilles'] = gi
    # L08: own mesh without the standard aisle armrest + the box armrest
    L08 = bpy.data.objects["CAB_Seat_L08"]
    if L08.data.name == "ME_SeatSingle" or L08.data.users > 1:
        me8 = L08.data.copy(); me8.name = "ME_SeatSingle_L08"
        bm = bmesh.new(); bm.from_mesh(me8)
        kill_f = [f for f in bm.faces if all(v.co.x <= 0.052 and v.co.z >= 0.335 for v in f.verts)]
        bmesh.ops.delete(bm, geom=kill_f, context='FACES'); bm.to_mesh(me8); bm.free(); L08.data = me8
        info['L08_faces_removed'] = len(kill_f)
    mb = MB()
    mb.add(box(Vector((0.012, 0.265, 0.475)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.034, 0.205, 0.140), M_SHELL)   # box
    mb.add(box(Vector((0.012, 0.265, 0.628)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.036, 0.215, 0.014), M_ARM)    # pad
    mb.add(box(Vector((-0.0225, 0.265, 0.470)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0006, 0.180, 0.100), M_ARM)  # tray lid line
    me = mb.mesh("CAB_Seat_L08_ArmBox"); me.transform(L08.matrix_world)
    o = obj("CAB_Seat_L08_ArmBox", me, list(L08.users_collection)); parent_keep(o, L08)
    o["detail"] = ("Box-type aisle armrest of the seat aft of the LH exit (tray table stowed inside; photo 'exit_row_L_aft'); "
                   "70 mm wide, ESTIMATED")
    vl.update()
    ov = {}
    for a_ in ("CAB_ExitPlacard_L", "CAB_ExitSign_L", "CAB_DadoGrille_L", "CAB_Seat_L08_ArmBox"):
        oa = bpy.data.objects.get(a_)
        if not oa: continue
        ta, _ = wtree(oa)
        for b_ in ("CAB_Seat_L07", "CAB_Seat_L08", "CAB_Seat_L09", "CAB_Frames", "CAB_Bin_L", "HATCH_TypeIII_L", "CAB_Floor"):
            ob = bpy.data.objects.get(b_)
            if ob:
                k = len(ta.overlap(wtree(ob)[0]))
                if k: ov["%s|%s" % (a_, b_)] = k
    info['overlaps'] = ov
    checks['L08_armbox_aisle_edge_BL'] = round(min((v.co).x for v in bpy.data.objects["CAB_Seat_L08_ArmBox"].data.vertices)+0.0, 3)
    checks['exitrow'] = info
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
